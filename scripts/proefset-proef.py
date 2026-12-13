"""Ketenproef over de proefset (spec ketenproef-proefset), in de api-container.

Doorloopt per aandeel de route van de UI via de API: aanmaken uit /securities/search,
rapportage-identiteit, Bedrijfsdata importeren, Rapportages zoeken, Bevestiging, snapshot,
eerste analyse en rapport. Elke stap heeft een tijdslimiet; een weigering, fout of
tijdsoverschrijding beëindigt alleen dat aandeel. Daarna het verslag dekking.md op stdout, elke
regel met voorvoegsel `DEKKING `.

Argumenten: inhoud van scripts/proefset.tsv, codes van --alleen (komma's, leeg = alle), datum
van de proef (peildatum van het snapshot), bronversie, aantal aandelen naast elkaar.
"""

# ruff: noqa: S310, PLR0912, PLR0913, PLR0915 — vaste lokale API; proefscript in één bestand

import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, InvalidOperation

from aimm.analytics.leesbehoefte import LEESBEHOEFTE

ROOT = "http://127.0.0.1:8000/api/v1/securities"
HEADERS = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
# Tijdslimiet per stap in seconden. Importeren wacht ook op het importslot van andere aandelen;
# Rapportages zoeken en de eerste analyse zijn AI-beurten (proef 2: 30-45 minuten per aandeel).
LIMIET = {
    "aanmaken": 300,
    "identiteit": 600,
    "importeren": 3600,
    "rapportages": 5400,
    "bevestiging": 300,
    "snapshot": 1800,
    "analyse": 5400,
    "rapport": 2700,
}
STAPPEN = tuple(LIMIET)
# Begin van de EODHD-identifier, zoals verify-financials-buiten-modelvorm-live.sh en de andere
# live-proeven; met de proefdag zou de identifier niet gelden op de laatste slotkoers.
GELDIG_VANAF = "2020-01-01"
BRONNAAM = {"esef": "ESEF", "sec": "SEC", "document": "document", "eodhd": "EODHD"}
TOLERANTIE = Decimal("0.005")  # tussen bronnen mag een waarde 0,5% afwijken (workflow.md)

VERPLICHT = [r for r in LEESBEHOEFTE if r.verplicht]
KWALITEIT = [r.begrip for r in VERPLICHT if r.periode == "laatste_boekjaar"]
PRIJS = [r.begrip for r in VERPLICHT if r.periode != "laatste_boekjaar"]

_print = threading.Lock()


def log(*delen):
    with _print:
        print(*delen, flush=True)


class Stop(Exception):  # noqa: N818 — de eindstand van één aandeel, geen programmafout
    def __init__(self, stap, melding):
        super().__init__(melding)
        self.stap, self.melding = stap, melding


class ApiFoutError(Exception):
    def __init__(self, status, melding):
        super().__init__(melding)
        self.status = status


def call(method, path, body=None, *, timeout=180, raw=False):
    data = None if body is None else json.dumps(body).encode()
    headers = HEADERS | ({"Content-Type": "application/json"} if data is not None else {})
    request = urllib.request.Request(ROOT + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            content = answer.read()
            if raw:
                return answer.headers.get("Content-Type"), content
            return json.loads(content) if content else None
    except urllib.error.HTTPError as error:
        tekst = error.read().decode("utf-8", "replace")
        try:
            detail = json.loads(tekst).get("detail", tekst)
        except ValueError, AttributeError:
            detail = tekst
        if not isinstance(detail, str):
            detail = json.dumps(detail, ensure_ascii=False)
        raise ApiFoutError(error.code, f"HTTP {error.code}: {detail.strip()[:600]}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise ApiFoutError(
            None, f"geen antwoord van de API ({type(error).__name__}: {error})"
        ) from None


class Aandeel:
    def __init__(self, naam, code, uitdagingen):
        self.naam, self.code, self.uitdagingen = naam, code, uitdagingen
        self.id = self.isin = self.bedrijf = None
        self.stap = "aanmaken"
        self.eind = None  # (stap, melding) bij een stop
        self.meldingen = []  # (stap, informatieve melding); een fout is een Stop
        self.snapshot = None
        self.analyse = "niet gestart"
        self.opening = "—"
        self.rapport = False
        self.duur = 0.0
        self.stapduur = {}

    # --- hulpfuncties per stap ---
    def begin(self, stap):
        self.stap = stap
        self.deadline = time.monotonic() + LIMIET[stap]
        self.t_stap = time.monotonic()
        log(f"{self.code} STAP {stap}")

    def rest(self, standaard=180):
        over = self.deadline - time.monotonic()
        if over <= 0:
            raise Stop(self.stap, f"tijdslimiet van {LIMIET[self.stap] // 60} minuten overschreden")
        return max(5, min(standaard, over))

    def wacht(self, seconden):
        self.rest()
        time.sleep(min(seconden, max(0, self.deadline - time.monotonic())))

    def api(self, method, path, body=None, *, timeout=180, raw=False, bezet_opnieuw=False):
        while True:
            try:
                return call(method, path, body, timeout=self.rest(timeout), raw=raw)
            except ApiFoutError as error:
                if bezet_opnieuw and error.status == 409:
                    log(f"{self.code} {self.stap}: importslot bezet, opnieuw over 10 s")
                    self.wacht(10)
                    continue
                raise

    def melding(self, tekst):
        self.meldingen.append((self.stap, tekst))
        log(f"{self.code} MELDING {self.stap}: {tekst}")

    def pad(self, rest=""):
        return f"/{self.id}{rest}"


# --- de stappen van de UI ---


def aanmaken(a):
    a.begin("aanmaken")
    gevonden = None
    ticker = a.code.rsplit(".", 1)[0]
    for q in dict.fromkeys((a.code, ticker)):
        if len(q) < 2:
            continue
        for match in a.api("GET", "/search?" + urllib.parse.urlencode({"q": q}))["matches"]:
            for listing in match["listings"]:
                if (
                    listing["provider"] == "eodhd"
                    and listing["provider_code"].upper() == a.code.upper()
                ):
                    gevonden = gevonden or (match, listing)
        if gevonden:
            break
    if gevonden is None:
        raise Stop("aanmaken", f"/securities/search vindt geen notering met EODHD-code {a.code}")
    match, listing = gevonden
    ontbreekt = [k for k in ("symbol", "currency", "quote_unit") if not listing[k]]
    if ontbreekt or not match["name"].strip():
        raise Stop("aanmaken", "zoekresultaat zonder " + ", ".join(ontbreekt or ["naam"]))
    mic = listing["mic"]
    if not mic:
        query = urllib.parse.urlencode({"code": listing["provider_code"]})
        mic = a.api("GET", "/search/mic?" + query)["mic"]
    security = a.api(
        "POST",
        "",
        {
            "company_name": match["name"],
            "name": match["name"],
            "isin": match["isin"],
            "share_class": "Gewoon",
            "listings": [
                {
                    "exchange": mic,
                    "symbol": listing["symbol"],
                    "currency": listing["currency"],
                    "quote_unit": listing["quote_unit"],
                    "provider_identifiers": [
                        {
                            "provider": "eodhd",
                            "code": listing["provider_code"],
                            # Zoals de andere live-proeven: geldig over de hele historie, ook
                            # op de handelsdag van de laatste slotkoers vóór de proefdag.
                            "valid_from": GELDIG_VANAF,
                            "valid_until": None,
                        }
                    ],
                }
            ],
        },
    )
    a.id, a.isin, a.bedrijf = security["id"], match["isin"], match["name"]
    log(f"DOSSIER {a.code} {a.id}")
    log(f"{a.code} aangemaakt: {match['name']} {match['isin']} {mic} {listing['currency']}")


def identiteit(a):
    a.begin("identiteit")
    uitkomst = a.api("POST", a.pad("/reporting-identity/establish"), timeout=300)
    if uitkomst["status"] == "choice":
        search = uitkomst["search"]
        gekozen, listing_id = search["preselected"], search["preselected_listing_id"]
        if not (gekozen and listing_id):
            raise Stop(
                "identiteit",
                f"de rapportage-identiteit vraagt een keuze uit "
                f"{len(search['candidates'])} kandidaten zonder voorselectie",
            )
        # Zoals Inrichten: de voorselectie van de API bevestigen.
        a.api(
            "POST",
            a.pad("/reporting-identity"),
            {"listing_id": listing_id, "provider": gekozen["provider"], "code": gekozen["code"]},
        )
        status = "confirmed"
    else:
        status = uitkomst["status"]
    a.esef = status == "confirmed"
    log(f"{a.code} rapportage-identiteit: {'ESEF' if a.esef else 'zonder ESEF'}")


def importeren(a):
    a.begin("importeren")

    # Zoals Bedrijfsdata de onderdelen na elkaar. Een weigering of fout beëindigt het aandeel
    # (spec, resultaat 2); `stop` geeft de melding van de API of de importstatus door.
    def stop(tekst):
        raise Stop("importeren", tekst)

    for dataset in ("eod", "div", "splits", "fundamentals"):
        try:
            status = a.api(
                "POST", a.pad(f"/imports/eodhd/{dataset}"), timeout=300, bezet_opnieuw=True
            )
        except ApiFoutError as error:
            stop(f"EODHD {dataset}: {error}")
        if status["last_failure"]:
            stop(f"EODHD {dataset}: {status['last_failure'].get('error') or 'mislukt'}")
    try:
        sec = a.api("POST", a.pad("/imports/sec"), timeout=600, bezet_opnieuw=True)
    except ApiFoutError as error:
        stop(f"SEC: {error}")
    # "geen CIK" of "geen 10-K" is geen fout: SEC is dan niet van toepassing.
    log(f"{a.code} SEC: {sec['message'] or 'geïmporteerd'}")
    if a.esef:
        try:
            esef = a.api("POST", a.pad("/imports/esef"), timeout=1800, bezet_opnieuw=True)
        except ApiFoutError as error:
            stop(f"ESEF: {error}")
        if not esef["outcomes"]:
            stop(f"ESEF: {esef['message'] or 'het register gaf geen rapportages'}")
        fouten = [
            o["error"] or o["record"].get("error") or "jaarverslag mislukt"
            for o in esef["outcomes"]
            if o["error"] or (o["record"] and o["record"]["outcome"] == "failed")
        ]
        if fouten:
            stop(
                f"ESEF: {len(fouten)} van {len(esef['outcomes'])} jaarverslagen mislukt: "
                + "; ".join(dict.fromkeys(fouten))
            )
        log(f"{a.code} ESEF: {len(esef['outcomes'])} jaarverslagen")
    try:
        taak = a.api("POST", a.pad("/marktimports"))
        while taak["status"] == "bezig":
            a.wacht(5)
            taak = a.api("GET", a.pad(f"/marktimports/{taak['id']}"))
    except ApiFoutError as error:
        stop(f"marktimport: {error}")
    if taak["status"] == "mislukt":
        stop(f"marktimport mislukt: {taak['reden'] or 'zonder reden'}")
    if taak["status"] == "deels mislukt":
        if not alleen_niet_geleverd(taak["reden"]):
            # Een leveranciersfout, weigering, ongeldig antwoord of mislukte wisselkoers.
            stop(f"marktimport deels mislukt: {taak['reden'] or 'zonder reden'}")
        # Alleen marktbegrippen zonder geleverde waarde: geen verplichte begrippen
        # (LEESBEHOEFTE); Inrichten telt Marktgegevens niet mee en het snapshot volgt toch
        # (company-data.tsx). De melding blijft zichtbaar in de oorzaken.
        a.melding(f"marktimport deels mislukt: {taak['reden']}")
    else:
        log(f"{a.code} marktimport: {taak['status']}")


# De reden per marktbegrip als de zoekbeurt niets leverde (application/marktgegevens.py,
# `_begrippen`); elke andere reden is een fout.
_NIET_GELEVERD = re.compile(r"[^:;]+: Geen (actuele )?waarde met bron geleverd")


def alleen_niet_geleverd(reden):
    """Of elke deelreden van een deels mislukte marktimport 'geen waarde geleverd' is."""
    delen = [d.strip() for d in (reden or "").split("; ")]
    return bool(reden) and all(_NIET_GELEVERD.fullmatch(d) for d in delen)


def rapportages(a):
    a.begin("rapportages")
    zoekrun = a.api("POST", a.pad("/report-searches"))
    while zoekrun["status"] == "bezig":
        a.wacht(15)
        zoekrun = a.api("GET", a.pad("/report-searches/latest"))
    uitkomsten = {}
    for kandidaat in zoekrun["candidates"]:
        uitkomsten[kandidaat["outcome"]] = uitkomsten.get(kandidaat["outcome"], 0) + 1
    log(
        f"{a.code} zoekrun {zoekrun['status']}: {len(zoekrun['periods'])} perioden, "
        f"kandidaten {uitkomsten}"
    )
    if zoekrun["status"] == "mislukt":
        raise Stop(
            "rapportages", f"Rapportages zoeken mislukt: {zoekrun['reason'] or 'zonder reden'}"
        )
    if zoekrun["reason"]:
        # Bij `gereed` een toelichting ("niets te zoeken", of een bron die faalde terwijl een
        # volgende verder kon): informatief, het aandeel gaat door.
        a.melding(f"Rapportages zoeken: {zoekrun['reason']}")
    # Uitlezen en cijfers lezen lopen op de achtergrond; klaar als twee lezingen na elkaar
    # niets meer bezig zien (tussen extractie en cijferrun zit een kort moment zonder run).
    rustig = 0
    while rustig < 2:
        documenten = a.api("GET", a.pad("/documents"))
        bezig = [
            d
            for d in documenten
            if (d["extraction"] and d["extraction"]["status"] == "bezig")
            or (d["figures"] and d["figures"]["status"] == "bezig")
        ]
        rustig = 0 if bezig else rustig + 1
        if rustig < 2:
            a.wacht(20)
    fouten = []
    for d in documenten:
        naam = d.get("title") or d.get("filename") or "document"
        if d["extraction"] and d["extraction"]["status"] in ("mislukt", "geen_tekst"):
            fouten.append(
                f"uitlezen {d['extraction']['status']}: {d['extraction']['reason'] or naam}"
            )
        if d["figures"] and d["figures"]["status"] == "mislukt":
            fouten.append(f"cijfers lezen mislukt: {d['figures']['reason'] or naam}")
    if fouten:
        raise Stop(
            "rapportages",
            f"{len(fouten)} van {len(documenten)} documenten: " + "; ".join(dict.fromkeys(fouten)),
        )
    gelezen = sum(1 for d in documenten if d["figures"] and d["figures"]["status"] == "gereed")
    log(f"{a.code} documenten: {len(documenten)}, cijfers gelezen: {gelezen}")


def bevestiging(a):
    a.begin("bevestiging")
    rijen = a.api("GET", a.pad("/confirmation"))["rows"]
    aandacht = [r for r in rijen if r.get("attention")]
    log(
        f"{a.code} Bevestiging: {len(rijen)} regels, {sum(1 for r in rijen if r.get('required'))} "
        f"verplicht, {len(aandacht)} met aandacht"
    )


def snapshot(a, datum):
    a.begin("snapshot")
    a.snapshot = a.api("POST", a.pad("/snapshots"), {"reference_date": datum}, timeout=1800)
    log(
        f"{a.code} snapshot {a.snapshot['id']} op {datum}: {a.snapshot['outcome']}, "
        f"buiten de modelvorm: {a.snapshot['model_scope_reason'] or 'nee'}"
    )


def analyse(a):
    a.begin("analyse")
    try:
        start = a.api("POST", a.pad("/eerste-analyse"), {"horizon": 5})
    except ApiFoutError as error:
        a.analyse = f"geweigerd: {error}"
        raise
    a.analyse = "bezig"
    while True:
        a.wacht(15)
        opdracht = a.api("GET", a.pad("/eerste-analyse"))["opdracht"]
        if opdracht and opdracht["id"] == start["id"] and opdracht["status"] != "bezig":
            break
    if opdracht["status"] != "gereed" or not opdracht["run_id"]:
        a.analyse = f"mislukt: {opdracht['reden'] or 'zonder reden'}"
        raise Stop("analyse", opdracht["reden"] or "eerste analyse mislukt zonder reden")
    a.analyse = "gereed" + (f" ({opdracht['reden']})" if opdracht["reden"] else "")
    a.run_id = opdracht["run_id"]
    detail = a.api("GET", a.pad(f"/analyses/{a.run_id}"))
    a.opening = openingstekst(detail)
    log(f"{a.code} eerste analyse {a.run_id}: {a.analyse}; opening {a.opening}")


def openingstekst(detail):
    opening = detail.get("openingsdatum") or {}
    if not opening:
        return "onbekend (de analyse noemt geen openingsdatum)"
    bronnen = []
    for veld in ("cash", "bruto_schuld", "werkkapitaal"):
        for bron in (detail.get("openingsherkomst") or {}).get(veld, {}).get("bronnen") or []:
            naam = BRONNAAM.get(str(bron.get("bron")), str(bron.get("bron")))
            if naam not in bronnen:
                bronnen.append(naam)
    datum = opening.get("datum") or "onbekend"
    return f"{datum} ({opening.get('soort')}; {', '.join(bronnen) or 'bron onbekend'})"


def rapport(a):
    a.begin("rapport")
    # Het advies volgt vanzelf op de eerste analyse; het rapport leest het nieuwste advies.
    while True:
        opdracht = a.api("GET", a.pad(f"/analyses/{a.run_id}")).get("aanbevelingsopdracht")
        if not opdracht or opdracht["status"] != "bezig":
            break
        a.wacht(15)
    if opdracht is None:
        a.analyse += "; geen advies"
    else:
        a.analyse += f"; advies {opdracht['status']}"
        if opdracht["status"] == "mislukt":
            raise Stop("rapport", f"advies mislukt: {opdracht['reden'] or 'zonder reden'}")
    soort, inhoud = a.api("GET", a.pad(f"/analyses/{a.run_id}/rapport.pdf"), raw=True)
    if soort != "application/pdf" or not inhoud.startswith(b"%PDF"):
        raise Stop("rapport", f"rapport.pdf gaf {soort} in plaats van een PDF")
    a.rapport = True
    log(f"{a.code} rapport.pdf: {len(inhoud)} bytes")


def doorloop(a, datum):
    t0 = time.monotonic()
    try:
        for stap in (aanmaken, identiteit, importeren, rapportages, bevestiging):
            stap(a)
            a.stapduur[a.stap] = time.monotonic() - a.t_stap
        snapshot(a, datum)
        a.stapduur[a.stap] = time.monotonic() - a.t_stap
        analyse(a)
        a.stapduur[a.stap] = time.monotonic() - a.t_stap
        rapport(a)
        a.stapduur[a.stap] = time.monotonic() - a.t_stap
    except Stop as stop:
        a.eind = (stop.stap, stop.melding)
    except ApiFoutError as error:
        a.eind = (a.stap, str(error))
    except Exception as error:  # een onverwacht antwoord beëindigt alleen dit aandeel
        a.eind = (a.stap, f"onverwacht antwoord ({type(error).__name__}: {error})")
    if a.eind:
        a.stapduur.setdefault(a.stap, time.monotonic() - a.t_stap)
    a.duur = time.monotonic() - t0
    log(
        f"{a.code} EINDSTAND {'klaar' if a.eind is None else a.eind[0] + ': ' + a.eind[1]} "
        f"na {duur(a.duur)} ({', '.join(f'{s} {duur(t)}' for s, t in a.stapduur.items())})"
    )


# --- verslag ---


def duur(seconden):
    minuten = round(seconden / 60)
    return f"{minuten // 60} u {minuten % 60:02d} min" if minuten >= 60 else f"{minuten} min"


def cel(tekst):
    return str(tekst).replace("|", "\\|").replace("\n", " ")


def getal(waarde, valuta=None):
    try:
        d = Decimal(str(waarde))
    except InvalidOperation:
        return str(waarde)
    tekst = (
        f"{d:,.0f}".replace(",", ".") if abs(d) >= 1000 else f"{d.normalize():f}".replace(".", ",")
    )
    return f"{tekst} {valuta}" if valuta else tekst


def algemeen(tekst, a):
    """De melding zonder aandeelnamen, getallen en datums, zodat gelijke oorzaken samenvallen."""
    for naam in {a.naam, a.bedrijf, a.code, a.isin}:
        if naam:
            tekst = re.sub(r"(?<!\w)" + re.escape(naam) + r"(?!\w)", "<aandeel>", tekst, flags=re.I)
    ticker = a.code.rsplit(".", 1)[0]
    if len(ticker) >= 2:
        tekst = re.sub(r"(?<!\w)" + re.escape(ticker) + r"(?!\w)", "<aandeel>", tekst)
    tekst = re.sub(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", "<id>", tekst, flags=re.I)
    tekst = re.sub(r"\d{4}-\d{2}-\d{2}([T ][0-9:.]+(Z|[+-]\d{2}:?\d{2})?)?", "<datum>", tekst)
    tekst = re.sub(r"\d+([.,]\d+)*", "<n>", tekst)
    return re.sub(r"\s+", " ", tekst).strip()


def zelfde(waarde, combinatie):
    if waarde["concept"] != combinatie["concept"]:
        return False
    if combinatie["period"]:
        return (
            bool(waarde["period"])
            and waarde["period"]["label"] == combinatie["period"]["label"]
            and waarde["period"]["kind"] == combinatie["period"]["kind"]
        )
    return combinatie["on_date"] is not None and waarde["on_date"] == combinatie["on_date"]


# De meldingen van besluit D2 in het snapshot (evidence/completeness.py, `_confirmation` en
# `_within_source`): "<bron> <waarde> <eenheid> telt; <bron> wijkt af: <waarde> <eenheid>" en
# "<bron> verschilt onderling: <waarde> <eenheid>, …". Een bron kan "correctie op <bron>" heten.
_BRON = r"((?:correctie op )?(?:ESEF|SEC|EODHD|document))"
_WAARDE = r"(-?\d[\d.]*(?:E[+-]?\d+)?) (\S+?)"
_TELT = re.compile(_BRON + " " + _WAARDE + " telt(?=;|$)")
_WIJKT_AF = re.compile(_BRON + " wijkt af: " + _WAARDE + "(?=;|$)")
_ONDERLING = re.compile(_BRON + r" verschilt onderling: ([^;]+)")


def conflict(waarde):
    """Een conflict zoals Evidence het meldt: een bron wijkt af van de getelde waarde, of de
    waarden binnen één bron die niet telt verschillen onderling."""
    melding = (waarde or {}).get("notice") or ""
    return " wijkt af: " in melding or " verschilt onderling: " in melding


def afwijkingen(waarde):
    """Per afwijkende bronwaarde uit de melding: (leidende bron, leidende waarde, afwijkende
    bron, afwijkende waarde, eenheid, verschil in procent, soort)."""
    melding = waarde.get("notice") or ""
    telt = _TELT.search(melding)
    if telt:
        leidend, basis = telt.group(1), Decimal(telt.group(2))
    else:
        bronnen = waarde["sources"]
        leidend = BRONNAAM.get(bronnen[0]["source"], "?") if bronnen else "?"
        basis = Decimal(str(waarde["value"]))
    andere = [(m[1], m[2], m[3], "wijkt af") for m in _WIJKT_AF.finditer(melding)]
    for m in _ONDERLING.finditer(melding):
        for deel in m[2].split(", "):
            gevonden = re.fullmatch(_WAARDE, deel.strip())
            if gevonden:
                andere.append((m[1], gevonden[1], gevonden[2], "verschilt onderling"))
    paren = []
    for bron, tekst, eenheid, soort in andere:
        ander = Decimal(tekst)
        verschil = None if basis == 0 else (ander - basis) / abs(basis) * 100
        paren.append((leidend, basis, bron, ander, eenheid, verschil, soort))
    return paren


def dekking(a):
    """Per verplicht begrip: (leidende bron, status, waarde, redenen, beschikbaar). `beschikbaar`
    volgt de volledigheidscontrole van het snapshot; `status` toont daarnaast een conflict."""
    if a.snapshot is None or a.snapshot["model_scope_reason"]:
        return {}
    uitkomst = {}
    for begrip in KWALITEIT + PRIJS:
        combinaties = [
            c
            for c in a.snapshot["completeness"]
            if c["concept"] == begrip and c["obligation"] in ("V", "V*")
        ]
        waarden = [w for w in a.snapshot["values"] for c in combinaties if zelfde(w, c)]
        waarde = waarden[0] if waarden else None
        bron = (
            BRONNAAM.get(waarde["sources"][0]["source"], "?")
            if waarde and waarde["sources"]
            else (waarde["origin"] if waarde else "—")
        )
        redenen = "; ".join(
            r for c in combinaties if c["status"] != "beschikbaar" for r in c["reasons"]
        )
        if not combinaties:
            status, redenen = "ontbreekt", "het snapshot vraagt dit begrip niet als verplicht"
        elif any(c["status"] == "conflicterend" for c in combinaties) or (
            all(c["status"] == "beschikbaar" for c in combinaties) and conflict(waarde)
        ):
            status = "conflict"
        elif all(c["status"] == "beschikbaar" for c in combinaties):
            status = "beschikbaar"
        else:
            status = "ontbreekt"
            redenen = redenen or "; ".join(sorted({c["status"] for c in combinaties}))
        beschikbaar = bool(combinaties) and all(c["status"] == "beschikbaar" for c in combinaties)
        uitkomst[begrip] = (bron, status, waarde, redenen, beschikbaar)
    return uitkomst


def oorzaken(stap, tekst, a):
    """De afzonderlijke oorzaken in een melding: (sleutel, context, informatief). Een deels
    mislukte marktimport noemt per marktbegrip een reden ("<begrip>: <reden>; …"); elke reden is
    een eigen oorzaak, met het begrip als context, los van de andere deelredenen."""
    markt = re.fullmatch(r"marktimport deels mislukt: (.+)", tekst, flags=re.S)
    if not markt:
        return [(f"{stap}: {algemeen(tekst, a)}", None, False)]
    uitkomst = []
    for deel in markt[1].split("; "):
        begrip, _, reden = deel.strip().partition(": ")
        if not reden:
            begrip, reden = None, deel.strip()
        sleutel = f"{stap}: marktimport deels mislukt: {algemeen(reden, a)}"
        uitkomst.append((sleutel, begrip, bool(_NIET_GELEVERD.fullmatch(deel.strip()))))
    return uitkomst


def verslag(aandelen, datum, bronversie):
    regels = []
    schrijf = regels.append
    gedekt = {a.code: dekking(a) for a in aandelen}
    klaar = sum(1 for a in aandelen if a.eind is None)
    schrijf(f"# Ketenproef over de proefset — {datum}")
    schrijf("")
    schrijf(
        f"Bronversie `{bronversie}`; {len(aandelen)} aandelen, {klaar} klaar met rapport. "
        f"Verplichte begrippen uit `LEESBEHOEFTE`: {len(VERPLICHT)} "
        f"({len(KWALITEIT)} kwaliteit, {len(PRIJS)} prijs). Snapshots op {datum}."
    )
    schrijf("")
    schrijf("## Per aandeel")
    schrijf("")
    schrijf(
        "| Aandeel | Code | Eindstand | Verplicht beschikbaar | Ontbrekend verplicht | "
        "Afwijkingen tussen bronnen | Opening | Analyse | Rapport | Duur |"
    )
    schrijf("|---|---|---|---|---|---|---|---|---|---|")
    for a in aandelen:
        eind = "klaar" if a.eind is None else f"{a.eind[0]}: {a.eind[1]}"
        if a.snapshot is None:
            beschikbaar = ontbrekend = afwijkend = "— (geen snapshot)"
        else:
            afwijkend = str(sum(1 for w in a.snapshot["values"] if conflict(w)))
            if a.snapshot["model_scope_reason"]:
                beschikbaar = f"0 van 0 (buiten de modelvorm: {a.snapshot['model_scope_reason']})"
                ontbrekend = "—"
            else:
                d = gedekt[a.code]
                beschikbaar = f"{sum(1 for v in d.values() if v[4])} van {len(VERPLICHT)}"
                ontbrekend = ", ".join(b for b, v in d.items() if not v[4]) or "geen"
        schrijf(
            f"| {cel(a.naam)} | {a.code} | {cel(eind)} | {cel(beschikbaar)} | {cel(ontbrekend)} | "
            f"{afwijkend} | {cel(a.opening)} | {cel(a.analyse)} | {'ja' if a.rapport else 'nee'} | "
            f"{duur(a.duur)} |"
        )
    schrijf("")
    schrijf("## Dekking per analysedoel")
    schrijf("")
    schrijf(
        "Per cel de leidende bron en de status: beschikbaar, ontbreekt of conflict (bronnen wijken "
        "meer dan 0,5% af; de leidende telt). `n.v.t.`: buiten de modelvorm; `—`: geen snapshot."
    )
    for titel, begrippen in (
        ("Kwaliteit: de stromen van het laatste boekjaar", KWALITEIT),
        (
            "Prijs: de balans per jaareinde, `aandelen_uitstaand` en `slotkoers` op de peildatum",
            PRIJS,
        ),
    ):
        schrijf("")
        schrijf(f"### {titel}")
        schrijf("")
        schrijf("| Begrip | " + " | ".join(a.code for a in aandelen) + " |")
        schrijf("|---|" + "---|" * len(aandelen))
        for begrip in begrippen:
            cellen = []
            for a in aandelen:
                if a.snapshot is None:
                    cellen.append("—")
                elif a.snapshot["model_scope_reason"]:
                    cellen.append("n.v.t.")
                else:
                    bron, status, _, _, _ = gedekt[a.code][begrip]
                    cellen.append(
                        status if status == "ontbreekt" and bron == "—" else f"{bron} · {status}"
                    )
            schrijf(f"| `{begrip}` | " + " | ".join(cellen) + " |")
        totaal = []
        for a in aandelen:
            if a.snapshot is None:
                totaal.append("—")
            elif a.snapshot["model_scope_reason"]:
                totaal.append("n.v.t.")
            else:
                n = sum(1 for b in begrippen if gedekt[a.code][b][1] == "beschikbaar")
                totaal.append(f"{n} van {len(begrippen)}")
        schrijf("| **Beschikbaar en eenduidig** | " + " | ".join(totaal) + " |")
    schrijf("")
    schrijf("## Conflicten")
    schrijf("")
    conflicten = []
    for a in aandelen:
        for begrip, (_, status, waarde, _, _) in gedekt[a.code].items():
            if status == "conflict" and waarde:
                paren = afwijkingen(waarde)
                if not paren:
                    conflicten.append((a, begrip, waarde, None))
                for paar in paren:
                    conflicten.append((a, begrip, waarde, paar))
    if not conflicten:
        schrijf("Geen verplicht begrip met een conflict.")
    else:
        schrijf(
            "| Aandeel | Begrip | Leidende bron en waarde | Afwijkende bron en waarde | Verschil |"
        )
        schrijf("|---|---|---|---|---|")
        for a, begrip, waarde, paar in conflicten:
            if paar is None:
                schrijf(f"| {cel(a.naam)} | `{begrip}` | {cel(waarde['notice'])} | | |")
                continue
            leidend, basis, bron, ander, eenheid, verschil, soort = paar
            procent = "—" if verschil is None else f"{verschil:+.1f}%".replace(".", ",")
            schrijf(
                f"| {cel(a.naam)} | `{begrip}` | {leidend} {getal(basis, eenheid)} | "
                f"{bron} {getal(ander, eenheid)} ({soort}) | {procent} |"
            )
    schrijf("")
    schrijf("## Oorzaken")
    schrijf("")
    schrijf(
        "Gegroepeerd zonder aandeelnamen, getallen en datums; meeste aandelen eerst. "
        "Achter elk aandeel de uitdagingen uit `scripts/proefset.tsv`."
    )

    def groepen(titel, items):
        """`items`: (sleutel, aandeel, context); elk aandeel telt één keer per sleutel, met de
        context (betrokken marktbegrippen) als toelichting."""
        schrijf("")
        schrijf(f"### {titel}")
        schrijf("")
        per = {}
        for sleutel, a, context in items:
            contexten = per.setdefault(sleutel, {}).setdefault(a, [])
            if context and context not in contexten:
                contexten.append(context)
        if not per:
            schrijf("Geen.")
            return
        for i, (sleutel, groep) in enumerate(
            sorted(per.items(), key=lambda kv: (-len(kv[1]), kv[0])), 1
        ):
            namen = "; ".join(
                f"{g.naam} ({g.code}: {g.uitdagingen}"
                + (f"; begrippen: {', '.join(c)}" if c else "")
                + ")"
                for g, c in groep.items()
            )
            schrijf(
                f"{i}. **{cel(sleutel)}** — {len(groep)} "
                f"{'aandeel' if len(groep) == 1 else 'aandelen'}: {cel(namen)}"
            )

    weigeringen, meldingen = [], []
    for a in aandelen:
        if a.eind:
            for sleutel, context, informatief in oorzaken(*a.eind, a):
                # Een niet-geleverde marktwaarde naast de echte weigering stopte het aandeel niet.
                (meldingen if informatief else weigeringen).append((sleutel, a, context))
        for stap, tekst in a.meldingen:
            meldingen += [(sleutel, a, context) for sleutel, context, _ in oorzaken(stap, tekst, a)]
    groepen("Weigeringen: de stap waar het aandeel stopte", weigeringen)
    groepen("Meldingen onderweg: de proef ging door", meldingen)
    groepen(
        "Ontbrekende verplichte begrippen, per begrip en melding",
        [
            (f"{begrip}: {algemeen(redenen, a) or 'zonder melding'}", a, None)
            for a in aandelen
            for begrip, (_, status, _, redenen, _) in gedekt[a.code].items()
            if status == "ontbreekt"
        ],
    )
    groepen(
        "Conflicten, per begrip en bronpaar",
        [
            (
                f"{begrip}: {paar[0]} leidend, {paar[2]} {paar[6]}"
                if paar
                else f"{begrip}: conflict zonder leesbare bronwaarden in de melding",
                a,
                None,
            )
            for a, begrip, _, paar in conflicten
        ],
    )
    return regels


def main():
    tsv, alleen, datum, bronversie, parallel = sys.argv[1:6]
    regels = [r.split("\t") for r in tsv.splitlines()[1:] if r.strip()]
    set_ = {r[1]: Aandeel(*r[:3]) for r in regels}
    codes = [c.strip() for c in alleen.split(",") if c.strip()] if alleen else list(set_)
    # Een code buiten proefset.tsv draait mee met de code als naam (zo toetst de proef een
    # onbekende EODHD-code).
    aandelen = [set_.get(c) or Aandeel(c, c, "buiten de proefset") for c in dict.fromkeys(codes)]
    log(
        f"PROEFSET {len(aandelen)} aandelen, {parallel} naast elkaar: "
        f"{', '.join(a.code for a in aandelen)}"
    )
    with ThreadPoolExecutor(max_workers=max(1, int(parallel))) as pool:
        list(pool.map(lambda a: doorloop(a, datum), aandelen))
    for regel in verslag(aandelen, datum, bronversie):
        log("DEKKING " + regel)
    log(
        f"PROEFSET KLAAR {sum(1 for a in aandelen if a.eind is None)} van {len(aandelen)} "
        "aandelen klaar"
    )


main()
