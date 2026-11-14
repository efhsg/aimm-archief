"use client";

import { Fragment, useEffect, useRef, useState, type FormEvent } from "react";

import { Badge, formatDate } from "@/components/ui";
import { errorMessage, isUnauthorized, renameSecurity, type Security } from "@/lib/api-client";

type SaveState =
  | { status: "idle" }
  | { status: "saving" }
  | { status: "saved" }
  | { status: "error"; message: string };

export function FictitiousLabel() {
  return <Badge>Fictief</Badge>;
}

// Detail met naamveld. Succes verschijnt pas na bevestiging door de API; bij een fout
// blijft de invoer staan. Het teruggegeven object gaat naar de ouder (onSaved).
// Tijdens het opslaan is het veld alleen-lezen: het antwoord vervangt de invoer, dus
// tussentijds getypte tekst zou anders stil verdwijnen.
// `title` vervangt de naam als kop, in het dossier waar de naam al de paginakop is.
export function SecurityDetail({
  security,
  title,
  onSaved,
  onLocked,
}: {
  security: Security;
  title?: string;
  onSaved: (security: Security) => void;
  onLocked: () => void;
}) {
  const [draft, setDraft] = useState(security.name);
  const [save, setSave] = useState<SaveState>({ status: "idle" });
  const saving = save.status === "saving";
  const pending = useRef<AbortController | null>(null);

  useEffect(() => () => pending.current?.abort(), []);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;
    const controller = new AbortController();
    pending.current = controller;
    setSave({ status: "saving" });
    renameSecurity(security.id, draft, controller.signal).then(
      (saved) => {
        if (controller.signal.aborted) return;
        setDraft(saved.name);
        setSave({ status: "saved" });
        onSaved(saved);
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) onLocked();
        else setSave({ status: "error", message: errorMessage(error) });
      },
    );
  }

  const eodhd = security.listings.flatMap((listing) =>
    listing.provider_identifiers.filter((identifier) => identifier.provider === "eodhd"));
  return (
    <article aria-label={title ?? security.name} className="card">
      <div className="card-h">
        <h3>{title ?? <>{security.name}{security.is_fictitious && <FictitiousLabel />}</>}</h3>
      </div>
      <div className="card-b">
      <dl className="detail">
        <dt>Onderneming</dt><dd>{security.company_name}</dd>
        <dt>ISIN</dt><dd className={security.isin ? "mono" : undefined}>{security.isin ?? "Niet van toepassing (fictief)"}</dd>
        <dt>Aandelenklasse</dt><dd>{security.share_class ?? "Niet van toepassing (fictief)"}</dd>
        {security.listings.map((listing) => <Fragment key={listing.id}>
          <dt>Notering</dt>
          <dd><span className="mono">{listing.symbol} {listing.exchange}</span> · {listing.currency} ·{" "}
            {listing.quote_unit} {listing.currency} per koerspunt</dd>
        </Fragment>)}
        {eodhd.length === 0 && <><dt>EODHD-identifier</dt><dd>Geen</dd></>}
        {eodhd.map((identifier) => <Fragment key={identifier.id}>
          <dt>EODHD-identifier</dt>
          <dd><span className="mono">{identifier.code}</span> · geldig vanaf {formatDate(identifier.valid_from)}
            {identifier.valid_until && ` tot en met ${formatDate(identifier.valid_until)}`}</dd>
        </Fragment>)}
      </dl>
      <form onSubmit={submit} className="form-row name-form">
        <label htmlFor="security-name" className="field-label">Naam</label>
        <input
          id="security-name"
          name="name"
          value={draft}
          readOnly={saving}
          onChange={(event) => {
            setDraft(event.target.value);
            if (save.status === "saved") setSave({ status: "idle" });
          }}
        />
        <button type="submit" disabled={saving}>
          Opslaan
        </button>
      </form>
      {saving && <p role="status">Opslaan…</p>}
      {save.status === "saved" && <p role="status">Opgeslagen.</p>}
      {save.status === "error" && <p role="alert">Opslaan mislukt: {save.message}</p>}
      <details>
        <summary>Technische ID&apos;s</summary>
        <dl className="detail">
          <dt>Aandeel-ID</dt><dd><code>{security.id}</code></dd>
          <dt>Onderneming-ID</dt><dd><code>{security.company_id}</code></dd>
          {security.listings.map((listing) => <Fragment key={listing.id}>
            <dt>Notering-ID {listing.symbol} {listing.exchange}</dt><dd><code>{listing.id}</code></dd>
          </Fragment>)}
        </dl>
      </details>
      </div>
    </article>
  );
}
