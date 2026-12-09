"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState, type MouseEvent, type ReactNode } from "react";
import { CompanyData, IMPORT_PARTS, source, withoutEsef, type ImportRequest } from "@/components/company-data";
import {
  DossierOverview, DossierTabs, SETUP_HREF, partOf, useLatestSnapshot,
  type LatestSnapshot, type Part, type PartReport, type Reports,
} from "@/components/dossier-overview";
import { ACTIVITY_HREF, ActivityCard, ActivityStatus, activityBusy, activityOverview, formatMarketValue, useActivityRead } from "@/components/dossier-activity";
import { MarketCards } from "@/components/dossier-market";
import { DossierSetup, setupSteps } from "@/components/dossier-setup";
import { ReportingIdentity } from "@/components/reporting-identity";
import { SecurityConfirmation } from "@/components/security-confirmation";
import { useLock } from "@/components/lock-state";
import { SecurityDelete } from "@/components/security-delete";
import { FictitiousLabel, SecurityDetail } from "@/components/security-detail";
import { SecurityDocuments } from "@/components/security-documents";
import { SecurityNotes } from "@/components/security-notes";
import { SecurityAnalyses } from "@/components/security-analyses";
import { SecuritySnapshots } from "@/components/security-snapshots";
import { Loading } from "@/components/ui";
import { UnlockForm } from "@/components/unlock-form";
import { errorMessage, getActivity, getSecurity, isUnauthorized, type Security } from "@/lib/api-client";

// `refreshError`: een herlezing van een al geladen dossier mislukte; het dossier blijft staan.
// `reading`: na Opnieuw proberen of ontgrendelen leest het dossier het aandeel opnieuw.
type State = { status: "loading" } | { status: "error"; message: string } |
  { status: "ready"; security: Security; refreshError?: string; reading?: boolean };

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
// Het dossier toont één onderdeel: dat uit de hash, anders Documenten bij een vindplaatslink
// en anders Overzicht. Alle onderdelen blijven gekoppeld en geladen, verborgen met `hidden`;
// een wissel doet zo geen verzoek en laat invoer staan.
export function SecurityDossier({ id, open = null, startSetup = false }: {
  id: string; open?: { documentId: string; position: number; snapshotId?: string } | null; startSetup?: boolean;
}) {
  const [state, setState] = useState<State>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [dataRevision, setDataRevision] = useState(0);
  const [identityOpen, setIdentityOpen] = useState(false);
  const [importRequest, setImportRequest] = useState<ImportRequest | null>(null);
  const [setupStart, setSetupStart] = useState(startSetup);
  useEffect(() => {
    if (!startSetup) return;
    const url = new URL(window.location.href);
    if (!url.searchParams.has("inrichten", "start")) return;
    url.searchParams.delete("inrichten");
    window.history.replaceState(null, "", url);
  }, [startSetup]);
  const [reports, setReports] = useState<Reports>({});
  const [latest, setLatest] = useState<LatestSnapshot>({ status: "loading" });
  // Openen in Laatste notitie: een nieuw verzoek aan Notities bij elke klik.
  const [noteRequest, setNoteRequest] = useState<{ id: string; seq: number } | null>(null);
  const [hash, setHash] = useState("");
  const [analysisReselection, setAnalysisReselection] = useState(0);
  // Een keuzelabel bij Verwijderen van een document: Bevestiging opent Keuze intrekken.
  const [choiceRequest, setChoiceRequest] = useState<{ id: string; seq: number } | null>(null);
  // Snapshot bekijken uit Analyse: Snapshots opent dat snapshot.
  const [snapshotRequest, setSnapshotRequest] = useState<{ id: string; seq: number } | null>(null);
  const openSnapshot = (href: string) => {
    const snapshotId = decodeURIComponent(href.split("/")[1] ?? "");
    if (snapshotId) setSnapshotRequest((current) => ({ id: snapshotId, seq: (current?.seq ?? 0) + 1 }));
  };
  // Telt geslaagde snapshotopslagen: Analyse leest daarna haar toegelaten snapshots opnieuw.
  const [snapshotRevision, setSnapshotRevision] = useState(0);
  // Een voltooide eerste analyse of verwijdering laat Snapshots en het overzicht herlezen.
  const [analysisRevision, setAnalysisRevision] = useState(0);
  const analysisChanged = useCallback(() => setAnalysisRevision((value) => value + 1), []);
  // Een vindplaatslink heeft geen hash: een nieuwe opent Documenten.
  const openKey = open ? `${open.documentId}|${open.position}|${open.snapshotId ?? ""}` : "";
  const [shownOpen, setShownOpen] = useState(openKey);
  if (shownOpen !== openKey) {
    setShownOpen(openKey);
    setHash("");
  }
  const active: Part = partOf(hash) ?? (open ? "documenten" : "overzicht");
  // Telt terugkeren naar Documenten: een open verwijderblok leest dan zijn gevolgen opnieuw,
  // bijvoorbeeld na intrekken van een keuze via haar label in Bevestiging.
  const [shownPart, setShownPart] = useState(active);
  const [documentsVisit, setDocumentsVisit] = useState(0);
  // Terugkeren naar Bevestiging leest de wachtredenen opnieuw, bijvoorbeeld na een zoekrun op Documenten.
  const [confirmationVisit, setConfirmationVisit] = useState(0);
  if (shownPart !== active) {
    setShownPart(active);
    if (shownPart === "gegevens") setIdentityOpen(false);
    if (active === "documenten") setDocumentsVisit((value) => value + 1);
    if (active === "bevestiging") setConfirmationVisit((value) => value + 1);
  }
  // Na een wissel via een link in een onderdeel: focus op dat onderdeel, tabbladrij in beeld.
  const [focus, setFocus] = useState<{ target: Part | "activiteit" | "setup-heading" } | null>(null);
  const [activityVisit, setActivityVisit] = useState(0);
  const tabs = useRef<HTMLElement>(null);
  useEffect(() => {
    const read = () => {
      const current = window.location.hash;
      setHash(current);
      // Een snapshotlink na herladen, in een nieuw tabblad of via terug en vooruit.
      if (current.startsWith("#snapshots/")) openSnapshot(current);
    };
    read();
    // Terug, vooruit en een ingetypte hash.
    window.addEventListener("hashchange", read);
    window.addEventListener("popstate", read);
    return () => {
      window.removeEventListener("hashchange", read);
      window.removeEventListener("popstate", read);
    };
  }, [openKey]);
  useEffect(() => {
    if (!focus) return;
    const target = document.getElementById(focus.target);
    if (focus.target === "activiteit" || focus.target === "setup-heading") target?.scrollIntoView({ block: "start" });
    else tabs.current?.scrollIntoView({ block: "start" });
    target?.focus({ preventScroll: true });
  }, [focus]);
  // Een 401, uit welk onderdeel ook, of Vergrendelen in de kop vergrendelt het dossier.
  // Notities blijft dan gekoppeld: onopgeslagen tekst in de editor overleeft vergrendelen
  // en opnieuw ontgrendelen. Na ontgrendelen leest het dossier het aandeel opnieuw; de
  // geladen stand blijft staan tot het antwoord er is, ook als dat een fout is: anders
  // verdwijnt Notities met zijn onopgeslagen tekst achter het foutscherm.
  const { locked, lockOut: lock } = useLock();
  // Ontgrendelen start een nieuwe lezing: tot het antwoord er is, laadt het aandeel.
  const [wasLocked, setWasLocked] = useState(locked);
  if (wasLocked !== locked) {
    setWasLocked(locked);
    // Snapshots leest na ontgrendelen opnieuw; tot dan is het laatste snapshot onbekend.
    setLatest({ status: "loading" });
    if (!locked) {
      setState((current) => current.status === "ready"
        ? { status: "ready", security: current.security, reading: true } : current);
    }
  }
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
    return {
      bevestiging: to("bevestiging"), documenten: to("documenten"), bedrijfsdata: to("bedrijfsdata"),
      notities: to("notities"),
    };
  }, []);
  const snapshot = useLatestSnapshot(id, latest, lock);
  const localCompany = reports.bedrijfsdata?.data;
  const readActivity = useCallback((signal: AbortSignal) => getActivity(id, signal), [id]);
  const activity = useActivityRead(readActivity, activityBusy, {
    locked: locked || state.status !== "ready", securityId: id, onLocked: lock, localBusy: localCompany?.running,
  });
  const rente = activity.data?.taken.find((task) => task.soort === "Marktgegevens aanvullen")?.marktwaarde;
  const documentsActivity = activity.data?.taken.filter((task) =>
    task.soort === "Documenten lezen" || task.soort === "Documenten zoeken")
    .map((task) => `${task.gestart}|${task.status}`).join(";") ?? "";
  const setupOpen = latest.status === "loading" || snapshot.state.status === "none";
  const { failedParts, stalePoint, attention } = activityOverview(activity.data, localCompany, setupOpen);
  const documentId = hash.startsWith("#documenten/") ? hash.split("/")[1] : null;
  const documentOpen = documentId ? { documentId, position: 1 } : open;
  // Een link `#<onderdeel>` wisselt van tabblad in plaats van naar een anker te springen.
  // Na een klik op een tabblad blijft de focus daar; na een link in een onderdeel gaat ze
  // naar het nieuwe onderdeel.
  function follow(event: MouseEvent<HTMLElement>, inPart: boolean) {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const link = event.target instanceof Element ? event.target.closest("a") : null;
    const href = link?.getAttribute("href") ?? "";
    const part = partOf(href);
    if (!part) return;
    event.preventDefault();
    if (window.location.hash !== href) window.history.pushState(null, "", href);
    else if (href.startsWith("#analyse/")) setAnalysisReselection((current) => current + 1);
    if (href.startsWith("#bevestiging/keuze/")) {
      const choiceId = decodeURIComponent(href.split("/")[2] ?? "");
      setChoiceRequest((current) => ({ id: choiceId, seq: (current?.seq ?? 0) + 1 }));
    }
    if (href.startsWith("#snapshots/")) openSnapshot(href);
    setHash(href);
    if (href === ACTIVITY_HREF) {
      setActivityVisit((value) => value + 1);
      setFocus({ target: "activiteit" });
    } else if (href === SETUP_HREF) setFocus({ target: "setup-heading" });
    else if (inPart && part !== active) setFocus({ target: part });
  }
  function retry() {
    setState((current) => current.status === "ready"
      ? { status: "ready", security: current.security, reading: true } : { status: "loading" });
    setAttempt((value) => value + 1);
  }
  if (locked && state.status !== "ready") return <UnlockForm />;
  if (state.status === "loading") return <><Head /><Loading>Dossier laden…</Loading></>;
  if (state.status === "error") {
    return <><Head /><div role="alert"><p>{state.message}</p><button onClick={retry}>Opnieuw proberen</button></div></>;
  }
  const { security } = state;
  const skipEsef = withoutEsef(security);
  // Bevestiging kan bij het starten van de eerste import nog de vorige identiteit melden.
  const hideMissingEsef = skipEsef || (setupOpen && source(security, "esef") !== null);
  const steps = setupSteps(security, reports, () => setIdentityOpen(true));
  const currentStep = steps.findIndex((step) => !step.done);
  // De uitkomst van identiteit en import blijft bij Inrichten, ook als een stap onvolledig afrondt.
  const setupParts = setupOpen ? steps.filter((step, index) =>
    index >= currentStep || step.target === "gegevens" || step.target === "bedrijfsdata").map((step) => step.target) : [];
  const documentFailures = new Set(activity.data?.taken.flatMap((task) => {
    if (task.status !== "mislukt") return [];
    if (task.soort === "Documenten zoeken") return ["documenten|zoekrun"];
    if (task.soort === "Documenten lezen") {
      return [`documenten|${task.extractie ? "extraction" : "figures"}|${task.resultaat_id}`];
    }
    return [];
  }));
  const visibleReports: Reports = {
    ...reports,
    documenten: reports.documenten && {
      ...reports.documenten,
      points: reports.documenten.points.filter((point) => !documentFailures.has(point.key)),
    },
    bevestiging: reports.bevestiging && {
      ...reports.bevestiging,
      points: reports.bevestiging.points.filter((point) => !hideMissingEsef || point.key !== "gegevens|esef"),
    },
  };
  function startImport(parts: ImportRequest["parts"] = IMPORT_PARTS, skip = skipEsef, retryOnBusy = false) {
    setImportRequest((current) => ({
      seq: (current?.seq ?? 0) + 1, parts: skip ? parts.filter((part) => part !== "esef") : parts,
      retryOnBusy,
    }));
  }
  const part = (id: Part, children: ReactNode, className = "dossier-part") =>
    <div key={id} id={id} className={className} tabIndex={-1} hidden={active !== id}>{children}</div>;
  // Vaste key: bij vergrendelen en ontgrendelen blijft dezelfde Notities-instantie staan.
  // Vergrendeld staat Notities altijd in beeld, op welk tabblad het dossier ook stond.
  const notes = <div key="notities" id="notities" className="dossier-part" tabIndex={-1}
    hidden={!locked && active !== "notities"}>
    <SecurityNotes key={`notes-${security.id}`} securityId={security.id} locked={locked} onLocked={lock}
      open={noteRequest} onReport={report.notities} />
  </div>;
  // Dezelfde keys in beide takken: React houdt zo de Notities-instantie vast.
  if (locked) return <><UnlockForm /><div key="parts" className="dossier-parts">{notes}</div></>;
  return <>
    <Head name={security.name}>
      <div className="title-line"><h1>{security.name}</h1>{security.is_fictitious && <FictitiousLabel />}</div>
      <Meta security={security} />
    </Head>
    {state.refreshError && <div role="alert">
      <p>Dossier opnieuw lezen mislukt: {state.refreshError}</p><button onClick={retry}>Opnieuw proberen</button>
    </div>}
    {active !== "overzicht" && <div onClick={(event) => follow(event, true)}>
      <ActivityStatus data={activity.data} company={localCompany} setup={setupOpen} />
    </div>}
    <DossierTabs ref={tabs} reports={visibleReports} failedParts={failedParts} stalePoint={stalePoint} active={active} onClick={(event) => follow(event, false)} />
    <div key="parts" className="dossier-parts" onClick={(event) => follow(event, true)}>
      {part("overzicht", <DossierOverview snapshot={snapshot.state} onRetry={snapshot.retry} reports={visibleReports}
        setupParts={setupParts} stalePoint={stalePoint} activityFirst={attention}
        activity={<ActivityCard key={`${active}|${activityVisit}`} {...activity} company={localCompany} setup={setupOpen}
          securityId={id} onLocked={lock} requested={hash === ACTIVITY_HREF}
          onImport={(parts) => startImport(parts.map((part) => part === "wisselkoers" ? "markt" : part))} />}
        setup={<DossierSetup reports={reports} security={security} all={steps} current={currentStep} onLocked={lock}
          autoStart={setupStart ? () => setSetupStart(false) : null}
          state={state.refreshError ? "failed" : state.reading ? "loading" : "ready"}
          onIdentity={(saved) => {
            setSetupStart(false);
            setState({ status: "ready", security: saved });
            startImport(IMPORT_PARTS, withoutEsef(saved), true);
          }}
          onImport={startImport} />}
        market={<MarketCards key={`market-${security.id}`} security={security} revision={dataRevision} onLocked={lock}
          setup={setupOpen} retainDuringRead={snapshot.state.status === "none"} />}
        onOpenNote={(noteId) => setNoteRequest((current) => ({ id: noteId, seq: (current?.seq ?? 0) + 1 }))} />)}
      {part("documenten", <SecurityDocuments key={`documents-${security.id}-${openKey}`}
        securityId={security.id} open={documentOpen} visit={documentsVisit} activityRevision={documentsActivity} onLocked={lock} onReport={report.documenten} />)}
      {notes}
      {part("bevestiging", <SecurityConfirmation key={`confirmation-${security.id}`} security={security}
        identity={identityOf(security) + dataRevision} visit={confirmationVisit} withdraw={choiceRequest} onLocked={lock}
        onReport={report.bevestiging} />)}
      {part("snapshots", <SecuritySnapshots key={`snapshots-${security.id}`} securityId={security.id}
        revision={analysisRevision} open={snapshotRequest} onLocked={lock} onLatest={setLatest} onSaved={() => setSnapshotRevision((value) => value + 1)} />)}
      {part("analyse", <SecurityAnalyses key={security.id} securityId={security.id} name={security.name}
        runId={active === "analyse" ? hash.split("/").slice(1).join("/") : ""} active={active === "analyse"}
        snapshotRevision={snapshotRevision} reselection={analysisReselection} onLocked={lock}
        onDeleted={analysisChanged} onFirstCompleted={analysisChanged} />)}
      {part("bedrijfsdata", <CompanyData key={`data-${security.id}`} security={security} onLocked={lock}
        rente={rente?.begrip === "risicovrije_rente" ? formatMarketValue(rente) : null}
        onReport={report.bedrijfsdata} onChanged={() => setDataRevision((value) => value + 1)} start={importRequest}
        onIdentity={() => setIdentityOpen(true)} />)}
      {part("gegevens", <>
        <SecurityDetail key={security.id} security={security} title="Aandeel"
          onSaved={(saved) => setState({ status: "ready", security: saved })} onLocked={lock} />
        <ReportingIdentity open={identityOpen} key={`reporting-${security.id}`} security={security}
          onSaved={(saved) => setState({ status: "ready", security: saved })} onLocked={lock} />
        <SecurityDelete key={`delete-${security.id}`} security={security} onLocked={lock} />
      </>, "dossier-part split")}
    </div>
  </>;
}
