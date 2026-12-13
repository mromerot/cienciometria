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


@dataclass(frozen=True)
class Tema:
    clave: str            # prefijo de la caché en bruto ("" = sin prefijo, tema original)
    nombre: str           # nombre legible, para textos y gráficos
    consulta: str         # búsqueda de OpenAlex en título y resumen (frases unidas con |)
    consulta_scopus: str  # la misma consulta en sintaxis TITLE-ABS-KEY de Scopus
    procesados: Path
    salidas: Path
    anios: tuple[int, int] = ANIOS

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
        consulta_scopus='"food security" OR "food systems" OR "agricultural innovation"',
        procesados=PROCESADOS,
        salidas=SALIDAS,
    ),
    "desastres": Tema(
        clave="desastres",
        nombre="riesgo de desastres, amenazas naturales y gestión de desastres",
        consulta='"disaster risk"|"natural hazards"|"disaster management"',
        consulta_scopus='"disaster risk" OR "natural hazards" OR "disaster management"',
        procesados=PROCESADOS / "desastres",
        salidas=SALIDAS / "desastres",
    ),
}


def tema(clave: str) -> Tema:
    t = TEMAS[clave]
    t.procesados.mkdir(parents=True, exist_ok=True)
    t.salidas.mkdir(parents=True, exist_ok=True)
    return t
