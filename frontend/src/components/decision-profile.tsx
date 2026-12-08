"use client";

import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { useLock } from "@/components/lock-state";
import { LoadError, Loading, StatusLine, formatDateTime, formatPercent, formatTime } from "@/components/ui";
import { errorMessage, getDecisionProfile, isUnauthorized, putDecisionProfile, type DecisionProfile } from "@/lib/api-client";

export const normVelden = [
  ["q", "Koopnorm q"],
  ["houdgrens", "Houdgrens"],
  ["verliesbudget", "Verliesbudget"],
  ["concentratiegrens", "Concentratiegrens"],
] as const;
export type Norm = (typeof normVelden)[number][0];
type FormValues = Record<Norm, string>;

export function shiftDecimal(value: string, places: number): string {
  const [coefficient = "", exponent] = value.toLowerCase().split("e");
  const [whole = "", fraction = ""] = coefficient.split(".");
  const digits = whole + fraction;
  const shift = Number(exponent ?? 0) + places;
  if (Math.abs(shift) > 100) return `${coefficient}e${shift}`;
  const point = whole.length + shift;
  const left = digits.slice(0, Math.max(0, point)).padEnd(Math.max(0, point), "0");
  const right = "0".repeat(Math.max(0, -point)) + digits.slice(Math.max(0, point));
  return `${left.replace(/^0+/, "") || "0"}${right ? `.${right.replace(/0+$/, "")}` : ""}`.replace(/\.$/, "");
}

export function fraction(value: string): string | null {
  const clean = value.trim().replace(",", ".");
  return /^\d+(\.\d+)?$/.test(clean) ? shiftDecimal(clean, -2) : null;
}

export const percentText = (value: string | null) => value === null ? "" : shiftDecimal(value, 2).replace(".", ",");

export const normDiffers = (value: string, old: string | null) =>
  value.trim() === "" ? old !== null : old === null || fraction(value) !== shiftDecimal(old, 0);

export function normValue(value: string): string | null {
  const rate = fraction(value);
  return rate !== null && Number(rate) > 0 && Number(rate) <= 1 ? rate : null;
}

export const invalidNorm = "Geef een percentage boven 0 en hoogstens 100.";
export const holdAboveQ = (q: string) => `De houdgrens mag niet boven de koopnorm van ${formatPercent(q)} liggen.`;

export function normsLine(profile: DecisionProfile, qLabel = "koopnorm q"): string {
  return [`${qLabel} ${formatPercent(profile.q)}`, `houdgrens ${profile.houdgrens === null ? "uit" : formatPercent(profile.houdgrens)}`,
    `verliesbudget ${formatPercent(profile.verliesbudget)}`, `concentratiegrens ${formatPercent(profile.concentratiegrens)}`].join(" · ");
}

export function useDecisionProfile(onLocked: () => void, active = true) {
  const [profile, setProfile] = useState<DecisionProfile | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (!active) return;
    const controller = new AbortController();
    getDecisionProfile(controller.signal).then(setProfile, (error: unknown) => {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setFailure(errorMessage(error));
    });
    return () => controller.abort();
  }, [active, attempt, onLocked]);
  return { profile, setProfile, failure, retry: () => { setFailure(null); setAttempt((value) => value + 1); } };
}

function formValues(profile: DecisionProfile): FormValues {
  return {
    q: percentText(profile.q), houdgrens: percentText(profile.houdgrens),
    verliesbudget: percentText(profile.verliesbudget), concentratiegrens: percentText(profile.concentratiegrens),
  };
}

export function DecisionProfileForm({ profile, onLocked, onSaved, onCancel }: {
  profile: DecisionProfile; onLocked: () => void; onSaved: (profile: DecisionProfile) => void; onCancel?: () => void;
}) {
  const id = useId();
  const [values, setValues] = useState(() => formValues(profile));
  const [failure, setFailure] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  const q = normValue(values.q);
  const hold = normValue(values.houdgrens);
  const loss = normValue(values.verliesbudget);
  const concentration = normValue(values.concentratiegrens);
  const holdError = values.houdgrens.trim() !== "" && hold === null ? invalidNorm :
    q !== null && hold !== null && Number(hold) > Number(q) ? holdAboveQ(q) : null;
  const errors = {
    q: q === null ? invalidNorm : null, houdgrens: holdError,
    verliesbudget: loss === null ? invalidNorm : null, concentratiegrens: concentration === null ? invalidNorm : null,
  };
  const invalid = Object.values(errors).some(Boolean);

  async function save() {
    if (pending.current || invalid || q === null || loss === null || concentration === null) return;
    const controller = new AbortController();
    pending.current = controller;
    setSaving(true);
    setFailure(null);
    try {
      const updated = await putDecisionProfile({ q, houdgrens: hold, verliesbudget: loss, concentratiegrens: concentration }, controller.signal);
      if (controller.signal.aborted) return;
      setValues(formValues(updated));
      onSaved(updated);
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) onLocked();
      else setFailure(errorMessage(error));
    } finally {
      pending.current = null;
      if (!controller.signal.aborted) setSaving(false);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void save();
  }

  const input = (key: Norm, label: string) => <>
    <input id={`${id}-${key}`} aria-label={`${label} (%)`} inputMode="decimal" value={values[key]} disabled={saving}
      aria-invalid={errors[key] ? true : undefined} aria-describedby={errors[key] ? `${id}-${key}-fout` : undefined}
      onChange={(event) => setValues({ ...values, [key]: event.target.value })} />
    {errors[key] && <small id={`${id}-${key}-fout`} role="alert">{errors[key]}</small>}
  </>;

  return <form className={onCancel ? "analysis-profile" : undefined} onSubmit={submit}
    aria-labelledby={onCancel ? `${id}-kop` : undefined}>
    {onCancel ? <>
      <h3 id={`${id}-kop`}>Standaardnormen wijzigen</h3>
      <div className="table-box"><table className="table table-fit">
        <thead><tr><th scope="col">Norm</th><th scope="col" className="num">Nu (%)</th><th scope="col" className="num">Nieuw (%)</th></tr></thead>
        <tbody>{normVelden.map(([key, label]) => <tr key={key}>
          <th scope="row"><label htmlFor={`${id}-${key}`}>{label}</label>
            {key === "q" && <small className="muted">nominaal, vóór belasting en kosten</small>}
            {key === "houdgrens" && <small className="muted">leeg zet de houdgrens uit</small>}</th>
          <td className="num">{profile[key] === null ? "uit" : formatPercent(profile[key], 0, 2, "").trim()}</td>
          <td className="num">{input(key, label)}
            {normDiffers(values[key], profile[key]) && <small>gewijzigd</small>}</td>
        </tr>)}</tbody>
      </table></div>
      <p className="muted">Geldt voor eerste analyses. Bestaande analyses houden hun normen. Voor eigen normen maak je een variant.</p>
    </> : normVelden.map(([key, label]) => <div className="form-row" key={key}>
      <label htmlFor={`${id}-${key}`}>{label} (%)</label>
      {input(key, label)}
      {key === "houdgrens" && <small>Leeg schakelt de houdgrens uit.</small>}
    </div>)}
    {failure && <LoadError onRetry={() => void save()}>{failure}</LoadError>}
    <div className="actions">
      <button type="submit" className={onCancel ? "btn" : "btn-primary"} disabled={saving || invalid}>
        {saving ? "Bezig…" : onCancel ? "Standaard bewaren" : "Normen bewaren"}
      </button>
      {onCancel && <button type="button" className="link" disabled={saving} onClick={onCancel}>Annuleren</button>}
    </div>
  </form>;
}

export function DecisionProfileCard() {
  const { locked, lockOut } = useLock();
  const { profile, setProfile, failure, retry } = useDecisionProfile(lockOut, !locked);
  const [saved, setSaved] = useState<string | null>(null);
  if (locked) return null;
  return <section className="card">
    <div className="card-h"><h2>Persoonlijke normen</h2></div>
    <div className="card-b">
      {failure ? <LoadError onRetry={retry}>{failure}</LoadError> : profile === null ? <Loading>Persoonlijke normen laden</Loading> :
        <DecisionProfileForm profile={profile} onLocked={lockOut} onSaved={(updated) => {
          setProfile(updated);
          setSaved(new Date().toISOString());
        }} />}
      {saved && <StatusLine>Normen bewaard · {formatDateTime(saved)}</StatusLine>}
    </div>
  </section>;
}

export function FirstAnalysisNorms({ editing, onEdit, onLocked }: {
  editing: boolean; onEdit: (editing: boolean) => void; onLocked: () => void;
}) {
  const { profile, setProfile, failure, retry } = useDecisionProfile(onLocked);
  const [saved, setSaved] = useState<string | null>(null);
  if (failure) return <LoadError onRetry={retry}>{failure}</LoadError>;
  if (profile === null) return <Loading>Persoonlijke normen laden</Loading>;
  if (editing) return <DecisionProfileForm profile={profile} onLocked={onLocked} onCancel={() => onEdit(false)}
    onSaved={(updated) => { setProfile(updated); setSaved(new Date().toISOString()); onEdit(false); }} />;
  return <>
    <p className="muted">Je persoonlijke normen gelden zoals ingesteld: {normsLine(profile)}.{" "}
      <button type="button" className="link" onClick={() => onEdit(true)}>Wijzigen</button></p>
    {saved && <StatusLine>Standaard bewaard · {formatTime(saved)}</StatusLine>}
  </>;
}
