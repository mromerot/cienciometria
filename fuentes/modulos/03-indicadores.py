# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Módulo 3. Indicadores bibliométricos: leyes, citación y evaluación responsable"
# short_title: "M3. Indicadores, leyes y citación"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/modulos/03-indicadores.ipynb)
#
# Un indicador bibliométrico es una medición indirecta: cuenta publicaciones o citas para decir algo sobre producción, impacto o colaboración. Para usarlo bien hay que saber tres cosas: cómo se distribuyen los datos que resume (las leyes bibliométricas), qué significa la unidad que cuenta (las teorías de la citación) y qué pasa cuando se convierte en meta (la evaluación responsable). Este módulo recorre las tres y las pone a prueba con la producción en GRD de seis países.
#
# **Objetivos de aprendizaje.** Al terminar podrás:
# 1. Enunciar y comprobar las leyes de Lotka y Bradford, el crecimiento de Price y la ventaja acumulativa.
# 2. Explicar las teorías normativa y constructivista de la citación y sus consecuencias para medir.
# 3. Calcular indicadores de producción (conteo completo y fraccionado), impacto normalizado y colaboración.
# 4. Mostrar cómo cambia un ranking según el indicador y reportar la incertidumbre.
# 5. Aplicar los principios del Manifiesto de Leiden, DORA y CoARA a un informe.
#
# **Caso.** Corpus de GRD diagnosticado en el [Módulo 2](02-limpieza.ipynb).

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
import warnings
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import powerlaw
from scipy import stats

from cienciometria import PAISES, SALIDAS, verificar
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota
from cienciometria.temas import tema

warnings.filterwarnings("ignore", category=RuntimeWarning)  # powerlaw avisa de divisiones en sus optimizaciones
T = tema("desastres")
SAL = SALIDAS / "modulos"; SAL.mkdir(parents=True, exist_ok=True)
obras = pd.read_parquet(T.procesados / "obras.parquet")
obra_pais = pd.read_parquet(T.procesados / "obra_pais.parquet")
autorias = pd.read_parquet(T.procesados / "autorias.parquet")
obra_pais["nombre"] = obra_pais.pais.map(PAISES)
autorias["nombre_pais"] = autorias.pais.map(PAISES)
verificar(obras.fwci.notna().all(), "todas las obras tienen FWCI (impacto normalizado de OpenAlex)")

# %% [markdown]
# ## A. Leyes y distribuciones
#
# La producción y el impacto científicos casi nunca se reparten de forma uniforme. Tres regularidades clásicas lo describen. Explóralas en la figura interactiva antes de comprobarlas con datos:
#
# :::{iframe} https://mromerot.github.io/cienciometria/leyes-clasicas.html
# :class: leyes leyes-580
# :title: Tres regularidades clásicas de la bibliometría, interactivas
# :width: 100%
# :::
#
# - **Ley de Lotka** [@lotka1926]. El número de autores que publican *n* trabajos es proporcional a 1/*n*^α, con α cercano a 2: por cada 100 autores con un trabajo hay unos 25 con dos y unos 11 con tres.
# - **Ley de Bradford** [@bradford1934]. Si se ordenan las revistas por el número de artículos sobre un tema y se dividen en tres zonas con igual número de artículos, el número de revistas de cada zona crece en progresión geométrica (1 : *n* : *n*²). Unas pocas revistas concentran el núcleo del tema.
# - **Crecimiento exponencial** [@price1963]. La literatura científica crece a una tasa aproximadamente constante, de modo que se duplica en un periodo fijo.
#
# Las tres comparten un mecanismo: la **ventaja acumulativa**. Merton llamó «efecto Mateo» a la tendencia de los científicos ya reconocidos a recibir más reconocimiento por contribuciones equivalentes [@merton1968]; Price lo formalizó como un proceso en el que la probabilidad de recibir una nueva cita crece con las citas ya recibidas, lo que produce distribuciones de cola pesada [@price1976]. El mismo mecanismo, con el nombre de «enlace preferencial», explica muchas redes complejas. La consecuencia práctica es que **la media engaña**: unos pocos casos extremos la dominan, y por eso se prefieren medianas, percentiles y proporciones.
#
# Decir que unos datos «siguen una ley de potencia» exige más que una recta en una gráfica log-log. El método estándar estima el exponente por máxima verosimilitud y compara el ajuste con alternativas plausibles, como la lognormal, mediante un cociente de verosimilitudes [@clauset2009]. Es lo que hace el paquete `powerlaw`.
#
# ## B. Teoría de la citación y de la medición
#
# ### B.1 ¿Qué significa citar?
#
# **La teoría normativa** parte de Merton: la ciencia funciona con normas (universalismo, comunismo, desinterés, escepticismo organizado) y la cita es la forma de pagar la deuda intelectual con quienes hicieron posible un trabajo. Si eso es así, contar citas es contar reconocimiento, y el reconocimiento refleja contribución.
#
# **La teoría constructivista** lo discute. Gilbert mostró que citar es también **persuadir**: los autores eligen referencias que dan autoridad a su argumento ante una audiencia, no solo las que más influyeron en él [@gilbert1977]. Desde la sociología de la ciencia, la cita es un recurso retórico y estratégico.
#
# Entre ambas, Small propuso que un documento citado funciona como un **símbolo de concepto**: la comunidad lo cita para invocar una idea, un método o un hallazgo, de modo que las citas a un artículo acaban significando ese concepto [@small1978]. Esa idea es la base de los mapas de cocitación del [Módulo 4](04-redes.ipynb).
#
# Ninguna teoría ganó. Las revisiones de estudios sobre motivos de citación concluyen que las citas reflejan en parte influencia y en parte otros motivos (cortesía, autoridad, autocita, visibilidad de la revista), y que el balance cambia por campo [@cronin1984; @bornmann2008]. Leydesdorff preguntó si puede existir una teoría de la citación, dado que la cita conecta niveles distintos: el texto, el autor y la red de la literatura [@leydesdorff1998].
#
# ### B.2 Qué mide un indicador de citas
#
# De esa discusión sale una posición de consenso: las citas miden **impacto científico a corto plazo**, una dimensión de la calidad, y no la calidad en sí, que incluye también solidez, originalidad y valor social [@aksnes2019]. Además, cuando un indicador se convierte en meta, los actores cambian su conducta para mover el indicador y este deja de medir lo que medía. Es la **ley de Goodhart**, en la formulación de Strathern: «cuando una medida se convierte en un objetivo, deja de ser una buena medida» [@strathern1997].
#
# ### B.3 Indicadores
#
# | Indicador | Cálculo | Cuidado |
# |---|---|---|
# | P (completo) | cada obra cuenta 1 para cada país o institución participante | suma más que el total; favorece a quien colabora más |
# | P (fraccionado) | cada obra se reparte según la proporción de autorías de cada país | suma el total; mide contribución |
# | Citas brutas | conteo | dependen del año, del campo y del tipo de documento |
# | Índice *h* [@hirsch2005] | *h* obras con al menos *h* citas | crece con el tamaño y la edad; no compara conjuntos de tamaño distinto |
# | Índice *g* [@egghe2006] | mayor *g* tal que las *g* obras más citadas suman al menos *g*² citas | da más peso a las obras muy citadas |
# | MNCS / FWCI | citas observadas ÷ esperadas (mismo campo, año y tipo) | la media es sensible a los extremos |
# | PP top 10 % | % de obras en el 10 % más citado de su campo y año | robusto; se reporta con intervalo |
#
# La normalización por campo es necesaria porque las tasas de citación cambian por disciplina: un artículo de ingeniería sísmica y uno de climatología no se pueden comparar por sus citas brutas [@waltman2016]. El método de conteo también importa: con conteo completo, las obras con muchos países pesan más en el impacto de cada uno [@waltman2015]. Los campos pueden venir de una clasificación de revistas o de una construida a partir de las citas entre publicaciones [@ruizcastillo2015]. OpenAlex calcula el FWCI y el percentil de citas con su propia clasificación de temas; el libro los usa sin recalcularlos.
#
# ### B.4 Evaluación responsable
#
# Tres documentos fijan los principios. **DORA** pide no usar indicadores de revista, como el factor de impacto, para evaluar artículos o personas [@dora2013]. El **Manifiesto de Leiden** da diez principios: el indicador apoya el juicio experto y no lo reemplaza; se mide según la misión; se protege la excelencia de relevancia local; los datos y el método son abiertos; se considera la variación entre campos; se evita la falsa precisión; se reconocen los efectos sistémicos y se revisan los indicadores [@hicks2015]. *The Metric Tide* lleva esos principios a la política británica con la idea de «métricas responsables» [@wilsdon2015], y el acuerdo de **CoARA** compromete a cientos de organizaciones a reformar la evaluación con base cualitativa y uso responsable de los indicadores [@coara2022].
#
# El principio de «proteger la excelencia de relevancia local» importa para la GRD: la investigación sobre una cuenca o un volcán colombiano puede ser decisiva para un plan de ordenamiento sin acumular muchas citas internacionales.
#
# ### B.5 Colaboración
#
# La coautoría es una aproximación imperfecta a la colaboración: hay colaboración sin coautoría (asesoría, uso compartido de equipos) y coautoría sin colaboración real (firmas honoríficas) [@katz1997]. Aun así, es la medida más usada porque se puede contar a escala.
#
# ## C. Laboratorio
#
# **Pregunta.** ¿Se cumplen las leyes de Lotka y Bradford en la GRD de cada país, y cómo cambia el orden de los países y de las instituciones colombianas según el indicador?
#
# ### C.1 Ley de Lotka por país

# %%
filas, curvas = [], []
for iso, nombre in PAISES.items():
    k = autorias[autorias.pais == iso].groupby("author_id").work_id.nunique().values
    ajuste = powerlaw.Fit(k, discrete=True, xmin=1, verbose=False)
    R, p = ajuste.distribution_compare("power_law", "lognormal")
    filas.append({"país": nombre, "autores": len(k), "% con 1 obra": round((k == 1).mean() * 100, 1),
                  "máximo de obras": k.max(), "α (Lotka)": round(ajuste.power_law.alpha, 2),
                  "error α": round(ajuste.power_law.sigma, 3),
                  "R (potencia vs lognormal)": round(R, 1), "p": round(p, 4)})
    frec = pd.Series(k).value_counts().sort_index()
    curvas.append(pd.DataFrame({"obras": frec.index, "autores": frec.values, "país": nombre}))
lotka = pd.DataFrame(filas).set_index("país")
lotka

# %%
fig = px.line(pd.concat(curvas), x="obras", y="autores", color="país", markers=True, log_x=True, log_y=True,
              color_discrete_map=COLOR_PAIS_NOMBRE,
              labels={"obras": "Obras por autor (escala log)", "autores": "Número de autores (escala log)", "país": ""},
              title="Productividad de autores en GRD: casi rectas en escala log-log, como predice Lotka")
nota(fig, "Autores con afiliación en cada país; conteo completo. Fuente: OpenAlex (CC0).")
fig.show()

# %% [markdown]
# Los exponentes quedan entre 2,2 (Chile) y 2,6 (Colombia y Perú), por encima del valor clásico de 2: en GRD la productividad está **más concentrada en autores ocasionales** que en los datos de Lotka (química y física de principios del siglo XX), algo esperable en un tema transversal donde muchos autores publican una sola vez desde otra disciplina. La comparación con la lognormal (R negativo y p pequeño) indica que la lognormal ajusta mejor que la ley de potencia pura, como ocurre en muchos datos empíricos [@clauset2009]. La «ley» es una regularidad aproximada, no una ley física.
#
# ### C.2 Ley de Bradford

# %%
rev = obras.revista.dropna().value_counts()
acum = rev.cumsum() / rev.sum()
zona = pd.cut(acum, [0, 1 / 3, 2 / 3, 1.0001], labels=["Zona 1 (núcleo)", "Zona 2", "Zona 3"])
bradford = pd.DataFrame({"revistas": zona.value_counts().sort_index(),
                         "artículos": rev.groupby(zona, observed=True).sum()})
bradford["multiplicador"] = (bradford.revistas / bradford.revistas.shift()).round(1)
nucleo = rev[zona == "Zona 1 (núcleo)"]
verificar(abs(bradford.artículos.iloc[0] / rev.sum() - 1 / 3) < 0.05, "la zona 1 reúne cerca de un tercio de los artículos")
bradford

# %%
nucleo.head(10).rename("artículos").to_frame()

# %% [markdown]
# Un tercio de los artículos de GRD se concentra en 79 revistas, el segundo tercio en 443 y el último se dispersa en 3.780. Los multiplicadores entre zonas (5,6 y 8,5) no son constantes, como pediría la ley en su forma ideal, pero el patrón de núcleo y dispersión es claro. El núcleo mezcla revistas de geociencias, de ambiente y megarrevistas de acceso abierto (*Water*, *Sustainability*, *Scientific Reports*), además de una revista brasileña de geografía física. Para una política de suscripciones o de vigilancia tecnológica, el núcleo define dónde mirar primero.
#
# ### C.3 Crecimiento (Price)

# %%
anual = obra_pais.merge(obras[["work_id", "anio"]], on="work_id").groupby(["nombre", "anio"]).size().rename("obras").reset_index()
crec = []
for nombre, g in anual.groupby("nombre"):
    b = stats.linregress(g.anio, np.log(g.obras))
    crec.append({"país": nombre, "tasa anual (%)": round((np.exp(b.slope) - 1) * 100, 1),
                 "duplicación (años)": round(np.log(2) / b.slope, 1) if b.slope > 0 else None, "R²": round(b.rvalue ** 2, 2)})
pd.DataFrame(crec).set_index("país").sort_values("tasa anual (%)", ascending=False)

# %% [markdown]
# Todos los países crecen. Perú duplica su producción en GRD en menos de cinco años, Brasil en siete y Colombia y Chile en unos nueve; Argentina crece más despacio y con una tendencia menos regular (R² = 0,72). Parte del crecimiento es real y parte es de cobertura: las fuentes indexan cada año más revistas. Por eso las comparaciones entre años se hacen mejor con proporciones (participación de un país en el total) que con conteos.
#
# ### C.4 Ventaja acumulativa: concentración de las citas

# %%
def gini(x):
    x = np.sort(np.asarray(x, dtype=float)); n = len(x)
    return (2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum())

conc = []
for nombre, g in obra_pais.merge(obras[["work_id", "citas"]], on="work_id").groupby("nombre"):
    c = g.citas.sort_values(ascending=False)
    conc.append({"país": nombre, "Gini de las citas": round(gini(c), 2),
                 "% de citas del 10 % más citado": round(c.head(max(1, len(c) // 10)).sum() / c.sum() * 100, 1),
                 "% de obras sin citas": round((c == 0).mean() * 100, 1),
                 "media de citas": round(c.mean(), 1), "mediana de citas": c.median()})
pd.DataFrame(conc).set_index("país")

# %% [markdown]
# En todos los países el 10 % de obras más citadas recibe entre el 48 % y el 57 % de las citas, y la media duplica o casi triplica la mediana. Así se ve la ventaja acumulativa en los datos y es la razón de los indicadores robustos de la sección siguiente.
#
# ### C.5 Perfil de indicadores por país

# %%
au = autorias.dropna(subset=["pais"])
frac = (au.groupby(["work_id", "pais"]).size() / au.groupby("work_id").size()).rename("fraccion").reset_index()
paises_obra = au.groupby("work_id").pais.nunique()
op = obra_pais.merge(obras[["work_id", "citas", "fwci", "top10", "acceso_abierto"]], on="work_id") \
              .merge(frac, on=["work_id", "pais"], how="left")
op["internacional"] = op.work_id.map(paises_obra).fillna(1) > 1

def h_index(c):
    c = np.sort(np.asarray(c))[::-1]
    return int((c >= np.arange(1, len(c) + 1)).sum())

def ic_proporcion(x, n_boot=1000, semilla=0):
    rng = np.random.default_rng(semilla); x = np.asarray(x, dtype=float)
    b = rng.choice(x, size=(n_boot, len(x)), replace=True).mean(axis=1)
    return np.percentile(b, [2.5, 97.5]) * 100

perfil = []
for nombre, g in op.groupby("nombre"):
    lo, hi = ic_proporcion(g.top10)
    perfil.append({"país": nombre, "P completo": len(g), "P fraccionado": round(g.fraccion.sum(), 1),
                   "citas": g.citas.sum(), "índice h": h_index(g.citas),
                   "MNCS (media FWCI)": round(g.fwci.mean(), 2), "mediana FWCI": round(g.fwci.median(), 2),
                   "PP top 10 %": round(g.top10.mean() * 100, 1), "IC 95 %": f"{lo:.1f}–{hi:.1f}",
                   "% colaboración internacional": round(g.internacional.mean() * 100, 1),
                   "% acceso abierto": round(g.acceso_abierto.mean() * 100, 1)})
perfil = pd.DataFrame(perfil).set_index("país").sort_values("P completo", ascending=False)
perfil.to_csv(SAL / "perfil_paises_grd.csv")
verificar(np.allclose(frac.groupby("work_id").fraccion.sum(), 1),
          "en cada obra, las fracciones de todos los países suman 1 (el resto va a países fuera de los seis)")
perfil

# %%
rk = perfil[["P completo", "P fraccionado", "índice h", "MNCS (media FWCI)", "PP top 10 %", "% colaboración internacional"]] \
    .rank(ascending=False).astype(int)
rk

# %% [markdown]
# El orden depende del indicador. Brasil encabeza los indicadores de tamaño (P y *h*) pero es cuarto en impacto normalizado; Chile es tercero en tamaño y primero en MNCS y PP top 10 %; Colombia es quinta en tamaño y tercera en impacto. La diferencia entre conteo completo y fraccionado mide cuánto depende la producción de la colaboración: Perú y Chile retienen apenas la mitad de sus obras al fraccionar. Y el orden por colaboración internacional coincide casi exactamente con el orden por impacto (Chile, Perú y Colombia en los tres primeros puestos de ambos), lo que obliga a preguntar de quién es ese impacto: parte de las citas llegan por los socios extranjeros, en especial de Estados Unidos y España. Los intervalos de confianza del PP top 10 % muestran qué diferencias son reales: si dos intervalos se superponen mucho, el ranking entre esos países no es concluyente.
#
# ### C.6 Instituciones colombianas: el ranking depende del indicador

# %%
inst = (autorias[autorias.pais == "CO"].dropna(subset=["institucion"])
        .merge(frac[frac.pais == "CO"], on="work_id")
        .merge(obras[["work_id", "fwci", "top10"]], on="work_id"))
# fracción de la obra para la institución = fracción de Colombia ÷ instituciones colombianas en la obra
n_inst = inst.groupby("work_id").institucion.nunique()
inst = inst.drop_duplicates(["work_id", "institucion"])
inst["frac_inst"] = inst.fraccion / inst.work_id.map(n_inst)
tabla = inst.groupby("institucion").agg(P=("work_id", "nunique"), P_frac=("frac_inst", "sum"),
                                       MNCS=("fwci", "mean"), PPtop10=("top10", "mean"))
tabla = tabla[tabla.P >= 20].copy()
tabla["PPtop10"] *= 100
ranks = tabla.rank(ascending=False).astype(int).add_prefix("puesto_")
inst_tabla = tabla.round(2).join(ranks).sort_values("P", ascending=False)
inst_tabla

# %%
spearman = tabla.corr(method="spearman").round(2)
spearman

# %% [markdown]
# Con solo cuatro indicadores, las instituciones colombianas con al menos 20 obras cambian mucho de puesto. P y P fraccionado ordenan casi igual (correlación de Spearman 0,92), pero el orden por impacto normalizado no tiene relación con el de tamaño (correlación cercana a cero). Instituciones con pocas obras y gran colaboración internacional, como el Centro Internacional de Agricultura Tropical o la Universidad del Rosario, tienen MNCS de 5 a 6, el triple que la Universidad Nacional, que es la más productiva; con 30 a 60 obras, unas pocas muy citadas bastan para moverlas al primer puesto. Es la falsa precisión contra la que advierte el Manifiesto de Leiden: un ranking sin intervalos y sin contexto sobre el tipo de institución (universidad, servicio geológico, centro internacional) no sirve para decidir.
#
# ### C.7 Colaboración internacional en el tiempo

# %%
col = op.merge(obras[["work_id", "anio"]], on="work_id").groupby(["nombre", "anio"]).internacional.mean().mul(100).reset_index()
fig = px.line(col, x="anio", y="internacional", color="nombre", markers=True, color_discrete_map=COLOR_PAIS_NOMBRE,
              labels={"anio": "Año", "internacional": "% de obras con autores de más de un país", "nombre": ""},
              title="Colaboración internacional en la investigación sobre GRD")
nota(fig, "Obra internacional: autorías con instituciones de al menos dos países. Fuente: OpenAlex (CC0).")
fig.show()

# %%
socios = (autorias[autorias.work_id.isin(obra_pais.loc[obra_pais.pais == "CO", "work_id"])]
          .dropna(subset=["pais"]).query("pais != 'CO'").drop_duplicates(["work_id", "pais"])
          .pais.value_counts().head(10).rename("obras con Colombia").to_frame())
socios

# %% [markdown]
# ### C.8 bibliometrix y Biblioshiny
#
# El paquete de R **bibliometrix** [@aria2017] reúne en un solo flujo las leyes y los indicadores de este módulo (`bradford()`, `lotka()`, `Hindex()`) y las redes del Módulo 4; **Biblioshiny** es su interfaz gráfica, útil para explorar sin programar. El [cap. 9](../capitulos/09-bibliometrix-r.ipynb) lo aplica al corpus de seguridad alimentaria y documenta dos trampas con datos de OpenAlex: la conversión `oa2bibliometrix()` asigna los mismos autores a todas las filas (el libro usa una conversión propia) y algunas redes de países fallan. Los resultados de este módulo y los de bibliometrix deberían coincidir; si no, la diferencia suele estar en la definición de autor o de revista.
#
# ## D. Ejercicios
#
# 1. **Conceptual.** Redacta el párrafo de un informe que compare la producción en GRD de Colombia y Chile respetando al menos cuatro principios del Manifiesto de Leiden. Indica cuáles aplicaste.
# 2. **Computacional.** Implementa el índice *g* y calcúlalo para los seis países. ¿Cambia el orden respecto del índice *h*? Explica por qué.
# 3. **Caso colombiano.** Elige dos instituciones colombianas de la tabla C.6 con PP top 10 % parecido pero tamaños muy distintos. Calcula el intervalo de confianza de cada una y decide si la diferencia es concluyente. Revisa sus obras del 10 % más citado: ¿cuántas son de grandes consorcios internacionales?
#
# ## E. Lecturas y recursos
#
# | Tipo | Recurso |
# |---|---|
# | Revisión | @waltman2016, la referencia para elegir indicadores de impacto |
# | Revisión | @bornmann2008, qué miden las citas según los estudios de motivos de citación |
# | Artículo | @aksnes2019, citas, indicadores y calidad de la investigación |
# | Artículo | @clauset2009, cómo ajustar y comprobar leyes de potencia |
# | Principios | @hicks2015, @dora2013, @coara2022, @wilsdon2015 |
# | Diapositivas | Torres-Salinas, D. y Robinson-García, N. (2019). *Journal impact measures: the Impact factor*. ESSS. [doi:10.5281/zenodo.3337938](https://doi.org/10.5281/zenodo.3337938) |
# | Diapositivas | Torres-Salinas, D. (2018). *Bibliometrics in practice: how to generate reports for institutions*. ESSS. [doi:10.5281/zenodo.1321135](https://doi.org/10.5281/zenodo.1321135) |
# | Diapositivas | Delgado-Vázquez, Á. M. (2025). *Responsible Metrics and their Application in Spain*. ESSS. [doi:10.5281/zenodo.17172071](https://doi.org/10.5281/zenodo.17172071) |
# | Cuaderno | [openalex-api-tutorials: índice h de un autor](https://github.com/ourresearch/openalex-api-tutorials/blob/main/notebooks/authors/hirsch-index.ipynb) |
# | Software | [bibliometrix y Biblioshiny](https://www.bibliometrix.org/) |
#
# ## F. Conclusiones y puente al Módulo 4
#
# - Las leyes de Lotka y Bradford describen bien la GRD como regularidades aproximadas: pocos autores y pocas revistas concentran mucho, y la lognormal ajusta mejor que la potencia pura.
# - La ventaja acumulativa hace que la media engañe: se usan medianas, percentiles y proporciones con intervalos.
# - Las citas miden impacto científico a corto plazo, no calidad. Las teorías de la citación explican por qué.
# - El orden de países e instituciones cambia con el indicador. Un informe responsable muestra varios indicadores, su incertidumbre y su contexto.
#
# El [Módulo 4](04-redes.ipynb) pasa de contar a relacionar: quién colabora con quién y qué trabajos forman la base intelectual de la GRD.
#
# ## G. Quiz
#
# **1.** El exponente de Lotka estimado para la GRD es mayor que 2. ¿Qué significa?
# - a) Que hay más autores muy productivos que en la ley clásica
# - b) Que la productividad está más concentrada en autores ocasionales
# - c) Que los datos están mal
#
# :::{dropdown} Respuesta
# **b.** Un α mayor hace caer más rápido la frecuencia de autores con muchas obras: proporcionalmente hay más autores de una sola obra.
# :::
#
# **2.** Según Gilbert (1977), citar es sobre todo…
# - a) pagar una deuda intelectual
# - b) un recurso para persuadir a una audiencia
# - c) un error de medición
#
# :::{dropdown} Respuesta
# **b.** Es la visión constructivista. La normativa (Merton) ve la cita como reconocimiento.
# :::
#
# **3.** ¿Por qué se prefiere el PP top 10 % a la media de citas para comparar países?
# - a) Porque da cifras más altas
# - b) Porque es robusto frente a los pocos artículos con muchísimas citas y está normalizado por campo y año
# - c) Porque no necesita datos de citas
#
# :::{dropdown} Respuesta
# **b.** Las citas tienen cola pesada (ventaja acumulativa); la media la dominan unos pocos casos.
# :::
#
# **4.** Con conteo completo, ¿qué pasa con un artículo firmado por autores de cinco países?
# - a) Cuenta 1/5 para cada país
# - b) Cuenta 1 para cada país, de modo que la suma por países supera el total
# - c) No se cuenta
#
# :::{dropdown} Respuesta
# **b.** El conteo fraccionado lo repartiría según las autorías de cada país.
# :::
#
# **5.** Una agencia premia a los grupos por su número de artículos y al año siguiente los grupos parten sus resultados en más artículos. ¿Qué describe esto?
# - a) La ley de Bradford
# - b) La ley de Goodhart
# - c) El efecto Mateo
#
# :::{dropdown} Respuesta
# **b.** Cuando la medida se vuelve meta, deja de medir lo que medía.
# :::
#
# **6.** DORA pide…
# - a) no usar indicadores de revista para evaluar artículos o personas
# - b) eliminar todos los indicadores
# - c) usar solo el índice h
#
# :::{dropdown} Respuesta
# **a.** El factor de impacto describe revistas, no los artículos que publican ni a sus autores.
# :::
