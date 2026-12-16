---
title: Introducción
short_title: Introducción
---

La cienciometría mide la ciencia con sus propios rastros: publicaciones, citas, autores, instituciones, financiadores y, cada vez más, los documentos de política que usan la investigación. Este libro enseña a hacer esa medición con datos abiertos y código reproducible, y a convertirla en respuestas útiles para quien decide sobre ciencia, tecnología e innovación (CTI).

## Un libro dentro de un sistema de conocimiento

Este libro forma parte del [Sistema de conocimiento](https://mromerot.github.io/), un portal personal de aprendizaje, pruebas, investigación, revisión y documentación técnica. El portal organiza artículos, libros, tableros y cuadernos por secciones, y este libro aparece como producto de la sección **Ciencia de datos**.

La conexión funciona en las dos direcciones. El libro no repite lo que el portal ya explica: lo enlaza en recuadros de lectura complementaria. Y el portal no hace cálculos: remite aquí cuando un tema necesita datos y código. Los artículos del portal más cercanos a este libro son:

| Artículo del portal | Qué aporta | Dónde se usa en el libro |
|---|---|---|
| [Bases de datos con IA](https://mromerot.github.io/ciencia-tecnologia/bases-datos-ia) | Fuentes de información científica, su API, su servidor MCP y su costo | [Módulo 1](../modulos/01-fuentes.ipynb) |
| [Modelo nacional de medición](https://mromerot.github.io/ciencia-tecnologia/modelo-medicion) | Cómo se clasifican grupos e investigadores en Colombia | [Capítulo 2](../capitulos/02-indicadores.ipynb) |
| [Interfaz ciencia-política-sociedad](https://mromerot.github.io/ciencia-tecnologia/enfoques-ciencia/interfaz-cps) | Organizaciones puente y uso de la evidencia | [Módulo 5](../modulos/05-texto-politica.ipynb) y capítulos [5](../capitulos/05-ciencia-politica.ipynb) a [7](../capitulos/07-atribucion-monitoreo.ipynb) |
| [Ciencia reproducible](https://mromerot.github.io/ciencia-tecnologia/enfoques-ciencia/cienciareproduc) | Por qué guardar datos en bruto, código y entorno | Todo el libro |
| [Revisiones](https://mromerot.github.io/ciencia-tecnologia/escrituraypublicacionacademica/revisiones) | Tipos de revisión, PRISMA y pirámide de la evidencia | [Capítulo 7](../capitulos/07-atribucion-monitoreo.ipynb) |
| [Transferencia](https://mromerot.github.io/ciencia-tecnologia/tecnologia-innovacion/transferencia), [TRL](https://mromerot.github.io/ciencia-tecnologia/tecnologia-innovacion/trl) y [Prospectiva de CTeI](https://mromerot.github.io/ciencia-tecnologia/prospectiva/prospectiva-ctei) | Instrumentos de política de CTI | Capítulos [7](../capitulos/07-atribucion-monitoreo.ipynb) y [11](../capitulos/11-portafolio.md) |

Dos productos hermanos del portal sirven de base para quien llega sin experiencia en programación: el libro [Herramientas de ciencia de datos](https://mromerot.github.io/data.science/) (Colab, VS Code, Python, SQL y limpieza de datos) y el [minicurso de R](https://mromerot.github.io/curso-de-r/).

## Objetivos

El libro persigue cuatro objetivos:

1. **Dar un marco teórico y metodológico.** Los cinco módulos de *Cienciometría computacional* recorren las fuentes, la limpieza de metadatos, las leyes clásicas y las teorías de la citación, los indicadores normalizados, las redes y el análisis de texto con inteligencia artificial.
2. **Practicar con datos reales.** Cada capítulo es un cuaderno que se ejecuta de principio a fin sobre corpus de miles de artículos descargados de OpenAlex, y termina con ejercicios.
3. **Responder preguntas de política científica.** Para dos temas, seguridad alimentaria e innovación agrícola y gestión del riesgo de desastres, el libro pregunta qué tipo de investigación produce América Latina, con quién la produce, qué impacto tiene y cuánto llega a los documentos de política. El caso es Colombia, comparada con Brasil, México, Chile, Argentina y Perú entre 2015 y 2024.
4. **Medir con responsabilidad.** Las cifras van con intervalos de confianza, normalizadas por campo y año, y con sus sesgos declarados, siguiendo el Manifiesto de Leiden y DORA.

## Para qué sirve

- **Para aprender un oficio.** El libro sigue el ciclo completo del análisis: descargar, limpiar, medir, mapear, leer textos a escala, atribuir efectos en la política y comunicar en tableros.
- **Para reutilizar código.** El paquete `cienciometria` (clientes con caché para OpenAlex, Crossref, OpenAIRE, ROR y OpenCitations; rutas, países y estilo de gráficos) y los cuadernos se pueden copiar para un tema nuevo cambiando la consulta.
- **Para tener una referencia de cifras.** Los perfiles de país, las redes y los mapas temáticos de los dos temas quedan publicados con su método, y el [tablero interactivo](https://mromerot.github.io/cienciometria/tablero/) los resume para públicos no especialistas.
- **Para armar un portafolio.** Los capítulos [11](../capitulos/11-portafolio.md) y [12](../capitulos/12-case-study.md) muestran cómo convertir los resultados en evidencia de competencias y en un estudio de caso en inglés.

## A quién se dirige

El libro está pensado para dos perfiles de análisis de CTI, que la [portada](../index.md) relaciona con cada capítulo:

- **Analista 1, de políticas de CTI.** Analiza procesos de política y documenta los vínculos entre productos científicos y cambios de política. Le sirven sobre todo los módulos 1, 3 y 5 y los capítulos de texto, política y atribución.
- **Analista 2, de datos, macrodatos e IA para CTI.** Construye *pipelines*, hace bibliometría a gran escala, aplica aprendizaje automático y publica tableros. Le sirven sobre todo los módulos 2 y 4 y los capítulos de datos, R, tableros y nube.

También sirve a investigadores, docentes y estudiantes de posgrado que quieran evaluar la producción de un campo, a oficinas de investigación de universidades y a quienes formulan políticas de CTI y necesitan leer críticamente un indicador.

## Qué debes saber para usar el libro

**Conocimientos previos.** Basta con Python básico (variables, funciones y tablas con pandas) y estadística descriptiva. El SQL, las redes y el aprendizaje automático se explican cuando aparecen. El capítulo 9 usa R, y el minicurso de R del portal es suficiente para seguirlo.

**Orden de lectura.** Empieza por los cinco módulos: dan el vocabulario y los métodos que los capítulos aplican. Después elige un tema. En seguridad alimentaria el orden es 1 → 8, y los capítulos 9 y 10 son independientes. En desastres los capítulos van 1 → 2 → 3, y los módulos ya usan ese mismo corpus.

**Dónde ejecutar.** Cada cuaderno tiene un botón para abrirlo en Google Colab sin instalar nada: la primera celda clona el repositorio con sus datos y prepara el entorno. En tu computador, `pixi install` crea el mismo entorno con Python 3.12 y R 4.4. El Módulo 5 usa modelos de lenguaje y tiene un entorno aparte (`pixi run -e ia`). Los detalles están en [Entorno, claves y Git](../acerca/entorno.md).

**Datos y claves.** Las respuestas de las API vienen guardadas en el repositorio, así que los cuadernos corren sin conexión y sin gastar cuota. Solo necesitas una clave gratuita de OpenAlex si cambias una consulta. Scopus, Dimensions y Overton son opcionales: sus celdas se activan solo con licencia, y sus registros nunca se publican, solo los agregados.

**Cómo leer los resultados.** Cada cuaderno incluye verificaciones que detienen la ejecución si los datos cambian de forma inesperada. Si una falla, revisa qué cambió antes de seguir. Las interpretaciones del texto están escritas a partir de las salidas guardadas, y tus cifras pueden diferir un poco si descargas datos nuevos, porque OpenAlex se actualiza.

**Licencia.** El texto es CC BY 4.0 y el código MIT: puedes copiarlo y adaptarlo citando la fuente.

---

*Mauricio Romero Torres*
