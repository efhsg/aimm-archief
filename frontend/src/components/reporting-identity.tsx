"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";

import { Badge, formatDate } from "@/components/ui";
import {
  confirmReportingIdentity, errorMessage, isUnauthorized, searchReportingIdentity,
  type ReportingIdentitySearch, type Security,
} from "@/lib/api-client";

type Search = { status: "idle" } | { status: "searching" } | { status: "error"; message: string } |
  { status: "results"; result: ReportingIdentitySearch; round: number };

// Rapportage-identiteit op de dossierpagina: zoeken bij de rapportagebron slaat niets op;
// pas bevestigen zet de identifier op de doelnotering. Rangschikking, voorselectie en
// meldingen komen van de API.
export function ReportingIdentity({ security, onSaved, onLocked, open = false }: {
  open?: boolean;
  security: Security;
  onSaved: (security: Security) => void;
  onLocked: () => void;
}) {
  const [search, setSearch] = useState<Search>({ status: "idle" });
  const [saved, setSaved] = useState<string | null>(null);
  // De juridische naam per LEI uit de zoekresultaten van deze sessie: de API bewaart die naam
  // niet bij de bevestigde identifier, dus na bevestigen blijft hij hier zichtbaar.
  const [names, setNames] = useState<Record<string, string>>({});
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (search.status === "searching") return;
    const query = String(new FormData(event.currentTarget).get("q") ?? "").trim();
    setSaved(null);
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
      setNames((old) => ({ ...old, ...Object.fromEntries(result.candidates
        .filter((candidate) => candidate.legal_name).map((candidate) => [candidate.identifier.code, candidate.legal_name])) }));
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setSearch({ status: "error", message: errorMessage(error) });
    }
  }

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
    {security.isin === null
      ? <p>Dit effect heeft geen ISIN; de rapportage-identiteit is niet te zoeken.</p>
      : <details open={open || undefined} className="identity-search">
        <summary>{confirmed ? "Opnieuw zoeken" : "Rapportage-identiteit zoeken"}</summary>
        <form role="search" onSubmit={submit} className="form-row">
          <label className="stack">Naam van de onderneming
            <input name="q" type="search" maxLength={100} defaultValue={security.company_name} /></label>
          <button type="submit" disabled={search.status === "searching"}>Zoeken</button>
        </form>
        {search.status === "searching" && <p role="status">Zoeken bij de rapportagebron…</p>}
        {search.status === "error" && <p role="alert">{search.message}</p>}
        {search.status === "results" && <Confirmation key={search.round} security={security}
          result={search.result} onLocked={onLocked}
          onSaved={(updated, message) => { setSearch({ status: "idle" }); setSaved(message); onSaved(updated); }} />}
      </details>}
    {saved && <p role="status">{saved}</p>}
    </div>
  </section>;
}

function Confirmation({ security, result, onSaved, onLocked }: {
  security: Security;
  result: ReportingIdentitySearch;
  onSaved: (security: Security, message: string) => void;
  onLocked: () => void;
}) {
  const [listingId, setListingId] = useState(result.preselected_listing_id ?? "");
  const [saving, setSaving] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  const target = result.listings.find((listing) => listing.listing_id === listingId);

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
        { listing_id: target.listing_id, ...candidate.identifier }, controller.signal);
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

  return <form onSubmit={submit} className="search-result">
    {result.notices.map((notice) => <p key={notice} role="alert">{notice}</p>)}
    {result.candidates.length > 0 && <fieldset disabled={saving}>
      <legend>Kandidaten</legend>
      <div className="table-box">
      <table className="table">
        <thead><tr><th>Kies</th><th>Identifier</th><th>Juridische naam</th><th>Land</th><th>Status</th>
          <th>ISIN-koppeling</th><th>Rapportages aanwezig</th></tr></thead>
        <tbody>
          {result.candidates.map((candidate) => <tr key={candidate.identifier.code}>
            <td><input type="radio" name="candidate" value={candidate.identifier.code}
              defaultChecked={candidate.identifier.code === result.preselected?.code}
              aria-label={`${candidate.identifier.code} kiezen`} /></td>
            <td>{candidate.identifier.provider}: <code>{candidate.identifier.code}</code></td>
            <td>{candidate.legal_name || "Naam onbekend"}</td>
            <td>{candidate.country || "onbekend"}</td>
            <td>{candidate.status}{!candidate.active && <> <strong>Waarschuwing: geen actieve registratie</strong></>}</td>
            <td>{candidate.isin_linked ? "Ja" : "Nee"}</td>
            <td>{candidate.has_reports ? "Ja" : "Nee"}</td>
          </tr>)}
        </tbody>
      </table>
      </div>
      <p className="table-hint">Veeg opzij voor de hele tabel.</p>
      {result.listings.length > 1
        ? <label>Doelnotering<select value={listingId} onChange={(event) => setListingId(event.target.value)}>
          <option value="" disabled>Kies een notering</option>
          {result.listings.map((listing) => <option key={listing.listing_id} value={listing.listing_id}>
            {listing.symbol} · {listing.exchange}</option>)}
        </select></label>
        : target && <p>Doelnotering: {target.symbol} · {target.exchange}</p>}
      {target?.existing_code && <p role="status">
        Deze notering heeft al een identifier van deze bron: <code>{target.existing_code}</code>.
        Bevestigen vervangt niets.</p>}
      <button type="submit" className="btn-primary" disabled={Boolean(target?.existing_code)}>Bevestigen</button>
      {saving && <p role="status">Opslaan…</p>}
      {problem && <p role="alert">{problem}</p>}
    </fieldset>}
  </form>;
}
