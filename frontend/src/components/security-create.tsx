"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useLock } from "@/components/lock-state";
import { formatAmount, formatDate, Loading } from "@/components/ui";
import { UnlockForm } from "@/components/unlock-form";
import {
  createSecurity, errorMessage, getListingMic, isUnauthorized, listSecurities, searchSecurities,
  type CreateSecurityRequest, type InstrumentMatch, type ListingProposal,
} from "@/lib/api-client";

// De gekozen notering: de beginwaarden van het formulier, daarna gewoon wijzigbaar.
type Choice = { match: InstrumentMatch; listing: ListingProposal; validFrom: string };
type Identifier = { provider: string; code: string };

// Dezelfde vaste keuzes als `SHARE_CLASSES` in `securities/contracts.py`; de server weigert andere.
const SHARE_CLASSES = ["Gewoon", "Preferent", "Klasse A", "Klasse B", "Certificaat"] as const;

type Search = { status: "idle" } | { status: "searching" } |
  { status: "results"; matches: InstrumentMatch[] } | { status: "error"; message: string };

// Stap 2: nog niets (vóór de keuze), de samenvatting of de velden.
type Step2 = "none" | "summary" | "fields";

const regions = new Intl.DisplayNames("nl", { type: "region" });

// Het land uit de eerste twee letters van het ISIN; een onbekende code blijft de code.
function country(isin: string): string {
  const code = isin.slice(0, 2).toUpperCase();
  try {
    return regions.of(code) ?? code;
  } catch {
    return code;
  }
}

const exchangeName = (listing: ListingProposal) => listing.exchange_name ?? listing.exchange_code;
const closeCurrency = (listing: ListingProposal) => listing.close_currency ?? listing.currency ?? "valuta onbekend";
const choiceKey = (match: InstrumentMatch, listing: ListingProposal) => `${match.isin} ${listing.provider_code}`;
// Een ontbrekende MIC kan AIMM nog ophalen bij het aanmaken.
const complete = (choice: Choice) => Boolean(choice.match.name && choice.listing.currency && choice.listing.quote_unit);

export function SecurityCreate() {
  const router = useRouter();
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const { locked, lockOut } = useLock();
  const [choice, setChoice] = useState<Choice | null>(null);
  const [step2, setStep2] = useState<Step2>("none");
  const [identifier, setIdentifier] = useState<Identifier>({ provider: "", code: "" });
  const eodhdCode = identifier.provider.trim().toLowerCase() === "eodhd" ? identifier.code.trim() : "";
  // Een nieuwe sleutel bouwt het formulier opnieuw op met de beginwaarden van de keuze.
  const [formKey, setFormKey] = useState(0);
  const heading = useRef<HTMLHeadingElement>(null);
  const micField = useRef<HTMLInputElement>(null);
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

  function choose(match: InstrumentMatch, listing: ListingProposal) {
    // Dezelfde datum als de import (`import_target`): vandaag in UTC.
    const next = { match, listing, validFrom: new Date().toISOString().slice(0, 10) };
    setChoice(next);
    setIdentifier({ provider: listing.provider, code: listing.provider_code });
    setStep2(complete(next) ? "summary" : "fields");
    setMessage(null);
    setFormKey((key) => key + 1);
    // Na het renderen: de focus naar de kop van stap 2, die direct onder de ene regel staat.
    requestAnimationFrame(() => heading.current?.focus());
  }

  // Opent de velden zonder het formulier opnieuw op te bouwen: wat al is ingevuld, blijft staan,
  // ook als een volgende zoekopdracht mislukt.
  function openFields() {
    setStep2("fields");
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;
    const data = new FormData(event.currentTarget);
    const text = (key: string) => String(data.get(key) ?? "");
    const hasProvider = ["provider", "code", "valid_from", "valid_until"].some((key) => text(key));
    const listingInput: CreateSecurityRequest["listings"][number] = {
      exchange: text("exchange"), symbol: text("symbol"), currency: text("currency"),
      quote_unit: text("quote_unit"), provider_identifiers: hasProvider ? [{
        provider: text("provider"), code: text("code"), valid_from: text("valid_from"),
        valid_until: text("valid_until") || null,
      }] : [],
    };
    const body: CreateSecurityRequest = {
      company_name: text("company_name"), name: text("name"), isin: text("isin"),
      share_class: text("share_class"), listings: [listingInput],
    };
    const controller = new AbortController();
    pending.current = controller;
    setSaving(true);
    setMessage(null);
    if (!listingInput.exchange.trim() && eodhdCode) {
      try {
        const { mic } = await getListingMic(eodhdCode, controller.signal);
        if (controller.signal.aborted) return;
        listingInput.exchange = mic;
      } catch (error) {
        if (controller.signal.aborted) return;
        openFields();
        setSaving(false);
        if (isUnauthorized(error)) {
          lockOut();
        } else {
          const reason = errorMessage(error).replace(/\.$/, "");
          setMessage(`AIMM kon de beurs (MIC) niet bij de leverancier ophalen: ${reason}. Vul de MIC in en klik opnieuw op Aandeel aanmaken.`);
          requestAnimationFrame(() => micField.current?.focus());
        }
        return;
      }
    }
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

  const listing = choice?.listing;
  // Vergrendeld blijft het formulier verborgen staan, zodat de invoer het ontgrendelen overleeft.
  return <>
    {locked && <UnlockForm />}
    {!locked && !checked && <Loading>Toegang controleren…</Loading>}
    <div hidden={locked || !checked}>
      <nav aria-label="Kruimelpad" className="breadcrumb"><ol><li><Link href="/">Aandelen</Link></li>
        <li aria-current="page">Nieuw aandeel</li></ol></nav>
      <div className="page-head"><h1>Nieuw aandeel</h1></div>
      <SecuritySearch disabled={saving} chosen={choice} onChoose={choose} onManual={openFields} onLocked={lockOut} />
      <section aria-labelledby="create-data-heading" className="card">
      <div className="card-h"><h2 id="create-data-heading" ref={heading} tabIndex={-1}>
        <span className="step" aria-hidden="true">2</span>Gegevens</h2></div>
      {step2 === "none" && <div className="card-b"><p className="muted">Kies eerst een notering. AIMM vult de
        gegevens dan zelf in; jij kiest alleen nog de aandelenklasse.</p></div>}
      {step2 !== "none" && <form key={formKey} onSubmit={submit} className="card-b create-security">
        {choice && listing && step2 === "summary" && <div className="create-summary">
          <p className="muted">AIMM vulde deze gegevens in vanuit de leverancier.</p>
          <dl className="detail">
            <dt>Naam</dt><dd>{choice.match.name}</dd>
            <dt>ISIN</dt><dd><span className="mono">{choice.match.isin}</span> · {country(choice.match.isin)}</dd>
            <dt>Notering</dt><dd><span className="mono">{listing.symbol}</span> · {exchangeName(listing)} ({listing.mic ?? "MIC volgt bij aanmaken"})
              {" · "}{listing.currency} · koerseenheid <span className="mono">{listing.quote_unit}</span></dd>
            <dt>Leveranciersidentifier</dt><dd>{listing.provider.toUpperCase()} <span className="mono">{listing.provider_code}</span>,
              geldig vanaf {formatDate(choice.validFrom)}</dd>
          </dl>
          <button type="button" className="link" disabled={saving} onClick={() => setStep2("fields")}>Gegevens wijzigen</button>
        </div>}
        {/* De velden blijven in het formulier, ook achter de samenvatting: zo gaat de keuze mee. */}
        <div hidden={step2 !== "fields"}>
          <fieldset disabled={saving} className="field-grid">
            <legend>Effect</legend>
            <label>Onderneming<input name="company_name" required maxLength={200} defaultValue={choice?.match.name} /></label>
            <label>Naam aandeel<input name="name" required maxLength={200} defaultValue={choice?.match.name} /></label>
            <label>ISIN<input name="isin" required maxLength={12} defaultValue={choice?.match.isin} /></label>
          </fieldset>
          <fieldset disabled={saving} className="field-grid">
            <legend>Notering</legend>
            <label>Beurs (MIC)<input name="exchange" ref={micField} required={!eodhdCode} maxLength={4}
              defaultValue={listing?.mic ?? undefined} /></label>
            <label>Ticker<input name="symbol" required maxLength={200} defaultValue={listing?.symbol} /></label>
            <label>Noteringsvaluta (ISO 4217)<input name="currency" required maxLength={3} defaultValue={listing?.currency ?? undefined} /></label>
            <label>Koerseenheid<input name="quote_unit" required type="number" min="0.00000001" step="any"
              defaultValue={listing ? listing.quote_unit ?? undefined : "1"} /></label>
            <p className="muted">Valuta-eenheden per koerspunt: 1 voor hele valuta, 0,01 voor pence in GBP.</p>
            <ProviderIdentifier identifier={identifier} onChange={setIdentifier} validFrom={choice?.validFrom} />
          </fieldset>
        </div>
        <fieldset disabled={saving} className="share-class">
          <label>Aandelenklasse<select name="share_class" required defaultValue="Gewoon">
            {SHARE_CLASSES.map((shareClass) => <option key={shareClass} value={shareClass}>
              {shareClass === "Certificaat" ? "Certificaat (ADR of ander certificaat)" : shareClass}
            </option>)}
          </select></label>
          <p className="muted">Kies bij voorkeur het gewone aandeel op de thuisbeurs. Bij een certificaat rekent AIMM
            met de koers per certificaat; een omrekenverhouding kent AIMM nog niet.</p>
        </fieldset>
        {saving && <p role="status">Aandeel opslaan…</p>}
        {message && <p role="alert">Aanmaken mislukt: {message}</p>}
        <div className="actions actions-end">
          <button type="submit" className="btn-primary" disabled={saving}>Aandeel aanmaken</button>
        </div>
      </form>}
      <p className="card-note">Na het aanmaken opent het dossier bij Inrichten, stap 1.</p>
      </section>
    </div>
  </>;
}

// De leveranciersidentifier van de notering; zonder voorstel optioneel en ingeklapt.
function ProviderIdentifier({ identifier, onChange, validFrom }: {
  identifier: Identifier; onChange: (identifier: Identifier) => void; validFrom: string | undefined;
}) {
  const fields = <>
    <label>Leverancier<input name="provider" maxLength={200} value={identifier.provider}
      onChange={(event) => onChange({ ...identifier, provider: event.target.value })} /></label>
    <label>Leverancierscode<input name="code" maxLength={200} value={identifier.code}
      onChange={(event) => onChange({ ...identifier, code: event.target.value })} /></label>
    <label>Geldig vanaf<input name="valid_from" type="date" defaultValue={validFrom} /></label>
    <label>Geldig tot en met<input name="valid_until" type="date" /></label>
  </>;
  if (!validFrom) {
    return <details><summary>Leveranciersidentifier (optioneel)</summary><div className="field-grid">{fields}</div></details>;
  }
  return <>{fields}</>;
}

// Zoeken bij de leverancier: alleen een klik of Enter doet één request; typen doet niets.
// Bij een fout of zonder sleutel openen de velden van stap 2 voor handmatige invoer.
function SecuritySearch({ disabled, chosen, onChoose, onManual, onLocked }: {
  disabled: boolean;
  chosen: Choice | null;
  onChoose: (match: InstrumentMatch, listing: ListingProposal) => void;
  onManual: () => void;
  onLocked: () => void;
}) {
  const [search, setSearch] = useState<Search>({ status: "idle" });
  // Na de keuze is stap 1 één regel; "Andere notering kiezen" zet de resultaten terug.
  const [collapsed, setCollapsed] = useState(false);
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
      onManual();
    }
  }

  function use(match: InstrumentMatch, listing: ListingProposal) {
    setCollapsed(true);
    onChoose(match, listing);
  }

  if (chosen && collapsed) {
    return <section aria-labelledby="create-search-heading" className="card">
      <div className="card-h chosen-line">
        <h2 id="create-search-heading" className="visually-hidden">Notering kiezen</h2>
        <p><span className="step" aria-hidden="true">1</span>Gekozen: <strong>{chosen.match.name || "Naam onbekend"}</strong>
          {" · "}<span className="mono">{chosen.listing.symbol}</span> · {exchangeName(chosen.listing)} · {closeCurrency(chosen.listing)}</p>
        <button type="button" className="link" disabled={disabled} onClick={() => setCollapsed(false)}>Andere notering kiezen</button>
      </div>
    </section>;
  }

  return <section aria-labelledby="create-search-heading" className="card">
    <div className="card-h"><h2 id="create-search-heading"><span className="step" aria-hidden="true">1</span>Notering kiezen</h2></div>
    <div className="card-b">
    <form role="search" onSubmit={submit} className="form-row">
      <label className="stack">Zoek op naam, ticker of ISIN<input name="q" type="search" required minLength={2} maxLength={100} /></label>
      <button type="submit" disabled={disabled || search.status === "searching"}>Zoeken</button>
    </form>
    {!chosen && <p>Staat de juiste notering er niet bij? <button type="button" className="link" disabled={disabled}
      onClick={onManual}>Gegevens zelf invullen</button></p>}
    {search.status === "searching" && <p role="status">Zoeken…</p>}
    {search.status === "error" && <p role="alert">{search.message}</p>}
    {search.status === "results" && (search.matches.length === 0
      ? <p role="status">Geen gewone aandelen gevonden.</p>
      : <ListingChoice matches={search.matches} chosen={chosen} disabled={disabled} onChoose={use} />)}
    </div>
  </section>;
}

// Eén rondje over alle ondernemingen; niets vooraf gekozen.
function ListingChoice({ matches, chosen, disabled, onChoose }: {
  matches: InstrumentMatch[];
  chosen: Choice | null;
  disabled: boolean;
  onChoose: (match: InstrumentMatch, listing: ListingProposal) => void;
}) {
  const [picked, setPicked] = useState(chosen ? choiceKey(chosen.match, chosen.listing) : "");
  const [problem, setProblem] = useState<string | null>(null);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    for (const match of matches) {
      const listing = match.listings.find((item) => choiceKey(match, item) === picked);
      if (listing) {
        setProblem(null);
        onChoose(match, listing);
        return;
      }
    }
    setProblem("Kies eerst een notering.");
  }

  const count = matches.length === 1 ? "1 onderneming gevonden." : `${matches.length} ondernemingen gevonden.`;
  return <form onSubmit={submit} className="listing-choice">
    <fieldset disabled={disabled}>
      <legend>{count} Kies de notering waarvan AIMM koersen en cijfers importeert. Vergelijk beurs en laatste slotkoers.</legend>
      {matches.map((match) => <MatchListings key={match.isin} match={match} picked={picked}
        onPick={(key) => { setPicked(key); setProblem(null); }} />)}
      {problem && <p role="alert">{problem}</p>}
      <div className="actions actions-end">
        <button type="submit" className="btn-primary">Deze notering gebruiken</button>
      </div>
    </fieldset>
  </form>;
}

function MatchListings({ match, picked, onPick }: {
  match: InstrumentMatch; picked: string; onPick: (key: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const name = match.name || "Naam onbekend";
  // Eerst de eerste primaire notering in API-volgorde (zonder primaire: de eerste) en de gekozen.
  const first = match.listings.find((listing) => listing.primary) ?? match.listings[0];
  const shown = open ? match.listings
    : match.listings.filter((listing) => listing === first || choiceKey(match, listing) === picked);
  const hidden = match.listings.length - shown.length;
  const total = match.listings.length;
  return <div className="match">
    <h3>{name}</h3>
    <p className="muted">ISIN <span className="mono">{match.isin}</span> · {country(match.isin)} · {total} {total === 1 ? "notering" : "noteringen"}</p>
    <div className="table-box">
    <table className="table table-fit">
      <thead><tr><th>Kies</th><th>Beurs</th><th className="num">Laatste slot</th></tr></thead>
      <tbody>
        {shown.map((listing) => {
          const key = choiceKey(match, listing);
          return <tr key={listing.provider_code} className={key === picked ? "chosen" : undefined}>
            <td className="pick"><label><input type="radio" name="notering" value={key} checked={key === picked}
              onChange={() => onPick(key)}
              aria-label={`${listing.symbol}, ${exchangeName(listing)}, ${closeCurrency(listing)} (${name})`} /></label></td>
            <td className="exchange">{exchangeName(listing)} <span className="muted">
              {listing.mic ? `${listing.exchange_code} · ${listing.mic}` : listing.exchange_code}</span>
              <br /><span className="muted"><span className="mono">{listing.symbol}</span>{listing.primary && " · primaire notering"}</span></td>
            <td className="num close">{listing.previous_close
              ? <>{formatAmount(listing.previous_close)} <span className="currency">{closeCurrency(listing)}</span>
                {listing.previous_close_date && <><br /><span className="muted">{formatDate(listing.previous_close_date)}</span></>}</>
              : <span className="muted">onbekend</span>}</td>
          </tr>;
        })}
      </tbody>
    </table>
    </div>
    {(hidden > 0 || open) && <button type="button" className="link" aria-expanded={open} onClick={() => setOpen(!open)}>
      {open ? "Andere noteringen verbergen" : hidden === 1 ? "1 andere notering tonen" : `${hidden} andere noteringen tonen`}
    </button>}
  </div>;
}
