"use client";

import { useEffect, useRef, useState } from "react";

import type { PartReport } from "@/components/dossier-overview";
import { Badge, Loading } from "@/components/ui";

import {
  errorMessage,
  getCompanyData,
  isUnauthorized,
  type DatasetStatus,
  type Security,
} from "@/lib/api-client";

type State =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; datasets: DatasetStatus[] };

const DATASET_LABEL: Record<DatasetStatus["dataset"], string> = {
  eod: "Koersen (eod, 5 jaar)",
  div: "Dividenden (vanaf 2016)",
  splits: "Splitsingen",
  fundamentals: "Fundamentals (alleen ruwe levering)",
};
const OUTCOME_LABEL = { published: "gepubliceerd", unchanged: "ongewijzigd (controle)", failed: "mislukt" };
const FRESHNESS_LABEL: Record<DatasetStatus["freshness"], string> = {
  current: "actueel",
  stale: "verouderd",
  missing: "ontbreekt",
};

// Dezelfde keuze als de import (`import_target`): de EODHD-identifier die vandaag (UTC)
// geldt, niet de eerste in de lijst.
function currentEodhdCode(listing: Security["listings"][number]): string | undefined {
  const today = new Date().toISOString().slice(0, 10);
  return listing.provider_identifiers.find((item) => item.provider === "eodhd"
    && item.valid_from <= today && (item.valid_until === null || today <= item.valid_until))?.code;
}

// Alleen afwijkende actualiteit krijgt een badge; actueel is gewone tekst.
function Freshness({ dataset }: { dataset: DatasetStatus }) {
  const label = FRESHNESS_LABEL[dataset.freshness];
  if (dataset.freshness !== "current") return <Badge>{label}</Badge>;
  return dataset.current_until ? <>{label} tot {dataset.current_until}</> : <>{label}</>;
}

// Wat dit onderdeel aan Te doen doorgeeft: datasets met actualiteit verouderd of ontbrekend.
function report(security: Security, datasets: DatasetStatus[]): PartReport {
  return { points: datasets.filter((item) => item.freshness !== "current").flatMap((item) => {
    const listing = security.listings.find((candidate) => candidate.id === item.listing_id);
    return listing ? [{
      key: `bedrijfsdata|${item.listing_id}|${item.dataset}`, part: "bedrijfsdata" as const, mono: false,
      what: `${DATASET_LABEL[item.dataset]} · ${listing.symbol} ${listing.exchange}`,
      status: FRESHNESS_LABEL[item.freshness],
      reason: item.last_failure ? `laatste poging mislukt: ${item.last_failure.error}`
        : "Lokaal opgeslagen; bijwerken alleen met aimm import eodhd.",
    }] : [];
  }) };
}

// Bedrijfsdata in het dossier: alleen lokaal opgeslagen gegevens. Laden of actualiseren
// gebeurt expliciet met de CLI (`aimm import eodhd`); deze sectie roept de leverancier
// nooit aan en heeft bewust geen importknop. De API kent de leverancierssleutel alleen
// voor zoeken bij het aanmaken (security-create.tsx), nooit voor dit leespad.
export function CompanyData({ security, onLocked, onReport }: {
  security: Security; onLocked: () => void; onReport?: (report: PartReport) => void;
}) {
  const [state, setState] = useState<State>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  // Laatste callback zonder hem als effectafhankelijkheid: een nieuwe functie van de
  // ouder mag geen nieuwe leesactie starten.
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
  const reported = useRef(onReport);
  useEffect(() => { reported.current = onReport; }, [onReport]);
  useEffect(() => {
    if (state.status === "error") reported.current?.({ points: [], failed: true });
    if (state.status === "ready") reported.current?.(report(security, state.datasets));
  }, [state, security]);
  useEffect(() => {
    const controller = new AbortController();
    getCompanyData(security.id, controller.signal).then(
      (datasets) => { if (!controller.signal.aborted) setState({ status: "ready", datasets }); },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) locked.current();
        else setState({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [security.id, attempt]);

  return (
    <section aria-label="Bedrijfsdata" className="card">
      <div className="card-h"><h3>Bedrijfsdata</h3></div>
      <div className="card-b">
      <p className="muted">Lokaal opgeslagen; bijwerken alleen met <code>aimm import eodhd</code>.</p>
      {state.status === "loading" && <Loading>Bedrijfsdata laden…</Loading>}
      {state.status === "error" && <div role="alert"><p>{state.message}</p>
        <button type="button" onClick={() => { setState({ status: "loading" }); setAttempt((value) => value + 1); }}>
          Opnieuw proberen</button></div>}
      {state.status === "ready" && security.listings.map((listing) => {
        const code = currentEodhdCode(listing);
        const rows = state.datasets.filter((item) => item.listing_id === listing.id);
        return (<div key={listing.id}>
          <div className="table-box" tabIndex={0} role="region"
            aria-label={`Tabel ${listing.symbol} ${listing.exchange} verschuiven`}>
            <table className="table" aria-label={`Bedrijfsdata ${listing.symbol} ${listing.exchange}`}>
              <caption>{listing.symbol} · {listing.exchange} · EODHD {code ?? "geen geldige identifier"}</caption>
              <thead>
                <tr><th>Dataset</th><th>Laatste geslaagde import</th><th>Uitkomst</th><th>Feiten</th><th>Actualiteit</th></tr>
              </thead>
              <tbody>
                {rows.map((dataset) => <tr key={dataset.dataset}>
                  <th scope="row">{DATASET_LABEL[dataset.dataset]}</th>
                  <td>{dataset.last_success?.fetched_at ?? "Nog niet geïmporteerd"}</td>
                  <td>{dataset.last_success ? OUTCOME_LABEL[dataset.last_success.outcome] : "—"}</td>
                  <td className="num">{dataset.last_success?.fact_count ?? "—"}</td>
                  <td>
                    <Freshness dataset={dataset} />
                    {dataset.last_failure && <span role="note">
                      {" "}· laatste poging mislukt ({dataset.last_failure.fetched_at}): {dataset.last_failure.error}
                    </span>}
                  </td>
                </tr>)}
              </tbody>
            </table>
          </div>
          <p className="table-hint">Veeg opzij voor de hele tabel.</p>
        </div>);
      })}
      </div>
    </section>
  );
}
