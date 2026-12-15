# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria + IA)
#     language: python
#     name: cienciometria-ia
# ---

# %% [markdown]
# ---
# title: "Módulo 5. Texto, IA y de la ciencia a la política"
# short_title: "M5. Texto, IA y política"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/modulos/05-texto-politica.ipynb)
#
# Los títulos y resúmenes contienen lo que las citas no dicen: de qué trata cada trabajo. El análisis de texto permite detectar temas, medir la especialización de un país, seguir tendencias y encontrar vacíos, y los modelos de lenguaje lo hacen a una escala antes imposible. Pero un tema detectado es una construcción del método, y una clasificación automática necesita validación. Este módulo presenta esos métodos, los aplica a la GRD de los seis países y cierra el recorrido con la pregunta que motiva la cienciometría aplicada: cómo llega la ciencia a la política.
#
# **Objetivos de aprendizaje.** Al terminar podrás:
# 1. Preparar títulos y resúmenes para el análisis y declarar qué parte del corpus queda fuera.
# 2. Detectar temas con LDA y con *embeddings*, y comparar los resultados.
# 3. Medir la especialización temática de un país con el índice de ventaja relativa.
# 4. Identificar temas que crecen y términos en ráfaga.
# 5. Validar una clasificación automática y reportar su acuerdo.
# 6. Explicar los modelos de uso de la evidencia en la política y conectar el diagnóstico con decisiones.
#
# **Caso.** Laboratorio integrador sobre la GRD de Colombia comparada con Brasil, México, Chile, Argentina y Perú.
#
# :::{note} Entorno
# Este cuaderno usa modelos de *embeddings* (sentence-transformers, que instala PyTorch) y litstudy. En el libro se ejecuta con el entorno opcional `ia` (`pixi run -e ia …`); en Colab, la celda de preparación instala litstudy, y sentence-transformers ya viene instalado.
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
    os.chdir("/content/cienciometria/modulos")
    from cienciometria.colab import preparar
    preparar()
    # litstudy 1.0.6 necesita bibtexparser 1.x
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "litstudy", "bibtexparser<2"], check=True)

# %%
import re
import warnings
from collections import Counter

import numpy as np
import pandas as pd
import plotly.express as px
from IPython.display import Markdown, display
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.metrics import adjusted_rand_score, cohen_kappa_score

from cienciometria import PAISES, SALIDAS, verificar
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota
from cienciometria.temas import tema

warnings.filterwarnings("ignore", category=FutureWarning)
T = tema("desastres")
SAL = SALIDAS / "modulos"; SAL.mkdir(parents=True, exist_ok=True)
obras = pd.read_parquet(T.procesados / "obras.parquet")
obra_pais = pd.read_parquet(T.procesados / "obra_pais.parquet")
ods = pd.read_parquet(T.procesados / "ods.parquet")
obra_pais["nombre"] = obra_pais.pais.map(PAISES)
verificar(len(obras) > 20000, f"corpus de GRD: {len(obras):,} obras".replace(",", "."))

# %% [markdown]
# ## A. El texto como dato
#
# El análisis usa título más resumen. El [Módulo 2](02-limpieza.ipynb) mostró que tres de cada diez registros no traen resumen en abierto, sobre todo los de revistas de Elsevier. Además, los modelos de esta sección funcionan en un solo idioma. Se trabaja con los registros en inglés y con resumen, y se declara qué parte de cada país queda fuera.

# %%
obras["texto"] = obras.titulo.fillna("") + ". " + obras.resumen.fillna("")
apto = (obras.resumen.fillna("").str.len() >= 50) & (obras.idioma == "en")
corpus = obras[apto].reset_index(drop=True)
cob = (obra_pais.merge(obras[["work_id"]].assign(apto=apto), on="work_id").groupby("nombre").apto.mean()
       .mul(100).round(1).rename("% de obras analizables (inglés, con resumen)").to_frame())
verificar(len(corpus) > 10000, f"{len(corpus):,} obras analizables ({len(corpus) / len(obras):.0%} del corpus)".replace(",", "."))
cob

# %% [markdown]
# ## B. Teoría y métodos
#
# ### B.1 Del recuento de palabras a los *embeddings*
#
# La representación más simple de un documento es la **bolsa de palabras**: cuántas veces aparece cada término. La ponderación **TF-IDF** rebaja los términos que aparecen en todos los documentos y resalta los característicos; la similitud del coseno entre dos vectores TF-IDF mide cuánto vocabulario comparten. Su límite es que «inundación» y «crecida» son dimensiones distintas aunque signifiquen casi lo mismo.
#
# Los ***embeddings*** de oraciones resuelven ese límite: un modelo de lenguaje entrenado para que textos de significado parecido queden cerca proyecta cada documento en un espacio de unos cientos de dimensiones. Sentence-BERT adaptó los transformadores a esa tarea con redes siamesas [@reimers2019]; el modelo `all-MiniLM-L6-v2` que usa este módulo es pequeño (384 dimensiones) y corre en una computadora personal.
#
# ### B.2 Modelado de temas
#
# **LDA** (*Latent Dirichlet Allocation*) supone que cada documento mezcla varios temas y cada tema es una distribución de palabras, y estima ambas cosas a partir de los recuentos [@blei2003]. **BERTopic** sigue otra ruta: agrupa los *embeddings* de los documentos y describe cada grupo con las palabras más características de sus documentos, mediante un TF-IDF calculado por grupo (c-TF-IDF) [@grootendorst2022]. Este módulo reproduce esa idea con *k-means* sobre los *embeddings* y un c-TF-IDF propio, sin instalar BERTopic. En ambos casos el número de temas lo decide el analista, y un tema solo es válido si sus documentos, leídos, tratan de lo mismo.
#
# ### B.3 Especialización
#
# El **índice de ventaja comparativa revelada** (RCA), tomado de la economía del comercio internacional [@balassa1965], divide la participación de un tema en la producción de un país entre su participación en la producción total. Un RCA mayor que 1 indica especialización relativa. Es el mismo índice del mapa de citación directa del [Módulo 4](04-redes.ipynb), ahora sobre temas de texto.
#
# ### B.4 Dinámica temporal
#
# Un tema puede crecer de forma sostenida o tener una **ráfaga**: un periodo en el que su frecuencia sube de forma abrupta. Kleinberg modeló las ráfagas como un autómata con un estado de base y uno de alta intensidad, con un costo por cambiar de estado; el camino de menor costo indica cuándo empieza y termina una ráfaga [@kleinberg2003]. CiteSpace usa este método para detectar frentes emergentes [@chen2006].
#
# ### B.5 La IA en la cienciometría: promesas y validación
#
# Los modelos de lenguaje ya clasifican documentos, extraen entidades, resumen y etiquetan temas a gran escala. La programación de la ESSS 2026 dedica un día entero al análisis de texto y una sesión a servicios bibliométricos con IA. Los riesgos son conocidos: inventar etiquetas o referencias, reproducir sesgos del entrenamiento (idioma, región) y dar falsa precisión. La regla de trabajo es la misma que para cualquier instrumento: **validar contra un juicio humano en una muestra** y reportar el acuerdo. El coeficiente **kappa de Cohen** mide el acuerdo entre dos clasificadores corregido por el que se esperaría por azar [@cohen1960]: 0 es azar, 1 es acuerdo perfecto, y por encima de 0,6 suele considerarse sustancial.
#
# Herramientas como **litstudy** [@heldens2022] empaquetan el flujo de un estudio de literatura (carga desde Scopus, Crossref o archivos RIS/BibTeX, estadísticas, redes y temas con NMF o LDA) para usarlo desde un cuaderno.
#
# ### B.6 De la ciencia a la política
#
# Que una investigación influya en una decisión no es automático ni directo. Weiss distinguió siete significados del «uso de la investigación» en la política, que se suelen resumir en tres: **instrumental** (la evidencia decide una medida concreta), **conceptual** (cambia cómo se entiende un problema, a menudo de forma lenta y difusa) y **simbólico** o político (se cita para legitimar una decisión ya tomada) [@weiss1979]. El uso conceptual es el más frecuente y el más difícil de medir.
#
# Esa discusión se inscribe en una pregunta más amplia: cómo se organiza la producción de conocimiento útil. El **Modo 2** describe un conocimiento producido en el contexto de su aplicación, transdisciplinario y evaluado también por su utilidad social [@gibbons1994]; la **triple hélice** pone el foco en las relaciones entre universidad, empresa y Estado [@etzkowitz2000]; los **sistemas nacionales de innovación** estudian las instituciones y los vínculos que hacen que el conocimiento circule en un país [@lundvall1992]. La GRD es un caso típico de Modo 2: el conocimiento del riesgo se produce y se usa entre universidades, servicios geológicos y meteorológicos, autoridades de gestión del riesgo y comunidades.
#
# Medir el **impacto social** de la investigación es más difícil que medir su impacto científico [@bornmann2013]. La traza más usada son las citas en documentos de política, que la base Overton recoge a escala mundial [@szomszor2022]. La cadena que organiza el libro es esta:
#
# ```{mermaid}
# flowchart LR
#   A[Producción científica<br/>Módulos 1–4] --> B[Visibilidad<br/>citas, altmetría]
#   B --> C[Contacto con el proceso<br/>de política]
#   C --> D[Incorporación<br/>citas y lenguaje en documentos<br/>caps. 5–6]
#   D --> E[Cambio de política<br/>instrumentos, inversión]
#   D -.->|atribución| F[Juicio de contribución<br/>cap. 7]
# ```
#
# Cada eslabón deja trazas distintas y cada traza tiene un método. El riesgo es confundir **atención** con **influencia**: por eso la atribución combina trazas cuantitativas con *process tracing* y análisis de contribución [@vanevera1997; @beach2013; @mayne2012; @befani2017], como desarrolla el [cap. 7](../capitulos/07-atribucion-monitoreo.ipynb).
#
# ## C. Laboratorio integrador: diagnóstico de la GRD en Colombia
#
# **Pregunta.** ¿En qué se especializa Colombia en GRD, qué temas crecen y qué vacíos hay frente a los otros cinco países?
#
# ### C.1 Vocabulario característico de cada país

# %%
tfidf = TfidfVectorizer(stop_words="english", min_df=10, max_df=0.4, ngram_range=(1, 2), sublinear_tf=True)
X = tfidf.fit_transform(corpus.texto)
vocab = np.array(tfidf.get_feature_names_out())
pais_doc = obra_pais.merge(corpus[["work_id"]].reset_index(), on="work_id")
distintivos = {}
for nombre, g in pais_doc.groupby("nombre"):
    dentro_ = np.asarray(X[g["index"].unique()].mean(axis=0)).ravel()
    fuera = np.asarray(X[np.setdiff1d(np.arange(X.shape[0]), g["index"].unique())].mean(axis=0)).ravel()
    distintivos[nombre] = ", ".join(vocab[np.argsort(dentro_ - fuera)[::-1][:10]])
pd.Series(distintivos, name="términos más característicos (TF-IDF del país − resto)").to_frame()

# %% [markdown]
# Los términos característicos ya dibujan la geografía del riesgo de cada país: nombres de cordilleras, cuencas, volcanes, ciudades y fenómenos regionales. Es un primer paso, todavía sin temas.
#
# ### C.2 Temas con LDA

# %%
K = 15
cv = CountVectorizer(stop_words="english", min_df=10, max_df=0.4)
Xc = cv.fit_transform(corpus.texto)
lda = LatentDirichletAllocation(n_components=K, random_state=0, learning_method="online", batch_size=512, max_iter=10)
theta = lda.fit_transform(Xc)
vc = np.array(cv.get_feature_names_out())
temas_lda = pd.DataFrame({"tema LDA": range(K),
                          "palabras principales": [", ".join(vc[np.argsort(c)[::-1][:8]]) for c in lda.components_],
                          "obras (tema dominante)": np.bincount(theta.argmax(axis=1), minlength=K)}).set_index("tema LDA")
temas_lda.sort_values("obras (tema dominante)", ascending=False)

# %% [markdown]
# ### C.3 Temas con *embeddings* y c-TF-IDF
#
# La primera ejecución calcula los *embeddings* de todas las obras analizables (unos minutos en una computadora personal, menos en Colab con GPU) y los guarda; las siguientes los leen del disco.

# %%
ruta_emb = T.procesados / "embeddings_minilm.npy"
if ruta_emb.exists() and np.load(ruta_emb).shape[0] == len(corpus):
    E = np.load(ruta_emb)
else:
    from sentence_transformers import SentenceTransformer
    modelo = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    E = modelo.encode(corpus.texto.tolist(), batch_size=128, show_progress_bar=False, normalize_embeddings=True)
    np.save(ruta_emb, E)
verificar(E.shape == (len(corpus), 384), f"embeddings de {E.shape[0]:,} obras en 384 dimensiones".replace(",", "."))

km = KMeans(n_clusters=K, random_state=0, n_init=10).fit(E)
corpus["tema"] = km.labels_

def ctfidf(textos_por_grupo, n=8):
    """c-TF-IDF: TF-IDF donde cada «documento» es la concatenación de un grupo."""
    cvg = CountVectorizer(stop_words="english", min_df=5, ngram_range=(1, 2)).fit(corpus.texto)
    tf = cvg.transform(textos_por_grupo).toarray().astype(float)
    tf = tf / tf.sum(axis=1, keepdims=True)
    idf = np.log(1 + tf.shape[0] / (tf > 0).sum(axis=0).clip(min=1))
    w = tf * idf; v = np.array(cvg.get_feature_names_out())
    return [", ".join(v[np.argsort(f)[::-1][:n]]) for f in w]

etiquetas = ctfidf(corpus.groupby("tema").texto.apply(" ".join).tolist())
temas_emb = pd.DataFrame({"tema": range(K), "palabras c-TF-IDF": etiquetas,
                          "obras": corpus.tema.value_counts().sort_index().values}).set_index("tema")
corto = {k: ", ".join(e.split(", ")[:3]) for k, e in enumerate(etiquetas)}
temas_emb.sort_values("obras", ascending=False)

# %%
ari = adjusted_rand_score(theta.argmax(axis=1), corpus.tema)
print(f"Acuerdo entre el tema dominante de LDA y el grupo de embeddings (ARI): {ari:.2f}")

# %% [markdown]
# Los dos métodos coinciden solo en parte (ARI de 0,29): LDA agrupa por vocabulario compartido y los *embeddings* por el significado del documento completo. Ninguno es «el verdadero»: los temas de *embeddings* suelen ser más fáciles de leer, y los de LDA dan a cada documento una mezcla de temas. Leer ambas tablas revela además **problemas de datos**: LDA forma un tema con palabras vacías del español y el portugués («la, en, el, da, los, que»), señal de resúmenes en esos idiomas etiquetados como inglés [@cespedes2025]; y ambos métodos encuentran temas ajenos al riesgo de desastres que entraron por palabras ambiguas de la consulta: la recuperación mejorada de petróleo (*polymer flooding*) y la COVID-19 (la «tormenta de citocinas», *cytokine storm*). Esos temas se marcan como falsos positivos y se excluyen de la especialización y de las tendencias.

# %%
FUERA = [k for k, e in enumerate(etiquetas) if re.search(r"oil recovery|covid|patients", e)]
temas_validos = [k for k in range(K) if k not in FUERA]
verificar(len(FUERA) >= 1, "temas fuera del alcance (falsos positivos de la consulta): " + "; ".join(corto[k] for k in FUERA))
print(f"Obras en temas fuera del alcance: {corpus.tema.isin(FUERA).sum():,} ({corpus.tema.isin(FUERA).mean():.1%} del corpus analizable)".replace(",", "."))
#
# ### C.4 Especialización: ¿en qué se especializa Colombia?

# %%
tp = obra_pais.merge(corpus.loc[corpus.tema.isin(temas_validos), ["work_id", "tema"]], on="work_id")
tab = tp.pivot_table(index="tema", columns="nombre", values="work_id", aggfunc="count", fill_value=0)
rca = tab.div(tab.sum(axis=0), axis=1).div(tab.sum(axis=1) / tab.values.sum(), axis=0)
rca.index = [f"{k}: {corto[k]}" for k in rca.index]
fig = px.imshow(rca.round(2), text_auto=True, color_continuous_scale="RdBu", color_continuous_midpoint=1, aspect="auto",
                labels={"color": "RCA"}, title="Ventaja relativa por tema (RCA): 1 = promedio de los seis países")
fig.update_layout(height=140 + 34 * len(rca), margin=dict(l=330))
nota(fig, "Temas: k-means (k = 15) sobre embeddings all-MiniLM-L6-v2 de título y resumen; obras en inglés con resumen.")
fig.show()

# %%
rca_co = rca["Colombia"].sort_values(ascending=False)
pd.DataFrame({"RCA Colombia": rca_co.round(2), "obras de Colombia": tab["Colombia"].reindex([int(i.split(":")[0]) for i in rca_co.index]).values})

# %% [markdown]
# ### C.5 Tendencias: ¿qué temas crecen?

# %%
anual = corpus[corpus.tema.isin(temas_validos)].groupby(["anio", "tema"]).size().unstack(fill_value=0)
cuota = anual.div(anual.sum(axis=1), axis=0)
tendencia = pd.DataFrame([{"tema": f"{k}: {corto[k]}",
                           "cambio anual de la cuota (puntos %)": round(stats.linregress(cuota.index, cuota[k] * 100).slope, 2),
                           "cuota 2015–2017 (%)": round(cuota.loc[2015:2017, k].mean() * 100, 1),
                           "cuota 2022–2024 (%)": round(cuota.loc[2022:2024, k].mean() * 100, 1)} for k in cuota.columns])
tendencia.sort_values("cambio anual de la cuota (puntos %)", ascending=False).set_index("tema")

# %% [markdown]
# ### C.6 Ráfagas de palabras clave (Kleinberg)
#
# Se implementa la versión por lotes del modelo de Kleinberg con dos estados: en cada año, la proporción de obras que usan una palabra clave es la de base o la multiplica por *s* = 2; cambiar al estado alto cuesta γ ln *n*. El camino de menor costo (algoritmo de Viterbi) marca los años en ráfaga.

# %%
def rafaga(r, d, s=2.0, gamma=1.0):
    """Kleinberg (2003), versión por lotes con dos estados. r: aciertos por periodo; d: total por periodo."""
    r, d = np.asarray(r, float), np.asarray(d, float)
    p0 = r.sum() / d.sum(); p1 = min(0.9999, s * p0)
    def costo(p):
        return -(stats.binom.logpmf(r, d.astype(int), p))
    c = np.vstack([costo(p0), costo(p1)])
    trans = gamma * np.log(len(r))
    n = len(r); acum = np.zeros((2, n)); prev = np.zeros((2, n), int)
    acum[:, 0] = c[:, 0] + np.array([0, trans])
    for t in range(1, n):
        for j in (0, 1):
            opciones = acum[:, t - 1] + np.array([trans if (i < j) else 0 for i in (0, 1)])
            prev[j, t] = np.argmin(opciones); acum[j, t] = opciones.min() + c[j, t]
    estados = [int(np.argmin(acum[:, -1]))]
    for t in range(n - 1, 0, -1):
        estados.append(prev[estados[-1], t])
    return np.array(estados[::-1])

pcl = obras[["work_id", "anio", "palabras_clave"]].dropna()
pcl = pcl.assign(k=pcl.palabras_clave.str.lower().str.split("; ")).explode("k")
anios = np.arange(2015, 2025)
tot = obras.groupby("anio").size().reindex(anios)
frecuentes = pcl.k.value_counts().loc[lambda s: s >= 60].index
rafagas = []
for k in frecuentes:
    r = pcl[pcl.k == k].groupby("anio").work_id.nunique().reindex(anios, fill_value=0)
    est = rafaga(r.values, tot.values)
    if est.any():
        a = anios[est == 1]
        rafagas.append({"palabra clave": k, "obras": int(r.sum()), "ráfaga": f"{a.min()}–{a.max()}"})
rafagas = pd.DataFrame(rafagas)
verificar(len(rafagas) > 0, f"{len(rafagas)} palabras clave frecuentes con ráfaga entre {len(frecuentes)} analizadas")
rafagas.sort_values(["ráfaga", "obras"], ascending=[False, False]).head(15).set_index("palabra clave")

# %% [markdown]
# Las ráfagas recientes señalan lo que la comunidad empezó a estudiar con intensidad. En 2023–2024 aparecen la adaptación al cambio climático, la reducción del riesgo de desastres, los eventos extremos, las olas de calor terrestres y marinas, la resiliencia y la participación comunitaria y el ordenamiento territorial; y, en el plano del método, las redes neuronales y los bosques aleatorios. Es decir, la GRD de la región se desplaza de la amenaza física hacia el riesgo climático y social, y adopta el aprendizaje automático. Una ráfaga puede responder a un evento (un sismo, un fenómeno de El Niño intenso), a una técnica nueva o a una agenda de financiación; el método no distingue entre ellas.
#
# ### C.7 Clasificación por amenaza con IA, validada
#
# Se clasifica cada obra colombiana por amenaza principal de dos maneras independientes: **(a)** con reglas de palabras clave en título y resumen y **(b)** con el modelo de *embeddings*, asignando la amenaza cuya descripción está más cerca del documento (clasificación sin ejemplos o *zero-shot*). Luego se mide el acuerdo con kappa en las obras donde ambos asignan una amenaza.

# %%
AMENAZAS = {
    "sismo": (r"earthquake|seismic|seism", "earthquakes, seismic hazard and ground shaking"),
    "volcán": (r"volcan|eruption|lahar|pyroclastic", "volcanic eruptions, lahars and volcanic hazard"),
    "deslizamiento": (r"landslide|mass movement|debris flow|slope failure", "landslides, debris flows and slope instability"),
    "inundación": (r"flood", "floods, river flooding and inundation"),
    "sequía": (r"drought", "drought and water scarcity"),
    "costera": (r"coastal|sea level|tsunami|storm surge", "coastal hazards, sea level rise, storm surge and tsunami"),
    "incendio": (r"wildfire|forest fire", "wildfires and forest fires"),
}
co = corpus[corpus.work_id.isin(obra_pais.loc[obra_pais.pais == "CO", "work_id"])].copy()
texto_min = co.texto.str.lower()
conteos = pd.DataFrame({k: texto_min.str.count(p) for k, (p, _) in AMENAZAS.items()})
co["regla"] = np.where(conteos.max(axis=1) > 0, conteos.idxmax(axis=1), None)

from sentence_transformers import SentenceTransformer
modelo = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
P = modelo.encode([d for _, d in AMENAZAS.values()], normalize_embeddings=True)
sim = E[co.index] @ P.T
co["ia"] = np.where(sim.max(axis=1) > 0.25, np.array(list(AMENAZAS))[sim.argmax(axis=1)], None)
ambos = co.dropna(subset=["regla", "ia"])
kappa = cohen_kappa_score(ambos.regla, ambos.ia)
verificar(len(ambos) > 500, f"{len(ambos)} obras colombianas clasificadas por ambos métodos")
print(f"Kappa de Cohen entre reglas y embeddings: {kappa:.2f}  (acuerdo bruto: {(ambos.regla == ambos.ia).mean():.0%})")
pd.crosstab(ambos.regla, ambos.ia, rownames=["reglas"], colnames=["embeddings"])

# %% [markdown]
# Un kappa de 0,75 indica un acuerdo **sustancial** entre dos métodos que no se miraron entre sí. Pero el acuerdo global esconde diferencias sistemáticas. Las reglas asignan «inundación» a obras que los *embeddings* consideran de sequía o de incendios: son obras que mencionan inundaciones de paso, o que estudian la alternancia de extremos hidrológicos. Y las obras de **amenazas en cadena** (un sismo que dispara deslizamientos o un tsunami) reciben etiquetas distintas porque tratan de varias amenazas a la vez. El resultado cambia la foto: con reglas, la inundación es la amenaza más estudiada en Colombia; con *embeddings*, la sequía. Para un informe, el paso siguiente es una muestra revisada por una persona experta, contra la cual se mide cada método.

# %%
dist = pd.DataFrame({"reglas": co.regla.value_counts(normalize=True), "embeddings": co.ia.value_counts(normalize=True)}).mul(100).round(1)
dist.sort_values("reglas", ascending=False)

# %% [markdown]
# ### C.8 Vacíos: amenazas estudiadas en Colombia frente a los otros países

# %%
corpus_min = corpus.texto.str.lower()
pais_obra = obra_pais.groupby("work_id").pais.apply(set)
mat = pd.DataFrame({k: corpus_min.str.contains(p) for k, (p, _) in AMENAZAS.items()})
mat["work_id"] = corpus.work_id
filas = []
for iso, nombre in PAISES.items():
    sub = mat[mat.work_id.map(lambda w: iso in pais_obra.get(w, set()))]
    filas.append(sub[list(AMENAZAS)].mean().mul(100).rename(nombre))
cobertura = pd.DataFrame(filas).round(1)
cobertura.loc["Colombia ÷ promedio de los otros cinco"] = (cobertura.loc["Colombia"] / cobertura.drop("Colombia").mean()).round(2)
cobertura

# %% [markdown]
# La tabla muestra la atención relativa de cada país a cada amenaza (porcentaje de obras que la mencionan). Frente al promedio de los otros cinco, Colombia estudia casi el doble los deslizamientos (1,8) y algo más las inundaciones, y menos los incendios forestales (0,5), la sequía (0,7) y las amenazas costeras (0,8). Un cociente bajo no es por sí mismo un vacío: un vacío es una amenaza con mucho **riesgo** y poca **investigación**. Para afirmarlo hace falta cruzar esta tabla con datos de pérdidas e impactos por amenaza (por ejemplo, los registros de DesInventar o de la autoridad nacional de gestión del riesgo), que este libro no incluye. El ejercicio 3 lo propone.
#
# ### C.9 litstudy: el mismo flujo con una herramienta empaquetada

# %%
import tempfile, pathlib, litstudy
tmp = pathlib.Path(tempfile.mkdtemp()) / "co.csv"
co[["titulo", "resumen", "anio"]].rename(columns={"titulo": "title", "resumen": "abstract", "anio": "year"}).to_csv(tmp, index=False)
docs = litstudy.load_csv(str(tmp), title_field="title", abstract_field="abstract", date_field="year")
corpus_ls = litstudy.build_corpus(docs, ngram_threshold=0.8)
nmf = litstudy.train_nmf_model(corpus_ls, 8, max_iter=200)
verificar(len(docs) == len(co), f"litstudy cargó {len(docs)} documentos colombianos")
pd.DataFrame({"tema NMF (litstudy)": range(8),
              "palabras": [", ".join(nmf.best_tokens_for_topic(i)[:7]) for i in range(8)]}).set_index("tema NMF (litstudy)")

# %% [markdown]
# litstudy reproduce en pocas líneas la carga, la limpieza y el modelado de temas (aquí con NMF, factorización de matrices no negativas). Su ventaja es la rapidez para un estudio exploratorio; su límite, que no lee OpenAlex directamente y que esconde decisiones (umbral de n-gramas, palabras vacías) que conviene conocer.
#
# ### C.10 Hacia la política: alineación con los ODS

# %%
ods_p = obra_pais.merge(ods[ods.score >= 0.5], on="work_id")
tabla_ods = (ods_p.groupby(["nombre", "ods"]).work_id.nunique().unstack(fill_value=0)
             .div(obra_pais.groupby("nombre").work_id.nunique(), axis=0).mul(100).round(1))
principales = tabla_ods.mean().sort_values(ascending=False).head(6).index
tabla_ods[principales]

# %% [markdown]
# OpenAlex asigna los Objetivos de Desarrollo Sostenible con un clasificador automático, así que esta tabla hereda sus errores. Aun así muestra el anclaje de la investigación sobre GRD en la acción climática (ODS 13) y en otros objetivos. Que una obra se alinee con un ODS no significa que influya en la política: es el primer eslabón de la cadena de B.6. Para seguir las trazas de influencia (citas en documentos de política, menciones en Wikipedia, lenguaje compartido con la normativa), el flujo de seguridad alimentaria aplica esos métodos en los [caps. 5](../capitulos/05-ciencia-politica.ipynb), [6](../capitulos/06-textos-politica.ipynb) y [7](../capitulos/07-atribucion-monitoreo.ipynb).
#
# ### C.11 Nota de política (generada con las cifras de los cinco módulos)

# %%
perfil = pd.read_csv(SAL / "perfil_paises_grd.csv", index_col=0)
top_co = rca_co.head(3)
crece = tendencia.sort_values("cambio anual de la cuota (puntos %)", ascending=False).head(2).tema.tolist()
co_p = perfil.loc["Colombia"]
n_co = f"{int(co_p['P completo']):,}".replace(",", ".")
coma = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")  # decimales con coma, como el resto del libro
display(Markdown(f"""
**Producción científica colombiana en gestión del riesgo de desastres, 2015–2024: nota de una página**

1. **Volumen.** Colombia publicó {n_co} artículos sobre amenazas y riesgo de desastres registrados en OpenAlex con la ecuación del libro, el quinto volumen de los seis países (por delante de Perú). La producción crece, pero el conteo depende de la fuente: Scopus encuentra menos y solo comparte la mitad de los DOI (Módulo 1).
2. **Impacto.** Su impacto normalizado es alto: PP top 10 % de {coma(co_p['PP top 10 %'])} % (IC 95 % {co_p['IC 95 %'].replace('.', ',')}) y MNCS de {coma(co_p['MNCS (media FWCI)'], 2)}, tercero entre los seis. Ese impacto está muy asociado a la colaboración internacional ({co_p['% colaboración internacional']:.0f} % de las obras), sobre todo con Estados Unidos y España (Módulo 3).
3. **Estructura.** La Universidad Nacional de Colombia es el principal puente de la red de colaboración; los frentes de investigación cubren geodinámica andina, El Niño y La Niña, volcanes, deslizamientos, erosión costera e inundaciones urbanas (Módulo 4).
4. **Especialización.** Por texto, los temas con mayor ventaja relativa de Colombia son: {"; ".join(i.split(": ", 1)[1] for i in top_co.index)} (Módulo 5).
5. **Tendencias.** Entre los temas que más ganan participación en el conjunto de los seis países están: {"; ".join(t.split(": ", 1)[1] for t in crece)}. Las palabras clave en ráfaga en 2023–2024 apuntan a adaptación climática, eventos extremos, olas de calor, resiliencia comunitaria y aprendizaje automático.
6. **Amenazas.** Frente a los otros cinco países, Colombia estudia casi el doble los deslizamientos y menos los incendios forestales y la sequía.
7. **Advertencias.** Tres de cada diez registros no tienen resumen en abierto; la consulta trae algunos falsos positivos (geología de cuencas, recuperación de petróleo, COVID-19); la clasificación automática por amenaza coincide de forma sustancial con las reglas (kappa {coma(kappa, 2)}) pero con diferencias sistemáticas, y requiere una muestra revisada por expertos antes de usarse para asignar recursos.
8. **Siguiente paso.** Cruzar la especialización con los datos de pérdidas por amenaza para identificar vacíos de investigación, y rastrear la presencia de esta producción en los documentos de política nacionales y territoriales.
"""))

# %% [markdown]
# ## D. Ejercicios
#
# 1. **Conceptual.** Una entidad territorial cita un artículo sobre deslizamientos en la justificación de un plan de ordenamiento ya aprobado. Según Weiss, ¿qué tipo de uso es? ¿Qué evidencia adicional necesitarías para afirmar un uso instrumental?
# 2. **Computacional.** Toma 60 obras colombianas al azar, clasifícalas tú por amenaza principal y calcula el kappa de cada método (reglas y *embeddings*) contra tu clasificación. ¿Cuál acierta más? ¿En qué amenazas falla cada uno?
# 3. **Caso colombiano.** Consigue las pérdidas o los eventos por amenaza en Colombia para 2015–2024 (DesInventar o la autoridad nacional de gestión del riesgo). Compara la proporción de eventos o pérdidas de cada amenaza con la proporción de obras que la estudian. ¿Qué amenaza tiene más riesgo y menos investigación? Redacta un párrafo de recomendación con los cuidados del Manifiesto de Leiden.
#
# ## E. Lecturas y recursos
#
# | Tipo | Recurso |
# |---|---|
# | Artículo | @blei2003 (LDA), @reimers2019 (Sentence-BERT), @grootendorst2022 (BERTopic) |
# | Artículo | @kleinberg2003, detección de ráfagas |
# | Artículo | @weiss1979, los significados del uso de la investigación |
# | Artículo | @bornmann2013 y @szomszor2022, impacto social y citas en documentos de política |
# | Libro | @gibbons1994 (Modo 2), @lundvall1992 (sistemas nacionales de innovación); artículo @etzkowitz2000 (triple hélice) |
# | Software | [litstudy](https://nlesc.github.io/litstudy/) [@heldens2022], [sentence-transformers](https://www.sbert.net/), [BERTopic](https://maartengr.github.io/BERTopic/) |
# | Diapositivas | González-Salmón, E. (2024). *Examples of Using AI Techniques for Practical Bibliometric Purposes*. ESSS. [doi:10.5281/zenodo.13949881](https://doi.org/10.5281/zenodo.13949881) |
# | Diapositivas | Robinson-García, N. (2026). *Altmetrics and Open Science*. ESSS. [doi:10.5281/zenodo.22703576](https://doi.org/10.5281/zenodo.22703576) |
# | Programa | ESSS 2026, día temático «Text Analysis for Scientometrics» ([programa](https://esss.info/programme/)) |
#
# :::{admonition} Altmetría
# :class: note
# La altmetría mide la atención que recibe la investigación fuera de la academia: medios, redes sociales, Wikipedia, documentos de política. Atención no es calidad ni influencia: un artículo puede ser muy compartido por una controversia. Las diapositivas de Robinson-García (2026) resumen su estado actual y su relación con la ciencia abierta; el [cap. 5](../capitulos/05-ciencia-politica.ipynb) usa Wikipedia como fuente abierta de atención.
# :::
#
# ## F. Conclusiones
#
# - El texto amplía lo que las citas muestran, pero solo para la parte del corpus con resumen en abierto: la cobertura se declara por país.
# - LDA y los *embeddings* producen temas distintos y legítimos; la validez la da la lectura de los documentos.
# - El índice de ventaja relativa convierte los temas en un perfil de especialización comparable entre países.
# - Las clasificaciones con IA son útiles a escala: el acuerdo con las reglas es sustancial (kappa 0,75), pero con diferencias sistemáticas que cambian qué amenaza parece la más estudiada. Se validan con una muestra humana y se reporta el kappa.
# - Llegar a la política exige seguir trazas distintas de las citas y distinguir atención de influencia; la especialización científica solo indica vacíos cuando se cruza con datos de riesgo.
#
# Con este módulo se cierra la sección. Los flujos de [seguridad alimentaria](../capitulos/01-pipeline-datos.ipynb) y de [desastres](../desastres/00-introduccion.md) aplican estos métodos a corpus completos, con tableros y documentos de política.
#
# ## G. Quiz
#
# **1.** ¿Qué ventaja tienen los *embeddings* frente a la bolsa de palabras?
# - a) Son más fáciles de interpretar
# - b) Acercan documentos de significado parecido aunque usen palabras distintas
# - c) No necesitan un modelo previo
#
# :::{dropdown} Respuesta
# **b.** La bolsa de palabras trata cada término como una dimensión independiente; los *embeddings* capturan similitud semántica.
# :::
#
# **2.** Un RCA de 1,8 para Colombia en un tema significa…
# - a) que Colombia publica 1,8 veces más que los demás países en ese tema
# - b) que la participación del tema en la producción colombiana es 1,8 veces su participación en el total
# - c) que el tema crece un 80 %
#
# :::{dropdown} Respuesta
# **b.** Es especialización relativa, no volumen.
# :::
#
# **3.** Un kappa de Cohen de 0,4 entre dos clasificadores indica…
# - a) acuerdo moderado, por encima del azar pero lejos del perfecto
# - b) que el 40 % de las clasificaciones coincide
# - c) que uno de los dos acierta el 40 %
#
# :::{dropdown} Respuesta
# **a.** El kappa corrige el acuerdo esperado por azar; no es un porcentaje de coincidencia ni de acierto.
# :::
#
# **4.** Una autoridad cita un estudio para legitimar una decisión ya tomada. Según Weiss, es un uso…
# - a) instrumental
# - b) conceptual
# - c) simbólico o político
#
# :::{dropdown} Respuesta
# **c.** El instrumental decide una medida concreta; el conceptual cambia la comprensión del problema.
# :::
#
# **5.** ¿Qué hace falta para afirmar que una amenaza es un «vacío de investigación» en Colombia?
# - a) Que tenga pocas obras
# - b) Que tenga pocas obras en relación con su riesgo (pérdidas, eventos, población expuesta)
# - c) Que no tenga citas
#
# :::{dropdown} Respuesta
# **b.** Pocas obras pueden reflejar poco riesgo; el vacío es la desproporción entre riesgo e investigación.
# :::
#
# **6.** Según Kleinberg, una ráfaga es…
# - a) un periodo en que la frecuencia de un término sube de forma abrupta respecto de su base
# - b) cualquier término frecuente
# - c) un error en los datos
#
# :::{dropdown} Respuesta
# **a.** El modelo compara un estado de base con uno de alta intensidad y penaliza los cambios de estado.
# :::
