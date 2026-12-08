# Marktgegevens buiten EUR

**Status:** open
**Doel:** een aandeel met een andere rekenvaluta dan EUR of USD krijgt marktgegevens, zodat de eerste analyse een
prijsoordeel geeft. Nu weigert die voor Novo Nordisk (DKK): "Marktgegevens ontbreken: Risicovrije rente,
Aandelenrisicopremie, Impliciet indexrendement". Dat geldt voor elke valuta, niet alleen DKK.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI (besluit Erwin). Bestaande
mechanismen: `_bronvoorbeeld`, `vraag` en `DEFINITIES` in `backend/src/aimm/application/marktgegevens.py`, de
marktinvoer in `backend/src/aimm/analytics/marktinvoer.py` en `MARKET_CONCEPTS`. Geen nieuwe bron in code, geen
nieuwe module, geen nieuw scherm. Specreview 293 review_1 verwerkt.
**Vastgelegd:** 8 december 2026, na de proef met Novo Nordisk (besluit Erwin: "Bugfix zo schrijven").

## Symptoom

De marktimport van Novo vulde belastingtarief (0,22) en sectorbèta (0,96), maar niet de drie begrippen per valuta.
Codex stelde voor risicovrije rente en aandelenrisicopremie een PwC-studie over de Finse markt voor
(`https://www.pwc.fi/fi/tiedostot/equity-market-risk-premium-on-the-finnish-stock-market-2026-10.pdf`): HTTP 403 van
de CDN (Akamai), ook met `AIMM_CONTACT`, en bovendien een EUR-markt. Voor het impliciete indexrendement leverde
Codex niets.

## Oorzaak

1. `_bronvoorbeeld` geeft alleen bij EUR een voorbeeld (ValueTrust); bij elke andere valuta zoekt Codex zonder
   houvast.
2. De vraag zegt niet dat een host die met 403 of 401 weigert AIMM blokkeert, en niet dat markt en index van de bron
   bij de gevraagde valuta moeten horen.
3. Het impliciete indexrendement is een eigen zoekbegrip, terwijl het volgens de gangbare definitie (Damodaran,
   `histimpl.html`: impliciete premie = impliciet rendement − staatsobligatierente) volgt uit risicovrije rente en
   aandelenrisicopremie.

## Gewenst gedrag

1. **Impliciet indexrendement afgeleid.** `impliciet_indexrendement` gaat uit `MARKET_CONCEPTS`: de marktimport zoekt
   het niet meer, het telt niet meer als ontbrekend en een nieuw snapshot selecteert het niet meer. De marktinvoer
   gebruikt een waarde alleen als een bestaand snapshot haar al bevat (herhaalbaarheid); anders leidt ze het af als
   risicovrije rente + aandelenrisicopremie uit hetzelfde snapshot, met als reden "verwacht marktrendement =
   risicovrije rente + impliciete aandelenrisicopremie", beide bronnen en de laatste van hun twee peildata. De
   zoekvraag en de definitie van het indexrendement in `marktgegevens.py` (ValueTrust-zoekvraag en `DEFINITIES`)
   gaan weg, en de rij van het begrip in MVP A.8 noemt de afleiding.
2. **Impliciete aandelenrisicopremie.** `DEFINITIES["erp"]` eist een impliciete premie op dezelfde basis als de
   risicovrije rente, geen historische of enquêtepremie; alleen dan is rf + ERP het impliciete marktrendement.
3. **Bronvoorbeeld voor elke valuta behalve EUR (ook USD).** `_bronvoorbeeld` noemt voor de aandelenrisicopremie
   Damodarans landentabel `https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/ctryprem.html` (kolom Equity
   Risk Premium, rij van het land van de valuta) en voor de risicovrije rente het rendement van de 10-jaars
   staatsobligatie in die valuta bij de centrale bank of het statistiekbureau van het land. EUR houdt ValueTrust.
4. **Twee zinnen in de vraag:** een weigering met HTTP 403 of 401 betekent dat de host AIMM blokkeert, kies dan een
   andere host; markt en index van de bron horen bij de gevraagde valuta.
5. **Wat Erwin daarna ziet:** de marktimport vraagt vier begrippen in plaats van vijf; bij een aandeel buiten EUR kan
   ze risicovrije rente en aandelenrisicopremie vullen, en de analyse toont het indexrendement met de reden
   "verwacht marktrendement = risicovrije rente + impliciete aandelenrisicopremie".

## Acceptatie

- Eén rekenkerntest: zonder indexrendement in het snapshot geeft de marktinvoer rf + ERP met die reden; met een
  opgeslagen waarde blijft die staan.
- Bestaande tests in `backend/tests/test_marktgegevens.py` tonen dat de import het begrip niet meer vraagt (de
  importtest telt vier begrippen) en dat het in de weigering niet meer als ontbrekend staat; geen nieuwe test.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- EUR houdt zijn bronvoorbeeld (ValueTrust).
- Bestaande snapshots en analyses geven dezelfde uitkomst bij herhalen.
- Belastingtarief en sectorbèta veranderen niet.

## Buiten deze opdracht

- Een vaste rentebron per valuta in code (bijvoorbeeld ECB of OECD).
- Een aparte bron voor het impliciete indexrendement.
- De marktimport van Novo Nordisk na de release: die draait Claude Code daarna los, als waarneming; een bron die Codex
  kiest, kan alsnog weigeren.

## Reparatie

- De gedeelde marktbegrippenlijst maakte het impliciete indexrendement een aparte zoekopdracht en een
  vereiste snapshotwaarde. Buiten EUR miste de zoekvraag bronvoorbeelden voor rente en premie en
  aanwijzingen over geblokkeerde hosts en de vereiste valuta van markt en index.
- Marktimport en nieuwe snapshots gebruiken vier marktbegrippen. Bij de analyse blijft een opgeslagen
  indexrendement gelden. Anders telt de marktinvoer rente en impliciete premie uit hetzelfde snapshot
  op, met de afleidingsreden, beide bronnen en de laatste peildatum. De zoekvraag gebruikt ValueTrust
  voor EUR en de landentabel en 10-jaars staatsobligatie als voorbeelden voor andere valuta. Ze vraagt
  om een impliciete premie op dezelfde basis als de rente en om een andere host na HTTP 403 of 401.
- De toegevoegde rekenkerntest controleert de som, reden, beide bronnen en peildatum. De bestaande
  rekenkerntest controleert de opgeslagen waarde. De aangepaste importtests controleren vier
  marktbegrippen en de weigering zonder ontbrekend indexrendement.

- Bedrijfsdata vergeleek het aantal beschikbare marktbegrippen nog met vijf. De status en de
  teller gebruiken nu beide vier als totaal. De bestaande browserproef voor Bedrijfsdata
  controleert na de import dat de rij vier van vier begrippen toont en het label ‘ontbreekt’
  weglaat.
- De Ahold-ketenproef verwachtte naast de juiste set sleutels nog vijf waarnemingen. De
  bestaande assert gebruikt nu de grootte van `MARKET_KEYS` en vergelijkt de sleutels met
  die set. Zo geldt precies één waarneming per marktbegrip. De stapteksten noemen vier
  marktbegrippen.
