# Proefset: een steekproef in de lusacceptatie, de volle set op verzoek

**Status:** vervallen op 14 december 2026. Sinds run 549 voert de proefagent de expliciete selectie met `--alleen` uit. Run 550 toetste daarmee de negen gevraagde aandelen. De vaste steekproef van vijf is niet ingevoerd.

## Oorspronkelijk voorstel

**Doel:** een lusacceptatie toetst standaard vijf vaste aandelen en kost dan een derde van nu. De volle set van zeventien
aandelen draait alleen als Erwin erom vraagt, als meting na een fixronde.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
Hergebruik `scripts/proefset.tsv`, de optie `--alleen` en `scripts/verify-proefset-live.sh`. Geen productcode.
**Vastgelegd:** 13 december 2026. De proefset draaide vandaag vier keer in lusacceptaties; elke keer laat Claude voor
zeventien aandelen documenten lezen en een eerste analyse opstellen.

## Symptoom

`sh scripts/verify-proefset-live.sh --acceptatie` draait altijd alle zeventien aandelen. Een lusacceptatie kost zo
ongeveer 45 minuten en zeventien analyses, ook als de opdracht één oorzaak repareert.

## Oorzaak

Het script kent geen kleinere standaardset voor de acceptatie. Met `--alleen` kan de proefagent
wel een expliciete selectie uitvoeren.

## Gewenst gedrag

1. **Steekproef als kolom.** `scripts/proefset.tsv` krijgt de kolom `steekproef` (`ja` of leeg). Ja voor vijf
   aandelen: Ahold (AD.AS, ESEF, EUR), Novo Nordisk (NOVO-B.CO, DKK, ESEF-fouten,
   hoofdnotering), Diageo (DGE.LSE, USD in GBX, halfjaar, accijns), Lululemon (LULU.US, SEC, gebroken boekjaar) en
   NN Group (NN.AS, buiten de modelvorm).
2. **De acceptatie draait de steekproef.** Met `--acceptatie` en zonder `--alleen` draait het script alleen de
   aandelen met `steekproef` ja. Zonder `--acceptatie` draait het de volle set, zoals nu. `--alleen` gaat altijd voor.
   Het verslag noemt bovenaan "steekproef (5 van 17)" of "volle set".
3. **Wat Erwin daarna ziet:** de volle set draait hij met
   `sh scripts/verify-proefset-live.sh` vanuit de hoofdmap of laat hij een agent draaien.

## Acceptatie

- `sh scripts/check.sh` slaagt.
- Een droge test zonder netwerk (bestaande testvorm in `scripts/`, of de keuzefunctie van `proefset-proef.py`): met
  `--acceptatie` kiest het script precies de vijf codes met `steekproef` ja; zonder `--acceptatie` alle zeventien;
  met `--alleen AD.AS` alleen AD.AS.
- Geen live-proef: de keuze is deterministisch.

## Beschermde invarianten

- De volle set zonder `--acceptatie` verandert niet.
- dekking.md houdt dezelfde opbouw.

## Buiten deze opdracht

- Een steekproef per opdracht (aandelen afgeleid uit de opdracht).
- De taakverdeling tussen hook en [proefagent](../proef-door-de-proefagent/report.md).
