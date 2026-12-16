// Invoerbehoud in Chromium voor scripts/verify-invoerbehoud.sh. Alle proeven bootsen de API na
// (page.route). Proef 1 tot en met 3 zijn overgenomen uit de verwijderde Playwright-tests notes-lock.ts en document-reader.ts, beperkt tot:
// 1. onopgeslagen notitietekst overleeft een 401 (poll en opslag) en het opnieuw
//    ontgrendelen, ook als het herlezen daarna mislukt en bij Opnieuw proberen;
// 2. een open blok Waarneming vastleggen in Bevestiging houdt zijn invoer bij een mislukte
//    herlezing en bij Opnieuw proberen, en verstuurt daarna precies die invoer;
// 3. een open Documenten-pagina pikt na een release (spec 38) de herlezing van een tweede
//    jaarverslag en zijn nieuwe cijfers op, ook na een meting zonder run op `bezig` en een
//    verversing die één 503 krijgt;
// 4. Nieuw aandeel (spec 46): handmatige invoer overleeft een zoekfout; daarna een niet-primaire
//    notering uit synthetische zoekdata kiezen en aanmaken; de aanmaakaanvraag heeft alleen die
//    notering met haar EODHD-code, geldig vanaf vandaag. Een US-notering vraagt haar MIC op
//    vóór het aanmaken. Inrichten stelt de identiteit vast en importeert de bijbehorende bronnen.
// 5. Opnieuw uitlezen vanuit de open lezer (documentketen 2a): bewaarde tekst tijdens en na
//    een mislukte poging, nieuwe tekst na een geslaagde ronde.
// 6. Bronverwijzingen in een notitie (documentketen 2b): na het opslaan geen link tot de server
//    de vindplaats bevestigt; 'Opgeslagen' verschijnt samen met de vindplaats of 'citaat
//    ontbreekt'. Mislukt die opvraag, dan blijven de bronnen zonder link.
// 7. Na een marktimport in een ander tabblad horen rente en marktstand bij dezelfde taak.
// Draait in de e2e-image in het stacknetwerk, via stdin:
//   docker compose run --rm -T --no-deps e2e node --input-type=module -
// Uitvoer: "GESLAAGD <proef>" per proef, of "MISLUKT <fout>" met "MAIN" en "PNG <base64>".
import { chromium, expect } from "@playwright/test";

const base = process.env.E2E_BASE_URL;
const target = process.env.E2E_WEB_TARGET;
const args = target ? [`--host-resolver-rules=MAP ${new URL(base).host} ${target}`] : [];
const timeout = { timeout: 10_000 };
const now = "2026-11-12T10:00:00Z";
const unused = { uitkomst: "verwijderen", waarnemingen: 0, tegenhouders: [] };

const security = (id, name) => ({
  id, name, symbol: "TEST", exchange: "XAMS", currency: "EUR", is_fictitious: true, company_id: id,
  company_name: name, isin: null, share_class: null, esef_applicable: true,
  listings: [{ id, symbol: "TEST", exchange: "XAMS", currency: "EUR", quote_unit: "eenheid", provider_identifiers: [] }],
});

// 1. Notitie: 401 in de Documenten-poll, 401 bij opslaan, daarna een mislukte herlezing.
const idleActivity = { taken: [], snapshot_verouderd: false, snapshot_tijdstip: null };

async function notes(page) {
  const securityId = "44444444-4444-4444-8444-444444444444";
  const path0 = `/api/v1/securities/${securityId}`;
  let expired = false;
  let rereadFails = false;
  let unlocks = 0;
  let saved = null;
  // Een lopende extractie laat Documenten elke 3 s pollen; die poll krijgt de eerste 401.
  const busy = {
    id: "55555555-5555-4555-8555-555555555555", security_id: securityId, filename: "bezig.pdf",
    media_type: "application/pdf", size_bytes: 1, sha256: "b".repeat(64), added_at: now,
    source_type: "jaarverslag", source_description: null, withdrawn_at: null, origins: [], figures: null,
    periods: [], gevolgen: unused, extraction: { status: "bezig", extractor: "fixture", extractor_version: "1", item_count: null,
      empty_count: null, reason: null, started_at: now, finished_at: null, has_text: false, text_run_id: null },
  };
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const method = route.request().method();
    if (path === "/api/v1/auth/unlock") {
      unlocks++;
      expired = false;
      return route.fulfill({ status: 204 });
    }
    if (expired) return route.fulfill({ status: 401, json: { detail: "Niet ontgrendeld" } });
    if (path === `${path0}/activiteit`) return route.fulfill({ json: idleActivity });
    if (path === path0 && rereadFails) return route.fulfill({ status: 503, json: { detail: "Database niet beschikbaar" } });
    if (path === path0) return route.fulfill({ json: security(securityId, "Notitietest") });
    if (path === `${path0}/notes` && method === "GET") return route.fulfill({ json: [] });
    if (path === `${path0}/notes` && method === "POST") {
      saved = route.request().postDataJSON();
      return route.fulfill({ status: 201, json: {
        id: "66666666-6666-4666-8666-666666666666", security_id: securityId, title: saved.title,
        content: saved.content, schema_version: 1, revision: 1, created_at: now, updated_at: now,
      } });
    }
    if (path === `${path0}/documents`) return route.fulfill({ json: [busy] });
    if (path === `${path0}/report-searches/open-periods`) return route.fulfill({ json: [] });
    if (path === `${path0}/company-data`) return route.fulfill({ json: { datasets: [], snapshot_refresh: [], import_available: false } });
    if (path.endsWith("/marktimports")) return route.fulfill({ json: { begrippen: 0, feiten: 0, verouderd: false, taak: null } });
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });

  await page.goto(`${base}/aandelen/${securityId}#notities`);
  const main = page.getByRole("main");
  const region = page.getByRole("region", { name: "Notities", exact: true });
  const title = region.getByLabel("Titel", { exact: true });
  const editor = region.getByLabel("Notitie", { exact: true });
  const save = region.getByRole("button", { name: "Opslaan" });
  const unlockHeading = main.getByRole("heading", { name: "Ontgrendelen" });
  const unlock = async () => {
    await main.getByLabel("API-sleutel").fill("fixture-sleutel");
    await main.getByRole("button", { name: "Ontgrendelen" }).click();
    await expect(unlockHeading).toHaveCount(0, timeout);
  };
  const kept = async (...texts) => {
    await expect(title).toHaveValue("Vraag", timeout);
    for (const text of texts) await expect(editor).toContainText(text, timeout);
    await expect(region.getByText("Niet opgeslagen", { exact: true })).toBeVisible(timeout);
  };

  await region.getByRole("button", { name: "Nieuwe notitie" }).click();
  await title.fill("Vraag");
  await editor.click();
  await page.keyboard.type("POLLTEKST");
  await kept("POLLTEKST");

  // De sessie verloopt; de Documenten-poll krijgt 401.
  expired = true;
  await expect(unlockHeading).toBeVisible({ timeout: 15_000 });
  await kept("POLLTEKST");
  await unlock();
  await kept("POLLTEKST");

  // De sessie verloopt; de opslag zelf krijgt 401.
  await editor.click();
  await page.keyboard.type(" OPSLAGTEKST");
  expired = true;
  await save.click();
  await expect(unlockHeading).toBeVisible(timeout);
  await kept("POLLTEKST", "OPSLAGTEKST");
  await unlock();
  await kept("POLLTEKST", "OPSLAGTEKST");

  // Na ontgrendelen mislukt het herlezen van het dossier; Opnieuw proberen ook eerst.
  await editor.click();
  await page.keyboard.type(" HERLEESTEKST");
  expired = true;
  await save.click();
  await expect(unlockHeading).toBeVisible(timeout);
  rereadFails = true;
  await unlock();
  const reread = main.getByRole("alert").filter({ hasText: "Dossier opnieuw lezen mislukt" });
  const retry = reread.getByRole("button", { name: "Opnieuw proberen" });
  await expect(reread).toBeVisible(timeout);
  await kept("POLLTEKST", "OPSLAGTEKST", "HERLEESTEKST");
  await retry.click();
  await expect(reread).toBeVisible(timeout);
  await kept("POLLTEKST", "OPSLAGTEKST", "HERLEESTEKST");
  rereadFails = false;
  await retry.click();
  await expect(reread).toHaveCount(0, timeout);
  await kept("POLLTEKST", "OPSLAGTEKST", "HERLEESTEKST");

  // De behouden tekst gaat bij opslaan naar de API.
  await save.click();
  await expect.poll(() => saved && JSON.stringify(saved.content), timeout).toContain("HERLEESTEKST");
  for (const text of ["POLLTEKST", "OPSLAGTEKST"]) expect(JSON.stringify(saved.content)).toContain(text);
  expect(saved.title).toBe("Vraag");
  expect(unlocks).toBe(3);
  await page.unrouteAll({ behavior: "ignoreErrors" });
}

// 2. Open blok in Bevestiging: een waarneming voor een ontbrekende waarde met een reden; de
// herlezing van de bevestiging mislukt, ook bij Opnieuw proberen, en slaagt daarna.
async function confirmation(page) {
  const securityId = "11111111-1111-4111-8111-111111111111";
  const path0 = `/api/v1/securities/${securityId}`;
  const documentId = "22222222-2222-4222-8222-222222222220";
  const period = { kind: "boekjaar", label: "2025", start: "2024-12-30", end: "2025-12-28" };
  const observation = {
    id: "44444444-4444-4444-8444-444444444444", concept: "resultaat_voor_belasting", period_kind: "boekjaar",
    period_label: "2025", period_start: period.start, period_end: period.end, value: "2889000000", unit: "bedrag",
    currency: "EUR", document_id: documentId, document_security_id: securityId, filename: "gereed.pdf",
    media_type: "application/pdf", position: 2, location: "gereed.pdf, pagina 2", reason: "Proef",
    recorded_at: "2026-11-07T10:00:00Z", disputed: null, withdrawn_at: null, withdrawal_reason: null,
    figure: null, quote: null, found_position: 2,
  };
  const document = {
    id: documentId, security_id: securityId, filename: "gereed.pdf", media_type: "application/pdf", size_bytes: 1,
    sha256: "a".repeat(64), added_at: now, source_type: "jaarverslag", source_description: null, withdrawn_at: null,
    origins: [], gevolgen: unused, figures: null, periods: [], extraction: null,
  };
  const data = {
    calendar: [{ ...period, source: "esef" }], missing_sources: [], gaps: [], source_rule: "esef-leidend-1", checks: [],
    rows: [{
      concept: "resultaat_voor_belasting", required: true, unit: "bedrag", period, on_date: null, period_label: "2025",
      status: "ontbrekend", reason: null, values: [], withdrawn: [], notice: null, checks: [], usable: false,
      attention: "Geen bron levert een waarde.", derived_value: null, derived_currency: null,
    }],
  };
  let failing = false;
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === `${path0}/activiteit`) return route.fulfill({ json: idleActivity });
    if (path === path0) return route.fulfill({ json: security(securityId, "Leestest") });
    if (path === `${path0}/company-data`) return route.fulfill({ json: { datasets: [], snapshot_refresh: [], import_available: false } });
    if (path === `${path0}/documents`) return route.fulfill({ json: [document] });
    if (path === `${path0}/notes` || path === `${path0}/report-searches/open-periods`) return route.fulfill({ json: [] });
    if (path === `${path0}/observations`) return route.fulfill({ status: 201, json: observation });
    if (path === `${path0}/confirmation`) return failing
      ? route.fulfill({ status: 503, json: { detail: "Niet beschikbaar" } })
      : route.fulfill({ json: data });
    if (path.endsWith("/marktimports")) return route.fulfill({ json: { begrippen: 0, feiten: 0, verouderd: false, taak: null } });
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });

  await page.goto(`${base}/aandelen/${securityId}#bevestiging`);
  const tabs = page.getByRole("navigation", { name: "Onderdelen van het dossier", exact: true });
  const tab = (name) => tabs.getByRole("link", { name: new RegExp(`^${name}`) });
  const part = page.getByRole("region", { name: "Bevestiging", exact: true });
  const block = part.getByRole("form", { name: "Waarneming vastleggen" });
  const reason = block.getByLabel("Reden", { exact: true });
  const amount = block.getByLabel("Waarde (bedrag)", { exact: true });
  const alert = part.getByRole("alert");
  const retry = alert.getByRole("button", { name: "Opnieuw proberen", exact: true });
  const reread = async () => {
    await tab("Bedrijfsdata").click();
    await page.getByRole("button", { name: "Status opnieuw lezen", exact: true }).first().click();
    await tab("Bevestiging").click();
  };
  const kept = async () => {
    await expect(block).toBeVisible(timeout);
    await expect(reason).toHaveValue("Proef", timeout);
    await expect(amount).toHaveValue("2889000000", timeout);
  };

  await part.getByRole("row", { name: /^resultaat_voor_belasting boekjaar 2025/ })
    .getByRole("button", { name: "Waarneming vastleggen", exact: true }).click();
  await block.getByLabel("Document", { exact: true }).selectOption(documentId);
  await block.getByLabel("Pagina", { exact: true }).fill("2");
  await amount.fill("2889000000");
  await block.getByLabel("Valuta", { exact: true }).fill("EUR");
  await reason.fill("Proef");

  failing = true;
  await reread();
  await expect(retry).toBeVisible(timeout);
  await kept();
  await retry.click();
  await expect(retry).toBeVisible(timeout);
  await kept();
  failing = false;
  await retry.click();
  await expect(alert).toHaveCount(0, timeout);
  await kept();

  // De behouden invoer gaat ongewijzigd naar de API.
  const posted = page.waitForRequest((request) => request.method() === "POST" && request.url().endsWith(`${path0}/observations`));
  await block.getByRole("button", { name: "Opslaan", exact: true }).click();
  expect((await posted).postDataJSON()).toMatchObject({
    document_id: documentId, position: 2, value: "2889000000", currency: "EUR", reason: "Proef",
  });
  await page.unrouteAll({ behavior: "ignoreErrors" });
}

const run = (id, status, accepted) => ({
  id, status, provider: "claude", started_at: now, finished_at: status === "bezig" ? null : now,
  reason: null, cli_version: null, model: null, accepted: status === "gereed" ? accepted : null,
  rejected: status === "gereed" ? 0 : null, rejections: [], items: [], redelivered_observation_ids: [],
});
const report = (securityId, id, year, figures) => ({
  id, security_id: securityId, filename: `jaarverslag-${year}.pdf`, media_type: "application/pdf",
  size_bytes: 1, sha256: year.repeat(16), added_at: `${year}-03-01T10:00:00Z`, source_type: "jaarverslag",
  source_description: null, withdrawn_at: null, origins: [], gevolgen: unused, figures,
  periods: [{ kind: "boekjaar", label: year, start: `${year}-01-01`, end: `${year}-12-31` }],
  extraction: { status: "gereed", extractor: "fixture", extractor_version: "1", item_count: 2,
    empty_count: 0, reason: null, started_at: now, finished_at: now, has_text: true,
    text_run_id: "a0000000-0000-4000-8000-000000000001" },
});

// 3. Herlezen na een release (spec 38): `aimm cijfers bijwerken` leest twee jaarverslagen na
// elkaar. Tussen beide meet de pagina geen enkele run op `bezig`; daarna start het tweede.
async function rereading(page) {
  const securityId = "77777777-7777-4777-8777-777777777777";
  const path0 = `/api/v1/securities/${securityId}`;
  const first = "88888888-8888-4888-8888-888888888881";
  const second = "88888888-8888-4888-8888-888888888882";
  // Per fase de lijst: eerste bezig, beide gereed (tussenmeting), tweede bezig, beide gereed.
  const phases = [
    [report(securityId, first, "2024", run("a2", "bezig")), report(securityId, second, "2025", run("b1", "gereed", 1))],
    [report(securityId, first, "2024", run("a2", "gereed", 2)), report(securityId, second, "2025", run("b1", "gereed", 1))],
    [report(securityId, first, "2024", run("a2", "gereed", 2)), report(securityId, second, "2025", run("b2", "bezig"))],
    [report(securityId, first, "2024", run("a2", "gereed", 2)), report(securityId, second, "2025", run("b2", "gereed", 4))],
  ];
  let phase = 0;
  let busyCalls = 0;
  const search = { id: "99999999-9999-4999-8999-999999999999", status: "gereed", provider: "claude",
    started_at: now, finished_at: now, reason: null, cli_version: null, model: null, periods: [], candidates: [] };
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === `${path0}/activiteit`) return route.fulfill({ json: idleActivity });
    if (path === path0) return route.fulfill({ json: security(securityId, "Herleestest") });
    if (path === `${path0}/documents` && phase === 2 && ++busyCalls === 2) {
      // De verversing na de stille meting die het tweede verslag op `bezig` zag: één 503.
      return route.fulfill({ status: 503, json: { detail: "Database niet beschikbaar" } });
    }
    if (path === `${path0}/documents`) return route.fulfill({ json: phases[phase] });
    if (path === `${path0}/report-searches/latest`) return route.fulfill({ json: search });
    if (path === `${path0}/report-searches/actualiteit`) {
      return route.fulfill({ json: { status: "onbekend", reason: "geen periodedekking", period: null, missing: [] } });
    }
    if (path === `${path0}/notes` || path === `${path0}/report-searches/open-periods`) return route.fulfill({ json: [] });
    if (path === `${path0}/company-data`) return route.fulfill({ json: { datasets: [], snapshot_refresh: [], import_available: false } });
    if (path.endsWith("/marktimports")) return route.fulfill({ json: { begrippen: 0, feiten: 0, verouderd: false, taak: null } });
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });

  await page.goto(`${base}/aandelen/${securityId}#documenten`);
  const part = page.getByRole("region", { name: "Documenten", exact: true });
  const slow = { timeout: 20_000 };
  await expect(part.getByTitle("Jaarverslag 2024: wordt gelezen", { exact: true })).toBeVisible(timeout);
  phase = 1;
  await expect(part.getByText("3 waarnemingen in Bevestiging")).toBeVisible(timeout);
  await expect(part.getByTitle(/: wordt gelezen$/)).toHaveCount(0, timeout);
  phase = 2;
  await expect(part.getByTitle("Jaarverslag 2025: wordt gelezen", { exact: true })).toBeVisible(slow);
  expect(busyCalls).toBeGreaterThanOrEqual(3);  // stille meting, de 503 en de nieuwe poging
  phase = 3;
  await expect(part.getByText("6 waarnemingen in Bevestiging")).toBeVisible(timeout);
  await page.unrouteAll({ behavior: "ignoreErrors" });
}

// 5. Opnieuw uitlezen vanuit de open lezer (documentketen 2a): tijdens de poging en na een
// mislukte poging blijft de bewaarde tekst staan; na een geslaagde ronde met één passage extra
// vooraan toont de lezer op dezelfde positie de nieuwe tekst.
async function rereadText(page) {
  const securityId = "abababab-abab-4bab-8bab-abababababab";
  const documentId = "cdcdcdcd-cdcd-4dcd-8dcd-cdcdcdcdcdcd";
  const path0 = `/api/v1/securities/${securityId}`;
  const runs = { oud: "a0000000-0000-4000-8000-0000000000a1", nieuw: "a0000000-0000-4000-8000-0000000000a2" };
  const extraction = (status, text, count) => ({
    status, extractor: "fixture", extractor_version: "1", item_count: count, empty_count: 0,
    reason: status === "mislukt" ? "proef" : null, started_at: now, finished_at: status === "bezig" ? null : now,
    has_text: true, text_run_id: runs[text],
  });
  let state = extraction("gereed", "oud", 2);
  let next = [];
  const report = () => ({
    id: documentId, security_id: securityId, filename: "tekst.txt", media_type: "text/plain",
    size_bytes: 1, sha256: "c".repeat(64), added_at: now, source_type: "presentatie",
    source_description: null, withdrawn_at: null, origins: [], gevolgen: unused, figures: null,
    periods: [], extraction: state,
  });
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const method = route.request().method();
    if (path === `${path0}/activiteit`) return route.fulfill({ json: idleActivity });
    if (path === path0) return route.fulfill({ json: security(securityId, "Lezertest") });
    if (path === `${path0}/documents/${documentId}/extraction` && method === "POST") {
      state = next.shift();
      return route.fulfill({ status: 202, json: state });
    }
    if (path === `${path0}/documents`) {
      // Na de poll die de poging op `bezig` zag, volgt haar uitkomst.
      const shown = report();
      if (state.status === "bezig" && next.length) state = next.shift();
      return route.fulfill({ json: [shown] });
    }
    const passage = path.match(new RegExp(`^${path0}/documents/${documentId}/passages/(\\d+)$`));
    if (passage) {
      const position = Number(passage[1]);
      const text = state.text_run_id === runs.nieuw ? `NIEUW passage ${position}` : `OUD passage ${position}`;
      return route.fulfill({ json: { document_id: documentId, position, text } });
    }
    if (path === `${path0}/report-searches/latest`) return route.fulfill({ json: {
      id: "efefefef-efef-4fef-8fef-efefefefefef", status: "gereed", provider: "claude", started_at: now,
      finished_at: now, reason: null, cli_version: null, model: null, periods: [], candidates: [] } });
    if (path === `${path0}/report-searches/actualiteit`) {
      return route.fulfill({ json: { status: "onbekend", reason: "geen periodedekking", period: null, missing: [] } });
    }
    if (path === `${path0}/notes` || path === `${path0}/report-searches/open-periods`) return route.fulfill({ json: [] });
    if (path === `${path0}/company-data`) return route.fulfill({ json: { datasets: [], snapshot_refresh: [], import_available: false } });
    if (path.endsWith("/marktimports")) return route.fulfill({ json: { begrippen: 0, feiten: 0, verouderd: false, taak: null } });
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });

  await page.goto(`${base}/aandelen/${securityId}?document=${documentId}&positie=2#documenten`);
  const reader = page.getByRole("region", { name: "Tekst van tekst.txt", exact: true });
  const slow = { timeout: 20_000 };
  await expect(reader).toContainText("OUD passage 2", timeout);
  const reread = page.getByRole("button", { name: "Opnieuw uitlezen", exact: true }).first();

  // Een mislukte poging: tijdens en na de poging blijft de bewaarde tekst leesbaar.
  next = [extraction("bezig", "oud", 2), extraction("mislukt", "oud", 2)];
  await reread.click();
  await expect(reader).toContainText("OUD passage 2", timeout);
  await expect(page.getByText("Uitlezen mislukt: proef").first()).toBeVisible(slow);
  await expect(reader).toContainText("OUD passage 2", timeout);

  // Een geslaagde ronde met één passage extra: de open lezer laadt de nieuwe tekst.
  next = [extraction("bezig", "oud", 2), extraction("gereed", "nieuw", 3)];
  await reread.click();
  await expect(reader).toContainText("NIEUW passage 2", slow);
  await page.unrouteAll({ behavior: "ignoreErrors" });
}

// 4. Nieuw aandeel: handmatige invoer houdt een zoekfout (502) uit; daarna verstuurt Aandeel
// aanmaken alleen de gekozen, niet-primaire notering uit een beurszoekopdracht en bij een
// US-notering de opgehaalde MIC.
async function listingChoice(page) {
  const securityId = "33333333-3333-4333-8333-333333333333";
  const today = new Date().toISOString().slice(0, 10);
  const listing = (symbol, exchange_code, exchange_name, mic, primary, close) => ({
    symbol, exchange_code, exchange_name, mic, currency: "EUR", quote_unit: "1", provider: "eodhd",
    provider_code: `${symbol}.${exchange_code}`, primary, previous_close: close,
    previous_close_date: "2026-12-04", close_currency: "EUR",
  });
  // Synthetisch, met geldige ISIN-controlecijfers.
  const matches = [
    { isin: "NL0000000016", name: "Voorbeeld Holding NV", listings: [
      listing("VBH", "AS", "Euronext Amsterdam", "XAMS", true, "1235.0"),
      // Eigen ticker en valuta, zodat de aanvraag aantoonbaar de gekozen notering volgt.
      { ...listing("VBF", "F", "Frankfurt", "XFRA", false, "1205.4"), currency: "USD", close_currency: "USD" },
    ] },
    { isin: "US0000000002", name: "Voorbeeld Holding NV ADR", listings: [
      { ...listing("VBHY", "US", "Verenigde Staten", null, true, null), currency: "USD", close_currency: "USD" },
    ] },
  ];
  const asml = { isin: "NL0010273215", name: "ASML Holding N.V.", listings: [
    listing("ASML", "AS", "Euronext Amsterdam", "XAMS", true, null),
  ] };
  const microsoft = { isin: "US5949181045", name: "Microsoft Corporation", listings: [
    { ...listing("MSFT", "US", "Verenigde Staten", "XNAS", true, null), currency: "USD", close_currency: "USD" },
  ] };
  const exchanges = matches[0].listings.map(({ exchange_code, exchange_name }) =>
    ({ code: exchange_code, name: exchange_name }));
  const firstExchangeResponse = Promise.withResolvers();
  const retryExchangeResponse = Promise.withResolvers();
  let exchangeListAttempts = 0;
  const searches = [];
  let unlocks = 0;
  const saves = [];
  const establishments = [];
  const imports = [];
  const asmlId = "55555555-5555-4555-8555-555555555555";
  const microsoftId = "66666666-6666-4666-8666-666666666666";
  const overlapDossiers = new Map();
  const asmlImports = [];
  const microsoftImports = [];
  const releaseAsml = Promise.withResolvers();
  let asmlImporting = false;
  const microsoftConflicts = [];
  const datasets = ["eod", "div", "splits", "fundamentals"];
  const lei = "724500Y6DUVHQD6OXN27";
  const company = "Voorbeeld Holding NV";
  // Stap 1 kan starten terwijl Bevestiging nog laadt.
  const firstEstablishment = Promise.withResolvers();
  const releaseIdentity = Promise.withResolvers();
  const releaseWithoutEsef = Promise.withResolvers();
  const releaseFirstImport = Promise.withResolvers();
  const releaseDividend = Promise.withResolvers();
  const releaseDividendSummary = Promise.withResolvers();
  const releaseFundamentals = Promise.withResolvers();
  const releaseMarketRetry = Promise.withResolvers();
  const releaseEsef = Promise.withResolvers();
  const releaseMarket = Promise.withResolvers();
  const setupPosts = [];
  let marketReady = false;
  let reportSearch = null;
  let readingReport = false;
  let quarterOnly = false;
  const prior = { kind: "boekjaar", label: "2024", start: "2024-01-01", end: "2024-12-31" };
  const quarter = { kind: "kwartaal", label: "2026-Q3", start: "2026-07-01", end: "2026-09-27" };
  let setupSnapshot = null;
  const releaseCoverageRead = Promise.withResolvers();
  const releaseCoverageRetry = Promise.withResolvers();
  const releaseManualPrice = Promise.withResolvers();
  const published = new Set();
  const period = { kind: "boekjaar", label: "2025", start: "2025-01-01", end: "2025-12-31" };
  const splitError = "Splitsingen tijdelijk niet beschikbaar.";
  let splitFailed = false;
  let retryMarketSummary = false;
  let coverageUnavailable = true;
  let microsoftDividendExpired = false;
  let closeRetry = null;
  let bankRetry = null;
  let unreadableYear = false;
  let microsoftSplitFailed = false;
  let microsoftSnapshot = null;
  const firstAnalysisStarts = [];
  // De eerste analyse van Microsoft vanuit Overzicht: null, "bezig" of "gereed".
  let microsoftFirst = null;
  const microsoftRun = "abababab-abab-4bab-8bab-abababababab";
  const firstOrder = (id, state) => ({ effect_id: id, snapshot_id: microsoftSnapshot?.id ?? id,
    id: "cdcdcdcd-cdcd-4dcd-8dcd-cdcdcdcdcdcd", gestart: now, status: state, reden: null, provider: "test",
    cli_versie: null, model: null, run_id: state === "gereed" ? microsoftRun : null, horizon: 5 });
  const usableValue = (waarde) => ({ status: "bruikbaar", waarde, redenen: [] });
  const firstSummary = () => ({ id: microsoftRun, nummer: 1, tijdstip: now, snapshot_id: microsoftSnapshot?.id,
    snapshot_peildatum: today, snapshot_vastgelegd: now, rekenversie: 24, modelzone: usableValue("AANHOUDEN"),
    koersdatum: today, p0: "1205.4", valuta: "USD", q: "0.10", houdgrens: "0.05", verkoopmethode: "economisch",
    koopgrens: usableValue("1000"), irr: usableValue("0.08"), q_bij_p0: "q niet gehaald", ouder_nummer: null,
    gewijzigde_aannames: [], uitkomst: null, keuze: null });
  let dossier = security(securityId, company);
  let choiceRound = 0;
  const notice = "Meer dan één kandidaat heeft beide controles; kies zelf.";
  const status = (dataset, id) => {
    const supplement = id === securityId && choiceRound === 0 && dataset === "splits" && splitFailed;
    const stored = supplement || (id === microsoftId && microsoftDividendExpired);
    const failed = supplement ? !published.has("splits") : stored &&
      ((dataset === "splits" && microsoftSplitFailed) || (dataset === "eod" && closeRetry === "failed") ||
        (dataset === "fundamentals" && bankRetry === "failed"));
    const expired = stored && (dataset === "div" || (dataset === "eod" && closeRetry === "stale"));
    const record = stored ? {
      id: `${id}-${dataset}`, provider: "eodhd", listing_id: id, provider_code: "MSFT.US",
      dataset, endpoint: dataset, endpoint_version: null, parameters: {}, period_from: null, period_to: null,
      fetched_at: now, http_status: failed ? 503 : 200, request_count: 1, outcome: failed ? "failed" : "published",
      error: failed ? dataset === "eod" ? "Koers niet opgehaald" : dataset === "fundamentals" ? "Fundamentals niet opgehaald" : splitError : null, delivery_id: null, content_hash: null, fact_count: 0,
      normalization_version: 1,
    } : null;
    return {
      listing_id: id, dataset, freshness: !record || failed ? "missing" : expired ? "stale" : "current",
      current_until: !record || failed ? null : expired ? now : today,
      last_success: failed ? null : record, last_failure: failed ? record : null, stored_from: null, stored_until: null,
    };
  };
  await page.context().route("**/api/v1/**", async (route) => {
    const request = route.request();
    const { pathname: path, searchParams } = new URL(request.url());
    const method = request.method();
    if (path === "/api/v1/auth/unlock" && method === "POST") {
      unlocks++;
      return route.fulfill({ status: 204 });
    }
    if (!unlocks) return route.fulfill({ status: 401, json: { detail: "Niet ontgrendeld" } });
    if (path === "/api/v1/securities" && method === "GET") return route.fulfill({ json: [] });
    if (path === "/api/v1/securities/search/exchanges") {
      exchangeListAttempts++;
      if (exchangeListAttempts === 1) {
        await firstExchangeResponse.promise;
        return route.fulfill({ status: 503, json: { detail: "Beurzenlijst tijdelijk onbereikbaar." } });
      }
      if (exchangeListAttempts === 2) await retryExchangeResponse.promise;
      return route.fulfill({ json: { exchanges } });
    }
    if (path === "/api/v1/securities/search") {
      const q = searchParams.get("q");
      const exchange = searchParams.get("exchange");
      searches.push({ q, exchange });
      if (q === "Geen sleutel") return route.fulfill({ status: 503, headers: { "X-Request-ID": "fixture" },
        json: { detail: "Zoeken is niet ingesteld: er is geen leverancierssleutel." } });
      if (q === "Zoekfout") return route.fulfill({ status: 502, headers: { "X-Request-ID": "fixture" },
        json: { detail: "De leverancier gaf geen bruikbaar antwoord." } });
      const found = q === "ASML" ? [asml] : q === "Microsoft" ? [microsoft] : matches;
      const filtered = exchange ? found.map((match) => ({
        ...match, listings: match.listings.filter((item) => item.exchange_code === exchange),
      })).filter((match) => match.listings.length) : found;
      return route.fulfill({ json: { matches: filtered } });
    }
    if (path === "/api/v1/securities/search/mic" && method === "GET") {
      saves.push(searchParams.get("code"));
      return route.fulfill({ json: { mic: "XNAS" } });
    }
    if (path === "/api/v1/securities" && method === "POST") {
      const body = request.postDataJSON();
      const listing = body.listings[0];
      const id = body.isin === asml.isin ? asmlId : body.isin === microsoft.isin ? microsoftId : securityId;
      const created = { ...security(id, body.name), ...body, symbol: listing.symbol,
        exchange: listing.exchange, currency: listing.currency, without_esef_on: null,
        is_fictitious: false, esef_applicable: body.isin !== matches[1].isin && body.isin !== microsoft.isin,
        listings: [{ ...listing, id,
          provider_identifiers: listing.provider_identifiers.map((item) => ({ ...item, id })) }] };
      if (id !== securityId) {
        overlapDossiers.set(id, created);
        return route.fulfill({ status: 201, json: created });
      }
      saves.push(listing.exchange);
      imports.length = 0;
      dossier = created;
      return route.fulfill({ status: 201, json: dossier });
    }
    if (path === "/api/v1/beslisprofiel") return route.fulfill({ json: {
      q: "0.10", houdgrens: "0.05", verliesbudget: "0.02", concentratiegrens: "0.10",
    } });
    const id = path.split("/")[4];
    const path0 = `/api/v1/securities/${id}`;
    const current = id === securityId ? dossier : overlapDossiers.get(id);
    if (!current) return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
    const ownImports = id === asmlId ? asmlImports : id === microsoftId ? microsoftImports : imports;
    const firstImport = id === securityId && current.isin === matches[0].isin && choiceRound === 0;
    const shares = quarterOnly && id === microsoftId;
    const search = reportSearch?.id === id && (firstImport || shares) ? reportSearch : null;
    if (path === `${path0}/activiteit`) {
      const failed = (firstImport && splitFailed && !published.has("splits")) || (id === microsoftId && microsoftSnapshot !== null);
      return route.fulfill({ json: { ...idleActivity, taken: [{
        soort: "Bedrijfsdata importeren", status: failed ? "mislukt" : ownImports.length > 0 ? "klaar" : "nog niet gestart",
        gestart: ownImports.length > 0 ? now : null, geeindigd: null, reden: failed ? splitError : null, datasets: [],
      }] } });
    }
    if (path === path0) return route.fulfill({ json: current });
    if (path === `${path0}/reporting-identity/establish` && method === "POST") {
      establishments.push(current.isin);
      firstEstablishment.resolve();
      const esef = current.esef_applicable;
      if (esef && id === securityId && choiceRound === 1) {
        choiceRound++;
        return route.fulfill({ status: 503, headers: { "X-Request-ID": "fixture" },
          json: { detail: "De rapportagebron is niet bereikbaar." } });
      }
      if (esef && id === securityId && choiceRound === 2) {
        return route.fulfill({ json: { status: "choice", search: {
          candidates: [lei, "5493001KJTIIGC8Y1R12"].map((code, index) => ({
            identifier: { provider: "esef", code }, legal_name: index === 0 ? company : "Voorbeeld II NV",
            country: "NL", status: "ACTIVE/ISSUED", active: true, isin_linked: true, has_reports: true,
          })),
          preselected: null, notices: [notice], preselected_listing_id: securityId,
          listings: [{ listing_id: id, symbol: current.symbol, exchange: current.exchange, existing_code: null }],
        } } });
      }
      if (firstImport) await releaseIdentity.promise;
      if (id === securityId && !esef) await releaseWithoutEsef.promise;
      if (esef) current.listings[0].provider_identifiers.push({
        id: "44444444-4444-4444-8444-444444444444", provider: "esef", code: lei, legal_name: current.company_name,
        valid_from: today, valid_until: null,
      });
      else current.without_esef_on = today;
      return route.fulfill({ json: { status: esef ? "confirmed" : "without_esef", security: current } });
    }
    if (path === `${path0}/reporting-identity/without-esef` && method === "POST") {
      current.without_esef_on = today;
      return route.fulfill({ json: current });
    }
    if (path === `${path0}/company-data`) {
      const snapshot_refresh = id !== microsoftId ? [] : bankRetry === "failed" ? ["fundamentals"]
        : closeRetry === "failed" || closeRetry === "stale" ? ["eod"] : [];
      return route.fulfill({ json: { datasets: datasets.map((part) => status(part, id)), snapshot_refresh, import_available: true } });
    }
    if (path === `${path0}/overzicht`) {
      if (firstImport && published.has("fundamentals") && !published.has("esef")) {
        if (!retryMarketSummary) {
          return route.fulfill({ status: 503, headers: { "X-Request-ID": "fixture" }, json: { detail: "Overzicht tijdelijk niet beschikbaar." } });
        }
        await releaseMarketRetry.promise;
      }
      const close = firstImport && published.has("eod") ? "1205.4" : null;
      const partial = close && !published.has("splits");
      const history = [{ datum: "2026-12-08", koers: "1180" }, { datum: "2026-12-09", koers: "1190" }];
      if (close && !partial) history.push({ datum: "2026-12-10", koers: close });
      const change = { van: history[0].datum, ...(!partial && usableValue("0.0215")) };
      // Het snapshot van Microsoft draagt geen actuele waardering (geen slotkoers van de eigen
      // notering): Overzicht levert dan geen snapshot, de eerste analyse wel (zoals Analyse).
      return route.fulfill({ json: {
        slot: close && { notering_id: id, datum: "2026-12-10", koers: close, valuta: "USD" },
        koersen: close ? history : [], breuken: [],
        koersen_reden: partial ? "Splitsingen bijwerken mislukt." : null,
        koersverandering: close ? { 1: change, 5: change } : {},
        snapshot: null, jaren: [], cyclus: null, gemiddelden: null, waardering: null, waarderingsbasis: null, analyses: [],
      } });
    }
    if (firstImport && path === `${path0}/snapshots`) {
      if (method === "POST") {
        setupPosts.push(["snapshot", request.postDataJSON()]);
        setupSnapshot = { id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", reference_date: today, catalog_version: 1,
          outcome: "onvolledig", deviations: 1, recorded_at: now, values: [], completeness: [], source_rule: null };
        return route.fulfill({ status: 201, json: setupSnapshot });
      }
      return route.fulfill({ json: setupSnapshot ? [setupSnapshot] : [] });
    }
    if (firstImport && path === `${path0}/snapshots/${setupSnapshot?.id}`) return route.fulfill({ json: setupSnapshot });
    if (firstImport && path === `${path0}/eerste-analyse`) {
      if (method === "POST") {
        setupPosts.push(["analyse", request.postDataJSON()]);
        return route.fulfill({ status: 503, json: { detail: "Analyse tijdelijk niet beschikbaar." } });
      }
      return route.fulfill({ json: { snapshot_id: setupSnapshot?.id ?? null, peildatum: today, opdracht: null } });
    }
    if (path === `${path0}/eerste-analyse` && method === "GET") {
      const order = id === microsoftId && microsoftFirst ? firstOrder(id, microsoftFirst) : null;
      return route.fulfill({ json: { snapshot_id: id === microsoftId ? microsoftSnapshot?.id ?? null : null, peildatum: today,
        opdracht: order, opdracht_peildatum: order ? today : null, stappen: [], verwacht: null } });
    }
    if (path === `${path0}/eerste-analyse`) {
      firstAnalysisStarts.push(id);
      microsoftFirst = "bezig";
      return route.fulfill({ status: 202, json: { ...firstOrder(id, "bezig"), peildatum: today } });
    }
    if (id === microsoftId && microsoftFirst === "gereed" && path === `${path0}/analyses`) {
      return route.fulfill({ json: [firstSummary()] });
    }
    if (id === microsoftId && microsoftFirst === "gereed" && path === `${path0}/analyses/${microsoftRun}`) {
      const summary = firstSummary();
      return route.fulfill({ json: { samenvatting: summary, h: 5, n: 5, eigenvermogenskosten: "0.09", omgekeerde_toets: {},
        multiples: {}, houdgrens: usableValue("0.05"), houdprijs: usableValue("1300"), modelzone: summary.modelzone,
        zonevergelijking: null, scenarios: [], invoerverschillen: [], effect: [], aanbevelingen: [], beslissingen: [],
        stress: {}, gevoeligheden: [], beslissende_lacunes: [], volgmoment: null, opgeslagen_koopgrens: summary.koopgrens,
        aannames: null } });
    }
    if (path === `${path0}/confirmation`) {
      await firstEstablishment.promise;
      const esef = current.listings[0].provider_identifiers.some((item) => item.provider === "esef");
      if (firstImport && esef) await releaseFirstImport.promise;
      const fundamentals = firstImport && published.has("fundamentals");
      const esefImported = firstImport && published.has("esef");
      if (esefImported) {
        await releaseCoverageRead.promise;
        if (coverageUnavailable) {
          return route.fulfill({ status: 503, headers: { "X-Request-ID": "fixture" }, json: { detail: "Bevestiging tijdelijk niet beschikbaar." } });
        }
        await releaseCoverageRetry.promise;
      }
      const wait = !search ? "niet_gezocht" : readingReport ? "lezen" : "geen_waarde";
      const reason = readingReport ? shares ? "extractie bezig" : "cijfers worden gelezen" : null;
      const needsShares = shares && (!search || readingReport);
      const concepts = esefImported ? ["netto_omzet", "bedrijfsresultaat_ifrs", "resultaat_voor_belasting"]
        : ["netto_omzet", "bedrijfsresultaat_ifrs"];
      const rows = fundamentals ? concepts.map((concept, index) => ({
        concept, required: true, unit: "bedrag", period, on_date: null, period_label: period.label,
        status: index === 1 ? "ontbrekend" : "één bron", reason: null,
        values: index === 1 ? [] : [{ source: index === 0 ? "eodhd" : "esef", value: index === 0 ? "12500000" : "5200000",
          unit: "bedrag", currency: "USD", origin: index === 0 ? "fundamentals" : "1", source_path: concept,
          disputed: null, observation: null }],
        withdrawn: [], notice: null, checks: [], usable: index !== 1, attention: index === 1 ? "Leg een waarneming vast." : null,
        derived_value: null, derived_currency: null,
        wait: index === 1 ? { kind: search ? "ontbreekt" : "niet_gezocht", label: period.label, document_id: null,
          source_type: null, document_label: null, position: null, reason: null, read_at: null, candidate: null } : null,
      })) : [];
      return route.fulfill({ json: { calendar: fundamentals ? [{ ...period, source: "eodhd" }] : [],
        model_scope_reason: (id === securityId && !current.esef_applicable) || (id === microsoftId && bankRetry === "published") ? "Bank" : null,
        latest_quarter: "2026-09-30", quarter_source: "EODHD", stale: null,
        missing_required: fundamentals ? ["bedrijfsresultaat_ifrs"] : needsShares ? ["aandelen_uitstaand"] : [],
        document_gaps: fundamentals ? [
          { concept: "bedrijfsresultaat_ifrs", ...period, wait: rows[1].wait.kind, reason: null },
          { concept: "bedrijfsresultaat_ifrs", ...prior, wait, reason },
        ] : needsShares ? [
          ...(unreadableYear ? [{ concept: "bedrijfsresultaat_ifrs", ...period,
            wait: "lezen", reason: "cijfers lezen mislukt: time-out" }] : []),
          { concept: "aandelen_uitstaand", ...quarter, wait, reason },
        ] : [],
        market: id === microsoftId && closeRetry ? [
          { concept: "risicovrije_rente", value: closeRetry === "failed" ? "0.04" : closeRetry === "stale" ? "0.03" : "0.035",
            on_date: closeRetry === "failed" ? "2026-11-29" : closeRetry === "stale" ? "2026-11-26" : "2026-11-27", source: "ECB", warning: null },
        ] : firstImport && marketReady ? [
          { concept: "risicovrije_rente", value: "0.035014", on_date: "2025-11-19", source: "ECB",
            warning: "Waarneming van 19-11-2025 verouderd. Grens 9 maanden." },
          { concept: "erp", value: "0.0463", on_date: "2026-11-01", source: "Damodaran", warning: null },
          { concept: "ongeleverde_sectorbeta", value: "0.87", on_date: "2026-01-09", source: "Sectoren", warning: null },
        ] : [],
        missing_sources: esef ? [] : ["esef"], gaps: [], source_rule: "esef-leidend-1", checks: [], rows } });
    }
    if (path === `${path0}/reports`) {
      return route.fulfill({ json: { imports: [], attempts: [], financials: [], current_until: {} } });
    }
    if (method === "POST" && path.startsWith(`${path0}/imports/`)) {
      const part = path.split("/").at(-1);
      if (id === microsoftId && asmlImporting) {
        microsoftConflicts.push(path);
        return route.fulfill({ status: 409, json: { detail: "Er loopt al een import" } });
      }
      ownImports.push(part);
      if (id === microsoftId && part === "fundamentals" && bankRetry) bankRetry = "published";
      if (id === microsoftId && part === "eod" && closeRetry) closeRetry = "published";
      if (id === securityId && choiceRound === 1 && part === "eod") await releaseManualPrice.promise;
      if (firstImport && part === "eod") await releaseFirstImport.promise;
      if (firstImport && part === "div") await releaseDividend.promise;
      if (firstImport && part === "fundamentals") await releaseFundamentals.promise;
      if (firstImport && part === "esef") await releaseEsef.promise;
      if (firstImport && part === "eod") splitFailed = true;
      if (firstImport) published.add(part);
      if (id === asmlId && part === "esef") {
        asmlImporting = true;
        await releaseAsml.promise;
        asmlImporting = false;
      }
      if (part === "sec") return route.fulfill({ json: id === asmlId
        ? { status: status(part, id), message: "geen 10-K" }
        : { status: null, message: "geen CIK" } });
      if (part === "esef") return route.fulfill({ json: { message: null, outcomes: [{
        report: { source_id: "1", period_end: today, registered_at: now, location: "https://example.test/1",
          data_location: null, error_count: null },
        record: null, error: null,
      }] } });
      return route.fulfill({ json: status(part, id) });
    }
    const marketTask = { id, effect_id: id, gestart: now, peildatum: today,
      status: firstImport && !marketReady ? "bezig" : "actueel", reden: null };
    if (firstImport && path === `${path0}/marktimports/${id}`) {
      await releaseMarket.promise;
      marketReady = true;
      return route.fulfill({ json: { ...marketTask, status: "geslaagd" } });
    }
    if (path === `${path0}/marktimports`) {
      if (method === "POST") {
        ownImports.push("markt");
        return route.fulfill({ json: marketTask });
      }
      const count = ownImports.includes("markt") ? 4 : 0;
      const task = id === microsoftId && microsoftSplitFailed
        ? { ...marketTask, status: "mislukt", reden: "AI-login ontbreekt" } : marketTask;
      return route.fulfill({ json: { begrippen: count, feiten: count, verouderd: false, taak: count ? task : null } });
    }
    if ((firstImport || shares) && method === "POST" && path === `${path0}/report-searches`) {
      readingReport = true;
      reportSearch = { id, started_at: now, finished_at: now, status: "gereed", provider: "codex",
        reason: null, cli_version: null, model: null, periods: shares ? [quarter] : [period, prior], candidates: [] };
      return route.fulfill({ json: reportSearch });
    }
    if (path === `${path0}/report-searches/open-periods` && firstImport) {
      return route.fulfill({ json: [{ ...period, candidate: null }] });
    }
    if (path === `${path0}/report-searches/latest`) return route.fulfill({ json: search });
    const failedReports = shares && unreadableYear
      ? [report(id, securityId, "2025", { ...run(securityId, "mislukt"), reason: "time-out" })] : [];
    if (path === `${path0}/documents` && failedReports.length && !search) {
      return route.fulfill({ json: failedReports });
    }
    if (path === `${path0}/documents` && search) {
      const figures = run(id, readingReport ? "bezig" : "gereed", shares ? 1 : 0);
      const found = report(id, id, "2024", figures);
      if (shares) {
        found.periods = [quarter];
        found.source_type = "kwartaalbericht";
        if (readingReport) {
          found.figures = null;
          found.extraction = { ...found.extraction, status: "bezig", finished_at: null, has_text: false, text_run_id: null };
        }
      }
      return route.fulfill({ json: [...failedReports, found] });
    }
    if (path === `${path0}/documents` && id === microsoftId && microsoftSplitFailed) {
      return route.fulfill({ status: 503, headers: { "X-Request-ID": "fixture" }, json: { detail: "Documenten tijdelijk niet beschikbaar." } });
    }
    if (path === `${path0}/snapshots` && id === microsoftId && microsoftSnapshot) {
      return route.fulfill({ json: [microsoftSnapshot] });
    }
    if (path === `${path0}/snapshots/${microsoftSnapshot?.id}` && id === microsoftId) {
      return route.fulfill({ json: microsoftSnapshot });
    }
    if (["notes", "documents", "report-searches/open-periods", "snapshots", "analyses"].some((part) => path === `${path0}/${part}`)) {
      return route.fulfill({ json: [] });
    }
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });

  await page.goto(`${base}/aandelen/nieuw`);
  const main = page.getByRole("main");
  // De toegangscontrole krijgt 401; ontgrendelen gaat naar de nagebootste API.
  await main.getByLabel("API-sleutel").fill("fixture-sleutel");
  await main.getByRole("button", { name: "Ontgrendelen" }).click();
  await expect(main.getByRole("heading", { name: "Ontgrendelen" })).toHaveCount(0, timeout);
  expect(unlocks).toBe(1);
  const query = main.getByLabel("Zoek op naam, ticker of ISIN");
  const search = main.getByRole("button", { name: "Zoeken" });
  const alert = main.getByRole("alert");
  const exchange = main.getByRole("combobox", { name: "Beurs", exact: true });
  const exchangeLoading = main.getByRole("status").filter({ hasText: "Beurzenlijst laden…" });
  const exchangeFailure = alert.filter({ hasText: "De beurzenlijst kon niet worden geladen." });
  try {
    await expect(exchangeLoading).toBeVisible(timeout);
    await expect(exchange).toHaveValue("");
    await expect(search).toBeEnabled();
  } finally {
    firstExchangeResponse.resolve();
  }
  await expect(exchangeFailure).toBeVisible(timeout);
  await expect(exchangeLoading).toBeHidden();
  await expect(exchange).toHaveValue("");
  await query.fill("ASML");
  await search.click();
  await expect(main.getByRole("radio", { name: /ASML, Euronext Amsterdam/ })).toBeVisible(timeout);
  expect(searches).toEqual([{ q: "ASML", exchange: null }]);
  await exchangeFailure.getByRole("button", { name: "Opnieuw proberen" }).click();
  try {
    await expect(exchangeLoading).toBeVisible(timeout);
    await expect(exchange).toHaveValue("");
    await query.fill("Microsoft");
    await search.click();
    await expect(main.getByRole("radio", { name: /MSFT, Verenigde Staten/ })).toBeVisible(timeout);
    expect(searches.at(-1)).toEqual({ q: "Microsoft", exchange: null });
  } finally {
    retryExchangeResponse.resolve();
  }
  await expect(exchange.locator("option")).toHaveText(["Alle beurzen", ...exchanges.map(({ name }) => name)], timeout);
  await expect(exchangeLoading).toBeHidden();
  await expect(exchangeFailure).toHaveCount(0, timeout);

  await query.fill("Geen sleutel");
  await search.click();
  await expect(alert).toContainText("Zoeken is niet ingesteld: er is geen leverancierssleutel.", timeout);
  await expect(alert).toContainText("Gegevens zelf invullen");
  await expect(main.getByRole("heading", { name: "Gegevens", exact: true })).toBeHidden();
  await query.fill("Zoekfout");
  await search.click();
  await expect(alert).toContainText("De leverancier gaf geen bruikbaar antwoord.", timeout);
  await expect(alert).toContainText("Gegevens zelf invullen");
  await expect(main.getByRole("heading", { name: "Gegevens", exact: true })).toBeHidden();

  await query.fill("ASML");
  await search.click();
  await main.getByRole("radio", { name: /ASML, Euronext Amsterdam/ }).check();
  await query.fill("Microsoft");
  await search.click();
  const microsoftRow = main.getByRole("radio", { name: /MSFT, Verenigde Staten/ });
  await expect(microsoftRow).toBeVisible(timeout);
  await expect(microsoftRow).not.toBeChecked();
  await main.getByRole("button", { name: "Aandeel aanmaken" }).click();
  await expect(alert).toHaveText("Kies eerst een notering.", timeout);
  expect(saves).toEqual([]);
  await expect(page).toHaveURL(`${base}/aandelen/nieuw`);

  // Handmatige invoer blijft staan als een volgende zoekopdracht mislukt.
  await main.getByRole("button", { name: "Gegevens zelf invullen" }).click();
  await main.getByLabel("Onderneming", { exact: true }).fill("Handmatig BV");
  await main.getByLabel("Ticker", { exact: true }).fill("HAND");
  await query.fill("Zoekfout");
  await search.click();
  await expect(alert.first()).toContainText("De leverancier gaf geen bruikbaar antwoord.", timeout);
  await expect(alert.first()).toContainText("Vul het formulier hieronder handmatig in.");
  await expect(main.getByLabel("Onderneming", { exact: true })).toHaveValue("Handmatig BV");
  await expect(main.getByLabel("Ticker", { exact: true })).toHaveValue("HAND");

  // De aanmaakaanvraag bevat alleen de gekozen notering met haar EODHD-code.
  await query.fill("Voorbeeld");
  await search.click();
  await main.getByRole("button", { name: "1 andere notering tonen" }).click();
  await expect(main.getByRole("radio", { name: "VBF, Frankfurt, USD (Voorbeeld Holding NV)" })).toBeVisible();
  await exchange.selectOption("F");
  const searchCount = searches.length;
  await search.click();
  const filteredResults = main.getByRole("group", { name: /^1 onderneming gevonden op Frankfurt\./ });
  await expect(filteredResults).toBeVisible(timeout);
  expect(searches.slice(searchCount)).toEqual([{ q: "Voorbeeld", exchange: "F" }]);
  await expect(filteredResults.getByRole("radio")).toHaveCount(1);
  await expect(filteredResults.getByText("Op deze beurs geen primaire notering. Andere beurzen: kies Alle beurzen.")).toBeVisible();
  await exchange.selectOption("");
  await expect(filteredResults).toBeVisible();
  await exchange.selectOption("F");
  await main.getByRole("radio", { name: "VBF, Frankfurt, USD (Voorbeeld Holding NV)" }).check();
  await expect(main.getByRole("heading", { name: "Gegevens", exact: true })).toBeHidden();
  const posted = page.waitForRequest((request) => request.method() === "POST" &&
    new URL(request.url()).pathname === "/api/v1/securities");
  await main.getByRole("button", { name: "Aandeel aanmaken" }).click();
  const created = (await posted).postDataJSON();
  expect(created.share_class).toBe("Gewoon");
  expect(created.listings.map(({ exchange, symbol, currency, provider_identifiers }) =>
    ({ exchange, symbol, currency, provider_identifiers }))).toEqual([{ exchange: "XFRA", symbol: "VBF", currency: "USD",
    provider_identifiers: [{ provider: "eodhd", code: "VBF.F", valid_from: today, valid_until: null }] }]);
  await page.waitForURL(`**/aandelen/${securityId}`);
  const setup = main.getByRole("region", { name: "Inrichten" });
  const step = (number) => setup.locator(`#setup-step-${number}`);
  const todo = main.getByRole("region", { name: "Te doen" });
  const identityPoint = todo.getByRole("listitem").filter({ hasText: "Rapportage-identiteit" });
  const price = main.getByRole("region", { name: "Koers", exact: true });
  const activityCard = main.getByRole("region", { name: "Activiteit", exact: true });
  const activityButton = activityCard.getByRole("button", { name: /^Activiteit/ });
  const waitForOverviewRead = () => page.waitForRequest((request) =>
    new URL(request.url()).pathname === `/api/v1/securities/${securityId}/overzicht`, timeout);
  const top = (card) => card.evaluate((element) => element.getBoundingClientRect().top);
  const noHorizontalScroll = () => expect.poll(() =>
    page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), timeout).toBe(true);
  try {
    await page.setViewportSize({ width: 375, height: 900 });
    await expect(step(1)).toContainText("bezig", timeout);
    const searchStatus = setup.getByRole("status").filter({ hasText: "AIMM zoekt in het ESEF-register" });
    await expect(searchStatus).toBeVisible();
    await expect(setup.getByText(company, { exact: true })).toBeVisible();
    await expect(setup.getByText(matches[0].isin, { exact: true })).toBeVisible();
    await expect(setup.getByText("AIMM legt de LEI vast, jij kiest of AIMM gaat verder zonder ESEF.")).toBeVisible();
    await expect(setup.getByText("Start vanzelf na stap 1 · EODHD voor VBF XFRA en het ESEF-register.")).toBeVisible();
    const overview = main.getByRole("region", { name: "Overzicht", exact: true });
    await expect(overview.getByRole("region").and(overview.locator("section.card"))).toHaveCount(3);
    for (const removed of ["Laatste notitie", "Dekking van de gegevens", "Dividend"]) {
      await expect(overview.getByRole("region", { name: removed, exact: true })).toHaveCount(0);
    }
    await expect(todo.getByRole("link", { name: "Naar Documenten" })).toBeVisible(timeout);
    expect(await top(setup)).toBeLessThan(await top(todo));
    await noHorizontalScroll();

    releaseIdentity.resolve();
    await expect(step(2)).toContainText("bezig", timeout);
    const progress = setup.getByRole("list", { name: "Voortgang van de import" });
    await expect(progress.getByRole("listitem").filter({ hasText: "Koersen" })).toContainText("bezig", timeout);
    const importStatus = setup.getByRole("status").filter({ hasText: "AIMM importeert" });
    await expect(importStatus).toContainText("AIMM importeert 0 van 7 onderdelen");
    await expect(importStatus.locator("time")).toContainText(/^gestart /);
    await expect(activityButton).toHaveAttribute("aria-expanded", "false");
    await activityButton.click();
    await expect(activityCard.getByText("Bedrijfsdata importeren", { exact: true })).toHaveCount(0);
    await expect(main.getByRole("list", { name: "Voortgang van de import" })).toHaveCount(1);
    await activityButton.click();

    releaseFirstImport.resolve();
    await expect(price.getByRole("img", { name: /^Koerslijn/ })).toBeVisible(timeout);
    await expect(progress.getByRole("listitem").filter({ hasText: "Koersen" })).toContainText("klaar");
    const beforePeriod = [...imports];
    for (const width of [1280, 375]) {
      await page.setViewportSize({ width, height: 900 });
      await expect(price.locator(".price-path")).toBeVisible(timeout);
      await expect(price.getByRole("status")).toContainText("Splitsingen bijwerken mislukt.");
      await expect(price.getByRole("link", { name: "Naar Bedrijfsdata" })).toBeVisible();
      await noHorizontalScroll();
    }
    const fiveYears = price.getByRole("button", { name: "5 jaar", exact: true });
    await fiveYears.click();
    await expect(fiveYears).toHaveAttribute("aria-pressed", "true");
    await price.getByRole("button", { name: "1 jaar", exact: true }).click();
    await expect(fiveYears).toHaveAttribute("aria-pressed", "false");
    await expect(price.locator(".price-path")).toBeVisible(timeout);
    expect(imports).toEqual(beforePeriod);
    releaseDividend.resolve();
    releaseDividendSummary.resolve();
    await expect(progress.getByRole("listitem").filter({ hasText: "Splitsingen" })).toContainText("mislukt", timeout);
    releaseFundamentals.resolve();
    await expect(progress.getByRole("listitem").filter({ hasText: "ESEF" })).toContainText("bezig", timeout);
    // Een mislukte herlezing laat de koers staan, met Opnieuw proberen in de kaart.
    const priceError = price.getByRole("alert");
    const retry = priceError.getByRole("button", { name: "Opnieuw proberen" });
    await expect(retry).toBeVisible(timeout);
    await expect(price.getByRole("img", { name: /^Koerslijn/ })).toBeVisible();
    retryMarketSummary = true;
    const retryRead = waitForOverviewRead();
    await retry.click();
    await retryRead;
    await expect(price.getByRole("img", { name: /^Koerslijn/ })).toBeVisible();
    releaseMarketRetry.resolve();
    await expect(priceError).toHaveCount(0, timeout);
    await noHorizontalScroll();

    coverageUnavailable = false;
    releaseEsef.resolve();
    releaseCoverageRead.resolve();
    releaseCoverageRetry.resolve();
    await expect(progress.getByRole("listitem").filter({ hasText: "Marktgegevens" })).toContainText("bezig", timeout);
    await expect(setup.locator(".setup-title")).toHaveCount(3);
    await expect(step(2)).toContainText("bezig");
    await expect(step(3).locator("..")).toContainText("Wacht op stap 2.");
    await expect(setup.getByLabel("Horizon")).toHaveCount(0);
    await expect(main.locator('.dossier-tabs :is([href="#gegevens"], [href="#bevestiging"]) .nav-count')).toHaveCount(0);
    expect(setupPosts).toEqual([]);
  } finally {
    releaseMarket.resolve();
    releaseIdentity.resolve();
    releaseFirstImport.resolve();
    releaseDividend.resolve();
    releaseDividendSummary.resolve();
    releaseFundamentals.resolve();
    releaseMarketRetry.resolve();
    releaseEsef.resolve();
    releaseCoverageRead.resolve();
    releaseCoverageRetry.resolve();
  }
  await expect(step(2)).toContainText("onvolledig", timeout);
  await expect(setup.getByRole("link", { name: "Naar Bevestiging" })).toBeVisible();
  await expect(setup.getByText(`${company} · LEI ${lei}`)).toBeVisible(timeout);
  await expect.poll(() => imports, timeout).toEqual(["eod", "div", "fundamentals", "sec", "esef", "markt"]);
  await expect(setup.getByText("SEC-feiten overgeslagen · geen Amerikaanse registratie")).toBeVisible(timeout);
  await expect(step(2)).toContainText("onvolledig");
  await expect(setup.getByRole("alert")).toContainText("Splitsingen mislukt:");
  await expect(todo.getByRole("link", { name: "Naar Bedrijfsdata" })).toHaveCount(0);
  await setup.getByRole("button", { name: "Splitsingen opnieuw proberen", exact: true }).click();
  await expect.poll(() => imports, timeout).toEqual(["eod", "div", "fundamentals", "sec", "esef", "markt", "splits"]);
  await expect(price.getByText(/Splitsingen bijwerken mislukt/)).toHaveCount(0, timeout);
  await expect(price.locator(".price-path")).toBeVisible(timeout);
  await expect(step(2)).toContainText("onvolledig", timeout);
  await setup.getByRole("button", { name: "Jaarverslag laten zoeken" }).click();
  await expect(setup).toContainText("cijfers worden gelezen", timeout);
  await expect(step(2)).toContainText("bezig");
  await expect(setup.getByRole("button", { name: "Toch verder" })).toBeVisible();
  await expect(setup.getByRole("button", { name: "Eerste analyse opstellen" })).toHaveCount(0);
  await expect(setup).not.toContainText("onderbouwde aanname");
  readingReport = false;
  await expect(step(3)).toContainText("nu", timeout);
  await expect(setup).toContainText("onderbouwde aanname");
  await expect(setup).toContainText("Grens 9 maanden.");
  for (const [label, value, source] of [["Rente", "3,5014%", "ECB"], ["Risicopremie", "4,63%", "Damodaran"], ["Bèta sector", "0,87", "Sectoren"]]) {
    const cell = setup.getByText(label, { exact: true }).locator("..");
    await expect(cell).toContainText(value);
    await expect(cell).toContainText(source);
  }
  for (const colorScheme of ["dark", "light"]) {
    await page.emulateMedia({ colorScheme });
    for (const width of [1280, 375]) {
      await page.setViewportSize({ width, height: 900 });
      await noHorizontalScroll();
    }
  }
  await expect(activityButton).toHaveAttribute("aria-expanded", "false");
  await expect(todo.getByRole("link", { name: "Naar Documenten" })).toBeVisible(timeout);
  expect(await top(todo)).toBeLessThan(await top(activityCard));
  await setup.getByLabel("Horizon").selectOption("2");
  await expect(setup).toContainText("verkoopwaarde");
  await expect(setup.getByRole("button", { name: "Wijzigen" })).toBeVisible(timeout);
  expect(setupPosts).toEqual([]);
  await setup.getByRole("button", { name: "Eerste analyse opstellen" }).click();
  await expect(setup).toHaveCount(0, timeout);
  await expect(main.getByRole("button", { name: "Eerste analyse opstellen" })).toBeVisible(timeout);
  expect(setupPosts).toEqual([["snapshot", { reference_date: null, prepared: true }], ["analyse", { horizon: 2, snapshot_id: setupSnapshot.id }]]);
  console.log("GESLAAGD Inrichten: marktuitkomst, zoekrun, bron en grens, één snapshot en één opdracht met die ID, herstel via Overzicht");
  const europeanDossier = structuredClone(dossier);
  expect(establishments).toEqual(["NL0000000016"]);
  expect(saves).toEqual(["XFRA"]);

  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto(`${base}/aandelen/nieuw`);
  await expect(exchange).toHaveValue("");
  await query.fill("Voorbeeld");
  await search.click();
  await main.getByRole("radio", { name: "VBHY, Verenigde Staten, USD (Voorbeeld Holding NV ADR)" }).check();
  for (const width of [1280, 375]) {
    await page.setViewportSize({ width, height: 900 });
    await expect(main.getByText("Als gewoon aandeel, met VBHY op Verenigde Staten.")).toBeVisible();
    await expect(main.getByLabel("Beurs (MIC)", { exact: true })).toBeHidden();
  }
  await main.getByRole("button", { name: "Aandeel aanmaken" }).click();
  await page.waitForURL(`**/aandelen/${securityId}`);
  try {
    await expect(step(1)).toContainText("bezig", timeout);
    await expect(setup.getByText("AIMM zoekt in het ESEF-register")).toHaveCount(0);
  } finally {
    releaseWithoutEsef.resolve();
  }
  await expect(step(3)).toContainText("nu", timeout);
  await expect(step(1)).toContainText("klaar", timeout);
  await expect(setup).toContainText("AIMM kan dit bedrijf niet betrouwbaar waarderen. Bank");
  await expect(setup.getByRole("button", { name: "Toch opstellen, met deze beperking" })).toBeVisible();
  await expect(setup.getByText(/^Zonder ESEF: ESEF geldt alleen voor de EU en de EER\./)).toBeVisible(timeout);
  await expect.poll(() => imports, timeout).toEqual([...datasets, "sec", "markt"]);
  await expect(todo).toHaveCount(0, timeout);
  await expect(activityButton).toHaveAccessibleName(/^Activiteit laatste: Bedrijfsdata importeren, .+$/, timeout);
  expect(establishments).toEqual(["NL0000000016", "US0000000002"]);
  expect(saves).toEqual(["XFRA", "VBHY.US", "XNAS"]);

  dossier = europeanDossier;
  dossier.listings[0].provider_identifiers = dossier.listings[0].provider_identifiers
    .filter((item) => item.provider !== "esef");
  choiceRound = 1;
  imports.length = 0;
  await page.reload();
  const start = setup.getByRole("button", { name: "Zoeken bij het register" });
  await expect(start).toBeVisible(timeout);
  await expect(identityPoint).toHaveCount(0);
  expect(establishments).toHaveLength(2);
  expect(imports).toEqual([]);
  const tabs = main.getByRole("navigation", { name: "Onderdelen van het dossier" });
  await tabs.getByRole("link", { name: /^Bedrijfsdata/ }).click();
  const manualData = main.getByRole("region", { name: "Bedrijfsdata", exact: true });
  try {
    await manualData.getByRole("row", { name: /^Koersen/ }).getByRole("button", { name: "Importeren", exact: true }).click();
    await expect.poll(() => imports, timeout).toEqual(["eod"]);
    await tabs.getByRole("link", { name: "Overzicht" }).click();
    await expect(setup.locator('[aria-current="step"]')).toContainText("Onderneming herkennen");
    const importStep = step(2).locator("..");
    await expect(step(2)).toContainText("bezig");
    const progress = importStep.getByRole("list", { name: "Voortgang van de import" });
    await expect(progress.getByRole("listitem").filter({ hasText: "Koersen" })).toContainText("bezig");
    await expect(importStep.getByRole("status").locator("time[datetime]")).toContainText(/^gestart /);
    await activityButton.click();
    await expect(activityCard.getByText("Bedrijfsdata importeren", { exact: true })).toHaveCount(0);
    await expect(main.getByRole("list", { name: "Voortgang van de import" })).toHaveCount(1);
    await expect(start).toBeVisible();
  } finally {
    releaseManualPrice.resolve();
  }
  await expect(step(2)).not.toContainText("bezig", timeout);
  imports.length = 0;
  await start.click();
  await expect(setup.getByRole("alert")).toHaveText("De rapportagebron is niet bereikbaar; probeer het later opnieuw.", timeout);
  await expect(step(1)).toContainText("mislukt");
  await expect(setup.getByLabel("Naam van de onderneming")).toBeVisible();
  await setup.getByRole("button", { name: "Opnieuw proberen" }).click();
  await expect(step(1)).toContainText("keuze nodig", timeout);
  await expect(setup.getByRole("status").filter({ hasText: "Jij kiest" })).toBeVisible();
  await expect(setup.getByText(notice, { exact: true })).toBeVisible();
  await noHorizontalScroll();
  await expect(setup.getByRole("alert")).toHaveCount(0);
  expect(imports).toEqual([]);
  await setup.getByRole("button", { name: "Geen van deze: verder zonder ESEF" }).click();
  await expect(step(1)).toContainText("onvolledig", timeout);
  await expect(step(3)).toContainText("nu", timeout);
  await expect.poll(() => imports, timeout).toEqual([...datasets, "sec", "markt"]);
  await expect(identityPoint).toHaveCount(0, timeout);
  await expect(todo.getByText("Geen ESEF-identifier:", { exact: false })).toHaveCount(0, timeout);

  dossier.without_esef_on = null;
  dossier.listings[0].provider_identifiers = [];
  await page.goto(`${base}/aandelen/${securityId}?inrichten=start`);
  await page.waitForURL(`**/aandelen/${securityId}`);
  await expect(step(1)).toContainText("geblokkeerd", timeout);
  await expect(setup.locator('[aria-current="step"]').getByText(
    "De EODHD-identifier ontbreekt. Die is alleen bij het aanmaken van een aandeel vast te leggen.",
    { exact: true },
  )).toBeVisible(timeout);
  await expect(todo).toHaveCount(0, timeout);
  expect(establishments).toHaveLength(4);

  dossier = { ...dossier, isin: matches[1].isin, esef_applicable: false };
  imports.length = 0;
  await page.reload();
  await expect(step(1)).toContainText("klaar", timeout);
  await expect(step(2)).toContainText("geblokkeerd", timeout);
  expect(imports).toEqual([]);

  const secondPage = await page.context().newPage();
  const create = async (target, term, ticker) => {
    await target.goto(`${base}/aandelen/nieuw`);
    await target.getByLabel("Zoek op naam, ticker of ISIN").fill(term);
    await target.getByRole("button", { name: "Zoeken", exact: true }).click();
    await target.getByRole("radio", { name: new RegExp(`^${ticker},`) }).check();
    await target.getByRole("button", { name: "Aandeel aanmaken" }).click();
  };
  try {
    await create(page, "ASML", "ASML");
    await expect.poll(() => asmlImporting, timeout).toBe(true);
    await create(secondPage, "Microsoft", "MSFT");
    const microsoftSetup = secondPage.getByRole("region", { name: "Inrichten" });
    await expect(microsoftSetup.getByText(/^Zonder ESEF: ESEF geldt alleen voor de EU en de EER\./)).toBeVisible(timeout);
    await expect(microsoftSetup.getByText(/^Er loopt al een import\./)).toBeVisible(timeout);
    await expect(microsoftSetup.getByRole("status")).toContainText("AIMM importeert", timeout);
    const progress = microsoftSetup.getByRole("list", { name: "Voortgang van de import" });
    await expect(progress).toBeVisible(timeout);
    await expect(progress).not.toContainText("ESEF");
    await expect.poll(() => microsoftConflicts.length, timeout).toBeGreaterThanOrEqual(2);
    expect(microsoftConflicts.every((path) => path === `/api/v1/securities/${microsoftId}/imports/eodhd/eod`)).toBe(true);
    expect(microsoftImports).toEqual([]);
    releaseAsml.resolve();
    const microsoftParts = [...datasets, "sec", "markt"];
    await expect.poll(() => microsoftImports, timeout).toEqual(microsoftParts);
    await expect(microsoftSetup.locator("#setup-step-3")).toContainText("nu", timeout);
    await secondPage.getByRole("navigation", { name: "Onderdelen van het dossier" })
      .getByRole("link", { name: /^Bedrijfsdata/ }).click();
    const microsoftData = secondPage.getByRole("region", { name: "Bedrijfsdata", exact: true });
    await microsoftData.getByRole("button", { name: "Alle bedrijfsdata importeren" }).click();
    await expect.poll(() => microsoftImports, timeout).toEqual([...microsoftParts, ...microsoftParts]);
    await expect(microsoftData.getByText("Afgehandeld: 6 van 6", { exact: true })).toBeVisible(timeout);
    await expect(microsoftData.getByText("De afgesproken import is afgerond.", { exact: true })).toBeVisible(timeout);
    await expect.poll(() => asmlImports, timeout).toEqual([...datasets, "sec", "esef", "markt"]);
    await page.getByRole("navigation", { name: "Onderdelen van het dossier" })
      .getByRole("link", { name: /^Bedrijfsdata/ }).click();
    const companyData = page.getByRole("region", { name: "Bedrijfsdata", exact: true });
    const requested = [...datasets, "sec", "esef", "markt"];
    await companyData.getByRole("button", { name: "Alle bedrijfsdata importeren" }).click();
    await expect.poll(() => asmlImports, timeout).toEqual([...requested, ...requested]);
    await expect(companyData.getByText("Afgehandeld: 7 van 7", { exact: true })).toBeVisible(timeout);
    await expect(companyData.getByText("overgeslagen · geen 10-K", { exact: true })).toBeVisible(timeout);
    await expect(companyData.getByText("De afgesproken import is afgerond.", { exact: true })).toBeVisible(timeout);
    const market = companyData.getByRole("row").filter({ hasText: "Marktgegevens" });
    await expect(market.getByText("4 van 4 begrippen", { exact: true })).toBeVisible(timeout);
    await expect(market.getByText("ontbreekt", { exact: true })).toHaveCount(0);
    console.log("GESLAAGD ASML en Microsoft: Microsoft wacht tijdens ASML ESEF en importeert daarna automatisch zonder ESEF");

    microsoftDividendExpired = true;
    const microsoftTodo = secondPage.getByRole("region", { name: "Te doen" });
    const refresh = microsoftTodo.getByRole("listitem").filter({ hasText: "Verouderd: Dividenden." });
    await secondPage.goto(`${base}/aandelen/${microsoftId}`);
    await expect(microsoftSetup.locator("#setup-step-2")).toContainText("klaar", timeout);
    await expect(refresh.getByRole("link", { name: "Naar Bedrijfsdata" })).toBeVisible(timeout);
    closeRetry = "failed";
    await secondPage.reload();
    await expect(microsoftSetup).toContainText("Koers niet opgehaald", timeout);
    await microsoftSetup.getByRole("button", { name: "Toch verder" }).click();
    await expect(microsoftSetup.locator("#setup-step-3")).toContainText("nu", timeout);
    await expect(microsoftSetup.locator("dd").filter({ hasText: "3,50%" })).toContainText("27 nov 2026 · ECB");
    closeRetry = "stale";
    await secondPage.reload();
    await expect(microsoftSetup).toContainText("Koersen verouderd", timeout);
    await expect(refresh).toBeVisible(timeout);
    await expect(microsoftTodo.getByText(/Verouderd: Koersen/)).toHaveCount(0);
    await expect(microsoftSetup.getByRole("button", { name: "Eerste analyse opstellen" })).toHaveCount(0);
    await microsoftSetup.getByRole("button", { name: "Koersen bijwerken" }).click();
    await expect(microsoftSetup.locator("#setup-step-3")).toContainText("nu", timeout);
    await expect(microsoftSetup.locator("dd").filter({ hasText: "3,50%" })).toContainText("27 nov 2026 · ECB");
    closeRetry = null;
    bankRetry = "failed";
    await secondPage.reload();
    await expect(microsoftSetup).toContainText("Fundamentals niet opgehaald", timeout);
    await microsoftSetup.getByRole("button", { name: "Toch verder" }).click();
    await expect(microsoftSetup).toContainText("AIMM kan dit bedrijf niet betrouwbaar waarderen. Bank", timeout);
    await expect(microsoftSetup.getByRole("button", { name: "Toch opstellen, met deze beperking" })).toBeVisible();
    bankRetry = null;
    console.log("GESLAAGD heropening met verlopen donderdagkoers en bank na herstel fundamentals");
    quarterOnly = true;
    unreadableYear = true;
    await secondPage.reload();
    await expect(microsoftSetup).toContainText("cijfers lezen mislukt: time-out", timeout);
    await expect(microsoftSetup.getByRole("button", { name: "Kwartaalbericht laten zoeken" })).toBeEnabled();
    await expect(microsoftSetup).toContainText("jij bent aan zet");
    await microsoftSetup.getByRole("button", { name: "Kwartaalbericht laten zoeken" }).click();
    await expect(microsoftSetup).toContainText("extractie bezig", timeout);
    await expect(microsoftSetup).toContainText("cijfers lezen mislukt: time-out");
    await expect(microsoftSetup.locator("#setup-step-2")).toContainText("bezig");
    console.log("GESLAAGD kwartaalbericht zoeken naast een onleesbaar jaarverslag");
    unreadableYear = false;
    readingReport = false;
    reportSearch = null;
    await secondPage.reload();
    await expect(microsoftSetup).toContainText("2026-Q3", timeout);
    await microsoftSetup.getByRole("button", { name: "Kwartaalbericht laten zoeken" }).click();
    await expect(microsoftSetup).toContainText("extractie bezig");
    await expect(microsoftSetup.locator("#setup-step-2")).toContainText("bezig");
    await microsoftSetup.getByRole("button", { name: "Toch verder" }).click();
    await expect(microsoftSetup.locator("#setup-step-3")).toContainText("nu", timeout);
    await expect(microsoftSetup).not.toContainText("onderbouwde aanname");
    await secondPage.reload();
    await expect(microsoftSetup).toContainText("extractie bezig", timeout);
    readingReport = false;
    await expect(microsoftSetup.locator("#setup-step-2")).toContainText("klaar", timeout);
    await expect(microsoftSetup.locator("#setup-step-3")).toContainText("nu");
    await expect(microsoftSetup).not.toContainText("onderbouwde aanname");
    console.log("GESLAAGD grondslag na koersherstel, kwartaalbericht en doorgaan tijdens extractie");
    quarterOnly = false;
    microsoftSplitFailed = true;
    await secondPage.reload();
    await expect(microsoftSetup.locator("#setup-step-2")).toContainText("onvolledig", timeout);
    await expect(microsoftSetup.getByRole("button", { name: "Splitsingen opnieuw proberen" })).toBeVisible();
    await expect(microsoftTodo.getByText("Te doen is onbekend: Documenten is niet geladen; zie Documenten.")).toBeVisible(timeout);
    await expect(refresh).toBeVisible(timeout);
    await expect(microsoftTodo.getByText(/Ontbreekt: Splitsingen/)).toHaveCount(0);

    await expect(microsoftSetup).toContainText("Marktgegevens mislukt: AI-login ontbreekt");
    await expect(microsoftSetup.getByRole("button", { name: "Marktgegevens opnieuw proberen" })).toBeVisible();
    await microsoftSetup.getByRole("button", { name: "Toch verder" }).click();
    await expect(microsoftSetup.locator("dd").filter({ hasText: "ontbreekt" })).toHaveCount(3);
    microsoftSplitFailed = false;
    microsoftSnapshot = { id: microsoftId, reference_date: today, catalog_version: 1, outcome: "onvolledig",
      deviations: 0, recorded_at: now, values: [], source_rule: null, calculation_currency: null, completeness: [] };
    await secondPage.goto(`${base}/aandelen/${microsoftId}`);
    // Overzicht kent geen snapshot voor de actuele waardering: geen kerncijfers, wel de route.
    await expect(secondPage.getByRole("region", { name: "Financiële ontwikkeling" })
      .getByText("Nog geen snapshot met boekjaren.")).toBeVisible(timeout);
    await expect(secondPage.getByRole("table", { name: "Kerncijfers" })).toHaveCount(0);
    await expect(microsoftSetup).toHaveCount(0);
    await expect(refresh).toBeVisible(timeout);
    // Vóór de eerste analyse: Eerste analyse opstellen volgt de stand van Analyse, ook zonder
    // snapshot voor de actuele waardering in Overzicht; openen start niets.
    await expect(secondPage.getByRole("button", { name: "Eerste analyse opstellen" })).toBeVisible(timeout);
    expect(firstAnalysisStarts).toEqual([]);
    for (const removed of ["Laatste notitie", "Dekking van de gegevens", "Dividend"]) {
      await expect(secondPage.getByRole("region", { name: removed, exact: true })).toHaveCount(0);
    }
    const microsoftActivity = secondPage.getByRole("region", { name: "Activiteit", exact: true });
    // Naar Activiteit op een ander tabblad opent Activiteit in Overzicht.
    await secondPage.getByRole("navigation", { name: "Onderdelen van het dossier" }).getByRole("link", { name: /^Notities/ }).click();
    await secondPage.getByRole("main").getByRole("link", { name: "Naar Activiteit" }).click();
    await expect(secondPage).toHaveURL(/#overzicht\/activiteit$/);
    await expect(microsoftActivity).toBeInViewport(timeout);
    // De link opent Activiteit uitgeklapt.
    await expect(microsoftActivity.getByRole("button", { name: /^Activiteit/ })).toHaveAttribute("aria-expanded", "true");
    await expect(microsoftActivity.getByText("Bedrijfsdata importeren", { exact: true })).toBeVisible();
    // Eén klik op Eerste analyse opstellen in Overzicht start precies één opdracht; na bezig
    // toont Overzicht de opgeslagen analyse zonder een tweede start.
    await secondPage.getByRole("button", { name: "Eerste analyse opstellen" }).click();
    await expect(secondPage.getByText("Leest alleen het snapshot; er worden geen bronnen opgehaald.")).toBeVisible(timeout);
    expect(firstAnalysisStarts).toEqual([microsoftId]);
    microsoftFirst = "gereed";
    const decision = secondPage.getByRole("region", { name: "Beslissing" });
    await expect(decision).toContainText("Analyse", { timeout: 20000 });
    await expect(decision.getByRole("link", { name: "Naar Analyse" })).toHaveAttribute("href", `#analyse/${microsoftRun}`);
    expect(firstAnalysisStarts).toEqual([microsoftId]);
    console.log("GESLAAGD eerste analyse vanuit Overzicht: openen start niets, één klik één opdracht, bezig naar opgeslagen analyse");
  } finally {
    releaseAsml.resolve();
    await secondPage.close();
  }
}

// 6. Bronnen in een open notitie: voor het opslaan p. 2 en p. 5 als link; de server vindt na
// het opslaan het eerste citaat op p. 3 en het tweede niet meer. Het tweede opslaan krijgt bij
// de opvraag een 503.
async function noteSources(page) {
  const securityId = "77777777-7777-4777-8777-777777777777";
  const noteId = "88888888-8888-4888-8888-888888888888";
  const documentId = "99999999-9999-4999-8999-999999999999";
  const path0 = `/api/v1/securities/${securityId}`;
  let revision = 1;
  let after = false;
  const confirm = Promise.withResolvers();
  let unavailable = false;
  const ref = (position) => ({ type: "sourceReference", attrs: { documentId, position } });
  const content = { type: "doc", content: [{ type: "paragraph", content: [{ type: "text", text: "Omzet " }, ref(2), { type: "text", text: " marge " }, ref(5)] }] };
  const source = (position, found) => ({
    document_id: documentId, position, filename: "jaar.pdf", media_type: "application/pdf", withdrawn_at: null,
    available: true, found_position: found,
  });
  const note = () => ({
    id: noteId, security_id: securityId, title: "Bronnen", content, schema_version: 1, revision,
    created_at: now, updated_at: now,
  });
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const method = route.request().method();
    if (path === `${path0}/activiteit`) return route.fulfill({ json: idleActivity });
    if (path === path0) return route.fulfill({ json: security(securityId, "Bronnentest") });
    if (path === `${path0}/notes` && method === "GET") {
      return route.fulfill({ json: [{ id: noteId, title: "Bronnen", revision, updated_at: now }] });
    }
    if (path === `${path0}/notes/${noteId}` && method === "GET") {
      if (after) await confirm.promise;
      if (unavailable) return route.fulfill({ status: 503, json: { detail: "Database niet beschikbaar" } });
      return route.fulfill({ json: { ...note(), sources: after ? [source(2, 3), source(5, null)] : [source(2, 2), source(5, 5)] } });
    }
    if (path === `${path0}/notes/${noteId}` && method === "PUT") {
      revision++;
      after = true;
      return route.fulfill({ json: note() });
    }
    if (path === `${path0}/documents` || path === `${path0}/report-searches/open-periods`) return route.fulfill({ json: [] });
    if (path === `${path0}/company-data`) return route.fulfill({ json: { datasets: [], snapshot_refresh: [], import_available: false } });
    if (path.endsWith("/marktimports")) return route.fulfill({ json: { begrippen: 0, feiten: 0, verouderd: false, taak: null } });
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });

  await page.goto(`${base}/aandelen/${securityId}#notities`);
  const region = page.getByRole("region", { name: "Notities", exact: true });
  await region.getByRole("list", { name: "Notitielijst" }).getByRole("button", { name: "Bronnen" }).click();
  const editor = region.getByLabel("Notitie", { exact: true });
  await expect(editor.getByRole("link", { name: "jaar.pdf p. 2" })).toBeVisible(timeout);
  await expect(editor.getByRole("link", { name: "jaar.pdf p. 5" })).toBeVisible();
  await editor.getByText("marge").click();
  await page.keyboard.press("End");
  await page.keyboard.type(" bijgewerkt");
  const save = region.getByRole("button", { name: "Opslaan" });
  const done = region.getByText("Opgeslagen", { exact: true });
  await save.click();
  // Opgeslagen, maar de vindplaats nog niet bevestigd: geen link en nog geen 'Opgeslagen'.
  await expect.poll(() => revision, timeout).toBe(2);
  await expect(editor.getByRole("link")).toHaveCount(0, timeout);
  await expect(editor.getByText("jaar.pdf p. 2", { exact: true })).toBeVisible();
  await expect(done).toHaveCount(0);
  confirm.resolve();
  // Zonder de notitie opnieuw te openen: p. 3 als link, het tweede citaat zonder link.
  await expect(done).toBeVisible(timeout);
  await expect(editor.getByRole("link", { name: "jaar.pdf p. 3" })).toBeVisible();
  await expect(editor.getByText("citaat ontbreekt", { exact: true })).toBeVisible();
  await expect(editor.getByRole("link")).toHaveCount(1);

  // Faalgeval: de opvraag na het opslaan mislukt; de bronnen blijven zonder link.
  unavailable = true;
  await editor.getByText("marge").click();
  await page.keyboard.press("End");
  await page.keyboard.type(" opnieuw");
  await save.click();
  await expect(done).toBeVisible(timeout);
  expect(revision).toBe(3);
  await expect(editor.getByRole("link")).toHaveCount(0);
  await expect(editor.getByText("jaar.pdf p. 3", { exact: true })).toBeVisible();
  await expect(editor.getByText("citaat ontbreekt", { exact: true })).toBeVisible();
  await page.unrouteAll({ behavior: "ignoreErrors" });
}

// 7. Een tweede tabblad rondt een marktimport af zonder dat het eerste de tussenstand ziet.
async function marketRefresh(page) {
  const id = "adadadad-adad-4dad-8dad-adadadadadad";
  const path = `/api/v1/securities/${id}`;
  const company = { ...security(id, "Ahold"), esef_applicable: false, without_esef_on: now };
  company.listings[0].provider_identifiers.push({ id, provider: "eodhd", code: "AD.AS", valid_from: "2025-01-01", valid_until: null });
  const datasets = ["eod", "div", "splits", "fundamentals"].map(dataset => ({
    dataset, listing_id: id, freshness: "current", last_success: null, last_failure: null,
    current_until: null, stored_from: null, stored_until: null,
  }));
  let day = "2026-12-10";
  await page.route("**/api/v1/**", route => {
    const url = new URL(route.request().url()).pathname;
    const gestart = day + "T12:00:00Z";
    if (url === path) return route.fulfill({ json: company });
    if (url === path + "/company-data") return route.fulfill({ json: { datasets, snapshot_refresh: [], import_available: true } });
    if (url === path + "/activiteit") return route.fulfill({ json: { ...idleActivity, taken: [{
      soort: "Marktgegevens aanvullen", status: "klaar", gestart, datasets: [],
      marktwaarde: { begrip: "risicovrije_rente", waarde: "0.0326", eenheid: "fractie", bron: "ValueTrust", peildatum: "2026-03-10" },
    }] } });
    if (url === path + "/marktimports") return route.fulfill({ json: {
      begrippen: 4, feiten: 4, verouderd: day === "2026-12-15",
      taak: { id: day, effect_id: id, gestart, peildatum: day, status: "actueel", reden: null },
    } });
    return route.fulfill({ status: 404, json: { detail: "Onbekende route" } });
  });
  await page.goto(`${base}/aandelen/${id}#bedrijfsdata`);
  const row = page.getByRole("row").filter({ hasText: "Marktgegevens" });
  await expect(row).toContainText("ValueTrust", timeout);
  await expect(row).toContainText("actueel");
  await expect(page.getByText("Alle datasets actueel", { exact: false })).toBeVisible();
  day = "2026-12-15";
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await expect(row).toContainText("verouderd", timeout);
  await expect(row).toContainText("ValueTrust");
  await expect(row).not.toContainText("actueel");
  await expect(page.getByText("Alle datasets actueel", { exact: false })).toHaveCount(0);
  await page.unrouteAll({ behavior: "ignoreErrors" });
}

const browser = await chromium.launch({ args });
const page = await (await browser.newContext()).newPage();
try {
  await notes(page);
  console.log("GESLAAGD notitie: tekst overleeft 401, ontgrendelen en mislukte herlezing");
  await confirmation(page);
  console.log("GESLAAGD bevestiging: open blok houdt invoer bij mislukte herlezing en Opnieuw proberen");
  await rereading(page);
  console.log("GESLAAGD documenten: tweede herlezing en nieuwe cijfers na een meting zonder bezig");
  await rereadText(page);
  console.log("GESLAAGD lezer: bewaarde tekst bij een mislukte poging, nieuwe tekst na een geslaagde ronde");
  await noteSources(page);
  console.log("GESLAAGD notitiebronnen: geen link tot de server de vindplaats na het opslaan bevestigt");
  await marketRefresh(page);
  console.log("GESLAAGD marktstand na terugkeer uit een ander tabblad");
  await listingChoice(page);
  console.log("GESLAAGD nieuw aandeel en inrichten: beursfilter, gekozen notering, MIC, automatisch vaststellen en bronnen importeren");
} catch (error) {
  console.log(`MISLUKT ${error.message.split("\n").slice(0, 3).join(" ")}`);
  process.exitCode = 1;
  const main = page.getByRole("main");
  console.log(`MAIN ${(await main.innerText().catch(() => "")).replace(/\s*\n\s*/g, " | ")}`);
  console.log(`PNG ${(await page.screenshot({ fullPage: true })).toString("base64")}`);
} finally {
  await browser.close();
}
