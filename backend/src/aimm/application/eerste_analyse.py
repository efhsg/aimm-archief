"""De eerste analyse: snapshot lezen, buiten de transactie schrijven en via Analytics toetsen."""

import json
import logging
from dataclasses import replace
from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from aimm.analytics import analyse
from aimm.analytics.run_contracts import (
    Beslisprofiel,
    Document,
    Run,
    SnapshotInvoer,
)
from aimm.analytics.runs import (
    IdentiekeVariantError,
    invoerverschillen,
)
from aimm.application import use_cases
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
from aimm.evidence.contracts import Snapshot, SnapshotPassage

_logger = logging.getLogger(__name__)


_aannames = analyse.aannames
_dividendschaal = analyse.dividendschaal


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


def start_met_peildatum(  # noqa: PLR0913 — horizon en beide bronkeuzes blijven expliciet
    open_dossier: OpenDossier,
    effect_id: UUID,
    provider: str,
    horizon: Horizon = 5,
    vertrekpunt_id: UUID | None = None,
    *,
    snapshot_id: UUID | None = None,
) -> tuple[EersteAnalyseOpdracht, date]:
    """Start de opdracht met haar horizon en geef ook de peildatum van precies het gekozen
    snapshot. Met een `vertrekpunt_id` herziet de opdracht de aannames van die analyse, met
    haar horizon; zonder stelt de agent een nieuwe analyse op, ook naast bestaande."""
    with open_dossier() as dossier:
        security = dossier.securities.get_security(effect_id)
        snapshots = dossier.evidence.snapshots(security.company_id)
        if not snapshots:
            raise ValueError("Maak eerst een snapshot")
        if snapshot_id is not None:
            snapshots = tuple(s for s in snapshots if s.id == snapshot_id)
            if not snapshots or vertrekpunt_id is not None:
                raise ValueError("Ongeldig snapshot voor de eerste analyse")
        gekozen = max(snapshots, key=lambda s: s.recorded_at)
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
            h = analyse.waarde(vertrekpunt.aannames.get("h"))
            horizon = h if h in (1, 2, 3, 5) else 5
        opdracht = EersteAnalyseOpdracht(
            effect_id,
            gekozen.id,
            uuid4(),
            datetime.now(UTC),
            "bezig",
            None,
            provider,
            run_id=tussenrun_id,
            horizon=horizon,
        )
        opslag.start(opdracht)
        return opdracht, gekozen.reference_date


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


def _invoer(
    open_dossier: OpenDossier, opdracht: EersteAnalyseOpdracht, vertrekpunt_id: UUID | None
) -> tuple[
    Snapshot, Beslisprofiel, SnapshotInvoer, str, UUID, Run | None, tuple[SnapshotPassage, ...]
]:
    """Lees snapshot, profiel, passages en een eventueel vertrekpunt in één transactie en stel
    de eerste vraag op."""
    with open_dossier() as dossier:
        security = dossier.securities.get_security(opdracht.effect_id)
        snapshot = dossier.evidence.snapshot(security.company_id, opdracht.snapshot_id)
        # Zonder P0 in de rekenvaluta geen AI-beurt (besluit valuta, punt 5); die melding
        # gaat vóór ontbrekende marktgegevens.
        weigering = use_cases.p0_weigering(snapshot) or use_cases.slotkoersweigering(
            security, snapshot
        )
        if weigering is not None:
            raise ValueError(weigering)
        ouder = None if vertrekpunt_id is None else dossier.analytics.toon(vertrekpunt_id)
        profiel = dossier.analytics.analyseprofiel(ouder)
        herkomst = opdracht.id
        if opdracht.run_id is not None:
            tussenrun = dossier.analytics.toon(opdracht.run_id)
            herkomst = tussenrun.eerste_analyse_id or tussenrun.id
        snapshotwaarden = use_cases.snapshot_invoer(dossier, snapshot, security)
        passages = dossier.evidence.snapshot_passages(security.id, snapshot)
        # Het aantal meegegeven passages is bewijs voor de acceptatieproef (documentketen 4b).
        _logger.info(
            "Eerste analyse %s: %d snapshotpassages meegegeven", opdracht.id, len(passages)
        )
        # Alleen de documenten van de snapshotpassages: een later toegevoegd document verandert
        # de modelinvoer niet (documentketen 4b).
        gebruikt = {p.passage.document_id for p in passages}
        documenten = (
            {
                str(key): doc.filename
                for key, doc in snapshot.analysis.documents.items()
                if key in gebruikt
            }
            if snapshot.analysis and snapshot.analysis.security_id == security.id
            else {}
        )
    prompt = vraag(
        snapshot,
        profiel,
        passages,
        documenten,
        snapshotwaarden,
        horizon=opdracht.horizon,
        vertrekpunt=None if ouder is None else analyse.vertrekpunt(ouder, snapshotwaarden),
    )
    return snapshot, profiel, snapshotwaarden, prompt, herkomst, ouder, passages


def _bewaar_run(  # noqa: PLR0913, PLR0917 — gebruik dezelfde invoer als de voorbereiding
    dossier: Dossier,
    opdracht: EersteAnalyseOpdracht,
    aannames: Document,
    herkomst: UUID,
    ouder: Run | None,
    invoer: SnapshotInvoer,
    profiel: Beslisprofiel,
) -> Run:
    opslag = dossier.eerste_analyses
    if opslag is None:
        raise ValueError("Opdrachtopslag ontbreekt")
    actief = opslag.laatste(opdracht.effect_id, lock=True)
    if actief is None or actief.id != opdracht.id or actief.status != "bezig":
        raise _VervangenError
    if invoer.bron is None:
        raise ValueError("Snapshot ontbreekt")
    security = dossier.securities.get_security(opdracht.effect_id)
    weigering = use_cases.slotkoersweigering(security, invoer.bron)
    if weigering:
        raise ValueError(weigering)
    made = dossier.analytics.maak(
        security.id, invoer, aannames, ouder, eerste_analyse_id=herkomst, profiel=profiel
    )
    if ouder is None:
        return made.run
    # Een herziening mag op een eerder bewaarde gelijke variant uitkomen. Een andere waarde
    # met de reden van het vertrekpunt noemt geen feit: weiger haar, dan volgt een herstel.
    zonder_feit = [
        verschil.pad
        for verschil in invoerverschillen(ouder, made.run)
        if analyse.zonder_feit(verschil.oud, verschil.nieuw)
    ]
    if zonder_feit:
        raise ValueError(
            "Gewijzigde waarde met de reden van het vertrekpunt: "
            + ", ".join(zonder_feit)
            + ". Noem in de reden het feit uit het snapshot of een geciteerde passage dat de "
            "nieuwe waarde draagt, of neem de waarde van het vertrekpunt over."
        )
    return made.run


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
        snapshot, profiel, snapshotwaarden, prompt, herkomst, ouder, passages = _invoer(
            open_dossier, opdracht, vertrekpunt_id
        )
        stappen.volgende("klaar", "aannames", 1)
        horizon, kasbrug = analyse.vertrekbasis(ouder, opdracht.horizon)
        for poging in range(3):
            schema = SCHEMA if basis is None else analyse.HERSTELSCHEMA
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
                    analyse.lees_basis(beurt.output)
                    if basis is None
                    else analyse.pas_toe(basis, beurt.output)
                )
                aannames = analyse.aannames(
                    basis,
                    snapshot.reference_date.isoformat(),
                    horizon,
                    aandelen_ontbreken="aandelen_uitstaand" in snapshotwaarden.tekorten,
                )
                snapshotwaarden = analyse.met_aanvulbewijs(
                    passages, snapshot, snapshotwaarden, aannames
                )
                kasbrug.voorbereiden(aannames, vorige_verklaring, snapshotwaarden, ouder or profiel)
                with open_dossier() as dossier:
                    if dossier.eerste_analyses is None:
                        raise ValueError("Opdrachtopslag ontbreekt")
                    run = _bewaar_run(
                        dossier, opdracht, aannames, herkomst, ouder, snapshotwaarden, profiel
                    )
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
        reden = analyse.uitval(error, snapshotwaarden if laatste_tussenrun is None else None, basis)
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
