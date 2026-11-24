"use client";

import { useEffect, useRef, useState } from "react";

import { useLock } from "@/components/lock-state";
import { ConfirmBlock, Empty, Loading, StatusLine, formatDateTime } from "@/components/ui";
import { UnlockForm } from "@/components/unlock-form";
import {
  errorMessage,
  isUnauthorized,
  listBackups,
  requestBackup,
  requestRestore,
  type BackupFile,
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

// De soort staat in de bestandsnaam van de back-updienst (`aimm-<tijd>-<soort>.dump`).
const FILE_KIND: Record<string, string> = {
  daily: "dagelijks",
  manual: "handmatig",
  "pre-restore": "voor herstel",
};

function fileKind(file: BackupFile): string {
  const kind = /-(daily|manual|pre-restore)\.dump$/.exec(file.name)?.[1];
  return (kind && FILE_KIND[kind]) ?? "onbekend";
}

function isOpen(job: BackupJob | undefined): boolean {
  return job?.status === "requested" || job?.status === "running";
}

function SchemaVersion({ file }: { file: BackupFile }) {
  if (file.schema_matches) return <span>schemaversie past · <span className="mono">{file.schema_version}</span></span>;
  return <span>
    Back-up {file.schema_version === null ? "onbekend" : <span className="mono">{file.schema_version}</span>}
    {" · Database "}{file.database_schema_version === null ? "onbekend" :
      <span className="mono">{file.database_schema_version}</span>}
  </span>;
}

// De melding van een aanvraag. Van een handeling in deze sessie letterlijk; een oudere
// taak (bij het openen nog open of mislukt) met haar tijdstip.
function JobStatus({ job, older = false }: { job: BackupJob; older?: boolean }) {
  const what = `${KIND_LABEL[job.kind]}${job.file ? ` (${job.file})` : ""}`;
  const at = older ? ` · ${formatDateTime(job.finished_at ?? job.requested_at)}` : "";
  if (job.status === "failed") return <p role="alert">Mislukt: {what}. {job.message}{at}</p>;
  const text = {
    requested: `${what} aangevraagd; wacht op de back-updienst…`,
    running: `${what} bezig…`,
    succeeded: `${what} gereed.${job.message ? ` ${job.message}` : ""}`,
  }[job.status];
  return <StatusLine>{text}{at}</StatusLine>;
}

// Bovenaan de kaart: de uitkomst van een eigen handeling, anders een open of mislukte
// laatste taak, anders de nieuwste back-up.
function Status({ overview, own }: { overview: BackupOverview; own: number | null }) {
  const ownJob = own === null ? undefined : overview.jobs.find((job) => job.id === own);
  if (ownJob) return <JobStatus job={ownJob} />;
  const latest = overview.jobs[0];
  if (latest && (isOpen(latest) || latest.status === "failed")) return <JobStatus job={latest} older />;
  const newest = overview.files[0];
  if (!newest) return null;
  return <StatusLine>Laatste back-up {formatDateTime(newest.created_at)} · {fileKind(newest)} · gereed</StatusLine>;
}

// Beheermenu: back-up maken en herstellen. De back-updienst voert de aanvraag uit;
// zolang die open staat, leest de pagina elke 2 seconden opnieuw.
export function BackupsView() {
  const { locked, lockOut } = useLock();
  const [view, setView] = useState<ViewState>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [action, setAction] = useState<ActionState>({ status: "idle" });
  const [own, setOwn] = useState<number | null>(null);
  const [selectedFile, setSelectedFile] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);

  useEffect(() => () => pending.current?.abort(), []);

  // Laadt bij het openen, bij elke poll en na ontgrendelen; een 401 vergrendelt.
  useEffect(() => {
    if (locked) return;
    const controller = new AbortController();
    listBackups(controller.signal).then(
      (overview) => {
        if (!controller.signal.aborted) setView({ status: "ready", overview });
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) lockOut();
        else setView({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [attempt, locked, lockOut]);

  const latest = view.status === "ready" ? view.overview.jobs[0] : undefined;
  const busy = isOpen(latest) || action.status === "sending";
  const confirming = view.status === "ready"
    ? view.overview.files.find((file) => file.name === selectedFile && file.schema_matches)
    : undefined;

  useEffect(() => {
    if (!isOpen(latest)) return;
    const timer = setTimeout(() => setAttempt((current) => current + 1), POLL_MS);
    return () => clearTimeout(timer);
  }, [latest]);

  function send(run: (signal: AbortSignal) => Promise<BackupJob>) {
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    setSelectedFile(null);
    setAction({ status: "sending" });
    run(controller.signal).then(
      (job) => {
        if (controller.signal.aborted) return;
        setOwn(job.id);
        setAction({ status: "idle" });
        setAttempt((current) => current + 1);
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) lockOut();
        else setAction({ status: "error", message: errorMessage(error) });
        setAttempt((current) => current + 1);
      },
    );
  }

  function reload() {
    setView({ status: "loading" });
    setAttempt((current) => current + 1);
  }

  if (locked) return <UnlockForm />;

  return <>
    <div className="page-head"><h1>Beheer</h1></div>
    <section aria-labelledby="backups-heading" className="card">
      <div className="card-h">
        <h2 id="backups-heading">Back-ups</h2>
        <button type="button" className="btn-primary" disabled={busy} onClick={() => send(requestBackup)}>
          Back-up maken
        </button>
      </div>
      {view.status === "ready" && <div className="card-status"><Status overview={view.overview} own={own} /></div>}
      <div className="card-b">
        {action.status === "error" && <p role="alert">Aanvraag mislukt: {action.message}</p>}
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
        {confirming && !busy && (
          <ConfirmBlock title={`Database herstellen naar ${formatDateTime(confirming.created_at)}?`}
            confirmLabel="Bevestig herstel" onCancel={() => setSelectedFile(null)}
            onConfirm={() => send((signal) => requestRestore(confirming.name, signal))}>
            Alles wat daarna in de database is vastgelegd, verdwijnt: onder meer notities,
            bevestigingen en snapshots. Eerst wordt een back-up van de huidige stand gemaakt.
            Documentbestanden blijven staan.
          </ConfirmBlock>
        )}
      </div>
      {view.status === "ready" && view.overview.files.length > 0 && (
        <div className="table-box">
          <table className="table table-stack backups-table" aria-labelledby="backups-heading">
            <thead>
              <tr>
                <th scope="col">Gemaakt</th>
                <th scope="col">Soort</th>
                <th scope="col">Bestand</th>
                <th scope="col" className="num">Grootte (kB)</th>
                <th scope="col">
                  Schemaversie en herstel
                </th>
              </tr>
            </thead>
            <tbody>
              {view.overview.files.map((file) => (
                <tr key={file.name} aria-current={confirming?.name === file.name && !busy ? "true" : undefined}>
                  <td className="backup-made">{formatDateTime(file.created_at)}</td>
                  <td>{fileKind(file)}</td>
                  <td className="mono">{file.name}</td>
                  <td className="num backup-size">{Math.ceil(file.size_bytes / 1024)}</td>
                  <td>
                    <div><SchemaVersion file={file} /></div>
                    {file.schema_matches && (
                      <button type="button" className="btn-sm" disabled={busy} onClick={() => setSelectedFile(file.name)}>
                        Herstellen
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="card-note">
        Dagelijks automatisch. Per soort blijven de 30 nieuwste databaseback-ups bewaard:
        dagelijks, handmatig en vóór herstel. Documenten worden apart gekopieerd.
        Herstellen zet alleen de database terug.
      </p>
    </section>
  </>;
}
