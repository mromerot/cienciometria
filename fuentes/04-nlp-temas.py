# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Capítulo 4. Minería de texto, modelado de temas y aprendizaje automático"
# short_title: "4. Texto, temas y aprendizaje automático"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/capitulos/04-nlp-temas.ipynb)
#
# :::{admonition} Qué entrena este capítulo
# :class: tip
# - **Analista 2 (STI Data Analytics, Big Data and AI Specialist):** *Apply machine learning and AI methods (NLP, topic modelling, network analysis) to extract insights from large unstructured text corpora*; *Python (pandas, NumPy, scikit-learn, NLTK/spaCy)*.
# - **Analista 1 (STI Policy Analysis Specialist):** *Use computational and quantitative methods including text analysis … and machine learning to analyse policy documents at scale*. El capítulo 5 aplica estas mismas técnicas a documentos de política.
# :::
#
# **Qué vas a practicar.**
# 1. Preprocesar texto científico con **spaCy**: lematización, palabras vacías y frases nominales.
# 2. Representar documentos con **TF-IDF** y descubrir temas con **NMF**, eligiendo el número de temas con un criterio explícito.
# 3. Medir la **prevalencia** de cada tema por país y detectar **temas emergentes**.
# 4. **Validar** los temas contra una clasificación externa (los *topics* de OpenAlex).
# 5. Entrenar y evaluar un **clasificador supervisado**, e interpretar sus coeficientes.
#
# **El flujo del capítulo.** Los puntos recorren el camino de los datos; cada caja indica la sección (§) donde se trabaja.
#
# :::{iframe} https://mromerot.github.io/cienciometria/flujo-04-nlp-temas.html
# :class: flujo flujo-310
# :title: Flujo de trabajo animado del capítulo 4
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
import re
import numpy as np
import pandas as pd
import plotly.express as px
import spacy
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import adjusted_mutual_info_score, classification_report, roc_auc_score
from sklearn.model_selection import cross_val_predict, StratifiedKFold
from sklearn.pipeline import make_pipeline
from cienciometria import PAISES, PROCESADOS, SALIDAS, verificar
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota

obras = pd.read_parquet(PROCESADOS / "obras.parquet")
obra_pais = pd.read_parquet(PROCESADOS / "obra_pais.parquet")
ods = pd.read_parquet(PROCESADOS / "ods.parquet")
docs = obras[(obras.resumen.str.len() > 300) & (obras.idioma == "en")].reset_index(drop=True)
print(f"Documentos con resumen en inglés: {len(docs)} de {len(obras)}")
FUENTE = "Fuente: OpenAlex (CC0). Resúmenes en inglés del corpus del capítulo 1."

# %% [markdown]
# ## 1. Preprocesamiento con spaCy
#
# `nlp.pipe` procesa por lotes y en paralelo; desactivamos el reconocimiento de entidades (no se usa aquí) para ganar velocidad. Conservamos lemas de sustantivos, adjetivos y verbos, y unimos las frases nominales frecuentes («food security» → `food_security`) para que el modelo de temas las trate como una sola unidad.

# %%
nlp = spacy.load("en_core_web_sm", disable=["ner"])
RUIDO = {"study", "result", "use", "show", "base", "also", "however", "find", "paper", "research",
         "analysis", "datum", "data", "provide", "include", "increase", "high", "low", "suggest", "et", "al",
         "aim", "approach", "method", "copyright", "elsevier", "author", "article", "license"}

def limpiar(texto):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>|http\S+", " ", texto))

lemas, frases = [], []
for doc in nlp.pipe((limpiar(t) for t in docs.resumen), batch_size=200, n_process=1):
    lemas.append(" ".join(t.lemma_.lower() for t in doc
                          if t.pos_ in {"NOUN", "PROPN", "ADJ", "VERB"} and t.is_alpha and not t.is_stop
                          and len(t) > 2 and t.lemma_.lower() not in RUIDO))
    frases.append([c.lemma_.lower() for c in doc.noun_chunks if 2 <= len(c) <= 3 and not c[0].is_stop])

frecuentes = pd.Series([f for fs in frases for f in fs]).value_counts()
frecuentes = frecuentes[frecuentes >= 25].index
for i, fs in enumerate(frases):
    extra = " ".join(f.replace(" ", "_") for f in fs if f in frecuentes)
    lemas[i] = lemas[i] + " " + extra
docs["texto"] = lemas
print("Frases nominales frecuentes (muestra):", list(frecuentes[:15]))

# %% [markdown]
# ## 2. TF-IDF y elección del número de temas
#
# NMF factoriza la matriz documento × término $X \approx W H$: $H$ da los términos de cada tema y $W$ el peso de cada tema en cada documento. Para elegir $k$ combinamos dos criterios: **coherencia** (los términos principales de un tema aparecen juntos en los documentos) y **diversidad** (los temas no repiten términos).

# %%
vec = TfidfVectorizer(min_df=5, max_df=0.5, ngram_range=(1, 1), sublinear_tf=True)
X = vec.fit_transform(docs.texto)
vocab = np.array(vec.get_feature_names_out())
binaria = (X > 0).astype(int).tocsc()
print("Matriz:", X.shape)

def coherencia_umass(H, n=10):
    pares = []
    for fila in H:
        top = fila.argsort()[::-1][:n]
        for i in range(1, n):
            for j in range(i):
                dij = binaria[:, top[i]].multiply(binaria[:, top[j]]).sum()
                pares.append(np.log((dij + 1) / binaria[:, top[j]].sum()))
    return np.mean(pares)

evaluacion = []
for k in [8, 10, 12, 15, 18, 22]:
    m = NMF(n_components=k, init="nndsvd", random_state=0, max_iter=1500).fit(X)
    tops = [set(f.argsort()[::-1][:10]) for f in m.components_]
    evaluacion.append({"k": k, "coherencia_UMass": coherencia_umass(m.components_),
                       "diversidad": len(set().union(*tops)) / (10 * k)})
evaluacion = pd.DataFrame(evaluacion).round(3)
evaluacion

# %% [markdown]
# Elegimos el $k$ que mantiene la diversidad alta (> 0,8) con la mejor coherencia. No hay un $k$ «correcto»: el criterio final es que los temas sean **interpretables y útiles** para la pregunta. Esa decisión se documenta en el informe.

# %%
cand = evaluacion[evaluacion.diversidad >= 0.8]
K = int(cand.sort_values("coherencia_UMass", ascending=False).k.iloc[0]) if len(cand) else 12
modelo = NMF(n_components=K, init="nndsvd", random_state=0, max_iter=600)
W = modelo.fit_transform(X)
H = modelo.components_
terminos = {t: ", ".join(vocab[H[t].argsort()[::-1][:8]]) for t in range(K)}
docs["tema"] = W.argmax(axis=1)
docs["peso_tema"] = W.max(axis=1) / (W.sum(axis=1) + 1e-9)
temas = pd.DataFrame({"términos principales": terminos, "documentos": docs.tema.value_counts()}).rename_axis("tema")
print("k elegido =", K)
temas

# %% [markdown]
# **Etiquetar temas** es trabajo humano: se leen los términos y los 3 documentos más representativos de cada tema. Aquí se muestra el procedimiento para los dos temas más grandes.

# %%
for t in temas.documentos.sort_values(ascending=False).index[:2]:
    print(f"\nTEMA {t}: {terminos[t]}")
    for titulo in docs[docs.tema == t].sort_values("peso_tema", ascending=False).titulo.head(3):
        print("   ·", titulo[:110])

# %% [markdown]
# ## 3. Prevalencia por país y temas emergentes

# %%
dp = docs[["work_id", "tema", "anio"]].merge(obra_pais)
dp["nombre"] = dp.pais.map(PAISES)
prev = pd.crosstab(dp.nombre, dp.tema, normalize="index").mul(100).round(1)
etiqueta_corta = {t: f"T{t}: " + ", ".join(terminos[t].split(", ")[:3]) for t in range(K)}
fig = px.imshow(prev.rename(columns=etiqueta_corta).T, text_auto=".0f", aspect="auto",
                color_continuous_scale=["#e3effc", "#257de0", "#12407a"],
                title="Peso de cada tema en la producción de cada país (% de artículos)", labels=dict(color="%", x="", y=""))
fig.update_layout(height=40 * K + 150)
nota(fig, FUENTE).show()

# %% [markdown]
# Un tema es **emergente** si su participación crece más rápido que el corpus. Se estima la pendiente de la participación anual con una regresión lineal simple.

# %%
part = pd.crosstab(docs.anio, docs.tema, normalize="index")
pend = part.apply(lambda s: np.polyfit(s.index, s.values * 100, 1)[0]).rename("pp/año").round(2)
emerg = pd.DataFrame({"pendiente (puntos %/año)": pend, "términos": pd.Series(terminos)}).sort_values(
    "pendiente (puntos %/año)", ascending=False)
emerg.head(4)

# %% [markdown]
# ## 4. Validación externa
#
# ¿Los temas de NMF capturan algo real? Se comparan con el subcampo que OpenAlex asigna a cada artículo mediante la **información mutua ajustada** (AMI: 0 = independencia, 1 = coincidencia perfecta). Un valor moderado es lo esperable: NMF agrupa por vocabulario, OpenAlex por citas y texto.

# %%
ami = adjusted_mutual_info_score(docs.subcampo.fillna("?"), docs.tema)
print(f"AMI(temas NMF, subcampo OpenAlex) = {ami:.2f}")
verificar(ami > 0.05, "los temas NMF guardan relación con la clasificación externa")
pd.crosstab(docs.tema, docs.subcampo).apply(lambda r: r.idxmax(), axis=1).rename("subcampo dominante").to_frame().join(
    temas["términos principales"])

# %% [markdown]
# ## 5. Clasificación supervisada: ¿este artículo trata de acción climática?
#
# Caso de uso real: filtrar automáticamente miles de documentos por relevancia temática. Usamos como **etiqueta débil** el ODS 13 asignado por OpenAlex (puntaje ≥ 0,4). Es una etiqueta imperfecta; en un proyecto real se validaría con 200–300 documentos codificados por personas.

# %%
clima = set(ods[(ods.ods == "Climate action") & (ods.score >= 0.4)].work_id)
y = docs.work_id.isin(clima).astype(int)
print(f"Prevalencia de la clase positiva: {y.mean():.1%}")

clf = make_pipeline(TfidfVectorizer(min_df=3, max_df=0.6, ngram_range=(1, 2), sublinear_tf=True),
                    LogisticRegression(alpha=0.25, class_weight="balanced", max_iter=2000))
cv = StratifiedKFold(5, shuffle=True, random_state=0)
proba = cross_val_predict(clf, docs.texto, y, cv=cv, method="predict_proba")[:, 1]
print(f"AUC (validación cruzada, 5 pliegues) = {roc_auc_score(y, proba):.3f}\n")
print(classification_report(y, proba >= 0.5, target_names=["otro", "clima"], digits=3))

# %% [markdown]
# **Interpretabilidad.** Un modelo lineal permite leer qué términos empujan la decisión: es la primera auditoría contra sesgos o atajos espurios.

# %%
clf.fit(docs.texto, y)
coef = pd.Series(clf[-1].coef_[0], index=clf[0].get_feature_names_out())
pd.DataFrame({"empujan a «clima»": coef.nlargest(12).index, "empujan a «otro»": coef.nsmallest(12).index})

# %% [markdown]
# **Análisis de errores.** Los falsos positivos con mayor probabilidad suelen revelar **errores de la etiqueta**, no del modelo: vale la pena leerlos.

# %%
docs["p_clima"] = proba
docs[(y == 0)].nlargest(5, "p_clima")[["titulo", "p_clima"]]

# %%
docs[["work_id", "anio", "tema", "peso_tema", "p_clima"]].to_parquet(PROCESADOS / "temas_nmf.parquet", index=False)
temas.to_csv(SALIDAS / "temas_nmf.csv")

# %% [markdown]
# :::{admonition} ¿Y los modelos de lenguaje grandes?
# :class: note
# Para clasificar o resumir con IA generativa (*AI-assisted tools*, competencia del analista 2), el flujo responsable es el mismo de este capítulo:
# 1. definir categorías con un libro de códigos;
# 2. codificar a mano una muestra de referencia;
# 3. pedir al modelo la clasificación con instrucciones y ejemplos;
# 4. medir el acuerdo modelo–humano (κ de Cohen, capítulo 5) antes de aplicarlo a todo el corpus;
# 5. documentar la versión del modelo y las instrucciones usadas.
#
# Los *embeddings* (por ejemplo `sentence-transformers`) reemplazan a TF-IDF cuando importa la semejanza de significado y no solo de vocabulario, y se combinan con UMAP + HDBSCAN (BERTopic).
# :::
#
# ## Ejercicios
#
# 1. **LDA vs NMF.** Ajusta `sklearn.decomposition.LatentDirichletAllocation` sobre conteos (`CountVectorizer`) con el mismo $k$ y compara coherencia y diversidad.
# 2. **Temas por instrumento.** Cruza los temas con la tabla `financiadores`. ¿Qué financiador concentra cada tema? ¿Hay temas sin financiamiento internacional?
# 3. **Otro clasificador.** Repite la sección 5 para el ODS 2 (*Zero hunger*) y compara el AUC. ¿Por qué es más difícil o más fácil?
# 4. **Etiqueta de oro.** Toma 50 artículos al azar, codifícalos tú mismo como clima/no clima y calcula el acuerdo con la etiqueta de OpenAlex y con el clasificador.
