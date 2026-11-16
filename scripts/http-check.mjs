// HTTP-verzoek voor de verify-scripts. Draait in een wegwerpcontainer in het stacknetwerk
// (de runner bereikt de hostpoort niet); het script komt via stdin:
//   node --input-type=module - <url> [opties]
// Opties: --method M, --auth none|bearer|cookie, --origin O, --json BODY,
// --key-body (body {"key": AIMM_KEY}), --token-out, --field NAAM.
// Uitvoer: de body (hoogstens 2000 tekens) en daarna "HTTP <status>". Met --field volgt
// "FIELD <waarde>": het veld NAAM van het JSON-object in de body.
// Geheimen komen alleen uit de omgeving (AIMM_KEY, AIMM_COOKIE) en worden nooit
// geprint. Met --token-out volgt per attribuut van de sessiecookie een regel
// "COOKIE-ATTR <naam>[=<waarde>]" (naam in kleine letters) en de cookie zelf op de laatste
// regel ("TOKEN …"); verify-1b.sh haalt die eruit vóór het loggen.
// Exit 0 bij elk HTTP-antwoord, 1 zonder antwoord.

const [url, ...rest] = process.argv.slice(2);
const options = { method: "GET", auth: "none" };
for (let i = 0; i < rest.length; i += 1) {
  const name = rest[i].replace(/^--/, "");
  if (["token-out", "key-body"].includes(name)) options[name] = true;
  else options[name] = rest[(i += 1)];
}

const headers = { Accept: "application/json" };
if (options.auth === "bearer") headers.Authorization = `Bearer ${process.env.AIMM_KEY}`;
if (options.auth === "cookie") headers.Cookie = `aimm_session=${process.env.AIMM_COOKIE}`;
if (options.origin) headers.Origin = options.origin;
if (options["key-body"]) options.json = JSON.stringify({ key: process.env.AIMM_KEY });
if (options.json !== undefined) headers["Content-Type"] = "application/json";

try {
  const response = await fetch(url, {
    method: options.method,
    headers,
    body: options.json,
    redirect: "manual",
    signal: AbortSignal.timeout(20_000),
  });
  const body = await response.text();
  console.log(body.slice(0, 2000));
  console.log(`HTTP ${response.status}`);
  if (options.field !== undefined) console.log(`FIELD ${JSON.parse(body)[options.field]}`);
  if (options["token-out"]) {
    for (const cookie of response.headers.getSetCookie()) {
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
