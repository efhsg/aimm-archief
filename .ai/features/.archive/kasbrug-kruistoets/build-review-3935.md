# Build — herstel Review #3935

29 november 2026. Gerichte tekstcorrecties; geen wijziging aan rekenlogica of spec.

| Bevinding | Herstel en bewijs |
|---|---|
| R3-F1 | `scripts/verify-ahold-keten-live.sh` vermeldt bij de kasbrug-run-URL nu ‘klik Rapport maken’, overeenkomstig de geaccepteerde eigenaarstest. De gewijzigde uitvoerregel is gelezen; shellsyntaxcontrole slaagt. De live-uitvoer is niet opnieuw uitgevoerd. |
| R3-F2 | `backend/src/aimm/application/rapport_schema.py` benoemt voor v7 gerealiseerd uit het snapshot (F), Basis J1 uit de run (M) en kasbuffer uit het Basispad (M). V6 behoudt de bestaande voetnoot. De bestaande kasblokken-proef verwacht deze tekst en behoudt alle kasbuffercontroles en beide dividendgrondslagen. De hieronder beschreven PDF-proef leest de nieuwe voetnoot op p. 4. |

## Uitgevoerde controles

- `cd backend && uv run --locked pytest tests/test_rapport.py tests/test_kasbrug.py -q`: exit 0, 103 geslaagd. Log: `artifacts/review-3935-targeted.log`.
- `sh -n scripts/verify-ahold-keten-live.sh`: exit 0.
- `git diff --check`: exit 0.
- `cd backend && uv run --locked ruff check src/aimm/application/rapport_schema.py` en `uv run --locked ruff format --check src/aimm/application/rapport_schema.py`: beide exit 0.
- `PYTHONPATH=backend/src uv run --project backend --locked --with pypdf python -` met de gelezen bestaande proef `artifacts/kasbrug-realistisch.py`, aparte uitvoerpaden en een extra assertie op de volledige voetnoot: exit 0. Vier scenario’s, vier modeljaren, H=3; opgeslagen uitvoer via schema8 naar PDF en uitgelezen tekst. De definitie op p. 2 en p. 4, kasbrugrijen, statusduiding en de volledige nieuwe voetnoot op p. 4 slagen. Log: `artifacts/review-3935-pdf.log`; PDF: `artifacts/review-3935-kasbrug.pdf`; tekst: `artifacts/review-3935-kasbrug.txt`. Dit is een synthetische proef op Ahold-schaal, geen nieuwe live-broncontrole.

## Grenzen

De brede controles en volledige live-kasblokkenproef blijven aan de server volgens de opdracht. De eerste aanvullende PDF-pogingen konden geen tekst uitlezen door ontbrekende `pypdf` respectievelijk `pdftotext`; de uiteindelijke uitvoering gebruikte tijdelijk `--with pypdf`, zonder dependency- of lockfilewijziging.

Het genoemde `project/aimm_development_standards.md` ontbreekt. De aanwezige codestandaard en architectuurregels zijn gevolgd. Alleen de twee product-/proefbestanden hierboven en dit verslag zijn gewijzigd.
