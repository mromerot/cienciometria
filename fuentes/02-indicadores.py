# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Capítulo 2. Indicadores bibliométricos y perfiles de país"
# short_title: "2. Indicadores y perfiles de país"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/capitulos/02-indicadores.ipynb)
#
# **Qué vas a practicar.**
# 1. Medir producción, crecimiento y participación con **conteo completo** y **conteo fraccionado**.
# 2. Verificar las leyes clásicas de la bibliometría: **Lotka** (productividad de autores) y **Bradford** (dispersión en revistas).
# 3. Medir impacto con indicadores **normalizados por campo y año** (FWCI, percentil, % en el 10 % más citado) y explicar por qué las citas brutas engañan.
# 4. Medir colaboración internacional, acceso abierto y alineación con los ODS.
# 5. Reunir todo en un **perfil de país** reutilizable y en una comparación entre países.
#
# Este capítulo parte de las tablas que el capítulo 1 ya dejó guardadas en disco (`datos/procesados/*.parquet`): aquí no se vuelve a consultar la API ni a construir `obras`, `autorias`, `obra_pais` ni `ods` desde cero, solo se leen esos archivos Parquet al principio del cuaderno.
#
# :::{admonition} Métricas responsables
# :class: important
# El Manifiesto de Leiden (Hicks et al., 2015), DORA y la coalición CoARA piden que los indicadores **apoyen** el juicio experto y no lo reemplacen. Normaliza por campo y año, publica los datos y el método, y declara la incertidumbre. Así se presentan todos los indicadores de este capítulo.
# :::
#
# :::{note} Teoría y contexto
# Las leyes de Lotka y Bradford, las teorías de la citación y los indicadores normalizados se explican en el [Módulo 3](../modulos/03-indicadores.ipynb). Los indicadores internacionales de CTI (gasto en I+D, investigadores, patentes, *rankings*) están en el artículo [Indicadores de CTI](../modulos/06-indicadores-cti.ipynb).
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
import numpy as np  # cálculo numérico (arreglos, logaritmos, percentiles)
import pandas as pd  # tablas de datos (DataFrames); se usa con el alias pd
import plotly.express as px  # gráficos interactivos de alto nivel
import plotly.graph_objects as go  # gráficos interactivos construidos pieza por pieza (más control que express)
from scipy import stats  # funciones estadísticas (aquí, regresión lineal para la ley de Lotka)
from cienciometria import PAISES, PROCESADOS, SALIDAS, verificar  # paquete propio: países del estudio, ruta de datos procesados, ruta de salidas y función de controles de calidad
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota  # paleta de colores por país y función que añade la nota de fuente a un gráfico

# Estas cuatro tablas no se crean aquí: ya quedaron guardadas en disco por el capítulo 1 (sección 4),
# como archivos Parquet en datos/procesados/. Aquí solo se leen de vuelta a memoria.
obras = pd.read_parquet(PROCESADOS / "obras.parquet")  # lee la tabla de obras (una fila por artículo)
autorias = pd.read_parquet(PROCESADOS / "autorias.parquet")  # lee la tabla de autorías (una fila por autor × institución × artículo)
obra_pais = pd.read_parquet(PROCESADOS / "obra_pais.parquet")  # lee la tabla de pertenencia de cada obra a los países del estudio
ods = pd.read_parquet(PROCESADOS / "ods.parquet")  # lee la tabla de ODS asociados a cada obra
obra_pais["nombre"] = obra_pais.pais.map(PAISES)  # agrega una columna con el nombre completo del país (a partir del código ISO)
FUENTE = "Fuente: OpenAlex (CC0), artículos 2015–2024 sobre seguridad alimentaria, sistemas alimentarios e innovación agrícola."  # texto fijo que se repite al pie de cada gráfico

# %% [markdown]
# ## 1. Producción: conteo completo y fraccionado
#
# - **Conteo completo:** cada país coautor recibe 1 por artículo. Mide *participación*.
# - **Conteo fraccionado:** el artículo se reparte según la proporción de autorías de cada país. Mide *contribución* y suma el total real de artículos.
#
# La diferencia entre ambos dice cuánto depende un país de la colaboración.

# %%
# fracción de autorías por país dentro de cada obra (una autoría = autor × obra; se toma el primer país del autor)
aut_pais = (autorias.dropna(subset=["pais"]).drop_duplicates(["work_id", "author_id"]))  # descarta autorías sin país y deja un solo país por autor y obra
frac = (aut_pais.groupby(["work_id", "pais"]).size() / aut_pais.groupby("work_id").size()).rename("fraccion").reset_index()  # para cada obra, qué proporción de sus autores es de cada país

produccion = pd.DataFrame({  # tabla con el conteo completo y el fraccionado por país
    "completo": obra_pais.groupby("pais").size(),  # una obra cuenta 1 por cada país coautor (participación)
    "fraccionado": frac[frac.pais.isin(PAISES)].groupby("pais").fraccion.sum().round(1),  # el artículo se reparte entre países según la fracción de autores (contribución)
}).rename(index=PAISES)  # cambia el índice de código ISO a nombre de país
produccion["fraccionado / completo"] = (produccion.fraccionado / produccion.completo).round(2)  # razón entre ambos conteos: qué tanto depende el país de la colaboración
produccion.sort_values("completo", ascending=False)  # muestra la tabla ordenada de mayor a menor producción

# %% [markdown]
# **Crecimiento.** La tasa de crecimiento anual compuesta (TCAC) entre el primer y el último trienio evita que un año atípico domine el resultado.

# %%
serie = obra_pais.merge(obras[["work_id", "anio"]]).groupby(["nombre", "anio"]).size().rename("obras").reset_index()  # añade el año a cada obra-país y cuenta artículos por país y año

def tcac(g):  # tasa de crecimiento anual compuesta entre el trienio inicial y el final
    ini = g[g.anio.between(2015, 2017)].obras.mean()  # promedio de artículos en 2015-2017
    fin = g[g.anio.between(2022, 2024)].obras.mean()  # promedio de artículos en 2022-2024
    return round(((fin / ini) ** (1 / 7) - 1) * 100, 1)  # tasa compuesta a 7 años entre ambos promedios, en porcentaje

crec = serie.groupby("nombre").apply(tcac, include_groups=False).rename("TCAC % (2016→2023)")  # aplica la función a cada país
fig = px.line(serie, x="anio", y="obras", color="nombre", color_discrete_map=COLOR_PAIS_NOMBRE, markers=True,
              title="Artículos por año y país (conteo completo)",
              labels={"anio": "Año", "obras": "Artículos", "nombre": "País"})  # línea de artículos por año, una línea por país, con la paleta propia
fig.update_traces(line_width=2, marker_size=8)  # engrosa las líneas y agranda los marcadores para que se vean bien
nota(fig, FUENTE).show()  # añade la nota de fuente al pie y muestra el gráfico
crec.sort_values(ascending=False).to_frame()  # muestra el crecimiento por país, de mayor a menor

# %% [markdown]
# ## 2. Ley de Lotka: pocos autores producen mucho
#
# Lotka (1926) propuso que el número de autores con $n$ publicaciones es proporcional a $1/n^{\alpha}$, con $\alpha \approx 2$. Se estima el exponente por regresión en escala log–log y se contrasta con el valor clásico.

# %%
prod_autor = autorias.drop_duplicates(["work_id", "author_id"]).groupby("author_id").size()  # cuántos artículos distintos tiene cada autor
dist = prod_autor.value_counts().sort_index()  # cuántos autores tienen 1 artículo, cuántos tienen 2, etc., ordenado de menor a mayor
x, y = np.log10(dist.index.values[:15]), np.log10(dist.values[:15])  # logaritmo base 10 de (artículos por autor, número de autores), solo los primeros 15 valores
reg = stats.linregress(x, y)  # regresión lineal sobre los logaritmos: la pendiente estima el exponente de Lotka
alpha = -reg.slope  # el exponente α es la pendiente con signo invertido
print(f"Autores: {len(prod_autor):,} | con 1 artículo: {dist.iloc[0] / dist.sum():.0%} | α estimado = {alpha:.2f} (R² = {reg.rvalue**2:.2f})")  # resumen: total de autores, % con un solo artículo, α y qué tan bien ajusta la recta

fig = go.Figure()  # figura vacía para construirla pieza por pieza
fig.add_scatter(x=dist.index[:15], y=dist.values[:15], mode="markers", name="Observado", marker=dict(size=9))  # puntos observados: artículos por autor vs. número de autores
fig.add_scatter(x=dist.index[:15], y=10 ** reg.intercept * dist.index[:15] ** reg.slope, mode="lines",
                name=f"Ajuste α = {alpha:.2f}", line=dict(width=2))  # línea del ajuste de Lotka, deshaciendo el logaritmo
fig.update_xaxes(type="log", title="Artículos por autor (n)")  # eje x en escala logarítmica
fig.update_yaxes(type="log", title="Número de autores")  # eje y en escala logarítmica
fig.update_layout(title="Distribución de productividad de autores (Lotka)")  # título del gráfico
nota(fig, FUENTE).show()  # añade la nota de fuente al pie y muestra el gráfico

# %% [markdown]
# ## 3. Ley de Bradford: núcleo de revistas
#
# Bradford (1934) observó que, si se ordenan las revistas por número de artículos y se dividen en tres zonas con un tercio de los artículos cada una, el número de revistas por zona crece como $1 : k : k^2$. El **núcleo** (zona 1) es la lista mínima de revistas para vigilar un tema.

# %%
rev = obras.dropna(subset=["revista"]).groupby("revista").size().sort_values(ascending=False)  # artículos por revista, de la más a la menos productiva
acum = rev.cumsum() / rev.sum()  # proporción acumulada de artículos a medida que se suman revistas
zona = pd.cut(acum, [0, 1 / 3, 2 / 3, 1.0001], labels=["Zona 1 (núcleo)", "Zona 2", "Zona 3"])  # divide las revistas en tres zonas, cada una con un tercio de los artículos
bradford = pd.DataFrame({"revistas": zona.value_counts().sort_index(),  # cuántas revistas caen en cada zona
                         "artículos": rev.groupby(zona, observed=True).sum()})  # cuántos artículos suma cada zona
k = bradford.revistas.iloc[1] / bradford.revistas.iloc[0]  # razón de Bradford: cuántas revistas más tiene la zona 2 que el núcleo
print(f"Razón de Bradford k ≈ {k:.1f}")  # imprime la razón k
display(bradford)  # muestra la tabla de revistas y artículos por zona
rev[zona == "Zona 1 (núcleo)"].to_frame("artículos")  # lista las revistas del núcleo con su número de artículos

# %% [markdown]
# ## 4. Impacto: de citas brutas a indicadores normalizados
#
# Un artículo de 2016 ha tenido ocho años para acumular citas; uno de 2023, uno. Y un artículo de nutrición se cita más que uno de economía agraria. Por eso se usan:
#
# - **FWCI** (*field-weighted citation impact*): citas recibidas / citas esperadas para obras del mismo campo, año y tipo. 1 = promedio mundial.
# - **Percentil de citas** y **% en el 10 % más citado** (PP top 10 %): robustos a valores extremos.
#
# La tabla muestra el efecto: la media de citas brutas cae con el año; el FWCI no.

# %%
# por año: citas brutas promedio, FWCI mediano y % de obras en el top 10 %, convertido a porcentaje y transpuesto para leer los años en columnas
obras.groupby("anio").agg(citas_medias=("citas", "mean"), fwci_mediano=("fwci", "median"),
                          pct_top10=("top10", "mean")).assign(pct_top10=lambda d: d.pct_top10 * 100).round(2).T

# %%
def indice_h(citas):  # índice h: el mayor n tal que hay al menos n artículos con al menos n citas
    c = np.sort(np.asarray(citas))[::-1]  # ordena las citas de mayor a menor
    return int((c >= np.arange(1, len(c) + 1)).sum())  # cuenta cuántas posiciones cumplen "citas ≥ posición"

imp = obra_pais.merge(obras)  # une cada obra con el país (o países) al que pertenece; esta tabla se reutiliza en el resto del capítulo
impacto = imp.groupby("nombre").agg(
    artículos=("work_id", "size"), citas_medias=("citas", "mean"), fwci_medio=("fwci", "mean"),
    fwci_mediano=("fwci", "median"), pct_top10=("top10", "mean"), indice_h=("citas", indice_h)).round(2)  # resume el impacto por país con varios indicadores a la vez
impacto["pct_top10"] = (impacto.pct_top10 * 100).round(1)  # convierte la proporción del top 10 % a porcentaje
impacto.sort_values("fwci_medio", ascending=False)  # ordena los países de mayor a menor FWCI medio

# %% [markdown]
# :::{important}
# **¿Por qué el PP top 10 % ronda el 40 % y no el 10 % esperado?** Por **sesgo de selección**: el corpus se definió con términos («food security», «food systems») de un tema muy citado, y OpenAlex normaliza contra todo el subcampo. Los artículos que usan esos términos están, en promedio, por encima de su subcampo. La comparación **entre países** sigue siendo válida porque todos comparten el mismo sesgo; la comparación **con el 10 % mundial**, no. Esta es la clase de limitación que debe ir en la primera página de un informe técnico.
# :::
#
# :::{warning}
# El FWCI **medio** se infla con pocos artículos muy citados (por ejemplo, grandes consorcios internacionales). Reporta siempre la mediana o el PP top 10 % al lado. El índice *h* depende del tamaño del corpus: sirve para describir, no para comparar países de tamaño distinto.
# :::
#
# **Intervalos de confianza por *bootstrap*** para el PP top 10 %: con pocos artículos, las diferencias entre países pueden no ser significativas.

# %%
rng = np.random.default_rng(42)  # generador de números aleatorios con semilla fija, para que el resultado sea reproducible
def ic_bootstrap(x, n=2000):  # intervalo de confianza del 95 % por remuestreo (bootstrap)
    x = np.asarray(x, dtype=float)  # convierte la serie de entrada (0/1 de estar en el top 10 %) a arreglo numérico
    medias = rng.choice(x, (n, len(x))).mean(axis=1)  # remuestrea x con reemplazo n veces y calcula la media de cada remuestra
    return pd.Series({"pp_top10": x.mean() * 100, "ic_inf": np.percentile(medias, 2.5) * 100,
                      "ic_sup": np.percentile(medias, 97.5) * 100})  # valor observado y los percentiles 2,5 y 97,5 de las medias remuestreadas, en porcentaje

ic = imp.dropna(subset=["top10"]).groupby("nombre").top10.apply(ic_bootstrap).unstack().round(1).sort_values("pp_top10")  # aplica el bootstrap a cada país y ordena por el valor observado
fig = go.Figure()  # figura vacía para construirla pieza por pieza
for nombre, f in ic.iterrows():  # recorre cada país con su valor observado e intervalo
    fig.add_scatter(x=[f.pp_top10], y=[nombre], mode="markers", marker=dict(size=11, color=COLOR_PAIS_NOMBRE[nombre]),
                    error_x=dict(type="data", symmetric=False, array=[f.ic_sup - f.pp_top10],
                                 arrayminus=[f.pp_top10 - f.ic_inf], thickness=2, width=0), showlegend=False,
                    hovertemplate=f"{nombre}: %{{x:.1f}} % (IC95 {f.ic_inf}–{f.ic_sup})<extra></extra>")  # un punto por país con una barra de error asimétrica (límite inferior y superior del intervalo)
fig.add_vline(x=10, line_dash="dot", line_color="#999", annotation_text="esperado: 10 %")  # línea de referencia en el 10 % esperado por definición
fig.update_layout(title="Artículos en el 10 % más citado del mundo (IC 95 % bootstrap)",
                  xaxis_title="% de artículos (PP top 10 %)", height=380)  # título y eje del gráfico
nota(fig, FUENTE).show()  # añade la nota de fuente al pie y muestra el gráfico

# %% [markdown]
# ## 5. Colaboración, acceso abierto y ODS

# %%
paises_obra = autorias.dropna(subset=["pais"]).groupby("work_id").pais.agg(set)  # para cada obra, el conjunto de países distintos que aparecen entre sus autores
LATAM = {"AR", "BO", "BR", "CL", "CO", "CR", "CU", "DO", "EC", "GT", "HN", "MX", "NI", "PA", "PE", "PY", "SV", "UY", "VE"}  # códigos ISO de los países de América Latina y el Caribe

def tipo_colab(row):  # clasifica el tipo de colaboración de una fila (una obra-país) según los demás países de esa obra
    otros = paises_obra.get(row.work_id, {row.pais}) - {row.pais}  # países coautores distintos del propio país de la fila
    if not otros:
        return "Nacional"  # no hay coautores de otro país
    return "Regional (ALC)" if otros <= LATAM else "Extrarregional"  # todos los demás países son de ALC, o hay al menos uno fuera de la región

imp["colaboracion"] = imp.apply(tipo_colab, axis=1)  # aplica la clasificación a cada fila de la tabla imp
colab = pd.crosstab(imp.nombre, imp.colaboracion, normalize="index").mul(100).round(1)  # % de obras de cada país en cada tipo de colaboración
colab["FWCI nacional"] = imp[imp.colaboracion == "Nacional"].groupby("nombre").fwci.median().round(2)  # impacto mediano de las obras solo nacionales, por país
colab["FWCI extrarregional"] = imp[imp.colaboracion == "Extrarregional"].groupby("nombre").fwci.median().round(2)  # impacto mediano de las obras con coautoría extrarregional, por país
colab  # muestra la tabla completa

# %%
oa_ = pd.crosstab(imp.nombre, imp.tipo_oa, normalize="index").mul(100).round(1)  # % de obras de cada país en cada tipo de acceso abierto
oa_[["diamond", "gold", "hybrid", "green", "bronze", "closed"]] if "diamond" in oa_ else oa_  # reordena las columnas de mejor a peor acceso, si existe la categoría "diamond"; si no, muestra la tabla tal cual

# %%
ods_pais = ods[ods.score >= 0.4].merge(obra_pais).groupby(["nombre", "ods"]).size().unstack(fill_value=0)  # cuenta obras por país y ODS, solo con puntaje de asociación ≥ 0,4
ods_pct = ods_pais.div(obra_pais.groupby("nombre").size(), axis=0).mul(100).round(1)  # convierte el conteo a porcentaje sobre el total de obras de cada país
top_ods = ods_pct.mean().sort_values(ascending=False).index[:7]  # los 7 ODS con mayor porcentaje promedio entre países
fig = px.imshow(ods_pct[top_ods], text_auto=".0f", aspect="auto", color_continuous_scale=["#e3effc", "#257de0", "#12407a"],
                title="% de artículos asociados a cada ODS (clasificador de OpenAlex, puntaje ≥ 0,4)",
                labels=dict(color="%", x="", y=""))  # mapa de calor: filas=país, columnas=ODS, color=porcentaje
nota(fig, FUENTE).show()  # añade la nota de fuente al pie y muestra el gráfico

# %% [markdown]
# ## 6. Perfil de país
#
# Un perfil es una **función**, no un documento hecho a mano: así se regenera para cualquier país y se actualiza cada mes. Sus salidas son una tabla plana (para Tableau o Power BI) y un texto con las cifras clave. La tabla (`perfiles`) solo existe en memoria hasta que esta sección la guarda como CSV en `datos/salidas/perfiles_pais.csv`: es la única vez en todo el capítulo que algo se escribe en disco; el texto de cada país se imprime, pero no se guarda aparte.
#
# :::{seealso} Lectura complementaria: un modelo nacional de medición
# El [Modelo nacional de medición](https://mromerot.github.io/ciencia-tecnologia/modelo-medicion) resume cómo Minciencias reconoce y clasifica los grupos de investigación y a los investigadores de Colombia: qué productos cuenta, con qué pesos y con qué categorías. Es un ejemplo real de cómo un sistema nacional de CTI convierte la producción científica en indicadores, y un contexto útil para el perfil de Colombia.
# :::

# %%
def perfil_pais(iso: str) -> dict:  # reúne en un diccionario los indicadores calculados antes en el capítulo, para un solo país
    nombre = PAISES[iso]  # nombre completo del país a partir de su código ISO
    s = imp[imp.pais == iso]  # subconjunto de obras de ese país
    inst = (autorias[(autorias.pais == iso) & autorias.work_id.isin(s.work_id)]
            .drop_duplicates(["work_id", "institucion"]).institucion.value_counts().head(5))  # las 5 instituciones de ese país con más obras
    socios = (autorias[autorias.work_id.isin(s.work_id) & (autorias.pais != iso)]
              .drop_duplicates(["work_id", "pais"]).pais.value_counts().head(5))  # los 5 países socios (coautores) más frecuentes
    p = {  # diccionario con las cifras clave del perfil, tomadas de las tablas ya calculadas (crec, produccion, colab, s)
        "país": nombre, "artículos": len(s), "TCAC_%": crec[nombre],
        "fraccionado/completo": produccion.loc[nombre, "fraccionado / completo"],
        "FWCI_mediano": round(s.fwci.median(), 2), "PP_top10_%": round(s.top10.mean() * 100, 1),
        "%_acceso_abierto": round(s.acceso_abierto.mean() * 100, 1),
        "%_extrarregional": colab.loc[nombre, "Extrarregional"],
        "instituciones_líderes": "; ".join(inst.index), "socios_principales": "; ".join(socios.index),
        "tema_más_frecuente": s.tema_principal.mode().iat[0],
    }
    p["texto"] = (f"{nombre} publicó {p['artículos']} artículos sobre seguridad alimentaria e innovación agrícola "
                  f"entre 2015 y 2024 (crecimiento anual de {p['TCAC_%']} %). Su impacto normalizado mediano es "
                  f"{p['FWCI_mediano']} y el {p['PP_top10_%']} % de sus artículos está en el 10 % más citado del mundo. "
                  f"El {p['%_extrarregional']} % se escribe con socios fuera de América Latina, sobre todo "
                  f"{p['socios_principales'].split('; ')[0]}. Lidera {p['instituciones_líderes'].split('; ')[0]}.")  # arma el párrafo de texto con las mismas cifras del diccionario
    return p

perfiles = pd.DataFrame([perfil_pais(i) for i in PAISES]).set_index("país")  # aplica la función a los seis países y junta los resultados en una tabla
perfiles.drop(columns="texto").to_csv(SALIDAS / "perfiles_pais.csv")  # guarda la tabla (sin el texto) como CSV en datos/salidas/; es la única escritura a disco de este capítulo
verificar(len(perfiles) == 6, "se generaron los seis perfiles de país")  # falla si no se generó un perfil por cada uno de los seis países
print(perfiles.loc["Colombia", "texto"])  # imprime el párrafo de texto del perfil de Colombia
perfiles.drop(columns=["texto", "instituciones_líderes"]).T  # muestra la tabla de perfiles (sin texto ni instituciones) con los países en columnas

# %% [markdown]
# ## Ejercicios
#
# 1. **Normalización propia.** Calcula un indicador tipo MNCS: divide las citas de cada artículo entre la media de citas de los artículos del **mismo año y subcampo** del corpus. Compáralo con el FWCI de OpenAlex. ¿En qué países difieren más y por qué?
# 2. **Lotka por país.** Estima el exponente α para cada país. ¿Dónde está más concentrada la producción en pocos autores?
# 3. **Perfil institucional.** Adapta `perfil_pais` a una función `perfil_institucion(nombre)` y aplícala a las tres instituciones colombianas más productivas.
# 4. **Redacción para no especialistas.** Escribe en 120 palabras, sin jerga, qué significa el FWCI mediano de Colombia para un ministro de agricultura.
#
# :::{dropdown} Pista del ejercicio 1
# ```python
# esperado = obras.groupby(["anio", "subcampo"]).citas.transform("mean")
# obras["mncs"] = obras.citas / esperado
# ```
# :::

# %% [markdown]
# ## Lecturas y recursos
#
# - Hicks y colaboradores [@hicks2015], el Manifiesto de Leiden sobre métricas responsables.
# - Waltman [@waltman2016], la revisión de referencia sobre indicadores de impacto de citación.
# - Waltman y van Eck [@waltman2015] sobre la normalización por campo y el conteo fraccionado.
# - Lotka [@lotka1926] y Bradford [@bradford1934], los artículos originales de las dos leyes.
#
# ## Conclusiones
#
# 1. **El conteo cambia el tamaño.** Con conteo fraccionado, Colombia conserva el 47 % de su producción (896 → 423 obras), la proporción más baja de los seis países; Brasil conserva el 78 %. Gran parte de la producción colombiana se comparte con coautores de otros países.
# 2. **Todos crecen rápido.** El crecimiento anual compuesto entre 2016 y 2023 va de 15,7 % (México) a 23,2 % (Chile); Colombia crece 18,0 %.
# 3. **Las leyes clásicas se cumplen, con matices.** El 83 % de los 21.202 autores tiene un solo artículo (α de Lotka = 3,13, más empinado que el 2 clásico), y 73 revistas concentran un tercio de los artículos (Bradford, k ≈ 5).
# 4. **Colombia tiene el mayor impacto normalizado** (FWCI mediano 1,99, 41,3 % de sus artículos en el 10 % más citado del mundo, índice h 99), y Brasil, el menor (1,38 y 31 %). Todos los países están por encima del promedio mundial, lo que refleja en parte el sesgo de una consulta en inglés hacia la coautoría internacional.
# 5. **El impacto viene con la colaboración.** El 64,6 % de los artículos colombianos tiene socios fuera de América Latina, con un FWCI de 3,21, frente a 0,71 de los artículos solo nacionales. El 90 % de su producción está en acceso abierto.
