# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Capítulo 13. Prospectiva: tendencias y tecnologías emergentes en seguridad alimentaria"
# short_title: "13. Prospectiva"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/capitulos/13-prospectiva.ipynb)
#
# **Pregunta de trabajo.** ¿Qué temas de la seguridad alimentaria ganan o pierden peso en la investigación colombiana, qué tecnologías agrícolas emergen y en cuáles va Colombia adelante o detrás de Brasil, México, Argentina, Chile y Perú?
#
# **Qué vas a practicar.**
# 1. Medir tendencias con tasas por cada 100 obras en dos periodos, para descontar el crecimiento del corpus.
# 2. Comparar a Colombia con la región con la **ventaja relativa** y probar si una tendencia es sostenida.
# 3. Clasificar tecnologías en emergentes, estables, decrecientes y **señales débiles**.
# 4. Buscar palabras clave nuevas sin una lista previa (escaneo inductivo).
# 5. Preparar la lista de candidatos para una consulta a expertos (Delphi).
#
# Este capítulo parte de las tablas que el capítulo 1 dejó en `datos/procesados/`. Usa los mismos periodos (2015–2019 frente a 2020–2024) y las mismas funciones del módulo `cienciometria.prospectiva` que los casos de desastres.
#
# :::{note} Teoría y contexto
# Las etapas de la prospectiva de CTI, la diferencia entre tendencia, tecnología emergente y señal débil, y los atributos de Rotolo y colaboradores se explican en la sección [Prospectiva científica computacional](../prospectiva/00-introduccion.md). Los [casos 1](../prospectiva/01-tendencias.ipynb) y [2](../prospectiva/02-emergentes.ipynb) aplican el mismo método a la gestión del riesgo de desastres.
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
import numpy as np  # cálculo numérico
import pandas as pd  # tablas de datos
import plotly.express as px  # gráficos interactivos
from scipy import stats  # correlación de Spearman para probar tendencias
from cienciometria import PROCESADOS, SALIDAS, verificar  # rutas del tema de seguridad alimentaria y controles de calidad
from cienciometria import prospectiva as pr  # diccionarios y funciones de prospectiva
from cienciometria.graficos import nota  # nota de fuente dentro de la figura

obras = pd.read_parquet(PROCESADOS / "obras.parquet")  # una fila por artículo (capítulo 1)
obra_pais = pd.read_parquet(PROCESADOS / "obra_pais.parquet")  # pertenencia de cada obra a los seis países
obras["co"] = obras.work_id.isin(obra_pais.loc[obra_pais.pais == "CO", "work_id"])  # True si tiene al menos un autor de Colombia
co, region = obras[obras.co], obras[~obras.co]  # Colombia frente al resto de la región (obras sin autor colombiano)
P1, P2 = range(2015, 2020), range(2020, 2025)  # los dos periodos que se comparan
FUENTE = "Fuente: OpenAlex (CC0); diccionarios de cienciometria.prospectiva."
verificar(len(co) > 800 and len(region) > 3000, f"{len(co)} obras de Colombia y {len(region)} del resto de la región, 2015–2024")
print(f"Colombia: {co.anio.isin(P1).sum()} obras en 2015–2019 y {co.anio.isin(P2).sum()} en 2020–2024")

# %% [markdown]
# Colombia tiene pocas obras en el primer periodo. Con esos tamaños, un cambio de dos o tres artículos mueve mucho una tasa: por eso cada tabla trae el número de obras y una prueba de tendencia, y las tecnologías con menos de 10 obras se tratan como señales débiles, no como hallazgos.
#
# ## 1. Tendencias en los temas de la seguridad alimentaria
#
# El diccionario `pr.TEMAS_AGRO` reúne las cuatro dimensiones de la seguridad alimentaria (disponibilidad, acceso, utilización o nutrición y estabilidad) y los temas que la agenda internacional de sistemas agroalimentarios trata por separado. La función `comparar()` calcula, para cada tema, la tasa por cada 100 obras en cada periodo, el cambio entre periodos en Colombia y en la región, la **ventaja relativa** (el peso del tema en Colombia dividido entre su peso en la región en 2020–2024) y la correlación de Spearman entre el año y la tasa anual, que dice si el cambio es una tendencia sostenida.

# %%
def comparar(diccionario):
    """Tasas por periodo en Colombia y en el resto de la región, ventaja relativa y prueba de tendencia."""
    m_co = pr.marcar(pr.texto(co), diccionario)  # matriz obra × término para Colombia
    m_re = pr.marcar(pr.texto(region), diccionario)  # y para el resto de la región
    t = pr.tasas(m_co, co.anio, P1, P2)
    r = pr.tasas(m_re, region.anio, P1, P2)
    n_anual = co.anio.value_counts().sort_index()
    rho, p = zip(*[stats.spearmanr(n_anual.index, co.anio[m_co[k]].value_counts().reindex(n_anual.index, fill_value=0) / n_anual)
                   for k in diccionario])
    return pd.DataFrame({
        "Obras CO": t.total, "CO 2015–19 (por 100)": t.tasa_p1.round(1), "CO 2020–24 (por 100)": t.tasa_p2.round(1),
        "Cambio CO": t.razon.round(2), "Región 2020–24 (por 100)": r.tasa_p2.round(1), "Cambio región": r.razon.round(2),
        "Ventaja relativa CO": (t.tasa_p2 / r.tasa_p2).round(2), "Tendencia (rho)": np.round(rho, 2),
        "p": np.round(p, 3)}).sort_values("Obras CO", ascending=False), m_co

temas, m_temas = comparar(pr.TEMAS_AGRO)
temas

# %%
fig = px.scatter(temas.reset_index(), x="Ventaja relativa CO", y="Cambio CO", size="Obras CO", text="termino",
                 log_x=True, log_y=True, size_max=40, color_discrete_sequence=["#257de0"],
                 labels={"Ventaja relativa CO": "Ventaja relativa de Colombia, 2020–2024 (escala log)",
                         "Cambio CO": "Cambio en Colombia frente a 2015–2019 (escala log)"},
                 title="Temas de la seguridad alimentaria en Colombia: especialización y cambio")
fig.add_hline(y=1, line_dash="dot", line_color="#999")
fig.add_vline(x=1, line_dash="dot", line_color="#999")
fig.update_traces(textposition="top center", textfont_size=9)
nota(fig, "Derecha: más peso que en la región. Arriba: gana peso en Colombia. Tamaño: obras de Colombia. " + FUENTE)
fig.show()

# %% [markdown]
# La agenda colombiana de seguridad alimentaria es estable: de 17 temas, solo uno tiene una tendencia estadísticamente significativa, y es a la baja. Es el acceso a los alimentos, la pobreza y los ingresos, que pasó de 15,4 a 13,2 obras por cada 100 (rho −0,66; p = 0,039). La nutrición y las dietas siguen siendo el tema más frecuente, pero su peso cayó de 35,9 a 26,1 obras por cada 100. La agricultura familiar y campesina también perdió peso (de 17,8 a 13,0). El único tema que crece en Colombia por encima del umbral de 1,5 veces es el agua y el riego (de 2,3 a 4,1), aunque con pocas obras y sin una tendencia significativa.
#
# La ventaja relativa muestra en qué se especializa el país. Colombia investiga más que la región la ganadería (1,54 veces), la estabilidad y la volatilidad (1,49), el clima y la adaptación (1,30), el acceso y la pobreza (1,28) y la biodiversidad y los recursos genéticos (1,23), un perfil coherente con la presencia de centros internacionales de investigación agrícola en el país. Investiga menos que la región las pérdidas y el desperdicio de alimentos (0,55), que en la región crecen 1,55 veces, los programas y políticas alimentarias (0,60) y la pesca y la acuicultura (0,77).
#
# ## 2. Motores de cambio
#
# Los motores de cambio son las megatendencias que mueven el sistema desde fuera: el clima, la salud, la demografía, la desigualdad, la inteligencia artificial. Se usa el diccionario `pr.MOTORES` de los casos de desastres, sin «Seguridad alimentaria y recursos», que en este corpus está en casi todas las obras.

# %%
motores, m_motores = comparar({k: v for k, v in pr.MOTORES.items() if k != "Seguridad alimentaria y recursos"})
motores

# %% [markdown]
# Dos motores crecen de forma sostenida. La salud pasó de 19,7 a 28,9 obras por cada 100 (rho 0,71; p = 0,022), en parte por la pandemia de COVID-19. La inteligencia artificial no aparecía antes de 2020 y llegó a 2,8 obras por cada 100 (rho 0,90), el mismo peso que en la región, donde se multiplicó por 6,4. El cambio climático tiene más peso en Colombia que en la región (1,33 veces), pero no crece: 22,0 por cada 100 en el primer periodo y 20,6 en el segundo.
#
# La desigualdad y la pobreza caen de forma significativa (de 12,0 a 8,8; rho −0,68; p = 0,029), igual que el acceso a los alimentos en la sección anterior. Es la señal más clara del capítulo: la investigación colombiana en seguridad alimentaria se aleja de los temas de acceso y equidad. La digitalización todavía es una señal débil (6 obras), y la urbanización casi no aparece (16 obras).
#
# ## 3. Tecnologías emergentes y señales débiles
#
# El diccionario `pr.TECNOLOGIAS_AGRO` reúne 20 tecnologías y métodos que la agenda internacional de innovación agrícola señala: desde los sensores remotos y la agricultura de precisión hasta la edición génica, los bioinsumos y las proteínas alternativas. Para cada una se calcula la señal en Colombia y en la región con la regla de `pr.senal()`: **emergente** si tiene al menos 10 obras, aparece en al menos 3 años y su peso crece 1,5 veces o más; **señal débil** si tiene menos de 10 obras o aparece en menos de 3 años. También se mide el impacto: el porcentaje de sus obras que está en el 10 % más citado del mundo.

# %%
m_co = pr.marcar(pr.texto(co), pr.TECNOLOGIAS_AGRO)
m_re = pr.marcar(pr.texto(region), pr.TECNOLOGIAS_AGRO)
t_co, t_re = pr.tasas(m_co, co.anio, P1, P2), pr.tasas(m_re, region.anio, P1, P2)
tec = pd.DataFrame({
    "Obras CO": t_co.total, "Primer año CO": t_co.primer_anio,
    "CO 2015–19 (por 100)": t_co.tasa_p1.round(2), "CO 2020–24 (por 100)": t_co.tasa_p2.round(2),
    "Cambio CO": t_co.razon.round(2), "Señal CO": t_co.apply(pr.senal, axis=1),
    "Top 10 % CO": [round(co.loc[m_co[k], "top10"].mean() * 100) if m_co[k].any() else np.nan for k in pr.TECNOLOGIAS_AGRO],
    "Obras región": t_re.total, "Región 2020–24 (por 100)": t_re.tasa_p2.round(2),
    "Cambio región": t_re.razon.round(2), "Señal región": t_re.apply(pr.senal, axis=1),
})
tec["Ventaja relativa CO"] = (tec["CO 2020–24 (por 100)"] / tec["Región 2020–24 (por 100)"]).round(2)

def situacion(f):
    """Adelante o detrás de la región: la misma regla del Caso 2 de desastres, más «En retroceso»."""
    if f["Señal CO"] in ("Ausente", "Señal débil"):
        if f["Obras región"] < 20:
            return "Sin señal"
        return "Señal débil propia" if f["Ventaja relativa CO"] >= 1 else "Brecha"
    if f["Señal CO"] == "Decreciente":
        return "En retroceso"
    if f["Ventaja relativa CO"] >= 1:
        return "Adopción temprana"
    return "Rezago"

tec["Situación"] = tec.apply(situacion, axis=1)
print(f"Línea de base: {co.top10.mean():.1%} de las obras de Colombia están en el 10 % más citado de su campo y año")
verificar(len(tec) == len(pr.TECNOLOGIAS_AGRO), f"{len(tec)} tecnologías escaneadas")
tec.sort_values("Obras CO", ascending=False)

# %%
orden = ["Adopción temprana", "Rezago", "En retroceso", "Brecha", "Señal débil propia", "Sin señal"]
colores = {"Adopción temprana": "#00b894", "Rezago": "#f47230", "En retroceso": "#8e44ad",
           "Brecha": "#d63031", "Señal débil propia": "#f2a600", "Sin señal": "#b2bec3"}
graf = tec[tec["Obras región"] > 0].reset_index(names="tecnologia").sort_values("Ventaja relativa CO")
graf["Ventaja (gráfico)"] = graf["Ventaja relativa CO"].clip(lower=0.05)  # el cero no cabe en escala log
fig = px.bar(graf, x="Ventaja (gráfico)", y="tecnologia", color="Situación", orientation="h", log_x=True,
             category_orders={"Situación": orden}, color_discrete_map=colores,
             labels={"tecnologia": "", "Ventaja (gráfico)": "Peso en Colombia / peso en el resto de la región, 2020–2024 (escala log)"},
             title="Tecnologías agrícolas: ¿adelante o detrás de la región?", height=620)
fig.add_vline(x=1, line_dash="dot", line_color="#999")
nota(fig, FUENTE)
fig.show()

# %% [markdown]
# **Adopción temprana.** Colombia va adelante en la agroforestería y las soluciones basadas en la naturaleza (22 obras, emergente; 1,27 veces el peso de la región) y en los servicios climáticos y la alerta temprana (2,52 veces).
#
# **Rezago.** En cuatro tecnologías la producción colombiana crece, pero tiene menos peso que la región: los sensores remotos (crecen 3,05 veces, con una ventaja relativa de 0,71), el aprendizaje automático (0,78; en la región se multiplicó por 4,2), los bioinsumos y el control biológico (crecen 4,5 veces, 0,81) y la selección genómica (0,82). El aprendizaje automático de Colombia tiene impacto alto: el 73 % de sus obras está en el 10 % más citado, frente a una línea de base de 41,3 %.
#
# **En retroceso.** La agricultura climáticamente inteligente fue la tecnología más estudiada en Colombia (31 obras, con 77 % en el 10 % más citado), pero su peso se redujo a la mitad (de 5,4 a 2,7 por cada 100). Lo mismo pasa con los modelos de cultivo (de 2,3 a 1,3). Colombia sigue teniendo más peso que la región en las dos, así que la caída es de un liderazgo que se reduce, no de un tema abandonado.
#
# **Brechas.** La edición génica (2 obras en Colombia, 26 en la región) y la biofortificación (3 frente a 24). **Señales débiles propias**, con pocas obras pero con igual o más peso que en la región, son el aprendizaje profundo, la agricultura de precisión y el internet de las cosas, la extensión y las plataformas digitales, la trazabilidad, las proteínas alternativas y la agricultura en ambiente controlado: todas aparecen en Colombia desde 2020 o 2021. La IA generativa no aparece, y los drones apenas empiezan (2 obras en 2024).
#
# ## 4. Escaneo inductivo: palabras clave nuevas
#
# Las palabras clave de autor que no aparecen en ninguna obra de 2015–2019 y sí en al menos tres de 2020–2024 son candidatas a señal que ninguna lista buscaba. Se buscan en Colombia y en la región; las nuevas de la región que Colombia nunca usa muestran otras brechas.

# %%
kw = (obras[["work_id", "anio", "co", "palabras_clave"]]
      .assign(clave=lambda d: d.palabras_clave.fillna("").str.lower().str.split(";")).explode("clave"))
kw["clave"] = kw.clave.str.strip()
kw = kw[kw.clave.str.len() > 2]

def nuevas(df, minimo):
    antes = set(df.loc[df.anio < 2020, "clave"])
    despues = df[df.anio >= 2020].groupby("clave").work_id.nunique()
    return despues[(despues >= minimo) & ~despues.index.isin(antes)].sort_values(ascending=False)

nuevas_co = nuevas(kw[kw.co], 3)
nuevas_re = nuevas(kw[~kw.co], 6)
claves_co = set(kw.loc[kw.co, "clave"])
pd.DataFrame({
    "Nuevas en Colombia (obras 2020–24)": pd.Series([f"{k} ({v})" for k, v in nuevas_co.head(20).items()]),
    "Nuevas en la región, ausentes en Colombia": pd.Series([f"{k} ({v})" for k, v in nuevas_re[~nuevas_re.index.isin(claves_co)].head(20).items()]),
})

# %% [markdown]
# Las palabras nuevas de Colombia muestran un cambio de escala y de enfoque más que tecnologías: la pandemia de COVID-19 (30 obras), los países de ingresos bajos y medios (15), el Sur Global (8), la economía circular (7), el CGIAR (6), los departamentos de Caquetá y Nariño (6 cada uno), las preferencias de los productores (6), los sistemas de apoyo a las decisiones (5) y la polinización con abejas (*Apis mellifera*, 5).
#
# Entre las palabras nuevas de la región que Colombia no usa están los bioestimulantes (15), la milpa (12), los programas de alimentación escolar (10), la carne de origen vegetal (7), la «agricultura 4.0» (7) y el riego por goteo subterráneo (6). Coinciden con las brechas del escaneo deductivo: bioinsumos, programas alimentarios, proteínas alternativas y agricultura digital. Como en desastres, el método también trae nombres de lugares (Rio Grande do Sul, Bahía) y términos de laboratorio (enzimas antioxidantes, antocianinas) que hay que filtrar a mano.
#
# ## 5. Leer antes de priorizar
#
# Un conteo no dice qué hace una obra con la tecnología. La celda muestra títulos recientes de Colombia para tres tecnologías.

# %%
for nombre in ["Bioinsumos y control biológico", "Aprendizaje automático", "Agricultura climáticamente inteligente"]:
    print(f"— {nombre}")
    for t in co[m_co[nombre]].sort_values("anio", ascending=False).head(4).itertuples():
        print(f"   · {t.anio}  {t.titulo[:140]}")

# %% [markdown]
# Los títulos confirman que los patrones capturan lo que buscan, con matices. En bioinsumos, tres de cuatro obras tratan de control biológico o de bacterias promotoras del crecimiento; la cuarta es sobre cría de lepidópteros en laboratorio, que sirve al control biológico solo de forma indirecta. Las cuatro obras de aprendizaje automático son aplicaciones agrícolas reales: causas de la deforestación, diagnóstico de plagas con aprendizaje profundo, detección de varroa en colmenas y deterioro poscosecha de la yuca. Las de agricultura climáticamente inteligente incluyen estudios en otros países (Etiopía) con autores colombianos, una huella de la red de centros internacionales del capítulo 3.
#
# ## 6. De las señales a la consulta a expertos
#
# Las tecnologías emergentes, las de rezago, las que retroceden, las brechas y las señales débiles propias pasan a una lista de candidatos para una primera ronda Delphi. Cada una lleva su evidencia y un enunciado que los expertos califican.

# %%
cand = tec[tec["Situación"].isin(["Rezago", "En retroceso", "Brecha", "Señal débil propia"]) | (tec["Señal CO"] == "Emergente")].copy()
cand["Evidencia"] = cand.apply(lambda f: f"{int(f['Obras CO'])} obras en Colombia ({f['Señal CO'].lower()}); "
                                         f"en la región: {f['Señal región'].lower()}, ventaja relativa {f['Ventaja relativa CO']:.2f}".replace(".", ","), axis=1)
cand["Enunciado para la ronda Delphi"] = [f"Hacia 2035, «{t.lower()}» será de uso habitual en los sistemas agroalimentarios de Colombia." for t in cand.index]
cand["Preguntas"] = "Importancia (1–5); año probable; principal barrera (datos, capacidades, financiación, regulación, demanda)"
delphi = cand[["Situación", "Evidencia", "Enunciado para la ronda Delphi", "Preguntas"]].sort_values("Situación")
delphi.to_csv(SALIDAS / "prospectiva_agro_candidatos_delphi.csv")
pd.concat([temas.assign(tipo="tema"), motores.assign(tipo="motor")]).to_csv(SALIDAS / "prospectiva_agro_tendencias.csv")
tec.to_csv(SALIDAS / "prospectiva_agro_tecnologias.csv")
verificar(len(delphi) >= 8, f"{len(delphi)} candidatos para la consulta a expertos")
delphi[["Situación", "Evidencia"]]

# %% [markdown]
# ## Ejercicios
#
# 1. **Comparar los dos temas.** Abre `salidas/prospectiva/senales_tecnologias_grd_co.csv` (desastres) y `salidas/prospectiva_agro_tecnologias.csv`. Los sensores remotos, el aprendizaje automático y los drones aparecen en los dos. ¿Colombia está igual de adelante o atrás en ambos campos? ¿Qué explicaría la diferencia?
# 2. **Un tema nuevo.** Agrega a `pr.TEMAS_AGRO` la bioeconomía y la economía circular. ¿Crecen en Colombia? ¿Y en la región?
# 3. **Umbrales.** Con menos de 300 obras colombianas en 2015–2019, prueba la señal con un mínimo de 5 obras y 2 años. ¿Qué tecnologías cambian de categoría?
# 4. **Validar un patrón.** Lee 20 títulos y resúmenes marcados como «Estabilidad y volatilidad». ¿Cuántos tratan de verdad de la estabilidad del acceso a los alimentos? Ajusta el patrón y vuelve a correr la sección 1.
# 5. **Diseña la consulta.** Elige cinco candidatos de la tabla de la sección 6 y define quiénes deberían calificarlos: investigadores, productores, gremios, entidades públicas y organismos de cooperación. Usa la guía de [Delphi](https://mromerot.github.io/ciencia-tecnologia/prospectiva/futures-toolkit/delphi/) del portal.

# %% [markdown]
# ## Lecturas y recursos
#
# - Rotolo, Hicks y Martin [@rotolo2015] definen las tecnologías emergentes por cinco atributos.
# - Rossel [@rossel2012] sobre señales débiles y alertas tempranas.
# - Kayser y Blind [@kayser2017] y Mühlroth y Grottke [@muhlroth2022] sobre minería de texto e IA para detectar tendencias.
# - En el portal: [Prospectiva de CTeI](https://mromerot.github.io/ciencia-tecnologia/prospectiva/prospectiva-ctei/), [escaneo del horizonte](https://mromerot.github.io/ciencia-tecnologia/prospectiva/futures-toolkit/escaneo-horizonte/) y [escenarios](https://mromerot.github.io/ciencia-tecnologia/prospectiva/futures-toolkit/escenarios/).
#
# ## Conclusiones
#
# 1. **Una agenda estable que se aleja del acceso.** Solo dos cambios son tendencias significativas: la caída del acceso a los alimentos y la pobreza, y la de la desigualdad como motor de cambio. La nutrición sigue siendo el tema más frecuente, pero pierde peso.
# 2. **Especialización coherente con su red.** Colombia investiga más que la región la ganadería, la estabilidad, el clima y la biodiversidad, y menos las pérdidas y el desperdicio, las políticas alimentarias y la pesca.
# 3. **Lidera en clima, pero ese liderazgo se reduce.** La agricultura climáticamente inteligente y los modelos de cultivo fueron fortalezas de alto impacto y hoy pierden peso. La agroforestería y los servicios climáticos sí avanzan.
# 4. **Va detrás en las tecnologías que la región acelera:** sensores remotos, aprendizaje automático, bioinsumos y selección genómica. Las brechas más claras son la edición génica y la biofortificación.
# 5. **La agricultura digital es todavía una señal débil**, aunque en Colombia aparece con el mismo peso que en la región: precisión e internet de las cosas, plataformas digitales, trazabilidad y aprendizaje profundo.
# 6. **Lo que sigue.** Los 15 candidatos de la sección 6 están listos para una consulta Delphi, después de validar a mano sus obras. Comparados con el [Caso 2 de desastres](../prospectiva/02-emergentes.ipynb), muestran que el aprendizaje automático va adelante en desastres y detrás en agricultura: la posición del país depende del campo, no solo de la tecnología.
#
# ## Quiz
#
# **1.** ¿Por qué se usan tasas por cada 100 obras y no conteos?
# - a) Porque los conteos no se pueden graficar
# - b) Porque el corpus crece cada año, y un conteo que sube puede solo reflejar ese crecimiento
# - c) Porque OpenAlex no da conteos
#
# :::{dropdown} Respuesta
# **b.** La tasa descuenta el crecimiento del total: un tema que crece al mismo ritmo que el corpus no gana peso.
# :::
#
# **2.** Una tecnología tiene 7 obras en Colombia, todas desde 2021, y es emergente en la región. ¿Cómo se clasifica?
# - a) Emergente en Colombia
# - b) Señal débil; si tiene menos peso que en la región, es una brecha
# - c) Decreciente
#
# :::{dropdown} Respuesta
# **b.** Con menos de 10 obras es una señal débil. Si la región la investiga más (20 obras o más y mayor peso), es una brecha.
# :::
#
# **3.** ¿Qué significa una ventaja relativa de 2,4?
# - a) Que Colombia tiene 2,4 veces más obras que la región
# - b) Que el tema pesa 2,4 veces más en la producción colombiana que en la del resto de la región
# - c) Que el tema creció 2,4 veces
#
# :::{dropdown} Respuesta
# **b.** Es una medida de especialización: compara proporciones, no tamaños.
# :::
