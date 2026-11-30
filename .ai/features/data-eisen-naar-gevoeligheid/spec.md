# Data-eisen naar gevoeligheid

**Doel** — Bepaal voor een aandeel welke ontbrekende bronwaarde als eerste verificatie verdient. Ahold Delhaize op 20 november 2026 is de eerste proef.

**Vereiste kwaliteit** — Elke prioriteit is herleidbaar tot een verschil in uitkomst, een financieringsbeperking of een concreet gebrek aan bewijs.

## Resultaat

Eén tabel in het evaluatieverslag bij de run, met per invoer of samenhangende groep huidige waarde, definitie, periode, herkomst, aannemelijk alternatief en besliseffect. Vermeld voor gerangschikte feiten de aantoonbare beschikbaarheidsdatum en vindplaats. Gebruik de zes bullets uit [opdracht 8](../.archive/08-ahold-keten/implementation/report.md#brongegevens-voor-opdracht-10). Vermeld dekking door [kasbrugtoets](../.archive/kasbrug-kruistoets/spec.md) of [gevoeligheidsraster](../.archive/gevoeligheidsraster/spec.md). Onderscheid opvraagbare feiten, toekomstige modelkeuzes en onbekende gebeurtenissen.

## Buiten deze opdracht

Productbouw, nieuwe bronimports en positioneringsonderzoek.

## Meetbare acceptatie

1. Neem de [Ahold-v8-run](../../../backend/tests/fixtures/ahold-raster-herkomst.md) als referentie. Ontbreekt het volledige record, maak via de bestaande rekenroute een v8-run met dezelfde opgeloste invoer. Noteer uit die run ID, invoerhash, rekenversie, peildatum, koers, driejaarshorizon, persoonlijke rendementseis, verkoopmethode (EV/EBITDA 6,36×) en uitkomsten. Verwacht op twee decimalen V0 Basis €54,13, K(q) €33,05 en gewogen horizonrendement 8,22% ([verkoopverslag](../.archive/09-verkoop-omslag/implementation/report.md#regressie-en-varianten-uit-toon)). Verwacht HOUDEN en voldoende liquiditeit op getoetste momenten. Gebruik ongeronde uitvoer voor [A.13](../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles).
2. Koppel elk inventarispunt aan een opgeslagen uitkomst, variant of gemotiveerde beperking. Gebruik een opgeslagen uitkomst als besliseffect alleen bij gelijke invoerwijzigingen en overige uitgangspunten. Kies op de peildatum verdedigbare alternatieven. Sluit het Ahold-aantal aan op definitie, datum en inkopen en toets het als variant op de [EODHD-referentie van 881 mln](../../../project/aimm_canonical_validatie.md#datatypes-en-precisie). Volg [A.4](../../../project/aimm_mvp.md#a4-jaarlijkse-winst--kas--schuld--en-aandelenbrug) voor inkopen en [A.6](../../../project/aimm_mvp.md#a6-liquiditeit-convenanten-en-blokkerende-uitkomsten) voor de bufferaanname. Houd leaserente, aflossing, vervanging en financiering op dezelfde grondslag.
3. Reken varianten volledig door met de bestaande rekenkern. Noteer gewijzigde velden, oude en nieuwe waarden en vindplaats. Toon V0 Basis en gewogen K(q) in geld per aandeel met procentueel verschil tegenover de referentie bij bruikbare noemer. Geef per run gewogen horizonrendement, modelzone en liquiditeitsstatus bij opening en jaarultimo’s met het label ‘tussentijdse liquiditeit niet vastgesteld’. Benoem effecten die alleen de kruistoets of het beleggingsalternatief raken. Geef zonder verdedigbare bandbreedte ‘onbepaald’ met het ontbrekende bewijs.
4. Rangschik broncontroles alleen op feiten die op de peildatum verifieerbaar waren. Geef voorrang aan aannemelijke omslagen bij de koop- of houdgrens op de peilkoers, of in financierbaarheid op getoetste momenten. Motiveer bij meerdere omslagen waarom één controle voorgaat aan de hand van de geraakte grenzen of financieringsvoorwaarden uit [A.10](../../../project/aimm_mvp.md#a10-persoonlijke-koopgrens-en-beslislogica). Rangschik overige berekenbare verschillen alleen op de kortste afstand tussen bruikbare K(q) en peilkoers en op financierbaarheid op die momenten. Toon grensafstand en overige effecten per uitkomst, zonder onderlinge weging. Toon omslagen door modelkeuzes apart met het gerealiseerde cijfer dat de bandbreedte kan aanscherpen. Benoem apart welke onbepaalde post het oordeel kan blokkeren en welke publicatie of gebeurtenis uitsluitsel geeft. Eindig met één eerstvolgende broncontrole en haar mogelijke besliseffect.

## Beoordeelbare acceptatie

Erwin kan uit de tabel aanwijzen welke bron hij eerst zou openen en welke aanname voorlopig volstaat. Een preciezere historische marge kan het vertrekpunt verbeteren. Het margepad zelf vraagt een economische onderbouwing. Licht toe of gerealiseerd rendement op geïnvesteerd kapitaal (ROIC) de aanname over herinvestering kan toetsen.

## Beschermde invarianten

Snapshot, bronbevestigingsregels en opgeslagen runs blijven intact. Gebruik bestaande uitkomsten bij gelijke uitgangspunten. Behoud voor Tesco het zelfstandige bedrijf als referentie totdat prijs, financiering en overgenomen kasstromen samen te onderbouwen zijn. Een historische ROIC en het toekomstige rendement op nieuw eigen vermogen hebben verschillende definities.

## Acceptatietest eigenaar

Erwin volgt de voorgestelde broncontrole in het verslag. Bij een variant opent hij de vindplaats en vergelijkt de uitkomst met de referentie, inclusief de gebruikte grensafstand of liquiditeitsstatus waar relevant. Bij een lacune wijst hij aan welk bewijs uitsluitsel geeft en wat dit voor de beslissing betekent.
