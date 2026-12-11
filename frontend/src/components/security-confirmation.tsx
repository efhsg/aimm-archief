"use client";

import Link from "next/link";
import { Fragment, useCallback, useEffect, useRef, useState, type FormEvent } from "react";

import { esefNotApplicable } from "@/components/company-data";
import {
  ConceptLabel, conceptName, figure, type CoverageFacts, type PartReport, type TodoPoint,
} from "@/components/dossier-overview";
import { openCause, slot } from "@/components/security-documents";
import { Badge, Clamp, Loading, Question, formatDate, formatDateTime, groupDigits, type Ask } from "@/components/ui";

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
  type RowWait,
  type Security,
  type SourceValueInfo,
} from "@/lib/api-client";

// `request` is de lezing waaruit een bevestiging komt; wijkt die af van de lopende lezing,
// dan is de getoonde bevestiging oud en laadt het onderdeel opnieuw.
type Loaded = { confirmation: Confirmation; request: string };

// Hooguit één open blok, direct onder zijn regel; `key` is de regel, `target` de waarneming of
// keuze die wordt ingetrokken. `details` toont alleen de toelichting van de regel.
type Form =
  | { kind: "choice"; key: string }
  | { kind: "observation"; key: string }
  | { kind: "details"; key: string }
  | { kind: "withdraw-observation"; key: string; target: ObservationInfo }
  | { kind: "withdraw-choice"; key: string; target: ChoiceInfo };

// De invoer van het open blok. Zij staat bij de bevestiging, niet in het blok, zodat het blok
// naar de andere tabel kan verhuizen als een herlezing de verplichting van zijn regel wijzigt.
// `picked` is de gekozen bronwaarde op haar identiteit, niet op haar plaats: een herlezing kan
// waarden toevoegen of weghalen, en dan mag de keuze niet naar een andere waarde verschuiven.
// Een lopende of mislukte opslag van de opening `opened`. Zij staat bij de bevestiging, zodat
// een blok dat tijdens het opslaan naar de andere tabel verhuist, het verzoek niet afbreekt en
// geen tweede opslag toelaat: de server kan de eerste al hebben verwerkt.
type Saving = { opened: number; busy: boolean; error: string | null };
type Run = <T>(work: (signal: AbortSignal) => Promise<T>, done: (result: T) => string) => void;

type Draft = {
  reason: string; picked: string | null;
  observation: { document: string; position: string; value: string; currency: string; corrects: string; published: string };
};
const EMPTY_DRAFT: Draft = {
  reason: "", picked: null, observation: { document: "", position: "", value: "", currency: "", corrects: "", published: "" },
};

const SOURCE_LABEL: Record<SourceValueInfo["source"], string> = {
  esef: "ESEF", sec: "SEC", eodhd: "EODHD", document: "document",
};

// De bronnen als kolommen van de tabel, in deze volgorde.
const CONFIRMATION_GROUPS = [
  { id: "needed", required: true, title: "Nodig voor fundamentele analyse", label: "Nodig" },
  { id: "additional", required: false, title: "Aanvullende gegevens", label: "Aanvullend" },
] as const;
type GroupId = typeof CONFIRMATION_GROUPS[number]["id"];

const SOURCES = ["esef", "sec", "eodhd", "document"] as const;
const COLUMN: Record<SourceValueInfo["source"], string> = { ...SOURCE_LABEL, document: "Document" };

// De actie van een regel zonder open blok.
const ACTION = { choice: "Kiezen", observation: "Waarneming vastleggen", details: "Toelichting" } as const;
// De tekst bij een afgeleide nul: geen bron meldt haar, het jaar en de andere kwartalen bewijzen haar.
const DERIVED_ZERO = "0 — niet gemeld; volgt uit het jaar en de andere kwartalen";

// Een bedrag zoals de tabel het toont (`figure`): zonder eenheid als de kaart één eenheid
// voor alle getoonde bedragen in de kop zet (`unit`), anders met de eigen eenheid.
type Show = (value: { value: string; currency: string | null }) => string;

function display(unit: string | null): Show {
  return (value) => {
    const shown = figure(value);
    return unit !== null || !shown.unit ? shown.text : `${shown.text} ${shown.unit}`;
  };
}

// De waarde van een tekstbegrip is het aantal citaten.
function citations(value: string): string {
  return Number(value) === 1 ? "1 citaat" : `${Number(value)} citaten`;
}

function amount(value: string, currency: string | null): string {
  return currency ? `${groupDigits(value)} ${currency}` : groupDigits(value);
}

// Een keuze uit een oudere ESEF-selectie kan hetzelfde label met andere datums hebben als het
// actuele boekjaar; begin en einde houden hun sleutels en veld-ID's apart.
function rowKey(row: ConfirmationRow): string {
  const { period } = row;
  return `${row.concept}|${period ? `${period.kind}|${period.label}|${period.start}|${period.end}` : row.on_date ?? ""}`;
}

// De toegankelijke naam van een regel; de zichtbare tekst gebruikt `when`.
function where(row: ConfirmationRow): string {
  if (row.period) return `${row.period.kind} ${row.period.label} (${row.period.start} t/m ${row.period.end})`;
  return row.period_label ? `op ${row.on_date ?? ""} (einde ${row.period_label})` : `op ${row.on_date ?? ""}`;
}

// Het boekjaar (of de periode of datum) achter de begripsnaam, in gewone notatie.
function when(row: ConfirmationRow): string {
  const { period } = row;
  if (period) return period.kind === "boekjaar" ? period.label : `${period.kind} ${period.label}`;
  return row.on_date ? `op ${formatDate(row.on_date)}` : "";
}

// Een bronwaarde met wat de keuze vastlegt (bron, herkomst, pad en waarde): verandert een
// daarvan na een herlezing, dan is de getoonde keuze vervallen in plaats van verschoven.
function valueKey(value: SourceValueInfo): string {
  return `${value.source}|${value.origin}|${value.source_path}|${value.value}|${value.currency ?? ""}`;
}

// De leesweergave van het document op deze pagina of passage, in het dossier van het effect
// van het document.
function readerHref(observation: Pick<ObservationInfo, "document_id" | "position">, securityId: string): string {
  const query = new URLSearchParams({ document: observation.document_id, positie: String(observation.position) });
  return `/aandelen/${encodeURIComponent(securityId)}?${query.toString()}`;
}

// De vindplaats van een documentwaarde (documentketen 2b): een link naar de positie waar haar
// bewaarde tekst nu staat, of zonder vindplaats 'citaat ontbreekt' zonder link (design.md).
function Vindplaats({ observation, securityId }: { observation: ObservationInfo; securityId: string }) {
  const found = observation.found_position;
  if (found == null) return <span className="muted">citaat ontbreekt</span>;
  const where = observation.media_type === "application/pdf" ? "p." : "passage";
  return <Link href={readerHref({ document_id: observation.document_id, position: found }, securityId)}
    title="Openen in de leesweergave">{`${observation.filename} ${where} ${found}`}</Link>;
}

// Een tekstbegrip (documentketen 4a, design.md): elk citaat van het document dat telt ingeklapt
// tot drie regels met de vindplaats eronder; die van een ouder document ingeklapt als 'ouder
// document'; zonder citaat 'ontbreekt' met de reden.
function Quotes({ row, securityId }: { row: ConfirmationRow; securityId: string }) {
  const [counted, ...older] = row.values.flatMap((value) => value.observation ? [value.observation] : []);
  if (!counted) return <span className="muted">ontbreekt{row.reason ? ` — ${row.reason}` : ""}</span>;
  return <>
    <QuoteList observation={counted} securityId={securityId} />
    {older.length > 0 && <details>
      <summary>ouder document</summary>
      {older.map((observation) => <QuoteList key={observation.id} observation={observation} securityId={securityId} />)}
    </details>}
  </>;
}

// De citaten van één waarneming; één citaat linkt naar waar zijn tekst nu staat (`Vindplaats`),
// meer citaten elk naar hun eigen pagina of passage.
function QuoteList({ observation, securityId }: { observation: ObservationInfo; securityId: string }) {
  const cells = observation.figure?.cells ?? [];
  const where = observation.media_type === "application/pdf" ? "p." : "passage";
  if (cells.length < 2) return <div>
    <Clamp lines={3} label="Volledig">{observation.quote ?? ""}</Clamp>
    <Vindplaats observation={observation} securityId={securityId} />
  </div>;
  return <>{cells.map((cell) => <div key={`${cell.position}|${cell.line}`}>
    <Clamp lines={3} label="Volledig">{cell.line}</Clamp>
    <Link href={readerHref({ document_id: observation.document_id, position: cell.position }, securityId)}
      title="Openen in de leesweergave">{`${observation.filename} ${where} ${cell.position}`}</Link>
  </div>)}</>;
}

// Het document van een wacht zoals Documenten het noemt: soort en periode, of de bestandsnaam.
function waitDocument(wait: RowWait): string {
  const label = wait.document_label ?? "";
  return wait.source_type && slot(label) ? `${wait.source_type} ${label}` : label;
}

// De korte regel in de Begripcel bij een begrip zonder documentwaarde (design.md).
function waitLine(wait: RowWait): string {
  switch (wait.kind) {
    case "ontbreekt": return `Wacht op jaarverslag ${wait.label}`;
    case "afgewezen": return `Afgewezen in ${waitDocument(wait)}`;
    case "lezen": return `Wacht op cijfers uit ${waitDocument(wait)}`;
    case "geen_waarde": return `Geen waarde in ${waitDocument(wait)}`;
    case "niet_gezocht": return `Jaarverslag ${wait.label} nog niet gezocht`;
  }
}

function capitalized(value: string): string {
  return value.charAt(0).toUpperCase() + value.slice(1);
}

// Waarom het begrip wacht, in één zin met één link: naar Documenten of naar de pagina. Alleen een
// positie die de dossierroute opent (een geheel getal vanaf 1) wordt een paginalink.
function WaitNote({ wait, securityId }: { wait: RowWait; securityId: string }) {
  const document = waitDocument(wait);
  const page = wait.kind === "afgewezen" && wait.document_id !== null && wait.position !== null
    && Number.isInteger(wait.position) && wait.position >= 1
    ? { document_id: wait.document_id, position: wait.position } : null;
  const sentence = {
    ontbreekt: `Wacht op jaarverslag ${wait.label}: ${openCause({ candidate: wait.candidate })}.`,
    afgewezen: `Gevonden in ${document}${page ? `, p. ${page.position}` : ""}, maar afgewezen: ${wait.reason ?? "onbekende reden"}.`,
    lezen: `${capitalized(document)}: ${wait.reason ?? "nog niet gelezen"}.`,
    geen_waarde: `${capitalized(document)} gelezen${wait.read_at ? ` op ${formatDateTime(wait.read_at)}` : ""}; geen waarde voor dit begrip.`,
    niet_gezocht: `Nog geen document voor ${wait.label} gezocht.`,
  }[wait.kind];
  return <p className="muted">{sentence}{" "}
    {page ? <Link href={readerHref(page, securityId)}>Pagina {page.position} openen</Link>
      : <a href="#documenten">Naar Documenten</a>}</p>;
}

// Wat dit onderdeel aan Te doen doorgeeft: combinaties waarvoor Evidence `attention` zet, en
// een ontbrekende ESEF-identifier (de rapportage-identiteit) volgens de API. `coverage` zijn
// de combinaties van boekjaren voor Dekking.
function report(confirmation: Confirmation): PartReport {
  const points: TodoPoint[] = [];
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
  const count = confirmation.rows.filter((row) => row.usable).length;
  const attention = confirmation.rows.filter((row) => row.attention !== null).length;
  const coverage: CoverageFacts = {
    years: confirmation.calendar.filter((period) => period.kind === "boekjaar")
      .map(({ label, start, end }) => ({ label, start, end })),
    cells: confirmation.rows.flatMap((row) => row.period?.kind === "boekjaar" ? [{
      concept: row.concept, label: row.period.label, start: row.period.start, end: row.period.end,
      usable: row.usable, choiceNeeded: row.choice_needed,
    }] : []),
  };
  return { points, coverage, usable: { count, total, attention }, modelScope: confirmation.model_scope_reason ?? null };
}

function checkLine(check: FilingCheck): string {
  return `filing ${check.report_id} ${check.start} t/m ${check.end}: ${check.outcome} — ${check.reason}`;
}

// Het onderdeel Bevestiging: per groep een tabel met per begrip de status, de waarde van
// elke bron en of de combinatie telt in een nieuw snapshot. Kiezen, waarneming vastleggen en
// intrekken openen een blok direct onder de regel; er staat er hooguit één open, en
// onopgeslagen invoer vraagt eerst bevestiging. Status, wat automatisch telt, controles,
// aandacht, ontbrekend, vervallen en wat te kiezen is komen van de API (bronregel
// esef-leidend-4); dit scherm rekent niets zelf.
// `identity` beschrijft de bronidentifiers van het effect; wijzigt die (rapportage-identiteit
// bevestigd), dan laadt de bevestiging opnieuw, zodat ontbrekende bronnen actueel blijven.
// `withdraw` (een keuzelabel bij Verwijderen van een document) opent het blok Keuze intrekken
// van precies die keuze, ook als zij in Geschiedenis staat; `seq` telt de klikken.
// `visit` telt terugkeren naar Bevestiging: de wachtredenen kunnen intussen op Documenten
// veranderd zijn, dus de bevestiging wordt dan opnieuw gelezen.
// Zolang een cijferrun van dit aandeel loopt, kijkt Bevestiging zo vaak of ze klaar is.
const FIGURE_POLL_MS = 3_000;

export function SecurityConfirmation({ security, identity = "", visit = 0, withdraw = null, onLocked, onReport }: {
  security: Security; identity?: string; visit?: number; withdraw?: { id: string; seq: number } | null;
  onLocked: () => void; onReport?: (report: PartReport) => void;
}) {
  const securityId = security.id;
  // De laatst gelezen bevestiging blijft staan als een herlezing mislukt (`failure`), zodat
  // een open blok en zijn onopgeslagen invoer niet verdwijnen.
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [reload, setReload] = useState(0);
  // Zonder eigen filter toont elke groep het nieuwste boekjaar.
  const [filters, setFilters] = useState<Partial<Record<GroupId, string>>>({});
  const [form, setForm] = useState<Form | null>(null);
  // Alleen de context van een geopend blok bewaren als zijn combinatie uit de API verdwijnt.
  // Actuele bronwaarden en uitkomsten blijven altijd uit de nieuwste bevestiging komen.
  const [formRow, setFormRow] = useState<ConfirmationRow | null>(null);
  const [dirty, setDirty] = useState(false);
  const [draft, setDraft] = useState<Draft>(EMPTY_DRAFT);
  // Elke opening van een blok is de sleutel van het blok: ook hetzelfde blok opnieuw openen
  // (na Verwerpen) begint leeg, zodat getoonde invoer nooit als opgeslagen geldt.
  const [opened, setOpened] = useState(0);
  const openedNow = useRef(opened);
  useEffect(() => { openedNow.current = opened; }, [opened]);
  const [saving, setSaving] = useState<Saving | null>(null);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  const [ask, setAsk] = useState<Ask | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  const reported = useRef(onReport);
  useEffect(() => { reported.current = onReport; }, [onReport]);
  // Opnieuw proberen laat een getoonde bevestiging staan tot de nieuwe lezing er is.
  const retryRead = useCallback(() => {
    setFailure(null);
    setReload((value) => value + 1);
  }, []);
  const request = `${securityId}|${identity}|${reload}|${visit}`;
  const stale = loaded !== null && loaded.request !== request;
  useEffect(() => {
    const previous = loaded ? report(loaded.confirmation) : null;
    if (failure !== null) reported.current?.({
      points: [], failed: true, coverage: previous?.coverage,
      coverageError: { message: failure, onRetry: retryRead },
    });
    else if (previous !== null) reported.current?.({ ...previous, loading: stale });
    // Nog niets gelezen (ook na opnieuw monteren): een eerder doorgegeven stand geldt niet.
    else reported.current?.({ points: [], loading: true });
  }, [loaded, failure, stale, retryRead]);

  useEffect(() => {
    const controller = new AbortController();
    getConfirmation(securityId, controller.signal).then(
      (confirmation) => {
        if (controller.signal.aborted) return;
        setLoaded({ confirmation, request: `${securityId}|${identity}|${reload}|${visit}` });
        setFailure(null);
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else setFailure(errorMessage(error));
      },
    );
    return () => controller.abort();
  }, [securityId, identity, reload, visit]);

  // Zolang een cijferrun van dit aandeel loopt, ververst Bevestiging zichzelf (zoals Documenten):
  // eindigt een run, dan volgt een nieuwe lezing, zodat haar documentwaarde verschijnt.
  const busyRuns = useRef("");
  const [runTick, setRunTick] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    listDocuments(securityId, controller.signal).then(
      (documents) => {
        if (controller.signal.aborted) return;
        const busy = documents.flatMap((item) => item.figures?.status === "bezig" ? [item.figures.id] : []).join("|");
        if (busyRuns.current && busy !== busyRuns.current) setReload((value) => value + 1);
        busyRuns.current = busy;
        if (busy) timer = setTimeout(() => setRunTick((value) => value + 1), FIGURE_POLL_MS);
      },
      (error: unknown) => {
        if (!controller.signal.aborted && isUnauthorized(error)) locked.current();
      },
    );
    return () => { controller.abort(); clearTimeout(timer); };
  }, [securityId, visit, runTick]);

  // Sluiten of herladen van het browsertabblad met onopgeslagen invoer: de waarschuwing van de browser.
  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = ""; };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  // Een handeling die het open blok sluit of vervangt: bij onopgeslagen invoer eerst de vraag.
  // Tijdens de opslag van het open blok geen Verwerpen: de server kan de invoer nog vastleggen.
  function guard(action: () => void) {
    if (saving?.busy && saving.opened === opened) {
      setAsk({
        label: "Opslag loopt",
        text: "Dit blok wordt opgeslagen. Wacht tot de opslag klaar is; daarna sluit het blok vanzelf.",
        cancel: "Blijven",
      });
      return;
    }
    if (!dirty) { action(); return; }
    setAsk({
      label: "Niet opgeslagen invoer",
      text: "Dit blok heeft invoer die niet is opgeslagen. Blijven behoudt de invoer; verwerpen gooit haar weg.",
      // Verwerpen sluit het blok, zodat de invoer echt weg is: een blok dat open blijft, houdt
      // zijn invoer zonder dat die nog als onopgeslagen geldt.
      confirm: "Verwerpen", cancel: "Blijven", onConfirm: () => { setForm(null); setDirty(false); action(); },
    });
  }

  function show(next: Form | null) {
    guard(() => {
      setForm(next);
      setDraft(EMPTY_DRAFT);
      setFormRow(next ? loaded?.confirmation.rows.find((row) => rowKey(row) === next.key) ?? null : null);
      setOpened((value) => value + 1);
      setNotice(null);
    });
  }

  // Een nieuwe vraag om een keuze in te trekken, zodra de bevestiging er is.
  const [withdrawn, setWithdrawn] = useState(0);
  if (withdraw && loaded && withdraw.seq !== withdrawn) {
    setWithdrawn(withdraw.seq);
    const row = loaded.confirmation.rows.find((item) =>
      [item.current_choice, ...item.history].some((choice) => choice?.id === withdraw.id));
    const target = row && [row.current_choice, ...row.history].find((choice) => choice?.id === withdraw.id);
    // Het open blok blijft in beeld, ook als zijn regel buiten Toon valt.
    if (row && target && !target.withdrawn_at) {
      show({ kind: "withdraw-choice", key: rowKey(row), target });
    } else {
      setNotice("Deze keuze staat niet meer open in Bevestiging; zij is al ingetrokken of bestaat niet meer.");
    }
  }

  function saved(message: string) {
    setForm(null);
    setDirty(false);
    setNotice(message);
    setReload((value) => value + 1);
  }

  // Eén opslag tegelijk; alleen het verlaten van Bevestiging breekt haar af. Is intussen een
  // ander blok geopend, dan blijft dat open en meldt de statusregel de uitkomst.
  const run: Run = (work, done) => {
    if (pending.current) return;
    const at = opened;
    const controller = new AbortController();
    pending.current = controller;
    setSaving({ opened: at, busy: true, error: null });
    work(controller.signal).then(
      (result) => {
        if (controller.signal.aborted) return;
        pending.current = null;
        setSaving(null);
        if (openedNow.current === at) saved(done(result));
        else { setNotice(done(result)); setReload((value) => value + 1); }
      },
      (failure: unknown) => {
        if (controller.signal.aborted) return;
        pending.current = null;
        if (isUnauthorized(failure)) { setSaving(null); locked.current(); }
        else setSaving({ opened: at, busy: false, error: errorMessage(failure) });
      },
    );
  };

  const failed = failure !== null && <div role="alert"><p>{failure}</p>
    <button type="button" onClick={retryRead}>Opnieuw proberen</button></div>;
  if (loaded === null) {
    return <section aria-label="Bevestiging" className="card">
      <div className="card-h"><h3>Bevestiging</h3></div><div className="card-b">
      {failed || <Loading>Bevestiging laden…</Loading>}</div></section>;
  }
  const { confirmation } = loaded;
  const missingSources = confirmation.missing_sources.filter((source) => source !== "esef" || !esefNotApplicable(security));
  // De boekjaren, nieuwste eerst; Toon kiest standaard het nieuwste.
  const fiscalYears = confirmation.calendar.filter((period) => period.kind === "boekjaar")
    .sort((a, b) => b.end.localeCompare(a.end));
  const options = fiscalYears.length === 0 ? ["alles", "aandacht"]
    : [...fiscalYears.map((period) => `jaar|${period.label}`), "aandacht", "alles"];
  const currentKeys = new Set(confirmation.rows.map(rowKey));
  const activeRow = form ? confirmation.rows.find((row) => rowKey(row) === form.key) ?? formRow : null;
  // Zonder verplichte regel (buiten de modelvorm) staat alles onder Aanvullende gegevens.
  const groups = CONFIRMATION_GROUPS.filter((group) => !group.required
    || confirmation.rows.some((row) => row.required)).map((group) => {
    const filter = filters[group.id];
    const shown = filter && options.includes(filter) ? filter : options[0] ?? "aandacht";
    const rows = confirmation.rows.filter((row) => row.required === group.required);
    // De actuele indeling van de API; een open blok verhuist mee en houdt zijn invoer (`draft`).
    const visible = rows.filter((row) => {
      if (shown === "alles") return true;
      // Ook een regel die alleen een wachtreden heeft (`wait`): die zegt waarom het begrip wacht.
      if (shown === "aandacht") return row.attention !== null || row.wait !== null;
      // Een tekstbegrip staat op de peildatum, niet in een boekjaar: elk boekjaar toont het.
      if (row.unit === "tekst") return true;
      // Een boekjaar toont zijn stromen en de standen op zijn einddatum (`period_label`).
      if (row.period) return row.period.kind === "boekjaar" && `jaar|${row.period.label}` === shown;
      return row.on_date !== null && row.period_label !== null && `jaar|${row.period_label}` === shown;
    });
    const visibleKeys = new Set(visible.map(rowKey));
    // Het open blok blijft onder zijn sleutel gemonteerd als de regel buiten Toon valt.
    const items = activeRow && activeRow.required === group.required && !visibleKeys.has(rowKey(activeRow))
      ? [...visible, activeRow] : visible;
    const usable = rows.filter((row) => row.usable).length;
    return { ...group, shown, items, visibleKeys, count: `${group.label}: ${usable} van ${rows.length} tellen` };
  });
  const hasSec = confirmation.rows.some((row) => row.values.some((value) => value.source === "sec"));
  const columns = SOURCES.filter((source) => source !== "sec" || hasSec);
  const units = new Set(groups.flatMap(({ items }) => items)
    .filter((row) => currentKeys.has(rowKey(row)) && row.unit !== "tekst")
    .flatMap((row) => row.values.map((value) => figure(value).unit)));
  const unit = units.size === 1 ? [...units][0] ?? null : null;
  const oldest = fiscalYears.at(-1)?.label;
  const newest = fiscalYears[0]?.label;
  const sources = ["ESEF", "EODHD"].filter((source) =>
    fiscalYears.some((year) => year.source.startsWith(`${source}:`))
  ).join(" en ");
  const confirmed = fiscalYears.length === 0 ? "Geen boekjaren" : fiscalYears.length === 1
    ? `Boekjaar ${newest ?? ""} uit ${sources}` : `Boekjaren ${oldest ?? ""}–${newest ?? ""} uit ${sources}`;
  const counted = groups.map((group) => group.count).join(" · ");
  return (
    <section aria-label="Bevestiging" className="card confirmation">
      <div className="card-h"><h3>Bevestiging</h3>{unit && <span className="muted card-unit">{unit}</span>}</div>
      <div className="card-b">
      {failed}
      {missingSources.map((source) => (
        <p key={source} className="muted">
          Geen {source === "esef" ? "ESEF" : "EODHD"}-identifier: deze bron ontbreekt in de bevestiging.
        </p>
      ))}
      {confirmation.gaps.length > 0 && (
        <div aria-label="Tekorten aan boekjaren">
          <p>ESEF en EODHD leveren samen te weinig afgesloten boekjaren.</p>
          <ul>{confirmation.gaps.map((gap) => (
            <li key={gap.reason}>{gap.reason} ({gap.concepts.map((concept) => conceptName(concept) ?? concept).join(", ")})</li>
          ))}</ul>
        </div>
      )}
      </div>
      <>
        <div className="confirmation-bar">
          {(confirmed || counted) && <p className="muted toolbar-text">{[confirmed, counted].filter(Boolean).join(" · ")}</p>}
          {confirmation.checks.length > 0 && (
            <details>
              <summary>ESEF-controles ({confirmation.checks.length})</summary>
              <ul>{confirmation.checks.map((check) => (
                <li key={`${check.report_id}|${check.start}|${check.end}|${check.currency}`}>{checkLine(check)}</li>
              ))}</ul>
            </details>
          )}
        </div>
        {confirmation.model_scope_reason && <p role="note">{confirmation.model_scope_reason} Geen waarde is
          verplicht; ontbrekende posten zijn geen open punt.</p>}
        {notice && <p role="status" className="card-status">{notice}</p>}
        {groups.map(({ id, title, shown, items, visibleKeys }) => {
          const titleId = `confirmation-${securityId}-${id}`;
          const filterId = `${titleId}-filter`;
          return <Fragment key={id}>
            <div className="card-h"><h4 id={titleId}>{title}</h4></div>
            <div className="confirmation-bar">
              <label htmlFor={filterId}>Toon</label>
              <select id={filterId} value={shown}
                onChange={(event) => { const value = event.target.value; guard(() => setFilters((previous) => ({ ...previous, [id]: value }))); }}>
                {fiscalYears.map((period) => (
                  <option key={period.label} value={`jaar|${period.label}`}>Boekjaar {period.label}</option>
                ))}
                <option value="aandacht">Aandacht nodig</option>
                <option value="alles">Alles</option>
              </select>
            </div>
            {visibleKeys.size === 0 && <div className="card-b"><p className="empty">{shown === "aandacht"
              ? "Geen aandachtspunten." : "Geen combinaties bij dit filter."}</p></div>}
            <div className="table-box">
              <table className="table table-stack confirmation-table" aria-labelledby={titleId}>
                <thead><tr>
                  <th scope="col">Begrip</th><th scope="col">Status</th>
                  {columns.map((source) => <th key={source} scope="col" className="num">{COLUMN[source]}</th>)}
                  <th scope="col">In snapshot</th><th scope="col"><span className="visually-hidden">Actie</span></th>
                </tr></thead>
                <tbody>
                  {items.map((row) => (
                    <ConfirmationItem key={rowKey(row)} row={row} columns={columns} securityId={securityId} form={form} opened={opened}
                      draft={draft} onDraft={setDraft} saving={saving && (saving.busy || saving.opened === opened) ? saving : null} onRun={run}
                      visible={visibleKeys.has(rowKey(row))} current={currentKeys.has(rowKey(row))}
                      show={display(unit)} withYear={!shown.startsWith("jaar|") || !row.period} onForm={(next) => {
                        if (next && !filters[id]) setFilters((previous) => ({ ...previous, [id]: shown }));
                        show(next);
                      }}
                      onCancel={() => { setForm(null); setDirty(false); }} onDirty={setDirty}
                      onLocked={() => locked.current()} />
                  ))}
                </tbody>
              </table>
            </div>
          </Fragment>;
        })}
        <p className="card-note">Een eenduidige ESEF-waarde telt automatisch; bij een herpresentatie telt de filing over de laatste verslagperiode. EODHD is daarnaast informatief; zonder ESEF en document telt een EODHD-jaarwaarde automatisch. EODHD-kwartalen van een afgesloten boekjaar tellen automatisch als ze binnen de afronding optellen tot de getelde ESEF- of documentwaarde van het jaar; die jaarsom bewijst het totaal, niet elk kwartaal.
          {hasSec && " Een SEC-jaarwaarde zonder andere bron telt automatisch."}</p>
      </>
      {ask && <Question ask={ask} onClose={() => setAsk(null)} />}
    </section>
  );
}

type ItemProps = {
  row: ConfirmationRow; securityId: string; form: Form | null; opened: number; show: Show; withYear: boolean;
  columns: readonly SourceValueInfo["source"][];
  visible: boolean; current: boolean; draft: Draft; onDraft: (draft: Draft) => void;
  saving: Saving | null; onRun: Run;
  onForm: (form: Form | null) => void; onCancel: () => void; onDirty: (dirty: boolean) => void;
  onLocked: () => void;
};

// Eén regel van de tabel, met zijn blok eronder als dat open staat. Op een telefoon is de
// regel een blok: begrip en status, de bronwaarden onder elkaar, telt en de actie.
function ConfirmationItem({ row, columns, form, opened, show, withYear, visible, current, onForm, ...rest }: ItemProps) {
  const key = rowKey(row);
  const open = form?.key === key ? form : null;
  const documentValue = row.values.some((value) => value.source === "document");
  // De waarnemings- en correctieroute blijft ook bij leidend, bevestigd en conflict bereikbaar.
  const canObserve = (row.unit === "fractie" || row.unit === "verhouding" || row.period_label !== null)
    && !(row.status === "één bron" && documentValue);
  const primary = row.choice_needed ? "choice" : canObserve ? "observation" : "details";
  // Alleen een regel met werk krijgt een knop; elke andere een rustige tekstlink.
  const work = row.status === "ontbrekend" || row.choice_needed || row.attention !== null;
  const status = row.choice_needed ? "keuze nodig" : row.status;
  const block = `blok-${key.replace(/[^\w-]/g, "-")}`;
  const values = columns.flatMap((source) => row.values.filter((value) => value.source === source)
    .map((value) => `${COLUMN[source]} ${show(value)}`));
  // Een afgeleide waarde heeft geen eigen bronwaarde: een nul (esef-leidend-4) meldt geen bron,
  // een afgeleide bruto schuld toont haar waarde met beide bronwaarden en de formule.
  const derived = row.status !== "afgeleid" ? null : row.derived_value === null ? DERIVED_ZERO
    : `${show({ value: row.derived_value, currency: row.derived_currency })} — ${row.notice ?? "afgeleid"}`;
  return <>
    <tr hidden={!visible} aria-label={`${row.concept} ${where(row)}`}>
      <td>
        <ConceptLabel concept={row.concept} />{withYear && when(row) && <span> {when(row)}</span>}
        {row.wait && <span className="cell-sub">{waitLine(row.wait)}</span>}
        <span className="phone-only phone-badge"> <Badge>{status}</Badge></span>
      </td>
      <td className="phone-hide"><Badge>{status}</Badge></td>
      {row.unit === "tekst" ? <td colSpan={columns.length}><Quotes row={row} securityId={rest.securityId} /></td> : <>
        {derived !== null ? <td colSpan={columns.length} className="phone-hide">{derived}</td> : columns.map((source) => {
          const shown = row.values.filter((value) => value.source === source).map(show);
          return <td key={source} className="num phone-hide" data-label={COLUMN[source]}>
            {shown.length === 0 ? "—" : shown.join(" / ")}</td>;
        })}
        <td className="phone-only mono">
          {derived ?? (values.length === 0 ? "Geen bron levert een waarde" : values.join(" · "))}</td>
      </>}
      <td className="counts">
        <span className="phone-hide">{row.usable ? "telt" : "telt niet"}</span>
        <span className="phone-only">{row.usable ? "telt in een nieuw snapshot" : "telt niet in een nieuw snapshot"}</span>
      </td>
      <td className="stack-action">
        <button type="button" className={open || work ? "btn-sm" : "link link-quiet"} aria-expanded={open !== null}
          aria-controls={open ? block : undefined} onClick={() => onForm(open ? null : { kind: primary, key })}>
          {open ? "Sluiten" : ACTION[primary]}</button>
      </td>
    </tr>
    {open && (
      <tr className="row-block"><td colSpan={columns.length + 4} id={block}>
        {!visible && <p role="note">Open blok voor <ConceptLabel concept={row.concept} /> {when(row)}.
          {current ? " Deze regel valt buiten Toon." : " Deze combinatie staat niet meer in de actuele bevestiging. Opslaan kan zodra zij terugkomt."}
          {" "}De invoer blijft bewaard.{" "}
          <button type="button" className="link" onClick={() => onForm(null)}>Sluiten</button></p>}
        <RowBlock key={opened} form={open} row={row} show={show} canObserve={canObserve}
          current={current} onForm={onForm} {...rest} />
      </td></tr>
    )}
  </>;
}

function RowBlock({ form, row, securityId, show, canObserve, current, draft, onDraft, saving, onRun: run, onForm, onCancel, onDirty, onLocked }: {
  form: Form; row: ConfirmationRow; securityId: string; show: Show; canObserve: boolean;
  current: boolean; draft: Draft; onDraft: (draft: Draft) => void; saving: Saving | null; onRun: Run;
  onForm: (form: Form | null) => void; onCancel: () => void; onDirty: (dirty: boolean) => void;
  onLocked: () => void;
}) {
  const { reason, picked, observation } = draft;
  const setReason = (value: string) => onDraft({ ...draft, reason: value });
  const setPicked = (value: string) => onDraft({ ...draft, picked: value });
  const setObservation = (value: Draft["observation"]) => onDraft({ ...draft, observation: value });
  const busy = saving?.busy ?? false;
  const [loadError, setLoadError] = useState<string | null>(null);
  const error = saving?.error ?? loadError;
  const [documents, setDocuments] = useState<DocumentInfo[] | null>(null);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  const changed = reason !== "" || picked !== null || Object.values(observation).some((value) => value !== "");
  const dirty = useRef(onDirty);
  useEffect(() => { dirty.current = onDirty; }, [onDirty]);
  useEffect(() => { dirty.current(changed); }, [changed]);
  // Alleen sluiten, opslaan, annuleren of expliciet verwerpen verwijdert het blok.
  useEffect(() => () => dirty.current(false), []);
  useEffect(() => {
    if (form.kind !== "observation") return;
    const controller = new AbortController();
    listDocuments(securityId, controller.signal).then(
      (items) => { if (!controller.signal.aborted) setDocuments(items.filter((item) => !item.withdrawn_at)); },
      (failure: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(failure)) locked.current();
        else setLoadError(errorMessage(failure));
      },
    );
    return () => controller.abort();
  }, [form.kind, securityId]);

  const choosable = current ? row.values.filter((value) => value.choosable) : [];
  const target = choosable.find((value) => valueKey(value) === picked);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || !current) return;
    const period = row.unit === "fractie" || row.unit === "verhouding"
      ? observation.published : row.period_label ?? "";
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
        if (!target) return;
        run((signal) => recordChoice(securityId, {
          concept: row.concept, period, source: target.source, reason,
          origin: target.origin, source_path: target.source_path, value: target.value,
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
      case "details":
        return;
    }
  }

  const id = `form-${rowKey(row).replace(/[^\w-]/g, "-")}`;
  const selected = documents?.find((item) => item.id === observation.document);
  const title = {
    "choice": `Welke waarde telt voor ${conceptName(row.concept) ?? row.concept} ${when(row)}?`,
    "observation": "Waarneming vastleggen",
    "withdraw-observation": "Waarneming intrekken",
    "withdraw-choice": "Keuze intrekken",
    "details": "Toelichting",
  }[form.kind];
  return (
    <div className="box row-box">
      {form.kind === "details" ? <p><strong>{title}</strong></p> : (
        <form className="row-form" aria-label={title} onSubmit={submit} noValidate>
          <p><strong>{title}</strong></p>
          {form.kind === "choice" && <>
            <fieldset className="choice-options">
              <legend className="visually-hidden">{title}</legend>
              {choosable.length === 0 && <p className="muted">Geen waarde is te kiezen.</p>}
              {choosable.map((value) => (
                <label key={valueKey(value)}>
                  <input type="radio" name={`${id}-bron`} checked={picked === valueKey(value)} disabled={busy}
                    onChange={() => setPicked(valueKey(value))} />
                  <span>{COLUMN[value.source]} <span className="mono">{show(value)}</span> ·{" "}
                    {value.observation ? <Vindplaats observation={value.observation} securityId={securityId} />
                      : <span className="muted">{value.source_path}</span>}
                    {value.disputed && (
                      <span className="muted"> · corrigeert {SOURCE_LABEL[value.disputed.source]} {groupDigits(value.disputed.value)}</span>
                    )}
                  </span>
                </label>
              ))}
            </fieldset>
            {(target?.source === "eodhd" || target?.source === "sec") && (
              <p className="muted">Een gekozen {SOURCE_LABEL[target.source]}-waarde telt in een snapshot alleen als een documentwaarde gelijk is.</p>
            )}
            {target?.source === "esef" && (
              <p className="muted">Een gekozen ESEF-waarde telt zonder document alleen als geen ESEF-controle in die
                periode faalt.</p>
            )}
          </>}
          {form.kind === "observation" && <>
            {current && row.status === "één bron" && (
              <p className="muted">Een waarde van alleen EODHD telt niet en is niet te kiezen; leg een documentwaarde vast.</p>
            )}
            <div className="field-grid">
              {(row.unit === "fractie" || row.unit === "verhouding") && <div>
                <label htmlFor={`${id}-published`}>Publicatiedag</label>
                <input id={`${id}-published`} type="date" value={observation.published} disabled={busy}
                  onChange={(event) => setObservation({ ...observation, published: event.target.value })} />
              </div>}
              <div><label htmlFor={`${id}-document`}>Document</label>
                <select id={`${id}-document`} value={observation.document} disabled={busy}
                  onChange={(event) => setObservation({ ...observation, document: event.target.value })}>
                  <option value="">{documents === null ? "Documenten laden…" : "Kies een document…"}</option>
                  {documents?.map((item) => <option key={item.id} value={item.id}>{item.filename}</option>)}
                </select></div>
              <div><label htmlFor={`${id}-position`}>{selected?.media_type === "application/pdf" || !selected ? "Pagina" : "Passage"}</label>
                <input id={`${id}-position`} type="number" min={1} step={1} value={observation.position} disabled={busy}
                  onChange={(event) => setObservation({ ...observation, position: event.target.value })} /></div>
              <div><label htmlFor={`${id}-value`}>Waarde ({row.unit})</label>
                <input id={`${id}-value`} inputMode="decimal" value={observation.value} disabled={busy}
                  onChange={(event) => setObservation({ ...observation, value: event.target.value })} /></div>
              {row.unit === "bedrag" && <div><label htmlFor={`${id}-currency`}>Valuta</label>
                <input id={`${id}-currency`} maxLength={3} value={observation.currency} disabled={busy}
                  onChange={(event) => setObservation({ ...observation, currency: event.target.value })} /></div>}
              <div><label htmlFor={`${id}-corrects`}>Corrigeert</label>
                <select id={`${id}-corrects`} value={observation.corrects} disabled={busy}
                  onChange={(event) => setObservation({ ...observation, corrects: event.target.value })}>
                  <option value="">niets</option>
                  <option value="esef">ESEF</option>
                  <option value="eodhd">EODHD</option>
                </select></div>
            </div>
          </>}
          <label htmlFor={`${id}-reason`}>{row.concept === "impliciet_indexrendement" ? "Reden, met brede index"
            : row.concept === "ongeleverde_sectorbeta" ? "Reden, met bronsector" : "Reden"}</label>
          <input id={`${id}-reason`} className="row-reason" value={reason} disabled={busy}
            onChange={(event) => setReason(event.target.value)} />
          <div className="actions">
            <button type="submit" className="btn-primary" disabled={busy || !current || (form.kind === "observation" && !observation.document)
              || (form.kind === "choice" && !target)}>
              {busy ? "Bezig…" : form.kind === "choice" ? "Keuze opslaan" : "Opslaan"}</button>
            <button type="button" disabled={busy} onClick={onCancel}>Annuleren</button>
          </div>
          {error && <p role="alert">{error}</p>}
        </form>
      )}
      {current && <RowFacts securityId={securityId} row={row} form={form} show={show} canObserve={canObserve} onForm={onForm} />}
    </div>
  );
}

// De toelichting van een regel in zijn blok: reden, aandacht, controles, waarnemingen,
// de keuze met haar geschiedenis en ingetrokken waarnemingen, met de andere handelingen.
function RowFacts({ row, form, show, canObserve, onForm, securityId }: {
  securityId: string;
  row: ConfirmationRow; form: Form; show: Show; canObserve: boolean; onForm: (form: Form | null) => void;
}) {
  const key = form.key;
  const choice = row.current_choice;
  const observed = row.values.flatMap((value) => value.observation ? [{ value, observation: value.observation }] : []);
  return (
    <div className="row-facts">
      {row.automatic && row.values[0] && (
        <p className="muted">{SOURCE_LABEL[row.values[0].source]} telt automatisch, zonder keuze</p>
      )}
      {row.reason && <p className="muted">{row.reason}</p>}
      {row.attention && <p role="note"><strong>Aandacht nodig:</strong> {row.attention}</p>}
      {row.wait && <WaitNote wait={row.wait} securityId={securityId} />}
      {row.blocked && <p className="muted">Controleblokkade: {row.blocked}</p>}
      {row.block_lifted && (
        <p className="muted">Controleblokkade opgeheven door een documentwaarde: {row.block_lifted}</p>
      )}
      {row.notice && <p className="muted">{row.notice}</p>}
      {row.values.filter((value) => value.source === "sec").map((value) =>
        <p key={valueKey(value)} className="muted">SEC · {value.source_path}</p>)}
      {row.checks.length > 0 && (
        <ul className="muted">{row.checks.map((check) => (
          <li key={`${check.report_id}|${check.currency}`}>Controle {checkLine(check)}</li>
        ))}</ul>
      )}
      {observed.length > 0 && (
        <ul>{observed.map(({ value, observation }) => (
          <li key={observation.id}>
            Waarneming: document <span className="mono">{row.unit === "tekst" ? citations(value.value) : show(value)}</span> —{" "}
            <Vindplaats observation={observation} securityId={securityId} />
            <span className="muted"> · {observation.reason}</span>
            {value.disputed && (
              <span className="muted"> · corrigeert {SOURCE_LABEL[value.disputed.source]} {groupDigits(value.disputed.value)}</span>
            )}
            {/* Een automatische waarneming trekt alleen een figure-run van hetzelfde document in. */}
            {observation.figure === null && (
              <>{" "}<button type="button" className="link"
                onClick={() => onForm({ kind: "withdraw-observation", key, target: observation })}>
                Waarneming intrekken</button></>
            )}
          </li>
        ))}</ul>
      )}
      {choice && (
        <p>
          {choice.expired ? "keuze vervallen" :
            `gekozen: ${SOURCE_LABEL[choice.source]} ${amount(choice.value, choice.currency)} — ${choice.reason}`}{" "}
          <button type="button" className="link" onClick={() => onForm({ kind: "withdraw-choice", key, target: choice })}>
            Keuze intrekken</button>
        </p>
      )}
      {row.withdrawn.length > 0 && (
        <ul className="muted">{row.withdrawn.map((observation) => (
          <li key={observation.id}>
            Ingetrokken: document {row.unit === "tekst" ? citations(observation.value)
              : amount(observation.value, observation.currency)} — {observation.location}
            {" "}({observation.withdrawn_at ? formatDateTime(observation.withdrawn_at) : ""}: {observation.withdrawal_reason})
          </li>
        ))}</ul>
      )}
      {row.history.length > 0 && (
        <details>
          <summary>Geschiedenis ({row.history.length})</summary>
          <ul>{row.history.map((item) => (
            <li key={item.id}>
              {SOURCE_LABEL[item.source]} {amount(item.value, item.currency)} — {item.reason}
              {" "}(gekozen {formatDateTime(item.recorded_at)}
              {item.withdrawn_at && `; ingetrokken ${formatDateTime(item.withdrawn_at)}: ${item.withdrawal_reason ?? ""}`})
              {!item.withdrawn_at && item.id !== choice?.id && (
                <>{" "}<button type="button" className="link"
                  onClick={() => onForm({ kind: "withdraw-choice", key, target: item })}>Keuze intrekken</button></>
              )}
            </li>
          ))}</ul>
        </details>
      )}
      {((row.choice_needed && form.kind !== "choice") || (canObserve && form.kind !== "observation")) && (
        <p>
          {row.choice_needed && form.kind !== "choice" && (
            <button type="button" className="link" onClick={() => onForm({ kind: "choice", key })}>Kiezen</button>
          )}
          {canObserve && form.kind !== "observation" && (
            <button type="button" className="link" onClick={() => onForm({ kind: "observation", key })}>
              Waarneming vastleggen</button>
          )}
        </p>
      )}
    </div>
  );
}
