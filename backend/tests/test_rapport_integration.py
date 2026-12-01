"""Rapportdownload van een analyse (R2, Resultaat 4) tegen PostgreSQL.

Risico's: een PDF zonder toegang of bij het verkeerde effect, een PDF bij een oudere
rekenversie of zonder onderbouwd advies, en een leespad dat schrijft of een webrequest doet.
"""

import json
import re
import shutil
import socket
import subprocess
from collections.abc import Callable
from dataclasses import replace
from datetime import date
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from pathlib import Path
from typing import Any, NoReturn
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from legacy_advies_fixture import vooraf_vullen_cli
from test_keuze_snapshot_integration import client, runtime
from test_rapport import vier_boekjaren
from test_runopslag_integration import Analyse, _aannames, _nieuwe_run, _rij, _snapshot, analyse
from test_security_delete_integration import _execute
from test_security_identity import ASML
from test_waarneming_integration import _HEADERS, _scalar, _security, _upload

from aimm.analytics.runs import lees_document
from aimm.application import rapport
from aimm.application.bootstrap import Runtime
from aimm.evidence.contracts import SnapshotValue

__all__ = ("analyse", "client", "runtime")

pytestmark = pytest.mark.integration

_ADVIES = {
    "uitkomst": "HOUDEN",
    "these": "Proef: aanhouden tot de marge herstelt.",
    "dragende_aannames": ["EBIT-marge 10%"],
    "tegenbewijs": "Een marge onder 8% ontkracht de these.",
    "auteur": "Integratieproef",
}


def _pdftotext(pdf: bytes, tmp_path: Path, modus: str) -> str:
    """De uitvoer van pdftotext (poppler, in de backendimage)."""
    pdftotext = shutil.which("pdftotext")
    if pdftotext is None:
        pytest.skip("pdftotext ontbreekt")
    pad = tmp_path / "rapport.pdf"
    pad.write_bytes(pdf)
    return subprocess.run(  # noqa: S603 — vaste opdracht op een eigen bestand
        [pdftotext, modus, str(pad), "-"], capture_output=True, check=True, text=True
    ).stdout


def _pdf_tekst(pdf: bytes, tmp_path: Path, modus: str = "-layout") -> list[str]:
    """De tekst per pagina."""
    return _pdftotext(pdf, tmp_path, modus).split("\f")[:-1]


def _overlap(pdf: bytes, tmp_path: Path) -> list[tuple[int, str, str]]:
    """Woorden waarvan de vakken elkaar meer dan een halve punt overlappen, per pagina."""
    vak = re.compile(r'<word xMin="(.+?)" yMin="(.+?)" xMax="(.+?)" yMax="(.+?)">(.*?)</word>')
    gevonden = []
    paginas = _pdftotext(pdf, tmp_path, "-bbox").split("<page ")[1:]
    assert len(paginas) == 6 and all(vak.search(p) for p in paginas)
    for nummer, pagina in enumerate(paginas, 1):
        woorden = [
            ((float(m[1]), float(m[2]), float(m[3]), float(m[4])), m[5])
            for m in vak.finditer(pagina)
        ]
        for i, ((links, boven, rechts, onder), woord) in enumerate(woorden):
            for (links2, boven2, rechts2, onder2), woord2 in woorden[i + 1 :]:
                breed = min(rechts, rechts2) - max(links, links2)
                hoog = min(onder, onder2) - max(boven, boven2)
                if breed > 0.5 and hoog > 0.5:
                    gevonden.append((nummer, woord, woord2))
    return gevonden


_AHOLD = Path(__file__).parent / "fixtures/ahold-aannames.json"
_KOERSDAG = date(2026, 11, 20)
_ROLLEN = ("negatief", "bescheiden tegenvaller", "basis", "positief")
_DATUM = r"(?:\d{1,2} [a-z]{3} \d{4}|publicatiedatum onbekend)"
_TOT = "\N{EN DASH}"


def _buiten_afdrukgebied(pdf: bytes, tmp_path: Path) -> list[tuple[int, str]]:
    """Woorden buiten de marges van de handoff (25 pt links, rechts en boven; de voet tot het
    paginanummer), en op p. 5 buiten haar tekstkolom van 30 tot 565 pt."""
    vak = re.compile(r'<word xMin="(.+?)" yMin="(.+?)" xMax="(.+?)" yMax="(.+?)">(.*?)</word>')
    buiten = []
    for nummer, pagina in enumerate(_pdftotext(pdf, tmp_path, "-bbox").split("<page ")[1:], 1):
        links, rechts = (29.9, 565.1) if nummer == 5 else (25.0, 570.3)
        for m in vak.finditer(pagina):
            x_min, y_min, x_max, y_max = (float(m[i]) for i in range(1, 5))
            if x_min < links or x_max > rechts or y_min < 25 or y_max > 838:
                buiten.append((nummer, m[5]))
    return buiten


def _bronnen_p5(p5: str) -> dict[int, tuple[str, str, str]]:
    """Per bronmarkering op p. 5 herkomst, vindplaats en datum: een Evidence-herkomst als
    eigen regel ('F [n] ESEF · <filing> · <datum of bereik>'), het aannamebestand als één
    alinea met per markering haar vindplaats."""
    lijst = p5.split("Bronnen en vindplaatsen", 1)[1].split(" Begrippen ", 1)[0]
    gevonden = {
        int(n): (f"{soort} · {oorsprong}", "", datum)
        for n, soort, oorsprong, datum in re.findall(
            rf"F \[(\d+)\] (ESEF|EODHD|Document) · (\S+) · ({_DATUM}(?:{_TOT}{_DATUM})?)", lijst
        )
    }
    kop = lijst.split(" F Aannamebestand · ", 1)[1]
    oorsprong, _, delen = kop.partition(": ")
    for deel in delen.split(" | "):
        los = re.fullmatch(rf"\[(\d+)\] (.+) · ({_DATUM})", deel)
        if los is not None:
            gevonden[int(los[1])] = (f"Aannamebestand · {oorsprong}", los[2], los[3])
            continue
        samen = re.fullmatch(rf"({_DATUM}): (\[\d+\] .+)", deel)
        assert samen is not None, deel
        for nummer, eigen in re.findall(r"\[(\d+)\] (.+?)(?=; \[\d+\] |$)", samen[2]):
            gevonden[int(nummer)] = (f"Aannamebestand · {oorsprong}", eigen, samen[1])
    return gevonden


def _ahold_v5(basis: dict[str, Any], irr: Decimal, scenarios: list[Any]) -> dict[str, Any]:
    """De Ahold-aannames met de proefinvoer van het acceptatiescript: uitkeringen, een koopnorm
    net onder de centrale IRR, drie gevoeligheden (hogere koopnorm, financieringsblokkade,
    lagere verkoopwaardering) en een waarderingsbasis."""
    q = irr.quantize(Decimal(".001"), ROUND_FLOOR) - Decimal(".001")
    hoog = irr.quantize(Decimal(".001"), ROUND_CEILING) + Decimal(".01")
    reden = "Proefinvoer acceptatie R1-herstel."
    bron = {
        "periode": "2026",
        "bron": ["Proefinvoer acceptatie R1-herstel"],
        "grondslag": "aangekondigd",
        "valuta": "EUR",
        "peildatum": _KOERSDAG.isoformat(),
    }
    for scenario in scenarios:
        scenario["verkoopaanname"] = {
            "naam": "Lagere verkoopwaardering",
            "bedrag_per_aandeel": "27.66",
        }
    blokkade = {"beslissende_lacunes": ["Financiering van de Tesco-overname niet vastgesteld."]}
    return basis | {
        "q": {"waarde": str(q), "reden": reden + " Koopnorm net onder de centrale IRR."},
        "houdgrens": {"waarde": str(q / 2), "reden": reden},
        "uitkeringen": {
            "waarde": {
                "dividend": bron | {"bedrag": Decimal("1.17")},
                "inkoop": bron | {"bedrag": 1000},
                "uitgifte": bron
                | {
                    "transacties": [
                        {"soort": "aandelenbeloning", "aantal": Decimal("2.5"), "prijs": 30},
                        {"soort": "kasbeloning"},
                    ]
                },
                "beurswaarde": {
                    "bedrag": Decimal("34.58") * 900,
                    "valuta": "EUR",
                    "peildatum": _KOERSDAG.isoformat(),
                    "bron": ["Proefinvoer: P0 maal 900 mln aandelen"],
                },
            },
            "reden": reden,
        },
        "gevoeligheden": [
            {
                "waarde": {"naam": "Hogere koopnorm", "wijzigingen": {"q": str(hoog)}},
                "reden": reden + " Koopnorm boven de centrale IRR.",
            },
            {
                "waarde": {"naam": "Financiering Tesco-overname", "wijzigingen": blokkade},
                "reden": reden + " Ontbrekende financiering blokkeert de koopgrens.",
            },
            {
                "waarde": {
                    "naam": "Lagere verkoopwaardering",
                    "wijzigingen": {"scenarios": scenarios},
                },
                "reden": "Proefinvoer acceptatie R2: verkoop op H tegen 80% van P0.",
            },
        ],
        "waarderingsbasis": {
            "waarde": {
                "maatstaf_op_h": Decimal("2.6"),
                "netto_brug_op_h": dict.fromkeys(_ROLLEN, 0),
            },
            "reden": "Proefinvoer acceptatie R2: winst per aandeel op H; netto brug nul.",
        },
    }


def _ahold_proef_in_de_download(  # noqa: PLR0913, PLR0915, PLR0917 — één HTTP-proef
    client: TestClient,
    nieuwe_run: Callable[[dict[str, Any]], str],
    advies: Callable[..., None],
    effect: UUID,
    document: str,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """De proef van R5-F1 via HTTP: de Ahold-v5-aannames met P0 €34,58, vier boekjaren waarin
    ESEF en EODHD omzet en EBIT bevestigen, en een nieuwste advies met twee citaten. Zes
    pagina's (de vijf vaste en 'Welke bron eerst?') zonder overlap of tekst buiten het
    afdrukgebied; elke bronmarkering leidt op p. 5 naar haar herkomst en datum."""
    basis: dict[str, Any] = dict(lees_document(_AHOLD.read_text()))
    p0_reden = "Slotkoers AD.AS op Euronext Amsterdam, 20 november 2026"
    basis["p0"] = {"waarde": "34.58", "reden": p0_reden}
    basis["peildatum"] = {"jaar": 2026, "maand": 11, "dag": 20}
    basis["opening"]["aandelen"] = {"waarde": "880000000", "reden": "Proef: uitstaande aandelen"}
    centraal = nieuwe_run(basis)
    samenvatting = client.get(
        f"/api/v1/securities/{effect}/analyses/{centraal}", headers=_HEADERS
    ).json()["samenvatting"]
    assert Decimal(samenvatting["p0"]) == Decimal("34.58")
    scenarios = json.loads(
        str(
            _scalar(
                test_database_url,
                "SELECT (resolved_input->'waarden'->'scenarios')::text "  # noqa: S608
                f"FROM analytics.runs WHERE id = '{UUID(centraal)}'",
            )
        ),
        parse_float=Decimal,
    )
    run = nieuwe_run(_ahold_v5(basis, Decimal(samenvatting["irr"]["waarde"]), scenarios))
    advies(
        run,
        uitkomst="KOPEN",
        these="Proef: kopen; de modelzone is KOPEN.",
        onderbouwing={
            "kans": {
                "tekst": "Proef: de proefnotitie ondersteunt de omzet.",
                "bronnen": [{"document_id": document, "positie": 1}],
            }
        },
    )
    advies(
        run,
        these="Proef: houden; de publicatie van 24 november meldt aanhoudende prijsdruk.",
        onderbouwing={
            "risico": {
                "tekst": "Proef: prijsdruk in de VS houdt aan tot na de Tesco-integratie.",
                "bronnen": [
                    {"document_id": document, "positie": 1},
                    {"document_id": document, "positie": 2},
                ],
            }
        },
    )
    lees = rapport._lees  # alleen het snapshot krijgt de proefwaarden
    waarden = vier_boekjaren()

    def met_vier_boekjaren(*args: object) -> object:
        gelezen = lees(*args)  # type: ignore[arg-type]
        snapshot = replace(gelezen.snapshot, values=gelezen.snapshot.values + waarden)
        return replace(gelezen, snapshot=snapshot)

    monkeypatch.setattr(rapport, "_lees", met_vier_boekjaren)
    pad = f"/api/v1/securities/{effect}/analyses/{run}/rapport.pdf"
    respons = client.get(pad, headers=_HEADERS)
    monkeypatch.undo()
    assert respons.status_code == 200, respons.text
    paginas = [" ".join(p.split()) for p in _pdf_tekst(respons.content, tmp_path, "-raw")]
    # Slotpagina vanaf v9: de volledige herkomstreden van de omzet (226 tekens) blijft leesbaar.
    omzetreden = " ".join(basis["opening"]["omzet"]["reden"].split())
    assert len(omzetreden) == 226
    assert len(paginas) == 6, [p[:40] for p in paginas]
    assert paginas[-1].startswith("Welke bron eerst?") and omzetreden in paginas[-1], paginas[-1]
    assert _overlap(respons.content, tmp_path) == []
    assert _buiten_afdrukgebied(respons.content, tmp_path) == []
    assert "ADVIES · O Houden" in paginas[0], paginas[0]
    assert (
        "Modelzone KOPEN (M) · these (O): Proef: houden; de publicatie van 24 november meldt "
        "aanhoudende prijsdruk." in paginas[0]
    ), paginas[0]
    assert "slotkoers 20 nov 2026" in paginas[0] and " · advies " in paginas[0], paginas[0]
    _controleer_ahold_bronnen(
        _pdf_tekst(respons.content, tmp_path)[3], paginas[4], waarden, p0_reden
    )

    # Een geldige vindplaats die te veel regels vraagt, blijft een weigering op p. 5.
    eerste, *rest = waarden
    bron, *overige = eerste.sources
    lang = replace(
        bron, source="document", source_path="Jaarverslag.pdf p. 4" + " rapportonderdeel" * 400
    )
    waarden = (replace(eerste, sources=(lang, *overige)), *rest)
    with monkeypatch.context() as patch:
        patch.setattr(rapport, "_lees", met_vier_boekjaren)
        overloop = client.get(pad, headers=_HEADERS)
    assert overloop.status_code == 409 and b"%PDF" not in overloop.content
    assert overloop.json()["detail"].startswith("Het rapport past niet: Verantwoording:")

    # Rapport-lacunes: een volgtabel met meer zoneomslagen dan p. 2 kan dragen, weigert met
    # de paginanaam; p. 1 past nog.
    def met_omslagen(*args: object) -> object:
        gelezen = lees(*args)  # type: ignore[arg-type]
        uitvoer: dict[str, Any] = dict(gelezen.run.uitvoer)
        rijen = list(uitvoer["gevoeligheden"])
        omslag = next(r for r in rijen if r["naam"] == "Hogere koopnorm")
        uitvoer["gevoeligheden"] = rijen + [omslag] * 4
        return replace(gelezen, run=replace(gelezen.run, uitvoer=uitvoer))

    with monkeypatch.context() as patch:
        patch.setattr(rapport, "_lees", met_omslagen)
        volgtabel = client.get(pad, headers=_HEADERS)
    assert volgtabel.status_code == 409 and b"%PDF" not in volgtabel.content
    assert volgtabel.json()["detail"].startswith("Het rapport past niet: Prijs en kwaliteit:")


def _controleer_ahold_bronnen(
    p4: str, p5: str, waarden: tuple[SnapshotValue, ...], p0_reden: str
) -> None:
    # P. 4 in kolommen: boekjaar, bronnen van de omzet, bronnen van de EBIT. Elke markering
    # leidt op p. 5 naar haar herkomst (bronsoort en oorsprong, een UUID verkort) en de datum.
    verwacht = {
        (w.period.label, w.concept): {
            (
                "ESEF" if b.source == "esef" else "EODHD",
                b.origin[: 8 if b.source == "eodhd" else None],
            )
            for b in w.sources
        }
        for w in waarden
        if w.period is not None
    }
    getoond = _bronnen_p5(p5)
    rijen = re.findall(r"(?m)^\s*(20\d\d)\s{2,}((?:\[\d+\] ?)+)\s{2,}((?:\[\d+\] ?)+)$", p4)
    assert [jaar for jaar, _, _ in rijen] == ["2022", "2023", "2024", "2025"]
    snapshotbronnen = set()
    for jaar, omzet, ebit in rijen:
        for begrip, cel in (("netto_omzet", omzet), ("bedrijfsresultaat_ifrs", ebit)):
            herkomsten = set()
            for nummer in map(int, re.findall(r"\[(\d+)\]", cel)):
                herkomst, _, datum = getoond[nummer]
                soort, oorsprong = herkomst.split(" · ")
                bereik = f"31 dec {jaar}" if soort == "ESEF" else f"31 dec 2022{_TOT}31 dec 2025"
                assert datum == bereik
                herkomsten.add((soort, oorsprong))
                snapshotbronnen.add(nummer)
            assert herkomsten == verwacht[(jaar, begrip)]
    # De volledige bronset van de proef: vijf herkomsten uit het snapshot (vier filings en
    # één levering), drie bronnen uit het aannamebestand en beide citaten van het nieuwste
    # advies. Geen XBRL-concept of EODHD-veldpad.
    analist = {n: v for n, v in getoond.items() if v[0].startswith("Aannamebestand")}
    assert len(snapshotbronnen) == 5 and set(getoond) == snapshotbronnen | set(analist)
    assert sorted(analist.values()) == [
        ("Aannamebestand · analistinvoer bij de run", tekst, "publicatiedatum onbekend")
        for tekst in sorted(
            (p0_reden, "Proefinvoer acceptatie R1-herstel", "Proefinvoer: P0 maal 900 mln aandelen")
        )
    ]
    citaten = re.findall(
        r"O \[(\d+)\] bron\.txt · passage ([12]) · publicatiedatum onbekend · revisie \w{8}",
        p5,
    )
    assert sorted(positie for _, positie in citaten) == ["1", "2"]
    assert len(getoond) + len(citaten) == 10
    risico = "Proef: prijsdruk in de VS houdt aan tot na de Tesco-integratie."
    assert f"{risico} [{citaten[0][0]}] [{citaten[1][0]}]" in p5
    assert "ifrs-full:" not in p4 + p5 and "Financials." not in p4 + p5


def test_rapport_toegang_weigeringen_en_pdf(  # noqa: PLR0913, PLR0915, PLR0917 — één keten
    runtime: Runtime,
    client: TestClient,
    analyse: Analyse,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
    tmp_path: Path,
) -> None:
    effect = _security(runtime)
    ander = _security(runtime, ASML)
    snapshot = _snapshot(runtime, effect)
    run = _nieuwe_run(analyse, snapshot, effect, _aannames())
    andere_run = _nieuwe_run(analyse, _snapshot(runtime, ander), ander, _aannames())
    document = _upload(client, effect)
    pad = f"/api/v1/securities/{effect}/analyses/{run}/rapport.pdf"

    def advies(run_id: str = run, **velden: object) -> None:
        status, _, fout = vooraf_vullen_cli(runtime, run_id, _ADVIES | velden)
        assert status == 0, fout

    def weigering(pad: str = pad) -> str:
        respons = client.get(pad, headers=_HEADERS)
        assert respons.status_code == 409, respons.text
        assert respons.headers["content-type"].startswith("application/json")
        return str(respons.json()["detail"])

    onderbouwing = {
        "risico": {
            "tekst": "Prijsdruk raakt de marge.",
            "bronnen": [{"document_id": document, "positie": 2}],
        }
    }

    assert client.get(pad).status_code == 401
    for fout in (
        f"/api/v1/securities/{uuid4()}/analyses/{run}/rapport.pdf",
        f"/api/v1/securities/{effect}/analyses/{uuid4()}/rapport.pdf",
        f"/api/v1/securities/{effect}/analyses/{andere_run}/rapport.pdf",
    ):
        respons = client.get(fout, headers=_HEADERS)
        assert respons.status_code == 404 and b"%PDF" not in respons.content

    def geen_netwerk(*_: object, **__: object) -> NoReturn:
        raise AssertionError("netwerk geopend")

    # R2-rijtelling: analyseruns, aanbevelingen en Evidence-citaten.
    aantallen = (
        "SELECT array[(SELECT count(*) FROM equity_intelligence.recommendations), "
        "(SELECT count(*) FROM evidence.citations), (SELECT count(*) FROM analytics.runs)]"
    )

    def besluit(run_id: str = run) -> None:
        """Een beslissing, gekoppeld aan een bestaande aanbeveling zodra die er is."""
        detail = f"/api/v1/securities/{effect}/analyses/{run_id}"
        adviezen = client.get(detail, headers=_HEADERS).json()["aanbevelingen"]
        respons = client.post(
            f"{detail}/decisions",
            headers=_HEADERS,
            json={
                "keuze": "HOUDEN",
                "reden": "Proefreden",
                "aanbeveling_id": adviezen[0]["id"] if adviezen else None,
            },
        )
        assert respons.status_code == 201, respons.text

    def terugval(run_id: str = run, *, zonelabel: bool = True) -> str:
        """Nieuwe analyse, Resultaat 2: de PDF volgt de modelzone; runs en adviezen blijven."""
        detail = f"/api/v1/securities/{effect}/analyses/{run_id}"
        rij = _rij(test_database_url, run_id)
        tellingen = _scalar(test_database_url, aantallen)
        voor = client.get(detail, headers=_HEADERS).json()
        # Er valt iets te vergelijken: een beslissing, en bij een aanbeveling een gekoppelde.
        assert voor["beslissingen"], voor
        if voor["aanbevelingen"]:
            gekoppeld = {b["aanbeveling_id"] for b in voor["beslissingen"]}
            assert gekoppeld & {a["id"] for a in voor["aanbevelingen"]}, voor
        with monkeypatch.context() as patch:
            patch.setattr(socket, "getaddrinfo", geen_netwerk)
            respons = client.get(f"{detail}/rapport.pdf", headers=_HEADERS)
        assert respons.status_code == 200, respons.text
        assert _rij(test_database_url, run_id) == rij
        assert _scalar(test_database_url, aantallen) == tellingen
        na = client.get(detail, headers=_HEADERS).json()
        assert (na["aanbevelingen"], na["beslissingen"]) == (
            voor["aanbevelingen"],
            voor["beslissingen"],
        )
        paginas = _pdf_tekst(respons.content, tmp_path, "-raw")
        assert len(paginas) == 6 and paginas[-1].startswith("Welke bron eerst?")
        tekst = " ".join(" ".join(paginas).split())
        zone = na["modelzone"]
        assert (zone["waarde"] is not None) == zonelabel, zone
        p1 = " ".join(paginas[0].split())
        if zone["waarde"] is None:
            reden = " ".join(zone["redenen"][0].split())
            assert "ADVIES geen advies" in p1, p1
            assert f"{zone['status']}: {reden}" in p1, (zone, p1)
        else:
            assert f"ADVIES · M {zone['waarde'].capitalize()}" in p1, p1
        assert " · advies " not in p1.split("ADVIES", 1)[0], ("geen adviesdatum zonder O", p1)
        for veld in ("kwaliteitsoordeel", "kans", "risico"):
            assert f"[ontbreekt: {veld}]" in p1, (veld, p1)
        assert "Prijsdruk raakt de marge." not in tekst
        return tekst

    besluit()
    terugval()
    advies(onderbouwing=onderbouwing)
    advies(onderbouwing={})
    besluit()
    terugval()
    advies()
    terugval()

    # Zone zonder label: een beslissende lacune blokkeert de modelzone. Een opgeslagen
    # aanbeveling zonder onderbouwing met haar gekoppelde beslissing blijft bij de download.
    geblokkeerd_aannames = _aannames()
    geblokkeerd_aannames["beslissende_lacunes"] = ["Proef: financiering niet vastgesteld."]
    geblokkeerd = _nieuwe_run(analyse, snapshot, effect, geblokkeerd_aannames)
    advies(geblokkeerd)
    besluit(geblokkeerd)
    terugval(geblokkeerd, zonelabel=False)

    advies(these="Lang. " * 330, onderbouwing=onderbouwing)
    assert "past niet" in weigering()

    advies(onderbouwing=onderbouwing)
    rij_voor = _rij(test_database_url, run)
    tellingen = _scalar(test_database_url, aantallen)

    monkeypatch.setattr(socket, "getaddrinfo", geen_netwerk)
    eerste = client.get(pad, headers=_HEADERS)
    tweede = client.get(pad, headers=_HEADERS)
    monkeypatch.undo()

    assert eerste.status_code == 200, eerste.text
    assert eerste.headers["content-type"] == "application/pdf"
    assert eerste.content.startswith(b"%PDF") and eerste.content == tweede.content
    assert eerste.content.count(b"/Type /Page\n") + eerste.content.count(b"/Type /Page ") >= 5
    assert _rij(test_database_url, run) == rij_voor
    assert _scalar(test_database_url, aantallen) == tellingen
    paginas = _pdf_tekst(eerste.content, tmp_path)
    assert len(paginas) == 6 and "Welke bron eerst?" in paginas[-1]
    assert "feit" in paginas[0] and "model" in paginas[0] and "oordeel" in paginas[0]
    assert "Prijsdruk raakt de marge." in "".join(paginas)
    assert "passage 2" in paginas[4] and "publicatiedatum onbekend" in paginas[4]

    _ahold_proef_in_de_download(
        client,
        lambda aannames: _nieuwe_run(analyse, snapshot, effect, aannames),
        advies,
        effect,
        document,
        test_database_url,
        monkeypatch,
        tmp_path,
    )

    # Een ongeldige opgeslagen peildatum, ook een dag met een fractie onder de precisie van
    # een float: 409 met de oorzaak, geen PDF. Daarna de opgeslagen dag terug: dezelfde PDF.
    dag_voor = str(
        _scalar(
            test_database_url,
            "SELECT resolved_input #>> '{waarden,peildatum,dag}' "  # noqa: S608
            f"FROM analytics.runs WHERE id = '{run}'",
        )
    )
    for dag in ('"onbekend"', '"20.5"', "20.0000000000000001", '"20.0000000000000001"', dag_voor):
        _execute(
            test_database_url,
            "UPDATE analytics.runs SET resolved_input = jsonb_set(resolved_input, "  # noqa: S608
            f"'{{waarden,peildatum,dag}}', '{dag}') WHERE id = '{run}'",
        )
        respons = client.get(pad, headers=_HEADERS)
        if dag == dag_voor:
            assert respons.status_code == 200 and respons.content == eerste.content
            assert _rij(test_database_url, run) == rij_voor
            assert f"koers {dag_voor} nov 2026" in " ".join(paginas[0].split())
            continue
        assert respons.status_code == 409 and b"%PDF" not in respons.content, respons.text
        assert "peildatum in de run is geen geldige datum" in respons.json()["detail"]

    _execute(
        test_database_url,
        f"UPDATE analytics.runs SET calculation_version = 4 WHERE id = '{run}'",  # noqa: S608
    )
    assert "Rekenversie 4" in weigering()
