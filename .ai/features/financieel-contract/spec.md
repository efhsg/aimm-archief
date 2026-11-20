# Financieel contract en methodeset voor Ahold (opdracht 5)

**Doel:** vóór de eerste financiële code staat er één geldig, geversioneerd financieel contract
en een kleine methodeset voor Ahold. De rekenkern van opdracht 6 bouwt daar direct op, zonder
vervallen regels uit bijlage A.
**Vereiste kwaliteit:** elke definitie, formule en tolerantie is herleidbaar tot een benoemde
bron met vindplaats. Elk controlevoorbeeld heeft een uitkomst die onafhankelijk is berekend,
dus niet door code die later in AIMM komt. Wat niet geharmoniseerd is, heet open, niet geldig.
**Aanleiding:** [MVP bijlage A](../../../project/aimm_mvp.md#bijlage-a--financieel-reken--en-besliscontract)
is sinds MVP 1.9 historisch (contractversie 1.0, `$aandeel` 2.5.21). Daarna kwamen het
[methodebesluit](../../../project/aimm_mvp.md#eén-financieel-contract) (29 oktober), het
[herontwerp kwaliteit en prijs](../../../project/price_quality_analysis/herontwerp_kwaliteit_prijs.md)
en de [specificatie kwaliteit en prijs](../../../project/price_quality_analysis/aimm_kwaliteit_prijs_specificatie.md)
(2 november). Die laatste neemt het rekenwerk van skill 3.57.2 over, maar niet de beslisregels.
Het Ahold-snapshot bestaat sinds 20 november.
**Sluit:** F3.1 deels; de inhoudelijke beoordeling blijft open tot de beoordelaar klaar is.
**Cyclus:** alleen Markdown. Een agentsessie werkt direct op `main`; review door een andere
sessie (`/review-changes`). Geen lus van PromptManager.

## Resultaat

1. **Bronset vastleggen.** Bijlage A noemt de bronset met versie en datum: het herontwerp, de
   specificatie, en skill `aandeel` 3.57.2 (`/opt/dev/aim/naslag/aandeel-3.57.2-export.zip`,
   sha256 `ccf7b8161904d039…`; [referenties](../../../project/price_quality_analysis/skill/LEESMIJ.md)).
   Is er een nieuwere skill, dan vraagt de agent die op bij Erwin en neemt hij hem niet stilzwijgend op.
2. **Bijlage A wordt contractversie 2.0.** Bijlage A wordt herschreven tot het geldige contract.
   Bovenaan staat één tabel met per oud onderdeel (A.1–A.14 en de tabel in hoofdstuk 4) of het
   behouden, gewijzigd of vervallen is, met reden en bron. Wat het herontwerp anders regelt,
   vervalt in A (bijvoorbeeld de koopzones van A.10). Kwaliteits- en prijsoordelen blijven bij het
   herontwerp; het contract bevat het rekenwerk en de invoer die de rekenkern nodig heeft.
3. **Methodeset in `project/methoden/`.** Er komt één bestand per methode die Ahold nodig heeft,
   en niet meer: jaarbrug (winst, kas, schuld en aandelen), liquiditeit en waarde (economische
   waarde, verkoopwaarde op H, persoonlijke koopgrens). Elk bestand heeft de zes onderdelen uit
   [kennisborging](../../../project/aimm_kennisborging.md#kleine-versieerbare-methodeset).
4. **Controlevoorbeelden.** Per methode één klein fictief voorbeeld en één grens- of faalgeval,
   met invoer, verwachte uitkomst, eenheid en tolerantie. De verwachte uitkomst komt uit een
   handberekening (rekenstappen in het bestand) of uit een externe referentie met vindplaats.
5. **Gegevenslijst bevestigen.** Één tabel koppelt elke invoer van de methodeset aan een begrip in
   catalogusversie 13, met V of O, of noemt de invoer een aanname van de analist. Een verschil
   met de catalogus wordt een taak in de [todo](../../../project/aimm_todo.md), geen
   cataloguswijziging in deze opdracht.
6. **Beoordelingspakket.** Één pagina voor de beoordelaar: wat beoordeeld wordt (methodeset en
   Ahold-snapshot), de vragen en waar de bevindingen komen. Erwin regelt de beoordelaar.

## Buiten deze opdracht

Code, catalogus- of schemawijzigingen, profielen, de kwaliteitsdiensten van de specificatie en
de proefset.

## Meetbare acceptatie

1. Bijlage A heeft contractversie 2.0, de bronset met hash, en de tabel oud → nieuw dekt elk
   oud onderdeel.
2. Het woord "historisch" of "nog te harmoniseren" staat niet meer boven een geldig onderdeel.
3. Elk methodebestand heeft alle zes onderdelen uit kennisborging.
4. Elk controlevoorbeeld heeft invoer, uitkomst, eenheid, tolerantie en herkomst van de uitkomst.
5. Elke invoer van de methodeset staat in de gegevenslijst; elk V-begrip van catalogus 13 is
   gebruikt door een methode of genoemd als verschil.
6. Alle relatieve links in de gewijzigde bestanden wijzen naar een bestaand bestand en anker.

## Beoordeelbare acceptatie

- Een analist kan elk voorbeeld met pen en rekenmachine narekenen.
- Geen formule leunt alleen op de skill; elke formule heeft een vakbron of een gemotiveerde keuze.

## Beschermde invarianten

- Geen code, catalogus of migratie wijzigt.
- Vervallen regels verdwijnen niet stilzwijgend: de tabel oud → nieuw noemt ze.
- De gebruikersnorm blijft uit het beslisprofiel komen (10% voor Erwin); de rekenkern kiest geen
  standaardwaarden.

## Acceptatietest eigenaar

1. Erwin leest de tabel oud → nieuw en rekent één voorbeeld na met de stappen in het bestand.
   Verwacht: dezelfde uitkomst binnen de tolerantie.
2. Erwin geeft het beoordelingspakket aan de beoordelaar. F3.1 blijft open tot de bevindingen
   zijn verwerkt.
