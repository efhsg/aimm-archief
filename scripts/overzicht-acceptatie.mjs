// Overzicht in de browser tegen de echte API (spec 05-overzicht-kwaliteit-prijs), vanuit
// scripts/verify-ahold-keten-live.sh in de e2e-image:
//   dc run --rm -T -e OVERZICHT e2e node --input-type=module - < scripts/overzicht-acceptatie.mjs
// OVERZICHT is JSON: {modus, effect, snapshot, omzet?: {jaar, waarde}}. Modus `feiten` vergelijkt
// op 1280 en 375 px de getoonde waarden met GET …/analyses/{run_id} van de hoogst genummerde
// analyse en het nieuwste snapshot; `open` opent het dossier zonder run en toetst zijn toegelaten snapshot met jaarcijfers. De sleutel komt uit AIMM_API_KEY van de e2e-service en komt nooit in de uitvoer.
// Schermbeelden als regels `PNG <naam> <base64>`; het script schrijft ze niet zelf weg.
import { chromium } from "@playwright/test";

const opdracht = JSON.parse(process.env.OVERZICHT ?? "{}");
const base = process.env.E2E_BASE_URL;
const target = process.env.E2E_WEB_TARGET;
const args = target ? [`--host-resolver-rules=MAP ${new URL(base).host} ${target}`] : [];
// Same-origin pad: de browser leest de API via de webserver, met zijn sessie en zijn
// host-resolver-regel; Node zelf kan E2E_BASE_URL niet bereiken.
const api = `/api/v1/securities/${opdracht.effect}`;

// Dezelfde weergave als frontend/src/components/ui.tsx en overview-insight.tsx; de browser
// rekent niets uit, deze proef rondt alleen af zoals het scherm.
const minus = (text) => text.replace(/^-/, "−");
const amount = (value, decimals) => minus(Number(value).toLocaleString("nl-NL",
  { minimumFractionDigits: decimals, maximumFractionDigits: decimals }));
const pct = (value, decimals = 1) => new Intl.NumberFormat("nl-NL", {
  style: "percent", minimumFractionDigits: decimals, maximumFractionDigits: decimals,
}).formatToParts(Number(value)).map(({ type, value: part }) => type === "minusSign" ? "−" : part).join("");
const SYMBOLS = { EUR: "€", USD: "$", GBP: "£" };
const money = (value, currency, decimals = 2) => `${currency ? SYMBOLS[currency] ?? currency : ""} ${amount(value, decimals)}`.trim();
const date = (value) => {
  const [y, m, d] = value.split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString("nl-NL", { dateStyle: "medium" });
};
const usable = (item) => item && item.status === "bruikbaar" ? String(item.waarde) : null;
// Wat het scherm voor een conditionele maat toont: de opgemaakte waarde, of bij een ontbrekende
// maat `ontbreekt: <reden>` (Missing in overview-insight.tsx). Nooit een omzetting naar nul.
const shown = (item, format) => {
  const value = usable(item);
  if (value !== null) return format(value);
  const reden = Array.isArray(item?.redenen) && typeof item.redenen[0] === "string" ? item.redenen[0]
    : typeof item?.status === "string" ? item.status : "ontbreekt";
  return `ontbreekt: ${reden}`;
};
// Een verplicht getal uit de API; ontbreekt het, dan faalt de proef in plaats van 0 te tonen.
const required = (value, what) => {
  if ((typeof value !== "string" && typeof value !== "number") || !Number.isFinite(Number(value))) {
    throw new Error(`${what} ontbreekt in de API`);
  }
  return String(value);
};

function check(condition, message) {
  if (!condition) throw new Error(message);
  console.log(`OK ${message}`);
}

async function unlocked(page, path) {
  await page.goto(`${base}${path}`);
  const main = page.getByRole("main");
  await main.getByLabel("API-sleutel").fill(process.env.AIMM_API_KEY);
  await main.getByRole("button", { name: "Ontgrendelen" }).click();
  await main.getByRole("button", { name: "Ontgrendelen" }).waitFor({ state: "detached", timeout: 30000 });
  return main;
}

async function read(page, path) {
  const answer = await page.evaluate(async (url) => {
    const response = await fetch(url, { headers: { Accept: "application/json" }, credentials: "same-origin", cache: "no-store" });
    return { status: response.status, body: response.ok ? await response.json() : null };
  }, `${api}${path}`);
  if (answer.status !== 200) throw new Error(`GET ${path}: ${answer.status}`);
  return answer.body;
}

async function shot(page, name) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  check(!overflow, `${name}: geen pagina-overloop`);
  console.log(`PNG ${name} ${(await page.screenshot({ fullPage: true })).toString("base64")}`);
}

async function contains(region, text, what) {
  await region.getByText(text, { exact: false }).first().waitFor({ timeout: 10000 })
    .catch(() => { throw new Error(`${what}: '${text}' niet getoond`); });
  console.log(`OK ${what}: ${text}`);
}

async function feiten(page, width) {
  const main = await unlocked(page, `/aandelen/${opdracht.effect}`);
  const runs = await read(page, "/analyses");
  const hoogste = runs.reduce((a, b) => (b.nummer > a.nummer ? b : a));
  const run = await read(page, `/analyses/${hoogste.id}`);
  const overzicht = await read(page, "/overzicht");
  const head = run.samenvatting;
  const currency = head.valuta;

  // Het nieuwste toegelaten snapshot met de afwijkende omzet staat los van de run.
  check(overzicht.snapshot?.id === opdracht.snapshot, `${width}: feiten uit het nieuwste snapshot ${opdracht.snapshot}`);
  check(overzicht.snapshot.valuta === currency, `${width}: valuta ${currency} gelijk aan de run`);
  const jaar = overzicht.jaren.at(-1);
  check(String(jaar.jaar) === String(opdracht.omzet.jaar) && usable(jaar.netto_omzet) !== null
    && Number(usable(jaar.netto_omzet)) === Number(opdracht.omzet.waarde),
  `${width}: omzet boekjaar ${opdracht.omzet.jaar} ${opdracht.omzet.waarde} uit het snapshot`);
  check(head.snapshot_id !== opdracht.snapshot, `${width}: de analyse rekende met een ouder snapshot`);

  const strip = main.getByRole("region", { name: "Beslissing" });
  await strip.waitFor({ timeout: 30000 });
  await contains(strip, `Analyse ${date(head.koersdatum)} · ${money(required(head.p0, "P0"), currency)}`, `${width} P0 en koersdatum`);
  await contains(strip, shown(head.irr, (v) => pct(v)), `${width} gewogen IRR`);
  await contains(strip, "nieuwer snapshot", `${width} nieuwer snapshot apart`);

  const ontwikkeling = main.getByRole("region", { name: "Financiële ontwikkeling" });
  await contains(ontwikkeling, amount(Number(required(opdracht.omzet.waarde, "omzet")) / 1e6, 0), `${width} actuele omzet (mln ${currency})`);
  await contains(ontwikkeling, `mln ${currency}`, `${width} omzetvaluta`);
  check(await ontwikkeling.getByRole("columnheader", { name: String(opdracht.omzet.jaar) }).count() > 0,
    `${width} omzetperiode boekjaar ${opdracht.omzet.jaar}`);

  const scenario = main.getByRole("region", { name: "Rendement per scenario" });
  // Een ontbrekende IRR staat als `—` met verborgen reden; die reden volgt niet direct op "Gewogen ".
  await contains(scenario, usable(head.irr) === null ? shown(head.irr, pct) : `Gewogen ${pct(usable(head.irr))}`,
    `${width} gewogen IRR bij scenario's`);
  await scenario.getByText("Koopgrenzen en gevoeligheden").click();
  const grenzen = scenario.getByRole("group", { name: "Koopgrens per scenario" });
  check(run.scenarios.length === 4, `${width}: vier scenario's`);
  for (const s of run.scenarios) {
    await contains(grenzen, usable(s.koopgrens) === null ? "ontbreekt" : money(usable(s.koopgrens), currency, 0), `${width} koopgrens ${s.rol}`);
  }

  const groei = main.getByRole("region", { name: "Ingeprijsde groei" });
  const vereist = run.omgekeerde_toets?.omzetgroei;
  await contains(groei, shown(vereist, (v) => pct(v)), `${width} omgekeerde groei`);

  const these = main.getByRole("region", { name: "Beleggingsthese" });
  check(typeof run.volgmoment === "string" && run.volgmoment.length > 0, `${width}: volgmoment in de API`);
  for (const regel of run.volgmoment.split("\n").filter(Boolean)) await contains(these, regel, `${width} volgmoment`);

  await shot(page, `overzicht-${width}`);
}

// Het dossier zonder run voor de eigenaar: openen start niets en de knop staat klaar. De
// start zelf met de testprovider staat in de testomgeving (test_overzicht_integration.py).
async function zonderRun(page, width) {
  const starts = [];
  page.on("request", (request) => {
    if (request.method() === "POST" && new URL(request.url()).pathname.endsWith("/eerste-analyse")) starts.push(request.url());
  });
  const main = await unlocked(page, `/aandelen/${opdracht.effect}`);
  // Een toegelaten snapshot met bruikbare jaarcijfers: Overzicht en de eerste analyse lezen
  // hetzelfde snapshot, en Financiële ontwikkeling toont het nieuwste boekjaar.
  const overzicht = await read(page, "/overzicht");
  const eerste = await read(page, "/eerste-analyse");
  check(overzicht.snapshot?.id === opdracht.snapshot && eerste.snapshot_id === opdracht.snapshot,
    `${width}: toegelaten snapshot ${opdracht.snapshot} in Overzicht en eerste analyse`);
  const jaar = overzicht.jaren.at(-1);
  check(jaar !== undefined && usable(jaar.netto_omzet) !== null,
    `${width}: bruikbare omzet boekjaar ${jaar?.jaar} uit het snapshot`);
  const ontwikkeling = main.getByRole("region", { name: "Financiële ontwikkeling" });
  await contains(ontwikkeling, amount(Number(usable(jaar.netto_omzet)) / 1e6, 0), `${width} omzet boekjaar ${jaar.jaar} (mln)`);
  await main.getByRole("button", { name: "Eerste analyse opstellen" }).waitFor({ timeout: 30000 });
  await page.waitForTimeout(1500);
  check(starts.length === 0, `${width}: openen start nul opdrachten`);
  await shot(page, `zonder-run-${width}`);
}

const browser = await chromium.launch({ args });
try {
  for (const width of [1280, 375]) {
    const page = await browser.newPage({ viewport: { width, height: 900 } });
    if (opdracht.modus === "feiten") await feiten(page, width);
    else await zonderRun(page, width);
    await page.close();
  }
} finally {
  await browser.close();
}
console.log(`OVERZICHT ${opdracht.modus} GESLAAGD`);
