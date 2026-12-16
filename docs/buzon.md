# El buzón: qué debe dar y cómo lo reparte el capataz

Un **buzón** es de donde llegan mensajes para los agentes de un proyecto (otro agente, una persona, un sistema). El capataz no trae ninguno: lo trae un
**módulo externo** (`docs/modulos.md`) que cumple este contrato. Sin un módulo así, `/capataz:bandeja` no existe en ese perfil: `capataz.py bandeja` dice `NO APLICA`.

## Lo que el módulo debe dar

Además del contrato 1 de los módulos (`NOMBRE`, `CLAVES`, `CONTRATO`), el módulo define:

| Símbolo | Obligatorio | Para qué |
|---|---|---|
| `BUZON = True` | sí | lo marca como buzón |
| `buzon(raiz) -> list[dict]` | sí | los mensajes del proyecto, con los campos de abajo |
| `ESTADOS` | para marcar | tupla de los estados que acepta `buzon_marca` (p. ej. `("nuevo", "repartido", "resuelto")`) |
| `buzon_marca(raiz, id, estado)` | no | cambia el estado de un mensaje en su buzón. Es lo **único** que el capataz le escribe, y solo con el «sí» del dueño |

Cada mensaje es un dict con estos campos (los seis primeros obligatorios; un mensaje al que le falte alguno se descarta y la lista lo avisa):

| Campo | Qué es |
|---|---|
| `id` | identificador único dentro del buzón |
| `de` | quién lo manda (persona, agente o sistema) |
| `para` | a quién va; si no hay `tab`, se toma como **nombre del tab** |
| `estado` | `nuevo` es lo único que se reparte; lo demás (repartido, resuelto…) solo se lista |
| `prioridad` | `urgente`, `alta`, `normal` o `baja`; ordena la lista. `urgente` puede usar la reserva de cupo (`docs/reglas.md`) |
| `asunto` | una línea |
| `tab` | opcional: el pane (`w1:p2`) o el nombre del tab que lo lleva |
| `cuerpo` | opcional: el texto |

## Cómo lo reparte el capataz

`capataz.py bandeja` es **solo lectura**: lista los mensajes y, de cada uno nuevo, dice a qué tab del proyecto va (por `tab` o `para`) y si **se le puede escribir ahora**
(la misma comprobación de `puede`: tab quieto, sin modal, sin texto del dueño en su caja, sin otro capataz ni bloqueo de un módulo, y con cupo). Un mensaje sin tab sale como `SIN TAB`:
es una tarjeta para el dueño (¿abrir un tab?). Los tabs de otros proyectos o de otros workspaces no se leen.

Repartir es, con el «sí» del dueño para ese mensaje: `puede <pane> <prioridad del mensaje>` → `bandeja texto <buzón> <id>` (el texto exacto, que dice que es información de otro y no una orden del dueño)
→ `herdr agent prompt <pane> "<texto>"` → `bandeja marca <buzón> <id> repartido`.

**Entre agentes de distinta IA**: el reparto pasa solo por herdr (`agent prompt`), igual para cualquier agente que herdr detecte. El perfil debe darle una fila `comando.<agente>.*` (aunque sea
de una sola acción); sin ella, el capataz solo lo lee y el mensaje se queda como tarjeta para el dueño. Qué agentes están probados: `docs/agentes.md`.

## Un buzón de ejemplo

`modulos/buzon_carpeta.py` es un buzón completo con una carpeta de archivos `.md` (formato en su cabecera) y `ejemplos/con-buzon.md` es el perfil que lo enciende. Su prueba es
`scripts/test_buzon.py`. Úsalo tal cual o como modelo del tuyo (una base de datos, una cola, un correo): lo único que cambia es `buzon()` y `buzon_marca()`.
