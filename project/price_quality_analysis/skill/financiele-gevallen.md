# Bijzondere financiële posten

Lees alleen de relevante secties na de keuze van modelbasis in [Rekenprotocol §1](rekenprotocol.md#1-eén-modelbasis). De kas-, claims- en aandelenbrug en financiële haalbaarheid blijven voor iedere toepasselijke analyse verplicht. Deze uitwerkingen vervangen de algemene controles niet.

## Leases

**Lees wanneer:** materiële leases.

**Leases.** Kies expliciet financierings- of operationele behandeling. Bij financieringsbehandeling: FCFF vóór de financieringsbetalingen van de als schuld opgenomen leases, consistente afschrijvingen/belastingen en lease-investeringen, passende leaseschuld in de balansbrug en financiering in de kapitaalkosten. Modelleer ook toekomstige toevoegingen/vervanging van gebruiksrechten; alleen bestaande leaseschuld aftrekken maakt toekomstig gebruik niet gratis. Bij operationele behandeling: economische leasekosten in kasstromen, geen tweede aftrek van dezelfde verplichtingen. Specificeer leasebetalingen buiten de opgenomen verplichting afzonderlijk wanneer materieel.

## Vooruitbetalingen

**Lees wanneer:** materiële klantvooruitbetalingen.

**Vooruitfacturering en groei.** Splits bij materiële klantvooruitbetalingen de FCF-marge in operationele verdiencapaciteit, cashbelasting, capex en netto werkkapitaaleffecten. Sluit veranderingen in deferred revenue op de balans aan op de kasstroomstaat, inclusief overnames, valuta en niet-kasmutaties. Een gefactureerd bedrag is niet noodzakelijk al ontvangen cash. Bij een constante verhouding `a = deferred revenue / jaaromzet` en omzetgroei g is de mechanische bijdrage `Δ deferred revenue / omzet = a × g/(1+g)`; dit is een gevoeligheidsaanname, geen zelfstandig voorspelde FCF-marge. Neem ook debiteuren, commissies en overige materiële werkkapitaalposten mee. Onderbouw hoe operationele verbeteringen of normaliserende investeringen wegvallende groeifinanciering compenseren. Trek een groeimarge niet ongewijzigd door naar een trage eindfase zonder deze brug; veronderstel evenmin automatisch dat de totale marge moet dalen. Vooruitbetalingen maken een liquiditeitsbuffer niet overbodig.

## Koersafhankelijke verwatering

**Lees wanneer:** materiële belonings- of financieringsuitgifte.

**SBC en koersafhankelijke verwatering.** Onderscheid geboekte SBC-kosten, waarde van nieuwe toekenningen en daadwerkelijke aandelenuitgifte. Leid materiële toekomstige verwatering waar mogelijk af uit beloningsbeleid, toekenningswaarde/-koers, vesting, verval en eventuele compensatie-inkoop. `nieuwe aandelen ≈ waarde nieuwe toekenningen / toekenningskoers` is alleen een benoemde benadering met passende timing; gerapporteerde SBC delen door de eindkoers is geen volledige aandelenbrug. Tel bestaande rechten niet opnieuw als nieuwe beloning. Onderbouw bij vaste procentuele verwatering de verenigbaarheid met de beloningswaarde en plausibele koerspaden. Leg bij materiële belonings- of financieringsuitgifte het gebruikte beurskoerspad en de uitgiftemomenten vast, naast de fundamentele waarde en de veronderstelde verkoopwaardering op H. Uitgifte boven modelwaarde mag, maar onderbouw de veronderstelde duur van die premie en kwantificeer haar voordeel voor bestaande aandeelhouders met een variant met lagere uitgiftekoersen; koppel uitgiftekoersen niet verplicht aan modelwaarde. Los een koppeling tussen koers, uitgifte en waarde consistent op of gebruik expliciete koersvarianten; laat geen onverklaarde cirkelredenering de waarde bepalen. Scheid economische beloningskosten en werkelijke kasuitgaven en vermijd dubbeltelling.

## Voorwaardelijke rechten

**Lees wanneer:** materiële warrants of andere voorwaardelijke rechten.

**Voorwaardelijke warrants en andere rechten.** Controleer materiële voorwaarden in officiële filings en overeenkomsten, inclusief bijlagen: aantallen per tranche, afname-/prestatievoorwaarden, koersvoorwaarden en meetperiode, vesting, uitoefenprijs en looptijd. Noteer welke voorwaarden openbaar of onbekend zijn. Koppel prestaties, afname en verwatering per scenario; een fundamentele modelverkoopwaarde op H is geen volledig beurskoerspad en bewijst niet welke koersvoorwaarden onderweg of na H worden gehaald. Verwerk de resterende claim na H in P[H] zonder dubbeltelling. Label volledige verwatering vooraf als conservatieve vereenvoudiging wanneer zij niet uit het scenario volgt. Een willekeurig gehalveerd aantal is alleen een gevoeligheid, geen onderbouwde vestingsraming; gebruik bij ontbrekende details verdedigbare varianten.

## Regressierisico

**Lees wanneer:** gebruik van bèta/r² voor uitspraken over totaal risico, spreiding of uitschieters.

**Marktrisico en totaal risico.** Bèta beschrijft gevoeligheid voor de gekozen marktbenchmark, niet alle onzekerheid van één aandeel. R² is het verklaarde aandeel van de historische rendementsvariantie bij die benchmark, frequentie en meetperiode; `1−R²` is onverklaarde variantie, niet hetzelfde percentage volatiliteit, permanent-verliesrisico of bewezen uniek bedrijfsrisico. Sector- en andere gemeenschappelijke factoren kunnen in het residu zitten. Spreiding vermindert bedrijfsspecifiek risico, maar verwijdert niet automatisch alle onverklaarde variantie. Verwerk relevante bedrijfsrisico's in scenario's en concentratie in de portefeuilleafweging; verhoog Ke of de persoonlijke norm niet automatisch wegens een laag R². Specificeer bij een uitschietertoets selectiecriterium en verwijderde perioden; grootste residuen weglaten bewijst geen invloed van één benoemde gebeurtenis en kiest geen voorspellend meetvenster.
