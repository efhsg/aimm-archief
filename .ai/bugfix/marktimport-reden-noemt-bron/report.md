# Marktimport noemt bij een bronfout de URL en de fout

**Status:** open
**Doel:** mislukt het ophalen van een voorgestelde marktbron, dan zegt de reden welke URL en welke fout. Nu zegt ze
alleen het type fout, zodat niemand kan zien waarom een aandeel geen marktgegevens krijgt; zonder marktgegevens is er
geen prijsoordeel. Dat geldt voor elke valuta en elk marktbegrip.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes). Alleen de foutafhandeling in `_vastleggen`
(`backend/src/aimm/application/marktgegevens.py`) verandert; de foutmeldingen van `evidence/adapters/web.py` en
`InvalidDocumentError` bestaan al en bevatten geen pagina-inhoud. Geen nieuw scherm. Specreview 293 review_1
en runs 354 en 356 (rondjes op query en serverkop) verwerkt.
**Vastgelegd:** 8 december 2026, uit de [tweede breedteproef](../../../project/evaluaties/breedteproef-2.md),
bevinding 1 (besluit Erwin: "Bugfix importreden").

## Symptoom

De marktimport van Novo Nordisk (rekenvaluta DKK) mislukte twee keer met "Risicovrije rente: Bronfout bij ophalen
(WebSourceUnavailableError); Aandelenrisicopremie: Bronfout bij ophalen (WebSourceUnavailableError)". Welke URL Codex
voorstelde en of het een tijdlimiet, een TLS-fout, een verbroken verbinding of te veel omleidingen was, staat nergens.

## Oorzaak

`_vastleggen` vangt elke fout van `use_cases.add_document_from_url` en maakt er
`ValueError(f"Bronfout bij ophalen ({type(error).__name__})")` van. URL en foutmelding vallen weg. De afgewezen
voorstellen bestaan alleen in het geheugen van de importtaak.

## Gewenst gedrag

1. Bij een fout van het ophalen wordt de weigering "Bronfout bij ophalen van <bron_url>: <foutmelding>", met de
   bestaande melding van de fout (bijvoorbeeld "tijdlimiet van 30 seconden overschreden"). Alleen
   `WebSourceUnavailableError` toont haar melding: die gaat over het netwerk (tijdlimiet, verbinding, TLS, host,
   omleidingen, HTTP-status) en bevat geen tekst van de server. Elke andere fout houdt alleen haar type. De reden toont
   van de URL alleen schema, host en pad, zonder query en fragment (die kunnen een geheim bevatten); URL en melding
   zijn elk begrensd tot 200 tekens.
2. De weigering gaat zoals nu naar de reden van de taak en naar het volgende verzoek aan het model, zodat ook het model
   ziet waarom zijn bron faalde.
3. **Wat Erwin daarna ziet:** onder **Bedrijfsdata** noemt de mislukte marktimport, per begrip dat op een bronfout
   strandde, de URL en de fout.

## Acceptatie

- In `backend/tests/test_marktgegevens.py` laat het bestaande geval `bron` van de geparametriseerde weigeringstest de
  bron falen met een `WebSourceUnavailableError` en controleert de reden op URL zonder query en op de melding; geen
  nieuw geval.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Welke bron AIMM ophaalt en wanneer een marktwaarde telt, verandert niet.
- Geen pagina-inhoud, query of fragment in de reden. Een geheim in het pad van een URL valt buiten deze opdracht.

## Buiten deze opdracht

- Waarom de bron van Novo faalde en wat daarvoor nodig is; dat toont de volgende marktimport van Novo met deze reden.
- Een bronvoorbeeld voor andere valuta dan EUR.
- De URL bij een bron die wel is opgehaald maar daarna geweigerd (extractie, passage of waarde); het model ziet die URL
  al via het vorige voorstel.

## Reparatie

`_vastleggen` bewaarde bij een ophaalfout alleen het fouttype. De weigering vermeldt nu het schema, de host en
het pad van de voorgestelde bron. Alleen bij `WebSourceUnavailableError` staat de bestaande foutmelding erbij.
Bij andere fouten staat het fouttype erbij. Als het voorstel geen schema en host oplevert, blijft het bij het
fouttype. De getoonde URL en foutmelding zijn elk begrensd tot 200 tekens.

Het bestaande testgeval `bron` geeft de bron-URL een query en fragment en laat het ophalen mislukken met
`WebSourceUnavailableError`. Per begrip controleert het testgeval de opgeschoonde URL en de tijdlimietmelding
in de taakreden en de weigering in het volgende modelverzoek.
