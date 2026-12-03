"""De eerste analyse: snapshot lezen, buiten de transactie schrijven en via analyse_run toetsen."""

import json
import threading
from contextlib import nullcontext
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Context, Decimal, localcontext
from uuid import UUID, uuid4

from aimm.analytics.run_contracts import Beslisprofiel, Document, Run, SnapshotInvoer
from aimm.analytics.runs import los_op
from aimm.application import eerste_analyse_herstel, use_cases
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht, AdviesSchrijver
from aimm.application.aanbevelingsopdracht import start_in_dossier
from aimm.application.eerste_analyse_contracts import EersteAnalyseOpdracht, EersteAnalyseStand
from aimm.application.eerste_analyse_prompt import K_E_ZOEKINTERVAL_INSTRUCTIE, SCHEMA, vraag
from aimm.application.marktimport_contracts import MARKTNAMEN
from aimm.application.use_cases import Dossier, OpenDossier


class EersteAnalyseHerstel:
    """Sluit opdrachten uit het vorige API-proces af, zoals FigureRunRecovery.

    De grens vervalt pas na de commit; een lees- of startrequest kan een mislukte
    opstartcontrole opnieuw proberen zonder opdrachten uit dit proces af te sluiten.
    """

    def __init__(self) -> None:
        self._gestart_voor: datetime | None = None
        self._lock = threading.Lock()

    def start(self, now: datetime) -> None:
        with self._lock:
            self._gestart_voor = now

    def recover(self, open_dossier: OpenDossier) -> int:
        with self._lock:
            if self._gestart_voor is None:
                return 0
            with open_dossier() as dossier:
                if dossier.eerste_analyses is None:
                    raise ValueError("Opdrachtopslag ontbreekt")
                aantal = dossier.eerste_analyses.onderbreek(self._gestart_voor)
            self._gestart_voor = None
            return aantal


def stand(open_dossier: OpenDossier, effect_id: UUID) -> EersteAnalyseStand:
    with open_dossier() as dossier:
        security = dossier.securities.get_security(effect_id)
        snapshots = dossier.evidence.snapshots(security.company_id)
        nieuwste = max(snapshots, key=lambda s: s.recorded_at, default=None)
        if dossier.eerste_analyses is None:
            raise ValueError("Opdrachtopslag ontbreekt")
        return EersteAnalyseStand(
            None if nieuwste is None else nieuwste.id,
            None if nieuwste is None else nieuwste.reference_date,
            dossier.eerste_analyses.laatste(effect_id),
        )


def start(open_dossier: OpenDossier, effect_id: UUID, provider: str) -> EersteAnalyseOpdracht:
    with open_dossier() as dossier:
        security = dossier.securities.get_security(effect_id)
        snapshots = dossier.evidence.snapshots(security.company_id)
        if not snapshots:
            raise ValueError("Maak eerst een snapshot")
        nieuwste = max(snapshots, key=lambda s: s.recorded_at)
        opdracht = EersteAnalyseOpdracht(
            effect_id, nieuwste.id, uuid4(), datetime.now(UTC), "bezig", None, provider
        )
        if dossier.eerste_analyses is None:
            raise ValueError("Opdrachtopslag ontbreekt")
        dossier.eerste_analyses.start(opdracht)
        # De upsert houdt hetzelfde rijslot als de afronding. Controleer pas daarna,
        # zodat een overlappende start geen inmiddels afgeronde analyse kan vervangen.
        if dossier.analytics.voor_effect(effect_id):
            raise ValueError("Dit aandeel heeft al een analyse")
        return opdracht


def _met_reden(waarde: object) -> bool:
    return (
        isinstance(waarde, dict)
        and set(waarde) == {"waarde", "reden"}
        and isinstance(waarde["reden"], str)
        and bool(waarde["reden"].strip())
    )


def _waarde(waarde: object) -> object:
    return waarde["waarde"] if isinstance(waarde, dict) and _met_reden(waarde) else waarde


def _dividendeenheden(inhoud: Document, nummer: int) -> list[str]:
    """Toets de AI-eenheid vóór vertaling naar het ongewijzigde runcontract."""
    jaren = _waarde(inhoud.get("jaren"))
    if not isinstance(jaren, list):
        return []  # De gewone analysevalidatie meldt de ongeldige jaarinvoer.
    fouten = []
    for jaar_nr, item in enumerate(jaren, 1):
        jaar = _waarde(item)
        if not isinstance(jaar, dict):
            continue
        dividend = jaar.get("dividendvloer")
        if (
            not isinstance(dividend, dict)
            or dividend.get("eenheid") != "bedrag_per_aandeel"
            or set(dividend)
            not in (
                {"waarde", "eenheid"},
                {"waarde", "eenheid", "reden"},
            )
        ):
            fouten.append(
                f"scenario {nummer}.jaren[{jaar_nr}].dividendvloer vereist "
                '{"waarde": getal, "eenheid": "bedrag_per_aandeel"}, eventueel met reden; '
                "de kern vermenigvuldigt dit met de aandelen op jaarultimo. "
                "Een totaaldividend is geen bedrag per aandeel."
            )
            continue
        # Bewaar een eventuele bronreden in de bestaande aannamevorm.
        jaar["dividendvloer"] = (
            {"waarde": dividend["waarde"], "reden": dividend["reden"]}
            if "reden" in dividend
            else dividend["waarde"]
        )
    return fouten


def _aannames(basis: Document, peildatum: str) -> Document:
    # Behoud de getaltypen en laat de eenheidsvertaling alleen de kopie wijzigen.
    aannames = deepcopy(basis)
    fouten = []
    if aannames.get("p0") != {"snapshot": "slotkoers", "datum": peildatum}:
        fouten.append("p0 vereist de slotkoers op de snapshotpeildatum")
    opening = aannames.get("opening")
    aandelen = opening.get("aandelen") if isinstance(opening, dict) else None
    if not isinstance(aandelen, dict) or aandelen.get("snapshot") != "aandelen_uitstaand":
        fouten.append("opening.aandelen vereist een snapshotverwijzing naar aandelen_uitstaand")
    for veld in ("markt", "q", "houdgrens", "verliesbudget", "concentratiegrens"):
        if veld in aannames:
            fouten.append(f"Laat {veld} weg; AIMM leest het snapshot en het beslisprofiel")
    if not _met_reden(aannames.get("methode")):
        fouten.append("methode vereist een waarde met een reden")
    scenarios = aannames.get("scenarios")
    if isinstance(scenarios, list):
        for nummer, scenario in enumerate(scenarios, 1):
            if not _met_reden(scenario):
                fouten.append(f"scenario {nummer} vereist een waarde met een reden")
                continue
            inhoud = scenario.get("waarde") if isinstance(scenario, dict) else None
            if not isinstance(inhoud, dict) or not _met_reden(inhoud.get("gewicht")):
                fouten.append(f"scenario {nummer}: gewicht vereist een waarde met een bronreden")
            if isinstance(inhoud, dict):
                fouten.extend(_dividendeenheden(inhoud, nummer))
    if fouten:
        raise ValueError("\n".join(fouten))
    return aannames


def _dividendschaal(aannames: Document, snapshot: SnapshotInvoer, profiel: Beslisprofiel) -> None:
    """Herken een evidente totaalschaal, los van de financierbaarheid van de run.

    Honderd jaaromzetten laat ook uitzonderlijke uitkeringen ruim toe. We toetsen
    iedere vloer bij dezelfde openingsaandelen, zonder toekomstige aandelenmutaties
    of een tweede snapshotoplosser. Dit is een schaalreferentie, geen dividendplafond
    voor de rekenkern; alleen gegenereerde eerste analyses doorlopen deze controle.
    """
    invoer, _ = los_op(aannames, snapshot, profiel)
    opening = invoer.opening
    fouten = []
    with localcontext(Context(prec=34)):
        grens = Decimal(100) * opening.omzet
        for scenario in invoer.scenarios:
            for jaar_nr, jaar in enumerate(scenario.jaren, 1):
                totaal = jaar.dividendvloer * opening.aandelen
                if totaal > grens:
                    fouten.append(
                        f"scenario {scenario.rol}.jaren[{jaar_nr}].dividendvloer="
                        f"{jaar.dividendvloer:f}: verwacht bedrag_per_aandeel; "
                        f"bij opening.aandelen={opening.aandelen:f} stuks volgt "
                        f"totaaldividend={totaal:f} valuta-eenheden. "
                        f"Schaalreferentie uit dezelfde opgeloste snapshotinvoer: "
                        f"opening.omzet={opening.omzet:f} valuta-eenheden per jaar; "
                        f"grens=100 * opening.omzet={grens:f}. "
                        "Evidente schaalverwisseling: leid een bedrag per aandeel af "
                        "als de bron een totaaldividend noemt."
                    )
    if fouten:
        raise ValueError("\n".join(fouten))


def _afronden(dossier: Dossier, opdracht: EersteAnalyseOpdracht) -> Aanbevelingsopdracht | None:
    if dossier.eerste_analyses is None:
        raise ValueError("Opdrachtopslag ontbreekt")
    actief = dossier.eerste_analyses.laatste(opdracht.effect_id, lock=True)
    if actief is None or actief.id != opdracht.id or actief.status != "bezig":
        return None
    runs = dossier.analytics.voor_effect(opdracht.effect_id)
    run_id = runs[0].id if runs else None
    dossier.eerste_analyses.bewaar(
        replace(opdracht, status="gereed" if run_id is not None else "mislukt", run_id=run_id)
    )
    return start_in_dossier(dossier, run_id, opdracht.provider) if run_id is not None else None


def _herstelreden(run: Run) -> str | None:
    zone = run.uitvoer.get("modelzone")
    redenen = []
    if isinstance(zone, dict) and zone.get("status") != "bruikbaar":
        redenen.append(
            "Modelzone niet bruikbaar: " + json.dumps(zone, default=str, ensure_ascii=False)
        )
    scenarios = run.uitvoer.get("scenarios")
    for scenario in scenarios if isinstance(scenarios, list) else []:
        if not isinstance(scenario, dict):
            continue
        verkoop = scenario.get("gekozen_verkoop")
        if isinstance(verkoop, dict) and verkoop.get("status") != "bruikbaar":
            redenen.append(
                f"Verkoopwaardering {scenario.get('rol')} niet bruikbaar: "
                + json.dumps(verkoop, default=str, ensure_ascii=False)
            )
    return "\n".join(redenen) if redenen else None


def uitvoer(
    open_dossier: OpenDossier,
    opdracht: EersteAnalyseOpdracht,
    schrijver: AdviesSchrijver,
) -> Aanbevelingsopdracht | None:
    """Bewaar bij gereed ook de aanbevelingsopdracht; de aanroeper voert haar daarna uit."""
    versie, model = None, None
    try:
        with open_dossier() as dossier:
            security = dossier.securities.get_security(opdracht.effect_id)
            snapshot = dossier.evidence.snapshot(security.company_id, opdracht.snapshot_id)
            ontbrekend = dossier.evidence.missing_snapshot_market_concepts(snapshot)
            if ontbrekend:
                raise ValueError(
                    "Marktgegevens ontbreken: "
                    + ", ".join(MARKTNAMEN[c.key] for c in ontbrekend)
                    + ". Importeer ze in Bedrijfsdata en maak een nieuw snapshot."
                )
            profiel = dossier.analytics.profiel()
            snapshotwaarden = use_cases.snapshot_invoer(dossier, snapshot)
            passages = dossier.evidence.aanbevelingspassages(security.id, snapshot.reference_date)
            documenten = {str(d.id): d.filename for d in dossier.evidence.documents(security.id)}
        prompt = vraag(snapshot, profiel, passages, documenten, snapshotwaarden)
        basis: Document | None = None
        for poging in range(3):
            schema = SCHEMA if basis is None else eerste_analyse_herstel.SCHEMA
            beurt = schrijver.read_json(schema, prompt)
            versie, model = beurt.cli_version, beurt.model
            if beurt.reason:
                raise ValueError(beurt.reason)
            try:
                basis = (
                    eerste_analyse_herstel.lees_basis(beurt.output)
                    if basis is None
                    else eerste_analyse_herstel.pas_toe(basis, beurt.output)
                )
                aannames = _aannames(basis, snapshot.reference_date.isoformat())
                _dividendschaal(aannames, snapshotwaarden, profiel)
                with open_dossier() as dossier:
                    if dossier.eerste_analyses is None:
                        raise ValueError("Opdrachtopslag ontbreekt")
                    actief = dossier.eerste_analyses.laatste(opdracht.effect_id, lock=True)
                    if actief is None or actief.id != opdracht.id or actief.status != "bezig":
                        return None
                    made = use_cases.analyse_run(
                        lambda: nullcontext(dossier),
                        aannames,
                        effect_id=opdracht.effect_id,
                        snapshot_id=opdracht.snapshot_id,
                    )
                    herstel = _herstelreden(made.run)
                    bijgewerkt = replace(opdracht, cli_versie=versie, model=model)
                    if herstel and poging < 2:
                        dossier.eerste_analyses.bewaar(replace(bijgewerkt, run_id=made.run.id))
                        aanbeveling = None
                    else:
                        aanbeveling = _afronden(dossier, bijgewerkt)
                if herstel and poging < 2:
                    raise ValueError(
                        herstel + ". Werk naar een bruikbare uitkomst met onderbouwde aannames."
                    )
                return aanbeveling
            except ValueError as error:
                if poging == 2:
                    raise
                prompt += (
                    "\nVorige uitvoer:\n"
                    + json.dumps(beurt.output, default=str)
                    + "\nAlle weigeringen van deze poging:\n"
                    + str(error)
                    + (
                        "\n" + K_E_ZOEKINTERVAL_INSTRUCTIE
                        if "k_e_zoekinterval" in str(error)
                        else ""
                    )
                    + (
                        "\nLever het volledige verbeterde aannamebestand opnieuw."
                        if basis is None
                        else eerste_analyse_herstel.INSTRUCTIE
                    )
                )
    except Exception as error:
        reden = str(error) if isinstance(error, ValueError) else "Eerste analyse afgebroken"
        with open_dossier() as dossier:
            return _afronden(
                dossier,
                replace(
                    opdracht,
                    reden=reden,
                    cli_versie=versie,
                    model=model,
                ),
            )
    return None
