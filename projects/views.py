from django.core.paginator import InvalidPage, Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, render

from core import seo

from services import catalogo

from .ficha import ficha, trabajos_de_familia
from .models import Project
from .utils import is_segmented_title, pick_cover_image

TRABAJOS_POR_PAGINA = 12
TITULO_LISTA = "Trabajos realizados | FCO Climatización"
DESCRIPCION_LISTA = (
    "Instalaciones y mantenciones de aire acondicionado realizadas por "
    "FCO Climatización en casas, oficinas, locales y colegios.")


def _seo_de_la_pagina(numero, total):
    """Title, description y canonica de cada pagina de /trabajos/.

    Hasta el 16-11-2026 todas las paginas declaraban como canonica /trabajos/
    y repetian el title y la description de la primera (jev-seo JEV-003, 002 y
    006): para Google la pagina 2 era una copia de la 1, aunque muestra otros
    trabajos. Google pide que cada pagina de una paginacion tenga su propia
    canonica, nunca la de la primera. La pagina 1, con o sin ?page=1, es la
    misma pagina y sigue apuntando a /trabajos/.
    """
    if numero == 1:
        return TITULO_LISTA, DESCRIPCION_LISTA, f"{seo.DOMINIO}/trabajos/"
    return (
        f"Trabajos realizados, página {numero} | FCO Climatización",
        f"Página {numero} de {total} de los trabajos de aire acondicionado "
        "realizados por FCO Climatización, con factura y garantía. Mira cada "
        "ficha y cotiza por WhatsApp.",
        f"{seo.DOMINIO}/trabajos/?page={numero}",
    )


def _segmented_projects_queryset():
    """Los trabajos del portafolio.

    NO se filtra por prefijo de titulo: al cambiar el formato de los titulos el
    16-09-2026 (de "Instalacion split mural - RM (03)" a "Instalación de aire
    acondicionado (01)") este filtro dejo la lista VACIA, porque buscaba
    "Instalacion " sin tilde. Quien decide que es del portafolio es
    `is_segmented_title`, en un solo lugar.
    """
    return (
        Project.objects
        .order_by("-created_at")
        .prefetch_related("images")
    )


def projects_list(request):
    projects_qs = _segmented_projects_queryset()
    segmented_projects = [p for p in projects_qs if is_segmented_title(p.title)]
    paginator = Paginator(segmented_projects, TRABAJOS_POR_PAGINA)
    # page() y no get_page(): get_page() mostraba la ultima pagina para
    # ?page=99 o ?page=0, y la primera para ?page=abc, cada una en su propia
    # URL. Con una canonica por pagina eso son copias sin fin. Una pagina que
    # no existe da 404, igual que en las vistas genericas de Django.
    try:
        page_obj = paginator.page(request.GET.get("page") or 1)
    except InvalidPage:
        raise Http404("Esa página de trabajos no existe")
    meta_title, meta_description, canonical = _seo_de_la_pagina(
        page_obj.number, paginator.num_pages)

    for project in page_obj:
        project.images_list = list(project.images.all())
        project.has_images = len(project.images_list) > 0
        project.cover_image = pick_cover_image(project)
        project.ficha = ficha(project)

    return render(
        request,
        "projects/projects_list.html",
        {
            "projects": page_obj,
            "page_obj": page_obj,
            "meta_title": meta_title,
            "meta_description": meta_description,
            "canonical": canonical,
            "schema_extra": [seo.migas_schema([("Inicio", "/"), ("Trabajos", "/trabajos/")])],
        },
    )


def project_detail(request, project_id):
    projects_qs = _segmented_projects_queryset()
    project = get_object_or_404(projects_qs, id=project_id)

    if not is_segmented_title(project.title):
        raise Http404("Proyecto no disponible")

    project.images_list = list(project.images.all())
    project.has_images = len(project.images_list) > 0
    project.cover_image = pick_cover_image(project)

    datos = ficha(project)
    hermanos = trabajos_de_familia(datos["familia"], excluir_id=project.id, limite=6)
    for h in hermanos:
        h.cover_image = pick_cover_image(h)
        h.ficha = ficha(h)

    servicio = catalogo.servicio(datos["servicio_slug"]) if datos["servicio_slug"] else None

    ruta = f"/trabajos/{project.id}/"
    migas = [("Inicio", "/"), ("Trabajos", "/trabajos/")]
    if servicio:
        migas.append((servicio["nombre"], datos["servicio_url"]))
    migas.append((datos["h1"], ruta))
    return render(
        request,
        "projects/project_detail.html",
        {
            "meta_title": datos["titulo_seo"],
            "meta_description": datos["meta"],
            "canonical": f"{seo.DOMINIO}{ruta}",
            "schema_extra": [seo.migas_schema(migas)],
            "project": project,
            "ficha": datos,
            "servicio": servicio,
            "hermanos": hermanos,
        },
    )
