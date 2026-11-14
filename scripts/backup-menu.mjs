// Beheermenu in Chromium voor scripts/verify-backup.sh: ontgrendelen, naar Beheer, en
// "Back-up maken" of "Herstellen" (kiezen en bevestigen); wacht tot de back-updienst de
// aanvraag heeft afgerond: geslaagd, of bij restore-refused geweigerd wegens een andere
// schemaversie. Draait in de e2e-image in het stacknetwerk, via stdin:
//   docker compose run --rm -T e2e node --input-type=module - backup
//   docker compose run --rm -T e2e node --input-type=module - restore <bestand>
//   docker compose run --rm -T e2e node --input-type=module - restore-refused <bestand>
// De sleutel komt uit AIMM_API_KEY (omgeving) en wordt nooit geprint.
// Bij het openen toont Beheer de statusregel "Laatste back-up …" (als er back-ups zijn) en
// geen "… gereed." van een eerdere taak. Na "Back-up maken" meet het op 375 px dat de pagina
// niet horizontaal overloopt; bij herstellen staat "Annuleren" vóór "Bevestig herstel".
// Uitvoer: "MAIN <zichtbare tekst>", "PNG <base64>" en bij herstellen "BLOK <base64>"
// (screenshot van het bevestigingsblok). Exit 1 zonder "gereed".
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
  await page.getByRole("navigation", { name: "Hoofdmenu" }).getByRole("link", { name: "Beheer" }).click();
  await main.getByRole("heading", { name: "Back-ups" }).waitFor();
  await main.getByText("Back-ups laden…").waitFor({ state: "detached" });
  const rows = await main.getByRole("row").count();
  if (rows > 0) await main.getByRole("status").filter({ hasText: /^Laatste back-up / }).waitFor();
  // Alleen een nieuwe melding telt: een eerdere staat er mogelijk al.
  const notices = async () => [
    ...(await main.getByRole("status").allInnerTexts()),
    ...(await main.getByRole("alert").allInnerTexts()),
  ];
  const before = await notices();
  const old = before.find((item) => /\) gereed\./.test(item));
  if (old) throw new Error(`melding van een eerdere taak bij het openen: ${old}`);
  let done;
  if (action === "backup") {
    await main.getByRole("button", { name: "Back-up maken" }).click();
    done = /^Back-up \(aimm-\S+-manual\.dump\) gereed\./;
  } else if ((action === "restore" || action === "restore-refused") && file) {
    await main.getByRole("row").filter({ hasText: file }).getByRole("button", { name: "Herstellen" }).click();
    const dialog = main.getByRole("dialog");
    const order = await dialog.getByRole("button").allInnerTexts();
    if (order.join("|") !== "Annuleren|Bevestig herstel") throw new Error(`knoppen in het blok: ${order.join(", ")}`);
    console.log(`BLOK ${(await dialog.screenshot()).toString("base64")}`);
    await dialog.getByRole("button", { name: "Bevestig herstel" }).click();
    const name = file.replaceAll(".", "\\.");
    done =
      action === "restore"
        ? new RegExp(`^Herstel \\(${name}\\) gereed\\. Hersteld; vooraf bewaard als aimm-\\S+-pre-restore\\.dump`)
        : new RegExp(`^Mislukt: Herstel \\(${name}\\)\\. Niet hersteld: andere schemaversie`);
  } else {
    throw new Error("Gebruik: backup | restore <bestand> | restore-refused <bestand>");
  }
  const deadline = Date.now() + 60_000;
  for (;;) {
    const texts = await notices();
    const text = texts.find((item) => done.test(item) && !before.includes(item));
    if (text) {
      console.log(`GEREED: ${text}`);
      break;
    }
    if (Date.now() > deadline) throw new Error(`geen nieuwe melding ${done} binnen 60 s`);
    await page.waitForTimeout(500);
  }
  if (action === "backup") {
    await page.setViewportSize({ width: 375, height: 800 });
    const widths = await page.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
    console.log(`BREEDTE 375: scrollWidth ${widths[0]}, innerWidth ${widths[1]}`);
    if (widths[0] !== widths[1]) throw new Error("Beheer loopt op 375 px horizontaal over");
  }
} catch (error) {
  console.log(`NIET GEREED: ${error.message.split("\n")[0]}`);
  process.exitCode = 1;
} finally {
  console.log(`MAIN ${(await main.innerText().catch(() => "")).replace(/\s*\n\s*/g, " | ")}`);
  console.log(`PNG ${(await page.screenshot({ fullPage: true })).toString("base64")}`);
  await browser.close();
}
