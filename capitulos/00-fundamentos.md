---
title: "Capítulo 0. Fundamentos: infometría, cienciometría, bibliometría y altmetría"
short_title: "0. Fundamentos"
---

## Cuatro campos que se solapan

| Campo | Objeto de estudio | Preguntas típicas |
|---|---|---|
| **Infometría** | toda información registrada, no solo científica: patentes, documentos de política, web, redes sociales | ¿cómo se distribuye y fluye la información? |
| **Bibliometría** | publicaciones y sus citas | ¿cuánto se publica, dónde, quién cita a quién? |
| **Cienciometría** | la ciencia como sistema social y económico: actores, financiamiento, colaboración, impacto | ¿qué capacidades tiene un país?, ¿qué efecto tuvo un programa? |
| **Altmetría** | la atención a la investigación fuera de la academia: medios, Wikipedia, documentos de política, redes sociales | ¿quién usa esta investigación y para qué? [@priem2010] |

La infometría es el paraguas. La bibliometría aporta las **técnicas** (conteos, citas, redes), la cienciometría las **preguntas** de política científica y la altmetría extiende la mirada al **impacto social** [@bornmann2013]. El trabajo de los analistas 1 y 2 está en la intersección: usar las técnicas bibliométricas para responder preguntas cienciométricas sobre cómo la ciencia llega a la política.

## Regularidades clásicas

- **Ley de Lotka** [@lotka1926]: el número de autores con $n$ publicaciones es proporcional a $1/n^{\alpha}$, con $\alpha \approx 2$. La mayoría publica una vez; pocos publican mucho. Se prueba en los capítulos [2](02-indicadores.ipynb) y [9](09-bibliometrix-r.ipynb).
- **Ley de Bradford** [@bradford1934]: la literatura de un tema se concentra en un **núcleo** pequeño de revistas y se dispersa en muchas otras. Sirve para decidir qué vigilar.
- **Cocitación** [@small1973] y **acoplamiento bibliográfico** [@kessler1963]: dos maneras de medir la cercanía entre documentos a partir de las citas. La primera revela la base intelectual de un campo; la segunda, sus frentes de investigación activos ([cap. 3](03-redes.ipynb)).

## Indicadores de impacto: qué miden y qué no

| Indicador | Cálculo | Cuidado |
|---|---|---|
| Citas brutas | conteo | dependen del año y del campo: no comparan |
| Índice *h* | *h* artículos con al menos *h* citas | crece con el tamaño y la edad; no sirve entre tamaños distintos |
| FWCI / MNCS | citas observadas ÷ esperadas (mismo campo, año y tipo) | la media es sensible a valores extremos; usa la mediana |
| PP top 10 % | % de artículos en el 10 % más citado del mundo | robusto; reporta su intervalo de confianza |
| Factor de impacto | citas a la revista ÷ artículos | describe revistas, **no** artículos ni personas |

La revisión de @waltman2016 es la referencia para elegir indicadores. El Manifiesto de Leiden [@hicks2015] resume los principios de uso: proteger el juicio experto, medir según la misión, normalizar, ser transparente y revisar los indicadores con regularidad.

## Fuentes de datos

| Fuente | Acceso | Fortalezas | Límites | En este libro |
|---|---|---|---|---|
| **OpenAlex** [@priem2022] | abierto, CC0; API con clave gratuita y snapshot en S3 | cobertura amplia (incluye ALC y acceso abierto diamante), API y volcado completo | metadatos heterogéneos; afiliaciones y clasificaciones automáticas | base de todo el libro |
| **Scopus** | licencia; API con clave institucional | curaduría, perfiles de autor, SciVal encima | no permite redistribuir; sesgo hacia el inglés | módulo opcional (caps. 1 y 9) |
| **Web of Science** | licencia | serie histórica larga, índices de citas curados | cobertura más estrecha de revistas regionales | exportación para bibliometrix (cap. 9) |
| **Dimensions** | gratuita para uso personal; API de métricas para organizaciones registradas | enlaza financiamiento, patentes, ensayos y política | la API completa es de pago | módulo opcional (cap. 5) |
| **Google Scholar** | gratuito, sin API | máxima cobertura (literatura gris, tesis, libros) | no exporta en masa; sus términos prohíben la extracción automática; datos ruidosos | exportación manual con Publish or Perish |
| **Overton** [@szomszor2022] | licencia | millones de documentos de política con sus referencias | cobertura desigual por país e idioma | réplica abierta del método (cap. 5) |
| **Altmetric** | licencia (API pública cerrada) | agrega medios, redes, Wikipedia y política | atención ≠ calidad | Wikipedia como fuente abierta (cap. 5) |
| **FAOLEX** | abierto (CSV descargable) | legislación y políticas nacionales sobre alimentación y agricultura | no admite descarga automática | lectura de la descarga manual (cap. 6) |

:::{admonition} Google Scholar en un análisis profesional
:class: note
Google Scholar sirve para **comprobar cobertura** (¿falta literatura gris importante?) y para perfiles individuales, pero no como fuente de un análisis masivo: no hay API, los términos de uso prohíben la extracción automática y los conteos no son reproducibles. La práctica aceptada es exportar búsquedas acotadas con *Publish or Perish* y declarar la fuente y la fecha.
:::

:::{seealso} Lectura complementaria: bases de datos con inteligencia artificial
[Bases de datos con IA](https://mromerot.github.io/ciencia-tecnologia/bases-datos-ia) compara Scopus, Web of Science, Dimensions, OpenAlex, Semantic Scholar, The Lens y las bases latinoamericanas (SciELO, Redalyc, Latindex, Dialnet) según su búsqueda con IA, su API, su servidor MCP y su costo. Complementa esta tabla con las fuentes de la región y con las opciones para trabajar con asistentes de IA.
:::

## Del producto científico al cambio de política

El modelo que organiza los capítulos 5 a 7 es una cadena de resultados:

```{mermaid}
flowchart LR
  A[Producción científica<br/>caps. 1–4] --> B[Visibilidad<br/>citas, altmetría]
  B --> C[Contacto con el proceso<br/>de política]
  C --> D[Incorporación<br/>citas y lenguaje en documentos<br/>caps. 5–6]
  D --> E[Cambio de política<br/>instrumentos, inversión]
  D -.->|atribución| F[Juicio de contribución<br/>cap. 7]
```

Cada eslabón deja trazas distintas y cada traza tiene un método. El riesgo es confundir **atención** con **influencia**. Por eso la atribución combina trazas cuantitativas con pruebas de *process tracing* [@vanevera1997; @beach2013] y análisis de contribución [@mayne2012; @befani2017].
