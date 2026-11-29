# Catalogusdefinities vragen het model naar de Ahold-definitie

**Status:** open
**Vastgelegd:** 29 november 2026 (beoordeling van de generieke werking van kasbrug-kruistoets)
**Herkomst:** code-inspectie op `141808d`; geen run of data.
**Git-basis bij onderzoek:** `141808d`
**Spec:** [Documentcijfers](../../features/.archive/documentcijfers/spec.md)

## Symptoom

Bij elk aandeel vraagt de figure-run het model naar ‘Underlying bedrijfsresultaat (Ahold-definitie)’ en naar
guidance met ‘Ahold-definitie’. Bij resultaat vóór belasting krijgt het model een regel die alleen voor Ahold
geldt. Voor een andere onderneming is die vraag onjuist of misleidend.

## Oorzaak

`_question_definition` in `backend/src/aimm/evidence/api.py` (regel 1037) geeft de catalogusdefinitie letterlijk
mee in de vraag aan het model. Drie definities in `backend/src/aimm/evidence/catalog.py` noemen Ahold:
- `underlying_bedrijfsresultaat` (regel 121);
- `resultaat_voor_belasting` (regel 161);
- `guidance` (regel 457).

## Gewenst gedrag

- `underlying_bedrijfsresultaat`: ‘Underlying bedrijfsresultaat volgens de definitie van de onderneming’.
- `resultaat_voor_belasting`: ‘Resultaat vóór belasting zoals de onderneming het rapporteert, ook als het aandeel
  in het resultaat van joint ventures en deelnemingen daarbuiten valt’.
- `guidance`: ‘definitie van de onderneming’ in plaats van ‘Ahold-definitie’.
- `CATALOG_VERSION` gaat naar 15, volgens de regel in `catalog.py`. Begrippen, bronvolgorde, teken en eenheid
  blijven gelijk. Geen migratie.
- Geen definitie in de catalogus noemt nog een onderneming.

## Acceptatie

- **Eenheidstest:** geen catalogusdefinitie bevat ‘Ahold’, en `_question_definition` van de drie begrippen geeft
  de nieuwe tekst.
- `sh scripts/check.sh` slaagt.

Erwin hoeft niets te openen: de wijziging zit alleen in de vraag aan het model, en de servercontroles leveren het
bewijs.
