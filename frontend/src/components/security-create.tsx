"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useLock } from "@/components/lock-state";
import { formatAmount, formatDate, LoadError, Loading } from "@/components/ui";
import { UnlockForm } from "@/components/unlock-form";
import {
  createSecurity, errorMessage, getListingMic, isUnauthorized, listSearchExchanges, listSecurities, searchSecurities,
  type CreateSecurityRequest, type InstrumentMatch, type ListingProposal, type SearchExchange,
} from "@/lib/api-client";

// De gekozen notering: de beginwaarden van het formulier, daarna gewoon wijzigbaar.
type Choice = { match: InstrumentMatch; listing: ListingProposal; validFrom: string };
type Identifier = { provider: string; code: string };

// Dezelfde vaste keuzes als `SHARE_CLASSES` in `securities/contracts.py`; de server weigert andere.
const SHARE_CLASSES = ["Gewoon", "Preferent", "Klasse A", "Klasse B", "Certificaat"] as const;

type Search = { status: "idle" | "searching" | "results" | "empty" } | { status: "error"; message: string };
type ExchangeList = { status: "loading" } | { status: "ready"; items: SearchExchange[] } |
  { status: "error"; message: string };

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
const complete = ({ match, listing }: Choice) => Boolean(
  match.name.trim() && match.isin && listing.symbol && listing.currency && listing.quote_unit &&
  (listing.mic || (listing.provider === "eodhd" && listing.provider_code)),
);

export function SecurityCreate() {
  const router = useRouter();
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const { locked, lockOut } = useLock();
  const [choice, setChoice] = useState<Choice | null>(null);
  const [fields, setFields] = useState(false);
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
    setFields(!complete(next));
    setMessage(null);
    setFormKey((key) => key + 1);
  }

  function clearChoice() {
    setChoice(null);
    setIdentifier({ provider: "", code: "" });
    setFields(false);
    setMessage(null);
    setFormKey((key) => key + 1);
  }

  // Opent de velden zonder het formulier opnieuw op te bouwen: wat al is ingevuld, blijft staan,
  // ook als een volgende zoekopdracht mislukt.
  function openFields() {
    setFields(true);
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
      if (!controller.signal.aborted) router.push(`/aandelen/${saved.id}?inrichten=start`);
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) lockOut();
      else setMessage(errorMessage(error));
      setSaving(false);
    }
  }

  const listing = choice?.listing;
  const status = <>
    {saving && <p role="status">Aandeel opslaan…</p>}
    {message && <p role="alert">Aanmaken mislukt: {message}</p>}
  </>;
  // Vergrendeld blijft het formulier verborgen staan, zodat de invoer het ontgrendelen overleeft.
  return <>
    {locked && <UnlockForm />}
    {!locked && !checked && <Loading>Toegang controleren…</Loading>}
    <div hidden={locked || !checked}>
      <nav aria-label="Kruimelpad" className="breadcrumb"><ol><li><Link href="/">Aandelen</Link></li>
        <li aria-current="page">Nieuw aandeel</li></ol></nav>
      <div className="page-head"><h1>Nieuw aandeel</h1></div>
      <SecuritySearch active={!locked && checked} disabled={saving} chosen={choice} fields={fields} status={status}
        onChoose={choose} onClearChoice={clearChoice} onManual={() => {
          openFields();
          requestAnimationFrame(() => heading.current?.focus());
        }} onLocked={lockOut} />
      <section aria-labelledby="create-data-heading" className="card" hidden={!fields}>
        <div className="card-h"><h2 id="create-data-heading" ref={heading} tabIndex={-1}>Gegevens</h2></div>
        <form id="create-security" key={formKey} onSubmit={submit} className="card-b create-security">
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
          <fieldset disabled={saving} className="share-class">
            <label>Aandelenklasse<select name="share_class" required defaultValue="Gewoon">
              {SHARE_CLASSES.map((shareClass) => <option key={shareClass} value={shareClass}>
                {shareClass === "Certificaat" ? "Certificaat (ADR of ander certificaat)" : shareClass}
              </option>)}
            </select></label>
            <p className="muted">Kies bij voorkeur het gewone aandeel op de thuisbeurs. Bij een certificaat rekent AIMM
              met de koers per certificaat; een omrekenverhouding kent AIMM nog niet.</p>
          </fieldset>
          {!choice && <>{status}<div className="actions actions-end">
            <button type="submit" className="btn-primary" disabled={saving}>Aandeel aanmaken</button>
          </div></>}
        </form>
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
function SecuritySearch({ active, disabled, chosen, fields, status, onChoose, onClearChoice, onManual, onLocked }: {
  active: boolean;
  disabled: boolean;
  chosen: Choice | null;
  fields: boolean;
  status: ReactNode;
  onChoose: (match: InstrumentMatch, listing: ListingProposal) => void;
  onClearChoice: () => void;
  onManual: () => void;
  onLocked: () => void;
}) {
  const [search, setSearch] = useState<Search>({ status: "idle" });
  const [results, setResults] = useState<{ matches: InstrumentMatch[]; round: number; searchedExchangeName?: string }>({
    matches: [], round: 0,
  });
  const [exchangeList, setExchangeList] = useState<ExchangeList>({ status: "loading" });
  const loadingExchanges = exchangeList.status === "loading";
  const exchanges = exchangeList.status === "ready" ? exchangeList.items : [];
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  useEffect(() => {
    if (!active || !loadingExchanges) return;
    const controller = new AbortController();
    listSearchExchanges(controller.signal).then(
      (items) => {
        if (controller.signal.aborted) return;
        setExchangeList({ status: "ready", items });
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) {
          onLocked();
        } else {
          setExchangeList({ status: "error", message: errorMessage(error) });
        }
      },
    );
    return () => controller.abort();
  }, [active, loadingExchanges, onLocked]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (search.status === "searching") return;
    const data = new FormData(event.currentTarget);
    const query = String(data.get("q") ?? "");
    const exchange = exchanges.find(({ code }) => code === data.get("exchange"));
    const controller = new AbortController();
    pending.current = controller;
    setSearch({ status: "searching" });
    try {
      const matches = await searchSecurities(query, controller.signal, exchange?.code);
      if (controller.signal.aborted) return;
      if (chosen) {
        const key = choiceKey(chosen.match, chosen.listing);
        if (!matches.some((match) => match.listings.some((listing) => choiceKey(match, listing) === key))) {
          onClearChoice();
        }
      }
      setResults(({ round }) => ({ matches, round: round + 1, searchedExchangeName: exchange?.name }));
      setSearch({ status: matches.length ? "results" : "empty" });
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      setSearch({ status: "error", message: errorMessage(error) });
    }
  }

  return <section aria-labelledby="create-search-heading" className="card">
    <div className="card-h"><h2 id="create-search-heading">Notering kiezen</h2></div>
    <div className="card-b">
    <form role="search" onSubmit={submit} className="form-row security-search">
      <label className="stack">Zoek op naam, ticker of ISIN<input name="q" type="search" required minLength={2} maxLength={100} /></label>
      <label className="stack search-exchange">
        <span id="search-exchange-label">Beurs</span>
        <select name="exchange" aria-labelledby="search-exchange-label" defaultValue="">
          <option value="">Alle beurzen</option>
          {exchanges.map(({ code, name }) => <option key={code} value={code}>{name}</option>)}
        </select>
      </label>
      <button type="submit" disabled={disabled || search.status === "searching"}>Zoeken</button>
    </form>
    {loadingExchanges && <Loading>Beurzenlijst laden…</Loading>}
    {exchangeList.status === "error" && <LoadError onRetry={() => setExchangeList({ status: "loading" })}>
      De beurzenlijst kon niet worden geladen. {exchangeList.message}
    </LoadError>}
    <p className="muted">AIMM zoekt bij EODHD. De notering die je kiest, bepaalt de koersen.</p>
    {(!chosen || (search.status === "error" && !fields)) && <p>Staat de juiste notering er niet bij? <button type="button" className="link" disabled={disabled}
      onClick={onManual}>Gegevens zelf invullen</button></p>}
    {search.status === "searching" && <p role="status">Zoeken…</p>}
    {search.status === "error" && <p role="alert">{search.message} {fields
      ? "Vul het formulier hieronder handmatig in."
      : <>Kies <strong>Gegevens zelf invullen</strong> om de gegevens handmatig in te voeren.</>}</p>}
    {search.status === "empty" && <p role="status">Geen gewone aandelen gevonden.</p>}
    {results.matches.length > 0 && <ListingChoice key={results.round} matches={results.matches}
      searchedExchangeName={results.searchedExchangeName} chosen={chosen}
      disabled={disabled || search.status === "searching"} fields={fields} status={status}
      onChoose={onChoose} onManual={onManual} />}
    </div>
    <p className="card-note">Na het aanmaken zoekt AIMM met naam en ISIN zelf de onderneming die de jaarverslagen
      publiceert, en start de import.</p>
  </section>;
}

// Eén rondje over alle ondernemingen; niets vooraf gekozen.
function ListingChoice({ matches, searchedExchangeName, chosen, disabled, fields, status, onChoose, onManual }: {
  matches: InstrumentMatch[];
  searchedExchangeName?: string;
  chosen: Choice | null;
  disabled: boolean;
  fields: boolean;
  status: ReactNode;
  onChoose: (match: InstrumentMatch, listing: ListingProposal) => void;
  onManual: () => void;
}) {
  const picked = chosen ? choiceKey(chosen.match, chosen.listing) : "";
  const [problem, setProblem] = useState(false);

  const count = matches.length === 1 ? "1 onderneming" : `${matches.length} ondernemingen`;
  const market = searchedExchangeName ? ` op ${searchedExchangeName}` : "";
  return <div className="listing-choice">
    <fieldset disabled={disabled}>
      <legend>{count} gevonden{market}. Kies de notering waarvan AIMM koersen en cijfers importeert. Vergelijk beurs en laatste slotkoers.
        Kies bij voorkeur de primaire notering.</legend>
      {matches.map((match) => <MatchListings key={match.isin} match={match} picked={picked} filtered={Boolean(searchedExchangeName)}
        onPick={(listing) => { onChoose(match, listing); setProblem(false); }} />)}
      {problem && <p role="alert">Kies eerst een notering.</p>}
      {chosen && status}
      <div className="form-row primary-actions">
        <button type={chosen ? "submit" : "button"} form="create-security" className="btn-primary"
          onClick={chosen ? undefined : () => setProblem(true)}>Aandeel aanmaken</button>
        {chosen && !fields && <button type="button" className="link" onClick={onManual}>Gegevens wijzigen</button>}
      </div>
      {chosen && !fields && <p className="muted">Als gewoon aandeel, met{" "}
        <span className="mono">{chosen.listing.symbol}</span> op {exchangeName(chosen.listing)}.</p>}
    </fieldset>
  </div>;
}

function MatchListings({ match, picked, filtered, onPick }: {
  match: InstrumentMatch; picked: string; filtered: boolean; onPick: (listing: ListingProposal) => void;
}) {
  const [open, setOpen] = useState(false);
  const name = match.name || "Naam onbekend";
  // Eerst de eerste primaire notering in API-volgorde (zonder primaire: de eerste) en de gekozen.
  const primary = match.listings.find((listing) => listing.primary);
  const first = primary ?? match.listings[0];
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
              onChange={() => onPick(listing)}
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
    {filtered && !primary && <p className="muted">Op deze beurs geen primaire notering. Andere beurzen: kies Alle beurzen.</p>}
    {(hidden > 0 || open) && <button type="button" className="link" aria-expanded={open} onClick={() => setOpen(!open)}>
      {open ? "Andere noteringen verbergen" : hidden === 1 ? "1 andere notering tonen" : `${hidden} andere noteringen tonen`}
    </button>}
  </div>;
}
