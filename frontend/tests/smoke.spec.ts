import { expect, test } from "@playwright/test";
import { verifyDocumentReader } from "./document-reader";
import { verifyCompanyImports } from "./company-imports";
import { verifyNotesLock } from "./notes-lock";

// De belangrijkste browserketen: eerst de echte toegang en opslag, daarna de
// documentlezer met een nagebootste API. Vereist een geseed aandeel.
test("ontgrendelen, hernoemen, opnieuw lezen en documenttekst controleren", async ({ page }) => {
  const key = process.env.AIMM_API_KEY;
  if (!key) throw new Error("AIMM_API_KEY ontbreekt");
  const newName = process.env.E2E_NEW_NAME ?? `AIMM Demo-aandeel ${Date.now()}`;
  const main = page.getByRole("main");
  const keyField = main.getByLabel("API-sleutel");
  const nameField = main.getByLabel("Naam");

  await page.goto("/");
  await expect(main.getByRole("heading", { name: "Ontgrendelen" })).toBeVisible();

  await keyField.fill("onjuiste-sleutel");
  await main.getByRole("button", { name: "Ontgrendelen" }).click();
  await expect(main.getByRole("alert")).toContainText("Onjuiste sleutel");
  await expect(keyField).toHaveValue("");

  await keyField.fill(key);
  await main.getByRole("button", { name: "Ontgrendelen" }).click();
  await expect(main.getByRole("heading", { name: "Aandelen" })).toBeVisible();
  await expect(nameField).not.toHaveValue("");
  await expect(main.getByText("Fictief").first()).toBeVisible();
  // De sessiecookie zoals de browser hem bewaart: HttpOnly (niet leesbaar voor
  // JavaScript), Strict en alleen voor /api/v1. document.cookie op / bewijst dat niet,
  // omdat de cookie daar door zijn pad al ontbreekt.
  const session = (await page.context().cookies()).find((c) => c.name === "aimm_session");
  expect(session).toMatchObject({ httpOnly: true, sameSite: "Strict", path: "/api/v1" });

  // Een ongeldige naam: foutmelding, de invoer blijft staan, geen succes.
  await nameField.fill("   ");
  await main.getByRole("button", { name: "Opslaan" }).click();
  await expect(main.getByRole("alert")).toContainText("Ongeldige naam");
  await expect(nameField).toHaveValue("   ");
  await expect(main.getByText("Opgeslagen.")).toHaveCount(0);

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
  await main.getByRole("button", { name: "Opslaan" }).click();
  await expect(main.getByText("Opslaan…")).toBeVisible();
  await expect(nameField).not.toBeEditable();
  await nameField.focus();
  await page.keyboard.type(" nieuwe invoer tijdens opslaan");
  await expect(nameField).toHaveValue(`  ${newName}  `);
  release();
  await expect(main.getByText("Opgeslagen.")).toBeVisible();
  await page.unroute("**/api/v1/securities/*");
  await expect(nameField).toHaveValue(newName);
  await expect(main.getByRole("heading", { level: 3 })).toHaveText(`${newName}Fictief`);
  await expect(main.getByRole("button", { name: newName })).toBeVisible();
  expect(reads).toEqual([]);

  // Onafhankelijk opnieuw lezen: een nieuwe paginalading haalt alles opnieuw op.
  await page.reload();
  await expect(nameField).toHaveValue(newName);

  await main.getByRole("button", { name: "Vergrendelen" }).click();
  await expect(main.getByRole("heading", { name: "Ontgrendelen" })).toBeVisible();
  await page.reload();
  await expect(main.getByRole("heading", { name: "Ontgrendelen" })).toBeVisible();

  console.log(`HERNOEMD: ${newName}`);
  await test.step("documenttekst lezen met nagebootste API", () => verifyDocumentReader(page));
  await test.step("notitietekst overleeft vergrendelen met nagebootste API", () => verifyNotesLock(page));
  await test.step("importuitkomsten en statusherstel met nagebootste API", () => verifyCompanyImports(page));
});
