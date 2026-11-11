"""Zoeken in de uitgelezen tekst van documenten (F2.8 zoeken) tegen PostgreSQL, zonder netwerk.

Tekstbestanden als fixture; de TestClient draait de extractie na het antwoord. Risico's: een
treffer over de dossiergrens of uit een onvoltooide extractie, oude tekst na een nieuwe
extractie, een stille tekengrens op de verkeerde plek, documenttekst die als markering in de
browser komt, een zoekterm die tot een 500 leidt, en een zoekpad dat iets wijzigt of het
netwerk opgaat.
"""

import socket
import string
import urllib.request
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, NoReturn
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from test_security_identity import AHOLD, ASML
from test_waarneming_integration import _HEADERS, _client, _scalar, _security

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.contracts import ExtractedText

pytestmark = pytest.mark.integration

_NOW = datetime(2026, 11, 11, 12, tzinfo=UTC)
_REPORT = (
    b"Income taxes were lower this year.\n\n"
    b"De belasting over de winst steeg.\n\n"
    b"Income before income taxes rose to 2.9 billion.\n\n"
    b"Income and taxes are separate items.\n\n"
    b"Letterlijk <b>x</b> in de opmaakproef.\n"
)


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    yield runtime
    runtime.dispose()


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    return _client(runtime)


def _add(client: TestClient, security_id: UUID, content: bytes, filename: str = "bron.txt") -> str:
    response = client.post(
        f"/api/v1/securities/{security_id}/documents",
        params={"filename": filename, "source_type": "jaarverslag"},
        content=content,
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def _search(client: TestClient, security_id: UUID, term: str) -> dict[str, Any]:
    response = client.get(
        f"/api/v1/securities/{security_id}/passages", params={"q": term}, headers=_HEADERS
    )
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def _found(client: TestClient, security_id: UUID, term: str) -> list[tuple[str, int]]:
    return [
        (hit["document_id"], hit["position"]) for hit in _search(client, security_id, term)["hits"]
    ]


def _fragment(hit: dict[str, Any]) -> str:
    return "".join(part["text"] for part in hit["fragment"])


def _marked(hit: dict[str, Any]) -> list[str]:
    return [part["text"] for part in hit["fragment"] if part["hit"]]


def test_woorden_stammen_en_woordgroepen_vinden_de_juiste_passage(
    runtime: Runtime, client: TestClient
) -> None:
    ahold = _security(runtime)
    document = _add(client, ahold, _REPORT)

    assert (document, 1) in _found(client, ahold, "tax")
    assert _found(client, ahold, "belastingen") == [(document, 2)]
    phrase = _search(client, ahold, '"income before income taxes"')
    assert [(hit["document_id"], hit["position"]) for hit in phrase["hits"]] == [(document, 3)]
    assert phrase["truncated"] is False
    for term in ("tax", "belastingen", '"income before income taxes"'):
        for hit in _search(client, ahold, term)["hits"]:
            assert _marked(hit), (term, hit)
    hit = phrase["hits"][0]
    assert _fragment(hit).startswith("Income before income taxes rose to 2.9 billion")
    assert {k: hit[k] for k in ("filename", "media_type", "withdrawn_at")} == {
        "filename": "bron.txt",
        "media_type": "text/plain",
        "withdrawn_at": None,
    }
    assert len(hit["sha256"]) == 64


def test_uitsluiten_geldt_voor_beide_taalvormen_van_het_woord(
    runtime: Runtime, client: TestClient
) -> None:
    # "belastingen" is Engels `belastingen` en Nederlands `belast`; "before" is alleen in het
    # Engels een stopwoord. Een uitsluiting telt in elke taal waarin het woord iets betekent.
    ahold = _security(runtime)
    document = _add(
        client, ahold, b"Income taxes en belasting.\n\nIncome taxes before.\n\nIncome taxes.\n"
    )

    assert _found(client, ahold, "belastingen") == [(document, 1)]
    assert sorted(_found(client, ahold, "-belastingen")) == [(document, 2), (document, 3)]
    assert sorted(_found(client, ahold, "tax -belastingen")) == [(document, 2), (document, 3)]
    assert _found(client, ahold, "tax -before -belastingen") == [(document, 3)]
    assert _found(client, ahold, "tax -taxes") == []


def test_een_stopwoord_van_een_taal_blijft_een_zoekwoord(
    runtime: Runtime, client: TestClient
) -> None:
    # "before" is alleen in het Engels een stopwoord, "die" en "de" alleen in het Nederlands.
    # Zo'n woord telt als zoekwoord, ook in een OF, een EN en een uitsluiting.
    ahold = _security(runtime)
    document = _add(
        client,
        ahold,
        b"Income before depreciation.\n\nIncome taxes.\n\nDe winst.\n\nBefore the die.\n",
    )

    assert _found(client, ahold, "before") == [(document, 1), (document, 4)]
    assert sorted(_found(client, ahold, "before OR tax")) == [(document, i) for i in (1, 2, 4)]
    assert sorted(_found(client, ahold, "de OR before")) == [(document, i) for i in (1, 3, 4)]
    assert _found(client, ahold, "before tax") == []
    assert _found(client, ahold, "income -before") == [(document, 2)]
    # De zoekterm deelt een URL anders op dan de tekstparser; die delen zijn geen stopwoord.
    assert _found(client, ahold, "tax https://example.com/report.pdf") == []
    (hit,) = _search(client, ahold, "before die")["hits"]
    assert hit["position"] == 4
    assert _marked(hit)


def test_een_woordgroep_loopt_niet_over_de_grens_tussen_de_talen(
    runtime: Runtime, client: TestClient
) -> None:
    # Samengevoegd met `||` volgt de Nederlandse vorm van "Income" op de laatste Engelse vorm
    # "tax", in een lange passage ook na een tussenruimte (posities boven 16.383 vallen samen).
    # In passage 3 staat "tax" op positie 16.382 en vallen "other" en "income" samen op 16.383.
    ahold = _security(runtime)
    long = "Income " + "net loss " * 8190 + "tax."
    assert len(long) == 73_721
    capped = "net loss " * 8190 + "net tax other income."
    content = "\n\n".join(("Income taxes.", long, capped, "Tax income rose."))
    document = _add(client, ahold, content.encode("ascii"))

    assert _found(client, ahold, '"tax income"') == [(document, 4)]
    assert _found(client, ahold, '"income taxes"') == [(document, 1)]
    assert sorted(_found(client, ahold, '"net loss"')) == [(document, 2), (document, 3)]


def test_documenttekst_met_tags_blijft_tekst(runtime: Runtime, client: TestClient) -> None:
    ahold = _security(runtime)
    _add(client, ahold, _REPORT)

    (hit,) = _search(client, ahold, "opmaakproef")["hits"]

    assert _fragment(hit).startswith("Letterlijk <b>x</b> in de opmaakproef")
    assert _marked(hit) == ["opmaakproef"]


def test_twee_documenten_met_dezelfde_naam_geven_elk_een_eigen_treffer(
    runtime: Runtime, client: TestClient
) -> None:
    ahold = _security(runtime)
    first = _add(client, ahold, b"De dossierzin staat hier.\n\nEerste versie.\n", "verslag.txt")
    second = _add(client, ahold, b"De dossierzin staat hier.\n\nTweede versie.\n", "verslag.txt")

    hits = _search(client, ahold, "dossierzin")["hits"]

    assert [hit["document_id"] for hit in hits] == [second, first]  # nieuwste eerst
    assert len({hit["sha256"] for hit in hits}) == 2
    listed = client.get(f"/api/v1/securities/{ahold}/documents", headers=_HEADERS).json()
    added = {document["id"]: document["added_at"] for document in listed}
    assert [hit["added_at"] for hit in hits] == [added[second], added[first]]


def test_alleen_gereed_bij_dit_effect_telt_en_ingetrokken_wel(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    ahold = _security(runtime)
    asml = _security(runtime, ASML)
    busy = _add(client, ahold, b"Het woord bezigwoord.\n")
    failed = _add(client, ahold, b"Het woord faalwoord.\n")
    withdrawn = _add(client, ahold, b"Het woord intrekwoord.\n")
    assert _found(client, ahold, "bezigwoord") == [(busy, 1)]
    assert _found(client, ahold, "faalwoord") == [(failed, 1)]

    use_cases.start_extraction(runtime.evidence, ahold, UUID(busy), _NOW)
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:  # de passages blijven staan; alleen de status telt
            connection.execute(
                text(
                    "UPDATE evidence.document_extractions SET status = 'mislukt', "
                    "reason = 'proef' WHERE document_id = :id"
                ),
                {"id": failed},
            )
    finally:
        engine.dispose()
    with runtime.evidence() as evidence:
        evidence.withdraw_document(ahold, UUID(withdrawn))

    assert _found(client, ahold, "bezigwoord") == []
    assert _found(client, ahold, "faalwoord") == []
    (hit,) = _search(client, ahold, "intrekwoord")["hits"]
    assert (hit["document_id"], hit["withdrawn_at"] is not None) == (withdrawn, True)
    assert _found(client, asml, "intrekwoord") == []


def test_een_nieuwe_extractie_vervangt_de_doorzoekbare_tekst(
    runtime: Runtime, client: TestClient
) -> None:
    ahold = _security(runtime)
    document = UUID(_add(client, ahold, b"De oudeterm staat hier.\n"))

    started = use_cases.start_extraction(runtime.evidence, ahold, document, _NOW)
    with runtime.evidence() as evidence:
        evidence.record_extraction(
            document, started.run_id, ExtractedText("aimm-tekst", "1", ("De nieuweterm.",)), _NOW
        )

    assert _found(client, ahold, "oudeterm") == []
    assert _found(client, ahold, "nieuweterm") == [(str(document), 1)]


def _word(number: int) -> str:
    """Een uniek woord van hoogstens 16 letters, beginnend met q."""
    letters = ""
    while True:
        number, rest = divmod(number, 26)
        letters += string.ascii_lowercase[rest]
        if number == 0:
            return "q" + letters


def _boundary_passage() -> str:
    """2 MiB ASCII zonder lege regels; `grensvoor` eindigt op teken 100.000 en `grensna`
    begint op teken 100.002."""
    words, length, number = [], 0, 0
    while 99_991 - length > 17:
        words.append(_word(number) + " ")
        length += len(words[-1])
        number += 1
    words.append("x" * (99_991 - length - 1) + " ")
    head = "".join(words) + "grensvoor grensna "
    tail = []
    length = len(head)
    while length < 2 * 1024 * 1024:
        tail.append(_word(number) + " ")
        length += len(tail[-1])
        number += 1
    content = (head + "".join(tail))[: 2 * 1024 * 1024 - 1] + "z"
    assert content.index("grensvoor") + len("grensvoor") == 100_000
    assert content.index("grensna") + 1 == 100_002
    assert number >= 100_000
    return content


def test_alleen_de_eerste_100000_tekens_zijn_doorzoekbaar(
    runtime: Runtime, client: TestClient
) -> None:
    ahold = _security(runtime)
    content = _boundary_passage()
    document = _add(client, ahold, content.encode("ascii"))

    listed = client.get(f"/api/v1/securities/{ahold}/documents", headers=_HEADERS).json()
    assert listed[0]["extraction"]["status"] == "gereed"
    passage = client.get(
        f"/api/v1/securities/{ahold}/documents/{document}/passages/1", headers=_HEADERS
    )
    assert passage.json()["text"] == content
    assert _found(client, ahold, "grensvoor") == [(document, 1)]
    assert _found(client, ahold, "grensna") == []


def test_meer_dan_50_treffers_geeft_er_50_met_truncated(
    runtime: Runtime, client: TestClient
) -> None:
    ahold = _security(runtime)
    _add(client, ahold, b"\n\n".join(b"Dividend in passage %d." % n for n in range(1, 53)))

    found = _search(client, ahold, "dividend")

    assert (len(found["hits"]), found["truncated"]) == (50, True)
    assert [hit["position"] for hit in found["hits"]] == list(range(1, 51))


@pytest.mark.parametrize("term", ["", "   ", "a" * 201, "a\x00b"])
def test_een_ongeldige_zoekterm_geeft_422_met_melding(
    runtime: Runtime, client: TestClient, term: str
) -> None:
    ahold = _security(runtime)

    response = client.get(
        f"/api/v1/securities/{ahold}/passages", params={"q": term}, headers=_HEADERS
    )

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


@pytest.mark.parametrize("term", ["is", '"', "-"])
def test_een_term_zonder_lexemen_geeft_nul_treffers(
    runtime: Runtime, client: TestClient, term: str
) -> None:
    ahold = _security(runtime)
    _add(client, ahold, b"Dit is een passage.\n")

    assert _search(client, ahold, term) == {"hits": [], "truncated": False}


def test_toegang_onbekend_effect_en_geen_netwerk_of_wijziging(
    runtime: Runtime, client: TestClient, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    ahold = _security(runtime, AHOLD)
    _add(client, ahold, _REPORT)
    path = f"/api/v1/securities/{ahold}/passages"
    stored = (
        "SELECT md5(string_agg(document_id::text || position || text, '|' "
        "ORDER BY document_id, position)) FROM evidence.document_passages"
    )
    before = _scalar(test_database_url, stored)
    calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        calls.append(args)
        raise OSError("netwerk geblokkeerd")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)

    assert client.get(path, params={"q": "tax"}).status_code == 401
    unknown = client.get(
        f"/api/v1/securities/{uuid4()}/passages", params={"q": "tax"}, headers=_HEADERS
    )
    assert unknown.status_code == 404
    assert _found(client, ahold, "tax")
    assert calls == []
    assert _scalar(test_database_url, stored) == before
