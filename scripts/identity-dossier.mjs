// Handmatig samengestelde identiteitsvoorbeelden; geen leverancierspayloads.
// Draait uitsluitend via verify-f2.1.sh in diens wegwerpproject.
import assert from 'node:assert/strict';
import { chromium } from '@playwright/test';

const origin = process.env.E2E_BASE_URL;
const key = process.env.AIMM_API_KEY;
assert(origin && key);
const browser = await chromium.launch({ args: [
  `--host-resolver-rules=MAP ${new URL(origin).host} ${process.env.E2E_WEB_TARGET}`,
] });
try {
  const page = await browser.newPage();
  await page.goto(origin);
  await page.getByLabel('API-sleutel').fill(key);
  await page.getByRole('button', { name: 'Ontgrendelen', exact: true }).click();
  await page.getByRole('heading', { name: 'Aandelen', exact: true }).waitFor();
  const aholdInput = {
    company_name: 'Koninklijke Ahold Delhaize N.V.', name: 'Ahold Delhaize',
    isin: 'NL0011794037', share_class: 'Gewoon', listings: [
      { exchange: 'XAMS', symbol: 'AD', currency: 'EUR', quote_unit: '1',
        provider_identifiers: [{ provider: 'voorbeeld', code: 'AD.AS', valid_from: '2026-01-01' }] },
      { exchange: 'XBRU', symbol: 'AD', currency: 'EUR', quote_unit: '1', provider_identifiers: [] },
    ],
  };
  // Via API, met dezelfde browsercookie en Origin als de UI.
  const api = async (method, path, body) => page.evaluate(async ({ method, path, body }) => {
    const response = await fetch(path, { method, headers: { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body) });
    return { status: response.status, body: await response.json() };
  }, { method, path, body });
  const path = '/api/v1/securities';
  const created = await api('POST', path, aholdInput);
  assert.equal(created.status, 201, JSON.stringify(created.body));
  const ahold = created.body;
  assert.equal(ahold.listings.length, 2);

  // Tweede aandeel volledig via UI; een ongeldige ISIN laat de invoer staan.
  await page.goto(`${origin}/aandelen/nieuw`);
  await page.getByLabel('Onderneming', { exact: true }).fill('ASML Holding N.V.');
  await page.getByLabel('Naam aandeel').fill('ASML');
  await page.getByLabel('ISIN', { exact: true }).fill('NL0010273216');
  // De vaste keuzes; de dropdown begint leeg en zonder keuze verstuurt het formulier niets.
  const shareClass = page.getByLabel('Aandelenklasse');
  assert.equal(await shareClass.inputValue(), '');
  assert.deepEqual(await shareClass.locator('option:not([disabled])').evaluateAll((options) => options.map((option) => option.value)),
    ['Gewoon', 'Preferent', 'Klasse A', 'Klasse B', 'Certificaat']);
  assert.equal(await shareClass.evaluate((select) => select.validity.valueMissing), true);
  await shareClass.selectOption('Gewoon');
  await page.getByLabel('Beurs (MIC)').fill('XAMS');
  await page.getByLabel('Ticker', { exact: true }).fill('ASML');
  await page.getByLabel('Noteringsvaluta (ISO 4217)').fill('EUR');
  await page.getByRole('button', { name: 'Aandeel aanmaken', exact: true }).click();
  await page.getByRole('alert').filter({ hasText: 'controlecijfer' }).waitFor();
  assert.equal(await page.getByLabel('Naam aandeel').inputValue(), 'ASML');
  await page.getByLabel('ISIN', { exact: true }).fill('NL0010273215');
  await page.getByRole('button', { name: 'Aandeel aanmaken', exact: true }).click();
  await page.waitForURL(/\/aandelen\/[0-9a-f-]{36}$/);
  await page.getByRole('heading', { name: 'ASML', exact: true }).waitFor();
  const asmlId = new URL(page.url()).pathname.split('/').at(-1);
  assert.notEqual(asmlId, ahold.id);
  const asml = (await api('GET', `${path}/${asmlId}`)).body;
  assert.notEqual(asml.company_id, ahold.company_id);

  // Zoeken met twee gekozen noteringen: alleen de eerste krijgt de leveranciersidentifier,
  // want een effect heeft per leverancier één geldige identifier. Het zoekantwoord is
  // nagemaakt in de browser; er gaat geen request naar de leverancier.
  const listing = (symbol, exchange_code, mic, primary) => ({ symbol, exchange_code, mic,
    currency: 'EUR', quote_unit: '1', provider: 'eodhd', provider_code: `${symbol}.${exchange_code}`, primary });
  await page.route('**/api/v1/securities/search?*', (route) => route.fulfill({ json: { matches: [{
    isin: 'NL0011794037', name: 'Koninklijke Ahold Delhaize N.V.',
    listings: [listing('AD', 'AS', 'XAMS', true), listing('AD', 'BR', 'XBRU', false)],
  }] } }));
  await page.goto(`${origin}/aandelen/nieuw`);
  await page.getByLabel('Zoek op naam, ticker of ISIN').fill('Ahold');
  await page.getByRole('button', { name: 'Zoeken', exact: true }).click();
  await page.getByLabel('AD.BR kiezen').check();
  assert(await page.getByLabel('AD.AS kiezen').isChecked());
  await page.getByRole('button', { name: 'Formulier invullen', exact: true }).click();
  await page.locator('input[name="1-exchange"]').waitFor();
  const value = (name) => page.locator(`input[name="${name}"]`).inputValue();
  assert.deepEqual(
    [await value('0-exchange'), await value('0-provider'), await value('0-code'), await value('0-valid_from') !== ''],
    ['XAMS', 'eodhd', 'AD.AS', true]);
  assert.deepEqual(
    [await value('1-exchange'), await value('1-provider'), await value('1-code'), await value('1-valid_from')],
    ['XBRU', '', '', '']);
  await page.unroute('**/api/v1/securities/search?*');
  console.log('ZOEKEN: twee gekozen noteringen, identifier alleen op de eerste');
  for (const security of [ahold, asml]) {
    await page.goto(`${origin}/aandelen/${security.id}`);
    await page.getByRole('heading', { name: security.name, exact: true }).waitFor();
    const dossier = await page.locator('article').innerText();
    assert(dossier.includes(security.isin));
    assert(dossier.includes(security.company_name));
    assert(dossier.includes(security.id));
    const other = security.id === ahold.id ? asml : ahold;
    assert(!dossier.includes(other.isin));
    assert(!dossier.includes(other.id));
    if (security.id === asml.id) assert(!dossier.includes('AD.AS'));
    await page.reload();
    await page.getByRole('heading', { name: security.name, exact: true }).waitFor();
    assert.deepEqual((await api('GET', `${path}/${security.id}`)).body, security);
  }
  await page.goto(`${origin}/aandelen/geen-uuid`);
  const dossierAlert = page.getByRole('main').getByRole('alert');
  await dossierAlert.filter({ hasText: 'Onbekend aandeel.' }).waitFor();
  assert(!(await dossierAlert.innerText()).includes('ingevulde velden'));
  console.log('DOSSIER: ongeldig adres toont Onbekend aandeel.');
  const baseline = (await api('GET', path)).body;
  for (const [input, status, message] of [
    [aholdInput, 409, 'ISIN'],
    [{ ...aholdInput, isin: 'NL0011794038' }, 422, 'controlecijfer'],
    [{ ...aholdInput, listings: [{ ...aholdInput.listings[0], currency: 'ZZZ' }] }, 422, 'ISO 4217'],
    [{ ...aholdInput, isin: 'GB0002634946', listings: [{ ...aholdInput.listings[0], symbol: 'TEST' }] }, 409, 'leverancier'],
  ]) {
    const response = await api('POST', path, input);
    assert.equal(response.status, status, JSON.stringify(response.body));
    assert(response.body.detail.includes(message));
    assert.deepEqual((await api('GET', path)).body, baseline);
    console.log(`GEWEIGERD ${status}: ${response.body.detail}`);
  }
  console.log(`IDENTITEITEN ${ahold.id} ${asml.id}; twee noteringen; dossiers geïsoleerd; herladen stabiel`);
  console.log('F2.1 IDENTITEIT GESLAAGD');
} finally {
  await browser.close();
}
