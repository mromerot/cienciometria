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
# La API sirve para miles de registros. Para millones (todo lo que publica la región, todo lo que se cita en un campo) se usa el **snapshot** de OpenAlex: una copia completa de la base, pública y gratuita, en Amazon S3 (`s3://openalex`), en formato **Parquet**.
#
# Este capítulo es independiente de los demás: no parte de los Parquet locales de `datos/procesados/` que deja el capítulo 1, sino que consulta directamente el snapshot remoto en S3. Solo al final (§5) se guarda, por primera vez aquí, un resultado propio —ya reducido— en un data lake local.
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
#
# :::{note} Teoría y contexto
# Las fuentes de datos científicos, incluido el *snapshot* completo de OpenAlex, se comparan en el [Módulo 1](../modulos/01-fuentes.ipynb).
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
import time  # módulo para medir cuánto tardan las consultas (time.time())
import duckdb  # motor de base de datos SQL que puede leer archivos Parquet remotos (S3) sin descargarlos antes
import pandas as pd  # librería de tablas de datos (DataFrames); se usa con el alias pd
import plotly.express as px  # librería de gráficos interactivos, disponible por si se necesita graficar
import requests  # para llamar directamente por HTTP y leer el manifiesto del snapshot
from cienciometria import PAISES, PROCESADOS, SALIDAS, verificar  # paquete propio: países del estudio, rutas de datos procesados y salidas, función de controles de calidad
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota  # paleta de colores por país y función para anotar gráficos

con = duckdb.connect()  # abre una conexión DuckDB en memoria (no un archivo local: este capítulo no reutiliza el cti.duckdb del capítulo 1)
con.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-east-1';")  # instala y activa la extensión que permite leer archivos remotos (http/s3); bucket público: no requiere credenciales
S3 = "s3://openalex/data/parquet"  # ruta base del snapshot completo de OpenAlex en S3, en formato Parquet (no se descarga nada todavía: solo queda guardada la ruta)

# %% [markdown]
# ## 1. Dimensionar con el manifiesto
#
# Cada entidad tiene un `manifest.json` con el número de registros y el tamaño de cada archivo. Leerlo cuesta unos KB —no se toca ningún archivo Parquet del snapshot— y evita sorpresas antes de lanzar una consulta sobre cientos de GB. El resultado (`tam`) queda solo en memoria, como tabla de referencia para el resto del capítulo.

# %%
def manifiesto(entidad):  # función que descarga el manifest.json de una entidad del snapshot (metadatos, no los datos en sí)
    return requests.get(f"https://openalex.s3.amazonaws.com/data/parquet/{entidad}/manifest.json", timeout=60).json()  # lo pide por HTTP y lo convierte de JSON a diccionario

tam = []  # lista vacía: va a quedar una fila por entidad con su tamaño y número de registros
for e in ["works", "authors", "sources", "institutions", "funders", "topics"]:  # recorre las entidades principales del snapshot
    m = manifiesto(e)  # trae el manifiesto de esa entidad (pesa unos KB; no descarga los datos)
    tam.append({"entidad": e, "fecha": m["date"], "registros": m["record_count"], "GB": round(m["content_length"] / 1e9, 2),
                "archivos": len(m["files"])})  # guarda fecha de corte, número de registros, tamaño en GB y cantidad de archivos Parquet
tam = pd.DataFrame(tam).set_index("entidad")  # convierte la lista en una tabla, indexada por el nombre de la entidad
tam  # muestra la tabla resumen

# %% [markdown]
# ## 2. Una entidad completa por HTTP: instituciones
#
# La tabla de instituciones ocupa menos de 100 MB: DuckDB la consulta entera desde S3. El *glob* `*/*.parquet` recorre todas las particiones. Solo se transfieren las columnas que la consulta usa. El resultado llega ya agregado y queda en memoria como el DataFrame `inst`; nada se guarda todavía en disco.

# %%
t = time.time()  # marca de tiempo antes de lanzar la consulta, para medir cuánto tarda
inst = con.sql(f"""
    SELECT country_code, type, COUNT(*) AS instituciones, SUM(works_count) AS obras, SUM(cited_by_count) AS citas
    FROM (SELECT DISTINCT ON (id) id, country_code, type, works_count, cited_by_count
          FROM read_parquet('{S3}/institutions/*/*.parquet'))
    WHERE country_code IN ({",".join(f"'{p}'" for p in PAISES)})
    GROUP BY ALL
""").df()  # consulta todas las instituciones del snapshot vía S3 (lee solo las columnas pedidas), filtra a los países del estudio y agrega el resultado en un DataFrame
print(f"Consulta sobre {tam.loc['institutions', 'registros']:,} instituciones en {time.time() - t:.1f} s")  # imprime cuántas instituciones tiene el snapshot completo y cuánto tardó esta consulta
inst["país"] = inst.country_code.map(PAISES)  # agrega el nombre completo del país a partir del código ISO
ecosistema = inst.pivot_table(index="país", columns="type", values="instituciones", fill_value=0)  # reacomoda: filas=país, columnas=tipo de institución, valores=conteo de instituciones
ecosistema[ecosistema.sum().sort_values(ascending=False).index[:7]]  # muestra solo los 7 tipos de institución más frecuentes, de mayor a menor

# %% [markdown]
# **Ecosistema de investigación por tipo de institución**: qué parte de la producción total del país (todas las áreas) viene de universidades, gobierno, empresas u ONG. Es un insumo directo para un perfil nacional de CTI.

# %%
peso = inst.pivot_table(index="país", columns="type", values="obras", aggfunc="sum", fill_value=0)  # suma de obras por país y tipo de institución
peso = peso.div(peso.sum(axis=1), axis=0).mul(100).round(1)  # convierte cada fila a porcentaje sobre el total de obras de ese país
peso[["education", "government", "healthcare", "facility", "nonprofit", "company"]].sort_values("education")  # muestra solo esos seis tipos, ordenados por el % de universidades

# %% [markdown]
# ## 3. Obras: una muestra de particiones con proyección y filtros
#
# `works` tiene cientos de millones de registros y cientos de GB. Para aprender el patrón se toma una **muestra aleatoria de particiones** (con semilla fija) y se pide solo lo necesario. Las columnas anidadas se recorren con funciones de listas: `list_transform` extrae los países de cada autoría, `flatten` y `list_distinct` los dejan únicos por obra, y `UNNEST` los pasa a filas. El resultado (`latam`) queda en memoria, ya agregado por país y campo; solo se escribe a disco en la sección 5, como ejemplo de *data lake* local.
#
# :::{warning}
# En el snapshot, la columna `institutions` de primer nivel viene vacía: los países están dentro de `authorships[].countries`. Este tipo de diferencia entre la API y el snapshot se descubre explorando el esquema (`DESCRIBE`) antes de escribir la consulta.
# :::

# %%
m = manifiesto("works")  # manifiesto completo de works: la lista de todas sus particiones (archivos Parquet) con su url y tamaño
archivos = pd.DataFrame([{"url": f["url"], "registros": f["meta"]["record_count"], "MB": f["meta"]["content_length"] / 1e6}
                         for f in m["files"]])  # una fila por archivo del manifiesto, con su url, cuántos registros tiene y su peso en MB
muestra = archivos[archivos.registros.between(20_000, 60_000)].sample(6, random_state=11)  # elige al azar (semilla fija, para que el resultado sea reproducible) 6 particiones de tamaño medio
lista = ",".join(f"'{u}'" for u in muestra.url)  # arma la lista de urls de esas particiones, entre comillas y separadas por coma, para pegarla en el SQL
print(f"Particiones elegidas: {len(muestra)} | {muestra.registros.sum():,} obras | {muestra.MB.sum():.0f} MB en S3")  # imprime cuántas particiones, cuántas obras y cuántos MB se van a leer

t = time.time()  # marca de tiempo antes de lanzar la consulta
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
""").df()  # lee solo esas 6 particiones (proyección y filtros de año/tipo empujados al Parquet), saca la lista de países de cada obra desde authorships, la convierte en filas con UNNEST y agrega obras y FWCI mediano por país y campo
print(f"Tiempo: {time.time() - t:.1f} s")  # cuánto tardó la consulta sobre la muestra
verificar(len(latam) > 0, "la muestra contiene artículos de los países del estudio")  # falla si, por mala suerte, la muestra no trajo ningún artículo de la región
latam["país"] = latam.pais.map(PAISES)  # agrega el nombre completo del país a partir del código ISO
latam.pivot_table(index="campo", columns="país", values="obras", fill_value=0).sort_values("Brasil", ascending=False).head(10)  # reacomoda: filas=campo, columnas=país, valores=obras; muestra los 10 campos con más obras de Brasil

# %% [markdown]
# :::{note}
# Las particiones de `works` se organizan por **fecha de actualización**, no por año ni por país: una muestra de particiones no es una muestra aleatoria de obras. Para estimaciones representativas se procesa todo o se muestrea por identificador. Saber cómo está particionada la fuente es parte del diseño del *pipeline*.
# :::
#
# ## 4. ¿Cuánto costaría procesarlo todo?
#
# Con el tiempo y el volumen de la muestra se extrapola. En la nube se paga por **datos escaneados** (Athena, BigQuery) o por **horas de cómputo** (una máquina virtual con DuckDB). Las tarifas cambian: están como parámetros para actualizarlas. Esta sección no vuelve a tocar S3: solo reutiliza en memoria los tiempos y tamaños ya medidos en la sección 3 para extrapolar al total de `works`.

# %%
PRECIO_TB_ESCANEADO_USD = 5.0   # tarifa de lista de Amazon Athena / BigQuery bajo demanda por TB; verifícala
FRACCION_COLUMNAS = 0.15        # proporción del volumen que leen las columnas usadas (estimada; Parquet es columnar)
gb_total = tam.loc["works", "GB"]  # tamaño total de works en GB, tomado del manifiesto leído en la sección 1
seg_por_mb = (time.time() - t) / muestra.MB.sum()  # segundos por MB leído, a partir del tiempo de la consulta de la sección 3 (t sigue marcando su inicio) y el peso de esa muestra
estimacion = pd.Series({  # extrapola la velocidad y el peso de la muestra a los GB totales de works
    "GB totales de works": gb_total,
    "GB leídos con proyección (aprox.)": round(gb_total * FRACCION_COLUMNAS, 1),
    "Costo de consulta por escaneo (USD)": round(gb_total * FRACCION_COLUMNAS / 1000 * PRECIO_TB_ESCANEADO_USD, 2),
    "Horas con DuckDB local a la velocidad de esta muestra": round(seg_por_mb * gb_total * 1000 / 3600, 1),
})
estimacion.to_frame("valor")  # muestra la serie como una tabla de una sola columna

# %% [markdown]
# Lecturas prácticas: (1) con proyección de columnas, consultar toda la base cuesta pocos dólares en un servicio por escaneo; (2) en una máquina virtual **en la misma región que los datos** (`us-east-1`) la transferencia es mucho más rápida que desde un portátil; (3) para tableros que se consultan a diario conviene **materializar** una tabla pequeña con lo necesario.
#
# ## 5. Materializar resultados en un *data lake* local
#
# Los resultados se guardan en Parquet **particionado por país**: las herramientas posteriores (Power BI, Tableau, Spark, DuckDB) leen solo la partición que necesitan. Aquí, por primera vez en el capítulo, se escribe algo en disco: no el snapshot completo, sino la muestra ya agregada (`latam`), guardada localmente en `datos/procesados/lake_muestra_obras/`, partida por país al estilo *hive*.

# %%
destino = PROCESADOS / "lake_muestra_obras"  # carpeta local donde se va a guardar el resultado, dentro de datos/procesados/
con.register("latam_df", latam)  # expone el DataFrame latam como si fuera una tabla SQL, para poder usarlo en COPY
con.execute(f"COPY (SELECT * FROM latam_df) TO '{destino}' (FORMAT parquet, PARTITION_BY (pais), OVERWRITE_OR_IGNORE)")  # guarda el resultado en Parquet particionado por país (una subcarpeta pais=XX por cada valor), al estilo hive
print(sorted(p.name for p in destino.iterdir()))  # lista las subcarpetas creadas, una por país
con.sql(f"SELECT pais, SUM(obras) AS obras FROM read_parquet('{destino}/*/*.parquet', hive_partitioning=true) GROUP BY 1 ORDER BY 2 DESC").df()  # relee el data lake local reconociendo las particiones (hive_partitioning) y confirma el total de obras por país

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

# %% [markdown]
# ## Lecturas y recursos
#
# - Priem, Piwowar y Orr [@priem2022] sobre OpenAlex y su *snapshot* abierto.
# - Visser, van Eck y Waltman [@visser2021] sobre lo que cambia al pasar de una base a otra.
#
# ## Conclusiones
#
# 1. **El tamaño cambia el método.** El *snapshot* de OpenAlex tiene 464,8 millones de obras y 744 GB solo en `works`: no se descarga, se consulta donde está.
# 2. **DuckDB consulta S3 directamente.** Las 143.455 instituciones se leen en 11,4 s, y una muestra de 6 particiones (198.861 obras, 307 MB) en 7,7 s.
# 3. **Proyectar columnas abarata.** Un escaneo completo leyendo solo las columnas necesarias toca unos 112 GB: cerca de USD 0,56 en un servicio que cobra por escaneo, o unas 5 horas con DuckDB en este equipo.
# 4. **Lo que se guarda son resultados, no datos.** Los agregados se escriben particionados por país, y la consulta siguiente parte de ellos y no del snapshot.
