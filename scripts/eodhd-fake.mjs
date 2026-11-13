// Nepleverancier in EODHD-vorm voor scripts/verify-f2.6.sh, scripts/verify-backup.sh, de
// droge run van scripts/verify-f2.6-live.sh en de webproef van zoeken (F2.1), met eigen
// verzonnen waarden (geen kopie van een echte levering). Draait als losse container in
// het stacknetwerk:
//   node --input-type=module -e "<dit script>"   (poort 8080, sleutel uit FAKE_EODHD_KEY)
// Elke data-request telt mee, ook een geweigerde. Bediening, niet geteld:
//   GET /__count                 -> {"requests": n}
//   GET /api/user?api_token=…    gebruik in EODHD-vorm (apiRequests = n), zoals bij
//                                EODHD zelf zonder kosten; voor de droge run van
//                                scripts/verify-f2.6-live.sh
//   POST /__mode/<modus>         normal | changed (nieuwe koersrij) | invalid (kapotte
//                                koers; zoeken geeft geen JSON) | blocked (elke
//                                data-request 403)
// Zoeken: GET /api/search/<term>?type=stock&fmt=json geeft altijd dezelfde verzonnen
// treffers (twee ISIN's, een ETF, een GBX-notering en een onbekende beurscode).
// Logt alleen methode, pad zonder query en status: nooit de sleutel.
import { createServer } from "node:http";

const key = process.env.FAKE_EODHD_KEY;
if (!key) throw new Error("FAKE_EODHD_KEY ontbreekt");
const code = "VRZN.AS";

const eod = [
  { date: "2026-10-28", open: 17.02, high: 17.2, low: 16.95, close: 17.035, adjusted_close: 16.8811, volume: 120400 },
  { date: "2026-10-29", open: "17.10", high: 17.31, low: 17.0, close: "17.25", adjusted_close: 17.0945, volume: 98210 },
  { date: "2026-10-30", open: 17.3, high: null, low: 17.12, close: 17.18, adjusted_close: 17.0251, volume: 0 },
];
const answers = {
  normal: {
    eod,
    div: [
      { date: "2025-04-22", declarationDate: null, recordDate: null, paymentDate: "2025-05-06",
        period: "Final", value: 0.6125, unadjustedValue: 0.58, currency: "EUR" },
      { date: "2025-08-11", declarationDate: "2025-08-01", recordDate: null, paymentDate: "2025-08-25",
        period: "Interim", value: 0.31, unadjustedValue: "0.31000", currency: null },
    ],
    splits: [{ date: "2019-06-03", split: "3.000000/2.000000" }],
    fundamentals: { General: { Code: "VRZN", Exchange: "AS", Name: "Verzonnen Voorbeeld N.V.", CurrencyCode: "EUR",
        ISIN: "NL000VRZN004", PrimaryTicker: "VRZN.AS" },
      Highlights: { PercentInstitutions: 41.230000000000004 } },
  },
};
// Volgorde zoals bij EODHD niet gegarandeerd: de primaire notering staat hier niet vooraan.
const search = [
  { Code: "0VRZ", Exchange: "LSE", Name: "Verzonnen Voorbeeld N.V.", Type: "Common Stock", Country: "UK",
    Currency: "GBX", ISIN: "NL000VRZN004", isPrimary: false, previousClose: 1712, previousCloseDate: "2026-10-30" },
  { Code: "VRZN", Exchange: "AS", Name: "Verzonnen Voorbeeld N.V.", Type: "Common Stock", Country: "Netherlands",
    Currency: "EUR", ISIN: "NL000VRZN004", isPrimary: true, previousClose: 17.18, previousCloseDate: "2026-10-30" },
  { Code: "VRZ", Exchange: "XYZ", Name: "Verzonnen Voorbeeld N.V.", Type: "Common Stock", Country: "Nergensland",
    Currency: "EUR", ISIN: "NL000VRZN004", isPrimary: false },
  { Code: "VRZNY", Exchange: "US", Name: "Verzonnen Voorbeeld ADR", Type: "Common Stock", Country: "USA",
    Currency: "USD", ISIN: "US000VRZN009", isPrimary: true },
  { Code: "VRZE", Exchange: "AS", Name: "Verzonnen Voorbeeld ETF", Type: "ETF", Country: "Netherlands",
    Currency: "EUR", ISIN: "NL000VRZE001", isPrimary: true },
];
answers.normal.search = search;
answers.changed = { ...answers.normal, eod: [...eod,
  { date: "2026-11-02", open: 17.2, high: 17.4, low: 17.1, close: 17.37, adjusted_close: 17.2138, volume: 105000 }] };
answers.invalid = { ...answers.normal, eod: [{ date: "2026-11-02", close: "zeventien" }],
  search: "<html>storing</html>" };

answers.browser = { ...answers.normal, splits: [] };
let delayed = false;
let dividendFailed = false;
let mode = "normal";
let requests = 0;

function send(response, status, body) {
  response.writeHead(status, { "Content-Type": "application/json" });
  response.end(typeof body === "string" ? body : JSON.stringify(body));
}

createServer(async (request, response) => {
  const url = new URL(request.url, "http://fake");
  let status;
  if (url.pathname === "/__count") {
    send(response, 200, { requests });
    return;
  }
  const control = url.pathname.match(/^\/__mode\/(normal|changed|invalid|blocked|browser)$/);
  if (control && request.method === "POST") {
    mode = control[1];
    send(response, 200, { mode });
    console.log(`modus ${mode}`);
    return;
  }
  if (url.pathname === "/api/user") {
    status = url.searchParams.get("api_token") === key ? 200 : 401;
    send(response, status, status === 200
      ? { apiRequests: requests, apiRequestsDate: new Date().toISOString().slice(0, 10), dailyRateLimit: 100000 }
      : { error: "Unauthenticated" });
    console.log(`${request.method} ${url.pathname} ${status} (niet geteld)`);
    return;
  }
  requests += 1;
  const data = url.pathname.match(/^\/api\/(?:v1\.1\/)?(eod|div|splits|fundamentals)\/([^/]+)$/);
  const searched = url.pathname.match(/^\/api\/search\/[^/]+$/);
  if (mode === "blocked") {
    status = 403;
    send(response, status, "Leverancier geblokkeerd");
  } else if (url.searchParams.get("api_token") !== key) {
    status = 401;
    send(response, status, { error: "Unauthenticated" });
  } else if (searched && url.searchParams.get("fmt") === "json") {
    status = 200;
    send(response, status, answers[mode].search);
  } else if (!data || decodeURIComponent(data[2]) !== code || url.searchParams.get("fmt") !== "json") {
    status = 404;
    send(response, status, "Ticker Not Found.");
  } else {
    if (mode === "browser" && data[1] === "eod" && !delayed) {
      delayed = true;
      await new Promise((resolve) => setTimeout(resolve, 35_000));
    }
    if (mode === "browser" && data[1] === "div" && !dividendFailed) {
      dividendFailed = true;
      status = 503;
      send(response, status, { error: "Gecontroleerde dividendstoring" });
    } else {
      status = 200;
      send(response, status, answers[mode][data[1]]);
    }
  }
  console.log(`${request.method} ${url.pathname} ${status} (request ${requests})`);
}).listen(8080, () => console.log("nepleverancier op poort 8080"));
