# Uitvoeringsverslag Ahold-keten

De live-proef bewaarde een run en een margevariant op het Ahold-snapshot van **20 november 2026** met **P0 €34,58** op dezelfde handelsdag. De run gebruikt rekenversie 2, drie horizonjaren, vier modeljaren, kₑ 5,97% en q 10%. De vier scenario's gebruiken uitkeerbare capaciteit met economische voortzettingswaarde voor verkoop op H. De zichtbare herkomst staat bij iedere openingswaarde in de uitvoer. [Aannamebestand](../ahold-aannames.json), [brononderbouwing](../aannames.md)

De gewogen horizon-IRR is **21,00%** en K(q) **€45,27**. De variant met vier jaar 3,4% EBIT-marge in Basis geeft **16,72%** en **€40,88**, een daling van 4,29 procentpunt en €4,39 per aandeel op ongeronde uitkomsten. Die variant toetst aanhoudende prijsinvesteringen en cybernasleep. [Ahold Q3 2026, Outlook en Subsequent events](https://media.aholddelhaize.com/media/voehurnq/ahold-delhaize-q3-2026-interim-report.pdf)

| Reeks | Scenario | Gewicht | V0 (€) | P[H] (€) | K_s(q) (€) | Horizon-IRR | Impliciet LT-rendement |
|---|---|---:|---:|---:|---:|---:|---:|
| Run | Negatief | 10% | 23,59 | 24,27 | 21,24 | −7,38% | 4,26% |
| Run | Bescheiden tegenvaller | 25% | 44,49 | 45,84 | 40,02 | 15,84% | 7,32% |
| Run | Basis | 50% | 54,13 | 55,92 | 48,68 | 24,17% | 8,54% |
| Run | Positief | 15% | 65,28 | 68,02 | 58,68 | 32,64% | 9,62% |
| Variant | Basis | 50% | 44,35 | 45,61 | 39,90 | 15,73% | 7,26% |

## Kernaannames

| Kernaanname | Anker | Keuze en bereik | Tegenbewijs en omslag |
|---|---|---|---|
| Omzetgroei | €92,35 mld in 2025 en Q3 2026 +1,2% vergelijkbaar exclusief benzine. Groei werkt via omzet en werkkapitaal door in FCFE. | Basis 2,0% in jaar 1, daarna 2,5% per jaar. Jaar 1 loopt van −2,5% tot 3,5%. | Acquisities en benzine helpen de vergelijking. Twee opeenvolgende kwartalen zonder positieve vergelijkbare groei exclusief benzine na Q4 2026 zetten het groeipad op de tegenvaller. |
| IFRS EBIT-marge | 3,84% in 2025 en 4,23% in Q3 2026 met pensioenbate. Prijsinvesteringen en herstelkosten drukken de FCFE. | Basis 3,8%, 3,9%, 4,0%, 4,0%. In jaar 1 van 2,4% tot 4,1%. | Daling van de Amerikaanse underlying marge en cyberkosten. Twee opeenvolgende rapportages onder 3,4% op twaalfmaandsbasis na correctie voor eenmalige baten zetten de marge op het variantpad. |
| Stabiele groei en herinvestering | €2,56 mld kasinvesteringen en €2,26 mld winst uit voortgezette activiteiten in 2025. Groei vraagt nieuwe investeringen in winkels en logistiek. | Basis 1,5% groei vanaf jaar 5 bij 11% rendement op nieuw eigen vermogen. Groei loopt van 0,5% tot 2,0%. | Onderhoudscapex en rendement op nieuwe winkels ontbreken. Twee jaarverslagen zonder duurzame winstgroei per aandeel bij vergelijkbare capex zetten groei op 0,5%. |

[Ahold jaarverslag 2025](https://media.aholddelhaize.com/media/um1hqw4v/annual-report-2025.pdf), [Ahold Q3 2026](https://media.aholddelhaize.com/media/voehurnq/ahold-delhaize-q3-2026-interim-report.pdf)

## Toetsen op de run

- **Omgekeerde toets.** Met vaste overige basisinvoer brengt een uniforme jaarlijkse omzetgroei van −6,33% V0 op €34,58. In de margevariant is dat −2,43%. Beide hebben één oplossing in [−10%, 12%] en een geslaagde terugrekening.
- **Stress.** Negatief geeft in beide runs 19,62% ongedisconteerd verlies bij P0. Bij K(q) is dat 38,60% in de run en 32,01% in de variant. De positielimiet is **niet vastgesteld**. Verliesbudget en concentratiegrens zijn niet opgegeven.
- **Indexrendement.** De basis impliceert 8,54% langetermijnrendement op uitkeerbare FCFE en de variant 7,26%. AEX impliceert 4,60% op dezelfde handelsdag bij aangenomen nominale groei van 2,5%. De vergelijking is **beperkt vergelijkbaar** doordat de AEX-berekening fondsuitkeringen als proxy voor indexdividenden gebruikt. [Euronext AEX](https://live.euronext.com/en/markets/amsterdam/indices/list), [BlackRock IAEX](https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf)
- **P/FCFE op H.** €3,559 mld balanskas min €36 mln geblokkeerde kas geeft €3,523 mld openingskas. Na de buffer van €2,5 mld resteert €1,023 mld. Op €2,1 mld core-FCFE geeft (€34,58 × 881 mln − €1,023 mld) / €2,1 mld een aankoopmultiple van 14,02×. FCFE op H is €2,131 mld in de run en €1,675 mld in de variant. Met nul overtollige kas op H volgt een verkoopprijs van €33,91 en 7,12% horizon-IRR, tegen €26,66 en −1,30% in de variant. Economische verkoop op H geeft €55,92 en 24,17% in de run en €45,61 en 15,73% in de variant. [Ahold Q3 2026, toelichting 8](https://media.aholddelhaize.com/media/voehurnq/ahold-delhaize-q3-2026-interim-report.pdf#page=21)

## Historische multiples

| Boekjaar | EODHD-handelsdatum | Slotkoers (€) | EV/EBITDA |
|---|---|---:|---:|
| 2020 | Koers ontbreekt | — | — |
| 2021 | 31 december 2021 | 30,135 | 6,74× |
| 2022 | 30 december 2022 | 26,84 | 5,54× |
| 2023 | 29 december 2023 | 26,015 | 6,14× |
| 2024 | 27 december 2024 | 31,38 | 6,82× |
| 2025 | 24 december 2025 | 34,57 | 6,36× |

EV/EBITDA bij P0 op boekjaar 2025 is 6,36×. Bij economische P[H] is EV/EBITDA 8,38× in de basis en 7,82× in de variant, boven 5,54–6,82× over 2021–2025. De kapitalisatie van genormaliseerde FCFE tegen kₑ 5,97% en 1,5% groei verhoogt de verkoopprijs per euro EBITDA. Dit werkt ook door in de variant met lagere marge. Beide toetsen rekenen leases als financiering. Op H blijven kortlopende beleggingen en minderheidsbelangen op hun snapshotwaarde van 2025.

K/W op H is 19,53× in de run en 19,44× in de variant, op modelnettowinst per aandeel. Historische vergelijking en K/W bij P0 op 2025 zijn onbeschikbaar door ontbrekende verwaterde underlying WPA.

## Brongegevens voor opdracht 10

- Leg voor Tesco Tsjechië en Slowakije bij afronding de kasprijs, het gebruik van bestaande middelen, de getrokken financiering en de overgenomen lease- en kasstroombrug vast. De huidige scenario’s waarderen zelfstandig Ahold. [Ahold Q3 2026, toelichting 13](https://media.aholddelhaize.com/media/voehurnq/ahold-delhaize-q3-2026-interim-report.pdf#page=30)
- Gebruik bronwaarden voor LTM-omzet en voor de mutaties tussen kwartaalultimo en peildatum in kas, schuld, werkkapitaal en aandelen. De analist leidt LTM-omzet hier af uit het jaarcijfer 2025 en de eerste negen maanden van 2026.
- Sluit de 881 mln aandelen uit het snapshot (EODHD, 30 september) aan op de 865.173.863 gewone aandelen die Ahold voor 27 september vermeldt en op mutaties tot de peildatum. Het verschil tussen de twee gerapporteerde standen is 1,83%. [Ahold Q3 2026, Note 6](https://media.aholddelhaize.com/media/voehurnq/ahold-delhaize-q3-2026-interim-report.pdf)
- Leg de verwaterde underlying WPA per boekjaar vast. Behoud de bron en vindplaats voor alle posten van de EV-brug. De vastgelegde koerslevering bevat geen slotkoers bij het einde van boekjaar 2020.
- Splits leasehoofdsom, leaserente, afschrijvingen van gebruiksrechten en leasevervanging. Sluit geschatte herfinanciering en liquide buffer aan op vervalprofielen en kasbehoefte. Leg onderhouds- en groeicapex, cash-equivalente aandelenbeloning, cashrente, werkkapitaal, overige kasaanpassingen en genormaliseerde core-FCFE vast.
- Onderbouw de geprojecteerde margedrivers en het rendement op nieuwe investeringen met gerealiseerde cijfers na het incident. Leg gedateerde kₑ-invoer en een indexkasstroompad op dezelfde maatstaf vast.

## Uitgevoerde controles

`sh scripts/verify-ahold-keten-live.sh` eindigde met **exit 0** op bronversie
`b53d3eab0a893cb7fcca9692cdcc87f4e6237bcc` in leeg Compose-project `aimm-verify-20261122t175814z-af11eb`.
De werkboom was schoon bij start en einde. Het project is na afloop opgeruimd.
Logpad `artifacts/verify-ahold-keten-live-20261122T175814Z.log`. De exitstatus staat ook in `artifacts/ahold-r1/live-console.log`.

| Eis | Bewijs van de herstelronde |
|---|---|
| R1-F1, openingskas en P/FCFE | Beide opdrachten `toon` geven €3,523 mld openingskas en €1,023 mld overtollige openingskas. Onafhankelijke narekening van multiple en verkoopprijzen slaagt. Log `artifacts/ahold-r1/p-fcfe-narekening.log`. |
| R1-F2, kas- en schuldpad | De brongebonden stand-alone aanname geldt voor alle vier scenario’s. De invoervergelijking bevestigt dat behalve openingskas geen modelwaarden zijn gewijzigd. De live-proef accepteert de invoer voor run en variant. Log `artifacts/ahold-r1/invoercontrole.log`. |
| R1-F3, bèta en kₑ | De CAPM-narekening geeft 4,66% / 5,97% / 6,70% en bevestigt dezelfde centrale voet in de vier eindfasen. `toon` toont 5,97%. Log `artifacts/ahold-r1/invoercontrole.log`. |
| Herhaling, toegang en Evidence | `herhaal` gaf 0 verschillen. De live-proef controleerde de afwezige leverancierstoegang en telde vooraf en achteraf 7 imports en 7 leveringen. |
| Variant en ontbrekende waarde | De variant noemt de ouderrun en toont vier wijzigingen van één kernaanname. De ontbrekende verwijzing naar `opening.omzet` voor 2026 gaf exit 1 en de database bevatte alleen run en variant. |
| Handberekend P/FCFE-geval | `cd backend && uv run --locked pytest tests/test_analytics.py::test_vaste_p_fcfe -q` gaf 1 geslaagde test, exit 0. Log `artifacts/ahold-r1/p-fcfe-pytest.log`. |

### Controles uit de eerdere bouwronde

| Eis | Bewijs |
|---|---|
| Handberekeningen | `uv run --locked pytest tests/test_analytics.py -q` gaf 64 geslaagde tests. `test_historische_multiples` geeft K/W 10 en EV/EBITDA 6,25 en behandelt ontbrekende posten en onbruikbare WPA. `test_vaste_p_fcfe` geeft multiple 6, verkoop 25 en IRR 25%. `test_stresspad_met_nulgewicht` geeft verlies 40% en limiet 5%, en laat de limiet bij ontbrekend budget onbepaald. |
| Vastgelegde koerslevering | `sh scripts/verify-f2.6.sh` gaf exit 0. De nepleverancier corrigeerde 17,25 naar 18,25 op de boekjaarkoersdatum. `toon` las voor dezelfde run ongewijzigd 5,5625× EV/EBITDA uit de oorspronkelijke levering. Lezen veroorzaakte geen extra leveranciersrequest. |
| Opslag en herstel | `pytest -m integration -q tests/test_runopslag_integration.py` in een wegwerpproject gaf 8 geslaagde tests. `sh scripts/verify-backup.sh` gaf exit 0 en controleerde herstel en herhaling van run en variant. |
| Statische controles | Backendformatter, Ruff, mypy, alle dertien importgrenzen, controle van verify-koppeling en `git diff --check` slaagden. |

De eerdere controles staan in `artifacts/verify-f2.6-20261122T174618Z.log`,
`artifacts/verify-backup-20261122T174227Z.log`, `artifacts/verify-ahold-runopslag-20261122T174806Z.log`
en `artifacts/ahold-rekenkern.log`.

## Gewijzigde bestanden in de herstelronde

- `ahold-aannames.json` bevat de gecorrigeerde kas en de bronreden voor het gekozen kas- en schuldpad.
- `aannames.md` sluit kas en leases aan en onderbouwt bèta en kₑ.
- `implementation/report.md` bevat de nieuwe run, variant en verificatie.

### Gewijzigde bestanden in de eerdere bouwronde

- `backend/src/aimm/analytics/` bevat de rekenversie, nieuwe invoer en de stress-, P/FCFE- en multipleformules.
- `backend/src/aimm/evidence/api.py` en `adapters/postgres.py` lezen de jaarultimo-slotkoersen uit de vastgelegde levering. `backend/src/aimm/application/use_cases.py` koppelt perioden en bronwaarden. `cli.py` toont de datums, toetsuitkomsten en historie.
- `backend/tests/test_analytics.py` en `fixtures/analytics-aannamebestand.json` dekken de aangepaste invoer en de handberekende gevallen. `scripts/eodhd-fake.mjs` en `scripts/verify-f2.6.sh` toetsen de koerscorrectie. `scripts/verify-ahold-keten-live.sh` voert de echte keten uit.
- `ahold-aannames.json` en `aannames.md` leggen de invoer en onderbouwing vast. `project/aimm_mvp.md` plaatst de vier uitgestelde bouwonderdelen op later. `project/aimm_todo.md` legt ontbrekende brongegevens vast.

## Uitvoer van `aimm analyse toon`

<details>
<summary>Run</summary>

```text
Run d8cad8aa-c28e-47e0-b92c-e5b7fd2c6edd · effect 4468dc3e-c6db-424a-a10d-253eb3abad90 · snapshot 9e30209d-20de-492d-94e3-b4790dbd25a3
Rekenversie 2 · contractversie 2.0
Methode {"eindfase":"perpetuiteit","kasstroombasis":"fcfe","leases":"financiering","uitkeringsbasis":"capaciteit"}
H 3 jaar · N 4 jaar · q 0.1 · k_e 0.05970751656301909393139031533179
Peildatum snapshot 2026-11-20 · koersdatum P0 2026-11-20
P0 34.58 · {"bronnen":[{"bron":"eodhd","datum":"2026-11-20","oorsprong":"86e6ccc4-1bb3-4ac1-b9a5-8ad6a9d7de69","vindplaats":"2026-11-20.close","waarde":34.58}],"eenheid":"bedrag_per_aandeel","handelsdatum":"2026-11-20","oorsprong":"bevestigd","valuta":"EUR","verwijzing":{"datum":"2026-11-20","snapshot":"slotkoers"}}
opening.cash 3523000000 · {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), toelichting 8 Cash, p. 21: \u20ac3.559 mln balanskas min \u20ac36 mln geblokkeerde kas geeft \u20ac3.523 mln beschikbare kas op 27 september, gelijk aan de eindstand in het kasstroomoverzicht. Kwartaalstand als benadering op peildatum."}
opening.omzet 92019000000 · {"reden":"Ahold Jaarverslag 2025 en Q4 2025 Summary Report, netto-omzet 2025 \u20ac92.352 mln; Ahold Q3 2026 Interim Report (4 november 2026), Net sales Q3 YTD: \u20ac68.529 mln minus \u20ac68.862 mln. LTM tot 27 september als omzetbasis op peildatum."}
opening.aandelen 881000000 · {"bronnen":[{"bron":"eodhd","datum":"2026-09-30","oorsprong":"62ad2112-b73c-4441-a1b9-9cca3432f451","vindplaats":"outstandingShares.quarterly.0.shares","waarde":881000000}],"eenheid":"aantal","oorsprong":"bevestigd","valuta":null,"verwijzing":{"datum":"2026-11-20","snapshot":"aandelen_uitstaand"}}
opening.bruto_schuld 19747000000 · {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), Net debt: bruto schuld inclusief leases \u20ac19.747 mln op 27 september. Laatst gepubliceerde schuldstand als benadering op peildatum."}
opening.werkkapitaal -3860000000 · {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), Consolidated balance sheet 27 september: \u20ac4.935 mln voorraad + \u20ac2.659 mln vorderingen + \u20ac381 mln vooruitbetaalde/overige activa - \u20ac8.643 mln leveranciers - \u20ac3.192 mln overige kortlopende verplichtingen. Laatste gepubliceerde stand als benadering op peildatum."}
Gewogen koopgrens K(q) {"redenen":[],"status":"bruikbaar","waarde":45.27019118821792624470577886790101}
Gewogen IRR {"redenen":[],"status":"bruikbaar","waarde":0.210026239513535650761803407980472}
Omgekeerde toets {"aantal_oplossingen":1,"interval":{"bovengrens":0.12,"ondergrens":-0.1},"omzetgroei":{"redenen":[],"status":"bruikbaar","waarde":-0.06331801632119256686853992258821914},"terugrekening":{"berekend":34.58000000000000000000000000000001,"eenheid":"bedrag per aandeel","naam":"V0 bij opgeloste groei","reden":null,"status":"geslaagd","tolerantie":0.0000003458000000000000000000000000000001,"verschil":0.00000000000000000000000000000001,"verwacht":34.58}}
Stresspad negatief · verlies bij P0 {"redenen":[],"status":"bruikbaar","waarde":0.1962180222792152218867363222019855}
Stressverlies bij K(q) {"redenen":[],"status":"bruikbaar","waarde":0.3860246652366990598160025080512813}
Positielimiet niet vastgesteld
P/FCFE op H zonder herwaardering {"economische_prijs":{"redenen":[],"status":"bruikbaar","waarde":55.91913249719939906242274946984235},"fcfe_h":2130713214.4275,"irr":{"redenen":[],"status":"bruikbaar","waarde":0.071239048360436102330415174589104},"multiple":14.01999047619047619047619047619048,"overtollige_cash_h":0,"overtollige_cash_p0":1023000000,"referentie":2100000000,"verkoopprijs":{"redenen":[],"status":"bruikbaar","waarde":33.90758112799857653640343765201882}}
Scenario negatief
  V0 {"redenen":[],"status":"bruikbaar","waarde":23.58810681552035795476265951117338} · P[H] {"redenen":[],"status":"bruikbaar","waarde":24.27447816146222060104996104295454}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":21.23530972710261872822702130445898} · IRR {"redenen":[],"status":"bruikbaar","waarde":-0.0738329128627169053251594231320147}
  K_s {"redenen":[],"status":"bruikbaar","waarde":21.23530972710261872822702130445898} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.04259011317776056747051415809457882} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Scenario bescheiden tegenvaller
  V0 {"redenen":[],"status":"bruikbaar","waarde":44.49226956577058483766200904693216} · P[H] {"redenen":[],"status":"bruikbaar","waarde":45.84218034225990258541844810755979}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":40.02144650269025207656558976741662} · IRR {"redenen":[],"status":"bruikbaar","waarde":0.158385147540566651228401727711906}
  K_s {"redenen":[],"status":"bruikbaar","waarde":40.02144650269025207656558976741662} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.07321700179913651796076617439888204} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Scenario basis
  V0 {"redenen":[],"status":"bruikbaar","waarde":54.1282515694712001358945139809748} · P[H] {"redenen":[],"status":"bruikbaar","waarde":55.91913249719939906242274946984235}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":48.67811254677524820592203406153542} · IRR {"redenen":[],"status":"bruikbaar","waarde":0.241672381488571194430427726089986}
  K_s {"redenen":[],"status":"bruikbaar","waarde":48.67811254677524820592203406153542} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.08544150106477014554578777226308342} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Scenario positief
  V0 {"redenen":[],"status":"bruikbaar","waarde":65.27828507657408807326966188405911} · P[H] {"redenen":[],"status":"bruikbaar","waarde":68.01796050153296723679570305734674}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":58.68161544298318166520441509888828} · IRR {"redenen":[],"status":"bruikbaar","waarde":0.326404613228919434980674622195824}
  K_s {"redenen":[],"status":"bruikbaar","waarde":58.68161544298318166520441509888828} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.09624558575047541271190917481125706} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Multiples boekjaar 2020 {"koers":null,"multiples":{"ev_ebitda":{"redenen":["slotkoers ontbreekt"],"status":"onbeschikbaar","waarde":null},"kw":{"redenen":["slotkoers ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2021 {"koers":{"bron":"eodhd","handelsdatum":"2021-12-31","levering":"86e6ccc4-1bb3-4ac1-b9a5-8ad6a9d7de69","slotkoers":30.135,"vindplaats":"2021-12-31.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.738474790580053737948474790580054},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2022 {"koers":{"bron":"eodhd","handelsdatum":"2022-12-30","levering":"86e6ccc4-1bb3-4ac1-b9a5-8ad6a9d7de69","slotkoers":26.84,"vindplaats":"2022-12-30.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":5.541135953339813914734064713234273},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2023 {"koers":{"bron":"eodhd","handelsdatum":"2023-12-29","levering":"86e6ccc4-1bb3-4ac1-b9a5-8ad6a9d7de69","slotkoers":26.015,"vindplaats":"2023-12-29.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.141159328476401647133354450427621},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2024 {"koers":{"bron":"eodhd","handelsdatum":"2024-12-27","levering":"86e6ccc4-1bb3-4ac1-b9a5-8ad6a9d7de69","slotkoers":31.38,"vindplaats":"2024-12-27.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.819642286809326093899712551900351},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2025 {"koers":{"bron":"eodhd","handelsdatum":"2025-12-24","levering":"86e6ccc4-1bb3-4ac1-b9a5-8ad6a9d7de69","slotkoers":34.57,"vindplaats":"2025-12-24.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.361252805836139169472502805836139},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Bandbreedte K/W {"jaren":[],"reden":"Geen boekjaar met een berekenbare multiple."}
Bandbreedte EV/EBITDA {"hoog":6.819642286809326093899712551900351,"jaren":["2021","2022","2023","2024","2025"],"laag":5.541135953339813914734064713234273}
Multiples bij P0 op boekjaar 2025 {"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.362505611672278338945005611672278},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}
Multiples van P[H] in de basis (kortlopende beleggingen en minderheidsbelangen op snapshotwaarde van boekjaar 2025, modelnettowinst per aandeel als underlying) {"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":8.382400071756574669965769625518694},"kw":{"redenen":[],"status":"bruikbaar","waarde":19.52817936035790069075942511781747}}
```

</details>

<details>
<summary>Margevariant</summary>

```text
Run 966b7892-4a75-4fcf-96ff-43c8e963bf31 · effect 4468dc3e-c6db-424a-a10d-253eb3abad90 · snapshot 9e30209d-20de-492d-94e3-b4790dbd25a3
Rekenversie 2 · contractversie 2.0
Methode {"eindfase":"perpetuiteit","kasstroombasis":"fcfe","leases":"financiering","uitkeringsbasis":"capaciteit"}
H 3 jaar · N 4 jaar · q 0.1 · k_e 0.05970751656301909393139031533179
Peildatum snapshot 2026-11-20 · koersdatum P0 2026-11-20
P0 34.58 · {"bronnen":[{"bron":"eodhd","datum":"2026-11-20","oorsprong":"86e6ccc4-1bb3-4ac1-b9a5-8ad6a9d7de69","vindplaats":"2026-11-20.close","waarde":34.58}],"eenheid":"bedrag_per_aandeel","handelsdatum":"2026-11-20","oorsprong":"bevestigd","valuta":"EUR","verwijzing":{"datum":"2026-11-20","snapshot":"slotkoers"}}
opening.cash 3523000000 · {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), toelichting 8 Cash, p. 21: \u20ac3.559 mln balanskas min \u20ac36 mln geblokkeerde kas geeft \u20ac3.523 mln beschikbare kas op 27 september, gelijk aan de eindstand in het kasstroomoverzicht. Kwartaalstand als benadering op peildatum."}
opening.omzet 92019000000 · {"reden":"Ahold Jaarverslag 2025 en Q4 2025 Summary Report, netto-omzet 2025 \u20ac92.352 mln; Ahold Q3 2026 Interim Report (4 november 2026), Net sales Q3 YTD: \u20ac68.529 mln minus \u20ac68.862 mln. LTM tot 27 september als omzetbasis op peildatum."}
opening.aandelen 881000000 · {"bronnen":[{"bron":"eodhd","datum":"2026-09-30","oorsprong":"62ad2112-b73c-4441-a1b9-9cca3432f451","vindplaats":"outstandingShares.quarterly.0.shares","waarde":881000000}],"eenheid":"aantal","oorsprong":"bevestigd","valuta":null,"verwijzing":{"datum":"2026-11-20","snapshot":"aandelen_uitstaand"}}
opening.bruto_schuld 19747000000 · {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), Net debt: bruto schuld inclusief leases \u20ac19.747 mln op 27 september. Laatst gepubliceerde schuldstand als benadering op peildatum."}
opening.werkkapitaal -3860000000 · {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), Consolidated balance sheet 27 september: \u20ac4.935 mln voorraad + \u20ac2.659 mln vorderingen + \u20ac381 mln vooruitbetaalde/overige activa - \u20ac8.643 mln leveranciers - \u20ac3.192 mln overige kortlopende verplichtingen. Laatste gepubliceerde stand als benadering op peildatum."}
Gewogen koopgrens K(q) {"redenen":[],"status":"bruikbaar","waarde":40.8809995135442414450176178529647}
Gewogen IRR {"redenen":[],"status":"bruikbaar","waarde":0.167157405246633111409138013712932}
Omgekeerde toets {"aantal_oplossingen":1,"interval":{"bovengrens":0.12,"ondergrens":-0.1},"omzetgroei":{"redenen":[],"status":"bruikbaar","waarde":-0.02425325275693943944952861315450506},"terugrekening":{"berekend":34.57999999999999999999999999999999,"eenheid":"bedrag per aandeel","naam":"V0 bij opgeloste groei","reden":null,"status":"geslaagd","tolerantie":0.0000003458,"verschil":-0.00000000000000000000000000000001,"verwacht":34.58}}
Stresspad negatief · verlies bij P0 {"redenen":[],"status":"bruikbaar","waarde":0.1962180222792152218867363222019855}
Stressverlies bij K(q) {"redenen":[],"status":"bruikbaar","waarde":0.3201051559324992114763773539008196}
Positielimiet niet vastgesteld
P/FCFE op H zonder herwaardering {"economische_prijs":{"redenen":[],"status":"bruikbaar","waarde":45.61173291402083105641336428054502},"fcfe_h":1675130343.08775,"irr":{"redenen":[],"status":"bruikbaar","waarde":-0.0129999275310012802777174592655414},"multiple":14.01999047619047619047619047619048,"overtollige_cash_h":0,"overtollige_cash_p0":1023000000,"referentie":2100000000,"verkoopprijs":{"redenen":[],"status":"bruikbaar","waarde":26.65756124457200894275985081887467}}
Scenario negatief
  V0 {"redenen":[],"status":"bruikbaar","waarde":23.58810681552035795476265951117338} · P[H] {"redenen":[],"status":"bruikbaar","waarde":24.27447816146222060104996104295454}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":21.23530972710261872822702130445898} · IRR {"redenen":[],"status":"bruikbaar","waarde":-0.0738329128627169053251594231320147}
  K_s {"redenen":[],"status":"bruikbaar","waarde":21.23530972710261872822702130445898} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.04259011317776056747051415809457882} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Scenario bescheiden tegenvaller
  V0 {"redenen":[],"status":"bruikbaar","waarde":44.49226956577058483766200904693216} · P[H] {"redenen":[],"status":"bruikbaar","waarde":45.84218034225990258541844810755979}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":40.02144650269025207656558976741662} · IRR {"redenen":[],"status":"bruikbaar","waarde":0.158385147540566651228401727711906}
  K_s {"redenen":[],"status":"bruikbaar","waarde":40.02144650269025207656558976741662} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.07321700179913651796076617439888204} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Scenario basis
  V0 {"redenen":[],"status":"bruikbaar","waarde":44.34822043473340017970451629311027} · P[H] {"redenen":[],"status":"bruikbaar","waarde":45.61173291402083105641336428054502}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":39.89972919742787860654571203166281} · IRR {"redenen":[],"status":"bruikbaar","waarde":0.157251772399669301971773486632402}
  K_s {"redenen":[],"status":"bruikbaar","waarde":39.89972919742787860654571203166281} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.07257803116014266729768545508141838} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Scenario positief
  V0 {"redenen":[],"status":"bruikbaar","waarde":65.27828507657408807326966188405911} · P[H] {"redenen":[],"status":"bruikbaar","waarde":68.01796050153296723679570305734674}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":58.68161544298318166520441509888828} · IRR {"redenen":[],"status":"bruikbaar","waarde":0.326404613228919434980674622195824}
  K_s {"redenen":[],"status":"bruikbaar","waarde":58.68161544298318166520441509888828} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.09624558575047541271190917481125706} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Multiples boekjaar 2020 {"koers":null,"multiples":{"ev_ebitda":{"redenen":["slotkoers ontbreekt"],"status":"onbeschikbaar","waarde":null},"kw":{"redenen":["slotkoers ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2021 {"koers":{"bron":"eodhd","handelsdatum":"2021-12-31","levering":"86e6ccc4-1bb3-4ac1-b9a5-8ad6a9d7de69","slotkoers":30.135,"vindplaats":"2021-12-31.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.738474790580053737948474790580054},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2022 {"koers":{"bron":"eodhd","handelsdatum":"2022-12-30","levering":"86e6ccc4-1bb3-4ac1-b9a5-8ad6a9d7de69","slotkoers":26.84,"vindplaats":"2022-12-30.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":5.541135953339813914734064713234273},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2023 {"koers":{"bron":"eodhd","handelsdatum":"2023-12-29","levering":"86e6ccc4-1bb3-4ac1-b9a5-8ad6a9d7de69","slotkoers":26.015,"vindplaats":"2023-12-29.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.141159328476401647133354450427621},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2024 {"koers":{"bron":"eodhd","handelsdatum":"2024-12-27","levering":"86e6ccc4-1bb3-4ac1-b9a5-8ad6a9d7de69","slotkoers":31.38,"vindplaats":"2024-12-27.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.819642286809326093899712551900351},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2025 {"koers":{"bron":"eodhd","handelsdatum":"2025-12-24","levering":"86e6ccc4-1bb3-4ac1-b9a5-8ad6a9d7de69","slotkoers":34.57,"vindplaats":"2025-12-24.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.361252805836139169472502805836139},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Bandbreedte K/W {"jaren":[],"reden":"Geen boekjaar met een berekenbare multiple."}
Bandbreedte EV/EBITDA {"hoog":6.819642286809326093899712551900351,"jaren":["2021","2022","2023","2024","2025"],"laag":5.541135953339813914734064713234273}
Multiples bij P0 op boekjaar 2025 {"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.362505611672278338945005611672278},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}
Multiples van P[H] in de basis (kortlopende beleggingen en minderheidsbelangen op snapshotwaarde van boekjaar 2025, modelnettowinst per aandeel als underlying) {"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":7.817631532886181202863341583042897},"kw":{"redenen":[],"status":"bruikbaar","waarde":19.43911311260916051230452140781197}}
Ouderrun d8cad8aa-c28e-47e0-b92c-e5b7fd2c6edd
Gewijzigde opgeloste invoer
  scenarios[basis].jaren[1].ebitmarge · oud {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), IFRS Operating income, Outlook en Subsequent events; Ahold Jaarverslag 2025 en Q4 2025 Summary Report, IFRS bedrijfsresultaat. Eigen margepad basis, jaar 1.","waarde":0.038} · nieuw {"reden":"Ahold Q3 2026 Interim Report, Outlook en Subsequent events: toets vier jaar aanhoudende prijsinvesteringen en cybernasleep.","waarde":0.034}
  scenarios[basis].jaren[2].ebitmarge · oud {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), IFRS Operating income, Outlook en Subsequent events; Ahold Jaarverslag 2025 en Q4 2025 Summary Report, IFRS bedrijfsresultaat. Eigen margepad basis, jaar 2.","waarde":0.039} · nieuw {"reden":"Ahold Q3 2026 Interim Report, Outlook en Subsequent events: toets vier jaar aanhoudende prijsinvesteringen en cybernasleep.","waarde":0.034}
  scenarios[basis].jaren[3].ebitmarge · oud {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), IFRS Operating income, Outlook en Subsequent events; Ahold Jaarverslag 2025 en Q4 2025 Summary Report, IFRS bedrijfsresultaat. Eigen margepad basis, jaar 3.","waarde":0.04} · nieuw {"reden":"Ahold Q3 2026 Interim Report, Outlook en Subsequent events: toets vier jaar aanhoudende prijsinvesteringen en cybernasleep.","waarde":0.034}
  scenarios[basis].jaren[4].ebitmarge · oud {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), IFRS Operating income, Outlook en Subsequent events; Ahold Jaarverslag 2025 en Q4 2025 Summary Report, IFRS bedrijfsresultaat. Eigen margepad basis, jaar 4.","waarde":0.04} · nieuw {"reden":"Ahold Q3 2026 Interim Report, Outlook en Subsequent events: toets vier jaar aanhoudende prijsinvesteringen en cybernasleep.","waarde":0.034}
Effect van de variant
  Gewogen IRR {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":0.167157405246633111409138013712932},"oud":{"redenen":[],"status":"bruikbaar","waarde":0.210026239513535650761803407980472},"verschil":-0.04286883426690253935266539427}
  Gewogen koopgrens K(q) {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":40.8809995135442414450176178529647},"oud":{"redenen":[],"status":"bruikbaar","waarde":45.27019118821792624470577886790101},"verschil":-4.389191674673684799688161015}
  negatief V0 {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":23.58810681552035795476265951117338},"oud":{"redenen":[],"status":"bruikbaar","waarde":23.58810681552035795476265951117338},"verschil":0}
  negatief P[H] {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":24.27447816146222060104996104295454},"oud":{"redenen":[],"status":"bruikbaar","waarde":24.27447816146222060104996104295454},"verschil":0}
  bescheiden tegenvaller V0 {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":44.49226956577058483766200904693216},"oud":{"redenen":[],"status":"bruikbaar","waarde":44.49226956577058483766200904693216},"verschil":0}
  bescheiden tegenvaller P[H] {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":45.84218034225990258541844810755979},"oud":{"redenen":[],"status":"bruikbaar","waarde":45.84218034225990258541844810755979},"verschil":0}
  basis V0 {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":44.34822043473340017970451629311027},"oud":{"redenen":[],"status":"bruikbaar","waarde":54.1282515694712001358945139809748},"verschil":-9.780031134737799956189997688}
  basis P[H] {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":45.61173291402083105641336428054502},"oud":{"redenen":[],"status":"bruikbaar","waarde":55.91913249719939906242274946984235},"verschil":-10.30739958317856800600938519}
  positief V0 {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":65.27828507657408807326966188405911},"oud":{"redenen":[],"status":"bruikbaar","waarde":65.27828507657408807326966188405911},"verschil":0}
  positief P[H] {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":68.01796050153296723679570305734674},"oud":{"redenen":[],"status":"bruikbaar","waarde":68.01796050153296723679570305734674},"verschil":0}
```

</details>

<!-- promptmanager-loop-run-trace run=180 -->
## Runspoor looprun #180

Dit runspoor vat het opgeslagen bewijs van looprun #180 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 180
- Keten: `Implementation loop`
- Branch: `delivery/run-180-08-ahold-keten` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `bc0735d54214`, spec `5b98ae29500e`

### Release

- Releasecommit: `d9c4da13c736`
- Mergecommit: `97afd6a337e7`
- Gedeployde commit: `97afd6a337e7`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `bc0735d54214`, spec `5b98ae29500e`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `bc0735d54214`, spec `5b98ae29500e`
- Eerdere controlerondes: 1

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `ef92c3dacd79`, spec `5b98ae29500e`, bevindingen: 3
  - hoog: Voor de overtollige openingskas van Resultaat 2 gebruikt de run €3,559 miljard inclusief €36 miljoen geblokkeerde kas, waardoor hij bij de opgegeven buffer €1,059 miljard als uitkeerbaar behandelt terwijl hoogstens €1,023 miljard beschikbaar is. \[Ahold Q3 2026, toelichting 8\](https://media.aholddel…
  - hoog: De Ahold-scenario’s laten de op de peildatum al aangekondigde Tesco-overname van €1,7 miljard inclusief leases buiten het kas- en schuldpad zonder de brongebonden motivering die Resultaat 1 verlangt voor een aanname die de uitkeerbare kas en financiering beïnvloedt. \[Ahold Q3 2026, toelichting 13\](…
  - middel: De onderbouwing van kₑ vermeldt 5,97% en de CAPM-invoer, maar mist de vergelijking van de gemeten bèta met sectorgenoten en de onderbouwde onder- en bovengrens voor kₑ die het in Resultaat 1 aangewezen rekenprotocol §1.1 vraagt.
  - Tegelijk met de controles (item #2723): controles green in 94 s, review in 291 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `bc0735d54214`, spec `5b98ae29500e`, bevindingen: 1
  - middel: De bètavergelijking voor Resultaat 1 mist de aansluiting van kas, schuld en leases die rekenprotocol §1.1 vraagt, terwijl de gepubliceerde schuld en beurswaarde al sterk uiteenlopende indicatieve D/E-verhoudingen van 169% voor Carrefour en 49% voor Jerónimo Martins opleveren. \[Andra Carrefour\](http…
  - Tegelijk met de controles (item #2730): controles green in 81 s, review in 96 s

### Acceptatieproeven

- Versie `d9c4da13c736`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-11-22 19:16:12: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
