# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Caso 1. Tendencias científicas y tecnológicas en la gestión del riesgo de desastres de Colombia"
# short_title: "Caso 1. Tendencias"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/prospectiva/01-tendencias.ipynb)
#
# El análisis de tendencias es la segunda etapa de un ejercicio de prospectiva de CTI y la primera que se puede calcular ([introducción de la sección](00-introduccion.md)). Responde qué está creciendo, qué se consolida y qué pierde peso en la investigación. Este estudio de caso lo hace para la gestión del riesgo de desastres (GRD) en Colombia, comparada con los otros cinco países del libro, en cinco dimensiones: el volumen de la producción, las amenazas, los procesos de la gestión del riesgo, los temas de investigación y los motores de cambio.
#
# **Pregunta del caso.** ¿Hacia dónde se ha movido la investigación colombiana en GRD entre 2015–2019 y 2020–2024, y en qué se separa de la región?
#
# **Objetivos de aprendizaje.** Al terminar podrás:
# 1. Medir el crecimiento de una producción científica y separarlo del crecimiento de las bases de datos.
# 2. Comparar la presencia de un tema entre periodos con tasas por cada 100 obras y probar si hay tendencia.
# 3. Construir un diagrama de temas según su peso y su crecimiento.
# 4. Leer una tendencia frente a la región y no solo frente al pasado del país.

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
from scipy import stats

from cienciometria import PAISES, SALIDAS, verificar
from cienciometria import prospectiva as pr
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota
from cienciometria.temas import tema

T = tema("desastres")
SAL = SALIDAS / "prospectiva"; SAL.mkdir(parents=True, exist_ok=True)
obras = pd.read_parquet(T.procesados / "obras.parquet")
obra_pais = pd.read_parquet(T.procesados / "obra_pais.parquet")
obras["co"] = obras.work_id.isin(obra_pais.loc[obra_pais.pais == "CO", "work_id"])
alcance = pr.en_alcance(obras)
print(f"Obras fuera de alcance que se excluyen: {(~alcance).sum()} ({(~alcance).mean():.1%}); en Colombia: {(~alcance & obras.co).sum()}")
obras = obras[alcance]
P1, P2 = range(2015, 2020), range(2020, 2025)
co, region = obras[obras.co], obras[~obras.co]
verificar(len(co) > 1400 and obras.anio.between(2015, 2024).all(), f"{len(co)} obras de Colombia y {len(region)} del resto de la región, 2015–2024")

# %% [markdown]
# ## A. Qué es una tendencia científica
#
# Una tendencia es un cambio sostenido en la presencia de un tema, un método o una tecnología. Para medirla hacen falta tres decisiones:
#
# 1. **Contra qué se compara.** El número de publicaciones crece en casi todos los temas porque crece la ciencia y crecen las bases de datos. Lo que interesa es si un tema gana **peso relativo**: por eso se usan tasas por cada 100 obras y no conteos.
# 2. **Qué periodos.** Comparar dos quinquenios (2015–2019 frente a 2020–2024) suaviza el ruido de los años sueltos. Una prueba de tendencia sobre la serie anual (aquí, la correlación de Spearman entre el año y la tasa) dice si el cambio es sostenido o un salto.
# 3. **Frente a quién.** Que un tema crezca en Colombia no dice si el país va adelante o atrás. La **ventaja relativa**, la tasa de Colombia dividida por la del resto de la región, lo ubica: mayor que 1 indica más peso que en la región.
#
# **Antes de medir, se limpia el corpus.** La consulta de desastres recupera falsos positivos que el [Módulo 5](../modulos/05-texto-politica.ipynb) ya detectó: la recuperación mejorada de petróleo («flooding»), el mecanizado abrasivo («erosion») y la medicina clínica de la COVID-19 («cytokine storm»). La función `pr.en_alcance()` los quita por su tema principal y su campo en OpenAlex. Conserva la salud pública, porque las epidemias y los efectos de los desastres en la salud sí son parte del campo.
#
# Los términos se buscan con expresiones regulares en inglés y español en el título, las palabras clave y el resumen (diccionarios en `cienciometria.prospectiva`). Es el mismo principio del clasificador por reglas del [Módulo 5](../modulos/05-texto-politica.ipynb): rápido y transparente, pero con falsos positivos que hay que revisar.

# %% [markdown]
# ## B. Laboratorio
#
# ### B.1 Volumen: cuánto crece la producción

# %%
anual = (obra_pais.merge(obras[["work_id", "anio"]], on="work_id").groupby(["pais", "anio"]).size()
         .rename("obras").reset_index())
anual["nombre"] = anual.pais.map(PAISES)
anual["indice"] = anual.obras / anual.groupby("pais").obras.transform(lambda s: s.iloc[0]) * 100
crec = anual.groupby("nombre").apply(lambda d: ((d.obras.iloc[-1] / d.obras.iloc[0]) ** (1 / 9) - 1) * 100, include_groups=False)
fig = px.line(anual, x="anio", y="indice", color="nombre", markers=True, color_discrete_map=COLOR_PAIS_NOMBRE,
              labels={"anio": "Año", "indice": "Índice (2015 = 100)", "nombre": ""},
              title="Crecimiento de la producción en gestión del riesgo de desastres (2015 = 100)")
nota(fig, "Obras con al menos un autor de cada país; conteo completo. Fuente: OpenAlex (CC0).")
fig.show()
crec.round(1).rename("Crecimiento anual compuesto 2015–2024 (%)").sort_values(ascending=False).to_frame()

# %% [markdown]
# La producción colombiana en gestión del riesgo creció 9,4 % al año entre 2015 y 2024: se multiplicó por 2,2 en nueve años. Es el tercer ritmo de la región, después de Perú (13,8 %) y Brasil (11,5 %), y casi el doble del de Argentina (5,0 %). Parte de ese crecimiento es de la base de datos, que indexa cada año más revistas; por eso la comparación entre países, que comparten la misma base, dice más que la cifra absoluta. Antes de medir se excluyeron 1.052 obras fuera de alcance (5,1 % del corpus), 123 de ellas de Colombia.
#
# ### B.2 Amenazas: qué peligros se estudian más que antes

# %%
def comparar(diccionario):
    """Tasas por periodo en Colombia y en el resto de la región, ventaja relativa y prueba de tendencia."""
    m_co = pr.marcar(pr.texto(co), diccionario)
    m_re = pr.marcar(pr.texto(region), diccionario)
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

amenazas, m_amenazas = comparar(pr.AMENAZAS)
amenazas

# %%
serie = (pd.DataFrame({k: co.anio[m_amenazas[k]].value_counts() for k in pr.AMENAZAS}).fillna(0)
         .div(co.anio.value_counts(), axis=0).mul(100).sort_index())
fig = px.imshow(serie.T.round(1), text_auto=True, aspect="auto", color_continuous_scale="Blues",
                labels=dict(x="Año", y="", color="Por 100 obras"),
                title="Amenazas en la investigación colombiana en GRD: obras por cada 100, por año")
nota(fig, "Una obra puede mencionar varias amenazas. Fuente: OpenAlex (CC0); diccionario de cienciometria.prospectiva.")
fig.show()

# %% [markdown]
# Las inundaciones (21,8 obras por cada 100 en 2020–2024), los sismos (18,1), El Niño y La Niña (14,7) y los volcanes (14,1) siguen siendo el núcleo de la investigación colombiana. Pero las únicas tendencias sostenidas, con una correlación significativa entre el año y la tasa, son de amenazas ligadas al clima: la sequía (rho 0,70), los incendios forestales (rho 0,78) y el calor extremo (rho 0,93), que pasó de 0,1 a 1,7 obras por cada 100.
#
# La ventaja relativa muestra dos grupos. Colombia investiga más que la región El Niño y La Niña (1,70 veces), los movimientos en masa (1,57), las amenazas costeras (1,59) y los sismos (1,28): son sus especialidades. En cambio, las amenazas climáticas que más crecen en el país siguen por debajo de la región: la sequía (0,64) y los incendios forestales (0,54). Colombia no está abriendo esos temas, los está alcanzando. Las amenazas tecnológicas tienen una ventaja de 3,24, pero con solo 13 obras.
#
# ### B.3 Procesos de la gestión del riesgo
#
# La ley colombiana organiza la gestión del riesgo en tres procesos: conocimiento del riesgo, reducción del riesgo y manejo de desastres. Una agenda dominada por el diagnóstico deja sin evidencia a quienes deben reducir el riesgo o responder.

# %%
procesos, m_procesos = comparar(pr.PROCESOS)
procesos

# %% [markdown]
# El conocimiento del riesgo domina: aparece en 25,7 de cada 100 obras de 2020–2024. Pero su peso cae levemente en Colombia (×0,93) mientras crece en la región (×1,12). La reducción del riesgo gana peso (de 12,6 a 14,2 por cada 100) y es el proceso donde Colombia más se distingue de la región (1,25 veces). El manejo de desastres se mantiene cerca de 10,5 por cada 100 y está por debajo de la región (0,89). Ninguno de los tres cambios es una tendencia significativa. Los patrones de procesos son amplios y una obra puede no caer en ninguno; sirven para ver el balance, no para contar con precisión.
#
# ### B.4 Temas de investigación: un diagrama de peso y crecimiento
#
# OpenAlex asigna a cada obra un tema principal de su clasificación (unos 4.500 temas). El diagrama ubica los temas más frecuentes de Colombia según su peso en 2020–2024 (eje horizontal) y su cambio frente a 2015–2019 (eje vertical). Los cuadrantes se leen como en un diagrama estratégico: **motores** (mucho peso y crecen), **consolidados** (mucho peso y no crecen), **emergentes** (poco peso y crecen) y **en declive** (poco peso y no crecen).

# %%
top = co.tema_principal.value_counts().head(25).index
tm = (co[co.tema_principal.isin(top)].assign(periodo=lambda d: np.where(d.anio < 2020, "p1", "p2"))
      .groupby(["tema_principal", "periodo"]).size().unstack(fill_value=0))
tm["peso_p2"] = tm.p2 / co.anio.isin(P2).sum() * 100
tm["cambio"] = (tm.p2 / co.anio.isin(P2).sum()) / (tm.p1 / co.anio.isin(P1).sum()).replace(0, np.nan)
corte_peso = tm.peso_p2.median()
tm["cuadrante"] = np.select([(tm.peso_p2 >= corte_peso) & (tm.cambio >= 1), (tm.peso_p2 >= corte_peso),
                             (tm.cambio >= 1)], ["Motor", "Consolidado", "Emergente"], "En declive")
fig = px.scatter(tm.reset_index(), x="peso_p2", y="cambio", text="tema_principal", color="cuadrante",
                 size=tm.p1.values + tm.p2.values, log_y=True,
                 labels={"peso_p2": "Peso 2020–2024 (obras por cada 100)", "cambio": "Cambio frente a 2015–2019 (escala log)", "cuadrante": ""},
                 title="Temas de la investigación colombiana en GRD según su peso y su crecimiento")
fig.add_hline(y=1, line_dash="dot", line_color="#999"); fig.add_vline(x=corte_peso, line_dash="dot", line_color="#999")
fig.update_traces(textposition="top center", textfont_size=9)
nota(fig, "Los 25 temas principales (clasificación de OpenAlex) más frecuentes en Colombia. Fuente: OpenAlex (CC0).")
fig.show()
tm.sort_values("cambio", ascending=False)[["p1", "p2", "peso_p2", "cambio", "cuadrante"]].round(2)

# %% [markdown]
# El diagrama muestra un desplazamiento de la geofísica hacia el clima y la gestión. Los **motores** son la variabilidad climática y sus modelos (5,4 obras por cada 100, ×1,58), el comportamiento sísmico de las estructuras (6,4, estable), la gestión de desastres y la resiliencia (3,3, ×1,37) y los efectos del fuego en los ecosistemas, que pasó de 3 a 21 obras. Están **consolidados** los deslizamientos, la tectónica andina, el riesgo de inundación, el drenaje urbano y la dinámica costera. **Pierden peso** la sismología y la tectónica de terremotos (×0,33 a ×0,66) y la erosión de suelos (×0,35). Entre los **emergentes** están los impactos del cambio climático en la agricultura (de 3 a 10 obras) y el análisis estructural de la mampostería.
#
# ### B.5 Motores de cambio
#
# Los motores de cambio, o megatendencias, son fuerzas de largo plazo, observables hoy, que transforman el contexto donde se generan los riesgos. La lista adapta las megatendencias que vigila el Centro Común de Investigación de la Comisión Europea. Medir cuánto los menciona la investigación indica si la ciencia del país está mirando las causas de fondo del riesgo futuro.

# %%
motores, m_motores = comparar(pr.MOTORES)
motores

# %%
mot = motores.reset_index(names="motor")
fig = px.scatter(mot, x="Cambio región", y="Cambio CO", size="Obras CO", text="motor",
                 labels={"Cambio región": "Cambio en el resto de la región (2020–24 / 2015–19)",
                         "Cambio CO": "Cambio en Colombia"},
                 title="Motores de cambio: ¿la investigación colombiana sigue a la región?")
lim = [0, max(mot["Cambio región"].max(), mot["Cambio CO"].max()) * 1.1]
fig.add_scatter(x=lim, y=lim, mode="lines", line=dict(dash="dot", color="#999"), name="Igual cambio", showlegend=False)
fig.update_traces(textposition="top center", textfont_size=10, selector=dict(mode="markers+text"))
nota(fig, "Sobre la diagonal, el motor crece más en Colombia que en la región. Fuente: OpenAlex (CC0).")
fig.show()

# %% [markdown]
# Colombia sigue a la región en los motores que más amplifican el riesgo. La mención del cambio climático pasó de 11,0 a 16,2 obras por cada 100, con una tendencia significativa (rho 0,77), al mismo ritmo de la región (×1,45). La inteligencia artificial casi se triplicó (×2,81), pero en la región se multiplicó por 4,04: Colombia empezó antes y la región la está alcanzando. Los motores donde Colombia tiene más peso que la región son la demografía y la migración (1,55 veces, con tendencia significativa) y la seguridad alimentaria (1,47).
#
# El hallazgo más relevante para una agenda es lo que no crece. La urbanización, que la literatura considera una causa de fondo del riesgo, es el motor que menos crece en Colombia (×1,19), no muestra tendencia (rho −0,03) y está por debajo de la región (0,93). La desigualdad y la pobreza también están por debajo (0,89), y la digitalización casi no aparece (6 obras).
#
# ### B.6 Validar antes de concluir
#
# Un diccionario siempre arrastra falsos positivos. Antes de usar una tendencia hay que leer una muestra. La celda muestra tres títulos al azar de Colombia para tres términos que crecieron.

# %%
for nombre, m in [("Epidemias", m_amenazas), ("Calor extremo", m_amenazas), ("Salud", m_motores)]:
    print(f"— {nombre}")
    for t in co[m[nombre]].sample(3, random_state=1).titulo:
        print("   ·", t[:150])

# %% [markdown]
# La muestra enseña a desconfiar de los patrones amplios. Después de excluir la medicina clínica, «Epidemias» recupera obras pertinentes: gestión de crisis, efectos psicosociales de la cuarentena y riesgo multiamenaza durante la COVID-19. «Calor extremo» acierta en dos de tres. «Salud», en cambio, arrastra falsos positivos (estrés hídrico de plantas, polvo atmosférico, marcas comerciales durante la pandemia) porque palabras como *disease* o *mortality* aparecen en muchos contextos. Los motores de cambio deben leerse como indicativos, y una cifra que vaya a un informe necesita una muestra revisada a mano (ejercicio 2).
#
# ### B.7 Tabla de tendencias
#
# Las tres tablas se guardan juntas en `salidas/prospectiva/tendencias_grd_co.csv` como insumo para la etapa siguiente.

# %%
tendencias = pd.concat({"Amenaza": amenazas, "Proceso": procesos, "Motor de cambio": motores}, names=["dimension", "termino"])
tendencias.to_csv(SAL / "tendencias_grd_co.csv")
verificar(len(tendencias) == len(pr.AMENAZAS) + len(pr.PROCESOS) + len(pr.MOTORES), "tabla de tendencias guardada")

# %% [markdown]
# ## C. Ejercicios
#
# 1. **Otro corte de periodos.** Cambia `P1` y `P2` a 2015–2017 y 2022–2024. ¿Qué amenazas cambian de clasificación? ¿Qué te dice eso sobre la estabilidad de una tendencia?
# 2. **Precisión del diccionario.** Toma 30 obras al azar marcadas como «Salud» y clasifícalas a mano como pertinentes o no. Calcula la precisión y ajusta el patrón en `cienciometria.prospectiva.MOTORES`.
# 3. **Otro país como referencia.** Repite la ventaja relativa comparando Colombia solo con Chile, el país con mayor impacto normalizado ([Módulo 3](../modulos/03-indicadores.ipynb)). ¿En qué amenazas Colombia tiene más peso que Chile?
# 4. **Ráfagas.** Aplica la detección de ráfagas de Kleinberg del [Módulo 5](../modulos/05-texto-politica.ipynb) a las palabras clave de Colombia y compara las ráfagas con los temas emergentes del diagrama.
#
# ## D. Lecturas y recursos
#
# - Kayser y Blind [@kayser2017] sobre cómo la minería de textos amplía la base de evidencia de la prospectiva.
# - Mühlroth y Grottke [@muhlroth2022] sobre la detección de tendencias con inteligencia artificial.
# - [Prospectiva de CTeI](https://mromerot.github.io/ciencia-tecnologia/prospectiva/prospectiva-ctei), en el portal, para las seis etapas y los ejercicios internacionales en gestión del riesgo.
# - [Mapeo de impulsores](https://mromerot.github.io/ciencia-tecnologia/prospectiva/futures-toolkit/mapeo-impulsores), del *Futures Toolkit*, para trabajar los motores de cambio con un grupo.
#
# ## E. Conclusiones
#
# 1. **Crecimiento.** La investigación colombiana en gestión del riesgo creció 9,4 % al año entre 2015 y 2024, el tercer ritmo de los seis países.
# 2. **La agenda se mueve hacia el clima.** Las únicas tendencias sostenidas en amenazas son la sequía, los incendios forestales y el calor extremo. En las dos primeras Colombia todavía investiga menos que la región: es un tema en el que va detrás.
# 3. **Especialidades.** Colombia tiene más peso que la región en El Niño y La Niña, movimientos en masa, amenazas costeras y sismos.
# 4. **Procesos.** El conocimiento del riesgo domina, pero la reducción del riesgo es el proceso que más gana y donde el país más se distingue. El manejo de desastres está por debajo de la región.
# 5. **Motores de cambio.** El país sigue al mundo en cambio climático e inteligencia artificial, pero la urbanización y la desigualdad, causas de fondo del riesgo futuro, no crecen y están por debajo de la región.
# 6. **Lo que sigue.** Estas tendencias describen lo consolidado. El [Caso 2](02-emergentes.ipynb) busca lo que apenas aparece: tecnologías emergentes y señales débiles. Los dos juntos son el insumo de la consulta a expertos.
#
# ## F. Quiz
#
# **1.** ¿Por qué se comparan tasas por cada 100 obras y no conteos?
# - a) Porque los conteos son difíciles de calcular
# - b) Porque casi todos los temas crecen con la ciencia y con las bases de datos; la tasa muestra si un tema gana peso relativo
# - c) Porque OpenAlex no publica conteos
#
# :::{dropdown} Respuesta
# **b.** Un tema que crece igual que el total no gana importancia; la tasa descuenta ese crecimiento.
# :::
#
# **2.** La ventaja relativa de Colombia en una amenaza es 1,5. ¿Qué significa?
# - a) Que en Colombia la amenaza tiene 1,5 veces el peso que tiene en el resto de la región
# - b) Que creció 50 % en Colombia
# - c) Que Colombia publica 1,5 veces más obras que la región
#
# :::{dropdown} Respuesta
# **a.** Es la tasa por cada 100 obras de Colombia dividida por la del resto de la región en el mismo periodo.
# :::
#
# **3.** En el diagrama de temas, ¿qué es un tema «emergente»?
# - a) Uno con mucho peso que deja de crecer
# - b) Uno con poco peso que crece frente al periodo anterior
# - c) Uno que no existía antes de 2020
#
# :::{dropdown} Respuesta
# **b.** Poco peso y crecimiento; es candidato a revisar en la etapa de señales débiles ([Caso 2](02-emergentes.ipynb)).
# :::
