---
title: Prospectiva científica computacional
short_title: Introducción
---

La prospectiva de ciencia, tecnología e innovación (CTI) es un proceso sistemático y participativo para pensar los futuros posibles de la ciencia y decidir hoy qué investigar, qué financiar y qué capacidades construir. No predice el futuro: reúne evidencia sobre lo que está cambiando, la discute con quienes saben y con quienes deciden, y la convierte en prioridades. La **prospectiva científica computacional** es la parte de ese proceso que se puede hacer con datos y código: medir tendencias, detectar señales tempranas y preparar el material que después discuten las personas expertas.

Esta sección aplica esa idea a la gestión del riesgo de desastres (GRD) en Colombia. Usa el mismo corpus de la sección [Cienciometría en Desastres](../desastres/00-introduccion.md) y de los [módulos](../modulos/01-fuentes.ipynb): 20.806 artículos de 2015 a 2024 de Colombia, Brasil, México, Chile, Argentina y Perú, descargados de OpenAlex.

## Por qué la gestión del riesgo necesita prospectiva

El riesgo de mañana se construye con las decisiones de hoy: dónde crecen las ciudades, qué infraestructura se construye, cómo cambia el clima y quiénes quedan expuestos. Por eso la ciencia de los desastres no puede orientarse solo por los problemas actuales. La Hoja de Ruta de Ciencia y Tecnología del Marco de Sendai pide evaluar periódicamente el estado de la ciencia, dar un enfoque científico a los riesgos emergentes y revisar las prioridades cuando surjan nuevas tecnologías y nuevos riesgos. Ninguna de sus acciones nombra la prospectiva, pero varias la exigen.

## Las seis etapas y cuáles se pueden calcular

La mayoría de los ejercicios de prospectiva de CTI pasa por seis etapas. Dos son analíticas y se pueden hacer con las herramientas de este libro; las otras cuatro necesitan personas, pero se apoyan en lo que producen las dos primeras.

| Etapa | Pregunta | Métodos computacionales | Dónde en el libro |
|---|---|---|---|
| 1. Objetivo y alcance | ¿Qué decisión se quiere informar, con qué horizonte? | Revisión de documentos de política con minería de textos | [Capítulo 6](../capitulos/06-textos-politica.ipynb) |
| 2. Tendencias científicas y tecnológicas | ¿Qué está creciendo y qué se consolida? | Bibliometría, tasas por periodo, pruebas de tendencia, mapas temáticos | [Caso 1](01-tendencias.ipynb), [Módulo 3](../modulos/03-indicadores.ipynb), [Módulo 4](../modulos/04-redes.ipynb) |
| 3. Tecnologías emergentes y señales débiles | ¿Qué apenas aparece pero puede ganar importancia? | Escaneo de horizonte con diccionarios, atributos de Rotolo, ráfagas de Kleinberg, *embeddings* | [Caso 2](02-emergentes.ipynb), [Módulo 5](../modulos/05-texto-politica.ipynb) |
| 4. Consulta a expertos | ¿Qué señales importan y cuándo? | Preparación de cuestionarios Delphi con los candidatos de las etapas 2 y 3 | [Caso 2](02-emergentes.ipynb), sección de próximos pasos |
| 5. Escenarios | ¿Qué futuros son plausibles? | Modelos cuantitativos de exposición y amenaza; narrativas | Fuera del alcance del libro |
| 6. Priorización, hoja de ruta y seguimiento | ¿Qué hacer y cómo saber si funciona? | Tableros e indicadores que se recalculan con datos nuevos | [Capítulo 8](../capitulos/08-tableros.ipynb), [Indicadores de CTI](../modulos/06-indicadores-cti.ipynb) |

El análisis de tendencias describe patrones ya consolidados. El de señales débiles busca lo que todavía es escaso y ambiguo pero puede ganar importancia [@rossel2012]. Para decidir qué cuenta como tecnología emergente se usan los cinco atributos de Rotolo y colaboradores [@rotolo2015]: novedad radical, crecimiento relativamente rápido, coherencia en el tiempo, impacto potencial alto, e incertidumbre y ambigüedad. En la práctica se combinan la bibliometría, el análisis de patentes y la minería de textos, que permite procesar volúmenes de documentos imposibles de leer a mano [@kayser2017]; la detección de temas con inteligencia artificial automatiza parte del trabajo [@muhlroth2022]. Los resultados no son conclusiones sino insumos para la consulta a expertos y la construcción de escenarios [@amanatidou2012; @cuhls2020].

## Qué contiene esta sección

::::{grid} 1 2 2 2

:::{card} Caso 1. Tendencias científicas y tecnológicas
:link: 01-tendencias.ipynb

Crecimiento, amenazas, procesos de la gestión del riesgo, temas y motores de cambio en Colombia frente a la región.
:::

:::{card} Caso 2. Tecnologías emergentes y señales débiles
:link: 02-emergentes.ipynb

Escaneo de 20 tecnologías con los atributos de Rotolo, brechas frente a la región y candidatos para una consulta Delphi.
:::

::::

## Límites que hay que tener presentes

1. **El corpus sale de una consulta.** Solo contiene lo que la consulta de desastres recupera, así que un tema puede parecer ausente porque la consulta no lo busca. Los términos de las amenazas están en la propia consulta y sus tendencias son las más confiables; las de tecnologías dependen de que los autores las nombren en el título, el resumen o las palabras clave.
2. **Una cuarta parte de los registros de Colombia no tiene resumen en abierto** ([Módulo 2](../modulos/02-limpieza.ipynb)). Las búsquedas por palabra subestiman las menciones en esos registros.
3. **Los conteos de las tecnologías son pequeños.** Con diez o veinte obras, una sola publicación cambia la clasificación. Por eso las señales se presentan como candidatas para discutir, no como hallazgos.
4. **Las publicaciones no son toda la tecnología.** Las patentes, los prototipos y las aplicaciones en las entidades no aparecen en una base bibliográfica. Un análisis completo las suma con fuentes de patentes y de proyectos.

:::{seealso} Lecturas del portal
- [Prospectiva de CTeI](https://mromerot.github.io/ciencia-tecnologia/prospectiva/prospectiva-ctei): qué es, cómo se hace en seis etapas, qué produce y qué lugar tiene en la gestión del riesgo, con una línea de tiempo de ejercicios internacionales.
- [Futures Toolkit](https://mromerot.github.io/ciencia-tecnologia/prospectiva/futures-toolkit): las herramientas del Gobierno del Reino Unido, entre ellas el [escaneo de horizonte](https://mromerot.github.io/ciencia-tecnologia/prospectiva/futures-toolkit/escaneo-horizonte), el [mapeo de impulsores](https://mromerot.github.io/ciencia-tecnologia/prospectiva/futures-toolkit/mapeo-impulsores), el [Delphi](https://mromerot.github.io/ciencia-tecnologia/prospectiva/futures-toolkit/delphi) y los [escenarios](https://mromerot.github.io/ciencia-tecnologia/prospectiva/futures-toolkit/escenarios).
- [Ciencia y tecnología en la gestión del riesgo](https://mromerot.github.io/desastres/cienciaytecnologia), la [Hoja de ruta de ciencia y tecnología](https://mromerot.github.io/desastres/cienciaytecnologia/hoja-de-ruta-ct) del Marco de Sendai y el [estado de la ciencia en Asia-Pacífico](https://mromerot.github.io/desastres/cienciaytecnologia/estado-ciencia), un referente de evaluación regional.
:::
