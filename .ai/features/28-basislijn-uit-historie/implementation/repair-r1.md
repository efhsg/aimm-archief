# Herstel R1-F1 en R1-F2

## R1-F1 — rentevoorbeeld en gekozen runopening

De eerste analyseprompt noemt de getoonde rentevoeten nu expliciet voorbeelden op
basis van de snapshotopening. Na het kiezen van de runopening bepaalt de agent in
dezelfde beurt per rentevoet of hij haar mag weglaten. Voor cashrente geldt
`opening.cash`; voor schuldrente geldt `opening.bruto_schuld`. Een bruikbare teller,
een positieve eindige noemer en een uitkomst binnen het kerndomein zijn vereist.

De prompt verklaart afzonderlijk waarom delen door nul bij cash en bruto schuld
geen verhouding oplevert. Bij een onbruikbare noemer, teller of uitkomst blijft de
rentevoet analistinvoer: lever haar meteen in alle scenariojaren met reden en bron.
Een snapshotvoorbeeld wordt daardoor niet als onvoorwaardelijk weglaatbaar aangeboden.
De invoeroplosser en rekenregels zijn niet gewijzigd.

Toegevoegd bewijs: `test_nulopening_houdt_rentevoet_analistinvoer_in_eerste_beurt`
in `backend/tests/test_eerste_analyse.py`, afzonderlijk voor cash en bruto schuld.
De test gebruikt positieve Ahold-snapshotbedragen, kiest een nulopening en levert
de betreffende rentevoet als analistenaanname in vier scenario's met vijf jaren.
Hij controleert de voorwaardelijke promptinstructie, de reden bij de onbruikbare
runnoemer, één providerbeurt, behoud van de eigen rentevoet met bronreden en herhaling.
Zonder de promptwijziging ontbreekt de vereiste instructie en faalt deze test.

## R1-F2 — gelijke reden bij Alle posten

`analysis_read.py` gebruikt voor de broncontrole dezelfde set gelijke basislijnpaden
als voor openingsherkomst en aannameredenen. Alleen in de Analyse-leesprojectie wordt
een herkomsttekst die de analistenreden bevat leeggemaakt als de bijbehorende waarde
gelijk is aan de opgeslagen basislijn. Bij afwijking blijft de reden staan;
bronverwijzingen worden niet verwijderd. De projectie kopieert het broncontroleobject
en de aangepaste rij, zonder de opgeslagen run of herkomst te muteren.

Toegevoegd bewijs: `test_analyse_verbergt_alleen_gelijke_werkkapitaalreden_zonder_runmutatie`
in `backend/tests/test_eerste_analyse.py`, voor gelijk en afwijkend werkkapitaal.
De test doorloopt de testprovider en de echte Analyse-leesprojectie. Hij controleert
bij −1,457 miljard dat de reden `Volgt het boekjaar 2025` in alle drie de betreffende
Analyse-onderdelen wegblijft, en bij −1,4 miljard dat de afwijkingsreden zichtbaar
blijft. Een diepe kopie beschermt de volledige oorspronkelijke run, inclusief de
opgeslagen reden, broncontrole en herhaalbare invoer. Zonder het herstel blijft de
gelijke reden bij Alle posten zichtbaar en faalt deze test.

## Uitvoering en betrokken bestanden

De actuele controles en tests zijn volgens de herstelopdracht aan de server gelaten.
De hierboven beschreven regressietests zijn toegevoegd en niet uitgevoerd. Hun
slagen, evenals de lint- en typecontrole van deze versie, is nog onbekend. Er is
geen actuele groene controleclaim overgenomen uit het eerdere bouwverslag.

Wel uitgevoerd als opmaakhandeling: `backend/.venv/bin/ruff format` op de twee
gewijzigde productbestanden en `backend/tests/test_eerste_analyse.py`; exit 0,
`1 file reformatted, 2 files left unchanged`.

Gewijzigd in deze herstelstap:

- `backend/src/aimm/application/eerste_analyse_prompt.py` — voorwaardelijke rente-instructie.
- `backend/src/aimm/application/analysis_read.py` — broncontrole voor Analyse projecteren.
- `backend/tests/test_eerste_analyse.py` — twee regressietests, elk met twee gevallen.
- `design.md`, verwijzing in `implementation/report.md` en de bestaande todo-regel.

Openstaand uitvoeringsbewijs: de nieuwe tests en de actuele servercontroles.
