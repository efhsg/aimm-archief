# Onderzoek broncontrole — Loop 552

**Datum:** 14 december 2026 · **Status:** historisch onderzoek van het laatste checkpoint van Loop 552; vervolg in [het reparatieverslag](report.md).

## Onderzochte versie

De gestopte Loop 552, branch `delivery/run-552-ontbrekende-invoer-verantwoorden`,
checkpoint `613e4b35289349fb878a68c263bc4fb5d76a68af`. Worktree:
`/opt/dev/aim/aimm-delivery-run-552-ontbrekende-invoer-verantwoorden`.
Dit is niet de code van `main`. Tijdens dit onderzoek zijn productcode en de Loop-worktree niet gewijzigd.

Doel en bronplicht blijven bij [het bugfixrapport](report.md) en het
[MVP-besluit](../../../../project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen).

## Uitkomst van de vaste proef

Vier gevallen gebruiken hetzelfde snapshot en dezelfde analyse-invoer. Beide begrippen
`ongeleverde_sectorbeta` en `minderheidsbelangen` ontbreken. Het balanscitaat onderbouwt
€ 12.000 minderheidsbelangen; er is geen onderbouwing voor de bèta.

| Geval | Enige relevante invoervariant | Waargenomen na teruglezen |
|---|---|---|
| Controle | Bèta open; bron minderheidsbelangen `Proefjaarverslag p. 10` | Alleen € 12.000 aangevuld; eigenvermogenskosten onbekend; GEEN OORDEEL |
| R8-F1 | Bèta 0,71 met bron `Proefjaarverslag p. 10 (geen sectorbèta vermeld)` | Bèta telt mee; eigenvermogenskosten 0,1188243813505107832009080590238365; KOPEN |
| R8-F2 | Bèta open; bron minderheidsbelangen `Proefjaarverslag p. 10 onder Minderheidsbelangen` | Analyse mislukt: snapshot mist minderheidsbelangen; geen rapportuitkomst |
| Controle R8-F2 | Dezelfde bron met één komma: `Proefjaarverslag p. 10, onder Minderheidsbelangen` | Alleen € 12.000 aangevuld; eigenvermogenskosten onbekend; GEEN OORDEEL |

**Uitgevoerd:** onderstaande proef op de genoemde versie; exitstatus **1**,
vier gevallen en **twee afwijkingen**. Exit 1 betekent dat het gewenste gedrag faalt;
een import- of uitvoeringsfout geeft een traceback.

De proef gebruikt de bestaande `rapportproef`, echte verwerking van Eerste analyse,
`Runs`, teruglezen via `analytics.toon`, dossierprojectie en `schema8`.
Provider en opslag zijn de bestaande testdubbels. Er is geen AI-aanroep, netwerk,
PostgreSQL-verbinding of toegang tot `aimm-dev`. Dit bewijst de verwerkings- en
rapportgegevens, niet opslag over een procesherstart, PDF-rendering of browserweergave.

## Oorzaak

### R8-F1: een bestaande vindplaats bewijst geen onderbouwing

`analytics/_run_input.py::_documentplaats` (regels 1038–1047) reduceert zowel de gewone
verwijzing als die met de ontkenning tussen haakjes tot `("proefjaarverslag", "p 10")`.
`_bruikbare_bron` (1050–1072) zoekt die documentnaam en positie in bronnen van **alle**
snapshotwaarden. De functie ontvangt het gevraagde begrip, de waarde en de reden niet.
Ze kan daardoor niet vaststellen of de bron de bèta onderbouwt.
`_schatting` accepteert de 0,71 zodra deze verwijzingscontrole slaagt. `_aanvullen`
neemt hem vervolgens op in de rekenkopie; CAPM en het rapport rekenen ermee door.

Het is dus geen fout in CAPM of de rapportweergave. De toelatingsbeslissing verwart
het bestaan van een vindplaats met bewijs voor de opgegeven waarde.

Er ontbreekt ook informatie aan deze grens. `application/use_cases.py::_analysewaarde`
neemt bronsoort, oorsprong, vindplaats, waarde en datums over, maar niet het citaat
of document-ID uit `SnapshotSource`. De analyseagent ontvangt snapshotpassages via
zijn eigen bestaande promptpad; `_bruikbare_bron` controleert die passages niet.
Alleen document-ID's toevoegen zou verwijzingen eenduidiger maken, maar bewijst nog
geen inhoudelijke afleiding.

### R8-F2: het leesteken bepaalt of de pagina bestaat

De regex in `_documentplaats` vereist na het paginanummer einde tekst of een
leesteken: `(?=$|\s*[^\w\s])`. Na `10` volgt in het foutgeval een spatie en het
woord `onder`; de match ontbreekt. Met een komma ontstaat wel dezelfde pagina 10.
De broncontrole wijst de waarde af, waarna de ontbrekende EV-post de analyse
terecht blokkeert. De fout zit vóór die blokkade, in de herkenning van de verwijzing.

### Waarom de groene tests dit niet tegenhielden

`test_verantwoording_per_gevraagde_post` bevat 21 specifieke tekstparen uit eerdere
rondes. De twee nieuwe paren hierboven ontbreken. De haakjes en de woorden na het
paginanummer gaan door andere regexpaden dan de al opgenomen voorbeelden.

Daarnaast verwacht `test_eerste_analyse_vraagt_ontbrekende_markt_of_ev_post`
voor `begrip="ongeleverde_sectorbeta", geleverd=True` dat 0,71 met bron `Verslag p. 8`
meetelt. De bijbehorende helper `_balans_met_tekorten` geeft daar het citaat
`Minderheidsbelangen (in duizenden EUR) 12`. Dit positieve geval bewijst geen
onderbouwing van een sectorbèta en houdt de te ruime broncontrole juist groen.
Deze bestaande test is afzonderlijk uitgevoerd en slaagt op de onderzochte versie.

## Reproduceren

Gebruik de bestaande queuecontainer en de Python-omgeving van de onderzochte worktree.
`-B` voorkomt bytecodewrites. De proef schrijft niet in de worktree.
De containernaam hieronder is de op deze host waargenomen naam; na een andere
Compose-installatie kan die naam verschillen. De testomgeving moet al geïnstalleerd zijn.

Voer vanuit de AIMM-hoofdmap uit:

```bash
python3 - <<'EXTRACT' | docker exec -i -u appuser \
  -w /projects/aim/aimm-delivery-run-552-ontbrekende-invoer-verantwoorden/backend \
  promptmanager-pma_queue-1 env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests \
  .venv/bin/python -B -
from pathlib import Path
text = Path(".ai/bugfix/.archive/ontbrekende-invoer-verantwoorden/broncontrole-onderzoek.md").read_text()
print(text.split("```python\n", 1)[1].split("\n```", 1)[0])
EXTRACT
```

```python
import json
from dataclasses import replace
from decimal import Decimal
from test_eerste_analyse import (
    _balans_met_tekorten, analyse_in_dossier, rapportinvoer, rapportproef, schema8,
)
from aimm.analytics._run_input import _documentplaats

BETA = 'ongeleverde_sectorbeta'
EV = 'minderheidsbelangen'
gevallen = [
    ('controle', None, 'Proefjaarverslag p. 10'),
    ('R8-F1', 'Proefjaarverslag p. 10 (geen sectorbèta vermeld)', 'Proefjaarverslag p. 10'),
    ('R8-F2', None, 'Proefjaarverslag p. 10 onder Minderheidsbelangen'),
    ('R8-F2-met-komma', None, 'Proefjaarverslag p. 10, onder Minderheidsbelangen'),
]
fouten = 0
for naam, betabron, evbron in gevallen:
    env, data = rapportproef(alleen_netto=False)
    env.snapshot = _balans_met_tekorten(env.snapshot, BETA, EV)
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.dossier.evidence.snapshot.return_value = env.snapshot
    data.pop('ev_posten')
    antwoorden = {EV: {'waarde': 12000, 'reden': '12 duizend euro in de balans', 'bron': evbron}}
    antwoorden[BETA] = (
        {'waarde': Decimal('0.71'), 'reden': 'Sectorgemiddelde', 'bron': betabron}
        if betabron else {'reden': 'Geen vergelijkbare sector in het snapshot'}
    )
    data['ontbrekende_invoer'] = antwoorden
    env.uitvoer = [data]
    env.voer_uit()
    uitkomst = {'geval': naam, 'beta_bron': betabron, 'ev_bron': evbron,
                'gelezen_beta_bron': _documentplaats(betabron) if betabron else None,
                'gelezen_ev_bron': _documentplaats(evbron)}
    if env.opdracht.run_id:
        run = env.dossier.analytics.toon(env.opdracht.run_id)
        detail = analyse_in_dossier(env.dossier, run.id)
        rapport = schema8(replace(rapportinvoer(), run=run, snapshot=env.snapshot, aanbeveling=None))
        uitkomst.update(status=env.opdracht.status, aanvullingen=sorted(detail.aanvullingen),
                        eigenvermogenskosten=detail.eigenvermogenskosten,
                        minderheidsbelangen=detail.aanvullingen.get(EV, {}).get('waarde'),
                        advies=rapport['advice'])
        goed = (set(detail.aanvullingen) == {EV}
                and detail.aanvullingen[EV]['waarde'] == 12000
                and detail.eigenvermogenskosten is None and rapport['advice'] == 'GEEN OORDEEL')
    else:
        uitkomst.update(status=env.opdracht.status, reden=env.opdracht.reden, advies=None)
        goed = False
    uitkomst['verwacht_gedrag'] = goed
    fouten += not goed
    print(json.dumps(uitkomst, ensure_ascii=False, default=str))
print(json.dumps({'gevallen': len(gevallen), 'afwijkingen': fouten}))
raise SystemExit(1 if fouten else 0)
```

## Kleinste gerichte vervolgstap

1. Maak het onderscheid expliciet tussen een geldige verwijzing en een inhoudelijk
   onderbouwde schatting. Bepaal de toelating met de al meegegeven snapshotgegevens;
   een tekstfilter of een extra lijst ontkenningen kan die afleiding niet bewijzen.
2. Gebruik bestaande gestructureerde brongegevens waar die beschikbaar zijn. Laat
   schrijfwijze en toelichting de identiteit van een geldige verwijzing niet bepalen.
3. Vervang het misleidende positieve bètageval in de bestaande test door een werkelijk
   onderbouwde schatting. Behoud daarnaast het onbewezen geval en de twee gelijkwaardige
   paginaverwijzingen uit deze proef als bewijs voor de bronregels.

Dit historische onderzoek voerde geen reparatie uit en startte geen nieuwe Loop.
Het latere herstel en de grenzen daarvan staan in [het reparatieverslag](report.md).
