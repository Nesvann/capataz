# Módulos externos: el punto de extensión

El núcleo trae dos módulos (`memoria`, `pr`). Todo lo demás —lo que depende de TU infraestructura— se carga desde un archivo `.py` que el perfil
declara. Así el núcleo se queda público y genérico, y lo tuyo vive donde quieras (un repo privado, tu carpeta personal).

## Cómo se carga

```
modulos: memoria, mi-modulo
modulos_externos: ~/.claude/capataz/modulos/mi-modulo.py
modulo.mi-modulo.saludo: hola
```

- `modulos_externos` lista rutas de archivos (con `~` o absolutas). Solo un perfil **tuyo** (nivel 2 o 3) o un perfil de proyecto **aprobado** puede cargarlos:
  es código que se ejecuta.
- Un módulo **cargado** pero que no está en `modulos:` no corre. Uno en `modulos:` que nadie declaró es `NO ARRANCO`.
- Ruta inexistente, archivo que no importa, falta de `NOMBRE`/`CLAVES`/`CONTRATO`, contrato distinto del del núcleo, clave `modulo.<nombre>.*` que el módulo no
  declara en `CLAVES`: todo es `NO ARRANCO` con el motivo, nunca un fallo a medias.
- Un módulo que lanza al **correr** (`pasada`, `avisos`, `bloqueos`) no tira la pasada: su sección dice `FALLÓ: <error>` y sigue. Un `bloqueos` que falla cuenta como bloqueo
  (por precaución no se escribe).

## Contrato (versión 1)

El módulo hace `import capataz` (el núcleo ya está cargado: es la misma copia) y define:

| Símbolo | Obligatorio | Para qué |
|---|---|---|
| `NOMBRE` | sí | el nombre con el que se enciende en `modulos:` y que prefija sus claves |
| `CLAVES` | sí | conjunto de claves permitidas en `modulo.<NOMBRE>.<clave>` |
| `CONTRATO = 1` | sí | versión del contrato; el núcleo la exige igual |
| `configura(perfil, raiz)` | no | recibe el perfil ya parseado (sus claves en `perfil["modulo"]["<NOMBRE>"]`); si falta algo, `sys.exit("NO ARRANCO: …")` |
| `pasada(raiz) -> list[str]` | no | líneas de su sección `== <NOMBRE>` en la pasada |
| `avisos(tabs) -> list[str]` | no | avisos para la sección `== AVISOS` |
| `bloqueos(raiz) -> list[str]` | no | motivos por los que **nadie** debe escribirle a un tab ahora (otro supervisor vivo, por ejemplo); `puede` dice NO con ese motivo |
| `main(args)` | no | `capataz.py modulo <NOMBRE> <args…>` despacha aquí |
| `REQUISITOS` | no | dict de acciones extra para `permite`, p. ej. `{"cerrar": ("guardar",)}`: la acción solo existe si el módulo está encendido y exige esas filas de `comando.<agente>.*` |

**Buzón** (opcional): un módulo con `BUZON = True` y `buzon(raiz)` activa `capataz.py bandeja` y `/orquestar:bandeja`; el contrato está en `docs/buzon.md` y un ejemplo funcional en `modulos/buzon_carpeta.py`.

Un módulo mínimo vive en `scripts/test_capataz.py` (`MODULO_FALSO`), que es también su prueba.

## Lo que un módulo no debe hacer

Escribirle a un tab sin pasar por `capataz.py puede` y `permite`, contestar modales ajenos o cerrar un tab sin que su perfil lo permita y el dueño lo apruebe. El contrato no
lo impide (es Python); lo impide la regla, y por eso el código externo solo entra con un perfil tuyo o aprobado.
