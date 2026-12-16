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
#
# :::{note} Teoría y contexto
# El análisis de texto y de documentos de política se presenta en el [Módulo 5](../modulos/05-texto-politica.ipynb). Aquí se aplica a los informes insignia de la FAO y a FAOLEX.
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
import gzip, re, itertools  # gzip para archivos comprimidos, re para expresiones regulares, itertools para generar combinaciones de pares
import numpy as np  # cálculo numérico vectorizado; alias np
import pandas as pd  # tablas de datos (DataFrames); alias pd
import networkx as nx  # construcción y análisis de redes (grafos); alias nx
import plotly.express as px  # gráficos interactivos; alias px
import spacy  # procesamiento de lenguaje natural; aquí, reconocimiento de entidades nombradas (NER)
from sklearn.feature_extraction.text import TfidfVectorizer  # convierte texto en vectores TF-IDF (frecuencia de términos ponderada por qué tan rara es la palabra)
from sklearn.metrics import cohen_kappa_score  # calcula el κ de Cohen, la medida de acuerdo entre dos codificadores
from sklearn.metrics.pairwise import linear_kernel  # calcula la similitud coseno entre vectores de texto
from cienciometria import CRUDOS, PROCESADOS, SALIDAS, verificar  # paquete propio: rutas a datos crudos, procesados y de salida, y función de controles de calidad
from cienciometria import openalex as oa  # cliente propio para la API de OpenAlex, con el alias oa
from cienciometria.fao import texto_pdf  # función propia que entrega el texto de un informe de la FAO, leyendo la caché del capítulo 5
from cienciometria.graficos import CATEGORICA, nota  # paquete propio: paleta de colores categórica y función que agrega una nota de fuente a los gráficos

insignia = pd.read_parquet(PROCESADOS / "fao_insignia.parquet")  # carga en memoria los metadatos de los informes insignia, guardados en disco en el capítulo 5
insignia["serie"] = (insignia.title.str.replace(r"\s*\d{4}.*$", "", regex=True)  # quita el año y lo que sigue del título, para quedarse con el nombre de la serie
                     .str.replace(r"^The State of ", "", regex=True).str.strip(" :–-"))  # quita el prefijo "The State of" y los signos de puntuación sueltos al inicio o final
print(f"{len(insignia)} informes; series: {insignia.serie.nunique()}")  # imprime cuántos informes hay y a cuántas series distintas pertenecen
insignia.groupby("serie").publication_year.agg(["count", "min", "max"])  # tabla resumen: número de informes por serie y su rango de años

# %% [markdown]
# ## 1. Segmentación de los informes en pasajes cortos
#
# El texto de un PDF llega con saltos de línea en cualquier parte, encabezados, notas al pie y listas de referencias. Se unen las líneas, se parte en oraciones y se agrupan de a cuatro. Se descartan los segmentos que parecen bibliografía (DOI, «et al.», muchos números). El texto de cada informe ya estaba en caché del capítulo 5 (función `texto_pdf`, que lee de `datos/crudos/` o descarga el PDF de nuevo si falta); esta sección lo convierte en `seg`, la tabla de segmentos que usan el resto de secciones del capítulo. Por ahora `seg` solo existe **en memoria**: no se guarda como Parquet, aunque más adelante algunas de sus columnas se exportan a CSV para revisión humana.

# %%
def segmentos(texto, n=4):  # generador: parte un texto largo en segmentos de n oraciones, descartando los que parecen ruido
    t = re.sub(r"-\n(?=[a-z])", "", texto)  # une palabras cortadas por guion al final de línea (p. ej. "produc-\ntividad" → "productividad")
    t = re.sub(r"\s*\n\s*", " ", t)  # reemplaza cualquier salto de línea, con los espacios alrededor, por un solo espacio
    oraciones = re.split(r"(?<=[.!?])\s+(?=[A-Z])", t)  # separa el texto en oraciones: corta tras un punto o signo seguido de una mayúscula
    for i in range(0, len(oraciones), n):  # recorre las oraciones de n en n (aquí, de 4 en 4)
        s = " ".join(oraciones[i:i + n]).strip()  # une esas n oraciones en un solo segmento de texto
        palabras = s.split()  # separa el segmento en palabras, para contar cuántas tiene
        if len(palabras) < 40:  # descarta segmentos muy cortos, con poco contenido
            continue
        ruido = len(re.findall(r"10\.\d{4,}/|et al\.|https?://|\(\d{4}\)", s))  # cuenta señales típicas de bibliografía: DOI, "et al.", URLs, años entre paréntesis
        digitos = sum(c.isdigit() for c in s) / len(s)  # proporción de caracteres que son dígitos (tablas, listas numéricas)
        if ruido >= 2 or digitos > 0.12:  # descarta el segmento si tiene demasiado ruido bibliográfico o demasiados números
            continue
        yield s  # entrega el segmento que pasó todos los filtros

filas = []  # lista vacía: una fila por cada segmento válido de cualquier informe
for f in insignia.itertuples():  # recorre cada informe (una fila de la tabla de metadatos)
    texto = texto_pdf(f.codigo)  # caché del capítulo 5; si falta (p. ej. en Colab), descarga el PDF
    if not texto:  # si no se pudo obtener el texto del informe, se salta
        continue
    for k, s in enumerate(segmentos(texto)):  # recorre cada segmento válido del informe, numerándolo
        filas.append({"codigo": f.codigo, "serie": f.serie, "anio": f.publication_year, "seg": k, "texto": s})  # una fila con el informe, su serie, año, número de segmento y el texto
seg = pd.DataFrame(filas)  # convierte la lista de filas en una tabla; por ahora solo existe en memoria
verificar(len(seg) > 3000, "el corpus tiene más de 3000 segmentos")  # falla si el corpus quedó sospechosamente pequeño
print(f"Segmentos: {len(seg):,} | palabras: {seg.texto.str.split().str.len().sum():,}")  # imprime el total de segmentos y de palabras del corpus
seg.groupby("serie").size().sort_values(ascending=False).to_frame("segmentos")  # tabla con el número de segmentos por serie, de mayor a menor

# %% [markdown]
# ## 2. Marcos discursivos con un libro de códigos
#
# Un **marco** es la forma en que un documento define el problema y su solución. El libro de códigos fija, para cada marco, una definición y sus indicadores léxicos. Es transparente y auditable: cualquier persona puede revisar por qué un segmento quedó codificado. Esta sección trabaja sobre `seg`, la tabla de segmentos construida en memoria en la sección 1: le agrega una columna booleana por marco y, con eso, calcula el porcentaje de segmentos de cada año que contiene cada marco.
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
CODIGOS = {  # libro de códigos: para cada marco, un patrón de expresión regular con sus indicadores léxicos en inglés
    "PRODUCTIVIDAD": r"\b(?:productivity|yields?|output growth|intensification|production increase)\b",
    "NUTRICIÓN": r"\b(?:nutrition|malnutrition|healthy diets?|stunting|wasting|obesity|micronutrient|undernourish\w*)\b",
    "CLIMA_RESILIENCIA": r"\b(?:climate|resilien\w+|adaptation|emissions?|drought|extreme weather|shocks?)\b",
    "MERCADOS_COMERCIO": r"\b(?:trade|markets?|prices?|value chains?|exports?|imports?|commodit\w+)\b",
    "PROTECCIÓN_SOCIAL": r"\b(?:social protection|cash transfers?|safety nets?|poverty|inequalit\w+|vulnerable)\b",
    "CIENCIA_INNOVACIÓN": r"\b(?:science|scientific|research|evidence|innovation\w*|technolog\w+|digital|data)\b",
    "GOBERNANZA": r"\b(?:governance|polic(?:y|ies)|institutions?|legislation|regulat\w+|public expenditure|coordination)\b",
}
for c, patron in CODIGOS.items():  # recorre cada marco y su patrón
    seg[c] = seg.texto.str.contains(patron, case=False, regex=True)  # columna booleana: True si el segmento contiene ese marco (sin distinguir mayúsculas)
marcos = seg.groupby("anio")[list(CODIGOS)].mean().mul(100).round(1)  # % de segmentos de cada año que contienen cada marco
marcos

# %%
m_largo = marcos.reset_index().melt("anio", var_name="marco", value_name="pct")  # pasa la tabla ancha (una columna por marco) a formato largo, que es el que espera plotly
fig = px.line(m_largo, x="anio", y="pct", color="marco", markers=True, color_discrete_sequence=CATEGORICA,  # gráfico de líneas: una línea por marco, con marcadores y la paleta propia del libro
              title="Presencia de cada marco en los informes insignia de la FAO (% de segmentos)",
              labels={"anio": "Año del informe", "pct": "% de segmentos", "marco": ""})
fig.update_traces(line_width=2, marker_size=8)  # engrosa las líneas y agranda los marcadores para que se vean mejor
nota(fig, "Fuente: informes insignia de la FAO 2020–2025 (PDF), codificación por diccionario.").show()  # agrega la nota de fuente al pie y muestra el gráfico

# %% [markdown]
# **Coocurrencia de marcos.** ¿Con qué otros marcos aparece la ciencia? Si CIENCIA_INNOVACIÓN coocurre sobre todo con PRODUCTIVIDAD, el discurso enmarca la ciencia como herramienta productiva; si coocurre con NUTRICIÓN o GOBERNANZA, como insumo de política.

# %%
M = seg[list(CODIGOS)].astype(int)  # matriz de 0/1 (una columna por marco), convertida a enteros para poder multiplicarla
cooc = (M.T @ M) / M.sum().values[:, None] * 100  # para cada par de marcos, % de segmentos del primero que también tienen el segundo
cooc.round(0).astype(int)  # redondea a enteros para mostrar la tabla

# %% [markdown]
# ## 3. Codificación cualitativa y acuerdo entre codificadores
#
# El diccionario es un **primer codificador**. En un proyecto real, una persona codifica una muestra aleatoria con el mismo libro de códigos y se mide el acuerdo con el **κ de Cohen** (> 0,6 sustancial; > 0,8 casi perfecto). Si el acuerdo es bajo, se ajusta el diccionario o la definición, y se repite.
#
# Aquí se compara el diccionario con un **segundo codificador automático** (un clasificador entrenado sobre la mitad de los datos) para ilustrar el cálculo. Esta sección también, por primera vez en el capítulo, guarda archivos en disco a partir de `seg` (que hasta aquí solo vivía en memoria): una muestra de 120 segmentos con columnas vacías en `salidas/muestra_codificacion_humana.csv` (es el ejercicio 1), el corpus completo exportado a `.txt` por informe para NVivo/ATLAS.ti en `salidas/qda/`, y la tabla de segmentos ya codificados en `salidas/segmentos_codificados.csv`.

# %%
from sklearn.linear_model import LogisticRegression  # modelo de clasificación lineal, usado aquí como "segundo codificador"
from sklearn.model_selection import train_test_split  # separa los datos en dos mitades (entrenamiento y prueba)

vec = TfidfVectorizer(min_df=3, stop_words="english", sublinear_tf=True)  # vectorizador TF-IDF: ignora palabras muy raras y las palabras vacías en inglés
Xs = vec.fit_transform(seg.texto)  # convierte todos los segmentos de texto en una matriz de vectores TF-IDF
kappas = {}  # diccionario vacío donde se guarda el κ de Cohen de cada marco
for c in CODIGOS:  # recorre cada marco del libro de códigos
    y = seg[c].astype(int)  # etiqueta del diccionario para ese marco (0/1), convertida a entero
    # el segundo codificador no ve las palabras del diccionario: obliga a aprender del contexto
    vocab_c = [i for t, i in vec.vocabulary_.items() if re.fullmatch(CODIGOS[c], t, flags=re.I)]  # columnas del vocabulario que coinciden con el patrón de ese marco
    Xc = Xs.copy().tolil(); Xc[:, vocab_c] = 0; Xc = Xc.tocsr()  # copia la matriz y pone en cero esas columnas, ocultando las palabras clave del diccionario
    Xa, Xb, ya, yb = train_test_split(Xc, y, test_size=0.5, random_state=0, stratify=y)  # separa los datos en dos mitades, manteniendo la proporción de cada clase
    pred = LogisticRegression(class_weight="balanced", max_iter=2000).fit(Xa, ya).predict(Xb)  # entrena un clasificador con la primera mitad y predice sobre la segunda
    kappas[c] = cohen_kappa_score(yb, pred)  # compara las etiquetas reales de la segunda mitad con las predichas: κ de Cohen
pd.Series(kappas, name="κ de Cohen (diccionario vs. clasificador sin las palabras clave)").round(2).to_frame()  # tabla con el κ de cada marco

# %%
muestra = seg.sample(120, random_state=7)[["codigo", "serie", "anio", "seg", "texto"]]  # toma 120 segmentos al azar (semilla fija, para que sea reproducible) con sus datos identificadores
for c in CODIGOS:  # recorre cada marco
    muestra[f"humano_{c}"] = ""  # agrega una columna vacía por marco, para que una persona la llene a mano
muestra.to_csv(SALIDAS / "muestra_codificacion_humana.csv", index=False)  # guarda la muestra en disco, en salidas/, lista para la codificación humana (ejercicio 1)

# Exportación para NVivo / ATLAS.ti: un .txt por informe + tabla de casos con atributos
dir_qda = SALIDAS / "qda"  # carpeta donde se guarda la exportación para software de análisis cualitativo
dir_qda.mkdir(exist_ok=True)  # crea la carpeta si no existe
for codigo, g in seg.groupby("codigo"):  # recorre los segmentos agrupados por informe
    (dir_qda / f"{codigo}.txt").write_text("\n\n".join(g.texto), encoding="utf-8")  # guarda todos los segmentos de ese informe en un .txt, separados por línea en blanco
insignia[["codigo", "serie", "publication_year", "title"]].to_csv(dir_qda / "casos_atributos.csv", index=False)  # guarda la tabla de atributos de cada informe (caso), para importarla junto con los .txt
seg.drop(columns="texto").to_csv(SALIDAS / "segmentos_codificados.csv", index=False)  # guarda en disco todos los segmentos ya codificados por el diccionario (sin el texto, que ya quedó en los .txt)
print("Exportado:", len(list(dir_qda.glob('*.txt'))), "documentos .txt + casos_atributos.csv + muestra de 120 segmentos")  # confirma cuántos archivos .txt se generaron

# %% [markdown]
# ## 4. Red de actores de política con spaCy
#
# El reconocimiento de entidades nombradas (NER) identifica organizaciones (`ORG`) y lugares (`GPE`). Dos actores se vinculan si se mencionan en el mismo segmento. El resultado es una **red de actores** que muestra quién aparece junto a quién en el discurso de política. Es un punto de partida para el análisis de actores (*stakeholder analysis*), no un sustituto: el NER se equivoca y la lista se revisa a mano. Esta sección reutiliza los textos de `seg` (en memoria desde la sección 1) para extraer los actores; el grafo resultante se guarda, por primera vez en el capítulo, como un archivo GEXF en `salidas/`, para abrirlo en Gephi u otro programa de redes.

# %%
nlp = spacy.load("en_core_web_sm", disable=["parser", "lemmatizer"])  # carga el modelo de spaCy en inglés, pequeño; desactiva el análisis sintáctico y la lematización, que no se usan, para que corra más rápido
NORMALIZA = {"the food and agriculture organization of the united nations": "FAO", "fao": "FAO",
             "the world bank": "World Bank", "world bank": "World Bank", "ifad": "IFAD", "wfp": "WFP",
             "unicef": "UNICEF", "who": "WHO", "the world health organization": "WHO", "cgiar": "CGIAR",
             "oecd": "OECD", "ifpri": "IFPRI", "un": "United Nations", "the united nations": "United Nations",
             "the european union": "European Union", "eu": "European Union", "imf": "IMF", "ipcc": "IPCC",
             "wto": "WTO", "unep": "UNEP", "g20": "G20"}  # diccionario de normalización: distintas formas de escribir un mismo actor se unifican en un solo nombre
DESCARTAR = {"sdg", "sdgs", "covid-19", "gdp", "fies", "pou", "ghg", "figure", "table", "box", "note", "notes", "source",
             "rome", "usd", "tca", "oceania", "africa", "asia", "europe", "latin america", "the caribbean", "caribbean",
             "northern america", "sub-saharan africa", "ppp", "co2", "ldcs", "sids", "lmics", "fao.", "fao, ifad"}  # conjunto de términos que el NER detecta como entidad pero que no son actores reales (siglas genéricas, regiones, ruido)

actores_seg = []  # lista donde se guarda, por segmento, la lista de actores que menciona
for doc in nlp.pipe(seg.texto, batch_size=128):  # procesa todos los segmentos con spaCy, en lotes de 128 (más eficiente que uno por uno)
    ents = set()  # conjunto de actores únicos de este segmento (sin duplicados)
    for e in doc.ents:  # recorre cada entidad que detectó el modelo en el segmento
        if e.label_ not in {"ORG", "GPE"}:  # se queda solo con organizaciones (ORG) y lugares/países (GPE)
            continue
        n = re.sub(r"\s+", " ", e.text).strip(" .,'’")  # limpia espacios repetidos y signos de puntuación sueltos al inicio o final del nombre
        k = n.lower()  # versión en minúsculas, para comparar contra los diccionarios
        if k in DESCARTAR or len(n) < 2 or any(ch.isdigit() for ch in n):  # descarta si es ruido conocido, muy corto, o tiene números
            continue
        ents.add(NORMALIZA.get(k, n))  # agrega el actor, normalizado si está en el diccionario, o tal como vino si no
    actores_seg.append(sorted(ents))  # guarda la lista ordenada de actores de este segmento
seg["actores"] = actores_seg  # agrega la lista de actores como nueva columna de seg
frec = pd.Series([a for l in actores_seg for a in l]).value_counts()  # cuenta en cuántos segmentos aparece cada actor
frec.head(20).to_frame("segmentos")  # muestra los 20 actores más frecuentes

# %%
principales = set(frec[frec >= 15].index)  # solo los actores que aparecen en al menos 15 segmentos (filtra el ruido de menciones aisladas)
A = nx.Graph()  # grafo vacío, no dirigido, para la red de actores
for l in seg.actores:  # recorre la lista de actores de cada segmento
    l = [a for a in l if a in principales]  # se queda solo con los actores principales de ese segmento
    for a, b in itertools.combinations(l, 2):  # recorre cada par distinto de actores que coinciden en el segmento
        A.add_edge(a, b, weight=A.get_edge_data(a, b, {"weight": 0})["weight"] + 1)  # agrega el vínculo entre ese par, o aumenta en 1 su peso si ya existía
nx.set_node_attributes(A, frec[list(A.nodes)].to_dict(), "menciones")  # agrega a cada nodo, como atributo, cuántas menciones totales tiene
centr = pd.DataFrame({"menciones": frec.reindex(A.nodes),  # menciones totales de cada actor de la red
                      "grado_ponderado": dict(A.degree(weight="weight")),  # suma de los pesos de los vínculos de cada actor (cuántas veces se co-menciona con otros)
                      "intermediación": nx.betweenness_centrality(A, weight=lambda u, v, d: 1 / d["weight"])})  # centralidad de intermediación: qué tanto un actor conecta a otros que no están directamente vinculados (los vínculos más fuertes pesan menos como "distancia")
nx.write_gexf(A, SALIDAS / "red_actores_fao.gexf")  # guarda la red en disco, en formato GEXF, para abrirla en Gephi
print(f"Red de actores: {A.number_of_nodes()} nodos, {A.number_of_edges()} vínculos (exportada a GEXF)")  # imprime el tamaño de la red
centr.sort_values("intermediación", ascending=False).head(12).round(3)  # muestra los 12 actores con mayor intermediación

# %% [markdown]
# ## 5. Difusión de conceptos científicos hacia la política
#
# Varios conceptos de los informes de la FAO nacieron en la literatura científica. Para cada uno se compara **cuándo aparece en la ciencia** (artículos en OpenAlex con el término en título o resumen) con **cuánto aparece en los informes**. El desfase es un indicador sencillo de *knowledge uptake*. Para la parte científica se usa `oa.agrupar`, el mismo cliente de OpenAlex del capítulo 1, que guarda cada consulta en caché en `datos/crudos/`; para la parte de política se reutiliza `seg` (en memoria desde la sección 1). La tabla `difusion` que resulta queda solo en memoria, no se guarda en disco.

# %%
CONCEPTOS = {  # para cada concepto, el nombre legible y el patrón de expresión regular para buscarlo en el texto de política
    "cost of a healthy diet": r"cost of (?:a )?healthy diets?",
    "true cost accounting": r"true cost accounting|hidden costs",
    "agrifood systems": r"agrifood systems?",
    "food loss and waste": r"food loss(?:es)? and waste",
    "nature-based solutions": r"nature-based solutions?",
    "One Health": r"\bone health\b",
    "agroecology": r"agroecolog\w+",
    "digital agriculture": r"digital agriculture|digital technologies",
}
filas = []  # lista de resultados, una fila por concepto
for concepto, patron in CONCEPTOS.items():  # recorre cada concepto y su patrón
    g = oa.agrupar("works", "concepto_" + re.sub(r"\W+", "_", concepto),  # cuenta artículos de OpenAlex por año que mencionan el concepto en título o resumen (con caché, igual que en el capítulo 1)
                   f'title_and_abstract.search:"{concepto}",publication_year:1990-2025', "publication_year")
    g["anio"] = g.key.astype(int)  # convierte la clave de agrupación (el año, como texto) a número
    serie_c = g.set_index("anio")["count"].sort_index()  # serie de conteos por año, ordenada cronológicamente
    acumulado = serie_c.cumsum() / serie_c.sum()  # proporción acumulada de artículos hasta cada año (de 0 a 1)
    en_pol = seg.texto.str.contains(patron, case=False, regex=True)  # columna booleana: True si el segmento de política menciona el concepto
    filas.append({"concepto": concepto,
                  "ciencia: año del 10 % acumulado": int(acumulado[acumulado >= 0.10].index[0]),  # primer año en que la ciencia acumula el 10 % de todos sus artículos sobre el concepto
                  "ciencia: artículos 1990–2025": int(serie_c.sum()),  # total de artículos científicos sobre el concepto en el período
                  "política: % segmentos 2020–21": round(en_pol[seg.anio <= 2021].mean() * 100, 2),  # % de segmentos de política de 2020-2021 que mencionan el concepto
                  "política: % segmentos 2024–25": round(en_pol[seg.anio >= 2024].mean() * 100, 2)})  # % de segmentos de política de 2024-2025 que lo mencionan
difusion = pd.DataFrame(filas).set_index("concepto")  # tabla con un concepto por fila; queda solo en memoria
difusion["cambio en política (pp)"] = difusion["política: % segmentos 2024–25"] - difusion["política: % segmentos 2020–21"]  # diferencia en puntos porcentuales entre los dos períodos
difusion.sort_values("cambio en política (pp)", ascending=False)  # ordena de mayor a menor aumento en la política

# %% [markdown]
# :::{note}
# «Año del 10 % acumulado» marca cuándo un concepto deja de ser marginal en la ciencia. Comparar esa fecha con su adopción en los informes da el desfase ciencia → política. Las búsquedas son literales: los conceptos con sinónimos (p. ej. «hidden costs») se subestiman en la serie científica.
# :::
#
# ## 6. Vínculos candidatos ciencia ↔ política por similitud textual
#
# Para documentar atribución se buscan pasajes de política muy parecidos a resúmenes científicos del corpus (cap. 1). Una similitud alta **no prueba** influencia, pero genera una lista corta de **hipótesis verificables**: ¿el pasaje cita el artículo? ¿los autores participaron en el informe? Esa verificación es el *process tracing* del capítulo 7. Esta sección lee `obras.parquet` (la tabla de artículos guardada en disco en el capítulo 1) y `trazas_fao.parquet` (citas confirmadas, del capítulo 5), y las combina con `seg` (en memoria desde la sección 1) para armar pares pasaje↔artículo por similitud de texto. El resultado —esos pares candidatos, para que una persona los revise— se guarda en disco en `salidas/vinculos_candidatos.csv`.

# %%
obras = pd.read_parquet(PROCESADOS / "obras.parquet")  # carga la tabla de artículos científicos, guardada en disco en el capítulo 1
ab = obras[(obras.resumen.str.len() > 300) & (obras.idioma == "en")].reset_index(drop=True)  # se queda con artículos de resumen largo y en inglés, comparables con los informes (también en inglés)
v = TfidfVectorizer(min_df=3, max_df=0.4, stop_words="english", ngram_range=(1, 2), sublinear_tf=True)  # vectorizador TF-IDF con unigramas y bigramas, ignorando palabras muy raras o demasiado frecuentes
v.fit(pd.concat([seg.texto, ab.resumen]))  # entrena el vocabulario sobre ambos corpus juntos (segmentos de política y resúmenes científicos), para compararlos en el mismo espacio
S = linear_kernel(v.transform(seg.texto), v.transform(ab.resumen))  # matriz de similitud coseno entre cada segmento de política y cada resumen científico
i, j = np.unravel_index(np.argsort(S, axis=None)[::-1][:400], S.shape)  # posiciones (fila, columna) de los 400 pares con mayor similitud
cand = pd.DataFrame({"codigo": seg.codigo.values[i], "anio_informe": seg.anio.values[i], "segmento": seg.texto.values[i],  # tabla de candidatos: informe, año y segmento...
                     "work_id": ab.work_id.values[j], "articulo": ab.titulo.values[j], "anio_articulo": ab.anio.values[j],  # ...emparejados con el artículo y su año...
                     "similitud": S[i, j].round(3)})  # ...y el valor de similitud de ese par
cand = cand[cand.anio_articulo <= cand.anio_informe].drop_duplicates("work_id").head(25)  # descarta pares donde el artículo es posterior al informe (no pudo influirlo), quita artículos repetidos y se queda con los 25 mejores
trazas = pd.read_parquet(PROCESADOS / "trazas_fao.parquet")  # carga la tabla de citas confirmadas entre informes y artículos, guardada en disco en el capítulo 5
cand["citado_en_el_informe"] = [((trazas.work_id == w) & (trazas.codigo == c)).any() for w, c in zip(cand.work_id, cand.codigo)]  # marca si ese par ya tenía una cita confirmada en el mismo informe
cand.to_csv(SALIDAS / "vinculos_candidatos.csv", index=False)  # guarda en disco la lista de candidatos, para la revisión humana (¿el pasaje cita al artículo? ¿los autores participaron?)
print(f"Candidatos con cita confirmada en el mismo informe: {cand.citado_en_el_informe.sum()} de {len(cand)}")  # imprime cuántos candidatos ya tenían cita confirmada
cand[["anio_informe", "articulo", "anio_articulo", "similitud", "citado_en_el_informe"]].head(12)  # muestra las columnas principales de los primeros 12 candidatos

# %% [markdown]
# ## 7. FAOLEX: legislación y políticas nacionales
#
# FAOLEX publica sus datos abiertos en CSV (unos 11 600 documentos de política y más de 200 000 registros legales) en `fao.org/faolex/opendata`. El sitio no permite descargas automáticas, así que el archivo se baja **a mano** desde el navegador y se guarda en `datos/crudos/faolex/`. Esta celda lo detecta, identifica las columnas y aplica el libro de códigos de la sección 2 a los títulos y resúmenes de las políticas de los seis países.

# %%
dir_faolex = CRUDOS / "faolex"  # carpeta donde debe estar el CSV de FAOLEX, descargado a mano
dir_faolex.mkdir(exist_ok=True)  # crea la carpeta si no existe todavía
archivos = sorted(dir_faolex.glob("*.csv"))  # lista los CSV que haya en esa carpeta (puede estar vacía)
# Equivalentes en español y portugués del libro de códigos: FAOLEX resume cada política en el idioma del documento
CODIGOS_ES_PT = {  # mismo libro de códigos de la sección 2, pero con los patrones traducidos a español y portugués
    "PRODUCTIVIDAD": r"\b(?:productividad|produtividade|rendimientos?|rendimentos?|intensificaci[oó]n|intensifica[cç][aã]o)\b",
    "NUTRICIÓN": r"\b(?:nutrici[oó]n|nutri[cç][aã]o|desnutrici[oó]n|desnutri[cç][aã]o|malnutrici[oó]n|dietas? saludables?|alimenta[cç][aã]o saud[aá]vel|obesidad|obesidade|micronutrientes?)\b",
    "CLIMA_RESILIENCIA": r"\b(?:clim[aá]tic\w*|clima|resilien\w+|adaptaci[oó]n|adapta[cç][aã]o|emisi[oó]n\w*|emiss[oõ]\w*|sequ[ií]as?|secas?)\b",
    "MERCADOS_COMERCIO": r"\b(?:comercio|com[eé]rcio|mercados?|precios?|pre[cç]os?|cadenas? de valor|cadeias? de valor|exportaci\w+|exporta[cç]\w+|importaci\w+|importa[cç]\w+)\b",
    "PROTECCIÓN_SOCIAL": r"\b(?:protecci[oó]n social|prote[cç][aã]o social|transferencias?|transfer[eê]ncias?|pobreza|desigualdad\w*|desigualdade\w*|vulnerables?|vulner[aá]ve\w+)\b",
    "CIENCIA_INNOVACIÓN": r"\b(?:ciencia|ci[eê]ncia|cient[ií]fic\w+|investigaci[oó]n|pesquisa|evidencias?|evid[eê]ncias?|innovaci[oó]n|inova[cç][aã]o|tecnolog\w+|digital|datos|dados)\b",
    "GOBERNANZA": r"\b(?:gobernanza|governan[cç]a|pol[ií]ticas?|instituci\w+|institui[cç]\w+|legislaci[oó]n|legisla[cç][aã]o|regulaci\w+|regula[cç]\w+|gasto p[uú]blico|coordinaci[oó]n|coordena[cç][aã]o)\b",
}
if archivos:  # esta sección solo corre si ya se descargó al menos un CSV de FAOLEX
    fl = pd.read_csv(archivos[0], low_memory=False)  # carga el primer CSV de FAOLEX encontrado en la carpeta
    print("Columnas disponibles:", list(fl.columns))  # imprime los nombres de columnas, porque pueden cambiar según la descarga
    col = {k: next((c for c in fl.columns if re.search(p, c, re.I)), None)  # detecta automáticamente a qué columna corresponde cada concepto, buscando el patrón en el nombre de la columna
           for k, p in {"pais": r"countr", "anio": r"year|date", "titulo": r"^title", "resumen": r"abstract|summary"}.items()}
    print("Mapeo detectado:", col)  # imprime qué columna quedó asignada a cada concepto (país, año, título, resumen)
    nombres = {"Colombia": "Colombia", "Brazil": "Brasil", "Mexico": "México", "Argentina": "Argentina", "Chile": "Chile", "Peru": "Perú"}  # traduce los nombres de país de FAOLEX (en inglés) al español
    fl = fl[fl[col["pais"]].isin(nombres)].copy()          # solo políticas de un país (sin registros multinacionales)
    fl["país"] = fl[col["pais"]].map(nombres)  # agrega la columna con el nombre del país ya en español
    texto = fl[col["titulo"]].fillna("") + ". " + (fl[col["resumen"]].fillna("") if col["resumen"] else "")  # concatena título y resumen (si existe) en un solo texto por política
    # La trampa del idioma: el diccionario solo en inglés frente al trilingüe
    trampa = pd.DataFrame({
        "políticas": fl.groupby("país").size(),  # cuántas políticas hay de cada país
        "GOBERNANZA, solo inglés (%)": texto.str.contains(CODIGOS["GOBERNANZA"], case=False, regex=True).groupby(fl["país"]).mean().mul(100).round(1),  # % de políticas con el marco, usando solo el patrón en inglés
        "GOBERNANZA, inglés + español + portugués (%)": texto.str.contains(
            f"(?:{CODIGOS['GOBERNANZA']})|(?:{CODIGOS_ES_PT['GOBERNANZA']})", case=False, regex=True).groupby(fl["país"]).mean().mul(100).round(1),  # % de políticas con el marco, combinando los tres idiomas
    })
    display(trampa.sort_values("políticas", ascending=False))  # muestra la tabla ordenada por número de políticas
    for c, patron in CODIGOS.items():  # recorre cada marco del libro de códigos
        fl[c] = texto.str.contains(f"(?:{patron})|(?:{CODIGOS_ES_PT[c]})", case=False, regex=True)  # columna booleana: True si el texto, en cualquiera de los tres idiomas, contiene ese marco
    tabla = fl.groupby("país")[list(CODIGOS)].mean().mul(100).round(1)  # % de políticas de cada país que contienen cada marco
    tabla.insert(0, "políticas", fl.groupby("país").size())  # agrega al inicio la columna con el número de políticas de cada país
    verificar(tabla["políticas"].sum() > 300, "FAOLEX tiene más de 300 políticas de los seis países")  # falla si el total de políticas quedó sospechosamente bajo
    print("Porcentaje de políticas de cada país que contienen el marco (título + resumen, diccionario trilingüe):")
    display(tabla.sort_values("políticas", ascending=False))  # muestra la tabla final ordenada por número de políticas
else:
    print("No hay CSV de FAOLEX en datos/crudos/faolex/: descárgalo desde fao.org/faolex/opendata para activar esta sección.")  # aviso si todavía no se ha descargado el archivo a mano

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

# %% [markdown]
# ## Lecturas y recursos
#
# - Cohen [@cohen1960], el coeficiente κ con que se mide el acuerdo entre la codificación automática y la humana.
# - Callon y colaboradores [@callon1983] sobre el análisis de palabras asociadas, origen de los mapas de conceptos.
# - Weiss [@weiss1979] sobre los usos conceptuales de la investigación, que son los que deja ver el discurso.
#
# ## Conclusiones
#
# 1. **Un corpus de política grande.** 24 informes de 7 series suman 13.700 segmentos y 1,76 millones de palabras.
# 2. **Los temas rotan con cada edición.** La nutrición y el clima suben o bajan según el tema del año (en 2021, el 40 % y el 48 % de los segmentos), mientras el marco de ciencia, innovación y evidencia se mantiene estable.
# 3. **El diccionario necesita validación humana.** El acuerdo entre el diccionario y un clasificador sin sus palabras clave va de κ = 0,43 (productividad) a κ = 0,72 (nutrición). Por eso el capítulo exporta una muestra para codificar a mano.
# 4. **La FAO es el centro de su propia red de actores** (369 actores; intermediación 0,72), seguida de China e India. Brasil es el único país de la región entre los actores más conectados.
# 5. **Pocos vínculos confirmados.** De 25 candidatos a vínculo entre un artículo y un informe, solo 2 tienen además la cita en ese informe: la similitud de texto sugiere, pero no prueba.
