"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";

import { reportingIdentity, source, withoutEsef, type Part as DataPart } from "@/components/company-data";
import type { Reports } from "@/components/dossier-overview";
import { IdentitySearch } from "@/components/reporting-identity";
import { Badge, SourceGate, formatDateTime, type Source } from "@/components/ui";
import type { Security } from "@/lib/api-client";

// Inrichten: een dossier brengen tot het eerste snapshot. De stand volgt uit wat de onderdelen
// al laden en doorgeven. Na het vaststellen start dezelfde import als in Bedrijfsdata.

// Eén onderdeel van de import dat in stap 2 telt, met de laatste fout uit de API.
export type SetupPart = {
  key: DataPart; name: string; state: "wacht" | "bezig" | "klaar" | "mislukt" | "overgeslagen"; error: string | null;
};
// Wat Bedrijfsdata doorgeeft over de import. `imported`:
// elk onderdeel heeft een geslaagde of mislukte poging en er loopt geen import ervan.
export type CompanyFacts = {
  keyMissing: boolean; imported: boolean; lastImport: string | null;
  parts: SetupPart[]; running: boolean; waitingForImport: boolean;
};
// De onderdelen waar een stap naartoe springt; het id is het anker.
const NAMES = { gegevens: "Gegevens", bedrijfsdata: "Bedrijfsdata", bevestiging: "Bevestiging", snapshots: "Snapshots" };
type Target = keyof typeof NAMES;

type Step = {
  title: string; done: boolean; doneText: ReactNode; nowText: string; target: Target;
  blocked?: string | null; incomplete?: boolean;
};

const EEA = new Set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE IS LI NO".split(" "));

export function identityDone(security: Security): boolean {
  return source(security, "eodhd") !== null && (reportingIdentity(security) !== null || withoutEsef(security));
}

function formatTime(value: string | null): string {
  return value ? formatDateTime(value) : "onbekend";
}

function identityText(security: Security, eea: boolean, onSearchInDetails: () => void): ReactNode {
  if (withoutEsef(security)) {
    const link = <a href="#gegevens" onClick={onSearchInDetails}>Toch zoeken in Gegevens</a>;
    return <>
      {eea ? <>
        <p>Zonder ESEF: ongebruikelijk voor een ISIN uit de EU.</p>
        <p className="muted">De jaarcijfers komen uit de fundamentals van EODHD, waar mogelijk aangevuld met SEC-feiten.</p>
      </> : <p className="muted">Zonder ESEF: AIMM gebruikt geen jaarverslagen uit het ESEF-register; ESEF geldt
        alleen voor noteringen in de EU en de EER. De jaarcijfers komen uit de fundamentals van EODHD,
        waar mogelijk aangevuld met SEC-feiten.</p>}
      {link}
    </>;
  }
  const identity = reportingIdentity(security);
  const listing = security.listings.find((item) => item.id === identity?.listingId);
  if (!identity || !listing) return "Rapportage-identiteit bevestigd";
  return <p className="muted">{identity.legalName && `${identity.legalName} · `}LEI{" "}
    <span className="mono">{identity.code}</span> · op <span className="mono">{listing.symbol}</span> {listing.exchange}</p>;
}

function steps(security: Security, data: CompanyFacts | undefined, usable: { count: number; total: number; attention: number },
  onSearchInDetails: () => void): Step[] {
  const n = usable.attention;
  const eea = EEA.has(security.isin?.slice(0, 2) ?? "");
  return [
    {
      title: "Rapportage-identiteit bevestigen", done: identityDone(security), target: "gegevens",
      doneText: identityText(security, eea, onSearchInDetails), nowText: "",
      incomplete: eea && withoutEsef(security),
      blocked: source(security, "eodhd") === null
        ? "De EODHD-identifier ontbreekt. Die is alleen bij het aanmaken van een aandeel vast te leggen." : null,
    },
    {
      title: "Bedrijfsdata importeren", done: data?.imported ?? false, target: "bedrijfsdata",
      doneText: <>Laatste import {formatTime(data?.lastImport ?? null)} · <a href="#bedrijfsdata">Naar Bedrijfsdata</a></>,
      // Zonder EODHD-sleutel blijft de import te starten: ESEF loopt, de datasets tellen als mislukt.
      nowText: "",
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
// (`security`), Bedrijfsdata en Bevestiging.
export function DossierSetup({ reports, security, state, autoStart, onIdentity, onSearchInDetails, onImport, onLocked }: {
  reports: Reports; security: Security; state: Source["state"]; autoStart: (() => void) | null;
  onIdentity: (security: Security) => void; onSearchInDetails: () => void;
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
  // Stap 1 steunt alleen op het aandeel. Een herlezing van Bevestiging of Bedrijfsdata
  // mag het zoeken of kiezen in die stap niet afbreken.
  const firstStep = state === "ready" && !identityDone(security);
  const shown = firstStep || sources.every((source) => source.state === "ready");
  const all = steps(security, data?.data, confirmation?.usable ?? { count: 0, total: 0, attention: 0 }, onSearchInDetails);
  const current = all.findIndex((step) => !step.done);
  // Na bevestigen in stap 1 gaat de focus naar de kop van stap 2, zodra die er staat.
  const focus = useRef(false);
  const [choice, setChoice] = useState(false);
  useEffect(() => {
    const heading = document.getElementById("setup-step-2");
    if (!focus.current || !heading || current < 1) return;
    heading.focus();
    focus.current = false;
  });
  const identity = <IdentitySearch security={security} setup={{ autoStart, choice, onChoice: () => setChoice(true) }} onLocked={onLocked}
    onSaved={(updated) => {
      focus.current = true;
      setChoice(false);
      onIdentity(updated);
    }} />;
  return (
    <section aria-labelledby="setup-heading" className="card">
      <div className="card-h"><h3 id="setup-heading">Inrichten</h3>
        {shown && <span className="muted">stap {current + 1} van {all.length}</span>}</div>
      {shown ? <SetupSteps all={all} current={current} facts={data?.data} security={security}
        identity={identity} choice={choice} onImport={onImport} />
        : <SourceGate card="Inrichten" sources={sources} loading="Inrichten laden…">{() => null}</SourceGate>}
    </section>
  );
}

// Stap 2 aan de beurt of tijdens de import: de voortgang per onderdeel, of de knop.
function ImportNow({ facts, onImport }: { facts: CompanyFacts; onImport: () => void }) {
  if (!facts.running) {
    return <>
      {facts.keyMissing && <p className="muted">De EODHD-sleutel ontbreekt in de API.</p>}
      <button type="button" className="btn-primary" onClick={onImport}>Bedrijfsdata importeren</button>
    </>;
  }
  return <ImportProgress parts={facts.parts} waitingForImport={facts.waitingForImport} />;
}

function ImportProgress({ parts, waitingForImport }: { parts: SetupPart[]; waitingForImport: boolean }) {
  const done = parts.filter((part) => part.state === "klaar").length;
  return <>
    <p role="status">{waitingForImport ? "Er loopt al een import. AIMM gaat verder zodra het importslot vrijkomt."
      : `AIMM haalt de bedrijfsdata op (${done} van ${parts.length} klaar).`}</p>
    <ul className="setup-progress" aria-label="Voortgang van de import">
      {parts.map((part) => <li key={part.key}><span>{part.name}</span>
        {part.state === "overgeslagen" ? <span className="muted">overgeslagen · {part.error}</span>
          : part.state === "wacht" ? <span className="muted">wacht</span> : <Badge>{part.state}</Badge>}</li>)}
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

function SetupSteps({ all, current, facts, security, identity, choice, onImport }: {
  all: Step[]; current: number; facts: CompanyFacts | undefined; security: Security; identity: ReactNode; choice: boolean;
  onImport: (parts?: readonly DataPart[]) => void;
}) {
  const incomplete = facts?.parts.some((part) => part.state === "mislukt");
  const listing = security.listings.find((item) => item.id === source(security, "eodhd")?.listingId);
  const importSources = <>
    {listing && <p className="muted">Koersen, dividenden, splitsingen en fundamentals komen van EODHD, voor de
      notering <span className="mono">{listing.symbol}</span> {listing.exchange}.</p>}
    {!withoutEsef(security) && <p className="muted">Jaarverslagen komen uit het ESEF-register, voor de onderneming
      uit stap 1.</p>}
  </>;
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
          text = index === 0 ? null : step.doneText;
          badge = step.incomplete || (index === 1 && incomplete) ? "onvolledig" : "klaar";
          if (index === 0) body = step.doneText;
          if (index === 1 && facts) body = <>
            {facts.parts.filter((part) => part.state === "overgeslagen").map((part) =>
              <p className="muted" key={part.key}>{part.name} overgeslagen · {part.error}</p>)}
            {incomplete && <ImportFailures parts={facts.parts} onImport={onImport} />}
          </>;
        } else if (blocked) {
          text = blocked;
          badge = "geblokkeerd";
        } else if (now && index === 0) {
          text = null;
          body = identity;
          badge = choice ? "keuze nodig" : "nu";
        } else if (now && index === 1 && facts) {
          text = null;
          body = <>{importSources}<ImportNow facts={facts} onImport={() => onImport()} /></>;
          badge = facts.running ? "bezig" : "nu";
        } else if (now) {
          text = step.nowText;
          badge = "nu";
          primary = <a href={`#${step.target}`} className="btn btn-primary">Naar {NAMES[step.target]}</a>;
        } else if (index === all.length - 1 && current === all.length - 2) {
          // Een snapshot mag onvolledig zijn: Waarden bevestigen blokkeert Snapshot maken niet.
          text = "Kan al: een snapshot mag onvolledig zijn.";
          link = <a href={`#${step.target}`}>Naar {NAMES[step.target]}</a>;
        } else if (index === 1 && current === 0) {
          text = "Start vanzelf na stap 1.";
          body = importSources;
        } else text = `Wacht op stap ${index}.`;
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
