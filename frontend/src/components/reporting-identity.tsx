"use client";

import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";

import { Badge, formatDate } from "@/components/ui";
import {
  confirmReportingIdentity, errorMessage, isUnauthorized, searchReportingIdentity,
  type IdentityCandidate, type ReportingIdentitySearch, type Security,
} from "@/lib/api-client";

type Search = { status: "idle" } | { status: "searching" } | { status: "error"; message: string } |
  { status: "results"; result: ReportingIdentitySearch; round: number };

// Na bevestigen: het bijgewerkte aandeel, de statusregel en de bevestigde kandidaat.
type Saved = (security: Security, message: string, candidate: IdentityCandidate) => void;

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
  // De juridische naam per LEI uit de zoekresultaten van deze sessie: de API bewaart die naam
  // niet bij de bevestigde identifier, dus na bevestigen blijft hij hier zichtbaar.
  const [names, setNames] = useState<Record<string, string>>({});

  // De bevestigde identifiers met hun notering; de juridische naam komt uit een zoekresultaat.
  const identities = security.listings.flatMap((listing) => listing.provider_identifiers
    .filter((identifier) => identifier.provider === "esef").map((identifier) => ({ identifier, listing })));
  const confirmed = identities.length > 0;
  return <section aria-label="Rapportage-identiteit" className="card">
    <div className="card-h"><h3>Rapportage-identiteit</h3>
      {confirmed && <Badge>rapportage-identiteit bevestigd</Badge>}</div>
    <div className="card-b">
    {identities.map(({ identifier, listing }) => <dl key={identifier.id} className="detail">
      <dt>LEI</dt><dd className="mono">{identifier.code}</dd>
      <dt>Juridische naam</dt><dd>{names[identifier.code] ?? "Niet opgeslagen; zichtbaar na opnieuw zoeken"}</dd>
      <dt>Geldig vanaf</dt><dd>{formatDate(identifier.valid_from)}
        {identifier.valid_until && ` tot en met ${formatDate(identifier.valid_until)}`}</dd>
      <dt>Gekoppeld aan</dt><dd className="mono">{listing.symbol} {listing.exchange}</dd>
    </dl>)}
    <IdentitySearch security={security} start="form" open={open} label={confirmed ? "Opnieuw zoeken" : "Rapportage-identiteit zoeken"}
      onLocked={onLocked} onSearch={() => setSaved(null)}
      onResults={(result) => setNames((old) => ({ ...old, ...Object.fromEntries(result.candidates
        .filter((candidate) => candidate.legal_name).map((candidate) => [candidate.identifier.code, candidate.legal_name])) }))}
      onSaved={(updated, message) => { setSaved(message); onSaved(updated); }} />
    {saved && <p role="status">{saved}</p>}
    </div>
  </section>;
}

// Zoeken, voorstel, kandidaten en bevestigen: één blok voor Gegevens en Inrichten.
// `start="form"` (Gegevens): een uitklapbare zoekactie met zoekveld. `start="button"`
// (Inrichten): de knop Zoeken bij het register met de bedrijfsnaam als zoekterm; het
// zoekveld staat dan boven de kandidatentabel, of meteen in beeld als de bedrijfsnaam geen
// geldige zoekterm is. In Inrichten is alleen een kandidaat met ESEF-rapportages te bevestigen:
// zonder rapportages blijft het dossier op stap 1.
export function IdentitySearch({ security, start, open = false, label = "", onSaved, onLocked, onSearch, onResults }: {
  security: Security; start: "form" | "button"; open?: boolean; label?: string;
  onSaved: Saved; onLocked: () => void; onSearch?: () => void; onResults?: (result: ReportingIdentitySearch) => void;
}) {
  const [search, setSearch] = useState<Search>({ status: "idle" });
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);

  async function find(raw: string) {
    if (search.status === "searching") return;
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
    }
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void find(String(new FormData(event.currentTarget).get("q") ?? ""));
  }

  if (security.isin === null) return <p>Dit effect heeft geen ISIN; de rapportage-identiteit is niet te zoeken.</p>;
  const name = security.company_name.trim();
  // Dezelfde grens als in `find`: past de bedrijfsnaam niet, dan zoekt de belegger met het zoekveld.
  const nameUsable = name.length >= 2 && name.length <= 100;
  const searchForm = (label = "Zoeken", primary = false) => <form role="search" onSubmit={submit} className="form-row">
    <label className="stack">Naam van de onderneming
      <input name="q" type="search" maxLength={100} defaultValue={name.slice(0, 100)} /></label>
    <button type="submit" className={primary ? "btn-primary" : undefined}
      disabled={search.status === "searching"}>{label}</button>
  </form>;
  const form = searchForm();
  const status = <>
    {search.status === "searching" && <p role="status">Zoeken bij de rapportagebron…</p>}
    {search.status === "error" && <p role="alert">{search.message}</p>}
  </>;
  const results = search.status === "results" && <Confirmation key={search.round} security={security}
    result={search.result} onLocked={onLocked} searchForm={start === "button" ? form : null}
    reportsOnly={start === "button"}
    onSaved={(updated, message, candidate) => { setSearch({ status: "idle" }); onSaved(updated, message, candidate); }} />;
  if (start === "form") {
    return <details open={open || undefined} className="identity-search">
      <summary>{label}</summary>
      {form}{status}{results}
    </details>;
  }
  if (search.status === "results") return <>{status}{results}</>;
  return <>
    <p>Zoek bij het register welke onderneming de jaarverslagen van dit aandeel publiceert. Zoeken slaat niets op.</p>
    <p className="muted">AIMM zoekt met naam en ISIN en stelt een onderneming voor; jij bevestigt.</p>
    {nameUsable
      ? <button type="button" className="btn-primary" disabled={search.status === "searching"}
        onClick={() => void find(name)}>Zoeken bij het register</button>
      : searchForm("Zoeken bij het register", true)}
    {status}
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

function Confirmation({ security, result, searchForm, reportsOnly, onSaved, onLocked }: {
  security: Security;
  result: ReportingIdentitySearch;
  searchForm: ReactNode;
  reportsOnly: boolean;
  onSaved: Saved;
  onLocked: () => void;
}) {
  const [listingId, setListingId] = useState(result.preselected_listing_id ?? "");
  const [saving, setSaving] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  // `reportsOnly` (Inrichten): een kandidaat zonder ESEF-rapportages is niet te bevestigen.
  const selectable = (candidate: IdentityCandidate) => !reportsOnly || candidate.has_reports;
  const proposed = result.preselected_listing_id
    ? result.candidates.find((candidate) => candidate.identifier.code === result.preselected?.code) ?? null : null;
  const proposal = proposed && selectable(proposed) ? proposed : null;
  const choosable = result.candidates.some(selectable);
  // Het voorstel staat eerst; Andere kandidaat kiezen toont de tabel.
  const [table, setTable] = useState(proposal === null);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  const shownListing = table ? listingId : result.preselected_listing_id ?? "";
  const target = result.listings.find((listing) => listing.listing_id === shownListing);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;
    const code = String(new FormData(event.currentTarget).get("candidate") ?? "");
    const candidate = result.candidates.find((item) => item.identifier.code === code && selectable(item));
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
        { listing_id: target.listing_id, ...candidate.identifier }, controller.signal);
      if (controller.signal.aborted) return;
      onSaved(updated, `Opgeslagen: ${candidate.identifier.provider} ${candidate.identifier.code} ` +
        `op ${target.symbol} · ${target.exchange}.`, candidate);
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
    {result.notices.map((notice) => <p key={notice} role="alert">{notice}</p>)}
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
      {n > 0 && <form onSubmit={submit}><fieldset disabled={saving}>
        <legend>{n} {n === 1 ? "kandidaat" : "kandidaten"}. Kies de onderneming die de jaarverslagen van dit aandeel
          publiceert; een verkeerde keuze geeft cijfers van een andere onderneming.</legend>
        <div className="table-box">
        <table className="table table-fit identity-candidates">
          <thead><tr><th scope="col" className="pick">Kies</th><th scope="col">Onderneming</th>
            <th scope="col">Controle</th></tr></thead>
          <tbody>
            {result.candidates.map((candidate) => <tr key={candidate.identifier.code}>
              <td className="pick"><label><input type="radio" name="candidate" value={candidate.identifier.code}
                disabled={!selectable(candidate)}
                defaultChecked={selectable(candidate) && candidate.identifier.code === result.preselected?.code}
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
        {!choosable && <p>Geen kandidaat heeft ESEF-rapportages. Zonder rapportages blijft Inrichten op stap 1.</p>}
        <div className="form-row">
          {choosable && <button type="submit" className="btn-primary" disabled={Boolean(target?.existing_code)}>Bevestigen</button>}
          {proposal && <button type="button" className="link" onClick={() => setTable(false)}>Terug naar het voorstel</button>}
        </div>
        {outcome}
      </fieldset></form>}
    </>}
  </div>;
}
