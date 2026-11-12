"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";

import { Badge } from "@/components/ui";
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

  return (
    <article>
      <h3>
        {title ?? <>{security.name}{security.is_fictitious && <FictitiousLabel />}</>}
      </h3>
      <form onSubmit={submit} className="form-row">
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
        <button type="submit" className="btn-primary" disabled={saving}>
          Opslaan
        </button>
      </form>
      {saving && <p role="status">Opslaan…</p>}
      {save.status === "saved" && <p role="status">Opgeslagen.</p>}
      {save.status === "error" && <p role="alert">Opslaan mislukt: {save.message}</p>}
      <dl className="detail">
        <dt>Onderneming</dt><dd>{security.company_name}</dd>
        <dt>ISIN</dt><dd className={security.isin ? "mono" : undefined}>{security.isin ?? "Niet van toepassing (fictief)"}</dd>
        <dt>Aandelenklasse</dt><dd>{security.share_class ?? "Niet van toepassing (fictief)"}</dd>
        <dt>ID</dt><dd><code>{security.id}</code></dd>
        <dt>Onderneming-ID</dt><dd><code>{security.company_id}</code></dd>
      </dl>
      {security.listings.map((listing) => <section key={listing.id} aria-label={`Notering ${listing.symbol} ${listing.exchange}`}>
      <h4>{listing.symbol} · {listing.exchange}</h4>
      <dl className="detail">
        <dt>Symbool</dt>
        <dd className="mono">{listing.symbol}</dd>
        <dt>Beurs</dt>
        <dd>{listing.exchange}</dd>
        <dt>Valuta</dt>
        <dd>{listing.currency}</dd>
        <dt>Koerseenheid</dt><dd>{listing.quote_unit} {listing.currency} per koerspunt</dd>
        <dt>Notering-ID</dt><dd><code>{listing.id}</code></dd>
      </dl>
      {listing.provider_identifiers.map((identifier) => <p key={identifier.id}>
        {identifier.provider}: <strong className="mono">{identifier.code}</strong> · geldig vanaf {identifier.valid_from}
        {identifier.valid_until ? ` tot en met ${identifier.valid_until}` : " (geen einddatum)"}
      </p>)}
      </section>)}
    </article>
  );
}
