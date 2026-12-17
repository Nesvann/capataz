#!/usr/bin/env python3
"""Lee y busca perfiles del capataz. Un perfil es un archivo corto: arriba, claves `clave: valor` entre `---`; abajo, las
reglas propias del proyecto en markdown. El proyecto se detecta por lo que dice el perfil, nunca por una ruta escrita en el código.

Dónde se busca (en este orden; el primero que casa gana):
  1. <proyecto>/.claude/capataz.md          perfil del proyecto. Su raíz es la carpeta que contiene .claude/ (no se escribe `raiz`).
                                                Viene dentro del repo: NO es de confianza hasta `capataz.py confiar` (ver confianza()).
  2. ~/.claude/capataz/perfiles/<nombre>.md perfil del usuario; casa por `raiz` o `contenedor`.
  3. ejemplos/ del skill                        solo con CAPATAZ_PERFIL=<nombre>; sus rutas son ficticias y nunca se eligen solos.

Claves:
  nombre                      obligatoria en los niveles 2 y 3 (igual al nombre del archivo sin .md); opcional en el 1
  raiz: <ruta>                un proyecto exacto (su repo, sus worktrees y sus subcarpetas)      (niveles 2 y 3)
  contenedor: <ruta>          una carpeta cuyos hijos directos son proyectos                    (niveles 2 y 3)
  modulos: a, b               módulos que se encienden: memoria, pr, y los que traiga un módulo externo
  modulos_externos: <ruta>[, <ruta>]   archivos .py que cargar como módulos (ver docs/modulos.md)
  modulo.<nombre>.<clave>     configuración de un módulo externo; la valida el propio módulo
  comando.<agente>.<acción>   qué se le escribe a ese agente: guardar, salir, retomar, limpiar
  contexto.aviso / .lleno     miles de tokens: aviso temprano y LLENO (por omisión 200 y 230)
  tabs.activos                tabs trabajando a la vez, contando todos los proyectos (por omisión 4)
  tabs.reserva_urgente        tabs de más que solo lo urgente puede usar (por omisión 1; 0 = ninguno)
  tabs.cupo                   bloquea (por omisión) o aviso: con aviso, pasar de tabs.activos se dice pero no frena
  tabs.abiertos               tope de tabs abiertos; sin la clave no bloquea (la pasada solo avisa desde 8)
  maquina.libre_gb            memoria libre mínima, en GB, para abrir un tab (sin la clave no se mira)
  despliega.<rama>            a dónde despliega un merge a esa rama: sandbox | staging→producción | producción directo | nada
                              (despliega.<proyecto>@<rama> manda para ese proyecto; «->» y «produccion» también valen)
  segundo_plano.no_cuenta     textos separados por coma: un proceso en segundo plano que los contenga no ocupa cupo (se suman a los
                              servidores de siempre: http.server, vite, next dev, npm run dev, tail -f)
  contexto.patron             regex (grupo 1 = k usados, grupo 2 opcional = ventana en k) para leer la barra de estado
  memoria.dir                 carpeta de la memoria del proyecto (por omisión `memory`)
  hilo.marca                  regex (un grupo = apodo del hilo) para reconocer el hilo en lo que escribe un tab
  tab.prefijos: a, b          con qué empieza el nombre del tab de un capataz (por omisión `capataz`): sirve para detectar a otro capataz abierto
Un perfil sin alcance nunca se elige solo: hay que forzarlo con CAPATAZ_PERFIL=<nombre>.
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

DESPLIEGA = ("sandbox", "staging→producción", "producción directo", "nada")
MODULOS = {"memoria", "pr"}                       # los que trae el núcleo; los demás los declara un módulo externo
ACCIONES = {"guardar", "salir", "retomar", "limpiar"}
AQUI = Path(__file__).resolve().parent
NIVELES = {1: "proyecto", 2: "usuario", 3: "ejemplo"}


class PerfilError(Exception):
    pass


def ruta(txt):
    """Ruta de un perfil: `~` es la carpeta personal y `{capataz}` es donde está instalado este skill (para los módulos que trae)."""
    return Path(os.path.expanduser(txt.strip().replace("{capataz}", str(AQUI.parent)))).resolve()


def regex(f, n, k, v, grupos=1):
    try:
        r = re.compile(v)
    except re.error as e:
        raise PerfilError(f"{f}:{n}: {k} no es una regex válida ({e})")
    if r.groups < grupos:
        raise PerfilError(f"{f}:{n}: {k} necesita al menos {grupos} grupo(s) de captura")
    return v


def lee(f, nivel=2):
    """Perfil de un archivo: dict con nombre, nivel, raiz, contenedor, modulos, modulos_externos, modulo, comando, contexto, memoria,
    hilo, reglas, archivo. En el nivel 1 la raíz es la carpeta que contiene .claude/."""
    f = Path(f)
    txt = f.read_text(errors="replace")
    m = re.match(r"---\n(.*?)\n---\n?(.*)", txt, re.S)
    if not m:
        raise PerfilError(f"{f}: falta el bloque inicial entre --- ")
    p = {"nombre": "", "nivel": nivel, "raiz": None, "contenedor": None, "modulos": set(), "modulos_externos": [], "modulo": {},
         "comando": {}, "contexto": {}, "memoria": {}, "hilo": {}, "tab": {}, "tabs": {}, "maquina": {}, "despliega": {}, "no_cuenta": [], "reglas": m[2].strip(), "archivo": f, "confianza": True, "texto": txt}
    for n, ln in enumerate(m[1].splitlines(), 2):
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        k, sep, v = ln.partition(":")
        k, v = k.strip(), v.strip()
        if not sep or not v:
            raise PerfilError(f"{f}:{n}: «{ln.strip()}» no es `clave: valor`")
        if k == "nombre":
            p["nombre"] = v
        elif k in ("raiz", "contenedor"):
            if nivel == 1:
                raise PerfilError(f"{f}:{n}: en un perfil de proyecto la raíz es la carpeta de .claude/; no se escribe `{k}`")
            p[k] = ruta(v)
        elif k == "modulos":
            p["modulos"] = {x.strip() for x in v.split(",") if x.strip()}
        elif k == "modulos_externos":
            p["modulos_externos"] = [ruta(x) for x in v.split(",") if x.strip()]
        elif k.startswith("modulo."):
            partes = k.split(".", 2)
            if len(partes) != 3 or not re.fullmatch(r"[a-z0-9-]+", partes[1]) or not partes[2]:
                raise PerfilError(f"{f}:{n}: «{k}» debe ser modulo.<nombre>.<clave>")
            p["modulo"].setdefault(partes[1], {})[partes[2]] = v
        elif k.startswith("comando."):
            partes = k.split(".")
            if len(partes) != 3 or partes[2] not in ACCIONES or not re.fullmatch(r"[a-z0-9-]+", partes[1]):
                raise PerfilError(f"{f}:{n}: «{k}» debe ser comando.<agente>.<{'|'.join(sorted(ACCIONES))}>")
            p["comando"].setdefault(partes[1], {})[partes[2]] = v
        elif k in ("contexto.aviso", "contexto.lleno"):
            if not v.isdigit() or int(v) < 1:
                raise PerfilError(f"{f}:{n}: {k} es un número de miles de tokens, no «{v}»")
            p["contexto"][k[9:]] = int(v)
        elif k == "tabs.cupo":
            if v.lower() not in ("bloquea", "aviso"):
                raise PerfilError(f"{f}:{n}: tabs.cupo es bloquea o aviso, no «{v}»")
            p["tabs"]["cupo"] = v.lower()
        elif k in ("tabs.activos", "tabs.reserva_urgente", "tabs.abiertos"):
            minimo = 0 if k == "tabs.reserva_urgente" else 1
            if not re.fullmatch(r"[0-9]+", v) or int(v) < minimo:
                raise PerfilError(f"{f}:{n}: {k} es un número entero desde {minimo}, no «{v}»")
            p["tabs"][k[5:]] = int(v)
        elif k == "maquina.libre_gb":
            if not re.fullmatch(r"[0-9]+(\.[0-9]+)?", v) or float(v) <= 0:
                raise PerfilError(f"{f}:{n}: {k} es un número de GB mayor que cero, no «{v}»")
            p["maquina"]["libre_gb"] = float(v)
        elif k.startswith("despliega."):
            destino = v.lower().replace("->", "→").replace(" → ", "→").replace("produccion", "producción")
            if not k[10:] or destino not in DESPLIEGA:
                raise PerfilError(f"{f}:{n}: {k} es {' | '.join(DESPLIEGA)}, no «{v}»")
            p["despliega"][k[10:]] = destino
        elif k == "segundo_plano.no_cuenta":
            p["no_cuenta"] = [s.strip() for s in v.split(",") if s.strip()]
        elif k == "contexto.patron":
            p["contexto"]["patron"] = regex(f, n, k, v)
        elif k == "memoria.dir":
            if v.startswith("/") or ".." in Path(v).parts:
                raise PerfilError(f"{f}:{n}: memoria.dir es una carpeta dentro del proyecto, no «{v}»")
            p["memoria"]["dir"] = v
        elif k == "tab.prefijos":
            p["tab"]["prefijos"] = [x.strip().lower() for x in v.split(",") if re.fullmatch(r"[a-z0-9][a-z0-9-]*", x.strip().lower())]
            if not p["tab"]["prefijos"]:
                raise PerfilError(f"{f}:{n}: tab.prefijos son nombres en minúsculas, números y guiones, separados por comas")
        elif k == "hilo.marca":
            p["hilo"]["marca"] = regex(f, n, k, v)
        else:
            raise PerfilError(f"{f}:{n}: clave desconocida «{k}»")
    if nivel == 1:
        p["raiz"] = f.parent.parent.resolve()
        p["nombre"] = p["nombre"] or p["raiz"].name
    else:
        if not p["nombre"]:
            raise PerfilError(f"{f}: falta `nombre`")
        if p["nombre"] != f.stem:
            raise PerfilError(f"{f}: `nombre: {p['nombre']}` no coincide con el nombre del archivo")
    if p["raiz"] and p["contenedor"]:
        raise PerfilError(f"{f}: usa `raiz` o `contenedor`, no los dos")
    c = p["contexto"]
    if c.get("aviso", 0) and c.get("lleno") and c["aviso"] >= c["lleno"]:
        raise PerfilError(f"{f}: contexto.aviso ({c['aviso']}) debe ser menor que contexto.lleno ({c['lleno']})")
    return p


# ------------------------------------------------------------------ confianza del perfil del proyecto

def archivo_confianza():
    return Path.home() / ".claude/capataz/confianza.json"


def sha(p):
    return hashlib.sha256(p["texto"].encode()).hexdigest()


def de_confianza(p):
    """Los niveles 2 y 3 son del usuario. El 1 viene en el repo (puede ser de un tercero): solo si su sha256 está aprobado."""
    if p["nivel"] != 1:
        return True
    try:
        return json.loads(archivo_confianza().read_text()).get(str(p["archivo"].resolve())) == sha(p)
    except (OSError, ValueError):
        return False


def confia(p, acepto):
    """Guarda el sha256 del perfil si `acepto` es el comienzo (12 caracteres) del hash que se le enseñó al usuario."""
    h = sha(p)
    if not acepto or len(acepto) < 12 or not h.startswith(acepto):
        raise PerfilError(f"para aprobarlo repite el comando con --acepto {h[:12]} (después de que el dueño haya leído el archivo completo)")
    a = archivo_confianza()
    a.parent.mkdir(parents=True, exist_ok=True)
    try:
        d = json.loads(a.read_text())
    except (OSError, ValueError):
        d = {}
    d[str(p["archivo"].resolve())] = h
    a.write_text(json.dumps(d, indent=1))


def sin_confianza(p):
    """El perfil de proyecto sin aprobar se lee solo como reglas y alcance: se ignoran los comandos y los módulos."""
    p.update(comando={}, tabs={}, maquina={}, despliega={}, no_cuenta=[], modulo={}, modulos_externos=[], modulos={x for x in p["modulos"] if x in MODULOS}, confianza=False)
    return p


# ------------------------------------------------------------------ búsqueda

def carpeta_usuario():
    """Nivel 2. CAPATAZ_PERFILES (si existe) manda solo: es para pruebas y para quien no instala el skill."""
    return Path(os.environ.get("CAPATAZ_PERFILES") or Path.home() / ".claude/capataz/perfiles")


def carpeta_ejemplos():
    return AQUI.parent / "ejemplos"


def todos_usuario():
    d = carpeta_usuario()
    return [lee(f, 2) for f in sorted(d.glob("*.md"))] if d.is_dir() else []


def alcance(p):
    return p["raiz"] or p["contenedor"]


def contiene(p, ruta_):
    a = alcance(p)
    return bool(a) and (Path(ruta_).resolve() == a or Path(ruta_).resolve().is_relative_to(a))


def misma_raiz_git(raiz, cwd):
    """Un worktree puede vivir fuera de la raíz: cuenta si su checkout principal es la raíz."""
    import subprocess
    try:
        r = subprocess.run(["git", "-C", str(cwd), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                           capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0 and Path(r.stdout.strip()).resolve() == Path(raiz).resolve() / ".git"


def perfil_de_proyecto(cwd):
    """Archivo .claude/capataz.md del proyecto: subiendo desde cwd, y por el checkout principal si cwd es un worktree.
    Nunca se toma el de la carpeta personal."""
    casa = Path.home().resolve()
    p = Path(cwd).resolve()
    for d in [p, *p.parents]:
        if d == casa or d == d.parent:
            break
        if (d / ".claude/capataz.md").is_file():
            return d / ".claude/capataz.md"
    import subprocess
    try:
        r = subprocess.run(["git", "-C", str(p), "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode == 0:
        principal = Path(r.stdout.strip()).resolve().parent
        if principal != casa and (principal / ".claude/capataz.md").is_file():
            return principal / ".claude/capataz.md"
    return None


def busca(cwd, forzado=None):
    """El perfil que corresponde a cwd, con su `nivel`. Con `forzado`, ese por nombre en los tres niveles, en orden."""
    proy = perfil_de_proyecto(cwd)
    if forzado:
        if proy:
            p = lee(proy, 1)
            if p["nombre"] == forzado:
                return p if de_confianza(p) else sin_confianza(p)
        f = carpeta_usuario() / f"{forzado}.md"
        if f.is_file():
            return lee(f, 2)
        f = carpeta_ejemplos() / f"{forzado}.md"
        if f.is_file():
            return lee(f, 3)
        raise PerfilError(f"no hay un perfil «{forzado}» ({proy or 'sin .claude/capataz.md'}, {carpeta_usuario()}, {carpeta_ejemplos()})")
    if proy:
        p = lee(proy, 1)
        return p if de_confianza(p) else sin_confianza(p)
    cand = [p for p in todos_usuario() if contiene(p, cwd) or (p["raiz"] and misma_raiz_git(p["raiz"], cwd))]
    if not cand:
        return None
    cand.sort(key=lambda p: -len(alcance(p).parts))
    if len(cand) > 1 and len(alcance(cand[0]).parts) == len(alcance(cand[1]).parts):
        raise PerfilError(f"{cwd} cae en dos perfiles a la vez ({cand[0]['nombre']}, {cand[1]['nombre']}); fuerza uno con CAPATAZ_PERFIL")
    return cand[0]


def nuevo(nombre, nivel_proyecto, cwd):
    """Crea un perfil desde ejemplos/vacio.md. No pisa uno existente. Devuelve la ruta."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", nombre):
        raise PerfilError("el nombre va en minúsculas, números y guiones")
    base = (carpeta_ejemplos() / "vacio.md").read_text()
    if nivel_proyecto:
        r = Path(cwd).resolve()
        try:
            import subprocess
            t = subprocess.run(["git", "-C", str(r), "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=10)
            r = Path(t.stdout.strip()) if t.returncode == 0 else r
        except (OSError, subprocess.TimeoutExpired):
            pass
        destino, txt = r / ".claude/capataz.md", re.sub(r"^nombre: vacio\n", f"nombre: {nombre}\n", base, flags=re.M)
    else:
        destino, txt = carpeta_usuario() / f"{nombre}.md", re.sub(r"^nombre: vacio\n", f"nombre: {nombre}\n", base, flags=re.M)
    if destino.exists():
        raise PerfilError(f"{destino} ya existe; no lo piso")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(txt)
    return destino


if __name__ == "__main__":
    # Comprobar perfiles: perfil.py [archivo.md ...]  (sin argumentos, los del usuario y los ejemplos)
    try:
        lista = [lee(f, 2) for f in sys.argv[1:]] or todos_usuario() + [lee(f, 3) for f in sorted(carpeta_ejemplos().glob("*.md"))]
        for p in lista:
            print(f"ok {p['nombre']} (nivel {NIVELES[p['nivel']]}): alcance {alcance(p) or '(solo forzado)'} · módulos {sorted(p['modulos']) or '-'} · "
                  f"agentes con fila {sorted(p['comando']) or '-'}")
    except PerfilError as e:
        sys.exit(f"PERFIL INVÁLIDO: {e}")
