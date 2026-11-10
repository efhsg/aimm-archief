# Formats

Kopieer de tabellen naar het dossier of proefverslag. Vul per rij concrete verwijzingen, waarden en status in. Gebruik **open** voor een vereiste die nog wacht, **onbekend** voor een ontbrekende waarneming en **niet van toepassing** met reden. Bewaar alleen noodzakelijke gegevens. Houd bewijs met gevoelige gegevens, sleutels voor beoordeling en variantmapping in toegangsgebonden bijlagen.

## Voorbereidingscheckpoint

| Onderdeel | In te vullen |
|---|---|
| Scope | Geval, categorie, bron- en beheerproject, gebruikersopdracht, fysieke roots per omgeving en toepasselijke regels |
| Selectie | Grens en datum, filters, dekking, bekeken en uitgesloten gevallen met redenen, eventuele eerdere kwalificatie voor geval 2 |
| Bronbinding | Project, TemplateChain, TemplateChainRun, review-, overgangs- en herstelitem, bijbehorende AiRun- en AiSession-ID's |
| Bronbewijs | Per stuk referentie, herkomst, datum, volledige inhoud of beperking, SHA-256 en eventuele redactie |
| Codebasis | Herstelcommit, tree, werkboommanifest met relevante gewijzigde en niet-gevolgde bestanden, geaccepteerde spec en hashes |
| A en vervanging | Exacte bronprompt, A, gemeenschappelijke proefgrens en bewerkingsopdracht met hashes, exacte passages, beschermde metadata, herkomstmarkering en controles op dubbele tekst |
| Uitvoeringsroute | Per rol concrete ondersteunde actie, scope, rechten, werkruimtebinding, één-poginggedrag en bewijsroute |
| Omgeving en context | Roots A/B, afzonderlijke gegevens, gelijkheid van configuratie, afhankelijkheden, instructies, tools en zichtbare bestanden, bewijs van afscherming en toegestane verschillen |
| Profielen | Provider, model, reasoning en instellingen voor overdracht, bouwers en reviewers, herkomst en methode voor bevestiging |
| Controles | Vereiste garanties, toepasselijk bewijs, testscope, toegestane route en afzonderlijke toestemmingsstatus |
| Meetlat | Afzonderlijke sleutelreferentie en hash, eigenaarbevestiging en tijdstip, één primaire maat, definitie en meetbronnen |
| Proefgrenzen | Vooraf gekozen volgorde, budget per rol, afscherming van neutrale labels, stopregels en verboden neveneffecten |
| Checkpointbesluit | Gereed voor uitvoering of geblokkeerd, ontbrekend bewijs, concrete volgende stap en afzonderlijke uitvoeringsopdracht indien gegeven |

## Proefverslag

Neem per geval het bevroren checkpoint op als referentie met hash. Registreer afwijkingen, feitelijke startcondities, toegangsbeperkingen en hun invloed op vergelijkbaarheid. Neem de ongewijzigde kandidaat, volledige effectieve bouwinvoer en beide bevroren resultaatdiffs op als afzonderlijke referenties met hashes. Bewaar ook de invoer en output van iedere review onder neutrale labels.

### Pogingenregister per geval

| Onderdeel | Status | Run- en sessie-ID | Aangevraagd en bevestigd profiel met bron | Invoer-, basis- en resultaathash | Start/einde, uitvoer of fout |
|---|---|---|---|---|---|
| Modelbewerking | | | | | |
| Herstel A | | | | | |
| Herstel B | | | | | |
| Review A | | | | | |
| Review B | | | | | |

Registreer gepland, niet gestart, gestart, voltooid, mislukt, ongeldig of onzekere start. Vermeld verbruikt budget per geval en totaal, stopreden en onderdelen die daarna niet zijn gestart.

### Onafhankelijke uitkomsten en metingen

| Neutraal label en bevinding | Geldigheid en herstel of weerlegging | Bron, diff en controlebewijs | Onterechte wijziging, regressie, noodzakelijke correctie of bewijsleemte |
|---|---|---|---|
| | | | |

Bewaar de tijd waarop ieder oordeel is vastgelegd en het tijdstip waarop de eigenaar de mapping en middelen heeft onthuld. Registreer beperkingen van blindering. Voeg hieronder pas daarna A/B-metingen en de mappingreferentie toe.

| Geval en variant | Kwaliteitsgrens en bewijs | Correcties | Overdracht, herstel, controles, beoordeling en totale duur | Wachttijd en begeleiding | Kosten per onderdeel en totaal | Primaire maat en meetbronnen |
|---|---|---|---|---|---|---|
| | | | | | | |

Leg voor softwarecontroles scope, toestemming, uitgevoerde route, resultaat en bewijsreferentie vast. Leg voor kosten gebruik, tariefgrondslag, bron en peildatum vast. Benoem het signaal per geval, de beslissing over geval 2, ontbrekend beslissend bewijs, de einduitkomst volgens spec §8 en het eigenaarbesluit.
