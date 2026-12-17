# Perfiles: cómo configurar el capataz

Todo lo que es de **tu** proyecto vive en un perfil. El núcleo no trae rutas, nombres ni cuentas de nadie.

## Paso a paso

1. Crea el perfil: `python3 scripts/capataz.py nuevo mi-app --proyecto` (queda en `<proyecto>/.claude/capataz.md`, dentro del repo) o
   `capataz.py nuevo mi-app` (queda en `~/.claude/capataz/perfiles/mi-app.md`, solo tuyo). No pisa uno existente.
2. Ábrelo y llena lo mínimo: el **alcance** (`raiz` o `contenedor`; en un perfil de proyecto no se escribe), los **módulos** (`modulos: memoria, pr`)
   y una **fila de comandos** para tu agente (`comando.claude.guardar|salir|retomar|limpiar`). Escribe abajo las reglas de tu proyecto en pocas líneas.
3. Valídalo: `python3 scripts/perfil.py <archivo>` (marca la línea de cada error) y `capataz.py perfil` (qué perfil se eligió, de qué nivel y archivo).
4. Si es un perfil de proyecto, apruébalo: `capataz.py confiar` te enseña el archivo completo y su hash; si lo leíste y quieres usarlo,
   `capataz.py confiar --acepto <12 caracteres del hash>`. Si el archivo cambia, hay que aprobarlo otra vez.
5. Corre `capataz.py pasada` desde la carpeta del proyecto.

## Dónde se busca (gana el primero que casa)

| Nivel | Archivo | Casa por | Confianza |
|---|---|---|---|
| 1 proyecto | `<proyecto>/.claude/capataz.md` (se busca subiendo desde la carpeta de trabajo y por el checkout principal de un worktree; nunca el de tu carpeta personal) | la carpeta que contiene `.claude/` | **hay que aprobarlo**: viene en el repo, que puede ser de un tercero |
| 2 usuario | `~/.claude/capataz/perfiles/<nombre>.md` | `raiz` o `contenedor`; si dos casan gana el alcance más profundo y un empate es error | tuyo |
| 3 ejemplo | `ejemplos/<nombre>.md` del skill | nunca solo; solo con `CAPATAZ_PERFIL=<nombre>` | tuyo |

`CAPATAZ_PERFIL=<nombre>` fuerza un perfil por nombre (busca en los tres niveles en ese orden). `CAPATAZ_PERFILES=<carpeta>` reemplaza al nivel 2 (útil en pruebas).

Un perfil de proyecto **sin aprobar** se lee solo como reglas y alcance: se ignoran `comando.*`, `tabs.*`, `maquina.*`, `despliega.*`, `segundo_plano.no_cuenta`, `modulos_externos` y `modulo.*`, y el capataz lo avisa
en la primera línea de la pasada. Motivo: ese archivo decide qué texto se le escribe a un agente y qué código se ejecuta.

## Formato

Un bloque `---` con `clave: valor` (líneas con `#` son comentarios) y, debajo, markdown libre con tus reglas. La pasada imprime las reglas al principio.

| Clave | Para qué |
|---|---|
| `nombre` | igual al nombre del archivo sin `.md` (niveles 2 y 3); opcional en el nivel 1 |
| `raiz: <ruta>` | un proyecto exacto: su repo, sus worktrees (aunque vivan fuera) y sus subcarpetas |
| `contenedor: <ruta>` | una carpeta cuyos hijos directos son proyectos |
| `modulos: a, b` | módulos que se encienden: `memoria`, `pr` y los de módulos externos |
| `modulos_externos: <ruta.py>, …` | archivos que se cargan como módulos (`docs/modulos.md`) |
| `modulo.<nombre>.<clave>` | configuración de un módulo externo; la valida el propio módulo |
| `comando.<agente>.<acción>` | qué se le escribe a ese agente. Acciones: `guardar`, `salir`, `retomar`, `limpiar`. Sin fila, el agente es de solo lectura (`docs/agentes.md`) |
| `tabs.activos` | tabs ocupados a la vez (trabajando, o quietos con un proceso en segundo plano), contando todos los proyectos de tu sesión de herdr (por omisión 4) |
| `tabs.reserva_urgente` | tabs de más que solo lo urgente puede usar (por omisión 1; 0 = ninguno) |
| `tabs.abiertos` | tope de tabs abiertos, en cualquier estado. Sin la clave no bloquea: la pasada solo avisa desde 8 |
| `maquina.libre_gb` | memoria libre mínima, en GB, para abrir un tab. Sin la clave no se mira; si no se puede medir, avisa y no frena |
| `despliega.<rama>` | a dónde despliega un merge a esa rama: `sandbox`, `staging→producción`, `producción directo` o `nada`. `despliega.<proyecto>@<rama>` manda para ese proyecto. Sin declarar, la tarjeta lo dice y no lo adivina |
| `tabs.cupo` | `bloquea` (por omisión) o `aviso`: pasar de `tabs.activos` se avisa y no frena |
| `segundo_plano.no_cuenta` | textos separados por coma; un proceso en segundo plano que los contenga no ocupa cupo (se suman a `http.server`, `vite`, `next dev`, `npm run dev`, `pnpm dev`, `yarn dev` y `tail -f`) |
| `contexto.aviso`, `contexto.lleno` | umbrales en miles de tokens (por omisión 200 y 230) |
| `contexto.patron` | regex para leer la barra de estado (grupo 1 = k usados, grupo 2 opcional = ventana) |
| `memoria.dir` | carpeta de la memoria dentro del proyecto (por omisión `memory`) |
| `hilo.marca` | regex con un grupo = apodo del hilo, para reconocerlo en lo que escribe un tab |

Una clave desconocida es un error, no se ignora: así un typo no pasa en silencio. Por eso, al estrenar claves nuevas (`tabs.*`, `maquina.*`),
**primero se actualiza el plugin y después se escriben en el perfil**: una versión vieja no arrancaría.

Los topes rigen aunque el perfil no los escriba, y en un perfil de proyecto sin aprobar se ignoran los suyos y rigen los de por omisión.

## Ejemplo de punta a punta (datos inventados)

```
mkdir -p ~/code/mi-app && cd ~/code/mi-app && git init
python3 ~/.claude/skills/capataz/scripts/capataz.py nuevo mi-app --proyecto
# editar .claude/capataz.md: modulos: pr ; comando.claude.guardar: /checkpoint ; …
python3 ~/.claude/skills/capataz/scripts/capataz.py confiar            # leer lo que enseña
python3 ~/.claude/skills/capataz/scripts/capataz.py confiar --acepto <hash>
python3 ~/.claude/skills/capataz/scripts/capataz.py pasada
```
