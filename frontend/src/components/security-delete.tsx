"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState } from "react";

import { ConfirmBlock, Loading, formatDateTime } from "@/components/ui";
import { deleteSecurity, errorMessage, isUnauthorized, listBackups, type Security } from "@/lib/api-client";

// De laatste back-up voor de regel in het bevestigingsblok; `latest` null: er is er nog geen.
type BackupLine = { status: "loading" } | { status: "error" } | { status: "ready"; latest: string | null };

// De kaart onderaan Gegevens. Het blok noemt wat verdwijnt en wat een back-up terugzet, en
// "Definitief verwijderen" werkt pas bij de exact getypte naam. Na het verwijderen opent de
// aandelenlijst met een statusregel; een weigering (409) toont de reden en laat alles staan.
export function SecurityDelete({ security, onLocked }: { security: Security; onLocked: () => void }) {
  const router = useRouter();
  const heading = useId();
  const field = useId();
  const [open, setOpen] = useState(false);
  const [typed, setTyped] = useState("");
  const [backup, setBackup] = useState<BackupLine>({ status: "loading" });
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);
  // De ouder geeft per render een nieuwe functie; het laden hangt daar niet van af.
  const locked = useRef(onLocked);

  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  useEffect(() => () => pending.current?.abort(), []);

  // Leest de back-ups bij elk openen van het blok.
  useEffect(() => {
    if (!open) return;
    const controller = new AbortController();
    listBackups(controller.signal).then(
      (overview) => {
        if (controller.signal.aborted) return;
        const latest = overview.files.reduce<string | null>(
          (newest, file) => (newest === null || file.created_at > newest ? file.created_at : newest), null);
        setBackup({ status: "ready", latest });
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else setBackup({ status: "error" });
      },
    );
    return () => controller.abort();
  }, [open]);

  function close() {
    setOpen(false);
    setTyped("");
    setFailure(null);
    setBackup({ status: "loading" });
  }

  function remove() {
    if (busy || typed !== security.name) return;
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setFailure(null);
    deleteSecurity(security.id, controller.signal).then(
      () => {
        if (!controller.signal.aborted) router.push(`/?verwijderd=${encodeURIComponent(security.name)}`);
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        setBusy(false);
        if (isUnauthorized(error)) onLocked();
        else setFailure(errorMessage(error));
      },
    );
  }

  const toBeheer = <Link href="/beheer">Naar Beheer</Link>;
  return (
    <section aria-labelledby={heading} className="card">
      <div className="card-h"><h3 id={heading}>Aandeel verwijderen</h3></div>
      <div className="card-b">
        {!open && <button type="button" className="btn-danger" onClick={() => setOpen(true)}>Aandeel verwijderen</button>}
        {open && (
          <ConfirmBlock title={`${security.name} verwijderen?`} confirmLabel="Definitief verwijderen"
            confirmDisabled={busy || typed !== security.name} onConfirm={remove} onCancel={close}
            extra={<>
              {backup.status === "loading" && <Loading>Back-ups laden…</Loading>}
              {backup.status === "ready" && backup.latest !== null && <p>
                Laatste back-up: {formatDateTime(backup.latest)}. Een herstel zet de database terug;
                documentbestanden vragen een handmatige stap. {toBeheer}
              </p>}
              {backup.status === "ready" && backup.latest === null && <p>Er is nog geen back-up. {toBeheer}</p>}
              {backup.status === "error" && <p>Back-ups zijn niet geladen. {toBeheer}</p>}
              <div className="form-row">
                <label htmlFor={field} className="field-label">Typ de naam om te bevestigen</label>
                <input id={field} value={typed} readOnly={busy} autoComplete="off" spellCheck={false}
                  onChange={(event) => setTyped(event.target.value)} />
              </div>
              {busy && <p role="status">Verwijderen…</p>}
              {failure && <p role="alert">Verwijderen mislukt: {failure}</p>}
            </>}>
            <strong>{security.name}</strong> wordt definitief verwijderd, met alle documenten,
            notities, bedrijfsdata, boekjaren, waarnemingen, keuzes en snapshots. Dit kan niet
            ongedaan worden gemaakt.
          </ConfirmBlock>
        )}
      </div>
    </section>
  );
}
