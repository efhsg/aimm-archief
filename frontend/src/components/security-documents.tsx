"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { DocumentReader } from "@/components/document-reader";
import type { PartReport } from "@/components/dossier-overview";
import { Badge, Empty, Loading } from "@/components/ui";

import {
  addDocument,
  addDocumentFromUrl,
  deleteDocument,
  downloadDocument,
  errorMessage,
  isUnauthorized,
  listDocuments,
  searchPassages,
  setDocumentSource,
  SOURCE_TYPES,
  startExtraction,
  type DocumentExtraction,
  type DocumentInfo,
  type PassageHit,
  type PassageSearch,
  type DocumentSource,
  type DocumentSourceType,
} from "@/lib/api-client";

type ListState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; documents: DocumentInfo[] };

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

function formatDate(value: string): string {
  return new Date(value).toLocaleString("nl-NL", { dateStyle: "medium", timeStyle: "short" });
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
      return `Tekst uitlezen… (gestart ${formatDate(extraction.started_at)})`;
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

// Badge voor de extractiestatus; de tekst ernaast blijft de uitleg.
const EXTRACTION_BADGE: Record<DocumentExtraction["status"], string> = {
  gereed: "extractie gereed", bezig: "extractie bezig", geen_tekst: "geen tekst", mislukt: "mislukt",
};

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
                {formatDate(hit.added_at)} · <span title={hit.sha256}>{hit.sha256.slice(0, 12)}</span>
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
// verwijderen na bevestiging. Verwijst een waarneming naar het document, dan trekt de API
// het in: het blijft staan en te lezen, met de status ingetrokken en zonder Verwijderen.
// Een document opent nooit in de pagina; de browser bewaart het als bestand.
// `open` opent bij het laden de leesweergave van één document op een beginpositie, zoals
// de vindplaats van een waarneming in de bevestiging.
export function SecurityDocuments({ securityId, open = null, onLocked, onReport }: {
  securityId: string; open?: { documentId: string; position: number } | null; onLocked: () => void;
  onReport?: (report: PartReport) => void;
}) {
  const [list, setList] = useState<ListState>({ status: "loading" });
  const [action, setAction] = useState<Action>({ status: "idle" });
  const [file, setFile] = useState<File | null>(null);
  const [source, setSource] = useState<SourceDraft>(EMPTY_SOURCE);
  const [url, setUrl] = useState("");
  const [urlSource, setUrlSource] = useState<SourceDraft>(EMPTY_SOURCE);
  const [editing, setEditing] = useState<{ id: string; draft: SourceDraft } | null>(null);
  const [reload, setReload] = useState(0);
  const [reading, setReading] = useState<string | null>(open?.documentId ?? null);
  const [start, setStart] = useState(open);
  // Telt de klikken op een treffer: elke klik maakt de lezer opnieuw aan op de beginpositie,
  // ook als het dezelfde treffer is en de lezer intussen elders staat.
  const [opened, setOpened] = useState(0);
  const scrolled = useRef(false);
  const [confirming, setConfirming] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const pending = useRef<AbortController | null>(null);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  useEffect(() => () => pending.current?.abort(), []);
  const reported = useRef(onReport);
  useEffect(() => { reported.current = onReport; }, [onReport]);
  useEffect(() => {
    if (list.status === "error") reported.current?.({ points: [], failed: true });
    if (list.status === "ready") reported.current?.(report(list.documents));
  }, [list]);

  useEffect(() => {
    const controller = new AbortController();
    listDocuments(securityId, controller.signal).then(
      (documents) => {
        if (controller.signal.aborted) return;
        setList({ status: "ready", documents });
        setReading((id) => documents.some((item) => item.id === id && item.extraction?.status === "gereed") ? id : null);
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else setList({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [securityId, reload]);

  // Na het eerste laden: de geopende leesweergave in beeld.
  useEffect(() => {
    if (list.status !== "ready" || !start || scrolled.current) return;
    scrolled.current = true;
    window.document.getElementById(`reader-${start.documentId}`)?.scrollIntoView({ block: "start" });
  }, [list, start]);

  // Elke nieuwe lijst met een document `bezig` plant de volgende verversing.
  useEffect(() => {
    if (list.status !== "ready" || !list.documents.some((item) => item.extraction?.status === "bezig")) return;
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
    run(`${file.name} toevoegen…`, (signal) => addDocument(securityId, file, chosen, signal), (added) => {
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
      (signal) => startExtraction(securityId, document.id, signal), () => {
        setReading((id) => id === document.id ? null : id);
        setReload((value) => value + 1);
        return `Uitlezen van ${document.filename} is gestart.`;
      });
  }

  // Na bevestiging: de leesweergave en het brontypeformulier van dit document sluiten,
  // en de lijst ververst.
  function remove(document: DocumentInfo) {
    setConfirming(null);
    if (action.status === "busy") return;
    run(`${document.filename} verwijderen…`,
      (signal) => deleteDocument(securityId, document.id, signal), (withdrawn) => {
        setReading((id) => id === document.id ? null : id);
        setEditing((current) => current?.id === document.id ? null : current);
        setReload((value) => value + 1);
        return withdrawn
          ? `${document.filename} is ingetrokken: een waarneming verwijst ernaar. ` +
            "Het blijft in het dossier en te lezen."
          : `${document.filename} is verwijderd.`;
      });
  }

  function download(document: DocumentInfo) {
    if (action.status === "busy") return;
    run(`${document.filename} ophalen…`, (signal) => downloadDocument(securityId, document.id, signal), (blob) => {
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
    scrolled.current = false;
    setEditing(null);
    setStart({ documentId, position });
    setOpened((value) => value + 1);
    setReading(documentId);
  }

  const busy = action.status === "busy";
  const reader = list.status === "ready"
    ? list.documents.find((item) => item.id === reading && item.extraction?.status === "gereed") : undefined;
  // Volgorde in de DOM: zoeken, toevoegen, lezer, lijst. Het raster zet de lijst links, de
  // lezer rechts en toevoegen onder; de lijst blijft zo het laatste bedienbare deel.
  return (
    <section aria-label="Documenten" className="card">
      <div className="card-h"><h3>Documenten</h3></div>
      <div className={reader ? "card-b documents-layout has-reader" : "card-b documents-layout"}>
      <DocumentSearch securityId={securityId} onOpen={openHit} onLocked={() => locked.current()} />
      <div className="area-add">
      <form onSubmit={submit} className="form-row" aria-label="Bestand toevoegen">
        <label htmlFor="document-file">PDF, HTML of tekstbestand, tot 50 MB</label>
        <input id="document-file" ref={input} type="file"
          accept="application/pdf,text/html,text/plain,.pdf,.html,.htm,.txt"
          disabled={busy} onChange={(event) => { setFile(event.target.files?.[0] ?? null); setAction({ status: "idle" }); }} />
        <SourceFields id="document-source" draft={source} disabled={busy} onChange={setSource} />
        <button type="submit" disabled={!file || !completeSource(source) || busy}>Toevoegen</button>
      </form>
      <form onSubmit={submitUrl} className="form-row" aria-label="Toevoegen vanaf URL">
        <label htmlFor="document-url">Toevoegen vanaf URL (PDF, HTML of tekst)</label>
        <input id="document-url" type="url" required maxLength={2048} value={url} disabled={busy}
          placeholder="https://…" onChange={(event) => { setUrl(event.target.value); setAction({ status: "idle" }); }} />
        <SourceFields id="document-url-source" draft={urlSource} disabled={busy} onChange={setUrlSource} />
        <button type="submit" disabled={!url.trim() || !completeSource(urlSource) || busy}>Ophalen</button>
      </form>
      {action.status === "busy" && <p role="status">{action.label}</p>}
      {action.status === "done" && <p role="status">{action.message}</p>}
      {action.status === "error" && <p role="alert">{action.message}</p>}
      </div>
      {reader?.extraction && (
        <div className="area-reader">
          <DocumentReader key={`${reader.id}-${opened}`}
            securityId={securityId} documentId={reader.id}
            filename={reader.filename} pdf={reader.media_type === "application/pdf"}
            total={reader.extraction.item_count ?? 1}
            start={start?.documentId === reader.id ? start.position : 1} onLocked={onLocked} />
        </div>
      )}
      <div className="area-list">
      <h4>Alle documenten</h4>
      {list.status === "loading" && <Loading>Documenten laden…</Loading>}
      {list.status === "error" && <div role="alert"><p>{list.message}</p>
        <button type="button" onClick={() => { setList({ status: "loading" }); setReload((value) => value + 1); }}>
          Opnieuw proberen</button></div>}
      {list.status === "ready" && list.documents.length === 0 && (
        <Empty title="Geen documenten">Nog geen documenten.</Empty>
      )}
      {list.status === "ready" && list.documents.length > 0 && (
        <ul className="rows documents" aria-label="Documentenlijst">
          {list.documents.map((document) => (
            <li key={document.id}>
              <button type="button" className="link filename" disabled={busy} onClick={() => download(document)}
                title={`Downloaden: ${document.filename}`}>
                {document.filename}
              </button>
              <span>{sourceLabel(document)}</span>
              <span className="muted">
                {TYPE_LABEL[document.media_type]} · {formatSize(document.size_bytes)} · {formatDate(document.added_at)}
              </span>
              <span>
                {document.extraction && <Badge>{EXTRACTION_BADGE[document.extraction.status]}</Badge>}
                {extractionLabel(document)}
              </span>
              {document.withdrawn_at && (
                <span><Badge>ingetrokken</Badge>Ingetrokken op {formatDate(document.withdrawn_at)}</span>
              )}
              {document.origins.map((origin) => (
                <span key={origin.requested_url} className="muted">
                  Bron:{" "}
                  {isWebUrl(origin.requested_url) ? (
                    <a href={origin.requested_url} target="_blank" rel="noopener noreferrer">
                      {origin.requested_url}
                    </a>
                  ) : origin.requested_url}
                  {" "}· opgehaald {formatDate(origin.fetched_at)}
                </span>
              ))}
              {document.extraction?.status === "gereed" && (
                <button type="button" className="link" aria-expanded={reading === document.id}
                  aria-controls={reading === document.id ? `reader-${document.id}` : undefined}
                  onClick={() => {
                    setStart(null);
                    setReading(reading === document.id ? null : document.id);
                    if (reading !== document.id) setReload((value) => value + 1);
                  }}>
                  {reading === document.id ? "Tekst sluiten" : "Tekst lezen"}
                </button>
              )}
              <button type="button" className="link" disabled={busy} onClick={() => extract(document)}
                title={`Tekst opnieuw uitlezen: ${document.filename}`}>
                {document.extraction ? "Opnieuw uitlezen" : "Tekst uitlezen"}
              </button>
              {!document.withdrawn_at && (
                <button type="button" className="link" disabled={busy}
                  aria-expanded={confirming === document.id}
                  title={`Verwijderen: ${document.filename}`} onClick={() => setConfirming(document.id)}>
                  Verwijderen
                </button>
              )}
              {editing?.id === document.id ? (
                <form className="form-row box" aria-label={`Brontype van ${document.filename}`}
                  onSubmit={(event) => saveSource(event, document, editing.draft)}>
                  <SourceFields id={`source-${document.id}`} draft={editing.draft} disabled={busy}
                    onChange={(draft) => setEditing({ id: document.id, draft })} />
                  <button type="submit" disabled={!completeSource(editing.draft) || busy}>Opslaan</button>
                  <button type="button" disabled={busy} onClick={() => setEditing(null)}>Annuleren</button>
                </form>
              ) : (
                <button type="button" className="link" disabled={busy}
                  title={`Brontype wijzigen: ${document.filename}`}
                  onClick={() => setEditing({ id: document.id, draft: {
                    type: document.source_type, description: document.source_description ?? "" } })}>
                  Brontype wijzigen
                </button>
              )}
              {confirming === document.id && !busy && (
                <div role="dialog" aria-label={`${document.filename} verwijderen`} className="confirm">
                  <p>
                    <strong>{document.filename}</strong> wordt met zijn uitgelezen tekst uit dit dossier
                    verwijderd. Verwijderen kan niet ongedaan worden gemaakt.
                  </p>
                  <p>
                    Verwijst een waarneming naar dit document, dan wordt het in plaats daarvan
                    ingetrokken: het blijft in het dossier en te lezen.
                  </p>
                  <button type="button" onClick={() => remove(document)}>Definitief verwijderen</button>
                  <button type="button" onClick={() => setConfirming(null)}>Annuleren</button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
      </div>
      </div>
    </section>
  );
}
