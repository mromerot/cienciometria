# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Módulo 2. Limpieza, procesamiento y normalización de datos bibliográficos"
# short_title: "M2. Limpieza y normalización"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/modulos/02-limpieza.ipynb)
#
# Un indicador es tan bueno como los registros que cuenta. Si un autor aparece partido en tres identificadores, su productividad se divide entre tres; si una universidad figura con cinco nombres, su producción se fragmenta; si un artículo no tiene resumen, ninguna búsqueda temática lo encuentra. Este módulo trata los metadatos como un problema de medición: describe la anatomía de un registro, los formatos de intercambio y los errores típicos, y mide esos errores en el corpus de GRD antes de corregirlos.
#
# **Objetivos de aprendizaje.** Al terminar podrás:
# 1. Leer un registro bibliográfico en bruto e identificar sus entidades e identificadores persistentes (DOI, ORCID, ROR).
# 2. Elegir un formato de datos según el uso (intercambio, análisis, archivo).
# 3. Diagnosticar la calidad de un corpus con indicadores reproducibles.
# 4. Detectar duplicados y variantes de nombres con coincidencia aproximada.
# 5. Evaluar la asignación automática de instituciones frente a un emparejador independiente (ROR).
#
# **Caso.** Corpus de GRD de Colombia, Brasil, México, Chile, Argentina y Perú (2015–2024), recuperado en el [Módulo 1](01-fuentes.ipynb).

# %% tags=["colab"]
# Para ejecutar en Google Colab: clona el libro con sus datos e instala las dependencias.
# Fuera de Colab esta celda no hace nada.
import os, subprocess, sys
if "google.colab" in sys.modules:
    if not os.path.isdir("/content/cienciometria"):
        subprocess.run(["git", "clone", "-q", "--depth", "1",
                        "https://github.com/mromerot/cienciometria", "/content/cienciometria"], check=True)
    sys.path.insert(0, "/content/cienciometria/src")
    os.chdir("/content/cienciometria/modulos")
    from cienciometria.colab import preparar
    preparar()

# %%
import glob, gzip, json, re, tempfile, unicodedata
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import plotly.express as px
from rapidfuzz import fuzz, process

from cienciometria import CRUDOS, PAISES, SALIDAS, verificar
from cienciometria import abiertas
from cienciometria.graficos import COLOR_PAIS_NOMBRE, nota
from cienciometria.temas import tema

T = tema("desastres")
SAL = SALIDAS / "modulos"
SAL.mkdir(parents=True, exist_ok=True)
obras = pd.read_parquet(T.procesados / "obras.parquet")
obra_pais = pd.read_parquet(T.procesados / "obra_pais.parquet")
autorias = pd.read_parquet(T.procesados / "autorias.parquet")
obra_pais["nombre"] = obra_pais.pais.map(PAISES)
verificar(len(obras) > 20000, f"corpus cargado: {len(obras):,} obras y {len(autorias):,} autorías".replace(",", "."))

# %% [markdown]
# ## A. Anatomía de un registro
#
# OpenAlex organiza la información en entidades enlazadas: **obras**, **autores**, **instituciones**, **fuentes** (revistas y repositorios), **temas** y **financiadores** [@priem2022]. Un registro de obra contiene enlaces a las demás, cada una con su identificador interno y, cuando existe, su identificador persistente: **DOI** para la obra, **ORCID** para el autor y **ROR** para la institución. Lo importante es distinguir dos capas:
#
# - **Lo que declaró el autor o la editorial**: el nombre tal como se escribió (`raw_author_name`) y la afiliación tal como se imprimió (`raw_affiliation_strings`).
# - **Lo que infirió la fuente**: el autor desambiguado (`author.id`), la institución asignada (`institutions`), el país, el tema y el idioma.
#
# La segunda capa es la que se cuenta; la primera es la evidencia para auditarla.

# %%
archivos_co = sorted(glob.glob(str(CRUDOS / "desastres_corpus_CO_*.jsonl.gz")))
registros_co = []
for f in archivos_co:
    with gzip.open(f, "rt", encoding="utf-8") as fh:
        registros_co.extend(json.loads(l) for l in fh)
verificar(len(archivos_co) == 10, f"10 archivos en bruto de Colombia (2015–2024), {len(registros_co):,} registros".replace(",", "."))

ej = registros_co[0]
a0 = ej["authorships"][0]
print(json.dumps({
    "id": ej["id"], "doi": ej["doi"], "title": ej["title"], "publication_year": ej["publication_year"],
    "authorships[0]": {k: a0[k] for k in ["author_position", "raw_author_name", "raw_affiliation_strings", "countries"]}
                      | {"author": {k: a0["author"][k] for k in ["id", "display_name", "orcid"]}}
                      | {"institutions": [{k: i[k] for k in ["display_name", "ror", "country_code", "type"]} for i in a0["institutions"]]},
    "claves del registro": list(ej.keys()),
}, ensure_ascii=False, indent=1))

# %% [markdown]
# ## B. Teoría y métodos
#
# ### B.1 Formatos
#
# | Formato | Estructura | Uso típico | Cuidado |
# |---|---|---|---|
# | **JSON / JSONL** | anidada (listas de autores con sus instituciones) | respuesta de las API; archivo en bruto | difícil de analizar sin aplanar |
# | **CSV** | tabla plana | intercambio con hojas de cálculo | pierde listas y tipos; problemas de codificación y separadores |
# | **RIS / BibTeX** | registro por obra, campos etiquetados | gestores de referencias, bibliometrix, litstudy | sin identificadores de autor ni de institución |
# | **Parquet** | tabla en columnas, comprimida y tipada | análisis con pandas o DuckDB | binario: no se lee en un editor de texto |
#
# El libro guarda el JSON en bruto, lo aplana una sola vez en tablas Parquet relacionadas (obras, autorías, referencias…) y consulta esas tablas con DuckDB. La siguiente celda escribe la misma muestra en cuatro formatos para comparar tamaño y fidelidad.

# %%
muestra = obras.sample(500, random_state=1)
tmp = Path(tempfile.mkdtemp())
muestra.to_csv(tmp / "m.csv", index=False)
muestra.to_json(tmp / "m.jsonl", orient="records", lines=True, force_ascii=False)
muestra.to_parquet(tmp / "m.parquet", index=False)

def a_ris(df):
    txt = lambda v: v if isinstance(v, str) else ""  # los faltantes llegan como NaN (float), no como None
    lineas = []
    for r in df.itertuples():
        lineas += ["TY  - JOUR", f"TI  - {txt(r.titulo)}", f"PY  - {r.anio}", f"JO  - {txt(r.revista)}",
                   f"DO  - {txt(r.doi).replace('https://doi.org/', '')}", f"AB  - {txt(r.resumen)}", "ER  - ", ""]
    return "\n".join(lineas)
(tmp / "m.ris").write_text(a_ris(muestra), encoding="utf-8")

releido = pd.read_csv(tmp / "m.csv")
formatos = pd.DataFrame({
    "formato": ["CSV", "JSONL", "Parquet", "RIS"],
    "KB": [round((tmp / f"m.{e}").stat().st_size / 1024) for e in ["csv", "jsonl", "parquet", "ris"]],
})
formatos["nota"] = ["tipos reconstruidos al leer: " + ", ".join(f"{c}={releido[c].dtype}" for c in ["anio", "top10"]),
                    "conserva tipos básicos", "conserva tipos; el más compacto", "solo campos bibliográficos"]
formatos

# %% [markdown]
# ### B.2 La calidad de los metadatos como problema de medición
#
# Los errores de metadatos no son ruido aleatorio: se concentran en ciertos idiomas, países, tipos de documento y épocas, y por eso **sesgan** los indicadores. Los estudios sobre Web of Science encontraron tipos de documento mal asignados que alteran los conteos de artículos y de citas [@donner2017]. En OpenAlex, una parte importante de las obras no tiene institución asignada, sobre todo en ciertas disciplinas y editoriales, lo que subestima la producción de quienes publican allí [@zhang2024oa]; la comparación sistemática de su idoneidad para la evaluación encuentra buena cobertura pero metadatos de afiliación, resumen y tipo de documento que requieren verificación [@alperin2024]. La clasificación automática de idioma también falla con frecuencia en registros que no están en inglés [@cespedes2025].
#
# El principio práctico: **medir antes de corregir, y documentar cada corrección**. El diagnóstico de calidad es parte del resultado.
#
# ### B.3 Desambiguación de autores
#
# Asignar cada firma a una persona es un problema difícil: un mismo nombre puede corresponder a varias personas (homónimos) y una persona puede firmar de varias formas (variantes, apellidos compuestos, transliteraciones). Los métodos automáticos combinan el parecido del nombre con evidencia de contexto: coautores, afiliación, revista, tema y fechas [@smalheiser2009; @ferreira2012]. ORCID resuelve el problema cuando existe, pero su adopción no es universal. Para los apellidos hispanos el error típico es **partir** a la persona: «García Márquez, J.» y «Márquez, J. G.» quedan como dos autores.
#
# ### B.4 Instituciones y países
#
# La afiliación impresa es texto libre: «Univ. Nacional de Colombia, Sede Medellín, Facultad de Minas» debe asignarse a una entidad. El Registro de Organizaciones de Investigación (**ROR**) ofrece identificadores abiertos y un servicio de emparejamiento que devuelve candidatos con una puntuación y una marca de confianza (`chosen`). OpenAlex usa su propio modelo para asignar instituciones con ROR. El país de una autoría sale de la institución, y si no hay institución, de pistas del texto. Por eso un artículo puede contar para Colombia sin ninguna institución colombiana identificada.
#
# ## C. Laboratorio: diagnóstico y normalización del corpus
#
# **Pregunta.** ¿Cuánto error de metadatos tiene el corpus de GRD y cómo afecta los conteos por país, autor e institución?
#
# ### C.1 Diagnóstico de calidad por país

# %%
o = obras.assign(
    sin_doi=obras.doi.isna(),
    resumen_vacio=obras.resumen.fillna("").str.len() < 50,
    sin_referencias=obras.n_referencias.fillna(0) == 0,
    sin_palabras_clave=obras.palabras_clave.fillna("").str.len() == 0,
)
calidad = (obra_pais.merge(o[["work_id", "sin_doi", "resumen_vacio", "sin_referencias", "sin_palabras_clave"]], on="work_id")
           .groupby("nombre")[["sin_doi", "resumen_vacio", "sin_referencias", "sin_palabras_clave"]].mean().mul(100).round(1))
inst_vacia = (autorias.assign(sin_inst=autorias.institucion_id.isna())
              .merge(obra_pais[["work_id", "nombre"]], on="work_id").groupby("nombre").sin_inst.mean().mul(100).round(1))
calidad["autorías sin institución"] = inst_vacia
calidad.columns = ["% sin DOI", "% resumen vacío o < 50 caracteres", "% sin referencias", "% sin palabras clave", "% autorías sin institución"]
calidad.loc["Total"] = [o.sin_doi.mean() * 100, o.resumen_vacio.mean() * 100, o.sin_referencias.mean() * 100,
                        o.sin_palabras_clave.mean() * 100, autorias.institucion_id.isna().mean() * 100]
calidad = calidad.round(1)
calidad

# %% [markdown]
# El campo de resumen nunca está vacío como valor nulo, pero **tres de cada diez registros** traen un texto vacío o de unas pocas palabras (de 20 % en Perú a 39 % en Argentina). Esos registros entraron al corpus por su título y quedan fuera de cualquier análisis de texto ([Módulo 5](05-texto-politica.ipynb)). Un control que mirara solo los nulos no los vería. ¿Dónde se concentran?

# %%
o.groupby("revista").resumen_vacio.agg(pct_vacio="mean", obras="size").query("obras > 100") \
 .assign(pct_vacio=lambda d: (d.pct_vacio * 100).round(1)).sort_values("pct_vacio", ascending=False).head(8)

# %% [markdown]
# Las revistas con casi todos los resúmenes vacíos son de grandes editoriales comerciales (todas las de más de 85 % son de Elsevier), que no depositan el resumen en abierto. El faltante no es aleatorio: depende de la editorial, y por tanto del campo y del país que más publica en ella. Es un ejemplo de por qué los errores de metadatos sesgan y no solo añaden ruido.
#
# ### C.2 Duplicados
#
# Los DOI no distinguen mayúsculas, así que se normalizan antes de comparar. Luego se buscan títulos casi idénticos dentro de cada año con `rapidfuzz` (distancia de edición normalizada, umbral 95/100): son candidatos a versiones duplicadas (preprint y artículo, traducciones, erratas).

# %%
obras["doi_n"] = obras.doi.map(abiertas.doi_normalizado)
dup_doi = obras.doi_n.dropna().duplicated().sum()

def normalizar_texto(t: str) -> str:
    t = unicodedata.normalize("NFKD", t if isinstance(t, str) else "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", " ", t).strip()

obras["titulo_n"] = obras.titulo.map(normalizar_texto)
pares = []
for anio, g in obras.groupby("anio"):
    tit = g.titulo_n.tolist(); ids = g.work_id.tolist()
    m = process.cdist(tit, tit, scorer=fuzz.ratio, score_cutoff=95, workers=-1)
    i, j = np.nonzero(np.triu(m, k=1))
    pares += [(ids[a], ids[b], anio, m[a, b]) for a, b in zip(i, j) if len(tit[a]) > 20]
pares = pd.DataFrame(pares, columns=["w1", "w2", "anio", "similitud"])
det = (pares.merge(obras[["work_id", "titulo", "doi_n", "revista"]].add_suffix("_1"), left_on="w1", right_on="work_id_1")
            .merge(obras[["work_id", "titulo", "doi_n", "revista"]].add_suffix("_2"), left_on="w2", right_on="work_id_2"))
det["misma_revista"] = det.revista_1 == det.revista_2
verificar(dup_doi == 0, "ningún DOI repetido tras normalizar")
print(f"Pares de títulos casi idénticos (≥95/100): {len(det)}; en la misma revista: {det.misma_revista.sum()}")
det[["anio", "similitud", "titulo_1", "revista_1", "revista_2"]].head(8)

# %% [markdown]
# No hay DOI repetidos, pero sí 15 pares de títulos casi idénticos con DOI distintos. La revisión muestra dos tipos: la mitad está en la misma revista (el mismo artículo registrado dos veces, o una errata o versión corregida con DOI propio), y la otra mitad empareja un artículo de revista con su copia en un repositorio (HAL, LA Referencia), que recibe un DOI o identificador propio y OpenAlex cuenta como obra distinta. En un corpus de 20.806 obras el efecto es pequeño, pero en un análisis de una sola institución, con su repositorio, puede inflar la producción. **Solo la revisión decide**; el algoritmo propone candidatos.
#
# ### C.3 Autores: identificadores, ORCID y nombres partidos
#
# Se aplanan las autorías en bruto de Colombia, con el nombre tal como se escribió, el identificador de OpenAlex y el ORCID.

# %%
filas = []
for r in registros_co:
    for a in r["authorships"]:
        filas.append({"work_id": r["id"].rsplit("/", 1)[-1], "author_id": (a["author"]["id"] or "").rsplit("/", 1)[-1],
                      "nombre": a["author"]["display_name"], "nombre_crudo": a["raw_author_name"],
                      "orcid": a["author"]["orcid"], "pais_autoria": ",".join(a["countries"]),
                      "afil_cruda": " | ".join(a["raw_affiliation_strings"]),
                      "ror_openalex": [i["ror"] for i in a["institutions"] if i.get("ror")]})
aut_co = pd.DataFrame(filas)
aut_co_col = aut_co[aut_co.pais_autoria.str.contains("CO")]
orcid = pd.Series({
    "autorías con país CO": len(aut_co_col),
    "autores distintos (id OpenAlex)": aut_co_col.author_id.nunique(),
    "% autorías con ORCID": round(aut_co_col.orcid.notna().mean() * 100, 1),
    "% autores con ORCID": round(aut_co_col.groupby("author_id").orcid.apply(lambda s: s.notna().any()).mean() * 100, 1),
}).rename("valor").to_frame()
orcid

# %%
def clave_nombre(n: str) -> str:
    """Apellido + inicial: 'Juan Carlos Pérez-Gómez' → 'perez gomez j'."""
    partes = normalizar_texto(n).replace("-", " ").split()
    return " ".join(partes[1:] + partes[:1][:1]) if len(partes) > 1 else " ".join(partes)

ids = aut_co_col.groupby("author_id").agg(nombre=("nombre", "first"), obras=("work_id", "nunique"),
                                         orcid=("orcid", "first")).reset_index()
ids["nombre_n"] = ids.nombre.map(normalizar_texto)
# candidatos a persona partida: ids distintos con nombre casi idéntico (token_sort ≥ 95), sin ORCIDs que los contradigan
cand = []
nombres = ids.nombre_n.tolist()
m = process.cdist(nombres, nombres, scorer=fuzz.token_sort_ratio, score_cutoff=95, workers=-1)
for a, b in zip(*np.nonzero(np.triu(m, k=1))):
    oa_, ob_ = ids.orcid.iat[a], ids.orcid.iat[b]
    if oa_ and ob_ and oa_ != ob_:
        continue  # dos ORCID distintos: personas distintas (homónimos)
    cand.append((ids.author_id.iat[a], ids.author_id.iat[b], ids.nombre.iat[a], ids.nombre.iat[b], m[a, b]))
cand = pd.DataFrame(cand, columns=["id_1", "id_2", "nombre_1", "nombre_2", "similitud"])
homonimos_orcid = sum(1 for a, b in zip(*np.nonzero(np.triu(m, k=1)))
                      if ids.orcid.iat[a] and ids.orcid.iat[b] and ids.orcid.iat[a] != ids.orcid.iat[b])
print(f"Pares de identificadores con nombres casi idénticos: {len(cand) + homonimos_orcid}; "
      f"descartados como homónimos por tener ORCID distintos: {homonimos_orcid}; candidatos a persona partida: {len(cand)}")
cand.sort_values("similitud", ascending=False).head(10)

# %% [markdown]
# Con un criterio estricto (nombres casi idénticos), casi todos los pares tienen ORCID distintos: según ORCID son personas distintas, aunque también existen personas con dos cuentas de ORCID. Solo quedan dos candidatos a persona partida, ambos por un guion en el apellido compuesto («Pérez López» y «Pérez-López»), el error típico de los apellidos hispanos. Con tres de cada cuatro autorías colombianas con ORCID, la desambiguación de OpenAlex en este corpus es buena. Un criterio más laxo (apellido e inicial) encontraría muchos más candidatos, pero con más falsos positivos. El efecto sobre los indicadores se puede acotar: ¿cuánto cambiaría la lista de autores más productivos si todos los candidatos fueran la misma persona?

# %%
import networkx as nx
g = nx.Graph(); g.add_nodes_from(ids.author_id); g.add_edges_from(zip(cand.id_1, cand.id_2))
grupo = {n: i for i, comp in enumerate(nx.connected_components(g)) for n in comp}
aut_co_col = aut_co_col.assign(persona=aut_co_col.author_id.map(grupo))
prod_id = aut_co_col.groupby("author_id").work_id.nunique()
prod_per = aut_co_col.groupby("persona").work_id.nunique()
efecto = pd.DataFrame({
    "por identificador de OpenAlex": [len(prod_id), (prod_id >= 5).sum(), prod_id.max()],
    "fusionando todos los candidatos (cota)": [len(prod_per), (prod_per >= 5).sum(), prod_per.max()],
}, index=["autores", "autores con ≥ 5 obras", "obras del autor más productivo"])
efecto

# %% [markdown]
# La diferencia entre las dos columnas es la **incertidumbre de desambiguación**: el verdadero número de autores está entre ambas. Aquí es mínima, pero el ejercicio 2 propone repetir el cálculo con el criterio laxo. Para la ley de Lotka ([Módulo 3](03-indicadores.ipynb)) importa sobre todo la cola de autores muy productivos, que es donde una persona partida pesa más.
#
# ### C.4 Instituciones: OpenAlex frente al emparejador de ROR
#
# Para 150 autorías colombianas con afiliación impresa y una sola institución asignada por OpenAlex, se envía el texto de la afiliación al emparejador de ROR y se compara su respuesta con la asignación de OpenAlex.

# %%
base = aut_co_col[(aut_co_col.afil_cruda.str.len() > 10) & (aut_co_col.ror_openalex.str.len() == 1)
                  & ~aut_co_col.afil_cruda.str.contains(r"\|")].drop_duplicates("afil_cruda")
mu = base.sample(150, random_state=7).copy()

def emparejar(texto):
    items = abiertas.ror_afiliacion(texto)
    elegido = next((i for i in items if i.get("chosen")), None)
    mejor = items[0] if items else None
    return pd.Series({"ror_elegido": elegido["organization"]["id"] if elegido else None,
                      "ror_mejor": mejor["organization"]["id"] if mejor else None,
                      "puntaje_mejor": mejor["score"] if mejor else None,
                      "nombre_ror": (elegido or mejor or {}).get("organization", {}).get("names", [{}])[0].get("value")})

mu = pd.concat([mu, mu.afil_cruda.apply(emparejar)], axis=1)
mu["ror_oa"] = mu.ror_openalex.str[0]
mu["resultado"] = np.select(
    [mu.ror_elegido.isna(), mu.ror_elegido == mu.ror_oa],
    ["ROR no se decide (sin «chosen»)", "coinciden"], "discrepan")
verificar(len(mu) == 150, "150 afiliaciones colombianas emparejadas con ROR")
mu.resultado.value_counts().rename("autorías").to_frame()

# %%
mu.loc[mu.resultado == "discrepan", ["afil_cruda", "nombre_ror"]].head(8)

# %% [markdown]
# Cuando ROR toma una decisión, coincide con OpenAlex en 106 de 108 casos. Las dos discrepancias muestran los dos tipos de error: en una, ROR se equivoca y empareja una fundación universitaria colombiana con otra organización de nombre parecido; en la otra, la afiliación es una **sede regional** («Universidad Libre sede Barranquilla») que ROR asigna a la universidad y OpenAlex a otra entidad. En 42 casos (28 %) ROR devuelve candidatos con puntajes parecidos y prefiere no elegir, lo que es mejor que una asignación falsa. Para un estudio institucional, esos casos se revisan a mano y la regla se documenta.
#
# ### C.5 Integración y diccionario de datos
#
# El corpus normalizado se guarda en una base DuckDB con las tablas del libro y una vista con los controles de calidad; el diccionario de datos documenta cada campo.

# %%
dic = []
for tabla in ["obras", "obra_pais", "autorias", "referencias", "temas", "ods", "financiadores"]:
    df = pd.read_parquet(T.procesados / f"{tabla}.parquet")
    for c in df.columns:
        dic.append({"tabla": tabla, "campo": c, "tipo": str(df[c].dtype), "% nulo": round(df[c].isna().mean() * 100, 1),
                    "ejemplo": str(df[c].dropna().iloc[0])[:60] if df[c].notna().any() else ""})
diccionario = pd.DataFrame(dic)
diccionario.to_csv(SAL / "diccionario_datos_desastres.csv", index=False)
verificar(len(diccionario) > 30, f"diccionario de datos con {len(diccionario)} campos en salidas/modulos/")
diccionario[diccionario.tabla.isin(["obras", "autorias"])]

# %%
con = duckdb.connect()
for tabla in ["obras", "obra_pais", "autorias"]:
    con.execute(f"create view {tabla} as select * from read_parquet('{(T.procesados / f'{tabla}.parquet').as_posix()}')")
con.execute("""create view obras_validas as
               select * from obras where length(coalesce(resumen, '')) >= 50 and doi is not null""")
antes_despues = con.sql("""
    select p.pais, count(*) as todas, count(v.work_id) as con_resumen_y_doi,
           round(100.0 * count(v.work_id) / count(*), 1) as pct_conservado
    from obra_pais p left join obras_validas v using (work_id)
    group by 1 order by 2 desc""").df()
antes_despues["pais"] = antes_despues.pais.map(PAISES)
antes_despues

# %% [markdown]
# Cada filtro de calidad cambia el corpus de forma desigual entre países. Si un análisis temático exige resumen, la comparación entre países debe hacerse sobre el corpus filtrado y declararlo.
#
# ## D. Ejercicios
#
# 1. **Conceptual.** Explica por qué un error de desambiguación que parte a los autores muy productivos afecta más a la ley de Lotka que uno que parte a autores de un solo artículo.
# 2. **Computacional.** Para los 20 pares candidatos de autor más parecidos, decide si son la misma persona usando coautores comunes e institución. Calcula la proporción de candidatos correctos y úsala para corregir la cota de la tabla de efecto.
# 3. **Caso colombiano.** Agrupa las afiliaciones crudas que contienen «Nacional de Colombia» y clasifícalas por sede (Bogotá, Medellín, Manizales, Palmira…). ¿Qué parte de la producción de la universidad no permite identificar la sede? ¿Qué implica para un análisis regional?
#
# ## E. Lecturas y recursos
#
# | Tipo | Recurso |
# |---|---|
# | Artículo | @alperin2024, idoneidad de OpenAlex para la evaluación |
# | Artículo | @zhang2024oa, instituciones ausentes en OpenAlex |
# | Artículo | @ferreira2012 y @smalheiser2009, métodos de desambiguación de autores |
# | Artículo | @donner2017, errores de tipo de documento en Web of Science |
# | Documentación | [ROR: emparejamiento de afiliaciones](https://ror.readme.io/docs/match-organization-names-to-ror-ids), [modelo de datos de OpenAlex](https://docs.openalex.org/api-entities/works/work-object) |
# | Cuaderno | [open-bibliometrics-codebooks](https://github.com/ubvu/open-bibliometrics-codebooks): controles de calidad (retractaciones, paratexto, resúmenes faltantes) |
# | Programa | ESSS 2026, sesiones «Accuracy and Beyond: Data Quality of Bibliometric Databases» y «Data Cleaning and Harmonisation» ([programa](https://esss.info/programme/)) |
#
# ## F. Conclusiones y puente al Módulo 3
#
# - El diagnóstico de calidad es parte del resultado: se publica junto con los indicadores.
# - Los errores no se reparten al azar: tres de cada diez obras no tienen resumen en abierto, sobre todo las de revistas de Elsevier, y el filtro de calidad conserva del 56 % (Argentina) al 76 % (Perú) de cada país.
# - No hay DOI duplicados, pero sí títulos casi idénticos que solo la revisión resuelve.
# - La desambiguación de autores tiene una incertidumbre que se puede acotar; ORCID la reduce, pero no todos los autores lo tienen.
# - La asignación de instituciones de OpenAlex coincide con ROR en 106 de 108 casos en que ROR se decide; ROR no se decide en el 28 % de las afiliaciones.
#
# El [Módulo 3](03-indicadores.ipynb) usa este corpus para calcular indicadores y comprobar las leyes clásicas de la bibliometría.
#
# ## G. Quiz
#
# **1.** ¿Qué capa de un registro de OpenAlex sirve para auditar la asignación de instituciones?
# - a) `institutions`
# - b) `raw_affiliation_strings`
# - c) `primary_topic`
#
# :::{dropdown} Respuesta
# **b.** Es el texto de la afiliación tal como se imprimió; `institutions` es la inferencia de OpenAlex que se quiere auditar.
# :::
#
# **2.** El campo de resumen no tiene nulos, pero muchos resúmenes tienen menos de 50 caracteres. ¿Qué indica?
# - a) Que el control de nulos basta
# - b) Que hay valores vacíos codificados como texto, que un control de nulos no detecta
# - c) Que los artículos son cortos
#
# :::{dropdown} Respuesta
# **b.** Los valores faltantes a veces llegan como cadenas vacías; hay que controlar también la longitud.
# :::
#
# **3.** Dos identificadores de autor con el mismo nombre tienen ORCID distintos. ¿Qué se concluye?
# - a) Son la misma persona
# - b) Son homónimos: personas distintas
# - c) Uno de los ORCID es falso
#
# :::{dropdown} Respuesta
# **b.** El ORCID identifica a la persona; dos ORCID distintos indican dos personas.
# :::
#
# **4.** ¿Por qué Parquet es preferible a CSV para el análisis?
# - a) Porque es texto legible
# - b) Porque conserva los tipos de datos, es columnar y comprimido
# - c) Porque lo exigen las API
#
# :::{dropdown} Respuesta
# **b.** CSV obliga a reconstruir los tipos al leer y no admite listas; Parquet guarda el esquema.
# :::
#
# **5.** El emparejador de ROR devuelve candidatos pero ninguno con `chosen = true`. ¿Qué conviene hacer?
# - a) Tomar siempre el primer candidato
# - b) Revisar el caso o dejarlo sin asignar y documentarlo
# - c) Asignar la institución más productiva
#
# :::{dropdown} Respuesta
# **b.** Sin decisión de ROR, una asignación automática produce errores; la revisión manual o la marca de «sin asignar» son más honestas.
# :::
