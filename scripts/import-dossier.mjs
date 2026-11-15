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
  const shoot = async (label, target) => console.log(`SCREENSHOT ${label} ${(await target.screenshot()).toString("base64")}`);
  // Het dossier toont één onderdeel tegelijk: open eerst het tabblad (de naam kan een aantal
  // openstaande punten bevatten).
  const tabs = page.getByRole("navigation", { name: "Onderdelen van het dossier", exact: true });
  const tab = async (name) => {
    const link = tabs.getByRole("link", { name: new RegExp(`^${name}`) });
    await link.click();
    await expect(link).toHaveAttribute("aria-current", "page");
  };
  // Een link in een onderdeel opent het tabblad en zet de focus aan het begin daarvan.
  const focused = async (id, label) => {
    await expect(tabs.getByRole("link", { name: new RegExp(`^${label}`) })).toHaveAttribute("aria-current", "page");
    await expect(page.locator(`#${id}`)).toBeFocused();
    console.log(`TABBLAD ${label}: geopend met focus`);
  };
  // Beeld van één onderdeel op 1280 en 375 px, licht en donker, voor de vergelijking met de
  // artboards. Op 375 px: geen horizontale overloop van de pagina, en met `box` ook een beeld
  // na scrollen van die tabel naar rechts. Daarna weer 1280 px licht.
  const views = async (label, target, box) => {
    for (const width of [1280, 375]) {
      await page.setViewportSize({ width, height: 800 });
      for (const scheme of ["light", "dark"]) {
        await page.emulateMedia({ colorScheme: scheme });
        const name = `${label}-${width}-${scheme === "light" ? "licht" : "donker"}`;
        if (width === 375) {
          assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `horizontale overloop: ${name}`);
        }
        await target.scrollIntoViewIfNeeded();
        await shoot(name, target);
        if (width === 375 && box) {
          await box.evaluate((element) => { element.scrollLeft = element.scrollWidth; });
          assert(await box.evaluate((element) => element.scrollLeft > 0), `tabel scrolt niet: ${name}`);
          await shoot(`${name}-rechts`, target);
          await box.evaluate((element) => { element.scrollLeft = 0; });
        }
      }
    }
    await page.setViewportSize({ width: 1280, height: 720 });
    await page.emulateMedia({ colorScheme: "light" });
    console.log(`BEELD ${label}: 1280 en 375 px, licht en donker${box ? ", tabel op 375 px ook naar rechts" : ""}; geen horizontale overloop`);
  };
  // Het blok Inrichten: de huidige stap als "stap <n> <badge>", of null zonder blok.
  const overview = page.getByRole("region", { name: "Overzicht", exact: true });
  const steps = overview.getByRole("list", { name: "Inrichten", exact: true });
  const stand = async () => {
    if (await steps.count() === 0) return null;
    const items = await steps.getByRole("listitem").all();
    const current = [];
    for (const [index, item] of items.entries()) {
      if (await item.getAttribute("aria-current") === "step") current.push(`stap ${index + 1} ${await item.locator(".badge").innerText()}`);
    }
    return current.join(", ");
  };
  // Controleert de stand (null: geen blok, wel Kerncijfers), print één regel en maakt een
  // screenshot op 1280 px licht. Bij "nu" heeft alleen de huidige stap de primaire knop;
  // bij "geblokkeerd" heeft het blok geen knop.
  const inrichten = async (label, expected) => {
    await tab("Overzicht");
    if (expected === null) {
      await expect(steps).toHaveCount(0, { timeout: 30_000 });
      await expect(overview.getByRole("table", { name: "Kerncijfers", exact: true })).toBeVisible({ timeout: 30_000 });
      console.log(`INRICHTEN ${label} geen blok`);
    } else {
      await expect.poll(stand, { timeout: 30_000 }).toMatch(expected);
      const value = await stand();
      const number = Number(/^stap (\d)/.exec(value)[1]);
      await expect(overview).toContainText(`stap ${number} van 5`);
      const primary = steps.locator(".btn-primary");
      if (value.endsWith(" nu")) {
        await expect(primary).toHaveCount(1);
        await expect(steps.locator('li[aria-current="step"] .btn-primary')).toHaveCount(1);
      } else await expect(primary).toHaveCount(0);
      console.log(`INRICHTEN ${label} ${value}`);
    }
    await screenshot(`inrichten-${label}`);
    if (expected !== null) await views(`blok-${label}`, steps.locator(".."));
  };
  // Koers en Dividend in het Overzicht (redesign D). Droog: alleen dat beide kaarten er staan.
  // Live: Koers toont slotkoers en datum van de laatste koers uit `eod`, Dividend per
  // kalenderjaar van de ex-datum de som van `amount` uit `div` voor de vijf volledige jaren vóór
  // dit jaar, en de lijn gebruikt de hoogte van de grafiek.
  const market = async () => {
    const price = overview.getByRole("region", { name: "Koers", exact: true });
    const dividend = overview.getByRole("region", { name: "Dividend", exact: true });
    await expect(price).toBeVisible();
    await expect(dividend).toBeVisible();
    if (dry) {
      console.log("MARKT droog: kaarten Koers en Dividend staan in het Overzicht");
      return;
    }
    const listing = initial.listings[0].id;
    const eod = await get(`${base}/listings/${listing}/company-data/eod`);
    const div = await get(`${base}/listings/${listing}/company-data/div`);
    const closes = eod.prices.filter((item) => item.close !== null).sort((a, b) => a.trade_date.localeCompare(b.trade_date));
    const last = closes.at(-1);
    assert(last, "geen slotkoers in eod");
    await expect(price.locator(".price-close")).toBeVisible({ timeout: 30_000 });
    const shown = await page.evaluate(([close, day]) => ({
      close: Number(close).toLocaleString("nl-NL", { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
      day: new Date(`${day}T12:00:00`).toLocaleDateString("nl-NL", { dateStyle: "medium" }),
    }), [last.close, last.trade_date]);
    await expect(price.locator(".price-close")).toHaveText(shown.close);
    await expect(price).toContainText(`slotkoers ${shown.day}`);
    console.log(`KOERS ${shown.close} slotkoers ${shown.day}; eod laatste ${last.trade_date} ${last.close}`);

    // De lijn: hoogste en laagste punt binnen 15% van de plothoogte van de rand
    // (plot van y 8 tot 144 in de SVG van 170 hoog, zoals in dossier-market.tsx).
    const points = (await price.locator("svg path").getAttribute("d")).split(/[ML]/).filter(Boolean)
      .map((point) => Number(point.trim().split(" ")[1]));
    const room = 0.15 * (144 - 8);
    assert(points.length > 1 && points.every(Number.isFinite), "koerslijn zonder punten");
    assert(Math.min(...points) <= 8 + room && Math.max(...points) >= 144 - room,
      `koerslijn vult de hoogte niet: y ${Math.min(...points)} tot ${Math.max(...points)}`);
    console.log(`KOERSLIJN ${points.length} punten, y ${Math.min(...points)} tot ${Math.max(...points)} (plot 8 tot 144)`);

    const thisYear = Number(new Intl.DateTimeFormat("en", { timeZone: "Europe/Amsterdam", year: "numeric" }).format(new Date()));
    const sums = new Map();
    for (const action of div.capital_actions) {
      const year = Number(action.ex_date.slice(0, 4));
      if (action.kind !== "dividend" || year < thisYear - 5 || year >= thisYear) continue;
      const key = `${year} ${action.currency}`;
      const total = sums.has(key) ? sums.get(key) : 0;
      sums.set(key, total === null || action.amount === null ? null : total + Number(action.amount));
    }
    const expected = [...sums].sort(([a], [b]) => a.localeCompare(b));
    const rows = dividend.getByRole("list", { name: "Dividend per jaar", exact: true }).getByRole("listitem");
    await expect(rows).toHaveCount(expected.length);
    const currencies = new Set(expected.map(([key]) => key.split(" ")[1]));
    for (const [index, [key, total]] of expected.entries()) {
      const [year, currency] = key.split(" ");
      const row = rows.nth(index);
      await expect(row.locator(".mono").first()).toHaveText(year);
      const text = (await row.locator(".num").innerText()).trim();
      if (total === null) assert(text.startsWith("—"), `${key}: verwacht onbekend, getoond ${text}`);
      else {
        const value = Number(text.split(" ")[0].replaceAll(".", "").replace(",", "."));
        assert(Math.abs(value - total) < 0.00005 + 1e-9, `${key}: verwacht ${total}, getoond ${text}`);
      }
      if (currencies.size > 1) assert(text.endsWith(currency), `${key}: valuta ontbreekt in ${text}`);
      console.log(`DIVIDEND ${key}: div ${total}, getoond ${text}`);
    }
  };
  const state = async (label) => {
    const value = { calendar: await get(base + "/fiscal-calendar"), snapshots: await get(base + "/snapshots"),
      confirmation: await get(base + "/confirmation") };
    console.log(`LOCAL ${label} ${JSON.stringify(value)}`);
    return value;
  };

  await page.goto(`${origin}/aandelen/${securityId}#bedrijfsdata`);
  const section = page.getByRole("region", { name: "Bedrijfsdata", exact: true });
  const confirmation = page.getByRole("region", { name: "Bevestiging", exact: true });
  await section.getByRole("table").waitFor();
  await tab("Bevestiging");
  // Met een volledige kalender is het kalenderblok leeg: aanwezig, niet zichtbaar.
  await confirmation.getByLabel("Boekjaarkalender").first().waitFor({ state: "attached" });
  if (reloadOnly) {
    await expect(confirmation.getByRole("option", { name: "Boekjaar 2025", exact: true })).toBeAttached();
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
  await inrichten("voor-identiteit", /^stap 1 nu$/);
  // Zonder combinaties nergens "0 van 0".
  assert.equal(before.confirmation.rows.length, 0);
  const main = page.getByRole("main");
  await expect(main).not.toContainText("0 van 0");
  await expect(main).not.toContainText("bruikbaar 0 / 0");
  await screenshot("leeg-voorbereiding");

  // De statusregel van Bedrijfsdata (C1): alleen de opgeslagen stand, nooit een uitkomst van
  // een import die in deze sessie niet liep, en geen ISO-tijd of UUID in de gewone weergave.
  const statusLine = section.locator(".card-status .status-line");
  const iso = /\d{4}-\d{2}-\d{2}(T|\b)/;
  const uuid = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;
  const plain = async (label) => {
    // Een verborgen tabblad valt buiten getByRole; open Bedrijfsdata eerst.
    await tab("Bedrijfsdata");
    await expect(statusLine).toHaveText(/^(Ontbreekt: |Verouderd: |Alle datasets actueel)/, { timeout: 30_000 });
    await expect(section).not.toContainText("niet uitgevoerd");
    await expect(section).not.toContainText("Afgehandeld");
    const text = await section.textContent();
    assert(!iso.test(text), `ISO-datum in Bedrijfsdata (${label}): ${text}`);
    console.log(`BEDRIJFSDATA ${label}: ${await statusLine.textContent()}`);
  };
  if (dry) await plain("bij-openen");
  const all = section.getByRole("button", { name: "Alle bedrijfsdata importeren", exact: true });
  const runAll = async () => {
    await tab("Bedrijfsdata");
    await all.click();
    await expect(section).toContainText("Afgehandeld: 5 van 5", { timeout: 900_000 });
    await expect(all).toBeEnabled({ timeout: 900_000 });
    console.log("UITKOMSTEN " + (await section.innerText()).replaceAll("\n", " | "));
  };
  if (dry) {
    await tab("Bedrijfsdata");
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

  // Naar Gegevens in Inrichten opent alleen de bestaande zoekactie, zoals de link
  // "Rapportage-identiteit zoeken"; eerst Zoeken, dan expliciet Bevestigen.
  await tab("Bedrijfsdata");
  await expect(section.getByRole("link", { name: "Rapportage-identiteit zoeken", exact: true })).toBeVisible();
  await tab("Overzicht");
  await steps.getByRole("link", { name: "Naar Gegevens", exact: true }).click();
  await focused("gegevens", "Gegevens");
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
  // Na bevestigen blijft de juridische naam uit het zoekresultaat zichtbaar (Resultaat §3).
  await expect(identity.locator("dl.detail")).toContainText("Juridische naam");
  await expect(identity).not.toContainText("Niet opgeslagen; zichtbaar na opnieuw zoeken");
  await tab("Bedrijfsdata");
  await expect(section.getByRole("table")).toBeVisible();
  await expect(section.getByRole("link", { name: "Rapportage-identiteit zoeken", exact: true })).toHaveCount(0);
  await screenshot("identiteit-bevestigd");

  await runAll();
  await expect(section).toContainText("De afgesproken import is afgerond.");
  assert.deepEqual((await get(base + "/fiscal-calendar")).calendar, []);
  assert.deepEqual(await get(base + "/snapshots"), before.snapshots);
  await screenshot("vijf-uitkomsten");
  if (dry) {
    // Heropenen: geen samenvatting meer, de statusregel spreekt de geslaagde import niet tegen,
    // en een oudere mislukte poging (div) geeft geen foutregel. ESEF als één regel.
    await expect(statusLine).toHaveText(/^Alle datasets actueel · laatste import \d{1,2} \S+ \d{4}, \d{2}:\d{2}$/);
    await page.reload();
    await tab("Bedrijfsdata");
    await section.getByRole("table").waitFor();
    await plain("na-heropenen");
    await expect(statusLine).toHaveText(/^Alle datasets actueel · laatste import /);
    await expect(section).not.toContainText("Laatste poging mislukt");
    const esefRow = section.locator("tbody tr").last();
    await expect(esefRow).toContainText(/^ESEF/);
    // Het bereik loopt van het vroegste periodebegin tot het laatste periode-einde (fixtures:
    // drie boekjaren van 364 dagen tot 31 dec 2023, 29 dec 2024 en 28 dec 2025).
    await expect(esefRow).toContainText("2 jan 2023 – 28 dec 2025 · 3 rapportages");
    await expect(esefRow).not.toContainText("published");
    console.log("ESEF-REGEL " + (await esefRow.innerText()).replaceAll(/\s+/g, " "));
    // Nagebootste rapportages: een boekjaar van 53 weken met vergelijkende cijfers, en twee
    // rapportages met een ander begin en einde. Vergelijkende cijfers verlengen het bereik niet.
    // De echte stand via de browser-origin; de route vult alleen een vast antwoord in.
    const body = await get(base + "/reports");
    const esefRange = async (reports, expected) => {
      await page.route("**/reports", async (route) => {
        const imports = reports.map(([end], index) => ({ ...body.imports[index],
          report: { ...body.imports[index].report, period_end: end } }));
        const financials = reports.flatMap(([end, start, comparative], index) => [
          { ...body.financials[0], report_id: imports[index].report.source_id, provider_key: end, period_start: start },
          { ...body.financials[0], report_id: imports[index].report.source_id, provider_key: comparative[0],
            period_start: comparative[1] },
        ]);
        await route.fulfill({ json: { ...body, imports, financials } });
      });
      await page.reload();
      await tab("Bedrijfsdata");
      await section.getByRole("table").waitFor();
      await expect(esefRow).toContainText(expected);
      console.log("ESEF-REGEL " + (await esefRow.innerText()).replaceAll(/\s+/g, " "));
      await page.unroute("**/reports");
    };
    const week53 = ["2026-07-04", "2025-06-29", ["2025-06-28", "2024-06-30"]];
    await esefRange([week53], "29 jun 2025 – 4 jul 2026 · 1 rapportage");
    await esefRange([["2024-03-31", "2023-04-01", ["2023-03-31", "2022-04-01"]], week53],
      "1 apr 2023 – 4 jul 2026 · 2 rapportages");
    await page.reload();
    await tab("Bedrijfsdata");
    await section.getByRole("table").waitFor();
    await views("bedrijfsdata", section);
  }
  await inrichten("na-import", /^stap 3 nu$/);
  // Op 375 px donker: geen horizontale overloop van de pagina.
  await page.setViewportSize({ width: 375, height: 800 });
  await page.emulateMedia({ colorScheme: "dark" });
  await expect(overview).toContainText("stap 3 van 5");
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), "horizontale overloop op 375 px");
  await screenshot("inrichten-na-import-375-donker");
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.emulateMedia({ colorScheme: "light" });
  console.log("INRICHTEN na-import 375 px donker: geen horizontale overloop");
  await steps.getByRole("link", { name: "Naar Bevestiging", exact: true }).click();
  await focused("bevestiging", "Bevestiging");
  await tab("Bedrijfsdata");
  await section.getByRole("link", { name: "Gegevens controleren", exact: true }).click();
  await focused("bevestiging", "Bevestiging");
  const table = confirmation.getByRole("table", { name: "Boekjaarkalender", exact: true });
  // Het voorgestelde label komt van de API en staat al in het veld.
  await expect(table.getByRole("textbox", { name: "Boekjaarlabel 30 dec 2024 – 28 dec 2025", exact: true }))
    .toHaveValue("2025", { timeout: 30_000 });
  await views("kalendertabel", table.locator("xpath=ancestor::div[@aria-label='Boekjaarkalender'][1]"),
    table.locator("xpath=.."));
  const preConfirm = await state("voor-kalenderbevestiging");
  assert.equal(preConfirm.calendar.calendar.length, 0);
  const confirmYears = confirmation.getByRole("button", { name: /^\d+ boekja(ar|ren) bevestigen$/ });
  if (dry) await conflictInRow(preConfirm.calendar.proposals, base, confirmation);
  else await confirmYears.click();
  await expect(confirmation.getByRole("option", { name: "Boekjaar 2025", exact: true })).toBeAttached({ timeout: 30_000 });
  const after = await state("na-kalenderbevestiging");
  const period = after.calendar.calendar.find((p) => p.label === "2025");
  assert.equal(period.eodhd_key, null);
  assert(period.source.includes("23719"));
  assert.equal(period.start, "2024-12-30");
  assert.equal(period.end, "2025-12-28");
  assert.deepEqual(after.snapshots, before.snapshots);
  const revenue = after.confirmation.rows.find((r) => r.concept === "netto_omzet" && r.period_label === "2025");
  assert(revenue.values.some((v) => v.source === "esef" && Number(v.value) === 92352000000));
  await inrichten("na-kalender", /^stap [45] nu$/);
  // Toon staat standaard op het nieuwste boekjaar; de tabel toont alleen dat boekjaar (C3).
  await tab("Bevestiging");
  await expect(confirmation.getByLabel("Toon").locator("option:checked")).toHaveText("Boekjaar 2025");
  const combinations = confirmation.getByRole("table", { name: "Combinaties per begrip", exact: true });
  const shownRows = await combinations.locator("tbody > tr[aria-label]").evaluateAll((rows) =>
    rows.map((row) => row.getAttribute("aria-label")));
  assert(shownRows.length > 0 && shownRows.every((name) => name.includes(" boekjaar 2025 ")), `Toon 2025: ${shownRows}`);
  const row = combinations.getByRole("row", {
    name: "netto_omzet boekjaar 2025 (2024-12-30 t/m 2025-12-28)", exact: true,
  });
  // De ESEF-waarde uit de cel; de eenheid staat in de kop van de kaart als alle bedragen haar delen.
  const esefCell = row.locator('td[data-label="ESEF"]');
  const cellUnit = confirmation.locator(".card-h .card-unit");
  const shownValue = async () => `${await esefCell.innerText()}${await cellUnit.count() ? ` ${await cellUnit.innerText()}` : ""}`;
  const esefText = await shownValue();
  const esefMatch = /^(-?\d{1,3}(?:\.\d{3})*)(?:,0+)? (mln )?EUR$/.exec(esefText);
  assert(esefMatch, `ESEF-cel netto-omzet: ${esefText}`);
  assert.equal(Number(esefMatch[1].replaceAll(".", "")) * (esefMatch[2] ? 1_000_000 : 1), 92352000000);
  console.log(`BEVESTIGING netto-omzet 2025 ESEF ${esefText}; ${shownRows.length} regels, alle boekjaar 2025`);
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
  if (dry) await chooseInBlock();

  // Het eerste snapshot: daarna geen blok Inrichten meer, wel Kerncijfers.
  const snapshots = page.getByRole("region", { name: "Snapshots", exact: true });
  await tab("Snapshots");
  await snapshots.getByRole("button", { name: "Snapshot maken", exact: true }).click();
  await expect(snapshots.getByRole("status")).toContainText("Snapshot nieuw", { timeout: 60_000 });
  await inrichten("na-snapshot", null);
  // Het overzicht na het snapshot: geen tegels, Kerncijfers met een verloop per begrip, Te doen
  // en Dekking met "x van y bruikbaar" (gelijk aan het aantal cellen met ✓). Beelden op 1280
  // en 375 px, licht en donker, zonder horizontale overloop.
  await expect(main.getByRole("group", { name: "In één oogopslag" })).toHaveCount(0);
  await expect(main.locator(".tile")).toHaveCount(0);
  const trends = overview.getByRole("table", { name: "Kerncijfers", exact: true }).getByRole("img", { name: /^Verloop / });
  await expect(trends).toHaveCount(5);
  assert((await trends.first().locator("rect").count()) > 0, "geen staafjes bij netto-omzet");
  for (const trend of await trends.all()) console.log(`VERLOOP ${await trend.getAttribute("aria-label")}`);
  const todoCard = overview.getByRole("region", { name: "Te doen", exact: true });
  await expect(todoCard.getByRole("status")).toHaveCount(0, { timeout: 30_000 });
  await expect(todoCard).not.toContainText("is onbekend");
  console.log("TE DOEN " + (await todoCard.innerText()).replaceAll("\n", " | "));
  const coverageCard = overview.getByRole("region", { name: "Dekking van de gegevens", exact: true });
  await expect(coverageCard).toContainText(/\d+ van \d+ bruikbaar/, { timeout: 30_000 });
  const usable = Number(/(\d+) van \d+ bruikbaar/.exec(await coverageCard.innerText())[1]);
  assert.equal(await coverageCard.locator("table .mark-ok").count(), usable);
  console.log(`DEKKING ${usable} bruikbaar; gelijk aan het aantal cellen met ✓`);
  await market();
  await views("overzicht", overview);
  if (dry) await parts();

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
    await tab("Bedrijfsdata");
    await all.click();
    await expect(section).toContainText("Uitkomst onbekend");
    await expect(section).toContainText("De database is tijdelijk niet beschikbaar.");
    assert(statusReads > 0);
    // De laadregel: na een leesfout toont de tabel geen oude stand (bereik, ESEF of tijdstip).
    await expect(statusLine).toHaveText("Stand van de bedrijfsdata onbekend.");
    await expect(section.locator("tbody")).not.toContainText(/rapportages?|Nog niet geïmporteerd| – |\d{2}:\d{2}/);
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
    await tab("Bedrijfsdata");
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
    await page.goto(`${origin}/aandelen/${emptyId}#bedrijfsdata`);
    const emptySection = page.getByRole("region", { name: "Bedrijfsdata", exact: true });
    await emptySection.getByRole("table").waitFor();
    await emptySection.getByRole("button", { name: "Alle bedrijfsdata importeren", exact: true }).click();
    await expect(emptySection).toContainText("Het register gaf geen rapportages");
    const emptyCalendar = await get(`/api/v1/securities/${emptyId}/fiscal-calendar`);
    assert.deepEqual(emptyCalendar.calendar, []);
    assert.deepEqual(emptyCalendar.proposals, []);
    await tab("Bevestiging");
    await expect(page.getByRole("region", { name: "Bevestiging", exact: true }))
      .toContainText("nog geen bruikbare ESEF-jaarperioden");
    console.log("LEEG REGISTER: kalender en voorstellen leeg; geen geslaagde import");
    await screenshot("leeg-register");
    await rejectedAndEdited();
  }
  console.log("IMPORT BROWSER GESLAAGD");

  // Bevestiging (C3), droog: een waarneming vastleggen en kiezen via het blok onder de regel,
  // met Annuleren, de vraag bij onopgeslagen invoer en de beelden met een open keuzeblok;
  // daarna keuze en waarneming intrekken, zodat ESEF weer automatisch telt.
  async function chooseInBlock() {
    const added = await page.evaluate(async (path) => {
      const answer = await fetch(path, { method: "POST", headers: { "Content-Type": "text/plain; charset=utf-8" },
        body: "Jaarverslag 2025 (proef)\nNetto-omzet 92.000 mln EUR" });
      return { status: answer.status, body: await answer.text() };
    }, `${base}/documents?filename=jaarverslag-proef.txt&source_type=jaarverslag`);
    assert.equal(added.status, 201, added.body);
    const choices = [];
    const countChoice = (request) => {
      if (request.method() === "POST" && new URL(request.url()).pathname === `${base}/choices`) choices.push(request.url());
    };
    page.on("request", countChoice);
    await tab("Bevestiging");
    const quiet = async (button) => button.evaluate((element) => element.classList.contains("link"));
    const message = (text) => confirmation.getByRole("status").filter({ hasText: text });

    // Een rustige regel: de tekstlink opent het formulier voor een waarneming in het blok.
    const observe = row.getByRole("button", { name: "Waarneming vastleggen", exact: true });
    assert(await quiet(observe), "netto-omzet zonder werk heeft geen tekstlink");
    await observe.click();
    const observation = confirmation.getByRole("form", { name: "Waarneming vastleggen", exact: true });
    await observation.getByLabel("Document", { exact: true }).selectOption({ label: "jaarverslag-proef.txt" });
    await observation.getByLabel("Passage", { exact: true }).fill("1");
    await observation.getByLabel("Waarde (bedrag)", { exact: true }).fill("92000000000");
    await observation.getByLabel("Valuta", { exact: true }).fill("EUR");
    await observation.getByLabel("Reden", { exact: true }).fill("Proef");
    await observation.getByRole("button", { name: "Opslaan", exact: true }).click();
    await expect(message(/^Waarneming vastgelegd: netto_omzet 92\.000\.000\.000/)).toBeVisible({ timeout: 30_000 });
    await expect(observation).toHaveCount(0);

    // De afwijkende documentwaarde vraagt een keuze: een lichte knop.
    const choose = row.getByRole("button", { name: "Kiezen", exact: true });
    await expect(choose).toBeVisible({ timeout: 30_000 });
    assert(!(await quiet(choose)), "keuze nodig zonder knop");
    await expect(row.locator(".phone-hide .badge")).toHaveText("keuze nodig");
    const block = confirmation.getByRole("form", { name: "Welke waarde telt voor Netto-omzet 2025?", exact: true });
    const documentRadio = block.getByRole("radio", { name: /^Document / });
    // Annuleren legt niets vast.
    await choose.click();
    await documentRadio.check();
    await block.getByRole("button", { name: "Annuleren", exact: true }).click();
    await expect(block).toHaveCount(0);
    // Onopgeslagen invoer: een tweede blok en een tabbladwissel vragen eerst bevestiging of
    // laten de invoer staan.
    await choose.click();
    await documentRadio.check();
    await block.getByLabel("Reden", { exact: true }).fill("Proef");
    await combinations.locator('tbody > tr[aria-label]:not([aria-label^="netto_omzet "]) td.stack-action button').first().click();
    const question = page.getByRole("dialog", { name: "Niet opgeslagen invoer", exact: true });
    await expect(question).toBeVisible();
    await question.getByRole("button", { name: "Blijven", exact: true }).click();
    await expect(question).toHaveCount(0);
    await expect(confirmation.getByRole("form")).toHaveCount(1);
    await tab("Overzicht");
    await tab("Bevestiging");
    await expect(block.getByLabel("Reden", { exact: true })).toHaveValue("Proef");
    await expect(documentRadio).toBeChecked();
    assert.equal(choices.length, 0, "Annuleren of Blijven legde een keuze vast");
    console.log("BLOK: Annuleren legt niets vast; tweede blok vraagt bevestiging; tabbladwissel behoudt de invoer");
    await views("bevestiging", confirmation);

    await block.getByRole("button", { name: "Keuze opslaan", exact: true }).click();
    await expect(message(/^Gekozen: document 92\.000\.000\.000/)).toBeVisible({ timeout: 30_000 });
    assert.equal(choices.length, 1);
    await expect(row.locator(".counts .phone-hide")).toHaveText("telt", { timeout: 30_000 });
    // De keuze staat in het blok van de regel, met Keuze intrekken.
    await row.getByRole("button", { name: "Waarneming vastleggen", exact: true }).click();
    const facts = confirmation.locator(".row-facts");
    await expect(facts).toContainText("gekozen: document 92.000.000.000 EUR — Proef");
    console.log("KEUZE via het blok: document telt; de keuze staat in het blok van de regel");
    await screenshot("bevestiging-gekozen");

    // Intrekken van keuze en waarneming via het blok; daarna telt ESEF weer automatisch.
    await facts.getByRole("button", { name: "Keuze intrekken", exact: true }).click();
    const withdrawChoice = confirmation.getByRole("form", { name: "Keuze intrekken", exact: true });
    await withdrawChoice.getByLabel("Reden", { exact: true }).fill("Proef");
    await withdrawChoice.getByRole("button", { name: "Opslaan", exact: true }).click();
    await expect(message("Keuze ingetrokken.")).toBeVisible({ timeout: 30_000 });
    await row.getByRole("button", { name: "Kiezen", exact: true }).click();
    await facts.getByRole("button", { name: "Waarneming intrekken", exact: true }).click();
    const withdrawObservation = confirmation.getByRole("form", { name: "Waarneming intrekken", exact: true });
    await withdrawObservation.getByLabel("Reden", { exact: true }).fill("Proef");
    await withdrawObservation.getByRole("button", { name: "Opslaan", exact: true }).click();
    await expect(message("Waarneming ingetrokken.")).toBeVisible({ timeout: 30_000 });
    await expect(row.locator(".phone-hide .badge")).not.toHaveText("keuze nodig", { timeout: 30_000 });
    await expect(row.locator('td[data-label="Document"]')).toHaveText("—");
    page.off("request", countChoice);
    console.log("INTREKKEN via het blok: keuze en waarneming; geen documentwaarde meer");
  }

  // Snapshots, Gegevens en Notities (C1): de vaste controles en de beelden op 1280 en 375 px.
  async function parts() {
    await tab("Snapshots");
    await expect(snapshots.getByLabel("Peildatum", { exact: true })).toHaveValue(new Date().toISOString().slice(0, 10));
    const list = snapshots.getByRole("table", { name: "Snapshotlijst", exact: true });
    await list.getByRole("button").first().click();
    const detail = snapshots.getByRole("article", { name: /^Snapshot / });
    const values = detail.getByRole("table", { name: "Opgenomen waarden", exact: true });
    await expect(values).toBeVisible({ timeout: 30_000 });
    await expect(values).toContainText("Netto-omzet");
    await expect(values).not.toContainText("netto_omzet");
    await expect(detail).toContainText(/Getoond \d+ van \d+/);
    assert(!uuid.test(await snapshots.innerText()), "UUID in Snapshots buiten Controles en herkomst");
    const checks = detail.getByText("Controles en herkomst", { exact: true });
    await checks.click();
    assert(uuid.test(await detail.innerText()), "snapshot-ID ontbreekt onder Controles en herkomst");
    await checks.click();
    console.log("SNAPSHOT DETAIL " + (await detail.locator(".card-status").innerText()) + "; tabel, geen UUID buiten Controles en herkomst");
    await views("snapshots", snapshots);

    await tab("Gegevens");
    const data = page.locator("#gegevens");
    assert(!uuid.test(await data.innerText()), "UUID in Gegevens buiten Technische ID's");
    console.log("GEGEVENS geen UUID buiten Technische ID's");
    await views("gegevens", data);

    await tab("Notities");
    const notes = page.getByRole("region", { name: "Notities", exact: true });
    await notes.getByRole("button", { name: "Nieuwe notitie", exact: true }).click();
    await notes.getByLabel("Titel", { exact: true }).fill("Proef");
    await notes.getByRole("button", { name: "Opslaan", exact: true }).click();
    await expect(notes.getByRole("list", { name: "Notitielijst" })).toContainText(/Proef\s*Gewijzigd \d{1,2} \S+ \d{4}, \d{2}:\d{2}/);
    const remove = notes.getByRole("button", { name: "Verwijderen", exact: true });
    const fill = (locator) => locator.evaluate((element) => getComputedStyle(element).backgroundColor);
    assert.equal(await fill(remove), await fill(notes.getByRole("button", { name: "Nieuwe notitie", exact: true })),
      "Verwijderen is gevuld");
    console.log("NOTITIES veld Titel; Proef met Gewijzigd; Verwijderen niet gevuld");
    await views("notities", notes);
  }

  // Volgt elke POST naar de boekjaarkalender; `answer(n)` geeft voor de n-de POST een
  // geïnjecteerde status, of undefined om door te laten.
  async function watchPosts(answer) {
    const posts = [];
    await page.route("**/fiscal-calendar", async (route) => {
      const request = route.request();
      if (request.method() !== "POST") return route.continue();
      posts.push(request.postDataJSON());
      const status = answer(posts.length);
      if (status === undefined) return route.continue();
      return route.fulfill({ status, headers: { "X-Request-ID": "fixture" },
        json: { detail: `Gecontroleerde weigering ${status}` } });
    });
    return posts;
  }
  // Functiedeclaraties, geen const: ze worden al vóór deze regels aangeroepen (hoisting).
  // Het labelveld op de periode in gewone notatie, zoals de browser `formatPeriod` toont.
  async function field(scope, proposal) {
    const period = await page.evaluate(([start, end]) => [start, end].map((value) => {
      const [year, month, day] = value.split("-").map(Number);
      return new Date(year, month - 1, day).toLocaleDateString("nl-NL", { dateStyle: "medium" });
    }).join(" – "), [proposal.start, proposal.end]);
    return scope.getByRole("textbox", { name: `Boekjaarlabel ${period}`, exact: true });
  }
  function button(scope, count) {
    return scope.getByRole("button", { name: count === 1 ? "1 boekjaar bevestigen" : `${count} boekjaren bevestigen`, exact: true });
  }

  // Geval 1: alle perioden gekozen, de middelste (of bij minder dan drie de laatste) krijgt
  // 409. De andere staan daarna in de kalender; de geweigerde blijft met melding en label,
  // en een tweede klik verstuurt alleen die periode.
  async function conflictInRow(proposals, path, scope) {
    const count = proposals.length;
    const target = count >= 3 ? 2 : count;
    const rejected = proposals[target - 1];
    const posts = await watchPosts((n) => (n === target ? 409 : undefined));
    await button(scope, count).click();
    const table = scope.getByRole("table", { name: "Boekjaarkalender", exact: true });
    await expect(table.getByRole("alert")).toContainText("Gecontroleerde weigering 409", { timeout: 30_000 });
    await expect(table.getByRole("textbox")).toHaveCount(1, { timeout: 30_000 });
    assert.deepEqual(posts, proposals.map((p) => ({ label: p.label, start: p.start, end: p.end })));
    const view = await get(path + "/fiscal-calendar");
    assert.deepEqual(view.proposals.map((p) => p.start), [rejected.start]);
    assert.deepEqual(view.calendar.map((p) => p.start).sort(),
      proposals.filter((p) => p !== rejected).map((p) => p.start).sort());
    await expect(await field(scope, rejected)).toHaveValue(rejected.label);
    await screenshot("kalender-409");
    await page.unroute("**/fiscal-calendar");
    const again = await watchPosts(() => undefined);
    await button(scope, 1).click();
    await expect(table).toHaveCount(0, { timeout: 30_000 });
    assert.deepEqual(again, [{ label: rejected.label, start: rejected.start, end: rejected.end }]);
    await page.unroute("**/fiscal-calendar");
    console.log(`BEVESTIGINGSREEKS 1 GESLAAGD: ${count} perioden, 409 op POST ${target}; tweede klik alleen ${rejected.start}`);
  }

  // Geval 3 en 2, op een eigen fixture-onderneming met drie ESEF-jaarperioden: een 401 op de
  // tweede POST stopt de reeks; daarna een leeg en een aangepast label.
  async function rejectedAndEdited() {
    const created = await page.evaluate(async (data) => {
      const answer = await fetch("/api/v1/securities", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
      });
      return { status: answer.status, body: await answer.text() };
    }, {
      company_name: "Kalender fixture", name: "Kalender fixture", isin: "NL000KLDR008", share_class: "Gewoon",
      listings: [{ exchange: "XAMS", symbol: "KLDR", currency: "EUR", quote_unit: "1",
        provider_identifiers: [{ provider: "esef", code: "724500KLDR00000000X1", valid_from: "2026-01-01" }] }],
    });
    assert.equal(created.status, 201, created.body);
    const id = JSON.parse(created.body).id;
    const path = `/api/v1/securities/${id}`;
    // Zonder hash: een goto naar hetzelfde pad met alleen een andere hash laadt de pagina niet
    // opnieuw, en na de 401 van geval 3 moet het dossier vers laden (ontgrendeld via de cookie).
    const open = async () => {
      await page.goto(`${origin}/aandelen/${id}`);
      await tab("Bedrijfsdata");
      await page.getByRole("region", { name: "Bedrijfsdata", exact: true }).getByRole("table").waitFor();
      return page.getByRole("region", { name: "Bevestiging", exact: true });
    };
    let scope = await open();
    const data = page.getByRole("region", { name: "Bedrijfsdata", exact: true });
    await data.getByRole("button", { name: "Alle bedrijfsdata importeren", exact: true }).click();
    await expect(data).toContainText("Afgehandeld: 5 van 5", { timeout: 120_000 });
    await tab("Bevestiging");
    const table = () => scope.getByRole("table", { name: "Boekjaarkalender", exact: true });
    await expect(table().getByRole("textbox")).toHaveCount(3, { timeout: 30_000 });
    const proposals = (await get(path + "/fiscal-calendar")).proposals;
    assert.equal(proposals.length, 3);

    // Geval 3: 401 op de tweede POST; geen derde POST, het ontgrendelscherm verschijnt.
    const posts = await watchPosts((n) => (n === 2 ? 401 : undefined));
    await button(scope, 3).click();
    await page.getByRole("button", { name: "Ontgrendelen", exact: true }).waitFor();
    await page.waitForTimeout(1_000);
    assert.equal(posts.length, 2);
    await screenshot("kalender-401");
    await page.unroute("**/fiscal-calendar");
    const locked = await get(path + "/fiscal-calendar");
    assert.deepEqual(locked.calendar.map((p) => p.start), [proposals[0].start]);
    console.log("BEVESTIGINGSREEKS 3 GESLAAGD: 401 op POST 2, geen derde POST, ontgrendelscherm");

    // Geval 2: een leeg en een aangepast label. Alleen de aangepaste gaat uit, met precies
    // die waarde; de lege blijft een voorstel met een leeg veld, ook na het herlezen.
    scope = await open();
    await tab("Bevestiging");
    const [empty, edited] = proposals.slice(1);
    const custom = String(Number(edited.label) + 1);
    await expect(await field(scope, empty)).toHaveValue(empty.label, { timeout: 30_000 });
    await (await field(scope, empty)).fill("");
    await (await field(scope, edited)).fill(custom);
    const sent = await watchPosts(() => undefined);
    await button(scope, 1).click();
    await expect(table().getByRole("textbox")).toHaveCount(1, { timeout: 30_000 });
    assert.deepEqual(sent, [{ label: custom, start: edited.start, end: edited.end }]);
    await page.unroute("**/fiscal-calendar");
    const view = await get(path + "/fiscal-calendar");
    assert.deepEqual(view.proposals.map((p) => p.start), [empty.start]);
    assert.equal(view.calendar.find((p) => p.start === edited.start)?.label, custom);
    await expect(await field(scope, empty)).toHaveValue("");
    await expect(button(scope, 0)).toBeDisabled();
    await screenshot("kalender-leeg-en-aangepast");
    console.log(`BEVESTIGINGSREEKS 2 GESLAAGD: leeg label blijft voorstel; aangepast label ${custom} in de kalender`);
  }
}
