"use client";

import { useEffect, useRef, useState } from "react";

import { conceptName } from "@/components/dossier-overview";
import { ConfirmBlock, Loading, formatDate } from "@/components/ui";
import {
  deleteDocument, errorMessage, isUnauthorized, listDocuments,
  type DeleteBlocker, type DeleteConsequences, type DocumentInfo,
} from "@/lib/api-client";

type State = { status: "loading" } | { status: "error"; message: string } |
  { status: "ready"; gevolgen: DeleteConsequences; changed: boolean };

function count(n: number, one: string, more: string): string {
  return `${n} ${n === 1 ? one : more}`;
}

// De enige plek die een tegenhouder in woorden noemt: in blok, lijst en statusregel.
function blockerText(blocker: DeleteBlocker): string {
  if (blocker.soort === "keuze") {
    const begrip = blocker.begrip ?? "";
    return `keuze voor ${conceptName(begrip) ?? begrip} ${blocker.periode ?? ""}`.trim();
  }
  if (blocker.soort === "snapshot") return blocker.peildatum ? `snapshot van ${formatDate(blocker.peildatum)}` : "snapshot";
  if (blocker.soort === "notitie") return "notitie";
  return blocker.analysenummer === null ? "citaat" : `citaat in analyse nr. ${blocker.analysenummer}`;
}

// "keuze voor … en snapshot van … gebruiken het nog": dezelfde reden in blok en statusregel.
export function blockedReason(tegenhouders: DeleteBlocker[]): string {
  const labels = tegenhouders.map(blockerText);
  const last = labels.pop() ?? "";
  const named = labels.length ? `${labels.join(", ")} en ${last}` : last;
  return `${named} ${tegenhouders.length === 1 ? "gebruikt" : "gebruiken"} het nog`;
}

function losses(gevolgen: DeleteConsequences): string {
  return `${count(gevolgen.waarnemingen, "waarneming", "waarnemingen")} en ` +
    `${count(gevolgen.ingetrokken_keuzes, "ingetrokken keuze", "ingetrokken keuzes")}`;
}

// Een keuze trek je in Bevestiging in, een snapshot verwijder je in Snapshots, een notitie
// pas je aan in Notities en een citaat gaat met zijn analyse in Analyse.
function blockerHref(blocker: DeleteBlocker): string {
  if (blocker.soort === "keuze") return `#bevestiging/keuze/${encodeURIComponent(blocker.id)}`;
  if (blocker.soort === "notitie") return "#notities";
  return blocker.soort === "snapshot" ? "#snapshots" : "#analyse";
}

// Het blok van Verwijderen bij een document, ook een ingetrokken document. Het leest de
// gevolgen opnieuw en noemt wat meegaat of wat het tegenhoudt. Wijken de gevolgen bij het
// bevestigen af, dan verandert niets en vraagt het blok opnieuw bevestiging met de actuele
// gevolgen. Een nieuwe `visit` (terug naar Documenten) leest de gevolgen opnieuw. `onDone`
// krijgt de statusregel en of het document weg is.
export function DocumentDelete({ securityId, document, visit = 0, onDone, onCancel, onLocked }: {
  securityId: string; document: DocumentInfo; visit?: number;
  onDone: (message: string, deleted: boolean) => void; onCancel: () => void; onLocked: () => void;
}) {
  const [state, setState] = useState<State>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  const done = useRef(onDone);
  useEffect(() => { done.current = onDone; }, [onDone]);
  useEffect(() => () => pending.current?.abort(), []);

  useEffect(() => {
    const controller = new AbortController();
    listDocuments(securityId, controller.signal).then(
      (documents) => {
        if (controller.signal.aborted) return;
        const found = documents.find((item) => item.id === document.id);
        if (found) setState({ status: "ready", gevolgen: found.gevolgen, changed: false });
        else done.current(`${document.filename} staat niet meer in dit dossier.`, true);
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else setState({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [securityId, document.id, document.filename, attempt, visit]);

  function confirm() {
    if (busy || state.status !== "ready") return;
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setFailure(null);
    deleteDocument(securityId, document.id, state.gevolgen, controller.signal).then(
      (result) => {
        if (controller.signal.aborted) return;
        setBusy(false);
        if (result.status === "gewijzigd") setState({ status: "ready", gevolgen: result.gevolgen, changed: true });
        else if (result.status === "verwijderd") {
          onDone(`${document.filename} is verwijderd, met ${losses(state.gevolgen)}.`, true);
        } else {
          onDone(`${document.filename} is ingetrokken, niet verwijderd: ${blockedReason(result.tegenhouders)}.`, false);
        }
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        setBusy(false);
        if (isUnauthorized(error)) locked.current();
        else setFailure(errorMessage(error));
      },
    );
  }

  if (state.status === "loading") return <Loading>Gevolgen laden…</Loading>;
  if (state.status === "error") {
    return <div role="alert"><p>Gevolgen niet gelezen: {state.message}</p>
      <div className="actions"><button type="button" onClick={onCancel}>Annuleren</button>
        <button type="button" onClick={() => setAttempt((value) => value + 1)}>Opnieuw proberen</button></div></div>;
  }
  const { gevolgen } = state;
  const blocked = gevolgen.uitkomst === "intrekken";
  const extra = <>
    {blocked && (
      <ul aria-label="Houdt verwijderen tegen">{gevolgen.tegenhouders.map((blocker) => (
        <li key={`${blocker.soort}|${blocker.id}`}><a href={blockerHref(blocker)}>{blockerText(blocker)}</a></li>
      ))}</ul>
    )}
    {state.changed && <p role="alert">De gevolgen zijn intussen gewijzigd; er is niets gewijzigd. Bevestig opnieuw.</p>}
    {busy && <p role="status">{blocked ? "Intrekken…" : "Verwijderen…"}</p>}
    {failure && <p role="alert">Verwijderen mislukt: {failure}</p>}
  </>;
  if (blocked) {
    const withdrawn = document.withdrawn_at !== null;
    return (
      <ConfirmBlock title={`${document.filename} ${withdrawn ? "verwijderen" : "intrekken"}?`}
        confirmLabel="Intrekken" confirmDisabled={busy || withdrawn} onConfirm={confirm} onCancel={onCancel} extra={extra}>
        Niet te verwijderen: {blockedReason(gevolgen.tegenhouders)}. {withdrawn
          ? "Het document is al ingetrokken. Neem eerst weg wat hieronder staat; daarna kun je het verwijderen."
          : "Intrekken laat het document met tekst in het dossier staan. Neem eerst weg wat hieronder staat om het te verwijderen."}
      </ConfirmBlock>
    );
  }
  return (
    <ConfirmBlock title={`${document.filename} verwijderen?`} confirmLabel="Definitief verwijderen"
      confirmDisabled={busy} onConfirm={confirm} onCancel={onCancel} extra={extra}>
      Het document verdwijnt met tekst en cijferruns, met {losses(gevolgen)} erop. Dit kan niet ongedaan worden gemaakt.
    </ConfirmBlock>
  );
}
