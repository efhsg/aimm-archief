"use client";

import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";

import { role } from "@/components/analysis-assumptions";
import { conceptName } from "@/components/dossier-overview";
import { FirstAnalysisCard, useReport } from "@/components/security-analyses";
import { Badge, LoadError, Loading, formatAmount, formatDate, formatMultiple, formatPercent } from "@/components/ui";
import {
  errorMessage, getAnalysis, getOverview, isUnauthorized, listAnalyses,
  type Analysis, type Overview, type OverviewPoint,
} from "@/lib/api-client";

// Overzicht rond kwaliteit en prijs (spec 05). Elke waarde komt uit de API: het scherm kiest
// alleen schaal, positie, selectie en afronding. Een ontbrekende waarde staat als "—" met haar
// reden, nooit als nul.

type Doc = Record<string, unknown>;
const doc = (value: unknown): Doc =>
  value !== null && typeof value === "object" && !Array.isArray(value) ? value as Doc : {};
const numberText = (value: unknown): string | null =>
  typeof value === "string" || typeof value === "number" ? String(value) : null;
const texts = (value: unknown): string[] => Array.isArray(value) ? value.filter((v) => typeof v === "string") : [];
// De waarde van een maat alleen als ze bruikbaar is.
export function usable(value: unknown): string | null {
  const item = doc(value);
  return item.status === "bruikbaar" ? numberText(item.waarde) : null;
}
function reasonOf(value: unknown): string {
  const item = doc(value);
  return texts(item.redenen)[0] ?? (typeof item.status === "string" ? item.status : "ontbreekt");
}

// Alle redenen van een ontbrekende maat, compact; null als de maat bruikbaar is.
function why(value: unknown, currency: string | null | undefined): string | null {
  if (usable(value) !== null) return null;
  const item = doc(value);
  const reasons = texts(item.redenen);
  return readableReason(reasons.length ? reasons.join(" ") : typeof item.status === "string" ? item.status : "ontbreekt", currency);
}

// Een ontbrekende uitkomst met haar reden zichtbaar ernaast: het streepje is decoratie, de
// reden is de tekst voor ziende en voorgelezen lezers.
function Dash() {
  return <span className="missing" aria-hidden="true">—</span>;
}
function Reason({ text, className }: { text: string | null; className: string }) {
  return text === null ? null : <span className={`${className} missing-reason`}>ontbreekt: {text}</span>;
}

export function Missing({ reason }: { reason: string }) {
  return <span className="missing" title={reason}><span aria-hidden="true">—</span>
    <span className="visually-hidden">ontbreekt: {reason}</span></span>;
}

const SYMBOLS: Record<string, string> = { EUR: "€", USD: "$", GBP: "£" };
export function money(value: string, currency: string | null | undefined, decimals = 2): string {
  const symbol = currency ? SYMBOLS[currency] ?? currency : "";
  return `${symbol} ${formatAmount(value, decimals)}`.trim();
}
const pct = (value: string, decimals = 1) => formatPercent(value, decimals, decimals);
const signed = (value: string, decimals = 1) => `${Number(value) > 0 ? "+" : ""}${pct(value, decimals)}`;
const millions = (value: string) => formatAmount(String(Number(value) / 1e6), 0);

// Een tekort per jaar staat in een reden als onafgeronde Decimal ("negatief: Jaar 2:
// buffertekort van 743098071.585…."). Compact toont het per scenario en soort één zin met elk
// bedrag in mln van de runvaluta en zijn jaar; geen bedrag of jaar valt weg en de overige tekst
// blijft letterlijk staan.
const SHORTFALL = /(?:\b(negatief|bescheiden tegenvaller|basis|positief): )?(Opening|Jaar (\d+)): (buffertekort|financieringstekort) van (-?\d+(?:\.\d+)?(?:E[+-]?\d+)?)\.?/g;
export function readableReason(text: string, currency: string | null | undefined): string {
  const symbol = currency ? SYMBOLS[currency] ?? currency : "";
  const parts: ({ text: string } | { key: string; head: string; items: string[] })[] = [];
  let at = 0;
  for (const match of text.matchAll(SHORTFALL)) {
    const between = text.slice(at, match.index).trim();
    if (between) parts.push({ text: between });
    const [, scenario, , year, kind, value] = match;
    const mln = Number(value) / 1e6;
    const item = `${symbol} ${formatAmount(String(mln), Math.abs(mln) >= 100 ? 0 : 1)} mln ${year ? `in jaar ${year}` : "bij opening"}`.trim();
    const key = `${scenario ?? ""}|${kind}`;
    const last = parts.at(-1);
    if (last && "key" in last && last.key === key) last.items.push(item);
    else parts.push({ key, head: `${scenario ? `${role(scenario)}: ` : ""}${kind}`, items: [item] });
    at = match.index + match[0].length;
  }
  const rest = text.slice(at).trim();
  if (rest) parts.push({ text: rest });
  // Een leesteken direct na een tekortzin vervangt haar slotpunt (".;" wordt ";").
  return parts.reduce((shown, part) => {
    const next = "text" in part ? part.text : `${part.head} ${part.items.join(", ")}.`;
    if (!shown) return next;
    return /^[;,.]/.test(next) ? shown.replace(/\.$/, "") + next : `${shown} ${next}`;
  }, "");
}

function Shown({ value, format }: { value: unknown; format: (value: string) => string }) {
  const shown = usable(value);
  return shown === null ? <Missing reason={reasonOf(value)} /> : <>{format(shown)}</>;
}

// Een schakelaar met vaste keuzes (periode, venster): één ingedrukte knop.
function Choice<T extends number | "alles">({ label, options, value, onChange, suffix }: {
  label: string; options: readonly T[]; value: T; onChange: (value: T) => void; suffix: string;
}) {
  return <div className="choice" role="group" aria-label={label}>
    {options.map((option) => <button key={option} type="button" className="btn-sm" aria-pressed={option === value}
      onClick={() => onChange(option)}>{option === "alles" ? "Alles" :
        <>{option}<span className="visually-hidden"> {suffix}</span></>}</button>)}
  </div>;
}

// --- Beslisstrook --------------------------------------------------------------------------

function zone(run: Analysis): string | null {
  const value = doc(run.modelzone).waarde;
  return typeof value === "string" ? value : null;
}

function signalMessage(run: Analysis, point: OverviewPoint | undefined, overview: Overview): ReactNode {
  const slot = overview.slot;
  const signal = doc(point?.signaal);
  const head = run.samenvatting;
  const when = formatDate(head.koersdatum);
  const link = <a href={`#analyse/${head.id}`}>Analyse herbeoordelen</a>;
  // Een onvergelijkbare koers gaat voor op een grenssignaal.
  if (slot && signal.vergelijkbaar === false) {
    return <p className="overview-alert" role="status"><Badge tone="warn">geen vergelijking</Badge>{" "}
      Slot {money(slot.koers, slot.valuta)} van {formatDate(slot.datum)}: {String(signal.reden ?? "")} {link}</p>;
  }
  const koop = usable(signal.koopgrens);
  const houd = usable(signal.houdprijs);
  if (slot && signal.positie === "op_of_onder_koopgrens" && koop) {
    const word = Number(slot.koers) < Number(koop) ? "onder" : "op";
    return <p className="overview-alert" role="status"><Badge tone="warn">{signal.passage ? "grens gepasseerd" : "op of onder koopgrens"}</Badge>{" "}
      Slot {money(slot.koers, slot.valuta)} {word} koopgrens {money(koop, slot.valuta)} van {when}
      {!signal.passage && " (ook bij de analyse)"} · {link}</p>;
  }
  if (slot && signal.positie === "boven_houdprijs" && houd) {
    return <p className="overview-alert" role="status"><Badge tone="warn">{signal.passage ? "grens gepasseerd" : "boven houdprijs"}</Badge>{" "}
      Slot {money(slot.koers, slot.valuta)} boven houdprijs {money(houd, slot.valuta)} van {when}
      {!signal.passage && " (ook bij de analyse)"} · {link}</p>;
  }
  return null;
}

function NewerSnapshot({ run, overview }: { run: Analysis; overview: Overview }) {
  const newest = overview.snapshot;
  const own = run.samenvatting;
  if (!newest || newest.id === own.snapshot_id || !own.snapshot_vastgelegd || newest.vastgelegd <= own.snapshot_vastgelegd) return null;
  return <p className="overview-alert" role="status"><Badge tone="info">nieuwer snapshot</Badge>{" "}
    Feiten van snapshot {formatDate(newest.peildatum)}; deze analyse rekende met snapshot {formatDate(own.snapshot_peildatum)}.
    {" "}<a href={`#analyse/${own.id}`}>Naar Analyse</a></p>;
}

function Field({ label, value, line, wide, missing = null }: {
  label: string; value: ReactNode; line: ReactNode; wide?: boolean; missing?: string | null;
}) {
  return <div className={wide ? "strip-field strip-wide" : "strip-field"}>
    <p className="strip-label">{label}</p>
    <p className="strip-value mono">{missing === null ? value : <Dash />}</p>
    {missing !== null && <p className="strip-line"><Reason text={missing} className="strip-reason" /></p>}
    <p className="strip-line">{line}</p>
  </div>;
}

export function DecisionStrip({ run, point, overview, report }: {
  run: Analysis; point: OverviewPoint | undefined; overview: Overview; report: ReactNode;
}) {
  const head = run.samenvatting;
  const currency = head.valuta;
  const advice = run.aanbevelingen[0];
  const outcome = advice?.uitkomst ?? zone(run) ?? (typeof doc(run.modelzone).status === "string" ? String(doc(run.modelzone).status) : "geen uitkomst");
  const signal = doc(point?.signaal);
  const stress = doc(run.stress);
  const hold = usable(run.houdgrens);
  const limit = numberText(stress.positielimiet);
  const distance = usable(signal.afstand_koopgrens);
  return <section aria-labelledby="strip-heading" className="card decision-strip">
    <h3 id="strip-heading" className="visually-hidden">Beslissing</h3>
    <div className="strip-fields">
      <Field label={`Analyse ${formatDate(head.koersdatum)} · ${money(head.p0, currency)}`}
        value={<strong>{outcome}</strong>}
        line={<>{advice ? "aanbeveling" : "modelzone"}{head.keuze ? ` · eigen keuze ${head.keuze.toLowerCase()}` : " · geen eigen keuze"}</>} />
      <Field label="Rendement per jaar" value={<Shown value={head.irr} format={(v) => pct(v)} />}
        missing={why(head.irr, currency)} line={`Eis ${pct(head.q, 0)} · ${run.h} jaar`} />
      <Field label="Koopgrens" value={<Shown value={run.opgeslagen_koopgrens ?? head.koopgrens} format={(v) => money(v, currency, 0)} />}
        missing={why(run.opgeslagen_koopgrens ?? head.koopgrens, currency)}
        line={distance ? `${signed(distance)} vanaf slot` : "geen afstand tot het slot"} />
      <Field label={`Houdgrens in ${currency ?? "valuta"}`} value={hold === null ? "uitgeschakeld" : <Shown value={run.houdprijs} format={(v) => money(v, currency, 0)} />}
        missing={hold === null ? null : why(run.houdprijs, currency)}
        line={hold === null ? "geen houdgrens" : `Bij ${pct(hold, 0)} per jaar`} />
      <Field wide label="Stressverlies" value={<Shown value={stress.verlies_p0} format={(v) => (Number(v) > 0 ? "−" : "+") + pct(String(Math.abs(Number(v))))} />}
        missing={why(stress.verlies_p0, currency)}
        line={<>{typeof stress.rol === "string" ? `${role(stress.rol)} pad` : "stresspad"}{limit ? ` · positielimiet ${pct(limit, 0)}` : ""}</>} />
    </div>
    {signalMessage(run, point, overview)}
    <NewerSnapshot run={run} overview={overview} />
    <div className="actions strip-actions">
      <a className="btn btn-primary" href={`#analyse/${head.id}`}>Beslissing vastleggen</a>
      <a className="btn" href={`#analyse/${head.id}`}>Naar Analyse</a>
      {report}
    </div>
  </section>;
}

// --- Koers ---------------------------------------------------------------------------------

const PERIODS = ["alles", 10, 5, 3, 1] as const;
type Period = (typeof PERIODS)[number];
const HEIGHT = 220;
const AXIS = 56;
const TOP = 10;
const BOTTOM = 24;

function niceTicks(low: number, high: number): number[] {
  const raw = (high - low) / 4 || 1;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((f) => f * power).find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = Math.ceil(low / step) * step; v <= high; v += step) out.push(Number(v.toPrecision(12)));
  return out;
}

type Segment = { point: OverviewPoint; from: string; to: string; koop: string | null; houd: string | null; p0: string | null };

// Per analyse de grenzen vanaf het moment dat ze beschikbaar was tot de volgende analyse of het
// laatste slot; geen lijn terug in de tijd. Een analyse na het laatste slot begint en eindigt op
// dat slot, zodat haar punt en grenzen op de as blijven.
function segments(points: OverviewPoint[], last: string): Segment[] {
  const sorted = [...points].sort((a, b) => a.tijdstip.localeCompare(b.tijdstip));
  const clamp = (day: string) => day > last ? last : day;
  return sorted.map((point, index) => {
    const signal = doc(point.signaal);
    const next = sorted[index + 1];
    return {
      point, from: clamp(point.tijdstip.slice(0, 10)), to: next ? clamp(next.tijdstip.slice(0, 10)) : last,
      koop: signal.vergelijkbaar ? usable(signal.koopgrens) : null,
      houd: signal.vergelijkbaar ? usable(signal.houdprijs) : null,
      p0: signal.vergelijkbaar ? numberText(signal.p0) : null,
    };
  });
}

export function PriceCard({ overview, header, failure }: { overview: Overview | null; header: ReactNode; failure?: ReactNode }) {
  const [period, setPeriod] = useState<Period>(1);
  const changes = doc(overview?.koersverandering);
  const periods = PERIODS.filter((option) => changes[option]);
  if (overview && period !== 1 && !changes[period]) setPeriod(1);
  const slot = overview?.slot;
  const change = doc(changes[period]);
  const last = overview?.koersen.at(-1);
  const from = typeof change.van === "string" ? change.van : overview?.koersen[0]?.datum;
  const breaks = overview?.breuken.filter((day) => !from || day > from) ?? [];
  const partial = (!last || last.datum !== slot?.datum || breaks.length > 0) && overview?.koersen_reden;
  return <section aria-labelledby="price-heading" className="card">
    <div className="card-h"><h3 id="price-heading">Koers</h3>{header}
      {periods.length > 0 && <Choice label="Periode" options={periods} value={period} onChange={setPeriod} suffix="jaar" />}</div>
    {failure && <div className="card-b">{failure}</div>}
    {!overview ? null : !slot ? <div className="card-b"><p>Nog geen koersen geïmporteerd. <a href="#bedrijfsdata">Naar Bedrijfsdata</a></p></div> : <>
      {partial && <div className="card-b"><p className="price-last"><span className="mono price-close">{money(slot.koers, slot.valuta)}</span>
        <span className="muted">slot {formatDate(slot.datum)}</span></p></div>}
      {last && from && last.datum >= from && <PriceChart key={`${slot.notering_id}|${period}|${from}|${last.datum}`}
        overview={overview} period={period} from={from} change={change} />}
      {partial && <div className="card-note"><p role="status">
        {last && last.datum < slot.datum && <>Koersen tot en met {formatDate(last.datum)}. </>}
        {breaks.map((day) => <span key={day}>Splitsing op {formatDate(day)}. </span>)}
        {partial} <a href="#bedrijfsdata">Naar Bedrijfsdata</a> om Splitsingen opnieuw te importeren.
      </p></div>}
    </>}
  </section>;
}

function PriceChart({ overview, period, from, change }: { overview: Overview; period: Period; from: string; change: Doc }) {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const element = box.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.floor(entry?.contentRect.width ?? 0)));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  const slot = overview.slot!;
  const closes = overview.koersen.filter((item) => item.datum >= from);
  const last = closes.at(-1)!;
  const breaks = overview.breuken.filter((day) => day > from && day <= last.datum);
  const groups = [from, ...breaks].map((start, index) => {
    const end = breaks[index];
    return closes.filter((item) => item.datum >= start && (!end || item.datum < end));
  }).filter((group) => group.length);
  const [cursor, setCursor] = useState(closes.length - 1);
  // Een gekozen analysepunt; aanwijzen of toetsen op de lijn kiest weer de koers.
  const [picked, setPicked] = useState<string | null>(null);
  const shown = closes[Math.min(cursor, closes.length - 1)];
  // De analysegrenzen staan op de basis van het actuele slot.
  const limitStart = groups.at(-1)![0]!.datum;
  const lines = last.datum !== slot.datum ? [] : segments(overview.analyses, slot.datum)
    .map((segment) => ({ ...segment, from: segment.from < limitStart ? limitStart : segment.from }))
    .filter((segment) => segment.to >= limitStart);
  const values = [...closes.map((item) => Number(item.koers)),
    ...lines.flatMap((segment) => [segment.koop, segment.houd, segment.p0].filter((v): v is string => v !== null).map(Number))];
  const min = Math.min(...values), max = Math.max(...values);
  const pad = (max - min) * 0.06 || Math.abs(max) * 0.05 || 1;
  const low = min - pad, high = max + pad;
  const plot = Math.max(0, width - AXIS);
  const start = Date.parse(from), end = Date.parse(last.datum);
  const x = (day: string) => end > start ? (Date.parse(day) - start) / (end - start) * plot : plot / 2;
  const y = (value: number) => TOP + (high - value) / (high - low) * (HEIGHT - TOP - BOTTOM);
  const firstYear = Number(from.slice(0, 4)), lastYear = Number(last.datum.slice(0, 4));
  // Vier monospaced cijfers op 12 px met aan weerszijden wat ruimte.
  const halfLabel = 18;
  const yearCenter = (year: number) => Math.max(halfLabel, Math.min(plot - halfLabel, x(`${year}-01-01`)));
  const yearMarks: { year: number; center: number }[] = [];
  for (let year = firstYear + 1; year <= lastYear && plot >= 2 * halfLabel; year++) {
    const center = yearCenter(year);
    const previous = yearMarks.at(-1);
    if (previous && center - previous.center < 2 * halfLabel) continue;
    if (previous && year < lastYear && yearCenter(lastYear) - center < 2 * halfLabel) continue;
    yearMarks.push({ year, center });
  }
  const pick = (index: number) => { setPicked(null); setCursor(Math.max(0, Math.min(closes.length - 1, index))); };
  function pointer(event: PointerEvent<HTMLDivElement>) {
    const left = event.currentTarget.getBoundingClientRect().left;
    const at = event.clientX - left;
    let best = 0;
    closes.forEach((item, index) => {
      if (Math.abs(x(item.datum) - at) < Math.abs(x(closes[best]?.datum ?? item.datum) - at)) best = index;
    });
    pick(best);
  }
  function key(event: KeyboardEvent<HTMLDivElement>) {
    const moves: Record<string, number> = { ArrowLeft: -1, ArrowRight: 1, PageDown: -20, PageUp: 20 };
    if (event.key === "Home") pick(0);
    else if (event.key === "End") pick(closes.length - 1);
    else if (event.key in moves) pick(cursor + (moves[event.key] ?? 0));
    else return;
    event.preventDefault();
  }
  const label = `Koerslijn ${formatDate(from)} tot ${formatDate(last.datum)} in ${slot.valuta}, laatste ${money(last.koers, slot.valuta)}` +
    lines.map((segment) => `; analyse ${segment.point.nummer} op ${formatDate(segment.point.koersdatum)}` +
      (segment.p0 ? ` P0 ${money(segment.p0, slot.valuta)}` : "") + (segment.koop ? `, koopgrens ${money(segment.koop, slot.valuta)}` : "") +
      (segment.houd ? `, houdprijs ${money(segment.houd, slot.valuta)}` : "")).join("");
  const dotDay = (segment: Segment) => segment.point.koersdatum > slot.datum ? slot.datum : segment.point.koersdatum;
  const chosen = lines.find((segment) => segment.point.id === picked);
  const near = chosen ?? [...lines].reverse().find((segment) => shown && segment.from <= shown.datum && shown.datum <= segment.to);
  return <>
    <div className="card-b">
      <div className="price-head">
        <p className="price-last"><span className="mono price-close">{shown ? money(shown.koers, slot.valuta) : "—"}</span>
          <span className="muted">slot {shown ? formatDate(shown.datum) : ""}</span></p>
        {change.status !== undefined && <p className="mono">{usable(change) ? signed(usable(change)!) : <Missing reason={reasonOf(change)} />}
          <span className="muted"> {change.volledig ? `${period} jaar` : `sinds ${formatDate(from)}`}</span></p>}
      </div>
      <div ref={box} className="price-chart" role="img" aria-label={label} tabIndex={0}
        onPointerMove={pointer} onPointerDown={pointer} onKeyDown={key}>
        {width > 0 && <svg width={width} height={HEIGHT} viewBox={`0 0 ${width} ${HEIGHT}`} aria-hidden="true">
          {niceTicks(low, high).map((tick) => <g key={tick}>
            <line className="price-grid" x1={0} x2={plot} y1={y(tick)} y2={y(tick)} />
            <text className="price-axis" x={plot + 6} y={y(tick)} dominantBaseline="middle">{formatAmount(String(tick), 0, 2)}</text>
          </g>)}
          {yearMarks.map(({ year, center }) => <text key={year} className="price-axis" x={center} y={HEIGHT - 6} textAnchor="middle">{year}</text>)}
          {groups.map((group) => {
            const first = group[0]!, final = group.at(-1)!;
            if (group.length === 1) return <circle key={first.datum} className="price-dot" r={3} cx={x(first.datum)} cy={y(Number(first.koers))} />;
            const path = group.map((item, index) => `${index ? "L" : "M"}${x(item.datum).toFixed(1)} ${y(Number(item.koers)).toFixed(1)}`).join(" ");
            const area = `${path} L${x(final.datum)} ${HEIGHT - BOTTOM} L${x(first.datum)} ${HEIGHT - BOTTOM} Z`;
            return <g key={first.datum}><path className="price-area" d={area} /><path className="price-path" d={path} /></g>;
          })}
          {breaks.map((day) => <line key={day} className="price-cursor" x1={x(day)} x2={x(day)} y1={TOP} y2={HEIGHT - BOTTOM} />)}
          {lines.map((segment) => <g key={segment.point.id}>
            {segment.koop && <line className="limit-buy" x1={x(segment.from)} x2={x(segment.to)} y1={y(Number(segment.koop))} y2={y(Number(segment.koop))} />}
            {segment.houd && <line className="limit-hold" x1={x(segment.from)} x2={x(segment.to)} y1={y(Number(segment.houd))} y2={y(Number(segment.houd))} />}
            {segment.p0 && dotDay(segment) >= limitStart && <circle className="analysis-dot" r={segment.point.id === picked ? 6 : 4} cx={x(dotDay(segment))} cy={y(Number(segment.p0))} />}
          </g>)}
          {shown && <line className="price-cursor" x1={x(shown.datum)} x2={x(shown.datum)} y1={TOP} y2={HEIGHT - BOTTOM} />}
        </svg>}
      </div>
      <p className="price-readout" aria-live="polite">
        {near ? <>Analyse {near.point.nummer} · {formatDate(near.point.koersdatum)}
          {near.p0 && <> · P0 {money(near.p0, slot.valuta)}</>}
          {near.koop ? <> · koopgrens {money(near.koop, slot.valuta)}</> : null}
          {near.houd ? <> · houdprijs {money(near.houd, slot.valuta)}</> : null}
          {near.point.koersdatum > slot.datum && <> · koersdatum na het laatste lokale slot</>}
          {!doc(near.point.signaal).vergelijkbaar && <> · {String(doc(near.point.signaal).reden ?? "niet vergelijkbaar")}</>}</> : "Geen analyse in deze periode."}
      </p>
      {lines.length > 0 && <div className="choice" role="group" aria-label="Analysepunt kiezen">
        {lines.map((segment) => <button key={segment.point.id} type="button" className="btn" aria-pressed={segment.point.id === picked}
          onClick={() => setPicked(segment.point.id === picked ? null : segment.point.id)}>
          Analyse {segment.point.nummer} · {formatDate(segment.point.koersdatum)}</button>)}
      </div>}
      <p className="legend"><span><span className="legend-line legend-buy" aria-hidden="true" /> koopgrens</span>
        <span><span className="legend-line legend-hold" aria-hidden="true" /> houdprijs</span>
        <span><span className="legend-dot" aria-hidden="true" /> analyse (P0)</span></p>
    </div>
    <div className="card-note"><p>Lokale slotkoersen op de aandelenbasis van {breaks.length ? "de laatste handelsdag per deel" : formatDate(last.datum)}, exclusief dividend.</p></div>
  </>;
}

// --- Waardering ----------------------------------------------------------------------------

const MEASURES = [
  { key: "kw", name: "K/W (P/E)", unit: "multiple", def: "beurswaarde / nettowinst gewone aandeelhouders" },
  { key: "ev_ebit", name: "EV/EBIT", unit: "multiple", def: "ondernemingswaarde incl. leases / IFRS-bedrijfsresultaat" },
  { key: "ev_ebitda", name: "EV/EBITDA", unit: "multiple", def: "ondernemingswaarde incl. leases / (EBIT + afschrijvingen)" },
  { key: "fcf_rendement", name: "FCF-rendement", unit: "fractie", def: "gerealiseerde vrije kasstroom (kasbrug) / beurswaarde" },
  { key: "dividendrendement", name: "Dividendrendement", unit: "fractie", def: "dividend per aandeel van het kalenderjaar (ex-datum) / slotkoers" },
] as const;

export function ValuationCard({ overview }: { overview: Overview }) {
  const all = doc(overview.waardering);
  const basis = doc(overview.waarderingsbasis);
  const slot = overview.slot;
  const kw = doc(all.kw);
  const count = Number(doc(kw.band).aantal ?? 0);
  return <section aria-labelledby="valuation-heading" className="card">
    <div className="card-h"><h3 id="valuation-heading">Waardering</h3>
      <span className="muted">{slot ? `bij slot ${formatDate(slot.datum)}` : "geen slotkoers"}</span></div>
    {overview.waardering === null ? <div className="card-b"><p>Nog geen snapshot met boekjaren. <a href="#snapshots">Naar Snapshots</a></p></div> : <>
      <p className="card-note band-note">Band: laatste {count || "vijf"} afgesloten boekjaren, één waarneming per jaareinde.
        {typeof basis.periode === "string" && <> K/W op boekjaar {basis.periode}, aandelen per {formatDate(String(basis.aandelen_datum))}.</>}
        {doc(basis.ev_periode).kind === "ttm" && <> EV/EBIT en EV/EBITDA op twaalf maanden tot {formatDate(String(doc(basis.ev_periode).end))}.</>}</p>
      <ul className="bands" aria-label="Waardering tegenover de historische band">
        {MEASURES.map((measure) => <Band key={measure.key} measure={measure} item={doc(all[measure.key])} basis={basis} slot={slot} overview={overview} />)}
      </ul>
    </>}
  </section>;
}

// Teller en noemer bij het slot zoals de API ze deelt, met eenheid, periode en datum.
function terms(key: string, grond: Doc, basis: Doc, overview: Overview): { teller: ReactNode; noemer: ReactNode } {
  const currency = overview.snapshot?.valuta ?? overview.slot?.valuta ?? null;
  const symbol = currency ? SYMBOLS[currency] ?? currency : "";
  const mln = (value: unknown) => numberText(value) === null ? "ontbreekt" : `${symbol} ${millions(numberText(value)!)} mln`.trim();
  const year = typeof basis.periode === "string" ? `boekjaar ${basis.periode}` : "laatste boekjaar";
  const evPeriod = doc(basis.ev_periode);
  const evYear = evPeriod.kind === "ttm" ? `twaalf maanden tot ${formatDate(String(evPeriod.end))}` : year;
  const shares = typeof basis.aandelen_datum === "string" ? ` per ${formatDate(basis.aandelen_datum)}` : "";
  const beurs = doc(grond.teller ?? grond.noemer);
  const market = <>beurswaarde {mln(beurs.waarde)} = slot {numberText(beurs.koers) ? money(numberText(beurs.koers)!, overview.slot?.valuta) : "ontbreekt"} × {numberText(beurs.aandelen) ? `${formatAmount(String(Number(beurs.aandelen) / 1e6), 1)} mln` : "onbekend aantal"} aandelen{shares}</>;
  switch (key) {
    case "kw": return { teller: market, noemer: <>nettowinst gewone aandeelhouders {mln(grond.noemer)}, {year}</> };
    case "ev_ebit": return { teller: <>ondernemingswaarde {mln(grond.teller)} (beurswaarde + bruto schuld − kas − kortlopende beleggingen + minderheidsbelangen), balans {evYear}</>, noemer: <>IFRS-bedrijfsresultaat {mln(grond.noemer)}, {evYear}</> };
    case "ev_ebitda": return { teller: <>ondernemingswaarde {mln(grond.teller)}, balans {evYear}</>, noemer: <>EBIT + afschrijvingen {mln(grond.noemer)}, {evYear}</> };
    case "fcf_rendement": return { teller: <>gerealiseerde vrije kasstroom (kasbrug) {mln(grond.teller)}, {year}</>, noemer: market };
    default: return {
      teller: <>dividend per aandeel {numberText(grond.teller) ? money(numberText(grond.teller)!, overview.slot?.valuta) : "ontbreekt"}, kalenderjaar {String(grond.jaar ?? "—")} (ex-datum)</>,
      noemer: <>slotkoers {numberText(grond.noemer) ? money(numberText(grond.noemer)!, overview.slot?.valuta) : "ontbreekt"}{overview.slot ? ` op ${formatDate(overview.slot.datum)}` : ""}</>,
    };
  }
}

function Band({ measure, item, basis, slot, overview }: {
  measure: (typeof MEASURES)[number]; item: Doc; basis: Doc; slot: Overview["slot"]; overview: Overview;
}) {
  const { teller, noemer } = terms(measure.key, doc(item.grondslag), basis, overview);
  const band = doc(item.band);
  const format = (value: string) => measure.unit === "multiple" ? formatMultiple(value, 1) : pct(value, 2);
  const now = usable(item.bij_slot);
  const median = numberText(band.mediaan);
  const lowText = numberText(band.laag), highText = numberText(band.hoog);
  const values = [lowText, highText, now].filter((v): v is string => v !== null).map(Number);
  const min = Math.min(...values), max = Math.max(...values);
  const span = max - min || Math.abs(max) * 0.2 || 1;
  const left = min - span * 0.08, right = max + span * 0.08;
  const at = (value: string) => `${((Number(value) - left) / (right - left)) * 100}%`;
  const years = texts(band.jaren);
  const label = `${measure.name}: ${now ? format(now) : "geen waarde"} bij slot; ` +
    (median ? `mediaan ${format(median)}, band ${format(lowText ?? "0")}–${format(highText ?? "0")} over ${years.length} jaar` : String(band.reden ?? "geen band"));
  return <li>
    <details className="band-row">
      <summary>
        <span className="band-name"><strong>{measure.name}</strong>
          <span className="muted mono">{median ? `med. ${format(median)}` : "geen band"}</span></span>
        <span className="band-track" role="img" aria-label={label}>
          {values.length > 0 && <>
            {lowText && highText && lowText !== highText && <span className="band-range" style={{ left: at(lowText), width: `calc(${at(highText)} - ${at(lowText)})` }} />}
            {lowText && highText && lowText === highText && <span className="band-point" style={{ left: at(lowText) }} />}
            {median && lowText !== highText && <span className="band-median" style={{ left: at(median) }} />}
            {now && <span className="band-now" style={{ left: at(now) }} />}
          </>}
        </span>
        <span className="band-value mono">{now ? <strong>{format(now)}</strong> : <Missing reason={reasonOf(item.bij_slot)} />}</span>
      </summary>
      <dl className="band-detail">
        <div><dt>Laag – hoog</dt><dd className="mono">{lowText && highText ? `${format(lowText)} – ${format(highText)}` : String(band.reden ?? "—")}</dd></div>
        <div><dt>Waarnemingen</dt><dd>{years.length ? `${years.length}: ${years.join(", ")}` : "geen"}</dd></div>
        <div><dt>Definitie</dt><dd>{measure.def}</dd></div>
        <div><dt>Bij slot</dt><dd>{now ? format(now) : reasonOf(item.bij_slot)}
          {measure.key === "dividendrendement" ? " · laatste volledige kalenderjaar" : typeof basis.periode === "string" ? ` · boekjaar ${basis.periode}` : ""}</dd></div>
        <div><dt>Teller</dt><dd className="mono">{teller}</dd></div>
        <div><dt>Noemer</dt><dd className="mono">{noemer}</dd></div>
        <div><dt>Bron</dt><dd>{slot ? `lokale slotkoers ${formatDate(slot.datum)}` : "geen slotkoers"}; jaarcijfers uit snapshot{overview.snapshot ? ` met peildatum ${formatDate(overview.snapshot.peildatum)}` : ""}; band uit de jaareindekoersen per boekjaar</dd></div>
      </dl>
    </details>
  </li>;
}

// --- Financiële ontwikkeling en kwaliteit --------------------------------------------------

export const WINDOWS = [3, 5, 7] as const;
export type Window = (typeof WINDOWS)[number];

type Row = { key: string; name: string; kind: "mln" | "share" | "pct" | "multiple" };
const DEVELOPMENT: Row[] = [
  { key: "netto_omzet", name: "Netto-omzet", kind: "mln" },
  { key: "bedrijfsresultaat", name: "Bedrijfsresultaat", kind: "mln" },
  { key: "nettowinst", name: "Nettowinst", kind: "mln" },
  { key: "wpa_jaareinde", name: "Winst per aandeel op jaareinde", kind: "share" },
  { key: "cash_fcf", name: "Vrije kasstroom", kind: "mln" },
  { key: "fcf_per_aandeel", name: "FCF per aandeel", kind: "share" },
  { key: "ebitmarge", name: "EBIT-marge", kind: "pct" },
];

// De snapshotwaarden onder de jaarmaatstaven, in de volgorde van de API (GRONDSLAGBEGRIPPEN).
const SOURCES = ["netto_omzet", "brutomarge", "bedrijfsresultaat_ifrs", "afschrijvingen_amortisatie",
  "nettowinst_gewone_aandeelhouders", "operationele_kasstroom", "capex_totaal", "aandelen_uitstaand",
  "bruto_schuld_totaal", "liquide_middelen", "eigen_vermogen"];

function formatter(kind: Row["kind"]): (value: string) => string {
  if (kind === "mln") return millions;
  if (kind === "share") return (value) => formatAmount(value, 2);
  if (kind === "pct") return (value) => pct(value);
  return (value) => formatMultiple(value, 1);
}

function MiniBars({ name, years, values, format }: {
  name: string; years: string[]; values: (string | null)[]; format: (value: string) => string;
}) {
  const numbers = values.map((v) => v === null ? null : Number(v));
  const up = Math.max(0, ...numbers.map((v) => v ?? 0));
  const down = Math.max(0, ...numbers.map((v) => -(v ?? 0)));
  const total = up + down || 1;
  const label = `${name}: ${years.map((year, i) => `${year} ${values[i] === null ? "geen waarde" : format(values[i]!)}`).join(", ")}`;
  return <span className="minibars" role="img" aria-label={label} title={label}>
    {numbers.map((value, i) => <span key={years[i] ?? i} className="minibar-slot">
      {value !== null && <span className={i === numbers.length - 1 ? "minibar minibar-last" : "minibar"}
        style={{ height: `${Math.abs(value) / total * 100}%`, ...(value < 0 ? { top: `${up / total * 100}%` } : { bottom: `${down / total * 100}%` }) }} />}
    </span>)}
    {down > 0 && <span className="minibar-zero" style={{ bottom: `${down / total * 100}%` }} />}
  </span>;
}

function change(value: unknown): ReactNode {
  const item = doc(value);
  const shown = usable(item);
  if (shown === null) return <span className="muted">{reasonOf(item) === "Van verlies naar winst." ? "van verlies naar winst" : "—"}</span>;
  return item.soort === "verschil" ? `${Number(shown) > 0 ? "+" : ""}${formatAmount(String(Number(shown) * 100), 1)} procentpunt` : signed(shown);
}

export function DevelopmentCard({ overview, window, onWindow, currency }: {
  overview: Overview; window: Window; onWindow: (value: Window) => void; currency: string | null;
}) {
  const years = overview.jaren.map(doc).slice(-window);
  const newest = years.at(-1), previous = years.at(-2);
  return <section aria-labelledby="key-figures-heading" className="card">
    <div className="card-h"><h3 id="key-figures-heading">Financiële ontwikkeling</h3>
      <span className="muted">mln {currency ?? ""} tenzij vermeld</span>
      <Choice label="Boekjaren" options={WINDOWS} value={window} onChange={onWindow} suffix="boekjaren" /></div>
    {years.length === 0 ? <div className="card-b"><p>Nog geen snapshot met boekjaren. <a href="#snapshots">Naar Snapshots</a></p></div> : <>
      <div className="table-box">
        <table className="table development" aria-label="Kerncijfers">
          <thead><tr>
            <th scope="col">Kengetal</th>
            <th scope="col" className="num">{String(newest?.jaar ?? "")}</th>
            <th scope="col" className="num phone-hide">{String(previous?.jaar ?? "")}</th>
            <th scope="col" className="num">Mutatie</th>
            <th scope="col">Verloop {String(years[0]?.jaar ?? "")}–{String(newest?.jaar ?? "")}</th>
          </tr></thead>
          <tbody>{DEVELOPMENT.map((row) => {
            const format = formatter(row.kind);
            const unit = row.kind === "share" ? ` · ${currency ?? ""}` : row.kind === "pct" ? " · %" : "";
            return <tr key={row.key}>
              <th scope="row">{row.name}<span className="muted">{unit}</span></th>
              <td className="num"><Shown value={newest?.[row.key]} format={format} /></td>
              <td className="num phone-hide">{previous ? <Shown value={previous[row.key]} format={format} /> : "—"}</td>
              <td className="num mutation">{change(doc(newest?.mutatie)[row.key])}</td>
              <td><MiniBars name={row.name} years={years.map((y) => String(y.jaar))} values={years.map((y) => usable(y[row.key]))} format={format} /></td>
            </tr>;
          })}</tbody>
        </table>
      </div>
      <details className="card-note">
        <summary>Jaarcijfers en brongegevens</summary>
        <div className="table-box">
          <table className="table" aria-label="Jaarcijfers">
            <thead><tr><th scope="col">Kengetal</th>{overview.jaren.map((y) => <th key={String(doc(y).jaar)} scope="col" className="num">{String(doc(y).jaar)}</th>)}</tr></thead>
            <tbody>{DEVELOPMENT.map((row) => <tr key={row.key}><th scope="row">{row.name}</th>
              {overview.jaren.map((y) => <td key={String(doc(y).jaar)} className="num"><Shown value={doc(y)[row.key]} format={formatter(row.kind)} /></td>)}</tr>)}</tbody>
          </table>
        </div>
        <div className="table-box">
          <table className="table" aria-label="Brongegevens per boekjaar">
            <thead><tr><th scope="col">Brongegeven{currency ? ` (${currency}; aandelen in stuks)` : ""}</th>{overview.jaren.map((y) => <th key={String(doc(y).jaar)} scope="col" className="num">{String(doc(y).jaar)}</th>)}</tr></thead>
            <tbody>
              <tr><th scope="row">Periode</th>{overview.jaren.map((y) => <td key={String(doc(y).jaar)} className="num">{formatDate(String(doc(y).begin))} – {formatDate(String(doc(y).einde))}</td>)}</tr>
              {SOURCES.map((concept) => <tr key={concept}><th scope="row">{conceptName(concept) ?? concept}</th>
                {overview.jaren.map((y) => { const value = numberText(doc(doc(y).grondslag)[concept]);
                  return <td key={String(doc(y).jaar)} className="num">{value === null ? <Missing reason="niet in het snapshot" /> : formatAmount(value, 0)}</td>; })}</tr>)}
            </tbody>
          </table>
        </div>
        <p>Snapshot {overview.snapshot ? `met peildatum ${formatDate(overview.snapshot.peildatum)}` : ""}; ongeronde snapshotwaarden per boekjaar.
          Winst per aandeel = nettowinst gewone aandeelhouders / uitstaande aandelen op jaareinde; EBIT-marge = bedrijfsresultaat / netto-omzet;
          brutomarge = brutomarge / netto-omzet; kasconversie = vrije kasstroom (kasbrug) / nettowinst; nettoschuld/EBITDA = (bruto schuld − kas) / (EBIT + afschrijvingen);
          ROIC = bedrijfsresultaat na belasting / (eigen vermogen + minderheidsbelangen + nettoschuld). <a href="#snapshots">Naar Snapshots</a></p>
      </details>
    </>}
  </section>;
}

const QUALITY: Row[] = [
  { key: "roic", name: "ROIC", kind: "pct" },
  { key: "kasconversie", name: "Kasconversie", kind: "pct" },
  { key: "nettoschuld_ebitda", name: "Nettoschuld/EBITDA", kind: "multiple" },
  { key: "brutomarge", name: "Brutomarge", kind: "pct" },
];

export function QualityCard({ overview, window }: { overview: Overview; window: Window }) {
  const years = overview.jaren.map(doc).slice(-window);
  const means = doc(overview.gemiddelden);
  const cycle = doc(overview.cyclus);
  const margin = doc(cycle.ebitmarge);
  const span = texts(cycle.jaren);
  return <section aria-labelledby="quality-heading" className="card">
    <div className="card-h"><h3 id="quality-heading">Financiële kwaliteit</h3><span className="muted">{years.length} boekjaren</span></div>
    {years.length === 0 ? <div className="card-b"><p>Nog geen snapshot met boekjaren.</p></div> : <>
      <div className="quality-grid">{QUALITY.map((row) => {
        const format = formatter(row.kind);
        const mean = doc(doc(means[row.key])[String(window)]);
        const last = years.at(-1)?.[row.key];
        return <div key={row.key} className="quality-cell">
          <p className="quality-name">{row.name}</p>
          <p className="quality-value mono"><Shown value={last} format={format} /></p>
          <MiniBars name={row.name} years={years.map((y) => String(y.jaar))} values={years.map((y) => usable(y[row.key]))} format={format} />
          <p className="muted">{numberText(mean.waarde) ? `gem. ${format(numberText(mean.waarde)!)}` : "geen gemiddelde"} · {String(mean.aantal ?? 0)} van {years.length} jaar</p>
        </div>;
      })}</div>
      <details className="card-note">
        <summary>Jaarwaarden kwaliteit</summary>
        <div className="table-box">
          <table className="table" aria-label="Jaarwaarden kwaliteit">
            <thead><tr><th scope="col">Kengetal</th>{years.map((y) => <th key={String(y.jaar)} scope="col" className="num">{String(y.jaar)}</th>)}</tr></thead>
            <tbody>{QUALITY.map((row) => <tr key={row.key}><th scope="row">{row.name}</th>
              {years.map((y) => <td key={String(y.jaar)} className="num"><Shown value={y[row.key]} format={formatter(row.kind)} /></td>)}</tr>)}</tbody>
          </table>
        </div>
      </details>
      <details className="card-note">
        <summary>Cyclus en kasstroom</summary>
        {cycle.status === "bruikbaar" ? <dl className="band-detail">
          <div><dt>EBIT-marge laag · gem. · hoog</dt><dd className="mono">{pct(String(margin.laag))} ({String(margin.laag_jaar)}) · {pct(String(margin.gemiddeld))} · {pct(String(margin.hoog))} ({String(margin.hoog_jaar)})</dd></div>
          <div><dt>Jaren omzetdaling</dt><dd className="mono">{String(cycle.jaren_omzetdaling)}</dd></div>
          <div><dt>Grootste terugval omzet</dt><dd className="mono">{pct(String(cycle.grootste_omzetdaling))}</dd></div>
          <div><dt>Tijdvak</dt><dd>{span.length ? `${span[0]}–${span.at(-1)}` : "—"}</dd></div>
        </dl> : <p>{reasonOf(cycle)}</p>}
      </details>
    </>}
  </section>;
}

// --- These, groei, scenario's en verandering ----------------------------------------------

export function ThesisCard({ run }: { run: Analysis }) {
  const advice = run.aanbevelingen[0];
  const quality = advice?.onderbouwing.find((item) => item.veld === "kwaliteitsoordeel")?.tekst;
  const first = advice?.dragende_aannames.find((item) => typeof item !== "string");
  const rest = advice?.dragende_aannames.filter((item) => item !== first) ?? [];
  const gaps = run.beslissende_lacunes ?? [];
  const headline = (quality ?? advice?.these ?? "").split(/(?<=[.!?])\s/)[0];
  return <section aria-labelledby="thesis-heading" className="card">
    <div className="card-h"><h3 id="thesis-heading">Beleggingsthese</h3><span className="muted">analyse {run.samenvatting.nummer}</span></div>
    <div className="card-b">
      {advice ? <>
        {headline && <p className="thesis-head"><strong>{headline}</strong></p>}
        <p className="clamp-2">{advice.these}</p>
      </> : <p>Nog geen aanbeveling bij deze analyse; de modelzone geldt.</p>}
      {first && typeof first !== "string" && <div className="thesis-key">
        <p className="muted">Voornaamste aanname</p>
        <p>{first.aanname}</p>
        <p><span className="muted">Slaat om als</span> {first.omslagvoorwaarde}</p>
      </div>}
      <p><span className="muted">Eerstvolgende toets</span>{" "}
        {run.volgmoment ? run.volgmoment.split("\n").map((line, i) => <span key={i} className="thesis-line">{readableReason(line, run.samenvatting.valuta)}</span>) : "niet bekend voor deze analyse"}</p>
      {gaps.length > 0 && <p><Badge tone="warn">beslissende lacunes</Badge> {gaps.map((gap) => gap.tekst).join(" · ")}</p>}
    </div>
    {advice && <details className="card-note">
      <summary>Onderbouwing</summary>
      <p>{advice.these}</p>
      {rest.map((item, i) => <p key={i}>{typeof item === "string" ? item : <>{item.aanname} <span className="muted">· slaat om als {item.omslagvoorwaarde}</span></>}</p>)}
      {advice.onderbouwing.map((item) => <p key={item.veld}><span className="muted">{item.veld}</span> {item.tekst}</p>)}
      <p><span className="muted">Tegenbewijs</span> {advice.tegenbewijs}</p>
    </details>}
  </section>;
}

function HBars({ label, rows, format, reference }: {
  label: string; rows: { name: ReactNode; value: string | null; reason: string; note?: ReactNode }[];
  format: (value: string) => string; reference?: { value: string; name: string };
}) {
  const numbers = rows.flatMap((row) => row.value === null ? [] : [Number(row.value)]);
  if (reference) numbers.push(Number(reference.value));
  const low = Math.min(0, ...numbers), high = Math.max(0, ...numbers);
  const span = high - low || 1;
  const at = (value: number) => (value - low) / span * 100;
  return <div className="hbars" role="group" aria-label={label}>
    {rows.map((row, i) => <div key={i} className="hbar-row">
      <span className="hbar-name">{row.name}</span>
      <span className="hbar-track">
        {row.value !== null && <span className={Number(row.value) < 0 ? "hbar hbar-neg" : "hbar"}
          style={{ left: `${Math.min(at(0), at(Number(row.value)))}%`, width: `${Math.abs(at(Number(row.value)) - at(0))}%` }} />}
        <span className="hbar-zero" style={{ left: `${at(0)}%` }} />
        {reference && <span className="hbar-ref" style={{ left: `${at(Number(reference.value))}%` }} title={reference.name} />}
      </span>
      <span className="hbar-value mono">{row.value === null ? <Dash /> : format(row.value)}</span>
      {row.value === null && <Reason text={row.reason} className="hbar-note" />}
      {row.note && <span className="hbar-note muted">{row.note}</span>}
    </div>)}
    {reference && <p className="legend"><span><span className="legend-line legend-ref" aria-hidden="true" /> {reference.name}</span></p>}
  </div>;
}

export function GrowthCard({ run, point, overview }: { run: Analysis; point: OverviewPoint | undefined; overview: Overview }) {
  const growth = doc(point?.groei);
  const n = numberText(growth.jaren) ?? String(run.n);
  const newest = doc(overview.jaren.at(-1));
  const realised = doc(doc(newest.mutatie).netto_omzet);
  const diff = numberText(growth.verschil);
  const p0 = run.samenvatting.p0;
  const basis = run.scenarios.find((s) => s.rol === "basis");
  return <section aria-labelledby="growth-heading" className="card">
    <div className="card-h"><h3 id="growth-heading">Ingeprijsde groei</h3><span className="muted">omzetgroei per jaar</span></div>
    <div className="card-b">
      <HBars label="Omzetgroei per jaar" format={(v) => pct(v)} rows={[
        { name: <>Gerealiseerd {String(newest.jaar ?? "")}</>, value: usable(realised), reason: why(realised, run.samenvatting.valuta) ?? "", note: "jaarmutatie, apart" },
        { name: <>AIMM {n} jaar</>, value: usable(growth.eigen), reason: why(growth.eigen, run.samenvatting.valuta) ?? "", note: "Basis, samengesteld" },
        { name: <>Koers {n} jaar</>, value: usable(growth.vereist), reason: why(growth.vereist, run.samenvatting.valuta) ?? "", note: `vereist bij ${money(p0, run.samenvatting.valuta)}` },
      ]} />
      <p>{diff ? <>Verschil AIMM − koers: <span className="mono">{Number(diff) > 0 ? "+" : ""}{formatAmount(String(Number(diff) * 100), 1)} procentpunt</span> over {n} jaar.</>
        : "Geen verschil: de eigen of vereiste groei ontbreekt."}</p>
    </div>
    <details className="card-note">
      <summary>Modelaannames</summary>
      <dl className="band-detail">
        <div><dt>P0</dt><dd className="mono">{money(p0, run.samenvatting.valuta)} · {formatDate(run.samenvatting.koersdatum)}</dd></div>
        <div><dt>Kapitaalkosten kₑ</dt><dd className="mono">{run.eigenvermogenskosten === null ? "onbeschikbaar" : pct(run.eigenvermogenskosten)}</dd></div>
        {(run.aannames?.stroken ?? []).filter((s) => s.sleutel !== "omzet" && s.sleutel !== "kans").map((strip) =>
          <div key={strip.sleutel}><dt>{strip.naam}</dt><dd className="mono">{strip.gewogen === null ? (strip.gewogen_reden ?? "—")
            : strip.eenheid === "procent" ? pct(strip.gewogen) : strip.eenheid === "multiple" ? formatMultiple(strip.gewogen, 1) : formatAmount(strip.gewogen, 2)}</dd></div>)}
        <div><dt>Eindwaardering Basis</dt><dd className="mono"><Shown value={basis?.eindmultiple} format={(v) => formatMultiple(v, 1)} /></dd></div>
      </dl>
    </details>
  </section>;
}

const ORDER = ["negatief", "tegenvaller", "bescheiden tegenvaller", "basis", "positief"];

// Rendementsvarianten van laag naar hoog; een variant zonder uitkomst onderaan met haar reden.
function sensitivities(items: unknown[], currency: string | null): { name: ReactNode; value: string | null; reason: string }[] {
  const rows = items.map((item) => {
    const row = doc(item);
    return { name: typeof row.naam === "string" ? row.naam : "—", value: usable(row.irr), reason: why(row.irr, currency) ?? "" };
  });
  return [...rows.filter((r) => r.value !== null).sort((a, b) => Number(a.value) - Number(b.value)),
    ...rows.filter((r) => r.value === null)];
}

export function ScenarioCard({ run }: { run: Analysis }) {
  const scenarios = [...run.scenarios].sort((a, b) => ORDER.indexOf(a.rol) - ORDER.indexOf(b.rol));
  const currency = run.samenvatting.valuta;
  const sorted = [...scenarios].sort((a, b) => Number(usable(a.koopgrens) ?? Infinity) - Number(usable(b.koopgrens) ?? Infinity));
  return <section aria-labelledby="scenario-heading" className="card">
    <div className="card-h"><h3 id="scenario-heading">Rendement per scenario</h3><span className="muted">per jaar over {run.h} jaar</span></div>
    <div className="card-b">
      <HBars label="Jaarlijks rendement per scenario" format={(v) => pct(v)}
        reference={{ value: run.samenvatting.q, name: `eis ${pct(run.samenvatting.q, 0)}` }}
        rows={scenarios.map((s) => ({
          name: <>{role(s.rol)} <span className="muted mono">{s.gewicht ? pct(s.gewicht, 0) : "—"}</span></>,
          value: usable(s.irr), reason: why(s.irr, currency) ?? "",
          note: usable(s.langetermijnrendement) ? `zonder herwaardering ${pct(usable(s.langetermijnrendement)!)}` : undefined,
        }))} />
      <p className="mono">Gewogen {usable(run.samenvatting.irr) === null ? <Dash /> : pct(usable(run.samenvatting.irr)!)}</p>
      <Reason text={why(run.samenvatting.irr, currency)} className="scenario-reason" />
    </div>
    <details className="card-note">
      <summary>Koopgrenzen en gevoeligheden</summary>
      <HBars label="Koopgrens per scenario" format={(v) => money(v, currency, 0)}
        reference={{ value: run.samenvatting.p0, name: `P0 ${money(run.samenvatting.p0, currency, 0)}` }}
        rows={[...sorted.map((s) => ({ name: role(s.rol), value: usable(s.koopgrens), reason: why(s.koopgrens, currency) ?? "" })),
          { name: "Gewogen", value: usable(run.opgeslagen_koopgrens ?? run.samenvatting.koopgrens), reason: why(run.opgeslagen_koopgrens ?? run.samenvatting.koopgrens, currency) ?? "" }]} />
      {Array.isArray(run.gevoeligheden) ? <HBars label="Gewogen rendement per gevoeligheid, laag naar hoog" format={(v) => pct(v)}
        reference={{ value: run.samenvatting.q, name: `eis ${pct(run.samenvatting.q, 0)}` }}
        rows={sensitivities(run.gevoeligheden, currency)} />
        : <p className="card-b">Gevoeligheden: {reasonOf(run.gevoeligheden)}</p>}
    </details>
  </section>;
}

// Een opgeslagen uitkomst zoals de analyse haar bewaarde: bruikbaar, conditioneel (waarde met
// voorbehoud) of ontbrekend, met de reden compact.
type Stored = { value: string | null; conditional: boolean; reason: string | null };
function stored(item: unknown, currency: string | null): Stored {
  const measure = doc(item);
  const value = numberText(measure.waarde);
  if (measure.status === "bruikbaar" && value !== null) return { value, conditional: false, reason: null };
  if (measure.status === "conditioneel" && value !== null) {
    return { value, conditional: true, reason: readableReason(texts(measure.redenen).join(" ") || "conditioneel", currency) };
  }
  return { value: null, conditional: false, reason: why(item, currency) ?? "ontbreekt" };
}

type SinceRow = { name: string; old: Stored; now: Stored; format: (value: string) => string; note: string | null };
const shownAs = (side: Stored, format: (value: string) => string) =>
  `${side.value === null ? "—" : format(side.value)}|${side.conditional}|${side.reason ?? ""}`;

// Sinds de vorige analyse: de gewogen uitkomsten altijd, daarna per scenario de opgeslagen
// rendementen en koopgrenzen die tussen beide analyses verschillen. Een conditionele uitkomst
// staat met haar waarde, het label conditioneel en de reden; een ontbrekende met haar reden.
export function SinceCard({ run, previous, point }: { run: Analysis; previous: Analysis | null; point: OverviewPoint | undefined }) {
  if (!previous) {
    return <section aria-labelledby="since-heading" className="card">
      <div className="card-h"><h3 id="since-heading">Sinds de vorige analyse</h3></div>
      <div className="card-b"><p>Eén analyse; er is nog niets te vergelijken.</p></div>
    </section>;
  }
  const a = previous.samenvatting, b = run.samenvatting;
  const currency = b.valuta;
  const basisChanged = previous.h !== run.h ? "andere horizon" : a.q !== b.q ? "andere rendementseis" :
    a.rekenversie !== b.rekenversie ? "andere rekenversie" : a.valuta !== b.valuta ? "andere valuta" : null;
  // Koers en koopgrens van de vorige analyse komen van de API op de aandelenbasis en in de
  // valuta van deze analyse; zonder die basis geen vergelijking.
  const basis = doc(point?.vorige);
  const comparable = basis.vergelijkbaar === true;
  const otherBasis: Stored = { value: null, conditional: false, reason: typeof basis.reden === "string" ? basis.reden : "andere aandelenbasis" };
  const priceNote = comparable ? null : "andere basis";
  const split = comparable && numberText(basis.factor) !== null && Number(basis.factor) !== 1;
  // Een koopgrens per scenario staat in de opgeslagen analyse op haar eigen aandelenbasis: alleen
  // zonder splitsing en in dezelfde valuta is ze direct te vergelijken.
  const sameShares = comparable && numberText(basis.factor) !== null && Number(basis.factor) === 1 && a.valuta === b.valuta;
  const price = (v: string) => money(v, currency, 0);
  const rows: SinceRow[] = [
    { name: "Analysekoers", old: comparable ? { value: numberText(basis.p0), conditional: false, reason: null } : otherBasis,
      now: { value: b.p0, conditional: false, reason: null }, format: price, note: priceNote },
    { name: "Koopgrens gewogen", old: comparable ? stored(basis.koopgrens, currency) : otherBasis,
      now: stored(run.opgeslagen_koopgrens ?? b.koopgrens, currency), format: price, note: basisChanged ?? priceNote },
    { name: "Jaarrendement gewogen", old: stored(a.irr, currency), now: stored(b.irr, currency), format: (v) => pct(v), note: basisChanged },
  ];
  const unchanged: string[] = [];
  for (const rol of ORDER) {
    const before = previous.scenarios.find((s) => s.rol === rol), after = run.scenarios.find((s) => s.rol === rol);
    if (!before || !after) continue;
    const pairs: SinceRow[] = [{ name: `Rendement ${role(rol)}`, old: stored(before.irr, currency), now: stored(after.irr, currency), format: (v) => pct(v), note: basisChanged }];
    if (sameShares) pairs.push({ name: `Koopgrens ${role(rol)}`, old: stored(before.koopgrens, currency), now: stored(after.koopgrens, currency), format: price, note: basisChanged });
    for (const row of pairs) {
      if (shownAs(row.old, row.format) === shownAs(row.now, row.format)) unchanged.push(row.name);
      else rows.push(row);
    }
  }
  const sides = (row: SinceRow) => [{ side: row.old, summary: a, cls: "since-old" }, { side: row.now, summary: b, cls: "since-new" }];
  return <section aria-labelledby="since-heading" className="card">
    <div className="card-h"><h3 id="since-heading">Sinds de vorige analyse</h3>
      <span className="muted">nr. {a.nummer} · {formatDate(a.koersdatum)} → nr. {b.nummer} · {formatDate(b.koersdatum)}</span></div>
    {!comparable && <p className="card-b muted">{typeof basis.reden === "string" ? basis.reden : "Geen vergelijking op dezelfde aandelenbasis."}</p>}
    {split && <p className="card-b muted">Koers en koopgrens van analyse {a.nummer} staan op de aandelenbasis na de splitsing.</p>}
    <ul className="since card-b" aria-label="Vergelijking met de vorige analyse">{rows.map((row) => {
      const top = Math.max(Math.abs(Number(row.old.value ?? 0)), Math.abs(Number(row.now.value ?? 0))) || 1;
      const same = row.old.reason !== null && row.old.reason === row.now.reason && row.old.conditional === row.now.conditional;
      return <li key={row.name} className="since-item">
        <p><strong>{row.name}</strong>{row.note && <> <Badge tone="warn">{row.note}</Badge></>}</p>
        {sides(row).map(({ side, summary, cls }) =>
          <p key={cls} className="since-row">
            <span className="muted mono">nr. {summary.nummer} · {formatDate(summary.koersdatum)}</span>
            <span className="since-track">{side.value !== null && !row.note &&
              <span className={`since-bar ${cls}`} style={{ width: `${Math.max(0, Number(side.value)) / top * 100}%` }} />}</span>
            <span className="mono since-value">{side.value === null ? <Dash /> : row.format(side.value)}
              {side.conditional && <> <Badge tone="warn">conditioneel</Badge></>}</span>
          </p>)}
        {same ? <span className="missing-reason since-reason">nr. {a.nummer} en {b.nummer} {row.now.value === null ? "ontbreekt" : "conditioneel"}: {row.now.reason}</span>
          : sides(row).filter(({ side }) => side.reason !== null).map(({ side, summary, cls }) =>
            <span key={cls} className="missing-reason since-reason">nr. {summary.nummer} {side.value === null ? "ontbreekt" : "conditioneel"}: {side.reason}</span>)}
      </li>;
    })}</ul>
    {unchanged.length > 0 && <p className="card-b muted since-same">Gelijk gebleven: {unchanged.join(", ")}.</p>}
  </section>;
}

// --- Gegevens ------------------------------------------------------------------------------

type Insight = { securityId: string; overview: Overview; latest: Analysis | null; previous: Analysis | null };

function ReportButton({ run, securityId, onLocked }: { run: Analysis; securityId: string; onLocked: () => void }) {
  const report = useReport(run, securityId, onLocked, run.aanbevelingen[0]?.id);
  return <>
    <button type="button" className="btn" disabled={report.busy} onClick={() => void report.download()}>
      {report.busy ? "Rapport maken…" : "Rapport openen"}</button>
    {report.failure && <p role="alert">{report.failure}</p>}
  </>;
}

// Leest Overzicht, de analyselijst en de twee hoogste analyses. Een nieuwe lezing (andere
// revisie) laat de vorige stand van dit aandeel staan tot het antwoord er is; een ander aandeel
// begint leeg.
export function useOverviewInsight({ securityId, name, revision, enabled, onLocked, onFirstCompleted }: {
  securityId: string; name: string; revision: string; enabled: boolean; onLocked: () => void; onFirstCompleted: () => void;
}): { decision: ReactNode; rows: ReactNode[]; price: ReactNode } {
  const [data, setData] = useState<Insight | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [span, setSpan] = useState<Window>(7);
  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    const { signal } = controller;
    void (async () => {
      try {
        const overview = await getOverview(securityId, signal);
        const runs = [...await listAnalyses(securityId, signal)].sort((a, b) => b.nummer - a.nummer);
        const [first, second] = runs;
        const latest = first ? await getAnalysis(securityId, first.id, signal) : null;
        const previous = second ? await getAnalysis(securityId, second.id, signal) : null;
        if (signal.aborted) return;
        setData({ securityId, overview, latest, previous });
        setFailure(null);
      } catch (error) {
        if (signal.aborted) return;
        if (isUnauthorized(error)) onLocked();
        else setFailure(errorMessage(error));
      }
    })();
    return () => controller.abort();
  }, [securityId, revision, attempt, enabled, onLocked]);
  const current = data?.securityId === securityId ? data : null;
  const retry = () => setAttempt((value) => value + 1);
  const alert = failure && <LoadError onRetry={retry}>Overzicht laden mislukt. {failure}</LoadError>;
  // Vóór het eerste snapshot staat alleen de koers in Overzicht; een leesfout blijft daar.
  const setupPrice = (current?.overview.slot || alert) &&
    <PriceCard key="price" overview={current?.overview ?? null} failure={alert} header={null} />;
  if (!current) {
    const decision = alert ? <div key="strip">{alert}</div>
      : <div key="strip" className="card card-b"><Loading>Overzicht laden…</Loading></div>;
    return { decision, rows: [], price: setupPrice };
  }
  const { overview, latest, previous } = current;
  const point = latest ? overview.analyses.find((item) => item.id === latest.samenvatting.id) : undefined;
  const currency = overview.snapshot?.valuta ?? latest?.samenvatting.valuta ?? null;
  const price = <PriceCard key="price" overview={overview} header={overview.slot && <span className="muted">{overview.slot.valuta}</span>} />;
  const decision = <div key="strip">
    {alert}
    {latest ? <DecisionStrip run={latest} point={point} overview={overview}
      report={<ReportButton run={latest} securityId={securityId} onLocked={onLocked} />} />
      // Zonder analyse dezelfde toelating en herstelroute als Analyse, ook als het snapshot
      // voor de actuele waardering ontbreekt.
      : <FirstAnalysisCard securityId={securityId} name={name} onLocked={onLocked} onCompleted={onFirstCompleted} />}
  </div>;
  const rows: ReactNode[] = [
    [price, <ValuationCard key="valuation" overview={overview} />],
    [<DevelopmentCard key="development" overview={overview} window={span} onWindow={setSpan} currency={currency} />,
      <QualityCard key="quality" overview={overview} window={span} />],
  ];
  if (latest) {
    rows.push([<ThesisCard key="thesis" run={latest} />, <GrowthCard key="growth" run={latest} point={point} overview={overview} />]);
    rows.push([<ScenarioCard key="scenario" run={latest} />, <SinceCard key="since" run={latest} previous={previous} point={point} />]);
  }
  return { decision, rows, price: setupPrice };
}
