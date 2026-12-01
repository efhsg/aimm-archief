"use client";

import type { ReactNode } from "react";

import type { Reports } from "@/components/dossier-overview";
import { Badge, SourceGate, formatDateTime, type Source } from "@/components/ui";

// Inrichten: een dossier brengen tot het eerste snapshot. De stand volgt alleen uit wat
// de onderdelen al laden en doorgeven; dit blok doet geen eigen request.

// Wat Bedrijfsdata doorgeeft: de identifiers van vandaag en de stand van de import.
export type CompanyFacts = {
  eodhd: string | null; esef: boolean; keyMissing: boolean; imported: boolean; lastImport: string | null;
};
// De onderdelen waar een stap naartoe springt; het id is het anker.
const NAMES = { gegevens: "Gegevens", bedrijfsdata: "Bedrijfsdata", bevestiging: "Bevestiging", snapshots: "Snapshots" };
type Target = keyof typeof NAMES;

type Step = {
  title: string; done: boolean; doneText: ReactNode; nowText: string; target: Target;
  blocked?: string | null;
};

function formatTime(value: string | null): string {
  return value ? formatDateTime(value) : "onbekend";
}

function steps(data: CompanyFacts, usable: { count: number; total: number; attention: number }): Step[] {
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

// Het blok Inrichten in het overzicht, zolang er geen snapshot is. Bronnen: het aandeel
// (`security`), Bedrijfsdata en Bevestiging.
export function DossierSetup({ reports, security, onIdentity }: {
  reports: Reports; security: Source["state"]; onIdentity: () => void;
}) {
  const data = reports.bedrijfsdata;
  const confirmation = reports.bevestiging;
  const sources: Source[] = [
    { name: "het aandeel", see: "Gegevens", state: security },
    { name: NAMES.bedrijfsdata, see: NAMES.bedrijfsdata,
      state: data?.failed ? "failed" : !data?.data || data.loading ? "loading" : "ready" },
    { name: NAMES.bevestiging, see: NAMES.bevestiging,
      state: confirmation?.failed ? "failed"
        : !confirmation?.usable || confirmation.loading ? "loading" : "ready" },
  ];
  const ready = data?.data && confirmation?.usable ? steps(data.data, confirmation.usable) : null;
  const current = ready ? ready.findIndex((step) => !step.done) : -1;
  const shown = sources.every((source) => source.state === "ready") && ready !== null;
  return (
    <section aria-labelledby="setup-heading" className="card">
      <div className="card-h"><h3 id="setup-heading">Inrichten</h3>
        {shown && <span className="muted">stap {current + 1} van {ready.length}</span>}</div>
      <SourceGate card="Inrichten" sources={sources} loading="Inrichten laden…">
        {() => ready && <SetupSteps all={ready} current={current} onIdentity={onIdentity} />}
      </SourceGate>
    </section>
  );
}

function SetupSteps({ all, current, onIdentity }: { all: Step[]; current: number; onIdentity: () => void }) {
  return (
    <ol aria-label="Inrichten" className="setup-steps">
      {all.map((step, index) => {
        const now = index === current;
        const blocked = now ? step.blocked ?? null : null;
        // Een gewone link staat onder de tekst; de primaire knop staat rechts (op telefoon eronder).
        let text: ReactNode;
        let link: ReactNode = null;
        let primary: ReactNode = null;
        if (index < current) text = step.doneText;
        else if (blocked) text = blocked;
        else if (now) {
          text = step.nowText;
          primary = <a href={`#${step.target}`} className="btn btn-primary"
            onClick={step.target === "gegevens" ? onIdentity : undefined}>Naar {NAMES[step.target]}</a>;
        } else if (index === all.length - 1 && current === all.length - 2) {
          // Een snapshot mag onvolledig zijn: Waarden bevestigen blokkeert Snapshot maken niet.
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
  );
}
