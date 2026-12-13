---
title: "Entorno, claves y Git"
short_title: "Entorno, claves y Git"
---

## Entorno reproducible con pixi

El archivo `pixi.toml` fija Python 3.12, R 4.4 y todas las bibliotecas (pandas, scikit-learn, spaCy con `en_core_web_sm`, networkx, igraph, leidenalg, DuckDB, Plotly, pypdf, bibliometrix, openalexR, tidyverse, mystmd). El entorno se instala fuera de la carpeta del proyecto (`detached-environments = true` en `.pixi/config.toml`) para no llenar `Documents` con miles de archivos.

```bash
pixi install       # crea el entorno (una vez)
pixi run kernel    # registra los kernels de Jupyter: Python (cienciometria) y R (cienciometria)
pixi run lab       # JupyterLab
pixi run start     # libro MyST en vivo, ejecutando los cuadernos
pixi run build     # HTML estático en _build/html
```

La variable `PYTHONPATH` apunta a `src/`, donde vive el paquete `cienciometria`: rutas, países del estudio, cliente de OpenAlex con caché (`openalex.py`) y estilo de gráficos (`graficos.py`).

## Claves y licencias

| Servicio | Variable o archivo | Obligatoria | Nota |
|---|---|---|---|
| OpenAlex | `OPENALEX_API_KEY` o `~/.config/openalex/api_key` | sí, para descargar | gratuita; cuota diaria en USD. Con la caché llena no se usa |
| Scopus (Elsevier) | `SCOPUS_API_KEY` | no | activa la celda opcional del cap. 1; datos a `datos/privados/` |
| Dimensions Metrics | `DIMENSIONS_REGISTRADO=1` | no | solo si tu organización está registrada |
| Overton | `OVERTON_API_KEY` | no | plantilla en el cap. 5 |

Las claves **nunca** se escriben en los cuadernos. Los datos con licencia restrictiva se guardan en `datos/privados/`, que está en `.gitignore`.

## Datos

```
datos/
├── crudos/        respuestas de las APIs tal como llegaron (JSONL.gz), PDF de la FAO (no se versionan) y su texto
├── procesados/    tablas Parquet y base DuckDB derivadas (se regeneran con el cap. 1)
└── privados/      datos con licencia (Scopus, Dimensions): fuera de git
salidas/           CSV, GEXF, tablero HTML y exportaciones para NVivo/ATLAS.ti
```

El orden de ejecución importa: **1 → 2 → 3 → 4 → 5 → 6 → 7 → 8**. Los capítulos 9 y 10 son independientes.

Cada flujo temático nuevo guarda sus tablas y salidas en una subcarpeta propia (`datos/procesados/desastres/`, `salidas/desastres/`), definida en `src/cienciometria/temas.py`. La caché en bruto es común y cada tema usa su propio prefijo (`desastres_corpus_CO__….jsonl.gz`). En la sección de desastres el orden es **1 → 2**.

## Git y trabajo colaborativo

Prácticas que el analista 2 usa a diario (*version control (Git/GitHub) and collaborative coding practices*) y que este repositorio aplica:

1. **Ramas por tarea** (`git switch -c cap05-wikipedia`) y *pull requests* con revisión antes de fusionar a `main`.
2. **Commits pequeños** con mensajes que dicen qué cambia y por qué.
3. **Cuadernos limpios en el diff**: con `jupytext` se puede emparejar cada `.ipynb` con un `.py` legible (`jupytext --set-formats ipynb,py:percent`), y revisar el `.py` en el *pull request*.
4. **Datos fuera del repositorio** cuando son pesados o con licencia; el código los regenera.
5. **Integración continua**: una acción de GitHub que ejecute `pixi run build` con `--execute` detecta cuadernos rotos antes de publicar.
