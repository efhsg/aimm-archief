"use client";

import { useEffect, useRef, useState, type MouseEvent, type ReactNode, type Ref } from "react";

import type { CompanyFacts } from "@/components/dossier-setup";
import { Badge, SourceGate, formatPercent, formatMultiple, groupDigits, type Source } from "@/components/ui";
import begrippen from "@/generated/begrippen.json";
import {
  errorMessage,
  getSnapshot,
  isUnauthorized,
  type SnapshotInfo, type Confirmation, type ReportSearch,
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
  concept?: string; periods?: string[]; href?: string; action?: string;
};
// Wat Bevestiging nu ziet, voor Dekking: de boekjaren uit ESEF en EODHD en per combinatie of de
// waarde bruikbaar is.
export type CoverageYear = { label: string; start: string; end: string };
export type CoverageFacts = {
  years: CoverageYear[];
  cells: (CoverageYear & { concept: string; usable: boolean })[];
};
// Wat een onderdeel doorgeeft. `failed`: het onderdeel kon niet laden, de punten zijn onbekend.
// `loading`: het onderdeel leest opnieuw; de doorgegeven stand is van de vorige lezing.
// `data` (Bedrijfsdata) voedt Inrichten, `coverage` (Bevestiging) Dekking en `latest`
// (Notities) Laatste notitie.
export type PartReport = {
  points: TodoPoint[]; failed?: boolean; loading?: boolean;
  confirmation?: Confirmation;
  search?: {
    revision: string; reading: string[]; latest: ReportSearch | null;
    starting: boolean; failure: string | null; start?: () => void;
  };
  data?: CompanyFacts; coverage?: CoverageFacts;
  coverageError?: { message: string; onRetry: () => void };
  refreshPoint?: TodoPoint;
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

const CATALOG_NAMES = new Map(begrippen.map(({ key, name }) => [key, name]));

// Nederlandse namen voor velden van analyse en rapport buiten de catalogus.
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
  impliciet_indexrendement: "Impliciet indexrendement",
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
  capex_onderhoud_groei: "Capex naar onderhoud en groei",
  vrije_kasstroom_ahold: "Vrije kasstroom (Ahold)",
  wisselkoers: "Wisselkoers",
  kasstroombasis: "Kasstroombasis",
  eindfase: "Eindfase",
  uitkeringsbasis: "Uitkeringsbasis",
  leaseaflossingsratio: "Leaseaflossingsratio",
  marges: "Marges",
  ebit: "EBIT",
  afschrijvingen: "Afschrijvingen",
  nettowinst: "Nettowinst",
  fcfe: "FCFE",
  overtollige_cash: "Overtollige cash",
  operationele_leases: "Operationele leases",
  indexrendement: "Indexrendement",
  erp: "Marktrisicopremie",
  q: "Koopnorm q",
  h: "Horizon H",
  n: "Prognosejaren N",
  houdgrens: "Houdgrens",
  fractie_openingsaandelen: "Fractie van de openingsaandelen",
  afwikkelingswaarde: "Afwikkelingswaarde",
  referentieprijs: "Referentieprijs",
  bedrag: "Bedrag",
  prijs: "Prijs",
  naam: "Naam",
  status: "Status",
  verschil: "Verschil",
  redenen: "Redenen",
  reden: "Reden",
  waarde: "Waarde",
  bron: "Bron",
  voorbehoud: "Voorbehoud",
};

export function conceptName(concept: string): string | null {
  return CATALOG_NAMES.get(concept) ??
    (Object.hasOwn(CONCEPT_NAMES, concept) ? CONCEPT_NAMES[concept] ?? null : null);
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

const PHONE_LIMIT = 3;

function Todo({ reports, setup, stalePoint, setupParts }: {
  reports: Reports; setup: boolean; stalePoint: TodoPoint | null; setupParts: Part[];
}) {
  const [all, setAll] = useState(false);
  const sources: Source[] = (["documenten", "bevestiging", "bedrijfsdata"] as const)
    .filter((part) => !setupParts.includes(part))
    .map((part) => ({ name: label(part), see: label(part), state: sourceState(reports[part]) }));
  const ready = sources.every((source) => source.state === "ready");
  const points = allPoints(reports).filter((point) => !setupParts.includes(point.part));
  const company = reports.bedrijfsdata;
  const refreshPoint = setup && sourceState(company) === "ready" ? company?.refreshPoint : undefined;
  const availablePoints = [stalePoint, refreshPoint].filter((point) => point != null);
  if (stalePoint) points.unshift(stalePoint);
  if (refreshPoint) points.push(refreshPoint);
  if (ready && points.length === 0) return null;
  const displayPoints = (items: TodoPoint[]) => <ul className="rows" aria-label="Punten">
    {items.map((point, index) => {
      const { text, mono } = pointText(point);
      return <li key={point.key} className={index >= PHONE_LIMIT ? "todo-extra" : undefined}>
        <p className="todo-part">{label(point.part)}</p>
        <p><strong className={mono ? "mono" : undefined}>{text}</strong><Badge>{point.status}</Badge></p>
        <p className="muted">{point.reason}</p>
        {point.link !== false && <a href={point.href ?? `#${point.part}`}
          className={!setup && index === 0 ? "btn btn-primary" : "btn"}>{point.action ?? `Naar ${label(point.part)}`}</a>}
      </li>;
    })}
  </ul>;
  return (
    <section aria-labelledby="todo-heading" className={all ? "card todo all" : "card todo"}>
      <div className="card-h"><h3 id="todo-heading">Te doen</h3>
        {(ready || stalePoint) && points.length > 0 && <span className="nav-count">{points.length}<span className="visually-hidden"> punten</span></span>}</div>
      {!ready && availablePoints.length > 0 && displayPoints(availablePoints)}
      <SourceGate card="Te doen" sources={sources} loading="Te doen laden…">
        {() => <>
          {displayPoints(points)}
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

// Overzicht rond kwaliteit en prijs (spec 05). Zonder snapshot: Inrichten en de lokale koers.
// Met snapshot: beslisstrook of eerste analyse, daarna rij voor rij de kaarten uit het ontwerp
// en onderaan Te doen met Activiteit.
export function DossierOverview({ snapshot, reports, setup: setupCard, activity, activityFirst, stalePoint, setupParts, insight }: {
  snapshot: SnapshotState; reports: Reports; setup: ReactNode;
  activity: ReactNode; activityFirst: boolean; stalePoint: TodoPoint | null; setupParts: Part[];
  insight: { decision: ReactNode; rows: ReactNode[]; price: ReactNode };
}) {
  const setup = snapshot.status === "none";
  const todo = <Todo key="todo" reports={reports} setup={setup} stalePoint={stalePoint} setupParts={setupParts} />;
  const bottom = activityFirst ? [activity, todo] : [todo, activity];
  if (setup) {
    return <section aria-label="Overzicht" className="overview overview-setup">
      <div key="main" className="overview-main">{setupCard}{insight.price}</div>
      <div key="side" className="overview-side">{bottom}</div>
    </section>;
  }
  return <section aria-label="Overzicht" className="overview overview-insight">
    {insight.decision}
    {insight.rows.map((row, index) => <div key={index} className="overview-row">{row}</div>)}
    <div className="overview-row overview-bottom">{bottom}</div>
  </section>;
}

// De tabbladen van het dossier: links met de hash als adres; het actieve tabblad volgt
// `active`. Op een telefoon scrolt de rij zelf horizontaal en schuift het actieve tabblad
// in beeld, zonder de pagina te verschuiven.
export function DossierTabs({ reports, setupParts, failedParts, stalePoint, active, onClick, ref }: {
  reports: Reports; setupParts: Part[]; failedParts: Part[]; stalePoint: TodoPoint | null;
  active: Part; onClick: (event: MouseEvent<HTMLElement>) => void; ref?: Ref<HTMLElement>;
}) {
  const attentionParts = [...failedParts, ...allPoints(reports).map((point) => point.part)]
    .filter((part) => !setupParts.includes(part));
  if (setupParts.includes("bedrijfsdata") && sourceState(reports.bedrijfsdata) === "ready" && reports.bedrijfsdata?.refreshPoint) attentionParts.push("bedrijfsdata");
  if (stalePoint) attentionParts.push(stalePoint.part);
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
        const count = attentionParts.filter((target) => target === part.id).length;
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
