"""De laatst bekende taken en snapshotactualiteit uit het lokale dossier."""

from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from aimm.application.marktimport_contracts import MarktImportStatus
from aimm.application.use_cases import Dossier, OpenDossier, _source_listings
from aimm.evidence.contracts import (
    Document,
    DocumentExtraction,
    FigureRun,
    ImportPoging,
    ReportDataset,
    SourceListings,
    StoredDataset,
)
from aimm.lokale_tijd import LOKALE_ZONE
from aimm.normalization.api import concepts
from aimm.securities.contracts import Security

Soort = Literal[
    "Bedrijfsdata importeren",
    "Marktgegevens aanvullen",
    "Documenten zoeken",
    "Documenten lezen",
    "Eerste analyse opstellen",
    "Aanbeveling opstellen",
]
Status = Literal["bezig", "klaar", "onvolledig", "mislukt", "nog niet gestart"]
LijstStatus = Literal["mislukt", "bezig", "verouderd"]
Dataset = StoredDataset | ReportDataset
_DATASETS: dict[Dataset, str] = {
    "eod": "Koersen",
    "div": "Dividenden",
    "splits": "Splitsingen",
    "fundamentals": "Fundamentals",
    "sec": "SEC-feiten",
    "esef": "ESEF",
    "wisselkoers": "Wisselkoers",
}
_RESULTATEN = {"published": "bijgewerkt", "unchanged": "ongewijzigd", "failed": "mislukt"}


@dataclass(frozen=True, slots=True)
class Marktwaarde:
    begrip: str
    waarde: Decimal
    eenheid: str
    bron: str
    peildatum: date | None


@dataclass(frozen=True, slots=True)
class ActiviteitTaak:
    soort: Soort
    status: Status = "nog niet gestart"
    gestart: datetime | None = None
    geeindigd: datetime | None = None
    uitkomst: str | None = None
    reden: str | None = None
    gevolg: str | None = None
    nieuwer_dan_snapshot: bool = False
    resultaat_id: UUID | None = None
    resultaat_naam: str | None = None
    extractie: bool = False
    datasets: tuple[Dataset, ...] = ()
    horizon: Literal[1, 2, 3, 5] | None = None
    marktwaarde: Marktwaarde | None = None


@dataclass(frozen=True, slots=True)
class Activiteit:
    taken: tuple[ActiviteitTaak, ...]
    snapshot_tijdstip: datetime | None
    snapshot_verouderd: bool


@dataclass(frozen=True, slots=True)
class AandeelActiviteit:
    security_id: UUID
    status: LijstStatus | None = None
    soort: Soort | None = None
    bezig: bool = False


def _nieuwer(tijd: datetime | None, snapshot: datetime | None) -> bool:
    return tijd is not None and snapshot is not None and tijd > snapshot


def _status(status: Literal["gereed", "bezig", "mislukt", "geen_tekst"]) -> Status:
    if status == "gereed":
        return "klaar"
    return "onvolledig" if status == "geen_tekst" else status


def _datum(tijd: datetime) -> str:
    return tijd.astimezone(LOKALE_ZONE).strftime("%d-%m-%Y")


def _imports(pogingen: tuple[ImportPoging, ...], snapshot: datetime | None) -> ActiviteitTaak:
    soort: Soort = "Bedrijfsdata importeren"
    actuele_pogingen = [poging for poging in pogingen if poging.in_selectie]
    if not actuele_pogingen:
        return ActiviteitTaak(soort)
    per_dataset: dict[tuple[UUID, Dataset, date | None], list[ImportPoging]] = defaultdict(list)
    for poging in actuele_pogingen:
        boekjaar = (poging.boekjaareinde or poging.period_to) if poging.dataset == "esef" else None
        per_dataset[poging.listing_id, poging.dataset, boekjaar].append(poging)
    geleverd = {(p.listing_id, p.dataset) for p in pogingen if p.outcome != "failed"}
    laatste_pogingen = []
    redenen, gevolgen, datasets = [], [], []
    status: Status = "klaar"
    for groep in per_dataset.values():
        # Dezelfde deponeringsvolgorde als Evidence.reports. Een latere download van
        # een oude deponering verandert de stand van het boekjaar niet.
        groep.sort(
            key=lambda p: (
                p.rapport_geregistreerd or datetime.min.replace(tzinfo=UTC),
                p.rapport or "",
                p.recorded_at,
            ),
            reverse=True,
        )
        poging = groep[0]
        laatste_pogingen.append(poging)
        if poging.outcome != "failed":
            continue
        naam = _DATASETS[poging.dataset]
        if (poging.listing_id, poging.dataset) not in geleverd:
            status = "mislukt"
        elif status == "klaar":
            status = "onvolledig"
        if poging.dataset == "esef" and poging.period_to:
            naam += f" {poging.period_to:%d-%m-%Y}"
        success = next((p for p in groep if p.outcome != "failed"), None)
        redenen.append(f"{naam}: {poging.error or 'Geen reden opgeslagen'}")
        if success is not None:
            gevolgen.append(
                f"{naam} niet bijgewerkt; "
                f"de analyse gebruikt de stand van {_datum(success.fetched_at)}."
            )
        elif poging.dataset == "esef" and poging.period_to:
            andere_rapportages = any(
                p.listing_id == poging.listing_id and p.dataset == "esef" and p.outcome != "failed"
                for p in actuele_pogingen
            )
            gevolgen.append(
                f"{naam} telt niet mee; de andere ESEF-rapportages wel."
                if andere_rapportages
                else f"{naam} telt niet mee."
            )
        else:
            gevolgen.append(
                f"{naam} niet bijgewerkt; de analyse heeft hiervoor geen eerdere levering."
            )
        datasets.append(poging.dataset)
    laatste = max(laatste_pogingen, key=lambda p: p.recorded_at)
    bron = laatste.provider.upper()
    if laatste.period_to:
        bron += f", {laatste.period_to:%d-%m-%Y}"
    hoofdnoteringen = "".join(
        f"; fundamentals van hoofdnotering {p.hoofdnotering}"
        for p in laatste_pogingen
        if p.hoofdnotering is not None and p.outcome != "failed"
    )
    return ActiviteitTaak(
        soort,
        status,
        laatste.fetched_at,
        laatste.recorded_at,
        uitkomst=f"{_DATASETS[laatste.dataset]} {_RESULTATEN[laatste.outcome]} ({bron})"
        + hoofdnoteringen,
        reden=" · ".join(dict.fromkeys(redenen)) or None,
        gevolg=" ".join(dict.fromkeys(gevolgen)) or None,
        nieuwer_dan_snapshot=any(
            p.outcome == "published" and _nieuwer(p.recorded_at, snapshot) for p in pogingen
        ),
        datasets=tuple(dict.fromkeys(datasets)),
    )


_MARKTSTATUS: dict[MarktImportStatus, Status] = {
    "actueel": "klaar",
    "geslaagd": "klaar",
    "deels mislukt": "onvolledig",
    "mislukt": "mislukt",
    "bezig": "bezig",
}


def _markt(
    dossier: Dossier, security: Security, listings: SourceListings, snapshot: datetime | None
) -> ActiviteitTaak | None:
    if dossier.marktimports is None:
        raise ValueError("Importtaakopslag ontbreekt")
    taak = dossier.marktimports.laatste(security.id)
    soort: Soort = "Marktgegevens aanvullen"
    if taak is None:
        return ActiviteitTaak(soort) if listings.eodhd is not None else None
    status = _MARKTSTATUS[taak.status]
    marktwaarde, gevolg = None, None
    if status != "bezig":
        waarden, missing, waarschuwingen = dossier.evidence.market_values(
            security.company_id, listings, taak.peildatum
        )
        if status in ("onvolledig", "mislukt"):
            namen = ", ".join(concept.name for concept in missing)
            gevolg = (
                f"{namen} ontbreken voor de analyse."
                if namen
                else "De beschikbare marktwaarden blijven gelden voor de analyse."
            )
        if waarschuwingen:
            meldingen = (
                f"{c.name}. {waarschuwingen[c.key]}" for c in concepts() if c.key in waarschuwingen
            )
            gevolg = " ".join(filter(None, (gevolg, *meldingen)))
        if waarden:
            waarde = waarden[0]
            bron = waarde.sources[0]
            marktwaarde = Marktwaarde(
                waarde.concept, waarde.value, waarde.unit, bron.source_path, waarde.on_date
            )
    return ActiviteitTaak(
        soort,
        status,
        taak.gestart,
        reden=taak.reden,
        gevolg=gevolg,
        marktwaarde=marktwaarde,
        nieuwer_dan_snapshot=_nieuwer(
            dossier.marktimports.laatste_aanvulling(security.id), snapshot
        )
        if snapshot
        else False,
    )


def _zoeken(dossier: Dossier, effect: UUID, documenten: list[Document]) -> ActiviteitTaak:
    soort: Soort = "Documenten zoeken"
    zoekrun = dossier.evidence.report_search(effect)
    if zoekrun is None:
        return ActiviteitTaak(soort)
    toegevoegd = sum(k.outcome == "toegevoegd" for k in zoekrun.candidates)
    kandidaten = {
        k.document_id for k in zoekrun.candidates if k.outcome in ("toegevoegd", "al aanwezig")
    }
    gevonden = next((doc for doc in documenten if doc.id in kandidaten), None)
    return ActiviteitTaak(
        soort,
        _status(zoekrun.status),
        zoekrun.started_at,
        zoekrun.finished_at,
        uitkomst=(zoekrun.reason or f"{toegevoegd} documenten toegevoegd")
        if zoekrun.status == "gereed"
        else None,
        reden=zoekrun.reason,
        gevolg="Geen nieuwe documenten; de analyse gebruikt de bestaande."
        if zoekrun.status == "mislukt"
        else None,
        resultaat_id=gevonden.id if gevonden else None,
        resultaat_naam=gevonden.filename if gevonden else None,
    )


def _lezen(
    dossier: Dossier, effect: UUID, snapshot: datetime | None, documenten: list[Document]
) -> ActiviteitTaak | None:
    soort: Soort = "Documenten lezen"
    if not documenten:
        return None
    runs = [
        (doc, run) for doc in documenten for run in (doc.extraction, doc.figures) if run is not None
    ]
    if not runs:
        return ActiviteitTaak(soort)
    doc, run = max(runs, key=lambda item: (item[1].status == "bezig", item[1].started_at))
    gevolg = None
    if run.status in ("mislukt", "geen_tekst"):
        gevolg = "Deze leesactie leverde geen nieuwe cijfers op."
        if dossier.evidence.document_has_active_observations(doc.id):
            gevolg += " Eerder vastgelegde cijfers uit dit document blijven beschikbaar."
    uitkomst = doc.filename
    if isinstance(run, FigureRun) and run.accepted is not None:
        uitkomst = f"{run.accepted} cijfers vastgelegd ({doc.filename})"
    elif (
        isinstance(run, DocumentExtraction)
        and run.status in ("gereed", "geen_tekst")
        and run.item_count is not None
    ):
        uitkomst = (
            f"{doc.filename} · {run.item_count - (run.empty_count or 0)} tekstonderdelen gelezen"
        )
    taak = ActiviteitTaak(
        soort,
        _status(run.status),
        run.started_at,
        run.finished_at,
        uitkomst=uitkomst,
        reden=run.reason,
        resultaat_id=doc.id,
        resultaat_naam=doc.filename,
        gevolg=gevolg,
        extractie=isinstance(run, DocumentExtraction),
        nieuwer_dan_snapshot=_nieuwer(dossier.evidence.latest_figure_time(effect), snapshot)
        if snapshot
        else False,
    )
    return _verouderd(taak, dossier, effect, documenten)


def _verouderd(
    taak: ActiviteitTaak, dossier: Dossier, effect: UUID, documenten: list[Document]
) -> ActiviteitTaak:
    """Verouderde documenten (`outdated_figure_documents`) noemen hun aantal in de leestaak;
    `resultaat_id` wijst het eerstvolgende aan, zodat Opnieuw proberen één document per klik
    leest. Al mislukte documenten komen achteraan en een mislukte taak blijft mislukt met
    haar reden, maar wijst het volgende wachtende document aan: een blijvend mislukt document
    blokkeert de rest niet. Een lopende taak blijft zoals ze is; een release leest niets."""
    if taak.status == "bezig":
        return taak
    verouderd = dossier.evidence.outdated_figure_documents(effect)
    wachtend = sorted(
        (doc for doc in documenten if doc.id in verouderd),
        key=lambda doc: (_mislukt(doc), verouderd.index(doc.id)),
    )
    if taak.status == "mislukt":
        wachtend = [doc for doc in wachtend if doc.id != taak.resultaat_id]
    if not wachtend:
        return taak
    eerste = wachtend[0]
    volgende = f"Opnieuw proberen leest {eerste.filename}."
    # Zonder bruikbare tekst leest de knop eerst de tekst; de cijfers volgen vanzelf.
    extractie = eerste.extraction is None or eerste.extraction.status != "gereed"
    if taak.status == "mislukt":
        return replace(
            taak,
            reden=f"{taak.reden or 'Mislukt'}. {len(verouderd)} verouderd(e) document(en); "
            f"{volgende}",
            resultaat_id=eerste.id,
            resultaat_naam=eerste.filename,
            extractie=extractie,
        )
    return replace(
        taak,
        status="onvolledig",
        reden=f"{len(verouderd)} document(en) gelezen met een oudere catalogus- of leesversie; "
        f"{volgende}",
        resultaat_id=eerste.id,
        resultaat_naam=eerste.filename,
        extractie=extractie,
        gevolg=None,
    )


def _mislukt(doc: Document) -> bool:
    """De laatste tekst- of cijferronde van dit document mislukte of vond geen tekst."""
    return any(
        run is not None and run.status in ("mislukt", "geen_tekst")
        for run in (doc.extraction, doc.figures)
    )


def _analyses(
    dossier: Dossier, effect: UUID, snapshot: datetime | None
) -> tuple[ActiviteitTaak, ...]:
    if dossier.eerste_analyses is None or dossier.opdrachten is None:
        raise ValueError("Opdrachtopslag ontbreekt")
    run_id = dossier.analytics.laatste_id(effect)
    eerste = dossier.eerste_analyses.laatste(effect)
    taken = []
    soort: Soort = "Eerste analyse opstellen"
    if eerste is not None:
        taken.append(
            ActiviteitTaak(
                soort,
                _status(eerste.status),
                eerste.gestart,
                uitkomst="Analyse opgeslagen" if eerste.run_id else None,
                reden=eerste.reden,
                resultaat_id=eerste.run_id,
                horizon=eerste.horizon,
                gevolg=(
                    "Er is geen nieuwe analyse; de vorige blijft gelden."
                    if run_id
                    else "Nog geen analyse."
                )
                if eerste.status == "mislukt"
                else None,
            )
        )
    elif run_id is None and snapshot is not None:
        taken.append(ActiviteitTaak(soort))
    if run_id is not None:
        advies = dossier.opdrachten.laatste(run_id)
        heeft_advies = bool(dossier.equity_intelligence.recommendations(run_id))
        soort = "Aanbeveling opstellen"
        taken.append(
            ActiviteitTaak(
                soort,
                _status(advies.status)
                if advies
                else "klaar"
                if heeft_advies
                else "nog niet gestart",
                advies.gestart if advies else None,
                dossier.opdrachten.eindtijd(run_id, advies.id) if advies else None,
                uitkomst="Aanbeveling opgeslagen" if heeft_advies else None,
                reden=advies.reden if advies else None,
                gevolg="Er is geen nieuwe analyse; de vorige blijft gelden."
                if advies and advies.status == "mislukt"
                else None,
                resultaat_id=run_id,
            )
        )
    return tuple(taken)


def _activiteit(dossier: Dossier, security: Security, now: datetime) -> Activiteit:
    snapshot = dossier.evidence.latest_snapshot_time(security.company_id)
    listings = _source_listings(security, now, strict=False)
    pogingen = dossier.evidence.import_pogingen(
        tuple(listing.id for listing in security.listings), eodhd_listing_id=listings.eodhd
    )
    imports = _imports(pogingen, snapshot) if pogingen or listings.eodhd or listings.esef else None
    documenten = [
        doc for doc in dossier.evidence.documents(security.id) if doc.withdrawn_at is None
    ]
    taken = tuple(
        taak
        for taak in (
            imports,
            _markt(dossier, security, listings, snapshot),
            _zoeken(dossier, security.id, documenten),
            _lezen(dossier, security.id, snapshot, documenten),
            *_analyses(dossier, security.id, snapshot),
        )
        if taak is not None
    )
    return Activiteit(taken, snapshot, any(taak.nieuwer_dan_snapshot for taak in taken))


def voor_aandeel(open_dossier: OpenDossier, effect: UUID, now: datetime) -> Activiteit:
    with open_dossier() as dossier:
        return _activiteit(dossier, dossier.securities.get_security(effect), now)


def voor_lijst(open_dossier: OpenDossier, now: datetime) -> list[AandeelActiviteit]:
    with open_dossier() as dossier:
        return [
            _dringendste(aandeel.id, _activiteit(dossier, aandeel, now))
            for aandeel in dossier.securities.list_securities()
        ]


def _dringendste(effect: UUID, activiteit: Activiteit) -> AandeelActiviteit:
    bezig = any(taak.status == "bezig" for taak in activiteit.taken)
    for status in ("mislukt", "bezig"):
        for taak in activiteit.taken:
            if taak.status == status:
                return AandeelActiviteit(effect, status, taak.soort, bezig)
    for taak in activiteit.taken:
        if taak.nieuwer_dan_snapshot:
            return AandeelActiviteit(effect, "verouderd", taak.soort)
    return AandeelActiviteit(effect)
