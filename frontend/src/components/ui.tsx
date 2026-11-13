import type { ReactNode } from "react";

// Kleine bouwstenen van de huisstijl; de kleuren komen uit de tokens in globals.css.

export function Logo({ size = 32 }: { size?: number }) {
  return (
    <svg className="logo" viewBox="0 0 32 32" width={size} height={size} aria-hidden="true" focusable="false">
      <path className="logo-mark" d="M16 2L4 28h6l6-14 6 14h6L16 2zm0 8l4 10h-8l4-10z" />
      <path className="logo-accent" d="M14 18l-3 3 5 5 10-12-3-2-7 8-2-2z" />
    </svg>
  );
}

// Statusbadges: de tekst draagt de betekenis, de kleur volgt de tekst.
const TONE: Record<string, "ok" | "info" | "neutral" | "warn" | "err"> = {
  "bevestigd": "ok",
  "extractie gereed": "ok",
  "rapportage-identiteit bevestigd": "ok",
  "klaar": "ok",
  "leidend": "info",
  "nu": "info",
  "extractie bezig": "info",
  "één bron": "neutral",
  "Fictief": "neutral",
  "keuze nodig": "warn",
  "conflict": "warn",
  "conflicterend": "warn",
  "geen tekst": "warn",
  "verouderd": "warn",
  "ingetrokken": "warn",
  "onvolledig": "warn",
  "geblokkeerd": "warn",
  "ontbrekend": "err",
  "ongeldig": "err",
  "mislukt": "err",
  "ontbreekt": "err",
};

export function Badge({ children }: { children: string }) {
  return <span className={`badge badge-${TONE[children] ?? "neutral"}`}>{children}</span>;
}

// Laden: de bestaande tekst als status, met drie grijze regels.
export function Loading({ children }: { children: string }) {
  return (
    <div role="status" className="loading">
      <p>{children}</p>
      <span className="skeleton" aria-hidden="true" />
      <span className="skeleton" aria-hidden="true" />
      <span className="skeleton" aria-hidden="true" />
    </div>
  );
}

// Een lege lijst: kop, één zin en zo nodig één actie.
export function Empty({ title, children, action }: { title: string; children: ReactNode; action?: ReactNode }) {
  return (
    <div className="empty">
      <p className="empty-title">{title}</p>
      <p>{children}</p>
      {action}
    </div>
  );
}
