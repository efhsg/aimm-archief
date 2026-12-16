"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { DocumentDelete } from "@/components/document-delete";
import { DocumentReader } from "@/components/document-reader";
import { conceptName, type PartReport } from "@/components/dossier-overview";
import { Badge, Fold, Loading, MarkSign, Question, formatDateTime, type Ask } from "@/components/ui";

import {
  addDocument,
  addDocumentFromUrl,
  downloadDocument,
  errorMessage,
  getDocumentActualiteit,
  isUnauthorized,
  latestReportSearch,
  listDocuments,
  listOpenPeriods,
  searchPassages,
  setDocumentSource,
  SOURCE_TYPES,
  startExtraction,
  startFigures,
  startReportSearch,
  type DocumentActualiteit,
  type DocumentInfo,
  type PassageHit,
  type PassageSearch,
  type DocumentSource,
  type DocumentSourceType,
  type FigureRun,
  type OpenPeriod,
  type ReportSearch,
} from "@/lib/api-client";

type ListState =
  | { status: "loading" }
  | { status: "error"; message: string }
  // `read`: de verversing waaruit de lijst komt; een nieuwere maakt de lijst oud. `open`: de
  // gevraagde perioden zonder actief document, nieuwste eerst.
  | { status: "ready"; documents: DocumentInfo[]; open: OpenPeriod[]; read: number };

// Of de documenten actueel genoeg zijn voor een advies; los van de lijst, zodat een fout alleen
// deze regel raakt.
type ActualiteitState = { status: "loading" } | { status: "error"; message: string } |
  { status: "ready"; value: DocumentActualiteit };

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
// Zonder document `bezig` kijkt een stille meting zo vaak of een run of extractie begon of
// eindigde, zoals bij `aimm cijfers bijwerken` na een release.
const IDLE_POLL_MS = 10_000;

// Wat een run of extractie aan de lijst verandert: per document zijn laatste runs en status.
function runState(documents: DocumentInfo[]): string {
  return documents.map((item) => [item.id, item.extraction?.status, item.figures?.id, item.figures?.status]
    .join(":")).join("|");
}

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

// Cijfers uit documenten (documentcijfers): alleen bij een jaarverslag of kwartaalbericht.
function readsFigures(document: DocumentInfo): boolean {
  return document.source_type === "jaarverslag" || document.source_type === "kwartaalbericht";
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

// --- Perioden ------------------------------------------------------------------------------

const ROWS = ["Jaarverslag", "Kwartaal 1", "Kwartaal 2", "Kwartaal 3", "Kwartaal 4"] as const;
type Period = DocumentInfo["periods"][number];

// Jaar en rij uit het label: "2025" is een boekjaar (rij 0), "2025-Q2" kwartaal 2 van 2025.
export function slot(label: string): { year: number; row: number } | null {
  const match = /^(\d{4})(?:-Q([1-4]))?$/.exec(label);
  return match ? { year: Number(match[1]), row: match[2] ? Number(match[2]) : 0 } : null;
}

function slotKey(year: number, row: number): string {
  return `${year}-${row}`;
}

function byEnd(a: Period, b: Period): number {
  return a.end.localeCompare(b.end) || a.label.localeCompare(b.label);
}

function isActive(document: DocumentInfo): boolean {
  return document.withdrawn_at === null;
}

// "Jaarverslag 2025" of "Kwartaalbericht 2025-Q2" (de soort volgt het vakje); zonder periode de
// bestandsnaam.
function periodName(period: Period): string {
  return `${period.kind === "boekjaar" ? "Jaarverslag" : "Kwartaalbericht"} ${period.label}`;
}

// Soort en periode zoals de cellen van het raster ze noemen; zonder periode de bestandsnaam.
function cellName(document: DocumentInfo): string {
  return document.periods.length === 0 ? document.filename : document.periods.map(periodName).join(", ");
}

// De naam van een vakje: rij 0 is het jaarverslag, rij 1 tot en met 4 de kwartalen.
function slotName(year: number, row: number): string {
  return row === 0 ? `Jaarverslag ${year}` : `Kwartaalbericht ${year}-Q${row}`;
}

function documentName(document: DocumentInfo): string {
  if (document.periods.length === 0) return document.filename;
  return `${SOURCE_LABEL[document.source_type]} ${document.periods.map((period) => period.label).join(", ")}`;
}

// Een opsomming: "a", "a en b", "a, b en c"; labels in mono.
function Labels({ labels }: { labels: string[] }) {
  return <>{labels.map((label, index) => <span key={label}>
    {index === 0 ? "" : index === labels.length - 1 ? " en " : ", "}<span className="mono">{label}</span>
  </span>)}</>;
}

function verb(labels: string[]): string {
  return labels.length === 1 ? "ontbreekt" : "ontbreken";
}

function capitalize(text: string): string {
  return `${text.charAt(0).toUpperCase()}${text.slice(1)}`;
}

// De eerste zin van het antwoordblok: of de documenten actueel genoeg zijn voor een advies.
function ActualiteitLine({ actualiteit }: { actualiteit: DocumentActualiteit }) {
  switch (actualiteit.status) {
    case "actueel":
      return <>Actueel tot <span className="mono">{actualiteit.period?.label}</span>.</>;
    case "verouderd":
      return <><Badge>verouderd</Badge> Niet actueel voor een advies: <Labels labels={actualiteit.missing} />{" "}
        {verb(actualiteit.missing)}.</>;
    case "onbekend":
      return <>{actualiteit.reason === "geen periodedekking"
        ? "Actualiteit onbekend: nog geen periode gedekt."
        : "Actualiteit onbekend: geen periode verwacht in de laatste twaalf maanden."}</>;
  }
}

// Het aantal waarnemingen dat de actieve documenten aan Bevestiging leveren.
function observations(documents: DocumentInfo[]): number {
  return documents.filter(isActive).reduce((sum, document) => sum + (document.figures?.accepted ?? 0), 0);
}

function domain(url: string): string {
  try {
    return new URL(url).hostname || url;
  } catch {
    return url;
  }
}

// Een reden die precies `HTTP <n>` is, in gewone woorden; andere redenen blijven staan.
function reasonText(reason: string, url: string): string {
  const match = /^HTTP (\d+)$/.exec(reason);
  if (!match) return reason;
  const code = Number(match[1]);
  if (code === 401 || code === 403) return `${domain(url)} weigerde de toegang`;
  if (code === 404 || code === 410) return `${domain(url)} heeft het document niet (meer)`;
  return `${domain(url)} gaf foutcode ${code}`;
}

// Waarom een open periode geen document heeft, uit haar laatste kandidaat; ook Bevestiging
// gebruikt deze woorden.
export function openCause(period: Pick<OpenPeriod, "candidate">): string {
  const candidate = period.candidate;
  if (!candidate) return "niet gevonden";
  if (candidate.outcome === "toegevoegd" || candidate.outcome === "al aanwezig") return "document ingetrokken";
  if (candidate.outcome === "wacht") return "wordt nog opgehaald";
  return reasonText(candidate.reason ?? "niet gevonden", candidate.url);
}

// De open perioden per oorzaak, oudste periode eerst.
function openCauses(open: OpenPeriod[]): { cause: string; labels: string[] }[] {
  const grouped = new Map<string, string[]>();
  for (const period of [...open].sort(byEnd)) {
    const cause = openCause(period);
    grouped.set(cause, [...(grouped.get(cause) ?? []), period.label]);
  }
  return [...grouped].map(([cause, labels]) => ({ cause, labels }));
}

// Een uitzondering op een gedekt vakje ("!" of "…"); null als het document gewoon gelezen is.
function exception(document: DocumentInfo): { mark: "error" | "busy"; text: string } | null {
  if (document.figures?.status === "mislukt") return { mark: "error", text: "cijfers lezen mislukt" };
  if (document.extraction?.status === "mislukt") return { mark: "error", text: "uitlezen mislukt" };
  if (document.extraction?.status === "geen_tekst") return { mark: "error", text: "geen tekst" };
  if (document.extraction?.status === "bezig") return { mark: "busy", text: "extractie bezig" };
  if (document.figures?.status === "bezig") return { mark: "busy", text: "wordt gelezen" };
  const none = noneAccepted(document);
  return none ? { mark: "error", text: `geen waarde aangenomen (${none} afgewezen)` } : null;
}

// Het aantal afgewezen waarden als de laatste figure-run van een actief document er geen aannam
// en er wel afwees; anders 0. Alleen bij een gereed uitgelezen tekst: na Opnieuw uitlezen hoort
// de vorige uitkomst niet meer bij de tekst. Opnieuw lezen geeft dezelfde uitkomst, dus niet in Te doen.
function noneAccepted(document: DocumentInfo): number {
  const run = document.figures;
  if (!isActive(document) || document.extraction?.status !== "gereed" || run?.status !== "gereed"
    || (run.accepted ?? 0) !== 0) return 0;
  return run.rejected ?? 0;
}

type Failure = { document: DocumentInfo; kind: "figures" | "extraction"; reason: string };

// Mislukte extracties en figure-runs van elk document, ook een ingetrokken; de opgeslagen reden
// blijft staan. Opnieuw lezen staat er alleen bij een brontype waarvan de API cijfers leest.
function failures(documents: DocumentInfo[]): Failure[] {
  return documents.flatMap((document): Failure[] => [
    ...(document.extraction?.status === "mislukt"
      ? [{ document, kind: "extraction" as const, reason: document.extraction.reason ?? "onbekende reden" }] : []),
    ...(document.figures?.status === "mislukt"
      ? [{ document, kind: "figures" as const, reason: document.figures.reason ?? "onbekende reden" }] : []),
  ]);
}

const FAILURE_TEXT = { figures: "cijfers lezen mislukt", extraction: "uitlezen mislukt" } as const;

// Het raster: de laatste vijf jaren met een gevraagde of gedekte periode, per vakje het nieuwste
// actieve document met die periode en de open perioden. Zonder zoekrun (`searched` onwaar) is er
// geen raster.
function periodGrid(documents: DocumentInfo[], open: OpenPeriod[], searched: boolean) {
  const active = documents.filter(isActive);
  const found = new Set<number>();
  for (const period of [...active.flatMap((document) => document.periods), ...open]) {
    const place = slot(period.label);
    if (place) found.add(place.year);
  }
  const years = searched ? [...found].sort((a, b) => a - b).slice(-5) : [];
  const inGrid = (label: string) => {
    const place = slot(label);
    return place && years.includes(place.year) ? place : null;
  };
  const shown = new Map<string, { document: DocumentInfo; period: Period }>();
  const newestFirst = [...active].sort((a, b) => b.added_at.localeCompare(a.added_at));
  for (const document of newestFirst) {
    for (const period of document.periods) {
      const place = inGrid(period.label);
      if (place && !shown.has(slotKey(place.year, place.row))) shown.set(slotKey(place.year, place.row), { document, period });
    }
  }
  const missing = new Map<string, OpenPeriod>();
  for (const period of open) {
    const place = inGrid(period.label);
    if (place) missing.set(slotKey(place.year, place.row), period);
  }
  return { years, shown, missing };
}

// Alle documenten, nieuwste periode eerst en daarna op naam; zonder periode achteraan, op naam.
function allDocuments(documents: DocumentInfo[]): DocumentInfo[] {
  const last = (document: DocumentInfo) => document.periods.reduce((end, period) => period.end > end ? period.end : end, "");
  return [...documents].sort((a, b) => last(b).localeCompare(last(a)) || a.filename.localeCompare(b.filename));
}

// Wat dit onderdeel aan Te doen doorgeeft: dezelfde oorzaken als onder het raster.
function report(documents: DocumentInfo[], open: OpenPeriod[], search: ReportSearch | null): PartReport {
  return { points: [
    ...openCauses(open).map(({ cause, labels }) => ({
      key: `documenten|open|${cause}`, part: "documenten" as const, what: labels.join(", "), mono: true,
      status: "ontbreekt", reason: `Niet opgehaald: ${cause}`,
    })),
    ...(search?.status === "mislukt" ? [{
      key: "documenten|zoekrun", part: "documenten" as const, what: "Documenten ophalen", mono: false,
      status: "mislukt", reason: `Documenten ophalen mislukt: ${search.reason ?? "onbekende reden"}`,
    }] : []),
    ...failures(documents).map(({ document, kind, reason }) => ({
      key: `documenten|${kind}|${document.id}`, part: "documenten" as const, what: documentName(document),
      mono: document.periods.length === 0, status: "mislukt", reason: `${capitalize(FAILURE_TEXT[kind])}: ${reason}`,
    })),
  ] };
}

// De cijfers van de laatste figure-run in één regel, zonder tijdstip (Alle documenten).
function figuresFound(run: FigureRun): string {
  switch (run.status) {
    case "bezig":
      return "worden gelezen";
    case "mislukt":
      return `lezen mislukt: ${run.reason ?? "onbekende reden"}`;
    case "gereed": {
      const accepted = run.accepted ?? 0;
      const rejected = run.rejected ?? 0;
      return run.model === null ? "niets gevraagd"
        : accepted === 0 && rejected === 0 ? "geen waarden gevonden"
          : `${accepted} waarnemingen · ${rejected} afgewezen`;
    }
  }
}

// De cijfers van de laatste figure-run in één regel, met tijdstip (de lezer).
function figuresText(run: FigureRun): string {
  if (run.status === "bezig") return `${figuresFound(run)} (gestart ${formatDateTime(run.started_at)})`;
  if (run.status === "mislukt") return figuresFound(run);
  return `${figuresFound(run)} (gelezen ${formatDateTime(run.finished_at ?? run.started_at)})`;
}

// --- Documenten ophalen ----------------------------------------------------------------------

// De verstreken tijd sinds `since`, als "<m> min <s> s".
function elapsed(since: string, now: number): string {
  const seconds = Math.max(0, Math.floor((now - Date.parse(since)) / 1000));
  return `${Math.floor(seconds / 60)} min ${seconds % 60} s`;
}

// De voortgang van een lopende zoekrun: zolang een bron nog kandidaten noemt (geen kandidaat
// wacht) een meelopende tijd, daarna het ophalen van de kandidaten met een balk.
function ReportSearchProgress({ search }: { search: ReportSearch }) {
  const [now, setNow] = useState(() => Date.now());
  const searching = search.candidates.every((item) => item.outcome !== "wacht");
  useEffect(() => {
    if (!searching) return;
    const timer = setInterval(() => setNow(Date.now()), 1_000);
    return () => clearInterval(timer);
  }, [searching]);
  if (searching) {
    return (
      <>
        <p role="status" className="status-line">
          Documenten ophalen… {elapsed(search.started_at, now)}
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

// De laatste zoekrun en de knop "Documenten ophalen". Tijdens een zoekrun leest het onderdeel de
// zoekrun en de documentenlijst steeds opnieuw, zodat toegevoegde documenten meteen verschijnen.
// De knop heet dan "Opnieuw ophalen": na bevestiging vervangt een nieuwe zoekrun de lopende. Zolang de laatste
// zoekrun van dit aandeel niet gelezen is (`known`), wacht de knop: een lopende zoekrun mag nooit
// zonder bevestiging worden vervangen. Ook na een mislukte start leest het onderdeel de laatste
// zoekrun eerst opnieuw: de server kan de zoekrun gestart hebben terwijl het antwoord verloren ging.
function useReportSearch(securityId: string, onLocked: () => void, onProgress: () => void, activityRevision: string) {
  const [search, setSearch] = useState<ReportSearch | null>(null);
  // Het aandeel waarvan de laatste zoekrun is gelezen; pas dan is bekend of er een loopt.
  const [readFor, setReadFor] = useState<string | null>(null);
  // Of de zoekrun van dit aandeel ooit is gelezen: de pagina toont dan haar stand, ook terwijl
  // de knop na een mislukte start op een nieuwe lezing wacht.
  const [loadedFor, setLoadedFor] = useState<string | null>(null);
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
        setLoadedFor(securityId);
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
  }, [securityId, tick, activityRevision]);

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
      (started) => { epoch.current += 1; setSearch(started); setStarting(false); progress.current(); },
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
      label: "Opnieuw ophalen",
      text: `Er loopt al een zoekrun (gestart ${formatDateTime(running.started_at)}). ` +
        "Een nieuwe zoekrun vervangt die. Doorgaan?",
      confirm: "Opnieuw ophalen",
      cancel: "Annuleren",
      onConfirm: start,
    });
  }

  return {
    search: loadedFor === securityId ? search : null, loaded: loadedFor === securityId, known, running, starting, error, readError, ask, click,
    closeAsk: () => setAsk(null),
    retry: () => { setReadError(null); setTick((value) => value + 1); },
  };
}

// --- Documenten ------------------------------------------------------------------------------

// Documenten in het dossier, per periode (design.md): de kop met de antwoordzin en Documenten
// ophalen, het periodenraster met de oorzaken van wat ontbreekt, de lezer van één document met
// zijn acties en, ingeklapt, alle documenten met zoeken in de tekst. `open` opent bij het laden
// de lezer van één document op een beginpositie, zoals de vindplaats van een waarneming in de
// bevestiging. Houdt een snapshot of citaat Verwijderen tegen, dan trekt de API het
// document in: het blijft staan en te lezen. Downloaden bewaart het document als bestand.
export function SecurityDocuments({ securityId, open = null, visit = 0, onLocked, onReport, activityRevision = "" }: {
  securityId: string; open?: { documentId: string; position: number; snapshotId?: string } | null; visit?: number;
  onLocked: () => void; onReport?: (report: PartReport) => void; activityRevision?: string;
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
  const target = open ? `${open.documentId}|${open.position}|${open.snapshotId ?? ""}` : null;
  const [previousTarget, setPreviousTarget] = useState(target);
  if (previousTarget !== target) {
    setPreviousTarget(target);
    if (open) {
      setReading(open.documentId);
      setStart(open);
    }
  }
  const [historical, setHistorical] = useState<ListState>({ status: "loading" });
  const [actualiteit, setActualiteit] = useState<ActualiteitState>({ status: "loading" });
  // Opnieuw proberen bij de actualiteit leest alleen die route opnieuw, niet de lijst.
  const [actualiteitRetry, setActualiteitRetry] = useState(0);
  // Telt het openen: elke klik maakt de lezer opnieuw aan op de beginpositie, ook als het
  // hetzelfde document is en de lezer intussen elders staat.
  const [opened, setOpened] = useState(0);
  const [confirming, setConfirming] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const readerCard = useRef<HTMLElement>(null);
  const pending = useRef<AbortController | null>(null);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  useEffect(() => () => pending.current?.abort(), []);
  const reported = useRef(onReport);
  useEffect(() => { reported.current = onReport; }, [onReport]);
  const searchState = useReportSearch(securityId, () => locked.current(), () => setReload((value) => value + 1), activityRevision);
  const { search, loaded: searchKnown, known, starting, error: searchError, readError: searchFailed } = searchState;
  const searchClick = useRef(searchState.click);
  useEffect(() => { searchClick.current = searchState.click; }, [searchState.click]);

  useEffect(() => {
    // Nog niets gelezen (ook na opnieuw monteren) of een herlezing loopt: een eerder
    // doorgegeven stand geldt niet.
    const documents = list.status === "ready" ? list.documents : [];
    const reading = documents.flatMap((item) => !item.withdrawn_at &&
      (item.extraction?.status === "bezig" || item.figures?.status === "bezig") ? item.periods.map((p) => p.label) : []);
    const info = { latest: search, starting, revision: runState(documents), reading, failure: searchError ?? searchFailed,
      start: known && !starting && search?.status !== "bezig" ? () => searchClick.current() : undefined };
    if (list.status === "error") reported.current?.({ points: [], failed: true, search: info });
    else if (list.status === "loading" || list.read !== reload || !(searchKnown || searchFailed)) {
      reported.current?.({ points: [], loading: true, search: info });
    } else reported.current?.({ ...report(list.documents, list.open, search), search: info });
  }, [list, reload, search, searchKnown, searchFailed, known, starting, searchError]);

  // Na een geslaagde eerste lading blijft de lijst staan als een verversing mislukt; de
  // volgende poging volgt na het gewone verversingsinterval.
  const listLoaded = useRef(false);
  useEffect(() => {
    const controller = new AbortController();
    let retry: ReturnType<typeof setTimeout> | undefined;
    Promise.all([listDocuments(securityId, controller.signal), listOpenPeriods(securityId, controller.signal)]).then(
      ([documents, openPeriods]) => {
        if (controller.signal.aborted) return;
        listLoaded.current = true;
        setList({ status: "ready", documents, open: openPeriods, read: reload });
        // Het geopende document blijft open zolang het in de lijst staat.
        setReading((id) => documents.some((item) => item.id === id) ||
          (id === open?.documentId && open.snapshotId) ? id : null);
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else if (listLoaded.current) retry = setTimeout(() => setReload((value) => value + 1), POLL_MS);
        else setList({ status: "error", message: errorMessage(error) });
      },
    );
    return () => { controller.abort(); clearTimeout(retry); };
  }, [securityId, reload, open?.documentId, open?.snapshotId, activityRevision]);

  useEffect(() => {
    const controller = new AbortController();
    getDocumentActualiteit(securityId, controller.signal).then(
      (value) => { if (!controller.signal.aborted) setActualiteit({ status: "ready", value }); },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else setActualiteit({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [securityId, reload, actualiteitRetry]);

  // Alleen de aangeklikte historische bron gebruikt snapshottoegang. Deze lijst is
  // geen dossierlijst: de actuele slotkoersvaluta kan inmiddels zijn veranderd.
  useEffect(() => {
    if (!start?.snapshotId) return;
    const controller = new AbortController();
    listDocuments(securityId, controller.signal, start.snapshotId).then(
      (documents) => {
        if (!controller.signal.aborted) setHistorical({ status: "ready", documents, open: [], read: reload });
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

  // Zonder document `bezig`, zolang het tabblad zichtbaar is: een stille meting van de lijst;
  // alleen als een run of extractie begon of eindigde, volgt de gewone verversing. Zo pikt een
  // open pagina de volgende herlezing na een release op, ook na een meting zonder `bezig`.
  const [idleTick, setIdleTick] = useState(0);
  useEffect(() => {
    if (list.status !== "ready" || list.documents.some((item) =>
      item.extraction?.status === "bezig" || item.figures?.status === "bezig")) return;
    const known = runState(list.documents);
    const controller = new AbortController();
    const again = () => { if (!controller.signal.aborted) setIdleTick((value) => value + 1); };
    const timer = setTimeout(() => {
      if (globalThis.document.visibilityState !== "visible") { again(); return; }
      listDocuments(securityId, controller.signal).then((documents) => {
        if (controller.signal.aborted) return;
        if (runState(documents) !== known) setReload((value) => value + 1);
        else again();
      }, (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else again();
      });
    }, IDLE_POLL_MS);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [list, securityId, idleTick]);

  // Een geopend document komt in beeld; de tekstlezer scrolt zelf bij een vindplaats.
  useEffect(() => {
    if (opened > 0 && !start) readerCard.current?.scrollIntoView({ block: "start", behavior: "instant" });
  }, [opened, start]);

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
        // De nieuwe poging geldt meteen; de lezer houdt de bewaarde tekst tot een nieuwe ronde
        // slaagt en laadt dan de nieuwe tekst (`text_run_id`).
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

  // Een vinkje of overig document: de lezer opent op het begin en leest de lijst opnieuw, zodat
  // hij de actuele extractie toont.
  function openDocument(document: DocumentInfo) {
    setStart(null);
    setEditing(null);
    setConfirming(null);
    setReading(document.id);
    setOpened((value) => value + 1);
    setReload((value) => value + 1);
  }

  function closeReader() {
    setStart(null);
    setReading(null);
    setEditing(null);
    setConfirming(null);
  }

  function closeAdd() {
    setAdding(false);
    setFile(null);
    setSource(EMPTY_SOURCE);
    setUrl("");
    setUrlSource(EMPTY_SOURCE);
  }

  const busy = action.status === "busy";
  const readingFigures = list.status === "ready" && (list.read !== reload ||
    list.documents.some((item) => item.figures?.status === "bezig"));
  const historicalOpen = Boolean(start?.snapshotId);
  const readerList = historicalOpen ? historical : list;
  const reader = readerList.status === "ready"
    ? readerList.documents.find((item) => item.id === reading) : undefined;
  const ready = list.status === "ready" && searchKnown ? list : null;
  const grid = ready ? periodGrid(ready.documents, ready.open, search !== null) : null;
  const current = actualiteit.status === "ready" ? actualiteit.value : null;
  const behind = current?.status === "verouderd" ? current.missing : [];
  const otherOpen = ready ? [...ready.open].sort(byEnd).map((period) => period.label)
    .filter((label) => !behind.includes(label)) : [];
  const causes = ready ? openCauses(ready.open) : [];
  const used = ready ? observations(ready.documents) : 0;
  const retry = Boolean(ready && (ready.open.length > 0 || search?.status === "mislukt"));
  const exceptions = ready ? failures(ready.documents) : [];
  const unaccepted = grid ? [...new Set([...grid.shown.values()].map(({ document }) => document))]
    .filter((item) => noneAccepted(item) > 0) : [];
  const all = list.status === "ready" ? allDocuments(list.documents) : [];

  return (
    <section aria-label="Documenten">
      <section className="card documents-card" aria-labelledby="documents-heading">
        <div className="card-h">
          <h2 id="documents-heading">Documenten</h2>
          {!adding && <button type="button" onClick={() => setAdding(true)}>Document toevoegen</button>}
        </div>
        {searchState.ask && <Question ask={searchState.ask} onClose={searchState.closeAsk} />}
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
        {(list.status === "loading" || (list.status === "ready" && !searchKnown && !searchFailed)) && (
          <div className="card-b"><Loading>Documenten laden…</Loading></div>
        )}
        {list.status === "error" && <div className="card-b"><div role="alert"><p>{list.message}</p>
          <button type="button" onClick={() => { setList({ status: "loading" }); setReload((value) => value + 1); }}>
            Opnieuw proberen</button></div></div>}
        {(ready || searchFailed) && (
          <div className="card-b documents-answer">
            {ready && !search && <p className="documents-lead">Nog geen documenten opgehaald.</p>}
            {ready && search && <>
              {current && <p className="documents-lead"><ActualiteitLine actualiteit={current} /></p>}
              {actualiteit.status === "error" && <div role="alert">
                <p>Actualiteit lezen mislukt: {actualiteit.message}</p>
                <button type="button" onClick={() => { setActualiteit({ status: "loading" }); setActualiteitRetry((value) => value + 1); }}>
                  Opnieuw proberen</button>
              </div>}
              {otherOpen.length > 0 && (
                <p>{behind.length > 0 ? "Ook " : ""}<Labels labels={otherOpen} /> {verb(otherOpen)}.</p>
              )}
              {causes.length === 1 && <p>{capitalize(causes[0]?.cause ?? "")}.</p>}
              {causes.length > 1 && <p>{causes.map(({ cause, labels }, index) => <span key={cause}>
                {index > 0 && " "}{capitalize(cause)} (<Labels labels={labels} />).</span>)}</p>}
              {search.status === "mislukt" && <p>Documenten ophalen mislukt: {search.reason ?? "onbekende reden"}.</p>}
              {search.status === "gereed" && search.reason && search.reason !== "niets te zoeken" && (
                <p>Een bron faalde: {search.reason}.</p>)}
              <p className="documents-use">{used > 0 ? <>Bron voor{" "}
                <a href="#bevestiging">{count(used, "waarneming", "waarnemingen")} in Bevestiging</a> en voor de tekst
                van analyse en advies.</> : "Bron voor de tekst van analyse en advies."}</p>
            </>}
            {(searchState.starting || searchState.error || searchState.readError || searchState.running) && (
              <div className="documents-search-status">
                {searchState.starting && <p role="status">Documenten ophalen starten…</p>}
                {searchState.error && <p role="alert">{searchState.error}</p>}
                {searchState.readError && (
                  <div role="alert">
                    <p>Laatste zoekrun lezen mislukt: {searchState.readError}</p>
                    <button type="button" onClick={searchState.retry}>Opnieuw proberen</button>
                  </div>
                )}
                {searchState.running && <ReportSearchProgress key={searchState.running.id} search={searchState.running} />}
              </div>
            )}
            <div>
              <button type="button" className={retry || !search || searchState.running ? "btn-primary" : undefined}
                disabled={busy || searchState.starting || !searchState.known} onClick={searchState.click}>
                {retry || searchState.running ? "Opnieuw ophalen" : "Documenten ophalen"}
              </button>
            </div>
          </div>
        )}
        {exceptions.length + unaccepted.length > 0 && (
          <ul className="documents-causes" aria-label="Uitzonderingen">
            {exceptions.map(({ document, kind, reason }) => (
              <li key={`${kind}|${document.id}`}>
                <strong>{cellName(document)}: {FAILURE_TEXT[kind]}</strong>: {reason}{" "}
                {(kind === "extraction" || readsFigures(document)) && (
                  <button type="button" className="btn-sm" disabled={busy || (kind === "figures" && readingFigures)}
                    onClick={() => kind === "figures" ? readFigures(document) : extract(document)}>
                    {kind === "figures" ? "Opnieuw lezen" : "Opnieuw uitlezen"}</button>
                )}
              </li>
            ))}
            {unaccepted.map((document) => (
              <li key={`none|${document.id}`}>
                <strong>{cellName(document)}: geen waarde aangenomen</strong>: {noneAccepted(document)} afgewezen.{" "}
                <button type="button" className="btn-sm" onClick={() => openDocument(document)}>Openen</button>
              </li>
            ))}
          </ul>
        )}
        {ready && grid && grid.years.length > 0 && (
          <div className="table-box">
            <table className="table coverage documents-grid" aria-label="Documenten per periode">
              <thead>
                <tr><th scope="col">Periode</th>{grid.years.map((year) => <th key={year} scope="col">{year}</th>)}</tr>
              </thead>
              <tbody>
                {ROWS.map((name, row) => (
                  <tr key={name}>
                    <th scope="row">{name}</th>
                    {grid.years.map((year) => {
                      const key = slotKey(year, row);
                      const cell = grid.shown.get(key);
                      const gap = grid.missing.get(key);
                      const odd = cell && exception(cell.document);
                      const label = cell && (odd ? `${periodName(cell.period)}: ${odd.text}` : `${periodName(cell.period)} openen`);
                      return (
                        <td key={key}>
                          {cell ? (
                            <button type="button" className="mark-cell" title={odd ? label : undefined}
                              aria-current={reading === cell.document.id ? "true" : undefined}
                              onClick={() => openDocument(cell.document)}>
                              <MarkSign mark={odd?.mark ?? "ok"} text={label} />
                            </button>
                          ) : gap ? <MarkSign mark="missing" text={`${periodName(gap)} ontbreekt`} />
                            : <span className="visually-hidden">{slotName(year, row)} niet gevraagd</span>}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      {historicalOpen && historical.status === "error" && (
        <div className="card card-b" role="alert">
          <p>{historical.message}</p>
          <button type="button" onClick={() => setReload((value) => value + 1)}>Opnieuw proberen</button>
        </div>
      )}
      {reader && (
        <section ref={readerCard} className="card documents-reader" aria-label={`Lezer ${documentName(reader)}`}>
          <div className="card-h">
            <h3 className="reader-title">{reader.periods.length > 0 ? documentName(reader) : reader.filename}</h3>
            <button type="button" className="link" onClick={closeReader}>Sluiten</button>
          </div>
          <div className="card-b reader-meta">
            <p className="mono reader-filename">{reader.filename}</p>
            {reader.withdrawn_at && (
              <p><Badge>ingetrokken</Badge> Ingetrokken op {formatDateTime(reader.withdrawn_at)}</p>
            )}
            {reader.origins.length === 0 ? <p>Bron: toegevoegd als bestand</p> : reader.origins.map((origin) => (
              <p key={origin.requested_url}>
                Bron:{" "}
                {isWebUrl(origin.requested_url) ? (
                  <a href={origin.requested_url} target="_blank" rel="noopener noreferrer">{domain(origin.requested_url)}</a>
                ) : domain(origin.requested_url)}
                {" "}· opgehaald {formatDateTime(origin.fetched_at)}
              </p>
            ))}
            <p>
              {[TYPE_LABEL[reader.media_type], formatSize(reader.size_bytes),
                ...(reader.extraction?.status === "gereed" ? [itemCount(reader)] : [])].join(" · ")}
              {showExtractionLabel(reader) && <> · {extractionLabel(reader)}</>}
            </p>
            {reader.figures && <p>Cijfers: {figuresText(reader.figures)}</p>}
            {reader.figures && reader.figures.rejections.length > 0 && (
              <details>
                <summary>Afgewezen waarden</summary>
                <ul>
                  {reader.figures.rejections.map((item, index) => (
                    <li key={index}>
                      {conceptName(item.concept) ?? item.concept} {item.period}
                      {item.position !== null && ` (p. ${item.position})`}: {item.reason}
                    </li>
                  ))}
                </ul>
              </details>
            )}
            {historicalOpen ? (
              <div className="document-actions">
                <button type="button" className="link" disabled={busy} onClick={() => download(reader)}>Downloaden</button>
              </div>
            ) : (
              <div className="document-actions">
                <button type="button" className="link" disabled={busy} onClick={() => extract(reader)}
                  title={`Tekst opnieuw uitlezen: ${reader.filename}`}>
                  {reader.extraction ? "Opnieuw uitlezen" : "Tekst uitlezen"}
                </button>
                {readsFigures(reader) && (
                  <button type="button" className="link"
                    disabled={busy || readingFigures || reader.extraction?.status !== "gereed"}
                    onClick={() => readFigures(reader)} title={`Cijfers opnieuw lezen: ${reader.filename}`}>
                    Cijfers opnieuw lezen
                  </button>
                )}
                <button type="button" className="link" disabled={busy || editing?.id === reader.id}
                  title={`Brontype wijzigen: ${reader.filename}`}
                  onClick={() => setEditing({ id: reader.id, draft: {
                    type: reader.source_type, description: reader.source_description ?? "" } })}>
                  Brontype wijzigen
                </button>
                <button type="button" className="link" disabled={busy} onClick={() => download(reader)}
                  title={`Downloaden: ${reader.filename}`}>
                  Downloaden
                </button>
                <button type="button" className="link link-danger" disabled={busy}
                  aria-expanded={confirming === reader.id}
                  title={`Verwijderen: ${reader.filename}`} onClick={() => setConfirming(reader.id)}>
                  Verwijderen
                </button>
              </div>
            )}
            {editing?.id === reader.id && (
              <form className="form-row box" aria-label={`Brontype van ${reader.filename}`}
                onSubmit={(event) => saveSource(event, reader, editing.draft)}>
                <SourceFields id={`source-${reader.id}`} draft={editing.draft} disabled={busy}
                  onChange={(draft) => setEditing({ id: reader.id, draft })} />
                <button type="submit" disabled={!completeSource(editing.draft) || busy}>Opslaan</button>
                <button type="button" disabled={busy} onClick={() => setEditing(null)}>Annuleren</button>
              </form>
            )}
            {confirming === reader.id && !busy && (
              <DocumentDelete securityId={securityId} document={reader} visit={visit} onLocked={onLocked}
                onDone={(message, deleted) => removed(reader, message, deleted)}
                onCancel={() => setConfirming(null)} />
            )}
          </div>
          {reader.extraction?.has_text && (
            <DocumentReader key={`${reader.id}-${opened}`}
              securityId={securityId} documentId={reader.id}
              snapshotId={start?.documentId === reader.id ? start.snapshotId : undefined}
              filename={reader.filename} pdf={reader.media_type === "application/pdf"}
              total={reader.extraction.item_count ?? 1} revision={reader.extraction.text_run_id}
              start={start?.documentId === reader.id ? start.position : 1}
              reveal={start?.documentId === reader.id} onLocked={onLocked} onClose={closeReader} />
          )}
        </section>
      )}
      <Fold title="Alle documenten" line={count(all.length, "document", "documenten")} reset={visit}>
        <DocumentSearch securityId={securityId} onOpen={openHit} onLocked={() => locked.current()} />
        {all.length > 0 && (
          <div className="table-box">
            <table className="table" aria-label="Alle documenten">
              <thead>
                <tr><th scope="col">Document</th><th scope="col">Soort</th><th scope="col">Perioden</th><th scope="col">Cijfers</th></tr>
              </thead>
              <tbody>
                {all.map((document) => (
                  <tr key={document.id}>
                    <td>
                      <button type="button" className="link" aria-current={reading === document.id ? "true" : undefined}
                        onClick={() => openDocument(document)}>{document.filename}</button>
                      {!isActive(document) && <> <Badge>ingetrokken</Badge></>}
                    </td>
                    <td>{SOURCE_LABEL[document.source_type]}</td>
                    <td className="mono">{document.periods.map((period) => period.label).join(", ")}</td>
                    <td>{document.figures ? figuresFound(document.figures) : ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Fold>
    </section>
  );
}
