# Data-eisen naar gevoeligheid

**Doel** — Bepaal voor een aandeel welke ontbrekende bronwaarde als eerste verificatie verdient. Ahold Delhaize op 20 november 2026 is de eerste proef.

**Vereiste kwaliteit** — Elke prioriteit is herleidbaar tot een verschil in uitkomst, een financieringsbeperking of een concreet gebrek aan bewijs.

## Resultaat

Eén tabel in het evaluatieverslag bij de run, met per invoer of samenhangende groep de huidige waarde, definitie, periode, herkomst, aannemelijk alternatief en besliseffect. Vermeld voor gerangschikte feiten wanneer ze aantoonbaar beschikbaar waren, met vindplaats. Gebruik de zes bullets uit [opdracht 8](../.archive/08-ahold-keten/implementation/report.md#brongegevens-voor-opdracht-10) als inventaris. Vermeld dekking door de [kasbrugtoets](../.archive/kasbrug-kruistoets/spec.md) of het [gevoeligheidsraster](../.archive/gevoeligheidsraster/spec.md). Onderscheid opvraagbare feiten, toekomstige modelkeuzes en onbekende gebeurtenissen. Benoem welk gerealiseerd cijfer de bandbreedte van een modelkeuze kan aanscherpen.

## Buiten deze opdracht

Productbouw, nieuwe bronimports en positioneringsonderzoek.

## Meetbare acceptatie

1. Gebruik de [ongewijzigde Ahold-invoer van rekenversie 8](../../../backend/tests/fixtures/ahold-raster-herkomst.md) als referentie. Leg run-ID, invoerhash, rekenversie, peildatum, koers, driejaarshorizon, persoonlijke rendementseis, verkoopmethode (EV/EBITDA 6,36×) en uitkomsten vast. Verwacht op twee decimalen V0 Basis €54,13, K(q) €33,05 en gewogen horizonrendement 8,22% ([verkoopverslag](../.archive/09-verkoop-omslag/implementation/report.md#regressie-en-varianten-uit-toon)). De modelzone is HOUDEN en liquiditeit is toereikend op de getoetste momenten. Gebruik ongeronde uitvoer voor [A.13](../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles). Leg per variant de gewijzigde velden, oude en nieuwe waarden en vindplaats vast.
2. Koppel elk onderdeel van de inventaris aan een opgeslagen uitkomst, een variant of een gemotiveerde beperking. Gebruik alleen alternatieven die op de peildatum verdedigbaar waren. Sluit bijvoorbeeld de aandelenstand eerst aan op definitie, datum en inkopen; de referentie houdt 881 mln volgens het [besluit over de EODHD-kwartaalstand](../../../project/aimm_canonical_validatie.md#datatypes-en-precisie), het Ahold-aantal is een variant. Behandel de liquide buffer als aanname en onderbouw haar met vervalprofiel en kasbehoefte. Reken een inkoop met zowel de kasuitgave als de verandering in aandelen. Houd bij leases rente, aflossing, vervanging en financiering op dezelfde grondslag.
3. Reken elke variant volledig door met de bestaande rekenkern. Toon economische waarde vandaag (V0, Basis) en gewogen koopgrens K(q) in geld per aandeel, met procentueel verschil tegenover de referentie waar de noemer dat toelaat. Geef voor referentie en varianten gewogen horizonrendement, modelzone en liquiditeitsstatus bij opening en op jaarultimo’s met het label ‘tussentijdse liquiditeit niet vastgesteld’. Benoem welke uitkomst geraakt wordt als een gegeven uitsluitend een kruistoets of het beleggingsalternatief raakt. Geef zonder verdedigbare bandbreedte ‘onbepaald’ en het ontbrekende bewijs.
4. Rangschik broncontroles alleen op feiten die op de peildatum verifieerbaar waren. Zet een aannemelijke omslag door zo’n feit bij de peilkoers of in financierbaarheid op de getoetste momenten bovenaan. Toon een omslag door een modelkeuze apart met het gerealiseerde cijfer dat haar kan aanscherpen. Rangschik overige berekenbare verschillen alleen op de kortste afstand tot een bruikbare [A.10-prijsgrens](../../../project/aimm_mvp.md#a10-persoonlijke-koopgrens-en-beslislogica) (K(q) tegenover de peilkoers) en op financierbaarheid op die momenten. Toon die afstand, en effecten op andere uitkomsten zoals V0 of een kruistoets per uitkomst en zonder onderlinge weging. Benoem apart welke onbepaalde post een oordeel kan blokkeren en welke publicatie of gebeurtenis uitsluitsel geeft. Eindig met één eerstvolgende broncontrole en haar mogelijke besliseffect.

## Beoordeelbare acceptatie

Erwin kan uit de tabel aanwijzen welke bron hij eerst zou openen en welke aanname voorlopig volstaat. Een preciezere historische marge kan het vertrekpunt verbeteren. Het margepad zelf vraagt een economische onderbouwing. Licht toe of gerealiseerd rendement op geïnvesteerd kapitaal (ROIC) de aanname over herinvestering kan toetsen.

## Beschermde invarianten

Snapshot, bronbevestigingsregels en opgeslagen runs blijven intact. Gebruik bestaande uitkomsten bij gelijke uitgangspunten. Behoud voor Tesco het zelfstandige bedrijf als referentie totdat prijs, financiering en overgenomen kasstromen samen te onderbouwen zijn. Een historische ROIC en het toekomstige rendement op nieuw eigen vermogen hebben verschillende definities.

## Acceptatietest eigenaar

Erwin volgt de voorgestelde broncontrole in het verslag. Bij een variant opent hij de vindplaats en vergelijkt de uitkomst met de referentie, inclusief de gebruikte grensafstand of liquiditeitsstatus waar relevant. Bij een lacune wijst hij aan welk bewijs uitsluitsel geeft en wat dit voor de beslissing betekent.
