---
title: "Introducción"
subtitle: "Flujo de trabajo: riesgo de desastres en América Latina"
short_title: "Introducción"
---

Esta sección aplica a la gestión del riesgo de desastres el mismo flujo de trabajo de la sección Seguridad alimentaria e innovación agrícola, que empieza en el [capítulo 1](../capitulos/01-pipeline-datos.ipynb). Los cuadernos son los mismos, y en cada uno cambian solo la consulta y las carpetas donde se guardan los resultados. Así, el flujo de trabajo es reutilizable: con una consulta nueva se obtienen las mismas tablas, indicadores y perfiles para otro tema, y los resultados de los dos temas se pueden comparar.

## Pregunta de trabajo

> **Sobre la producción científica de América Latina en gestión del riesgo de desastres: qué tipo es, con quién se produce, qué impacto tiene y cuánto llega a los documentos de política.**

Como en la otra sección, el estudio de caso es **Colombia**, y se compara con Brasil, México, Argentina, Chile y Perú entre 2015 y 2024. El periodo coincide con la vigencia del Marco de Sendai para la Reducción del Riesgo de Desastres 2015-2030, el acuerdo internacional que orienta las políticas de riesgo de la región.

## Alcance del corpus

| Elemento | Definición |
|---|---|
| Fuente | OpenAlex (CC0), artículos (`type:article`) |
| Consulta en título y resumen | `"disaster risk" \| "natural hazards" \| "disaster management"` |
| Países | autores con afiliación en CO, BR, MX, AR, CL o PE |
| Años | 2015–2024 |
| Configuración | `cienciometria.temas.tema("desastres")` |
| Tablas y salidas | `datos/procesados/desastres/` y `salidas/desastres/` |

La frase *disaster risk* también recupera *disaster risk reduction* y *disaster risk management*. En la primera ejecución, la consulta devolvió **1.007 artículos únicos**: Brasil participa en 399, Chile en 194, México en 193, Colombia en 149, Perú en 90 y Argentina en 49. El corpus es unas cinco veces más pequeño que el de seguridad alimentaria, lo cual se debe tener en cuenta al leer los indicadores de los países con menos artículos.

:::{note} Los conceptos están en la introducción general
Los campos de estudio (infometría, bibliometría, cienciometría y altmetría), las leyes de Lotka y Bradford y los indicadores normalizados se explican en la [introducción del libro](../capitulos/00-fundamentos.md), que vale para todas las secciones. Aquí no se repiten.
:::

## Capítulos de esta sección

| Capítulo | Estado | Equivalente en seguridad alimentaria |
|---|---|---|
| [1. Pipeline de datos y SQL](01-pipeline-datos.ipynb) | listo | [Capítulo 1](../capitulos/01-pipeline-datos.ipynb) |
| [2. Indicadores y perfiles de país](02-indicadores.ipynb) | listo | [Capítulo 2](../capitulos/02-indicadores.ipynb) |
| 3. Redes de colaboración y citas | pendiente | [Capítulo 3](../capitulos/03-redes.ipynb) |
| 4. Texto, temas y aprendizaje automático | pendiente | [Capítulo 4](../capitulos/04-nlp-temas.ipynb) |
| 5. De la ciencia a la política | pendiente | [Capítulo 5](../capitulos/05-ciencia-politica.ipynb) |

Para responder la última parte de la pregunta, la que pregunta cuánto llega a los documentos de política, hay que cambiar de fuente. En seguridad alimentaria se usan los informes insignia de la FAO. En riesgo de desastres, el equivalente natural son los informes de evaluación global (GAR) de la Oficina de las Naciones Unidas para la Reducción del Riesgo de Desastres (UNDRR) y los informes de seguimiento del Marco de Sendai. Ese capítulo está pendiente.

## Orden de ejecución

Primero el capítulo 1, que descarga los datos y crea las tablas, y después el capítulo 2. Las descargas quedan guardadas en `datos/crudos/` con el prefijo `desastres_`, de modo que las siguientes ejecuciones no vuelven a consultar la API.
