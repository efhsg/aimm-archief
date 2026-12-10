# Marktwaarde met URL

**Vervallen op 10 december 2026 (besluit Erwin).** De automatische route voor marktgegevens werkt sinds de fixes van 8 december, en een URL zonder vindplaats maakt een marktwaarde minder herleidbaar. Heropenen alleen als het aanvullen opnieuw mislukt.

**Doel** — Een marktwaarde (rente, ERP, bèta, belastingtarief) mag rusten op een URL met publicatiedatum en reden.
Een uitgelezen document met vindplaats is welkom, maar geen eis.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
De bestaande route van [05-marktgegevens-aanvullen](../05-marktgegevens-aanvullen/spec.md) blijft de
standaard; dit maakt alleen haar eis lichter.

**Besluit D3 (open, Erwin)** — Volstaat een URL met reden? Zonder dat besluit vervalt deze spec. Sinds 05 haalt AIMM
de bron zelf op, dus de eis kost minder dan bij de inventaris.

**Aanleiding.** `manual_observations.document_id` en `position` zijn NOT NULL. De automatische route haalt de URL op als
document, wacht op de extractie en zoekt de passage met het brongetal (`market_source_passage`, `api.py:2070`). Faalt
ophalen of uitlezen, dan komt er geen waarde. De handmatige route (`aimm waarneming vastleggen`) eist een eigen
document met extractie en positie (`_record_market`, `api.py:1935`).

## Resultaat

1. **Waarneming zonder document.** Een marktwaarneming heeft óf document en positie, óf URL; `document_id` en
   `position` worden nullable voor marktbegrippen (nieuwe migratie, alleen vooruit). De reden bevat brongetal en
   context, zoals nu.
2. **Automatische route.** Lukt ophalen en de passage, dan blijft alles zoals nu. Lukt dat niet, dan legt AIMM de
   waarde vast met URL en reden en de melding "bron niet uitgelezen".
3. **Handmatige route.** `aimm waarneming vastleggen` accepteert `--url` in plaats van document en positie.
4. **Weergave.** Het dossier en het rapport tonen bij zo'n waarde de URL als bron.

Een ontbrekend marktbegrip na het aanvullen blijft een mislukte opdracht: zonder die waarde kan de analyse niet rekenen.

## Buiten deze opdracht

Ondernemingsbegrippen, valutaregels ([11](../11-valuta-als-gegeven/spec.md)) en de zoekbeurt zelf.

## Meetbare acceptatie

- Unit-test: een marktwaarneming met URL en zonder document komt in het snapshot; een opgehaalde bron zonder passage
  met het brongetal geeft een waarneming met URL en melding. Netto geen extra testmethode.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beoordeelbare acceptatie

Bij elke marktwaarde ziet Erwin waar ze vandaan komt: passage of URL met reden.

## Beschermde invarianten

- Bestaande marktwaarnemingen met document en positie veranderen niet.
- De publicatiedatum ligt op of vóór de peildatum.

## Acceptatietest eigenaar

Erwin legt via de CLI voor Ahold een rentewaarde vast met alleen een URL en ziet haar in het volgende snapshot.
