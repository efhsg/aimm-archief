"use client";

import type { JSONContent } from "@tiptap/react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import {
  NEW_NOTE, NoteEditor, sourceKey, type SourceDocument, type SourceLabels,
} from "@/components/note-editor";
import type { PartReport } from "@/components/dossier-overview";
import { Empty, Loading, formatDateTime } from "@/components/ui";
import {
  ApiError, createNote, deleteNote, errorMessage, getNote, isUnauthorized, listDocuments, listNotes,
  searchNotes, updateNote, type NoteSearch as NoteSearchResult, type NoteSummary,
} from "@/lib/api-client";

// `read`: de lezing waaruit de lijst komt; wijkt die af van de lopende, dan leest het
// onderdeel opnieuw en geldt de lijst voor het overzicht niet.
type ListState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; notes: NoteSummary[]; read: string };

// De laatst gewijzigde notitie uit de lijst, voor Laatste notitie in het overzicht.
function newest(notes: NoteSummary[]): NoteSummary | null {
  return notes.reduce<NoteSummary | null>((found, note) =>
    found === null || Date.parse(note.updated_at) > Date.parse(found.updated_at) ? note : found, null);
}

// De geopende notitie. `id` is null zolang een nieuwe notitie niet is opgeslagen; `key` wisselt
// bij elke (her)geladen inhoud, zodat de editor opnieuw begint.
type Opened = {
  key: number; id: string | null; revision: number; savedTitle: string;
  content: JSONContent; labels: SourceLabels;
};

type SaveState =
  | { status: "idle" } | { status: "saving" } | { status: "saved" }
  | { status: "error"; message: string } | { status: "conflict" } | { status: "deleted" };

// `danger`: de bevestiging is onomkeerbaar en krijgt een rode knop.
type Ask = {
  label: string; text: ReactNode; confirm: string; cancel: string; onConfirm: () => void; danger?: boolean;
};

// Een modale vraag; Escape of de tweede knop annuleert.
function Question({ ask, onClose }: { ask: Ask; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const element = dialog.current;
    if (element && !element.open) element.showModal();
    return () => element?.close();
  }, []);
  return (
    <dialog ref={dialog} aria-label={ask.label} className="confirm note-question"
      onCancel={(event) => { event.preventDefault(); onClose(); }}>
      <p>{ask.text}</p>
      <button type="button" className={ask.danger ? "btn-danger" : undefined}
        onClick={() => { onClose(); ask.onConfirm(); }}>{ask.confirm}</button>
      <button type="button" autoFocus onClick={onClose}>{ask.cancel}</button>
    </dialog>
  );
}

type SearchState = { status: "idle" } | { status: "busy" } | { status: "error"; message: string } |
  { status: "ready"; result: NoteSearchResult };

// Zoeken in titel en tekst van de notities (F2.3). De API valideert de zoekterm; een weigering
// staat bij het veld. Het fragment is platte tekst; treffers krijgen <mark>.
function NoteSearch({ securityId, onOpen, onLocked }: {
  securityId: string; onOpen: (noteId: string) => void; onLocked: () => void;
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
    searchNotes(securityId, term, controller.signal).then(
      (result) => { if (!controller.signal.aborted) setState({ status: "ready", result }); },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) { setState({ status: "idle" }); onLocked(); }
        else setState({ status: "error", message: errorMessage(error) });
      },
    );
  }

  return (
    <div className="note-search">
      <form onSubmit={submit} className="form-row" role="search" aria-label="Zoeken in notities">
        <label htmlFor="note-search">Zoeken in notities</label>
        <input id="note-search" type="search" className="input" value={term}
          aria-invalid={state.status === "error"}
          aria-describedby={state.status === "error" ? "note-search-error" : undefined}
          onChange={(event) => setTerm(event.target.value)} />
        <button type="submit" disabled={state.status === "busy"}>Zoeken</button>
      </form>
      {state.status === "busy" && <p role="status">Zoeken…</p>}
      {state.status === "error" && <p id="note-search-error" role="alert">{state.message}</p>}
      {state.status === "ready" && state.result.hits.length === 0 && (
        <p role="status">Geen treffers in notities</p>
      )}
      {state.status === "ready" && state.result.hits.length > 0 && (
        <ul className="search-hits" aria-label="Zoekresultaten in notities">
          {state.result.hits.map((hit) => (
            <li key={hit.id}>
              <button type="button" className="link" onClick={() => onOpen(hit.id)}>{hit.title}</button>
              <span className="muted">Laatst gewijzigd {formatDateTime(hit.updated_at)}</span>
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
    </div>
  );
}

// Een link binnen de app die naar een andere pagina gaat (niet een nieuw tabblad of een anker
// op deze pagina): die navigatie wacht op Blijven of Verwerpen.
function leavingLink(event: MouseEvent): URL | null {
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return null;
  const link = event.target instanceof Element ? event.target.closest("a[href]") : null;
  if (!(link instanceof HTMLAnchorElement) || link.target === "_blank" || link.hasAttribute("download")) {
    return null;
  }
  const url = new URL(link.href);
  if (url.origin !== window.location.origin) return null;
  if (url.pathname === window.location.pathname && url.search === window.location.search) return null;
  return url;
}

// `locked`: het dossier is vergrendeld. Deze component blijft dan gekoppeld, zodat onopgeslagen
// tekst blijft staan; lijst en documenten laden opnieuw na ontgrendelen. `open`: een verzoek
// uit het overzicht om een notitie te openen, zoals een klik in de lijst; `seq` maakt een
// herhaald verzoek nieuw. `onReport` geeft de laatst gewijzigde notitie door.
export function SecurityNotes({ securityId, locked, onLocked, open = null, onReport }: {
  securityId: string; locked: boolean; onLocked: () => void; open?: { id: string; seq: number } | null;
  onReport?: (report: PartReport) => void;
}) {
  const router = useRouter();
  const [list, setList] = useState<ListState>({ status: "loading" });
  const [reload, setReload] = useState(0);
  const [opened, setOpened] = useState<Opened | null>(null);
  const [loading, setLoading] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [documents, setDocuments] = useState<SourceDocument[]>([]);
  // Wijzigingen tellen: wat na het begin van een opslag verandert, blijft niet opgeslagen. De
  // teller is een ref: een render per toetsaanslag laat bij snel typen aanslagen verloren gaan.
  const edits = useRef(0);
  const [dirty, setDirty] = useState(false);
  const [save, setSave] = useState<SaveState>({ status: "idle" });
  const [ask, setAsk] = useState<Ask | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const content = useRef<JSONContent>(NEW_NOTE);
  // De key van de editor die nu open is. Een antwoord op een request voor een eerdere editor
  // (laden, opslaan, verwijderen) mag die editor niet meer wijzigen.
  const keys = useRef(0);
  const loader = useRef<AbortController | null>(null);
  const lock = useRef(onLocked);
  useEffect(() => { lock.current = onLocked; }, [onLocked]);
  const reported = useRef(onReport);
  useEffect(() => { reported.current = onReport; }, [onReport]);
  // Vergrendelen maakt de lijst oud: na ontgrendelen geldt alleen een nieuwe lezing.
  const [wasLocked, setWasLocked] = useState(locked);
  if (wasLocked !== locked) {
    setWasLocked(locked);
    if (locked) setReload((value) => value + 1);
  }
  const read = `${securityId}|${reload}`;
  useEffect(() => {
    if (list.status === "error") reported.current?.({ points: [], failed: true });
    else if (list.status === "loading" || list.read !== read) reported.current?.({ points: [], loading: true });
    else reported.current?.({ points: [], latest: newest(list.notes) });
  }, [list, read]);

  useEffect(() => {
    if (locked) return;
    const controller = new AbortController();
    listNotes(securityId, controller.signal).then(
      (notes) => { if (!controller.signal.aborted) setList({ status: "ready", notes, read: `${securityId}|${reload}` }); },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) lock.current();
        else setList({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [securityId, reload, locked]);

  // Documenten met uitgelezen tekst voor Bron invoegen; opnieuw bij elke geopende notitie.
  const openedKey = opened?.key;
  useEffect(() => {
    if (openedKey === undefined || locked) return;
    const controller = new AbortController();
    listDocuments(securityId, controller.signal).then((found) => {
      if (controller.signal.aborted) return;
      setDocuments(found.flatMap((item) => item.extraction?.status === "gereed" ? [{
        id: item.id, filename: item.filename, pdf: item.media_type === "application/pdf",
        count: item.extraction.item_count ?? 1,
      }] : []));
    }, (error: unknown) => {
      if (!controller.signal.aborted && isUnauthorized(error)) lock.current();
    });
    return () => controller.abort();
  }, [securityId, openedKey, locked]);

  // Sluiten of herladen van het tabblad: de waarschuwing van de browser.
  useEffect(() => () => loader.current?.abort(), []);

  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = ""; };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  const discard = useCallback((action: () => void) => {
    setAsk({
      label: "Niet opgeslagen wijzigingen",
      text: "Deze notitie heeft wijzigingen die niet zijn opgeslagen. Blijven behoudt de tekst; " +
        "verwerpen gooit de wijzigingen weg.",
      confirm: "Verwerpen", cancel: "Blijven", onConfirm: action,
    });
  }, []);
  const leave = useCallback((action: () => void) => {
    if (dirty) discard(action);
    else action();
  }, [dirty, discard]);

  // Naar een ander dossier of een andere pagina binnen de app.
  useEffect(() => {
    if (!dirty) return;
    const intercept = (event: MouseEvent) => {
      const url = leavingLink(event);
      if (!url) return;
      event.preventDefault();
      event.stopPropagation();
      leave(() => { setDirty(false); router.push(`${url.pathname}${url.search}${url.hash}`); });
    };
    document.addEventListener("click", intercept, true);
    return () => document.removeEventListener("click", intercept, true);
  }, [dirty, leave, router]);

  // Terug of Vooruit in de browser. De URL is dan al gewisseld; deze listener gaat in de
  // capture-fase vóór die van Next.js, zodat de pagina blijft. AIMM zet de URL van het dossier
  // terug en vraagt Blijven of Verwerpen; Verwerpen navigeert naar het gekozen adres. Een anker
  // op deze pagina (een sectielink, of Terug daarnaartoe) verlaat de editor niet en gaat door.
  useEffect(() => {
    if (!dirty) return;
    const here = window.location.href;
    const state: unknown = window.history.state;
    const intercept = (event: PopStateEvent) => {
      const target = new URL(window.location.href);
      const page = new URL(here);
      if (target.pathname === page.pathname && target.search === page.search) return;
      event.stopImmediatePropagation();
      window.history.pushState(state, "", here);
      leave(() => { setDirty(false); router.push(`${target.pathname}${target.search}${target.hash}`); });
    };
    window.addEventListener("popstate", intercept, true);
    return () => window.removeEventListener("popstate", intercept, true);
  }, [dirty, leave, router]);

  // Openen vanuit het overzicht: dezelfde route als een klik in de lijst, met de vraag bij
  // onopgeslagen tekst. De ref houdt de actuele `leave` en `openNote` vast.
  const opener = useRef<(noteId: string) => void>(() => undefined);
  useEffect(() => { opener.current = (noteId) => leave(() => openNote(noteId)); });
  useEffect(() => { if (open) opener.current(open.id); }, [open]);

  function cancelLoad() {
    loader.current?.abort();
    loader.current = null;
    setLoading(null);
  }

  function start(next: Omit<Opened, "key">, nextTitle: string) {
    cancelLoad();
    keys.current += 1;
    content.current = next.content;
    setOpened({ ...next, key: keys.current });
    setTitle(nextTitle);
    edits.current = 0;
    setDirty(false);
    setSave({ status: "idle" });
    setMessage(null);
  }

  function openNew() {
    start({ id: null, revision: 0, savedTitle: "", content: NEW_NOTE, labels: new Map() }, "");
  }

  function openNote(noteId: string) {
    cancelLoad();
    const controller = new AbortController();
    loader.current = controller;
    const at = edits.current;
    setLoading(noteId);
    setMessage(null);
    getNote(securityId, noteId, controller.signal).then((note) => {
      if (controller.signal.aborted) return;
      const labels: SourceLabels = new Map(note.sources.map((source) => [
        sourceKey(source.document_id, source.position),
        { filename: source.filename, pdf: source.media_type === "application/pdf", available: source.available },
      ]));
      const show = () => start(
        { id: note.id, revision: note.revision, savedTitle: note.title, content: note.content, labels }, note.title);
      // Is er tijdens het laden in de open editor getypt, dan vervangt de notitie die tekst
      // pas na Verwerpen.
      if (edits.current === at) show();
      else { cancelLoad(); discard(show); }
    }, (error: unknown) => {
      if (controller.signal.aborted) return;
      loader.current = null;
      setLoading(null);
      if (isUnauthorized(error)) lock.current();
      else setMessage(error instanceof ApiError && error.status === 404
        ? "Deze notitie is verwijderd." : errorMessage(error));
      setReload((value) => value + 1);
    });
  }

  async function store() {
    if (!opened || save.status === "saving") return;
    const at = edits.current;
    const key = opened.key;
    const body = { title, content: content.current };
    setSave({ status: "saving" });
    try {
      const signal = new AbortController().signal;
      const saved = opened.id === null
        ? await createNote(securityId, body, signal)
        : await updateNote(securityId, opened.id, { ...body, revision: opened.revision }, signal);
      setReload((value) => value + 1);
      if (keys.current !== key) return;
      setOpened((current) => current && { ...current, id: saved.id, revision: saved.revision, savedTitle: saved.title });
      setDirty(edits.current !== at);
      setSave({ status: "saved" });
    } catch (error) {
      if (isUnauthorized(error)) { setSave({ status: "idle" }); lock.current(); return; }
      if (keys.current !== key) return;
      const status = error instanceof ApiError ? error.status : undefined;
      if (status === 409) setSave({ status: "conflict" });
      else if (status === 404 && opened.id !== null) {
        setSave({ status: "deleted" });
        setReload((value) => value + 1);
      }
      else setSave({ status: "error", message: errorMessage(error) });
    }
  }

  function loadLatest() {
    if (!opened?.id) return;
    const noteId = opened.id;
    setAsk({
      label: "Nieuwe versie laden",
      text: "De opgeslagen versie vervangt de tekst in de editor; niet opgeslagen tekst verdwijnt.",
      confirm: "Laden", cancel: "Annuleren", onConfirm: () => openNote(noteId),
    });
  }

  function remove() {
    if (!opened?.id) return;
    const { id: noteId, revision, savedTitle, key } = opened;
    setAsk({
      label: "Notitie verwijderen",
      text: <><strong>{savedTitle}</strong> wordt definitief verwijderd; dit kan niet ongedaan worden gemaakt.</>,
      confirm: "Definitief verwijderen", cancel: "Annuleren", danger: true,
      onConfirm: () => {
        // Is intussen een andere notitie geopend, dan blijft die editor staan.
        const close = (text: string) => {
          setMessage(text);
          setReload((value) => value + 1);
          if (keys.current !== key) return;
          setOpened(null);
          setDirty(false);
        };
        deleteNote(securityId, noteId, revision, new AbortController().signal).then(() => {
          close(`${savedTitle} is verwijderd.`);
        }, (error: unknown) => {
          if (isUnauthorized(error)) lock.current();
          else if (error instanceof ApiError && error.status === 404) close(`${savedTitle} was al verwijderd.`);
          else if (keys.current !== key) return;
          else if (error instanceof ApiError && error.status === 409) setSave({ status: "conflict" });
          else setSave({ status: "error", message: errorMessage(error) });
        });
      },
    });
  }

  const edited = useCallback(() => {
    edits.current += 1;
    setDirty(true);
  }, []);
  const onChange = useCallback((value: JSONContent) => {
    content.current = value;
    edited();
  }, [edited]);

  return (
    <section aria-label="Notities" className="notes-layout">
      <div className="card notes-list">
        <div className="card-h"><h3>Notities</h3>
          <button type="button" onClick={() => leave(openNew)}>Nieuwe notitie</button></div>
        <div className="card-b">
          <NoteSearch securityId={securityId} onOpen={(noteId) => leave(() => openNote(noteId))}
            onLocked={() => lock.current()} />
          {list.status === "loading" && <Loading>Notities laden…</Loading>}
          {list.status === "error" && <div role="alert"><p>{list.message}</p>
            <button type="button" onClick={() => { setList({ status: "loading" }); setReload((value) => value + 1); }}>
              Opnieuw proberen</button></div>}
          {list.status === "ready" && list.notes.length === 0 && (
            <Empty title="Geen notities">Nog geen notities bij dit aandeel.</Empty>
          )}
          {list.status === "ready" && list.notes.length > 0 && (
            <ul className="rows note-rows" aria-label="Notitielijst">
              {list.notes.map((note) => (
                <li key={note.id}>
                  <button type="button" className="link" aria-current={opened?.id === note.id ? "true" : undefined}
                    onClick={() => leave(() => openNote(note.id))}>{note.title}</button>
                  <span className="muted">Gewijzigd {formatDateTime(note.updated_at)}</span>
                </li>
              ))}
            </ul>
          )}
          {message && <p role="status">{message}</p>}
          {loading && <p role="status">Notitie laden…</p>}
        </div>
      </div>
      {opened && (
        <div className="card notes-editor">
          <div className="card-b">
            {save.status === "error" && <p role="alert">{save.message}</p>}
            {locked && dirty && (
              <p role="alert">De sessie is verlopen of vergrendeld. Je tekst staat nog in de editor; ontgrendel en sla opnieuw op.</p>
            )}
            {save.status === "deleted" && (
              <p role="alert">Deze notitie is verwijderd. Je tekst staat nog in de editor om te kopiëren.</p>
            )}
            {save.status === "conflict" && (
              <div role="alert" className="box">
                <p>Deze notitie is intussen gewijzigd. Je tekst staat nog in de editor om te kopiëren.</p>
                <button type="button" onClick={loadLatest}>Nieuwe versie laden</button>
              </div>
            )}
            <label htmlFor="note-title">Titel</label>
            <input id="note-title" maxLength={200} value={title}
              onChange={(event) => { setTitle(event.target.value); edited(); }} />
            <NoteEditor key={opened.key} securityId={securityId} content={opened.content}
              labels={opened.labels} documents={documents} onChange={onChange} />
          </div>
          {/* Voetregel: opslaan en de stand links, verwijderen apart rechts en nooit gevuld. */}
          <div className="card-note note-foot">
            <button type="button" className="btn-primary" disabled={locked || save.status === "saving"}
              onClick={() => void store()}>Opslaan</button>
            {dirty && <span className="unsaved">Niet opgeslagen</span>}
            {!dirty && save.status === "saved" && <span role="status">Opgeslagen</span>}
            {save.status === "saving" && <span role="status">Opslaan…</span>}
            {opened.id !== null && <button type="button" className="note-delete" onClick={remove}>Verwijderen</button>}
          </div>
        </div>
      )}
      {ask && <Question ask={ask} onClose={() => setAsk(null)} />}
    </section>
  );
}
