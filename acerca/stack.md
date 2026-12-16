---
title: "Stack tecnológico del proyecto"
short_title: "Stack tecnológico"
---

El sitio es un **libro estático**: no tiene servidor de aplicaciones ni base de datos en línea. Todo el cómputo ocurre antes de publicar, en un computador o en Google Colab: los cuadernos descargan datos, los transforman y guardan resultados. El sitio publicado muestra esos resultados con las salidas ya guardadas. En este proyecto, **backend** es el pipeline de datos y análisis, y **frontend** es el libro web que se genera a partir de él.

```{mermaid}
flowchart LR
  A["APIs y archivos abiertos<br/>OpenAlex · FAO · Wikipedia · S3"] --> B["datos/crudos/<br/>JSONL.gz tal como llegan"]
  B --> C["Paquete cienciometria<br/>+ cuadernos Python y R"]
  C --> D["datos/procesados/<br/>Parquet + DuckDB"]
  D --> C
  C --> E["salidas/<br/>CSV · GEXF · tablero HTML"]
  C --> F["Cuadernos .ipynb<br/>con salidas guardadas"]
  F --> G["MyST build<br/>GitHub Actions"]
  E --> G
  G --> H["GitHub Pages<br/>sitio estático"]
```

## Lenguajes

| Lenguaje | Para qué se usa |
|---|---|
| **Python 3.12** | El lenguaje principal: ingesta, limpieza, indicadores, redes, texto, aprendizaje automático, tableros y nube (capítulos 1–8 y 10) |
| **R 4.4** | Bibliometría con bibliometrix y openalexR (capítulo 9) |
| **SQL** (dialecto DuckDB) | Consultas sobre las tablas Parquet y sobre el snapshot de OpenAlex en S3 |
| **Markdown / MyST** | Texto del libro, directivas (recuadros, tarjetas, iframes), citas y referencias cruzadas |
| **HTML, CSS, SVG y JavaScript** | Banner animado, diagramas interactivos, flujos animados y estilos del sitio |
| **TOML, YAML y BibTeX** | Entorno (`pixi.toml`), configuración del libro (`myst.yml`), publicación (`.github/workflows/`) y bibliografía (`references.bib`) |
| **Bash** | Tareas de terminal y del flujo de publicación |

## Backend: datos y análisis

**Fuentes de datos.** La fuente central es la API de [OpenAlex](https://openalex.org) (CC0). Se complementa con los informes insignia de la FAO en PDF, el catálogo FAOLEX (CSV, descarga manual), la API de Wikipedia y el snapshot completo de OpenAlex en Amazon S3. Scopus, Dimensions y Overton son opcionales: sus módulos solo se activan si hay una licencia, y lo que descargan se guarda en `datos/privados/`, fuera de git.

**Paquete propio `cienciometria`** (`src/cienciometria/`), común a todos los cuadernos:

| Módulo | Función |
|---|---|
| `__init__.py` | Rutas del proyecto, países del estudio, consulta original y `verificar()` (controles que detienen la ejecución si los datos cambian) |
| `temas.py` | Un flujo de trabajo por tema: consulta, años y carpetas de salida de *seguridad alimentaria* y *desastres* |
| `openalex.py` | Cliente de la API con paginación por cursor, reintentos y caché en bruto (`JSONL.gz`); si el archivo existe, no se vuelve a llamar a la API |
| `fao.py` | Descarga y extracción de texto de los informes de la FAO |
| `graficos.py` | Plantilla Plotly y paleta validada para visión de color atípica; el color sigue al país |
| `colab.py` | Preparación del entorno en Google Colab |

**Bibliotecas de Python**

| Área | Bibliotecas |
|---|---|
| Tablas y almacenamiento | pandas, NumPy, PyArrow (Parquet), DuckDB |
| Estadística | SciPy, statsmodels |
| Redes | networkx, python-igraph, leidenalg (comunidades), exportación a Gephi (GEXF) |
| Texto y aprendizaje automático | scikit-learn (TF-IDF, NMF, regresión logística, validación cruzada), spaCy (`en_core_web_sm`), NLTK |
| Documentos | pypdf (texto de PDF), requests (APIs) |
| Visualización | Plotly, matplotlib, seaborn |

**Bibliotecas de R:** bibliometrix, openalexR, tidyverse (dplyr, ggplot2) e igraph.

**Almacenamiento por capas.** `datos/crudos/` guarda las respuestas tal como llegan, `datos/procesados/` guarda las tablas normalizadas (Parquet y una base DuckDB) y `salidas/` guarda los productos finales (CSV, GEXF, exportaciones para NVivo o ATLAS.ti y el tablero HTML). Cada tema nuevo tiene su propia subcarpeta (por ejemplo, `datos/procesados/desastres/`).

## Frontend: el libro web

| Componente | Tecnología |
|---|---|
| Generador del sitio | [MyST](https://mystmd.org) (`mystmd`, Node.js 22) con el tema `book-theme` |
| Capítulos | Cuadernos Jupyter (`.ipynb`) publicados con sus salidas guardadas, más páginas Markdown |
| Figuras interactivas | Plotly, incrustado en los cuadernos |
| Tablero | HTML autónomo generado con Plotly en el capítulo 8 y publicado en `/tablero/` |
| Banner de portada | Canvas con JavaScript (red de citas animada) |
| Diagramas interactivos | HTML + SVG + JavaScript sin bibliotecas (diagrama de Venn, leyes clásicas, mapa de dependencias, entrenador) |
| Flujos animados | SVG + CSS generados con Python (`flujos/generar.py`); respetan la preferencia de reducir movimiento |
| Estilos | `banner/banner.css` + íconos, unidos por `estilo/construir_css.py` en `estilo/cienciometria.css`, que carga el tema del libro |
| Íconos | Lucide (licencia ISC) como máscaras CSS en el menú, las tarjetas y los títulos de la portada; se animan al pasar el cursor, sin JavaScript |
| Traducción | Botón «English» en la barra superior: abre la página actual traducida por Google Translate (un script corto, `estilo/traducir.js`, ajusta el enlace) |
| Diagramas en el texto | Mermaid (como el de esta página) |

## Entorno y reproducibilidad

| Herramienta | Uso |
|---|---|
| **pixi** (conda-forge) | Un solo entorno con Python, R, Node y todas las bibliotecas, fijado en `pixi.lock` para macOS (arm64) y Linux |
| **Núcleos Jupyter** | `Python (cienciometria)` e `ir` (R), registrados con `pixi run kernel` |
| **jupytext** | Cada cuaderno tiene una fuente `.py` (formato *percent*) en `fuentes/`, fácil de revisar en git; el `.ipynb` se regenera a partir de ella |
| **nbconvert** | Ejecuta los cuadernos de principio a fin antes de publicar |
| **Google Colab** | Cada cuaderno abre en Colab; la primera celda clona el repositorio e instala `requirements-colab.txt` |
| **Claves** | Variables de entorno o `~/.config/`; nunca se escriben en los cuadernos |

## Publicación

El código vive en GitHub (`mromerot/cienciometria`). Cada cambio en la rama `main` activa una acción de **GitHub Actions** que compila el sitio con `myst build --html`, copia el tablero y lo publica en **GitHub Pages**. La acción no ejecuta los cuadernos, porque la ejecución requiere claves de API y descargas pesadas; publica las salidas que ya quedaron guardadas.

**Licencias:** el contenido se publica con CC BY 4.0 y el código con MIT. Los datos de OpenAlex son CC0. FAOLEX (CC BY-NC-SA) y los datos con licencia comercial no se redistribuyen.

## Estructura del repositorio

```
cienciometria/
├── index.md                  portada
├── capitulos/                sección Cienciometría en Seguridad alimentaria e innovación agrícola
├── desastres/                sección Cienciometría en Desastres
├── prospectiva/              sección 5. Prospectiva científica computacional en Desastres
├── acerca/                   sección Acerca de este sitio (stack; entorno, claves y Git)
├── fuentes/                  fuentes jupytext (.py / .R) de los cuadernos
│   └── desastres/
├── src/cienciometria/        paquete Python común
├── datos/
│   ├── crudos/               respuestas de las APIs (caché común; prefijo por tema)
│   ├── procesados/           Parquet + DuckDB (seguridad alimentaria)
│   │   └── desastres/
│   └── privados/             datos con licencia, fuera de git
├── salidas/                  productos finales (seguridad alimentaria)
│   └── desastres/
├── banner/ · diagramas/ · flujos/   piezas HTML del frontend
├── myst.yml                  configuración y menú del libro
├── pixi.toml · pixi.lock     entorno reproducible
└── .github/workflows/        publicación en GitHub Pages
```
