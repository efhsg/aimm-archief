"""Leg bij de analyse de gebruikte feiten en de koppelingen naar hun bronnen vast."""

from collections.abc import Callable
from contextlib import suppress
from datetime import date
from decimal import Decimal

from aimm.analysebronnen import Analysebronnen, Feit, Periode, Vindplaats
from aimm.analytics._uitkomsten import _scenarios
from aimm.analytics.run_contracts import Run
from aimm.evidence.contracts import Snapshot, SnapshotValue, snapshot_boekjaren
from aimm.run_document import Document, Json, _decimaal, _koersdatum, _object, verkoopsoort


def p0_waarde(run: Run, snapshot: Snapshot) -> SnapshotValue | None:
    """De snapshotwaarde waarnaar de vastgelegde herkomst van P0 verwijst (ook bij een latere
    snapshotpeildatum); None bij analistinvoer. ValueError bij een verwijzing buiten het
    runsnapshot."""
    herkomst = _object(run.opgeloste_invoer.get("herkomst"), "herkomst")
    bron = _object(herkomst.get("p0", {}), "herkomst.p0")
    verwijzing = bron.get("verwijzing")
    if verwijzing is None:
        return None
    verwezen = _object(verwijzing, "herkomst.p0.verwijzing")
    periode = verwezen.get("periode")
    label = periode.get("label") if isinstance(periode, dict) else periode
    for waarde in snapshot.analysis_values:
        if waarde.concept == verwezen.get("snapshot") and (
            str(waarde.on_date) == verwezen.get("datum")
            if "datum" in verwezen
            else waarde.period is not None and waarde.period.label == label
        ):
            return waarde
    raise ValueError(f"herkomst.p0 verwijst naar {verwezen} buiten het runsnapshot")


def koersvenster(run: Run) -> tuple[date, date]:
    """Het venster van het koersbereik: de 12 maanden tot en met de koersdatum van de run
    (de begindag zelf valt erbuiten)."""
    eind = _koersdatum(_object(run.opgeloste_invoer.get("waarden"), "waarden"))
    jaar = eind.year - 1
    # 29 februari: een jaar eerder bestaat de dag niet; 28 februari is dan de begindag.
    return date(jaar, eind.month, min(eind.day, 28 if eind.month == 2 else eind.day)), eind


def _feit(w: SnapshotValue) -> Feit:
    p = w.period
    dag = p.end if p else w.on_date
    return Feit(
        w.concept,
        Periode(p.kind, p.label, p.start, p.end) if p else None,
        w.on_date,
        w.value,
        w.currency,
        tuple(Vindplaats(b.source, b.origin, b.source_path, b.on_date or dag) for b in w.sources),
        (w.formula or w.notice or "afgeleid uit snapshot") if w.origin == "afgeleid" else None,
    )


def _grens(run: Run) -> str | None:
    afstanden = run.uitvoer.get("grensafstanden")
    if not isinstance(afstanden, dict):
        return None
    raak = []
    for veld in ("koopgrens", "houdprijs"):
        gegevens = _object(afstanden.get(veld), f"grensafstanden.{veld}")
        afstand = _decimaal(gegevens.get("waarde"))
        raak.append(
            gegevens.get("status") == "bruikbaar"
            and afstand is not None
            and afstand.copy_abs() <= Decimal("0.01")
        )
    koop, houd = raak
    return "both" if koop and houd else "buy" if koop else "sell" if houd else None


def _doc(v: Json) -> Document:
    return v if isinstance(v, dict) else {}


def _band(run: Run, soort: str | None, curve: Document) -> tuple[str, ...] | None:
    """Bewaar alleen het pad naar de passende band in de bestaande uitvoer of invoer."""
    if soort not in ("EV/EBITDA", "P/FCFE"):
        return None
    naam = "koers/FCFE" if soort == "P/FCFE" else soort
    band = _doc(_doc(run.uitvoer.get("historie")).get("ev_band")) if soort == "EV/EBITDA" else {}
    pad: tuple[str, ...] = ("uitvoer", "historie", "ev_band")
    extra = _doc(run.opgeloste_invoer.get("aanvullend"))
    invoer = _doc(_doc(extra.get("waarderingsbasis")).get("historische_band"))
    if band.get("laag") is None or band.get("hoog") is None:
        kandidaat = _doc(curve.get("historische_band"))
        maatstaf = kandidaat.get("maatstaf")
        if maatstaf is None:
            maatstaf = invoer.get("maatstaf")
        if kandidaat.get("status") == "bruikbaar" and maatstaf in (soort, naam):
            band = kandidaat
            pad = ("uitvoer", "waardering", "curve", "historische_band")
    if (band.get("laag") is None or band.get("hoog") is None) and invoer.get("maatstaf") in (
        soort,
        naam,
    ):
        band = invoer
        pad = ("opgeloste_invoer", "aanvullend", "waarderingsbasis", "historische_band")
    with suppress(ValueError):
        laag, hoog = _decimaal(band.get("laag")), _decimaal(band.get("hoog"))
        if laag is not None and hoog is not None and laag <= hoog:
            return pad
    return None


def analysebronnen(run: Run, snapshot: Snapshot, passend: bool) -> Analysebronnen:
    p0 = p0_waarde(run, snapshot)
    koers = _doc(_doc(run.opgeloste_invoer.get("herkomst")).get("p0"))
    valuta = koers.get("valuta")
    if not isinstance(valuta, str):
        valuta = (
            (snapshot.currency.calculation.currency if snapshot.currency else None)
            or (p0.currency if p0 else None)
            or "valuta onbekend"
        )
    waarden = snapshot.analysis_values
    feiten: dict[Feit, int] = {}

    def bewaar(w: SnapshotValue) -> int:
        feit = _feit(w)
        return feiten.setdefault(feit, len(feiten))

    prijzen = [bewaar(p0)] if p0 else []
    fx = _doc(koers.get("omrekening"))
    if p0 and fx.get("fx_datum"):
        prijzen.extend(
            bewaar(w) for w in waarden if w.concept == "wisselkoers" and w.on_date == p0.on_date
        )

    jaren = snapshot_boekjaren(snapshot)
    laatste = jaren[-1] if jaren else None
    jaarcijfers = {
        w.concept: bewaar(w)
        for w in waarden
        if laatste
        and w.period == laatste
        and w.concept
        in ("operationele_kasstroom", "capex_totaal", "betaald_dividend", "inkoop_eigen_aandelen")
    }

    def reeks(begrip: str) -> list[SnapshotValue]:
        return sorted(
            (
                w
                for w in waarden
                if w.concept == begrip and w.period and w.period.kind == "boekjaar"
            ),
            key=lambda w: w.period.end if w.period else snapshot.reference_date,
        )

    dividend = next(
        (
            bewaar(w)
            for w in reversed(reeks("betaald_dividend"))
            if w.currency == valuta and w.period and w.period.end <= snapshot.reference_date
        ),
        None,
    )
    omzet = reeks("netto_omzet")
    labels = {w.period.label for w in omzet[-4:] if w.period}
    ebit = {
        w.period.label: bewaar(w)
        for w in reeks("bedrijfsresultaat_ifrs")
        if w.period and w.period.label in labels
    }
    historie = _doc(run.uitvoer.get("historie")).get("boekjaren")
    boekjaren = [_doc(j) for j in historie[-3:]] if isinstance(historie, list) else []
    groei = {str(j.get("jaar")) for j in boekjaren}
    omzetgroei = {w.period.label: bewaar(w) for w in omzet if w.period and w.period.label in groei}
    kasbronnen: dict[str, tuple[int, ...]] = {}
    kasbasis: tuple[int, ...] = ()
    kasstroom: tuple[int, ...] = ()
    if run.calculation_version >= 7:
        kas = [
            w
            for begrip in (
                "operationele_kasstroom",
                "capex_totaal",
                "betaalde_rente_buiten_cfo",
                "leasebetalingen",
            )
            for w in reeks(begrip)[-3:]
        ]
        # Alle componenten krijgen een nummer in begripsvolgorde, ook als een
        # afzonderlijk boekjaar geen bruikbare vrije kasstroom heeft.
        if any(
            _doc(_doc(j.get("maatstaven")).get("cash_fcf")).get("status") == "bruikbaar"
            for j in boekjaren
        ):
            kasbasis = tuple(bewaar(w) for w in kas)
        for jaar in boekjaren:
            m = _doc(_doc(jaar.get("maatstaven")).get("cash_fcf"))
            if m.get("status") == "bruikbaar" and m.get("waarde") is not None:
                kasbronnen[str(jaar["jaar"])] = tuple(
                    bewaar(w) for w in kas if w.period and w.period.label == jaar["jaar"]
                )
    else:
        kasstroom = tuple(bewaar(w) for w in reeks("vrije_kasstroom_ahold")[-3:])

    invoer = _invoerbronnen(run, waarden, bewaar)
    afleidingen = tuple(
        bewaar(w)
        for w in waarden
        if w.origin == "afgeleid" and w.on_date == snapshot.reference_date
    )
    omzet_ids = tuple(bewaar(w) for w in omzet[-4:])
    scenarios = _scenarios(run)
    soort = verkoopsoort(next((s for s in scenarios if s.get("rol") == "basis"), {}))
    curve = _doc(_doc(run.uitvoer.get("waardering")).get("curve"))
    stress = _doc(run.uitvoer.get("stress")).get("rol")
    normen = {verkoopsoort(s) for s in scenarios if s.get("rol") != stress} & {
        "P/FCFE",
        "EV/EBITDA",
    }
    bruikbaar = (
        passend
        and soort in ("P/FCFE", "EV/EBITDA")
        and bool(curve.get("punten"))
        and all(not _decimaal(s.get("gewicht")) or verkoopsoort(s) == soort for s in scenarios)
    )
    return Analysebronnen(
        peildatum=snapshot.reference_date,
        valuta=valuta,
        koersvenster=koersvenster(run),
        boekjaar=laatste.label if laatste else None,
        feiten=tuple(feiten),
        p0=tuple(prijzen),
        omgerekend=bool(fx.get("fx_datum") or fx.get("koerseenheid", 1) != 1),
        dividend=dividend,
        jaarcijfers=jaarcijfers,
        omzet=omzet_ids,
        omzetgroei=omzetgroei,
        ebit=ebit,
        kasstroom=kasstroom,
        kasbasis=kasbasis,
        kasbronnen=kasbronnen,
        invoer=invoer,
        afleidingen=afleidingen,
        grens=_grens(run),
        curve_bruikbaar=bruikbaar,
        norm_passend=normen == {soort},
        verkoopband=_band(run, soort, curve),
    )


def _invoerbronnen(
    run: Run, waarden: tuple[SnapshotValue, ...], bewaar: Callable[[SnapshotValue], int]
) -> dict[str, tuple[int, ...]]:
    invoer: dict[str, tuple[int, ...]] = {}

    def koppel(veld: str, item: Json) -> None:
        refs = _doc(item).get("snapshotwaarden")
        if isinstance(refs, list):
            invoer[veld] = tuple(
                bewaar(w)
                for ref in refs
                if isinstance(ref, dict)
                for w in waarden
                if w.concept == ref.get("snapshot")
                and (
                    str(w.on_date) == ref.get("datum")
                    if "datum" in ref
                    else w.period is not None and w.period.label == ref.get("periode")
                )
            )

    for veld in ("dividend", "inkoop", "uitgifte"):
        koppel(veld, _doc(run.uitvoer.get("uitkeringsrendement")).get(veld))
    basis = _doc(_doc(run.opgeloste_invoer.get("aanvullend")).get("historische_kasbasis"))
    koppel("kasbasis", basis.get(str(_doc(run.uitvoer.get("kasbrugtoets")).get("boekjaar"))))
    rijen = _doc(run.uitvoer.get("alternatieven")).get("rijen")
    if isinstance(rijen, list):
        for i, rij in enumerate(rijen):
            koppel(f"alternatief.{i}", rij)
    return invoer
