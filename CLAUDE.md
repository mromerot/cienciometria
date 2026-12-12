# libro-cienciometria

Libro MyST (book-theme) con 10 cuadernos .ipynb + 4 páginas .md. Entrenamiento para dos roles: analista 1 (STI Policy Analysis Specialist) y analista 2 (STI Data Analytics, Big Data and AI Specialist). El texto público habla solo de esos dos roles; la FAO aparece únicamente como fuente de datos.

- Entorno: pixi (detached envs). Núcleos `cienciometria` (Python) e `ir` (R, nombre que reconoce Colab) con `pixi run kernel`; `JUPYTER_PATH` en pixi hace que `ir` sea el R del entorno y no uno global.
- Paquete propio en `src/cienciometria/` (PYTHONPATH por pixi): rutas, PAISES, CONSULTA, cliente OpenAlex con caché en `datos/crudos/` (no se vuelve a pedir si el archivo existe), paleta validada.
- Orden de ejecución: 01→08 encadenados por `datos/procesados/*.parquet`; 09 (R) y 10 (S3) independientes.
- Fuentes jupytext (percent) de cada cuaderno en `fuentes/`: editar ahí y regenerar con `jupytext --to ipynb -o capitulos/<n>.ipynb fuentes/<n>.py` + ejecutar con nbconvert. Publicación: GitHub Actions compila con las salidas guardadas (no ejecuta).
- Trampas conocidas: `oa2bibliometrix()` de openalexR está rota (mismos autores en todas las filas) → conversión propia `a_bibliometrix()`; `networkPlot()` y `biblioNetwork(countries)` fallan con datos OpenAlex; DuckDB exige lambdas `lambda x: ...`; en el snapshot `institutions` de primer nivel viene vacío (usar `authorships[].countries`); Wikipedia API da 429 → 1,5 s entre llamadas; FAOLEX bloquea descargas automáticas (descarga manual a `datos/crudos/faolex/`); pypdf requiere try por página.
- Licencias: Scopus/Dimensions solo en `datos/privados/` (gitignored). PDFs FAO no se versionan.
- Git: remoto mromerot/cienciometria (público), Pages en mromerot.github.io/cienciometria. Cada push a main publica: push solo con orden explícita.
- Portada: banner animado `banner/red-citas.html` (static_files; iframe `red-citas.html` en index.md; estilo `banner/banner.css`). Capítulos numerados en el frontmatter (`title: "Capítulo N. …"`, `short_title: "N. …"`); al añadir uno, actualizar también las tarjetas de index.md.
- Colab: cada cuaderno lleva el botón y una celda de preparación (tag `colab`) que clona el repo e instala `requirements-colab.txt` vía `cienciometria.colab.preparar()`; núcleo R = `ir` (JUPYTER_PATH en pixi). Probado en clon limpio con uv (9 cuadernos Python OK, 2026-12-11); la celda R de Colab no se pudo probar fuera de Colab.
- FAOLEX: CSV manual en `datos/crudos/faolex/` (gitignored, CC BY-NC-SA). Resúmenes en el idioma del documento → diccionario trilingüe (en+es+pt) en la sección 7 del cap. 6.
- Tablero: lo genera el cap. 8 (`salidas/tablero_cti.html`, con botón «Volver al libro»); el workflow lo copia a `/tablero/`. Si cambias el tablero, re-ejecuta el cap. 8 antes del push.
- Portal: el libro tiene tarjeta en mromerot.github.io, sección Ciencia de datos (producto `cienciometria` en `mis-sitios/mromerot.github.io/datos/secciones.yml`).
- Historial: reescrito el 2026-12-11 a un solo commit (force push, con permiso); se borraron también las ejecuciones de Actions y los despliegues viejos. El historial anterior está en `1-MR-HUB/_archivo/cienciometria-historial-hasta-2026-12-11.bundle` (local, no publicar).
