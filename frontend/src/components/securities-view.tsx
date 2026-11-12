"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";

import { FictitiousLabel, SecurityDetail } from "@/components/security-detail";
import { Empty, Loading } from "@/components/ui";
import { UnlockForm } from "@/components/unlock-form";
import {
  errorMessage,
  getSecurity,
  isUnauthorized,
  listSecurities,
  lock,
  type Security,
} from "@/lib/api-client";

type ListState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; securities: Security[] };

type DetailState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; security: Security };

export function SecuritiesView() {
  const [list, setList] = useState<ListState>({ status: "loading" });
  const [listAttempt, setListAttempt] = useState(0);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<DetailState>({ status: "idle" });
  const [locked, setLocked] = useState(false);
  const [lockError, setLockError] = useState<string | null>(null);
  const detailRequest = useRef<AbortController | null>(null);

  // Een 401 op welk verzoek ook toont het ontgrendelscherm.
  const showLocked = useCallback(() => {
    detailRequest.current?.abort();
    setLocked(true);
    setSelectedId(null);
    setDetail({ status: "idle" });
  }, []);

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
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) showLocked();
        else setDetail({ status: "error", message: errorMessage(error) });
      },
    );
  }, [showLocked]);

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
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) showLocked();
        else setList({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [listAttempt, openSecurity, showLocked]);

  // Na een geslaagde wijziging: het teruggegeven object in lijst en detail, zonder GET.
  const saved = useCallback((security: Security) => {
    setList((current) =>
      current.status === "ready"
        ? {
            status: "ready",
            securities: current.securities.map((item) => (item.id === security.id ? security : item)),
          }
        : current,
    );
    setDetail((current) =>
      current.status === "ready" && current.security.id === security.id
        ? { status: "ready", security }
        : current,
    );
  }, []);

  function retryList() {
    setList({ status: "loading" });
    setListAttempt((attempt) => attempt + 1);
  }

  function unlocked() {
    setLocked(false);
    setLockError(null);
    retryList();
  }

  function lockNow() {
    setLockError(null);
    lock(new AbortController().signal).then(showLocked, (error: unknown) => {
      if (isUnauthorized(error)) showLocked();
      else setLockError(errorMessage(error));
    });
  }

  const head = (
    <div className="page-head">
      <div>
        <h1>AIMM</h1>
        <p className="muted">Aandelen en hun identiteit.</p>
      </div>
      {!locked && (
        <div className="actions">
          <Link href="/aandelen/nieuw" className="btn btn-primary">Nieuw aandeel</Link>
          <Link href="/beheer" className="btn btn-secondary">Beheer</Link>
          <button type="button" className="btn btn-secondary" onClick={lockNow}>
            Vergrendelen
          </button>
        </div>
      )}
    </div>
  );

  if (locked) return <>{head}<UnlockForm onUnlocked={unlocked} /></>;

  return (
    <>
      {head}
      {lockError && <p role="alert">Vergrendelen mislukt: {lockError}</p>}
      <div className="split split-wide">
        <section aria-labelledby="securities-heading" className="card">
          <div className="card-h"><h2 id="securities-heading">Aandelen</h2></div>
          <div className="card-b">
            {list.status === "loading" && <Loading>Aandelen laden…</Loading>}
            {list.status === "error" && (
              <div role="alert">
                <p>Aandelen laden mislukt: {list.message}</p>
                <button type="button" onClick={retryList}>
                  Opnieuw proberen
                </button>
              </div>
            )}
            {list.status === "ready" && list.securities.length === 0 && (
              <Empty title="Nog geen aandelen"
                action={<Link href="/aandelen/nieuw" className="btn btn-primary">Nieuw aandeel</Link>}>
                Er zijn nog geen aandelen. Maak een aandeel aan.
              </Empty>
            )}
            {list.status === "ready" && list.securities.length > 0 && (
              <ul className="rows securities">
                {list.securities.map((security) => (
                  <li key={security.id}>
                    <button
                      type="button"
                      className="pick"
                      aria-pressed={security.id === selectedId}
                      onClick={() => openSecurity(security.id)}
                    >
                      <strong>{security.name}</strong>
                      {security.is_fictitious && <FictitiousLabel />}
                      <span className="mono">
                        {security.symbol} · {security.exchange}{security.isin && <> · {security.isin}</>}
                      </span>
                    </button>
                    <Link href={`/aandelen/${security.id}`} className="btn btn-primary btn-sm">
                      Dossier<span className="visually-hidden"> {security.name}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>

        <section aria-labelledby="detail-heading" aria-live="polite" className="card">
          <div className="card-h"><h2 id="detail-heading">Details</h2></div>
          <div className="card-b">
            {detail.status === "idle" && <p className="muted">Kies een aandeel.</p>}
            {detail.status === "loading" && <Loading>Details laden…</Loading>}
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
              <SecurityDetail
                key={detail.security.id}
                security={detail.security}
                onSaved={saved}
                onLocked={showLocked}
              />
            )}
          </div>
        </section>
      </div>
    </>
  );
}
