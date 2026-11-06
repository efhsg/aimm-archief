# F2.4 — Eenmalige proeven uit run 96

Bron voor de stappen in `scripts/verify-backup.sh`; zie [plan.md](plan.md). Ze draaiden groen op
6 november 2026 in een wegwerpinstantie, met synthetische bestanden. Deze tekst is geen eindproduct:
de vaste projectnaam en paden horen niet in het verify-script. Verwijder dit bestand in deze opdracht
als de stappen zijn overgenomen.

## backup-proof.sh

````sh
#!/bin/sh
# F2.4-proef back-up en herstel in het eigen Compose-project van deze worktree.
set -u
cd "$(dirname "$0")/../.."
grep -q '^COMPOSE_PROJECT_NAME=pm36-wt137-e96187$' .env || { echo "verkeerd project"; exit 1; }
set -a; . ./.env; set +a
origin="http://$AIMM_HOSTNAME:$AIMM_WEB_PORT"
api() { docker compose run --rm -T --no-deps -e AIMM_KEY="$AIMM_API_KEY" e2e node --input-type=module - "http://web:3000$1" --auth bearer ${2:+--method "$2"} <scripts/http-check.mjs 2>/dev/null | grep -v '^cache-control\|^x-request'; }
sql() { docker compose exec -T db sh -c 'psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh "$1"; }
wait_job() {
    for _ in $(seq 1 60); do
        job=$(sql "SELECT kind, status, coalesce(file, ''), coalesce(message, '') FROM backup.jobs ORDER BY id DESC LIMIT 1")
        case $job in *"|succeeded|"* | *"|failed|"*) echo "aanvraag: $job"; return 0 ;; esac
        sleep 2
    done
    echo "FOUT: aanvraag niet afgerond: $job"; exit 1
}
docs_sha() { docker compose exec -T api sh -c 'cd /data/documents && find . -type f ! -name ".*" | sort | xargs -r sha256sum'; }
copy_sha() { docker compose exec -T backup sh -c 'cd /backups/documents 2>/dev/null && find . -type f ! -name ".*" | sort | xargs -r sha256sum'; }

echo "== Documentmap (api) en rechten"
docker compose exec -T api sh -c 'stat -c "%u %a %n" /data/documents /data/documents/* /data/documents/*/*'
echo "== Mounts van backup"
docker inspect -f '{{len .Mounts}} mounts: {{range .Mounts}}{{.Type}}:{{.Name}}:{{.Destination}}:{{.RW}} {{end}}' "$(docker compose ps -q backup)"

echo "== Mislukte kopie: één bestand tijdelijk onleesbaar (0600) voor de back-updienst"
first=$(docker compose exec -T api sh -c 'ls /data/documents/*/* | head -n 1' | tr -d '\r')
docker compose exec -T api chmod 600 "$first"
api /api/v1/backups POST | grep HTTP
wait_job
docker compose logs --no-color --since 2m backup | grep -i "document" | sed 's/^/  log: /'
docker compose exec -T api chmod 644 "$first"

echo "== Volgende back-up kopieert het ontbrekende bestand alsnog"
api /api/v1/backups POST | grep HTTP
wait_job
older=$(printf '%s' "$job" | cut -d'|' -f3)
docker compose logs --no-color --since 1m backup | grep -i "document" | sed 's/^/  log: /'
echo "-- documentmap:"; docs_sha
echo "-- back-upbestemming /backups/documents:"; copy_sha
if [ "$(docs_sha | sed 's| \./| |')" = "$(copy_sha | sed 's| \./| |')" ]; then echo "OK   elk documentbestand staat in de back-up met dezelfde SHA-256"; else echo "FOUT verschil"; exit 1; fi
docker compose exec -T backup sh -c 'cd /backups/documents && for f in */*; do [ "$(sha256sum < "$f" | cut -d" " -f1)" = "${f#*/}" ] || echo "FOUT $f"; done; echo "naam = SHA-256 gecontroleerd"; ls -1A /backups | grep -v "^aimm-" ; stat -c "%u %a %n" /backups/documents'

echo "== Herstel van de oudere back-up $older na een nieuw document"
docker compose run --rm -T --no-deps -e AIMM_KEY="$AIMM_API_KEY" -e WEB=http://web:3000 -e ORIGIN="$origin" e2e node --input-type=module - <<'JS' 2>/dev/null
const base = process.env.WEB, headers = { Authorization: `Bearer ${process.env.AIMM_KEY}`, Origin: process.env.ORIGIN };
const [a] = (await (await fetch(`${base}/api/v1/securities`, { headers })).json()).filter((s) => s.isin === "NL0011794037");
const r = await fetch(`${base}/api/v1/securities/${a.id}/documents?filename=na-backup.txt`, { method: "POST", headers: { ...headers, "Content-Type": "text/plain" }, body: "Toegevoegd na de back-up\n" });
console.log(`nieuw document na de back-up: HTTP ${r.status}`);
JS
echo "documenten vóór herstel: $(sql 'SELECT count(*) FROM evidence.documents')"
api "/api/v1/backups/$older/restore" POST | grep HTTP
wait_job
echo "documenten na herstel: $(sql 'SELECT count(*) FROM evidence.documents')"
docker compose run --rm -T --no-deps -e AIMM_KEY="$AIMM_API_KEY" -e WEB=http://web:3000 e2e node --input-type=module - <<'JS' 2>/dev/null
import { createHash } from "node:crypto";
const base = process.env.WEB, headers = { Authorization: `Bearer ${process.env.AIMM_KEY}` };
let failed = 0;
for (const s of await (await fetch(`${base}/api/v1/securities`, { headers })).json()) {
  for (const d of await (await fetch(`${base}/api/v1/securities/${s.id}/documents`, { headers })).json()) {
    const r = await fetch(`${base}/api/v1/securities/${s.id}/documents/${d.id}`, { headers });
    const sha = createHash("sha256").update(Buffer.from(await r.arrayBuffer())).digest("hex");
    const ok = r.status === 200 && sha === d.sha256;
    if (!ok) failed += 1;
    console.log(`${ok ? "OK  " : "FOUT"} na herstel te openen: ${s.name} / ${d.filename} HTTP ${r.status} sha ${sha === d.sha256 ? "gelijk" : "anders"}`);
  }
}
process.exit(failed ? 1 : 0);
JS
echo "exit $?"
````

## web-proof.mjs

````js
// F2.4-proef via de bestaande web-ingang (Next.js-rewrite op web:3000), als browser:
// sessiecookie na unlock en de web-origin. Synthetische bestanden; sleutel uit de omgeving.
import { createHash, randomBytes } from "node:crypto";

const base = process.env.WEB;
const origin = process.env.ORIGIN;
const sha = (bytes) => createHash("sha256").update(bytes).digest("hex");
let cookie = "";
async function call(path, init = {}) {
  const headers = { Origin: origin, ...(cookie ? { Cookie: cookie } : {}), ...(init.headers ?? {}) };
  const response = await fetch(`${base}${path}`, { ...init, headers, signal: AbortSignal.timeout(300_000) });
  return response;
}
function check(label, ok) { console.log(`${ok ? "OK  " : "FOUT"} ${label}`); if (!ok) process.exitCode = 1; }

const unlock = await call("/api/v1/auth/unlock", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: process.env.AIMM_KEY }) });
check(`unlock ${unlock.status}`, unlock.status === 204);
cookie = unlock.headers.getSetCookie()[0].split(";")[0];

async function security(isin, name, symbol) {
  const body = { company_name: `${name} N.V.`, name, isin, share_class: "Gewoon",
    listings: [{ exchange: "XAMS", symbol, currency: "EUR", quote_unit: "1", provider_identifiers: [] }] };
  const response = await call("/api/v1/securities", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const json = await response.json();
  if (response.status === 201) return json.id;
  const list = await (await call("/api/v1/securities")).json();
  return list.find((item) => item.isin === isin).id;
}
const a = await security("NL0011794037", "Ahold Delhaize", "AD");
const b = await security("NL0010273215", "ASML", "ASML");

const big = Buffer.concat([Buffer.from("%PDF-1.7\n"), randomBytes(50 * 1024 * 1024 - 9)]);
const started = Date.now();
const up = await call(`/api/v1/securities/${a}/documents?filename=${encodeURIComponent("jaarverslag 50MB.pdf")}`,
  { method: "POST", headers: { "Content-Type": "application/pdf" }, body: big });
const doc = await up.json();
check(`50 MB upload via web: HTTP ${up.status}, ${doc.size_bytes} bytes, ${Date.now() - started} ms`, up.status === 201 && doc.size_bytes === big.length);
check(`SHA-256 van de API gelijk aan het origineel (${doc.sha256})`, doc.sha256 === sha(big));
const down = await call(`/api/v1/securities/${a}/documents/${doc.id}`);
const bytes = Buffer.from(await down.arrayBuffer());
check(`50 MB download via web: HTTP ${down.status}, ${bytes.length} bytes, byte-voor-byte gelijk`, down.status === 200 && bytes.equals(big));
console.log(`     content-type: ${down.headers.get("content-type")}; disposition: ${down.headers.get("content-disposition")}; nosniff: ${down.headers.get("x-content-type-options")}`);
const again = await call(`/api/v1/securities/${a}/documents?filename=kopie.pdf`, { method: "POST", headers: { "Content-Type": "application/pdf" }, body: big });
check(`zelfde bestand opnieuw: HTTP ${again.status}, zelfde ID`, again.status === 200 && (await again.json()).id === doc.id);
const over = await call(`/api/v1/securities/${a}/documents?filename=te-groot.pdf`, { method: "POST", headers: { "Content-Type": "application/pdf" }, body: Buffer.concat([big, Buffer.from("x")]) });
check(`50 MB + 1 byte: HTTP ${over.status} ${JSON.stringify(await over.json())}`, over.status === 413);

const text = Buffer.from("Notulen AVA — synthetisch\n");
const t = await call(`/api/v1/securities/${b}/documents?filename=notulen.txt`, { method: "POST", headers: { "Content-Type": "text/plain" }, body: text });
const tdoc = await t.json();
check(`tekst bij tweede aandeel: HTTP ${t.status}`, t.status === 201);
const listA = await (await call(`/api/v1/securities/${a}/documents`)).json();
const listB = await (await call(`/api/v1/securities/${b}/documents`)).json();
check(`dossier A toont alleen eigen document: ${listA.map((d) => d.filename)}`, listA.length === 1 && listA[0].id === doc.id);
check(`dossier B toont alleen eigen document: ${listB.map((d) => d.filename)}`, listB.length === 1 && listB[0].id === tdoc.id);
const across = await call(`/api/v1/securities/${b}/documents/${doc.id}`);
check(`document van A via B: HTTP ${across.status} ${await across.text()}`, across.status === 404);
const foreign = await fetch(`${base}/api/v1/securities/${a}/documents?filename=x.txt`, { method: "POST", headers: { Origin: "http://evil.localhost:8505", Cookie: cookie, "Content-Type": "text/plain" }, body: "x" });
check(`verkeerde Origin: HTTP ${foreign.status}`, foreign.status === 403);
const anonymous = await fetch(`${base}/api/v1/securities/${a}/documents/${doc.id}`);
check(`zonder sessie ophalen: HTTP ${anonymous.status}`, anonymous.status === 401);
console.log(`SHA ${doc.sha256} ${tdoc.sha256}`);
````
