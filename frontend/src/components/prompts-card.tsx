"use client";

import { Fragment, useEffect, useRef, useState } from "react";
import { useLock } from "@/components/lock-state";
import { LoadError, Loading, formatAmount } from "@/components/ui";
import { errorMessage, isUnauthorized, listPrompts, type Prompt } from "@/lib/api-client";

// De modeltekst staat onder vijf koppen (`## Rol` … `## Grenzen`); die worden h4.
function PromptText({ tekst }: { tekst: string }) {
  return <div className="narrow prompt-text">{tekst.split(/^## (.+)$/m).map((deel, index) => index % 2 === 1
    ? <h4 key={index}>{deel}</h4>
    : <Fragment key={index}>{deel.trim().split(/\n{2,}/).filter(Boolean).map((alinea, nr) =>
      <p key={nr}>{alinea}</p>)}</Fragment>)}</div>;
}

export function PromptsCard() {
  const { locked, lockOut } = useLock();
  const [prompts, setPrompts] = useState<Prompt[] | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const card = useRef<HTMLElement>(null);
  useEffect(() => {
    if (locked) return;
    const controller = new AbortController();
    listPrompts(controller.signal).then(setPrompts, (error: unknown) => {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) lockOut();
      else setFailure(errorMessage(error));
    });
    return () => controller.abort();
  }, [locked, attempt, lockOut]);
  useEffect(() => {
    if (prompts !== null && window.location.hash === "#prompts") card.current?.scrollIntoView({ block: "start" });
  }, [prompts]);
  if (locked) return null;
  return <section className="card" id="prompts" ref={card}>
    <div className="card-h"><h2>Prompts</h2><span className="muted">alleen lezen · wijzigen via een opdracht</span></div>
    <div className="card-b">
      {failure ? <LoadError onRetry={() => { setFailure(null); setAttempt((value) => value + 1); }}>{failure}</LoadError>
        : prompts === null ? <Loading>Prompts laden</Loading>
        : prompts.map((prompt) => <details key={prompt.naam} className="analysis-sub prompt">
          <summary><h3>{prompt.titel}</h3>
            <span className="muted">versie {prompt.versie} · {formatAmount(String(prompt.tekst.length), 0)} tekens</span></summary>
          <PromptText tekst={prompt.tekst} />
        </details>)}
    </div>
  </section>;
}
