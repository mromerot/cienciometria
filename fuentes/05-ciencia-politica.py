# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Capítulo 5. De la ciencia a la política: citas en documentos de política y altmetría"
# short_title: "5. De la ciencia a la política"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/capitulos/05-ciencia-politica.ipynb)
#
# Overton, Altmetric y Dimensions son de pago. Este capítulo **reproduce su lógica con fuentes abiertas**, lo que sirve para dos cosas: entender qué hay detrás de sus indicadores (y sus sesgos) y tener un plan B cuando no hay licencia.
#
# **Qué vas a practicar.**
# 1. Detectar citas a la producción científica desde **informes y organismos de política** (OpenAlex).
# 2. Replicar el método de **Overton**: descargar informes de política, extraer sus referencias y emparejarlas con una base bibliográfica.
# 3. Calcular indicadores de **uptake en política**: tasa de citación en política, desfase temporal, qué revistas y países alimentan la política.
# 4. Medir **atención social** con menciones en Wikipedia y compararla con las citas académicas.
#
# **El flujo del capítulo.** Los puntos recorren el camino de los datos; cada caja indica la sección (§) donde se trabaja.
#
# :::{iframe} https://mromerot.github.io/cienciometria/flujo-05-ciencia-politica.html
# :class: flujo flujo-410
# :title: Flujo de trabajo animado del capítulo 5
# :width: 100%
# :::
#
# :::{seealso} Lectura complementaria: la interfaz ciencia-política-sociedad
# Este capítulo y los dos siguientes miden cómo la ciencia llega a la política. El marco conceptual de ese tránsito (organizaciones puente, comunicación, diplomacia científica y confianza pública) está en [Interfaz ciencia-política-sociedad](https://mromerot.github.io/ciencia-tecnologia/interfaz-cps).
# :::
#
# :::{note} Teoría y contexto
# Los marcos sobre el uso de la ciencia en la política y las métricas alternativas se presentan en el [Módulo 5](../modulos/05-texto-politica.ipynb).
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
import gzip, json, re, time  # módulos estándar: gzip/json para la caché comprimida, re para expresiones regulares (extraer DOI), time para pausar entre llamadas a APIs
from pathlib import Path  # clase para construir rutas de archivo de forma portable
import numpy as np  # librería numérica; se usa para marcar valores faltantes (NaN)
import pandas as pd  # librería de tablas de datos (DataFrames)
import plotly.express as px  # gráficos interactivos
import requests  # para llamar APIs HTTP (PDF de la FAO, Wikipedia)
from pypdf import PdfReader  # para extraer el texto de los PDF descargados
from scipy.stats import spearmanr  # correlación de Spearman (citas académicas vs. menciones en Wikipedia)
from cienciometria import PAISES, CRUDOS, PROCESADOS, SALIDAS, verificar  # países del estudio, rutas de datos crudos/procesados/salidas y función de controles de calidad
from cienciometria import openalex as oa  # cliente propio para la API de OpenAlex, con el alias oa
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota  # paleta de colores por país y función para anotar la fuente al pie de un gráfico

obras = pd.read_parquet(PROCESADOS / "obras.parquet")  # tabla de obras del corpus, ya normalizada y guardada en el capítulo 1 (datos/procesados/)
obra_pais = pd.read_parquet(PROCESADOS / "obra_pais.parquet")  # tabla obra-país del capítulo 1: a qué país(es) del estudio pertenece cada obra
autorias = pd.read_parquet(PROCESADOS / "autorias.parquet")  # tabla autor-institución-obra del capítulo 1
corpus = set(obras.work_id)  # conjunto de los work_id del corpus, para comprobar rápido si una obra pertenece a él

# %% [markdown]
# ## 1. Citas desde informes y organismos de política (OpenAlex)
#
# OpenAlex no tiene una categoría «documento de política», pero permite aproximarla con dos filtros sobre las obras que **citan** el corpus:
#
# - `type:report`: informes técnicos, documentos de trabajo, literatura gris;
# - `doi_starts_with`: prefijos DOI de organismos de política — FAO (`10.4060`), Banco Mundial (`10.1596`), IFPRI (`10.2499`) y OCDE (`10.1787`).
#
# El filtro `cites:` acepta hasta 100 identificadores unidos con `|`, así que el corpus se recorre en lotes.
#
# El corpus (`obras`, `obra_pais`, `autorias`) ya está cargado en memoria desde los Parquet que guardó el capítulo 1 en `datos/procesados/`. Esta sección descarga de OpenAlex, por primera vez en este capítulo, los documentos que citan ese corpus —con caché en `datos/crudos/`, igual que en el capítulo 1: si el archivo ya existe no se vuelve a pedir— y construye con ellos `citantes` y, más abajo, `enlaces`; ambas tablas quedan por ahora solo en memoria.

# %%
PREFIJOS = {"10.4060": "FAO", "10.1596": "Banco Mundial", "10.2499": "IFPRI", "10.1787": "OCDE"}  # prefijos DOI de organismos de política, con su nombre
citantes = {}  # diccionario vacío: va a quedar una sola copia de cada documento citante, sin duplicados
ids = sorted(corpus)  # lista ordenada de los work_id del corpus (necesaria para dividir en lotes)
for lote in oa.en_lotes(ids, 100):  # recorre el corpus en bloques de 100 ids (límite del filtro cites: de OpenAlex)
    base = "cites:" + "|".join(lote)  # filtro base: documentos que citan a cualquiera de los ids de este lote
    for nombre, filtro in [("informes", base + ",type:report"),  # primer filtro: además de citar al lote, que sea de tipo "informe"
                           ("organismos", base + ",doi_starts_with:" + "|".join(PREFIJOS))]:  # segundo filtro: que su DOI empiece por alguno de los prefijos de organismos de política
        for r in oa.descargar("works", f"citantes_{nombre}", filtro,  # descarga (o lee de la caché en datos/crudos/) los documentos que cumplen ese filtro
                              select=["id", "doi", "title", "publication_year", "type", "referenced_works",
                                      "authorships", "primary_location"]):  # solo los campos que se van a usar
            citantes[r["id"]] = r  # lo agrega al diccionario; si ya estaba (mismo id en otro lote o filtro), lo reemplaza sin duplicar
print(f"Documentos citantes (informes u organismos de política): {len(citantes)}")  # total de documentos citantes únicos encontrados

# %%
def organizacion(r):  # a partir de un documento citante, identifica qué organización lo publicó
    doi = (r.get("doi") or "").replace("https://doi.org/", "")  # DOI del documento, sin el prefijo de URL
    for p, n in PREFIJOS.items():  # recorre los prefijos conocidos (FAO, Banco Mundial, IFPRI, OCDE)
        if doi.startswith(p):  # si el DOI empieza por ese prefijo
            return n  # devuelve el nombre de esa organización
    insts = [i for a in r.get("authorships") or [] for i in a.get("institutions") or []]  # todas las instituciones de todos los autores
    gob = [i for i in insts if i.get("type") == "government"]  # las que OpenAlex clasifica como "government"
    if gob:  # si hay alguna institución de gobierno
        return "Gobierno: " + (gob[0].get("country_code") or "?")  # devuelve "Gobierno: <código de país>" de la primera que encuentre
    fuente = ((r.get("primary_location") or {}).get("source") or {}).get("display_name")  # si no, el nombre de la revista o repositorio donde se publicó
    return fuente or "Otro / repositorio"  # si tampoco hay fuente, una etiqueta genérica

enlaces = []  # lista vacía: una fila por cada par (documento citante, obra del corpus citada)
for r in citantes.values():  # recorre cada documento citante encontrado
    citados = {oa.id_corto(x) for x in r.get("referenced_works") or []} & corpus  # de sus referencias, solo las que son obras del corpus (intersección de conjuntos)
    for w in citados:  # para cada obra del corpus que ese documento cita
        enlaces.append({"citante": oa.id_corto(r["id"]), "citado": w, "anio_citante": r.get("publication_year"),
                        "organizacion": organizacion(r), "titulo_citante": r.get("title")})  # guarda el enlace con su año, organización y título
enlaces = pd.DataFrame(enlaces)  # convierte la lista de enlaces en una tabla
enlaces["es_organismo"] = enlaces.organizacion.isin(PREFIJOS.values()) | enlaces.organizacion.str.startswith("Gobierno")  # marca si el citante es un organismo de política o un gobierno (no una revista/repositorio cualquiera)
print(f"Enlaces ciencia → documento: {len(enlaces)} | artículos del corpus citados: {enlaces.citado.nunique()}")  # total de enlaces y cuántas obras distintas del corpus quedaron citadas
enlaces.organizacion.value_counts().head(12).to_frame("citas")  # las 12 organizaciones que más citan al corpus

# %% [markdown]
# ### Indicadores de *uptake* por país
#
# - **Tasa de citación en política:** % de artículos del país con al menos una cita desde un informe u organismo de política.
# - **Desfase:** años entre la publicación del artículo y su primera cita en un documento de política.

# %%
citados = enlaces.merge(obras[["work_id", "anio"]], left_on="citado", right_on="work_id")  # agrega a cada enlace el año de publicación de la obra citada
citados["desfase"] = citados.anio_citante - citados.anio  # años entre la publicación de la obra y la del documento que la cita
primera = citados.groupby("citado").desfase.min()  # para cada obra citada, el desfase más corto (su primera cita en política)
x = obra_pais.merge(obras[["work_id", "fwci"]])  # tabla obra-país con el FWCI de cada obra agregado
x["citado_en_politica"] = x.work_id.isin(enlaces.citado)  # marca si la obra tiene al menos una cita en informes/organismos de política
x["citado_por_organismo"] = x.work_id.isin(enlaces[enlaces.es_organismo].citado)  # marca si, específicamente, la cita viene de un organismo de política (no solo un informe cualquiera)
x["nombre"] = x.pais.map(PAISES)  # agrega el nombre completo del país a partir del código ISO
uptake = x.groupby("nombre").agg(artículos=("work_id", "size"),  # por país: número de artículos
                                 pct_citado_informes=("citado_en_politica", "mean"),  # proporción citada en informes de política
                                 pct_citado_organismos=("citado_por_organismo", "mean"))  # proporción citada específicamente por un organismo
uptake[["pct_citado_informes", "pct_citado_organismos"]] *= 100  # convierte las proporciones a porcentaje
uptake["desfase_mediano_años"] = x[x.citado_en_politica].assign(d=lambda d: d.work_id.map(primera)).groupby("nombre").d.median()  # por país, el desfase mediano (en años) hasta la primera cita en política
uptake.round(1).sort_values("pct_citado_informes", ascending=False)  # muestra la tabla ordenada de mayor a menor tasa de citación en informes

# %% [markdown]
# ¿El impacto académico predice el uso en política? Se compara el FWCI de artículos citados y no citados en documentos de política.

# %%
x.groupby("citado_en_politica").fwci.describe()[["count", "25%", "50%", "75%"]].round(2)  # compara la distribución del FWCI entre obras citadas y no citadas en documentos de política

# %% [markdown]
# ## 2. Réplica del método Overton con informes insignia de la FAO
#
# Overton descarga documentos de política, extrae sus referencias y las empareja con bases bibliográficas. Lo hacemos con los informes insignia de la FAO publicados desde 2020 (*The State of …*). Primero se buscan en OpenAlex por prefijo DOI y título; el código DOI (`cc0639en`, por ejemplo) da la ruta del PDF en `fao.org/3/`.
#
# Esta sección hace varias transiciones de estado seguidas: primero descarga de OpenAlex los metadatos de los informes (caché en `datos/crudos/`, como en la sección 1) y guarda la lista resultante en `datos/procesados/fao_insignia.parquet`; luego descarga y cachea los PDF completos en `datos/crudos/pdf_fao/` (un `.pdf` y, tras extraer su texto, un `.txt.gz` por informe) para no volver a bajarlos ni a procesarlos; de ese texto extrae los DOI citados y los empareja de nuevo con OpenAlex (otra consulta con caché en `datos/crudos/`); el resultado (`evidencia`) queda solo en memoria hasta el final de la sección, donde las trazas con el corpus se guardan en `datos/procesados/trazas_fao.parquet`.

# %%
insignia = oa.descargar("works", "fao_insignia",  # descarga (o lee de la caché en datos/crudos/) los registros de OpenAlex que cumplen el filtro
                        "doi_starts_with:10.4060,publication_year:2020-2025,title.search:\"The State of\"",  # DOI de la FAO, publicados 2020-2025, título que contiene "The State of"
                        select=["id", "doi", "title", "publication_year"])  # solo los campos que se van a usar
insignia = pd.DataFrame(insignia)  # convierte la lista de registros en una tabla
insignia["codigo"] = insignia.doi.str.extract(r"10\.4060/([a-z]{2}\d{4}en)$", expand=False)  # extrae el código del DOI (p. ej. "cc0639en"), que es también el nombre del PDF en fao.org/3/
insignia = insignia.dropna(subset=["codigo"])  # descarta los registros donde el DOI no tiene ese formato de código
insignia = insignia[insignia.title.str.match(r"^The State of (Food|the World|World Fisheries|Agricultural Commodity|the World's Forests)", na=False)]  # se queda solo con los títulos que empiezan como un informe insignia conocido
insignia = insignia[~insignia.title.str.contains("In Brief|In brief|Summary|summary", na=False)].drop_duplicates("title")  # descarta versiones resumidas ("In Brief") y títulos repetidos
print(f"Informes insignia encontrados: {len(insignia)}")  # cuántos informes insignia quedaron después de filtrar
insignia.to_parquet(PROCESADOS / "fao_insignia.parquet", index=False)  # guarda esta tabla en disco, en datos/procesados/ (primera persistencia de esta sección)
insignia[["publication_year", "title", "codigo"]].sort_values("publication_year")  # muestra año, título y código, ordenados por año

# %%
DIR_PDF = CRUDOS / "pdf_fao"  # carpeta de caché para los PDF y los textos extraídos de la FAO, dentro de datos/crudos/ (no se versiona en git)
DIR_PDF.mkdir(exist_ok=True)  # la crea si no existe todavía

def texto_pdf(codigo):
    """Descarga el PDF (una sola vez) y devuelve su texto, también en caché."""
    cache = DIR_PDF / f"{codigo}.txt.gz"  # ruta del texto ya extraído y comprimido, para ese informe
    if cache.exists():  # si ya se extrajo antes
        return gzip.open(cache, "rt").read()  # lo devuelve directamente desde el disco, sin volver a descargar ni a extraer
    pdf = DIR_PDF / f"{codigo}.pdf"  # ruta donde quedaría el PDF original
    if not pdf.exists():  # si el PDF no se ha descargado todavía
        r = requests.get(f"https://www.fao.org/3/{codigo}/{codigo}.pdf", timeout=180,
                         headers={"User-Agent": "libro-cienciometria/0.1"})  # pide el PDF al sitio de la FAO
        if r.status_code != 200 or not r.headers.get("content-type", "").startswith("application/pdf"):  # si la respuesta no fue un PDF válido
            return ""  # no hay texto que extraer: devuelve vacío sin guardar nada en caché
        pdf.write_bytes(r.content)  # guarda el PDF descargado en disco
        time.sleep(1)  # pausa breve para no saturar el servidor de la FAO
    paginas = []  # lista donde se acumula el texto de cada página
    for pag in PdfReader(pdf).pages:  # recorre cada página del PDF
        try:
            paginas.append(pag.extract_text() or "")  # extrae el texto de la página (o cadena vacía si no devuelve nada)
        except Exception:  # páginas con gráficos muy complejos: se omiten (se cuentan como pérdida)
            paginas.append("")
    texto = "\n".join(paginas)  # une el texto de todas las páginas en un solo bloque
    with gzip.open(cache, "wt") as f:
        f.write(texto)  # guarda el texto completo comprimido en datos/crudos/pdf_fao/, para no volver a extraerlo
    return texto

RE_DOI = re.compile(r"10\.\d{4,9}/[A-Za-z0-9._()/:\-\[\]+%]+")  # solo caracteres válidos (ASCII); excluye «|» de los pies de página

def dois_en(texto):
    """Extrae DOI de un texto de PDF. Solo une líneas cuando el corte es evidente (termina en - / .):
    unir siempre pega números de nota o apellidos al DOI y arruina el emparejamiento."""
    t = re.sub(r"(10\.\d{4,9}/\S*[-/.])\n(\S+)", r"\1\2", texto)  # une un DOI que quedó partido en dos líneas del PDF, solo cuando el corte termina en guion, barra o punto
    salida = set()  # conjunto de DOI encontrados (sin duplicados)
    for d in RE_DOI.findall(t):  # busca todas las coincidencias del patrón de DOI en el texto
        d = d.rstrip(".)]:-")  # quita puntuación de cierre que no es parte del DOI (punto final, paréntesis, etc.)
        if d.count(")") > d.count("("):              # «…0605-9).11»: residuo tras un paréntesis de cierre
            d = d[:d.index(")")] if d.index(")") > d.find("(") else d  # corta el DOI antes del paréntesis que no tiene apertura correspondiente
        d = re.sub(r"/(full|abstract|pdf|html|epdf)$", "", d, flags=re.I)  # quita sufijos de URL que a veces siguen al DOI (full, abstract, pdf, html, epdf)
        salida.add(d.lower())  # agrega el DOI en minúsculas (los DOI no distinguen mayúsculas)
    return salida

refs_fao = []  # lista vacía: una fila por cada DOI encontrado en cada informe
for f in insignia.itertuples():  # recorre cada informe insignia de la tabla anterior
    t = texto_pdf(f.codigo)  # obtiene el texto del PDF (de la caché, o descargándolo y extrayéndolo si es la primera vez)
    for d in dois_en(t):  # para cada DOI encontrado en ese texto
        refs_fao.append({"informe": f.title, "anio_informe": f.publication_year, "codigo": f.codigo, "doi": d})  # guarda el DOI junto con el informe del que viene
refs_fao = pd.DataFrame(refs_fao)  # convierte la lista en una tabla (todavía solo en memoria)
refs_fao = refs_fao[~refs_fao.doi.str.startswith("10.4060")]  # se excluyen autocitas y enlaces a figuras de la propia FAO
print(f"DOI extraídos de {refs_fao.informe.nunique()} informes: {len(refs_fao)} (únicos: {refs_fao.doi.nunique()})")  # cuántos informes aportaron DOI y cuántos DOI únicos se extrajeron en total

# %% [markdown]
# Ahora se emparejan los DOI con OpenAlex en lotes de 50 (filtro `doi:a|b|…`). Los DOI que no se encuentran suelen estar mal extraídos del PDF: la **tasa de emparejamiento** es un indicador de calidad que debe reportarse.
#
# `refs_fao` (los DOI extraídos de los PDF) solo existe en memoria hasta ahora; esta celda vuelve a consultar OpenAlex (con caché en `datos/crudos/`) y produce `emparejados` y, al final, `evidencia` — también solo en memoria por el momento.

# %%
unicos = sorted(refs_fao.doi.unique())  # lista ordenada de los DOI únicos extraídos de todos los informes
verificar(not any("|" in d or "," in d for d in unicos), "ningún DOI contiene separadores que rompan el filtro de la API")  # falla si algún DOI mal extraído contiene "|" o "," (romperían el filtro de OpenAlex)
meta = []  # lista vacía donde se acumulan los metadatos de OpenAlex para cada DOI encontrado
for lote in oa.en_lotes(unicos, 50):  # recorre los DOI en bloques de 50 (límite práctico del filtro doi: de OpenAlex)
    meta += oa.descargar("works", "fao_refs", "doi:" + "|".join(lote),  # descarga (o lee de la caché en datos/crudos/) los registros de OpenAlex que tengan alguno de esos DOI
                         select=["id", "doi", "title", "publication_year", "type", "authorships",
                                 "primary_location", "primary_topic", "cited_by_count"])  # solo los campos que se van a usar
emparejados = pd.DataFrame([{
    "doi": (m.get("doi") or "").replace("https://doi.org/", "").lower(), "work_id": oa.id_corto(m["id"]),
    "titulo": m["title"], "anio": m["publication_year"], "tipo": m["type"],
    "revista": ((m.get("primary_location") or {}).get("source") or {}).get("display_name"),
    "campo": ((m.get("primary_topic") or {}).get("field") or {}).get("display_name"),
    "paises": sorted({i.get("country_code") for a in m["authorships"] for i in a.get("institutions") or [] if i.get("country_code")}),
} for m in meta])  # construye una fila por cada DOI emparejado, con su título, año, tipo, revista, campo y los países de sus autores
# Control: solo se aceptan los DOI pedidos (un filtro mal formado devuelve obras que no se pidieron)
emparejados = emparejados[emparejados.doi.isin(unicos)].drop_duplicates("doi")  # aplica ese control y descarta duplicados
tasa = len(emparejados) / len(unicos)  # proporción de DOI extraídos que sí existen en OpenAlex
print(f"Emparejados en OpenAlex: {len(emparejados)} de {len(unicos)} ({tasa:.0%})")  # reporta cuántos se emparejaron y qué porcentaje representa
verificar(0.6 < tasa <= 1, "la mayoría de los DOI extraídos existe en OpenAlex (y la tasa es una proporción válida)")  # falla si la tasa de emparejamiento es sospechosamente baja (indicio de un error en la extracción)
evidencia = refs_fao.merge(emparejados, on="doi")  # une cada DOI extraído con sus metadatos de OpenAlex; sigue solo en memoria

# %% [markdown]
# ### ¿Qué ciencia usa la FAO en sus informes insignia?

# %%
print("Tipos de documento citados:")  # encabezado
display(evidencia.tipo.value_counts(normalize=True).mul(100).round(1).head(6).to_frame("%"))  # % de referencias por tipo de documento (artículo, libro, informe, etc.)
print("Campos de conocimiento:")  # encabezado
display(evidencia.campo.value_counts(normalize=True).mul(100).round(1).head(8).to_frame("%"))  # % de referencias por campo de conocimiento (los 8 más frecuentes)
print("Revistas más citadas:")  # encabezado
evidencia.revista.value_counts().head(10).to_frame("citas")  # las 10 revistas de donde provienen más referencias citadas por la FAO

# %% [markdown]
# **Participación de América Latina.** ¿Qué parte de la evidencia citada por la FAO tiene al menos un autor de cada país del estudio? Es una medida directa de *uptake* regional.

# %%
ev = evidencia.drop_duplicates(["informe", "doi"])  # una fila por combinación informe-DOI (evita contar varias veces la misma referencia citada por un mismo informe)
part_pais = pd.Series({PAISES[p]: ev.paises.apply(lambda l: p in l).mean() * 100 for p in PAISES}).round(2)  # % de referencias con al menos un autor de cada país del estudio
part_pais["Algún país de ALC (de los 6)"] = ev.paises.apply(lambda l: bool(set(l) & set(PAISES))).mean() * 100  # % de referencias con al menos un autor de cualquiera de los seis países
part_pais["Estados Unidos (referencia)"] = ev.paises.apply(lambda l: "US" in l).mean() * 100  # % con autor de Estados Unidos, como punto de comparación
part_pais.round(1).sort_values(ascending=False).to_frame("% de referencias con autor del país")  # muestra la tabla ordenada de mayor a menor participación

# %%
co_en_fao = ev[ev.paises.apply(lambda l: "CO" in l)]  # referencias (DOI únicos por informe) con al menos un autor de Colombia
print(f"Referencias con autoría colombiana en informes insignia de la FAO: {co_en_fao.doi.nunique()}")  # cuántos DOI distintos cumplen esa condición
co_en_fao.groupby(["doi", "titulo", "anio"]).informe.apply(lambda s: "; ".join(sorted(set(s)))).reset_index().head(12)  # por cada referencia, en qué informe(s) de la FAO aparece citada

# %% [markdown]
# **Cruce con el corpus.** Los artículos del corpus que aparecen en informes de la FAO son trazas concretas de *atribución*: el capítulo 6 los usa como evidencia en un análisis de contribución.
#
# `evidencia` y `enlaces` solo existían en memoria hasta este punto. Aquí, por primera vez, se guardan en disco: las trazas con el corpus en `datos/procesados/trazas_fao.parquet`, los enlaces ciencia-política de la sección 1 en `datos/procesados/enlaces_politica.parquet`, y toda la evidencia emparejada en `datos/salidas/evidencia_fao_insignia.csv`.

# %%
trazas = evidencia[evidencia.work_id.isin(corpus)].drop_duplicates(["informe", "work_id"])  # de toda la evidencia citada por la FAO, solo las obras que pertenecen al corpus del estudio
print(f"Artículos del corpus citados en informes insignia de la FAO: {trazas.work_id.nunique()}")  # cuántos artículos distintos del corpus aparecen citados
trazas.to_parquet(PROCESADOS / "trazas_fao.parquet", index=False)  # guarda estas trazas en disco (datos/procesados/): el capítulo 6 las retoma como evidencia de atribución
enlaces.to_parquet(PROCESADOS / "enlaces_politica.parquet", index=False)  # guarda también la tabla de enlaces ciencia-política de la sección 1
evidencia.drop(columns="paises").assign(paises=evidencia.paises.str.join(";")).to_csv(SALIDAS / "evidencia_fao_insignia.csv", index=False)  # guarda toda la evidencia emparejada como CSV en datos/salidas/ (la lista de países se pasa a texto separado por ";" para que el CSV sea legible)
trazas[["anio_informe", "informe", "titulo", "anio"]].sort_values("anio_informe").head(15)  # muestra algunas de esas trazas, ordenadas por año del informe

# %% [markdown]
# :::{warning}
# **Limitaciones (para el informe técnico).** (1) Solo se capturan referencias **con DOI**: los informes de la FAO citan mucha literatura gris sin DOI, que queda fuera. (2) La extracción desde PDF pierde DOI partidos en dos líneas o pegados a otro texto; la tasa de emparejamiento lo cuantifica. Una primera versión de este cuaderno unía todas las líneas partidas y la tasa cayó por debajo del 30 %: la verificación lo detectó. (3) Una cita no prueba influencia: el artículo pudo citarse como contexto. Por eso el capítulo 6 combina estas trazas con evidencia cualitativa (*process tracing*). Overton tiene los mismos límites, a mayor escala.
# :::
#
# ## 3. Altmetría abierta: menciones en Wikipedia
#
# Wikipedia es una de las fuentes que Altmetric agrega y es de acceso libre. Para los 100 artículos más citados del corpus se busca su DOI en el código fuente de los artículos de Wikipedia en inglés y español. La API de Wikimedia limita la frecuencia de consultas: el código espera entre llamadas y guarda cada resultado.
#
# Esta sección parte de `obras` y `enlaces`, ya disponibles en memoria. Cada DOI consultado a Wikipedia se guarda de inmediato en `datos/crudos/wikipedia_menciones.json`: si el cuaderno se interrumpe, al volver a correrlo no se repiten las consultas ya resueltas. El resultado final (`muestra`) no se persiste en disco; solo alimenta el gráfico y la tabla de esta sección.

# %%
ARCHIVO_WIKI = CRUDOS / "wikipedia_menciones.json"  # archivo de caché (datos/crudos/) con los resultados ya consultados a Wikipedia, por DOI
cache_wiki = json.loads(ARCHIVO_WIKI.read_text()) if ARCHIVO_WIKI.exists() else {}  # carga la caché si existe; si no, empieza con un diccionario vacío

def menciones_wikipedia(doi, idiomas=("en", "es")):
    """Cuenta páginas de Wikipedia que contienen el DOI. Respeta los límites de Wikimedia:
    una consulta cada 1,5 s, reintentos con Retry-After y caché persistente tras cada DOI."""
    if doi in cache_wiki:  # si este DOI ya se consultó antes
        return cache_wiki[doi]  # devuelve el resultado guardado, sin volver a llamar a la API
    total = {}  # diccionario con el número de páginas encontradas por idioma
    for lang in idiomas:  # recorre cada idioma de Wikipedia a consultar (inglés, español)
        for intento in range(4):  # hasta 4 intentos por si la API responde con error o límite de tasa
            r = requests.get(f"https://{lang}.wikipedia.org/w/api.php",
                             params={"action": "query", "list": "search", "srsearch": f'insource:"{doi}"',
                                     "format": "json", "srlimit": 1, "srnamespace": 0, "maxlag": 5},
                             headers={"User-Agent": "libro-cienciometria/0.1 (uso académico)"}, timeout=30)  # busca páginas cuyo código fuente contenga el DOI
            time.sleep(1.5)  # pausa obligatoria entre llamadas, para no exceder el límite de la API de Wikimedia
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("application/json"):  # si la respuesta llegó bien
                total[lang] = r.json().get("query", {}).get("searchinfo", {}).get("totalhits", 0)  # guarda el número total de páginas que contienen el DOI
                break  # no hace falta reintentar, pasa al siguiente idioma
            time.sleep(int(r.headers.get("Retry-After", 30)))  # si falló, espera el tiempo indicado por la API (o 30 s por defecto) antes de reintentar
        else:
            return {l: np.nan for l in idiomas}  # sin respuesta: no se guarda en caché, se reintenta otro día
    cache_wiki[doi] = total  # guarda el resultado de este DOI en la caché en memoria
    ARCHIVO_WIKI.write_text(json.dumps(cache_wiki))  # y lo persiste de inmediato en disco, por si el proceso se interrumpe
    return total

muestra = obras.dropna(subset=["doi"]).nlargest(100, "citas").copy()  # los 100 artículos más citados del corpus, que sí tienen DOI
muestra["doi_c"] = muestra.doi.str.replace("https://doi.org/", "", regex=False)  # DOI sin el prefijo de URL, para buscarlo en Wikipedia
wiki = pd.DataFrame([menciones_wikipedia(d) for d in muestra.doi_c], index=muestra.index)  # consulta Wikipedia (o la caché) para cada uno de esos DOI
muestra = muestra.join(wiki)  # agrega las columnas "en" y "es" con el número de páginas encontradas en cada idioma
verificar(wiki.notna().all(axis=1).mean() > 0.8, "Wikipedia respondió para más del 80 % de los DOI")  # falla si la API no respondió para una proporción demasiado alta de DOI
muestra["wikipedia"] = muestra[["en", "es"]].sum(axis=1)  # total de menciones en Wikipedia, sumando los dos idiomas
muestra["citado_en_politica"] = muestra.work_id.isin(enlaces.citado)  # marca si el artículo también está citado en informes/organismos de política (sección 1)
rho, p = spearmanr(muestra.citas, muestra.wikipedia)  # correlación de Spearman entre citas académicas y menciones en Wikipedia
print(f"Artículos con al menos una mención en Wikipedia: {(muestra.wikipedia > 0).mean():.0%}")  # % de los 100 artículos con al menos una mención
print(f"Correlación de Spearman citas–menciones: ρ = {rho:.2f} (p = {p:.3f})")  # reporta el coeficiente y su significancia

# %%
fig = px.scatter(muestra, x="citas", y="wikipedia", color="citado_en_politica", log_x=True, hover_name="titulo",  # dispersión: citas (eje log) vs. menciones en Wikipedia, coloreado por si el artículo está citado en política
                 color_discrete_map={True: "#257de0", False: "#f47230"},  # color fijo para cada categoría (citado / no citado en política)
                 labels={"citas": "Citas académicas (escala log)", "wikipedia": "Páginas de Wikipedia que lo citan",
                         "citado_en_politica": "Citado en informes"},  # etiquetas en español para los ejes y la leyenda
                 title="Atención académica y atención en Wikipedia (100 artículos más citados)")
fig.update_traces(marker=dict(size=9, line=dict(width=1, color="#ffffff")))  # agranda los puntos y les pone borde blanco, para que se distingan mejor
nota(fig, "Fuente: OpenAlex (CC0) y API de búsqueda de Wikipedia (en, es).").show()  # agrega la nota de fuente al pie del gráfico y lo muestra
muestra.nlargest(8, "wikipedia")[["titulo", "anio", "citas", "wikipedia", "en", "es"]]  # los 8 artículos con más menciones en Wikipedia, con su detalle por idioma

# %% [markdown]
# Una correlación moderada es lo esperable: las altmetrías miden **otra dimensión** del impacto (atención pública), no calidad. Por eso se reportan al lado de las citas, nunca sumadas a ellas.
#
# ## 4. Opcional: Dimensions y Overton con licencia
#
# Con licencia institucional, estas fuentes enriquecen el análisis anterior. La celda solo corre si se activan las variables de entorno correspondientes; lo descargado va a `datos/privados/`, fuera de git, porque sus términos no permiten redistribuir.
#
# - **Dimensions Metrics API** (`metrics-api.dimensions.ai/doi/<doi>`): devuelve citas, *Relative Citation Ratio* y *Field Citation Ratio*. Es gratuita solo para organizaciones registradas.
# - **Overton API** (`app.overton.io/documents.php?...&api_key=`): documentos de política que citan un DOI.

# %%
import os  # para leer variables de entorno
from cienciometria import PRIVADOS  # ruta de datos/privados/ (fuera de git, por las licencias de Dimensions/Overton)
if os.environ.get("DIMENSIONS_REGISTRADO") == "1":  # solo corre si esa variable de entorno indica una cuenta registrada en Dimensions
    dim = {d: requests.get(f"https://metrics-api.dimensions.ai/doi/{d}", timeout=30).json() for d in muestra.doi_c.head(20)}  # consulta las métricas de Dimensions para los primeros 20 DOI de la muestra
    (PRIVADOS / "dimensions_metrics.json").write_text(json.dumps(dim))  # guarda la respuesta en datos/privados/ (no se sube a git)
    print(pd.DataFrame(dim).T[["times_cited", "relative_citation_ratio", "field_citation_ratio"]])  # muestra citas, Relative Citation Ratio y Field Citation Ratio
elif os.environ.get("OVERTON_API_KEY"):  # si en cambio hay una clave de Overton configurada
    print("Consulta a Overton: implementar con la documentación de la API de su institución.")  # aquí solo se deja la indicación, porque cada institución tiene su propio acceso
else:
    print("Sin licencias de Dimensions u Overton configuradas: se omite.")  # si no hay ninguna de las dos, no intenta llamar a ninguna API

# %% [markdown]
# ## Ejercicios
#
# 1. **Más organismos.** Agrega a `PREFIJOS` los de CGIAR (`10.1016/j.gfs` no sirve: es una revista; busca el del repositorio CGSpace) y del BID (`10.18235`). ¿Cambia el ranking de *uptake*?
# 2. **Otro informe.** Aplica el método Overton a un documento de política colombiano (por ejemplo, un CONPES o el Plan Nacional de Desarrollo en PDF). ¿Qué porcentaje de sus referencias tiene DOI? ¿Qué te dice eso de los límites de Overton en América Latina?
# 3. **Desfase.** Grafica la distribución del desfase entre publicación y primera cita en política. ¿Es distinto para artículos de acceso abierto?
# 4. **Atención social.** Repite el análisis de Wikipedia con los 100 artículos más recientes en vez de los más citados. ¿Qué observas?

# %% [markdown]
# ## Lecturas y recursos
#
# - Szomszor y Adie [@szomszor2022] describen Overton, la base de citas en documentos de política que este capítulo replica con datos abiertos.
# - Bornmann [@bornmann2013] revisa cómo se ha medido el impacto social de la investigación.
# - Priem y colaboradores [@priem2010], el manifiesto de las altmétricas.
# - Weiss [@weiss1979] distingue los muchos significados de «usar» la investigación en la política.
#
# ## Conclusiones
#
# 1. **La ciencia sí llega a documentos de política.** 1.323 informes y documentos de organismos citan el corpus, con 1.913 enlaces, y 637 artículos (13,7 %) tienen al menos una cita de ese tipo.
# 2. **Colombia es el país con más uso relativo.** El 23,9 % de sus artículos se cita en informes, seguido de Perú (22,3 %) y México (15,9 %).
# 3. **Lo que se cita tiene más impacto académico.** El FWCI mediano de los artículos citados en política es 6,33, frente a 1,33 de los demás.
# 4. **En los informes insignia de la FAO, América Latina pesa poco.** De 1.876 DOI únicos extraídos de 23 informes (95 % emparejados en OpenAlex), el 10,8 % tiene algún autor de los seis países; Estados Unidos aparece en el 44,1 % y Colombia en el 2,1 % (36 referencias). Solo 23 artículos del corpus están citados en esos informes.
# 5. **La atención en Wikipedia es otra cosa.** El 28 % de los 100 artículos más citados aparece en Wikipedia, y la correlación entre citas y menciones es baja y no significativa (ρ = 0,16; p = 0,11).
