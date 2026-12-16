"use client";

import { useEffect, useEffectEvent, useRef, useState, type FormEvent, type ReactNode } from "react";

import { Badge, SetupTask, formatDate } from "@/components/ui";
import {
  ApiError, confirmReportingIdentity, errorMessage, establishReportingIdentity, isUnauthorized,
  markWithoutEsef, searchReportingIdentity,
  type IdentityCandidate, type ReportingIdentitySearch, type Security,
} from "@/lib/api-client";

type Search = { status: "idle" | "searching" | "establishing" } |
  { status: "error"; message: string; registerUnavailable?: boolean } |
  { status: "results"; result: ReportingIdentitySearch; round: number };

type Saved = (security: Security, message: string) => void;
type SetupSearch = {
  autoStart: (() => void) | null;
  heading: (badge: string) => ReactNode;
  onBusy: (busy: boolean) => void;
};

const regions = new Intl.DisplayNames("nl", { type: "region" });

// De landnaam bij een landcode; een onbekende of lege code blijft de code of "onbekend".
function countryName(code: string): string {
  if (!code) return "onbekend";
  try {
    return regions.of(code.toUpperCase()) ?? code;
  } catch {
    return code;
  }
}

// Rapportage-identiteit op de dossierpagina: zoeken bij de rapportagebron slaat niets op;
// pas bevestigen zet de identifier op de doelnotering. Rangschikking, voorselectie en
// meldingen komen van de API.
export function ReportingIdentity({ security, onSaved, onLocked, open = false }: {
  open?: boolean;
  security: Security;
  onSaved: (security: Security) => void;
  onLocked: () => void;
}) {
  const [saved, setSaved] = useState<string | null>(null);
  const [names, setNames] = useState<Record<string, string>>({});
  const identities = security.listings.flatMap((listing) => listing.provider_identifiers
    .filter((identifier) => identifier.provider === "esef").map((identifier) => ({ identifier, listing })));
  const confirmed = identities.length > 0;
  return <section aria-label="Rapportage-identiteit" className="card">
    <div className="card-h"><h3>Rapportage-identiteit</h3>
      {confirmed && <Badge>rapportage-identiteit bevestigd</Badge>}</div>
    <div className="card-b">
    {identities.map(({ identifier, listing }) => <dl key={identifier.id} className="detail">
      <dt>LEI</dt><dd className="mono">{identifier.code}</dd>
      <dt>Juridische naam</dt><dd>{identifier.legal_name ?? names[identifier.code] ??
        "Niet opgeslagen; zichtbaar na opnieuw zoeken"}</dd>
      <dt>Geldig vanaf</dt><dd>{formatDate(identifier.valid_from)}
        {identifier.valid_until && ` tot en met ${formatDate(identifier.valid_until)}`}</dd>
      <dt>Gekoppeld aan</dt><dd className="mono">{listing.symbol} {listing.exchange}</dd>
    </dl>)}
    <IdentitySearch security={security} open={open} label={confirmed ? "Opnieuw zoeken" : "Rapportage-identiteit zoeken"}
      onLocked={onLocked} onSearch={() => setSaved(null)}
      onResults={(result) => setNames((old) => ({ ...old, ...Object.fromEntries(result.candidates
        .filter((candidate) => candidate.legal_name).map((candidate) => [candidate.identifier.code, candidate.legal_name])) }))}
      onSaved={(updated, message) => { setSaved(message); onSaved(updated); }} />
    {saved && <p role="status">{saved}</p>}
    </div>
  </section>;
}

// Gegevens biedt zoeken op naam. Inrichten begint met vaststellen en deelt daarna de keuzetabel.
export function IdentitySearch({ security, setup, open = false, label = "", onSaved, onLocked, onSearch, onResults }: {
  security: Security; setup?: SetupSearch; open?: boolean; label?: string;
  onSaved: Saved; onLocked: () => void; onSearch?: () => void; onResults?: (result: ReportingIdentitySearch) => void;
}) {
  const [search, setSearch] = useState<Search>({ status: "idle" });
  const [showForm, setShowForm] = useState(false);
  const [choice, setChoice] = useState(false);
  const [savingWithoutEsef, setSavingWithoutEsef] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);

  async function find(raw: string) {
    if (pending.current) return;
    const query = raw.trim();
    onSearch?.();
    // Dezelfde grens als zoeken bij het aanmaken; zonder geldige term geen request.
    if (query.length < 2 || query.length > 100) {
      setSearch({ status: "error", message: "Gebruik een zoekterm van 2 tot en met 100 tekens." });
      return;
    }
    const controller = new AbortController();
    pending.current = controller;
    setSearch({ status: "searching" });
    try {
      const result = await searchReportingIdentity(security.id, query, controller.signal);
      if (controller.signal.aborted) return;
      setSearch({ status: "results", result, round: Date.now() });
      onResults?.(result);
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setSearch({ status: "error", message: errorMessage(error) });
    } finally {
      pending.current = null;
    }
  }

  async function establish() {
    if (pending.current || security.isin === null) return;
    const controller = new AbortController();
    pending.current = controller;
    setShowForm(false);
    setSearch({ status: "establishing" });
    try {
      const outcome = await establishReportingIdentity(security.id, controller.signal);
      if (controller.signal.aborted) return;
      if (outcome.status === "choice") {
        setChoice(true);
        setShowForm(true);
        setSearch({ status: "results", result: outcome.search, round: Date.now() });
      } else onSaved(outcome.security, "");
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else {
        const code = error instanceof ApiError ? error.status : undefined;
        const message = errorMessage(error);
        setSearch({ status: "error", message: code === 409 ? `Bevestigen mislukt: ${message}` : message,
          registerUnavailable: code === 503 });
        setShowForm(code === 422);
      }
    } finally {
      pending.current = null;
    }
  }

  const autoStart = useEffectEvent(() => {
    setup?.autoStart?.();
    void establish();
  });
  const onBusy = setup?.onBusy;
  useEffect(() => {
    onBusy?.(search.status === "establishing" || search.status === "searching" || savingWithoutEsef);
  }, [onBusy, search.status, savingWithoutEsef]);
  const shouldStart = Boolean(setup && (setup.autoStart || !security.esef_applicable));
  useEffect(() => {
    if (!shouldStart) return;
    const timer = window.setTimeout(() => autoStart(), 0);
    return () => window.clearTimeout(timer);
  }, [shouldStart]);

  async function withoutEsef() {
    if (pending.current) return;
    const controller = new AbortController();
    pending.current = controller;
    setSaveError(null);
    setSavingWithoutEsef(true);
    try {
      const updated = await markWithoutEsef(security.id, controller.signal);
      if (!controller.signal.aborted) onSaved(updated, "");
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setSaveError(`Bevestigen mislukt: ${errorMessage(error)}`);
    } finally {
      pending.current = null;
      if (!controller.signal.aborted) setSavingWithoutEsef(false);
    }
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (setup) setShowForm(true);
    void find(String(new FormData(event.currentTarget).get("q") ?? ""));
  }

  if (security.isin === null) return <>
    {setup?.heading("nu")}
    <p>Dit effect heeft geen ISIN; de rapportage-identiteit is niet te zoeken.</p>
  </>;
  const name = security.company_name.trim();
  const form = <form role="search" onSubmit={submit} className="form-row">
    <label className="stack">Naam van de onderneming
      <input name="q" type="search" maxLength={100} defaultValue={name.slice(0, 100)} /></label>
    <button type="submit" disabled={search.status === "searching" || savingWithoutEsef}>Zoeken</button>
  </form>;
  const alternative = setup && choice && <button type="button" className="link" disabled={savingWithoutEsef}
    onClick={() => void withoutEsef()}>Geen van deze: verder zonder ESEF</button>;
  const status = <>
    {search.status === "searching" && <p role="status">Zoeken bij de rapportagebron…</p>}
    {search.status === "error" && <p role="alert">{search.message}</p>}
    {savingWithoutEsef && <p role="status">Opslaan…</p>}
    {saveError && <p role="alert">{saveError}</p>}
  </>;
  const results = search.status === "results" && <Confirmation key={search.round} security={security}
    result={search.result} onLocked={onLocked} searchForm={setup ? form : null}
    setup={Boolean(setup)} alternative={alternative} savingAlternative={savingWithoutEsef}
    onSaved={(updated, message) => { setSearch({ status: "idle" }); onSaved(updated, message); }} />;
  if (!setup) {
    return <details open={open || undefined} className="identity-search">
      <summary>{label}</summary>
      {form}{status}{results}
    </details>;
  }
  if (!security.esef_applicable) return <>
    {setup.heading(search.status === "error" ? "mislukt" : "bezig")}
    {search.status !== "error" && <SetupTask busy title="AIMM herkent de onderneming">
      <p>Het Europese register geldt hier niet. De jaarcijfers komen van EODHD, waar mogelijk aangevuld met SEC-feiten.</p>
    </SetupTask>}
    {status}
    {search.status === "error" && <button type="button" className="btn-primary"
      onClick={() => void establish()}>Opnieuw proberen</button>}
  </>;
  if (search.status === "establishing") return <>
    {setup.heading("bezig")}
    <SetupTask title="AIMM zoekt in het ESEF-register" busy>
      <dl className="setup-details">
        <dt>Onderneming</dt><dd>{security.company_name}</dd>
        <dt>ISIN</dt><dd className="mono">{security.isin}</dd>
        <dt>Mogelijke uitkomsten</dt><dd>AIMM legt de LEI vast, jij kiest of AIMM gaat verder zonder ESEF.</dd>
      </dl>
    </SetupTask>
  </>;
  if (results) return <>
    {setup.heading("keuze nodig")}
    <SetupTask title="Jij kiest">{status}{results}</SetupTask>
  </>;
  const unavailable = search.status === "error" && search.registerUnavailable;
  return <>
    {setup.heading(search.status === "error" ? "mislukt" : search.status === "searching" ? "bezig" : "nu")}
    {search.status === "idle" && <p className="muted">AIMM legt dit zelf vast als naam en ISIN het antwoord geven; anders kies jij.</p>}
    {status}
    {unavailable && <p className="muted">Stap 2 wacht tot de rapportage-identiteit bevestigd is.</p>}
    {unavailable && <button type="button" className="btn-primary" onClick={() => void establish()}>Opnieuw proberen</button>}
    {(search.status === "idle" || (search.status === "error" && !unavailable && !showForm)) &&
      <button type="button" className="btn-primary" onClick={() => void establish()}>Zoeken bij het register</button>}
    {(showForm || search.status === "error") && form}
    {search.status === "error" && !unavailable && alternative}
  </>;
}

// Waarom het register deze kandidaat voorstelt: alleen de delen die waar zijn.
function reasons(candidate: IdentityCandidate, isin: string | null): ReactNode {
  const parts: ReactNode[] = [];
  if (candidate.isin_linked) parts.push(<>Gekoppeld aan ISIN <span className="mono">{isin}</span></>);
  if (candidate.has_reports) parts.push("rapportages aanwezig");
  if (candidate.active) parts.push("actieve registratie");
  return <>{parts.map((part, index) => <span key={index}>{index > 0 && " · "}{part}</span>)}
    {!candidate.active && <> <strong>Waarschuwing: geen actieve registratie</strong></>}</>;
}

function Confirmation({ security, result, searchForm, setup, alternative, savingAlternative, onSaved, onLocked }: {
  security: Security;
  result: ReportingIdentitySearch;
  searchForm: ReactNode;
  setup: boolean;
  alternative: ReactNode;
  savingAlternative: boolean;
  onSaved: Saved;
  onLocked: () => void;
}) {
  const [listingId, setListingId] = useState(result.preselected_listing_id ?? "");
  const [saving, setSaving] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const proposal = result.preselected_listing_id
    ? result.candidates.find((candidate) => candidate.identifier.code === result.preselected?.code) ?? null : null;
  // Het voorstel staat eerst; Andere kandidaat kiezen toont de tabel.
  const [table, setTable] = useState(setup || proposal === null);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  const shownListing = table ? listingId : result.preselected_listing_id ?? "";
  const target = result.listings.find((listing) => listing.listing_id === shownListing);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;
    const code = String(new FormData(event.currentTarget).get("candidate") ?? "");
    const candidate = result.candidates.find((item) => item.identifier.code === code);
    if (!candidate || !target) {
      setProblem("Kies een kandidaat en een notering.");
      return;
    }
    const controller = new AbortController();
    pending.current = controller;
    setSaving(true);
    setProblem(null);
    try {
      const updated = await confirmReportingIdentity(security.id,
        { listing_id: target.listing_id, ...candidate.identifier, legal_name: candidate.legal_name }, controller.signal);
      if (controller.signal.aborted) return;
      onSaved(updated, `Opgeslagen: ${candidate.identifier.provider} ${candidate.identifier.code} ` +
        `op ${target.symbol} · ${target.exchange}.`);
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setProblem(`Bevestigen mislukt: ${errorMessage(error)}`);
      setSaving(false);
    }
  }

  const existing = target?.existing_code && <p role="status">
    Deze notering heeft al een identifier van deze bron: <code>{target.existing_code}</code>.
    Bevestigen vervangt niets.</p>;
  const outcome = <>
    {saving && <p role="status">Opslaan…</p>}
    {problem && <p role="alert">{problem}</p>}
  </>;
  const n = result.candidates.length;
  return <div className="search-result">
    {result.notices.map((notice) => <p key={notice} role={setup ? undefined : "alert"}>{notice}</p>)}
    {!table && proposal && <form onSubmit={submit}><fieldset className="plain" disabled={saving}>
      <p>AIMM vond bij het register één onderneming die bij dit aandeel past.</p>
      <p className="muted">Hiermee kies je wiens jaarverslagen de cijfers leveren. Een verkeerde keuze geeft cijfers
        van een andere onderneming.</p>
      <input type="hidden" name="candidate" value={proposal.identifier.code} />
      <dl className="detail proposal">
        <dt>Juridische naam</dt><dd><strong>{proposal.legal_name || "Naam onbekend"}</strong></dd>
        <dt>LEI</dt><dd className="mono">{proposal.identifier.code}</dd>
        <dt>Land</dt><dd>{countryName(proposal.country)}</dd>
        <dt>Waarom deze</dt><dd>{reasons(proposal, security.isin)}</dd>
        <dt>Koppelen aan</dt><dd>{target && <><span className="mono">{target.symbol}</span> · {target.exchange}</>}</dd>
      </dl>
      {existing}
      <div className="form-row">
        <button type="submit" className="btn-primary" disabled={Boolean(target?.existing_code)}>Bevestigen</button>
        <button type="button" className="link" onClick={() => setTable(true)}>Andere kandidaat kiezen</button>
      </div>
      {outcome}
    </fieldset></form>}
    {table && <>
      {searchForm}
      {n === 0 && alternative}
      {n > 0 && <form onSubmit={submit}><fieldset disabled={saving || savingAlternative}>
        <legend>{n} {n === 1 ? "kandidaat" : "kandidaten"}. Kies de onderneming die de jaarverslagen van dit aandeel
          publiceert; een verkeerde keuze geeft cijfers van een andere onderneming.</legend>
        <div className="table-box">
        <table className="table table-fit identity-candidates">
          <thead><tr><th scope="col" className="pick">Kies</th><th scope="col">Onderneming</th>
            <th scope="col">Controle</th></tr></thead>
          <tbody>
            {result.candidates.map((candidate) => <tr key={candidate.identifier.code}>
              <td className="pick"><label><input type="radio" name="candidate" value={candidate.identifier.code}
                defaultChecked={candidate.identifier.code === result.preselected?.code}
                aria-label={`${candidate.identifier.code} kiezen`} /></label></td>
              <td>{candidate.legal_name || "Naam onbekend"}
                <span className="cell-sub">LEI <span className="mono">{candidate.identifier.code}</span> · {countryName(candidate.country)}</span></td>
              <td>{candidate.isin_linked ? "Gekoppeld aan de ISIN" : "Niet aan de ISIN gekoppeld"}
                <span className="cell-sub">{candidate.has_reports ? "Rapportages aanwezig" : "Geen rapportages"}</span>
                {!candidate.active && <strong className="cell-sub">Waarschuwing: geen actieve registratie</strong>}</td>
            </tr>)}
          </tbody>
        </table>
        </div>
        {result.listings.length > 1
          ? <label>Doelnotering<select value={listingId} onChange={(event) => setListingId(event.target.value)}>
            <option value="" disabled>Kies een notering</option>
            {result.listings.map((listing) => <option key={listing.listing_id} value={listing.listing_id}>
              {listing.symbol} · {listing.exchange}</option>)}
          </select></label>
          : target && <p>Doelnotering: {target.symbol} · {target.exchange}</p>}
        {existing}
        <div className="form-row primary-actions">
          <button type="submit" className="btn-primary" disabled={Boolean(target?.existing_code)}>Bevestigen</button>
          {alternative}
          {!setup && proposal && <button type="button" className="link" onClick={() => setTable(false)}>Terug naar het voorstel</button>}
        </div>
        {outcome}
      </fieldset></form>}
    </>}
  </div>;
}
