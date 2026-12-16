import { useEffect, useId, useRef, useState, type ReactNode } from "react";

// Kleine bouwstenen van de huisstijl; de kleuren komen uit de tokens in globals.css.

export function Logo({ size = 32 }: { size?: number }) {
  return (
    <svg className="logo" viewBox="0 0 32 32" width={size} height={size} aria-hidden="true" focusable="false">
      <path className="logo-mark" d="M16 2L4 28h6l6-14 6 14h6L16 2zm0 8l4 10h-8l4-10z" />
      <path className="logo-accent" d="M14 18l-3 3 5 5 10-12-3-2-7 8-2-2z" />
    </svg>
  );
}

// De tekens van Dekking en het documentenraster: het teken draagt de betekenis, de kleur volgt
// de badges. `text` is de verborgen tekst; een cel kan een eigen, volledigere tekst geven.
export const MARKS = {
  ok: { sign: "✓", text: "bruikbaar" },
  none: { sign: "–", text: "telt niet" },
  missing: { sign: "✕", text: "ontbreekt" },
  error: { sign: "!", text: "uitzondering" },
  busy: { sign: "…", text: "bezig" },
} as const;

export function MarkSign({ mark, text }: { mark: keyof typeof MARKS; text?: string }) {
  return <><span className={`mark mark-${mark}`} aria-hidden="true">{MARKS[mark].sign}</span>
    <span className="visually-hidden">{text ?? MARKS[mark].text}</span></>;
}

// Statusbadges: de tekst draagt de betekenis, de kleur volgt de tekst.
const TONE: Record<string, "ok" | "info" | "neutral" | "warn" | "err"> = {
  "bevestigd": "ok",
  "extractie gereed": "ok",
  "rapportage-identiteit bevestigd": "ok",
  "klaar": "ok",
  "q gehaald": "ok",
  "leidend": "info",
  "afgeleid": "info",
  "nu": "info",
  "bezig": "info",
  "extractie bezig": "info",
  "wordt gelezen": "info",
  "wordt opgesteld": "info",
  "laatste poging": "warn",
  "één bron": "neutral",
  "Fictief": "neutral",
  "niet van toepassing": "neutral",
  "keuze nodig": "warn",
  "conflict": "warn",
  "conflicterend": "warn",
  "geen tekst": "warn",
  "verouderd": "warn",
  "ingetrokken": "warn",
  "onvolledig": "warn",
  "geblokkeerd": "warn",
  "q niet gehaald": "warn",
  "conditioneel": "warn",
  "kasbrug wijkt af": "warn",
  "geen oplossing in het interval": "warn",
  "ontbrekend": "err",
  "ongeldig": "err",
  "mislukt": "err",
  "ontbreekt": "err",
};

// `tone` alleen voor een status met een wisselende tekst, zoals "stap 2 van 4".
export function Badge({ children, tone }: { children: string; tone?: "ok" | "info" | "neutral" | "warn" | "err" }) {
  return <span className={`badge badge-${tone ?? TONE[children] ?? "neutral"}`}>{children}</span>;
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

export function LoadError({ children, onRetry }: { children: ReactNode; onRetry: () => void }) {
  return <div className="card card-b" role="alert">
    <p>{children}</p>
    <button type="button" onClick={onRetry}>Opnieuw proberen</button>
  </div>;
}

// Een bron waar een kaart op steunt: `name` in de melding, `see` het onderdeel waar de bron staat.
export type Source = { name: string; see: string; state: "ready" | "loading" | "failed" };

// De laadregel voor een kaart: alleen gegevens uit bronnen die volledig geladen zijn. Kon een
// bron niet laden, dan is de kaart onbekend; laadt of herlaadt er een, dan `Loading`. Melding en
// laden staan in de body van de kaart (`card-b`); de inhoud zelf plaatst de kaart.
export function SourceGate({ card, sources, loading, children }: {
  card: string; sources: Source[]; loading: string; children: () => ReactNode;
}) {
  const failed = sources.filter((source) => source.state === "failed");
  if (failed.length > 0) {
    const names = failed.map((source) => source.name).join(" en ");
    const see = [...new Set(failed.map((source) => source.see))].join(" en ");
    return <div className="card-b">
      <p className="muted">{card} is onbekend: {names} {failed.length > 1 ? "zijn" : "is"} niet geladen; zie {see}.</p>
    </div>;
  }
  if (sources.some((source) => source.state === "loading")) return <div className="card-b"><Loading>{loading}</Loading></div>;
  return <>{children()}</>;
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

// Datum en tijd in lokale tijd, "13 nov 2026, 15:01"; de enige plek met toLocaleString
// voor een tijdstip.
export function formatDateTime(value: string): string {
  return new Date(value).toLocaleString("nl-NL", { dateStyle: "medium", timeStyle: "short" });
}

// Een tijdstip van vandaag als "22:53"; een ander dag via formatDateTime.
export function formatTime(value: string): string {
  const date = new Date(value);
  if (date.toDateString() !== new Date().toDateString()) return formatDateTime(value);
  return date.toLocaleTimeString("nl-NL", { hour: "2-digit", minute: "2-digit" });
}

export function SetupTask({ title, busy = false, startedAt, children }: {
  title: string; busy?: boolean; startedAt?: string | null; children: ReactNode;
}) {
  return <div className="setup-task">
    <div className="setup-task-status" role="status">
      {busy && <span className="setup-spinner" aria-hidden="true" />}
      <div>
        <p className="setup-task-title">{title}</p>
      </div>
      {startedAt && <time className="muted" dateTime={startedAt}>gestart {formatTime(startedAt)}</time>}
    </div>
    {busy && <p>Jij hoeft nu niets te doen. Laat deze pagina open tot de import klaar is.</p>}
    {children}
  </div>;
}

// Een losse datum, "13 nov 2026". Een kale datum (`2026-11-13`) telt als lokale dag, zodat
// hij niet door de tijdzone een dag verschuift.
export function formatDate(value: string): string {
  const day = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
  const date = day ? new Date(Number(day[1]), Number(day[2]) - 1, Number(day[3])) : new Date(value);
  return date.toLocaleDateString("nl-NL", { dateStyle: "medium" });
}

export function formatQuarter(end: string): string {
  return `K${Math.ceil(Number(end.slice(5, 7)) / 3)} ${end.slice(0, 4)}`;
}

// Een periode, "30 dec 2024 – 28 dec 2025": twee datums via formatDate, met een halve kastlijn.
export function formatPeriod(start: string, end: string): string {
  return `${formatDate(start)} – ${formatDate(end)}`;
}

export function formatMeasurementPeriod(period: { kind?: unknown; label?: unknown; start?: unknown; end?: unknown }): string | null {
  if (period.kind === "boekjaar" && typeof period.label === "string") return `boekjaar ${period.label}`;
  if (typeof period.end !== "string") return null;
  if (period.kind === "ttm") return `twaalf maanden t/m ${formatDate(period.end)}`;
  return typeof period.start === "string" ? formatPeriod(period.start, period.end) : null;
}

function displayMinus(value: string): string {
  return value.replace(/^-/, "−");
}

// Cijfergroepering op de decimale tekst zelf zodat elk cijfer behouden blijft.
export function groupDigits(value: string): string {
  const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(value);
  const whole = match?.[2];
  if (!match || whole === undefined) return displayMinus(value);
  const [, sign, , fraction] = match;
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return displayMinus(`${sign}${grouped}${fraction === undefined ? "" : `,${fraction}`}`);
}

// Een bedrag of koers in Nederlandse notatie ("1.234,50"), met `min` tot `max` decimalen.
// De API levert het getal als decimale tekst; alleen de weergave rondt af.
export function formatAmount(value: string, min = 2, max = min): string {
  return displayMinus(Number(value).toLocaleString("nl-NL", { minimumFractionDigits: min, maximumFractionDigits: max }));
}

export function formatPercent(value: string, min = 2, max = min, unit = "%"): string {
  const shown = new Intl.NumberFormat("nl-NL", {
    style: "percent", minimumFractionDigits: min, maximumFractionDigits: max,
  }).formatToParts(Number(value));
  return shown.map(({ type, value: part }) =>
    type === "percentSign" ? (unit === "%" ? unit : ` ${unit}`) :
      type === "minusSign" ? "−" : part,
  ).join("");
}

export function formatMultiple(value: string, decimals = 2): string {
  return `${formatAmount(value, decimals)}×`;
}

// De uitkomst van een handeling: één regel, met het tijdstip in de tekst.
export function StatusLine({ children, id }: { children: ReactNode; id?: string }) {
  return <p id={id} role="status" className="status-line">{children}</p>;
}

// Destructieve bevestiging: de kop als vraag, één zin over wat verdwijnt, eerst de veilige
// knop en dan de destructieve. `extra` staat tussen de zin en de knoppen (een regel of een
// veld); `confirmDisabled` houdt de destructieve knop uit tot de bevestiging compleet is.
export function ConfirmBlock({ title, children, extra, confirmLabel, confirmDisabled, onConfirm, onCancel }: {
  title: string;
  children: ReactNode;
  extra?: ReactNode;
  confirmLabel: string;
  confirmDisabled?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  const heading = useId();
  return (
    <div role="dialog" aria-labelledby={heading} className="confirm">
      <h3 id={heading}>{title}</h3>
      <p>{children}</p>
      {extra}
      <div className="actions">
        <button type="button" onClick={onCancel}>Annuleren</button>
        <button type="button" className="btn-danger" disabled={confirmDisabled} onClick={onConfirm}>{confirmLabel}</button>
      </div>
    </div>
  );
}

// `danger`: de bevestiging is onomkeerbaar en krijgt een rode knop.
export type Ask = {
  // Zonder `confirm` alleen de tweede knop: een melding die niets laat doorgaan.
  label: string; text: ReactNode; confirm?: string; cancel: string; onConfirm?: () => void; danger?: boolean;
};

// Een modale vraag, zoals bij onopgeslagen invoer; Escape of de tweede knop annuleert.
export function Question({ ask, onClose }: { ask: Ask; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const element = dialog.current;
    if (element && !element.open) element.showModal();
    return () => element?.close();
  }, []);
  return (
    <dialog ref={dialog} aria-label={ask.label} className="confirm note-question"
      onCancel={(event) => { event.preventDefault(); onClose(); }}>
      <p>{ask.text}</p>
      {ask.confirm && <button type="button" className={ask.danger ? "btn-danger" : undefined}
        onClick={() => { onClose(); ask.onConfirm?.(); }}>{ask.confirm}</button>}
      <button type="button" autoFocus onClick={onClose}>{ask.cancel}</button>
    </dialog>
  );
}

// Een sectie opent bij het laden als `auto` geldt en ook als `auto` later gaat gelden; wat Erwin
// zelf klapt, blijft tot `reset` verandert (hij verliet het tabblad).
// `openOn`: elke verhoging opent de sectie, bijvoorbeeld vanuit een link elders op de pagina.
export function Fold({ id: anchor, title, line, badge, auto = false, followAuto = false, reset, openOn = 0, children }: {
  id?: string; title: string; line: string; badge?: string | null; auto?: boolean; followAuto?: boolean;
  reset: number; openOn?: number; children: ReactNode;
}) {
  const id = useId();
  const [opened, setOpen] = useState<boolean | null>(followAuto ? null : auto);
  const open = opened ?? auto;
  const [seen, setSeen] = useState({ auto, reset, openOn });
  if (seen.auto !== auto || seen.reset !== reset || seen.openOn !== openOn) {
    setSeen({ auto, reset, openOn });
    if (seen.reset !== reset) setOpen(followAuto ? null : auto);
    else if (seen.openOn !== openOn) setOpen(true);
    else if (auto && !followAuto) setOpen(true);
  }
  return <section id={anchor} className="card fold" aria-labelledby={`${id}t`}>
    <h2 className="fold-h">
      <button type="button" className="fold-toggle" aria-expanded={open} aria-controls={`${id}b`} onClick={() => setOpen(!open)}>
        <span id={`${id}t`} className="fold-title">{title}</span>
        <span className="fold-line" title={line}>{badge && <Badge>{badge}</Badge>} {line}</span>
        <svg className="fold-arrow" aria-hidden="true" focusable="false" width="16" height="16" viewBox="0 0 16 16"><path d="m6 3 5 5-5 5" fill="none" stroke="currentColor" strokeWidth="1.6" /></svg>
      </button>
    </h2>
    <div id={`${id}b`} className="card-b fold-b" hidden={!open}>{children}</div>
  </section>;
}

// Tekst ingeklapt tot drie of vier regels, met een knop voor de volledige tekst.
export function Clamp({ lines, label, children }: { lines: 3 | 4; label: string; children: ReactNode }) {
  const [full, setFull] = useState(false);
  return <div className="clamp-box">
    <div className={full ? undefined : `clamp-${lines}`}>{children}</div>
    <button type="button" className="link" aria-expanded={full} onClick={() => setFull(!full)}>{full ? "Korter" : label}</button>
  </div>;
}
