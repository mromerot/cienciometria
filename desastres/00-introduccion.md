---
title: "Introducción"
subtitle: "Flujo de trabajo: riesgo de desastres en América Latina"
short_title: "Introducción"
---

Esta sección aplica a la gestión del riesgo de desastres el mismo flujo de trabajo de la sección Cienciometría en Seguridad alimentaria e innovación agrícola, que empieza en el [capítulo 1](../capitulos/01-pipeline-datos.ipynb). Los cuadernos son los mismos, y en cada uno cambian solo la consulta y las carpetas donde se guardan los resultados. Así, el flujo de trabajo es reutilizable: con una consulta nueva se obtienen las mismas tablas, indicadores y perfiles para otro tema, y los resultados de los dos temas se pueden comparar.

## Pregunta de trabajo

> **Sobre la producción científica de América Latina en gestión del riesgo de desastres: qué tipo es, con quién se produce, qué impacto tiene y cuánto llega a los documentos de política.**

Como en la otra sección, el estudio de caso es **Colombia**, y se compara con Brasil, México, Argentina, Chile y Perú entre 2015 y 2024. El periodo coincide con la vigencia del Marco de Sendai para la Reducción del Riesgo de Desastres 2015-2030, el acuerdo internacional que orienta las políticas de riesgo de la región.

## Alcance del corpus

| Elemento | Definición |
|---|---|
| Fuente | OpenAlex (CC0), artículos (`type:article`) |
| Consulta | booleana de tres bloques, traducida de Scopus: amenazas (24 términos) **y** contexto de riesgo (139) **sin** exclusiones (22); en título y resumen, modo exacto |
| Países | autores con afiliación en CO, BR, MX, AR, CL o PE |
| Años | 2015–2024 |
| Configuración | `cienciometria.temas.tema("desastres")`; términos en `cienciometria/consultas.py` |
| Tablas y salidas | `datos/procesados/desastres/` y `salidas/desastres/` |

La consulta exige que el título o el resumen mencione al menos una amenaza (*flood\**, *landslide\**, *earthquake\**, *drought*, *volcan\**…) y al menos un término de contexto de riesgo (*vulnerability*, *early warning system*, *risk assessment*, *Sendai framework*…), y descarta falsos positivos de agronomía, genética y odontología. El [capítulo D1](01-pipeline-datos.ipynb) explica cómo se tradujo de Scopus a OpenAlex, y el [capítulo D3](03-scopus.ipynb) la ejecuta en Scopus.

La consulta devolvió **20.806 artículos únicos**: Brasil participa en 9.317, México en 4.456, Chile en 3.146, Argentina en 2.419, Colombia en 1.891 y Perú en 995. Es un corpus amplio, unas cuatro veces mayor que el de seguridad alimentaria. Su precisión tiene un límite: el 11,5 % de los artículos tiene como campo principal las ciencias agrícolas y biológicas, porque términos como *drought* o *erosion* también aparecen en estudios de suelos y cultivos que no tratan de desastres.

:::{note} La teoría y los métodos están en la sección «Cienciometría computacional»
Los campos de estudio, las fuentes y sus sesgos, la limpieza de metadatos, las leyes de Lotka y Bradford, las teorías de la citación, los indicadores normalizados, las redes y el análisis de texto se explican en los [cinco módulos](../modulos/01-fuentes.ipynb), que usan **este mismo corpus** de desastres como caso (Colombia comparada con los otros cinco países). Aquí no se repiten.
:::

## Capítulos de esta sección

| Capítulo | Estado | Equivalente en seguridad alimentaria |
|---|---|---|
| [D1. Pipeline de datos y SQL](01-pipeline-datos.ipynb) | listo | [Capítulo 1](../capitulos/01-pipeline-datos.ipynb) |
| [D2. Indicadores y perfiles de país](02-indicadores.ipynb) | listo | [Capítulo 2](../capitulos/02-indicadores.ipynb) |
| [D3. Scopus: la consulta original](03-scopus.ipynb) | listo (requiere clave de Scopus) | [Capítulo 1, sección 6](../capitulos/01-pipeline-datos.ipynb) |
| Redes de colaboración y citas | aplicado a este corpus en el [Módulo 4](../modulos/04-redes.ipynb) | [Capítulo 3](../capitulos/03-redes.ipynb) |
| Texto, temas y aprendizaje automático | aplicado a este corpus en el [Módulo 5](../modulos/05-texto-politica.ipynb) | [Capítulo 4](../capitulos/04-nlp-temas.ipynb) |
| De la ciencia a la política | pendiente (marco en el [Módulo 5](../modulos/05-texto-politica.ipynb)) | [Capítulo 5](../capitulos/05-ciencia-politica.ipynb) |

Para responder la última parte de la pregunta, la que pregunta cuánto llega a los documentos de política, hay que cambiar de fuente. En seguridad alimentaria se usan los informes insignia de la FAO. En riesgo de desastres, el equivalente natural son los informes de evaluación global (GAR) de la Oficina de las Naciones Unidas para la Reducción del Riesgo de Desastres (UNDRR) y los informes de seguimiento del Marco de Sendai. Ese capítulo está pendiente. La sección [Prospectiva científica computacional en Desastres](../prospectiva/00-introduccion.md) usa este mismo corpus para estudiar tendencias y tecnologías emergentes.

## Orden de ejecución

Primero el capítulo D1, que descarga los datos y crea las tablas, y después los capítulos D2 y D3. El capítulo D3 necesita una clave de la API de Scopus; sin ella, se omiten sus celdas. Las descargas quedan guardadas en `datos/crudos/` con el prefijo `desastres_`, de modo que las siguientes ejecuciones no vuelven a consultar la API.
