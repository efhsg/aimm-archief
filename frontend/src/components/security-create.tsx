"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { UnlockForm } from "@/components/unlock-form";
import { createSecurity, errorMessage, isUnauthorized, type CreateSecurityRequest } from "@/lib/api-client";

export function SecurityCreate() {
  const router = useRouter();
  const [listingCount, setListingCount] = useState(1);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [locked, setLocked] = useState(false);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);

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
      if (isUnauthorized(error)) setLocked(true);
      else setMessage(errorMessage(error));
      setSaving(false);
    }
  }

  return <>
    {locked && <UnlockForm onUnlocked={() => setLocked(false)} />}
    <form onSubmit={submit} className="create-security" hidden={locked}>
      <fieldset disabled={saving}>
        <legend>Effect</legend>
        <label>Onderneming<input name="company_name" required maxLength={200} /></label>
        <label>Naam aandeel<input name="name" required maxLength={200} /></label>
        <label>ISIN<input name="isin" required maxLength={12} /></label>
        <label>Aandelenklasse<input name="share_class" required maxLength={200} /></label>
      </fieldset>
      {Array.from({ length: listingCount }, (_, index) => <fieldset key={index} disabled={saving}>
        <legend>Notering {index + 1}</legend>
        <label>Beurs (MIC)<input name={`${index}-exchange`} required maxLength={4} /></label>
        <label>Ticker<input name={`${index}-symbol`} required maxLength={200} /></label>
        <label>Noteringsvaluta (ISO 4217)<input name={`${index}-currency`} required maxLength={3} /></label>
        <label>Koerseenheid<input name={`${index}-quote_unit`} required type="number" min="0.00000001" step="any" defaultValue="1" /></label>
        <p className="muted">Valuta-eenheden per koerspunt: 1 voor hele valuta, 0,01 voor pence in GBP.</p>
        <details><summary>Leveranciersidentifier (optioneel)</summary>
          <label>Leverancier<input name={`${index}-provider`} maxLength={200} /></label>
          <label>Leverancierscode<input name={`${index}-code`} maxLength={200} /></label>
          <label>Geldig vanaf<input name={`${index}-valid_from`} type="date" /></label>
          <label>Geldig tot en met<input name={`${index}-valid_until`} type="date" /></label>
        </details>
      </fieldset>)}
      <button type="button" disabled={saving} onClick={() => setListingCount((count) => count + 1)}>Notering toevoegen</button>{" "}
      {listingCount > 1 && <button type="button" disabled={saving} onClick={() => setListingCount((count) => count - 1)}>Laatste notering verwijderen</button>}{" "}
      <button type="submit" disabled={saving}>Aandeel aanmaken</button>
      {saving && <p role="status">Aandeel opslaan…</p>}
      {message && <p role="alert">Aanmaken mislukt: {message}</p>}
    </form>
  </>;
}
