"""Módulo externo `buzon-carpeta` (contrato 1): un buzón de EJEMPLO hecho con una carpeta de archivos .md. Sirve para usarlo tal cual o como modelo del tuyo
(docs/buzon.md). Cada mensaje es un archivo `<id>.md` con un bloque inicial `clave: valor` entre `---` y el cuerpo debajo:

    ---
    de: ana
    para: api            # nombre del tab que lo lleva (o `tab:` con el nombre o el pane)
    estado: nuevo        # nuevo | repartido | resuelto
    prioridad: normal    # urgente | alta | normal | baja
    asunto: revisar el cambio de la ruta
    ---
    Texto libre.

Se enciende con `modulos: buzon-carpeta` y `modulo.buzon-carpeta.dir: <carpeta>`. Lo único que escribe es la línea `estado:` del archivo de un mensaje,
cuando se corre `capataz.py bandeja marca …` (con el sí del dueño)."""
import os
import re
import sys
from pathlib import Path

import capataz

NOMBRE = "buzon-carpeta"
CLAVES = {"dir"}
CONTRATO = 1
BUZON = True
ESTADOS = ("nuevo", "repartido", "resuelto")
DIR = None
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def configura(perfil, raiz):
    global DIR
    d = (perfil["modulo"].get(NOMBRE) or {}).get("dir")
    if not d:
        sys.exit(f"NO ARRANCO: el módulo {NOMBRE} necesita modulo.{NOMBRE}.dir en el perfil")
    DIR = Path(os.path.expanduser(d)).resolve()
    if not DIR.is_dir():
        sys.exit(f"NO ARRANCO: la carpeta del buzón {DIR} no existe")


def lee(f):
    """{clave: valor, 'cuerpo': …} de un archivo, o None si no tiene el bloque inicial."""
    m = re.match(r"---\n(.*?)\n---\n?(.*)", f.read_text(errors="replace"), re.S)
    if not m:
        return None
    d = {}
    for ln in m[1].splitlines():
        k, sep, v = ln.partition(":")
        if sep and k.strip() and not ln.lstrip().startswith("#"):
            d[k.strip()] = re.sub(r"\s+#.*$", "", v).strip()
    d["cuerpo"] = m[2].strip()
    d.setdefault("id", f.stem)
    d.setdefault("estado", "nuevo")
    d.setdefault("prioridad", "normal")
    return d


def buzon(raiz):
    return [m for f in sorted(DIR.glob("*.md")) if (m := lee(f))]


def buzon_marca(raiz, id_, estado):
    """Cambia `estado:` de un mensaje. El id no puede salir de la carpeta del buzón."""
    if not ID.fullmatch(id_):
        sys.exit("NO: id de mensaje no válido")
    f = (DIR / f"{id_}.md").resolve()
    if f.parent != DIR or not f.is_file():
        sys.exit("NO: ese mensaje no existe")
    txt = f.read_text(errors="replace")
    cab, sep, resto = txt.partition("\n---")
    nuevo = re.sub(r"^estado:.*$", f"estado: {estado}", cab, count=1, flags=re.M) if re.search(r"^estado:", cab, re.M) else cab + f"\nestado: {estado}"
    tmp = f.with_suffix(".md.tmp")
    tmp.write_text(nuevo + sep + resto)
    os.replace(tmp, f)
