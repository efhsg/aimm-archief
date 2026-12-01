# Symlinks in artifacts blokkeren worktreeverwijdering in PromptManager

- **Status** Open
- **Vastgelegd** 30 november 2026
- **Herkomst** AIMM, looprun 251, worktree 281, Compose-project `pm36-wt281-73c786`

## Symptoom

PromptManager liet de worktree van `delivery/run-251-volgmoment-model` staan nadat de branch was gemerged in `main`. Het bewaren van `artifacts/` strandde op `artifacts/volgmoment-model/pdf/test_pdf_zonder_aanbeveling_becurrent`. De melding luidde “Removal failed; the worktree was kept”, met als reden “only regular files can be preserved”.

## Oorzaak

De proef draaide pytest met `--basetemp` onder `artifacts/`. Pytest plaatste daar vier `*current`-symlinks naar gewone submappen met proefuitvoer. Eén symlink was genoeg om de archivering af te breken. Bij het handmatig verwijderen van de vier links bleven alle 71 gewone bestanden byte-identiek, geverifieerd met SHA-256. De uiteindelijke verwijdering van deze worktree is niet geverifieerd.

## Reproductie

1. Gebruik een geregistreerde, schone Compose-worktree waarvan de branch is gemerged en die via het Worktrees-paneel mag worden verwijderd.
2. Plaats een gewoon bestand `artifacts/proef/test0/rapport.txt` en maak daarnaast `artifacts/proef/testcurrent` als symlink naar `test0`. Houd de proefbestanden buiten versiebeheer.
3. Kies **Verwijderen** in het Worktrees-paneel. De fout treedt op als de archivering afbreekt op `testcurrent` en de worktree blijft staan.

## Gewenst gedrag

PromptManager bewaart gewone bestanden met hun relatieve paden. Het slaat symlinks onder `artifacts/` over zonder ze te volgen of over te nemen en toont hun relatieve paden bij de uitkomst. Zodra de archivering slaagt, gaat de normale verwijdering verder. Bij een kopieerfout op een gewoon bestand blijft de worktree behouden en toont PromptManager de oorzaak.

## Acceptatie

1. De interne maplink uit de reproductie wordt gemeld en overgeslagen. `rapport.txt` staat byte-identiek op het oorspronkelijke relatieve pad in het archief en de worktree wordt verwijderd.
2. Een symlink naar een bestand buiten de worktree wordt gemeld en overgeslagen. Zowel de link als de inhoud van het doel blijft buiten het archief.
3. Bij een geforceerde kopieerfout op `rapport.txt` meldt PromptManager de fout en blijft de worktree beschikbaar voor een nieuwe poging.
