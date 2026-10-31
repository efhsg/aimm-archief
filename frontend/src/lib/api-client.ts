// Gedeelde API-client: één plek voor time-outs, annulering, fouten en antwoordcontrole.
// Requests gaan same-origin naar /api/v1; Next.js stuurt ze door naar de interne API.
// De browser stuurt de HttpOnly-sessiecookie zelf mee; JavaScript ziet of bewaart
// geen sleutel of cookie. Geen automatische retries, ook niet voor writes.
// Transporttypen komen uit de OpenAPI-export (sh scripts/api-types.sh); antwoorden
// worden hier toch gecontroleerd, omdat ze van buiten de TypeScript-grens komen.

import type { components } from "@/generated/api";

export type Security = components["schemas"]["SecurityResponse"];
type RenameSecurityRequest = components["schemas"]["RenameSecurityRequest"];
type UnlockRequest = components["schemas"]["UnlockRequest"];

export type ApiErrorKind =
  | "unauthorized"
  | "http"
  | "unreachable"
  | "timeout"
  | "network"
  | "invalid-response";

export class ApiError extends Error {
  constructor(
    readonly kind: ApiErrorKind,
    message: string,
    readonly status?: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const TIMEOUT_MS = 10_000;

function httpError(response: Response): ApiError {
  const { status } = response;
  // Elk antwoord van de API zelf heeft een request-ID. Zonder die header komt de fout
  // van de Next.js-rewrite: die geeft 500 als de API niet bereikbaar is.
  const requestId = response.headers.get("X-Request-ID");
  if (!requestId && status >= 500) {
    return new ApiError("unreachable", "De API is niet bereikbaar.", status);
  }
  if (status === 401) return new ApiError("unauthorized", "Niet ontgrendeld.", status);
  if (status === 404) return new ApiError("http", "Niet gevonden.", status);
  if (status === 503) {
    return new ApiError("http", "De database is tijdelijk niet beschikbaar.", status);
  }
  const suffix = requestId ? `, request-ID ${requestId}` : "";
  return new ApiError("http", `De API gaf een fout (HTTP ${status}${suffix}).`, status);
}

// Gooit bij annulering door de aanroeper de oorspronkelijke AbortError door;
// controleer `signal.aborted` voordat je een fout toont.
async function request(
  path: string,
  signal: AbortSignal,
  init: { method?: "GET" | "POST" | "PATCH"; body?: unknown } = {},
): Promise<Response> {
  const timeout = AbortSignal.timeout(TIMEOUT_MS);
  const headers: Record<string, string> = { Accept: "application/json" };
  if (init.body !== undefined) headers["Content-Type"] = "application/json";
  try {
    const response = await fetch(path, {
      method: init.method ?? "GET",
      headers,
      body: init.body === undefined ? undefined : JSON.stringify(init.body),
      cache: "no-store",
      credentials: "same-origin",
      signal: AbortSignal.any([signal, timeout]),
    });
    if (!response.ok) throw httpError(response);
    return response;
  } catch (error) {
    if (error instanceof ApiError || signal.aborted) throw error;
    if (timeout.aborted) throw new ApiError("timeout", "De API reageerde niet op tijd.");
    throw new ApiError("network", "De API is niet bereikbaar.");
  }
}

async function requestJson(
  path: string,
  signal: AbortSignal,
  init?: Parameters<typeof request>[2],
): Promise<unknown> {
  const response = await request(path, signal, init);
  try {
    return (await response.json()) as unknown;
  } catch (error) {
    if (signal.aborted) throw error;
    throw new ApiError("invalid-response", "De API gaf een onleesbaar antwoord.");
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function parseSecurity(value: unknown): Security {
  if (
    isRecord(value) &&
    typeof value.id === "string" &&
    typeof value.name === "string" &&
    typeof value.symbol === "string" &&
    typeof value.exchange === "string" &&
    typeof value.currency === "string" &&
    typeof value.is_fictitious === "boolean"
  ) {
    const { id, name, symbol, exchange, currency, is_fictitious } = value;
    return { id, name, symbol, exchange, currency, is_fictitious };
  }
  throw new ApiError("invalid-response", "De API gaf een onverwacht antwoord.");
}

export async function listSecurities(signal: AbortSignal): Promise<Security[]> {
  const body = await requestJson("/api/v1/securities", signal);
  if (!Array.isArray(body)) {
    throw new ApiError("invalid-response", "De API gaf een onverwacht antwoord.");
  }
  return body.map(parseSecurity);
}

export async function getSecurity(id: string, signal: AbortSignal): Promise<Security> {
  return parseSecurity(await requestJson(`/api/v1/securities/${encodeURIComponent(id)}`, signal));
}

// Eén poging, geen retry; het antwoord is het opgeslagen object na de commit.
export async function renameSecurity(
  id: string,
  name: string,
  signal: AbortSignal,
): Promise<Security> {
  const body: RenameSecurityRequest = { name };
  const path = `/api/v1/securities/${encodeURIComponent(id)}`;
  try {
    return parseSecurity(await requestJson(path, signal, { method: "PATCH", body }));
  } catch (error) {
    if (error instanceof ApiError && error.status === 422) {
      throw new ApiError(
        "http",
        "Ongeldige naam: gebruik 1 tot en met 200 tekens (witruimte aan begin en eind telt niet).",
        error.status,
      );
    }
    throw error;
  }
}

export async function unlock(key: string, signal: AbortSignal): Promise<void> {
  const body: UnlockRequest = { key };
  try {
    await request("/api/v1/auth/unlock", signal, { method: "POST", body });
  } catch (error) {
    if (error instanceof ApiError && error.kind === "unauthorized") {
      throw new ApiError("unauthorized", "Onjuiste sleutel.", error.status);
    }
    throw error;
  }
}

export async function lock(signal: AbortSignal): Promise<void> {
  await request("/api/v1/auth/lock", signal, { method: "POST" });
}

export function isUnauthorized(error: unknown): boolean {
  return error instanceof ApiError && error.kind === "unauthorized";
}

export function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : "Er ging iets onverwachts mis.";
}
