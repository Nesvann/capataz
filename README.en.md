# capataz (short English summary)

A Claude Code plugin (**`orquestar`**) that **keeps the pulse of the agent tabs of one project** on top of [herdr](https://herdr.dev): it reads which tabs are waiting on something (a question, a modal, work
ready to continue, nearly-full context) and shows the owner **one card at a time** with a recommendation. It never does the work or touches anything without the owner's explicit yes.
Everything project-specific lives in a **profile** (`<project>/.claude/capataz.md`, `~/.claude/capataz/perfiles/<name>.md`, or `ejemplos/`); a project profile must be approved with `capataz.py confiar`.

Author: Nesvann
License: MIT

- Commands: `/orquestar` (full pass), `/orquestar:tabs`, `/orquestar:hilos` (dated pending items and memory threads), `/orquestar:sesiones` (context of each session and rotation before it fills up or compacts), `/orquestar:bandeja` (only if the profile enables a mailbox module).
- Requires herdr (tested: 0.9.5), Python 3.12 stdlib, git; `gh` for the optional `pr` module. macOS tested.
- Tested only with Claude. Other agents supported by `herdr agent start --kind` are listed read-only unless the profile has a command row for them (`docs/agentes.md`).
- Context warnings at 200k (`AVISO`) and 230k (`LLENO`), configurable; rotating a tab always needs the owner's OK. How the context is read (a status-bar regex) and what was *not* measured: `docs/contexto.md`.
- Your own integrations plug in as external modules (`docs/modulos.md`), a mailbox included (`docs/buzon.md`, with a working folder-of-files example). Docs are in Spanish.
- Install: `/plugin marketplace add Nesvann/capataz`, then `/plugin install orquestar@capataz`; then `python3 scripts/capataz.py nuevo <name> --proyecto`.
