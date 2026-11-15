import { expect, test } from "@playwright/test";
import { verifyDocumentReader } from "./document-reader";
import { verifyCompanyImports } from "./company-imports";
import { verifyNotesLock } from "./notes-lock";
import { verifyOverview } from "./overview";

// De belangrijkste browserketen: eerst de echte toegang en opslag (hernoemen in Gegevens in
// het dossier), daarna de documentlezer met een nagebootste API. Vereist een geseed aandeel.
test("ontgrendelen, hernoemen, opnieuw lezen en documenttekst controleren", async ({ page }) => {
  const key = process.env.AIMM_API_KEY;
  if (!key) throw new Error("AIMM_API_KEY ontbreekt");
  const newName = process.env.E2E_NEW_NAME ?? `AIMM Demo-aandeel ${Date.now()}`;
  const main = page.getByRole("main");
  const menu = page.getByRole("navigation", { name: "Hoofdmenu" });
  const keyField = main.getByLabel("API-sleutel");
  // Gegevens in het dossier: het aandeel met zijn naamveld.
  const detail = main.locator("#gegevens article");
  const nameField = detail.getByLabel("Naam", { exact: true });

  // Vergrendeld: alleen de kaart Ontgrendelen, zonder menu en zonder paginakop.
  await page.goto("/");
  await expect(main.getByRole("heading", { name: "Ontgrendelen" })).toBeVisible();
  await expect(menu).toHaveCount(0);
  await expect(main.getByRole("heading", { level: 1 })).toHaveCount(0);

  await keyField.fill("onjuiste-sleutel");
  await main.getByRole("button", { name: "Ontgrendelen" }).click();
  await expect(main.getByRole("alert")).toContainText("Onjuiste sleutel");
  await expect(keyField).toHaveValue("");

  await keyField.fill(key);
  await main.getByRole("button", { name: "Ontgrendelen" }).click();
  await expect(main.getByRole("heading", { name: "Aandelen", exact: true })).toHaveCount(1);
  await expect(menu.getByRole("link", { name: "Aandelen" })).toHaveAttribute("aria-current", "page");
  const columns = main.getByRole("table").getByRole("columnheader");
  await expect(columns).toHaveText(["Aandeel", "Notering", "ISIN", "Valuta"]);
  await expect(main.getByText("Details", { exact: true })).toHaveCount(0);
  const demo = main.getByRole("row").filter({ hasText: "Fictief" }).first();
  await expect(demo).toBeVisible();
  // De sessiecookie zoals de browser hem bewaart: HttpOnly (niet leesbaar voor
  // JavaScript), Strict en alleen voor /api/v1. document.cookie op / bewijst dat niet,
  // omdat de cookie daar door zijn pad al ontbreekt.
  const session = (await page.context().cookies()).find((c) => c.name === "aimm_session");
  expect(session).toMatchObject({ httpOnly: true, sameSite: "Strict", path: "/api/v1" });

  // Naar het dossier van het fictieve aandeel; daar hernoemen in Gegevens.
  await demo.getByRole("link").click();
  await expect(page).toHaveURL(/\/aandelen\/[0-9a-f-]{36}$/);
  await expect(menu.getByRole("link", { name: "Aandelen" })).toHaveAttribute("aria-current", "page");
  await expect(nameField).not.toHaveValue("");
  // Alle onderdelen geladen; daarna telt elke GET als extra lezing.
  await page.waitForLoadState("networkidle");

  // Tabbladen: zeven in vaste volgorde, één actief en één onderdeel zichtbaar; zonder hash
  // Overzicht. Wisselen doet geen verzoek aan de API.
  const tabs = main.getByRole("navigation", { name: "Onderdelen van het dossier", exact: true });
  const order = ["Overzicht", "Documenten", "Notities", "Bevestiging", "Snapshots", "Bedrijfsdata", "Gegevens"];
  const tab = (name: string) => tabs.getByRole("link", { name: new RegExp(`^${name}`) });
  const shown = async (name: string) => {
    await expect(tabs.locator('[aria-current="page"]')).toHaveCount(1);
    await expect(tab(name)).toHaveAttribute("aria-current", "page");
    await expect(main.locator(".dossier-part:not([hidden])")).toHaveCount(1);
    await expect(main.locator(`#${name.toLowerCase()}`)).toBeVisible();
  };
  await expect(tabs.getByRole("link")).toHaveText(order.map((name) => new RegExp(`^${name}`)));
  await shown("Overzicht");
  const tabReads: string[] = [];
  const countRead = (request: { url: () => string }) => {
    if (request.url().includes("/api/v1/")) tabReads.push(request.url());
  };
  page.on("request", countRead);
  for (const name of order) {
    await tab(name).click();
    await shown(name);
    expect(new URL(page.url()).hash).toBe(`#${name.toLowerCase()}`);
  }
  page.off("request", countRead);
  expect(tabReads).toEqual([]);
  // Het adres is de hash: herladen houdt Snapshots, terug in de browser opent het weer.
  await tab("Snapshots").click();
  await page.reload();
  await shown("Snapshots");
  await tab("Bevestiging").click();
  await shown("Bevestiging");
  await page.goBack();
  await shown("Snapshots");
  await tab("Gegevens").click();
  await shown("Gegevens");
  await page.waitForLoadState("networkidle");

  // Een ongeldige naam: foutmelding, de invoer blijft staan, geen succes.
  await nameField.fill("   ");
  await detail.getByRole("button", { name: "Opslaan" }).click();
  await expect(detail.getByRole("alert")).toContainText("Ongeldige naam");
  await expect(nameField).toHaveValue("   ");
  await expect(detail.getByText("Opgeslagen.")).toHaveCount(0);

  // Herstel: geldige naam. De UI gebruikt het antwoord van de PATCH, zonder extra GET.
  // De PATCH wordt vastgehouden (in de browser, die web via host-resolver-rules bereikt):
  // tijdens het opslaan kan geen invoer verloren gaan.
  const reads: string[] = [];
  page.on("request", (request) => {
    if (request.method() === "GET" && request.url().includes("/api/v1/")) reads.push(request.url());
  });
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.route("**/api/v1/securities/*", async (route) => {
    if (route.request().method() !== "PATCH") return route.fallback();
    await held;
    await route.continue();
  });
  await nameField.fill(`  ${newName}  `);
  await detail.getByRole("button", { name: "Opslaan" }).click();
  await expect(detail.getByText("Opslaan…")).toBeVisible();
  await expect(nameField).not.toBeEditable();
  await nameField.focus();
  await page.keyboard.type(" nieuwe invoer tijdens opslaan");
  await expect(nameField).toHaveValue(`  ${newName}  `);
  release();
  await expect(detail.getByText("Opgeslagen.")).toBeVisible();
  await page.unroute("**/api/v1/securities/*");
  await expect(nameField).toHaveValue(newName);
  await expect(main.getByRole("heading", { level: 1 })).toHaveText(newName);
  expect(reads).toEqual([]);

  // Onafhankelijk opnieuw lezen: een nieuwe paginalading haalt alles opnieuw op.
  await page.reload();
  await expect(nameField).toHaveValue(newName);

  // Op een telefoon (375 px) loopt geen scherm horizontaal over; Aandelen blijft actief
  // onder /aandelen/. De tabbladrij scrolt zelf, met het actieve tabblad in beeld, en staat
  // niet vast bij scrollen.
  const overflow = () => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  await page.setViewportSize({ width: 375, height: 800 });
  await shown("Gegevens");
  expect(await overflow(), "dossier").toBe(0);
  // Aandeel verwijderen: pas actief bij de exact getypte naam, en ook het open blok loopt niet
  // over. Annuleren laat het aandeel staan.
  const removal = main.getByRole("region", { name: "Aandeel verwijderen", exact: true });
  await removal.getByRole("button", { name: "Aandeel verwijderen" }).click();
  const confirm = removal.getByRole("button", { name: "Definitief verwijderen" });
  const typed = removal.getByLabel("Typ de naam om te bevestigen");
  await expect(confirm).toBeDisabled();
  await typed.fill(newName.slice(0, -1));
  await expect(confirm).toBeDisabled();
  await typed.fill(newName);
  await expect(confirm).toBeEnabled();
  await expect(removal.getByText(/back-up/i).first()).toBeVisible();
  expect(await overflow(), "dossier met verwijderblok").toBe(0);
  await removal.getByRole("button", { name: "Annuleren" }).click();
  await expect(confirm).toHaveCount(0);
  const row = tabs.getByRole("list");
  expect(await row.evaluate((el) => el.scrollWidth > el.clientWidth)).toBe(true);
  await expect.poll(() => row.evaluate((el) => el.scrollLeft)).toBeGreaterThan(0);
  // Het actieve tabblad staat helemaal binnen de zichtbare rij, ook als een eerder tabblad
  // later breder wordt (een later geladen aantal).
  const inView = () => tab("Gegevens").evaluate((el) => {
    const box = el.closest("ul")?.getBoundingClientRect();
    const place = el.getBoundingClientRect();
    return box !== undefined && place.left >= box.left - 0.5 && place.right <= box.right + 0.5;
  });
  await expect.poll(inView).toBe(true);
  await tab("Overzicht").evaluate((el) => {
    const wider = document.createElement("span");
    wider.className = "e2e-wider";
    wider.style.cssText = "display:inline-block;width:120px";
    el.append(wider);
  });
  await expect.poll(inView).toBe(true);
  await tabs.locator(".e2e-wider").evaluate((el) => el.remove());
  await expect(tabs).toHaveCSS("position", "static");
  // De startpagina als laatste: die leest bij het laden, zodat herladen na vergrendelen 401 geeft.
  for (const [path, title] of [["/aandelen/nieuw", "Nieuw aandeel"], ["/beheer", "Beheer"], ["/", "Aandelen"]] as const) {
    await page.goto(path);
    await expect(main.getByRole("heading", { level: 1, name: title })).toBeVisible();
    await expect(main.getByText(/laden…/)).toHaveCount(0);
    expect(await overflow(), path).toBe(0);
    if (path === "/aandelen/nieuw") {
      await expect(menu.getByRole("link", { name: "Aandelen" })).toHaveAttribute("aria-current", "page");
    }
  }

  // Vergrendelen in de kop: weer alleen de kaart, zonder menu; ook na herladen.
  await page.getByRole("banner").getByRole("button", { name: "Vergrendelen" }).click();
  await expect(main.getByRole("heading", { name: "Ontgrendelen" })).toBeVisible();
  await expect(menu).toHaveCount(0);
  await expect(main.getByRole("heading", { level: 1 })).toHaveCount(0);
  await page.reload();
  await expect(main.getByRole("heading", { name: "Ontgrendelen" })).toBeVisible();
  expect(await overflow(), "Ontgrendelen").toBe(0);
  // Nieuw aandeel leest zelf niets, maar controleert bij het openen de toegang.
  await page.goto("/aandelen/nieuw");
  await expect(main.getByRole("heading", { name: "Ontgrendelen" })).toBeVisible();
  await expect(menu).toHaveCount(0);
  await expect(main.getByRole("heading", { level: 1 })).toHaveCount(0);
  await page.setViewportSize({ width: 1280, height: 720 });

  console.log(`HERNOEMD: ${newName}`);
  await test.step("documenttekst lezen met nagebootste API", () => verifyDocumentReader(page));
  await test.step("notitietekst overleeft vergrendelen met nagebootste API", () => verifyNotesLock(page));
  await test.step("importuitkomsten en statusherstel met nagebootste API", () => verifyCompanyImports(page));
  await test.step("overzicht met snapshot, herlezen en Laatste notitie met nagebootste API", () => verifyOverview(page));
});
