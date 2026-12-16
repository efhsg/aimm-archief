"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";

import { esefNotApplicable, reportingIdentity, source, withoutEsef, type Part as DataPart } from "@/components/company-data";
import { conceptName, type Reports } from "@/components/dossier-overview";
import { FirstAnalysisNorms } from "@/components/decision-profile";
import { HorizonChoice } from "@/components/security-analyses";
import { IdentitySearch } from "@/components/reporting-identity";
import { Badge, SetupTask, SourceGate, formatAmount, formatDate, formatDateTime, formatPercent, formatQuarter, type Source } from "@/components/ui";
import { errorMessage, isUnauthorized, makeSnapshot, startFirstAnalysis, type Confirmation, type Horizon, type Security } from "@/lib/api-client";

// Inrichten: van een nieuw dossier naar de eerste analyse. De stand volgt uit wat de onderdelen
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

const purpose: Record<DataPart, string> = {
  eod: "voor de actuele koers en het koersverloop", div: "voor het dividendrendement",
  splits: "voor vergelijkbare koersen en aandelenstanden", fundamentals: "voor de jaar- en kwartaalcijfers",
  sec: "voor aanvullende Amerikaanse jaarcijfers", esef: "voor de Europese jaarcijfers",
  markt: "voor de rente, risicopremie, sectorbèta en belasting",
};

function skipped(part: SetupPart) {
  const reason = part.error?.replace(/geen CIK/i, "geen Amerikaanse registratie");
  return `${part.name} overgeslagen · ${reason || "niet van toepassing"}`;
}

function SetupProgress({ facts }: { facts: CompanyFacts }) {
  const done = facts.parts.filter((part) => part.state === "klaar");
  return <>
    <ul className="setup-progress" aria-label="Voortgang van de import">
      {facts.waitingForImport && <li>Er loopt al een import. AIMM gaat verder zodra het importslot vrijkomt.</li>}
      {facts.parts.filter((part) => part.state === "bezig").map((part) =>
        <li key={part.key}><span>{part.name} {purpose[part.key]}</span><Badge>bezig</Badge></li>)}
      {!!done.length && <li>{done.length} {done.length === 1 ? "onderdeel" : "onderdelen"} klaar · {done.map((part) => part.name).join(", ")}</li>}
      {facts.parts.filter((part) => part.state === "mislukt").map((part) =>
        <li key={part.key}>{part.name} mislukt · {part.error}</li>)}
      {facts.parts.filter((part) => part.state === "overgeslagen").map((part) =>
        <li key={part.key}>{skipped(part)}</li>)}
    </ul>
  </>;
}

const labels = { risicovrije_rente: "Rente", erp: "Risicopremie", ongeleverde_sectorbeta: "Bèta sector" };
const name = (key: string) => key === "wisselkoers" ? "Wisselkoers" : conceptName(key) ?? key;
const risk = "Je kunt verder. De kans is groot dat AIMM dan geen oordeel geeft.";

function Basis({ confirmation }: { confirmation: Confirmation }) {
  const day = confirmation.latest_quarter;
  const missing = new Set(confirmation.missing_required.map((item) => item.concept));
  const tradeDate = confirmation.missing_required.find((item) => item.concept === "wisselkoers")?.on_date;
  return <>
    <div className="title-line"><h4>Nu opgeslagen</h4><a href="#bedrijfsdata">Bekijken</a></div>
    <p>Bij de start kan AIMM verlopen gegevens bijwerken. Het snapshot en de analyse tonen de gebruikte gegevens.</p>
    <dl className="setup-basis">
      <div><dt>Laatste cijfers</dt><dd>{day ? <>
        <strong className="mono">{formatQuarter(day)}</strong>
        <span>{formatDate(day)} · {confirmation.quarter_source ?? "bron ontbreekt"}</span>
      </> : "ontbreekt"}</dd></div>
      {Object.entries(labels).map(([key, label]) => {
        const value = confirmation.market.find((item) => item.concept === key);
        return <div key={key}><dt>{label}</dt><dd>{value ? <>
          <strong className="mono">{key === "ongeleverde_sectorbeta" ? formatAmount(value.value, 2, 20)
            : formatPercent(value.value, 2, 20)}</strong>
          <span>{formatDate(value.on_date)} · {value.source}</span>
        </> : "ontbreekt"}</dd></div>;
      })}
    </dl>
    {confirmation.market.filter((item) => item.warning).map((item) =>
      <p key={item.concept}><Badge tone="warn">verouderd</Badge> {name(item.concept)} · {item.warning}</p>)}
    {tradeDate && <p>Zonder wisselkoers voor de handelsdag {formatDate(tradeDate)} kan AIMM geen prijsoordeel geven.</p>}
    {missing.size > 0 && <p>Verplichte gegevens ontbreken · {[...missing].map(name).join(", ")}.</p>}
    {confirmation.model_scope_reason && <p><Badge tone="warn">buiten de modelvorm</Badge>{" "}
      AIMM kan dit bedrijf niet betrouwbaar waarderen. {confirmation.model_scope_reason}</p>}
  </>;
}

type Import = (parts?: readonly DataPart[]) => void;
const titles = ["Onderneming herkennen", "Bedrijfsdata importeren", "Eerste analyse opstellen"];

export function DossierSetup({ reports, security, state, autoStart, onIdentity, onImport, onLocked, onSearchInDetails, onSnapshot }: {
  reports: Reports; security: Security; state: Source["state"]; autoStart: (() => void) | null;
  onIdentity: (security: Security) => void; onImport: Import; onLocked: () => void;
  onSearchInDetails: () => void; onSnapshot: (failure: string | null) => void;
}) {
  const data = reports.bedrijfsdata;
  const facts = data?.data;
  const confirmation = reports.bevestiging?.confirmation;
  const [recognizing, setRecognizing] = useState(Boolean(autoStart));
  const [proceed, setProceed] = useState(false);
  const [horizon, setHorizon] = useState<Horizon>(5);
  const [editing, setEditing] = useState(false);
  const [starting, setStarting] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const focus = useRef(0);
  const identity = reportingIdentity(security);
  const savedWithoutEsef = withoutEsef(security);
  const listing = security.listings.find((item) => item.id === source(security, "eodhd")?.listingId);
  const skipSearch = !security.esef_applicable && identity === null;
  const identified = (skipSearch || !!listing) && (identity !== null || savedWithoutEsef);
  const failures = facts?.parts.filter((part) => part.state === "mislukt") ?? [];
  const missing = confirmation?.missing_required ?? [];
  const incomplete = failures.length > 0 || missing.length > 0;
  if (facts?.running && proceed) setProceed(false);
  const current = !identified ? 0 : !facts?.imported || (incomplete && !proceed) ? 1 : 2;
  const busy = current === 0 ? recognizing : current === 1 ? facts?.running : starting;
  const sources: Source[] = [
    { name: "het aandeel", see: "Gegevens", state },
    { name: "Bedrijfsdata", see: "Bedrijfsdata", state: !facts ? (data?.failed ? "failed" : "loading")
      : data?.loading && !facts.running ? "loading" : "ready" },
    { name: "Bevestiging", see: "Bevestiging", state: !facts?.imported ? "ready" : reports.bevestiging?.failed
      ? "failed" : !confirmation || reports.bevestiging?.loading ? "loading" : "ready" },
  ];
  const shown = (state === "ready" && current === 0) || sources.every((source) => source.state === "ready");
  useEffect(() => {
    if (!focus.current || current + 1 < focus.current || !shown) return;
    document.getElementById(`setup-step-${current + 1}`)?.focus();
    focus.current = 0;
  });

  async function start() {
    if (starting || editing) return;
    setStarting(true);
    setFailure(null);
    const { signal } = new AbortController();
    let saved = false;
    try {
      const { snapshot } = await makeSnapshot(security.id, null, signal);
      saved = true;
      await startFirstAnalysis(security.id, horizon, signal, { snapshot_id: snapshot.id });
      onSnapshot(null);
    } catch (error) {
      if (isUnauthorized(error)) onLocked();
      if (saved) onSnapshot(errorMessage(error));
      else { setFailure(errorMessage(error)); setStarting(false); }
    }
  }

  function recovery() {
    const periods = new Map<string, string[]>();
    for (const item of missing) {
      const label = item.period_label ?? (item.on_date ? formatDate(item.on_date) : "boekjaar onbekend");
      const labels = periods.get(item.concept) ?? [];
      labels.push(label);
      periods.set(item.concept, labels);
    }
    return <>
      {failures.map((part, index) => <div key={part.key}>
        <p role="alert">{part.name} mislukt: {part.error}</p>
        <button type="button" className={index === 0 ? "btn-primary" : undefined}
          onClick={() => onImport([part.key])}>{part.name} opnieuw proberen</button>
      </div>)}
      {confirmation?.model_scope_reason && <p>AIMM kan dit bedrijf niet betrouwbaar waarderen. {confirmation.model_scope_reason}</p>}
      {missing.length > 0 && <>
        <p>Benodigde waarden ontbreken of zijn ongeldig.</p>
        <ul>{[...periods].map(([key, labels]) => <li key={key}>{name(key)} · {labels.join(", ")}</li>)}</ul>
        {periods.has("wisselkoers") && !failures.some((part) => part.key === "markt") &&
          <button type="button" className={failures.length ? undefined : "btn-primary"}
            onClick={() => onImport(["markt"])}>Marktgegevens opnieuw proberen</button>}
        <a href="#documenten">Naar Documenten</a>
      </>}
      <p>{risk}</p>
      <button type="button" onClick={() => { focus.current = 3; setProceed(true); }}>Toch verder</button>
    </>;
  }

  function analysis(view: Confirmation) {
    const limited = !!view.model_scope_reason;
    return <>
      <Basis confirmation={view} />
      {incomplete && <p>{risk}</p>}
      {view.stale && <div>
        <p><Badge tone="warn">verouderd</Badge> {view.stale.replace(/\d{4}-\d{2}-\d{2}/g, formatDate)}.
          Zonder actuele openingscijfers volgt geen oordeel.</p>
        <button type="button" disabled={editing || starting} className={limited ? undefined : "btn-primary"}
          onClick={() => onImport()}>Bedrijfsdata opnieuw importeren</button>
      </div>}
      <h4>Jouw keuze</h4>
      <div className="setup-choice">
        <HorizonChoice horizon={horizon} disabled={starting} onChange={setHorizon} />
        <div><strong>Koopnorm</strong>
          <FirstAnalysisNorms editing={editing} onEdit={setEditing} onLocked={onLocked} />
          <p>Bepaalt of het aandeel bij jou past, niet of het duur is.</p>
        </div>
      </div>
      {failure && <p role="alert">Snapshot maken mislukt: {failure}</p>}
      {starting && <p role="status">AIMM maakt het snapshot van vandaag en start daarop de eerste analyse.</p>}
      {editing && <p>Bewaar of annuleer eerst de nieuwe normen.</p>}
      <button type="button" className={limited || view.stale || editing ? undefined : "btn-primary"}
        disabled={editing || starting} onClick={start}>
        {starting ? "Bezig met opstellen…" : limited ? "Toch opstellen, met deze beperking" : failure ? "Opnieuw proberen" : "Eerste analyse opstellen"}
      </button>
    </>;
  }

  const esef = !savedWithoutEsef && (security.esef_applicable || identity !== null);
  const blocked = !listing && (skipSearch ? 1 : 0) === current;
  return <section aria-labelledby="setup-heading" className="card">
    <div className="card-h"><h3 id="setup-heading" tabIndex={-1}>Inrichten</h3>
      {shown && <span className="muted">stap {current + 1} van 3 · {busy && !blocked ? "AIMM is bezig" : "jij bent aan zet"}</span>}</div>
    {!shown ? <SourceGate card="Inrichten" sources={sources} loading="Inrichten laden…">{() => null}</SourceGate> :
      <ol aria-label="Inrichten" role="list" className="setup-steps">
        {titles.map((title, index) => {
          const now = index === current;
          const status = index < current ? "done" : now ? "now" : "later";
          const heading = (badge: string | null) => <p className="setup-title" id={`setup-step-${index + 1}`} tabIndex={-1}>
            <strong>{title}</strong>{badge && <Badge>{badge}</Badge>}</p>;
          let content: ReactNode;
          if (index === 1 && facts?.running) {
            content = <>{heading("bezig")}
              <SetupTask title={`AIMM importeert ${facts.parts.filter((part) => part.state === "klaar").length} van ${facts.parts.length} onderdelen`}
                busy startedAt={facts.startedAt}><SetupProgress facts={facts} /></SetupTask></>;
          } else if (now && blocked) {
            content = <>{heading("geblokkeerd")}<p>De EODHD-identifier ontbreekt. Die is alleen bij het aanmaken van een aandeel vast te leggen.</p></>;
          } else if (index === 0) {
            content = now ? <IdentitySearch security={security} setup={{ autoStart, heading, onBusy: setRecognizing }} onLocked={onLocked}
              onSaved={(updated) => { focus.current = 2; onIdentity(updated); }} />
              : <>{heading(savedWithoutEsef && security.esef_applicable ? "onvolledig" : "klaar")}
                <p className="muted">{identityText(security, onSearchInDetails)}</p></>;
          } else if (index > current) {
            content = <>{heading(null)}<p className="muted">{index === 1 ? <>Start vanzelf na stap 1 · EODHD{listing &&
              <> voor <span className="mono">{listing.symbol}</span> {listing.exchange}</>}{esef && " en het ESEF-register"}.</>
              : "Wacht op stap 2."}</p></>;
          } else if (index === 1 && facts?.imported) {
            content = <>{heading(incomplete ? "onvolledig" : "klaar")}
              <p className="muted">Laatste import {facts.lastImport ? formatDateTime(facts.lastImport) : "onbekend"} · <a href="#bedrijfsdata">Naar Bedrijfsdata</a>
                {facts.parts.filter((part) => part.state === "overgeslagen").map((part) =>
                  <span key={part.key}> · <span>{skipped(part)}</span></span>)}</p>
              {now && recovery()}</>;
          } else if (index === 1) {
            content = <>{heading("nu")}<p>Importeer de bedrijfsdata van EODHD{esef && " en het ESEF-register"} en de marktgegevens.</p>
              {facts?.keyMissing && <p>De EODHD-sleutel ontbreekt in de API.</p>}
              <button type="button" className="btn-primary" onClick={() => onImport()}>Bedrijfsdata importeren</button></>;
          } else content = <>{heading(starting ? "bezig" : "nu")}{confirmation && analysis(confirmation)}</>;
          return <li key={title} className={`setup-${status}`} aria-current={now ? "step" : undefined}>
            <span className="visually-hidden">Stap {index + 1}</span>
            <span className="step" aria-hidden="true">{status === "done" ? "✓" : index + 1}</span>
            <div className="setup-text">{content}</div>
          </li>;
        })}
      </ol>}
  </section>;
}
