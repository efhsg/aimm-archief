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
// Alle redenen van een ontbrekende maat, zoals de API ze geeft.
const reasonsOf = (item) => Array.isArray(item?.redenen) && item.redenen.some((r) => typeof r === "string")
  ? item.redenen.filter((r) => typeof r === "string").join(" ")
  : typeof item?.status === "string" ? item.status : "ontbreekt";
// Een tekort in een reden ("negatief: Jaar 2: buffertekort van 743098071.585….") toont het scherm
// afgerond in mln van de runvaluta met zijn jaar; de overige tekst blijft letterlijk. De proef
// leidt uit de API-tekst af welke stukken zichtbaar moeten zijn: elk bedrag met jaar, scenario
// en soort, en elk stuk tekst ertussen. Geen enkel stuk mag wegvallen.
const SHORTFALL = /(?:\b(negatief|bescheiden tegenvaller|basis|positief): )?(Opening|Jaar (\d+)): (buffertekort|financieringstekort) van (-?\d+(?:\.\d+)?(?:E[+-]?\d+)?)\.?/g;
const ROLES = { negatief: "Negatief", "bescheiden tegenvaller": "Bescheiden tegenvaller", basis: "Basis", positief: "Positief" };
function pieces(raw, currency) {
  const found = [];
  for (const [, scenario, , year, kind, value] of raw.matchAll(SHORTFALL)) {
    const mln = Number(value) / 1e6;
    found.push(`${SYMBOLS[currency] ?? currency} ${amount(mln, Math.abs(mln) >= 100 ? 0 : 1)} mln ${year ? `in jaar ${year}` : "bij opening"}`);
    found.push(scenario ? `${ROLES[scenario]}: ${kind}` : kind);
  }
  const rest = raw.replace(SHORTFALL, "\u0000").split("\u0000")
    .map((part) => part.trim().replace(/^[;,.]\s*/, "").replace(/[;,.]$/, "").trim()).filter(Boolean);
  return [...found, ...rest];
}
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

// De reden van een ontbrekende uitkomst (`reason`) staat zichtbaar: echte afmeting, binnen de
// breedte, niet in een verborgen of aria-hidden voorouder. Verborgen tekst laat deze toets falen.
async function reasonShown(page, reason, item, currency, what) {
  await reason.waitFor({ state: "visible", timeout: 10000 })
    .catch(() => { throw new Error(`${what}: geen zichtbare reden`); });
  const box = await reason.boundingBox();
  const hidden = await reason.evaluate((el) => {
    for (let node = el; node; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (node.classList.contains("visually-hidden") || node.getAttribute("aria-hidden") === "true"
        || style.visibility !== "visible" || style.opacity === "0" || (style.clipPath && style.clipPath !== "none")) return true;
    }
    return false;
  });
  const breed = page.viewportSize().width;
  check(box !== null && box.width >= 40 && box.height >= 10 && box.x >= 0 && box.x + box.width <= breed + 1 && !hidden,
    `${what}: reden zichtbaar (${Math.round(box?.width ?? 0)}×${Math.round(box?.height ?? 0)} px)`);
  const text = await reason.innerText();
  check(!/\d{7,}/.test(text), `${what}: geen onafgerond bedrag in '${text}'`);
  for (const piece of pieces(reasonsOf(item), currency)) check(text.includes(piece), `${what}: reden noemt '${piece}'`);
}

// De rij van een staafgroep op naam (de naam begint met de rol of "Gewogen").
async function row(group, name) {
  const names = await group.locator(".hbar-name").allInnerTexts();
  const index = names.findIndex((text) => text.trim().startsWith(name));
  if (index < 0) throw new Error(`rij ${name} ontbreekt`);
  return group.locator(".hbar-row").nth(index);
}

// Eén waarde of, als ze ontbreekt, haar zichtbare reden.
async function measure(page, scope, item, format, currency, what) {
  const value = usable(item);
  if (value === null) await reasonShown(page, scope.locator(".missing-reason").first(), item, currency, `${what} ontbreekt`);
  else await contains(scope, format(value), what);
}

// Sinds de vorige analyse tegenover beide opgeslagen analyses: de gewogen uitkomsten altijd, en
// elke scenariowaarde die na weergaveafronding verschilt als eigen rij met nummer en datum van
// beide analyses; gelijk gebleven waarden staan in de samenvatting. Een conditionele waarde
// staat met het label conditioneel, een ontbrekende als ontbreekt, beide met zichtbare reden.
async function since(page, main, runs, run, overzicht, width) {
  const gesorteerd = [...runs].sort((a, b) => b.nummer - a.nummer);
  const vorige = await read(page, `/analyses/${gesorteerd[1].id}`);
  const [oud, nieuw] = [vorige.samenvatting, run.samenvatting];
  const currency = nieuw.valuta;
  const kaart = main.getByRole("region", { name: "Sinds de vorige analyse" });
  await kaart.waitFor({ timeout: 10000 });
  const waarde = (item) => item?.status === "bruikbaar" || item?.status === "conditioneel" ? item.waarde ?? null : null;
  const sleutel = (item, format) => `${waarde(item) === null ? "—" : format(String(waarde(item)))}|${item?.status === "conditioneel"}|${item?.status === "bruikbaar" ? "" : reasonsOf(item)}`;
  async function rij(naam, voor, na, format) {
    const li = kaart.locator(".since-item").filter({ has: page.locator("strong", { hasText: new RegExp(`^${naam}$`) }) });
    await li.waitFor({ timeout: 10000 }).catch(() => { throw new Error(`${width} sinds: rij ${naam} ontbreekt`); });
    const tekst = await li.innerText();
    for (const [item, samenvatting] of [[voor, oud], [na, nieuw]]) {
      const label = `nr. ${samenvatting.nummer} · ${date(samenvatting.koersdatum)}`;
      const getoond = waarde(item) === null ? "ontbreekt" : format(String(waarde(item)));
      check(tekst.includes(label) && tekst.includes(getoond) && (item?.status !== "conditioneel" || tekst.includes("conditioneel")),
        `${width} sinds ${naam}: ${label} ${getoond}${item?.status === "conditioneel" ? " conditioneel" : ""}`);
      if (item?.status !== "bruikbaar") {
        await reasonShown(page, li.locator(".since-reason").first(), item, currency, `${width} sinds ${naam} nr. ${samenvatting.nummer}`);
      }
    }
  }
  const procent = (v) => pct(v);
  const prijs = (v) => money(v, currency, 0);
  await rij("Jaarrendement gewogen", oud.irr, nieuw.irr, procent);
  const punt = overzicht.analyses.find((p) => p.id === nieuw.id);
  const zelfdeAandelen = punt?.vorige?.vergelijkbaar === true && Number(punt.vorige.factor) === 1 && oud.valuta === nieuw.valuta;
  const samenvatting = await kaart.locator(".since-same").innerText().catch(() => "");
  const gewijzigd = [];
  for (const rol of Object.keys(ROLES)) {
    const voor = vorige.scenarios.find((s) => s.rol === rol), na = run.scenarios.find((s) => s.rol === rol);
    if (!voor || !na) continue;
    const paren = [[`Rendement ${ROLES[rol]}`, voor.irr, na.irr, procent]];
    if (zelfdeAandelen) paren.push([`Koopgrens ${ROLES[rol]}`, voor.koopgrens, na.koopgrens, prijs]);
    for (const [naam, oudItem, nieuwItem, format] of paren) {
      if (sleutel(oudItem, format) === sleutel(nieuwItem, format)) {
        check(samenvatting.includes(naam), `${width} sinds: ${naam} gelijk gebleven`);
      } else {
        gewijzigd.push(naam);
        await rij(naam, oudItem, nieuwItem, format);
      }
    }
  }
  check(gewijzigd.length > 0, `${width} sinds: werkelijke wijziging aanwijsbaar (${gewijzigd.join(", ")})`);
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
  const veld = (label) => strip.locator(".strip-field").filter({ has: page.locator(".strip-label", { hasText: label }) });
  await measure(page, veld("Rendement per jaar"), head.irr, (v) => pct(v), currency, `${width} beslisstrook gewogen IRR`);
  await measure(page, veld("Koopgrens"), run.opgeslagen_koopgrens ?? head.koopgrens, (v) => money(v, currency, 0), currency,
    `${width} beslisstrook koopgrens`);
  await contains(strip, "nieuwer snapshot", `${width} nieuwer snapshot apart`);

  const ontwikkeling = main.getByRole("region", { name: "Financiële ontwikkeling" });
  await contains(ontwikkeling, amount(Number(required(opdracht.omzet.waarde, "omzet")) / 1e6, 0), `${width} actuele omzet (mln ${currency})`);
  await contains(ontwikkeling, `mln ${currency}`, `${width} omzetvaluta`);
  check(await ontwikkeling.getByRole("columnheader", { name: String(opdracht.omzet.jaar) }).count() > 0,
    `${width} omzetperiode boekjaar ${opdracht.omzet.jaar}`);
  // Kengetal, laatste waarde, volledige mutatie en verloop staan samen in het tabelvak: geen
  // horizontaal scrollen, elke zichtbare kop en cel binnen het vak en geen afgeknipte tekst.
  const maat = await ontwikkeling.getByRole("table", { name: "Kerncijfers" }).evaluate((tabel) => {
    const vak = tabel.parentElement.getBoundingClientRect();
    const zichtbaar = (el) => getComputedStyle(el).display !== "none";
    const binnen = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.left >= vak.left - 1 && r.right <= vak.right + 1; };
    return {
      scroll: tabel.parentElement.scrollWidth, breedte: tabel.parentElement.clientWidth,
      koppen: [...tabel.querySelectorAll("thead th")].filter(zichtbaar).map((th) => [th.innerText.trim(), binnen(th)]),
      rijen: [...tabel.querySelectorAll("tbody tr")].map((tr) => [...tr.children].filter(zichtbaar).map((cel) => ({
        tekst: cel.innerText.replace(/\s+/g, " ").trim(), binnen: binnen(cel), geknipt: cel.scrollWidth > cel.clientWidth + 1,
        verloop: cel.querySelector(".minibars") !== null && binnen(cel.querySelector(".minibars")) }))),
    };
  });
  check(maat.scroll <= maat.breedte, `${width}: Kerncijfers zonder horizontaal scrollen (${maat.scroll} ≤ ${maat.breedte} px)`);
  const koppen = maat.koppen.map(([naam]) => naam);
  check(koppen[0] === "Kengetal" && koppen[1] === String(opdracht.omzet.jaar) && koppen.includes("Mutatie")
    && koppen.at(-1).startsWith("Verloop") && maat.koppen.every(([, binnen]) => binnen),
  `${width}: kengetal, ${opdracht.omzet.jaar}, mutatie en verloop binnen het tabelvak (${koppen.join(" · ")})`);
  check(maat.rijen.every((cellen) => cellen.every((cel) => cel.binnen && !cel.geknipt) && cellen.at(-1).verloop),
    `${width}: elke rij volledig binnen het tabelvak, met verloop`);
  const mutatie = usable(jaar.mutatie?.netto_omzet);
  const omzetrij = maat.rijen.find((cellen) => cellen[0].tekst.startsWith("Netto-omzet"));
  const mutatieKolom = koppen.indexOf("Mutatie");
  check(mutatie !== null && omzetrij?.[mutatieKolom]?.tekst === `${Number(mutatie) > 0 ? "+" : ""}${pct(mutatie)}`,
    `${width}: volledige omzetmutatie ${omzetrij?.[mutatieKolom]?.tekst} gelijk aan de API`);

  const scenario = main.getByRole("region", { name: "Rendement per scenario" });
  const rendement = scenario.getByRole("group", { name: "Jaarlijks rendement per scenario" });
  check(run.scenarios.length === 4, `${width}: vier scenario's`);
  for (const s of run.scenarios) {
    await measure(page, await row(rendement, ROLES[s.rol]), s.irr, (v) => pct(v), currency, `${width} rendement ${s.rol}`);
  }
  if (usable(head.irr) === null) {
    await reasonShown(page, scenario.locator(".scenario-reason"), head.irr, currency, `${width} gewogen rendement ontbreekt`);
  } else await contains(scenario, `Gewogen ${pct(usable(head.irr))}`, `${width} gewogen IRR bij scenario's`);
  await scenario.getByText("Koopgrenzen en gevoeligheden").click();
  const grenzen = scenario.getByRole("group", { name: "Koopgrens per scenario" });
  for (const s of run.scenarios) {
    await measure(page, await row(grenzen, ROLES[s.rol]), s.koopgrens, (v) => money(v, currency, 0), currency, `${width} koopgrens ${s.rol}`);
  }
  await measure(page, await row(grenzen, "Gewogen"), run.opgeslagen_koopgrens ?? head.koopgrens, (v) => money(v, currency, 0),
    currency, `${width} koopgrens gewogen`);

  const groei = main.getByRole("region", { name: "Ingeprijsde groei" });
  const vereist = run.omgekeerde_toets?.omzetgroei;
  await measure(page, await row(groei.getByRole("group", { name: "Omzetgroei per jaar" }), "Koers"), vereist, (v) => pct(v),
    currency, `${width} omgekeerde groei`);

  await since(page, main, runs, run, overzicht, width);

  const these = main.getByRole("region", { name: "Beleggingsthese" });
  check(typeof run.volgmoment === "string" && run.volgmoment.length > 0, `${width}: volgmoment in de API`);
  // Eerstvolgende toets: per regel inhoudelijk gelijk aan de API na weergaveafronding, zichtbaar
  // en zonder onafgeronde bedragen.
  const regels = these.locator(".thesis-line");
  const getoond = await regels.allInnerTexts();
  const regelsApi = run.volgmoment.split("\n").filter(Boolean);
  check(getoond.length === regelsApi.length, `${width}: volgmoment ${regelsApi.length} regels`);
  for (const [i, regel] of regelsApi.entries()) {
    const box = await regels.nth(i).boundingBox();
    check(box !== null && box.width >= 40 && box.height >= 10, `${width} volgmoment regel ${i + 1} zichtbaar`);
    check(!/\d{7,}/.test(getoond[i]), `${width} volgmoment regel ${i + 1} zonder onafgerond bedrag: ${getoond[i]}`);
    for (const piece of pieces(regel, currency)) check(getoond[i].includes(piece), `${width} volgmoment regel ${i + 1} noemt '${piece}'`);
  }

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
