"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";

import { useLock } from "@/components/lock-state";
import { errorMessage, unlock } from "@/lib/api-client";

type Status = { state: "idle" } | { state: "busy" } | { state: "error"; message: string };

// Ontgrendelscherm. De sleutel gaat alleen in het verzoek mee: het formulier leegt
// zijn veld direct en bewaart de waarde nergens; de API zet een HttpOnly-cookie.
// Na ontgrendelen geldt de gedeelde stand weer als open; de pagina laadt dan zelf opnieuw.
export function UnlockForm() {
  const { unlocked } = useLock();
  const [status, setStatus] = useState<Status>({ state: "idle" });
  const pending = useRef<AbortController | null>(null);

  useEffect(() => () => pending.current?.abort(), []);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const key = new FormData(form).get("key");
    form.reset();
    if (typeof key !== "string" || key === "") return;

    const controller = new AbortController();
    pending.current = controller;
    setStatus({ state: "busy" });
    unlock(key, controller.signal).then(
      () => {
        if (!controller.signal.aborted) unlocked();
      },
      (error: unknown) => {
        if (!controller.signal.aborted) setStatus({ state: "error", message: errorMessage(error) });
      },
    );
  }

  return (
    <section aria-labelledby="unlock-heading" className="card unlock-card">
      <div className="card-b">
        <h2 id="unlock-heading">Ontgrendelen</h2>
        <p className="muted">
          De sleutel staat als <code>AIMM_API_KEY</code> in de <code>.env</code> van deze installatie.
        </p>
        {status.state === "busy" && <p role="status">Ontgrendelen…</p>}
        {status.state === "error" && <p role="alert">Ontgrendelen mislukt: {status.message}</p>}
        <form onSubmit={submit} className="unlock-form">
          <label htmlFor="api-key" className="field-label">API-sleutel</label>
          <input id="api-key" name="key" type="password" autoComplete="off" required />
          <button type="submit" className="btn-primary" disabled={status.state === "busy"}>
            Ontgrendelen
          </button>
        </form>
      </div>
    </section>
  );
}
