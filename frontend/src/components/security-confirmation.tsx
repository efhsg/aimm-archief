"use client";

import Link from "next/link";
import { FiscalCalendarStep } from "@/components/fiscal-calendar";
import { useEffect, useRef, useState, type FormEvent } from "react";

import { ConceptLabel, conceptName, type CoverageFacts, type PartReport, type TodoPoint } from "@/components/dossier-overview";
import { calendarPoint, type YearFacts } from "@/components/dossier-setup";
import { Badge, Loading, formatDateTime } from "@/components/ui";

import {
  errorMessage,
  getConfirmation,
  isUnauthorized,
  listDocuments,
  recordChoice,
  recordObservation,
  withdrawChoice,
  withdrawObservation,
  type ChoiceInfo,
  type Confirmation,
  type ConfirmationRow,
  type DocumentInfo,
  type FilingCheck,
  type ObservationInfo,
  type SourceValueInfo,
} from "@/lib/api-client";

// `request` is de lezing waaruit een bevestiging komt; wijkt die af van de lopende lezing,
// dan is de getoonde bevestiging oud en laadt het onderdeel opnieuw.
type State = { status: "loading" } | { status: "error"; message: string } |
  { status: "ready"; confirmation: Confirmation; request: string };

// Eén open formulier tegelijk; `key` is de regel, `target` de bronwaarde, waarneming of keuze.
type Form =
  | { kind: "observation"; key: string }
  | { kind: "choice"; key: string; target: SourceValueInfo }
  | { kind: "withdraw-observation"; key: string; target: ObservationInfo }
  | { kind: "withdraw-choice"; key: string; target: ChoiceInfo };

const SOURCE_LABEL: Record<SourceValueInfo["source"], string> = {
  esef: "ESEF", eodhd: "EODHD", document: "document",
};

// Cijfergroepering op de decimale tekst zelf: geen omzetting naar een JavaScript-getal,
// zodat geen cijfer of decimaal wegvalt.
export function groupDigits(value: string): string {
  const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(value);
  const whole = match?.[2];
  if (!match || whole === undefined) return value;
  const [, sign, , fraction] = match;
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return `${sign}${grouped}${fraction === undefined ? "" : `,${fraction}`}`;
}

function amount(value: string, currency: string | null): string {
  return currency ? `${groupDigits(value)} ${currency}` : groupDigits(value);
}

// Na een kalendercorrectie kunnen de actuele periode en behouden historie hetzelfde label
// met andere datums hebben; begin en einde houden hun sleutels en veld-ID's apart.
function rowKey(row: ConfirmationRow): string {
  const { period } = row;
  return `${row.concept}|${period ? `${period.kind}|${period.label}|${period.start}|${period.end}` : row.on_date ?? ""}`;
}

function where(row: ConfirmationRow): string {
  if (row.period) return `${row.period.kind} ${row.period.label} (${row.period.start} t/m ${row.period.end})`;
  return row.period_label ? `op ${row.on_date ?? ""} (einde ${row.period_label})` : `op ${row.on_date ?? ""}`;
}

// De leesweergave van het document op deze pagina of passage, in het dossier van het effect
// van het document.
function readerHref(observation: ObservationInfo): string {
  const query = new URLSearchParams({ document: observation.document_id, positie: String(observation.position) });
  return `/aandelen/${encodeURIComponent(observation.document_security_id)}?${query.toString()}`;
}

// De bestaande zin over volledigheid; ook Te doen in het overzicht gebruikt hem.
function completenessNote(unusable: number, total: number): string {
  return `Dat zegt niets over volledigheid: ${unusable} van ${total} combinaties hebben nog geen bruikbare waarde.`;
}

// Wat dit onderdeel aan Te doen doorgeeft: een onvolledige boekjaarkalender, combinaties
// waarvoor Evidence `attention` zet, en een ontbrekende ESEF-identifier (de
// rapportage-identiteit) volgens de API. `years` is de boekjaarkalender voor Inrichten,
// `coverage` de combinaties van boekjaren voor Dekking.
function report(confirmation: Confirmation, years: YearFacts | "failed" | undefined): PartReport {
  const calendar = years && years !== "failed" ? calendarPoint(years) : null;
  const points: TodoPoint[] = calendar ? [calendar] : [];
  points.push(...confirmation.rows.filter((row) => row.attention !== null).map((row): TodoPoint => ({
    key: `bevestiging|${rowKey(row)}`, part: "bevestiging", mono: true,
    what: `${row.concept} ${row.period_label ?? row.on_date ?? ""}`.trim(),
    concept: row.concept, periods: [row.period_label ?? row.on_date ?? ""].filter(Boolean),
    status: row.status, reason: row.attention ?? "",
  })));
  if (confirmation.missing_sources.includes("esef")) {
    points.push({ key: "gegevens|esef", part: "gegevens", mono: false, what: "Rapportage-identiteit",
      status: "ontbreekt", reason: "Geen ESEF-identifier: deze bron ontbreekt in de bevestiging." });
  }
  const total = confirmation.rows.length;
  const unusable = confirmation.rows.filter((row) => !row.usable).length;
  const attention = confirmation.rows.filter((row) => row.attention !== null).length;
  const coverage: CoverageFacts = {
    years: confirmation.calendar.filter((period) => period.kind === "boekjaar")
      .map(({ label, start, end }) => ({ label, start, end })),
    cells: confirmation.rows.flatMap((row) => row.period?.kind === "boekjaar" ? [{
      concept: row.concept, label: row.period.label, start: row.period.start, end: row.period.end,
      usable: row.usable, choiceNeeded: row.choice_needed,
    }] : []),
  };
  return { points, years, coverage, usable: { count: total - unusable, total, attention,
    note: total > 0 ? completenessNote(unusable, total) : null } };
}

function checkLine(check: FilingCheck): string {
  return `filing ${check.report_id} ${check.start} t/m ${check.end}: ${check.outcome} — ${check.reason}`;
}

// Het onderdeel Bevestiging: per begrip en periode wat de bronnen zeggen, waarneming
// vastleggen of intrekken, en kiezen met reden. Standaard alleen wat aandacht nodig heeft.
// Status, wat automatisch telt, controles, aandacht, ontbrekend, vervallen en wat te kiezen
// is komen van de API (bronregel esef-leidend-1); dit scherm rekent niets zelf.
// `identity` beschrijft de bronidentifiers van het effect; wijzigt die (rapportage-identiteit
// bevestigd), dan laadt de bevestiging opnieuw, zodat ontbrekende bronnen actueel blijven.
export function SecurityConfirmation({ securityId, identity = "", onLocked, onReport }: {
  securityId: string; identity?: string; onLocked: () => void; onReport?: (report: PartReport) => void;
}) {
  const [state, setState] = useState<State>({ status: "loading" });
  const [reload, setReload] = useState(0);
  const [filter, setFilter] = useState("aandacht");
  const [form, setForm] = useState<Form | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [years, setYears] = useState<YearFacts | "failed">();
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  const reported = useRef(onReport);
  useEffect(() => { reported.current = onReport; }, [onReport]);
  const request = `${securityId}|${identity}|${reload}`;
  const stale = state.status === "ready" && state.request !== request;
  useEffect(() => {
    if (state.status === "error") reported.current?.({ points: [], failed: true });
    if (state.status === "ready") reported.current?.({ ...report(state.confirmation, years), loading: stale });
    // Nog niets gelezen (ook na opnieuw monteren): een eerder doorgegeven stand geldt niet.
    if (state.status === "loading") reported.current?.({ points: [], loading: true });
  }, [state, years, stale]);

  useEffect(() => {
    const controller = new AbortController();
    getConfirmation(securityId, controller.signal).then(
      (confirmation) => {
        if (!controller.signal.aborted) setState({ status: "ready", confirmation, request: `${securityId}|${identity}|${reload}` });
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else setState({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [securityId, identity, reload]);

  function saved(message: string) {
    setForm(null);
    setNotice(message);
    setReload((value) => value + 1);
  }

  // De boekjaarkalender blijft in elke toestand op dezelfde plek gemonteerd, zodat een
  // mislukte herlezing van Bevestiging haar veldwaarden en regelmeldingen niet wist; zelfde
  // positie en `key` in beide takken.
  const calendarStep = <div key="boekjaarkalender" hidden={state.status !== "ready"}>
    <FiscalCalendarStep securityId={securityId} revision={identity} onLocked={onLocked}
      onSaved={() => setReload((value) => value + 1)} onYears={setYears} /></div>;
  const head = <div className="card-h"><h3>Bevestiging</h3></div>;
  if (state.status !== "ready") {
    return <section aria-label="Bevestiging" className="card">{head}<div className="card-b">
      {state.status === "loading" ? <Loading>Bevestiging laden…</Loading> : <div role="alert"><p>{state.message}</p>
        <button type="button" onClick={() => { setState({ status: "loading" }); setReload((value) => value + 1); }}>
          Opnieuw proberen</button></div>}
      {calendarStep}</div></section>;
  }
  const { confirmation } = state;
  const labels = confirmation.calendar.map((period) => period.label);
  const rows = confirmation.rows.filter((row) => {
    if (filter === "alles") return true;
    if (filter === "aandacht") return row.attention !== null;
    return filter === "keuze" ? row.choice_needed : row.period_label === filter;
  });
  const unusable = confirmation.rows.filter((row) => !row.usable).length;
  return (
    <section aria-label="Bevestiging" className="card">
      {head}
      <div className="card-b">
      {confirmation.missing_sources.map((source) => (
        <p key={source} className="muted">
          Geen {source === "esef" ? "ESEF" : "EODHD"}-identifier: deze bron ontbreekt in de bevestiging.
        </p>
      ))}
      {calendarStep}
      {confirmation.calendar.length === 0 ? null : <>
        {confirmation.gaps.length > 0 && (
          <div aria-label="Kalendertekorten">
            <p>De kalender mist perioden; bevestig beschikbare jaarvoorstellen. Overige ontbrekende invoer blijft hieronder zichtbaar:</p>
            <ul>{confirmation.gaps.map((gap) => (
              <li key={gap.reason}>{gap.reason} ({gap.concepts.map((concept) => conceptName(concept) ?? concept).join(", ")})</li>
            ))}</ul>
          </div>
        )}
        <p className="muted">
          Bronregel {confirmation.source_rule}: een eenduidige ESEF-waarde telt automatisch; EODHD is daarnaast
          informatief.{confirmation.rows.length > 0 && <> Bruikbaar in een nieuw snapshot:{" "}
          {confirmation.rows.length - unusable} van {confirmation.rows.length} combinaties ({unusable} zonder
          bruikbare waarde).</>}
        </p>
        <div className="toolbar">
          <label htmlFor={`confirmation-filter-${securityId}`}>Toon</label>
          <select id={`confirmation-filter-${securityId}`} value={filter} onChange={(event) => setFilter(event.target.value)}>
            <option value="aandacht">Aandacht nodig</option>
            <option value="alles">Alles</option>
            <option value="keuze">Keuze nodig</option>
            {labels.map((label) => <option key={label} value={label}>Periode {label}</option>)}
          </select>
          {confirmation.checks.length > 0 && (
            <details>
              <summary>ESEF-controles ({confirmation.checks.length})</summary>
              <ul>{confirmation.checks.map((check) => (
                <li key={`${check.report_id}|${check.start}|${check.end}|${check.currency}`}>{checkLine(check)}</li>
              ))}</ul>
            </details>
          )}
        </div>
        {notice && <p role="status">{notice}</p>}
        {rows.length === 0 ? (
          <p className="empty">{filter === "aandacht"
            ? `Geen aandachtspunten.${confirmation.rows.length > 0
              ? ` ${completenessNote(unusable, confirmation.rows.length)}` : ""}`
            : "Geen combinaties bij dit filter."}</p>
        ) : (
          <ul className="rows confirmation" aria-label="Combinaties">
            {rows.map((row) => (
              <ConfirmationItem key={rowKey(row)} row={row} securityId={securityId} form={form}
                onForm={(next) => { setForm(next); setNotice(null); }} onSaved={saved}
                onLocked={() => locked.current()} />
            ))}
          </ul>
        )}
      </>}
      </div>
    </section>
  );
}

function ConfirmationItem({ row, securityId, form, onForm, onSaved, onLocked }: {
  row: ConfirmationRow; securityId: string; form: Form | null; onForm: (form: Form | null) => void;
  onSaved: (message: string) => void; onLocked: () => void;
}) {
  const key = rowKey(row);
  const open = form?.key === key ? form : null;
  const documentValue = row.values.some((value) => value.source === "document");
  // De waarnemings- en correctieroute blijft ook bij leidend, bevestigd en conflict bereikbaar.
  const canObserve = row.period_label !== null && !(row.status === "één bron" && documentValue);
  const choice = row.current_choice;
  return (
    <li aria-label={`${row.concept} ${where(row)}`}>
      <p><ConceptLabel concept={row.concept} /> {where(row)}: <Badge>{row.status}</Badge>
        {row.choice_needed && <Badge>keuze nodig</Badge>}
        {row.automatic && <span className="muted"> — ESEF telt automatisch, zonder keuze</span>}
        {row.reason && <span className="muted"> — {row.reason}</span>}
        <span className="muted"> · {row.usable ? "telt in een nieuw snapshot" : "telt niet"}</span></p>
      {row.attention && <p role="note"><strong>Aandacht nodig:</strong> {row.attention}</p>}
      {row.blocked && <p className="muted">Controleblokkade: {row.blocked}</p>}
      {row.block_lifted && (
        <p className="muted">Controleblokkade opgeheven door een documentwaarde: {row.block_lifted}</p>
      )}
      {row.notice && <p className="muted">{row.notice}</p>}
      {row.checks.length > 0 && (
        <ul className="muted">{row.checks.map((check) => (
          <li key={`${check.report_id}|${check.currency}`}>Controle {checkLine(check)}</li>
        ))}</ul>
      )}
      <ul className="sources">
        {row.values.map((value) => (
          <li key={`${value.source}|${value.origin}|${value.source_path}`}>
            {SOURCE_LABEL[value.source]} <span className="mono">{amount(value.value, value.currency)}</span> —{" "}
            {value.observation ? (
              <Link href={readerHref(value.observation)} title="Openen in de leesweergave">
                {value.observation.location}</Link>
            ) : <span className="muted">{value.source_path}</span>}
            {value.observation && <span className="muted"> · {value.observation.reason}</span>}
            {value.disputed && (
              <span className="muted"> · corrigeert {SOURCE_LABEL[value.disputed.source]} {groupDigits(value.disputed.value)}</span>
            )}
            {value.choosable && (
              <button type="button" className="link" onClick={() => onForm({ kind: "choice", key, target: value })}>
                Kies deze waarde</button>
            )}
            {value.choosable && value.source === "eodhd" && (
              <span className="muted"> (telt in een snapshot alleen met een gelijke documentwaarde)</span>
            )}
            {value.choosable && value.source === "esef" && (
              <span className="muted"> (telt zonder document alleen als geen ESEF-controle faalt)</span>
            )}
            {value.observation && (
              <button type="button" className="link"
                onClick={() => onForm({ kind: "withdraw-observation", key, target: value.observation as ObservationInfo })}>
                Waarneming intrekken</button>
            )}
          </li>
        ))}
        {row.withdrawn.map((observation) => (
          <li key={observation.id} className="muted">
            Ingetrokken: document {amount(observation.value, observation.currency)} — {observation.location}
            {" "}({observation.withdrawn_at ? formatDateTime(observation.withdrawn_at) : ""}: {observation.withdrawal_reason})
          </li>
        ))}
      </ul>
      {choice && (
        <p>
          {choice.expired ? "keuze vervallen" :
            `gekozen: ${SOURCE_LABEL[choice.source]} ${amount(choice.value, choice.currency)} — ${choice.reason}`}
          <button type="button" className="link" onClick={() => onForm({ kind: "withdraw-choice", key, target: choice })}>
            Keuze intrekken</button>
        </p>
      )}
      {row.history.length > 0 && (
        <details>
          <summary>Geschiedenis ({row.history.length})</summary>
          <ul>{row.history.map((item) => (
            <li key={item.id}>
              {SOURCE_LABEL[item.source]} {amount(item.value, item.currency)} — {item.reason}
              {" "}(gekozen {formatDateTime(item.recorded_at)}
              {item.withdrawn_at && `; ingetrokken ${formatDateTime(item.withdrawn_at)}: ${item.withdrawal_reason ?? ""}`})
            </li>
          ))}</ul>
        </details>
      )}
      {canObserve && (
        <p>
          <button type="button" onClick={() => onForm({ kind: "observation", key })}>Waarneming vastleggen</button>
          {row.status === "één bron" && (
            <span className="muted"> Een waarde van alleen EODHD telt niet en is niet te kiezen; leg een documentwaarde vast.</span>
          )}
        </p>
      )}
      {open && (
        <RowForm form={open} row={row} securityId={securityId} onCancel={() => onForm(null)}
          onSaved={onSaved} onLocked={onLocked} />
      )}
    </li>
  );
}

function RowForm({ form, row, securityId, onCancel, onSaved, onLocked }: {
  form: Form; row: ConfirmationRow; securityId: string; onCancel: () => void;
  onSaved: (message: string) => void; onLocked: () => void;
}) {
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [documents, setDocuments] = useState<DocumentInfo[] | null>(null);
  const [observation, setObservation] = useState({ document: "", position: "", value: "", currency: "", corrects: "" });
  const pending = useRef<AbortController | null>(null);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  useEffect(() => () => pending.current?.abort(), []);
  useEffect(() => {
    if (form.kind !== "observation") return;
    const controller = new AbortController();
    listDocuments(securityId, controller.signal).then(
      (items) => { if (!controller.signal.aborted) setDocuments(items.filter((item) => !item.withdrawn_at)); },
      (failure: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(failure)) locked.current();
        else setError(errorMessage(failure));
      },
    );
    return () => controller.abort();
  }, [form.kind, securityId]);

  function run<T>(work: (signal: AbortSignal) => Promise<T>, done: (result: T) => string) {
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setError(null);
    work(controller.signal).then(
      (result) => { if (!controller.signal.aborted) onSaved(done(result)); },
      (failure: unknown) => {
        if (controller.signal.aborted) return;
        setBusy(false);
        if (isUnauthorized(failure)) locked.current();
        else setError(errorMessage(failure));
      },
    );
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const period = row.period_label ?? "";
    switch (form.kind) {
      case "observation": {
        const corrects = observation.corrects === "esef" || observation.corrects === "eodhd" ? observation.corrects : null;
        run((signal) => recordObservation(securityId, {
          concept: row.concept, period, value: observation.value.trim(),
          currency: row.unit === "bedrag" ? observation.currency.trim() : null,
          document_id: observation.document, position: Number(observation.position), reason, corrects,
        }, signal), (saved) => `Waarneming vastgelegd: ${row.concept} ${amount(saved.value, saved.currency)}.`);
        return;
      }
      case "choice": {
        const value = form.target;
        run((signal) => recordChoice(securityId, {
          concept: row.concept, period, source: value.source, reason,
          origin: value.origin, source_path: value.source_path, value: value.value,
        }, signal), (saved) => `Gekozen: ${SOURCE_LABEL[saved.source]} ${amount(saved.value, saved.currency)}.`);
        return;
      }
      case "withdraw-observation":
        run((signal) => withdrawObservation(securityId, form.target.id, reason, signal),
          () => "Waarneming ingetrokken.");
        return;
      case "withdraw-choice":
        run((signal) => withdrawChoice(securityId, form.target.id, reason, signal), () => "Keuze ingetrokken.");
        return;
    }
  }

  const id = `form-${rowKey(row).replace(/[^\w-]/g, "-")}`;
  const selected = documents?.find((item) => item.id === observation.document);
  const title = {
    "observation": "Waarneming vastleggen",
    "choice": `Kies ${SOURCE_LABEL[form.kind === "choice" ? form.target.source : "document"]} ${
      form.kind === "choice" ? amount(form.target.value, form.target.currency) : ""}`,
    "withdraw-observation": "Waarneming intrekken",
    "withdraw-choice": "Keuze intrekken",
  }[form.kind];
  return (
    <form className="box form-row" aria-label={title} onSubmit={submit} noValidate>
      <strong>{title}</strong>
      {form.kind === "choice" && form.target.source === "eodhd" && (
        <p className="muted">Een gekozen EODHD-waarde telt in een snapshot alleen als een documentwaarde gelijk is.</p>
      )}
      {form.kind === "choice" && form.target.source === "esef" && (
        <p className="muted">Een gekozen ESEF-waarde telt zonder document alleen als geen ESEF-controle in die
          periode faalt.</p>
      )}
      {form.kind === "observation" && <>
        <label htmlFor={`${id}-document`}>Document</label>
        <select id={`${id}-document`} value={observation.document} disabled={busy}
          onChange={(event) => setObservation({ ...observation, document: event.target.value })}>
          <option value="">{documents === null ? "Documenten laden…" : "Kies een document…"}</option>
          {documents?.map((item) => <option key={item.id} value={item.id}>{item.filename}</option>)}
        </select>
        <label htmlFor={`${id}-position`}>{selected?.media_type === "application/pdf" || !selected ? "Pagina" : "Passage"}</label>
        <input id={`${id}-position`} type="number" min={1} step={1} value={observation.position} disabled={busy}
          onChange={(event) => setObservation({ ...observation, position: event.target.value })} />
        <label htmlFor={`${id}-value`}>Waarde ({row.unit})</label>
        <input id={`${id}-value`} inputMode="decimal" value={observation.value} disabled={busy}
          onChange={(event) => setObservation({ ...observation, value: event.target.value })} />
        {row.unit === "bedrag" && <>
          <label htmlFor={`${id}-currency`}>Valuta</label>
          <input id={`${id}-currency`} maxLength={3} value={observation.currency} disabled={busy}
            onChange={(event) => setObservation({ ...observation, currency: event.target.value })} />
        </>}
        <label htmlFor={`${id}-corrects`}>Corrigeert</label>
        <select id={`${id}-corrects`} value={observation.corrects} disabled={busy}
          onChange={(event) => setObservation({ ...observation, corrects: event.target.value })}>
          <option value="">niets</option>
          <option value="esef">ESEF</option>
          <option value="eodhd">EODHD</option>
        </select>
      </>}
      <label htmlFor={`${id}-reason`}>Reden</label>
      <input id={`${id}-reason`} value={reason} disabled={busy} onChange={(event) => setReason(event.target.value)} />
      <button type="submit" disabled={busy || (form.kind === "observation" && !observation.document)}>
        {busy ? "Bezig…" : "Opslaan"}</button>
      <button type="button" disabled={busy} onClick={onCancel}>Annuleren</button>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}
