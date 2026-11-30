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
// 5. verwijderen van een analyse of snapshot op 375 px (snapshot-analyse-verwijderen): het open
//    blok past in de breedte; een intussen opgeslagen variant laat na bevestiging alles staan en
//    het nieuwe blok noemt haar; na verwijderen lezen Snapshots, Analyse en overzicht opnieuw, en
//    lijst, open detail en verwijderkop tonen hetzelfde opgeschoven nummer (R1-F2, R1-F4).
// 6. een document verwijderen (document-volledig-verwijderen): een gepauzeerd DELETE na
//    intrekken van de enige keuze in een ander tabblad geeft 409 en het blok noemt één
//    waarneming en één ingetrokken keuze; herbevestigen verwijdert. Bij een ingetrokken
//    document trekt het keuzelabel in Bevestiging een oudere keuze uit Geschiedenis in; de
//    nieuwere keuze blijft gelden; terug in Documenten toont het open blok direct de actuele
//    aantallen en Definitief verwijderen; het blok past op 375 px.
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
    gevolgen: unused, extraction: { status: "bezig", extractor: "fixture", extractor_version: "1", item_count: null,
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
    withdrawn_at: null, origins: [], figures: null, extraction: null, gevolgen: unused,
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

// 5. A (nr. 1) op snapshot 1, haar variant B (nr. 2) en losse C (nr. 3) op snapshot 2. De
// nagebootste API wist zoals de server: de analyse of het snapshot met alle varianten, of 409
// met de actuele lijst als de bevestigde ID's afwijken; nummers tellen de overgebleven runs.
async function deletion(page) {
  const securityId = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
  const path0 = `/api/v1/securities/${securityId}`;
  const id = (n) => `cccccccc-cccc-4ccc-8ccc-${String(n).padStart(12, "0")}`;
  const s1 = { id: id(101), reference_date: "2026-06-30" };
  const s2 = { id: id(102), reference_date: "2026-09-30" };
  const [a, b, c, d] = [id(1), id(2), id(3), id(4)];
  let snaps, runs, deletes, reads;
  const reset = () => {
    snaps = [s2, s1];
    runs = [{ id: a, snapshot: s1, ouder: null }, { id: b, snapshot: s2, ouder: a },
      { id: c, snapshot: s2, ouder: null }];
    deletes = [];
    reads = { snapshots: 0, latest: 0 };
  };
  const nummer = (runId) => runs.findIndex((run) => run.id === runId) + 1;
  const summary = (run) => {
    const n = nummer(run.id);
    return {
      id: run.id, nummer: n, tijdstip: `2026-11-27T0${n}:00:00Z`, snapshot_id: run.snapshot.id,
      snapshot_peildatum: run.snapshot.reference_date, snapshot_vastgelegd: `${run.snapshot.reference_date}T10:00:00Z`,
      rekenversie: 5, modelzone: {}, koersdatum: run.snapshot.reference_date, p0: "10", valuta: "EUR", q: "0.1",
      verkoopmethode: null, koopgrens: {}, irr: {}, q_bij_p0: "gehaald",
      ouder_nummer: run.ouder ? nummer(run.ouder) : null, gewijzigde_aannames: [], uitkomst: null, keuze: null,
    };
  };
  const detail = (run) => ({
    samenvatting: summary(run), effect_id: securityId, snapshot_id: run.snapshot.id, ouder_id: run.ouder,
    rekenversie: 5, contractversie: "1", methode: {}, h: 5, n: 10, eigenvermogenskosten: "0.08", p0_bron: {},
    opening: {}, openingsherkomst: {}, omgekeerde_toets: {}, gewogen_omslagmultiple: null, gewogen_multiplemaat: null,
    omslag_k_e: null, k_e_zoekinterval: null, k_e_zoekinterval_bron: null, stress: null, p_fcfe_toets: null,
    houdgrens: {}, houdprijs: {}, modelzone: {}, zonevergelijking: null, uitkeringsrendement: {}, gevoeligheden: {},
    scenarios: [], multiples: { historie: [], kw_band: {}, ev_band: {}, laatste_jaar: null, bij_p0: {}, op_h: {} },
    invoerverschillen: [], effect: [], aanbevelingen: [], beslissingen: [],
  });
  const snapshot = (snap) => ({
    id: snap.id, reference_date: snap.reference_date, catalog_version: 1, outcome: "volledig", deviations: 0,
    recorded_at: `${snap.reference_date}T10:00:00Z`,
  });
  // De gekozen runs met al hun varianten, in nummervolgorde.
  const dependents = (chosen) => {
    const ids = new Set(chosen);
    for (let grown = true; grown;) {
      grown = false;
      for (const run of runs) if (run.ouder && ids.has(run.ouder) && !ids.has(run.id)) { ids.add(run.id); grown = true; }
    }
    return runs.filter((run) => ids.has(run.id));
  };
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.pathname;
    if (path === path0) return route.fulfill({ json: security(securityId, "Verwijdertest") });
    if (request.method() === "DELETE") {
      const [, kind, itemId] = path.slice(path0.length).split("/");
      const meant = kind === "snapshots" ? runs.filter((run) => run.snapshot.id === itemId).map((run) => run.id) : [itemId];
      const going = dependents(meant);
      const confirmed = url.searchParams.getAll("analyses").sort();
      if (JSON.stringify(going.map((run) => run.id).sort()) !== JSON.stringify(confirmed)) {
        return route.fulfill({ status: 409, json: { detail: "Gewijzigd", analyses: going.map((run) => ({ id: run.id, nummer: nummer(run.id) })) } });
      }
      deletes.push(path);
      runs = runs.filter((run) => !going.includes(run));
      if (kind === "snapshots") snaps = snaps.filter((snap) => snap.id !== itemId);
      return route.fulfill({ status: 204 });
    }
    if (path === `${path0}/snapshots`) {
      reads.snapshots++;
      return route.fulfill({ json: snaps.map(snapshot) });
    }
    const snap = snaps.find((item) => path === `${path0}/snapshots/${item.id}`);
    if (snap) {
      if (snap === snaps[0]) reads.latest++;
      return route.fulfill({ json: { ...snapshot(snap), values: [], source_rule: null, completeness: [] } });
    }
    if (path === `${path0}/analyses`) return route.fulfill({ json: [...runs].reverse().map(summary) });
    if (path === `${path0}/analyses/snapshots`) {
      return route.fulfill({ json: snaps.map((item) => ({ id: item.id, peildatum: item.reference_date,
        vastgelegd: `${item.reference_date}T10:00:00Z`, later_dan_nieuwste_analyse: false })) });
    }
    const run = runs.find((item) => path === `${path0}/analyses/${item.id}`);
    if (run) return route.fulfill({ json: detail(run) });
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });
  await page.setViewportSize({ width: 375, height: 800 });
  const fits = () => page.evaluate(() => document.documentElement.scrollWidth === window.innerWidth);
  const analyse = page.locator("#analyse");
  const heading = (n) => analyse.getByRole("heading", { name: `Analyse nr. ${n}`, exact: true });

  // Een intussen opgeslagen variant D van A: na de eerste bevestiging staat alles nog.
  reset();
  await page.goto(`${base}/aandelen/${securityId}#analyse/${a}`);
  await expect(heading(1)).toBeVisible(timeout);
  await analyse.getByRole("button", { name: "Verwijderen", exact: true }).click();
  const block = analyse.getByRole("dialog", { name: "Analyse nr. 1 verwijderen?" });
  await expect(block).toContainText("Analyse nr. 1 en 2 verdwijnen, met hun aanbevelingen en beslissingen.", timeout);
  await expect(block).toContainText("Dit kan niet ongedaan worden gemaakt.");
  expect(await fits()).toBe(true);
  runs.push({ id: d, snapshot: s2, ouder: a });
  await block.getByRole("button", { name: "Definitief verwijderen" }).click();
  await expect(block.getByRole("alert")).toContainText("er is niets verwijderd. Bevestig opnieuw.", timeout);
  await expect(block).toContainText("Analyse nr. 1, 2 en 4 verdwijnen");
  expect(deletes).toEqual([]);
  expect(runs.map((run) => run.id)).toEqual([a, b, c, d]);
  expect(await fits()).toBe(true);
  const snapshotReads = reads.snapshots;
  await block.getByRole("button", { name: "Definitief verwijderen" }).click();
  await expect(analyse.getByRole("status").filter({ hasText: "Analyse nr. 1, 2 en 4 zijn verwijderd" })).toBeVisible(timeout);
  expect(runs.map((run) => run.id)).toEqual([c]);
  await expect(heading(1)).toBeVisible(timeout);
  await expect.poll(() => reads.snapshots, timeout).toBeGreaterThan(snapshotReads);
  console.log("GESLAAGD verwijderen: 375 px past; variant intussen opgeslagen laat alles staan en het nieuwe blok noemt haar; Snapshots leest opnieuw");

  // Open C (nr. 3), verwijder snapshot 1 in Snapshots, terug naar Analyse: overal nr. 1.
  reset();
  await page.goto("about:blank");
  await page.goto(`${base}/aandelen/${securityId}#analyse/${c}`);
  await expect(heading(3)).toBeVisible(timeout);
  await page.evaluate(() => { window.location.hash = "snapshots"; });
  const snapshots = page.locator("#snapshots");
  await snapshots.getByRole("button", { name: "30 jun 2026" }).click();
  const card = snapshots.getByRole("article", { name: "Snapshot 30 jun 2026" });
  await card.getByRole("button", { name: "Verwijderen", exact: true }).click();
  const snapBlock = card.getByRole("dialog");
  await expect(snapBlock).toContainText("Analyse nr. 1 en 2 gaan mee, met hun aanbevelingen en beslissingen.", timeout);
  expect(await fits()).toBe(true);
  const latestReads = reads.latest;
  await snapBlock.getByRole("button", { name: "Definitief verwijderen" }).click();
  await expect(snapshots.getByRole("status").filter({ hasText: "Snapshot 30 jun 2026 is verwijderd, met analyse nr. 1 en 2" })).toBeVisible(timeout);
  await expect(snapshots.getByRole("button", { name: "30 jun 2026" })).toHaveCount(0);
  await expect.poll(() => reads.latest, timeout).toBeGreaterThan(latestReads);
  await page.evaluate((runId) => { window.location.hash = `analyse/${runId}`; }, c);
  await expect(heading(1)).toBeVisible(timeout);
  await expect(heading(3)).toHaveCount(0);
  // Op 375 px toont de lijst kaarten; de tabel blijft in de DOM.
  const listed = analyse.locator('.analysis-runs-list a[aria-current="location"]');
  await expect(listed).toHaveAttribute("href", `#analyse/${c}`, timeout);
  await expect(listed.locator(".mono")).toHaveText("1");
  await expect(analyse.locator(".analysis-runs-list li")).toHaveCount(1);
  const table = analyse.locator(".analysis-runs-table a");
  await expect(table).toHaveCount(1);
  await expect(table).toHaveAttribute("aria-label", "Analyse nr. 1");
  await expect(table).toHaveAttribute("href", `#analyse/${c}`);
  await analyse.getByRole("button", { name: "Verwijderen", exact: true }).click();
  await expect(analyse.getByRole("dialog", { name: "Analyse nr. 1 verwijderen?" }))
    .toContainText("Analyse nr. 1 verdwijnt", timeout);
  expect(await fits()).toBe(true);
  expect(deletes).toEqual([`${path0}/snapshots/${s1.id}`]);
  console.log("GESLAAGD verwijderen: na snapshot 1 tonen lijst, open detail en verwijderkop van C nr. 1; overzicht leest opnieuw");
  await page.unrouteAll({ behavior: "ignoreErrors" });
}

// 6. Eén document met één waarneming op netto-omzet 2025; keuzes op die waarneming (document)
// of op EODHD. De nagebootste API beslist zoals de server: een niet-ingetrokken keuze op de
// waarneming houdt tegen (200, intrekken); anders 409 bij intrekken of te lage aantallen.
async function documentDeletion(page) {
  const securityId = "dddddddd-dddd-4ddd-8ddd-dddddddddddd";
  const path0 = `/api/v1/securities/${securityId}`;
  const documentId = "eeeeeeee-eeee-4eee-8eee-000000000001";
  const observationId = "eeeeeeee-eeee-4eee-8eee-000000000002";
  const period = { kind: "boekjaar", label: "2025", start: "2024-12-30", end: "2025-12-28" };
  const label = "keuze voor Netto-omzet 2025";
  let state;
  const choice = (id, source, recordedAt) => ({
    id, concept: "netto_omzet", period_kind: "boekjaar", period_label: "2025", period_start: period.start,
    period_end: period.end, value: source === "document" ? "1000" : "2000", unit: "bedrag", currency: "EUR", source,
    origin: source === "document" ? observationId : "levering", source_path: "pad", reason: "Proefkeuze",
    recorded_at: recordedAt, withdrawn_at: null, withdrawal_reason: null, expired: false,
  });
  const own = () => state.choices.filter((item) => item.source === "document");
  const gevolgen = () => {
    const active = own().filter((item) => !item.withdrawn_at);
    return { uitkomst: active.length ? "intrekken" : "verwijderen", waarnemingen: 1,
      ingetrokken_keuzes: own().length - active.length,
      tegenhouders: active.map((item) => ({ soort: "keuze", id: item.id, begrip: "netto_omzet", periode: "2025",
        peildatum: null, analysenummer: null })) };
  };
  const documentJson = () => ({
    id: documentId, security_id: securityId, filename: "proef.txt", media_type: "text/plain", size_bytes: 1,
    sha256: "d".repeat(64), added_at: now, source_type: "jaarverslag", source_description: null,
    withdrawn_at: state.withdrawn, origins: [], figures: null, extraction: null, gevolgen: gevolgen(),
  });
  const observation = {
    id: observationId, concept: "netto_omzet", period_kind: "boekjaar", period_label: "2025",
    period_start: period.start, period_end: period.end, value: "1000", unit: "bedrag", currency: "EUR",
    document_id: documentId, document_security_id: securityId, filename: "proef.txt", media_type: "text/plain",
    position: 1, location: "proef.txt, passage 1", reason: "Proef", recorded_at: now, disputed: null,
    withdrawn_at: null, withdrawal_reason: null, figure: null,
  };
  const confirmation = () => {
    const active = state.choices.filter((item) => !item.withdrawn_at);
    const current = active.at(-1) ?? null;
    const value = (source, amount, origin, found) => ({ source, value: amount, unit: "bedrag", currency: "EUR",
      origin, source_path: "pad", disputed: null, observation: found, choosable: true });
    return {
      calendar: [{ ...period, source: "esef" }], missing_sources: [], gaps: [], source_rule: "esef-leidend-1", checks: [],
      rows: [{
        concept: "netto_omzet", required: true, unit: "bedrag", period, on_date: null, period_label: "2025",
        status: current ? "bevestigd" : "conflict", reason: null, choice_needed: !current,
        values: [value("eodhd", "2000", "levering", null), value("document", "1000", observationId, observation)],
        withdrawn: [], current_choice: current, history: state.choices.filter((item) => item !== current),
        notice: null, checks: [], blocked: null, block_lifted: null, automatic: false, usable: Boolean(current),
        attention: current ? null : "Kies welke waarde telt.", derived_value: null,
      }],
    };
  };
  const context = page.context();
  await context.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.pathname;
    const method = request.method();
    if (path === path0) return route.fulfill({ json: security(securityId, "Documenttest") });
    if (path === `${path0}/company-data`) return route.fulfill({ json: { datasets: [], import_available: false } });
    if (path === `${path0}/notes`) return route.fulfill({ json: [] });
    if (path === `${path0}/fiscal-calendar`) {
      return route.fulfill({ json: { calendar: [], proposals: [], missing: [], quarter_proposals: [] } });
    }
    if (path === `${path0}/documents`) return route.fulfill({ json: state.present ? [documentJson()] : [] });
    if (path === `${path0}/confirmation`) return route.fulfill({ json: confirmation() });
    const withdrawn = state.choices.find((item) => path === `${path0}/choices/${item.id}/withdrawal`);
    if (withdrawn && method === "POST") {
      state.withdrawals.push(withdrawn.id);
      Object.assign(withdrawn, { withdrawn_at: now, withdrawal_reason: request.postDataJSON().reason });
      return route.fulfill({ json: withdrawn });
    }
    if (path === `${path0}/documents/${documentId}` && method === "DELETE") {
      state.deletes.push(Object.fromEntries(url.searchParams));
      if (state.pause) await state.pause;
      const current = gevolgen();
      if (current.uitkomst === "intrekken") {
        state.withdrawn ??= now;
        return route.fulfill({ json: { ...documentJson(), tegenhouders: current.tegenhouders } });
      }
      const asked = url.searchParams;
      if (asked.get("uitkomst") !== "verwijderen" || Number(asked.get("waarnemingen")) < current.waarnemingen ||
          Number(asked.get("ingetrokken_keuzes")) < current.ingetrokken_keuzes) {
        return route.fulfill({ status: 409, json: { detail: "Gewijzigd", gevolgen: current } });
      }
      state.present = false;
      return route.fulfill({ status: 204 });
    }
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });
  const fits = (on) => on.evaluate(() => document.documentElement.scrollWidth === window.innerWidth);
  const documents = (on) => on.getByRole("region", { name: "Documenten", exact: true });
  const openBlock = async (on) => {
    const part = documents(on);
    await part.getByRole("button", { name: "proef.txt", exact: true }).click();
    await part.getByRole("button", { name: "Verwijderen", exact: true }).click();
    return part.getByRole("dialog");
  };
  // Het keuzelabel opent in Bevestiging Keuze intrekken van precies die keuze.
  const withdrawByLabel = async (on, block) => {
    await block.getByRole("link", { name: label, exact: true }).click();
    const form = on.getByRole("region", { name: "Bevestiging", exact: true })
      .getByRole("form", { name: "Keuze intrekken", exact: true });
    await form.getByLabel("Reden", { exact: true }).fill("Ingetrokken via het label");
    await form.getByRole("button", { name: "Opslaan", exact: true }).click();
    await expect(form).toHaveCount(0, timeout);
  };

  // Gepauzeerd DELETE; in een ander tabblad gaat de enige keuze eruit.
  let release;
  state = { present: true, withdrawn: null, deletes: [], withdrawals: [],
    choices: [choice("ffffffff-ffff-4fff-8fff-000000000001", "document", now)],
    pause: new Promise((resolve) => { release = resolve; }) };
  await page.goto(`${base}/aandelen/${securityId}#documenten`);
  const block = await openBlock(page);
  await expect(block).toContainText(`Niet te verwijderen: ${label} gebruikt het nog.`, timeout);
  await block.getByRole("button", { name: "Intrekken", exact: true }).click();
  await expect.poll(() => state.deletes.length, timeout).toBe(1);
  const other = await context.newPage();
  await other.goto(`${base}/aandelen/${securityId}#documenten`);
  await withdrawByLabel(other, await openBlock(other));
  await other.close();
  expect(state.withdrawals).toEqual([state.choices[0].id]);
  release();
  state.pause = null;
  await expect(block.getByRole("alert")).toContainText("er is niets gewijzigd. Bevestig opnieuw.", timeout);
  await expect(block).toContainText("met 1 waarneming en 1 ingetrokken keuze erop");
  expect(state.present).toBe(true);
  expect(state.withdrawn).toBe(null);
  await block.getByRole("button", { name: "Definitief verwijderen", exact: true }).click();
  await expect(documents(page).getByRole("status")
    .filter({ hasText: "proef.txt is verwijderd, met 1 waarneming en 1 ingetrokken keuze." })).toBeVisible(timeout);
  expect(state.present).toBe(false);
  expect(state.deletes.at(-1)).toEqual({ uitkomst: "verwijderen", waarnemingen: "1", ingetrokken_keuzes: "1" });
  console.log("GESLAAGD document: gepauzeerd DELETE na intrekken elders geeft 409 zonder verwijderen; herbevestigen verwijdert");

  // Een ingetrokken document; een oudere keuze op de waarneming staat in Geschiedenis en houdt
  // tegen, de nieuwere EODHD-keuze telt.
  const older = choice("ffffffff-ffff-4fff-8fff-000000000002", "document", "2026-11-01T10:00:00Z");
  const newer = choice("ffffffff-ffff-4fff-8fff-000000000003", "eodhd", "2026-11-02T10:00:00Z");
  state = { present: true, withdrawn: now, deletes: [], withdrawals: [], choices: [older, newer], pause: null };
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("about:blank");
  await page.goto(`${base}/aandelen/${securityId}#documenten`);
  const again = await openBlock(page);
  await expect(again).toContainText("Het document is al ingetrokken.", timeout);
  await expect(again.getByRole("button", { name: "Intrekken", exact: true })).toBeDisabled();
  expect(await fits(page)).toBe(true);
  await withdrawByLabel(page, again);
  expect(state.withdrawals).toEqual([older.id]);
  await expect(page.getByRole("region", { name: "Bevestiging", exact: true }).getByRole("status"))
    .toContainText("Keuze ingetrokken.", timeout);
  expect(newer.withdrawn_at).toBe(null);
  // Terug naar Documenten: het open blok leest opnieuw en biedt direct verwijderen (R2-F2).
  await page.evaluate(() => { window.location.hash = "documenten"; });
  const last = documents(page).getByRole("dialog");
  await expect(last).toContainText("met 1 waarneming en 1 ingetrokken keuze erop", timeout);
  await expect(last.getByRole("link", { name: label, exact: true })).toHaveCount(0);
  expect(await fits(page)).toBe(true);
  await last.getByRole("button", { name: "Definitief verwijderen", exact: true }).click();
  await expect.poll(() => state.present, timeout).toBe(false);
  expect(newer.withdrawn_at).toBe(null);
  expect(confirmation().rows[0].current_choice?.id).toBe(newer.id);
  console.log("GESLAAGD document: keuzelabel trekt de oudere keuze in Geschiedenis in, de nieuwere blijft; 375 px past");
  await context.unrouteAll({ behavior: "ignoreErrors" });
  await page.setViewportSize({ width: 1280, height: 800 });
}

const browser = await chromium.launch({ args });
const page = await (await browser.newContext()).newPage();
try {
  await notes(page);
  console.log("GESLAAGD notitie: tekst overleeft 401, ontgrendelen en mislukte herlezing");
  await confirmation(page);
  console.log("GESLAAGD bevestiging: open blok houdt invoer bij mislukte herlezing en Opnieuw proberen");
  await regroup(page);
  console.log("GESLAAGD indeling: open blok verhuist met invoer naar Aanvullend na een nieuw boekjaar, ook tijdens het opslaan; geen Verwerpen tijdens de opslag; één opslagverzoek");
  await analysis(page);
  console.log("GESLAAGD analyse: ouder, snapshotkeuze, primaire knop en melding kloppen bij 503 op de herlezing na opslag");
  await deletion(page);
  await documentDeletion(page);
} catch (error) {
  console.log(`MISLUKT ${error.message.split("\n").slice(0, 3).join(" ")}`);
  process.exitCode = 1;
  const main = page.getByRole("main");
  console.log(`MAIN ${(await main.innerText().catch(() => "")).replace(/\s*\n\s*/g, " | ")}`);
  console.log(`PNG ${(await page.screenshot({ fullPage: true })).toString("base64")}`);
} finally {
  await browser.close();
}
