"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";

import {
  addDocument,
  downloadDocument,
  errorMessage,
  isUnauthorized,
  listDocuments,
  type DocumentInfo,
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
  "text/plain": "Tekst",
};

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  const kb = bytes / 1024;
  if (kb < 1024) return `${kb.toLocaleString("nl-NL", { maximumFractionDigits: 0 })} kB`;
  return `${(kb / 1024).toLocaleString("nl-NL", { maximumFractionDigits: 1 })} MB`;
}

function formatDate(value: string): string {
  return new Date(value).toLocaleString("nl-NL", { dateStyle: "medium", timeStyle: "short" });
}

// Documenten in het dossier: toevoegen, lijst (nieuwste eerst) en ophalen als download.
// Een document opent nooit in de pagina; de browser bewaart het als bestand.
export function SecurityDocuments({ securityId, onLocked }: { securityId: string; onLocked: () => void }) {
  const [list, setList] = useState<ListState>({ status: "loading" });
  const [action, setAction] = useState<Action>({ status: "idle" });
  const [file, setFile] = useState<File | null>(null);
  const [reload, setReload] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  const pending = useRef<AbortController | null>(null);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  useEffect(() => () => pending.current?.abort(), []);

  useEffect(() => {
    const controller = new AbortController();
    listDocuments(securityId, controller.signal).then(
      (documents) => { if (!controller.signal.aborted) setList({ status: "ready", documents }); },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else setList({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [securityId, reload]);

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
    if (!file || action.status === "busy") return;
    if (file.size === 0) { setAction({ status: "error", message: "Het bestand is leeg." }); return; }
    if (file.size > MAX_BYTES) {
      setAction({ status: "error", message: "Het bestand is groter dan 50 MB." });
      return;
    }
    const known = list.status === "ready" ? new Set(list.documents.map((item) => item.id)) : new Set<string>();
    run(`${file.name} toevoegen…`, (signal) => addDocument(securityId, file, signal), (added) => {
      setFile(null);
      if (input.current) input.current.value = "";
      setReload((value) => value + 1);
      return known.has(added.id) ? `${added.filename} stond al in dit dossier.` : `${added.filename} is toegevoegd.`;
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

  const busy = action.status === "busy";
  return (
    <section aria-label="Documenten">
      <h3>Documenten</h3>
      <form onSubmit={submit} className="document-add">
        <label htmlFor="document-file">PDF of tekstbestand, tot 50 MB</label>
        <input id="document-file" ref={input} type="file" accept="application/pdf,text/plain,.pdf,.txt"
          disabled={busy} onChange={(event) => { setFile(event.target.files?.[0] ?? null); setAction({ status: "idle" }); }} />
        <button type="submit" disabled={!file || busy}>Toevoegen</button>
      </form>
      {action.status === "busy" && <p role="status">{action.label}</p>}
      {action.status === "done" && <p role="status">{action.message}</p>}
      {action.status === "error" && <p role="alert">{action.message}</p>}
      {list.status === "loading" && <p role="status">Documenten laden…</p>}
      {list.status === "error" && <p role="alert">{list.message}</p>}
      {list.status === "ready" && list.documents.length === 0 && <p className="muted">Nog geen documenten.</p>}
      {list.status === "ready" && list.documents.length > 0 && (
        <ul className="documents" aria-label="Documentenlijst">
          {list.documents.map((document) => (
            <li key={document.id}>
              <button type="button" className="link" disabled={busy} onClick={() => download(document)}
                title={`Downloaden: ${document.filename}`}>
                {document.filename}
              </button>
              <span className="muted">
                {TYPE_LABEL[document.media_type]} · {formatSize(document.size_bytes)} · {formatDate(document.added_at)}
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
