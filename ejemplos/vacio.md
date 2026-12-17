---
# Perfil en blanco. Cópialo con `capataz.py nuevo <nombre>` (a ~/.claude/capataz/perfiles/<nombre>.md)
# o con `capataz.py nuevo <nombre> --proyecto` (a <proyecto>/.claude/capataz.md) y llena lo que necesites.
# Sin alcance (raiz o contenedor) nunca se elige solo: hasta que lo llenes, este archivo no hace nada.
nombre: vacio
#
# Alcance: pon UNA de las dos (en un perfil de proyecto, .claude/capataz.md, no se escribe: la raíz es el proyecto).
# raiz: ~/code/mi-proyecto            # un proyecto exacto (su repo, sus worktrees y sus subcarpetas)
# contenedor: ~/code                  # una carpeta cuyos hijos directos son proyectos
#
# Módulos que trae el núcleo: memoria (pendientes y planes en memory/, formato de docs/memoria.md) y pr (gh pr list).
# Sin módulos solo corre el núcleo: tabs, tarjetas, contexto, rotar.
# modulos: memoria, pr
# memoria.dir: memory                 # carpeta de la memoria dentro del proyecto
#
# Módulos externos (tuyos o de un tercero): ver docs/modulos.md. Código que se ejecuta: solo los carga un perfil tuyo o aprobado.
# modulos_externos: ~/.claude/capataz/modulos/mi-modulo.py
# modulo.mi-modulo.clave: valor
#
# Qué se le escribe a cada agente. SIN FILA para un agente, el capataz lo lee y lo lista, pero no le escribe, no lo
# reinicia ni lo rota. Acciones: guardar, salir, retomar, limpiar. Nombres de agente: los de `herdr agent list` (campo agent).
# Probado solo con claude; cualquier otra fila es tuya y está sin probar.
# comando.claude.guardar: <comando que guarda el trabajo>
# comando.claude.salir: /exit
# comando.claude.retomar: <comando que devuelve un texto para retomar>
# comando.claude.limpiar: /clear
#
# Cupos: cuántos tabs lanza a trabajar a la vez (cuenta todos tus proyectos). Sin estas claves rigen 4 + 1 para urgentes.
# tabs.activos: 4
# tabs.reserva_urgente: 1
# tabs.abiertos: 8                    # sin la clave no bloquea; la pasada solo avisa desde 8
# maquina.libre_gb: 4                 # no abre tabs con menos memoria libre
#
# A dónde despliega un merge a cada rama (sale en la tarjeta «listo para merge»; sin esto dice SIN DECLARAR).
# despliega.develop: sandbox
# despliega.master: staging→producción
# despliega.mi-proyecto@main: producción directo
#
# Que el cupo de tabs solo avise (si ya frenas lo pesado por otro lado).
# tabs.cupo: aviso
#
# Vigilantes tuyos que no deben ocupar cupo mientras corren (los servidores de desarrollo de siempre ya no cuentan).
# segundo_plano.no_cuenta: mi-vigilante.py
#
# Contexto (miles de tokens). Se vigila siempre; esto solo cambia los umbrales (por omisión 200 y 230, pensados para una
# ventana de 1000k) y cómo se lee la barra de estado (grupo 1 = k usados, grupo 2 opcional = ventana en k).
# contexto.aviso: 200
# contexto.lleno: 230
# contexto.patron: Context:\s*\[[^\]\n]*\]\s*(\d+)k/(\d+)k
#
# Hilo: regex con UN grupo = apodo del hilo, para reconocerlo en lo que escribe un tab (por omisión «🧵 Hilo: <apodo>»).
# hilo.marca: ^Hilo: ([a-z0-9-]+)
---
# Reglas propias de este proyecto

Escribe aquí, en pocas líneas, lo que el capataz debe saber de ESTE proyecto y no de los demás: qué no es tarjeta,
qué es producción, a quién no se le escribe. La pasada imprime este texto al principio.
