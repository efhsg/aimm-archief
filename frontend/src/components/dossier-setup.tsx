"use client";

import { useEffect, useRef, type ReactNode } from "react";

import { source, type Part as DataPart } from "@/components/company-data";
import type { Reports } from "@/components/dossier-overview";
import { IdentitySearch } from "@/components/reporting-identity";
import { Badge, SourceGate, formatDateTime, type Source } from "@/components/ui";
import type { Security } from "@/lib/api-client";

// Inrichten: een dossier brengen tot het eerste snapshot. De stand volgt uit wat de onderdelen
// al laden en doorgeven. Stap 1 toont het blok rapportage-identiteit zelf; dat zoekt alleen op
// een klik. Na bevestigen hier start dezelfde import als in Bedrijfsdata.

// Eén onderdeel van de import dat in stap 2 telt, met de laatste fout uit de API.
export type SetupPart = { key: DataPart; name: string; state: "wacht" | "bezig" | "klaar" | "mislukt"; error: string | null };
// Wat Bedrijfsdata doorgeeft: de identifiers van vandaag en de stand van de import. `imported`:
// elk onderdeel heeft een geslaagde of mislukte poging en er loopt geen import ervan.
export type CompanyFacts = {
  eodhd: string | null; esef: boolean; keyMissing: boolean; imported: boolean; lastImport: string | null;
  parts: SetupPart[]; running: boolean;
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

// Klaar-tekst van stap 1: juridische naam (als die in deze sessie bekend is), LEI en notering.
function identityText(security: Security, names: Record<string, string>): ReactNode {
  const identity = source(security, "esef");
  const listing = security.listings.find((item) => item.id === identity?.listingId);
  if (!identity || !listing) return "Rapportage-identiteit bevestigd";
  const name = names[identity.code];
  return <>{name && `${name} · `}LEI <span className="mono">{identity.code}</span> · op{" "}
    <span className="mono">{listing.symbol}</span> {listing.exchange}</>;
}

function steps(data: CompanyFacts, usable: { count: number; total: number; attention: number },
  identity: ReactNode): Step[] {
  const n = usable.attention;
  return [
    {
      title: "Rapportage-identiteit bevestigen", done: data.eodhd !== null && data.esef, target: "gegevens",
      doneText: identity, nowText: "",
      blocked: data.eodhd === null
        ? "De EODHD-identifier ontbreekt. Die is alleen bij het aanmaken van een aandeel vast te leggen." : null,
    },
    {
      title: "Bedrijfsdata importeren", done: data.imported, target: "bedrijfsdata",
      doneText: <>Laatste import {formatTime(data.lastImport)} · <a href="#bedrijfsdata">Naar Bedrijfsdata</a></>,
      // Zonder EODHD-sleutel blijft de import te starten: ESEF loopt, de datasets tellen als mislukt.
      nowText: "Haal koersen, dividenden, fundamentals en ESEF-rapportages op.",
    },
    {
      // Klaar pas als er een waarde telt en geen waarde om aandacht vraagt; zonder waarden, of
      // met waarden waarvan er geen telt, blijft Waarden bevestigen de volgende stap.
      title: "Waarden bevestigen", done: n === 0 && usable.count > 0, target: "bevestiging",
      doneText: `${usable.count} van ${usable.total} waarden tellen`,
      nowText: usable.total === 0 ? "Geen waarden te bevestigen."
        : n === 0 ? `Nog geen waarde telt: ${usable.count} van ${usable.total}. Bekijk in Bevestiging wat ontbreekt.`
        : n === 1 ? "1 waarde vraagt een keuze of een waarneming." : `${n} waarden vragen een keuze of een waarneming.`,
    },
    {
      title: "Snapshot maken", done: false, target: "snapshots", doneText: null,
      nowText: "Leg de bevestigde waarden vast. Daarna staan hier de kerncijfers.",
    },
  ];
}

// Het blok Inrichten in het overzicht, zolang er geen snapshot is. Bronnen: het aandeel
// (`security`), Bedrijfsdata en Bevestiging. `onIdentity`: na bevestigen in stap 1, met de
// juridische naam; `onImport` start de import van Bedrijfsdata voor de genoemde onderdelen.
export function DossierSetup({ reports, security, state, names, onIdentity, onImport, onLocked }: {
  reports: Reports; security: Security; state: Source["state"]; names: Record<string, string>;
  onIdentity: (security: Security, lei: string, legalName: string) => void;
  onImport: (parts?: readonly DataPart[]) => void; onLocked: () => void;
}) {
  const data = reports.bedrijfsdata;
  const confirmation = reports.bevestiging;
  // Tijdens de import lezen Bedrijfsdata en Bevestiging steeds opnieuw; stap 3 is dan nog niet
  // aan de beurt, dus de vorige stand en de uitkomsten van deze sessie volstaan en de voortgang
  // blijft in beeld. Mislukt het herlezen na een import, dan geeft Bedrijfsdata de bekende
  // uitkomsten toch door.
  const running = data?.data?.running === true;
  const sources: Source[] = [
    { name: "het aandeel", see: "Gegevens", state },
    { name: NAMES.bedrijfsdata, see: NAMES.bedrijfsdata,
      state: !data?.data ? (data?.failed ? "failed" : "loading") : data.loading && !running ? "loading" : "ready" },
    { name: NAMES.bevestiging, see: NAMES.bevestiging,
      state: confirmation?.failed ? "failed"
        : !confirmation?.usable || (confirmation.loading && !running) ? "loading" : "ready" },
  ];
  const ready = data?.data && confirmation?.usable
    ? steps(data.data, confirmation.usable, identityText(security, names)) : null;
  const current = ready ? ready.findIndex((step) => !step.done) : -1;
  const shown = sources.every((source) => source.state === "ready") && ready !== null;
  // Na bevestigen in stap 1 gaat de focus naar de kop van stap 2, zodra die er staat.
  const focus = useRef(false);
  useEffect(() => {
    const heading = document.getElementById("setup-step-2");
    if (!focus.current || !heading || current < 1) return;
    heading.focus();
    focus.current = false;
  });
  const identity = <IdentitySearch security={security} start="button" onLocked={onLocked}
    onSaved={(updated, _message, candidate) => {
      focus.current = true;
      onIdentity(updated, candidate.identifier.code, candidate.legal_name);
    }} />;
  return (
    <section aria-labelledby="setup-heading" className="card">
      <div className="card-h"><h3 id="setup-heading">Inrichten</h3>
        {shown && <span className="muted">stap {current + 1} van {ready.length}</span>}</div>
      <SourceGate card="Inrichten" sources={sources} loading="Inrichten laden…">
        {() => ready && data?.data && <SetupSteps all={ready} current={current} facts={data.data}
          identity={identity} onImport={onImport} />}
      </SourceGate>
    </section>
  );
}

// Stap 2 aan de beurt of tijdens de import: de voortgang per onderdeel, of de knop.
function ImportNow({ facts, onImport }: { facts: CompanyFacts; onImport: () => void }) {
  if (!facts.running) {
    return <>
      <p className="muted">Haal koersen, dividenden, fundamentals en ESEF-rapportages op.</p>
      {facts.keyMissing && <p className="muted">De EODHD-sleutel ontbreekt in de API.</p>}
      <button type="button" className="btn-primary" onClick={onImport}>Bedrijfsdata importeren</button>
    </>;
  }
  return <ImportProgress parts={facts.parts} />;
}

function ImportProgress({ parts }: { parts: SetupPart[] }) {
  const done = parts.filter((part) => part.state === "klaar").length;
  return <>
    <p role="status">AIMM haalt de bedrijfsdata op ({done} van {parts.length} klaar).</p>
    <ul className="setup-progress" aria-label="Voortgang van de import">
      {parts.map((part) => <li key={part.key}><span>{part.name}</span>
        {part.state === "wacht" ? <span className="muted">wacht</span> : <Badge>{part.state}</Badge>}</li>)}
    </ul>
  </>;
}

// Stap 2 klaar met een mislukt onderdeel: per onderdeel de fout en Opnieuw proberen.
function ImportFailures({ parts, onImport }: { parts: SetupPart[]; onImport: (parts: readonly DataPart[]) => void }) {
  return <>{parts.filter((part) => part.state === "mislukt").map((part) => <div key={part.key}>
    <p role="alert">{part.name} mislukt: {part.error}. De andere onderdelen zijn opgeslagen; je kunt verder
      zonder {part.name}.</p>
    <button type="button" onClick={() => onImport([part.key])}>{part.name} opnieuw proberen</button>
  </div>)}</>;
}

function SetupSteps({ all, current, facts, identity, onImport }: {
  all: Step[]; current: number; facts: CompanyFacts; identity: ReactNode;
  onImport: (parts?: readonly DataPart[]) => void;
}) {
  const incomplete = facts.parts.some((part) => part.state === "mislukt");
  return (
    <ol aria-label="Inrichten" className="setup-steps">
      {all.map((step, index) => {
        const now = index === current;
        const blocked = now ? step.blocked ?? null : null;
        // Een gewone link staat onder de tekst; de primaire knop staat rechts (op telefoon eronder).
        let text: ReactNode;
        let body: ReactNode = null;
        let link: ReactNode = null;
        let primary: ReactNode = null;
        let badge: string | null = null;
        if (index < current) {
          text = step.doneText;
          badge = index === 1 && incomplete ? "onvolledig" : "klaar";
          if (index === 1 && incomplete) body = <ImportFailures parts={facts.parts} onImport={onImport} />;
        } else if (blocked) {
          text = blocked;
          badge = "geblokkeerd";
        } else if (now && index === 0) {
          text = null;
          body = identity;
          badge = "nu";
        } else if (now && index === 1) {
          text = null;
          body = <ImportNow facts={facts} onImport={() => onImport()} />;
          badge = facts.running ? "bezig" : "nu";
        } else if (now) {
          text = step.nowText;
          badge = "nu";
          primary = <a href={`#${step.target}`} className="btn btn-primary">Naar {NAMES[step.target]}</a>;
        } else if (index === all.length - 1 && current === all.length - 2) {
          // Een snapshot mag onvolledig zijn: Waarden bevestigen blokkeert Snapshot maken niet.
          text = "Kan al: een snapshot mag onvolledig zijn.";
          link = <a href={`#${step.target}`}>Naar {NAMES[step.target]}</a>;
        } else text = index === 1 && current === 0 ? "Start vanzelf na stap 1." : `Wacht op stap ${index}.`;
        const state = index < current ? "done" : now ? "now" : "later";
        return (
          <li key={step.title} className={`setup-${state}`} aria-current={now ? "step" : undefined}>
            <span className="step" aria-hidden="true">{index + 1}</span>
            <div className="setup-text">
              <p className="setup-title" id={`setup-step-${index + 1}`} tabIndex={-1}><strong>{step.title}</strong>
                {badge && <Badge>{badge}</Badge>}</p>
              {text !== null && <p className="muted">{text}</p>}
              {body}
              {link}
            </div>
            {primary}
          </li>
        );
      })}
    </ol>
  );
}
