"""La paginacion de /trabajos/ (16-11-2026, jev-seo JEV-003, JEV-002 y JEV-006).

En produccion, /trabajos/?page=2 declaraba como canonica /trabajos/ y repetia el
title y la description de la pagina 1. Para Google la pagina 2 era una copia de
la 1, aunque muestra otros trabajos. Google pide que cada pagina de una
paginacion tenga su propia canonica y no la de la primera (Search Central,
"Pagination and incremental page loading").

Lo que cuidan estas pruebas:
  . /trabajos/ y /trabajos/?page=1 siguen con canonica /trabajos/ y con el
    title y la description de siempre;
  . la pagina N>=2 tiene canonica propia (/trabajos/?page=N, absoluta), y
    title y description que dicen "página N";
  . el enlace a la pagina 1 apunta a /trabajos/ limpio, nunca a ?page=1;
  . una pagina que no existe (fuera de rango o no numerica) da 404, en vez de
    mostrar otra pagina con una canonica que no le corresponde;
  . la paginacion no entra al sitemap.
"""
import re
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from core import seo
from projects.models import Project

LISTA = "/trabajos/"
POR_PAGINA = 12
TITULO_P1 = "Trabajos realizados | FCO Climatización"
DESCRIPCION_P1 = (
    "Instalaciones y mantenciones de aire acondicionado realizadas por "
    "FCO Climatización en casas, oficinas, locales y colegios.")


def _titulo(html):
    return html.split("<title>", 1)[1].split("</title>", 1)[0]


def _meta(html):
    return re.search(r'<meta name="description" content="([^"]*)"', html).group(1)


def _canonica(html):
    return re.search(r'<link rel="canonical" href="([^"]*)"', html).group(1)


def _og_url(html):
    return re.search(r'<meta property="og:url" content="([^"]*)"', html).group(1)


def _fichas(html):
    """Los trabajos que enlaza la pagina, sin repetir."""
    return set(re.findall(r'href="/trabajos/(\d+)/"', html))


def _paginacion(html):
    return html.split('aria-label="Paginacion de trabajos"', 1)[1].split("</nav>", 1)[0]


class PaginacionDeTrabajosTests(TestCase):
    # 25 trabajos = 3 paginas: 12 + 12 + 1. La ultima con una sola ficha, como
    # la pagina 2 de produccion el 16-11-2026 (13 trabajos).
    TOTAL = 25

    def setUp(self):
        ahora = timezone.now()
        for n in range(1, self.TOTAL + 1):
            tipo = "Instalación" if n % 2 else "Mantención"
            p = Project.objects.create(title=f"{tipo} de aire acondicionado ({n:02d})")
            # Fechas separadas a proposito: la lista ordena por fecha, y el
            # reparto entre paginas no puede depender de cuantos microsegundos
            # separan dos create().
            Project.objects.filter(pk=p.pk).update(created_at=ahora - timedelta(minutes=n))

    def get(self, query=""):
        r = self.client.get(LISTA + query)
        self.assertEqual(r.status_code, 200, query)
        return r.content.decode()

    def test_la_pagina_1_no_cambia(self):
        html = self.get()
        self.assertEqual(_canonica(html), f"{seo.DOMINIO}/trabajos/")
        self.assertEqual(_titulo(html), TITULO_P1)
        self.assertEqual(_meta(html), DESCRIPCION_P1)

    def test_page_1_es_la_misma_pagina_que_la_lista(self):
        limpia, con_1 = self.get(), self.get("?page=1")
        self.assertEqual(_canonica(con_1), f"{seo.DOMINIO}/trabajos/")
        self.assertEqual(_titulo(con_1), _titulo(limpia))
        self.assertEqual(_meta(con_1), _meta(limpia))
        self.assertEqual(_fichas(con_1), _fichas(limpia))

    def test_page_vacio_es_la_pagina_1(self):
        self.assertEqual(_canonica(self.get("?page=")), f"{seo.DOMINIO}/trabajos/")

    def test_la_pagina_2_tiene_canonica_propia(self):
        html = self.get("?page=2")
        self.assertEqual(_canonica(html), f"{seo.DOMINIO}/trabajos/?page=2")
        # Open Graph sale de la misma variable: el enlace compartido no puede
        # mandar a la pagina 1.
        self.assertEqual(_og_url(html), _canonica(html))

    def test_la_ultima_pagina_tiene_canonica_propia(self):
        html = self.get("?page=3")
        self.assertEqual(_canonica(html), f"{seo.DOMINIO}/trabajos/?page=3")
        self.assertEqual(len(_fichas(html)), self.TOTAL - 2 * POR_PAGINA)

    def test_otros_parametros_no_entran_a_la_canonica(self):
        html = self.get("?page=2&utm_source=whatsapp")
        self.assertEqual(_canonica(html), f"{seo.DOMINIO}/trabajos/?page=2")

    def test_title_y_description_dicen_el_numero_de_pagina(self):
        for n in (2, 3):
            html = self.get(f"?page={n}")
            titulo, meta = _titulo(html), _meta(html)
            self.assertIn(f"página {n}", titulo)
            self.assertIn(f"Página {n} de 3", meta)
            self.assertIn("FCO Climatización", titulo)
            self.assertLessEqual(len(titulo), 60, titulo)
            self.assertLessEqual(len(meta), 155, meta)

    def test_cada_pagina_tiene_title_y_description_distintos(self):
        paginas = [self.get(q) for q in ("", "?page=2", "?page=3")]
        self.assertEqual(len({_titulo(h) for h in paginas}), 3)
        self.assertEqual(len({_meta(h) for h in paginas}), 3)

    def test_las_paginas_no_repiten_trabajos(self):
        """Lo que justifica una canonica propia: la pagina 2 muestra OTROS
        trabajos, no la misma grilla con otro numero."""
        p1, p2, p3 = (_fichas(self.get(q)) for q in ("", "?page=2", "?page=3"))
        self.assertEqual(len(p1), POR_PAGINA)
        self.assertEqual(len(p2), POR_PAGINA)
        self.assertFalse(p1 & p2 or p1 & p3 or p2 & p3)
        self.assertEqual(len(p1 | p2 | p3), self.TOTAL)

    def test_el_enlace_a_la_pagina_1_es_la_lista_limpia(self):
        for query in ("", "?page=2", "?page=3"):
            nav = _paginacion(self.get(query))
            self.assertIsNone(re.search(r'href="[^"]*page=1"', nav), query)
        # Desde la 2, "Anterior" y el "1" llevan a /trabajos/.
        nav = _paginacion(self.get("?page=2"))
        self.assertEqual(nav.count('href="/trabajos/"'), 2, nav)
        self.assertIn('href="/trabajos/?page=3"', nav)

    def test_una_pagina_que_no_existe_da_404(self):
        """Antes, ?page=99 y ?page=0 mostraban la ultima pagina y ?page=abc la
        primera, cada una en su propia URL. Con canonica por pagina serian
        copias sin fin; una pagina que no existe es un 404."""
        for query in ("?page=4", "?page=99", "?page=0", "?page=-1", "?page=abc", "?page=2.5"):
            r = self.client.get(LISTA + query)
            self.assertEqual(r.status_code, 404, query)

    def test_la_paginacion_no_entra_al_sitemap(self):
        xml = self.client.get("/sitemap.xml").content.decode()
        self.assertIn("/trabajos/</loc>", xml)
        self.assertNotIn("page=", xml)


class SinPaginacionTests(TestCase):

    def test_con_12_trabajos_no_hay_pagina_2(self):
        for n in range(1, POR_PAGINA + 1):
            Project.objects.create(title=f"Instalación de aire acondicionado ({n:02d})")
        html = self.client.get(LISTA).content.decode()
        self.assertNotIn("Paginacion de trabajos", html)
        self.assertEqual(self.client.get(LISTA + "?page=2").status_code, 404)

    def test_sin_trabajos_la_lista_sigue_respondiendo(self):
        self.assertEqual(self.client.get(LISTA).status_code, 200)
        self.assertEqual(self.client.get(LISTA + "?page=1").status_code, 200)
