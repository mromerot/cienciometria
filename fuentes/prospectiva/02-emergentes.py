# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Caso 2. Tecnologías emergentes y señales débiles en la gestión del riesgo de desastres de Colombia"
# short_title: "Caso 2. Emergentes y señales débiles"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/prospectiva/02-emergentes.ipynb)
#
# El [Caso 1](01-tendencias.ipynb) describió lo que ya se consolidó. Este caso busca lo que apenas aparece: tecnologías en etapa temprana, métodos que crecen rápido y temas todavía escasos que pueden ganar importancia. Es la tercera etapa de un ejercicio de prospectiva, el escaneo de horizonte (*horizon scanning*) [@amanatidou2012; @cuhls2020], y su producto no es una conclusión sino una lista de candidatos para discutir con personas expertas.
#
# **Pregunta del caso.** ¿Qué tecnologías y métodos que la agenda internacional señala para la gestión del riesgo están emergiendo en la investigación colombiana, cuáles son apenas señales débiles y en cuáles va el país detrás de la región?
#
# **Objetivos de aprendizaje.** Al terminar podrás:
# 1. Distinguir una tendencia, una tecnología emergente y una señal débil.
# 2. Llevar los cinco atributos de Rotolo y colaboradores a indicadores bibliométricos calculables.
# 3. Combinar un escaneo deductivo (con un diccionario) y uno inductivo (con términos nuevos).
# 4. Convertir los resultados en una lista de candidatos para una consulta Delphi.

# %% tags=["colab"]
# Para ejecutar en Google Colab: clona el libro con sus datos e instala las dependencias.
# Fuera de Colab esta celda no hace nada.
import os, subprocess, sys
if "google.colab" in sys.modules:
    if not os.path.isdir("/content/cienciometria"):
        subprocess.run(["git", "clone", "-q", "--depth", "1",
                        "https://github.com/mromerot/cienciometria", "/content/cienciometria"], check=True)
    sys.path.insert(0, "/content/cienciometria/src")
    os.chdir("/content/cienciometria/prospectiva")
    from cienciometria.colab import preparar
    preparar()

# %%
import numpy as np
import pandas as pd
import plotly.express as px
from scipy.stats import entropy

from cienciometria import SALIDAS, verificar
from cienciometria import prospectiva as pr
from cienciometria.temas import tema

T = tema("desastres")
SAL = SALIDAS / "prospectiva"; SAL.mkdir(parents=True, exist_ok=True)
obras = pd.read_parquet(T.procesados / "obras.parquet")
obra_pais = pd.read_parquet(T.procesados / "obra_pais.parquet")
obras["co"] = obras.work_id.isin(obra_pais.loc[obra_pais.pais == "CO", "work_id"])
obras = obras[pr.en_alcance(obras)]          # sin falsos positivos de la consulta (ver el Caso 1)
co, region = obras[obras.co], obras[~obras.co]
P1, P2 = range(2015, 2020), range(2020, 2025)
verificar(len(co) > 1400, f"{len(co)} obras de Colombia en alcance")

# %% [markdown]
# ## A. Tendencias, tecnologías emergentes y señales débiles
#
# Una **tendencia** es un cambio ya visible y sostenido. Una **señal débil** es un indicio todavía escaso y ambiguo de un cambio que puede ganar importancia [@rossel2012]: unos pocos artículos, un término nuevo, un método que aparece en otra región. Una **tecnología emergente** está entre las dos. Rotolo y colaboradores [@rotolo2015] la definen por cinco atributos, que aquí se llevan a indicadores calculables con datos bibliográficos:
#
# | Atributo | Qué significa | Cómo se aproxima aquí |
# |---|---|---|
# | Novedad radical | Hace algo nuevo o de una forma nueva | Primer año con menciones y términos ausentes antes de 2020 |
# | Crecimiento relativamente rápido | Gana peso más rápido que el resto | Razón entre la tasa por cada 100 obras de 2020–2024 y la de 2015–2019 |
# | Coherencia | Ya se reconoce como algo identificable y persistente | Años con al menos una mención |
# | Impacto prominente | Puede cambiar la forma de hacer las cosas | Proporción de las obras que la mencionan que están en el 10 % más citado de su campo y año |
# | Incertidumbre y ambigüedad | Sus usos y efectos aún no están claros | Dispersión de las obras entre campos científicos (entropía): más alta, aplicaciones menos definidas |
#
# El escaneo combina dos estrategias. La **deductiva** parte de una lista de tecnologías que la agenda internacional ya señala y mide su presencia en el país. La **inductiva** no parte de ninguna lista: busca las palabras clave que aparecen por primera vez. La primera detecta brechas frente a lo conocido; la segunda puede encontrar lo que nadie buscaba.
#
# ### La agenda internacional de tecnologías
#
# La lista del diccionario `pr.TECNOLOGIAS` reúne 20 tecnologías y métodos que señalan tres fuentes. El [informe especial de UNDRR sobre el uso de la tecnología para la reducción del riesgo](https://www.undrr.org/publication/special-report-use-technology-disaster-risk-reduction) (2025) dedica capítulos a la inteligencia artificial y el aprendizaje automático, incluida la generativa, a las redes sociales y a los drones para estimar daños, y advierte que la tecnología sola no reduce el riesgo si no hay capacidades para interpretar sus resultados. El [informe sobre inteligencia artificial de la iniciativa Alertas Tempranas para Todos](https://www.itu.int/en/ITU-D/Emergency-Telecommunications/Pages/Publications/ai-ew4all-report.aspx) (UIT y otros, 2026) revisa sus usos en los cuatro pilares de los sistemas de alerta temprana, incluidos los modelos de pronóstico del tiempo con IA, e insiste en la supervisión humana. La [Organización Meteorológica Mundial](https://wmo.int/resources/meteoworld/meteoworld-december-2023/harnessing-emerging-technologies-disaster-risk-reduction) (2023) agrega los drones, el internet de las cosas, los gemelos digitales, la realidad extendida y las redes 5G. La lista se completa con métodos que la literatura reciente señala como emergentes: el riesgo compuesto y en cascada, la IA explicable, la atribución de eventos extremos, el financiamiento del riesgo y los flujos de trabajo reproducibles.

# %% [markdown]
# ## B. Laboratorio
#
# ### B.1 Escaneo deductivo: 20 tecnologías en Colombia y en la región

# %%
m_co = pr.marcar(pr.texto(co), pr.TECNOLOGIAS)
m_re = pr.marcar(pr.texto(region), pr.TECNOLOGIAS)
t_co = pr.tasas(m_co, co.anio, P1, P2)
t_re = pr.tasas(m_re, region.anio, P1, P2)

def entropia_campos(marcas, df):
    """Entropía de Shannon de la distribución por campo de OpenAlex de las obras que mencionan cada término."""
    return pd.Series({k: entropy(df.loc[marcas[k], "campo"].value_counts(normalize=True)) if marcas[k].sum() > 1 else np.nan
                      for k in marcas.columns})

tec = pd.DataFrame({
    "Obras CO": t_co.total,
    "Primer año CO": t_co.primer_anio,
    "Años con presencia": t_co.anios_presencia,
    "CO 2015–19 (por 100)": t_co.tasa_p1.round(2),
    "CO 2020–24 (por 100)": t_co.tasa_p2.round(2),
    "Cambio CO": t_co.razon.round(2),
    "Señal CO": t_co.apply(pr.senal, axis=1),
    "Top 10 % CO": [co.loc[m_co[k], "top10"].mean() if m_co[k].any() else np.nan for k in pr.TECNOLOGIAS],
    "Ambigüedad (entropía)": entropia_campos(m_co, co).round(2),
    "Obras región": t_re.total,
    "Región 2020–24 (por 100)": t_re.tasa_p2.round(2),
    "Cambio región": t_re.razon.round(2),
    "Señal región": t_re.apply(pr.senal, axis=1),
})
tec["Ventaja relativa CO"] = (tec["CO 2020–24 (por 100)"] / tec["Región 2020–24 (por 100)"]).round(2)
tec["Top 10 % CO"] = (tec["Top 10 % CO"] * 100).round(0)  # porcentaje de las obras en el 10 % más citado
print(f"Línea de base: {co.top10.mean():.1%} de las obras de Colombia están en el 10 % más citado de su campo y año")
verificar(len(tec) == len(pr.TECNOLOGIAS), f"{len(tec)} tecnologías escaneadas en {len(co)} obras de Colombia y {len(region)} de la región")
tec.sort_values("Obras CO", ascending=False)

# %% [markdown]
# Los sensores remotos y satélites son la tecnología más mencionada en Colombia (102 obras) y casi duplicaron su peso: de 3,8 a 7,1 obras por cada 100. El aprendizaje automático (37 obras, ×1,79) y el aprendizaje profundo (18 obras, ×2,33) también son emergentes. Los sistemas de alerta temprana son estables (2,5 por cada 100), pero son la tecnología frecuente con más impacto: el 27 % de sus obras está en el 10 % más citado, frente a una línea de base de 19,9 % para toda la producción colombiana. El riesgo compuesto y en cascada es pequeño (12 obras) pero emergente (×1,99) y el de mayor impacto: 42 % en el 10 % más citado.
#
# Seis tecnologías de la agenda internacional no aparecen o aparecen una o dos veces: la IA generativa, los gemelos digitales y el BIM, el financiamiento del riesgo, la realidad virtual, la atribución de eventos extremos y la IA explicable, esta última desde 2023. La ambigüedad separa las tecnologías de propósito general, como el aprendizaje automático, el profundo y las plataformas en la nube (entropía de 1,33, repartidas entre muchos campos), de las de aplicación concentrada, como las proyecciones climáticas (0,45) y los flujos reproducibles (0,41).
#
# ### B.2 Un mapa de las señales
#
# El gráfico ubica cada tecnología por su peso actual en Colombia (horizontal) y por su cambio entre periodos (vertical). El color es la señal y el tamaño, el número de obras. Las que están arriba a la izquierda son las candidatas más claras a señal débil: poco peso y crecimiento rápido.

# %%
mapa = tec[tec["Obras CO"] > 0].reset_index(names="tecnologia")
mapa["cambio_graf"] = mapa["Cambio CO"].replace(np.inf, mapa["Cambio CO"].replace(np.inf, np.nan).max() * 1.5)
fig = px.scatter(mapa, x="CO 2020–24 (por 100)", y="cambio_graf", size="Obras CO", color="Señal CO", text="tecnologia",
                 log_x=True, log_y=True, size_max=40,
                 color_discrete_map={"Emergente": "#00b894", "Estable": "#257de0", "Decreciente": "#f47230", "Señal débil": "#f2a600"},
                 labels={"CO 2020–24 (por 100)": "Peso en Colombia 2020–2024 (obras por cada 100, escala log)",
                         "cambio_graf": "Cambio frente a 2015–2019 (escala log)", "Señal CO": ""},
                 title="Tecnologías en la investigación colombiana sobre riesgo de desastres: peso y crecimiento")
fig.add_hline(y=1, line_dash="dot", line_color="#999")
fig.update_traces(textposition="top center", textfont_size=9)
fig.show()

# %% [markdown]
# Arriba a la izquierda están las candidatas a señal débil: los drones, que se multiplicaron por 3,3 pero suman 6 obras, y las soluciones basadas en la naturaleza, que no aparecían antes de 2020. El aprendizaje profundo crece rápido con un peso todavía bajo. A la derecha, los sensores remotos combinan peso y crecimiento. Debajo de la línea de 1 quedan el radar de apertura sintética y el LiDAR, que pierden peso en Colombia.
#
# ### B.3 ¿Adelante o detrás de la región?
#
# Cruzar la señal de Colombia con la de la región separa cuatro situaciones que piden respuestas distintas:
#
# - **Adopción temprana:** Colombia tiene igual o más peso que la región en una tecnología que emerge o es estable.
# - **Rezago:** la tecnología emerge en la región y Colombia tiene menos peso.
# - **Brecha:** la región la investiga (20 obras o más) y en Colombia es una señal débil o está ausente, con menos peso que en la región.
# - **Señal débil propia:** en Colombia todavía es escasa, pero con igual o más peso que en la región.
# - **Sin señal:** poca presencia en los dos lados.

# %%
def situacion(f):
    if f["Señal CO"] in ("Ausente", "Señal débil"):
        if f["Obras región"] < 20:
            return "Sin señal"
        return "Señal débil propia" if f["Ventaja relativa CO"] >= 1 else "Brecha"
    if f["Ventaja relativa CO"] >= 1:
        return "Adopción temprana"
    return "Rezago" if f["Señal región"] == "Emergente" else "Adopción temprana" if f["Ventaja relativa CO"] >= 0.9 else "Rezago"

tec["Situación"] = tec.apply(situacion, axis=1)
orden = ["Adopción temprana", "Rezago", "Brecha", "Señal débil propia", "Sin señal"]
tec.reset_index(names="Tecnología").groupby("Situación", sort=False)["Tecnología"].apply(lambda s: "; ".join(s)).reindex(orden).to_frame()

# %%
fig = px.bar(tec.reset_index(names="tecnologia").sort_values("Ventaja relativa CO"), x="Ventaja relativa CO", y="tecnologia",
             color="Situación", orientation="h", category_orders={"Situación": orden},
             color_discrete_map={"Adopción temprana": "#00b894", "Rezago": "#f47230", "Brecha": "#d63031", "Señal débil propia": "#f2a600", "Sin señal": "#b2bec3"},
             labels={"tecnologia": "", "Ventaja relativa CO": "Peso en Colombia / peso en el resto de la región (2020–2024)"},
             title="Ventaja relativa de Colombia en cada tecnología")
fig.add_vline(x=1, line_dash="dot", line_color="#999")
fig.show()

# %% [markdown]
# **Adopción temprana.** Colombia va adelante de la región en el aprendizaje automático (1,37 veces su peso), los sistemas de alerta temprana (1,60), el internet de las cosas y los sensores de bajo costo (2,27) y el riesgo compuesto y en cascada (1,29). Son métodos de análisis de datos y de monitoreo ligados al conocimiento del riesgo.
#
# **Rezago.** En cuatro tecnologías la región acelera y Colombia tiene menos peso: el aprendizaje profundo (0,80), los sensores remotos (0,85), las proyecciones climáticas (0,89, emergentes en la región) y el radar de apertura sintética (0,59), que en Colombia decrece mientras en la región emerge.
#
# **Brecha.** Los drones (0,52, con 125 obras en la región y un crecimiento de ×2,48), el LiDAR (0,45), las plataformas en la nube y Earth Engine (0,36, ×4,73 en la región) y la ciencia ciudadana (0,44) son las tecnologías de campo y de plataforma que la región investiga y Colombia casi no. **Señales débiles propias** son las soluciones basadas en la naturaleza (9 obras) y los flujos reproducibles (7), donde Colombia tiene más peso que la región pero todavía pocas obras.
#
# **Sin señal.** La IA generativa y los gemelos digitales suman apenas 10 y 11 obras en toda la región. La frontera que anuncian los informes internacionales todavía no se ve en las publicaciones latinoamericanas hasta 2024: es materia para la consulta a expertos, no para medir.
#
# ### B.4 Escaneo inductivo: palabras clave nuevas
#
# El escaneo inductivo busca palabras clave de autor que no aparecen en ninguna obra de 2015–2019 y que en 2020–2024 aparecen en al menos cuatro. Se hace en Colombia y en la región; las nuevas de la región que Colombia nunca usa son otra forma de ver las brechas.

# %%
kw = (obras[["work_id", "anio", "co", "palabras_clave"]]
      .assign(clave=lambda d: d.palabras_clave.fillna("").str.lower().str.split(";")).explode("clave"))
kw["clave"] = kw.clave.str.strip()
kw = kw[kw.clave.str.len() > 2]

def nuevas(df, minimo=4):
    antes = set(df.loc[df.anio < 2020, "clave"])
    despues = df[df.anio >= 2020].groupby("clave").work_id.nunique()
    return despues[(despues >= minimo) & ~despues.index.isin(antes)].sort_values(ascending=False)

nuevas_co = nuevas(kw[kw.co])
nuevas_re = nuevas(kw[~kw.co], minimo=8)
claves_co = set(kw.loc[kw.co, "clave"])
pd.DataFrame({
    "Nuevas en Colombia (obras 2020–24)": [f"{k} ({v})" for k, v in nuevas_co.head(20).items()],
    "Nuevas en la región, ausentes en Colombia": [f"{k} ({v})" for k, v in nuevas_re[~nuevas_re.index.isin(claves_co)].head(20).items()],
})

# %% [markdown]
# El escaneo inductivo agrega señales que el diccionario no buscaba. En Colombia aparecen por primera vez los sistemas de alerta temprana de movimientos en masa (9 obras), las olas de calor y los extremos climáticos (9 cada una), la estimación satelital de la precipitación y su producto más usado, CHIRPS (6 cada una), el bosque aleatorio (6), los componentes no estructurales y el diseño sísmico por desempeño (6 y 5), la cosecha de agua y la seguridad hídrica (5) y la pérdida de manglar (5). El huracán Iota, de 2020, aparece como evento con 9 obras.
#
# Entre las palabras nuevas de la región que Colombia nunca usa están Google Earth Engine (12), U-Net y la segmentación semántica (11 y 10), dos formas de aprendizaje profundo para imágenes, la simulación hidrodinámica de inundaciones (10), el escenario climático SSP2-4.5 (8) y la recurrencia de incendios (12). Confirman la lectura deductiva: la región adopta el aprendizaje profundo para imágenes, las plataformas en la nube y los escenarios climáticos más rápido que Colombia. El método también trae ruido: lugares, eventos y especies (Lima Metropolitana, las inundaciones de Rio Grande do Sul de 2024, *Cryptocarya alba*), que hay que filtrar a mano.
#
# ### B.5 Leer antes de priorizar
#
# Un conteo no dice qué hace una obra con la tecnología. La celda muestra títulos de Colombia para tres señales.

# %%
for nombre in ["Riesgo compuesto y en cascada", "Aprendizaje profundo", "Internet de las cosas y sensores de bajo costo"]:
    print(f"— {nombre}")
    for t in co[m_co[nombre]].sort_values("anio", ascending=False).head(4).itertuples():
        print(f"   · {t.anio}  {t.titulo[:140]}")

# %% [markdown]
# Las cuatro obras de riesgo compuesto y en cascada son pertinentes: modelación probabilística de inundaciones y deslizamientos en cascada, fallas en cascada de la infraestructura después de avenidas torrenciales y evaluación multirriesgo de sismos y tsunamis consecutivos. En el aprendizaje profundo, dos de cuatro son ajenas a los desastres (flujo de petróleo y agua en tuberías, criptografía cuántica): falsos positivos de la consulta que el filtro no quitó. En el internet de las cosas, dos tratan de alerta temprana de deslizamientos en Medellín y una de detección de intrusos en redes. Con conteos de 10 a 20 obras, una cuarta parte o la mitad puede ser ruido. Por eso la lista que sigue es de candidatos, no de prioridades.
#
# ### B.6 De las señales a la consulta a expertos
#
# El escaneo termina donde empieza la etapa siguiente. La celda arma la lista de candidatos para una primera ronda Delphi: las tecnologías emergentes, las de rezago y las brechas, cada una con su evidencia y un enunciado que los expertos califican (importancia, año probable de uso habitual y barreras). Se guarda en `salidas/prospectiva/candidatos_delphi.csv`.

# %%
cand = tec[tec["Situación"].isin(["Rezago", "Brecha", "Señal débil propia"]) | (tec["Señal CO"] == "Emergente")].copy()
cand["Evidencia"] = cand.apply(lambda f: f"{int(f['Obras CO'])} obras en Colombia ({f['Señal CO'].lower()}); "
                                         f"en la región: {f['Señal región'].lower()}, ventaja relativa {f['Ventaja relativa CO']:.2f}".replace(".", ","), axis=1)
cand["Enunciado para la ronda Delphi"] = [f"Hacia 2035, «{t.lower()}» será de uso habitual en la gestión del riesgo de desastres en Colombia." for t in cand.index]
cand["Preguntas"] = "Importancia (1–5); año probable; principal barrera (datos, capacidades, financiación, regulación, demanda)"
delphi = cand[["Situación", "Evidencia", "Enunciado para la ronda Delphi", "Preguntas"]]
delphi.to_csv(SAL / "candidatos_delphi.csv")
tec.to_csv(SAL / "senales_tecnologias_grd_co.csv")
verificar(len(delphi) >= 5, f"{len(delphi)} candidatos para la consulta a expertos")
delphi[["Situación", "Evidencia"]]

# %% [markdown]
# ## C. Próximos pasos de un ejercicio completo
#
# 1. **Validar la lista.** Revisar a mano una muestra de obras de cada tecnología y corregir los patrones.
# 2. **Sumar otras fuentes.** Patentes (OMPI, The Lens), proyectos financiados y repositorios de código muestran tecnología que no se publica en revistas.
# 3. **Consulta Delphi.** Dos rondas con personas expertas de la academia, las entidades del sistema de gestión del riesgo, las empresas y las comunidades, con los enunciados de la tabla anterior. Lo que importa es a quién se consulta y cómo se controlan los sesgos de los expertos.
# 4. **Escenarios y hoja de ruta.** Las tecnologías priorizadas entran en escenarios de futuro y en una hoja de ruta con hitos y puntos de inflexión que se vigilan repitiendo este cuaderno cada año.
#
# ## D. Ejercicios
#
# 1. **Una tecnología nueva.** Agrega a `pr.TECNOLOGIAS` los modelos de pronóstico del tiempo con IA (GraphCast, Pangu-Weather, AIFS) y el pronóstico inmediato (*nowcasting*). ¿Aparecen en Colombia? ¿Y en la región?
# 2. **Cambia los umbrales.** La señal usa un mínimo de 10 obras, 3 años y un crecimiento de 1,5 veces. Prueba con 5 obras y 2 años. ¿Qué tecnologías cambian de señal? ¿Qué umbral defenderías ante un comité?
# 3. **Ráfagas en lugar de periodos.** Aplica la detección de ráfagas de Kleinberg [@kleinberg2003] del [Módulo 5](../modulos/05-texto-politica.ipynb) a las palabras clave nuevas de Colombia. ¿Cuáles tienen una ráfaga en 2023 o 2024?
# 4. **Diseña la ronda Delphi.** Elige cinco candidatos de la tabla B.6, redacta los enunciados de forma que puedan calificarse sin ambigüedad y define quiénes deberían responder. Usa la guía de [Delphi](https://mromerot.github.io/ciencia-tecnologia/prospectiva/futures-toolkit/delphi) del portal.
#
# ## E. Lecturas y recursos
#
# - Rotolo, Hicks y Martin [@rotolo2015], la definición de tecnología emergente más citada.
# - Rossel [@rossel2012] sobre señales débiles y alertas tempranas en los estudios de futuros.
# - Amanatidou y colaboradores [@amanatidou2012] y Cuhls [@cuhls2020] sobre el escaneo de horizonte y su lugar en la prospectiva.
# - En el portal: [Prospectiva de CTeI](https://mromerot.github.io/ciencia-tecnologia/prospectiva/prospectiva-ctei), [escaneo de horizonte](https://mromerot.github.io/ciencia-tecnologia/prospectiva/futures-toolkit/escaneo-horizonte) y [escenarios](https://mromerot.github.io/ciencia-tecnologia/prospectiva/futures-toolkit/escenarios).
#
# ## F. Conclusiones
#
# 1. **Colombia adopta temprano los métodos de análisis de datos y de monitoreo**: aprendizaje automático, sistemas de alerta temprana, sensores de bajo costo y riesgo compuesto y en cascada, este último con el mayor impacto (42 % de sus obras en el 10 % más citado).
# 2. **Va detrás de la región en los métodos que la región acelera**: aprendizaje profundo para imágenes, radar de apertura sintética, proyecciones climáticas y, en menor medida, sensores remotos.
# 3. **Las brechas son de tecnologías de campo y de plataforma**: drones, LiDAR, Earth Engine y ciencia ciudadana.
# 4. **La frontera que anuncian los informes internacionales** (IA generativa, gemelos digitales, IA explicable, atribución de eventos y financiamiento del riesgo) casi no aparece ni en Colombia ni en la región. Se trabaja con expertos, no con conteos.
# 5. **El escaneo inductivo encuentra señales propias**: alerta temprana de movimientos en masa, olas de calor, precipitación satelital y diseño sísmico por desempeño.
# 6. **Todo lo anterior es material para la siguiente etapa.** Los 12 candidatos de la tabla B.6 están listos para una primera ronda Delphi, después de validar a mano sus obras.
#
# ## G. Quiz
#
# **1.** ¿Qué distingue a una señal débil de una tendencia?
# - a) La señal débil ya tiene muchas publicaciones
# - b) La señal débil es todavía escasa y ambigua, pero puede ganar importancia; la tendencia ya es visible y sostenida
# - c) No hay diferencia
#
# :::{dropdown} Respuesta
# **b.** Por eso una señal débil se discute con expertos antes de tomarla como prioridad.
# :::
#
# **2.** ¿Qué atributo de Rotolo se aproxima aquí con la entropía de los campos científicos?
# - a) El crecimiento
# - b) La incertidumbre y ambigüedad
# - c) La novedad
#
# :::{dropdown} Respuesta
# **b.** Si las obras que mencionan una tecnología se reparten entre muchos campos, sus usos todavía no están definidos.
# :::
#
# **3.** ¿Para qué sirve el escaneo inductivo si ya hay una lista de tecnologías?
# - a) Para encontrar lo que la lista no incluye: términos nuevos que nadie estaba buscando
# - b) Para confirmar la lista
# - c) Para reemplazar la consulta a expertos
#
# :::{dropdown} Respuesta
# **a.** El escaneo deductivo solo encuentra lo que se busca; el inductivo puede sorprender.
# :::
