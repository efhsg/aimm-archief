import { expect, type Page } from "@playwright/test";

// Het overzicht met een snapshot, nagebootste API: verloop per begrip, samengevoegde punten in
// Te doen, Dekking, `Loading` bij een herlezing van Bevestiging, de boekjaarkalender, Documenten
// en Notities en na ontgrendelen (ook Inrichten, dat op het aandeel steunt), en Openen bij Laatste
// notitie met de vraag bij onopgeslagen tekst. Koers en Dividend (redesign D): leesfout,
// herlezing, de stand na een import in Bedrijfsdata en de lege stand onder Inrichten.
export async function verifyOverview(page: Page) {
  const securityId = "77777777-7777-4777-8777-777777777777";
  const base = `/api/v1/securities/${securityId}`;
  const at = "2026-11-12T10:00:00Z";
  const years = [["2023", "2023-01-02", "2023-12-31"], ["2024", "2024-01-01", "2024-12-29"],
    ["2025", "2024-12-30", "2025-12-28"]] as const;
  const period = (index: number) => {
    const [label, start, end] = years[index] ?? years[0];
    return { kind: "boekjaar" as const, label, start, end };
  };
  // Snapshot over drie boekjaren; leasebetalingen ontbreekt.
  const figures: Record<string, string[]> = {
    netto_omzet: ["80000000000", "89356000000", "92352000000"],
    bedrijfsresultaat_ifrs: ["3000000000", "2784000000", "3542000000"],
    resultaat_voor_belasting: ["2500000000", "2222000000", "2895000000"],
    nettowinst_gewone_aandeelhouders: ["-500000000", "1764000000", "2264000000"],
  };
  const snapshot = {
    id: "88888888-8888-4888-8888-888888888888", reference_date: "2026-11-13", catalog_version: 1,
    outcome: "onvolledig", deviations: 1, recorded_at: at, source_rule: null,
    values: Object.entries(figures).flatMap(([concept, values]) => values.map((value, index) => ({
      concept, period: period(index), on_date: null, value, unit: "bedrag", currency: "EUR", origin: "bevestigd",
      sources: [{ source: "esef", origin: "fixture", source_path: "fixture", value }],
      document_confirmed: false, choice_id: null, choice_reason: null,
    }))),
    completeness: [...Object.keys(figures), "leasebetalingen"].flatMap((concept) => years.map((_, index) => ({
      concept, obligation: "V", status: concept === "leasebetalingen" ? "ontbrekend" : "beschikbaar",
      period: period(index), on_date: null, value: null, reasons: [],
    }))),
  };
  // Bevestiging: kalender 2024 en 2025; netto-omzet 2025 bruikbaar, een keuze bij resultaat
  // voor belasting 2025, leasebetalingen ontbreekt in beide jaren met dezelfde reden.
  const row = (concept: string, index: number, status: string, usable: boolean, choice: boolean, attention: string | null) => ({
    concept, unit: "bedrag", period: period(index), on_date: null, period_label: period(index).label, status,
    reason: null, choice_needed: choice, values: [], withdrawn: [], current_choice: null, history: [], notice: null,
    checks: [], blocked: null, block_lifted: null, automatic: false, usable, attention,
  });
  const missing = "Geen bron levert deze waarde. Leg een waarneming vast uit het jaarverslag.";
  const confirmation = {
    calendar: [1, 2].map((index) => ({ ...period(index), source: "esef" })), missing_sources: [],
    gaps: [{ reason: "Geen tussentijdse perioden in de kalender.",
      concepts: ["resultaat_voor_belasting", "onbekend_begrip"] }],
    source_rule: "esef-leidend-1", checks: [],
    rows: [row("netto_omzet", 2, "bevestigd", true, false, null),
      row("resultaat_voor_belasting", 2, "conflict", false, true, "Het jaarverslag wijkt af van ESEF. Kies welke waarde telt."),
      row("leasebetalingen", 1, "ontbrekend", false, false, missing),
      row("leasebetalingen", 2, "ontbrekend", false, false, missing)],
  };
  let proposals = [{ start: years[0][1], end: years[0][2], report_ids: ["fixture"], label: "2023" }];
  const note = (id: string, title: string, updated_at: string) => ({ id, title, revision: 1, updated_at });
  const newest = note("99999999-9999-4999-8999-999999999991", "Marge en leaseverplichtingen", "2026-11-13T14:06:00Z");
  // Een document waarvan het uitlezen mislukte: een punt in Te doen tot het opnieuw is uitgelezen.
  let extraction: Record<string, string | number | null> = { status: "mislukt", extractor: null,
    extractor_version: null, item_count: null, empty_count: null, reason: "fixture", started_at: at, finished_at: at };
  const failedDocument = () => ({ id: "66666666-6666-4666-8666-666666666666", security_id: securityId,
    filename: "mislukt.pdf", media_type: "application/pdf", size_bytes: 1, sha256: "0".repeat(64), added_at: at,
    source_type: "jaarverslag", source_description: null, extraction, withdrawn_at: null, origins: [] });
  let snapshots = true;
  let snapshotDetailFails = true;
  let notes = [note("99999999-9999-4999-8999-999999999992", "Oudere vraag", "2026-11-01T09:00:00Z"), newest];
  // Koers en dividend van de notering; het effect en de notering hebben hier hetzelfde id.
  const record = (dataset: "eod" | "div") => ({
    id: `55555555-5555-4555-8555-55555555555${dataset === "eod" ? 1 : 2}`, dataset, listing_id: securityId,
    provider: "eodhd", provider_code: "OVZ.AS", endpoint: "fixture", endpoint_version: null, parameters: {},
    period_from: null, period_to: null, fetched_at: "2026-11-13T14:01:00Z", http_status: 200, request_count: 1,
    outcome: "published", error: null, delivery_id: securityId, content_hash: "a".repeat(64), fact_count: 3,
    normalization_version: 1,
  });
  const status = (dataset: "eod" | "div", freshness: string, imported: boolean) => ({
    listing_id: securityId, dataset, freshness, current_until: imported ? "2026-11-14T14:01:00Z" : null,
    last_success: imported ? record(dataset) : null, last_failure: null, stored_from: null, stored_until: null,
  });
  let close = "35.91";
  // Slotkoersen tussen 24 en 42; de import levert daarna één slotkoers.
  let closes: [string, string][] = [["2021-11-12", "24.10"], ["2023-06-01", "41.80"], ["2025-01-02", "27.50"]];
  let companyDataFails = false;
  let marketFails = true;
  let marketEmpty = false;
  const market = () => marketEmpty ? {
    prices: { status: status("eod", "missing", false), last: null, closes: [] },
    dividends: { status: status("div", "missing", false), years: [], latest: null },
  } : {
    prices: { status: status("eod", "stale", true), last: { trade_date: "2026-11-12", close, currency: "EUR" },
      closes: [...closes, ["2026-11-12", close]]
        .map(([trade_date, value]) => ({ trade_date, close: value })) },
    dividends: { status: status("div", "current", true),
      years: ([[2021, "0.95"], [2022, "1.05"], [2023, null], [2024, "1.17"], [2025, "1.24"]] as const)
        .map(([year, amount]) => ({ year, currency: "EUR", amount })),
      latest: { ex_date: "2026-08-07", amount: "0.50", currency: "EUR" } },
  };
  // Een vastgehouden lezing: `hold` zet een poort, `release` laat het antwoord door.
  const gates: Record<string, Promise<void> | undefined> = {};
  const releases: Record<string, () => void> = {};
  const hold = (name: string) => { gates[name] = new Promise((resolve) => (releases[name] = resolve)); };
  const release = (name: string) => { gates[name] = undefined; releases[name]?.(); };

  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const method = route.request().method();
    if (path === "/api/v1/auth/lock" || path === "/api/v1/auth/unlock") return route.fulfill({ status: 204 });
    if (path === base) await gates.security;
    if (path === base) return route.fulfill({ json: {
      id: securityId, name: "Overzichttest", symbol: "OVZ", exchange: "XAMS", currency: "EUR",
      is_fictitious: true, company_id: securityId, company_name: "Overzichttest", isin: null, share_class: null,
      listings: [{ id: securityId, symbol: "OVZ", exchange: "XAMS", currency: "EUR",
        quote_unit: "eenheid", provider_identifiers: [{ id: securityId, provider: "eodhd", code: "OVZ.AS",
          valid_from: "2020-01-01", valid_until: null }] }],
    } });
    if (path === `${base}/notes` && method === "GET") {
      await gates.notes;
      return route.fulfill({ json: notes });
    }
    if (path === `${base}/notes` && method === "POST") {
      const body = route.request().postDataJSON() as { title: string; content: unknown };
      const saved = note("99999999-9999-4999-8999-999999999993", body.title, "2026-11-02T09:00:00Z");
      notes = [...notes, saved];
      return route.fulfill({ status: 201, json: { ...saved, security_id: securityId, content: body.content,
        schema_version: 1, created_at: saved.updated_at } });
    }
    if (path === `${base}/notes/${newest.id}`) return route.fulfill({ json: { ...newest, security_id: securityId,
      content: { type: "doc", content: [] }, schema_version: 1, created_at: newest.updated_at, sources: [] } });
    if (path === `${base}/confirmation`) {
      await gates.confirmation;
      return route.fulfill({ json: confirmation });
    }
    if (path === `${base}/fiscal-calendar` && method === "POST") {
      proposals = [];
      return route.fulfill({ status: 201, json: {} });
    }
    if (path === `${base}/fiscal-calendar`) await gates.calendar;
    if (path === `${base}/fiscal-calendar`) return route.fulfill({ json: { missing: [], proposals, quarter_proposals: [],
      calendar: confirmation.calendar.map((item) => ({ ...item, company_id: securityId, eodhd_key: null,
        recorded_at: at })) } });
    if (path === `${base}/snapshots`) {
      await gates.snapshots;
      const { id, reference_date, catalog_version, outcome, deviations, recorded_at } = snapshot;
      return route.fulfill({ json: snapshots
        ? [{ id, reference_date, catalog_version, outcome, deviations, recorded_at }] : [] });
    }
    if (path === `${base}/snapshots/${snapshot.id}`) {
      await gates.snapshotDetail;
      return snapshotDetailFails
        ? route.fulfill({ status: 503, headers: { "X-Request-ID": "snapshot-detail-fixture" },
          json: { detail: "Database tijdelijk niet beschikbaar." } })
        : route.fulfill({ json: snapshot });
    }
    if (path.endsWith("/extraction") && method === "POST") {
      extraction = { ...extraction, status: "gereed", item_count: 1, empty_count: 0, reason: null };
      return route.fulfill({ status: 202, json: extraction });
    }
    if (path === `${base}/documents`) {
      await gates.documents;
      return route.fulfill({ json: [failedDocument()] });
    }
    // De eerste statuslezing na de import faalt; het Overzicht moet toch opnieuw lezen.
    if (path === `${base}/company-data`) {
      if (!companyDataFails) return route.fulfill({ json: { datasets: [], import_available: true } });
      companyDataFails = false;
      return route.fulfill({ status: 503, json: { detail: "Database tijdelijk niet beschikbaar." } });
    }
    if (path === `${base}/imports/eodhd/eod` && method === "POST") {
      close = "36.20";
      closes = [];
      companyDataFails = true;
      return route.fulfill({ json: status("eod", "current", true) });
    }
    if (path === `${base}/listings/${securityId}/market-summary`) {
      await gates.market;
      return marketFails
        ? route.fulfill({ status: 503, headers: { "X-Request-ID": "market-fixture" },
          json: { detail: "Database tijdelijk niet beschikbaar." } })
        : route.fulfill({ json: market() });
    }
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });

  await page.goto(`/aandelen/${securityId}`);
  const main = page.getByRole("main");
  const tabs = main.getByRole("navigation", { name: "Onderdelen van het dossier", exact: true });
  const tab = (name: string) => tabs.getByRole("link", { name: new RegExp(`^${name}`) });
  const overview = main.getByRole("region", { name: "Overzicht", exact: true });
  const todo = overview.getByRole("region", { name: "Te doen", exact: true });
  const coverage = overview.getByRole("region", { name: "Dekking van de gegevens", exact: true });
  const latest = overview.getByRole("region", { name: "Laatste notitie", exact: true });

  // De lijst slaagt, maar de detaillezing faalt: dezelfde onbekendmelding als bij een
  // lijstfout, met behoud van de foutmelding en Opnieuw proberen. Daarna leesherstel.
  const keyFigures = overview.getByRole("region", { name: "Kerncijfers", exact: true });
  await expect(keyFigures.getByRole("alert")).toContainText("De database is tijdelijk niet beschikbaar.");
  await expect.soft(keyFigures).toContainText("Kerncijfers is onbekend: Snapshots is niet geladen; zie Snapshots.");
  await expect(keyFigures.getByRole("table")).toHaveCount(0);
  snapshotDetailFails = false;
  hold("snapshotDetail");
  await keyFigures.getByRole("button", { name: "Opnieuw proberen", exact: true }).click();
  await expect(keyFigures.getByRole("status")).toContainText("Kerncijfers laden…");
  await expect(keyFigures.getByRole("alert")).toHaveCount(0);
  release("snapshotDetail");
  await expect(keyFigures.getByRole("table", { name: "Kerncijfers", exact: true })).toBeVisible();
  await expect(keyFigures).not.toContainText("Kerncijfers is onbekend");

  // Koers en Dividend: eerst een leesfout met het foutblok; tijdens de herlezing laden beide
  // kaarten zonder oude stand, daarna slotkoers, lijn en dividend per jaar uit de API.
  const price = overview.getByRole("region", { name: "Koers", exact: true });
  const dividend = overview.getByRole("region", { name: "Dividend", exact: true });
  await expect(price.getByRole("alert")).toContainText("De database is tijdelijk niet beschikbaar.");
  await expect(price).toContainText("Koers is onbekend");
  await expect(dividend.getByRole("button", { name: "Opnieuw proberen", exact: true })).toBeVisible();
  marketFails = false;
  hold("market");
  await price.getByRole("button", { name: "Opnieuw proberen", exact: true }).click();
  await expect(price.getByRole("status")).toContainText("Koers laden…");
  await expect(dividend.getByRole("status")).toContainText("Dividend laden…");
  await expect(price.getByRole("alert")).toHaveCount(0);
  release("market");
  await expect(price).toContainText("35,91");
  await expect(price).toContainText("slotkoers 12 nov 2026");
  await expect(price).toContainText("OVZ XAMS · EUR");
  await expect(price.locator(".badge")).toHaveText("verouderd");
  await expect(price.getByRole("img", { name: /^Koerslijn 12 nov 2021 – 12 nov 2026 in EUR:/ })).toBeVisible();
  await expect(price.locator("svg path")).toHaveCount(1);
  // De lijn vult de hoogte: het hoogste en het laagste punt liggen binnen 15% van de plothoogte
  // van de rand (plot van y 8 tot 144 in een SVG van 170 hoog); de aswaarden liggen daartussen.
  const top = 8;
  const bottom = 144;
  const room = 0.15 * (bottom - top);
  const linePoints = (await price.locator("svg path").getAttribute("d") ?? "").split(/[ML]/).filter(Boolean)
    .map((point) => Number(point.trim().split(" ")[1]));
  expect(linePoints).toHaveLength(4);
  expect(Math.min(...linePoints)).toBeLessThanOrEqual(top + room);
  expect(Math.max(...linePoints)).toBeGreaterThanOrEqual(bottom - room);
  const grid = await price.locator(".price-grid").evaluateAll((lines) => lines.map((line) => Number(line.getAttribute("y1"))));
  expect(grid).toHaveLength(3);
  for (const at of grid) expect(at >= top && at <= bottom).toBe(true);
  const dividendRows = dividend.getByRole("list", { name: "Dividend per jaar", exact: true }).getByRole("listitem");
  await expect(dividendRows).toHaveCount(5);
  await expect(dividendRows.nth(2)).toContainText("2023—");
  await expect(dividendRows.nth(2).locator(".dividend-bar")).toHaveCount(0);
  await expect(dividendRows.last()).toContainText("1,24");
  await expect(dividendRows.last().locator(".dividend-last")).toHaveCount(1);
  await expect(dividend.locator(".dividend-last")).toHaveCount(1);
  await expect(dividend).toContainText("EUR per aandeel");
  await expect(dividend).toContainText("Laatste dividend: ex-datum 7 aug 2026 · 0,50 EUR");

  // Na een import van koersen in Bedrijfsdata toont Koers de nieuwe slotkoers, zonder herladen,
  // ook als de statuslezing van Bedrijfsdata na de import faalt.
  await page.evaluate(() => { (window as unknown as { overviewMarker?: boolean }).overviewMarker = true; });
  await tab("Bedrijfsdata").click();
  const companyData = main.getByRole("region", { name: "Bedrijfsdata", exact: true });
  await companyData.getByRole("row", { name: /^Koersen/ }).getByRole("button", { name: "Importeren", exact: true }).click();
  await expect(companyData.getByLabel("Samenvatting import")).toContainText("eod: geslaagd");
  await tab("Overzicht").click();
  await expect(price).toContainText("36,20");
  // Eén slotkoers: een punt in het midden, zonder NaN in de SVG.
  await expect(price.locator("svg circle")).toHaveCount(1);
  await expect(price.locator("svg path")).toHaveCount(0);
  expect(await price.locator("svg").evaluate((svg) => svg.outerHTML)).not.toContain("NaN");
  expect(await page.evaluate(() => (window as unknown as { overviewMarker?: boolean }).overviewMarker)).toBe(true);
  // Herstel de stand van Bedrijfsdata, zodat Te doen hieronder weer de punten toont.
  await tab("Bedrijfsdata").click();
  await companyData.getByRole("button", { name: "Status opnieuw lezen" }).first().click();
  await expect(companyData.getByText("Stand van de bedrijfsdata onbekend.")).toHaveCount(0);
  await tab("Overzicht").click();

  // Geen tegels; per begrip een verloop met een staafje per boekjaar met een waarde, en een
  // naam die elke waarde noemt.
  await expect(main.getByRole("group", { name: "In één oogopslag" })).toHaveCount(0);
  const figuresTable = overview.getByRole("table", { name: "Kerncijfers", exact: true });
  const revenue = figuresTable.getByRole("img", { name: /^Verloop netto-omzet:/ });
  await expect(revenue).toHaveAccessibleName("Verloop netto-omzet: 2023 80.000, 2024 89.356, 2025 92.352 mln EUR");
  await expect(revenue.locator("rect")).toHaveCount(3);
  await expect(figuresTable.getByRole("img", { name: /^Verloop nettowinst gewone aandeelhouders: 2023 -500,/ })
    .locator("line")).toHaveCount(1);
  await expect(figuresTable.getByRole("img", { name: /^Verloop / })).toHaveCount(5);

  // Te doen: de twee leasepunten worden één punt; alleen het eerste punt heeft de primaire knop.
  const points = todo.getByRole("list", { name: "Punten", exact: true }).getByRole("listitem");
  await expect(points.filter({ hasText: /^Bevestiging/ })).toHaveCount(2);
  await expect(todo.getByText("Leasebetalingen 2024–2025", { exact: true })).toHaveCount(1);
  await expect(todo.locator(".btn-primary")).toHaveCount(1);
  await expect(points.first().locator(".btn-primary")).toHaveCount(1);

  // Dekking: het aantal bruikbaar is het aantal cellen met ✓.
  await expect(coverage).toContainText("1 van 10 bruikbaar");
  await expect(coverage.getByRole("table").getByText("bruikbaar", { exact: true })).toHaveCount(1);
  await expect(latest).toContainText("Marge en leaseverplichtingen");

  // Bevestiging toont het begrip met zijn Nederlandse naam; de toegankelijke naam blijft de sleutel.
  await tab("Bevestiging").click();
  // Precies een kalender met alleen boekjaren: ook Kalendertekorten gebruikt de naamtabel;
  // een onbekend begrip blijft als sleutel zichtbaar. De bestaande lijstnaam blijft gelijk.
  // Toon staat op het nieuwste boekjaar (C3).
  await expect.soft(main.getByLabel("Kalendertekorten", { exact: true }).getByRole("listitem"))
    .toHaveText("Geen tussentijdse perioden in de kalender. (Resultaat voor belasting, onbekend_begrip)");
  await expect(main.getByRole("row", { name: /^resultaat_voor_belasting boekjaar 2025/ }).getByText(
    "Resultaat voor belasting", { exact: true })).toBeVisible();

  // Bevestiging leest opnieuw na het bevestigen van een boekjaar: Te doen en Dekking laden.
  // Is Bevestiging er weer maar de boekjaarkalender nog niet, dan laadt Te doen nog (het
  // kalenderpunt is onbekend); Dekking steunt alleen op Bevestiging.
  hold("confirmation");
  hold("calendar");
  await main.getByRole("button", { name: "1 boekjaar bevestigen", exact: true }).click();
  await tab("Overzicht").click();
  await expect(todo.getByRole("status")).toContainText("Te doen laden…");
  await expect(coverage.getByRole("status")).toContainText("Dekking laden…");
  await expect(coverage).not.toContainText("bruikbaar");
  release("confirmation");
  await expect(coverage).toContainText("1 van 10 bruikbaar");
  await expect(todo.getByRole("status")).toContainText("Te doen laden…");
  release("calendar");
  await expect(todo.getByText("Leasebetalingen 2024–2025", { exact: true })).toHaveCount(1);

  // Documenten leest opnieuw na opnieuw uitlezen: Te doen laadt en toont daarna geen oud punt.
  await expect(todo).toContainText("mislukt.pdf");
  await tab("Documenten").click();
  // De acties staan alleen bij het geopende document (C2): open het via de bestandsnaam.
  await main.getByRole("button", { name: "mislukt.pdf", exact: true }).click();
  await expect(main.getByRole("button", { name: "Opnieuw uitlezen", exact: true })).toBeVisible();
  hold("documents");
  await main.getByRole("button", { name: "Opnieuw uitlezen", exact: true }).click();
  await tab("Overzicht").click();
  await expect(todo.getByRole("status")).toContainText("Te doen laden…");
  await expect(todo).not.toContainText("mislukt.pdf");
  release("documents");
  await expect(todo.getByText("Leasebetalingen 2024–2025", { exact: true })).toHaveCount(1);
  await expect(todo).not.toContainText("mislukt.pdf");

  // Notities leest opnieuw na opslaan: Laatste notitie laadt.
  const notesPart = main.getByRole("region", { name: "Notities", exact: true });
  const title = notesPart.getByLabel("Titel", { exact: true });
  await tab("Notities").click();
  await notesPart.getByRole("button", { name: "Nieuwe notitie" }).click();
  await title.fill("Proef");
  hold("notes");
  await notesPart.getByRole("button", { name: "Opslaan" }).click();
  await tab("Overzicht").click();
  await expect(latest.getByRole("status")).toContainText("Laatste notitie laden…");
  release("notes");
  await expect(latest).toContainText("Marge en leaseverplichtingen");

  // Onopgeslagen tekst in een andere notitie: Openen opent Notities met eerst de vraag.
  await tab("Notities").click();
  await title.fill("Proef met wijziging");
  await tab("Overzicht").click();
  await latest.getByRole("link", { name: "Openen", exact: true }).click();
  await expect(tab("Notities")).toHaveAttribute("aria-current", "page");
  const ask = page.getByRole("dialog", { name: "Niet opgeslagen wijzigingen" });
  await expect(ask).toBeVisible();
  await expect(title).toHaveValue("Proef met wijziging");
  await ask.getByRole("button", { name: "Verwerpen" }).click();
  await expect(title).toHaveValue("Marge en leaseverplichtingen");

  // Na vergrendelen en ontgrendelen lezen Notities en Snapshots opnieuw: Laatste notitie en
  // Kerncijfers laden en tonen daarna de nieuwe stand, niet de vorige.
  hold("notes");
  hold("snapshots");
  notes = [...notes, note("99999999-9999-4999-8999-999999999994", "Na ontgrendelen", "2026-11-14T08:00:00Z")];
  await page.getByRole("banner").getByRole("button", { name: "Vergrendelen" }).click();
  await main.getByLabel("API-sleutel").fill("fixture-sleutel");
  await main.getByRole("button", { name: "Ontgrendelen" }).click();
  await tab("Overzicht").click();
  await expect(latest.getByRole("status")).toContainText("Laatste notitie laden…");
  await expect(overview.getByRole("region", { name: "Kerncijfers", exact: true }).getByRole("status"))
    .toContainText("Kerncijfers laden…");
  release("notes");
  // De lijst geeft hetzelfde snapshot terug; de detaillezing loopt nog en faalt daarna.
  // Het vorige resultaat geldt niet: Kerncijfers laadt tot deze lezing klaar is.
  hold("snapshotDetail");
  snapshotDetailFails = true;
  release("snapshots");
  await expect(latest).toContainText("Na ontgrendelen");
  await expect(keyFigures.getByRole("status")).toContainText("Kerncijfers laden…");
  await expect(keyFigures.getByRole("table")).toHaveCount(0);
  release("snapshotDetail");
  await expect(keyFigures).toContainText("Kerncijfers is onbekend: Snapshots is niet geladen; zie Snapshots.");
  await expect(keyFigures.getByRole("table")).toHaveCount(0);
  snapshotDetailFails = false;
  await keyFigures.getByRole("button", { name: "Opnieuw proberen", exact: true }).click();
  await expect(figuresTable).toBeVisible();

  // Op 375 px loopt het overzicht niet over.
  await page.setViewportSize({ width: 375, height: 800 });
  await tab("Overzicht").click();
  await expect(figuresTable).toBeVisible();
  // Op een telefoon: Begrip, Verloop en het nieuwste boekjaar, in die volgorde.
  await expect(figuresTable.locator("thead th:visible")).toHaveText(["Begrip", /^Verloop /, "2025"]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBe(0);
  // Telefoon: Te doen, Kerncijfers, Koers, Dividend, Laatste notitie, Dekking.
  const tops = await Promise.all([todo, keyFigures, price, dividend, latest, coverage]
    .map(async (card) => (await card.boundingBox())?.y ?? -1));
  expect(tops).toEqual([...tops].sort((a, b) => a - b));
  await page.setViewportSize({ width: 1280, height: 720 });

  // Zonder snapshot staat Inrichten in beeld; na ontgrendelen laadt het tot ook het aandeel
  // opnieuw gelezen is, niet alleen de overige bronnen.
  snapshots = false;
  marketEmpty = true;
  hold("security");
  await page.getByRole("banner").getByRole("button", { name: "Vergrendelen" }).click();
  await main.getByLabel("API-sleutel").fill("fixture-sleutel");
  await main.getByRole("button", { name: "Ontgrendelen", exact: true }).click();
  await tab("Overzicht").click();
  const setup = overview.getByRole("region", { name: "Inrichten", exact: true });
  await expect(latest).toContainText("Na ontgrendelen");
  await expect(setup.getByRole("status")).toContainText("Inrichten laden…");
  release("security");
  await expect(setup.getByText("Inrichten laden…")).toHaveCount(0);
  // Onder Inrichten staan Koers en Dividend ook, hier in de lege stand.
  await expect(price).toContainText("Nog geen koersen geïmporteerd.");
  await expect(dividend).toContainText("Nog geen dividenden geïmporteerd.");
  await expect(price.getByRole("link", { name: "Naar Bedrijfsdata", exact: true })).toBeVisible();
  await page.unrouteAll({ behavior: "ignoreErrors" });
}
