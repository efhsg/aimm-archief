// HTTP-controle voor scripts/verify-1b.sh. Draait in een wegwerpcontainer in het
// stacknetwerk (de runner bereikt de hostpoort niet); het script komt via stdin:
//   node --input-type=module - <url> [opties]
// Opties: --method M, --auth none|bearer|bearer-wrong|cookie, --origin O, --json BODY,
// --array-length (lengte van JSON-lijst), --key-body (body {"key": AIMM_KEY}),
// --content-type T, --status-only, --token-out.
// Geheimen komen alleen uit de omgeving (AIMM_KEY, AIMM_COOKIE) en worden nooit
// geprint; een Set-Cookie-waarde verschijnt als <verborgen>. Met --token-out staat de
// cookiewaarde op de laatste regel ("TOKEN …"); verify-1b.sh haalt die uit het log.
// Exit 0 bij elk HTTP-antwoord, 1 zonder antwoord.

const [url, ...rest] = process.argv.slice(2);
const options = { method: "GET", auth: "none" };
for (let i = 0; i < rest.length; i += 1) {
  const name = rest[i].replace(/^--/, "");
  if (["status-only", "token-out", "key-body", "array-length"].includes(name)) options[name] = true;
  else options[name] = rest[(i += 1)];
}

const headers = { Accept: "application/json" };
if (options.auth === "bearer") headers.Authorization = `Bearer ${process.env.AIMM_KEY}`;
if (options.auth === "bearer-wrong") headers.Authorization = "Bearer onjuiste-sleutel";
if (options.auth === "cookie") headers.Cookie = `aimm_session=${process.env.AIMM_COOKIE}`;
if (options.origin) headers.Origin = options.origin;
if (options["key-body"]) options.json = JSON.stringify({ key: process.env.AIMM_KEY });
if (options.json !== undefined) headers["Content-Type"] = options["content-type"] ?? "application/json";

try {
  const response = await fetch(url, {
    method: options.method,
    headers,
    body: options.json,
    redirect: "manual",
    signal: AbortSignal.timeout(20_000),
  });
  const body = await response.text();
  if (!options["status-only"]) console.log(body.slice(0, 2000));
  if (options["array-length"]) {
    const items = JSON.parse(body);
    if (!Array.isArray(items)) throw new Error("verwacht een JSON-lijst");
    console.log(`array-length: ${items.length}`);
  }
  console.log(`HTTP ${response.status}`);
  console.log(`cache-control: ${response.headers.get("cache-control") ?? "-"}`);
  console.log(`x-request-id: ${response.headers.has("x-request-id") ? "aanwezig" : "afwezig"}`);
  for (const cookie of response.headers.getSetCookie()) {
    const [pair, ...attributes] = cookie.split(";");
    const [name, ...rawValue] = pair.split("=");
    const value = rawValue.join("=").replace(/^"(.*)"$/, "$1");
    console.log(`set-cookie: ${name}=${value === "" ? "" : "<verborgen>"};${attributes.join(";")}`);
    if (options["token-out"] && name === "aimm_session") console.log(`TOKEN ${value}`);
  }
} catch (error) {
  console.log(`geen antwoord: ${error.message}`);
  process.exit(1);
}
