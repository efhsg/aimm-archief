"use client";

import { useEffect, useRef, useState } from "react";
import type { YearFacts } from "@/components/dossier-setup";
import { formatPeriod } from "@/components/ui";
import {
  confirmFiscalQuarter, confirmFiscalYear, errorMessage, getFiscalCalendar, isUnauthorized, type FiscalCalendar,
} from "@/lib/api-client";

type Proposal = FiscalCalendar["proposals"][number];
type QuarterProposal = FiscalCalendar["quarter_proposals"][number];

const quarterKey = (proposal: QuarterProposal) => `kwartaal|${proposal.label}|${proposal.start}|${proposal.end}`;

const keyOf = (proposal: Proposal) => `${proposal.start}|${proposal.end}`;
const periodOf = (proposal: Proposal) => formatPeriod(proposal.start, proposal.end);

function yearFacts(calendar: FiscalCalendar): YearFacts {
  return {
    calendar: calendar.calendar.filter((period) => period.kind === "boekjaar")
      .map(({ label, start, end }) => ({ label, start, end })),
    proposals: calendar.proposals.map(({ label, start, end }) => ({ label, start, end })),
  };
}

// De boekjaarkalender als één tabel: per ESEF-jaarperiode een veld met het voorgestelde
// label van de API, en één knop die elke periode met een niet-leeg label na elkaar
// bevestigt, oudste eerst. Het label komt van de API; dit scherm rekent het niet.
// Daaronder de voorgestelde kwartalen van de bevestigde boekjaren, met de regel waarmee de
// API ze afleidde; één knop bevestigt ze na elkaar, elk als eigen periode.
export function FiscalCalendarStep({ securityId, revision, onLocked, onSaved, onYears }: {
  securityId: string; revision: string; onLocked: () => void; onSaved: () => void;
  onYears?: (years: YearFacts | "failed" | undefined) => void;
}) {
  const [calendar, setCalendar] = useState<FiscalCalendar | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reload, setReload] = useState(0);
  const [busy, setBusy] = useState(false);
  // Veldwaarde en melding per periode; ze blijven na het opnieuw lezen staan.
  const [fields, setFields] = useState<Record<string, string>>({});
  const [messages, setMessages] = useState<Record<string, string>>({});
  const [progress, setProgress] = useState<{ handled: number; total: number; quarters: boolean } | null>(null);
  const callbacks = useRef({ onLocked, onSaved, onYears });
  useEffect(() => { callbacks.current = { onLocked, onSaved, onYears }; }, [onLocked, onSaved, onYears]);
  useEffect(() => {
    const controller = new AbortController();
    // Tijdens elke (her)lezing is de stand onbekend: geen oude jaren doorgeven (`undefined`).
    callbacks.current.onYears?.(undefined);
    getFiscalCalendar(securityId, controller.signal).then((value) => {
      if (controller.signal.aborted) return;
      setCalendar(value); setError(null);
      // Alleen een nieuw voorstel krijgt het voorgestelde label; de rest houdt zijn waarde.
      setFields((old) => Object.fromEntries(value.proposals.map((proposal) =>
        [keyOf(proposal), old[keyOf(proposal)] ?? proposal.label])));
      callbacks.current.onYears?.(yearFacts(value));
    }, (failure: unknown) => {
      if (controller.signal.aborted) return;
      if (isUnauthorized(failure)) callbacks.current.onLocked();
      else {
        setError(errorMessage(failure));
        // Elke leesfout maakt de stand onbekend, ook na een eerdere geslaagde lezing.
        callbacks.current.onYears?.("failed");
      }
    });
    return () => controller.abort();
  }, [securityId, revision, reload]);

  const proposals = calendar?.proposals ?? [];
  const chosen = [...proposals].sort((a, b) => a.start.localeCompare(b.start))
    .filter((proposal) => (fields[keyOf(proposal)] ?? "").trim() !== "");

  async function confirmAll() {
    if (busy || chosen.length === 0) return;
    setBusy(true); setError(null); setMessages({});
    setProgress({ handled: 0, total: chosen.length, quarters: false });
    try {
      for (const [index, proposal] of chosen.entries()) {
        const label = (fields[keyOf(proposal)] ?? "").trim();
        try {
          await confirmFiscalYear(securityId, label, proposal.start, proposal.end, new AbortController().signal);
        } catch (failure) {
          // Een 401 stopt de reeks direct en vergrendelt; andere fouten blijven in hun regel.
          if (isUnauthorized(failure)) { callbacks.current.onLocked(); return; }
          setMessages((old) => ({ ...old, [keyOf(proposal)]: errorMessage(failure) }));
        }
        setProgress({ handled: index + 1, total: chosen.length, quarters: false });
      }
      setReload((value) => value + 1); callbacks.current.onSaved();
    } finally { setBusy(false); setProgress(null); }
  }

  const quarters = calendar?.quarter_proposals ?? [];

  async function confirmQuarters() {
    if (busy || quarters.length === 0) return;
    setBusy(true); setError(null); setMessages({});
    setProgress({ handled: 0, total: quarters.length, quarters: true });
    try {
      for (const [index, proposal] of quarters.entries()) {
        try {
          await confirmFiscalQuarter(securityId, proposal.label, proposal.start, proposal.end,
            new AbortController().signal);
        } catch (failure) {
          if (isUnauthorized(failure)) { callbacks.current.onLocked(); return; }
          setMessages((old) => ({ ...old, [quarterKey(proposal)]: errorMessage(failure) }));
        }
        setProgress({ handled: index + 1, total: quarters.length, quarters: true });
      }
      setReload((value) => value + 1); callbacks.current.onSaved();
    } finally { setBusy(false); setProgress(null); }
  }

  const years = calendar?.calendar.filter((period) => period.kind === "boekjaar").length ?? 0;
  const count = chosen.length;
  return <div aria-label="Boekjaarkalender">
    {error && <p role="alert">{error} <button onClick={() => setReload((value) => value + 1)}>Status opnieuw lezen</button></p>}
    {proposals.length > 0 && <>
      <p>{years === 0 ? "Er is nog geen boekjaarkalender. Controleer de voorgestelde labels en bevestig ze."
        : proposals.length === 1 ? "1 ESEF-jaarperiode staat nog niet in de kalender."
          : `${proposals.length} ESEF-jaarperioden staan nog niet in de kalender.`}</p>
      <div className="table-box">
        <table className="table" aria-label="Boekjaarkalender">
          <thead><tr>
            <th scope="col">ESEF-jaarperiode</th><th scope="col">Rapportages</th><th scope="col">Boekjaarlabel</th>
          </tr></thead>
          <tbody>{proposals.map((proposal) => {
            const key = keyOf(proposal);
            return <tr key={key}>
              <th scope="row">{periodOf(proposal)}</th>
              <td className="mono">{proposal.report_ids.join(", ")}</td>
              <td>
                <input className="year-label" aria-label={`Boekjaarlabel ${periodOf(proposal)}`} inputMode="numeric"
                  value={fields[key] ?? ""} disabled={busy}
                  onChange={(event) => { const value = event.target.value; setFields((old) => ({ ...old, [key]: value })); }} />
                {messages[key] && <p role="alert">{messages[key]}</p>}
              </td>
            </tr>;
          })}</tbody>
        </table>
      </div>
      <p className="table-hint">Veeg opzij voor de hele tabel.</p>
      <p className="muted">Het label is het jaar waarin de meeste dagen van de periode vallen. De kerncijfers
        gebruiken de twee laatste boekjaren.</p>
      <p><button type="button" className="btn-primary" disabled={busy || count === 0} onClick={() => void confirmAll()}>
        {count === 1 ? "1 boekjaar bevestigen" : `${count} boekjaren bevestigen`}</button></p>
      {busy && progress && !progress.quarters && <p role="status">Boekjaren bevestigen: {progress.handled} van {progress.total} afgehandeld</p>}
    </>}
    {quarters.length > 0 && <section aria-label="Voorgestelde kwartalen">
      <p>{quarters.length === 1 ? "1 voorgesteld kwartaal staat nog niet in de boekjaarkalender."
        : `${quarters.length} voorgestelde kwartalen staan nog niet in de boekjaarkalender.`} Dit zijn
        voorstellen, afgeleid uit de bevestigde boekjaren; ze komen pas in de kalender als je ze bevestigt.</p>
      <div className="table-box">
        <table className="table" aria-label="Voorgestelde kwartalen">
          <thead><tr>
            <th scope="col">Kwartaal</th><th scope="col">Periode</th><th scope="col">Afgeleid volgens</th>
          </tr></thead>
          <tbody>{quarters.map((proposal) => {
            const key = quarterKey(proposal);
            return <tr key={key}>
              <th scope="row">{proposal.label}</th>
              <td>{formatPeriod(proposal.start, proposal.end)}</td>
              <td>Voorstel: {proposal.rule}{messages[key] && <p role="alert">{messages[key]}</p>}</td>
            </tr>;
          })}</tbody>
        </table>
      </div>
      <p className="table-hint">Veeg opzij voor de hele tabel.</p>
      <p><button type="button" className={proposals.length > 0 ? undefined : "btn-primary"} disabled={busy}
        onClick={() => void confirmQuarters()}>
        {quarters.length === 1 ? "1 kwartaal bevestigen" : `${quarters.length} kwartalen bevestigen`}</button></p>
      {busy && progress?.quarters && <p role="status">Kwartalen bevestigen: {progress.handled} van {progress.total} afgehandeld</p>}
    </section>}
    {calendar?.proposals.length === 0 && years === 0 && <p>Er zijn nog geen bruikbare ESEF-jaarperioden beschikbaar om te bevestigen.
      {calendar.missing.includes("esef") ? <a href="#gegevens"> Bevestig de rapportage-identiteit.</a> :
        <a href="#bedrijfsdata"> Bekijk Bedrijfsdata.</a>}</p>}
  </div>;
}
