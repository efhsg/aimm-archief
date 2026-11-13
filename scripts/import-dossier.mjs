// De bestaande browser-state.mjs levert browser en sessie. Alleen expliciete UI-acties
// importeren of bevestigen; de controles lezen lokale HTTP-contracten.
import assert from "node:assert/strict";

export default async function importDossier(page, flags, expect) {
  const dry = flags.includes("--dry");
  const reloadOnly = flags.includes("--reload");
  const securityId = process.env.IMPORT_SECURITY_ID;
  const base = `/api/v1/securities/${securityId}`;
  const origin = process.env.E2E_BASE_URL;
  const requests = [];
  const elapsed = [];
  const started = new Map();
  page.on("request", (request) => {
    if (request.method() === "POST" && request.url().includes("/imports/")) {
      requests.push(new URL(request.url()).pathname);
      started.set(request, Date.now());
      console.log("IMPORT POST " + new URL(request.url()).pathname);
    }
  });
  page.on("response", (response) => {
    const start = started.get(response.request());
    if (start) {
      const ms = Date.now() - start;
      elapsed.push(ms);
      console.log(`LOOPTIJD ${new URL(response.url()).pathname} ${ms} ms HTTP ${response.status()}`);
    }
  });
  const get = async (path) => {
    // Alleen Chromium kent E2E_WEB_TARGET; fetch deelt de browser-origin en sessie.
    const response = await page.evaluate(async (path) => {
      const answer = await fetch(path);
      return { status: answer.status, body: await answer.text() };
    }, path);
    assert.equal(response.status, 200, response.body);
    return JSON.parse(response.body);
  };
  const screenshot = async (label) => console.log(`SCREENSHOT ${label} ${(await page.screenshot({ fullPage: true })).toString("base64")}`);
  const state = async (label) => {
    const value = { calendar: await get(base + "/fiscal-calendar"), snapshots: await get(base + "/snapshots"),
      confirmation: await get(base + "/confirmation") };
    console.log(`LOCAL ${label} ${JSON.stringify(value)}`);
    return value;
  };

  await page.goto(`${origin}/aandelen/${securityId}`);
  const section = page.getByRole("region", { name: "Bedrijfsdata", exact: true });
  const confirmation = page.getByRole("region", { name: "Bevestiging", exact: true });
  await section.getByRole("table").waitFor();
  await confirmation.getByLabel("Boekjaarkalender").waitFor();
  if (reloadOnly) {
    await expect(confirmation.getByRole("option", { name: "Periode 2025", exact: true })).toBeAttached();
    await screenshot("herstart");
    assert.equal(requests.length, 0);
    console.log("HERSTART: lokale status, kalender en rapportages; nul importrequests");
    return;
  }
  const initial = await get(base);
  assert.deepEqual(initial.listings.flatMap((l) => l.provider_identifiers).map((i) => i.provider), ["eodhd"]);
  const before = await state("voor-import");
  assert.equal(before.calendar.calendar.length, 0);
  assert.equal(before.calendar.proposals.length, 0);
  await expect(confirmation).toContainText("nog geen bruikbare ESEF-jaarperioden");
  await screenshot("leeg-voorbereiding");

  const all = section.getByRole("button", { name: "Alle bedrijfsdata importeren", exact: true });
  const runAll = async () => {
    await all.click();
    await expect(section).toContainText("Afgehandeld: 5 van 5", { timeout: 900_000 });
    await expect(all).toBeEnabled({ timeout: 900_000 });
    console.log("UITKOMSTEN " + (await section.innerText()).replaceAll("\n", " | "));
  };
  if (dry) {
    await all.click();
    await expect(section).toContainText("Importeren…");
    for (const button of await section.getByRole("button").all()) await expect(button).toBeDisabled();
    await screenshot("voortgang");
    await expect(section).toContainText("Afgehandeld: 5 van 5", { timeout: 180_000 });
    await expect(all).toBeEnabled();
    assert.equal(requests.length, 4);
    assert(elapsed.some((ms) => ms > 30_000), "35s-antwoord door echte rewrite ontbreekt");
    await expect(section).toContainText("Leveranciersfout");
    await expect(section).toContainText("Geen geldige ESEF-identifier");
    await screenshot("deels-mislukt");
    const count = requests.length;
    await section.getByRole("button", { name: "Mislukte onderdelen opnieuw proberen: div", exact: true }).click();
    await expect(all).toBeEnabled({ timeout: 120_000 });
    assert.deepEqual(requests.slice(count), [base + "/imports/eodhd/div"]);
    await screenshot("div-hersteld");
  }

  // De link opent alleen de bestaande zoekactie; eerst Zoeken, dan expliciet Bevestigen.
  await section.getByRole("link", { name: "Rapportage-identiteit zoeken", exact: true }).click();
  const identity = page.getByRole("region", { name: "Rapportage-identiteit", exact: true });
  await expect(identity.getByRole("button", { name: "Zoeken", exact: true })).toBeVisible();
  const preSearch = await get(base);
  assert(!preSearch.listings.flatMap((l) => l.provider_identifiers).some((i) => i.provider === "esef"));
  await screenshot("identiteit-voor-zoeken");
  await identity.getByRole("button", { name: "Zoeken", exact: true }).click();
  await identity.getByText("724500C9GNBV20UYRX36", { exact: false }).first().waitFor({ timeout: 60_000 });
  await identity.getByRole("radio", { name: "724500C9GNBV20UYRX36 kiezen", exact: true }).check();
  await identity.getByRole("button", { name: "Bevestigen", exact: true }).click();
  await expect(identity).toContainText("rapportage-identiteit bevestigd", { timeout: 60_000 });
  await expect(section.getByRole("link", { name: "Rapportage-identiteit zoeken", exact: true })).toHaveCount(0);
  await screenshot("identiteit-bevestigd");

  await runAll();
  await expect(section).toContainText("De afgesproken import is afgerond.");
  assert.deepEqual((await get(base + "/fiscal-calendar")).calendar, []);
  assert.deepEqual(await get(base + "/snapshots"), before.snapshots);
  await screenshot("vijf-uitkomsten");
  await section.getByRole("link", { name: "Gegevens controleren", exact: true }).click();
  const calendar = confirmation.getByLabel("Boekjaarkalender");
  const proposal = calendar.locator("form").filter({ hasText: "2024-12-30 tot en met 2025-12-28" });
  await expect(proposal).toBeVisible({ timeout: 30_000 });
  const preConfirm = await state("voor-kalenderbevestiging");
  assert.equal(preConfirm.calendar.calendar.length, 0);
  await proposal.getByLabel("Boekjaarlabel").fill("2025");
  await proposal.getByRole("button", { name: "Periode bevestigen", exact: true }).click();
  await expect(confirmation.getByRole("option", { name: "Periode 2025", exact: true })).toBeAttached({ timeout: 30_000 });
  const after = await state("na-kalenderbevestiging");
  const period = after.calendar.calendar.find((p) => p.label === "2025");
  assert.equal(period.eodhd_key, null);
  assert(period.source.includes("23719"));
  assert.equal(period.start, "2024-12-30");
  assert.equal(period.end, "2025-12-28");
  assert.deepEqual(after.snapshots, before.snapshots);
  const revenue = after.confirmation.rows.find((r) => r.concept === "netto_omzet" && r.period_label === "2025");
  assert(revenue.values.some((v) => v.source === "esef" && Number(v.value) === 92352000000));
  await confirmation.getByLabel("Toon").selectOption("2025");
  // Ook de kalenderlacunes noemen netto_omzet; selecteer de benoemde combinatie.
  const row = confirmation.getByRole("listitem", {
    name: "netto_omzet boekjaar 2025 (2024-12-30 t/m 2025-12-28)", exact: true,
  });
  const esefValue = row.getByRole("listitem").filter({ hasText: /^ESEF / }).locator(".mono");
  await expect(esefValue).toHaveText(/^92\.352\.000\.000(?:,0+)? EUR$/);
  const shownRevenue = (await esefValue.innerText()).replace(/ EUR$/, "").replaceAll(".", "").replace(",", ".");
  assert.equal(Number(shownRevenue), 92352000000);
  await screenshot("kalender-omzet");
  const prior = await get(base + "/company-data");
  const repeatedReports = page.waitForResponse((response) =>
    response.request().method() === "POST" && new URL(response.url()).pathname === base + "/imports/esef");
  await runAll();
  const repeated = await (await repeatedReports).json();
  assert(repeated.outcomes.length > 0);
  assert(repeated.outcomes.every((outcome) => outcome.record === null && outcome.error === null));
  assert.deepEqual(await get(base + "/fiscal-calendar"), after.calendar);
  assert.deepEqual(await get(base + "/snapshots"), before.snapshots);
  assert.deepEqual((await get(base + "/company-data")).datasets.map((d) => d.last_success?.fetched_at),
    prior.datasets.map((d) => d.last_success?.fetched_at));
  await screenshot("herhaling-actueel");

  if (dry) {
    const count = requests.length;
    // Verbroken verbinding: eerst een lokale GET; een oude levering blijft onbekend.
    let statusReads = 0;
    await page.route("**/company-data", async (route) => {
      statusReads++;
      await route.fulfill({ status: 503, headers: { "X-Request-ID": "fixture" },
        json: { detail: "Gecontroleerde statusleesfout" } });
    });
    await page.route("**/imports/eodhd/eod", (route) => route.abort("connectionreset"));
    await all.click();
    await expect(section).toContainText("Uitkomst onbekend");
    await expect(section).toContainText("De database is tijdelijk niet beschikbaar.");
    assert(statusReads > 0);
    assert.equal(requests.length, count + 1);
    await expect(all).toBeDisabled();
    await screenshot("onbekend-statusleesfout");
    await page.unroute("**/company-data");
    await section.getByRole("button", { name: "Status opnieuw lezen", exact: true }).first().click();
    await expect(all).toBeEnabled();
    await expect(section).toContainText("Uitkomst onbekend");
    assert.equal(requests.length, count + 1);
    await page.unroute("**/imports/eodhd/eod");
    for (const status of [409, 401]) {
      const count = requests.length;
      await page.route("**/imports/eodhd/eod", (route) => route.fulfill({
        status, headers: { "X-Request-ID": "fixture" }, json: { detail: "Er loopt al een import" },
      }));
      await all.click();
      if (status === 409) {
        await expect(section).toContainText("Er loopt al een import");
        await expect(section).toContainText("niet uitgevoerd");
        await screenshot("409-stopt");
        await section.getByRole("button", { name: "Status opnieuw lezen", exact: true }).first().click();
        await expect(all).toBeEnabled();
      } else {
        await page.getByRole("button", { name: "Ontgrendelen", exact: true }).waitFor();
        await screenshot("401-ontgrendelen");
      }
      assert.equal(requests.length, count + 1);
      await page.unroute("**/imports/eodhd/eod");
    }
    const beforeReload = requests.length;
    await page.reload();
    await page.getByRole("region", { name: "Bedrijfsdata", exact: true }).getByRole("table").waitFor();
    assert.equal(requests.length, beforeReload);
    await screenshot("herladen-geen-hervatting");

    // Aanvullend leeg register, met een geldige fixture-identiteit maar zonder kalender.
    // Dit extra dossier hoort alleen bij de droge proef; er zijn geen EODHD-datarequests.
    const created = await page.evaluate(async (data) => {
      const answer = await fetch("/api/v1/securities", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
      });
      return { status: answer.status, body: await answer.text() };
    }, {
        company_name: "Lege fixture", name: "Lege fixture", isin: "NL0010273215", share_class: "Gewoon",
        listings: [{ exchange: "XAMS", symbol: "LEEG", currency: "EUR", quote_unit: "1",
          provider_identifiers: [{ provider: "esef", code: "724500LEEG00000000X1", valid_from: "2026-01-01" }] }],
    });
    assert.equal(created.status, 201, created.body);
    const emptyId = JSON.parse(created.body).id;
    await page.goto(`${origin}/aandelen/${emptyId}`);
    const emptySection = page.getByRole("region", { name: "Bedrijfsdata", exact: true });
    await emptySection.getByRole("table").waitFor();
    await emptySection.getByRole("button", { name: "Alle bedrijfsdata importeren", exact: true }).click();
    await expect(emptySection).toContainText("Het register gaf geen rapportages");
    const emptyCalendar = await get(`/api/v1/securities/${emptyId}/fiscal-calendar`);
    assert.deepEqual(emptyCalendar.calendar, []);
    assert.deepEqual(emptyCalendar.proposals, []);
    await expect(page.getByRole("region", { name: "Bevestiging", exact: true }))
      .toContainText("nog geen bruikbare ESEF-jaarperioden");
    console.log("LEEG REGISTER: kalender en voorstellen leeg; geen geslaagde import");
    await screenshot("leeg-register");
  }
  console.log("IMPORT BROWSER GESLAAGD");
}
