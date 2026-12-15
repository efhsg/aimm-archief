"""Publieke operaties voor opslag, herhaling en varianten van Analytics-runs."""

from collections.abc import Iterator, Mapping
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Context, Decimal, localcontext
from hashlib import sha256
from typing import Protocol, cast
from uuid import UUID, uuid4

from aimm.analytics._presentatie import presentatie
from aimm.analytics._run_input import (
    _EV_POSTEN,
    NORMEN,
    _verwijder_kasbasis,
    blokkeert_oordeel,
    invoerantwoorden,
    is_verwijzing,
    json_tekst,
    json_waarde,
    lees_document,
    lijstpad,
    los_op,
    ontvouw,
    reden_bij,
    rekeninvoer,
    veldpad,
    zonder_terminale_k_e,
)
from aimm.analytics._snapshot import ev_posten_ontbreken
from aimm.analytics.api import CALCULATION_VERSION, CONTRACTVERSIE
from aimm.analytics.basislijn import JAARVELDEN, basislijn, ttm_kolom
from aimm.analytics.marktinvoer import KOSTENINVOER
from aimm.analytics.projection import controle
from aimm.analytics.rapportinvoer import aangevuld, aanvulling, zonder_aanvulling
from aimm.analytics.run_contracts import (
    Beslisprofiel,
    Document,
    Json,
    Run,
    RunMade,
    SnapshotInvoer,
    Verschil,
)
from aimm.analytics.run_output import alle_normen, bereken_kasbrug, bereken_run, kasbrugbasis
from aimm.analytics.snapshotvariant import gelijke_kans, snapshotvariant, uitgangspunten

__all__ = (
    "JAARVELDEN",
    "NORMEN",
    "RunStore",
    "Runs",
    "basislijn",
    "ev_posten_ontbreken",
    "invoerantwoorden",
    "invoerverschillen",
    "json_tekst",
    "json_waarde",
    "lees_document",
    "lijstpad",
    "los_op",
    "ttm_kolom",
    "variant_invoer",
    "veldpad",
)

_ONTBREEKT = object()


class RunStore(Protocol):
    def profiel(self) -> Beslisprofiel: ...
    def bewaar_profiel(self, profiel: Beslisprofiel) -> Beslisprofiel: ...
    def get(self, run_id: UUID) -> Run | None: ...
    def voor_effect(self, effect_id: UUID) -> tuple[Run, ...]: ...
    def laatste_id(self, effect_id: UUID) -> UUID | None: ...
    def add(self, run: Run) -> RunMade: ...
    def delete_dossier(self, effect_id: UUID) -> None: ...
    def delete_runs(self, effect_id: UUID, run_ids: tuple[UUID, ...]) -> None: ...


def _velden(waarde: Json, gebundeld: set[str], pad: str = "") -> Document:
    if pad in gebundeld:
        return {pad: waarde}
    if isinstance(waarde, dict) and not is_verwijzing(waarde):
        return {
            sleutel: blad
            for veld, item in waarde.items()
            for sleutel, blad in _velden(item, gebundeld, veldpad(pad, veld)).items()
        }
    if isinstance(waarde, list):
        velden = {
            sleutel: blad
            for i, item in enumerate(waarde)
            for sleutel, blad in _velden(item, gebundeld, lijstpad(pad, i, item)).items()
        }
        if pad == "scenarios":
            velden[pad] = [item.get("rol") for item in waarde if isinstance(item, dict)]
        return velden
    return {pad: waarde}


def _bundels(paden: set[str]) -> set[str]:
    return {
        pad for pad in paden if not any(ander.startswith((pad + ".", pad + "[")) for ander in paden)
    }


def _veldherkomst[T](herkomst: dict[str, T]) -> dict[str, T]:
    # Methode groepeert zelfstandige velden met elk hun eigen reden.
    return {pad: info for pad, info in herkomst.items() if pad != "methode"}


def _overige_aannames(aannames: Document) -> Document:
    return {pad: waarde for pad, waarde in aannames.items() if pad not in NORMEN}


def variant_invoer(aannames: Document, opgelost: Document) -> Document:
    """Identiteit van een variant: overige aannames en de vastgelegde normen met hun herkomst."""
    return {
        "aannames": _overige_aannames(aannames),
        "normen": alle_normen(_waarden(opgelost)),
        "normherkomst": alle_normen(cast(Document, opgelost["herkomst"])),
    }


def _heeft(waarden: Document, pad: str) -> bool:
    waarde: Json = waarden
    for sleutel in pad.split("."):
        if not isinstance(waarde, dict) or sleutel not in waarde:
            return False
        waarde = waarde[sleutel]
    return True


class IdentiekeVariantError(ValueError):
    """De variant heeft dezelfde invoer als haar ouder; er is niets op te slaan."""


def _valideer_variant(
    ouder: Run, snapshot_id: UUID, aannames: Document, normen: Document, gevuld: list[str]
) -> None:
    if (
        snapshot_id == ouder.snapshot_id
        and json_tekst(_overige_aannames(aannames)) == json_tekst(_overige_aannames(ouder.aannames))
        and alle_normen(_waarden(ouder.opgeloste_invoer)) == normen
        and (ouder.calculation_version, ouder.contractversie)
        == (CALCULATION_VERSION, CONTRACTVERSIE)
    ):
        raise IdentiekeVariantError(
            "Een variant vereist een nieuw aannamebestand, snapshot, normen of rekenversie"
        )
    oud, oude_redenen = ontvouw(ouder.aannames)
    nieuw, redenen = ontvouw(aannames)
    # Een vervallen invoerveld is geen inhoudelijke variantwijziging.
    oud, nieuw = zonder_terminale_k_e(oud), zonder_terminale_k_e(nieuw)
    _verwijder_kasbasis(oud)
    _verwijder_kasbasis(nieuw)
    oude_redenen, redenen = _veldherkomst(oude_redenen), _veldherkomst(redenen)
    if "ontbrekende_invoer" in oud and snapshot_id != ouder.snapshot_id:
        redenen["ontbrekende_invoer"] = "Tekorten opnieuw beoordeeld op het nieuwe snapshot"
    if "markt" not in nieuw:
        redenen["markt"] = "Marktinvoer uit het eigen snapshot"
    # Alleen wat AIMM nu uit het eigen snapshot vult, of wat het daar niet vindt, is
    # automatisch verklaard; een eigen waarde vraagt een reden zoals elk veld.
    open_ = [pad for pad in aangevuld(ouder.aannames) if not _heeft(nieuw, pad)]
    for pad in gevuld + open_:
        redenen[pad] = "Rapportinvoer uit het eigen snapshot"
    gebundeld = _bundels(oude_redenen.keys() | redenen.keys())
    oude_velden = _velden(oud, gebundeld)
    nieuwe_velden = _velden(nieuw, gebundeld)
    onverklaard = [
        pad
        for pad in sorted(oude_velden.keys() | nieuwe_velden.keys())
        if pad not in NORMEN
        and (
            oude_velden.get(pad, _ONTBREEKT) != nieuwe_velden.get(pad, _ONTBREEKT)
            or reden_bij(pad, oude_redenen) != reden_bij(pad, redenen)
        )
        and reden_bij(pad, redenen) is None
    ]
    if onverklaard:
        raise ValueError("Gewijzigde variantvelden vereisen een reden: " + ", ".join(onverklaard))


def _waarden(opgelost: Document) -> Document:
    waarden = opgelost["waarden"]
    if not isinstance(waarden, dict):
        raise ValueError("Ongeldige invoer in bewaarde run")
    return waarden


def _herkomst(run: Run) -> Document:
    herkomst = run.opgeloste_invoer["herkomst"]
    if not isinstance(herkomst, dict):
        raise ValueError("Ongeldige herkomst in bewaarde run")
    return herkomst


def _met_herkomst(pad: str, velden: Document, herkomst: Document) -> Json:
    if pad not in velden:
        return None
    informatie = herkomst.get(pad)
    if not isinstance(informatie, dict):
        redenen = {
            sleutel: reden
            for sleutel, info in herkomst.items()
            if isinstance(info, dict) and isinstance(reden := info.get("reden"), str)
        }
        reden = reden_bij(pad, redenen)
        informatie = {"reden": reden} if reden is not None else {}
    return {"waarde": velden[pad], **informatie}


def _genormaliseerd(waarden: Document) -> Document:
    """De waarden met elk scenariogewicht als kans (gewicht / som, zoals de rekenkern), zodat
    oud en nieuw op dezelfde schaal staan (spec 36)."""
    scenarios = waarden.get("scenarios")
    if not isinstance(scenarios, list):
        return waarden
    gewichten = [s.get("gewicht") if isinstance(s, dict) else None for s in scenarios]
    getallen = [g for g in gewichten if isinstance(g, int | Decimal) and type(g) is not bool]
    with localcontext(Context(prec=34)):
        totaal = sum((Decimal(g) for g in getallen), Decimal(0))
        if len(getallen) != len(scenarios) or totaal <= 0:
            return waarden
        return {
            **waarden,
            "scenarios": [
                {**s, "gewicht": Decimal(cast(Decimal, s["gewicht"])) / totaal}
                for s in cast(list[Document], scenarios)
            ],
        }


def _gelijk(pad: str, oud: object, nieuw: object) -> bool:
    """Gelijke invoer; een genormaliseerde kans met dezelfde gelijkheid als Nieuwe analyse."""
    if (
        pad.startswith("scenarios[")
        and pad.endswith("].gewicht")
        and isinstance(oud, Decimal)
        and isinstance(nieuw, Decimal)
    ):
        return gelijke_kans(nieuw, oud)
    return oud == nieuw


def invoerverschillen(ouder: Run, variant: Run) -> tuple[Verschil, ...]:
    oude_methode = _herkomst(ouder).get("methode")
    nieuwe_methode = _herkomst(variant).get("methode")
    oude_herkomst = _veldherkomst(_herkomst(ouder))
    nieuwe_herkomst = _veldherkomst(_herkomst(variant))
    gebundeld = _bundels(oude_herkomst.keys() | nieuwe_herkomst.keys())
    oud = _velden(_genormaliseerd(_waarden(ouder.opgeloste_invoer)), gebundeld)
    nieuw = _velden(_genormaliseerd(_waarden(variant.opgeloste_invoer)), gebundeld)
    velden = [
        Verschil(
            pad, _met_herkomst(pad, oud, oude_herkomst), _met_herkomst(pad, nieuw, nieuwe_herkomst)
        )
        for pad in sorted(oud.keys() | nieuw.keys())
        if not _gelijk(pad, oud.get(pad, _ONTBREEKT), nieuw.get(pad, _ONTBREEKT))
        or oude_herkomst.get(pad) != nieuwe_herkomst.get(pad)
    ]
    # De reden op methode is een eigen verschil; ze verklaart geen veld eronder.
    if oude_methode != nieuwe_methode:
        velden.append(Verschil("methode", oude_methode, nieuwe_methode))
    return tuple(sorted(velden, key=lambda verschil: verschil.pad))


def _uitvoerverschillen(oud: Json, nieuw: Json, pad: str = "") -> Iterator[Verschil]:
    if isinstance(oud, dict) and isinstance(nieuw, dict):
        for veld in sorted(oud.keys() | nieuw.keys()):
            sleutel = veldpad(pad, veld)
            if veld not in oud or veld not in nieuw:
                yield Verschil(sleutel, oud.get(veld), nieuw.get(veld))
            else:
                yield from _uitvoerverschillen(oud[veld], nieuw[veld], sleutel)
    elif isinstance(oud, list) and isinstance(nieuw, list):
        for i in range(max(len(oud), len(nieuw))):
            item = nieuw[i] if i < len(nieuw) else oud[i]
            sleutel = lijstpad(pad, i, item)
            if i >= len(oud) or i >= len(nieuw):
                yield Verschil(
                    sleutel, oud[i] if i < len(oud) else None, nieuw[i] if i < len(nieuw) else None
                )
            else:
                yield from _uitvoerverschillen(oud[i], nieuw[i], sleutel)
    elif isinstance(nieuw, Decimal) and isinstance(oud, int | Decimal) and type(oud) is not bool:
        if controle(pad, Decimal(oud), nieuw, "bedrag").status != "geslaagd":
            yield Verschil(pad, oud, nieuw)
    elif type(oud) is not type(nieuw) or oud != nieuw:
        yield Verschil(pad, oud, nieuw)


def _gevuld(
    aannames: Document, snapshot: SnapshotInvoer, ouder: Run | None
) -> tuple[Document, Document]:
    """De aannames met de aanvulling uit dit snapshot, en die aanvulling zelf."""
    if ouder is not None and ouder.snapshot_id != snapshot.id:
        # Een aanvulling uit het snapshot van de ouder geldt niet voor dit snapshot.
        aannames = zonder_aanvulling(aannames)
    extra = aanvulling(aannames, snapshot)
    return {**aannames, **extra}, extra


def _zelfde_kasbrug(ouder: Run, snapshot: SnapshotInvoer, aannames: Document) -> bool:
    """Is de kasbrugberekening van deze variant gelijk aan die van de ouder? Dezelfde
    vergelijking als bij een herziening (`_KasbrugContext`): zonder de verklaring zelf."""
    toets = ouder.uitvoer.get("kasbrugtoets")
    if not isinstance(toets, dict):
        return False
    zonder = {pad: waarde for pad, waarde in aannames.items() if pad != "kasbrugafwijking"}
    invoer, opgelost = los_op(_gevuld(zonder, snapshot, ouder)[0], snapshot, ouder)
    return kasbrugbasis(bereken_kasbrug(invoer, opgelost)) == kasbrugbasis(toets)


def _invoergevolgen(uitleg: Document, opgelost: Document, uitvoer: Document) -> None:
    gereedheid = cast(Document, opgelost["gereedheid"])
    kosten = "onbekend" if uitvoer["eigenvermogenskosten"] is None else "berekend"
    projectie = any(
        jaar["cash_fcfe"] is not None
        for scenario in cast(list[Document], uitvoer["scenarios"])
        for jaar in cast(list[Document], scenario["jaren"])
    )
    for begrip, tekst in uitleg.items():
        status = gereedheid.get(begrip)
        gevolg = "Aanname in de berekening." if status == "aanname" else "Niet aangevuld."
        if begrip in _EV_POSTEN:
            beschikbaar = _waarden(opgelost)["ev_posten"] is not None
            gevolg += " EV-posten compleet." if beschikbaar else " EV/EBITDA-verkoop niet mogelijk."
        else:
            if begrip in KOSTENINVOER:
                gevolg += f" Eigenvermogenskosten {kosten}."
            gevolg += (
                " Kasstroomprojectie beschikbaar." if projectie else " Geen kasstroomprojectie."
            )
        if blokkeert_oordeel(begrip, status):
            gevolg += " Deze post blokkeert het oordeel."
        elif opgelost.get("geen_oordeel"):
            gevolg += " Geen oordeel om andere redenen."
        else:
            gevolg += " Oordeel mogelijk."
        uitleg[begrip] = f"{tekst} · {gevolg}"


class Runs:
    def __init__(self, store: RunStore) -> None:
        self._store = store

    def profiel(self) -> Beslisprofiel:
        return self._store.profiel()

    def analyseprofiel(self, ouder: Run | None) -> Beslisprofiel:
        if ouder is None:
            return self.profiel()
        waarden = _waarden(ouder.opgeloste_invoer)
        return Beslisprofiel(
            cast(Decimal, waarden["q"]),
            cast(Decimal | None, waarden.get("houdgrens")),
            cast(Decimal, waarden.get("verliesbudget")),
            cast(Decimal, waarden.get("concentratiegrens")),
        )

    def bewaar_profiel(self, profiel: Beslisprofiel) -> Beslisprofiel:
        for pad in NORMEN:
            waarde = getattr(profiel, pad)
            if pad == "houdgrens" and waarde is None:
                continue
            if waarde is None or not waarde.is_finite() or not 0 < waarde <= 1:
                raise ValueError(f"{pad} moet groter zijn dan 0 en hoogstens 1 zijn")
        if profiel.houdgrens is not None and profiel.houdgrens > profiel.q:
            raise ValueError("houdgrens mag niet hoger zijn dan q")
        return self._store.bewaar_profiel(profiel)

    def maak(  # noqa: PLR0913 — vervallen hoort bij de variant van `nieuwe_analyse`
        self,
        effect_id: UUID,
        snapshot: SnapshotInvoer,
        aannames: Document,
        ouder: Run | None,
        *,
        eerste_analyse_id: UUID | None = None,
        vervallen: tuple[str, ...] = (),
        profiel: Beslisprofiel | None = None,
    ) -> RunMade:
        if ouder is not None and ouder.effect_id != effect_id:
            raise ValueError("Een variant hoort bij het effect van de ouderrun")
        # Spec 34: de aanvulling uit het snapshot telt mee in de identiteit van de run.
        aannames, extra = _gevuld(aannames, snapshot, ouder)
        invoer, opgelost = los_op(aannames, snapshot, ouder or profiel or self.profiel())
        normen = alle_normen(_waarden(opgelost))
        identiteit: Document = {"aannames": aannames, "normen": normen}
        if ouder is not None:
            # Wat `nieuwe_analyse` liet vervallen, is net als de aanvulling door AIMM verklaard.
            gevuld = aangevuld(extra) + list(vervallen)
            _valideer_variant(ouder, snapshot.id, aannames, normen, gevuld)
            opgelost["oudernormen"] = alle_normen(_waarden(ouder.opgeloste_invoer))
            identiteit = variant_invoer(aannames, opgelost)
        uitvoer = bereken_run(invoer, opgelost)
        if snapshot.tekorten:
            uitleg = invoerantwoorden(snapshot, aannames.get("ontbrekende_invoer"))
            _invoergevolgen(uitleg, opgelost, uitvoer)
            opgelost["invoerverantwoording"] = uitleg
        run = Run(
            id=uuid4(),
            effect_id=effect_id,
            snapshot_id=snapshot.id,
            ouder_id=None if ouder is None else ouder.id,
            aannames=aannames,
            opgeloste_invoer=opgelost,
            uitvoer=uitvoer,
            calculation_version=CALCULATION_VERSION,
            contractversie=CONTRACTVERSIE,
            invoerhash=sha256(json_tekst(identiteit).encode()).hexdigest(),
            tijdstip=datetime.now(UTC),
            eerste_analyse_id=eerste_analyse_id,
            notering=snapshot.notering,
        )
        if snapshot.bron is not None:
            run = replace(run, presentatie=presentatie(run, snapshot.bron, ouder))
        return self._store.add(run)

    def nieuwe_analyse(  # noqa: PLR0913 — kansen, normen en reden horen bij elkaar
        self,
        effect_id: UUID,
        snapshot: SnapshotInvoer,
        ouder: Run,
        *,
        kansen: Mapping[str, Decimal] | None = None,
        normen: Mapping[str, Decimal | None] | None = None,
        reden: str | None = None,
    ) -> RunMade:
        """Een variant van de ouder op dit snapshot via `maak`; zie `snapshotvariant`. Eigen
        kansen of normen vragen een reden (spec 36, zie `uitgangspunten`)."""
        aannames = snapshotvariant(ouder, snapshot)
        if kansen is not None or normen:
            if reden is None or not reden.strip():
                raise ValueError("reden: eigen kansen of normen vragen een reden")
            uitgangspunten(aannames, ouder, kansen, normen or {}, reden.strip())
        # Beslissende lacunes horen bij hun snapshot; die van AIMM vult `los_op` per run.
        vervallen = []
        if snapshot.id != ouder.snapshot_id and "beslissende_lacunes" in aannames:
            del aannames["beslissende_lacunes"]
            vervallen.append("beslissende_lacunes")
        # Een kasbrugverklaring hoort bij haar berekening, zoals bij een herziening.
        if "kasbrugafwijking" in aannames and not _zelfde_kasbrug(ouder, snapshot, aannames):
            del aannames["kasbrugafwijking"]
            vervallen.append("kasbrugafwijking")
        return self.maak(effect_id, snapshot, aannames, ouder, vervallen=tuple(vervallen))

    def toon(self, run_id: UUID) -> Run:
        run = self._store.get(run_id)
        if run is None:
            raise ValueError(f"Run {run_id} bestaat niet")
        return run

    def voor_effect(self, effect_id: UUID) -> tuple[Run, ...]:
        return self._store.voor_effect(effect_id)

    def laatste_id(self, effect_id: UUID) -> UUID | None:
        return self._store.laatste_id(effect_id)

    def herhaal(self, run_id: UUID) -> tuple[Verschil, ...]:
        run = self.toon(run_id)
        if run.calculation_version != CALCULATION_VERSION or run.contractversie != CONTRACTVERSIE:
            raise ValueError(
                f"Opgeslagen rekenversie {run.calculation_version} en contractversie "
                f"{run.contractversie}; huidige rekenversie {CALCULATION_VERSION} "
                f"en contractversie {CONTRACTVERSIE}"
            )
        waarden = _waarden(run.opgeloste_invoer)
        invoer = rekeninvoer({pad: waarde for pad, waarde in waarden.items() if pad != "houdgrens"})
        scenarios = run.uitvoer.get("scenarios")
        oude_uitvoer = (
            isinstance(scenarios, list)
            and bool(scenarios)
            and all(isinstance(s, dict) and "eindmultiple" not in s for s in scenarios)
        )
        historie = run.uitvoer.get("historie")
        uitvoer = bereken_run(
            invoer,
            run.opgeloste_invoer,
            rekenversie=run.calculation_version,
            met_eindmultiple=not oude_uitvoer,
            met_kwaliteit=not isinstance(historie, dict) or "cyclus" in historie,
        )
        return tuple(_uitvoerverschillen(run.uitvoer, uitvoer))

    def delete_dossier(self, effect_id: UUID) -> None:
        self._store.delete_dossier(effect_id)

    def delete_runs(self, effect_id: UUID, run_ids: tuple[UUID, ...]) -> None:
        """Wis deze runs van het effect; hun adviezen moeten al gewist zijn. Een overgebleven
        variant of advies geeft RunInGebruikError en draait de transactie terug."""
        self._store.delete_runs(effect_id, run_ids)
