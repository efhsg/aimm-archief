"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";

import { source } from "@/components/company-data";
import { Badge, SourceGate, formatAmount, formatDate, formatDateTime, formatPeriod, type Source } from "@/components/ui";
import { errorMessage, getMarketSummary, isUnauthorized, type MarketSummary, type Security } from "@/lib/api-client";

// Koers en Dividend in het overzicht (redesign D). Alles komt uit één lokale lezing van de
// notering met de EODHD-identifier, zoals in Bedrijfsdata; de som per jaar en het laatste
// dividend levert de API. Het scherm schaalt alleen: lijn, as en balklengte.

type Listing = Security["listings"][number];
type Prices = MarketSummary["prices"];
type Dividends = MarketSummary["dividends"];
type ReadResult = { status: "ready"; summary: MarketSummary } |
  { status: "error"; message: string; summary: MarketSummary | null };
// `none`: geen notering met een EODHD-identifier, dus niets te lezen.
type Read = { status: "none" } | { status: "loading" } | ReadResult;

// De actuele lezing volgt de revisie en herpoging. Voor Inrichten blijft ook de laatste
// geslaagde lezing van dit aandeel en deze notering beschikbaar.
function useMarketSummary(securityId: string, listingId: string | null, revision: number, onLocked: () => void) {
  const [fetched, setFetched] = useState<({ key: string; listingKey: string } & ReadResult) | null>(null);
  const [attempt, setAttempt] = useState(0);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  const listingKey = `${securityId}|${listingId ?? ""}`;
  const key = `${listingKey}|${revision}|${attempt}`;
  useEffect(() => {
    if (listingId === null) return;
    const controller = new AbortController();
    getMarketSummary(securityId, listingId, controller.signal).then(
      (summary) => { if (!controller.signal.aborted) setFetched({ key, listingKey, status: "ready", summary }); },
      (failure: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(failure)) locked.current();
        else setFetched((previous) => ({
          key, listingKey, status: "error", message: errorMessage(failure),
          summary: previous?.listingKey === listingKey ? previous.summary : null,
        }));
      },
    );
    return () => controller.abort();
  }, [securityId, listingId, listingKey, key]);
  let state: Read = { status: "loading" };
  if (listingId === null) state = { status: "none" };
  else if (fetched?.key === key) state = fetched;
  const lastSummary = fetched?.listingKey === listingKey ? fetched.summary : null;
  return { state, lastSummary, retry: () => setAttempt((value) => value + 1) };
}

function NoData({ children }: { children: string }) {
  return <div className="card-b"><p>{children} <a href="#bedrijfsdata">Naar Bedrijfsdata</a></p></div>;
}

// Bij bekende waarden blijft de inhoud staan en komt een leesfout erbij.
function Gate({ card, name, state, onRetry, empty, children }: {
  card: string; name: string; state: Read; onRetry: () => void; empty: string; children: ReactNode;
}) {
  if (state.status === "none") return <NoData>{empty}</NoData>;
  const gate: Source = { name, see: "Bedrijfsdata",
    state: state.status === "error" ? "failed" : state.status === "loading" ? "loading" : "ready" };
  return <>
    {children ?? <SourceGate card={card} sources={[gate]} loading={`${card} laden…`}>{() => null}</SourceGate>}
    {state.status === "error" && <div className="card-b"><div role="alert"><p>{state.message}</p>
      <button type="button" onClick={onRetry}>Opnieuw proberen</button></div></div>}
  </>;
}

// De verticale schaal: van de laagste tot de hoogste slotkoers met 5% marge aan beide kanten;
// bij één of gelijke slotkoersen staat de lijn in het midden. Daarbinnen drie afgeronde
// aswaarden met een stap van 1, 2, 2,5 of 5 maal een macht van tien, zo ver mogelijk uiteen en
// zo dicht mogelijk rond het midden.
function scale(min: number, max: number): { low: number; high: number; ticks: [number, number, number] } {
  const margin = max > min ? (max - min) * 0.05 : Math.abs(max) * 0.05 || 1;
  const low = min - margin;
  const high = max + margin;
  const round = (value: number) => Number(value.toPrecision(12));
  const power = 10 ** Math.floor(Math.log10((high - low) / 2));
  for (const base of [power, power / 10]) {
    for (const factor of [5, 2.5, 2, 1]) {
      const step = factor * base;
      const first = Math.ceil(low / step) + 1;
      const last = Math.floor(high / step) - 1;
      if (2 * step > high - low || first > last) continue;
      const middle = Math.min(last, Math.max(first, Math.round((low + high) / 2 / step)));
      return { low, high, ticks: [round((middle - 1) * step), round(middle * step), round((middle + 1) * step)] };
    }
  }
  return { low, high, ticks: [low, (low + high) / 2, high] };
}

const LINE_HEIGHT = 170;
const AXIS_WIDTH = 44;
const TOP = 8;
const BOTTOM = 26;
const EDGE = 16;

function axisText(value: number): string {
  return value.toLocaleString("nl-NL", { maximumFractionDigits: 2 });
}

// De koerslijn: slotkoersen van links (oudst) naar rechts, de y-as rechts met drie waarden,
// de x-as met elk jaar midden in dat jaar (1 juli), zoals in het ontwerp. De breedte volgt de kaart.
function PriceLine({ closes, currency }: { closes: Prices["closes"]; currency: string }) {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const element = box.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.floor(entry?.contentRect.width ?? 0)));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  const first = closes[0];
  const last = closes.at(-1);
  if (!first || !last) return null;
  const values = closes.map((item) => Number(item.close));
  const lowest = closes[values.indexOf(Math.min(...values))] ?? first;
  const highest = closes[values.indexOf(Math.max(...values))] ?? first;
  const label = `Koerslijn ${formatPeriod(first.trade_date, last.trade_date)} in ${currency}: eerste ` +
    `${formatAmount(first.close)}, laagste ${formatAmount(lowest.close)}, hoogste ${formatAmount(highest.close)}, ` +
    `laatste ${formatAmount(last.close)}`;
  const { low, high, ticks } = scale(Math.min(...values), Math.max(...values));
  const plot = Math.max(0, width - AXIS_WIDTH);
  const start = Date.parse(first.trade_date);
  const end = Date.parse(last.trade_date);
  const x = (time: number) => end > start ? (time - start) / (end - start) * plot : plot / 2;
  const y = (value: number) => TOP + (high - value) / (high - low) * (LINE_HEIGHT - TOP - BOTTOM);
  const path = closes.map((item, index) =>
    `${index === 0 ? "M" : "L"}${x(Date.parse(item.trade_date)).toFixed(1)} ${y(values[index] ?? 0).toFixed(1)}`).join(" ");
  const years: { year: number; at: number }[] = [];
  for (let year = Number(first.trade_date.slice(0, 4)); year <= Number(last.trade_date.slice(0, 4)); year++) {
    const at = x(Date.parse(`${year}-07-01`));
    if (at >= EDGE && at <= plot - EDGE) years.push({ year, at });
  }
  return (
    <div ref={box} className="price-line" role="img" aria-label={label}>
      {width > 0 && <svg width={width} height={LINE_HEIGHT} viewBox={`0 0 ${width} ${LINE_HEIGHT}`} aria-hidden="true">
        {ticks.map((tick) => <g key={tick}>
          <line className="price-grid" x1={0} x2={plot} y1={y(tick)} y2={y(tick)} />
          <text className="price-axis" x={plot + 8} y={y(tick)} dominantBaseline="middle">{axisText(tick)}</text>
        </g>)}
        {years.map((item) => <text key={item.year} className="price-axis" x={item.at} y={LINE_HEIGHT - 6}
          textAnchor="middle">{item.year}</text>)}
        {closes.length === 1 ? <circle className="price-dot" cx={x(start)} cy={y(values[0] ?? 0)} r={3} />
          : <path className="price-path" d={path} />}
      </svg>}
    </div>
  );
}

function PriceContent({ prices }: { prices: Prices }) {
  const { last, status } = prices;
  if (!last) return <NoData>Nog geen koersen geïmporteerd.</NoData>;
  const imported = status.last_success?.fetched_at;
  return <>
    <div className="card-b">
      <p className="price-last"><span className="mono price-close">{formatAmount(last.close)}</span>
        <span className="muted">slotkoers {formatDate(last.trade_date)}</span></p>
      <PriceLine closes={prices.closes} currency={last.currency} />
    </div>
    <div className="card-note card-foot">
      <span>Lokale koersen, geïmporteerd {imported ? formatDateTime(imported) : "onbekend"}
        {status.freshness === "stale" && <Badge>verouderd</Badge>}</span>
      <a href="#bedrijfsdata">Naar Bedrijfsdata</a>
    </div>
  </>;
}

// Per jaar een regel; de balk volgt het hoogste bedrag in dezelfde valuta. Het laatste jaar
// krijgt de donkere balk. Een onbekend bedrag: "—" zonder balk.
function DividendContent({ dividends, oneCurrency }: { dividends: Dividends; oneCurrency: boolean }) {
  const { years, latest } = dividends;
  if (years.length === 0 && !latest) return <NoData>Nog geen dividenden geïmporteerd.</NoData>;
  const top = new Map<string | null, number>();
  for (const row of years) {
    if (row.amount !== null) top.set(row.currency, Math.max(top.get(row.currency) ?? 0, Number(row.amount)));
  }
  const lastYear = years.at(-1)?.year;
  return <>
    {years.length === 0 ? <div className="card-b"><p className="muted">Geen dividend in de laatste vijf volledige
      kalenderjaren.</p></div> :
      <ul className="dividend-rows" aria-label="Dividend per jaar">{years.map((row) => {
        const most = top.get(row.currency) ?? 0;
        const share = row.amount !== null && most > 0 ? Math.max(0, Number(row.amount)) / most * 100 : null;
        return <li key={`${row.year}|${row.currency ?? ""}`}>
          <span className="mono">{row.year}</span>
          <span className="dividend-track" aria-hidden="true">{share !== null &&
            <span className={row.year === lastYear ? "dividend-bar dividend-last" : "dividend-bar"}
              style={{ width: `${share}%` }} />}</span>
          <span className="mono num">{row.amount === null
            ? <><span aria-hidden="true">—</span><span className="visually-hidden">onbekend</span></>
            : formatAmount(row.amount, 2, 4)}{!oneCurrency && row.currency && ` ${row.currency}`}</span>
        </li>;
      })}</ul>}
    {latest && <div className="card-note"><p>Laatste dividend: ex-datum {formatDate(latest.ex_date)} ·{" "}
      {latest.amount === null ? "bedrag onbekend" : formatAmount(latest.amount, 2, 4)}
      {latest.currency && ` ${latest.currency}`}</p></div>}
  </>;
}

// Koers en Dividend naast elkaar (smal onder elkaar). `revision` wijzigt na een import in
// Bedrijfsdata; de kaarten lezen dan opnieuw.
export function MarketCards({ security, revision, onLocked, setup, retainDuringRead }: {
  security: Security; revision: number; onLocked: () => void; setup: boolean; retainDuringRead: boolean;
}) {
  const eodhd = source(security, "eodhd");
  const listing: Listing | null = security.listings.find((item) => item.id === eodhd?.listingId) ?? null;
  const { state, lastSummary, retry } = useMarketSummary(security.id, listing?.id ?? null, revision, onLocked);
  const summary = state.status === "ready" ? state.summary : retainDuringRead ? lastSummary : null;
  const years = summary?.dividends.years ?? [];
  const currencies = new Set(years.map((row) => row.currency));
  const currency = currencies.size === 1 ? [...currencies][0] ?? null : null;
  const showPrice = !setup || Boolean(summary?.prices.last);
  const showDividend = !setup || Boolean(summary?.dividends.latest) || years.length > 0;
  if (!showPrice && !showDividend) return null;
  return (
    <div className="market">
      {showPrice && <section aria-labelledby="price-heading" className="card">
        <div className="card-h"><h3 id="price-heading">Koers</h3>
          {listing && <span className="muted"><span className="mono">{listing.symbol}</span> {listing.exchange} ·{" "}
            {listing.currency}</span>}</div>
        <Gate card="Koers" name="de lokale koers" state={state} onRetry={retry} empty="Nog geen koersen geïmporteerd.">
          {summary && <PriceContent prices={summary.prices} />}
        </Gate>
      </section>}
      {showDividend && <section aria-labelledby="dividend-heading" className="card">
        <div className="card-h"><h3 id="dividend-heading">Dividend</h3>
          {currency && <span className="muted">{currency} per aandeel</span>}</div>
        <Gate card="Dividend" name="het lokale dividend" state={state} onRetry={retry}
          empty="Nog geen dividenden geïmporteerd.">
          {summary && <DividendContent dividends={summary.dividends} oneCurrency={currency !== null} />}
        </Gate>
      </section>}
    </div>
  );
}
