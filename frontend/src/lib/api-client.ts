// Gedeelde API-client: één plek voor time-outs, annulering, fouten en antwoordcontrole.
// Requests gaan same-origin naar /api/v1; Next.js stuurt ze door naar de interne API.
// Transporttypen komen uit de OpenAPI-export (sh scripts/api-types.sh); antwoorden
// worden hier toch gecontroleerd, omdat ze van buiten de TypeScript-grens komen.

import type { components } from "@/generated/api";

export type Security = components["schemas"]["SecurityResponse"];

export type ApiErrorKind = "http" | "timeout" | "network" | "invalid-response";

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

function httpErrorMessage(status: number): string {
  if (status === 404) return "Niet gevonden.";
  if (status === 503) return "De database is tijdelijk niet beschikbaar.";
  return `De API gaf een fout (HTTP ${status}).`;
}

// Gooit bij annulering door de aanroeper de oorspronkelijke AbortError door;
// controleer `signal.aborted` voordat je een fout toont.
async function getJson(path: string, signal: AbortSignal): Promise<unknown> {
  const timeout = AbortSignal.timeout(TIMEOUT_MS);
  try {
    const response = await fetch(path, {
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal: AbortSignal.any([signal, timeout]),
    });
    if (!response.ok) {
      throw new ApiError("http", httpErrorMessage(response.status), response.status);
    }
    return (await response.json()) as unknown;
  } catch (error) {
    if (error instanceof ApiError || signal.aborted) throw error;
    if (timeout.aborted) throw new ApiError("timeout", "De API reageerde niet op tijd.");
    if (error instanceof SyntaxError) {
      throw new ApiError("invalid-response", "De API gaf een onleesbaar antwoord.");
    }
    throw new ApiError("network", "De API is niet bereikbaar.");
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
  const body = await getJson("/api/v1/securities", signal);
  if (!Array.isArray(body)) {
    throw new ApiError("invalid-response", "De API gaf een onverwacht antwoord.");
  }
  return body.map(parseSecurity);
}

export async function getSecurity(id: string, signal: AbortSignal): Promise<Security> {
  return parseSecurity(await getJson(`/api/v1/securities/${encodeURIComponent(id)}`, signal));
}

export function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : "Er ging iets onverwachts mis.";
}
