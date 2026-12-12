# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Capítulo 8. Tableros y comunicación para públicos no especialistas"
# short_title: "8. Tableros"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/capitulos/08-tableros.ipynb)
#
# :::{admonition} Qué entrena este capítulo
# :class: tip
# - **Analista 2 (STI Data Analytics, Big Data and AI Specialist):** *Develop interactive dashboards and visualisations for communicating STI analytics findings to non-specialist audiences*; *Tableau, Power BI, D3.js or Plotly*.
# - **Ambas:** *«outstanding analytical, writing and data visualisation capabilities»*.
# :::
#
# **Qué vas a practicar.**
# 1. Diseñar un **modelo de datos en estrella** (dimensiones y hechos) que Tableau y Power BI consumen directamente.
# 2. Construir un **tablero HTML autocontenido** con Plotly: cifras clave, filtros y textos de lectura.
# 3. Escribir para no especialistas: titular con lo que se ve, nota de fuente y advertencias dentro de la figura.
#
# **El flujo del capítulo.** Los puntos recorren el camino de los datos; cada caja indica la sección (§) donde se trabaja.
#
# :::{iframe} https://mromerot.github.io/cienciometria/flujo-08-tableros.html
# :class: flujo flujo-390
# :title: Flujo de trabajo animado del capítulo 8
# :width: 100%
# :::
#
# :::{admonition} Reglas de diseño que se aplican aquí
# :class: note
# Un solo eje por gráfico; el color sigue al país y nunca cambia al filtrar; paleta validada para daltonismo; etiquetas directas o tabla junto a cada gráfico; la fuente viaja dentro de la figura; el título describe lo que se muestra, no una conclusión.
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
import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
from cienciometria import PAISES, PROCESADOS, SALIDAS, verificar
from cienciometria.graficos import COLOR_PAIS_NOMBRE, SECUENCIAL, nota

obras = pd.read_parquet(PROCESADOS / "obras.parquet")
obra_pais = pd.read_parquet(PROCESADOS / "obra_pais.parquet")
autorias = pd.read_parquet(PROCESADOS / "autorias.parquet")
enlaces = pd.read_parquet(PROCESADOS / "enlaces_politica.parquet")
temas = pd.read_parquet(PROCESADOS / "temas_nmf.parquet")
perfiles = pd.read_csv(SALIDAS / "perfiles_pais.csv", index_col=0)

# %% [markdown]
# ## 1. Modelo en estrella para Tableau y Power BI
#
# Las herramientas de inteligencia de negocios funcionan mejor con una **tabla de hechos** angosta y **dimensiones** que la describen. Se exportan en CSV; en Power BI se relacionan por `work_id` y `pais` (cardinalidad 1:*).

# %%
dim_pais = pd.DataFrame({"pais": list(PAISES), "nombre": list(PAISES.values())})
dim_obra = obras[["work_id", "titulo", "anio", "revista", "campo", "subcampo", "tipo_oa"]].merge(
    temas[["work_id", "tema"]], how="left")
hechos = obra_pais.merge(obras[["work_id", "citas", "fwci", "top10", "acceso_abierto"]])
hechos["citado_en_politica"] = hechos.work_id.isin(enlaces.citado)
paises_obra = autorias.dropna(subset=["pais"]).groupby("work_id").pais.nunique()
hechos["internacional"] = hechos.work_id.map(paises_obra).fillna(1) > 1
for nombre, df in [("dim_pais", dim_pais), ("dim_obra", dim_obra), ("hechos_obra_pais", hechos)]:
    df.to_csv(SALIDAS / f"bi_{nombre}.csv", index=False)
verificar(hechos.work_id.isin(dim_obra.work_id).all(), "integridad referencial hechos → dim_obra")
hechos.head()

# %% [markdown]
# Formato **largo** (país, año, indicador, valor) para gráficos rápidos en Tableau o Flourish:

# %%
anual = hechos.merge(dim_obra[["work_id", "anio"]]).groupby(["pais", "anio"]).agg(
    articulos=("work_id", "size"), fwci_mediano=("fwci", "median"),
    pct_internacional=("internacional", "mean"), pct_citado_politica=("citado_en_politica", "mean"))
anual[["pct_internacional", "pct_citado_politica"]] *= 100
largo = anual.round(2).reset_index().melt(["pais", "anio"], var_name="indicador", value_name="valor")
largo.to_csv(SALIDAS / "bi_indicadores_largo.csv", index=False)
largo.sample(5, random_state=1)

# %% [markdown]
# ## 2. Tablero HTML autocontenido
#
# Un archivo HTML que se abre sin servidor y se puede enviar por correo o publicar. Se compone de piezas: cifras clave, cuatro gráficos y una tabla. Cada gráfico se genera con Plotly y se inserta con `to_html`.

# %%
def tile(valor, etiqueta, detalle=""):
    return (f'<div class="tile"><div class="v">{valor}</div><div class="l">{etiqueta}</div>'
            f'<div class="d">{detalle}</div></div>')

NOMBRES_ISO = {"US": "Estados Unidos", "KE": "Kenia", "IT": "Italia", "FR": "Francia", "GB": "Reino Unido",
               "NL": "Países Bajos", "DE": "Alemania", "ES": "España", "AU": "Australia", "CA": "Canadá", **PAISES}
coma = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")
co = perfiles.loc["Colombia"]
tiles = "".join([
    tile(f"{int(co['artículos']):,}".replace(",", "."), "artículos 2015–2024", f"crecimiento anual {coma(co['TCAC_%'])} %"),
    tile(coma(co['FWCI_mediano'], 2), "impacto normalizado mediano", "1 = promedio mundial"),
    tile(f"{co['PP_top10_%']:.0f} %", "en el 10 % más citado", "ver nota de sesgo"),
    tile(f"{co['%_extrarregional']:.0f} %", "con socios fuera de ALC", "socio principal: " + NOMBRES_ISO.get(co["socios_principales"].split("; ")[0], co["socios_principales"].split("; ")[0])),
])

serie = hechos.merge(dim_obra[["work_id", "anio"]]).groupby(["pais", "anio"]).size().rename("artículos").reset_index()
serie["país"] = serie.pais.map(PAISES)
f1 = px.line(serie, x="anio", y="artículos", color="país", color_discrete_map=COLOR_PAIS_NOMBRE, markers=True,
             title="Artículos por año", labels={"anio": ""})
f1.update_traces(line_width=2, marker_size=7)
# Etiqueta directa al final de cada línea, separando las que quedarían encimadas
finales = serie[serie.anio == serie.anio.max()].sort_values("artículos")[["país", "artículos"]].values.tolist()
separacion = serie.artículos.max() * 0.06
ys = []
for _, y in finales:
    ys.append(max(y, ys[-1] + separacion) if ys else y)
for (p, _), y in zip(finales, ys):
    f1.add_annotation(x=serie.anio.max(), y=y, text=p, showarrow=False, xanchor="left", xshift=8,
                      font=dict(size=11, color="#444"))
f1.update_layout(showlegend=False, margin=dict(r=90))

resumen = hechos.groupby("pais").agg(articulos=("work_id", "size"), fwci=("fwci", "median"),
                                     intl=("internacional", "mean"), pol=("citado_en_politica", "mean")).reset_index()
resumen["país"] = resumen.pais.map(PAISES)
f2 = px.scatter(resumen, x="intl", y="fwci", size="articulos", color="país", color_discrete_map=COLOR_PAIS_NOMBRE,
                text="país", size_max=45, title="Colaboración internacional e impacto",
                labels={"intl": "Proporción de artículos con coautores de otro país", "fwci": "FWCI mediano"})
POS = {"Colombia": "bottom center", "México": "middle left", "Argentina": "bottom right", "Chile": "top center",
       "Perú": "middle right", "Brasil": "top center"}
for tr in f2.data:
    tr.textposition = POS.get(tr.name, "top center")
f2.update_traces(marker=dict(line=dict(width=2, color="#fff")))
f2.update_layout(showlegend=False)
f2.update_yaxes(range=[resumen.fwci.min() - 0.25, resumen.fwci.max() + 0.25])
f2.update_xaxes(range=[resumen.intl.min() - 0.08, resumen.intl.max() + 0.08])
f2.update_xaxes(tickformat=".0%")

f3 = go.Figure(go.Bar(x=resumen.sort_values("pol").pol * 100, y=resumen.sort_values("pol")["país"], orientation="h",
                      marker=dict(color=[COLOR_PAIS_NOMBRE[p] for p in resumen.sort_values("pol")["país"]]),
                      text=(resumen.sort_values("pol").pol * 100).round(1).astype(str) + " %", textposition="outside"))
f3.update_traces(text=[coma(v) + " %" for v in resumen.sort_values("pol").pol * 100], cliponaxis=False)
f3.update_layout(title="Artículos citados en informes u organismos de política", xaxis_title="% de artículos",
                 xaxis_range=[0, resumen.pol.max() * 100 * 1.18])

tm = temas.merge(obra_pais).groupby(["pais", "tema"]).size().unstack(fill_value=0)
tm = tm.div(tm.sum(axis=1), axis=0).mul(100).rename(index=PAISES)
etiquetas_temas = pd.read_csv(SALIDAS / "temas_nmf.csv", index_col=0)["términos principales"]
tm.columns = [f"T{t}: " + ", ".join(etiquetas_temas[t].split(", ")[:2]) for t in tm.columns]
f4 = px.imshow(tm.T, text_auto=".0f", aspect="auto", color_continuous_scale=SECUENCIAL,
               title="Peso de cada tema por país (%)", labels=dict(x="", y="Tema (cap. 4)", color="%"))
f4.update_xaxes(side="top")

FUENTE = "Fuente: OpenAlex (CC0); citas en política: FAO, Banco Mundial, IFPRI, OCDE."
figs = [nota(f, FUENTE) for f in (f1, f2, f3, f4)]
for f in figs:
    f.update_layout(height=440, margin=dict(b=115, t=60), autosize=True)
    f.layout.annotations[-1].update(yshift=-85)

tabla = perfiles[["artículos", "TCAC_%", "FWCI_mediano", "PP_top10_%", "%_acceso_abierto", "%_extrarregional"]].to_html(
    classes="tabla", border=0)

html = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ciencia para la seguridad alimentaria en América Latina</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
body{{font-family:Inter,Helvetica,Arial,sans-serif;color:#191919;max-width:1180px;margin:auto;padding:24px;background:#fafafa}}
h1{{font-size:26px;margin-bottom:4px}} .sub{{color:#666;margin-top:0}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:18px 0}}
.tile{{background:#fff;border:1px solid #e5e5e5;border-radius:10px;padding:16px}}
.tile .v{{font-size:30px;font-weight:600}} .tile .l{{font-size:14px}} .tile .d{{font-size:12px;color:#666;margin-top:4px}}
.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}} @media (max-width:900px){{.grid{{grid-template-columns:1fr}}}}
.card{{background:#fff;border:1px solid #e5e5e5;border-radius:10px;padding:8px;min-width:0;overflow:hidden}}
.lectura{{background:#fff;border-left:4px solid #257de0;padding:12px 16px;margin:16px 0;font-size:14px}}
.volver{{display:inline-block;margin-bottom:12px;padding:6px 14px;border:1px solid #257de0;border-radius:999px;color:#257de0;text-decoration:none;font-size:14px;background:#fff}} .volver:hover{{background:#257de0;color:#fff}}
.tabla{{border-collapse:collapse;width:100%;background:#fff;font-size:13px}} .tabla td,.tabla th{{padding:6px 10px;border-bottom:1px solid #eee;text-align:right}}
</style></head><body>
<a class="volver" href="https://mromerot.github.io/cienciometria/" target="_top">← Volver al libro</a>
<h1>Ciencia para la seguridad alimentaria en América Latina</h1>
<p class="sub">Colombia frente a cinco pares regionales · 2015–2024 · cifras de Colombia en las tarjetas</p>
<div class="tiles">{tiles}</div>
<div class="lectura"><b>Cómo leer este tablero.</b> El <i>impacto normalizado</i> compara las citas de cada artículo con las de
artículos del mismo campo y año en todo el mundo: 1 es el promedio. Los artículos de este tema se citan más que la media de su campo,
por eso todos los países superan el 10 % esperado en el grupo más citado: compare los países entre sí, no con el 10 %.</div>
<div class="grid">{''.join(f'<div class="card">{pio.to_html(f, full_html=False, include_plotlyjs=False, default_width="100%", config={"displaylogo": False, "responsive": True})}</div>' for f in figs)}</div>
<h3>Tabla de datos</h3>{tabla}
<p class="sub">Corpus: artículos 2015–2024 sobre seguridad alimentaria, sistemas alimentarios e innovación agrícola con al menos un autor de cada país (OpenAlex, CC0). Datos y código: libro «Infometría, cienciometría y bibliometría para CTI agroalimentaria».</p>
<script>window.addEventListener("load",()=>document.querySelectorAll(".plotly-graph-div").forEach(d=>Plotly.Plots.resize(d)));</script>
</body></html>"""
(SALIDAS / "tablero_cti.html").write_text(html, encoding="utf-8")
print("Tablero escrito en salidas/tablero_cti.html —", round(len(html) / 1024), "KB")

# %% [markdown]
# ## El tablero publicado
#
# Versión en línea: [mromerot.github.io/cienciometria/tablero](https://mromerot.github.io/cienciometria/tablero/).
#
# :::{iframe} https://mromerot.github.io/cienciometria/tablero/
# :width: 100%
# :height: 1450px
# Tablero «Ciencia para la seguridad alimentaria en América Latina» (HTML autocontenido generado por este cuaderno).
# :::

# %% [markdown]
# Las cuatro piezas del tablero, aquí en el cuaderno:

# %%
for f in figs:
    f.show()

# %% [markdown]
# ## 3. Escribir para quien decide
#
# Un hallazgo para no especialistas sigue la estructura **cifra → comparación → implicación → advertencia**:
#
# > Colombia publica menos que Brasil o México sobre seguridad alimentaria, pero sus artículos son de los más citados de la región (impacto 2,0 veces el promedio mundial de su campo). Dos de cada tres se escriben con socios fuera de América Latina, en especial con el CIAT y la Alianza Bioversity. **Implicación:** la capacidad nacional depende de esa alianza; fortalecer grupos propios reduce el riesgo. **Advertencia:** las cifras cubren artículos con resumen en inglés.
#
# ## Ejercicios
#
# 1. **Power BI o Tableau.** Carga los tres archivos `bi_*.csv`, crea las relaciones del modelo en estrella y reproduce el gráfico de colaboración e impacto con un segmentador por año.
# 2. **Filtro por país.** Agrega al tablero HTML un menú (`updatemenus` de Plotly) que cambie la serie de tiempo entre conteo completo y fraccionado.
# 3. **D3.js.** Reescribe el gráfico de barras con D3 leyendo `bi_indicadores_largo.csv`.
# 4. **Una página.** Redacta tres hallazgos con la estructura cifra → comparación → implicación → advertencia para un viceministro.
