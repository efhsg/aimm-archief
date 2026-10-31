import { defineConfig, devices } from "@playwright/test";

// De smoketest draait in de e2e-image in het stacknetwerk (`docker compose run --rm e2e`).
// De browser opent de echte web-origin (E2E_BASE_URL), zodat Origin en cookiehost gelijk
// zijn aan die op de host; E2E_WEB_TARGET laat Chromium daarvoor met web:3000 verbinden.
const baseURL = process.env.E2E_BASE_URL;
if (!baseURL) throw new Error("E2E_BASE_URL ontbreekt (bijvoorbeeld http://aimm-dev.localhost:8504)");
const target = process.env.E2E_WEB_TARGET;
const mapping = target ? [`--host-resolver-rules=MAP ${new URL(baseURL).host} ${target}`] : [];

export default defineConfig({
  testDir: "tests",
  forbidOnly: true,
  retries: 0,
  workers: 1,
  reporter: "list",
  use: {
    ...devices["Desktop Chrome"],
    baseURL,
    launchOptions: { args: mapping },
  },
});
