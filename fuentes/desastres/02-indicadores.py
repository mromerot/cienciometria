# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Capítulo 2. Indicadores bibliométricos y perfiles de país en desastres"
# short_title: "2. Indicadores y perfiles de país"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/desastres/02-indicadores.ipynb)
#
# :::{admonition} Qué entrena este capítulo
# :class: tip
# - **Analista 2 (STI Data Analytics, Big Data and AI Specialist):** *Conduct large-scale bibliometric and scientometric analyses … to characterise STI portfolios* (aquí, el de riesgo de desastres).
# - **Analista 1 (STI Policy Analysis Specialist):** *Produce … country-level STI policy profiles and comparative cross-country analyses*.
# - **Mismo flujo, otro tema.** Repite el [capítulo 2 de seguridad alimentaria](../capitulos/02-indicadores.ipynb) sobre las tablas que produjo el [capítulo 1 de este flujo](01-pipeline-datos.ipynb).
# :::
#
# **Qué vas a practicar.**
# 1. Medir producción, crecimiento y participación con **conteo completo** y **conteo fraccionado**.
# 2. Verificar las leyes clásicas de la bibliometría: **Lotka** (productividad de autores) y **Bradford** (dispersión en revistas).
# 3. Medir impacto con indicadores **normalizados por campo y año** (FWCI, percentil, % en el 10 % más citado) y explicar por qué las citas brutas engañan.
# 4. Medir colaboración internacional, acceso abierto y alineación con los ODS.
# 5. Reunir todo en un **perfil de país** reutilizable y en una comparación entre países.
#
# :::{admonition} Métricas responsables
# :class: important
# El Manifiesto de Leiden (Hicks et al., 2015), DORA y la coalición CoARA piden que los indicadores **apoyen** el juicio experto y no lo reemplacen. Normaliza por campo y año, publica los datos y el método, y declara la incertidumbre. Así se presentan todos los indicadores de este capítulo.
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
    os.chdir("/content/cienciometria/desastres")
    from cienciometria.colab import preparar
    preparar()

# %%
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from scipy import stats
from cienciometria import PAISES, verificar
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota
from cienciometria.temas import tema

T = tema("desastres")
PROCESADOS, SALIDAS = T.procesados, T.salidas

obras = pd.read_parquet(PROCESADOS / "obras.parquet")
autorias = pd.read_parquet(PROCESADOS / "autorias.parquet")
obra_pais = pd.read_parquet(PROCESADOS / "obra_pais.parquet")
ods = pd.read_parquet(PROCESADOS / "ods.parquet")
obra_pais["nombre"] = obra_pais.pais.map(PAISES)
FUENTE = T.fuente

# %% [markdown]
# ## 1. Producción: conteo completo y fraccionado
#
# - **Conteo completo:** cada país coautor recibe 1 por artículo. Mide *participación*.
# - **Conteo fraccionado:** el artículo se reparte según la proporción de autorías de cada país. Mide *contribución* y suma el total real de artículos.
#
# La diferencia entre ambos dice cuánto depende un país de la colaboración.

# %%
# fracción de autorías por país dentro de cada obra (una autoría = autor × obra; se toma el primer país del autor)
aut_pais = (autorias.dropna(subset=["pais"]).drop_duplicates(["work_id", "author_id"]))
frac = (aut_pais.groupby(["work_id", "pais"]).size() / aut_pais.groupby("work_id").size()).rename("fraccion").reset_index()

produccion = pd.DataFrame({
    "completo": obra_pais.groupby("pais").size(),
    "fraccionado": frac[frac.pais.isin(PAISES)].groupby("pais").fraccion.sum().round(1),
}).rename(index=PAISES)
produccion["fraccionado / completo"] = (produccion.fraccionado / produccion.completo).round(2)
produccion.sort_values("completo", ascending=False)

# %% [markdown]
# **Crecimiento.** La tasa de crecimiento anual compuesta (TCAC) entre el primer y el último trienio evita que un año atípico domine el resultado.

# %%
serie = obra_pais.merge(obras[["work_id", "anio"]]).groupby(["nombre", "anio"]).size().rename("obras").reset_index()

def tcac(g):
    ini = g[g.anio.between(2015, 2017)].obras.mean()
    fin = g[g.anio.between(2022, 2024)].obras.mean()
    return round(((fin / ini) ** (1 / 7) - 1) * 100, 1)

crec = serie.groupby("nombre").apply(tcac, include_groups=False).rename("TCAC % (2016→2023)")
fig = px.line(serie, x="anio", y="obras", color="nombre", color_discrete_map=COLOR_PAIS_NOMBRE, markers=True,
              title="Artículos por año y país (conteo completo)",
              labels={"anio": "Año", "obras": "Artículos", "nombre": "País"})
fig.update_traces(line_width=2, marker_size=8)
nota(fig, FUENTE).show()
crec.sort_values(ascending=False).to_frame()

# %% [markdown]
# ## 2. Ley de Lotka: pocos autores producen mucho
#
# Lotka (1926) propuso que el número de autores con $n$ publicaciones es proporcional a $1/n^{\alpha}$, con $\alpha \approx 2$. Se estima el exponente por regresión en escala log–log y se contrasta con el valor clásico.

# %%
prod_autor = autorias.drop_duplicates(["work_id", "author_id"]).groupby("author_id").size()
dist = prod_autor.value_counts().sort_index()
x, y = np.log10(dist.index.values[:15]), np.log10(dist.values[:15])
reg = stats.linregress(x, y)
alpha = -reg.slope
print(f"Autores: {len(prod_autor):,} | con 1 artículo: {dist.iloc[0] / dist.sum():.0%} | α estimado = {alpha:.2f} (R² = {reg.rvalue**2:.2f})")

fig = go.Figure()
fig.add_scatter(x=dist.index[:15], y=dist.values[:15], mode="markers", name="Observado", marker=dict(size=9))
fig.add_scatter(x=dist.index[:15], y=10 ** reg.intercept * dist.index[:15] ** reg.slope, mode="lines",
                name=f"Ajuste α = {alpha:.2f}", line=dict(width=2))
fig.update_xaxes(type="log", title="Artículos por autor (n)")
fig.update_yaxes(type="log", title="Número de autores")
fig.update_layout(title="Distribución de productividad de autores (Lotka)")
nota(fig, FUENTE).show()

# %% [markdown]
# ## 3. Ley de Bradford: núcleo de revistas
#
# Bradford (1934) observó que, si se ordenan las revistas por número de artículos y se dividen en tres zonas con un tercio de los artículos cada una, el número de revistas por zona crece como $1 : k : k^2$. El **núcleo** (zona 1) es la lista mínima de revistas para vigilar un tema.

# %%
rev = obras.dropna(subset=["revista"]).groupby("revista").size().sort_values(ascending=False)
acum = rev.cumsum() / rev.sum()
zona = pd.cut(acum, [0, 1 / 3, 2 / 3, 1.0001], labels=["Zona 1 (núcleo)", "Zona 2", "Zona 3"])
bradford = pd.DataFrame({"revistas": zona.value_counts().sort_index(),
                         "artículos": rev.groupby(zona, observed=True).sum()})
k = bradford.revistas.iloc[1] / bradford.revistas.iloc[0]
print(f"Razón de Bradford k ≈ {k:.1f}")
display(bradford)
rev[zona == "Zona 1 (núcleo)"].to_frame("artículos")

# %% [markdown]
# ## 4. Impacto: de citas brutas a indicadores normalizados
#
# Un artículo de 2016 ha tenido ocho años para acumular citas; uno de 2023, uno. Y un artículo de sismología o hidrología se cita distinto que uno de política pública o de salud. Por eso se usan:
#
# - **FWCI** (*field-weighted citation impact*): citas recibidas / citas esperadas para obras del mismo campo, año y tipo. 1 = promedio mundial.
# - **Percentil de citas** y **% en el 10 % más citado** (PP top 10 %): robustos a valores extremos.
#
# La tabla muestra el efecto: la media de citas brutas cae con el año; el FWCI no.

# %%
obras.groupby("anio").agg(citas_medias=("citas", "mean"), fwci_mediano=("fwci", "median"),
                          pct_top10=("top10", "mean")).assign(pct_top10=lambda d: d.pct_top10 * 100).round(2).T

# %%
def indice_h(citas):
    c = np.sort(np.asarray(citas))[::-1]
    return int((c >= np.arange(1, len(c) + 1)).sum())

imp = obra_pais.merge(obras)
impacto = imp.groupby("nombre").agg(
    artículos=("work_id", "size"), citas_medias=("citas", "mean"), fwci_medio=("fwci", "mean"),
    fwci_mediano=("fwci", "median"), pct_top10=("top10", "mean"), indice_h=("citas", indice_h)).round(2)
impacto["pct_top10"] = (impacto.pct_top10 * 100).round(1)
impacto.sort_values("fwci_medio", ascending=False)

# %% [markdown]
# :::{important}
# **¿Por qué el PP top 10 % va del 14 % al 24 % y no ronda el 10 % esperado?** Por **sesgo de selección**, aunque menor que con una consulta estrecha. La consulta exige una amenaza *y* un término de contexto de riesgo, y los artículos que combinan ambos se citan más que el promedio de su subcampo (geofísica, hidrología, ciencias ambientales). Con una primera versión de solo tres frases («disaster risk», «natural hazards», «disaster management») el rango era del 18 % al 42 %: cuanto más estrecha y «de moda» es la consulta, más se infla este indicador. La comparación **entre países** sigue siendo válida porque todos comparten el mismo sesgo; la comparación **con el 10 % mundial**, no.
# :::
#
# :::{warning}
# El FWCI **medio** se infla con pocos artículos muy citados (por ejemplo, grandes consorcios internacionales). Reporta siempre la mediana o el PP top 10 % al lado. El índice *h* depende del tamaño del corpus: sirve para describir, no para comparar países de tamaño distinto.
# :::
#
# **Intervalos de confianza por *bootstrap*** para el PP top 10 %: con pocos artículos, las diferencias entre países pueden no ser significativas.

# %%
rng = np.random.default_rng(42)
def ic_bootstrap(x, n=2000):
    x = np.asarray(x, dtype=float)
    medias = rng.choice(x, (n, len(x))).mean(axis=1)
    return pd.Series({"pp_top10": x.mean() * 100, "ic_inf": np.percentile(medias, 2.5) * 100,
                      "ic_sup": np.percentile(medias, 97.5) * 100})

ic = imp.dropna(subset=["top10"]).groupby("nombre").top10.apply(ic_bootstrap).unstack().round(1).sort_values("pp_top10")
fig = go.Figure()
for nombre, f in ic.iterrows():
    fig.add_scatter(x=[f.pp_top10], y=[nombre], mode="markers", marker=dict(size=11, color=COLOR_PAIS_NOMBRE[nombre]),
                    error_x=dict(type="data", symmetric=False, array=[f.ic_sup - f.pp_top10],
                                 arrayminus=[f.pp_top10 - f.ic_inf], thickness=2, width=0), showlegend=False,
                    hovertemplate=f"{nombre}: %{{x:.1f}} % (IC95 {f.ic_inf}–{f.ic_sup})<extra></extra>")
fig.add_vline(x=10, line_dash="dot", line_color="#999", annotation_text="esperado: 10 %")
fig.update_layout(title="Artículos en el 10 % más citado del mundo (IC 95 % bootstrap)",
                  xaxis_title="% de artículos (PP top 10 %)", height=380)
nota(fig, FUENTE).show()

# %% [markdown]
# ## 5. Colaboración, acceso abierto y ODS

# %%
paises_obra = autorias.dropna(subset=["pais"]).groupby("work_id").pais.agg(set)
LATAM = {"AR", "BO", "BR", "CL", "CO", "CR", "CU", "DO", "EC", "GT", "HN", "MX", "NI", "PA", "PE", "PY", "SV", "UY", "VE"}

def tipo_colab(row):
    otros = paises_obra.get(row.work_id, {row.pais}) - {row.pais}
    if not otros:
        return "Nacional"
    return "Regional (ALC)" if otros <= LATAM else "Extrarregional"

imp["colaboracion"] = imp.apply(tipo_colab, axis=1)
colab = pd.crosstab(imp.nombre, imp.colaboracion, normalize="index").mul(100).round(1)
colab["FWCI nacional"] = imp[imp.colaboracion == "Nacional"].groupby("nombre").fwci.median().round(2)
colab["FWCI extrarregional"] = imp[imp.colaboracion == "Extrarregional"].groupby("nombre").fwci.median().round(2)
colab

# %%
oa_ = pd.crosstab(imp.nombre, imp.tipo_oa, normalize="index").mul(100).round(1)
oa_[["diamond", "gold", "hybrid", "green", "bronze", "closed"]] if "diamond" in oa_ else oa_

# %%
ods_pais = ods[ods.score >= 0.4].merge(obra_pais).groupby(["nombre", "ods"]).size().unstack(fill_value=0)
ods_pct = ods_pais.div(obra_pais.groupby("nombre").size(), axis=0).mul(100).round(1)
top_ods = ods_pct.mean().sort_values(ascending=False).index[:7]
fig = px.imshow(ods_pct[top_ods], text_auto=".0f", aspect="auto", color_continuous_scale=["#e3effc", "#257de0", "#12407a"],
                title="% de artículos asociados a cada ODS (clasificador de OpenAlex, puntaje ≥ 0,4)",
                labels=dict(color="%", x="", y=""))
nota(fig, FUENTE).show()

# %% [markdown]
# ## 6. Perfil de país
#
# Un perfil es una **función**, no un documento hecho a mano: así se regenera para cualquier país y se actualiza cada mes. Sus salidas son una tabla plana (para Tableau o Power BI) y un texto con las cifras clave.
#
# :::{seealso} Lectura complementaria: un modelo nacional de medición
# El [Modelo nacional de medición](https://mromerot.github.io/ciencia-tecnologia/modelo-medicion) resume cómo Minciencias reconoce y clasifica los grupos de investigación y a los investigadores de Colombia: qué productos cuenta, con qué pesos y con qué categorías. Es un ejemplo real de cómo un sistema nacional de CTI convierte la producción científica en indicadores, y un contexto útil para el perfil de Colombia.
# :::

# %%
def perfil_pais(iso: str) -> dict:
    nombre = PAISES[iso]
    s = imp[imp.pais == iso]
    inst = (autorias[(autorias.pais == iso) & autorias.work_id.isin(s.work_id)]
            .drop_duplicates(["work_id", "institucion"]).institucion.value_counts().head(5))
    socios = (autorias[autorias.work_id.isin(s.work_id) & (autorias.pais != iso)]
              .drop_duplicates(["work_id", "pais"]).pais.value_counts().head(5))
    p = {
        "país": nombre, "artículos": len(s), "TCAC_%": crec[nombre],
        "fraccionado/completo": produccion.loc[nombre, "fraccionado / completo"],
        "FWCI_mediano": round(s.fwci.median(), 2), "PP_top10_%": round(s.top10.mean() * 100, 1),
        "%_acceso_abierto": round(s.acceso_abierto.mean() * 100, 1),
        "%_extrarregional": colab.loc[nombre, "Extrarregional"],
        "instituciones_líderes": "; ".join(inst.index), "socios_principales": "; ".join(socios.index),
        "tema_más_frecuente": s.tema_principal.mode().iat[0],
    }
    p["texto"] = (f"{nombre} publicó {p['artículos']} artículos sobre riesgo de desastres "
                  f"entre 2015 y 2024 (crecimiento anual de {p['TCAC_%']} %). Su impacto normalizado mediano es "
                  f"{p['FWCI_mediano']} y el {p['PP_top10_%']} % de sus artículos está en el 10 % más citado del mundo. "
                  f"El {p['%_extrarregional']} % se escribe con socios fuera de América Latina, sobre todo "
                  f"{p['socios_principales'].split('; ')[0]}. Lidera {p['instituciones_líderes'].split('; ')[0]}.")
    return p

perfiles = pd.DataFrame([perfil_pais(i) for i in PAISES]).set_index("país")
perfiles.drop(columns="texto").to_csv(SALIDAS / "perfiles_pais.csv")
verificar(len(perfiles) == 6, "se generaron los seis perfiles de país")
print(perfiles.loc["Colombia", "texto"])
perfiles.drop(columns=["texto", "instituciones_líderes"]).T

# %% [markdown]
# ## Ejercicios
#
# 1. **Normalización propia.** Calcula un indicador tipo MNCS: divide las citas de cada artículo entre la media de citas de los artículos del **mismo año y subcampo** del corpus. Compáralo con el FWCI de OpenAlex. ¿En qué países difieren más y por qué?
# 2. **Lotka por país.** Estima el exponente α para cada país. ¿Dónde está más concentrada la producción en pocos autores?
# 3. **Perfil institucional.** Adapta `perfil_pais` a una función `perfil_institucion(nombre)` y aplícala a las tres instituciones colombianas más productivas.
# 4. **Redacción para no especialistas.** Escribe en 120 palabras, sin jerga, qué significa el FWCI mediano de Colombia para el director de una entidad nacional de gestión del riesgo.
# 5. **Comparación entre flujos.** Lee `perfiles_pais.csv` de los dos temas (`tema("agro").salidas` y `tema("desastres").salidas`) y compara para cada país el FWCI mediano y el % extrarregional. ¿En qué tema depende más cada país de la colaboración externa?
#
# :::{dropdown} Pista del ejercicio 1
# ```python
# esperado = obras.groupby(["anio", "subcampo"]).citas.transform("mean")
# obras["mncs"] = obras.citas / esperado
# ```
# :::
