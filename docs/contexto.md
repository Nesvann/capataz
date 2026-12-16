# Límites de sesión y contexto

El capataz vigila cuánto contexto lleva cada tab y propone **rotarlo** antes de que se compacte solo. Rotar es siempre con el OK del dueño, por tab.

## Umbrales

| Marca | Por omisión | Qué significa |
|---|---|---|
| `AVISO` | **200k** tokens | aviso temprano: hay margen para terminar lo que hace y rotarlo con calma |
| `LLENO` | **230k** tokens | rótalo ya |

Se cambian con `contexto.aviso` y `contexto.lleno` en el perfil (en miles de tokens, `aviso` < `lleno`).

## Qué está medido y qué no

- **Medido (por quien escribió esto)**: en su uso, un tab pasó de 230k sin que nadie avisara; de ahí salen los 230k. La barra de estado que usa decía `Nk/1000k`, o sea una ventana de 1000k.
- **No medido en este repo**: cuándo salta la compactación automática. Quien lo escribió reporta que salta cerca del 1% restante de la ventana, mucho antes del
  límite real de lo que cabe; **esto es lo que dice, no algo que este repo haya medido**. Si importa para ti, mídelo en tu setup.
- Los umbrales suponen una ventana de 1000k. Si la tuya es menor, ajústalos: el capataz avisa (`CONFIGURACIÓN: …`) cuando `contexto.lleno` no es menor que la ventana que lee de la barra.

## La barra de estado (supuesto importante)

El capataz lee el contexto de **lo que muestra la pantalla del tab**, con una regex: por omisión `Context:\s*\[[^\]\n]*\]\s*(\d+)k/(\d+)k`, o sea una línea del tipo
`Context: [███░░░] 241k/1000k`, o un campo de la barra como `Model: … | Ctx: 243.4k | …` (debe ir entero entre
separadores `|`; una frase que mencione «Ctx:» no cuenta, y esta forma no trae la ventana). **Esa barra no es estándar de Claude Code**: la pinta una línea de estado configurable (en el entorno de quien lo escribió, la herramienta de
status line `ccstatusline`). Si tu barra es otra, pon `contexto.patron` (grupo 1 = k usados, grupo 2 opcional = ventana). Si no hay barra, no hay aviso (y no hay error); de agentes que no son Claude, tampoco se lee (no probado).

## Rotar un tab

Solo con el OK del dueño **para ese tab**, con el tab `idle`/`done`, sin pregunta ni modal pendiente y sin shell ni monitor en segundo plano (morirían con la sesión), y con una fila de
comandos (`guardar`, `salir`, `retomar`) para ese agente en el perfil. **Sin fila, solo avisa.** Nunca se rota al propio capataz: si el `LLENO` es él, se lo dice al dueño.

1. Checkpoint: el comando `guardar` del agente.
2. Pide el texto para retomar: el comando `retomar`; se lee. Si no queda nada por retomar, el trabajo terminó y no se rota.
3. Salir: el comando `salir`; esperar a que el pane salga de `herdr agent list`.
4. `herdr agent start <nombre> --kind <agente> --pane <pane>` con un nombre saneado (`capataz.py nombre "<label>"`: letras minúsculas, sin espacios, ≤32 caracteres, empieza con letra). Si da `agent_pane_busy` (la shell aún no está lista), reintenta en el mismo pane.
5. Pega el texto para retomar.

`capataz.py permite rotar <pane>` verifica la fila de comandos; `capataz.py comando <pane> guardar|salir|retomar` da el comando exacto. Reiniciar en el mismo tab sin salir (`guardar`, `limpiar`, `retomar`) es la alternativa: `permite reiniciar`.

**No probado de punta a punta con herdr real**: una rotación completa. Los pasos están probados por separado y con herdr falso.
