# ruff: noqa: RUF001 — Nederlandse typografie (maalteken, kastlijn) in rapportteksten
"""Vertaal de publieke contracten naar schema 8 van de rapportmodule (R2, Resultaat 3).

Eén pad: `schema8`. Financiële waarden komen uit de opgeslagen run (rekenversie 5 of hoger) of
het snapshot. Analytics bepaalt de koersdrempels op weergaveprecisie uit de opgeslagen kasstromen.
Een ontbrekend of ongeldig verplicht veld geeft ValueError met de oorzaak.
"""

from __future__ import annotations

import re
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any
from uuid import UUID

from aimm.analytics.decision import koersdrempel
from aimm.analytics.run_contracts import Document, Json, Run
from aimm.analytics.run_output import curve_heeft_verkoopmaatstaf
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.analysis_read import (
    historische_verkoopband,
    verkoopsoort,
    voorbehouden,
    zonder_oude_voorbehouden,
)
from aimm.application.use_cases import koersformule, snapshot_boekjaren
from aimm.equity_intelligence.contracts import Aanbeveling, Onderbouwingsregel
from aimm.evidence.actualiteit import due_in_window, periods_until
from aimm.evidence.contracts import (
    SOURCE_NAMES,
    Citation,
    CloseRange,
    FiscalPeriod,
    Snapshot,
    SnapshotSource,
    SnapshotValue,
    SourceKind,
)
from aimm.evidence.contracts import Document as EvidenceDocument
from aimm.lokale_tijd import LOKALE_ZONE
from aimm.securities.contracts import Security

type Data = dict[str, Any]

FCFE_DEFINITIE = "FCFE: operationele kasstroom min investeringen plus netto schuldopname."
_KASFORMULE = "CFO - kascapex - rente en leases buiten CFO"
_KASDEFINITIE = (
    "Operationele kasstroom min betaalde investeringen en nog niet verwerkte rente "
    "en leasebetalingen."
)
GEEN_ADVIES = "GEEN ADVIES"
_MAANDEN = ("jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec")
_ROLLEN = {
    "negatief": "Negatief",
    "bescheiden tegenvaller": "Tegenvaller",
    "basis": "Basis",
    "positief": "Positief",
}
_SKILLROL = {
    "negatief": "negatief",
    "bescheiden tegenvaller": "tegenvaller",
    "basis": "basis",
    "positief": "positief",
}


@dataclass(frozen=True, slots=True)
class Rapportinvoer:
    security: Security
    run: Run
    snapshot: Snapshot
    # None: geen aanbeveling of de nieuwste heeft geen onderbouwing; het rapport volgt de
    # modelzone (M).
    aanbeveling: Aanbeveling | None
    citaten: dict[UUID, Citation]
    documenten: dict[UUID, EvidenceDocument]
    # Laagste en hoogste slotkoers in de 12 maanden tot en met de koersdatum, uit de levering
    # en bronrevisie van de vastgelegde P0; None als die niet eenduidig herleidbaar is.
    koersbereik: CloseRange | None = None
    kalender: tuple[FiscalPeriod, ...] = ()
    aanbeveling_aanwezig: bool = False
    # De laatste aanbevelingsopdracht van de run; noemt de stand als er geen aanbeveling is.
    opdracht: Aanbevelingsopdracht | None = None
    # Waarom het koersbereik ontbreekt als een dag niet in de rekenvaluta om te rekenen is.
    koersbereik_reden: str | None = None


def ontbreekt(onderdeel: str, reden: str | None = None) -> str:
    if reden is None:
        reden = {
            "maatstaf": "de analyse bevat geen verkoopmaatstaf",
            "kerncijfers": "het gekoppelde snapshot bevat hiervoor geen bruikbare cijfers",
            "historie": "er is geen vergelijkbare historische reeks vastgelegd",
            "curve": "de analyse bevat geen bruikbare waarderingsreeks",
            "controlepunten": "er is geen meetbare adviesdrempel vastgelegd",
        }.get(onderdeel, "dit onderdeel is niet vastgelegd in de analyse")
    return f"Nog geen {onderdeel}: {reden.rstrip('.')}."


def _object(waarde: Json, pad: str) -> Document:
    if not isinstance(waarde, dict):
        raise ValueError(f"{pad} ontbreekt in de run")
    return waarde


def _lijst(waarde: Json, pad: str) -> list[Json]:
    if not isinstance(waarde, list):
        raise ValueError(f"{pad} ontbreekt in de run")
    return waarde


def _decimaal(waarde: Json) -> Decimal | None:
    """Een opgeslagen getal op zijn opgeslagen precisie; None blijft None."""
    if waarde is None:
        return None
    if isinstance(waarde, bool) or not isinstance(waarde, int | Decimal | str):
        raise ValueError(f"Ongeldig getal in de run: {waarde!r}")
    try:
        decimaal = Decimal(waarde)
    except InvalidOperation:
        raise ValueError(f"Ongeldig getal in de run: {waarde!r}") from None
    if not decimaal.is_finite():
        raise ValueError(f"Ongeldig getal in de run: {waarde!r}")
    return decimaal


def getal(waarde: Json) -> float | None:
    """Een opgeslagen Decimal als float voor de geometrie; None blijft None."""
    decimaal = _decimaal(waarde)
    return None if decimaal is None else float(decimaal)


@dataclass(frozen=True, slots=True)
class Maat:
    """Een opgeslagen maat: waarde alleen bij status bruikbaar of conditioneel, anders de
    status met haar redenen."""

    waarde: float | None
    status: str
    redenen: tuple[str, ...]

    @property
    def bruikbaar(self) -> bool:
        return self.waarde is not None and self.status == "bruikbaar"

    def reden(self) -> str:
        redenen = ""
        for reden in self.redenen:
            scheiding = "" if not redenen else " " if redenen[-1] in ".!?" else "; "
            redenen += scheiding + reden
        return self.status + (": " + redenen if redenen else "")

    def kort(self) -> str:
        """Alleen blokkadestatus; anders de eerste reden met het aantal overige redenen."""
        if self.status == "geblokkeerd" or not self.redenen:
            return self.status
        rest = f" (+{len(self.redenen) - 1})" if len(self.redenen) > 1 else ""
        return f"{self.status}: {self.redenen[0]}{rest}"


def gebundeld(redenen: list[Json]) -> tuple[str, ...]:
    """De opgeslagen redenen, met één regel per reden die op meerdere scenariopaden terugkomt
    ('rol: reden'); de paden staan erachter. Er valt geen reden weg."""
    paden: dict[str, list[str]] = {}
    for reden in (str(r) for r in redenen):
        rol, _, tekst = reden.partition(": ")
        sleutel, pad = (tekst, rol) if rol in _ROLLEN and tekst else (reden, "")
        paden.setdefault(sleutel, [])
        if pad and pad not in paden[sleutel]:
            paden[sleutel].append(pad)
    uitkomst = []
    for tekst, rollen in paden.items():
        if not rollen:
            uitkomst.append(tekst)
        elif len(rollen) == 1:
            uitkomst.append(f"{rollen[0]}: {tekst}")
        else:
            wie = "alle scenario's" if set(rollen) == set(_ROLLEN) else ", ".join(rollen)
            uitkomst.append(f"{tekst.rstrip('.')} ({wie}).")
    return tuple(uitkomst)


def maat(document: Json, pad: str) -> Maat:
    gegevens = _object(document, pad)
    status = gegevens.get("status")
    redenen = gegevens.get("redenen", [])
    if not isinstance(status, str) or not isinstance(redenen, list):
        raise ValueError(f"{pad} mist status of redenen")
    return Maat(getal(gegevens.get("waarde")), status, gebundeld(redenen))


def statusmaat(document: Json, pad: str) -> Maat:
    """Status en redenen van een maat met een tekstwaarde (zoals de modelzone)."""
    gegevens = _object(document, pad)
    return maat({**gegevens, "waarde": None}, pad)


def datum_kort(dag: date, jaar: bool = True) -> str:
    return f"{dag.day} {_MAANDEN[dag.month - 1]}" + (f" {dag.year}" if jaar else "")


def _periodetekst(periode: Json) -> str:
    if not isinstance(periode, dict):
        return ""
    if periode.get("kind") == "boekjaar" and isinstance(periode.get("label"), str):
        return f"boekjaar {periode['label']}"
    einde = periode.get("end")
    if not isinstance(einde, str):
        return ""
    eindtekst = datum_kort(date.fromisoformat(einde))
    if periode.get("kind") == "ttm":
        return f"twaalf maanden t/m {eindtekst}"
    begin = periode.get("start")
    return (
        f"{datum_kort(date.fromisoformat(begin))} – {eindtekst}" if isinstance(begin, str) else ""
    )


def procent(waarde: float, decimalen: int = 1) -> str:
    tekst = f"{waarde * 100:.{decimalen}f}".replace(".", ",").replace("-", "\N{MINUS SIGN}")
    return tekst + "%"


@dataclass(slots=True)
class Bronnen:
    """Bronregister van het rapport: elke bron krijgt één nummer, in volgorde van gebruik."""

    rijen: list[Data] = field(default_factory=list)
    _sleutels: dict[tuple[str, ...], int] = field(default_factory=dict)
    _plaatsen: dict[int, list[str]] = field(default_factory=dict)

    def nummer(self, sleutel: tuple[str, ...], bron: Data) -> int:
        if sleutel not in self._sleutels:
            nummer = len(self.rijen) + 1
            self._sleutels[sleutel] = nummer
            soort = {
                "snapshot": "feit",
                "document": "feit",
                "analist": "aanname",
                "berekening": "berekening",
            }[bron["kind"]]
            self.rijen.append({"id": nummer, "soort": soort, **bron})
        return self._sleutels[sleutel]

    def snapshotwaarde(self, waarde: SnapshotValue) -> list[int]:
        """De Evidence-herkomst van een snapshotwaarde: één nummer per bronsoort en oorsprong.

        De bronregel noemt de oorsprong (een UUID verkort tot acht tekens), bij een document de
        gebruikte vindplaatsen, en de datum of het datumbereik van de gebruikte waarden. De
        vindplaats per waarde blijft in Evidence en het snapshot.
        """
        if waarde.origin == "afgeleid":
            naam = waarde.concept.replace("_", " ")
            dag = waarde.period.end if waarde.period else waarde.on_date
            feiten = ", ".join(
                dict.fromkeys(f"{SOURCE_NAMES[b.source]} {b.origin[:8]}" for b in waarde.sources)
            )
            regel = waarde.formula or waarde.notice or "afgeleid uit snapshot"
            return [
                self.nummer(
                    ("berekening", waarde.concept, str(dag)),
                    {
                        "title": f"{naam} ({dag}) · {regel} = {waarde.value} · {feiten}",
                        "short_title": naam,
                        "kind": "berekening",
                        "volledig": True,
                    },
                )
            ]
        return sorted({self._herkomst(bron, waarde) for bron in waarde.sources})

    def _oorsprong(self, bron: SourceKind, oorsprong: str, *dagen: date) -> int:
        """Eén nummer per bronsoort en oorsprong; de bronregel noemt het datumbereik."""
        soort = SOURCE_NAMES[bron]
        label = oorsprong if bron == "esef" else oorsprong[:8]
        nummer = self.nummer(
            ("snapshot", bron, oorsprong),
            {
                "title": f"{soort} · {label}",
                "short_title": soort,
                "kind": "snapshot",
                "url": None,
                "date_from": None,
                "date": None,
                "location": None,
                # De snapshotdatum staat één keer in de voetnoot van p. 5.
                "detail": None,
            },
        )
        rij = self.rijen[nummer - 1]
        for dag in dagen:
            rij["date_from"] = min(rij["date_from"] or dag.isoformat(), dag.isoformat())
            rij["date"] = max(rij["date"] or dag.isoformat(), dag.isoformat())
        return nummer

    def levering(self, levering: str, *dagen: date) -> int:
        """Een EODHD-levering met de handelsdagen van de gebruikte koersen."""
        return self._oorsprong("eodhd", levering, *dagen)

    def _herkomst(self, bron: SnapshotSource, waarde: SnapshotValue) -> int:
        dag = bron.on_date or (waarde.period.end if waarde.period else waarde.on_date)
        nummer = self._oorsprong(bron.source, bron.origin, *(() if dag is None else (dag,)))
        rij = self.rijen[nummer - 1]
        # Een vindplaats mag zelf een komma bevatten: houd de lijst apart bij.
        plaatsen = self._plaatsen.setdefault(nummer, [])
        if bron.source == "document" and bron.source_path not in plaatsen:
            plaatsen.append(bron.source_path)
            rij["location"] = ", ".join(plaatsen)
        return nummer

    def citaat(self, citaat: Citation, document: EvidenceDocument | None) -> int:
        """Een vastgelegd citaat: document, vindplaats, revisie en publicatiedatum."""
        herkomst = document.origins[0] if document and document.origins else None
        gepubliceerd = herkomst.published_on if herkomst else None
        naam = document.filename if document else str(citaat.document_id)
        return self.nummer(
            ("citaat", str(citaat.document_id), str(citaat.position), str(citaat.extraction_run)),
            {
                "title": naam,
                "short_title": naam,
                "kind": "document",
                "url": herkomst.final_url if herkomst else None,
                "date": None if gepubliceerd is None else gepubliceerd.isoformat(),
                "location": citaat.location,
                "detail": f"revisie {str(citaat.extraction_run)[:8]}",
            },
        )

    def analist(self, bron: Json, *, volledig: bool = False) -> list[int]:
        """Bronnen uit het aannamebestand van de run (analistinvoer)."""
        items = bron if isinstance(bron, list) else [] if bron is None else [bron]
        nummers = []
        for item in items:
            nummer = self.nummer(
                ("analist", str(item)),
                {
                    "title": f"Aannamebestand · {item}",
                    "group": "Aannamebestand · analistinvoer bij de run",
                    "place": str(item),
                    "short_title": "Aannamebestand",
                    "kind": "analist",
                    "url": None,
                    "date": None,
                    "location": None,
                    "detail": "analistinvoer bij de run",
                },
            )
            if volledig:
                self.rijen[nummer - 1]["volledig"] = True
            nummers.append(nummer)
        return nummers


def onderbouwingstekst(regel: Onderbouwingsregel, invoer: Rapportinvoer, bronnen: Bronnen) -> Data:
    """Een oordeeltekst (O) met de bronnummers van haar vastgelegde vindplaatsen."""
    nummers = [
        bronnen.citaat(invoer.citaten[b.citaat_id], invoer.documenten.get(b.document_id))
        for b in regel.bronnen
        if b.citaat_id in invoer.citaten
    ]
    if len(nummers) != len(regel.bronnen):
        raise ValueError(f"Een citaat van de onderbouwing ({regel.veld}) ontbreekt in Evidence")
    return {"label": "O", "text": regel.tekst, "source_refs": sorted(set(nummers))}


# ---------------------------------------------------------------------------- context


@dataclass(slots=True)
class _Context:
    """De gelezen invoer met de veelgebruikte opgeslagen waarden van de run."""

    invoer: Rapportinvoer
    bronnen: Bronnen
    uitvoer: Document
    waarden: Document
    herkomst: Document
    p0: float
    koersdatum: date
    valuta: str
    q: float
    houdgrens: float | None
    h: int
    advies: str
    modelzone: Maat
    irr: Maat
    koopgrens: Maat
    houdprijs: Maat
    volgprijzen: dict[str, Decimal]
    positielimiet: Maat
    oordelen: dict[str, Data]

    def scenarios(self) -> list[Document]:
        return [_object(s, "scenarios[]") for s in _lijst(self.uitvoer["scenarios"], "scenarios")]

    def geld(self, waarde: float | Decimal, decimalen: int = 2) -> str:
        teken = {"EUR": "€", "USD": "$", "GBP": "£"}.get(self.valuta, self.valuta + " ")
        bedrag = waarde.copy_abs() if isinstance(waarde, Decimal) else abs(waarde)
        tekst = f"{bedrag:,.{decimalen}f}".replace(",", " ").replace(".", ",")
        tekst = tekst.replace(" ", ".")
        return ("\N{MINUS SIGN}" if waarde < 0 else "") + teken + tekst


def _koersdatum(waarden: Document) -> date:
    dag = _object(waarden.get("peildatum"), "peildatum")
    delen = [dag.get(veld) for veld in ("jaar", "maand", "dag")]
    if any(deel is None for deel in delen):
        raise ValueError("peildatum (jaar, maand, dag) ontbreekt in de run")
    try:
        # Toets op de opgeslagen precisie dat elk deel een geheel getal is: een float rondt
        # 20.0000000000000001 af tot 20 en int() kapt een fractie af.
        getallen = [_decimaal(deel) for deel in delen]
        if not all(g is not None and g == g.to_integral_value() for g in getallen):
            raise ValueError
        return date(*(int(g) for g in getallen if g is not None))
    except ValueError:
        raise ValueError(f"peildatum in de run is geen geldige datum: {dag}") from None


def _volgprijzen(gewogen: Document, waarden: Document, houdmaat: Json) -> dict[str, Decimal]:
    p0 = _decimaal(waarden.get("p0"))
    q = _decimaal(waarden.get("q"))
    houdgrens = _decimaal(_object(houdmaat, "houdgrens").get("waarde"))
    verkoop = _decimaal(_object(gewogen.get("verkoop"), "gewogen.verkoop").get("waarde"))
    dividenden = tuple(
        _decimaal(d) for d in _lijst(gewogen.get("dividenden"), "gewogen.dividenden")
    )
    if p0 is None or q is None or houdgrens is None or verkoop is None or None in dividenden:
        raise ValueError("De koers, normen of gewogen kasstromen voor de volgdrempels ontbreken")
    decimalen = max(2, len(format(p0, "f").partition(".")[2].rstrip("0")))
    kasstromen = tuple(d for d in dividenden if d is not None)
    return {
        "koopgrens": koersdrempel(kasstromen, verkoop, q, decimalen),
        "houdprijs": koersdrempel(kasstromen, verkoop, houdgrens, decimalen),
    }


def _context(invoer: Rapportinvoer) -> _Context:
    run = zonder_oude_voorbehouden(invoer.run)
    uitvoer = run.uitvoer
    waarden = _object(run.opgeloste_invoer.get("waarden"), "waarden")
    herkomst = _object(run.opgeloste_invoer.get("herkomst"), "herkomst")
    p0 = getal(waarden.get("p0"))
    q = getal(waarden.get("q"))
    h = getal(waarden.get("h"))
    if p0 is None or p0 <= 0 or q is None or h is None:
        raise ValueError("P0, q of H ontbreekt in de run")
    p0_bron = _object(herkomst.get("p0", {}), "herkomst.p0")
    valuta = p0_bron.get("valuta")
    bronnen = Bronnen()
    oordelen: dict[str, Data] = (
        {}
        if invoer.aanbeveling is None
        else {
            regel.veld: onderbouwingstekst(regel, invoer, bronnen)
            for regel in invoer.aanbeveling.onderbouwing
            if regel.veld != "volgmoment"
        }
    )
    gewogen = _object(uitvoer.get("gewogen"), "gewogen")
    modelzone = statusmaat(uitvoer.get("modelzone"), "modelzone")
    zone = _zonelabel(uitvoer.get("modelzone"))
    advies = (
        "GEEN OORDEEL"
        if run.geen_oordeel
        else invoer.aanbeveling.uitkomst
        if invoer.aanbeveling is not None
        else zone
        if zone is not None
        else GEEN_ADVIES
    )
    return _Context(
        invoer=invoer,
        bronnen=bronnen,
        uitvoer=uitvoer,
        waarden=waarden,
        herkomst=herkomst,
        p0=p0,
        koersdatum=_koersdatum(waarden),
        valuta=valuta if isinstance(valuta, str) else invoer.security.currency,
        q=q,
        houdgrens=maat(uitvoer.get("houdgrens"), "houdgrens").waarde,
        h=int(h),
        advies=advies,
        modelzone=modelzone,
        irr=maat(gewogen.get("irr"), "gewogen.irr"),
        koopgrens=maat(gewogen.get("koopgrens"), "gewogen.koopgrens"),
        houdprijs=maat(uitvoer.get("houdprijs"), "houdprijs"),
        volgprijzen=_volgprijzen(gewogen, waarden, uitvoer.get("houdgrens"))
        if zone is not None
        else {},
        positielimiet=maat(uitvoer.get("positielimiet"), "positielimiet"),
        oordelen=oordelen,
    )


def _zone_tekst(zone: Maat) -> str:
    if zone.status == "bruikbaar" and zone.waarde is None:
        return "onbekend"
    return zone.reden()


def _zonelabel(document: Json) -> str | None:
    zone = _object(document, "modelzone")
    waarde = zone.get("waarde")
    return waarde if isinstance(waarde, str) else None


def _maattekst(m: Maat, opmaak: str) -> str:
    """Een waarde in weergaveprecisie, of de opgeslagen status met reden."""
    if m.waarde is None:
        return m.reden()
    tekst = opmaak.format(m.waarde).replace(".", ",")
    return tekst if m.status == "bruikbaar" else f"{tekst} ({m.reden()})"


def _of_ontbreekt(m: Maat, veld: str, opmaak: str, *, kort: bool = False) -> str:
    """Status en redenen van de run, of een toelichting bij de ontbrekende waarde."""
    if m.waarde is None and not m.redenen:
        return ontbreekt(veld)
    if not m.bruikbaar:
        # Geen getal bij een maat die niet bruikbaar is: alleen status en redenen.
        return m.kort() if kort else m.reden()
    return _maattekst(m, opmaak)


# ------------------------------------------------------------------------ snapshot


def _boekjaarwaarden(ctx: _Context, begrip: str) -> list[SnapshotValue]:
    """De boekjaarwaarden van één begrip uit het snapshot van de run, oudste eerst."""
    rijen = [
        w
        for w in ctx.invoer.snapshot.values
        if w.concept == begrip and w.period is not None and w.period.kind == "boekjaar"
    ]
    rijen.sort(key=lambda w: w.period.end if w.period else date.min)
    return rijen


def _jaarwaarden(ctx: _Context, begrip: str, aantal: int) -> list[tuple[SnapshotValue, list[int]]]:
    """De laatste `aantal` boekjaarwaarden van één begrip met hun bronnummers. Alleen een
    getoond boekjaar krijgt een bronnummer, zodat p. 5 geen ongebruikte bron noemt."""
    return [(w, ctx.bronnen.snapshotwaarde(w)) for w in _boekjaarwaarden(ctx, begrip)[-aantal:]]


def _schaal(waarden: list[float]) -> tuple[float, str]:
    grootste = max((abs(w) for w in waarden), default=0)
    for deler, naam in ((1e9, "mrd"), (1e6, "mln")):
        if grootste >= deler:
            return deler, naam
    return 1.0, ""


# ------------------------------------------------------------------------ pagina 1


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
    for waarde in snapshot.values:
        if waarde.concept == verwezen.get("snapshot") and (
            str(waarde.on_date) == verwezen.get("datum")
            if "datum" in verwezen
            else waarde.period is not None and waarde.period.label == label
        ):
            return waarde
    raise ValueError(f"herkomst.p0 verwijst naar {verwezen} buiten het runsnapshot")


def _invoerbronnen(ctx: _Context, invoer: Document, bron: Json) -> list[int]:
    """De bronnen van een rapportinvoer: de snapshotwaarden waarnaar een door AIMM gevuld
    veld verwijst (spec 34), anders de analistinvoer van `bron`."""
    verwijzingen = invoer.get("snapshotwaarden")
    if not isinstance(verwijzingen, list):
        return ctx.bronnen.analist(bron)
    nummers: list[int] = []
    for verwijzing in verwijzingen:
        verwezen = _object(verwijzing, "snapshotwaarden[]")
        for waarde in ctx.invoer.snapshot.values:
            if waarde.concept == verwezen.get("snapshot") and (
                str(waarde.on_date) == verwezen.get("datum")
                if "datum" in verwezen
                else waarde.period is not None and waarde.period.label == verwezen.get("periode")
            ):
                nummers += ctx.bronnen.snapshotwaarde(waarde)
    return sorted(set(nummers))


def _p0_omrekening(ctx: _Context) -> Document | None:
    bron = _object(ctx.herkomst.get("p0", {}), "herkomst.p0")
    fx = bron.get("omrekening")
    if isinstance(fx, dict) and (fx.get("fx_datum") or fx.get("koerseenheid", 1) != 1):
        return fx
    return None


def _p0_bronnen(ctx: _Context) -> list[int]:
    """De bron van P0 volgens de vastgelegde herkomst: de snapshotwaarde waarnaar de run
    verwijst, anders de analistinvoer, ook als een slotkoers toevallig hetzelfde bedrag heeft."""
    waarde = p0_waarde(ctx.invoer.run, ctx.invoer.snapshot)
    if waarde is not None:
        refs = ctx.bronnen.snapshotwaarde(waarde)
        if fx := _p0_omrekening(ctx):
            for item in ctx.invoer.snapshot.values:
                if (
                    item.concept == "wisselkoers"
                    and item.on_date == waarde.on_date
                    and fx.get("fx_datum")
                ):
                    refs.extend(ctx.bronnen.snapshotwaarde(item))
            refs.append(
                ctx.bronnen.nummer(
                    ("p0",),
                    {
                        "kind": "berekening",
                        "short_title": "Koers P0",
                        "volledig": True,
                        "title": f"P0 = {koersformule(fx)} = {ctx.waarden['p0']} {ctx.valuta}",
                    },
                )
            )
        return sorted(set(refs))
    bron = _object(ctx.herkomst.get("p0", {}), "herkomst.p0")
    return ctx.bronnen.analist(bron.get("reden") or "P0 uit het aannamebestand")


def koersvenster(run: Run) -> tuple[date, date]:
    """Het venster van het koersbereik: de 12 maanden tot en met de koersdatum van de run
    (de begindag zelf valt erbuiten)."""
    eind = _koersdatum(_object(run.opgeloste_invoer.get("waarden"), "waarden"))
    jaar = eind.year - 1
    # 29 februari: een jaar eerder bestaat de dag niet; 28 februari is dan de begindag.
    return date(jaar, eind.month, min(eind.day, 28 if eind.month == 2 else eind.day)), eind


def _koersbereik(ctx: _Context) -> Data | None:
    """Het koersbereik (F) met handelsdatums; de bronmarkering is die van de P0-levering."""
    bereik = ctx.invoer.koersbereik
    if bereik is None:
        return None
    nummer = ctx.bronnen.levering(
        str(bereik.delivery_id), bereik.low.trade_date, bereik.high.trade_date
    )
    begin, eind = koersvenster(ctx.invoer.run)

    def centen(koers: Decimal) -> str:
        # Weergave op centen vanuit de opgeslagen Decimal, zonder floatafronding.
        return ctx.geld(float(koers.quantize(Decimal("0.01"), ROUND_HALF_UP)))

    return {
        "low": float(bereik.low.close),
        "high": float(bereik.high.close),
        "low_label": f"laag {datum_kort(bereik.low.trade_date)} · {centen(bereik.low.close)}",
        "high_label": f"hoog {datum_kort(bereik.high.trade_date)} · {centen(bereik.high.close)}",
        # Het venster: de 12 maanden tot en met de koersdatum (begin exclusief).
        "label": f"slotbereik 12 maanden (F) [{nummer}]",
        "window": f"{datum_kort(begin + timedelta(days=1))}–{datum_kort(eind)}",
    }


def _betaald_dividend(ctx: _Context) -> Data:
    """Het gerealiseerde jaartotaal en zijn vindplaats rechtstreeks uit het runsnapshot."""
    waarden = [
        w
        for w in _boekjaarwaarden(ctx, "betaald_dividend")
        if w.currency == ctx.valuta
        and w.period is not None
        and w.period.end <= ctx.invoer.snapshot.reference_date
    ]
    if not waarden:
        return {"label": None, "period": None, "source_refs": []}
    waarde = waarden[-1]
    return {
        "label": ctx.geld(float(waarde.value)),
        "period": waarde.period.label if waarde.period else "",
        "source_refs": ctx.bronnen.snapshotwaarde(waarde),
    }


def _uitkering(ctx: _Context) -> Data:
    """Netto uitkeringsrendement uit `uitkeringsrendement` van de run, of status met reden."""
    gegevens = _object(ctx.uitvoer.get("uitkeringsrendement"), "uitkeringsrendement")
    totaal = maat(gegevens.get("totaal"), "uitkeringsrendement.totaal")
    dividend = maat(gegevens.get("dividend"), "uitkeringsrendement.dividend")
    netto = maat(gegevens.get("netto_inkooprendement"), "netto_inkooprendement")
    refs: list[int] = []
    for veld in ("dividend", "inkoop", "uitgifte", "beurswaarde"):
        onderdeel = gegevens.get(veld)
        if isinstance(onderdeel, dict):
            if veld == "beurswaarde" and onderdeel.get("waarde") is not None:
                refs.append(
                    ctx.bronnen.nummer(
                        ("beurswaarde",),
                        {
                            "kind": "berekening",
                            "short_title": "Beurswaarde",
                            "title": "Beurswaarde = P0 × uitstaande aandelen bij P0",
                            "volledig": True,
                        },
                    )
                )
            elif veld != "beurswaarde":
                refs += _invoerbronnen(ctx, onderdeel, onderdeel.get("bron"))
    dividendbron = _object(gegevens.get("dividend"), "dividend")
    betaald = _betaald_dividend(ctx)
    refs += betaald["source_refs"]
    totaaldoc = _object(gegevens["totaal"], "totaal") if totaal.bruikbaar else dividendbron
    return {
        "total": totaal.waarde if totaal.bruikbaar else None,
        "total_label": procent(totaal.waarde)
        if totaal.bruikbaar and totaal.waarde is not None
        else None,
        "reason": totaal.kort(),
        "period": str(totaaldoc.get("periode") or ""),
        "basis": str(totaaldoc.get("grondslag") or ""),
        "dividend": dividend.waarde if dividend.bruikbaar else None,
        "dividend_paid_label": betaald["label"],
        "dividend_paid_period": betaald["period"],
        "dividend_paid_refs": betaald["source_refs"],
        "dividend_reason": None if dividend.bruikbaar else dividend.kort(),
        "buyback": netto.waarde if netto.bruikbaar else None,
        "buyback_reason": None if netto.bruikbaar else netto.kort(),
        "source_refs": sorted(set(refs)),
    }


def _bladeren(waarde: Json, pad: str = "") -> dict[str, Json]:
    """Elk blad van een opgeslagen invoerwaarde met zijn pad ('scenarios[0].verkoopaanname')."""
    if isinstance(waarde, dict):
        return {
            k: v
            for sleutel, sub in waarde.items()
            for k, v in _bladeren(sub, f"{pad}.{sleutel}").items()
        }
    if isinstance(waarde, list) and any(isinstance(v, dict | list) for v in waarde):
        return {
            k: v for i, sub in enumerate(waarde) for k, v in _bladeren(sub, f"{pad}[{i}]").items()
        }
    return {pad.lstrip("."): waarde}


def _rolbladen(waarde: Json, sleutel: str) -> dict[tuple[str | None, str], Json]:
    """De bladen per (scenariorol, pad); scenario's tellen op `rol`, niet op hun positie."""
    if sleutel == "scenarios" and isinstance(waarde, list):
        return {
            (str(s.get("rol")) if isinstance(s, dict) else None, pad): v
            for s in waarde
            for pad, v in _bladeren(s, sleutel).items()
        }
    return {(None, pad): v for pad, v in _bladeren(waarde, sleutel).items()}


def _gelijk(centraal: Json, waarde: Json) -> bool:
    """Gelijke opgeslagen waarden; een getal als string ('0.2') is gelijk aan zijn Decimal."""
    if centraal == waarde:
        return True
    try:
        return Decimal(str(centraal)) == Decimal(str(waarde))
    except InvalidOperation:
        return False


# Bladen die per scenario met de scenarionamen van p. 1 verschijnen: begrip en weergave.
_PER_SCENARIO = {
    "ev_ebitda": ("EV/EBITDA", "{}×"),
    "p_fcfe": ("", "P/FCFE {}"),
    "gewicht": ("gewicht", "{}"),
}


def _aanname(ctx: _Context, wijzigingen: Document) -> str:
    """De gewijzigde aanname van een gevoeligheid: elk blad dat afwijkt van de centrale invoer
    van de run, met zijn opgeslagen waarde (één keer per waarde, ook als elk scenario hem
    krijgt). EV/EBITDA, P/FCFE en gewicht noemen de scenario's die de waarde krijgen. Bij een
    gewijzigde verkoopaanname staat P0 van de run erbij."""
    delen: list[str] = []
    per_scenario: dict[str, dict[str, list[str]]] = {}
    verkoop = False
    volgorde = list(_ROLLEN)
    for sleutel in sorted(wijzigingen):
        centraal = _rolbladen(ctx.waarden.get(sleutel), sleutel)
        bladen = _rolbladen(wijzigingen[sleutel], sleutel)
        for (rol, pad), waarde in sorted(
            bladen.items(),
            key=lambda b: volgorde.index(b[0][0]) if b[0][0] in volgorde else len(volgorde),
        ):
            naam = re.sub(r"\[\d+\]", "", pad).rsplit(".", 1)[-1]
            if ((rol, pad) in centraal and _gelijk(centraal[rol, pad], waarde)) or naam == "naam":
                continue
            verkoop = verkoop or "verkoopaanname" in pad
            if rol is not None and naam in _PER_SCENARIO:
                tekst = _PER_SCENARIO[naam][1].format(str(waarde).replace(".", ","))
                per_scenario.setdefault(naam, {}).setdefault(tekst, []).append(
                    _ROLLEN.get(rol, rol)
                )
                continue
            if isinstance(waarde, list):
                deel = f"{naam.replace('_', ' ')} " + "; ".join(str(v) for v in waarde)
            elif naam == "bedrag_per_aandeel":
                deel = f"verkoop {ctx.geld(getal(waarde) or 0.0)} per aandeel"
            elif naam in ("q", "houdgrens"):
                deel = f"{naam} {procent(getal(waarde) or 0.0)}"
            else:
                deel = f"{naam.replace('_', ' ')} {str(waarde).replace('.', ',')}"
            if deel not in delen:
                delen.append(deel)
    for naam, waarden in per_scenario.items():
        groepen = "; ".join(f"{', '.join(rollen)} {tekst}" for tekst, rollen in waarden.items())
        delen.append(f"{_PER_SCENARIO[naam][0]} {groepen}".strip())
    if verkoop:
        delen.append(f"bij P0 {ctx.geld(ctx.p0)}")
    return ", ".join(delen) or ", ".join(sorted(wijzigingen))


def _gevoeligheden(ctx: _Context) -> list[Data]:
    rijen = ctx.uitvoer.get("gevoeligheden")
    if not isinstance(rijen, list):
        return []
    centraal = _zonelabel(ctx.uitvoer.get("modelzone"))
    uitkomst: list[Data] = []
    for rij in rijen:
        gegevens = _object(rij, "gevoeligheden[]")
        zone = _zonelabel(gegevens.get("modelzone"))
        irr = maat(gegevens.get("irr"), "gevoeligheden[].irr")
        zonemaat = statusmaat(gegevens.get("modelzone"), "gevoeligheden[].modelzone")
        wijzigingen = _object(gegevens.get("wijzigingen", {}), "wijzigingen")
        omslag = zone is not None and centraal is not None and zone != centraal
        uitkomst.append(
            {
                "name": str(gegevens.get("naam")),
                "assumption": _aanname(ctx, wijzigingen),
                "irr": irr.waarde,
                "irr_label": _maattekst(irr, "{:.1%}"),
                "zone": zone,
                "zone_label": zone if zone is not None else _zone_tekst(zonemaat),
                "flip": omslag,
            }
        )
    return uitkomst


_ADVIEZEN = {
    "KOPEN": "Kopen",
    "HOUDEN": "Houden",
    "AFBOUWEN": "Afbouwen",
    "VERKOPEN": "Verkopen",
    "ONVOLDOENDE BASIS": "Onvoldoende basis",
}
NIET_IN_VERSIE = "niet in deze versie"
# Rekenversie waarin de vier rekenvelden van p. 1 bestaan; een oudere run toont NIET_IN_VERSIE.
_VELDVERSIE = 6
_GRENS = Decimal("0.01")


def _kop(ctx: _Context, veld: str) -> str:
    """De onderbouwingskop (O): tekst vóór de eerste ': ' met 1 tot 40 tekens, anders een lacune."""
    regel = ctx.oordelen.get(veld)
    if regel is None:
        return "Nog geen oordeel"
    kop, scheiding, _ = str(regel["text"]).partition(": ")
    return kop if scheiding and kop.strip() and len(kop) <= 40 else "Oordeel"


def _toelichting(ctx: _Context, veld: str) -> Data | None:
    regel = ctx.oordelen.get(veld)
    if regel is None:
        return None
    tekst = str(regel["text"])
    _, scheiding, inhoud = tekst.partition(": ")
    return {**regel, "text": inhoud if scheiding else tekst}


def _op_de_grens(afstanden: Document) -> str | None:
    """Het grenslabel uit de opgeslagen, ongeronde grensafstanden (bruikbaar, |afstand| ≤ 1%)."""
    raak = []
    for veld in ("koopgrens", "houdprijs"):
        gegevens = _object(afstanden.get(veld), f"grensafstanden.{veld}")
        afstand = _decimaal(gegevens.get("waarde"))
        raak.append(
            gegevens.get("status") == "bruikbaar"
            and afstand is not None
            and afstand.copy_abs() <= _GRENS
        )
    koop, houd = raak
    if koop and houd:
        return "both"
    return "buy" if koop else "sell" if houd else None


def _veld(ctx: _Context, document: Json, pad: str) -> Maat:
    """Een rekenveld van rekenversie 6; een oudere run kent het veld niet."""
    if ctx.invoer.run.calculation_version < _VELDVERSIE:
        return Maat(None, NIET_IN_VERSIE, ())
    return maat(document, pad)


def _marges(ctx: _Context, boekjaren: list[Document]) -> Data:
    """Underlying en gerapporteerde EBIT-marge van de laatste drie boekjaren (M) en de EBIT-marge
    van Basis in jaar 1 uit de opgeloste invoer."""
    rijen, noten = [], []
    for jaar in boekjaren[-3:]:
        label = str(jaar.get("jaar"))
        maatstaven = _object(jaar.get("maatstaven"), "maatstaven")
        rij: Data = {"year": label}
        for sleutel, naam, m in (
            ("underlying", "underlying", _veld(ctx, maatstaven.get("underlying_marge"), "marge")),
            ("reported", "gerapporteerd", maat(maatstaven.get("ebitmarge"), "ebitmarge")),
        ):
            rij[sleutel] = m.waarde if m.bruikbaar else None
            if not m.bruikbaar:
                noten.append((naam, label, m))
        rijen.append(rij)
    basis = next(
        (
            s
            for s in _lijst(ctx.waarden.get("scenarios", []), "waarden.scenarios")
            if isinstance(s, dict) and s.get("rol") == "basis"
        ),
        None,
    )
    jaren = basis.get("jaren") if basis else None
    model = (
        getal(_object(jaren[0], "jaren[0]").get("ebitmarge"))
        if isinstance(jaren, list) and jaren
        else None
    )
    return {
        "rows": rijen,
        "model": model,
        "model_label": None if model is None else "model " + procent(model),
        "notes": _noten(noten),
        "reason": None
        if rijen
        else f"underlying: {NIET_IN_VERSIE} · {ontbreekt('kerncijfers')}"
        if ctx.invoer.run.calculation_version < _VELDVERSIE
        else ontbreekt("kerncijfers"),
    }


def _noten(noten: list[tuple[str, str, Maat]]) -> list[list[str]]:
    """Per waarde zonder getal: de lange vorm (status met redenen) en de korte (status), één
    keer per maatstaf en status met de boekjaren erbij."""
    groepen: dict[tuple[str, str, str], list[str]] = {}
    for naam, jaar, m in noten:
        reden = m.status if m.status == "geblokkeerd" else m.reden()
        groepen.setdefault((naam, reden, m.status), []).append(jaar)
    return [
        [f"{naam} {', '.join(jaren)}: {reden}", f"{naam} {', '.join(jaren)}: {status}"]
        for (naam, reden, status), jaren in groepen.items()
    ]


def _omzet(ctx: _Context, boekjaren: list[Document]) -> Data:
    """Netto-omzet (F) van de laatste drie afgesloten boekjaren van de run uit het snapshot, met
    de omzetgroei (M) van de run voor hetzelfde boekjaar; een jaar zonder omzet is een lacune."""
    oud = ctx.invoer.run.calculation_version < _VELDVERSIE
    if not boekjaren:
        reden = ontbreekt("kerncijfers")
        return {
            "rows": [],
            "reason": f"groei: {NIET_IN_VERSIE} · {reden}" if oud else reden,
            "notes": [],
        }
    snapshot = {w.period.label: w for w in _boekjaarwaarden(ctx, "netto_omzet") if w.period}
    laatste = [(str(j.get("jaar")), j) for j in boekjaren[-3:]]
    getoond = [snapshot[label] for label, _ in laatste if label in snapshot]
    deler, naam = _schaal([float(w.value) for w in getoond])
    rijen, noten = [], []
    for label, jaar in laatste:
        waarde = snapshot.get(label)
        m = _veld(
            ctx, _object(jaar.get("maatstaven"), "maatstaven").get("omzetgroei"), "omzetgroei"
        )
        if not m.bruikbaar:
            noten.append(("groei", label, m))
        rijen.append(
            {
                "year": label,
                "value": None if waarde is None else float(waarde.value) / deler,
                # Uitleg hoort onder de reeks, nooit in een smal staaflabel.
                "label": "—"
                if waarde is None
                else f"{float(waarde.value) / deler:.1f}".replace(".", ","),
                # Alleen een getoond boekjaar krijgt een bronnummer (geen ongebruikte bron op p. 5).
                "refs": [] if waarde is None else ctx.bronnen.snapshotwaarde(waarde),
                "growth": m.waarde if m.bruikbaar else None,
                "growth_label": (
                    ("+" if (m.waarde or 0) > 0 else "") + procent(m.waarde)
                    if m.bruikbaar and m.waarde is not None
                    else "—"
                ),
            }
        )
    valuta = (getoond[-1].currency if getoond else None) or ctx.valuta
    ontbrekende_jaren = [str(r["year"]) for r in rijen if r["value"] is None]
    return {
        "rows": rijen,
        "unit": f"{naam} {valuta}".strip(),
        "notes": _noten(noten),
        "missing_reason": ontbreekt(
            "netto-omzet (" + ", ".join(ontbrekende_jaren) + ")",
            "niet vastgelegd in het gekoppelde snapshot",
        )
        if ontbrekende_jaren
        else None,
    }


def _kerncijfer(m: Maat, opmaak: Any) -> Data:
    if m.bruikbaar and m.waarde is not None:
        return {"value": opmaak(m.waarde), "status": None}
    return {"value": None, "status": m.status if m.status == NIET_IN_VERSIE else m.kort()}


def _kerncijfers(ctx: _Context, boekjaren: list[Document]) -> list[Data]:
    kas = _veld(ctx, ctx.uitvoer.get("kasrendement_j1"), "kasrendement_j1")
    if boekjaren:
        laatste = boekjaren[-1]
        jaar = str(laatste.get("jaar"))
        schuld = _veld(
            ctx,
            _object(laatste.get("maatstaven"), "maatstaven").get("nettoschuld_ebitda"),
            "nettoschuld_ebitda",
        )
    else:
        # Zonder afgesloten boekjaar: een v5-run kent het veld nog steeds niet.
        oud = ctx.invoer.run.calculation_version < _VELDVERSIE
        jaar = ""
        schuld = Maat(None, NIET_IN_VERSIE if oud else ontbreekt("kerncijfers"), ())
    return [
        _kerncijfer(kas, procent) | {"label": "kasrendement J1 · FCFE Basis op beurswaarde (M)"},
        _kerncijfer(schuld, _multipletekst)
        | {"label": f"nettoschuld incl. leases / EBITDA {jaar} (M)".replace("  ", " ")},
    ]


def _verkoopkeuzes(ctx: _Context) -> str:
    keuzes, refs = [], []
    kort = {
        "negatief": "neg",
        "bescheiden tegenvaller": "tegen",
        "basis": "basis",
        "positief": "pos",
    }
    for scenario in ctx.scenarios():
        rol = str(scenario.get("rol"))
        multiple = _verkoopmultiple(scenario, verkoopsoort(scenario))
        if multiple is None:
            continue
        keuzes.append(kort.get(rol, rol) + " " + _multipletekst(multiple))
        herkomst = ctx.herkomst.get(f"scenarios[{rol}].verkoopaanname")
        reden = herkomst.get("reden") if isinstance(herkomst, dict) else None
        if isinstance(reden, str) and reden.strip():
            refs += ctx.bronnen.analist(reden)
    return (
        "Keuze: " + "; ".join(keuzes) + " " + " ".join(f"[{n}]" for n in sorted(set(refs)))
        if keuzes
        else ""
    )


def _historiemaatstaf(ctx: _Context, ladder: Data) -> Data:
    """#16a: de verkoopmaatstaf van Basis bij P0 tegenover haar eigen historie (lacunes van de
    bestaande maatstafcontrole)."""
    naam = ladder.get("metric_label")
    if naam is None:
        return {"label": None, "reason": ladder.get("reason", ontbreekt("maatstaf"))}
    historie = _object(ctx.uitvoer.get("historie"), "historie")
    punten: list[Data] = []
    jaren: list[str] = []
    if naam == "EV/EBITDA":
        for jaar in _lijst(historie.get("boekjaren", []), "boekjaren"):
            gegevens = _object(jaar, "boekjaren[]")
            ev = maat(_object(gegevens.get("multiples"), "multiples").get("ev_ebitda"), "ev_ebitda")
            if ev.bruikbaar and ev.waarde is not None:
                punten.append({"label": str(gegevens.get("jaar")), "value": ev.waarde})
        band = historie.get("ev_band")
        if isinstance(band, dict) and ladder.get("history"):
            jaren = [str(j) for j in _lijst(band.get("jaren", []), "historie.ev_band.jaren")]
    return {
        "label": naam,
        "years": f"{jaren[0]}–{jaren[-1]}" if jaren else None,
        "now": ladder.get("current"),
        "now_period": ladder.get("current_period", ""),
        "band": ladder.get("history") or [],
        "points": punten,
        "reason": " ".join([_verkoopkeuzes(ctx), *ladder.get("limitations", [])]) or None,
    }


def _omslag(ctx: _Context, ladder: Data, curve: Data, ankers: Document) -> Data:
    """#19b: de drie opgeslagen curveankers in de verkoopmaatstaf van Basis, alleen bij een
    passende grondslag; anders dezelfde curvelacune als p. 3. Een onbruikbaar anker toont zijn
    opgeslagen status in plaats van een waarde en tick."""
    naam = ladder.get("metric_label")
    titel = f"{naam or 'Verkoopmaatstaf'} over {ctx.h} jaar"
    if naam is None or not curve["points"]:
        return {"title": titel, "reason": " ".join(curve["limitations"]) or ontbreekt("curve")}
    waarden: dict[str, float | None] = {}
    statussen = []
    for sleutel, tekst in (
        ("model", "model"),
        ("q", "Kopen vanaf"),
        ("houdgrens", "Verkopen onder"),
    ):
        m = maat(ankers[sleutel], f"curve.ankers.{sleutel}") if sleutel in ankers else None
        waarden[sleutel] = m.waarde if m is not None and m.bruikbaar else None
        if m is not None and not m.bruikbaar:
            statussen.append(f"{tekst}: {m.kort()}")
    negatief = None
    basis = _basispad(ctx)
    for scenario in ctx.scenarios():
        if scenario.get("rol") == "negatief" and basis is not None:
            eigen, basiswaarde = (
                _verkoopmultiple(s, verkoopsoort(basis)) for s in (scenario, basis)
            )
            if eigen is not None and eigen != basiswaarde:
                negatief = eigen
    return {
        "title": titel,
        "metric": naam,
        "model": waarden["model"],
        "hold": waarden["houdgrens"],
        "required": waarden["q"],
        "now": curve["multiple"]["now"],
        "now_period": ladder.get("current_period", ""),
        "band": ladder.get("history") or [],
        "negative": negatief,
        "anchor_status": statussen,
        # Het onderschrift noemt een ontbrekende historie al zelf; de overige lacunes blijven.
        "reason": " ".join(x for x in curve["limitations"] if x != ontbreekt("historie")) or None,
    }


def _verkoopmultiple(scenario: Document, soort: str | None) -> float | None:
    """De opgeslagen verkoopmultiple van een pad in de maatstaf `soort`, of None."""
    sleutel = {"P/FCFE": "p_fcfe", "EV/EBITDA": "ev_ebitda"}.get(soort or "")
    if sleutel is None or verkoopsoort(scenario) != soort:
        return None
    aanname = scenario.get("verkoopaanname")
    waarde = aanname.get(sleutel) if isinstance(aanname, dict) else None
    with suppress(ValueError):
        return getal(waarde)
    return None


def _stresspad(ctx: _Context) -> Data:
    stress = _object(ctx.uitvoer.get("stress"), "stress")
    rol = str(stress.get("rol"))
    verlies = maat(stress.get("verlies_p0"), "stress.verlies_p0")
    pad = f"Stresspad {_ROLLEN.get(rol, rol)}: "
    if not verlies.bruikbaar or verlies.waarde is None:
        tekst, soort = pad + verlies.status, "status"
    elif verlies.waarde > 0:
        tekst, soort = pad + "verlies " + procent(verlies.waarde), "loss"
    elif verlies.waarde < 0:
        tekst, soort = pad + "winst " + procent(-verlies.waarde), "gain"
    else:
        tekst, soort = pad + "0%", "zero"
    limiet = ctx.positielimiet
    return {
        "text": tekst,
        "kind": soort,
        # De lange en de korte vorm; de renderer kiest wat in het vak past.
        "limit": [
            "positielimiet " + vorm
            for vorm in (
                [procent(limiet.waarde, 0)] * 2
                if limiet.bruikbaar and limiet.waarde is not None
                else [_of_ontbreekt(limiet, "positielimiet", "{}", kort=True), limiet.status]
            )
        ],
    }


def _eindmultiple_basis(ctx: _Context) -> list[str]:
    basis = next((s for s in ctx.scenarios() if s["rol"] == "basis"), {})
    eind = basis.get("eindmultiple")
    tekst = "Impliciete economische multiple op H · Basis "
    if eind is None:
        return [tekst + "—"] * 2
    m = maat(eind, "eindmultiple")
    kort = tekst + (f"{m.waarde:.1f}×".replace(".", ",") if m.waarde is not None else m.status)
    if m.waarde is not None and not m.bruikbaar:
        kort += f" ({m.status})"
    band = historische_verkoopband(ctx.uitvoer.get("historie"), verkoopsoort(basis))
    laag, hoog = getal(band.get("laag")), getal(band.get("hoog"))
    if laag is not None and hoog is not None:
        return [kort + f" · historie {laag:.1f}–{hoog:.1f}×".replace(".", ","), kort]
    return [kort, kort]


def _adviesvak(ctx: _Context, zone: str | None, rechts: str) -> tuple[Data, str, str | None]:
    run = ctx.uitvoer
    aanbeveling = ctx.invoer.aanbeveling
    afwijkend = aanbeveling is not None and (zone is None or zone != ctx.advies)
    blokkade = ctx.invoer.run.geen_oordeel
    if blokkade:
        advies: Data = {
            "label": "ADVIES",
            "text": "geen oordeel",
            "status": blokkade.removeprefix("Geen oordeel. "),
        }
    elif aanbeveling is not None:
        advies = {"label": "ADVIES · O", "text": _ADVIEZEN.get(ctx.advies, ctx.advies)}
        rechts += " · advies " + datum_kort(aanbeveling.tijdstip.date())
    elif zone is not None:
        advies = {"label": "ADVIES · M", "text": _ADVIEZEN.get(zone, zone)}
    else:
        advies = {"label": "ADVIES", "text": "geen advies", "status": ctx.modelzone.kort()}
    advies["boundary"] = (
        _op_de_grens(_object(run["grensafstanden"], "grensafstanden"))
        if not blokkade and "grensafstanden" in run
        else None
    )
    duiding = None
    if blokkade:
        duiding = blokkade
    elif afwijkend and aanbeveling is not None:
        duiding = (
            f"Modelzone {zone if zone is not None else ctx.modelzone.reden()} (M) · "
            f"these (O): {aanbeveling.these}"
        )
    return advies, rechts, duiding


def _pagina1(ctx: _Context, ladder: Data, curve: Data, ankers: Document) -> Data:
    run = ctx.uitvoer
    methode = _object(run.get("methode"), "methode")
    if methode.get("kasstroombasis") != "fcfe":
        raise ValueError("kasstroombasis ontbreekt of is onbekend")
    zone = _zonelabel(run.get("modelzone"))
    q_tekst = procent(ctx.q, 1).replace(",0%", "%")
    h_tekst = "uit" if ctx.houdgrens is None else procent(ctx.houdgrens, 1).replace(",0%", "%")
    p0_refs = _p0_bronnen(ctx)
    koersbereik = _koersbereik(ctx)  # na P0: de levering houdt het nummer van P0
    label = "P0 (M)" if _p0_omrekening(ctx) else "slotkoers"
    rechts = " ".join([f"{label} {datum_kort(ctx.koersdatum)}", *(f"[{n}]" for n in p0_refs)])
    advies, rechts, duiding = _adviesvak(ctx, zone, rechts)
    irr = ctx.irr.waarde if ctx.irr.bruikbaar else None
    ke = getal(run.get("eigenvermogenskosten"))
    waardering = _object(run.get("waardering"), "waardering")
    v0 = maat(waardering.get("gewogen_v0"), "waardering.gewogen_v0")
    omslag_ke = maat(run.get("omslag_k_e"), "omslag_k_e")
    ke_tekst = procent(ke) if ke is not None else ontbreekt("eigenvermogenskosten")
    waardetitel = "waarde" if ke is None else f"waarde bij kₑ {ke_tekst}"
    if v0.bruikbaar and v0.waarde is not None:
        prijs: Data = {
            "title": ("Boven" if ctx.p0 > v0.waarde else "Onder") + " " + waardetitel,
            "v0": v0.waarde,
            "v0_label": "V0 " + ctx.geld(v0.waarde),
        }
    else:
        prijs = {"title": waardetitel.capitalize(), "v0": None, "status": v0.kort()}
    prijs["p0_label"] = "P0 " + ctx.geld(ctx.p0)
    # De lange en de korte vorm; de renderer kiest wat in het vak past.
    prijs["switch"] = [
        "omslag-kₑ " + vorm
        for vorm in (
            [procent(omslag_ke.waarde)] * 2
            if omslag_ke.bruikbaar and omslag_ke.waarde is not None
            else [omslag_ke.kort(), omslag_ke.status]
        )
    ]
    prijs["end_multiple"] = _eindmultiple_basis(ctx)
    historie = _object(run.get("historie"), "historie")
    boekjaren = [_object(j, "boekjaren[]") for j in _lijst(historie.get("boekjaren", []), "jaren")]
    scenarios = []
    for scenario in ctx.scenarios():
        horizon = _object(scenario.get("horizonrendement"), "horizonrendement")
        rendement = maat(horizon.get("irr"), "scenario.irr")
        rol = str(scenario.get("rol"))
        gewicht = getal(scenario.get("gewicht"))
        scenarios.append(
            {
                "kind": _SKILLROL.get(rol, "basis"),
                "label": _ROLLEN.get(rol, rol)
                + ("" if gewicht is None else " · " + procent(gewicht, 0)),
                "irr": rendement.waarde if rendement.bruikbaar else None,
                "irr_label": procent(rendement.waarde)
                if rendement.bruikbaar and rendement.waarde is not None
                else rendement.status,
            }
        )
    koop = ctx.koopgrens.waarde if ctx.koopgrens.bruikbaar else None
    houd = ctx.houdprijs.waarde if ctx.houdprijs.bruikbaar else None
    gelijk = ctx.houdgrens is not None and ctx.houdgrens == ctx.q
    return {
        "cashflow_definition": FCFE_DEFINITIE,
        "current_position": None,
        "price": ctx.p0,
        "price_label": ctx.geld(ctx.p0),
        "price_refs": p0_refs,
        "currency_symbol": {"EUR": "€", "USD": "$", "GBP": "£"}.get(ctx.valuta, ctx.valuta + " "),
        "meta_left": f"horizon {ctx.h} jaar · eis {q_tekst} · houdgrens {h_tekst}",
        "meta_right": rechts,
        "advice": advies,
        "interpretation": duiding,
        "return": {
            "value": irr,
            "label": procent(irr) if irr is not None else None,
            "status": _of_ontbreekt(ctx.irr, "gewogen IRR", "{}", kort=True),
            "q": ctx.q,
            "q_label": "eis " + q_tekst,
            "hold": ctx.houdgrens,
            "hold_label": None if ctx.houdgrens is None else "houd " + h_tekst,
        },
        "quality": _kop(ctx, "kwaliteitsoordeel"),
        "quality_detail": _toelichting(ctx, "kwaliteitsoordeel"),
        "quality_reason": _oordeelreden(ctx) if "kwaliteitsoordeel" not in ctx.oordelen else None,
        "price_tile": prijs,
        "zones": {
            "buy": koop,
            "sell": houd,
            "equal": gelijk,
            "buy_label": None if koop is None else ctx.geld(koop),
            "sell_label": None if houd is None else ctx.geld(houd),
            "note": "K(q) " + _of_ontbreekt(ctx.koopgrens, "koopgrens", "{}", kort=True)
            if koop is None
            else "K(houdgrens) " + _of_ontbreekt(ctx.houdprijs, "houdprijs", "{}", kort=True),
        },
        "price_range": koersbereik,
        "price_range_reason": ctx.invoer.koersbereik_reden,
        "valuation": _historiemaatstaf(ctx, ladder),
        "payout": _uitkering(ctx),
        "margins": _marges(ctx, boekjaren),
        "revenue": _omzet(ctx, boekjaren),
        "key_figures": _kerncijfers(ctx, boekjaren),
        "scenarios": scenarios,
        "weighted": {
            "irr": irr,
            "label": "gewogen " + (procent(irr) if irr is not None else ctx.irr.status),
        },
        "required_return": ctx.q,
        "stress": _stresspad(ctx),
        "switch": {
            "buy": None if koop is None else ctx.geld(koop),
            "sell": ctx.geld(koop)
            if gelijk and koop is not None
            else None
            if houd is None
            else ctx.geld(houd),
            "status": None
            if koop is not None and (gelijk or houd is not None)
            else (
                "K(q) " + _of_ontbreekt(ctx.koopgrens, "koopgrens", "{}", kort=True)
                if koop is None
                else "K(houdgrens) " + _of_ontbreekt(ctx.houdprijs, "houdprijs", "{}", kort=True)
            ),
        },
        "omslag": _omslag(ctx, ladder, curve, ankers),
        "judgments": [
            {
                "label": f"{naam.upper()} · O",
                "kind": soort,
                "text": _kop(ctx, veld),
                "detail": _toelichting(ctx, veld),
                "reason": _oordeelreden(ctx) if veld not in ctx.oordelen else None,
            }
            for veld, naam, soort in (
                ("kans", "Kans", "buy"),
                ("risico", "Risico", "sell"),
            )
        ]
        + [{"label": "VOLGMOMENT · M", "kind": "hold", "text": _volgmoment(ctx, kort=True)}],
        "legend": "F feit · M model · O oordeel · verdieping en bronnen p. 2–5",
    }


# ------------------------------------------------------------------------ pagina 2


def _fan(ctx: _Context, titel: str, begrip: str, eindveld: str) -> Data:
    """Snapshothistorie (F) en de eindwaarde van elk scenariopad op H (M), in één schaal."""
    if eindveld == "cash_fcf" and ctx.invoer.run.calculation_version >= 7:
        return _kasfan(ctx)
    historie = _jaarwaarden(ctx, begrip, 3)  # de grafiek tekent de laatste drie jaren
    einden: list[tuple[str, float]] = []
    for scenario in ctx.scenarios():
        jaren = _lijst(scenario.get("jaren"), "jaren")
        if len(jaren) < ctx.h:
            continue
        jaar = _object(jaren[ctx.h - 1], "jaren[]")
        waarde = (
            getal(_object(jaar.get("eind"), "eind").get(eindveld))
            if eindveld in ("omzet",)
            else getal(jaar.get(eindveld))
        )
        if waarde is not None:
            einden.append((_SKILLROL.get(str(scenario.get("rol")), "basis"), waarde))
    if not einden:
        return {
            "title": titel,
            "reason": ontbreekt("kerncijfers", "de analyse bevat hiervoor geen modelreeks"),
        }
    deler, naam = _schaal([float(w.value) for w, _ in historie] + [w for _, w in einden])
    eind = ctx.koersdatum.year + ctx.h
    return {
        "title": f"{titel} ({naam} {ctx.valuta})".replace("( ", "("),
        "history_reason": ontbreekt(
            "historie", "het gekoppelde snapshot bevat hiervoor geen bruikbare cijfers"
        ),
        "history": [
            {
                "label": w.period.label if w.period else "",
                "value": float(w.value) / deler,
                "source_refs": sorted(set(nummers)),
            }
            for w, nummers in historie
        ],
        "ends": [{"kind": soort, "value": w / deler} for soort, w in einden],
        "end_label": str(eind),
        "note": ("Grijs: snapshot (F); " if historie else "")
        + "kleur: scenariopad aan het einde van de prognose uit de run (M).",
    }


def _kasdefinitie(toets: Document) -> str:
    definitie = str(toets.get("definitie") or _KASFORMULE)
    return _KASDEFINITIE if definitie == _KASFORMULE else definitie


def _kasfan(ctx: _Context) -> Data:
    toets = _object(ctx.uitvoer.get("kasbrugtoets", {}), "kasbrugtoets")
    definitie = _kasdefinitie(toets)
    historie = _object(ctx.uitvoer.get("historie", {}), "historie")
    punten: list[Data] = []
    for item in _lijst(historie.get("boekjaren", []), "boekjaren")[-3:]:
        jaar = _object(item, "boekjaar")
        maatstaven = _object(jaar.get("maatstaven", {}), "maatstaven")
        m = _object(maatstaven.get("cash_fcf", {}), "cash_fcf")
        if m.get("status") == "bruikbaar" and (waarde := getal(m.get("waarde"))) is not None:
            refs = [
                n
                for begrip in (
                    "operationele_kasstroom",
                    "capex_totaal",
                    "betaalde_rente_buiten_cfo",
                    "leasebetalingen",
                )
                for w, nummers in _jaarwaarden(ctx, begrip, 3)
                if w.period is not None and w.period.label == jaar["jaar"]
                for n in nummers
            ]
            punten.append(
                {"label": str(jaar["jaar"]), "value": waarde, "source_refs": sorted(set(refs))}
            )
    einden: list[Data] = [
        {"kind": _SKILLROL.get(str(p["rol"]), "basis"), "value": getal(p["waarde"])}
        for item in _lijst(toets.get("scenario_op_h", []), "scenario_op_h")
        if isinstance((p := item), dict) and getal(p["waarde"]) is not None
    ]
    deler, schaal = _schaal([p["value"] for p in punten + einden])
    for punt in punten + einden:
        punt["value"] /= deler
    reden = "; ".join(str(r) for r in _lijst(toets.get("redenen", []), "redenen"))
    return {
        "title": f"Vrije kasstroom ({schaal} {ctx.valuta})".replace("( ", "("),
        "cashbasis": True,
        "reason": (
            "Scenariopunten ontbreken: de kasstroom aan het einde van de prognose "
            "ontbreekt in de opgeslagen run."
        )
        if punten
        else ontbreekt(
            "kasreeks",
            "historische kasbasis en opgeslagen scenariokasstromen ontbreken",
        ),
        "history": punten,
        "ends": einden,
        "history_reason": "Historische kasbasis onbewezen of begrippen ontbreken.",
        "end_label": str(ctx.koersdatum.year + ctx.h),
        "note": definitie
        + (
            " F/M · "
            + (
                reden
                if not einden
                else "Modelkasstroom per scenario aan het einde van de prognose."
            )
            if punten or einden
            else ""
        ),
    }


def _multiple(document: Document, sleutel: str) -> float | None:
    if (waarde := document.get(sleutel)) is None:
        return None
    m = maat(waarde, sleutel)
    return m.waarde if m.bruikbaar else None


def _ev_periode(historie: Document) -> str:
    bij_p0 = historie.get("bij_p0")
    ev = bij_p0.get("ev_ebitda") if isinstance(bij_p0, dict) else None
    return _periodetekst(ev.get("periode")) if isinstance(ev, dict) else ""


def _ev_bij_p0(historie: Document) -> Maat:
    bij_p0 = historie.get("bij_p0")
    ev = bij_p0.get("ev_ebitda") if isinstance(bij_p0, dict) else None
    return (
        maat(ev, "historie.bij_p0.ev_ebitda")
        if ev is not None
        else Maat(None, ontbreekt("EV/EBITDA bij P0"), ())
    )


def _verkoopwaardering(
    ctx: _Context, basis: Document, curve: Document, grondslag: Document
) -> Data:
    soort = verkoopsoort(basis)
    naam = {"P/FCFE": "koers/FCFE", "EV/EBITDA": "EV/EBITDA"}.get(soort or "")
    if naam is None:
        return {"reason": ontbreekt("maatstaf")}

    run = ctx.uitvoer
    historie = _object(run.get("historie"), "historie")
    band: Document = {}
    if soort == "P/FCFE":
        toets = run.get("p_fcfe_toets")
        nu = getal(toets.get("multiple")) if isinstance(toets, dict) else None
    else:
        ev_p0 = _ev_bij_p0(historie)
        nu = ev_p0.waarde if ev_p0.bruikbaar else None
        ev_band = historie.get("ev_band")
        band = ev_band if isinstance(ev_band, dict) else {}
    invoerband = grondslag.get("historische_band")
    if band.get("laag") is None or band.get("hoog") is None:
        curveband = curve.get("historische_band")
        if isinstance(curveband, dict) and curveband.get("status") == "bruikbaar":
            bandsoort = curveband.get("maatstaf")
            if bandsoort is None and isinstance(invoerband, dict):
                bandsoort = invoerband.get("maatstaf")
            if bandsoort in (soort, naam):
                band = curveband
    if (
        (band.get("laag") is None or band.get("hoog") is None)
        and isinstance(invoerband, dict)
        and invoerband.get("maatstaf") in (soort, naam)
    ):
        # De optionele invoerband kan een niet-numerieke grens uit een oudere run bevatten.
        laag = hoog = None
        with suppress(ValueError):
            laag, hoog = getal(invoerband.get("laag")), getal(invoerband.get("hoog"))
    else:
        laag, hoog = getal(band.get("laag")), getal(band.get("hoog"))
    historisch = [laag, hoog] if laag is not None and hoog is not None and laag <= hoog else []

    scenarios = ctx.scenarios()
    stress = _object(run.get("stress", {}), "stress").get("rol")
    # Het stresspad en vaste verkoopprijzen bepalen de eenheid van de gewogen norm niet.
    normsoorten = {verkoopsoort(s) for s in scenarios if s.get("rol") != stress} & {
        "P/FCFE",
        "EV/EBITDA",
    }
    norm = _multiple(run, "gewogen_omslagmultiple") if normsoorten == {soort} else None
    lacunes = [
        ontbreekt(label)
        for label, waarde in (("nu", nu), ("historie", historisch or None), ("norm", norm))
        if waarde is None
    ]
    paths: list[Data] = []
    for scenario in scenarios:
        rol = str(scenario.get("rol"))
        waarde = _multiple(scenario, "omslagmultiple") if verkoopsoort(scenario) == soort else None
        paths.append(
            {
                "kind": _SKILLROL.get(rol, "basis"),
                "label": _ROLLEN.get(rol, rol),
                "value": waarde,
            }
        )
    padlacunes = [ontbreekt(p["label"]) for p in paths if p["value"] is None]
    normmaat = run.get("gewogen_omslagmultiple")
    if norm is None and normmaat is not None:
        m = maat(normmaat, "gewogen_omslagmultiple")
        if m.redenen:
            padlacunes.append("Omslagmultiple " + m.kort())
    return {
        "metric_label": naam,
        "current": nu,
        "current_period": _ev_periode(historie) if soort == "EV/EBITDA" else "",
        "norm": norm,
        "scenarios": [p for p in paths if p["value"] is not None],
        "paths": paths,
        "history": historisch,
        "limitations": lacunes,
        "note": " ".join(
            [
                _verkoopkeuzes(ctx),
                f"{naam} · nu bij P0 · omslagmultiples voor q (M).",
                *lacunes,
                *padlacunes,
            ]
        ),
    }


def _volgdrempel(ctx: _Context, veld: str) -> str:
    bedrag = ctx.volgprijzen[veld]
    return ctx.geld(bedrag, len(format(bedrag, "f").partition(".")[2]))


def _volggrenzen(ctx: _Context, zone: str | None) -> list[tuple[str, str, Maat, str, str]]:
    koop = ("koopgrens", "K(q)", ctx.koopgrens, "op of onder", "KOPEN")
    houd = ("houdprijs", "K(houdgrens)", ctx.houdprijs, "boven", "VERKOPEN")
    if zone is None:
        return [koop, houd]
    koopprijs, houdprijs = ctx.volgprijzen["koopgrens"], ctx.volgprijzen["houdprijs"]
    gelijk = koopprijs == houdprijs
    if zone == "HOUDEN":
        return [koop, houd] if koopprijs > 0 else [houd]
    if zone == "VERKOPEN":
        if houdprijs == 0:
            return []
        return [
            (
                "houdprijs",
                "K(houdgrens)",
                ctx.houdprijs,
                "op of onder",
                "KOPEN" if gelijk else "HOUDEN",
            )
        ]
    return [("koopgrens", "K(q)", ctx.koopgrens, "boven", "VERKOPEN" if gelijk else "HOUDEN")]


def _volgmoment(ctx: _Context, *, kort: bool = False) -> str:
    kalender = ctx.invoer.kalender
    kop = "geen boekjaren uit ESEF of EODHD"
    if kalender:
        # Point-in-time: een bericht over een periode tot en met de opening kent de analyse al.
        opening = ctx.invoer.run.opgeloste_invoer.get("openingsdatum")
        open_dag = opening.get("datum") if isinstance(opening, dict) else None
        geopend = date.fromisoformat(open_dag) if isinstance(open_dag, str) else date.min
        kandidaten = []
        for periode in periods_until(kalender, ctx.koersdatum + timedelta(days=366)):
            publicatiegrens = periode.end + timedelta(
                days=60 if periode.kind == "kwartaal" else 120
            )
            if (
                periode.end > geopend
                and publicatiegrens > ctx.koersdatum
                and due_in_window(periode, publicatiegrens)
            ):
                kandidaten.append((publicatiegrens, periode.kind != "kwartaal", periode.label))
        if kandidaten:
            dag, _, label = min(kandidaten)
            kop = f"{label}-bericht · uiterlijk {datum_kort(dag)}"
    zone = _zonelabel(ctx.uitvoer.get("modelzone"))
    grenzen = _volggrenzen(ctx, zone)
    if zone is not None:
        if not grenzen:
            return kop + "\nGeen bereikbare koersdrempel op deze precisie."
        tekst = "; ".join(
            f"slotkoers {richting} {_volgdrempel(ctx, veld)} ({naam}) → {gevolg} (M)"
            if grens.bruikbaar
            else f"{naam} {grens.kort() if kort else grens.reden()}"
            for veld, naam, grens, richting, gevolg in grenzen
        )
        return kop + "\n" + tekst
    afstanden = ctx.uitvoer.get("grensafstanden")
    if not isinstance(afstanden, dict):
        return kop + "\nDrempel: niet in deze versie"
    bruikbaar = []
    for veld, naam, grens, richting, _ in grenzen:
        afstand = maat(afstanden.get(veld), veld)
        if afstand.bruikbaar and grens.bruikbaar:
            waarde = _decimaal(_object(afstanden[veld], veld).get("waarde"))
            if waarde is not None:
                bruikbaar.append((waarde.copy_abs(), naam, grens, richting))
    if not bruikbaar:
        tekst = "; ".join(
            naam
            + " "
            + (
                maat(afstanden.get(veld), veld).kort()
                if kort
                else maat(afstanden.get(veld), veld).reden()
            )
            for veld, naam, _, _, _ in grenzen
        )
    else:
        kleinste = min(r[0] for r in bruikbaar)
        tekst = "; ".join(
            f"slotkoers {richting} {ctx.geld(grens.waarde)} ({naam}) → "
            + "modelzone "
            + ctx.modelzone.reden()
            for afstand, naam, grens, richting in bruikbaar
            if afstand == kleinste and grens.waarde is not None
        )
    return kop + "\n" + tekst


def volgmoment(invoer: Rapportinvoer) -> str:
    """Het volgmoment van het rapport (periode, uiterlijke datum en drempel), ook buiten de
    PDF; leest alleen de run en de boekjaarkalender."""
    return _volgmoment(_context(invoer))


def _controlepunten(ctx: _Context) -> Data:
    """De volgtabel van p. 2 uit de opgeslagen run: de voorwaardelijke modeldrempels K(q) en
    K(houdgrens) bij elke slotkoers en elke zoneomslag van een gevoeligheid (p. 1) bij een
    nieuwe analyse. Een onbruikbare grens of een modelzone zonder label geeft een statusregel;
    zonder controlepunt blijft de lacune staan, ook naast statusregels."""
    zone = _zonelabel(ctx.uitvoer.get("modelzone"))
    rijen: list[Data] = []
    punten = 0
    for veld, naam, grens, drempel, gevolg in _volggrenzen(ctx, zone):
        rij: Data = {"when": "elke slotkoers", "measure": f"slotkoers tegen {naam} (M)"}
        if not grens.bruikbaar or grens.waarde is None:
            rij |= {"threshold": f"{naam} {grens.reden()}", "effect": "geen modeldrempel"}
        elif zone is None:
            rij |= {
                "threshold": f"{drempel} {ctx.geld(grens.waarde)}",
                "effect": "modelzone " + ctx.modelzone.kort(),
            }
        else:
            rij |= {
                "threshold": f"{drempel} {_volgdrempel(ctx, veld)}",
                "chip": gevolg,
                "effect": "(M)",
            }
            punten += 1
        rijen.append(rij)
    for gevoeligheid in _gevoeligheden(ctx):
        if gevoeligheid["flip"]:
            rijen.append(
                {
                    "when": "bij een nieuwe analyse",
                    "measure": gevoeligheid["name"],
                    "threshold": gevoeligheid["assumption"],
                    "chip": gevoeligheid["zone"],
                    "effect": "(M)",
                }
            )
            punten += 1
    return {
        "watch": rijen,
        "watch_note": "Voorwaardelijke modeldrempels bij gelijkblijvende aannames (M)",
        "watch_reason": None if punten else ontbreekt("controlepunten"),
    }


def _pagina2(ctx: _Context, ladder: Data) -> Data:
    run = ctx.uitvoer
    toets = _object(run.get("omgekeerde_toets"), "omgekeerde_toets")
    groei = maat(toets.get("omzetgroei"), "omgekeerde_toets.omzetgroei")
    afstand = (
        maat(_object(run["grensafstanden"], "grensafstanden").get("koopgrens"), "afstand")
        if "grensafstanden" in run
        else Maat(None, NIET_IN_VERSIE, ())
    )
    scenarios = [
        {
            "kind": _SKILLROL.get(str(s.get("rol")), "basis"),
            "weight": getal(s.get("gewicht")) or 0.0,
        }
        for s in ctx.scenarios()
    ]
    advies = ctx.advies
    zone = _zonelabel(run.get("modelzone")) or _zone_tekst(ctx.modelzone)
    groei_tekst = procent(groei.waarde) if groei.bruikbaar and groei.waarde is not None else None
    return {
        "header": f"{ctx.invoer.security.name} · prijs en kwaliteit · advies {advies} (p.1)",
        "dateline": f"{datum_kort(ctx.koersdatum)} · {ctx.geld(ctx.p0)} "
        + " ".join(f"[{n}]" for n in _p0_bronnen(ctx)),
        "title": "Wat zit er in de koers, en wat leveren de scenario's?",
        "subtitle": f"Modelzone {zone} (M) bij q {procent(ctx.q)}; scenariopaden en "
        "waarderingsmaten uit de run, historie uit het snapshot.",
        "tiles": [
            {
                "label": "KOERS P0 · M"
                if _p0_omrekening(ctx)
                else "KOERS P0 · F"
                if p0_waarde(ctx.invoer.run, ctx.invoer.snapshot)
                else "KOERS P0 · aanname",
                "value": ctx.geld(ctx.p0),
                "lines": [
                    f"koersdatum {datum_kort(ctx.koersdatum)} "
                    + " ".join(f"[{n}]" for n in _p0_bronnen(ctx))
                ],
            },
            {
                "label": "KOOPGRENS K(q) · M",
                "value": ctx.geld(ctx.koopgrens.waarde)
                if ctx.koopgrens.bruikbaar and ctx.koopgrens.waarde is not None
                else None,
                "lines": [
                    procent(afstand.waarde) + " t.o.v. P0"
                    if afstand.bruikbaar and afstand.waarde is not None
                    else _of_ontbreekt(ctx.koopgrens, "koopgrens", "{}")
                ],
            },
            {
                "label": "IMPLICIETE OMZETGROEI · M",
                "value": groei_tekst,
                "lines": [] if groei_tekst else [groei.kort()],
            },
        ],
        "growth": {"market": groei.waarde if groei_tekst else None, "norm": None},
        "quality_heading": "1 · Kwaliteit: omzet en vrije kasstroom per scenario",
        "scenarios": scenarios,
        "charts": [
            _fan(ctx, "Netto-omzet", "netto_omzet", "omzet"),
            _fan(
                ctx,
                "Vrije kasstroom",
                "vrije_kasstroom_onderneming"
                if ctx.invoer.run.calculation_version >= 7
                else "vrije_kasstroom_ahold",
                "cash_fcf",
            ),
        ],
        "valuation": ladder,
        **_controlepunten(ctx),
        "footnote": f"F = snapshot van de run, M = run (rekenversie "
        f"{ctx.invoer.run.calculation_version}), O = aanbeveling. Bronnen: p. {{source_page}}.",
    }


# ------------------------------------------------------------------------ pagina 3


def _rapportcurve(ctx: _Context, curve: Document, ladder: Data, passend: bool) -> Data:
    ankers = _object(curve.get("ankers", {}), "ankers") if passend else {}

    def anker(naam: str) -> float | None:
        if naam not in ankers:
            return None
        return maat(ankers[naam], f"curve.ankers.{naam}").waarde

    punten = []
    status = curve.get("status")
    if passend and status in ("bruikbaar", "conditioneel"):
        for punt in _lijst(curve.get("punten", []), "curve.punten"):
            gegevens = _object(punt, "punt")
            irr = maat(gegevens.get("irr"), "punt.irr")
            if irr.waarde is not None and (multiple := getal(gegevens.get("multiple"))) is not None:
                punten.append({"multiple": multiple, "annual_return": irr.waarde})
    redenen = [str(r) for r in _lijst(curve.get("redenen", []), "curve.redenen")]
    nu = ladder.get("current")
    band = ladder.get("history")
    kopen, houden = anker("q"), anker("houdgrens")
    model, fundamenteel = anker("model"), anker("fundamenteel")
    bereik = [p["multiple"] for p in punten]
    bereik.extend(
        w for w in (nu, model, fundamenteel, kopen, houden, *(band or [])) if w is not None
    )
    domein = curve.get("domein") if punten else None
    if isinstance(domein, list) and len(domein) == 2:
        bereik.extend(waarde for w in domein if (waarde := getal(w)) is not None)
    laag, hoog = (min(bereik), max(bereik)) if bereik else (0.0, 1.0)
    if laag == hoog:
        laag, hoog = laag - 1, hoog + 1
    naam = ladder.get("metric_label")
    lacunes = list(ladder.get("limitations", []))
    if naam is None:
        lacunes = [ontbreekt("maatstaf")]
    elif not punten:
        lacunes.append(ontbreekt("curve"))
    else:
        if kopen is None:
            lacunes.append(ontbreekt("curve-omslagpunt voor q"))
        if houden is None and ctx.houdgrens is not None:
            lacunes.append(ontbreekt("houdgrens"))
    if naam is not None and (status != "bruikbaar" or not punten):
        lacunes.extend(redenen)
    return {
        "points": punten,
        "domain": [laag, hoog],
        "history": {"low": band[0], "high": band[1], "label": "band"} if band else None,
        "multiple": {
            "now": nu,
            "model": model,
            "hold": houden,
            "required": kopen,
            "constant_return": None,
        },
        "fundamental": fundamenteel,
        "ke": getal(ctx.uitvoer.get("eigenvermogenskosten")),
        "now_label": " · ".join(filter(None, ("bij P0", ladder.get("current_period")))),
        "now_period": ladder.get("current_period", ""),
        "metric_label": naam,
        "paths": ladder.get("paths", []),
        "choice_note": _verkoopkeuzes(ctx),
        "limitations": lacunes,
    }


def _basispad(ctx: _Context) -> Document | None:
    return next((s for s in ctx.scenarios() if s.get("rol") == "basis"), None)


def _multipletekst(waarde: float) -> str:
    return f"{waarde:.1f}×".replace(".", ",")


def _tegelwaarde(m: Maat, opmaak: Any) -> tuple[str, list[str]]:
    """Waarde van een tegel met toelichting: de opgemaakte waarde, of de opgeslagen status met
    de eerste reden (en het aantal overige) als toelichting."""
    if m.bruikbaar and m.waarde is not None:
        return opmaak(m.waarde), []
    if m.status.startswith("Nog geen "):  # een lacune past niet in het waardevak
        return "—", [m.status]
    return m.status, [m.kort().removeprefix(m.status + ": ")] if m.redenen else []


def _tegels(ctx: _Context, waardering: Document) -> list[Data]:
    """De vier skilltegels van p. 3 uit opgeslagen runvelden (M), met de historische band uit
    de run; een onbruikbare maat toont haar opgeslagen status met reden."""
    run = ctx.uitvoer
    ke = getal(run.get("eigenvermogenskosten"))
    ke_tekst = "k_e " + (procent(ke) if ke is not None else ontbreekt("eigenvermogenskosten"))

    gewogen, gewogen_reden = _tegelwaarde(
        maat(waardering.get("gewogen_v0"), "waardering.gewogen_v0"), ctx.geld
    )
    basis = _basispad(ctx)
    if basis is None:
        basistekst = "Basis " + ontbreekt("Basispad")
    else:
        v0 = maat(_object(basis.get("waardering"), "waardering").get("v0"), "Basis waardering.v0")
        potentieel = maat(basis.get("opwaarts_potentieel"), "Basis opwaarts_potentieel")
        delen = [
            ctx.geld(v0.waarde) if v0.bruikbaar and v0.waarde is not None else v0.kort(),
            ("+" if (potentieel.waarde or 0) > 0 else "") + procent(potentieel.waarde)
            if potentieel.bruikbaar and potentieel.waarde is not None
            else potentieel.kort(),
        ]
        basistekst = "Basis " + ", ".join(dict.fromkeys(delen))

    toets = _object(run.get("omgekeerde_toets"), "omgekeerde_toets")
    groei, groei_reden = _tegelwaarde(
        maat(toets.get("omzetgroei"), "omgekeerde_toets.omzetgroei"),
        lambda w: procent(w) + " p.j.",
    )
    interval = _object(toets.get("interval"), "omgekeerde_toets.interval")
    grenzen = [getal(interval.get(g)) for g in ("ondergrens", "bovengrens")]
    zoekinterval = (
        f"zoekinterval {procent(grenzen[0])} tot {procent(grenzen[1])}"
        if grenzen[0] is not None and grenzen[1] is not None
        else ontbreekt("zoekinterval")
    )
    omslag, omslag_reden = _tegelwaarde(maat(run.get("omslag_k_e"), "omslag_k_e"), procent)

    historie = _object(run.get("historie"), "historie")
    ev, ev_reden = _tegelwaarde(_ev_bij_p0(historie), _multipletekst)
    opgeslagen_band = historie.get("ev_band")
    band: Document = opgeslagen_band if isinstance(opgeslagen_band, dict) else {}
    laag, hoog = getal(band.get("laag")), getal(band.get("hoog"))
    if laag is not None and hoog is not None:
        jaren = [str(j) for j in _lijst(band.get("jaren", []), "historie.ev_band.jaren")]
        periode = f" ({jaren[0]}–{jaren[-1]})" if jaren else ""
        bandtekst = f"band {_multipletekst(laag)}–{_multipletekst(hoog)}{periode}"
    else:
        reden = band.get("reden")
        bandtekst = ontbreekt(
            "historische band", str(reden) if isinstance(reden, str) and reden else None
        )

    def tegel(label: str, herkomst: str, waarde: str, *delen: str) -> Data:
        return {"label": label, "provenance": herkomst, "value": waarde, "sub": " · ".join(delen)}

    v0_label = "gewogen V0"
    if _object(waardering["gewogen_v0"], "gewogen_v0").get("met_aanname"):
        v0_label += " met aannames"
    ev_label = "EV/EBITDA bij P0"
    bij_p0 = historie.get("bij_p0")
    multiple = bij_p0.get("ev_ebitda") if isinstance(bij_p0, dict) else None
    if (
        isinstance(multiple, dict)
        and multiple.get("waarde") is not None
        and "met_aanname" in multiple
    ):
        ev_label += " met aanname" if multiple["met_aanname"] else " op feiten"
    return [
        tegel("Waarde bij k_e", "M", gewogen, v0_label, *gewogen_reden, ke_tekst, basistekst),
        tegel("Ingeprijsde groei", "M", groei, *groei_reden, zoekinterval),
        tegel("Omslag-k_e", "M", omslag, *omslag_reden, "tegenover " + ke_tekst),
        tegel(
            "Tegenover historie",
            "F/M",
            ev,
            ": ".join([ev_label, *ev_reden]),
            *filter(None, (_ev_periode(historie), bandtekst)),
        ),
    ]


def _pagina3(ctx: _Context, waardering: Document, curve: Data) -> Data:
    run = ctx.uitvoer
    kopen, houden = curve["multiple"]["required"], curve["multiple"]["hold"]
    zinnen = []
    if kopen is not None:
        zinnen.append(f"modelzone KOPEN vanaf {kopen:.1f}×".replace(".", ","))
    if houden is not None:
        zinnen.append(f"modelzone HOUDEN vanaf {houden:.1f}×".replace(".", ","))
    subtitle = (
        ("Omslagpunten: " + "; ".join(zinnen) + "; daaronder VERKOPEN.")
        if zinnen
        else "Geen omslagpunt van de modelzone binnen het bereik."
    )
    tegels = _tegels(ctx, waardering)
    lager = [ctx.oordelen["risico"]] if "risico" in ctx.oordelen else []
    hoger = [ctx.oordelen["kans"]] if "kans" in ctx.oordelen else []
    zone = _zonelabel(run.get("modelzone"))
    return {
        "valuation_view": {
            "horizon_years": ctx.h,
            "headline_provenance": "M",
            "headline": "Bij welke verkoopwaardering verandert de modelzone?",
            "subtitle": subtitle,
            "judgment_style": {"background": "#e8eef6", "color": "#1d2a3a"},
            "qualification": "modelzone (M)",
            "tiles": tegels,
            "curve": curve,
            "evidence": {"lower": lager, "higher": hoger},
            "notes": [curve["choice_note"]] if curve.get("choice_note") else [],
            "footnote": "Curve, omslagpunten en tegels uit de run (rekenversie "
            f"{ctx.invoer.run.calculation_version}); argumenten zijn oordeel (O) uit de "
            "aanbeveling. Bronnen: p. 5. V0: berekende waarde nu. EV: ondernemingswaarde. "
            "EBIT: bedrijfsresultaat; EBITDA: bedrijfsresultaat vóór afschrijvingen. "
            "Underlying: aangepast resultaat.",
        },
        "weighted_return": ctx.irr.waarde if ctx.irr.bruikbaar else None,
        "required_return": ctx.q,
        "hold_floor": ctx.houdgrens,
        "action": "MODELZONE " + (zone or ctx.modelzone.status.upper()),
        "price": ctx.p0,
    }


# ------------------------------------------------------------------------ pagina 4


def _feiten(
    ctx: _Context,
    titel: str,
    begrippen: tuple[tuple[str, str, str], ...],
    boekjaar: tuple[str, dict[str, SnapshotValue]],
    schaal: tuple[float, str],
) -> Data:
    """Waarden uit hetzelfde boekjaar, met bronnen (F)."""
    periode, waarden = boekjaar
    deler, eenheid = schaal
    items: list[Data] = []
    lacunes = []
    for begrip, naam, soort in begrippen:
        waarde = waarden.get(begrip)
        if waarde is None:
            lacunes.append(ontbreekt(naam))
            continue
        items.append(
            {
                "name": naam,
                # Elk bedrag draagt de markeringen van zijn eigen herkomsten.
                "source_refs": ctx.bronnen.snapshotwaarde(waarde),
                "value": float(waarde.value) / deler,
                "unit": eenheid,
                "format": "number",
                "decimals": 1,
                "group": "bedrag",
                "kind": soort,
            }
        )
    return {
        "title": {"label": "F", "text": titel},
        "period": periode,
        "mode": "bars",
        "items": items,
        "note": " ".join(lacunes),
    }


def _oordeelreden(ctx: _Context) -> str:
    invoer = ctx.invoer
    if invoer.aanbeveling is not None or invoer.aanbeveling_aanwezig:
        return "de aanbeveling bevat hiervoor geen onderbouwing"
    opdracht = invoer.opdracht
    if opdracht is not None and opdracht.status == "bezig":
        gestart = opdracht.gestart.astimezone(LOKALE_ZONE)
        return f"het advies wordt opgesteld (gestart {datum_kort(gestart.date())}, {gestart:%H:%M})"
    if opdracht is not None and opdracht.status == "mislukt":
        return f"het advies is mislukt: {opdracht.reden or 'reden onbekend'}"
    return "de aanbeveling is niet opgesteld"


def _oordeelregel(ctx: _Context, veld: str, naam: str) -> str:
    """Een oordeelveld (O) met zijn volledige tekst en bronmarkeringen, of de lacune."""
    oordeel = ctx.oordelen.get(veld)
    if oordeel is None:
        return ontbreekt(naam.lower(), _oordeelreden(ctx))
    return f"{naam} (O): {oordeel['text']} " + " ".join(f"[{n}]" for n in oordeel["source_refs"])


def _pagina4(ctx: _Context) -> Data:
    omzet = _jaarwaarden(ctx, "netto_omzet", 4)
    # Alleen de getoonde boekjaren krijgen bronnummers (zie _jaarwaarden).
    ebit = {
        (w.period.label if w.period else ""): w
        for w in _boekjaarwaarden(ctx, "bedrijfsresultaat_ifrs")
    }
    basis = _basispad(ctx)
    prognose: list[Data] = []
    if basis is not None:
        for i, jaar in enumerate(_lijst(basis.get("jaren"), "jaren")):
            gegevens = _object(jaar, "jaren[]")
            waarde = getal(_object(gegevens.get("eind"), "eind").get("omzet"))
            if waarde is not None:
                prognose.append(
                    {
                        "period": str(ctx.koersdatum.year + i),
                        "value": waarde,
                        "secondary": getal(gegevens.get("ebit")),
                        "period_index": i,
                    }
                )
    deler, naam = _schaal([float(w.value) for w, _ in omzet] + [p["value"] for p in prognose])
    eenheid = f"{naam} {ctx.valuta}".strip()

    def geschaald(waarde: float | None) -> float | None:
        return None if waarde is None else waarde / deler

    kwaliteit = ctx.oordelen.get("kwaliteitsoordeel")
    snapshot = ctx.invoer.snapshot
    boekjaren = snapshot_boekjaren(snapshot)
    periode = boekjaren[-1] if boekjaren else None
    jaarlabel = periode.label if periode is not None else ontbreekt("boekjaar")
    jaarwaarden = {
        w.concept: w for w in snapshot.values if periode is not None and w.period == periode
    }
    historie_rijen = [(w, w.period.label if w.period else "", n) for w, n in omzet]
    ebit_bronnen = {
        label: ctx.bronnen.snapshotwaarde(ebit[label])
        for _, label, _ in historie_rijen
        if label in ebit
    }
    return {
        "layout": "fundamentals",
        "headline": kwaliteit or {"text": "Het bedrijf"},
        "summary": {
            "label": "F",
            "text": f"Feiten uit snapshot {datum_kort(snapshot.reference_date)}; "
            "projecties uit het Basispad van de run (M). "
            + " ".join(
                _oordeelregel(ctx, veld, naam)
                for veld, naam in (
                    ("omzetblootstelling", "Omzetblootstelling"),
                    ("deeloordelen", "Deeloordelen"),
                )
            ),
            "source_refs": [],
        },
        "growth": {
            "title": {"label": "F/M", "text": "Omzet en EBIT: historie en Basispad"},
            "primary": {"unit": eenheid, "label": "Netto-omzet", "format": "number"},
            "secondary": {"label": "EBIT", "unit": eenheid, "format": "number"},
            "decimals": 1,
            "secondary_decimals": 1,
            "scenario_type": "basis",
            # De bronnen staan per boekjaar en waarde in een eigen tabel, niet in de kopregel.
            "history": [
                {
                    "period": label,
                    "value": float(w.value) / deler,
                    "secondary": geschaald(float(ebit[label].value)) if label in ebit else None,
                    "period_end": w.period.end.isoformat() if w.period else None,
                    "source_refs": [],
                }
                for w, label, _ in historie_rijen
            ],
            "forecast": [
                {**p, "value": p["value"] / deler, "secondary": geschaald(p["secondary"])}
                for p in prognose[:4]
            ],
            "source_rows": [
                {
                    "period": label,
                    "primary_refs": n,
                    "secondary_refs": ebit_bronnen.get(label, []),
                }
                for _, label, n in historie_rijen
            ],
            "note": "Kleur: Basispad van de run (M). Cijfers onder de staven: EBIT.",
            "missing": ontbreekt("kerncijfers"),
        },
        "vulnerability": _feiten(
            ctx,
            "Kasstroom en uitkeringen",
            (
                ("operationele_kasstroom", "Operationele kasstroom", "available"),
                ("capex_totaal", "Investeringen", "commitment"),
                ("betaald_dividend", "Betaald dividend", "commitment"),
                ("inkoop_eigen_aandelen", "Inkoop eigen aandelen", "commitment"),
            ),
            (jaarlabel, jaarwaarden),
            (deler, eenheid),
        ),
        **_kasblokken(ctx, basis),
        "revenue_period": _periodetekst(
            _object(ctx.herkomst.get("opening.omzet", {}), "opening.omzet").get("periode")
        ),
        "cash_note": (
            "Kasbrug: gerealiseerd uit het snapshot (F), Basis J1 uit de run (M); "
            "kasbuffer: Basispad van de run (M); grondslag dividend: "
            if ctx.invoer.run.calculation_version >= 7
            else "Kasbrug en kasbuffer: Basispad van de run (M); grondslag dividend: "
        )
        + _UITKERINGSGRONDSLAG[_uitkeringsbasis(ctx)][1]
        + ".",
    }


_UITKERINGSGRONDSLAG = {
    "capaciteit": ("Uitkeerbaar", "economische uitkeringscapaciteit"),
    "beleid": ("Dividend volgens beleid", "dividendbeleid"),
}
_VOORBEHOUDEN = 8  # p. 5 toont er hooguit zoveel; Analyse toont ze allemaal


def _afkap(tekst: str, lengte: int) -> str:
    tekst = tekst.strip()
    return tekst if len(tekst) <= lengte else tekst[: lengte - 1].rstrip() + "…"


_TEKORT = {"buffertekort": "Buffertekort", "financieringstekort": "Financieringstekort"}


def _uitkeringsbasis(ctx: _Context) -> str:
    basis = _object(ctx.uitvoer.get("methode"), "methode").get("uitkeringsbasis")
    if basis not in _UITKERINGSGRONDSLAG:
        raise ValueError("methode.uitkeringsbasis vereist beleid of capaciteit")
    return str(basis)


def _bedrag(waarde: Json, pad: str) -> float:
    getal_ = getal(waarde)
    if getal_ is None:
        raise ValueError(f"{pad} ontbreekt in de run")
    return getal_


def _kasblokken(ctx: _Context, basis: Document | None) -> Data:
    """Kasbrug en kasbuffer in één eigen schaal uit hun eigen bedragen: een beginkas van
    miljarden naast een kleine omzet blijft zo een kort bedrag met de eenheid erboven."""
    brug, buffer = _kasbrug(ctx, basis), _kasbuffer(basis)
    velden = ((brug, ("value",)), (buffer, ("cash", "buffer", "room", "shortfall")))
    cellen = [(rij, veld) for blok, namen in velden for rij in blok["rows"] for veld in namen]
    bedragen = [rij[veld] for rij, veld in cellen if rij[veld] is not None]
    deler, naam = _schaal(bedragen)
    # Haalt een bedrag op weergaveprecisie (1 decimaal) de volgende grens, dan geldt de
    # volgende eenheid: 999.999,99 wordt 1,0 mln en niet 1000000,0.
    deler, naam = _schaal([round(b / deler, 1) * deler for b in bedragen])
    for rij, veld in cellen:
        if rij[veld] is not None:
            rij[veld] /= deler
    eenheid = f"{naam} {ctx.valuta}".strip()
    for blok in (brug, buffer):
        blok["period"] = f"{eenheid} · {blok['period']}"
    return {
        "cash_bridge": _kasbrugtoets(ctx) if ctx.invoer.run.calculation_version >= 7 else brug,
        "cash_buffer": buffer,
    }


def _kasbrugtoets(ctx: _Context) -> Data:
    toets = _object(ctx.uitvoer.get("kasbrugtoets", {}), "kasbrugtoets")
    rijen = [_object(r, "kasbrugrij") for r in _lijst(toets.get("rijen", []), "rijen")]
    bedragen = [getal(r.get(k)) for r in rijen for k in ("gerealiseerd", "basis_j1", "verschil")]
    deler, schaal = _schaal([w for w in bedragen if w is not None])

    def bedrag(w: Json) -> str:
        waarde = getal(w)
        return "—" if waarde is None else f"{waarde / deler:.1f}".replace(".", ",")

    regels = [
        {
            "name": str(r["naam"]),
            "actual": bedrag(r["gerealiseerd"]),
            "model": bedrag(r["basis_j1"]),
            "difference": bedrag(r["verschil"]),
        }
        for r in rijen
    ]
    echt = _object(toets.get("gerealiseerd", {}), "gerealiseerd")
    resultaat = (
        " · ".join(
            f"{naam} {ctx.geld(waarde)}"
            for naam, getoond in (
                ("Gerealiseerd", echt.get("waarde")),
                ("Basis J1", toets.get("basis_j1")),
                ("Verschil", toets.get("verschil")),
            )
            if (waarde := getal(getoond)) is not None
        )
        if rijen
        else ""
    )
    if rijen:
        regels.append(
            {
                "name": "Vrije kasstroom",
                "actual": bedrag(echt.get("waarde")),
                "model": bedrag(toets.get("basis_j1")),
                "difference": bedrag(toets.get("verschil")),
            }
        )
    redenen = "; ".join(str(r) for r in _lijst(toets.get("redenen", []), "redenen"))
    extra = []
    verklaring = redenen if toets.get("status") == "afwijkend" else ""
    verklaringrefs = ctx.bronnen.analist(verklaring, volledig=True) if verklaring else []
    for sleutel, naam in (
        ("vrije_kasstroom_onderneming", "Onderneming F"),
        ("definitieverschil", "Definitieverschil"),
        ("core_fcfe_referentie", "Core FCFE M"),
    ):
        if toets.get(sleutel) is not None:
            extra.append(naam + " " + bedrag(toets[sleutel]))
    aanvullend = _object(ctx.invoer.run.opgeloste_invoer.get("aanvullend", {}), "aanvullend")
    kasbasis = aanvullend.get("historische_kasbasis")
    jaarbasis = kasbasis.get(str(toets.get("boekjaar"))) if isinstance(kasbasis, dict) else None
    # Een door AIMM gevulde kasbasis (spec 34) noemt de snapshotwaarde van haar classificatie.
    basisrefs = (
        _invoerbronnen(ctx, jaarbasis, None)
        if isinstance(jaarbasis, dict) and "snapshotwaarden" in jaarbasis
        else []
    )
    return {
        "title": {"label": "F/M", "text": "Kasbrugtoets"},
        "definition": _kasdefinitie(toets) + "".join(f" [{n}]" for n in basisrefs),
        "period": f"{schaal} {ctx.valuta} · {toets.get('boekjaar', 'boekjaar')} "
        "/ Basis J1 / verschil",
        "rows": [],
        "comparison": regels,
        "resultaat": resultaat,
        "note": (
            str(toets.get("status", "niet van toepassing"))
            + " · "
            + str(toets.get("duiding", ""))
            + (" · " + redenen if redenen and not verklaring else "")
        )
        if regels
        else ontbreekt("kasbrugtoets", redenen or "de historische kasbasis is niet onderbouwd"),
        "references": " · ".join(extra),
        "explanation": verklaring
        + (" " + " ".join(f"[{n}]" for n in verklaringrefs) if verklaringrefs else ""),
    }


def _kasbrug(ctx: _Context, basis: Document | None) -> Data:
    """De opgeslagen jaarbrug J1 van het Basispad (M), in de volgorde van de kasbrug."""
    blok: Data = {
        "title": {"label": "M", "text": "Kasbrug J1 · Basispad"},
        "period": f"J1 vanaf {datum_kort(ctx.koersdatum)}",
        "rows": [],
    }
    jaren = _lijst(basis.get("jaren"), "jaren") if basis is not None else []
    if not jaren:
        return blok | {"note": ontbreekt("jaarbrug J1 van het Basispad")}
    blok["legacy_note"] = "Kasbrugtoets: niet in deze versie"
    j1 = _object(jaren[0], "Basis jaren[0]")
    if (
        ctx.invoer.run.calculation_version >= 7
        and _object(j1.get("eind"), "eind").get("cash") is None
    ):
        return blok  # De kasbrugtoets toont de beschikbare posten zonder de onberekenbare eindkas.

    def rij(naam: str, veld: str, teken: str, waarde: Json = None) -> Data:
        bron = j1.get(veld) if waarde is None else waarde
        return {
            "name": naam,
            "sign": teken,
            "value": _bedrag(bron, f"Basis jaren[0].{veld}"),
            "bold": teken in ("", "="),
        }

    rijen = [
        rij("Beginkas", "begin", "", _object(j1.get("begin"), "begin").get("cash")),
        rij("Operationele kasstroom", "cfo", "+"),
        rij("Investeringen", "capex", "−"),
        rij("Nieuwe schuld", "nieuwe_schuld", "+"),
        rij("Aflossing", "aflossing", "−"),
        rij("FCFE", "cash_fcfe", ""),
    ]
    for naam, veld, teken in (
        ("Emissieopbrengst", "emissieopbrengst", "+"),
        ("Inkoopcash", "inkoopcash", "−"),
    ):
        if getal(j1.get(veld)) != 0:
            rijen.append(rij(naam, veld, teken))
    rijen += [
        rij(_UITKERINGSGRONDSLAG[_uitkeringsbasis(ctx)][0], "dividend", "−"),
        rij("Eindkas", "eind", "=", _object(j1.get("eind"), "eind").get("cash")),
        rij("Buffer", "buffer", "") | {"bold": False},
    ]
    return blok | {"rows": rijen}


def _kasbuffer(basis: Document | None) -> Data:
    """Kas, buffer en bufferruimte per jaarultimo uit de opgeslagen liquiditeitstoets van het
    Basispad (M); bij een tekort het opgeslagen tekort met zijn soort."""
    rijen = []
    momenten = _lijst(basis.get("liquiditeit"), "liquiditeit") if basis is not None else []
    for moment in momenten:
        gegevens = _object(moment, "Basis liquiditeit[]")
        jaar = getal(gegevens.get("jaar"))
        soort = gegevens.get("soort")
        if jaar is None or soort not in (*_TEKORT, "toereikend"):
            raise ValueError("Basis liquiditeit[] mist jaar of soort")
        pad = f"Basis liquiditeit[{int(jaar)}]"
        rijen.append(
            {
                "period": "Opening" if jaar == 0 else f"J{int(jaar)}",
                "cash": _bedrag(gegevens.get("cash"), pad + ".cash"),
                "buffer": _bedrag(gegevens.get("buffer"), pad + ".buffer"),
                "room": None
                if soort in _TEKORT
                else _bedrag(gegevens.get("ruimte"), pad + ".ruimte"),
                "shortfall": _bedrag(gegevens.get("tekort"), pad + ".tekort")
                if soort in _TEKORT
                else None,
                "shortfall_label": _TEKORT.get(str(soort)),
            }
        )
    return {
        "title": {"label": "M", "text": "Kasbuffer · Basispad"},
        "period": "jaarultimo",
        "rows": rijen,
        "note": "" if rijen else ontbreekt("liquiditeitstoets van het Basispad"),
    }


# ------------------------------------------------------------------------ pagina 5

_BEGRIPPEN = (
    ("K(q)", "Koopgrens: koers waarbij het gewogen jaarrendement (IRR) de rendementseis q haalt."),
    ("Houdgrens", "Laagste rendement waarbij je een positie houdt; daaronder VERKOPEN."),
    (
        "Gewicht verliesscenario's",
        "Som van de scenariogewichten met een IRR onder nul; geen kans op verlies.",
    ),
    (
        "Netto uitkeringsrendement",
        "Dividend / P0 + (bruto inkoop − uitgifte) / beurswaarde per jaar. P0: koers op peildatum.",
    ),
    (
        "F / M / O",
        "Feit uit het snapshot, uitkomst van het model, oordeel van de analist. "
        "k_e/kₑ: eigenvermogenskosten.",
    ),
)


def _modelzone(ctx: _Context) -> tuple[str, str]:
    """Het begrip modelzone met de herkomst van het advies zoals de voorpagina die toont."""
    if ctx.invoer.run.geen_oordeel:
        advies = ctx.invoer.run.geen_oordeel
    elif ctx.invoer.aanbeveling is not None:
        advies = "het advies is oordeel (O)"
    elif _zonelabel(ctx.uitvoer.get("modelzone")) is not None:
        advies = "zonder aanbeveling volgt het advies de modelzone (M)"
    else:
        advies = "zonder aanbeveling en zonelabel is er geen advies"
    return ("Modelzone", f"KOPEN, HOUDEN of VERKOPEN uit de run (M); {advies}.")


def _ticks(laag: float, hoog: float) -> list[float]:
    """Hooguit zes ronde aslabels binnen [laag, hoog] (geometrie)."""
    stap = next(s for s in (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0) if (hoog - laag) / s <= 5)
    begin = int(laag / stap) - (1 if laag < 0 else 0)
    return [
        round((begin + i) * stap, 6)
        for i in range(int((hoog - laag) / stap) + 3)
        if laag - 1e-9 <= (begin + i) * stap <= hoog + 1e-9
    ]


_INDEXROUTE = {
    "impliciet_indexrendement": "impliciet indexrendement",
    "risicovrije_rente": "risicovrije rente",
    "erp": "aandelenrisicopremie",
}


def _alternatieven(ctx: _Context) -> tuple[list[Data], list[str]]:
    rijen: list[Any] = []
    notities: list[str] = []
    verdeling = _object(ctx.uitvoer.get("modelverdeling"), "modelverdeling")
    gewicht = maat(ctx.uitvoer.get("gewicht_verliesscenarios"), "gewicht_verliesscenarios")
    gewogen = getal(verdeling.get("gewogen_irr"))
    punten = []
    for punt in _lijst(verdeling.get("points", []), "modelverdeling.points"):
        gegevens = _object(punt, "point")
        waarde = getal(gegevens.get("waarde"))
        if waarde is not None:
            gewicht_punt = getal(gegevens.get("gewicht")) or 0.0
            punten.append(
                {
                    "value": waarde,
                    "weight": gewicht_punt,
                    "radius": 2 + 5 * gewicht_punt,
                    "color": "#2b5fa8",
                }
            )
    laagste, hoogste = getal(verdeling.get("min")), getal(verdeling.get("max"))
    rijen.append(
        {
            "provenance": "M",
            "label": ctx.invoer.security.name,
            "basis_label": f"scenario-IRR, {ctx.h} jaar",
            "kind": "stock" if gewogen is not None and laagste is not None else "status",
            "min": laagste,
            "max": hoogste,
            "mean": gewogen,
            "points": punten,
            "loss_share": gewicht.waarde,
            "loss_label": procent(gewicht.waarde, 0) if gewicht.waarde is not None else "—",
            "worst_label": procent(laagste) if laagste is not None else "—",
            "center_label": procent(gewogen) if gewogen is not None else "—",
            "status": None if gewogen is not None else "gewogen IRR ontbreekt",
        }
    )
    alternatieven = _object(ctx.uitvoer.get("alternatieven"), "alternatieven")
    alternatiefrijen = alternatieven.get("rijen")
    for rij in alternatiefrijen if isinstance(alternatiefrijen, list) else []:
        gegevens = _object(rij, "alternatieven.rijen[]")
        label = str(gegevens.get("label") or gegevens.get("name") or gegevens.get("role") or "")
        refs = (
            _invoerbronnen(ctx, gegevens, None)
            if "snapshotwaarden" in gegevens
            else ctx.bronnen.analist(gegevens.get("source_refs"), volledig=True)
        )
        basis = " ".join(f"[{n}]" for n in refs)
        indexrij = gegevens.get("role") == "index" and "snapshotwaarden" in gegevens
        if indexrij:
            # Spec 34: de rij is smal; label, route en peildatum staan voluit in het onderschrift.
            route = " + ".join(
                _INDEXROUTE.get(str(_object(v, "snapshotwaarden[]").get("snapshot")), "?")
                for v in _lijst(gegevens["snapshotwaarden"], "snapshotwaarden")
            )
            dag = gegevens.get("as_of")
            notities.append(
                f"{label}: {route} {basis}"
                + (
                    f", peildatum {datum_kort(date.fromisoformat(dag))}"
                    if isinstance(dag, str)
                    else ""
                )
                + "."
            )
            label = "Index"
        if gegevens.get("status") != "bruikbaar":
            rijen.append(
                {
                    "provenance": "F",
                    "label": label,
                    "basis_label": basis,
                    "kind": "status",
                    "status": maat(gegevens, "alternatief").kort(),
                    "min": None,
                    "max": None,
                    "loss_share": None,
                    "loss_label": "—",
                    "worst_label": "—",
                    "center_label": "—",
                }
            )
            continue
        if gegevens.get("return_kind") == "historical":
            stat = _object(gegevens.get("statistics"), "statistics")
            if stat.get("limitation"):
                notities.append(f"{label}: {stat['limitation']}")
            rijen.append(
                {
                    "provenance": "F",
                    "label": label,
                    "basis_label": f"{stat.get('period')}, {stat.get('count')} vensters {basis}",
                    "kind": "historical",
                    "min": getal(stat.get("min")),
                    "max": getal(stat.get("max")),
                    "mean": getal(stat.get("mean")),
                    "p10": getal(stat.get("p10")),
                    "p90": getal(stat.get("p90")),
                    "loss_share": getal(stat.get("loss_share")),
                    "loss_label": procent(getal(stat.get("loss_share")) or 0.0, 0),
                    "worst_label": procent(getal(stat.get("min")) or 0.0),
                    "center_label": procent(getal(stat.get("mean")) or 0.0),
                }
            )
        else:
            waarde = getal(gegevens.get("waarde"))
            rijen.append(
                {
                    "provenance": "F",
                    "label": label,
                    "basis_label": (
                        "beperkt vergelijkbaar"
                        if indexrij
                        else {
                            "capm_required": "Vereist rendement",
                            "ytm": "Rendement tot aflossing",
                            "cashflow_expected": "Verwacht kasrendement",
                            "scenario_irr": "Scenariorendement",
                        }.get(str(gegevens.get("return_kind")), str(gegevens.get("return_kind")))
                    )
                    + f" {basis}",
                    "kind": "capm_required"
                    if gegevens.get("return_kind") == "capm_required"
                    else "point",
                    "point": waarde,
                    "point_label": procent(waarde or 0.0),
                    "min": None,
                    "max": None,
                    "loss_share": None,
                    "loss_label": "—",
                    "worst_label": "—",
                    "center_label": procent(waarde or 0.0),
                }
            )
    if alternatieven.get("status") != "bruikbaar":
        notities.append("Alternatieven: " + maat(alternatieven, "alternatieven").reden())
    for rij in rijen:
        if rij["kind"] in ("stock", "historical"):
            rij["min_label"] = procent(rij["min"])
            rij["max_label"] = procent(rij["max"])
    return rijen, notities


def _delen(bronnen: list[tuple[int, str, str]]) -> list[Data]:
    """De bronmarkeringen van één herkomst per datum, elk met haar volledige vindplaats."""
    delen: dict[str, list[Data]] = {}
    for nummer, plaats, datum in bronnen:
        delen.setdefault(datum, []).append({"id": nummer, "own": plaats})
    return [{"date": datum, "items": items} for datum, items in delen.items()]


def _pagina5(ctx: _Context) -> Data:
    rijen, notities = _alternatieven(ctx)
    waarden = [ctx.q, 0.0] + [
        v
        for r in rijen
        for v in (r.get("min"), r.get("max"), r.get("point"), r.get("mean"))
        if isinstance(v, float)
    ]
    laag, hoog = min(waarden) - 0.02, max(waarden) + 0.02
    ticks = _ticks(laag, hoog)
    laag, hoog = min([laag, *ticks]), max([hoog, *ticks])
    risicos: list[Data] = []
    for veld, naam in (
        ("risico", "Risico"),
        ("volgmoment", "Volgmoment"),
        ("kwaliteitsoordeel", "Kwaliteit"),
        ("kans", "Kans"),
    ):
        if veld == "volgmoment":
            risicos.append(
                {"name": naam, "detail": _volgmoment(ctx), "source_refs": [], "signal": "M"}
            )
            continue
        oordeel = ctx.oordelen.get(veld)
        risicos.append(
            {
                "name": naam,
                "detail": oordeel["text"] if oordeel else ontbreekt(veld, _oordeelreden(ctx)),
                "source_refs": oordeel["source_refs"] if oordeel else [],
                "signal": "O" if oordeel else "—",
            }
        )
    lacunes = voorbehouden(ctx.waarden) or ()
    # Een losse bron, zoals een citaat of een Evidence-herkomst, houdt haar eigen regel
    # (`items`). Het aannamebestand staat één keer, met (`groups`) haar bronmarkeringen per
    # datum (`parts`).
    badges = {
        "snapshot": "Feit",
        "document": "Feit",
        "analist": "Aanname",
        "berekening": "Berekening",
    }
    bronnen: list[Data] = []
    soorten: dict[tuple[str, str], dict[str, list[tuple[int, str, str]]]] = {}
    for bron in ctx.bronnen.rijen:
        if bron.get("volledig"):
            bronnen.append(
                {
                    "badge": badges[bron["kind"]],
                    "volledig": True,
                    "items": [{"id": bron["id"], "title": bron.get("place") or bron["title"]}],
                }
            )
            continue
        datum = bron.get("date")
        datumtekst = datum_kort(date.fromisoformat(datum)) if datum else "publicatiedatum onbekend"
        vanaf = bron.get("date_from")
        if vanaf and vanaf != datum:
            datumtekst = datum_kort(date.fromisoformat(vanaf)) + "–" + datumtekst
        herkomst = bron.get("group")
        if herkomst:
            soort = bron["short_title"]
            oorsprong = herkomst.removeprefix(soort + " · ")
            markering = (bron["id"], bron["place"], datumtekst)
            soorten.setdefault((soort, bron["kind"]), {}).setdefault(oorsprong, []).append(
                markering
            )
            continue
        onderdelen = [bron["title"], bron.get("location"), datumtekst, bron.get("detail")]
        titel = " · ".join(str(o) for o in onderdelen if o)
        bronnen.append(
            {
                "badge": badges[bron["kind"]],
                "url": bron.get("url"),
                "items": [{"id": bron["id"], "title": titel}],
            }
        )
    bronnen += [
        {
            "badge": badges[kind],
            "title": soort,
            "groups": [
                {"title": oorsprong, "parts": _delen(markeringen)}
                for oorsprong, markeringen in herkomsten.items()
            ],
        }
        for (soort, kind), herkomsten in soorten.items()
    ]
    zone = _zonelabel(ctx.uitvoer.get("modelzone"))
    return {
        "layout": "alternatives",
        "prepared": {
            "layout": "alternatives",
            "header_left": f"{ctx.invoer.security.name} · verantwoording",
            "header_right": f"{datum_kort(ctx.koersdatum)} · koers {ctx.geld(ctx.p0)}",
            "headline_provenance": "M",
            "judgment_style": {"background": "#e8eef6", "color": "#1d2a3a"},
            "headline": "Wat levert het aandeel tegenover alternatieven, en waarop rust het?",
            "action": zone or ctx.modelzone.status.upper(),
            "weighted_label": procent(ctx.irr.waarde)
            if ctx.irr.bruikbaar and ctx.irr.waarde is not None
            else ctx.irr.status,
            "norms_label": f"q {procent(ctx.q)} · houdgrens "
            + (procent(ctx.houdgrens) if ctx.houdgrens is not None else "uit"),
            "qualification": "modelzone en gewogen horizon-IRR (M)",
            "subtitle": "Alternatieven uit het aannamebestand en de run; vóór kosten en belasting.",
            "section_title": f"rendement per jaar over {ctx.h} jaar",
            "axis": {
                "low": laag,
                "high": hoog,
                "ticks": ticks,
                "tick_labels": [procent(t, 0) for t in ticks],
            },
            "required_return": ctx.q,
            "norm_label": "q " + procent(ctx.q, 0),
            "rows": rijen,
            "legend": "Ruit: gewogen IRR of gemiddelde. Band: middelste 80% van de historische "
            "waarnemingen (minstens 30 losse vensters). Stip: scenario.",
            "caption": (
                " ".join(notities)
                or "Historische rijen gebruiken de opgeslagen statistieken van de run."
            )
            + " CAPM: model voor de rendementseis op basis van marktrisico.",
            "reservations": [
                f"{nummer}. {_afkap(item.tekst, 200)}"
                + (f" — {_afkap(item.bron, 80)}" if item.bron.strip() else "")
                for nummer, item in enumerate(lacunes[:_VOORBEHOUDEN], 1)
            ],
            "reservations_more": f"en {len(lacunes) - _VOORBEHOUDEN} meer in Analyse"
            if len(lacunes) > _VOORBEHOUDEN
            else None,
            "risks": risicos,
            "sources_view": bronnen,
            "glossary": [
                {"term": t, "definition": d}
                for t, d in (*_BEGRIPPEN[:2], _modelzone(ctx), *_BEGRIPPEN[2:])
            ],
            "footnotes": [
                f"Rekenversie {ctx.invoer.run.calculation_version}, run "
                f"{str(ctx.invoer.run.id)[:8]}, snapshot "
                f"{ctx.invoer.snapshot.reference_date.isoformat()}. "
                f"{ctx.valuta}, vóór kosten en belasting."
            ],
        },
    }


# ------------------------------------------------------------------------ schema 8


def _rasterpagina(ctx: _Context) -> Data | None:
    if ctx.invoer.run.calculation_version < 8:
        return None
    opgeslagen = ctx.uitvoer.get("gevoeligheidsraster")
    if not isinstance(opgeslagen, dict) or "cellen" not in opgeslagen:
        return None
    cellen = [
        _object(c, "gevoeligheidsraster.cellen[]")
        for c in _lijst(opgeslagen["cellen"], "gevoeligheidsraster.cellen")
    ]
    deler, schaalnaam = _schaal([_bedrag(c.get("basis_fcfe_j1"), "basis_fcfe_j1") for c in cellen])
    redenen: list[str] = []

    def celtekst(c: Document) -> str:
        zone = _zonelabel(c.get("modelzone"))
        irr = maat(c.get("irr"), "cel.irr")
        if zone is not None and irr.waarde is not None:
            return zone + " · " + procent(irr.waarde)
        status = statusmaat(c.get("modelzone"), "cel.modelzone")
        reden = status.reden()
        if reden not in redenen:
            redenen.append(reden)
        rendement = procent(irr.waarde) + " · " if irr.bruikbaar and irr.waarde is not None else ""
        return rendement + status.status + f" ({redenen.index(reden) + 1})"

    rijen = []
    for begin in range(0, len(cellen), 5):
        rij = cellen[begin : begin + 5]
        eerste = rij[0]
        marge = _bedrag(eerste.get("margeverschil"), "margeverschil") * 100
        rijen.append(
            {
                "marge": f"{marge:+.1f} pp".replace(".", ","),
                "fcfe": ctx.geld(_bedrag(eerste.get("basis_fcfe_j1"), "basis_fcfe_j1") / deler),
                "cellen": [
                    {"zone": _zonelabel(c.get("modelzone")), "tekst": celtekst(c)} for c in rij
                ],
            }
        )
    gewicht = maat(ctx.uitvoer.get("omslaggewicht"), "omslaggewicht")
    gewichtdoc = _object(ctx.uitvoer.get("omslaggewicht"), "omslaggewicht")
    omslag = (
        f"+{gewicht.waarde:.2f} pp".replace(".", ",")
        + " op "
        + _ROLLEN.get(str(gewichtdoc.get("scenario")), str(gewichtdoc.get("scenario")))
        if gewicht.bruikbaar and gewicht.waarde is not None
        else gewicht.reden()
    )
    basis = next(s for s in ctx.scenarios() if s["rol"] == "basis")
    soort = verkoopsoort(basis)
    multiple = (
        _verkoopmultiple(basis, soort)
        if soort == "EV/EBITDA"
        else getal(_object(ctx.uitvoer.get("p_fcfe_toets"), "p_fcfe_toets").get("multiple"))
    )
    maatstaf = soort or ""
    maatstaf += " " + _multipletekst(multiple) if multiple is not None else ""
    verkoop = maat(basis.get("gekozen_verkoop"), "basis.gekozen_verkoop")
    economisch = maat(_object(basis.get("waardering"), "basis.waardering").get("p_h"), "basis.p_h")

    def geld(m: Maat) -> str:
        return ctx.geld(m.waarde) if m.waarde is not None else m.reden()

    ke = maat(ctx.uitvoer.get("omslag_k_e"), "omslag_k_e")
    refs = _p0_bronnen(ctx)
    return {
        "rijen": rijen,
        "fcfe_eenheid": f"{schaalnaam} {ctx.valuta}".strip(),
        "redenen": " ".join(f"({i}) {r}" for i, r in enumerate(redenen, 1)),
        "omslaggewicht": "Omslaggewicht: " + omslag,
        "vergelijking": f"Basis aan het einde van de prognose: verkoop {geld(verkoop)} ({maatstaf})"
        + f" · economisch {geld(economisch)}",
        "rendement": "Gewogen IRR: "
        + (procent(ctx.irr.waarde) if ctx.irr.waarde is not None else ctx.irr.reden())
        + " · Omslag-kₑ (economische verkoop, K(q) = P0): "
        + (procent(ke.waarde) if ke.waarde is not None else ke.reden()),
        "bronnen": "M · Berekend uit de run; P0 "
        + " ".join(f"[{n}]" for n in refs)
        + " · vindplaats op p. 5",
    }


_POSTNAMEN = {
    "opening.cash": "kas",
    "opening.bruto_schuld": "bruto schuld",
    "opening.aandelen": "aandelen",
    "opening.werkkapitaal": "werkkapitaal",
    "opening.omzet": "omzet",
    "ev_posten.kortlopende_beleggingen": "kortlopende beleggingen",
    "ev_posten.minderheidsbelangen": "minderheidsbelangen",
}


def _postwaarde(ctx: _Context, pad: str, waarde: float) -> str:
    deler, naam = _schaal([waarde])
    if pad != "opening.aandelen":
        return (ctx.geld(waarde / deler) + " " + naam).strip()
    tekst = f"{abs(waarde) / deler:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return (tekst + " " + naam).strip()


def _zone_dan(document: Json) -> str:
    return _zonelabel(document) or statusmaat(document, "broncontrole.modelzone").status


def _broncontrolepagina(ctx: _Context) -> Data | None:
    """Slotpagina 'Welke bron eerst?' vanaf v9; uitsluitend opgeslagen waarden van de run."""
    if ctx.invoer.run.calculation_version < 9:
        return None
    opgeslagen = _object(ctx.uitvoer.get("broncontrole"), "broncontrole")
    posten = [
        _object(p, "broncontrole.posten[]")
        for p in _lijst(opgeslagen.get("posten"), "broncontrole.posten")
    ]
    # Spec 33: 'per {datum}' alleen bij posten die AIMM uit de openingsdatum vulde.
    opening = ctx.invoer.run.opgeloste_invoer.get("openingsdatum")
    opening = opening if isinstance(opening, dict) else {}
    posten_ = opening.get("posten")
    gevuld = posten_ if isinstance(posten_, list) else []
    dag = opening.get("datum")
    per = f" · per {datum_kort(date.fromisoformat(dag))}" if isinstance(dag, str) else ""
    rijen = []
    for post in posten:
        pad = str(post.get("post"))
        uitkomst = post.get("uitkomst")
        afstand = getal(post.get("afstand"))
        rijen.append(
            {
                "post": _POSTNAMEN.get(pad, pad),
                "waarde": _postwaarde(ctx, pad, _bedrag(post.get("waarde"), "waarde")),
                "zekerheid": str(post.get("zekerheid")),
                "herkomst": str(post.get("herkomst") or "—")
                .replace("LTM tot ", "de twaalf maanden tot en met ")
                .replace("YTD", "YTD (vanaf het begin van het jaar)")
                + (per if pad in gevuld else ""),
                "afstand": f"{afstand * 100:.2f}% ".replace(".", ",") + str(post.get("richting"))
                if afstand is not None
                else str(uitkomst or "—"),
                "zone": _zone_dan(post["modelzone"]) if afstand is not None else "—",
            }
        )
    eerste = next((p for p in posten if p.get("afstand") is not None), None)
    status = maat({**opgeslagen, "waarde": None}, "broncontrole")
    uitleg: list[str] = []
    if status.status != "bruikbaar":
        kop = status.reden()
    elif eerste is None:
        kop = "Geen bronpost verandert de modelzone binnen 50%."
    else:
        pad = str(eerste.get("post"))
        naam = _POSTNAMEN.get(pad, pad)
        afstand = _bedrag(eerste.get("afstand"), "afstand")
        kop = naam[0].upper() + naam[1:] + " ligt het dichtst bij een omslag."
        uitleg = [
            f"Is {naam} "
            + f"{afstand * 100:.2f}% ".replace(".", ",")
            + f"{eerste.get('richting')}, "
            f"{_postwaarde(ctx, pad, _bedrag(eerste.get('waarde_dan'), 'waarde_dan'))} "
            f"in plaats van {_postwaarde(ctx, pad, _bedrag(eerste.get('waarde'), 'waarde'))}, "
            f"dan wordt de modelzone {_zone_dan(eerste['modelzone'])}.",
            "Waarom deze eerst: de kleinste afstand van alle posten, en de waarde is "
            f"{eerste.get('zekerheid')}.",
        ]
    return {
        "kop": kop,
        "uitleg": uitleg,
        "rijen": rijen,
        "aantal": len(rijen),
    }


def _herkomstnoten(ctx: _Context, cover: Data) -> None:
    """Koppel het oordeel en de maten aan de volledige noten in de verantwoording."""
    run = ctx.invoer.run
    for v in ctx.invoer.snapshot.values:
        if v.origin == "afgeleid" and v.on_date == ctx.invoer.snapshot.reference_date:
            ctx.bronnen.snapshotwaarde(v)
    wk = ctx.herkomst.get("opening.werkkapitaal")
    if isinstance(wk, dict) and wk.get("regel"):
        ctx.bronnen.nummer(
            ("werkkapitaal",),
            {
                "title": f"Werkkapitaal · {wk['regel']} · "
                f"{wk.get('bron', 'snapshot')} {wk.get('boekjaar', '')}",
                "short_title": "Werkkapitaal",
                "kind": "berekening",
                "volledig": True,
            },
        )
    aannames = run.opgeloste_invoer.get("advies_aannames")
    if not isinstance(aannames, dict):
        return
    antwoorden = _object(
        run.opgeloste_invoer.get("invoerverantwoording", {}), "invoerverantwoording"
    )
    for begrip, tekst in antwoorden.items():
        if f"ontbrekende_invoer.{begrip}" not in aannames:
            ctx.bronnen.nummer(
                ("invoerverantwoording", begrip),
                {
                    "kind": "berekening",
                    "title": f"{begrip.replace('_', ' ')} · {tekst}",
                    "short_title": "Gevraagde invoer",
                    "volledig": True,
                },
            )
    nummers = []
    for pad, info in sorted(
        aannames.items(), key=lambda p: not p[0].startswith("ontbrekende_invoer.")
    ):
        if not isinstance(info, dict):
            continue
        begrip = pad.removeprefix("ontbrekende_invoer.")
        naam = _POSTNAMEN.get(pad, begrip.replace("_", " "))
        if begrip != pad and begrip in antwoorden:
            nummers.extend(ctx.bronnen.analist(f"{naam} · {antwoorden[begrip]}", volledig=True))
            continue
        bedrag = f" = {info['waarde']}" if "waarde" in info else ""
        nummers.extend(
            ctx.bronnen.analist(f"{naam}{bedrag} · {info['reden']} · {info['bron']}", volledig=True)
        )
    if nummers and not run.geen_oordeel:
        verwijzing = f"[{nummers[0]}–{nummers[-1]}]" if len(nummers) > 1 else f"[{nummers[0]}]"
        cover["advice"]["label"] += " · aannames " + verwijzing
    if run.geen_oordeel:
        nummer = ctx.bronnen.nummer(
            ("gereedheid",),
            {
                "kind": "snapshot",
                "title": run.geen_oordeel,
                "short_title": "Gereedheid",
                "volledig": True,
            },
        )
        cover["advice"]["label"] += f" · tekorten [{nummer}]"
    historie = _object(ctx.uitvoer["historie"], "historie")
    bij_p0 = historie.get("bij_p0")
    ev = bij_p0.get("ev_ebitda") if isinstance(bij_p0, dict) else None
    uitleg = "V0 met aannames"
    if isinstance(ev, dict) and ev.get("waarde") is not None:
        uitleg += " · EV/EBITDA bij P0 " + ("met aanname" if ev.get("met_aanname") else "op feiten")
    cover["legend"] = "F feit · M modelberekening · O oordeel · " + uitleg + " · bronnen p. 5"


def schema8(invoer: Rapportinvoer) -> Data:
    """Het schema-8-object voor `aimm.report.render`; ValueError bij onvolledige invoer."""
    ctx = _context(invoer)
    waardering = _object(ctx.uitvoer.get("waardering"), "waardering")
    curve = _object(waardering.get("curve"), "waardering.curve")
    extra = _object(invoer.run.opgeloste_invoer.get("aanvullend", {}), "aanvullend")
    opgeslagen_grondslag = extra.get("waarderingsbasis")
    grondslag = opgeslagen_grondslag if isinstance(opgeslagen_grondslag, dict) else {}
    scenarios = ctx.scenarios()
    basis = next((s for s in scenarios if s.get("rol") == "basis"), {})
    ladder = _verkoopwaardering(ctx, basis, curve, grondslag)
    soort = verkoopsoort(basis)
    passend = (
        "metric_label" in ladder
        and bool(curve.get("punten"))
        and all(not getal(s.get("gewicht")) or verkoopsoort(s) == soort for s in scenarios)
        and ("waarderingsbasis" not in extra or curve_heeft_verkoopmaatstaf(grondslag, basis))
    )
    rapportcurve = _rapportcurve(ctx, curve, ladder, passend)
    ankers = _object(curve.get("ankers", {}), "ankers") if passend else {}
    cover = _pagina1(ctx, ladder, rapportcurve, ankers)  # eerst: p. 1 krijgt de eerste bronnummers
    pagina2 = _pagina2(ctx, ladder)
    pagina3 = _pagina3(ctx, waardering, rapportcurve)
    pagina4 = _pagina4(ctx)
    rasterpagina = _rasterpagina(ctx)
    bronpagina = _broncontrolepagina(ctx)
    _herkomstnoten(ctx, cover)
    pagina5 = _pagina5(ctx)  # na de andere pagina's: het bronregister is dan volledig
    security = invoer.security
    return {
        "schema_version": 8,
        "pages": [{"layout": x} for x in ("cover", "business", "confidence", "company", "audit")],
        "company": security.name,
        "ticker": security.symbol,
        "exchange": security.exchange,
        "currency_code": ctx.valuta,
        "currency": {"EUR": "€", "USD": "$", "GBP": "£"}.get(ctx.valuta, ctx.valuta + " "),
        "as_of": ctx.koersdatum.isoformat(),
        "horizon_years": ctx.h,
        "advice": ctx.advies,
        "action": ctx.advies,
        "cover": cover,
        "business_page": {"price_quality_data": pagina2},
        "confidence_page": pagina3,
        "company_page": pagina4,
        "audit_page": pagina5,
        "sources7": list(ctx.bronnen.rijen),
        **({"sensitivity_page": rasterpagina} if rasterpagina is not None else {}),
        **({"source_check_page": bronpagina} if bronpagina is not None else {}),
    }
