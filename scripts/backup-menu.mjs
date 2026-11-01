// Beheermenu in Chromium voor scripts/verify-backup.sh: ontgrendelen, naar Beheer, en
// "Back-up maken" of "Herstellen" (kiezen en bevestigen); wacht tot de back-updienst de
// aanvraag heeft afgerond. Draait in de e2e-image in het stacknetwerk, via stdin:
//   docker compose run --rm -T e2e node --input-type=module - backup
//   docker compose run --rm -T e2e node --input-type=module - restore <bestand>
// De sleutel komt uit AIMM_API_KEY (omgeving) en wordt nooit geprint.
// Uitvoer: "MAIN <zichtbare tekst>" en "PNG <base64>". Exit 1 zonder "gereed".
import { chromium } from "@playwright/test";

const [action, file] = process.argv.slice(2);
const base = process.env.E2E_BASE_URL;
const target = process.env.E2E_WEB_TARGET;
const args = target ? [`--host-resolver-rules=MAP ${new URL(base).host} ${target}`] : [];

const browser = await chromium.launch({ args });
const page = await browser.newPage();
const main = page.getByRole("main");
try {
  await page.goto(base);
  await main.getByLabel("API-sleutel").fill(process.env.AIMM_API_KEY ?? "");
  await main.getByRole("button", { name: "Ontgrendelen" }).click();
  await main.getByRole("link", { name: "Beheer" }).click();
  await main.getByRole("heading", { name: "Back-ups" }).waitFor();
  await main.getByText("Back-ups laden…").waitFor({ state: "detached" });
  // Alleen een nieuwe melding telt: een eerdere "gereed" staat er mogelijk al.
  const before = await main.getByRole("status").allInnerTexts();
  let done;
  if (action === "backup") {
    await main.getByRole("button", { name: "Back-up maken" }).click();
    done = /^Back-up \(aimm-\S+-manual\.dump\) gereed\./;
  } else if (action === "restore" && file) {
    await main.getByRole("row").filter({ hasText: file }).getByRole("button", { name: "Herstellen" }).click();
    await main.getByRole("dialog").getByRole("button", { name: "Bevestig herstel" }).click();
    done = new RegExp(`^Herstel \\(${file.replaceAll(".", "\\.")}\\) gereed\\. Hersteld; vooraf bewaard als aimm-\\S+-pre-restore\\.dump`);
  } else {
    throw new Error("Gebruik: backup | restore <bestand>");
  }
  const deadline = Date.now() + 60_000;
  for (;;) {
    const texts = await main.getByRole("status").allInnerTexts();
    const text = texts.find((item) => done.test(item) && !before.includes(item));
    if (text) {
      console.log(`GEREED: ${text}`);
      break;
    }
    if (Date.now() > deadline) throw new Error(`geen nieuwe melding ${done} binnen 60 s`);
    await page.waitForTimeout(500);
  }
} catch (error) {
  console.log(`NIET GEREED: ${error.message.split("\n")[0]}`);
  process.exitCode = 1;
} finally {
  console.log(`MAIN ${(await main.innerText().catch(() => "")).replace(/\s*\n\s*/g, " | ")}`);
  console.log(`PNG ${(await page.screenshot({ fullPage: true })).toString("base64")}`);
  await browser.close();
}
