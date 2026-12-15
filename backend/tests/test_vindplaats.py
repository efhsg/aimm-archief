"""Vinden op tekst (documentketen 2b): een link opent de passage waarin de bewaarde tekst nu
staat, of geen passage. Risico: een link die stil naar andere tekst wijst."""

from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

from aimm.evidence.api import Evidence, find_quote
from aimm.evidence.contracts import DocumentPassage, SnapshotPassage, SnapshotSource
from aimm.normalization.api import SelectionDocuments
from aimm.normalization.api import find_quote as selection_quote

_PASSAGES = ("Extra vooraan", "€ million  2025\nNet sales   1,234", "Toelichting")


def test_een_verschoven_passage_wordt_gevonden_ongeacht_witruimte() -> None:
    assert find_quote("Net sales 1,234", 2, _PASSAGES[1], lambda: _PASSAGES) == 2
    assert find_quote("Net  sales 1,234", 1, _PASSAGES[0], lambda: _PASSAGES) == 2


def test_tekst_die_weg_is_of_dubbel_staat_geeft_geen_vindplaats() -> None:
    assert find_quote("Net sales 1,234", 2, "Anders", lambda: ("Extra", "Anders")) is None
    twice = ("Net sales 1,234", "Net sales 1,234")
    assert find_quote("Net sales 1,234", 3, None, lambda: twice) is None
    assert selection_quote("Net sales 1,234", 3, None, lambda: twice) is None


def test_snapshotpassage_volgt_verplaatste_tekst_en_vervalt_bij_verdwenen_tekst() -> None:
    """Documentketen 4b: de analyse krijgt de passage waar het snapshotcitaat nu staat."""
    doc, rev = uuid4(), uuid4()
    huidig = {(doc, 1): _PASSAGES[0], (doc, 2): "Ingevoegd", (doc, 3): _PASSAGES[1]}
    store = MagicMock()
    store.passage_texts.side_effect = lambda keys: {k: huidig[k] for k in keys if k in huidig}
    store.passages.return_value = tuple(huidig.values())
    effect = uuid4()
    document = MagicMock(
        security_id=effect, withdrawn_at=None, extraction=MagicMock(text_run_id=rev)
    )

    def bron(quote: str) -> SnapshotSource:
        return SnapshotSource(
            "document", "w", "bron.txt passage 2", Decimal(1), None, doc, 2, quote=quote
        )

    snapshot = MagicMock(
        passages=None, values=[MagicMock(sources=(bron("Net sales 1,234"), bron("Weg")))]
    )
    evidence = Evidence(store)
    documents = SelectionDocuments({doc: document}, {(doc, 2): huidig[doc, 2]}, store.passages)
    found = documents.citations(snapshot.values)[effect]
    assert found == (
        SnapshotPassage(DocumentPassage(doc, 3, _PASSAGES[1]), rev, ("Net sales 1,234",)),
    )

    # Een bewaarde revisie blijft op de oude positie, ook als de link nu elders uitkomt.
    original = SnapshotPassage(DocumentPassage(doc, 2, _PASSAGES[1]), uuid4(), ("Net sales 1,234",))
    store.reset_mock()
    snapshot.passages = {effect: (original,)}
    assert evidence.snapshot_passages(effect, snapshot) == (original,)
    assert evidence.snapshot_passages(uuid4(), snapshot) == ()
    store.passage_texts.assert_not_called()
    assert evidence.source_locations(snapshot)[doc, 2, "Net sales 1,234"] == 3
