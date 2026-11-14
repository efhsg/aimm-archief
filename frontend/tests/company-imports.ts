import { expect, test, type Page } from "@playwright/test";
import type { DatasetStatus, Security } from "../src/lib/api-client";

// Regressies: een import hoort bij één notering; statuslezen verandert de POST-uitkomst niet.
export async function verifyCompanyImports(page: Page) {
  const securityId = "11111111-1111-4111-8111-111111111111";
  const listingId = "22222222-2222-4222-8222-222222222222";
  const base = `/api/v1/securities/${securityId}`;
  const parts = ["eod", "div", "splits", "fundamentals"] as const;
  let mode: "current" | "published" | "failed" = "current";
  let readFailure = "";
  let failAfterPost = "";
  let failPart = "eod";
  const posts: string[] = [];
  const record = (dataset: DatasetStatus["dataset"], id: string, failed = false) => ({
    id, dataset, listing_id: listingId, provider: "eodhd", provider_code: "TWEE.AS",
    endpoint: "fixture", endpoint_version: null, parameters: {}, period_from: null, period_to: null,
    fetched_at: "2026-11-13T10:00:00Z", http_status: failed ? 503 : 200, request_count: 1,
    outcome: failed ? "failed" as const : "published" as const, error: failed ? "Leveranciersfout" : null,
    delivery_id: failed ? null : id, content_hash: failed ? null : "a".repeat(64),
    fact_count: failed ? 0 : 3, normalization_version: 1,
  });
  let datasets: DatasetStatus[] = parts.flatMap((dataset) => [
    { listing_id: securityId, dataset, freshness: "missing", current_until: null, last_success: null, last_failure: null, stored_from: null, stored_until: null },
    { listing_id: listingId, dataset, freshness: "current", current_until: "2099-01-01T00:00:00Z",
      last_success: record(dataset, `old-${dataset}`), last_failure: record(dataset, `historical-${dataset}`, true),
      stored_from: null, stored_until: null },
  ]);
  const security: Security = {
    id: securityId, name: "Importtest", symbol: "EEN", exchange: "XAMS", currency: "EUR",
    is_fictitious: false, company_id: securityId, company_name: "Importtest", isin: null, share_class: null,
    listings: [securityId, listingId].map((id, index) => ({
      id, symbol: index ? "TWEE" : "EEN", exchange: "XAMS", currency: "EUR", quote_unit: "1",
      provider_identifiers: index ? [{ id: listingId, provider: "eodhd", code: "TWEE.AS",
        valid_from: "2020-01-01", valid_until: null }] : [],
    })),
  };
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === base) return route.fulfill({ json: security });
    if (path === `${base}/company-data`) {
      if (readFailure === "connection") return route.abort("connectionreset");
      if (readFailure === "malformed") return route.fulfill({ json: {} });
      if (readFailure) return route.fulfill({ status: Number(readFailure),
        headers: { "X-Request-ID": "import-test" }, json: { detail: "Status niet leesbaar" } });
      return route.fulfill({ json: { datasets, import_available: true } });
    }
    const part = parts.find((item) => path === `${base}/imports/eodhd/${item}`);
    if (part && route.request().method() === "POST") {
      posts.push(part);
      const previous = datasets.find((d) => d.dataset === part && d.listing_id === listingId)!;
      const status = { ...previous,
        last_success: mode === "published" ? record(part, `new-${part}-${posts.length}`) : previous.last_success,
        last_failure: mode === "failed" ? record(part, `failed-${part}`, true) :
          mode === "published" ? null : previous.last_failure };
      datasets = datasets.map((d) => d === previous ? status : d);
      if (part === failPart) readFailure = failAfterPost;
      return route.fulfill({ json: status });
    }
    if (path === `${base}/notes` || path === `${base}/documents`) return route.fulfill({ json: [] });
    return route.fulfill({ status: 404, json: { detail: "Onverwachte fixture-route" } });
  });
  await page.goto(`/aandelen/${securityId}#bedrijfsdata`);
  const section = page.getByRole("region", { name: "Bedrijfsdata", exact: true });
  const all = section.getByRole("button", { name: "Alle bedrijfsdata importeren", exact: true });
  const summary = section.getByLabel("Samenvatting import");
  const read = section.getByRole("button", { name: "Status opnieuw lezen", exact: true }).first();
  await expect(section.getByRole("alert")).toHaveCount(0);
  await expect(all).toBeEnabled();

  await test.step("tweede notering: actueel, nieuwe levering en nieuwe fout voor alle datasets", async () => {
    for (const [next, outcome] of [["current", "actueel"], ["published", "geslaagd"], ["failed", "mislukt"]] as const) {
      mode = next;
      const count = posts.length;
      await all.click();
      await expect(section).toContainText("Afgehandeld: 5 van 5");
      await expect(all).toBeEnabled();
      for (const part of parts) await expect(summary).toContainText(`${part}: ${outcome}`);
      expect(posts.slice(count)).toEqual(parts);
      console.log(`IMPORT TWEEDE NOTERING: ${outcome}, vier datasets, vier POSTs`);
    }
  });
  await test.step("geslaagde POST blijft geslaagd bij falende statuslezing; herstel doet geen POST", async () => {
    mode = "published";
    for (const [part, failure] of [["eod", "503"], ["eod", "malformed"], ["eod", "connection"],
      ["fundamentals", "503"]] as const) {
      failPart = part;
      failAfterPost = failure;
      const count = posts.length;
      await all.click();
      await expect(summary).toContainText("eod: geslaagd");
      await expect(section.getByRole("alert")).toBeVisible();
      const completed = parts.indexOf(part) + 1;
      await expect(section).toContainText(`Afgehandeld: ${completed} van 5`);
      await expect(summary).toContainText(part === "eod" ? "div: niet uitgevoerd" : "ESEF: niet uitgevoerd");
      await expect(all).toBeDisabled();
      expect(posts.slice(count)).toEqual(parts.slice(0, completed));
      readFailure = "";
      failAfterPost = "";
      await read.click();
      await expect(all).toBeEnabled();
      await expect(section.getByRole("alert")).toHaveCount(0);
      await expect(summary).toContainText("eod: geslaagd");
      expect(posts.length).toBe(count + completed);
      console.log(`IMPORT STATUSHERSTEL: ${part}, ${failure}, ${completed} van 5, geen POST bij herlezen`);
    }
  });
  await page.unrouteAll({ behavior: "ignoreErrors" });
}
