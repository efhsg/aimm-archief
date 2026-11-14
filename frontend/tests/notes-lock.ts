import { expect, type Page } from "@playwright/test";

// Onopgeslagen notitietekst overleeft vergrendelen en ontgrendelen, ongeacht welk dossieronderdeel
// de 401 krijgt: hier de automatische Documenten-poll en de opslag zelf. Nagebootste API.
export async function verifyNotesLock(page: Page) {
  const securityId = "44444444-4444-4444-8444-444444444444";
  const base = `/api/v1/securities/${securityId}`;
  let expired = false;
  let unlocks = 0;
  let rereadFails = false;
  const now = "2026-11-12T10:00:00Z";
  const busy = {
    id: "55555555-5555-4555-8555-555555555555", security_id: securityId, filename: "bezig.pdf",
    media_type: "application/pdf", size_bytes: 1, sha256: "b".repeat(64), added_at: now,
    source_type: "jaarverslag", source_description: null, withdrawn_at: null, origins: [],
    extraction: { status: "bezig", extractor: "fixture", extractor_version: "1", item_count: null,
      empty_count: null, reason: null, started_at: now, finished_at: null },
  };

  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const method = route.request().method();
    if (path === "/api/v1/auth/unlock") {
      unlocks++;
      expired = false;
      return route.fulfill({ status: 204 });
    }
    if (expired) return route.fulfill({ status: 401, json: { detail: "Niet ontgrendeld" } });
    if (path === base && rereadFails) return route.fulfill({ status: 503, json: { detail: "Database niet beschikbaar" } });
    if (path === base) return route.fulfill({ json: {
      id: securityId, name: "Notitietest", symbol: "NOTE", exchange: "XAMS", currency: "EUR",
      is_fictitious: true, company_id: securityId, company_name: "Notitietest", isin: null, share_class: null,
      listings: [{ id: securityId, symbol: "NOTE", exchange: "XAMS", currency: "EUR",
        quote_unit: "eenheid", provider_identifiers: [] }],
    } });
    if (path === `${base}/notes` && method === "GET") return route.fulfill({ json: [] });
    if (path === `${base}/notes` && method === "POST") {
      const body = route.request().postDataJSON() as { title: string; content: unknown };
      return route.fulfill({ status: 201, json: {
        id: "66666666-6666-4666-8666-666666666666", security_id: securityId, title: body.title,
        content: body.content, schema_version: 1, revision: 1, created_at: now, updated_at: now,
      } });
    }
    if (path === `${base}/documents`) return route.fulfill({ json: [busy] });
    if (path === `${base}/company-data`) return route.fulfill({ json: { datasets: [], import_available: false } });
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });

  await page.goto(`/aandelen/${securityId}#notities`);
  const main = page.getByRole("main");
  const tabs = main.getByRole("navigation", { name: "Onderdelen van het dossier", exact: true });
  const tab = (name: string) => tabs.getByRole("link", { name: new RegExp(`^${name}`) });
  const notes = page.getByRole("region", { name: "Notities", exact: true });
  const title = notes.getByLabel("Titel", { exact: true });
  const editor = notes.getByLabel("Notitie", { exact: true });
  const unlockHeading = main.getByRole("heading", { name: "Ontgrendelen" });
  const unlock = async () => {
    await main.getByLabel("API-sleutel").fill("fixture-sleutel");
    await main.getByRole("button", { name: "Ontgrendelen" }).click();
    await expect(unlockHeading).toHaveCount(0);
  };
  const kept = async (...texts: string[]) => {
    await expect(title).toHaveValue("Vraag");
    for (const text of texts) await expect(editor).toContainText(text);
    await expect(notes.getByText("Niet opgeslagen", { exact: true })).toBeVisible();
  };

  await notes.getByRole("button", { name: "Nieuwe notitie" }).click();
  await title.fill("Vraag");
  await editor.click();
  await page.keyboard.type("POLLTEKST");
  await kept("POLLTEKST");
  // Een tabbladwissel laat de onopgeslagen tekst staan.
  await tab("Bevestiging").click();
  await expect(notes).toHaveCount(0);
  await tab("Notities").click();
  await kept("POLLTEKST");

  // Sessie verloopt; de Documenten-poll (elke 3 s bij een lopende extractie) krijgt 401.
  expired = true;
  await expect(unlockHeading).toBeVisible({ timeout: 10_000 });
  await expect(main.getByRole("region", { name: "Documenten", exact: true })).toHaveCount(0);
  await kept("POLLTEKST");
  await expect(notes.getByRole("button", { name: "Opslaan" })).toBeDisabled();
  await unlock();
  await kept("POLLTEKST");
  // Na ontgrendelen staat hetzelfde tabblad open; Documenten is weer bereikbaar.
  await expect(tab("Notities")).toHaveAttribute("aria-current", "page");
  await tab("Documenten").click();
  await expect(main.getByRole("region", { name: "Documenten", exact: true })).toBeVisible();
  await tab("Notities").click();

  // Sessie verloopt; de opslag zelf krijgt 401.
  await editor.click();
  await page.keyboard.type("OPSLAGTEKST");
  expired = true;
  await notes.getByRole("button", { name: "Opslaan" }).click();
  await expect(unlockHeading).toBeVisible();
  await kept("POLLTEKST", "OPSLAGTEKST");
  await unlock();
  await kept("POLLTEKST", "OPSLAGTEKST");

  // Na ontgrendelen mislukt het opnieuw lezen van het dossier: de tekst blijft staan,
  // ook na Opnieuw proberen.
  await editor.click();
  await page.keyboard.type("HERLEESTEKST");
  expired = true;
  await notes.getByRole("button", { name: "Opslaan" }).click();
  await expect(unlockHeading).toBeVisible();
  rereadFails = true;
  await unlock();
  const reread = main.getByRole("alert").filter({ hasText: "Dossier opnieuw lezen mislukt" });
  await expect(reread).toBeVisible();
  await kept("POLLTEKST", "OPSLAGTEKST", "HERLEESTEKST");
  await reread.getByRole("button", { name: "Opnieuw proberen" }).click();
  await expect(reread).toBeVisible();
  await kept("POLLTEKST", "OPSLAGTEKST", "HERLEESTEKST");
  rereadFails = false;
  await reread.getByRole("button", { name: "Opnieuw proberen" }).click();
  await expect(reread).toHaveCount(0);
  await kept("POLLTEKST", "OPSLAGTEKST", "HERLEESTEKST");
  await notes.getByRole("button", { name: "Opslaan" }).click();
  await expect(notes.getByRole("status").filter({ hasText: "Opgeslagen" })).toBeVisible();
  await expect(editor).toContainText("OPSLAGTEKST");
  expect(unlocks).toBe(3);
  await page.unrouteAll({ behavior: "ignoreErrors" });
}
