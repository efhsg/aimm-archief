// Leest de bedrijfsdata van één effect via de API, met de sleutel als bearer; alleen lokaal,
// de API roept de leverancier hiervoor niet aan. Voor scripts/verify-f2.6.sh en
// scripts/verify-backup.sh, in een container in het stacknetwerk:
//   node --input-type=module - <web-url> <effect-id>   (via stdin; sleutel uit AIMM_KEY)
// Uitvoer, uit de JSON-velden: per dataset "DATASET <dataset> <freshness> prijzen <n>
// handelingen <n> laatste-slot <close> eerste-bedrag <amount>", en "API <sha256>" over alle
// antwoorden. Gelijke uitvoer = gelijke data. Exit 1 als een antwoord geen 200 is.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";

const [web, securityId] = process.argv.slice(2);
const key = process.env.AIMM_KEY;
assert(web && securityId && key);
const get = async (path) => {
  const response = await fetch(`${web}${path}`, {
    headers: { Accept: "application/json", Authorization: `Bearer ${key}` },
    signal: AbortSignal.timeout(20_000),
  });
  const body = await response.json();
  assert.equal(response.status, 200, `${path}: HTTP ${response.status}`);
  return body;
};
const base = `/api/v1/securities/${securityId}`;
const overview = await get(`${base}/company-data`);
const answers = [overview];
for (const status of overview.datasets) {
  const detail = await get(`${base}/listings/${status.listing_id}/company-data/${status.dataset}`);
  answers.push(detail);
  const { prices, capital_actions: actions } = detail;
  console.log(`DATASET ${status.dataset} ${status.freshness} prijzen ${prices.length} handelingen ${actions.length}`
    + ` laatste-slot ${prices.at(-1)?.close ?? "-"} eerste-bedrag ${actions[0]?.amount ?? "-"}`);
}
console.log(`API ${createHash("sha256").update(JSON.stringify(answers)).digest("hex")}`);
