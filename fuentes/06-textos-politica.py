# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Capítulo 6. Análisis de documentos de política a escala"
# short_title: "6. Documentos de política a escala"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/capitulos/06-textos-politica.ipynb)
#
# :::{admonition} Qué entrena este capítulo
# :class: tip
# - **Analista 1 (STI Policy Analysis Specialist):** *computational text analysis using Python or R (quanteda, tm, spaCy) for large-scale policy document analysis*; *discourse analysis, stakeholder analysis*; *NVivo or ATLAS.ti*; *Map policy actor networks*; *track the uptake of science-based recommendations*; *FAOLEX*.
# - **Analista 2 (STI Data Analytics, Big Data and AI Specialist):** *extract insights from large unstructured text corpora*.
# :::
#
# **Corpus.** Los informes insignia de la FAO 2020–2025 descargados en el capítulo 5 (SOFI, SOFA, SOFO, SOFIA, SOCO y sus ediciones regionales), divididos en **segmentos** de pocas oraciones. Es la unidad típica de codificación en NVivo o ATLAS.ti.
#
# **Qué vas a practicar.**
# 1. Segmentar y limpiar texto extraído de PDF.
# 2. Hacer **análisis de marcos discursivos** con un libro de códigos explícito, y medir su evolución.
# 3. Preparar la **codificación cualitativa** y medir el acuerdo entre codificadores (κ de Cohen).
# 4. Extraer **actores** con reconocimiento de entidades (spaCy) y construir una **red de actores** de política.
# 5. Medir la **difusión de conceptos científicos** hacia la política y el desfase temporal.
# 6. Proponer **vínculos candidatos** entre artículos científicos y pasajes de política por similitud textual.
#
# **El flujo del capítulo.** Los puntos recorren el camino de los datos; cada caja indica la sección (§) donde se trabaja.
#
# :::{iframe} https://mromerot.github.io/cienciometria/flujo-06-textos-politica.html
# :class: flujo flujo-565
# :title: Flujo de trabajo animado del capítulo 6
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
import gzip, re, itertools
import numpy as np
import pandas as pd
import networkx as nx
import plotly.express as px
import spacy
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import cohen_kappa_score
from sklearn.metrics.pairwise import linear_kernel
from cienciometria import CRUDOS, PROCESADOS, SALIDAS, verificar
from cienciometria import openalex as oa
from cienciometria.fao import texto_pdf
from cienciometria.graficos import CATEGORICA, nota

insignia = pd.read_parquet(PROCESADOS / "fao_insignia.parquet")
insignia["serie"] = (insignia.title.str.replace(r"\s*\d{4}.*$", "", regex=True)
                     .str.replace(r"^The State of ", "", regex=True).str.strip(" :–-"))
print(f"{len(insignia)} informes; series: {insignia.serie.nunique()}")
insignia.groupby("serie").publication_year.agg(["count", "min", "max"])

# %% [markdown]
# ## 1. Segmentación
#
# El texto de un PDF llega con saltos de línea en cualquier parte, encabezados, notas al pie y listas de referencias. Se unen las líneas, se parte en oraciones y se agrupan de a cuatro. Se descartan los segmentos que parecen bibliografía (DOI, «et al.», muchos números).

# %%
def segmentos(texto, n=4):
    t = re.sub(r"-\n(?=[a-z])", "", texto)
    t = re.sub(r"\s*\n\s*", " ", t)
    oraciones = re.split(r"(?<=[.!?])\s+(?=[A-Z])", t)
    for i in range(0, len(oraciones), n):
        s = " ".join(oraciones[i:i + n]).strip()
        palabras = s.split()
        if len(palabras) < 40:
            continue
        ruido = len(re.findall(r"10\.\d{4,}/|et al\.|https?://|\(\d{4}\)", s))
        digitos = sum(c.isdigit() for c in s) / len(s)
        if ruido >= 2 or digitos > 0.12:
            continue
        yield s

filas = []
for f in insignia.itertuples():
    texto = texto_pdf(f.codigo)  # caché del capítulo 5; si falta (p. ej. en Colab), descarga el PDF
    if not texto:
        continue
    for k, s in enumerate(segmentos(texto)):
        filas.append({"codigo": f.codigo, "serie": f.serie, "anio": f.publication_year, "seg": k, "texto": s})
seg = pd.DataFrame(filas)
verificar(len(seg) > 3000, "el corpus tiene más de 3000 segmentos")
print(f"Segmentos: {len(seg):,} | palabras: {seg.texto.str.split().str.len().sum():,}")
seg.groupby("serie").size().sort_values(ascending=False).to_frame("segmentos")

# %% [markdown]
# ## 2. Marcos discursivos con un libro de códigos
#
# Un **marco** es la forma en que un documento define el problema y su solución. El libro de códigos fija, para cada marco, una definición y sus indicadores léxicos. Es transparente y auditable: cualquier persona puede revisar por qué un segmento quedó codificado.
#
# | Código | Definición operativa |
# |---|---|
# | PRODUCTIVIDAD | el problema se define como falta de producción o rendimiento |
# | NUTRICIÓN | dietas, malnutrición, asequibilidad de dietas saludables |
# | CLIMA_RESILIENCIA | choques climáticos, adaptación, resiliencia, emisiones |
# | MERCADOS_COMERCIO | precios, comercio, cadenas de valor, mercados |
# | PROTECCIÓN_SOCIAL | transferencias, redes de seguridad, pobreza, equidad |
# | CIENCIA_INNOVACIÓN | ciencia, investigación, evidencia, tecnología, innovación, datos |
# | GOBERNANZA | políticas, instituciones, coordinación, marcos legales, financiamiento público |

# %%
CODIGOS = {
    "PRODUCTIVIDAD": r"\b(?:productivity|yields?|output growth|intensification|production increase)\b",
    "NUTRICIÓN": r"\b(?:nutrition|malnutrition|healthy diets?|stunting|wasting|obesity|micronutrient|undernourish\w*)\b",
    "CLIMA_RESILIENCIA": r"\b(?:climate|resilien\w+|adaptation|emissions?|drought|extreme weather|shocks?)\b",
    "MERCADOS_COMERCIO": r"\b(?:trade|markets?|prices?|value chains?|exports?|imports?|commodit\w+)\b",
    "PROTECCIÓN_SOCIAL": r"\b(?:social protection|cash transfers?|safety nets?|poverty|inequalit\w+|vulnerable)\b",
    "CIENCIA_INNOVACIÓN": r"\b(?:science|scientific|research|evidence|innovation\w*|technolog\w+|digital|data)\b",
    "GOBERNANZA": r"\b(?:governance|polic(?:y|ies)|institutions?|legislation|regulat\w+|public expenditure|coordination)\b",
}
for c, patron in CODIGOS.items():
    seg[c] = seg.texto.str.contains(patron, case=False, regex=True)
marcos = seg.groupby("anio")[list(CODIGOS)].mean().mul(100).round(1)
marcos

# %%
m_largo = marcos.reset_index().melt("anio", var_name="marco", value_name="pct")
fig = px.line(m_largo, x="anio", y="pct", color="marco", markers=True, color_discrete_sequence=CATEGORICA,
              title="Presencia de cada marco en los informes insignia de la FAO (% de segmentos)",
              labels={"anio": "Año del informe", "pct": "% de segmentos", "marco": ""})
fig.update_traces(line_width=2, marker_size=8)
nota(fig, "Fuente: informes insignia de la FAO 2020–2025 (PDF), codificación por diccionario.").show()

# %% [markdown]
# **Coocurrencia de marcos.** ¿Con qué otros marcos aparece la ciencia? Si CIENCIA_INNOVACIÓN coocurre sobre todo con PRODUCTIVIDAD, el discurso enmarca la ciencia como herramienta productiva; si coocurre con NUTRICIÓN o GOBERNANZA, como insumo de política.

# %%
M = seg[list(CODIGOS)].astype(int)
cooc = (M.T @ M) / M.sum().values[:, None] * 100
cooc.round(0).astype(int)

# %% [markdown]
# ## 3. Codificación cualitativa y acuerdo entre codificadores
#
# El diccionario es un **primer codificador**. En un proyecto real, una persona codifica una muestra aleatoria con el mismo libro de códigos y se mide el acuerdo con el **κ de Cohen** (> 0,6 sustancial; > 0,8 casi perfecto). Si el acuerdo es bajo, se ajusta el diccionario o la definición, y se repite.
#
# Aquí se compara el diccionario con un **segundo codificador automático** (un clasificador entrenado sobre la mitad de los datos) para ilustrar el cálculo. La muestra para codificación humana se exporta con columnas vacías: es el ejercicio 1.

# %%
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

vec = TfidfVectorizer(min_df=3, stop_words="english", sublinear_tf=True)
Xs = vec.fit_transform(seg.texto)
kappas = {}
for c in CODIGOS:
    y = seg[c].astype(int)
    # el segundo codificador no ve las palabras del diccionario: obliga a aprender del contexto
    vocab_c = [i for t, i in vec.vocabulary_.items() if re.fullmatch(CODIGOS[c], t, flags=re.I)]
    Xc = Xs.copy().tolil(); Xc[:, vocab_c] = 0; Xc = Xc.tocsr()
    Xa, Xb, ya, yb = train_test_split(Xc, y, test_size=0.5, random_state=0, stratify=y)
    pred = LogisticRegression(class_weight="balanced", max_iter=2000).fit(Xa, ya).predict(Xb)
    kappas[c] = cohen_kappa_score(yb, pred)
pd.Series(kappas, name="κ de Cohen (diccionario vs. clasificador sin las palabras clave)").round(2).to_frame()

# %%
muestra = seg.sample(120, random_state=7)[["codigo", "serie", "anio", "seg", "texto"]]
for c in CODIGOS:
    muestra[f"humano_{c}"] = ""
muestra.to_csv(SALIDAS / "muestra_codificacion_humana.csv", index=False)

# Exportación para NVivo / ATLAS.ti: un .txt por informe + tabla de casos con atributos
dir_qda = SALIDAS / "qda"
dir_qda.mkdir(exist_ok=True)
for codigo, g in seg.groupby("codigo"):
    (dir_qda / f"{codigo}.txt").write_text("\n\n".join(g.texto), encoding="utf-8")
insignia[["codigo", "serie", "publication_year", "title"]].to_csv(dir_qda / "casos_atributos.csv", index=False)
seg.drop(columns="texto").to_csv(SALIDAS / "segmentos_codificados.csv", index=False)
print("Exportado:", len(list(dir_qda.glob('*.txt'))), "documentos .txt + casos_atributos.csv + muestra de 120 segmentos")

# %% [markdown]
# ## 4. Red de actores de política con spaCy
#
# El reconocimiento de entidades nombradas (NER) identifica organizaciones (`ORG`) y lugares (`GPE`). Dos actores se vinculan si se mencionan en el mismo segmento. El resultado es una **red de actores** que muestra quién aparece junto a quién en el discurso de política. Es un punto de partida para el análisis de actores (*stakeholder analysis*), no un sustituto: el NER se equivoca y la lista se revisa a mano.

# %%
nlp = spacy.load("en_core_web_sm", disable=["parser", "lemmatizer"])
NORMALIZA = {"the food and agriculture organization of the united nations": "FAO", "fao": "FAO",
             "the world bank": "World Bank", "world bank": "World Bank", "ifad": "IFAD", "wfp": "WFP",
             "unicef": "UNICEF", "who": "WHO", "the world health organization": "WHO", "cgiar": "CGIAR",
             "oecd": "OECD", "ifpri": "IFPRI", "un": "United Nations", "the united nations": "United Nations",
             "the european union": "European Union", "eu": "European Union", "imf": "IMF", "ipcc": "IPCC",
             "wto": "WTO", "unep": "UNEP", "g20": "G20"}
DESCARTAR = {"sdg", "sdgs", "covid-19", "gdp", "fies", "pou", "ghg", "figure", "table", "box", "note", "notes", "source",
             "rome", "usd", "tca", "oceania", "africa", "asia", "europe", "latin america", "the caribbean", "caribbean",
             "northern america", "sub-saharan africa", "ppp", "co2", "ldcs", "sids", "lmics", "fao.", "fao, ifad"}

actores_seg = []
for doc in nlp.pipe(seg.texto, batch_size=128):
    ents = set()
    for e in doc.ents:
        if e.label_ not in {"ORG", "GPE"}:
            continue
        n = re.sub(r"\s+", " ", e.text).strip(" .,'’")
        k = n.lower()
        if k in DESCARTAR or len(n) < 2 or any(ch.isdigit() for ch in n):
            continue
        ents.add(NORMALIZA.get(k, n))
    actores_seg.append(sorted(ents))
seg["actores"] = actores_seg
frec = pd.Series([a for l in actores_seg for a in l]).value_counts()
frec.head(20).to_frame("segmentos")

# %%
principales = set(frec[frec >= 15].index)
A = nx.Graph()
for l in seg.actores:
    l = [a for a in l if a in principales]
    for a, b in itertools.combinations(l, 2):
        A.add_edge(a, b, weight=A.get_edge_data(a, b, {"weight": 0})["weight"] + 1)
nx.set_node_attributes(A, frec[list(A.nodes)].to_dict(), "menciones")
centr = pd.DataFrame({"menciones": frec.reindex(A.nodes),
                      "grado_ponderado": dict(A.degree(weight="weight")),
                      "intermediación": nx.betweenness_centrality(A, weight=lambda u, v, d: 1 / d["weight"])})
nx.write_gexf(A, SALIDAS / "red_actores_fao.gexf")
print(f"Red de actores: {A.number_of_nodes()} nodos, {A.number_of_edges()} vínculos (exportada a GEXF)")
centr.sort_values("intermediación", ascending=False).head(12).round(3)

# %% [markdown]
# ## 5. Difusión de conceptos científicos hacia la política
#
# Varios conceptos de los informes de la FAO nacieron en la literatura científica. Para cada uno se compara **cuándo aparece en la ciencia** (artículos en OpenAlex con el término en título o resumen) con **cuánto aparece en los informes**. El desfase es un indicador sencillo de *knowledge uptake*.

# %%
CONCEPTOS = {
    "cost of a healthy diet": r"cost of (?:a )?healthy diets?",
    "true cost accounting": r"true cost accounting|hidden costs",
    "agrifood systems": r"agrifood systems?",
    "food loss and waste": r"food loss(?:es)? and waste",
    "nature-based solutions": r"nature-based solutions?",
    "One Health": r"\bone health\b",
    "agroecology": r"agroecolog\w+",
    "digital agriculture": r"digital agriculture|digital technologies",
}
filas = []
for concepto, patron in CONCEPTOS.items():
    g = oa.agrupar("works", "concepto_" + re.sub(r"\W+", "_", concepto),
                   f'title_and_abstract.search:"{concepto}",publication_year:1990-2025', "publication_year")
    g["anio"] = g.key.astype(int)
    serie_c = g.set_index("anio")["count"].sort_index()
    acumulado = serie_c.cumsum() / serie_c.sum()
    en_pol = seg.texto.str.contains(patron, case=False, regex=True)
    filas.append({"concepto": concepto,
                  "ciencia: año del 10 % acumulado": int(acumulado[acumulado >= 0.10].index[0]),
                  "ciencia: artículos 1990–2025": int(serie_c.sum()),
                  "política: % segmentos 2020–21": round(en_pol[seg.anio <= 2021].mean() * 100, 2),
                  "política: % segmentos 2024–25": round(en_pol[seg.anio >= 2024].mean() * 100, 2)})
difusion = pd.DataFrame(filas).set_index("concepto")
difusion["cambio en política (pp)"] = difusion["política: % segmentos 2024–25"] - difusion["política: % segmentos 2020–21"]
difusion.sort_values("cambio en política (pp)", ascending=False)

# %% [markdown]
# :::{note}
# «Año del 10 % acumulado» marca cuándo un concepto deja de ser marginal en la ciencia. Comparar esa fecha con su adopción en los informes da el desfase ciencia → política. Las búsquedas son literales: los conceptos con sinónimos (p. ej. «hidden costs») se subestiman en la serie científica.
# :::
#
# ## 6. Vínculos candidatos ciencia ↔ política por similitud textual
#
# Para documentar atribución se buscan pasajes de política muy parecidos a resúmenes científicos del corpus (cap. 1). Una similitud alta **no prueba** influencia, pero genera una lista corta de **hipótesis verificables**: ¿el pasaje cita el artículo? ¿los autores participaron en el informe? Esa verificación es el *process tracing* del capítulo 7.

# %%
obras = pd.read_parquet(PROCESADOS / "obras.parquet")
ab = obras[(obras.resumen.str.len() > 300) & (obras.idioma == "en")].reset_index(drop=True)
v = TfidfVectorizer(min_df=3, max_df=0.4, stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
v.fit(pd.concat([seg.texto, ab.resumen]))
S = linear_kernel(v.transform(seg.texto), v.transform(ab.resumen))
i, j = np.unravel_index(np.argsort(S, axis=None)[::-1][:400], S.shape)
cand = pd.DataFrame({"codigo": seg.codigo.values[i], "anio_informe": seg.anio.values[i], "segmento": seg.texto.values[i],
                     "work_id": ab.work_id.values[j], "articulo": ab.titulo.values[j], "anio_articulo": ab.anio.values[j],
                     "similitud": S[i, j].round(3)})
cand = cand[cand.anio_articulo <= cand.anio_informe].drop_duplicates("work_id").head(25)
trazas = pd.read_parquet(PROCESADOS / "trazas_fao.parquet")
cand["citado_en_el_informe"] = [((trazas.work_id == w) & (trazas.codigo == c)).any() for w, c in zip(cand.work_id, cand.codigo)]
cand.to_csv(SALIDAS / "vinculos_candidatos.csv", index=False)
print(f"Candidatos con cita confirmada en el mismo informe: {cand.citado_en_el_informe.sum()} de {len(cand)}")
cand[["anio_informe", "articulo", "anio_articulo", "similitud", "citado_en_el_informe"]].head(12)

# %% [markdown]
# ## 7. FAOLEX: legislación y políticas nacionales
#
# FAOLEX publica sus datos abiertos en CSV (unos 11 600 documentos de política y más de 200 000 registros legales) en `fao.org/faolex/opendata`. El sitio no permite descargas automáticas, así que el archivo se baja **a mano** desde el navegador y se guarda en `datos/crudos/faolex/`. Esta celda lo detecta, identifica las columnas y aplica el libro de códigos de la sección 2 a los títulos y resúmenes de las políticas de los seis países.

# %%
dir_faolex = CRUDOS / "faolex"
dir_faolex.mkdir(exist_ok=True)
archivos = sorted(dir_faolex.glob("*.csv"))
# Equivalentes en español y portugués del libro de códigos: FAOLEX resume cada política en el idioma del documento
CODIGOS_ES_PT = {
    "PRODUCTIVIDAD": r"\b(?:productividad|produtividade|rendimientos?|rendimentos?|intensificaci[oó]n|intensifica[cç][aã]o)\b",
    "NUTRICIÓN": r"\b(?:nutrici[oó]n|nutri[cç][aã]o|desnutrici[oó]n|desnutri[cç][aã]o|malnutrici[oó]n|dietas? saludables?|alimenta[cç][aã]o saud[aá]vel|obesidad|obesidade|micronutrientes?)\b",
    "CLIMA_RESILIENCIA": r"\b(?:clim[aá]tic\w*|clima|resilien\w+|adaptaci[oó]n|adapta[cç][aã]o|emisi[oó]n\w*|emiss[oõ]\w*|sequ[ií]as?|secas?)\b",
    "MERCADOS_COMERCIO": r"\b(?:comercio|com[eé]rcio|mercados?|precios?|pre[cç]os?|cadenas? de valor|cadeias? de valor|exportaci\w+|exporta[cç]\w+|importaci\w+|importa[cç]\w+)\b",
    "PROTECCIÓN_SOCIAL": r"\b(?:protecci[oó]n social|prote[cç][aã]o social|transferencias?|transfer[eê]ncias?|pobreza|desigualdad\w*|desigualdade\w*|vulnerables?|vulner[aá]ve\w+)\b",
    "CIENCIA_INNOVACIÓN": r"\b(?:ciencia|ci[eê]ncia|cient[ií]fic\w+|investigaci[oó]n|pesquisa|evidencias?|evid[eê]ncias?|innovaci[oó]n|inova[cç][aã]o|tecnolog\w+|digital|datos|dados)\b",
    "GOBERNANZA": r"\b(?:gobernanza|governan[cç]a|pol[ií]ticas?|instituci\w+|institui[cç]\w+|legislaci[oó]n|legisla[cç][aã]o|regulaci\w+|regula[cç]\w+|gasto p[uú]blico|coordinaci[oó]n|coordena[cç][aã]o)\b",
}
if archivos:
    fl = pd.read_csv(archivos[0], low_memory=False)
    print("Columnas disponibles:", list(fl.columns))
    col = {k: next((c for c in fl.columns if re.search(p, c, re.I)), None)
           for k, p in {"pais": r"countr", "anio": r"year|date", "titulo": r"^title", "resumen": r"abstract|summary"}.items()}
    print("Mapeo detectado:", col)
    nombres = {"Colombia": "Colombia", "Brazil": "Brasil", "Mexico": "México", "Argentina": "Argentina", "Chile": "Chile", "Peru": "Perú"}
    fl = fl[fl[col["pais"]].isin(nombres)].copy()          # solo políticas de un país (sin registros multinacionales)
    fl["país"] = fl[col["pais"]].map(nombres)
    texto = fl[col["titulo"]].fillna("") + ". " + (fl[col["resumen"]].fillna("") if col["resumen"] else "")
    # La trampa del idioma: el diccionario solo en inglés frente al trilingüe
    trampa = pd.DataFrame({
        "políticas": fl.groupby("país").size(),
        "GOBERNANZA, solo inglés (%)": texto.str.contains(CODIGOS["GOBERNANZA"], case=False, regex=True).groupby(fl["país"]).mean().mul(100).round(1),
        "GOBERNANZA, inglés + español + portugués (%)": texto.str.contains(
            f"(?:{CODIGOS['GOBERNANZA']})|(?:{CODIGOS_ES_PT['GOBERNANZA']})", case=False, regex=True).groupby(fl["país"]).mean().mul(100).round(1),
    })
    display(trampa.sort_values("políticas", ascending=False))
    for c, patron in CODIGOS.items():
        fl[c] = texto.str.contains(f"(?:{patron})|(?:{CODIGOS_ES_PT[c]})", case=False, regex=True)
    tabla = fl.groupby("país")[list(CODIGOS)].mean().mul(100).round(1)
    tabla.insert(0, "políticas", fl.groupby("país").size())
    verificar(tabla["políticas"].sum() > 300, "FAOLEX tiene más de 300 políticas de los seis países")
    print("Porcentaje de políticas de cada país que contienen el marco (título + resumen, diccionario trilingüe):")
    display(tabla.sort_values("políticas", ascending=False))
else:
    print("No hay CSV de FAOLEX en datos/crudos/faolex/: descárgalo desde fao.org/faolex/opendata para activar esta sección.")

# %% [markdown]
# **La trampa del idioma.** FAOLEX resume cada política en el idioma del documento: en español para los países hispanohablantes y, en este archivo, casi siempre en inglés para Brasil. Con el libro de códigos solo en inglés, Brasil parecía hablar de gobernanza en tres de cada cuatro políticas y Colombia en menos de una de cada veinte: una diferencia de idioma, no de política. Antes de comparar textos entre países, revisa el idioma de cada documento (columna «Language of Document») y traduce el diccionario o el texto. El mismo cuidado vale para la producción científica en español y portugués del capítulo 1.
#
# Los datos de FAOLEX tienen licencia CC BY-NC-SA 3.0 IGO: el CSV se queda en `datos/crudos/faolex/`, fuera del repositorio.

# %% [markdown]
# ## Ejercicios
#
# 1. **Codificación humana.** Codifica a mano los 120 segmentos de `salidas/muestra_codificacion_humana.csv` (en Excel, NVivo o ATLAS.ti) y calcula el κ de Cohen contra el diccionario. ¿Qué códigos necesitan una definición más precisa?
# 2. **Rastreo de una recomendación.** Elige una recomendación científica concreta (p. ej., redirigir el apoyo agrícola hacia dietas saludables) y rastrea su lenguaje en los informes año a año. Combina el resultado con las citas del capítulo 5.
# 3. **Red de actores en español.** Repite la sección 4 con el modelo `es_core_news_sm` sobre un documento de política colombiano (CONPES, plan sectorial). Compara los actores centrales con los de la FAO.
# 4. **quanteda.** Reproduce la sección 2 en R con `quanteda` (`dictionary()`, `tokens_lookup()`, `dfm()`), usando `salidas/qda/*.txt` como corpus.
