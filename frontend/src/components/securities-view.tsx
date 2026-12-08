"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { useActivityRead } from "@/components/dossier-activity";
import { useLock } from "@/components/lock-state";
import { FictitiousLabel } from "@/components/security-detail";
import { Badge, Empty, Loading, StatusLine } from "@/components/ui";
import { UnlockForm } from "@/components/unlock-form";
import { errorMessage, isUnauthorized, listActivity, listSecurities, type Security, type SecurityActivity } from "@/lib/api-client";

type ListState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; securities: Security[] };

const AIMM_PRIORITY = { mislukt: 0, bezig: 1, verouderd: 2 };
const activityBusy = (items: SecurityActivity[]) => items.some((item) => item.bezig);

// De startpagina: alle aandelen in één tabel; de naam opent het dossier. Hernoemen gebeurt
// in Gegevens in het dossier. `deleted`: de naam van een net verwijderd aandeel.
export function SecuritiesView({ deleted = null }: { deleted?: string | null }) {
  const { locked, lockOut } = useLock();
  const [list, setList] = useState<ListState>({ status: "loading" });
  const [listAttempt, setListAttempt] = useState(0);
  const activity = useActivityRead(listActivity, activityBusy, {
    locked: locked || list.status !== "ready" || list.securities.length === 0, onLocked: lockOut,
  });
  const aimm = new Map(activity.data?.map((row) => [row.security_id, row]));
  const priority = (security: Security) => {
    const status = aimm.get(security.id)?.status;
    return status ? AIMM_PRIORITY[status] : 3;
  };

  // Laadt bij het openen, bij Opnieuw proberen en na ontgrendelen; een 401 vergrendelt.
  useEffect(() => {
    if (locked) return;
    const controller = new AbortController();
    listSecurities(controller.signal).then(
      (securities) => {
        if (!controller.signal.aborted) setList({ status: "ready", securities });
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (isUnauthorized(error)) lockOut();
        else setList({ status: "error", message: errorMessage(error) });
      },
    );
    return () => controller.abort();
  }, [listAttempt, locked, lockOut]);

  function retryList() {
    setList({ status: "loading" });
    setListAttempt((attempt) => attempt + 1);
  }

  if (locked) return <UnlockForm />;

  return (
    <>
      <div className="page-head">
        <h1 id="securities-heading">Aandelen</h1>
        <Link href="/aandelen/nieuw" className="btn btn-primary">Nieuw aandeel</Link>
      </div>
      {deleted && <StatusLine>{deleted} is verwijderd.</StatusLine>}
      <section aria-labelledby="securities-heading" className="card">
        {list.status === "loading" && <div className="card-b"><Loading>Aandelen laden…</Loading></div>}
        {list.status === "error" && (
          <div className="card-b">
            <div role="alert">
              <p>Aandelen laden mislukt: {list.message}</p>
              <button type="button" onClick={retryList}>
                Opnieuw proberen
              </button>
            </div>
          </div>
        )}
        {list.status === "ready" && list.securities.length === 0 && (
          <div className="card-b">
            <Empty title="Nog geen aandelen"
              action={<Link href="/aandelen/nieuw" className="btn btn-primary">Nieuw aandeel</Link>}>
              Er zijn nog geen aandelen. Maak een aandeel aan.
            </Empty>
          </div>
        )}
        {list.status === "ready" && list.securities.length > 0 && <>
          <div className="table-box">
            <table className="table table-stack securities-table" aria-labelledby="securities-heading">
              <thead>
                <tr>
                  <th scope="col">Aandeel</th>
                  <th scope="col">Notering</th>
                  <th scope="col">ISIN</th>
                  <th scope="col">Valuta</th>
                  <th scope="col">AIMM</th>
                </tr>
              </thead>
              <tbody>
                {list.securities.toSorted((a, b) => priority(a) - priority(b)).map((security) => {
                  const row = aimm.get(security.id);
                  return <tr key={security.id}>
                    <td className="security-name">
                      <Link href={`/aandelen/${security.id}`}>{security.name}</Link>
                      {security.is_fictitious && <FictitiousLabel />}
                    </td>
                    <td className="mono">{security.symbol} {security.exchange}</td>
                    <td className="mono">{security.isin}</td>
                    <td>{security.currency}</td>
                    <td className="securities-activity">
                      {row?.status && <Link href={`/aandelen/${security.id}#overzicht/activiteit`}>
                        <Badge>{row.status}</Badge> {row.soort}
                      </Link>}
                    </td>
                  </tr>;
                })}
              </tbody>
            </table>
          </div>
          {activity.failure && <div className="card-b" role="alert">
            <p>AIMM-activiteit lezen mislukt: {activity.failure}</p>
            <button type="button" onClick={activity.refresh}>Opnieuw proberen</button>
          </div>}
          <p className="card-note">
            {list.securities.length} {list.securities.length === 1 ? "aandeel" : "aandelen"} · AIMM toont de dringendste taak of nieuwe gegevens na het laatste snapshot.
          </p>
        </>}
      </section>
    </>
  );
}
