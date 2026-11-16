"""La guia /cuantos-btu-necesito/ (core/btu.py), tanda SEO del 03-11-2026.

Lo que se cuida:
- que responda las busquedas del autocompletado con la palabra exacta
  (titulo, H1 y meta dentro del largo);
- que la tabla publicada diga LO MISMO que la calculadora: cada celda se le
  pasa al script real (capacidad.js) con node;
- que el FAQ marcado sea el visible, que este en el sitemap y que el sitio la
  enlace (una pagina que nadie enlaza no se indexa);
- que no publique precios ni sea una copia de la portada.
"""
import html as html_lib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import TestCase

from core import btu, seo
from core.similitud import parte_copiada

RUTA = "/cuantos-btu-necesito/"
BLOQUE_LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
JS = Path(settings.BASE_DIR, "static", "js", "capacidad.js")
PRUEBA_JS = Path(settings.BASE_DIR, "static", "js", "capacidad.test.mjs")


def _partes(html):
    titulo = html_lib.unescape(html.split("<title>", 1)[1].split("</title>", 1)[0].strip())
    meta = html_lib.unescape(re.search(r'<meta name="description" content="([^"]*)"', html).group(1))
    h1s = [html_lib.unescape(re.sub(r"<[^>]+>|\s+", " ", h).strip())
           for h in re.findall(r"<h1[^>]*>(.*?)</h1>", html, re.S)]
    return titulo, meta, h1s


class PaginaBtuTests(TestCase):

    def setUp(self):
        self.r = self.client.get(RUTA)
        self.html = self.r.content.decode()

    def test_la_pagina_existe(self):
        self.assertEqual(self.r.status_code, 200)

    def test_titulo_h1_y_meta_con_la_palabra_que_se_busca(self):
        """16-11: las tres busquedas con mas impresiones son "btu por m2",
        "tabla btu por m2" y "cuantos btu necesito para 20 metros cuadrados"."""
        titulo, meta, h1s = _partes(self.html)
        self.assertIn("Tabla de BTU por m²", titulo)
        self.assertIn("cuántos BTU necesito", titulo)
        self.assertLessEqual(len(titulo), 60, titulo)
        self.assertNotIn("Santiago", titulo)
        self.assertEqual(len(h1s), 1)
        self.assertIn("Cuántos BTU necesito", h1s[0])
        self.assertIn("600 BTU por m²", meta)
        self.assertIn("para 20 m²", meta)
        self.assertIn("Tabla por metros cuadrados", meta)
        self.assertLessEqual(len(meta), 155, meta)

    def test_la_meta_no_regala_la_tabla_entera(self):
        """La meta anterior listaba 9.000 / 12.000 / 18.000 / 24.000 BTU con sus
        m²: la respuesta quedaba completa en Google y no habia por que entrar."""
        _, meta, _ = _partes(self.html)
        self.assertNotIn("hasta 15 m²", meta)
        self.assertNotIn("24.000 BTU hasta 40 m²", meta)

    def test_las_cifras_de_la_meta_salen_de_la_formula(self):
        """Si alguien escribe la meta a mano y se equivoca de cifra, falla."""
        _, meta, _ = _partes(self.html)
        m = re.search(r"Unos ([\d.]+) BTU por m²: para (\d+) m², ([\d.]+) BTU, o ([\d.]+) con sol directo", meta)
        self.assertIsNotNone(m, meta)
        base, m2, normal, sol = m.groups()
        # la base es la que usa de verdad la calculadora publicada
        en_el_js = re.search(r"var btu = m2 \* (\d+);", JS.read_text(encoding="utf-8"))
        self.assertEqual(base, en_el_js.group(1))
        self.assertEqual(normal, btu.miles(btu.estimar_btu(int(m2))))
        self.assertEqual(sol, btu.miles(btu.estimar_btu(int(m2), "caluroso")))
        # y la pagina dice lo mismo en su pregunta de 20 m²
        self.assertIn(f"Unos {normal} BTU en un ambiente normal", self.html)

    def test_canonical_absoluto_a_si_misma(self):
        self.assertIn(f'<link rel="canonical" href="{seo.DOMINIO}{RUTA}"', self.html)

    def test_la_respuesta_corta_va_arriba(self):
        """Lo primero que se lee responde la pregunta, antes de la tabla."""
        cuerpo = self.html.split("<main", 1)[1]
        antes_de_la_tabla = cuerpo.split('id="tabla-m2"', 1)[0]
        self.assertIn("600 BTU por metro", antes_de_la_tabla)
        self.assertIn("12.000 BTU hasta 20 m²", antes_de_la_tabla)

    def test_la_tabla_publica_lo_que_da_la_formula(self):
        tabla = self.html.split('aria-labelledby="tabla-m2"', 1)[1].split("</table>", 1)[0]
        for fila in btu.tabla_por_m2():
            celda = tabla.split(f"{fila['m2']} m²", 1)[1].split("</tr>", 1)[0]
            for uso in btu.USOS:
                self.assertIn(f"{btu.miles(fila['btu'][uso])} BTU", celda, (fila["m2"], uso))
        # las piezas que mas se buscan, con su nombre
        for pieza in ("3 x 3", "4 x 4", "5 x 5"):
            self.assertIn(pieza, tabla)

    def test_los_supuestos_van_junto_a_la_tabla(self):
        """16-11: quien busca "tabla btu por m2" lee la tabla y se va. Los
        supuestos (techo normal; sol, personas, aislacion) tienen que estar
        ANTES de la tabla, no solo en una seccion de mas abajo."""
        antes_de_la_tabla = self.html.split('id="tabla-m2"', 1)[1].split("<table", 1)[0]
        texto = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", antes_de_la_tabla))
        self.assertIn(f"parte de {btu.BTU_POR_M2} BTU por metro cuadrado", texto)
        self.assertIn("techo de altura normal", texto)
        for factor in ("sol directo", "personas", "aislación"):
            self.assertIn(factor, texto)
        # lleva a la explicacion, y el ancla existe
        self.assertIn('href="#que-cambia"', antes_de_la_tabla)
        self.assertIn('id="que-cambia"', self.html)
        # la tabla al reves dice que usa lo mismo
        al_reves = self.html.split('id="tabla-equipo"', 1)[1].split("<table", 1)[0]
        self.assertIn("mismos supuestos", al_reves)

    def test_los_supuestos_no_inventan_cifras(self):
        """Ni altura en metros ni porcentajes que la calculadora no aplica."""
        bloque = self.html.split('class="supuestos-tabla"', 1)[1].split("</p>", 1)[0]
        self.assertNotRegex(bloque, r"\d+[,.]?\d*\s?m\b")
        self.assertNotIn("%", bloque)

    def test_la_tabla_por_equipo_responde_para_cuantos_metros(self):
        tabla = self.html.split('aria-labelledby="tabla-equipo"', 1)[1].split("</table>", 1)[0]
        self.assertIn("12.000 BTU", tabla)
        self.assertIn("hasta 20 m²", tabla)
        self.assertIn("3.020", tabla)  # frigorias de 12.000 BTU

    def test_la_tabla_y_la_calculadora_dicen_lo_mismo(self):
        """Cada celda publicada se le pasa al script real. Para la tabla por
        equipo: el maximo de m2 da ese equipo (o uno menor) y un m2 mas ya no."""
        node = shutil.which("node")
        if not node:
            self.skipTest("node no esta instalado")
        casos = []
        for fila in btu.tabla_por_m2():
            for uso in btu.USOS:
                casos.append([fila["m2"], uso, fila["btu"][uso]])
        for fila in btu.tabla_por_equipo():
            for uso in btu.USOS:
                m2 = fila["m2"][uso]
                self.assertLessEqual(btu.estimar_btu(m2, uso), fila["btu"])
                self.assertGreater(btu.estimar_btu(m2 + 1, uso), fila["btu"])
                casos.append([m2, uso, btu.estimar_btu(m2, uso)])
                casos.append([m2 + 1, uso, btu.estimar_btu(m2 + 1, uso)])
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                         encoding="utf-8") as f:
            json.dump(casos, f)
        try:
            r = subprocess.run([node, str(PRUEBA_JS), str(JS), f.name], capture_output=True,
                               text=True, encoding="utf-8", timeout=60)
        finally:
            Path(f.name).unlink()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(r.stdout.count("OK   tabla:"), len(casos), r.stdout)

    def test_tiene_la_calculadora_funcionando(self):
        for id_ in ("m2", "uso", "btnCalc", "resultado", "btnCotizarConBtu"):
            self.assertIn(f'id="{id_}"', self.html, id_)
        self.assertRegex(self.html, r'<script src="[^"]*js/capacidad\.js"[^>]*defer')

    def test_el_faq_marcado_es_el_que_se_ve(self):
        bloques = [json.loads(b) for b in BLOQUE_LD.findall(self.html)]
        faq = [b for b in bloques if b.get("@type") == "FAQPage"]
        self.assertEqual(len(faq), 1)
        marcadas = [q["name"] for q in faq[0]["mainEntity"]]
        visibles = [html_lib.unescape(p) for p in re.findall(r"<summary>(.*?)</summary>", self.html)]
        self.assertEqual(sorted(marcadas), sorted(visibles))
        self.assertIn("¿Cuántos BTU necesito para 20 m²?", visibles)

    def test_la_miga_es_la_pagina(self):
        bloques = [json.loads(b) for b in BLOQUE_LD.findall(self.html)]
        migas = next(b for b in bloques if b.get("@type") == "BreadcrumbList")
        self.assertEqual(migas["itemListElement"][-1]["item"], f"{seo.DOMINIO}{RUTA}")

    def test_enlaza_a_instalacion_y_venta(self):
        """Guia -> servicios: quien ya sabe los BTU sigue al equipo."""
        self.assertIn('href="/servicios/instalacion-aire-acondicionado/"', self.html)
        self.assertIn('href="/servicios/venta-equipos-climatizacion/"', self.html)

    def test_no_publica_precios(self):
        principal = self.html.split("<main", 1)[1].split("</main>", 1)[0]
        self.assertNotRegex(principal, r"\$\s?\d")

    def test_no_es_una_copia_de_la_portada_ni_de_la_venta(self):
        for otra in ("/", "/servicios/venta-equipos-climatizacion/"):
            parte = parte_copiada(self.html, self.client.get(otra).content.decode())
            self.assertLess(parte, 0.25, f"{otra}: {parte:.0%} del texto repetido")


class EnlacesHaciaLaGuiaTests(TestCase):
    """Sin enlaces internos la pagina queda huerfana."""

    def _enlaza(self, url):
        return f'href="{RUTA}"' in self.client.get(url).content.decode()

    def test_la_portada_la_enlaza_desde_la_calculadora(self):
        html = self.client.get("/").content.decode()
        calculadora = html.split('id="capacidad"', 1)[1].split("</section>", 1)[0]
        self.assertIn(f'href="{RUTA}"', calculadora)

    def test_el_pie_la_enlaza_en_todo_el_sitio(self):
        html = self.client.get("/trabajos/").content.decode()
        pie = html.split("<footer", 1)[1]
        self.assertIn(f'href="{RUTA}"', pie)

    def test_la_venta_la_enlaza_donde_explica_la_capacidad(self):
        self.assertTrue(self._enlaza("/servicios/venta-equipos-climatizacion/"))

    def test_esta_en_el_sitemap(self):
        xml = self.client.get("/sitemap.xml").content.decode()
        self.assertIn(f"{RUTA}</loc>", xml)

    def test_la_portada_sigue_con_su_calculadora(self):
        """La calculadora paso a un parcial: la portada la sigue mostrando."""
        html = self.client.get("/").content.decode()
        self.assertIn('id="btnCalc"', html)
        self.assertIn("¿Qué capacidad necesito?", html)


class LlamadoDespuesDeLaTablaTests(TestCase):
    """16-11-2026: quien entra por "tabla btu por m2" lee la tabla y se va.
    El llamado a cotizar va justo despues de la tabla, lleva a un servicio que
    existe y a las zonas confirmadas, y se mide sin datos personales."""

    def setUp(self):
        self.html = self.client.get(RUTA).content.decode()
        self.bloque = self.html.split('class="cta-guia', 1)[1].split("</aside>", 1)[0]

    def test_va_entre_la_tabla_y_la_tabla_al_reves(self):
        tabla_m2 = self.html.index('id="tabla-m2"')
        llamado = self.html.index('class="cta-guia')
        al_reves = self.html.index('id="tabla-equipo"')
        self.assertLess(tabla_m2, llamado)
        self.assertLess(llamado, al_reves)
        self.assertLess(self.html.index("</table>", tabla_m2), llamado)

    def test_el_whatsapp_es_el_del_negocio_y_dice_de_donde_viene(self):
        enlace = re.search(r'<a\b[^>]*data-cta="guia_btu_tabla"[^>]*>', self.bloque)
        self.assertIsNotNone(enlace, "el boton de WhatsApp no tiene su data-cta")
        href = html_lib.unescape(re.search(r'href="([^"]+)"', enlace.group(0)).group(1))
        numero = settings.WHATSAPP_PHONE.replace("+", "").replace(" ", "")
        self.assertTrue(href.startswith(f"https://wa.me/{numero}?text="), href)
        self.assertIn("tabla%20de%20BTU", href)

    def test_lleva_a_la_instalacion(self):
        self.assertIn('href="/servicios/instalacion-aire-acondicionado/"', self.bloque)

    def test_nombra_solo_las_zonas_confirmadas_y_enlaza_su_pagina(self):
        from core import zonas
        for z in zonas.ZONAS:
            self.assertIn(f'href="{zonas.ruta(z)}">{z["nombre"]}</a>', self.bloque)
        # ninguna comuna sin pagina (sin confirmar) aparece en el llamado
        con_pagina = {z["nombre"] for z in zonas.ZONAS}
        for comuna in seo.COMUNAS:
            if comuna not in con_pagina:
                self.assertNotIn(comuna, self.bloque)
        self.assertIn(seo.COBERTURA_NACIONAL, self.bloque)

    def test_sin_precios_ni_plazos(self):
        self.assertNotRegex(self.bloque, r"\$\s?\d")
        for palabra in ("horas", "días", "gratis", "garantía de", "desde $"):
            self.assertNotIn(palabra, self.bloque)

    def test_ningun_enlace_interno_de_la_guia_lleva_a_una_pagina_que_no_existe(self):
        """Pedido del handoff del 16-11: un CTA a un 404 no se nota hasta que
        alguien lo aprieta. Cada enlace interno de <main> responde 200."""
        principal = self.html.split("<main", 1)[1].split("</main>", 1)[0]
        internos = sorted({h.split("#", 1)[0] for h in re.findall(r'href="(/[^"]*)"', principal)
                           if not h.startswith("/static/")} - {""})
        self.assertIn("/servicios/instalacion-aire-acondicionado/", internos)
        for url in internos:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        # y las anclas de la misma pagina existen
        for ancla in set(re.findall(r'href="#([^"]+)"', principal)):
            self.assertIn(f'id="{ancla}"', self.html, ancla)
