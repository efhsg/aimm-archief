// Webproef F2.1 zoeken, via de web-ingang zoals de gebruiker; alleen via web-proof.sh in
// diens wegwerpproject, met de nepleverancier (scripts/eodhd-fake.mjs). Draait in de
// e2e-container: node --input-type=module - <key|nokey>   (script via stdin)
// Omgeving: E2E_BASE_URL, E2E_WEB_TARGET, AIMM_API_KEY, FAKE_URL (nepleverancier) en
// FAKE_EODHD_KEY (alleen om te controleren dat hij nergens verschijnt; nooit geprint).
import assert from "node:assert/strict";
import { chromium } from "@playwright/test";

const origin = process.env.E2E_BASE_URL;
const key = process.env.AIMM_API_KEY;
const fakeUrl = process.env.FAKE_URL;
const providerKey = process.env.FAKE_EODHD_KEY;
const [mode] = process.argv.slice(2);
assert(origin && key && fakeUrl && providerKey && ["key", "nokey"].includes(mode));

const count = async () => (await (await fetch(`${fakeUrl}/__count`)).json()).requests;
const fakeMode = async (name) => assert.equal((await fetch(`${fakeUrl}/__mode/${name}`, { method: "POST" })).status, 200);
async function expectCount(expected, what) {
  const actual = await count();
  assert.equal(actual, expected, `${what}: verwacht ${expected} leveranciersrequests, geteld ${actual}`);
  console.log(`REQUESTS ${actual} na: ${what}`);
}

const browser = await chromium.launch({ args: [
  `--host-resolver-rules=MAP ${new URL(origin).host} ${process.env.E2E_WEB_TARGET}`,
] });
const seen = [];
try {
  const context = await browser.newContext();
  const page = await context.newPage();
  // Elk API-antwoord dat de browser ziet; de leverancierssleutel mag er nooit in staan.
  page.on("response", async (response) => {
    if (new URL(response.url()).pathname.startsWith("/api/")) seen.push(await response.text().catch(() => ""));
  });
  const api = async (method, path, body, contentType = "application/json") => page.evaluate(
    async ({ method, path, body, contentType }) => {
      const response = await fetch(path, { method, headers: { "Content-Type": contentType }, body });
      return { status: response.status, body: await response.text() };
    }, { method, path, body, contentType });
  const field = (name) => page.locator(`form.create-security input[name="${name}"]`);
  const searchBox = page.getByLabel("Zoek op naam, ticker of ISIN");
  const search = page.getByRole("region", { name: "Aandeel zoeken" });

  await page.goto(origin);
  await page.getByLabel("API-sleutel").fill(key);
  await page.getByRole("button", { name: "Ontgrendelen", exact: true }).click();
  await page.getByRole("heading", { name: "Aandelen", exact: true }).waitFor();
  let requests = await count();

  if (mode === "nokey") {
    await page.goto(`${origin}/aandelen/nieuw`);
    await searchBox.fill("Verzonnen");
    await searchBox.press("Enter");
    await search.getByRole("alert").filter({ hasText: "geen leverancierssleutel" }).waitFor();
    assert((await search.getByRole("alert").innerText()).includes("handmatig"));
    await expectCount(requests, "zoeken zonder sleutel");
    await field("company_name").fill("Handmatig Voorbeeld N.V.");
    await field("name").fill("Handmatig Voorbeeld");
    await field("isin").fill("NL000HNDM001");
    await field("share_class").fill("Gewoon");
    await field("0-exchange").fill("XAMS");
    await field("0-symbol").fill("HNDM");
    await field("0-currency").fill("EUR");
    await page.getByRole("button", { name: "Aandeel aanmaken", exact: true }).click();
    await page.waitForURL(/\/aandelen\/[0-9a-f-]{36}$/);
    await page.getByRole("heading", { name: "Handmatig Voorbeeld", exact: true }).waitFor();
    await expectCount(requests, "handmatig aanmaken zonder sleutel");
    console.log("ZONDER SLEUTEL: melding in het zoekvak, handmatig aanmaken werkt");
  } else {
    // Openen en typen: nul requests.
    await page.goto(`${origin}/aandelen/nieuw`);
    await searchBox.pressSequentially("Verzonnen", { delay: 30 });
    await page.waitForTimeout(500);
    await expectCount(requests, "formulier openen en typen");

    // Enter: precies één request; daarna de knop: weer precies één.
    await searchBox.press("Enter");
    const groups = search.locator("form.search-result");
    await groups.first().waitFor();
    await expectCount(requests += 1, "Enter in het zoekvak");
    await search.getByRole("button", { name: "Zoeken", exact: true }).click();
    await search.getByRole("status").filter({ hasText: "Zoeken…" }).waitFor({ state: "detached" });
    await groups.first().waitFor();
    await expectCount(requests += 1, "klik op Zoeken");

    // Twee ISIN-groepen, de primaire eerst en voorgeselecteerd; de ETF ontbreekt.
    assert.equal(await groups.count(), 2);
    const text = await search.innerText();
    assert(!text.includes("ETF") && !text.includes("NL000VRZE001"), "andere typen horen te ontbreken");
    const first = groups.nth(0);
    assert((await first.locator("legend").innerText()).includes("NL000VRZN004"));
    assert((await groups.nth(1).locator("legend").innerText()).includes("US000VRZN009"));
    const rows = first.locator("tbody tr");
    assert.equal(await rows.count(), 3);
    assert.match(await rows.nth(0).innerText(), /VRZN \(primair\)\s+AS · XAMS\s+EUR/);
    assert.match(await rows.nth(1).innerText(), /0VRZ\s+LSE · XLON\s+onbekend/);
    assert.match(await rows.nth(2).innerText(), /VRZ\s+XYZ · MIC onbekend\s+EUR/);
    assert(await first.getByLabel("VRZN.AS kiezen").isChecked());
    assert(!(await first.getByLabel("0VRZ.LSE kiezen").isChecked()));
    console.log(`RESULTATEN ${JSON.stringify(text.split("\n").filter(Boolean))}`);

    // Kiezen: AS en LSE; nul requests en niets opgeslagen.
    const before = (await api("GET", "/api/v1/securities")).body;
    await first.getByLabel("0VRZ.LSE kiezen").check();
    await first.getByRole("button", { name: "Formulier invullen" }).click();
    await field("1-symbol").waitFor();
    await expectCount(requests, "resultaat kiezen");
    assert.equal((await api("GET", "/api/v1/securities")).body, before, "kiezen mag niets opslaan");
    const today = new Date().toISOString().slice(0, 10);
    const expected = {
      company_name: "Verzonnen Voorbeeld N.V.", name: "Verzonnen Voorbeeld N.V.", isin: "NL000VRZN004",
      share_class: "", "0-exchange": "XAMS", "0-symbol": "VRZN", "0-currency": "EUR", "0-quote_unit": "1",
      "0-provider": "eodhd", "0-code": "VRZN.AS", "0-valid_from": today, "0-valid_until": "",
      "1-exchange": "XLON", "1-symbol": "0VRZ", "1-currency": "", "1-quote_unit": "",
      "1-provider": "eodhd", "1-code": "0VRZ.LSE", "1-valid_from": today,
    };
    for (const [name, value] of Object.entries(expected)) {
      assert.equal(await field(name).inputValue(), value, `veld ${name}`);
    }
    assert.equal(await page.locator('form.create-security input[name="2-symbol"]').count(), 0);
    console.log(`INGEVULD ${JSON.stringify(expected)}`);

    // Wijzigbaar; de eigenaar vult aandelenklasse, valuta en koerseenheid zelf in.
    await field("name").fill("Verzonnen Voorbeeld");
    await field("share_class").fill("Gewoon");
    await field("1-currency").fill("GBP");
    await field("1-quote_unit").fill("0.01");
    await page.getByRole("button", { name: "Aandeel aanmaken", exact: true }).click();
    await page.waitForURL(/\/aandelen\/[0-9a-f-]{36}$/);
    await page.getByRole("heading", { name: "Verzonnen Voorbeeld", exact: true }).waitFor();
    const securityId = new URL(page.url()).pathname.split("/").at(-1);
    const created = JSON.parse((await api("GET", `/api/v1/securities/${securityId}`)).body);
    assert.equal(created.share_class, "Gewoon");
    assert.deepEqual(created.listings.map((l) => [l.exchange, l.symbol, l.currency, l.quote_unit,
      l.provider_identifiers.map((i) => `${i.provider}:${i.code}:${i.valid_from}`).join()]).sort(), [
      ["XAMS", "VRZN", "EUR", "1", `eodhd:VRZN.AS:${today}`],
      ["XLON", "0VRZ", "GBP", "0.01", `eodhd:0VRZ.LSE:${today}`],
    ]);
    await expectCount(requests, "aandeel aanmaken");
    console.log(`AANGEMAAKT ${securityId}`);

    // Dossier, bedrijfsdata en een document: nul requests, ook met de sleutel in de API.
    await page.reload();
    await page.getByRole("region", { name: "Bedrijfsdata" }).getByRole("table").first().waitFor();
    assert((await page.locator("article").innerText()).includes("VRZN.AS"));
    const base = `/api/v1/securities/${securityId}`;
    assert.equal((await api("GET", `${base}/company-data`)).status, 200);
    const listing = created.listings.find((l) => l.exchange === "XAMS").id;
    assert.equal((await api("GET", `${base}/listings/${listing}/company-data/eod`)).status, 200);
    const added = await api("POST", `${base}/documents?filename=notulen.txt`, "synthetische notulen", "text/plain");
    assert.equal(added.status, 201, added.body);
    assert.equal((await api("GET", `${base}/documents`)).status, 200);
    await expectCount(requests, "dossier, bedrijfsdata en document toevoegen");

    // Opnieuw zoeken naar dezelfde term: het bestaande aandeel geeft geen melding, maar
    // aanmaken geeft de bestaande weigering.
    await page.goto(`${origin}/aandelen/nieuw`);
    await searchBox.fill("NL000VRZN004");
    await searchBox.press("Enter");
    await groups.first().waitFor();
    await expectCount(requests += 1, "zoeken op ISIN");
    // ADR: een eigen groep, US wijst niet op één beurs.
    await groups.nth(1).getByRole("button", { name: "Formulier invullen" }).click();
    await page.locator('form.create-security input[name="0-symbol"][value="VRZNY"]').waitFor();
    assert.equal(await field("0-exchange").inputValue(), "");
    assert.equal(await field("0-currency").inputValue(), "USD");
    assert.equal(await field("isin").inputValue(), "US000VRZN009");
    await groups.nth(0).getByRole("button", { name: "Formulier invullen" }).click();
    await page.locator('form.create-security input[name="isin"][value="NL000VRZN004"]').waitFor();
    await field("share_class").fill("Gewoon");
    await page.getByRole("button", { name: "Aandeel aanmaken", exact: true }).click();
    await page.getByRole("alert").filter({ hasText: "Aanmaken mislukt" }).waitFor();
    console.log(`BESTAAND ${await page.getByRole("alert").filter({ hasText: "Aanmaken mislukt" }).innerText()}`);
    await expectCount(requests, "ADR kiezen en bestaand aandeel weigeren");

    // Ongeldige zoekterm: geweigerd zonder request; ook de browser laat < 2 tekens niet door.
    for (const q of ["", "%20%20", "a", "%20a%20", "x".repeat(101)]) {
      const response = await api("GET", `/api/v1/securities/search?q=${q}`);
      assert.equal(response.status, 422, `q=${q}: ${response.body}`);
    }
    await searchBox.fill("a");
    await searchBox.press("Enter");
    await page.waitForTimeout(300);
    await expectCount(requests, "ongeldige zoektermen");

    // Leveranciersfouten: duidelijke melding, één request per poging, formulier blijft werken.
    for (const [name, text] of [["invalid", "onleesbaar antwoord"], ["blocked", "HTTP 403"]]) {
      await fakeMode(name);
      await searchBox.fill("Verzonnen");
      await searchBox.press("Enter");
      const alert = search.getByRole("alert").filter({ hasText: text });
      await alert.waitFor();
      const message = await alert.innerText();
      assert(message.includes("handmatig") && !message.includes("Traceback"), message);
      await expectCount(requests += 1, `leverancier in modus ${name}`);
      console.log(`FOUT ${name}: ${message}`);
    }
    await fakeMode("normal");
    await field("company_name").fill("Handmatig N.V.");
    assert.equal(await field("company_name").inputValue(), "Handmatig N.V.");
    assert(await page.getByRole("button", { name: "Aandeel aanmaken", exact: true }).isEnabled());

    // Zonder sessie: 401 en geen request.
    const anonymous = await browser.newContext();
    const other = await anonymous.newPage();
    await other.goto(origin);
    const denied = await other.evaluate(async () => (await fetch("/api/v1/securities/search?q=Verzonnen")).status);
    assert.equal(denied, 401);
    await anonymous.close();
    await expectCount(requests, "zoeken zonder sessie");
  }

  // De sleutel staat nergens in wat de browser zag of bewaart.
  const storage = await page.evaluate(() => JSON.stringify({ ...localStorage }) + JSON.stringify({ ...sessionStorage }));
  const cookies = JSON.stringify(await context.cookies());
  const haystack = [...seen, storage, cookies, await page.content()];
  assert(!haystack.some((item) => item.includes(providerKey)), "leverancierssleutel zichtbaar in de browser");
  console.log(`SLEUTEL niet in ${seen.length} API-antwoorden, opslag, cookies of pagina`);
  console.log(`F2.1 ZOEKEN WEB ${mode} GESLAAGD`);
} finally {
  await browser.close();
}
