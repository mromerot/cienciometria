# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Capítulo 1. Pipeline de datos de CTI en desastres: de la API a una base SQL"
# short_title: "1. Pipeline de datos y SQL"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/desastres/01-pipeline-datos.ipynb)
#
# :::{admonition} Qué entrena este capítulo
# :class: tip
# - **Analista 2 (STI Data Analytics, Big Data and AI Specialist):** *Design and implement data pipelines for ingesting, cleaning and analysing large STI datasets from multiple sources*; *Experience with SQL and/or NoSQL databases*; *Web of Science / Scopus APIs*.
# - **Analista 1 (STI Policy Analysis Specialist):** es la base de datos sobre la que se construyen los perfiles de país del capítulo 2.
# - **Mismo flujo, otro tema.** Este cuaderno repite, paso por paso, el [capítulo 1 de seguridad alimentaria](../capitulos/01-pipeline-datos.ipynb); solo cambian la consulta y las carpetas de salida, definidas en `cienciometria.temas`.
# :::
#
# **Pregunta de trabajo.** ¿Qué producen Colombia y cinco pares latinoamericanos (Brasil, México, Argentina, Chile y Perú) sobre riesgo de desastres, amenazas naturales y gestión de desastres entre 2015 y 2024?
#
# **Qué vas a practicar.**
# 1. Paginar una API bibliográfica con cursor y guardar **los datos en bruto** antes de transformarlos.
# 2. Normalizar un registro anidado (JSON) en tablas relacionales: obras, autorías, referencias, temas, ODS y financiadores.
# 3. Cargar las tablas en **DuckDB** y responder preguntas con **SQL**.
# 4. Escribir controles de calidad que hagan fallar el pipeline si los datos cambian de forma inesperada.
#
# **El flujo del capítulo.** Los puntos recorren el camino de los datos; cada caja indica la sección (§) donde se trabaja.
#
# :::{iframe} https://mromerot.github.io/cienciometria/flujo-01-pipeline.html
# :class: flujo flujo-320
# :title: Flujo de trabajo animado del capítulo 1
# :width: 100%
# :::
#
# La fuente es **OpenAlex** (licencia CC0). El mismo esquema sirve para Scopus, Web of Science o Dimensions: al final del capítulo está la versión opcional para la API de Scopus.

# %% tags=["colab"]
# Para ejecutar en Google Colab: clona el libro con sus datos e instala las dependencias.
# Fuera de Colab esta celda no hace nada.
import os, subprocess, sys
if "google.colab" in sys.modules:
    if not os.path.isdir("/content/cienciometria"):
        subprocess.run(["git", "clone", "-q", "--depth", "1",
                        "https://github.com/mromerot/cienciometria", "/content/cienciometria"], check=True)
    sys.path.insert(0, "/content/cienciometria/src")
    os.chdir("/content/cienciometria/desastres")
    from cienciometria.colab import preparar
    preparar()

# %%
import json
import duckdb
import pandas as pd
from cienciometria import PAISES, verificar
from cienciometria import openalex as oa
from cienciometria.temas import tema

T = tema("desastres")          # consulta y carpetas de este flujo temático
CONSULTA, ANIOS, PROCESADOS = T.consulta, T.anios, T.procesados
print("Consulta:", CONSULTA)
print("Tablas en:", PROCESADOS.relative_to(PROCESADOS.parents[2]))

pd.set_option("display.max_colwidth", 80)

# %% [markdown]
# ## 1. Ingesta: una consulta por país
#
# La consulta reúne tres frases en inglés: *disaster risk* (que cubre *disaster risk reduction* y *disaster risk management*), *natural hazards* y *disaster management*. El filtro combina búsqueda en título y resumen, país de afiliación de cualquier autor, años y tipo de documento. Pedimos solo los campos que vamos a usar (`select`): reduce el volumen transferido casi diez veces.

# %%
CAMPOS = ["id", "doi", "title", "publication_year", "type", "language", "cited_by_count", "fwci",
          "citation_normalized_percentile", "open_access", "authorships", "primary_location",
          "primary_topic", "topics", "keywords", "sustainable_development_goals", "funders",
          "referenced_works", "abstract_inverted_index", "counts_by_year"]

crudos = {}
for iso in PAISES:
    filtro = (f"title_and_abstract.search:{CONSULTA},authorships.countries:{iso},"
              f"publication_year:{ANIOS[0]}-{ANIOS[1]},type:article")
    crudos[iso] = oa.descargar("works", T.cache(f"corpus_{iso}"), filtro, select=CAMPOS)
    print(f"{PAISES[iso]:<10} {len(crudos[iso]):>6} registros")

# %% [markdown]
# Una obra con coautores de Colombia y Brasil aparece en las dos consultas. Antes de construir tablas hay que **deduplicar por identificador** y conservar en qué consultas apareció.

# %%
obras_json = {}
for iso, regs in crudos.items():
    for r in regs:
        obras_json.setdefault(r["id"], r)
print("Registros totales:", sum(len(v) for v in crudos.values()), "| obras únicas:", len(obras_json))

# %% [markdown]
# ## 2. Normalización en tablas
#
# Un registro de OpenAlex es un árbol. Para analizarlo se separa en tablas con una fila por unidad de análisis:
#
# | Tabla | Una fila por… | Uso en el libro |
# |---|---|---|
# | `obras` | artículo | indicadores (cap. 2), textos (cap. 4) |
# | `autorias` | autor × institución × artículo | colaboración y redes (cap. 3) |
# | `referencias` | artículo citante → artículo citado | cocitación, acoplamiento (cap. 3) |
# | `temas` | artículo × tema | perfiles temáticos |
# | `ods` | artículo × ODS | alineación con la Agenda 2030 |
# | `financiadores` | artículo × financiador | quién financia (perfil de política) |

# %%
filas_obras, filas_aut, filas_ref, filas_tem, filas_ods, filas_fin = [], [], [], [], [], []
for wid, r in obras_json.items():
    w = oa.id_corto(wid)
    fuente = ((r.get("primary_location") or {}).get("source") or {})
    cnp = r.get("citation_normalized_percentile") or {}
    filas_obras.append({
        "work_id": w, "doi": r.get("doi"), "titulo": r.get("title"), "anio": r.get("publication_year"),
        "idioma": r.get("language"), "citas": r.get("cited_by_count"), "fwci": r.get("fwci"),
        "percentil_citas": cnp.get("value"), "top10": cnp.get("is_in_top_10_percent"),
        "acceso_abierto": (r.get("open_access") or {}).get("is_oa"),
        "tipo_oa": (r.get("open_access") or {}).get("oa_status"),
        "revista": fuente.get("display_name"), "revista_id": oa.id_corto(fuente.get("id")),
        "tema_principal": (r.get("primary_topic") or {}).get("display_name"),
        "subcampo": ((r.get("primary_topic") or {}).get("subfield") or {}).get("display_name"),
        "campo": ((r.get("primary_topic") or {}).get("field") or {}).get("display_name"),
        "palabras_clave": "; ".join(k["display_name"] for k in r.get("keywords") or []),
        "resumen": oa.resumen(r.get("abstract_inverted_index")),
        "n_referencias": len(r.get("referenced_works") or []),
    })
    for a in r.get("authorships") or []:
        insts = a.get("institutions") or [{}]
        for inst in insts:
            filas_aut.append({
                "work_id": w, "author_id": oa.id_corto((a.get("author") or {}).get("id")),
                "autor": (a.get("author") or {}).get("display_name"), "posicion": a.get("author_position"),
                "institucion_id": oa.id_corto(inst.get("id")), "institucion": inst.get("display_name"),
                "tipo_institucion": inst.get("type"), "pais": inst.get("country_code"),
            })
    filas_ref += [{"work_id": w, "ref_id": oa.id_corto(x)} for x in r.get("referenced_works") or []]
    filas_tem += [{"work_id": w, "tema": t["display_name"], "score": t["score"]} for t in r.get("topics") or []]
    filas_ods += [{"work_id": w, "ods": s["display_name"], "score": s["score"]}
                  for s in r.get("sustainable_development_goals") or []]
    filas_fin += [{"work_id": w, "financiador": f.get("display_name"), "financiador_id": oa.id_corto(f.get("id"))}
                  for f in r.get("funders") or []]

obras = pd.DataFrame(filas_obras)
autorias = pd.DataFrame(filas_aut)
referencias = pd.DataFrame(filas_ref)
temas = pd.DataFrame(filas_tem)
ods = pd.DataFrame(filas_ods)
financiadores = pd.DataFrame(filas_fin)

# Pertenencia de cada obra a los países del estudio (puede ser más de uno)
obra_pais = pd.DataFrame([{"work_id": oa.id_corto(r["id"]), "pais": iso}
                          for iso, regs in crudos.items() for r in regs]).drop_duplicates()

for nombre, df in [("obras", obras), ("autorias", autorias), ("referencias", referencias),
                   ("temas", temas), ("ods", ods), ("financiadores", financiadores), ("obra_pais", obra_pais)]:
    print(f"{nombre:<14} {len(df):>8} filas")

# %% [markdown]
# ## 3. Controles de calidad
#
# Un pipeline que alimenta decisiones debe fallar en voz alta. Estos controles documentan, además, las **limitaciones** que luego van al informe técnico (el analista 2 redacta *technical reports documenting … data sources, limitations*).

# %%
verificar(obras.work_id.is_unique, "cada obra aparece una sola vez")
verificar(obras.anio.between(*ANIOS).all(), f"todas las obras están entre {ANIOS[0]} y {ANIOS[1]}")
verificar(set(obra_pais.pais) == set(PAISES), "hay obras de los seis países")

calidad = pd.Series({
    "sin resumen (%)": (obras.resumen == "").mean() * 100,
    "sin DOI (%)": obras.doi.isna().mean() * 100,
    "sin FWCI (%)": obras.fwci.isna().mean() * 100,
    "autorías sin país (%)": autorias.pais.isna().mean() * 100,
    "sin referencias (%)": (obras.n_referencias == 0).mean() * 100,
    "idioma no inglés (%)": (obras.idioma != "en").mean() * 100,
}).round(1)
calidad.to_frame("valor")

# %% [markdown]
# :::{note}
# La consulta es en inglés. La producción en español y portugués con resumen solo en ese idioma («gestión del riesgo», «riesgo de desastres», «gestão de riscos») queda **subrepresentada**: es un sesgo conocido de todas las bases (Scopus y WoS lo tienen más marcado que OpenAlex). En un informe técnico esta limitación debe declararse.
# :::
#
# ## 4. Persistencia: Parquet + DuckDB
#
# Parquet es el formato de intercambio (columnar y comprimido). DuckDB permite consultar esas tablas con SQL sin montar un servidor; lo mismo escala a la base completa de OpenAlex (capítulo 10).

# %%
tablas = {"obras": obras, "autorias": autorias, "referencias": referencias, "temas": temas,
          "ods": ods, "financiadores": financiadores, "obra_pais": obra_pais}
for nombre, df in tablas.items():
    df.to_parquet(PROCESADOS / f"{nombre}.parquet", index=False)

ruta_db = PROCESADOS / "cti.duckdb"
con = duckdb.connect(str(ruta_db))
for nombre in tablas:
    con.execute(f"CREATE OR REPLACE TABLE {nombre} AS SELECT * FROM read_parquet('{PROCESADOS / nombre}.parquet')")
con.sql("SHOW TABLES")

# %% [markdown]
# ## 5. Preguntas en SQL
#
# **Producción por país y año.** Conteo completo: una obra cuenta una vez para cada país participante.

# %%
con.sql("""
    SELECT p.pais, o.anio, COUNT(*) AS obras
    FROM obras o JOIN obra_pais p USING (work_id)
    GROUP BY ALL
""").df().pivot(index="anio", columns="pais", values="obras")

# %% [markdown]
# **Instituciones colombianas más productivas** y su impacto normalizado medio (FWCI; 1 = promedio mundial del campo y año).

# %%
con.sql("""
    WITH inst AS (
        SELECT DISTINCT work_id, institucion
        FROM autorias WHERE pais = 'CO' AND institucion IS NOT NULL)
    SELECT institucion, COUNT(*) AS obras, ROUND(AVG(o.fwci), 2) AS fwci_medio,
           ROUND(100 * AVG(CASE WHEN o.top10 THEN 1 ELSE 0 END), 1) AS pct_top10
    FROM inst JOIN obras o USING (work_id)
    GROUP BY institucion ORDER BY obras DESC LIMIT 12
""").df()

# %% [markdown]
# **Financiadores más frecuentes** en la producción colombiana.

# %%
con.sql("""
    SELECT f.financiador, COUNT(DISTINCT f.work_id) AS obras
    FROM financiadores f JOIN obra_pais p USING (work_id)
    WHERE p.pais = 'CO'
    GROUP BY 1 ORDER BY 2 DESC LIMIT 10
""").df()

# %% [markdown]
# ## 6. Opcional: la misma ingesta desde Scopus
#
# La API de Elsevier (Scopus Search) exige una clave institucional y sus términos **prohíben redistribuir los datos**. Por eso esta celda solo corre si existe la variable `SCOPUS_API_KEY` y guarda el resultado en `datos/privados/`, que está fuera de git. La consulta equivalente usa la sintaxis de búsqueda avanzada de Scopus.

# %%
import os, requests
from cienciometria import PRIVADOS

if os.environ.get("SCOPUS_API_KEY"):
    q = (f'TITLE-ABS-KEY({T.consulta_scopus}) '
         'AND AFFILCOUNTRY(Colombia) AND PUBYEAR > 2014 AND PUBYEAR < 2025 AND DOCTYPE(ar)')
    r = requests.get("https://api.elsevier.com/content/search/scopus",
                     params={"query": q, "count": 25},
                     headers={"X-ELS-APIKey": os.environ["SCOPUS_API_KEY"], "Accept": "application/json"})
    d = r.json()["search-results"]
    print("Scopus — total de resultados:", d["opensearch:totalResults"])
    (PRIVADOS / "scopus_desastres_muestra_CO.json").write_text(json.dumps(d, ensure_ascii=False))
    n_openalex = len(crudos["CO"])
    print(f"OpenAlex — total para Colombia: {n_openalex}")
else:
    print("Sin SCOPUS_API_KEY: se omite la comparación con Scopus.")

# %% [markdown]
# ## Ejercicios
#
# 1. **Ampliar la consulta.** Agrega frases como `"early warning"`, `"flood risk"` o `"seismic risk"` a la consulta y vuelve a correr el pipeline. ¿Cuántas obras nuevas entran y qué temas principales traen? ¿Cambian el corpus o solo lo agrandan?
# 2. **SQL de colaboración.** Escribe una consulta que calcule, por país, el porcentaje de obras con al menos un coautor de fuera de América Latina.
# 3. **Cobertura comparada.** Si tienes acceso a Scopus o Dimensions, corre la misma consulta allí y compara el número de registros y el solapamiento de DOI con OpenAlex. Redacta un párrafo de limitaciones para un informe técnico.
# 4. **Robustez.** Agrega un control con `verificar()` que falle si más del 30 % de las obras no tiene resumen.
# 5. **Solapamiento entre temas.** Carga `obras.parquet` de los dos flujos (`tema("agro")` y `tema("desastres")`) y cuenta cuántos `work_id` comparten. ¿De qué tratan esos artículos?
#
# :::{dropdown} Solución del ejercicio 2
# ```sql
# WITH extranjeros AS (
#     SELECT DISTINCT work_id FROM autorias
#     WHERE pais IS NOT NULL
#       AND pais NOT IN ('AR','BO','BR','CL','CO','CR','CU','DO','EC','GT','HN','MX',
#                        'NI','PA','PE','PY','SV','UY','VE'))
# SELECT p.pais,
#        ROUND(100 * AVG(CASE WHEN e.work_id IS NOT NULL THEN 1 ELSE 0 END), 1) AS pct_extrarregional
# FROM obra_pais p LEFT JOIN extranjeros e USING (work_id)
# GROUP BY p.pais ORDER BY 2 DESC;
# ```
# :::

# %%
con.close()
