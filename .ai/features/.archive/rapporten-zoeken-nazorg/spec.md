# Nazorg rapporten zoeken

**Doel:** "Rapporten zoeken" laat zien wat er gebeurt, en een paar kleine gebreken uit run 166
verdwijnen. De gebruiker ziet tijdens het zoeken dat de tool werkt, klikt niet per ongeluk een
tweede keer, en een onmogelijke URL breekt de zoekrun niet meer af.
**Aanleiding:** op `aimm-dev` (17 november 2026, na de release van run 166) toonde het dossier
minutenlang alleen "0 kandidaten verwerkt" terwijl Codex zocht. Erwin klikte daarom een tweede
keer; dat startte een nieuwe zoekrun. Verder open uit run 166:
- R4-F1 (middel): een kandidaat met een onmogelijke URL, zoals `https://[invalid/q1.pdf`, laat
  de hele zoekrun mislukken;
- `--keep` van de live-scripts verwijdert het `.env`-bestand met de API-sleutel, zodat Erwin het
  bewaarde dossier niet kon ontgrendelen, en `verify-cleanup.sh --apply` ruimt het bewaarde
  project daarna niet op.
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 17 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request van de
live-proef. Op 17 november 2026 keurde Erwin daarnaast de scheiding van de acceptatie goed: een
gerichte nazorgproef zonder EODHD bewijst deze spec; de financiële proef van run 166 blijft een
afzonderlijke proef en hoort niet bij deze acceptatie.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **De voortgang komt uit gegevens die de zoekrun al levert.** De fase volgt uit de status en
   de kandidaten, de verstreken tijd uit `started_at`. Er komt geen migratie. Aanbeveling: zo.
   Aanvulling (17 november, na het canvas): voor de balk en "wacht…" legt de zoekrun direct na
   de CLI-beurt alle kandidaten vast met de uitkomst `wacht`; de kolom `candidates` is al
   `jsonb`, dus dat vraagt alleen een extra uitkomstwaarde.
2. **Een nieuwe zoekrun tijdens een lopende vraagt bevestiging.** Zo blijft herstel na uitval
   mogelijk, maar start een tweede klik niet ongemerkt een nieuwe beurt. Alternatief: de knop
   uitschakelen tot een tijdslimiet; dat maakt herstel trager. Aanbeveling: bevestigen.

## Resultaat

- **Voortgang in Documenten** (`frontend/src/components/security-documents.tsx`), zolang de
  laatste zoekrun `bezig` is:
  - zonder kandidaten: "<Provider> zoekt rapporten… <m> min <s> s", met een tijd die elke seconde
    meeloopt vanaf `started_at`, en daaronder "Dit duurt meestal enkele minuten.";
  - met kandidaten: "Documenten ophalen: <n> van <aantal kandidaten>", met daaronder een
    voortgangsbalk naar dezelfde verhouding;
  - per kandidaat die nog niet verwerkt is: de periode, de bestandsnaam uit de URL en de status
    "wacht…"; een verwerkte kandidaat toont zijn uitkomst, zoals nu;
  - de gevraagde perioden blijven zichtbaar, zoals nu.
  Bij `gereed` en `mislukt` blijft de huidige weergave.
- **Kandidaten vooraf vastgelegd.** Direct na de CLI-beurt legt de zoekrun alle kandidaten vast
  met de uitkomst `wacht` (nieuwe waarde naast `toegevoegd`, `al aanwezig`, `overgeslagen` en
  `grens bereikt`). Elke verwerkte kandidaat krijgt daarna zijn eigen uitkomst. Een ingehaalde
  zoekrun legt ook dit niet meer vast. Bij `gereed` of `mislukt` staat geen kandidaat meer op
  `wacht`: een niet-verwerkte kandidaat van een mislukte zoekrun krijgt `overgeslagen` met de
  reden van de mislukking.
- **Opnieuw zoeken.** Is de laatste zoekrun `bezig`, dan heet de knop "Opnieuw zoeken". Een klik
  vraagt eerst bevestiging: "Er loopt al een zoekrun (gestart <tijd>). Een nieuwe zoekrun
  vervangt die. Doorgaan?" Alleen na bevestiging start een nieuwe zoekrun. De uitlegregel onder
  de knop vervalt.
- **Onmogelijke URL (R4-F1).** Een kandidaat-URL die niet te ontleden is, wordt een overgeslagen
  kandidaat met de reden "ongeldige URL", zonder webrequest. De zoekrun verwerkt de volgende
  kandidaten en eindigt `gereed`.
- **Gerichte nazorgproef.** `scripts/verify-rapporten-zoeken-nazorg-live.sh [--keep]` doet in een
  wegwerpproject één echte zoekrun met Codex voor Ahold Delhaize (ESEF-filing 23719, boekjaar 2025
  met zijn kwartalen), zonder EODHD-sleutel en zonder Claude-token in het project. Het volgt de
  zoekrun elke halve seconde tot het einde en legt elke verandering vast. Met `--keep` start het
  daarna nog een zoekrun, herstart het de API (uitval), zodat die zoekrun `bezig` blijft, en
  laat het project met dossier en `.env`-bestand draaien.
- **Financiële proef apart.** `scripts/verify-rapporten-zoeken-live.sh` houdt zijn controles en
  eisen (kwartaalberichten 2025, bedragen, bruikbaarheid, beide providers). Zijn `--keep` laat
  alleen project en `.env`-bestand staan, zonder lopende zoekrun.
- **`--keep` in de live-scripts.** Met `--keep` bewaart `scripts/verify-lib.sh` het `.env`-bestand
  van het wegwerpproject, zolang het project draait. Het script toont het pad, zodat Erwin de
  API-sleutel daar kan lezen. `scripts/verify-cleanup.sh --apply` ruimt een bewaard project
  volledig op (containers, volumes, netwerk, images, claimcontainers en het `.env`-bestand),
  ook als zijn log al is afgesloten.

## Meetbare acceptatie

1. Een kandidaat met URL `https://[invalid/q1.pdf` gevolgd door een geldige kandidaat: de eerste
   wordt overgeslagen met de reden "ongeldige URL", zonder webrequest; de tweede wordt verwerkt;
   de zoekrun eindigt `gereed`.
2. Na `verify-rapporten-zoeken-nazorg-live.sh --keep` bestaat het getoonde `.env`-bestand en bevat het
   `AIMM_API_KEY`. Daarna verwijdert `verify-cleanup.sh --apply --max-age 0` het project: geen
   container, volume, image of claimcontainer met de projectnaam, en geen `.env`-bestand meer.
3. `verify-rapporten-zoeken-nazorg-live.sh` eindigt met exit 0 als de echte zoekrun eerst `bezig`
   is zonder kandidaten en met `started_at`, daarna `bezig` met ten minste één kandidaat op
   `wacht`, en ten slotte `gereed` zonder kandidaat op `wacht`; `started_at` blijft gelijk en het
   aantal verwerkte kandidaten daalt nooit. Het project heeft geen EODHD-sleutel.

## Beoordeelbare acceptatie

- Tijdens het zoeken toont Documenten de fase en een meelopende tijd; tijdens het ophalen een
  voortgangsbalk en "wacht…" bij kandidaten die nog niet verwerkt zijn; een tweede klik vraagt
  bevestiging.

## Beschermde invarianten

- Een geweigerde of onmogelijke kandidaat leidt nooit tot een webrequest.
- Zonder `--keep` laat een live-script geen `.env`-bestand en geen wegwerpproject achter.
- Een snapshot verandert nooit.

## Acceptatietest eigenaar

1. De agent draait `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-rapporten-zoeken-nazorg-live.sh --keep`
   op de branchcode, in de achtergrond zonder tijdslimiet. Het script vraagt geen sleutel of
   token: Codex gebruikt het volume `aimm-codex`. Verwacht: exit 0, `VERIFICATIE GESLAAGD`, de
   regels `STAND|…` van zoekfase, ophaalfase en einde, de dossier-URL
   (`http://aimm-verify-….localhost:<poort>/aandelen/<id>#documenten`) en het pad van het
   `.env`-bestand.
2. De agent draait `grep -c '^AIMM_API_KEY=.' <pad uit stap 1>`. Verwacht: `1`.
3. Erwin opent de dossier-URL uit stap 1 in een browser op de host van de Docker-daemon, net als
   aimm-dev, en ontgrendelt met `AIMM_API_KEY` uit het `.env`-bestand. De browser van de
   acceptatiefase draait in een ander Docker-netwerk en bereikt het wegwerpproject niet.
   Erwin klikt "Opnieuw zoeken" en ziet de bevestigingsvraag; na bevestigen ziet hij de fase met
   een meelopende tijd, en zodra Codex klaar is de balk en "wacht…". Verwacht: zoals
   Beoordeelbare acceptatie.
4. De agent draait `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-cleanup.sh --apply --max-age 0`
   en daarna `test ! -e <pad uit stap 1>`. Verwacht: beide exit 0, en het log van de opruiming
   noemt het project met "Geen containers, volumes, netwerken of images van <project> meer",
   zoals Meetbare acceptatie 2.

## Budget

Herstelrondes: 6

## Buiten deze opdracht

- Jaarverslagen boven 300.000 tekens lezen.
- Een worker die een lopende zoekrun na uitval zelf hervat.
