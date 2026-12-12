---
title: "Capítulo 11. Del cuaderno al portafolio"
short_title: "11. Del cuaderno al portafolio"
---

En análisis de CTI no basta con decir que se conoce un método: se espera una trayectoria de productos (publicaciones, análisis, estrategias o herramientas) que otros usan y citan. Este libro no reemplaza esa trayectoria, pero produce **evidencia demostrable** de cada competencia técnica: código que corre, resultados verificables y productos que cualquier lector puede abrir.

## 1. Qué mostrar para cada rol de analista

**Analista 1 — STI Policy Analysis Specialist**

| Competencia | Producto del libro que la demuestra |
|---|---|
| Marcos de atribución ciencia → política | Libro de evidencias con pruebas de *process tracing* y actualización bayesiana; análisis de sensibilidad (`salidas/casos_contribucion.csv`, cap. 7) |
| Análisis de texto de política a escala | Marcos discursivos en informes de la FAO 2020–2025; difusión de conceptos con su desfase ciencia → política (cap. 6) |
| Redes de actores de política | Red de actores con NER y GEXF para Gephi (`salidas/red_actores_fao.gexf`) |
| Monitoreo del *uptake* | Marco de indicadores con línea base calculada (`salidas/marco_monitoreo.csv`) |
| Perfiles de país y comparaciones | `perfil_pais()` y `salidas/perfiles_pais.csv` (cap. 2) |
| NVivo / ATLAS.ti | Exportación de segmentos y muestra para codificación humana con κ de Cohen (cap. 6) |

**Analista 2 — STI Data Analytics, Big Data and AI Specialist**

| Competencia | Producto del libro que la demuestra |
|---|---|
| *Pipelines* y SQL | Ingesta con caché en bruto, normalización en 7 tablas y DuckDB (cap. 1) |
| Bibliometría a gran escala | Indicadores normalizados con IC *bootstrap*, Lotka, Bradford (caps. 2 y 9) |
| Overton y altmetría | Réplica abierta del método Overton sobre informes de la FAO; Wikipedia como altmetría (cap. 5) |
| NLP, temas y ML | spaCy, NMF con selección de *k*, validación externa (AMI), clasificador con AUC por validación cruzada (cap. 4) |
| Tableros | Tablero HTML autocontenido y modelo en estrella para Power BI/Tableau (cap. 8) |
| R | bibliometrix, tidyverse, ggplot2, igraph; conversión propia y documentada desde OpenAlex (cap. 9) |
| Nube y big data | Consulta del snapshot de OpenAlex (744 GB) en S3 con DuckDB y estimación de costos (cap. 10) |
| Git | Repositorio del libro con historial (apéndice) |

## 2. Un portafolio en tres piezas

1. **El repositorio del libro**, público en GitHub, con el README apuntando a los cuadernos ejecutados.
2. **Un estudio de caso de dos páginas** en inglés: *«Tracing Latin American science in FAO flagship reports, 2020–2025»*, ya redactado en el [capítulo 12](12-case-study.md) con las cifras de los cuadernos. Usa la estructura de informe técnico del capítulo 7: pregunta, fuentes y cobertura, método, resultados, sensibilidad y limitaciones, y recomendaciones.
3. **El tablero**, publicado en [mromerot.github.io/cienciometria/tablero](https://mromerot.github.io/cienciometria/tablero/), para mostrar comunicación con públicos no especialistas.

:::{admonition} Honestidad sobre las herramientas de pago
:class: important
Estos roles suelen nombrar SciVal, Overton, Dimensions, Altmetric, NVivo y ATLAS.ti. Si no tienes experiencia directa con alguna, no la declares. La formulación defendible es: *«replicated the core logic of Overton and Altmetric with open data (OpenAlex, FAO reports, Wikipedia), which makes me fluent in what these platforms measure and where they fail»*. Es un argumento fuerte, porque muestra comprensión del método y no solo uso de la interfaz.
:::

## 3. Preguntas técnicas que el libro te prepara para responder

- *How would you demonstrate that a specific study influenced a national policy?* → Capítulo 7: afirmación refutable, libro de evidencias, prueba de aro y pistola humeante, prior y sensibilidad, triangulación con entrevistas.
- *Why not just count citations in policy documents?* → Capítulos 5 y 7: una cita no es influencia; hay sesgos de cobertura (literatura gris sin DOI, idioma); se requieren pruebas que discriminen.
- *How do you compare research performance across countries of very different sizes?* → Capítulo 2: conteo fraccionado, indicadores normalizados, PP top 10 % con intervalos, sesgo de selección del corpus.
- *How would you build a monitoring system for STI uptake across many countries?* → Capítulos 1, 7 y 10: *pipeline* con caché, snapshot en la nube, indicadores con línea base, tablero.
- *How do you validate a topic model or an ML classifier on policy text?* → Capítulos 4 y 6: coherencia y diversidad, validación externa, κ contra codificación humana, análisis de errores.

## 4. Siguientes pasos sugeridos

- Ejecuta los ejercicios marcados como **codificación humana** (cap. 6) y **evidencia cualitativa** (cap. 7): son los que más se parecen al trabajo real del analista 1.
- Cambia el corpus a un tema de tu experiencia (por ejemplo, riesgo de desastres y seguridad alimentaria) modificando `CONSULTA` en `src/cienciometria/__init__.py`. Todo el libro se regenera.
- Para presentar tu trabajo (una carta, un informe o una conversación técnica), usa la tabla de la sección 1 como guía de qué evidencia citar para cada competencia.

## 5. Lecturas complementarias

Artículos del portal [Sistema de conocimiento](https://mromerot.github.io/) que amplían temas del libro:

| Lectura | Capítulos relacionados |
|---|---|
| [Bases de datos con IA](https://mromerot.github.io/ciencia-tecnologia/bases-datos-ia): fuentes de información científica, API, MCP y costos | 0 y 1 |
| [Modelo nacional de medición](https://mromerot.github.io/ciencia-tecnologia/modelo-medicion): cómo Minciencias clasifica grupos e investigadores | 2 |
| [Interfaz ciencia-política-sociedad](https://mromerot.github.io/ciencia-tecnologia/interfaz-cps): organizaciones puente y uso de la evidencia | 5, 6 y 7 |
| [Código abierto y riesgo de desastres: GitHub](https://mromerot.github.io/ciencia-tecnologia/github-innovacion-grd): el software como producción científica | 5 |
| [Revisiones](https://mromerot.github.io/ciencia-tecnologia/escrituraypublicacionacademica/revisiones): tipos de revisión, PRISMA y pirámide de la evidencia | 7 |
| [Transferencia de conocimiento y tecnología](https://mromerot.github.io/ciencia-tecnologia/transferencia) y [Nivel de madurez tecnológica (TRL)](https://mromerot.github.io/ciencia-tecnologia/trl): instrumentos de política de CTI | 7 y 11 |
| [Prospectiva de CTeI](https://mromerot.github.io/ciencia-tecnologia/prospectiva-ctei): cómo se anticipan las prioridades de ciencia | 7 y 11 |
