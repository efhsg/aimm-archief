"use client";

import { useEffect, useRef, useState } from "react";

import { Empty, Loading } from "@/components/ui";
import { UnlockForm } from "@/components/unlock-form";
import {
  errorMessage,
  isUnauthorized,
  listBackups,
  requestBackup,
  requestRestore,
  type BackupJob,
  type BackupOverview,
} from "@/lib/api-client";

type ViewState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; overview: BackupOverview };

type ActionState = { status: "idle" } | { status: "sending" } | { status: "error"; message: string };

const POLL_MS = 2_000;

const KIND_LABEL: Record<BackupJob["kind"], string> = {
  daily: "Dagelijkse back-up",
  manual: "Back-up",
  restore: "Herstel",
};

function isOpen(job: BackupJob | undefined): boolean {
  return job?.status === "requested" || job?.status === "running";
}

function JobStatus({ job }: { job: BackupJob }) {
  const what = `${KIND_LABEL[job.kind]}${job.file ? ` (${job.file})` : ""}`;
  if (job.status === "failed") return <p role="alert">Mislukt: {what}. {job.message}</p>;
  const text = {
    requested: `${what} aangevraagd; wacht op de back-updienst…`,
    running: `${what} bezig…`,
    succeeded: `${what} gereed.${job.message ? ` ${job.message}` : ""}`,
  }[job.status];
  return <p role="status">{text}</p>;
}

// Beheermenu: back-up maken en herstellen. De back-updienst voert de aanvraag uit;
// zolang die open staat, leest de pagina elke 2 seconden opnieuw.
export function BackupsView() {
  const [view, setView] = useState<ViewState>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [locked, setLocked] = useState(false);
  const [action, setAction] = useState<ActionState>({ status: "idle" });
  const [confirming, setConfirming] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);

  useEffect(() => () => pending.current?.abort(), []);

  useEffect(() => {
    const controller = new AbortController();
    listBackups(controller.signal).then(
      (overview) => {
        if (!controller.signal.aborted) setView({ status: "ready", overview });
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) setLocked(true);
        else setView({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [attempt]);

  const latest = view.status === "ready" ? view.overview.jobs[0] : undefined;
  const busy = isOpen(latest) || action.status === "sending";

  useEffect(() => {
    if (!isOpen(latest)) return;
    const timer = setTimeout(() => setAttempt((current) => current + 1), POLL_MS);
    return () => clearTimeout(timer);
  }, [latest]);

  function send(run: (signal: AbortSignal) => Promise<BackupJob>) {
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    setConfirming(null);
    setAction({ status: "sending" });
    run(controller.signal).then(
      () => {
        if (controller.signal.aborted) return;
        setAction({ status: "idle" });
        setAttempt((current) => current + 1);
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) setLocked(true);
        else setAction({ status: "error", message: errorMessage(error) });
        setAttempt((current) => current + 1);
      },
    );
  }

  function reload() {
    setView({ status: "loading" });
    setAttempt((current) => current + 1);
  }

  if (locked) {
    return (
      <UnlockForm
        onUnlocked={() => {
          setLocked(false);
          reload();
        }}
      />
    );
  }

  return (
    <section aria-labelledby="backups-heading" className="card">
      <div className="card-h">
        <h2 id="backups-heading">Back-ups</h2>
        <button type="button" className="btn-primary" disabled={busy} onClick={() => send(requestBackup)}>
          Back-up maken
        </button>
      </div>
      <div className="card-b">
        <p className="muted">
          De database en de documenten. Dagelijks automatisch; van de database blijven de 30
          nieuwste back-ups bewaard. Herstellen zet alleen de database terug.
        </p>
        {action.status === "error" && <p role="alert">Aanvraag mislukt: {action.message}</p>}
        {latest && <JobStatus job={latest} />}

        {view.status === "loading" && <Loading>Back-ups laden…</Loading>}
        {view.status === "error" && (
          <div role="alert">
            <p>Back-ups laden mislukt: {view.message}</p>
            <button type="button" onClick={reload}>
              Opnieuw proberen
            </button>
          </div>
        )}
        {view.status === "ready" && view.overview.files.length === 0 && (
          <Empty title="Geen back-ups">Nog geen back-ups.</Empty>
        )}
        {view.status === "ready" && view.overview.files.length > 0 && <>
          <div className="table-box">
            <table className="table">
              <thead>
                <tr>
                  <th scope="col">Bestand</th>
                  <th scope="col">Gemaakt</th>
                  <th scope="col" className="num">Grootte</th>
                  <th scope="col">
                    <span className="visually-hidden">Actie</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {view.overview.files.map((file) => (
                  <tr key={file.name}>
                    <td>
                      <code>{file.name}</code>
                    </td>
                    <td>{new Date(file.created_at).toLocaleString("nl-NL")}</td>
                    <td className="num">{Math.ceil(file.size_bytes / 1024)} kB</td>
                    <td>
                      <button type="button" className="btn-sm" disabled={busy} onClick={() => setConfirming(file.name)}>
                        Herstellen
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="table-hint">Veeg opzij voor de hele tabel.</p>
        </>}

        {confirming && !busy && (
          <div role="dialog" aria-labelledby="restore-heading" className="confirm">
            <h3 id="restore-heading">Database herstellen</h3>
            <p>
              De database gaat terug naar <code>{confirming}</code>. Eerst wordt een back-up van
              de huidige stand gemaakt.
            </p>
            <button type="button" className="btn-danger" onClick={() => send((signal) => requestRestore(confirming, signal))}>
              Bevestig herstel
            </button>
            <button type="button" onClick={() => setConfirming(null)}>
              Annuleren
            </button>
          </div>
        )}
      </div>
    </section>
  );
}
