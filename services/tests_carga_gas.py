"""Pagina de carga de gas (tanda SEO semanal del 01-12-2026).

"carga de gas aire acondicionado" sale en el autocompletado de Google con
muchas variantes y no tenia URL propia: vivia como una pregunta de reparacion
y un bloque de Maipu. Es una HIPOTESIS de demanda (Search Console: 0
impresiones; volumen desconocido), asi que la pagina se escribe solo con lo
que el sitio ya publica y se mide despues de que Google la rastree.

Lo que se cuida, ademas de title/H1/meta, sitemap y canonica:
- ningun precio, ningun gas (R32, R410A...) ni tipo de equipo que Francisco no
  haya confirmado, y el title y la meta no prometen "fuga";
- la pagina de reparacion conserva su pregunta de recarga y enlaza a esta;
- el boton de WhatsApp se mide aparte (contacto_whatsapp con cta=carga_gas).

Sobre 0f24b36 (antes del cambio) estas pruebas fallan: la URL da 404.
"""
import html as html_lib
import json
import re

from django.test import TestCase, override_settings

from core import seo
from services import catalogo

from .tests_seo import BLOQUE_LD, partes

RUTA = "/servicios/carga-de-gas-aire-acondicionado/"
URL = f"{seo.DOMINIO}{RUTA}"
TITULO = "Carga de gas de aire acondicionado split en Pudahuel | FCO"
H1 = "Carga de gas de aire acondicionado split en Ciudad de los Valles y Pudahuel"


def _visible(html):
    """El texto que se ve: sin scripts (JSON-LD, GA4) ni etiquetas."""
    sin_scripts = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", " ", html, flags=re.S)
    return html_lib.unescape(re.sub(r"<[^>]+>", " ", sin_scripts))


def _ld(html):
    return [json.loads(b) for b in BLOQUE_LD.findall(html)]


class CargaDeGasTests(TestCase):
    def setUp(self):
        r = self.client.get(RUTA)
        self.assertEqual(r.status_code, 200)
        self.html = r.content.decode()

    # -- lo que Google lee ------------------------------------------------
    def test_title_h1_y_meta_con_la_busqueda_y_dentro_del_largo(self):
        titulo, meta, h1 = partes(self.html)
        self.assertEqual(titulo, TITULO)
        self.assertLessEqual(len(titulo), 60, titulo)
        self.assertEqual(h1, H1)
        self.assertEqual(len(re.findall(r"<h1\b", self.html)), 1)
        self.assertLessEqual(len(meta), 155, meta)
        self.assertIn("carga de gas", meta.lower())
        for comuna in ("Ciudad de los Valles", "Pudahuel", "Maipú"):
            self.assertIn(comuna, meta)

    def test_canonica_propia(self):
        self.assertIn(f'<link rel="canonical" href="{URL}">', self.html)

    def test_esta_en_el_sitemap_en_servicios_en_la_portada_y_en_el_pie(self):
        # El sitemap arma el dominio con el host del pedido (en produccion,
        # fcoclimatizacion.cl; en la prueba, testserver): se compara la ruta.
        self.assertIn(f"{RUTA}</loc>", self.client.get("/sitemap.xml").content.decode())
        for ruta in ("/servicios/", "/"):
            cuerpo = self.client.get(ruta).content.decode().split("<footer", 1)[0]
            self.assertIn(f'href="{RUTA}"', cuerpo, ruta)
        for ruta in ("/", "/cuantos-btu-necesito/", "/servicios/instalacion-aire-acondicionado/"):
            pie = self.client.get(ruta).content.decode().split("<footer", 1)[1]
            self.assertIn(f'<a href="{RUTA}">Carga de gas</a>', pie, ruta)

    # -- lo que NO puede decir -------------------------------------------
    def test_sin_precios_ni_gases_ni_equipos_que_francisco_no_confirmo(self):
        texto = _visible(self.html)
        self.assertIsNone(re.search(r"\$\s?\d", texto), "precio")
        for invento in (r"R-?32", r"R-?410", r"R-?22", r"ventanas?", r"port[aá]til", r"nitr[oó]geno",
                        r"detector", r"electr[oó]nic[oa]", r"UF", r"IVA", r"precio desde"):
            self.assertIsNone(re.search(rf"\b{invento}\b", texto, re.I), invento)

    def test_title_y_meta_no_prometen_buscar_la_fuga(self):
        titulo, meta, h1 = partes(self.html)
        for texto in (titulo, meta, h1):
            self.assertNotIn("fuga", texto.lower(), texto)

    def test_la_foto_no_dice_ser_una_carga_de_gas(self):
        figura = self.html.split('class="figura-servicio', 1)[1].split("</figure>", 1)[0]
        alt = re.search(r'alt="([^"]*)"', figura).group(1)
        self.assertNotIn("Carga de gas", html_lib.unescape(alt))
        self.assertIn("temperatura", html_lib.unescape(alt))

    # -- lo que responde ---------------------------------------------------
    def test_responde_por_que_la_carga_va_despues_del_diagnostico(self):
        texto = _visible(self.html)
        for dato in ("Cómo saber si a tu split le falta gas", "Por qué no basta con cargar el gas",
                     "después del diagnóstico", "Revisión de presiones y carga de gas cuando corresponde",
                     "taller automotriz", "cómo se cobra la visita"):
            self.assertIn(dato, texto, dato)

    # -- datos estructurados -------------------------------------------------
    def test_service_del_hvacbusiness_en_las_comunas_confirmadas_y_faq_igual_a_lo_visible(self):
        nodos = _ld(self.html)
        servicio = next(n for n in nodos if n.get("@type") == "Service")
        self.assertEqual(servicio["url"], URL)
        self.assertEqual(servicio["provider"]["@type"], "HVACBusiness")
        self.assertEqual(servicio["areaServed"], seo.area_servida())
        faq = next(n for n in nodos if n.get("@type") == "FAQPage")
        visibles = [html_lib.unescape(p) for p in re.findall(r"<summary>(.*?)</summary>", self.html, re.S)]
        self.assertEqual([q["name"] for q in faq["mainEntity"]], visibles)
        migas = next(n for n in nodos if n.get("@type") == "BreadcrumbList")
        self.assertEqual(migas["itemListElement"][-1]["item"], URL)

    # -- medicion ----------------------------------------------------------
    @override_settings(GA4_MEASUREMENT_ID="G-PRUEBA")
    def test_el_whatsapp_de_la_pagina_se_mide_con_su_propia_etiqueta(self):
        html = self.client.get(RUTA).content.decode()
        self.assertIn("js/medicion-contactos.js", html)
        boton = next(a for a in re.findall(r"<a\b[^>]*>", html, re.S)
                     if "wa.me/" in a and "quiero%20cotizar:%20Carga" in a)
        self.assertIn('data-cta="carga_gas"', boton)
        self.assertRegex(catalogo.servicio("carga-de-gas-aire-acondicionado")["cta"], r"^[a-z0-9_]{1,40}$")

    def test_los_otros_servicios_no_cambian_su_boton(self):
        html = self.client.get("/servicios/instalacion-aire-acondicionado/").content.decode()
        boton = next(a for a in re.findall(r"<a\b[^>]*>", html, re.S) if "quiero%20cotizar:%20Instalaci" in a)
        self.assertNotIn("data-cta", boton)


class EnlacesHaciaCargaDeGasTests(TestCase):
    """La pagina nueva recibe enlaces de las que ya hablaban del gas, sin que
    estas pierdan lo que dicen."""

    def test_reparacion_conserva_su_pregunta_de_recarga_y_enlaza_aca(self):
        html = self.client.get("/servicios/reparacion-aire-acondicionado/").content.decode()
        self.assertIn("<summary>¿Hacen recarga de gas?</summary>", html)
        self.assertIn("Revisión de presiones y carga de gas cuando corresponde", html)
        self.assertIn(f'href="{RUTA}"', html.split("<footer", 1)[0])

    def test_el_bloque_de_recarga_de_maipu_enlaza_aca_y_dice_lo_mismo(self):
        html = self.client.get("/aire-acondicionado-maipu/").content.decode()
        bloque = html.split("Recarga de gas de aire acondicionado en Maipú</span>", 1)[1].split("</section>", 1)[0]
        self.assertIn(f'href="{RUTA}"', bloque)
        self.assertIn("taller automotriz", bloque)

    def test_la_guia_de_btu_enlaza_aca_para_quien_ya_tiene_el_equipo(self):
        html = self.client.get("/cuantos-btu-necesito/").content.decode()
        cuerpo = html.split("<footer", 1)[0]
        self.assertIn(f'href="{RUTA}"', cuerpo)
        self.assertIn("enfría menos que antes", cuerpo)
