"use client";

import { useEffect, useRef, useState, type MouseEvent, type ReactNode, type Ref } from "react";

import { DossierSetup, type CompanyFacts, type YearFacts } from "@/components/dossier-setup";
import { Badge, SourceGate, formatDate, formatDateTime, formatPercent, formatMultiple, groupDigits, type Source } from "@/components/ui";
import {
  errorMessage,
  getSnapshot,
  isUnauthorized,
  type SnapshotInfo,
  type SnapshotValueInfo,
} from "@/lib/api-client";

// De onderdelen van het dossier in de volgorde van de tabbladen; het id is ook de hash.
export const PARTS = [
  { id: "overzicht", label: "Overzicht" },
  { id: "documenten", label: "Documenten" },
  { id: "notities", label: "Notities" },
  { id: "bevestiging", label: "Bevestiging" },
  { id: "snapshots", label: "Snapshots" },
  { id: "analyse", label: "Analyse" },
  { id: "bedrijfsdata", label: "Bedrijfsdata" },
  { id: "gegevens", label: "Gegevens" },
] as const;
export type Part = (typeof PARTS)[number]["id"];

// Het onderdeel bij een hash als `#bevestiging`, of null bij een lege of onbekende hash.
export function partOf(hash: string): Part | null {
  return PARTS.find((part) => `#${part.id}` === hash.split("/", 1)[0])?.id ?? null;
}

// Een punt voor Te doen, zoals het onderdeel het aanmerkt: Evidence of het onderdeel
// beslist; het overzicht toont alleen. `link: false`: er is in het dossier geen handeling.
// Met `concept` en `periods` toont het overzicht de Nederlandse begripsnaam met de perioden.
export type TodoPoint = {
  key: string; part: Part; what: string; mono: boolean; status: string; reason: string; link?: false;
  concept?: string; periods?: string[];
};
// Wat Bevestiging nu ziet, voor Dekking: de boekjaren van de kalender en per combinatie of de
// waarde bruikbaar is of een keuze vraagt.
export type CoverageYear = { label: string; start: string; end: string };
export type CoverageFacts = {
  years: CoverageYear[];
  cells: (CoverageYear & { concept: string; usable: boolean; choiceNeeded: boolean })[];
};
// Wat een onderdeel doorgeeft. `failed`: het onderdeel kon niet laden, de punten zijn onbekend.
// `loading`: het onderdeel leest opnieuw; de doorgegeven stand is van de vorige lezing.
// `data` (Bedrijfsdata) en `years` (boekjaarkalender in Bevestiging) voeden Inrichten,
// `coverage` (Bevestiging) Dekking en `latest` (Notities) Laatste notitie.
export type PartReport = {
  points: TodoPoint[]; failed?: boolean; loading?: boolean;
  usable?: { count: number; total: number; attention: number; note: string | null };
  data?: CompanyFacts; years?: YearFacts | "failed"; coverage?: CoverageFacts;
  latest?: { id: string; title: string; updated_at: string } | null;
};
export type Reports = Partial<Record<Part, PartReport>>;
// Het laatste snapshot volgens de lijst van Snapshots (nieuwste eerst).
export type LatestSnapshot = { status: "loading" } | { status: "error" } | { status: "ready"; id: string | null };

export type SnapshotState = { status: "loading" } | { status: "none" } | { status: "unknown" } |
  { status: "error"; message: string } | { status: "ready"; snapshot: SnapshotInfo };

function label(part: Part): string {
  return PARTS.find((item) => item.id === part)?.label ?? part;
}

// Leest alleen het laatste snapshot; de lijst komt uit het onderdeel Snapshots.
export function useLatestSnapshot(securityId: string, latest: LatestSnapshot, onLocked: () => void) {
  const [fetched, setFetched] = useState<{ id: string; attempt: number; state: SnapshotState } | null>(null);
  const [attempt, setAttempt] = useState(0);
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  const id = latest.status === "ready" ? latest.id : null;
  // Zonder gelezen lijst geldt een eerder detailresultaat niet meer: ook als de lijst
  // daarna hetzelfde snapshot noemt, toont Kerncijfers pas het antwoord van de nieuwe lezing.
  if (latest.status !== "ready" && fetched !== null) setFetched(null);
  useEffect(() => {
    if (id === null) return;
    const controller = new AbortController();
    getSnapshot(securityId, id, controller.signal).then(
      (snapshot) => {
        if (!controller.signal.aborted) setFetched({ id, attempt, state: { status: "ready", snapshot } });
      },
      (failure: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(failure)) locked.current();
        else setFetched({ id, attempt, state: { status: "error", message: errorMessage(failure) } });
      },
    );
    return () => controller.abort();
  }, [securityId, id, attempt]);
  let state: SnapshotState = { status: "loading" };
  if (latest.status === "error") state = { status: "unknown" };
  else if (latest.status === "ready" && id === null) state = { status: "none" };
  else if (fetched && fetched.id === id && fetched.attempt === attempt) state = fetched.state;
  return { state, retry: () => setAttempt((value) => value + 1) };
}

// Nederlandse namen van de catalogusbegrippen; de catalogus zelf heeft alleen een definitie.
// Een onbekende sleutel blijft zichtbaar als sleutel (`conceptName` geeft dan null).
const CONCEPT_NAMES: Record<string, string> = {
  ebitmarge: "EBIT-marge",
  omzetgroei: "Omzetgroei",
  verkoopaanname: "Verkoop op H",
  gewicht: "Gewicht",
  bufferpad: "Cashbuffer",
  beslissende_lacunes: "Beslissende lacunes",
  cashcorrectie: "Cashcorrectie",
  p0: "P0",
  peildatum: "Koersdatum P0",
  opening: "Openingswaarden",
  omzet: "Omzet",
  cash: "Cash",
  bruto_schuld: "Bruto schuld",
  aandelen: "Aandelen",
  werkkapitaal: "Werkkapitaal",
  markt: "Markt",
  beta: "Bèta",
  de: "D/E",
  belasting: "Belasting",
  eigenvermogenskosten: "Kapitaalkosten",
  k_e_zoekinterval: "Zoekinterval kₑ",
  zoekinterval: "Zoekinterval",
  methode: "Methode",
  ev_posten: "EV-posten",
  stresspad: "Stresspad",
  core_fcfe_referentie: "FCFE-referentie",
  verliesbudget: "Verliesbudget",
  concentratiegrens: "Concentratiegrens",
  terminaal: "Terminale aannames",
  groei: "Groei",
  rendement_nieuw_eigen_vermogen: "Rendement op nieuw eigen vermogen",
  cashbeloningsratio: "Cashbeloningsratio",
  afschrijvingsratio: "Afschrijvingsratio",
  sbc_ratio: "Aandelenbeloningsratio",
  schuldrentevoet: "Schuldrentevoet",
  cashrentevoet: "Cashrentevoet",
  belastingtarief: "Belastingtarief",
  werkkapitaalratio: "Werkkapitaalratio",
  overige_nietkas: "Overige niet-kasposten",
  capexratio: "Investeringsratio",
  nieuwe_schuld: "Nieuwe schuld",
  aflossing: "Aflossing",
  sbc: "Aandelenbeloning",
  emissie: "Emissie",
  vrijwillige_inkoop: "Vrijwillige aandeleninkoop",
  compensatie_inkoopprijs: "Inkoopprijs ter compensatie",
  dividendvloer: "Dividendvloer",
  payout: "Uitkeringsratio",
  cashbeleid: "Cashbeleid",
  jaren: "Jaren",
  scenario: "Scenario",
  rf: "Risicovrije rente",
  erp: "Aandelenrisicopremie",
  leases: "Leases",
  ondergrens: "Ondergrens",
  bovengrens: "Bovengrens",
  ev_ebitda: "EV/EBITDA",
  p_fcfe: "P/FCFE",
  irr: "IRR",
  fcfe_h: "FCFE in jaar H",
  multiple: "Multiple",
  referentie: "Referentie",
  verkoopprijs: "Verkoopprijs",
  economische_prijs: "Economische prijs",
  overtollige_cash_h: "Overtollige cash op H",
  overtollige_cash_p0: "Overtollige cash bij P0",
  k_e: "kₑ",
  identiteit: "Identiteit",
  leverancierscode: "Leverancierscode",
  rapportagevaluta_standaard: "Rapportagevaluta en standaard",
  boekjaarkalender: "Boekjaarkalender",
  risicovrije_rente: "Risicovrije rente",
  impliciet_indexrendement: "Impliciet indexrendement",
  wettelijk_belastingtarief: "Wettelijk belastingtarief",
  ongeleverde_sectorbeta: "Ongeleverde sectorbèta zonder kascorrectie",
  netto_omzet: "Netto-omzet",
  brutomarge: "Brutomarge",
  bedrijfsresultaat_ifrs: "Bedrijfsresultaat (IFRS)",
  underlying_bedrijfsresultaat: "Underlying bedrijfsresultaat",
  afschrijvingen_amortisatie: "Afschrijvingen en amortisatie",
  aandelengebaseerde_beloning: "Aandelengebaseerde beloning",
  rentelasten_totaal: "Rentelasten",
  leaserente: "Leaserente",
  rentebaten: "Rentebaten",
  resultaat_voor_belasting: "Resultaat voor belasting",
  belastinglast: "Belastinglast",
  nettowinst_gewone_aandeelhouders: "Nettowinst gewone aandeelhouders",
  resultaat_beeindigde_activiteiten: "Resultaat beëindigde activiteiten",
  eenmalige_posten: "Eenmalige posten",
  wpa_verwaterd_underlying: "Winst per aandeel, verwaterd underlying",
  wpa_ifrs: "Winst per aandeel (IFRS)",
  operationele_kasstroom: "Operationele kasstroom",
  capex_totaal: "Capex",
  capex_onderhoud_groei: "Capex naar onderhoud en groei",
  leasebetalingen: "Leasebetalingen",
  leaseaflossingen: "Leaseaflossingen",
  mutatie_werkkapitaal: "Mutatie werkkapitaal",
  betaald_dividend: "Betaald dividend",
  inkoop_eigen_aandelen: "Inkoop eigen aandelen",
  opname_schuld: "Opname van schuld",
  aflossing_schuld: "Aflossing van schuld",
  betaalde_rente_buiten_cfo: "Betaalde rente buiten CFO",
  vrije_kasstroom_onderneming: "Vrije kasstroom onderneming",
  vrije_kasstroom_ahold: "Vrije kasstroom (Ahold)",
  liquide_middelen: "Liquide middelen",
  kortlopende_beleggingen: "Kortlopende beleggingen",
  bruto_schuld_zonder_leases: "Bruto schuld zonder leases",
  leaseverplichtingen: "Leaseverplichtingen",
  bruto_schuld_totaal: "Bruto schuld inclusief leases",
  minderheidsbelangen: "Minderheidsbelangen",
  voorraden: "Voorraden",
  handelsvorderingen: "Handelsvorderingen",
  schulden_aan_leveranciers: "Schulden aan leveranciers",
  eigen_vermogen: "Eigen vermogen",
  goodwill_mva_gebruiksrechten: "Goodwill, materiële vaste activa en gebruiksrechten",
  pensioenverplichtingen: "Pensioenverplichtingen",
  kredietfaciliteiten: "Kredietfaciliteiten",
  aandelen_uitstaand: "Uitstaande aandelen",
  gewogen_gemiddeld_aantal_aandelen: "Gewogen gemiddeld aantal aandelen",
  gewogen_gemiddeld_aantal_aandelen_verwaterd: "Gewogen gemiddeld aantal aandelen (verwaterd)",
  eigen_aandelen_andere_klassen: "Eigen aandelen en andere klassen",
  splitsingen_kapitaalhandelingen: "Splitsingen en kapitaalhandelingen",
  slotkoers: "Slotkoers",
  aangepaste_slotkoers: "Aangepaste slotkoers",
  dividend_per_aandeel: "Dividend per aandeel",
  dividend_inkoopbeleid: "Dividend- en inkoopbeleid",
  adr_verhouding: "ADR-verhouding",
  segmentcijfers: "Segmentcijfers",
  vergelijkbare_omzetgroei: "Vergelijkbare omzetgroei",
  wisselkoers_eur_usd: "Wisselkoers EUR/USD",
  guidance: "Guidance",
  consensusramingen: "Consensusramingen",
};

export function conceptName(concept: string): string | null {
  return Object.hasOwn(CONCEPT_NAMES, concept) ? CONCEPT_NAMES[concept] ?? null : null;
}

// Een begrip als vet tekstlabel: de Nederlandse naam, of de sleutel in mono als die onbekend is.
export function ConceptLabel({ concept }: { concept: string }) {
  const name = conceptName(concept);
  return <strong className={name === null ? "mono" : undefined}>{name ?? concept}</strong>;
}

// Kerncijfers en Dekking: deze vijf begrippen.
export const FIGURES = [
  "netto_omzet", "bedrijfsresultaat_ifrs", "resultaat_voor_belasting", "nettowinst_gewone_aandeelhouders",
  "leasebetalingen",
] as const;

function figureName(concept: string): string {
  return conceptName(concept) ?? concept;
}

const SOURCE_LABEL: Record<SnapshotValueInfo["sources"][number]["source"], string> = {
  esef: "ESEF", eodhd: "EODHD", document: "document",
};

type Period = NonNullable<SnapshotValueInfo["period"]>;

function samePeriod(a: Period | null, b: Period): boolean {
  return a !== null && a.kind === b.kind && a.label === b.label && a.start === b.start && a.end === b.end;
}

// De boekjaren van het snapshot, nieuwste eerst. De volledigheidscontrole volgt de actuele
// kalender; een opgenomen waarde voor een boekjaar met hetzelfde label maar andere data (een
// historische keuze na een kalendercorrectie) geeft geen eigen kolom.
function snapshotYears(snapshot: SnapshotInfo): Period[] {
  const checked = snapshot.completeness.flatMap((item) => item.period?.kind === "boekjaar" ? [item.period] : []);
  const labels = new Set(checked.map((period) => period.label));
  const others = snapshot.values.flatMap((item) =>
    item.period?.kind === "boekjaar" && !labels.has(item.period.label) ? [item.period] : []);
  const years = new Map<string, Period>();
  for (const period of [...checked, ...others]) years.set(period.label, period);
  return [...years.values()].sort((a, b) => b.end.localeCompare(a.end));
}

// De waarde van een begrip in een boekjaar zoals de volledigheidscontrole van het snapshot
// hem aanmerkt, op de hele periode (label, begin en einde): een opgenomen waarde is alleen
// bruikbaar als die controle de combinatie niet anders markeert (ontbrekend, conflicterend,
// ongeldig); anders "—" met die status.
type Cell = { value: SnapshotValueInfo } | { value: null; status: string | null };

function cellFor(snapshot: SnapshotInfo, concept: string, period: Period): Cell {
  const status = snapshot.completeness.find((item) => item.concept === concept
    && samePeriod(item.period, period))?.status ?? null;
  const value = snapshot.values.find((item) => item.concept === concept && samePeriod(item.period, period));
  if (value && (status === null || status === "beschikbaar")) return { value };
  return { value: null, status };
}

// Een bedrag als tekst: in miljoenen alleen als de decimale tekst exact op hele miljoenen
// eindigt (zes nullen, een fractie van alleen nullen); anders volledig. Geen afronding.
// Kerncijfers en Bevestiging gebruiken dezelfde weergave.
export function figure(value: { value: string; currency: string | null; unit?: string }): { text: string; unit: string } {
  if (value.unit === "fractie") return { text: formatPercent(value.value), unit: value.currency ?? "" };
  if (value.unit === "verhouding") return { text: formatMultiple(value.value), unit: "" };
  const currency = value.currency ?? "";
  const whole = /^(-?\d*[1-9]\d*)000000(?:\.0*)?$/.exec(value.value)?.[1];
  if (whole !== undefined) return { text: groupDigits(whole), unit: `mln ${currency}`.trim() };
  const trimmed = value.value.replace(/^(-?\d+)\.(\d*?)0+$/, (_, int: string, fraction: string) =>
    fraction ? `${int}.${fraction}` : int);
  return { text: groupDigits(trimmed), unit: currency };
}

function origin(value: SnapshotValueInfo): string {
  if (value.origin === "keuze" || value.origin === "afgeleid") return value.origin;
  const source = value.sources[0]?.source;
  return source ? SOURCE_LABEL[source] : value.origin;
}

// Verloop: per boekjaar een staafje, oudste links, het nieuwste donker. Staven beginnen bij
// nul; de hoogte volgt de waarde ten opzichte van de grootste absolute waarde in de rij, een
// negatieve waarde staat onder de nullijn. Alleen tekenen: de waarden komen uit het snapshot.
const BAR = 8;
const GAP = 3;
const HEIGHT = 20;

function Trend({ name, years, cells }: { name: string; years: Period[]; cells: Cell[] }) {
  const shown = cells.map((cell) => cell.value ? figure(cell.value) : null);
  const units = new Set(shown.flatMap((item) => item ? [item.unit] : []));
  const oneUnit = units.size === 1 ? [...units][0] ?? "" : null;
  const words = years.map((year, index) => {
    const item = shown[index];
    if (!item) return `${year.label} geen waarde`;
    return `${year.label} ${item.text}${oneUnit === null && item.unit ? ` ${item.unit}` : ""}`;
  }).join(", ");
  const label = `Verloop ${name.charAt(0).toLowerCase()}${name.slice(1)}: ${words}${oneUnit ? ` ${oneUnit}` : ""}`;
  if (units.size === 0) return <span role="img" aria-label={label}>—</span>;
  const numbers = cells.map((cell) => cell.value ? Number(cell.value.value) : null);
  const up = Math.max(0, ...numbers.map((value) => value ?? 0));
  const down = Math.max(0, ...numbers.map((value) => -(value ?? 0)));
  const scale = up + down > 0 ? HEIGHT / (up + down) : 0;
  const zero = up * scale;
  const width = years.length * (BAR + GAP) - GAP;
  return (
    <svg className="trend" role="img" aria-label={label} width={width} height={HEIGHT} viewBox={`0 0 ${width} ${HEIGHT}`}>
      {numbers.map((value, index) => {
        if (value === null) return null;
        const size = Math.abs(value) * scale;
        return <rect key={years[index]?.label ?? index} x={index * (BAR + GAP)} y={value < 0 ? zero : zero - size}
          width={BAR} height={size} className={index === years.length - 1 ? "trend-last" : undefined} />;
      })}
      {down > 0 && <line x1={0} x2={width} y1={zero} y2={zero} />}
    </svg>
  );
}

// Op een telefoon staat het nieuwste boekjaar na Verloop; de cel staat daarom twee keer in de
// rij, elk alleen zichtbaar op zijn eigen breedte.
function FigureCell({ cell, unit, className }: { cell: Cell; unit: string | null; className: string }) {
  if (!cell.value) return <td className={className}>—</td>;
  const shown = figure(cell.value);
  return <td className={className}>{shown.text}
    {unit === null && <span className="cell-sub">{shown.unit}</span>}</td>;
}

function KeyFigureTable({ snapshot }: { snapshot: SnapshotInfo }) {
  const all = snapshotYears(snapshot);
  const columns = all.slice(0, 2);
  const trendYears = [...all].reverse();
  const rows = FIGURES.map((concept) => ({
    concept, name: figureName(concept),
    columns: columns.map((year) => cellFor(snapshot, concept, year)),
    trend: trendYears.map((year) => cellFor(snapshot, concept, year)),
  }));
  // De eenheid één keer in de kop als alle getoonde waarden haar hebben; anders per cel.
  const units = new Set(rows.flatMap((row) => row.columns.flatMap((cell) => cell.value ? [figure(cell.value).unit] : [])));
  const unit = units.size === 1 ? [...units][0] ?? null : null;
  const first = trendYears[0]?.label;
  const last = trendYears.at(-1)?.label;
  return <>
    <div className="card-h"><h3 id="key-figures-heading">Kerncijfers</h3>{unit && <span className="muted">{unit}</span>}</div>
    <div className="table-box">
      <table className="table key-figures" aria-label="Kerncijfers">
        <thead><tr>
          <th scope="col">Begrip</th>
          {columns.map((year) => <th key={year.label} scope="col" className="num phone-hide">{year.label}</th>)}
          <th scope="col">Verloop {first === last ? first : `${first ?? ""}–${last ?? ""}`}</th>
          {columns[0] && <th scope="col" className="num phone-only">{columns[0].label}</th>}
          <th scope="col" className="phone-hide">Herkomst</th>
        </tr></thead>
        <tbody>{rows.map((row) => {
          const newest = row.columns[0];
          const status = newest && !newest.value ? newest.status : null;
          return (
            <tr key={row.concept}>
              <th scope="row">{row.name}{status && <span className="phone-only"><Badge>{status}</Badge></span>}</th>
              {row.columns.map((cell, index) =>
                <FigureCell key={columns[index]?.label ?? index} cell={cell} unit={unit} className="num phone-hide" />)}
              <td><Trend name={row.name} years={trendYears} cells={row.trend} /></td>
              {newest && <FigureCell cell={newest} unit={unit} className="num phone-only" />}
              <td className="phone-hide">{newest?.value ? origin(newest.value) : status ? <Badge>{status}</Badge> : "—"}</td>
            </tr>
          );
        })}</tbody>
      </table>
    </div>
    <div className="card-note card-foot">
      <span>Snapshot met peildatum {formatDate(snapshot.reference_date)}
        {snapshot.outcome === "onvolledig" && <Badge>onvolledig</Badge>}</span>
      <a href="#snapshots">Naar Snapshots</a>
    </div>
  </>;
}

function KeyFigures({ state, onRetry }: { state: SnapshotState; onRetry: () => void }) {
  const source: Source = { name: "Snapshots", see: "Snapshots",
    state: state.status === "unknown" || state.status === "error" ? "failed" : state.status === "loading" ? "loading" : "ready" };
  return (
    <section aria-labelledby="key-figures-heading" className="card">
      {state.status === "ready" ? <KeyFigureTable snapshot={state.snapshot} /> : <>
        <div className="card-h"><h3 id="key-figures-heading">Kerncijfers</h3></div>
        <SourceGate card="Kerncijfers" sources={[source]} loading="Kerncijfers laden…">
          {() => null}
        </SourceGate>
        {state.status === "error" && <div className="card-b"><div role="alert"><p>{state.message}</p>
          <button type="button" onClick={onRetry}>Opnieuw proberen</button></div></div>}
      </>}
    </section>
  );
}

// Boekjaren als tekst: aaneengesloten jaren als reeks ("2021–2025"), anders opgesomd.
function yearsText(labels: string[]): string {
  if (!labels.every((label) => /^\d{4}$/.test(label))) return labels.join(", ");
  const years = [...new Set(labels.map(Number))].sort((a, b) => a - b);
  const runs: [number, number][] = [];
  for (const year of years) {
    const run = runs.at(-1);
    if (run && run[1] + 1 === year) run[1] = year;
    else runs.push([year, year]);
  }
  return runs.map(([from, to]) => from === to ? `${from}` : `${from}–${to}`).join(", ");
}

// De punten van alle onderdelen in de volgorde van de tabbladen. Punten van een onderdeel met
// hetzelfde begrip, dezelfde status en dezelfde reden worden één punt met hun perioden samen.
function allPoints(reports: Reports): TodoPoint[] {
  const points: TodoPoint[] = [];
  const merged = new Map<string, TodoPoint>();
  for (const part of PARTS) {
    for (const point of reports[part.id]?.points ?? []) {
      if (point.concept === undefined || point.periods === undefined) { points.push(point); continue; }
      const key = `${point.part}|${point.concept}|${point.status}|${point.reason}`;
      const found = merged.get(key);
      if (found) found.periods = [...(found.periods ?? []), ...point.periods];
      else {
        const copy = { ...point };
        merged.set(key, copy);
        points.push(copy);
      }
    }
  }
  return points;
}

function pointText(point: TodoPoint): { text: string; mono: boolean } {
  if (point.concept === undefined) return { text: point.what, mono: point.mono };
  const name = conceptName(point.concept);
  return { text: `${name ?? point.concept} ${yearsText(point.periods ?? [])}`.trim(), mono: name === null };
}

function sourceState(report: PartReport | undefined): Source["state"] {
  if (report?.failed) return "failed";
  return !report || report.loading ? "loading" : "ready";
}

// Te doen steunt bij Bevestiging ook op de boekjaarkalender (het kalenderpunt): zolang die
// laadt of niet kon laden, zijn de punten van Bevestiging onbekend.
function todoState(part: Part, report: PartReport | undefined): Source["state"] {
  const state = sourceState(report);
  if (part !== "bevestiging" || state !== "ready") return state;
  if (report?.years === "failed") return "failed";
  return report?.years === undefined ? "loading" : "ready";
}

const PHONE_LIMIT = 3;

// `primary`: het eerste punt krijgt de primaire knop; niet zolang Inrichten er staat, dat
// heeft zelf de primaire knop.
function Todo({ reports, primary }: { reports: Reports; primary: boolean }) {
  const [all, setAll] = useState(false);
  const sources: Source[] = (["documenten", "bevestiging", "bedrijfsdata"] as const).map((part) =>
    ({ name: label(part), see: label(part), state: todoState(part, reports[part]) }));
  const ready = sources.every((source) => source.state === "ready");
  const points = allPoints(reports);
  const note = reports.bevestiging?.usable?.note;
  return (
    <section aria-labelledby="todo-heading" className={all ? "card todo all" : "card todo"}>
      <div className="card-h"><h3 id="todo-heading">Te doen</h3>
        {ready && points.length > 0 && <span className="nav-count">{points.length}<span className="visually-hidden"> punten</span></span>}</div>
      <SourceGate card="Te doen" sources={sources} loading="Te doen laden…">
        {() => points.length === 0 ? <div className="card-b"><p>Niets vraagt nu een handeling.{note && <> {note}</>}</p></div> : <>
          <ul className="rows" aria-label="Punten">
            {points.map((point, index) => {
              const { text, mono } = pointText(point);
              return (
                <li key={point.key} className={index >= PHONE_LIMIT ? "todo-extra" : undefined}>
                  <p className="todo-part">{label(point.part)}</p>
                  <p><strong className={mono ? "mono" : undefined}>{text}</strong><Badge>{point.status}</Badge></p>
                  <p className="muted">{point.reason}</p>
                  {point.link !== false && <a href={`#${point.part}`}
                    className={primary && index === 0 ? "btn btn-primary" : "btn"}>Naar {label(point.part)}</a>}
                </li>
              );
            })}
          </ul>
          {points.length > PHONE_LIMIT && (
            <button type="button" className="btn-sm more" aria-expanded={all} onClick={() => setAll((value) => !value)}>
              {all ? "minder tonen" : `alles tonen (${points.length})`}
            </button>
          )}
        </>}
      </SourceGate>
    </section>
  );
}

// De laatst gewijzigde notitie uit de lijst van Notities. Openen gaat via de route van een
// klik in die lijst, met de vraag bij onopgeslagen tekst.
function LatestNoteCard({ report, onOpen }: { report: PartReport | undefined; onOpen: (id: string) => void }) {
  const state = sourceState(report);
  const note = state === "ready" ? report?.latest ?? null : null;
  return (
    <section aria-labelledby="latest-note-heading" className="card">
      <div className="card-h"><h3 id="latest-note-heading">Laatste notitie</h3>
        {note && <a href="#notities" className="btn btn-sm" onClick={() => onOpen(note.id)}>Openen</a>}</div>
      <SourceGate card="Laatste notitie" sources={[{ name: "Notities", see: "Notities", state }]} loading="Laatste notitie laden…">
        {() => <div className="card-b">{note ? <>
          <p className="latest-title"><strong>{note.title}</strong></p>
          <p className="muted">Gewijzigd {formatDateTime(note.updated_at)}</p>
        </> : <p>Nog geen notities. <a href="#notities">Naar Notities</a></p>}</div>}
      </SourceGate>
    </section>
  );
}

// Per begrip en boekjaar: bruikbaar (✓), keuze nodig (?) of telt niet (–), zoals Bevestiging
// het nu ziet. Een combinatie zonder regel telt niet.
const MARKS = {
  ok: { sign: "✓", text: "bruikbaar" },
  choice: { sign: "?", text: "keuze nodig" },
  none: { sign: "–", text: "telt niet" },
} as const;
type Mark = keyof typeof MARKS;

function markFor(facts: CoverageFacts, concept: string, year: CoverageYear): Mark {
  const cell = facts.cells.find((item) => item.concept === concept && item.label === year.label
    && item.start === year.start && item.end === year.end);
  if (cell?.usable) return "ok";
  return cell?.choiceNeeded ? "choice" : "none";
}

function MarkSign({ mark }: { mark: Mark }) {
  return <><span className={`mark mark-${mark}`} aria-hidden="true">{MARKS[mark].sign}</span>
    <span className="visually-hidden">{MARKS[mark].text}</span></>;
}

function Coverage({ report }: { report: PartReport | undefined }) {
  const state = sourceState(report);
  const facts = state === "ready" ? report?.coverage ?? null : null;
  const years = facts ? [...facts.years].sort((a, b) => a.end.localeCompare(b.end)).slice(-5) : [];
  const grid = facts ? FIGURES.map((concept) => ({ concept, marks: years.map((year) => markFor(facts, concept, year)) })) : [];
  const total = grid.length * years.length;
  const usable = grid.reduce((count, row) => count + row.marks.filter((mark) => mark === "ok").length, 0);
  return (
    <section aria-labelledby="coverage-heading" className="card">
      <div className="card-h"><h3 id="coverage-heading">Dekking van de gegevens</h3>
        {total > 0 && <span className="muted">{usable} van {total} bruikbaar</span>}</div>
      <SourceGate card="Dekking" sources={[{ name: "Bevestiging", see: "Bevestiging", state }]} loading="Dekking laden…">
        {() => total === 0 ? <div className="card-b"><p className="muted">Verschijnt zodra de boekjaarkalender is bevestigd.</p></div> : <>
          <div className="table-box">
            <table className="table coverage" aria-label="Dekking van de gegevens">
              <thead><tr>
                <th scope="col">Begrip</th>
                {years.map((year) => <th key={year.label} scope="col">{year.label}</th>)}
              </tr></thead>
              <tbody>{grid.map((row) => (
                <tr key={row.concept}>
                  <th scope="row">{figureName(row.concept)}</th>
                  {row.marks.map((mark, index) => <td key={years[index]?.label ?? index}><MarkSign mark={mark} /></td>)}
                </tr>
              ))}</tbody>
            </table>
          </div>
          <div className="card-note">
            <p className="legend">{(Object.keys(MARKS) as Mark[]).map((mark) => <span key={mark}>
              <span className={`mark mark-${mark}`} aria-hidden="true">{MARKS[mark].sign}</span> {MARKS[mark].text}</span>)}</p>
            <p>Huidige stand; een nieuw snapshot legt deze vast.</p>
          </div>
        </>}
      </SourceGate>
    </section>
  );
}

// Het overzicht voor de belegger: links het hoofdblok (Inrichten zolang er geen snapshot is,
// anders Kerncijfers) met daaronder Koers en Dividend (`market`, ook zonder snapshot), rechts
// Te doen, Laatste notitie en Dekking. Op een telefoon staat Te doen bovenaan.
// `security`: de stand van het aandeel, een bron van Inrichten.
export function DossierOverview({ snapshot, onRetry, reports, security, market, onIdentity, onOpenNote }: {
  snapshot: SnapshotState; onRetry: () => void; reports: Reports; security: Source["state"];
  market: ReactNode; onIdentity: () => void; onOpenNote: (id: string) => void;
}) {
  const setup = snapshot.status === "none";
  return (
    <section aria-label="Overzicht" className="overview">
      <div className="overview-main">
        {setup ? <DossierSetup reports={reports} security={security} onIdentity={onIdentity} />
          : <KeyFigures state={snapshot} onRetry={onRetry} />}
        {market}
      </div>
      <div className="overview-side">
        <Todo reports={reports} primary={!setup} />
        <LatestNoteCard report={reports.notities} onOpen={onOpenNote} />
        <Coverage report={reports.bevestiging} />
      </div>
    </section>
  );
}

// De tabbladen van het dossier: links met de hash als adres; het actieve tabblad volgt
// `active`. Op een telefoon scrolt de rij zelf horizontaal en schuift het actieve tabblad
// in beeld, zonder de pagina te verschuiven.
export function DossierTabs({ reports, active, onClick, ref }: {
  reports: Reports; active: Part; onClick: (event: MouseEvent<HTMLElement>) => void; ref?: Ref<HTMLElement>;
}) {
  const points = allPoints(reports);
  const list = useRef<HTMLUListElement>(null);
  // Bij een wissel en bij elke andere maat van de rij of een tabblad: een andere breedte
  // (draaien van de telefoon) of een later geladen aantal bij een eerder tabblad.
  useEffect(() => {
    const row = list.current;
    if (!row) return;
    const align = () => {
      const tab = row.querySelector<HTMLElement>('[aria-current="page"]');
      if (!tab) return;
      const box = row.getBoundingClientRect();
      const place = tab.getBoundingClientRect();
      if (place.left < box.left) row.scrollLeft -= box.left - place.left;
      else if (place.right > box.right) row.scrollLeft += place.right - box.right;
    };
    align();
    const resize = new ResizeObserver(align);
    resize.observe(row);
    for (const tab of row.querySelectorAll("a")) resize.observe(tab);
    window.addEventListener("resize", align);
    return () => {
      resize.disconnect();
      window.removeEventListener("resize", align);
    };
  }, [active]);
  return (
    <nav ref={ref} aria-label="Onderdelen van het dossier" className="dossier-tabs" onClick={onClick}>
      <ul ref={list}>{PARTS.map((part) => {
        const count = points.filter((point) => point.part === part.id).length;
        return (
          <li key={part.id}>
            <a href={`#${part.id}`} aria-current={active === part.id ? "page" : undefined}>
              {part.label}
              {count > 0 && <span className="nav-count">{count}<span className="visually-hidden"> openstaand</span></span>}
            </a>
          </li>
        );
      })}</ul>
    </nav>
  );
}
