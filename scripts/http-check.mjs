// HTTP-verzoek voor de verify-scripts. Draait in een wegwerpcontainer in het stacknetwerk
// (de runner bereikt de hostpoort niet); het script komt via stdin:
//   node --input-type=module - <url> [opties]
// Opties: --method M, --auth none|bearer|cookie, --origin O, --json BODY,
// --key-body (body {"key": AIMM_KEY}), --token-out.
// Uitvoer: de body (hoogstens 2000 tekens) en daarna "HTTP <status>".
// Geheimen komen alleen uit de omgeving (AIMM_KEY, AIMM_COOKIE) en worden nooit
// geprint. Met --token-out staat de sessiecookie op de laatste regel ("TOKEN …");
// verify-1b.sh haalt die eruit vóór het loggen.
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
  console.log((await response.text()).slice(0, 2000));
  console.log(`HTTP ${response.status}`);
  if (options["token-out"]) {
    for (const cookie of response.headers.getSetCookie()) {
      const [name, ...value] = cookie.split(";")[0].split("=");
      if (name === "aimm_session") console.log(`TOKEN ${value.join("=").replace(/^"(.*)"$/, "$1")}`);
    }
  }
} catch (error) {
  console.log(`geen antwoord: ${error.message}`);
  process.exit(1);
}
