"use client";

import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { conceptName } from "@/components/dossier-overview";
import { Badge, Empty, LoadError, Loading, StatusLine, formatAmount, formatDate, formatDateTime, formatMultiple, formatPercent } from "@/components/ui";
import type { components } from "@/generated/api";
import { ApiError, errorMessage, getAnalysis, getAnalysisReport, isUnauthorized, listAnalyses, saveDecision, type Analysis, type AnalysisSummary, type Decision, type DecisionInput } from "@/lib/api-client";

type Value = components["schemas"]["JsonValue"];
type Path = components["schemas"]["Aannamepad"];
type State<T> = { data: T } | { failure: unknown } | null;
type Formatter = (value: string) => string;

const missing = "niet in deze versie";
const roleNames: Record<string, string> = {
  negatief: "Negatief", "bescheiden tegenvaller": "Bescheiden tegenvaller", basis: "Basis", positief: "Positief",
};
const percentFields = new Set([
  "q", "gewicht", "omzetgroei", "ebitmarge", "afschrijvingsratio", "sbc_ratio", "schuldrentevoet",
  "cashrentevoet", "belasting", "belastingtarief", "werkkapitaalratio", "capexratio", "payout",
  "groei", "rendement_nieuw_eigen_vermogen", "eigenvermogenskosten", "cashbeloningsratio",
  "rf", "erp", "houdgrens", "verliesbudget", "concentratiegrens", "irr", "indexrendement",
]);
const runLink = (id: string) => `#analyse/${id}`;
const role = (name: string) => (Object.hasOwn(roleNames, name) ? roleNames[name] : undefined) ?? name;
const nameOf = (key: string) => conceptName(key) ?? key;
const doc = (value?: Value): Record<string, Value> =>
  value != null && typeof value === "object" && !Array.isArray(value) ? value as Record<string, Value> : {};
const numberText = (value?: Value) =>
  typeof value === "number" || typeof value === "string" ? String(value) : null;
const strings = (value?: Value) => Array.isArray(value) ? value.filter((v) => typeof v === "string") : [];
const amount = (currency: string | null, min = 2, max = min): Formatter => (value) =>
  [formatAmount(value, min, max), currency].filter(Boolean).join(" ");

function reasonText(value: string): string {
  return value.replace(/^[^:]+(?=:)/, role).replace(/\b\w+_\w+\b/g, nameOf);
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

function assumptionFormat(key: string, money: Formatter): Formatter {
  if (percentFields.has(key)) return formatPercent;
  if (key === "ev_ebitda" || key === "multiple") return formatMultiple;
  if (["omzet", "cash", "bruto_schuld", "werkkapitaal", "p0", "bedrag_per_aandeel", "cashcorrectie",
    "bufferpad", "slotkoers", "fcfe_h", "referentie", "overtollige_cash_p0", "overtollige_cash_h",
    "verkoopprijs", "economische_prijs", "ebit", "afschrijvingen", "kortlopende_beleggingen", "minderheidsbelangen",
    "nettowinst", "pensioenverplichtingen", "leaseverplichtingen", "fcfe", "overtollige_cash",
    "aflossing", "nieuwe_schuld", "overige_nietkas", "compensatie_inkoopprijs", "dividendvloer",
    "bedrag", "prijs", "afwikkelingswaarde", "referentieprijs"].includes(key)) return money;
  return (value) => formatAmount(value, 0, 4);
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
  if ("status" in data && "redenen" in data && "waarde" in data) {
    return <Measure value={value} format={assumptionFormat(field, money)} />;
  }
  return <dl className="analysis-fields">{Object.entries(data).map(([key, item]) =>
    <div key={key}><dt>{nameOf(key)}</dt><dd>
      {field === "indexvergelijking" && key === "verschil" && item != null ?
        <span className="mono">{numeric(item, (v) => formatPercent(v, 2, 2, "pp"))}</span> :
        <Facts value={item} field={field === "indexrendement" && key === "waarde" ? field : key} money={money} />}
    </dd></div>)}</dl>;
}

function Provenance({ value, money }: { value: Record<string, Value>; money: Formatter }) {
  const { bronnen, reden, ...rest } = value;
  return <div className="analysis-reasons">
    {Array.isArray(bronnen) && bronnen.map((item, i) => {
      const source = doc(item);
      const { bron, datum, vindplaats, ...details } = source;
      delete details.oorsprong;
      return <div key={i}>
        {[bron, proseDate(datum), sourceLocation(vindplaats)].filter((item) => typeof item === "string").join(" · ")}
        <Facts value={details} field="bron" money={money} />
      </div>;
    })}
    {typeof reden === "string" && <span className="mono">{reasonText(reden)}</span>}
    {Object.keys(rest).length > 0 && <Facts value={rest} field="herkomst" money={money} />}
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
  "M(q)", "K_s", "Omslagmultiple", "Oud", "Nieuw", "Verschil", "Slotkoers", "K/W", "EV/EBITDA", "Gewogen IRR"]);

function Table({ label, columns, rows, kind, stack = true }: {
  label: string; columns: string[]; rows: { key: string; cells: ReactNode[]; selected?: boolean }[];
  kind?: string; stack?: boolean;
}) {
  return <div className="table-box"><table aria-label={label} className={`table analysis-table${stack ? " table-stack" : ""}${kind ? ` analysis-${kind}-table` : ""}`}>
    <thead><tr>{columns.map((label) => <th key={label} scope="col" className={kind !== "invoer" && numericColumns.has(label) ? "num" : undefined}>{label}</th>)}</tr></thead>
    <tbody>{rows.map(({ key, cells, selected }) =>
      <tr key={key} className={selected ? "analysis-selected" : undefined}>{columns.map((column, i) =>
        <td key={column} data-label={column} className={kind !== "invoer" && numericColumns.has(column) ? "num" : undefined}>{cells[i]}</td>)}</tr>)}</tbody>
  </table></div>;
}

function AnalysisList({ runs, selected }: { runs: AnalysisSummary[]; selected: string }) {
  return <article className="card">
    <div className="card-h"><h2>Analyses</h2><span className="muted">{runs.length} {runs.length === 1 ? "analyse" : "analyses"} · nieuwste eerst</span></div>
    {runs.length === 0 ? <div className="card-b"><Empty title="Nog geen analyses">
      Analyses en varianten ontstaan via de CLI met <code>aimm analyse run</code>. Daarna verschijnen ze hier.
    </Empty></div> : <>
      <Table label="Analyses" kind="lijst" columns={["Nr.", "Tijdstip", "Peildatum snapshot", "P0", "q", "Verkoopmethode", "K(q)", "IRR", "q bij P0", "Herbeoordeling", "Aanbeveling", "Beslissing"]}
        rows={runs.map((run) => {
          const money = amount(run.valuta);
          return { key: run.id, selected: run.id === selected, cells: [
            <span key="number" className="mono">{run.nummer}</span>,
            <a key="link" href={runLink(run.id)} aria-current={run.id === selected ? "location" : undefined}>
              <span className="analysis-mobile">Nr. {run.nummer} · </span>{formatDateTime(run.tijdstip)}</a>,
            formatDate(run.snapshot_peildatum), <span key="p0" className="mono">{money(run.p0)}</span>,
            <span key="q" className="mono">{formatPercent(run.q, 0, 2)}</span>, run.verkoopmethode ?? missing,
            <Measure key="k" value={run.koopgrens} format={money} />,
            <Measure key="irr" value={run.irr} format={formatPercent} />, <Badge key="status">{run.q_bij_p0}</Badge>,
            run.ouder_nummer == null ? <span className="analysis-no-parent">—</span> :
              [`herbeoordeling van nr. ${run.ouder_nummer}`, ...run.gewijzigde_aannames.map(pathName)].join(" · "),
            run.uitkomst ?? "—", run.keuze ?? "—",
          ] };
        })} />
    </>}
  </article>;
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
  const columns = ["Scenario", "Gewicht", "V0", "P[H]", "Verkoop op H", "M(q)", "IRR", "K_s"];
  if (!economic) columns.push("Omslagmultiple");
  return <section className="analysis-section">
    <div className="card-h"><h3>Scenario&apos;s</h3></div>
    <Table label="Scenario's" kind="scenario" columns={columns} rows={run.scenarios.map((s) => {
      const sale = doc(s.verkoopaanname);
      const cells: ReactNode[] = [role(s.rol), numeric(s.gewicht, formatPercent),
        <Measure key="v0" value={s.v0} format={money} />,
        <Measure key="p_h" value={s.p_h} format={money} />,
        <div key="sale"><Measure value={s.gekozen_verkoop} format={money} />
          {s.verkoopaanname != null && <small>{sale.ev_ebitda != null ? `${numeric(sale.ev_ebitda, formatMultiple)} EV/EBITDA` :
            sale.bedrag_per_aandeel != null ? `${numeric(sale.bedrag_per_aandeel, money)} vast` :
            sale.p_fcfe != null ? `P/FCFE ${String(sale.p_fcfe)}` : s.verkoopsoort}</small>}
        </div>,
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

function AnalysisDecisions({ run, securityId, onLocked, onSaved }: {
  run: Analysis; securityId: string; onLocked: () => void; onSaved: (decision: Decision) => void;
}) {
  const [choice, setChoice] = useState<DecisionInput["keuze"] | "">("");
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const [saved, setSaved] = useState<Decision | null>(null);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  const shown = run.aanbevelingen[0];
  const versions = new Map(run.aanbevelingen.map((advice, i) => [
    advice.id, `Advies nr. ${run.aanbevelingen.length - i} · ${advice.uitkomst} · ${formatDateTime(advice.tijdstip)}`,
  ]));

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || !choice || !reason.trim()) return;
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setFailure(null);
    setSaved(null);
    try {
      const decision = await saveDecision(securityId, run.samenvatting.id, {
        keuze: choice, reden: reason, aanbeveling_id: shown?.id ?? null,
      }, controller.signal);
      if (controller.signal.aborted) return;
      setSaved(decision);
      setChoice("");
      setReason("");
      onSaved(decision);
    } catch (error: unknown) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setFailure(errorMessage(error));
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  return <>
    <section className="analysis-section">
      <div className="card-h"><h3>Aanbeveling</h3></div>
      <div className="card-b">
        {run.aanbevelingen.length === 0 && <Empty title="Nog geen aanbeveling">
          Agentadvies verschijnt hier zodra het is vastgelegd.
        </Empty>}
        {run.aanbevelingen.map((advice) => <article key={advice.id}>
          <h4>{versions.get(advice.id)}</h4>
          <dl className="analysis-fields">
            <div><dt>Auteur</dt><dd>{advice.auteur}</dd></div>
            <div><dt>These</dt><dd>{advice.these}</dd></div>
            <div><dt>Dragende aannames</dt><dd><ul className="analysis-values">
              {advice.dragende_aannames.map((assumption, i) => <li key={i}>{assumption}</li>)}
            </ul></dd></div>
            <div><dt>Tegenbewijs</dt><dd>{advice.tegenbewijs}</dd></div>
          </dl>
        </article>)}
      </div>
    </section>
    <section className="analysis-section">
      <div className="card-h"><h3>Beslissing</h3></div>
      <div className="card-b">
        <form aria-label="Beslissing vastleggen" onSubmit={submit}>
          <p>{shown ? `Bij ${versions.get(shown.id)}` : "Zonder aanbeveling"}</p>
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
          <button type="submit" className="btn-primary" disabled={busy || !choice || !reason.trim()}>
            {busy ? "Bezig…" : "Beslissing bewaren"}
          </button>
        </form>
        {saved && <StatusLine>{saved.keuze} vastgelegd · {formatDateTime(saved.tijdstip)}</StatusLine>}
        {failure && <p role="alert">{failure}</p>}
        {run.beslissingen.map((decision) => <article key={decision.id}>
          <h4>{decision.keuze} · {formatDateTime(decision.tijdstip)}</h4>
          <p className="analysis-decision-reason">{decision.reden}</p>
          {decision.aanbeveling_id && <p>Bij {versions.get(decision.aanbeveling_id)}</p>}
        </article>)}
      </div>
    </section>
  </>;
}

function ReportDownload({ run, securityId, onLocked }: { run: Analysis; securityId: string; onLocked: () => void }) {
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const [downloaded, setDownloaded] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);

  async function download() {
    if (busy) return;
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setFailure(null);
    try {
      const pdf = await getAnalysisReport(securityId, run.samenvatting.id, controller.signal);
      if (controller.signal.aborted) return;
      const url = URL.createObjectURL(pdf);
      const link = document.createElement("a");
      link.href = url;
      link.download = `rapport-analyse-${run.samenvatting.nummer}.pdf`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 60_000);
      setDownloaded(new Date().toISOString());
    } catch (error: unknown) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setFailure(errorMessage(error));
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  return <section className="analysis-section">
    <div className="card-h"><h3>Rapport</h3></div>
    <div className="card-b">
      <p>Het vijfpagina-rapport van deze analyse met de nieuwste aanbeveling, als PDF.</p>
      <button type="button" className="btn-primary" disabled={busy} onClick={() => void download()}>
        {busy ? "Bezig…" : "Rapport"}
      </button>
      {downloaded && <StatusLine>Rapport gedownload · {formatDateTime(downloaded)}</StatusLine>}
      {failure && <LoadError onRetry={() => void download()}>Geen rapport: {failure}</LoadError>}
    </div>
  </section>;
}

function AnalysisDetail({ run, parent, reselection, securityId, onLocked, onSaved }: {
  run: Analysis; parent?: AnalysisSummary; reselection: number; securityId: string;
  onLocked: () => void; onSaved: (decision: Decision) => void;
}) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    // Wacht bij Terug tot de browser de vorige scrollpositie heeft hersteld.
    const frame = requestAnimationFrame(() => {
      heading.current?.focus({ preventScroll: true });
      heading.current?.scrollIntoView({ block: "start", behavior: "instant" });
    });
    return () => cancelAnimationFrame(frame);
  }, [reselection]);
  const head = run.samenvatting;
  const money = amount(head.valuta);
  const stress = doc(run.stress);
  const payout = doc(run.uitkeringsrendement);
  const payoutTotal = doc(payout.totaal);
  const test = run.omgekeerde_toets;
  const fixed = doc(test.vaste_invoer);
  const interval = doc(test.interval);
  const groei = doc(test.omzetgroei);
  const terugrekening = doc(test.terugrekening);
  const history = run.multiples;
  const p0 = history.bij_p0;
  const close = <a className="btn-sm" href="#analyse">Sluiten</a>;
  return <article className="card analysis-detail">
    <div className="card-h"><h2 ref={heading} tabIndex={-1}>Analyse nr. {head.nummer} · {formatDateTime(head.tijdstip)}{head.ouder_nummer != null && ` · herbeoordeling van nr. ${head.ouder_nummer}`}</h2>{close}</div>
    <p className="card-note">q {formatPercent(head.q, 0, 2)} eigen rendementseis · Verkoopmethode {head.verkoopmethode ?? missing}
      {" · "}H {run.h} jaar · N {run.n} jaar · kₑ {formatPercent(run.eigenvermogenskosten)} kapitaalkosten
      {" · "}Omslag-kₑ <Measure value={run.omslag_k_e} format={formatPercent} />
      {" · "}Peildatum snapshot {formatDate(head.snapshot_peildatum)} · koersdatum P0 {formatDate(head.koersdatum)}</p>
    <section className="analysis-section">
      <div className="card-h"><h3>Uitkomst bij P0</h3></div>
      <dl className="analysis-results card-b">
        <div><dt>P0</dt><dd><strong className="mono">{money(head.p0)}</strong><small>
          {Array.isArray(run.p0_bron.bronnen) ? "Slotkoers" : "Handmatige koers"} {formatDate(head.koersdatum)}</small>
          <small>EV/EBITDA bij P0 <Measure value={p0.ev_ebitda} format={formatMultiple} /></small></dd></div>
        <div><dt>Gewogen K(q)</dt><dd><Measure value={head.koopgrens} format={money} />
          {["q gehaald", "q niet gehaald"].includes(head.q_bij_p0) && <small><Badge>{head.q_bij_p0}</Badge></small>}
          <small>Koopgrens bij q {formatPercent(head.q, 0, 2)}</small></dd></div>
        <div><dt>Gewogen IRR</dt><dd><Measure value={head.irr} format={formatPercent} /><small>Bij P0</small></dd></div>
        <div><dt>Houdgrens</dt><dd><Measure value={run.houdgrens} format={formatPercent} /></dd></div>
        <div><dt>Gewogen K(houdgrens)</dt><dd><Measure value={run.houdprijs} format={money} /></dd></div>
        <div><dt>Modelzone</dt><dd><Measure value={run.modelzone} /></dd></div>
        <div><dt>{run.rekenversie >= 5 ? "Netto uitkeringsrendement" : "Bruto uitkeringsrendement"}</dt>
          <dd><Measure value={payout.status === missing ? payout : payout.totaal} format={formatPercent} />
            {run.rekenversie >= 5 && typeof payoutTotal.periode === "string" &&
              <small>Jaarperiode {payoutTotal.periode} · {String(payoutTotal.grondslag)}</small>}</dd></div>
        <div><dt>Stressverlies bij P0</dt><dd><Measure value={stress.verlies_p0} format={formatPercent} />
          {typeof stress.rol === "string" && <small>Stresspad {role(stress.rol)}</small>}</dd></div>
        <div><dt>Gewogen omslagmultiple</dt><dd><Measure value={run.gewogen_omslagmultiple} format={formatMultiple} suffix={run.gewogen_multiplemaat} />
          {run.gewogen_multiplemaat === "EV/EBITDA" && <small>Historisch <Band value={history.ev_band} /></small>}</dd></div>
      </dl>
      <Sensitivities run={run} />
    </section>
    <ReportDownload run={run} securityId={securityId} onLocked={onLocked} />
    <AnalysisDecisions run={run} securityId={securityId} onLocked={onLocked} onSaved={onSaved} />
    {run.ouder_id && <Variant run={run} parentId={run.ouder_id} money={money} oldMoney={amount(parent?.valuta ?? null)} />}
    <Scenarios run={run} money={money} />
    <div className="split card-b analysis-section">
      <section><h3>Stress en toetsen</h3>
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
          <details><summary>Vaste aannames</summary><Facts value={fixed} field="vaste_invoer" money={money} /></details>
        </>}
      </section>
    </div>
    <section className="analysis-section">
      <div className="card-h"><h3>Historische multiples</h3></div>
      <Table label="Historische multiples" columns={["Boekjaar", "Slotkoers", "K/W", "EV/EBITDA", "Koersbron"]} rows={[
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
        { key: "p0", cells: [`Bij P0 · boekjaar ${history.laatste_jaar ?? "onbekend"}`, money(head.p0),
          <Measure key="kw" value={p0.kw} format={formatMultiple} />, <Measure key="ev" value={p0.ev_ebitda} format={formatMultiple} />, ""] },
      ]} />
    </section>
    <div className="card-b analysis-section"><details><summary>Meer gegevens</summary>
      <p>Rekenversie {run.rekenversie} · contractversie {run.contractversie}</p>
      <h4>Methode</h4><Facts value={run.methode} field="methode" money={money} />
      <h4>Herkomst P0 · {formatDate(head.koersdatum)}</h4><Provenance value={run.p0_bron} money={money} />
      <h4>kₑ-zoekinterval</h4>
      {run.k_e_zoekinterval == null ? missing : <p>{numeric(run.k_e_zoekinterval.ondergrens, formatPercent)}
        {" – "}{numeric(run.k_e_zoekinterval.bovengrens, formatPercent)}</p>}
      {run.k_e_zoekinterval_bron && <Provenance value={run.k_e_zoekinterval_bron} money={money} />}
      <h4>Openingswaarden</h4>
      <dl className="analysis-fields">{Object.entries(run.opening).map(([key, value]) => <div key={key}>
        <dt>{nameOf(key)}</dt><dd><Facts value={value} field={key} money={money} />
          <Provenance value={doc(run.openingsherkomst[key])} money={money} /></dd>
      </div>)}</dl>
      <h4>Multiples van P[H] in Basis</h4>
      <p>Kortlopende beleggingen en minderheidsbelangen op snapshotwaarde van boekjaar {history.laatste_jaar ?? "onbekend"}.
        De modelnettowinst per aandeel is de grondslag.</p>
      <p>K/W <Measure value={history.op_h.kw} format={formatMultiple} /> · EV/EBITDA <Measure value={history.op_h.ev_ebitda} format={formatMultiple} /></p>
      {run.scenarios.map((s) => <section key={s.rol}>
        <h4>{role(s.rol)}</h4>
        {typeof s.verkoopaanname?.naam === "string" && <p>Verkoopaanname {s.verkoopaanname.naam}</p>}
        <p>Impliciet LT-rendement <Measure value={s.langetermijnrendement} format={formatPercent} /></p>
        <h5>Indexvergelijking</h5><Facts value={s.indexvergelijking} field="indexvergelijking" money={money} />
        <h5>Jaar-H-brug</h5>{s.horizonbrug == null ? missing : <Facts value={s.horizonbrug} field="horizonbrug" money={money} />}
      </section>)}
    </details></div>
  </article>;
}

function UnknownRun({ name }: { name: string }) {
  return <div className="card card-b" role="alert">
    <p>Deze analyse bestaat niet bij {name}. Het adres wijst naar een onbekende run.</p>
    <a href="#analyse">Naar alle analyses</a>
  </div>;
}

function AnalysisRequest({ securityId, name, runId, runs, reselection, onLocked, onSaved }: {
  securityId: string; name: string; runId: string; runs: AnalysisSummary[]; reselection: number; onLocked: () => void;
  onSaved: () => void;
}) {
  const [detail, setDetail] = useState<State<Analysis>>(null);
  const [attempt, setAttempt] = useState(0);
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
  }, [securityId, runId, onLocked, attempt]);
  if (detail === null) return <div className="card card-b"><Loading>Analyse laden…</Loading></div>;
  if ("data" in detail) return <AnalysisDetail run={detail.data}
    parent={runs.find((run) => run.id === detail.data.ouder_id)} reselection={reselection}
    securityId={securityId} onLocked={onLocked}
    onSaved={(decision) => {
      const data = detail.data;
      setDetail({ data: {
        ...data, beslissingen: [decision, ...data.beslissingen],
        samenvatting: { ...data.samenvatting, keuze: decision.keuze },
      } });
      onSaved();
    }} />;
  if (detail.failure instanceof ApiError && detail.failure.status === 404) return <UnknownRun name={name} />;
  return <LoadError onRetry={() => { setDetail(null); setAttempt((value) => value + 1); }}>
    {errorMessage(detail.failure)}
  </LoadError>;
}

export function SecurityAnalyses({ securityId, name, runId, reselection, onLocked }: {
  securityId: string; name: string; runId: string; reselection: number; onLocked: () => void;
}) {
  const [runs, setRuns] = useState<State<AnalysisSummary[]>>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    listAnalyses(securityId, controller.signal).then(
      (data) => { if (!controller.signal.aborted) setRuns({ data }); },
      (failure: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(failure)) onLocked();
        else setRuns({ failure });
      },
    );
    return () => controller.abort();
  }, [securityId, onLocked, attempt]);

  if (runs === null) return <div className="card card-b"><Loading>Analyses laden…</Loading></div>;
  if ("failure" in runs) return <LoadError onRetry={() => { setRuns(null); setAttempt((value) => value + 1); }}>
    {errorMessage(runs.failure)}
  </LoadError>;
  const selected = runs.data.some((run) => run.id === runId);
  return <section className="analysis">
    <AnalysisList runs={runs.data} selected={runId} />
    {runId && (selected ? <AnalysisRequest key={runId} securityId={securityId} name={name} runId={runId}
      runs={runs.data} reselection={reselection} onLocked={onLocked}
      onSaved={() => setAttempt((value) => value + 1)} /> :
      <UnknownRun name={name} />)}
  </section>;
}
