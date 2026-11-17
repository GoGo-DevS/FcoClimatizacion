"""Decoracion de Navidad 2026 (luces, gorro y nieve), 16-11 al 26-12-2026.

Es un regalo de la mantencion y tiene que apagarse SOLA: si dependiera de otro
deploy, quedaria publicada en marzo. Por eso el HTML no trae nada navideno y
static/js/navidad.js la enciende solo dentro de la ventana. Lo que se cuida:

- que la pagina sin JS (lo que entrega el servidor) no muestre nada;
- que todo el CSS navideno dependa de la clase que pone el script;
- el comportamiento con el reloj simulado (antes, dentro, despues, menos
  movimiento), que corre con node en static/js/navidad.test.mjs.
"""
import re
import shutil
import subprocess
from pathlib import Path

from django.conf import settings
from django.test import TestCase

JS = Path(settings.BASE_DIR, "static", "js", "navidad.js")
PRUEBA_JS = Path(settings.BASE_DIR, "static", "js", "navidad.test.mjs")
CSS = Path(settings.BASE_DIR, "static", "css", "site.css")
MARCA_CSS = "NAVIDAD 2026 (16-11 al 26-12-2026)"


def bloque_navidad_css():
    css = CSS.read_text(encoding="utf-8")
    # Desde el comentario que abre el bloque, para que sus /* */ queden enteros.
    inicio = css.rindex("/*", 0, css.index(MARCA_CSS))
    return css[inicio:]


class NavidadTests(TestCase):

    def setUp(self):
        self.html = self.client.get("/").content.decode()

    def test_todas_las_paginas_cargan_el_script_con_defer(self):
        for ruta in ("/", "/servicios/", "/trabajos/", "/cuantos-btu-necesito/"):
            html = self.client.get(ruta).content.decode()
            self.assertRegex(html, r'<script src="[^"]*js/navidad\.js"[^>]*defer', ruta)

    def test_sin_js_no_hay_nada_navideno(self):
        """Lo que entrega el servidor es el estado seguro: ni la clase que
        enciende el CSS ni el canvas de la nieve."""
        self.assertNotIn("tema-navidad", self.html)
        self.assertNotIn("navidad-nieve", self.html)
        self.assertNotIn("<canvas", self.html)

    def test_todo_el_css_navideno_depende_de_la_clase_del_script(self):
        """Una regla navidena suelta (sin html.tema-navidad) se veria sin JS y
        despues del 26-12. La unica excepcion es el canvas, que solo existe si
        el script lo crea."""
        bloque = bloque_navidad_css()
        sin_comentarios = re.sub(r"/\*.*?\*/", "", bloque, flags=re.S)
        selectores = []
        for sel in re.findall(r"([^{}@]+)\{", sin_comentarios):
            sel = sel.strip()
            if not sel or sel in ("to", "from") or sel.startswith("@"):
                continue
            selectores.extend(s.strip() for s in sel.split(","))
        self.assertTrue(selectores)
        for s in selectores:
            if s.startswith("media") or s.startswith("keyframes"):
                continue
            self.assertTrue(
                s.startswith("html.tema-navidad ") or s == ".navidad-nieve",
                f"regla navidena que se veria siempre: {s!r}",
            )

    def test_la_nieve_no_tapa_toques_y_respeta_menos_movimiento(self):
        bloque = bloque_navidad_css()
        regla = re.search(r"\.navidad-nieve\s*\{([^}]*)\}", bloque)
        self.assertIsNotNone(regla)
        self.assertIn("pointer-events: none", regla.group(1))
        self.assertIn("position: fixed", regla.group(1))
        reducido = re.search(r"@media \(prefers-reduced-motion: reduce\)\s*\{(.*?)\n\}", bloque, re.S)
        self.assertIsNotNone(reducido)
        self.assertRegex(reducido.group(1), r"\.navidad-nieve\s*\{\s*display:\s*none")
        js = JS.read_text(encoding="utf-8")
        self.assertIn("prefers-reduced-motion: reduce", js)

    def test_la_ventana_es_la_acordada(self):
        js = JS.read_text(encoding="utf-8")
        self.assertIn('inicio: "2026-11-16T00:00:00-03:00"', js)
        self.assertIn('fin: "2026-12-26T23:59:00-03:00"', js)

    def test_comportamiento_con_el_reloj_simulado(self):
        """Antes, dentro y despues de la ventana; con y sin menos movimiento;
        la nieve deja pasar los toques y se detiene al bajar."""
        node = shutil.which("node")
        if not node:
            self.skipTest("node no esta instalado")
        r = subprocess.run([node, str(PRUEBA_JS), str(JS)], capture_output=True,
                           text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
