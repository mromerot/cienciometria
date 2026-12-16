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
#
# :::{note} Teoría y contexto
# El diseño de tableros (público, preguntas, jerarquía visual, color y accesibilidad) se explica en el artículo [Diseño de tableros](https://mromerot.github.io/tableros/diseno-tableros/) del portal Sistema de conocimiento.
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
import json  # módulo para leer y escribir datos en formato JSON
import numpy as np  # librería de cálculo numérico; se usa con el alias np
import pandas as pd  # librería de tablas de datos (DataFrames); se usa con el alias pd
import plotly.express as px  # librería de gráficos interactivos, interfaz rápida (alias px)
import plotly.graph_objects as go  # misma librería de gráficos, interfaz de bajo nivel para construir figuras a mano (alias go)
import plotly.io as pio  # utilidades de entrada/salida de Plotly, aquí para convertir cada figura a HTML (alias pio)
from cienciometria import PAISES, PROCESADOS, SALIDAS, verificar  # paquete propio del libro: países del estudio, ruta de datos procesados, ruta de salidas y función de controles de calidad
from cienciometria.graficos import COLOR_PAIS_NOMBRE, SECUENCIAL, nota  # paquete propio: paleta de color fija por país, escala de color secuencial y función que agrega la nota de fuente a una figura

obras = pd.read_parquet(PROCESADOS / "obras.parquet")  # carga la tabla de obras, generada en el capítulo 1
obra_pais = pd.read_parquet(PROCESADOS / "obra_pais.parquet")  # carga la tabla obra-país, generada en el capítulo 1
autorias = pd.read_parquet(PROCESADOS / "autorias.parquet")  # carga la tabla de autorías, generada en el capítulo 1
enlaces = pd.read_parquet(PROCESADOS / "enlaces_politica.parquet")  # carga los enlaces de política (obra citada en informes/organismos), generados en el capítulo 5
temas = pd.read_parquet(PROCESADOS / "temas_nmf.parquet")  # carga el tema asignado a cada obra, generado en el capítulo 4
perfiles = pd.read_csv(SALIDAS / "perfiles_pais.csv", index_col=0)  # carga la tabla de indicadores por país, generada en el capítulo 2, con el nombre del país como índice

# %% [markdown]
# ## 1. Modelo en estrella para Tableau y Power BI
#
# Las herramientas de inteligencia de negocios funcionan mejor con una **tabla de hechos** angosta y **dimensiones** que la describen. Se exportan en CSV; en Power BI se relacionan por `work_id` y `pais` (cardinalidad 1:*).
#
# Esta sección parte de tablas que ya existen: `obras`, `obra_pais` y `autorias` del capítulo 1, los enlaces de política del capítulo 5 y los temas del capítulo 4, todas cargadas arriba desde `datos/procesados/`. Aquí se construyen y se guardan por primera vez en este capítulo tres archivos CSV en `salidas/` (`bi_dim_pais.csv`, `bi_dim_obra.csv`, `bi_hechos_obra_pais.csv`) para Tableau y Power BI; el tablero HTML final (`salidas/tablero_cti.html`) se construye más adelante, en la sección 2.

# %%
dim_pais = pd.DataFrame({"pais": list(PAISES), "nombre": list(PAISES.values())})  # dimensión país: código ISO y nombre completo de cada país del estudio
dim_obra = obras[["work_id", "titulo", "anio", "revista", "campo", "subcampo", "tipo_oa"]].merge(
    temas[["work_id", "tema"]], how="left")  # dimensión obra: atributos descriptivos de cada artículo, con su tema principal (cap. 4) pegado por la izquierda (conserva las obras sin tema asignado)
hechos = obra_pais.merge(obras[["work_id", "citas", "fwci", "top10", "acceso_abierto"]])  # tabla de hechos: una fila por obra-país, con las métricas que luego se agregan (citas, impacto normalizado, si está en el top 10 %, acceso abierto)
hechos["citado_en_politica"] = hechos.work_id.isin(enlaces.citado)  # True/False: si la obra aparece citada en los enlaces de política del capítulo 5
paises_obra = autorias.dropna(subset=["pais"]).groupby("work_id").pais.nunique()  # cuenta cuántos países distintos de autoría tiene cada obra (solo autorías con país conocido)
hechos["internacional"] = hechos.work_id.map(paises_obra).fillna(1) > 1  # marca la obra como internacional si tiene autores de más de un país; si no se encontró ninguna autoría con país, asume 1 (no internacional)
for nombre, df in [("dim_pais", dim_pais), ("dim_obra", dim_obra), ("hechos_obra_pais", hechos)]:  # recorre las tres tablas del modelo en estrella
    df.to_csv(SALIDAS / f"bi_{nombre}.csv", index=False)  # guarda cada una como CSV en salidas/, con el prefijo bi_, para Tableau o Power BI
verificar(hechos.work_id.isin(dim_obra.work_id).all(), "integridad referencial hechos → dim_obra")  # falla si algún work_id de la tabla de hechos no existe en la dimensión obra
hechos.head()  # muestra las primeras filas de la tabla de hechos

# %% [markdown]
# Formato **largo** (país, año, indicador, valor) para gráficos rápidos en Tableau o Flourish: agrega por país-año las tablas `hechos` y `dim_obra` que se acaban de construir arriba, y guarda el resultado en un cuarto CSV nuevo, `bi_indicadores_largo.csv`.

# %%
anual = hechos.merge(dim_obra[["work_id", "anio"]]).groupby(["pais", "anio"]).agg(
    articulos=("work_id", "size"), fwci_mediano=("fwci", "median"),
    pct_internacional=("internacional", "mean"), pct_citado_politica=("citado_en_politica", "mean"))  # agrupa por país y año: cuenta artículos y calcula el FWCI mediano, el % internacional y el % citado en política
anual[["pct_internacional", "pct_citado_politica"]] *= 100  # convierte esas dos proporciones (0 a 1) a porcentaje (0 a 100)
largo = anual.round(2).reset_index().melt(["pais", "anio"], var_name="indicador", value_name="valor")  # redondea y pasa la tabla a formato largo: una fila por país-año-indicador
largo.to_csv(SALIDAS / "bi_indicadores_largo.csv", index=False)  # guarda el formato largo en salidas/, para gráficos rápidos en Tableau o Flourish
largo.sample(5, random_state=1)  # muestra 5 filas al azar (semilla fija para que el resultado sea reproducible)

# %% [markdown]
# ## 2. Tablero HTML autocontenido
#
# Un archivo HTML que se abre sin servidor y se puede enviar por correo o publicar. Se compone de piezas: cifras clave, cuatro gráficos y una tabla. Cada gráfico se genera con Plotly y se inserta con `to_html`.
#
# Esta sección reutiliza `hechos` y `dim_obra` (ya en memoria, construidas en la sección 1) junto con `perfiles` (cap. 2) y `temas` (cap. 4); no vuelve a tocar los CSV de la sección 1. Es aquí, por primera y única vez en el capítulo, donde se escribe el tablero final en disco, `salidas/tablero_cti.html` (según el flujo del proyecto, el workflow de publicación lo copia luego a `/tablero/`).

# %%
def tile(valor, etiqueta, detalle=""):  # construye el HTML de una tarjeta (tile) con un valor grande, una etiqueta y un detalle opcional
    return (f'<div class="tile"><div class="v">{valor}</div><div class="l">{etiqueta}</div>'
            f'<div class="d">{detalle}</div></div>')

NOMBRES_ISO = {"US": "Estados Unidos", "KE": "Kenia", "IT": "Italia", "FR": "Francia", "GB": "Reino Unido",
               "NL": "Países Bajos", "DE": "Alemania", "ES": "España", "AU": "Australia", "CA": "Canadá", **PAISES}  # nombres en español de socios frecuentes fuera del estudio, más los seis países del estudio (PAISES)
coma = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")  # función pequeña: formatea un número con coma decimal (estilo español) en vez de punto
co = perfiles.loc["Colombia"]  # fila de indicadores de Colombia dentro de la tabla de perfiles por país (cap. 2)
tiles = "".join([  # construye las cuatro tarjetas de cifras clave de Colombia y las junta en un solo bloque HTML
    tile(f"{int(co['artículos']):,}".replace(",", "."), "artículos 2015–2024", f"crecimiento anual {coma(co['TCAC_%'])} %"),  # tarjeta 1: total de artículos, con separador de miles, y la tasa de crecimiento anual
    tile(coma(co['FWCI_mediano'], 2), "impacto normalizado mediano", "1 = promedio mundial"),  # tarjeta 2: impacto normalizado (FWCI) mediano
    tile(f"{co['PP_top10_%']:.0f} %", "en el 10 % más citado", "ver nota de sesgo"),  # tarjeta 3: % de artículos en el 10 % más citado del mundo
    tile(f"{co['%_extrarregional']:.0f} %", "con socios fuera de ALC", "socio principal: " + NOMBRES_ISO.get(co["socios_principales"].split("; ")[0], co["socios_principales"].split("; ")[0])),  # tarjeta 4: % con coautores fuera de América Latina y el Caribe, y su socio principal
])

serie = hechos.merge(dim_obra[["work_id", "anio"]]).groupby(["pais", "anio"]).size().rename("artículos").reset_index()  # cuenta artículos por país y año, a partir de las tablas hechos y dim_obra de la sección 1
serie["país"] = serie.pais.map(PAISES)  # agrega el nombre completo del país, para la leyenda y las etiquetas
f1 = px.line(serie, x="anio", y="artículos", color="país", color_discrete_map=COLOR_PAIS_NOMBRE, markers=True,
             title="Artículos por año", labels={"anio": ""})  # gráfico de líneas: una línea por país, con marcadores y la paleta de color fija del libro
f1.update_traces(line_width=2, marker_size=7)  # engrosa las líneas y agranda los marcadores
# Etiqueta directa al final de cada línea, separando las que quedarían encimadas
finales = serie[serie.anio == serie.anio.max()].sort_values("artículos")[["país", "artículos"]].values.tolist()  # país y valor del último año, ordenados de menor a mayor
separacion = serie.artículos.max() * 0.06  # distancia mínima entre dos etiquetas para que no se superpongan (6 % del valor máximo)
ys = []  # lista donde se construye la posición vertical final de cada etiqueta
for _, y in finales:  # recorre los valores del último año, ya ordenados de menor a mayor
    ys.append(max(y, ys[-1] + separacion) if ys else y)  # ubica la etiqueta en su valor real, o más arriba si quedaría encima de la anterior
for (p, _), y in zip(finales, ys):  # recorre cada país junto con su posición vertical ya separada
    f1.add_annotation(x=serie.anio.max(), y=y, text=p, showarrow=False, xanchor="left", xshift=8,
                      font=dict(size=11, color="#444"))  # agrega el nombre del país como texto fijo al final de su línea, sin flecha
f1.update_layout(showlegend=False, margin=dict(r=90))  # quita la leyenda (ya está la etiqueta directa) y deja espacio a la derecha para los nombres

resumen = hechos.groupby("pais").agg(articulos=("work_id", "size"), fwci=("fwci", "median"),
                                     intl=("internacional", "mean"), pol=("citado_en_politica", "mean")).reset_index()  # resumen por país: total de artículos, FWCI mediano, % internacional y % citado en política
resumen["país"] = resumen.pais.map(PAISES)  # agrega el nombre completo del país
f2 = px.scatter(resumen, x="intl", y="fwci", size="articulos", color="país", color_discrete_map=COLOR_PAIS_NOMBRE,
                text="país", size_max=45, title="Colaboración internacional e impacto",
                labels={"intl": "Proporción de artículos con coautores de otro país", "fwci": "FWCI mediano"})  # dispersión: eje x = % de colaboración internacional, eje y = FWCI, tamaño = número de artículos
POS = {"Colombia": "bottom center", "México": "middle left", "Argentina": "bottom right", "Chile": "top center",
       "Perú": "middle right", "Brasil": "top center"}  # posición manual de la etiqueta de cada país, para que no quede sobre su burbuja
for tr in f2.data:  # recorre cada serie (burbuja) del gráfico
    tr.textposition = POS.get(tr.name, "top center")  # le asigna su posición manual, o "arriba centrado" si no está en el diccionario
f2.update_traces(marker=dict(line=dict(width=2, color="#fff")))  # agrega un borde blanco a cada burbuja para separarla del fondo
f2.update_layout(showlegend=False)  # quita la leyenda (ya está el nombre junto a cada burbuja)
f2.update_yaxes(range=[resumen.fwci.min() - 0.25, resumen.fwci.max() + 0.25])  # fija el rango del eje y con un margen de 0,25 por debajo y por encima
f2.update_xaxes(range=[resumen.intl.min() - 0.08, resumen.intl.max() + 0.08])  # fija el rango del eje x con un margen de 8 puntos porcentuales a cada lado
f2.update_xaxes(tickformat=".0%")  # muestra el eje x como porcentaje sin decimales

f3 = go.Figure(go.Bar(x=resumen.sort_values("pol").pol * 100, y=resumen.sort_values("pol")["país"], orientation="h",
                      marker=dict(color=[COLOR_PAIS_NOMBRE[p] for p in resumen.sort_values("pol")["país"]]),
                      text=(resumen.sort_values("pol").pol * 100).round(1).astype(str) + " %", textposition="outside"))  # barras horizontales: % de artículos citados en política, ordenadas de menor a mayor, con el color fijo de cada país
f3.update_traces(text=[coma(v) + " %" for v in resumen.sort_values("pol").pol * 100], cliponaxis=False)  # reemplaza las etiquetas por el formato con coma decimal y evita que se corten las que quedan fuera del área del gráfico
f3.update_layout(title="Artículos citados en informes u organismos de política", xaxis_title="% de artículos",
                 xaxis_range=[0, resumen.pol.max() * 100 * 1.18])  # título, nombre del eje x y un 18 % de margen extra para que no se corten las etiquetas

tm = temas.merge(obra_pais).groupby(["pais", "tema"]).size().unstack(fill_value=0)  # cuenta obras por país y tema (cap. 4), en tabla ancha (países x temas)
tm = tm.div(tm.sum(axis=1), axis=0).mul(100).rename(index=PAISES)  # convierte los conteos en % por fila (cada país suma 100 %) y pone el nombre completo del país
etiquetas_temas = pd.read_csv(SALIDAS / "temas_nmf.csv", index_col=0)["términos principales"]  # términos principales de cada tema, por número de tema (generados en el cap. 4)
tm.columns = [f"T{t}: " + ", ".join(etiquetas_temas[t].split(", ")[:2]) for t in tm.columns]  # reemplaza el número de cada tema por una etiqueta corta con sus dos primeros términos
f4 = px.imshow(tm.T, text_auto=".0f", aspect="auto", color_continuous_scale=SECUENCIAL,
               title="Peso de cada tema por país (%)", labels=dict(x="", y="Tema (cap. 4)", color="%"))  # mapa de calor: filas = tema, columnas = país, color = % de peso del tema en ese país
f4.update_xaxes(side="top")  # mueve las etiquetas de los países a la parte superior del mapa de calor

FUENTE = "Fuente: OpenAlex (CC0); citas en política: FAO, Banco Mundial, IFPRI, OCDE."  # texto de la nota de fuente que va dentro de cada figura
figs = [nota(f, FUENTE) for f in (f1, f2, f3, f4)]  # agrega esa nota de fuente a cada una de las cuatro figuras (función propia del paquete)
for f in figs:  # recorre las cuatro figuras ya con su nota de fuente
    f.update_layout(height=440, margin=dict(b=115, t=60), autosize=True)  # fija una altura común y deja espacio abajo para la nota y arriba para el título
    f.layout.annotations[-1].update(yshift=-85)  # baja la nota de fuente (la última anotación agregada) para que no se encime con la figura

tabla = perfiles[["artículos", "TCAC_%", "FWCI_mediano", "PP_top10_%", "%_acceso_abierto", "%_extrarregional"]].to_html(
    classes="tabla", border=0)  # convierte las columnas clave de perfiles (cap. 2) en una tabla HTML, con clase CSS "tabla" y sin borde

# Construye el documento HTML completo del tablero: estilos CSS, tarjetas de cifras, las cuatro figuras en una grilla y la tabla de datos, todo en un solo archivo autocontenido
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
(SALIDAS / "tablero_cti.html").write_text(html, encoding="utf-8")  # guarda el HTML armado en salidas/tablero_cti.html: el tablero final, el único archivo HTML que produce este capítulo
print("Tablero escrito en salidas/tablero_cti.html —", round(len(html) / 1024), "KB")  # imprime la ruta y el tamaño en KB del archivo generado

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
for f in figs:  # recorre las cuatro figuras ya armadas arriba (con nota de fuente)
    f.show()  # las muestra aquí en el cuaderno, además de quedar insertadas en el tablero HTML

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

# %% [markdown]
# ## Lecturas y recursos
#
# - En el portal: [Diseño de tableros](https://mromerot.github.io/tableros/diseno-tableros/), con una guía rápida y un objeto virtual de aprendizaje.
# - Hicks y colaboradores [@hicks2015]: los principios de Leiden también se aplican a lo que muestra un tablero.
#
# ## Conclusiones
#
# 1. **Primero el modelo de datos.** Una tabla de hechos y sus dimensiones (modelo en estrella) con integridad referencial verificada sirve igual para Power BI, Tableau o un tablero propio.
# 2. **Un tablero sin servidor.** El tablero HTML autocontenido pesa 45 KB, se abre en cualquier navegador y está publicado con el libro.
# 3. **Escribir para quien decide.** Cada gráfico responde una pregunta y lleva una frase que dice qué significa, sin jerga.
