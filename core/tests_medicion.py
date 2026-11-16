"""Medicion de contactos por BOTON, sin datos personales (16-11-2026).

static/js/medicion-contactos.js manda contacto_whatsapp / contacto_telefono a
GA4 con la pagina (`ubicacion`). En la guia de BTU hay seis enlaces a WhatsApp
y con la pagina sola no se sabe cual convierte: la calculadora, el cierre o el
boton flotante. Desde hoy cada boton lleva data-cta con una etiqueta fija y el
script la manda como `cta`.

Lo que se cuida:
- el COMPORTAMIENTO del script (node): manda la etiqueta, nunca el href ni el
  texto del mensaje (el de la calculadora lleva los m2 de la persona), y
  descarta cualquier etiqueta que no sea corta y en minusculas;
- que la prueba de node corra dentro de la suite (antes existia y nadie la
  corria);
- que los botones de la guia lleven su etiqueta y que TODAS las etiquetas del
  sitio pasen el filtro del script: una que no pase se pierde en silencio.
"""
import re
import shutil
import subprocess
from pathlib import Path

from django.conf import settings
from django.test import TestCase

JS = Path(settings.BASE_DIR, "static", "js", "medicion-contactos.js")
PRUEBA_JS = Path(settings.BASE_DIR, "static", "js", "medicion-contactos.test.mjs")
GUIA = "/cuantos-btu-necesito/"
ANCLA = re.compile(r"<a\b[^>]*>", re.S)


def _anclas(html, patron_href):
    return [a for a in ANCLA.findall(html) if re.search(r'href="' + patron_href, a)]


def _cta(ancla):
    m = re.search(r'data-cta="([^"]*)"', ancla)
    return m.group(1) if m else None


class ScriptDeMedicionTests(TestCase):

    def test_el_script_manda_el_boton_y_ningun_dato_personal(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node no esta instalado")
        r = subprocess.run([node, str(PRUEBA_JS), str(JS)], capture_output=True, text=True,
                           encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("FALLA", r.stdout)
        self.assertIn("data-cta llega como cta", r.stdout)


class BotonesConEtiquetaTests(TestCase):

    def setUp(self):
        self.guia = self.client.get(GUIA).content.decode()

    def test_los_botones_de_la_guia_llevan_su_etiqueta(self):
        calculadora = next(a for a in ANCLA.findall(self.guia) if 'id="btnCotizarConBtu"' in a)
        self.assertEqual(_cta(calculadora), "calculadora")
        ctas = {_cta(a) for a in _anclas(self.guia, r"https://wa\.me/")}
        for esperada in ("calculadora", "cta_final", "menu", "pie", "flotante"):
            self.assertIn(esperada, ctas)
        telefonos = {_cta(a) for a in _anclas(self.guia, "tel:")}
        self.assertIn("cta_final", telefonos)

    def test_todas_las_etiquetas_pasan_el_filtro_del_script(self):
        """El filtro es el del propio script: si alguien escribe data-cta="Guía
        BTU", el script lo descarta y ese boton deja de medirse sin aviso."""
        filtro = re.search(r"CTA_VALIDA = /(.+?)/;", JS.read_text(encoding="utf-8"))
        self.assertIsNotNone(filtro, "el script ya no tiene CTA_VALIDA")
        valida = re.compile(filtro.group(1))
        paginas = [GUIA, "/", "/aire-acondicionado-maipu/",
                   "/servicios/instalacion-aire-acondicionado/", "/trabajos/"]
        vistas = 0
        for url in paginas:
            html = self.client.get(url).content.decode()
            for etiqueta in re.findall(r'data-cta="([^"]*)"', html):
                vistas += 1
                self.assertRegex(etiqueta, valida, f"{url}: {etiqueta!r}")
        self.assertGreater(vistas, 0)
