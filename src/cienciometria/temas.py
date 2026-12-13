"""Configuración por flujo de trabajo temático.

El libro aplica el mismo flujo (pipeline → indicadores → …) a varios temas. Cada tema
tiene su consulta y sus propias carpetas de tablas procesadas y salidas, para que un
tema no sobrescriba los archivos de otro. La caché en bruto (datos/crudos/) es común:
el nombre de cada archivo lleva un hash de la consulta y un prefijo por tema.

El tema «agro» es el original y conserva sus rutas históricas (datos/procesados/ y
salidas/) para no romper los cuadernos ni las URL ya publicadas.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import ANIOS, CONSULTA, PROCESADOS, SALIDAS
from .consultas import desastres_openalex, desastres_scopus


@dataclass(frozen=True)
class Tema:
    clave: str            # prefijo de la caché en bruto ("" = sin prefijo, tema original)
    nombre: str           # nombre legible, para textos y gráficos
    consulta: str         # búsqueda de OpenAlex en título y resumen
    consulta_scopus: str  # la misma consulta en Scopus, expresión completa sin país ni años
    procesados: Path
    salidas: Path
    anios: tuple[int, int] = ANIOS
    campo: str = "title_and_abstract.search"  # «.search.exact» admite comodines, sin stemming
    por_anio: bool = False  # descargar país × año: las consultas largas pasan el límite de 5 s de OpenAlex

    def filtro(self, iso: str, anio: int | None = None, desde: str | None = None, hasta: str | None = None) -> str:
        """Filtro de OpenAlex para un país; por año o por rango de fechas (AAAA-MM-DD)."""
        if desde:
            tiempo = f"from_publication_date:{desde},to_publication_date:{hasta}"
        else:
            tiempo = f"publication_year:{anio if anio else f'{self.anios[0]}-{self.anios[1]}'}"
        return f"{self.campo}:{self.consulta},authorships.countries:{iso},{tiempo},type:article"

    @property
    def fuente(self) -> str:
        return f"Fuente: OpenAlex (CC0), artículos {self.anios[0]}–{self.anios[1]} sobre {self.nombre}."

    def cache(self, nombre: str) -> str:
        """Prefijo de los archivos en datos/crudos/ para este tema."""
        return f"{self.clave}_{nombre}" if self.clave else nombre


TEMAS = {
    "agro": Tema(
        clave="",
        nombre="seguridad alimentaria, sistemas alimentarios e innovación agrícola",
        consulta=CONSULTA,
        consulta_scopus='TITLE-ABS-KEY("food security" OR "food systems" OR "agricultural innovation")',
        procesados=PROCESADOS,
        salidas=SALIDAS,
    ),
    "desastres": Tema(
        clave="desastres",
        nombre="amenazas naturales y gestión del riesgo de desastres",
        consulta=desastres_openalex(),
        consulta_scopus=desastres_scopus(),
        procesados=PROCESADOS / "desastres",
        salidas=SALIDAS / "desastres",
        campo="title_and_abstract.search.exact",
        por_anio=True,
    ),
}


def tema(clave: str) -> Tema:
    t = TEMAS[clave]
    t.procesados.mkdir(parents=True, exist_ok=True)
    t.salidas.mkdir(parents=True, exist_ok=True)
    return t
