"""Analyse op één vastgelegde selectie."""

from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import cast
from uuid import UUID

from pydantic import TypeAdapter

from aimm.analytics._celbewijs import check_snapshot_figure
from aimm.analytics._run_input import _los_ev_posten_op, blokkeert_oordeel
from aimm.analytics.api import Koersomrekening, historische_multiples, koers_in_rekenvaluta
from aimm.analytics.basislijn import openingsdatum
from aimm.analytics.contracts import Multiples
from aimm.analytics.run_contracts import Document as AnalyseDocument
from aimm.analytics.run_contracts import Json, Run, SnapshotGetal, SnapshotInvoer
from aimm.analytics.run_output import multipleband, multiples_op_h, multiplewaarde
from aimm.evidence.contracts import (
    FigureProposal,
    MarketConversion,
    OpeningChoice,
    ReportingPeriod,
    Snapshot,
    SnapshotCurrency,
    SnapshotPassage,
    SnapshotSource,
    SnapshotValue,
    snapshot_boekjaren,
)
from aimm.run_document import koersformule
from aimm.snapshot import price_factor, recorded


def _analysewaarde(waarde: SnapshotValue, opening: OpeningChoice | None = None) -> SnapshotGetal:
    # De gedeelde kwartaalstand blijft de openingsdatum. Een bericht kan zelf
    # enkele dagen eerder zijn afgesloten dan de uitgelijnde kwartaalsleutel.
    if opening and opening.kind == "kwartaal" and waarde.on_date:
        post = opening.posts.get(waarde.concept)
        if post and post.on_date == waarde.on_date and post.source_date and not post.reason:
            waarde = replace(
                waarde,
                sources=tuple(replace(bron, on_date=post.source_date) for bron in waarde.sources),
            )
    periode: AnalyseDocument | None = None
    if waarde.period is not None:
        periode = {
            "kind": waarde.period.kind,
            "label": waarde.period.label,
            "start": waarde.period.start.isoformat(),
            "end": waarde.period.end.isoformat(),
        }
    bronnen: list[Json] = [
        {
            "bron": bron.source,
            "oorsprong": bron.origin,
            "vindplaats": bron.source_path,
            "waarde": bron.value,
            "datum": None if bron.on_date is None else bron.on_date.isoformat(),
            **(
                {"leasebetalingen_buiten_cfo": bron.lease_outside_cfo}
                if bron.lease_outside_cfo is not None
                else {}
            ),
            **({"bruto_inkoop": bron.gross_buyback} if bron.gross_buyback is not None else {}),
            **({"beschikbaar": bron.available_on.isoformat()} if bron.available_on else {}),
        }
        for bron in waarde.sources
    ]
    handelsdatums = {bron.on_date for bron in waarde.sources if bron.on_date is not None}
    herkomst: AnalyseDocument = {
        "eenheid": waarde.unit,
        "valuta": waarde.currency,
        "oorsprong": waarde.origin,
        **({"regel": waarde.formula} if waarde.formula else {}),
        "bronnen": bronnen,
    }
    if waarde.choice_id is not None:
        herkomst["keuze"] = str(waarde.choice_id)
        herkomst["keuzereden"] = waarde.choice_reason
    return SnapshotGetal(
        "vrije_kasstroom_onderneming"
        if waarde.concept == "vrije_kasstroom_ahold"
        else waarde.concept,
        periode,
        waarde.on_date,
        waarde.value,
        waarde.unit,
        herkomst,
        next(iter(handelsdatums)) if len(handelsdatums) == 1 else None,
    )


WISSELKOERS_ONTBREEKT = "Wisselkoers ontbreekt. Importeer Marktgegevens en maak een nieuw snapshot."


def koers_omgerekend(
    bron: Snapshot, koers: Decimal, valuta: str | None, handelsdag: date | None
) -> tuple[Koersomrekening, AnalyseDocument] | None:
    """Een koers uit dit snapshot in zijn rekenvaluta (Analytics `koers_in_rekenvaluta`, met
    de wisselkoers uit het snapshot), met de herkomst: oorspronkelijke koers, koerseenheid,
    valutapaar, koersdatum, FX-datum en zo nodig de oorzaak. None bij een snapshot van vóór
    spec 11: dat rekent in de valuta van zijn slotkoers, ongewijzigd."""
    snapshotvaluta = bron.currency
    if snapshotvaluta is None:
        return None
    rekenvaluta = snapshotvaluta.calculation.currency
    keuze = price_factor(snapshotvaluta, valuta, handelsdag)
    omrekening = koers_in_rekenvaluta(koers, snapshotvaluta.quote_unit, keuze.factor, keuze.reason)
    return omrekening, {
        "oorspronkelijke_koers": koers,
        "koersvaluta": valuta,
        "koerseenheid": snapshotvaluta.quote_unit,
        "koersdatum": None if handelsdag is None else handelsdag.isoformat(),
        "valutapaar": f"{valuta} → {rekenvaluta}",
        "wisselkoers": omrekening.wisselkoers,
        "fx_datum": keuze.trade_date.isoformat()
        if keuze.source_path and keuze.trade_date
        else None,
        # `oorzaak`, geen `reden`: een herkomst met `reden` leest de run als aanname.
        "oorzaak": omrekening.reden,
    }


def _koersgetal(bron: Snapshot, getal: SnapshotGetal) -> SnapshotGetal | None:
    """Een slotkoers als getal in de rekenvaluta; None als zij niet beschikbaar is (dan zet
    geen analyse haar naast waarden in een andere valuta)."""
    gevonden = koers_omgerekend(
        bron, getal.waarde, cast(str | None, getal.herkomst.get("valuta")), getal.handelsdatum
    )
    if gevonden is None:
        return getal
    omrekening, herkomst = gevonden
    if omrekening.waarde is None:
        return None
    berekening = herkomst["fx_datum"] is not None or herkomst["koerseenheid"] != 1
    return replace(
        getal,
        waarde=omrekening.waarde,
        herkomst={
            **getal.herkomst,
            "valuta": cast(SnapshotCurrency, bron.currency).calculation.currency,
            "omrekening": herkomst,
            **({"oorsprong": "afgeleid", "regel": koersformule(herkomst)} if berekening else {}),
        },
    )


def _jaarkoers(bron: Snapshot, koers: SnapshotSource | None, valuta: str | None) -> Json:
    """De slotkoers op een boekjaareinde voor de historische multiples, in de rekenvaluta;
    zonder wisselkoers `slotkoers` None met de reden."""
    document = bronkoers(koers)
    if document is None or koers is None:
        return document
    gevonden = koers_omgerekend(bron, koers.value, valuta, koers.on_date)
    if gevonden is None:
        return document
    omrekening, herkomst = gevonden
    return {**document, "slotkoers": omrekening.waarde, "omrekening": herkomst}


def p0_weigering(bron: Snapshot) -> str | None:
    """`WISSELKOERS_ONTBREEKT` als dit snapshot geen P0 in zijn rekenvaluta heeft: geen
    slotkoers op de peildatum, of geen omrekening (besluit valuta, punt 5); anders None."""
    koers = next(
        (
            v
            for v in bron.values
            if v.use == "analyse" and v.concept == "slotkoers" and v.on_date == bron.reference_date
        ),
        None,
    )
    if koers is None:
        return WISSELKOERS_ONTBREEKT
    gevonden = koers_omgerekend(
        bron, koers.value, koers.currency, _analysewaarde(koers).handelsdatum
    )
    if gevonden is None or gevonden[0].waarde is not None:
        return None
    return WISSELKOERS_ONTBREEKT


def met_aanvulbewijs(
    passages: tuple[SnapshotPassage, ...],
    bron: Snapshot,
    invoer: SnapshotInvoer,
    aannames: AnalyseDocument,
) -> SnapshotInvoer:
    """Toets nieuwe waarden vóór rekenen én opslaan aan de bewaarde snapshotrevisie."""
    antwoorden = aannames.get("ontbrekende_invoer")
    if not isinstance(antwoorden, dict):
        return replace(invoer, aanvulbewijs={})
    gecontroleerd: dict[str, AnalyseDocument] = {}
    for begrip, item in antwoorden.items():
        if begrip not in invoer.tekorten or not isinstance(item, dict) or "waarde" not in item:
            continue
        fout: str | None = None
        bronbewijs: AnalyseDocument = {}
        try:
            bewijs = item.get("bewijs")
            if not isinstance(bewijs, dict):
                raise ValueError("geen gestructureerd bewijs")
            doel = invoer.tekorten[begrip]
            if "snapshot" in bewijs:
                waarden = invoer.zoek(
                    str(bewijs["snapshot"]),
                    periode=bewijs.get("periode"),
                    datum=str(bewijs["datum"]) if bewijs.get("datum") else None,
                )
                if len(waarden) != 1:
                    raise ValueError("de snapshotverwijzing wijst niet precies één waarde aan")
                getal = waarden[0]
                if (getal.eenheid, getal.herkomst.get("valuta")) != (
                    doel["eenheid"],
                    doel["valuta"],
                ):
                    raise ValueError("de snapshotwaarde heeft een andere eenheid of valuta")
                waarde = getal.waarde
                # Het brongegeven blijft feitelijk; de agent motiveert de overname als aanname.
                bronbewijs = {
                    **bewijs,
                    "bronwaarde": waarde,
                    "bronperiode": getal.periode,
                    "brondatum": getal.datum.isoformat() if getal.datum else None,
                    "herkomst": getal.herkomst,
                    "doel": doel,
                }
            else:
                gecontroleerde_cel = _celbewijs(bron, passages, begrip, doel, bewijs)
                if isinstance(gecontroleerde_cel, str):
                    raise ValueError(gecontroleerde_cel)
                waarde, citaat, revisie = gecontroleerde_cel
                if "revisie" in bewijs and bewijs["revisie"] != str(revisie):
                    raise ValueError("de passageversie wijkt af van het snapshot")
                bronbewijs = {**bewijs, "citaat": citaat, "revisie": str(revisie), "doel": doel}
            if waarde != Decimal(str(item["waarde"])):
                raise ValueError("het bewijs levert een andere waarde")
        except (ValueError, KeyError, InvalidOperation) as error:
            fout = str(error)
        gecontroleerd[begrip] = {
            "antwoord": deepcopy(item),
            "fout": fout,
            "bewijs": bronbewijs,
        }
    return replace(invoer, aanvulbewijs=gecontroleerd)


def _celbewijs(
    bron: Snapshot,
    passages: tuple[SnapshotPassage, ...],
    begrip: str,
    doel: AnalyseDocument,
    bewijs: AnalyseDocument,
) -> tuple[Decimal, str, UUID] | str:
    bron = recorded(bron)
    periode = doel["periode"]
    datum = periode.get("end") if isinstance(periode, dict) else doel["datum"]
    for key, expected in (
        ("concept", begrip),
        ("period", str(datum)),
        ("currency", doel["valuta"]),
        ("unit", doel["eenheid"]),
        ("definition", doel["definitie"]),
    ):
        if key in bewijs and bewijs[key] != expected:
            return f"{key} wijkt af van het bewijsdoel"
    voorstel = TypeAdapter(FigureProposal).validate_python(
        {
            **bewijs,
            "concept": begrip,
            "period": str(datum),
            "currency": doel["valuta"],
        }
    )
    document_id = UUID(str(bewijs["document_id"]))
    if voorstel.added:
        raise ValueError("geef één getoonde cel als onderbouwing")
    target = (
        TypeAdapter(ReportingPeriod).validate_python(periode)
        if isinstance(periode, dict)
        else date.fromisoformat(str(doel["datum"]))
    )
    omzetting = TypeAdapter(MarketConversion).validate_python(bewijs.get("conversion", "geen"))
    return check_snapshot_figure(
        bron, passages, document_id, voorstel, target, conversion=omzetting
    )


def snapshot_invoer(bron: Snapshot) -> SnapshotInvoer:
    """Het snapshot als gewone waarden voor de runopslag, met de boekjaarhistorie. Koersen
    staan in de rekenvaluta van het snapshot (besluit valuta, punten 3 en 5)."""
    bron = recorded(bron)
    meaning = bron.meaning
    if meaning is None:
        raise ValueError("De betekenis van de selectie ontbreekt")
    boekjaren = snapshot_boekjaren(bron)
    koersen = dict(bron.year_end_closes or ())
    p0 = next(
        (
            v
            for v in bron.values
            if v.use == "analyse" and v.concept == "slotkoers" and v.on_date == bron.reference_date
        ),
        None,
    )
    koersvaluta = None if p0 is None else p0.currency
    aandelen_redenen = {
        rij.on_date: reden
        for rij in bron.completeness.combinations
        if rij.concept == "aandelen_uitstaand" and rij.status == "ontbrekend"
        for reden in rij.reasons
        if rij.cause == "splitsing" or rij.on_date == bron.reference_date
    }
    historie: list[AnalyseDocument] = [
        {
            "jaar": periode.label,
            "begin": periode.start.isoformat(),
            "einde": periode.end.isoformat(),
            "koers": _jaarkoers(bron, koersen.get(periode.end), koersvaluta),
            "waarden": {
                "vrije_kasstroom_onderneming" if k == "vrije_kasstroom_ahold" else k: v
                for k, v in _boekjaarwaarden(bron, periode).items()
            },
            "herkomst": {
                waarde.concept: _analysewaarde(waarde).herkomst
                for waarde in bron.analysis_values
                if waarde.period == periode
            },
            **(
                {"aandelen_reden": aandelen_redenen[periode.end]}
                if periode.end in aandelen_redenen
                else {}
            ),
        }
        for periode in boekjaren
    ]
    if historie and bron.p0_shares_reason is not None:
        historie[-1]["p0_aandelen_reden"] = bron.p0_shares_reason
    # De oorzaak die Evidence bij een ontbrekende kwartaalopening noemde (spec 33).
    opening_reden = (
        meaning.opening.reason
        if meaning.opening
        else next(
            (
                reden
                for c in bron.completeness.combinations
                if c.concept == "liquide_middelen"
                and c.on_date == bron.reference_date
                and c.status != "beschikbaar"
                for reden in c.reasons
            ),
            None,
        )
    )
    getallen = (_analysewaarde(waarde, meaning.opening) for waarde in bron.analysis_values)
    invoer = SnapshotInvoer(
        bron.id,
        bron.reference_date,
        tuple(
            getal
            for item in getallen
            if (getal := _koersgetal(bron, item) if item.begrip == "slotkoers" else item)
            is not None
        ),
        boekjaren[-1].end if boekjaren else None,
        tuple(historie),
        opening_reden,
        openingskeuze=meaning.opening,
        gereedheid=dict(meaning.readiness),
        verouderd=meaning.stale,
        peildatum_aandelen_reden=aandelen_redenen.get(bron.reference_date),
        ttm_redenen={
            key: flow.reason
            for key, flow in meaning.opening.flows.items()
            if flow.reason and meaning.opening.kind == "kwartaal"
        }
        if meaning.opening
        else {
            row.concept: reason
            for row in bron.completeness.combinations
            if row.on_date == bron.reference_date
            for reason in row.reasons
            if row.cause == "ttm"
        },
        contract_melding=next(
            (
                reason
                for row in bron.completeness.combinations
                if row.concept == "contractverplichtingen"
                and boekjaren
                and row.on_date == boekjaren[-1].end
                and row.status != "beschikbaar"
                for reason in row.reasons
                if row.cause == "contract"
            ),
            None,
        ),
    )
    tekorten: dict[str, AnalyseDocument] = {}
    # EV-posten zijn alleen nodig voor een EV/EBITDA-verkoop.
    ev = ev_posten_ontbreken(invoer)
    basis = [k for k, status in invoer.gereedheid.items() if blokkeert_oordeel(k, status)]
    for begrip in (*basis, *ev):
        if begrip not in meaning.definitions or begrip == "slotkoers":
            continue
        rij = next(
            (
                r
                for r in bron.completeness.combinations
                if r.concept == begrip and r.obligation == "V"
            ),
            None,
        )
        if rij is not None and not (rij.period or rij.on_date):
            continue
        periode = rij.period if rij else None
        if begrip in ev and boekjaren:
            periode = boekjaren[-1]
        concept = meaning.definitions[begrip]
        tekorten[begrip] = {
            "definitie": concept.definition,
            "eenheid": concept.unit,
            "teken": concept.sign,
            "valuta": (bron.currency.calculation.currency if bron.currency else koersvaluta)
            if concept.unit in {"bedrag", "bedrag_per_aandeel"}
            else None,
            "periode": {
                "kind": periode.kind,
                "start": str(periode.start),
                "end": str(periode.end),
                "label": periode.label,
            }
            if periode
            else None,
            "datum": None if periode else str(rij.on_date if rij else bron.reference_date),
        }
    return replace(invoer, tekorten=tekorten, bron=bron)


def bronkoers(bron: SnapshotSource | None) -> AnalyseDocument | None:
    if bron is None:
        return None
    return {
        "slotkoers": bron.value,
        "bron": bron.source,
        "levering": bron.origin,
        "handelsdatum": bron.on_date.isoformat() if bron.on_date else None,
        "vindplaats": bron.source_path,
    }


def _boekjaarwaarden(snapshot: Snapshot, periode: ReportingPeriod) -> dict[str, Decimal]:
    telt = snapshot.analysis_values
    waarden = {item.concept: item.value for item in telt if item.period == periode}
    # Balansposten in het snapshot hebben een standdatum in plaats van een periode.
    for item in telt:
        if item.on_date != periode.end:
            continue
        # De peildatumaandelen kunnen een eerdere kwartaalstand zijn.
        if (
            item.concept == "aandelen_uitstaand"
            and periode.end == snapshot.reference_date
            and any(
                bron.on_date is not None and bron.on_date < periode.end for bron in item.sources
            )
        ):
            continue
        waarden.setdefault(item.concept, item.value)
    return waarden


@dataclass(frozen=True, slots=True)
class Jaarmultiples:
    jaar: str
    koers: SnapshotSource | None
    multiples: Multiples


@dataclass(frozen=True, slots=True)
class Multiplevergelijking:
    historie: tuple[Jaarmultiples, ...]
    kw_band: AnalyseDocument
    ev_band: AnalyseDocument
    laatste_jaar: str | None
    bij_p0: Multiples
    op_h: Multiples


def analyse_multiples(snapshot: Snapshot, run: Run) -> Multiplevergelijking:
    """Reken de kruistoets bij het tonen met de onveranderlijke snapshotbronnen, met de K/W
    zoals de run haar rekende (`wpa`): alleen voor een run zonder opgeslagen historie."""
    snapshot = recorded(snapshot)
    perioden = snapshot_boekjaren(snapshot)
    koersen = dict(snapshot.year_end_closes or ())
    historie = []
    jaarwaarden: dict[str, Decimal] = {}
    for periode in perioden:
        jaarwaarden = _boekjaarwaarden(snapshot, periode)
        bron = koersen.get(periode.end)
        multiples = historische_multiples(bron.value if bron else None, jaarwaarden, wpa=True)
        historie.append(Jaarmultiples(periode.label, bron, multiples))
    return Multiplevergelijking(
        historie=tuple(historie),
        kw_band=multipleband(
            [
                (item.jaar, waarde)
                for item in historie
                if (waarde := item.multiples.kw.waarde) is not None
            ]
        ),
        ev_band=multipleband(
            [
                (item.jaar, waarde)
                for item in historie
                if item.multiples.ev_ebitda.status == "bruikbaar"
                and (waarde := item.multiples.ev_ebitda.waarde) is not None
            ]
        ),
        laatste_jaar=perioden[-1].label if perioden else None,
        bij_p0=historische_multiples(
            multiplewaarde(run.opgeloste_invoer, "waarden", "p0"), jaarwaarden, wpa=True
        ),
        op_h=multiples_op_h(
            run.uitvoer,
            cast(AnalyseDocument, run.opgeloste_invoer["waarden"]),
            jaarwaarden,
            wpa=True,
        ),
    )


def ev_posten_ontbreken(snapshot: SnapshotInvoer) -> list[str]:
    """De EV-posten die het snapshot voor een EV/EBITDA-verkoop niet draagt (spec 34)."""
    return _los_ev_posten_op({}, snapshot, openingsdatum(snapshot), {})
