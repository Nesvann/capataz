#!/usr/bin/env python3
"""«El repo público no contiene lo nuestro»: falla si aparece cualquier nombre, dominio, IP, ruta de usuario, correo, secreto o archivo prohibido.
Correr con `python3 -I scripts/test_publico.py`. Lo que busca está en barrido.py (los nombres propios van partidos allí); aquí se prueba que lo detecta
y que el repo está limpio. Si existe ~/.claude/capataz/prohibidos.txt, también se usan sus regex (nombres de personas)."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
import barrido as b  # noqa: E402

ARCHIVO = "docs/nota.md"


def arbol(contenido, nombre=ARCHIVO):
    d = tempfile.TemporaryDirectory()
    p = Path(d.name) / nombre
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(contenido)
    return d


def tipos(contenido, nombre=ARCHIVO):
    with arbol(contenido, nombre) as d:
        return {h[2] for h in b.barre_arbol(d, extra=[])}


class RepoLimpio(unittest.TestCase):
    def test_el_repo_no_trae_nada_prohibido(self):
        h = b.barre_arbol(RAIZ)
        self.assertEqual(h, [], "\n" + b.informe(h, RAIZ, False))

    def test_si_hay_historial_git_tambien_esta_limpio(self):
        if not (RAIZ / ".git").exists():
            self.skipTest("aún no hay git en esta carpeta (el barrido del historial se corre al publicar: barrido.py --historial)")
        self.assertEqual(b.barre_historial(RAIZ), [])

    def test_solo_archivos_de_la_lista_permitida(self):
        for rel in b.archivos(RAIZ):
            self.assertTrue(any(p.fullmatch(rel) for p in b.PERMITIDOS), rel)
            self.assertIsNone(b.PROHIBIDO_ARCHIVO.search(rel), rel)


class DetectaLoNuestro(unittest.TestCase):
    """El barrido tiene que fallar si se planta cualquiera de lo prohibido; los fragmentos se arman aquí para que este archivo no se delate."""
    def test_nombres_propios(self):
        for a, c in (("nes", "vann"), ("nó", "mada"), ("no", "mada"), ("vz", "ert"), ("sms", "masivos"), ("SMS ", "Masivos"), ("nes", "quitmx"), ("m", "ramirez"),
                     ("claude-", "vz" + "ert"), ("Documents/", "infra" + "estructura"), ("puente-", "herdr"), ("Pane ", "VP" + "S")):
            self.assertIn("nombre propio", tipos(f"hola {a}{c} adiós"), a + c)

    def test_dominios_y_tablero(self):
        self.assertIn("nombre propio", tipos("https://handoff." + "algo.example/m/1"))
        self.assertIn("nombre propio", tipos("panel." + "sms" + "masivos" + ".com.mx"))

    def test_ips_privadas_y_publicas(self):
        for ip in (".".join(x) for x in (("10", "138", "0", "5"), ("192", "168", "1", "20"), ("172", "16", "4", "9"), ("157", "245", "230", "36"), ("8", "8", "8", "8"))):
            self.assertIn("IPv4", tipos(f"servidor {ip} listo"), ip)
        self.assertNotIn("IPv4", tipos("versión 1.2.3 y 2026-12-15 y 10 de 100"))

    def test_rutas_de_usuario_y_correos(self):
        for r in ("/Users/" + "ana/Documents/x", "/home/" + "deploy/app"):
            self.assertIn("ruta absoluta de usuario", tipos(f"ver {r}"), r)
        self.assertIn("correo", tipos("escribe a persona" + "@" + "example.com"))
        self.assertNotIn("ruta absoluta de usuario", tipos("usa ~/.claude/capataz/perfiles"))

    def test_solo_pasa_la_direccion_de_coautoria(self):
        self.assertNotIn("correo", tipos("Co-Authored-By: X <noreply" + "@" + "anthropic.com>"))
        for otro in ("ana" + "@" + "anthropic.com", "noreply" + "@" + "example.com", "noreply" + "@" + "anthropic.com.example.com",
                     "x.noreply" + "@" + "anthropic.com"):
            self.assertIn("correo", tipos(f"a {otro} b"), otro)

    def test_secretos(self):
        casos = {"AKIA" + "ABCDEFGHIJKLMNOP": "AWS", "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2": "GitHub", "sk-" + "abcdefghijklmnopqrstuvwx": "sk-",
                 "xox" + "b-1234567890-abcdef": "Slack", "-----BEGIN " + "RSA PRIVATE KEY-----": "llave privada", "a" * 20 + "0123456789abcdef": "hex largo",
                 "Zm9vYmFy" + "QmF6UXV4MTIz" + "NDU2Nzg5MEFiQ2RF" + "ZkdoSWpr": "cadena larga mezclada"}
        for texto, t in casos.items():
            self.assertTrue(any(t in x for x in tipos(f"valor {texto} fin")), t)

    def test_archivos_que_no_deben_estar(self):
        self.assertIn("archivo fuera de la lista permitida", tipos("x", "notas-privadas.txt"))
        self.assertIn("archivo que no debe estar en el repo", tipos("x", "scripts/__pycache__/a.pyc"))
        self.assertIn("archivo que no debe estar en el repo", tipos("x", ".claude/capataz.md"))
        self.assertIn("archivo que no debe estar en el repo", tipos("x", ".env"))
        self.assertTrue(any("nombre del archivo" in t for t in tipos("limpio", "docs/" + "nes" + "vann.md")))

    def test_lista_local_de_nombres_de_personas(self):
        import re
        with arbol("conversé con Fulanito Pérez ayer") as d:
            self.assertTrue(b.barre_arbol(d, extra=[re.compile("fulanito", re.I)]))
            self.assertFalse(b.barre_arbol(d, extra=[]))

    def test_texto_normal_no_da_falsos_positivos(self):
        limpio = ("Eres el tab `capataz-mi-app`. Pasada: `python3 scripts/capataz.py pasada`. Perfil `~/.claude/capataz/perfiles/mi-app.md`. "
                  "herdr 0.9.5, Python 3.12, contexto 200k/230k, ventana 1000k, fecha 2026-12-15, id p-0000000001, hash abc123.")
        self.assertEqual(tipos(limpio), set())

    def test_el_script_sale_con_rc_1_si_hay_un_hallazgo_y_0_si_no(self):
        with arbol("todo en orden") as limpio, arbol("host " + ".".join(("10", "0", "0", "1"))) as sucio:
            self.assertEqual(subprocess.run([sys.executable, "-I", str(AQUI / "barrido.py"), limpio], capture_output=True, text=True).returncode, 0)
            r = subprocess.run([sys.executable, "-I", str(AQUI / "barrido.py"), sucio], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1); self.assertIn("HALLAZGO", r.stdout); self.assertIn("IPv4", r.stdout)

    def test_el_historial_de_git_tambien_se_barre(self):
        with tempfile.TemporaryDirectory() as d:
            g = ["git", "-c", "user.name=t", "-c", "user.email=t" + "@" + "example.test", "-C", d]
            subprocess.run([*g, "init", "-q"], check=True)
            (Path(d) / "docs").mkdir()
            f = Path(d) / "docs/a.md"; f.write_text("uno " + "vz" + "ert")
            subprocess.run([*g, "add", "."], check=True); subprocess.run([*g, "commit", "-qm", "x"], check=True)
            f.write_text("limpio")                                            # el árbol queda limpio, pero el historial no
            subprocess.run([*g, "commit", "-qam", "limpio"], check=True)
            self.assertEqual(b.barre_arbol(d, extra=[]), [])
            self.assertTrue([h for h in b.barre_historial(d, extra=[]) if h[2] == "nombre propio"])


D = "Nes" + "vann"        # el dueño del repo, partido para que este archivo no se delate


class Dueno(unittest.TestCase):
    """El nombre del dueño solo cabe como dueño o autor (LICENSE, README, URL del repo, metadatos del plugin); en cualquier otro lugar el barrido falla."""
    def hallazgos(self, contenido, nombre):
        with arbol(contenido, nombre) as d:
            return {h[2] for h in b.barre_arbol(d, extra=[])}

    def test_cabe_como_dueno_o_autor(self):
        casos = {
            "LICENSE": f"MIT License\n\nCopyright (c) 2026 {D}\n",
            "README.md": f"Autor: {D}\nLicencia: MIT\nRepo: https://github.com/{D}/capataz\n/plugin marketplace add {D}/capataz\n",
            "README.en.md": f"Author: {D}\nLicense: MIT, {D}\n`claude plugin marketplace add {D}/capataz`\n",
            ".claude-plugin/plugin.json": json.dumps({"author": {"name": D, "url": f"https://github.com/{D}"}, "repository": f"https://github.com/{D}/capataz"}, indent=1),
            ".claude-plugin/marketplace.json": json.dumps({"owner": {"name": D}}, indent=1),
        }
        for nombre, txt in casos.items():
            self.assertEqual(self.hallazgos(txt, nombre), set(), nombre)

    def test_no_cabe_en_ningun_otro_lugar(self):
        for nombre in ("docs/perfil.md", "ejemplos/mi-app.md", "skills/tabs/SKILL.md", "scripts/capataz.py", "modulos/buzon_carpeta.py"):
            for txt in (f"Autor: {D}", f"github.com/{D}/capataz", f"Copyright (c) 2026 {D}"):
                self.assertIn("nombre propio", self.hallazgos(txt, nombre), f"{nombre}: {txt}")

    def test_en_los_archivos_permitidos_solo_de_esas_formas(self):
        malos = {
            "README.md": (f"Lo usamos en {D} para sus proyectos", f"Autor: {D} y su equipo de infraestructura", f"Nuestro flujo en {D}: primero A, luego B",
                          f"Repo: https://github.com/{D}/otro-repo", f"{D.lower()} es el dueño"),
            "README.en.md": (f"We built it at {D}",),
            "LICENSE": (f"Copyright (c) 2026 {D} Labs", f"Copyright (c) 2026 {D} para uso interno", f"Trabajo de {D}"),
            ".claude-plugin/plugin.json": ('"description": "hecho en ' + D + ' para su flujo"', '"keywords": ["' + D + '"]'),
        }
        for nombre, txts in malos.items():
            for txt in txts:
                self.assertIn("nombre propio", self.hallazgos(txt, nombre), f"{nombre}: {txt}")

    def test_aunque_sea_dueno_el_resto_de_lo_nuestro_sigue_prohibido(self):
        self.assertIn("nombre propio", self.hallazgos(f"Autor: {D}\nusamos vz" + "ert", "README.md"))
        self.assertIn("nombre propio", self.hallazgos(f"Repo: https://github.com/{D}/capataz y panel.sms" + "masivos.com.mx", "README.md"))

    def test_el_repo_trae_la_licencia_mit_del_dueno(self):
        txt = (RAIZ / "LICENSE").read_text()
        self.assertTrue(txt.startswith("MIT License"))
        self.assertIn(f"Copyright (c) 2026 {D}\n", txt)


class DuenoEnElHistorial(unittest.TestCase):
    """El historial se barre con la misma regla: el dueño cabe en LICENSE/README/metadatos y como autor de commits con su noreply; en un doc no, ni en un mensaje."""
    def repo(self, archivos, autor=f"{D} <{D}@users.noreply.github.com>", mensaje="inicio"):
        d = tempfile.TemporaryDirectory()
        g = ["git", "-c", f"user.name={autor.split(' <')[0]}", "-c", f"user.email={autor.split('<')[1].rstrip('>')}", "-C", d.name]
        limpio = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_AUTHOR_", "GIT_COMMITTER_"))}   # pisarían el autor de la prueba
        subprocess.run([*g, "init", "-q"], check=True)
        for rel, txt in archivos.items():
            f = Path(d.name) / rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(txt)
        subprocess.run([*g, "add", "."], check=True, env=limpio); subprocess.run([*g, "commit", "-qm", mensaje], check=True, env=limpio)
        return d

    def test_la_configuracion_de_git_de_cada_quien_no_cambia_el_resultado(self):
        with self.repo({"LICENSE": f"MIT License\n\nCopyright (c) 2026 {D}\n"}) as d:
            for clave, valor in (("diff.noprefix", "true"), ("color.ui", "always"), ("diff.mnemonicprefix", "true")):
                subprocess.run(["git", "-C", d, "config", clave, valor], check=True)
                self.assertEqual(b.barre_historial(d, extra=[]), [], clave)

    def test_las_variables_de_autor_no_se_cuelan_en_los_repos_de_prueba(self):
        with mock.patch.dict(os.environ, {"GIT_AUTHOR_NAME": "Otra", "GIT_AUTHOR_EMAIL": "otra@" + "example.com"}):
            with self.repo({"docs/a.md": "limpio"}) as d:
                self.assertEqual(b.barre_historial(d, extra=[]), [])

    def test_el_dueno_en_su_lugar_deja_el_historial_limpio(self):
        with self.repo({"LICENSE": f"MIT License\n\nCopyright (c) 2026 {D}\n", "README.md": f"Autor: {D}\nhttps://github.com/{D}/capataz\n", "docs/a.md": "nada"}) as d:
            self.assertEqual(b.barre_historial(d, extra=[]), [])

    def test_el_dueno_fuera_de_su_lugar_o_en_el_mensaje_se_encuentra(self):
        with self.repo({"docs/a.md": f"lo usamos en {D}"}) as d:
            self.assertTrue([h for h in b.barre_historial(d, extra=[]) if h[2] == "nombre propio"])
        with self.repo({"docs/a.md": "limpio"}, mensaje=f"arreglo para {D}") as d:
            self.assertTrue([h for h in b.barre_historial(d, extra=[]) if h[2] == "nombre propio"])

    def test_el_correo_de_un_autor_cualquiera_se_encuentra_y_el_hash_no_estorba(self):
        with self.repo({"docs/a.md": "limpio"}, autor="Ana <ana@" + "example.com>") as d:
            tipos_ = {h[2] for h in b.barre_historial(d, extra=[])}
        self.assertEqual(tipos_, {"correo"})                         # el hash del commit (40 hex) no cuenta como secreto


class LoDemasPrivado(unittest.TestCase):
    """Clientes, proyectos, servidores, herramientas internas y nombres viejos: nada de eso puede aparecer, ni siquiera en el README."""
    def test_prohibido_en_cualquier_archivo_incluido_el_readme(self):
        cosas = [("n" + "ó", "mada Tours"), ("panel.", "n" + "omadatours.mx"), ("el VP", "S"), ("VP", "S de producción"), ("look", "out"), ("orquest", "ador"),
                 ("orquest", "ador-herdr"), ("checkpoint-", "3t"), ("3-tier", "-memory"), ("bandeja" + "@", "algo"), ("vz", "ert"), ("SMS ", "Masivos")]
        for a, c in cosas:
            for nombre in ("README.md", "docs/buzon.md", "skills/bandeja/SKILL.md", "modulos/buzon_carpeta.py"):
                self.assertIn("nombre propio", tipos(f"nota {a}{c} fin", nombre), f"{nombre}: {a}{c}")

    def test_nombres_de_personas_de_la_lista_local_se_buscan_tambien_en_el_readme(self):
        with arbol("conversé con Fulanito", "README.md") as d:
            self.assertTrue(b.barre_arbol(d, extra=[re.compile("fulanito", re.I)]))

    def test_no_queda_ningun_nombre_viejo_en_el_arbol(self):
        viejo = re.compile("orquest" + "ador|ORQUES" + "TA_|orquest" + "a\\.py|orquest" + "a-herdr", re.I)
        for rel in b.archivos(RAIZ):
            self.assertIsNone(viejo.search((RAIZ / rel).read_text(errors="replace")), rel)
            self.assertIsNone(viejo.search(rel), rel)


class EsUnPlugin(unittest.TestCase):
    def test_manifiesto_y_comandos(self):
        m = json.loads((RAIZ / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(m["name"], "capataz"); self.assertEqual(m["license"], "MIT"); self.assertEqual(m["repository"], f"https://github.com/{D}/capataz")
        mk = json.loads((RAIZ / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual([x["name"] for x in mk["plugins"]], ["capataz"])
        skills = sorted(p.parent.name for p in (RAIZ / "skills").glob("*/SKILL.md"))
        self.assertEqual(skills, ["bandeja", "capataz", "hilos", "sesiones", "tabs"])          # /capataz, /capataz:tabs, :hilos, :sesiones, :bandeja
        for s in skills:
            cab = (RAIZ / "skills" / s / "SKILL.md").read_text().split("---")[1]
            self.assertRegex(cab, rf"(?m)^name: {s}$"); self.assertRegex(cab, r"(?m)^description: .{80,}")

    def test_los_skills_apuntan_al_script_del_plugin_y_a_cosas_que_existen(self):
        for f in (RAIZ / "skills").glob("*/SKILL.md"):
            txt = f.read_text()
            self.assertNotIn("CLAUDE_SKILL_DIR", txt, f)                                  # en un plugin el script vive en la raíz, no en la carpeta del skill
            for ref in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+?)(?=[`\s)\"]|$)", txt):
                self.assertTrue((RAIZ / ref.rstrip(".,")).exists(), f"{f.parent.name}: {ref}")

    def test_la_bandeja_es_condicional_y_no_trae_nada_propio(self):
        txt = (RAIZ / "skills/bandeja/SKILL.md").read_text()
        self.assertIn("SOLO existe si el perfil enciende un módulo de buzón", txt); self.assertIn("NO APLICA", txt)


if __name__ == "__main__":
    unittest.main()
