"""Navidad 2026 en el sitio: cuando se ve y cuando no.

La decide el SERVIDOR, por fecha y en hora de Chile, para que la franja de
saludo, la guirnalda y el gorro vengan en el HTML desde el primer pintado: sin
corrimiento de layout y funcionando aunque no haya JavaScript. Fuera de la
ventana el HTML sale exactamente como siempre, sin tocar ningun archivo.

static/js/navidad.js tiene la MISMA ventana (solo para la nieve que cae);
core/tests_navidad.py revisa que las dos coincidan.
"""
from datetime import datetime
from zoneinfo import ZoneInfo

from django.utils import timezone

ZONA = ZoneInfo("America/Santiago")

# Del 16-11-2026 00:00:00 al 26-12-2026 23:59:59, hora de Chile. El fin es
# exclusivo: a las 00:00:00 del 27-12 ya no se ve.
INICIO = datetime(2026, 11, 16, 0, 0, 0, tzinfo=ZONA)
FIN = datetime(2026, 12, 27, 0, 0, 0, tzinfo=ZONA)


def ahora():
    # Aparte para que las pruebas puedan mover el reloj sin tocar timezone.now.
    return timezone.now()


def activa(cuando=None):
    cuando = cuando or ahora()
    return INICIO <= cuando < FIN
