"use client";

import { useId, useState, type ReactNode } from "react";
import { Badge, formatAmount, formatMultiple, formatPercent } from "@/components/ui";
import type { components } from "@/generated/api";
import type { Analysis } from "@/lib/api-client";

// Aannames in beeld: het scherm kiest alleen schaal en plaats; elke waarde komt uit de API.
type Picture = components["schemas"]["AannamesInBeeld"];
type Strip = components["schemas"]["Aannamestrook"];
type Dot = components["schemas"]["Aannamestip"];

const roleNames: Record<string, string> = {
  negatief: "Negatief", "bescheiden tegenvaller": "Bescheiden tegenvaller", basis: "Basis", positief: "Positief",
};
const letters: Record<string, string> = { negatief: "N", "bescheiden tegenvaller": "T", basis: "B", positief: "P" };
const absent = "ontbreekt in deze analyse";

export const role = (name: string) => (Object.hasOwn(roleNames, name) ? roleNames[name] : undefined) ?? name;
const letter = (name: string) => (Object.hasOwn(letters, name) ? letters[name] : undefined) ?? name.slice(0, 1).toUpperCase();
const tone = (name: string) => `assume-tone-${Object.hasOwn(letters, name) ? letters[name] : "x"}`;

export function ticks(low: number, high: number): number[] {
  const raw = (high - low) / 5;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((f) => f * power).find((s) => s >= raw) ?? raw;
  const values: number[] = [];
  for (let v = Math.ceil(low / step) * step; v <= high + step / 1000; v += step) values.push(Number(v.toPrecision(12)));
  return values;
}

// Een as om de getoonde waarden, met wat ruimte; alleen voor weergave.
function axis(values: (string | null | undefined)[], room = 0.12) {
  const shown = values.filter((v): v is string => v != null).map(Number).filter(Number.isFinite);
  const min = Math.min(...shown), max = Math.max(...shown);
  const spread = max - min || Math.abs(max) * 0.2 || 0.01;
  const low = min - spread * room, high = max + spread * room;
  return { low, high, at: (value: string | number) => ((Number(value) - low) / (high - low)) * 100 };
}

const signed = (value: string, text: string) => (Number(value) > 0 ? `+${text}` : text);

function short(value: string): string {
  const n = Math.abs(Number(value));
  if (n >= 1e9) return `${formatAmount(String(Number(value) / 1e9), 1)} mrd`;
  if (n >= 1e6) return `${formatAmount(String(Number(value) / 1e6), 1)} mln`;
  return formatAmount(value, 0, 2);
}

function shown(strip: Strip, value: string): string {
  if (strip.eenheid === "multiple") return formatMultiple(value, 1);
  if (strip.eenheid === "bedrag") return short(value);
  return formatPercent(value, 1, 1);
}

function distanceText(strip: Strip): string {
  const turn = strip.omslag;
  if (turn.afstand != null) {
    const condition = strip.sleutel === "k_e" && turn.label ? `, ${turn.label}` : "";
    return `KOPEN bij ≈ ${signed(turn.afstand, formatPercent(turn.afstand, 0, 0))}${condition}`;
  }
  return turn.reden ?? "omslag nog niet gerekend";
}

function turnLabel(strip: Strip): string | null {
  const turn = strip.omslag;
  if (turn.waarde == null) return null;
  const where = strip.sleutel === "kans" && turn.label ? ` ${role(turn.label)}` : turn.label ? ` ${turn.label}` : "";
  return `KOPEN ${shown(strip, turn.waarde)}${where}`;
}

// De strook die het dichtst bij een omslag ligt: de eerste met een omslagafstand. Kop, titelregel
// en de badge ‘dichtst bij omslag’ lezen alle drie deze functie.
export function nearestStrip(picture: Picture): Strip | null {
  return picture.stroken.find((s) => s.omslag.afstand != null) ?? null;
}

// Bijvoorbeeld ‘Verkoopmultiple → KOPEN 22,4× (≈ −8%)’; zonder waarde de afstand in woorden.
export function turnSummary(strip: Strip): string {
  const label = turnLabel(strip);
  const away = strip.omslag.afstand;
  return `${strip.naam}${label && away != null ? " →" : ":"} ${label && away != null ? `${label} (≈ ${signed(away, formatPercent(away, 0, 0))})` : distanceText(strip)}`;
}

// --- Uitkomstschaal -------------------------------------------------------------------------

function outcomeHead(picture: Picture): string {
  if (picture.irr == null) return "Gewogen rendement ontbreekt";
  const rate = formatPercent(picture.irr, 1, 1);
  const gap = picture.verschil_met_eis;
  if (gap == null) return rate;
  if (Number(gap) === 0) return `${rate}: gelijk aan jouw eis`;
  const points = formatPercent(String(Math.abs(Number(gap))), 1, 1, "pp");
  return `${rate}: ${points} ${Number(gap) < 0 ? "onder" : "boven"} jouw eis`;
}

function OutcomeScale({ run, picture }: { run: Analysis; picture: Picture }) {
  const hold = picture.houdgrens;
  const q = picture.q;
  const points = run.scenarios.map((s) => {
    const irr = typeof s.irr.waarde === "string" || typeof s.irr.waarde === "number" ? String(s.irr.waarde) : null;
    return { rol: s.rol, gewicht: s.gewicht, irr };
  });
  const scale = axis([q, hold, picture.irr, ...points.map((p) => p.irr)]);
  const pos = (value: string | number) => `${Math.min(100, Math.max(0, scale.at(value)))}%`;
  // Stippen die elkaar zouden bedekken (ook bij gelijk rendement) krijgen elk een eigen baan.
  const lane = new Map<string, number>();
  const ends: number[] = [];
  for (const p of [...points].filter((p) => p.irr !== null).sort((a, b) => Number(a.irr) - Number(b.irr))) {
    const at = scale.at(p.irr ?? 0);
    let row = ends.findIndex((end) => at - end >= 6);
    if (row < 0) row = ends.length;
    ends[row] = at;
    lane.set(p.rol, row);
  }
  const lanes = Math.max(1, ends.length);
  const zones = [
    hold != null && { key: "verkopen", name: "VERKOPEN", from: scale.low, to: Number(hold) },
    hold != null && { key: "houden", name: "HOUDEN", from: Number(hold), to: Number(q) },
    { key: "kopen", name: "KOPEN", from: Number(q), to: scale.high },
  ].filter((zone): zone is { key: string; name: string; from: number; to: number } => Boolean(zone));
  const label = ["Uitkomst:", outcomeHead(picture) + ";",
    points.map((p) => `${role(p.rol)} ${p.irr === null ? "ontbreekt" : formatPercent(p.irr, 1, 1)}` +
      (p.gewicht != null ? ` bij kans ${formatPercent(p.gewicht, 0, 0)}` : "")).join(", ") + ";",
    hold != null ? `houdgrens ${formatPercent(hold, 1, 1)};` : "", `eis ${formatPercent(q, 1, 1)}.`].filter(Boolean).join(" ");
  return <figure className="assume-outcome">
    <p className="assume-outcome-head mono">{outcomeHead(picture)}</p>
    <div className="assume-outcome-chart" role="img" aria-label={label}>
      <Labels className="assume-labels-top" labels={points.flatMap((p) => p.irr === null ? [] :
        [{ key: p.rol, at: scale.at(p.irr), text: `${letter(p.rol)} ${formatPercent(p.irr, 1, 1)}`, className: "mono" }])} />
      <div className="assume-outcome-bar" aria-hidden="true" style={{ height: `${Math.max(44, lanes * 40)}px` }}>
        {zones.map((zone) => <span key={zone.key} className={`assume-zone assume-zone-${zone.key}`}
          style={{ left: pos(zone.from), width: `calc(${pos(zone.to)} - ${pos(zone.from)})` }} />)}
        {hold != null && <span className="assume-line" style={{ left: pos(hold) }} />}
        <span className="assume-line" style={{ left: pos(q) }} />
        {points.map((p) => {
          if (p.irr === null) return null;
          const size = 14 + 22 * Math.sqrt(Number(p.gewicht ?? 0));
          return <span key={p.rol} className={`assume-dot ${tone(p.rol)}`}
            style={{ left: pos(p.irr), top: `${((lane.get(p.rol) ?? 0) + 0.5) / lanes * 100}%`, width: `${size}px`, height: `${size}px` }}>{letter(p.rol)}</span>;
        })}
      </div>
      <div className="assume-outcome-arrows" aria-hidden="true">
        {picture.irr != null && <div className="assume-outcome-arrow" style={{ left: pos(picture.irr) }}>
          <span>▲</span><span className="mono">gewogen {formatPercent(picture.irr, 1, 1)}</span></div>}
      </div>
      <div className="assume-zone-names" aria-hidden="true">
        {zones.map((zone) => {
          const width = scale.at(zone.to) - scale.at(zone.from);
          return <span key={zone.key} className={`assume-zone-name assume-zone-name-${zone.key}${width < 14 ? " assume-zone-narrow" : ""}`}
            style={{ left: pos((zone.from + zone.to) / 2) }}>{zone.name}</span>;
        })}
        {hold != null && <span className={`assume-tick mono${scale.at(q) - scale.at(hold) < 14 ? " assume-zone-narrow" : ""}`} style={{ left: pos(hold) }}>{formatPercent(hold, 1, 1)}</span>}
        <span className="assume-tick mono" style={{ left: pos(q) }}>eis {formatPercent(q, 1, 1)}</span>
      </div>
    </div>
  </figure>;
}

// --- Stroken --------------------------------------------------------------------------------

type Choice = { strip: string; roles: string[] };

function clusters(strip: Strip, text: (value: string) => string) {
  const groups: { key: string; value: string; dots: Dot[] }[] = [];
  for (const dot of strip.stippen) {
    if (dot.waarde == null) continue;
    const key = text(dot.waarde);
    const group = groups.find((item) => item.key === key);
    if (group) group.dots.push(dot);
    else groups.push({ key, value: dot.waarde, dots: [dot] });
  }
  return groups;
}

function clusterName(dots: Dot[], value: string): string {
  if (dots.length === 1) return value;
  return dots.length === 4 ? `alle vier ${value}` : `${dots.map((d) => letter(d.rol)).join(", ")} ${value}`;
}

type Label = { key: string; at: number; text: string; className?: string };

// Labels die elkaar zouden raken, schuiven naar een volgende rij; aan de rand lijnen ze uit.
// De breedte is geschat op een smalle strook (375 px): ruim 2,5% per teken.
function placed(labels: Label[], perChar = 2.6) {
  const ends: number[] = [];
  return [...labels].sort((a, b) => a.at - b.at).map((label) => {
    const width = label.text.length * perChar;
    const start = label.className?.includes("assume-label-start") || label.at < 12;
    const end = !start && label.at > 88;
    const from = start ? label.at : end ? label.at - width : label.at - width / 2;
    let row = ends.findIndex((last) => from > last + 1);
    if (row < 0) row = ends.length;
    ends[row] = from + width;
    const edge = start ? " assume-label-start" : end ? " assume-label-end" : "";
    return { ...label, row, edge };
  });
}

function Labels({ labels, className }: { labels: Label[]; className: string }) {
  const rows = placed(labels);
  const height = rows.length ? Math.max(...rows.map((l) => l.row)) + 1 : 0;
  return <div className={`assume-labels ${className}`} aria-hidden="true" style={{ height: `${height * 16}px` }}>
    {rows.map((label) => <span key={label.key} className={`${label.className ?? ""}${label.edge}`}
      style={{ left: `${label.at}%`, top: `${label.row * 16}px` }}>{label.text}</span>)}
  </div>;
}

function StripChart({ strip, choice, onChoose }: { strip: Strip; choice: Choice | null; onChoose: (roles: string[]) => void }) {
  const text = (value: string) => shown(strip, value);
  const groups = clusters(strip, text);
  const history = strip.historie;
  const scale = axis([...strip.stippen.map((d) => d.waarde), strip.anker, strip.gewogen, strip.omslag.waarde,
    history?.laag, history?.hoog]);
  const pos = (value: string | number) => `${scale.at(value)}%`;
  if (groups.length === 0) return <p className="muted">Scenariowaarden ontbreken{strip.gewogen_reden ? `: ${strip.gewogen_reden}` : "."}</p>;
  const years = history && history.van && history.tot ? (history.van === history.tot ? ` ${history.van}` : ` ${history.van}–${history.tot}`) : "";
  const top = ([
    history ? { key: "historie", at: scale.at(history.laag), text: `eigen historie${years}`, className: "assume-label-start" } : null,
    strip.anker != null && { key: "anker", at: scale.at(strip.anker), text: `${strip.anker_label ?? "nu"} ${text(strip.anker)}`, className: "mono" },
    strip.omslag.waarde != null && { key: "omslag", at: scale.at(strip.omslag.waarde), text: `◆ KOPEN ${text(strip.omslag.waarde)}`, className: "mono assume-label-turn" },
  ] as (Label | null | false)[]).filter((label): label is Label => Boolean(label));
  // Elk scenario met zijn eigen groei in jaar 5, ook als stippen samenvallen.
  const below: Label[] = strip.stippen.flatMap((dot) => dot.waarde == null || dot.onder == null ? [] :
    [{ key: dot.rol, at: scale.at(dot.waarde), text: `${letter(dot.rol)} ${formatPercent(dot.onder, 1, 1)}`, className: "mono" }]);
  return <div className="assume-chart">
    <Labels labels={top} className="assume-labels-top" />
    <div className="assume-track">
      {history && <span className="assume-history" style={{ left: pos(history.laag), width: `calc(${pos(history.hoog)} - ${pos(history.laag)})` }} />}
      {strip.anker != null && <span className="assume-anchor" style={{ left: pos(strip.anker) }} />}
      {strip.omslag.waarde != null && <span className="assume-turn" style={{ left: pos(strip.omslag.waarde) }} aria-hidden="true">◆</span>}
      {strip.gewogen != null && <span className="assume-weighted" style={{ left: pos(strip.gewogen) }}
        title={`gewogen ${text(strip.gewogen)}`} />}
      {groups.map((group) => {
        const roles = group.dots.map((d) => d.rol);
        const basis = roles.includes("basis");
        const chosen = choice?.strip === strip.sleutel && roles.some((r) => choice.roles.includes(r));
        const name = clusterName(group.dots, text(group.value));
        const at = scale.at(group.value);
        return <button key={group.key} type="button" className={`assume-pick${basis ? " assume-pick-basis" : ""}`}
          style={{ left: pos(group.value) }} aria-pressed={chosen} aria-expanded={chosen}
          aria-label={`${group.dots.map((d) => role(d.rol)).join(", ")}: ${strip.naam} ${text(group.value)}; onderbouwing`}
          onClick={() => onChoose(roles)}>
          <span className={`assume-dot ${tone(group.dots.length > 1 ? "basis" : roles[0] ?? "")}`} aria-hidden="true">
            {group.dots.length > 1 ? group.dots.length : letter(roles[0] ?? "")}</span>
          <span className={`assume-dot-value mono${at < 12 ? " assume-label-start" : at > 88 ? " assume-label-end" : ""}`}
            aria-hidden="true">{name}</span>
        </button>;
      })}
    </div>
    <div className="assume-axis" aria-hidden="true">
      {ticks(scale.low, scale.high).map((tick) => <span key={tick} style={{ left: pos(tick) }} className="mono">{text(String(tick))}</span>)}
    </div>
    {below.length > 0 && <>
      <p className="assume-below-title">omzetgroei in jaar 5</p>
      <Labels labels={below} className="assume-labels-below" />
    </>}
  </div>;
}

function ShareBar({ strip, choice, onChoose, onNew }: { strip: Strip; choice: Choice | null; onChoose: (roles: string[]) => void; onNew: () => void }) {
  const dots = strip.stippen.filter((d) => d.waarde != null);
  const parts = dots.map((dot, i) => ({ dot, width: Number(dot.waarde) * 100,
    from: dots.slice(0, i).reduce((sum, d) => sum + Number(d.waarde) * 100, 0) }));
  const turn = strip.omslag;
  const target = parts.find((part) => part.dot.rol === turn.label);
  // Het gestippelde vak toont het scenario op zijn omslaggewicht, ten koste van de andere.
  const grown = turn.waarde != null && target ? Math.min(100, Number(turn.waarde) * 100) : null;
  const boxFrom = grown !== null && target ? (target.from + target.width >= 99.9 ? 100 - grown : target.from) : 0;
  return <div className="assume-chart">
    <div className="assume-share">
      {parts.map(({ dot, from, width }) => {
        const chosen = choice?.strip === strip.sleutel && choice.roles.includes(dot.rol);
        return <button key={dot.rol} type="button" className={`assume-share-part ${tone(dot.rol)}`}
          style={{ left: `${from}%`, width: `${width}%` }} aria-pressed={chosen} aria-expanded={chosen}
          aria-label={`${role(dot.rol)}: kans ${formatPercent(dot.waarde ?? "0", 0, 1)}; onderbouwing`} onClick={() => onChoose([dot.rol])}>
          <span aria-hidden="true">{letter(dot.rol)} {formatPercent(dot.waarde ?? "0", 0, 0)}</span>
        </button>;
      })}
      {grown !== null && <span className="assume-share-turn" aria-hidden="true"
        style={{ left: `${boxFrom}%`, width: `${grown}%` }} />}
    </div>
    <p className="assume-share-note">
      {grown !== null && target && <span className="mono">◆ KOPEN bij {role(target.dot.rol)} {formatPercent(turn.waarde ?? "0", 0, 0)} </span>}
      <button type="button" className="link" onClick={onNew}>wijzigen</button>
    </p>
  </div>;
}

function stripSentence(strip: Strip, picture: Picture): ReactNode {
  if (strip.waarschuwingen.length > 0) {
    return <span className="assume-warn">{strip.waarschuwingen.map((w) => `⚠ ${w}`).join(" · ")}</span>;
  }
  if (strip.sleutel === "omzet") {
    const basis = picture.groei.find((g) => g.rol === "basis")?.groei[0];
    const ttm = picture.ttm_groei != null ? `laatste twaalf maanden ${formatPercent(picture.ttm_groei, 1, 1)}` :
      `groei laatste twaalf maanden: ${picture.ttm_reden ?? "ontbreekt"}`;
    return <>{basis != null && `Basis groeit ${formatPercent(basis, 1, 1)} in jaar 1; `}{ttm}.</>;
  }
  if (strip.sleutel === "verkoopmultiple" && strip.gewogen != null) return <>Open stip: gewogen {shown(strip, strip.gewogen)}.</>;
  if (strip.gewogen_reden) return <span className="muted">{strip.gewogen_reden}</span>;
  return null;
}

function Support({ strip, roles, onClose }: { strip: Strip; roles: string[]; onClose: () => void }) {
  const dots = strip.stippen.filter((d) => roles.includes(d.rol));
  const anchor = strip.anker != null ? `${strip.anker_label ?? "nu"} ${shown(strip, strip.anker)}` : strip.anker_reden ?? "geen anker";
  const history = strip.historie ? `; eigen historie ${shown(strip, strip.historie.laag)} – ${shown(strip, strip.historie.hoog)}` : "";
  const turn = strip.omslag.waarde != null ? `${turnLabel(strip)} (${distanceText(strip)})` : distanceText(strip);
  return <div className="assume-support" role="region" aria-label={`Onderbouwing ${strip.naam}`}>
    <dl className="analysis-fields">
      <div><dt>Anker</dt><dd>{anchor}{history}</dd></div>
      {dots.map((dot) => <div key={dot.rol}><dt>Reden {role(dot.rol)}{dot.waarde != null && <> · <span className="mono">{shown(strip, dot.waarde)}</span></>}</dt>
        <dd>{dot.reden ?? <span className="muted">geen reden in deze analyse</span>}</dd></div>)}
      <div><dt>Wat het oordeel wijzigt</dt><dd>{turn}</dd></div>
      <div><dt>Tegenargument</dt>{strip.tegenargument ? <dd>{strip.tegenargument}</dd> : <dd className="muted">{absent}</dd>}</div>
    </dl>
    <button type="button" className="btn-sm" onClick={onClose}>sluiten</button>
  </div>;
}

function Strips({ picture, onNew }: { picture: Picture; onNew: () => void }) {
  const [choice, setChoice] = useState<Choice | null>(null);
  const first = nearestStrip(picture)?.sleutel;
  return <>
    <p className="assume-legend" aria-hidden="true">
      <span><span className="assume-legend-dot" /> scenario</span>
      <span><span className="assume-legend-anchor" /> nu</span>
      <span><span className="assume-legend-history" /> eigen historie</span>
      <span>◆ KOPEN</span>
      <span><span className="assume-legend-weighted" /> gewogen</span>
    </p>
    <ol className="assume-strips">{picture.stroken.map((strip) => {
      const open = choice?.strip === strip.sleutel ? choice : null;
      const choose = (roles: string[]) => setChoice(open && open.roles.join() === roles.join() ? null : { strip: strip.sleutel, roles });
      return <li key={strip.sleutel} className="assume-strip">
        <div className="assume-strip-name">
          <h4>{strip.naam}{strip.maat && <small className="muted"> · {strip.maat}</small>}</h4>
          <p className={strip.omslag.afstand == null ? "muted" : undefined}>{distanceText(strip)}</p>
          {strip.sleutel === first && <Badge tone="neutral">dichtst bij omslag</Badge>}
        </div>
        {strip.sleutel === "kans" ? <ShareBar strip={strip} choice={open} onChoose={choose} onNew={onNew} /> :
          <StripChart strip={strip} choice={open} onChoose={choose} />}
        <p className="assume-strip-note">{stripSentence(strip, picture)}</p>
        {open && <Support strip={strip} roles={open.roles} onClose={() => setChoice(null)} />}
      </li>;
    })}</ol>
  </>;
}

// --- Ingeklapt ------------------------------------------------------------------------------

function Folded({ title, line, open, children }: { title: string; line: string; open?: boolean; children: ReactNode }) {
  return <details className="analysis-sub assume-fold" open={open || undefined}>
    <summary><span className="assume-fold-title">{title}</span> <span className="assume-fold-line">{line}</span></summary>
    {children}
  </details>;
}

type End = { key: string; top: number; long: string; short: string; value: string; ref: boolean };

// Eindlabels van boven naar onder, minstens 10% van de hoogte uit elkaar.
function spread(ends: End[], gap = 10): End[] {
  const sorted = [...ends].sort((a, b) => a.top - b.top);
  sorted.forEach((end, i) => { if (i > 0) end.top = Math.max(end.top, (sorted[i - 1]?.top ?? 0) + gap); });
  return sorted;
}

function GrowthChart({ picture }: { picture: Picture }) {
  const lines = picture.groei.filter((g) => g.groei.some((v) => v != null));
  const references = [
    picture.ttm_groei != null && { key: "ttm", value: picture.ttm_groei, long: "laatste twaalf maanden", short: "12 mnd" },
    picture.boekjaargroei != null && { key: "boekjaar", value: picture.boekjaargroei,
      long: `boekjaar ${picture.boekjaar ?? ""}`.trim(), short: picture.boekjaar ?? "boekjaar" },
  ].filter((item): item is { key: string; value: string; long: string; short: string } => Boolean(item));
  if (lines.length === 0) return <p className="muted">Geen groei per jaar in deze analyse.</p>;
  const years = Math.max(...lines.map((g) => g.groei.length));
  const scale = axis([...lines.flatMap((g) => g.groei), ...references.map((r) => r.value)], 0.15);
  const y = (value: string | number) => 100 - scale.at(value);
  const x = (index: number) => years === 1 ? 50 : (index / (years - 1)) * 100;
  const ends: End[] = [
    ...lines.flatMap((g) => {
      const last = g.groei.at(-1);
      return last == null ? [] : [{ key: g.rol, top: y(last), long: role(g.rol), short: letter(g.rol), value: formatPercent(last, 1, 1), ref: false }];
    }),
    ...references.map((r) => ({ key: r.key, top: y(r.value), long: r.long, short: r.short, value: formatPercent(r.value, 1, 1), ref: true })),
  ];
  const label = ["Groei per jaar:", ...lines.map((g) => `${role(g.rol)} ${g.groei.map((v) => v == null ? "ontbreekt" : formatPercent(v, 1, 1)).join(", ")};`),
    ...references.map((r) => `${r.long} ${formatPercent(r.value, 1, 1)}.`)].join(" ");
  return <figure className="assume-growth" role="img" aria-label={label}>
    <div className="assume-growth-plot" aria-hidden="true">
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" focusable="false">
        {references.map((r) => <line key={r.key} x1="0" x2="100" y1={y(r.value)} y2={y(r.value)} className="assume-growth-ref" />)}
        {lines.map((g) => <polyline key={g.rol} className={`assume-growth-line ${tone(g.rol)}`}
          points={g.groei.map((v, i) => v == null ? null : `${x(i)},${y(v)}`).filter(Boolean).join(" ")} />)}
      </svg>
      {spread(ends).map((end) => <span key={end.key} className={`assume-growth-name${end.ref ? " assume-growth-ref-label" : ""}`}
        style={{ top: `${end.top}%` }}><span className="assume-long">{end.long}</span><span className="assume-short">{end.short}</span>
        {" "}<span className="mono">{end.value}</span></span>)}
    </div>
    <div className="assume-axis assume-growth-years" aria-hidden="true">
      {Array.from({ length: years }, (_, i) => <span key={i} style={{ left: `${x(i)}%` }}>jaar {i + 1}</span>)}
    </div>
  </figure>;
}

function growthLine(picture: Picture): string {
  const basis = picture.groei.find((g) => g.rol === "basis")?.groei[0];
  return [basis != null ? `Basis ${formatPercent(basis, 1, 1)} in jaar 1` : null,
    picture.ttm_groei != null ? `laatste twaalf maanden ${formatPercent(picture.ttm_groei, 1, 1)}` : "laatste twaalf maanden ontbreekt",
  ].filter(Boolean).join(" · ");
}

function money(value: string | null | undefined): string {
  return value == null ? "—" : short(value);
}

function Others({ picture }: { picture: Picture }) {
  return <>
    <div className="table-box"><table className="table analysis-table table-fit" aria-label="Overige aannames">
      <thead><tr><th scope="col">Scenario</th><th scope="col" className="num">Kasbuffer jaar 1</th>
        <th scope="col" className="num">Uitkering jaar 1 (%)</th><th scope="col" className="num">Inkoop over {picture.horizon} jaar</th></tr></thead>
      <tbody>{picture.overige.map((row) => <tr key={row.rol}>
        <td data-label="Scenario">{role(row.rol)}</td>
        <td data-label="Kasbuffer jaar 1" className="num mono">{money(row.kasbuffer)}</td>
        <td data-label="Uitkering jaar 1 (%)" className="num mono">{row.uitkering == null ? "—" : formatPercent(row.uitkering, 0, 1, "").trim()}</td>
        <td data-label={`Inkoop over ${picture.horizon} jaar`} className="num mono">{money(row.inkoop)}</td>
      </tr>)}</tbody>
    </table></div>
  </>;
}

export function Assumptions({ run, decision, decisionLine, onNew }: {
  run: Analysis; decision: ReactNode; decisionLine: string; onNew: () => void;
}) {
  const titleId = useId();
  const picture = run.aannames;
  const horizon = `Horizon ${run.h} jaar${run.h === 5 ? ", standaard" : ""}.`;
  return <section className="card assume" aria-labelledby={titleId}>
    <div className="card-h"><h2 id={titleId}>Aannames</h2></div>
    <div className="card-b">
      {picture == null ? <p className="muted">Aannames in beeld: niet in deze versie.</p> : <>
        <OutcomeScale run={run} picture={picture} />
        <Strips picture={picture} onNew={onNew} />
        <Folded title="Groei per jaar" line={growthLine(picture)}><GrowthChart picture={picture} /></Folded>
        <Folded title="Overige aannames"
          line={picture.overige_waarschuwingen.length > 0 ? `⚠ ${picture.overige_waarschuwingen.join(" · ")}` : "kasbuffer, uitkering en inkoop per scenario"}>
          <Others picture={picture} /></Folded>
      </>}
      <Folded title="Jouw beslissing" line={`${decisionLine} · horizon ${run.h} jaar`}>
        {decision}<p>{horizon}</p></Folded>
    </div>
  </section>;
}
