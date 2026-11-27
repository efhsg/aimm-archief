---
name: review-changes
description: Onafhankelijke review van een AIMM-branch met eindoordeel PASS of FAIL, klaar om door de bouwer vast te leggen
---

# Review Changes

De review wijzigt geen bestanden en draait geen controles.

## Algoritme

1. **Onafhankelijk.** Heeft deze sessie de wijziging zelf gemaakt of hersteld, meld dan
   dat een andere sessie moet reviewen en stop.
2. **Scope.** Zonder argument: `git merge-base main HEAD`..`HEAD`; met `<branch>`: vanaf de
   merge-base met `main`; met `<base>..<sha>`: precies dat. Leg base en eindcommit vast
   als SHA; het oordeel geldt t/m de eindcommit. Lege scope: meld het en stop.
3. **Lezen.** Lees eerst de opdracht, daarna de diff en elk gewijzigd bestand volledig op
   de eindcommit. Zoek aanroepers van gewijzigde functies, contracten, routes en gedeelde
   helpers. Lees de regels die de paden raken: `coding-standards.md` (backend, frontend),
   `testing.md` (tests), `ui.md` (frontend), `security.md` en implementatieplan §3, §5–6
   (Docker, scripts, toegang).
4. **Controleren**, alleen wat de paden raken:
   - Juistheid: een normaal geval en de relevante faalgevallen, opruimen bij falen,
     gelijktijdigheid bij gedeelde toestand.
   - Data en transacties: Data Mapper, transactie-eigenaar, geen externe aanroep in een
     open transactie; migraties herhaalbaar.
   - Grenzen: modulecontracten en HTTP/CLI zonder logica; dynamische SQL in de bron.
   - Toegang en geheimen; geen netwerkfallback naar de leverancier.
   - Tests volgens [Alleen de kern testen](../rules/testing.md#alleen-de-kern-testen);
     een niet-essentiële nieuwe test is een bevinding (laag).
   - Omvang en hergebruik: alleen wat de taak vraagt; een dubbeling is middel.
   Wat `check.sh` al afdwingt meld je niet, tenzij de wijziging die controle omzeilt.
5. **Bewijs.** Bepaal met [testing.md](../rules/testing.md#welke-controles) welk bewijs bij de
   eindstand hoort. Noem ontbrekend bewijs onder Open vóór merge. Een verschil tussen bronnen
   binnen de precisie uit de spec of [workflow.md](../rules/workflow.md#ontwikkelcyclus) is geen bevinding.

## Oordeel

| Ernst | Criterium | Gevolg |
|---|---|---|
| **kritiek** | Dataverlies, stille rekenfout, gedeeltelijke write, lek van geheimen, fout in de toegangsgrens | FAIL |
| **hoog** | Bug in het gevraagde gedrag, ontbrekende foutafhandeling, geschonden modulegrens of transactie-eigenaar | FAIL |
| **middel** | Randgeval buiten Meetbare acceptatie en Beschermde invarianten, onnodige complexiteit, dubbeling, een bestaand gebrek dat het resultaat niet nodig heeft (vervolgwerk), een zwakte in een test- of verify-script terwijl het product klopt | Geen FAIL |
| **laag** | Naamgeving, documentatie, kleine verbetering | Geen FAIL |

Markeer elke bevinding `[ZEKER]` (bevestigd in de bron) of `[TE VERIFIËREN]`; alleen
een zekere bevinding geeft FAIL.

## Uitvoer

```markdown
### Review {branch} ({reviewer: provider/model})

{PASS | FAIL} (t/m `{korte sha}`; scope `{base}..{eind}`).

**Bevindingen**
- [{pad}:{regel}]({pad}:{regel}) — {ernst} — {beschrijving}; herstel: {voorstel} `[ZEKER|TE VERIFIËREN]`

**Open vóór merge**
- {ontbrekend bewijs; wat niet gelezen kon worden}
```

Zwaarste bevinding eerst; laat lege kopjes weg. Eindig zonder keuzeregel.
