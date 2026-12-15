"""Leesprojecties voor het dossier en `aimm analyse toon`."""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, cast
from uuid import UUID

from pydantic import GetPydanticSchema, JsonValue, PlainSerializer

from aimm.analytics import analyse as reken
from aimm.analytics.analyse import (
    VOLGT_BASISLIJN,
    AannamesInBeeld,
    aannames_in_beeld,
    analyse_multiples,
    bronkoers,
    variant_effect,
    verkoopsoort,
)
from aimm.analytics.analyse import getal as _getal
from aimm.analytics.analyse import koopgrens as _koopgrens
from aimm.analytics.analyse import objecten as _objecten
from aimm.analytics.analyse import objectwaarde as _object
from aimm.analytics.analyse import optioneel as _optioneel
from aimm.analytics.analyse import scenarios as _scenarios
from aimm.analytics.contracts import Voorbehoud
from aimm.analytics.run_contracts import Document, Json, Run, Verschil
from aimm.analytics.runs import NORMEN, invoerverschillen, json_waarde
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.broncontrole_opdracht import BroncontroleOpdracht
from aimm.application.broncontrole_opdracht import opdracht as bronopdracht
from aimm.application.use_cases import Dossier, OpenDossier
from aimm.equity_intelligence.contracts import Aanbeveling, Beslissing, Keuze, Uitkomst
from aimm.evidence.contracts import Citation, Snapshot, SnapshotDocument, snapshot_boekjaren
from aimm.evidence.contracts import Document as EvidenceDocument
from aimm.report import Rapportanalyse, Rapportinvoer, volgmoment
from aimm.securities.contracts import Security

RAPPORT_REKENVERSIE = 5

koopstatus = reken.koopstatus
kans_onder_eis = reken.kans_onder_eis


def _api_value(waarde: Json) -> JsonValue:
    if isinstance(waarde, bool):
        return waarde
    if isinstance(waarde, Decimal | int):
        return str(waarde)
    if isinstance(waarde, dict):
        return _api_document(waarde)
    if isinstance(waarde, list):
        return [_api_value(item) for item in waarde]
    return waarde


def _api_document(document: Document) -> dict[str, JsonValue]:
    return {veld: _api_value(waarde) for veld, waarde in document.items()}


# De versiegebonden documenten houden hun sleutels. In JSON blijven getallen decimale tekst.
_opgeslagen_json = GetPydanticSchema(lambda _type, handler: handler.generate_schema(object))
type AnalyseDocument = Annotated[Document, _opgeslagen_json, PlainSerializer(_api_document)]
type AnalyseWaarde = Annotated[Json, _opgeslagen_json, PlainSerializer(_api_value)]


class AnalysisNotFoundError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Aannamepad:
    scenario: str | None
    aanname: str
    jaar: int | None


@dataclass(frozen=True, slots=True)
class AannameReden:
    aannamepad: Aannamepad
    reden: str


@dataclass(frozen=True, slots=True)
class AnalyseSamenvatting:
    id: UUID
    nummer: int
    tijdstip: datetime
    snapshot_id: UUID
    snapshot_peildatum: date
    snapshot_vastgelegd: datetime | None
    rekenversie: int
    modelzone: AnalyseDocument
    koersdatum: date
    p0: Decimal
    valuta: str | None
    q: Decimal
    houdgrens: Decimal | None
    verkoopmethode: str | None
    koopgrens: AnalyseDocument
    irr: AnalyseDocument
    q_bij_p0: str
    ouder_nummer: int | None
    gewijzigde_aannames: tuple[Aannamepad, ...]
    uitkomst: Uitkomst | None
    keuze: Keuze | None


@dataclass(frozen=True, slots=True)
class VariantEffect:
    maat: str
    rol: str | None
    uitkomst: AnalyseDocument
    ongewijzigd: bool


@dataclass(frozen=True, slots=True)
class Invoerverschil:
    pad: str
    aannamepad: Aannamepad
    oud: AnalyseWaarde
    nieuw: AnalyseWaarde


@dataclass(frozen=True, slots=True)
class HistorischMultiple:
    jaar: str
    koers: AnalyseDocument | None
    multiples: AnalyseDocument


@dataclass(frozen=True, slots=True)
class AnalyseMultiples:
    historie: tuple[HistorischMultiple, ...]
    kw_band: AnalyseDocument
    ev_band: AnalyseDocument
    laatste_jaar: str | None
    bij_p0: AnalyseDocument
    op_h: AnalyseDocument


@dataclass(frozen=True, slots=True)
class AnalyseScenario:
    rol: str
    gewicht: Decimal | None
    v0: AnalyseDocument
    p_h: AnalyseDocument
    modelprijs: AnalyseDocument
    irr: AnalyseDocument
    koopgrens: AnalyseDocument
    langetermijnrendement: AnalyseDocument
    indexvergelijking: AnalyseDocument
    gekozen_verkoop: AnalyseDocument | None
    verkoopaanname: AnalyseDocument | None
    verkoopsoort: str | None
    omslagmultiple: AnalyseDocument | None
    multiplemaat: str | None
    eindmultiple: AnalyseDocument | None
    horizonbrug: AnalyseDocument | None
    liquiditeit: tuple[AnalyseDocument, ...]


@dataclass(frozen=True, slots=True)
class Analyse:
    samenvatting: AnalyseSamenvatting
    effect_id: UUID
    snapshot_id: UUID
    ouder_id: UUID | None
    rekenversie: int
    contractversie: str
    methode: AnalyseDocument
    h: int
    n: int
    eigenvermogenskosten: Decimal | None
    p0_bron: AnalyseDocument
    opening: AnalyseDocument
    openingsherkomst: AnalyseDocument
    invoerverantwoording: dict[str, str]
    aanvullingen: AnalyseDocument
    omgekeerde_toets: AnalyseDocument
    gewogen_omslagmultiple: AnalyseDocument | None
    gewogen_multiplemaat: str | None
    omslag_k_e: AnalyseDocument | None
    k_e_zoekinterval: AnalyseDocument | None
    k_e_zoekinterval_bron: AnalyseDocument | None
    stress: AnalyseDocument | None
    p_fcfe_toets: AnalyseDocument | None
    houdgrens: AnalyseDocument
    houdprijs: AnalyseDocument
    modelzone: AnalyseDocument
    zonevergelijking: AnalyseDocument | None
    uitkeringsrendement: AnalyseDocument
    gevoeligheidsraster: AnalyseDocument | None
    omslaggewicht: AnalyseDocument | None
    broncontrole: AnalyseDocument | None
    # Resultaat 1 van de broncontrole-opdracht; None buiten haar voorwaarden.
    broncontrole_opdracht: BroncontroleOpdracht | None
    gevoeligheden: AnalyseWaarde
    scenarios: tuple[AnalyseScenario, ...]
    multiples: AnalyseMultiples
    invoerverschillen: tuple[Invoerverschil, ...]
    effect: tuple[VariantEffect, ...]
    aanbevelingen: tuple[Aanbeveling, ...]
    beslissingen: tuple[Beslissing, ...]
    aanbevelingsopdracht: Aanbevelingsopdracht | None = None
    aannameredenen: tuple[AannameReden, ...] = ()
    basislijnpaden: tuple[str, ...] = ()
    kasrendement_j1: AnalyseDocument | None = None
    kasbrugtoets: AnalyseDocument | None = None
    beslissende_lacunes: tuple[Voorbehoud, ...] | None = None
    # Spec 33: openingsdatum, soort (`kwartaal` of `boekjaareinde`) en de posten die AIMM
    # daaruit vulde; een oudere run kent het veld niet.
    openingsdatum: AnalyseDocument | None = None
    # Spec 36: de vier persoonlijke normen waarmee deze analyse rekende, voor Nieuwe analyse.
    normen: AnalyseDocument | None = None
    normherkomst: AnalyseDocument | None = None
    # Spec 36: de opgeslagen gewogen koopgrens met haar status en valuta, ook als die status
    # niet bruikbaar is; `samenvatting.koopgrens` houdt haar betekenis voor de q-toets.
    opgeslagen_koopgrens: AnalyseDocument | None = None
    # Waarom het aandeel van het snapshot buiten de modelvorm valt; None daarbinnen.
    modelvorm_reden: str | None = None
    # Aannames in beeld: kernaannames naast anker, historie en omslag; ook voor oude runs.
    aannames: AannamesInBeeld | None = None
    # De som van de gewichten van de scenario's met een rendement onder q; ook voor oude runs.
    kans_onder_eis: AnalyseDocument | None = None
    # Het volgmoment van het rapport: periode, uiterlijke datum en drempel; None zonder.
    volgmoment: str | None = None
    geen_oordeel: str | None = None


def _iso_peildatums(toets: Document) -> Document:
    """De peildatums van marktinvoer als ISO-tekst, ook bij bestaande runs; de opgeslagen
    uitvoer blijft gelijk."""
    vast = toets.get("vaste_invoer")
    markt = vast.get("markt") if isinstance(vast, dict) else None
    if not isinstance(vast, dict) or not isinstance(markt, dict):
        return toets

    def iso(bron: Json) -> Json:
        dag = bron.get("peildatum") if isinstance(bron, dict) else None
        if not isinstance(bron, dict) or not isinstance(dag, dict):
            return bron
        peildatum = date(*(int(_getal(dag[veld])) for veld in ("jaar", "maand", "dag")))
        return {**bron, "peildatum": peildatum.isoformat()}

    markt_iso: Document = {veld: iso(bron) for veld, bron in markt.items()}
    return {**toets, "vaste_invoer": {**vast, "markt": markt_iso}}


def _vanaf(run: Run, veld: str, versie: int) -> Document | None:
    """Een opgeslagen uitvoerdocument; een oudere run kent het veld niet."""
    return _optioneel(run.uitvoer.get(veld)) if run.calculation_version >= versie else None


def voorbehouden(waarden: Document) -> tuple[Voorbehoud, ...] | None:
    """Bewaarde voorbehouden als items; een oude run met tekst leest als items zonder bron."""
    lacunes = waarden.get("beslissende_lacunes")
    if lacunes is None:
        return None
    if not isinstance(lacunes, list):
        raise ValueError("Ongeldige beslissende_lacunes in bewaarde run")
    items = []
    for item in lacunes:
        if isinstance(item, str):
            items.append(Voorbehoud(tekst=item))
        elif isinstance(item, dict) and isinstance(item.get("tekst"), str):
            bron = item.get("bron")
            items.append(
                Voorbehoud(tekst=str(item["tekst"]), bron=bron if isinstance(bron, str) else "")
            )
        else:
            raise ValueError("Ongeldige beslissende_lacunes in bewaarde run")
    return tuple(items)


_VOORBEHOUDEN_APART = 12  # vanaf deze rekenversie kopieert de kern geen voorbehouden


def zonder_oude_voorbehouden(run: Run) -> Run:
    """Weergave van een run vóór rekenversie 12 zonder de voorbehouden die de kern in redenen en
    vaste invoer kopieerde; ze staan één keer onder Voorbehouden. De opgeslagen run blijft gelijk.
    """
    if run.calculation_version >= _VOORBEHOUDEN_APART:
        return run
    waarden = run.opgeloste_invoer.get("waarden")
    teksten = {v.tekst for v in voorbehouden(waarden) or ()} if isinstance(waarden, dict) else set()
    if not teksten:
        return run

    def kopie(reden: Json) -> bool:
        return isinstance(reden, str) and (reden in teksten or reden.split(": ", 1)[-1] in teksten)

    def schoon(waarde: Json) -> Json:
        if isinstance(waarde, list):
            return [schoon(item) for item in waarde]
        if not isinstance(waarde, dict):
            return waarde
        uit: Document = {}
        for sleutel, item in waarde.items():
            if sleutel == "beslissende_lacunes":
                uit[sleutel] = []
            elif sleutel == "redenen" and isinstance(item, list):
                over: list[Json] = [r for r in item if not kopie(r)]
                # Een status die alleen op voorbehouden rustte, houdt een verwijzing als reden.
                if item and not over and waarde.get("status") not in (None, "bruikbaar"):
                    over = ["Op grond van de voorbehouden; zie Voorbehouden."]
                uit[sleutel] = over
            else:
                uit[sleutel] = schoon(item)
        return uit

    return replace(run, uitvoer=cast(Document, schoon(run.uitvoer)))


def _aannamepad(run: Run, pad: str) -> Aannamepad:
    scenario, veld = None, pad
    match = re.fullmatch(r"scenarios\[([^\]]+)\](?:\.(.*))?", pad)
    if match:
        scenario, veld = match[1], match[2] or "scenario"
    jaarpad = re.fullmatch(r"jaren\[(\d+)\]\.(.+)", veld)
    bufferpad = re.fullmatch(r"bufferpad\[(\d+)\]", veld)
    if jaarpad or bufferpad:
        peildatum = date.fromisoformat(str(run.opgeloste_invoer["snapshot_peildatum"]))
        if jaarpad:
            return Aannamepad(scenario, jaarpad[2], peildatum.year + int(jaarpad[1]) - 1)
        if bufferpad:
            index = int(bufferpad[1])
            return Aannamepad(scenario, "bufferpad", peildatum.year + index - 1 if index else None)
    return Aannamepad(scenario, veld, None)


def _valuta(run: Run) -> str | None:
    bron = _object(_object(run.opgeloste_invoer["herkomst"])["p0"])
    valuta = bron.get("valuta")
    return valuta if isinstance(valuta, str) else None


def _samenvatting(  # noqa: PLR0913, PLR0917 — de gelezen delen blijven expliciet
    run: Run,
    nummers: dict[UUID, int],
    vastgelegd: dict[UUID, datetime],
    verschillen: tuple[Invoerverschil, ...],
    uitkomst: Uitkomst | None,
    keuze: Keuze | None,
) -> AnalyseSamenvatting:
    waarden = _object(run.opgeloste_invoer["waarden"])
    koersdag = _object(waarden["peildatum"])
    koersdatum = date(*(int(_getal(koersdag[veld])) for veld in ("jaar", "maand", "dag")))
    gewogen = _object(run.uitvoer["gewogen"])
    koopgrens = _koopgrens(gewogen["koopgrens"])
    p0 = _getal(waarden["p0"])
    soorten = {verkoopsoort(scenario) for scenario in _scenarios(run)}
    aannames = dict.fromkeys(
        Aannamepad(v.aannamepad.scenario, v.aannamepad.aanname, None) for v in verschillen
    )
    return AnalyseSamenvatting(
        run.id,
        nummers[run.id],
        run.tijdstip,
        run.snapshot_id,
        date.fromisoformat(str(run.opgeloste_invoer["snapshot_peildatum"])),
        vastgelegd.get(run.snapshot_id),
        run.calculation_version,
        _versieveld(run, "modelzone"),
        koersdatum,
        p0,
        _valuta(run),
        _getal(waarden["q"]),
        None if (houdgrens := waarden.get("houdgrens")) is None else _getal(houdgrens),
        next(iter(soorten)) if len(soorten) == 1 else "gemengd",
        koopgrens,
        _object(gewogen["irr"]),
        koopstatus(run),
        nummers.get(run.ouder_id) if run.ouder_id is not None else None,
        tuple(aannames),
        uitkomst,
        keuze,
    )


def _verschillen(ouder: Run | None, run: Run) -> tuple[Invoerverschil, ...]:
    def projecteer(verschil: Verschil) -> Invoerverschil:
        return Invoerverschil(
            verschil.pad, _aannamepad(run, verschil.pad), verschil.oud, verschil.nieuw
        )

    return () if ouder is None else tuple(map(projecteer, invoerverschillen(ouder, run)))


def _versieveld(run: Run, veld: str) -> Document:
    if run.calculation_version < 4:
        return {"waarde": None, "status": "niet in deze versie", "redenen": []}
    return _object(run.uitvoer[veld])


def _multiples(snapshot: Snapshot, run: Run) -> AnalyseMultiples:
    if run.calculation_version >= 4:
        bewaard = _object(run.uitvoer["historie"])
        jaren = bewaard["boekjaren"]
        if not isinstance(jaren, list):
            raise ValueError("Ongeldige boekjaren in bewaarde analyse")
        laatste_jaar = bewaard["laatste_jaar"]
        return AnalyseMultiples(
            historie=tuple(
                HistorischMultiple(
                    str(jaar["jaar"]), _optioneel(jaar["koers"]), _object(jaar["multiples"])
                )
                for jaar in map(_object, jaren)
            ),
            kw_band=_object(bewaard["kw_band"]),
            ev_band=_object(bewaard["ev_band"]),
            laatste_jaar=None if laatste_jaar is None else str(laatste_jaar),
            bij_p0=_object(bewaard["bij_p0"]),
            op_h=_object(bewaard["op_h"]),
        )

    vergelijking = analyse_multiples(snapshot, run)
    return AnalyseMultiples(
        historie=tuple(
            HistorischMultiple(
                item.jaar, bronkoers(item.koers), _object(json_waarde(item.multiples))
            )
            for item in vergelijking.historie
        ),
        kw_band=vergelijking.kw_band,
        ev_band=vergelijking.ev_band,
        laatste_jaar=vergelijking.laatste_jaar,
        bij_p0=_object(json_waarde(vergelijking.bij_p0)),
        op_h=_object(json_waarde(vergelijking.op_h)),
    )


def _scenario(scenario: Document) -> AnalyseScenario:
    waardering = _object(scenario["waardering"])
    horizon = _object(scenario["horizonrendement"])
    soort = verkoopsoort(scenario)
    gewicht = scenario.get("gewicht")
    return AnalyseScenario(
        rol=str(scenario["rol"]),
        gewicht=None if gewicht is None else _getal(gewicht),
        v0=_object(waardering["v0"]),
        p_h=_object(waardering["p_h"]),
        modelprijs=_object(horizon["modelprijs"]),
        irr=_object(horizon["irr"]),
        koopgrens=_koopgrens(scenario["koopgrens"]),
        langetermijnrendement=_object(scenario["langetermijnrendement"]),
        indexvergelijking=_object(scenario["indexvergelijking"]),
        gekozen_verkoop=_optioneel(scenario.get("gekozen_verkoop")),
        verkoopaanname=_optioneel(scenario.get("verkoopaanname")),
        verkoopsoort=soort,
        omslagmultiple=_optioneel(scenario.get("omslagmultiple")),
        multiplemaat=soort if soort in {"EV/EBITDA", "P/FCFE"} else None,
        eindmultiple=_optioneel(scenario.get("eindmultiple")),
        horizonbrug=_optioneel(scenario.get("horizonbrug")),
        liquiditeit=_objecten(scenario.get("liquiditeit", [])),
    )


def analysenummers(runs: tuple[Run, ...]) -> dict[UUID, int]:
    """Analysenummers: de oudste overgebleven analyse is nr. 1."""
    return {run.id: nummer for nummer, run in enumerate(reversed(runs), start=1)}


def analyses(open_dossier: OpenDossier, effect_id: UUID) -> tuple[AnalyseSamenvatting, ...]:
    with open_dossier() as dossier:
        security = dossier.securities.get_security(effect_id)
        vastgelegd = {s.id: s.recorded_at for s in dossier.evidence.snapshots(security.company_id)}
        runs = dossier.analytics.voor_effect(effect_id)
        nummers = analysenummers(runs)
        runs = tuple(map(zonder_oude_voorbehouden, runs))
        per_id = {run.id: run for run in runs}
        run_ids = tuple(per_id)
        uitkomsten = dossier.equity_intelligence.latest_outcomes(run_ids)
        keuzes = dossier.equity_intelligence.latest_choices(run_ids)
        return tuple(
            _samenvatting(
                run,
                nummers,
                vastgelegd,
                _verschillen(per_id.get(run.ouder_id) if run.ouder_id else None, run),
                uitkomsten.get(run.id),
                keuzes.get(run.id),
            )
            for run in runs
        )


def dossier_run(dossier: Dossier, run_id: UUID, effect_id: UUID | None = None) -> Run:
    try:
        run = dossier.analytics.toon(run_id)
    except ValueError as error:
        raise AnalysisNotFoundError(str(error)) from error
    if effect_id is not None and effect_id != run.effect_id:
        raise AnalysisNotFoundError(f"Run {run_id} bestaat niet bij dit effect")
    return run


@dataclass(frozen=True, slots=True)
class Rapportbron:
    """De gekozen versies uit één lezing, ook bruikbaar buiten de transactie."""

    security: Security
    run: Run
    snapshot: Snapshot
    aanbeveling: Aanbeveling | None = None
    citaten: Mapping[UUID, Citation] = field(default_factory=dict)
    documenten: Mapping[UUID, EvidenceDocument | SnapshotDocument] = field(default_factory=dict)
    aanbeveling_aanwezig: bool = False
    opdracht: Aanbevelingsopdracht | None = None

    def invoer(self) -> Rapportinvoer:
        run = zonder_oude_voorbehouden(self.run)
        snapshot = self.snapshot
        beeld = run.presentatie
        if beeld is None:
            # Alleen oudere analyses missen de vastgelegde volggegevens.
            zone = _object(run.uitvoer["modelzone"]).get("waarde")
            label = zone if isinstance(zone, str) else None
            prijzen = reken.volgprijzen(run) if label else {}
            grenzen = reken.volggrenzen(run, label, prijzen)
            dichtstbij = reken.dichtstbij(run) if label is None else ()
            bericht = reken.bericht(run, snapshot.calendar or ())
            bereik, reden = reken.koersbereik(run, snapshot)
            if bereik and bereik.listing_id not in {n.id for n in self.security.listings}:
                bereik, reden = None, "de historische notering is niet herleidbaar"
        else:
            prijzen, grenzen = beeld.volgprijzen, beeld.grenzen
            dichtstbij, bericht = beeld.dichtstbij, beeld.bericht
            bereik, reden = beeld.bereik, beeld.bereik_reden
        jaren = snapshot_boekjaren(snapshot)
        return Rapportinvoer(
            notering=run.notering
            or (self.security.name, self.security.symbol, self.security.exchange),
            valuta=snapshot.currency.calculation.currency if snapshot.currency else None,
            run=Rapportanalyse(
                run.id, run.opgeloste_invoer, run.uitvoer, run.calculation_version, run.geen_oordeel
            ),
            snapshot=snapshot,
            p0_bron=reken.p0_waarde(run, snapshot),
            boekjaar=jaren[-1] if jaren else None,
            voorbehouden=voorbehouden(_object(run.opgeloste_invoer["waarden"])) or (),
            koersvenster=reken.koersvenster(run),
            koersbereik=bereik,
            koersbereik_reden=reden,
            volgprijzen=prijzen,
            bericht=bericht,
            grenzen=grenzen,
            dichtstbij=dichtstbij,
            curve_passend=reken.curve_passend(run),
            aanbeveling=self.aanbeveling,
            citaten=self.citaten,
            documenten=self.documenten,
            aanbeveling_aanwezig=self.aanbeveling_aanwezig,
            opdracht=self.opdracht,
        )


def volgmoment_van(security: Security, run: Run, snapshot: Snapshot) -> str | None:
    if run.calculation_version < RAPPORT_REKENVERSIE:
        return None
    try:
        return volgmoment(Rapportbron(security, run, snapshot).invoer())
    except ValueError, KeyError, TypeError, ArithmeticError:
        return None


def analyse(open_dossier: OpenDossier, run_id: UUID, *, effect_id: UUID | None = None) -> Analyse:
    with open_dossier() as dossier:
        return analyse_in_dossier(dossier, run_id, effect_id=effect_id)


def analyse_in_dossier(dossier: Dossier, run_id: UUID, *, effect_id: UUID | None = None) -> Analyse:
    """Bouw het antwoord binnen de transactie van de aanroeper."""
    run = zonder_oude_voorbehouden(dossier_run(dossier, run_id, effect_id))
    # Lees beslissingen eerst: elk zichtbaar advies-ID moet ook in het vervolgresultaat staan.
    beslissingen = dossier.equity_intelligence.decisions(run_id) if effect_id else ()
    aanbevelingen = dossier.equity_intelligence.recommendations(run_id) if effect_id else ()
    opdracht = dossier.opdrachten.laatste(run_id) if dossier.opdrachten else None
    nummers = analysenummers(dossier.analytics.voor_effect(run.effect_id))
    ouder = None if run.ouder_id is None else dossier_run(dossier, run.ouder_id)
    security = dossier.securities.get_security(run.effect_id)
    snapshot = dossier.evidence.snapshot(security.company_id, run.snapshot_id)
    verschillen = _verschillen(ouder, run)
    waarden = _object(run.opgeloste_invoer["waarden"])
    herkomst = _object(run.opgeloste_invoer["herkomst"])
    basislijnpaden = {
        pad
        for pad, info in herkomst.items()
        if pad.startswith("scenarios[")
        and isinstance(info, dict)
        and info.get("bron") == "basislijn"
    }
    uitvoer = run.uitvoer
    scenarios = tuple(map(_scenario, _scenarios(run)))
    stress = _optioneel(uitvoer.get("stress"))
    stressrol = stress.get("rol") if stress else None
    maten = {s.multiplemaat for s in scenarios if s.multiplemaat is not None and s.rol != stressrol}
    gewogen = _optioneel(uitvoer.get("gewogen_omslagmultiple"))
    return Analyse(
        samenvatting=_samenvatting(
            run,
            nummers,
            {snapshot.id: snapshot.recorded_at},
            verschillen,
            aanbevelingen[0].uitkomst if aanbevelingen else None,
            beslissingen[0].keuze if beslissingen else None,
        ),
        effect_id=run.effect_id,
        snapshot_id=run.snapshot_id,
        ouder_id=run.ouder_id,
        rekenversie=run.calculation_version,
        contractversie=run.contractversie,
        methode=_object(waarden["methode"]),
        h=int(_getal(waarden["h"])),
        n=int(_getal(waarden["n"])),
        eigenvermogenskosten=_getal(uitvoer["eigenvermogenskosten"])
        if uitvoer["eigenvermogenskosten"] is not None
        else None,
        p0_bron=_object(herkomst["p0"]),
        geen_oordeel=run.geen_oordeel,
        opening=_object(waarden["opening"]),
        openingsherkomst={
            veld: _object(herkomst[f"opening.{veld}"]) for veld in _object(waarden["opening"])
        },
        invoerverantwoording=cast(
            dict[str, str], run.opgeloste_invoer.get("invoerverantwoording", {})
        ),
        aanvullingen={
            pad.removeprefix("ontbrekende_invoer."): info
            for pad, info in herkomst.items()
            if pad.startswith("ontbrekende_invoer.")
        },
        omgekeerde_toets=_iso_peildatums(_object(uitvoer["omgekeerde_toets"])),
        gewogen_omslagmultiple=gewogen,
        gewogen_multiplemaat=(
            next(iter(maten))
            if gewogen is not None
            and gewogen["status"] != "niet van toepassing"
            and len(maten) == 1
            else None
        ),
        omslag_k_e=_optioneel(uitvoer.get("omslag_k_e")),
        k_e_zoekinterval=_optioneel(waarden.get("k_e_zoekinterval")),
        k_e_zoekinterval_bron=_optioneel(herkomst.get("k_e_zoekinterval")),
        stress=stress,
        p_fcfe_toets=_optioneel(uitvoer.get("p_fcfe_toets")),
        houdgrens=_versieveld(run, "houdgrens"),
        houdprijs=_versieveld(run, "houdprijs"),
        modelzone=_versieveld(run, "modelzone"),
        zonevergelijking=_optioneel(uitvoer.get("zonevergelijking")),
        uitkeringsrendement=_versieveld(run, "uitkeringsrendement"),
        gevoeligheidsraster=(
            _optioneel(uitvoer.get("gevoeligheidsraster")) if run.calculation_version >= 8 else None
        ),
        omslaggewicht=(
            _optioneel(uitvoer.get("omslaggewicht")) if run.calculation_version >= 8 else None
        ),
        broncontrole=_optioneel(uitvoer.get("broncontrole"))
        if run.calculation_version >= 9
        else None,
        broncontrole_opdracht=bronopdracht(dossier, run),
        gevoeligheden=(
            uitvoer["gevoeligheden"]
            if run.calculation_version >= 4
            else _versieveld(run, "gevoeligheden")
        ),
        scenarios=scenarios,
        multiples=_multiples(snapshot, run),
        volgmoment=volgmoment_van(security, run, snapshot),
        invoerverschillen=verschillen,
        effect=()
        if ouder is None
        else tuple(
            VariantEffect(e.maat, e.rol, e.uitkomst, e.ongewijzigd)
            for e in variant_effect(ouder, run)
        ),
        aanbevelingen=aanbevelingen,
        beslissingen=beslissingen,
        aanbevelingsopdracht=opdracht,
        basislijnpaden=tuple(sorted(basislijnpaden)),
        aannameredenen=tuple(
            AannameReden(_aannamepad(run, pad), reden)
            for pad, info in herkomst.items()
            if isinstance(info, dict)
            and isinstance(
                reden := info.get("reden", VOLGT_BASISLIJN if pad in basislijnpaden else None), str
            )
        ),
        kasrendement_j1=_vanaf(run, "kasrendement_j1", 6),
        kasbrugtoets=_vanaf(run, "kasbrugtoets", 7),
        beslissende_lacunes=voorbehouden(waarden),
        openingsdatum=_optioneel(run.opgeloste_invoer.get("openingsdatum")),
        normen={pad: waarden.get(pad) for pad in NORMEN},
        normherkomst={pad: herkomst[pad] for pad in NORMEN if pad in herkomst},
        opgeslagen_koopgrens={
            **_object(_object(uitvoer["gewogen"])["koopgrens"]),
            "valuta": _valuta(run),
        },
        modelvorm_reden=snapshot.model_scope_reason,
        aannames=aannames_in_beeld(run, snapshot, basislijnpaden, aanbevelingen),
        kans_onder_eis=run.presentatie.kans_onder_eis
        if run.presentatie
        else kans_onder_eis(scenarios, _getal(waarden["q"])),
    )
