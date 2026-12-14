#!/bin/sh
# Live-proef van kwartaalopening-uit-kwartaalbericht, alleen op aanvraag of bij de acceptatie,
# met de code van deze werkboom; nooit aimm-dev. Twee betaalde EODHD-requests (fundamentals en
# slotkoersen); Claude leest met CLAUDE_CODE_OAUTH_TOKEN uit de omgeving (het token gaat alleen naar de api).
#
# 1. Maakt ASML aan (EODHD ASML.AS, ESEF 724500Y6DUVHQD6OXN27) en importeert fundamentals,
#    slotkoersen en de ESEF-filings, zoals de normale import. Levert EODHD `accountsPayable` per
#    2026-09-30 inmiddels, dan meldt het log de bronwijziging en slaat de proef het
#    kwartaalbericht over.
# 1b. Voegt het ESEF-jaarverslag 2025 (XHTML van filings.xbrl.org) via de URL-route toe en laat
#    de cijferrun het als jaarverslag lezen (documentketen 4a). Het log noemt per tekstbegrip
#    (guidance, kapitaalbeleid, hoofdrisicos) het aantal citaten van de lezer en elk geweigerd
#    citaat met reden.
# 2. Voegt via de URL-route de ASML Financial Statements US GAAP Q3 2026 (EX-99.3 bij de 6-K
#    van 14 oktober 2026, sec.gov) toe en laat de cijferrun het als kwartaalbericht lezen. Het
#    log noemt de vraag naar schulden aan leveranciers per kwartaaleinde en per vraag het
#    antwoord van de lezer (aantal voorstellen en reden).
# 3. Legt de vier verplichte marktbegrippen vast (scripts/marktbegrippen-proef.py, zoals de
#    Ahold-keten) en maakt een snapshot op vandaag. Met een documentwaarde noemt het log die met citaat, de
#    opening op 2026-09-30, de TTM-omzet, een latere slotkoers, kapitaalbeleid en hoofdrisico's
#    met citaat en vindplaats (TEKST) en guidance als beschikbaar met citaat uit het jaarverslag
#    2025, ook naast het nieuwere kwartaalbericht zonder vooruitblik (GUIDANCE, besluit D2). Een
#    tekstbegrip zonder citaat uit stap 1b is een melding (MELDING ontbreekt), geen afwijking. Het
#    log noemt belastinglast en afschrijvingen 2025 met de bron die telt en de melding bij een
#    verschil (BRON), en per TTM-begrip de waarde, de EODHD-kwartaalsom, de jaarwaarde 2025 die
#    telt, de EODHD-jaarwaarde en de melding, getoetst op de grondslag van het boekjaar (TTM,
#    ttm-op-grondslag-boekjaar, 0,5%); een TTM die de jaarsomtoets afwijst, met de nagerekende
#    jaarsom van de EODHD-kwartalen 2025 en de EODHD-jaarwaarde. Zonder documentwaarde logt de
#    proef de BRONBEPERKING en opent het snapshot toch op 2026-09-30 (werkkapitaalpost-uit-
#    jaarbalans): kas 8.030,9 mln van de EODHD-kwartaalbalans en schulden aan leveranciers
#    3.521,8 mln per 2025-12-31 uit de jaarbalans (elk 0,5%), met TTM-omzet.
# 4. Start een eerste analyse op dat snapshot (route van `eersteanalyse` in de Ahold-keten,
#    echt model) en logt de opening, de herkomst van het werkkapitaal en de link; het
#    werkkapitaal is werkkapitaalratio * opening.omzet uit dezelfde runinvoer (0,5%), en
#    EV/EBITDA bij P0 is EV / (TTM-EBIT + TTM-afschrijvingen) uit dezelfde runinvoer (0,5%).
# 5. Wacht op de aanbeveling die na de eerste analyse vanzelf start (documentketen 4b). Het log
#    noemt voor de eerste analyse en de aanbeveling het aantal meegegeven passages naast het
#    aantal unieke vindplaatsen van snapshotcitaten (gelijk), het aantal zoekruns vóór de eerste
#    analyse en na de aanbeveling (gelijk) en per adviesbron of de bronpassage een snapshotcitaat
#    bevat (allemaal ja).
# Met --acceptatie blijft de omgeving draaien voor de eigenaar: ASML → Analyses.
#
# Gebruik:
#   EODHD_API_KEY=… CLAUDE_CODE_OAUTH_TOKEN=… [AIMM_CONTACT=…]
#       sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh [--acceptatie]
set -u
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh [--acceptatie]' >&2; exit 2 ;;
esac
. "$(dirname "$0")/live-sleutel.sh"
live_key=${EODHD_API_KEY:-$(live_sleutel EODHD_API_KEY)}
live_token=${CLAUDE_CODE_OAUTH_TOKEN:-$(live_sleutel CLAUDE_CODE_OAUTH_TOKEN)}
if [ -z "$live_key" ] || [ -z "$live_token" ]; then
    echo "Geweigerd: EODHD_API_KEY of CLAUDE_CODE_OAUTH_TOKEN ontbreekt; er is niets gestart." >&2
    exit 2
fi
verify_name=verify-kwartaalopening-uit-kwartaalbericht-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$live_key
CLAUDE_CODE_OAUTH_TOKEN=$live_token
AIMM_AI_PROVIDER=claude
export EODHD_API_KEY CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER
unset AIMM_CLAUDE_MODEL AIMM_CODEX_VERSION AIMM_CLAUDE_VERSION AIMM_CODEX_VOLUME AIMM_CODEX_EXTERNAL

body='{"company_name":"ASML Holding N.V.","name":"ASML","isin":"NL0010273215","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"ASML","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"eodhd","code":"ASML.AS","valid_from":"2020-01-01"},{"provider":"esef","code":"724500Y6DUVHQD6OXN27","valid_from":"2020-01-01"}]}]}'
# Het ESEF-jaarverslag 2025 van ASML (report_url van filing 23718 op filings.xbrl.org, 47 MB).
jaarverslag=https://filings.xbrl.org/724500Y6DUVHQD6OXN27/2025-12-31/ESEF/NL/0/asml-2025-12-31-1-en/reports/asml-2025-12-31-1-en.xhtml
# De 6-K van 14 oktober 2026 met de kwartaalstukken over Q3 2026.
filing=https://www.sec.gov/Archives/edgar/data/937966/000162828026065813
filing_index=$filing/0001628280-26-065813-index.htm

scratch=$(mktemp -d "$root/artifacts/.$verify_name-XXXXXX")
cat >"$scratch/proef.py" <<'PYTHON'
import json, os, re, sys, time, urllib.request
from datetime import UTC, datetime
from uuid import UUID

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_ai_settings, load_settings

KWARTAAL = "2026-09-30"
modus, args = sys.argv[1], sys.argv[2:]
root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}

def zoekruns():
    """Het aantal zoekruns van dit effect, ook ingehaalde (documentketen 4b)."""
    from sqlalchemy import text
    with runtime._sessions.begin() as session:
        return session.execute(text("SELECT count(*) FROM evidence.report_searches"
                                    " WHERE security_id = :id"), {"id": security_id}).scalar_one()

def call(path, data=None):
    request = urllib.request.Request(root + path, headers=headers
        | ({} if data is None else {"Content-Type": "application/json"}),
        data=None if data is None else json.dumps(data).encode())
    with urllib.request.urlopen(request, timeout=300) as answer:
        return json.load(answer)

if modus == "effect":
    print("EFFECT", call("", json.loads(args[0]))["id"], flush=True)
    sys.exit()

def exhibit(index_html, base):
    """De EX-99.3 uit de filingindex: de rij met documenttype EX-99.3, anders de rij met
    omschrijving Financial Statements US GAAP; nooit op de bestandsnaam."""
    rows = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", index_html, re.S | re.I):
        cells = [re.sub(r"<[^>]+>|&nbsp;", " ", c).strip()
                 for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S | re.I)]
        link = re.search(r'href="([^"]+\.htm)"', row, re.I)
        if link and len(cells) >= 4:
            rows.append((cells[1], cells[3], link.group(1)))
    by_type = [href for description, kind, href in rows if kind.upper() == "EX-99.3"]
    by_text = [href for description, kind, href in rows
               if re.search(r"financial statements.*us\W*gaap", description, re.I)]
    found = by_type or by_text
    if len(found) != 1:
        raise SystemExit("geen eenduidige EX-99.3 in de filingindex: "
                         + "; ".join(f"{d} | {k} | {h}" for d, k, h in rows))
    href = found[0]
    return "https://www.sec.gov" + href if href.startswith("/") else base + "/" + href

if modus == "exhibit":
    # De filingindex (HTML) met documenttype en omschrijving per bestand; het contactadres
    # van de api is de User-Agent.
    agent = {"User-Agent": "AIMM " + os.environ["AIMM_CONTACT"]}
    with urllib.request.urlopen(urllib.request.Request(args[1], headers=agent),
                                timeout=60) as answer:
        print("EXHIBIT", exhibit(answer.read().decode("utf-8", "replace"), args[0]), flush=True)
    sys.exit()

security_id = UUID(args[0])
base = "/" + args[0]
runtime = Runtime(load_settings(), ai=load_ai_settings())
now = lambda: datetime.now(UTC)

if modus == "lees":
    # Toegevoegd als presentatie (geen automatische run), dan als kwartaalbericht of
    # jaarverslag (args[2]) door de gewone cijferrun gelezen; de lezer van de api logt de vraag.
    soort = args[2] if len(args) > 2 else "kwartaalbericht"
    document = call(base + "/documents/url", {"url": args[1], "source_type": "presentatie"})
    document_id = UUID(document["id"])
    print("DOCUMENT", document_id, flush=True)
    for _ in range(240):
        gelezen = next(d for d in call(base + "/documents") if d["id"] == str(document_id))
        status = (gelezen.get("extraction") or {}).get("status")
        if status not in (None, "bezig"):
            break
        time.sleep(5)
    print("EXTRACTIE", status, flush=True)
    assert status == "gereed", status
    use_cases.set_document_source(runtime.evidence, security_id, document_id, soort, None)

    class Lezer:
        provider = runtime.figure_reader.provider
        def read(self, request):
            for q in request.questions:
                if q.period.endswith("-Q3") or q.end.isoformat() == KWARTAAL:
                    print("VRAAG", q.concept, q.period, "einde", q.end, "begin", q.start, flush=True)
            for concept, _ in request.texts:
                print("TEKSTVRAAG", concept, flush=True)
            reading = runtime.figure_reader.read(request)
            for concept, _ in request.texts:
                print("LEZER-TEKST", concept, "citaten",
                      sum(1 for q in reading.quotes if q.concept == concept),
                      "· reden", reading.reason or "geen reden opgegeven", flush=True)
            # Per gestelde Q3-vraag wat de lezer teruggaf, zodat een afwijking haar oorzaak toont.
            for q in request.questions:
                if q.period.endswith("-Q3") or q.end.isoformat() == KWARTAAL:
                    eigen = [p for p in reading.proposals if (p.concept, p.period) == (q.concept, q.period)]
                    print("LEZER", q.concept, q.period, "voorstellen", len(eigen),
                          "· other_company", reading.other_company, "· reden", reading.reason or "geen reden opgegeven",
                          "· kolommen", [p.column for p in eigen] or "-",
                          "· passages", len(request.pages), flush=True)
            return reading

    run = use_cases.start_figure_run(runtime.evidence, security_id, document_id,
                                     runtime.figure_reader.provider, now())
    klaar = use_cases.run_figure_run(runtime.securities, runtime.evidence, Lezer(), security_id,
        document_id, run.id, now, recovery=runtime.figure_run_recovery)
    assert klaar is not None, "run ingehaald"
    print("RUN", klaar.id, klaar.status, klaar.accepted, klaar.rejected, klaar.reason, flush=True)
    for r in klaar.rejections:
        print("AFGEWEZEN", r.concept, r.period, r.position, r.reason, flush=True)
    view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, now())
    for row in view.overview.rows:
        if row.unit == "tekst":
            eigen = [v.observation for v in row.values
                     if v.observation is not None and v.observation.document_id == document_id]
            for o in eigen:
                print("BEVESTIGING-TEKST", row.concept, row.status, "citaten", o.value, "positie",
                      o.position, "· CITAAT", " ".join((o.quote or "").split())[:200], flush=True)
        for v in row.values:
            o = v.observation
            if o is not None and o.document_id == document_id and o.period_kind == "kwartaal":
                citaat = " ".join((o.quote or "").split())
                print("BEVESTIGING", row.concept, o.period_label, o.period_end, o.value, o.currency,
                      "positie", o.position, "· CITAAT", citaat, flush=True)
    runtime.dispose()
    sys.exit()

TTM = ("netto_omzet", "bedrijfsresultaat_ifrs", "afschrijvingen_amortisatie",
       "capex_totaal", "aandelengebaseerde_beloning")

def ttm_waarde(snapshot, begrip, dag):
    """De TTM van `begrip` in het snapshot: op de peildatum, zonder periode, uit EODHD."""
    ttm = [v for v in snapshot["values"] if v["concept"] == begrip and v["on_date"] == dag
           and v["period"] is None and v["sources"][0]["source"] == "eodhd"]
    return ttm[0] if len(ttm) == 1 else None

def binnen(waarde, verwacht):
    return abs(waarde - verwacht) <= abs(verwacht) * 0.005

JAARSOM = "kwartaalsom wijkt meer dan 0,5% af van boekjaar 2025 in dezelfde levering"

def levering_kwartalen():
    """De EODHD-kwartaalstromen uit de nieuwste fundamentals-levering van ASML.AS, genormaliseerd
    zoals de import: per begrip (kwartaalsleutel, waarde)."""
    from sqlalchemy import text
    from aimm.evidence.normalization import normalize
    with runtime._engine.connect() as verbinding:
        payload = verbinding.execute(text(
            "SELECT payload::text FROM evidence.deliveries WHERE provider = 'eodhd' AND "
            "provider_code = 'ASML.AS' AND dataset = 'fundamentals' "
            "ORDER BY fetched_at DESC LIMIT 1")).scalar_one()
    kwartalen = {}
    for f in normalize("fundamentals", payload, "EUR").financials:
        if f.period_kind == "kwartaal":
            kwartalen.setdefault(f.concept, []).append((f.provider_key.isoformat(), float(f.value)))
    return kwartalen

def ttm_toets(begrip, snapshot, rows, dag, kwartalen):
    """Regel 1: de TTM is de kwartaalsom maal telt / EODHD-jaar 2025 met een melding die bron,
    beide jaarwaarden en de factor noemt; binnen 0,5% of als EODHD telt de som zonder melding.
    Een TTM ontbreekt alleen terecht als de jaarsomtoets haar afwijst: de som van de vier
    EODHD-kwartalen van boekjaar 2025 wijkt dan meer dan 0,5% af van de EODHD-jaarwaarde.
    Elke andere ontbrekende TTM of jaarwaarde is een afwijking."""
    from aimm.evidence.contracts import SOURCE_NAMES
    ttm = ttm_waarde(snapshot, begrip, dag)
    jaar = [v for v in snapshot["values"] if v["concept"] == begrip and v["period"] is not None
            and v["period"]["label"] == "2025"]
    bevestiging = next((r for r in rows if r["concept"] == begrip and r["period"] is not None
                        and r["period_label"] == "2025"), None)
    eodhd = [v for v in (bevestiging or {}).get("values") or [] if v["source"] == "eodhd"]
    if ttm is None:
        redenen = [r for c in snapshot["completeness"] if c["concept"] == begrip
                   and c["on_date"] == dag for r in c.get("reasons") or []]
        regel = ("ontbreekt", "; ".join(redenen) or "-")
        if not any(JAARSOM in r for r in redenen) or len(jaar) != 1 or len(eodhd) != 1:
            return (*regel, "afwijking: TTM ontbreekt zonder afwijzing door de jaarsomtoets")
        periode = jaar[0]["period"]
        binnen_jaar = [w for k, w in kwartalen.get(begrip, [])
                       if periode["start"] <= k <= periode["end"]]
        jaar_eodhd = float(eodhd[0]["value"])
        jaarsom = sum(binnen_jaar)
        goed = len(binnen_jaar) == 4 and not binnen(jaarsom, jaar_eodhd)
        return (*regel, "· jaarsom", jaarsom, "kwartalen", len(binnen_jaar), "eodhd", jaar_eodhd,
                "ok" if goed else "afwijking: de jaarsomtoets wijst deze TTM niet terecht af")
    waarde, som = float(ttm["value"]), float(ttm["sources"][0]["value"])
    melding = ttm.get("notice")
    regel = (waarde, "kwartaalsom", som)
    if len(jaar) != 1 or len(eodhd) != 1:
        return (*regel, "· MELDING", melding or "-",
                "afwijking: jaarwaarde 2025 die telt of EODHD-jaarwaarde 2025 ontbreekt")
    bron, telt, jaar_eodhd = jaar[0]["sources"][0]["source"], float(jaar[0]["value"]), float(eodhd[0]["value"])
    regel = (*regel, "telt", telt, bron, "eodhd", jaar_eodhd, "· MELDING", melding or "-")
    factor = telt / jaar_eodhd
    if bron == "eodhd" or binnen(jaar_eodhd, telt):
        goed = melding is None and waarde == som
        return (*regel, "ok" if goed else "afwijking: verwacht de kwartaalsom zonder melding")
    genoemd = re.search(r"(\S+) telt (-?[0-9.E+-]+), EODHD-jaarwaarde (-?[0-9.E+-]+), "
                        r"factor (-?[0-9]+(?:\.[0-9]+)?)", melding or "")
    goed = (binnen(waarde, som * factor) and genoemd is not None
            and genoemd.group(1) == SOURCE_NAMES[bron]
            and binnen(float(genoemd.group(2)), telt)
            and binnen(float(genoemd.group(3)), jaar_eodhd)
            and abs(float(genoemd.group(4)) - factor) <= 0.0001)
    return (*regel, "factor", round(factor, 4),
            "ok" if goed else f"afwijking: verwacht {som * factor} met melding van {SOURCE_NAMES[bron]}")

if modus == "snapshot":
    dag = now().date().isoformat()
    made = call(base + "/snapshots", {"reference_date": dag})
    snapshot = call(base + "/snapshots/" + made["id"])
    print("SNAPSHOT", snapshot["id"], "peildatum", dag, flush=True)
    posten = ("liquide_middelen", "bruto_schuld_totaal", "voorraden", "handelsvorderingen",
              "schulden_aan_leveranciers")
    eindes = [v["on_date"] for v in snapshot["values"]
              if v["concept"] == "liquide_middelen" and v["period"] is None and v["on_date"] < dag]
    jaareinde = max(eindes) if eindes else None
    # Per post op de peildatum haar balansmoment: het kwartaal, of bij een werkkapitaalpost uit
    # de jaarbalans het boekjaareinde.
    moment = {}
    for v in snapshot["values"]:
        if v["unit"] == "tekst":
            for s in v["sources"]:
                print("TEKST", v["concept"], "document", s.get("document_id") or "-",
                      s["source_path"], "· CITAAT",
                      " ".join((s.get("quote") or "").split())[:200], flush=True)
        if v["concept"] == "slotkoers":
            print("SLOTKOERS", v["sources"][0]["on_date"], v["value"], v["currency"], flush=True)
        if v["on_date"] != dag or v["period"] is not None:
            continue
        datums = {s["on_date"] for s in v["sources"]}
        if len(datums) != 1 or datums.pop() not in (KWARTAAL, jaareinde):
            continue
        moment[v["concept"]] = v["sources"][0]["on_date"]
        for s in v["sources"]:
            citaat = " ".join((s.get("quote") or "").split())
            print("OPENING", s["on_date"], v["concept"], v["value"], v["currency"], "bron",
                  s["source"], s["source_path"],
                  "· CITAAT " + citaat if s["source"] == "document" else "", flush=True)
    # De openingsdatum zoals de analyse haar leest: kas en schuld per kwartaal, de
    # werkkapitaalposten per kwartaal of uit de jaarbalans; anders het laatste boekjaareinde.
    if (set(moment) >= set(posten) and moment["liquide_middelen"] == KWARTAAL
            and moment["bruto_schuld_totaal"] == KWARTAAL):
        print("OPENINGSDATUM", KWARTAAL, "kwartaal", flush=True)
    else:
        print("OPENINGSDATUM", jaareinde or "-", "boekjaareinde", flush=True)
        for c in snapshot["completeness"]:
            if c["concept"] == "schulden_aan_leveranciers" and c["on_date"] == dag:
                print("OPENINGSREDEN", "; ".join(c.get("reasons") or []) or "-", flush=True)
    # Guidance uit het jaarverslag telt ook naast het nieuwere kwartaalbericht zonder
    # vooruitblik (besluit D2): de status en reden uit het snapshot.
    for c in snapshot["completeness"]:
        if c["concept"] == "guidance":
            print("GUIDANCE", c["status"], "; ".join(c.get("reasons") or []) or "-", flush=True)
    # Besluit D2: per begrip de bron die telt (de eerste waarde) en de melding bij een verschil.
    rows = call(base + "/confirmation")["rows"]
    for row in rows:
        if row["concept"] in ("belastinglast", "afschrijvingen_amortisatie") and (
            row["period_label"] == "2025" and row["period"] is not None and row["values"]
        ):
            telt = row["values"][0]
            print("BRON", row["concept"], "2025", telt["value"], telt["currency"], "bron",
                  telt["source"], "· MELDING", row["notice"] or "-", flush=True)
    # ttm-op-grondslag-boekjaar: per TTM-begrip de waarde, de EODHD-kwartaalsom, de jaarwaarde
    # 2025 die telt (snapshot), de EODHD-jaarwaarde (bevestiging) en de melding, getoetst
    # volgens regel 1 (0,5%). Bij ASML heeft elk jaarpaar dezelfde valuta en hetzelfde teken:
    # een TTM ontbreekt alleen terecht door de beschermde jaarsomtoets.
    kwartalen = levering_kwartalen()
    for begrip in TTM:
        print("TTM", begrip, *ttm_toets(begrip, snapshot, rows, dag, kwartalen), flush=True)
    runtime.dispose()
    sys.exit()

if modus == "analyse":
    # Route van de stap `eersteanalyse` in verify-ahold-keten-live.sh: het nieuwste snapshot,
    # nog geen analyse; dan de eerste analyse zoals de knop in de browser haar start.
    stand = call(base + "/eerste-analyse")
    assert stand["snapshot_id"] == args[1] and not call(base + "/analyses"), stand
    zoekruns_voor = zoekruns()
    start = call(base + "/eerste-analyse", {"horizon": 5})
    einde = time.monotonic() + 3600
    while time.monotonic() < einde:
        opdracht = call(base + "/eerste-analyse")["opdracht"]
        if opdracht["id"] == start["id"] and opdracht["status"] != "bezig":
            break
        time.sleep(15)
    else:
        sys.exit("de eerste analyse duurde langer dan een uur")
    print("EERSTE ANALYSE", opdracht["status"], opdracht["reden"], "run", opdracht["run_id"],
          flush=True)
    print("EERSTE-ANALYSE-OPDRACHT", start["id"], flush=True)
    assert opdracht["status"] == "gereed" and opdracht["run_id"], opdracht
    print("ANALYSE", opdracht["run_id"], flush=True)
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(UUID(opdracht["run_id"]))
    opgelost = run.opgeloste_invoer
    assert str(run.snapshot_id) == args[1], run.snapshot_id
    start = opgelost["openingsdatum"]
    print("RUN-OPENING", start["datum"], start["soort"], flush=True)
    herkomst = opgelost["herkomst"].get("opening.werkkapitaal") or {}
    werkkapitaal = opgelost["waarden"]["opening"].get("werkkapitaal")
    print("WERKKAPITAAL", werkkapitaal, "· REGEL", herkomst.get("regel") or "-",
          "· VOORBEHOUD", herkomst.get("voorbehoud") or "-", flush=True)
    # Een kwartaalopening volgt werkkapitaalratio * opening.omzet uit dezelfde runinvoer.
    ratio = opgelost["basislijn"]["werkkapitaalratio"].get("waarde")
    omzet = opgelost["waarden"]["opening"].get("omzet")
    if None not in (werkkapitaal, ratio, omzet):
        verwacht = float(ratio) * float(omzet)
        afwijking = abs(float(werkkapitaal) - verwacht) / abs(verwacht)
        print("WERKKAPITAAL-RATIO", ratio, "x", omzet, "=", verwacht,
              "ok" if afwijking <= 0.005 else f"afwijking {afwijking:.4f}", flush=True)
    # kasbasis-uit-de-standaard: voor het laatste boekjaar de kasbasis, de gerealiseerde vrije
    # kasstroom, de kasconversie en de kasbrugtoets. ASML 2025 (snapshot dc5b8083, 0,5%): kasbasis
    # waar met IFRS 16.50(a), FCF 13.826,5 - 2.710,4 - 114,5 - 88,7 = 10.912,9 mln, kasconversie
    # 10.912,9 / 10.213,0.
    historie = run.uitvoer.get("historie") or {}
    jaar = historie.get("laatste_jaar")
    basis = (opgelost["aanvullend"].get("historische_kasbasis") or {}).get(jaar) or {}
    maat = next((b["maatstaven"] for b in historie.get("boekjaren") or [] if b["jaar"] == jaar), {})
    fcf, conversie = maat.get("cash_fcf") or {}, maat.get("kasconversie") or {}
    brug = run.uitvoer.get("kasbrugtoets") or {}
    goed = (jaar == "2025" and basis.get("leasebetalingen_buiten_cfo") is True
            and "IFRS 16.50(a)" in str(basis.get("vindplaats"))
            and fcf.get("waarde") is not None and binnen(float(fcf["waarde"]), 10912.9e6)
            and conversie.get("waarde") is not None
            and binnen(float(conversie["waarde"]), 10912.9 / 10213.0))
    print("KASBASIS", jaar, basis.get("leasebetalingen_buiten_cfo"), "·", basis.get("vindplaats") or "-",
          "· FCF", fcf.get("waarde"), "· KASCONVERSIE", conversie.get("waarde"),
          conversie.get("redenen") or "", "· KASBRUG", brug.get("status"), brug.get("redenen") or "",
          "ok" if goed else "afwijking", flush=True)
    # ttm-op-grondslag-boekjaar: EV/EBITDA bij P0 rekent op TTM (periode ttm) en is EV /
    # (TTM-EBIT + TTM-afschrijvingen) met de TTM-waarden uit het snapshot van de run; de run
    # neemt diezelfde waarden over (0,5%). EV = P0 x aandelen + bruto schuld - kas - beleggingen
    # + minderheidsbelangen uit dezelfde runinvoer.
    ev = (run.uitvoer.get("historie") or {}).get("bij_p0", {}).get("ev_ebitda") or {}
    periode = (ev.get("periode") or {}).get("kind")
    p0 = opgelost["waarden"].get("p0")
    bij_p0 = opgelost["aanvullend"].get("ev_bij_p0") or {}
    kwartaal = bij_p0.get("waarden") or {}
    rijen = opgelost["aanvullend"].get("historie") or []
    grondslag = {**(rijen[-1]["waarden"] if rijen else {}), **kwartaal,
                 "aandelen_uitstaand": bij_p0.get("aandelen")}
    snapshot = call(base + "/snapshots/" + args[1])
    dag = opgelost["snapshot_peildatum"]
    ttm = {b: ttm_waarde(snapshot, b, dag)
           for b in ("bedrijfsresultaat_ifrs", "afschrijvingen_amortisatie")}
    posten = ("aandelen_uitstaand", "bruto_schuld_totaal", "liquide_middelen",
              "kortlopende_beleggingen", "minderheidsbelangen")
    gebrek = ([f"periode {periode}, verwacht ttm"] if periode != "ttm" else []) + [
        f"{b} ontbreekt als TTM in het snapshot" for b, v in ttm.items() if v is None] + [
        f"{b} ontbreekt in de kwartaalgrondslag van de run" for b in ttm if b not in kwartaal] + [
        f"{p} ontbreekt in de runinvoer" for p in posten if grondslag.get(p) is None] + (
        ["EV/EBITDA bij P0 ontbreekt"] if ev.get("waarde") is None or p0 is None else [])
    if gebrek:
        print("EV-EBITDA-P0", ev.get("waarde"), "periode", periode, "· redenen",
              ev.get("redenen") or "-", "afwijking:", "; ".join(gebrek), flush=True)
    else:
        ebit, afschr = (float(v["value"]) for v in ttm.values())
        overgenomen = all(binnen(float(kwartaal[b]), float(v["value"])) for b, v in ttm.items())
        a, schuld, kas, beleg, belang = (float(grondslag[p]) for p in posten)
        waarde = float(p0) * a + schuld - kas - beleg + belang
        verwacht = waarde / (ebit + afschr)
        goed = overgenomen and binnen(float(ev["waarde"]), verwacht)
        print("EV-EBITDA-P0", ev["waarde"], "periode", periode, "· EV", waarde,
              "TTM-EBIT", ebit, "TTM-afschrijvingen", afschr, "verwacht", verwacht,
              "ok" if goed else "afwijking", flush=True)
    # Documentketen 4b: de aanbeveling start vanzelf na de eerste analyse en leest, net als de
    # eerste analyse, alleen de snapshotpassages van de run.
    detail = base + "/analyses/" + opdracht["run_id"]
    einde = time.monotonic() + 3600
    while time.monotonic() < einde:
        advies = call(detail)
        status = (advies.get("aanbevelingsopdracht") or {}).get("status")
        if status not in (None, "bezig"):
            break
        time.sleep(15)
    else:
        sys.exit("de aanbeveling duurde langer dan een uur")
    print("AANBEVELING", status, advies["aanbevelingsopdracht"].get("reden") or "-", flush=True)
    with runtime.dossier() as dossier:
        company = dossier.securities.get_security(security_id).company_id
        snap = dossier.evidence.snapshot(company, run.snapshot_id)
        plekken = {(q[0], p) for q, p in dossier.evidence.source_locations(snap).items()
                   if p is not None}
        gelezen = dossier.evidence.snapshot_passages(security_id, snap)
        aanbevelingen = dossier.equity_intelligence.recommendations(run.id)
        bronnen = [] if not aanbevelingen else [
            b for r in aanbevelingen[0].onderbouwing for b in r.bronnen] + [
            b for a in aanbevelingen[0].dragende_aannames for b in getattr(a, "bronnen", ())]
        citaten = dossier.evidence.citations(tuple({b.citaat_id for b in bronnen}))
    # De meegegeven aantallen logt de api zelf per beurt; de shell zet ze hiernaast.
    print("VINDPLAATSEN", len(plekken), flush=True)
    print("ZOEKRUNS voor", zoekruns_voor, "na", zoekruns(), flush=True)
    per_plek = {(g.passage.document_id, g.passage.position): g.quotes for g in gelezen}
    norm = lambda t: " ".join(t.split())
    for b in dict.fromkeys(bronnen):
        tekst = norm(citaten[b.citaat_id].text)
        ja = any(norm(q) in tekst for q in per_plek.get((b.document_id, b.positie), ()))
        print("ADVIESBRON", b.document_id, b.positie, "citaat in passage", "ja" if ja else "nee",
              flush=True)
    runtime.dispose()
PYTHON
proef() { dc exec -T api python - "$@" <"$scratch/proef.py"; }

source_commit start

begin "Project, images, database en API (EODHD en Claude)"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "De api krijgt een niet-lege AIMM_CONTACT"
if ! dc exec -T api sh -c 'test -n "${AIMM_CONTACT:-}"' >/dev/null 2>&1; then
    failure="AFWIJKING in stap $step: AIMM_CONTACT ontbreekt"
    say "$failure"
    exit 2
fi
say "AIMM_CONTACT is gezet"

begin "ASML aanmaken en EODHD-fundamentals, slotkoersen en ESEF-filings importeren"
must proef effect "$body"
security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"
# De slotkoersen via de bestaande marktimport, zodat het snapshot een latere koers heeft.
for dataset in fundamentals eod; do
    must dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset "$dataset"
done
must dc run --rm -T api aimm import esef "$security_id"

begin "ESEF-jaarverslag 2025 via de URL-route als jaarverslag lezen (tekstbegrippen)"
must proef lees "$security_id" "$jaarverslag" jaarverslag
expect_regex '^RUN [0-9a-f-]{36} gereed '
jaarverslag_id=$(sed -n 's/^DOCUMENT \([0-9a-f-]\{36\}\)$/\1/p' "$out" | head -n 1)
[ -n "$jaarverslag_id" ] || fail "geen document-ID van het jaarverslag 2025"
# Of de lezer een citaat vindt, hangt af van een modelbeurt en het product heeft het niet nodig
# (anker, niet vereist): een ontbrekend citaat is een melding, de proef gaat door.
met_citaat=
zonder_citaat=
for begrip in guidance kapitaalbeleid hoofdrisicos; do
    expect "TEKSTVRAAG $begrip"
    citaat="^BEVESTIGING-TEKST $begrip leidend citaten [1-9][0-9]* positie [0-9]+ · CITAAT .+"
    report_regex "$citaat"
    if grep -qE -- "$citaat" "$out"; then
        met_citaat="$met_citaat $begrip"
    else
        zonder_citaat="$zonder_citaat $begrip"
    fi
done

begin "EODHD-kwartaalbalans 2026-09-30: accountsPayable hoort te ontbreken"
must dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh "
    SELECT 'BALANS 2026-09-30 accountsPayable=' || coalesce(payload #>> '{Financials,Balance_Sheet,quarterly,2026-09-30,accountsPayable}', 'null')
        || ' cash=' || coalesce(payload #>> '{Financials,Balance_Sheet,quarterly,2026-09-30,cash}', 'null')
    FROM evidence.deliveries
    WHERE provider = 'eodhd' AND provider_code = 'ASML.AS' AND dataset = 'fundamentals'
    ORDER BY fetched_at DESC LIMIT 1"
expect "BALANS 2026-09-30"
bronwijziging=
if ! grep -qE 'accountsPayable=(null|NA|N/A|None)? ' "$out"; then
    bronwijziging=1
    say "BRONWIJZIGING: EODHD levert accountsPayable per 2026-09-30 inmiddels; de terugval op de jaarbalans is niet meer nodig en de proef slaat het kwartaalbericht over"
fi

# Ligt bedrag $1 binnen 0,5% van $2?
binnen() { awk -v w="$1" -v r="$2" 'BEGIN { d = w - r; if (d < 0) d = -d; exit !(d <= r * 0.005) }'; }
# Het bedrag van regel "OPENING <datum> <begrip> <waarde> EUR ..." uit het laatste log.
bedrag() { awk -v d="$1" -v b="$2" '$1 == "OPENING" && $2 == d && $3 == b && $5 == "EUR" {print $4; exit}' "$out"; }

gevonden=
if [ -z "$bronwijziging" ]; then
begin "EX-99.3 (Financial Statements US GAAP Q3 2026) in de 6-K van 14 oktober 2026"
must proef exhibit "$filing" "$filing_index"
exhibit=$(sed -n 's/^EXHIBIT \(https:[^ ]*\)$/\1/p' "$out")
[ -n "$exhibit" ] || fail "geen EX-99.3-URL"

begin "Via de URL-route toevoegen en als kwartaalbericht lezen (cijferrun)"
must proef lees "$security_id" "$exhibit"
expect_regex '^RUN [0-9a-f-]{36} gereed '
expect_regex '^VRAAG schulden_aan_leveranciers [0-9]{4}-Q3 einde 2026-09-30 begin None$'
# Per gestelde vraag het antwoord van de lezer: aantal voorstellen en reden.
expect_regex '^LEZER schulden_aan_leveranciers [0-9]{4}-Q3 voorstellen [0-9]+ .* reden .+'
if grep -qE '^BEVESTIGING schulden_aan_leveranciers [0-9]{4}-Q3 2026-09-30 [0-9.]+ EUR .*CITAAT .+' "$out"; then
    gevonden=1
else
    say "BRONBEPERKING: het kwartaalbericht levert geen documentwaarde voor schulden_aan_leveranciers per 2026-09-30; de opening neemt die post uit de jaarbalans per 2025-12-31"
fi
fi

# Zonder de vier verplichte marktbegrippen weigert Eerste analyse ("Marktgegevens ontbreken");
# dezelfde route als stap_marktbegrippen in verify-ahold-keten-live.sh.
begin "Vier marktbegrippen uit aangeleverde bronnotities op 28 november 2026"
must dc exec -T api python -c "$(cat "$root/scripts/marktbegrippen-proef.py")" \
    "$security_id" "$(cat "$root/backend/tests/fixtures/market-observations.json")"
expect "MARKTBEGRIPPEN GETOETST"

if [ -n "$gevonden" ]; then
    begin "Nieuw snapshot: opening op 2026-09-30 en TTM-omzet"
    must proef snapshot "$security_id"
    expect "OPENINGSDATUM 2026-09-30 kwartaal"
    expect_regex '^OPENING 2026-09-30 schulden_aan_leveranciers [0-9.]+ EUR bron document .*CITAAT .+'
    expect_regex '^OPENING 2026-09-30 netto_omzet [0-9.]+ EUR bron eodhd '
    for begrip in liquide_middelen bruto_schuld_totaal voorraden handelsvorderingen; do
        expect_regex "^OPENING 2026-09-30 $begrip [0-9.-]+ EUR bron "
    done
    # Een slotkoers na het kwartaaleinde: opening en aandelen per kwartaaleinde, met de latere koers.
    expect_regex '^SLOTKOERS (2026-(1[0-2])-[0-9]{2}|202[7-9]-[0-9]{2}-[0-9]{2}) [0-9.]+ EUR$'
    uitkomst="ASML opent op 2026-09-30 met schulden aan leveranciers uit het kwartaalbericht en TTM-omzet"
else
    begin "Nieuw snapshot zonder documentwaarde: opening op 2026-09-30, leveranciers uit de jaarbalans"
    must proef snapshot "$security_id"
    expect "OPENINGSDATUM 2026-09-30 kwartaal"
    expect_regex '^OPENING 2026-09-30 netto_omzet [0-9.]+ EUR bron eodhd '
    kas=$(bedrag 2026-09-30 liquide_middelen)
    [ -n "$kas" ] && binnen "$kas" 8030900000 \
        || fail "kas per 2026-09-30 is '$kas', verwacht 8.030,9 mln (EODHD-kwartaalbalans, 0,5%)"
    expect_regex '^OPENING 2026-09-30 bruto_schuld_totaal [0-9.-]+ EUR bron '
    if [ -n "$bronwijziging" ]; then
        uitkomst="EODHD levert de schulden aan leveranciers per 2026-09-30 inmiddels (bronwijziging) en ASML opent op 2026-09-30 met TTM-omzet"
    else
        leveranciers=$(bedrag 2025-12-31 schulden_aan_leveranciers)
        [ -n "$leveranciers" ] && binnen "$leveranciers" 3521800000 \
            || fail "schulden aan leveranciers per 2025-12-31 is '$leveranciers', verwacht 3.521,8 mln (jaarbalans, 0,5%)"
        uitkomst="het kwartaalbericht noemt de schulden aan leveranciers niet (bronbeperking); ASML opent op 2026-09-30 met kas $kas, schulden aan leveranciers $leveranciers per 2025-12-31 uit de jaarbalans en TTM-omzet"
    fi
fi
expect_regex '^SLOTKOERS (2026-(1[0-2])-[0-9]{2}|202[7-9]-[0-9]{2}-[0-9]{2}) [0-9.]+ EUR$'
# Kapitaalbeleid, hoofdrisico's en guidance staan met citaat en vindplaats in het snapshot
# (documentketen 4a); guidance uit het jaarverslag telt ook naast het nieuwere kwartaalbericht
# zonder vooruitblik (besluit D2).
# Met citaat bij het lezen blijft dit hard; zonder citaat is het een melding.
for begrip in $met_citaat; do
    expect_regex "^TEKST $begrip document [0-9a-f-]{36} .+ · CITAAT .+"
done
for begrip in $zonder_citaat; do
    report_regex "^TEKST $begrip document [0-9a-f-]{36} .+ · CITAAT .+"
done
# Guidance telt met een citaat uit het jaarverslag 2025, niet uit het kwartaalbericht.
case " $met_citaat " in
    *" guidance "*)
        expect_regex "^TEKST guidance document $jaarverslag_id .+ · CITAAT .+"
        expect_regex '^GUIDANCE beschikbaar -$'
        ;;
    *)
        report_regex "^TEKST guidance document $jaarverslag_id .+ · CITAAT .+"
        report_regex '^GUIDANCE beschikbaar -$'
        ;;
esac
# Belastinglast en afschrijvingen 2025 met de bron die telt en de melding (alleen gelogd).
for begrip in belastinglast afschrijvingen_amortisatie; do
    expect_regex "^BRON $begrip 2025 -?[0-9.]+ EUR bron (esef|sec|document|eodhd) · MELDING .+"
done
# ttm-op-grondslag-boekjaar: elke TTM-stroom op de grondslag van boekjaar 2025 (regel 1).
for begrip in netto_omzet bedrijfsresultaat_ifrs afschrijvingen_amortisatie capex_totaal aandelengebaseerde_beloning; do
    expect_regex "^TTM $begrip (-?[0-9.e+-]+ kwartaalsom|ontbreekt) .* ok$"
done
if grep -qE '^TTM [a-z_]+ .*afwijking' "$out"; then fail "een TTM-waarde volgt regel 1 niet"; fi
uitkomst="$uitkomst; tekstbegrippen met citaat:${met_citaat:- geen}; als melding zonder citaat:${zonder_citaat:- geen}; belastinglast en afschrijvingen 2025 tellen volgens de bronvolgorde, met elk verschil als melding"
snapshot_id=$(sed -n 's/^SNAPSHOT \([0-9a-f-]\{36\}\) .*/\1/p' "$out")
[ -n "$snapshot_id" ] || fail "geen snapshot-ID"

begin "Eerste analyse op dat snapshot (echt model)"
must proef analyse "$security_id" "$snapshot_id"
analyse_id=$(sed -n 's/^ANALYSE \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$analyse_id" ] || fail "geen analyse-ID"
say "Analyse: $origin/aandelen/$security_id#analyse/$analyse_id"
expect "RUN-OPENING 2026-09-30 kwartaal"
# Het werkkapitaal is werkkapitaalratio * opening.omzet uit dezelfde runinvoer (0,5%).
expect_regex '^WERKKAPITAAL -?[0-9].* REGEL werkkapitaalratio \* opening\.omzet'
expect_regex '^WERKKAPITAAL-RATIO .* ok$'
uitkomst="$uitkomst; het openingswerkkapitaal is werkkapitaalratio maal openingsomzet"
# kasbasis-uit-de-standaard: kasbasis uit IFRS 16.50(a), FCF en kasconversie 2025 (0,5%).
expect_regex '^KASBASIS 2025 True .*IFRS 16\.50\(a\).* ok$'
kasbrug=$(sed -n 's/^KASBASIS .* · KASBRUG \([^ ]*\) .*/\1/p' "$out")
uitkomst="$uitkomst; ASML 2025 heeft een kasbasis uit IFRS 16.50(a), een kasconversie en een kasbrugtoets met status $kasbrug"
# EV/EBITDA bij P0 op de TTM van de grondslag van het boekjaar (0,5%).
expect_regex '^EV-EBITDA-P0 [0-9.]+ periode ttm .* ok$'
ev_ebitda=$(sed -n 's/^EV-EBITDA-P0 \([0-9.]*\) .*/\1/p' "$out")
uitkomst="$uitkomst; EV/EBITDA bij P0 is $ev_ebitda op TTM-stromen met de grondslag van het boekjaar"
# Documentketen 4b: analyse en aanbeveling lezen alleen de snapshotpassages; de aanbeveling
# zoekt niet en elke adviesbron bevat een snapshotcitaat.
expect_regex '^AANBEVELING gereed '
expect_regex '^VINDPLAATSEN [0-9]+$'
vindplaatsen=$(awk '$1 == "VINDPLAATSEN" {print $2}' "$out")
eerste_opdracht=$(sed -n 's/^EERSTE-ANALYSE-OPDRACHT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$eerste_opdracht" ] || fail "geen opdracht-ID van de eerste analyse"
# Het aantal dat elke beurt werkelijk meegaf, uit het log van de api (één regel per beurt).
dc logs --no-color api >"$scratch/api-passages.log" 2>&1 || fail "api-log niet leesbaar"
for beurt in "Eerste analyse $eerste_opdracht" "Aanbeveling run $analyse_id"; do
    regels=$(grep -F -- "$beurt: " "$scratch/api-passages.log" | grep -c ' snapshotpassages meegegeven')
    [ "$regels" = 1 ] || fail "$beurt: $regels logregels over meegegeven passages, verwacht 1"
    aantal=$(grep -F -- "$beurt: " "$scratch/api-passages.log" \
        | sed -n 's/.*: \([0-9]*\) snapshotpassages meegegeven.*/\1/p')
    soort=eerste-analyse
    case $beurt in Aanbeveling*) soort=aanbeveling ;; esac
    say "PASSAGES $soort $aantal vindplaatsen $vindplaatsen"
    [ "$aantal" = "$vindplaatsen" ] \
        || fail "$soort kreeg $aantal passages, verwacht één per unieke vindplaats ($vindplaatsen)"
done
expect_regex '^ZOEKRUNS voor [0-9]+ na [0-9]+$'
awk '$1 == "ZOEKRUNS" { exit !($3 == $5) }' "$out" || fail "de aanbeveling startte een zoekrun"
expect_regex '^ADVIESBRON [0-9a-f-]{36} [0-9]+ citaat in passage ja$'
if grep -q '^ADVIESBRON .* nee$' "$out"; then fail "een adviesbron bevat geen snapshotcitaat"; fi
uitkomst="$uitkomst; eerste analyse en aanbeveling kregen elk $vindplaatsen snapshotpassages, de aanbeveling startte geen zoekrun en elke adviesbron bevat een snapshotcitaat"

begin "Token nergens in log of containerlogs"
dc logs --no-color api db >"$out" 2>&1 || fail_without_logs "containerlogs niet leesbaar"
grep -qF -- "$CLAUDE_CODE_OAUTH_TOKEN" "$out" && fail_without_logs "het token staat in een containerlog"
grep -qF -- "$CLAUDE_CODE_OAUTH_TOKEN" "$log" && fail_without_logs "het token staat in het verify-log"
say "Token niet gevonden"

if [ -n "$acceptatie" ]; then
    must dc up -d --wait web
fi
source_commit end
say "VERIFICATIE GESLAAGD: $uitkomst"
if [ -n "$acceptatie" ]; then
    say "Snapshot $snapshot_id: $origin/aandelen/$security_id#analyses"
    say "Bevestiging (geen keuzestap; belastinglast en afschrijvingen 2025 met bron en melding): $origin/aandelen/$security_id#bevestiging"
    keep_project
fi
