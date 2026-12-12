"""Utilidades del libro «Infometría, cienciometría y bibliometría para CTI agroalimentaria»."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CRUDOS = RAIZ / "datos" / "crudos"
PROCESADOS = RAIZ / "datos" / "procesados"
PRIVADOS = RAIZ / "datos" / "privados"  # datos con licencia restrictiva (Scopus, Dimensions): fuera de git
SALIDAS = RAIZ / "salidas"
for _d in (CRUDOS, PROCESADOS, PRIVADOS, SALIDAS):
    _d.mkdir(parents=True, exist_ok=True)

# Países del perfil comparativo (ISO-2) y su nombre en español
PAISES = {"CO": "Colombia", "BR": "Brasil", "MX": "México", "AR": "Argentina", "CL": "Chile", "PE": "Perú"}

# Consulta temática común a todo el libro
CONSULTA = '"food security"|"food systems"|"agricultural innovation"'
ANIOS = (2015, 2024)


def verificar(condicion: bool, mensaje: str) -> None:
    """Falla con un mensaje claro si una comprobación de datos no se cumple (MyST --strict la detecta)."""
    if not condicion:
        raise AssertionError(f"Verificación fallida: {mensaje}")
    print(f"✔ {mensaje}")
