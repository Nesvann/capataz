# Memoria (módulo `memoria`)

Encendido con `modulos: memoria`. Es **solo lectura** y opcional: sin la carpeta de memoria se omite y el resto del capataz sirve igual (la pasada dice «no aplica»).

Lee un formato de memoria por archivos (un índice de pendientes y planes en una carpeta del proyecto, `memory/` por omisión; cámbiala con `memoria.dir`).
Lo que lee:

- `memory/_pendientes.md`: líneas `- [ ] texto — _id: p-xxxxxxxxxx_ — _revisar: AAAA-MM-DD_ — _relacionado: plan-x_ — _bloqueado: …_`, con encabezados `## Urgente / Alta / Media / Baja` para la prioridad
  («no urgente» y «poco urgente» no cuentan) o el campo `_prioridad: urgente_` en la línea.
  Un pendiente sale en la pasada si su fecha `_revisar` ya llegó o está a 2 días, si es urgente (con fecha o sin ella) o si un tab lo cita por su id.
- `memory/plans/*.md` con frontmatter `apodo:`, `status:` y, para hilos sin tab, `tipo: hilo-memoria` y una línea `Próxima acción:`.
- El hilo de un tab se reconoce por una marca en lo que escribió (por omisión `🧵 Hilo: <apodo>`; otra con `hilo.marca`).

Los worktrees leen la memoria del checkout principal, no su copia. No escribe nada en la memoria: crear, cerrar o mover un pendiente es del tab que lo lleva.
