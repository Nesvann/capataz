---
name: hilos
description: Pendientes con fecha e hilos de memoria de un proyecto con el capataz — los pendientes cuya fecha de revisar ya llegó o llega en 2 días, los que cita un tab, y los hilos de memoria (planes sin tab que esperan una fecha o a un tercero), cada hilo como UNA tarjeta con el lote entero. Úsalo cuando el usuario diga "/capataz:hilos", "qué pendientes vencen", "qué hilos tengo en fecha", "qué tengo vencido", "hilos de memoria". Requiere el módulo `memoria` en el perfil.
---

# /capataz:hilos — pendientes y hilos de memoria con fecha

Antes de nada lee **`${CLAUDE_PLUGIN_ROOT}/docs/reglas.md`** completo (la tarjeta, qué hace falta para actuar, rotar): rigen aquí igual que en `/capataz`. Desde la carpeta del proyecto corre primero `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/capataz.py perfil`; si dice `NO ARRANCO`, díselo al usuario y para.

1. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/capataz.py pasada hilos`. Solo lee. Si el perfil no enciende `memoria` o el proyecto no tiene carpeta de memoria, la sección dice «no aplica»: díselo y para (formato en `${CLAUDE_PLUGIN_ROOT}/docs/memoria.md`).
2. La salida trae `PENDIENTES VENCIDOS O A 2 DÍAS, Y LOS QUE CITA UN TAB` (los urgentes van primero, tengan o no fecha; con `VENCIDO hace N d`, `HOY`, `en N d`, el tab que lo lleva y si espera a alguien) y `HILOS DE MEMORIA EN FECHA`.
3. **Un hilo de memoria es una tarjeta**, no un pendiente por tarjeta: lee su plan (`Cómo se trabaja` dice quién lo destraba y qué se le ofrece al dueño) y propón el lote entero. Con su «sí», el lote va a un tab libre; al cerrarlo, cada pendiente se cierra con evidencia o se le mueve la fecha de revisar: uno sin fecha desaparece de esta vista.
4. Antes de la primera tarjeta lee completo lo suyo (la salida recorta los textos): el pendiente en el índice y, si hace falta, la ficha o el plan que cita. Un pendiente que **espera a un tercero** no baja de urgencia: si su fecha llegó, toca preguntar si contestaron.
5. Lo que el perfil diga que no es tarjeta no entra. Un mensaje con la cola (`Cola: N tarjetas · M pendientes vencidos o a 2 días`) y la primera tarjeta; después el `AskUserQuestion`.

No cierres ni cambies pendientes ni planes sin el «sí» del dueño para ese caso.
