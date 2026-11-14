"use client";

import Link from "next/link";
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { CompanyData } from "@/components/company-data";
import {
  DossierOverview, DossierTiles, SectionNav, useLatestSnapshot,
  type LatestSnapshot, type Part, type PartReport, type Reports,
} from "@/components/dossier-overview";
import { ReportingIdentity } from "@/components/reporting-identity";
import { SecurityConfirmation } from "@/components/security-confirmation";
import { useLock } from "@/components/lock-state";
import { FictitiousLabel, SecurityDetail } from "@/components/security-detail";
import { SecurityDocuments } from "@/components/security-documents";
import { SecurityNotes } from "@/components/security-notes";
import { SecuritySnapshots } from "@/components/security-snapshots";
import { Loading } from "@/components/ui";
import { UnlockForm } from "@/components/unlock-form";
import { errorMessage, getSecurity, isUnauthorized, type Security } from "@/lib/api-client";

// `refreshError`: een herlezing van een al geladen dossier mislukte; het dossier blijft staan.
type State = { status: "loading" } | { status: "error"; message: string } |
  { status: "ready"; security: Security; refreshError?: string };

function Head({ name, children }: { name?: string; children?: ReactNode }) {
  return <>
    <nav aria-label="Kruimelpad" className="breadcrumb"><ol>
      <li><Link href="/">Aandelen</Link></li>
      {name && <li aria-current="page">{name}</li>}
    </ol></nav>
    {children ?? <h1>Aandelendossier</h1>}
  </>;
}

// Eén regel gewone tekst: onderneming · ISIN · notering in valuta · klasse.
function Meta({ security }: { security: Security }) {
  const listings = security.listings.map((listing) => `${listing.exchange} ${listing.symbol} in ${listing.currency}`);
  return <p className="dossier-meta">
    {security.company_name}
    {security.isin && <> · <span className="mono">{security.isin}</span></>}
    {listings.length > 0 && <> · {listings.join(", ")}</>}
    {security.share_class && <> · {security.share_class}</>}
  </p>;
}

// De bronidentifiers van het effect als tekst: wijzigt deze, dan laadt Bevestiging opnieuw.
function identityOf(security: Security): string {
  return security.listings.flatMap((listing) => listing.provider_identifiers
    .map((identifier) => `${identifier.id}|${identifier.valid_until ?? ""}`)).sort().join(",");
}

// `open` komt uit de vindplaatslink van de bevestiging: document en pagina of passage.
export function SecurityDossier({ id, open = null }: {
  id: string; open?: { documentId: string; position: number } | null;
}) {
  const [state, setState] = useState<State>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [dataRevision, setDataRevision] = useState(0);
  const [identityOpen, setIdentityOpen] = useState(false);
  const [reports, setReports] = useState<Reports>({});
  const [latest, setLatest] = useState<LatestSnapshot>({ status: "loading" });
  // Een 401, uit welk onderdeel ook, of Vergrendelen in de kop vergrendelt het dossier.
  // Notities blijft dan gekoppeld: onopgeslagen tekst in de editor overleeft vergrendelen
  // en opnieuw ontgrendelen. Na ontgrendelen leest het dossier het aandeel opnieuw; de
  // geladen stand blijft staan tot het antwoord er is, ook als dat een fout is: anders
  // verdwijnt Notities met zijn onopgeslagen tekst achter het foutscherm.
  const { locked, lockOut: lock } = useLock();
  useEffect(() => {
    if (locked) return;
    const controller = new AbortController();
    getSecurity(id, controller.signal).then(
      (security) => { if (!controller.signal.aborted) setState({ status: "ready", security }); },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) lock();
        else {
          const message = errorMessage(error);
          setState((current) => current.status === "ready"
            ? { status: "ready", security: current.security, refreshError: message }
            : { status: "error", message });
        }
      },
    );
    return () => controller.abort();
  }, [id, attempt, locked, lock]);
  // De onderdelen geven hun punten door; het overzicht toont ze alleen.
  const report = useMemo(() => {
    const to = (part: Part) => (value: PartReport) => setReports((current) => ({ ...current, [part]: value }));
    return { bevestiging: to("bevestiging"), documenten: to("documenten"), bedrijfsdata: to("bedrijfsdata") };
  }, []);
  const snapshot = useLatestSnapshot(id, latest, lock);
  function retry() {
    setState((current) => current.status === "ready" ? { status: "ready", security: current.security } : { status: "loading" });
    setAttempt((value) => value + 1);
  }
  if (locked && state.status !== "ready") return <UnlockForm />;
  if (state.status === "loading") return <><Head /><Loading>Dossier laden…</Loading></>;
  if (state.status === "error") {
    return <><Head /><div role="alert"><p>{state.message}</p><button onClick={retry}>Opnieuw proberen</button></div></>;
  }
  const { security } = state;
  // Vaste key: bij vergrendelen en ontgrendelen blijft dezelfde Notities-instantie staan.
  const notes = <div key="notities" id="notities" className="dossier-part">
    <SecurityNotes key={`notes-${security.id}`} securityId={security.id} locked={locked} onLocked={lock} />
  </div>;
  if (locked) return <><UnlockForm />{notes}</>;
  return <>
    <Head name={security.name}>
      <p className="eyebrow">Aandelendossier</p>
      <div className="title-line"><h1>{security.name}</h1>{security.is_fictitious && <FictitiousLabel />}</div>
      <Meta security={security} />
    </Head>
    {state.refreshError && <div role="alert">
      <p>Dossier opnieuw lezen mislukt: {state.refreshError}</p><button onClick={retry}>Opnieuw proberen</button>
    </div>}
    <DossierTiles snapshot={snapshot.state} reports={reports} />
    <SectionNav reports={reports} />
    <div id="overzicht" className="dossier-part">
      <DossierOverview snapshot={snapshot.state} onRetry={snapshot.retry} reports={reports}
        onIdentity={() => setIdentityOpen(true)} />
    </div>
    <div id="bevestiging" className="dossier-part">
      <SecurityConfirmation key={`confirmation-${security.id}`} securityId={security.id}
        identity={identityOf(security) + dataRevision} onLocked={lock} onReport={report.bevestiging} />
    </div>
    <div id="documenten" className="dossier-part">
      <SecurityDocuments key={`documents-${security.id}-${open?.documentId ?? ""}-${open?.position ?? ""}`}
        securityId={security.id} open={open} onLocked={lock} onReport={report.documenten} />
    </div>
    {notes}
    <div id="bedrijfsdata" className="dossier-part">
      <CompanyData key={`data-${security.id}`} security={security} onLocked={lock} onReport={report.bedrijfsdata}
        onChanged={() => setDataRevision((value) => value + 1)} onIdentity={() => setIdentityOpen(true)} />
    </div>
    <div id="snapshots" className="dossier-part">
      <SecuritySnapshots key={`snapshots-${security.id}`} securityId={security.id}
        onLocked={lock} onLatest={setLatest} />
    </div>
    <div id="gegevens" className="dossier-part split">
      <div className="card"><div className="card-b">
        <SecurityDetail key={security.id} security={security} title="Aandeel"
          onSaved={(saved) => setState({ status: "ready", security: saved })} onLocked={lock} />
      </div></div>
      <ReportingIdentity open={identityOpen} key={`reporting-${security.id}`} security={security}
        onSaved={(saved) => setState({ status: "ready", security: saved })} onLocked={lock} />
    </div>
  </>;
}
