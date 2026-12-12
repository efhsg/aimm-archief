// HTTP-verzoek voor de verify-scripts. Draait in een wegwerpcontainer in het stacknetwerk
// (de runner bereikt de hostpoort niet); het script komt via stdin:
//   node --input-type=module - <url> [opties]
// Opties: --method M, --auth none|bearer|cookie, --origin O, --json BODY,
// --key-body (body {"key": AIMM_KEY}), --token-out, --field NAAM, --header "Naam: waarde"
// (herhaalbaar).
// Uitvoer: de body (hoogstens 2000 tekens) en daarna "HTTP <status>". Met --field volgt
// "FIELD <waarde>": het veld NAAM van het JSON-object in de body.
// Geheimen komen alleen uit de omgeving (AIMM_KEY, AIMM_COOKIE) en worden nooit
// geprint. Met --token-out volgt per attribuut van de sessiecookie een regel
// "COOKIE-ATTR <naam>[=<waarde>]" (naam in kleine letters) en de cookie zelf op de laatste
// regel ("TOKEN …"); verify-1b.sh haalt die eruit vóór het loggen.
// Exit 0 bij elk HTTP-antwoord, 1 zonder antwoord.

import http from "node:http";

const [url, ...rest] = process.argv.slice(2);
const options = { method: "GET", auth: "none" };
const extra = [];
for (let i = 0; i < rest.length; i += 1) {
  const name = rest[i].replace(/^--/, "");
  if (["token-out", "key-body"].includes(name)) options[name] = true;
  else if (name === "header") extra.push(rest[(i += 1)]);
  else options[name] = rest[(i += 1)];
}

const headers = { Accept: "application/json" };
for (const header of extra) {
  const [name, ...value] = header.split(":");
  headers[name.trim()] = value.join(":").trim();
}
if (options.auth === "bearer") headers.Authorization = `Bearer ${process.env.AIMM_KEY}`;
if (options.auth === "cookie") headers.Cookie = `aimm_session=${process.env.AIMM_COOKIE}`;
if (options.origin) headers.Origin = options.origin;
if (options["key-body"]) options.json = JSON.stringify({ key: process.env.AIMM_KEY });
if (options.json !== undefined) headers["Content-Type"] = "application/json";
// Zoals fetch: een vaste lengte, ook 0 bij een wijziging zonder body.
if (!["GET", "HEAD"].includes(options.method)) {
  headers["Content-Length"] = Buffer.byteLength(options.json ?? "");
}

// node:http in plaats van fetch: fetch negeert een eigen Host-header (--header Host:…).
function send() {
  return new Promise((resolve, reject) => {
    const request = http.request(
      url,
      { method: options.method, headers, timeout: 20_000 },
      (response) => {
        let text = "";
        response.setEncoding("utf8");
        response.on("data", (chunk) => (text += chunk));
        response.on("end", () => resolve({ status: response.statusCode, text, response }));
      },
    );
    request.on("timeout", () => request.destroy(new Error("timeout")));
    request.on("error", reject);
    request.end(options.json);
  });
}

try {
  const { status, text: body, response } = await send();
  console.log(body.slice(0, 2000));
  console.log(`HTTP ${status}`);
  if (options.field !== undefined) console.log(`FIELD ${JSON.parse(body)[options.field]}`);
  if (options["token-out"]) {
    for (const cookie of response.headers["set-cookie"] ?? []) {
      const [pair, ...attributes] = cookie.split(";");
      const [name, ...value] = pair.split("=");
      if (name.trim() !== "aimm_session") continue;
      for (const attribute of attributes) {
        const [key, ...rest] = attribute.trim().split("=");
        console.log(`COOKIE-ATTR ${[key.toLowerCase(), ...rest].join("=")}`);
      }
      console.log(`TOKEN ${value.join("=").replace(/^"(.*)"$/, "$1")}`);
    }
  }
} catch (error) {
  console.log(`geen antwoord: ${error.message}`);
  process.exit(1);
}
