"""V6-uitvoer uit de rekenkern, vastgelegde bronwaarden en normen."""

from dataclasses import replace
from datetime import date, timedelta
from decimal import Context, Decimal, localcontext
from itertools import pairwise
from math import ceil, floor
from typing import cast

from aimm.analytics._run_input import NORMEN, _decimaal, document_van, rekeninvoer
from aimm.analytics._run_input import _object as lees_object
from aimm.analytics.api import (
    CALCULATION_VERSION,
    bereken,
    historische_multiples,
    horizonmultiples,
    weeg_licht,
)
from aimm.analytics.broncontrole import broncontrole
from aimm.analytics.contracts import (
    EvEbitdaVerkoop,
    FcfeVerkoop,
    Horizonbrug,
    Invoer,
    Maat,
    Multiples,
    Multipleverkoop,
    Scenariorol,
    Uitvoer,
)
from aimm.analytics.decision import (
    _getal,
    alternatieven,
    beslis,
    grensafstand,
    stock_distribution,
    uitkeringsrendement,
)
from aimm.analytics.kasbrug import gerealiseerd, getal
from aimm.analytics.kasbrug import toets as kasbrugtoets
from aimm.analytics.leesbehoefte import Jaarwaarden, leest
from aimm.analytics.projection import EEN, NUL, controle
from aimm.analytics.returns import (
    benodigde_verkoop,
    gewogen_omslagmultiple,
    horizonrendement,
    multiplebasis,
    niet_van_toepassing,
)
from aimm.analytics.run_contracts import Document, Json
from aimm.analytics.sensitivity import omslaggewicht, raster


def multiplewaarde(document: Json, *velden: str) -> Decimal | None:
    waarde: Json = document
    for veld in velden:
        waarde = waarde.get(veld) if isinstance(waarde, dict) else None
    return Decimal(waarde) if isinstance(waarde, int | Decimal) else None


def multiples_op_h(
    uitvoer: Document, waarden: Document, jaarwaarden: dict[str, Decimal], *, wpa: bool = False
) -> Multiples:
    scenarios = cast(list[Document], uitvoer["scenarios"])
    basis = next(s for s in scenarios if s["rol"] == "basis")
    koers = multiplewaarde(basis, "waardering", "p_h", "waarde")
    brug = basis.get("horizonbrug")
    if isinstance(brug, dict):
        jaar: Json = brug
        eind: Json = brug
        operationele_leases = brug["operationele_leases"] is True
        if isinstance(posten := brug["ev_posten"], dict):
            jaarwaarden = {
                begrip: waarde
                for begrip in ("kortlopende_beleggingen", "minderheidsbelangen")
                if (waarde := multiplewaarde(posten, begrip)) is not None
            }
    else:
        # Oudere runs bewaren alleen de jaarbrug.
        jaar = cast(list[Json], basis["jaren"])[cast(int, waarden["h"]) - 1]
        eind = cast(Document, jaar)["eind"]
        operationele_leases = cast(Document, waarden["methode"]).get("leases") == "operationeel"

    posts = {
        "aandelen_uitstaand": multiplewaarde(eind, "aandelen"),
        "bruto_schuld_totaal": multiplewaarde(eind, "bruto_schuld"),
        "liquide_middelen": multiplewaarde(eind, "cash"),
        "kortlopende_beleggingen": jaarwaarden.get("kortlopende_beleggingen"),
        "minderheidsbelangen": jaarwaarden.get("minderheidsbelangen"),
        "bedrijfsresultaat_ifrs": multiplewaarde(jaar, "ebit"),
        "afschrijvingen_amortisatie": multiplewaarde(jaar, "afschrijvingen"),
    }
    return horizonmultiples(
        koers,
        {post: waarde for post, waarde in posts.items() if waarde is not None},
        nettowinst=multiplewaarde(jaar, "nettowinst"),
        operationele_leases=operationele_leases,
        wpa=wpa,
    )


def multipleband(reeks: list[tuple[str, Decimal]]) -> Document:
    band: Document = {"jaren": [jaar for jaar, _ in reeks]}
    if reeks:
        band.update(
            laag=min(waarde for _, waarde in reeks), hoog=max(waarde for _, waarde in reeks)
        )
    else:
        band["reden"] = "Geen boekjaar met een berekenbare multiple."
    return band


def historische_waardering(rijen: tuple[Document, ...]) -> Document:
    """De bestaande EV/EBITDA-berekening op snapshotcijfers, inclusief financieringsleases."""
    jaren: list[Json] = []
    reeks: list[tuple[str, Decimal]] = []
    for jaar in rijen:
        koers = jaar.get("koers")
        waarden = Jaarwaarden(
            {pad: _decimaal(getal, pad) for pad, getal in _object(jaar["waarden"]).items()}
        )
        leest("slotkoers", "alle_jaareinden")
        multiple = historische_multiples(
            multiplewaarde(koers, "slotkoers"),
            waarden,
            aandelen_reden=cast(str | None, jaar.get("aandelen_reden")),
        ).ev_ebitda
        if multiple.status == "bruikbaar" and multiple.waarde is not None:
            reeks.append((str(jaar["jaar"]), multiple.waarde))
        jaren.append({**jaar, "ev_ebitda": document_van(multiple)})
    return {
        "leases": "financiering",
        "definitie": "EV incl. leases / (IFRS-bedrijfsresultaat + afschrijvingen incl. leases)",
        "ev_band": multipleband(reeks),
        "boekjaren": jaren,
    }


def bereken_kasbrug(invoer: Invoer, opgelost: Document) -> Document:
    """Dezelfde kasbrug als runopslag, zonder opslag of het gevoeligheidsraster."""
    with localcontext(Context(prec=34)):
        return kasbrugtoets(
            invoer,
            document_van(bereken(invoer)),
            _object(opgelost["aanvullend"]),
            _object(opgelost["herkomst"]),
        )


def kasbrugbasis(toets: Document) -> Document:
    """Vergelijk berekening én bronnen; de vrije toelichting bepaalt de basis niet. Een
    kasbrugverklaring hoort alleen bij dezelfde basis, bij een herziening en een variant."""
    return {k: v for k, v in toets.items() if k not in ("duiding", "redenen")}


def alle_normen(waarden: Document) -> Document:
    return {pad: waarden[pad] for pad in NORMEN if pad in waarden}


def _object(waarde: Json) -> Document:
    return cast(Document, waarde)


def _meetwaarde(waarde: Json, pad: str) -> Decimal | None:
    return None if waarde is None else _decimaal(waarde, pad)


def _gevoeligheden(
    invoer: Invoer, rijen: Json, houdgrens: Decimal | None, herkomst: Document
) -> Json:
    """Een variant toont alleen de gewogen IRR en de modelzone."""
    if rijen is None:
        return {"status": "niet van toepassing", "redenen": ["Geen gevoeligheden doorgerekend."]}
    if not isinstance(rijen, list):
        raise ValueError("gevoeligheden vereist een lijst")
    uitvoer: list[Json] = []
    for i, rij in enumerate(rijen):
        info = herkomst.get(f"gevoeligheden[{i}]")
        reden = info.get("reden") if isinstance(info, dict) else None
        if (
            not isinstance(rij, dict)
            or not isinstance(rij.get("wijzigingen"), dict)
            or not isinstance(rij.get("naam"), str)
            or not str(rij["naam"]).strip()
            or not isinstance(reden, str)
        ):
            raise ValueError("gevoeligheden vereist per variant een naam, reden en wijzigingen")
        wijzigingen = _object(rij["wijzigingen"])
        variant = rekeninvoer({**document_van(invoer), **wijzigingen})
        if houdgrens is not None and houdgrens > variant.q:
            raise ValueError(f"gevoeligheden[{i}].q mag niet onder de houdgrens liggen")
        _, resultaat = weeg_licht(variant)
        _, _, zone = beslis(resultaat, variant.q, houdgrens)
        uitvoer.append(
            {
                "naam": rij["naam"],
                "reden": reden,
                "wijzigingen": wijzigingen,
                "irr": document_van(resultaat.irr),
                "modelzone": document_van(zone),
            }
        )
    return uitvoer


def _quotient(teller: Decimal | None, noemer: Decimal | None, ontbreekt: str, nul: str) -> Maat:
    """Teller / noemer, of een status met reden bij ontbrekende invoer of een niet-positieve
    noemer."""
    if teller is None or noemer is None:
        return niet_van_toepassing(ontbreekt)
    if noemer <= NUL:
        return niet_van_toepassing(nul)
    return Maat(teller / noemer, "bruikbaar", ())


def _jaarmaatstaven(
    waarden: dict[str, Decimal], vorige: dict[str, Decimal] | None, kasbasis: Json = None
) -> Document:
    """Maatstaven van één boekjaar; `vorige` zijn de waarden van het direct voorafgaande
    boekjaar, of None als dat er niet is; `kasbasis` is de kasbasis van dit boekjaar."""
    ebit = waarden.get("bedrijfsresultaat_ifrs")
    afschrijving = waarden.get("afschrijvingen_amortisatie")
    omzet = waarden.get("netto_omzet")
    ebitda = ebit + afschrijving if ebit is not None and afschrijving is not None else None
    schuld = waarden.get("bruto_schuld_totaal")
    cash = waarden.get("liquide_middelen")
    beleggingen = waarden.get("kortlopende_beleggingen")
    # AF-10: dezelfde nettoschuld als ev_correctie, zonder minderheidsbelangen.
    nettoschuld = (
        schuld - cash - beleggingen
        if schuld is not None and cash is not None and beleggingen is not None
        else None
    )
    if vorige is None:
        omzetgroei = niet_van_toepassing("Geen direct voorafgaand boekjaar.")
    else:
        verhouding = _quotient(
            omzet,
            vorige.get("netto_omzet"),
            "Netto-omzet van dit of het voorgaande boekjaar ontbreekt.",
            "Netto-omzet van het voorgaande boekjaar is niet positief.",
        )
        omzetgroei = (
            verhouding
            if verhouding.waarde is None
            else Maat(verhouding.waarde - EEN, "bruikbaar", ())
        )
    cash_fcf = gerealiseerd(dict(waarden), kasbasis, _boekjaarpost)
    fcf = cast(Decimal | None, cash_fcf["waarde"])
    fcf_ontbreekt = "Gerealiseerde vrije kasstroom ontbreekt: " + "; ".join(
        cast(list[str], cash_fcf["redenen"])
    )
    return {
        "ebitda": document_van(
            Maat(ebitda, "bruikbaar", ())
            if ebitda is not None
            else niet_van_toepassing("EBIT of afschrijvingen ontbreken.")
        ),
        "ebitmarge": document_van(
            Maat(ebit / omzet, "bruikbaar", ())
            if ebit is not None and omzet is not None and omzet > NUL
            else niet_van_toepassing("EBIT of positieve netto-omzet ontbreekt.")
        ),
        "underlying_marge": document_van(
            _quotient(
                waarden.get("underlying_bedrijfsresultaat"),
                omzet,
                "Underlying bedrijfsresultaat of netto-omzet ontbreekt.",
                "Netto-omzet is niet positief.",
            )
        ),
        "omzetgroei": document_van(omzetgroei),
        "nettoschuld_ebitda": document_van(
            _quotient(
                nettoschuld,
                ebitda,
                "Bruto schuld totaal, liquide middelen, kortlopende beleggingen of EBITDA "
                "ontbreekt.",
                "EBITDA is niet positief.",
            )
        ),
        "cash_fcf": cash_fcf,
        # Koller e.a., Valuation: kasconversie = vrije kasstroom / nettowinst.
        "kasconversie": document_van(
            _quotient(
                fcf,
                waarden.get("nettowinst_gewone_aandeelhouders"),
                fcf_ontbreekt if fcf is None else "Nettowinst ontbreekt.",
                "Nettowinst is niet positief.",
            )
        ),
        "fcf_per_aandeel": document_van(
            _quotient(
                fcf,
                waarden.get("aandelen_uitstaand"),
                fcf_ontbreekt if fcf is None else "Aandelen op jaareinde ontbreken.",
                "Aandelen op jaareinde zijn niet positief.",
            )
        ),
    }


def rendement_op_kapitaal(waarden: dict[str, Decimal]) -> Document:
    """ROIC van één boekjaar (Koller e.a., Valuation; Damodaran 2007): EBIT x (1 - belasting /
    resultaat vóór belasting) / (eigen vermogen + minderheidsbelangen + nettoschuld incl.
    leases), het geïnvesteerd kapitaal volgens de financieringsbenadering."""
    posten = {
        begrip: waarden.get(begrip)
        for begrip in (
            "bedrijfsresultaat_ifrs",
            "belastinglast",
            "resultaat_voor_belasting",
            "eigen_vermogen",
            "minderheidsbelangen",
            "bruto_schuld_totaal",
            "liquide_middelen",
            "kortlopende_beleggingen",
        )
    }
    ontbreekt = [begrip for begrip, waarde in posten.items() if waarde is None]
    if ontbreekt:
        return document_van(niet_van_toepassing(", ".join(ontbreekt) + " ontbreekt."))
    w = cast(dict[str, Decimal], posten)
    if w["resultaat_voor_belasting"] <= NUL:
        return document_van(niet_van_toepassing("Resultaat vóór belasting is niet positief."))
    nopat = w["bedrijfsresultaat_ifrs"] * (EEN - w["belastinglast"] / w["resultaat_voor_belasting"])
    kapitaal = (
        w["eigen_vermogen"]
        + w["minderheidsbelangen"]
        + w["bruto_schuld_totaal"]
        - w["liquide_middelen"]
        - w["kortlopende_beleggingen"]
    )
    if kapitaal <= NUL:
        return document_van(niet_van_toepassing("Geïnvesteerd kapitaal is niet positief."))
    return document_van(Maat(nopat / kapitaal, "bruikbaar", ()))


def cyclus(reeks: list[tuple[str, Decimal | None, Decimal | None]]) -> Document:
    """EBIT-marge en omzetdalingen over alle boekjaren (jaar, omzet, EBIT); de cijfers tonen
    zelf of een bedrijf stabiel of cyclisch is."""
    jaren: list[Json] = [jaar for jaar, _, _ in reeks]
    ontbreekt = [jaar for jaar, omzet, ebit in reeks if omzet is None or ebit is None]
    if len(reeks) < 3:
        reden = "Minder dan drie boekjaren in het snapshot."
    elif ontbreekt:
        reden = "Netto-omzet of EBIT ontbreekt in " + ", ".join(ontbreekt) + "."
    elif min(cast(Decimal, omzet) for _, omzet, _ in reeks) <= NUL:
        reden = "Netto-omzet is niet positief."
    else:
        reden = ""
    if reden:
        return {
            "status": "niet van toepassing",
            "redenen": [reden],
            "boekjaren": len(reeks),
            "jaren": jaren,
        }
    omzetten = [cast(Decimal, omzet) for _, omzet, _ in reeks]
    marges = [(jaar, cast(Decimal, ebit) / cast(Decimal, omzet)) for jaar, omzet, ebit in reeks]
    laag = min(marges, key=lambda m: m[1])
    hoog = max(marges, key=lambda m: m[1])
    top = omzetten[0]
    grootste_daling = NUL
    for omzet in omzetten:
        top = max(top, omzet)
        grootste_daling = min(grootste_daling, omzet / top - EEN)
    return {
        "status": "bruikbaar",
        "redenen": [],
        "boekjaren": len(reeks),
        "jaren": jaren,
        "ebitmarge": {
            "laag": laag[1],
            "laag_jaar": laag[0],
            "gemiddeld": sum((m for _, m in marges), NUL) / len(marges),
            "hoog": hoog[1],
            "hoog_jaar": hoog[0],
        },
        "jaren_omzetdaling": sum(1 for vorige, omzet in pairwise(omzetten) if omzet < vorige),
        "grootste_omzetdaling": grootste_daling,
    }


def _boekjaarpost(waarden: Document, begrip: str) -> Decimal | None:
    """Een post van een afgesloten boekjaar, alleen als de leesbehoefte haar declareert."""
    leest(begrip, "alle_boekjaren")
    return getal(waarden, begrip)


def kasrendement_j1(uitvoer: Uitvoer, invoer: Invoer) -> Maat:
    """FCFE van Basis in jaar 1 gedeeld door de beurswaarde P0 maal openingsaandelen."""
    basis = next((s for s in uitvoer.scenarios if s.rol == "basis"), None)
    if invoer.opening.aandelen is None:
        return Maat(None, "onbeschikbaar", ("Aandelenstand op de peildatum ontbreekt.",))
    fcfe = basis.jaren[0].cash_fcfe if basis is not None and basis.jaren else None
    return _quotient(
        fcfe,
        invoer.p0 * invoer.opening.aandelen,
        "FCFE van Basis in jaar 1 ontbreekt.",
        "De beurswaarde (P0 maal aandelen) is niet positief.",
    )


def _bij_p0(
    p0: Decimal | None,
    waarden: dict[str, Decimal],
    laatste_jaar: str | None,
    p0_aandelen_reden: str | None,
    ev_bij_p0: Json,
) -> Document:
    """AF-12: K/W op boekjaarwinst met peildatumaandelen; EV/EBITDA op TTM, kwartaalbalans
    en peildatumaandelen, of volledig op het laatste boekjaar. Elke multiple noemt haar
    periode en de datum van haar aandelenstand."""
    if isinstance(ev_bij_p0, dict) and isinstance(reden := ev_bij_p0.get("aandelen_reden"), str):
        p0_aandelen_reden = reden
    bij_p0 = document_van(historische_multiples(p0, waarden, aandelen_reden=p0_aandelen_reden))
    if not isinstance(ev_bij_p0, dict):
        return bij_p0
    aandelen = getal(ev_bij_p0, "aandelen")
    peildatum = ev_bij_p0.get("peildatum") if aandelen is not None else None
    einde = ev_bij_p0.get("jaareinde")
    periode: Json = {"kind": "boekjaar", "label": laatste_jaar} if laatste_jaar else None
    kw = _object(bij_p0["kw"])
    if aandelen is not None:
        peil = historische_multiples(p0, {**waarden, "aandelen_uitstaand": aandelen})
        kw = document_van(peil.kw)
    elif kw["status"] == "bruikbaar":
        terugval = ev_bij_p0.get("aandelen_reden") or "geen aandelenstand op de peildatum"
        redenen = cast(list[Json], kw["redenen"])
        kw["redenen"] = [*redenen, f"aandelen per boekjaareinde {laatste_jaar}: {terugval}"]
    bij_p0["kw"] = {**kw, "periode": periode, "aandelen_datum": peildatum or einde}
    maat = _object(bij_p0["ev_ebitda"])
    aandelen_datum = einde
    kwartaalwaarden = ev_bij_p0.get("waarden")
    if isinstance(kwartaalwaarden, dict):
        grondslag = dict(waarden)
        grondslag.update({k: _decimaal(v, k) for k, v in kwartaalwaarden.items()})
        periode = ev_bij_p0.get("periode")
        aandelen_datum = peildatum
        if aandelen is not None:
            grondslag["aandelen_uitstaand"] = aandelen
        else:
            grondslag.pop("aandelen_uitstaand", None)
        reden = cast(str | None, ev_bij_p0.get("aandelen_reden"))
        maat = document_van(historische_multiples(p0, grondslag, aandelen_reden=reden).ev_ebitda)
    bij_p0["ev_ebitda"] = {**maat, "periode": periode, "aandelen_datum": aandelen_datum}
    return bij_p0


def _historie(
    rijen: Json,
    invoerwaarden: Document,
    uitvoer: Document,
    kasbasis: Json = None,
    ev_bij_p0: Json = None,
) -> Document:
    boekjaren: list[Json] = []
    kw_reeks: list[tuple[str, Decimal]] = []
    ev_reeks: list[tuple[str, Decimal]] = []
    omzet_ebit: list[tuple[str, Decimal | None, Decimal | None]] = []
    waarden: dict[str, Decimal] = Jaarwaarden()
    laatste_jaar = None
    p0_aandelen_reden = None
    vorig_einde: date | None = None
    for item in cast(list[Json], rijen):
        jaar = _object(item)
        laatste_jaar = str(jaar["jaar"])
        vorige = waarden
        waarden = Jaarwaarden(
            {pad: _decimaal(getal, pad) for pad, getal in _object(jaar["waarden"]).items()}
        )
        begin = date.fromisoformat(str(jaar["begin"]))
        direct = vorig_einde is not None and vorig_einde + timedelta(days=1) == begin
        vorig_einde = date.fromisoformat(str(jaar["einde"]))
        koers = jaar["koers"]
        leest("slotkoers", "alle_jaareinden")
        slotkoers = (
            _meetwaarde(_object(koers)["slotkoers"], "slotkoers") if koers is not None else None
        )
        aandelen_reden = cast(str | None, jaar.get("aandelen_reden"))
        p0_aandelen_reden = cast(str | None, jaar.get("p0_aandelen_reden")) or aandelen_reden
        multiples = historische_multiples(slotkoers, waarden, aandelen_reden=aandelen_reden)
        if multiples.kw.waarde is not None:
            kw_reeks.append((laatste_jaar, multiples.kw.waarde))
        if multiples.ev_ebitda.waarde is not None and multiples.ev_ebitda.status == "bruikbaar":
            ev_reeks.append((laatste_jaar, multiples.ev_ebitda.waarde))
        maatstaven = _jaarmaatstaven(
            waarden,
            vorige if direct else None,
            kasbasis.get(laatste_jaar) if isinstance(kasbasis, dict) else None,
        )
        omzet_ebit.append(
            (laatste_jaar, waarden.get("netto_omzet"), waarden.get("bedrijfsresultaat_ifrs"))
        )
        boekjaren.append(
            {
                "jaar": laatste_jaar,
                "begin": jaar["begin"],
                "einde": jaar["einde"],
                "koers": koers,
                "maatstaven": maatstaven,
                "multiples": document_van(multiples),
            }
        )
    p0 = multiplewaarde(invoerwaarden, "p0")
    bij_p0 = _bij_p0(p0, waarden, laatste_jaar, p0_aandelen_reden, ev_bij_p0)
    return {
        "status": "bruikbaar" if boekjaren else "niet van toepassing",
        "redenen": [] if boekjaren else ["Geen afgesloten boekjaar in het snapshot."],
        "boekjaren": boekjaren,
        "laatste_jaar": laatste_jaar,
        "kw_band": multipleband(kw_reeks),
        "ev_band": multipleband(ev_reeks),
        "rendement_op_kapitaal": rendement_op_kapitaal(waarden),
        "cyclus": cyclus(omzet_ebit),
        "bij_p0": bij_p0,
        "op_h": document_van(multiples_op_h(uitvoer, invoerwaarden, waarden)),
    }


def _zonevergelijking(
    uitvoer: Uitvoer, normen: Document, oudernormen: Json, zone: Document
) -> Document | None:
    if oudernormen is None:
        return None
    ouder = _object(oudernormen)
    if all(pad in ouder and ouder[pad] == normen.get(pad) for pad in ("q", "houdgrens")):
        return None
    if "houdgrens" in ouder and "q" in ouder:
        _, _, zone_ouder = beslis(
            uitvoer.gewogen,
            _decimaal(ouder["q"], "q"),
            _meetwaarde(ouder["houdgrens"], "houdgrens"),
        )
        oud = document_van(zone_ouder)
    else:
        oud = {"waarde": None, "status": "niet in deze versie", "redenen": []}
    return {
        "oud": {"normen": ouder, "modelzone": oud},
        "nieuw": {"normen": normen, "modelzone": zone},
    }


def _curve_status(reden: str) -> Document:
    return {**document_van(niet_van_toepassing(reden)), "punten": []}


def _curveanker(waarde: Decimal | None, verkoop: Maat, reden: str) -> Maat:
    if waarde is None:
        return niet_van_toepassing(reden)
    return Maat(waarde, verkoop.status, verkoop.redenen)


def curve_heeft_verkoopmaatstaf(grondslag: Document, basis: Document) -> bool:
    """Vergelijk de grondslagen van de opgeslagen curve en de basisverkoop op H."""
    bruggen = grondslag.get("netto_brug_op_h")
    horizon = basis.get("horizonbrug")
    aanname = basis.get("verkoopaanname")
    if not all(isinstance(w, dict) for w in (bruggen, horizon, aanname)):
        return False
    brug = cast(Horizonbrug, lees_object(Horizonbrug, horizon, "horizonbrug"))
    verkoop: Multipleverkoop
    if "p_fcfe" in _object(aanname):
        verkoop = cast(FcfeVerkoop, lees_object(FcfeVerkoop, aanname, "verkoopaanname"))
    elif brug.ev_posten is not None and "ev_ebitda" in _object(aanname):
        verkoop = cast(EvEbitdaVerkoop, lees_object(EvEbitdaVerkoop, aanname, "verkoopaanname"))
    else:
        return False
    noemer = _getal(grondslag.get("maatstaf_op_h"))
    netto = _getal(_object(bruggen).get("basis"))
    if noemer is None or noemer <= NUL or netto is None:
        return False
    with localcontext(Context(prec=34)):
        maatbasis = multiplebasis(brug, verkoop)
        if isinstance(maatbasis, Maat):
            return False
        kasstroom, correctie, aandelen = maatbasis
        return all(
            controle(naam, verwacht / aandelen, opgeslagen, "bedrag per aandeel").status
            == "geslaagd"
            for naam, verwacht, opgeslagen in (
                ("maatstaf op H", kasstroom, noemer),
                ("netto brug op H", correctie, netto),
            )
        )


def _curvegrondslag(uitvoer: Uitvoer) -> tuple[Decimal, dict[Scenariorol, Decimal]] | None:
    maatstaf_op_h = NUL
    netto_brug_op_h: dict[Scenariorol, Decimal] = {}
    for scenario in uitvoer.scenarios:
        if not scenario.gewicht and scenario.rol != "basis":
            continue
        aanname = scenario.verkoopaanname
        if not isinstance(aanname, EvEbitdaVerkoop | FcfeVerkoop):
            return None
        brug = scenario.horizonbrug
        maatbasis = multiplebasis(brug, aanname)
        if isinstance(maatbasis, Maat):
            return None
        kasstroom, correctie, aandelen = maatbasis
        netto_brug_op_h[scenario.rol] = correctie / aandelen
        if scenario.rol == "basis":
            maatstaf_op_h = kasstroom / aandelen
    return maatstaf_op_h, netto_brug_op_h


def _waarderingscurve(
    uitvoer: Uitvoer,
    invoer: Invoer,
    houdgrens: Decimal | None,
    historie: Document,
    *,
    met_eindmultiple: bool,
) -> Document:
    """Schaal volgens belief_results.derive_curve, op de gewogen AIMM-kasstromen."""
    grondslag = _curvegrondslag(uitvoer)
    if grondslag is None:
        return _curve_status(
            "Een positieve verkoopmaatstaf en netto brug per scenario zijn vereist."
        )
    noemer, bruggen = grondslag

    gewogen = uitvoer.gewogen
    if gewogen.verkoop.waarde is None:
        return {**document_van(gewogen.verkoop), "punten": []}
    operationeel = vast = NUL
    modelmultiple = NUL
    for scenario in uitvoer.scenarios:
        if scenario.rol not in bruggen:
            continue
        netto = bruggen[scenario.rol]
        verkoop = scenario.gekozen_verkoop.waarde
        if verkoop is None or verkoop < netto:
            return _curve_status(
                "Een verkoopwaarde of bruikbare netto brug per scenario ontbreekt."
            )
        operationeel += scenario.gewicht * (verkoop - netto)
        vast += scenario.gewicht * netto
        if scenario.rol == "basis":
            modelmultiple = (verkoop - netto) / noemer
    if modelmultiple <= NUL or operationeel <= NUL:
        return _curve_status("Een positieve operationele verkoopwaarde is vereist.")

    def omslag(norm: Decimal) -> Decimal | None:
        prijs = benodigde_verkoop(invoer.p0, gewogen.dividenden, norm)
        factor = (prijs - vast) / operationeel
        return factor * modelmultiple if Decimal(".05") <= factor <= 10 else None

    koop = omslag(invoer.q)
    houd = omslag(houdgrens) if houdgrens is not None else None
    basis = next(s for s in uitvoer.scenarios if s.rol == "basis")
    fundamenteel = basis.eindmultiple.waarde
    if not met_eindmultiple:
        # Herhaal het v16-anker met de oorspronkelijke brug per aandeel en statusgrondslag.
        prijs = basis.waardering.p_h.waarde
        fundamenteel = None if prijs is None else (prijs - bruggen["basis"]) / noemer
    ev_verkoop = isinstance(basis.verkoopaanname, EvEbitdaVerkoop)
    nu = (
        multiplewaarde(historie, "bij_p0", "ev_ebitda", "waarde")
        if ev_verkoop
        else uitvoer.p_fcfe_toets.multiple
    )
    bandlaag = multiplewaarde(historie, "ev_band", "laag") if ev_verkoop else None
    bandhoog = multiplewaarde(historie, "ev_band", "hoog") if ev_verkoop else None
    band: Document = document_van(niet_van_toepassing("Geen vergelijkbare historische band."))
    historisch: tuple[Decimal, ...] = ()
    if bandlaag is not None and bandhoog is not None:
        historisch = (bandlaag, bandhoog)
        band = {"laag": bandlaag, "hoog": bandhoog, "status": "bruikbaar", "redenen": []}
    onder = min(x for x in (modelmultiple, nu, houd, *historisch) if x is not None)
    boven = max(x for x in (modelmultiple, nu, koop, fundamenteel, *historisch) if x is not None)
    laag = max(Decimal(".05") * modelmultiple, Decimal(floor(onder - 1)))
    hoog = min(10 * modelmultiple, Decimal(ceil(boven + Decimal("1.5"))))
    if laag >= hoog:
        return _curve_status("Geen bereik binnen schaalfactor 0,05 tot 10.")
    veelvouden = {
        laag,
        hoog,
        modelmultiple,
        *(Decimal(i) / 4 for i in range(ceil(laag * 4), floor(hoog * 4) + 1)),
        *(x for x in (nu, houd, koop) if x is not None and laag <= x <= hoog),
    }
    punten: list[Json] = []
    for multiple in sorted(veelvouden):
        factor = multiple / modelmultiple
        prijs = factor * operationeel + vast
        verkoopmaat = (
            Maat(prijs, gewogen.verkoop.status, gewogen.verkoop.redenen)
            if prijs >= NUL
            else Maat(None, "onbeschikbaar", ("De geschaalde verkoopprijs is negatief.",))
        )
        horizon, _ = horizonrendement(invoer.p0, invoer.q, gewogen.dividenden, verkoopmaat)
        punten.append({"multiple": multiple, "factor": factor, "irr": document_van(horizon.irr)})
    return {
        "status": gewogen.verkoop.status,
        "redenen": list(gewogen.verkoop.redenen),
        "domein": [laag, hoog],
        "ankers": document_van(
            {
                "model": Maat(modelmultiple, gewogen.verkoop.status, gewogen.verkoop.redenen),
                "nu": _curveanker(
                    nu, gewogen.verkoop, "Een vergelijkbare huidige multiple ontbreekt."
                ),
                "q": _curveanker(
                    koop, gewogen.verkoop, "Geen omslag voor q binnen schaalfactor 0,05 tot 10."
                ),
                "houdgrens": _curveanker(
                    houd,
                    gewogen.verkoop,
                    "Houdgrens uitgeschakeld."
                    if houdgrens is None
                    else "Geen omslag voor de houdgrens binnen schaalfactor 0,05 tot 10.",
                ),
                "fundamenteel": _curveanker(
                    fundamenteel,
                    gewogen.verkoop,
                    "Economische verkoopwaarde van het basispad ontbreekt.",
                ),
            }
        ),
        "historische_band": band,
        "punten": punten,
    }


def _waardering(
    uitvoer: Uitvoer, invoer: Invoer, houdgrens: Decimal | None, houdprijs: Maat
) -> Document:
    gewogen = uitvoer.gewogen
    q_grens = gewogen.koopgrens
    waarden = [(s.gewicht, s.waardering.v0) for s in uitvoer.scenarios if s.gewicht > NUL]
    ontbrekend = next((maat for _, maat in waarden if maat.waarde is None), None)
    redenen = tuple(
        dict.fromkeys(
            f"{s.rol}: {r}"
            for s in uitvoer.scenarios
            if s.gewicht > NUL
            for r in s.waardering.v0.redenen
        )
    )
    v0 = ontbrekend or Maat(
        sum((gewicht * maat.waarde for gewicht, maat in waarden if maat.waarde is not None), NUL),
        "conditioneel" if redenen else "bruikbaar",
        redenen,
    )
    verkoop = gewogen.verkoop
    totaalrendement = (
        verkoop
        if verkoop.waarde is None
        else Maat(
            (sum(gewogen.dividenden, NUL) + verkoop.waarde) / invoer.p0 - EEN,
            verkoop.status,
            verkoop.redenen,
        )
    )
    verkoop_q = Maat(
        benodigde_verkoop(invoer.p0, gewogen.dividenden, invoer.q)
        if q_grens.status == "bruikbaar"
        else None,
        q_grens.status,
        q_grens.redenen,
    )
    verkoop_houd = Maat(
        benodigde_verkoop(invoer.p0, gewogen.dividenden, houdgrens)
        if houdgrens is not None and houdprijs.status == "bruikbaar"
        else None,
        houdprijs.status,
        houdprijs.redenen,
    )
    omslag_houd = (
        gewogen_omslagmultiple(
            replace(invoer, q=houdgrens), uitvoer.scenarios, houdprijs, gewogen.dividenden
        )
        if houdgrens is not None and houdprijs.status == "bruikbaar"
        else houdprijs
    )
    return {
        "gewogen_v0": document_van(v0),
        "afstand_gewogen_v0": document_van(grensafstand(v0, invoer.p0)),
        "totaalrendement_h": document_van(totaalrendement),
        "benodigde_verkoop_q": document_van(verkoop_q),
        "benodigde_verkoop_houdgrens": document_van(verkoop_houd),
        "omslagmultiple_houdgrens": document_van(omslag_houd),
    }


KWALITEIT_HISTORIE = ("rendement_op_kapitaal", "cyclus")
KWALITEIT_JAAR = ("kasconversie", "fcf_per_aandeel")


def bereken_run(
    invoer: Invoer,
    opgelost: Document,
    *,
    rekenversie: int = CALCULATION_VERSION,
    met_eindmultiple: bool = True,
    met_kwaliteit: bool = True,
) -> Document:
    with localcontext(Context(prec=34)):
        basis = bereken(invoer, rekenversie=rekenversie)
        invoerwaarden = _object(opgelost["waarden"])
        normen = alle_normen(invoerwaarden)
        houdgrens = _meetwaarde(normen["houdgrens"], "houdgrens")
        gewogen = basis.gewogen
        toets, houdprijs, zone = beslis(gewogen, invoer.q, houdgrens)
        extra = _object(opgelost["aanvullend"])
        herkomst = _object(opgelost["herkomst"])
        valuta = _object(herkomst["p0"]).get("valuta")
        koersdatum = date(invoer.peildatum.jaar, invoer.peildatum.maand, invoer.peildatum.dag)
        limiet = basis.stress.positielimiet
        modelzone = document_van(zone)
        vergelijking = _zonevergelijking(basis, normen, opgelost.get("oudernormen"), modelzone)
        uitvoer = document_van(basis)
        if not met_eindmultiple:
            for scenario in cast(list[Document], uitvoer["scenarios"]):
                scenario.pop("eindmultiple")
        verdeling = stock_distribution(basis.scenarios, gewogen.irr)
        historie = _historie(
            extra["historie"],
            invoerwaarden,
            uitvoer,
            extra.get("historische_kasbasis"),
            extra.get("ev_bij_p0"),
        )
        if not met_kwaliteit:
            # Herhaal de uitvoervorm van vóór de kwaliteitsmaatstaven.
            for veld in KWALITEIT_HISTORIE:
                historie.pop(veld)
            for jaar in cast(list[Document], historie["boekjaren"]):
                for veld in KWALITEIT_JAAR:
                    cast(Document, jaar["maatstaven"]).pop(veld)
        waardering = _waardering(basis, invoer, houdgrens, houdprijs)
        if "advies_aannames" in opgelost:
            _object(waardering["gewogen_v0"])["met_aanname"] = True  # scenario's
            _object(_object(historie["op_h"])["ev_ebitda"])["met_aanname"] = True
            bij_p0 = historie.get("bij_p0")
            if isinstance(bij_p0, dict) and isinstance(bij_p0.get("ev_ebitda"), dict):
                ev = _object(bij_p0["ev_ebitda"])
                ev["met_aanname"] = "p0" in _object(opgelost["advies_aannames"]) or (
                    ev.get("aandelen_datum") == opgelost.get("snapshot_peildatum")
                    and "ontbrekende_invoer.aandelen_uitstaand" in herkomst
                )
        return {
            **uitvoer,
            "gevoeligheidsraster": raster(invoer, houdgrens),
            "omslaggewicht": omslaggewicht(invoer, basis, houdgrens),
            "broncontrole": broncontrole(invoer, zone, houdgrens, herkomst),
            "houdgrens": document_van(
                Maat(houdgrens, "bruikbaar", ())
                if houdgrens is not None
                else Maat(None, "niet van toepassing", ("Houdgrens uitgeschakeld.",))
            ),
            "houdprijs": document_van(houdprijs),
            "modelzone": modelzone,
            "q_toets": document_van(toets),
            "zonevergelijking": vergelijking,
            "grensafstanden": {
                "koopgrens": document_van(grensafstand(gewogen.koopgrens, invoer.p0)),
                "houdprijs": document_van(grensafstand(houdprijs, invoer.p0)),
            },
            "uitkeringsrendement": uitkeringsrendement(
                extra.get("uitkeringen"),
                invoer.p0,
                valuta,
                koersdatum,
                _object(herkomst["p0"]).get("omrekening"),
                getal(_object(extra.get("ev_bij_p0") or {}), "aandelen"),
            ),
            "alternatieven": alternatieven(
                extra.get("alternatieven"), invoer.h, koersdatum, gewogen, valuta
            ),
            "gewicht_verliesscenarios": verdeling["loss_share"],
            "modelverdeling": verdeling,
            "positielimiet": document_van(
                Maat(limiet, basis.stress.verlies_p0.status, basis.stress.verlies_p0.redenen)
                if limiet is not None
                else Maat(
                    None,
                    "niet van toepassing",
                    basis.stress.verlies_p0.redenen
                    or ("Verliesbudget of concentratiegrens ontbreekt.",),
                )
            ),
            "gevoeligheden": _gevoeligheden(
                invoer, extra.get("gevoeligheden"), houdgrens, herkomst
            ),
            "historie": historie,
            "kasbrugtoets": kasbrugtoets(invoer, uitvoer, extra, herkomst),
            "kasrendement_j1": document_van(kasrendement_j1(basis, invoer)),
            "waardering": {
                **waardering,
                "curve": _waarderingscurve(
                    basis, invoer, houdgrens, historie, met_eindmultiple=met_eindmultiple
                ),
            },
        }
