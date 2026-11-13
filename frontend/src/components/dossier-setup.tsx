"use client";

import type { ReactNode } from "react";

import type { Reports, TodoPoint } from "@/components/dossier-overview";
import { Badge, Loading } from "@/components/ui";

// Inrichten: een dossier brengen tot het eerste snapshot. De stand volgt alleen uit wat
// de onderdelen al laden en doorgeven; dit blok doet geen eigen request.

// Wat Bedrijfsdata doorgeeft: de identifiers van vandaag en de stand van de import.
export type CompanyFacts = {
  eodhd: string | null; esef: boolean; keyMissing: boolean; imported: boolean; lastImport: string | null;
};
// Wat de boekjaarkalender doorgeeft: de bevestigde boekjaren en de voorstellen uit ESEF.
export type Year = { label: string; start: string; end: string };
export type YearFacts = { calendar: Year[]; proposals: Year[] };

// Alle boekjaren uit kalender en voorstellen, elk één keer, oudste eerst. Klaar is de
// kalender als er een boekjaar is en de twee nieuwste (of het enige) erin staan.
export function fiscalYears(facts: YearFacts): { years: (Year & { confirmed: boolean })[]; done: boolean } {
  const all = new Map<string, Year & { confirmed: boolean }>();
  for (const year of facts.proposals) all.set(`${year.start}|${year.end}`, { ...year, confirmed: false });
  for (const year of facts.calendar) all.set(`${year.start}|${year.end}`, { ...year, confirmed: true });
  const years = [...all.values()].sort((a, b) => a.end.localeCompare(b.end));
  return { years, done: years.length > 0 && years.slice(-2).every((year) => year.confirmed) };
}

// Het punt voor Te doen zolang de kalender niet klaar is en er voorstellen zijn.
export function calendarPoint(facts: YearFacts): TodoPoint | null {
  const n = facts.proposals.length;
  if (n === 0 || fiscalYears(facts).done) return null;
  return {
    key: "bevestiging|boekjaarkalender", part: "bevestiging", mono: false, what: "Boekjaarkalender",
    status: facts.calendar.length === 0 ? "ontbreekt" : "onvolledig",
    reason: n === 1 ? "1 boekjaar uit ESEF wacht op bevestiging." : `${n} boekjaren uit ESEF wachten op bevestiging.`,
  };
}

// De onderdelen waar een stap naartoe springt; het id is het anker.
const NAMES = { gegevens: "Gegevens", bedrijfsdata: "Bedrijfsdata", bevestiging: "Bevestiging", snapshots: "Snapshots" };
type Target = keyof typeof NAMES;

type Step = {
  title: string; done: boolean; doneText: ReactNode; nowText: string; target: Target;
  blocked?: string | null; blockedLink?: Target;
};

function formatTime(value: string | null): string {
  return value ? new Date(value).toLocaleString("nl-NL", { dateStyle: "medium", timeStyle: "short" }) : "onbekend";
}

function steps(data: CompanyFacts, years: YearFacts, usable: { count: number; total: number; attention: number }): Step[] {
  const calendar = fiscalYears(years);
  const confirmed = calendar.years.filter((year) => year.confirmed);
  const first = confirmed[0]?.label;
  const last = confirmed.at(-1)?.label;
  const n = usable.attention;
  return [
    {
      title: "Identiteit bevestigen", done: data.eodhd !== null && data.esef, target: "gegevens",
      doneText: <>EODHD <span className="mono">{data.eodhd}</span> · rapportage-identiteit bevestigd</>,
      nowText: "Zoek en bevestig de rapportage-identiteit. Zonder die identiteit is er geen ESEF-data.",
      blocked: data.eodhd === null
        ? "De EODHD-identifier ontbreekt. Die is alleen bij het aanmaken van een aandeel vast te leggen." : null,
    },
    {
      title: "Bedrijfsdata importeren", done: data.imported, target: "bedrijfsdata",
      doneText: `Laatste import ${formatTime(data.lastImport)}`,
      nowText: "Haal koersen, dividenden, fundamentals en ESEF-rapportages op.",
      blocked: data.keyMissing ? "De EODHD-sleutel ontbreekt in de API." : null,
    },
    {
      title: "Boekjaarkalender bevestigen", done: calendar.done, target: "bevestiging",
      doneText: first === last ? `Boekjaar ${first ?? ""} bevestigd` : `Boekjaren ${first ?? ""}–${last ?? ""} bevestigd`,
      nowText: "Bevestig de boekjaren uit ESEF. De labels zijn voorgevuld.",
      blocked: calendar.years.length === 0 ? "De ESEF-import levert geen bruikbare jaarperiode." : null,
      blockedLink: "bedrijfsdata",
    },
    {
      title: "Waarden bevestigen", done: n === 0, target: "bevestiging",
      doneText: usable.total > 0 ? `${usable.count} van ${usable.total} waarden tellen` : "Geen waarden te bevestigen.",
      nowText: n === 1 ? "1 waarde vraagt een keuze of een waarneming." : `${n} waarden vragen een keuze of een waarneming.`,
    },
    {
      title: "Snapshot maken", done: false, target: "snapshots", doneText: null,
      nowText: "Leg de bevestigde waarden vast. Daarna staan hier de kerncijfers.",
    },
  ];
}

// Het blok Inrichten in het overzicht, zolang er geen snapshot is.
export function DossierSetup({ reports, onIdentity }: { reports: Reports; onIdentity: () => void }) {
  const data = reports.bedrijfsdata;
  const confirmation = reports.bevestiging;
  const failed = (["bedrijfsdata", "bevestiging"] as const).filter((part) =>
    reports[part]?.failed || (part === "bevestiging" && confirmation?.years === "failed")).map((part) => NAMES[part]);
  const head = (step: number | null) => <div className="setup-h">
    <h4>Inrichten</h4>{step !== null && <span className="muted">stap {step} van 5</span>}
  </div>;
  if (failed.length > 0) {
    const names = failed.join(" en ");
    return <div className="setup">{head(null)}
      <p className="muted">De stand is onbekend: {names} {failed.length > 1 ? "zijn" : "is"} niet geladen; zie {names}.</p>
    </div>;
  }
  const years = confirmation?.years;
  if (!data?.data || data.loading || !confirmation?.usable || confirmation.loading || years === undefined || years === "failed") {
    return <div className="setup">{head(null)}<Loading>Inrichten laden…</Loading></div>;
  }
  const all = steps(data.data, years, confirmation.usable);
  const current = all.findIndex((step) => !step.done);
  return (
    <div className="setup">
      {head(current + 1)}
      <ol aria-label="Inrichten" className="setup-steps">
        {all.map((step, index) => {
          const now = index === current;
          const blocked = now ? step.blocked ?? null : null;
          // Een gewone link staat onder de tekst; de primaire knop staat rechts (op telefoon eronder).
          let text: ReactNode;
          let link: ReactNode = null;
          let primary: ReactNode = null;
          if (index < current) text = step.doneText;
          else if (blocked) {
            text = blocked;
            if (step.blockedLink) link = <a href={`#${step.blockedLink}`}>Naar {NAMES[step.blockedLink]}</a>;
          } else if (now) {
            text = step.nowText;
            primary = <a href={`#${step.target}`} className="btn btn-primary"
              onClick={step.target === "gegevens" ? onIdentity : undefined}>Naar {NAMES[step.target]}</a>;
          } else if (index === 4 && current === 3) {
            // Een snapshot mag onvolledig zijn: stap 4 blokkeert stap 5 niet.
            text = "Kan al: een snapshot mag onvolledig zijn.";
            link = <a href={`#${step.target}`}>Naar {NAMES[step.target]}</a>;
          } else text = `Wacht op stap ${index}.`;
          const state = index < current ? "done" : now ? "now" : "later";
          return (
            <li key={step.title} className={`setup-${state}`} aria-current={now ? "step" : undefined}>
              <span className="step" aria-hidden="true">{index + 1}</span>
              <div className="setup-text">
                <p className="setup-title"><strong>{step.title}</strong>
                  {index < current && <Badge>klaar</Badge>}
                  {now && <Badge>{blocked ? "geblokkeerd" : "nu"}</Badge>}</p>
                <p className="muted">{text}</p>
                {link}
              </div>
              {primary}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
