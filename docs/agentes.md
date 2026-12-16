# herdr y otros agentes

## Requisito: herdr

El capataz solo funciona sobre [herdr](https://herdr.dev), que da los tabs, los panes y los estados (`idle`, `working`, `blocked`, `done`). Sin herdr dice `NO ARRANCO`.

- **Versión probada**: herdr **0.9.5**, Python 3.12 (solo biblioteca estándar), `git`; `gh` solo para el módulo `pr`. Sistema: macOS. Otras versiones o sistemas, sin probar.
- **Comandos de herdr que usa**: `herdr agent list`, `agent get`, `agent read` (`--source recent-unwrapped|visible`, `--format ansi`, `--lines`), `agent prompt` (`--wait`, `--timeout`),
  `agent start` (`--kind`, `--pane`, `--timeout`), `agent focus`; `herdr tab list|create|rename`. Para esperar a un agente, `agent wait --until idle|done|blocked`.
- Variables de herdr que lee: `HERDR_PANE_ID` (cuál eres tú) y `HERDR_WORKSPACE_ID`.

## Solo se habla con los tabs, por herdr

El capataz nunca toca los archivos ni los procesos de un agente: lee su pantalla (`agent read`), su estado (`agent list/get`) y, con el sí del dueño, le escribe (`agent prompt`).
Cualquier agente que herdr detecte aparece en la pasada. `herdr agent start --kind` acepta, en 0.9.5, los que imprime `herdr agent start --help`
(entre ellos claude, codex, gemini, cursor, opencode, copilot, amp y devin).

## La tabla «comando por agente»

Lo que se le manda a un agente (guardar, salir, retomar…) es propio de ese agente. Cada perfil lo declara:

```
comando.claude.guardar: <comando que guarda el trabajo>
comando.claude.salir: /exit
comando.claude.retomar: <comando que devuelve un texto para retomar>
comando.claude.limpiar: /clear
```

- **Sin fila para un agente → solo lectura**: se lee y se lista, pero no se le escribe, no se reinicia y no se rota (`puede`, `permite`, `comando` dicen NO y por qué).
- **Con fila incompleta**: `rotar` exige guardar, salir y retomar; `reiniciar`, guardar, limpiar y retomar.

## Qué está probado

| | Estado |
|---|---|
| Claude (Claude Code) con herdr 0.9.5 en macOS: lectura de estado y pantalla, detección de modal y de caja de entrada, `puede`, tabla de comandos | probado en uso real y con herdr falso en las pruebas |
| Rotación completa de punta a punta con herdr real | **sin probar** (cada paso por separado sí, con herdr falso) |
| Codex (codex-cli 0.165.0, 2026-12-15, prueba corta de solo lectura): herdr lo detecta como `codex`; estados `blocked` (modales de arranque «actualización» y «confiar en la carpeta»), `idle` y `done`; `agent prompt --wait` y `agent read` funcionan; `ctrl+c` termina el agente | **funcionó**, con un solo prompt de lectura |
| Codex: barra de contexto, modal de permisos, caja de entrada, comandos de guardar/salir/retomar, rotación | **sin probar**: no hay fila `comando.codex.*` y por tanto el capataz lo trata como solo lectura |
| Cualquier otro agente | **sin probar**: ni la barra de contexto, ni la detección de modal ni la de caja de entrada están hechas para su pantalla; el núcleo falla hacia «no escribo» |
| herdr en Linux o en un servidor remoto | **sin probar** |

Cuando pruebes otro agente, anota aquí lo que funcionó, lo que no y lo que quedó sin probar, con versiones y fecha.
