"""Data Mapper voor onveranderlijke rijen in analytics.runs."""

from typing import Any
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import RowMapping, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from aimm.analytics.run_contracts import (
    Beslisprofiel,
    Presentatie,
    Run,
    RunBronOntbreektError,
    RunInGebruikError,
    RunMade,
    Volggegevens,
)
from aimm.analytics.runs import NORMEN, json_tekst, json_waarde, lees_document, variant_invoer
from aimm.run_document import Document, Json, _lijst, _object

# Bewaar de herkomst naast de opgeloste invoer, buiten het reken- en rapportcontract.
_VOLG = TypeAdapter(Volggegevens)
_PRESENTATIE = TypeAdapter(Presentatie)
_NOTERING = TypeAdapter(tuple[str, str, str] | None)
_EERSTE_ANALYSE = "_eerste_analyse_id"

_KOLOMMEN = """
    id, security_id, snapshot_id, parent_id, assumptions::text, resolved_input::text,
    output::text, calculation_version, contract_version, input_hash, recorded_at
"""
_LEES = text(f"SELECT {_KOLOMMEN} FROM analytics.runs WHERE id = :id")  # noqa: S608
_PER_EFFECT = text(f"""
    SELECT {_KOLOMMEN} FROM analytics.runs
    WHERE security_id = :effect ORDER BY recorded_at DESC, id DESC
""")  # noqa: S608
_ZOEK = text(f"""
    SELECT {_KOLOMMEN} FROM analytics.runs
    WHERE security_id = :effect AND snapshot_id = :snapshot
        AND parent_id IS NOT DISTINCT FROM :ouder
        AND calculation_version = :rekenversie AND contract_version = :contractversie
        AND input_hash = :hash
""")  # noqa: S608
_ZOEK_VARIANT = text(f"""
    SELECT {_KOLOMMEN} FROM analytics.runs
    WHERE security_id = :effect AND snapshot_id = :snapshot AND parent_id = :ouder
        AND calculation_version = :rekenversie AND contract_version = :contractversie
        AND assumptions - CAST(:normvelden AS text[]) = CAST(:aannames AS jsonb)
    ORDER BY recorded_at, id
""")  # noqa: S608
_VOEG_TOE = text("""
    INSERT INTO analytics.runs (
        id, security_id, snapshot_id, parent_id, assumptions, resolved_input, output,
        calculation_version, contract_version, input_hash, recorded_at
    ) VALUES (
        :id, :effect, :snapshot, :ouder, CAST(:aannames AS jsonb), CAST(:invoer AS jsonb),
        CAST(:uitvoer AS jsonb), :rekenversie, :contractversie, :hash, :tijdstip
    )
    ON CONFLICT (security_id, snapshot_id, parent_id, calculation_version, contract_version,
                 input_hash)
    DO NOTHING RETURNING id
""")


def _historie(invoer: Document) -> list[Json]:
    extra = invoer.get("aanvullend")
    jaren = extra.get("historie") if isinstance(extra, dict) else None
    return jaren if isinstance(jaren, list) else []


def _jaarfeit(jaar: Json, begrip: str) -> Document:
    """De opgeslagen boekjaarwaarde in dezelfde JSON-vorm als een los Feit."""
    rij = _object(jaar, "historie[]")
    herkomst = _object(_object(rij["herkomst"], "herkomst")[begrip], begrip)
    bronnen: list[Json] = []
    for item in _lijst(herkomst["bronnen"], "bronnen"):
        bron = _object(item, "bronnen[]")
        bronnen.append(
            {
                "source": bron["bron"],
                "origin": bron["oorsprong"],
                "source_path": bron["vindplaats"],
                "on_date": bron["datum"] or rij["einde"],
            }
        )
    return {
        "concept": begrip,
        "period": {
            "kind": "boekjaar",
            "label": rij["jaar"],
            "start": rij["begin"],
            "end": rij["einde"],
        },
        "on_date": None,
        "value": str(_object(rij["waarden"], "waarden")[begrip]),
        "currency": herkomst["valuta"],
        "sources": bronnen,
        "afleiding": herkomst.get("regel") if herkomst["oorsprong"] == "afgeleid" else None,
    }


def volgdocument(beeld: Volggegevens, invoer: Document) -> Document:
    """Dezelfde opslag voor nieuwe analyses en de eenmalige historische aanvulling."""
    if isinstance(beeld, Presentatie):
        data = _PRESENTATIE.dump_python(beeld, mode="json")
        # De open JSON-velden houden getallen als Decimal, ook na teruglezen.
        data["kans_onder_eis"] = beeld.kans_onder_eis
        data["effect"] = json_waarde(beeld.effect)
    else:
        data = _VOLG.dump_python(beeld, mode="json")
    if beeld.bronnen:
        jaren = _historie(invoer)
        feiten = data["bronnen"]["feiten"]
        for i, feit in enumerate(beeld.bronnen.feiten):
            if feit.period is None or feit.period.kind != "boekjaar":
                continue
            for j, jaar in enumerate(jaren):
                if not isinstance(jaar, dict) or jaar.get("jaar") != feit.period.label:
                    continue
                try:
                    bestaand = _jaarfeit(jaar, feit.concept)
                except KeyError, ValueError:
                    # Oudere uitvoer mist soms de herkomst of een deel van de periode.
                    continue
                if bestaand == feiten[i]:
                    feiten[i] = {"historie": j, "concept": feit.concept}
                    break
    return _object(data, "volggegevens")


def _lees_beeld(beeld: Json, invoer: Document) -> Json:
    if isinstance(beeld, dict) and isinstance(bronnen := beeld.get("bronnen"), dict):
        jaren = _historie(invoer)
        feiten = _lijst(bronnen["feiten"], "feiten")
        for i, feit in enumerate(feiten):
            if isinstance(feit, dict) and isinstance(j := feit.get("historie"), int):
                if not 0 <= j < len(jaren):
                    raise ValueError("Boekjaar ontbreekt in opgeslagen analyse")
                feiten[i] = _jaarfeit(jaren[j], str(feit["concept"]))
    return beeld


def _run(rij: RowMapping) -> Run:
    opgelost = lees_document(rij["resolved_input"])
    eerste_analyse = opgelost.pop(_EERSTE_ANALYSE, None)
    beeld = _lees_beeld(opgelost.pop("_presentatie", None), opgelost)
    oud = _lees_beeld(opgelost.pop("_volggegevens", None), opgelost)
    return Run(
        historische_volggegevens=_VOLG.validate_python(oud) if oud is not None else None,
        notering=_NOTERING.validate_python(opgelost.pop("_notering", None)),
        presentatie=_PRESENTATIE.validate_python(beeld) if beeld is not None else None,
        id=rij["id"],
        effect_id=rij["security_id"],
        snapshot_id=rij["snapshot_id"],
        ouder_id=rij["parent_id"],
        aannames=lees_document(rij["assumptions"]),
        opgeloste_invoer=opgelost,
        uitvoer=lees_document(rij["output"]),
        calculation_version=rij["calculation_version"],
        contractversie=rij["contract_version"],
        invoerhash=rij["input_hash"],
        tijdstip=rij["recorded_at"],
        eerste_analyse_id=UUID(eerste_analyse) if isinstance(eerste_analyse, str) else None,
    )


class PostgresRunStore:
    def __init__(self, session: Session) -> None:
        self._session = session

    def profiel(self) -> Beslisprofiel:
        rij = self._session.execute(
            text(
                "SELECT q, houdgrens, verliesbudget, concentratiegrens FROM analytics.beslisprofiel"
            )
        ).one()
        return Beslisprofiel(*rij)

    def bewaar_profiel(self, profiel: Beslisprofiel) -> Beslisprofiel:
        rij = self._session.execute(
            text("""
                UPDATE analytics.beslisprofiel
                SET q = :q, houdgrens = :houdgrens, verliesbudget = :verliesbudget,
                    concentratiegrens = :concentratiegrens
                WHERE singleton
                RETURNING q, houdgrens, verliesbudget, concentratiegrens
            """),
            {
                "q": profiel.q,
                "houdgrens": profiel.houdgrens,
                "verliesbudget": profiel.verliesbudget,
                "concentratiegrens": profiel.concentratiegrens,
            },
        ).one()
        return Beslisprofiel(*rij)

    def get(self, run_id: UUID) -> Run | None:
        rij = self._session.execute(_LEES, {"id": run_id}).mappings().one_or_none()
        return None if rij is None else _run(rij)

    def voor_effect(self, effect_id: UUID) -> tuple[Run, ...]:
        return tuple(
            _run(rij)
            for rij in self._session.execute(_PER_EFFECT, {"effect": effect_id}).mappings()
        )

    def laatste_id(self, effect_id: UUID) -> UUID | None:
        return self._session.execute(
            text("""
                SELECT id FROM analytics.runs WHERE security_id = :effect
                ORDER BY recorded_at DESC, id DESC LIMIT 1
            """),
            {"effect": effect_id},
        ).scalar_one_or_none()

    def add(self, run: Run) -> RunMade:
        invoer = run.opgeloste_invoer
        if run.presentatie is not None:
            beeld = volgdocument(run.presentatie, invoer)
            invoer = {**invoer, "_presentatie": beeld}
        if run.notering is not None:
            invoer = {**invoer, "_notering": list(run.notering)}
        if run.eerste_analyse_id is not None:
            invoer = {**invoer, _EERSTE_ANALYSE: str(run.eerste_analyse_id)}
        identiteit: dict[str, Any] = {
            "effect": run.effect_id,
            "snapshot": run.snapshot_id,
            "ouder": run.ouder_id,
            "rekenversie": run.calculation_version,
            "contractversie": run.contractversie,
            "hash": run.invoerhash,
        }
        if run.ouder_id is not None:
            # Ook een variant onder een vroegere hash kan dezelfde vastgelegde invoer hebben.
            vergelijk = variant_invoer(run.aannames, run.opgeloste_invoer)
            kandidaten = self._session.execute(
                _ZOEK_VARIANT,
                {
                    **identiteit,
                    "normvelden": list(NORMEN),
                    "aannames": json_tekst(vergelijk["aannames"]),
                },
            ).mappings()
            for rij in kandidaten:
                kandidaat = _run(rij)
                if variant_invoer(kandidaat.aannames, kandidaat.opgeloste_invoer) == vergelijk:
                    return RunMade(kandidaat, created=False)
        while True:
            try:
                toegevoegd = self._session.execute(
                    _VOEG_TOE,
                    {
                        **identiteit,
                        "id": run.id,
                        "aannames": json_tekst(run.aannames),
                        "invoer": json_tekst(invoer, behoud_schaal=True),
                        "uitvoer": json_tekst(run.uitvoer),
                        "tijdstip": run.tijdstip,
                    },
                ).scalar_one_or_none()
            except IntegrityError as error:
                # Snapshot of ouder is na het lezen gewist (migratie 0031); de sleutel naar het
                # effect is uitgesteld en faalt hier niet.
                if _constraint(error) in {"run_snapshot", "runs_parent_id_fkey"}:
                    raise RunBronOntbreektError(
                        "Snapshot of ouderanalyse bestaat niet meer"
                    ) from None
                raise
            if toegevoegd is not None:
                return RunMade(run, created=True)
            # Een gelijktijdige INSERT kan gewonnen hebben; dit statement ziet haar commit.
            bestaand = self._session.execute(_ZOEK, identiteit).mappings().one_or_none()
            if bestaand is not None:
                return RunMade(_run(bestaand), created=False)
            # De gelijke run is na de INSERT gewist, met haar snapshot of ouder of alleen
            # zelf; een nieuwe INSERT laat de sleutels naar snapshot en ouder beslissen.

    def delete_dossier(self, effect_id: UUID) -> None:
        self._session.execute(
            text("SELECT analytics.delete_dossier(:effect)"), {"effect": effect_id}
        )

    def delete_runs(self, effect_id: UUID, run_ids: tuple[UUID, ...]) -> None:
        try:
            self._session.execute(
                text("SELECT analytics.delete_runs(:effect, :runs)"),
                {"effect": effect_id, "runs": list(run_ids)},
            )
        except IntegrityError as error:
            if _constraint(error) in {"runs_parent_id_fkey", "recommendation_run", "decision_run"}:
                raise RunInGebruikError(
                    "Een te wissen analyse kreeg intussen een vervolg"
                ) from None
            raise


def _constraint(error: IntegrityError) -> str | None:
    return getattr(getattr(error.orig, "diag", None), "constraint_name", None)
