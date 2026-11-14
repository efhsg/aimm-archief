// Leest de bedrijfsdata van één effect via API en dossier, zoals de gebruiker; alleen
// lokaal, de API roept de leverancier hiervoor niet aan. Voor scripts/verify-f2.6.sh en
// scripts/verify-backup.sh:
//   node --input-type=module - <effect-id>   (in de e2e-container, via stdin)
// Uitvoer: "API <sha256>" over alle API-antwoorden, per dataset het aantal feiten, en
// de tekst van de dossiersectie Bedrijfsdata ("DOSSIER …"). Gelijke uitvoer = gelijke data.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { chromium } from "@playwright/test";

const origin = process.env.E2E_BASE_URL;
const key = process.env.AIMM_API_KEY;
const [securityId] = process.argv.slice(2);
assert(origin && key && securityId);
const browser = await chromium.launch({ args: [
  `--host-resolver-rules=MAP ${new URL(origin).host} ${process.env.E2E_WEB_TARGET}`,
] });
try {
  const page = await browser.newPage();
  await page.goto(origin);
  await page.getByLabel("API-sleutel").fill(key);
  await page.getByRole("button", { name: "Ontgrendelen", exact: true }).click();
  await page.getByRole("heading", { name: "Aandelen", exact: true }).waitFor();
  const get = async (path) => page.evaluate(async (path) => {
    const response = await fetch(path, { headers: { Accept: "application/json" } });
    return { status: response.status, body: await response.json() };
  }, path);
  const base = `/api/v1/securities/${securityId}`;
  const overview = await get(`${base}/company-data`);
  assert.equal(overview.status, 200, JSON.stringify(overview.body));
  const answers = [overview.body];
  for (const status of overview.body.datasets) {
    const detail = await get(`${base}/listings/${status.listing_id}/company-data/${status.dataset}`);
    assert.equal(detail.status, 200, JSON.stringify(detail.body));
    answers.push(detail.body);
    const { prices, capital_actions: actions } = detail.body;
    console.log(`DATASET ${status.dataset} ${status.freshness} prijzen ${prices.length} handelingen ${actions.length}`
      + ` laatste-slot ${prices.at(-1)?.close ?? "-"} eerste-bedrag ${actions[0]?.amount ?? "-"}`);
  }
  console.log(`API ${createHash("sha256").update(JSON.stringify(answers)).digest("hex")}`);

  await page.goto(`${origin}/aandelen/${securityId}#bedrijfsdata`);
  const section = page.getByRole("region", { name: "Bedrijfsdata" });
  await section.getByRole("table").first().waitFor();
  for (const line of (await section.innerText()).split("\n").filter(Boolean)) console.log(`DOSSIER ${line}`);
} finally {
  await browser.close();
}
