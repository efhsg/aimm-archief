# Uitvoering aanbevelingsopdracht

De bouw voegt een achtergrondopdracht per analyserun toe. Alleen de laatst gestarte
opdracht kan haar advies bewaren. De bestaande opslagroute controleert nieuwe
CLI- en providerinvoer; oude aanbevelingen blijven leesbaar.

| Eis | Wijziging en bewijs |
|---|---|
| 1 — Start en eigenaar | POST na een nieuwe 201 en handmatige POST met 202; Application bewaart status, reden en providergegevens. De laatste opdracht wordt in dezelfde transactie als het advies vergrendeld. `test_ingehaald_tijdens_beurt_schrijft_geen_advies` en de API-integratie toetsen dit. |
| 2 — Actualiteit op P | De worker leest de snapshotpeildatum, gebruikt de bestaande zoekrun en extraheert nieuwe documenten vóór de tweede actualiteitstoets. Blijvende veroudering schrijft alleen de foutstatus. `test_veroudering_zoekt_en_toetst_opnieuw` en `test_mislukt_met_reden_en_zonder_advies` toetsen succes en falen. |
| 3 — Invoer | De beurt krijgt opgeslagen modelwaarden en passages met ID, positie en revisie; alleen verwachte perioden, nieuwste eerst, maximaal 300.000 tekens. De prompt- en passagelimiettests toetsen dit. |
| 4–5 — Advies en geldigheid | Vier onderbouwingskoppen, volgdatum/drempel, volledige aannames met citaten, nieuwste periode, afwijking en q-toets worden gecontroleerd vóór opslag. De auteur van de providerbeurt komt van AIMM. Normaal- en faalgevallen staan in `test_aanbevelingsopdracht.py`. De integratie vergelijkt citaattekst, vindplaats en revisie en toetst ook het CLI-transport. |
| 6 — Analyse | De advieskaart biedt opstellen/herhalen, leest voortgang en toont starttijd of foutreden. Gestructureerde aannames en oude tekstaannames worden beide weergegeven. API-typen zijn gegenereerd. |
| 7 — Rapport | Het rapportpad blijft het nieuwste opgeslagen onderbouwde advies lezen. De integratie bewijst dezelfde PDF en hetzelfde advies na een mislukte herpoging. Historische R2-proefadviezen worden vooraf gevuld; de bestaande bronweigeringen blijven getoetst. |

Betrokken bestanden: Application (opdrachtcontract, opslagadapter, invoer, prompt,
validatie, uitvoering, bootstrap, HTTP/CLI en Analyse), migratie 0030, Equity
Intelligence-contracten/opslag, Evidence-passages en provideradapters,
Analysecomponent/API-client en gegenereerde typen, gerichte tests en ketenproeven.
`ARCHITECTURE.md` beschrijft de nieuwe eigenaar en transactiegrenzen.

## Uitvoeringsbewijs

- `uv run --locked pytest tests/test_aanbevelingsopdracht.py -q`: 30 geslaagd,
  `artifacts/aanbeveling-gericht.log`.
- Gerichte PostgreSQL-proeven (opdracht, R2-citaten, nieuwe analyse en rapport):
  8 geslaagd, `artifacts/aanbeveling-integratie.log`.
- Laag 1 en de live ketenproef worden na de laatste bronwijziging uitgevoerd;
  hun definitieve uitkomst wordt hier bijgewerkt.

## Open

De echte Ahold-beurt, PDF-tekstcontrole en de geselecteerde ketenstappen moeten nog
worden uitgevoerd op de vastgelegde bronversie. De spec is niet gewijzigd.
