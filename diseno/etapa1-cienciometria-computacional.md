# Etapa 1. Diseño de la sección «Cienciometría computacional: teoría y métodos»

Documento de trabajo (2026-12-14). No se publica: `diseno/**` está excluido en `myst.yml`.

## 0. Decisiones tomadas

| Tema | Decisión |
|---|---|
| Ubicación | Sección nueva al inicio del libro; absorbe `capitulos/00-fundamentos.md` (su URL queda con redirección) |
| Formato | 5 cuadernos nuevos (`.ipynb` con fuente jupytext), cada uno con teoría + laboratorio ejecutable + Colab |
| Caso | GRD: **Colombia comparada con BR, MX, CL, AR y PE**, sobre el corpus de desastres ya descargado |
| Bibliografía | Obras clásicas y revisiones conocidas, cada una verificada en OpenAlex antes de entrar a `references.bib` |
| Relación con lo existente | Los flujos de agro y desastres quedan como aplicaciones y remiten a los cuadernos de método en vez de repetir la explicación |
| Infraestructura | La del libro (pixi, `fuentes/`, `src/cienciometria`); no se adopta la estructura de carpetas, polars ni httpx del plan original |

Estructura editorial común de cada cuaderno: A. Introducción y objetivos → B. Teoría → C. Métodos → D. Laboratorio (pregunta, datos, procedimiento, resultados, interpretación) → E. Ejercicios (conceptual, computacional, caso colombiano) → F. Lecturas y recursos → G. Conclusiones y puente al siguiente → H. Quiz (5–8 preguntas en bloques desplegables con retroalimentación).

## 1. Fuentes inspeccionadas

### 1.1 Escuelas de formación (referentes curriculares)

| Fuente | Qué es (verificado) | Cómo la usa el libro |
|---|---|---|
| ESSS, programa 2026 (esss.info/programme) | European Summer School for Scientometrics, 16 ediciones desde 2010 (Viena, Berlín, Lovaina, Granada, Roma); 2026 en KU Leuven, 31 ago–4 sep. Lunes: fuentes, calidad de datos, diseño de consultas, limpieza; martes: indicadores, normalización por campo, altmetría; miércoles: coautoría, redes, herramientas, visualización; jueves: análisis de texto (contexto de citas, NLP, novedad); viernes: buenas prácticas y servicios con IA | **Validación del orden curricular:** los 5 cuadernos siguen la misma secuencia día a día |
| ESSS, profesorado | Glänzel y Thijs (ECOOM, KU Leuven), Robinson-Garcia, Torres-Salinas y Arroyo-Machado (Granada), Daraio (Sapienza), Stahlschmidt y Stephen (DZHW), Gauch (Humboldt), Gorraiz (Viena), entre otros | Autores para lecturas de cada cuaderno |
| scientometrics-school.eu | Dominio de la ESSS (enlazado como tal desde Leiden; correo office@scientometrics-school.eu). **La página raíz no resuelve (DNS)** | No se enlaza; se usa esss.info |
| CWTS Scientometrics Summer School (Leiden) | Curso para doctorandos y posdocs; docentes Larivière, Sugimoto, Traag, Waltman; temas: redes, texto, citas, coautoría, WoS/Scopus/Google Scholar, filosofía y sociología de la ciencia, indicadores, evaluación; foco en VOSviewer. Inscripción cerrada; sin fechas en la página | Referente de la parte teórica (sociología de la ciencia) y de VOSviewer |
| Torres-Salinas (EC3, Granada) | Profesor titular, director del grupo EC3; cursos de métricas, colaboración científica, bibliometrix/Biblioshiny; plataformas InfluScience | Materiales de Zenodo (abajo) como lecturas en español/inglés |

### 1.2 Materiales docentes en Zenodo (búsqueda «European Summer School for Scientometrics», 14 registros)

| Año | Título | Autor | DOI | Cuaderno |
|---|---|---|---|---|
| 2026 | Introduction to Bibliometric Data Sources | González-Salmón | 10.5281/zenodo.22256084 | 1 |
| 2022 | Introduction to bibliometric data sources: Open and free data sources | Robinson-Garcia | 10.5281/zenodo.7095736 | 1 |
| 2018 | Bibliometrics in practice: how to generate reports for institutions | Torres-Salinas | 10.5281/zenodo.1321135 | 3 |
| 2019 | Journal impact measures: the Impact factor | Torres-Salinas, Robinson-García | 10.5281/zenodo.3337938 | 3 |
| 2025 | Responsible Metrics and their Application in Spain | Delgado-Vázquez | 10.5281/zenodo.17172071 | 3 |
| 2023 | Relevance and Quantification of Diversity in Bibliometric and Scientometric Applications | Robinson-Garcia, Glänzel | 10.5281/zenodo.8354264 | 3 |
| 2026 | Visualization tools: Overview and examples | Robinson-Garcia | 10.5281/zenodo.22703624 | 4 |
| 2024 | Examples of Using AI Techniques for Practical Bibliometric Purposes: Granada | González-Salmón | 10.5281/zenodo.13949881 | 5 |
| 2026 | Altmetrics and Open Science | Robinson-Garcia | 10.5281/zenodo.22703576 | 5 (recuadro) |

### 1.3 Repositorios (inspeccionados con la API de GitHub)

| Repositorio | Tipo | Estado | Contenido real | Uso en el libro |
|---|---|---|---|---|
| CWTSLeiden/CSSS | Material docente | Último cambio 2022; Python 3.7, `metaknowledge`; datos WoS de ejemplo | 3 cuadernos: básico, avanzado (redes con igraph + leidenalg), preparar mapa de términos para VOSviewer | Referencia del cuaderno 4; el entorno está desactualizado y los datos son WoS, por eso no se ejecuta tal cual |
| ourresearch/openalex-api-tutorials | Oficial (OpenAlex), MIT | Último cambio 2024 | Cuadernos: paginación, índice h de un autor, conteos por país, % acceso abierto de una institución, colaboradores | Patrones de consulta del cuaderno 1 e índice h del 3 |
| ubvu/open-bibliometrics-codebooks | Material docente (VU Amsterdam), MIT | Activo (2026-08) | Dos cuadernos: OpenAlex (por DOI, por institución, calidad de datos, **OQL**) y OpenAIRE (relaciones obra–dato–software, consultas booleanas) | **Base de la sección OpenAIRE** del cuaderno 1 y de los chequeos de calidad del 2 |
| massimoaria/bibliometrix | Herramienta independiente (R) | Muy activo (hoy) | Paquete completo: `bradford()`, `Hindex()`, `biblioNetwork()`, `conceptualStructure()`, importadores (incluido OpenAlex) y Biblioshiny | Celda R en el cuaderno 3; Biblioshiny con capturas. El libro ya documenta sus trampas con OpenAlex |
| NLeSC/litstudy | Herramienta independiente, Apache-2.0 | Último cambio 2025-05; PyPI 1.0.6; **no está en conda-forge** | Fuentes: arXiv, BibTeX, Crossref, CSV, DBLP, IEEE, RIS, Scopus, Semantic Scholar, Springer; **no lee OpenAlex**; módulos de red, NLP (temas) y gráficos | Cuaderno 5, solo si pasa la prueba en Python 3.12; entraría por RIS/BibTeX exportado del corpus |
| CWTSLeiden/networkanalysis | Herramienta oficial CWTS (Java), MIT | 2023 | Leiden, Louvain, CPM, diseño VOS (motor de VOSviewer) | Se describe; en Python se usa `leidenalg` (mismo algoritmo, Traag et al. 2019) |
| CWTSLeiden/publicationclassification | Herramienta oficial CWTS (Java), MIT | 2024 | Clasificación multinivel por citación directa (Waltman y van Eck 2012) + Leiden | Se describe y se **reproduce el método en Python** en el cuaderno 4 (citación directa + leidenalg) |

### 1.4 Documentación técnica

mystmd.org/guide (ya en uso), docs.openalex.org (ya en uso; el cliente del libro sigue la API actual), bibliometrix.org, nlesc.github.io/litstudy. Se citan como recursos, no como bibliografía académica.

## 2. Datos del caso

Corpus de desastres ya descargado (`datos/procesados/desastres/`, consulta Scopus del usuario traducida a OpenAlex, 2015–2024):

| Indicador | Valor |
|---|---|
| Obras | 20.806 |
| Obras por país (una obra puede tener varios) | BR 9.317 · MX 4.456 · CL 3.146 · AR 2.419 · **CO 1.891** · PE 995 |
| Con resumen / DOI / referencias | 100 % / 96,7 % / 96,1 % |
| Idioma | en 18.387 · es 1.362 · pt 1.029 |
| Autorías / autores distintos | 160.581 / 68.407 (96,2 % con institución) |
| Enlaces de referencia | 971.118 |
| Tablas | obras, obra_pais, autorias, referencias, temas, ods, financiadores |

Consecuencias para el diseño:

- Colombia es el 5.º de 6 países: la comparación es la que da sentido a especialización (RCA), normalización y colaboración.
- No hace falta una descarga nueva para los cuadernos 3–5. El 1 y el 2 sí consultan fuentes (Crossref, OpenAIRE, ROR) sobre la submuestra colombiana, con caché.
- Los datos sintéticos se limitan a ejemplos de juguete (p. ej. matriz de adyacencia de 6 nodos) y se marcan como tales.

## 3. Dependencias

| Paquete | Disponibilidad (verificada) | Decisión |
|---|---|---|
| rapidfuzz | conda-forge 3.14.7 | Añadir (ligera) |
| powerlaw | conda-forge 1.4.6; PyPI 2.0.0 | Añadir desde PyPI 2.0.0 si pixi lo resuelve; si no, conda 1.4.6 |
| sentence-transformers | conda-forge 6.3.0 (trae torch) | Añadir; medir el tamaño del entorno; en Colab ya viene |
| litstudy | Solo PyPI 1.0.6 | **Prueba en Etapa 2**; si falla en 3.12, se describe y no se ejecuta |
| bertopic | PyPI 0.17.4 | No se añade: se cita como referencia y se reproduce su idea con embeddings + clustering + c-TF-IDF propios |
| VOSviewer, Biblioshiny, networkanalysis (Java) | Aplicaciones de escritorio o Java | Se describen con capturas o salidas; no se ejecutan |
| Web of Science | Sin acceso a API | Solo descripción, con fuentes |

## 4. Matriz sección × herramienta × recurso

### Cuaderno 1. Fuentes de información científica y recuperación de datos

| Sección | Herramienta | Recursos | Referencias |
|---|---|---|---|
| 1.1 El campo | — | Glänzel, ESSS «General Introduction» | price1963, garfield1955, price1965, hood2001, fortunato2018 |
| 1.2 La cita como dato | API OpenCitations (demo de una consulta) | I4OC | garfield1955, peroni2020 |
| 1.3 Fuentes cerradas (WoS, Scopus) | Scopus (agregados ya existentes) | González-Salmón 2026 (Zenodo) | mongeon2016, visser2021 |
| 1.4 Fuentes abiertas | OpenAlex (cliente propio), Crossref REST, OpenAIRE Graph API | openalex-api-tutorials, ubvu codebooks | priem2022, hendricks2020 |
| 1.5 Epistemología y sesgos | — | Robinson-Garcia 2022 (Zenodo), Iniciativa de Barcelona | vanleeuwen2001, cespedes2025, chavarro2017 |
| 1.6 Comparación | pandas | — | martinmartin2021, visser2021 |
| 1.7 Diseño de la consulta | `consultas.py` del libro | ESSS «Designing Effective Queries» (Gauch) | — |
| **Laboratorio** | OpenAlex × Crossref × Scopus por DOI, submuestra CO + 5 países | — | — |

### Cuaderno 2. Limpieza, procesamiento y normalización

| Sección | Herramienta | Recursos | Referencias |
|---|---|---|---|
| 2.1 Anatomía de un registro | OpenAlex JSON | docs.openalex.org | priem2022 |
| 2.2 Formatos | pandas, pyarrow, DuckDB; exportar RIS/BibTeX | — | — |
| 2.3 Calidad de metadatos | — | ESSS «Accuracy and Beyond» (Stahlschmidt) | zhang2024oa, alperin2024, donner2017, cespedes2025 |
| 2.4 Limpieza y deduplicación | rapidfuzz | ubvu codebooks (calidad) | — |
| 2.5 Desambiguación de autores | rapidfuzz + ORCID | — | smalheiser2009, ferreira2012 |
| 2.6 Instituciones y países | API ROR | — | zhang2024oa |
| 2.7 Integración | DuckDB | ESSS «Data Cleaning and Harmonisation» (Thijs, Glänzel) | — |
| **Laboratorio** | base normalizada GRD CO + 5 países; error de desambiguación contra muestra manual | — | — |

### Cuaderno 3. Indicadores: leyes, citación y evaluación responsable

| Sección | Herramienta | Recursos | Referencias |
|---|---|---|---|
| 3.1 Leyes y distribuciones | powerlaw, statsmodels | — | lotka1926, bradford1934, price1963, merton1968, price1976, clauset2009 |
| 3.2 Teorías de la citación | — | — | merton1968, gilbert1977, small1978, cronin1984, leydesdorff1998, bornmann2008 |
| 3.3 Teoría de la medición | — | — | strathern1997 (Goodhart), aksnes2019 |
| 3.4 Producción y citación | pandas | openalex-api-tutorials (índice h) | hirsch2005, egghe2006 |
| 3.5 Normalización | pandas | ESSS «Subject Normalisation» (Glänzel) | waltman2016, waltman2015, ruizcastillo2015 |
| 3.6 Colaboración | pandas | — | katz1997, perianes2016 |
| 3.7 Evaluación responsable | — | Delgado-Vázquez 2025, Torres-Salinas 2019 (Zenodo) | hicks2015, wilsdon2015, DORA, CoARA |
| 3.8 bibliometrix | R (`bradford()`, `Hindex()`) | bibliometrix.org | aria2017 |
| **Laboratorio** | ajuste de Lotka y Bradford por país; ranking con 4 indicadores; colaboración internacional por año | — | — |

### Cuaderno 4. Redes y mapas del conocimiento

| Sección | Herramienta | Recursos | Referencias |
|---|---|---|---|
| 4.1 Fundamentos de redes | NetworkX (ejemplo sintético marcado) | — | newman2001 |
| 4.2 Estructura de la ciencia | — | — | price1965, price_beaver1966, crane1969 |
| 4.3 Coautoría | igraph | CSSS | katz1997, newman2001 |
| 4.4 Cocitación y acoplamiento | igraph, conteo fraccionado | — | kessler1963, small1973, boyack2010, perianes2016 |
| 4.5 Palabras asociadas | igraph | — | callon1983 |
| 4.6 Comunidades | leidenalg | networkanalysis (CWTS) | blondel2008, traag2019 |
| 4.7 Mapas y herramientas | plotly; VOSviewer descrito | Robinson-Garcia 2026 (Zenodo), publicationclassification | vaneck2010, waltman2012dc, chen2006, borner2003 |
| **Laboratorio** | coautoría institucional; acoplamiento + Leiden con etiquetas; estabilidad frente a la resolución; citación directa al estilo CWTS | — | — |

### Cuaderno 5. Texto, IA y de la ciencia a la política

| Sección | Herramienta | Recursos | Referencias |
|---|---|---|---|
| 5.1 Texto como dato | spaCy, nltk | — | — |
| 5.2 Frecuencias y similitud | scikit-learn (TF-IDF) | — | — |
| 5.3 Modelado de temas | scikit-learn (LDA), sentence-transformers + clustering | — | blei2003, grootendorst2022, reimers2019 |
| 5.4 Especialización (RCA) | pandas | — | balassa1965 |
| 5.5 Dinámica temporal | implementación propia de ráfagas | — | kleinberg2003 |
| 5.6 IA en cienciometría | litstudy (si pasa la prueba) | González-Salmón 2024 (Zenodo), ESSS día de texto | heldens2022, cohen1960 |
| 5.7 Ciencia y política | — | — | weiss1979, bornmann2013, szomszor2022, gibbons1994, etzkowitz2000, lundvall1992 |
| **Laboratorio integrador** | temas por embeddings; RCA de CO frente a los 5; tendencias; vacíos; nota de política de una página | — | — |

## 5. Bibliografía inicial verificada en OpenAlex

`✓` = título, año y autor coinciden. Las obras sin DOI existen en OpenAlex; se citan como libro o informe.

| Clave | Referencia | DOI |
|---|---|---|
| price1963 | Price, D. J. de S. (1963). *Little Science, Big Science*. Columbia UP | 10.7312/pric91844 ✓ |
| garfield1955 | Garfield (1955). Citation indexes for science. *Science* | 10.1126/science.122.3159.108 ✓ |
| price1965 | Price (1965). Networks of scientific papers. *Science* | 10.1126/science.149.3683.510 ✓ |
| price_beaver1966 | Price y Beaver (1966). Collaboration in an invisible college. *American Psychologist* | 10.1037/h0024051 ✓ |
| hood2001 | Hood y Wilson (2001). The literature of bibliometrics, scientometrics, and informetrics. *Scientometrics* | 10.1023/a:1017919924342 ✓ |
| fortunato2018 | Fortunato et al. (2018). Science of science. *Science* | 10.1126/science.aao0185 ✓ |
| mongeon2016 | Mongeon y Paul-Hus (2016). Journal coverage of WoS and Scopus. *Scientometrics* | 10.1007/s11192-015-1765-5 ✓ |
| martinmartin2021 | Martín-Martín et al. (2021). Google Scholar, Microsoft Academic, Scopus, Dimensions, WoS, and OpenCitations’ COCI. *Scientometrics* | 10.1007/s11192-020-03690-4 ✓ |
| visser2021 | Visser, van Eck y Waltman (2021). Large-scale comparison of bibliographic data sources. *QSS* | 10.1162/qss_a_00112 ✓ |
| priem2022 | Priem, Piwowar y Orr (2022). OpenAlex. arXiv | 10.48550/arxiv.2205.01833 ✓ |
| hendricks2020 | Hendricks et al. (2020). Crossref. *QSS* | 10.1162/qss_a_00022 ✓ |
| peroni2020 | Peroni y Shotton (2020). OpenCitations. *QSS* | 10.1162/qss_a_00023 ✓ |
| vanleeuwen2001 | van Leeuwen et al. (2001). Language biases in the coverage of the SCI. *Scientometrics* | 10.1023/a:1010549719484 ✓ |
| cespedes2025 | Céspedes et al. (2025). Evaluating the linguistic coverage of OpenAlex. *JASIST* | 10.1002/asi.24979 ✓ |
| chavarro2017 | Chavarro, Tang y Ràfols (2017). Why researchers publish in non-mainstream journals. *Research Policy* | 10.1016/j.respol.2017.08.002 ✓ |
| smalheiser2009 | Smalheiser y Torvik (2009). Author name disambiguation. *ARIST* | 10.1002/aris.2009.1440430113 ✓ |
| ferreira2012 | Ferreira, Gonçalves y Laender (2012). A brief survey of automatic methods for author name disambiguation. *SIGMOD Record* | 10.1145/2350036.2350040 ✓ |
| zhang2024oa | Zhang et al. (2024). Missing institutions in OpenAlex. *Scientometrics* | 10.1007/s11192-023-04923-y ✓ |
| alperin2024 | Alperin et al. (2024). An analysis of the suitability of OpenAlex for bibliometric analyses. arXiv | 10.48550/arxiv.2404.17663 ✓ |
| donner2017 | Donner (2017). Document type assignment accuracy in WoS. *Scientometrics* | 10.1007/s11192-017-2483-y ✓ |
| lotka1926 | Lotka (1926). The frequency distribution of scientific productivity. *J. Washington Acad. Sci.* | sin DOI ✓ |
| bradford1934 | Bradford (1934). Sources of information on specific subjects. *Engineering*; reimpr. 1985 *J. Inf. Sci.* | 10.1177/016555158501000407 ✓ |
| merton1968 | Merton (1968). The Matthew effect in science. *Science* | 10.1126/science.159.3810.56 ✓ |
| price1976 | Price (1976). A general theory of bibliometric and other cumulative advantage processes. *JASIS* | 10.1002/asi.4630270505 ✓ |
| clauset2009 | Clauset, Shalizi y Newman (2009). Power-law distributions in empirical data. *SIAM Review* | 10.1137/070710111 ✓ |
| gilbert1977 | Gilbert (1977). Referencing as persuasion. *Social Studies of Science* | 10.1177/030631277700700112 ✓ |
| small1978 | Small (1978). Cited documents as concept symbols. *Social Studies of Science* | 10.1177/030631277800800305 ✓ |
| cronin1984 | Cronin (1984). *The Citation Process*. Taylor Graham | sin DOI ✓ |
| leydesdorff1998 | Leydesdorff (1998). Theories of citation? *Scientometrics* | 10.1007/bf02458391 ✓ |
| bornmann2008 | Bornmann y Daniel (2008). What do citation counts measure? *J. Documentation* | 10.1108/00220410810844150 ✓ |
| aksnes2019 | Aksnes, Langfeldt y Wouters (2019). Citations, citation indicators, and research quality. *SAGE Open* | 10.1177/2158244019829575 ✓ |
| strathern1997 | Strathern (1997). ‘Improving ratings’: audit in the British University system. *European Review* (formulación de la ley de Goodhart) | 10.1017/s1062798700002660 ✓ |
| hirsch2005 | Hirsch (2005). An index to quantify an individual’s scientific research output. *PNAS* | 10.1073/pnas.0507655102 ✓ |
| egghe2006 | Egghe (2006). Theory and practise of the g-index. *Scientometrics* | 10.1007/s11192-006-0144-7 ✓ |
| waltman2016 | Waltman (2016). A review of the literature on citation impact indicators. *J. Informetrics* | 10.1016/j.joi.2016.02.007 ✓ |
| waltman2015 | Waltman y van Eck (2015). Field-normalized citation impact indicators and the choice of an appropriate counting method. *J. Informetrics* | 10.1016/j.joi.2015.08.001 ✓ |
| ruizcastillo2015 | Ruiz-Castillo y Waltman (2015). Field-normalized citation impact indicators using algorithmically constructed classification systems. *J. Informetrics* | 10.1016/j.joi.2014.11.010 ✓ |
| hicks2015 | Hicks et al. (2015). The Leiden Manifesto for research metrics. *Nature* | 10.1038/520429a ✓ |
| wilsdon2015 | Wilsdon et al. (2015). *The Metric Tide*. HEFCE | 10.13140/rg.2.1.4929.1363 ✓ |
| dora2013 | DORA (2013). San Francisco Declaration on Research Assessment | sfdora.org (sin DOI propio) |
| coara2022 | CoARA (2022). Agreement on Reforming Research Assessment | coara.eu (sin DOI) |
| katz1997 | Katz y Martin (1997). What is research collaboration? *Research Policy* | 10.1016/s0048-7333(96)00917-1 ✓ |
| perianes2016 | Perianes-Rodríguez, Waltman y van Eck (2016). Constructing bibliometric networks: full and fractional counting. *J. Informetrics* | 10.1016/j.joi.2016.10.006 ✓ |
| aria2017 | Aria y Cuccurullo (2017). bibliometrix. *J. Informetrics* | 10.1016/j.joi.2017.08.007 ✓ |
| kessler1963 | Kessler (1963). Bibliographic coupling between scientific papers. *American Documentation* | 10.1002/asi.5090140103 ✓ |
| small1973 | Small (1973). Co-citation in the scientific literature. *JASIS* | 10.1002/asi.4630240406 ✓ |
| crane1969 | Crane (1969). Social structure in a group of scientists: a test of the “invisible college” hypothesis. *ASR* | 10.2307/2092499 ✓ |
| callon1983 | Callon et al. (1983). From translations to problematic networks: co-word analysis. *Social Science Information* | 10.1177/053901883022002003 ✓ |
| boyack2010 | Boyack y Klavans (2010). Co-citation, bibliographic coupling, and direct citation. *JASIST* | 10.1002/asi.21419 ✓ |
| newman2001 | Newman (2001). The structure of scientific collaboration networks. *PNAS* | 10.1073/pnas.98.2.404 ✓ |
| blondel2008 | Blondel et al. (2008). Fast unfolding of communities in large networks. *J. Stat. Mech.* | 10.1088/1742-5468/2008/10/p10008 ✓ |
| traag2019 | Traag, Waltman y van Eck (2019). From Louvain to Leiden. *Scientific Reports* | 10.1038/s41598-019-41695-z ✓ |
| waltman2012dc | Waltman y van Eck (2012). A new methodology for constructing a publication-level classification system of science. *JASIST* | 10.1002/asi.22748 ✓ |
| vaneck2010 | van Eck y Waltman (2010). Software survey: VOSviewer. *Scientometrics* | 10.1007/s11192-009-0146-3 ✓ |
| chen2006 | Chen (2006). CiteSpace II. *JASIST* | 10.1002/asi.20317 ✓ |
| borner2003 | Börner, Chen y Boyack (2003). Visualizing knowledge domains. *ARIST* | 10.1002/aris.1440370106 ✓ |
| blei2003 | Blei, Ng y Jordan (2003). Latent Dirichlet allocation. *JMLR* | sin DOI ✓ |
| grootendorst2022 | Grootendorst (2022). BERTopic. arXiv | 10.48550/arxiv.2203.05794 ✓ |
| reimers2019 | Reimers y Gurevych (2019). Sentence-BERT. *EMNLP-IJCNLP* | 10.18653/v1/d19-1410 ✓ |
| kleinberg2003 | Kleinberg (2003). Bursty and hierarchical structure in streams. *DMKD* | 10.1023/a:1024940629314 ✓ |
| heldens2022 | Heldens et al. (2022). litstudy. *SoftwareX* | 10.1016/j.softx.2022.101207 ✓ |
| cohen1960 | Cohen (1960). A coefficient of agreement for nominal scales. *EPM* | 10.1177/001316446002000104 ✓ |
| balassa1965 | Balassa (1965). Trade liberalisation and “revealed” comparative advantage. *Manchester School* | 10.1111/j.1467-9957.1965.tb00050.x ✓ |
| weiss1979 | Weiss (1979). The many meanings of research utilization. *Public Administration Review* | 10.2307/3109916 ✓ |
| bornmann2013 | Bornmann (2013). What is societal impact of research and how can it be assessed? *JASIST* | 10.1002/asi.22803 ✓ |
| szomszor2022 | Szomszor y Adie (2022). Overton: a bibliometric database of policy document citations. *QSS* | 10.1162/qss_a_00204 ✓ |
| gibbons1994 | Gibbons et al. (1994). *The New Production of Knowledge*. SAGE | sin DOI del libro ✓ |
| etzkowitz2000 | Etzkowitz y Leydesdorff (2000). The dynamics of innovation. *Research Policy* | 10.1016/s0048-7333(99)00055-4 ✓ |
| lundvall1992 | Lundvall (ed.) (1992). *National Systems of Innovation*. Pinter | sin DOI ✓ |

Correcciones encontradas al verificar (DOI que se recordaban mal): Ferreira 2012 (…052 → …040), Donner 2017 (…2391-1 → …2483-y), Leydesdorff 1998 (…394 es Egghe → …391), Crane 1972 (libro no encontrado → artículo de 1969 + Price y Beaver 1966), Szomszor 2022 (DOI de QSS). Sin estas comprobaciones habrían entrado cinco citas erróneas.

## 6. Riesgos y decisiones abiertas

1. **litstudy** no lee OpenAlex y no está en conda-forge: si no funciona en 3.12, la sección 5.6 lo describe con su artículo y no lo ejecuta.
2. **sentence-transformers** trae torch (cientos de MB): en local se instala en un entorno pixi opcional (`feature` aparte) para no inflar el entorno base y en Colab ya está.
3. **APIs nuevas** (Crossref, OpenAIRE, ROR, OpenCitations): todas con caché en `datos/crudos/` como el cliente OpenAlex; correo de contacto genérico en el User-Agent, sin datos personales.
4. **Absorber el cap. 0:** sus secciones pasan a los cuadernos 1 (campos, fuentes), 3 (leyes, indicadores) y 5 (de la ciencia a la política); `capitulos/00-fundamentos.md` pasa a `_archivo/` y su URL a `redirecciones/`.
5. **Numeración (decidido 2026-12-14):** «Módulo 1» … «Módulo 5» (`title: "Módulo N. …"`, `short_title: "MN. …"`), para no chocar con los capítulos 1–12 de agro.
6. **Altmetría** no tiene cuaderno propio: recuadro en el 5 con el material de Robinson-Garcia.

## 7. Siguiente: Etapa 2 (infraestructura)

- Añadir dependencias (rapidfuzz, powerlaw, sentence-transformers en feature opcional) y probar litstudy.
- Clientes con caché para Crossref, OpenAIRE, ROR y OpenCitations en `src/cienciometria/`.
- Carpeta `metodos/` (o el nombre que se decida) + `fuentes/metodos/` + entradas en `myst.yml`, `index.md` y `construir_css.py`.
- Referencias de la sección 5 a `references.bib`.

## 8. Etapa 2 hecha (2026-12-14)

- Dependencias: rapidfuzz y powerlaw 2.0 en el entorno base; entorno `ia` con sentence-transformers 6.3 (torch 2.15) y litstudy 1.0.6 (+ bibtexparser<2). litstudy probado con 300 resúmenes de Colombia: NMF da temas coherentes (riesgo sísmico urbano, erosión costera del Caribe, petrología volcánica).
- Hallazgos para los módulos: (a) 125 de 300 registros colombianos no traen resumen útil aunque el campo no es nulo (Módulo 2); (b) la consulta trae petrología volcánica sin relación con riesgo (precisión, Módulo 1); (c) para un mismo DOI, Crossref declara 68 referencias y OpenCitations 28 (Módulo 1).
- Clientes `abiertas.py` probados: Crossref, OpenAIRE (obra por DOI), ROR (emparejamiento de afiliaciones: «Universidad Nacional de Colombia, Bogotá» → National University of Colombia, score 1.0, chosen), OpenCitations (referencias y citas).
- 58 referencias nuevas en `references.bib` (52 con BibTeX de doi.org, 6 a mano). Total 75.
- Esqueletos de los 5 módulos ejecutados; sección en `myst.yml`, tarjetas en `index.md`, íconos (library, filter, sigma, waypoints, brain-circuit; carpeta graduation-cap). `myst build --html` sin advertencias nuevas.
- Pendiente para la Etapa 3: escribir los módulos (uno a la vez) y absorber el cap. 0.

## 9. Etapas 3–5 hechas (2026-12-14, noche)

- **Etapa 3:** los cinco módulos escritos y ejecutados con datos reales; cada interpretación se reescribió con las cifras obtenidas (no se dejó ninguna afirmación sin respaldo en las salidas). Hallazgos principales: OpenAlex encuentra 19–56 % más artículos que Scopus pero solo la mitad de los DOI coincide; 30 % de los registros sin resumen en abierto, concentrados en revistas de Elsevier; Lotka con α 2,2–2,6 y mejor ajuste lognormal; Bradford 79 : 443 : 3.780 revistas; colaboración internacional y PP top 10 % ordenan igual a los países; UNAL es el principal puente; falsos positivos de la consulta (recuperación de petróleo, COVID-19, geología de cuencas); kappa 0,75 entre reglas y embeddings.
- **Etapa 4:** cap. 0 absorbido (nota de Google Scholar y recuadro de bases de datos con IA pasan al Módulo 1; leyes interactivas al 3; cadena ciencia–política al 5), archivado y con redirección; introducción de desastres actualizada; tarjetas, íconos y toc.
- **Etapa 5:** `myst build --html` sin advertencias nuevas y con todas las citas resueltas; los 9 «errores» de los JSON son vistas previas de enlaces a GitHub, no enlaces rotos. Módulos 1–4 ejecutados en entorno limpio con `requirements-colab.txt`.
