"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { conceptName, PARTS, type Part, type TodoPoint } from "@/components/dossier-overview";
import type { CompanyFacts } from "@/components/dossier-setup";
import {
  Badge, Fold, LoadError, Loading, Question, formatDate, formatDateTime, formatMultiple, formatPercent, formatTime,
} from "@/components/ui";
import {
  ACTIVITY_CHANGED, errorMessage, isUnauthorized, latestReportSearch, startExtraction,
  startFigures, startFirstAnalysis, startRecommendation, startReportSearch, type Activity, type ActivityTask,
} from "@/lib/api-client";

export function useActivityRead<T>(read: (signal: AbortSignal) => Promise<T>, busy: (data: T) => boolean, {
  locked, onLocked, securityId, localBusy = false,
}: { locked: boolean; onLocked: () => void; securityId?: string; localBusy?: boolean }) {
  const [data, setData] = useState<T | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);
  const serverBusy = useRef(false);
  const refresh = useCallback(() => setRevision((value) => value + 1), []);
  useEffect(() => {
    if (locked) return;
    const changed = (event: Event) => {
      if (securityId === undefined || (event as CustomEvent<string>).detail === securityId) refresh();
    };
    window.addEventListener(ACTIVITY_CHANGED, changed);
    window.addEventListener("focus", refresh);
    return () => {
      window.removeEventListener(ACTIVITY_CHANGED, changed);
      window.removeEventListener("focus", refresh);
    };
  }, [locked, refresh, securityId]);
  useEffect(() => {
    if (locked) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function load() {
      try {
        const value = await read(controller.signal);
        if (controller.signal.aborted) return;
        setData(value);
        setFailure(null);
        serverBusy.current = busy(value);
      } catch (error) {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) { onLocked(); return; }
        setFailure(errorMessage(error));
      }
      if (localBusy || serverBusy.current) timer = setTimeout(() => void load(), 3000);
    }
    void load();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [locked, onLocked, read, busy, revision, localBusy]);
  return { data, failure, refresh };
}

export function activityBusy(value: Activity) {
  return value.taken.some((taak) => taak.status === "bezig");
}

const TAB: Record<ActivityTask["soort"], Part> = {
  "Bedrijfsdata importeren": "bedrijfsdata",
  "Marktgegevens aanvullen": "bedrijfsdata",
  "Documenten zoeken": "documenten",
  "Documenten lezen": "documenten",
  "Eerste analyse opstellen": "analyse",
  "Aanbeveling opstellen": "analyse",
};

function tabName(taak: ActivityTask) {
  return PARTS.find((part) => part.id === TAB[taak.soort])!.label;
}

export const ACTIVITY_HREF = "#overzicht/activiteit";
const IMPORT = "Bedrijfsdata importeren";

function localTasks(data: Activity | null, company: CompanyFacts | undefined): ActivityTask[] {
  const taken = data?.taken ?? [];
  if (!company?.running) return taken;
  const previous = taken.find((taak) => taak.soort === IMPORT);
  const local: ActivityTask = {
    ...previous, soort: IMPORT, status: "bezig", gestart: company.startedAt,
    geeindigd: null, uitkomst: null, reden: null, gevolg: null, datasets: [],
    nieuwer_dan_snapshot: previous?.nieuwer_dan_snapshot ?? false, extractie: false,
  };
  return [local, ...taken.filter((taak) => taak.soort !== IMPORT)];
}

export function activityOverview(data: Activity | null, company: CompanyFacts | undefined) {
  const taken = localTasks(data, company);
  const failedParts = taken.filter((taak) => taak.status === "mislukt").map((taak) => TAB[taak.soort]);
  const stalePoint: TodoPoint | null = data?.snapshot_verouderd && data.snapshot_tijdstip ? {
    key: "activiteit|snapshot", part: "snapshots", what: "Snapshot", mono: false,
    status: "verouderd", reason: `Na het laatste snapshot (${formatDateTime(data.snapshot_tijdstip)}) kwamen nieuwe gegevens.`,
  } : null;
  return { failedParts, stalePoint, attention: failedParts.length > 0 || taken.some((taak) => taak.status === "bezig") };
}

export function ActivityStatus({ data, company }: { data: Activity | null; company?: CompanyFacts }) {
  const taken = localTasks(data, company);
  const bezig = taken.filter((taak) => taak.status === "bezig").length;
  const failed = taken.filter((taak) => taak.status === "mislukt");
  if (bezig === 0 && failed.length === 0) return null;
  return <div className="activity-status card card-b" role="status">
    {bezig > 0 && <span><Badge>bezig</Badge> AIMM werkt aan {bezig} {bezig === 1 ? "taak" : "taken"}.</span>}
    {failed.map(({ soort }) => <span key={soort}><Badge>mislukt</Badge> {soort} mislukt.</span>)}
    <a className="btn btn-sm" href={ACTIVITY_HREF}>Naar Activiteit</a>
  </div>;
}

function resultLink(taak: ActivityTask) {
  if (!taak.resultaat_id || taak.status !== "klaar") return null;
  const part = TAB[taak.soort];
  return <a className="btn btn-sm" href={`#${part}/${encodeURIComponent(taak.resultaat_id)}`}>
    {part === "documenten" ? `${taak.resultaat_naam ?? "Document"} openen` : "Analyse openen"}
  </a>;
}

export function formatMarketValue(item: NonNullable<ActivityTask["marktwaarde"]>) {
  const number = item.eenheid === "fractie" ? formatPercent(item.waarde, 1, 2)
    : item.eenheid === "verhouding" ? formatMultiple(item.waarde) : item.waarde;
  return `${conceptName(item.begrip)} ${number} (${item.bron}${item.peildatum ? `, ${formatDate(item.peildatum)}` : ""})`;
}

type ImportRetry = (parts: ActivityTask["datasets"] | ["markt"]) => void;

function Retry({ taak, securityId, onLocked, onImport }: {
  taak: ActivityTask; securityId: string; onLocked: () => void; onImport: ImportRetry;
}) {
  const [failure, setFailure] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [confirm, setConfirm] = useState<string | null>(null);
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);

  async function retry(confirmed = false) {
    if (request.current) return;
    if (taak.soort === IMPORT || taak.soort === "Marktgegevens aanvullen") {
      onImport(taak.soort === IMPORT ? taak.datasets : ["markt"]);
      return;
    }
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setFailure(null);
    const signal = controller.signal;
    try {
      switch (taak.soort) {
        case "Documenten zoeken": {
          if (!confirmed) {
            const latest = await latestReportSearch(securityId, signal);
            if (latest?.status === "bezig") { setConfirm(latest.started_at); return; }
          }
          await startReportSearch(securityId, signal);
          break;
        }
        case "Documenten lezen":
          if (taak.resultaat_id) {
            await (taak.extractie ? startExtraction : startFigures)(securityId, taak.resultaat_id, signal);
          }
          break;
        case "Eerste analyse opstellen":
          await startFirstAnalysis(securityId, taak.horizon ?? 5, signal);
          break;
        case "Aanbeveling opstellen":
          if (taak.resultaat_id) await startRecommendation(securityId, taak.resultaat_id, signal);
          break;
      }
    } catch (error) {
      if (!signal.aborted) {
        if (isUnauthorized(error)) onLocked();
        else setFailure(errorMessage(error));
      }
    } finally {
      request.current = null;
      if (!signal.aborted) setBusy(false);
    }
  }

  return <>
    <div className="activity-actions">
      <button type="button" className="btn-sm" disabled={busy || confirm !== null} onClick={() => void retry()}>
        Opnieuw proberen
      </button>
      <a className="btn btn-sm" href={`#${TAB[taak.soort]}`}>Naar {tabName(taak)}</a>
    </div>
    {confirm && <Question ask={{
      label: "Opnieuw ophalen",
      text: `Er loopt al een zoekrun (gestart ${formatDateTime(confirm)}). Een nieuwe zoekrun vervangt die. Doorgaan?`,
      confirm: "Opnieuw ophalen", cancel: "Annuleren", onConfirm: () => void retry(true),
    }} onClose={() => setConfirm(null)} />}
    {failure && <p role="alert">{failure}</p>}
  </>;
}

const PRIORITY = { mislukt: 0, bezig: 1, klaar: 2, onvolledig: 2, "nog niet gestart": 2 };

export function ActivityCard({ data, failure, refresh, company, securityId, onLocked, onImport, requested }: {
  data: Activity | null; failure: string | null; refresh: () => void; company?: CompanyFacts;
  securityId: string; onLocked: () => void; onImport: ImportRetry; requested: boolean;
}) {
  const [clock, setClock] = useState(() => Date.now());
  const running = company?.running || (data !== null && activityBusy(data));
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => setClock(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [running]);
  const taken = localTasks(data, company).toSorted((a, b) => PRIORITY[a.status] - PRIORITY[b.status]);
  const first = taken[0];
  const attention = first?.status === "mislukt" || first?.status === "bezig" ? first.status : null;
  const newest = taken.map((taak) => ({ taak, tijd: taak.geeindigd ?? taak.gestart }))
    .filter((entry) => entry.tijd != null).sort((a, b) => Date.parse(b.tijd!) - Date.parse(a.tijd!))[0];
  const incomplete = taken.filter((taak) => taak.status === "onvolledig");
  const summary = attention && first ? first.soort : [
    "Niets bezig, niets mislukt",
    ...incomplete.map((taak) => `${taak.soort} onvolledig`),
    data?.snapshot_verouderd ? "nieuwe gegevens na het laatste snapshot"
      : incomplete.length === 0 && newest?.tijd ? `laatste: ${newest.taak.soort}, ${formatTime(newest.tijd)}` : null,
  ].filter(Boolean).join(" · ");
  return <div id="activiteit" className={incomplete.length > 0 && !attention ? "activity activity-incomplete" : "activity"} tabIndex={-1}>
    <Fold title="Activiteit" line={data || attention ? summary : ""} badge={attention}
      auto={requested || attention !== null || failure !== null} followAuto reset={0}>
      {failure && <LoadError onRetry={refresh}>Activiteit lezen mislukt: {failure}</LoadError>}
      {!data && !failure && taken.length === 0 && <Loading>Activiteit laden…</Loading>}
      <ul className="rows activity-rows">
        {taken.map((taak) => {
          const time = taak.geeindigd ?? taak.gestart;
          const minutes = taak.gestart ? Math.max(0, Math.floor((clock - Date.parse(taak.gestart)) / 60000)) : null;
          const detail = taak.marktwaarde ? formatMarketValue(taak.marktwaarde) : taak.uitkomst;
          return <li key={taak.soort} className={taak.status === "mislukt" ? "activity-failed" : undefined}>
            <div className="activity-task">
              <strong>{taak.soort}</strong> <Badge>{taak.status}</Badge>
              {time && <time dateTime={time}>
                {taak.status === "bezig" && minutes !== null ? `${minutes} min` : formatTime(time)}
              </time>}
            </div>
            {taak.status === "nog niet gestart" && <p className="muted">{taak.soort === "Marktgegevens aanvullen"
              ? "Start na de import." : `Start jij in ${tabName(taak)}.`}</p>}
            {detail && <p>{detail}</p>}
            {taak.status === "mislukt" && <p className="activity-reason">{taak.reden ?? "Geen reden opgeslagen."}</p>}
            {taak.status === "onvolledig" && taak.reden && <p>{taak.reden}</p>}
            {taak.gevolg && <p><strong>Gevolg:</strong> {taak.gevolg}</p>}
            {taak.soort === IMPORT && company?.running && <>
              {company.waitingForImport && <p>Er loopt al een import. AIMM gaat verder zodra het importslot vrijkomt.</p>}
              <ul className="setup-progress" aria-label="Voortgang van de import">
                {company.parts.map((part) => <li key={part.key}><span>{part.name}</span>
                  {part.state === "overgeslagen" || part.state === "wacht"
                    ? <span className="muted">{part.state}{part.error && ` · ${part.error}`}</span>
                    : <Badge>{part.state}</Badge>}</li>)}
              </ul>
            </>}
            {(taak.status === "mislukt" || taak.status === "onvolledig") &&
              <Retry taak={taak} securityId={securityId} onLocked={onLocked} onImport={onImport} />}
            {resultLink(taak)}
            {taak.nieuwer_dan_snapshot && data?.snapshot_tijdstip && <p className="activity-stale">
              <Badge>verouderd</Badge> Het laatste snapshot ({formatDateTime(data.snapshot_tijdstip)}) is ouder dan deze gegevens.{" "}
              <a className="btn btn-sm" href="#snapshots">Snapshot maken</a>
            </p>}
          </li>;
        })}
      </ul>
    </Fold>
  </div>;
}
