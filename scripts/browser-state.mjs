// Browsercontrole voor scripts/verify-1b.sh: toont de pagina een verwachte tekst in
// <main>? Draait in de e2e-image in het stacknetwerk; het script komt via stdin:
//   docker compose run --rm -T e2e node --input-type=module - "<tekst>" [--unlock]
// Met --unlock ontgrendelt het eerst met AIMM_API_KEY (uit de omgeving, nooit geprint).
// Uitvoer: "MAIN <zichtbare tekst>" en "PNG <base64>" (screenshot; verify-1b.sh
// schrijft die naar artifacts/). Exit 1 als de tekst niet verschijnt.
import { chromium } from "@playwright/test";

const [expected, ...flags] = process.argv.slice(2);
const base = process.env.E2E_BASE_URL;
const target = process.env.E2E_WEB_TARGET;
const args = target ? [`--host-resolver-rules=MAP ${new URL(base).host} ${target}`] : [];

const browser = await chromium.launch({ args });
const page = await browser.newPage();
const main = page.getByRole("main");
try {
  await page.goto(base);
  if (flags.includes("--unlock")) {
    await main.getByLabel("API-sleutel").fill(process.env.AIMM_API_KEY ?? "");
    await main.getByRole("button", { name: "Ontgrendelen" }).click();
  }
  await main.getByText(expected).first().waitFor({ timeout: 15_000 });
  console.log(`GEVONDEN: ${expected}`);
} catch (error) {
  console.log(`NIET GEVONDEN: ${expected} (${error.message.split("\n")[0]})`);
  process.exitCode = 1;
} finally {
  console.log(`MAIN ${(await main.innerText().catch(() => "")).replace(/\s*\n\s*/g, " | ")}`);
  console.log(`PNG ${(await page.screenshot({ fullPage: true })).toString("base64")}`);
  await browser.close();
}
