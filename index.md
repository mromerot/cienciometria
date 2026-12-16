---
title: Infometría, cienciometría y bibliometría para CTI
short_title: Presentación
---

:::{iframe} red-citas.html
:class: banner-red
:title: Banner animado: red de citas entre artículos de seis países
:width: 100%
:::

Este libro es un **cuaderno de entrenamiento**. Cada capítulo es un cuaderno Jupyter (`.ipynb`) que se ejecuta de principio a fin con datos reales y abiertos, produce resultados verificables y termina con ejercicios. El libro está organizado en **flujos de trabajo por tema**: la misma secuencia de cuadernos (de la descarga de datos a los indicadores, las redes, el texto y la política) se aplica a temas distintos, y cada tema responde su propia pregunta de política científica. Se desarrollan dos preguntas:

> **1. Sobre la producción científica de América Latina en seguridad alimentaria e innovación agrícola: qué tipo es, con quién se produce, qué impacto tiene y cuánto llega a los documentos de política.**

> **2. Sobre la producción científica de América Latina en gestión del riesgo de desastres: qué tipo es, con quién se produce, qué impacto tiene y cuánto llega a los documentos de política.**

En los dos temas el estudio de caso es **Colombia**, y se compara con Brasil, México, Argentina, Chile y Perú (2015–2024). En seguridad alimentaria, los documentos de política son los informes insignia de la **FAO** (SOFI, SOFA, SOFO, SOFIA y sus ediciones regionales). El flujo de seguridad alimentaria está completo, con un capítulo de prospectiva. El de desastres tiene listos tres capítulos (D1–D3) y su propia sección de prospectiva científica computacional, y la teoría de los cinco módulos usa su corpus como caso.

## Para quién es este libro

Este es un libro para el entrenamiento de dos roles de análisis de ciencia, tecnología e innovación (CTI), aplicados primero a sistemas agroalimentarios y después a otros temas:

- **Analista de políticas de CTI.** Analiza procesos de política de CTI y su **atribución**, es decir, documenta vínculos entre productos científicos y cambios de política.
- **Analista de datos, macrodatos e IA para CTI.** Hace bibliometría y cienciometría a gran escala, vínculos ciencia–política (Overton), altmetría, *pipelines*, NLP y aprendizaje automático, y tableros.

A continuación encontrarás el contenido del libro y la relación de cada capítulo con cada rol: el pie de cada tarjeta dice si sirve sobre todo al análisis de políticas, al de datos o a ambos.

## Introducción

::::{grid} 1 2 2 3

:::{card} Introducción
:link: introduccion/00-introduccion.md
:footer: Empieza aquí

Conexión con el sistema de conocimiento, objetivos, público y qué saber antes de empezar.
:::

::::

## Cienciometría computacional: teoría y métodos

Cinco módulos de teoría y método con un caso común: la producción en gestión del riesgo de desastres de Colombia comparada con Brasil, México, Chile, Argentina y Perú.

::::{grid} 1 2 2 3

:::{card} M1. Fuentes y recuperación
:link: modulos/01-fuentes.ipynb
:footer: Módulo base

Fuentes cerradas y abiertas, sesgos de cobertura y recuperación reproducible.
:::

:::{card} M2. Limpieza y normalización
:link: modulos/02-limpieza.ipynb
:footer: Módulo base

Calidad de metadatos, deduplicación, desambiguación de autores e instituciones.
:::

:::{card} M3. Indicadores, leyes y citación
:link: modulos/03-indicadores.ipynb
:footer: Módulo base

Lotka, Bradford y Price, teorías de la citación, normalización y métricas responsables.
:::

:::{card} M4. Redes y mapas
:link: modulos/04-redes.ipynb
:footer: Módulo base

Coautoría, cocitación, acoplamiento, palabras asociadas y comunidades Leiden.
:::

:::{card} M5. Texto, IA y política
:link: modulos/05-texto-politica.ipynb
:footer: Módulo base

Temas, embeddings, especialización, tendencias y uso de la ciencia en la política.
:::

:::{card} Indicadores de CTI
:link: modulos/06-indicadores-cti.ipynb
:footer: Artículo

Indicadores de ciencia, tecnología e innovación, manuales y rankings internacionales.
:::

::::

## Cienciometría en Seguridad alimentaria e innovación agrícola

::::{grid} 1 2 2 3

:::{card} 1. Pipeline de datos y SQL
:link: capitulos/01-pipeline-datos.ipynb
:footer: Datos

De la API de OpenAlex a siete tablas en DuckDB.
:::

:::{card} 2. Indicadores y perfiles de país
:link: capitulos/02-indicadores.ipynb
:footer: Políticas y datos

Conteo fraccionado, FWCI, top 10 %, Lotka y Bradford.
:::

:::{card} 3. Redes de colaboración y citas
:link: capitulos/03-redes.ipynb
:footer: Políticas y datos

Países, instituciones, cocitación y comunidades de Leiden.
:::

:::{card} 4. Texto, temas y aprendizaje automático
:link: capitulos/04-nlp-temas.ipynb
:footer: Políticas y datos

spaCy, NMF y un clasificador validado.
:::

:::{card} 5. De la ciencia a la política
:link: capitulos/05-ciencia-politica.ipynb
:footer: Políticas y datos

Réplica abierta de Overton y altmetría con Wikipedia.
:::

:::{card} 6. Documentos de política a escala
:link: capitulos/06-textos-politica.ipynb
:footer: Políticas

Marcos discursivos, red de actores y difusión de conceptos.
:::

:::{card} 7. Atribución y monitoreo
:link: capitulos/07-atribucion-monitoreo.ipynb
:footer: Políticas

*Process tracing* bayesiano y marco de monitoreo.
:::

:::{card} 8. Tableros
:link: capitulos/08-tableros.ipynb
:footer: Datos

Tablero HTML y modelo en estrella para Power BI o Tableau.
:::

:::{card} 9. Bibliometría en R
:link: capitulos/09-bibliometrix-r.ipynb
:footer: Datos

bibliometrix, tidyverse, ggplot2 e igraph.
:::

:::{card} 10. Big data y nube
:link: capitulos/10-big-data-nube.ipynb
:footer: Datos

El snapshot completo de OpenAlex en S3 con DuckDB.
:::

:::{card} 11. Del cuaderno al portafolio
:link: capitulos/11-portafolio.md
:footer: Políticas y datos

Qué mostrar de cada competencia y preguntas técnicas.
:::

:::{card} 12. Case study (English)
:link: capitulos/12-case-study.md
:footer: Políticas y datos

Estudio de caso de dos páginas con las cifras del libro.
:::

:::{card} 13. Prospectiva
:link: capitulos/13-prospectiva.ipynb
:footer: Políticas y datos

Tendencias, tecnologías agrícolas emergentes y señales débiles en Colombia frente a la región.
:::

::::

## Cienciometría en Desastres

::::{grid} 1 2 2 3

:::{card} Introducción
:link: desastres/00-introduccion.md
:footer: Políticas y datos

Pregunta, alcance del corpus y estado del flujo.
:::

:::{card} D1. Pipeline de datos y SQL
:link: desastres/01-pipeline-datos.ipynb
:footer: Datos

20.806 artículos sobre desastres, de una consulta de Scopus traducida.
:::

:::{card} D2. Indicadores y perfiles de país
:link: desastres/02-indicadores.ipynb
:footer: Políticas y datos

Los mismos indicadores y perfiles, para desastres.
:::

:::{card} D3. Scopus
:link: desastres/03-scopus.ipynb
:footer: Datos

La consulta original en Scopus y su solapamiento con OpenAlex.
:::

::::

## Prospectiva científica computacional en Desastres

Teoría y estudios de caso de prospectiva de CTI con el corpus de desastres: tendencias, tecnologías emergentes y señales débiles en Colombia frente a la región.

::::{grid} 1 2 2 3

:::{card} Prospectiva científica computacional
:link: prospectiva/00-introduccion.md
:footer: Introducción

Las seis etapas de la prospectiva de CTI y cuáles se pueden calcular.
:::

:::{card} Caso 1. Tendencias
:link: prospectiva/01-tendencias.ipynb
:footer: Estudio de caso

Amenazas, procesos, temas y motores de cambio en la investigación colombiana.
:::

:::{card} Caso 2. Emergentes y señales débiles
:link: prospectiva/02-emergentes.ipynb
:footer: Estudio de caso

20 tecnologías, escaneo inductivo y candidatos para una consulta Delphi.
:::

::::

## Acerca de este sitio

::::{grid} 1 2 2 3

:::{card} Stack tecnológico
:link: acerca/stack.md
:footer: Acerca de

Lenguajes, backend de datos, frontend MyST y publicación.
:::

:::{card} Entorno, claves y Git
:link: acerca/entorno.md
:footer: Acerca de

pixi, kernels, claves de API y prácticas de Git.
:::

::::

## Temas del entrenamiento

La teoría de cada tema está en los módulos (M1–M5, con el corpus de desastres) y su aplicación completa, en los capítulos de seguridad alimentaria (1–13) y de desastres (D1–D3).

| Tema del entrenamiento | Perfil | Teoría | Aplicación |
|------------------------|--------|--------|------------|
| *Pipelines* de ingesta y limpieza; SQL/NoSQL; APIs de Scopus/WoS | Datos | [M1](modulos/01-fuentes.ipynb), [M2](modulos/02-limpieza.ipynb) | [1](capitulos/01-pipeline-datos.ipynb), [10](capitulos/10-big-data-nube.ipynb), [D1](desastres/01-pipeline-datos.ipynb), [D3](desastres/03-scopus.ipynb) |
| Análisis bibliométricos y cienciométricos de portafolios | Datos | [M3](modulos/03-indicadores.ipynb) | [2](capitulos/02-indicadores.ipynb), [9](capitulos/09-bibliometrix-r.ipynb), [D2](desastres/02-indicadores.ipynb) |
| Perfiles de país y análisis comparados | Políticas | [M3](modulos/03-indicadores.ipynb), [Indicadores de CTI](modulos/06-indicadores-cti.ipynb) | [2](capitulos/02-indicadores.ipynb), [8](capitulos/08-tableros.ipynb), [D2](desastres/02-indicadores.ipynb) |
| Indicadores internacionales de CTI y *rankings* | Políticas | [Indicadores de CTI](modulos/06-indicadores-cti.ipynb) | [Indicadores de CTI](modulos/06-indicadores-cti.ipynb) |
| Análisis de redes (Gephi, networkx, igraph) | Ambos | [M4](modulos/04-redes.ipynb) | [3](capitulos/03-redes.ipynb), [6](capitulos/06-textos-politica.ipynb), [9](capitulos/09-bibliometrix-r.ipynb) |
| NLP, modelado de temas y aprendizaje automático (scikit-learn, spaCy) | Ambos | [M5](modulos/05-texto-politica.ipynb) | [4](capitulos/04-nlp-temas.ipynb), [6](capitulos/06-textos-politica.ipynb) |
| Overton, Dimensions y altmetría: vínculos ciencia → política | Ambos | [M5](modulos/05-texto-politica.ipynb) | [5](capitulos/05-ciencia-politica.ipynb) |
| Análisis del discurso, codificación cualitativa (NVivo/ATLAS.ti), FAOLEX | Políticas | [M5](modulos/05-texto-politica.ipynb) | [6](capitulos/06-textos-politica.ipynb) |
| Marcos de atribución, *process tracing*, monitoreo del *uptake* | Políticas | — | [7](capitulos/07-atribucion-monitoreo.ipynb) |
| Prospectiva: tendencias, tecnologías emergentes y señales débiles | Ambos | [Prospectiva](prospectiva/00-introduccion.md) | [13](capitulos/13-prospectiva.ipynb), [Caso 1](prospectiva/01-tendencias.ipynb), [Caso 2](prospectiva/02-emergentes.ipynb) |
| Tableros para públicos no especialistas (Plotly, Tableau, Power BI) | Datos | — | [8](capitulos/08-tableros.ipynb) |
| R: tidyverse, ggplot2, bibliometrix, igraph | Datos | — | [9](capitulos/09-bibliometrix-r.ipynb) |
| Nube (AWS, GCP, Azure) y big data | Datos | [M1](modulos/01-fuentes.ipynb) | [10](capitulos/10-big-data-nube.ipynb) |
| Git/GitHub y prácticas colaborativas | Datos | — | [Entorno y Git](acerca/entorno.md) |
| Informes técnicos con método, fuentes y limitaciones | Ambos | — | todos; plantilla en [7](capitulos/07-atribucion-monitoreo.ipynb) |

El capítulo [11](capitulos/11-portafolio.md) explica cómo convertir los resultados en un portafolio de evidencia. El capítulo [12](capitulos/12-case-study.md) es un estudio de caso en inglés, listo para el portafolio, y el [tablero interactivo](https://mromerot.github.io/cienciometria/tablero/) resume los indicadores para públicos no especialistas.

## Principios del entrenamiento y recursos empleados

1.  **Datos abiertos primero.** OpenAlex (CC0) es la base de datos de referencia. Scopus, Dimensions y Overton aparecen como módulos opcionales que solo se activan con licencia, y lo que descargan no se redistribuye.
2.  **Datos en bruto antes que resúmenes.** Toda consulta se guarda tal como llega (`datos/crudos/`) antes de transformarla. El libro se reconstruye sin conexión y sin gastar cuota de API.
3.  **Métricas responsables.** Se normaliza por campo y año, se reportan intervalos de confianza y se declaran los sesgos, siguiendo el Manifiesto de Leiden [@hicks2015].
4.  **Verificaciones que fallan en voz alta.** Cada cuaderno incluye comprobaciones (`verificar()`) que detienen la ejecución si los datos cambian de forma inesperada.

## Cómo ejecutar el libro

### En Google Colab, sin instalar nada

Cada capítulo tiene el botón [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/capitulos/01-pipeline-datos.ipynb). La primera celda del cuaderno clona este repositorio con sus datos e instala lo que Colab no trae; después se ejecuta todo con **Entorno de ejecución → Ejecutar todas**.

- Cada capítulo corre por sí solo: las tablas intermedias de los capítulos anteriores vienen en el repositorio.
- Si la instalación actualiza un paquete que Colab ya había cargado, el entorno se reinicia solo. Vuelve a ejecutar la primera celda.
- Los capítulos 5 y 6 descargan los informes de la FAO la primera vez (unos minutos).
- El capítulo 9 es de R: Colab lo abre con el entorno de R, y la primera vez instala bibliometrix y openalexR (puede tomar unos minutos).
- Lo que el cuaderno guarda en Colab se pierde al cerrar la sesión. Descarga de `salidas/` lo que quieras conservar, o guarda una copia del cuaderno en tu perfil de Google.

### En tu computador

También puedes abrir este repositorio en editores como VSCode o Antigravity y trabajar los cuadernos ahí; para preparar el entorno, usa la terminal integrada:

``` bash
cd libros-quarto-myst/cienciometria
pixi install          # entorno Python + R reproducible
pixi run kernel       # registra los kernels «Python (cienciometria)» y «R (cienciometria)»
pixi run lab          # abre JupyterLab
pixi run start        # libro en vivo (localhost:3000)
```

Los detalles (clave de OpenAlex, licencias opcionales, Git) están en el [página de entorno, claves y Git](acerca/entorno.md).