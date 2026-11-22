# Uitvoeringsverslag Ahold-keten

De live-proef bewaarde een run en een margevariant op het Ahold-snapshot van **20 november 2026** met **P0 €34,58** op dezelfde handelsdag. De run gebruikt rekenversie 2, drie horizonjaren, vier modeljaren, kₑ 5,97% en q 10%. De vier scenario's gebruiken uitkeerbare capaciteit met economische voortzettingswaarde voor verkoop op H. De zichtbare herkomst staat bij iedere openingswaarde in de uitvoer. [Aannamebestand](../ahold-aannames.json), [brononderbouwing](../aannames.md)

De gewogen horizon-IRR is **21,05%** en K(q) **€45,31**. De variant met vier jaar 3,4% EBIT-marge in Basis brengt deze uitkomsten op **16,76%** en **€40,92**, een daling van 4,29 procentpunt en €4,39 per aandeel. Die variant toetst aanhoudende prijsinvesteringen en cybernasleep. [Ahold Q3 2026, Outlook en Subsequent events](https://media.aholddelhaize.com/media/voehurnq/ahold-delhaize-q3-2026-interim-report.pdf)

| Reeks | Scenario | Gewicht | V0 (€) | P[H] (€) | K_s(q) (€) | Horizon-IRR | Impliciet LT-rendement |
|---|---|---:|---:|---:|---:|---:|---:|
| Run | Negatief | 10% | 23,63 | 24,27 | 21,27 | −7,34% | 4,26% |
| Run | Bescheiden tegenvaller | 25% | 44,53 | 45,84 | 40,06 | 15,88% | 7,33% |
| Run | Basis | 50% | 54,17 | 55,92 | 48,72 | 24,21% | 8,55% |
| Run | Positief | 15% | 65,32 | 68,02 | 58,72 | 32,68% | 9,63% |
| Variant | Basis | 50% | 44,39 | 45,61 | 39,94 | 15,77% | 7,26% |

## Kernaannames

| Kernaanname | Anker | Keuze en bereik | Tegenbewijs en omslag |
|---|---|---|---|
| Omzetgroei | €92,35 mld in 2025 en Q3 2026 +1,2% vergelijkbaar exclusief benzine. Groei werkt via omzet en werkkapitaal door in FCFE. | Basis 2,0% in jaar 1, daarna 2,5% per jaar. Jaar 1 loopt van −2,5% tot 3,5%. | Acquisities en benzine helpen de vergelijking. Twee opeenvolgende kwartalen zonder positieve vergelijkbare groei exclusief benzine na Q4 2026 zetten het groeipad op de tegenvaller. |
| IFRS EBIT-marge | 3,84% in 2025 en 4,23% in Q3 2026 met pensioenbate. Prijsinvesteringen en herstelkosten drukken de FCFE. | Basis 3,8%, 3,9%, 4,0%, 4,0%. In jaar 1 van 2,4% tot 4,1%. | Daling van de Amerikaanse underlying marge en cyberkosten. Twee opeenvolgende rapportages onder 3,4% op twaalfmaandsbasis na correctie voor eenmalige baten zetten de marge op het variantpad. |
| Stabiele groei en herinvestering | €2,56 mld kasinvesteringen en €2,26 mld winst uit voortgezette activiteiten in 2025. Groei vraagt nieuwe investeringen in winkels en logistiek. | Basis 1,5% groei vanaf jaar 5 bij 11% rendement op nieuw eigen vermogen. Groei loopt van 0,5% tot 2,0%. | Onderhoudscapex en rendement op nieuwe winkels ontbreken. Twee jaarverslagen zonder duurzame winstgroei per aandeel bij vergelijkbare capex zetten groei op 0,5%. |

[Ahold jaarverslag 2025](https://media.aholddelhaize.com/media/um1hqw4v/annual-report-2025.pdf), [Ahold Q3 2026](https://media.aholddelhaize.com/media/voehurnq/ahold-delhaize-q3-2026-interim-report.pdf)

## Toetsen op de run

- **Omgekeerde toets.** Met vaste overige basisinvoer maakt −6,35% uniforme jaarlijkse omzetgroei V0 gelijk aan €34,58. In de margevariant is het kruispunt −2,45%. Beide hebben één oplossing in [−10%, 12%] en een geslaagde terugrekening.
- **Stress.** Negatief geeft in beide runs 19,50% ongedisconteerd verlies bij P0. Bij K(q) is dat 38,56% in de run en 31,97% in de variant. De positielimiet is **niet vastgesteld**. Verliesbudget en concentratiegrens zijn niet opgegeven.
- **Indexrendement.** De basis impliceert 8,55% langetermijnrendement op uitkeerbare FCFE en de variant 7,26%. AEX impliceert 4,60% op dezelfde handelsdag bij aangenomen nominale groei van 2,5%. De vergelijking is **beperkt vergelijkbaar** doordat de AEX-berekening fondsuitkeringen als proxy voor indexdividenden gebruikt. [Euronext AEX](https://live.euronext.com/en/markets/amsterdam/indices/list), [BlackRock IAEX](https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf)
- **P/FCFE op H.** Na aftrek van €1,059 mld overtollige openingskas is de aankoopmultiple 14,00× op €2,1 mld core-FCFE. FCFE op H van €2,131 mld geeft met die multiple een verkoopprijs van €33,87 en 7,13% horizon-IRR. De variant geeft €26,62 en −1,29%. Met economische verkoop op H zijn de basisuitkomsten €55,92 en 24,21% en de variantuitkomsten €45,61 en 15,77%. In beide runs houdt het capaciteitsmodel op H alleen de buffer aan.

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

- Gebruik bronwaarden voor LTM-omzet en voor de mutaties tussen kwartaalultimo en peildatum in kas, schuld, werkkapitaal en aandelen. De analist leidt LTM-omzet hier af uit het jaarcijfer 2025 en de eerste negen maanden van 2026.
- Sluit de 881 mln aandelen uit het snapshot (EODHD, 30 september) aan op de 865.173.863 gewone aandelen die Ahold voor 27 september vermeldt en op mutaties tot de peildatum. Het verschil tussen de twee gerapporteerde standen is 1,83%. [Ahold Q3 2026, Note 6](https://media.aholddelhaize.com/media/voehurnq/ahold-delhaize-q3-2026-interim-report.pdf)
- Leg de verwaterde underlying WPA per boekjaar vast. Behoud de bron en vindplaats voor alle posten van de EV-brug. De vastgelegde koerslevering bevat geen slotkoers bij het einde van boekjaar 2020.
- Splits leasehoofdsom, leaserente, afschrijvingen van gebruiksrechten en leasevervanging. Sluit geschatte herfinanciering en liquide buffer aan op vervalprofielen en kasbehoefte. Leg onderhouds- en groeicapex, cash-equivalente aandelenbeloning, cashrente, werkkapitaal, overige kasaanpassingen en genormaliseerde core-FCFE vast.
- Onderbouw de geprojecteerde margedrivers en het rendement op nieuwe investeringen met gerealiseerde cijfers na het incident. Leg gedateerde kₑ-invoer en een indexkasstroompad op dezelfde maatstaf vast.

## Uitgevoerde controles

| Eis | Bewijs |
|---|---|
| Vast snapshot en bron per openingswaarde | `sh scripts/verify-ahold-keten-live.sh` gaf exit 0 en twee bewaarde runs. Beide opdrachten `toon` tonen de snapshotdatum, handelsdatum, P0 en openingsherkomst. |
| Herhaling, variant en ontbrekende waarde | `herhaal` gaf 0 verschillen. De variant verwijst naar de ouderrun en toont vier gemotiveerde wijzigingen van één kernaanname. De ontbrekende verwijzing naar `netto_omzet` voor 2026 gaf exit 1 met de verwijzing en zonder derde run. |
| Gesloten toegang en gelijkblijvende Evidence | De live-proef controleerde de API-omgeving en de afwezige Codex-login. De Evidence-telling was vóór en na de analyses 7 imports en 7 leveringen. |
| Handberekeningen | `uv run --locked pytest tests/test_analytics.py -q` gaf 64 geslaagde tests. `test_historische_multiples` geeft K/W 10 en EV/EBITDA 6,25 en behandelt ontbrekende posten en onbruikbare WPA. `test_vaste_p_fcfe` geeft multiple 6, verkoop 25 en IRR 25%. `test_stresspad_met_nulgewicht` geeft verlies 40% en limiet 5%, en laat de limiet bij ontbrekend budget onbepaald. |
| Vastgelegde koerslevering | `sh scripts/verify-f2.6.sh` gaf exit 0. De nepleverancier corrigeerde 17,25 naar 18,25 op de boekjaarkoersdatum. `toon` las voor dezelfde run ongewijzigd 5,5625× EV/EBITDA uit de oorspronkelijke levering. Lezen veroorzaakte geen extra leveranciersrequest. |
| Opslag en herstel | `pytest -m integration -q tests/test_runopslag_integration.py` in een wegwerpproject gaf 8 geslaagde tests. `sh scripts/verify-backup.sh` gaf exit 0 en controleerde herstel en herhaling van run en variant. |
| Statische controles | Backendformatter, Ruff, mypy, alle dertien importgrenzen, controle van verify-koppeling en `git diff --check` slaagden. |

Logbestanden

- `artifacts/verify-ahold-keten-live-20261122T174227Z.log` voor de live-proef op backendbronversie `10f8808`.
- `artifacts/verify-f2.6-20261122T174618Z.log` voor de gecorrigeerde koersimport.
- `artifacts/verify-backup-20261122T174227Z.log` voor de back-upketen.
- `artifacts/verify-ahold-runopslag-20261122T174806Z.log` voor de gerichte PostgreSQL-tests.
- `artifacts/ahold-rekenkern.log` voor de rekenkern en de statische backendcontroles.

## Gewijzigde bestanden

- `backend/src/aimm/analytics/` bevat de rekenversie, nieuwe invoer en de stress-, P/FCFE- en multipleformules.
- `backend/src/aimm/evidence/api.py` en `adapters/postgres.py` lezen de jaarultimo-slotkoersen uit de vastgelegde levering. `backend/src/aimm/application/use_cases.py` koppelt perioden en bronwaarden. `cli.py` toont de datums, toetsuitkomsten en historie.
- `backend/tests/test_analytics.py` en `fixtures/analytics-aannamebestand.json` dekken de aangepaste invoer en de handberekende gevallen. `scripts/eodhd-fake.mjs` en `scripts/verify-f2.6.sh` toetsen de koerscorrectie. `scripts/verify-ahold-keten-live.sh` voert de echte keten uit.
- `ahold-aannames.json` en `aannames.md` leggen de invoer en onderbouwing vast. `project/aimm_mvp.md` plaatst de vier uitgestelde bouwonderdelen op later. `project/aimm_todo.md` legt ontbrekende brongegevens vast.

## Uitvoer van `aimm analyse toon`

<details>
<summary>Run</summary>

```text
Run c2201c52-7d10-4a46-9b33-94d90be86cc9 · effect aa3f277a-d0ee-453a-a41d-7937269da1a5 · snapshot 5e9530be-5c1b-455b-9b63-8716b5172b48
Rekenversie 2 · contractversie 2.0
Methode {"eindfase":"perpetuiteit","kasstroombasis":"fcfe","leases":"financiering","uitkeringsbasis":"capaciteit"}
H 3 jaar · N 4 jaar · q 0.1 · k_e 0.05970751656301909393139031533179
Peildatum snapshot 2026-11-20 · koersdatum P0 2026-11-20
P0 34.58 · {"bronnen":[{"bron":"eodhd","datum":"2026-11-20","oorsprong":"76f53528-4108-486e-b038-2d13fb736b68","vindplaats":"2026-11-20.close","waarde":34.58}],"eenheid":"bedrag_per_aandeel","handelsdatum":"2026-11-20","oorsprong":"bevestigd","valuta":"EUR","verwijzing":{"datum":"2026-11-20","snapshot":"slotkoers"}}
opening.cash 3559000000 · {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), Consolidated balance sheet: \u20ac3.559 mln op 27 september. Laatst gepubliceerde kasstand als benadering op peildatum."}
opening.omzet 92019000000 · {"reden":"Ahold Jaarverslag 2025 en Q4 2025 Summary Report, netto-omzet 2025 \u20ac92.352 mln; Ahold Q3 2026 Interim Report (4 november 2026), Net sales Q3 YTD: \u20ac68.529 mln minus \u20ac68.862 mln. LTM tot 27 september als omzetbasis op peildatum."}
opening.aandelen 881000000 · {"bronnen":[{"bron":"eodhd","datum":"2026-09-30","oorsprong":"0fdcfbe0-43e2-45f1-98e2-afffb7d72f8b","vindplaats":"outstandingShares.quarterly.0.shares","waarde":881000000}],"eenheid":"aantal","oorsprong":"bevestigd","valuta":null,"verwijzing":{"datum":"2026-11-20","snapshot":"aandelen_uitstaand"}}
opening.bruto_schuld 19747000000 · {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), Net debt: bruto schuld inclusief leases \u20ac19.747 mln op 27 september. Laatst gepubliceerde schuldstand als benadering op peildatum."}
opening.werkkapitaal -3860000000 · {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), Consolidated balance sheet 27 september: \u20ac4.935 mln voorraad + \u20ac2.659 mln vorderingen + \u20ac381 mln vooruitbetaalde/overige activa - \u20ac8.643 mln leveranciers - \u20ac3.192 mln overige kortlopende verplichtingen. Laatste gepubliceerde stand als benadering op peildatum."}
Gewogen koopgrens K(q) {"redenen":[],"status":"bruikbaar","waarde":45.30805415385614727452726271889679}
Gewogen IRR {"redenen":[],"status":"bruikbaar","waarde":0.210454702693320442522259811837874}
Omgekeerde toets {"aantal_oplossingen":1,"interval":{"bovengrens":0.12,"ondergrens":-0.1},"omzetgroei":{"redenen":[],"status":"bruikbaar","waarde":-0.06351779905434714469235223911980735},"terugrekening":{"berekend":34.57999999999999999999999999999998,"eenheid":"bedrag per aandeel","naam":"V0 bij opgeloste groei","reden":null,"status":"geslaagd","tolerantie":0.0000003458,"verschil":-0.00000000000000000000000000000002,"verwacht":34.58}}
Stresspad negatief · verlies bij P0 {"redenen":[],"status":"bruikbaar","waarde":0.1950135901738929797582333656925772}
Stressverlies bij K(q) {"redenen":[],"status":"bruikbaar","waarde":0.3856185048852371597147145920175432}
Positielimiet niet vastgesteld
P/FCFE op H zonder herwaardering {"economische_prijs":{"redenen":[],"status":"bruikbaar","waarde":55.91913249719939906242274946984235},"fcfe_h":2130713214.4275,"irr":{"redenen":[],"status":"bruikbaar","waarde":0.071296801632334279160166787147806},"multiple":14.00284761904761904761904761904762,"overtollige_cash_h":0,"overtollige_cash_p0":1059000000,"referentie":2100000000,"verkoopprijs":{"redenen":[],"status":"bruikbaar","waarde":33.86612084167924785146748824387871}}
Scenario negatief
  V0 {"redenen":[],"status":"bruikbaar","waarde":23.62740941699394702925293196625832} · P[H] {"redenen":[],"status":"bruikbaar","waarde":24.27447816146222060104996104295454}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":21.27317269274083975804850515545475} · IRR {"redenen":[],"status":"bruikbaar","waarde":-0.0734112050542127339288864137733829}
  K_s {"redenen":[],"status":"bruikbaar","waarde":21.27317269274083975804850515545475} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.04263285355214952906497809384958616} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Scenario bescheiden tegenvaller
  V0 {"redenen":[],"status":"bruikbaar","waarde":44.53157216724417391215228150201709} · P[H] {"redenen":[],"status":"bruikbaar","waarde":45.84218034225990258541844810755979}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":40.05930946832847310638707361841239} · IRR {"redenen":[],"status":"bruikbaar","waarde":0.158812637523277892860637170364885}
  K_s {"redenen":[],"status":"bruikbaar","waarde":40.05930946832847310638707361841239} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.07328527394065664930463575937710342} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Scenario basis
  V0 {"redenen":[],"status":"bruikbaar","waarde":54.16755417094478921038478643605973} · P[H] {"redenen":[],"status":"bruikbaar","waarde":55.91913249719939906242274946984235}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":48.71597551241346923574351791253119} · IRR {"redenen":[],"status":"bruikbaar","waarde":0.242101922262980845012505004122303}
  K_s {"redenen":[],"status":"bruikbaar","waarde":48.71597551241346923574351791253119} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.08552115069074838803480969009369349} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Scenario positief
  V0 {"redenen":[],"status":"bruikbaar","waarde":65.31758767804767714775993433914405} · P[H] {"redenen":[],"status":"bruikbaar","waarde":68.01796050153296723679570305734674}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":58.71947840862140269502589894988404} · IRR {"redenen":[],"status":"bruikbaar","waarde":0.32683514962012335021009117210498}
  K_s {"redenen":[],"status":"bruikbaar","waarde":58.71947840862140269502589894988404} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.09633234570146849884852155706527251} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Multiples boekjaar 2020 {"koers":null,"multiples":{"ev_ebitda":{"redenen":["slotkoers ontbreekt"],"status":"onbeschikbaar","waarde":null},"kw":{"redenen":["slotkoers ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2021 {"koers":{"bron":"eodhd","handelsdatum":"2021-12-31","levering":"76f53528-4108-486e-b038-2d13fb736b68","slotkoers":30.135,"vindplaats":"2021-12-31.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.738474790580053737948474790580054},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2022 {"koers":{"bron":"eodhd","handelsdatum":"2022-12-30","levering":"76f53528-4108-486e-b038-2d13fb736b68","slotkoers":26.84,"vindplaats":"2022-12-30.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":5.541135953339813914734064713234273},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2023 {"koers":{"bron":"eodhd","handelsdatum":"2023-12-29","levering":"76f53528-4108-486e-b038-2d13fb736b68","slotkoers":26.015,"vindplaats":"2023-12-29.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.141159328476401647133354450427621},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2024 {"koers":{"bron":"eodhd","handelsdatum":"2024-12-27","levering":"76f53528-4108-486e-b038-2d13fb736b68","slotkoers":31.38,"vindplaats":"2024-12-27.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.819642286809326093899712551900351},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2025 {"koers":{"bron":"eodhd","handelsdatum":"2025-12-24","levering":"76f53528-4108-486e-b038-2d13fb736b68","slotkoers":34.57,"vindplaats":"2025-12-24.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.361252805836139169472502805836139},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Bandbreedte K/W {"jaren":[],"reden":"Geen boekjaar met een berekenbare multiple."}
Bandbreedte EV/EBITDA {"hoog":6.819642286809326093899712551900351,"jaren":["2021","2022","2023","2024","2025"],"laag":5.541135953339813914734064713234273}
Multiples bij P0 op boekjaar 2025 {"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.362505611672278338945005611672278},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}
Multiples van P[H] in de basis (kortlopende beleggingen en minderheidsbelangen op snapshotwaarde van boekjaar 2025, modelnettowinst per aandeel als underlying) {"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":8.382400071756574669965769625518694},"kw":{"redenen":[],"status":"bruikbaar","waarde":19.52817936035790069075942511781747}}
```

</details>

<details>
<summary>Margevariant</summary>

```text
Run db875ac8-0429-4eae-be93-fb41fee3dea5 · effect aa3f277a-d0ee-453a-a41d-7937269da1a5 · snapshot 5e9530be-5c1b-455b-9b63-8716b5172b48
Rekenversie 2 · contractversie 2.0
Methode {"eindfase":"perpetuiteit","kasstroombasis":"fcfe","leases":"financiering","uitkeringsbasis":"capaciteit"}
H 3 jaar · N 4 jaar · q 0.1 · k_e 0.05970751656301909393139031533179
Peildatum snapshot 2026-11-20 · koersdatum P0 2026-11-20
P0 34.58 · {"bronnen":[{"bron":"eodhd","datum":"2026-11-20","oorsprong":"76f53528-4108-486e-b038-2d13fb736b68","vindplaats":"2026-11-20.close","waarde":34.58}],"eenheid":"bedrag_per_aandeel","handelsdatum":"2026-11-20","oorsprong":"bevestigd","valuta":"EUR","verwijzing":{"datum":"2026-11-20","snapshot":"slotkoers"}}
opening.cash 3559000000 · {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), Consolidated balance sheet: \u20ac3.559 mln op 27 september. Laatst gepubliceerde kasstand als benadering op peildatum."}
opening.omzet 92019000000 · {"reden":"Ahold Jaarverslag 2025 en Q4 2025 Summary Report, netto-omzet 2025 \u20ac92.352 mln; Ahold Q3 2026 Interim Report (4 november 2026), Net sales Q3 YTD: \u20ac68.529 mln minus \u20ac68.862 mln. LTM tot 27 september als omzetbasis op peildatum."}
opening.aandelen 881000000 · {"bronnen":[{"bron":"eodhd","datum":"2026-09-30","oorsprong":"0fdcfbe0-43e2-45f1-98e2-afffb7d72f8b","vindplaats":"outstandingShares.quarterly.0.shares","waarde":881000000}],"eenheid":"aantal","oorsprong":"bevestigd","valuta":null,"verwijzing":{"datum":"2026-11-20","snapshot":"aandelen_uitstaand"}}
opening.bruto_schuld 19747000000 · {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), Net debt: bruto schuld inclusief leases \u20ac19.747 mln op 27 september. Laatst gepubliceerde schuldstand als benadering op peildatum."}
opening.werkkapitaal -3860000000 · {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), Consolidated balance sheet 27 september: \u20ac4.935 mln voorraad + \u20ac2.659 mln vorderingen + \u20ac381 mln vooruitbetaalde/overige activa - \u20ac8.643 mln leveranciers - \u20ac3.192 mln overige kortlopende verplichtingen. Laatste gepubliceerde stand als benadering op peildatum."}
Gewogen koopgrens K(q) {"redenen":[],"status":"bruikbaar","waarde":40.91886247918246247483910170396048}
Gewogen IRR {"redenen":[],"status":"bruikbaar","waarde":0.167585243836194317675014858123875}
Omgekeerde toets {"aantal_oplossingen":1,"interval":{"bovengrens":0.12,"ondergrens":-0.1},"omzetgroei":{"redenen":[],"status":"bruikbaar","waarde":-0.02446025116837222467239565227578206},"terugrekening":{"berekend":34.57999999999999999999999999999999,"eenheid":"bedrag per aandeel","naam":"V0 bij opgeloste groei","reden":null,"status":"geslaagd","tolerantie":0.0000003458,"verschil":-0.00000000000000000000000000000001,"verwacht":34.58}}
Stresspad negatief · verlies bij P0 {"redenen":[],"status":"bruikbaar","waarde":0.1950135901738929797582333656925772}
Stressverlies bij K(q) {"redenen":[],"status":"bruikbaar","waarde":0.3197164250118485182713292290649355}
Positielimiet niet vastgesteld
P/FCFE op H zonder herwaardering {"economische_prijs":{"redenen":[],"status":"bruikbaar","waarde":45.61173291402083105641336428054502},"fcfe_h":1675130343.08775,"irr":{"redenen":[],"status":"bruikbaar","waarde":-0.012914439849302008003394180363281},"multiple":14.00284761904761904761904761904762,"overtollige_cash_h":0,"overtollige_cash_p0":1059000000,"referentie":2100000000,"verkoopprijs":{"redenen":[],"status":"bruikbaar","waarde":26.62496587548322509323820334035998}}
Scenario negatief
  V0 {"redenen":[],"status":"bruikbaar","waarde":23.62740941699394702925293196625832} · P[H] {"redenen":[],"status":"bruikbaar","waarde":24.27447816146222060104996104295454}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":21.27317269274083975804850515545475} · IRR {"redenen":[],"status":"bruikbaar","waarde":-0.0734112050542127339288864137733829}
  K_s {"redenen":[],"status":"bruikbaar","waarde":21.27317269274083975804850515545475} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.04263285355214952906497809384958616} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Scenario bescheiden tegenvaller
  V0 {"redenen":[],"status":"bruikbaar","waarde":44.53157216724417391215228150201709} · P[H] {"redenen":[],"status":"bruikbaar","waarde":45.84218034225990258541844810755979}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":40.05930946832847310638707361841239} · IRR {"redenen":[],"status":"bruikbaar","waarde":0.158812637523277892860637170364885}
  K_s {"redenen":[],"status":"bruikbaar","waarde":40.05930946832847310638707361841239} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.07328527394065664930463575937710342} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Scenario basis
  V0 {"redenen":[],"status":"bruikbaar","waarde":44.38752303620698925419478874819521} · P[H] {"redenen":[],"status":"bruikbaar","waarde":45.61173291402083105641336428054502}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":39.93759216306609963636719588265858} · IRR {"redenen":[],"status":"bruikbaar","waarde":0.157680112794335078708458037606449}
  K_s {"redenen":[],"status":"bruikbaar","waarde":39.93759216306609963636719588265858} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.0726439903055056698294280472742975} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Scenario positief
  V0 {"redenen":[],"status":"bruikbaar","waarde":65.31758767804767714775993433914405} · P[H] {"redenen":[],"status":"bruikbaar","waarde":68.01796050153296723679570305734674}
  M(q) {"redenen":[],"status":"bruikbaar","waarde":58.71947840862140269502589894988404} · IRR {"redenen":[],"status":"bruikbaar","waarde":0.32683514962012335021009117210498}
  K_s {"redenen":[],"status":"bruikbaar","waarde":58.71947840862140269502589894988404} · bindend M(q)
  Impliciet LT-rendement {"redenen":[],"status":"bruikbaar","waarde":0.09633234570146849884852155706527251} · indexvergelijking {"indexrendement":{"bron":"AEX EUR, Gordon op 20 november: geprojecteerde dividendpunten 1.091,94 \u00d7 2,00% \u00d7 1,025 op slot 1.066,15, plus 2,5% aangenomen groei. Euronext AEX slot en BlackRock iShares IAEX 12-maands distributierendement op 19 november als dividendproxy. https://live.euronext.com/en/markets/amsterdam/indices/list en https://www.ishares.com/uk/professionals/en/products/251712/ishares-aex-ucits-etf","peildatum":{"dag":20,"jaar":2026,"maand":11},"waarde":0.0459958917600712845284434648},"redenen":["AEX-rendement op verwachte fondsuitkeringen als proxy voor indexdividenden; Ahold-rendement op uitkeerbare FCFE-capaciteit."],"status":"beperkt vergelijkbaar","verschil":null}
Multiples boekjaar 2020 {"koers":null,"multiples":{"ev_ebitda":{"redenen":["slotkoers ontbreekt"],"status":"onbeschikbaar","waarde":null},"kw":{"redenen":["slotkoers ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2021 {"koers":{"bron":"eodhd","handelsdatum":"2021-12-31","levering":"76f53528-4108-486e-b038-2d13fb736b68","slotkoers":30.135,"vindplaats":"2021-12-31.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.738474790580053737948474790580054},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2022 {"koers":{"bron":"eodhd","handelsdatum":"2022-12-30","levering":"76f53528-4108-486e-b038-2d13fb736b68","slotkoers":26.84,"vindplaats":"2022-12-30.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":5.541135953339813914734064713234273},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2023 {"koers":{"bron":"eodhd","handelsdatum":"2023-12-29","levering":"76f53528-4108-486e-b038-2d13fb736b68","slotkoers":26.015,"vindplaats":"2023-12-29.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.141159328476401647133354450427621},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2024 {"koers":{"bron":"eodhd","handelsdatum":"2024-12-27","levering":"76f53528-4108-486e-b038-2d13fb736b68","slotkoers":31.38,"vindplaats":"2024-12-27.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.819642286809326093899712551900351},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Multiples boekjaar 2025 {"koers":{"bron":"eodhd","handelsdatum":"2025-12-24","levering":"76f53528-4108-486e-b038-2d13fb736b68","slotkoers":34.57,"vindplaats":"2025-12-24.close"},"multiples":{"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.361252805836139169472502805836139},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}}
Bandbreedte K/W {"jaren":[],"reden":"Geen boekjaar met een berekenbare multiple."}
Bandbreedte EV/EBITDA {"hoog":6.819642286809326093899712551900351,"jaren":["2021","2022","2023","2024","2025"],"laag":5.541135953339813914734064713234273}
Multiples bij P0 op boekjaar 2025 {"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":6.362505611672278338945005611672278},"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],"status":"onbeschikbaar","waarde":null}}
Multiples van P[H] in de basis (kortlopende beleggingen en minderheidsbelangen op snapshotwaarde van boekjaar 2025, modelnettowinst per aandeel als underlying) {"ev_ebitda":{"redenen":[],"status":"bruikbaar","waarde":7.817631532886181202863341583042897},"kw":{"redenen":[],"status":"bruikbaar","waarde":19.43911311260916051230452140781197}}
Ouderrun c2201c52-7d10-4a46-9b33-94d90be86cc9
Gewijzigde opgeloste invoer
  scenarios[basis].jaren[1].ebitmarge · oud {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), IFRS Operating income, Outlook en Subsequent events; Ahold Jaarverslag 2025 en Q4 2025 Summary Report, IFRS bedrijfsresultaat. Eigen margepad basis, jaar 1.","waarde":0.038} · nieuw {"reden":"Ahold Q3 2026 Interim Report, Outlook en Subsequent events: toets vier jaar aanhoudende prijsinvesteringen en cybernasleep.","waarde":0.034}
  scenarios[basis].jaren[2].ebitmarge · oud {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), IFRS Operating income, Outlook en Subsequent events; Ahold Jaarverslag 2025 en Q4 2025 Summary Report, IFRS bedrijfsresultaat. Eigen margepad basis, jaar 2.","waarde":0.039} · nieuw {"reden":"Ahold Q3 2026 Interim Report, Outlook en Subsequent events: toets vier jaar aanhoudende prijsinvesteringen en cybernasleep.","waarde":0.034}
  scenarios[basis].jaren[3].ebitmarge · oud {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), IFRS Operating income, Outlook en Subsequent events; Ahold Jaarverslag 2025 en Q4 2025 Summary Report, IFRS bedrijfsresultaat. Eigen margepad basis, jaar 3.","waarde":0.04} · nieuw {"reden":"Ahold Q3 2026 Interim Report, Outlook en Subsequent events: toets vier jaar aanhoudende prijsinvesteringen en cybernasleep.","waarde":0.034}
  scenarios[basis].jaren[4].ebitmarge · oud {"reden":"Ahold Q3 2026 Interim Report (4 november 2026), IFRS Operating income, Outlook en Subsequent events; Ahold Jaarverslag 2025 en Q4 2025 Summary Report, IFRS bedrijfsresultaat. Eigen margepad basis, jaar 4.","waarde":0.04} · nieuw {"reden":"Ahold Q3 2026 Interim Report, Outlook en Subsequent events: toets vier jaar aanhoudende prijsinvesteringen en cybernasleep.","waarde":0.034}
Effect van de variant
  Gewogen IRR {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":0.167585243836194317675014858123875},"oud":{"redenen":[],"status":"bruikbaar","waarde":0.210454702693320442522259811837874},"verschil":-0.04286945885712612484724495371}
  Gewogen koopgrens K(q) {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":40.91886247918246247483910170396048},"oud":{"redenen":[],"status":"bruikbaar","waarde":45.30805415385614727452726271889679},"verschil":-4.389191674673684799688161015}
  negatief V0 {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":23.62740941699394702925293196625832},"oud":{"redenen":[],"status":"bruikbaar","waarde":23.62740941699394702925293196625832},"verschil":0}
  negatief P[H] {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":24.27447816146222060104996104295454},"oud":{"redenen":[],"status":"bruikbaar","waarde":24.27447816146222060104996104295454},"verschil":0}
  bescheiden tegenvaller V0 {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":44.53157216724417391215228150201709},"oud":{"redenen":[],"status":"bruikbaar","waarde":44.53157216724417391215228150201709},"verschil":0}
  bescheiden tegenvaller P[H] {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":45.84218034225990258541844810755979},"oud":{"redenen":[],"status":"bruikbaar","waarde":45.84218034225990258541844810755979},"verschil":0}
  basis V0 {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":44.38752303620698925419478874819521},"oud":{"redenen":[],"status":"bruikbaar","waarde":54.16755417094478921038478643605973},"verschil":-9.780031134737799956189997688}
  basis P[H] {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":45.61173291402083105641336428054502},"oud":{"redenen":[],"status":"bruikbaar","waarde":55.91913249719939906242274946984235},"verschil":-10.30739958317856800600938519}
  positief V0 {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":65.31758767804767714775993433914405},"oud":{"redenen":[],"status":"bruikbaar","waarde":65.31758767804767714775993433914405},"verschil":0}
  positief P[H] {"nieuw":{"redenen":[],"status":"bruikbaar","waarde":68.01796050153296723679570305734674},"oud":{"redenen":[],"status":"bruikbaar","waarde":68.01796050153296723679570305734674},"verschil":0}
```

</details>
