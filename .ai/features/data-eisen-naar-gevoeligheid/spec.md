# Data-eisen naar gevoeligheid

**Doel** — Bepaal voor een aandeel welke ontbrekende bronwaarde als eerste verificatie verdient. Ahold Delhaize op 20 november 2026 is de eerste proef.

**Vereiste kwaliteit** — Elke prioriteit is herleidbaar tot een verschil in uitkomst, een financieringsbeperking of een concreet gebrek aan bewijs. Het resultaat is een beoordeling bij de run. Productbouw en nieuwe bronimports vallen buiten deze opdracht.

## Resultaat

Eén tabel in een evaluatieverslag, met per invoer of samenhangende groep de huidige waarde, definitie, periode, herkomst, aannemelijk alternatief en gevolg voor de beslissing. Neem de zes bullets uit [opdracht 8](../.archive/08-ahold-keten/implementation/report.md#brongegevens-voor-opdracht-10) als inventaris. Vermeld wat inmiddels gedekt is door de [kasbrugtoets](../.archive/kasbrug-kruistoets/spec.md) of het [gevoeligheidsraster](../.archive/gevoeligheidsraster/spec.md). Maak onderscheid tussen een opvraagbaar feit, een toekomstige modelkeuze en een nog onbekende gebeurtenis. Benoem voor een modelkeuze welk gerealiseerd cijfer de bandbreedte kan aanscherpen.

## Meetbare acceptatie

1. Gebruik de [ongewijzigde Ahold-invoer van rekenversie 8](../../../backend/tests/fixtures/ahold-raster-herkomst.md) als referentie. De fixture bevat alleen invoer; het verslag legt daarom run-ID, invoerhash, rekenversie, peildatum, koers, driejaarshorizon, persoonlijke rendementseis, verkoopmethode (EV/EBITDA 6,36×) en de referentie-uitkomsten vast. Ongewijzigd zijn die afgerond V0 Basis €54,13, K(q) €33,05, gewogen horizonrendement 8,22%, modelzone HOUDEN en liquiditeit toereikend, binnen de [bestaande rekentoleranties](../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles). Leg per variant de gewijzigde velden, oude en nieuwe waarden en vindplaats vast.
2. Koppel elk onderdeel van de inventaris aan een opgeslagen uitkomst, een variant of een gemotiveerde beperking. Gebruik alleen alternatieven die op de peildatum verdedigbaar waren. Sluit bijvoorbeeld de aandelenstand eerst aan op definitie, datum en inkopen; de referentie houdt 881 mln volgens het [besluit over de EODHD-kwartaalstand](../../../project/aimm_canonical_validatie.md#datatypes-en-precisie), het Ahold-aantal is een variant. Behandel de liquide buffer als aanname en onderbouw haar met vervalprofiel en kasbehoefte. Reken een inkoop met zowel de kasuitgave als de verandering in aandelen. Houd bij leases rente, aflossing, vervanging en financiering op dezelfde grondslag.
3. Reken bij een variant het volledige pad met de bestaande rekenkern door. Toon economische waarde vandaag (V0, Basis) en gewogen koopgrens bij de persoonlijke rendementseis (K(q)) in geld per aandeel, met het verschil tegenover de referentie in procenten waar de noemer dat toelaat. Geef ook gewogen horizonrendement, modelzone en liquiditeitsstatus vóór en na. Benoem welke uitkomst geraakt wordt als een gegeven uitsluitend een kruistoets of het beleggingsalternatief raakt. Zonder verdedigbare bandbreedte krijgt de rij ‘onbepaald’, met het ontbrekende bewijs.
4. Rangschik broncontroles alleen op feiten die op de peildatum verifieerbaar waren. Zet een aannemelijke omslag door zo'n feit bij de peilkoers of in financierbaarheid bovenaan. Toon een omslag door een modelkeuze, zoals de verkoopmultiple, apart met het gerealiseerde cijfer dat haar kan aanscherpen. Rangschik de overige berekenbare verschillen alleen op afstand tot de beslisgrens (K(q) tegenover de peilkoers) en op financierbaarheid. Toon effecten op andere uitkomsten, zoals V0 of een kruistoets, per uitkomst en zonder onderlinge weging. Benoem apart welke onbepaalde post een oordeel kan blokkeren en welke publicatie of gebeurtenis uitsluitsel geeft. Eindig met één eerstvolgende broncontrole en wat de uitkomst daarvan aan de beslissing kan veranderen.

## Beoordeelbare acceptatie

Erwin kan uit de tabel aanwijzen welke bron hij eerst zou openen en welke aanname voorlopig volstaat. Een preciezere historische marge kan het vertrekpunt verbeteren. Het margepad zelf vraagt een economische onderbouwing. Licht toe of gerealiseerd rendement op geïnvesteerd kapitaal (ROIC) de aanname over herinvestering kan toetsen. Voor positionering is afzonderlijk bewijs nodig, zoals gemeten fondsuitstroom met een relevante periode en aantoonbare blootstelling aan het aandeel.

## Beschermde invarianten

Snapshot, bronbevestigingsregels en opgeslagen runs blijven intact. Gebruik bestaande uitkomsten bij gelijke uitgangspunten. Behoud voor Tesco het zelfstandige bedrijf als referentie totdat prijs, financiering en overgenomen kasstromen samen te onderbouwen zijn. Een historische ROIC en het toekomstige rendement op nieuw eigen vermogen hebben verschillende definities.

## Acceptatietest eigenaar

Erwin opent het verslag, volgt de hoogst geprioriteerde berekende rij tot de bron en vergelijkt haar variant met de referentie. Hij controleert of de gerapporteerde koopgrens ten opzichte van de peilkoers of de liquiditeitsstatus de voorgestelde broncontrole verklaart. Bij een onbepaalde post kan hij aanwijzen wat nodig is om haar alsnog te toetsen.
