"""analysebronnen

Revision ID: 0056
Revises: 0055
Create Date: 2026-12-15 23:19:45.658387
"""

import logging
from collections.abc import Sequence
from dataclasses import replace
from uuid import UUID

import sqlalchemy as sa
from alembic import op
from pydantic import TypeAdapter
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session

from aimm.analysebronnen import Adviescitaat
from aimm.analytics.adapters.postgres import volgdocument
from aimm.analytics.analyse import volggegevens
from aimm.analytics.runs import json_tekst
from aimm.application.analysis_decisions import adviescitaten
from aimm.application.bootstrap import dossier_in_sessie
from aimm.application.config import load_settings
from aimm.application.use_cases import Dossier
from aimm.equity_intelligence.contracts import DragendeAanname, Onderbouwingsregel
from aimm.evidence.adapters.files import LocalDocumentFiles
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.api import close_anchor
from aimm.evidence.contracts import AnalysisContext, DocumentActualiteit
from aimm.normalization.api import market_context
from aimm.securities.contracts import SecurityNotFoundError
from aimm.snapshot import recorded

revision: str = "0056"
down_revision: str | Sequence[str] | None = "0055"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


_log = logging.getLogger(__name__)
_citaten = TypeAdapter(dict[UUID, Adviescitaat])


def _aanvullen(session: Session, dossier: Dossier, run_id: UUID) -> None:
    run = dossier.analytics.toon(run_id)
    effect = dossier.securities.get_security(run.effect_id)
    snapshot = dossier.evidence.snapshot(effect.company_id, run.snapshot_id)
    if run.presentatie is None and snapshot.analysis is None:
        anchor = close_anchor(snapshot)
        if anchor and anchor.price_version is not None and anchor.on_date:
            delivery = UUID(anchor.origin)
            store = PostgresEvidenceStore(session)
            context = market_context(
                AnalysisContext(run.effect_id, DocumentActualiteit("onbekend"), {}),
                anchor.on_date,
                store.delivery_listing(delivery),
                store.facts(delivery, anchor.price_version).prices,
                ()
                if anchor.split_revision is None
                else store.facts(*anchor.split_revision).capital_actions,
            )
            snapshot = replace(snapshot, analysis=context)
    beeld = volggegevens(run, recorded(snapshot))
    if run.presentatie is None:
        if beeld.bereik and beeld.bereik.listing_id not in {n.id for n in effect.listings}:
            beeld = replace(
                beeld, bereik=None, bereik_reden="de historische notering is niet herleidbaar"
            )
        session.execute(
            sa.text("""
            UPDATE analytics.runs SET resolved_input=jsonb_set(
                resolved_input, '{_volggegevens}', CAST(:beeld AS jsonb))
            WHERE id=:id AND NOT resolved_input ? '_volggegevens'
        """),
            {
                "id": run_id,
                "beeld": json_tekst(volgdocument(beeld, run.opgeloste_invoer), behoud_schaal=True),
            },
        )
    else:
        session.execute(
            sa.text("""
            UPDATE analytics.runs SET resolved_input=jsonb_set(
                resolved_input, '{_presentatie,bronnen}', CAST(:beeld AS jsonb)->'bronnen')
            WHERE id=:id AND NOT (resolved_input->'_presentatie') ? 'bronnen'
        """),
            {
                "id": run_id,
                "beeld": json_tekst(volgdocument(beeld, run.opgeloste_invoer), behoud_schaal=True),
            },
        )
    for advies in dossier.equity_intelligence.recommendations(run_id):
        regels: tuple[Onderbouwingsregel | DragendeAanname, ...] = (
            *advies.onderbouwing,
            *(a for a in advies.dragende_aannames if isinstance(a, DragendeAanname)),
        )
        ids = {b.citaat_id for regel in regels for b in regel.bronnen}
        if not ids:
            continue
        bronnen = dossier.evidence.citations(tuple(ids))
        if ids - bronnen.keys():
            _log.warning("Ontbrekende historische citaten bij advies %s", advies.id)
        citaten = adviescitaten(run.effect_id, snapshot, bronnen.values())
        session.execute(
            sa.text("""
            UPDATE equity_intelligence.recommendations
            SET citaten=CAST(:citaten AS jsonb) WHERE id=:id AND citaten IS NULL
        """),
            {"id": advies.id, "citaten": _citaten.dump_json(citaten).decode()},
        )


def upgrade() -> None:
    op.add_column("recommendations", sa.Column("citaten", JSONB()), schema="equity_intelligence")
    with Session(bind=op.get_bind()) as session:
        dossier = dossier_in_sessie(session, LocalDocumentFiles(load_settings().documents_dir))
        for run_id in session.scalars(
            sa.text("SELECT id FROM analytics.runs WHERE calculation_version >= 5")
        ):
            try:
                _aanvullen(session, dossier, run_id)
            except (
                ValueError,
                KeyError,
                IndexError,
                TypeError,
                ArithmeticError,
                SecurityNotFoundError,
            ) as error:
                _log.warning(
                    "Historische analysebronnen onvolledig voor %s (%s)",
                    run_id,
                    type(error).__name__,
                )


def downgrade() -> None:
    raise NotImplementedError("0056 is alleen vooruit; herstel een passende back-up")
