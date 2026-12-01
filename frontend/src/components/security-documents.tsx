"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { DocumentDelete } from "@/components/document-delete";
import { DocumentReader } from "@/components/document-reader";
import { conceptName, type PartReport } from "@/components/dossier-overview";
import { Badge, Empty, Loading, Question, StatusLine, formatDateTime, type Ask } from "@/components/ui";

import {
  addDocument,
  addDocumentFromUrl,
  downloadDocument,
  errorMessage,
  isUnauthorized,
  latestReportSearch,
  listDocuments,
  searchPassages,
  setDocumentSource,
  SOURCE_TYPES,
  startExtraction,
  startAllFigures,
  startFigures,
  startReportSearch,
  type DocumentExtraction,
  type DocumentInfo,
  type PassageHit,
  type PassageSearch,
  type DocumentSource,
  type DocumentSourceType,
  type FigureRun,
  type ReportSearch,
} from "@/lib/api-client";

type ListState =
  | { status: "loading" }
  | { status: "error"; message: string }
  // `read`: de verversing waaruit de lijst komt; een nieuwere maakt de lijst oud.
  | { status: "ready"; documents: DocumentInfo[]; read: number };

type Action = { status: "idle" } | { status: "busy"; label: string } |
  { status: "done"; message: string } | { status: "error"; message: string };

const MAX_BYTES = 50 * 1024 * 1024;
const TYPE_LABEL: Record<DocumentInfo["media_type"], string> = {
  "application/pdf": "PDF",
  "text/html": "HTML",
  "text/plain": "Tekst",
};

const SOURCE_LABEL: Record<DocumentSourceType, string> = {
  jaarverslag: "Jaarverslag",
  kwartaalbericht: "Kwartaalbericht",
  transcript: "Transcript",
  presentatie: "Presentatie",
  toezichthouder: "Toezichthouder",
  statistiek: "Statistiek",
  overig: "Overig",
};

// Een brontype in wording: leeg tot de eigenaar bewust kiest.
type SourceDraft = { type: DocumentSourceType | ""; description: string };
const EMPTY_SOURCE: SourceDraft = { type: "", description: "" };

function sourceLabel(document: DocumentInfo): string {
  const label = SOURCE_LABEL[document.source_type];
  return document.source_description ? `${label}: ${document.source_description}` : label;
}

// Het verzoek als de keuze compleet is: een type, en bij Overig een omschrijving.
function completeSource(draft: SourceDraft): DocumentSource | null {
  if (draft.type === "") return null;
  if (draft.type !== "overig") return { source_type: draft.type, source_description: null };
  const description = draft.description.trim();
  return description ? { source_type: "overig", source_description: description } : null;
}

// Brontype verplicht; de omschrijving alleen bij Overig.
function SourceFields({ id, draft, disabled, onChange }: {
  id: string; draft: SourceDraft; disabled: boolean; onChange: (draft: SourceDraft) => void;
}) {
  return (
    <>
      <label htmlFor={`${id}-type`}>Brontype</label>
      <select id={`${id}-type`} required value={draft.type} disabled={disabled}
        onChange={(event) => {
          const type = SOURCE_TYPES.find((item) => item === event.target.value) ?? "";
          onChange({ type, description: type === "overig" ? draft.description : "" });
        }}>
        <option value="" disabled>Kies een brontype…</option>
        {SOURCE_TYPES.map((type) => <option key={type} value={type}>{SOURCE_LABEL[type]}</option>)}
      </select>
      {draft.type === "overig" && (
        <>
          <label htmlFor={`${id}-description`}>Omschrijving</label>
          <input id={`${id}-description`} required maxLength={200} value={draft.description}
            disabled={disabled} onChange={(event) => onChange({ ...draft, description: event.target.value })} />
        </>
      )}
    </>
  );
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  const kb = bytes / 1024;
  if (kb < 1024) return `${kb.toLocaleString("nl-NL", { maximumFractionDigits: 0 })} kB`;
  return `${(kb / 1024).toLocaleString("nl-NL", { maximumFractionDigits: 1 })} MB`;
}

// Zolang een document `bezig` is, ververst de lijst zichzelf.
const POLL_MS = 3_000;

function count(value: number, one: string, many: string): string {
  return `${value.toLocaleString("nl-NL")} ${value === 1 ? one : many}`;
}

// De tekststatus, eerlijk: een scan of deels lege PDF zegt hoeveel pagina's geen tekst hebben.
function extractionLabel(document: DocumentInfo): string {
  const extraction = document.extraction;
  if (!extraction) return "Tekst niet uitgelezen";
  const pdf = document.media_type === "application/pdf";
  const items = extraction.item_count ?? 0;
  const empty = extraction.empty_count ?? 0;
  switch (extraction.status) {
    case "bezig":
      return `Tekst uitlezen… (gestart ${formatDateTime(extraction.started_at)})`;
    case "gereed":
      if (!pdf) return `Tekst uitgelezen: ${count(items, "passage", "passages")}`;
      return `Tekst uitgelezen: ${count(items, "pagina", "pagina's")}` +
        (empty > 0 ? `, waarvan ${count(empty, "pagina", "pagina's")} zonder tekst` : "");
    case "geen_tekst":
      return pdf
        ? `Geen tekst gevonden: ${count(items, "pagina", "pagina's")} zonder tekst (scan?); niet gelezen`
        : "Geen tekst gevonden; niet gelezen";
    case "mislukt":
      return `Uitlezen mislukt: ${extraction.reason ?? "onbekende reden"}`;
  }
}

// Het aantal pagina's of passages van een uitgelezen document.
function itemCount(document: DocumentInfo): string {
  const items = document.extraction?.item_count ?? 0;
  return document.media_type === "application/pdf"
    ? count(items, "pagina", "pagina's") : count(items, "passage", "passages");
}

// De extractieregel staat er alleen als hij meer zegt dan badge en aantal: niet uitgelezen,
// bezig, mislukt, geen tekst, of pagina's zonder tekst in een PDF.
function showExtractionLabel(document: DocumentInfo): boolean {
  const extraction = document.extraction;
  return extraction?.status !== "gereed" ||
    (document.media_type === "application/pdf" && (extraction.empty_count ?? 0) > 0);
}

// Badge voor de extractiestatus; de tekst ernaast blijft de uitleg.
const EXTRACTION_BADGE: Record<DocumentExtraction["status"], string> = {
  gereed: "extractie gereed", bezig: "extractie bezig", geen_tekst: "geen tekst", mislukt: "mislukt",
};

// Cijfers uit documenten (documentcijfers): alleen bij een jaarverslag of kwartaalbericht.
function readsFigures(document: DocumentInfo): boolean {
  return document.source_type === "jaarverslag" || document.source_type === "kwartaalbericht";
}

const PROVIDER_NAMES: Record<FigureRun["provider"], string> = { codex: "Codex", claude: "Claude" };

function figuresLabel(document: DocumentInfo): string | null {
  const run = document.figures;
  if (!run) return null;
  // Welke provider en welk model lazen; het model is er pas na een uitgevoerde beurt.
  const reader = `${PROVIDER_NAMES[run.provider]}${run.model ? `, ${run.model}` : ""}`;
  switch (run.status) {
    case "bezig":
      return `Cijfers lezen met ${reader}… (gestart ${formatDateTime(run.started_at)})`;
    case "gereed":
      return `Cijfers (${reader}): ${run.accepted ?? 0} geaccepteerd, ${run.rejected ?? 0} afgewezen`;
    case "mislukt":
      return `Cijfers lezen met ${reader} mislukt: ${run.reason ?? "onbekende reden"}`;
  }
}

// Wat dit onderdeel aan Te doen doorgeeft: documenten waarvan de extractie mislukt is.
function report(documents: DocumentInfo[]): PartReport {
  return { points: documents.filter((item) => item.extraction?.status === "mislukt").map((item) => ({
    key: `documenten|${item.id}`, part: "documenten", what: item.filename, mono: true, status: "mislukt",
    reason: `Uitlezen mislukt: ${item.extraction?.reason ?? "onbekende reden"}`,
  })) };
}

// Alleen een http(s)-adres wordt een link; de API weigert andere al bij het toevoegen.
function isWebUrl(value: string): boolean {
  return /^https?:\/\//i.test(value);
}

type SearchState = { status: "idle" } | { status: "busy" } | { status: "error"; message: string } |
  { status: "ready"; result: PassageSearch };

// De vindplaats als link, zoals in de bevestiging; een klik opent de lezer hier op die positie.
function hitHref(securityId: string, hit: PassageHit): string {
  const query = new URLSearchParams({ document: hit.document_id, positie: String(hit.position) });
  return `/aandelen/${encodeURIComponent(securityId)}?${query.toString()}`;
}

// Zoeken in de uitgelezen tekst (F2.8 zoeken). De API valideert de zoekterm; een weigering
// staat bij het veld. Het fragment is platte tekst; treffers krijgen <mark>.
function DocumentSearch({ securityId, onOpen, onLocked }: {
  securityId: string; onOpen: (documentId: string, position: number) => void; onLocked: () => void;
}) {
  const [term, setTerm] = useState("");
  const [state, setState] = useState<SearchState>({ status: "idle" });
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    setState({ status: "busy" });
    searchPassages(securityId, term, controller.signal).then(
      (result) => { if (!controller.signal.aborted) setState({ status: "ready", result }); },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) onLocked();
        else setState({ status: "error", message: errorMessage(error) });
      },
    );
  }

  const results = state.status !== "idle";
  return (
    <>
      <form onSubmit={submit} className="form-row area-search" role="search" aria-label="Zoeken in documenten">
        <label htmlFor="document-search">Zoeken in documenten</label>
        <input id="document-search" type="search" className="input" value={term}
          aria-invalid={state.status === "error"}
          aria-describedby={state.status === "error" ? "document-search-error" : undefined}
          onChange={(event) => setTerm(event.target.value)} />
        <button type="submit" disabled={state.status === "busy"}>Zoeken</button>
      </form>
      {results && <div className="area-hits">
      {state.status === "busy" && <p role="status">Zoeken…</p>}
      {state.status === "error" && <p id="document-search-error" role="alert">{state.message}</p>}
      {state.status === "ready" && state.result.hits.length === 0 && (
        <p role="status">Geen treffers in uitgelezen documenten</p>
      )}
      {state.status === "ready" && state.result.hits.length > 0 && (
        <ul className="search-hits" aria-label="Zoekresultaten">
          {state.result.hits.map((hit) => (
            <li key={`${hit.document_id}-${hit.position}`}>
              <a href={hitHref(securityId, hit)}
                onClick={(event) => { event.preventDefault(); onOpen(hit.document_id, hit.position); }}>
                {hit.filename} · {hit.media_type === "application/pdf" ? "p." : "passage"} {hit.position}
              </a>
              <span className="muted">
                {formatDateTime(hit.added_at)} · <span title={hit.sha256}>{hit.sha256.slice(0, 12)}</span>
                {hit.withdrawn_at && " · ingetrokken"}
              </span>
              <p className="fragment">
                {hit.fragment.map((part, index) => part.hit
                  ? <mark key={index}>{part.text}</mark>
                  : <span key={index}>{part.text}</span>)}
              </p>
            </li>
          ))}
        </ul>
      )}
      {state.status === "ready" && state.result.truncated && (
        <p className="muted">Meer dan 50 treffers; verfijn de zoekterm.</p>
      )}
      </div>}
    </>
  );
}

// Documenten in het dossier: toevoegen met brontype (bestand of URL), lijst (nieuwste eerst), brontype
// corrigeren, ophalen als download, de tekstextractie met status en opnieuw starten, en
// verwijderen na bevestiging, ook bij een ingetrokken document. Houdt een keuze, snapshot of
// citaat het tegen, dan trekt de API het in: het blijft staan en te lezen.
// De bestandsnaam opent een document: dan staan de acties erbij en, na het uitlezen, de lezer.
// Downloaden bewaart het document als bestand; het opent nooit als pagina.
// Rapporten zoeken (rapporten-zoeken): de status van de laatste zoekrun in één regel.
function reportSearchLabel(search: ReportSearch): string {
  const finder = `${PROVIDER_NAMES[search.provider]}${search.model ? `, ${search.model}` : ""}`;
  switch (search.status) {
    case "bezig":
      return `Rapporten zoeken met ${finder}… (gestart ${formatDateTime(search.started_at)}); ` +
        `${search.candidates.length} kandidaten verwerkt`;
    case "gereed": {
      const count = (outcome: ReportSearch["candidates"][number]["outcome"]) =>
        search.candidates.filter((item) => item.outcome === outcome).length;
      const when = formatDateTime(search.finished_at ?? search.started_at);
      if (search.reason) return `Rapporten zoeken (${when}): ${search.reason}.`;
      return `Rapporten gezocht met ${finder} (${when}): ${count("toegevoegd")} toegevoegd, ` +
        `${count("al aanwezig")} al aanwezig, ${count("overgeslagen") + count("grens bereikt")} overgeslagen`;
    }
    case "mislukt":
      return `Rapporten zoeken met ${finder} mislukt (${formatDateTime(search.finished_at ?? search.started_at)}): ` +
        `${search.reason ?? "onbekende reden"}`;
  }
}

// De verstreken tijd sinds `since`, als "<m> min <s> s".
function elapsed(since: string, now: number): string {
  const seconds = Math.max(0, Math.floor((now - Date.parse(since)) / 1000));
  return `${Math.floor(seconds / 60)} min ${seconds % 60} s`;
}

// De bestandsnaam uit een kandidaat-URL; de hele URL als die er geen heeft.
function urlFilename(url: string): string {
  try {
    return new URL(url).pathname.split("/").filter(Boolean).pop() ?? url;
  } catch {
    return url;
  }
}

// De voortgang van een lopende zoekrun: eerst de zoekbeurt met een meelopende tijd, daarna het
// ophalen van de kandidaten met een balk.
function ReportSearchProgress({ search }: { search: ReportSearch }) {
  const [now, setNow] = useState(() => Date.now());
  const searching = search.candidates.length === 0;
  useEffect(() => {
    if (!searching) return;
    const timer = setInterval(() => setNow(Date.now()), 1_000);
    return () => clearInterval(timer);
  }, [searching]);
  if (searching) {
    return (
      <>
        <p role="status" className="status-line">
          {PROVIDER_NAMES[search.provider]} zoekt rapporten… {elapsed(search.started_at, now)}
        </p>
        <span className="muted">Dit duurt meestal enkele minuten.</span>
      </>
    );
  }
  const total = search.candidates.length;
  const done = search.candidates.filter((item) => item.outcome !== "wacht").length;
  return (
    <>
      <p role="status" className="status-line">Documenten ophalen: {done} van {total}</p>
      <progress className="report-progress" value={done} max={total}
        aria-label={`${done} van ${total} kandidaten verwerkt`} />
    </>
  );
}

// De knop "Rapporten zoeken" met de status van de laatste zoekrun en per kandidaat de uitkomst.
// Tijdens een zoekrun leest het onderdeel de zoekrun en de documentenlijst steeds opnieuw, zodat
// toegevoegde rapporten meteen verschijnen. De knop heet dan "Opnieuw zoeken": na bevestiging
// vervangt een nieuwe zoekrun de lopende, ook een die na het wegvallen van het API-proces op
// `bezig` is blijven staan. Zolang de laatste zoekrun van dit aandeel niet gelezen is, is de knop
// uitgeschakeld: een lopende zoekrun mag nooit zonder bevestiging worden vervangen. Ook na een
// mislukte start leest het onderdeel de laatste zoekrun eerst opnieuw: de server kan de zoekrun
// gestart hebben terwijl het antwoord verloren ging.
function ReportSearchPanel({ securityId, disabled, onLocked, onProgress }: {
  securityId: string; disabled: boolean; onLocked: () => void; onProgress: () => void;
}) {
  const [search, setSearch] = useState<ReportSearch | null>(null);
  // Het aandeel waarvan de laatste zoekrun is gelezen; pas dan is bekend of er een loopt.
  const [readFor, setReadFor] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [readError, setReadError] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  const [ask, setAsk] = useState<Ask | null>(null);
  const [tick, setTick] = useState(0);
  // Telt de afgeronde lezingen; elke lezing, ook een mislukte, plant de volgende in.
  const [reads, setReads] = useState(0);
  // Een start verhoogt dit nummer bij begin en einde: een lezing die daarvóór vertrok, kan de
  // toestand van vóór de start teruggeven en wordt genegeerd.
  const epoch = useRef(0);
  const progress = useRef(onProgress);
  useEffect(() => { progress.current = onProgress; }, [onProgress]);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);

  useEffect(() => {
    const controller = new AbortController();
    const issued = epoch.current;
    const stale = () => controller.signal.aborted || epoch.current !== issued;
    latestReportSearch(securityId, controller.signal).then(
      (found) => {
        if (stale()) return;
        setSearch(found);
        setReadFor(securityId);
        setReadError(null);
        setReads((value) => value + 1);
        if (tick > 0) progress.current();
      },
      (failure: unknown) => {
        if (stale()) return;
        if (isUnauthorized(failure)) { locked.current(); return; }
        setReadError(errorMessage(failure));
        setReads((value) => value + 1);
      },
    );
    return () => controller.abort();
  }, [securityId, tick]);

  // Ook na een mislukte lezing, ook met dezelfde melding, blijft een lopende zoekrun ververst.
  useEffect(() => {
    if (search?.status !== "bezig") return;
    const timer = setTimeout(() => setTick((value) => value + 1), POLL_MS);
    return () => clearTimeout(timer);
  }, [search, reads]);

  function start() {
    if (starting) return;
    setStarting(true);
    setError(null);
    epoch.current += 1;
    startReportSearch(securityId, new AbortController().signal).then(
      (started) => { epoch.current += 1; setSearch(started); setStarting(false); },
      (failure: unknown) => {
        epoch.current += 1;
        setStarting(false);
        if (isUnauthorized(failure)) { locked.current(); return; }
        setError(errorMessage(failure));
        // De start kan serverzijdig geslaagd zijn; de knop wacht op een nieuwe lezing.
        setReadFor(null);
        setTick((value) => value + 1);
      },
    );
  }

  const known = readFor === securityId;
  const running = search?.status === "bezig" ? search : null;

  function click() {
    if (!known) return;
    if (!running) {
      start();
      return;
    }
    setAsk({
      label: "Opnieuw zoeken",
      text: `Er loopt al een zoekrun (gestart ${formatDateTime(running.started_at)}). ` +
        "Een nieuwe zoekrun vervangt die. Doorgaan?",
      confirm: "Opnieuw zoeken",
      cancel: "Annuleren",
      onConfirm: start,
    });
  }

  return (
    <div className="report-search" aria-label="Rapporten zoeken">
      <div className="form-row">
        <button type="button" className="btn-sm" disabled={disabled || starting || !known}
          onClick={click}>
          {running ? "Opnieuw zoeken" : "Rapporten zoeken"}
        </button>
        {!running && (
          <span className="muted">
            Zoekt kwartaalberichten en jaarverslagen voor de open perioden en voegt ze toe.
          </span>
        )}
      </div>
      {ask && <Question ask={ask} onClose={() => setAsk(null)} />}
      {starting && <p role="status">Rapporten zoeken starten…</p>}
      {error && <p role="alert">{error}</p>}
      {readError && (
        <div role="alert">
          <p>Laatste zoekrun lezen mislukt: {readError}</p>
          <button type="button" onClick={() => { setReadError(null); setTick((value) => value + 1); }}>
            Opnieuw proberen</button>
        </div>
      )}
      {running && <ReportSearchProgress key={running.id} search={running} />}
      {search && !running && <StatusLine>{reportSearchLabel(search)}</StatusLine>}
      {search && search.periods.length > 0 && (
        <span className="muted">Gevraagd: {search.periods.map((period) => period.label).join(", ")}</span>
      )}
      {search && search.candidates.length > 0 && (
        <ul aria-label="Kandidaten van de laatste zoekrun">
          {search.candidates.map((item, index) => item.outcome === "wacht" ? (
            <li key={index}>{item.period} · {urlFilename(item.url)} · wacht…</li>
          ) : (
            <li key={index}>
              {item.period} · {item.outcome}
              {item.reason && <>: {item.reason}</>}
              {" "}·{" "}
              {isWebUrl(item.url) ? (
                <a href={item.url} target="_blank" rel="noopener noreferrer">{item.url}</a>
              ) : item.url}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

// `open` opent bij het laden de leesweergave van één document op een beginpositie, zoals
// de vindplaats van een waarneming in de bevestiging.
export function SecurityDocuments({ securityId, open = null, visit = 0, onLocked, onReport }: {
  securityId: string; open?: { documentId: string; position: number; snapshotId?: string } | null; visit?: number;
  onLocked: () => void; onReport?: (report: PartReport) => void;
}) {
  const [sourceUrl, setSourceUrl] = useState("");
  const [list, setList] = useState<ListState>({ status: "loading" });
  const [action, setAction] = useState<Action>({ status: "idle" });
  const [file, setFile] = useState<File | null>(null);
  const [source, setSource] = useState<SourceDraft>(EMPTY_SOURCE);
  const [url, setUrl] = useState("");
  const [urlSource, setUrlSource] = useState<SourceDraft>(EMPTY_SOURCE);
  const [adding, setAdding] = useState(false);
  const [editing, setEditing] = useState<{ id: string; draft: SourceDraft } | null>(null);
  const [reload, setReload] = useState(0);
  const [reading, setReading] = useState<string | null>(open?.documentId ?? null);
  const [start, setStart] = useState(open);
  const [historical, setHistorical] = useState<ListState>({ status: "loading" });
  // Telt de klikken op een treffer: elke klik maakt de lezer opnieuw aan op de beginpositie,
  // ook als het dezelfde treffer is en de lezer intussen elders staat.
  const [opened, setOpened] = useState(0);
  const [confirming, setConfirming] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const pending = useRef<AbortController | null>(null);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  useEffect(() => () => pending.current?.abort(), []);
  const reported = useRef(onReport);
  useEffect(() => { reported.current = onReport; }, [onReport]);
  useEffect(() => {
    // Nog niets gelezen (ook na opnieuw monteren) of een herlezing loopt: een eerder
    // doorgegeven stand geldt niet.
    if (list.status === "error") reported.current?.({ points: [], failed: true });
    else if (list.status === "loading" || list.read !== reload) reported.current?.({ points: [], loading: true });
    else reported.current?.(report(list.documents));
  }, [list, reload]);

  useEffect(() => {
    const controller = new AbortController();
    listDocuments(securityId, controller.signal).then(
      (documents) => {
        if (controller.signal.aborted) return;
        setList({ status: "ready", documents, read: reload });
        // Het geopende document blijft open zolang het in de lijst staat; de lezer verschijnt
        // alleen bij een gereed uitgelezen document.
        setReading((id) => documents.some((item) => item.id === id) ||
          (id === open?.documentId && open.snapshotId) ? id : null);
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else setList({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [securityId, reload, open?.documentId, open?.snapshotId]);

  // Alleen de aangeklikte historische bron gebruikt snapshottoegang. Deze lijst is
  // geen dossierlijst: de actuele slotkoersvaluta kan inmiddels zijn veranderd.
  useEffect(() => {
    if (!start?.snapshotId) return;
    const controller = new AbortController();
    listDocuments(securityId, controller.signal, start.snapshotId).then(
      (documents) => {
        if (!controller.signal.aborted) setHistorical({ status: "ready", documents, read: reload });
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else setHistorical({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [securityId, start?.snapshotId, reload]);

  // Elke nieuwe lijst met een document `bezig` plant de volgende verversing.
  useEffect(() => {
    if (list.status !== "ready" || !list.documents.some((item) =>
      item.extraction?.status === "bezig" || item.figures?.status === "bezig")) return;
    const timer = setTimeout(() => setReload((value) => value + 1), POLL_MS);
    return () => clearTimeout(timer);
  }, [list]);

  function run<T>(label: string, work: (signal: AbortSignal) => Promise<T>, done: (result: T) => string) {
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    setAction({ status: "busy", label });
    work(controller.signal).then(
      (result) => { if (!controller.signal.aborted) setAction({ status: "done", message: done(result) }); },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else setAction({ status: "error", message: errorMessage(error) });
      },
    );
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const chosen = completeSource(source);
    if (!file || !chosen || action.status === "busy") return;
    if (file.size === 0) { setAction({ status: "error", message: "Het bestand is leeg." }); return; }
    if (file.size > MAX_BYTES) {
      setAction({ status: "error", message: "Het bestand is groter dan 50 MB." });
      return;
    }
    const known = list.status === "ready" ? new Set(list.documents.map((item) => item.id)) : new Set<string>();
    run(`${file.name} toevoegen…`, (signal) => addDocument(securityId, file, chosen, signal, sourceUrl.trim()), (added) => {
      setFile(null);
      setSource(EMPTY_SOURCE);
      if (input.current) input.current.value = "";
      setReload((value) => value + 1);
      // Een bestaand document houdt zijn eigen brontype; zeg welk.
      return known.has(added.id)
        ? `${added.filename} stond al in dit dossier, met brontype ${sourceLabel(added)}.`
        : `${added.filename} is toegevoegd als ${sourceLabel(added)}.`;
    });
  }

  function submitUrl(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const chosen = completeSource(urlSource);
    const address = url.trim();
    if (!address || !chosen || action.status === "busy") return;
    const known = list.status === "ready" ? new Set(list.documents.map((item) => item.id)) : new Set<string>();
    run(`${address} ophalen…`, (signal) => addDocumentFromUrl(securityId, address, chosen, signal), (added) => {
      setUrl("");
      setUrlSource(EMPTY_SOURCE);
      setReload((value) => value + 1);
      return known.has(added.id)
        ? `${added.filename} stond al in dit dossier, met brontype ${sourceLabel(added)}.`
        : `${added.filename} is opgehaald en toegevoegd als ${sourceLabel(added)}.`;
    });
  }

  function saveSource(event: FormEvent<HTMLFormElement>, document: DocumentInfo, draft: SourceDraft) {
    event.preventDefault();
    const chosen = completeSource(draft);
    if (!chosen || action.status === "busy") return;
    run(`Brontype van ${document.filename} wijzigen…`,
      (signal) => setDocumentSource(securityId, document.id, chosen, signal), (changed) => {
        setEditing(null);
        setReload((value) => value + 1);
        return `${changed.filename} heeft nu brontype ${sourceLabel(changed)}.`;
      });
  }

  function extract(document: DocumentInfo) {
    if (action.status === "busy") return;
    run(`Uitlezen van ${document.filename} starten…`,
      (signal) => startExtraction(securityId, document.id, signal), (extraction) => {
        // De nieuwe extractie geldt meteen: de lezer met de oude tekst sluit, ook vóór de
        // verversing van de lijst.
        setList((current) => current.status === "ready" ? { ...current, documents: current.documents.map(
          (item) => item.id === document.id ? { ...item, extraction } : item) } : current);
        setReload((value) => value + 1);
        return `Uitlezen van ${document.filename} is gestart.`;
      });
  }

  function readFigures(document: DocumentInfo) {
    if (busy || readingFigures) return;
    run(`Cijfers van ${document.filename} opnieuw lezen…`,
      (signal) => startFigures(securityId, document.id, signal), (figures) => {
        setList((current) => current.status === "ready" ? { ...current, documents: current.documents.map(
          (item) => item.id === document.id ? { ...item, figures } : item) } : current);
        setReload((value) => value + 1);
        return `Cijfers lezen van ${document.filename} is gestart.`;
      });
  }

  function readAllFigures() {
    if (busy || readingFigures) return;
    run("Alle cijfers opnieuw lezen…", (signal) => startAllFigures(securityId, signal), (runs) => {
      setReload((value) => value + 1);
      return runs.length === 1
        ? "Cijfers lezen is gestart voor 1 document."
        : `Cijfers lezen is gestart voor ${runs.length} documenten, na elkaar.`;
    });
  }

  // Na Verwijderen: de statusregel met uitkomst en reden; een verwijderd document sluit met
  // zijn brontypeformulier, en de lijst ververst.
  function removed(document: DocumentInfo, message: string, deleted: boolean) {
    setConfirming(null);
    if (deleted) {
      setReading((id) => id === document.id ? null : id);
      setEditing((current) => current?.id === document.id ? null : current);
    }
    setReload((value) => value + 1);
    setAction({ status: "done", message });
  }

  function download(document: DocumentInfo) {
    if (action.status === "busy") return;
    run(`${document.filename} ophalen…`, (signal) => downloadDocument(securityId, document.id, signal,
      start?.documentId === document.id ? start.snapshotId : undefined), (blob) => {
      const url = URL.createObjectURL(blob);
      const link = window.document.createElement("a");
      link.href = url;
      link.download = document.filename;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 60_000);
      return `${document.filename} is gedownload.`;
    });
  }

  // Een zoektreffer: de lezer van dat document opent op die positie en komt in beeld.
  function openHit(documentId: string, position: number) {
    setEditing(null);
    setConfirming(null);
    setStart({ documentId, position });
    setOpened((value) => value + 1);
    setReading(documentId);
  }

  const busy = action.status === "busy";
  const readingFigures = list.status === "ready" && (list.read !== reload ||
    list.documents.some((item) => item.figures?.status === "bezig"));
  const readerList = start?.snapshotId ? historical : list;
  const reader = readerList.status === "ready"
    ? readerList.documents.find((item) => item.id === reading &&
      (start?.snapshotId || item.extraction?.status === "gereed")) : undefined;

  // Een document openen of sluiten. Openen leest de lijst opnieuw, zodat de lezer de
  // actuele extractie toont.
  function toggle(document: DocumentInfo) {
    setStart(null);
    setEditing(null);
    setConfirming(null);
    setReading(reading === document.id ? null : document.id);
    if (reading !== document.id) setReload((value) => value + 1);
  }

  function closeAdd() {
    setAdding(false);
    setFile(null);
    setSource(EMPTY_SOURCE);
    setUrl("");
    setUrlSource(EMPTY_SOURCE);
  }

  // Volgorde in de DOM: zoeken, lijst, lezer. Op een breed scherm staat de lijst links (360 px)
  // en de lezer rechts. Op een smal scherm vervangt de lezer de lijst tot "Tekst sluiten"; alleen
  // de regel van het open document blijft erboven, zodat zijn acties bereikbaar zijn.
  return (
    <section aria-label="Documenten">
      <div className={reader ? "documents-layout has-reader" : "documents-layout"}>
      <DocumentSearch securityId={securityId} onOpen={openHit} onLocked={() => locked.current()} />
      <div className="area-list card">
      <div className="card-h">
        <h3>Alle documenten</h3>
        {list.status === "ready" && list.documents.some(readsFigures) && (
          <button type="button" className="btn-sm" onClick={readAllFigures}
            disabled={busy || readingFigures}>
            Alle cijfers opnieuw lezen</button>
        )}
        {!adding && <button type="button" className="btn-sm" onClick={() => setAdding(true)}>Document toevoegen</button>}
      </div>
      <ReportSearchPanel securityId={securityId} disabled={busy} onLocked={() => locked.current()}
        onProgress={() => setReload((value) => value + 1)} />
      {adding && (
        <div className="documents-add">
          <form onSubmit={submit} className="form-row" aria-label="Bestand toevoegen">
            <label htmlFor="document-file">PDF, HTML of tekstbestand, tot 50 MB</label>
            <label htmlFor="document-file" className="file-choice">Kies een bestand</label>
            <input id="document-file" ref={input} type="file"
              accept="application/pdf,text/html,text/plain,.pdf,.html,.htm,.txt"
              disabled={busy} onChange={(event) => { setFile(event.target.files?.[0] ?? null); setAction({ status: "idle" }); }} />
            <label htmlFor="document-source-url">Bron-URL bij dit bestand</label>
            <input id="document-source-url" type="url" value={sourceUrl} disabled={busy}
              onChange={(event) => setSourceUrl(event.target.value)} />
            <SourceFields id="document-source" draft={source} disabled={busy} onChange={setSource} />
            <button type="submit" className="btn-primary" disabled={!file || !completeSource(source) || busy}>Toevoegen</button>
          </form>
          <form onSubmit={submitUrl} className="form-row" aria-label="Toevoegen vanaf URL">
            <label htmlFor="document-url">Toevoegen vanaf URL (PDF, HTML of tekst)</label>
            <input id="document-url" type="url" required maxLength={2048} value={url} disabled={busy}
              placeholder="https://…" onChange={(event) => { setUrl(event.target.value); setAction({ status: "idle" }); }} />
            <SourceFields id="document-url-source" draft={urlSource} disabled={busy} onChange={setUrlSource} />
            <button type="submit" disabled={!url.trim() || !completeSource(urlSource) || busy}>Ophalen</button>
          </form>
          <button type="button" disabled={busy} onClick={closeAdd}>Annuleren</button>
        </div>
      )}
      {action.status !== "idle" && (
        <div className="card-status">
          {action.status === "busy" && <p role="status">{action.label}</p>}
          {action.status === "done" && <p role="status">{action.message}</p>}
          {action.status === "error" && <p role="alert">{action.message}</p>}
        </div>
      )}
      {list.status === "loading" && <div className="card-b"><Loading>Documenten laden…</Loading></div>}
      {list.status === "error" && <div className="card-b"><div role="alert"><p>{list.message}</p>
        <button type="button" onClick={() => { setList({ status: "loading" }); setReload((value) => value + 1); }}>
          Opnieuw proberen</button></div></div>}
      {list.status === "ready" && list.documents.length === 0 && (
        <div className="card-b"><Empty title="Geen documenten">Nog geen documenten.</Empty></div>
      )}
      {list.status === "ready" && list.documents.length > 0 && (
        <ul className="documents" aria-label="Documentenlijst">
          {list.documents.map((document) => {
            const isOpen = reading === document.id;
            const readable = document.extraction?.status === "gereed";
            return (
            <li key={document.id} className={isOpen ? "is-open" : undefined}>
              <button type="button" className="link filename" aria-expanded={isOpen}
                aria-controls={reader?.id === document.id ? `reader-${document.id}` : undefined}
                onClick={() => toggle(document)}>
                {document.filename}
              </button>
              <span className="muted">
                {[sourceLabel(document), TYPE_LABEL[document.media_type], formatSize(document.size_bytes),
                  ...(readable ? [itemCount(document)] : [])].join(" · ")}
              </span>
              <span className="muted">
                Toegevoegd {formatDateTime(document.added_at)}
                {document.extraction && <> <Badge>{EXTRACTION_BADGE[document.extraction.status]}</Badge></>}
              </span>
              {showExtractionLabel(document) && <span className="muted">{extractionLabel(document)}</span>}
              {figuresLabel(document) && <span className="muted">{figuresLabel(document)}</span>}
              {document.figures && document.figures.rejections.length > 0 && (
                <details className="muted">
                  <summary>Afgewezen waarden</summary>
                  <ul>
                    {document.figures.rejections.map((item, index) => (
                      <li key={index}>
                        {conceptName(item.concept) ?? item.concept} {item.period}
                        {item.position !== null && ` (p. ${item.position})`}: {item.reason}
                      </li>
                    ))}
                  </ul>
                </details>
              )}
              {document.withdrawn_at && (
                <span><Badge>ingetrokken</Badge> Ingetrokken op {formatDateTime(document.withdrawn_at)}</span>
              )}
              {document.origins.map((origin) => (
                <span key={origin.requested_url} className="muted">
                  Bron:{" "}
                  {isWebUrl(origin.requested_url) ? (
                    <a href={origin.requested_url} target="_blank" rel="noopener noreferrer">
                      {origin.requested_url}
                    </a>
                  ) : origin.requested_url}
                  {" "}· opgehaald {formatDateTime(origin.fetched_at)}
                </span>
              ))}
              {isOpen && (
                <span className="document-actions">
                  <button type="button" className="link" disabled={busy} onClick={() => extract(document)}
                    title={`Tekst opnieuw uitlezen: ${document.filename}`}>
                    {document.extraction ? "Opnieuw uitlezen" : "Tekst uitlezen"}
                  </button>
                  {readsFigures(document) && (
                    <button type="button" className="link" disabled={busy || readingFigures || !readable}
                      onClick={() => readFigures(document)}
                      title={`Cijfers opnieuw lezen: ${document.filename}`}>
                      Cijfers opnieuw lezen
                    </button>
                  )}
                  <button type="button" className="link" disabled={busy || editing?.id === document.id}
                    title={`Brontype wijzigen: ${document.filename}`}
                    onClick={() => setEditing({ id: document.id, draft: {
                      type: document.source_type, description: document.source_description ?? "" } })}>
                    Brontype wijzigen
                  </button>
                  {!(start?.snapshotId && start.documentId === document.id) && (
                  <button type="button" className="link" disabled={busy} onClick={() => download(document)}
                    title={`Downloaden: ${document.filename}`}>
                    Downloaden
                  </button>
                  )}
                  <button type="button" className="link link-danger" disabled={busy}
                    aria-expanded={confirming === document.id}
                    title={`Verwijderen: ${document.filename}`} onClick={() => setConfirming(document.id)}>
                    Verwijderen
                  </button>
                </span>
              )}
              {isOpen && editing?.id === document.id && (
                <form className="form-row box" aria-label={`Brontype van ${document.filename}`}
                  onSubmit={(event) => saveSource(event, document, editing.draft)}>
                  <SourceFields id={`source-${document.id}`} draft={editing.draft} disabled={busy}
                    onChange={(draft) => setEditing({ id: document.id, draft })} />
                  <button type="submit" disabled={!completeSource(editing.draft) || busy}>Opslaan</button>
                  <button type="button" disabled={busy} onClick={() => setEditing(null)}>Annuleren</button>
                </form>
              )}
              {isOpen && confirming === document.id && !busy && (
                <DocumentDelete securityId={securityId} document={document} visit={visit} onLocked={onLocked}
                  onDone={(message, deleted) => removed(document, message, deleted)}
                  onCancel={() => setConfirming(null)} />
              )}
            </li>
            );
          })}
        </ul>
      )}
      </div>
      {start?.snapshotId && historical.status === "error" && (
        <div className="area-reader" role="alert">
          <p>{historical.message}</p>
          <button type="button" onClick={() => setReload((value) => value + 1)}>Opnieuw proberen</button>
        </div>
      )}
      {reader && (
        <div className="area-reader">
          {start?.snapshotId && (
            <button type="button" disabled={busy} onClick={() => download(reader)}>Downloaden</button>
          )}
          {reader.extraction?.status === "gereed" ? (
          <DocumentReader key={`${reader.id}-${opened}`}
            securityId={securityId} documentId={reader.id} snapshotId={start?.documentId === reader.id ? start.snapshotId : undefined}
            filename={reader.filename} pdf={reader.media_type === "application/pdf"}
            total={reader.extraction.item_count ?? 1}
            start={start?.documentId === reader.id ? start.position : 1}
            reveal={start?.documentId === reader.id} onLocked={onLocked}
            onClose={() => { setStart(null); setReading(null); }} />
          ) : (
            <section id={`reader-${reader.id}`} className="document-reader" aria-label={`Bron van ${reader.filename}`}>
              <div className="reader-head">
                <h4>{reader.filename}</h4>
                <button type="button" className="link" onClick={() => { setStart(null); setReading(null); }}>Sluiten</button>
              </div>
              <p>{reader.media_type === "application/pdf" ? "Pagina" : "Passage"} {start?.position ?? 1}
                {reader.extraction?.item_count != null && ` van ${reader.extraction.item_count}`}</p>
              <p>{extractionLabel(reader)} Open het oorspronkelijke bestand via Downloaden.</p>
            </section>
          )}
        </div>
      )}
      </div>
    </section>
  );
}
