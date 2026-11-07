"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";

import { ApiError, errorMessage, getDocumentPassage, isUnauthorized } from "@/lib/api-client";

type State = { status: "loading" } | { status: "ready"; text: string } |
  { status: "error"; message: string };

// Een eigen request per selectie: bladeren annuleert uitsluitend de vorige passage.
// De ouder houdt deze component met dezelfde key in leven bij lijstverversingen.
export function DocumentReader({ securityId, documentId, filename, pdf, total, onLocked }: {
  securityId: string; documentId: string; filename: string; pdf: boolean; total: number;
  onLocked: () => void;
}) {
  const [position, setPosition] = useState(1);
  const [draft, setDraft] = useState("1");
  const [state, setState] = useState<State>({ status: "loading" });
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  useEffect(() => {
    const controller = new AbortController();
    getDocumentPassage(securityId, documentId, position, controller.signal).then(
      (passage) => {
        if (!controller.signal.aborted) setState({ status: "ready", text: passage.text });
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else setState({ status: "error", message: error instanceof ApiError && error.status === 404
          ? "Deze tekst is niet meer beschikbaar. Sluit de tekst en open opnieuw om de documentenlijst te verversen."
          : errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [securityId, documentId, position]);

  function go(value: number) {
    const next = Math.max(1, Math.min(total, Math.trunc(value)));
    setDraft(String(next));
    if (next === position) return;
    setState({ status: "loading" });
    setPosition(next);
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    commitDraft();
  }

  function commitDraft() {
    const value = Number(draft);
    go(draft.trim() && Number.isFinite(value) ? value : position);
  }

  const label = pdf ? "Pagina" : "Passage";
  const fieldId = `reader-position-${documentId}`;
  return (
    <section id={`reader-${documentId}`} className="document-reader" aria-label={`Tekst van ${filename}`}>
      <form className="reader-controls" onSubmit={submit} noValidate>
        <button type="button" disabled={position === 1} onClick={() => go(position - 1)}>Vorige</button>
        <label htmlFor={fieldId}>{label}</label>
        <input id={fieldId} type="number" min={1} max={total} step={1} value={draft}
          aria-describedby={`${fieldId}-total`}
          onChange={(event) => setDraft(event.target.value)} onBlur={commitDraft} />
        <span id={`${fieldId}-total`}>van {total}</span>
        <button type="button" disabled={position === total} onClick={() => go(position + 1)}>Volgende</button>
        {pdf && <span>Fysieke pagina in de PDF</span>}
      </form>
      {state.status === "loading" && <p role="status">{label} laden…</p>}
      {state.status === "error" && <p role="alert">{state.message}</p>}
      {state.status === "ready" && (state.text.trim() ? <>
        <p role="status" className="visually-hidden">{label} {position} geladen.</p>
        <pre className={pdf ? "reader-pdf" : "reader-text"} tabIndex={0}
          aria-label={`${label} ${position}`}>{state.text}</pre>
      </> : <p role="status">Op deze pagina is geen tekst gevonden. Controleer de PDF: het kan een afbeelding of een lege pagina zijn.</p>)}
    </section>
  );
}
