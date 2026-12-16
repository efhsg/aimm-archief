"use client";

import { useEffect, useRef, useState } from "react";
import type { PartReport, TodoPoint } from "@/components/dossier-overview";
import type { CompanyFacts, SetupPart } from "@/components/dossier-setup";
import { Badge, Loading, formatDate, formatDateTime, formatPeriod, groupDigits } from "@/components/ui";
import {
  ApiError, errorMessage, getCompanyData, getReports, getMarketImport, getMarketImportTask, startMarketImport, importDataset,
  importReports, importSecFacts, isUnauthorized, type DatasetStatus, type ReportsStatus, type Security, type MarketImportState,
} from "@/lib/api-client";

const PARTS = ["eod", "div", "splits", "fundamentals", "sec", "esef", "markt"] as const;
export const IMPORT_PARTS = PARTS;
export type Part = typeof PARTS[number];
// Een verzoek van buiten (Inrichten) om deze onderdelen te importeren, zoals de knoppen hier.
// Elk nieuw `seq` start één keer, zodra de stand van de huidige identiteit gelezen is.
export type ImportRequest = { seq: number; parts: readonly Part[]; retryOnBusy: boolean };
const MARKET_CONCEPT_COUNT = 4;
// De korte uitleg per dataset, in de voetregel.
const EXPLAIN = "Koersen: eod, 5 jaar tot de importdatum. Dividenden: vanaf 2016. Splitsingen: de " +
  "geleverde historie, zonder periodefilter. Fundamentals: financiële waarnemingen en aandelenstanden, in de " +
  "geleverde jaar- en kwartaalperioden. SEC-feiten: aanvullingen uit 10-K's. " +
  "ESEF: de laatste vijf beschikbare afgesloten boekjaren, als xBRL-JSON.";
type Outcome = "geslaagd" | "actueel" | "deels mislukt" | "mislukt" | "geblokkeerd" |
  "overgeslagen" | "niet uitgevoerd" | "Importeren…" | "Wacht op importslot" | "Uitkomst onbekend";
type ImportProgress = { parts: readonly Part[]; handled: number; startedAt: string };
type Result = { outcome: Outcome; reason?: string; needsRead?: boolean; taskId?: string };
type Local = Awaited<ReturnType<typeof getCompanyData>> & { reports: ReportsStatus | null; market: MarketImportState | null };

async function importWithRetry<T>(
  send: () => Promise<T>, wait: AbortSignal | undefined, onWait: () => void,
): Promise<T> {
  for (;;) {
    try {
      return await send();
    } catch (failure) {
      // Deze 409 komt vóór de import. Bij andere fouten kan de POST al writes hebben gedaan.
      if (!wait || !(failure instanceof ApiError && failure.kind === "http" &&
        failure.status === 409 && failure.message === "Er loopt al een import")) throw failure;
      wait.throwIfAborted();
      onWait();
      await new Promise<void>((resolve) => window.setTimeout(resolve, 2000));
      wait.throwIfAborted();
    }
  }
}

// Een afgeronde uitkomst in Inrichten: geslaagd en actueel zijn klaar, al het andere mislukt.
function outcomeState(outcome: Outcome, reason: string | undefined): Pick<SetupPart, "state" | "error"> {
  if (outcome === "overgeslagen") return { state: "overgeslagen", error: reason ?? null };
  return ["geslaagd", "actueel"].includes(outcome) ? { state: "klaar", error: null }
    : { state: "mislukt", error: reason || "geen reden" };
}

// De unieke geldige bronidentifier van vandaag en de notering waaronder die staat; de
// import van de API kiest dezelfde notering.
export function source(security: Security, provider: string) {
  const today = new Date().toISOString().slice(0, 10);
  const identifiers = security.listings.flatMap((listing) => listing.provider_identifiers
    .filter((item) => item.provider === provider && item.valid_from <= today &&
      (item.valid_until === null || today <= item.valid_until))
    .map((item) => ({ code: item.code, legalName: item.legal_name, listingId: listing.id })));
  return identifiers.length === 1 ? identifiers[0] ?? null : null;
}

export function reportingIdentity(security: Security) {
  return source(security, "esef") ?? security.listings.flatMap((listing) => listing.provider_identifiers
    .filter((item) => item.provider === "esef")
    .map((item) => ({ code: item.code, legalName: item.legal_name, listingId: listing.id })))[0] ?? null;
}

export function withoutEsef(security: Security): boolean {
  return security.without_esef_on !== null && reportingIdentity(security) === null;
}

export function esefNotApplicable(security: Security): boolean {
  return withoutEsef(security) && !security.esef_applicable;
}

const NAME: Record<Part, string> = {
  eod: "Koersen", div: "Dividenden", splits: "Splitsingen", fundamentals: "Fundamentals",
  sec: "SEC-feiten", esef: "ESEF", markt: "Marktgegevens",
};

// Eén regel van de tabel, alleen uit wat de API levert. `failure`: de laatste poging als die
// mislukte en nieuwer is dan het laatste succes; voor ESEF niet (zie de samenvatting).
type Row = {
  freshness: DatasetStatus["freshness"]; range: string; last: string | null; facts: number | null;
  until: string | null; failure: string | null;
};

const later = (a: string, b: string) => Date.parse(a) > Date.parse(b);

function datasetRow(status: DatasetStatus | undefined): Row {
  if (!status) return { freshness: "missing", range: "Nog niet geïmporteerd", last: null, facts: null, until: null, failure: null };
  const { last_success: success, last_failure: failure } = status;
  const failed = failure && (!success || later(failure.fetched_at, success.fetched_at));
  return {
    freshness: status.freshness,
    range: status.stored_from && status.stored_until ? formatPeriod(status.stored_from, status.stored_until)
      : success ? "Geen waarnemingen" : "Nog niet geïmporteerd",
    last: success?.fetched_at ?? null, facts: success?.fact_count ?? null, until: status.current_until,
    failure: failed ? `Laatste poging mislukt op ${formatDateTime(failure.fetched_at)}: ${failure.error ?? "geen reden"}` : null,
  };
}

// ESEF als één regel: de geldige selectie van rapportages. Actueel zolang elke rapportage dat is.
// Het bereik loopt van het vroegste periodebegin tot het laatste periode-einde. Het begin van een
// rapportage is het begin van haar eigen stroom (dezelfde rapportage, hetzelfde periode-einde);
// vergelijkende cijfers tellen niet. Ontbreekt dat begin bij een rapportage, dan alleen het einde.
function esefRow(reports: ReportsStatus | null): Row {
  const imports = reports?.imports ?? [];
  if (!reports || imports.length === 0) {
    return { freshness: "missing", range: "Nog niet geïmporteerd", last: null, facts: null, until: null, failure: null };
  }
  const starts = imports.map((r) => reports.financials.filter((f) => f.report_id === r.report.source_id &&
    f.provider_key === r.report.period_end && f.period_start).map((f) => f.period_start ?? "").sort()[0]);
  const end = imports.map((r) => r.report.period_end).sort().at(-1) ?? "";
  const start = starts.every((s) => s !== undefined) ? starts.sort()[0] : undefined;
  const until = imports.flatMap((r) => reports.current_until[r.report.source_id] ?? [])
    .sort((a, b) => Date.parse(a) - Date.parse(b))[0] ?? null;
  const stale = imports.some((r) => {
    const end = reports.current_until[r.report.source_id];
    return end === undefined || Date.parse(end) <= Date.now();
  });
  return {
    freshness: stale ? "stale" : "current",
    range: `${start ? formatPeriod(start, end) : `tot en met ${formatDate(end)}`} · ${imports.length} ` +
      (imports.length === 1 ? "rapportage" : "rapportages"),
    last: imports.map((r) => r.fetched_at).sort((a, b) => Date.parse(a) - Date.parse(b)).at(-1) ?? null,
    facts: imports.reduce((sum, r) => sum + r.fact_count, 0), until, failure: null,
  };
}

function rowsOf(local: Local, sourceListing: string | null, esefExcluded: boolean): Record<Part, Row | null> {
  const find = (dataset: DatasetStatus["dataset"]) =>
    local.datasets.find((d) => d.dataset === dataset && d.listing_id === sourceListing);
  const sec = find("sec");
  return { eod: datasetRow(find("eod")), div: datasetRow(find("div")), splits: datasetRow(find("splits")),
    fundamentals: datasetRow(find("fundamentals")),
    sec: sec ? { ...datasetRow(sec), range: sec.last_success ? (sec.last_success.fact_count ? "10-K-feiten" : "geen 10-K") : "Nog niet geïmporteerd" } : null,
    esef: esefExcluded ? null : esefRow(local.reports), markt: local.market && {
      freshness: local.market.begrippen !== MARKET_CONCEPT_COUNT ? "missing" : local.market.verouderd ? "stale" : "current",
      range: `${local.market.begrippen} van ${MARKET_CONCEPT_COUNT} begrippen`, facts: local.market.feiten,
      last: local.market.taak?.gestart ?? null, until: null, failure: null,
    } };
}

// De statusregel (keuze 3): alleen de actualiteit per dataset, nooit eerdere pogingen.
function statusText(rows: Record<Part, Row | null>): string {
  const names = (freshness: Row["freshness"]) => PARTS.filter((part) => rows[part]?.freshness === freshness)
    .map((part) => NAME[part]).join(", ");
  const missing = names("missing");
  const stale = names("stale");
  if (!missing && !stale) {
    const last = PARTS.flatMap((part) => rows[part]?.last ?? []).sort((a, b) => Date.parse(a) - Date.parse(b)).at(-1);
    return `${rows.markt ? "Alle datasets" : "Bestaande datasets"} actueel${last ? ` · laatste import ${formatDateTime(last)}` : ""}`;
  }
  return [missing && `Ontbreekt: ${missing}.`, stale && `Verouderd: ${stale}.`].filter(Boolean).join(" ");
}

// Zonder EODHD-identifier alleen dat punt. Anders ook de rapportage-identiteit en de datasets.
function tasks(local: Local, security: Security, eodhd: string | null, sourceListing: string | null): Pick<PartReport, "points" | "refreshPoint"> {
  if (eodhd === null) {
    return { points: [{ key: "gegevens|eodhd", part: "gegevens", mono: false, what: "EODHD-identifier",
      status: "ontbreekt", reason: "Alleen vast te leggen bij het aanmaken van een aandeel.", link: false }] };
  }
  const todo: TodoPoint[] = [];
  const skipEsef = withoutEsef(security);
  if (reportingIdentity(security) === null && !esefNotApplicable(security)) {
    todo.push({ key: "gegevens|identiteit", part: "gegevens", mono: false, what: "Rapportage-identiteit",
      status: skipEsef ? "onvolledig" : "keuze nodig",
      reason: skipEsef ? "Zonder ESEF: ongebruikelijk voor een ISIN uit de EU. Zoek in Gegevens."
        : "Kies in Inrichten de onderneming of ga verder zonder ESEF." });
  }
  const open = local.datasets.filter((d) => d.dataset !== "sec" && d.listing_id === sourceListing && d.freshness !== "current");
  const allDatasets = datasetPoint(open, local.import_available);
  if (allDatasets) todo.push(allDatasets);
  // Tijdens Inrichten toont stap 2 de verlopen bronnen van het snapshot al.
  const remaining = open.filter((d) => d.freshness === "stale" && !local.snapshot_refresh.includes(d.dataset));
  return { points: todo, refreshPoint: datasetPoint(remaining, local.import_available) };
}

function datasetPoint(open: DatasetStatus[], available: boolean): TodoPoint | undefined {
  if (open.length === 0) return;
  const names = (freshness: DatasetStatus["freshness"]) =>
    [...new Set(open.filter((d) => d.freshness === freshness).map((d) => NAME[d.dataset]))];
  const missing = names("missing");
  const stale = names("stale");
  const failure = open.flatMap((d) => d.last_failure ? [d.last_failure] : [])
    .sort((a, b) => b.fetched_at.localeCompare(a.fetched_at))[0];
  const reason = !available ? "De EODHD-sleutel ontbreekt in de API." : [
    missing.length > 0 ? `Ontbreekt: ${missing.join(", ")}.` : "",
    stale.length > 0 ? `Verouderd: ${stale.join(", ")}.` : "",
    failure?.error ? `Laatste fout: ${failure.error}` : "",
  ].filter(Boolean).join(" ");
  return { key: "bedrijfsdata|datasets", part: "bedrijfsdata", mono: false, what: "Bedrijfsdata",
    status: missing.length > 0 ? "ontbreekt" : "verouderd", reason };
}

// De opgeslagen stand van één onderdeel: klaar na een geslaagde poging, mislukt als de laatste
// poging mislukte (met de fout uit de API), anders wacht het nog op een eerste poging.
function storedPart(local: Local, part: Part, sourceListing: string | null): Omit<SetupPart, "key" | "name"> {
  if (part === "markt") {
    const task = local.market?.taak;
    if (!task) return { state: "wacht", error: null };
    if (task.status === "bezig") return { state: "bezig", error: null };
    return outcomeState(task.status, task.reden ?? undefined);
  }
  if (part === "esef") {
    const attempts = local.reports?.attempts ?? [];
    if (attempts.length === 0) return { state: "wacht", error: null };
    const failed = attempts.filter((r) => r.outcome === "failed")
      .sort((a, b) => Date.parse(a.fetched_at) - Date.parse(b.fetched_at)).at(-1);
    return failed ? { state: "mislukt", error: failed.error || "geen reden" } : { state: "klaar", error: null };
  }
  const status = local.datasets.find((d) => d.dataset === part && d.listing_id === sourceListing);
  const success = status?.last_success;
  const failure = status?.last_failure;
  if (failure && (!success || later(failure.fetched_at, success.fetched_at))) {
    return { state: "mislukt", error: failure.error || "geen reden" };
  }
  if (part === "sec" && success?.fact_count === 0) return { state: "overgeslagen", error: "geen 10-K" };
  return { state: success ? "klaar" : "wacht", error: null };
}

// De stand voor Inrichten. Per onderdeel dat telt: de uitkomst van deze sessie, anders de
// opgeslagen stand; geslaagd en actueel zijn klaar, deels mislukt, geblokkeerd en onbekend
// mislukt. Stap 2 is klaar (`imported`) zodra elk onderdeel een geslaagde of mislukte poging
// heeft en er geen import van die onderdelen loopt. Alleen de notering met de
// EODHD-identifier telt; de import vult geen andere notering.
function facts(local: Local, setup: boolean, skipEsef: boolean, sourceListing: string | null,
  results: Partial<Record<Part, Result>>, busy: boolean, waiting: boolean, progress: ImportProgress | null): CompanyFacts {
  const esefImports = (local.reports?.imports ?? []).filter((r) => r.outcome !== "failed");
  const datasets = local.datasets.filter((d) => d.listing_id === sourceListing);
  const times = [...datasets.flatMap((d) => d.last_success ? [d.last_success.fetched_at] : []),
    ...esefImports.map((r) => r.fetched_at)].sort();
  const counted = PARTS.filter((part) => (setup || part !== "markt") &&
    (part !== "esef" || !skipEsef) && (part !== "sec" || results.sec || datasets.some((d) => d.dataset === "sec")));
  const parts: SetupPart[] = counted.map((part) => {
    const result = results[part];
    const own = { key: part, name: NAME[part] };
    if (result?.outcome === "Wacht op importslot") return { ...own, state: "wacht", error: null };
    if (result?.outcome === "Importeren…") return { ...own, state: "bezig", error: null };
    // Een nieuwere taak uit een ander tabblad vervangt de lokale eindstand.
    if (part === "markt" && local.market?.taak &&
      (local.market.taak.status === "bezig" || (result?.taskId && result.taskId !== local.market.taak.id))) {
      return { ...own, ...storedPart(local, part, sourceListing) };
    }
    if (!result || result.outcome === "niet uitgevoerd") {
      return busy && result ? { ...own, state: "wacht", error: null } : { ...own, ...storedPart(local, part, sourceListing) };
    }
    return { ...own, ...outcomeState(result.outcome, result.reason) };
  });
  const waitingForImport = busy && counted.some((part) => results[part]?.outcome === "Wacht op importslot");
  const running = waiting || (busy && counted.some((part) => progress?.parts.includes(part))) ||
    parts.some((part) => part.state === "bezig");
  return {
    refresh: local.snapshot_refresh, keyMissing: !local.import_available, lastImport: times.at(-1) ?? null, parts, running,
    waitingForImport, startedAt: busy ? progress?.startedAt ?? null : local.market?.taak?.gestart ?? null,
    imported: !running && parts.every((part) =>
      part.state === "klaar" || part.state === "mislukt" || part.state === "overgeslagen"),
  };
}

export function CompanyData({ security, setup, rente, marketStarted, onLocked, onReport, onChanged, onIdentity, start = null }: {
  security: Security; setup: boolean; rente: string | null; marketStarted?: string | null;
  onLocked: () => void; onReport?: (report: PartReport) => void;
  onChanged?: () => void; onIdentity?: () => void; start?: ImportRequest | null;
}) {
  const [local, setLocal] = useState<Local | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [marketError, setMarketError] = useState<string | null>(null);
  const [results, setResults] = useState<Partial<Record<Part, Result>>>({});
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState<ImportProgress | null>(null);
  // Het laatst gestarte verzoek van buiten; een nieuwer verzoek wacht tot het kan starten.
  const [started, setStarted] = useState(0);
  const waiting = start !== null && start.seq !== started;
  // De stand voor Inrichten, bij de lezing (`request`) waaruit ze komt: tijdens een (her)lezing
  // geldt de vorige stand niet ("reading"), na een leesfout is ze onbekend ("failed") tot een
  // volgende geslaagde lezing. Een andere identiteit start een nieuwe lezing.
  const [readState, setReadState] = useState<{ request: string; value: "reading" | "read" | "failed" } | null>(null);
  const pending = useRef(false);
  const importWait = useRef<AbortController | null>(null);
  useEffect(() => () => importWait.current?.abort(), []);
  const callbacks = useRef({ onLocked, onReport, onChanged });
  useEffect(() => { callbacks.current = { onLocked, onReport, onChanged }; }, [onLocked, onReport, onChanged]);
  const listing = security.listings[0];
  const listingLabel = listing ? `${listing.symbol} ${listing.exchange}` : security.name;
  const esef = source(security, "esef")?.code ?? null;
  const skipEsef = withoutEsef(security);
  const esefExcluded = esefNotApplicable(security);
  const eodhdSource = source(security, "eodhd");
  const eodhd = eodhdSource?.code ?? null;
  const eodhdListing = eodhdSource?.listingId ?? null;
  const request = `${security.id}|${esef ?? ""}|${eodhd ?? ""}`;
  // Een ESEF-uitkomst van deze sessie geldt alleen voor de rapportage-identiteit waarvoor ze
  // binnenkwam; ook als de API haar niet opslaat (register onbereikbaar). Na herladen telt
  // alleen de opgeslagen importstand van de API.
  const [resultsFor, setResultsFor] = useState(esef);
  if (resultsFor !== esef) {
    setResultsFor(esef);
    setResults((old) => Object.fromEntries(Object.entries(old).filter(([part]) => part !== "esef")));
  }
  const reading = readState?.request === request ? readState.value : "reading";
  const setReading = (value: "reading" | "read" | "failed") => setReadState({ request, value });

  async function read(signal: AbortSignal): Promise<Local> {
    const [company, reports, market] = await Promise.all([
      getCompanyData(security.id, signal),
      esef ? getReports(security.id, signal) : Promise.resolve(null),
      getMarketImport(security.id, signal).then((market) => {
        if (!signal.aborted) setMarketError(null);
        return market;
      }).catch((failure) => {
        if (isUnauthorized(failure)) throw failure;
        if (!signal.aborted) setMarketError(errorMessage(failure));
        return null;
      }),
    ]);
    return { ...company, reports, market };
  }
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const value = await read(controller.signal);
        if (!controller.signal.aborted) { setLocal(value); setError(null); setReading("read"); }
      } catch (failure) {
        if (controller.signal.aborted) return;
        if (isUnauthorized(failure)) callbacks.current.onLocked();
        else unread(failure);
      }
    }
    void load();
    return () => controller.abort();
    // Identiteitsbevestiging herberekent de mogelijkheden, zonder import.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [security.id, esef, eodhd]);

  const marketBusy = local?.market?.taak?.status === "bezig";
  const marketUnknown = local?.market === null;
  // Bij terugkeer kan Activiteit al een import uit een ander tabblad tonen.
  const startedAt = local?.market?.taak?.gestart;
  const newerMarket = !!local?.market && !!marketStarted && (!startedAt || later(marketStarted, startedAt));
  useEffect(() => {
    if (!marketBusy && !marketUnknown && !newerMarket) return;
    const controller = new AbortController();
    function refreshMarket() {
      getMarketImport(security.id, controller.signal).then((market) => {
        if (controller.signal.aborted) return;
        setLocal((old) => old && { ...old, market });
        setMarketError(null);
        if (market.taak?.status !== "bezig") callbacks.current.onChanged?.();
      }).catch((failure) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(failure)) callbacks.current.onLocked();
        else setMarketError(errorMessage(failure));
      });
    }
    if (newerMarket) refreshMarket();
    const timer = window.setInterval(refreshMarket, 2000);
    return () => { controller.abort(); window.clearInterval(timer); };
  }, [security.id, marketBusy, marketUnknown, newerMarket]);

  const waitingForData = setup ? waiting || newerMarket : waiting && start?.parts.some((part) => part !== "markt") === true;
  useEffect(() => {
    if (reading === "failed") {
      // Te doen is onbekend; Inrichten houdt de uitkomsten die deze sessie al kent, ook als
      // het herlezen van de stand daarna mislukt.
      const known = PARTS.some((part) => results[part] && results[part]?.outcome !== "niet uitgevoerd");
      callbacks.current.onReport?.({ points: [], failed: true,
        data: local && known ? facts(local, setup, skipEsef, eodhdListing, results, busy, waitingForData, progress) : undefined });
    } else if (local) {
      // Te doen wacht tijdens een (her)lezing op de actuele stand; Inrichten toont tijdens een
      // import de uitkomsten van deze sessie (zie DossierSetup).
      callbacks.current.onReport?.({ ...tasks(local, security, eodhd, eodhdListing),
        data: facts(local, setup, skipEsef, eodhdListing, results, busy, waitingForData, progress), loading: reading === "reading" });
    }
    // Nog niets gelezen (ook na opnieuw monteren): een eerder doorgegeven stand geldt niet.
    else callbacks.current.onReport?.({ points: [], loading: true });
  }, [local, reading, security, eodhd, skipEsef, eodhdListing, results, busy, waitingForData, progress, setup]);

  // Een verzoek van buiten start dezelfde import als de knoppen hier, zodra de stand van de
  // huidige identiteit gelezen is en er geen import loopt.
  useEffect(() => {
    // Na een mislukte lezing (stand onbekend) start een verzoek wel: Opnieuw proberen in Inrichten.
    if (!start || !waiting || busy || reading === "reading" || !local) return;
    void run(start.parts, start);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [start, waiting, busy, reading, local]);

  // `targeted`: een herpoging van één onderdeel. Die stuurt de import-POST ook als de eerder
  // gelezen stand zegt dat de EODHD-sleutel ontbreekt; de API-uitkomst bepaalt dan de status.
  function blocked(part: Part, targeted = false): string | undefined {
    if (part === "esef") return esef ? undefined : "Geen geldige ESEF-identifier";
    if (part === "sec") return;
    if (!eodhd) return "Geen geldige EODHD-identifier";
    if (part === "markt") return;
    if (!local?.import_available && !targeted) return "EODHD-sleutel ontbreekt in de API";
  }

  // Na een leesfout is de stand onbekend: het overzicht toont dan geen oude stappen of punten.
  function unread(failure: unknown) {
    setError(errorMessage(failure));
    setReading("failed");
  }

  async function reread(part?: Part) {
    setError(null);
    setReading("reading");
    try {
      const value = await read(new AbortController().signal);
      setLocal(value);
      setReading("read");
      // Een oud succes bewijst de afloop van een nieuwe poging niet. Houd onbekend
      // zichtbaar; alleen de blokkade voor een expliciete volgende poging wordt opgeheven.
      setResults((old) => Object.fromEntries(Object.entries(old).map(([key, result]) =>
        [key, !part || key === part ? { ...result, needsRead: false } : result])));
      callbacks.current.onChanged?.();
    } catch (failure) {
      if (isUnauthorized(failure)) callbacks.current.onLocked();
      else unread(failure);
    }
  }

  // `request`: het verzoek van buiten dat deze import start.
  async function run(requestedParts: readonly Part[], request?: ImportRequest) {
    if (pending.current || !local) return;
    const parts = requestedParts.filter((part) => !esefExcluded || part !== "esef");
    pending.current = true;
    if (request) setStarted(request.seq);
    const wait = request?.retryOnBusy ? new AbortController() : null;
    importWait.current = wait;
    const startedAt = new Date().toISOString();
    const progressFor = (handled: number) => ({ parts: [...parts], handled, startedAt });
    setBusy(true); setError(null); setProgress(progressFor(0));
    const initial = Object.fromEntries(PARTS.map((p) => [p, parts.includes(p)
      ? { outcome: "niet uitgevoerd" as const } : results[p]]));
    setResults(initial);
    let count = 0;
    let current = local;
    let supplemented = false;
    const splits = (data: Local) => data.datasets.find((d) => d.dataset === "splits" && d.listing_id === eodhdListing);
    try {
      for (const part of parts) {
        if (part === "splits" && supplemented) {
          setProgress(progressFor(++count));
          continue;
        }
        const reason = blocked(part, parts.length === 1);
        if (reason) {
          setResults((old) => ({ ...old, [part]: { outcome: "geblokkeerd", reason } }));
          setProgress(progressFor(++count)); continue;
        }
        const showWaiting = () => setResults((old) => old[part]?.outcome === "Wacht op importslot"
          ? old : { ...old, [part]: { outcome: "Wacht op importslot" } });
        setResults((old) => ({ ...old, [part]: { outcome: "Importeren…" } }));
        try {
          let result: Result;
          if (part === "markt") {
            let task = await startMarketImport(security.id, new AbortController().signal);
            setLocal((old) => old && { ...old, market: old.market && { ...old.market, taak: task } });
            while (task.status === "bezig") {
              await new Promise((resolve) => window.setTimeout(resolve, 2000));
              try {
                task = await getMarketImportTask(security.id, task.id, new AbortController().signal);
                setMarketError(null);
              } catch (failure) {
                if (isUnauthorized(failure)) throw failure;
                // De start is geaccepteerd. Alleen de eindstatus van deze taak telt mee.
                setMarketError(errorMessage(failure));
              }
            }
            result = { outcome: task.status, reason: task.reden ?? undefined, taskId: task.id };
          } else if (part === "esef") {
            const response = await importWithRetry(
              () => importReports(security.id, new AbortController().signal), wait?.signal, showWaiting,
            );
            const failures = response.outcomes.filter((o) => o.error || o.record?.outcome === "failed");
            result = { outcome: response.outcomes.length === 0 ? "mislukt" : failures.length
              ? failures.length === response.outcomes.length ? "mislukt" : "deels mislukt"
              : response.outcomes.every((o) => o.record === null) ? "actueel" : "geslaagd",
              reason: response.message ?? failures.map((o) => o.error ?? o.record?.error).join("; ") };
          } else if (part === "sec") {
            const response = await importWithRetry(
              () => importSecFacts(security.id, new AbortController().signal), wait?.signal, showWaiting,
            );
            result = response.message ? { outcome: "overgeslagen", reason: response.message }
              : { outcome: response.status?.last_success?.outcome === "unchanged" ? "actueel" : "geslaagd" };
          } else {
            const status = await importWithRetry(
              () => importDataset(security.id, part, new AbortController().signal), wait?.signal, showWaiting,
            );
            const before = current.datasets.find((d) =>
              d.dataset === status.dataset && d.listing_id === status.listing_id);
            const failed = status.last_failure && status.last_failure.id !== before?.last_failure?.id;
            result = { outcome: failed ? "mislukt" :
              status.last_success?.id === before?.last_success?.id
                ? "actueel" : "geslaagd", reason: failed ? status.last_failure?.error ?? undefined : undefined };
          }
          setResults((old) => ({ ...old, [part]: result }));
          setProgress(progressFor(++count));
          // De import staat vast; andere kaarten lezen opnieuw, ook als de statuslezing hierna faalt.
          callbacks.current.onChanged?.();
        } catch (failure) {
          if (wait?.signal.aborted && failure === wait.signal.reason) break;
          if (isUnauthorized(failure)) { callbacks.current.onLocked(); break; }
          const known = failure instanceof ApiError && failure.kind === "http" &&
            failure.status !== undefined && failure.status < 500;
          const supplier = failure instanceof ApiError && failure.status === 503 && failure.kind === "http";
          const uncertain = !known && !supplier;
          const failed: Result = { outcome: uncertain ? "Uitkomst onbekend" : "mislukt",
            reason: errorMessage(failure), needsRead: uncertain || (failure instanceof ApiError && failure.status === 409) };
          setResults((old) => ({ ...old, [part]: failed }));
          setProgress(progressFor(++count));
          if (uncertain) { await reread(part); break; }
          if (failure instanceof ApiError && [404, 409].includes(failure.status ?? 0)) break;
          // Onafhankelijke leveranciersfouten houden andere onderdelen niet tegen.
        }
        // De POST-uitkomst staat vast. Een leesfout verandert die niet en telt niet opnieuw.
        setReading("reading");
        try {
          const before = splits(current);
          current = await read(new AbortController().signal);
          // Bij herstel kan de nieuwe CIK voor het eerst om SEC-feiten vragen.
          if (setup && request && part === "fundamentals" && !parts.includes("sec") &&
            current.snapshot_refresh.includes("sec")) parts.push("sec");
          // Koersen kan Splitsingen al hebben uitgevoerd, ook als die aanvulling mislukte.
          if (part === "eod") {
            const after = splits(current);
            const failure = after?.last_failure;
            supplemented = failure?.id !== before?.last_failure?.id || after?.last_success?.id !== before?.last_success?.id;
            if (supplemented) setResults((old) => ({ ...old, splits: failure
              ? { outcome: "mislukt", reason: failure.error ?? undefined } : { outcome: "geslaagd" } }));
          }
          setLocal(current);
          setReading("read");
        } catch (failure) {
          setResults((old) => ({ ...old, [part]: { ...old[part]!, needsRead: true } }));
          if (isUnauthorized(failure)) callbacks.current.onLocked();
          else unread(failure);
          break;
        }
      }
    } finally { importWait.current = null; pending.current = false; setBusy(false); }
  }

  const retry = PARTS.filter((p) => results[p] &&
    ["mislukt", "deels mislukt", "geblokkeerd"].includes(results[p]!.outcome) &&
    !results[p]?.needsRead && !blocked(p));
  const complete = progress?.parts.every((p) =>
    ["geslaagd", "actueel", "overgeslagen"].includes(results[p]?.outcome ?? ""));
  const allBlocked = PARTS.every((p) => !!blocked(p));
  // De laadregel: tijdens een (her)lezing en na een leesfout toont de tabel geen opgeslagen stand,
  // alleen de datasets met hun handelingen en de uitkomsten van deze sessie.
  const rows = local && reading === "read" ? rowsOf(local, eodhdListing, esefExcluded) : null;
  const outcomeText = (part: Part, outcome: string) =>
    part === "markt" && outcome === "actueel" && rows?.markt?.freshness !== "current" ? "klaar" : outcome;
  return <section aria-label="Bedrijfsdata" className="card">
    <div className="card-h"><h3>Bedrijfsdata</h3>
      {local && <button disabled={busy || marketBusy || allBlocked || PARTS.some((p) => results[p]?.needsRead)}
        onClick={() => void run(PARTS)}>Alle bedrijfsdata importeren</button>}</div>
    {(local || error) && <div className="card-status card-foot">
      <p className="status-line">{rows && reading === "read" ? statusText(rows)
        : reading === "reading" ? "Stand van de bedrijfsdata lezen…" : "Stand van de bedrijfsdata onbekend."}</p>
      <button className="btn-sm" disabled={busy} onClick={() => void reread()}>Status opnieuw lezen</button>
    </div>}
    <div className="card-b">
      {!local && !error && <Loading>Bedrijfsdata laden…</Loading>}
      {error && <p role="alert">{error}</p>}
      {local && allBlocked && <p>Bevestig eerst een bronidentifier; voor EODHD is ook de API-sleutel nodig.</p>}
      {progress && <p role="status">Afgehandeld: {progress.handled} van {progress.parts.length}</p>}
      {!busy && progress && <p>{complete ? "De afgesproken import is afgerond." :
        "De import is niet volledig afgerond; bekijk de uitkomsten per onderdeel."}</p>}
      {!busy && progress && <p aria-label="Samenvatting import">
        {progress.parts.map((part) => `${part === "esef" ? "ESEF" : part}: ${results[part] ? outcomeText(part, results[part].outcome) : "niet uitgevoerd"}`).join(" · ")}
      </p>}
      {retry.length > 0 && <button disabled={busy} onClick={() => void run(retry)}>
        Mislukte onderdelen opnieuw proberen: {retry.join(", ")}</button>}
    </div>
    {local && <div className="table-box" tabIndex={0} role="region" aria-label={`Tabel ${listingLabel} verschuiven`}>
      <table className="table table-stack company-data" aria-label={`Bedrijfsdata ${listingLabel}`}>
        <thead><tr><th scope="col">Dataset</th><th scope="col">Opgeslagen bereik</th>
          <th scope="col">Laatste import</th><th scope="col" className="num">Feiten</th>
          <th scope="col">Actueel tot</th><th scope="col"><span className="visually-hidden">Handeling</span></th></tr></thead>
        <tbody>{PARTS.map((part) => {
          const notApplicable = part === "esef" && esefExcluded;
          const row = rows?.[part];
          const cause = notApplicable ? undefined : blocked(part);
          // De ontbrekende sleutel komt uit de lezing en geldt alleen bij een geldige stand.
          const shownCause = rows || part === "esef" || part === "markt" || !eodhd ? cause : undefined;
          const task = part === "markt" ? local.market?.taak : null;
          const result = notApplicable ? undefined : task ? { outcome: task.status, reason: task.reden ?? undefined } : results[part];
          return <tr key={part}>
            <td><strong>{NAME[part]}</strong>
              {notApplicable ? <Badge>niet van toepassing</Badge> : shownCause ? <Badge>geblokkeerd</Badge>
                : row && row.freshness !== "current" && <Badge>{row.freshness === "missing" ? "ontbreekt" : "verouderd"}</Badge>}
              {shownCause && <span className="cell-sub">{shownCause}</span>}
              {part === "markt" && marketError && <span role="alert" className="cell-sub">Status Marktgegevens onbekend: {marketError}</span>}
              {row?.failure && <span className="cell-sub">{row.failure}</span>}
              {result && <span role="status" className="cell-sub">{outcomeText(part, result.outcome)}
                {result.reason && <> · {result.reason}</>}</span>}
            </td>
            <td>{notApplicable ? "Alleen voor noteringen in de EU en de EER" : row?.range ?? ""}
              {part === "markt" && row && rente && marketStarted === startedAt && <span className="cell-sub">{rente}</span>}
            </td>
            <td>{row?.last ? formatDateTime(row.last) : ""}</td>
            <td className="num" data-label="Feiten">{row?.facts == null ? "" : groupDigits(String(row.facts))}</td>
            <td>{row?.until ? formatDate(row.until) : ""}</td>
            <td className="stack-action">
              {!notApplicable && (part === "esef" && !esef
                ? <a href="#gegevens" onClick={onIdentity}>Rapportage-identiteit zoeken</a>
                : <button className="btn-sm" disabled={busy || (part === "markt" && marketBusy) || !!cause || results[part]?.needsRead}
                  onClick={() => void run([part])}>{result ? "Opnieuw proberen" : "Importeren"}</button>)}
              {!notApplicable && results[part]?.needsRead && <button className="btn-sm" disabled={busy}
                onClick={() => void reread(part)}>Status opnieuw lezen</button>}
            </td></tr>;
        })}</tbody>
      </table></div>}
    <div className="card-note">
      <p>Importeren haalt gegevens op bij EODHD, SEC, ESEF en openbare marktbronnen en slaat ze lokaal op. Welke waarden tellen, bepaal je
        in Bevestiging. <a href="#bevestiging" onClick={() => callbacks.current.onChanged?.()}>Gegevens controleren</a></p>
      <p>{EXPLAIN}</p>
    </div>
  </section>;
}
