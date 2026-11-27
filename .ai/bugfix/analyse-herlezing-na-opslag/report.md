# Analyse toont na opslag een verkeerde ouder, knop of snapshot als een herlezing mislukt

**Status:** open
**Vastgelegd:** 27 november 2026 (besluit Erwin bij Loop #218: vervolgbugfix, geen extra herstelronde)
**Herkomst:** Loop #218 (nieuwe-analyse), Review R8-F1 en R8-F2 (hoog) en R4-F2 (middel), open bij release
**Git-basis bij onderzoek:** `bd13d0d` (na merge `65304fb` van Loop #218)
**Spec:** [nieuwe-analyse](../../features/.archive/nieuwe-analyse/spec.md), Resultaat 1 en 3. Resultaat 3 noemt het
gedrag bij HTTP 503 op de herlezing na opslag vervolgwerk; deze opdracht is dat vervolgwerk.

## Symptoom

Alle drie gevallen zitten in `frontend/src/components/security-analyses.tsx` en treden alleen op rond een opslag.

1. **Ouderkeuze na 503 (R8-F1).** Nr. 6 wordt gemaakt (HTTP 201) en opent. De herlezing van de analyselijst geeft
   HTTP 503, dus de lijst begint nog met nr. 5. Het opnieuw geopende paneel toont nr. 5 bij ‘Aannames van’, maar
   ‘Analyse maken’ verstuurt zonder wijziging de ID van nr. 6. Wat Erwin ziet, is niet wat er wordt opgeslagen.
2. **Primaire knop na 503 (R8-F2).** De geladen snapshotlijst bevat 27 november. Erwin maakt een v5-variant op
   25 november en alleen de herlezing van de snapshots geeft HTTP 503. De melding over 27 november verdwijnt en
   **Rapport maken** wordt primair, terwijl er een later toegelaten snapshot is.
3. **Snapshotkeuze tijdens ‘Bezig…’ (R4-F2).** Erwin klikt op ‘Analyse maken’ met het standaard gekozen snapshot van
   21 november. Een lijstverversing tijdens de lopende POST laat de uitgeschakelde keuzelijst naar 24 november springen,
   terwijl de POST 21 november gebruikt.

## Oorzaak

- Geval 1: de opties van ‘Aannames van’ komen uit `runs` (de laatst gelezen analyselijst). De begintoestand `parent`
  is de geopende run. Ontbreekt die run in de oude lijst, dan toont de `select` de eerste optie terwijl `parent` de
  nieuwe ID houdt.
- Geval 2: na een bevestigde nieuwe analyse (HTTP 201) telt `additions` op. `newer` geldt alleen als `compared` gelijk
  is aan `additions`, en `compared` volgt alleen een geslaagde snapshotlezing. Mislukt die, dan is `newer` leeg.
- Geval 3: zonder eigen keuze volgt het paneel `snapshots[0]`. De keuze wordt bij verzenden niet vastgezet.

## Gewenst gedrag

- Het paneel toont bij ‘Aannames van’ altijd de ouder die ‘Analyse maken’ verstuurt. Een door het POST-antwoord
  bevestigde analyse is een geldige ouderoptie, ook als de analyselijst niet is herlezen.
- Na een bevestigde nieuwe analyse blijven primaire knop en snapshotmelding kloppen als de snapshotlezing mislukt.
  De vergelijking met het snapshot van die nieuwe analyse komt van de server, niet uit een berekening op het scherm.
- Tijdens een lopende aanvraag toont de uitgeschakelde snapshotkeuze het verzonden snapshot.
- Mislukt een herlezing, dan blijft de melding ‘… niet opnieuw gelezen’ met **Opnieuw proberen** zoals nu.

## Acceptatie

1. Een browserproef met onderschepte HTTP 503 op de herlezing dekt de drie gevallen hierboven, met de data uit het
   symptoom. Per geval: ouder in beeld gelijk aan verzonden `ouder_id`; ‘Nieuwe analyse’ primair met de melding
   over 27 november; keuzelijst op 21 november tot de POST is afgerond.
2. Zonder fout blijft het gedrag zoals nu: ‘Rapport maken’ primair zonder later snapshot, en de nieuwste lijst na
   een geslaagde herlezing.
3. `sh scripts/check.sh` slaagt.

## Buiten deze opdracht

Gelijktijdige opslag in twee tabbladen buiten deze drie gevallen, en de foutafhandeling van andere lijsten.
