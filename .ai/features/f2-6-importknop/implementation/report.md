# Herstelverslag F2.6 importknop — P1-F1

Deze stap herstelt de omzetcontrole in `scripts/import-dossier.mjs` voor spec-SHA-256
`03e384fa0787effb1bfce91a3c7160fc0be4f37eb08a590a38a681e050e232b2`.
Startversie: `195cfd3b1e124906d3cf4365c54d5a33cbd73b91`.

## Oorzaak en wijziging

De eerste lijstregel met tekst `netto_omzet` is een kalenderlacune: die somt ook
concepten op. De bestaande browseruitvoer bevat de juiste omzet verderop.
De controle kiest nu de bestaande toegankelijke naam van de combinatie voor
boekjaar 2025 met de voorgeschreven datums. Binnen die combinatie controleert
zij uitsluitend het ESEF-bedrag. Zowel de bestaande bedragweergave (inclusief
optionele nuldecimalen) als de numerieke waarde 92352000000 EUR worden getoetst.
Er vindt geen afronding of omzetting naar miljoenen plaats.

Gewijzigd: `scripts/import-dossier.mjs` en dit verslag. Geen productcode,
migratie, dependency, beschermd pad of todo gewijzigd. De geaccepteerde spec
behoudt haar SHA-256.

## Uitvoering

`sh scripts/verify-select.sh 195cfd3b1e124906d3cf4365c54d5a33cbd73b91`
selecteert alleen `sh scripts/check.sh` (exit 0). Die algemene controle en de
integratiesuite blijven volgens de lusregels bij de server.

`node --check scripts/import-dossier.mjs` en `git diff --check`: exit 0.
De uitvoering van de gerichte browsercontrole wordt hieronder vastgelegd.

Zelfcontrole: kalenderlacune, omzetrij en geneste bronregels nagelopen;
de locator gebruikt het bestaande aria-label en onderscheidt ESEF van EODHD.
