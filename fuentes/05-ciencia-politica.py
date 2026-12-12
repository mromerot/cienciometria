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
# :::{admonition} Qué entrena este capítulo
# :class: tip
# - **Analista 2 (STI Data Analytics, Big Data and AI Specialist):** *Use Overton and similar tools to map linkages between scientific publications and policy documents*; *Apply Altmetrics … to assess the societal reach*; *Hands-on experience with … Overton, Dimensions, Altmetrics*.
# - **Analista 1 (STI Policy Analysis Specialist):** *Familiarity with policy intelligence platforms such as Overton, Dimensions … for tracking policy citations*; *identification and documentation of linkages between specific STI outputs … and observable policy change*.
# :::
#
# Overton, Altmetric y Dimensions son de pago. Este capítulo **reproduce su lógica con fuentes abiertas**, lo que sirve para dos cosas: entender qué hay detrás de sus indicadores (y sus sesgos) y tener un plan B cuando no hay licencia.
#
# **Qué vas a practicar.**
# 1. Detectar citas a la producción científica desde **informes y organismos de política** (OpenAlex).
# 2. Replicar el método de **Overton**: descargar informes de política, extraer sus referencias y emparejarlas con una base bibliográfica.
# 3. Calcular indicadores de **uptake en política**: tasa de citación en política, desfase temporal, qué revistas y países alimentan la política.
# 4. Medir **atención social** con menciones en Wikipedia y compararla con las citas académicas.
#
# :::{seealso} Lectura complementaria: la interfaz ciencia-política-sociedad
# Este capítulo y los dos siguientes miden cómo la ciencia llega a la política. El marco conceptual de ese tránsito (organizaciones puente, comunicación, diplomacia científica y confianza pública) está en [Interfaz ciencia-política-sociedad](https://mromerot.github.io/ciencia-tecnologia/interfaz-cps).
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
import gzip, json, re, time
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import requests
from pypdf import PdfReader
from scipy.stats import spearmanr
from cienciometria import PAISES, CRUDOS, PROCESADOS, SALIDAS, verificar
from cienciometria import openalex as oa
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota

obras = pd.read_parquet(PROCESADOS / "obras.parquet")
obra_pais = pd.read_parquet(PROCESADOS / "obra_pais.parquet")
autorias = pd.read_parquet(PROCESADOS / "autorias.parquet")
corpus = set(obras.work_id)

# %% [markdown]
# ## 1. Citas desde informes y organismos de política (OpenAlex)
#
# OpenAlex no tiene una categoría «documento de política», pero permite aproximarla con dos filtros sobre las obras que **citan** el corpus:
#
# - `type:report`: informes técnicos, documentos de trabajo, literatura gris;
# - `doi_starts_with`: prefijos DOI de organismos de política — FAO (`10.4060`), Banco Mundial (`10.1596`), IFPRI (`10.2499`) y OCDE (`10.1787`).
#
# El filtro `cites:` acepta hasta 100 identificadores unidos con `|`, así que el corpus se recorre en lotes.

# %%
PREFIJOS = {"10.4060": "FAO", "10.1596": "Banco Mundial", "10.2499": "IFPRI", "10.1787": "OCDE"}
citantes = {}
ids = sorted(corpus)
for lote in oa.en_lotes(ids, 100):
    base = "cites:" + "|".join(lote)
    for nombre, filtro in [("informes", base + ",type:report"),
                           ("organismos", base + ",doi_starts_with:" + "|".join(PREFIJOS))]:
        for r in oa.descargar("works", f"citantes_{nombre}", filtro,
                              select=["id", "doi", "title", "publication_year", "type", "referenced_works",
                                      "authorships", "primary_location"]):
            citantes[r["id"]] = r
print(f"Documentos citantes (informes u organismos de política): {len(citantes)}")

# %%
def organizacion(r):
    doi = (r.get("doi") or "").replace("https://doi.org/", "")
    for p, n in PREFIJOS.items():
        if doi.startswith(p):
            return n
    insts = [i for a in r.get("authorships") or [] for i in a.get("institutions") or []]
    gob = [i for i in insts if i.get("type") == "government"]
    if gob:
        return "Gobierno: " + (gob[0].get("country_code") or "?")
    fuente = ((r.get("primary_location") or {}).get("source") or {}).get("display_name")
    return fuente or "Otro / repositorio"

enlaces = []
for r in citantes.values():
    citados = {oa.id_corto(x) for x in r.get("referenced_works") or []} & corpus
    for w in citados:
        enlaces.append({"citante": oa.id_corto(r["id"]), "citado": w, "anio_citante": r.get("publication_year"),
                        "organizacion": organizacion(r), "titulo_citante": r.get("title")})
enlaces = pd.DataFrame(enlaces)
enlaces["es_organismo"] = enlaces.organizacion.isin(PREFIJOS.values()) | enlaces.organizacion.str.startswith("Gobierno")
print(f"Enlaces ciencia → documento: {len(enlaces)} | artículos del corpus citados: {enlaces.citado.nunique()}")
enlaces.organizacion.value_counts().head(12).to_frame("citas")

# %% [markdown]
# ### Indicadores de *uptake* por país
#
# - **Tasa de citación en política:** % de artículos del país con al menos una cita desde un informe u organismo de política.
# - **Desfase:** años entre la publicación del artículo y su primera cita en un documento de política.

# %%
citados = enlaces.merge(obras[["work_id", "anio"]], left_on="citado", right_on="work_id")
citados["desfase"] = citados.anio_citante - citados.anio
primera = citados.groupby("citado").desfase.min()
x = obra_pais.merge(obras[["work_id", "fwci"]])
x["citado_en_politica"] = x.work_id.isin(enlaces.citado)
x["citado_por_organismo"] = x.work_id.isin(enlaces[enlaces.es_organismo].citado)
x["nombre"] = x.pais.map(PAISES)
uptake = x.groupby("nombre").agg(artículos=("work_id", "size"),
                                 pct_citado_informes=("citado_en_politica", "mean"),
                                 pct_citado_organismos=("citado_por_organismo", "mean"))
uptake[["pct_citado_informes", "pct_citado_organismos"]] *= 100
uptake["desfase_mediano_años"] = x[x.citado_en_politica].assign(d=lambda d: d.work_id.map(primera)).groupby("nombre").d.median()
uptake.round(1).sort_values("pct_citado_informes", ascending=False)

# %% [markdown]
# ¿El impacto académico predice el uso en política? Se compara el FWCI de artículos citados y no citados en documentos de política.

# %%
x.groupby("citado_en_politica").fwci.describe()[["count", "25%", "50%", "75%"]].round(2)

# %% [markdown]
# ## 2. Réplica del método Overton con informes insignia de la FAO
#
# Overton descarga documentos de política, extrae sus referencias y las empareja con bases bibliográficas. Lo hacemos con los informes insignia de la FAO publicados desde 2020 (*The State of …*). Primero se buscan en OpenAlex por prefijo DOI y título; el código DOI (`cc0639en`, por ejemplo) da la ruta del PDF en `fao.org/3/`.

# %%
insignia = oa.descargar("works", "fao_insignia",
                        "doi_starts_with:10.4060,publication_year:2020-2025,title.search:\"The State of\"",
                        select=["id", "doi", "title", "publication_year"])
insignia = pd.DataFrame(insignia)
insignia["codigo"] = insignia.doi.str.extract(r"10\.4060/([a-z]{2}\d{4}en)$", expand=False)
insignia = insignia.dropna(subset=["codigo"])
insignia = insignia[insignia.title.str.match(r"^The State of (Food|the World|World Fisheries|Agricultural Commodity|the World's Forests)", na=False)]
insignia = insignia[~insignia.title.str.contains("In Brief|In brief|Summary|summary", na=False)].drop_duplicates("title")
print(f"Informes insignia encontrados: {len(insignia)}")
insignia.to_parquet(PROCESADOS / "fao_insignia.parquet", index=False)
insignia[["publication_year", "title", "codigo"]].sort_values("publication_year")

# %%
DIR_PDF = CRUDOS / "pdf_fao"
DIR_PDF.mkdir(exist_ok=True)

def texto_pdf(codigo):
    """Descarga el PDF (una sola vez) y devuelve su texto, también en caché."""
    cache = DIR_PDF / f"{codigo}.txt.gz"
    if cache.exists():
        return gzip.open(cache, "rt").read()
    pdf = DIR_PDF / f"{codigo}.pdf"
    if not pdf.exists():
        r = requests.get(f"https://www.fao.org/3/{codigo}/{codigo}.pdf", timeout=180,
                         headers={"User-Agent": "libro-cienciometria/0.1"})
        if r.status_code != 200 or not r.headers.get("content-type", "").startswith("application/pdf"):
            return ""
        pdf.write_bytes(r.content)
        time.sleep(1)
    paginas = []
    for pag in PdfReader(pdf).pages:
        try:
            paginas.append(pag.extract_text() or "")
        except Exception:  # páginas con gráficos muy complejos: se omiten (se cuentan como pérdida)
            paginas.append("")
    texto = "\n".join(paginas)
    with gzip.open(cache, "wt") as f:
        f.write(texto)
    return texto

RE_DOI = re.compile(r"10\.\d{4,9}/[A-Za-z0-9._()/:\-\[\]+%]+")  # solo caracteres válidos (ASCII); excluye «|» de los pies de página

def dois_en(texto):
    """Extrae DOI de un texto de PDF. Solo une líneas cuando el corte es evidente (termina en - / .):
    unir siempre pega números de nota o apellidos al DOI y arruina el emparejamiento."""
    t = re.sub(r"(10\.\d{4,9}/\S*[-/.])\n(\S+)", r"\1\2", texto)
    salida = set()
    for d in RE_DOI.findall(t):
        d = d.rstrip(".)]:-")
        if d.count(")") > d.count("("):              # «…0605-9).11»: residuo tras un paréntesis de cierre
            d = d[:d.index(")")] if d.index(")") > d.find("(") else d
        d = re.sub(r"/(full|abstract|pdf|html|epdf)$", "", d, flags=re.I)
        salida.add(d.lower())
    return salida

refs_fao = []
for f in insignia.itertuples():
    t = texto_pdf(f.codigo)
    for d in dois_en(t):
        refs_fao.append({"informe": f.title, "anio_informe": f.publication_year, "codigo": f.codigo, "doi": d})
refs_fao = pd.DataFrame(refs_fao)
refs_fao = refs_fao[~refs_fao.doi.str.startswith("10.4060")]  # se excluyen autocitas y enlaces a figuras de la propia FAO
print(f"DOI extraídos de {refs_fao.informe.nunique()} informes: {len(refs_fao)} (únicos: {refs_fao.doi.nunique()})")

# %% [markdown]
# Ahora se emparejan los DOI con OpenAlex en lotes de 50 (filtro `doi:a|b|…`). Los DOI que no se encuentran suelen estar mal extraídos del PDF: la **tasa de emparejamiento** es un indicador de calidad que debe reportarse.

# %%
unicos = sorted(refs_fao.doi.unique())
verificar(not any("|" in d or "," in d for d in unicos), "ningún DOI contiene separadores que rompan el filtro de la API")
meta = []
for lote in oa.en_lotes(unicos, 50):
    meta += oa.descargar("works", "fao_refs", "doi:" + "|".join(lote),
                         select=["id", "doi", "title", "publication_year", "type", "authorships",
                                 "primary_location", "primary_topic", "cited_by_count"])
emparejados = pd.DataFrame([{
    "doi": (m.get("doi") or "").replace("https://doi.org/", "").lower(), "work_id": oa.id_corto(m["id"]),
    "titulo": m["title"], "anio": m["publication_year"], "tipo": m["type"],
    "revista": ((m.get("primary_location") or {}).get("source") or {}).get("display_name"),
    "campo": ((m.get("primary_topic") or {}).get("field") or {}).get("display_name"),
    "paises": sorted({i.get("country_code") for a in m["authorships"] for i in a.get("institutions") or [] if i.get("country_code")}),
} for m in meta])
# Control: solo se aceptan los DOI pedidos (un filtro mal formado devuelve obras que no se pidieron)
emparejados = emparejados[emparejados.doi.isin(unicos)].drop_duplicates("doi")
tasa = len(emparejados) / len(unicos)
print(f"Emparejados en OpenAlex: {len(emparejados)} de {len(unicos)} ({tasa:.0%})")
verificar(0.6 < tasa <= 1, "la mayoría de los DOI extraídos existe en OpenAlex (y la tasa es una proporción válida)")
evidencia = refs_fao.merge(emparejados, on="doi")

# %% [markdown]
# ### ¿Qué ciencia usa la FAO en sus informes insignia?

# %%
print("Tipos de documento citados:")
display(evidencia.tipo.value_counts(normalize=True).mul(100).round(1).head(6).to_frame("%"))
print("Campos de conocimiento:")
display(evidencia.campo.value_counts(normalize=True).mul(100).round(1).head(8).to_frame("%"))
print("Revistas más citadas:")
evidencia.revista.value_counts().head(10).to_frame("citas")

# %% [markdown]
# **Participación de América Latina.** ¿Qué parte de la evidencia citada por la FAO tiene al menos un autor de cada país del estudio? Es una medida directa de *uptake* regional.

# %%
ev = evidencia.drop_duplicates(["informe", "doi"])
part_pais = pd.Series({PAISES[p]: ev.paises.apply(lambda l: p in l).mean() * 100 for p in PAISES}).round(2)
part_pais["Algún país de ALC (de los 6)"] = ev.paises.apply(lambda l: bool(set(l) & set(PAISES))).mean() * 100
part_pais["Estados Unidos (referencia)"] = ev.paises.apply(lambda l: "US" in l).mean() * 100
part_pais.round(1).sort_values(ascending=False).to_frame("% de referencias con autor del país")

# %%
co_en_fao = ev[ev.paises.apply(lambda l: "CO" in l)]
print(f"Referencias con autoría colombiana en informes insignia de la FAO: {co_en_fao.doi.nunique()}")
co_en_fao.groupby(["doi", "titulo", "anio"]).informe.apply(lambda s: "; ".join(sorted(set(s)))).reset_index().head(12)

# %% [markdown]
# **Cruce con el corpus.** Los artículos del corpus que aparecen en informes de la FAO son trazas concretas de *atribución*: el capítulo 6 los usa como evidencia en un análisis de contribución.

# %%
trazas = evidencia[evidencia.work_id.isin(corpus)].drop_duplicates(["informe", "work_id"])
print(f"Artículos del corpus citados en informes insignia de la FAO: {trazas.work_id.nunique()}")
trazas.to_parquet(PROCESADOS / "trazas_fao.parquet", index=False)
enlaces.to_parquet(PROCESADOS / "enlaces_politica.parquet", index=False)
evidencia.drop(columns="paises").assign(paises=evidencia.paises.str.join(";")).to_csv(SALIDAS / "evidencia_fao_insignia.csv", index=False)
trazas[["anio_informe", "informe", "titulo", "anio"]].sort_values("anio_informe").head(15)

# %% [markdown]
# :::{warning}
# **Limitaciones (para el informe técnico).** (1) Solo se capturan referencias **con DOI**: los informes de la FAO citan mucha literatura gris sin DOI, que queda fuera. (2) La extracción desde PDF pierde DOI partidos en dos líneas o pegados a otro texto; la tasa de emparejamiento lo cuantifica. Una primera versión de este cuaderno unía todas las líneas partidas y la tasa cayó por debajo del 30 %: la verificación lo detectó. (3) Una cita no prueba influencia: el artículo pudo citarse como contexto. Por eso el capítulo 6 combina estas trazas con evidencia cualitativa (*process tracing*). Overton tiene los mismos límites, a mayor escala.
# :::
#
# ## 3. Altmetría abierta: menciones en Wikipedia
#
# Wikipedia es una de las fuentes que Altmetric agrega y es de acceso libre. Para los 100 artículos más citados del corpus se busca su DOI en el código fuente de los artículos de Wikipedia en inglés y español. La API de Wikimedia limita la frecuencia de consultas: el código espera entre llamadas y guarda cada resultado.
#
# :::{seealso} Lectura complementaria: más allá de los artículos
# El software también es producción científica. [Código abierto y riesgo de desastres: qué mide GitHub sobre la innovación](https://mromerot.github.io/ciencia-tecnologia/github-innovacion-grd) es un estudio de caso con los indicadores de innovación basados en GitHub (Global Innovation Index, OpenSSF Criticality Score) y un inventario de 413 repositorios colombianos sobre desastres y clima.
# :::

# %%
ARCHIVO_WIKI = CRUDOS / "wikipedia_menciones.json"
cache_wiki = json.loads(ARCHIVO_WIKI.read_text()) if ARCHIVO_WIKI.exists() else {}

def menciones_wikipedia(doi, idiomas=("en", "es")):
    """Cuenta páginas de Wikipedia que contienen el DOI. Respeta los límites de Wikimedia:
    una consulta cada 1,5 s, reintentos con Retry-After y caché persistente tras cada DOI."""
    if doi in cache_wiki:
        return cache_wiki[doi]
    total = {}
    for lang in idiomas:
        for intento in range(4):
            r = requests.get(f"https://{lang}.wikipedia.org/w/api.php",
                             params={"action": "query", "list": "search", "srsearch": f'insource:"{doi}"',
                                     "format": "json", "srlimit": 1, "srnamespace": 0, "maxlag": 5},
                             headers={"User-Agent": "libro-cienciometria/0.1 (uso académico)"}, timeout=30)
            time.sleep(1.5)
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("application/json"):
                total[lang] = r.json().get("query", {}).get("searchinfo", {}).get("totalhits", 0)
                break
            time.sleep(int(r.headers.get("Retry-After", 30)))
        else:
            return {l: np.nan for l in idiomas}  # sin respuesta: no se guarda en caché, se reintenta otro día
    cache_wiki[doi] = total
    ARCHIVO_WIKI.write_text(json.dumps(cache_wiki))
    return total

muestra = obras.dropna(subset=["doi"]).nlargest(100, "citas").copy()
muestra["doi_c"] = muestra.doi.str.replace("https://doi.org/", "", regex=False)
wiki = pd.DataFrame([menciones_wikipedia(d) for d in muestra.doi_c], index=muestra.index)
muestra = muestra.join(wiki)
verificar(wiki.notna().all(axis=1).mean() > 0.8, "Wikipedia respondió para más del 80 % de los DOI")
muestra["wikipedia"] = muestra[["en", "es"]].sum(axis=1)
muestra["citado_en_politica"] = muestra.work_id.isin(enlaces.citado)
rho, p = spearmanr(muestra.citas, muestra.wikipedia)
print(f"Artículos con al menos una mención en Wikipedia: {(muestra.wikipedia > 0).mean():.0%}")
print(f"Correlación de Spearman citas–menciones: ρ = {rho:.2f} (p = {p:.3f})")

# %%
fig = px.scatter(muestra, x="citas", y="wikipedia", color="citado_en_politica", log_x=True, hover_name="titulo",
                 color_discrete_map={True: "#257de0", False: "#f47230"},
                 labels={"citas": "Citas académicas (escala log)", "wikipedia": "Páginas de Wikipedia que lo citan",
                         "citado_en_politica": "Citado en informes"},
                 title="Atención académica y atención en Wikipedia (100 artículos más citados)")
fig.update_traces(marker=dict(size=9, line=dict(width=1, color="#ffffff")))
nota(fig, "Fuente: OpenAlex (CC0) y API de búsqueda de Wikipedia (en, es).").show()
muestra.nlargest(8, "wikipedia")[["titulo", "anio", "citas", "wikipedia", "en", "es"]]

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
import os
from cienciometria import PRIVADOS
if os.environ.get("DIMENSIONS_REGISTRADO") == "1":
    dim = {d: requests.get(f"https://metrics-api.dimensions.ai/doi/{d}", timeout=30).json() for d in muestra.doi_c.head(20)}
    (PRIVADOS / "dimensions_metrics.json").write_text(json.dumps(dim))
    print(pd.DataFrame(dim).T[["times_cited", "relative_citation_ratio", "field_citation_ratio"]])
elif os.environ.get("OVERTON_API_KEY"):
    print("Consulta a Overton: implementar con la documentación de la API de su institución.")
else:
    print("Sin licencias de Dimensions u Overton configuradas: se omite.")

# %% [markdown]
# ## Ejercicios
#
# 1. **Más organismos.** Agrega a `PREFIJOS` los de CGIAR (`10.1016/j.gfs` no sirve: es una revista; busca el del repositorio CGSpace) y del BID (`10.18235`). ¿Cambia el ranking de *uptake*?
# 2. **Otro informe.** Aplica el método Overton a un documento de política colombiano (por ejemplo, un CONPES o el Plan Nacional de Desarrollo en PDF). ¿Qué porcentaje de sus referencias tiene DOI? ¿Qué te dice eso de los límites de Overton en América Latina?
# 3. **Desfase.** Grafica la distribución del desfase entre publicación y primera cita en política. ¿Es distinto para artículos de acceso abierto?
# 4. **Atención social.** Repite el análisis de Wikipedia con los 100 artículos más recientes en vez de los más citados. ¿Qué observas?
