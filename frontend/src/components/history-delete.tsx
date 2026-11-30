"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { ConfirmBlock, Loading } from "@/components/ui";
import {
  deleteHistoryItem, errorMessage, isUnauthorized, listAnalyses,
  type AnalysisSummary, type DeletedAnalysis,
} from "@/lib/api-client";

export type HistoryItem = { snapshotId: string } | { runId: string };

type State = { status: "closed" } | { status: "loading" } | { status: "error"; message: string } |
  { status: "ready"; analyses: DeletedAnalysis[]; changed: boolean };

// De analyses die meegaan: die op het snapshot of de gekozen analyse, met al hun varianten.
// De server toetst dezelfde regel en weigert (409) als de lijst intussen anders is.
function dependents(runs: AnalysisSummary[], item: HistoryItem): DeletedAnalysis[] {
  const chosen = new Set(runs.filter((run) =>
    "snapshotId" in item ? run.snapshot_id === item.snapshotId : run.id === item.runId).map((run) => run.nummer));
  for (let grown = true; grown;) {
    grown = false;
    for (const run of runs) {
      if (run.ouder_nummer != null && chosen.has(run.ouder_nummer) && !chosen.has(run.nummer)) {
        chosen.add(run.nummer);
        grown = true;
      }
    }
  }
  return runs.filter((run) => chosen.has(run.nummer)).map(({ id, nummer }) => ({ id, nummer }))
    .sort((a, b) => a.nummer - b.nummer);
}

// "nr. 1, 2 en 4"
export function numbers(analyses: DeletedAnalysis[]): string {
  const shown = analyses.map((analysis) => String(analysis.nummer));
  const last = shown.pop();
  return `nr. ${shown.length ? `${shown.join(", ")} en ${last}` : last}`;
}

function what(item: HistoryItem, analyses: DeletedAnalysis[]): string {
  const care = analyses.length === 1 ? "haar" : "hun";
  if ("snapshotId" in item) {
    return analyses.length === 0 ? "Er hangen geen analyses aan dit snapshot."
      : `Analyse ${numbers(analyses)} ${analyses.length === 1 ? "gaat" : "gaan"} mee, met ${care} aanbevelingen en beslissingen.`;
  }
  return `Analyse ${numbers(analyses)} ${analyses.length === 1 ? "verdwijnt" : "verdwijnen"}, met ${care} aanbevelingen en beslissingen.`;
}

// "Verwijderen" bij een snapshot of analyse: het blok leest de analyses opnieuw en noemt wat
// meegaat. Wijkt de lijst bij het bevestigen af, dan verdwijnt niets en noemt het blok de
// actuele lijst. `onDeleted` krijgt de verwijderde analyses.
export function HistoryDelete({ securityId, item, title, onDeleted, onLocked }: {
  securityId: string; item: HistoryItem; title: string;
  onDeleted: (analyses: DeletedAnalysis[]) => void; onLocked: () => void;
}) {
  const [state, setState] = useState<State>({ status: "closed" });
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);

  function open() {
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    setState({ status: "loading" });
    listAnalyses(securityId, controller.signal).then(
      (runs) => { if (!controller.signal.aborted) setState({ status: "ready", analyses: dependents(runs, item), changed: false }); },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) onLocked();
        else setState({ status: "error", message: errorMessage(error) });
      },
    );
  }

  function close() {
    pending.current?.abort();
    setState({ status: "closed" });
    setBusy(false);
    setFailure(null);
  }

  function remove() {
    if (busy || state.status !== "ready") return;
    const { analyses } = state;
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setFailure(null);
    deleteHistoryItem(securityId, item, analyses.map((analysis) => analysis.id), controller.signal).then(
      (result) => {
        if (controller.signal.aborted) return;
        setBusy(false);
        if (result.deleted) onDeleted(analyses);
        else setState({ status: "ready", analyses: result.analyses, changed: true });
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        setBusy(false);
        if (isUnauthorized(error)) onLocked();
        else setFailure(errorMessage(error));
      },
    );
  }

  if (state.status === "closed") {
    return <div className="actions"><button type="button" className="btn-danger" onClick={open}>Verwijderen</button></div>;
  }
  if (state.status === "loading") return <Loading>Analyses laden…</Loading>;
  if (state.status === "error") {
    return <div role="alert"><p>Analyses niet gelezen: {state.message}</p>
      <div className="actions"><button type="button" onClick={close}>Annuleren</button>
        <button type="button" onClick={open}>Opnieuw proberen</button></div></div>;
  }
  return (
    <ConfirmBlock title={title} confirmLabel="Definitief verwijderen" confirmDisabled={busy}
      onConfirm={remove} onCancel={close}
      extra={<>
        {state.changed && <p role="alert">De analyses zijn intussen gewijzigd; er is niets verwijderd. Bevestig opnieuw.</p>}
        {busy && <p role="status">Verwijderen…</p>}
        {failure && <p role="alert">Verwijderen mislukt: {failure}</p>}
      </>}>
      {what(item, state.analyses)} Dit kan niet ongedaan worden gemaakt. <Link href="/beheer">Naar Beheer</Link>
    </ConfirmBlock>
  );
}
