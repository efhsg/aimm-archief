"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";

import { ConceptLabel, conceptName, type LatestSnapshot } from "@/components/dossier-overview";
import { groupDigits } from "@/components/security-confirmation";
import { Badge, Empty, Loading, formatDateTime } from "@/components/ui";
import {
  errorMessage,
  getSnapshot,
  isUnauthorized,
  listSnapshots,
  makeSnapshot,
  type CombinationInfo,
  type SnapshotInfo,
  type SnapshotSummary,
  type SnapshotValueInfo,
} from "@/lib/api-client";

// `read`: de lezing waaruit de lijst komt; wijkt die af van de lopende, dan leest het
// onderdeel opnieuw en geldt de lijst voor het overzicht niet.
type ListState = { status: "loading" } | { status: "error"; message: string } |
  { status: "ready"; snapshots: SnapshotSummary[]; read: number };
type DetailState = { status: "loading"; id: string } | { status: "error"; id: string; message: string } |
  { status: "ready"; snapshot: SnapshotInfo };

const SOURCE_LABEL: Record<SnapshotValueInfo["sources"][number]["source"], string> = {
  esef: "ESEF", eodhd: "EODHD", document: "document",
};
const STATUSES: readonly CombinationInfo["status"][] = ["ontbrekend", "conflicterend", "ongeldig", "beschikbaar"];
// De bronregel waaronder een bevestigde opname met ESEF automatisch is (geen keuze).
const ESEF_RULE = "esef-leidend-1";

// Vandaag zoals de API het rekent (UTC), zodat de standaardpeildatum nooit in de toekomst ligt.
function today(): string {
  return new Date().toISOString().slice(0, 10);
}

// Exact, met cijfergroepering: alleen nullen aan het eind van de fractie vallen weg
// (`89356000000.0` wordt `89.356.000.000`), op de tekst zelf, zonder JavaScript-getal.
function exact(value: string): string {
  return groupDigits(value.replace(/^(-?\d+)\.(\d*?)0+$/, (_, whole: string, fraction: string) =>
    fraction ? `${whole}.${fraction}` : whole));
}

function amount(value: string, currency: string | null): string {
  return currency ? `${exact(value)} ${currency}` : exact(value);
}

function where(item: { period: SnapshotValueInfo["period"]; on_date: string | null }): string {
  if (item.period) return `${item.period.kind} ${item.period.label} (${item.period.start} t/m ${item.period.end})`;
  return item.on_date ? `op ${item.on_date}` : "kalender";
}

function deviations(count: number): string {
  return count === 1 ? "1 afwijking" : `${count} afwijkingen`;
}

// Het onderdeel Snapshots: maken op een peildatum, de lijst (nieuwste eerst) en het detail.
// Inhoud, herkomst, controles en volledigheid komen zoals opgeslagen van de API; dit scherm
// rekent niets zelf. Een snapshot verandert nooit: er is geen bewerk- of verwijderknop.
// `onLatest` geeft het nieuwste snapshot uit de lijst door aan het overzicht.
export function SecuritySnapshots({ securityId, onLocked, onLatest }: {
  securityId: string; onLocked: () => void; onLatest?: (latest: LatestSnapshot) => void;
}) {
  const [list, setList] = useState<ListState>({ status: "loading" });
  const [reload, setReload] = useState(0);
  const [selected, setSelected] = useState<string | null>(null);
  const [referenceDate, setReferenceDate] = useState(today);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  useEffect(() => () => pending.current?.abort(), []);
  const latest = useRef(onLatest);
  useEffect(() => { latest.current = onLatest; }, [onLatest]);
  useEffect(() => {
    // Nog niets gelezen (ook na opnieuw monteren): een eerder doorgegeven stand geldt niet.
    if (list.status === "loading") latest.current?.({ status: "loading" });
    if (list.status === "error") latest.current?.({ status: "error" });
    if (list.status === "ready") {
      latest.current?.(list.read === reload ? { status: "ready", id: list.snapshots[0]?.id ?? null } : { status: "loading" });
    }
  }, [list, reload]);

  useEffect(() => {
    const controller = new AbortController();
    listSnapshots(securityId, controller.signal).then(
      (snapshots) => { if (!controller.signal.aborted) setList({ status: "ready", snapshots, read: reload }); },
      (failure: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(failure)) locked.current();
        else setList({ status: "error", message: errorMessage(failure) });
      },
    );
    return () => controller.abort();
  }, [securityId, reload]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setError(null);
    setResult(null);
    makeSnapshot(securityId, referenceDate, controller.signal).then(
      ({ snapshot, created }) => {
        if (controller.signal.aborted) return;
        setBusy(false);
        setResult(`Snapshot ${created ? "nieuw" : "bestond al"}: peildatum ${snapshot.reference_date}, ` +
          `${snapshot.outcome}, ${deviations(snapshot.deviations)}.`);
        setReload((value) => value + 1);
      },
      (failure: unknown) => {
        if (controller.signal.aborted) return;
        setBusy(false);
        if (isUnauthorized(failure)) locked.current();
        else setError(errorMessage(failure));
      },
    );
  }

  const dateId = `snapshot-date-${securityId}`;
  return (
    <section aria-label="Snapshots" className="card">
      <div className="card-h"><h3>Snapshots</h3></div>
      <div className="card-b">
      <form className="form-row" aria-label="Snapshot maken" onSubmit={submit} noValidate>
        <label htmlFor={dateId}>Peildatum</label>
        <input id={dateId} type="date" value={referenceDate} disabled={busy}
          onChange={(event) => setReferenceDate(event.target.value)} aria-describedby={`${dateId}-hint`} />
        <button type="submit" className="btn-primary" disabled={busy || !referenceDate}>{busy ? "Bezig…" : "Snapshot maken"}</button>
        <p id={`${dateId}-hint`} className="muted">
          De peildatum bepaalt welke perioden de volledigheidscontrole vraagt. Het snapshot gebruikt de huidige
          bevestiging en keuzes, ook bij een eerdere peildatum.
        </p>
        {result && <p role="status">{result}</p>}
        {error && <p role="alert">{error}</p>}
      </form>
      {list.status === "loading" && <Loading>Snapshots laden…</Loading>}
      {list.status === "error" && (
        <div role="alert"><p>{list.message}</p>
          <button type="button" onClick={() => { setList({ status: "loading" }); setReload((value) => value + 1); }}>
            Opnieuw proberen</button></div>
      )}
      {list.status === "ready" && (list.snapshots.length === 0 ? (
        <Empty title="Geen snapshots">Nog geen snapshots.</Empty>
      ) : (<>
        <div className="table-box">
        <table className="table" aria-label="Snapshotlijst">
          <thead><tr>
            <th scope="col">Peildatum</th><th scope="col">Catalogusversie</th><th scope="col">Uitkomst</th>
            <th scope="col" className="num">Afwijkingen</th><th scope="col">Vastgelegd</th>
          </tr></thead>
          <tbody>{list.snapshots.map((snapshot) => (
            <tr key={snapshot.id} aria-current={snapshot.id === selected ? "true" : undefined}>
              <td><button type="button" className="link" onClick={() => setSelected(snapshot.id)}
                title={`Snapshot ${snapshot.id} openen`}>{snapshot.reference_date}</button></td>
              <td>{snapshot.catalog_version}</td>
              <td>{snapshot.outcome === "onvolledig" ? <Badge>{snapshot.outcome}</Badge> : snapshot.outcome}</td>
              <td className="num">{snapshot.deviations}</td>
              <td>{formatDateTime(snapshot.recorded_at)}</td>
            </tr>
          ))}</tbody>
        </table>
        </div>
        <p className="table-hint">Veeg opzij voor de hele tabel.</p>
      </>))}
      {selected && <SnapshotDetail key={selected} securityId={securityId} snapshotId={selected}
        onClose={() => setSelected(null)} onLocked={() => locked.current()} />}
      </div>
    </section>
  );
}

function SnapshotDetail({ securityId, snapshotId, onClose, onLocked }: {
  securityId: string; snapshotId: string; onClose: () => void; onLocked: () => void;
}) {
  const [state, setState] = useState<DetailState>({ status: "loading", id: snapshotId });
  const [retry, setRetry] = useState(0);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  useEffect(() => {
    const controller = new AbortController();
    getSnapshot(securityId, snapshotId, controller.signal).then(
      (snapshot) => { if (!controller.signal.aborted) setState({ status: "ready", snapshot }); },
      (failure: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(failure)) locked.current();
        else setState({ status: "error", id: snapshotId, message: errorMessage(failure) });
      },
    );
    return () => controller.abort();
  }, [securityId, snapshotId, retry]);

  if (state.status === "loading") return <Loading>Snapshot laden…</Loading>;
  if (state.status === "error") return <div role="alert"><p>{state.message}</p>
    <button type="button" onClick={() => { setState({ status: "loading", id: snapshotId }); setRetry((value) => value + 1); }}>
      Opnieuw proberen</button></div>;
  const { snapshot } = state;
  const rule = snapshot.source_rule;
  return (
    <article aria-label={`Snapshot ${snapshot.reference_date}`} className="box">
      <h4>Snapshot peildatum {snapshot.reference_date}</h4>
      <p className="muted">
        {snapshot.id} · catalogusversie {snapshot.catalog_version} · {snapshot.outcome},{" "}
        {deviations(snapshot.deviations)} · vastgelegd {formatDateTime(snapshot.recorded_at)}{" "}
        <button type="button" className="link" onClick={onClose}>Sluiten</button>
      </p>
      <h5>Opgenomen waarden ({snapshot.values.length})</h5>
      {snapshot.values.length === 0 ? <p className="muted">Geen opgenomen waarden.</p> : (
        <ul aria-label="Opgenomen waarden">{snapshot.values.map((value) => (
          <SnapshotValueItem key={`${value.concept}|${where(value)}`} value={value} rule={rule?.version ?? null} />
        ))}</ul>
      )}
      <h5>Bronregel en controles</h5>
      {rule === null ? (
        <p className="muted">Geen bronregel opgeslagen: dit snapshot is van vóór {ESEF_RULE}.</p>
      ) : <>
        <p>Bronregel {rule.version}</p>
        {rule.checks.length === 0 ? <p className="muted">Geen controles.</p> : (
          <ul aria-label="Controles">{rule.checks.map((check) => (
            <li key={`${check.report_id}|${check.start}|${check.end}|${check.currency}`}>
              filing {check.report_id} {check.start} t/m {check.end} ({check.currency}): <strong>{check.outcome}</strong>
              {check.difference != null && <> · verschil {exact(check.difference)}</>}
              {check.tolerance != null && <> · tolerantie {exact(check.tolerance)}</>}
              {" "}— {check.reason}
            </li>
          ))}</ul>
        )}
      </>}
      <h5>Volledigheidscontrole: {snapshot.outcome}</h5>
      {STATUSES.map((status) => {
        const items = snapshot.completeness.filter((item) => item.status === status);
        if (items.length === 0) return null;
        return (
          <details key={status} open={status !== "beschikbaar"}>
            <summary>{status} ({items.length})</summary>
            <ul>{items.map((item) => (
              <li key={`${item.concept}|${where(item)}`}>
                {conceptName(item.concept) ?? <span className="mono">{item.concept}</span>} ({item.obligation}) {where(item)}
                {item.value !== null && <>: {exact(item.value)}</>}
                {item.reasons.length > 0 && <span className="muted"> — {item.reasons.join("; ")}</span>}
              </li>
            ))}</ul>
          </details>
        );
      })}
    </article>
  );
}

// Herkomst zoals opgeslagen. `bevestigd` is de opslagcode voor een automatische opname en
// beweert geen onafhankelijke tweede bron; documentonderbouwing staat er apart bij.
function SnapshotValueItem({ value, rule }: { value: SnapshotValueInfo; rule: string | null }) {
  const automatic = rule === ESEF_RULE && value.origin === "bevestigd" && value.sources[0]?.source === "esef";
  return (
    <li aria-label={`${value.concept} ${where(value)}`}>
      <p><ConceptLabel concept={value.concept} /> {where(value)}: <span className="mono">{amount(value.value, value.currency)}</span> — herkomst{" "}
        <span>{value.origin}</span>
        {automatic && <strong> · ESEF automatisch</strong>}
        {value.origin === "keuze" && <> · keuze {value.choice_id}: {value.choice_reason}</>}
        <span className="muted"> · {value.document_confirmed ? "met documentonderbouwing" : "geen documentonderbouwing"}</span>
      </p>
      <ul className="muted">{value.sources.map((source) => (
        <li key={`${source.source}|${source.origin}|${source.source_path}`}>
          {SOURCE_LABEL[source.source]} {amount(source.value, value.currency)} — {source.origin}, {source.source_path}
        </li>
      ))}</ul>
    </li>
  );
}
