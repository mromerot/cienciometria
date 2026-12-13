"""Cliente mínimo de la API de OpenAlex con caché en bruto (JSONL.gz).

Principios:
- Cada consulta se guarda tal cual llega (datos en bruto) antes de transformarla.
- Si el archivo de caché existe, no se vuelve a pedir nada a la API: el libro se
  puede reconstruir sin conexión y sin gastar la cuota diaria (USD 1/día con clave).
- La clave se lee de la variable OPENALEX_API_KEY o de ~/.config/openalex/api_key;
  nunca se escribe en los cuadernos.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Iterable, Iterator

import pandas as pd
import requests

from . import CRUDOS

BASE = "https://api.openalex.org"


def _clave() -> str | None:
    if os.environ.get("OPENALEX_API_KEY"):
        return os.environ["OPENALEX_API_KEY"].strip()
    p = Path.home() / ".config" / "openalex" / "api_key"
    return p.read_text().strip() if p.exists() else None


def _get(url: str, params: dict, intentos: int = 8) -> dict:
    """GET con reintentos. Si la búsqueda pasa el límite de 5 s, OpenAlex responde 200 con
    `meta.timed_out = true` y resultados incompletos: se repite la misma petición."""
    params = dict(params)
    if (k := _clave()):
        params["api_key"] = k
    for i in range(intentos):
        r = requests.get(url, params=params, timeout=60,
                         headers={"User-Agent": "libro-cienciometria/0.1"})
        if r.status_code == 200:
            d = r.json()
            if not (d.get("meta") or {}).get("timed_out"):
                return d
            time.sleep(min(2 ** i, 30))
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(min(2 ** i, 30))
            continue
        r.raise_for_status()
    raise RuntimeError(f"OpenAlex no respondió completo tras {intentos} intentos: {url}")


def _ruta_cache(nombre: str, entidad: str, params: dict) -> Path:
    h = hashlib.sha1(json.dumps([entidad, params], sort_keys=True).encode()).hexdigest()[:10]
    return CRUDOS / f"{nombre}__{h}.jsonl.gz"


def descargar(entidad: str, nombre: str, filtro: str, select: Iterable[str] | None = None,
              search: str | None = None, maximo: int | None = None) -> list[dict]:
    """Descarga todos los registros de una consulta con paginación por cursor y caché.

    entidad: works, authors, sources, institutions, topics…
    nombre: prefijo legible del archivo de caché en datos/crudos/.
    """
    params = {"filter": filtro, "per_page": 200}
    if select:
        params["select"] = ",".join(select)
    if search:
        params["search"] = search
    ruta = _ruta_cache(nombre, entidad, {**params, "maximo": maximo})
    if ruta.exists():
        with gzip.open(ruta, "rt", encoding="utf-8") as f:
            return [json.loads(l) for l in f]

    registros, cursor = [], "*"
    while cursor:
        d = _get(f"{BASE}/{entidad}", {**params, "cursor": cursor})
        registros.extend(d["results"])
        cursor = d["meta"].get("next_cursor")
        if maximo and len(registros) >= maximo:
            registros = registros[:maximo]
            break
        if not d["results"]:
            break
    with gzip.open(ruta, "wt", encoding="utf-8") as f:
        for r in registros:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return registros


def agrupar(entidad: str, nombre: str, filtro: str, group_by: str) -> pd.DataFrame:
    """Conteos agregados (group_by) con caché: muy barato, una sola llamada."""
    params = {"filter": filtro, "group_by": group_by}
    ruta = _ruta_cache(nombre, entidad, params).with_suffix("").with_suffix(".json")
    if ruta.exists():
        d = json.loads(ruta.read_text())
    else:
        d = _get(f"{BASE}/{entidad}", params)
        ruta.write_text(json.dumps(d, ensure_ascii=False))
    return pd.DataFrame(d["group_by"])[["key", "key_display_name", "count"]]


def en_lotes(ids: list[str], n: int = 50) -> Iterator[list[str]]:
    for i in range(0, len(ids), n):
        yield ids[i:i + n]


def id_corto(url_o_id: str | None) -> str | None:
    return url_o_id.rsplit("/", 1)[-1] if url_o_id else None


def resumen(indice_invertido: dict | None) -> str:
    """Reconstruye el resumen a partir del índice invertido de OpenAlex."""
    if not indice_invertido:
        return ""
    pos = {}
    for palabra, posiciones in indice_invertido.items():
        for p in posiciones:
            pos[p] = palabra
    return " ".join(pos[i] for i in sorted(pos))
