# Herkomst Ahold-proefrecords voor review #3956

## Rasterinvoer

`ahold-raster-invoer.json` bevat alleen `resolved_input.waarden` uit de Ahold-EV/EBITDA-run
`05c4e988-c12a-4d12-bd82-6627c5b7e3f4` van de aangeleverde acceptatiedatabase (v8,
`verkoop`, multiple 6,36). SHA-256:
`907842b6252255726d47ed6f70b5c70b11c3726d9208ddca33b41b00510927f0`.
De kerntest geeft Tegenvaller expliciet hetzelfde pad als Negatief en behoudt zijn eigen
gewicht; de PDF-proef gebruikt de oorspronkelijke vier paden met P/FCFE en houdgrens uit.

## Historische voorpagina

De aangeleverde acceptatiedatabase bevatte vijf runs, alle met rekenversie 8, geen v6-record.
Daarom is volgens de spec een nieuw historisch proefrecord gemaakt. De volledige ongewijzigde
historische repository op `bf8241a8fe6457919e1b41378b73b02c44526c63` is uitgecheckt in een
geïsoleerde proefomgeving onder de gebonden worktree (`artifacts/.historical/v6`).
Eigen Compose-project: `aimm-r3956-v6`, eigen database en volumes, poorten 8612/18612.

Uitgevoerd vanuit die historische checkout:

```sh
PROMPTMANAGER_TASK_PATH=.ai/features/.archive/rapport-voorpagina \
  sh scripts/verify-ahold-keten-live.sh --acceptatie
```

Exit 0; log `artifacts/r3956-v6-console.log` in de huidige worktree, oorspronkelijk log
`artifacts/.historical/v6/artifacts/verify-ahold-keten-live-20261129T212125Z.log`.
Begin- en eindcontrole: historische HEAD gelijk en werkboom schoon. De keten herstelde
basisimport `9128462281a701d7` uit de bestaande bronmomentopname en produceerde zelf de runs
met de historische Analytics-code. Stap `voorpagina` controleerde de v6-run en vijf PDF-pagina's.

`ahold-voorpagina-v6.json.gz` is een gzip met mtime 0 van de rechtstreekse PostgreSQL-export
(`jsonb_pretty`) van deze ongewijzigde rijen: `analytics.runs`, het bijbehorende
`evidence.snapshots`, `securities.companies`, `securities.securities`, `securities.listings`,
en de volledige ongewijzigde ouderrijen (nodig voor de foreign key).

- Run: `ee097197-9a08-4da1-9acc-462e8e177fb7`.
- Aandeel: `2318331d-467c-4995-becf-a1d8c424e40d`.
- Rekenversie in zowel de rij als de uitvoer: 6.
- SHA-256 gzip: `fb13a4c55f039420637511e8f2ed8e4cf8821487a610c64c877b7736efdb343a`.
- SHA-256 uitgepakte JSON: `df79d858c6090348e30a62c85855ce791da25595643ffcc4721b4355fa4696a7`.

De v8-integratietest controleert de exporthash, importeert alle velden zonder wijziging,
vergelijkt de volledige opgeslagen rij met de export en toetst CLI-weigering (6 én 8),
HTTP-PDF zonder rasterpagina en de volledige rij vóór/na beide leesacties. Er wordt geen
v8-record meer omgelabeld voor deze compatibiliteitsproef.
