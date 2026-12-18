# capataz (short English summary)

A Claude Code plugin (**`capataz`**) that **keeps the pulse of the agent tabs of one project** on top of [herdr](https://herdr.dev): it reads which tabs are waiting on something (a question, a modal, work
ready to continue, nearly-full context) and shows the owner **one card at a time** with a recommendation. It never does the work or touches anything without the owner's explicit yes.
Everything project-specific lives in a **profile** (`<project>/.claude/capataz.md`, `~/.claude/capataz/perfiles/<name>.md`, or `ejemplos/`); a project profile must be approved with `capataz.py confiar`.

Author: Nesvann
License: MIT

- Commands: `/capataz` (full pass), `/capataz:tabs`, `/capataz:hilos` (dated pending items and memory threads), `/capataz:sesiones` (context of each session and rotation before it fills up or compacts), `/capataz:bandeja` (only if the profile enables a mailbox module).
- Requires herdr (tested: 0.9.5), Python 3.12 stdlib, git; `gh` for the optional `pr` module. macOS tested.
- Tested only with Claude. Other agents supported by `herdr agent start --kind` are listed read-only unless the profile has a command row for them (`docs/agentes.md`).
- Context warnings at 200k (`AVISO`) and 230k (`LLENO`), configurable; rotating a tab always needs the owner's OK. How the context is read (a status-bar regex) and what was *not* measured: `docs/contexto.md`.
- Scope: only the herdr workspace it was started in; it never lists, writes to, opens or rotates tabs of other workspaces, and refuses to run without `HERDR_WORKSPACE_ID`. Slot counting (only agent status) spans the whole herdr session.
- Closing: only proposed for a quiet tab with no background process whose session log is already in `origin/main` (or committed, if the repo has no remote); closing still needs the owner's OK.
- Ready to merge: one card per PR GitHub reports as mergeable, with a one-line command for the owner to paste and where it deploys (`despliega.<branch>` in the profile). The plugin never merges.
- Work limits: at most 4 tabs busy at once (working, or idle while a background process runs),  (plus 1 reserved for urgent work), counted across all your projects; `urgente` is set by a person, never by the agent. Configurable in the profile (`docs/perfil.md`).
- Your own integrations plug in as external modules (`docs/modulos.md`), a mailbox included (`docs/buzon.md`, with a working folder-of-files example). Docs are in Spanish.
- Install: `/plugin marketplace add Nesvann/capataz`, then `/plugin install capataz@capataz`; then `python3 scripts/capataz.py nuevo <name> --proyecto`.
