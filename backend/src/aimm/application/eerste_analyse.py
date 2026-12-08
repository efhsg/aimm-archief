"""De eerste analyse: snapshot lezen, buiten de transactie schrijven en via analyse_run toetsen."""

import json
from contextlib import nullcontext
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from decimal import Context, Decimal, localcontext
from typing import cast
from uuid import UUID, uuid4

from aimm.analytics.contracts import Invoer
from aimm.analytics.run_contracts import Beslisprofiel, Document, Json, Run, SnapshotInvoer
from aimm.analytics.run_output import bereken_kasbrug
from aimm.analytics.runs import json_tekst, los_op
from aimm.application import eerste_analyse_herstel, use_cases
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht, AdviesSchrijver
from aimm.application.aanbevelingsopdracht import start_in_dossier
from aimm.application.eerste_analyse_contracts import (
    HERSTARTREDEN,
    EersteAnalyseOpdracht,
    EersteAnalyseStand,
    Horizon,
    Kasbrugreden,
    Overigereden,
)
from aimm.application.eerste_analyse_prompt import K_E_ZOEKINTERVAL_INSTRUCTIE, SCHEMA, vraag
from aimm.application.eerste_analyse_voortgang import (
    METINGEN,
    Stappen,
    kasbrugreden,
    medianen,
    verwachting,
)
from aimm.application.use_cases import Dossier, OpenDossier
from aimm.evidence.api import concepts
from aimm.evidence.contracts import Snapshot


class _VervangenError(Exception):
    """Een nieuwere opdracht verving deze tijdens haar beurt."""


def stand(open_dossier: OpenDossier, effect_id: UUID) -> EersteAnalyseStand:
    with open_dossier() as dossier:
        security = dossier.securities.get_security(effect_id)
        snapshots = dossier.evidence.snapshots(security.company_id)
        nieuwste = max(snapshots, key=lambda s: s.recorded_at, default=None)
        opslag = dossier.eerste_analyses
        if opslag is None:
            raise ValueError("Opdrachtopslag ontbreekt")
        opdracht = opslag.laatste(effect_id)
        stappen = () if opdracht is None else opslag.stappen(opdracht.id)
        verwacht = (
            verwachting(stappen, medianen(opslag.duren(METINGEN)), datetime.now(UTC))
            if opdracht is not None and opdracht.status == "bezig"
            else None
        )
        return EersteAnalyseStand(
            None if nieuwste is None else nieuwste.id,
            None if nieuwste is None else nieuwste.reference_date,
            opdracht,
            None
            if opdracht is None
            else next((s.reference_date for s in snapshots if s.id == opdracht.snapshot_id), None),
            stappen,
            verwacht,
        )


def start(
    open_dossier: OpenDossier, effect_id: UUID, provider: str, horizon: Horizon = 5
) -> EersteAnalyseOpdracht:
    return start_met_peildatum(open_dossier, effect_id, provider, horizon)[0]


def _alleen_tussenruns(runs: tuple[Run, ...], run_id: UUID | None) -> bool:
    tussenrun = next((run for run in runs if run.id == run_id), None)
    if tussenrun is None:
        return False
    # Een oude opdracht koppelde alleen haar laatste tussenrun. Die rij zelf bewijst
    # ook zonder herkomstmarkering dat de opdracht haar vóór de herstart gebruikte.
    herkomst = tussenrun.eerste_analyse_id or tussenrun.id
    return all(herkomst in (run.id, run.eerste_analyse_id) for run in runs)


def start_met_peildatum(
    open_dossier: OpenDossier, effect_id: UUID, provider: str, horizon: Horizon = 5
) -> tuple[EersteAnalyseOpdracht, date]:
    """Start de opdracht met haar horizon en geef ook de peildatum van precies het gekozen
    snapshot."""
    with open_dossier() as dossier:
        security = dossier.securities.get_security(effect_id)
        snapshots = dossier.evidence.snapshots(security.company_id)
        if not snapshots:
            raise ValueError("Maak eerst een snapshot")
        nieuwste = max(snapshots, key=lambda s: s.recorded_at)
        opslag = dossier.eerste_analyses
        if opslag is None:
            raise ValueError("Opdrachtopslag ontbreekt")
        vorige = opslag.laatste(effect_id, lock=True)
        tussenrun_id = (
            vorige.run_id
            if vorige and vorige.status == "mislukt" and vorige.reden == HERSTARTREDEN
            else None
        )
        opdracht = EersteAnalyseOpdracht(
            effect_id,
            nieuwste.id,
            uuid4(),
            datetime.now(UTC),
            "bezig",
            None,
            provider,
            run_id=tussenrun_id,
            horizon=horizon,
        )
        opslag.start(opdracht)
        # De upsert houdt hetzelfde rijslot als de afronding. Controleer pas daarna,
        # zodat een overlappende start geen inmiddels afgeronde analyse kan vervangen.
        runs = dossier.analytics.voor_effect(effect_id)
        if runs and not _alleen_tussenruns(runs, tussenrun_id):
            raise ValueError("Dit aandeel heeft al een analyse")
        return opdracht, nieuwste.reference_date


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


def _aannames(basis: Document, peildatum: str, horizon: int = 5) -> Document:
    # Behoud de getaltypen en laat de eenheidsvertaling alleen de kopie wijzigen.
    aannames = deepcopy(basis)
    # De belegger koos de horizon (spec 36); `los_op` rekent met deze h.
    aannames["h"] = horizon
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


def _dividendschaal(
    aannames: Document, snapshot: SnapshotInvoer, profiel: Beslisprofiel
) -> tuple[Invoer, Document]:
    """Herken een evidente totaalschaal, los van de financierbaarheid van de run.

    Honderd jaaromzetten laat ook uitzonderlijke uitkeringen ruim toe. We toetsen
    iedere vloer bij dezelfde openingsaandelen, zonder toekomstige aandelenmutaties
    of een tweede snapshotoplosser. Dit is een schaalreferentie, geen dividendplafond
    voor de rekenkern; alleen gegenereerde eerste analyses doorlopen deze controle.
    """
    invoer, opgelost = los_op(aannames, snapshot, profiel)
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
    return invoer, opgelost


def _afronden(
    dossier: Dossier, opdracht: EersteAnalyseOpdracht, run_id: UUID | None
) -> Aanbevelingsopdracht | None:
    if dossier.eerste_analyses is None:
        raise ValueError("Opdrachtopslag ontbreekt")
    actief = dossier.eerste_analyses.laatste(opdracht.effect_id, lock=True)
    if actief is None or actief.id != opdracht.id or actief.status != "bezig":
        return None
    dossier.eerste_analyses.bewaar(
        replace(
            opdracht,
            status="gereed" if run_id is not None else "mislukt",
            run_id=run_id if run_id is not None else actief.run_id,
        )
    )
    return start_in_dossier(dossier, run_id, opdracht.provider) if run_id is not None else None


def _kasbrugherstel(run: Run) -> str | None:
    toets = run.uitvoer.get("kasbrugtoets")
    if not isinstance(toets, dict) or toets.get("status") != "afwijkend":
        return None
    if toets.get("duiding") == "verklaard":
        return None
    rijen = cast(list[Document], toets.get("rijen", []))
    posten = sorted(rijen, key=lambda r: abs(cast(Decimal, r["verschil"])), reverse=True)
    herkomst = cast(Document, run.opgeloste_invoer["herkomst"])
    return (
        "Kasbrug groter dan 10%: onderstaande bedragen zijn ongerond berekend door AIMM "
        "op de huidige aannames. De toetsstatus komt uit deze berekening, niet uit je tekst. "
        "Stel de aannames gericht bij of geef een nieuwe kasbrugafwijking met waarde true "
        "en een brongebonden reden die de berekende verschilposten verklaart. "
        "Bij gewijzigde kasbrugcijfers beoordeel je eerst de nieuwe berekening; een eerdere "
        "verklaring wordt dan niet overgenomen. Zonder verklaring komt de analyse gereed "
        "met de duiding onverklaard.\nBerekende kasbrug voor herstel:\n"
        + json_tekst(
            {
                "boekjaar": toets.get("boekjaar"),
                "status": toets.get("status"),
                "gerealiseerd": toets.get("gerealiseerd"),
                "basis_j1": toets.get("basis_j1"),
                "verschil": toets.get("verschil"),
                "verschilposten": cast(list[Json], posten),
                "vindplaatsen": {
                    "boekjaar": toets.get("herkomst"),
                    "modelaannames": {
                        pad: bron
                        for pad, bron in herkomst.items()
                        if pad.startswith("scenarios[basis].jaren[1]")
                    },
                },
            }
        )
        + "\nEinde berekende kasbrug."
    )


def _kasbrugbasis(toets: Document) -> Document:
    """Vergelijk berekening én bronnen; de vrije toelichting bepaalt de basis niet."""
    return {k: v for k, v in toets.items() if k not in ("duiding", "redenen")}


@dataclass(slots=True)
class _KasbrugContext:
    feedback: Document | None = None
    bevestigd: tuple[Document, Json] | None = None
    vooraf: Json = None

    def voorbereiden(
        self, aannames: Document, vorige: Json, snapshot: SnapshotInvoer, profiel: Beslisprofiel
    ) -> None:
        verklaring = aannames.pop("kasbrugafwijking", None)
        invoer, opgelost = _dividendschaal(aannames, snapshot, profiel)
        if self.feedback is None:
            self.vooraf = verklaring.get("reden") if isinstance(verklaring, dict) else None
            return
        if not _met_reden(verklaring) or _waarde(verklaring) is not True:
            return
        actueel = _kasbrugbasis(bereken_kasbrug(invoer, opgelost))
        reden = cast(Document, verklaring)["reden"]
        vorige_reden = vorige.get("reden") if isinstance(vorige, dict) else None
        if reden not in (vorige_reden, self.vooraf) and actueel == _kasbrugbasis(self.feedback):
            self.bevestigd = actueel, deepcopy(verklaring)
        if self.bevestigd == (actueel, verklaring):
            aannames["kasbrugafwijking"] = verklaring

    def beoordeel(self, run: Run) -> str | None:
        toets = run.uitvoer.get("kasbrugtoets")
        self.feedback = toets if isinstance(toets, dict) else None
        return _herstelreden(run)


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
    kasbrug = _kasbrugherstel(run)
    if kasbrug:
        redenen.append(kasbrug)
    return "\n".join(redenen) if redenen else None


def _invoer(
    open_dossier: OpenDossier, opdracht: EersteAnalyseOpdracht
) -> tuple[Snapshot, Beslisprofiel, SnapshotInvoer, str, UUID]:
    """Lees snapshot, profiel en passages in één transactie en stel de eerste vraag op."""
    with open_dossier() as dossier:
        security = dossier.securities.get_security(opdracht.effect_id)
        snapshot = dossier.evidence.snapshot(security.company_id, opdracht.snapshot_id)
        # Zonder P0 in de rekenvaluta geen AI-beurt (besluit valuta, punt 5); die melding
        # gaat vóór ontbrekende marktgegevens.
        weigering = use_cases.p0_weigering(snapshot)
        if weigering is not None:
            raise ValueError(weigering)
        ontbrekend = dossier.evidence.missing_snapshot_market_concepts(snapshot)
        if ontbrekend:
            namen = {concept.key: concept.name for concept in concepts()}
            raise ValueError(
                "Marktgegevens ontbreken: "
                + ", ".join(namen[c.key] for c in ontbrekend)
                + ". Importeer ze in Bedrijfsdata en maak een nieuw snapshot."
            )
        profiel = dossier.analytics.profiel()
        herkomst = opdracht.id
        if opdracht.run_id is not None:
            tussenrun = dossier.analytics.toon(opdracht.run_id)
            herkomst = tussenrun.eerste_analyse_id or tussenrun.id
        snapshotwaarden = use_cases.snapshot_invoer(dossier, snapshot)
        passages = dossier.evidence.aanbevelingspassages(security.id, snapshot.reference_date)
        documenten = {str(d.id): d.filename for d in dossier.evidence.documents(security.id)}
    prompt = vraag(
        snapshot, profiel, passages, documenten, snapshotwaarden, horizon=opdracht.horizon
    )
    return snapshot, profiel, snapshotwaarden, prompt, herkomst


def _bewaar_run(
    dossier: Dossier, opdracht: EersteAnalyseOpdracht, aannames: Document, herkomst: UUID
) -> Run:
    opslag = dossier.eerste_analyses
    if opslag is None:
        raise ValueError("Opdrachtopslag ontbreekt")
    actief = opslag.laatste(opdracht.effect_id, lock=True)
    if actief is None or actief.id != opdracht.id or actief.status != "bezig":
        raise _VervangenError
    made = use_cases.analyse_run(
        lambda: nullcontext(dossier),
        aannames,
        effect_id=opdracht.effect_id,
        snapshot_id=opdracht.snapshot_id,
        eerste_analyse_id=herkomst,
    )
    if herkomst not in (made.run.eerste_analyse_id, made.run.id):
        raise ValueError("Dit aandeel heeft al een analyse")
    return made.run


def uitvoer(
    open_dossier: OpenDossier,
    opdracht: EersteAnalyseOpdracht,
    schrijver: AdviesSchrijver,
) -> Aanbevelingsopdracht | None:
    """Bewaar bij gereed ook de aanbevelingsopdracht; de aanroeper voert haar daarna uit."""
    versie, model = None, None
    laatste_tussenrun: Run | None = None
    stappen = Stappen(open_dossier, opdracht)
    stappen.begin("snapshot", 1, opdracht.gestart)
    try:
        snapshot, profiel, snapshotwaarden, prompt, herkomst = _invoer(open_dossier, opdracht)
        stappen.volgende("klaar", "aannames", 1)
        basis: Document | None = None
        kasbrug = _KasbrugContext()
        for poging in range(3):
            schema = SCHEMA if basis is None else eerste_analyse_herstel.SCHEMA
            beurt = schrijver.read_json(schema, prompt)
            versie, model = beurt.cli_version, beurt.model
            if beurt.reason:
                raise ValueError(beurt.reason)
            stappen.volgende("klaar", "controle", poging + 1)
            stapreden: Kasbrugreden | Overigereden | None = None
            try:
                vorige_verklaring = basis.get("kasbrugafwijking") if basis is not None else None
                basis = (
                    eerste_analyse_herstel.lees_basis(beurt.output)
                    if basis is None
                    else eerste_analyse_herstel.pas_toe(basis, beurt.output)
                )
                aannames = _aannames(basis, snapshot.reference_date.isoformat(), opdracht.horizon)
                kasbrug.voorbereiden(aannames, vorige_verklaring, snapshotwaarden, profiel)
                with open_dossier() as dossier:
                    if dossier.eerste_analyses is None:
                        raise ValueError("Opdrachtopslag ontbreekt")
                    run = _bewaar_run(dossier, opdracht, aannames, herkomst)
                    herstel = kasbrug.beoordeel(run)
                    stapreden = kasbrugreden(run) if herstel else None
                    bijgewerkt = replace(opdracht, cli_versie=versie, model=model)
                    # Bij identieke invoer kan Analytics een eerder opgeslagen run teruggeven.
                    # Bewaar dan de nieuwste run die deze uitvoering heeft opgeleverd.
                    laatste_run = run
                    if laatste_tussenrun is not None:
                        laatste_run = max(
                            (laatste_run, laatste_tussenrun), key=lambda r: (r.tijdstip, r.id)
                        )
                    if herstel and poging < 2:
                        dossier.eerste_analyses.bewaar(replace(bijgewerkt, run_id=laatste_run.id))
                        aanbeveling = None
                    else:
                        aanbeveling = _afronden(dossier, bijgewerkt, laatste_run.id)
                if herstel and poging < 2:
                    laatste_tussenrun = laatste_run
                    raise ValueError(
                        herstel + ". Werk naar een bruikbare uitkomst met onderbouwde aannames."
                    )
                stappen.einde("klaar" if aanbeveling is not None else "mislukt")
                return aanbeveling
            except ValueError as error:
                if poging == 2:
                    raise
                stappen.volgende(
                    "bijstellen",
                    "bijstellen",
                    poging + 2,
                    stapreden or Overigereden("overig", str(error)),
                )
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
        stappen.einde("mislukt")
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
                laatste_tussenrun.id if laatste_tussenrun is not None else None,
            )
    return None
