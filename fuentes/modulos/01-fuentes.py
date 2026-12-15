# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Módulo 1. Fuentes de información científica y recuperación de datos"
# short_title: "M1. Fuentes y recuperación"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/modulos/01-fuentes.ipynb)
#
# Todo análisis cienciométrico hereda las decisiones de la fuente de la que sale: qué revistas indexa, en qué idiomas, cómo asigna afiliaciones y qué cuenta como «artículo». Este módulo presenta el campo, explica por qué la cita se convirtió en el dato central de la disciplina, compara las fuentes cerradas y abiertas y muestra, con la producción en gestión del riesgo de desastres (GRD) de seis países latinoamericanos, que dos fuentes nunca devuelven el mismo corpus.
#
# **Objetivos de aprendizaje.** Al terminar podrás:
# 1. Distinguir infometría, bibliometría, cienciometría y altmetría, y situar el origen del campo.
# 2. Explicar qué cubre y qué no cubre cada fuente (Web of Science, Scopus, OpenAlex, Crossref, OpenAIRE, OpenCitations).
# 3. Recuperar metadatos de forma reproducible, con caché en bruto y sin exponer credenciales.
# 4. Medir el solapamiento entre fuentes y explicar sus diferencias.
# 5. Diseñar y auditar una ecuación de búsqueda: exhaustividad frente a precisión.
#
# **Caso.** Producción científica en GRD de Colombia, comparada con Brasil, México, Chile, Argentina y Perú, 2015–2024. El corpus se construyó con una ecuación de Scopus de tres bloques traducida a OpenAlex (véase [Desastres, cap. 1](../desastres/01-pipeline-datos.ipynb)).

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
from cienciometria import PAISES, verificar
from cienciometria import abiertas
from cienciometria.consultas import DESASTRES_AMENAZAS, DESASTRES_CONTEXTO, DESASTRES_EXCLUIR_OA
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota
from cienciometria.temas import tema

T = tema("desastres")
obras = pd.read_parquet(T.procesados / "obras.parquet")
obra_pais = pd.read_parquet(T.procesados / "obra_pais.parquet")
obra_pais["nombre"] = obra_pais.pais.map(PAISES)
verificar(len(obras) == obras.work_id.nunique(), f"{len(obras):,} obras únicas en el corpus de GRD".replace(",", "."))
obra_pais.nombre.value_counts().rename("obras").to_frame()

# %% [markdown]
# ## A. El campo: de la bibliometría a la ciencia de la ciencia
#
# ### A.1 Cuatro nombres para un mismo territorio
#
# La **infometría** es el término más amplio: estudia cuantitativamente cualquier información registrada (patentes, documentos de política, páginas web). La **bibliometría** aporta las técnicas para contar publicaciones y citas; la **cienciometría** usa esas técnicas para responder preguntas sobre la ciencia como sistema social (capacidades, colaboración, financiación, efecto de las políticas); la **altmetría** amplía la mirada a la atención que la investigación recibe fuera de la academia [@hood2001; @bornmann2013; @priem2010]. En la práctica los límites son porosos: quien analiza la GRD colombiana usa técnicas bibliométricas para responder una pregunta cienciométrica.
#
# | Campo | Objeto | Pregunta típica | Ejemplo de indicador |
# |---|---|---|---|
# | Infometría | toda información registrada | ¿cómo se distribuye y fluye la información? | patentes por país (OMPI) |
# | Bibliometría | publicaciones y citas | ¿cuánto se publica, dónde, quién cita a quién? | SCImago Journal Rank |
# | Cienciometría | la ciencia como sistema | ¿qué capacidades tiene un país?, ¿qué efecto tuvo un programa? | CWTS Leiden Ranking |
# | Altmetría | atención fuera de la academia | ¿quién usa esta investigación y para qué? | menciones en política, medios y Wikipedia |
#
# Haz clic en cada zona del diagrama para ver su definición:
#
# :::{iframe} https://mromerot.github.io/cienciometria/venn-campos.html
# :class: venn venn-620
# :title: Diagrama de Venn interactivo de infometría, bibliometría, cienciometría y altmetría
# :width: 100%
# :::
#
# ### A.2 Origen
#
# Dos ideas fundan la disciplina. La primera es de Eugene Garfield, que en 1955 propuso un **índice de citas** para la ciencia: en vez de clasificar los artículos por materias asignadas por un bibliotecario, enlazarlos por las referencias que los propios autores hacen [@garfield1955]. Ese índice se volvió el *Science Citation Index* (1964), antepasado de Web of Science. La segunda es de Derek de Solla Price, que mostró que la literatura científica crecía de forma exponencial, duplicándose cada 10 a 15 años [@price1963], y que las referencias entre artículos forman una red con un **frente de investigación** de trabajos recientes muy citados entre sí [@price1965]. Garfield aportó el dato; Price, la idea de que la ciencia se puede estudiar con los métodos de la ciencia.
#
# Seis décadas después, la «ciencia de la ciencia» combina esos datos con redes, modelos estadísticos y aprendizaje automático para estudiar carreras, colaboración, novedad e impacto [@fortunato2018]. El campo pasó de contar artículos a modelar el sistema que los produce, pero su materia prima sigue siendo la misma: registros bibliográficos con sus referencias.
#
# ## B. Teoría y métodos
#
# ### B.1 La cita como dato
#
# Una referencia bibliográfica es, a la vez, un acto de comunicación del autor y un enlace en un grafo. La cienciometría usa el segundo sentido: si el artículo A cita a B, existe una arista A → B. Con millones de aristas se pueden medir impacto (citas recibidas), cercanía temática (cocitación, acoplamiento) y flujo de conocimiento entre campos o países. El [Módulo 3](03-indicadores.ipynb) discute qué significa citar; aquí basta retener que **una cita solo existe en los datos si la fuente logró enlazar la referencia con un registro**. Las referencias mal escritas, sin DOI o a obras que la fuente no indexa se pierden.
#
# Durante décadas ese grafo fue propiedad de dos empresas. La *Initiative for Open Citations* (I4OC, 2017) logró que las editoriales liberaran las referencias depositadas en Crossref, y OpenCitations publica hoy un índice abierto de citas entre DOI [@peroni2020]. OpenAlex, sucesor abierto de Microsoft Academic Graph, construye su propio grafo a partir de Crossref, PubMed, repositorios y extracción de texto [@priem2022].
#
# ### B.2 Fuentes cerradas: Web of Science y Scopus
#
# **Web of Science** (Clarivate) conserva la tradición de Garfield: un núcleo de índices de citas con revistas seleccionadas por criterios editoriales, una serie histórica larga y campos curados. **Scopus** (Elsevier, 2004) indexa más revistas, en particular de ciencias sociales y de regiones no anglófonas, y añade perfiles de autor e institución. Ambas venden licencias institucionales y limitan la redistribución de los registros. Las comparaciones muestran que Scopus cubre más revistas que Web of Science y que ambas subrepresentan las ciencias sociales, las humanidades y las revistas que no publican en inglés [@mongeon2016]. Este libro no tiene acceso a la API de Web of Science, así que la describe sin usarla; con Scopus se trabaja en el [cap. 3 de desastres](../desastres/03-scopus.ipynb), que solo publica agregados porque la licencia no permite difundir los registros.
#
# ### B.3 Fuentes abiertas: OpenAlex, Crossref y OpenAIRE
#
# | Fuente | Qué es | Identificadores | Acceso | Fortaleza | Límite |
# |---|---|---|---|---|---|
# | **OpenAlex** [@priem2022] | índice completo de obras, autores, instituciones, revistas, temas y financiadores | DOI, ORCID, ROR, ISSN | API gratuita (clave con cuota diaria) y volcado completo CC0 | cobertura amplia, incluido el acceso abierto diamante latinoamericano | afiliaciones y temas asignados de forma automática |
# | **Crossref** [@hendricks2020] | registro de DOI que alimentan las propias editoriales | DOI | API pública sin clave | metadatos de origen (lo que declara la editorial) | solo obras con DOI de Crossref; resúmenes y referencias opcionales |
# | **OpenAIRE Graph** | infraestructura europea que enlaza publicaciones, datos, software, proyectos y financiadores | DOI, identificadores de proyecto | API pública | vínculos con proyectos de la UE y repositorios | centrada en Europa |
# | **OpenCitations** [@peroni2020] | índice abierto de citas entre DOI | OCI, DOI | API pública | citas abiertas y reutilizables (CC0) | solo citas que las editoriales depositaron |
#
# El cliente del libro guarda cada respuesta tal cual llega en `datos/crudos/` antes de transformarla. Si el archivo existe, no se vuelve a llamar a la API: el análisis se puede rehacer sin conexión y otro analista puede auditar exactamente qué devolvió la fuente. La clave de OpenAlex se lee de una variable de entorno o de un archivo fuera del repositorio, nunca del cuaderno. El patrón sigue los tutoriales oficiales de OpenAlex ([openalex-api-tutorials](https://github.com/ourresearch/openalex-api-tutorials)) y los cuadernos de la VU Amsterdam para OpenAlex y OpenAIRE ([open-bibliometrics-codebooks](https://github.com/ubvu/open-bibliometrics-codebooks)).
#
# :::{admonition} Una API que cambia
# :class: warning
# El endpoint de relaciones de OpenAIRE (`/graph/v1/researchProducts/links`), que el cuaderno de la VU usa para enlazar publicaciones con datos y software, respondía con error (405 en v1 y 404 en v2) al escribir este módulo (diciembre de 2026). Las API cambian: por eso se guarda la respuesta en bruto y se anota la fecha de cada consulta.
# :::
#
# ### B.4 Epistemología de las fuentes: idioma, disciplina y Sur Global
#
# Una fuente no es un espejo de la ciencia sino una selección. Los índices de citas privilegian las revistas en inglés: incluso dentro de Web of Science, los artículos en otros idiomas reciben menos citas y su inclusión rebaja el impacto aparente de países como Francia o Alemania [@vanleeuwen2001]. Para América Latina el problema es mayor, porque buena parte de su producción circula en revistas regionales indexadas en SciELO, Redalyc o Latindex. Publicar en esas revistas no es un déficit: cumple funciones de formación, de puente entre conocimiento local e internacional y de atención a problemas locales que las revistas centrales no recogen [@chavarro2017]. OpenAlex cubre mejor esa producción, pero su clasificación de idioma tiene errores y sus metadatos son menos completos fuera del inglés [@cespedes2025].
#
# Para la GRD esto importa: los informes técnicos, los planes municipales y los artículos en revistas nacionales de ingeniería forman parte del conocimiento del riesgo y casi nunca aparecen en los índices de citas.
#
# ### B.5 Comparar fuentes
#
# Las grandes comparaciones coinciden en tres cosas [@martinmartin2021; @visser2021]: (1) Google Scholar encuentra más documentos que cualquier otra fuente, pero no es reproducible ni permite descargas masivas; (2) Scopus cubre más que Web of Science, y Dimensions y OpenAlex más que ambas; (3) ninguna fuente contiene a las demás, y las diferencias cambian por disciplina y por tipo de documento. La elección depende de la pregunta: para comparar países conviene una fuente amplia y abierta que se pueda redistribuir; para evaluar revistas, una curada; para estudiar la influencia en política, una que indexe documentos de política (Overton, [cap. 5](../capitulos/05-ciencia-politica.ipynb)).
#
# :::{admonition} Google Scholar en un análisis profesional
# :class: note
# Google Scholar sirve para **comprobar cobertura** (¿falta literatura gris importante?) y para perfiles individuales, pero no como fuente de un análisis masivo: no hay API, los términos de uso prohíben la extracción automática y los conteos no son reproducibles. La práctica aceptada es exportar búsquedas acotadas con *Publish or Perish* y declarar la fuente y la fecha.
# :::
#
# :::{seealso} Lectura complementaria: bases de datos con inteligencia artificial
# [Bases de datos con IA](https://mromerot.github.io/ciencia-tecnologia/bases-datos-ia) compara Scopus, Web of Science, Dimensions, OpenAlex, Semantic Scholar, The Lens y las bases latinoamericanas (SciELO, Redalyc, Latindex, Dialnet) según su búsqueda con IA, su API, su servidor MCP y su costo.
# :::
#
# ### B.6 Diseño de la consulta
#
# Una ecuación de búsqueda es un instrumento de medición. Su **exhaustividad** (qué parte de lo relevante recupera) y su **precisión** (qué parte de lo recuperado es relevante) se compensan: añadir términos sube la primera y baja la segunda. La consulta de GRD tiene tres bloques: amenazas, contexto de riesgo y exclusiones.

# %%
bloques = pd.DataFrame({
    "bloque": ["1. Amenazas (OR)", "2. Contexto de riesgo (OR)", "3. Exclusiones (AND NOT)"],
    "términos": [len(DESASTRES_AMENAZAS), len(DESASTRES_CONTEXTO), len(DESASTRES_EXCLUIR_OA)],
    "ejemplos": [", ".join(DESASTRES_AMENAZAS[:5]), ", ".join(DESASTRES_CONTEXTO[:4]), ", ".join(DESASTRES_EXCLUIR_OA[:5])],
})
bloques

# %% [markdown]
# La traducción entre motores no es neutra. Scopus busca en título, resumen y palabras clave (`TITLE-ABS-KEY`) y admite comodines; OpenAlex busca en título y resumen, y solo acepta comodines en su modo exacto, sin reducción a la raíz de las palabras. Además, una consulta de este tamaño pasa el límite de cinco segundos de OpenAlex, que entonces devuelve resultados **incompletos sin dar error** (`meta.timed_out`): por eso el corpus se descargó país por país y año por año, comprobando esa marca.
#
# ## C. Laboratorio: ¿qué encuentra cada fuente?
#
# **Pregunta.** ¿Cuánta producción en GRD de los seis países encuentra cada fuente y en qué no coinciden?
#
# **Datos de entrada.** El corpus de OpenAlex (`datos/procesados/desastres/`), los agregados de Scopus del [cap. 3 de desastres](../desastres/03-scopus.ipynb) y consultas nuevas a Crossref, OpenAIRE y OpenCitations para una muestra de obras colombianas.
#
# ### C.1 OpenAlex frente a Scopus por país

# %%
scopus = pd.read_csv(T.salidas / "scopus_conteos.csv")
oa = (obra_pais.merge(obras[["work_id", "anio"]], on="work_id")
      .groupby(["pais", "anio"]).size().rename("openalex").reset_index())
comp = oa.merge(scopus, on=["pais", "anio"], how="outer").fillna(0)
tot = comp.groupby("pais")[["openalex", "scopus"]].sum()
tot["razón OpenAlex/Scopus"] = (tot.openalex / tot.scopus).round(2)
tot.index = tot.index.map(PAISES)
verificar(set(tot.index) == set(PAISES.values()), "los seis países tienen conteo en ambas fuentes")
tot.sort_values("openalex", ascending=False)

# %%
comp["nombre"] = comp.pais.map(PAISES)
comp["razón"] = comp.openalex / comp.scopus
fig = px.line(comp, x="anio", y="razón", color="nombre", markers=True, color_discrete_map=COLOR_PAIS_NOMBRE,
              labels={"anio": "Año", "razón": "Artículos OpenAlex ÷ artículos Scopus", "nombre": ""},
              title="OpenAlex encuentra más artículos de GRD que Scopus, en todos los países y años")
fig.add_hline(y=1, line_dash="dot", line_color="#999")
nota(fig, "Misma ecuación de búsqueda en ambas fuentes. Fuente: OpenAlex (CC0) y Scopus (solo conteos agregados).")
fig.show()

# %% [markdown]
# La razón es mayor que 1 en los 60 pares país–año (entre 1,08 para Chile en 2019 y más de 1,5 para Perú y Brasil): con la misma ecuación, OpenAlex recupera entre un 19 % y un 56 % más artículos. Pero un conteo mayor no dice que una fuente contenga a la otra. Para Colombia, el cruce por DOI (hecho en el [cap. 3 de desastres](../desastres/03-scopus.ipynb)) muestra el solapamiento real:

# %%
solap = pd.read_csv(T.salidas / "scopus_solapamiento_CO.csv", index_col=0)
motivos = pd.read_csv(T.salidas / "scopus_motivos_faltantes_CO.csv", index_col=0)
display(solap)
motivos

# %% [markdown]
# Solo la mitad de los DOI coincide (índice de Jaccard de 0,48). De los artículos que solo aparecen en Scopus, casi todos **sí están en OpenAlex**: faltan por cómo se recuperaron, no por cobertura. Lo más frecuente es que el registro exista pero no coincida con la consulta, porque Scopus busca también en las palabras clave de autor e indexadas. Le siguen los registros sin afiliación colombiana en OpenAlex y los que no tienen resumen. Es decir, **la diferencia entre fuentes es sobre todo una diferencia de metadatos**, y eso es lo que trata el [Módulo 2](02-limpieza.ipynb).
#
# ### C.2 Crossref, OpenAIRE y OpenCitations para una muestra colombiana
#
# Se toma una muestra aleatoria (semilla fija) de 150 artículos colombianos con DOI y se consulta cada uno en las tres fuentes abiertas. La primera ejecución tarda unos minutos; después todo sale de la caché.

# %%
co = obras[obras.work_id.isin(obra_pais.loc[obra_pais.pais == "CO", "work_id"]) & obras.doi.notna()]
muestra = co.sample(150, random_state=42)[["work_id", "doi", "anio", "n_referencias", "citas", "resumen"]].copy()
muestra["doi_n"] = muestra.doi.map(abiertas.doi_normalizado)

def consultar(fila):
    cr = abiertas.crossref_obra(fila.doi_n)
    oaire = abiertas.openaire_obra(fila.doi_n)
    oc = abiertas.opencitations(fila.doi_n, "references")
    return pd.Series({
        "en_crossref": cr is not None,
        "crossref_refs_declaradas": (cr or {}).get("reference-count"),
        "crossref_refs_abiertas": len((cr or {}).get("reference") or []),
        "crossref_con_resumen": bool((cr or {}).get("abstract")),
        "crossref_citas": (cr or {}).get("is-referenced-by-count"),
        "en_openaire": oaire is not None,
        "opencitations_refs": len(oc),
    })

res = pd.concat([muestra, muestra.apply(consultar, axis=1)], axis=1)
verificar(len(res) == 150, "150 DOI consultados en Crossref, OpenAIRE y OpenCitations")

# %%
resumen_fuentes = pd.Series({
    "Encontrados en Crossref (%)": res.en_crossref.mean() * 100,
    "Encontrados en OpenAIRE (%)": res.en_openaire.mean() * 100,
    "Con resumen en Crossref (%)": res.crossref_con_resumen.mean() * 100,
    "Con resumen en OpenAlex (%)": (res.resumen.fillna("").str.len() > 50).mean() * 100,
    "Referencias: mediana OpenAlex": res.n_referencias.median(),
    "Referencias: mediana Crossref (declaradas)": res.crossref_refs_declaradas.median(),
    "Referencias: mediana Crossref (abiertas)": res.crossref_refs_abiertas.median(),
    "Referencias: mediana OpenCitations": res.opencitations_refs.median(),
    "Citas: mediana OpenAlex": res.citas.median(),
    "Citas: mediana Crossref": res.crossref_citas.median(),
}).round(1).rename("valor").to_frame()
resumen_fuentes

# %%
largo = res.melt(id_vars="work_id", value_vars=["n_referencias", "crossref_refs_abiertas", "opencitations_refs"],
                 var_name="fuente", value_name="referencias")
largo["fuente"] = largo.fuente.map({"n_referencias": "OpenAlex", "crossref_refs_abiertas": "Crossref (abiertas)",
                                    "opencitations_refs": "OpenCitations"})
fig = px.box(largo, x="fuente", y="referencias", points="all", color="fuente",
             labels={"fuente": "", "referencias": "Referencias enlazadas por artículo"},
             title="La misma obra tiene distinto número de referencias según la fuente")
fig.update_layout(showlegend=False)
nota(fig, "Muestra aleatoria de 150 artículos colombianos de GRD con DOI (semilla 42).")
fig.show()

# %% [markdown]
# Tres lecturas. Primero, los 150 DOI están en Crossref, que es donde se registran, y también en OpenAIRE, pese a su foco europeo: para obras con DOI, la cobertura de las fuentes abiertas no es el problema. Segundo, **el resumen depende de lo que deposite la editorial**: Crossref tiene resumen para menos de la mitad de la muestra y OpenAlex, que lo completa con otras fuentes, para cerca de tres de cada cuatro. Tercero, el número de referencias cambia con la fuente: la editorial declara en Crossref una mediana de 45 referencias, OpenAlex logra enlazar 36 con registros propios y OpenCitations 29, porque solo cuenta las que apuntan a otro DOI. Las citas recibidas también difieren (mediana de 11,5 en OpenAlex y 7 en Crossref, que solo cuenta citas desde obras con DOI de Crossref). Cualquier indicador de citas hereda estas diferencias.
#
# ### C.3 Idioma

# %%
idi = (obra_pais.merge(obras[["work_id", "idioma"]], on="work_id")
       .assign(idioma=lambda d: d.idioma.where(d.idioma.isin(["en", "es", "pt"]), "otro"))
       .pivot_table(index="nombre", columns="idioma", values="work_id", aggfunc="count", fill_value=0))
idi_pct = (idi.div(idi.sum(axis=1), axis=0) * 100).round(1).sort_values("en")
idi_pct

# %% [markdown]
# El inglés domina, pero no por igual: los países con revistas nacionales fuertes en su idioma conservan una parte visible de su producción en español o portugués. Esa parte es justamente la que una fuente centrada en el inglés dejaría fuera.
#
# ### C.4 Precisión de la consulta
#
# Una forma barata de auditar la precisión es mirar los temas que la fuente asigna a cada obra. Si la ecuación de GRD trae artículos de geoquímica o tectónica, ¿son estudios de amenaza o petrología sin relación con el riesgo?

# %%
geo = obras.tema_principal.fillna("").str.contains("Geochem|Geological|tectonic|Geochronology", case=False)
prec = (obra_pais.merge(obras.assign(geo=geo)[["work_id", "geo"]], on="work_id")
        .groupby("nombre").geo.mean().mul(100).round(1).rename("% en temas geológicos o geoquímicos")
        .sort_values(ascending=False).to_frame())
ejemplos = obras.loc[geo & obras.titulo.str.contains("zircon|magma|petrogen|geochronolog", case=False, na=False),
                     ["titulo", "anio", "tema_principal"]].head(5)
display(prec)
ejemplos

# %% [markdown]
# Una parte del corpus está en temas geológicos. Muchos de esos artículos son legítimos (sismicidad, volcanes activos, deslizamientos), pero otros, como la datación de circones o la petrogénesis, entran porque mencionan una amenaza («volcanic», «earthquake») junto a un término del bloque de contexto. La solución no es borrar a mano sino **medir la precisión con una muestra revisada** y, si hace falta, añadir exclusiones al bloque 3. El ejercicio 2 lo propone.
#
# ## D. Ejercicios
#
# 1. **Conceptual.** Una fundación quiere saber qué universidades colombianas «lideran» la investigación en GRD. Explica qué preguntas no podría responder si usara solo Web of Science y qué tipo de producción quedaría invisible.
# 2. **Computacional.** Toma 100 artículos al azar del corpus colombiano clasificados en temas geológicos, márcalos a mano como «riesgo» o «no riesgo» y estima la precisión de la consulta con su intervalo de confianza (binomial). Propón tres términos de exclusión y mide cuántos artículos de la muestra eliminarían, distinguiendo los correctos de los incorrectos.
# 3. **Caso colombiano.** Elige una universidad colombiana con revista propia indexada en SciELO. Recupera con OpenAlex los artículos de esa revista sobre amenazas (filtro `primary_location.source.id`) y comprueba cuántos aparecen en el corpus. ¿Qué parte de la producción local se pierde con la consulta?
#
# ## E. Lecturas y recursos
#
# | Tipo | Recurso |
# |---|---|
# | Artículo | @visser2021, la comparación más amplia de fuentes bibliográficas |
# | Artículo | @martinmartin2021, cobertura por citas en seis fuentes, incluido Google Scholar |
# | Artículo | @cespedes2025, cobertura lingüística de OpenAlex |
# | Artículo | @chavarro2017, por qué se publica en revistas no centrales |
# | Diapositivas | González-Salmón, E. (2026). *Introduction to Bibliometric Data Sources*. ESSS. [doi:10.5281/zenodo.22256084](https://doi.org/10.5281/zenodo.22256084) |
# | Diapositivas | Robinson-García, N. (2022). *Open and free data sources*. ESSS. [doi:10.5281/zenodo.7095736](https://doi.org/10.5281/zenodo.7095736) |
# | Documentación | [OpenAlex](https://docs.openalex.org), [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/), [OpenAIRE Graph API](https://graph.openaire.eu/docs/apis/graph-api/), [OpenCitations](https://opencitations.net/index/api/v2) |
# | Cuadernos | [openalex-api-tutorials](https://github.com/ourresearch/openalex-api-tutorials) (oficial), [open-bibliometrics-codebooks](https://github.com/ubvu/open-bibliometrics-codebooks) (VU Amsterdam) |
# | Declaración | [Iniciativa de Barcelona sobre información de investigación abierta](https://barcelona-declaration.org/) (2024) |
#
# ## F. Conclusiones y puente al Módulo 2
#
# - Ninguna fuente es completa. Con la misma ecuación, OpenAlex encuentra más artículos de GRD que Scopus en los seis países, pero solo la mitad de los DOI coincide.
# - La mayor parte de la diferencia viene de los **metadatos** (palabras clave, afiliaciones, resúmenes), no de la cobertura de revistas.
# - Las fuentes abiertas permiten publicar el corpus y el método; las cerradas solo agregados.
# - El idioma y la región sesgan lo que se ve; declarar la fuente y la fecha es parte del resultado.
# - Una ecuación de búsqueda es un instrumento con errores medibles: se audita con muestras revisadas.
#
# El [Módulo 2](02-limpieza.ipynb) toma el corpus recuperado y mide sus errores: resúmenes vacíos, autores partidos en varios identificadores, instituciones con nombres distintos.
#
# ## G. Quiz
#
# **1.** ¿Qué aportó Garfield (1955) a la cienciometría?
# - a) La ley de dispersión de las revistas
# - b) La idea de indexar la literatura por las citas que hacen los autores
# - c) El índice *h*
#
# :::{dropdown} Respuesta
# **b.** El índice de citas enlaza documentos por sus referencias, sin depender de materias asignadas por terceros. La dispersión es de Bradford (1934) y el índice *h* de Hirsch (2005).
# :::
#
# **2.** Con la misma ecuación, OpenAlex encuentra más artículos colombianos de GRD que Scopus. ¿Qué se puede concluir?
# - a) Que OpenAlex contiene todo lo que hay en Scopus
# - b) Nada sobre la inclusión: hay que cruzar los registros por un identificador
# - c) Que Scopus tiene peor calidad
#
# :::{dropdown} Respuesta
# **b.** Un conteo mayor no implica inclusión. El cruce por DOI muestra que solo la mitad coincide y que cada fuente tiene registros propios.
# :::
#
# **3.** Un artículo está en OpenAlex pero no aparece en el corpus. ¿Cuál es la causa más frecuente según el laboratorio?
# - a) La revista no está indexada
# - b) El registro existe, pero sus metadatos no coinciden con la consulta o le falta la afiliación
# - c) El artículo se retractó
#
# :::{dropdown} Respuesta
# **b.** La mayoría de los «faltantes» están en OpenAlex: no coinciden con la consulta (Scopus busca también en palabras clave), no tienen afiliación colombiana o no tienen resumen.
# :::
#
# **4.** ¿Por qué OpenCitations puede registrar menos referencias que OpenAlex para el mismo artículo?
# - a) Porque solo incluye las referencias que la editorial depositó en abierto y que se enlazan a otro DOI
# - b) Porque solo cubre artículos europeos
# - c) Porque cuenta solo citas recibidas
#
# :::{dropdown} Respuesta
# **a.** OpenCitations depende de las referencias abiertas en Crossref y de que cada referencia tenga un DOI enlazable.
# :::
#
# **5.** OpenAlex responde con `meta.timed_out = true`. ¿Qué significa?
# - a) Que la clave expiró
# - b) Que la consulta superó el tiempo límite y los resultados pueden estar incompletos, aunque la respuesta no da error
# - c) Que no hay resultados
#
# :::{dropdown} Respuesta
# **b.** Es un fallo silencioso: la respuesta llega con código 200. Por eso el corpus se descargó por país y año y se comprobó esa marca.
# :::
#
# **6.** Publicar en una revista regional indexada en SciELO…
# - a) es siempre una señal de baja calidad
# - b) puede cumplir funciones de formación, puente y atención a problemas locales
# - c) impide que el artículo aparezca en OpenAlex
#
# :::{dropdown} Respuesta
# **b.** Chavarro, Tang y Ràfols (2017) documentan esas funciones. OpenAlex indexa muchas de esas revistas.
# :::
