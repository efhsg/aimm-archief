"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { errorMessage, getSecurity, listSecurities, type Security } from "@/lib/api-client";

type ListState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; securities: Security[] };

type DetailState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; security: Security };

function FictitiousLabel() {
  return <span className="label">Fictief</span>;
}

export function SecuritiesView() {
  const [list, setList] = useState<ListState>({ status: "loading" });
  const [listAttempt, setListAttempt] = useState(0);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<DetailState>({ status: "idle" });
  const detailRequest = useRef<AbortController | null>(null);

  // Een nieuwe selectie annuleert het vorige verzoek, zodat een ouder antwoord
  // nooit een nieuwere selectie overschrijft.
  const openSecurity = useCallback((id: string) => {
    detailRequest.current?.abort();
    const controller = new AbortController();
    detailRequest.current = controller;
    setSelectedId(id);
    setDetail({ status: "loading" });
    getSecurity(id, controller.signal).then(
      (security) => {
        if (!controller.signal.aborted) setDetail({ status: "ready", security });
      },
      (error: unknown) => {
        if (!controller.signal.aborted) setDetail({ status: "error", message: errorMessage(error) });
      },
    );
  }, []);

  useEffect(() => () => detailRequest.current?.abort(), []);

  useEffect(() => {
    const controller = new AbortController();
    listSecurities(controller.signal).then(
      (securities) => {
        if (controller.signal.aborted) return;
        setList({ status: "ready", securities });
        const first = securities[0];
        if (first) openSecurity(first.id);
      },
      (error: unknown) => {
        if (!controller.signal.aborted) setList({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [listAttempt, openSecurity]);

  function retryList() {
    setList({ status: "loading" });
    setListAttempt((attempt) => attempt + 1);
  }

  return (
    <div className="columns">
      <section aria-labelledby="securities-heading">
        <h2 id="securities-heading">Aandelen</h2>
        {list.status === "loading" && <p role="status">Aandelen laden…</p>}
        {list.status === "error" && (
          <div role="alert">
            <p>Aandelen laden mislukt: {list.message}</p>
            <button type="button" onClick={retryList}>
              Opnieuw proberen
            </button>
          </div>
        )}
        {list.status === "ready" && list.securities.length === 0 && (
          <p>Er zijn nog geen aandelen. Voer de seed uit (zie README).</p>
        )}
        {list.status === "ready" && list.securities.length > 0 && (
          <ul className="securities">
            {list.securities.map((security) => (
              <li key={security.id}>
                <button
                  type="button"
                  aria-pressed={security.id === selectedId}
                  onClick={() => openSecurity(security.id)}
                >
                  {security.name} <span className="muted">{security.symbol}</span>
                  {security.is_fictitious && <FictitiousLabel />}
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="detail-heading" aria-live="polite">
        <h2 id="detail-heading">Details</h2>
        {detail.status === "idle" && <p className="muted">Kies een aandeel.</p>}
        {detail.status === "loading" && <p role="status">Details laden…</p>}
        {detail.status === "error" && (
          <div role="alert">
            <p>Details laden mislukt: {detail.message}</p>
            {selectedId && (
              <button type="button" onClick={() => openSecurity(selectedId)}>
                Opnieuw proberen
              </button>
            )}
          </div>
        )}
        {detail.status === "ready" && (
          <article>
            <h3>
              {detail.security.name}
              {detail.security.is_fictitious && <FictitiousLabel />}
            </h3>
            <dl>
              <dt>Symbool</dt>
              <dd>{detail.security.symbol}</dd>
              <dt>Beurs</dt>
              <dd>{detail.security.exchange}</dd>
              <dt>Valuta</dt>
              <dd>{detail.security.currency}</dd>
              <dt>ID</dt>
              <dd>
                <code>{detail.security.id}</code>
              </dd>
            </dl>
          </article>
        )}
      </section>
    </div>
  );
}
