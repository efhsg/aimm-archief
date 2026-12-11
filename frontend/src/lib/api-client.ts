// Gedeelde API-client: één plek voor time-outs, annulering, fouten en antwoordcontrole.
// Requests gaan same-origin naar /api/v1; Next.js stuurt ze door naar de interne API.
// De browser stuurt de HttpOnly-sessiecookie zelf mee; JavaScript ziet of bewaart
// geen sleutel of cookie. Geen automatische retries, ook niet voor writes.
// Transporttypen komen uit de OpenAPI-export (sh scripts/api-types.sh); antwoorden
// worden hier toch gecontroleerd, omdat ze van buiten de TypeScript-grens komen.

import type { components } from "@/generated/api";

export type Security = components["schemas"]["SecurityResponse"];
export type BackupFile = components["schemas"]["BackupFileResponse"];
export type BackupJob = components["schemas"]["BackupJobResponse"];
export type Prompt = components["schemas"]["Prompt"];
export type BackupOverview = components["schemas"]["BackupOverviewResponse"];
export type DecisionProfile = components["schemas"]["Beslisprofiel"];
type DecisionProfileInput = components["schemas"]["BeslisprofielRequest"];
export type CreateSecurityRequest = components["schemas"]["CreateSecurityRequest"];
export type DatasetStatus = components["schemas"]["DatasetStatus"];
export type MarketSummary = components["schemas"]["MarketSummary"];
export type DocumentInfo = components["schemas"]["DocumentResponse"];
export type DocumentListItem = components["schemas"]["DocumentListItemResponse"];
export type DeleteConsequences = components["schemas"]["VerwijdergevolgenResponse"];
export type DeleteBlocker = components["schemas"]["TegenhouderResponse"];
export type DocumentSource = components["schemas"]["DocumentSourceRequest"];
export type DocumentSourceType = DocumentInfo["source_type"];
export type DocumentExtraction = components["schemas"]["ExtractionResponse"];
export type FigureRun = components["schemas"]["FigureRunResponse"];
export type ReportSearch = components["schemas"]["ReportSearchResponse"];
export type OpenPeriod = components["schemas"]["OpenPeriodResponse"];
export type DocumentActualiteit = components["schemas"]["DocumentActualiteitResponse"];
type ReportCandidate = components["schemas"]["ReportCandidateResponse"];
export type DocumentOrigin = components["schemas"]["DocumentOriginResponse"];
export type PassageSearch = components["schemas"]["PassageSearchResponse"];
export type PassageHit = components["schemas"]["PassageHitResponse"];
type FragmentPart = components["schemas"]["FragmentPartResponse"];
type DocumentUrlRequest = components["schemas"]["DocumentUrlRequest"];
export type InstrumentMatch = components["schemas"]["InstrumentMatch"];
export type ListingProposal = components["schemas"]["ListingProposal"];
export type SearchExchange = components["schemas"]["SearchExchange"];
type ListingMic = components["schemas"]["ListingMicResponse"];
export type ReportingIdentitySearch = components["schemas"]["ReportingIdentitySearchResponse"];
type ReportingIdentityOutcome = components["schemas"]["EstablishedReportingIdentity"] |
  components["schemas"]["ReportingIdentityChoice"];
export type IdentityCandidate = components["schemas"]["IdentityCandidate"];
export type ReportingListing = components["schemas"]["ReportingListing"];
type ReportingIdentifier = components["schemas"]["ReportingIdentifier"];
type ConfirmReportingIdentityRequest = components["schemas"]["ConfirmReportingIdentityRequest"];
type ImportRecord = components["schemas"]["ImportRecord"];
type Listing = components["schemas"]["Listing"];
type ProviderIdentifier = components["schemas"]["ProviderIdentifier"];
type RenameSecurityRequest = components["schemas"]["RenameSecurityRequest"];
type UnlockRequest = components["schemas"]["UnlockRequest"];
export type Confirmation = components["schemas"]["ConfirmationResponse"];
export type ConfirmationRow = components["schemas"]["ConfirmationRowResponse"];
export type RowWait = components["schemas"]["RowWaitResponse"];
export type SourceValueInfo = components["schemas"]["SourceValueResponse"];
export type ObservationInfo = components["schemas"]["ObservationResponse"];
export type ChoiceInfo = components["schemas"]["ChoiceResponse"];
export type ObservationRequest = components["schemas"]["ObservationRequest"];
export type ChoiceRequest = components["schemas"]["ChoiceRequest"];
type DisputedValue = components["schemas"]["DisputedValue"];
type ReportingPeriod = components["schemas"]["ReportingPeriod"];
type FiscalPeriodInfo = components["schemas"]["FiscalPeriodResponse"];
type CalendarGap = components["schemas"]["CalendarGap"];
export type FilingCheck = components["schemas"]["FilingCheck"];
export type SnapshotSummary = components["schemas"]["SnapshotSummaryResponse"];
export type SnapshotInfo = components["schemas"]["SnapshotResponse"];
export type SnapshotValueInfo = components["schemas"]["SnapshotValueResponse"];
export type CombinationInfo = components["schemas"]["CombinationResult"];
type SnapshotSource = components["schemas"]["SnapshotSourceResponse"];
export type NoteSummary = components["schemas"]["NoteSummaryResponse"];
export type NoteInfo = components["schemas"]["NoteDetailResponse"];
export type NoteSource = components["schemas"]["NoteSourceResponse"];
export type NoteSearch = components["schemas"]["NoteSearchResponse"];
export type NoteHit = components["schemas"]["NoteHitResponse"];
export type NoteContent = NoteInfo["content"];
type JsonValue = components["schemas"]["JsonValue"];
type NoteSaved = components["schemas"]["NoteResponse"];
type NoteRequest = components["schemas"]["NoteRequest"];
type NoteUpdateRequest = components["schemas"]["NoteUpdateRequest"];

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
    // Het JSON-antwoord bij 409 en 422, zoals de actuele lijst bij een gewijzigde verwijdering.
    readonly body?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export const ACTIVITY_CHANGED = "aimm:activiteit";

const TIMEOUT_MS = 10_000;

async function httpError(response: Response, supplierRequest: boolean): Promise<ApiError> {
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
    if (!supplierRequest) return new ApiError("http", "De database is tijdelijk niet beschikbaar.", status);
    // Bij een leveranciersopvraag beschrijft 503 de fout bij die opvraag.
    let body: unknown;
    try { body = await response.json(); }
    catch { return new ApiError("invalid-response", "De API gaf een onleesbaar antwoord.", status); }
    return new ApiError("http", isRecord(body) && typeof body.detail === "string"
      ? body.detail : "Leveranciersfout: geen bruikbaar antwoord.", status);
  }
  if (status === 413) return new ApiError("http", "Het bestand is groter dan 50 MB.", status);
  if (status === 409 || status === 422) {
    const body: unknown = await response.json().catch(() => null);
    if (isRecord(body) && typeof body.detail === "string") {
      return new ApiError("http", body.detail, status, body);
    }
    return new ApiError("http", "Controleer de ingevulde velden en datums.", status);
  }
  const suffix = requestId ? `, request-ID ${requestId}` : "";
  // De melding van de API zelf, zoals bij een ontbrekend documentbestand.
  const body: unknown = await response.json().catch(() => null);
  if (isRecord(body) && typeof body.detail === "string") {
    return new ApiError("http", `${body.detail} (HTTP ${status}${suffix})`, status);
  }
  return new ApiError("http", `De API gaf een fout (HTTP ${status}${suffix}).`, status);
}

// Gooit bij annulering door de aanroeper de oorspronkelijke AbortError door;
// controleer `signal.aborted` voordat je een fout toont.
// `file` gaat ongewijzigd als body mee, met zijn eigen type; anders is `body` JSON.
async function request(
  path: string,
  signal: AbortSignal,
  init: { method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE"; body?: unknown; file?: File; timeoutMs?: number } = {},
): Promise<Response> {
  const timeout = AbortSignal.timeout(init.timeoutMs ?? TIMEOUT_MS);
  const headers: Record<string, string> = { Accept: "application/json" };
  if (init.file) headers["Content-Type"] = init.file.type || "application/octet-stream";
  else if (init.body !== undefined) headers["Content-Type"] = "application/json";
  try {
    const response = await fetch(path, {
      method: init.method ?? "GET",
      headers,
      body: init.file ?? (init.body === undefined ? undefined : JSON.stringify(init.body)),
      cache: "no-store",
      credentials: "same-origin",
      signal: AbortSignal.any([signal, timeout]),
    });
    if (init.method && init.method !== "GET") {
      const match = path.match(/^\/api\/v1\/securities\/([^/]+)\/(imports|marktimports|report-searches|documents|snapshots|analyses|eerste-analyse|reporting-identity)(?=\/|\?|$)/);
      if (match?.[1]) window.dispatchEvent(new CustomEvent(ACTIVITY_CHANGED, { detail: decodeURIComponent(match[1]) }));
    }
    if (!response.ok) throw await httpError(response,
      path.includes("/imports/") || path.startsWith("/api/v1/securities/search/mic?"));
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

function parseDecisionProfile(value: unknown): DecisionProfile {
  const item = record(value);
  return {
    q: text(item.q),
    houdgrens: nullableText(item.houdgrens),
    verliesbudget: text(item.verliesbudget),
    concentratiegrens: text(item.concentratiegrens),
  };
}

export async function getDecisionProfile(signal: AbortSignal): Promise<DecisionProfile> {
  return parseDecisionProfile(await requestJson("/api/v1/beslisprofiel", signal));
}

export async function listPrompts(signal: AbortSignal): Promise<Prompt[]> {
  return list(await requestJson("/api/v1/prompts", signal), (value) => {
    const item = record(value);
    if (typeof item.versie !== "number") throw unexpected();
    return { naam: pick(["aanname", "herstel", "advies"] as const, item.naam), titel: text(item.titel),
      versie: item.versie, tekst: text(item.tekst) };
  });
}

export async function putDecisionProfile(body: DecisionProfileInput, signal: AbortSignal): Promise<DecisionProfile> {
  return parseDecisionProfile(await requestJson("/api/v1/beslisprofiel", signal, { method: "PUT", body }));
}

function parseSecurity(value: unknown): Security {
  if (
    isRecord(value) &&
    typeof value.id === "string" &&
    typeof value.name === "string" &&
    typeof value.symbol === "string" &&
    typeof value.exchange === "string" &&
    typeof value.currency === "string" &&
    typeof value.is_fictitious === "boolean" &&
    typeof value.company_id === "string" &&
    typeof value.company_name === "string" &&
    typeof value.esef_applicable === "boolean" &&
    isNullableString(value.isin) &&
    isNullableString(value.share_class) &&
    Array.isArray(value.listings) && value.listings.length > 0
  ) {
    const { id, name, symbol, exchange, currency, is_fictitious } = value;
    return { id, name, symbol, exchange, currency, is_fictitious,
      company_id: value.company_id, company_name: value.company_name,
      isin: value.isin, share_class: value.share_class, without_esef_on: nullableText(value.without_esef_on ?? null),
      esef_applicable: value.esef_applicable, listings: value.listings.map(parseListing),
    };
  }
  throw new ApiError("invalid-response", "De API gaf een onverwacht antwoord.");
}

function parseProviderIdentifier(value: unknown): ProviderIdentifier {
  if (isRecord(value) && typeof value.id === "string" && typeof value.provider === "string" &&
      typeof value.code === "string" && typeof value.valid_from === "string" &&
      isNullableString(value.valid_until)) {
    return { id: value.id, provider: value.provider, code: value.code,
      valid_from: value.valid_from, valid_until: value.valid_until, legal_name: nullableText(value.legal_name ?? null) };
  }
  throw unexpected();
}

function parseListing(value: unknown): Listing {
  if (isRecord(value) && typeof value.id === "string" && typeof value.exchange === "string" &&
      typeof value.symbol === "string" && typeof value.currency === "string" &&
      typeof value.quote_unit === "string" && Array.isArray(value.provider_identifiers)) {
    return { id: value.id, exchange: value.exchange, symbol: value.symbol,
      currency: value.currency, quote_unit: value.quote_unit,
      provider_identifiers: value.provider_identifiers.map(parseProviderIdentifier) };
  }
  throw unexpected();
}

export async function createSecurity(body: CreateSecurityRequest, signal: AbortSignal): Promise<Security> {
  return parseSecurity(await requestJson("/api/v1/securities", signal, { method: "POST", body }));
}

function parseListingProposal(value: unknown): ListingProposal {
  if (!isRecord(value)) throw unexpected();
  const { symbol, exchange_code, mic, currency, quote_unit, provider, provider_code, primary,
    exchange_name, previous_close, previous_close_date, close_currency } = value;
  if (typeof symbol === "string" && typeof exchange_code === "string" && isNullableString(mic) &&
      isNullableString(currency) && isNullableString(quote_unit) && typeof provider === "string" &&
      typeof provider_code === "string" && typeof primary === "boolean" &&
      isNullableString(exchange_name) && isNullableString(previous_close) &&
      isNullableString(previous_close_date) && isNullableString(close_currency)) {
    return { symbol, exchange_code, mic, currency, quote_unit, provider, provider_code, primary,
      exchange_name, previous_close, previous_close_date, close_currency };
  }
  throw unexpected();
}

function parseInstrumentMatch(value: unknown): InstrumentMatch {
  if (isRecord(value) && typeof value.isin === "string" && typeof value.name === "string" &&
      Array.isArray(value.listings)) {
    return { isin: value.isin, name: value.name, listings: value.listings.map(parseListingProposal) };
  }
  throw unexpected();
}

// Zoeken bij de leverancier voor het aanmaakformulier: één request per aanroep, slaat niets
// op. Zonder sleutel (503) of bij een leveranciersfout (502) blijft handmatig invullen mogelijk.
export async function searchSecurities(query: string, signal: AbortSignal, exchange?: string): Promise<InstrumentMatch[]> {
  const filter = exchange ? `&exchange=${encodeURIComponent(exchange)}` : "";
  let body: unknown;
  try {
    body = await requestJson(`/api/v1/securities/search?q=${encodeURIComponent(query)}${filter}`, signal);
  } catch (error) {
    if (error instanceof ApiError && error.status === 503 && error.kind === "http") {
      throw new ApiError("http", "Zoeken is niet ingesteld: er is geen leverancierssleutel.", error.status);
    }
    throw error;
  }
  if (!isRecord(body) || !Array.isArray(body.matches)) throw unexpected();
  return body.matches.map(parseInstrumentMatch);
}

export async function listSearchExchanges(signal: AbortSignal): Promise<SearchExchange[]> {
  const body = await requestJson("/api/v1/securities/search/exchanges", signal);
  if (!isRecord(body) || !Array.isArray(body.exchanges)) throw unexpected();
  return body.exchanges.map((value: unknown) => {
    if (!isRecord(value) || typeof value.code !== "string" || typeof value.name !== "string") {
      throw unexpected();
    }
    return { code: value.code, name: value.name };
  });
}

export async function getListingMic(code: string, signal: AbortSignal): Promise<ListingMic> {
  const body = await requestJson(`/api/v1/securities/search/mic?code=${encodeURIComponent(code)}`, signal);
  if (!isRecord(body) || typeof body.mic !== "string" ||
      body.mic.length !== 4 || !/^[A-Z0-9]+$/.test(body.mic)) throw unexpected();
  return { mic: body.mic };
}

function parseReportingIdentifier(value: unknown): ReportingIdentifier {
  if (isRecord(value) && typeof value.provider === "string" && typeof value.code === "string") {
    return { provider: value.provider, code: value.code };
  }
  throw unexpected();
}

function parseIdentityCandidate(value: unknown): IdentityCandidate {
  if (!isRecord(value)) throw unexpected();
  const { legal_name, country, status, active, isin_linked, has_reports } = value;
  if (typeof legal_name === "string" && typeof country === "string" && typeof status === "string" &&
      typeof active === "boolean" && typeof isin_linked === "boolean" && typeof has_reports === "boolean") {
    return { identifier: parseReportingIdentifier(value.identifier), legal_name, country, status,
      active, isin_linked, has_reports };
  }
  throw unexpected();
}

function parseReportingListing(value: unknown): ReportingListing {
  if (isRecord(value) && typeof value.listing_id === "string" && typeof value.exchange === "string" &&
      typeof value.symbol === "string" && isNullableString(value.existing_code)) {
    return { listing_id: value.listing_id, exchange: value.exchange, symbol: value.symbol,
      existing_code: value.existing_code };
  }
  throw unexpected();
}

function parseReportingIdentitySearch(body: unknown): ReportingIdentitySearch {
  if (!isRecord(body) || !Array.isArray(body.candidates) || !Array.isArray(body.notices) ||
      !Array.isArray(body.listings) || !isNullableString(body.preselected_listing_id)) {
    throw unexpected();
  }
  return {
    candidates: body.candidates.map(parseIdentityCandidate),
    preselected: body.preselected === null ? null : parseReportingIdentifier(body.preselected),
    notices: body.notices.map((notice) => { if (typeof notice !== "string") throw unexpected(); return notice; }),
    listings: body.listings.map(parseReportingListing),
    preselected_listing_id: body.preselected_listing_id,
  };
}

function reportingIdentityPath(securityId: string): string {
  return `/api/v1/securities/${encodeURIComponent(securityId)}/reporting-identity`;
}

async function requestReportingIdentity(path: string, signal: AbortSignal, method: "GET" | "POST") {
  try {
    return await requestJson(path, signal, { method, timeoutMs: 60_000 });
  } catch (error) {
    if (error instanceof ApiError && error.status === 503 && error.kind === "http") {
      throw new ApiError("http", "De rapportagebron is niet bereikbaar; probeer het later opnieuw.", error.status);
    }
    throw error;
  }
}

export async function searchReportingIdentity(
  securityId: string,
  query: string,
  signal: AbortSignal,
): Promise<ReportingIdentitySearch> {
  const path = `${reportingIdentityPath(securityId)}/search?q=${encodeURIComponent(query)}`;
  return parseReportingIdentitySearch(await requestReportingIdentity(path, signal, "GET"));
}

export async function establishReportingIdentity(securityId: string, signal: AbortSignal): Promise<ReportingIdentityOutcome> {
  const body = record(await requestReportingIdentity(`${reportingIdentityPath(securityId)}/establish`, signal, "POST"));
  if (body.status === "choice") return { status: body.status, search: parseReportingIdentitySearch(body.search) };
  if (body.status === "confirmed" || body.status === "without_esef") {
    return { status: body.status, security: parseSecurity(body.security) };
  }
  throw unexpected();
}

export async function markWithoutEsef(securityId: string, signal: AbortSignal): Promise<Security> {
  return parseSecurity(await requestJson(`${reportingIdentityPath(securityId)}/without-esef`, signal, { method: "POST" }));
}

// Eén poging, geen retry; het antwoord is het effect na de commit.
export async function confirmReportingIdentity(
  securityId: string,
  body: ConfirmReportingIdentityRequest,
  signal: AbortSignal,
): Promise<Security> {
  return parseSecurity(await requestJson(reportingIdentityPath(securityId), signal, { method: "POST", body }));
}

export async function listSecurities(signal: AbortSignal): Promise<Security[]> {
  const body = await requestJson("/api/v1/securities", signal);
  if (!Array.isArray(body)) {
    throw new ApiError("invalid-response", "De API gaf een onverwacht antwoord.");
  }
  return body.map(parseSecurity);
}

export type Activity = components["schemas"]["Activiteit"];
export type ActivityTask = components["schemas"]["ActiviteitTaak"];
export type SecurityActivity = components["schemas"]["AandeelActiviteit"];

const ACTIVITY_TYPES = [
  "Bedrijfsdata importeren", "Marktgegevens aanvullen", "Documenten zoeken", "Documenten lezen",
  "Eerste analyse opstellen", "Aanbeveling opstellen",
] as const satisfies readonly ActivityTask["soort"][];

export async function getActivity(id: string, signal: AbortSignal): Promise<Activity> {
  const item = record(await requestJson(`/api/v1/securities/${encodeURIComponent(id)}/activiteit`, signal));
  const taken = list(item.taken, (value) => {
    const task = record(value);
    pick(ACTIVITY_TYPES, task.soort);
    pick(["bezig", "klaar", "onvolledig", "mislukt", "nog niet gestart"] as const, task.status);
    if (!Array.isArray(task.datasets)) throw unexpected();
    return task as ActivityTask;
  });
  if (typeof item.snapshot_verouderd !== "boolean") throw unexpected();
  return { taken, snapshot_tijdstip: nullableText(item.snapshot_tijdstip), snapshot_verouderd: item.snapshot_verouderd };
}

export async function listActivity(signal: AbortSignal): Promise<SecurityActivity[]> {
  return list(await requestJson("/api/v1/securities/activiteit", signal), (value) => {
    const item = record(value);
    return {
      security_id: text(item.security_id),
      bezig: item.bezig === true,
      status: item.status == null ? null : pick(["mislukt", "bezig", "verouderd"] as const, item.status),
      soort: item.soort == null ? null : pick(ACTIVITY_TYPES, item.soort),
    };
  });
}

export async function getSecurity(id: string, signal: AbortSignal): Promise<Security> {
  try {
    return parseSecurity(await requestJson(`/api/v1/securities/${encodeURIComponent(id)}`, signal));
  } catch (error) {
    if (error instanceof ApiError && error.status === 422) {
      throw new ApiError("http", "Onbekend aandeel.", error.status);
    }
    throw error;
  }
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

const JOB_KINDS: readonly BackupJob["kind"][] = ["daily", "manual", "restore"];
const JOB_STATUSES: readonly BackupJob["status"][] = ["requested", "running", "succeeded", "failed"];
const SCHEMA_REASONS: readonly NonNullable<BackupFile["schema_reason"]>[] = [
  "database_version_unknown",
  "backup_version_unknown",
  "version_mismatch",
];

function unexpected(): ApiError {
  return new ApiError("invalid-response", "De API gaf een onverwacht antwoord.");
}

function isNullableString(value: unknown): value is string | null {
  return value === null || typeof value === "string";
}

function parseBackupFile(value: unknown): BackupFile {
  if (!isRecord(value)) throw unexpected();
  const { name, created_at, size_bytes, schema_version, database_schema_version, schema_matches } = value;
  const schema_reason = value.schema_reason === null
    ? null
    : SCHEMA_REASONS.find((reason) => reason === value.schema_reason);
  if (
    typeof name === "string" &&
    typeof created_at === "string" &&
    typeof size_bytes === "number" &&
    isNullableString(schema_version) &&
    isNullableString(database_schema_version) &&
    typeof schema_matches === "boolean" &&
    schema_reason !== undefined
  ) {
    return { name, created_at, size_bytes, schema_version, database_schema_version, schema_matches, schema_reason };
  }
  throw unexpected();
}

function parseBackupJob(value: unknown): BackupJob {
  if (!isRecord(value)) throw unexpected();
  const kind = JOB_KINDS.find((item) => item === value.kind);
  const status = JOB_STATUSES.find((item) => item === value.status);
  const { id, file, message, requested_at, finished_at } = value;
  if (
    typeof id === "number" &&
    kind &&
    status &&
    isNullableString(file) &&
    isNullableString(message) &&
    typeof requested_at === "string" &&
    isNullableString(finished_at)
  ) {
    return { id, kind, status, file, message, requested_at, finished_at };
  }
  throw unexpected();
}

export async function listBackups(signal: AbortSignal): Promise<BackupOverview> {
  const body = await requestJson("/api/v1/backups", signal);
  if (!isRecord(body) || !Array.isArray(body.files) || !Array.isArray(body.jobs)) {
    throw unexpected();
  }
  return { files: body.files.map(parseBackupFile), jobs: body.jobs.map(parseBackupJob) };
}

// Een aanvraag voor de back-updienst; die voert hem daarna uit. Eén poging, geen retry.
async function requestBackupJob(path: string, signal: AbortSignal): Promise<BackupJob> {
  try {
    return parseBackupJob(await requestJson(path, signal, { method: "POST" }));
  } catch (error) {
    if (error instanceof ApiError && error.status === 409) {
      throw new ApiError("http", "Er loopt al een back-up of herstel.", error.status);
    }
    throw error;
  }
}

export async function requestBackup(signal: AbortSignal): Promise<BackupJob> {
  return requestBackupJob("/api/v1/backups", signal);
}

export async function requestRestore(name: string, signal: AbortSignal): Promise<BackupJob> {
  return requestBackupJob(`/api/v1/backups/${encodeURIComponent(name)}/restore`, signal);
}

const DATASETS: readonly DatasetStatus["dataset"][] = ["eod", "div", "splits", "fundamentals", "sec"];
const FRESHNESS: readonly DatasetStatus["freshness"][] = ["current", "stale", "missing"];
const OUTCOMES: readonly ImportRecord["outcome"][] = ["published", "unchanged", "failed"];

function isNullableNumber(value: unknown): value is number | null {
  return value === null || typeof value === "number";
}

function parseParameters(value: unknown): Record<string, string> {
  if (!isRecord(value)) throw unexpected();
  const parameters: Record<string, string> = {};
  for (const [name, item] of Object.entries(value)) {
    if (typeof item !== "string") throw unexpected();
    parameters[name] = item;
  }
  return parameters;
}

function parseImportRecord(value: unknown): ImportRecord | null {
  if (value === null) return null;
  if (!isRecord(value)) throw unexpected();
  const dataset = DATASETS.find((item) => item === value.dataset);
  const outcome = OUTCOMES.find((item) => item === value.outcome);
  const { id, provider, listing_id, provider_code, endpoint, endpoint_version, period_from,
    period_to, fetched_at, http_status, request_count, error, delivery_id, content_hash,
    fact_count, normalization_version } = value;
  if (
    dataset && outcome && typeof id === "string" && typeof provider === "string" &&
    typeof listing_id === "string" && typeof provider_code === "string" &&
    typeof endpoint === "string" && isNullableString(endpoint_version) &&
    isNullableString(period_from) && isNullableString(period_to) &&
    typeof fetched_at === "string" && isNullableNumber(http_status) &&
    typeof request_count === "number" && isNullableString(error) &&
    isNullableString(delivery_id) && isNullableString(content_hash) &&
    typeof fact_count === "number" && isNullableNumber(normalization_version)
  ) {
    return { id, provider, listing_id, provider_code, dataset, endpoint, endpoint_version,
      parameters: parseParameters(value.parameters), period_from, period_to, fetched_at,
      http_status, request_count, outcome, error, delivery_id, content_hash, fact_count,
      normalization_version };
  }
  throw unexpected();
}

function parseDatasetStatus(value: unknown): DatasetStatus {
  if (!isRecord(value)) throw unexpected();
  const dataset = DATASETS.find((item) => item === value.dataset);
  const freshness = FRESHNESS.find((item) => item === value.freshness);
  const { listing_id, current_until } = value;
  if (dataset && freshness && typeof listing_id === "string" && isNullableString(current_until)) {
    return { listing_id, dataset, freshness, current_until,
      last_success: parseImportRecord(value.last_success),
      last_failure: parseImportRecord(value.last_failure),
      stored_from: nullableText(value.stored_from), stored_until: nullableText(value.stored_until) };
  }
  throw unexpected();
}

// Alleen lokaal opgeslagen bedrijfsdata; de API roept hiervoor nooit de leverancier aan.
export async function getCompanyData(securityId: string, signal: AbortSignal): Promise<DatasetStatus[]> {
  const body = await requestJson(
    `/api/v1/securities/${encodeURIComponent(securityId)}/company-data`, signal);
  if (!isRecord(body) || !Array.isArray(body.datasets)) throw unexpected();
  return body.datasets.map(parseDatasetStatus);
}

// Koers en dividend van één notering (redesign D); alleen lokale gegevens, zonder leverancier.
export async function getMarketSummary(securityId: string, listingId: string, signal: AbortSignal): Promise<MarketSummary> {
  const body = record(await requestJson(
    `${securityPath(securityId)}/listings/${encodeURIComponent(listingId)}/market-summary`, signal));
  const prices = record(body.prices);
  const dividends = record(body.dividends);
  const last = prices.last === null ? null : record(prices.last);
  const latest = dividends.latest === null ? null : record(dividends.latest);
  return {
    prices: {
      status: parseDatasetStatus(prices.status),
      last: last && { trade_date: text(last.trade_date), close: text(last.close), currency: text(last.currency) },
      closes: list(prices.closes, (item) => {
        const point = record(item);
        return { trade_date: text(point.trade_date), close: text(point.close) };
      }),
    },
    dividends: {
      status: parseDatasetStatus(dividends.status),
      years: list(dividends.years, (item) => {
        const year = record(item);
        if (typeof year.year !== "number") throw unexpected();
        return { year: year.year, currency: nullableText(year.currency), amount: nullableText(year.amount) };
      }),
      latest: latest && { ex_date: text(latest.ex_date), amount: nullableText(latest.amount),
        currency: nullableText(latest.currency) },
    },
  };
}

const MEDIA_TYPES: readonly DocumentInfo["media_type"][] = ["application/pdf", "text/html", "text/plain"];
// De vaste lijst brontypen, in de volgorde van de API (F2.8).
export const SOURCE_TYPES: readonly DocumentSourceType[] = [
  "jaarverslag", "kwartaalbericht", "transcript", "presentatie", "toezichthouder", "statistiek", "overig",
];
// Een bestand tot 50 MB heen of terug: ruim boven de gewone time-out.
const DOCUMENT_TIMEOUT_MS = 300_000;

const EXTRACTION_STATUSES: readonly DocumentExtraction["status"][] = [
  "bezig", "gereed", "geen_tekst", "mislukt",
];

function parseExtraction(value: unknown): DocumentExtraction {
  if (!isRecord(value)) throw unexpected();
  const status = EXTRACTION_STATUSES.find((item) => item === value.status);
  const { extractor, extractor_version, item_count, empty_count, reason, started_at, finished_at, has_text,
    text_run_id } = value;
  if (status && isNullableString(extractor) && isNullableString(extractor_version) &&
      isNullableNumber(item_count) && isNullableNumber(empty_count) && isNullableString(reason) &&
      typeof started_at === "string" && isNullableString(finished_at) && typeof has_text === "boolean" &&
      isNullableString(text_run_id)) {
    return { status, extractor, extractor_version, item_count, empty_count, reason, started_at,
      finished_at, has_text, text_run_id };
  }
  throw unexpected();
}

function parseOrigin(value: unknown): DocumentOrigin {
  if (!isRecord(value)) throw unexpected();
  const { requested_url, final_url, fetched_at, title, published_on } = value;
  if (typeof requested_url === "string" && typeof final_url === "string" &&
      typeof fetched_at === "string" && isNullableString(title) && isNullableString(published_on)) {
    return { requested_url, final_url, fetched_at, title, published_on };
  }
  throw unexpected();
}

const FIGURE_STATUSES: readonly FigureRun["status"][] = ["bezig", "gereed", "mislukt"];
const FIGURE_PROVIDERS: readonly FigureRun["provider"][] = ["codex", "claude"];

function parseFigureRun(value: unknown): FigureRun {
  const item = record(value);
  const { accepted, rejected } = item;
  if (!isNullableNumber(accepted) || !isNullableNumber(rejected)) throw unexpected();
  return {
    id: text(item.id), status: pick(FIGURE_STATUSES, item.status),
    provider: pick(FIGURE_PROVIDERS, item.provider), started_at: text(item.started_at),
    finished_at: nullableText(item.finished_at), reason: nullableText(item.reason),
    cli_version: nullableText(item.cli_version), model: nullableText(item.model), accepted, rejected,
    rejections: list(item.rejections, (entry) => {
      const rejection = record(entry);
      if (!isNullableNumber(rejection.position)) throw unexpected();
      return { concept: text(rejection.concept), period: text(rejection.period),
        position: rejection.position, reason: text(rejection.reason) };
    }),
    items: list(item.items, text),
    redelivered_observation_ids: list(item.redelivered_observation_ids, text),
  };
}

function parseDocument(value: unknown): DocumentInfo {
  if (!isRecord(value) || !Array.isArray(value.origins)) throw unexpected();
  const media_type = MEDIA_TYPES.find((item) => item === value.media_type);
  const source_type = SOURCE_TYPES.find((item) => item === value.source_type);
  const { id, security_id, filename, size_bytes, sha256, added_at, source_description,
    withdrawn_at } = value;
  if (media_type && source_type && typeof id === "string" && typeof security_id === "string" &&
      typeof filename === "string" && typeof size_bytes === "number" &&
      typeof sha256 === "string" && typeof added_at === "string" &&
      isNullableString(source_description) && isNullableString(withdrawn_at)) {
    const extraction = value.extraction === null ? null : parseExtraction(value.extraction);
    const origins = value.origins.map(parseOrigin);
    const figures = value.figures === null ? null : parseFigureRun(value.figures);
    const periods = list(value.periods, parseReportPeriod);
    return { id, security_id, filename, media_type, size_bytes, sha256, added_at,
      source_type, source_description, extraction, withdrawn_at, origins, figures, periods };
  }
  throw unexpected();
}

function snapshotQuery(snapshotId?: string): string {
  return snapshotId ? `?snapshot_id=${encodeURIComponent(snapshotId)}` : "";
}

function documentsPath(securityId: string): string {
  return `/api/v1/securities/${encodeURIComponent(securityId)}/documents`;
}

const BLOCKER_KINDS = ["keuze", "snapshot", "citaat", "notitie"] as const;

function parseBlockers(value: unknown): DeleteBlocker[] {
  if (!Array.isArray(value)) throw unexpected();
  return value.map((item: unknown) => {
    if (!isRecord(item) || typeof item.id !== "string" || !isNullableString(item.begrip) ||
        !isNullableString(item.periode) || !isNullableString(item.peildatum) ||
        (item.analysenummer !== null && typeof item.analysenummer !== "number")) throw unexpected();
    const soort = BLOCKER_KINDS.find((kind) => kind === item.soort);
    if (!soort) throw unexpected();
    return { soort, id: item.id, begrip: item.begrip, periode: item.periode, peildatum: item.peildatum,
      analysenummer: item.analysenummer };
  });
}

function parseConsequences(value: unknown): DeleteConsequences {
  if (!isRecord(value) || (value.uitkomst !== "verwijderen" && value.uitkomst !== "intrekken") ||
      typeof value.waarnemingen !== "number" || typeof value.ingetrokken_keuzes !== "number") throw unexpected();
  return { uitkomst: value.uitkomst, waarnemingen: value.waarnemingen,
    ingetrokken_keuzes: value.ingetrokken_keuzes, tegenhouders: parseBlockers(value.tegenhouders) };
}

// Elk document met wat Verwijderen nu zou doen (`gevolgen`).
export async function listDocuments(securityId: string, signal: AbortSignal, snapshotId?: string): Promise<DocumentListItem[]> {
  const body = await requestJson(documentsPath(securityId) + snapshotQuery(snapshotId), signal);
  if (!Array.isArray(body)) throw unexpected();
  return body.map((value: unknown) => {
    if (!isRecord(value)) throw unexpected();
    return { ...parseDocument(value), gevolgen: parseConsequences(value.gevolgen) };
  });
}

// Het oorspronkelijke bestand als body, met naam en brontype als queryparameters;
// hetzelfde bestand opnieuw geeft het bestaande document met zijn bewaarde brontype
// terug. Eén poging, geen retry.
export async function addDocument(
  securityId: string, file: File, source: DocumentSource, signal: AbortSignal, sourceUrl?: string,
): Promise<DocumentInfo> {
  const query = new URLSearchParams({ filename: file.name, source_type: source.source_type });
  if (sourceUrl) query.set("source_url", sourceUrl);
  if (source.source_description) query.set("source_description", source.source_description);
  return parseDocument(await requestJson(`${documentsPath(securityId)}?${query.toString()}`, signal,
    { method: "POST", file, timeoutMs: DOCUMENT_TIMEOUT_MS }));
}

// De API haalt de URL op (PDF, HTML of platte tekst) en voegt die toe zoals een upload, met
// de herkomst. Dezelfde inhoud geeft het bestaande document terug. Eén poging, geen retry.
export async function addDocumentFromUrl(
  securityId: string, url: string, source: DocumentSource, signal: AbortSignal,
): Promise<DocumentInfo> {
  const body: DocumentUrlRequest = { url, ...source };
  return parseDocument(await requestJson(`${documentsPath(securityId)}/url`, signal,
    { method: "POST", body, timeoutMs: DOCUMENT_TIMEOUT_MS }));
}

// Corrigeert alleen brontype en omschrijving; bestand en hash blijven gelijk.
export async function setDocumentSource(
  securityId: string, documentId: string, source: DocumentSource, signal: AbortSignal,
): Promise<DocumentInfo> {
  const path = `${documentsPath(securityId)}/${encodeURIComponent(documentId)}`;
  return parseDocument(await requestJson(path, signal, { method: "PATCH", body: source }));
}

// De uitkomst van Verwijderen: verwijderd (204); ingetrokken met wat het tegenhoudt (200); of
// niets gewijzigd omdat de gevolgen afwijken van de bevestigde (409), met de actuele gevolgen.
export type DocumentDeletion =
  | { status: "verwijderd" }
  | { status: "ingetrokken"; document: DocumentInfo; tegenhouders: DeleteBlocker[] }
  | { status: "gewijzigd"; gevolgen: DeleteConsequences };

// Verwijdert het document met alles erop, met de bevestigde uitkomst en aantallen; niet
// ongedaan te maken. Een al verwijderd document geeft 404.
export async function deleteDocument(
  securityId: string, documentId: string, confirmed: DeleteConsequences, signal: AbortSignal,
): Promise<DocumentDeletion> {
  const query = new URLSearchParams({ uitkomst: confirmed.uitkomst,
    waarnemingen: String(confirmed.waarnemingen), ingetrokken_keuzes: String(confirmed.ingetrokken_keuzes) });
  const path = `${documentsPath(securityId)}/${encodeURIComponent(documentId)}?${query}`;
  let response: Response;
  try {
    response = await request(path, signal, { method: "DELETE" });
  } catch (error) {
    if (error instanceof ApiError && error.status === 409 && isRecord(error.body) && isRecord(error.body.gevolgen)) {
      return { status: "gewijzigd", gevolgen: parseConsequences(error.body.gevolgen) };
    }
    throw error;
  }
  if (response.status === 204) return { status: "verwijderd" };
  try {
    const body: unknown = await response.json();
    if (!isRecord(body)) throw unexpected();
    return { status: "ingetrokken", document: parseDocument(body), tegenhouders: parseBlockers(body.tegenhouders) };
  } catch (error) {
    if (signal.aborted || error instanceof ApiError) throw error;
    throw new ApiError("invalid-response", "De API gaf een onleesbaar antwoord.");
  }
}

// Start de tekstextractie (opnieuw); de API antwoordt direct met `bezig` en leest
// daarna op de achtergrond. Eén poging, geen retry.
export async function startExtraction(
  securityId: string, documentId: string, signal: AbortSignal,
): Promise<DocumentExtraction> {
  const path = `${documentsPath(securityId)}/${encodeURIComponent(documentId)}/extraction`;
  return parseExtraction(await requestJson(path, signal, { method: "POST" }));
}

// Cijfers opnieuw lezen (documentcijfers): een nieuwe figure-run, die meteen `bezig` is.
export async function startFigures(
  securityId: string, documentId: string, signal: AbortSignal,
): Promise<FigureRun> {
  const path = `${documentsPath(securityId)}/${encodeURIComponent(documentId)}/figures`;
  return parseFigureRun(await requestJson(path, signal, { method: "POST" }));
}

const REPORT_OUTCOMES: readonly ReportCandidate["outcome"][] = [
  "wacht", "toegevoegd", "al aanwezig", "overgeslagen", "grens bereikt",
];
const REPORT_PERIOD_KINDS: readonly ReportSearch["periods"][number]["kind"][] = ["boekjaar", "kwartaal"];

function parseReportPeriod(value: unknown): ReportSearch["periods"][number] {
  const period = record(value);
  return { kind: pick(REPORT_PERIOD_KINDS, period.kind), label: text(period.label),
    start: text(period.start), end: text(period.end) };
}

function parseReportCandidate(value: unknown): ReportCandidate {
  const candidate = record(value);
  return { url: text(candidate.url), period: text(candidate.period),
    outcome: pick(REPORT_OUTCOMES, candidate.outcome), reason: nullableText(candidate.reason),
    document_id: nullableText(candidate.document_id), source: nullableText(candidate.source) };
}

function parseReportSearch(value: unknown): ReportSearch {
  const item = record(value);
  return {
    id: text(item.id), status: pick(FIGURE_STATUSES, item.status),
    provider: pick(FIGURE_PROVIDERS, item.provider), started_at: text(item.started_at),
    finished_at: nullableText(item.finished_at), reason: nullableText(item.reason),
    cli_version: nullableText(item.cli_version), model: nullableText(item.model),
    periods: list(item.periods, parseReportPeriod),
    candidates: list(item.candidates, parseReportCandidate),
  };
}

function reportSearchesPath(securityId: string): string {
  return `/api/v1/securities/${encodeURIComponent(securityId)}/report-searches`;
}

// Rapporten zoeken (rapporten-zoeken): een nieuwe zoekrun, meteen `bezig` (of `gereed` als er
// niets te zoeken is); zoeken en ophalen lopen in de API op de achtergrond. Eén poging.
export async function startReportSearch(securityId: string, signal: AbortSignal): Promise<ReportSearch> {
  return parseReportSearch(await requestJson(reportSearchesPath(securityId), signal, { method: "POST" }));
}

// De laatst gestarte zoekrun; null als er nooit is gezocht.
export async function latestReportSearch(securityId: string, signal: AbortSignal): Promise<ReportSearch | null> {
  const body = await requestJson(`${reportSearchesPath(securityId)}/latest`, signal);
  return body === null ? null : parseReportSearch(body);
}

// Elke ooit gevraagde periode zonder actief document, met de laatste kandidaat; nieuwste eerst.
export async function listOpenPeriods(securityId: string, signal: AbortSignal): Promise<OpenPeriod[]> {
  return list(await requestJson(`${reportSearchesPath(securityId)}/open-periods`, signal), (entry) => {
    const item = record(entry);
    return { ...parseReportPeriod(item),
      candidate: item.candidate === null ? null : parseReportCandidate(item.candidate) };
  });
}

// Of de documenten actueel genoeg zijn voor een advies, met peildatum vandaag; zonder netwerk.
export async function getDocumentActualiteit(securityId: string, signal: AbortSignal): Promise<DocumentActualiteit> {
  const item = record(await requestJson(`${reportSearchesPath(securityId)}/actualiteit`, signal));
  return { status: pick(["actueel", "verouderd", "onbekend"] as const, item.status),
    reason: nullableText(item.reason), period: item.period === null ? null : parseReportPeriod(item.period),
    missing: list(item.missing, text) };
}

// De bestaande route nummert zowel fysieke PDF-pagina's als tekstpassages vanaf 1.
export async function getDocumentPassage(
  securityId: string, documentId: string, position: number, signal: AbortSignal, snapshotId?: string,
): Promise<components["schemas"]["PassageResponse"]> {
  const path = `${documentsPath(securityId)}/${encodeURIComponent(documentId)}/passages/${position}`;
  const value = await requestJson(path + snapshotQuery(snapshotId), signal);
  if (isRecord(value) && value.document_id === documentId && value.position === position &&
      typeof value.text === "string") {
    return { document_id: documentId, position, text: value.text };
  }
  throw unexpected();
}

function parseFragmentPart(value: unknown): FragmentPart {
  if (isRecord(value) && typeof value.text === "string" && typeof value.hit === "boolean") {
    return { text: value.text, hit: value.hit };
  }
  throw unexpected();
}

function parsePassageHit(value: unknown): PassageHit {
  if (!isRecord(value) || !Array.isArray(value.fragment)) throw unexpected();
  const media_type = MEDIA_TYPES.find((item) => item === value.media_type);
  const { document_id, filename, sha256, added_at, withdrawn_at, position } = value;
  if (media_type && typeof document_id === "string" && typeof filename === "string" &&
      typeof sha256 === "string" && typeof added_at === "string" && isNullableString(withdrawn_at) &&
      typeof position === "number" && Number.isInteger(position) && position >= 1) {
    return { document_id, filename, media_type, sha256, added_at, withdrawn_at, position,
      fragment: value.fragment.map(parseFragmentPart) };
  }
  throw unexpected();
}

// Zoeken in de uitgelezen tekst van de documenten van dit aandeel; alleen lokaal. Een
// ongeldige zoekterm geeft een ApiError met de melding van de API (422).
export async function searchPassages(
  securityId: string, term: string, signal: AbortSignal,
): Promise<PassageSearch> {
  const query = new URLSearchParams({ q: term });
  const body = await requestJson(
    `/api/v1/securities/${encodeURIComponent(securityId)}/passages?${query.toString()}`, signal);
  if (!isRecord(body) || !Array.isArray(body.hits) || typeof body.truncated !== "boolean") {
    throw unexpected();
  }
  return { hits: body.hits.map(parsePassageHit), truncated: body.truncated };
}

// De oorspronkelijke bytes; de aanroeper biedt ze als download aan.
export async function downloadDocument(
  securityId: string, documentId: string, signal: AbortSignal, snapshotId?: string,
): Promise<Blob> {
  const path = `${documentsPath(securityId)}/${encodeURIComponent(documentId)}`;
  const response = await request(path + snapshotQuery(snapshotId), signal, { timeoutMs: DOCUMENT_TIMEOUT_MS });
  try {
    return await response.blob();
  } catch (error) {
    if (signal.aborted) throw error;
    throw new ApiError("network", "Het document kon niet volledig worden opgehaald.");
  }
}

// --- Bevestiging (F2.9, esef-leidend-1) --------------------------------------------------
// Status, ontbrekend, vervallen, wat te kiezen is, wat bruikbaar is, controles en aandacht
// komen van de API; waarden blijven decimale tekst. Alleen lokale gegevens: geen
// leverancier of register.

const SOURCES: readonly SourceValueInfo["source"][] = ["esef", "sec", "eodhd", "document"];
const UNITS: readonly SourceValueInfo["unit"][] = ["bedrag", "aantal", "fractie", "verhouding", "tekst"];
const PERIOD_KINDS: readonly ReportingPeriod["kind"][] = ["boekjaar", "kwartaal", "reeks"];
const OVERVIEW_STATUSES: readonly ConfirmationRow["status"][] = [
  "bevestigd", "conflict", "leidend", "één bron", "afgeleid", "ontbrekend",
];
const CHECK_OUTCOMES: readonly FilingCheck["outcome"][] = [
  "geslaagd", "mislukt", "fout", "niet uitvoerbaar",
];

function pick<T>(options: readonly T[], value: unknown): T {
  const found = options.find((item) => item === value);
  if (found === undefined) throw unexpected();
  return found;
}

function text(value: unknown): string {
  if (typeof value !== "string") throw unexpected();
  return value;
}

// Een positie die een link opent (documentketen 2b): een geheel getal vanaf 1, anders null.
function foundPosition(value: unknown): number | null {
  return typeof value === "number" && Number.isInteger(value) && value >= 1 ? value : null;
}

function nullableText(value: unknown): string | null {
  if (!isNullableString(value)) throw unexpected();
  return value;
}

function list<T>(value: unknown, parse: (item: unknown) => T): T[] {
  if (!Array.isArray(value)) throw unexpected();
  return value.map(parse);
}

function record(value: unknown): Record<string, unknown> {
  if (!isRecord(value)) throw unexpected();
  return value;
}

function parseDisputed(value: unknown): DisputedValue | null {
  if (value === null) return null;
  const item = record(value);
  return { source: pick(["esef", "eodhd"] as const, item.source), origin: text(item.origin),
    source_path: text(item.source_path), value: text(item.value) };
}

function parseObservation(value: unknown): ObservationInfo {
  const item = record(value);
  if (typeof item.position !== "number") throw unexpected();
  return {
    id: text(item.id), concept: text(item.concept),
    period_kind: pick(["boekjaar", "kwartaal"] as const, item.period_kind),
    period_label: text(item.period_label), period_start: nullableText(item.period_start),
    period_end: text(item.period_end), value: text(item.value), unit: pick(UNITS, item.unit),
    currency: nullableText(item.currency), document_id: text(item.document_id),
    document_security_id: text(item.document_security_id), filename: text(item.filename),
    media_type: pick(MEDIA_TYPES, item.media_type), position: item.position,
    location: text(item.location), reason: text(item.reason), recorded_at: text(item.recorded_at),
    disputed: parseDisputed(item.disputed), withdrawn_at: nullableText(item.withdrawn_at),
    withdrawal_reason: nullableText(item.withdrawal_reason),
    figure: item.figure === null ? null : parseFigureEvidence(item.figure),
    quote: nullableText(item.quote ?? null), found_position: foundPosition(item.found_position),
  };
}

function parseFigureEvidence(value: unknown): NonNullable<ObservationInfo["figure"]> {
  const item = record(value);
  if (typeof item.scale !== "number") throw unexpected();
  const cells = item.cells ?? [];
  if (!Array.isArray(cells)) throw unexpected();
  return { run_id: text(item.run_id), line: text(item.line), column: text(item.column),
    shown: text(item.shown), scale: item.scale, cells: cells.map(parseFigureCell) };
}

function parseFigureCell(value: unknown): NonNullable<ObservationInfo["figure"]>["cells"][number] {
  const item = record(value);
  if (typeof item.position !== "number" || typeof item.scale !== "number") throw unexpected();
  return { position: item.position, line: text(item.line), column: text(item.column),
    shown: text(item.shown), scale: item.scale };
}

function parseChoice(value: unknown): ChoiceInfo {
  const item = record(value);
  if (typeof item.expired !== "boolean") throw unexpected();
  return {
    id: text(item.id), concept: text(item.concept),
    period_kind: pick(["boekjaar", "kwartaal"] as const, item.period_kind),
    period_label: text(item.period_label), period_start: nullableText(item.period_start),
    period_end: text(item.period_end), value: text(item.value), unit: pick(UNITS, item.unit),
    currency: nullableText(item.currency), source: pick(SOURCES, item.source),
    origin: text(item.origin), source_path: text(item.source_path), reason: text(item.reason),
    recorded_at: text(item.recorded_at), withdrawn_at: nullableText(item.withdrawn_at),
    withdrawal_reason: nullableText(item.withdrawal_reason), expired: item.expired,
  };
}

function parseSourceValue(value: unknown): SourceValueInfo {
  const item = record(value);
  if (typeof item.choosable !== "boolean") throw unexpected();
  return {
    source: pick(SOURCES, item.source), value: text(item.value), unit: pick(UNITS, item.unit),
    currency: nullableText(item.currency), origin: text(item.origin),
    source_path: text(item.source_path), disputed: parseDisputed(item.disputed),
    observation: item.observation === null ? null : parseObservation(item.observation),
    choosable: item.choosable,
  };
}

function parsePeriod(value: unknown): ReportingPeriod | null {
  if (value === null) return null;
  const item = record(value);
  return { kind: pick(PERIOD_KINDS, item.kind), label: text(item.label), start: text(item.start),
    end: text(item.end) };
}

function parseCheck(value: unknown): FilingCheck {
  const item = record(value);
  return {
    report_id: text(item.report_id), start: text(item.start), end: text(item.end),
    currency: text(item.currency), outcome: pick(CHECK_OUTCOMES, item.outcome),
    reason: text(item.reason), paths: list(item.paths, text),
    difference: nullableText(item.difference ?? null), tolerance: nullableText(item.tolerance ?? null),
  };
}

function parseRow(value: unknown): ConfirmationRow {
  const item = record(value);
  if (typeof item.choice_needed !== "boolean" || typeof item.usable !== "boolean" ||
    typeof item.automatic !== "boolean" || typeof item.required !== "boolean") throw unexpected();
  return {
    required: item.required, concept: text(item.concept), unit: pick(UNITS, item.unit), period: parsePeriod(item.period),
    on_date: nullableText(item.on_date), period_label: nullableText(item.period_label),
    status: pick(OVERVIEW_STATUSES, item.status), reason: nullableText(item.reason),
    choice_needed: item.choice_needed, values: list(item.values, parseSourceValue),
    withdrawn: list(item.withdrawn, parseObservation),
    current_choice: item.current_choice === null ? null : parseChoice(item.current_choice),
    history: list(item.history, parseChoice),
    notice: nullableText(item.notice), checks: list(item.checks, parseCheck),
    blocked: nullableText(item.blocked), block_lifted: nullableText(item.block_lifted),
    automatic: item.automatic, usable: item.usable, attention: nullableText(item.attention),
    derived_value: nullableText(item.derived_value), derived_currency: nullableText(item.derived_currency),
    wait: item.wait === null || item.wait === undefined ? null : parseRowWait(item.wait),
  };
}

const WAIT_KINDS: readonly RowWait["kind"][] = ["ontbreekt", "afgewezen", "lezen", "geen_waarde", "niet_gezocht"];

function parseRowWait(value: unknown): RowWait {
  const item = record(value);
  if (item.position !== null && typeof item.position !== "number") throw unexpected();
  return {
    kind: pick(WAIT_KINDS, item.kind), label: text(item.label), document_id: nullableText(item.document_id),
    source_type: item.source_type === null ? null : pick(SOURCE_TYPES, item.source_type),
    document_label: nullableText(item.document_label), position: item.position,
    reason: nullableText(item.reason), read_at: nullableText(item.read_at),
    candidate: item.candidate === null ? null : parseReportCandidate(item.candidate),
  };
}

function parseFiscalPeriod(value: unknown): FiscalPeriodInfo {
  const item = record(value);
  return { kind: pick(["boekjaar", "kwartaal"] as const, item.kind), label: text(item.label),
    start: text(item.start), end: text(item.end), source: text(item.source) };
}

function parseGap(value: unknown): CalendarGap {
  const item = record(value);
  return { reason: text(item.reason), concepts: list(item.concepts, text) };
}

function securityPath(securityId: string): string {
  return `/api/v1/securities/${encodeURIComponent(securityId)}`;
}

export async function getConfirmation(securityId: string, signal: AbortSignal): Promise<Confirmation> {
  const body = record(await requestJson(`${securityPath(securityId)}/confirmation`, signal));
  return { calendar: list(body.calendar, parseFiscalPeriod), missing_sources: list(body.missing_sources, text),
    gaps: list(body.gaps, parseGap), rows: list(body.rows, parseRow),
    source_rule: text(body.source_rule), checks: list(body.checks, parseCheck) };
}

// Eén poging, geen retry; een weigering (422) geeft de melding van de API.
export async function recordObservation(
  securityId: string, body: ObservationRequest, signal: AbortSignal,
): Promise<ObservationInfo> {
  return parseObservation(await requestJson(`${securityPath(securityId)}/observations`, signal,
    { method: "POST", body }));
}

export async function withdrawObservation(
  securityId: string, observationId: string, reason: string, signal: AbortSignal,
): Promise<ObservationInfo> {
  const path = `${securityPath(securityId)}/observations/${encodeURIComponent(observationId)}/withdrawal`;
  return parseObservation(await requestJson(path, signal, { method: "POST", body: { reason } }));
}

// Met oorsprong, bronpad en de getoonde waarde: de API kiest alleen precies die bronwaarde.
export async function recordChoice(
  securityId: string, body: ChoiceRequest, signal: AbortSignal,
): Promise<ChoiceInfo> {
  return parseChoice(await requestJson(`${securityPath(securityId)}/choices`, signal,
    { method: "POST", body }));
}

export async function withdrawChoice(
  securityId: string, choiceId: string, reason: string, signal: AbortSignal,
): Promise<ChoiceInfo> {
  const path = `${securityPath(securityId)}/choices/${encodeURIComponent(choiceId)}/withdrawal`;
  return parseChoice(await requestJson(path, signal, { method: "POST", body: { reason } }));
}

// --- Snapshots (F2.9) --------------------------------------------------------------------
// Inhoud, herkomst, controles en volledigheid komen zoals opgeslagen van de API; waarden
// blijven decimale tekst. Een snapshot verandert nooit: geen wijzig- of wisroute.

const SNAPSHOT_OUTCOMES: readonly SnapshotSummary["outcome"][] = ["volledig", "onvolledig"];
const COMPLETENESS_STATUSES: readonly CombinationInfo["status"][] = [
  "beschikbaar", "ontbrekend", "conflicterend", "ongeldig",
];

function parseSnapshotSummary(value: unknown): SnapshotSummary {
  const item = record(value);
  if (typeof item.catalog_version !== "number" || typeof item.deviations !== "number") throw unexpected();
  return { id: text(item.id), reference_date: text(item.reference_date), catalog_version: item.catalog_version,
    outcome: pick(SNAPSHOT_OUTCOMES, item.outcome), deviations: item.deviations, recorded_at: text(item.recorded_at) };
}

function parseSnapshotSource(value: unknown): SnapshotSource {
  const item = record(value);
  return { source: pick(SOURCES, item.source), origin: text(item.origin), source_path: text(item.source_path),
    value: text(item.value), on_date: nullableText(item.on_date),
    document_id: nullableText(item.document_id), position: item.position == null ? null : Number(item.position),
    reason: nullableText(item.reason), quote: nullableText(item.quote ?? null),
    found_position: foundPosition(item.found_position) };
}

function parseSnapshotValue(value: unknown): SnapshotValueInfo {
  const item = record(value);
  if (typeof item.document_confirmed !== "boolean") throw unexpected();
  return {
    concept: text(item.concept), period: parsePeriod(item.period), on_date: nullableText(item.on_date),
    value: text(item.value), unit: pick(["bedrag", "aantal", "bedrag_per_aandeel", "fractie", "verhouding", "tekst"] as const, item.unit), currency: nullableText(item.currency),
    origin: pick(["bevestigd", "keuze", "afgeleid"] as const, item.origin), sources: list(item.sources, parseSnapshotSource),
    document_confirmed: item.document_confirmed, choice_id: nullableText(item.choice_id),
    choice_reason: nullableText(item.choice_reason),
  };
}

function parseCombination(value: unknown): CombinationInfo {
  const item = record(value);
  return {
    concept: text(item.concept), obligation: pick(["V", "V*", "O"] as const, item.obligation),
    status: pick(COMPLETENESS_STATUSES, item.status), period: parsePeriod(item.period),
    on_date: nullableText(item.on_date), value: nullableText(item.value), reasons: list(item.reasons, text),
  };
}

function parseSnapshot(value: unknown): SnapshotInfo {
  const item = record(value);
  const rule = item.source_rule === null ? null : record(item.source_rule);
  // Een snapshot van vóór spec 11 heeft geen valuta.
  const currency = item.calculation_currency == null ? null : record(item.calculation_currency);
  return {
    ...parseSnapshotSummary(item), values: list(item.values, parseSnapshotValue),
    source_rule: rule === null ? null : { version: text(rule.version), checks: list(rule.checks, parseCheck) },
    calculation_currency: currency === null ? null : {
      currency: nullableText(currency.currency), year: nullableText(currency.year), source: text(currency.source),
      listing_currency: nullableText(currency.listing_currency), quote_unit: text(currency.quote_unit),
    },
    completeness: list(item.completeness, parseCombination),
  };
}

function snapshotsPath(securityId: string): string {
  return `${securityPath(securityId)}/snapshots`;
}

// Eén poging, geen retry. `created` is false als een snapshot met dezelfde inhoud al
// bestond (HTTP 200 in plaats van 201); een weigering (422) geeft de melding van de API.
export async function makeSnapshot(
  securityId: string, referenceDate: string, signal: AbortSignal,
): Promise<{ snapshot: SnapshotInfo; created: boolean }> {
  const response = await request(snapshotsPath(securityId), signal,
    { method: "POST", body: { reference_date: referenceDate } });
  let body: unknown;
  try {
    body = await response.json();
  } catch (error) {
    if (signal.aborted) throw error;
    throw new ApiError("invalid-response", "De API gaf een onleesbaar antwoord.");
  }
  return { snapshot: parseSnapshot(body), created: response.status === 201 };
}

// Nieuwste eerst, zoals de API ze levert.
export async function listSnapshots(securityId: string, signal: AbortSignal): Promise<SnapshotSummary[]> {
  return list(await requestJson(snapshotsPath(securityId), signal), parseSnapshotSummary);
}

export async function getSnapshot(securityId: string, snapshotId: string, signal: AbortSignal): Promise<SnapshotInfo> {
  return parseSnapshot(await requestJson(`${snapshotsPath(securityId)}/${encodeURIComponent(snapshotId)}`, signal));
}

export type AnalysisSummary = components["schemas"]["AnalyseSamenvatting"];
export type Analysis = components["schemas"]["Analyse"];
export type DecisionInput = components["schemas"]["DecisionRequest"];
export type NewAnalysisInput = components["schemas"]["NewAnalysisRequest"];
export type AnalysisSnapshot = components["schemas"]["AnalyseSnapshot"];
export type Decision = components["schemas"]["Beslissing"];

function analysesPath(securityId: string): string {
  return `${securityPath(securityId)}/analyses`;
}

function analysisPath(securityId: string, runId: string): string {
  return `${analysesPath(securityId)}/${encodeURIComponent(runId)}`;
}

function parseAnalysisSummary(value: unknown): AnalysisSummary {
  const item = record(value);
  text(item.id);
  text(item.tijdstip);
  text(item.snapshot_id);
  text(item.snapshot_peildatum);
  nullableText(item.snapshot_vastgelegd);
  record(item.modelzone);
  text(item.koersdatum);
  text(item.p0);
  text(item.q);
  nullableText(item.valuta);
  nullableText(item.verkoopmethode);
  text(item.q_bij_p0);
  nullableText(item.uitkomst);
  nullableText(item.keuze);
  record(item.koopgrens);
  record(item.irr);
  if (typeof item.nummer !== "number" || typeof item.rekenversie !== "number" ||
      !Array.isArray(item.gewijzigde_aannames)) throw unexpected();
  return item as AnalysisSummary;
}

function parseAnalysisSnapshot(value: unknown): AnalysisSnapshot {
  const item = record(value);
  text(item.id);
  text(item.peildatum);
  text(item.vastgelegd);
  if (typeof item.later_dan_nieuwste_analyse !== "boolean") throw unexpected();
  return item as AnalysisSnapshot;
}

// De snapshots die een nieuwe analyse dragen, laatst vastgelegd eerst.
export async function listAnalysisSnapshots(securityId: string, signal: AbortSignal): Promise<AnalysisSnapshot[]> {
  return list(await requestJson(`${analysesPath(securityId)}/snapshots`, signal), parseAnalysisSnapshot);
}

// Nieuwe analyse: 201 als nieuw, 200 met dezelfde analyse; een weigering (422) draagt begrip en reden.
// 201 is een nieuwe run; 200 geeft de bestaande run met gelijke invoer en rekenversie terug.
export async function createAnalysis(
  securityId: string, body: NewAnalysisInput, signal: AbortSignal,
): Promise<{ analysis: AnalysisSummary; snapshots: AnalysisSnapshot[]; created: boolean }> {
  const response = await request(analysesPath(securityId), signal, { method: "POST", body });
  let json: unknown;
  try {
    json = await response.json();
  } catch (error) {
    if (signal.aborted) throw error;
    throw new ApiError("invalid-response", "De API gaf een onleesbaar antwoord.");
  }
  const analysis = parseAnalysisSummary(json);
  return { analysis, snapshots: list(record(json).snapshots, parseAnalysisSnapshot), created: response.status === 201 };
}

export async function listAnalyses(securityId: string, signal: AbortSignal): Promise<AnalysisSummary[]> {
  return list(await requestJson(analysesPath(securityId), signal), parseAnalysisSummary);
}

// Het vijfpagina-rapport als PDF; een 409 draagt de oorzaak in `detail` (ApiError.message).
export async function getAnalysisReport(securityId: string, runId: string, signal: AbortSignal): Promise<Blob> {
  const response = await request(`${analysisPath(securityId, runId)}/rapport.pdf`, signal, { timeoutMs: 60_000 });
  if (response.headers.get("Content-Type") !== "application/pdf") {
    throw new ApiError("invalid-response", "De API gaf geen PDF.");
  }
  try {
    return await response.blob();
  } catch (error) {
    if (signal.aborted) throw error;
    throw new ApiError("invalid-response", "De API gaf een onleesbaar antwoord.");
  }
}

export async function startRecommendation(securityId: string, runId: string, signal: AbortSignal): Promise<components["schemas"]["Aanbevelingsopdracht"]> {
  const item = record(await requestJson(`${analysisPath(securityId, runId)}/aanbevelingsopdracht`, signal, { method: "POST" }));
  text(item.id); text(item.gestart); text(item.status);
  return item as components["schemas"]["Aanbevelingsopdracht"];
}

// Broncontrole-opdracht: de cijferruns op `bezig`; de uitkomst verschijnt in Bevestiging.
export async function startSourceCheck(securityId: string, runId: string, signal: AbortSignal): Promise<FigureRun[]> {
  const runs = await requestJson(`${analysisPath(securityId, runId)}/broncontrole`, signal, { method: "POST" });
  if (!Array.isArray(runs)) throw new Error("Onverwacht antwoord van de API");
  return runs.map(parseFigureRun);
}

export async function getAnalysis(securityId: string, runId: string, signal: AbortSignal): Promise<Analysis> {
  const detail = record(await requestJson(analysisPath(securityId, runId), signal));
  parseAnalysisSummary(detail.samenvatting);
  record(detail.omgekeerde_toets);
  record(detail.multiples);
  record(detail.houdgrens);
  record(detail.houdprijs);
  record(detail.modelzone);
  if (detail.zonevergelijking !== null) record(detail.zonevergelijking);
  if (!Array.isArray(detail.scenarios) || !Array.isArray(detail.invoerverschillen) ||
      !Array.isArray(detail.effect)) throw unexpected();
  list(detail.aanbevelingen, (value) => {
    const item = record(value);
    text(item.id);
    text(item.tijdstip);
    text(item.uitkomst);
    text(item.these);
    list(item.dragende_aannames, (assumption) => {
      if (typeof assumption === "string") return text(assumption);
      const a = record(assumption);
      for (const field of ["aanname", "anker", "bereik", "tegenbewijs", "omslagvoorwaarde"]) text(a[field]);
      list(a.bronnen, (source) => {
        const b = record(source); text(b.document_id); text(b.citaat_id);
        if (!Number.isInteger(b.positie) || Number(b.positie) < 1) throw unexpected();
      });
    });
    text(item.tegenbewijs);
    text(item.auteur);
  });
  list(detail.beslissingen, parseDecision);
  return detail as Analysis;
}

function parseDecision(value: unknown): Decision {
  const item = record(value);
  text(item.id);
  text(item.tijdstip);
  text(item.keuze);
  text(item.reden);
  nullableText(item.aanbeveling_id);
  return item as Decision;
}

export async function saveDecision(securityId: string, runId: string, body: DecisionInput, signal: AbortSignal): Promise<Decision> {
  return parseDecision(await requestJson(`${analysisPath(securityId, runId)}/decisions`, signal, { method: "POST", body }));
}

// --- Notities (F2.2) ---------------------------------------------------------------------
// De backend controleert de inhoud; hier alleen of het antwoord JSON van de verwachte vorm is.

function isJson(value: unknown, depth = 0): value is JsonValue {
  if (depth > 64) return false;
  if (value === null || typeof value === "string" || typeof value === "boolean") return true;
  if (typeof value === "number") return Number.isFinite(value);
  if (Array.isArray(value)) return value.every((item) => isJson(item, depth + 1));
  return isRecord(value) && Object.values(value).every((item) => isJson(item, depth + 1));
}

function parseContent(value: unknown): NoteContent {
  if (isRecord(value) && value.type === "doc" && isJson(value)) return value;
  throw unexpected();
}

function parseNoteSummary(value: unknown): NoteSummary {
  if (!isRecord(value)) throw unexpected();
  const { id, title, revision, updated_at } = value;
  if (typeof id === "string" && typeof title === "string" && typeof revision === "number" &&
      typeof updated_at === "string") {
    return { id, title, revision, updated_at };
  }
  throw unexpected();
}

function parseNoteSaved(value: unknown): NoteSaved {
  if (!isRecord(value)) throw unexpected();
  const { id, security_id, schema_version, created_at } = value;
  const { title, revision, updated_at } = parseNoteSummary(value);
  if (typeof security_id === "string" && typeof schema_version === "number" &&
      typeof created_at === "string" && typeof id === "string") {
    return { id, security_id, title, content: parseContent(value.content), schema_version,
      revision, created_at, updated_at };
  }
  throw unexpected();
}

function parseNoteSource(value: unknown): NoteSource {
  if (!isRecord(value)) throw unexpected();
  const { document_id, position, filename, withdrawn_at, available } = value;
  const media_type = value.media_type === null ? null : MEDIA_TYPES.find((item) => item === value.media_type);
  if (typeof document_id === "string" && typeof position === "number" && isNullableString(filename) &&
      media_type !== undefined && isNullableString(withdrawn_at) && typeof available === "boolean") {
    return { document_id, position, filename, media_type, withdrawn_at, available,
      found_position: foundPosition(value.found_position) };
  }
  throw unexpected();
}

function notesPath(securityId: string, noteId?: string): string {
  const base = `${securityPath(securityId)}/notes`;
  return noteId === undefined ? base : `${base}/${encodeURIComponent(noteId)}`;
}

export async function listNotes(securityId: string, signal: AbortSignal): Promise<NoteSummary[]> {
  const body = await requestJson(notesPath(securityId), signal);
  if (!Array.isArray(body)) throw unexpected();
  return body.map(parseNoteSummary);
}

function parseNoteHit(value: unknown): NoteHit {
  if (!isRecord(value) || !Array.isArray(value.fragment)) throw unexpected();
  return { ...parseNoteSummary(value), fragment: value.fragment.map(parseFragmentPart) };
}

// Zoeken in titel en tekst van de notities van dit aandeel; alleen lokaal. Een ongeldige
// zoekterm geeft een ApiError met de melding van de API (422).
export async function searchNotes(securityId: string, term: string, signal: AbortSignal): Promise<NoteSearch> {
  const query = new URLSearchParams({ q: term });
  const body = await requestJson(`${notesPath(securityId)}/search?${query.toString()}`, signal);
  if (!isRecord(body) || !Array.isArray(body.hits) || typeof body.truncated !== "boolean") {
    throw unexpected();
  }
  return { hits: body.hits.map(parseNoteHit), truncated: body.truncated };
}

export async function getNote(securityId: string, noteId: string, signal: AbortSignal): Promise<NoteInfo> {
  const body = await requestJson(notesPath(securityId, noteId), signal);
  if (!isRecord(body) || !Array.isArray(body.sources)) throw unexpected();
  return { ...parseNoteSaved(body), sources: body.sources.map(parseNoteSource) };
}

// Eén poging, geen retry; een ongeldige titel of inhoud geeft 422 met de reden.
export async function createNote(securityId: string, body: NoteRequest, signal: AbortSignal): Promise<NoteSaved> {
  return parseNoteSaved(await requestJson(notesPath(securityId), signal, { method: "POST", body }));
}

// Een andere opgeslagen revisie geeft 409, een verwijderde notitie 404; er is dan niets gewijzigd.
export async function updateNote(
  securityId: string, noteId: string, body: NoteUpdateRequest, signal: AbortSignal,
): Promise<NoteSaved> {
  return parseNoteSaved(await requestJson(notesPath(securityId, noteId), signal, { method: "PUT", body }));
}

// Definitief, alleen bij deze revisie; een andere geeft 409 en wist niets.
// Verwijdert het aandeel met onderneming en het hele dossier; 409 met reden bij een lopende
// import of een tweede aandeel bij de onderneming.
export async function deleteSecurity(id: string, signal: AbortSignal): Promise<void> {
  await request(`/api/v1/securities/${encodeURIComponent(id)}`, signal, { method: "DELETE" });
}

export type DeletedAnalysis = components["schemas"]["TeWissenAnalyseResponse"];
// `deleted` false: er is niets verwijderd; `analyses` is de actuele lijst om opnieuw te bevestigen.
export type HistoryDeletion = { deleted: true } | { deleted: false; analyses: DeletedAnalysis[] };

// Verwijdert een snapshot of analyse met precies de bevestigde analyses (`analyses`).
export async function deleteHistoryItem(
  securityId: string, item: { snapshotId: string } | { runId: string }, analyses: string[], signal: AbortSignal,
): Promise<HistoryDeletion> {
  const part = "snapshotId" in item
    ? `snapshots/${encodeURIComponent(item.snapshotId)}` : `analyses/${encodeURIComponent(item.runId)}`;
  const query = new URLSearchParams(analyses.map((id) => ["analyses", id]));
  try {
    await request(`/api/v1/securities/${encodeURIComponent(securityId)}/${part}?${query}`, signal, { method: "DELETE" });
    return { deleted: true };
  } catch (error) {
    if (error instanceof ApiError && error.status === 409 && isRecord(error.body) && Array.isArray(error.body.analyses)) {
      const listed = error.body.analyses.map((value: unknown) => {
        if (!isRecord(value) || typeof value.id !== "string" || typeof value.nummer !== "number") throw unexpected();
        return { id: value.id, nummer: value.nummer };
      });
      return { deleted: false, analyses: listed };
    }
    throw error;
  }
}

export async function deleteNote(
  securityId: string, noteId: string, revision: number, signal: AbortSignal,
): Promise<void> {
  await request(`${notesPath(securityId, noteId)}?revision=${revision}`, signal, { method: "DELETE" });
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


// Imports zijn expliciete POSTs, elk precies één poging; het leespad blijft lokaal.
export type ReportImport = components["schemas"]["ReportImport"];
export type ReportOutcome = components["schemas"]["ReportOutcome"];
export type ReportsImport = components["schemas"]["ReportsImportResponse"];
// `financials` alleen met wat het periodebegin van een rapportage aanwijst.
type ReportPeriod = Pick<components["schemas"]["FinancialObservation"], "provider_key" | "period_start" | "report_id">;
export type ReportsStatus = Pick<components["schemas"]["ReportsStatus"], "imports" | "attempts" | "current_until"> &
  { financials: ReportPeriod[] };

export async function getImportAvailability(securityId: string, signal: AbortSignal): Promise<boolean> {
  const body = record(await requestJson(`${securityPath(securityId)}/company-data`, signal));
  if (typeof body.import_available !== "boolean") throw unexpected();
  return body.import_available;
}

function parseReportReference(value: unknown): ReportImport["report"] {
  const item = record(value);
  if (item.error_count !== null && typeof item.error_count !== "number") throw unexpected();
  return { source_id: text(item.source_id), period_end: text(item.period_end),
    registered_at: text(item.registered_at), location: text(item.location),
    data_location: nullableText(item.data_location), error_count: item.error_count };
}

function parseReportImport(value: unknown): ReportImport {
  const item = record(value);
  if (typeof item.request_count !== "number" || typeof item.fact_count !== "number" ||
    (item.normalization_version !== null && typeof item.normalization_version !== "number")) throw unexpected();
  return { id: text(item.id), provider: text(item.provider), dataset: pick(["esef"] as const, item.dataset),
    listing_id: text(item.listing_id), provider_code: text(item.provider_code),
    report: parseReportReference(item.report), period_from: text(item.period_from), period_to: text(item.period_to),
    fetched_at: text(item.fetched_at), request_count: item.request_count,
    outcome: pick(["published", "unchanged", "failed"] as const, item.outcome),
    error: nullableText(item.error), delivery_id: nullableText(item.delivery_id),
    content_hash: nullableText(item.content_hash), download_hash: nullableText(item.download_hash),
    fact_count: item.fact_count, normalization_version: item.normalization_version };
}

export async function getReports(securityId: string, signal: AbortSignal): Promise<ReportsStatus> {
  const body = record(await requestJson(`${securityPath(securityId)}/reports`, signal));
  return { imports: list(body.imports, parseReportImport), attempts: list(body.attempts, parseReportImport),
    financials: list(body.financials, (value) => {
      const item = record(value);
      return { provider_key: text(item.provider_key), period_start: nullableText(item.period_start ?? null),
        report_id: nullableText(item.report_id ?? null) };
    }),
    current_until: Object.fromEntries(Object.entries(record(body.current_until)).map(([id, value]) => [id, text(value)])) };
}

export async function importDataset(
  securityId: string, dataset: Exclude<DatasetStatus["dataset"], "sec">, signal: AbortSignal,
): Promise<DatasetStatus> {
  return parseDatasetStatus(await requestJson(`${securityPath(securityId)}/imports/eodhd/${dataset}`,
    signal, { method: "POST", timeoutMs: 120_000 }));
}

export async function importSecFacts(
  securityId: string, signal: AbortSignal,
): Promise<components["schemas"]["SecFactsImportResponse"]> {
  const body = record(await requestJson(`${securityPath(securityId)}/imports/sec`,
    signal, { method: "POST", timeoutMs: 120_000 }));
  return {
    status: body.status === null ? null : parseDatasetStatus(body.status),
    message: body.message === null ? null : pick(["geen CIK", "geen 10-K"] as const, body.message),
  };
}

export async function importReports(securityId: string, signal: AbortSignal): Promise<ReportsImport> {
  const body = record(await requestJson(`${securityPath(securityId)}/imports/esef`,
    signal, { method: "POST", timeoutMs: 600_000 }));
  return { message: nullableText(body.message), outcomes: list(body.outcomes, (value) => {
    const item = record(value);
    return { report: parseReportReference(item.report),
      record: item.record === null ? null : parseReportImport(item.record), error: nullableText(item.error) };
  }) };
}

export type FirstAnalysisOrder = components["schemas"]["EersteAnalyseOpdracht"];
export type FirstAnalysisState = components["schemas"]["EersteAnalyseStand"];

function firstAnalysisPath(securityId: string): string {
  return `/api/v1/securities/${encodeURIComponent(securityId)}/eerste-analyse`;
}

function parseFirstAnalysisOrder(value: unknown): FirstAnalysisOrder {
  const item = record(value);
  return {
    effect_id: text(item.effect_id), snapshot_id: text(item.snapshot_id), id: text(item.id),
    gestart: text(item.gestart), status: pick(["bezig", "gereed", "mislukt"] as const, item.status),
    reden: nullableText(item.reden), provider: text(item.provider),
    cli_versie: nullableText(item.cli_versie), model: nullableText(item.model),
    run_id: nullableText(item.run_id), horizon: pick(horizons, item.horizon ?? 5),
  };
}

export const horizons = [1, 2, 3, 5] as const;
export type Horizon = typeof horizons[number];

export type FirstAnalysisStep = components["schemas"]["EersteAnalyseStap"];

function count(value: unknown): number {
  if (typeof value !== "number" || !Number.isInteger(value)) throw unexpected();
  return value;
}

function parseStepReason(value: unknown): FirstAnalysisStep["reden"] {
  if (value === null || value === undefined) return null;
  const item = record(value);
  if (item.soort === "kasbrug") return {
    soort: "kasbrug", boekjaar: text(item.boekjaar), gerealiseerd: text(item.gerealiseerd),
    basis_j1: text(item.basis_j1), afwijking: text(item.afwijking),
    richting: pick(["hoger", "lager"] as const, item.richting),
  };
  return { soort: pick(["overig"] as const, item.soort), herstelreden: text(item.herstelreden) };
}

function parseFirstAnalysisStep(value: unknown): FirstAnalysisStep {
  const item = record(value);
  return {
    opdracht_id: text(item.opdracht_id), nummer: count(item.nummer), effect_id: text(item.effect_id),
    soort: pick(["snapshot", "aannames", "controle", "bijstellen"] as const, item.soort),
    poging: count(item.poging), begin: text(item.begin), einde: nullableText(item.einde ?? null),
    uitkomst: item.uitkomst == null ? null : pick(["klaar", "bijstellen", "mislukt"] as const, item.uitkomst),
    reden: parseStepReason(item.reden),
  };
}

export async function getFirstAnalysis(securityId: string, signal: AbortSignal): Promise<FirstAnalysisState> {
  const item = record(await requestJson(firstAnalysisPath(securityId), signal));
  const expected = item.verwacht == null ? null : record(item.verwacht);
  return {
    snapshot_id: nullableText(item.snapshot_id), peildatum: nullableText(item.peildatum),
    opdracht: item.opdracht === null ? null : parseFirstAnalysisOrder(item.opdracht),
    opdracht_peildatum: nullableText(item.opdracht_peildatum ?? null),
    stappen: list(item.stappen ?? [], parseFirstAnalysisStep),
    verwacht: expected === null ? null : {
      analyse: nullableText(expected.analyse), advies: nullableText(expected.advies),
      reden: expected.reden == null ? null : pick(["langer", "geen_meting"] as const, expected.reden),
    },
  };
}

export type FirstAnalysisStart = { order: FirstAnalysisOrder; peildatum: string | null };

// De start noemt de peildatum van precies het snapshot dat de server voor de opdracht koos.
// Met een vertrekpunt herziet dezelfde opdracht de aannames van die analyse, met haar horizon.
export async function startFirstAnalysis(securityId: string, horizon: Horizon, signal: AbortSignal, vertrekpuntId?: string): Promise<FirstAnalysisStart> {
  const body = vertrekpuntId ? { horizon, vertrekpunt_id: vertrekpuntId } : { horizon };
  const item = record(await requestJson(firstAnalysisPath(securityId), signal, { method: "POST", body }));
  return { order: parseFirstAnalysisOrder(item), peildatum: nullableText(item.peildatum ?? null) };
}


export type MarketImportTask = components["schemas"]["MarktImportTaak"];
export type MarketImportState = components["schemas"]["MarktImportStand"];

function marketImportPath(securityId: string): string {
  return `/api/v1/securities/${encodeURIComponent(securityId)}/marktimports`;
}

function parseMarketImportTask(value: unknown): MarketImportTask {
  const item = record(value);
  return {
    effect_id: text(item.effect_id), id: text(item.id), gestart: text(item.gestart),
    peildatum: text(item.peildatum),
    status: pick(["bezig", "actueel", "geslaagd", "deels mislukt", "mislukt"] as const, item.status),
    reden: nullableText(item.reden),
  };
}

export async function getMarketImport(securityId: string, signal: AbortSignal): Promise<MarketImportState> {
  const item = record(await requestJson(marketImportPath(securityId), signal));
  if (typeof item.begrippen !== "number" || typeof item.feiten !== "number") throw unexpected();
  return { begrippen: item.begrippen, feiten: item.feiten,
    taak: item.taak === null ? null : parseMarketImportTask(item.taak) };
}

export async function startMarketImport(securityId: string, signal: AbortSignal): Promise<MarketImportTask> {
  return parseMarketImportTask(await requestJson(marketImportPath(securityId), signal, { method: "POST" }));
}

export async function getMarketImportTask(securityId: string, taskId: string, signal: AbortSignal): Promise<MarketImportTask> {
  return parseMarketImportTask(await requestJson(`${marketImportPath(securityId)}/${encodeURIComponent(taskId)}`, signal));
}
