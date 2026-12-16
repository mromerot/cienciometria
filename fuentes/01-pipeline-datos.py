# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Capítulo 1. Pipeline de datos de CTI: de la API a una base SQL"
# short_title: "1. Pipeline de datos y SQL"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/capitulos/01-pipeline-datos.ipynb)
#
# **Pregunta de trabajo.** ¿Qué producen Colombia y cinco pares latinoamericanos (Brasil, México, Argentina, Chile y Perú) sobre seguridad alimentaria, sistemas alimentarios e innovación agrícola entre 2015 y 2024?
#
# **Qué vas a practicar.**
# 1. Paginar una API bibliográfica con cursor (en bloques de hasta 200 registros) y guardar **los datos en bruto** antes de transformarlos.
# 2. Normalizar un registro anidado (JSON) en tablas relacionales: obras, autorías, referencias, temas, ODS y financiadores.
# 3. Cargar las tablas en **DuckDB** y responder preguntas con **SQL**.
# 4. Escribir controles de calidad que hagan fallar el pipeline si los datos cambian de forma inesperada.
#
# **El flujo del capítulo.** Los puntos recorren el camino de los datos; cada caja indica la sección (§) donde se trabaja.
#
# :::{iframe} https://mromerot.github.io/cienciometria/flujo-01-pipeline.html
# :class: flujo flujo-320
# :title: Flujo de trabajo animado del capítulo 1
# :width: 100%
# :::
#
# Vamos a usar como fuente de datos **OpenAlex** (licencia CC0). El mismo esquema de análisis sirve para bases de datos como Scopus, Web of Science o Dimensions pero requieren suscripción. Al final del capítulo está la versión opcional para la API de Scopus.
#
# :::{dropdown} Glosario
# :class: glosario-titilante
# - **API.** Interfaz por la que un programa pide datos a un servicio remoto; aquí, la de OpenAlex.
# - **CC0.** Licencia que renuncia a todo derecho de autor sobre los datos: se pueden usar, copiar y redistribuir sin restricción.
# - **Control de calidad (`verificar()`).** Comprobación que detiene el pipeline, con un mensaje claro, si los datos no cumplen una condición esperada.
# - **Deduplicar.** Unificar un mismo registro que aparece varias veces, por ejemplo porque tiene coautores de más de un país del estudio.
# - **DOI.** Identificador único y permanente de una publicación; sirve para cruzarla con otras fuentes (Scopus, Wikipedia, informes de política).
# - **DuckDB.** Motor de bases de datos que ejecuta SQL directamente sobre archivos Parquet, sin necesidad de montar un servidor.
# - **FWCI** (*Field-Weighted Citation Impact*). Citas observadas de una obra divididas por las esperadas para su campo, año y tipo de documento; 1,0 equivale al promedio mundial.
# - **JSON anidado.** Estructura de datos con listas y diccionarios dentro de otros; así llega cada obra desde la API, antes de normalizarla.
# - **Normalización (en tablas relacionales).** Separar un registro anidado en varias tablas, cada una con una fila por unidad de análisis, para poder consultarlo con SQL.
# - **ODS.** Objetivos de Desarrollo Sostenible de la ONU; OpenAlex etiqueta algunas obras con el ODS al que más se asocian.
# - **OpenAlex.** Catálogo abierto de obras científicas, autores, instituciones y temas; es la fuente de referencia del libro.
# - **Paginación por cursor.** Forma de traer resultados en bloques sucesivos sin perder ni repetir registros, aunque la base cambie mientras se consulta.
# - **Parquet.** Formato de archivo columnar y comprimido, eficiente para guardar y leer tablas grandes.
# - **Percentil de citas (top 10 %).** Posición de una obra frente al resto del mundo en su campo y año; estar en el top 10 % significa estar entre las más citadas.
# - **Pipeline.** Secuencia de pasos automatizados que transforma datos de un estado a otro —aquí, de la respuesta cruda de la API hasta tablas listas para SQL— y que se detiene (en vez de seguir) si algún paso falla.
# - **Scopus.** Base bibliográfica de Elsevier, con licencia; a diferencia de OpenAlex, sus datos no se pueden redistribuir libremente.
# :::
#
# :::{note} Teoría y contexto
# Las fuentes de datos científicos, sus sesgos de cobertura y la limpieza de metadatos se explican en el [Módulo 1](../modulos/01-fuentes.ipynb) y el [Módulo 2](../modulos/02-limpieza.ipynb), con el corpus de desastres. Este capítulo aplica esa teoría a seguridad alimentaria y no la repite.
# :::

# %% tags=["colab"]
# Puedes clonar el libro localmente y abrirlo desde VSCode, proyecto que contiene todos los datos.
# Para ejecutarlo en Google Colab clona el repo (si falta), agrega src/ al PYTHONPATH y entra a capitulos/, y corre preparar() para instalar lo que falte.
# Si todo es correcto, debe salir el aviso "Entorno listo"
import os, subprocess, sys
if "google.colab" in sys.modules:
    if not os.path.isdir("/content/cienciometria"):
        subprocess.run(["git", "clone", "-q", "--depth", "1",
                        "https://github.com/mromerot/cienciometria", "/content/cienciometria"], check=True)
    sys.path.insert(0, "/content/cienciometria/src")
    os.chdir("/content/cienciometria/capitulos")
    from cienciometria.colab import preparar
    preparar()

# %%
import json  # módulo para leer y escribir datos en formato JSON
import duckdb  # motor de base de datos SQL que puede leer archivos Parquet directamente
import pandas as pd  # librería de tablas de datos (DataFrames); se usa con el alias pd
from cienciometria import PAISES, CONSULTA, ANIOS, PROCESADOS, verificar  # paquete propio del libro donde se configura la búsqueda de: países del estudio, texto de la consulta, rango de años, ruta de datos procesados y función de controles de calidad
from cienciometria import openalex as oa  # cliente propio para la API de OpenAlex, con el alias oa

pd.set_option("display.max_colwidth", 80)  # amplía el ancho máximo de columna al mostrar tablas, para no cortar textos largos

# %% [markdown]
# **¿Qué es `src/cienciometria/__init__.py`?** Es el módulo de configuración compartido de todo el libro: no pertenece a este capítulo, sino al paquete propio `cienciometria` que todos los capítulos importan (`from cienciometria import PAISES, CONSULTA, ANIOS, PROCESADOS, verificar`). Su estructura es plana, sin clases:
#
# - **Rutas** (`RAIZ`, `CRUDOS`, `PROCESADOS`, `PRIVADOS`, `SALIDAS`): carpetas del proyecto, creadas automáticamente si no existen.
# - **`PAISES`**: diccionario código ISO-2 → nombre de los seis países del estudio.
# - **`CONSULTA`**: el texto de búsqueda común a todo el libro.
# - **`ANIOS`**: la tupla `(2015, 2024)`, el rango de años.
# - **`verificar()`**: la función de control de calidad tipo *fail-fast* que usan todos los capítulos.
#
# **¿Debo modificarlo?** Depende de qué quieras cambiar:
# - Si quieres **agregar un país, cambiar las palabras clave de `CONSULTA` o ampliar el rango de años para todo el libro**, sí: ese es el lugar correcto, porque todos los capítulos (1 a 10) leen esas mismas constantes y así el cambio queda consistente en todas partes.
# - Si solo quieres **probar algo puntual en este cuaderno** (por ejemplo, un país adicional solo para un ejercicio), es mejor **no** tocar `__init__.py`: define una variable local en la celda de código (p. ej. `PAISES_EXTRA = {**PAISES, "EC": "Ecuador"}`) y trabaja con esa copia, para no afectar los demás capítulos sin querer.

# %% [markdown]
# ## 1. Ingesta: datos en bruto por país
#
# En la base de datos Open Alex, el filtro combina la búsqueda en título y resumen, el país de afiliación de cualquier autor, los años y el tipo de documento. 
# Pedimos solo los campos que vamos a usar con (`select`) lo cual reduce el volumen transferido casi diez veces *(ver abajo en el link la lista de potenciales campos a llamar). 
# El código repite esa misma consulta para cada uno de los seis países, guarda la respuesta en `datos/crudos/` para no volver a pedirla si ya existe, y al final imprime cuántos registros llegaron por país. 
# Cada país queda en su propio archivo `.jsonl.gz` (JSON por línea, comprimido), nombrado `<prefijo>__<hash>.jsonl.gz`, tal como llega de la API y sin transformar; esta carpeta no se versiona en git porque se regenera sola.
# - **[Select Fields](https://help.openalex.org/api/selecting-fields/)** (cómo funciona `select`) — explica la sintaxis (`select=id,doi,display_name`), que solo acepta campos de nivel superior (no anidados como `open_access.is_oa`), y por qué reduce tanto el peso de la respuesta.
# - **[Attributes](https://help.openalex.org/data/works/attributes/)** (todos los campos del objeto Work) — la lista completa de cada campo que puede tener un registro de obra (`id`, `doi`, `title`, `authorships`, `primary_location`, etc., incluyendo los que ya usa `CAMPOS` en el cuaderno y muchos más que podrías agregar).

# %%
CAMPOS = ["id", "doi", "title", "publication_year", "type", "language", "cited_by_count", "fwci", "citation_normalized_percentile", "open_access", "authorships", "primary_location",         "primary_topic", "topics", "keywords", "sustainable_development_goals", "funders", "referenced_works", "abstract_inverted_index", "counts_by_year"]  # columnas que le pedimos a OpenAlex (select): solo las que vamos a usar, para traer menos datos

crudos = {}  # diccionario de datos crudos donde se guarda el resultado de cada país
for iso in PAISES:  # recorre cada código de país del estudio (CO, BR, MX, AR, CL, PE)
    filtro = (f"title_and_abstract.search:{CONSULTA},authorships.countries:{iso},"
              f"publication_year:{ANIOS[0]}-{ANIOS[1]},type:article")  # arma el filtro de OpenAlex: tema + país de autoría + rango de años + solo artículos
    crudos[iso] = oa.descargar("works", f"corpus_{iso}", filtro, select=CAMPOS)  # descarga (o lee de la caché) todas las obras que cumplen el filtro
    print(f"{PAISES[iso]:<10} {len(crudos[iso]):>6} registros")  # imprime el país y cuántos registros llegaron

# %% [markdown]
# ## 2. Deduplicar y normalizar en tablas
#
# Una obra con coautores de Colombia y Brasil aparece en las dos consultas. Antes de construir tablas hay que **deduplicar por identificador** y conservar en qué consultas apareció.

# %%
obras_json = {}  # diccionario vacío: va a quedar una sola copia de cada obra, sin duplicados
for iso, regs in crudos.items():  # recorre cada país y su lista de registros descargados
    for r in regs:  # recorre cada registro (obra) de ese país
        obras_json.setdefault(r["id"], r)  # lo agrega solo si ese id no estaba ya; si ya existe, lo deja igual
print("Registros totales:", sum(len(v) for v in crudos.values()), "| obras únicas:", len(obras_json))  # compara el total descargado con las obras únicas: la diferencia son las que aparecían en más de un país

# %% [markdown]
# Un registro de OpenAlex es un **árbol**: así llega codificado como **JSON anidado** (ver Glosario), un objeto con listas y diccionarios dentro de otros, varios niveles hacia abajo. Por ejemplo, una obra (la raíz del árbol) tiene una lista `authorships`; cada autoría es a su vez un diccionario con su propio `author` y su propia lista `institutions` (porque un autor puede tener más de una institución); la obra también tiene listas separadas `topics`, `referenced_works` y `sustainable_development_goals`. Cada nivel se **ramifica** en más listas, como las ramas de un árbol.
#
# Ese árbol no se puede consultar con SQL tal cual —una tabla SQL espera filas planas, no listas anidadas— así que hay que **normalizarlo**: recorrer cada rama y convertirla en su propia tabla, con una fila por unidad de análisis. Esas tablas quedan solo en memoria por ahora; se guardan en disco en la sección 4:
#
# | Tabla | Una fila por… | Uso en el libro |
# |---|---|---|
# | `obras` | artículo | indicadores (cap. 2), textos (cap. 4) |
# | `autorias` | autor × institución × artículo | colaboración y redes (cap. 3) |
# | `referencias` | artículo citante → artículo citado | cocitación, acoplamiento (cap. 3) |
# | `temas` | artículo × tema | perfiles temáticos |
# | `ods` | artículo × ODS | alineación con la Agenda 2030 |
# | `financiadores` | artículo × financiador | quién financia (perfil de política) |

# %%
filas_obras, filas_aut, filas_ref, filas_tem, filas_ods, filas_fin = [], [], [], [], [], []  # listas vacías: serán las futuras tablas (obras, autorías, referencias, temas, ODS, financiadores)
for wid, r in obras_json.items():  # recorre cada obra única (ya deduplicada)
    w = oa.id_corto(wid)  # acorta el id completo de OpenAlex a su versión corta (work_id)
    fuente = ((r.get("primary_location") or {}).get("source") or {})  # revista o repositorio donde se publicó, si existe
    cnp = r.get("citation_normalized_percentile") or {}  # percentil de citas normalizado por campo y año, si existe
    filas_obras.append({  # una fila con los atributos principales de la obra
        "work_id": w, "doi": r.get("doi"), "titulo": r.get("title"), "anio": r.get("publication_year"),
        "idioma": r.get("language"), "citas": r.get("cited_by_count"), "fwci": r.get("fwci"),
        "percentil_citas": cnp.get("value"), "top10": cnp.get("is_in_top_10_percent"),
        "acceso_abierto": (r.get("open_access") or {}).get("is_oa"),
        "tipo_oa": (r.get("open_access") or {}).get("oa_status"),
        "revista": fuente.get("display_name"), "revista_id": oa.id_corto(fuente.get("id")),
        "tema_principal": (r.get("primary_topic") or {}).get("display_name"),
        "subcampo": ((r.get("primary_topic") or {}).get("subfield") or {}).get("display_name"),
        "campo": ((r.get("primary_topic") or {}).get("field") or {}).get("display_name"),
        "palabras_clave": "; ".join(k["display_name"] for k in r.get("keywords") or []),
        "resumen": oa.resumen(r.get("abstract_inverted_index")),
        "n_referencias": len(r.get("referenced_works") or []),
    })
    for a in r.get("authorships") or []:  # recorre cada autor de la obra
        insts = a.get("institutions") or [{}]  # instituciones de ese autor (puede tener varias, o ninguna)
        for inst in insts:  # una fila por cada combinación autor-institución
            filas_aut.append({  # fila con el autor, su institución y su posición (primero, intermedio, último)
                "work_id": w, "author_id": oa.id_corto((a.get("author") or {}).get("id")),
                "autor": (a.get("author") or {}).get("display_name"), "posicion": a.get("author_position"),
                "institucion_id": oa.id_corto(inst.get("id")), "institucion": inst.get("display_name"),
                "tipo_institucion": inst.get("type"), "pais": inst.get("country_code"),
            })
    filas_ref += [{"work_id": w, "ref_id": oa.id_corto(x)} for x in r.get("referenced_works") or []]  # una fila por cada obra que esta obra cita
    filas_tem += [{"work_id": w, "tema": t["display_name"], "score": t["score"]} for t in r.get("topics") or []]  # una fila por cada tema asignado a la obra, con su puntaje
    filas_ods += [{"work_id": w, "ods": s["display_name"], "score": s["score"]}
                  for s in r.get("sustainable_development_goals") or []]  # una fila por cada ODS con el que se asocia la obra
    filas_fin += [{"work_id": w, "financiador": f.get("display_name"), "financiador_id": oa.id_corto(f.get("id"))}
                  for f in r.get("funders") or []]  # una fila por cada financiador declarado en la obra

obras = pd.DataFrame(filas_obras)  # convierte cada lista de filas en una tabla (DataFrame)
autorias = pd.DataFrame(filas_aut)
referencias = pd.DataFrame(filas_ref)
temas = pd.DataFrame(filas_tem)
ods = pd.DataFrame(filas_ods)
financiadores = pd.DataFrame(filas_fin)

# Pertenencia de cada obra a los países del estudio (puede ser más de uno)
obra_pais = pd.DataFrame([{"work_id": oa.id_corto(r["id"]), "pais": iso}
                          for iso, regs in crudos.items() for r in regs]).drop_duplicates()  # tabla obra-país, sin repetir el mismo par

for nombre, df in [("obras", obras), ("autorias", autorias), ("referencias", referencias),
                   ("temas", temas), ("ods", ods), ("financiadores", financiadores), ("obra_pais", obra_pais)]:
    print(f"{nombre:<14} {len(df):>8} filas")  # imprime el nombre de cada tabla y cuántas filas tiene

# %% [markdown]
# ## 3. Controles de calidad de las tablas normalizadas
#
# Un pipeline que alimenta decisiones debe seguir el principio *fail-fast*: detenerse de inmediato con un mensaje de error claro en cuanto detecta un dato inválido, en vez de seguir procesando y propagar el problema sin avisar. Estos controles documentan, además, las **limitaciones** que luego van al informe técnico.

# %%
verificar(obras.work_id.is_unique, "cada obra aparece una sola vez")  # falla si hay ids duplicados en la tabla de obras
verificar(obras.anio.between(*ANIOS).all(), f"todas las obras están entre {ANIOS[0]} y {ANIOS[1]}")  # falla si algún año quedó fuera del rango del estudio
verificar(set(obra_pais.pais) == set(PAISES), "hay obras de los seis países")  # falla si falta algún país

calidad = pd.Series({  # porcentaje de obras con cada tipo de dato faltante o atípico
    "sin resumen (%)": (obras.resumen == "").mean() * 100,
    "sin DOI (%)": obras.doi.isna().mean() * 100,
    "sin FWCI (%)": obras.fwci.isna().mean() * 100,
    "autorías sin país (%)": autorias.pais.isna().mean() * 100,
    "sin referencias (%)": (obras.n_referencias == 0).mean() * 100,
    "idioma no inglés (%)": (obras.idioma != "en").mean() * 100,
}).round(1)
calidad.to_frame("valor")  # muestra la serie como una tabla de una sola columna

# %% [markdown]
# :::{note}
# La consulta a la base de datos debe hacerse solo en **inglés**. La producción en español y portugués con resumen solo en ese idioma queda **subrepresentada**: es un sesgo conocido de todas las bases (Scopus y WoS lo tienen más marcado que OpenAlex). En un informe técnico esta limitación debe declararse.
# :::

# %% [markdown]
# ## 4. Persistencia: Parquet + DuckDB
#
# Hasta aquí, `obras`, `autorias` y las demás tablas de la sección 2 solo existen **en memoria**, como DataFrames de pandas: si cerraras el kernel ahora, se perderían. 
# En esta sección, por primera vez, se guardan localmente en el disco y cada tabla se escribe como un archivo **Parquet** (formato columnar y comprimido) en `datos/procesados/`. 
# Luego esos mismos archivos se cargan en una base **DuckDB**, que permite consultarlos con SQL sin montar un servidor. Lo mismo escala a la base completa de OpenAlex (capítulo 10).

# %%
tablas = {"obras": obras, "autorias": autorias, "referencias": referencias, "temas": temas,
          "ods": ods, "financiadores": financiadores, "obra_pais": obra_pais}  # agrupa los DataFrames con el nombre que tendrán como archivo y tabla
for nombre, df in tablas.items():
    df.to_parquet(PROCESADOS / f"{nombre}.parquet", index=False)  # guarda cada tabla como un archivo Parquet en datos/procesados/

ruta_db = PROCESADOS / "cti.duckdb"  # ruta del archivo de base de datos DuckDB
con = duckdb.connect(str(ruta_db))  # abre (o crea) esa base de datos
for nombre in tablas:
    con.execute(f"CREATE OR REPLACE TABLE {nombre} AS SELECT * FROM read_parquet('{PROCESADOS / nombre}.parquet')")  # crea o reemplaza una tabla SQL leyendo directamente el Parquet
con.sql("SHOW TABLES")  # lista las tablas que quedaron en la base

# %% [markdown]
# ## 5. Preguntas en SQL
#
# **Cuanto es la producción científica por país y año.** Conteo completo: una obra cuenta una vez para cada país participante.

# %%
con.sql("""
    SELECT p.pais, o.anio, COUNT(*) AS obras
    FROM obras o JOIN obra_pais p USING (work_id)
    GROUP BY ALL
""").df().pivot(index="anio", columns="pais", values="obras")  # ejecuta el SQL, lo pasa a DataFrame y lo reacomoda: filas=año, columnas=país

# %% [markdown]
# **Cuáles son las instituciones colombianas más productivas y cuál es su impacto normalizado medio** (FWCI; 1 = promedio mundial del campo y año).

# %%
con.sql("""
    WITH inst AS (
        SELECT DISTINCT work_id, institucion
        FROM autorias WHERE pais = 'CO' AND institucion IS NOT NULL)
    SELECT institucion, COUNT(*) AS obras, ROUND(AVG(o.fwci), 2) AS fwci_medio,
           ROUND(100 * AVG(CASE WHEN o.top10 THEN 1 ELSE 0 END), 1) AS pct_top10
    FROM inst JOIN obras o USING (work_id)
    GROUP BY institucion ORDER BY obras DESC LIMIT 12
""").df()  # ejecuta el SQL: las 12 instituciones colombianas con más obras, su FWCI medio y su % en el top 10

# %% [markdown]
# **Cuáles son los financiadores más frecuentes** en la producción colombiana.

# %%
con.sql("""
    SELECT f.financiador, COUNT(DISTINCT f.work_id) AS obras
    FROM financiadores f JOIN obra_pais p USING (work_id)
    WHERE p.pais = 'CO'
    GROUP BY 1 ORDER BY 2 DESC LIMIT 10
""").df()  # ejecuta el SQL: los 10 financiadores más frecuentes en la producción colombiana

# %% [markdown]
# ## 6. Opcional: la misma ingesta desde Scopus
#
# La API de Elsevier (Scopus Search) exige una clave institucional y sus términos **prohíben redistribuir los datos**. 
# Por eso esta celda solo corre si existe la variable `SCOPUS_API_KEY` y guarda el resultado en `datos/privados/`, que está fuera de git. La consulta equivalente usa la sintaxis de búsqueda avanzada de Scopus.

# %%
import os, requests  # os para leer la variable de entorno; requests para llamar la API de Scopus
from cienciometria import PRIVADOS  # ruta de datos/privados/ (fuera de git, por la licencia de Scopus)

if os.environ.get("SCOPUS_API_KEY"):  # solo corre si esa variable de entorno existe
    q = ('TITLE-ABS-KEY("food security" OR "food systems" OR "agricultural innovation") '
         'AND AFFILCOUNTRY(Colombia) AND PUBYEAR > 2014 AND PUBYEAR < 2025 AND DOCTYPE(ar)')  # la misma consulta, en la sintaxis de búsqueda avanzada de Scopus
    r = requests.get("https://api.elsevier.com/content/search/scopus",
                     params={"query": q, "count": 25},
                     headers={"X-ELS-APIKey": os.environ["SCOPUS_API_KEY"], "Accept": "application/json"})  # pide 25 resultados, autenticado con la clave
    d = r.json()["search-results"]  # respuesta de Scopus, ya convertida de JSON a diccionario
    print("Scopus — total de resultados:", d["opensearch:totalResults"])  # cuántos resultados reporta Scopus en total
    (PRIVADOS / "scopus_muestra_CO.json").write_text(json.dumps(d, ensure_ascii=False))  # guarda la muestra en datos/privados/ (no se sube a git)
    n_openalex = len(crudos["CO"])  # cuántos trajo OpenAlex para Colombia, para comparar
    print(f"OpenAlex — total para Colombia: {n_openalex}")
else:
    print("Sin SCOPUS_API_KEY: se omite la comparación con Scopus.")  # si no hay clave, no intenta llamar a la API

# %% [markdown]
# ## Mapa del pipeline: qué viene de dónde
#
# Varias secciones de este capítulo reutilizan constantes y funciones que viven en `src/cienciometria/`, no en el propio cuaderno. Haz clic en cualquier nombre del diagrama para ver su definición y resaltar solo sus conexiones.
#
# :::{iframe} https://mromerot.github.io/cienciometria/mapa-dependencias.html
# :class: mapa mapa-480
# :title: Mapa interactivo de dependencias entre src/cienciometria y las secciones del capítulo
# :width: 100%
# :::

# %% [markdown]
# ## Ejercicios
#
# 1. **Ampliar la ingesta.** Agrega Ecuador (`EC`) y Bolivia (`BO`) al diccionario de países y vuelve a correr el pipeline. ¿Cuántas obras nuevas son únicas y cuántas ya estaban por coautoría?
# 2. **SQL de colaboración.** Escribe una consulta que calcule, por país, el porcentaje de obras con al menos un coautor de fuera de América Latina.
# 3. **Cobertura comparada.** Si tienes acceso a Scopus o Dimensions, corre la misma consulta allí y compara el número de registros y el solapamiento de DOI con OpenAlex. Redacta un párrafo de limitaciones para un informe técnico.
# 4. **Robustez.** Agrega un control con `verificar()` que falle si más del 30 % de las obras no tiene resumen.
#
# :::{dropdown} Solución del ejercicio 2
# ```sql
# WITH extranjeros AS (
#     SELECT DISTINCT work_id FROM autorias
#     WHERE pais IS NOT NULL
#       AND pais NOT IN ('AR','BO','BR','CL','CO','CR','CU','DO','EC','GT','HN','MX',
#                        'NI','PA','PE','PY','SV','UY','VE'))
# SELECT p.pais,
#        ROUND(100 * AVG(CASE WHEN e.work_id IS NOT NULL THEN 1 ELSE 0 END), 1) AS pct_extrarregional
# FROM obra_pais p LEFT JOIN extranjeros e USING (work_id)
# GROUP BY p.pais ORDER BY 2 DESC;
# ```
# :::

# %%
con.close()  # cierra la conexión a DuckDB

# %% [markdown]
# ## Entrenador socrático
#
# Antes de pasar al capítulo 2, pon a prueba lo que crees haber entendido de este capítulo. El [entrenador socrático](https://mromerot.github.io/educacion/entrenador-socratico/) es un método para aprender con preguntas en vez de respuestas: ante una afirmación, pide evidencia, supuestos, el argumento contrario y las consecuencias de estar equivocado, y solo explica después de un intento serio. La actividad de abajo aplica esos cinco movimientos a decisiones reales de este pipeline (por qué separar crudo de normalizado, qué protege `verificar()`, qué tan bueno es el filtro de la consulta…); la última ronda es un entrenador simulado en el que escribes tu propia afirmación y recibes las cinco preguntas. Está hecha en HTML, CSS y JavaScript, sin servidor ni IA: lo que escribas no sale de tu navegador.
#
# :::{iframe} https://mromerot.github.io/cienciometria/entrenador-01-pipeline.html
# :class: entrenador entrenador-640
# :title: Entrenador socrático del capítulo 1
# :width: 100%
# :::

# %% [markdown]
# ## Lecturas y recursos
#
# - Priem, Piwowar y Orr [@priem2022] describen OpenAlex, la base de datos que usa este libro.
# - Visser, van Eck y Waltman [@visser2021] comparan la cobertura de Scopus, Web of Science, Dimensions, Crossref y Microsoft Academic.
# - Zhang y colaboradores [@zhang2024oa] explican por qué faltan instituciones en OpenAlex y cómo corregirlo.
# - Van Leeuwen y colaboradores [@vanleeuwen2001] muestran cómo el sesgo de idioma de las bases afecta las comparaciones entre países.
#
# ## Conclusiones
#
# 1. **Deduplicar es el primer paso.** Las seis consultas por país devolvieron 4.980 registros y 4.650 obras únicas: 330 obras aparecían dos o más veces porque las firman autores de varios de los seis países.
# 2. **Tamaños muy distintos.** Brasil participa en 1.948 obras, México en 1.151, Colombia en 896, Perú en 377, Argentina en 310 y Chile en 298. Colombia pasó de 40 obras en 2015 a 167 en 2024.
# 3. **Los límites se miden desde el inicio.** El 17,7 % de las obras no tiene resumen, el 13,0 % no está en inglés y el 5,2 % no tiene DOI. Esas cifras van a la sección de limitaciones de cualquier informe.
# 4. **Una producción anclada en centros internacionales.** En Colombia las instituciones con más obras son el CIAT (295) y Bioversity International (150), y el principal financiador es el consorcio CGIAR (216 obras): centros internacionales con sede en el país.
# 5. **Siete tablas alimentan el resto del libro.** Quedan en Parquet y DuckDB, y los capítulos siguientes las leen sin volver a consultar la API.
