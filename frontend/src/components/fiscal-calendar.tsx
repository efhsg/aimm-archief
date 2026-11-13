"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  ApiError, confirmFiscalYear, errorMessage, getFiscalCalendar, isUnauthorized, type FiscalCalendar,
} from "@/lib/api-client";

export function FiscalCalendarStep({ securityId, revision, onLocked, onSaved }: {
  securityId: string; revision: string; onLocked: () => void; onSaved: () => void;
}) {
  const [calendar, setCalendar] = useState<FiscalCalendar | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reload, setReload] = useState(0);
  const [busy, setBusy] = useState(false);
  const callbacks = useRef({ onLocked, onSaved });
  useEffect(() => { callbacks.current = { onLocked, onSaved }; }, [onLocked, onSaved]);
  useEffect(() => {
    const controller = new AbortController();
    getFiscalCalendar(securityId, controller.signal).then((value) => {
      if (!controller.signal.aborted) setCalendar(value);
    }, (failure: unknown) => {
      if (controller.signal.aborted) return;
      if (isUnauthorized(failure)) callbacks.current.onLocked();
      else setError(errorMessage(failure));
    });
    return () => controller.abort();
  }, [securityId, revision, reload]);

  async function confirm(event: FormEvent<HTMLFormElement>, start: string, end: string) {
    event.preventDefault();
    if (busy) return;
    const label = String(new FormData(event.currentTarget).get("label") ?? "");
    setBusy(true); setError(null);
    try {
      await confirmFiscalYear(securityId, label, start, end, new AbortController().signal);
      setReload((value) => value + 1); callbacks.current.onSaved();
    } catch (failure) {
      if (isUnauthorized(failure)) callbacks.current.onLocked();
      else {
        setError(errorMessage(failure));
        if (failure instanceof ApiError && failure.status === 409) {
          setReload((value) => value + 1); callbacks.current.onSaved();
        }
      }
    } finally { setBusy(false); }
  }

  return <div aria-label="Boekjaarkalender">
    {error && <p role="alert">{error} <button onClick={() => setReload((value) => value + 1)}>Status opnieuw lezen</button></p>}
    {calendar?.calendar.length === 0 && <p>Er is nog geen boekjaarkalender. Bevestig een ESEF-jaarperiode met een eigen boekjaarlabel.</p>}
    {calendar?.proposals.map((proposal) => <form key={proposal.start + proposal.end}
      onSubmit={(event) => void confirm(event, proposal.start, proposal.end)}>
      <p>{proposal.start} tot en met {proposal.end} · rapportages {proposal.report_ids.join(", ")}</p>
      <label>Boekjaarlabel <input name="label" required placeholder="Bijvoorbeeld 2025" disabled={busy} /></label>
      <button disabled={busy} type="submit">Periode bevestigen</button>
    </form>)}
    {calendar?.proposals.length === 0 && <p>Er zijn nog geen bruikbare ESEF-jaarperioden beschikbaar om te bevestigen.
      {calendar.missing.includes("esef") ? <a href="#gegevens"> Bevestig de rapportage-identiteit.</a> :
        <a href="#bedrijfsdata"> Bekijk Bedrijfsdata.</a>}</p>}
  </div>;
}
