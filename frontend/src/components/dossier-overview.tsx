"use client";

import { useEffect, useRef, useState } from "react";

import { DossierSetup, type CompanyFacts, type YearFacts } from "@/components/dossier-setup";
import { groupDigits } from "@/components/security-confirmation";
import { Badge, Loading } from "@/components/ui";
import {
  errorMessage,
  getSnapshot,
  isUnauthorized,
  type SnapshotInfo,
  type SnapshotValueInfo,
} from "@/lib/api-client";

// De onderdelen van het dossier, in volgorde; het id is ook het anker.
export const PARTS = [
  { id: "overzicht", label: "Overzicht" },
  { id: "bevestiging", label: "Bevestiging" },
  { id: "documenten", label: "Documenten" },
  { id: "notities", label: "Notities" },
  { id: "bedrijfsdata", label: "Bedrijfsdata" },
  { id: "snapshots", label: "Snapshots" },
  { id: "gegevens", label: "Gegevens" },
] as const;
export type Part = (typeof PARTS)[number]["id"];

// Een punt voor Te doen, zoals het onderdeel het aanmerkt: Evidence of het onderdeel
// beslist; het overzicht toont alleen. `link: false`: er is in het dossier geen handeling.
export type TodoPoint = {
  key: string; part: Part; what: string; mono: boolean; status: string; reason: string; link?: false;
};
// Wat een onderdeel doorgeeft. `failed`: het onderdeel kon niet laden, de punten zijn onbekend.
// `loading`: het onderdeel leest opnieuw; de doorgegeven stand is van de vorige lezing.
// `data` (Bedrijfsdata) en `years` (boekjaarkalender in Bevestiging) voeden Inrichten.
export type PartReport = {
  points: TodoPoint[]; failed?: boolean; loading?: boolean;
  usable?: { count: number; total: number; attention: number; note: string | null };
  data?: CompanyFacts; years?: YearFacts | "failed";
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

// Kerncijfers: deze begrippen, de twee laatste boekjaren van het snapshot.
const FIGURES = [
  ["netto_omzet", "Netto-omzet"],
  ["bedrijfsresultaat_ifrs", "Bedrijfsresultaat (IFRS)"],
  ["resultaat_voor_belasting", "Resultaat voor belasting"],
  ["nettowinst_gewone_aandeelhouders", "Nettowinst gewone aandeelhouders"],
  ["leasebetalingen", "Leasebetalingen"],
] as const;

const SOURCE_LABEL: Record<SnapshotValueInfo["sources"][number]["source"], string> = {
  esef: "ESEF", eodhd: "EODHD", document: "document",
};

type Period = NonNullable<SnapshotValueInfo["period"]>;

function samePeriod(a: Period | null, b: Period): boolean {
  return a !== null && a.kind === b.kind && a.label === b.label && a.start === b.start && a.end === b.end;
}

// De twee laatste boekjaren van het snapshot, nieuwste eerst. De volledigheidscontrole
// volgt de actuele kalender; een opgenomen waarde voor een boekjaar met hetzelfde label maar
// andere data (een historische keuze na een kalendercorrectie) geeft geen eigen kolom.
function lastYears(snapshot: SnapshotInfo): Period[] {
  const checked = snapshot.completeness.flatMap((item) => item.period?.kind === "boekjaar" ? [item.period] : []);
  const labels = new Set(checked.map((period) => period.label));
  const others = snapshot.values.flatMap((item) =>
    item.period?.kind === "boekjaar" && !labels.has(item.period.label) ? [item.period] : []);
  const years = new Map<string, Period>();
  for (const period of [...checked, ...others]) years.set(period.label, period);
  return [...years.values()].sort((a, b) => b.end.localeCompare(a.end)).slice(0, 2);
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
export function figure(value: SnapshotValueInfo): { text: string; unit: string } {
  const currency = value.currency ?? "";
  const whole = /^(-?\d*[1-9]\d*)000000(?:\.0*)?$/.exec(value.value)?.[1];
  if (whole !== undefined) return { text: groupDigits(whole), unit: `mln ${currency}`.trim() };
  const trimmed = value.value.replace(/^(-?\d+)\.(\d*?)0+$/, (_, int: string, fraction: string) =>
    fraction ? `${int}.${fraction}` : int);
  return { text: groupDigits(trimmed), unit: currency };
}

function origin(value: SnapshotValueInfo): string {
  if (value.origin === "keuze") return "keuze";
  const source = value.sources[0]?.source;
  return source ? SOURCE_LABEL[source] : value.origin;
}

function FigureCell({ snapshot, concept, year }: { snapshot: SnapshotInfo; concept: string; year: Period }) {
  const cell = cellFor(snapshot, concept, year);
  if (cell.value) {
    const { text, unit } = figure(cell.value);
    return <td className="num">{text}<span className="cell-sub">{unit} · {origin(cell.value)}</span></td>;
  }
  return <td className="num">—{cell.status && <span className="cell-sub"><Badge>{cell.status}</Badge></span>}</td>;
}

function KeyFigures({ state, onRetry }: { state: SnapshotState; onRetry: () => void }) {
  if (state.status === "loading") return <Loading>Kerncijfers laden…</Loading>;
  if (state.status === "none") return null; // dan staat Inrichten er
  if (state.status === "unknown") return <p className="muted">De snapshots zijn niet geladen; zie Snapshots.</p>;
  if (state.status === "error") {
    return <div role="alert"><p>{state.message}</p>
      <button type="button" onClick={onRetry}>Opnieuw proberen</button></div>;
  }
  const { snapshot } = state;
  const years = lastYears(snapshot);
  return <>
    <div className="table-box">
      <table className="table" aria-label="Kerncijfers">
        <caption className="muted">Snapshot peildatum {snapshot.reference_date}</caption>
        <thead><tr>
          <th scope="col">Begrip</th>
          {years.map((year) => <th key={year.label} scope="col" className="num">{year.label}</th>)}
        </tr></thead>
        <tbody>{FIGURES.map(([concept, name]) => (
          <tr key={concept}>
            <th scope="row">{name}</th>
            {years.map((year) => <FigureCell key={year.label} snapshot={snapshot} concept={concept} year={year} />)}
          </tr>
        ))}</tbody>
      </table>
    </div>
    <p className="table-hint">Veeg opzij voor de hele tabel.</p>
  </>;
}

function allPoints(reports: Reports): TodoPoint[] {
  return PARTS.flatMap((part) => reports[part.id]?.points ?? []).sort((a, b) =>
    PARTS.findIndex((part) => part.id === a.part) - PARTS.findIndex((part) => part.id === b.part));
}

const PHONE_LIMIT = 3;

function Todo({ reports }: { reports: Reports }) {
  const [all, setAll] = useState(false);
  const points = allPoints(reports);
  const failed = PARTS.filter((part) => reports[part.id]?.failed).map((part) => part.label);
  const note = reports.bevestiging?.usable?.note;
  return (
    <div className={all ? "todo all" : "todo"}>
      <h4>Te doen</h4>
      {points.length === 0 ? (
        <p>Niets vraagt nu een handeling.{note && <> {note}</>}</p>
      ) : <>
        <ul className="rows" aria-label="Punten">
          {points.map((point, index) => (
            <li key={point.key} className={index >= PHONE_LIMIT ? "todo-extra" : undefined}>
              <p>
                <span className="muted">{label(point.part)}</span>{" · "}
                <span className={point.mono ? "mono" : undefined}>{point.what}</span>
                <Badge>{point.status}</Badge>
              </p>
              <p className="muted">{point.reason}</p>
              {point.link !== false && <a href={`#${point.part}`} className="btn btn-sm">Naar {label(point.part)}</a>}
            </li>
          ))}
        </ul>
        {points.length > PHONE_LIMIT && (
          <button type="button" className="btn-sm more" aria-expanded={all} onClick={() => setAll((value) => !value)}>
            {all ? "minder tonen" : `alles tonen (${points.length})`}
          </button>
        )}
      </>}
      {failed.length > 0 && <p className="muted">Niet geladen: {failed.join(", ")}.</p>}
    </div>
  );
}

// Het overzicht voor de belegger: kerncijfers uit het laatste snapshot, of zolang er geen
// snapshot is het blok Inrichten, en wat er te doen is.
export function DossierOverview({ snapshot, onRetry, reports, onIdentity }: {
  snapshot: SnapshotState; onRetry: () => void; reports: Reports; onIdentity: () => void;
}) {
  return (
    <section aria-labelledby="overview-heading" className="card">
      <div className="card-h"><h3 id="overview-heading">Overzicht</h3></div>
      <div className="card-b overview">
        {snapshot.status === "none" ? <DossierSetup reports={reports} onIdentity={onIdentity} /> : <div>
          <h4>Kerncijfers</h4>
          <KeyFigures state={snapshot} onRetry={onRetry} />
        </div>}
        <div className="todo-col">
          <Todo reports={reports} />
        </div>
      </div>
    </section>
  );
}

function FigureTile({ snapshot, concept, name }: { snapshot: SnapshotState; concept: string; name: string }) {
  if (snapshot.status !== "ready") {
    return <div className="tile"><p className="tile-label">{name}</p><p className="tile-value">—</p>
      <p className="tile-sub">{snapshot.status === "none" ? "Nog geen snapshot" : " "}</p></div>;
  }
  const [year, previous] = lastYears(snapshot.snapshot);
  const shown = (period: Period | undefined): Cell =>
    period === undefined ? { value: null, status: null } : cellFor(snapshot.snapshot, concept, period);
  const now = shown(year);
  const before = shown(previous);
  const nowFigure = now.value ? figure(now.value) : null;
  const beforeFigure = before.value ? figure(before.value) : null;
  return (
    <div className="tile">
      <p className="tile-label">{name}{year && ` ${year.label}`}</p>
      <p className="tile-value mono">{nowFigure ? nowFigure.text : "—"}
        {nowFigure && <span className="tile-sub"> {nowFigure.unit}</span>}
        {!now.value && now.status && <> <Badge>{now.status}</Badge></>}</p>
      <p className="tile-sub">{previous ? <>{previous.label}: <span className="mono">{beforeFigure ? beforeFigure.text : "—"}</span>
        {beforeFigure && ` ${beforeFigure.unit}`}
        {!before.value && before.status && <> <Badge>{before.status}</Badge></>}</> : " "}</p>
    </div>
  );
}

// De tegels "In één oogopslag": dezelfde waarden als Kerncijfers, plus de stand van de
// gegevens en het aantal punten in Te doen.
export function DossierTiles({ snapshot, reports }: { snapshot: SnapshotState; reports: Reports }) {
  const points = allPoints(reports);
  const usable = reports.bevestiging?.usable;
  const kinds = PARTS.map((part) => [part.label, points.filter((point) => point.part === part.id).length] as const)
    .filter(([, count]) => count > 0).map(([name, count]) => `${name} ${count}`).join(" · ");
  const outcome = snapshot.status === "ready" ? snapshot.snapshot.outcome : null;
  return (
    <div role="group" aria-label="In één oogopslag" className="tiles">
      <FigureTile snapshot={snapshot} concept="netto_omzet" name="Netto-omzet" />
      <FigureTile snapshot={snapshot} concept="nettowinst_gewone_aandeelhouders" name="Nettowinst" />
      <div className="tile">
        <p className="tile-label">Gegevens</p>
        <p className="tile-value mono">{usable && usable.total > 0 ? `bruikbaar ${usable.count} / ${usable.total}` : "—"}</p>
        <p className="tile-sub">{usable?.total === 0 ? "Nog geen boekjaarkalender" : outcome === null
          ? (snapshot.status === "none" ? "Nog geen snapshot" : " ")
          : <>Laatste snapshot: {outcome === "volledig" ? outcome : <Badge>{outcome}</Badge>}</>}</p>
      </div>
      <div className={points.length > 0 ? "tile tile-warn" : "tile"}>
        <p className="tile-label">Te doen</p>
        <p className="tile-value mono">{points.length}</p>
        <p className="tile-sub">{kinds || " "}</p>
      </div>
    </div>
  );
}

// Sectienavigatie met ankers; de actieve sectie volgt het scrollen.
export function SectionNav({ reports }: { reports: Reports }) {
  const [active, setActive] = useState<Part>("overzicht");
  const points = allPoints(reports);
  const nav = useRef<HTMLElement>(null);
  const clicked = useRef<Part | null>(null);
  useEffect(() => {
    const element = nav.current;
    if (!element) return;
    const root = document.documentElement;
    // Actief is het laatste onderdeel waarvan de bovenkant onder de vaste navigatie is
    // aangekomen; onderaan de pagina het aangeklikte onderdeel, of anders het laatste.
    const update = () => {
      const limit = element.getBoundingClientRect().bottom + 24;
      let current: Part = PARTS[0].id;
      for (const part of PARTS) {
        const top = document.getElementById(part.id)?.getBoundingClientRect().top;
        if (top !== undefined && top <= limit) current = part.id;
      }
      if (window.innerHeight + window.scrollY >= root.scrollHeight - 2) {
        current = clicked.current ?? PARTS.at(-1)?.id ?? current;
      }
      setActive(current);
    };
    // De hoogte van de vaste navigatie verschilt met de breedte (terugloop als pillen); de
    // ankers houden er via --section-nav-h rekening mee.
    const resize = new ResizeObserver(() => {
      root.style.setProperty("--section-nav-h", `${Math.ceil(element.getBoundingClientRect().height)}px`);
      update();
    });
    resize.observe(element);
    const scrolled = () => {
      if (window.innerHeight + window.scrollY < root.scrollHeight - 2) clicked.current = null;
      update();
    };
    window.addEventListener("scroll", scrolled, { passive: true });
    return () => {
      resize.disconnect();
      window.removeEventListener("scroll", scrolled);
      root.style.removeProperty("--section-nav-h");
    };
  }, []);
  return (
    <nav ref={nav} aria-label="Onderdelen van het dossier" className="section-nav">
      <ul>{PARTS.map((part) => {
        const count = points.filter((point) => point.part === part.id).length;
        return (
          <li key={part.id}>
            <a href={`#${part.id}`} aria-current={active === part.id ? "true" : undefined}
              onClick={() => { clicked.current = part.id; setActive(part.id); }}>
              {part.label}
              {count > 0 && <span className="nav-count">{count}<span className="visually-hidden"> openstaand</span></span>}
            </a>
          </li>
        );
      })}</ul>
    </nav>
  );
}
