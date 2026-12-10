"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";

import { ApiError, errorMessage, getDocumentPassage, isUnauthorized } from "@/lib/api-client";

type State = { status: "loading" } | { status: "ready"; text: string } |
  { status: "error"; message: string };

// Een eigen request per selectie: bladeren annuleert uitsluitend de vorige passage.
// De ouder houdt deze component met dezelfde key in leven bij lijstverversingen.
// `start` is de beginpositie, bijvoorbeeld de vindplaats van een waarneming. Met `reveal`
// komt de lezer in beeld zodra de eerste passage geladen of mislukt is: pas dan ligt de
// indeling vast. De tekst scrolt in een eigen vlak, zodat de balk met Vorige en Volgende
// in beeld blijft; een te lange regel breekt af. `revision` is de geslaagde uitleesronde van de
// tekst: na een nieuwe ronde laadt de lezer de tekst op dezelfde positie opnieuw.
export function DocumentReader({ securityId, documentId, filename, pdf, total, revision, snapshotId, start = 1, reveal = false, onLocked, onClose }: {
  securityId: string; documentId: string; filename: string; pdf: boolean; total: number; revision?: string | null;
  snapshotId?: string; start?: number; reveal?: boolean; onLocked: () => void; onClose: () => void;
}) {
  const [position, setPosition] = useState(() => Math.max(1, Math.min(total, start)));
  const [draft, setDraft] = useState(() => String(Math.max(1, Math.min(total, start))));
  const [retry, setRetry] = useState(0);
  const [state, setState] = useState<State>({ status: "loading" });
  const input = useRef<HTMLInputElement>(null);
  const section = useRef<HTMLElement>(null);
  const revealed = useRef(!reveal);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  useEffect(() => {
    const controller = new AbortController();
    getDocumentPassage(securityId, documentId, position, controller.signal, snapshotId).then(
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
  }, [securityId, documentId, position, retry, snapshotId, revision]);

  // Eenmalig, direct (niet vloeiend): een latere verschuiving van de pagina breekt het niet af.
  useEffect(() => {
    if (state.status === "loading" || revealed.current) return;
    revealed.current = true;
    section.current?.scrollIntoView({ block: "start", behavior: "instant" });
  }, [state.status]);

  function go(value: number, button?: HTMLButtonElement, allowRetry = false) {
    const next = Math.max(1, Math.min(total, Math.trunc(value)));
    setDraft(String(next));
    if (next === position && (!allowRetry || state.status !== "error")) return;
    // Verplaats focus voordat de gebruikte grensknop uitgeschakeld wordt.
    if ((next === 1 || next === total) && button === window.document.activeElement) input.current?.focus();
    setState({ status: "loading" });
    if (next === position) setRetry((value) => value + 1);
    else setPosition(next);
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    commitDraft(true);
  }

  function commitDraft(allowRetry = false) {
    const value = Number(draft);
    go(draft.trim() && Number.isFinite(value) ? value : position, undefined, allowRetry);
  }

  const label = pdf ? "Pagina" : "Passage";
  const fieldId = `reader-position-${documentId}`;
  return (
    <section ref={section} id={`reader-${documentId}`} className="document-reader" aria-label={`Tekst van ${filename}`}>
      <div className="reader-head">
        <h4>{filename}</h4>
        <button type="button" className="link" aria-label="Tekst sluiten" onClick={onClose}>Sluiten</button>
      </div>
      <form className="reader-controls" onSubmit={submit} noValidate>
        <button type="button" className="btn-sm" disabled={position === 1}
          onClick={(event) => go(position - 1, event.currentTarget)}>Vorige</button>
        <label htmlFor={fieldId}>{label}</label>
        <input id={fieldId} ref={input} type="number" min={1} max={total} step={1} value={draft}
          aria-describedby={`${fieldId}-total`}
          onChange={(event) => setDraft(event.target.value)} onBlur={() => commitDraft()} />
        <span id={`${fieldId}-total`}>van {total}</span>
        <button type="button" className="btn-sm" disabled={position === total}
          onClick={(event) => go(position + 1, event.currentTarget)}>Volgende</button>
        {pdf && <span className="muted reader-hint">Fysieke pagina in de PDF</span>}
      </form>
      <div className="reader-body">
      {state.status === "loading" && <p role="status">{label} laden…</p>}
      {state.status === "error" && <div role="alert"><p>{state.message}</p>
        <button type="button" onClick={() => go(position, undefined, true)}>Opnieuw proberen</button></div>}
      {state.status === "ready" && (state.text.trim() ? <>
        <p role="status" className="visually-hidden">{label} {position} geladen.</p>
        <pre tabIndex={0} role="region"
          aria-label={`${label} ${position}`}>{state.text}</pre>
      </> : <p role="status">Op deze pagina is geen tekst gevonden. Controleer de PDF: het kan een afbeelding of een lege pagina zijn.</p>)}
      </div>
    </section>
  );
}
