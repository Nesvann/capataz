#!/usr/bin/env python3
"""Pruebas de capataz.py y perfil.py: herdr falso, proyectos, perfiles y HOME temporales. No toca tabs ni proyectos reales.
Correr con `python3 -I test_capataz.py` (no hereda PYTHONPATH ni la carpeta del script: lo pone el propio archivo)."""
import datetime as dt, json, os, stat, subprocess, sys, tempfile, unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import capataz as o  # noqa: E402
import perfil as pf  # noqa: E402

HOY = dt.date(2026, 12, 14)
G = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = Path(self.tmp.name).resolve()
        self.home, self.ws = t / "home", t / "workspace"
        self.proys = self.ws / "projects"
        (self.ws / "memory").mkdir(parents=True)          # el workspace también tiene memory/
        (self.ws / "memory" / "_pendientes.md").write_text("- [ ] del workspace — _revisar: 2026-12-01_\n")
        self.repo, self.carpeta, self.pelona = (self.proys / n for n in ("repo", "carpeta", "pelona"))
        for p in (self.repo / "memory" / "plans", self.carpeta / "memory", self.pelona / "sub"):
            p.mkdir(parents=True)
        subprocess.run([*G, "init", "-q", str(self.repo)], check=True)
        subprocess.run([*G, "-C", str(self.repo), "commit", "-q", "--allow-empty", "-m", "x"], check=True)
        self.wt = self.proys / "repo-wt-x"
        subprocess.run([*G, "-C", str(self.repo), "worktree", "add", "-q", str(self.wt)], check=True)
        self.perfil = {"nombre": "t", "nivel": 2, "raiz": None, "contenedor": self.proys, "modulos": {"memoria", "pr"}, "modulos_externos": [], "modulo": {},
                       "contexto": {}, "memoria": {}, "hilo": {}, "confianza": True, "texto": "", "reglas": "",
                       "comando": {"claude": {"guardar": "/g", "salir": "/s", "retomar": "/r", "limpiar": "/l"}}, "archivo": Path("t.md")}
        viejo = o.PERFIL
        o.PERFIL = self.perfil
        self.addCleanup(setattr, o, "PERFIL", viejo)
        o.proyecto.cache_clear()


class Proyecto(Base):
    def test_repo_worktree_y_subcarpeta_son_el_mismo(self):
        (self.repo / "panel").mkdir()
        for p in (self.repo, self.wt, self.repo / "panel"):
            self.assertEqual(o.proyecto(str(p)), self.repo)

    def test_carpeta_sin_git(self):
        self.assertEqual(o.proyecto(str(self.carpeta / "memory")), self.carpeta)

    def test_carpeta_sin_memoria_no_se_confunde_con_el_workspace(self):
        self.assertEqual(o.proyecto(str(self.pelona / "sub")), self.pelona)
        self.assertEqual(o.pendientes(self.pelona, HOY), ([], None))

    def test_fuera_del_alcance_o_en_la_raiz_no_hay_proyecto(self):
        for p in (self.home, self.ws, self.proys, Path("/no/existe")):
            self.assertIsNone(o.proyecto(str(p)), p)


class Hilo(unittest.TestCase):
    def test_marcas(self):
        casos = {
            "🧵 Hilo: promos": "promos", "**🧵 Hilo: portadas**": "portadas", "🧵 Hilo: **portadas**": "portadas",
            "🧵 Hilo: `cobros`.": "cobros", "Retomamos: 🧵 cobros — Cobros": "cobros",
            "🧵 facturas — fase 4-5 de 5": "facturas",
            "✅ candado terminó (2026-12-11). Este retomar abre 🧵 vuelos": "vuelos",
            "Retomamos: ✅ a terminó. Este retomar abre 🧵 b": "b",
            "la marca 🧵 Hilo: en medio de una frase": None, "nada": None,
        }
        for texto, hilo in casos.items():
            self.assertEqual(o.hilo_de(texto), hilo, texto)

    def test_bloque_de_codigo_solo_cuenta_si_es_el_retomar_propio(self):
        self.assertIsNone(o.hilo_de("Pásale esto:\n```\nPara: alguien\n🧵 Hilo: ajeno\n```"))
        self.assertEqual(o.hilo_de("```\nRetomamos: 🧵 propio — x\n```"), "propio")
        self.assertEqual(o.hilo_de("```\n🧵 propio — fase 1\nRetomamos: x\n```"), "propio")

    def test_gana_la_ultima(self):
        self.assertEqual(o.hilo_de("🧵 Hilo: uno\n\n🧵 Hilo: dos"), "dos")


class Pendientes(Base):
    def pon(self, *lineas):
        (self.repo / "memory" / "_pendientes.md").write_text("\n".join(lineas))
        return o.pendientes(self.repo, HOY)

    def test_vencido_hoy_y_manana_si_futuro_no(self):
        v, total = self.pon("## Alta prioridad",
            "- [ ] a — _id: p-0000000001_ — _revisar: 2026-12-12_", "- [ ] b — _id: p-0000000002_ — _revisar: 2026-12-14_",
            "- [ ] c — _id: p-0000000003_ — _revisar: 2026-12-16_", "- [ ] d — _id: p-0000000004_ — _revisar: 2026-12-17_",
            "- [x] e — _id: p-0000000005_ — _revisar: 2026-12-01_", "- [ ] f — _id: p-0000000006_")
        self.assertEqual([p["id"][-1] for p in v], ["1", "2", "3"])
        self.assertEqual(total, 5)

    def test_fecha_escrita_en_el_texto(self):
        v, _ = self.pon("- [ ] sus respuestas antes del 14 dic — _creado: 2026-12-14_ — _id: p-0000000001_",
                        "- [ ] antes del cierre del 15-dic: x — _id: p-0000000002_",
                        "- [ ] quedó medido el 2026-12-11 — _creado: 2026-12-15_ — _id: p-0000000003_",
                        "- [ ] reel el sáb 19 de diciembre — _id: p-0000000004_")
        self.assertEqual([p["id"][-1] for p in v], ["1", "2"])

    def test_campos_pegados_sin_espacio(self):
        v, _ = self.pon("- [ ] a — _id: p-0000000001_— _actualizado: 2026-11-10_ — _revisar: 2026-12-14_")
        self.assertEqual(v[0]["id"], "p-0000000001")

    def test_fecha_de_enero_vista_en_diciembre(self):
        self.assertEqual(o.fecha_en_texto("antes del 1 ene", dt.date(2026, 12, 31)), dt.date(2027, 1, 1))

    def test_prioridad_bloqueo_y_hilo(self):
        (self.repo / "memory/plans/plan-x.md").write_text("---\napodo: promos\nstatus: active\n---\n# X\n")
        v, _ = self.pon("## 🔴 Alta", "- [ ] a — _id: p-0000000001_ — _revisar: 2026-12-12_ — _relacionado: plan-x, p-1_",
                        "## Media prioridad", "- [ ] 🧵 otro · b — _id: p-0000000002_ — _bloqueado: que el proveedor conteste_ — _revisar: 2026-12-12_")
        self.assertEqual([(p["prio"], p["hilos"], p["bloqueado"]) for p in v],
                         [("alta", {"promos"}, ""), ("media", {"otro"}, "que el proveedor conteste")])


class Pantalla(unittest.TestCase):
    RAYA = "─" * 30

    def test_modal(self):
        self.assertTrue(o.hay_modal("¿Cuál?\n❯ 1. Sí\n  2. No\n\nEnter to select · ↑/↓ to navigate · Esc to cancel"))
        self.assertTrue(o.hay_modal("Do you want to proceed?\n❯ 1. Yes\n  2. No"))
        # Confirmación de un servidor MCP: no trae números ni «Enter to select» (caso real de otro agente).
        self.assertTrue(o.hay_modal("MCP server “x” requests your input\n  Apply?\n    Accept  ❯ Decline\n  ↑/↓ to navigate · Esc to cancel"))
        self.assertFalse(o.hay_modal(f"1. uno\n2. dos\n{self.RAYA}\n❯ \n{self.RAYA}\n  Model: x"))

    def test_caja(self):
        self.assertEqual(o.caja(f"hola\n{self.RAYA}\n❯ \n{self.RAYA}\n  Model"), "")
        self.assertEqual(o.caja(f"hola\n{self.RAYA}\n❯ a medias\n{self.RAYA}\n  Model"), "a medias")
        self.assertIsNone(o.caja("sin caja"))
        for vacia in ('[⧉ 23 lines selected] Try "edit index.ts to…"', 'Try "fix lint errors"', "[⧉ 2 lines selected]"):
            self.assertEqual(o.caja(f"{self.RAYA}\n❯ {vacia}\n{self.RAYA}\n"), "", vacia)          # tab recién abierto
        self.assertEqual(o.caja(f"{self.RAYA}\n❯ Try otra cosa\n{self.RAYA}\n"), "Try otra cosa")

    def test_sugerencia(self):
        self.assertTrue(o.es_sugerencia("x\n❯\xa0\x1b[0m\x1b[2mdame el cierre\x1b[0m\n"))
        for escrito in ("❯ a medias", "❯ \x1b[0ma medias\x1b[0m", "❯ hola \x1b[2mresto\x1b[0m", "❯ \x1b[2mgris\x1b[0m y mío", "❯ ", ""):
            self.assertFalse(o.es_sugerencia(escrito), escrito)

    def test_contexto(self):
        self.assertEqual(o.contexto_k("Total: 62.6M | Context: [██░░] 349k/1000k (35%)"), 349)

    def test_contexto_de_la_barra_corta(self):
        casos = {"  Model: Sonnet 5.5 | Ctx: 243.4k | ⎇ una-rama | (+10,-228)": 243, "Ctx: 256.8k": 256, "Model: X │ Ctx: 1.2M │ y": 1200,
                 "  4. Leer el contexto de la barra (Ctx: 256.8k). Hoy no avisa": None, "la barra dice Ctx: 900k en la otra máquina": None,
                 "Model: X | Ctx Used: 25.6% | y": None, "Model: X | Ctx: 45% | y": None}
        for texto, k in casos.items():
            self.assertEqual(o.contexto_k(texto), k, texto)
        self.assertEqual(o.contexto_k("| Ctx: 10k |\nContext: [█] 300k/1000k"), 300)          # gana la última, sea cual sea el formato
        self.assertEqual(o.contexto_k("Context: [█] 300k/1000k\nModel | Ctx: 120.0k"), 120)


HERDR = '''#!/usr/bin/env python3
import json,os,sys
a=sys.argv[1:]; d=json.load(open(os.environ["FALSO"])); open(os.environ["FALSO"]+".log","a").write(" ".join(a)+"\\n")
if a[:2]==["agent","list"]: print(json.dumps({"result":{"agents":d["agents"]}}))
elif a[:2]==["tab","list"]: print(json.dumps({"result":{"tabs":d["tabs"]}}))
elif a[:2]==["agent","get"]: print(json.dumps({"result":{"agent":next(x for x in d["agents"] if x["pane_id"]==a[2])}}))
elif a[:2]==["agent","read"]: print(d["pantalla"].get(a[2],""))
elif a[:2]==["pane","process-info"]: print(json.dumps({"result":{"process_info":{"foreground_process_group_id":d.get("pids",{}).get(a[3])}}}))
else: sys.exit("no permitido: "+" ".join(a))
'''
LIMPIA = "─" * 30 + "\n❯ \n" + "─" * 30 + "\n  Context: [█░] 349k/1000k"


class Punta(Base):
    """La orden completa, como la corre la skill."""
    def setUp(self):
        super().setUp()
        b = self.home / "bin"; b.mkdir(parents=True)
        (b / "herdr").write_text(HERDR); (b / "gh").write_text("#!/bin/sh\necho '[]'\n")
        (b / "ps").write_text('#!/bin/sh\ncat "$FALSO.ps"\n')
        for f in b.iterdir(): f.chmod(f.stat().st_mode | stat.S_IXUSR)
        self.fondo = set()                                    # panes cuyo agente tiene un shell en segundo plano
        self.ordenes = {}                                     # pane -> lo que corre ese shell (por omisión, un ci.sh)
        self.datos = self.home / "falso.json"
        self.perfiles = self.home / "perfiles"; self.perfiles.mkdir()
        self.escribe_perfil()
        self.env = {"CAPATAZ_ESPERA_GH": "0", **os.environ, "HOME": str(self.home), "PATH": f"{b}:{os.environ['PATH']}", "FALSO": str(self.datos),
                    "CAPATAZ_PERFILES": str(self.perfiles), "HERDR_PANE_ID": "w1:p1", "HERDR_WORKSPACE_ID": "w1", "CAPATAZ_HOY": "2026-12-14"}
        (self.repo / "memory/plans/plan-facturas.md").write_text("---\napodo: facturas\nstatus: active\n---\n")
        (self.repo / "memory/_pendientes.md").write_text(
            "## Alta\n- [ ] antes del cierre — _id: p-fa00000001_ — _relacionado: plan-facturas_ — _revisar: 2026-12-12_\n")
        self.agentes = [self.ag("w1:p1", self.repo, "working"), self.ag("w1:p2", self.wt, "idle"),
                        self.ag("w9:p3", self.carpeta, "idle"), self.ag("w3:p4", self.home, "idle")]
        self.etiquetas = {"w1:p1": "capataz", "w1:p2": "bugs", "w9:p3": "otro", "w3:p4": "SECRETO-AJENO"}
        self.pantalla = {p: LIMPIA for p in self.etiquetas}
        t = self.home / ".claude/projects/x"; t.mkdir(parents=True)
        (t / "s-w1:p2.jsonl").write_text(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "text", "text": "🧵 Hilo: **facturas**\nTerminé. Próximo paso: medir el cierre (p-fa00000001)."}]}}) + "\n")

    def escribe_perfil(self, modulos="memoria, pr", extra="", reglas="REGLA-DE-PRUEBA: no escribas a clientes."):
        mods = f"modulos: {modulos}\n" if modulos else ""
        (self.perfiles / "t.md").write_text(f"---\nnombre: t\ncontenedor: {self.proys}\n{mods}"
            f"comando.claude.guardar: /g\ncomando.claude.salir: /s\ncomando.claude.retomar: /r\n{extra}---\n{reglas}\n")

    def ag(self, pane, cwd, est, agente="claude", ws="w1"):
        return {"workspace_id": ws, "agent": agente, "pane_id": pane, "tab_id": pane.replace(":p", ":t"), "cwd": str(cwd), "agent_status": est,
                "state_change_seq": 7, "agent_session": {"value": f"s-{pane}"}, "terminal_title_stripped": "t"}

    def corre(self, *a, cwd=None):
        tabs = [{"tab_id": p.replace(":p", ":t"), "label": l} for p, l in self.etiquetas.items()]
        pids = {a["pane_id"]: 1000 + i for i, a in enumerate(self.agentes)}
        Path(f"{self.datos}.ps").write_text("".join(f"{pids[x] + 5000} {pids[x]} /bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-1.sh && eval '{self.ordenes.get(x, "./ci.sh")}'\n"
            for x in self.fondo) + "".join(f"{n + 9000} {n} node servidor-mcp --token SECRETO-DE-PROCESO\n" for n in pids.values()))
        self.datos.write_text(json.dumps({"agents": self.agentes, "tabs": tabs, "pantalla": self.pantalla, "pids": pids}))
        return subprocess.run([sys.executable, str(AQUI / "capataz.py"), *a], cwd=cwd or self.repo, env=self.env,
                              capture_output=True, text=True)

    def test_pasada(self):
        r = self.corre("pasada")
        self.assertEqual(r.returncode, 0, r.stderr)
        for s in ("bugs", "facturas", "Próximo paso: medir", "349k", "p-fa00000001", "VENCIDO"):
            self.assertIn(s, r.stdout)
        self.assertNotIn("SECRETO-AJENO", r.stdout)
        self.assertNotIn("otro", r.stdout)
        log = Path(str(self.datos) + ".log").read_text()
        # de otro workspace solo se miran sus procesos (para contar cupos): nunca su pantalla ni nada más
        self.assertFalse([l for l in log.splitlines() if "w3:p4" in l and not l.startswith("pane process-info ")])
        self.assertFalse([l for l in log.splitlines() if l.split()[1] not in ("list", "read", "get", "process-info")])

    def test_lo_urgente_no_se_esconde_aunque_espere_a_alguien(self):
        """Falla vista: el cierre de facturas quedó en «y 47 más» por estar bloqueado."""
        relleno = [f"- [ ] r{i} — _id: p-10000000{i:02d}_ — _revisar: 2026-12-13_" for i in range(30)]
        relleno.append("- [ ] media de hoy — _id: p-000000000d_ — _revisar: 2026-12-14_")
        (self.repo / "memory/_pendientes.md").write_text("\n".join(["## Media", *relleno, "## Alta",
            "- [ ] sin tab y alta — _id: p-000000000a_ — _bloqueado: que el proveedor conteste_ — _revisar: 2026-12-12_",
            "- [ ] alta dormida — _id: p-000000000b_ — _revisar: 2026-10-01_",
            "- [ ] de mañana — _id: p-000000000c_ — _relacionado: plan-facturas_ — _revisar: 2026-12-15_",
            "- [ ] antes del cierre — _id: p-fa00000001_ — _relacionado: plan-facturas_ — _bloqueado: que el proveedor conteste_ — _revisar: 2026-12-12_"]))
        sal = self.corre("pasada").stdout.split("== PENDIENTES")[1].splitlines()
        self.assertTrue(sal[1].startswith("p-fa00000001"), sal[1])
        self.assertIn("espera: que el proveedor conteste", sal[1])
        self.assertTrue(sal[2].startswith("p-000000000c"), sal[2])
        self.assertTrue(sal[3].startswith("p-000000000a"), sal[3])
        self.assertIn("p-000000000b", "\n".join(sal))                   # lo de prioridad alta nunca se recorta
        self.assertIn("p-000000000d", "\n".join(sal))                   # ni lo que vence hoy (pasó con p-a5073dc439)
        self.assertIn("y 21 más, ninguno de prioridad alta ni que venza hoy", "\n".join(sal))

    def test_una_nota_corta_al_final_no_tapa_la_respuesta(self):
        """Falla vista: el tab contestó con cifras y después puso «no quedó en la ficha»; solo se veía la nota."""
        t = self.home / ".claude/projects/x/s-w1:p2.jsonl"
        t.write_text("\n".join(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": x}]}})
                               for x in ("VIEJO " + "x" * 600, "LA RESPUESTA " + "y" * 600, "nota corta")) + "\n")
        sal = self.corre("pasada").stdout
        self.assertIn("LA RESPUESTA", sal); self.assertIn("nota corta", sal); self.assertNotIn("VIEJO", sal)

    def test_lo_que_cita_un_tab_sale_aunque_no_tenga_fecha(self):
        """Falla vista: «Hoy 2026-12-11 después de las 21:20» no tenía _revisar y solo se veía en el final del tab."""
        t = self.home / ".claude/projects/x/s-w1:p2.jsonl"
        t.write_text(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "suma p-00000000aa y p-00000000bb"}]}}) + "\n")
        (self.repo / "memory/_pendientes.md").write_text("- [ ] Hoy 2026-12-11 después de las 21:20: medir — _id: p-00000000aa_\n"
            "- [ ] mandar el aviso — _id: p-00000000bb_\n- [ ] nadie lo cita, 2026-12-11 — _id: p-00000000cc_\n")
        sal = self.corre("pasada").stdout.split("== PENDIENTES")[1]
        self.assertIn("p-00000000aa | VENCIDO hace 3 d (fecha del texto)", sal)
        self.assertIn("p-00000000bb | sin fecha, lo cita el tab", sal)
        self.assertNotIn("p-00000000cc", sal)

    def test_hilo_de_memoria_sale_en_un_renglon(self):
        """Falla vista: con los 246 pendientes ya repartidos, el 21-dic salían 37 de revisar-uso, uno por renglón, y tapaban lo demás."""
        (self.repo / "memory/plans/plan-rev.md").write_text("---\napodo: revisar-uso\nstatus: active\ntipo: hilo-memoria\n---\n"
            "## Estado\nPróxima acción: 2026-12-21 — barrido con SELECT en producción\n")
        lineas = [f"- [ ] ver {i} — _id: p-20000000{i:02d}_ — _relacionado: plan-rev_ — _revisar: 2026-12-1{i % 3}_" for i in range(5)]
        (self.repo / "memory/_pendientes.md").write_text("\n".join(["## Media", *lineas, "## Alta",
            "- [ ] alta del hilo — _id: p-00000000ee_ — _relacionado: plan-rev_ — _revisar: 2026-12-14_"]))
        sal = self.corre("pasada").stdout
        self.assertNotIn("p-2000000001", sal)
        self.assertIn("p-00000000ee", sal.split("== PENDIENTES")[1])            # lo alto nunca se junta
        self.assertRegex(sal, r"🧵 revisar-uso \| 5 en fecha \(5 vencidos, el más viejo hace 4 d\) \| plan-rev.*barrido con SELECT")

    def test_desde_el_worktree_lee_la_memoria_principal(self):
        (self.wt / "memory").mkdir(); (self.wt / "memory/_pendientes.md").write_text("- [ ] COPIA VIEJA — _revisar: 2026-12-01_\n")
        self.assertNotIn("COPIA VIEJA", self.corre("pasada", cwd=self.wt).stdout)

    def test_fuera_del_alcance_no_arranca(self):
        r = self.corre("pasada", cwd=self.home)
        self.assertNotEqual(r.returncode, 0); self.assertIn("NO ARRANCO", r.stderr)

    def test_dos_capataces(self):
        self.agentes.append(self.ag("w1:p5", self.repo, "idle")); self.pantalla["w1:p5"] = LIMPIA
        for nombre in ("capataz", "capataz-demo"):
            self.etiquetas["w1:p5"] = nombre
            self.assertIn("OTRO CAPATAZ", self.corre("pasada").stdout)
            self.assertNotEqual(self.corre("puede", "w1:p2").returncode, 0)

    def test_puede(self):
        self.assertEqual(self.corre("puede", "w1:p2").returncode, 0)
        for pane in ("w1:p1", "w9:p3", "w3:p4", "w7:p7"):                # yo, otro proyecto, fuera, no existe
            self.assertNotEqual(self.corre("puede", pane).returncode, 0, pane)
        self.pantalla["w1:p2"] = LIMPIA.replace("❯ ", "❯ a medias")
        self.assertNotEqual(self.corre("puede", "w1:p2").returncode, 0)
        self.pantalla["w1:p2"] = "Do you want to proceed?\n❯ 1. Yes"
        self.assertNotEqual(self.corre("puede", "w1:p2").returncode, 0)
        self.pantalla["w1:p2"] = LIMPIA; self.agentes[1]["agent_status"] = "working"
        self.assertNotEqual(self.corre("puede", "w1:p2").returncode, 0)

    def test_bitacora_no_escribe_en_el_proyecto(self):
        antes = subprocess.run(["git", "-C", str(self.repo), "status", "--porcelain"], capture_output=True, text=True).stdout
        self.assertEqual(self.corre("anota", "acertada", "cierre de facturas").returncode, 0)
        self.assertEqual(self.corre("anota", "falsa", "nada que decidir").returncode, 0)
        self.assertIn("2 tarjetas, 1 falsas", self.corre("bitacora").stdout)
        self.assertEqual(antes, subprocess.run(["git", "-C", str(self.repo), "status", "--porcelain"], capture_output=True, text=True).stdout)


MODULO_FALSO = '''
NOMBRE = "mi-modulo"
CLAVES = {"saludo"}
CONTRATO = 1
REQUISITOS = {"cerrar": ("guardar",)}
BLOQUEA = %(bloquea)s

def configura(perfil, raiz):
    global SALUDO
    SALUDO = perfil["modulo"].get("mi-modulo", {}).get("saludo", "hola")

def pasada(raiz):
    if %(falla)s:
        raise RuntimeError("se rompió adrede")
    return [f"{SALUDO} desde mi-modulo en {raiz.name}"]

def avisos(tabs):
    return ["AVISO-DE-MI-MODULO"]

def bloqueos(raiz):
    return ["bloqueo de mi-modulo: otro supervisor vivo"] if BLOQUEA else []

def main(args):
    print("CLI de mi-modulo:", *args)
'''


class Cupos(Punta):
    """Cupos de tabs y nivel urgente. p2 es el tab quieto del proyecto; los demás agentes solo se cuentan."""
    def trabajando(self, n, agente="claude"):
        desde = len(self.agentes)                                          # en herdr no hay dos panes con el mismo id
        self.agentes += [self.ag(f"w5:p{desde + i}", self.home / "ajeno", "working", agente=agente) for i in range(n)]

    def si(self, *a):
        r = self.corre(*a)
        self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("SÍ", r.stdout)
        return r.stdout

    def no(self, *a):
        r = self.corre(*a)
        self.assertNotEqual(r.returncode, 0, r.stdout)
        return r.stderr

    def test_cuatro_trabajando_y_la_reserva_es_solo_de_lo_urgente(self):
        self.trabajando(3)                                                # el capataz (w1:p1, working) no cuenta
        self.si("permite", "abrir"); self.si("puede", "w1:p2")
        self.trabajando(1, agente="codex")                                # otro proyecto y otra IA también cuentan
        for orden in (("permite", "abrir"), ("permite", "abrir", "alta"), ("puede", "w1:p2"), ("puede", "w1:p2", "media")):
            self.assertIn("sin cupo: 4 tabs ocupados", self.no(*orden))
        self.si("permite", "abrir", "urgente"); self.si("puede", "w1:p2", "urgente")
        self.trabajando(1)
        self.no("permite", "abrir", "urgente"); self.no("puede", "w1:p2", "urgente")

    def test_el_perfil_cambia_los_topes(self):
        self.escribe_perfil(extra="tabs.activos: 1\ntabs.reserva_urgente: 0\n")
        self.trabajando(1)
        self.no("permite", "abrir"); self.no("puede", "w1:p2", "urgente")

    def test_abiertos_por_omision_solo_avisa_y_con_la_clave_frena(self):
        self.agentes += [self.ag(f"w6:p{i}", self.home / "ajeno", "idle") for i in range(4)]        # 8 abiertos
        self.si("permite", "abrir")
        self.assertIn("AVISO: 8 tabs abiertos", self.corre("pasada", "tabs").stdout)
        self.escribe_perfil(extra="tabs.abiertos: 8\n")
        for nivel in ((), ("urgente",)):
            self.assertIn("8 tabs abiertos y el tope es 8", self.no("permite", "abrir", *nivel))
        self.si("puede", "w1:p2")                                         # escribir a un tab quieto no abre nada

    def test_memoria_minima(self):
        self.escribe_perfil(extra="maquina.libre_gb: 999999\n")
        (self.home / "bin/vm_stat").write_text("#!/bin/sh\necho 'page size of 4096 bytes'\nfor n in free inactive speculative; do echo \"Pages $n: 1000.\"; done\n")
        (self.home / "bin/vm_stat").chmod(0o755)
        for nivel in ((), ("urgente",)):
            self.assertIn("memoria libre", self.no("permite", "abrir", *nivel))
        self.si("puede", "w1:p2")

    def test_si_no_se_puede_medir_la_memoria_avisa_y_no_frena(self):
        viejo = o.ram_libre_gb
        o.ram_libre_gb = lambda: None
        self.addCleanup(setattr, o, "ram_libre_gb", viejo)
        o.PERFIL["maquina"] = {"libre_gb": 4.0}
        self.assertEqual(o.sin_cupo_abrir(0, 0), "")

    def test_la_pasada_dice_el_cupo_sin_nombrar_ajenos(self):
        self.trabajando(4)
        sal = self.corre("pasada").stdout
        self.assertIn("ocupados 4 de 4 (+1 para urgentes) · abiertos 8", sal)
        self.assertIn("NO lances trabajo nuevo", sal); self.assertIn("lo urgente sí cabe", sal)
        self.assertNotIn("SECRETO-AJENO", sal); self.assertNotIn("w5:p0", sal)
        log = Path(str(self.datos) + ".log").read_text()
        self.assertNotIn("w5:p", log)                                     # se cuentan, no se leen

    def test_rotar_tambien_espera_cupo(self):
        self.assertIn("rotar ahora: SÍ", self.corre("pasada", "sesiones").stdout)
        self.trabajando(4)
        self.assertIn("rotar ahora: NO — sin cupo", self.corre("pasada", "sesiones").stdout)

    def test_nivel_inventado_no_pasa(self):
        for orden in (("puede", "w1:p2", "ya"), ("permite", "abrir", "URGENTE")):
            self.no(*orden)

    def test_perfil_sin_aprobar_no_sube_los_topes(self):
        p = {"comando": {}, "modulo": {}, "modulos_externos": [], "modulos": set(), "tabs": {"activos": 99}, "maquina": {"libre_gb": 1.0}}
        self.assertEqual((pf.sin_confianza(p)["tabs"], p["maquina"]), ({}, {}))

    def test_claves_mal_escritas_se_rechazan(self):
        for extra in ("tabs.activos: 0", "tabs.activos: muchos", "tabs.abiertos: 0", "tabs.reserva_urgente: -1", "maquina.libre_gb: 0",
                      "maquina.libre_gb: 4GB", "tabs.maximo: 3"):
            self.escribe_perfil(extra=extra + "\n")
            self.assertIn("NO ARRANCO", self.no("permite", "abrir"), extra)


class Workspace(Punta):
    """Falla reproducida: con la carpeta de un proyecto, desde cualquier workspace se listaban y se escribían sus tabs de otro. El capataz
    solo orquesta el workspace de herdr donde arrancó. p7 es del MISMO proyecto, pero vive en w2."""
    def setUp(self):
        super().setUp()
        self.agentes.append(self.ag("w2:p7", self.repo, "idle", ws="w2"))
        self.etiquetas["w2:p7"] = "TAB-DE-OTRO-WORKSPACE"
        self.pantalla["w2:p7"] = "PANTALLA-AJENA\n" + LIMPIA
        self.escribe_perfil(extra="comando.claude.limpiar: /l\n")

    def test_ni_se_lista_ni_se_lee(self):
        sal = self.corre("pasada").stdout
        self.assertIn("bugs", sal)
        for s in ("TAB-DE-OTRO-WORKSPACE", "PANTALLA-AJENA", "w2:p7"):
            self.assertNotIn(s, sal)
        log = Path(str(self.datos) + ".log").read_text().splitlines()
        self.assertFalse([l for l in log if "w2:p7" in l and not l.startswith("pane process-info ")])   # solo sus procesos, para el conteo

    def test_ni_se_le_escribe_rota_ni_se_le_manda_nada(self):
        for orden in (("puede", "w2:p7"), ("permite", "rotar", "w2:p7"), ("permite", "reiniciar", "w2:p7"), ("comando", "w2:p7", "salir")):
            r = self.corre(*orden)
            self.assertNotEqual(r.returncode, 0, (orden, r.stdout))
            self.assertIn("de este workspace", r.stderr)

    def test_desde_otro_workspace_no_se_ven_los_de_este(self):
        self.env["HERDR_WORKSPACE_ID"] = "w3"
        sal = self.corre("pasada").stdout
        self.assertIn("== TABS (0)", sal)
        self.assertNotEqual(self.corre("puede", "w1:p2").returncode, 0)

    def test_un_agente_sin_workspace_declarado_queda_fuera(self):
        del self.agentes[1]["workspace_id"]
        self.assertNotEqual(self.corre("puede", "w1:p2").returncode, 0)

    def test_sin_workspace_no_arranca_y_lo_dice(self):
        self.env.pop("HERDR_WORKSPACE_ID")
        for orden in (("pasada",), ("pasada", "tabs"), ("pasada", "hilos"), ("puede", "w1:p2"), ("permite", "abrir"), ("permite", "rotar", "w1:p2"),
                      ("comando", "w1:p2", "salir")):
            r = self.corre(*orden)
            self.assertNotEqual(r.returncode, 0, (orden, r.stdout))
            self.assertIn("HERDR_WORKSPACE_ID", r.stderr, orden)
        self.assertFalse(Path(str(self.datos) + ".log").exists())            # ni siquiera le preguntó a herdr
        self.assertEqual(self.corre("perfil").returncode, 0)                 # lo que no toca tabs sigue sirviendo

    def test_el_conteo_de_cupos_si_es_de_toda_la_maquina(self):
        self.agentes += [self.ag(f"w5:p{i}", self.home / "ajeno", "working", ws="w5") for i in range(4)]
        self.assertIn("sin cupo: 4 tabs ocupados", self.corre("permite", "abrir").stderr)


class Urgente(Base):
    def pon(self, *lineas):
        (self.repo / "memory" / "_pendientes.md").write_text("\n".join(lineas))
        return {p["id"][-1]: p["prio"] for p in o.pendientes(self.repo, HOY)[0]}

    def test_se_marca_por_encabezado_o_por_campo_y_sale_sin_fecha(self):
        v = self.pon("## Urgente", "- [ ] a — _id: p-0000000001_",
                     "## Media", "- [ ] b — _id: p-0000000002_ — _prioridad: urgente_", "- [ ] c — _id: p-0000000003_",
                     "- [ ] d — _id: p-0000000004_ — _revisar: 2027-03-01_ — _prioridad: urgente_")
        self.assertEqual(v, {"1": "urgente", "2": "urgente", "4": "urgente"})

    def test_no_urgente_no_es_urgente(self):
        for cab in ("## No urgente", "## Poco urgente", "## Baja, no urgente", "## Baja (urgente si truena)"):
            self.assertNotEqual(o.prioridad_de(cab), "urgente", cab)
        self.assertEqual(o.prioridad_de("## 🔴 Alta / urgentes"), "urgente")


class UrgenteEnLaPasada(Punta):
    def test_va_primero_y_no_se_recorta(self):
        relleno = [f"- [ ] r{i} — _id: p-10000000{i:02d}_ — _revisar: 2026-12-14_" for i in range(15)]
        (self.repo / "memory/_pendientes.md").write_text("\n".join(["## Alta",
            "- [ ] con tab — _id: p-fa00000001_ — _relacionado: plan-facturas_ — _revisar: 2026-12-12_", *relleno,
            "## Media", "- [ ] se cayó — _id: p-00000000ee_ — _prioridad: urgente_"]))
        sal = self.corre("pasada").stdout.split("== PENDIENTES")[1].splitlines()
        self.assertTrue(sal[1].startswith("p-00000000ee | sin fecha | urgente"), sal[1])
        self.assertTrue(sal[2].startswith("p-fa00000001"), sal[2])


class MuchosUrgentes(Punta):
    def test_ni_uno_se_recorta_aunque_pasen_del_tope(self):
        (self.repo / "memory/_pendientes.md").write_text("\n".join(["## Urgente",
            *[f"- [ ] u{i} — _id: p-20000000{i:02d}_" for i in range(o.TOPE_PEND + 3)]]))
        sal = self.corre("pasada", "hilos").stdout
        for i in range(o.TOPE_PEND + 3):
            self.assertIn(f"p-20000000{i:02d}", sal)


class BarraCorta(Punta):
    def test_la_pasada_marca_lleno(self):
        self.pantalla["w1:p2"] = "─" * 30 + "\n❯ \n" + "─" * 30 + "\n  Model: Sonnet 5.5 | Ctx: 256.8k | ⎇ main"
        self.assertIn("contexto 256k LLENO", self.corre("pasada", "tabs").stdout)
        self.assertRegex(self.corre("pasada", "sesiones").stdout, r"w1:p2 \| bugs .*contexto 256k LLENO \| rotar ahora: SÍ")


class ListoParaMerge(Punta):
    """El PR listo sale con su tab, su enlace, el comando que pega el dueño y a dónde despliega. El capataz no hace merge."""
    def setUp(self):
        super().setUp()
        subprocess.run([*G, "-C", str(self.repo), "remote", "add", "origin", "git" + "@" + "github.com:dueno/app.git"], check=True)
        self.agentes[1]["cwd"] = str(self.wt)                                  # «bugs» trabaja en la rama repo-wt-x
        self.gh = self.home / "bin/gh"
        self.pon(self.pr(12, "repo-wt-x"))

    def pr(self, n, rama, **cambios):
        return {"number": n, "title": f"cambio {n}", "headRefName": rama, "baseRefName": "main", "isDraft": False, "createdAt": "2026-12-13T00:00:00Z",
                "mergeable": "MERGEABLE", "mergeStateStatus": "CLEAN", "reviewDecision": "", "isCrossRepository": False,
                "url": f"https://github.com/dueno/app/pull/{n}", "statusCheckRollup": [{"status": "COMPLETED", "conclusion": "SUCCESS"}], **cambios}

    def pon(self, *prs):
        (self.home / "prs.json").write_text(json.dumps(list(prs)))
        self.gh.write_text(f"#!/bin/sh\necho \"$@\" >> '{self.home}/gh.log'\ncat '{self.home}/prs.json'\n")
        self.gh.chmod(0o755)

    def bloque(self, *a):
        sal = self.corre("pasada", *a).stdout
        return sal.split("== LISTOS PARA MERGE")[1].split("\n== ")[0] if "== LISTOS PARA MERGE" in sal else ""

    def test_tarjeta_con_tab_enlace_comando_de_una_linea_y_despliegue(self):
        self.escribe_perfil(extra="despliega.main: producción directo\n")
        lineas = self.bloque("tabs").splitlines()
        self.assertIn("! gh pr merge 12 --repo dueno/app --merge", lineas)                    # sola en su renglón
        self.assertIn("Despliega a: producción directo", lineas)
        ficha = next(l for l in lineas if l.startswith("PR #12"))
        for s in ("tab bugs (su rama)", "https://github.com/dueno/app/pull/12", "base main", "CI sin fallas"):
            self.assertIn(s, ficha)

    def test_solo_los_de_verdad_listos(self):
        rojo, corre_ = [{"status": "COMPLETED", "conclusion": "FAILURE"}], [{"status": "IN_PROGRESS", "conclusion": ""}]
        self.pon(self.pr(1, "a", isDraft=True), self.pr(2, "b", mergeable="CONFLICTING"), self.pr(3, "c", mergeable="UNKNOWN"),
                 self.pr(4, "d", statusCheckRollup=rojo), self.pr(5, "e", statusCheckRollup=corre_), self.pr(6, "f", statusCheckRollup=[{"state": "PENDING"}]),
                 self.pr(7, "g", mergeStateStatus="BLOCKED"), self.pr(8, "h", reviewDecision="CHANGES_REQUESTED"), self.pr(9, "i", reviewDecision="REVIEW_REQUIRED"),
                 self.pr(10, "j", mergeStateStatus="BEHIND"), self.pr(11, "k", url="https://otro.example/x; echo colado"))
        self.assertEqual(self.bloque(), "")
        self.pon(self.pr(13, "l", statusCheckRollup=[]))
        self.assertIn("sin CI", self.bloque())

    def test_el_tab_se_halla_por_lo_que_cita_y_si_no_dice_sin_tab(self):
        t = self.home / ".claude/projects/x/s-w1:p2.jsonl"
        t.write_text(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "Dejé el PR #14 en verde. #150 es otro."}]}}) + "\n")
        self.pon(self.pr(14, "sin-tab-con-esa-rama"), self.pr(15, "otra"), self.pr(16, "repo-wt-x", isCrossRepository=True))
        b = self.bloque()
        self.assertRegex(b, r"PR #14 \| tab bugs \(lo cita\)")
        self.assertRegex(b, r"PR #15 \| sin tab")
        self.assertRegex(b, r"PR #16 \| sin tab")                                              # la rama de un fork no es la mía

    def test_sin_declarar_no_se_adivina(self):
        self.assertIn("Despliega a: SIN DECLARAR", self.bloque())
        self.escribe_perfil(extra="despliega.develop: sandbox\n")
        self.assertIn("SIN DECLARAR", self.bloque())

    def test_manda_lo_del_proyecto_sobre_lo_general_y_acepta_la_flecha_en_ascii(self):
        self.escribe_perfil(extra="despliega.main: nada\ndespliega.repo@main: staging->produccion\n")
        self.assertIn("Despliega a: staging→producción", self.bloque())

    def test_un_valor_inventado_no_arranca_y_el_perfil_sin_aprobar_no_opina(self):
        self.escribe_perfil(extra="despliega.main: a veces\n")
        self.assertIn("NO ARRANCO", self.corre("pasada").stderr)
        p = {"comando": {}, "modulo": {}, "modulos_externos": [], "modulos": set(), "tabs": {}, "maquina": {}, "despliega": {"main": "nada"}}
        self.assertEqual(pf.sin_confianza(p)["despliega"], {})

    def corrida(self, conclusion, hora, nombre="ci", flujo="CI", estado="COMPLETED"):
        return {"__typename": "CheckRun", "name": nombre, "workflowName": flujo, "status": estado, "conclusion": conclusion, "startedAt": hora}

    def test_de_cada_check_cuenta_la_ultima_corrida(self):
        viejo, nuevo = self.corrida("FAILURE", "2026-12-01T10:00:00Z"), self.corrida("SUCCESS", "2026-12-01T11:00:00Z")
        for orden in ([viejo, nuevo], [nuevo, viejo]):
            self.pon(self.pr(12, "repo-wt-x", statusCheckRollup=orden))
            self.assertNotIn("CI en rojo", self.corre("pasada").stdout)
            self.assertIn("PR #12", self.bloque())

    def test_la_ultima_en_rojo_o_en_cola_no_la_tapa_una_vieja_verde(self):
        verde = self.corrida("SUCCESS", "2026-12-01T10:00:00Z")
        self.pon(self.pr(12, "repo-wt-x", statusCheckRollup=[verde, self.corrida("FAILURE", "2026-12-01T11:00:00Z")]))
        self.assertIn("CI en rojo", self.corre("pasada").stdout)
        cola = self.corrida("", "0001-01-01T00:00:00Z", estado="QUEUED")
        self.pon(self.pr(12, "repo-wt-x", statusCheckRollup=[cola, verde]))
        self.assertEqual(self.bloque(), "")

    def test_el_mismo_nombre_en_otro_flujo_es_otro_check(self):
        self.pon(self.pr(12, "repo-wt-x", statusCheckRollup=[self.corrida("FAILURE", "2026-12-01T10:00:00Z", flujo="A"),
                                                             self.corrida("SUCCESS", "2026-12-01T11:00:00Z", flujo="B")]))
        self.assertIn("CI en rojo", self.corre("pasada").stdout)

    def test_si_github_aun_no_sabe_vuelve_a_preguntar(self):
        self.pon(self.pr(12, "repo-wt-x"))
        (self.home / "antes.json").write_text(json.dumps([self.pr(12, "repo-wt-x", mergeable="UNKNOWN", mergeStateStatus="UNKNOWN")]))
        self.gh.write_text(f"#!/bin/sh\necho \"$@\" >> '{self.home}/gh.log'\nif [ -f '{self.home}/antes.json' ]; then cat '{self.home}/antes.json'; rm '{self.home}/antes.json'; else cat '{self.home}/prs.json'; fi\n")
        sal = self.corre("pasada").stdout
        self.assertNotIn("aún no sabe", sal); self.assertIn("! gh pr merge 12", sal)

    def test_si_sigue_sin_saber_lo_dice_y_no_insiste_sin_fin(self):
        self.pon(self.pr(12, "repo-wt-x", mergeable="UNKNOWN", mergeStateStatus="UNKNOWN"))
        self.assertIn("aún no sabe", self.corre("pasada").stdout)
        self.assertEqual(len((self.home / "gh.log").read_text().splitlines()), 3)

    def test_el_capataz_solo_lista(self):
        self.bloque()
        self.assertEqual({l.split()[0] + " " + l.split()[1] for l in (self.home / "gh.log").read_text().splitlines()}, {"pr list"})


class SegundoPlano(Punta):
    """Un tab idle que espera un ci.sh ocupa cupo: su máquina y su cuota siguen en uso."""
    def test_cuenta_como_ocupado(self):
        self.agentes += [self.ag(f"w5:p{i}", self.home / "ajeno", "working", ws="w5") for i in range(3)]
        self.agentes.append(self.ag("w5:p9", self.home / "ajeno", "idle", ws="w5"))
        self.assertEqual(self.corre("permite", "abrir").returncode, 0)
        self.fondo = {"w5:p9"}
        r = self.corre("permite", "abrir")
        self.assertIn("sin cupo: 4 tabs ocupados", r.stderr)
        sal = self.corre("pasada", "tabs").stdout
        self.assertIn("ocupados 4 de 4", sal); self.assertIn("1 quieto(s) con un proceso en segundo plano", sal)
        self.assertNotIn("SECRETO-DE-PROCESO", sal + r.stderr)

    def test_escribirle_al_que_ya_cuenta_no_suma(self):
        self.agentes += [self.ag(f"w5:p{i}", self.home / "ajeno", "working", ws="w5") for i in range(3)]
        self.fondo = {"w1:p2"}
        self.assertNotEqual(self.corre("permite", "abrir").returncode, 0)
        self.assertEqual(self.corre("puede", "w1:p2").returncode, 0)

    def test_el_capataz_y_los_hijos_que_no_son_shell_no_cuentan(self):
        self.fondo = {"w1:p1"}
        self.assertIn("(0 ocupados", self.corre("permite", "abrir").stdout)

    def test_se_marca_en_el_tab_y_no_se_rota(self):
        self.fondo = {"w1:p2"}
        self.assertIn("idle + EN SEGUNDO PLANO", self.corre("pasada", "tabs").stdout)
        self.assertIn("rotar ahora: NO — tiene un proceso en segundo plano", self.corre("pasada", "sesiones").stdout)

    def test_si_no_se_puede_mirar_lo_dice(self):
        (self.home / "bin/ps").write_text("#!/bin/sh\nexit 1\n")
        self.assertIn("no pude revisar", self.corre("pasada", "tabs").stdout)


class Permanentes(Punta):
    """Un servidor o un vigilante que vive días no es trabajo en espera: no ocupa cupo, pero cerrar o rotar lo mataría igual."""
    def llena(self, orden):
        self.agentes += [self.ag(f"w5:p{i}", self.home / "ajeno", "working", ws="w5") for i in range(3)]
        self.agentes.append(self.ag("w5:p9", self.home / "ajeno", "idle", ws="w5"))
        self.fondo, self.ordenes = {"w5:p9"}, {"w5:p9": orden}
        return self.corre("permite", "abrir").returncode

    def test_los_servidores_de_siempre_no_ocupan_cupo(self):
        for orden in ("python3 -m http.server 8000", "npm run dev", "npx vite --port 5", "tail -f log", "next dev"):
            self.agentes = self.agentes[:4]
            self.assertEqual(self.llena(orden), 0, orden)

    def test_una_espera_si_ocupa_aunque_se_parezca(self):
        for orden in ("./ci.sh", "gh pr checks 3 --watch", "until test -f x; do sleep 5; done", "./invite.sh"):
            self.agentes = self.agentes[:4]
            self.assertNotEqual(self.llena(orden), 0, orden)

    def test_el_perfil_suma_los_suyos(self):
        self.assertNotEqual(self.llena("python3 scripts/mi-vigilante.py"), 0)
        self.escribe_perfil(extra="segundo_plano.no_cuenta: mi-vigilante.py, otro\n")
        self.assertEqual(self.corre("permite", "abrir").returncode, 0)
        self.ordenes["w5:p9"] = "python3 -m http.server"                   # los de siempre siguen valiendo
        self.assertEqual(self.corre("permite", "abrir").returncode, 0)

    def test_se_dice_y_aun_protege_de_cerrar_y_rotar(self):
        self.fondo, self.ordenes = {"w1:p2"}, {"w1:p2": "python3 -m http.server"}
        self.assertIn("EN SEGUNDO PLANO (no ocupa cupo)", self.corre("pasada", "tabs").stdout)
        self.assertIn("rotar ahora: NO — tiene un proceso en segundo plano", self.corre("pasada", "sesiones").stdout)
        self.assertIn("segundo plano", self.corre("permite", "cerrar", "w1:p2").stderr)

    def test_un_perfil_sin_aprobar_no_los_amplia(self):
        p = {"comando": {}, "modulo": {}, "modulos_externos": [], "modulos": set(), "tabs": {}, "maquina": {}, "despliega": {}, "no_cuenta": ["ci.sh"]}
        self.assertEqual(pf.sin_confianza(p)["no_cuenta"], [])


class Cerrar(Punta):
    """Cerrar pierde la sesión: solo se propone si su ficha ya está en origin/main, igual que en disco."""
    def setUp(self):
        super().setUp()
        self.remoto = self.home / "remoto.git"
        subprocess.run([*G, "init", "-q", "--bare", "-b", "main", str(self.remoto)], check=True)
        self.git("remote", "add", "origin", str(self.remoto))
        d = self.repo / "memory/sessions"; d.mkdir()
        self.ficha = d / "2026-12-14-x.md"
        self.ficha.write_text("---\ntype: session\nsession_id: s-w1:p2\n---\nhecho\n")
        (d / "otra.md").write_text("---\nsession_id: s-otra\n---\ncita session_id: s-w1:p2 en el cuerpo\n")

    def git(self, *a):
        subprocess.run([*G, "-C", str(self.repo), *a], check=True, capture_output=True)

    def sube(self):
        self.git("add", "-A"); self.git("commit", "-q", "-m", "ficha"); self.git("push", "-q", "origin", "HEAD:main")

    def no(self, motivo):
        r = self.corre("permite", "cerrar", "w1:p2")
        self.assertNotEqual(r.returncode, 0, r.stdout); self.assertIn(motivo, r.stderr)

    def test_sin_subir_no_se_propone_y_subida_si(self):
        self.no("origin/main")
        self.git("add", "-A"); self.git("commit", "-q", "-m", "ficha")
        self.no("origin/main")                                            # commit sin push tampoco vale
        self.sube_vacio = self.git("push", "-q", "origin", "HEAD:main")
        r = self.corre("permite", "cerrar", "w1:p2")
        self.assertEqual(r.returncode, 0, r.stderr)
        for s in ("SÍ", "2026-12-14-x.md", "«sí» del dueño"):
            self.assertIn(s, r.stdout)

    def test_repo_sin_remoto_acepta_la_ficha_commiteada(self):
        self.git("remote", "remove", "origin")
        self.no("commitear")                                              # sin commit no vale, ni siquiera sin remoto
        self.git("add", "-A"); self.git("commit", "-q", "-m", "ficha")
        r = self.corre("permite", "cerrar", "w1:p2")
        self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("2026-12-14-x.md", r.stdout)
        self.ficha.write_text(self.ficha.read_text() + "algo más\n")
        self.no("commitear")                                              # cambios sin commitear tampoco

    def test_con_remoto_pero_sin_origin_main_no_adivina(self):
        self.git("add", "-A"); self.git("commit", "-q", "-m", "ficha")
        self.no("origin/main")

    def test_con_cambios_sin_subir_no(self):
        self.sube(); self.ficha.write_text(self.ficha.read_text() + "algo más\n")
        self.no("sin subir")

    def test_sin_ficha_de_su_sesion_no(self):
        self.ficha.unlink(); self.sube()
        self.no("no hay ficha")

    def test_ni_ocupado_ni_con_proceso_ni_con_texto(self):
        self.sube()
        self.fondo = {"w1:p2"}; self.no("segundo plano")
        self.fondo = set(); self.agentes[1]["agent_status"] = "working"; self.no("working")
        self.agentes[1]["agent_status"] = "idle"; self.pantalla["w1:p2"] = LIMPIA.replace("❯ ", "❯ a medias"); self.no("caja")

    def test_el_capataz_nunca_cierra(self):
        self.sube(); self.corre("permite", "cerrar", "w1:p2")
        log = Path(str(self.datos) + ".log").read_text()
        self.assertFalse([l for l in log.splitlines() if l.split()[1] not in ("list", "read", "get", "process-info")])


class ArrancoEnLaRaiz(Punta):
    """Tabs que arrancan en la carpeta de arriba y entran al proyecto con cd: herdr sigue diciendo la de arriba."""
    def arriba(self, etiqueta="rooming", cwds=()):
        a = self.ag("w1:p7", self.repo.parent, "idle")
        self.agentes.append(a); self.etiquetas["w1:p7"] = etiqueta; self.pantalla["w1:p7"] = LIMPIA
        f = self.home / f".claude/projects/x/{a['agent_session']['value']}.jsonl"
        f.write_text("".join(json.dumps({"type": "assistant", "cwd": str(c), "message": {"content": [{"type": "text", "text": "hecho"}]}}) + "\n" for c in cwds))
        return self.corre("pasada", "tabs").stdout

    def test_por_el_cd_que_hizo(self):
        sal = self.arriba(cwds=(self.repo.parent, self.repo / "memory", self.repo.parent))
        self.assertIn("w1:p7 | rooming", sal)
        self.assertEqual(self.corre("puede", "w1:p7").returncode, 0)

    def test_por_el_nombre_del_tab(self):
        self.assertIn("w1:p7", self.arriba("repo: pagos", (self.repo.parent,)))

    def test_el_que_entro_a_otro_proyecto_no_aunque_se_llame_igual(self):
        self.assertNotIn("w1:p7", self.arriba("repo", (self.repo.parent, self.carpeta)))

    def test_sin_pista_no_se_atribuye_pero_se_dice(self):
        sal = self.arriba("reporte", (self.repo.parent,))                     # «repo» dentro de otra palabra no es el proyecto
        self.assertNotIn("w1:p7 |", sal)                                      # solo aparece en el aviso
        self.assertIn("1 tab(s) arriba del proyecto sin atribuir", sal)

    def test_otro_workspace_ni_con_nombre(self):
        self.agentes.append(self.ag("w5:p7", self.repo.parent, "idle", ws="w5")); self.etiquetas["w5:p7"] = "repo"
        self.assertNotIn("w5:p7", self.corre("pasada", "tabs").stdout)


class CupoSoloAviso(Punta):
    def llena(self):
        self.agentes += [self.ag(f"w5:p{i}", self.home / "ajeno", "working", ws="w5") for i in range(6)]

    def test_con_la_clave_avisa_y_no_frena(self):
        self.escribe_perfil(extra="tabs.cupo: aviso\n"); self.llena()
        for orden in (("permite", "abrir"), ("puede", "w1:p2")):
            r = self.corre(*orden)
            self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("AVISO: cupo", r.stdout + r.stderr)
        sal = self.corre("pasada", "tabs").stdout
        self.assertIn("se puede lanzar trabajo nuevo", sal); self.assertIn("solo aviso", sal)
        self.assertIn("rotar ahora: SÍ", self.corre("pasada", "sesiones").stdout)

    def test_el_tope_de_abiertos_sigue_frenando(self):
        self.escribe_perfil(extra="tabs.cupo: aviso\ntabs.abiertos: 3\n"); self.llena()
        self.assertNotEqual(self.corre("permite", "abrir").returncode, 0)

    def test_sin_la_clave_frena_y_un_valor_raro_no_arranca(self):
        self.llena()
        self.assertNotEqual(self.corre("permite", "abrir").returncode, 0)
        self.escribe_perfil(extra="tabs.cupo: quiza\n")
        self.assertIn("NO ARRANCO", self.corre("permite", "abrir").stderr)


class Perfiles(Base):
    """El proyecto se detecta por lo que dice el perfil, no por una ruta escrita en el código. Tres niveles: proyecto, usuario, ejemplo."""
    def perfil_en(self, d, nombre, alcance, valor, extra=""):
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{nombre}.md").write_text(f"---\nnombre: {nombre}\n{alcance}: {valor}\nmodulos: memoria\n{extra}---\nreglas de {nombre}\n")

    def con_env(self, d=None, forzado=None):
        viejo = dict(os.environ)
        os.environ["HOME"] = str(self.home)
        os.environ["CAPATAZ_PERFILES"] = str(d or self.home / "p")
        os.environ.pop("CAPATAZ_PERFIL", None)
        if forzado:
            os.environ["CAPATAZ_PERFIL"] = forzado
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(viejo)))

    def de_proyecto(self, donde, texto="---\nmodulos: memoria\n---\nreglas del proyecto\n"):
        (donde / ".claude").mkdir(parents=True, exist_ok=True)
        (donde / ".claude/capataz.md").write_text(texto)
        return donde / ".claude/capataz.md"

    # ---- proyecto detectado por el perfil
    def test_raiz_exacta_con_worktree_fuera_de_la_raiz(self):
        self.perfil.update(raiz=self.repo, contenedor=None)
        o.proyecto.cache_clear()
        fuera = self.ws.parent / "worktree-lejano"
        subprocess.run([*G, "-C", str(self.repo), "worktree", "add", "-q", str(fuera)], check=True)
        (self.repo / "panel").mkdir()
        for p in (self.repo, self.repo / "panel", self.wt, fuera):
            self.assertEqual(o.proyecto(str(p)), self.repo, p)
        for p in (self.carpeta, self.home, self.proys):
            self.assertIsNone(o.proyecto(str(p)), p)

    # ---- orden de búsqueda 1 → 2 → 3
    def test_nivel_2_elige_por_alcance_y_gana_el_mas_profundo(self):
        d = self.home / "p"
        self.perfil_en(d, "uno", "contenedor", self.proys); self.perfil_en(d, "dos", "raiz", self.repo)
        self.con_env(d)
        self.assertEqual(pf.busca(str(self.carpeta))["nombre"], "uno")
        self.assertEqual(pf.busca(str(self.repo / "memory"))["nombre"], "dos")
        self.assertEqual(pf.busca(str(self.wt))["nombre"], "dos")          # worktree del repo de `dos`, aunque viva dentro del contenedor
        self.assertIsNone(pf.busca(str(self.home)))
        self.assertEqual(pf.busca(str(self.carpeta))["nivel"], 2)

    def test_el_perfil_del_proyecto_gana_al_del_usuario(self):
        d = self.home / "p"; self.perfil_en(d, "dos", "raiz", self.repo)
        arch = self.de_proyecto(self.repo)
        self.con_env(d)
        p = pf.busca(str(self.repo))
        self.assertEqual((p["nivel"], p["nombre"], p["archivo"]), (1, "repo", arch))
        self.assertEqual(p["raiz"], self.repo)                              # la raíz es la carpeta de .claude/, sin escribir `raiz`
        sub = self.repo / "panel" / "x"; sub.mkdir(parents=True)
        self.assertEqual(pf.busca(str(sub))["archivo"], arch)               # se encuentra subiendo desde una subcarpeta
        self.assertEqual(pf.busca(str(self.wt))["archivo"], arch)           # y desde un worktree, por el checkout principal

    def test_el_perfil_del_proyecto_ni_se_busca_ni_se_toma_en_la_carpeta_personal(self):
        self.de_proyecto(self.home)                                          # ~/.claude/capataz.md NO es un perfil de proyecto
        self.con_env(self.home / "p")
        self.assertIsNone(pf.busca(str(self.home)))
        self.assertIsNone(pf.busca(str(self.carpeta)))

    def test_los_ejemplos_nunca_se_eligen_solos_pero_si_forzados(self):
        self.con_env(self.home / "vacia")
        for p in (self.repo, self.carpeta, self.home, Path("/")):
            self.assertIsNone(pf.busca(str(p)), p)
        p = pf.busca(str(self.repo), forzado="mi-app"); self.assertEqual((p["nombre"], p["nivel"]), ("mi-app", 3))

    def test_forzado_busca_en_los_tres_niveles_en_orden(self):
        d = self.home / "p"; self.perfil_en(d, "mi-app", "raiz", self.repo)
        self.con_env(d)
        self.assertEqual(pf.busca(str(self.repo), forzado="mi-app")["nivel"], 2)   # el del usuario tapa al ejemplo del mismo nombre
        self.de_proyecto(self.repo, "---\nnombre: mi-app\n---\nx\n")
        self.assertEqual(pf.busca(str(self.repo), forzado="mi-app")["nivel"], 1)
        with self.assertRaises(pf.PerfilError):
            pf.busca(str(self.repo), forzado="no-existe")

    def test_empate_no_se_adivina(self):
        d = self.home / "p"
        self.perfil_en(d, "a", "raiz", self.repo); self.perfil_en(d, "b", "raiz", self.repo)
        self.con_env(d)
        with self.assertRaises(pf.PerfilError):
            pf.busca(str(self.repo))

    def test_un_worktree_fuera_de_todo_alcance_se_resuelve_por_git(self):
        d = self.home / "p"; self.perfil_en(d, "dos", "raiz", self.repo)
        fuera = self.ws.parent / "wt-lejos"
        subprocess.run([*G, "-C", str(self.repo), "worktree", "add", "-q", str(fuera)], check=True)
        self.con_env(d)
        self.assertEqual(pf.busca(str(fuera))["nombre"], "dos")

    def test_sin_alcance_nunca_se_elige_solo(self):
        d = self.home / "p"; d.mkdir(parents=True)
        (d / "vacio.md").write_text("---\nnombre: vacio\n---\nnada\n")
        self.con_env(d)
        for p in (self.repo, self.carpeta, self.home, Path("/")):
            self.assertIsNone(pf.busca(str(p)), p)
        self.assertEqual(pf.busca(str(self.repo), forzado="vacio")["nombre"], "vacio")

    # ---- confianza del perfil que viene en el repo
    def test_el_perfil_del_proyecto_sin_aprobar_se_lee_sin_comandos_ni_modulos(self):
        arch = self.de_proyecto(self.repo, "---\nmodulos: memoria, pr, mi-modulo\nmodulos_externos: /tmp/x.py\nmodulo.mi-modulo.saludo: hola\n"
                                           "comando.claude.guardar: /rm-todo\n---\nreglas\n")
        self.con_env(self.home / "p")
        p = pf.busca(str(self.repo))
        self.assertFalse(p["confianza"])
        self.assertEqual((p["comando"], p["modulo"], p["modulos_externos"], p["modulos"]), ({}, {}, [], {"memoria", "pr"}))
        self.assertEqual(p["reglas"], "reglas")                              # las reglas y el alcance sí se leen

    def test_aprobar_exige_el_hash_y_se_invalida_si_cambia(self):
        arch = self.de_proyecto(self.repo, "---\ncomando.claude.guardar: /g\n---\nr\n")
        self.con_env(self.home / "p")
        p = pf.lee(arch, 1)
        for malo in (None, "", "abc", "0" * 12):
            with self.assertRaises(pf.PerfilError, msg=malo):
                pf.confia(p, malo)
        self.assertFalse(pf.de_confianza(p))
        pf.confia(p, pf.sha(p)[:12])
        self.assertTrue(pf.de_confianza(pf.lee(arch, 1)))
        self.assertEqual(pf.busca(str(self.repo))["comando"], {"claude": {"guardar": "/g"}})
        arch.write_text("---\ncomando.claude.guardar: /otra-cosa\n---\nr\n")      # cambió después de aprobarse
        self.assertFalse(pf.de_confianza(pf.lee(arch, 1)))
        self.assertEqual(pf.busca(str(self.repo))["comando"], {})

    def test_perfil_de_proyecto_no_puede_declarar_su_propia_raiz(self):
        arch = self.de_proyecto(self.repo, f"---\nraiz: {self.carpeta}\n---\n")
        with self.assertRaisesRegex(pf.PerfilError, "no se escribe"):
            pf.lee(arch, 1)

    def test_nuevo_crea_desde_vacio_y_no_pisa(self):
        self.con_env(self.home / "p")
        a = pf.nuevo("demo", False, str(self.repo))
        self.assertEqual(a, self.home / "p/demo.md"); self.assertEqual(pf.lee(a, 2)["nombre"], "demo")
        with self.assertRaisesRegex(pf.PerfilError, "no lo piso"):
            pf.nuevo("demo", False, str(self.repo))
        b = pf.nuevo("lo-que-sea", True, str(self.repo))
        self.assertEqual(b, self.repo / ".claude/capataz.md")
        with self.assertRaises(pf.PerfilError):
            pf.nuevo("Mal Nombre", False, str(self.repo))

    # ---- validación de perfiles
    def test_perfiles_malos_se_rechazan_con_su_linea(self):
        d = self.home / "m"; d.mkdir(parents=True)
        casos = {
            "---\nnombre: m\ncolor: rojo\n---\n": "clave desconocida",
            "---\nnombre: otro\n---\n": "no coincide",
            "---\nnombre: m\nraiz: /a\ncontenedor: /b\n---\n": "no los dos",
            "---\nnombre: m\ncomando.claude.volar: x\n---\n": "comando.<agente>",
            "---\nnombre: m\nmodulo.solo: x\n---\n": "modulo.<nombre>.<clave>",
            "---\nnombre: m\nhilo.marca: (sin-cerrar\n---\n": "no es una regex",
            "---\nnombre: m\nhilo.marca: sin-grupo\n---\n": "grupo",
            "---\nnombre: m\nmemoria.dir: /etc\n---\n": "carpeta dentro del proyecto",
            "---\nnombre: m\nmemoria.dir: ../fuera\n---\n": "carpeta dentro del proyecto",
            "sin bloque": "falta el bloque",
        }
        for txt, msg in casos.items():
            (d / "m.md").write_text(txt)
            with self.assertRaisesRegex(pf.PerfilError, msg, msg=txt):
                pf.lee(d / "m.md")

    def test_los_ejemplos_del_skill_son_validos(self):
        for f in sorted((AQUI.parent / "ejemplos").glob("*.md")):
            self.assertEqual(pf.lee(f, 3)["nombre"], f.stem)
        self.assertIsNone(pf.alcance(pf.lee(AQUI.parent / "ejemplos/vacio.md", 3)))
        self.assertEqual(pf.lee(AQUI.parent / "ejemplos/mi-app.md", 3)["modulos"], {"memoria", "pr"})


class Externos(Punta):
    """Punto de extensión: un perfil carga un módulo externo (archivo .py). Ausente o roto = NO ARRANCO con el motivo; si falla al correr, la pasada sigue."""
    def modulo(self, bloquea="False", falla="False", nombre="mi-modulo.py", contenido=None):
        d = self.home / "mods"; d.mkdir(exist_ok=True)
        (d / nombre).write_text(contenido if contenido is not None else MODULO_FALSO % {"bloquea": bloquea, "falla": falla})
        return d / nombre

    def perfil_con(self, modulo_ruta, modulos="memoria, mi-modulo", extra="modulo.mi-modulo.saludo: buenas\n"):
        self.escribe_perfil(modulos=modulos, extra=f"modulos_externos: {modulo_ruta}\n{extra}")

    def test_el_modulo_aporta_seccion_aviso_y_cli(self):
        self.perfil_con(self.modulo())
        r = self.corre("pasada")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("== mi-modulo\nbuenas desde mi-modulo en repo", r.stdout)       # su clave de perfil llegó a configura()
        self.assertIn("AVISO-DE-MI-MODULO", r.stdout)
        self.assertIn("CLI de mi-modulo: uno dos", self.corre("modulo", "mi-modulo", "uno", "dos").stdout)
        self.assertIn("mi-modulo (activo)", self.corre("perfil").stdout)

    def test_modulo_cargado_pero_sin_encender_no_corre(self):
        self.perfil_con(self.modulo(), modulos="memoria", extra="")
        r = self.corre("pasada")
        self.assertNotIn("mi-modulo", r.stdout); self.assertNotIn("AVISO-DE-MI-MODULO", r.stdout)
        self.assertNotEqual(self.corre("modulo", "mi-modulo", "x").returncode, 0)

    def test_modulo_ausente_roto_o_sin_contrato_es_no_arranco(self):
        casos = {
            "ruta que no existe": (self.home / "no-esta.py", "no existe"),
            "archivo con error de sintaxis": (self.modulo(nombre="roto.py", contenido="def (:\n"), "no pude cargar"),
            "sin NOMBRE": (self.modulo(nombre="sin.py", contenido="CLAVES=set()\nCONTRATO=1\n"), "no define NOMBRE"),
            "contrato distinto": (self.modulo(nombre="viejo.py", contenido='NOMBRE="mi-modulo"\nCLAVES=set()\nCONTRATO=99\n'), "contrato 99"),
        }
        for que, (ruta, msg) in casos.items():
            self.perfil_con(ruta, extra="")
            r = self.corre("pasada")
            self.assertNotEqual(r.returncode, 0, que); self.assertIn("NO ARRANCO", r.stderr, que); self.assertIn(msg, r.stderr, que)

    def test_clave_de_modulo_desconocida_o_modulo_no_declarado(self):
        self.perfil_con(self.modulo(), extra="modulo.mi-modulo.inventada: x\n")
        r = self.corre("pasada"); self.assertIn("no tiene las claves ['inventada']", r.stderr)
        self.perfil_con(self.modulo(), extra="modulo.otro.clave: x\n")
        r = self.corre("pasada"); self.assertIn("ningún módulo externo se llama otro", r.stderr)
        self.escribe_perfil(modulos="memoria, no-existe")
        r = self.corre("pasada"); self.assertIn("desconocido(s) ['no-existe']", r.stderr)

    def test_un_modulo_que_falla_al_correr_no_tira_la_pasada(self):
        self.perfil_con(self.modulo(falla="True"))
        r = self.corre("pasada")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("FALLÓ: RuntimeError: se rompió adrede", r.stdout)
        self.assertIn("== TABS", r.stdout); self.assertIn("== AVISOS", r.stdout)

    def test_el_modulo_puede_registrar_acciones_y_bloquear_escrituras(self):
        self.perfil_con(self.modulo())
        remoto = self.home / "remoto.git"                                                    # cerrar exige la ficha en origin/main
        d = self.repo / "memory/sessions"; d.mkdir(exist_ok=True)
        (d / "f.md").write_text("---\nsession_id: s-w1:p2\n---\n")
        for a in (("init", "-q", "--bare", "-b", "main", str(remoto)), ("-C", str(self.repo), "remote", "add", "origin", str(remoto)),
                  ("-C", str(self.repo), "add", "-A"), ("-C", str(self.repo), "commit", "-q", "-m", "ficha"), ("-C", str(self.repo), "push", "-q", "origin", "HEAD:main")):
            subprocess.run([*G, *a], check=True, capture_output=True)
        self.assertEqual(self.corre("permite", "cerrar", "w1:p2").returncode, 0)             # el módulo registra «cerrar»; el núcleo comprueba
        r = self.corre("permite", "cerrar", "w1:p6")                                        # no existe el pane
        self.assertNotEqual(r.returncode, 0)
        self.perfil_con(self.modulo(bloquea="True"))
        r = self.corre("puede", "w1:p2")
        self.assertNotEqual(r.returncode, 0); self.assertIn("bloqueo de mi-modulo", r.stderr)
        self.assertIn("bloqueo de mi-modulo", self.corre("pasada").stdout)

    def test_sin_modulo_cerrar_sigue_pidiendo_la_ficha(self):
        r = self.corre("permite", "cerrar", "w1:p2")
        self.assertNotEqual(r.returncode, 0); self.assertIn("ficha", r.stderr)

    def test_confianza_de_proyecto_no_carga_modulos_hasta_aprobar(self):
        m = self.modulo()
        p = self.repo / ".claude"; p.mkdir()
        (p / "capataz.md").write_text(f"---\nmodulos: mi-modulo\nmodulos_externos: {m}\n---\nreglas\n")
        (self.perfiles / "t.md").unlink()                                                 # sin perfil de usuario: manda el del proyecto
        r = self.corre("pasada", cwd=self.repo)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("NO está aprobado", r.stdout); self.assertNotIn("== mi-modulo", r.stdout)
        v = self.corre("confiar", cwd=self.repo)
        self.assertIn("sha256", v.stdout); self.assertIn("contenido completo", v.stdout)
        self.assertNotEqual(self.corre("confiar", "--acepto", "000000000000", cwd=self.repo).returncode, 0)
        self.assertEqual(self.corre("confiar", "--acepto", v.stdout.split("--acepto ")[1].split()[0], cwd=self.repo).returncode, 0)
        r = self.corre("pasada", cwd=self.repo)
        self.assertIn("== mi-modulo", r.stdout); self.assertNotIn("NO está aprobado", r.stdout)


class SinFila(Punta):
    """Un agente sin fila de comandos en el perfil se lee y se lista, pero no se escribe, no se reinicia ni se rota."""
    def setUp(self):
        super().setUp()
        self.agentes.append(self.ag("w1:p6", self.repo, "idle", agente="codex")); self.etiquetas["w1:p6"] = "con-codex"
        self.pantalla["w1:p6"] = "PANTALLA-DE-CODEX preguntó algo\n" + LIMPIA
        self.escribe_perfil(extra="comando.claude.limpiar: /l\n")

    def test_se_lista_y_se_lee_pero_se_marca_de_solo_lectura(self):
        sal = self.corre("pasada").stdout
        self.assertIn("con-codex | codex (sin fila de comandos: solo lectura)", sal)
        self.assertIn("PANTALLA-DE-CODEX", sal)
        self.assertNotIn("bugs | claude (sin fila", sal)
        log = Path(str(self.datos) + ".log").read_text()
        self.assertFalse([l for l in log.splitlines() if l.split()[1] not in ("list", "read", "get", "process-info")])

    def test_no_se_rota_ni_se_reinicia_ni_se_le_escribe(self):
        for accion in ("rotar", "reiniciar"):
            r = self.corre("permite", accion, "w1:p6")
            self.assertNotEqual(r.returncode, 0, accion)
            self.assertIn("no tiene fila de comandos para el agente «codex»", r.stderr)
        self.assertNotEqual(self.corre("comando", "w1:p6", "salir").returncode, 0)
        r = self.corre("puede", "w1:p6")
        self.assertNotEqual(r.returncode, 0); self.assertIn("solo lo leo", r.stderr)

    def test_con_fila_completa_si_se_puede(self):
        for accion in ("rotar", "reiniciar"):
            r = self.corre("permite", accion, "w1:p2")
            self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("SÍ", r.stdout)
        self.assertEqual(self.corre("comando", "w1:p2", "salir").stdout.strip(), "/s")
        self.assertEqual(self.corre("puede", "w1:p2").returncode, 0)

    def test_una_fila_incompleta_no_alcanza(self):
        self.escribe_perfil(extra="comando.codex.guardar: /save\n")
        for accion in ("rotar", "reiniciar"):
            r = self.corre("permite", accion, "w1:p6")
            self.assertNotEqual(r.returncode, 0); self.assertIn("le falta", r.stderr)

    def test_sin_ninguna_fila_nadie_se_rota(self):
        (self.perfiles / "t.md").write_text(f"---\nnombre: t\ncontenedor: {self.proys}\n---\nx\n")
        for pane in ("w1:p2", "w1:p6"):
            self.assertNotEqual(self.corre("permite", "rotar", pane).returncode, 0, pane)
        self.assertIn("ninguna fila", self.corre("perfil").stdout)


class Modulos(Punta):
    def test_sin_memoria_no_hay_pendientes_y_el_resto_sirve(self):
        self.escribe_perfil(modulos="pr")
        sal = self.corre("pasada").stdout
        self.assertNotIn("PENDIENTES", sal); self.assertNotIn("p-fa00000001 |", sal)
        self.assertIn("PR ABIERTOS", sal); self.assertIn("bugs", sal)

    def test_sin_pr_no_se_pregunta_a_github(self):
        self.escribe_perfil(modulos="memoria")
        sal = self.corre("pasada").stdout
        self.assertNotIn("PR ABIERTOS", sal); self.assertIn("PENDIENTES", sal)

    def test_sin_modulos_solo_corre_el_nucleo(self):
        self.escribe_perfil(modulos="")
        r = self.corre("pasada")
        self.assertEqual(r.returncode, 0, r.stderr)
        for s in ("PENDIENTES", "PR ABIERTOS", "VENCIDO"):
            self.assertNotIn(s, r.stdout)
        for s in ("== TABS", "Próximo paso: medir", "== AVISOS"):
            self.assertIn(s, r.stdout)

    def test_memoria_encendida_en_un_proyecto_sin_3tier_se_omite_sin_romper(self):
        self.agentes.append(self.ag("w1:p7", self.pelona, "idle")); self.etiquetas["w1:p7"] = "sin-memoria"; self.pantalla["w1:p7"] = LIMPIA
        r = self.corre("pasada", cwd=self.pelona / "sub")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("no aplica: el proyecto no tiene memory/", r.stdout); self.assertIn("sin-memoria", r.stdout)

    def test_las_reglas_del_perfil_salen_en_la_pasada_y_en_perfil(self):
        self.assertIn("REGLA-DE-PRUEBA", self.corre("pasada").stdout)
        sal = self.corre("perfil").stdout
        self.assertIn("REGLA-DE-PRUEBA", sal); self.assertIn("guardar=/g", sal)

    def test_CAPATAZ_PERFIL_fuerza_el_perfil_aunque_la_carpeta_no_case(self):
        self.env["CAPATAZ_PERFIL"] = "t"
        r = self.corre("perfil", cwd=self.home)
        self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("REGLA-DE-PRUEBA", r.stdout)
        r = self.corre("pasada", cwd=self.home)                                    # el perfil ya está, pero esa carpeta no es de un proyecto
        self.assertNotEqual(r.returncode, 0); self.assertIn("NO ARRANCO", r.stderr)


class Contexto(Punta):
    """El contexto se vigila en todos los perfiles: aviso temprano y LLENO, con umbrales que cambia el perfil."""
    def barra(self, k):
        return LIMPIA.replace("349k", f"{k}k")

    def test_umbrales_por_omisicion(self):
        for k, esperado in ((100, ""), (199, ""), (200, "AVISO"), (229, "AVISO"), (230, "LLENO"), (349, "LLENO")):
            self.assertEqual(o.estado_contexto(k), esperado, k)

    def test_la_pasada_marca_aviso_y_lleno(self):
        self.pantalla["w1:p2"] = self.barra(210)
        self.assertRegex(self.corre("pasada").stdout, r"contexto 210k AVISO")
        self.pantalla["w1:p2"] = self.barra(240)
        self.assertRegex(self.corre("pasada").stdout, r"contexto 240k LLENO")
        self.pantalla["w1:p2"] = self.barra(150)
        sal = self.corre("pasada").stdout
        self.assertIn("contexto 150k", sal); self.assertNotIn("150k AVISO", sal); self.assertNotIn("150k LLENO", sal)

    def test_el_perfil_cambia_los_umbrales(self):
        self.escribe_perfil(extra="contexto.aviso: 100\ncontexto.lleno: 150\n")
        self.pantalla["w1:p2"] = self.barra(120)
        self.assertIn("contexto 120k AVISO", self.corre("pasada").stdout)
        self.pantalla["w1:p2"] = self.barra(160)
        self.assertIn("contexto 160k LLENO", self.corre("pasada").stdout)
        self.assertIn("aviso 100k, LLENO 150k", self.corre("perfil").stdout)

    def test_umbrales_malos_se_rechazan(self):
        d = self.home / "u"; d.mkdir(parents=True)
        for txt, msg in (("contexto.aviso: 300\ncontexto.lleno: 200\n", "debe ser menor"), ("contexto.lleno: mucho\n", "número de miles")):
            (d / "u.md").write_text(f"---\nnombre: u\n{txt}---\n")
            with self.assertRaisesRegex(pf.PerfilError, msg):
                pf.lee(d / "u.md")

    def test_nombre_saneado_para_herdr(self):
        for label, n in (("sesiones redis", "sesiones-redis"), ("2fa-login", "t-2fa-login"), ("Rotación #2", "rotacion-2")):
            self.assertEqual(self.corre("nombre", label).stdout.strip(), n)
        self.assertRegex(o.nombre_agente("x" * 50), r"^[a-z][a-z0-9_-]{0,31}$")

    def test_la_pantalla_no_saca_credenciales(self):
        """Falla vista (una prueba externa de 0.4.0): el final de un tab se copiaba tal cual; una pantalla con un token salía en la tarjeta."""
        gh = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4"
        self.pantalla["w1:p2"] = LIMPIA + f"\nexport TOKEN={gh}\ncurl -H 'Authorization: Bearer abcdefghijklmnop1234'\npostgres://admin:hunter22@db/x\n--password miClaveRara\n"
        (self.home / ".claude/projects/x/s-w1:p2.jsonl").write_text(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "text", "text": f"🧵 Hilo: **facturas**\nUsé {gh} y DB_PASSWORD=otraClave99 para entrar. Próximo paso: medir."}]}}) + "\n")
        r = self.corre("pasada")
        for malo in (gh, "abcdefghijklmnop1234", "hunter22", "miClaveRara", "otraClave99"):
            self.assertNotIn(malo, r.stdout + r.stderr)
        self.assertIn("[oculto]", r.stdout)
        self.assertIn("Próximo paso: medir", r.stdout)      # lo demás del texto queda
        self.assertEqual(o.redacta("el token se rota mañana; contexto 210k p-fa00000001"), "el token se rota mañana; contexto 210k p-fa00000001")

    def test_llaves_con_guion_bajo_tambien_se_tapan(self):
        """Hueco visto al probar un módulo de buzón: el filtro cubría `sk-` pero no las llaves `sk_live_`/`rk_live_` (guion bajo)."""
        for pref in ("sk_live_", "rk_live_", "sk_test_"):
            llave = pref + "a1B2c3D4e5F6g7H8i9J0"
            self.assertNotIn(llave, o.redacta(f"la llave {llave} va en el panel"))
        self.assertEqual(o.redacta("pk_live y la risk_live_ cosa"), "pk_live y la risk_live_ cosa")

    def test_la_bitacora_tampoco_guarda_credenciales(self):
        self.corre("anota", "falsa", "salió ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4")
        guardado = "".join(f.read_text() for f in (self.home / ".claude/state/capataz").glob("*.jsonl"))
        self.assertIn("[oculto]", guardado); self.assertNotIn("ghp_", guardado)

    def test_con_muchos_tabs_quietos_los_finales_salen_resumidos(self):
        """Falla vista (prueba externa): 13 tabs imprimían su final completo y llenaban el contexto de quien corría la pasada."""
        largo = "\n".join(f"línea {i} del final" for i in range(30))
        for i in range(7):
            self.agentes.append(self.ag(f"w1:p{50 + i}", self.repo, "idle")); self.etiquetas[f"w1:p{50 + i}"] = f"extra{i}"
            self.pantalla[f"w1:p{50 + i}"] = LIMPIA + "\n" + largo
        r = self.corre("pasada", "tabs")
        self.assertIn("(resumen:", r.stdout); self.assertIn("línea 29 del final", r.stdout); self.assertNotIn("línea 10 del final", r.stdout)
        self.assertIn("línea 10 del final", self.corre("pasada", "tabs", "--completo").stdout)
        self.assertNotIn("(resumen:", self.corre("pasada", "tabs", "--completo").stdout)
        self.assertIn("(resumen:", self.corre("pasada", "--corto").stdout)

    def test_con_pocos_tabs_el_final_sale_completo(self):
        self.assertNotIn("(resumen:", self.corre("pasada").stdout)
        self.assertIn("(resumen:", self.corre("pasada", "tabs", "--corto").stdout)
        self.assertNotEqual(self.corre("pasada", "tabs", "--corto", "--completo").returncode, 0)


if __name__ == "__main__":
    unittest.main()
