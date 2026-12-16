# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Indicadores de CTI"
# short_title: "Indicadores de CTI"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/modulos/06-indicadores-cti.ipynb)
#
# Los módulos anteriores miden la ciencia desde sus publicaciones. Pero un sistema de ciencia, tecnología e innovación (CTI) es más que artículos: incluye el dinero que se invierte en investigación, las personas que la hacen, las patentes y los productos que salen de ella y las empresas que la convierten en innovación. Este artículo responde una pregunta práctica: **¿qué indicadores se usan en el mundo para medir la ciencia, cuáles para la tecnología y cuáles para la innovación?** Para responderla revisa los manuales que los definen, las bases de datos que los publican y los principales rankings internacionales. Después los calcula para Colombia y los otros cinco países del libro con datos abiertos.
#
# **Objetivos de aprendizaje.** Al terminar podrás:
# 1. Ubicar un indicador en el modelo de insumos, procesos, productos y resultados, y en el manual que lo define.
# 2. Distinguir los indicadores de ciencia, de tecnología y de innovación, y reconocer los que están en la frontera.
# 3. Saber qué mide cada ranking internacional, con qué fuentes y con qué límites.
# 4. Descargar indicadores de la RICYT, la OCDE, el Banco Mundial y el Índice Mundial de Innovación, y comparar fuentes.
# 5. Leer un perfil de país con las cifras y sus vacíos.

# %% tags=["colab"]
# Para ejecutar en Google Colab: clona el libro con sus datos e instala las dependencias.
# Fuera de Colab esta celda no hace nada.
import os, subprocess, sys
if "google.colab" in sys.modules:
    if not os.path.isdir("/content/cienciometria"):
        subprocess.run(["git", "clone", "-q", "--depth", "1",
                        "https://github.com/mromerot/cienciometria", "/content/cienciometria"], check=True)
    sys.path.insert(0, "/content/cienciometria/src")
    os.chdir("/content/cienciometria/modulos")
    from cienciometria.colab import preparar
    preparar()

# %%
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from IPython.display import Markdown, display

from cienciometria import PAISES, SALIDAS, verificar
from cienciometria import abiertas as ab
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota

SAL = SALIDAS / "modulos"; SAL.mkdir(parents=True, exist_ok=True)
ISO2 = list(PAISES)                                    # CO, BR, MX, AR, CL, PE
ISO3 = {"CO": "COL", "BR": "BRA", "MX": "MEX", "AR": "ARG", "CL": "CHL", "PE": "PER"}
NOMBRE3 = {v: PAISES[k] for k, v in ISO3.items()}

# %% [markdown]
# ## A. Qué es un indicador de CTI
#
# Un indicador de CTI es una estadística que resume un aspecto de la producción, la difusión o el uso del conocimiento y que permite comparar en el tiempo o entre países. No es la cosa medida: el gasto en investigación y desarrollo (I+D) no es la investigación, y una patente no es una invención usada. Por eso cada indicador viene con una definición normalizada, que fija qué se cuenta y cómo, para que Colombia y Corea midan lo mismo.
#
# ### A.1 Insumos, procesos, productos y resultados
#
# La forma más usada de ordenar los indicadores es la cadena de la función de producción del conocimiento:
#
# ```{mermaid}
# flowchart LR
#   I["Insumos<br/>gasto en I+D, investigadores,<br/>doctorados, infraestructura"] --> P["Procesos<br/>colaboración, vínculos<br/>universidad–empresa"]
#   P --> O["Productos<br/>publicaciones, patentes,<br/>diseños, software"]
#   O --> R["Resultados e impactos<br/>innovaciones, exportaciones,<br/>productividad, políticas"]
# ```
#
# La cadena tiene dos lecciones. La primera es que los insumos se miden mejor que los resultados: contar dinero e investigadores es más fácil que atribuir una mejora de productividad a una investigación. La segunda es que **ciencia, tecnología e innovación ocupan tramos distintos de la cadena**. La ciencia se mide sobre todo con insumos y productos de conocimiento (gasto, investigadores, publicaciones, citas). La tecnología se mide con productos codificados y protegidos (patentes, modelos de utilidad, diseños) y con su comercio. La innovación se mide en las empresas y en el mercado (empresas que innovan, gasto empresarial, marcas, capital de riesgo, exportaciones de alta tecnología).
#
# ### A.2 La familia de manuales
#
# Las definiciones salen de una familia de manuales que coordinan la OCDE y, para la región, la Red Iberoamericana de Indicadores de Ciencia y Tecnología (RICYT):
#
# | Manual | Qué normaliza | Edición vigente |
# |---|---|---|
# | Manual de Frascati [@oecd2015frascati] | Gasto y personal en I+D: qué es I+D, sectores que la ejecutan y la financian | 2015 (OCDE) |
# | Manual de Oslo [@oecd2018oslo] | Innovación en las empresas: tipos de innovación y encuestas de innovación | 2018, 4.ª edición (OCDE y Eurostat) |
# | Manual de estadísticas de patentes [@oecd2009patentes] | Conteo de patentes por inventor, solicitante, familia y oficina | 2009 (OCDE) |
# | Manual de Canberra | Recursos humanos en ciencia y tecnología | 1995 (OCDE) |
# | Manual de Bogotá [@ricyt2001bogota] | Encuestas de innovación adaptadas a América Latina, donde la innovación es sobre todo adquisición de tecnología | 2001 (RICYT) |
#
# El Manual de Bogotá muestra que la normalización no es neutral. En América Latina buena parte de la innovación consiste en comprar maquinaria, licenciar tecnología o capacitar personal, y no en hacer I+D. Un indicador pensado para Finlandia, como la proporción de empresas que hacen I+D, subestima la innovación en Colombia.
#
# ### A.3 Dónde están los datos
#
# La página de la OCDE sobre [indicadores de ciencia, tecnología e innovación](https://www.oecd.org/en/topics/science-technology-and-innovation-indicators.html) es la puerta de entrada a sus bases de datos. Las dos principales son:
#
# - **Main Science and Technology Indicators (MSTI).** Es la base central de I+D de la OCDE: recursos financieros y humanos según el Manual de Frascati, más patentes y comercio de industrias intensivas en I+D. Se publica dos veces al año (marzo y septiembre) y cubre a los países miembros y a algunas economías no miembro, entre ellas Argentina, Colombia, Chile y México. Brasil y Perú no están.
# - **[STI Scoreboard](https://www.oecd.org/en/data/datasets/science-technology-and-innovation-scoreboard.html).** Es la plataforma para explorar más de mil indicadores de I+D, ciencia, innovación empresarial, patentes, educación y economía, con más de 60 sobre mujeres y género.
#
# Las dos se consultan en el [OECD Data Explorer](https://data-explorer.oecd.org/), que tiene una API abierta (SDMX). Para América Latina, la fuente de referencia es la [RICYT](https://www.ricyt.org/), que publica unas 135 series de 28 países y el informe anual *El estado de la ciencia* [@ricyt2025estado]. El Instituto de Estadística de la UNESCO (UIS) reúne el gasto y el personal en I+D de casi todos los países y alimenta el indicador 9.5 de los Objetivos de Desarrollo Sostenible. El Banco Mundial redistribuye esos datos en sus *World Development Indicators*.

# %% [markdown]
# ## B. Los indicadores de ciencia, de tecnología y de innovación
#
# ### B.1 Indicadores de ciencia
#
# Miden la capacidad de producir conocimiento nuevo y lo que esa capacidad produce. Son los más normalizados y los que más se usan para comparar países.
#
# | Indicador | Tipo | Qué mide | Fuente habitual |
# |---|---|---|---|
# | Gasto bruto en I+D (GERD) como % del PIB | Insumo | Esfuerzo del país en investigación | OCDE MSTI, UIS, RICYT |
# | GERD por sector de financiamiento y de ejecución | Insumo | Quién paga y quién hace la I+D (gobierno, empresas, universidades) | OCDE MSTI, RICYT |
# | Asignaciones presupuestarias públicas a I+D (GBARD) | Insumo | Prioridades del gobierno por objetivo socioeconómico | OCDE MSTI, RICYT |
# | Investigadores en equivalencia a jornada completa (EJC) por mil empleados o por millón de habitantes | Insumo | Capital humano dedicado a investigar | OCDE MSTI, UIS, RICYT |
# | Graduados de doctorado | Insumo | Formación de nuevos investigadores | UIS, RICYT |
# | Publicaciones en bases internacionales | Producto | Volumen de la producción científica | Scopus, Web of Science, OpenAlex, RICYT |
# | Impacto normalizado (MNCS, PP top 10 %) | Producto | Influencia de esa producción, comparada por campo y año | CWTS, SciVal, InCites, OpenAlex ([Módulo 3](03-indicadores.ipynb)) |
# | Coautoría internacional | Proceso | Inserción en redes globales | Bases bibliográficas ([Módulo 4](04-redes.ipynb)) |
# | Índice *h* de documentos citables | Producto | Producción muy citada acumulada del país | SCImago, Índice Mundial de Innovación |
#
# Los gráficos siguientes son de [Our World in Data](https://ourworldindata.org) con datos de la UNESCO vía el Banco Mundial. Se pueden explorar: cambia países, años o pasa a la vista de mapa.
#
# :::{iframe} https://ourworldindata.org/grapher/research-spending-gdp?tab=chart&country=COL~BRA~MEX~CHL~ARG~PER
# :class: owid
# :title: Gasto en I+D como porcentaje del PIB, seis países (Our World in Data)
# :width: 100%
# :::
#
# :::{iframe} https://ourworldindata.org/grapher/researchers-in-rd-per-million-people?tab=chart&country=COL~BRA~MEX~CHL~ARG~PER
# :class: owid
# :title: Investigadores en I+D por millón de habitantes, seis países (Our World in Data)
# :width: 100%
# :::
#
# :::{iframe} https://ourworldindata.org/grapher/scientific-and-technical-journal-articles?tab=chart&country=COL~BRA~MEX~CHL~ARG~PER
# :class: owid
# :title: Artículos en revistas científicas y técnicas por año, seis países (Our World in Data)
# :width: 100%
# :::
#
# ### B.2 Indicadores de tecnología
#
# Miden el conocimiento que se convierte en soluciones aplicables, se protege y se comercia. La patente es el indicador central porque es el único producto tecnológico con un registro público, detallado y comparable desde hace más de un siglo. Su límite es que muchas invenciones no se patentan y muchas patentes nunca se usan.
#
# | Indicador | Tipo | Qué mide | Fuente habitual |
# |---|---|---|---|
# | Solicitudes de patentes de residentes y de no residentes | Producto | Invención local frente a protección de tecnología extranjera en el mercado nacional | OMPI, oficinas nacionales, RICYT |
# | Tasa de dependencia (no residentes / residentes) | Producto | Cuánto depende el país de tecnología creada afuera | RICYT |
# | Coeficiente de invención (solicitudes de residentes por 100.000 habitantes) | Producto | Intensidad inventiva de la población | RICYT |
# | Solicitudes PCT y familias triádicas (EE. UU., Europa y Japón) | Producto | Invenciones con valor esperado en mercados internacionales | OMPI, OCDE MSTI |
# | Modelos de utilidad y diseños industriales | Producto | Invención incremental y diseño | OMPI |
# | Balanza de pagos tecnológica (cobros y pagos por uso de propiedad intelectual) | Resultado | Venta y compra de tecnología entre países | Banco Mundial, FMI |
# | Exportaciones de alta tecnología | Resultado | Peso de los bienes intensivos en I+D en las exportaciones | Banco Mundial, OCDE, ONU Comtrade |
# | Acceso y uso de tecnologías de la información y las comunicaciones (TIC) | Insumo | Infraestructura digital | UIT |
# | Actividad en software abierto (*commits* y desarrolladores en GitHub) | Producto | Creación y colaboración en código; no distingue la innovación de la práctica rutinaria | OMPI (GII), GitHub Innovation Graph |
#
# :::{iframe} https://ourworldindata.org/grapher/patent-applications-per-million?tab=chart&country=COL~BRA~MEX~CHL~ARG~PER
# :class: owid
# :title: Solicitudes de patentes por millón de habitantes, seis países (Our World in Data)
# :width: 100%
# :::
#
# ### B.3 Indicadores de innovación
#
# Según el Manual de Oslo, una innovación es un producto o proceso nuevo o mejorado que se ha introducido en el mercado o se usa en la empresa. Por eso estos indicadores se miden sobre todo en las empresas, con encuestas, o en el mercado.
#
# | Indicador | Tipo | Qué mide | Fuente habitual |
# |---|---|---|---|
# | Proporción de empresas innovadoras (en producto o en proceso de negocio) | Resultado | Difusión de la innovación en el tejido empresarial | Encuestas de innovación (en Colombia, la EDIT del DANE), RICYT, Eurostat |
# | Gasto en actividades de innovación por tipo (I+D, maquinaria, licencias, capacitación) | Insumo | Cómo innovan las empresas | Encuestas de innovación, RICYT |
# | Gasto en I+D ejecutado y financiado por empresas (BERD) | Insumo | Compromiso del sector productivo con la I+D | OCDE MSTI, RICYT |
# | Cooperación de las empresas con universidades y centros | Proceso | Vínculos del sistema | Encuestas de innovación |
# | Copublicaciones universidad–empresa | Proceso | Colaboración científica con la industria | CWTS, Índice Mundial de Innovación |
# | Marcas registradas por origen | Producto | Nuevos productos y servicios en el mercado | OMPI |
# | Capital de riesgo y empresas emergentes de alto valor (unicornios) | Insumo y resultado | Financiamiento de la innovación de alto riesgo | Índice Mundial de Innovación |
# | Empleo intensivo en conocimiento y productividad laboral | Resultado | Efecto de la innovación en la economía | OIT, Banco Mundial |
#
# ### B.4 Las fronteras son borrosas
#
# Muchos indicadores no caben en una sola casilla. El gasto empresarial en I+D es a la vez de ciencia (es I+D según Frascati) y de innovación (lo hacen las empresas para competir). Las patentes son de tecnología, pero los rankings de innovación las usan como su producto principal. Las exportaciones de alta tecnología miden la estructura productiva tanto como la innovación. Por eso los rankings de «innovación» son, en la práctica, índices compuestos de CTI con indicadores de contexto: instituciones, educación, infraestructura y mercado.

# %% [markdown]
# ## C. Los principales rankings e índices internacionales
#
# | Ranking o base | Responsable | Unidad | Qué mide y cómo | Acceso |
# |---|---|---|---|---|
# | [Índice Mundial de Innovación (GII)](https://www.wipo.int/gii-ranking/en/rank) [@wipo2026gii] | OMPI | 139 economías | Índice compuesto de 79 indicadores en 7 pilares: 5 de insumos (instituciones, capital humano e investigación, infraestructura, sofisticación del mercado y de las empresas) y 2 de productos (conocimiento y tecnología, productos creativos). Auditado por el Centro Común de Investigación de la Comisión Europea | Base completa en Excel, CC BY 4.0 |
# | [European Innovation Scoreboard (EIS)](https://research-and-innovation.ec.europa.eu/statistics/performance-indicators/european-innovation-scoreboard_en) [@ec2025eis] | Comisión Europea | Países de la UE, vecinos y competidores globales | Índice sintético con 32 indicadores en 4 pilares: condiciones marco, inversiones, actividades de innovación e impactos | Informe y base de datos |
# | OCDE: MSTI y STI Scoreboard | OCDE | Miembros y algunos no miembros | Series de I+D, personal, patentes y comercio; no forma un índice | API SDMX abierta |
# | [RICYT](https://www.ricyt.org/) | Red de la OEI y la UNESCO | 28 países de las Américas e Iberoamérica | Unas 135 series de insumos, publicaciones, patentes, innovación y percepción pública; sin índice | Sitio con API pública |
# | [UIS de la UNESCO](https://uis.unesco.org/) | UNESCO | Casi todos los países | Gasto y personal en I+D (ODS 9.5) | Descarga masiva |
# | [Science and Engineering Indicators](https://ncses.nsf.gov/indicators) | Fundación Nacional de Ciencias de EE. UU. | Países | Informe bienal con comparaciones internacionales de I+D, publicaciones, patentes y comercio | Informes y tablas |
# | [Nature Index](https://www.nature.com/nature-index/research-leaders) | Springer Nature | Países e instituciones | Artículos en 145 revistas de ciencias naturales y de la salud elegidas por un panel; conteo fraccionado (*Share*) | Tablas en línea |
# | SCImago Journal & Country Rank | SCImago | Países y revistas | Publicaciones, citas e índice *h* desde Scopus | Tablas en línea |
# | [Leiden Ranking Open Edition](https://open.leidenranking.com/) | CWTS | 2.831 universidades (2025) | Impacto, colaboración y acceso abierto con datos de OpenAlex; sin puntaje global | Datos abiertos |
# | Rankings universitarios (QS, THE, ARWU) | Empresas y universidades | Universidades | Mezclan encuestas de reputación con publicaciones y citas, con pesos fijos | Tablas en línea |
#
# Tres cosas distinguen a un ranking de una base de indicadores:
#
# 1. **Agrega.** Un índice compuesto normaliza cada indicador (en el GII, a una escala de 0 a 100), lo pondera y lo promedia. El orden final depende de esas decisiones, no solo de los datos.
# 2. **Rellena vacíos o los tolera.** Muchos países no tienen datos recientes de I+D. El GII usa el último dato disponible y marca los antiguos; una economía con muchos vacíos puede subir o bajar por lo que falta.
# 3. **Mezcla CTI con contexto.** Una parte grande del GII mide instituciones, crédito, logística o energía. Un país puede mejorar su posición sin cambiar nada en su ciencia.
#
# El Manifiesto de Leiden [@hicks2015] se escribió para la evaluación de la investigación, pero sus principios valen aquí: los indicadores apoyan el juicio experto, no lo reemplazan, y hay que medir según la misión de quien se evalúa.

# %% [markdown]
# ## D. Laboratorio: los indicadores de los seis países
#
# El laboratorio descarga los indicadores de cinco fuentes abiertas con el módulo `cienciometria.abiertas`. Cada respuesta se guarda en `datos/crudos/abiertas/` antes de usarla, así que el cuaderno corre sin conexión con la caché del repositorio.
#
# | Fuente | Función | Qué trae |
# |---|---|---|
# | RICYT | `ab.ricyt(indicador, países)` | Series comparativas de los seis países |
# | OCDE, MSTI | `ab.ocde_msti(medidas)` | I+D, investigadores y patentes triádicas; sin Brasil ni Perú |
# | Banco Mundial | `ab.banco_mundial(indicador, países)` | Datos de la UNESCO y la OMPI redistribuidos |
# | OMPI, GII 2026 | `ab.gii()` | Los 79 indicadores del Índice Mundial de Innovación |
# | GitHub Innovation Graph | `ab.github_innovation_graph(tabla)` | Desarrolladores, *pushes* y repositorios por economía y trimestre (CC0) |
#
# ### D.1 Ciencia: un mismo indicador, tres fuentes
#
# El gasto en I+D como porcentaje del PIB es el indicador de CTI más citado. Comparar las tres fuentes que lo publican muestra el primer problema práctico: el último año disponible y el valor cambian según dónde se consulte.

# %%
ricyt_gasto = ab.ricyt("GASTOxPBI", ISO2, 2010, 2024).assign(valor=lambda d: d.valor * 100,  # viene como fracción
                                                              nombre=lambda d: d.pais.map(PAISES), fuente="RICYT")
msti = ab.ocde_msti(["G", "T_RS", "P_TRIAD", "B"], 2010)
msti = msti.rename(columns={"REF_AREA": "pais3", "TIME_PERIOD": "anio", "OBS_VALUE": "valor"})
ocde_gasto = (msti[(msti.MEASURE == "G") & (msti.UNIT_MEASURE == "PT_B1GQ") & msti.pais3.isin(NOMBRE3)]
              .assign(nombre=lambda d: d.pais3.map(NOMBRE3), fuente="OCDE (MSTI)"))
bm_gasto = (ab.banco_mundial("GB.XPD.RSDV.GD.ZS", ISO3.values(), 2010, 2024)
            .assign(nombre=lambda d: d.pais.map(NOMBRE3), fuente="Banco Mundial (UIS)"))
gasto = pd.concat([x[["nombre", "anio", "valor", "fuente"]] for x in (ricyt_gasto, ocde_gasto, bm_gasto)])
ultimo = gasto.sort_values("anio").groupby(["nombre", "fuente"]).tail(1)
tabla_gasto = (ultimo.assign(celda=lambda d: d.valor.map(lambda v: f"{v:.2f}".replace(".", ",")) + " (" + d.anio.astype(str) + ")")
               .pivot(index="nombre", columns="fuente", values="celda").fillna("sin dato"))
verificar(gasto.nombre.nunique() == 6, "las tres fuentes juntas cubren a los seis países")
tabla_gasto

# %%
ocde_prom = msti[(msti.MEASURE == "G") & (msti.UNIT_MEASURE == "PT_B1GQ") & (msti.pais3 == "OECD")].sort_values("anio")
fig = px.line(ricyt_gasto.sort_values("anio"), x="anio", y="valor", color="nombre", markers=True,
              color_discrete_map=COLOR_PAIS_NOMBRE,
              labels={"anio": "Año", "valor": "Gasto en I+D (% del PIB)", "nombre": ""},
              title="Gasto en I+D como % del PIB según la RICYT, con el promedio de la OCDE como referencia")
fig.add_scatter(x=ocde_prom.anio, y=ocde_prom.valor, name="Promedio OCDE", mode="lines",
                line=dict(color="#777", dash="dash"))
fig.update_yaxes(rangemode="tozero")
nota(fig, "Chile no tiene serie de gasto en I+D en la RICYT para estos años. Fuentes: RICYT; OCDE, MSTI.")
fig.show()

# %% [markdown]
# Las tres fuentes coinciden cuando publican el mismo año, porque todas toman el dato de los organismos nacionales de estadística: Argentina tiene 0,60 % en 2023 en la OCDE y en el Banco Mundial, y Perú 0,18 % en 2023 en el Banco Mundial y en la RICYT. Las diferencias vienen del año disponible. Para Colombia, la OCDE y el Banco Mundial se quedan en 2020 (0,29 %), mientras la RICYT ya publica 2023 (0,31 %). Para México, la serie de la OCDE se detiene en 2017. Chile no tiene serie en la RICYT, y Brasil y Perú no están en la OCDE. La regla práctica es usar la RICYT para la región, porque suele estar más actualizada, y la OCDE para comparar con sus países miembros, y en un informe citar siempre la fuente y el año de cada cifra.
#
# La figura muestra además la brecha de fondo. Brasil invierte 1,23 % del PIB (2024) y es el único de los seis por encima del 1 %. Los demás están entre 0,18 % y 0,49 % según la RICYT, frente a un promedio de la OCDE de 2,72 % en 2024.
#
# ### D.2 Quién financia y quién ejecuta la I+D
#
# El mismo gasto puede significar cosas distintas según quién lo paga y quién lo hace. Si las empresas financian y ejecutan una parte grande de la I+D, la investigación está más cerca de la innovación.

# %%
sectores = []
for ind, eje in [("GASIDSFPER", "Financia"), ("GASIDSEPER", "Ejecuta")]:
    s = ab.ricyt(ind, ISO2, 2015, 2024)
    s = s[s.anio == s.groupby("pais").anio.transform("max")]
    sectores.append(s.assign(eje=eje, valor=lambda d: d.valor * 100, nombre=lambda d: d.pais.map(PAISES)))
sectores = pd.concat(sectores)
sectores["etiqueta"] = sectores.nombre + " (" + sectores.anio.astype(str) + ")"
fig = px.bar(sectores, x="valor", y="etiqueta", color="serie", facet_col="eje", orientation="h",
             labels={"valor": "% del gasto en I+D", "etiqueta": "", "serie": "", "eje": ""},
             title="Quién financia y quién ejecuta la I+D (último año disponible)")
fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
nota(fig, "Porcentaje del gasto en I+D por sector. Fuente: RICYT.")
fig.show()

# %% [markdown]
# El financiamiento separa dos modelos. En México el gobierno paga el 81 % de la I+D y las empresas el 14 %, y en Brasil y Argentina el gobierno paga cerca de la mitad. Colombia tiene la mayor ejecución empresarial de los seis (54 %) y, después de Brasil (47 %), el mayor financiamiento de las empresas (40 %), que supera al del gobierno (38 %). Argentina destaca por el financiamiento extranjero (22 %). Ese peso empresarial es una de las mejores posiciones de Colombia en el Índice Mundial de Innovación (sección D.7). Pero hay que leerlo junto al total: es una porción grande de un gasto pequeño, 0,31 % del PIB. Chile no aparece porque la RICYT no tiene su serie, y Perú solo tiene datos de ejecución, repartida entre el gobierno (70 %) y las empresas (30 %).
#
# ### D.3 Ciencia: personas y publicaciones
#
# Los indicadores de capital humano tienen más vacíos que los de gasto, y los de publicaciones cambian según la base. La tabla reúne el último dato disponible de cada fuente y calcula la producción por millón de habitantes.

# %%
def ultimo_valor(df, clave="pais"):
    """Último año con dato por país: devuelve valor y año."""
    u = df.sort_values("anio").groupby(clave).tail(1).set_index(clave)
    return u.valor, u.anio

inv_r, inv_r_a = ultimo_valor(ab.ricyt("CINVPEA_EJC", ISO2, 2010, 2024))
inv_b, inv_b_a = ultimo_valor(ab.banco_mundial("SP.POP.SCIE.RD.P6", ISO3.values(), 2010, 2024))
pub_r, pub_r_a = ultimo_valor(ab.ricyt("CSCOPUS", ISO2, 2010, 2024))
pub_b, pub_b_a = ultimo_valor(ab.banco_mundial("IP.JRN.ARTC.SC", ISO3.values(), 2010, 2024))
pob, _ = ultimo_valor(ab.banco_mundial("SP.POP.TOTL", ISO3.values(), 2010, 2024))

def con_anio(v, a, k, dec=0):
    return "sin dato" if k not in v.index else f"{v[k]:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".") + f" ({a[k]})"

filas = []
for k2, k3 in ISO3.items():
    filas.append({"País": PAISES[k2],
                  "Investigadores EJC por mil de la PEA (RICYT)": con_anio(inv_r, inv_r_a, k2, 2),
                  "Investigadores por millón de hab. (Banco Mundial)": con_anio(inv_b, inv_b_a, k3),
                  "Publicaciones en Scopus (RICYT)": con_anio(pub_r, pub_r_a, k2),
                  "Artículos (Banco Mundial)": con_anio(pub_b, pub_b_a, k3),
                  "Artículos por millón de hab. (Banco Mundial)": round(pub_b.get(k3, np.nan) / pob[k3] * 1e6)})
ciencia = pd.DataFrame(filas).set_index("País")
ciencia

# %% [markdown]
# Los vacíos son la regla en los indicadores de personas. La RICYT no tiene investigadores en equivalencia a jornada completa de Colombia, Chile ni Perú. El último dato del Banco Mundial para Colombia es de 2017: 90 investigadores por millón de habitantes, frente a 707 en Chile (2022) y 1.313 en Argentina (2023).
#
# Las publicaciones muestran el segundo problema: cada base cuenta algo distinto. La RICYT cuenta todos los documentos de Scopus con al menos un autor del país (conteo completo) y le da a Colombia 18.962 en 2024. El Banco Mundial usa los artículos de ciencia e ingeniería que compila la Fundación Nacional de Ciencias de EE. UU., con conteo fraccionado, y le da 9.184 en 2023. Las cifras se duplican de una fuente a otra, aunque en las dos Colombia queda por encima de Argentina. La serie de Chile en la RICYT se detiene en 2015, así que su cifra no es comparable. Por habitante, Chile produce 434 artículos por millón, más del doble que Colombia (174).
#
# ### D.4 Tecnología: patentes y comercio de tecnología
#
# Tres indicadores clásicos de la RICYT resumen la posición tecnológica: las solicitudes de patentes de residentes, la **tasa de dependencia** (solicitudes de no residentes por cada solicitud de residentes) y el **coeficiente de invención** (solicitudes de residentes por 100.000 habitantes). Se completan con el peso de la alta tecnología en las exportaciones de manufacturas y con la balanza de pagos por uso de propiedad intelectual.

# %%
pat = ab.ricyt("CPATSOL", ISO2, 2010, 2024)
pat = pat[pat.anio == pat.groupby("pais").anio.transform("max")].pivot_table(index=["pais", "anio"], columns="serie", values="valor").reset_index()
pat["dependencia"] = pat["de no residentes"] / pat["de residentes"]
coef, coef_a = ultimo_valor(ab.ricyt("COEFI", ISO2, 2010, 2024))
pct, pct_a = ultimo_valor(ab.ricyt("PATPCT", ISO2, 2010, 2024))
alta, alta_a = ultimo_valor(ab.banco_mundial("TX.VAL.TECH.MF.ZS", ISO3.values(), 2010, 2024))
cobros, _ = ultimo_valor(ab.banco_mundial("BX.GSR.ROYL.CD", ISO3.values(), 2010, 2024))
pagos, _ = ultimo_valor(ab.banco_mundial("BM.GSR.ROYL.CD", ISO3.values(), 2010, 2024))
triad = msti[(msti.MEASURE == "P_TRIAD") & (msti.UNIT_MEASURE == "PATN") & msti.pais3.isin(NOMBRE3)]
tri, tri_a = ultimo_valor(triad.rename(columns={"pais3": "p"}), "p")

tecnologia = pd.DataFrame({
    "País": [PAISES[k] for k in pat.pais],
    "Año patentes": pat.anio.values,
    "Solicitudes de residentes": pat["de residentes"].round().astype(int).values,
    "Tasa de dependencia": pat.dependencia.round(1).values,
    "Coef. de invención (por 100.000 hab.)": [round(coef.get(k, np.nan), 2) for k in pat.pais],
    "Solicitudes PCT": [pct.get(k, np.nan) for k in pat.pais],
    "Familias triádicas (OCDE)": [round(tri.get(ISO3[k], np.nan), 1) for k in pat.pais],
    "Alta tecnología, % export. manufacturas": [round(alta.get(ISO3[k], np.nan), 1) for k in pat.pais],
    "Cobros / pagos por PI": [round(cobros.get(ISO3[k], np.nan) / pagos.get(ISO3[k], np.nan), 2) for k in pat.pais],
}).set_index("País").sort_values("Coef. de invención (por 100.000 hab.)", ascending=False)
verificar(len(tecnologia) == 6, "hay datos de patentes de la RICYT para los seis países")
tecnologia

# %%
fig = px.bar(tecnologia.reset_index(), x="País", y="Tasa de dependencia", color="País",
             color_discrete_map=COLOR_PAIS_NOMBRE, text="Tasa de dependencia",
             title="Solicitudes de patentes de no residentes por cada solicitud de residentes")
fig.update_layout(showlegend=False)
nota(fig, "Último año disponible en cada país (ver la tabla). Fuente: RICYT.")
fig.show()

# %% [markdown]
# Brasil es la excepción tecnológica de la región. En 2024 registró 8.301 solicitudes de residentes, tiene un coeficiente de invención de 3,9 por 100.000 habitantes y la menor dependencia: 2,3 solicitudes extranjeras por cada nacional. México está en el otro extremo. Tiene la mayor proporción de alta tecnología en sus exportaciones de manufacturas (19,3 %), pero recibe 15 solicitudes de no residentes por cada nacional, lo que sugiere que esa tecnología se produce en el país más de lo que se inventa en él.
#
# Colombia tiene un coeficiente de invención de 0,73 (dato de 2020), parecido al de México, y 64 solicitudes PCT en 2024. Ninguno de los seis cobra por su propiedad intelectual ni la séptima parte de lo que paga: la razón entre cobros y pagos va de 0,06 en Chile a 0,14 en Argentina. Las familias triádicas, el indicador de la OCDE para patentes de alto valor, son escasas: 2,3 de Colombia y 21,4 de México en 2023, frente a casi 4.900 de Corea.
#
# ### D.5 Innovación: el Índice Mundial de Innovación 2026
#
# El GII es el ranking de innovación con mayor cobertura y el único con la base completa publicada. Primero, la posición de los seis países en el índice, en sus dos subíndices y en sus siete pilares (el número es el puesto entre las economías evaluadas; menor es mejor).

# %%
estructura, gii, economias = ab.gii(2026)
n_econ = int(gii.loc[gii.NUM.isna(), "RANK"].max())
NIVELES = {"GII": None, "Insumos": "IN", "Productos": "OUT", "1 Instituciones": "IN.1",
           "2 Capital humano e investigación": "IN.2", "3 Infraestructura": "IN.3",
           "4 Sofisticación del mercado": "IN.4", "5 Sofisticación empresarial": "IN.5",
           "6 Conocimiento y tecnología": "OUT.6", "7 Productos creativos": "OUT.7"}
seis = gii[gii.ISO3.isin(NOMBRE3)].copy()
seis["nombre"] = seis.ISO3.map(NOMBRE3)
puestos = pd.DataFrame({etq: (seis[seis.NUM.isna()] if num is None else seis[seis.NUM == num]).set_index("nombre").RANK
                        for etq, num in NIVELES.items()}).astype(int).sort_values("GII")
verificar(len(puestos) == 6 and n_econ > 100, f"los seis países están entre las {n_econ} economías del GII 2026")
puestos

# %%
fig = px.imshow(puestos.drop(columns="GII").T, text_auto=True, color_continuous_scale="RdYlGn_r", aspect="auto",
                labels=dict(color="Puesto"), title=f"Puesto en cada pilar del GII 2026 (entre {n_econ} economías)")
fig.update_xaxes(side="top", title="")
nota(fig, "Menor puesto = mejor desempeño. Fuente: OMPI, Índice Mundial de Innovación 2026 (CC BY 4.0).")
fig.show()

# %% [markdown]
# Chile (51.º) y Brasil (53.º) encabezan la región, y Colombia es 78.ª entre 139 economías, entre Argentina (75.ª) y Perú (80.º). El puesto final esconde perfiles distintos. Chile debe su lugar a los insumos (41.º), sobre todo a instituciones y mercado, pero los convierte poco en resultados: es 70.º en productos. Brasil y México hacen lo contrario: con insumos más débiles (66.º y 81.º) logran mejores productos (50.º y 53.º), gracias a su tamaño, sus patentes y sus exportaciones. Colombia ocupa el mismo puesto en insumos y en productos (74.º), y su pilar más débil es conocimiento y tecnología (81.º).
#
# ### D.6 Clasificar los 79 indicadores del GII en ciencia, tecnología e innovación
#
# El GII no separa ciencia, tecnología e innovación. Para responder la pregunta del artículo con sus propios datos, la celda siguiente clasifica cada uno de sus 79 indicadores según la sección B. La clasificación es nuestra y discutible: el ejercicio 2 propone cambiarla.

# %%
CIENCIA = ["IN.2.2.1", "IN.2.2.2", "IN.2.2.3", "IN.2.3.1", "IN.2.3.2", "IN.2.3.4", "OUT.6.1.4", "OUT.6.1.5"]
TECNOLOGIA = ["IN.3.1.1", "IN.3.1.2", "IN.5.2.5", "IN.5.3.1", "IN.5.3.2", "IN.5.3.3", "OUT.6.1.1", "OUT.6.1.2",
              "OUT.6.1.3", "OUT.6.2.4", "OUT.6.3.1", "OUT.6.3.3", "OUT.6.3.4", "OUT.7.1.4", "OUT.7.3.2", "OUT.7.3.3"]
INNOVACION = ["IN.2.3.3", "IN.4.1.1", "IN.4.2.2", "IN.4.2.3", "IN.4.2.4", "IN.5.1.1", "IN.5.1.4", "IN.5.1.5",
              "IN.5.2.1", "IN.5.2.2", "IN.5.2.3", "IN.5.2.4", "IN.5.3.5", "IN.5.3.6", "OUT.6.2.1", "OUT.6.2.2",
              "OUT.6.2.3", "OUT.6.3.2", "OUT.6.3.5", "OUT.7.1.1", "OUT.7.1.2", "OUT.7.1.3"]
indicadores = estructura[estructura.LEVEL_TYPE == "Indicator"][["NUM", "NAME", "SOURCE"]].copy()
indicadores["categoria"] = np.select([indicadores.NUM.isin(CIENCIA), indicadores.NUM.isin(TECNOLOGIA),
                                      indicadores.NUM.isin(INNOVACION)],
                                     ["Ciencia", "Tecnología", "Innovación"], "Contexto")
verificar(len(indicadores) == 79 and set(CIENCIA + TECNOLOGIA + INNOVACION) <= set(indicadores.NUM),
          "los 79 indicadores del GII 2026 están clasificados y todos los códigos existen")
indicadores.categoria.value_counts().rename("Indicadores del GII 2026").to_frame()

# %%
ind_seis = seis.merge(indicadores[["NUM", "categoria"]], on="NUM")
perfil_gii = (ind_seis.dropna(subset=["SCORE"]).groupby(["nombre", "categoria"]).SCORE.mean().unstack()
              [["Ciencia", "Tecnología", "Innovación", "Contexto"]].round(1))
fig = px.bar(perfil_gii.reset_index().melt(id_vars="nombre", var_name="categoria", value_name="puntaje"),
             x="categoria", y="puntaje", color="nombre", barmode="group", color_discrete_map=COLOR_PAIS_NOMBRE,
             labels={"categoria": "", "puntaje": "Puntaje medio de los indicadores (0–100)", "nombre": ""},
             title="Perfil de CTI de los seis países con los indicadores del GII 2026")
nota(fig, "Promedio simple de los puntajes normalizados del GII en cada categoría; clasificación propia. Fuente: OMPI (CC BY 4.0).")
fig.show()
perfil_gii

# %% [markdown]
# Solo 8 de los 79 indicadores del GII miden ciencia, 16 miden tecnología, 22 innovación y 33 son de contexto. El ranking de innovación más usado del mundo mide, en buena parte, condiciones generales de la economía.
#
# Con esta clasificación, Colombia tiene el puntaje medio más bajo de los seis en ciencia (21,1 sobre 100), por sus pocos investigadores y artículos por unidad de PIB, y queda en la mitad del grupo en tecnología (26,5) e innovación (26,6). Brasil lidera en tecnología e innovación (32,9 y 33,4) y Chile en ciencia (29,5) y en contexto (44,2). Perú es el último de los seis en el GII, pero supera a Colombia en ciencia: con tan pocos indicadores por categoría, uno o dos datos mueven el promedio.
#
# ### D.7 Fortalezas y debilidades de Colombia
#
# El puesto de Colombia en cada indicador muestra dónde se gana y dónde se pierde posición. La tabla lista los cinco indicadores de CTI (sin los de contexto) con mejor y peor puesto.

# %%
co = ind_seis[(ind_seis.ISO3 == "COL") & (ind_seis.categoria != "Contexto")].dropna(subset=["RANK"])
co = co.assign(puesto=co.RANK.astype(int))[["NAME", "categoria", "puesto", "DATAYR"]].rename(
    columns={"NAME": "Indicador", "categoria": "Categoría", "puesto": "Puesto", "DATAYR": "Año del dato"})
fd = pd.concat([co.nsmallest(5, "Puesto").assign(Lado="Fortaleza"), co.nlargest(5, "Puesto").assign(Lado="Debilidad")])
fd.set_index(["Lado", "Indicador"])

# %% [markdown]
# Las fortalezas de Colombia hay que leerlas con cuidado. Sus dos mejores puestos, 10.º en pagos por propiedad intelectual y 17.º en importaciones de alta tecnología, miden **absorción**: el GII premia comprar tecnología extranjera como señal de capacidad para usarla, no de capacidad para crearla. El 23.º puesto en gasto en I+D financiado por empresas usa un dato de 2020. Las debilidades, en cambio, son de capacidades propias: el crecimiento de la productividad laboral, la llegada de estudiantes extranjeros a la educación superior, los artículos científicos por unidad de PIB, el acceso a TIC y los investigadores por millón de habitantes.
#
# ### D.8 Tecnología digital: el software abierto como indicador
#
# Desde la edición de 2022, el GII incluye un indicador que no viene de una oficina de estadística sino de una plataforma: los ***commits* en GitHub por millón de habitantes de 15 a 69 años** (indicador 7.3.2, en el pilar de productos creativos). Reemplazó a las ediciones de Wikipedia y mide los cambios de código enviados a proyectos públicos desde cada economía, sin la actividad automatizada. Su materia prima es el [GitHub Innovation Graph](https://innovationgraph.github.com), una base abierta (CC0) con series trimestrales desde 2020 de desarrolladores, *pushes*, repositorios, organizaciones y colaboración entre economías.
#
# Es un indicador de tecnología con límites claros. Cuenta actividad, no innovación: un *commit* puede ser una corrección menor. Depende de una sola plataforma y de la ubicación que GitHub asigna a cada cuenta. Y refleja sobre todo la riqueza: en un estudio con medio millón de usuarios activos, el ingreso per cápita y el desarrollo humano explican cerca del 75 % de las diferencias entre países [@wachs2022]. Aun así, aporta algo que las patentes no ven: el software, que casi nunca se patenta. Los lenguajes que usa cada país predicen su ingreso, su desigualdad y sus emisiones mejor que el comercio, las patentes o las publicaciones por separado [@juhasz2026]. Lo que no sirve como indicador son las estrellas de los repositorios, que dependen de la difusión en redes sociales [@borges2018].
#
# Primero, los tres indicadores digitales del GII para los seis países: *commits* en GitHub, creación de aplicaciones móviles y gasto en software.

# %%
DIGITALES = {"OUT.7.3.2": "Commits en GitHub por millón de hab. de 15–69 años",
             "OUT.7.3.3": "Aplicaciones móviles por mil millones de PIB (PPA)",
             "OUT.6.2.3": "Gasto en software, % del PIB"}
dig = seis[seis.NUM.isin(DIGITALES)].assign(indicador=lambda d: d.NUM.map(DIGITALES))
digitales = (dig.pivot(index="nombre", columns="indicador", values="VALUE_SCREEN").round(2)
             .join(dig.pivot(index="nombre", columns="indicador", values="RANK").astype(int).add_prefix("Puesto · "))
             .join(puestos.GII.rename("Puesto GII"))
             .sort_values("Puesto · " + DIGITALES["OUT.7.3.2"]))
verificar(digitales.notna().all().all(), "los seis países tienen los tres indicadores digitales del GII")
digitales

# %% [markdown]
# En *commits* de GitHub, Colombia es 60.ª entre 139 economías, con 705.481 por millón de habitantes de 15 a 69 años: 18 puestos mejor que su puesto general en el GII. Argentina lidera la región (53.ª, con más de un millón), seguida de Brasil (55.ª) y Chile (56.ª). México es el último de los seis (87.º): siendo la segunda economía de la región, su actividad en software abierto por habitante es menos de la mitad de la colombiana.
#
# Los otros dos indicadores digitales cuentan otra historia. Colombia es 81.ª en creación de aplicaciones móviles y 77.ª en gasto en software, con el 0,17 % del PIB, el más bajo de los seis; Chile gasta el 0,57 % y es 13.º. La lectura conjunta es que en Colombia hay personas que escriben y comparten código, pero las empresas invierten poco en software.
#
# El GitHub Innovation Graph permite ir más allá del dato anual del GII. La celda descarga la serie de desarrolladores por economía y la divide entre la población del Banco Mundial.

# %%
devs = ab.github_innovation_graph("developers")
devs = devs[devs.iso2_code.isin(ISO2)].assign(nombre=lambda d: d.iso2_code.map(PAISES),
                                              periodo=lambda d: d.year.astype(str) + "-T" + d.quarter.astype(str))
devs["por_mil"] = devs.developers / devs.iso2_code.map(ISO3).map(pob) * 1000
fig = px.line(devs.sort_values(["year", "quarter"]), x="periodo", y="por_mil", color="nombre",
              color_discrete_map=COLOR_PAIS_NOMBRE, markers=False,
              labels={"periodo": "Trimestre", "por_mil": "Desarrolladores en GitHub por mil habitantes", "nombre": ""},
              title="Desarrolladores con cuenta en GitHub por mil habitantes, 2020–2026")
nota(fig, "Población: último dato del Banco Mundial. Fuente: GitHub Innovation Graph (CC0); Banco Mundial.")
fig.show()

inicio = devs.sort_values(["year", "quarter"]).groupby("nombre").head(1).set_index("nombre")
final = devs.sort_values(["year", "quarter"]).groupby("nombre").tail(1).set_index("nombre")
crec_dev = pd.DataFrame({"Desarrolladores (primer trimestre)": inicio.developers, "Desarrolladores (último trimestre)": final.developers,
                         "Último trimestre": final.periodo, "Por mil habitantes": final.por_mil.round(1),
                         "Se multiplicó por": (final.developers / inicio.developers).round(1)}).sort_values("Por mil habitantes", ascending=False)
verificar(len(crec_dev) == 6, f"serie de desarrolladores de {inicio.periodo.iloc[0]} a {final.periodo.iloc[0]} para los seis países")
crec_dev

# %% [markdown]
# Colombia pasó de 281.269 desarrolladores en el primer trimestre de 2020 a 1.837.733 en el segundo de 2026: se multiplicó por 6,5. Con 34,7 por mil habitantes es cuarta entre los seis, detrás de Chile (45,8), Brasil (43,0) y Argentina (38,5), y por delante de Perú (29,4) y México (23,9). El crecimiento no distingue a ningún país: todos se multiplicaron entre 5,6 y 6,7 veces, porque crece la plataforma misma. Por eso la serie sirve para comparar posiciones entre países, no para medir avances de uno solo. El orden por habitante es casi el mismo de los *commits* del GII, lo que confirma que los dos indicadores miden lo mismo desde fuentes distintas.
#
# ### D.9 Perfil resumido
#
# La última celda reúne las cifras principales en una tabla que se guarda en `salidas/modulos/indicadores_cti_paises.csv`.

# %%
resumen = pd.DataFrame({
    "Gasto en I+D, % PIB (último dato de cualquier fuente)": gasto.sort_values("anio").groupby("nombre").valor.last().round(2),
    "Año del gasto": gasto.sort_values("anio").groupby("nombre").anio.last(),
    "Artículos por millón de hab. (Banco Mundial)": ciencia["Artículos por millón de hab. (Banco Mundial)"],
    "Coef. de invención": tecnologia["Coef. de invención (por 100.000 hab.)"],
    "Tasa de dependencia": tecnologia["Tasa de dependencia"],
    "Alta tecnología, % export. manufacturas": tecnologia["Alta tecnología, % export. manufacturas"],
    "Puesto GII en commits de GitHub": digitales["Puesto · " + DIGITALES["OUT.7.3.2"]],
    "Desarrolladores en GitHub por mil hab.": crec_dev["Por mil habitantes"],
    "Puesto GII 2026": puestos.GII,
}).join(perfil_gii.add_prefix("GII ")).sort_values("Puesto GII 2026")
resumen.to_csv(SAL / "indicadores_cti_paises.csv")
verificar((SAL / "indicadores_cti_paises.csv").exists(), "perfil guardado en salidas/modulos/")
resumen

# %% [markdown]
# ## E. Ejercicios
#
# 1. **Otra fuente, otra respuesta.** Repite la tabla de la sección D.1 con el número de investigadores (RICYT `CINVPEA_EJC`, OCDE `T_RS` con unidad `10P3EMP`, Banco Mundial `SP.POP.SCIE.RD.P6`). ¿Qué país cambia más de posición según la fuente? ¿Qué año usarías en un informe?
# 2. **Cambia la clasificación.** Mueve a «Ciencia» las copublicaciones universidad–empresa (`IN.5.2.1`) y a «Innovación» las patentes por origen (`OUT.6.1.1`). ¿Cambia el perfil de Colombia? Escribe en un párrafo qué criterio usarías para decidir.
# 3. **Un indicador de innovación de verdad.** La RICYT publica resultados de encuestas de innovación (por ejemplo, `ACTxINNOVxMANUF`, actividades de innovación en la industria manufacturera). Descárgalos para los seis países: ¿qué años y qué países tienen dato? ¿Se pueden comparar? Relaciona tu respuesta con el Manual de Bogotá.
# 4. **Un ranking alternativo.** Construye tu propio índice con cinco indicadores de esta página (normaliza cada uno de 0 a 100 entre los seis países y promedia). Compara el orden con el del GII y explica las diferencias.
# 5. **Con quién se colabora en código.** Descarga `ab.github_innovation_graph("economy_collaborators")` y busca las economías con las que más colaboran los desarrolladores de Colombia. Compáralas con los socios de coautoría del [Módulo 4](04-redes.ipynb). ¿Son los mismos países?
#
# ## F. Lecturas y recursos
#
# - OCDE, [indicadores de ciencia, tecnología e innovación](https://www.oecd.org/en/topics/science-technology-and-innovation-indicators.html), con acceso a MSTI y al STI Scoreboard. Los manuales de Frascati [@oecd2015frascati] y Oslo [@oecd2018oslo] están en acceso abierto.
# - OMPI, [Índice Mundial de Innovación 2026](https://www.wipo.int/gii-ranking/en/rank) [@wipo2026gii]: el apéndice I explica el marco y el apéndice II la auditoría estadística.
# - RICYT, [El estado de la ciencia](https://www.ricyt.org/) [@ricyt2025estado]: el informe anual de la región, con la base de datos completa.
# - Comisión Europea, [European Innovation Scoreboard](https://research-and-innovation.ec.europa.eu/statistics/performance-indicators/european-innovation-scoreboard_en) [@ec2025eis].
# - [Our World in Data](https://ourworldindata.org/research-and-development): gráficos de I+D listos para explorar e insertar.
# - [GitHub Innovation Graph](https://innovationgraph.github.com): la base abierta detrás del indicador de *commits* del GII. Wachs y colaboradores [@wachs2022] estudian la geografía del software abierto y Juhász y colaboradores [@juhasz2026] construyen con ella un índice de complejidad del software de los países.
#
# :::{seealso} Lecturas del portal
# [Modelo nacional de medición](https://mromerot.github.io/ciencia-tecnologia/modelo-medicion) explica cómo se miden grupos e investigadores en Colombia, y [Nivel de madurez tecnológica (TRL)](https://mromerot.github.io/ciencia-tecnologia/tecnologia-innovacion/trl) y [Transferencia](https://mromerot.github.io/ciencia-tecnologia/tecnologia-innovacion/transferencia) muestran el paso de la tecnología al mercado.
# :::
#
# ## G. Conclusiones
#
# 1. **La respuesta corta.** La ciencia se mide con el gasto y el personal en I+D (Manual de Frascati), los doctorados, las publicaciones y su impacto normalizado. La tecnología se mide con patentes, modelos de utilidad, diseños, la balanza de pagos tecnológica, el comercio de alta tecnología y, desde hace poco, la actividad en software abierto. La innovación se mide en las empresas, con encuestas según los manuales de Oslo y de Bogotá, y con el gasto empresarial en I+D, las marcas, el capital de riesgo y la productividad.
# 2. **Los rankings mezclan.** El Índice Mundial de Innovación y el European Innovation Scoreboard son índices compuestos de CTI y de contexto; su puesto depende de cómo normalizan, ponderan y tratan los vacíos. Sirven para ver un perfil, no para juzgar un sistema con una cifra.
# 3. **Los datos tienen huecos y desfases.** El mismo indicador cambia de año y de valor según la fuente, y los de capital humano faltan en la mitad de los países. Toda cifra va con su fuente y su año.
# 4. **Colombia.** Invierte el 0,31 % del PIB en I+D (2023), con un peso empresarial alto sobre un total bajo. Produce una cantidad de artículos intermedia en la región pero pocos por habitante, inventa poco (coeficiente de invención de 0,73) y paga por tecnología mucho más de lo que cobra. En el GII 2026 es 78.ª entre 139 economías, y su categoría más débil es la ciencia.
# 5. **Software.** Colombia está mejor en actividad de software abierto (60.ª en *commits* de GitHub) que en su puesto general, pero invierte poco en software (77.ª). Es un indicador nuevo, útil porque el software casi nunca se patenta, que mide actividad y no innovación.
# 6. **Puente.** Los módulos 1 a 5 profundizan en el indicador de ciencia mejor medido, las publicaciones. Los capítulos [5](../capitulos/05-ciencia-politica.ipynb) a [7](../capitulos/07-atribucion-monitoreo.ipynb) siguen la cadena hasta los resultados: el uso de la ciencia en la política.
#
# ## H. Quiz
#
# **1.** ¿Qué manual define qué cuenta como gasto en I+D?
# - a) Manual de Oslo
# - b) Manual de Frascati
# - c) Manual de Canberra
#
# :::{dropdown} Respuesta
# **b.** Frascati normaliza la I+D (gasto y personal). Oslo trata la innovación en las empresas y Canberra los recursos humanos en ciencia y tecnología.
# :::
#
# **2.** Un país tiene una tasa de dependencia de 10. ¿Qué significa?
# - a) Que por cada solicitud de patente de residentes hay diez de no residentes
# - b) Que diez de cada cien patentes son de residentes
# - c) Que el país exporta diez veces más tecnología de la que importa
#
# :::{dropdown} Respuesta
# **a.** La tasa de dependencia divide las solicitudes de no residentes entre las de residentes.
# :::
#
# **3.** ¿Por qué el puesto en el GII no basta para juzgar la ciencia de un país?
# - a) Porque el GII solo usa datos de patentes
# - b) Porque es un índice compuesto que mezcla indicadores de ciencia con muchos de contexto (instituciones, mercado, infraestructura), con pesos y vacíos que influyen en el orden
# - c) Porque el GII no incluye a América Latina
#
# :::{dropdown} Respuesta
# **b.** Solo una parte de los 79 indicadores mide ciencia; el resto mide tecnología, innovación y contexto.
# :::
#
# **4.** ¿Qué indicador es de innovación según el Manual de Oslo?
# - a) Artículos por millón de habitantes
# - b) Proporción de empresas que introdujeron un producto o proceso nuevo o mejorado
# - c) Investigadores por mil empleados
#
# :::{dropdown} Respuesta
# **b.** La innovación se mide en las empresas: lo nuevo o mejorado que llega al mercado o se usa en la empresa.
# :::
