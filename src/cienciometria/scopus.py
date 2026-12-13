"""Cliente mínimo de la API Scopus Search (Elsevier), con caché en datos/privados/.

- La clave se lee de la variable SCOPUS_API_KEY o de ~/.config/scopus/api_key; nunca va en
  los cuadernos. Sin clave, `hay_clave()` devuelve False y los cuadernos omiten las celdas.
- Los términos de Elsevier prohíben redistribuir los registros: se guardan en
  datos/privados/scopus/ (fuera de git). Lo publicable son conteos y comparaciones agregadas.
- Las consultas largas (más de ~4.000 caracteres) no caben en la URL de un GET (error 413):
  se envían por POST, con la consulta en el cuerpo del formulario.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import time
from pathlib import Path

import requests

from . import PRIVADOS

URL = "https://api.elsevier.com/content/search/scopus"
CACHE = PRIVADOS / "scopus"


def _clave() -> str | None:
    if os.environ.get("SCOPUS_API_KEY"):
        return os.environ["SCOPUS_API_KEY"].strip()
    p = Path.home() / ".config" / "scopus" / "api_key"
    return p.read_text().strip() if p.exists() else None


def hay_clave() -> bool:
    return _clave() is not None


def _post(datos: dict, intentos: int = 6) -> dict:
    cab = {"X-ELS-APIKey": _clave(), "Accept": "application/json"}
    for i in range(intentos):
        r = requests.post(URL, data=datos, headers=cab, timeout=90)
        if r.status_code == 200:
            return r.json()["search-results"]
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(min(2 ** i, 60))
            continue
        raise RuntimeError(f"Scopus respondió {r.status_code}: {r.text[:300]}")
    raise RuntimeError(f"Scopus no respondió tras {intentos} intentos")


def _ruta(nombre: str, consulta: str, ext: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha1(consulta.encode()).hexdigest()[:10]
    return CACHE / f"{nombre}__{h}.{ext}"


def contar(consulta: str, nombre: str = "conteo") -> int:
    """Número total de resultados (una sola petición, con caché)."""
    ruta = _ruta(nombre, consulta, "json")
    if ruta.exists():
        return json.loads(ruta.read_text())["total"]
    d = _post({"query": consulta, "count": 1, "field": "eid"})
    total = int(d["opensearch:totalResults"])
    ruta.write_text(json.dumps({"total": total}))
    return total


def descargar(consulta: str, nombre: str, maximo: int = 5000) -> list[dict]:
    """Registros de una consulta (vista STANDARD), paginando con cursor y guardando en bruto.

    Sin suscripción institucional, Scopus entrega como máximo 25 registros por página y
    5.000 por consulta: si hay más, conviene partir la consulta (por año, por ejemplo).
    """
    ruta = _ruta(nombre, consulta, "jsonl.gz")
    if ruta.exists():
        with gzip.open(ruta, "rt", encoding="utf-8") as f:
            return [json.loads(l) for l in f]
    registros = []
    try:  # paginación con cursor; si la clave no la permite, se pagina con «start»
        cursor = "*"
        while cursor and len(registros) < maximo:
            d = _post({"query": consulta, "count": 25, "cursor": cursor})
            nuevos = [e for e in d.get("entry", []) if "error" not in e]
            if not nuevos:
                break
            registros += nuevos
            siguiente = (d.get("cursor") or {}).get("@next")
            cursor = siguiente if siguiente and siguiente != cursor else None
    except RuntimeError:
        if registros:
            raise
        inicio = 0
        while inicio < maximo:
            d = _post({"query": consulta, "count": 25, "start": inicio})
            nuevos = [e for e in d.get("entry", []) if "error" not in e]
            if not nuevos:
                break
            registros += nuevos
            inicio += len(nuevos)
            if inicio >= int(d["opensearch:totalResults"]):
                break
    with gzip.open(ruta, "wt", encoding="utf-8") as f:
        for r in registros[:maximo]:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return registros[:maximo]
