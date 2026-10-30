# AIMM — Leesroute voor coding-agents

## Begin bij de opdracht

Volg de actuele gebruikersopdracht. Gebruik [project/aimm_todo.md](project/aimm_todo.md)
als enige afvinkbare voortgangslijst; pak geen volgende fase op zonder opdracht.
De fasevolgorde, doelen en bewijscriteria staan in het
[plan van aanpak](project/aimm_plan_van_aanpak.md). De eerste oplevergrens is
technisch uitgewerkt in hoofdstuk 1 van het implementatieplan.
Raadpleeg bij aanvang de actuele bestanden; deze leesroute claimt geen werkende software.

## Lees gericht

| Werk | Leidende bron en relevante onderdelen |
|---|---|
| Docker, configuratie, installatie, herstel | [Implementatieplan](project/aimm_implementation_plan.md), hoofdstukken 3, 5, 8 en 9 |
| Eerste aandelenpagina en API | [Implementatieplan](project/aimm_implementation_plan.md), hoofdstuk 6: Eerste gebruikscontract; hoofdstuk 5: authenticatie |
| Backendcode, database en modulegrenzen | [Ontwikkelstandaard](project/aimm_development_standards.md), hoofdstukken 1–3 |
| Frontendcode en tests | [Ontwikkelstandaard](project/aimm_development_standards.md), hoofdstuk 4; implementatieplan hoofdstuk 4 |
| AI-uitvoering en chat | [Chatontwerp](project/aimm_chat_architecture.md), begin met CLI-proef en Minimale eerste uitvoering; lees daarna de relevante contracten |
| Editor, zoeken of technologiekeuze | [Techstack](project/aimm_techstack.md), alleen het betrokken onderwerp |
| Bedrijfsdata laden en actualiseren | [MVP](project/aimm_mvp.md): Lokale bedrijfsdata als analysebron; [techstack](project/aimm_techstack.md): FMP-import en lokale opslag |
| Financiële functionaliteit | [MVP](project/aimm_mvp.md), actuele scope en methodebesluit; harmoniseer het historische financiële contract vóór implementatie |

Lees bij codewijzigingen ook de bestaande code en de relevante modulesectie in
[ARCHITECTURE.md](ARCHITECTURE.md). Een afzonderlijk moduledocument wordt alleen
gebruikt als het centrale overzicht daarnaar verwijst. De definitie beschrijft de langetermijnvisie; het changelog
bevat historie. Beide zijn geen standaard leeswerk of opdrachtenlijst voor iedere taak.
Bij een tegenstrijdigheid geldt de documenteigenaar uit hoofdstuk 2 van het
implementatieplan; leg een onopgelost inhoudelijk conflict expliciet voor.

## Uitvoeren en opleveren

- PromptManager ondersteunt ontwikkeling; AIMM heeft geen runtime-afhankelijkheid daarvan.
- Erwin bedient Docker/Compose op de host. Projecttools, builds, tests en applicatieprocessen draaien in containers. Geef agents geen Docker-daemontoegang om een ontbrekend uitvoerpad te omzeilen.
- Wijzigingen aan documentatie vragen alleen toepasselijke documentcontroles. Voor code geldt de lichte testaanpak uit de ontwikkelstandaard; geen uitgebreide suite voor elke wijziging.
- Bouw alleen wat de huidige taak nodig heeft. Volg het concrete Securities-patroon; introduceer geen generiek framework of ongebruikte module.
- Wijzig afspraken bij hun documenteigenaar; kopieer geen beleidsregels naar nieuwe documenten.
- Werk de todo-status bij na aantoonbare uitvoering. Noteer bewijs en beperkingen in het implementatieverslag; een niet-uitgevoerde controle blijft open.

