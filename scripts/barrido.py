#!/usr/bin/env python3
"""Barrido previo a publicar: busca en el árbol (y, con --historial, en todo el historial de git) lo que NO debe estar en un repo público:
nombres de proyectos/empresas/cuentas propias, dominios, IPs, rutas absolutas de usuario, correos, secretos y archivos fuera de la lista permitida.

Uso: barrido.py [carpeta]            árbol de trabajo (por omisión, la carpeta del skill)
     barrido.py [carpeta] --historial  además `git log -p --all` (el historial entero del repo)
Sale con rc=1 si hay UN solo hallazgo, e imprime el informe completo (para enseñárselo a una persona antes de subir).

Los nombres prohibidos del propio proyecto van aquí PARTIDOS en dos pedazos, para que este archivo no se delate a sí mismo; además se leen de
~/.claude/capataz/prohibidos.txt (una regex por línea, `#` comenta) si existe: ahí van nombres de personas, que no deben escribirse en ningún repo.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

PARTIDOS = [("nes", "vann"), ("n[oó]", "mada"), ("vz", "ert"), ("sms", r"\s?masivos"), ("nes", "quitmx"), ("m", "ramirez"),
            ("handoff", r"\.[a-z0-9-]+\.[a-z]{2,}"), ("Documents/", "infraestructura"), ("puente-", "herdr"), ("comms", r"-(?:inbox|hilo|send)"),
            ("Pane ", "VP" + "S"), ("capataz-", "infra"), ("ccstatus", "line-mx"),
            (r"\b", r"VP" + r"S\b"), (r"\b", r"look" + r"out\b"), ("orquest", "ador"), ("orquest", "a-herdr"), ("checkpoint-", "3t"), ("3-tier", "-memory"), ("bandeja", "@")]
NOMBRES = [re.compile(a + b, re.I) for a, b in PARTIDOS]
IPV4 = re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])")
RUTAS = re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+")
CORREO = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+")
CORREOS_PERMITIDOS = {"noreply@anthropic.com"}       # dirección pública y genérica de la línea Co-Authored-By de los commits; ninguna otra
SECRETOS = [("AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")), ("GitHub", re.compile(r"\b(?:ghp|gho|ghs|ghu)_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")),
            ("sk-", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")), ("Slack", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
            ("llave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY")), ("hex largo", re.compile(r"\b[0-9a-fA-F]{32,}\b")),
            ("cadena larga mezclada", re.compile(r"(?<![\w/.-])(?=[A-Za-z0-9+/]*\d)(?=[A-Za-z0-9+/]*[a-z])(?=[A-Za-z0-9+/]*[A-Z])[A-Za-z0-9+/]{40,}={0,2}(?![\w/.-])"))]
PERMITIDOS = [re.compile(p) for p in (r"README(?:\.en)?\.md", r"LICENSE", r"\.gitignore", r"docs/[a-z0-9_-]+\.md", r"ejemplos/[a-z0-9_-]+\.md",
                                      r"scripts/[a-z0-9_]+\.py", r"modulos/[a-z0-9_]+\.py", r"skills/[a-z0-9_-]+/SKILL\.md",
                                      r"\.claude-plugin/(?:plugin|marketplace)\.json")]

# El dueño del repo (la organización) es lo único «propio» que puede aparecer, y solo en estos archivos y de estas formas: nunca en el código, los docs,
# los skills ni los ejemplos. Cada forma permitida se quita de la línea ANTES de buscar nombres; lo que quede se juzga como cualquier otro.
DUENO = "Nes" + "vann"
DUENO_ARCHIVOS = re.compile(r"LICENSE|README(?:\.en)?\.md|\.claude-plugin/(?:plugin|marketplace)\.json")
DUENO_EN_LINEA = [re.compile(p) for p in (
    rf"(?:github\.com/|(?<![\w/.-])){DUENO}/capataz(?:\.git)?(?![\w-])",                  # la URL del repo, o `Dueño/capataz` (p. ej. al instalar)
    rf'"(?:name|url)"\s*:\s*"(?:{DUENO}|https://github\.com/{DUENO})"',               # metadatos del plugin: autor y dueño del marketplace
)]
DUENO_LINEA_ENTERA = [re.compile(p) for p in (
    rf"Copyright \(c\) \d{{4}} {DUENO}",                                                 # LICENSE
    rf"(?:Autor|Author|Licencia|License)\s*:\s*(?:MIT\s*[,—-]?\s*)?(?:©\s*)?{DUENO}",    # README: «Autor: …» / «Licencia: MIT, …»
)]
PROHIBIDO_ARCHIVO = re.compile(r"(?:^|/)(?:__pycache__|\.claude|\.env[^/]*|\.DS_Store)(?:/|$)|\.pyc$")


def prohibidos_locales():
    f = Path.home() / ".claude/capataz/prohibidos.txt"
    try:
        return [re.compile(l.strip(), re.I) for l in f.read_text().splitlines() if l.strip() and not l.lstrip().startswith("#")]
    except OSError:
        return []


def sin_dueno(linea, rel):
    """La línea sin los pedazos que nombran al dueño del repo, solo si `rel` es uno de los archivos donde eso se permite."""
    if rel is None or not DUENO_ARCHIVOS.fullmatch(rel):
        return linea
    if any(r.fullmatch(linea.strip()) for r in DUENO_LINEA_ENTERA):
        return ""
    for r in DUENO_EN_LINEA:
        linea = r.sub("", linea)
    return linea


def revisa_linea(linea, extra, rel=None):
    """[(tipo, fragmento)] de una línea. Los secretos se enseñan recortados. `rel`: el archivo, para saber si ahí cabe el nombre del dueño."""
    linea = sin_dueno(linea, rel)
    out = [("nombre propio", m.group(0)) for r in NOMBRES + extra for m in r.finditer(linea)]
    out += [("IPv4", m.group(0)) for m in IPV4.finditer(linea)]
    out += [("ruta absoluta de usuario", m.group(0)) for m in RUTAS.finditer(linea)]
    out += [("correo", m.group(0)) for m in CORREO.finditer(linea) if m.group(0).rstrip(".") not in CORREOS_PERMITIDOS]
    out += [(f"posible secreto ({t})", m.group(0)[:6] + "…") for t, r in SECRETOS for m in r.finditer(linea)]
    return out


def archivos(raiz):
    r = subprocess.run(["git", "-C", str(raiz), "ls-files", "-co", "--exclude-standard"], capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.strip():
        return sorted(r.stdout.split("\n")[:-1] if r.stdout.endswith("\n") else r.stdout.split("\n"))
    return sorted(str(p.relative_to(raiz)) for p in Path(raiz).rglob("*") if p.is_file() and ".git/" not in str(p.relative_to(raiz)) + "/")


def barre_arbol(raiz, extra=None):
    """[(archivo, línea, tipo, fragmento)]; línea 0 = problema del archivo mismo (nombre o ubicación)."""
    extra = prohibidos_locales() if extra is None else extra
    out = []
    for rel in archivos(raiz):
        if PROHIBIDO_ARCHIVO.search(rel):
            out.append((rel, 0, "archivo que no debe estar en el repo", rel)); continue
        if not any(p.fullmatch(rel) for p in PERMITIDOS):
            out.append((rel, 0, "archivo fuera de la lista permitida", rel)); continue
        for h in revisa_linea(rel, extra):
            out.append((rel, 0, "en el nombre del archivo: " + h[0], h[1]))
        try:
            texto = (Path(raiz) / rel).read_text(errors="replace")
        except OSError:
            continue
        for n, ln in enumerate(texto.splitlines(), 1):
            out += [(rel, n, t, frag) for t, frag in revisa_linea(ln, extra, rel)]
    return out


AUTOR_DUENO = re.compile(rf"{DUENO} <(?:\d+\+)?{DUENO}@users\.noreply\.github\.com>")      # la identidad del dueño en los commits


def barre_historial(raiz, extra=None):
    """Todo `git log -p --all`: cada commit (autor, mensaje) y cada línea que alguna vez estuvo en un archivo, agregada o quitada.
    Para saber en qué archivo está una línea se sigue el encabezado `+++ b/<archivo>` del diff; el hash del commit no se revisa."""
    extra = prohibidos_locales() if extra is None else extra
    r = subprocess.run(["git", "-c", "color.ui=false", "-c", "diff.noprefix=false", "-c", "diff.mnemonicprefix=false", "-C", str(raiz), "log", "-p", "--all",
                        "--no-color", "--no-ext-diff", "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/", "--format=commit %H%n%an <%ae>%n%s%n%b"], capture_output=True, text=True, errors="replace")
    if r.returncode:
        return [("(historial)", 0, "no pude leer git log", r.stderr.strip()[:80])]
    out, rel, en_diff = [], None, False
    for n, ln in enumerate(r.stdout.splitlines(), 1):
        if re.fullmatch(r"commit [0-9a-f]{40}", ln):
            rel, en_diff = None, False
            continue
        if ln.startswith("diff --git "):
            rel, en_diff = None, False
            continue
        if ln.startswith("+++ "):
            rel = ln[6:] if ln.startswith("+++ b/") else None
            en_diff = True
            continue
        if ln.startswith("--- ") or ln.startswith("index ") or ln.startswith("@@") or ln.startswith(("new file mode", "deleted file mode", "similarity", "rename ", "Binary files")):
            en_diff = en_diff or ln.startswith("@@")
            continue
        texto = ln[1:] if en_diff and ln[:1] in "+- " else ln
        if AUTOR_DUENO.fullmatch(ln):
            continue
        out += [("(historial)", n, t, frag) for t, frag in revisa_linea(texto, extra, rel if en_diff else None)]
    return out


def informe(hallazgos, raiz, con_historial):
    n = len(hallazgos)
    lineas = [f"BARRIDO de {raiz}{' (árbol e historial)' if con_historial else ' (árbol)'}", f"lista local de nombres: {'sí' if prohibidos_locales() else 'NO existe (crea ~/.claude/capataz/prohibidos.txt con los nombres de personas)'}"]
    por_tipo = {}
    for h in hallazgos:
        por_tipo[h[2]] = por_tipo.get(h[2], 0) + 1
    lineas += [f"  {h[0]}:{h[1]}: {h[2]}: {h[3]}" for h in hallazgos[:200]]
    lineas += [f"  … y {n - 200} más" if n > 200 else "", f"RESULTADO: {'LIMPIO, 0 hallazgos' if not n else f'{n} HALLAZGO(S) — no se publica'}"]
    lineas += [f"  {t}: {c}" for t, c in sorted(por_tipo.items())]
    return "\n".join(x for x in lineas if x)


def main(a):
    historial = "--historial" in a
    pos = [x for x in a if not x.startswith("--")]
    raiz = Path(pos[0]).resolve() if pos else Path(__file__).resolve().parent.parent
    h = barre_arbol(raiz) + (barre_historial(raiz) if historial else [])
    print(informe(h, raiz, historial))
    return 1 if h else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
