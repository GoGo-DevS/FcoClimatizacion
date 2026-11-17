"""Navidad 2026 (16-11 al 26-12-2026): franja de saludo, guirnalda, gorros y nieve.

v2 del 17-11-2026. Lo fijo lo decide el SERVIDOR por fecha (core/navidad.py y
el context processor "navidad"), asi que viene en el HTML desde el primer
pintado: sin corrimiento de layout y funcionando sin JavaScript. La nieve que
cae la agrega static/js/navidad.js. Lo que se cuida aca:

- la ventana exacta, en hora de Chile: el 15-11 y el 27-12 no hay nada; el
  16-11 a las 00:00 y el 26-12 a las 23:59:59 si;
- fuera de fecha el HTML sale como siempre (ni clase, ni franja, ni script);
- que la franja sea solo un saludo (sin precios ni ofertas);
- que todo el CSS navideno dependa de la clase que pone el servidor y que la
  nieve no tape toques ni se mueva con "reducir movimiento";
- el comportamiento de la nieve con el reloj simulado (node, navidad.test.mjs).
"""
import re
import shutil
import subprocess
from datetime import datetime, timezone as tz
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import TestCase

from core import navidad

JS = Path(settings.BASE_DIR, "static", "js", "navidad.js")
PRUEBA_JS = Path(settings.BASE_DIR, "static", "js", "navidad.test.mjs")
CSS = Path(settings.BASE_DIR, "static", "css", "site.css")
FRANJA = Path(settings.BASE_DIR, "templates", "core", "_navidad_franja.html")
GUIRNALDA = Path(settings.BASE_DIR, "static", "img", "navidad", "guirnalda.svg")
MARCA_CSS = "NAVIDAD 2026 (16-11 al 26-12-2026)"
SALUDO = "les desea FCO Climatización"


def chile(*partes):
    return datetime(*partes, tzinfo=navidad.ZONA)


def bloque_navidad_css():
    css = CSS.read_text(encoding="utf-8")
    # Desde el comentario que abre el bloque, para que sus /* */ queden enteros.
    inicio = css.rindex("/*", 0, css.index(MARCA_CSS))
    return css[inicio:]


class VentanaTests(TestCase):
    """La ventana sola, sin pedir paginas."""

    def test_bordes_de_la_ventana_en_hora_de_chile(self):
        self.assertFalse(navidad.activa(chile(2026, 11, 15, 23, 59, 59)))
        self.assertTrue(navidad.activa(chile(2026, 11, 16, 0, 0, 0)))
        self.assertTrue(navidad.activa(chile(2026, 12, 26, 23, 59, 59)))
        self.assertFalse(navidad.activa(chile(2026, 12, 27, 0, 0, 0)))

    def test_la_hora_de_chile_manda_no_la_del_servidor(self):
        """Render corre en UTC: las 02:00 UTC del 16-11 son las 23:00 del 15-11
        en Chile, todavia sin Navidad."""
        self.assertFalse(navidad.activa(datetime(2026, 11, 16, 2, 0, tzinfo=tz.utc)))
        self.assertTrue(navidad.activa(datetime(2026, 11, 16, 3, 0, tzinfo=tz.utc)))

    def test_el_js_usa_la_misma_ventana(self):
        js = JS.read_text(encoding="utf-8")
        inicio = re.search(r'inicio: "([^"]+)"', js).group(1)
        fin = re.search(r'fin: "([^"]+)"', js).group(1)
        self.assertEqual(datetime.fromisoformat(inicio), navidad.INICIO)
        self.assertEqual(datetime.fromisoformat(fin), navidad.FIN)


class PaginaPorFechaTests(TestCase):
    """La pagina que entrega el servidor segun el dia."""

    def pedir(self, cuando, ruta="/"):
        with mock.patch("core.navidad.ahora", return_value=cuando):
            return self.client.get(ruta).content.decode()

    def assertConNavidad(self, html, ruta):
        self.assertIn('<html lang="es" class="tema-navidad">', html, ruta)
        self.assertIn("¡Felices Fiestas!", html, ruta)
        self.assertIn(SALUDO, html, ruta)
        self.assertIn('class="navidad-guirnalda"', html, ruta)
        self.assertRegex(html, r'<script src="[^"]*js/navidad\.js"[^>]*defer', ruta)

    def assertSinNavidad(self, html, ruta):
        self.assertIn('<html lang="es">', html, ruta)
        for rastro in ("tema-navidad", "navidad-franja", "navidad-guirnalda", "navidad.js", "Felices Fiestas"):
            self.assertNotIn(rastro, html, f"{ruta}: {rastro}")

    def test_15_11_no_aparece(self):
        for cuando in (chile(2026, 11, 15, 12, 0), chile(2026, 11, 15, 23, 59, 59)):
            self.assertSinNavidad(self.pedir(cuando), cuando)

    def test_27_12_no_aparece(self):
        for cuando in (chile(2026, 12, 27, 0, 0), chile(2026, 12, 27, 12, 0)):
            self.assertSinNavidad(self.pedir(cuando), cuando)

    def test_16_11_y_26_12_si_aparece(self):
        for cuando in (chile(2026, 11, 16, 0, 0), chile(2026, 12, 26, 23, 59, 59)):
            self.assertConNavidad(self.pedir(cuando), cuando)

    def test_en_todo_el_sitio(self):
        dia = chile(2026, 12, 1, 12, 0)
        for ruta in ("/", "/servicios/", "/servicios/instalacion-aire-acondicionado/",
                     "/trabajos/", "/cuantos-btu-necesito/", "/aire-acondicionado-maipu/"):
            self.assertConNavidad(self.pedir(dia, ruta), ruta)

    def test_la_franja_viene_antes_del_menu(self):
        """Del servidor, en el flujo y arriba del menu: no la inserta un JS
        despues (eso correria el contenido)."""
        html = self.pedir(chile(2026, 12, 1, 12, 0))
        self.assertLess(html.index("<body"), html.index('class="navidad-franja"'))
        self.assertLess(html.index('class="navidad-franja"'), html.index('class="navbar'))

    def test_el_tree_de_instagram_no_lleva_franja(self):
        """/links/ quita el menu a proposito (un solo camino: WhatsApp). La
        franja y la guirnalda viven en el bloque del menu y se van con el."""
        html = self.pedir(chile(2026, 12, 1, 12, 0), "/links/")
        self.assertNotIn("navidad-franja", html)
        self.assertNotIn("navidad-guirnalda", html)


class FranjaYEstilosTests(TestCase):

    def test_la_franja_es_un_saludo_sin_precios_ni_ofertas(self):
        texto = re.sub(r"\{% comment %\}.*?\{% endcomment %\}", "", FRANJA.read_text(encoding="utf-8"), flags=re.S)
        texto = re.sub(r"<[^>]+>", " ", texto)
        self.assertIn("¡Felices Fiestas!", texto)
        self.assertIn(SALUDO, texto)
        for prohibido in ("$", "uf ", "%", "descuento", "oferta", "gratis", "promo"):
            self.assertNotIn(prohibido, texto.lower(), prohibido)

    def test_todo_el_css_navideno_depende_de_la_clase_del_servidor(self):
        """Una regla navidena suelta (sin html.tema-navidad) se veria fuera de
        fecha. La unica excepcion es el canvas de la nieve, que solo existe si
        el script lo crea."""
        sin_comentarios = re.sub(r"/\*.*?\*/", "", bloque_navidad_css(), flags=re.S)
        selectores = []
        for sel in re.findall(r"([^{};]+)\{", sin_comentarios):
            sel = sel.strip()
            if sel.startswith("@"):
                continue
            for s in sel.split(","):
                s = s.strip()
                if s and not re.fullmatch(r"from|to|[\d.]+%", s):
                    selectores.append(s)
        self.assertGreater(len(selectores), 15)
        for s in selectores:
            self.assertTrue(
                s == "html.tema-navidad" or s.startswith("html.tema-navidad ") or s == ".navidad-nieve",
                f"regla navidena que se veria siempre: {s!r}",
            )

    def test_lo_decorativo_no_recibe_toques(self):
        bloque = re.sub(r"/\*.*?\*/", "", bloque_navidad_css(), flags=re.S)
        for pieza in (".navidad-franja::before", ".navidad-franja::after", ".navidad-guirnalda",
                      ".navidad-guirnalda::before", ".navidad-guirnalda::after", ".navbar-brand::before",
                      ".btn-success::before", ".wa-float::before", ".navidad-nieve"):
            # Todas las reglas que nombran la pieza, en orden: manda la ULTIMA
            # declaracion de pointer-events (una posterior en "auto" la anularia).
            reglas = re.findall(re.escape(pieza) + r"[\s,][^{]*\{([^}]*)\}", bloque)
            self.assertTrue(reglas, pieza)
            valores = [v for r in reglas for v in re.findall(r"pointer-events:\s*([a-z]+)", r)]
            self.assertTrue(valores, f"{pieza}: sin pointer-events")
            self.assertEqual(valores[-1], "none", f"{pieza}: {valores}")

    def test_reducir_movimiento_apaga_lo_animado_y_deja_lo_fijo(self):
        bloque = bloque_navidad_css()
        reducido = re.search(r"@media \(prefers-reduced-motion: reduce\)\s*\{(.*?)\n\}", bloque, re.S)
        self.assertIsNotNone(reducido)
        cuerpo = reducido.group(1)
        self.assertRegex(cuerpo, r"\.navidad-nieve\s*\{\s*display:\s*none")
        self.assertIn("animation: none", cuerpo)
        # Lo fijo NO se esconde: Diego tiene "reducir movimiento" encendido.
        for fijo in ("navidad-franja", "navbar-brand", "wa-float", "btn-success"):
            self.assertNotIn(fijo, cuerpo, fijo)
        self.assertNotRegex(cuerpo, r"\.navidad-guirnalda\s*\{[^}]*display:\s*none")
        self.assertIn("prefers-reduced-motion: reduce", JS.read_text(encoding="utf-8"))

    def test_la_guirnalda_es_un_svg_liviano(self):
        svg = GUIRNALDA.read_text(encoding="utf-8")
        self.assertTrue(svg.lstrip().startswith("<svg"))
        self.assertLess(len(svg.encode()), 20_000)
        self.assertNotIn("<script", svg)
        self.assertIn('url("../img/navidad/guirnalda.svg")', bloque_navidad_css())

    def test_comportamiento_de_la_nieve_con_el_reloj_simulado(self):
        """Antes, dentro y despues de la ventana; con y sin la clase del
        servidor; con y sin menos movimiento; la nieve deja pasar los toques y
        se detiene al bajar."""
        node = shutil.which("node")
        if not node:
            self.skipTest("node no esta instalado")
        r = subprocess.run([node, str(PRUEBA_JS), str(JS)], capture_output=True,
                           text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
