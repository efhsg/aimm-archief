"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useLock } from "@/components/lock-state";
import { formatDate, Loading } from "@/components/ui";
import { UnlockForm } from "@/components/unlock-form";
import {
  createSecurity, errorMessage, isUnauthorized, listSecurities, searchSecurities,
  type CreateSecurityRequest, type InstrumentMatch, type ListingProposal,
} from "@/lib/api-client";

// Een gekozen zoekresultaat: de beginwaarden van het formulier, daarna gewoon wijzigbaar.
type Prefill = { match: InstrumentMatch; listings: ListingProposal[]; validFrom: string };

// Dezelfde vaste keuzes als `SHARE_CLASSES` in `securities/contracts.py`; de server weigert andere.
const SHARE_CLASSES = ["Gewoon", "Preferent", "Klasse A", "Klasse B", "Certificaat"] as const;

type Search = { status: "idle" } | { status: "searching" } |
  { status: "results"; matches: InstrumentMatch[] } | { status: "error"; message: string };

export function SecurityCreate() {
  const router = useRouter();
  const [listingCount, setListingCount] = useState(1);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const { locked, lockOut } = useLock();
  const [prefill, setPrefill] = useState<Prefill | null>(null);
  // Een nieuwe sleutel bouwt het formulier opnieuw op met de beginwaarden van de keuze.
  const [formKey, setFormKey] = useState(0);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  // Deze pagina leest zelf niets; een lokale lezing controleert bij het openen de toegang,
  // zodat een verlopen of ontbrekende sessie direct de kaart Ontgrendelen toont. Bij een
  // andere fout blijft het formulier bruikbaar; aanmaken meldt die fout dan zelf.
  const [checked, setChecked] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    listSecurities(controller.signal).then(
      () => setChecked(true),
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) lockOut();
        setChecked(true);
      },
    );
    return () => controller.abort();
  }, [lockOut]);

  function choose(match: InstrumentMatch, listings: ListingProposal[]) {
    // Dezelfde datum als de import (`import_target`): vandaag in UTC.
    setPrefill({ match, listings, validFrom: new Date().toISOString().slice(0, 10) });
    setListingCount(listings.length);
    setMessage(null);
    setFormKey((key) => key + 1);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;
    const data = new FormData(event.currentTarget);
    const text = (key: string) => String(data.get(key) ?? "");
    const body: CreateSecurityRequest = {
      company_name: text("company_name"), name: text("name"), isin: text("isin"),
      share_class: text("share_class"),
      listings: Array.from({ length: listingCount }, (_, index) => {
        const field = (key: string) => text(`${index}-${key}`);
        const hasProvider = ["provider", "code", "valid_from", "valid_until"].some((key) => field(key));
        return { exchange: field("exchange"), symbol: field("symbol"), currency: field("currency"),
          quote_unit: field("quote_unit"), provider_identifiers: hasProvider ? [{
            provider: field("provider"), code: field("code"), valid_from: field("valid_from"),
            valid_until: field("valid_until") || null,
          }] : [],
        };
      }),
    };
    const controller = new AbortController();
    pending.current = controller;
    setSaving(true);
    setMessage(null);
    try {
      const saved = await createSecurity(body, controller.signal);
      if (!controller.signal.aborted) router.push(`/aandelen/${saved.id}`);
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) lockOut();
      else setMessage(errorMessage(error));
      setSaving(false);
    }
  }

  const proposed = (index: number) => prefill?.listings[index];
  // Securities staat per effect één geldige identifier per leverancier toe: alleen de eerste
  // gekozen notering (de primaire, als die gekozen is) krijgt hem.
  const proposedIdentifier = (index: number) => index === 0 ? proposed(index) : undefined;
  // Vergrendeld blijft het formulier verborgen staan, zodat de invoer het ontgrendelen overleeft.
  return <>
    {locked && <UnlockForm />}
    {!locked && !checked && <Loading>Toegang controleren…</Loading>}
    <div hidden={locked || !checked}>
      <nav aria-label="Kruimelpad" className="breadcrumb"><ol><li><Link href="/">Aandelen</Link></li>
        <li aria-current="page">Nieuw aandeel</li></ol></nav>
      <div className="page-head"><h1>Nieuw aandeel</h1></div>
      <SecuritySearch disabled={saving} onChoose={choose} onLocked={lockOut} />
      <section aria-labelledby="create-data-heading" className="card">
      <div className="card-h"><h2 id="create-data-heading"><span className="step" aria-hidden="true">2</span>Gegevens</h2></div>
      <form key={formKey} onSubmit={submit} className="card-b create-security">
        <fieldset disabled={saving} className="field-grid">
          <legend>Effect</legend>
          <label>Onderneming<input name="company_name" required maxLength={200} defaultValue={prefill?.match.name} /></label>
          <label>Naam aandeel<input name="name" required maxLength={200} defaultValue={prefill?.match.name} /></label>
          <label>ISIN<input name="isin" required maxLength={12} defaultValue={prefill?.match.isin} /></label>
          {/* Begint altijd leeg: de leverancier noemt ook preferente aandelen en ADR's soms gewoon. */}
          <label>Aandelenklasse<select name="share_class" required defaultValue="">
            <option value="" disabled>Kies een aandelenklasse</option>
            {SHARE_CLASSES.map((shareClass) => <option key={shareClass} value={shareClass}>
              {shareClass === "Certificaat" ? "Certificaat (ADR of ander certificaat)" : shareClass}
            </option>)}
          </select></label>
          {prefill && <p className="muted">Kies de aandelenklasse zelf: de leverancier levert die niet betrouwbaar.</p>}
        </fieldset>
        {Array.from({ length: listingCount }, (_, index) => <fieldset key={index} disabled={saving} className="field-grid">
          <legend>Notering {index + 1}</legend>
          <label>Beurs (MIC)<input name={`${index}-exchange`} required maxLength={4} defaultValue={proposed(index)?.mic ?? undefined} /></label>
          <label>Ticker<input name={`${index}-symbol`} required maxLength={200} defaultValue={proposed(index)?.symbol} /></label>
          <label>Noteringsvaluta (ISO 4217)<input name={`${index}-currency`} required maxLength={3} defaultValue={proposed(index)?.currency ?? undefined} /></label>
          <label>Koerseenheid<input name={`${index}-quote_unit`} required type="number" min="0.00000001" step="any"
            defaultValue={proposed(index) ? proposed(index)?.quote_unit ?? undefined : "1"} /></label>
          <p className="muted">Valuta-eenheden per koerspunt: 1 voor hele valuta, 0,01 voor pence in GBP.</p>
          <ProviderIdentifier index={index} proposal={proposedIdentifier(index)} validFrom={prefill?.validFrom} />
        </fieldset>)}
        {saving && <p role="status">Aandeel opslaan…</p>}
        {message && <p role="alert">Aanmaken mislukt: {message}</p>}
        <div className="actions actions-split">
          <span className="actions">
            <button type="button" disabled={saving} onClick={() => setListingCount((count) => count + 1)}>Notering toevoegen</button>
            {listingCount > 1 && <button type="button" disabled={saving} onClick={() => setListingCount((count) => count - 1)}>Laatste notering verwijderen</button>}
          </span>
          <button type="submit" className="btn-primary" disabled={saving}>Aandeel aanmaken</button>
        </div>
      </form>
      <p className="card-note">Na het aanmaken opent het dossier bij Inrichten, stap 1.</p>
      </section>
    </div>
  </>;
}

// Een voorgestelde identifier staat als één leesbare regel; "Wijzigen" klapt de velden open.
// De velden blijven altijd in het formulier, zodat het voorstel meegaat bij aanmaken.
function ProviderIdentifier({ index, proposal, validFrom }: {
  index: number; proposal: ListingProposal | undefined; validFrom: string | undefined;
}) {
  const [editing, setEditing] = useState(false);
  const fields = <>
    <label>Leverancier<input name={`${index}-provider`} maxLength={200} defaultValue={proposal?.provider} /></label>
    <label>Leverancierscode<input name={`${index}-code`} maxLength={200} defaultValue={proposal?.provider_code} /></label>
    <label>Geldig vanaf<input name={`${index}-valid_from`} type="date" defaultValue={proposal && validFrom} /></label>
    <label>Geldig tot en met<input name={`${index}-valid_until`} type="date" /></label>
  </>;
  if (!proposal || !validFrom) {
    return <details><summary>Leveranciersidentifier (optioneel)</summary><div className="field-grid">{fields}</div></details>;
  }
  return <div className="field-wide">
    <p className="identifier-line">
      Leveranciersidentifier: {proposal.provider.toUpperCase()} <span className="mono">{proposal.provider_code}</span>,
      geldig vanaf {formatDate(validFrom)}
      {!editing && <> · <button type="button" className="link" onClick={() => setEditing(true)}>Wijzigen</button></>}
    </p>
    <div className="field-grid" hidden={!editing}>{fields}</div>
  </div>;
}

// Zoeken bij de leverancier: alleen een klik of Enter doet één request; typen doet niets.
// Bij een fout of zonder sleutel blijft het formulier eronder gewoon bruikbaar.
function SecuritySearch({ disabled, onChoose, onLocked }: {
  disabled: boolean;
  onChoose: (match: InstrumentMatch, listings: ListingProposal[]) => void;
  onLocked: () => void;
}) {
  const [search, setSearch] = useState<Search>({ status: "idle" });
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (search.status === "searching") return;
    const query = String(new FormData(event.currentTarget).get("q") ?? "");
    const controller = new AbortController();
    pending.current = controller;
    setSearch({ status: "searching" });
    try {
      const matches = await searchSecurities(query, controller.signal);
      if (!controller.signal.aborted) setSearch({ status: "results", matches });
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      setSearch({ status: "error",
        message: `${errorMessage(error)} Vul het formulier hieronder handmatig in.` });
    }
  }

  return <section aria-label="Aandeel zoeken" className="card">
    <div className="card-h"><h2><span className="step" aria-hidden="true">1</span>Zoeken</h2></div>
    <div className="card-b">
    <form role="search" onSubmit={submit} className="form-row">
      <label className="stack">Zoek op naam, ticker of ISIN<input name="q" type="search" required minLength={2} maxLength={100} /></label>
      <button type="submit" disabled={disabled || search.status === "searching"}>Zoeken</button>
    </form>
    {search.status === "searching" && <p role="status">Zoeken…</p>}
    {search.status === "error" && <p role="alert">{search.message}</p>}
    {search.status === "results" && (search.matches.length === 0
      ? <p role="status">Geen gewone aandelen gevonden.</p>
      : search.matches.map((match) => <SearchResult key={match.isin} match={match} disabled={disabled} onChoose={onChoose} />))}
    </div>
  </section>;
}

function SearchResult({ match, disabled, onChoose }: {
  match: InstrumentMatch;
  disabled: boolean;
  onChoose: (match: InstrumentMatch, listings: ListingProposal[]) => void;
}) {
  const [problem, setProblem] = useState<string | null>(null);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const chosen = new Set(new FormData(event.currentTarget).getAll("listing").map(String));
    const listings = match.listings.filter((listing) => chosen.has(listing.provider_code));
    if (listings.length === 0) {
      setProblem("Kies minstens één notering.");
      return;
    }
    setProblem(null);
    onChoose(match, listings);
  }

  return <form onSubmit={submit} className="search-result">
    <fieldset disabled={disabled}>
      <legend>{match.name || "Naam onbekend"} · <span className="mono">{match.isin}</span></legend>
      <div className="table-box">
      <table className="table">
        <thead><tr><th>Kies</th><th>Ticker</th><th>Beurs</th><th>Valuta</th></tr></thead>
        <tbody>
          {match.listings.map((listing) => <tr key={listing.provider_code}>
            <td><input type="checkbox" name="listing" value={listing.provider_code} defaultChecked={listing.primary}
              aria-label={`${listing.provider_code} kiezen`} /></td>
            <td className="mono">{listing.symbol}{listing.primary && <> <strong>(primair)</strong></>}</td>
            <td>{listing.exchange_code} · {listing.mic ?? "MIC onbekend"}</td>
            <td>{listing.currency ?? "onbekend"}</td>
          </tr>)}
        </tbody>
      </table>
      </div>
      <p className="table-hint">Veeg opzij voor de hele tabel.</p>
      <button type="submit" className="btn-primary">Formulier invullen</button>
      {problem && <p role="alert">{problem}</p>}
    </fieldset>
  </form>;
}
