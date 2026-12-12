"""Overzicht: de rekenvoorbeelden uit design.md en de splitsing tussen analyse en slot."""

from datetime import date
from decimal import Decimal

from aimm.analytics.contracts import Maat
from aimm.analytics.overzicht import (
    Jaarbasis,
    Splitsing,
    grenssignaal,
    ingeprijsde_groei,
    koersverandering,
    multiples_op_koers,
    op_basis_van,
    waarderingsband,
)
from aimm.analytics.run_contracts import Document, Json

MLN = Decimal(1_000_000)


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
        splitsingen=splitsingen,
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


def test_vorige_analyse_op_de_aandelenbasis_van_de_nieuwste() -> None:
    def vorige(splitsingen: tuple[Splitsing, ...], valuta: str = "EUR") -> Document:
        return op_basis_van(
            p0=Decimal(100),
            koopgrens=Maat(Decimal(80), "bruikbaar", ()),
            van=date(2026, 3, 1),
            tot=date(2026, 11, 1),
            valuta_van=valuta,
            valuta_tot="EUR",
            splitsingen=splitsingen,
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


def test_koersverandering_per_periode_met_feitelijk_bereik() -> None:
    koersen = [(date(2022, 1, 3), Decimal(80)), (date(2025, 12, 10), Decimal(90))]
    koersen.append((date(2026, 12, 10), Decimal(100)))
    verandering = koersverandering(koersen)
    een, tien = verandering["1"], verandering["10"]
    assert isinstance(een, dict) and f"{een['waarde']:.4f}" == "0.1111"
    # Kortere historie dan tien jaar: de eerste handelsdag is het begin.
    assert (
        isinstance(tien, dict) and tien["waarde"] == Decimal("0.25") and tien["van"] == "2022-01-03"
    )
