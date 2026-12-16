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
# **Qué vas a practicar.**
# 1. Preprocesar texto científico con **spaCy**: lematización, palabras vacías y frases nominales.
# 2. Representar documentos con **TF-IDF** y descubrir temas con **NMF**, eligiendo el número de temas con un criterio explícito.
# 3. Medir la **prevalencia** de cada tema por país y detectar **temas emergentes**.
# 4. **Validar** los temas contra una clasificación externa (los *topics* de OpenAlex).
# 5. Entrenar y evaluar un **clasificador supervisado**, e interpretar sus coeficientes.
#
# Este capítulo parte de las tablas `obras`, `obra_pais` y `ods` que el capítulo 1 ya dejó guardadas en disco (formato Parquet, en `datos/procesados/`); aquí solo se leen desde ahí, no se vuelven a descargar de la API.
#
# **El flujo del capítulo.** Los puntos recorren el camino de los datos; cada caja indica la sección (§) donde se trabaja.
#
# :::{iframe} https://mromerot.github.io/cienciometria/flujo-04-nlp-temas.html
# :class: flujo flujo-310
# :title: Flujo de trabajo animado del capítulo 4
# :width: 100%
# :::
#
# :::{note} Teoría y contexto
# La teoría del análisis de texto, el modelado de temas y los modelos de lenguaje está en el [Módulo 5](../modulos/05-texto-politica.ipynb).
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
import re  # módulo de expresiones regulares, para limpiar el texto de los resúmenes
import numpy as np  # cálculo numérico; se usa con el alias np
import pandas as pd  # librería de tablas de datos (DataFrames); se usa con el alias pd
import plotly.express as px  # gráficos interactivos; se usa con el alias px
import spacy  # librería de procesamiento de lenguaje natural (lematización, part-of-speech, frases nominales)
from sklearn.decomposition import NMF  # factorización de matrices no negativas: el modelo de temas de este capítulo
from sklearn.feature_extraction.text import TfidfVectorizer  # convierte textos en una matriz documento × término ponderada por TF-IDF
from sklearn.linear_model import LogisticRegression  # clasificador lineal usado en la sección 5
from sklearn.metrics import adjusted_mutual_info_score, classification_report, roc_auc_score  # métricas: comparación de agrupamientos, reporte de clasificación y área bajo la curva ROC
from sklearn.model_selection import cross_val_predict, StratifiedKFold  # validación cruzada estratificada y predicciones "fuera de pliegue"
from sklearn.pipeline import make_pipeline  # encadena el vectorizador y el clasificador en un solo objeto
from cienciometria import PAISES, PROCESADOS, SALIDAS, verificar  # paquete propio: nombres de países, rutas de datos procesados y de salidas, y función de controles de calidad
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota  # paquete propio: paleta de colores por país y función que añade la nota de fuente a un gráfico

obras = pd.read_parquet(PROCESADOS / "obras.parquet")  # lee de disco la tabla de obras que el capítulo 1 guardó en datos/procesados/
obra_pais = pd.read_parquet(PROCESADOS / "obra_pais.parquet")  # lee de disco la tabla obra-país del capítulo 1
ods = pd.read_parquet(PROCESADOS / "ods.parquet")  # lee de disco la tabla obra-ODS del capítulo 1
docs = obras[(obras.resumen.str.len() > 300) & (obras.idioma == "en")].reset_index(drop=True)  # filtra solo obras con resumen largo (más de 300 caracteres) y en inglés; reinicia el índice
print(f"Documentos con resumen en inglés: {len(docs)} de {len(obras)}")  # imprime cuántas obras quedaron tras el filtro, de cuántas en total
FUENTE = "Fuente: OpenAlex (CC0). Resúmenes en inglés del corpus del capítulo 1."  # texto de la nota de fuente que se añade a los gráficos de este capítulo

# %% [markdown]
# ## 1. Preprocesamiento con spaCy
#
# `nlp.pipe` procesa por lotes y en paralelo; desactivamos el reconocimiento de entidades (no se usa aquí) para ganar velocidad. Conservamos lemas de sustantivos, adjetivos y verbos, y unimos las frases nominales frecuentes («food security» → `food_security`) para que el modelo de temas las trate como una sola unidad. El resultado (la columna `texto` que se agrega a `docs`) queda solo en memoria, como parte del DataFrame de pandas: esta sección no guarda nada en disco.
#
# - **[Linguistic Features](https://spacy.io/usage/linguistic-features)** — documentación oficial de spaCy sobre lematización, categorías gramaticales (`pos_`) y frases nominales (`noun_chunks`), los atributos que usa esta sección.

# %%
nlp = spacy.load("en_core_web_sm", disable=["ner"])  # carga el modelo de spaCy en inglés; desactiva el reconocedor de entidades (no se usa aquí) para ganar velocidad
RUIDO = {"study", "result", "use", "show", "base", "also", "however", "find", "paper", "research",
         "analysis", "datum", "data", "provide", "include", "increase", "high", "low", "suggest", "et", "al",
         "aim", "approach", "method", "copyright", "elsevier", "author", "article", "license"}  # palabras frecuentes pero poco informativas, típicas del lenguaje genérico de un artículo científico; se excluyen de los lemas

def limpiar(texto):  # quita etiquetas HTML, URLs y espacios repetidos de un resumen, antes de pasarlo a spaCy
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>|http\S+", " ", texto))

lemas, frases = [], []  # listas donde se acumulan, por documento, el texto lematizado y las frases nominales detectadas
for doc in nlp.pipe((limpiar(t) for t in docs.resumen), batch_size=200, n_process=1):  # procesa los resúmenes ya limpios con spaCy, en lotes
    lemas.append(" ".join(t.lemma_.lower() for t in doc
                          if t.pos_ in {"NOUN", "PROPN", "ADJ", "VERB"} and t.is_alpha and not t.is_stop
                          and len(t) > 2 and t.lemma_.lower() not in RUIDO))  # une los lemas en minúscula de sustantivos, nombres propios, adjetivos y verbos, descartando palabras vacías, muy cortas o de la lista RUIDO
    frases.append([c.lemma_.lower() for c in doc.noun_chunks if 2 <= len(c) <= 3 and not c[0].is_stop])  # guarda las frases nominales de 2 o 3 palabras que no empiezan con una palabra vacía

frecuentes = pd.Series([f for fs in frases for f in fs]).value_counts()  # cuenta cuántas veces aparece cada frase nominal en todo el corpus
frecuentes = frecuentes[frecuentes >= 25].index  # conserva solo las frases que aparecen al menos 25 veces
for i, fs in enumerate(frases):  # recorre las frases nominales detectadas en cada documento
    extra = " ".join(f.replace(" ", "_") for f in fs if f in frecuentes)  # une con guion bajo (p. ej. "food_security") las frases frecuentes de ese documento
    lemas[i] = lemas[i] + " " + extra  # las agrega al final del texto lematizado de ese documento
docs["texto"] = lemas  # guarda el texto preprocesado como nueva columna de docs (en memoria; no se escribe a disco en esta sección)
print("Frases nominales frecuentes (muestra):", list(frecuentes[:15]))  # imprime una muestra de las frases nominales más frecuentes detectadas

# %% [markdown]
# ## 2. TF-IDF y elección del número de temas
#
# NMF factoriza la matriz documento × término $X \approx W H$: $H$ da los términos de cada tema y $W$ el peso de cada tema en cada documento. Para elegir $k$ combinamos dos criterios: **coherencia** (los términos principales de un tema aparecen juntos en los documentos) y **diversidad** (los temas no repiten términos). La matriz TF-IDF (`X`) y la tabla de evaluación por `k` quedan solo en memoria en esta sección; no se guarda ningún archivo nuevo.
#
# - **[TfidfVectorizer](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html)** — documentación oficial de scikit-learn para la vectorización TF-IDF.
# - **[NMF](https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.NMF.html)** — documentación oficial de scikit-learn para la factorización no negativa de matrices.

# %%
vec = TfidfVectorizer(min_df=5, max_df=0.5, ngram_range=(1, 1), sublinear_tf=True)  # vectorizador TF-IDF: ignora términos en menos de 5 documentos o en más del 50 %, solo palabras sueltas (sin bigramas)
X = vec.fit_transform(docs.texto)  # aprende el vocabulario y construye la matriz documento × término (dispersa)
vocab = np.array(vec.get_feature_names_out())  # lista de términos del vocabulario, en el mismo orden que las columnas de X
binaria = (X > 0).astype(int).tocsc()  # versión binaria de X (1 si el término aparece en el documento, 0 si no), en formato eficiente por columnas
print("Matriz:", X.shape)  # imprime las dimensiones de la matriz (documentos × términos)

def coherencia_umass(H, n=10):  # coherencia UMass: qué tan seguido coocurren, en los documentos, los n términos principales de cada tema
    pares = []  # acumula el logaritmo de coocurrencia de cada par de términos principales
    for fila in H:  # recorre cada tema (fila de la matriz de componentes H)
        top = fila.argsort()[::-1][:n]  # índices de los n términos con mayor peso en ese tema
        for i in range(1, n):  # recorre cada término principal (menos el primero)
            for j in range(i):  # lo compara con cada término principal anterior
                dij = binaria[:, top[i]].multiply(binaria[:, top[j]]).sum()  # en cuántos documentos aparecen juntos los términos i y j
                pares.append(np.log((dij + 1) / binaria[:, top[j]].sum()))  # logaritmo de la coocurrencia relativa (+1 para evitar log(0))
    return np.mean(pares)  # promedio de todos los pares: valores más cercanos a 0 indican mayor coherencia

evaluacion = []  # lista donde se acumula, para cada k probado, su coherencia y su diversidad
for k in [8, 10, 12, 15, 18, 22]:  # número de temas a probar
    m = NMF(n_components=k, init="nndsvd", random_state=0, max_iter=1500).fit(X)  # ajusta NMF con k temas sobre la matriz TF-IDF
    tops = [set(f.argsort()[::-1][:10]) for f in m.components_]  # los 10 términos principales de cada tema, como conjuntos
    evaluacion.append({"k": k, "coherencia_UMass": coherencia_umass(m.components_),
                       "diversidad": len(set().union(*tops)) / (10 * k)})  # coherencia del modelo y diversidad (términos únicos entre todos los temas, sobre el total posible)
evaluacion = pd.DataFrame(evaluacion).round(3)  # convierte la lista de resultados en una tabla
evaluacion  # muestra la tabla: coherencia y diversidad para cada k probado

# %% [markdown]
# Elegimos el $k$ que mantiene la diversidad alta (> 0,8) con la mejor coherencia. No hay un $k$ «correcto»: el criterio final es que los temas sean **interpretables y útiles** para la pregunta. Esa decisión se documenta en el informe. El modelo NMF final (`modelo`, con sus matrices `W` y `H`) queda solo en memoria, como un objeto de Python: este capítulo no lo guarda en disco; al final solo se guardan el tema asignado a cada obra y la tabla de términos.

# %%
cand = evaluacion[evaluacion.diversidad >= 0.8]  # candidatos: los k que mantienen diversidad alta (≥ 0,8)
K = int(cand.sort_values("coherencia_UMass", ascending=False).k.iloc[0]) if len(cand) else 12  # entre los candidatos, el de mejor coherencia; si no hay ninguno, usa 12 por defecto
modelo = NMF(n_components=K, init="nndsvd", random_state=0, max_iter=600)  # modelo NMF final, con el número de temas (K) ya elegido
W = modelo.fit_transform(X)  # ajusta el modelo y obtiene la matriz documento × tema (peso de cada tema en cada documento)
H = modelo.components_  # matriz tema × término (peso de cada término en cada tema)
terminos = {t: ", ".join(vocab[H[t].argsort()[::-1][:8]]) for t in range(K)}  # para cada tema, sus 8 términos de mayor peso, como texto
docs["tema"] = W.argmax(axis=1)  # asigna a cada documento el tema con mayor peso
docs["peso_tema"] = W.max(axis=1) / (W.sum(axis=1) + 1e-9)  # qué tan dominante es ese tema frente a los demás pesos del documento (evita dividir por 0)
temas = pd.DataFrame({"términos principales": terminos, "documentos": docs.tema.value_counts()}).rename_axis("tema")  # tabla resumen: términos principales y número de documentos por tema
print("k elegido =", K)  # imprime el número de temas elegido
temas  # muestra la tabla resumen de temas

# %% [markdown]
# **Etiquetar temas** es trabajo humano: se leen los términos y los 3 documentos más representativos de cada tema. Aquí se muestra el procedimiento para los dos temas más grandes.

# %%
for t in temas.documentos.sort_values(ascending=False).index[:2]:  # recorre los dos temas con más documentos
    print(f"\nTEMA {t}: {terminos[t]}")  # imprime el número del tema y sus términos principales
    for titulo in docs[docs.tema == t].sort_values("peso_tema", ascending=False).titulo.head(3):  # los 3 títulos más representativos de ese tema (mayor peso_tema)
        print("   ·", titulo[:110])  # imprime el título, recortado a 110 caracteres

# %% [markdown]
# ## 3. Prevalencia por país y temas emergentes
#
# Esta sección cruza `docs` (ya en memoria, con el tema asignado a cada documento en la sección anterior) con la tabla `obra_pais` leída al inicio del capítulo. Las tablas intermedias (`dp`, `prev`, `part`) también quedan solo en memoria: solo se usan para los gráficos y las tablas que siguen, no se guardan en disco.

# %%
dp = docs[["work_id", "tema", "anio"]].merge(obra_pais)  # une cada documento (con su tema) a su país o países de autoría
dp["nombre"] = dp.pais.map(PAISES)  # agrega el nombre completo del país a partir del código ISO
prev = pd.crosstab(dp.nombre, dp.tema, normalize="index").mul(100).round(1)  # tabla cruzada país × tema, normalizada por fila: % de los artículos de cada país en cada tema
etiqueta_corta = {t: f"T{t}: " + ", ".join(terminos[t].split(", ")[:3]) for t in range(K)}  # etiqueta corta para cada tema: su número y sus 3 primeros términos
fig = px.imshow(prev.rename(columns=etiqueta_corta).T, text_auto=".0f", aspect="auto",
                color_continuous_scale=["#e3effc", "#257de0", "#12407a"],
                title="Peso de cada tema en la producción de cada país (% de artículos)", labels=dict(color="%", x="", y=""))  # mapa de calor: filas=tema, columnas=país, color=porcentaje
fig.update_layout(height=40 * K + 150)  # ajusta la altura de la figura según el número de temas
nota(fig, FUENTE).show()  # añade la nota de fuente al gráfico y lo muestra

# %% [markdown]
# Un tema es **emergente** si su participación crece más rápido que el corpus. Se estima la pendiente de la participación anual con una regresión lineal simple.

# %%
part = pd.crosstab(docs.anio, docs.tema, normalize="index")  # tabla cruzada año × tema, normalizada por fila: % de los documentos de cada año en cada tema
pend = part.apply(lambda s: np.polyfit(s.index, s.values * 100, 1)[0]).rename("pp/año").round(2)  # para cada tema, ajusta una recta (participación % vs. año) y toma su pendiente
emerg = pd.DataFrame({"pendiente (puntos %/año)": pend, "términos": pd.Series(terminos)}).sort_values(
    "pendiente (puntos %/año)", ascending=False)  # tabla con la pendiente y los términos de cada tema, ordenada de mayor a menor pendiente
emerg.head(4)  # muestra los 4 temas con mayor crecimiento de participación

# %% [markdown]
# ## 4. Validación externa
#
# ¿Los temas de NMF capturan algo real? Se comparan con el subcampo que OpenAlex asigna a cada artículo mediante la **información mutua ajustada** (AMI: 0 = independencia, 1 = coincidencia perfecta). Un valor moderado es lo esperable: NMF agrupa por vocabulario, OpenAlex por citas y texto.

# %%
ami = adjusted_mutual_info_score(docs.subcampo.fillna("?"), docs.tema)  # información mutua ajustada entre el subcampo de OpenAlex y el tema de NMF (0 = independientes, 1 = coinciden)
print(f"AMI(temas NMF, subcampo OpenAlex) = {ami:.2f}")  # imprime el valor de AMI obtenido
verificar(ami > 0.05, "los temas NMF guardan relación con la clasificación externa")  # falla si los temas de NMF no guardan ninguna relación con la clasificación externa
pd.crosstab(docs.tema, docs.subcampo).apply(lambda r: r.idxmax(), axis=1).rename("subcampo dominante").to_frame().join(
    temas["términos principales"])  # para cada tema de NMF, el subcampo de OpenAlex más frecuente entre sus documentos, junto a sus términos principales

# %% [markdown]
# ## 5. Clasificación supervisada: ¿este artículo trata de acción climática?
#
# Caso de uso real: filtrar automáticamente miles de documentos por relevancia temática. Usamos como **etiqueta débil** el ODS 13 asignado por OpenAlex (puntaje ≥ 0,4). Es una etiqueta imperfecta; en un proyecto real se validaría con 200–300 documentos codificados por personas. El clasificador (`clf`) se entrena y evalúa aquí mismo, como un objeto de Python en memoria: este capítulo no guarda el modelo entrenado en un archivo, solo sus predicciones (al final de la sección).
#
# - **[LogisticRegression](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html)** — documentación oficial de scikit-learn para este clasificador.

# %%
clima = set(ods[(ods.ods == "Climate action") & (ods.score >= 0.4)].work_id)  # ids de obras que OpenAlex asocia al ODS 13 (acción climática) con un puntaje de al menos 0,4
y = docs.work_id.isin(clima).astype(int)  # etiqueta binaria por documento: 1 si está en ese conjunto, 0 si no
print(f"Prevalencia de la clase positiva: {y.mean():.1%}")  # imprime qué porcentaje de documentos tiene la etiqueta positiva

clf = make_pipeline(TfidfVectorizer(min_df=3, max_df=0.6, ngram_range=(1, 2), sublinear_tf=True),
                    LogisticRegression(alpha=0.25, class_weight="balanced", max_iter=2000))  # pipeline: vectoriza con TF-IDF (incluye bigramas) y clasifica con regresión logística, balanceando el peso de las clases
cv = StratifiedKFold(5, shuffle=True, random_state=0)  # validación cruzada de 5 pliegues, conservando la proporción de clases en cada pliegue
proba = cross_val_predict(clf, docs.texto, y, cv=cv, method="predict_proba")[:, 1]  # entrena y predice en validación cruzada; guarda la probabilidad de la clase positiva para cada documento
print(f"AUC (validación cruzada, 5 pliegues) = {roc_auc_score(y, proba):.3f}\n")  # imprime el área bajo la curva ROC de esas predicciones
print(classification_report(y, proba >= 0.5, target_names=["otro", "clima"], digits=3))  # reporte de precisión, recall y f1, usando 0,5 como umbral de decisión

# %% [markdown]
# **Interpretabilidad.** Un modelo lineal permite leer qué términos empujan la decisión: es la primera auditoría contra sesgos o atajos espurios.

# %%
clf.fit(docs.texto, y)  # entrena el pipeline completo (vectorizador + clasificador) sobre todos los documentos, para interpretar sus coeficientes
coef = pd.Series(clf[-1].coef_[0], index=clf[0].get_feature_names_out())  # coeficientes del clasificador (último paso del pipeline), indexados por término (del vectorizador, primer paso)
pd.DataFrame({"empujan a «clima»": coef.nlargest(12).index, "empujan a «otro»": coef.nsmallest(12).index})  # los 12 términos con coeficiente más alto (empujan a "clima") y más bajo (empujan a "otro")

# %% [markdown]
# **Análisis de errores.** Los falsos positivos con mayor probabilidad suelen revelar **errores de la etiqueta**, no del modelo: vale la pena leerlos.

# %%
docs["p_clima"] = proba  # guarda en docs la probabilidad predicha (de la validación cruzada) de que cada documento trate de clima
docs[(y == 0)].nlargest(5, "p_clima")[["titulo", "p_clima"]]  # entre los documentos SIN la etiqueta positiva, los 5 con mayor probabilidad predicha: posibles errores de la etiqueta

# %%
docs[["work_id", "anio", "tema", "peso_tema", "p_clima"]].to_parquet(PROCESADOS / "temas_nmf.parquet", index=False)  # guarda en disco (datos/procesados/), por primera vez en este capítulo, el tema y la probabilidad de clima de cada obra
temas.to_csv(SALIDAS / "temas_nmf.csv")  # guarda en disco (datos/salidas/) la tabla resumen de temas (términos principales y número de documentos)

# %% [markdown]
# :::{admonition} ¿Y los modelos de lenguaje grandes?
# :class: note
# Para clasificar o resumir con IA generativa (*AI-assisted tools*, competencia del análisis de datos), el flujo responsable es el mismo de este capítulo:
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

# %% [markdown]
# ## Lecturas y recursos
#
# - Blei, Ng y Jordan [@blei2003], el artículo original del modelado de temas (LDA).
# - Grootendorst [@grootendorst2022] sobre BERTopic, el modelado de temas con *embeddings*.
# - Reimers y Gurevych [@reimers2019] sobre los *embeddings* de oraciones que usa el Módulo 5.
#
# ## Conclusiones
#
# 1. **El texto cubre dos tercios del corpus.** Solo 3.219 de las 4.650 obras (69 %) tienen resumen en inglés: el análisis de texto deja fuera buena parte de la producción en español y portugués.
# 2. **Ocho temas.** La coherencia eligió *k* = 8: sostenibilidad de los sistemas alimentarios, pequeños productores y adopción, inseguridad alimentaria de los hogares, composición de los alimentos, clima y agua, mejoramiento genético, conservación de la biodiversidad y agricultura familiar y políticas públicas.
# 3. **Lo que crece.** El mejoramiento genético (+0,46 puntos porcentuales al año) y la sostenibilidad (+0,39) son los temas que más ganan peso.
# 4. **Validación externa.** El acuerdo con los subcampos de OpenAlex es moderado (AMI = 0,25): los temas no repiten la clasificación de las revistas.
# 5. **Un clasificador útil y explicable.** El clasificador de clima alcanza un AUC de 0,972 con validación cruzada y un F1 de 0,80 en la clase «clima», que es el 17,2 % de los documentos. Sus términos más influyentes (*climate*, *emission*, *adaptation*) se pueden leer y discutir.
