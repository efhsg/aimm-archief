import { expect, test, type Page } from "@playwright/test";

// Eén browserketen met uitsluitend synthetische documenten en nagebootste API.
export async function verifyDocumentReader(page: Page) {
  test.setTimeout(60_000);
  const securityId = "11111111-1111-4111-8111-111111111111";
  const base = `/api/v1/securities/${securityId}`;
  const extraction = (status: "gereed" | "bezig" | "geen_tekst" | "mislukt") => ({
    status, extractor: "fixture", extractor_version: "1", item_count: 4, empty_count: 1,
    reason: status === "mislukt" ? "Niet leesbaar" : null,
    started_at: "2026-11-07T10:00:00Z", finished_at: status === "bezig" ? null : "2026-11-07T10:00:01Z",
  });
  const documents = ["gereed", "bezig", "geen_tekst", "mislukt", "zonder", "tekst"].map((name, index) => ({
    id: `22222222-2222-4222-8222-22222222222${index}`, security_id: securityId,
    filename: name === "tekst" ? "financial-statements-and-sustainability-notes.txt" : `${name}.pdf`,
    media_type: name === "tekst" ? "text/plain" : "application/pdf",
    size_bytes: 123, sha256: "a".repeat(64), added_at: "2026-11-07T10:00:00Z",
    source_type: "jaarverslag", source_description: null, withdrawn_at: null, origins: [],
    extraction: name === "zonder" ? null : extraction(
      name === "tekst" || name === "gereed" ? "gereed" : name === "bezig" ? "bezig" :
        name === "geen_tekst" ? "geen_tekst" : "mislukt"),
  }));
  const pdf = documents[0];
  const text = documents[5];
  if (!pdf || !text) throw new Error("Lezerfixtures ontbreken");
  // Een brede tabelregel en genoeg regels om in het tekstvlak te scrollen.
  const layout = "(x € 1 miljoen)       2025      2024\nNetto-omzet          12.345    11.987\n" + "kolom   ".repeat(50) +
    Array.from({ length: 80 }, (_, index) => `\nregel ${index + 1}`).join("");
  // Bevestiging: een keuze tussen ESEF en een waarneming op pagina 2 van het PDF-document.
  const period = { kind: "boekjaar", label: "2025", start: "2024-12-30", end: "2025-12-28" };
  const observation = {
    id: "44444444-4444-4444-8444-444444444444", concept: "resultaat_voor_belasting", period_kind: "boekjaar",
    period_label: "2025", period_start: period.start, period_end: period.end, value: "2889000000", unit: "bedrag",
    currency: "EUR", document_id: pdf.id, document_security_id: securityId, filename: pdf.filename,
    media_type: "application/pdf", position: 2, location: `${pdf.filename}, pagina 2`, reason: "Proef",
    recorded_at: "2026-11-07T10:00:00Z", disputed: null, withdrawn_at: null, withdrawal_reason: null,
  };
  const value = (source: string, amount: string, origin: string, found: typeof observation | null) => ({
    source, value: amount, unit: "bedrag", currency: "EUR", origin, source_path: `${origin} pad`, disputed: null,
    observation: found, choosable: true,
  });
  const confirmation = {
    calendar: [{ ...period, source: "esef" }], missing_sources: [], gaps: [], source_rule: "esef-leidend-1", checks: [],
    rows: [{
      concept: "resultaat_voor_belasting", unit: "bedrag", period, on_date: null, period_label: "2025",
      status: "conflict", reason: null, choice_needed: true,
      values: [value("esef", "2895000000", "23719", null), value("document", "2889000000", observation.id, observation)],
      withdrawn: [], current_choice: null, history: [], notice: null, checks: [], blocked: null, block_lifted: null,
      automatic: false, usable: false, attention: "Het jaarverslag wijkt af van ESEF. Kies welke waarde telt." as string | null,
    }],
  };
  const hostile = '<script>window.readerExecuted = true</script><img src=x onerror="window.readerExecuted=true">';
  const passages = [layout, "TWEE", " \n\t\f ", hostile];
  let listReads = 0;
  let passageReads = 0;
  let failStatus = 0;
  let confirmationStatus = 0;
  let malformed = false;
  let extractionStatus = 0;
  let extractionStarted = false;
  let releaseExtraction = () => {};
  let extractionHeld = Promise.resolve();
  let holdSecond = false;
  let secondStarted = false;
  let releaseSecond = () => {};
  let secondReturned = Promise.resolve();
  let releaseUpload = () => {};
  const uploadHeld = new Promise<void>((resolve) => { releaseUpload = resolve; });
  let uploadStarted = false;
  let uploadReturned = false;
  const deleted: string[] = [];

  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const method = route.request().method();
    if (path === base) return route.fulfill({ json: {
      id: securityId, name: "Leestest", symbol: "LEES", exchange: "XAMS", currency: "EUR",
      is_fictitious: true, company_id: securityId, company_name: "Leestest", isin: null, share_class: null,
      listings: [{ id: securityId, symbol: "LEES", exchange: "XAMS", currency: "EUR",
        quote_unit: "eenheid", provider_identifiers: [] }],
    } });
    if (path === `${base}/company-data`) return route.fulfill({ json: { datasets: [], import_available: false } });
    if (path === `${base}/notes`) return route.fulfill({ json: [] });
    if (path === `${base}/fiscal-calendar`) return route.fulfill({ json: { calendar: [], proposals: [], missing: [], quarter_proposals: [] } });
    if (path === `${base}/confirmation`) return confirmationStatus
      ? route.fulfill({ status: confirmationStatus, headers: { "X-Request-ID": "reader-test" }, json: { detail: "Niet beschikbaar" } })
      : route.fulfill({ json: confirmation });
    if (path === `${base}/documents` && method === "GET") {
      listReads++;
      return route.fulfill({ json: documents });
    }
    if (path === `${base}/documents` && method === "POST") {
      uploadStarted = true;
      await uploadHeld;
      await route.fulfill({ json: { ...documents[4], id: "33333333-3333-4333-8333-333333333333", filename: "upload.txt" } });
      uploadReturned = true;
      return;
    }
    if (path.endsWith("/extraction")) {
      extractionStarted = true;
      await extractionHeld;
      if (extractionStatus) return route.fulfill({ status: extractionStatus, headers: { "X-Request-ID": "reader-test" },
        json: { detail: "Niet beschikbaar" } });
      pdf.extraction = extraction("bezig");
      return route.fulfill({ json: pdf.extraction });
    }
    const match = path.match(/\/documents\/([^/]+)\/passages\/(\d+)$/);
    if (match) {
      passageReads++;
      const position = Number(match[2]);
      if (holdSecond && position === 2) {
        holdSecond = false;
        secondStarted = true;
        const held = new Promise<void>((resolve) => { releaseSecond = resolve; });
        secondReturned = held.then(async () => {
          await route.fulfill({ json: { document_id: match[1], position, text: "LAAT ANTWOORD" } });
        });
        await secondReturned;
        return;
      }
      if (failStatus) return route.fulfill({ status: failStatus, headers: { "X-Request-ID": "reader-test" },
        json: { detail: "Niet beschikbaar" } });
      return route.fulfill({ json: {
        document_id: malformed ? "verkeerd-document" : match[1], position,
        text: match[1] === text.id ? "Een lange tekstregel ".repeat(80) : passages[position - 1],
      } });
    }
    const removed = path.match(/\/documents\/([^/]+)$/);
    if (removed && method === "DELETE") {
      const index = documents.findIndex((item) => item.id === removed[1]);
      if (index >= 0) documents.splice(index, 1);
      deleted.push(removed[1] ?? "");
      return route.fulfill({ status: 204, headers: { "X-Request-ID": "reader-test" } });
    }
    // Onverwachte API-verzoeken mogen nooit de echte API bereiken.
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });
  const docs = page.getByRole("region", { name: "Documenten", exact: true });
  const row = (filename: string) => docs.getByRole("listitem").filter({ has: page.getByRole("button", { name: filename, exact: true }) });
  const pdfRow = row(pdf.filename);
  const open = (filename: string) => docs.getByRole("button", { name: filename, exact: true });
  const reader = page.getByRole("region", { name: `Tekst van ${pdf.filename}` });
  const number = reader.getByRole("spinbutton", { name: "Pagina", exact: true });
  const previous = reader.getByRole("button", { name: "Vorige", exact: true });
  const next = reader.getByRole("button", { name: "Volgende", exact: true });
  const tabs = page.getByRole("navigation", { name: "Onderdelen van het dossier", exact: true });
  const tab = (name: string) => tabs.getByRole("link", { name: new RegExp(`^${name}`) });
  // Aantal regels waarover de tekst van een element loopt.
  const lines = (el: Element) => {
    const range = document.createRange();
    range.selectNodeContents(el);
    return new Set([...range.getClientRects()].map((rect) => Math.round(rect.top))).size;
  };

  await test.step("vindplaatslink in het keuzeblok opent Documenten met de lezer op die pagina", async () => {
    await page.goto(`/aandelen/${securityId}#bevestiging`);
    const confirmationPart = page.getByRole("region", { name: "Bevestiging", exact: true });
    await confirmationPart.getByRole("row", { name: /^resultaat_voor_belasting boekjaar 2025/ })
      .getByRole("button", { name: "Kiezen", exact: true }).click();
    const block = confirmationPart.getByRole("form", { name: "Welke waarde telt voor Resultaat voor belasting 2025?" });
    await expect(block.getByRole("radio")).toHaveCount(2);
    await block.getByRole("link", { name: `${pdf.filename}, pagina 2`, exact: true }).click();
    await expect(tab("Documenten")).toHaveAttribute("aria-current", "page");
    await expect(number).toHaveValue("2");
    await expect(reader.locator("pre")).toHaveText("TWEE");
  });

  await test.step("keuzeblok: de keuze volgt de bronwaarde na een herlezing; Verwerpen sluit het blok", async () => {
    const confirmationPart = page.getByRole("region", { name: "Bevestiging", exact: true });
    const choose = confirmationPart.getByRole("row", { name: /^resultaat_voor_belasting boekjaar 2025/ })
      .getByRole("button", { name: "Kiezen", exact: true });
    const block = confirmationPart.getByRole("form", { name: "Welke waarde telt voor Resultaat voor belasting 2025?" });
    const question = page.getByRole("dialog", { name: "Niet opgeslagen invoer", exact: true });
    const toon = confirmationPart.getByLabel("Toon", { exact: true });
    // Of het blok als onopgeslagen geldt: dan waarschuwt de browser bij sluiten van het tabblad.
    // Dat volgt de invoer pas na een render; een wissel van Toon wacht erop.
    const unsaved = () => page.evaluate(() => {
      const event = new Event("beforeunload", { cancelable: true });
      window.dispatchEvent(event);
      return event.defaultPrevented;
    });
    // Het keuzeblok van de vorige stap staat nog open.
    await tab("Bevestiging").click();
    await expect(block).toBeVisible();
    await block.getByRole("radio", { name: /^Document / }).check();
    await block.getByLabel("Reden", { exact: true }).fill("Proef");
    // Een herlezing voegt vóór de documentwaarde een EODHD-waarde toe; de keuze blijft het document.
    const row = confirmation.rows[0];
    if (!row) throw new Error("Bevestigingsfixture ontbreekt");
    const [esef, documentValue] = row.values;
    if (!esef || !documentValue) throw new Error("Bronwaarden ontbreken");
    row.values = [esef, value("eodhd", "2900000000", "eodhd-1", null), documentValue];
    // Dezelfde herlezing brengt een nieuwer boekjaar (zoals na een kalenderbevestiging): Toon
    // blijft op het boekjaar van het open blok, met zijn invoer, en de invoer blijft onopgeslagen.
    const newer = { kind: "boekjaar", label: "2026", start: "2025-12-29", end: "2026-12-27", source: "esef" };
    confirmation.calendar.push(newer);
    await tab("Bedrijfsdata").click();
    await page.getByRole("button", { name: "Status opnieuw lezen", exact: true }).first().click();
    await tab("Bevestiging").click();
    await expect(toon.getByRole("option", { name: "Boekjaar 2026", exact: true })).toHaveCount(1);
    await expect(toon).toHaveValue("jaar|2025");
    await expect(block.getByLabel("Reden", { exact: true })).toHaveValue("Proef");
    expect(await unsaved()).toBe(true);
    await expect(block.getByRole("radio")).toHaveCount(3);
    await expect(block.getByRole("radio", { name: /^Document / })).toBeChecked();
    await expect(block.getByRole("radio", { name: /^EODHD / })).not.toBeChecked();
    // Een mislukte herlezing en Opnieuw proberen laten het blok met zijn invoer staan.
    const alert = confirmationPart.getByRole("alert");
    confirmationStatus = 503;
    await tab("Bedrijfsdata").click();
    await page.getByRole("button", { name: "Status opnieuw lezen", exact: true }).first().click();
    await tab("Bevestiging").click();
    await expect(alert.getByRole("button", { name: "Opnieuw proberen", exact: true })).toBeVisible();
    await expect(block.getByLabel("Reden", { exact: true })).toHaveValue("Proef");
    await alert.getByRole("button", { name: "Opnieuw proberen", exact: true }).click();
    await expect(alert.getByRole("button", { name: "Opnieuw proberen", exact: true })).toBeVisible();
    await expect(block.getByLabel("Reden", { exact: true })).toHaveValue("Proef");
    confirmationStatus = 0;
    await alert.getByRole("button", { name: "Opnieuw proberen", exact: true }).click();
    await expect(alert).toHaveCount(0);
    await expect(block.getByLabel("Reden", { exact: true })).toHaveValue("Proef");
    await expect(block.getByRole("radio", { name: /^Document / })).toBeChecked();
    const posted = page.waitForRequest((request) => request.method() === "POST" && request.url().endsWith(`${base}/choices`));
    await block.getByRole("button", { name: "Keuze opslaan", exact: true }).click();
    expect((await posted).postDataJSON()).toMatchObject({ source: "document", origin: observation.id, value: "2889000000" });
    await block.getByRole("button", { name: "Annuleren", exact: true }).click();
    row.values = [esef, documentValue];
    confirmation.calendar.pop();

    // Verwerpen bij een wissel van Toon gooit de invoer weg en sluit het blok; nieuwe invoer
    // daarna vraagt weer eerst bevestiging.
    await choose.click();
    await block.getByRole("radio", { name: /^ESEF / }).check();
    await expect.poll(unsaved).toBe(true);
    await toon.selectOption({ label: "Alles" });
    await question.getByRole("button", { name: "Verwerpen", exact: true }).click();
    await expect(confirmationPart.getByRole("form")).toHaveCount(0);
    expect(await unsaved()).toBe(false);
    await choose.click();
    await block.getByLabel("Reden", { exact: true }).fill("Proef");
    await expect.poll(unsaved).toBe(true);
    await toon.selectOption({ label: "Boekjaar 2025" });
    await expect(question).toBeVisible();
    await question.getByRole("button", { name: "Verwerpen", exact: true }).click();
    await expect(confirmationPart.getByRole("form")).toHaveCount(0);
    await expect(toon).toHaveValue("jaar|2025");

    // Hetzelfde intrekblok opnieuw openen en Verwerpen: het blok begint leeg, en nieuwe invoer
    // geldt weer als onopgeslagen.
    const withdraw = confirmationPart.getByRole("form", { name: "Waarneming intrekken", exact: true });
    const withdrawLink = confirmationPart.getByRole("button", { name: "Waarneming intrekken", exact: true });
    await choose.click();
    await withdrawLink.click();
    await withdraw.getByLabel("Reden", { exact: true }).fill("Proef");
    await expect.poll(unsaved).toBe(true);
    await withdrawLink.click();
    await question.getByRole("button", { name: "Verwerpen", exact: true }).click();
    await expect(withdraw.getByLabel("Reden", { exact: true })).toHaveValue("");
    expect(await unsaved()).toBe(false);
    await withdraw.getByLabel("Reden", { exact: true }).fill("Opnieuw");
    await expect.poll(unsaved).toBe(true);
    await withdraw.getByRole("button", { name: "Annuleren", exact: true }).click();
    await expect(confirmationPart.getByRole("form")).toHaveCount(0);
  });
  await test.step("waarnemingsblok behoudt invoer als een herlezing de regel buiten Toon plaatst", async () => {
    const part = page.getByRole("region", { name: "Bevestiging", exact: true });
    const toon = part.getByLabel("Toon", { exact: true });
    const row = confirmation.rows[0];
    if (!row) throw new Error("Bevestigingsfixture ontbreekt");
    const original = structuredClone(confirmation);
    const block = part.getByRole("form", { name: "Waarneming vastleggen", exact: true });
    const question = page.getByRole("dialog", { name: "Niet opgeslagen invoer", exact: true });
    const unsaved = () => page.evaluate(() => {
      const event = new Event("beforeunload", { cancelable: true });
      window.dispatchEvent(event);
      return event.defaultPrevented;
    });
    const reread = async () => {
      await tab("Bedrijfsdata").click();
      const response = page.waitForResponse((response) => response.url().endsWith(`${base}/confirmation`));
      await page.getByRole("button", { name: "Status opnieuw lezen", exact: true }).first().click();
      await response;
      await tab("Bevestiging").click();
    };
    await toon.selectOption("aandacht");
    await part.getByRole("button", { name: "Kiezen", exact: true }).click();
    await part.getByRole("button", { name: "Waarneming vastleggen", exact: true }).click();
    await block.getByLabel("Document", { exact: true }).selectOption(pdf.id);
    await block.getByLabel("Pagina", { exact: true }).fill("3");
    await block.getByLabel("Waarde (bedrag)", { exact: true }).fill("2895000001");
    await block.getByLabel("Valuta", { exact: true }).fill("EUR");
    await block.getByLabel("Corrigeert", { exact: true }).selectOption("esef");
    await block.getByLabel("Reden", { exact: true }).fill("Bewaren na import");
    await expect.poll(unsaved).toBe(true);

    // Zoals na ESEF-import: de API maakt de combinatie bruikbaar, zonder aandachtspunt.
    row.attention = null;
    row.choice_needed = false;
    row.usable = true;
    row.status = "leidend";
    await reread();
    await expect(toon).toHaveValue("aandacht");
    await expect(part.getByRole("row", { name: /^resultaat_voor_belasting boekjaar/ })).toHaveCount(0);
    await expect(block.getByLabel("Reden", { exact: true })).toHaveValue("Bewaren na import");
    await expect(block.getByLabel("Document", { exact: true })).toHaveValue(pdf.id);
    await expect(block.getByLabel("Pagina", { exact: true })).toHaveValue("3");
    await expect(block.getByLabel("Waarde (bedrag)", { exact: true })).toHaveValue("2895000001");
    await expect(block.getByLabel("Valuta", { exact: true })).toHaveValue("EUR");
    await expect(block.getByLabel("Corrigeert", { exact: true })).toHaveValue("esef");
    await expect.poll(unsaved).toBe(true);
    await toon.selectOption("alles");
    await question.getByRole("button", { name: "Blijven", exact: true }).click();
    await expect(block.getByLabel("Reden", { exact: true })).toHaveValue("Bewaren na import");

    // Ook een verdwenen boekjaar, lege kalender en ontbrekende combinatie mogen het blok
    // niet verwijderen. Een ontbrekende combinatie mag geen oude bronwaarden opslaan.
    confirmation.calendar = [];
    confirmation.rows = [];
    await reread();
    await expect(block.getByLabel("Reden", { exact: true })).toHaveValue("Bewaren na import");
    await expect(block.getByRole("button", { name: "Opslaan", exact: true })).toBeDisabled();
    await expect.poll(unsaved).toBe(true);
    confirmation.calendar = original.calendar;
    confirmation.rows = [row];
    await reread();
    await expect(block.getByRole("button", { name: "Opslaan", exact: true })).toBeEnabled();
    await expect(block.getByLabel("Reden", { exact: true })).toHaveValue("Bewaren na import");
    // De behouden velden gaan ongewijzigd naar de API; pas het succes sluit het blok.
    const observationUrl = `**${base}/observations`;
    let recorded: unknown;
    await page.route(observationUrl, async (route) => {
      recorded = route.request().postDataJSON();
      await route.fulfill({ json: { ...observation, value: "2895000001", position: 3, reason: "Bewaren na import" } });
    });
    await block.getByRole("button", { name: "Opslaan", exact: true }).click();
    await expect(block).toHaveCount(0);
    await expect.poll(unsaved).toBe(false);
    expect(recorded).toMatchObject({ concept: row.concept, period: "2025", document_id: pdf.id,
      position: 3, value: "2895000001", currency: "EUR", corrects: "esef", reason: "Bewaren na import" });
    await page.unroute(observationUrl);
    await toon.selectOption("jaar|2025");
    const current = part.getByRole("row", { name: /^resultaat_voor_belasting boekjaar 2025/ });
    await expect(current.locator(".counts .phone-hide")).toHaveText("telt");
    await current.getByRole("button", { name: "Waarneming vastleggen", exact: true }).click();
    await expect(block.getByLabel("Reden", { exact: true })).toHaveValue("");
    await block.getByLabel("Reden", { exact: true }).fill("Annuleren");
    await expect.poll(unsaved).toBe(true);
    await block.getByRole("button", { name: "Annuleren", exact: true }).click();
    await expect.poll(unsaved).toBe(false);

    // Het gekozen boekjaar verdwijnt als filteroptie, terwijl de combinatie nog bestaat.
    await current.getByRole("button", { name: "Waarneming vastleggen", exact: true }).click();
    await block.getByLabel("Reden", { exact: true }).fill("Ook bij een ander boekjaar");
    await expect.poll(unsaved).toBe(true);
    confirmation.calendar = [{ ...period, label: "2026", start: "2025-12-29", end: "2026-12-27", source: "esef" }];
    await reread();
    await expect(toon).toHaveValue("jaar|2026");
    await expect(current).toHaveCount(0);
    await expect(block.getByLabel("Reden", { exact: true })).toHaveValue("Ook bij een ander boekjaar");
    await expect.poll(unsaved).toBe(true);
    await toon.selectOption("alles");
    await question.getByRole("button", { name: "Verwerpen", exact: true }).click();
    await expect(block).toHaveCount(0);
    await expect.poll(unsaved).toBe(false);
    Object.assign(confirmation, original);
  });
  await page.goto(`/aandelen/${securityId}#documenten`);

  await test.step("acties alleen bij het geopende document; de naam opent de lezer", async () => {
    await page.setViewportSize({ width: 1280, height: 800 });
    for (const item of documents) await expect(open(item.filename)).toHaveAttribute("aria-expanded", "false");
    for (const name of ["Opnieuw uitlezen", "Tekst uitlezen", "Brontype wijzigen", "Verwijderen", "Downloaden"]) {
      await expect(docs.getByRole("button", { name, exact: true })).toHaveCount(0);
    }
    await expect(docs.getByRole("button", { name: "Tekst lezen", exact: true })).toHaveCount(0);
    // Een document zonder uitgelezen tekst opent zonder lezer, met zijn acties.
    for (const item of documents.slice(1, 5)) {
      await open(item.filename).click();
      await expect(open(item.filename)).toHaveAttribute("aria-expanded", "true");
      await expect(row(item.filename).getByRole("button", {
        name: item.extraction ? "Opnieuw uitlezen" : "Tekst uitlezen", exact: true })).toBeVisible();
      await expect(docs.getByRole("button", { name: "Brontype wijzigen", exact: true })).toHaveCount(1);
      await expect(page.getByRole("region", { name: `Tekst van ${item.filename}` })).toHaveCount(0);
      await open(item.filename).click();
      await expect(docs.getByRole("button", { name: "Brontype wijzigen", exact: true })).toHaveCount(0);
    }
    await open(pdf.filename).click();
    await expect(reader.locator("pre")).toHaveText(layout);
    await expect(reader.locator("pre")).toHaveJSProperty("textContent", layout);
    await expect(number).toHaveValue("1");
    await expect(reader).toContainText("van 4");
    await expect(reader).toContainText("Fysieke pagina in de PDF");
    await expect(previous).toBeDisabled();
    // Lijst 360 px links, de lezer vult de rest; geen regel loopt het tekstvlak uit.
    const list = docs.locator(".area-list");
    const listBox = await list.boundingBox();
    const readerBox = await reader.boundingBox();
    const layoutBox = await docs.locator(".documents-layout").boundingBox();
    expect(listBox?.width).toBe(360);
    expect(Math.round((readerBox?.x ?? 0) + (readerBox?.width ?? 0))).toBe(Math.round((layoutBox?.x ?? 0) + (layoutBox?.width ?? 0)));
    expect((readerBox?.x ?? 0)).toBeGreaterThan((listBox?.x ?? 0) + 360);
    const pre = reader.locator("pre");
    expect(await pre.evaluate((el) => el.scrollWidth === el.clientWidth)).toBe(true);
    expect(await pre.evaluate((el) => el.scrollHeight > el.clientHeight)).toBe(true);
    await pre.evaluate((el) => { el.scrollTop = el.scrollHeight; });
    await expect(previous).toBeInViewport();
    await expect(next).toBeInViewport();
    await expect(pdfRow.getByRole("button", { name: "Opnieuw uitlezen", exact: true })).toBeVisible();
    await expect(docs.getByRole("button", { name: "Opnieuw uitlezen", exact: true })).toHaveCount(1);
    for (const colorScheme of ["light", "dark"] as const) {
      await page.emulateMedia({ colorScheme });
      await page.screenshot({ path: `test-results/documents-${colorScheme}-desktop.png`, fullPage: true });
    }
    await page.emulateMedia({ colorScheme: "light" });
    await next.click();
    await expect(reader.locator("pre")).toHaveText("TWEE");
    await number.fill("3");
    await number.press("Enter");
    await expect(reader.getByRole("status")).toContainText("Op deze pagina is geen tekst gevonden. Controleer de PDF: het kan een afbeelding of een lege pagina zijn.");
    await number.fill("999");
    await number.press("Enter");
    await expect(number).toHaveValue("4");
    await expect(next).toBeDisabled();
    await expect(reader.locator("pre")).toHaveText(hostile);
    expect(await page.evaluate(() => "readerExecuted" in window)).toBe(false);
    await expect(reader.locator("script, img")).toHaveCount(0);
    await number.fill("2.9");
    await number.press("Tab");
    await expect(number).toHaveValue("2");
    await expect(reader.locator("pre")).toHaveText("TWEE");
    await number.fill("999");
    await number.press("Tab");
    await expect(number).toHaveValue("4");
    await expect(reader.locator("pre")).toHaveText(hostile);
    await number.fill("-5");
    await number.press("Enter");
    await expect(number).toHaveValue("1");
    await expect(reader.locator("pre")).toHaveText(layout);
  });

  await test.step("late pagina overschrijft nieuwere selectie niet; polling bewaart pagina", async () => {
    holdSecond = true;
    await next.click();
    await expect(reader.getByRole("status")).toHaveText("Pagina laden…");
    await expect.poll(() => secondStarted).toBe(true);
    await next.click();
    await expect(number).toHaveValue("3");
    releaseSecond();
    await secondReturned;
    await expect(reader).not.toContainText("LAAT ANTWOORD");
    await expect(reader.getByRole("status")).toContainText("Op deze pagina is geen tekst gevonden.");
    await previous.click();
    await expect(reader.locator("pre")).toHaveText("TWEE");
    const beforePoll = listReads;
    const beforePages = passageReads;
    await expect.poll(() => listReads, { timeout: 6_000 }).toBeGreaterThan(beforePoll);
    await expect(number).toHaveValue("2");
    await expect(reader.locator("pre")).toHaveText("TWEE");
    expect(passageReads).toBe(beforePages);
  });

  await test.step("bladeren en wisselen breken een lopende upload niet af", async () => {
    const upload = docs.getByRole("form", { name: "Bestand toevoegen", exact: true });
    const fromUrl = docs.getByRole("form", { name: "Toevoegen vanaf URL", exact: true });
    await expect(upload).toHaveCount(0);
    await expect(fromUrl).toHaveCount(0);
    await docs.getByRole("button", { name: "Document toevoegen", exact: true }).click();
    await expect(fromUrl).toBeVisible();
    await expect(upload.getByLabel("Kies een bestand")).toHaveAttribute("type", "file");
    await upload.getByLabel("PDF, HTML of tekstbestand, tot 50 MB").setInputFiles({ name: "upload.txt", mimeType: "text/plain", buffer: Buffer.from("synthetisch") });
    await upload.getByLabel("Brontype", { exact: true }).selectOption("jaarverslag");
    await upload.getByRole("button", { name: "Toevoegen", exact: true }).click();
    await expect.poll(() => uploadStarted).toBe(true);
    await previous.click();
    await expect(reader.locator("pre")).toHaveText(layout);
    await open(text.filename).click();
    await expect(reader).toHaveCount(0);
    const textReader = page.getByRole("region", { name: `Tekst van ${text.filename}` });
    await expect(textReader.getByRole("spinbutton", { name: "Passage", exact: true })).toHaveValue("1");
    await expect(textReader.locator("pre")).toContainText("Een lange tekstregel");
    await expect(textReader).not.toContainText("Fysieke pagina");
    expect(await textReader.locator("pre").evaluate((el) => getComputedStyle(el).whiteSpace)).toBe("pre-wrap");
    releaseUpload();
    await expect.poll(() => uploadReturned).toBe(true);
    await expect(docs.getByText("upload.txt is toegevoegd als Jaarverslag.", { exact: true })).toBeVisible();
    await docs.getByRole("button", { name: "Annuleren", exact: true }).click();
    await expect(fromUrl).toHaveCount(0);
    // Telefoon: de lezer over de volle breedte, met alleen de regel van het open document en zijn
    // acties erboven; Tekst sluiten sluit het document en gaat terug naar de lijst zonder acties.
    await page.setViewportSize({ width: 375, height: 812 });
    await expect(open(pdf.filename)).toBeHidden();
    for (const name of ["Opnieuw uitlezen", "Brontype wijzigen", "Downloaden", "Verwijderen"]) {
      await expect(row(text.filename).getByRole("button", { name, exact: true })).toBeVisible();
    }
    expect(await textReader.locator("pre").evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(true);
    await textReader.screenshot({ path: "test-results/reader-text-phone.png" });
    // Naast een lange bestandsnaam breekt "Sluiten" niet af.
    expect(await textReader.getByRole("button", { name: "Tekst sluiten", exact: true }).evaluate(lines)).toBe(1);
    await textReader.getByRole("button", { name: "Volgende", exact: true }).click();
    await expect(textReader.getByRole("spinbutton")).toHaveValue("2");
    await textReader.getByRole("button", { name: "Tekst sluiten", exact: true }).click();
    await expect(textReader).toHaveCount(0);
    await expect(open(text.filename)).toHaveAttribute("aria-expanded", "false");
    await expect(open(pdf.filename)).toBeVisible();
    for (const name of ["Opnieuw uitlezen", "Brontype wijzigen", "Downloaden", "Verwijderen"]) {
      await expect(docs.getByRole("button", { name, exact: true })).toHaveCount(0);
    }
    // "Document toevoegen" staat rechts naast de titel, niet eronder.
    const title = await docs.getByRole("heading", { name: "Alle documenten", exact: true }).boundingBox();
    const add = await docs.getByRole("button", { name: "Document toevoegen", exact: true }).boundingBox();
    expect(title && add && add.x > title.x + title.width && add.y < title.y + title.height).toBe(true);
    await open(pdf.filename).click();
    await expect(number).toHaveValue("1");
    await expect(reader.locator("pre")).toHaveText(layout);
  });

  await test.step("telefoon, kleurmodi, behouden kolommen en toetsenbord", async () => {
    await page.setViewportSize({ width: 375, height: 812 });
    for (const colorScheme of ["light", "dark"] as const) {
      await page.emulateMedia({ colorScheme });
      await page.screenshot({ path: `test-results/dossier-${colorScheme}-phone.png`, fullPage: true });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      // Na een klik op een tabblad blijft de focus op het tabblad.
      await tab("Bedrijfsdata").click();
      await expect(tab("Bedrijfsdata")).toBeFocused();
      // Op een telefoon is elke regel van Bedrijfsdata een blok (C1): de tabel past zonder
      // horizontaal schuiven.
      const table = page.getByRole("table", { name: "Bedrijfsdata LEES XAMS", exact: true });
      expect(await table.evaluate((el) => getComputedStyle(el).display)).toBe("block");
      const scroll = page.getByRole("region", { name: "Tabel LEES XAMS verschuiven", exact: true });
      await expect(scroll).toHaveAttribute("tabindex", "0");
      expect(await scroll.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(true);
      // Vanaf het laatste tabblad blijven statuslezing, het tabelgebied en de lokale
      // controlelink van Bedrijfsdata met het toetsenbord bereikbaar. De importknop is hier
      // geblokkeerd.
      await tab("Gegevens").focus();
      await page.keyboard.press("Tab");
      await expect(page.getByRole("button", { name: "Status opnieuw lezen", exact: true })).toBeFocused();
      await page.keyboard.press("Tab");
      await expect(scroll).toBeFocused();
      expect(await scroll.evaluate((el) => getComputedStyle(el).outlineStyle)).not.toBe("none");
      const check = page.getByRole("link", { name: "Gegevens controleren", exact: true });
      // "Gegevens controleren" opent Bevestiging en zet de focus aan het begin daarvan.
      await check.focus();
      await page.keyboard.press("Enter");
      await expect(tab("Bevestiging")).toHaveAttribute("aria-current", "page");
      await expect(page.locator("#bevestiging")).toBeFocused();
      expect(new URL(page.url()).hash).toBe("#bevestiging");
      await tab("Documenten").click();
      const pre = reader.locator("pre");
      expect(await pre.evaluate((el) => el.scrollWidth === el.clientWidth)).toBe(true);
      expect(await pre.evaluate((el) => getComputedStyle(el).whiteSpace)).toBe("pre-wrap");
      expect(await pre.evaluate((el) => getComputedStyle(el).fontFamily)).toContain("monospace");
      await reader.screenshot({ path: `test-results/reader-${colorScheme}-phone.png` });
      // Ook zonder geopend document past het tabblad Documenten op de telefoon.
      await reader.getByRole("button", { name: "Tekst sluiten", exact: true }).click();
      await expect(open(pdf.filename)).toBeVisible();
      await page.screenshot({ path: `test-results/documents-${colorScheme}-phone.png`, fullPage: true });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      await open(pdf.filename).click();
      await expect(reader.locator("pre")).toHaveText(layout);
    }
    await number.focus();
    await number.press("Tab");
    await expect(next).toBeFocused();
    expect(await next.evaluate((el) => getComputedStyle(el).outlineStyle)).not.toBe("none");
    await next.press("Enter");
    await expect(reader.locator("pre")).toHaveText("TWEE");
    const content = reader.getByRole("region", { name: "Pagina 2", exact: true });
    await content.focus();
    await expect(content).toBeFocused();
    expect(await content.evaluate((el) => getComputedStyle(el).outlineStyle)).not.toBe("none");
    await next.focus();
    await next.press("Enter");
    await next.press("Enter");
    await expect(number).toHaveValue("4");
    await expect(next).toBeDisabled();
    await expect(number).toBeFocused();
    await number.press("Shift+Tab");
    await expect(previous).toBeFocused();
    await previous.press("Enter");
    await previous.press("Enter");
    await previous.press("Enter");
    await expect(number).toHaveValue("1");
    await expect(previous).toBeDisabled();
    await expect(number).toBeFocused();
    await number.press("Tab");
    await expect(next).toBeFocused();
    expect(page.url()).toBe(new URL(`/aandelen/${securityId}#documenten`, test.info().project.use.baseURL).href);
    expect(await page.evaluate(() => [localStorage.length, sessionStorage.length])).toEqual([0, 0]);
  });

  await test.step("verwijderen na bevestiging sluit de leesweergave en ververst de lijst", async () => {
    const textRow = row(text.filename);
    const textReader = page.getByRole("region", { name: `Tekst van ${text.filename}` });
    const dialog = docs.getByRole("dialog", { name: `${text.filename} verwijderen`, exact: true });
    await page.setViewportSize({ width: 1280, height: 800 });
    await open(text.filename).click();
    await expect(textReader.locator("pre")).toContainText("Een lange tekstregel");
    await textRow.getByRole("button", { name: "Verwijderen", exact: true }).click();
    await expect(dialog).toContainText(text.filename);
    await expect(dialog).toContainText("Verwijderen kan niet ongedaan worden gemaakt.");
    await dialog.getByRole("button", { name: "Annuleren", exact: true }).click();
    await expect(dialog).toHaveCount(0);
    await expect(textReader).toBeVisible();
    expect(deleted).toEqual([]);
    const readsBeforeDelete = listReads;
    await textRow.getByRole("button", { name: "Verwijderen", exact: true }).click();
    await dialog.getByRole("button", { name: "Definitief verwijderen", exact: true }).click();
    await expect(docs.getByText(`${text.filename} is verwijderd.`, { exact: true })).toBeVisible();
    expect(deleted).toEqual([text.id]);
    await expect(textReader).toHaveCount(0);
    await expect(textRow).toHaveCount(0);
    expect(listReads).toBeGreaterThan(readsBeforeDelete);
    await open(pdf.filename).click();
    await expect(reader.locator("pre")).toHaveText(layout);
  });

  await test.step("fouten houden navigatie beschikbaar; heropenen ververst; nieuwe extractie sluit", async () => {
    failStatus = 503;
    await number.fill("1");
    // Eerst naar 2 en terug: laat juist de eerste pagina falen.
    await next.click();
    await previous.click();
    await expect(reader.getByRole("alert")).toContainText("De database is tijdelijk niet beschikbaar.");
    await expect(number).toHaveValue("1");
    const beforeRetry = passageReads;
    await number.focus();
    await number.press("Tab");
    await expect(next).toBeFocused();
    // Wacht kort om ook een onbedoelde asynchrone laadpoging te kunnen zien.
    await page.waitForTimeout(200);
    expect(passageReads).toBe(beforeRetry);
    await expect(reader.getByRole("alert")).toContainText("De database is tijdelijk niet beschikbaar.");
    failStatus = 0;
    await number.fill("1");
    await number.press("Enter");
    await expect(reader.locator("pre")).toHaveText(layout);
    expect(passageReads).toBe(beforeRetry + 1);
    await next.click();
    await expect(reader.locator("pre")).toHaveText("TWEE");
    await expect(previous).toBeEnabled();
    failStatus = 404;
    await previous.click();
    await expect(reader.getByRole("alert")).toContainText("opnieuw");
    const before404Retry = passageReads;
    await number.focus();
    await number.press("Tab");
    await expect(next).toBeFocused();
    await page.waitForTimeout(200);
    expect(passageReads).toBe(before404Retry);
    await expect(reader.getByRole("alert")).toContainText("opnieuw");
    failStatus = 0;
    await reader.locator("form").evaluate((form) => {
      if (!(form instanceof HTMLFormElement)) throw new Error("Lezerformulier ontbreekt");
      form.requestSubmit();
    });
    await expect(reader.locator("pre")).toHaveText(layout);
    expect(passageReads).toBe(before404Retry + 1);
    failStatus = 404;
    await next.click();
    await expect(reader.getByRole("alert")).toContainText("opnieuw");
    const readsBeforeOpen = listReads;
    failStatus = 0;
    // Op 1280 px sluit Tekst sluiten het document: de lijst houdt geen acties over.
    await reader.getByRole("button", { name: "Tekst sluiten", exact: true }).click();
    await expect(reader).toHaveCount(0);
    await expect(open(pdf.filename)).toHaveAttribute("aria-expanded", "false");
    for (const name of ["Opnieuw uitlezen", "Brontype wijzigen", "Downloaden", "Verwijderen"]) {
      await expect(docs.getByRole("button", { name, exact: true })).toHaveCount(0);
    }
    await open(pdf.filename).click();
    await expect.poll(() => listReads).toBeGreaterThan(readsBeforeOpen);
    await expect(number).toHaveValue("1");
    await expect(reader.locator("pre")).toHaveText(layout);
    malformed = true;
    await next.click();
    await expect(reader.getByRole("alert")).toContainText("onverwacht antwoord");
    malformed = false;
    await number.press("Enter");
    await expect(reader.locator("pre")).toHaveText("TWEE");
    extractionStatus = 503;
    await pdfRow.getByRole("button", { name: "Opnieuw uitlezen", exact: true }).click();
    await expect(docs.getByRole("alert")).toContainText("De database is tijdelijk niet beschikbaar.");
    await expect(number).toHaveValue("2");
    await expect(reader.locator("pre")).toHaveText("TWEE");
    await expect(reader.getByRole("button", { name: "Tekst sluiten", exact: true })).toBeVisible();
    extractionStatus = 0;
    extractionStarted = false;
    extractionHeld = new Promise<void>((resolve) => { releaseExtraction = resolve; });
    await pdfRow.getByRole("button", { name: "Opnieuw uitlezen", exact: true }).click();
    await expect.poll(() => extractionStarted).toBe(true);
    await expect(reader.locator("pre")).toHaveText("TWEE");
    // Bladeren blijft onafhankelijk van de lopende documentactie.
    await previous.click();
    await expect(reader.locator("pre")).toHaveText(layout);
    releaseExtraction();
    // De nieuwe extractie sluit de lezer meteen; het document blijft open met zijn acties.
    await expect(reader).toHaveCount(0);
    await expect(open(pdf.filename)).toHaveAttribute("aria-expanded", "true");
    await expect(pdfRow.getByRole("button", { name: "Opnieuw uitlezen", exact: true })).toBeVisible();
    pdf.extraction = extraction("gereed");
    await expect(reader.locator("pre")).toHaveText(layout, { timeout: 6_000 });
    await expect(number).toHaveValue("1");
    pdf.extraction = extraction("bezig");
    await expect(reader).toHaveCount(0, { timeout: 6_000 });
    pdf.extraction = extraction("gereed");
    await expect(reader.locator("pre")).toHaveText(layout, { timeout: 6_000 });
    failStatus = 401;
    await next.click();
    await expect(page.getByRole("heading", { name: "Ontgrendelen", exact: true })).toBeVisible();
    await expect(reader).toHaveCount(0);
  });
}
