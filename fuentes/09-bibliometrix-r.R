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
# :::{admonition} Qué entrena este capítulo
# :class: tip
# - **Analista 2 (STI Data Analytics, Big Data and AI Specialist):** *Proficient in R (tidyverse, ggplot2, bibliometrix, igraph) for statistical analysis and bibliometrics*.
# - **Analista 1 (STI Policy Analysis Specialist):** *computational text analysis using Python or R*.
# :::
#
# **bibliometrix** (Aria y Cuccurullo, 2017) es el paquete de referencia para la bibliometría en R. Lee exportaciones de Scopus, Web of Science, Dimensions, Lens, PubMed y OpenAlex, y ofrece análisis descriptivos, leyes clásicas, redes y mapas temáticos. Su interfaz gráfica, `biblioshiny()`, es útil para explorar; el código es lo que hace el análisis **reproducible**.
#
# **Qué vas a practicar.**
# 1. Descargar desde OpenAlex con **openalexR** y convertir al formato de bibliometrix.
# 2. Producir el resumen descriptivo estándar de un análisis bibliométrico.
# 3. Contrastar la ley de Lotka y analizar la colaboración entre países.
# 4. Construir un **mapa temático** (cuadrantes de Callon) y una red con **igraph**.
# 5. Graficar con **ggplot2** siguiendo las mismas reglas de diseño del libro.

# %% tags=["colab"]
# Para ejecutar en Google Colab (entorno de ejecución R): clona el libro e instala los paquetes.
# Fuera de Colab esta celda no hace nada. La primera vez tarda unos minutos.
if (nzchar(Sys.getenv("COLAB_RELEASE_TAG")) || dir.exists("/content/sample_data")) {
  if (!dir.exists("/content/cienciometria"))
    system("git clone -q --depth 1 https://github.com/mromerot/cienciometria /content/cienciometria")
  setwd("/content/cienciometria/capitulos")
  # binarios precompilados de Posit Package Manager para Ubuntu: evitan compilar desde código fuente
  options(repos = c(CRAN = sprintf("https://packagemanager.posit.co/cran/__linux__/%s/latest",
                                   system("lsb_release -cs", intern = TRUE))),
          HTTPUserAgent = sprintf("R/%s R (%s)", getRversion(),
                                  paste(getRversion(), R.version["platform"], R.version["arch"], R.version["os"])))
  # bibliotecas del sistema que piden igraph y pdftools (dependencia de bibliometrix) y que Colab no trae
  system("apt-get install -y -qq libglpk40 libpoppler-cpp-dev > /dev/null 2>&1")
  faltan <- setdiff(c("openalexR", "bibliometrix", "tidyverse", "igraph"), rownames(installed.packages()))
  if (length(faltan)) install.packages(faltan)
  message("✔ Entorno listo")
}

# %%
suppressPackageStartupMessages({
  library(openalexR); library(bibliometrix); library(tidyverse); library(igraph)
})
options(repr.plot.width = 9, repr.plot.height = 5.5, repr.plot.res = 120, width = 120)
raiz <- normalizePath("..")
cache <- file.path(raiz, "datos", "crudos", "openalexR_CO.rds")

# %% [markdown]
# ## 1. Descarga con openalexR (con caché)
#
# La clave de la API se lee de la variable `OPENALEX_API_KEY` o del archivo `~/.config/openalex/api_key`, nunca del cuaderno. La consulta es la misma del capítulo 1, solo para Colombia.

# %%
if (!file.exists(cache)) {
  k <- Sys.getenv("OPENALEX_API_KEY")
  if (k == "") k <- trimws(readLines(path.expand("~/.config/openalex/api_key"), warn = FALSE)[1])
  options(openalexR.apikey = k)
  w <- oa_fetch(entity = "works",
                title_and_abstract.search = '"food security"|"food systems"|"agricultural innovation"',
                authorships.countries = "CO", publication_year = "2015-2024", type = "article",
                verbose = FALSE)
  saveRDS(w, cache)
}
w <- readRDS(cache)
cat("Registros descargados:", nrow(w), "\n")

# %% [markdown]
# ## 2. Del formato de openalexR al de bibliometrix
#
# bibliometrix trabaja con un *data frame* de etiquetas de dos letras heredadas de Web of Science: `AU` autores, `TI` título, `SO` revista, `PY` año, `TC` citas, `DE` palabras clave, `ID` descriptores, `CR` referencias, `AU_UN` instituciones, `AU_CO` países, `SR` referencia corta.
#
# :::{warning}
# **Problema conocido.** La función `oa2bibliometrix()` de la versión instalada está obsoleta y asigna los mismos autores a todos los registros, lo que invalida Lotka y las redes. Por eso la conversión se hace a mano. Revisar que una conversión tenga sentido (¿cuántos autores distintos hay?) es parte del control de calidad.
# :::

# %%
unir <- function(x) paste(unique(na.omit(x[x != ""])), collapse = ";")
a_bibliometrix <- function(w) {
  M <- tibble(
    AU = map_chr(w$authorships, ~ unir(toupper(.x$display_name))),
    AU_UN = map_chr(w$authorships, ~ unir(toupper(unlist(map(.x$affiliations, "display_name"))))),
    AU_CO = map_chr(w$authorships, ~ unir(unlist(map(.x$affiliations, "country_code")))),
    AU1_CO = map_chr(w$authorships, ~ { p <- unlist(map(.x$affiliations, "country_code")[1]); if (length(p)) p[1] else NA_character_ }),
    TI = toupper(w$title), AB = toupper(coalesce(w$abstract, "")), SO = toupper(w$source_display_name),
    PY = as.integer(w$publication_year), TC = as.integer(w$cited_by_count),
    DE = map_chr(w$keywords, ~ if (is.data.frame(.x)) unir(toupper(.x$display_name)) else ""),
    ID = map_chr(w$topics, ~ if (is.data.frame(.x)) unir(toupper(.x$display_name)) else ""),
    CR = map_chr(w$referenced_works, ~ unir(sub("https://openalex.org/", "", .x))),
    DI = sub("https://doi.org/", "", w$doi), DT = "ARTICLE", DB = "OPENALEX")
  M$C1 <- M$AU_UN
  M$SR <- make.unique(paste(sub(";.*", "", M$AU), M$PY, M$SO, sep = ", "))
  M <- as.data.frame(M); rownames(M) <- M$SR
  class(M) <- c("bibliometrixDB", "data.frame")
  M
}
M <- a_bibliometrix(w)
n_autores <- n_distinct(unlist(strsplit(M$AU, ";")))
cat("Artículos:", nrow(M), "| autores distintos:", n_autores, "\n")
stopifnot(n_autores > nrow(M))  # control: debe haber más autores que artículos

# %% [markdown]
# ## 3. Resumen descriptivo

# %%
res <- biblioAnalysis(M, sep = ";")
s <- summary(res, k = 10, pause = FALSE, verbose = FALSE)
s$MainInformationDF |> as_tibble() |> slice(1:20)

# %%
s$MostProdCountries |> as_tibble()

# %% [markdown]
# ## 4. Ley de Lotka
#
# `lotka()` estima el exponente $\beta$ y lo contrasta con el teórico ($\beta = 2$) mediante una prueba de Kolmogórov–Smirnov. Compara con el resultado de Python en el capítulo 2 (allí el corpus incluye los seis países).

# %%
L <- lotka(M)
cat("β estimado =", round(L$Beta, 2), "| C =", round(L$C, 3), "| R² =", round(L$R2, 3),
    "| p (KS vs. β = 2) =", signif(L$p.value, 3), "\n")
L$AuthorProd |> as_tibble() |> head(6)

# %% [markdown]
# ## 5. Producción anual con ggplot2

# %%
anual <- M |> count(PY, name = "articulos") |> filter(!is.na(PY))
ggplot(anual, aes(PY, articulos)) +
  geom_line(linewidth = 0.9, colour = "#257de0") +
  geom_point(size = 2.6, colour = "#257de0") +
  geom_text(data = slice_tail(anual, n = 1), aes(label = articulos), vjust = -1, size = 3.5) +
  scale_x_continuous(breaks = 2015:2024) +
  labs(title = "Artículos de Colombia por año", x = NULL, y = "Artículos",
       caption = "Fuente: OpenAlex (CC0) vía openalexR. Seguridad alimentaria, sistemas alimentarios e innovación agrícola.") +
  theme_minimal(base_size = 12) +
  theme(panel.grid.minor = element_blank(), plot.caption = element_text(colour = "#666666", hjust = 0))

# %% [markdown]
# ## 6. Colaboración entre países con tidyverse e igraph
#
# El campo `AU_CO` trae los países (código ISO) de los autores de cada artículo. Con tidyverse se pasan a pares de países por artículo y se cuentan; igraph construye la red y calcula las centralidades. Con datos de Scopus o WoS, lo mismo se obtiene con `biblioNetwork(M, analysis = "collaboration", network = "countries")`..

# %%
pais_art <- M |> transmute(id = SR, pais = strsplit(AU_CO, ";")) |> unnest(pais) |>
  mutate(pais = trimws(pais)) |> filter(pais != "", !is.na(pais)) |> distinct()
aristas <- pais_art |> inner_join(pais_art, by = "id", suffix = c("_a", "_b"), relationship = "many-to-many") |>
  filter(pais_a < pais_b) |> count(pais_a, pais_b, name = "weight")
g <- graph_from_data_frame(aristas, directed = FALSE)
cat("Países:", vcount(g), "| vínculos:", ecount(g), "\n")
tibble(pais = V(g)$name, grado = degree(g), fuerza = strength(g),
       intermediacion = round(betweenness(g, weights = 1 / E(g)$weight, normalized = TRUE), 3)) |>
  arrange(desc(fuerza)) |> head(12)

# %%
# Gráfico con igraph: 25 países con mayor fuerza de colaboración y comunidades de Louvain
# (networkPlot() de bibliometrix falla con la versión instalada de igraph; dibujarlo a mano da más control)
g25 <- induced_subgraph(g, order(strength(g), decreasing = TRUE)[1:min(25, vcount(g))])
com <- cluster_louvain(g25, weights = E(g25)$weight)
paleta <- c("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
set.seed(3)
par(mar = c(1, 1, 3, 1))
plot(g25, layout = layout_with_fr(g25, weights = log1p(E(g25)$weight)),
     vertex.size = 4 + 14 * sqrt(strength(g25) / max(strength(g25))),
     vertex.color = paleta[(membership(com) - 1) %% 8 + 1], vertex.frame.color = "white",
     vertex.label = V(g25)$name, vertex.label.cex = 0.7, vertex.label.color = "#191919", vertex.label.family = "sans",
     edge.width = 0.4 + 3 * E(g25)$weight / max(E(g25)$weight), edge.color = adjustcolor("#999999", 0.5),
     main = "Colaboración internacional (25 países con más vínculos; color = comunidad de Louvain)")

# %% [markdown]
# ## 7. Mapa temático (cuadrantes de Callon)
#
# Agrupa palabras clave en temas y los ubica según **centralidad** (relevancia para el campo) y **densidad** (desarrollo interno): temas motores, de nicho, emergentes o en declive, y temas básicos. Es una de las salidas más usadas en informes de vigilancia.

# %%
campo <- if (sum(nchar(M$DE) > 0, na.rm = TRUE) > 100) "DE" else "ID"
tm <- tryCatch(thematicMap(M, field = campo, n = 250, minfreq = 5, stemming = FALSE, size = 0.5, repel = TRUE),
               error = function(e) { message("thematicMap: ", conditionMessage(e)); NULL })
if (!is.null(tm)) {
  print(tm$map)
  tm$clusters |> as_tibble() |> select(any_of(c("name", "freq", "rcentrality", "rdensity", "group"))) |> arrange(desc(freq))
}

# %% [markdown]
# ## 8. Exportar para otras herramientas

# %%
write_csv(as_tibble(s$MostProdCountries), file.path(raiz, "salidas", "r_paises_productivos.csv"))
write_graph(g, file.path(raiz, "salidas", "r_red_paises.graphml"), format = "graphml")
cat("Exportado: r_paises_productivos.csv y r_red_paises.graphml (Gephi lee GraphML)\n")

# %% [markdown]
# ## Ejercicios
#
# 1. **Scopus o WoS.** Exporta desde Scopus (CSV o BibTeX) o desde Web of Science (texto plano) la misma búsqueda para Colombia, léela con `convert2df(archivo, dbsource = "scopus", format = "csv")` y compara el resumen descriptivo con el de OpenAlex. ¿Qué base cubre mejor las revistas latinoamericanas?
# 2. **Evolución temática.** Usa `thematicEvolution()` con cortes en 2018 y 2021. ¿Qué temas se vuelven motores?
# 3. **Estructura conceptual.** Ejecuta `conceptualStructure(M, field = campo, method = "MCA")` e interpreta las dos primeras dimensiones.
# 4. **biblioshiny.** Lanza `biblioshiny()` desde la terminal del entorno (`pixi run R`) y reproduce la sección 6 con la interfaz. Anota qué parámetros usaste para que sea reproducible.
