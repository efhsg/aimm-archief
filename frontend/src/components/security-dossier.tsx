"use client";

import { useEffect, useState } from "react";
import { CompanyData } from "@/components/company-data";
import { ReportingIdentity } from "@/components/reporting-identity";
import { SecurityConfirmation } from "@/components/security-confirmation";
import { SecurityDetail } from "@/components/security-detail";
import { SecurityDocuments } from "@/components/security-documents";
import { SecuritySnapshots } from "@/components/security-snapshots";
import { UnlockForm } from "@/components/unlock-form";
import { errorMessage, getSecurity, isUnauthorized, type Security } from "@/lib/api-client";

type State = { status: "loading" } | { status: "locked" } |
  { status: "error"; message: string } | { status: "ready"; security: Security };

// `open` komt uit de vindplaatslink van de bevestiging: document en pagina of passage.
export function SecurityDossier({ id, open = null }: {
  id: string; open?: { documentId: string; position: number } | null;
}) {
  const [state, setState] = useState<State>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    getSecurity(id, controller.signal).then(
      (security) => { if (!controller.signal.aborted) setState({ status: "ready", security }); },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        setState(isUnauthorized(error) ? { status: "locked" } : { status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [id, attempt]);
  function retry() { setState({ status: "loading" }); setAttempt((value) => value + 1); }
  if (state.status === "locked") return <UnlockForm onUnlocked={retry} />;
  if (state.status === "loading") return <p role="status">Dossier laden…</p>;
  if (state.status === "error") return <div role="alert"><p>{state.message}</p><button onClick={retry}>Opnieuw proberen</button></div>;
  return <>
    <SecurityDetail key={state.security.id} security={state.security}
      onSaved={(security) => setState({ status: "ready", security })}
      onLocked={() => setState({ status: "locked" })} />
    <ReportingIdentity key={`reporting-${state.security.id}`} security={state.security}
      onSaved={(security) => setState({ status: "ready", security })}
      onLocked={() => setState({ status: "locked" })} />
    <SecurityDocuments key={`documents-${state.security.id}-${open?.documentId ?? ""}-${open?.position ?? ""}`}
      securityId={state.security.id} open={open} onLocked={() => setState({ status: "locked" })} />
    <CompanyData key={`data-${state.security.id}`} security={state.security}
      onLocked={() => setState({ status: "locked" })} />
    <SecurityConfirmation key={`confirmation-${state.security.id}`} securityId={state.security.id}
      onLocked={() => setState({ status: "locked" })} />
    <SecuritySnapshots key={`snapshots-${state.security.id}`} securityId={state.security.id}
      onLocked={() => setState({ status: "locked" })} />
  </>;
}
