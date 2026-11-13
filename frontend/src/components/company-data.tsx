"use client";

import { useEffect, useRef, useState } from "react";
import type { PartReport, TodoPoint } from "@/components/dossier-overview";
import type { CompanyFacts } from "@/components/dossier-setup";
import { Loading } from "@/components/ui";
import {
  ApiError, errorMessage, getCompanyData, getImportAvailability, getReports, importDataset,
  importReports, isUnauthorized, type DatasetStatus, type ReportsStatus, type Security,
} from "@/lib/api-client";

const PARTS = ["eod", "div", "splits", "fundamentals", "esef"] as const;
type Part = typeof PARTS[number];
const LABEL: Record<Part, string> = {
  eod: "Koersen (eod, 5 jaar tot importdatum)", div: "Dividenden (vanaf 2016)",
  splits: "Splitsingen (geleverde historie, zonder periodefilter)",
  fundamentals: "Fundamentals (financiële waarnemingen en aandelenstanden; geleverde jaar- en kwartaalperioden)",
  esef: "ESEF (laatste vijf beschikbare afgesloten boekjaren; geselecteerde xBRL-JSON)",
};
type Outcome = "geslaagd" | "actueel" | "deels mislukt" | "mislukt" | "geblokkeerd" |
  "niet uitgevoerd" | "Importeren…" | "Uitkomst onbekend";
type Result = { outcome: Outcome; reason?: string; needsRead?: boolean };
type Local = { datasets: DatasetStatus[]; available: boolean; reports: ReportsStatus | null };

// De unieke geldige bronidentifier van vandaag en de notering waaronder die staat; de
// import van de API kiest dezelfde notering.
function source(security: Security, provider: string): { code: string; listingId: string } | null {
  const today = new Date().toISOString().slice(0, 10);
  const identifiers = security.listings.flatMap((listing) => listing.provider_identifiers
    .filter((item) => item.provider === provider && item.valid_from <= today &&
      (item.valid_until === null || today <= item.valid_until))
    .map((item) => ({ code: item.code, listingId: listing.id })));
  return identifiers.length === 1 ? identifiers[0] ?? null : null;
}

const NAME: Record<DatasetStatus["dataset"], string> = {
  eod: "Koersen", div: "Dividenden", splits: "Splitsingen", fundamentals: "Fundamentals",
};

// Te doen per oorzaak: zonder EODHD-identifier alleen dat punt; anders één punt voor alle
// datasets die niet actueel zijn, met hun namen en de laatste leveranciersfout.
function points(local: Local, eodhd: string | null, sourceListing: string | null): TodoPoint[] {
  if (eodhd === null) {
    return [{ key: "gegevens|eodhd", part: "gegevens", mono: false, what: "EODHD-identifier",
      status: "ontbreekt", reason: "Alleen vast te leggen bij het aanmaken van een aandeel.", link: false }];
  }
  const open = local.datasets.filter((d) => d.listing_id === sourceListing && d.freshness !== "current");
  if (open.length === 0) return [];
  const names = (freshness: DatasetStatus["freshness"]) =>
    [...new Set(open.filter((d) => d.freshness === freshness).map((d) => NAME[d.dataset]))];
  const missing = names("missing");
  const stale = names("stale");
  const failure = open.flatMap((d) => d.last_failure ? [d.last_failure] : [])
    .sort((a, b) => b.fetched_at.localeCompare(a.fetched_at))[0];
  const reason = !local.available ? "De EODHD-sleutel ontbreekt in de API." : [
    missing.length > 0 ? `Ontbreekt: ${missing.join(", ")}.` : "",
    stale.length > 0 ? `Verouderd: ${stale.join(", ")}.` : "",
    failure?.error ? `Laatste fout: ${failure.error}` : "",
  ].filter(Boolean).join(" ");
  return [{ key: "bedrijfsdata|datasets", part: "bedrijfsdata", mono: false, what: "Bedrijfsdata",
    status: missing.length > 0 ? "ontbreekt" : "verouderd", reason }];
}

// De stand voor Inrichten: elke dataset met een geslaagde import en een geldige ESEF-import.
// Alleen de notering met de EODHD-identifier telt; de import vult geen andere notering.
function facts(local: Local, eodhd: string | null, esef: string | null, sourceListing: string | null): CompanyFacts {
  const esefImports = (local.reports?.imports ?? []).filter((r) => r.outcome !== "failed");
  const datasets = local.datasets.filter((d) => d.listing_id === sourceListing);
  const times = [...datasets.flatMap((d) => d.last_success ? [d.last_success.fetched_at] : []),
    ...esefImports.map((r) => r.fetched_at)].sort();
  return {
    eodhd, esef: esef !== null, keyMissing: !local.available, lastImport: times.at(-1) ?? null,
    imported: datasets.length > 0 && datasets.every((d) => d.last_success !== null) && esefImports.length > 0,
  };
}

export function CompanyData({ security, onLocked, onReport, onChanged, onIdentity }: {
  security: Security; onLocked: () => void; onReport?: (report: PartReport) => void;
  onChanged?: () => void; onIdentity?: () => void;
}) {
  const [local, setLocal] = useState<Local | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [results, setResults] = useState<Partial<Record<Part, Result>>>({});
  const [busy, setBusy] = useState(false);
  const [handled, setHandled] = useState<number | null>(null);
  // De stand voor Inrichten, bij de lezing (`request`) waaruit ze komt: tijdens een (her)lezing
  // geldt de vorige stand niet ("reading"), na een leesfout is ze onbekend ("failed") tot een
  // volgende geslaagde lezing. Een andere identiteit start een nieuwe lezing.
  const [readState, setReadState] = useState<{ request: string; value: "reading" | "read" | "failed" } | null>(null);
  const pending = useRef(false);
  const callbacks = useRef({ onLocked, onReport, onChanged });
  useEffect(() => { callbacks.current = { onLocked, onReport, onChanged }; }, [onLocked, onReport, onChanged]);
  const listing = security.listings[0];
  const listingLabel = listing ? `${listing.symbol} ${listing.exchange}` : security.name;
  const esef = source(security, "esef")?.code ?? null;
  const eodhdSource = source(security, "eodhd");
  const eodhd = eodhdSource?.code ?? null;
  const eodhdListing = eodhdSource?.listingId ?? null;
  const request = `${security.id}|${esef ?? ""}|${eodhd ?? ""}`;
  const reading = readState?.request === request ? readState.value : "reading";
  const setReading = (value: "reading" | "read" | "failed") => setReadState({ request, value });

  async function read(signal: AbortSignal): Promise<Local> {
    const [datasets, available, reports] = await Promise.all([
      getCompanyData(security.id, signal), getImportAvailability(security.id, signal),
      esef ? getReports(security.id, signal) : Promise.resolve(null),
    ]);
    return { datasets, available, reports };
  }
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const value = await read(controller.signal);
        if (!controller.signal.aborted) { setLocal(value); setError(null); setReading("read"); }
      } catch (failure) {
        if (controller.signal.aborted) return;
        if (isUnauthorized(failure)) callbacks.current.onLocked();
        else unread(failure);
      }
    }
    void load();
    return () => controller.abort();
    // Identiteitsbevestiging herberekent de mogelijkheden, zonder import.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [security.id, esef, eodhd]);

  useEffect(() => {
    if (reading === "failed") callbacks.current.onReport?.({ points: [], failed: true });
    else if (local) callbacks.current.onReport?.({ points: points(local, eodhd, eodhdListing),
      data: facts(local, eodhd, esef, eodhdListing), loading: reading === "reading" });
    // Nog niets gelezen (ook na opnieuw monteren): een eerder doorgegeven stand geldt niet.
    else callbacks.current.onReport?.({ points: [], loading: true });
  }, [local, reading, eodhd, esef, eodhdListing]);

  function blocked(part: Part): string | undefined {
    if (part === "esef") return esef ? undefined : "Geen geldige ESEF-identifier";
    if (!eodhd) return "Geen geldige EODHD-identifier";
    if (!local?.available) return "EODHD-sleutel ontbreekt in de API";
  }

  // Na een leesfout is de stand onbekend: het overzicht toont dan geen oude stappen of punten.
  function unread(failure: unknown) {
    setError(errorMessage(failure));
    setReading("failed");
  }

  async function reread(part?: Part) {
    setError(null);
    setReading("reading");
    try {
      const value = await read(new AbortController().signal);
      setLocal(value);
      setReading("read");
      // Een oud succes bewijst de afloop van een nieuwe poging niet. Houd onbekend
      // zichtbaar; alleen de blokkade voor een expliciete volgende poging wordt opgeheven.
      setResults((old) => Object.fromEntries(Object.entries(old).map(([key, result]) =>
        [key, !part || key === part ? { ...result, needsRead: false } : result])));
      callbacks.current.onChanged?.();
    } catch (failure) {
      if (isUnauthorized(failure)) callbacks.current.onLocked();
      else unread(failure);
    }
  }

  async function run(parts: readonly Part[]) {
    if (pending.current || !local) return;
    pending.current = true;
    setBusy(true); setError(null); setHandled(0);
    const initial = Object.fromEntries(PARTS.map((p) => [p, parts.includes(p)
      ? { outcome: "niet uitgevoerd" as const } : results[p]]));
    setResults(initial);
    let count = 0;
    let current = local;
    try {
      for (const part of parts) {
        const reason = blocked(part);
        if (reason) {
          setResults((old) => ({ ...old, [part]: { outcome: "geblokkeerd", reason } }));
          setHandled(++count); continue;
        }
        setResults((old) => ({ ...old, [part]: { outcome: "Importeren…" } }));
        try {
          let result: Result;
          if (part === "esef") {
            const response = await importReports(security.id, new AbortController().signal);
            const failures = response.outcomes.filter((o) => o.error || o.record?.outcome === "failed");
            result = { outcome: response.outcomes.length === 0 ? "mislukt" : failures.length
              ? failures.length === response.outcomes.length ? "mislukt" : "deels mislukt"
              : response.outcomes.every((o) => o.record === null) ? "actueel" : "geslaagd",
              reason: response.message ?? failures.map((o) => o.error ?? o.record?.error).join("; ") };
          } else {
            const status = await importDataset(security.id, part, new AbortController().signal);
            const before = current.datasets.find((d) =>
              d.dataset === status.dataset && d.listing_id === status.listing_id);
            const failed = status.last_failure && status.last_failure.id !== before?.last_failure?.id;
            result = { outcome: failed ? "mislukt" :
              status.last_success?.id === before?.last_success?.id
                ? "actueel" : "geslaagd", reason: failed ? status.last_failure?.error ?? undefined : undefined };
          }
          setResults((old) => ({ ...old, [part]: result }));
          setHandled(++count);
        } catch (failure) {
          if (isUnauthorized(failure)) { callbacks.current.onLocked(); break; }
          const known = failure instanceof ApiError && failure.kind === "http" &&
            failure.status !== undefined && failure.status < 500;
          const supplier = failure instanceof ApiError && failure.status === 503 && failure.kind === "http";
          const uncertain = !known && !supplier;
          setResults((old) => ({ ...old, [part]: { outcome: uncertain ? "Uitkomst onbekend" : "mislukt",
            reason: errorMessage(failure), needsRead: uncertain || (failure instanceof ApiError && failure.status === 409) } }));
          setHandled(++count);
          if (uncertain) { await reread(part); break; }
          if (failure instanceof ApiError && [404, 409].includes(failure.status ?? 0)) break;
          // Onafhankelijke leveranciersfouten houden andere onderdelen niet tegen.
        }
        // De POST-uitkomst staat vast. Een leesfout verandert die niet en telt niet opnieuw.
        setReading("reading");
        try {
          current = await read(new AbortController().signal);
          setLocal(current);
          setReading("read");
          callbacks.current.onChanged?.();
        } catch (failure) {
          setResults((old) => ({ ...old, [part]: { ...old[part]!, needsRead: true } }));
          if (isUnauthorized(failure)) callbacks.current.onLocked();
          else unread(failure);
          break;
        }
      }
    } finally { pending.current = false; setBusy(false); }
  }

  const retry = PARTS.filter((p) => results[p] &&
    ["mislukt", "deels mislukt", "geblokkeerd"].includes(results[p]!.outcome) &&
    !results[p]?.needsRead && !blocked(p));
  const complete = PARTS.every((p) => ["geslaagd", "actueel"].includes(results[p]?.outcome ?? ""));
  return <section aria-label="Bedrijfsdata" className="card">
    <div className="card-h"><h3>Bedrijfsdata</h3></div><div className="card-b">
      <p>Een geslaagde import betekent dat AIMM gegevens heeft opgeslagen. Controleer in Bevestiging
        welke gegevens bruikbaar zijn of aandacht vragen.</p>
      <a href="#bevestiging" onClick={() => callbacks.current.onChanged?.()}>Gegevens controleren</a>
      {!local && !error && <Loading>Bedrijfsdata laden…</Loading>}
      {error && <p role="alert">{error}</p>}
      <button disabled={busy} onClick={() => void reread()}>Status opnieuw lezen</button>
      {local && <>
        <p><button disabled={busy || PARTS.every((p) => !!blocked(p)) ||
          PARTS.some((p) => results[p]?.needsRead)} onClick={() => void run(PARTS)}>Alle bedrijfsdata importeren</button></p>
        {PARTS.every((p) => !!blocked(p)) && <p>Bevestig eerst een bronidentifier; voor EODHD is ook de API-sleutel nodig.</p>}
        {handled !== null && <p role="status">Afgehandeld: {handled} van 5</p>}
        {!busy && handled !== null && <p>{complete ? "De afgesproken import is afgerond." :
          "De import is niet volledig afgerond; bekijk de uitkomsten per onderdeel."}</p>}
        {!busy && handled !== null && <p aria-label="Samenvatting import">
          {PARTS.map((part) => `${part === "esef" ? "ESEF" : part}: ${results[part]?.outcome ?? "niet uitgevoerd"}`).join(" · ")}
        </p>}
        {retry.length > 0 && <button disabled={busy} onClick={() => void run(retry)}>
          Mislukte onderdelen opnieuw proberen: {retry.join(", ")}</button>}
        <div className="table-box" tabIndex={0} role="region"
          aria-label={`Tabel ${listingLabel} verschuiven`}>
          <table className="table" aria-label={`Bedrijfsdata ${listingLabel}`}>
          <thead><tr><th>Dataset en bereik</th><th>Ophaaltijd, feiten en actualiteit</th>
            <th>Uitkomst</th><th>Voorwaarden</th><th>Handeling</th></tr></thead>
          <tbody>{PARTS.map((part) => <tr key={part}><th scope="row">{LABEL[part]}</th>
            <td>
              {part !== "esef" ? local.datasets.filter((d) => d.dataset === part).map((d) => <div key={d.listing_id}>
                {d.last_success ? <>{d.last_success.fetched_at} · {d.last_success.outcome} · {d.last_success.fact_count} feiten
                  · {d.freshness === "current" ? "actueel" : "verouderd"} {d.current_until ?? ""}
                  · opgeslagen bereik {d.stored_from ?? "geen waarnemingen"} – {d.stored_until ?? "geen waarnemingen"}</>
                  : "Nog niet geïmporteerd"}
                {d.last_failure && <p>Laatste fout ({d.last_failure.fetched_at}): {d.last_failure.error}</p>}
              </div>) : <>
                {local.reports?.imports.length === 0 && <p>Nog geen rapportages geïmporteerd</p>}
                {local.reports?.imports.map((r) => <p key={r.id}>Rapportage {r.report.source_id} · boekjaar tot {r.report.period_end}
                  · {r.fetched_at} · {r.outcome} · {r.fact_count} feiten
                  · {(local.reports?.current_until[r.report.source_id] ?? "") > new Date().toISOString()
                    ? "actueel" : "verouderd"} tot {local.reports?.current_until[r.report.source_id]}</p>)}
                {local.reports?.attempts.filter((r) => r.outcome === "failed").map((r) =>
                  <p key={r.id}>Rapportage {r.report.source_id} · laatste fout ({r.fetched_at}): {r.error}</p>)}
              </>}
            </td><td>
              <p role="status">{results[part]?.outcome ?? (blocked(part) ? "geblokkeerd" : "niet uitgevoerd")}
                {results[part]?.reason && <> · {results[part]?.reason}</>}</p>
            </td><td>
              {blocked(part) && <p>{blocked(part)}</p>}
            </td><td>
              <button disabled={busy || !!blocked(part) || results[part]?.needsRead}
                onClick={() => void run([part])}>{results[part] ? "Opnieuw proberen" : "Importeren"}</button>
              {part === "esef" && !esef && <a href="#gegevens" onClick={onIdentity}>Rapportage-identiteit zoeken</a>}
              {results[part]?.needsRead && <button disabled={busy} onClick={() => void reread(part)}>Status opnieuw lezen</button>}
            </td></tr>)}</tbody>
        </table></div>
      </>}
    </div>
  </section>;
}
