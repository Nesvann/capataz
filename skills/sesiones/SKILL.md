---
name: sesiones
description: Contexto de las sesiones de un proyecto con el capataz — qué tabs de agentes tienen el contexto en aviso (200k) o lleno (230k) y cuáles se pueden rotar ya (guardar, salir y retomar) antes de que se llenen o se compacten solos, siempre con el OK del dueño por tab. Úsalo cuando el usuario diga "/capataz:sesiones", "cómo va el contexto", "rota los tabs llenos", "qué sesiones están por compactarse", "qué tab está lleno". Requiere herdr.
---

# /capataz:sesiones — el contexto de cada sesión y la rotación

Antes de nada lee **`${CLAUDE_PLUGIN_ROOT}/docs/reglas.md`** completo (la tarjeta, qué hace falta para actuar, rotar): rigen aquí igual que en `/capataz`. Desde la carpeta del proyecto corre primero `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/capataz.py perfil`; si dice `NO ARRANCO`, díselo al usuario y para.

1. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/capataz.py pasada sesiones`. Solo lee. Lista los tabs en `AVISO` o `LLENO` con `rotar ahora: SÍ|NO` y el motivo del NO (sin fila de comandos para ese agente, tab trabajando, modal abierto, sin cupo); dice cuántos tabs no se pueden medir (la barra de contexto no es estándar: `${CLAUDE_PLUGIN_ROOT}/docs/contexto.md`).
2. Cada tab en aviso o lleno es una tarjeta: «rotar X». `LLENO` primero; `AVISO` es margen para que termine y se rote con calma. **Siempre con el OK del dueño por tab**, dicho antes del primer paso.
3. Para rotar sigue «Rotar un tab» de `${CLAUDE_PLUGIN_ROOT}/docs/reglas.md`: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/capataz.py puede <pane>` (cupo) y `… permite rotar <pane>` dicen SÍ, los comandos salen de `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/capataz.py comando <pane> guardar|salir|retomar`, el nombre del agente nuevo de `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/capataz.py nombre "<label>"` calculado antes de salir. Si algo falla, para y díselo; no repitas el paso.
4. **Nunca el tuyo**: si el `LLENO` eres tú, díselo al dueño para que te relance en un tab nuevo. Un tab con shell o monitor en segundo plano, con modal o con una pregunta pendiente al dueño no se rota.
