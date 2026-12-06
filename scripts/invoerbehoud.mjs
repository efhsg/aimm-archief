// Invoerbehoud in Chromium voor scripts/verify-invoerbehoud.sh. Alle proeven bootsen de API na
// (page.route). Proef 1 tot en met 3 zijn overgenomen uit de verwijderde Playwright-tests notes-lock.ts en document-reader.ts, beperkt tot:
// 1. onopgeslagen notitietekst overleeft een 401 (poll en opslag) en het opnieuw
//    ontgrendelen, ook als het herlezen daarna mislukt en bij Opnieuw proberen;
// 2. een open blok in Bevestiging met een documentwaarde houdt zijn invoer bij een mislukte
//    herlezing en bij Opnieuw proberen, en verstuurt daarna precies die invoer;
// 3. een open Documenten-pagina pikt na een release (spec 38) de herlezing van een tweede
//    jaarverslag en zijn nieuwe cijfers op, ook na een meting zonder run op `bezig` en een
//    verversing die één 503 krijgt;
// 4. Nieuw aandeel (spec 42): handmatige invoer overleeft een zoekfout; daarna een niet-primaire
//    notering uit synthetische zoekdata kiezen en aanmaken; de aanmaakaanvraag heeft alleen die
//    notering met haar EODHD-code, geldig vanaf vandaag. Een US-notering vraagt haar MIC op
//    vóór het aanmaken.
// Draait in de e2e-image in het stacknetwerk, via stdin:
//   docker compose run --rm -T --no-deps e2e node --input-type=module -
// Uitvoer: "GESLAAGD <proef>" per proef, of "MISLUKT <fout>" met "MAIN" en "PNG <base64>".
import { chromium, expect } from "@playwright/test";

const base = process.env.E2E_BASE_URL;
const target = process.env.E2E_WEB_TARGET;
const args = target ? [`--host-resolver-rules=MAP ${new URL(base).host} ${target}`] : [];
const timeout = { timeout: 10_000 };
const now = "2026-11-12T10:00:00Z";
const unused = { uitkomst: "verwijderen", waarnemingen: 0, ingetrokken_keuzes: 0, tegenhouders: [] };

const security = (id, name) => ({
  id, name, symbol: "TEST", exchange: "XAMS", currency: "EUR", is_fictitious: true, company_id: id,
  company_name: name, isin: null, share_class: null,
  listings: [{ id, symbol: "TEST", exchange: "XAMS", currency: "EUR", quote_unit: "eenheid", provider_identifiers: [] }],
});

// 1. Notitie: 401 in de Documenten-poll, 401 bij opslaan, daarna een mislukte herlezing.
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
      empty_count: null, reason: null, started_at: now, finished_at: null },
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
    if (path === `${path0}/company-data`) return route.fulfill({ json: { datasets: [], import_available: false } });
    if (path.endsWith("/marktimports")) return route.fulfill({ json: { begrippen: 0, feiten: 0, taak: null } });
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

// 2. Open blok in Bevestiging: keuze voor de documentwaarde met een reden; de herlezing
// van de bevestiging mislukt, ook bij Opnieuw proberen, en slaagt daarna.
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
    figure: null,
  };
  const value = (source, amount, origin, found) => ({
    source, value: amount, unit: "bedrag", currency: "EUR", origin, source_path: `${origin} pad`, disputed: null,
    observation: found, choosable: true,
  });
  const data = {
    calendar: [{ ...period, source: "esef" }], missing_sources: [], gaps: [], source_rule: "esef-leidend-1", checks: [],
    rows: [{
      concept: "resultaat_voor_belasting", required: true, unit: "bedrag", period, on_date: null, period_label: "2025",
      status: "conflict", reason: null, choice_needed: true,
      values: [value("esef", "2895000000", "23719", null), value("document", "2889000000", observation.id, observation)],
      withdrawn: [], current_choice: null, history: [], notice: null, checks: [], blocked: null, block_lifted: null,
      automatic: false, usable: false, attention: "Het jaarverslag wijkt af van ESEF. Kies welke waarde telt.", derived_value: null, derived_currency: null,
    }],
  };
  let failing = false;
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === path0) return route.fulfill({ json: security(securityId, "Leestest") });
    if (path === `${path0}/company-data`) return route.fulfill({ json: { datasets: [], import_available: false } });
    if (path === `${path0}/notes` || path === `${path0}/documents` ||
        path === `${path0}/report-searches/open-periods`) return route.fulfill({ json: [] });
    if (path === `${path0}/confirmation`) return failing
      ? route.fulfill({ status: 503, json: { detail: "Niet beschikbaar" } })
      : route.fulfill({ json: data });
    if (path.endsWith("/marktimports")) return route.fulfill({ json: { begrippen: 0, feiten: 0, taak: null } });
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });

  await page.goto(`${base}/aandelen/${securityId}#bevestiging`);
  const tabs = page.getByRole("navigation", { name: "Onderdelen van het dossier", exact: true });
  const tab = (name) => tabs.getByRole("link", { name: new RegExp(`^${name}`) });
  const part = page.getByRole("region", { name: "Bevestiging", exact: true });
  const block = part.getByRole("form", { name: "Welke waarde telt voor Resultaat voor belasting 2025?" });
  const reason = block.getByLabel("Reden", { exact: true });
  const documentChoice = block.getByRole("radio", { name: /^Document / });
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
    await expect(documentChoice).toBeChecked(timeout);
  };

  await part.getByRole("row", { name: /^resultaat_voor_belasting boekjaar 2025/ })
    .getByRole("button", { name: "Kiezen", exact: true }).click();
  await documentChoice.check();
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
  const posted = page.waitForRequest((request) => request.method() === "POST" && request.url().endsWith(`${path0}/choices`));
  await block.getByRole("button", { name: "Keuze opslaan", exact: true }).click();
  expect((await posted).postDataJSON()).toMatchObject({
    source: "document", origin: observation.id, value: "2889000000", reason: "Proef",
  });
  await page.unrouteAll({ behavior: "ignoreErrors" });
}

// 3. Herlezen na een release (spec 38): `aimm cijfers bijwerken` leest twee jaarverslagen na
// elkaar. Tussen beide meet de pagina geen enkele run op `bezig`; daarna start het tweede.
async function rereading(page) {
  const securityId = "77777777-7777-4777-8777-777777777777";
  const path0 = `/api/v1/securities/${securityId}`;
  const run = (id, status, accepted) => ({
    id, status, provider: "claude", started_at: now, finished_at: status === "bezig" ? null : now,
    reason: null, cli_version: null, model: null, accepted: status === "gereed" ? accepted : null,
    rejected: status === "gereed" ? 0 : null, rejections: [], items: [], redelivered_observation_ids: [],
  });
  const report = (id, year, figures) => ({
    id, security_id: securityId, filename: `jaarverslag-${year}.pdf`, media_type: "application/pdf",
    size_bytes: 1, sha256: year.repeat(16), added_at: `${year}-03-01T10:00:00Z`, source_type: "jaarverslag",
    source_description: null, withdrawn_at: null, origins: [], gevolgen: unused, figures,
    periods: [{ kind: "boekjaar", label: year, start: `${year}-01-01`, end: `${year}-12-31` }],
    extraction: { status: "gereed", extractor: "fixture", extractor_version: "1", item_count: 2,
      empty_count: 0, reason: null, started_at: now, finished_at: now },
  });
  const first = "88888888-8888-4888-8888-888888888881";
  const second = "88888888-8888-4888-8888-888888888882";
  // Per fase de lijst: eerste bezig, beide gereed (tussenmeting), tweede bezig, beide gereed.
  const phases = [
    [report(first, "2024", run("a2", "bezig")), report(second, "2025", run("b1", "gereed", 1))],
    [report(first, "2024", run("a2", "gereed", 2)), report(second, "2025", run("b1", "gereed", 1))],
    [report(first, "2024", run("a2", "gereed", 2)), report(second, "2025", run("b2", "bezig"))],
    [report(first, "2024", run("a2", "gereed", 2)), report(second, "2025", run("b2", "gereed", 4))],
  ];
  let phase = 0;
  let busyCalls = 0;
  const search = { id: "99999999-9999-4999-8999-999999999999", status: "gereed", provider: "claude",
    started_at: now, finished_at: now, reason: null, cli_version: null, model: null, periods: [], candidates: [] };
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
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
    if (path === `${path0}/company-data`) return route.fulfill({ json: { datasets: [], import_available: false } });
    if (path.endsWith("/marktimports")) return route.fulfill({ json: { begrippen: 0, feiten: 0, taak: null } });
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

// 4. Nieuw aandeel: handmatige invoer houdt een zoekfout (502) uit; daarna verstuurt Aandeel
// aanmaken alleen de gekozen, niet-primaire notering en bij een US-notering de opgehaalde MIC.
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
  let searches = 0;
  let unlocks = 0;
  const saves = [];
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const { pathname: path, searchParams } = new URL(request.url());
    const method = request.method();
    if (path === "/api/v1/auth/unlock" && method === "POST") {
      unlocks++;
      return route.fulfill({ status: 204 });
    }
    if (!unlocks) return route.fulfill({ status: 401, json: { detail: "Niet ontgrendeld" } });
    if (path === "/api/v1/securities" && method === "GET") return route.fulfill({ json: [] });
    if (path === "/api/v1/securities/search") return ++searches === 1
      ? route.fulfill({ status: 502, json: { detail: "De leverancier gaf geen bruikbaar antwoord." } })
      : route.fulfill({ json: { matches } });
    if (path === "/api/v1/securities/search/mic" && method === "GET") {
      saves.push(searchParams.get("code"));
      return route.fulfill({ json: { mic: "XNAS" } });
    }
    if (path === "/api/v1/securities" && method === "POST") {
      saves.push(request.postDataJSON().listings[0].exchange);
      return route.fulfill({ status: 201, json: security(securityId, "Voorbeeld Holding NV") });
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
  // Handmatige invoer blijft staan als een volgende zoekopdracht mislukt.
  await main.getByRole("button", { name: "Gegevens zelf invullen" }).click();
  await main.getByLabel("Onderneming", { exact: true }).fill("Handmatig BV");
  await main.getByLabel("Ticker", { exact: true }).fill("HAND");
  await query.fill("Voorbeeld");
  await search.click();
  await expect(main.getByRole("alert")).toContainText("Vul het formulier hieronder handmatig in.", timeout);
  await expect(main.getByLabel("Onderneming", { exact: true })).toHaveValue("Handmatig BV");
  await expect(main.getByLabel("Ticker", { exact: true })).toHaveValue("HAND");

  // De aanmaakaanvraag bevat alleen de gekozen notering met haar EODHD-code.
  await search.click();
  await main.getByRole("button", { name: "1 andere notering tonen" }).click();
  await main.getByRole("radio", { name: "VBF, Frankfurt, USD (Voorbeeld Holding NV)" }).check();
  await main.getByRole("button", { name: "Deze notering gebruiken" }).click();
  const posted = page.waitForRequest((request) => request.method() === "POST" &&
    new URL(request.url()).pathname === "/api/v1/securities");
  await main.getByRole("button", { name: "Aandeel aanmaken" }).click();
  const created = (await posted).postDataJSON();
  expect(created.listings.map(({ exchange, symbol, currency, provider_identifiers }) =>
    ({ exchange, symbol, currency, provider_identifiers }))).toEqual([{ exchange: "XFRA", symbol: "VBF", currency: "USD",
    provider_identifiers: [{ provider: "eodhd", code: "VBF.F", valid_from: today, valid_until: null }] }]);
  await page.waitForURL(`**/aandelen/${securityId}`);
  expect(saves).toEqual(["XFRA"]);

  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto(`${base}/aandelen/nieuw`);
  await query.fill("Voorbeeld");
  await search.click();
  await main.getByRole("radio", { name: "VBHY, Verenigde Staten, USD (Voorbeeld Holding NV ADR)" }).check();
  await main.getByRole("button", { name: "Deze notering gebruiken" }).click();
  const summary = main.locator(".create-summary");
  for (const width of [1280, 375]) {
    await page.setViewportSize({ width, height: 900 });
    await expect(summary).toContainText("VBHY · Verenigde Staten (MIC volgt bij aanmaken) · USD · koerseenheid 1");
    await expect(main.getByLabel("Beurs (MIC)", { exact: true })).toBeHidden();
  }
  await main.getByRole("button", { name: "Aandeel aanmaken" }).click();
  await page.waitForURL(`**/aandelen/${securityId}`);
  expect(saves).toEqual(["XFRA", "VBHY.US", "XNAS"]);
  // Laatste proef: de nabootsing blijft staan tot de browser sluit, zodat het geopende dossier
  // geen echte API bereikt.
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
  await listingChoice(page);
  console.log("GESLAAGD nieuw aandeel: invoer overleeft 502; aanmaken gebruikt de gekozen notering en haalt ontbrekende MIC op");
} catch (error) {
  console.log(`MISLUKT ${error.message.split("\n").slice(0, 3).join(" ")}`);
  process.exitCode = 1;
  const main = page.getByRole("main");
  console.log(`MAIN ${(await main.innerText().catch(() => "")).replace(/\s*\n\s*/g, " | ")}`);
  console.log(`PNG ${(await page.screenshot({ fullPage: true })).toString("base64")}`);
} finally {
  await browser.close();
}
