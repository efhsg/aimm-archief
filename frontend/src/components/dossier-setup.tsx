"use client";

import { useEffect, useRef, type ReactNode } from "react";

import { esefNotApplicable, reportingIdentity, source, withoutEsef, type Part as DataPart } from "@/components/company-data";
import type { Reports } from "@/components/dossier-overview";
import { IdentitySearch } from "@/components/reporting-identity";
import { Badge, SetupTask, SourceGate, formatDateTime, type Source } from "@/components/ui";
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
  parts: SetupPart[]; running: boolean; waitingForImport: boolean; startedAt: string | null;
};
// De onderdelen waar een stap naartoe springt; het id is het anker.
const NAMES = { gegevens: "Gegevens", bedrijfsdata: "Bedrijfsdata", bevestiging: "Bevestiging", snapshots: "Snapshots" };
type Target = keyof typeof NAMES;

type Step = {
  title: string; shortTitle: string; done: boolean; doneText: ReactNode; nowText: string; target: Target;
  blocked?: string | null; incomplete?: boolean;
};

function identityText(security: Security, onSearchInDetails: () => void): ReactNode {
  if (withoutEsef(security)) {
    const link = <a href="#gegevens" onClick={onSearchInDetails}>Toch zoeken in Gegevens</a>;
    return <>
      {esefNotApplicable(security) ? <>Zonder ESEF: ESEF geldt alleen voor de EU en de EER.
        De jaarcijfers komen uit de fundamentals van EODHD,
        waar mogelijk aangevuld met SEC-feiten.</> : <>Zonder ESEF: ongebruikelijk voor een ISIN uit de EU. De jaarcijfers
        komen uit de fundamentals van EODHD, waar mogelijk aangevuld met SEC-feiten.</>}
      {" "}{link}
    </>;
  }
  const identity = reportingIdentity(security);
  if (!identity) return "Rapportage-identiteit bevestigd";
  return <>{identity.legalName && `${identity.legalName} · `}LEI{" "}<span className="mono">{identity.code}</span></>;
}

export function setupSteps(security: Security, reports: Reports, onSearchInDetails: () => void): Step[] {
  const data = reports.bedrijfsdata?.data;
  const usable = reports.bevestiging?.usable ?? { count: 0, total: 0, attention: 0 };
  const n = usable.attention;
  const modelScope = reports.bevestiging?.modelScope ?? null;
  const identity = reportingIdentity(security);
  const savedWithoutEsef = withoutEsef(security);
  const skipSearch = !security.esef_applicable && identity === null;
  const eodhdBlock = source(security, "eodhd") === null
    ? "De EODHD-identifier ontbreekt. Die is alleen bij het aanmaken van een aandeel vast te leggen." : null;
  return [
    {
      title: "Rapportage-identiteit bevestigen", shortTitle: "Rapportage-identiteit",
      done: (skipSearch || eodhdBlock === null) && (identity !== null || savedWithoutEsef),
      target: "gegevens", doneText: identityText(security, onSearchInDetails), nowText: "",
      incomplete: savedWithoutEsef && security.esef_applicable,
      blocked: skipSearch ? null : eodhdBlock,
    },
    {
      title: "Bedrijfsdata importeren", shortTitle: "Bedrijfsdata", done: data?.imported ?? false, target: "bedrijfsdata",
      blocked: skipSearch ? eodhdBlock : null,
      doneText: <>Laatste import {data?.lastImport ? formatDateTime(data.lastImport) : "onbekend"} · <a href="#bedrijfsdata">Naar Bedrijfsdata</a></>,
      // Zonder EODHD-sleutel blijft de import te starten: ESEF loopt, de datasets tellen als mislukt.
      nowText: "",
    },
    {
      // Klaar pas als er een waarde telt en geen waarde om aandacht vraagt; zonder waarden, of
      // met waarden waarvan er geen telt, blijft Waarden bevestigen de volgende stap.
      title: "Waarden bevestigen", shortTitle: "Waarden bevestigen", done: n === 0 && usable.count > 0, target: "bevestiging",
      doneText: modelScope ? <>{usable.count} van {usable.total} waarden tellen · buiten de modelvorm
        <br />{modelScope}</> : `${usable.count} van ${usable.total} waarden tellen`,
      nowText: usable.total === 0 ? "Geen waarden te bevestigen."
        : n === 0 ? `Nog geen waarde telt: ${usable.count} van ${usable.total}. Bekijk in Bevestiging wat ontbreekt.`
        : n === 1 ? "1 benodigde waarde ontbreekt of is ongeldig." : `${n} benodigde waarden ontbreken of zijn ongeldig.`,
    },
    {
      title: "Snapshot maken", shortTitle: "Snapshot maken", done: false, target: "snapshots", doneText: null,
      nowText: "Leg de bevestigde waarden vast. Daarna staan hier de kerncijfers.",
    },
  ];
}

// Het blok Inrichten in het overzicht, zolang er geen snapshot is. Bronnen: het aandeel
// (`security`), Bedrijfsdata en Bevestiging.
export function DossierSetup({ reports, security, all, current, state, autoStart, onIdentity, onImport, onLocked }: {
  reports: Reports; security: Security; state: Source["state"]; autoStart: (() => void) | null;
  all: Step[]; current: number; onIdentity: (security: Security) => void;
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
      state: running ? "ready" : confirmation?.failed ? "failed"
        : !confirmation?.usable || confirmation.loading ? "loading" : "ready" },
  ];
  // Stap 1 steunt alleen op het aandeel. Een herlezing van Bevestiging of Bedrijfsdata
  // mag het zoeken of kiezen in die stap niet afbreken.
  const firstStep = state === "ready" && current === 0;
  const shown = firstStep || sources.every((source) => source.state === "ready");
  // Na bevestigen in stap 1 gaat de focus naar de kop van stap 2, zodra die er staat.
  const focus = useRef(false);
  useEffect(() => {
    const heading = document.getElementById("setup-step-2");
    if (!focus.current || !heading || current < 1) return;
    heading.focus();
    focus.current = false;
  });
  const identity = (heading: (badge: string) => ReactNode) =>
    <IdentitySearch security={security} setup={{ autoStart, heading }} onLocked={onLocked}
      onSaved={(updated) => {
        focus.current = true;
        onIdentity(updated);
      }} />;
  return (
    <section aria-labelledby="setup-heading" className="card">
      <div className="card-h"><h3 id="setup-heading" tabIndex={-1}>Inrichten</h3>
        {shown && <span className="muted">stap {current + 1} van {all.length} · {all[current]?.shortTitle}</span>}</div>
      {shown ? <SetupSteps all={all} current={current} facts={data?.data} security={security}
        identity={identity} onImport={onImport} />
        : <SourceGate card="Inrichten" sources={sources} loading="Inrichten laden…">{() => null}</SourceGate>}
    </section>
  );
}

// Stap 2 klaar met een mislukt onderdeel: per onderdeel de fout en Opnieuw proberen.
function ImportFailures({ parts, onImport }: { parts: SetupPart[]; onImport: (parts: readonly DataPart[]) => void }) {
  return <>{parts.filter((part) => part.state === "mislukt").map((part) => <div key={part.key}>
    <p role="alert">{part.name} mislukt: {part.error}. De andere onderdelen zijn opgeslagen; je kunt verder
      zonder {part.name}.</p>
    <button type="button" onClick={() => onImport([part.key])}>{part.name} opnieuw proberen</button>
  </div>)}</>;
}

export function ImportProgress({ facts }: { facts: CompanyFacts }) {
  return <>
    {facts.waitingForImport && <p>Er loopt al een import. AIMM gaat verder zodra het importslot vrijkomt.</p>}
    <ul className="setup-progress" aria-label="Voortgang van de import">
      {facts.parts.map((part) => <li key={part.key}><span>{part.name}</span>
        {part.state === "overgeslagen" || part.state === "wacht"
          ? <span className="muted">{part.state}{part.error && ` · ${part.error}`}</span>
          : <Badge>{part.state}</Badge>}</li>)}
    </ul>
  </>;
}

function SetupSteps({ all, current, facts, security, identity, onImport }: {
  all: Step[]; current: number; facts: CompanyFacts | undefined; security: Security;
  identity: (heading: (badge: string) => ReactNode) => ReactNode;
  onImport: (parts?: readonly DataPart[]) => void;
}) {
  const incomplete = facts?.parts.some((part) => part.state === "mislukt");
  const listing = security.listings.find((item) => item.id === source(security, "eodhd")?.listingId);
  const importEsef = !withoutEsef(security) && (security.esef_applicable || reportingIdentity(security) !== null);
  const importAfterIdentity = <>Start vanzelf na stap 1 · EODHD{listing && <> voor <span className="mono">{listing.symbol}</span> {listing.exchange}</>}
    {importEsef && " en het ESEF-register"}.</>;
  const importSources = <>
    {listing && <p className="muted">Koersen, dividenden, splitsingen en fundamentals komen van EODHD, voor de
      notering <span className="mono">{listing.symbol}</span> {listing.exchange}.</p>}
    {importEsef && <p className="muted">Jaarverslagen komen uit het ESEF-register, voor de onderneming
      uit stap 1.</p>}
  </>;
  return (
    <ol aria-label="Inrichten" role="list" className="setup-steps">
      {all.map((step, index) => {
        const now = index === current;
        const blocked = now ? step.blocked ?? null : null;
        // Een gewone link staat onder de tekst; de primaire knop staat rechts (op telefoon eronder).
        let text: ReactNode;
        let body: ReactNode = null;
        let link: ReactNode = null;
        let primary: ReactNode = null;
        let badge: string | null = null;
        const heading = (status: string | null) => <p className="setup-title" id={`setup-step-${index + 1}`} tabIndex={-1}>
          <strong>{step.title}</strong>{status && <Badge>{status}</Badge>}
        </p>;
        // Bedrijfsdata kan al importeren terwijl de rapportage-identiteit nog openstaat.
        if (step.target === "bedrijfsdata" && facts?.running) {
          text = now ? null : importAfterIdentity;
          badge = "bezig";
          body = <SetupTask title={`AIMM importeert ${facts.parts.filter((part) => part.state === "klaar").length} van ${facts.parts.length} onderdelen`}
            busy startedAt={facts.startedAt}><ImportProgress facts={facts} /></SetupTask>;
        } else if (index < current) {
          text = step.doneText;
          badge = step.incomplete || (index === 1 && incomplete) ? "onvolledig" : "klaar";
          if (index === 1 && facts) {
            text = <>{step.doneText}{facts.parts.filter((part) => part.state === "overgeslagen").map((part) =>
              <span key={part.key}> · <span>{part.name} overgeslagen · {part.error}</span></span>)}</>;
            if (incomplete) body = <ImportFailures parts={facts.parts} onImport={onImport} />;
          }
        } else if (blocked) {
          text = blocked;
          badge = "geblokkeerd";
        } else if (now && index === 0) {
          text = null;
          body = identity(heading);
        } else if (now && index === 1 && facts) {
          text = null;
          body = <>{importSources}
            {facts.keyMissing && <p className="muted">De EODHD-sleutel ontbreekt in de API.</p>}
            <button type="button" className="btn-primary" onClick={() => onImport()}>Bedrijfsdata importeren</button>
          </>;
          badge = "nu";
        } else if (now) {
          text = step.nowText;
          badge = "nu";
          primary = <a href={`#${step.target}`} className="btn btn-primary">Naar {NAMES[step.target]}</a>;
        } else if (index === all.length - 1 && current === all.length - 2) {
          // Een snapshot mag onvolledig zijn: Waarden bevestigen blokkeert Snapshot maken niet.
          text = "Kan al: een snapshot mag onvolledig zijn.";
          link = <a href={`#${step.target}`}>Naar {NAMES[step.target]}</a>;
        } else if (index === 1 && current === 0) {
          text = importAfterIdentity;
        } else text = `Wacht op stap ${index}.`;
        const state = index < current ? "done" : now ? "now" : "later";
        return (
          <li key={step.title} className={`setup-${state}`} aria-current={now ? "step" : undefined}>
            <span className="visually-hidden">Stap {index + 1}</span>
            <span className="step" aria-hidden="true">{state === "done" ? "✓" : index + 1}</span>
            <div className="setup-text">
              {(!now || index !== 0 || blocked) && heading(badge)}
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
