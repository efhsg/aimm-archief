# F2.1 zoeken — Plan

Uitwerking van [spec.md](spec.md); de spec blijft leidend. Gelezen op `main` @ `d3d6042`,
6 november 2026; controleer de regelnummers.

## Vorm van de zoekuitkomst

Eén aanroep "Ahold" (`search/Ahold`, type stock) op 6 november 2026 gaf deze vorm. Dit
voorbeeld is synthetisch; geen leveranciersdata in Git:

```json
[
  {"Code": "VBD", "Exchange": "AS", "Name": "Voorbeeld NV", "Type": "Common Stock", "Country": "Netherlands", "Currency": "EUR", "ISIN": "NL0000000001", "isPrimary": true},
  {"Code": "0VBD", "Exchange": "LSE", "Name": "Voorbeeld NV", "Type": "Common Stock", "Country": "UK", "Currency": "EUR", "ISIN": "NL0000000001", "isPrimary": false},
  {"Code": "VBDY", "Exchange": "US", "Name": "Voorbeeld NV ADR", "Type": "Common Stock", "Country": "USA", "Currency": "USD", "ISIN": "US0000000002", "isPrimary": true}
]
```

Elke treffer heeft ook `previousClose` en `previousCloseDate`; negeer die. Let op: een ADR heeft
ook `Type: Common Stock` en kan `isPrimary: true` hebben; het eigen ISIN houdt hem apart. Velden
kunnen ontbreken of leeg zijn. Een treffer zonder ISIN kan niet in een groep en valt af.

## Indeling

| Bestand | Inhoud |
|---|---|
| `backend/src/aimm/evidence/contracts.py` | `InstrumentMatch` (ISIN, naam, ticker, beurscode, valuta, primair), fout voor een mislukte zoekopdracht |
| `backend/src/aimm/evidence/api.py` | Poort en `search_instruments(query)`: valideert de term, parseert, filtert en sorteert |
| `backend/src/aimm/evidence/adapters/eodhd.py` | Eén request naar `search/{query}` met `type=stock`, een limiet en `fmt=json`, via dezelfde transport- en sleutelverwijdering als `fetch` |
| `backend/src/aimm/application/config.py`, `bootstrap.py` | Optionele zoekadapter: zonder sleutel geen adapter |
| `backend/src/aimm/application/http.py`, `use_cases.py` | `GET /api/v1/securities/search?q=…`, achter `access.require`; registreer vóór `/{security_id}` |
| `frontend/src/components/security-create.tsx`, `lib/api-client.ts` | Zoekvak, resultaten, formulier invullen |
| `compose.yaml` | `EODHD_API_KEY` en `EODHD_BASE_URL` alleen bij `api` |
| `scripts/eodhd-fake.mjs` | Zoekeindpunt, geteld door de bestaande teller |
| `.env.example`, `README.md`, `.claude/rules/coding-standards.md`, `project/aimm_todo.md` | De gewijzigde afspraak en de taakstand |

Geen migratie en geen wijziging aan beschermde paden.

## Keuzes

- **Lege sleutel.** *Uitwerking run 98:* niet `${EODHD_API_KEY:-}` of een doorgifte zonder
  waarde: Docker bewaart die als regel `EODHD_API_KEY` in de containerconfiguratie, en
  `verify-f2.6.sh` (beschermd) eist dat `api` zonder sleutel geen `EODHD_`-regel heeft. Daarom
  leest `api` `docker/eodhd-search.env` als optioneel `env_file` met pad
  `${EODHD_API_KEY:+docker/eodhd-search.env}`: alleen met een sleutel komen beide variabelen
  erin. Oorspronkelijk plan: Compose geeft `${EODHD_API_KEY:-}` door, dus een lege waarde betekent "geen
  zoekadapter". De route geeft dan 503 met een duidelijke melding. De API moet zonder sleutel
  gewoon starten. `load_eodhd_settings` blijft voor de CLI streng; de CLI moet zonder sleutel
  blijven weigeren. Geef `EODHD_BASE_URL` alleen door als hij een waarde heeft, of behandel
  een lege waarde als de standaard.
- **Beurscode naar MIC.** Een kleine vaste tabel in Evidence: `AS` → `XAMS`, `BR` → `XBRU`,
  `PA` → `XPAR`, `LSE` → `XLON`, `XETRA` → `XETR`, `F` → `XFRA`, `STU` → `XSTU`. `US` wijst
  niet op één beurs en blijft dus leeg, net als elke andere code. Controleer de tabel; laat
  liever iets leeg dan te gokken.
- **Leverancierscode.** `{Code}.{Exchange}`, zoals `fundamentals` en `eod` die nu gebruiken.
- **Valuta.** Alleen drie hoofdletters die in de ISO-lijst staan; `GBX` en `ZAc` niet.
  Koerseenheid `1` alleen als de valuta is ingevuld, anders leeg.
- **Sortering.** Groepen op eerste voorkomen in het antwoord; binnen een groep de primaire eerst.
- **Formulier.** `security-create.tsx` leest nu velden via `FormData` en ongecontroleerde
  inputs. Houd die aanpak waar het kan, bijvoorbeeld met een `key` en `defaultValue` per
  gekozen resultaat, zodat handmatig invullen ongewijzigd blijft.
- **Fouten.** Dezelfde vaste meldingen als de import; de tekst van een URL-fout kan de request-URL
  bevatten en mag nooit mee.

## Tests

Volg `.claude/rules/testing.md`. Essentieel:

- groeperen, filteren, MIC en onbekende waarden met een synthetisch antwoord;
- precies één request per zoekopdracht en nul bij lezen, met de bestaande requestteller;
- geen opslag, geen sleutel in een antwoord, geen toegang zonder sessie en de terugval zonder sleutel.

Bewijs in een eigen worktree met de nepleverancier dat de hele keten via de web-ingang werkt. Maak geen
echte EODHD-aanroepen; de eigenaar doet dat bij de acceptatie.
