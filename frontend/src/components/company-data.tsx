"use client";

import { useEffect, useRef, useState } from "react";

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
const OUTCOME_LABEL = { published: "Gepubliceerd", unchanged: "Ongewijzigd (controle)", failed: "Mislukt" };
const FRESHNESS_LABEL: Record<DatasetStatus["freshness"], string> = {
  current: "Actueel",
  stale: "Verouderd",
  missing: "Ontbreekt",
};

// Dezelfde keuze als de import (`import_target`): de EODHD-identifier die vandaag (UTC)
// geldt, niet de eerste in de lijst.
function currentEodhdCode(listing: Security["listings"][number]): string | undefined {
  const today = new Date().toISOString().slice(0, 10);
  return listing.provider_identifiers.find((item) => item.provider === "eodhd"
    && item.valid_from <= today && (item.valid_until === null || today <= item.valid_until))?.code;
}

function Freshness({ dataset }: { dataset: DatasetStatus }) {
  const label = FRESHNESS_LABEL[dataset.freshness];
  return dataset.current_until && dataset.freshness === "current"
    ? <>{label} tot {dataset.current_until}</> : <>{label}</>;
}

// Bedrijfsdata in het dossier: alleen lokaal opgeslagen gegevens. Laden of actualiseren
// gebeurt expliciet met de CLI (`aimm import eodhd`); deze sectie roept de leverancier
// nooit aan en heeft bewust geen importknop. De API kent de leverancierssleutel alleen
// voor zoeken bij het aanmaken (security-create.tsx), nooit voor dit leespad.
export function CompanyData({ security, onLocked }: { security: Security; onLocked: () => void }) {
  const [state, setState] = useState<State>({ status: "loading" });
  // Laatste callback zonder hem als effectafhankelijkheid: een nieuwe functie van de
  // ouder mag geen nieuwe leesactie starten.
  const locked = useRef(onLocked);
  useEffect(() => { locked.current = onLocked; }, [onLocked]);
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
  }, [security.id]);

  return (
    <section aria-label="Bedrijfsdata">
      <h3>Bedrijfsdata</h3>
      <p className="muted">Lokaal opgeslagen; bijwerken alleen met <code>aimm import eodhd</code>.</p>
      {state.status === "loading" && <p role="status">Bedrijfsdata laden…</p>}
      {state.status === "error" && <p role="alert">{state.message}</p>}
      {state.status === "ready" && security.listings.map((listing) => {
        const code = currentEodhdCode(listing);
        const rows = state.datasets.filter((item) => item.listing_id === listing.id);
        return (
          <div key={listing.id} className="company-data-scroll" tabIndex={0} role="region"
            aria-label={`Bedrijfsdata ${listing.symbol} ${listing.exchange} verschuiven`}>
            <table aria-label={`Bedrijfsdata ${listing.symbol} ${listing.exchange}`}>
              <caption>{listing.symbol} · {listing.exchange} · EODHD {code ?? "geen geldige identifier"}</caption>
              <thead>
                <tr><th>Dataset</th><th>Laatste geslaagde import</th><th>Uitkomst</th><th>Feiten</th><th>Actualiteit</th></tr>
              </thead>
              <tbody>
                {rows.map((dataset) => <tr key={dataset.dataset}>
                  <th scope="row">{DATASET_LABEL[dataset.dataset]}</th>
                  <td>{dataset.last_success?.fetched_at ?? "Nog niet geïmporteerd"}</td>
                  <td>{dataset.last_success ? OUTCOME_LABEL[dataset.last_success.outcome] : "—"}</td>
                  <td>{dataset.last_success?.fact_count ?? "—"}</td>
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
        );
      })}
    </section>
  );
}
