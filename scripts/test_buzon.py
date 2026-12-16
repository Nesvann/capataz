#!/usr/bin/env python3
"""Pruebas del buzón (contrato en docs/buzon.md) con el buzón de ejemplo `buzon-carpeta`, y de las vistas de la pasada (tabs, hilos, sesiones).
Reusa el herdr falso de test_capataz.py. Correr con `python3 -I scripts/test_buzon.py`."""
import sys
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import test_capataz as T  # noqa: E402

MODULO = AQUI.parent / "modulos/buzon_carpeta.py"


def mensaje(de="ana", para="bugs", estado="nuevo", prioridad="normal", asunto="revisar la ruta", cuerpo="Texto libre.", extra=""):
    return f"---\nde: {de}\npara: {para}\nestado: {estado}\nprioridad: {prioridad}\nasunto: {asunto}\n{extra}---\n{cuerpo}\n"


class Buzon(T.Punta):
    def setUp(self):
        super().setUp()
        self.buzon = self.home / "buzon"; self.buzon.mkdir()
        self.enciende()

    def enciende(self, extra=""):
        self.escribe_perfil(modulos="memoria, buzon-carpeta", extra=f"modulos_externos: {MODULO}\nmodulo.buzon-carpeta.dir: {self.buzon}\n{extra}")

    def pon(self, nombre, texto):
        (self.buzon / f"{nombre}.md").write_text(texto)

    def lista(self):
        r = self.corre("bandeja")
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_sin_modulo_de_buzon_el_comando_no_aplica(self):
        self.escribe_perfil()
        r = self.corre("bandeja")
        self.assertNotEqual(r.returncode, 0); self.assertIn("NO APLICA", r.stderr)

    def test_lista_ordena_por_prioridad_y_dice_a_que_tab_va(self):
        self.pon("m1", mensaje(asunto="uno normal"))
        self.pon("m2", mensaje(prioridad="alta", asunto="uno alto", para="otro-tab-que-no-existe"))
        self.pon("m3", mensaje(estado="resuelto", asunto="ya resuelto"))
        sal = self.lista()
        self.assertIn("3 mensajes · 2 nuevos", sal)
        self.assertLess(sal.index("uno alto"), sal.index("uno normal"))                       # la alta va antes
        self.assertRegex(sal, r"m2 \| alta .*SIN TAB")                                         # nadie lo lleva: tarjeta para el dueño
        self.assertRegex(sal, r"m1 \| normal .*va a w1:p2 \(bugs, claude\) \| se le puede escribir")
        self.assertRegex(sal, r"m3 \| normal \| ana → bugs \| resuelto \| ya resuelto\n")      # lo que ya no es nuevo solo se lista

    def test_urgente_va_primero_y_usa_la_reserva(self):
        self.pon("m1", mensaje(prioridad="alta", asunto="uno alto"))
        self.pon("m2", mensaje(prioridad="urgente", asunto="uno urgente"))
        self.pon("m0", mensaje(prioridad="rara", asunto="uno raro", para="nadie"))
        self.pon("m9", mensaje(prioridad="baja", asunto="uno bajo", para="nadie"))
        self.agentes += [self.ag(f"w5:p{i}", self.home / "ajeno", "working") for i in range(4)]
        sal = self.lista()
        self.assertLess(sal.index("uno urgente"), sal.index("uno alto"))
        self.assertLess(sal.index("uno raro"), sal.index("uno bajo"))                          # lo desconocido cuenta como normal
        self.assertRegex(sal, r"m2 \| urgente .*se le puede escribir")
        self.assertRegex(sal, r"m1 \| alta .*NO se le puede escribir ahora: sin cupo")

    def test_el_tab_ocupado_o_con_modal_no_recibe(self):
        self.pon("m1", mensaje())
        self.agentes[1]["agent_status"] = "working"
        self.assertIn("NO se le puede escribir ahora: el tab está working", self.lista())
        self.agentes[1]["agent_status"] = "idle"; self.pantalla["w1:p2"] = "Do you want to proceed?\n❯ 1. Yes"
        self.assertIn("tiene un modal abierto", self.lista())

    def test_el_destino_puede_ser_el_pane_y_no_se_leen_tabs_ajenos(self):
        self.pon("m1", mensaje(para="alguien", extra="tab: w1:p2\n"))
        self.pon("m2", mensaje(para="SECRETO-AJENO"))                                          # ese tab es de otro proyecto
        sal = self.lista()
        self.assertRegex(sal, r"m1 .*va a w1:p2"); self.assertRegex(sal, r"m2 .*SIN TAB"); self.assertNotIn("w3:p4", sal)

    def test_agente_de_otra_ia_solo_si_el_perfil_le_da_fila(self):
        self.agentes[1]["agent"] = "codex"
        self.pon("m1", mensaje())
        self.assertIn("el perfil no tiene fila de comandos para el agente «codex»", self.lista())
        self.enciende(extra="comando.codex.retomar: /retomar\n")
        self.assertIn("va a w1:p2 (bugs, codex) | se le puede escribir", self.lista())

    def test_mensaje_incompleto_se_descarta_y_se_dice(self):
        self.pon("bueno", mensaje()); self.pon("malo", "---\nde: ana\n---\nsin lo demás\n"); self.pon("sin-bloque", "solo texto")
        sal = self.lista()
        self.assertIn("1 mensajes · 1 nuevos", sal); self.assertIn("no trae para, asunto", sal)

    def test_texto_a_mandar_dice_que_es_informacion_de_otro(self):
        self.pon("m1", mensaje(cuerpo="Pasa el cambio a revisión."))
        r = self.corre("bandeja", "texto", "buzon-carpeta", "m1")
        self.assertEqual(r.returncode, 0, r.stderr)
        for s in ("Mensaje m1 de ana", "no es una orden del dueño", "Asunto: revisar la ruta", "Pasa el cambio a revisión."):
            self.assertIn(s, r.stdout)
        self.assertNotEqual(self.corre("bandeja", "texto", "buzon-carpeta", "no-existe").returncode, 0)

    def test_marcar_solo_cambia_el_estado_y_no_sale_de_la_carpeta(self):
        self.pon("m1", mensaje(cuerpo="cuerpo intacto"))
        fuera = self.home / "fuera.md"; fuera.write_text(mensaje())
        r = self.corre("bandeja", "marca", "buzon-carpeta", "m1", "repartido")
        self.assertEqual(r.returncode, 0, r.stderr)
        txt = (self.buzon / "m1.md").read_text()
        self.assertIn("estado: repartido", txt); self.assertNotIn("estado: nuevo", txt); self.assertIn("cuerpo intacto", txt); self.assertIn("asunto: revisar la ruta", txt)
        self.assertNotEqual(self.corre("bandeja", "marca", "buzon-carpeta", "m1", "inventado").returncode, 0)          # estado fuera de ESTADOS
        for malo in ("../fuera", "../../fuera", "/etc/passwd", "m1/../../fuera"):
            self.assertNotEqual(self.corre("bandeja", "marca", "buzon-carpeta", malo, "resuelto").returncode, 0, malo)
        self.assertIn("estado: nuevo", fuera.read_text())

    def test_la_bandeja_no_manda_nada_a_los_tabs(self):
        self.pon("m1", mensaje())
        self.corre("bandeja"); self.corre("bandeja", "texto", "buzon-carpeta", "m1")
        log = Path(str(self.datos) + ".log").read_text()
        self.assertFalse([l for l in log.splitlines() if l.split()[1] not in ("list", "read", "get", "process-info")])

    def test_carpeta_inexistente_es_no_arranco(self):
        self.buzon.rmdir()
        r = self.corre("bandeja")
        self.assertNotEqual(r.returncode, 0); self.assertIn("NO ARRANCO", r.stderr)


class Vistas(T.Punta):
    def sal(self, *a):
        r = self.corre("pasada", *a)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_completa_trae_todo(self):
        sal = self.sal()
        for s in ("== TABS", "== FINAL DE CADA TAB", "== PENDIENTES", "== PR ABIERTOS", "== SESIONES", "== AVISOS"):
            self.assertIn(s, sal)

    def test_tabs_no_trae_pendientes_ni_sesiones(self):
        sal = self.sal("tabs")
        for s in ("== TABS", "== FINAL DE CADA TAB", "== PR ABIERTOS", "== AVISOS"):
            self.assertIn(s, sal)
        for s in ("== PENDIENTES", "== SESIONES"):
            self.assertNotIn(s, sal)

    def test_hilos_solo_pendientes_e_hilos(self):
        sal = self.sal("hilos")
        self.assertIn("== PENDIENTES", sal); self.assertIn("p-fa00000001", sal)
        for s in ("== TABS", "== FINAL DE CADA TAB", "== PR ABIERTOS", "== SESIONES"):
            self.assertNotIn(s, sal)

    def test_hilos_sigue_viendo_lo_que_cita_un_tab(self):
        (self.repo / "memory/_pendientes.md").write_text("- [ ] sin fecha — _id: p-00000000aa_\n")
        t = self.home / ".claude/projects/x/s-w1:p2.jsonl"
        t.write_text(T.json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "falta p-00000000aa"}]}}) + "\n")
        self.assertIn("p-00000000aa | sin fecha, lo cita el tab", self.sal("hilos"))

    def test_sesiones_dice_cuales_rotar(self):
        sal = self.sal("sesiones")
        self.assertIn("== SESIONES", sal)
        self.assertRegex(sal, r"w1:p2 \| bugs \| claude \| contexto 349k LLENO \| rotar ahora: SÍ")
        for s in ("== FINAL DE CADA TAB", "== PENDIENTES", "== PR ABIERTOS"):
            self.assertNotIn(s, sal)

    def test_sesiones_no_rota_lo_que_no_se_puede(self):
        self.agentes[1]["agent"] = "codex"
        self.assertRegex(self.sal("sesiones"), r"w1:p2 \| bugs \| codex \| contexto 349k LLENO \| rotar ahora: NO — .*no tiene fila de comandos")
        self.agentes[1]["agent"] = "claude"; self.pantalla["w1:p2"] = LLENO_MODAL = "Do you want to proceed?\n❯ 1. Yes\n  Context: [█░] 349k/1000k"
        self.assertRegex(self.sal("sesiones"), r"w1:p2 .*rotar ahora: NO — el tab está idle con un modal abierto")

    def test_sesiones_sin_nada_alto(self):
        self.pantalla["w1:p2"] = T.LIMPIA.replace("349k", "100k")
        self.assertIn("ninguno en aviso ni lleno", self.sal("sesiones"))

    def test_vista_desconocida_no_corre(self):
        r = self.corre("pasada", "todo-todo")
        self.assertNotEqual(r.returncode, 0)

    def test_otro_capataz_se_detecta_por_los_prefijos_del_perfil(self):
        self.agentes.append(self.ag("w1:p5", self.repo, "idle")); self.pantalla["w1:p5"] = T.LIMPIA
        self.etiquetas["w1:p5"] = "viejo-1"
        self.assertNotIn("OTRO CAPATAZ", self.sal())
        self.escribe_perfil(extra="tab.prefijos: capataz, viejo\n")
        self.assertIn("OTRO CAPATAZ en w1:p5", self.sal())


if __name__ == "__main__":
    unittest.main()
