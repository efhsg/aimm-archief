"use client";

import Link from "next/link";

import { useEffect, useRef, useState, type FormEvent } from "react";

import { FIGURES, conceptName, figure, type LatestSnapshot } from "@/components/dossier-overview";
import { HistoryDelete, numbers } from "@/components/history-delete";
import { Badge, Empty, Loading, StatusLine, formatDate, formatDateTime, formatPeriod, formatPercent, formatMultiple, groupDigits } from "@/components/ui";
import {
  errorMessage,
  getSnapshot,
  isUnauthorized,
  listSnapshots,
  makeSnapshot,
  type CombinationInfo,
  type DeletedAnalysis,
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
  esef: "ESEF", sec: "SEC", eodhd: "EODHD", document: "document",
};
const STATUSES: readonly CombinationInfo["status"][] = ["ontbrekend", "conflicterend", "ongeldig", "beschikbaar"];
// De eerste bronregel: alleen een bevestigde opname met ESEF is automatisch (geen keuze).
// Onder een latere bronregel is elke bevestigde opname automatisch.
const MARKET = ["risicovrije_rente", "erp", "impliciet_indexrendement", "wettelijk_belastingtarief", "ongeleverde_sectorbeta"];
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
  if (item.period) return `${item.period.kind} ${item.period.label} (${formatPeriod(item.period.start, item.period.end)})`;
  return item.on_date ? `op ${formatDate(item.on_date)}` : "kalender";
}

// De kolom Boekjaar: het label van een boekjaar, anders soort en label, of de datum van de
// combinatie (zoals het boekjaareinde van een jaarstand); de brondatum staat in de details.
function year(item: SnapshotValueInfo): string {
  if (item.period) return item.period.kind === "boekjaar" ? item.period.label : `${item.period.kind} ${item.period.label}`;
  return item.on_date ? formatDate(item.on_date) : "—";
}

function name(concept: string) {
  const known = conceptName(concept);
  return known ?? <span className="mono">{concept}</span>;
}

// Herkomst als korte tekst. `bevestigd` is de opslagcode voor een automatische opname en
// beweert geen onafhankelijke tweede bron; documentonderbouwing staat er apart bij.
// De wisselkoers op de handelsdag van de slotkoers: valutapaar en FX-datum (spec 11).
function exchange(value: SnapshotValueInfo, listing: string | null): string {
  const day = value.sources[0]?.on_date;
  return [`${listing ?? "?"} → ${value.currency ?? "?"}`, ...(day ? [`FX-datum ${formatDate(day)}`] : []), "EODHD"].join(" · ");
}

function provenance(value: SnapshotValueInfo, rule: string | null): string {
  if (value.origin === "keuze") return `keuze: ${value.choice_reason ?? "zonder reden"}`;
  if (value.origin === "afgeleid" && value.formula) return `berekening · ${value.formula}`;
  const [total, leases] = value.sources;
  if (value.origin === "afgeleid" && value.concept === "bruto_schuld_zonder_leases" && total && leases)
    return `afgeleid: bruto schuld inclusief leases ${amount(total.value, value.currency)} min leaseverplichtingen ${amount(leases.value, value.currency)}`;
  if (value.origin === "afgeleid") return "afgeleid: niet gemeld, nul volgens het jaar en de andere kwartalen";
  const source = value.sources[0]?.source;
  const label = source ? SOURCE_LABEL[source] : value.origin;
  if (value.document_confirmed) return `${label}, met documentonderbouwing`;
  if (rule === ESEF_RULE && source === "esef") return "ESEF, automatisch";
  if (rule !== null && rule !== ESEF_RULE && value.origin === "bevestigd") return `${label}, automatisch`;
  return label;
}

// Een documentbron opent de positie waar haar bewaarde tekst nu staat; zonder vindplaats (ook
// zonder bewaarde tekst, bij PDF) 'citaat ontbreekt' zonder link (documentketen 2b, design.md).
function SourceLink({ source, securityId, snapshotId }: {
  source: SnapshotValueInfo["sources"][number]; securityId: string; snapshotId: string;
}) {
  if (source.found_position == null || !source.document_id) {
    return <>{source.source_path} <span className="muted">citaat ontbreekt</span></>;
  }
  const query = new URLSearchParams({ document: source.document_id, positie: String(source.found_position), snapshot: snapshotId });
  return <Link href={`/aandelen/${securityId}?${query.toString()}`}>{source.source_path}</Link>;
}

function deviations(count: number): string {
  return count === 1 ? "1 afwijking" : `${count} afwijkingen`;
}

// Het onderdeel Snapshots: maken op een peildatum, de lijst (nieuwste eerst) en het detail.
// Inhoud, herkomst, controles en volledigheid komen zoals opgeslagen van de API; dit scherm
// rekent niets zelf. Een snapshot verandert nooit: er is geen bewerkknop; verwijderen kan, met
// de analyses erop. `onLatest` geeft het nieuwste snapshot uit de lijst door aan het overzicht;
// `onSaved` meldt een geslaagde opslag of verwijdering, ook als het onderdeel dan al verborgen is.
// Een nieuwe `revision` (een elders verwijderde analyse) leest de lijst en zo het overzicht opnieuw.
export function SecuritySnapshots({ securityId, revision = 0, open = null, onLocked, onLatest, onSaved }: {
  securityId: string; revision?: number; open?: { id: string; seq: number } | null; onLocked: () => void;
  onLatest?: (latest: LatestSnapshot) => void; onSaved?: () => void;
}) {
  const [list, setList] = useState<ListState>({ status: "loading" });
  const [reload, setReload] = useState(0);
  const [seen, setSeen] = useState(revision);
  if (seen !== revision) {
    setSeen(revision);
    setReload((value) => value + 1);
  }
  const [selected, setSelected] = useState<string | null>(open?.id ?? null);
  const [opened, setOpened] = useState(open);
  if (opened !== open) {
    setOpened(open);
    if (open) setSelected(open.id);
  }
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
  const saved = useRef(onSaved);
  useEffect(() => { saved.current = onSaved; }, [onSaved]);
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
        setResult(`Snapshot ${created ? "nieuw" : "bestond al"}: peildatum ${formatDate(snapshot.reference_date)}, ` +
          `${snapshot.outcome}, ${deviations(snapshot.deviations)} · vastgelegd ${formatDateTime(snapshot.recorded_at)}.`);
        setReload((value) => value + 1);
        saved.current?.();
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
    <section aria-label="Snapshots">
      <div className="card">
      <div className="card-h"><h3>Snapshots</h3></div>
      <div className="card-b">
      <form className="form-row" aria-label="Snapshot maken" onSubmit={submit} noValidate>
        <label htmlFor={dateId}>Peildatum</label>
        <input id={dateId} type="date" value={referenceDate} disabled={busy}
          onChange={(event) => setReferenceDate(event.target.value)} aria-describedby={`${dateId}-hint`} />
        <button type="submit" className="btn-primary" disabled={busy || !referenceDate}>{busy ? "Bezig…" : "Snapshot maken"}</button>
        <span id={`${dateId}-hint`} className="muted">
          Een snapshot legt de nu bevestigde waarden vast en verandert daarna nooit.</span>
      </form>
      {result && <StatusLine>{result}</StatusLine>}
      {error && <p role="alert">{error}</p>}
      {list.status === "loading" && <Loading>Snapshots laden…</Loading>}
      {list.status === "error" && (
        <div role="alert"><p>{list.message}</p>
          <button type="button" onClick={() => { setList({ status: "loading" }); setReload((value) => value + 1); }}>
            Opnieuw proberen</button></div>
      )}
      {list.status === "ready" && list.snapshots.length === 0 && (
        <Empty title="Nog geen snapshots">Het eerste snapshot vult de kerncijfers in het overzicht.</Empty>
      )}
      </div>
      {list.status === "ready" && list.snapshots.length > 0 && (
        <div className="table-box">
        <table className="table table-stack" aria-label="Snapshotlijst">
          <thead><tr>
            <th scope="col">Peildatum</th><th scope="col">Uitkomst</th>
            <th scope="col" className="num">Afwijkingen</th><th scope="col">Vastgelegd</th><th scope="col">Catalogus</th>
          </tr></thead>
          <tbody>{list.snapshots.map((snapshot) => (
            <tr key={snapshot.id} aria-current={snapshot.id === selected ? "true" : undefined}>
              <td><button type="button" className="link" aria-expanded={snapshot.id === selected}
                onClick={() => setSelected(snapshot.id)}>{formatDate(snapshot.reference_date)}</button></td>
              <td>{snapshot.outcome === "onvolledig" ? <Badge>{snapshot.outcome}</Badge> : snapshot.outcome}</td>
              <td className="num" data-label="Afwijkingen">{snapshot.deviations}</td>
              <td>{formatDateTime(snapshot.recorded_at)}</td>
              <td>versie {snapshot.catalog_version}</td>
            </tr>
          ))}</tbody>
        </table>
        </div>
      )}
      </div>
      {selected && <SnapshotDetail key={selected} securityId={securityId} snapshotId={selected} reread={reload}
        onClose={() => setSelected(null)} onLocked={() => locked.current()}
        onDeleted={(referenceDate, analyses) => {
          setSelected(null);
          setError(null);
          setResult(`Snapshot ${formatDate(referenceDate)} is verwijderd` +
            `${analyses.length ? `, met analyse ${numbers(analyses)}` : ""} · ${formatDateTime(new Date().toISOString())}.`);
          setReload((value) => value + 1);
          saved.current?.();
        }} />}
    </section>
  );
}

function SnapshotDetail({ securityId, snapshotId, reread, onClose, onLocked, onDeleted }: {
  securityId: string; snapshotId: string; reread: number; onClose: () => void; onLocked: () => void;
  onDeleted: (referenceDate: string, analyses: DeletedAnalysis[]) => void;
}) {
  const [state, setState] = useState<DetailState>({ status: "loading", id: snapshotId });
  const [retry, setRetry] = useState(0);
  const [all, setAll] = useState(false);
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

  if (state.status !== "ready") {
    return <div className="card"><div className="card-h"><h3>Snapshot</h3>
      <button type="button" className="btn-sm" onClick={onClose}>Sluiten</button></div>
      <div className="card-b">{state.status === "loading" ? <Loading>Snapshot laden…</Loading> : (
        <div role="alert"><p>{state.message}</p>
          <button type="button" onClick={() => { setState({ status: "loading", id: snapshotId }); setRetry((value) => value + 1); }}>
            Opnieuw proberen</button></div>)}</div></div>;
  }
  const { snapshot } = state;
  const rule = snapshot.source_rule;
  // Eerst de vijf begrippen van Kerncijfers, in die volgorde en het nieuwste boekjaar eerst;
  // "Alles tonen" voegt de andere toe in de volgorde van de API.
  const rank = (concept: string) => (FIGURES as readonly string[]).indexOf(concept);
  const figures = snapshot.values.filter((value) => rank(value.concept) >= 0).sort((a, b) =>
    rank(a.concept) - rank(b.concept) || (b.period?.end ?? b.on_date ?? "").localeCompare(a.period?.end ?? a.on_date ?? ""));
  const regular = snapshot.values.filter((value) => !MARKET.includes(value.concept));
  const shown = all || figures.length === 0
    ? [...figures, ...regular.filter((value) => rank(value.concept) < 0)] : figures;
  const market = snapshot.values.filter((value) => MARKET.includes(value.concept));
  const missingMarket = snapshot.completeness.filter((item) => MARKET.includes(item.concept) && item.status !== "beschikbaar");
  const marketWarnings = new Map(snapshot.completeness
    .filter((item) => MARKET.includes(item.concept) && item.status === "beschikbaar" && item.reasons.length > 0)
    .map((item) => [item.concept, item.reasons.join("; ")]));
  // De eenheid één keer in de regel als alle waarden haar hebben; anders per waarde.
  const units = new Set(snapshot.values.filter((value) => value.unit !== "tekst").map((value) => figure(value).unit));
  const unit = units.size === 1 ? [...units][0] || null : null;
  const counts = STATUSES.filter((status) => status !== "beschikbaar").flatMap((status) => {
    const count = snapshot.completeness.filter((item) => item.status === status && !MARKET.includes(item.concept)).length;
    return count > 0 ? [`${status} ${count}`] : [];
  });
  const title = `Snapshot ${formatDate(snapshot.reference_date)}`;
  // Spec 11: de rekenvaluta is geen begrip, maar gewone tekst bij het snapshot.
  const valuta = snapshot.calculation_currency;
  const rekenvaluta = valuta && [`Rekenvaluta ${valuta.currency ?? "onbekend"}`,
    ...(valuta.year ? [`boekjaar ${valuta.year}`] : []), valuta.source].join(" · ");
  const tradeDay = snapshot.values.find((value) =>
    value.concept === "slotkoers" && value.on_date === snapshot.reference_date)?.sources[0]?.on_date;
  const missingRate = tradeDay && valuta?.listing_currency && valuta.currency &&
    valuta.listing_currency !== valuta.currency && !snapshot.values.some((value) =>
      value.concept === "wisselkoers" && value.sources[0]?.on_date === tradeDay);
  return (
    <article aria-label={title} className="card">
      <div className="card-h"><h3>{title}</h3>
        <button type="button" className="btn-sm" onClick={onClose}>Sluiten</button></div>
      <p className="card-status status-line">
        {[`${snapshot.values.length} opgenomen ${snapshot.values.length === 1 ? "waarde" : "waarden"}`,
          ...(unit && snapshot.values.length > 0 ? [unit] : []), ...counts].join(" · ")}
      </p>
      {rekenvaluta && <p className="card-note">{rekenvaluta}</p>}
      {missingRate && <p className="card-note">
        {name("wisselkoers")} {valuta.listing_currency} → {valuta.currency} ontbreekt voor handelsdag {formatDate(tradeDay)}.
      </p>}
      {snapshot.stale && <p><Badge tone="warn">verouderd</Badge> {snapshot.stale}</p>}
      <details open={Object.values(snapshot.readiness).includes("ontbrekend")}>
        <summary>Gereedheid voor analyse</summary>
        <ul>{Object.entries(snapshot.readiness).map(([key, status]) =>
          <li key={key}>{key === "opening" ? "Opening" : name(key)} · {status}</li>)}</ul>
      </details>
      {shown.length > 0 && <div className="table-box">
        <table className="table table-stack" aria-label="Opgenomen waarden">
          <thead><tr><th scope="col">Begrip</th><th scope="col">Boekjaar</th>
            <th scope="col" className="num">Waarde</th><th scope="col">Herkomst</th></tr></thead>
          <tbody>{shown.map((value) => {
            const amount = figure(value);
            return <tr key={`${value.concept}|${where(value)}`}>
              <td><strong>{name(value.concept)}</strong></td>
              <td>{year(value)}</td>
              <td className="num" data-label="Waarde">{value.concept === "wisselkoers" ? exact(value.value)
                : value.unit === "tekst" ? (value.sources.length === 1 ? "1 citaat" : `${value.sources.length} citaten`)
                  : <>{amount.text}{unit === null && amount.unit && ` ${amount.unit}`}</>}</td>
              <td>{value.concept === "wisselkoers" ? exchange(value, valuta?.listing_currency ?? null)
                : provenance(value, rule?.version ?? null)}
                {value.use === "uitgesloten" && <div><Badge tone="warn">uitgesloten</Badge> {value.exclusion}</div>}
                {value.use === "groeivergelijking" && <div>Alleen voor de groeivergelijking</div>}
                {value.notice && <div><Badge tone="neutral">melding</Badge> {value.notice}</div>}
                {value.sources.filter((source) => source.document_id).map((source) => <div key={`${source.origin}|${source.position ?? ""}`}>
                  <SourceLink source={source} securityId={securityId} snapshotId={snapshot.id} />
                  {source.reason && <> · {source.reason}</>}
                </div>)}
              </td>
            </tr>;
          })}</tbody>
        </table></div>}
      {(market.length > 0 || missingMarket.length > 0) && <section aria-label="Marktgegevens" className="card-b">
        <h4>Marktgegevens</h4>
        <div className="table-box"><table className="table table-stack" aria-label="Marktgegevens">
          <thead><tr><th>Begrip</th><th>Geldt voor</th><th>Publicatiedag</th><th className="num">Waarde</th><th>Bron en reden</th></tr></thead>
          <tbody>{market.map((value) => <tr key={value.concept}>
            <td>{name(value.concept)}</td><td data-label="Geldt voor">{value.currency ?? "onderneming"}</td>
            <td>{value.on_date ? formatDate(value.on_date) : "—"}</td>
            <td className="num">{value.concept === "ongeleverde_sectorbeta" ? formatMultiple(value.value) : formatPercent(value.value)}</td>
            <td>{value.sources.map((source) => <div key={`${source.origin}|${source.source_path}`}>
              {source.document_id && <SourceLink source={source} securityId={securityId} snapshotId={snapshot.id} />}
              {source.reason && <p>{source.reason}</p>}
            </div>)}{marketWarnings.has(value.concept) && <p>{marketWarnings.get(value.concept)}</p>}</td>
          </tr>)}{missingMarket.map((item) => <tr key={item.concept}>
            <td>{name(item.concept)} <Badge>ontbrekend</Badge></td>
            <td colSpan={4}>{item.reasons.join("; ")} <a href="#bedrijfsdata">Naar Bedrijfsdata</a></td>
          </tr>)}</tbody>
        </table></div>
      </section>}
      <div className="card-note card-foot">
        <span>Getoond {shown.length} van {regular.length}</span>
        {figures.length > 0 && figures.length < regular.length && (
          <button type="button" className="link" onClick={() => setAll(!all)}>{all ? "Alleen kerncijfers" : "Alles tonen"}</button>)}
      </div>
      <div className="card-b">
        <details>
          <summary>Controles en herkomst</summary>
          <dl className="detail">
            <dt>Snapshot-ID</dt><dd><code>{snapshot.id}</code></dd>
            <dt>Catalogus</dt><dd>versie {snapshot.catalog_version}</dd>
            <dt>Vastgelegd</dt><dd>{formatDateTime(snapshot.recorded_at)}</dd>
            <dt>Bronregel</dt><dd>{rule?.version ?? `geen; dit snapshot is van vóór ${ESEF_RULE}`}</dd>
          </dl>
          {rule !== null && <>
            <h4>Controles</h4>
            {rule.checks.length === 0 ? <p className="muted">Geen controles.</p> : (
              <ul aria-label="Controles">{rule.checks.map((check) => (
                <li key={`${check.report_id}|${check.start}|${check.end}|${check.currency}`}>
                  filing {check.report_id} {formatPeriod(check.start, check.end)} ({check.currency}): <strong>{check.outcome}</strong>
                  {check.difference != null && <> · verschil {exact(check.difference)}</>}
                  {check.tolerance != null && <> · tolerantie {exact(check.tolerance)}</>}
                  {" "}— {check.reason}
                </li>
              ))}</ul>
            )}
          </>}
          <h4>Volledigheidscontrole: {snapshot.outcome}</h4>
          {STATUSES.map((status) => {
            const items = snapshot.completeness.filter((item) => item.status === status && !MARKET.includes(item.concept));
            if (items.length === 0) return null;
            return (
              <details key={status} open={status !== "beschikbaar"}>
                <summary>{status} ({items.length})</summary>
                <ul>{items.map((item) => (
                  <li key={`${item.concept}|${where(item)}`}>
                    {name(item.concept)} ({item.obligation}) {where(item)}
                    {item.value !== null && <>: {exact(item.value)}</>}
                    {item.reasons.length > 0 && <span className="muted"> — {item.reasons.join("; ")}</span>}
                  </li>
                ))}</ul>
              </details>
            );
          })}
          <h4>Bronwaarden</h4>
          <ul aria-label="Bronwaarden">{regular.map((value) => (
            <li key={`${value.concept}|${where(value)}`}>
              {name(value.concept)} {where(value)}: herkomst {value.origin}
              {value.origin === "keuze" && <> · keuze {value.choice_id}</>}
              <ul className="muted">{value.sources.map((source) => (
                <li key={`${source.source}|${source.origin}|${source.source_path}`}>
                  {SOURCE_LABEL[source.source]} {amount(source.value, value.currency)}
                  {source.on_date && ` op ${formatDate(source.on_date)}`} — {source.origin}, {source.source_path}
                </li>
              ))}</ul>
            </li>
          ))}</ul>
        </details>
        {/* Na een herlezing (ook na verwijderen elders) sluit een open blok met oude nummers. */}
        <HistoryDelete key={reread} securityId={securityId} item={{ snapshotId: snapshot.id }} title={`${title} verwijderen?`}
          onLocked={onLocked} onDeleted={(analyses) => onDeleted(snapshot.reference_date, analyses)} />
      </div>
    </article>
  );
}
