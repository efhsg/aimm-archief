# Beveiliging

- Single-user toegang, sleutel, cookies en Origin: [implementatieplan §6](../../project/aimm_implementation_plan.md#6-single-user-toegang-fase-1b).
- Configuratie en geheimen: [implementatieplan §5](../../project/aimm_implementation_plan.md#5-docker-dependencies-en-configuratie).
  `.env` staat buiten Git; `.env.example` bevat geen echte waarden.
- Geen geheimen in commits, logs, `artifacts/`, buildcontext of browserbundel.
- Test niet tegen `aimm-dev`; die instantie bevat echte data.
- Een PromptManager-worktree krijgt van de hoofdmap alleen de EODHD-sleutel
  (`.promptmanager/compose-setup.sh`); zoeken en importeren kosten daar dus echte credits.
