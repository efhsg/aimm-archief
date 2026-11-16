// Browsercontrole voor scripts/verify-f2.6-live.sh: toont de pagina een verwachte tekst in
// <main>? Draait in de e2e-image in het stacknetwerk; het script komt via stdin:
//   docker compose run --rm -T e2e node --input-type=module - "<tekst>" [--unlock]
// Met --unlock ontgrendelt het eerst met AIMM_API_KEY (uit de omgeving, nooit geprint).
// Uitvoer: "MAIN <zichtbare tekst>" en "PNG <base64>" (screenshot; het aanroepende
// script schrijft die naar artifacts/). Exit 1 als de tekst niet verschijnt.
import { chromium, expect } from "@playwright/test";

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
  if (flags.includes("--imports")) {
    await main.getByRole("heading", { name: "Aandelen", exact: true }).waitFor({ timeout: 15_000 });
    const module = await import("data:text/javascript;base64," +
      Buffer.from(process.env.IMPORT_BROWSER_SCRIPT).toString("base64"));
    await module.default(page, flags, expect);
  } else {
    await main.getByText(expected).first().waitFor({ timeout: 15_000 });
  }
  console.log(`GEVONDEN: ${expected}`);
} catch (error) {
  console.log(`NIET GEVONDEN: ${expected} (${error.message.split("\n")[0]})`);
  process.exitCode = 1;
} finally {
  console.log(`MAIN ${(await main.innerText().catch(() => "")).replace(/\s*\n\s*/g, " | ")}`);
  console.log(`PNG ${(await page.screenshot({ fullPage: true })).toString("base64")}`);
  await browser.close();
}
