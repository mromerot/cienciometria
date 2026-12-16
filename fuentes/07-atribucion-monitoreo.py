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
# Los capítulos anteriores producen **trazas**: un artículo citado en un informe de la FAO (cap. 5), un pasaje de política parecido a un resumen científico (cap. 6) o un concepto que pasa de la ciencia a la política (cap. 6). Ninguna traza prueba influencia por sí sola. Este capítulo las convierte en **juicios de contribución** con un método explícito y verificable.
#
# Esas trazas ya quedaron guardadas en disco en `datos/procesados/`: `trazas_fao.parquet` (cap. 5) y `enlaces_politica.parquet` (cap. 6), junto con `obras.parquet` y `autorias.parquet` del cap. 1. Este capítulo no vuelve a calcularlas: las lee tal cual y, en la sección 5, guarda en disco el producto final — el marco de monitoreo (`marco_monitoreo.csv`) y el detalle de cada caso (`casos_contribucion.csv`) en `datos/salidas/`.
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
#
# :::{note} Teoría y contexto
# Este capítulo no tiene un módulo teórico propio: el marco de atribución (*contribution analysis* y *process tracing*) se explica aquí mismo. Los vínculos entre ciencia y política que lo alimentan vienen del [Módulo 5](../modulos/05-texto-politica.ipynb) y de los capítulos 5 y 6.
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
import numpy as np  # cálculo numérico: aquí se usa para el generador de números aleatorios del análisis de sensibilidad
import pandas as pd  # tablas de datos (DataFrames)
import plotly.graph_objects as go  # gráficos interactivos
from cienciometria import PAISES, PROCESADOS, SALIDAS, verificar  # paquete propio: países del estudio, ruta de datos procesados, ruta de datos de salida y función de controles de calidad
from cienciometria.graficos import CATEGORICA, nota  # paleta de colores categórica y función para anotar gráficos con la fuente

obras = pd.read_parquet(PROCESADOS / "obras.parquet")  # tabla de obras (una fila por artículo), creada en el capítulo 1
autorias = pd.read_parquet(PROCESADOS / "autorias.parquet")  # tabla de autorías e instituciones, creada en el capítulo 1
trazas = pd.read_parquet(PROCESADOS / "trazas_fao.parquet")  # artículos del corpus citados en informes insignia de la FAO, creada en el capítulo 5
enlaces = pd.read_parquet(PROCESADOS / "enlaces_politica.parquet")  # pasajes de política emparejados con artículos científicos, creada en el capítulo 6
print(f"Artículos del corpus citados en informes insignia de la FAO: {trazas.work_id.nunique()}")  # cuántos artículos distintos tienen al menos una traza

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
def actualizar(prior, sens, error1, observado=True):  # actualiza una probabilidad prior con una evidencia, según el teorema de Bayes
    if not observado:
        sens, error1 = 1 - sens, 1 - error1  # si la evidencia NO se observó, se usan las probabilidades del evento complementario
    return sens * prior / (sens * prior + error1 * (1 - prior))  # P(H|E) = P(E|H)·P(H) / [P(E|H)·P(H) + P(E|¬H)·P(¬H)]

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
], columns=["clave", "evidencia", "sensibilidad", "error_tipo_I", "prueba", "justificación"]).set_index("clave")  # columnas: sensibilidad P(E|H), error tipo I P(E|¬H), tipo de prueba de process tracing y su justificación
EVIDENCIAS  # muestra la tabla de evidencias

# %% [markdown]
# :::{important}
# Las probabilidades son **juicios del analista**, no datos. Lo que da rigor al método es que quedan **escritas, justificadas y sometidas a análisis de sensibilidad**, y que se validan con informantes (entrevistas con los equipos de redacción). Así se separa la atribución defendible de la anécdota.
# :::
#
# ## 3. Aplicación a todos los artículos con trazas
#
# Las evidencias se observan automáticamente con los datos de los capítulos anteriores: `precede`, `multiples` y `alto_impacto` se leen de `trazas` y `obras` (caps. 1 y 5); `coautor_fao` se calcula aquí mismo cruzando `autorias` (cap. 1) con los nombres de la FAO y sus socios técnicos; `citado_otros_organismos` viene de `enlaces` (cap. 6). Todo esto —incluidas las tablas `casos` y `obs` que arma esta sección— queda solo **en memoria**; nada se guarda en disco todavía. Las evidencias que requieren trabajo de campo (entrevistas, borradores, actas) se dejan como columnas a completar a mano.

# %%
SOCIOS = r"Food and Agriculture Organization|International Fund for Agricultural Development|World Food Programme|UNICEF|World Health Organization|International Food Policy Research"  # expresión regular con los nombres de la FAO y sus socios técnicos
fao_aut = set(autorias[autorias.institucion.fillna("").str.contains(SOCIOS, regex=True)].work_id)  # ids de obras con al menos un coautor afiliado a la FAO o a un socio técnico
otros_org = set(enlaces[enlaces.es_organismo & (enlaces.organizacion != "FAO")].citado)  # ids de obras citadas también por organismos de política distintos de la FAO (cap. 6)

casos = (trazas.groupby("work_id").agg(informes=("codigo", "nunique"), primer_informe=("anio_informe", "min"),
                                       titulo=("titulo", "first"), anio=("anio", "first"))  # una fila por obra: nº de informes que la citan, año del primer informe, título y año de publicación
         .join(obras.set_index("work_id")[["top10", "fwci"]]))  # añade si está en el top 10 % de citas y su FWCI, desde la tabla de obras
obs = pd.DataFrame({
    "precede": casos.anio <= casos.primer_informe,  # el artículo se publicó antes (o el mismo año) que el primer informe que lo cita
    "citado": True,  # por construcción, todos los casos de esta tabla están citados en algún informe
    "multiples": casos.informes >= 2,  # lo citan dos o más informes insignia distintos
    "coautor_fao": casos.index.isin(fao_aut),  # tiene coautoría con la FAO o con un socio técnico
    "alto_impacto": casos.top10.fillna(False).astype(bool),  # está en el 10 % más citado de su campo (si falta el dato, se asume que no)
    "citado_otros_organismos": casos.index.isin(otros_org),  # lo citan también otros organismos de política
}, index=casos.index)  # tabla de evidencias observadas (True/False), una fila por obra y una columna por evidencia

def posterior(fila, prior=0.2, evid=EVIDENCIAS):  # aplica actualizar() evidencia por evidencia, en el orden del libro de evidencias
    p = prior
    for clave, e in evid.iterrows():
        p = actualizar(p, e.sensibilidad, e.error_tipo_I, bool(fila[clave]))  # actualiza la confianza con esa evidencia, observada o no
    return p

casos["confianza"] = obs.apply(posterior, axis=1).round(3)  # aplica posterior() a cada obra y redondea la confianza final
casos["nivel"] = pd.cut(casos.confianza, [0, 0.3, 0.6, 0.85, 1], labels=["débil", "moderada", "fuerte", "muy fuerte"])  # convierte la confianza numérica en una categoría
verificar(casos.confianza.between(0, 1).all(), "las confianzas posteriores son probabilidades válidas")  # falla si alguna confianza quedó fuera de [0,1]
casos.nivel.value_counts().sort_index().to_frame("artículos")  # cuenta cuántos artículos caen en cada nivel de confianza

# %%
top = casos.join(obs.add_prefix("E_")).sort_values("confianza", ascending=False)  # une los casos con sus evidencias (prefijo E_) y ordena de mayor a menor confianza
top[["titulo", "anio", "informes", "confianza", "nivel"] + [c for c in top if c.startswith("E_")]].head(10)  # muestra las 10 obras con mayor confianza, junto con sus evidencias observadas

# %% [markdown]
# **Trayectoria de la confianza** para el caso más fuerte: cada paso muestra cuánto mueve cada evidencia la creencia. Es la figura que se pone en un informe para que el lector audite el razonamiento.

# %%
caso = top.index[0]  # work_id del caso con mayor confianza posterior
p, pasos = 0.2, [("Prior", 0.2)]  # arranca en el prior y guarda cada paso como (etiqueta, confianza acumulada)
for clave, e in EVIDENCIAS.iterrows():
    p = actualizar(p, e.sensibilidad, e.error_tipo_I, bool(obs.loc[caso, clave]))  # actualiza la confianza con cada evidencia, en orden, para ese caso
    pasos.append((("✔ " if obs.loc[caso, clave] else "✘ ") + clave, p))  # guarda si la evidencia se observó (✔) o no (✘) y la confianza resultante
pasos = pd.DataFrame(pasos, columns=["paso", "confianza"])  # convierte la lista de pasos en una tabla para graficar
fig = go.Figure(go.Scatter(x=pasos.paso, y=pasos.confianza, mode="lines+markers+text", text=pasos.confianza.round(2),
                           textposition="top center", line=dict(width=2, color=CATEGORICA[0]), marker=dict(size=9)))  # línea con marcadores y la confianza etiquetada en cada paso
fig.update_layout(title=f"Actualización bayesiana de la contribución: «{top.loc[caso, 'titulo'][:60]}…»",
                  yaxis=dict(range=[0, 1.05], title="P(contribución)"), xaxis_title="Evidencia (✔ observada, ✘ no observada)")  # título del gráfico y etiquetas de los ejes
nota(fig, "Prior = 0,2. Probabilidades del libro de evidencias; ver tabla EVIDENCIAS.").show()  # agrega la nota de fuente y muestra el gráfico

# %% [markdown]
# ## 4. Análisis de sensibilidad
#
# ¿Cambian las conclusiones si el prior o las probabilidades son otros? Se repite el cálculo con priors de 0,1 a 0,5 y perturbando los errores tipo I ±50 %. Un caso es **robusto** si su nivel no cambia en la mayoría de los escenarios.

# %%
rng = np.random.default_rng(0)  # generador de números aleatorios con semilla fija, para que el resultado sea reproducible
escenarios = []  # lista donde se acumula la confianza calculada en cada escenario simulado
for prior in [0.1, 0.2, 0.3, 0.5]:  # recorre distintos valores de prior (creencia inicial antes de ver evidencia)
    for _ in range(50):  # repite 50 veces por cada prior, perturbando las probabilidades de las evidencias
        ev = EVIDENCIAS.copy()  # copia del libro de evidencias, para no modificar el original
        ev["error_tipo_I"] = (ev.error_tipo_I * rng.uniform(0.5, 1.5, len(ev))).clip(0.01, 0.95)  # perturba el error tipo I de cada evidencia hasta ±50 %, sin salir de [0.01, 0.95]
        escenarios.append(obs.apply(posterior, axis=1, prior=prior, evid=ev).rename(f"{prior}_{_}"))  # calcula la confianza de cada obra bajo este escenario y la guarda como una columna
esc = pd.concat(escenarios, axis=1)  # une todos los escenarios en una sola tabla (una columna por escenario)
robustez = pd.DataFrame({"confianza_base": casos.confianza, "p05": esc.quantile(0.05, axis=1),
                         "p95": esc.quantile(0.95, axis=1), "%_escenarios_>0.6": (esc > 0.6).mean(axis=1) * 100})  # para cada obra: confianza original, percentiles 5 y 95 entre escenarios, y % de escenarios donde supera 0,6
robustez.sort_values("confianza_base", ascending=False).head(10).round(2)  # muestra las 10 obras con mayor confianza base, con su rango de robustez

# %% [markdown]
# ## 5. Marco de monitoreo del *uptake*
#
# Un marco de monitoreo convierte el análisis en un sistema que se repite cada año. Cada indicador tiene definición, fuente, frecuencia y **línea base calculada con los datos del libro**, no inventada.
#
# Hasta aquí todo —`casos`, `obs`, `robustez`— vivía solo en memoria. En esta sección, por primera vez en el capítulo, el resultado se guarda en disco: el marco de indicadores en `datos/salidas/marco_monitoreo.csv` y el detalle de cada caso (con sus evidencias y su rango de robustez) en `datos/salidas/casos_contribucion.csv`.

# %%
obra_pais = pd.read_parquet(PROCESADOS / "obra_pais.parquet")  # tabla obra-país, creada en el capítulo 1
co = set(obra_pais[obra_pais.pais == "CO"].work_id)  # ids de las obras que incluyen a Colombia entre los países de autoría
indicadores = pd.DataFrame([
    # cada fila: (nivel del indicador, descripción, línea base calculada con los datos del libro, fuente, frecuencia de medición)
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
indicadores["meta"] = ""  # columna vacía para que cada equipo defina su propia meta numérica
indicadores.to_csv(SALIDAS / "marco_monitoreo.csv", index=False)  # guarda el marco de indicadores en disco, en datos/salidas/
casos.join(obs.add_prefix("E_")).join(robustez[["p05", "p95"]]).to_csv(SALIDAS / "casos_contribucion.csv")  # guarda también en disco el detalle de cada caso, con sus evidencias y su rango de robustez
indicadores  # muestra la tabla de indicadores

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

# %% [markdown]
# ## Lecturas y recursos
#
# - Mayne [@mayne2012] sobre el análisis de contribución.
# - Befani y Mayne [@befani2014] y Befani y Stedman-Bryce [@befani2017] sobre el *process tracing* con lógica bayesiana.
# - Beach y Pedersen [@beach2013] y Van Evera [@vanevera1997] sobre los tipos de prueba (aro, pistola humeante).
#
# ## Conclusiones
#
# 1. **Citar no es contribuir.** De los 23 artículos del corpus citados en informes insignia, 8 alcanzan una confianza «muy fuerte» de contribución, 1 «fuerte», 6 «moderada» y 8 «débil».
# 2. **Las conclusiones resisten los supuestos.** Los casos más fuertes mantienen una confianza mayor que 0,6 en el 98,5 % al 100 % de los escenarios de sensibilidad que cambian las probabilidades previas y los errores.
# 3. **El monitoreo arranca con una línea base.** El marco de seguimiento fija los valores de partida: 896 artículos de Colombia, 41,3 % en el 10 % más citado, 23,9 % citados en informes y 23 artículos citados en informes insignia.
# 4. **Lo que falta es evidencia cualitativa.** Para pasar un caso de «fuerte» a «establecido» se necesitan entrevistas con los autores de los informes.
