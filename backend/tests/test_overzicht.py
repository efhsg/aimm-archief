"""Overzicht: de rekenvoorbeelden uit design.md en de splitsing tussen analyse en slot."""

from datetime import date
from decimal import Decimal

from aimm.analytics.contracts import Maat
from aimm.analytics.overzicht import (
    Dividendjaar,
    Jaarbasis,
    Splitsing,
    Splitsingen,
    grenssignaal,
    ingeprijsde_groei,
    koersreeks,
    koersverandering,
    multiples_op_koers,
    op_basis_van,
    splitsingsfactor,
    waardering,
    waarderingsband,
)
from aimm.analytics.run_contracts import Document, Json

MLN = Decimal(1_000_000)
# Een splitsingslevering opgehaald na alle datums in deze tests.
GELEVERD = date(2026, 12, 11)


def test_waardering_bij_slot_volgt_het_rekenvoorbeeld() -> None:
    basis = Jaarbasis(
        {"aandelen_uitstaand": 389 * MLN, "nettowinst_gewone_aandeelhouders": 10_213 * MLN},
        Decimal("10912.9") * MLN,
        "",
    )
    maten = multiples_op_koers(Decimal(1185), basis)
    assert f"{maten['kw'].waarde:.1f}" == "45.1"
    assert f"{maten['fcf_rendement'].waarde:.4f}" == "0.0237"
    # Zonder kasbasis geen FCF-rendement en geen nul.
    zonder = multiples_op_koers(Decimal(1185), Jaarbasis(basis.waarden, None, "kasbasis onbewezen"))
    assert zonder["fcf_rendement"].waarde is None
    assert zonder["fcf_rendement"].redenen == ("kasbasis onbewezen",)


def test_ev_ebit_en_ev_ebitda_delen_dezelfde_ondernemingswaarde() -> None:
    waarden = {
        "aandelen_uitstaand": 100 * MLN,
        "bruto_schuld_totaal": 500 * MLN,
        "liquide_middelen": 200 * MLN,
        "kortlopende_beleggingen": 100 * MLN,
        "minderheidsbelangen": 50 * MLN,
        "bedrijfsresultaat_ifrs": 250 * MLN,
        "afschrijvingen_amortisatie": 250 * MLN,
    }
    maten = multiples_op_koers(Decimal(10), Jaarbasis(waarden, None, ""))
    # EV = 1.000 + 500 - 200 - 100 + 50 = 1.250 mln.
    assert maten["ev_ebit"].waarde == Decimal(5)
    assert maten["ev_ebitda"].waarde == Decimal("2.5")
    # Zonder minderheidsbelangen geen EV en dus geen van beide multiples, geen nul.
    zonder = {k: v for k, v in waarden.items() if k != "minderheidsbelangen"}
    beide = multiples_op_koers(Decimal(10), Jaarbasis(zonder, None, ""))
    assert beide["ev_ebit"].waarde is None and beide["ev_ebitda"].waarde is None
    assert beide["ev_ebit"].redenen == ("minderheidsbelangen ontbreekt",)


def test_band_met_mediaan_en_aantal() -> None:
    reeks = [
        ("2021", Decimal(24)),
        ("2022", Decimal(31)),
        ("2023", Decimal(36)),
        ("2024", Decimal(44)),
        ("2025", Decimal(55)),
    ]
    band = waarderingsband(reeks)
    assert (band["mediaan"], band["laag"], band["hoog"], band["aantal"]) == (
        Decimal(36),
        Decimal(24),
        Decimal(55),
        5,
    )
    assert waarderingsband(reeks[:2])["mediaan"] == Decimal("27.5")
    leeg = waarderingsband([])
    assert "mediaan" not in leeg and leeg["aantal"] == 0


def _signaal(splitsingen: tuple[Splitsing, ...]) -> Document:
    return grenssignaal(
        slot=Decimal(50),
        slotdatum=date(2026, 12, 10),
        slotvaluta="EUR",
        koersdatum=date(2026, 6, 1),
        valuta="EUR",
        p0=Decimal(100),
        koopgrens=Maat(Decimal(90), "bruikbaar", ()),
        houdprijs=Maat(Decimal(120), "bruikbaar", ()),
        houdgrens_actief=True,
        splitsingen=Splitsingen(GELEVERD, splitsingen),
    )


def test_splitsing_zet_analyse_en_slot_op_dezelfde_basis() -> None:
    signaal = _signaal((Splitsing(date(2026, 9, 1), Decimal(2), Decimal(1)),))
    assert signaal["vergelijkbaar"] is True
    assert signaal["p0"] == Decimal(50)
    koopgrens = signaal["koopgrens"]
    assert isinstance(koopgrens, dict) and koopgrens["waarde"] == Decimal(45)
    # Slot € 50 boven grens € 45: geen koopgrenspassage.
    assert signaal["positie"] is None and signaal["passage"] is False
    # Zonder splitsing zou € 50 onder € 90 een passage zijn.
    zonder = _signaal(())
    assert zonder["positie"] == "op_of_onder_koopgrens" and zonder["passage"] is True


def test_onbewezen_splitsing_geeft_geen_vergelijking() -> None:
    signaal = _signaal((Splitsing(date(2026, 9, 1), None, Decimal(1)),))
    assert signaal["vergelijkbaar"] is False
    assert "positie" not in signaal and "afstand_koopgrens" not in signaal


def test_zonder_splitsingslevering_is_de_aandelenbasis_onbewezen() -> None:
    # Slot € 50 na analyse op € 100 met koopgrens € 90, geen splitsingslevering: geen passage.
    signaal = grenssignaal(
        slot=Decimal(50),
        slotdatum=date(2026, 12, 10),
        slotvaluta="EUR",
        koersdatum=date(2026, 6, 1),
        valuta="EUR",
        p0=Decimal(100),
        koopgrens=Maat(Decimal(90), "bruikbaar", ()),
        houdprijs=Maat(Decimal(120), "bruikbaar", ()),
        houdgrens_actief=True,
        splitsingen=Splitsingen(None),
    )
    assert signaal["vergelijkbaar"] is False and "passage" not in signaal
    assert koersreeks([(date(2026, 12, 10), Decimal(50))], Splitsingen(None)) == ([], ())
    # Een levering van vóór het slot dekt het venster niet; zonder venster blijft factor één.
    eerder = Splitsingen(date(2026, 11, 1))
    assert splitsingsfactor(eerder, date(2026, 6, 1), date(2026, 12, 10)) is None
    assert splitsingsfactor(eerder, date(2026, 6, 1), date(2026, 10, 1)) == Decimal(1)
    assert splitsingsfactor(Splitsingen(None), date(2026, 12, 10), date(2026, 12, 10)) == 1


def test_vorige_analyse_op_de_aandelenbasis_van_de_nieuwste() -> None:
    def vorige(splitsingen: tuple[Splitsing, ...], valuta: str = "EUR") -> Document:
        return op_basis_van(
            p0=Decimal(100),
            koopgrens=Maat(Decimal(80), "bruikbaar", ()),
            van=date(2026, 3, 1),
            tot=date(2026, 11, 1),
            valuta_van=valuta,
            valuta_tot="EUR",
            splitsingen=Splitsingen(GELEVERD, splitsingen),
        )

    # Splitsing 1 → 2 tussen beide analyses: een onveranderde koers van € 100 is nu € 50.
    gesplitst = vorige((Splitsing(date(2026, 6, 1), Decimal(2), Decimal(1)),))
    koopgrens = gesplitst["koopgrens"]
    assert gesplitst["p0"] == Decimal(50)
    assert isinstance(koopgrens, dict) and koopgrens["waarde"] == Decimal(40)
    # Onbewezen verhouding of andere valuta: geen vergelijking.
    assert vorige((Splitsing(date(2026, 6, 1), None, Decimal(1)),))["vergelijkbaar"] is False
    assert vorige((), valuta="USD")["vergelijkbaar"] is False


def test_eigen_groei_over_dezelfde_looptijd_als_de_omgekeerde_toets() -> None:
    midden: Json = {"eind": {"omzet": Decimal(0)}}
    jaren: list[Json] = [
        {"begin": {"omzet": Decimal(100)}, "eind": {"omzet": Decimal(110)}},
        midden,
        midden,
        midden,
        {"eind": {"omzet": Decimal("161.051")}},
    ]
    vereist: Json = {"waarde": Decimal("0.17"), "status": "bruikbaar", "redenen": []}
    groei = ingeprijsde_groei({"jaren": jaren}, 5, vereist)
    eigen = groei["eigen"]
    assert isinstance(eigen, dict) and f"{eigen['waarde']:.6f}" == "0.100000"
    assert f"{groei['verschil']:.6f}" == "-0.070000"
    # Te weinig modeljaren: geen eigen groei en geen verschil.
    kort = ingeprijsde_groei({"jaren": jaren[:2]}, 5, vereist)
    assert kort["verschil"] is None


def test_elke_reeks_heeft_een_eigen_einddag_en_vergelijkingsvenster() -> None:
    dagen = [date(2024, 1, 2), date(2024, 1, 3), date(2025, 12, 10), date(2026, 12, 10)]
    splitsingen = Splitsingen(
        GELEVERD,
        (
            Splitsing(dagen[1], Decimal(2), Decimal(1)),
            Splitsing(dagen[2], None, None),
            Splitsing(dagen[3], Decimal(4), Decimal(1)),
        ),
    )
    reeks, breuken = koersreeks(
        list(zip(dagen, map(Decimal, [100, 50, 100, 30]), strict=True)), splitsingen
    )
    assert [k for _, k in reeks] == [50, 50, 25, 30]
    verandering = koersverandering(reeks, dagen[-1], breuken)
    een, drie = verandering["1"], verandering["3"]
    assert isinstance(een, dict) and een["waarde"] == Decimal("0.2")
    assert isinstance(drie, dict) and "waarde" not in drie
    achter = koersverandering(reeks, GELEVERD)["1"]
    assert isinstance(achter, dict) and "waarde" not in achter


def test_koersverandering_per_periode_met_feitelijk_bereik() -> None:
    koersen = [
        (date(2021, 12, 10), Decimal(85)),
        (date(2025, 12, 10), Decimal(90)),
        (date(2026, 12, 10), Decimal(100)),
    ]
    kort = koersverandering(koersen)
    assert "10" not in kort
    een = kort["1"]
    assert isinstance(een, dict) and f"{een['waarde']:.4f}" == "0.1111"

    koersen.insert(0, (date(2021, 12, 9), Decimal(80)))
    lang = koersverandering(koersen)
    assert lang["5"] == kort["5"]
    tien = lang["10"]
    assert isinstance(tien, dict) and tien["waarde"] == Decimal("0.25")
    assert tien["van"] == "2021-12-09" and tien["volledig"] is False

    assert "alles" not in lang

    koersen.insert(0, (date(2015, 12, 9), Decimal(40)))
    historie = koersverandering(koersen)
    assert {k: historie[k] for k in lang} == lang
    alles = historie["alles"]
    assert isinstance(alles, dict) and alles["van"] == "2015-12-09"
    assert alles["waarde"] == Decimal("1.5") and alles["volledig"] is False

    gebroken = koersverandering(koersen, breuken=(date(2021, 12, 10),))
    assert gebroken["alles"] == {"van": "2015-12-09"}
    assert gebroken["5"] == kort["5"]
    assert isinstance(gebroken["10"], dict) and "waarde" not in gebroken["10"]


def test_dividendrendement_alleen_over_het_laatste_volledige_kalenderjaar() -> None:
    def bij_slot(dividend: list[Dividendjaar]) -> Document:
        uitkomst = waardering([], None, Decimal(50), None, dividend, None, 2025)
        maat = uitkomst["dividendrendement"]
        assert isinstance(maat, dict)
        bij = maat["bij_slot"]
        assert isinstance(bij, dict)
        return bij

    # Slot in 2026, dividend alleen over 2024: geen rendement uit een verkeerd jaar.
    oud = bij_slot([Dividendjaar(2024, Decimal(2), Decimal(40))])
    assert oud["waarde"] is None
    assert oud["redenen"] == ["Geen bekend dividend over kalenderjaar 2025."]
    # Met 2025 en een lopend 2026: 2025 telt, 2026 niet.
    jaren = [
        Dividendjaar(2025, Decimal(2), Decimal(40)),
        Dividendjaar(2026, Decimal(1), Decimal(50)),
    ]
    assert bij_slot(jaren)["waarde"] == Decimal("0.04")


def test_waardering_noemt_teller_en_noemer_bij_het_slot() -> None:
    basis = Jaarbasis(
        {"aandelen_uitstaand": 389 * MLN, "nettowinst_gewone_aandeelhouders": 10_213 * MLN},
        Decimal("10912.9") * MLN,
        "",
    )
    kw = waardering([], None, Decimal(1185), basis, [], None, 2025)["kw"]
    assert isinstance(kw, dict)
    assert kw["grondslag"] == {
        "teller": {"waarde": 1185 * 389 * MLN, "koers": Decimal(1185), "aandelen": 389 * MLN},
        "noemer": 10_213 * MLN,
    }
