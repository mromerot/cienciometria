# -*- coding: utf-8 -*-
# ---
# jupyter:
#   kernelspec:
#     display_name: R
#     language: R
#     name: ir
# ---

# %% [markdown]
# ---
# title: "Capítulo 9. Bibliometría en R: bibliometrix, tidyverse e igraph"
# short_title: "9. Bibliometría en R"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/capitulos/09-bibliometrix-r.ipynb)
#
# **bibliometrix** (Aria y Cuccurullo, 2017) es el paquete de referencia para la bibliometría en R. Lee exportaciones de Scopus, Web of Science, Dimensions, Lens, PubMed y OpenAlex, y ofrece análisis descriptivos, leyes clásicas, redes y mapas temáticos. Su interfaz gráfica, `biblioshiny()`, es útil para explorar; el código es lo que hace el análisis **reproducible**.
#
# **Qué vas a practicar.**
# 1. Descargar desde OpenAlex con **openalexR** y convertir al formato de bibliometrix.
# 2. Producir el resumen descriptivo estándar de un análisis bibliométrico.
# 3. Contrastar la ley de Lotka y analizar la colaboración entre países.
# 4. Construir un **mapa temático** (cuadrantes de Callon) y una red con **igraph**.
# 5. Graficar con **ggplot2** siguiendo las mismas reglas de diseño del libro.
#
# :::{note} Teoría y contexto
# La teoría de los indicadores y las leyes bibliométricas está en el [Módulo 3](../modulos/03-indicadores.ipynb), y la de las redes y los mapas temáticos, en el [Módulo 4](../modulos/04-redes.ipynb). Este capítulo hace en R lo que los módulos hacen en Python.
# :::

# %% tags=["colab"]
# Para ejecutar en Google Colab (entorno de ejecución R): clona el libro e instala los paquetes.
# Fuera de Colab esta celda no hace nada. La primera vez tarda unos minutos.
if (nzchar(Sys.getenv("COLAB_RELEASE_TAG")) || dir.exists("/content/sample_data")) {  # detecta si corre en Colab: variable propia de Colab, o carpeta de ejemplo que solo existe ahí
  if (!dir.exists("/content/cienciometria"))  # si el repo no está clonado todavía...
    system("git clone -q --depth 1 https://github.com/mromerot/cienciometria /content/cienciometria")  # ...lo clona (solo la última versión, --depth 1)
  setwd("/content/cienciometria/capitulos")  # se mueve a capitulos/ para que las rutas relativas del cuaderno (p. ej. "..") funcionen igual que en local
  # binarios precompilados de Posit Package Manager para Ubuntu: evitan compilar desde código fuente
  options(repos = c(CRAN = sprintf("https://packagemanager.posit.co/cran/__linux__/%s/latest",
                                   system("lsb_release -cs", intern = TRUE))),  # repositorio de paquetes con binarios ya compilados para la versión de Ubuntu de Colab
          HTTPUserAgent = sprintf("R/%s R (%s)", getRversion(),
                                  paste(getRversion(), R.version["platform"], R.version["arch"], R.version["os"])))  # identifica la versión de R ante ese repositorio, como exige Posit Package Manager
  # bibliotecas del sistema que piden igraph y pdftools (dependencia de bibliometrix) y que Colab no trae
  system("apt-get install -y -qq libglpk40 libpoppler-cpp-dev > /dev/null 2>&1")
  faltan <- setdiff(c("openalexR", "bibliometrix", "tidyverse", "igraph"), rownames(installed.packages()))  # paquetes de la lista que todavía no están instalados
  if (length(faltan)) install.packages(faltan)  # instala solo los que faltan
  message("✔ Entorno listo")
}

# %%
suppressPackageStartupMessages({  # oculta los mensajes de carga de cada paquete (son solo informativos, no afectan el resultado)
  library(openalexR); library(bibliometrix); library(tidyverse); library(igraph)  # los cuatro paquetes del capítulo: openalexR (descarga desde OpenAlex), bibliometrix (análisis bibliométrico), tidyverse (datos y ggplot2), igraph (redes)
})
options(repr.plot.width = 9, repr.plot.height = 5.5, repr.plot.res = 120, width = 120)  # tamaño/resolución por defecto de los gráficos del cuaderno y ancho de las tablas impresas en consola
raiz <- normalizePath("..")  # ruta absoluta a la raíz del repo (un nivel arriba de capitulos/)
cache <- file.path(raiz, "datos", "crudos", "openalexR_CO.rds")  # archivo de caché propio de este capítulo (.rds, formato nativo de R; distinto del .jsonl.gz que usa el cliente Python del capítulo 1)

# %% [markdown]
# ## 1. Descarga con openalexR (con caché)
#
# Este capítulo es independiente de los capítulos 2-8: no reutiliza las tablas Parquet de `datos/procesados/` que deja el capítulo 1, sino que vuelve a pedir los mismos datos a OpenAlex, ahora en R con **openalexR**, y los guarda en su propia caché (`datos/crudos/openalexR_CO.rds`). El resultado de esta sección, el data frame `w`, queda solo en la sesión de R hasta que se convierte al formato de bibliometrix en la sección 2.
#
# La clave de la API se lee de la variable `OPENALEX_API_KEY` o del archivo `~/.config/openalex/api_key`, nunca del cuaderno. La consulta es la misma del capítulo 1, solo para Colombia.

# %%
if (!file.exists(cache)) {  # solo descarga si todavía no existe el archivo de caché
  k <- Sys.getenv("OPENALEX_API_KEY")  # intenta leer la clave de la API desde la variable de entorno
  if (k == "") k <- trimws(readLines(path.expand("~/.config/openalex/api_key"), warn = FALSE)[1])  # si no hay variable, la busca en el archivo de configuración y quita espacios en blanco
  options(openalexR.apikey = k)  # registra la clave para que openalexR la use en sus llamadas (acelera el límite de peticiones; sin clave también funciona, pero más lento)
  w <- oa_fetch(entity = "works",  # pide a OpenAlex las obras de tipo "works" que cumplan el filtro
                title_and_abstract.search = '"food security"|"food systems"|"agricultural innovation"',  # tema en título o resumen
                authorships.countries = "CO", publication_year = "2015-2024", type = "article",  # autoría en Colombia, rango de años, solo artículos
                verbose = FALSE)  # no imprime el progreso de la paginación
  saveRDS(w, cache)  # guarda el resultado en la caché, en formato .rds
}
w <- readRDS(cache)  # carga el resultado desde la caché (recién creada o ya existente)
cat("Registros descargados:", nrow(w), "\n")  # imprime cuántas filas (artículos) se descargaron

# %% [markdown]
# ## 2. Del formato de openalexR al de bibliometrix
#
# bibliometrix trabaja con un *data frame* de etiquetas de dos letras heredadas de Web of Science: `AU` autores, `TI` título, `SO` revista, `PY` año, `TC` citas, `DE` palabras clave, `ID` descriptores, `CR` referencias, `AU_UN` instituciones, `AU_CO` países, `SR` referencia corta. El resultado de esta sección, el data frame `M`, queda solo en la sesión de R: no se guarda en disco hasta la sección 8, cuando se exportan los objetos que derivan de él.
#
# :::{warning}
# **Problema conocido.** La función `oa2bibliometrix()` de la versión instalada está obsoleta y asigna los mismos autores a todos los registros, lo que invalida Lotka y las redes. Por eso la conversión se hace a mano. Revisar que una conversión tenga sentido (¿cuántos autores distintos hay?) es parte del control de calidad.
# :::

# %%
unir <- function(x) paste(unique(na.omit(x[x != ""])), collapse = ";")  # función auxiliar: quita vacíos y NA, deja valores únicos y los junta con ";" (el separador que espera bibliometrix dentro de un mismo campo)
a_bibliometrix <- function(w) {  # conversión propia al formato de bibliometrix: se hace a mano porque oa2bibliometrix() (la función oficial del paquete) está rota en la versión instalada y repite los mismos autores en todas las filas
  M <- tibble(  # arma la tabla final, una fila por artículo, con las columnas de dos letras que usa bibliometrix
    AU = map_chr(w$authorships, ~ unir(toupper(.x$display_name))),  # AU (autores): junta los nombres de todos los autores del artículo, en mayúsculas
    AU_UN = map_chr(w$authorships, ~ unir(toupper(unlist(map(.x$affiliations, "display_name"))))),  # AU_UN (instituciones): junta los nombres de todas las afiliaciones del artículo
    AU_CO = map_chr(w$authorships, ~ unir(unlist(map(.x$affiliations, "country_code")))),  # AU_CO (países de los autores): junta los códigos de país de todas las afiliaciones, sin repetir
    AU1_CO = map_chr(w$authorships, ~ { p <- unlist(map(.x$affiliations, "country_code")[1]); if (length(p)) p[1] else NA_character_ }),  # AU1_CO (país del primer autor): código de país de la primera afiliación listada; NA si no hay ninguna
    TI = toupper(w$title), AB = toupper(coalesce(w$abstract, "")), SO = toupper(w$source_display_name),  # TI (título), AB (resumen, vacío si falta) y SO (revista), en mayúsculas como exige el formato
    PY = as.integer(w$publication_year), TC = as.integer(w$cited_by_count),  # PY (año de publicación) y TC (citas totales), como enteros
    DE = map_chr(w$keywords, ~ if (is.data.frame(.x)) unir(toupper(.x$display_name)) else ""),  # DE (palabras clave de autor): junta las palabras clave si vienen como tabla; si no, queda vacío
    ID = map_chr(w$topics, ~ if (is.data.frame(.x)) unir(toupper(.x$display_name)) else ""),  # ID (descriptores, equivalente a "Keywords Plus"): junta los temas que OpenAlex asignó al artículo
    CR = map_chr(w$referenced_works, ~ unir(sub("https://openalex.org/", "", .x))),  # CR (referencias citadas): ids de las obras citadas, sin el prefijo de la URL de OpenAlex
    DI = sub("https://doi.org/", "", w$doi), DT = "ARTICLE", DB = "OPENALEX")  # DI (DOI sin prefijo), DT (tipo de documento, fijo porque el filtro ya trae solo artículos) y DB (base de datos de origen)
  M$C1 <- M$AU_UN  # C1 (afiliaciones) es el nombre que usan algunas funciones de bibliometrix para lo mismo que AU_UN; se duplica para evitar errores
  M$SR <- make.unique(paste(sub(";.*", "", M$AU), M$PY, M$SO, sep = ", "))  # SR (referencia corta): primer autor + año + revista; make.unique evita duplicados si coinciden los tres datos
  M <- as.data.frame(M); rownames(M) <- M$SR  # pasa a data.frame base y usa SR como nombre de fila: bibliometrix identifica cada artículo por su nombre de fila, no por un id numérico
  class(M) <- c("bibliometrixDB", "data.frame")  # agrega la clase que bibliometrix espera para reconocer la tabla como suya
  M  # devuelve la tabla ya convertida
}
M <- a_bibliometrix(w)  # aplica la conversión a los datos descargados en la sección 1
n_autores <- n_distinct(unlist(strsplit(M$AU, ";")))  # separa la columna AU por ";" y cuenta cuántos autores distintos quedaron en total
cat("Artículos:", nrow(M), "| autores distintos:", n_autores, "\n")  # imprime artículos y autores distintos, para revisar que la conversión tenga sentido
stopifnot(n_autores > nrow(M))  # control: debe haber más autores que artículos

# %% [markdown]
# ## 3. Resumen descriptivo bibliométrico
#
# A partir de `M` (la tabla construida en la sección 2, que solo vive en esta sesión de R), `biblioAnalysis()` calcula los indicadores estándar de un análisis bibliométrico y `summary()` los organiza en tablas; `res` y `s` también quedan solo en memoria, no se guardan en disco.

# %%
res <- biblioAnalysis(M, sep = ";")  # calcula los indicadores bibliométricos básicos de M (producción, autores, citas, colaboración); sep indica que varios valores en un mismo campo (p. ej. autores) están separados por ";"
s <- summary(res, k = 10, pause = FALSE, verbose = FALSE)  # organiza esos indicadores en tablas; k limita algunos rankings a los 10 primeros, pause/verbose en FALSE evitan que pida intervención o imprima de más
s$MainInformationDF |> as_tibble() |> slice(1:20)  # tabla de "información principal" del corpus, convertida a tibble y mostrando sus primeras 20 filas

# %%
s$MostProdCountries |> as_tibble()  # países con más artículos (Articles) y su proporción (Freq), repartidos entre artículos de un solo país (SCP) y de colaboración internacional (MCP)

# %% [markdown]
# ## 4. Ley de Lotka
#
# `lotka()` estima el exponente $\beta$ y lo contrasta con el teórico ($\beta = 2$) mediante una prueba de Kolmogórov–Smirnov. El resultado, `L`, es una lista de R que queda solo en esta sesión; no se exporta. Compara con el resultado de Python en el capítulo 2 (allí el corpus incluye los seis países).

# %%
L <- lotka(M)  # ajusta la ley de Lotka (relación entre número de artículos y número de autores que escribieron esa cantidad) y la compara con el valor teórico β = 2
cat("β estimado =", round(L$Beta, 2), "| C =", round(L$C, 3), "| R² =", round(L$R2, 3),
    "| p (KS vs. β = 2) =", signif(L$p.value, 3), "\n")  # exponente estimado, constante C, R² del ajuste y p-valor de la prueba KS contra β = 2 (p alto = no se rechaza que siga la ley teórica)
L$AuthorProd |> as_tibble() |> head(6)  # productividad de autores: cuántos autores escribieron 1, 2, 3… artículos, observado vs. teórico; primeras 6 filas

# %% [markdown]
# ## 5. Producción anual con ggplot2
#
# El gráfico se genera y se muestra en el cuaderno; a diferencia de la tabla y la red de las secciones 3 y 6, no se guarda como archivo (la sección 8 solo exporta esas dos).

# %%
anual <- M |> count(PY, name = "articulos") |> filter(!is.na(PY))  # cuenta artículos por año de publicación (PY) y descarta filas sin año
ggplot(anual, aes(PY, articulos)) +  # inicia el gráfico: eje x = año, eje y = artículos
  geom_line(linewidth = 0.9, colour = "#257de0") +  # línea que conecta los puntos de cada año
  geom_point(size = 2.6, colour = "#257de0") +  # un punto por año, sobre la línea
  geom_text(data = slice_tail(anual, n = 1), aes(label = articulos), vjust = -1, size = 3.5) +  # etiqueta con el valor numérico solo en el último año, un poco por encima del punto
  scale_x_continuous(breaks = 2015:2024) +  # fuerza una marca en el eje x por cada año del rango
  labs(title = "Artículos de Colombia por año", x = NULL, y = "Artículos",
       caption = "Fuente: OpenAlex (CC0) vía openalexR. Seguridad alimentaria, sistemas alimentarios e innovación agrícola.") +  # título, sin etiqueta en el eje x, etiqueta del eje y y nota de fuente al pie
  theme_minimal(base_size = 12) +  # tema minimalista del libro, con tamaño de letra base 12
  theme(panel.grid.minor = element_blank(), plot.caption = element_text(colour = "#666666", hjust = 0))  # quita las líneas de cuadrícula menores y alinea la nota de fuente a la izquierda, en gris

# %% [markdown]
# ## 6. Colaboración entre países con tidyverse e igraph
#
# El campo `AU_CO` trae los países (código ISO) de los autores de cada artículo. Con tidyverse se pasan a pares de países por artículo y se cuentan; igraph construye la red y calcula las centralidades. Con datos de Scopus o WoS, lo mismo se obtiene con `biblioNetwork(M, analysis = "collaboration", network = "countries")`; esa función de bibliometrix falla con datos de OpenAlex, por eso aquí se construye la red a mano. El resultado, el grafo `g`, vive solo en la sesión de R hasta que se exporta en la sección 8.

# %%
pais_art <- M |> transmute(id = SR, pais = strsplit(AU_CO, ";")) |>  # de cada artículo (id = SR) separa AU_CO (países de los autores, unidos por ";") en una lista de países
  unnest(pais) |>  # convierte esa lista en una fila por cada país, repitiendo el id del artículo
  mutate(pais = trimws(pais)) |> filter(pais != "", !is.na(pais)) |> distinct()  # quita espacios sobrantes, descarta vacíos o sin país, y elimina pares artículo-país repetidos
aristas <- pais_art |> inner_join(pais_art, by = "id", suffix = c("_a", "_b"), relationship = "many-to-many") |>  # cruza la tabla consigo misma por artículo, para obtener todas las combinaciones de países coautores del mismo artículo
  filter(pais_a < pais_b) |> count(pais_a, pais_b, name = "weight")  # se queda con un solo orden de cada par (evita A-B y B-A por separado, y A-A) y cuenta en cuántos artículos coincide cada par: ese conteo es el peso (weight) del vínculo
g <- graph_from_data_frame(aristas, directed = FALSE)  # construye la red no dirigida de igraph; no con biblioNetwork(M, network = "countries") de bibliometrix, porque esa función falla con datos de OpenAlex
cat("Países:", vcount(g), "| vínculos:", ecount(g), "\n")  # cuántos países (nodos) y cuántos vínculos (aristas) tiene la red
tibble(pais = V(g)$name, grado = degree(g), fuerza = strength(g),  # nombre de cada país, su grado (países con los que colabora) y su fuerza (suma de los pesos de sus vínculos)
       intermediacion = round(betweenness(g, weights = 1 / E(g)$weight, normalized = TRUE), 3)) |>  # intermediación (betweenness): qué tanto un país es puente entre otros dos; se usa el inverso del peso porque igraph trata los pesos como "distancias"
  arrange(desc(fuerza)) |> head(12)  # ordena de mayor a menor fuerza y muestra los 12 países más conectados

# %%
# Gráfico con igraph: 25 países con mayor fuerza de colaboración y comunidades de Louvain
# (networkPlot() de bibliometrix falla con la versión instalada de igraph; dibujarlo a mano da más control)
g25 <- induced_subgraph(g, order(strength(g), decreasing = TRUE)[1:min(25, vcount(g))])  # se queda con el subgrafo de los 25 países de mayor fuerza (o todos, si hay menos de 25), para que el gráfico no quede ilegible
com <- cluster_louvain(g25, weights = E(g25)$weight)  # detecta comunidades (países que colaboran más entre sí que con el resto) con el algoritmo de Louvain, usando el peso de cada vínculo
paleta <- c("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")  # colores del libro, uno por comunidad (se reciclan si hay más de 8)
set.seed(3)  # fija la semilla aleatoria para que el layout del grafo sea el mismo cada vez que se corre esta celda
par(mar = c(1, 1, 3, 1))  # reduce los márgenes del gráfico base de R, dejando espacio arriba solo para el título
plot(g25, layout = layout_with_fr(g25, weights = log1p(E(g25)$weight)),  # dibuja la red con el algoritmo de resortes de Fruchterman-Reingold; el logaritmo del peso (log1p evita log(0)) evita que los vínculos más fuertes aplasten a los demás en el layout
     vertex.size = 4 + 14 * sqrt(strength(g25) / max(strength(g25))),  # tamaño de cada nodo proporcional a la raíz de su fuerza relativa (la raíz evita que los países más fuertes se vean desproporcionados)
     vertex.color = paleta[(membership(com) - 1) %% 8 + 1], vertex.frame.color = "white",  # color de cada nodo según su comunidad de Louvain, con borde blanco
     vertex.label = V(g25)$name, vertex.label.cex = 0.7, vertex.label.color = "#191919", vertex.label.family = "sans",  # etiqueta de cada nodo (código de país): tamaño, color y tipo de letra
     edge.width = 0.4 + 3 * E(g25)$weight / max(E(g25)$weight), edge.color = adjustcolor("#999999", 0.5),  # grosor de cada vínculo proporcional a su peso relativo; gris semitransparente para no saturar el gráfico
     main = "Colaboración internacional (25 países con más vínculos; color = comunidad de Louvain)")  # título del gráfico

# %% [markdown]
# ## 7. Mapa temático (cuadrantes de Callon)
#
# Agrupa palabras clave en temas y los ubica según **centralidad** (relevancia para el campo) y **densidad** (desarrollo interno): temas motores, de nicho, emergentes o en declive, y temas básicos. Es una de las salidas más usadas en informes de vigilancia. El resultado, `tm` (el mapa `tm$map` y la tabla `tm$clusters`), queda solo en esta sesión; no se exporta en la sección 8.

# %%
campo <- if (sum(nchar(M$DE) > 0, na.rm = TRUE) > 100) "DE" else "ID"  # elige qué columna usar como palabras clave: DE (de autor) si hay más de 100 artículos que la tienen llena, o ID (descriptores de OpenAlex) si no
tm <- tryCatch(thematicMap(M, field = campo, n = 250, minfreq = 5, stemming = FALSE, size = 0.5, repel = TRUE),  # construye el mapa temático: agrupa hasta 250 palabras clave (con al menos 5 apariciones) en clústeres y calcula su centralidad y densidad; repel evita que las etiquetas se superpongan
               error = function(e) { message("thematicMap: ", conditionMessage(e)); NULL })  # si la función falla (p. ej. con muy pocos datos), muestra el error en vez de detener el cuaderno y deja tm en NULL
if (!is.null(tm)) {  # solo sigue si el mapa se pudo construir
  print(tm$map)  # muestra el gráfico de cuadrantes (centralidad vs. densidad)
  tm$clusters |> as_tibble() |> select(any_of(c("name", "freq", "rcentrality", "rdensity", "group"))) |> arrange(desc(freq))  # clústeres de temas con frecuencia, centralidad, densidad y cuadrante (group), ordenados por frecuencia
}

# %% [markdown]
# ## 8. Exportar resultados a CSV y GraphML
#
# Hasta aquí todos los resultados de este capítulo (`s`, `L`, `g`, `tm`) existen solo en la sesión de R. Aquí, por primera vez, se escriben en disco en `salidas/`: la tabla de países productivos como CSV y la red de colaboración como GraphML.

# %%
write_csv(as_tibble(s$MostProdCountries), file.path(raiz, "salidas", "r_paises_productivos.csv"))  # guarda la tabla de países más productivos (sección 3) como CSV en salidas/
write_graph(g, file.path(raiz, "salidas", "r_red_paises.graphml"), format = "graphml")  # guarda la red completa de colaboración entre países (sección 6, antes de recortarla a 25 para el gráfico) en formato GraphML
cat("Exportado: r_paises_productivos.csv y r_red_paises.graphml (Gephi lee GraphML)\n")  # confirma qué archivos se escribieron; Gephi es una herramienta externa de visualización de redes que puede abrir el GraphML

# %% [markdown]
# ## Ejercicios
#
# 1. **Scopus o WoS.** Exporta desde Scopus (CSV o BibTeX) o desde Web of Science (texto plano) la misma búsqueda para Colombia, léela con `convert2df(archivo, dbsource = "scopus", format = "csv")` y compara el resumen descriptivo con el de OpenAlex. ¿Qué base cubre mejor las revistas latinoamericanas?
# 2. **Evolución temática.** Usa `thematicEvolution()` con cortes en 2018 y 2021. ¿Qué temas se vuelven motores?
# 3. **Estructura conceptual.** Ejecuta `conceptualStructure(M, field = campo, method = "MCA")` e interpreta las dos primeras dimensiones.
# 4. **biblioshiny.** Lanza `biblioshiny()` desde la terminal del entorno (`pixi run R`) y reproduce la sección 6 con la interfaz. Anota qué parámetros usaste para que sea reproducible.

# %% [markdown]
# ## Lecturas y recursos
#
# - Aria y Cuccurullo [@aria2017] presentan bibliometrix.
# - Callon y colaboradores [@callon1983] sobre los mapas temáticos que hace `thematicMap()`.
# - Lotka [@lotka1926], el artículo original de la ley que se contrasta aquí.
#
# ## Conclusiones
#
# 1. **Los mismos datos, otro lenguaje.** Para las 896 obras de Colombia, bibliometrix da 476 fuentes, un crecimiento anual de 17,2 % y 55,9 citas por documento, el mismo promedio del capítulo 2.
# 2. **Colaboración según el autor de correspondencia.** En 392 artículos el autor de correspondencia es de Colombia; el 37 % de ellos tiene coautores de otros países (MCP), mientras en los artículos con autor de correspondencia de Francia o Estados Unidos esa proporción pasa del 95 %.
# 3. **Lotka depende de la población.** Con solo los autores de las obras de Colombia, β = 2,36, compatible con el 2 clásico (p = 0,42). El α de 3,13 del capítulo 2 usa los autores de los seis países.
# 4. **El mapa temático** ubica la seguridad alimentaria y los Objetivos de Desarrollo Sostenible como temas centrales, y la yuca y el estrés por sequía como temas especializados.
# 5. **R y Python se complementan.** bibliometrix da análisis estándar en pocas líneas, pero su conversión desde OpenAlex está rota y se reemplazó por una propia.
