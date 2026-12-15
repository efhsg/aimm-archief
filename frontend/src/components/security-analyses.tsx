"use client";

import { Fragment, useEffect, useId, useRef, useState, type FormEvent, type ReactNode } from "react";
import { Assumptions, nearestStrip, role, ticks, turnSummary } from "@/components/analysis-assumptions";
import { conceptName } from "@/components/dossier-overview";
import { Badge, Clamp, Fold, LoadError, Loading, StatusLine, formatAmount, formatDate, formatDateTime, formatMeasurementPeriod, formatMultiple, formatPercent, formatTime } from "@/components/ui";
import type { components } from "@/generated/api";
import { HistoryDelete, numbers } from "@/components/history-delete";
import { FirstAnalysisNorms, fraction, holdAboveQ, invalidNorm, normDiffers, normsLine, normValue, normVelden, percentText, shiftDecimal, useDecisionProfile, type Norm } from "@/components/decision-profile";
import { ApiError, horizons, type Horizon, getFirstAnalysis, startFirstAnalysis, type FirstAnalysisState, type FirstAnalysisStep, createAnalysis, errorMessage, getAnalysis, getAnalysisReport, isUnauthorized, listAnalyses, listAnalysisSnapshots, saveDecision, startRecommendation, startSourceCheck, type Analysis, type AnalysisSnapshot, type AnalysisSummary, type Decision, type DeletedAnalysis, type DecisionInput, type NewAnalysisInput } from "@/lib/api-client";

type Value = components["schemas"]["JsonValue"];
type Path = components["schemas"]["Aannamepad"];
type State<T> = { data: T } | { failure: unknown } | null;
type Formatter = (value: string) => string;

const missing = "niet in deze versie";
const endMultipleLabel = "Impliciete economische multiple op H";
const formatEndMultiple: Formatter = (value) => formatMultiple(value, 1);
const percentFields = new Set([
  "q", "gewicht", "omzetgroei", "ebitmarge", "afschrijvingsratio", "sbc_ratio", "schuldrentevoet",
  "cashrentevoet", "belasting", "belastingtarief", "werkkapitaalratio", "capexratio", "payout",
  "groei", "rendement_nieuw_eigen_vermogen", "eigenvermogenskosten", "cashbeloningsratio",
  "rf", "erp", "houdgrens", "verliesbudget", "concentratiegrens", "irr", "indexrendement",
  "leaseaflossingsratio", "ondergrens", "bovengrens", "marges",
]);
const runLink = (id: string) => `#analyse/${id}`;
const nameOf = (key: string) => conceptName(key) ?? key;
const doc = (value?: Value): Record<string, Value> =>
  value != null && typeof value === "object" && !Array.isArray(value) ? value as Record<string, Value> : {};
const numberText = (value?: Value) =>
  typeof value === "number" || typeof value === "string" ? String(value) : null;
const omit = (value: Record<string, Value>, keys: string[]) =>
  Object.fromEntries(Object.entries(value).filter(([key]) => !keys.includes(key)));
const strings = (value?: Value) => Array.isArray(value) ? value.filter((v) => typeof v === "string") : [];
const amount = (currency: string | null, min = 2, max = min): Formatter => (value) =>
  [formatAmount(value, min, max), currency].filter(Boolean).join(" ");

// Een tekort per jaar staat als onafgeronde Decimal in de reden; toon het in mln, zoals de tekorttabel.
const shortfall = /(buffertekort|financieringstekort) van (-?\d+(?:\.\d+)?(?:E[+-]?\d+)?)\./;
// Alleen een volledige tekortreden uit `financieringsstatus` staat al in de tabel; een lacune die een tekort noemt niet.
const shortfallReason = new RegExp(`^(?:[^:]+: )?(?:Opening|Jaar \\d+): ${shortfall.source}$`);

function reasonText(value: string): string {
  return value.replace(/^[^:]+(?=:)/, role).replace(/\b\w+_\w+\b/g, nameOf)
    .replace(shortfall, (_, kind: string, tekort: string) => `${kind} van ${formatAmount(String(Number(tekort) / 1e6), 1)} mln.`);
}

function sourceLocation(value: Value): string | null {
  if (typeof value !== "string") return null;
  return /^\d{4}-\d{2}-\d{2}\.close$/.test(value) ? "slotkoers" : reasonText(value);
}

function numeric(value: Value | undefined, format: Formatter): string {
  const shown = numberText(value);
  return shown === null ? missing : format(shown);
}

function Measure({ value, format, suffix }: { value?: Value; format?: Formatter; suffix?: string | null }) {
  if (value == null) return <span className="muted">{missing}</span>;
  const maat = doc(value);
  if (maat.status === missing) return <span className="muted">{missing}</span>;
  const reasons = strings(maat.redenen);
  return <>
    {maat.waarde != null && (format ?
      <span className="mono">{numeric(maat.waarde, format)}{suffix && ` ${suffix}`}</span> :
      numberText(maat.waarde))}
    {typeof maat.status === "string" && maat.status !== "bruikbaar" && <> <Badge>{maat.status}</Badge></>}
    {reasons.length > 0 && <span className="analysis-reasons">{reasons.map((reason, i) =>
      <span key={i}>{reason === "geen oplossing in het interval" ? <Badge>{reason}</Badge> : reasonText(reason)}</span>)}</span>}
  </>;
}

function proseDate(value: Value | undefined) {
  return typeof value === "string" ? formatDate(value) : null;
}

function pathName(path: Path): string {
  const market = path.aanname.startsWith("markt.");
  return [path.scenario ? role(path.scenario) : market ? "Markt" : null,
    path.aanname.replace(/^markt\./, "").split(".").map((segment) =>
      segment.replace(/^[^[]+/, nameOf)).join(" · "), path.jaar].filter((item) => item != null).join(" · ");
}

// Een kans: exact nul apart als 0%, een kleine positieve kans nooit als 0,00% (spec 36).
function chanceFormat(value: string): string {
  if (Number(value) === 0) return "0%";
  const shown = formatPercent(value);
  return Number(value) > 0 && shown === formatPercent("0") ? `< ${formatPercent("0.0001")}` : shown;
}

// Bedragen per aandeel en totaalbedragen; tabellen tonen totalen in miljoenen.
const perShareFields = new Set(["p0", "bedrag_per_aandeel", "slotkoers", "referentie", "core_fcfe_referentie", "verkoopprijs",
  "economische_prijs", "compensatie_inkoopprijs", "dividendvloer", "prijs", "referentieprijs"]);
const totalFields = new Set(["omzet", "cash", "bruto_schuld", "werkkapitaal", "cashcorrectie", "bufferpad",
  "fcfe_h", "overtollige_cash_p0", "overtollige_cash_h", "ebit", "afschrijvingen", "kortlopende_beleggingen",
  "minderheidsbelangen", "nettowinst", "pensioenverplichtingen", "leaseverplichtingen", "fcfe", "overtollige_cash",
  "aflossing", "nieuwe_schuld", "overige_nietkas", "bedrag", "afwikkelingswaarde"]);

function assumptionFormat(key: string, money: Formatter): Formatter {
  if (key === "gewicht") return chanceFormat;
  if (percentFields.has(key)) return formatPercent;
  if (key === "ev_ebitda" || key === "multiple") return formatMultiple;
  if (perShareFields.has(key) || totalFields.has(key)) return money;
  return (value) => formatAmount(value, 0, 4);
}

// Een opgeslagen datum als {jaar, maand, dag}, of null.
function storedDate(value: Value | undefined): string | null {
  const day = doc(value);
  const keys = Object.keys(day).sort().join();
  if (keys !== "dag,jaar,maand") return null;
  const [y, m, d] = [day.jaar, day.maand, day.dag].map(Number);
  if (![y, m, d].every(Number.isInteger)) return null;
  return formatDate(`${String(y).padStart(4, "0")}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`);
}

function Facts({ value, field, money }: { value: Value; field: string; money: Formatter }) {
  if (value === null) return <span className="muted">—</span>;
  if (typeof value === "boolean") return value ? "ja" : "nee";
  if (typeof value === "string" && ["reden", "redenen", "keuzereden"].includes(field)) {
    return <span className="mono">{reasonText(value)}</span>;
  }
  if (typeof value === "number" || (typeof value === "string" && /^-?\d+(?:\.\d+)?(?:e[+-]?\d+)?$/i.test(value))) {
    return <span className="mono">{assumptionFormat(field, money)(String(value))}</span>;
  }
  if (typeof value === "string") {
    return /^\d{4}-\d{2}-\d{2}$/.test(value) ? formatDate(value) : role(value);
  }
  if (Array.isArray(value)) {
    return <ul className="analysis-values">{value.map((item, i) =>
      <li key={i}><Facts value={item} field={field} money={money} /></li>)}</ul>;
  }
  const data = doc(value);
  const date = storedDate(value);
  if (date !== null) return date;
  if ("status" in data && "redenen" in data && "waarde" in data) {
    return <Measure value={value} format={assumptionFormat(field, money)} />;
  }
  // Alleen de peildatum van de vaste invoer is de koersdatum van P0; elke andere heet peildatum.
  return <dl className="analysis-fields">{Object.entries(data).map(([key, item]) =>
    <div key={key}><dt>{key === "peildatum" && field !== "vaste_invoer" ? "Peildatum" : nameOf(key)}</dt><dd>
      {field === "indexvergelijking" && key === "verschil" && item != null ?
        <span className="mono">{numeric(item, (v) => formatPercent(v, 2, 2, "pp"))}</span> :
        <Facts value={item} field={field === "indexrendement" && key === "waarde" ? field : key} money={money} />}
    </dd></div>)}</dl>;
}

function MarketInputs({ value, money }: { value: Value; money: Formatter }) {
  const market = doc(value);
  return <section className="analysis-section"><h3>Marktinvoer</h3>
    <dl className="analysis-fields">{["rf", "beta", "erp", "indexrendement"].map((key) => {
      const source = doc(market[key]);
      const date = typeof source.peildatum === "string" ? source.peildatum : null;
      return <div key={key}>
        <dt>{nameOf(key === "indexrendement" ? "impliciet_indexrendement" : key)}</dt>
        <dd><span className="mono">{numeric(source.waarde, assumptionFormat(key, money))}</span>
          {date && <span> · peildatum {formatDate(date)}</span>}
          {typeof source.bron === "string" && <p className="analysis-reasons">{source.bron}</p>}
        </dd>
      </div>;
    })}
    {typeof market.indexbeperking === "string" && <div><dt>Indexbeperking</dt><dd>{reasonText(market.indexbeperking)}</dd></div>}</dl>
  </section>;
}

// De herkomst van één waarde: per bron één regel, dan verwijzing, reden en wat verder bewaard is.
// Eenheid en valuta staan al bij het bedrag zelf; `withPeriod` staat uit waar de periode al bij de naam staat.
function Provenance({ value, money, field = "", withPeriod = true }: {
  value: Record<string, Value>; money: Formatter; field?: string; withPeriod?: boolean;
}) {
  if (value.bron === "basislijn") {
    return <span className="muted">Berekening uit boekjaar {String(value.boekjaar)}{typeof value.regel === "string" && ` · ${value.regel}`}</span>;
  }
  const { bronnen, reden, verwijzing, periode, handelsdatum, oorsprong, omrekening } = value;
  const rest = omit(value, ["bronnen", "reden", "verwijzing", "periode", "handelsdatum", "oorsprong", "eenheid", "valuta", "omrekening"]);
  // De verwijzing: het snapshotbegrip of de rekenregel (zoals de werkkapitaalformule), met datum of periode.
  const link = doc(verwijzing);
  const linkText = [typeof link.snapshot === "string" ? `snapshot: ${nameOf(link.snapshot)}` : null,
    typeof link.regel === "string" ? `regel: ${link.regel}` : null,
    typeof link.datum === "string" ? formatDate(link.datum) : typeof link.periode === "string" ? link.periode : null]
    .filter(Boolean).join(" · ") || null;
  const linkRest = omit(link, ["snapshot", "regel", "datum", "periode"]);
  // Een omgerekende koers: de bronwaarde staat in haar eigen valuta, niet in de rekenvaluta.
  const conversion = omrekening == null ? null : doc(omrekening);
  const sourceFormat = conversion && typeof conversion.koersvaluta === "string" ?
    amount(conversion.koersvaluta) : assumptionFormat(field, money);
  const period = withPeriod && periode != null ? formatMeasurementPeriod(doc(periode)) : null;
  const meta = [typeof oorsprong === "string" ? oorsprong : null, linkText, period,
    typeof handelsdatum === "string" ? `handelsdatum ${formatDate(handelsdatum)}` : null].filter(Boolean);
  return <div className="analysis-reasons">
    {Array.isArray(bronnen) && bronnen.map((item, i) => {
      const source = doc(item);
      const { bron, datum, vindplaats, waarde } = source;
      const details = omit(source, ["bron", "datum", "vindplaats", "waarde", "oorsprong"]);
      const shown = numberText(waarde);
      return <div key={i}>
        {[bron, proseDate(datum), sourceLocation(vindplaats)].filter((item) => typeof item === "string").join(" · ")}
        {shown !== null && <> · <span className="mono">{sourceFormat(shown)}</span></>}
        {Object.keys(details).length > 0 && <Facts value={details} field="bron" money={money} />}
      </div>;
    })}
    {meta.length > 0 && <div>{meta.join(" · ")}</div>}
    {Object.keys(linkRest).length > 0 && <Facts value={linkRest} field="herkomst" money={money} />}
    {conversion && <Conversion value={conversion} />}
    {typeof reden === "string" && <span className="mono">{reasonText(reden)}</span>}
    {Object.keys(rest).length > 0 && <Facts value={rest} field="herkomst" money={money} />}
  </div>;
}

// De omrekening van een slotkoers naar de rekenvaluta, in woorden; onbekende velden via Facts.
function Conversion({ value }: { value: Record<string, Value> }) {
  const currency = typeof value.koersvaluta === "string" ? value.koersvaluta : null;
  const price = numberText(value.oorspronkelijke_koers);
  const rate = numberText(value.wisselkoers);
  const date = (key: string) => typeof value[key] === "string" ? formatDate(String(value[key])) : null;
  const parts = [
    price !== null ? `oorspronkelijke koers ${amount(currency)(price)}` : null,
    typeof value.koerseenheid === "string" ? `koerseenheid ${value.koerseenheid}` : null,
    date("koersdatum") && `koersdatum ${date("koersdatum")}`,
    typeof value.valutapaar === "string" ? value.valutapaar : null,
    rate !== null ? `wisselkoers ${formatAmount(rate, 0, 6)}` : null,
    date("fx_datum") && `wisselkoersdatum ${date("fx_datum")}`,
  ].filter(Boolean);
  const rest = omit(value, ["oorspronkelijke_koers", "koersvaluta", "koerseenheid", "koersdatum", "valutapaar",
    "wisselkoers", "fx_datum", "oorzaak"]);
  return <div>
    {parts.length > 0 && <div>Omrekening: {parts.join(" · ")}</div>}
    {typeof value.oorzaak === "string" && <div>Oorzaak: {reasonText(value.oorzaak)}</div>}
    {Object.keys(rest).length > 0 && <Facts value={rest} field="herkomst" money={amount(currency)} />}
  </div>;
}

function Side({ value, path, money }: { value: Value; path: Path; money: Formatter }) {
  const { waarde, ...info } = doc(value);
  return <>
    {waarde === undefined ? "—" : <Facts value={waarde} field={path.aanname.split(".").at(-1) ?? ""} money={money} />}
    {Object.keys(info).length === 0 ? <small className="muted">Geen opgeslagen herkomst of reden.</small> :
      <Provenance value={info} money={money} />}
  </>;
}

const numericColumns = new Set(["Nr.", "P0", "q", "K(q)", "IRR", "Gewicht", "V0", "P[H]", "Verkoop op H",
  "M(q)", "K_s", "Omslagmultiple", "Oud", "Nieuw", "Verschil", "K/W", "EV/EBITDA", "Gewogen IRR",
  "Waarde", "Afstand"]);
const numericColumn = (label: string) => numericColumns.has(label) || /^(Opening|Jaar \d+)$/.test(label);

function Table({ label, columns, rows, kind, stack = true, fit = false }: {
  label: string; columns: (string | { label: string; numeric: boolean })[];
  rows: { key: string; cells: ReactNode[]; selected?: boolean }[];
  kind?: string; stack?: boolean; fit?: boolean;
}) {
  const headers = columns.map((column) => {
    const label = typeof column === "string" ? column : column.label;
    const numeric = typeof column === "string" ? numericColumn(column) : column.numeric;
    return { label, className: kind !== "invoer" && numeric ? "num" : undefined };
  });
  return <div className="table-box"><table aria-label={label} className={`table analysis-table${stack ? " table-stack" : ""}${fit ? " table-fit" : ""}${kind ? ` analysis-${kind}-table` : ""}`}>
    <thead><tr>{headers.map(({ label, className }) => <th key={label} scope="col" className={className}>{label}</th>)}</tr></thead>
    <tbody>{rows.map(({ key, cells, selected }) =>
      <tr key={key} className={selected ? "analysis-selected" : undefined}>{headers.map(({ label, className }, i) =>
        <td key={label} data-label={label} className={className}>{cells[i]}</td>)}</tr>)}</tbody>
  </table></div>;
}

function LiquiditySide({ value }: { value?: Value }) {
  const { toetsmoment, soort, tekort } = doc(value);
  return <>
    <Measure value={value} format={formatAmount} />
    <div>{typeof toetsmoment === "string" && toetsmoment}
      {typeof soort === "string" && ` · ${soort}`}
      {(soort === "buffertekort" || soort === "financieringstekort") && <>
        {" van "}<span className="mono">{numeric(tekort, formatAmount)}</span>
      </>}
    </div>
  </>;
}

function Variant({ run, parentId, money, oldMoney }: { run: Analysis; parentId: string; money: Formatter; oldMoney: Formatter }) {
  const unchanged = run.effect.filter((effect) => effect.ongewijzigd);
  const zones = doc(run.zonevergelijking);
  return <>
    <section className="analysis-section">
      <div className="card-h"><h3>Herbeoordeling van nr. {run.samenvatting.ouder_nummer}</h3>
        <a href={runLink(parentId)}>Ouder openen</a></div>
      <Table label="Gewijzigde invoer" kind="invoer" columns={["Gewijzigde invoer", "Oud", "Nieuw"]}
        rows={run.invoerverschillen.map((change) => ({ key: change.pad, cells: [
          pathName(change.aannamepad),
          <Side key="old" value={change.oud} path={change.aannamepad} money={oldMoney} />,
          <Side key="new" value={change.nieuw} path={change.aannamepad} money={money} />,
        ] }))} />
      {run.zonevergelijking && <Table label="Modelzone op de variantkasstromen" columns={["Normen", "Koopnorm q", "Houdgrens", "Modelzone"]}
        rows={([["oud", "Oudernormen"], ["nieuw", "Variantnormen"]] as const).map(([key, label]) => {
          const side = doc(zones[key]);
          const normen = doc(side.normen);
          return { key, cells: [
            label,
            numeric(normen.q, formatPercent),
            Object.hasOwn(normen, "houdgrens") && normen.houdgrens === null ? "niet van toepassing" : numeric(normen.houdgrens, formatPercent),
            <Measure key="zone" value={side.modelzone} />,
          ] };
        })} />}
    </section>
    <section className="analysis-section analysis-effect">
      <div className="card-h"><h3>Effect van de variant</h3></div>
      <p className="card-note">
        Kleinste liquiditeitsruimte (cash min buffer) op de opening en alle jaarultimo’s tot en met
        prognosejaar N, ook na H. Totaalbedragen in de eenheid van het aannamebestand.
        {" · tussentijdse liquiditeit niet vastgesteld"}
      </p>
      <Table label="Effect van de variant" columns={["Maat", "Oud", "Nieuw", "Verschil"]} stack={false}
        rows={run.effect.filter((effect) => !effect.ongewijzigd).map(({ maat, rol, uitkomst }) => {
          const label = `${rol ? role(rol) : "Gewogen"} · ${maat}`;
          const liquidity = maat === "Kleinste liquiditeitsruimte";
          const oldFormat = maat === "IRR" ? formatPercent : oldMoney;
          const format = maat === "IRR" ? formatPercent : money;
          const differenceFormat = maat === "IRR" ? (v: string) => formatPercent(v, 2, 2, "pp")
            : liquidity ? formatAmount : money;
          return { key: label, cells: [label,
            liquidity ? <LiquiditySide key="old" value={uitkomst.oud} /> : <Measure key="old" value={uitkomst.oud} format={oldFormat} />,
            liquidity ? <LiquiditySide key="new" value={uitkomst.nieuw} /> : <Measure key="new" value={uitkomst.nieuw} format={format} />,
            uitkomst.verschil == null ? "—" : <span key="delta" className="mono">{numeric(uitkomst.verschil, differenceFormat)}</span>,
          ] };
        })} />
      {unchanged.length > 0 && <p className="card-note">Ongewijzigd, verschil 0 · {unchanged.map(({ rol, maat }) => `${role(rol ?? "")} ${maat}`).join(", ")}</p>}
      <p className="card-note">Verschil is nieuw min oud volgens <code>aimm analyse toon</code>.</p>
    </section>
  </>;
}

function Sensitivities({ run }: { run: Analysis }) {
  const rows: Value = run.gevoeligheden;
  if (!Array.isArray(rows)) return <p className="card-b">Gevoeligheden <Measure value={rows} /></p>;
  const central = doc(run.modelzone).waarde;
  return <Table label="Modelzone per gevoeligheid" columns={["Gevoeligheid", "Gewogen IRR", "Modelzone", "Ten opzichte van centraal"]}
    rows={rows.map((item, i) => {
      const row = doc(item);
      const zone = doc(row.modelzone).waarde;
      return { key: String(i), cells: [
        typeof row.naam === "string" ? row.naam : missing,
        <Measure key="irr" value={row.irr} format={formatPercent} />,
        <Measure key="zone" value={row.modelzone} />,
        typeof central === "string" && typeof zone === "string" && central !== zone ? "andere zone" : "",
      ] };
    })} />;
}

function Band({ value }: { value: Value }) {
  const band = doc(value);
  return band.laag == null ? <span className="mono">{reasonText(String(band.reden ?? missing))}</span> :
    <span className="mono">{numeric(band.laag, formatMultiple)} – {numeric(band.hoog, formatMultiple)}</span>;
}

function Scenarios({ run, money }: { run: Analysis; money: Formatter }) {
  const firstMultiple = run.scenarios[0]?.omslagmultiple;
  const summary = JSON.stringify(firstMultiple);
  const economic = firstMultiple != null && run.scenarios.every((s) => s.verkoopsoort === "economisch" &&
    JSON.stringify(s.omslagmultiple) === summary);
  const columns = ["Scenario", "Gewicht", "V0", "P[H]", "Verkoop op H",
    { label: endMultipleLabel, numeric: true }, "M(q)", "IRR", "K_s"];
  if (!economic) columns.push("Omslagmultiple");
  return <section className="analysis-section">
    <div className="card-h"><h3>Scenario&apos;s</h3></div>
    <Table label="Scenario's" kind="scenario" columns={columns} rows={run.scenarios.map((s) => {
      const sale = doc(s.verkoopaanname);
      const cells: ReactNode[] = [role(s.rol), numeric(s.gewicht, formatPercent),
        <Measure key="v0" value={s.v0} format={money} />,
        <Measure key="p_h" value={s.p_h} format={money} />,
        <div key="sale"><Measure value={s.gekozen_verkoop} format={money} />
          {s.verkoopaanname != null && <small>{sale.ev_ebitda != null ? `${multipleOrText(sale.ev_ebitda)} EV/EBITDA` :
            sale.bedrag_per_aandeel != null ? `${numeric(sale.bedrag_per_aandeel, money)} vast` :
            sale.p_fcfe != null ? `P/FCFE ${String(sale.p_fcfe)}` : s.verkoopsoort}</small>}
        </div>,
        s.eindmultiple == null ? "—" :
          <Measure key="eindmultiple" value={s.eindmultiple} format={formatEndMultiple} suffix={s.multiplemaat} />,
        <Measure key="modelprijs" value={s.modelprijs} format={money} />,
        <Measure key="irr" value={s.irr} format={formatPercent} />,
        <Measure key="koopgrens" value={s.koopgrens} format={money} />,
      ];
      if (!economic) cells.push(<Measure key="omslag" value={s.omslagmultiple} format={formatMultiple} suffix={s.multiplemaat} />);
      return { key: s.rol, cells };
    })} />
    {economic && <div className="card-note">Omslagmultiples · <Measure value={firstMultiple} format={formatMultiple} /></div>}
  </section>;
}

const choices: DecisionInput["keuze"][] = ["KOPEN", "NIET KOPEN", "HOUDEN", "AFBOUWEN", "VERKOPEN"];

type Created = { id: string; nummer: number; tijdstip: string; created: boolean; snapshots: AnalysisSnapshot[] };
// Een mislukte Analyse opnieuw opstellen, met de horizon voor Opnieuw proberen.
type RestartFailure = { text: string; horizon: Horizon };

function zoneOf(value?: Value): string | null {
  const zone = doc(value).waarde;
  return typeof zone === "string" ? zone : null;
}

// Zone of alleen de status van de modelzone; de tekortredenen staan bij de uitkomst.
function zoneName(value?: Value): string {
  const status = doc(value).status;
  return zoneOf(value) ?? (typeof status === "string" ? status : missing);
}

function statusText(value?: Value): string {
  const maat = doc(value);
  const reasons = strings(maat.redenen).map(reasonText);
  return [typeof maat.status === "string" ? maat.status : missing, ...reasons].join(": ");
}

function usable(value?: Value): string | null {
  const maat = doc(value);
  return maat.status === "bruikbaar" ? numberText(maat.waarde) : null;
}

// De opgeslagen waarde, ook bij een status als "conditioneel"; de status staat er dan naast.
function stored(value?: Value | null): string | null {
  return value == null ? null : numberText(doc(value).waarde);
}

function Duiding({ value }: { value?: Value | null }) {
  const status = doc(value).status;
  if (typeof status !== "string" || status === "bruikbaar") return null;
  const reason = strings(doc(value).redenen)[0];
  return <> <Badge>{status}</Badge>{reason !== undefined && <span className="muted"> {reasonText(reason)}</span>}</>;
}

function runLabel(run: AnalysisSummary): string {
  return `nr. ${run.nummer} · ${zoneName(run.modelzone)}`;
}

// --- Kaart 1: de gekozen analyse -------------------------------------------------------------

// Alleen een geblokkeerde modelzone rekent geen rendement; "niet van toepassing" houdt IRR en q-toets.
function blockedZone(run: Analysis): boolean {
  return zoneOf(run.modelzone) === null && doc(run.modelzone).status === "geblokkeerd";
}

function Blocked({ run, onNew }: { run: Analysis; onNew: () => void }) {
  const currency = run.samenvatting.valuta;
  const moments = run.scenarios.map((s) => ({ rol: s.rol, pad: s.liquiditeit.map((m) => doc(m)) }));
  const short = moments.flatMap(({ pad }) => pad.filter((m) => m.soort !== "toereikend"));
  const financing = short.some((m) => m.soort === "financieringstekort");
  const years = [...new Set(short.map((m) => Number(m.jaar)))].sort((a, b) => a - b);
  const yearName = (jaar: number) => jaar === 0 ? "Opening" : `Jaar ${jaar}`;
  const kind = financing ? "Financieringstekort" : "Buffertekort";
  const others = strings(doc(run.modelzone).redenen).filter((reason) => short.length === 0 || !shortfallReason.test(reason));
  return <>
    {short.length > 0 && <>
      <p className="analysis-blocked">Het model rekent geen rendement: in elk scenario is de geplande uitkering groter dan
        de {financing ? "financiering" : "kas"} die het snapshot toelaat.{" "}
        <button type="button" className="link" onClick={onNew}>Nieuwe analyse</button></p>
      <section className="analysis-section">
        <h3>{kind} per scenario</h3>
        <Table label={`${kind} per scenario en jaar, in miljoenen ${currency}`} stack={false}
          columns={[`Scenario · ${currency} mln`, ...years.map(yearName)]}
          rows={moments.map(({ rol, pad }) => ({ key: rol, cells: [role(rol), ...years.map((jaar) => {
            const moment = pad.find((m) => Number(m.jaar) === jaar);
            const tekort = numberText(moment?.tekort);
            return moment?.soort === "toereikend" || tekort === null ? <span key={jaar} className="muted">geen</span> :
              <span key={jaar} className="mono">{formatAmount(String(Number(tekort) / 1e6), 1)}</span>;
          })] }))} />
      </section>
    </>}
    {others.map((reason, i) => <p key={i} className="analysis-other-reason">{reasonText(reason)}</p>)}
  </>;
}

// Resultaat 1 van ‘oordeel eerst’: de afwijkingstekst van het gekozen advies als het afwijkt.
function deviation(run: ViewedAnalysis): string | null {
  const advice = run.advice;
  if (!advice || advice.uitkomst === zoneOf(run.modelzone)) return null;
  return advice.onderbouwing.find((regel) => regel.veld === "afwijking")?.tekst ?? "";
}

function Outcome({ run, onNew, onAdvice }: { run: ViewedAnalysis; onNew: () => void; onAdvice: () => void }) {
  const head = run.samenvatting;
  const zone = zoneOf(run.modelzone);
  const advice = run.advice;
  const reason = deviation(run);
  const blocked = blockedZone(run);
  const irr = usable(head.irr);
  const hold = usable(run.houdgrens);
  const manual = !Array.isArray(run.p0_bron.bronnen);
  const price = `${manual ? "Bij de handmatige koers" : "Bij de slotkoers"} van ${amount(head.valuta)(head.p0)} (${formatDate(head.koersdatum)})`;
  const norm = (key: "q" | "houdgrens", label: string, value: string) => {
    const percent = formatPercent(value, 0, 2);
    return doc(doc(run.normherkomst)[key]).bron === "eigenaar" ?
      `de ${label} van deze analyse, ${percent}` : `je ${label} van ${percent}`;
  };
  const buy = norm("q", "koopnorm", head.q);
  const holding = hold === null ? null : norm("houdgrens", "houdgrens", hold);
  const buyTest = head.q_bij_p0 === "q gehaald" ? `voldoet aan ${buy}` :
    head.q_bij_p0 === "q niet gehaald" ? `blijft onder ${buy}` : `bij ${buy}`;
  const norms = zone === "KOPEN" ? `boven ${buy}` :
    zone === "HOUDEN" ? `onder ${buy}${holding ? `, boven ${holding}` : ""}` :
      zone === "VERKOPEN" ? `onder ${holding ?? buy}` : buyTest;
  if (run.geen_oordeel) return <div className="analysis-outcome">
    <p className="analysis-zone"><Badge tone="warn">geen oordeel</Badge></p>
    <p>{run.geen_oordeel}</p>
  </div>;
  if (blocked) return <div className="analysis-outcome">
    <p className="analysis-zone"><span className="muted">Modelzone</span>
      <Badge>{String(doc(run.modelzone).status)}</Badge></p>
    <Blocked run={run} onNew={onNew} />
  </div>;
  const qBadge = ["q gehaald", "q niet gehaald"].includes(head.q_bij_p0) && <Badge>{head.q_bij_p0}</Badge>;
  return <div className="analysis-outcome">
    {advice ? <p className="analysis-zone"><strong>{advice.uitkomst}</strong>
      {reason !== null && <span className="muted">model: {zoneName(run.modelzone)}</span>}{qBadge}</p> :
      <p className="analysis-zone"><span className="muted">Modelzone</span>
        {zone || typeof doc(run.modelzone).status !== "string" ? <strong>{zoneName(run.modelzone)}</strong> :
          <Badge>{zoneName(run.modelzone)}</Badge>}
        {qBadge}
        {run.aanbevelingsopdracht?.status === "bezig" && <span className="muted">advies volgt</span>}</p>}
    {advice && <div className="analysis-deviation">
      <p className="clamp-3">{advice.these}</p>
      {reason !== null && (reason ? <p className="clamp-3"><span className="muted">Waarom afwijkend:</span> {reason}</p> :
        <p className="muted">Het advies wijkt af van de modelzone, zonder afwijkingsreden.</p>)}
      <button type="button" className="link" onClick={onAdvice}>volledig advies</button>
    </div>}
    <p className="analysis-sentence">
      {irr === null ? <>{price} is het gewogen rendement niet vastgesteld: {statusText(head.irr)}.</> :
        <>{price} levert het aandeel gewogen <span className="mono">{formatPercent(irr)}</span> per jaar over {run.h} jaar op: {norms}.</>}
    </p>
  </div>;
}

// --- Eerste broncontrole: opgeslagen omslagafstand per bronpost (v9) --------------------------

const postNames: Record<string, string> = {
  "opening.cash": "kas", "opening.bruto_schuld": "bruto schuld", "opening.aandelen": "aandelen",
  "opening.werkkapitaal": "werkkapitaal", "opening.omzet": "omzet",
  "ev_posten.kortlopende_beleggingen": "kortlopende beleggingen", "ev_posten.minderheidsbelangen": "minderheidsbelangen",
};
const postName = (path: string) => (Object.hasOwn(postNames, path) ? postNames[path] : undefined) ?? path;

function postAmount(path: string, value: Value | undefined, currency: string | null): string {
  const shown = numberText(value);
  if (shown === null) return missing;
  const size = Math.abs(Number(shown));
  const [divisor, scale] = size >= 1e9 ? [1e9, "mrd"] : size >= 1e6 ? [1e6, "mln"] : [1, ""];
  const unit = path === "opening.aandelen" ? null : currency;
  return [unit, formatAmount(String(Number(shown) / divisor)), scale].filter(Boolean).join(" ");
}

// Spec 33: de datum alleen bij posten die AIMM uit de openingsdatum vulde.
function openingDate(run: Analysis, path: string): string | null {
  const opening = run.openingsdatum == null ? null : doc(run.openingsdatum);
  const filled = Array.isArray(opening?.posten) && opening.posten.includes(path);
  return filled && typeof opening?.datum === "string" ? formatDate(opening.datum) : null;
}

const distance = (post: Record<string, Value>) => `${formatPercent(String(post.afstand))} ${String(post.richting)}`;
const zoneThen = (value?: Value) => zoneOf(value) ?? String(doc(value).status ?? missing);

// Resultaat 1 en 2 van de broncontrole-opdracht: de knop, of waarom er geen document is.
function SourceCheckOrder({ run, securityId, onLocked }: { run: Analysis; securityId: string; onLocked: () => void }) {
  const [busy, setBusy] = useState(false);
  const [started, setStarted] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  const order = run.broncontrole_opdracht;
  if (order == null) return null;
  const period = /^\d{4}-\d{2}-\d{2}$/.test(order.periode) ? formatDate(order.periode) : order.periode;
  if (order.documenten === 0) return <p className="muted">Geen extra jaarverslag of kwartaalbericht voor {period} in het dossier.</p>;
  if (started) return <StatusLine>Cijfers worden gelezen; de uitkomst verschijnt in Bevestiging. <a href="#bevestiging">Naar Bevestiging</a></StatusLine>;
  async function start() {
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true); setFailure(null);
    try {
      await startSourceCheck(securityId, run.samenvatting.id, controller.signal);
      if (!controller.signal.aborted) setStarted(true);
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setFailure(errorMessage(error));
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }
  return <>
    <button type="button" disabled={busy} onClick={start}>Laat {postName(order.post)} controleren</button>
    {failure && <p role="alert">{failure}</p>}
  </>;
}

function SourceCheck({ run, securityId, onLocked }: { run: Analysis; securityId: string; onLocked: () => void }) {
  if (run.broncontrole == null) return null;
  const check = doc(run.broncontrole);
  const currency = run.samenvatting.valuta;
  const posts = Array.isArray(check.posten) ? check.posten.map(doc) : [];
  const first = posts.find((post) => post.afstand != null);
  let heading: string;
  let lines: string[] = [];
  if (check.status !== "bruikbaar") heading = statusText(run.broncontrole);
  else if (!first) heading = "Geen bronpost verandert de modelzone binnen 50%.";
  else {
    const path = String(first.post);
    const name = postName(path);
    heading = `${name.charAt(0).toUpperCase()}${name.slice(1)} ligt het dichtst bij een omslag.`;
    lines = [
      `Is ${name} ${distance(first)}, ${postAmount(path, first.waarde_dan, currency)} in plaats van ${postAmount(path, first.waarde, currency)}, dan wordt de modelzone ${zoneThen(first.modelzone)}.`,
      `Waarom deze eerst: de kleinste afstand van alle posten, en de waarde is ${String(first.zekerheid)}.`,
    ];
  }
  return <section className="analysis-source-check" aria-label="Eerste broncontrole">
    <h3>Eerste broncontrole</h3>
    <p><strong>{heading}</strong></p>
    {lines.map((line) => <p key={line}>{line}</p>)}
    {first && <SourceCheckOrder run={run} securityId={securityId} onLocked={onLocked} />}
    <details>
      <summary>Alle posten ({posts.length})</summary>
      <Table label="Alle posten" kind="broncontrole" columns={["Post", "Waarde", "Zekerheid", "Herkomst", "Afstand", "Modelzone dan"]}
        rows={posts.map((post) => {
          const path = String(post.post);
          const date = openingDate(run, path);
          return {
            key: path,
            cells: [
              date ? <Fragment key="post">{postName(path)}<small className="analysis-post-date muted">per {date}</small></Fragment> : postName(path),
              <span key="value" className="mono">{postAmount(path, post.waarde, currency)}</span>,
              String(post.zekerheid),
              typeof post.herkomst === "string" && post.herkomst ? reasonText(post.herkomst) : "—",
              post.afstand != null ? <span key="distance" className="mono">{distance(post)}</span> : typeof post.uitkomst === "string" ? post.uitkomst : "—",
              post.afstand != null ? zoneThen(post.modelzone) : "—",
            ],
          };
        })} />
    </details>
    <p className="muted">Samenhangende posten, zoals kas en schuld in een cashpool, toetst deze controle niet.</p>
  </section>;
}

// De prijsladder: alleen opgeslagen waarden; het scherm kiest alleen schaal en plaats.
function PriceLadder({ run }: { run: ViewedAnalysis }) {
  const head = run.samenvatting;
  const model = zoneOf(run.modelzone);
  const advice = run.advice?.uitkomst;
  const advised = advice === "KOPEN" || advice === "HOUDEN" || advice === "VERKOPEN" ? advice : null;
  const buy = usable(head.koopgrens);
  const hold = usable(run.houdprijs);
  const money = (value: string) => formatAmount(value);
  const values = [head.p0, buy, hold].filter((v): v is string => v !== null).map(Number);
  const spread = Math.max(...values) - Math.min(...values) || Math.max(...values) * 0.2 || 1;
  const low = Math.max(0, Math.min(...values) - spread * 0.35);
  const high = Math.max(...values) + spread * 0.35;
  const at = (value: string | number) => `${((Number(value) - low) / (high - low)) * 100}%`;
  const equal = buy !== null && hold !== null && Number(buy) === Number(hold);
  const close = buy !== null && hold !== null && !equal &&
    Math.abs(Number(hold) - Number(buy)) / (high - low) < 0.18;
  const priceNearHold = hold !== null && Math.abs(Number(hold) - Number(head.p0)) / (high - low) < 0.1;
  const currency = head.valuta ?? "";
  const zones = [
    buy !== null && { key: "kopen", name: "KOPEN", from: low, to: Number(buy) },
    buy !== null && hold !== null && !equal && { key: "houden", name: "HOUDEN", from: Number(buy), to: Number(hold) },
    // Zonder houdprijs geen VERKOPEN-zone: een ontbrekende grens tekent geen zone.
    hold !== null && { key: "verkopen", name: "VERKOPEN", from: Number(hold), to: high },
  ].filter((zone): zone is { key: string; name: string; from: number; to: number } => Boolean(zone));
  const label = [
    "Prijsladder:",
    buy !== null ? `koopgrens ${money(buy)} ${currency},` : `koopgrens ${statusText(head.koopgrens)},`,
    `koers ${money(head.p0)} ${currency},`,
    hold !== null ? `houdprijs ${money(hold)} ${currency}.` : `houdprijs ${statusText(run.houdprijs)}.`,
    buy !== null && hold !== null ? (equal ? "Tot en met de koopgrens KOPEN, daarboven VERKOPEN." :
      "Tot en met de koopgrens KOPEN, tot de houdprijs HOUDEN, daarboven VERKOPEN.") : "",
    model ? `Modelzone ${model}.` : "",
    advised ? `Advies ${advised}.` : "",
  ].filter(Boolean).join(" ");
  // Tekens voor model en advies onder het midden van hun zone; een smal vak knipt ze niet weg.
  const middle = (name: string | null) => {
    const zone = zones.find((item) => item.name === name);
    return zone ? ((zone.from + zone.to) / 2 - low) / (high - low) * 100 : null;
  };
  const modelAt = middle(model);
  const adviceAt = middle(advised);
  type Mark = { key: string; dots: string; text: string; at: number };
  const marks: Mark[] = modelAt !== null && modelAt === adviceAt ? [{ key: "beide", dots: "◆●", text: "model en advies", at: modelAt }] : [
    modelAt !== null && { key: "model", dots: "◆", text: "model", at: modelAt },
    adviceAt !== null && { key: "advies", dots: "●", text: "advies", at: adviceAt },
  ].filter((mark): mark is Mark => Boolean(mark));
  const marksClose = marks.length > 1 && Math.abs((marks[0]?.at ?? 0) - (marks[1]?.at ?? 0)) < 30;
  return <figure className="ladder" aria-label={label} role="img">
    <div className="ladder-price-label" style={{ left: at(head.p0) }}>Koers <span className="mono">{money(head.p0)}</span></div>
    <div className="ladder-bar">
      {zones.map((zone) => <span key={zone.key} className={`ladder-zone ladder-${zone.key}`}
        style={{ left: at(zone.from), width: `calc(${at(zone.to)} - ${at(zone.from)})` }}>{zone.name}</span>)}
      {buy !== null && <span className="ladder-line" style={{ left: at(buy) }} />}
      {hold !== null && !equal && <span className="ladder-line" style={{ left: at(hold) }} />}
      <span className="ladder-line ladder-price" style={{ left: at(head.p0) }} />
    </div>
    {marks.length > 0 && <div className={`ladder-marks${marks.length > 1 && marksClose ? " ladder-marks-two" : ""}`} aria-hidden="true">
      {/* De stip staat op het midden van haar zone; het label staat ernaast en verschuift de stip niet. */}
      {marks.map((mark, i) => <span key={mark.key} style={{ left: `${mark.at}%` }}
        className={`ladder-mark ladder-mark-${mark.key}${mark.at > 70 ? " ladder-mark-end" : ""}${i > 0 && marksClose ? " ladder-mark-low" : ""}`}>
        <span className="ladder-dot">{mark.dots}</span><span className="ladder-mark-text">{mark.text}</span></span>)}
    </div>}
    <div className="ladder-labels">
      {buy !== null && <span className={`ladder-label${close ? " ladder-label-left" : ""}`} style={{ left: at(buy) }}>
        <span className="ladder-long">Koopgrens K(q) </span><span className="ladder-short">Koopgrens </span>
        <span className="mono">{money(buy)}</span></span>}
      {hold !== null && !equal && <span className={`ladder-label${close || priceNearHold ? " ladder-label-right" : ""}`} style={{ left: at(hold) }}>
        Houdprijs <span className="mono">{money(hold)}</span></span>}
    </div>
    <div className="ladder-axis" aria-hidden="true">
      {ticks(low, high).map((tick, i, all) => <span key={tick} style={{ left: at(tick) }}
        className={i === all.length - 1 ? "ladder-axis-last" : undefined}>
        <span className="mono">{formatAmount(String(tick), 0, 2)}</span>{i === all.length - 1 && ` ${currency}`}</span>)}
    </div>
    {(buy === null || hold === null) && <figcaption className="card-note">
      {buy === null && <span>Koopgrens: {statusText(head.koopgrens)}</span>}
      {hold === null && <span>Houdprijs: {statusText(run.houdprijs)}</span>}
    </figcaption>}
  </figure>;
}

// --- Kerncijfers en omslag: alleen opgeslagen waarden --------------------------------------

const firstReason = (value?: Value) => {
  const reason = strings(doc(value).redenen)[0];
  return reason === undefined ? null : reasonText(reason);
};

// De kasbrug in woorden; `null` is een run van vóór versie 7.
function bridgeWords(run: Analysis): string {
  if (run.kasbrugtoets == null) return "niet berekend in deze versie";
  const test = doc(run.kasbrugtoets);
  if (test.status === "aansluitend") return `sluit aan op ${String(test.boekjaar ?? missing)}`;
  if (test.status === "afwijkend") return test.duiding === "verklaard" ? "wijkt af, verklaard" : "wijkt af, niet verklaard";
  return firstReason(run.kasbrugtoets) ?? statusText(run.kasbrugtoets);
}

const bridgeDeviates = (run: Analysis) => run.kasbrugtoets != null && doc(run.kasbrugtoets).status === "afwijkend";

function Figure({ name, children }: { name: string; children: ReactNode }) {
  return <div className="analysis-figure"><p className="analysis-figure-value">{children}</p>
    <p className="analysis-figure-name">{name}</p></div>;
}

// Een opgeslagen maat als percentage met status, of de reden waarom ze ontbreekt.
function percentOrReason(value: Value | null | undefined, words: (shown: ReactNode) => ReactNode, decimals = 2): ReactNode {
  const shown = stored(value);
  if (shown !== null) return <>{words(<span className="mono">{formatPercent(shown, decimals, 2)}</span>)}<Duiding value={value} /></>;
  return <span className="muted">{value == null ? "niet berekend in deze versie" : firstReason(value) ?? statusText(value)}</span>;
}

// De kasbrug als statusbadge naast het kasrendement; de volledige toets staat onder Onderbouwing.
function bridgeBadge(run: Analysis): ReactNode {
  if (run.kasbrugtoets == null) return null;
  const test = doc(run.kasbrugtoets);
  if (test.status === "aansluitend" || (test.status === "afwijkend" && test.duiding === "verklaard")) return null;
  return <> <span title={bridgeWords(run)}><Badge tone="warn">{test.status === "afwijkend" ? "kasbrug wijkt af" : "kasbasis onbewezen"}</Badge></span></>;
}

// Resultaat 3 van ‘oordeel eerst’: hoeveel en hoe zeker, alleen opgeslagen waarden.
function KeyFigures({ run }: { run: Analysis }) {
  const stress = run.stress == null ? null : doc(run.stress);
  const limit = numberText(stress?.positielimiet);
  const path = typeof stress?.rol === "string" ? role(stress.rol) : null;
  return <div className="analysis-figures">
    <Figure name="positielimiet">{stress === null ? <span className="muted">niet in deze versie</span> :
      limit === null ? <span className="muted">niet vastgesteld</span> :
        <>hooguit <span className="mono">{formatPercent(limit)}</span> van je portefeuille</>}</Figure>
    <Figure name="stressverlies">{percentOrReason(stress?.verlies_p0, (shown) =>
      <>{shown} verlies{path && ` in ${path}`} over {run.h} jaar</>)}</Figure>
    <Figure name="kans onder de eis">{percentOrReason(run.kans_onder_eis, (shown) => <>{shown} kans onder je eis</>, 0)}</Figure>
    <Figure name="kasrendement jaar 1">{percentOrReason(run.kasrendement_j1, (shown) => shown)}{bridgeBadge(run)}</Figure>
  </div>;
}

// Resultaat 2: wat de koper in jaar H moet betalen, in twee zinnen met opgeslagen waarden.
function BuyerAtHorizon({ run }: { run: Analysis }) {
  const head = run.samenvatting;
  const measure = run.gewogen_multiplemaat;
  const multiple = stored(run.gewogen_omslagmultiple);
  const now = measure === "EV/EBITDA" ? stored(run.multiples.bij_p0.ev_ebitda) :
    measure === "P/FCFE" ? numberText(doc(run.p_fcfe_toets).multiple) : null;
  const band = doc(run.multiples.ev_band);
  const low = numberText(band.laag), high = numberText(band.hoog);
  const ke = stored(run.omslag_k_e);
  const index = numberText(doc(doc(doc(run.omgekeerde_toets.vaste_invoer).markt).indexrendement).waarde);
  const one = (value: string) => formatMultiple(value, 1);
  return <div className="analysis-buyer">
    {multiple !== null ? <p>Voor {formatPercent(head.q, 0, 2)} moet de koper over {run.h} jaar{" "}
      <span className="mono">{formatMultiple(multiple)}</span>{measure && ` ${measure}`} betalen
      {now !== null || (measure === "EV/EBITDA" && low !== null && high !== null) ? "; " : ""}
      {now !== null && <>nu <span className="mono">{one(now)}</span></>}
      {now !== null && measure === "EV/EBITDA" && low !== null && high !== null && ", "}
      {measure === "EV/EBITDA" && low !== null && high !== null && <>eigen band <span className="mono">{formatAmount(low, 1)}–{one(high)}</span></>}.
      <Duiding value={run.gewogen_omslagmultiple} /></p> :
      <p className="muted">Verkoopmultiple voor {formatPercent(head.q, 0, 2)}: {run.gewogen_omslagmultiple == null ? missing :
        firstReason(run.gewogen_omslagmultiple) ?? statusText(run.gewogen_omslagmultiple)}</p>}
    {ke !== null ? <p>Op kasstromen gewaardeerd krijgt die koper <span className="mono">{formatPercent(ke)}</span>, tegen{" "}
      <span className="mono">{run.eigenvermogenskosten === null ? "onbeschikbaar" : formatPercent(run.eigenvermogenskosten)}</span> kapitaalkosten
      {index !== null && <> en <span className="mono">{formatPercent(index)}</span> voor de index</>}.
      <Duiding value={run.omslag_k_e} /></p> :
      <p className="muted">Omslag-kₑ: {run.omslag_k_e == null ? missing : firstReason(run.omslag_k_e) ?? statusText(run.omslag_k_e)}</p>}
  </div>;
}

// Resultaat 4: de omslag die ‘Aannames’ als dichtst bij omslag markeert; zonder die strook niets.
function turnText(run: Analysis): string | null {
  const strip = run.aannames == null ? null : nearestStrip(run.aannames);
  return strip ? turnSummary(strip) : null;
}

function TurnLine({ run }: { run: Analysis }) {
  const text = turnText(run);
  return text === null ? null : <p className="analysis-turn"><span className="muted">Dichtst bij omslag:</span> {text}</p>;
}

// --- Waarom en wanneer omslaan ---------------------------------------------------------------

function whyLine(run: Analysis): string {
  const turn = turnText(run);
  const growth = stored(run.omgekeerde_toets.omzetgroei);
  return [turn && `Dichtst bij omslag: ${turn}`,
    growth !== null && `omzetgroei tot de koers ${formatPercent(growth)} per jaar`].filter(Boolean).join(" · ");
}

function Tile({ title, value, line, measure }: {
  title: string; value: ReactNode; line: string; measure?: Value | null;
}) {
  // Een waarde met een andere status dan bruikbaar toont status en reden; de reden gaat vóór de vaste regel.
  const status = doc(measure).status;
  const reason = typeof status === "string" && status !== "bruikbaar" && stored(measure) !== null ? firstReason(measure) : null;
  const shown = reason ? `${reason} · ${line}` : line;
  return <div className="analysis-tile"><h4>{title}</h4>
    <p className="analysis-tile-value">{value}{reason !== null && typeof status === "string" && <> <Badge>{status}</Badge></>}</p>
    <p className="analysis-tile-line" title={shown}>{shown}</p></div>;
}

function tileValue(value: Value | null | undefined, format: Formatter, suffix?: string | null): ReactNode {
  if (value == null) return <span className="muted">{missing}</span>;
  const shown = stored(value);
  return shown === null ? <span className="muted">{statusText(value)}</span> :
    <span className="mono">{format(shown)}{suffix ? ` ${suffix}` : ""}</span>;
}

function Why({ run, money, securityId, onLocked }: { run: Analysis; money: Formatter; securityId: string; onLocked: () => void }) {
  const weight = doc(run.omslaggewicht);
  const points = numberText(weight.waarde);
  return <>
    <div className="analysis-tiles analysis-tiles-2">
      <Tile title="Omzetgroei tot de koers" value={tileValue(run.omgekeerde_toets.omzetgroei, formatPercent)}
        line="per jaar in Basis, bij vaste marges" measure={run.omgekeerde_toets.omzetgroei} />
      <Tile title="Omslaggewicht" value={run.omslaggewicht == null ? <span className="muted">{missing}</span> :
        points !== null ? <span className="mono">{formatAmount(points, 1)} pp</span> : <span className="muted">{statusText(run.omslaggewicht)}</span>}
        line={points !== null && typeof weight.scenario === "string" ? `naar ${role(weight.scenario)} → ${zoneThen(weight.modelzone)}` : "gewicht dat de zone omslaat"} />
    </div>
    <SourceCheck run={run} securityId={securityId} onLocked={onLocked} />
    <Scenarios run={run} money={money} />
  </>;
}

// De normen waarmee deze analyse rekende, met hun herkomst; onder Jouw beslissing.
function Norms({ run }: { run: Analysis }) {
  return <>
    <Table label="Normen" kind="normherkomst" stack={false} fit columns={["Norm", { label: "Waarde (%)", numeric: true }, "Herkomst"]}
      rows={normVelden.map(([key, label]) => {
        const value = numberText(doc(run.normen)[key]);
        const source = doc(doc(run.normherkomst)[key]);
        const reason = typeof source.reden === "string" ? reasonText(source.reden) : null;
        const origin = source.bron === "beslisprofiel" ? "standaard" :
          source.bron === "eigenaar" ? `eigen${reason ? `: ${reason}` : ""}` : reason ?? "—";
        return { key, cells: [label, value === null ? key === "houdgrens" ? "uit" : "—" : formatPercent(value, 0, 2, "").trim(),
          <span key={key} className="clamp-2">{origin}</span>] };
      })} />
  </>;
}

function normsSummary(run: Analysis): string {
  const norms = doc(run.normen);
  const q = numberText(norms.q) ?? run.samenvatting.q;
  const hold = numberText(norms.houdgrens);
  return `q ${formatPercent(q, 0, 2)} · houdgrens ${hold === null ? "uit" : formatPercent(hold, 0, 2)}`;
}

// --- Onderbouwing ----------------------------------------------------------------------------

function basisLine(run: Analysis): string {
  const reservations = run.beslissende_lacunes == null ? null : `${run.beslissende_lacunes.length} voorbehouden`;
  return [`${run.scenarios.length} scenario's`, reservations, `kasbrug ${bridgeWords(run)}`].filter(Boolean).join(" · ");
}

function Bridge({ run }: { run: Analysis }) {
  if (run.kasbrugtoets == null) return <p className="muted">Kasbrugtoets niet berekend in deze versie.</p>;
  const test = doc(run.kasbrugtoets);
  const currency = run.samenvatting.valuta;
  const mln = (value?: Value) => {
    const shown = numberText(value);
    return shown === null ? "—" : <span className="mono">{formatAmount(String(Number(shown) / 1e6), 1)}</span>;
  };
  const rows = Array.isArray(test.rijen) ? test.rijen.map(doc) : [];
  return <>
    <p>{bridgeWords(run)}{typeof test.definitie === "string" && <span className="muted"> · {test.definitie}</span>}</p>
    <dl className="analysis-fields">
      <div><dt>Boekjaar</dt><dd>{String(test.boekjaar ?? missing)}</dd></div>
      <div><dt>Gerealiseerd</dt><dd><Measure value={test.gerealiseerd} format={(v) => formatAmount(String(Number(v) / 1e6), 1)} suffix={`${currency ?? ""} mln`.trim()} /></dd></div>
      <div><dt>Basis J1</dt><dd>{mln(test.basis_j1)} {test.basis_j1 != null && `${currency ?? ""} mln`.trim()}</dd></div>
    </dl>
    {rows.length > 0 && <Table label={`Kasbrug per post, in miljoenen ${currency ?? ""}`.trim()} stack={false}
      columns={[`Post · ${currency ?? ""} mln`.trim(), "Gerealiseerd", "Basis J1", "Verschil"]}
      rows={rows.map((row) => ({ key: String(row.naam), cells: [String(row.naam), mln(row.gerealiseerd), mln(row.basis_j1), mln(row.verschil)] }))} />}
    {strings(test.redenen).map((reason, i) => <p key={i} className="analysis-reasons">{reasonText(reason)}</p>)}
  </>;
}

function Payout({ run }: { run: Analysis }) {
  const payout = doc(run.uitkeringsrendement);
  const total = doc(payout.totaal);
  const version = payout.status === missing;
  return <section className="analysis-section">
    <h3>{version ? "Uitkeringsrendement" : `${run.rekenversie >= 5 ? "Netto" : "Bruto"} uitkeringsrendement`}</h3>
    <p>{version ? <span className="muted">{missing}</span> : <Measure value={payout.totaal} format={formatPercent} />}
      {!version && typeof total.periode === "string" && <small> · {total.periode}, {String(total.grondslag)}</small>}</p>
  </section>;
}

// De grondslag van één multiple bij P0: periode en datum van de aandelenstand.
function p0Basis(value: Value | undefined): string | null {
  const maat = doc(value);
  const date = typeof maat.aandelen_datum === "string" ? `aandelen per ${formatDate(maat.aandelen_datum)}` : null;
  return [formatMeasurementPeriod(doc(maat.periode)), date].filter(Boolean).join(" · ") || null;
}

// --- Scenario-aannames en herkomst per scenario: leesbaar en één keer ------------------------

const same = (a: Value | undefined, b: Value | undefined) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null);

// Eenheid in de rijnaam: percentages in %, totalen in miljoenen van de valuta, bedragen per aandeel in de valuta.
function unitOf(key: string, currency: string | null): string | null {
  if (percentFields.has(key)) return "%";
  if (totalFields.has(key)) return `${currency ?? ""} mln`.trim();
  if (perShareFields.has(key)) return currency;
  return null;
}

function cellText(key: string, value: Value | undefined, currency: string | null, withUnit = false): string {
  if (value == null) return "—";
  if (typeof value === "boolean") return value ? "ja" : "nee";
  const shown = numberText(value);
  if (shown !== null && /^-?\d+(?:\.\d+)?(?:e[+-]?\d+)?$/i.test(shown)) {
    if (percentFields.has(key)) return withUnit ? formatPercent(shown) : formatPercent(shown, 2, 2, "").trim();
    const text = totalFields.has(key) ? formatAmount(String(Number(shown) / 1e6), 1) :
      perShareFields.has(key) ? formatAmount(shown) : formatAmount(shown, 0, 4);
    const unit = unitOf(key, currency);
    return withUnit && unit ? `${text} ${unit}` : text;
  }
  if (typeof value === "string") return reasonText(value);
  if (Array.isArray(value)) return value.map((item) => cellText(key, item, currency, withUnit)).join(", ");
  const parts = Object.entries(doc(value)).map(([k, v]) => `${nameOf(k).toLowerCase()} ${cellText(k, v, currency, true)}`);
  // Een lege aandelenbeloning is de cash-equivalente variant.
  return parts.length > 0 ? parts.join(", ") : key === "sbc" ? "cashbeloning" : "—";
}

// Een verkoopmultiple als getal, of de opgeslagen keuze als tekst (P/FCFE ‘zonder herwaardering’).
function multipleOrText(value: Value | undefined): string {
  const shown = numberText(value);
  if (shown === null) return value == null ? "—" : cellText("", value, null);
  return Number.isFinite(Number(shown)) ? formatMultiple(shown) : shown;
}

const rowName = (key: string, currency: string | null) => {
  const unit = unitOf(key, currency);
  return `${nameOf(key)}${unit ? ` (${unit})` : ""}`;
};

function ScenarioInputs({ scenario, currency, baseline }: {
  scenario: Record<string, Value>; currency: string | null; baseline: ReadonlySet<string>;
}) {
  const source = (key: string, i: number) =>
    baseline.has(`scenarios[${scenario.rol}].jaren[${i + 1}].${key}`) ? "volgt de basislijn" : "agentaanname";
  const years = Array.isArray(scenario.jaren) ? scenario.jaren.map(doc) : [];
  const buffer = Array.isArray(scenario.bufferpad) ? scenario.bufferpad : null;
  const series: [string, Value[]][] = [...new Set(years.flatMap((year) => Object.keys(year)))]
    .map((key) => [key, years.map((year) => year[key] ?? null)]);
  if (buffer) series.push(["bufferpad", buffer.slice(1, years.length + 1)]);
  const constant = ([key, values]: [string, Value[]]) => years.length > 1 &&
    values.every((value, i) => same(value, values[0]) && source(key, i) === source(key, 0));
  const varying = series.filter((row) => !constant(row));
  const fixed = series.filter(constant);
  const { rol, gewicht, terminaal, verkoopaanname } = scenario;
  const other = omit(scenario, ["rol", "jaren", "bufferpad", "gewicht", "terminaal", "verkoopaanname"]);
  const sale = doc(verkoopaanname);
  const terminal = Object.entries(doc(terminaal)).map(([key, value]) => `${nameOf(key).toLowerCase()} ${cellText(key, value, currency, true)}`);
  const name = typeof rol === "string" ? role(rol) : missing;
  return <section className="analysis-section">
    <h4>{name}{gewicht != null && <span className="muted"> · kans <span className="mono">{numeric(gewicht, chanceFormat)}</span></span>}</h4>
    {varying.length > 0 && <Table label={`Aannames ${name}`} kind="aannames-jaar" stack={false}
      columns={["Aanname", ...years.map((_, i) => `Jaar ${i + 1}`)]}
      rows={varying.map(([key, values]) => ({ key, cells: [rowName(key, currency),
        ...years.map((_, i) => <div key={i}><span className="mono">{cellText(key, values[i], currency)}</span>
          {values[i] != null && <div className="muted">{source(key, i)}</div>}</div>)] }))} />}
    <ul className="analysis-values">
      {fixed.length > 0 && <li>In elk jaar: {fixed.map(([key, values]) => `${nameOf(key).toLowerCase()} ${cellText(key, values[0], currency, true)}${values[0] == null ? "" : ` (${source(key, 0)})`}`).join(", ")}</li>}
      {buffer && buffer.length > 0 && <li>Kasbuffer bij opening <span className="mono">{cellText("bufferpad", buffer[0], currency, true)}</span></li>}
      {terminal.length > 0 && <li>Terminaal: {terminal.join(", ")}</li>}
      {verkoopaanname != null && <li>Verkoop op H: {typeof sale.naam === "string" ? sale.naam : missing}
        {Object.entries(sale).filter(([key]) => key !== "naam").map(([key, value]) =>
          ` · ${nameOf(key)} ${key === "ev_ebitda" || key === "p_fcfe" ? multipleOrText(value) : cellText(key, value, currency, true)}`).join("")}</li>}
      {Object.entries(other).map(([key, value]) => <li key={key}>{nameOf(key)}: {cellText(key, value, currency, true)}</li>)}
    </ul>
  </section>;
}

// De vaste invoer zonder scenario's en marktinvoer, en zonder wat elders gelijk al staat.
function FixedRest({ run, fixed, money }: { run: Analysis; fixed: Record<string, Value>; money: Formatter }) {
  const elsewhere: Record<string, Value | undefined> = {
    opening: run.opening, methode: run.methode, k_e_zoekinterval: run.k_e_zoekinterval ?? null,
  };
  const equalNumber = (a: Value | undefined, b: number | string) => numberText(a) !== null && Number(numberText(a)) === Number(b);
  const rest = Object.fromEntries(Object.entries(fixed).filter(([key, value]) =>
    !["scenarios", "markt", "beslissende_lacunes"].includes(key) && !(Object.hasOwn(elsewhere, key) && same(value, elsewhere[key])) &&
    !(key === "h" && equalNumber(value, run.h)) && !(key === "n" && equalNumber(value, run.n)) &&
    !(key === "p0" && equalNumber(value, run.samenvatting.p0))));
  return <>
    <p className="muted">Scenario-aannames staan onder Scenario-aannames, de marktinvoer onder Marktinvoer en de
      beslissende lacunes onder Voorbehouden.</p>
    {Object.keys(rest).length > 0 && <Facts value={rest} field="vaste_invoer" money={money} />}
  </>;
}

// Eén regel als een uitkomst in alle scenario's dezelfde reden heeft en geen waarde.
function sharedReason(values: Value[]): string | null {
  const shown = values.map(doc);
  const first = shown[0];
  if (!first || shown.some((item) => item.waarde != null || item.verschil != null)) return null;
  const key = (item: Record<string, Value>) => JSON.stringify([item.status, item.redenen]);
  if (!shown.every((item) => key(item) === key(first))) return null;
  return [typeof first.status === "string" ? first.status : null, ...strings(first.redenen).map(reasonText)].filter(Boolean).join(": ");
}

// `withSale`: alleen als ‘Scenario-aannames’ de verkoopaanname niet al toont (oudere runs).
function PerScenario({ run, withSale }: { run: Analysis; withSale: boolean }) {
  const currency = run.samenvatting.valuta;
  const longTerm = sharedReason(run.scenarios.map((s) => s.langetermijnrendement));
  const index = sharedReason(run.scenarios.map((s) => s.indexvergelijking));
  const bridges = run.scenarios.filter((s) => s.horizonbrug != null);
  const keys = [...new Set(bridges.flatMap((s) => Object.keys(doc(s.horizonbrug))))];
  const columns: string[] = ["Scenario"];
  if (withSale) columns.push("Verkoopaanname");
  if (longTerm === null) columns.push("Impliciet LT-rendement");
  if (index === null) columns.push("Indexvergelijking");
  return <>
    {columns.length > 1 && <Table label="Per scenario" kind="herkomst" stack={false} columns={columns} rows={run.scenarios.map((s) => {
      const cells: ReactNode[] = [role(s.rol)];
      if (withSale) cells.push(typeof s.verkoopaanname?.naam === "string" ? s.verkoopaanname.naam : "—");
      if (longTerm === null) cells.push(<Measure key="lt" value={s.langetermijnrendement} format={formatPercent} />);
      if (index === null) {
        const compare = doc(s.indexvergelijking);
        cells.push(<Fragment key="index">{compare.verschil != null && <span className="mono">{numeric(compare.verschil, (v) => formatPercent(v, 2, 2, "pp"))}</span>}
          {typeof compare.status === "string" && compare.status !== "bruikbaar" && <> <Badge>{compare.status}</Badge></>}
          {strings(compare.redenen).map((reason, i) => <span key={i} className="analysis-reasons">{reasonText(reason)}</span>)}</Fragment>);
      }
      return { key: s.rol, cells };
    })} />}
    {longTerm !== null && <p>Impliciet LT-rendement, alle scenario&apos;s: {longTerm}</p>}
    {index !== null && <p>Indexvergelijking, alle scenario&apos;s: {index.replace(/\.$/, "")}. Het indexrendement staat onder Marktinvoer.</p>}
    <h4>Jaar-H-brug</h4>
    {bridges.length === 0 ? <p className="muted">{missing}</p> :
      <Table label="Jaar-H-brug" kind="horizonbrug" stack={false} columns={["Post", ...bridges.map((s) => ({ label: role(s.rol), numeric: true }))]}
        rows={keys.map((key) => ({ key, cells: [key === "aandelen" ? `${nameOf(key)} (mln)` : rowName(key, currency),
          ...bridges.map((s) => {
            const value = doc(s.horizonbrug)[key];
            return <span key={s.rol} className="mono">{key === "aandelen" && numberText(value) !== null ?
              formatAmount(String(Number(numberText(value)) / 1e6), 1) : cellText(key, value, currency)}</span>;
          })] }))} />}
  </>;
}

function MoreData({ run, parent, money }: { run: Analysis; parent?: AnalysisSummary; money: Formatter }) {
  const head = run.samenvatting;
  const stress = doc(run.stress);
  const test = run.omgekeerde_toets;
  const fixed = doc(test.vaste_invoer);
  const baseline = new Set(run.basislijnpaden);
  const interval = doc(test.interval);
  const groei = doc(test.omzetgroei);
  const terugrekening = doc(test.terugrekening);
  const history = run.multiples;
  const p0 = history.bij_p0;
  const evBasis = doc(doc(p0.ev_ebitda).periode);
  const evPeriod = formatMeasurementPeriod(evBasis);
  // Rekenversie 18 en later: elke multiple bij P0 noemt periode en aandelendatum (AF-12).
  const perMultiple = "aandelen_datum" in doc(p0.kw);
  const basisPerCell = perMultiple || evBasis.kind === "ttm";
  const kwBasis = perMultiple ? p0Basis(p0.kw) : history.laatste_jaar && `boekjaar ${history.laatste_jaar}`;
  const evText = perMultiple ? p0Basis(p0.ev_ebitda) : evPeriod;
  return <>
    {run.ouder_id && <Variant run={run} parentId={run.ouder_id} money={money} oldMoney={amount(parent?.valuta ?? null)} />}
    {Array.isArray(run.gevoeligheden) ? <section className="analysis-section"><h3>Gevoeligheden</h3><Sensitivities run={run} /></section> :
      <p className="analysis-section">Gevoeligheden: {firstReason(run.gevoeligheden) ?? statusText(run.gevoeligheden)}</p>}
    <section className="analysis-section">
      <h3>Historische multiples</h3>
      <Table label="Historische multiples"
        columns={["Boekjaar", { label: nameOf("slotkoers"), numeric: true }, "K/W", "EV/EBITDA", "Koersbron"]} rows={[
        ...history.historie.map((row) => {
          const source = doc(row.koers);
          return { key: row.jaar, cells: [row.jaar, source.slotkoers == null ? "—" : numeric(source.slotkoers, money),
            <Measure key="kw" value={row.multiples.kw} format={formatMultiple} />,
            <Measure key="ev" value={row.multiples.ev_ebitda} format={formatMultiple} />,
            [source.bron, proseDate(source.handelsdatum), sourceLocation(source.vindplaats)].filter(Boolean).join(" · "),
          ] };
        }),
        { key: "band", cells: ["Bandbreedte (bruikbare jaren)", "",
          <Band key="kw" value={history.kw_band} />, <Band key="ev" value={history.ev_band} />, ""] },
        { key: "p0", cells: [basisPerCell ? "Bij P0" : `Bij P0 · boekjaar ${history.laatste_jaar ?? "onbekend"}`, money(head.p0),
          <Fragment key="kw"><Measure value={p0.kw} format={formatMultiple} />
            {basisPerCell && kwBasis && <small className="analysis-post-date muted">{kwBasis}</small>}</Fragment>,
          <Fragment key="ev"><Measure value={p0.ev_ebitda} format={formatMultiple} />
            {evText && <small className="analysis-post-date muted">{evText}</small>}</Fragment>, ""] },
      ]} />
    </section>
    {fixed.markt != null && <MarketInputs value={fixed.markt} money={money} />}
    <div className="split analysis-section">
      <section><h3>Stress en toetsen</h3>
        <p>Houdgrens <Measure value={run.houdgrens} format={formatPercent} /> · gewogen K(houdgrens) <Measure value={run.houdprijs} format={money} /></p>
        <p>Stressverlies bij koers <Measure value={run.stress == null ? undefined : stress.verlies_p0} format={formatPercent} />
          {typeof stress.rol === "string" && <small> · {role(stress.rol).toLowerCase()} pad</small>}</p>
        <p>Stressverlies bij K(q) <Measure value={stress.verlies_koopgrens} format={formatPercent} /></p>
        <p>Positielimiet {run.stress == null ? missing : stress.positielimiet == null ? "niet vastgesteld" :
          `${numeric(stress.positielimiet, formatPercent)} · concentratiegrens bindt ${stress.concentratiegrens_bindt ? "ja" : "nee"}`}</p>
        <h4>P/FCFE op H zonder herwaardering</h4>
        {run.p_fcfe_toets == null ? missing : <Facts value={run.p_fcfe_toets} field="p_fcfe" money={money} />}
      </section>
      <section><h3>Omgekeerde toets</h3>
        <p>Met een uniforme jaarlijkse omzetgroei van {numeric(interval.ondergrens, formatPercent)} tot {numeric(interval.bovengrens, formatPercent)}
          {" "}is gezocht wanneer V0 in Basis gelijk is aan P0 ({money(head.p0)}) binnen de modeltolerantie.</p>
        {groei.waarde != null && terugrekening.berekend != null ? <>
          <div>Bij <Measure value={test.omzetgroei} format={formatPercent} /> omzetgroei per jaar
            komt V0 in Basis op {numeric(terugrekening.berekend, money)} in de terugrekening.</div>
          {terugrekening.tolerantie != null && <p>Modeltolerantie {numeric(terugrekening.tolerantie, amount(head.valuta, 0, 10))}.</p>}
        </> : <p><Measure value={test.omzetgroei} format={formatPercent} /></p>}
        {test.aantal_oplossingen != null && <p>Gevonden oplossingen {numeric(test.aantal_oplossingen, (v) => formatAmount(v, 0))}.</p>}
        {test.vaste_invoer == null ? <p>Vaste aannames · {missing}</p> : <>
          <p>De opgeslagen openingswaarden, EBIT-marge, investeringen, financiering, kapitaalkosten en overige aannames
            bleven vast tijdens het zoeken.</p>
          <details><summary>Vaste aannames</summary><FixedRest run={run} fixed={fixed} money={money} /></details>
        </>}
      </section>
    </div>
    {Array.isArray(fixed.scenarios) && <section className="analysis-section">
      <h3>Scenario-aannames</h3>
      {fixed.scenarios.map((item, i) => <ScenarioInputs key={i} scenario={doc(item)} currency={head.valuta} baseline={baseline} />)}
    </section>}
    <Payout run={run} />
    <section className="analysis-section">
      <h3>Rekenversie en herkomst</h3>
      <p>Rekenversie {run.rekenversie} · contractversie {run.contractversie} · H {run.h} jaar · N {run.n} jaar
        · verkoopmethode {head.verkoopmethode ?? missing}</p>
      <h4>Methode</h4><p>{Object.entries(run.methode).map(([key, value]) => `${nameOf(key).toLowerCase()} ${cellText(key, value, head.valuta)}`).join(" · ")}</p>
      <h4>Herkomst P0 · {formatDate(head.koersdatum)}</h4><Provenance value={run.p0_bron} money={money} field="p0" />
      <h4>kₑ-zoekinterval</h4>
      {run.k_e_zoekinterval == null ? missing : <p>{numeric(run.k_e_zoekinterval.ondergrens, formatPercent)}
        {" – "}{numeric(run.k_e_zoekinterval.bovengrens, formatPercent)}</p>}
      {run.k_e_zoekinterval_bron && <Provenance value={run.k_e_zoekinterval_bron} money={money} />}
      {Object.keys(run.invoerverantwoording).length > 0 ? <>
        <h4>Gevraagde invoer</h4>
        <dl className="analysis-fields">{Object.entries(run.invoerverantwoording).map(([key, text]) =>
          <div key={key}><dt>{nameOf(key)}</dt><dd>{text}</dd></div>
        )}</dl>
      </> : Object.keys(run.aanvullingen).length > 0 && <>
        <h4>Aannames voor ontbrekende invoer</h4>
        <dl className="analysis-fields">{Object.entries(run.aanvullingen).map(([key, item]) => {
          const source = doc(item);
          const format = source.eenheid === "fractie" ? formatPercent : source.eenheid === "bedrag" ? money : assumptionFormat(key, money);
          return <div key={key}>
            <dt>{nameOf(key)}</dt>
            <dd><span className="mono">{numeric(source.waarde, format)}</span>
              <Provenance value={omit(source, ["waarde", "teken"])} money={money} field={key} /></dd>
          </div>;
        })}</dl>
      </>}
      <h4>Openingswaarden</h4>
      <dl className="analysis-fields">{Object.entries(run.opening).map(([key, value]) => {
        const source = doc(run.openingsherkomst[key]);
        const date = openingDate(run, `opening.${key}`);
        const period = key === "omzet" ? formatMeasurementPeriod(doc(source.periode)) :
          date && `per ${date}${doc(run.openingsdatum).soort === "boekjaareinde" ? ", laatste boekjaareinde" : ""}`;
        return <div key={key}>
          <dt>{nameOf(key)}{period && <small className="analysis-post-date muted">{period}</small>}</dt>
          <dd><Facts value={value} field={key} money={money} /><Provenance value={source} money={money} field={key} withPeriod={key !== "omzet"} /></dd>
        </div>;
      })}</dl>
      <h4>Multiples van P[H] in Basis</h4>
      <p>K/W <Measure value={history.op_h.kw} format={formatMultiple} /> · EV/EBITDA <Measure value={history.op_h.ev_ebitda} format={formatMultiple} /></p>
      <PerScenario run={run} withSale={!Array.isArray(fixed.scenarios)} />
    </section>
    <p><a href="/beheer#prompts">Gebruikte prompts</a></p>
  </>;
}

function Basis({ run, parent, money }: { run: Analysis; parent?: AnalysisSummary; money: Formatter }) {
  return <>
    <details className="analysis-sub" open={bridgeDeviates(run) || undefined}>
      <summary>Kasbrugtoets</summary><Bridge run={run} /></details>
    <details className="analysis-sub"><summary>Voorbehouden</summary>
      {run.beslissende_lacunes == null ? <p className="muted">{missing}</p> :
        run.beslissende_lacunes.length === 0 ? <p className="muted">Geen voorbehouden.</p> :
          <ul className="analysis-values">{run.beslissende_lacunes.map((item, i) => <li key={i}>
            {reasonText(item.tekst)}{item.bron && <small className="muted">{item.bron}</small>}</li>)}</ul>}
    </details>
    <details className="analysis-sub"><summary>Meer gegevens</summary><MoreData run={run} parent={parent} money={money} /></details>
  </>;
}

const kansRollen = [["positief", "positief"], ["basis", "basis"], ["tegenvaller", "bescheiden tegenvaller"], ["negatief", "negatief"]] as const;
type Kans = typeof kansRollen[number][0];

// Spec 36: het verwachte rendement van de ouder tegen de normen uit de velden. Zones van laag naar
// hoog rendement; geen zone is de uitkomst. Het scherm rekent niets: alle getallen komen uit de API.
function NormScale({ parent, number, q, hold }: { parent: Analysis; number: number; q: string; hold: string | null }) {
  const head = parent.samenvatting;
  const irr = stored(head.irr);
  const parentQ = numberText(doc(parent.normen).q) ?? head.q;
  const limit = doc(parent.stress).positielimiet;
  // De opgeslagen koopgrens, ook als haar status niet bruikbaar is; die status staat erbij.
  const opgeslagen = doc(parent.opgeslagen_koopgrens);
  const grens = numberText(opgeslagen.waarde);
  const grensStatus = typeof opgeslagen.status === "string" && opgeslagen.status !== "bruikbaar" ? ` (${opgeslagen.status})` : "";
  const grensValuta = typeof opgeslagen.valuta === "string" ? opgeslagen.valuta : head.valuta;
  const other = doc(parent.p0_bron).omrekening != null && head.valuta !== null;
  const top = 1.5 * Math.max(...[irr, q, hold, parentQ].filter((v): v is string => v !== null).map(Number), 0.01);
  const at = (value: string) => `${(Math.min(Math.max(Number(value), 0), top) / top) * 100}%`;
  const label = [`Verwacht rendement nr. ${number}: ${irr === null ? "ontbreekt" : formatPercent(irr)}`,
    hold !== null ? `houdgrens ${formatPercent(hold)}` : "geen houdgrens", `koopnorm ${formatPercent(q)}`,
    parentQ !== q ? `koopnorm nr. ${number} ${formatPercent(parentQ)}` : null].filter(Boolean).join("; ") + ".";
  return <figure className="norm-scale">
    <div className="norm-scale-head">
      <h4>Verwacht rendement nr. {number} tegen je normen{other ? ` in ${head.valuta}` : ""}</h4>
      <p className="muted">Koopgrens {grens === null ? statusText(parent.opgeslagen_koopgrens ?? head.koopgrens) : `${amount(grensValuta)(grens)}${grensStatus}`}
        {" · "}positielimiet {numberText(limit) === null ? "niet vastgesteld" : formatPercent(String(numberText(limit)))}
        {" · "}modelzone nr. {number} {zoneName(head.modelzone)}</p>
    </div>
    <div className="norm-scale-bar" role="img" aria-label={label}>
      {hold === null ? <span className="norm-q" style={{ left: at(q) }} /> : <>
        <span className="norm-zone norm-zone-low" style={{ left: 0, width: at(hold) }}>VERKOPEN</span>
        <span className="norm-zone norm-zone-mid" style={{ left: at(hold), width: `calc(${at(q)} - ${at(hold)})` }}>HOUDEN</span>
        <span className="norm-zone norm-zone-high" style={{ left: at(q), right: 0 }}>KOPEN</span>
      </>}
      {parentQ !== q && <span className="norm-old" style={{ left: at(parentQ) }} />}
      {irr !== null && <span className="norm-mark" style={{ left: at(irr) }} />}
    </div>
    <figcaption className="muted">
      {irr !== null && <span>▲ verwacht rendement nr. {number} {formatPercent(irr)}</span>}
      {hold === null && <span>│ koopnorm {formatPercent(q)} · houdgrens uit</span>}
      {parentQ !== q && <span>┆ koopnorm nr. {number} {formatPercent(parentQ)}</span>}
    </figcaption>
  </figure>;
}

function NewAnalysisPanel({ run, runs, snapshots, securityId, onCancel, onCreated, onLocked }: {
  run: Analysis; runs: AnalysisSummary[]; snapshots: AnalysisSnapshot[]; securityId: string;
  onCancel: () => void; onCreated: (made: Created) => void; onLocked: () => void;
}) {
  // Een geldige keuze blijft staan als de lijst ververst; zonder keuze volgt het paneel het
  // nieuwste snapshot. Het paneel blijft gemonteerd, zodat een lopende aanvraag doorloopt.
  const [chosen, setChosen] = useState<string | null>(null);
  const snapshot = chosen !== null && snapshots.some((item) => item.id === chosen) ? chosen : snapshots[0]?.id ?? "";
  const [parent, setParent] = useState(run.samenvatting.id);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  const standard = useDecisionProfile(onLocked);
  // De geopende analyse is altijd een ouderoptie, ook als de analyselijst haar nog niet bevat
  // (bevestigd door het POST-antwoord, herlezing mislukt).
  const options = runs.some((item) => item.id === run.samenvatting.id) ? runs : [run.samenvatting, ...runs];
  const parentRun = options.find((item) => item.id === parent);
  // Kansen en normen van de ouder: van de geopende analyse, of gelezen bij een andere ouder.
  const [read, setRead] = useState<Analysis | null>(null);
  const detail = parent === run.samenvatting.id ? run : read?.samenvatting.id === parent ? read : null;
  useEffect(() => {
    if (parent === run.samenvatting.id) return;
    const controller = new AbortController();
    getAnalysis(securityId, parent, controller.signal).then(setRead, (error: unknown) => {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setFailure(errorMessage(error));
    });
    return () => controller.abort();
  }, [parent, run.samenvatting.id, securityId, onLocked]);
  // Alleen gewijzigde velden staan hier; een leeg record volgt de ouder.
  const [kansen, setKansen] = useState<Partial<Record<Kans, string>>>({});
  const [normen, setNormen] = useState<Partial<Record<Norm, string>>>({});
  const [reden, setReden] = useState("");
  const [lastValid, setLastValid] = useState<{ q: string; hold: string | null } | null>(null);
  const number = parentRun?.nummer ?? detail?.samenvatting.nummer ?? 0;
  const oudKans = (rol: Kans) => {
    const scenario = detail?.scenarios.find((item) => item.rol === kansRollen.find(([key]) => key === rol)?.[1]);
    return scenario?.gewicht == null ? null : String(scenario.gewicht);
  };
  const oudNorm = (norm: Norm) => numberText(doc(detail?.normen)[norm]) ?? (norm === "q" ? detail?.samenvatting.q ?? null : null);
  const profiel = standard.profile;
  const standaardWijktAf = detail !== null && profiel !== null &&
    normVelden.some(([norm]) => normDiffers(percentText(profiel[norm]), oudNorm(norm)));
  const kansWaarde = (rol: Kans) => kansen[rol] ?? percentText(oudKans(rol));
  const normWaarde = (norm: Norm) => normen[norm] ?? percentText(oudNorm(norm));
  // Een veld is gewijzigd als zijn getal afwijkt van de ouder; ongeldige tekst telt als gewijzigd.
  const differs = (value: string | undefined, old: string | null) => value !== undefined &&
    !(old === null && value.trim() === "") && (fraction(value) === null || old === null || Number(fraction(value)) !== Number(old));
  const kansGewijzigd = kansRollen.filter(([rol]) => differs(kansen[rol], oudKans(rol)));
  const normGewijzigd = normVelden.filter(([norm]) => {
    const waarde = normen[norm];
    return waarde !== undefined && normDiffers(waarde, oudNorm(norm));
  });
  const changed = kansGewijzigd.length > 0 || normGewijzigd.length > 0;
  const ongeldig = (waarde: string) => fraction(waarde) === null;
  // Een gewijzigde norm ligt boven 0% en hoogstens op 100%, zoals in Beheer en de API; de
  // opgeslagen waarde van de ouder (ook een houdgrens van 0%) blijft geldig.
  const normGetal = (key: Norm, waarde: string) => {
    const old = oudNorm(key);
    return !normDiffers(waarde, old) ? old : normValue(waarde);
  };
  const nieuwQ = normGetal("q", normWaarde("q"));
  const nieuweHoud = normWaarde("houdgrens").trim() === "" ? null : normGetal("houdgrens", normWaarde("houdgrens"));
  const houdFout = nieuwQ !== null && nieuweHoud !== null && Number(nieuweHoud) > Number(nieuwQ);
  const kansFout = kansRollen.some(([rol]) => ongeldig(kansWaarde(rol))) ||
    kansRollen.every(([rol]) => Number(fraction(kansWaarde(rol)) ?? 0) === 0);
  const normFout = normVelden.some(([key]) => {
    const waarde = normen[key];
    return waarde !== undefined && !(key === "houdgrens" && waarde.trim() === "") && normGetal(key, waarde) === null;
  });
  const redenFout = changed && !reden.trim();
  const houdLeeg = normWaarde("houdgrens").trim() === "";
  const geldig = nieuwQ !== null && !houdFout && (houdLeeg || nieuweHoud !== null);
  if (geldig && (lastValid?.q !== nieuwQ || lastValid.hold !== nieuweHoud)) setLastValid({ q: nieuwQ, hold: nieuweHoud });
  const scale = geldig ? { q: nieuwQ, hold: nieuweHoud } : lastValid;
  const som = kansRollen.reduce((total, [rol]) => total + Number(fraction(kansWaarde(rol)) ?? 0), 0);
  const blocked = changed && (kansFout || normFout || houdFout || redenFout);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || !snapshot || !parent || !detail || blocked) return;
    const controller = new AbortController();
    pending.current = controller;
    // Zet het verzonden snapshot vast, zodat een lijstverversing de keuze niet verschuift.
    setChosen(snapshot);
    setBusy(true);
    setFailure(null);
    // Ongewijzigde kansen gaan met de exacte waarde van de ouder mee en houden zo de reden van de agent.
    const body: NewAnalysisInput = { ouder_id: parent, snapshot_id: snapshot };
    if (kansGewijzigd.length > 0) {
      body.kansen = Object.fromEntries(kansRollen.map(([rol]) =>
        [rol, kansen[rol] === undefined ? oudKans(rol) ?? "0" : fraction(kansen[rol]) ?? "0"])) as Record<Kans, string>;
    }
    if (normGewijzigd.length > 0) body.normen = Object.fromEntries(normGewijzigd.map(([norm]) => [norm, fraction(normen[norm] ?? "")]));
    if (changed) body.reden = reden.trim();
    try {
      const { analysis, snapshots: read, created } = await createAnalysis(securityId, body, controller.signal);
      if (!controller.signal.aborted) onCreated({ id: analysis.id, nummer: analysis.nummer, tijdstip: analysis.tijdstip, created, snapshots: read });
    } catch (error: unknown) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setFailure(errorMessage(error));
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  const percentInput = (id: string, value: string, invalid: boolean, onChange: (value: string) => void, label: string, error?: string) =>
    <>
      <input id={id} className="num" inputMode="decimal" aria-label={label} value={value} disabled={busy}
        aria-invalid={invalid || undefined} aria-describedby={error ? `${id}-fout` : undefined}
        onChange={(event) => onChange(event.target.value)} />
      {error && <p id={`${id}-fout`} role="alert">{error}</p>}
    </>;

  return <form className="analysis-panel" aria-label="Nieuwe analyse" onSubmit={submit}>
    <div className="analysis-panel-fields">
      <div className="form-row">
        <label htmlFor="analysis-snapshot">Snapshot</label>
        {snapshots.length === 0 ? <p className="muted">Geen snapshot met een slotkoers van dit aandeel. Maak er een op het tabblad Snapshots.</p> :
          <select id="analysis-snapshot" value={snapshot} disabled={busy} onChange={(event) => setChosen(event.target.value)}>
            {snapshots.map((item, i) => <option key={item.id} value={item.id}>
              {formatDate(item.peildatum)}{i === 0 ? " (nieuwste)" : ` · vastgelegd ${formatDateTime(item.vastgelegd)}`}</option>)}
          </select>}
      </div>
      <div className="form-row">
        <label htmlFor="analysis-parent">Aannames van</label>
        <select id="analysis-parent" value={parent} disabled={busy} onChange={(event) => {
          setParent(event.target.value); setKansen({}); setNormen({}); setLastValid(null);
        }}>
          {options.map((item) => <option key={item.id} value={item.id}>{runLabel(item)}</option>)}
        </select>
      </div>
    </div>
    {detail === null ? <Loading>{`Kansen en normen van nr. ${number} laden…`}</Loading> : <>
      {scale && <NormScale parent={detail} number={number} q={scale.q} hold={scale.hold} />}
      <div className="analysis-panel-columns">
        <section>
          <h4>Scenariokansen</h4>
          <Table label="Scenariokansen" kind="kansen" stack={false} fit columns={[
            "Scenario", { label: `Agent nr. ${number} (%)`, numeric: true }, { label: "Nieuw (%)", numeric: true },
          ]}
            rows={kansRollen.map(([rol, naam]) => {
              const oud = oudKans(rol);
              const gewijzigd = kansGewijzigd.some(([key]) => key === rol);
              return { key: rol, cells: [role(naam), oud === null ? "—" : formatAmount(shiftDecimal(oud, 2), 0, 2),
                <>{percentInput(`kans-${rol}`, kansWaarde(rol), ongeldig(kansWaarde(rol)), (value) => setKansen({ ...kansen, [rol]: value }),
                  `Nieuwe kans ${role(naam).toLowerCase()} (%)`, ongeldig(kansWaarde(rol)) ? "Geef een percentage van nul of meer." : undefined)}
                {gewijzigd && <small> gewijzigd</small>}</>] };
            })} />
          <p className="muted">Samen {formatAmount(String(som * 100), 0, 2)}%; 3/10/4/3 wordt omgerekend.</p>
          {changed && kansFout && !kansRollen.some(([rol]) => ongeldig(kansWaarde(rol))) && <p role="alert">De kansen moeten samen meer dan nul zijn.</p>}
        </section>
        <section>
          <div className="actions actions-split">
            <h4>Persoonlijke normen</h4>
            {standaardWijktAf && profiel && <button type="button" className="link" disabled={busy}
              onClick={() => setNormen(Object.fromEntries(normVelden.map(([norm]) => [norm, percentText(profiel[norm])])))}>
              Standaard overnemen
            </button>}
          </div>
          {standaardWijktAf && profiel && <p className="muted">Standaard nu: {normsLine(profiel, "q")}</p>}
          {standard.failure && <LoadError onRetry={standard.retry}>{standard.failure}</LoadError>}
          <Table label="Persoonlijke normen" kind="normen" stack={false} fit columns={[
            "Norm", { label: `Nr. ${number} (%)`, numeric: true }, { label: "Nieuw (%)", numeric: true },
          ]}
            rows={normVelden.map(([norm, naam]) => {
              const oud = oudNorm(norm);
              const waarde = normWaarde(norm);
              const leeg = norm === "houdgrens" && waarde.trim() === "";
              const fout = !leeg && normGetal(norm, waarde) === null ? invalidNorm :
                norm === "houdgrens" && houdFout && nieuwQ !== null ? holdAboveQ(nieuwQ) : undefined;
              return { key: norm, cells: [<>{naam}{norm === "q" && <small className="muted"> nominaal, vóór belasting en kosten
                {doc(detail.p0_bron).omrekening != null && detail.samenvatting.valuta ? `, in ${detail.samenvatting.valuta}` : ""}</small>}</>,
                oud === null ? "uit" : formatAmount(shiftDecimal(oud, 2), 0, 2),
                <>{percentInput(`norm-${norm}`, waarde, fout !== undefined, (value) => setNormen({ ...normen, [norm]: value }), `Nieuwe ${naam.toLowerCase()} (%)`, fout)}
                  {normGewijzigd.some(([key]) => key === norm) && <small> gewijzigd</small>}</>] };
            })} />
        </section>
      </div>
      <div className="form-row">
        <label className="stack" htmlFor="analysis-reden">Waarom deze variant?
          <textarea id="analysis-reden" value={reden} disabled={busy} required={changed} aria-invalid={redenFout || undefined}
            aria-describedby="analysis-reden-uitleg" onChange={(event) => setReden(event.target.value)} />
        </label>
        <p id="analysis-reden-uitleg" className="muted">Staat bij de analyse, zoals de redenen van de agent.</p>
        {redenFout && <p role="alert">Geef een reden voor de gewijzigde kansen of normen.</p>}
      </div>
    </>}
    <p className="card-note">Zelfde scenario&apos;s als nr. {number}, zonder agent; klaar in seconden, daarna oud naast nieuw.
      Nr. {number} blijft staan. Koers, aandelen en jaarcijfers komen uit het snapshot.</p>
    {failure && <p role="alert">Geen nieuwe analyse: {failure}</p>}
    <div className="actions">
      <button type="button" className="btn-ghost" disabled={busy} onClick={onCancel}>Annuleren</button>
      <button type="submit" className="btn-primary" disabled={busy || !snapshot || detail === null || blocked}>{busy ? "Bezig…" : "Analyse maken"}</button>
    </div>
  </form>;
}

export function useReport(run: Analysis, securityId: string, onLocked: () => void, adviceId = run.aanbevelingen[0]?.id) {
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const [made, setMade] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);

  async function download() {
    if (busy) return;
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setFailure(null);
    setMade(null);
    try {
      const pdf = await getAnalysisReport(securityId, run.samenvatting.id, controller.signal, adviceId);
      if (controller.signal.aborted) return;
      const url = URL.createObjectURL(pdf);
      const link = document.createElement("a");
      link.href = url;
      link.download = `rapport-analyse-${run.samenvatting.nummer}.pdf`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 60_000);
      setMade(new Date().toISOString());
    } catch (error: unknown) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setFailure(errorMessage(error));
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }
  // Een latere handeling (nieuwe analyse) vervangt de rapportuitkomst als statusregel.
  const clear = () => { setMade(null); setFailure(null); };
  return { busy, failure, made, download, clear };
}

// --- Kaart 1: het antwoord -------------------------------------------------------------------

function comparison(run: Analysis, runs: AnalysisSummary[]): string {
  const head = run.samenvatting;
  const earlier = runs.filter((item) => item.nummer < head.nummer).sort((a, b) => b.nummer - a.nummer)[0];
  if (!earlier) return "eerste analyse";
  const irr = (value: Value) => { const shown = usable(value); return shown === null ? "—" : formatPercent(shown); };
  return `t.o.v. nr. ${earlier.nummer}: ${zoneName(earlier.modelzone)} ${irr(earlier.irr)} → ${zoneName(head.modelzone)} ${irr(head.irr)}`;
}

function DecisionPanel({ run, securityId, primary, onLocked, onSaved }: {
  run: ViewedAnalysis; securityId: string; primary: boolean; onLocked: () => void; onSaved: (decision: Decision) => void;
}) {
  const [open, setOpen] = useState(false);
  const [choice, setChoice] = useState<DecisionInput["keuze"] | "">("");
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const [saved, setSaved] = useState<Decision | null>(null);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  const shown = run.advice;
  const decision = run.beslissingen[0];

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || !choice || !reason.trim()) return;
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setFailure(null);
    setSaved(null);
    try {
      const made = await saveDecision(securityId, run.samenvatting.id, {
        keuze: choice, reden: reason, aanbeveling_id: shown?.id ?? null,
      }, controller.signal);
      if (controller.signal.aborted) return;
      setSaved(made);
      setChoice("");
      setReason("");
      setOpen(false);
      onSaved(made);
    } catch (error: unknown) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setFailure(errorMessage(error));
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  return <section className="analysis-decision" aria-label="Jouw beslissing">
    <p className="muted">Jouw beslissing</p>
    {decision && <p className="analysis-big">{decision.keuze}</p>}
    <p className={decision ? "clamp-2" : undefined}>{decision ? <>{decision.reden} <span className="muted">· {formatDateTime(decision.tijdstip)}</span></> : "Nog niet vastgelegd."}</p>
    {decision && <p className="muted">{decision.aanbeveling_id ? `Bij ${adviceName(run, decision.aanbeveling_id)}` : "Zonder aanbeveling"}</p>}
    {saved && <StatusLine>{saved.keuze} vastgelegd · {formatDateTime(saved.tijdstip)}</StatusLine>}
    {!open && <button type="button" className={primary ? "btn-primary analysis-wide" : "analysis-wide"} onClick={() => setOpen(true)}>Beslissing vastleggen</button>}
    {open && <form aria-label="Beslissing vastleggen" onSubmit={submit}>
      <p>{shown ? `Bij ${adviceName(run, shown.id)}` : "Zonder aanbeveling"}</p>
      <div className="form-row">
        <label htmlFor="analysis-choice">Keuze</label>
        <select id="analysis-choice" value={choice} disabled={busy} required
          onChange={(event) => setChoice(event.target.value as typeof choice)}>
          <option value="">Kies…</option>
          {choices.map((option) => <option key={option}>{option}</option>)}
        </select>
      </div>
      <div className="form-row">
        <label htmlFor="analysis-reason">Reden</label>
        <textarea id="analysis-reason" value={reason} disabled={busy} required
          onChange={(event) => setReason(event.target.value)} />
      </div>
      <div className="actions">
        <button type="button" className="btn-ghost" disabled={busy} onClick={() => setOpen(false)}>Annuleren</button>
        <button type="submit" className="btn-primary" disabled={busy || !choice || !reason.trim()}>
          {busy ? "Bezig…" : "Beslissing bewaren"}
        </button>
      </div>
      {failure && <p role="alert">{failure}</p>}
    </form>}
  </section>;
}

function AnalysisCard({ run, runs, snapshots, newer, created, reselection, securityId, panel, show, onLocked, onCreated, onSaved, onRevise, restart, onRestart, onAdvice }: {
  run: ViewedAnalysis; runs: AnalysisSummary[]; snapshots: AnalysisSnapshot[]; newer: AnalysisSnapshot | undefined;
  created: Created | null; reselection: number; securityId: string; panel: boolean; show: (open: boolean) => void;
  onLocked: () => void; onCreated: (made: Created) => void; onSaved: (decision: Decision) => void; onRevise: (runId: string) => void;
  restart: RestartFailure | null; onRestart: (horizon: Horizon) => void; onAdvice: () => void;
}) {
  const [restarting, setRestarting] = useState(false);
  const heading = useRef<HTMLHeadingElement>(null);
  const titleId = useId();
  const report = useReport(run, securityId, onLocked, run.advice?.id);
  useEffect(() => {
    // Wacht bij Terug tot de browser de vorige scrollpositie heeft hersteld.
    const frame = requestAnimationFrame(() => {
      heading.current?.focus({ preventScroll: true });
      heading.current?.scrollIntoView({ block: "start", behavior: "instant" });
    });
    return () => cancelAnimationFrame(frame);
  }, [reselection]);
  const head = run.samenvatting;
  const reportable = run.rekenversie >= 5;
  // Wacht met het rapport op een eerste advies dat nog wordt opgesteld; bestaat er al een advies, dan gebruikt het rapport dat.
  const order = run.aanbevelingsopdracht;
  const waiting = order?.status === "bezig" && run.aanbevelingen.length === 0 ? order : null;
  const waitId = useId();
  const reviseId = useId();
  const restartId = useId();
  // Beslissing vastleggen is de enige primaire knop; bij een geblokkeerde modelzone is dat Nieuwe analyse.
  const blocked = blockedZone(run);
  const latest = snapshots[0]?.id === run.snapshot_id;
  return <article className="card analysis-card" aria-labelledby={titleId}>
    <div className="card-h analysis-head">
      <div className="analysis-title">
        <h2 id={titleId} ref={heading} tabIndex={-1}>Analyse nr. {head.nummer}</h2>
        <p className="muted">{formatDateTime(head.tijdstip)} · snapshot {formatDate(head.snapshot_peildatum)}{latest && ", de nieuwste"}
          {head.ouder_nummer != null && ` · variant van nr. ${head.ouder_nummer}`} · {comparison(run, runs)}</p>
      </div>
      {!panel && !restarting && <div className="analysis-actions">
        <button type="button" className={blocked ? "btn-primary" : undefined} onClick={() => show(true)}>Nieuwe analyse</button>
        <button type="button" aria-describedby={reviseId} onClick={() => onRevise(head.id)}>Aannames laten herzien</button>
        <button type="button" aria-describedby={restartId} onClick={() => setRestarting(true)}>Analyse opnieuw opstellen</button>
        {reportable && <button type="button" disabled={report.busy || waiting !== null}
          aria-describedby={waiting ? waitId : undefined} onClick={() => void report.download()}>
          <svg aria-hidden="true" focusable="false" width="16" height="16" viewBox="0 0 16 16"><path d="M8 2v8m0 0 3-3m-3 3L5 7M3 13h10" fill="none" stroke="currentColor" strokeWidth="1.6" /></svg>
          {report.busy ? "Bezig…" : "Rapport maken"}</button>}
        {reportable && waiting && <StatusLine id={waitId}>Wacht op het advies (gestart {formatDateTime(waiting.gestart)})</StatusLine>}
        <p id={reviseId} className="muted">Het model houdt elke aanname vast, tenzij een nieuw feit een andere waarde rechtvaardigt.</p>
        <p id={restartId} className="muted">De agent stelt alle aannames opnieuw op uit het nieuwste snapshot
          {snapshots[0] && ` (peildatum ${formatDate(snapshots[0].peildatum)})`}; eerdere analyses blijven staan.</p>
      </div>}
    </div>
    <div className="card-b">
      {newer && !panel && <p role="note" className="analysis-notice">Snapshot {formatDate(newer.peildatum)} is later vastgelegd dan dat van
        de nieuwste analyse. Maak een nieuwe analyse of stel de analyse opnieuw op om de actuele koers en cijfers te gebruiken.</p>}
      {restarting && <RestartPanel onLocked={onLocked} onCancel={() => setRestarting(false)}
        onStart={(horizon) => { setRestarting(false); onRestart(horizon); }} />}
      {restart && !restarting && <div className="actions">
        <p role="alert">Analyse niet opgesteld: {restart.text}</p>
        <button type="button" onClick={() => onRestart(restart.horizon)}>Opnieuw proberen</button>
      </div>}
      {panel && <NewAnalysisPanel run={run} runs={runs} snapshots={snapshots} securityId={securityId}
        onCancel={() => show(false)} onLocked={onLocked}
        onCreated={(made) => { show(false); report.clear(); onCreated(made); }} />}
      {created?.id === head.id && !report.made && <StatusLine>{created.created
        ? `Analyse nr. ${created.nummer} gemaakt · ${formatDateTime(created.tijdstip)}`
        : `Geen nieuwe analyse: nr. ${created.nummer} heeft dezelfde invoer en rekenversie (gemaakt ${formatDateTime(created.tijdstip)})`}</StatusLine>}
      {report.made && <StatusLine>Rapport van nr. {head.nummer} gemaakt · {formatDateTime(report.made)}</StatusLine>}
      {report.failure && <p role="alert">Geen rapport: {report.failure}</p>}
      {run.modelvorm_reden && <p role="note">Beperking: {run.modelvorm_reden}</p>}
      <div className="analysis-answer">
        <div className="analysis-answer-main">
          <Outcome run={run} onNew={() => show(true)} onAdvice={onAdvice} />
          {!blocked && <BuyerAtHorizon run={run} />}
          <KeyFigures run={run} />
          {!blocked && <TurnLine run={run} />}
          {!blocked && <PriceLadder run={run} />}
        </div>
        <DecisionPanel run={run} securityId={securityId} primary={!blocked && !panel} onLocked={onLocked} onSaved={onSaved} />
      </div>
    </div>
  </article>;
}

// --- Advies ----------------------------------------------------------------------------------

type Order = components["schemas"]["Aanbevelingsopdracht"];
type Advice = Analysis["aanbevelingen"][number];
type ViewedAnalysis = Analysis & { advice: Advice | undefined };

function viewAnalysis(run: Analysis, id?: string): ViewedAnalysis {
  const advice = run.aanbevelingen.find((item) => item.id === id) ?? run.aanbevelingen[0];
  const picture = run.aannames;
  if (!picture || !advice || advice === run.aanbevelingen[0]) return { ...run, advice };
  const stroken = picture.stroken.map((strip) => ({
    ...strip, tegenargument: strip.tegenargumenten?.[advice.id] ?? null,
  }));
  return { ...run, advice, aannames: { ...picture, stroken } };
}

function adviceName(run: Analysis, id: string): string {
  const i = run.aanbevelingen.findIndex((advice) => advice.id === id);
  const advice = run.aanbevelingen[i];
  return advice ? `Advies nr. ${run.aanbevelingen.length - i} · ${advice.uitkomst} · ${formatDateTime(advice.tijdstip)}` : "";
}

// De opgeslagen oorzaak van een mislukte adviesopdracht in gewone woorden; de sectie toont haar letterlijk.
const failures: Record<string, string> = {
  "volgmoment.drempel: begrip en periode vereist": "Bij de drempel ontbreken het begrip en de periode",
  "volgmoment.drempel: geef begrip, periode en omslaggetal (waarde)": "Bij de drempel ontbreken begrip, periode of omslaggetal",
  "volgmoment.drempel.waarde: geef een eindig omslaggetal": "Bij de drempel ontbreekt een eindig omslaggetal",
  "volgmoment.datum: geef een datum": "Bij het volgmoment ontbreekt de datum",
};
const pathWords: Record<string, string> = { volgmoment: "het volgmoment", drempel: "de drempel", datum: "de datum", waarde: "het omslaggetal" };

function failureText(reason: string | null): string {
  const text = (reason ?? "").trim();
  if (!text) return "advies niet opgesteld";
  if (Object.hasOwn(failures, text)) return failures[text] ?? text;
  const path = /^([a-z_]+(?:\.[a-z_]+)+): (.*)$/.exec(text);
  if (path) {
    const last = path[1]?.split(".").at(-1) ?? "";
    return `Bij ${(Object.hasOwn(pathWords, last) ? pathWords[last] : undefined) ?? nameOf(last)}: ${path[2] ?? ""}`;
  }
  return reasonText(text);
}

function adviceLine(run: ViewedAnalysis): { badge: string | null; line: string } {
  const advice = run.advice;
  const order = run.aanbevelingsopdracht;
  if (order?.status === "bezig") return { badge: "wordt opgesteld", line: advice ?
    `gestart ${formatDateTime(order.gestart)} · tot het klaar is geldt ${advice.uitkomst} van ${formatDateTime(advice.tijdstip)}` :
    `gestart ${formatDateTime(order.gestart)}` };
  if (order?.status === "mislukt") return { badge: "mislukt", line: `${failureText(order.reden)} · ${formatDateTime(order.gestart)}` };
  if (run.geen_oordeel) return { badge: null, line: "geen oordeel" };
  if (!advice) return { badge: null, line: "nog geen advies" };
  const relation = advice.uitkomst === zoneOf(run.modelzone) ? "gelijk aan de modelzone" : "wijkt af van de modelzone";
  return { badge: null, line: `${advice.uitkomst} · ${relation} · ${formatDateTime(advice.tijdstip)}` };
}

function AdviceSummary({ run, advice }: { run: Analysis; advice?: Advice }) {
  const zone = zoneOf(run.modelzone);
  if (!advice) {
    return <>
      <p className="muted">Aanbeveling bij deze analyse</p>
      <p>{zone ? "Nog geen aanbeveling bij deze analyse. Het rapport volgt de modelzone." :
        `Nog geen aanbeveling bij deze analyse. Het rapport geeft geen advies: ${zoneName(run.modelzone)}.`}</p>
    </>;
  }
  const supported = advice.onderbouwing.length > 0;
  const relation = !supported ? null : advice.uitkomst === zone ? "gelijk aan de modelzone" :
    `wijkt af van de modelzone (${zoneName(run.modelzone)})`;
  return <>
    <p className="muted">Aanbeveling bij deze analyse · {formatDate(advice.tijdstip)}{relation && ` · ${relation}`}</p>
    <p className="analysis-big">{advice.uitkomst}</p>
    <p className="clamp-2">{advice.these}</p>
    {!supported && <p className="muted">{zone ? "Zonder onderbouwing; het rapport volgt de modelzone." :
      `Zonder onderbouwing. Het rapport geeft geen advies: ${zoneName(run.modelzone)}.`}</p>}
  </>;
}

function Timeline({ run }: { run: Analysis }) {
  const order = run.aanbevelingsopdracht;
  const items = [
    ...run.aanbevelingen.map((advice) => ({ key: advice.id, time: advice.tijdstip, mark: "●",
      body: <>{adviceName(run, advice.id)}</> })),
    ...run.beslissingen.map((item) => ({ key: item.id, time: item.tijdstip, mark: "■",
      body: <>Beslissing {item.keuze} · {formatDateTime(item.tijdstip)}
        {item.aanbeveling_id && <span className="muted"> · bij advies {formatDateTime(run.aanbevelingen.find((a) => a.id === item.aanbeveling_id)?.tijdstip ?? item.tijdstip)}</span>}
        <span className="analysis-decision-reason">{item.reden}</span></> })),
  ].sort((a, b) => b.time.localeCompare(a.time));
  return <ol className="advice-timeline">
    {order?.status === "bezig" && <li><span className="advice-mark" aria-hidden="true">◌</span>
      <StatusLine>Wordt opgesteld · gestart {formatDateTime(order.gestart)}</StatusLine></li>}
    {order?.status === "mislukt" && <li><span className="advice-mark" aria-hidden="true">✕</span>
      <p role="alert"><Badge>mislukt</Badge> {order.reden} · {formatDateTime(order.gestart)}</p></li>}
    {items.map((item) => <li key={item.key}><span className="advice-mark" aria-hidden="true">{item.mark}</span><div>{item.body}</div></li>)}
  </ol>;
}

function RecommendationOrder({ run, securityId, onLocked, onStarted }: {
  run: Analysis; securityId: string; onLocked: () => void; onStarted: (order: Order) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  const order = run.aanbevelingsopdracht;
  const running = order?.status === "bezig";
  async function start() {
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true); setFailure(null);
    try {
      const result = await startRecommendation(securityId, run.samenvatting.id, controller.signal);
      if (!controller.signal.aborted) onStarted(result);
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setFailure(errorMessage(error));
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }
  return <>
    <button type="button" disabled={busy || running} onClick={start}>
      {running ? "Wordt opgesteld…" : order?.status === "mislukt" ? "Opnieuw proberen" :
        run.aanbevelingen.length ? "Opnieuw opstellen" : "Aanbeveling opstellen"}
    </button>
    {failure && <p role="alert">{failure}</p>}
  </>;
}

const judged = ["kwaliteitsoordeel", "kans", "risico"] as const;

function Thesis({ run, advice, setChosen }: { run: Analysis; advice: Advice; setChosen: (id: string) => void }) {
  const table = advice.dragende_aannames.filter((item) => typeof item !== "string");
  const loose = advice.dragende_aannames.filter((item) => typeof item === "string");
  const rest = advice.onderbouwing.filter((regel) => !(judged as readonly string[]).includes(regel.veld));
  return <details className="analysis-sub analysis-history">
    <summary>These en tegenbewijs</summary>
    {run.aanbevelingen.length > 1 && <div className="form-row">
      <label htmlFor="analysis-advice-version">Versie</label>
      <select id="analysis-advice-version" value={advice.id} onChange={(event) => setChosen(event.target.value)}>
        {run.aanbevelingen.map((item) => <option key={item.id} value={item.id}>{adviceName(run, item.id)}</option>)}
      </select>
    </div>}
    <p className="muted">Auteur {advice.auteur}</p>
    <p>{advice.these}</p>
    {table.length > 0 && <Table label="Dragende aannames" kind="aannames" stack={false}
      columns={["Aanname", "Anker en bereik", "Tegenbewijs", "Slaat om als"]}
      rows={table.map((item, i) => ({ key: String(i), cells: [
        <Clamp key="a" lines={3} label="Volledig">{item.aanname}</Clamp>,
        <Clamp key="b" lines={3} label="Volledig">{item.anker} · {item.bereik}</Clamp>,
        <Clamp key="c" lines={3} label="Volledig">{item.tegenbewijs}</Clamp>,
        <Clamp key="d" lines={3} label="Volledig">{item.omslagvoorwaarde}</Clamp>,
      ] }))} />}
    {loose.length > 0 && <ul className="analysis-values">{loose.map((item, i) => <li key={i}>{item}</li>)}</ul>}
    <div className="analysis-tiles analysis-tiles-3">{judged.map((veld) => {
      const regel = advice.onderbouwing.find((item) => item.veld === veld);
      return <div key={veld} className="analysis-tile"><h4>{nameOf(veld)}</h4><p>{regel?.tekst ?? "—"}</p></div>;
    })}</div>
    <h4>Tegenbewijs</h4>
    <Clamp lines={4} label="Volledige tekst"><p>{advice.tegenbewijs}</p></Clamp>
    {rest.length > 0 && <dl className="analysis-fields">{rest.map((regel) =>
      <div key={regel.veld}><dt>{nameOf(regel.veld)}</dt><dd>{regel.tekst}</dd></div>)}</dl>}
  </details>;
}

function AdviceBody({ run, setChosen, securityId, visit, onLocked, onStarted }: {
  run: ViewedAnalysis; setChosen: (id: string) => void; securityId: string; visit: number; onLocked: () => void; onStarted: (order: Order) => void;
}) {
  if (run.geen_oordeel) return <p>{run.geen_oordeel}</p>;
  const advice = run.advice;
  return <>
    <AdviceSummary run={run} advice={advice} />
    <Timeline run={run} />
    <RecommendationOrder run={run} securityId={securityId} onLocked={onLocked} onStarted={onStarted} />
    {advice?.documentmelding && <p className="muted">{advice.documentmelding}</p>}
    {advice && <Thesis key={visit} run={run} advice={advice} setChosen={setChosen} />}
  </>;
}

// --- Alle analyses ---------------------------------------------------------------------------

function origin(run: AnalysisSummary): string {
  return run.ouder_nummer == null ? "nieuw" : `variant van nr. ${run.ouder_nummer}`;
}

function groups(runs: AnalysisSummary[]): { key: string; peildatum: string; runs: AnalysisSummary[] }[] {
  const bySnapshot = new Map<string, AnalysisSummary[]>();
  for (const run of runs) bySnapshot.set(run.snapshot_id, [...(bySnapshot.get(run.snapshot_id) ?? []), run]);
  return [...bySnapshot.entries()].map(([key, items]) => ({ key, peildatum: items[0]?.snapshot_peildatum ?? "", runs: items,
    recorded: items[0]?.snapshot_vastgelegd ?? "" }))
    .sort((a, b) => b.recorded.localeCompare(a.recorded));
}

function RunRows({ runs, selected }: { runs: AnalysisSummary[]; selected: string }) {
  const norms = (run: AnalysisSummary) => {
    const percent = (value: string) => formatPercent(value, 0, 2, "").trim();
    return `${percent(run.q)} · ${run.houdgrens === null ? "uit" : percent(run.houdgrens)}`;
  };
  return <>
    <div className="table-box analysis-runs-table"><table className="table" aria-label="Alle analyses">
      <thead><tr><th scope="col" className="num">Nr.</th><th scope="col">Tijdstip</th><th scope="col">Herkomst</th>
        <th scope="col" className="num">IRR</th><th scope="col" className="num">Normen (q · houdgrens, %)</th>
        <th scope="col">Modelzone</th><th scope="col">Aanbeveling</th></tr></thead>
      <tbody>{groups(runs).map((group) => <Fragment key={group.key}>
        <tr className="analysis-group"><th scope="rowgroup" colSpan={7}>Snapshot {formatDate(group.peildatum)}</th></tr>
        {group.runs.map((run) => <tr key={run.id} className={run.id === selected ? "analysis-selected" : undefined}>
          <td className="num"><a href={runLink(run.id)} aria-label={`Analyse nr. ${run.nummer}`}
            aria-current={run.id === selected ? "location" : undefined}>
            <span className="mono">{run.nummer}</span></a></td>
          <td>{formatDateTime(run.tijdstip)}</td><td>{origin(run)}</td>
          <td className="num"><Measure value={run.irr} format={formatPercent} /></td>
          <td className="num">{norms(run)}</td>
          <td>{zoneName(run.modelzone)}</td><td>{run.uitkomst ?? "—"}</td>
        </tr>)}
      </Fragment>)}</tbody>
    </table></div>
    <ul className="analysis-runs-list">{runs.map((run) => <li key={run.id}>
      <a href={runLink(run.id)} aria-current={run.id === selected ? "location" : undefined}>
        <span><span className="mono">{run.nummer}</span> · {zoneName(run.modelzone)} · <Measure value={run.irr} format={formatPercent} />
          {" · "}normen <span className="mono">{norms(run)}</span></span>
        <small className="muted">{formatDateTime(run.tijdstip)} · {origin(run)} · aanbeveling {run.uitkomst ?? "—"}</small>
      </a></li>)}</ul>
  </>;
}

function allLine(runs: AnalysisSummary[], selected: string): string {
  const newest = runs.reduce<AnalysisSummary | undefined>((top, run) => !top || run.nummer > top.nummer ? run : top, undefined);
  const count = `${runs.length} ${runs.length === 1 ? "analyse" : "analyses"}`;
  if (!newest) return count;
  return `${count} · ${newest.id === selected ? "deze is de nieuwste" : `nr. ${newest.nummer} is nieuwer`}`;
}

function AllAnalyses({ runs, selected }: { runs: AnalysisSummary[]; selected: string }) {
  const current = runs.filter((run) => run.rekenversie >= 5);
  const older = runs.filter((run) => run.rekenversie < 5);
  const olderGroups = groups(older);
  const versions = [...new Set(older.map((run) => run.rekenversie))].sort().join(" en ");
  const olderTitle = `${older.length} oudere ${older.length === 1 ? "analyse" : "analyses"}`;
  return <>
    <p className="muted">Per snapshot.</p>
    {current.length > 0 && <RunRows runs={current} selected={selected} />}
    {older.length > 0 && <details className="analysis-older">
      <summary>{olderTitle}<span className="phone-hide">{olderGroups.length === 1 ? ` op snapshot ${formatDate(olderGroups[0]?.peildatum ?? "")}` : ""}
        {` (rekenversie ${versions}, geen rapport)`}</span><span className="phone-only">{` (rekenversie ${versions})`}</span></summary>
      <RunRows runs={older} selected={selected} />
    </details>}
  </>;
}

// --- Laden en samenstellen -------------------------------------------------------------------

function UnknownRun({ name }: { name: string }) {
  return <div className="card card-b" role="alert">
    <p>Deze analyse bestaat niet bij {name}. Het adres wijst naar een onbekende run.</p>
    <a href="#analyse">Naar alle analyses</a>
  </div>;
}

function AnalysisRequest({ securityId, name, runId, runs, snapshots, newer, created, reselection, visit, onLocked, onChanged, onCreated, onPanel, onDeleted, onRevise, restart, onRestart }: {
  securityId: string; name: string; runId: string; runs: AnalysisSummary[]; snapshots: AnalysisSnapshot[];
  newer: AnalysisSnapshot | undefined; created: Created | null; reselection: number; visit: number; onLocked: () => void; onChanged: () => void;
  onCreated: (made: Created) => void; onPanel: (open: boolean) => void; onDeleted: (analyses: DeletedAnalysis[]) => void;
  onRevise: (runId: string) => void; restart: RestartFailure | null; onRestart: (horizon: Horizon) => void;
}) {
  const [detail, setDetail] = useState<State<Analysis>>(null);
  const [attempt, setAttempt] = useState(0);
  const [panel, setPanel] = useState(false);
  const show = (open: boolean) => { setPanel(open); onPanel(open); };
  const [chosen, setChosen] = useState<{ visit: number; id: string } | null>(null);
  // ‘volledig advies’ in de kop opent het ingeklapte Advies en scrolt ernaartoe.
  const [adviceAsked, setAdviceAsked] = useState(0);
  const adviceId = useId();
  useEffect(() => {
    if (adviceAsked === 0) return;
    const frame = requestAnimationFrame(() => document.getElementById(adviceId)?.scrollIntoView({ block: "start" }));
    return () => cancelAnimationFrame(frame);
  }, [adviceAsked, adviceId]);
  // Schuift het nummer in de herlezen lijst op (na verwijderen), dan leest het detail opnieuw,
  // zodat lijst, detail en verwijderkop hetzelfde nummer tonen.
  const listed = runs.find((item) => item.id === runId)?.nummer;
  useEffect(() => {
    const controller = new AbortController();
    getAnalysis(securityId, runId, controller.signal).then(
      (data) => { if (!controller.signal.aborted) setDetail({ data }); },
      (failure: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(failure)) onLocked();
        else setDetail({ failure });
      },
    );
    return () => controller.abort();
  }, [securityId, runId, onLocked, attempt, listed]);
  const orderStatus = detail && "data" in detail ? detail.data.aanbevelingsopdracht?.status : null;
  // Een afgerond advies verandert de nieuwste aanbeveling: Overzicht leest opnieuw.
  const lastOrder = useRef(orderStatus);
  useEffect(() => {
    if (lastOrder.current === "bezig" && orderStatus && orderStatus !== "bezig") onChanged();
    lastOrder.current = orderStatus;
  }, [orderStatus, onChanged]);
  useEffect(() => {
    if (orderStatus !== "bezig") return;
    const timer = window.setInterval(() => setAttempt((value) => value + 1), 2000);
    return () => window.clearInterval(timer);
  }, [orderStatus]);
  if (detail === null) return <div className="card card-b"><Loading>Analyse laden…</Loading></div>;
  if ("data" in detail) {
    const run = viewAnalysis(detail.data, chosen?.visit === visit ? chosen.id : undefined);
    const head = run.samenvatting;
    const advice = adviceLine(run);
    const order = run.aanbevelingsopdracht?.status;
    return <>
      <AnalysisCard run={run} runs={runs} snapshots={snapshots} newer={newer} created={created} reselection={reselection}
        securityId={securityId} panel={panel} show={show} onLocked={onLocked} onCreated={onCreated} onRevise={onRevise}
        restart={restart} onRestart={onRestart} onAdvice={() => setAdviceAsked((value) => value + 1)}
        onSaved={(decision) => {
          setDetail((current) => current && "data" in current ? { data: {
            ...current.data, beslissingen: [decision, ...current.data.beslissingen],
            samenvatting: { ...current.data.samenvatting, keuze: decision.keuze },
          } } : current);
          setAttempt((value) => value + 1);
          onChanged();
        }} />
      <Fold id={adviceId} title="Advies" line={advice.line} badge={advice.badge} auto={order === "bezig" || order === "mislukt"} reset={visit}
        openOn={adviceAsked}>
        <AdviceBody run={run} setChosen={(id) => setChosen({ visit, id })} securityId={securityId} visit={visit} onLocked={onLocked}
          onStarted={(started) => {
            setDetail((current) => current && "data" in current ?
              { data: { ...current.data, aanbevelingsopdracht: started } } : current);
            setAttempt((value) => value + 1);
          }} />
      </Fold>
      <Fold title="Waarom deze uitkomst" line={whyLine(run)} reset={visit}><Why run={run} money={amount(head.valuta)} securityId={securityId} onLocked={onLocked} /></Fold>
      <Assumptions key={visit} run={run} decision={<Norms run={run} />} decisionLine={normsSummary(run)}
        onNew={() => { show(true); window.scrollTo({ top: 0 }); }} />
      <Fold title="Onderbouwing" line={basisLine(run)} badge={bridgeDeviates(run) ? "kasbrug wijkt af" : null}
        auto={bridgeDeviates(run)} reset={visit}>
        <Basis key={visit} run={run} parent={runs.find((item) => item.id === run.ouder_id)} money={amount(head.valuta)} />
        {!panel && <div className="analysis-delete">
          <HistoryDelete key={head.nummer} securityId={securityId} item={{ runId: head.id }} title={`Analyse nr. ${head.nummer} verwijderen?`}
            onLocked={onLocked} onDeleted={onDeleted} />
        </div>}
      </Fold>
    </>;
  }
  if (detail.failure instanceof ApiError && detail.failure.status === 404) return <UnknownRun name={name} />;
  return <LoadError onRetry={() => { setDetail(null); setAttempt((value) => value + 1); }}>
    {errorMessage(detail.failure)}
  </LoadError>;
}

// --- Voortgang van de eerste analyse: alleen `stappen` en `verwacht` uit de API -------------
const firstSteps = ["Snapshot gelezen", "Aannames opstellen", "Rekenen en controleren", "Advies"];
const stepOf = (step: FirstAnalysisStep) => ({ snapshot: 0, aannames: 1, controle: 2, bijstellen: 2 })[step.soort];
const billions = (value: string) => `${formatAmount(String(Number(value) / 1e9))} mrd`;
const minutes = (step: FirstAnalysisStep) => {
  const min = Math.round((Date.parse(step.einde ?? step.begin) - Date.parse(step.begin)) / 60_000);
  return min < 1 ? "< 1 min" : `${min} min`;
};

function FirstTimeline({ start, analysis, advice }: { start: string; analysis: string; advice: string }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 2000);
    return () => window.clearInterval(timer);
  }, []);
  const from = Date.parse(start), to = Date.parse(advice);
  const at = (time: number) => `${Math.min(100, Math.max(0, ((time - from) / Math.max(1, to - from)) * 100))}%`;
  const labels = [`gestart ${formatTime(start)}`, `analyse ~${formatTime(analysis)}`, `advies ~${formatTime(advice)}`];
  return <div className="first-timeline" role="img" aria-label={`Tijdlijn: ${labels.join(", ")}`}>
    <div className="first-timeline-bar">
      <span className="first-timeline-fill" style={{ width: at(now) }} />
      <span className="first-timeline-mark" style={{ left: at(Date.parse(analysis)) }} />
    </div>
    <div className="first-timeline-labels" aria-hidden="true">{labels.map((label) => <span key={label}>{label}</span>)}</div>
  </div>;
}

function FirstProgress({ state, name }: { state: FirstAnalysisState; name: string }) {
  const order = state.opdracht?.status === "bezig" ? state.opdracht : null;
  // Alleen de stappen van deze opdracht: een vervangen opdracht draagt niets over.
  const steps = order ? state.stappen.filter((step) => step.opdracht_id === order.id) : [];
  const leave = "je kunt deze pagina verlaten";
  const peildatum = order?.snapshot_id === state.snapshot_id ? state.peildatum : state.opdracht_peildatum;
  const meanwhile = order && <p className="first-meanwhile">Intussen: <a href={`#snapshots/${order.snapshot_id}`}>Snapshot bekijken</a>
    {peildatum && ` · snapshot van ${formatDate(peildatum)}`}</p>;
  // Een opdracht zonder stappen (van vóór de stappen, of net gestart) toont alleen het begin.
  if (steps.length === 0) return <>
    <StatusLine>Gestart {order ? formatTime(order.gestart) : "zojuist"} · {leave}.</StatusLine>
    {meanwhile}
  </>;
  const current = [...steps].reverse().find((step) => step.einde == null) ?? null;
  const last = current ?? steps[steps.length - 1]!;
  const at = stepOf(last);
  const reason = current?.soort === "bijstellen" ? steps[steps.indexOf(current) - 1]?.reden ?? null : null;
  const bridge = reason?.soort === "kasbrug" ? reason : null;
  const expected = state.verwacht;
  const times = [expected?.analyse && `Analyse ~${formatTime(expected.analyse)}`,
    expected?.advies && `${expected.analyse ? "advies" : "Advies"} ~${formatTime(expected.advies)}`].filter(Boolean);
  const estimate = times.length > 0 ? times.join(" · ")
    : expected?.reden === "langer" ? "Duurt langer dan gebruikelijk; de agent werkt nog" : "Nog geen schatting";
  const percent = bridge && formatPercent(bridge.afwijking, 0, 0);
  const title = !current ? firstSteps[at]! : bridge ? `Verwachte kasstroom ${percent} te ${bridge.richting === "hoger" ? "hoog" : "laag"}`
    : reason ? "Controle: de agent stelt bij" : current.soort === "aannames" ? "Scenario’s en aannames met bron"
      : current.soort === "snapshot" ? "Snapshot lezen" : "Rekenen en controleren";
  return <>
    <p className="first-status">
      <Badge tone={last.poging >= 3 ? "warn" : "info"}>{last.poging >= 3 ? "laatste poging" : `stap ${at + 1} van 4`}</Badge>
      {" "}<span role="status">{estimate} · {leave}</span>
    </p>
    <div className="first-progress">
      <ol className="first-steps">
        {firstSteps.map((label, index) => {
          const own = steps.filter((step) => stepOf(step) === index);
          const done = index < at || (index === at && !current);
          const running = index === at && current !== null;
          const end = done ? own[own.length - 1]?.einde : null;
          return <li key={label} className={done ? "first-step-done" : running ? "first-step-now" : undefined}
            aria-current={running ? "step" : undefined}>
            <span className="first-step-mark" aria-hidden="true">{done ? "✓" : ""}</span>
            <span className="first-step-name">{done && <span className="visually-hidden">Klaar: </span>}{label}
              {done && index === 1 && own[0] && <span className="muted"> · {minutes(own[0])}</span>}
              {running && (current?.soort === "bijstellen" ? " · agent stelt bij" : " · bezig")}
            </span>
            {end ? <span className="mono">{formatTime(end)}</span>
              : index === 3 && expected?.advies ? <span className="mono">~{formatTime(expected.advies)}</span> : null}
          </li>;
        })}
      </ol>
      <section className="first-now" aria-label="Nu">
        <p className="first-now-label">Nu</p>
        <h3>{title}</h3>
        {order && expected?.analyse && expected.advies &&
          <FirstTimeline start={order.gestart} analysis={expected.analyse} advice={expected.advies} />}
        {bridge ? <p>De verwachte vrije kasstroom voor het eerste jaar, {billions(bridge.basis_j1)}, ligt {percent}
          {bridge.richting === "hoger" ? " boven" : " onder"} de {billions(bridge.gerealiseerd)} die {name} in {bridge.boekjaar} echt
          binnenhaalde. De agent verklaart dat met een bron, of stelt groei, marge of investeringen bij. Dit is een gewone
          controle; daarna rekent AIMM opnieuw.</p>
          : current?.soort === "aannames" && <p>De agent stelt scenario’s, gewichten en een reden per aanname op uit het snapshot
            {peildatum && ` van ${formatDate(peildatum)}`}.</p>}
      </section>
      <div className="first-extra">
        {meanwhile}
        <details>
          <summary>Hoe werkt dit?</summary>
          <p>Model {order?.model ?? order?.provider}; poging {last.poging} van 3.</p>
          {reason?.soort === "overig" && <p className="first-reason">{reason.herstelreden}</p>}
        </details>
      </div>
    </div>
  </>;
}

function HorizonChoice({ horizon, disabled, onChange }: { horizon: Horizon; disabled: boolean; onChange: (value: Horizon) => void }) {
  const id = useId();
  return <div className="first-horizon">
    <label htmlFor={id}>Horizon</label>
    <select id={id} value={horizon} disabled={disabled} aria-describedby={`${id}-uitleg`}
      onChange={(event) => onChange(horizons.find((item) => String(item) === event.target.value) ?? 5)}>
      {horizons.map((item) => <option key={item} value={item}>{item} jaar{item === 5 ? " (standaard)" : ""}</option>)}
    </select>
    <p id={`${id}-uitleg`} className="muted">De termijn waarover de agent rendement en risico beoordeelt; standaard 5 jaar.</p>
    {horizon <= 2 && <p>Bij {horizon} jaar hangt de uitkomst vooral af van de verkoopwaarde, dus van herwaardering en timing.</p>}
  </div>;
}

// Analyse opnieuw opstellen: dezelfde keuzes als bij de eerste analyse; er verdwijnt niets.
function RestartPanel({ onCancel, onStart, onLocked }: {
  onCancel: () => void; onStart: (horizon: Horizon) => void; onLocked: () => void;
}) {
  const titleId = useId();
  const [horizon, setHorizon] = useState<Horizon>(5);
  const [editing, setEditing] = useState(false);
  return <section className="analysis-panel" aria-labelledby={titleId}>
    <h3 id={titleId}>Analyse opnieuw opstellen</h3>
    <HorizonChoice horizon={horizon} disabled={false} onChange={setHorizon} />
    <FirstAnalysisNorms editing={editing} onEdit={setEditing} onLocked={onLocked} />
    <div className="actions">
      <button type="button" onClick={onCancel}>Annuleren</button>
      <button type="button" className="btn btn-primary" disabled={editing}
        aria-describedby={editing ? `${titleId}-normen` : undefined} onClick={() => onStart(horizon)}>Opstellen</button>
    </div>
    {editing && <p id={`${titleId}-normen`} className="muted">Bewaar of annuleer eerst de nieuwe normen.</p>}
  </section>;
}

function NoAnalysis({ state, name, starting, failure, revising, restarting = false, onStart, onLocked }: {
  state: FirstAnalysisState; name: string; starting: boolean; failure: string | null; revising: boolean;
  restarting?: boolean; onStart: (horizon: Horizon) => void; onLocked: () => void;
}) {
  const titleId = useId();
  const [horizon, setHorizon] = useState<Horizon>(state.opdracht?.horizon ?? 5);
  const [editing, setEditing] = useState(false);
  const order = state.opdracht;
  const busy = starting || order?.status === "bezig";
  const failed = order?.status === "mislukt";
  // Een ontbrekende marktwaarde of wisselkoers los je op in Bedrijfsdata (spec 11).
  const toData = ["Marktgegevens ontbreken: ", "Wisselkoers ontbreekt."].some((start) => order?.reden?.startsWith(start));
  return <article className="card" aria-labelledby={titleId}>
    {(busy || failed) && <div className="card-h">
      <h2 id={titleId}>{busy ? restarting ? "Analyse wordt opgesteld" : revising ? "Aannames worden herzien" : "Eerste analyse wordt opgesteld" : "Eerste analyse mislukt"}</h2>
    </div>}
    <div className={busy || failed ? "card-b" : "card-b analysis-none"}>
      {busy ? <FirstProgress state={state} name={name} /> : failed ? <>
        <p role="alert">{order.reden}</p>
        {failure && <div role="alert">{failure}</div>}
        <div className="actions">
          {toData &&
            <a className="btn btn-primary" href="#bedrijfsdata">Naar Bedrijfsdata</a>}
          {state.snapshot_id ? <button className={toData ? "btn" : "btn btn-primary"}
            onClick={() => onStart(order.horizon)}>Opnieuw opstellen</button> : <p>Maak eerst een snapshot in Snapshots.</p>}
          <span className="status-line">Poging gestart {formatDateTime(order.gestart)}</span>
        </div>
      </> : <>
        <h2 id={titleId}>Nog geen analyse</h2>
        <p>De eerste analyse van een aandeel stelt de agent op uit het nieuwste snapshot
          {state.peildatum && ` (${formatDate(state.peildatum)})`}, met scenario&apos;s, gewichten en een reden per aanname.</p>
        {failure && <div role="alert">{failure}</div>}
        {state.snapshot_id ? <>
          <HorizonChoice horizon={horizon} disabled={starting} onChange={setHorizon} />
          <FirstAnalysisNorms editing={editing} onEdit={setEditing} onLocked={onLocked} />
          <button className="btn btn-primary first-start" disabled={editing} aria-describedby={editing ? `${titleId}-normen` : undefined}
            onClick={() => onStart(horizon)}>Eerste analyse opstellen</button>
          {editing && <p id={`${titleId}-normen`} className="muted">Bewaar of annuleer eerst de nieuwe normen.</p>}
        </> : <p>Maak eerst een snapshot in Snapshots.</p>}
      </>}
    </div>
    {busy && <p className="card-note">Leest alleen het snapshot; er worden geen bronnen opgehaald.</p>}
  </article>;
}

// Een mislukte herlezing houdt een eerder geladen lijst vast; zonder geladen lijst wordt de fout
// de toestand van het onderdeel.
function keep<T>(failure: unknown) {
  return (current: State<T>): State<T> => current !== null && "data" in current ? current : { failure };
}

// Eerste analyse vanuit Overzicht: dezelfde toelating, opdracht en herstelroute als Analyse.
// Leest alleen de opdrachtstand; pas de knop start een opdracht. Een afgeronde opdracht meldt
// zich via `onCompleted`, waarna Overzicht de opgeslagen analyse leest.
export function FirstAnalysisCard({ securityId, name, onLocked, onCompleted }: {
  securityId: string; name: string; onLocked: () => void; onCompleted: () => void;
}) {
  const [first, setFirst] = useState<State<FirstAnalysisState>>(null);
  const [attempt, setAttempt] = useState(0);
  const [starting, setStarting] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const running = useRef(false);
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);
  useEffect(() => {
    const controller = new AbortController();
    getFirstAnalysis(securityId, controller.signal).then((data) => {
      if (controller.signal.aborted) return;
      setFirst({ data });
      const busy = data.opdracht?.status === "bezig";
      if (running.current && !busy) onCompleted();
      running.current = busy;
    }, (error: unknown) => {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setFirst(keep(error));
    });
    return () => controller.abort();
  }, [securityId, attempt, onLocked, onCompleted]);
  const busy = first !== null && "data" in first && first.data.opdracht?.status === "bezig";
  useEffect(() => {
    if (!busy) return;
    const timer = window.setInterval(() => setAttempt((value) => value + 1), 2000);
    return () => window.clearInterval(timer);
  }, [busy]);
  async function start(horizon: Horizon) {
    if (starting) return;
    const controller = new AbortController();
    request.current = controller;
    setStarting(true); setFailure(null);
    try {
      const { order, peildatum } = await startFirstAnalysis(securityId, horizon, controller.signal);
      running.current = order.status === "bezig";
      setFirst((current) => current && "data" in current ? { data: { ...current.data, opdracht: order, stappen: [],
        verwacht: null, snapshot_id: order.snapshot_id, peildatum, opdracht_peildatum: peildatum } } : current);
      setAttempt((value) => value + 1);
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setFailure(errorMessage(error));
    } finally { if (!controller.signal.aborted) setStarting(false); }
  }
  if (first === null) return <div className="card card-b"><Loading>Eerste analyse laden…</Loading></div>;
  if ("failure" in first) return <LoadError onRetry={() => setAttempt((value) => value + 1)}>{errorMessage(first.failure)}</LoadError>;
  return <NoAnalysis state={first.data} name={name} starting={starting} failure={failure} revising={false}
    onStart={(horizon) => void start(horizon)} onLocked={onLocked} />;
}

type Unread = { list: "Analyses" | "Toegelaten snapshots"; failure: unknown };

// `onChanged` meldt elke vastgelegde wijziging (beslissing, advies, nieuwe analyse), zodat
// Overzicht dezelfde stand toont.
export function SecurityAnalyses({ securityId, name, runId, active, snapshotRevision, reselection, onLocked, onDeleted, onFirstCompleted, onChanged }: {
  securityId: string; name: string; runId: string; active: boolean; snapshotRevision: number; reselection: number;
  onLocked: () => void; onDeleted?: () => void; onFirstCompleted?: () => void; onChanged?: () => void;
}) {
  const [runs, setRuns] = useState<State<AnalysisSummary[]>>(null);
  const [first, setFirst] = useState<State<FirstAnalysisState>>(null);
  const [starting, setStarting] = useState(false);
  const [startFailure, setStartFailure] = useState<string | null>(null);
  // De uitkomst van een herziening die geen nieuwe analyse opende (resultaat 3) of mislukte.
  const [revision, setRevision] = useState<{ text: string; failed: boolean } | null>(null);
  const firstRequest = useRef<AbortController | null>(null);
  const firstInProgress = useRef(false);
  // Analyse opnieuw opstellen: de analyses vóór de start, om een gelijke uitkomst te herkennen.
  const restartRuns = useRef<{ ids: string[]; horizon: Horizon } | null>(null);
  const [restarting, setRestarting] = useState(false);
  const [restartFailure, setRestartFailure] = useState<RestartFailure | null>(null);
  const [firstSelected, setFirstSelected] = useState<string | null>(null);
  if (firstSelected !== null && runId === firstSelected) setFirstSelected(null);
  useEffect(() => () => firstRequest.current?.abort(), []);
  const [snapshots, setSnapshots] = useState<State<AnalysisSnapshot[]>>(null);
  const [attempt, setAttempt] = useState(0);
  const [created, setCreated] = useState<Created | null>(null);
  const [unread, setUnread] = useState<Unread | null>(null);
  const [retry, setRetry] = useState(0);
  // Zolang het paneel Nieuwe analyse open staat, blijft die analyse getoond, ook als een herlezing
  // een nieuwere analyse oplevert of Analyse uit beeld is: paneel, weigering en lopende aanvraag
  // blijven dan staan. Een andere gekozen analyse sluit het paneel.
  const [held, setHeld] = useState<string | null>(null);
  if (held !== null && runId && runId !== held) setHeld(null);
  // Verlaat Erwin het tabblad, dan krijgen de ingeklapte secties weer hun beginstand.
  const [visit, setVisit] = useState(0);
  const [shown, setShown] = useState(active);
  if (shown !== active) {
    setShown(active);
    if (!active) setVisit((value) => value + 1);
  }
  // De statusregel na verwijderen; daarna opent de nieuwste overgebleven analyse.
  const [removed, setRemoved] = useState<string | null>(null);
  const deleted = (analyses: DeletedAnalysis[]) => {
    setRemoved(`Analyse ${numbers(analyses)} ${analyses.length === 1 ? "is" : "zijn"} verwijderd · ` +
      formatDateTime(new Date().toISOString()));
    setHeld(null);
    setCreated(null);
    setAttempt((value) => value + 1);
    onDeleted?.();
    window.location.hash = "analyse";
  };
  const status = removed && <StatusLine>{removed}</StatusLine>;
  // Elke lezing haalt eerst de analyselijst en daarna de toegelaten snapshots op en zet ze samen:
  // bij het laden, na een nieuwe analyse of beslissing, bij terugkeer naar Analyse en na elke
  // geslaagde snapshotopslag, ook als die pas afrondt nadat Analyse al weer in beeld is.
  // De snapshotlezing draagt de vergelijking van de server met de nieuwste analyse
  // (`later_dan_nieuwste_analyse`, in één transactie gelezen); alleen zij bepaalt primaire knop en
  // melding. Ze start na de analyselijst en is dus nooit ouder dan die lijst. Het antwoord op een
  // nieuwe analyse draagt dezelfde lijst, gelezen na de opslag; die geldt tot een geslaagde herlezing.
  // Een nieuwe lezing breekt de vorige af, zodat een ouder antwoord een nieuwer niet overschrijft.
  // Mislukt een herlezing, dan blijft de geladen lijst staan en blijven paneel en lopende
  // aanvraag intact.
  const wasActive = useRef(active);
  useEffect(() => {
    const left = wasActive.current && !active;
    wasActive.current = active;
    if (left) return;
    const controller = new AbortController();
    const settled = <T,>(read: Promise<T>) => read.then((data) => ({ data }), (failure: unknown) => ({ failure }));
    void (async () => {
      // De opdracht blijft eigenaar van voltooiing: een opgeslagen run kan nog in herstel zijn.
      // Lees de lijst ná de opdrachtstatus, zodat de definitieve run al in die lijst staat.
      const firstRead = await settled(getFirstAnalysis(securityId, controller.signal));
      if (controller.signal.aborted) return;
      if ("failure" in firstRead && isUnauthorized(firstRead.failure)) { onLocked(); return; }
      const runsRead = await settled(listAnalyses(securityId, controller.signal));
      if (controller.signal.aborted) return;
      const snapshotsRead = await settled(listAnalysisSnapshots(securityId, controller.signal));
      if (controller.signal.aborted) return;
      const waitingForRun = firstInProgress.current && "data" in firstRead &&
        firstRead.data.opdracht?.status !== "bezig" && firstRead.data.opdracht?.run_id &&
        !("data" in runsRead && runsRead.data.some((run) => run.id === firstRead.data.opdracht?.run_id));
      // Bij een mislukte lijstlezing blijft herstel verversen tot de gekoppelde run is gelezen.
      if (!waitingForRun) {
        setFirst("data" in firstRead ? firstRead : keep(firstRead.failure));
        if ("data" in firstRead) {
          const order = firstRead.data.opdracht;
          if (order?.status === "bezig") firstInProgress.current = true;
          else if (firstInProgress.current) {
            firstInProgress.current = false;
            onFirstCompleted?.();
            const again = restartRuns.current;
            restartRuns.current = null;
            setRestarting(false);
            const revised = "data" in runsRead && runsRead.data.length > 0;
            const made = "data" in runsRead ? runsRead.data.find((run) => run.id === order?.run_id) : undefined;
            if (again && order?.status === "mislukt") setRestartFailure({ text: order.reden ?? "onbekende oorzaak", horizon: again.horizon });
            else if (again && made) setCreated({ id: made.id, nummer: made.nummer, tijdstip: made.tijdstip,
              created: !again.ids.includes(made.id), snapshots: "data" in snapshotsRead ? snapshotsRead.data : [] });
            else if (order?.status === "mislukt" && revised) setRevision({ text: `Aannames niet herzien: ${order.reden ?? "onbekende oorzaak"}`, failed: true });
            else if (order?.status === "gereed" && order.reden) setRevision({ text: `${order.reden} · ${formatDateTime(new Date().toISOString())}`, failed: false });
            if (order?.run_id) {
              setFirstSelected(order.run_id);
              window.location.hash = `analyse/${order.run_id}`;
            }
          }
        }
      }
      const failures: Unread[] = [];
      if ("failure" in runsRead) failures.push({ list: "Analyses", failure: runsRead.failure });
      if ("failure" in snapshotsRead) failures.push({ list: "Toegelaten snapshots", failure: snapshotsRead.failure });
      if (failures.some((item) => isUnauthorized(item.failure))) {
        onLocked();
        return;
      }
      setRuns("data" in runsRead ? runsRead : keep(runsRead.failure));
      setSnapshots("data" in snapshotsRead ? snapshotsRead : keep(snapshotsRead.failure));
      setUnread(failures[0] ?? null);
    })();
    return () => controller.abort();
  }, [securityId, onLocked, onFirstCompleted, attempt, active, snapshotRevision, retry]);
  const reload = () => {
    setRuns(null); setSnapshots(null); setUnread(null); setHeld(null); setAttempt((value) => value + 1);
  };

  const firstBusy = first !== null && "data" in first && first.data.opdracht?.status === "bezig";
  useEffect(() => {
    if (!firstBusy) return;
    const timer = window.setInterval(() => setAttempt((value) => value + 1), 2000);
    return () => window.clearInterval(timer);
  }, [firstBusy]);
  const startFirst = async (horizon: Horizon, vertrekpunt?: string) => {
    if (starting) return;
    const controller = new AbortController();
    firstRequest.current = controller;
    setStarting(true); setStartFailure(null); setRevision(null); setRestartFailure(null);
    try {
      const { order, peildatum } = await startFirstAnalysis(securityId, horizon, controller.signal, vertrekpunt);
      firstInProgress.current = order.status === "bezig";
      // De nieuwe opdracht heeft nog geen stappen of schatting. Haar snapshot en peildatum komen
      // uit de start zelf, ook als een ander tabblad intussen een nieuwer snapshot opsloeg.
      setFirst((current) => current && "data" in current ? { data: { ...current.data, opdracht: order, stappen: [],
        verwacht: null, snapshot_id: order.snapshot_id, peildatum, opdracht_peildatum: peildatum } } : current);
      setAttempt((value) => value + 1);
    } catch (error) {
      if (!controller.signal.aborted) {
        const again = restartRuns.current;
        restartRuns.current = null;
        setRestarting(false);
        if (isUnauthorized(error)) onLocked();
        else if (again) setRestartFailure({ text: errorMessage(error), horizon: again.horizon });
        else setStartFailure(errorMessage(error));
      }
    } finally { if (!controller.signal.aborted) setStarting(false); }
  };

  if (runs === null || snapshots === null) return <div className="card card-b"><Loading>Analyses laden…</Loading></div>;
  if ("failure" in runs || "failure" in snapshots) {
    const failure = "failure" in runs ? runs.failure : "failure" in snapshots ? snapshots.failure : null;
    return <LoadError onRetry={reload}>{errorMessage(failure)}</LoadError>;
  }
  if (runs.data.length === 0 || firstBusy) {
    if (first === null) return <Loading>Eerste analyse laden…</Loading>;
    if ("failure" in first) return <LoadError onRetry={() => setAttempt((value) => value + 1)}>{errorMessage(first.failure)}</LoadError>;
    return <section className="analysis">{status}<NoAnalysis state={first.data} name={name} starting={starting}
      failure={startFailure} revising={runs.data.length > 0} restarting={restarting} onStart={(horizon) => void startFirst(horizon)} onLocked={onLocked} /></section>;
  }
  const chosen = firstSelected || runId || held || (runs.data[0]?.id ?? "");
  // Een hier gemaakte analyse is door het POST-antwoord bevestigd en opent ook als de analyselijst
  // daarna niet is gelezen.
  const known = runs.data.some((run) => run.id === chosen) || created?.id === chosen;
  // Zonder gelezen analyselijst is van een andere analyse onbekend of ze bestaat.
  if (!known && unread?.list === "Analyses") return <LoadError onRetry={reload}>{errorMessage(unread.failure)}</LoadError>;
  const newer = snapshots.data.find((snapshot) => snapshot.later_dan_nieuwste_analyse);
  return <section className="analysis">
    {status}
    {revision && (revision.failed ? <p role="alert">{revision.text}</p> : <StatusLine>{revision.text}</StatusLine>)}
    {startFailure && <p role="alert">Aannames niet herzien: {startFailure}</p>}
    {unread !== null && <LoadError onRetry={() => { setUnread(null); setRetry((value) => value + 1); }}>
      {unread.list} niet opnieuw gelezen: {errorMessage(unread.failure)}
    </LoadError>}
    {known ? <AnalysisRequest key={chosen} securityId={securityId} name={name} runId={chosen} runs={runs.data}
      snapshots={snapshots.data} newer={newer} created={created} reselection={reselection} visit={visit} onLocked={onLocked}
      onChanged={() => { setAttempt((value) => value + 1); onChanged?.(); }} onPanel={(open) => setHeld(open ? chosen : null)}
      onDeleted={deleted} onRevise={(vertrekpunt) => void startFirst(5, vertrekpunt)}
      restart={restartFailure} onRestart={(horizon) => {
        if (starting) return;
        restartRuns.current = { ids: runs.data.map((run) => run.id), horizon };
        setRestarting(true);
        void startFirst(horizon);
      }}
      onCreated={(made) => {
        setCreated(made);
        setSnapshots({ data: made.snapshots });
        setAttempt((value) => value + 1);
        onChanged?.();
        window.location.hash = `analyse/${made.id}`;
      }} /> : <UnknownRun name={name} />}
    {/* Een eigen key: AnalysisRequest is een broer met key `chosen`; gelijke keys dupliceren de kaart. */}
    <Fold key={`alle-${chosen}`} title="Alle analyses" line={allLine(runs.data, chosen)} reset={visit}>
      <AllAnalyses runs={runs.data} selected={chosen} />
    </Fold>
  </section>;
}
