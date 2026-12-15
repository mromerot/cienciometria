"""Clientes mínimos de fuentes abiertas (Crossref, OpenAIRE, ROR, OpenCitations) con caché en bruto.

Mismos principios que `openalex.py`:
- Cada respuesta se guarda tal cual llega en `datos/crudos/` (JSON comprimido) antes de transformarla.
- Si el archivo de caché existe, no se vuelve a llamar a la API: el libro se reconstruye sin conexión.
- Sin credenciales: las cuatro APIs son abiertas. El User-Agent identifica el proyecto, no a una persona.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import time
from pathlib import Path
from typing import Iterable

import requests

from . import CRUDOS

USER_AGENT = "libro-cienciometria/0.1 (+https://github.com/mromerot/cienciometria)"

CROSSREF = "https://api.crossref.org"
OPENAIRE = "https://api.openaire.eu/graph/v2"
ROR = "https://api.ror.org/v2"
OPENCITATIONS = "https://api.opencitations.net/index/v2"


def _ruta(nombre: str, url: str, params: dict | None) -> Path:
    h = hashlib.sha1(json.dumps([url, params or {}], sort_keys=True).encode()).hexdigest()[:10]
    return CRUDOS / "abiertas" / f"{nombre}__{h}.json.gz"


def obtener(nombre: str, url: str, params: dict | None = None, intentos: int = 6,
            pausa: float = 0.2) -> dict | list | None:
    """GET con caché y reintentos. Devuelve None si la API responde 404 (también se guarda en caché)."""
    ruta = _ruta(nombre, url, params)
    if ruta.exists():
        with gzip.open(ruta, "rt", encoding="utf-8") as f:
            return json.load(f)
    datos = None
    for i in range(intentos):
        try:
            r = requests.get(url, params=params, timeout=120, headers={"User-Agent": USER_AGENT})
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError):
            # respuestas grandes (p. ej. miles de citas en OpenCitations) a veces llegan cortadas
            time.sleep(min(2 ** i, 30))
            continue
        if r.status_code == 200:
            datos = r.json()
            break
        if r.status_code == 404:
            break
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(min(2 ** i, 30))
            continue
        r.raise_for_status()
    else:
        raise RuntimeError(f"Sin respuesta tras {intentos} intentos: {url}")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(ruta, "wt", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False)
    time.sleep(pausa)
    return datos


def doi_normalizado(doi: str | None) -> str | None:
    """'https://doi.org/10.1/ABC' → '10.1/abc' (los DOI no distinguen mayúsculas)."""
    if not isinstance(doi, str) or not doi.strip():  # None, NaN de pandas o cadena vacía
        return None
    d = doi.strip().lower()
    for prefijo in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "doi:"):
        if d.startswith(prefijo):
            d = d[len(prefijo):]
    return d or None


# --- Crossref ---------------------------------------------------------------

def crossref_obra(doi: str) -> dict | None:
    """Metadatos Crossref de un DOI (campo `message`)."""
    d = obtener("crossref_obra", f"{CROSSREF}/works/{doi_normalizado(doi)}")
    return d["message"] if d else None


def crossref_buscar(filtro: str, consulta: str | None = None, filas: int = 100) -> list[dict]:
    """Una página de resultados de /works (para ejemplos; Crossref no está pensado para corpus grandes)."""
    params = {"filter": filtro, "rows": filas}
    if consulta:
        params["query.bibliographic"] = consulta
    d = obtener("crossref_buscar", f"{CROSSREF}/works", params)
    return d["message"]["items"] if d else []


# --- OpenAIRE Graph ---------------------------------------------------------

def openaire_obra(doi: str) -> dict | None:
    """Producto de investigación de OpenAIRE por DOI (primer resultado o None)."""
    d = obtener("openaire_obra", f"{OPENAIRE}/researchProducts", {"pid": doi_normalizado(doi), "pageSize": 1})
    resultados = (d or {}).get("results") or []
    return resultados[0] if resultados else None


# Nota (2026-12-14): el endpoint de relaciones `/graph/v1/researchProducts/links`, que usa el cuaderno
# de VU Amsterdam (ubvu/open-bibliometrics-codebooks), responde 405 (v1) y 404 (v2). Por eso no hay
# cliente de enlaces: las relaciones obra–dato–software se describen en el Módulo 1 sin ejecutarlas.


# --- ROR --------------------------------------------------------------------

def ror_afiliacion(texto: str) -> list[dict]:
    """Candidatos ROR para un texto libre de afiliación (endpoint de emparejamiento).

    Cada candidato trae `score`, `chosen` (True si ROR lo da por seguro) y `organization`.
    """
    d = obtener("ror_afiliacion", f"{ROR}/organizations", {"affiliation": texto})
    return (d or {}).get("items") or []


def ror_organizacion(ror_id: str) -> dict | None:
    return obtener("ror_org", f"{ROR}/organizations/{ror_id.rsplit('/', 1)[-1]}")


# --- OpenCitations ----------------------------------------------------------

def opencitations(doi: str, sentido: str = "citations") -> list[dict]:
    """Citas entrantes (`citations`) o salientes (`references`) de un DOI en el índice OpenCitations."""
    if sentido not in ("citations", "references"):
        raise ValueError("sentido debe ser 'citations' o 'references'")
    d = obtener(f"opencitations_{sentido}", f"{OPENCITATIONS}/{sentido}/doi:{doi_normalizado(doi)}")
    return d or []


def en_lote(funcion, valores: Iterable[str]) -> dict[str, object]:
    """Aplica un cliente a muchos valores; cada llamada usa su propia caché."""
    return {v: funcion(v) for v in valores}
