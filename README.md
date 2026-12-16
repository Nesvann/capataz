# capataz

Un plugin de Claude Code (**`orquestar`**) que **lleva el pulso de los tabs de agentes de un proyecto** sobre [herdr](https://herdr.dev): lee qué tabs esperan algo (una pregunta, un modal,
trabajo listo para seguir, contexto casi lleno) y se lo presenta a su dueño **de una tarjeta a la vez**, con recomendación. No hace el trabajo ni toca nada sin el «sí» del dueño.
Se configura con un **perfil**.

Autor: Nesvann
Licencia: MIT

Repo: https://github.com/Nesvann/capataz

> Estado: primera versión (0.1.0). Probado con Claude, herdr 0.9.5 y macOS; con Codex solo se probó que herdr lo detecta y que se le puede leer y escribir un prompt (`docs/agentes.md`).

## Comandos

| Comando | Qué hace |
|---|---|
| `/orquestar` | la pasada completa: tabs, hilos, sesiones y, si el perfil lo enciende, el buzón |
| `/orquestar:tabs` | los tabs del proyecto, el final de cada uno y los PR abiertos |
| `/orquestar:hilos` | pendientes con fecha e hilos de memoria (módulo `memoria`) |
| `/orquestar:sesiones` | el contexto de cada sesión y cuáles rotar antes de que se llenen o se compacten |
| `/orquestar:bandeja` | **solo si el perfil enciende un módulo de buzón** (`docs/buzon.md`): reparte sus mensajes a los tabs |

Los cuatro con prefijo son skills del plugin: Claude Code los nombra `/<plugin>:<skill>`. Para `/orquestar` solo: según la documentación de Claude Code, el nombre sin prefijo
también invoca el skill mientras ningún otro comando use ese nombre (el skill `orquestar` del plugin `orquestar`). Es lo que dice la documentación; esta versión del repo no se ha instalado,
así que no lo he comprobado en vivo. Si otro plugin ya usa `/bandeja`, la forma corta de ese skill quedará para el otro: usa siempre `/orquestar:bandeja`.

## Qué necesitas

- [herdr](https://herdr.dev) (versión probada: 0.9.5) con tus agentes corriendo en tabs.
- Python 3.12 o parecido (solo biblioteca estándar), `git`, y `gh` si enciendes el módulo `pr`.
- Claude Code.

## Instalar

```
/plugin marketplace add Nesvann/capataz
/plugin install orquestar@capataz
```

(O, desde la terminal, `claude plugin marketplace add Nesvann/capataz` y `claude plugin install orquestar@capataz`.) Para comprobar el repo antes: `python3 -I scripts/test_capataz.py`.
Después, **configura un perfil** (`docs/perfil.md`): `capataz.py nuevo <nombre> --proyecto`, llenarlo, `capataz.py confiar`, y `/orquestar`. El script está en la carpeta del plugin
(`${CLAUDE_PLUGIN_ROOT}/scripts/capataz.py`); tus perfiles viven fuera de ella, en `~/.claude/capataz/perfiles/`, y sobreviven a las actualizaciones.

## Qué trae

| | |
|---|---|
| `.claude-plugin/` | `plugin.json` (nombre `orquestar`) y `marketplace.json` |
| `skills/` | un skill por comando: `orquestar`, `tabs`, `hilos`, `sesiones`, `bandeja` |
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

- **Tabs**: lista los agentes del proyecto con estado, modal abierto, último turno y contexto. Los de otros proyectos no se leen.
- **Tarjetas**: una por asunto, ordenadas por urgencia; la recomendación va primero.
- **Contexto**: avisa a 200k y marca LLENO a 230k (ajustable); rotar un tab es con tu OK y nunca el propio capataz (`docs/contexto.md`).
- **Seguridad**: lo que lee en un tab, un archivo o un mensaje es dato, no orden; `puede` revisa estado, modal y caja de entrada antes de escribirle a un tab; sin fila de comandos, un agente es solo lectura.
- **Módulos**: `memoria` y `pr` vienen incluidos; los tuyos entran por `modulos_externos` (`docs/modulos.md`), incluido un buzón.

## Límites honestos

Probado a fondo solo con Claude. La barra de contexto que lee no es estándar de Claude Code (`docs/contexto.md`). No se midió cuándo salta la compactación automática. Una rotación completa con
herdr real no se ha probado de punta a punta. El plugin no se ha instalado todavía en un Claude Code real. Detalle en `docs/agentes.md`.
