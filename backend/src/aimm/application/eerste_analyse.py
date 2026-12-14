"""De eerste analyse: snapshot lezen, buiten de transactie schrijven en via analyse_run toetsen."""

import json
import logging
from contextlib import nullcontext
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from decimal import Context, Decimal, localcontext
from typing import cast
from uuid import UUID, uuid4

from aimm.analytics.contracts import Invoer
from aimm.analytics.rapportinvoer import aanvulling, zonder_aanvulling
from aimm.analytics.run_contracts import (
    EIGENAAR,
    Beslisprofiel,
    Document,
    Json,
    Run,
    SnapshotInvoer,
)
from aimm.analytics.run_output import bereken_kasbrug, kasbrugbasis
from aimm.analytics.runs import (
    NORMEN,
    IdentiekeVariantError,
    invoerantwoorden,
    invoerverschillen,
    json_tekst,
    los_op,
)
from aimm.analytics.snapshotvariant import snapshotvariant
from aimm.application import eerste_analyse_herstel, use_cases
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht, AdviesSchrijver
from aimm.application.aanbevelingsopdracht import start_in_dossier
from aimm.application.eerste_analyse_contracts import (
    GEEN_WIJZIGING,
    HERSTARTREDEN,
    EersteAnalyseOpdracht,
    EersteAnalyseStand,
    Horizon,
    Kasbrugreden,
    Overigereden,
)
from aimm.application.eerste_analyse_prompt import SCHEMA, vraag
from aimm.application.eerste_analyse_voortgang import (
    METINGEN,
    Stappen,
    kasbrugreden,
    medianen,
    verwachting,
)
from aimm.application.prompts import prompt as promptdocument
from aimm.application.use_cases import Dossier, OpenDossier
from aimm.evidence.contracts import Snapshot

_logger = logging.getLogger(__name__)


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


def start_met_peildatum(
    open_dossier: OpenDossier,
    effect_id: UUID,
    provider: str,
    horizon: Horizon = 5,
    vertrekpunt_id: UUID | None = None,
) -> tuple[EersteAnalyseOpdracht, date]:
    """Start de opdracht met haar horizon en geef ook de peildatum van precies het gekozen
    snapshot. Met een `vertrekpunt_id` herziet de opdracht de aannames van die analyse, met
    haar horizon; zonder stelt de agent een nieuwe analyse op, ook naast bestaande."""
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
            if vertrekpunt_id is None
            and vorige
            and vorige.status == "mislukt"
            and vorige.reden == HERSTARTREDEN
            else None
        )
        if vertrekpunt_id is not None:
            vertrekpunt = dossier.analytics.toon(vertrekpunt_id)
            if vertrekpunt.effect_id != effect_id:
                raise ValueError(f"Run {vertrekpunt_id} bestaat niet")
            h = _waarde(vertrekpunt.aannames.get("h"))
            horizon = h if h in (1, 2, 3, 5) else 5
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


def _peildatumaandelen(opening: object, peildatum: str, ontbrekend: bool) -> bool:
    if not isinstance(opening, dict):
        return False
    aandelen = _waarde(opening.get("aandelen"))
    peil = {"snapshot": "aandelen_uitstaand", "datum": peildatum}
    if aandelen == peil:
        return True
    if ontbrekend and (
        aandelen is None
        or (isinstance(aandelen, dict) and aandelen.get("snapshot") == "aandelen_uitstaand")
    ):
        # Alleen een aanvulling voor de peildatum mag de ontbrekende stand invullen.
        opening["aandelen"] = peil
        return True
    return False


def _aannames(
    basis: Document, peildatum: str, horizon: Json = 5, *, aandelen_ontbreken: bool = False
) -> Document:
    # Behoud de getaltypen en laat de eenheidsvertaling alleen de kopie wijzigen.
    aannames = deepcopy(basis)
    # De belegger koos de horizon (spec 36), of het vertrekpunt; `los_op` rekent met deze h.
    aannames["h"] = deepcopy(horizon)
    fouten = []
    # Een herziening op een nieuwer snapshot neemt de gemotiveerde verwijzingen van
    # `snapshotvariant` over; de verwijzing zelf blijft dezelfde.
    if _waarde(aannames.get("p0")) != {"snapshot": "slotkoers", "datum": peildatum}:
        fouten.append("p0 vereist de slotkoers op de snapshotpeildatum")
    if not _peildatumaandelen(_waarde(aannames.get("opening")), peildatum, aandelen_ontbreken):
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
            gewicht = inhoud.get("gewicht") if isinstance(inhoud, dict) else None
            # Een kans die de eigenaar via Nieuwe analyse koos, draagt ook `bron: eigenaar`.
            if isinstance(gewicht, dict) and gewicht.get("bron") == EIGENAAR:
                gewicht = {k: v for k, v in gewicht.items() if k != "bron"}
            if not isinstance(inhoud, dict) or not _met_reden(gewicht):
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
    if opening.aandelen is None:
        return invoer, opgelost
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
    dossier: Dossier, opdracht: EersteAnalyseOpdracht, run_id: UUID | None, *, advies: bool = True
) -> Aanbevelingsopdracht | None:
    if dossier.eerste_analyses is None:
        raise ValueError("Opdrachtopslag ontbreekt")
    actief = dossier.eerste_analyses.laatste(opdracht.effect_id, lock=True)
    if actief is None or actief.id != opdracht.id or actief.status != "bezig":
        return None
    if run_id is not None and (reden := dossier.analytics.toon(run_id).geen_oordeel):
        advies = False
        opdracht = replace(opdracht, reden=reden)
    dossier.eerste_analyses.bewaar(
        replace(
            opdracht,
            status="gereed" if run_id is not None else "mislukt",
            run_id=run_id if run_id is not None else actief.run_id,
        )
    )
    if run_id is None or not advies:
        return None
    return start_in_dossier(dossier, run_id, opdracht.provider)


def _kasbrugherstel(run: Run) -> str | None:
    toets = run.uitvoer.get("kasbrugtoets")
    if not isinstance(toets, dict) or toets.get("status") != "afwijkend":
        return None
    if toets.get("duiding") == "verklaard":
        return None
    rijen = cast(list[Document], toets.get("rijen", []))
    posten = sorted(rijen, key=lambda r: abs(cast(Decimal, r["verschil"])), reverse=True)
    herkomst = cast(Document, run.opgeloste_invoer["herkomst"])
    # De uitleg staat in `prompts/herstel.md`; hier alleen de berekening als JSON.
    return "Kasbrug groter dan 10%: " + json_tekst(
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


@dataclass(slots=True)
class _KasbrugContext:
    feedback: Document | None = None
    bevestigd: tuple[Document, Json] | None = None
    vooraf: Json = None
    # De kasbrugberekening en bevestigde verklaring van het vertrekpunt van een herziening.
    vertrekpunt: tuple[Document, Json] | None = None

    def voorbereiden(
        self, aannames: Document, vorige: Json, snapshot: SnapshotInvoer, profiel: Beslisprofiel
    ) -> None:
        verklaring = aannames.pop("kasbrugafwijking", None)
        # Dezelfde aanvulling als de runopslag, zodat de kasbrug hier dezelfde basis toetst. De
        # aannames zelf blijven zonder: de runopslag vult en verklaart haar (`Runs.maak`).
        gevuld = {**aannames, **aanvulling(aannames, snapshot)}
        invoer, opgelost = _dividendschaal(gevuld, snapshot, profiel)
        if self.feedback is None:
            self.vooraf = verklaring.get("reden") if isinstance(verklaring, dict) else None
        elif _met_reden(verklaring) and _waarde(verklaring) is True:
            actueel = kasbrugbasis(bereken_kasbrug(invoer, opgelost))
            reden = cast(Document, verklaring)["reden"]
            vorige_reden = vorige.get("reden") if isinstance(vorige, dict) else None
            if reden not in (vorige_reden, self.vooraf) and actueel == kasbrugbasis(self.feedback):
                self.bevestigd = actueel, deepcopy(verklaring)
        # Een bevestigde verklaring, ook die van het vertrekpunt, blijft alleen bij dezelfde
        # berekening staan.
        if self.bevestigd is None and self.vertrekpunt is None:
            return
        toets = bereken_kasbrug(invoer, opgelost)
        actueel = kasbrugbasis(toets)
        if self.bevestigd is not None and self.bevestigd == (actueel, verklaring):
            aannames["kasbrugafwijking"] = verklaring
            return
        if self.vertrekpunt is None:
            return
        basis, oude = self.vertrekpunt
        if actueel == basis:
            raise ValueError(
                "kasbrugafwijking: de kasbrugberekening is gelijk aan die van het vertrekpunt; "
                "neem de verklaring van het vertrekpunt letterlijk over: " + json_tekst(oude)
            )
        # Een andere berekening: de verklaring van het vertrekpunt telt niet meer. Een nieuwe
        # verklaring telt pas na deze berekening, zoals in de gewone kasbrugcontrole.
        self.feedback = toets
        raise ValueError(
            "Kasbrugberekening gewijzigd ten opzichte van het vertrekpunt: "
            + json_tekst({"vertrekpunt": basis, "nu": actueel})
            + ". Geef kasbrugafwijking een nieuwe reden die deze berekening verklaart, met bron."
        )

    def beoordeel(self, run: Run) -> str | None:
        toets = run.uitvoer.get("kasbrugtoets")
        self.feedback = toets if isinstance(toets, dict) else None
        return _herstelreden(run)


def _herstelreden(run: Run) -> str | None:
    if run.uitvoer["eigenvermogenskosten"] is None:
        return _kasbrugherstel(run)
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


def _vertrekpunt(ouder: Run, snapshot: SnapshotInvoer) -> Document:
    """De aannames van het vertrekpunt in de aannamevorm van de vraag: op een nieuwer snapshot
    zoals `snapshotvariant`, zonder wat AIMM vult en met de dividendvloer per aandeel."""
    basis = ouder.aannames if ouder.snapshot_id == snapshot.id else snapshotvariant(ouder, snapshot)
    aannames = zonder_aanvulling(deepcopy(basis))
    # AIMM vult h en de normen; een weggelaten norm houdt die van het vertrekpunt (`los_op`).
    for veld in ("h", *NORMEN):
        aannames.pop(veld, None)
    scenarios = aannames.get("scenarios")
    for scenario in scenarios if isinstance(scenarios, list) else []:
        inhoud = _waarde(scenario)
        jaren = _waarde(inhoud.get("jaren")) if isinstance(inhoud, dict) else None
        for item in jaren if isinstance(jaren, list) else []:
            jaar = _waarde(item)
            if isinstance(jaar, dict) and "dividendvloer" in jaar:
                vloer = jaar["dividendvloer"]
                jaar["dividendvloer"] = {
                    "waarde": _waarde(vloer),
                    "eenheid": "bedrag_per_aandeel",
                    **({"reden": cast(Document, vloer)["reden"]} if _met_reden(vloer) else {}),
                }
    return aannames


def _invoer(
    open_dossier: OpenDossier, opdracht: EersteAnalyseOpdracht, vertrekpunt_id: UUID | None
) -> tuple[Snapshot, Beslisprofiel, SnapshotInvoer, str, UUID, Run | None]:
    """Lees snapshot, profiel, passages en een eventueel vertrekpunt in één transactie en stel
    de eerste vraag op."""
    with open_dossier() as dossier:
        security = dossier.securities.get_security(opdracht.effect_id)
        snapshot = dossier.evidence.snapshot(security.company_id, opdracht.snapshot_id)
        # Zonder P0 in de rekenvaluta geen AI-beurt (besluit valuta, punt 5); die melding
        # gaat vóór ontbrekende marktgegevens.
        weigering = use_cases.p0_weigering(snapshot)
        if weigering is not None:
            raise ValueError(weigering)
        profiel = dossier.analytics.profiel()
        herkomst = opdracht.id
        if opdracht.run_id is not None:
            tussenrun = dossier.analytics.toon(opdracht.run_id)
            herkomst = tussenrun.eerste_analyse_id or tussenrun.id
        snapshotwaarden = use_cases.snapshot_invoer(dossier, snapshot)
        passages = dossier.evidence.snapshot_passages(security.id, snapshot)
        # Het aantal meegegeven passages is bewijs voor de acceptatieproef (documentketen 4b).
        _logger.info(
            "Eerste analyse %s: %d snapshotpassages meegegeven", opdracht.id, len(passages)
        )
        # Alleen de documenten van de snapshotpassages: een later toegevoegd document verandert
        # de modelinvoer niet (documentketen 4b).
        gebruikt = {p.passage.document_id for p in passages}
        documenten = {
            str(d.id): d.filename
            for d in dossier.evidence.documents(security.id)
            if d.id in gebruikt
        }
        ouder = None if vertrekpunt_id is None else dossier.analytics.toon(vertrekpunt_id)
    prompt = vraag(
        snapshot,
        profiel,
        passages,
        documenten,
        snapshotwaarden,
        horizon=opdracht.horizon,
        vertrekpunt=None if ouder is None else _vertrekpunt(ouder, snapshotwaarden),
    )
    return snapshot, profiel, snapshotwaarden, prompt, herkomst, ouder


def _vertrekbasis(ouder: Run | None, horizon: Horizon) -> tuple[Json, _KasbrugContext]:
    """Horizon en kasbrugcontext. Een herziening houdt de h van haar vertrekpunt en diens
    bevestigde kasbrugverklaring, zolang de berekening dezelfde blijft."""
    kasbrug = _KasbrugContext()
    if ouder is None:
        return horizon, kasbrug
    verklaring = ouder.aannames.get("kasbrugafwijking")
    toets = ouder.uitvoer.get("kasbrugtoets")
    if verklaring is not None and isinstance(toets, dict):
        kasbrug.bevestigd = kasbrug.vertrekpunt = kasbrugbasis(toets), deepcopy(verklaring)
    return ouder.aannames.get("h", horizon), kasbrug


def _bewaar_run(
    dossier: Dossier,
    opdracht: EersteAnalyseOpdracht,
    aannames: Document,
    herkomst: UUID,
    ouder_id: UUID | None,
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
        ouder_id=ouder_id,
        eerste_analyse_id=herkomst,
    )
    if ouder_id is None:
        return made.run
    # Een herziening mag op een eerder bewaarde gelijke variant uitkomen. Een andere waarde
    # met de reden van het vertrekpunt noemt geen feit: weiger haar, dan volgt een herstel.
    zonder_feit = [
        verschil.pad
        for verschil in invoerverschillen(dossier.analytics.toon(ouder_id), made.run)
        if _zonder_feit(verschil.oud, verschil.nieuw)
    ]
    if zonder_feit:
        raise ValueError(
            "Gewijzigde waarde met de reden van het vertrekpunt: "
            + ", ".join(zonder_feit)
            + ". Noem in de reden het feit uit het snapshot of een geciteerde passage dat de "
            "nieuwe waarde draagt, of neem de waarde van het vertrekpunt over."
        )
    return made.run


def _zonder_feit(oud: Json, nieuw: Json) -> bool:
    return (
        isinstance(oud, dict)
        and isinstance(nieuw, dict)
        and {"waarde", "reden"} <= oud.keys() <= {"waarde", "reden", "bron"}
        and {"waarde", "reden"} <= nieuw.keys() <= {"waarde", "reden", "bron"}
        and oud["reden"] == nieuw["reden"]
        and oud["waarde"] != nieuw["waarde"]
    )


def _uitval(error: Exception, snapshot: SnapshotInvoer | None, basis: Document | None) -> str:
    reden = str(error) if isinstance(error, ValueError) else "Eerste analyse afgebroken"
    if snapshot:
        ontbrekend = [k for k, v in snapshot.gereedheid.items() if v == "ontbrekend"]
        if isinstance(error, ValueError) and (ontbrekend or snapshot.verouderd):
            reden = "Geen oordeel. " + "; ".join(
                filter(None, [snapshot.verouderd, *ontbrekend, reden])
            )
        uitleg = invoerantwoorden(snapshot, (basis or {}).get("ontbrekende_invoer"))
        for begrip, tekst in uitleg.items():
            reden += f"\n{begrip} · {tekst}"
    return reden


def uitvoer(  # noqa: PLR0915 — de herstellus houdt pogingen, opslag en afronding samen
    open_dossier: OpenDossier,
    opdracht: EersteAnalyseOpdracht,
    schrijver: AdviesSchrijver,
    vertrekpunt_id: UUID | None = None,
) -> Aanbevelingsopdracht | None:
    """Bewaar bij gereed ook de aanbevelingsopdracht; de aanroeper voert haar daarna uit.
    Met een `vertrekpunt_id` herziet de beurt diens aannames en wordt de run zijn variant;
    houdt die volgens Analytics dezelfde invoer, dan is de opdracht gereed zonder nieuwe run."""
    versie, model = None, None
    snapshotwaarden: SnapshotInvoer | None = None
    basis: Document | None = None
    laatste_tussenrun: Run | None = None
    stappen = Stappen(open_dossier, opdracht)
    stappen.begin("snapshot", 1, opdracht.gestart)
    try:
        snapshot, profiel, snapshotwaarden, prompt, herkomst, ouder = _invoer(
            open_dossier, opdracht, vertrekpunt_id
        )
        stappen.volgende("klaar", "aannames", 1)
        horizon, kasbrug = _vertrekbasis(ouder, opdracht.horizon)
        for poging in range(3):
            schema = SCHEMA if basis is None else eerste_analyse_herstel.SCHEMA
            beurt = schrijver.read_json(schema, prompt)
            use_cases.record_ai_turn(
                use_cases.dossier_evidence(open_dossier),
                "eerste analyse",
                opdracht.effect_id,
                beurt.usage,
            )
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
                aannames = _aannames(
                    basis,
                    snapshot.reference_date.isoformat(),
                    horizon,
                    aandelen_ontbreken="aandelen_uitstaand" in snapshotwaarden.tekorten,
                )
                with open_dossier() as dossier:
                    snapshotwaarden = use_cases.met_aanvulbewijs(
                        dossier, opdracht.effect_id, snapshot, snapshotwaarden, aannames
                    )
                kasbrug.voorbereiden(aannames, vorige_verklaring, snapshotwaarden, profiel)
                with open_dossier() as dossier:
                    if dossier.eerste_analyses is None:
                        raise ValueError("Opdrachtopslag ontbreekt")
                    run = _bewaar_run(dossier, opdracht, aannames, herkomst, vertrekpunt_id)
                    # Gelijke invoer als een analyse van een eerdere opdracht: die opent,
                    # zonder herstel en zonder nieuw advies.
                    bestaand = vertrekpunt_id is None and herkomst not in (
                        run.eerste_analyse_id,
                        run.id,
                    )
                    herstel = None if bestaand else kasbrug.beoordeel(run)
                    stapreden = kasbrugreden(run) if herstel else None
                    bijgewerkt = replace(opdracht, cli_versie=versie, model=model)
                    # Bij identieke invoer kan Analytics een eerder opgeslagen run teruggeven.
                    # Bewaar dan de nieuwste run die deze uitvoering heeft opgeleverd; een
                    # bestaande analyse wint van een eigen tussenrun.
                    laatste_run = run
                    if laatste_tussenrun is not None and not bestaand:
                        laatste_run = max(
                            (laatste_run, laatste_tussenrun), key=lambda r: (r.tijdstip, r.id)
                        )
                    if herstel and poging < 2 and vertrekpunt_id is not None:
                        # Een herziening bewaart geen tussenrun: de getoonde analyse blijft
                        # staan tot de herziening haar uitkomst heeft.
                        raise ValueError(herstel)
                    if herstel and poging < 2:
                        dossier.eerste_analyses.bewaar(replace(bijgewerkt, run_id=laatste_run.id))
                        aanbeveling = None
                    else:
                        aanbeveling = _afronden(
                            dossier, bijgewerkt, laatste_run.id, advies=not bestaand
                        )
                if herstel and poging < 2:
                    laatste_tussenrun = laatste_run
                    raise ValueError(herstel)
                stappen.einde(
                    "klaar"
                    if aanbeveling is not None or bestaand or laatste_run.geen_oordeel
                    else "mislukt"
                )
                return aanbeveling
            except IdentiekeVariantError:
                # Resultaat 3: Analytics bewaarde niets; de getoonde analyse blijft staan,
                # zonder nieuw advies.
                with open_dossier() as dossier:
                    _afronden(
                        dossier,
                        replace(opdracht, reden=GEEN_WIJZIGING, cli_versie=versie, model=model),
                        vertrekpunt_id,
                        advies=False,
                    )
                stappen.einde("klaar")
                return None
            except ValueError as error:
                if poging == 2:
                    raise
                stappen.volgende(
                    "bijstellen",
                    "bijstellen",
                    poging + 2,
                    stapreden or Overigereden("overig", str(error)),
                )
                # Herstel volgt de aannamecontext: `prompts/herstel.md` en alleen JSON.
                prompt += (
                    "\n"
                    + promptdocument("herstel").tekst
                    + "\n"
                    + json.dumps(
                        {"vorige_uitvoer": beurt.output, "weigeringen": str(error)},
                        default=str,
                        ensure_ascii=False,
                    )
                )
    except Exception as error:
        stappen.einde("mislukt")
        reden = _uitval(error, snapshotwaarden if laatste_tussenrun is None else None, basis)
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
