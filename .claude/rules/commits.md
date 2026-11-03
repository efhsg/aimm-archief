# Commit Message Format

Overgenomen uit PromptManager `.claude/rules/commits.md` (`a5301a57`). Weggelaten:
de PromptManager-testpoort. Committen en pushen: `/commit-push`.

## Prefixes

| Prefix | When |
|--------|------|
| `ADD:` | New features or functionality |
| `CHG:` | Changes to existing behavior |
| `FIX:` | Bug patches |
| `DEL:` | Code or functionality removed |
| `TXT:` | Text in code/templates changed, no functional changes |
| `REFACTOR:` | Code structure changed without changing behavior |
| `DOC:` | Documentation only |

## Rules

- Write messages in Dutch, like the existing history.

- Report staged, committed and pushed as separate observed states, using
  [execution-evidence.md](execution-evidence.md). A suggested message is not a commit.

- Keep messages concise (~70 characters)
- Description is imperative ("add" not "added")
- Body explains *why*, not *what* (optional)
- No `Co-Authored-By` or AI attribution in commits; `.githooks/commit-msg` refuses a
  message with a `Co-Authored-By:` line (active via `core.hooksPath`, see
  `workflow.md` → Branches en worktrees), and `/merge-deploy` refuses such a branch
