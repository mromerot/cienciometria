# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Capítulo 7. Atribución y monitoreo del uso de la ciencia en política"
# short_title: "7. Atribución y monitoreo"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/capitulos/07-atribucion-monitoreo.ipynb)
#
# :::{admonition} Qué entrena este capítulo
# :class: tip
# - **Analista 1 (STI Policy Analysis Specialist):** *Design and apply methodological frameworks for attributional analysis — tracing linkages between STI activities and policy change*; *policy process tracing*; *Develop and apply policy monitoring frameworks to track the uptake of science-based recommendations*.
# - **Analista 2 (STI Data Analytics, Big Data and AI Specialist):** *Produce technical reports documenting analytical approaches, data sources, limitations and key findings*.
# :::
#
# Los capítulos anteriores producen **trazas**: un artículo citado en un informe de la FAO (cap. 5), un pasaje de política parecido a un resumen científico (cap. 6) o un concepto que pasa de la ciencia a la política (cap. 6). Ninguna traza prueba influencia por sí sola. Este capítulo las convierte en **juicios de contribución** con un método explícito y verificable.
#
# **Qué vas a practicar.**
# 1. Formular una **afirmación de contribución** y su teoría del cambio.
# 2. Clasificar la evidencia con las **pruebas del *process tracing*** (Van Evera, 1997): paja al viento, aro, pistola humeante, doblemente decisiva.
# 3. Actualizar la confianza con **lógica bayesiana** (*contribution tracing*, Befani y Stedman-Bryce, 2017) y hacer análisis de sensibilidad.
# 4. Aplicarlo de forma semiautomática a todos los artículos con trazas.
# 5. Diseñar un **marco de monitoreo** con línea base calculada a partir de los datos.
#
# **El flujo del capítulo.** Los puntos recorren el camino de los datos; cada caja indica la sección (§) donde se trabaja.
#
# :::{iframe} https://mromerot.github.io/cienciometria/flujo-07-atribucion-monitoreo.html
# :class: flujo flujo-330
# :title: Flujo de trabajo animado del capítulo 7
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
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from cienciometria import PAISES, PROCESADOS, SALIDAS, verificar
from cienciometria.graficos import CATEGORICA, nota

obras = pd.read_parquet(PROCESADOS / "obras.parquet")
autorias = pd.read_parquet(PROCESADOS / "autorias.parquet")
trazas = pd.read_parquet(PROCESADOS / "trazas_fao.parquet")
enlaces = pd.read_parquet(PROCESADOS / "enlaces_politica.parquet")
print(f"Artículos del corpus citados en informes insignia de la FAO: {trazas.work_id.nunique()}")

# %% [markdown]
# ## 1. Teoría del cambio y afirmación de contribución
#
# La **afirmación** debe ser específica y refutable:
#
# > *H: El artículo X contribuyó al contenido del informe Y de la FAO (más allá de ser citado como contexto).*
#
# La teoría del cambio describe el camino esperado: **producto científico → visibilidad (citas, atención) → contacto con el proceso de política (autores o instituciones que participan, revisión técnica) → incorporación (cita, lenguaje, recomendación) → cambio de política (instrumento nacional, inversión)**. Cada eslabón sugiere evidencia observable.
#
# ## 2. Pruebas del *process tracing* en clave bayesiana
#
# Cada evidencia $E$ se caracteriza por dos probabilidades que el analista estima y **documenta**:
#
# - **Sensibilidad** $P(E\mid H)$: ¿qué tan probable es observar $E$ si la contribución es real?
# - **Error tipo I** $P(E\mid \neg H)$: ¿qué tan probable es observar $E$ aunque no haya contribución?
#
# | Prueba | Sensibilidad | Error tipo I | Si pasa… | Si falla… |
# |---|---|---|---|---|
# | Paja al viento | baja | alto | apoya poco | debilita poco |
# | Aro (*hoop*) | alta | alto | apoya poco | **descarta** |
# | Pistola humeante | baja | **bajo** | **confirma** | debilita poco |
# | Doblemente decisiva | alta | bajo | confirma | descarta |
#
# Con el teorema de Bayes, la confianza posterior se actualiza evidencia por evidencia: $P(H\mid E) = \dfrac{P(E\mid H)\,P(H)}{P(E\mid H)\,P(H) + P(E\mid\neg H)\,(1-P(H))}$.

# %%
def actualizar(prior, sens, error1, observado=True):
    if not observado:
        sens, error1 = 1 - sens, 1 - error1
    return sens * prior / (sens * prior + error1 * (1 - prior))

# Libro de evidencias: cada fila es una evidencia observable con sus probabilidades justificadas
EVIDENCIAS = pd.DataFrame([
    ("precede", "El artículo se publicó antes que el informe", 0.99, 0.80, "aro",
     "Condición necesaria; casi todo lo citado la cumple."),
    ("citado", "El informe cita el artículo (DOI en la bibliografía)", 0.90, 0.40, "aro",
     "Sin cita es difícil sostener contribución; pero se cita mucho como contexto."),
    ("multiples", "Lo citan ≥ 2 informes insignia distintos", 0.50, 0.10, "pistola humeante",
     "El uso repetido en series distintas es raro si solo es contexto."),
    ("coautor_fao", "Hay coautores afiliados a la FAO o a un socio técnico del informe", 0.45, 0.08, "pistola humeante",
     "Vínculo directo con el proceso de redacción."),
    ("alto_impacto", "El artículo está en el 10 % más citado de su campo", 0.60, 0.30, "paja al viento",
     "La visibilidad facilita el uso, pero no lo prueba."),
    ("citado_otros_organismos", "Lo citan también otros organismos (Banco Mundial, IFPRI, OCDE, gobiernos)", 0.50, 0.20, "paja al viento",
     "Señal de uso en la comunidad de política."),
], columns=["clave", "evidencia", "sensibilidad", "error_tipo_I", "prueba", "justificación"]).set_index("clave")
EVIDENCIAS

# %% [markdown]
# :::{important}
# Las probabilidades son **juicios del analista**, no datos. Lo que da rigor al método es que quedan **escritas, justificadas y sometidas a análisis de sensibilidad**, y que se validan con informantes (entrevistas con los equipos de redacción). Así se separa la atribución defendible de la anécdota.
# :::
#
# ## 3. Aplicación a todos los artículos con trazas
#
# Las evidencias se observan automáticamente con los datos de los capítulos anteriores. Las que requieren trabajo de campo (entrevistas, borradores, actas) se dejan como columnas a completar a mano.

# %%
SOCIOS = r"Food and Agriculture Organization|International Fund for Agricultural Development|World Food Programme|UNICEF|World Health Organization|International Food Policy Research"
fao_aut = set(autorias[autorias.institucion.fillna("").str.contains(SOCIOS, regex=True)].work_id)
otros_org = set(enlaces[enlaces.es_organismo & (enlaces.organizacion != "FAO")].citado)

casos = (trazas.groupby("work_id").agg(informes=("codigo", "nunique"), primer_informe=("anio_informe", "min"),
                                       titulo=("titulo", "first"), anio=("anio", "first"))
         .join(obras.set_index("work_id")[["top10", "fwci"]]))
obs = pd.DataFrame({
    "precede": casos.anio <= casos.primer_informe,
    "citado": True,
    "multiples": casos.informes >= 2,
    "coautor_fao": casos.index.isin(fao_aut),
    "alto_impacto": casos.top10.fillna(False).astype(bool),
    "citado_otros_organismos": casos.index.isin(otros_org),
}, index=casos.index)

def posterior(fila, prior=0.2, evid=EVIDENCIAS):
    p = prior
    for clave, e in evid.iterrows():
        p = actualizar(p, e.sensibilidad, e.error_tipo_I, bool(fila[clave]))
    return p

casos["confianza"] = obs.apply(posterior, axis=1).round(3)
casos["nivel"] = pd.cut(casos.confianza, [0, 0.3, 0.6, 0.85, 1], labels=["débil", "moderada", "fuerte", "muy fuerte"])
verificar(casos.confianza.between(0, 1).all(), "las confianzas posteriores son probabilidades válidas")
casos.nivel.value_counts().sort_index().to_frame("artículos")

# %%
top = casos.join(obs.add_prefix("E_")).sort_values("confianza", ascending=False)
top[["titulo", "anio", "informes", "confianza", "nivel"] + [c for c in top if c.startswith("E_")]].head(10)

# %% [markdown]
# **Trayectoria de la confianza** para el caso más fuerte: cada paso muestra cuánto mueve cada evidencia la creencia. Es la figura que se pone en un informe para que el lector audite el razonamiento.

# %%
caso = top.index[0]
p, pasos = 0.2, [("Prior", 0.2)]
for clave, e in EVIDENCIAS.iterrows():
    p = actualizar(p, e.sensibilidad, e.error_tipo_I, bool(obs.loc[caso, clave]))
    pasos.append((("✔ " if obs.loc[caso, clave] else "✘ ") + clave, p))
pasos = pd.DataFrame(pasos, columns=["paso", "confianza"])
fig = go.Figure(go.Scatter(x=pasos.paso, y=pasos.confianza, mode="lines+markers+text", text=pasos.confianza.round(2),
                           textposition="top center", line=dict(width=2, color=CATEGORICA[0]), marker=dict(size=9)))
fig.update_layout(title=f"Actualización bayesiana de la contribución: «{top.loc[caso, 'titulo'][:60]}…»",
                  yaxis=dict(range=[0, 1.05], title="P(contribución)"), xaxis_title="Evidencia (✔ observada, ✘ no observada)")
nota(fig, "Prior = 0,2. Probabilidades del libro de evidencias; ver tabla EVIDENCIAS.").show()

# %% [markdown]
# ## 4. Análisis de sensibilidad
#
# ¿Cambian las conclusiones si el prior o las probabilidades son otros? Se repite el cálculo con priors de 0,1 a 0,5 y perturbando los errores tipo I ±50 %. Un caso es **robusto** si su nivel no cambia en la mayoría de los escenarios.

# %%
rng = np.random.default_rng(0)
escenarios = []
for prior in [0.1, 0.2, 0.3, 0.5]:
    for _ in range(50):
        ev = EVIDENCIAS.copy()
        ev["error_tipo_I"] = (ev.error_tipo_I * rng.uniform(0.5, 1.5, len(ev))).clip(0.01, 0.95)
        escenarios.append(obs.apply(posterior, axis=1, prior=prior, evid=ev).rename(f"{prior}_{_}"))
esc = pd.concat(escenarios, axis=1)
robustez = pd.DataFrame({"confianza_base": casos.confianza, "p05": esc.quantile(0.05, axis=1),
                         "p95": esc.quantile(0.95, axis=1), "%_escenarios_>0.6": (esc > 0.6).mean(axis=1) * 100})
robustez.sort_values("confianza_base", ascending=False).head(10).round(2)

# %% [markdown]
# ## 5. Marco de monitoreo del *uptake*
#
# Un marco de monitoreo convierte el análisis en un sistema que se repite cada año. Cada indicador tiene definición, fuente, frecuencia y **línea base calculada con los datos del libro**, no inventada.

# %%
obra_pais = pd.read_parquet(PROCESADOS / "obra_pais.parquet")
co = set(obra_pais[obra_pais.pais == "CO"].work_id)
indicadores = pd.DataFrame([
    ("Producto", "Artículos de Colombia sobre seguridad alimentaria e innovación agrícola", len(co),
     "OpenAlex (cap. 1)", "Anual"),
    ("Producto", "PP top 10 % de Colombia (%)", round(obras[obras.work_id.isin(co)].top10.mean() * 100, 1),
     "OpenAlex (cap. 2)", "Anual"),
    ("Uptake", "% de artículos colombianos citados en informes u organismos de política",
     round(len(co & set(enlaces.citado)) / len(co) * 100, 1), "OpenAlex (cap. 5)", "Anual"),
    ("Uptake", "Artículos del corpus citados en informes insignia de la FAO", trazas.work_id.nunique(),
     "PDF FAO + OpenAlex (cap. 5)", "Anual"),
    ("Uptake", "Casos con contribución fuerte o muy fuerte", int(casos.nivel.isin(["fuerte", "muy fuerte"]).sum()),
     "Este capítulo", "Anual"),
    ("Resultado", "Instrumentos nacionales de política que citan evidencia del corpus", None,
     "FAOLEX + revisión documental (cap. 6)", "Bienal"),
    ("Resultado", "Recomendaciones científicas adoptadas en planes sectoriales", None,
     "Rastreo de recomendaciones + entrevistas", "Bienal"),
], columns=["nivel", "indicador", "línea_base", "fuente", "frecuencia"])
indicadores["meta"] = ""
indicadores.to_csv(SALIDAS / "marco_monitoreo.csv", index=False)
casos.join(obs.add_prefix("E_")).join(robustez[["p05", "p95"]]).to_csv(SALIDAS / "casos_contribucion.csv")
indicadores

# %% [markdown]
# :::{admonition} Estructura sugerida del informe técnico
# :class: note
# 1. **Pregunta y alcance** (qué se atribuye, a qué cambio de política, en qué periodo).
# 2. **Fuentes y cobertura** (tabla de calidad del cap. 1; sesgo de idioma; DOI faltantes).
# 3. **Método** (libro de evidencias con probabilidades y justificación; prior; pruebas).
# 4. **Resultados** (casos por nivel de confianza; trayectorias de los casos principales).
# 5. **Sensibilidad y limitaciones** (sección 4; lo que solo resuelven las entrevistas).
# 6. **Recomendaciones** para el monitoreo (marco de indicadores, frecuencia, responsables).
# :::
#
# ## Ejercicios
#
# 1. **Evidencia cualitativa.** Elige el caso más fuerte y diseña tres evidencias que solo se obtienen con entrevistas o documentos internos (p. ej., «el autor fue revisor del capítulo»). Asígnales sensibilidad y error tipo I, y recalcula.
# 2. **Prueba de aro fallida.** Busca un artículo que parezca influyente (alta similitud textual en el cap. 6) pero que **no** esté citado. ¿Cuánto baja su confianza al fallar la prueba de aro?
# 3. **Monitoreo.** Propón metas a tres años para los indicadores del marco y explica en 100 palabras cómo se recolectaría cada uno.
# 4. **Perfil nacional.** Combina el perfil de país (cap. 2), la red de actores (cap. 6) y los casos de contribución en una ficha de dos páginas para Colombia.
