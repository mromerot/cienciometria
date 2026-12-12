# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Capítulo 10. Escalar: el snapshot completo de OpenAlex con DuckDB y la nube"
# short_title: "10. Big data y nube"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/capitulos/10-big-data-nube.ipynb)
#
# :::{admonition} Qué entrena este capítulo
# :class: tip
# - **Analista 2 (STI Data Analytics, Big Data and AI Specialist):** *applying big data methods*; *Familiarity with cloud computing environments (AWS, GCP or Azure) for scalable data processing*; *SQL and/or NoSQL databases for managing large datasets*; *provide analytical infrastructure supporting STI monitoring*.
# :::
#
# La API sirve para miles de registros. Para millones (todo lo que publica la región, todo lo que se cita en un campo) se usa el **snapshot** de OpenAlex: una copia completa de la base, pública y gratuita, en Amazon S3 (`s3://openalex`), en formato **Parquet**.
#
# **Qué vas a practicar.**
# 1. Leer el **manifiesto** del snapshot y dimensionar el problema antes de procesar.
# 2. Consultar Parquet remoto con **DuckDB** sin descargar todo: **proyección de columnas** y **filtros empujados** (*predicate pushdown*).
# 3. Trabajar con columnas anidadas (listas de estructuras) en SQL.
# 4. Estimar costo y tiempo de procesar toda la base en la nube.
# 5. Guardar resultados en **Parquet particionado**, el patrón de un *data lake*.
#
# **El flujo del capítulo.** Los puntos recorren el camino de los datos; cada caja indica la sección (§) donde se trabaja.
#
# :::{iframe} https://mromerot.github.io/cienciometria/flujo-10-big-data-nube.html
# :class: flujo flujo-310
# :title: Flujo de trabajo animado del capítulo 10
# :width: 100%
# :::

# %% tags=["colab"]
# Para ejecutar en Google Colab: clona el libro con sus datos e instala las dependencias.
# Fuera de Colab esta celda no hace nada.
import os, subprocess, sys
if "google.colab" in sys.modules:
    if not os.path.isdir("/content/cienciometria"):
        subprocess.run(["git", "clone", "-q", "--depth", "1",
                        "https://github.com/mromerot/cienciometria", "/content/cienciometria"], check=True)
    sys.path.insert(0, "/content/cienciometria/src")
    os.chdir("/content/cienciometria/capitulos")
    from cienciometria.colab import preparar
    preparar()

# %%
import time
import duckdb
import pandas as pd
import plotly.express as px
import requests
from cienciometria import PAISES, PROCESADOS, SALIDAS, verificar
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota

con = duckdb.connect()
con.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-east-1';")  # bucket público: no requiere credenciales
S3 = "s3://openalex/data/parquet"

# %% [markdown]
# ## 1. Dimensionar con el manifiesto
#
# Cada entidad tiene un `manifest.json` con el número de registros y el tamaño de cada archivo. Leerlo cuesta unos KB y evita sorpresas.

# %%
def manifiesto(entidad):
    return requests.get(f"https://openalex.s3.amazonaws.com/data/parquet/{entidad}/manifest.json", timeout=60).json()

tam = []
for e in ["works", "authors", "sources", "institutions", "funders", "topics"]:
    m = manifiesto(e)
    tam.append({"entidad": e, "fecha": m["date"], "registros": m["record_count"], "GB": round(m["content_length"] / 1e9, 2),
                "archivos": len(m["files"])})
tam = pd.DataFrame(tam).set_index("entidad")
tam

# %% [markdown]
# ## 2. Una entidad completa por HTTP: instituciones
#
# La tabla de instituciones ocupa menos de 100 MB: DuckDB la consulta entera desde S3. El *glob* `*/*.parquet` recorre todas las particiones. Solo se transfieren las columnas que la consulta usa.

# %%
t = time.time()
inst = con.sql(f"""
    SELECT country_code, type, COUNT(*) AS instituciones, SUM(works_count) AS obras, SUM(cited_by_count) AS citas
    FROM (SELECT DISTINCT ON (id) id, country_code, type, works_count, cited_by_count
          FROM read_parquet('{S3}/institutions/*/*.parquet'))
    WHERE country_code IN ({",".join(f"'{p}'" for p in PAISES)})
    GROUP BY ALL
""").df()
print(f"Consulta sobre {tam.loc['institutions', 'registros']:,} instituciones en {time.time() - t:.1f} s")
inst["país"] = inst.country_code.map(PAISES)
ecosistema = inst.pivot_table(index="país", columns="type", values="instituciones", fill_value=0)
ecosistema[ecosistema.sum().sort_values(ascending=False).index[:7]]

# %% [markdown]
# **Ecosistema de investigación por tipo de institución**: qué parte de la producción total del país (todas las áreas) viene de universidades, gobierno, empresas u ONG. Es un insumo directo para un perfil nacional de CTI.

# %%
peso = inst.pivot_table(index="país", columns="type", values="obras", aggfunc="sum", fill_value=0)
peso = peso.div(peso.sum(axis=1), axis=0).mul(100).round(1)
peso[["education", "government", "healthcare", "facility", "nonprofit", "company"]].sort_values("education")

# %% [markdown]
# ## 3. Obras: una muestra de particiones con proyección y filtros
#
# `works` tiene cientos de millones de registros y cientos de GB. Para aprender el patrón se toma una **muestra aleatoria de particiones** (con semilla fija) y se pide solo lo necesario. Las columnas anidadas se recorren con funciones de listas: `list_transform` extrae los países de cada autoría, `flatten` y `list_distinct` los dejan únicos por obra, y `UNNEST` los pasa a filas.
#
# :::{warning}
# En el snapshot, la columna `institutions` de primer nivel viene vacía: los países están dentro de `authorships[].countries`. Este tipo de diferencia entre la API y el snapshot se descubre explorando el esquema (`DESCRIBE`) antes de escribir la consulta.
# :::

# %%
m = manifiesto("works")
archivos = pd.DataFrame([{"url": f["url"], "registros": f["meta"]["record_count"], "MB": f["meta"]["content_length"] / 1e6}
                         for f in m["files"]])
muestra = archivos[archivos.registros.between(20_000, 60_000)].sample(6, random_state=11)
lista = ",".join(f"'{u}'" for u in muestra.url)
print(f"Particiones elegidas: {len(muestra)} | {muestra.registros.sum():,} obras | {muestra.MB.sum():.0f} MB en S3")

t = time.time()
latam = con.sql(f"""
    WITH base AS (
        SELECT id, publication_year AS anio, type,
               list_distinct(flatten(list_transform(authorships, lambda a: a.countries))) AS paises,
               primary_topic.field.display_name AS campo, fwci
        FROM read_parquet([{lista}])
        WHERE publication_year BETWEEN 2015 AND 2024 AND type = 'article')
    SELECT p.pais, campo, COUNT(*) AS obras, MEDIAN(fwci) AS fwci_mediano
    FROM base, UNNEST(paises) AS p(pais)
    WHERE p.pais IN ({",".join(f"'{x}'" for x in PAISES)})
    GROUP BY ALL
""").df()
print(f"Tiempo: {time.time() - t:.1f} s")
verificar(len(latam) > 0, "la muestra contiene artículos de los países del estudio")
latam["país"] = latam.pais.map(PAISES)
latam.pivot_table(index="campo", columns="país", values="obras", fill_value=0).sort_values("Brasil", ascending=False).head(10)

# %% [markdown]
# :::{note}
# Las particiones de `works` se organizan por **fecha de actualización**, no por año ni por país: una muestra de particiones no es una muestra aleatoria de obras. Para estimaciones representativas se procesa todo o se muestrea por identificador. Saber cómo está particionada la fuente es parte del diseño del *pipeline*.
# :::
#
# ## 4. ¿Cuánto costaría procesarlo todo?
#
# Con el tiempo y el volumen de la muestra se extrapola. En la nube se paga por **datos escaneados** (Athena, BigQuery) o por **horas de cómputo** (una máquina virtual con DuckDB). Las tarifas cambian: están como parámetros para actualizarlas.

# %%
PRECIO_TB_ESCANEADO_USD = 5.0   # tarifa de lista de Amazon Athena / BigQuery bajo demanda por TB; verifícala
FRACCION_COLUMNAS = 0.15        # proporción del volumen que leen las columnas usadas (estimada; Parquet es columnar)
gb_total = tam.loc["works", "GB"]
seg_por_mb = (time.time() - t) / muestra.MB.sum()
estimacion = pd.Series({
    "GB totales de works": gb_total,
    "GB leídos con proyección (aprox.)": round(gb_total * FRACCION_COLUMNAS, 1),
    "Costo de consulta por escaneo (USD)": round(gb_total * FRACCION_COLUMNAS / 1000 * PRECIO_TB_ESCANEADO_USD, 2),
    "Horas con DuckDB local a la velocidad de esta muestra": round(seg_por_mb * gb_total * 1000 / 3600, 1),
})
estimacion.to_frame("valor")

# %% [markdown]
# Lecturas prácticas: (1) con proyección de columnas, consultar toda la base cuesta pocos dólares en un servicio por escaneo; (2) en una máquina virtual **en la misma región que los datos** (`us-east-1`) la transferencia es mucho más rápida que desde un portátil; (3) para tableros que se consultan a diario conviene **materializar** una tabla pequeña con lo necesario.
#
# ## 5. Materializar resultados en un *data lake* local
#
# Los resultados se guardan en Parquet **particionado por país**: las herramientas posteriores (Power BI, Tableau, Spark, DuckDB) leen solo la partición que necesitan.

# %%
destino = PROCESADOS / "lake_muestra_obras"
con.register("latam_df", latam)
con.execute(f"COPY (SELECT * FROM latam_df) TO '{destino}' (FORMAT parquet, PARTITION_BY (pais), OVERWRITE_OR_IGNORE)")
print(sorted(p.name for p in destino.iterdir()))
con.sql(f"SELECT pais, SUM(obras) AS obras FROM read_parquet('{destino}/*/*.parquet', hive_partitioning=true) GROUP BY 1 ORDER BY 2 DESC").df()

# %% [markdown]
# :::{admonition} Del portátil a la nube: arquitectura de referencia
# :class: note
# | Capa | Opción local (este libro) | AWS | GCP | Azure |
# |---|---|---|---|---|
# | Almacenamiento | carpeta `datos/` | S3 | Cloud Storage | Blob Storage |
# | Consulta SQL | DuckDB | Athena | BigQuery | Synapse serverless |
# | Procesamiento | pandas / DuckDB | EMR (Spark) / Glue | Dataproc | Databricks |
# | Orquestación | `pixi run` | Step Functions / MWAA | Cloud Composer | Data Factory |
# | Tableros | HTML / Plotly | QuickSight | Looker Studio | Power BI |
#
# El código SQL de este capítulo corre casi igual en Athena o BigQuery apuntando al mismo Parquet: la portabilidad es la razón para preferir formatos abiertos.
# :::
#
# ## Ejercicios
#
# 1. **Toda la región.** Recorre todas las particiones de `works` en lotes (por ejemplo, 50 archivos por lote), acumula los conteos por país y campo y guarda cada lote en Parquet. Mide el tiempo real y compáralo con la estimación.
# 2. **Fuentes.** Con `sources`, calcula cuántas revistas de cada país del estudio están indexadas, qué parte es de acceso abierto diamante y su producción total.
# 3. **NoSQL.** Carga una partición de `works` en formato JSON Lines (`s3://openalex/data/jsonl/`) en MongoDB o en una tabla JSON de DuckDB y compara la consulta de la sección 3 con la versión Parquet.
# 4. **Athena.** Si tienes cuenta de AWS, crea una tabla externa sobre `s3://openalex/data/parquet/institutions/` y ejecuta la consulta de la sección 2. Anota los datos escaneados que reporta la consola.
