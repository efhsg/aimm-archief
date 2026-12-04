"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { useLock } from "@/components/lock-state";
import { LoadError, Loading, StatusLine, formatDateTime } from "@/components/ui";
import { errorMessage, getDecisionProfile, isUnauthorized, putDecisionProfile, type DecisionProfile } from "@/lib/api-client";

const fields = [
  ["q", "Koopnorm q"],
  ["houdgrens", "Houdgrens"],
  ["verliesbudget", "Verliesbudget"],
  ["concentratiegrens", "Concentratiegrens"],
] as const;
type ProfileField = (typeof fields)[number][0];
type FormValues = Record<ProfileField, string>;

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

function formValues(profile: DecisionProfile): FormValues {
  return Object.fromEntries(fields.map(([key]) =>
    [key, profile[key] === null ? "" : shiftDecimal(profile[key], 2)]
  )) as FormValues;
}

export function DecisionProfileCard() {
  const { locked, lockOut } = useLock();
  const [values, setValues] = useState<FormValues | null>(null);
  const [retry, setRetry] = useState(0);
  const [failure, setFailure] = useState<string | null>(null);
  const [saved, setSaved] = useState<Date | null>(null);
  const pending = useRef<AbortController | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (locked) return;
    const controller = new AbortController();
    getDecisionProfile(controller.signal).then((profile) => {
      setValues(formValues(profile));
      setFailure(null);
    }).catch((error: unknown) => {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) lockOut();
      else setFailure(errorMessage(error));
    });
    return () => {
      controller.abort();
      pending.current?.abort();
    };
  }, [locked, lockOut, retry]);

  if (locked) return null;

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!values || saving) return;
    const rate = (key: ProfileField) => shiftDecimal(values[key], -2);
    const controller = new AbortController();
    pending.current = controller;
    setSaving(true);
    setFailure(null);
    setSaved(null);
    try {
      const profile = await putDecisionProfile({
        q: rate("q"),
        houdgrens: values.houdgrens === "" ? null : rate("houdgrens"),
        verliesbudget: rate("verliesbudget"),
        concentratiegrens: rate("concentratiegrens"),
      }, controller.signal);
      setValues(formValues(profile));
      setSaved(new Date());
    } catch (error) {
      if (controller.signal.aborted) return;
      if (isUnauthorized(error)) lockOut();
      else setFailure(errorMessage(error));
    } finally {
      pending.current = null;
      setSaving(false);
    }
  }

  return <section className="card">
    <div className="card-h"><h2>Persoonlijke normen</h2></div>
    <div className="card-b">
      {values === null ? failure ?
        <LoadError onRetry={() => { setFailure(null); setRetry(retry + 1); }}>{failure}</LoadError> :
        <Loading>Persoonlijke normen laden</Loading> : <form onSubmit={save}>
          {fields.map(([key, label]) => <div className="form-row" key={key}>
            <label htmlFor={`profile-${key}`}>{label} (%)</label>
            <input id={`profile-${key}`} type="number" min="0" max="100" step="any"
              required={key !== "houdgrens"} value={values[key]} disabled={saving}
              aria-describedby={key === "houdgrens" ? "profile-hold-help" : undefined}
              onChange={(event) => setValues({ ...values, [key]: event.target.value })} />
            {key === "houdgrens" && <small id="profile-hold-help">Leeg schakelt de houdgrens uit.</small>}
          </div>)}
          <button type="submit" className="btn-primary" disabled={saving}>{saving ? "Bezig…" : "Normen bewaren"}</button>
          {failure && <p role="alert">{failure}</p>}
          {saved && <StatusLine>Normen bewaard · {formatDateTime(saved.toISOString())}</StatusLine>}
        </form>}
    </div>
  </section>;
}
