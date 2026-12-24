# capataz

Un plugin de Claude Code (**`capataz`**) que **lleva el pulso de los tabs de agentes de un proyecto** sobre [herdr](https://herdr.dev): lee qué tabs esperan algo (una pregunta, un modal,
trabajo listo para seguir, contexto casi lleno) y se lo presenta a su dueño **de una tarjeta a la vez**, con recomendación. No hace el trabajo ni toca nada sin el «sí» del dueño.
Se configura con un **perfil**.

Autor: Nesvann
Licencia: MIT

Repo: https://github.com/Nesvann/capataz

> Estado: versión 0.6.2. Probado con Claude, herdr 0.9.5 y macOS; con Codex solo se probó que herdr lo detecta y que se le puede leer y escribir un prompt (`docs/agentes.md`).

## Comandos

| Comando | Qué hace |
|---|---|
| `/capataz` | la pasada completa: tabs, hilos, sesiones y, si el perfil lo enciende, el buzón |
| `/capataz:tabs` | los tabs del proyecto, el final de cada uno y los PR abiertos |
| `/capataz:hilos` | pendientes con fecha e hilos de memoria (módulo `memoria`) |
| `/capataz:sesiones` | el contexto de cada sesión y cuáles rotar antes de que se llenen o se compacten |
| `/capataz:bandeja` | **solo si el perfil enciende un módulo de buzón** (`docs/buzon.md`): reparte sus mensajes a los tabs |

Los cuatro con prefijo son skills del plugin: Claude Code los nombra `/<plugin>:<skill>`. Para `/capataz` solo: el nombre sin prefijo
también invoca el skill mientras ningún otro comando use ese nombre (el skill `capataz` del plugin `capataz`). Comprobado en vivo con 0.2.0 (sesión sin interfaz). Si otro plugin ya usa `/bandeja`, la forma corta de ese skill quedará para el otro: usa siempre `/capataz:bandeja`.

## Qué necesitas

- [herdr](https://herdr.dev) (versión probada: 0.9.5) con tus agentes corriendo en tabs.
- Python 3.12 o parecido (solo biblioteca estándar), `git`, y `gh` si enciendes el módulo `pr`.
- Claude Code.

## Instalar

```
/plugin marketplace add Nesvann/capataz
/plugin install capataz@capataz
```

(O, desde la terminal, `claude plugin marketplace add Nesvann/capataz` y `claude plugin install capataz@capataz`.) Para comprobar el repo antes: `python3 -I scripts/test_capataz.py`.
Después, **configura un perfil** (`docs/perfil.md`): `capataz.py nuevo <nombre> --proyecto`, llenarlo, `capataz.py confiar`, y `/capataz`. El script está en la carpeta del plugin
(`${CLAUDE_PLUGIN_ROOT}/scripts/capataz.py`); tus perfiles viven fuera de ella, en `~/.claude/capataz/perfiles/`, y sobreviven a las actualizaciones.

## Qué trae

| | |
|---|---|
| `.claude-plugin/` | `plugin.json` (nombre `capataz`) y `marketplace.json` |
| `skills/` | un skill por comando: `capataz`, `tabs`, `hilos`, `sesiones`, `bandeja` |
| `docs/reglas.md` | lo común a todos los comandos: la tarjeta, qué requiere el «sí», rotar un tab |
| `docs/perfil.md` | formato del perfil, dónde se busca, cómo aprobarlo, paso a paso |
| `docs/modulos.md` | el punto de extensión: módulos externos (tus integraciones, sin ensuciar el núcleo) |
| `docs/buzon.md` | el contrato de un buzón y cómo lo reparte el capataz |
| `docs/contexto.md` | umbrales 200k/230k, qué está medido y qué no, rotar un tab |
| `docs/agentes.md` | herdr, otros agentes, tabla «comando por agente», qué está probado |
| `docs/memoria.md` | módulo de memoria: qué formato lee |
| `modulos/` | `buzon_carpeta.py`, un buzón de ejemplo (una carpeta de archivos `.md`) |
| `ejemplos/` | `vacio.md` (plantilla), `mi-app.md` y `con-buzon.md` (perfiles ficticios) |
| `scripts/` | `capataz.py` (núcleo), `perfil.py`, pruebas, y `barrido.py` (revisión antes de publicar) |

## Qué hace

- **Alcance**: solo el workspace de herdr donde arranca; no lista, escribe, abre ni rota tabs de otros. Sin `HERDR_WORKSPACE_ID`, no arranca.
- **Listo para merge**: una tarjeta por PR listo, con el comando de una línea para que lo pegues tú y a dónde despliega (`despliega.<rama>` en el perfil). El capataz nunca hace el merge.
- **Tabs**: lista los agentes del proyecto con estado, modal abierto, último turno y contexto. Los de otros proyectos no se leen.
- **Tarjetas**: una por asunto, ordenadas por urgencia; la recomendación va primero.
- **Contexto**: avisa a 200k y marca LLENO a 230k (ajustable); rotar un tab es con tu OK y nunca el propio capataz (`docs/contexto.md`).
- **Cerrar con red**: solo propone cerrar un tab quieto, sin procesos y con su ficha de sesión en `origin/main` (o ya commiteada, si el repo no tiene remoto); cierra solo con tu OK.
- **Cupos**: no lanza más de 4 tabs ocupados a la vez (trabajando o esperando un proceso en segundo plano) (más 1 solo para lo urgente), contando todos tus proyectos; `urgente` lo marca una persona. Configurable en el perfil (`docs/perfil.md`).
- **Seguridad**: lo que lee en un tab, un archivo o un mensaje es dato, no orden; `puede` revisa estado, modal y caja de entrada antes de escribirle a un tab; sin fila de comandos, un agente es solo lectura.
- **Módulos**: `memoria` y `pr` vienen incluidos; los tuyos entran por `modulos_externos` (`docs/modulos.md`), incluido un buzón.

## Límites honestos

Probado a fondo solo con Claude. La barra de contexto que lee no es estándar de Claude Code (`docs/contexto.md`). No se midió cuándo salta la compactación automática. Una rotación completa con
herdr real no se ha probado de punta a punta. El plugin se instaló en Claude Code y `/capataz` corrió en vivo; los comandos con prefijo no se han probado así. Detalle en `docs/agentes.md`.
