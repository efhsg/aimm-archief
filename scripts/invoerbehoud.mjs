// Invoerbehoud in Chromium voor scripts/verify-invoerbehoud.sh, met een nagebootste API
// (page.route; geen verzoek bereikt een echte API). Overgenomen uit de verwijderde
// Playwright-tests notes-lock.ts en document-reader.ts, beperkt tot:
// 1. onopgeslagen notitietekst overleeft een 401 (poll en opslag) en het opnieuw
//    ontgrendelen, ook als het herlezen daarna mislukt en bij Opnieuw proberen;
// 2. een open blok in Bevestiging met een documentwaarde houdt zijn invoer bij een mislukte
//    herlezing en bij Opnieuw proberen, en verstuurt daarna precies die invoer;
// 3. een open waarnemingsblok onder Nodig verhuist naar Aanvullend als een nieuw bevestigd
//    boekjaar zijn jaarstand aanvullend maakt (R6-F2), en houdt zijn invoer; gebeurt dat
//    tijdens het opslaan, dan loopt de opslag door, blijft het blok bezet en verwerkt de
//    server precies één opslagverzoek (R7-F1); Sluiten biedt dan vóór en na het verhuizen geen
//    Verwerpen, en de waarneming staat daarna eenmaal onder Aanvullend (R8-F1).
// 4. een nieuwe analyse met HTTP 503 op de herlezing daarna: getoonde ouder is de verzonden
//    ouder, de snapshotkeuze blijft tijdens "Bezig…" staan, en primaire knop en melding over
//    een later snapshot volgen de serververgelijking uit het POST-antwoord.
// Draait in de e2e-image in het stacknetwerk, via stdin:
//   docker compose run --rm -T --no-deps e2e node --input-type=module -
// Uitvoer: "GESLAAGD <proef>" per proef, of "MISLUKT <fout>" met "MAIN" en "PNG <base64>".
import { chromium, expect } from "@playwright/test";

const base = process.env.E2E_BASE_URL;
const target = process.env.E2E_WEB_TARGET;
const args = target ? [`--host-resolver-rules=MAP ${new URL(base).host} ${target}`] : [];
const timeout = { timeout: 10_000 };
const now = "2026-11-12T10:00:00Z";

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
    extraction: { status: "bezig", extractor: "fixture", extractor_version: "1", item_count: null,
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
    if (path === `${path0}/company-data`) return route.fulfill({ json: { datasets: [], import_available: false } });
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
      automatic: false, usable: false, attention: "Het jaarverslag wijkt af van ESEF. Kies welke waarde telt.", derived_value: null,
    }],
  };
  let failing = false;
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === path0) return route.fulfill({ json: security(securityId, "Leestest") });
    if (path === `${path0}/company-data`) return route.fulfill({ json: { datasets: [], import_available: false } });
    if (path === `${path0}/notes` || path === `${path0}/documents`) return route.fulfill({ json: [] });
    if (path === `${path0}/fiscal-calendar`) {
      return route.fulfill({ json: { calendar: [], proposals: [], missing: [], quarter_proposals: [] } });
    }
    if (path === `${path0}/confirmation`) return failing
      ? route.fulfill({ status: 503, json: { detail: "Niet beschikbaar" } })
      : route.fulfill({ json: data });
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

// 3. Toon "Alles" onder Nodig, een open blok voor de pensioenverplichtingen einde 2024; het
// bevestigen van boekjaar 2025 maakt die stand aanvullend en die van 2025 nodig. De opslag
// van de waarneming wacht op het bevestigen van het boekjaar.
async function regroup(page) {
  const securityId = "66666666-6666-4666-8666-666666666666";
  const path0 = `/api/v1/securities/${securityId}`;
  const documentId = "77777777-7777-4777-8777-777777777777";
  const document = {
    id: documentId, security_id: securityId, filename: "jaarverslag-2024.pdf", media_type: "application/pdf",
    size_bytes: 1, sha256: "c".repeat(64), added_at: now, source_type: "jaarverslag", source_description: null,
    withdrawn_at: null, origins: [], figures: null, extraction: null,
  };
  const observation = {
    id: "88888888-8888-4888-8888-888888888888", concept: "pensioenverplichtingen", period_kind: "boekjaar",
    period_label: "2024", period_start: "2024-01-01", period_end: "2024-12-29", value: "123000000", unit: "bedrag",
    currency: "EUR", document_id: documentId, document_security_id: securityId, filename: document.filename,
    media_type: "application/pdf", position: 7, location: "jaarverslag-2024.pdf, pagina 7", reason: "Groepproef",
    recorded_at: now, disputed: null, withdrawn_at: null, withdrawal_reason: null, figure: null,
  };
  const fy2024 = { kind: "boekjaar", label: "2024", start: "2024-01-01", end: "2024-12-29" };
  const fy2025 = { kind: "boekjaar", label: "2025", start: "2024-12-30", end: "2025-12-28" };
  const pension = (period, required) => ({
    concept: "pensioenverplichtingen", required, unit: "bedrag", period: null, on_date: period.end,
    period_label: period.label, status: "ontbrekend", reason: "Geen bron levert een waarde", choice_needed: false,
    values: [], withdrawn: [], current_choice: null, history: [], notice: null, checks: [], blocked: null,
    block_lifted: null, automatic: false, usable: false, attention: "Leg een waarneming vast.", derived_value: null,
  });
  const before = {
    calendar: [{ ...fy2024, source: "esef" }], missing_sources: [], gaps: [], source_rule: "esef-leidend-1",
    checks: [], rows: [pension(fy2024, true)],
  };
  const after = {
    ...before, calendar: [{ ...fy2024, source: "esef" }, { ...fy2025, source: "esef" }],
    rows: [pension(fy2024, false), pension(fy2025, true)],
  };
  // Na de opslag telt de jaarstand 2024, aanvullend, met de documentwaarde.
  const stored2024 = {
    ...pension(fy2024, false), status: "één bron", reason: null, usable: true, attention: null,
    values: [{ source: "document", value: "123000000", unit: "bedrag", currency: "EUR", origin: observation.id,
      source_path: observation.location, disputed: null, observation, choosable: true }],
  };
  let confirmed = false;
  let saved = false;
  const posts = [];
  let release;
  const held = new Promise((resolve) => { release = resolve; });
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (path === path0) return route.fulfill({ json: security(securityId, "Groeptest") });
    if (path === `${path0}/company-data`) return route.fulfill({ json: { datasets: [], import_available: false } });
    if (path === `${path0}/notes`) return route.fulfill({ json: [] });
    if (path === `${path0}/documents`) return route.fulfill({ json: [document] });
    if (path === `${path0}/observations` && request.method() === "POST") {
      posts.push(request.postDataJSON());
      await held;
      saved = true;
      return route.fulfill({ status: 201, json: observation });
    }
    if (path === `${path0}/fiscal-calendar` && request.method() === "POST") {
      confirmed = true;
      return route.fulfill({ status: 201, json: { ...fy2025, source: "esef" } });
    }
    if (path === `${path0}/fiscal-calendar`) {
      const stored = (periods) => periods.map((period) => ({
        ...period, company_id: securityId, eodhd_key: null, recorded_at: now,
      }));
      return route.fulfill({ json: confirmed
        ? { calendar: stored(after.calendar), proposals: [], missing: [], quarter_proposals: [] }
        : { calendar: stored(before.calendar), missing: [], quarter_proposals: [],
          proposals: [{ label: "2025", start: fy2025.start, end: fy2025.end, report_ids: ["24000"] }] } });
    }
    if (path === `${path0}/confirmation`) {
      if (!confirmed) return route.fulfill({ json: before });
      return route.fulfill({ json: saved ? { ...after, rows: [stored2024, after.rows[1]] } : after });
    }
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });

  await page.goto(`${base}/aandelen/${securityId}#bevestiging`);
  const part = page.getByRole("region", { name: "Bevestiging", exact: true });
  const needed = part.getByRole("table", { name: "Nodig voor fundamentele analyse", exact: true });
  const additional = part.getByRole("table", { name: "Aanvullende gegevens", exact: true });
  const row2024 = /^pensioenverplichtingen op 2024-12-29/;
  await part.getByLabel("Toon", { exact: true }).first().selectOption("alles");
  await needed.getByRole("row", { name: row2024 })
    .getByRole("button", { name: "Waarneming vastleggen", exact: true }).click();
  const block = part.getByRole("form", { name: "Waarneming vastleggen", exact: true });
  await block.getByLabel("Waarde (bedrag)", { exact: true }).fill("123000000");
  await block.getByLabel("Document", { exact: true }).selectOption(documentId);
  await block.getByLabel("Pagina", { exact: true }).fill("7");
  await block.getByLabel("Valuta", { exact: true }).fill("EUR");
  await block.getByLabel("Reden", { exact: true }).fill("Groepproef");
  // De opslag loopt; de server houdt het antwoord vast.
  await block.getByRole("button", { name: "Opslaan", exact: true }).click();
  await expect(block.getByRole("button", { name: "Bezig…", exact: true })).toBeDisabled(timeout);
  await expect.poll(() => posts.length, timeout).toBe(1);
  // Sluiten tijdens de opslag: geen Verwerpen, alleen Blijven; het blok houdt zijn invoer.
  const noDiscard = async (table) => {
    // Onder Aanvullend valt de regel buiten Toon; dan sluit de knop in de melding van het blok.
    await table.getByRole("button", { name: "Sluiten", exact: true }).click();
    const question = page.getByRole("dialog", { name: "Opslag loopt", exact: true });
    await expect(question).toBeVisible(timeout);
    await expect(question.getByRole("button", { name: "Verwerpen", exact: true })).toHaveCount(0);
    await question.getByRole("button", { name: "Blijven", exact: true }).click();
    await expect(question).toHaveCount(0, timeout);
    await expect(block.getByLabel("Waarde (bedrag)", { exact: true })).toHaveValue("123000000", timeout);
  };
  await noDiscard(needed);

  await part.getByRole("button", { name: "1 boekjaar bevestigen", exact: true }).click();
  await expect(part.getByText("Nodig: 0 van 1 tellen · Aanvullend: 0 van 1 tellen")).toBeVisible(timeout);
  // De oude jaarstand staat niet meer onder Nodig; daar staat alleen 2025.
  await expect(needed.getByRole("row", { name: row2024 })).toHaveCount(0, timeout);
  await expect(needed.getByRole("row", { name: /^pensioenverplichtingen op 2025-12-28/ })).toBeVisible(timeout);
  // Het open blok staat onder Aanvullend, met de invoer.
  await expect(additional.getByRole("form", { name: "Waarneming vastleggen", exact: true })).toBeVisible(timeout);
  await expect(block.getByLabel("Waarde (bedrag)", { exact: true })).toHaveValue("123000000", timeout);
  await expect(block.getByLabel("Reden", { exact: true })).toHaveValue("Groepproef", timeout);
  // Na het verhuizen is de opslag niet afgebroken en is een tweede opslag niet mogelijk.
  const moved = additional.getByRole("form", { name: "Waarneming vastleggen", exact: true });
  await expect(moved.getByRole("button", { name: "Bezig…", exact: true })).toBeDisabled(timeout);
  await expect(moved.getByLabel("Waarde (bedrag)", { exact: true })).toBeDisabled(timeout);
  await noDiscard(additional);
  release();
  await expect(part.getByRole("status").filter({ hasText: "Waarneming vastgelegd: pensioenverplichtingen 123.000.000 EUR." }))
    .toBeVisible(timeout);
  await expect(block).toHaveCount(0, timeout);
  await expect(part.getByText("Nodig: 0 van 1 tellen · Aanvullend: 1 van 1 tellen")).toBeVisible(timeout);
  await part.getByLabel("Toon", { exact: true }).nth(1).selectOption("alles");
  const row = additional.getByRole("row", { name: row2024 });
  await expect(row).toHaveCount(1, timeout);
  await expect(row).toContainText("telt in een nieuw snapshot");
  await expect(needed.getByRole("row", { name: row2024 })).toHaveCount(0, timeout);
  expect(posts).toHaveLength(1);
  expect(posts[0]).toMatchObject({
    concept: "pensioenverplichtingen", period: "2024", value: "123000000", currency: "EUR",
    document_id: documentId, position: 7, reason: "Groepproef",
  });
  await page.unrouteAll({ behavior: "ignoreErrors" });
}

// 4. Nieuwe analyse in Analyse met een mislukte herlezing na de opslag (bugfix
// analyse-herlezing-na-opslag): de getoonde ouder is de verzonden ouder (R8-F1), de keuzelijst
// houdt tijdens "Bezig…" het verzonden snapshot (R4-F2), en na een nieuwe analyse blijven
// primaire knop en snapshotmelding kloppen als de snapshotlezing mislukt (R8-F2).
async function analysis(page) {
  const securityId = "99999999-9999-4999-8999-999999999999";
  const path0 = `/api/v1/securities/${securityId}`;
  const id = (n) => `aaaaaaaa-aaaa-4aaa-8aaa-${String(n).padStart(12, "0")}`;
  const snap = (day, hour) => ({ id: id(100 + day), peildatum: `2026-11-${day}`, vastgelegd: `2026-11-${day}T${hour}:00:00Z` });
  const [s21, s24, s25, s27] = [snap(21, 10), snap(24, 10), snap(25, 10), snap(27, 10)];
  const listed = (later, ...items) => items.map((item) => ({ ...item, later_dan_nieuwste_analyse: later.includes(item) }));
  const summary = (nummer, snapshot, ouder) => ({
    id: id(nummer), nummer, tijdstip: `2026-11-27T0${nummer}:00:00Z`, snapshot_id: snapshot.id,
    snapshot_peildatum: snapshot.peildatum, snapshot_vastgelegd: snapshot.vastgelegd, rekenversie: 5, modelzone: {},
    koersdatum: snapshot.peildatum, p0: "10", valuta: "EUR", q: "0.1", verkoopmethode: null, koopgrens: {}, irr: {},
    q_bij_p0: "gehaald", ouder_nummer: ouder ?? null, gewijzigde_aannames: [], uitkomst: null, keuze: null,
  });
  const detail = (head) => ({
    samenvatting: head, effect_id: securityId, snapshot_id: head.snapshot_id, ouder_id: null, rekenversie: 5,
    contractversie: "1", methode: {}, h: 5, n: 10, eigenvermogenskosten: "0.08", p0_bron: {}, opening: {},
    openingsherkomst: {}, omgekeerde_toets: {}, gewogen_omslagmultiple: null, gewogen_multiplemaat: null,
    omslag_k_e: null, k_e_zoekinterval: null, k_e_zoekinterval_bron: null, stress: null, p_fcfe_toets: null,
    houdgrens: {}, houdprijs: {}, modelzone: {}, zonevergelijking: null, uitkeringsrendement: {}, gevoeligheden: {},
    scenarios: [], multiples: { historie: [], kw_band: {}, ev_band: {}, laatste_jaar: null, bij_p0: {}, op_h: {} },
    invoerverschillen: [], effect: [], aanbevelingen: [], beslissingen: [],
  });
  const r5 = summary(5, s21);
  let runs = [r5];
  let snapshots = listed([], s21);
  let runsFail = false;
  let snapshotsFail = false;
  let snapshotReads = 0;
  let answer = null;
  let hold = null;
  const posts = [];
  const known = new Map([[r5.id, r5]]);
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const unavailable = { status: 503, json: { detail: "Database niet beschikbaar" } };
    if (path === path0) return route.fulfill({ json: security(securityId, "Analysetest") });
    if (path === `${path0}/analyses` && request.method() === "POST") {
      posts.push(request.postDataJSON());
      if (hold) await hold;
      const made = answer;
      known.set(made.id, made);
      return route.fulfill({ status: 201, json: { ...made, snapshots } });
    }
    if (path === `${path0}/analyses`) return route.fulfill(runsFail ? unavailable : { json: runs });
    if (path === `${path0}/analyses/snapshots`) {
      snapshotReads++;
      return route.fulfill(snapshotsFail ? unavailable : { json: snapshots });
    }
    const run = known.get(path.slice(`${path0}/analyses/`.length));
    if (run) return route.fulfill({ json: detail(run) });
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });

  await page.goto(`${base}/aandelen/${securityId}#analyse/${r5.id}`);
  const region = page.locator("#analyse");
  const heading = (n) => region.getByRole("heading", { name: `Analyse nr. ${n}`, exact: true });
  const open = region.getByRole("button", { name: "Nieuwe analyse" });
  const report = region.getByRole("button", { name: "Rapport maken" });
  const panel = region.getByRole("form", { name: "Nieuwe analyse" });
  const parent = panel.getByLabel("Aannames van");
  const snapshot = panel.getByLabel("Snapshot");
  const make = panel.getByRole("button", { name: "Analyse maken" });
  const unread = region.getByRole("alert").filter({ hasText: "niet opnieuw gelezen" });
  const notice = region.getByRole("note");
  // Zonder later snapshot is Rapport maken primair.
  await expect(heading(5)).toBeVisible(timeout);
  await expect(report).toHaveClass(/btn-primary/, timeout);
  await expect(open).not.toHaveClass(/btn-primary/);

  // R8-F1: nr. 6 wordt gemaakt, de herlezing van de analyselijst geeft 503.
  await open.click();
  runsFail = true;
  answer = summary(6, s21, 5);
  await make.click();
  await expect(heading(6)).toBeVisible(timeout);
  await expect(unread).toContainText("Analyses niet opnieuw gelezen", timeout);
  await open.click();
  await expect(parent).toHaveValue(id(6), timeout);
  await expect(panel).toContainText("aannames van nr. 6");

  // R4-F2: tijdens de POST ververst de snapshotlijst met 24 november bovenaan.
  await expect(snapshot).toHaveValue(s21.id, timeout);
  let release;
  hold = new Promise((resolve) => { release = resolve; });
  answer = summary(7, s21, 6);
  snapshots = listed([s24], s24, s21);
  await make.click();
  await expect(panel.getByRole("button", { name: "Bezig…" })).toBeVisible(timeout);
  const reads = snapshotReads;
  await unread.getByRole("button", { name: "Opnieuw proberen" }).click();
  await expect.poll(() => snapshotReads, timeout).toBeGreaterThan(reads);
  await expect(snapshot.locator("option").first()).toHaveAttribute("value", s24.id, timeout);
  await expect(snapshot).toBeDisabled();
  await expect(snapshot).toHaveValue(s21.id);
  hold = null;
  release();
  await expect(heading(7)).toBeVisible(timeout);
  expect(posts).toEqual([
    { ouder_id: id(5), snapshot_id: s21.id },
    { ouder_id: id(6), snapshot_id: s21.id },
  ]);

  // Een geslaagde herlezing toont de nieuwste lijst: 27 november is later vastgelegd.
  runsFail = false;
  runs = [summary(7, s21, 6), summary(6, s21, 5), r5];
  snapshots = listed([s24, s25, s27], s27, s25, s24, s21);
  await unread.getByRole("button", { name: "Opnieuw proberen" }).click();
  await expect(unread).toHaveCount(0, timeout);
  await expect(notice).toContainText("27 nov 2026", timeout);

  // R8-F2: een variant op 25 november; alleen de snapshotlezing geeft 503.
  await open.click();
  await snapshot.selectOption(s25.id);
  snapshotsFail = true;
  answer = summary(8, s25, 7);
  snapshots = listed([s27], s27, s25, s24, s21);
  await make.click();
  await expect(heading(8)).toBeVisible(timeout);
  await expect(unread).toContainText("Toegelaten snapshots niet opnieuw gelezen", timeout);
  await expect(notice).toContainText("Snapshot 27 nov 2026 is later vastgelegd", timeout);
  await expect(open).toHaveClass(/btn-primary/);
  await expect(report).not.toHaveClass(/btn-primary/);
  expect(posts[2]).toEqual({ ouder_id: id(7), snapshot_id: s25.id });

  // Een variant op 27 november zelf: de vorige lijst noemt 27 november nog later, de server niet
  // meer. Zonder later snapshot is Rapport maken primair, ook als de snapshotlezing mislukt.
  await open.click();
  await snapshot.selectOption(s27.id);
  answer = summary(9, s27, 8);
  snapshots = listed([], s27, s25, s24, s21);
  await make.click();
  await expect(heading(9)).toBeVisible(timeout);
  await expect(unread).toContainText("Toegelaten snapshots niet opnieuw gelezen", timeout);
  await expect(notice).toHaveCount(0, timeout);
  await expect(report).toHaveClass(/btn-primary/);
  await expect(open).not.toHaveClass(/btn-primary/);
  await page.unrouteAll({ behavior: "ignoreErrors" });
}

const browser = await chromium.launch({ args });
const page = await browser.newPage();
try {
  await notes(page);
  console.log("GESLAAGD notitie: tekst overleeft 401, ontgrendelen en mislukte herlezing");
  await confirmation(page);
  console.log("GESLAAGD bevestiging: open blok houdt invoer bij mislukte herlezing en Opnieuw proberen");
  await regroup(page);
  console.log("GESLAAGD indeling: open blok verhuist met invoer naar Aanvullend na een nieuw boekjaar, ook tijdens het opslaan; geen Verwerpen tijdens de opslag; één opslagverzoek");
  await analysis(page);
  console.log("GESLAAGD analyse: ouder, snapshotkeuze, primaire knop en melding kloppen bij 503 op de herlezing na opslag");
} catch (error) {
  console.log(`MISLUKT ${error.message.split("\n").slice(0, 3).join(" ")}`);
  process.exitCode = 1;
  const main = page.getByRole("main");
  console.log(`MAIN ${(await main.innerText().catch(() => "")).replace(/\s*\n\s*/g, " | ")}`);
  console.log(`PNG ${(await page.screenshot({ fullPage: true })).toString("base64")}`);
} finally {
  await browser.close();
}
