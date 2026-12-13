# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Capítulo 3. Scopus: la consulta original y su comparación con OpenAlex"
# short_title: "3. Scopus"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/desastres/03-scopus.ipynb)
#
# :::{admonition} Qué entrena este capítulo
# :class: tip
# - **Analista 2 (STI Data Analytics, Big Data and AI Specialist):** *Web of Science / Scopus APIs*; *ingesting … large STI datasets from multiple sources*.
# - **Analista 1 (STI Policy Analysis Specialist):** declarar la **cobertura** de las fuentes, que condiciona cualquier comparación entre países.
# :::
#
# **Pregunta de trabajo.** La consulta de desastres se escribió para Scopus y el [capítulo 1](01-pipeline-datos.ipynb) la tradujo a OpenAlex. ¿Cuánto se parecen los dos corpus? ¿Qué artículos están en una base y no en la otra?
#
# **Qué vas a practicar.**
# 1. Enviar una consulta booleana larga a la API de Scopus (por POST, porque no cabe en una URL).
# 2. Contar resultados por país y año sin descargar registros.
# 3. Descargar los registros de Colombia y medir el **solapamiento por DOI** con OpenAlex.
# 4. Publicar solo **resultados agregados**, como exige la licencia de Scopus.
#
# :::{warning} Licencia y clave
# La API de Elsevier exige una clave personal o institucional (`SCOPUS_API_KEY` o `~/.config/scopus/api_key`) y sus términos **prohíben redistribuir los registros**. Este cuaderno guarda las respuestas en `datos/privados/scopus/`, que está fuera de git, y en el libro muestra solo conteos y porcentajes. Sin clave, las celdas se omiten y el cuaderno corre igual.
# :::

# %% tags=["colab"]
# Para ejecutar en Google Colab: clona el libro con sus datos e instala las dependencias.
# Fuera de Colab esta celda no hace nada.
import os, subprocess, sys
if "google.colab" in sys.modules:
    if not os.path.isdir("/content/cienciometria"):
        subprocess.run(["git", "clone", "-q", "--depth", "1",
                        "https://github.com/mromerot/cienciometria", "/content/cienciometria"], check=True)
    sys.path.insert(0, "/content/cienciometria/src")
    os.chdir("/content/cienciometria/desastres")
    from cienciometria.colab import preparar
    preparar()

# %%
import pandas as pd
import plotly.graph_objects as go
from cienciometria import PAISES, verificar
from cienciometria import scopus
from cienciometria.consultas import DESASTRES_AMENAZAS, DESASTRES_CONTEXTO, DESASTRES_EXCLUIR
from cienciometria.graficos import CATEGORICA, nota
from cienciometria.temas import tema

T = tema("desastres")
ANIOS = T.anios
HAY_CLAVE = scopus.hay_clave()
print("Clave de Scopus disponible:", HAY_CLAVE)

# Nombre del país como lo espera AFFILCOUNTRY()
EN_SCOPUS = {"CO": "Colombia", "BR": "Brazil", "MX": "Mexico", "AR": "Argentina", "CL": "Chile", "PE": "Peru"}

# %% [markdown]
# ## 1. La consulta, tal como se escribe en Scopus
#
# Son tres bloques: amenazas, contexto de riesgo y exclusiones. Se arma desde las mismas listas que usa la versión de OpenAlex (`cienciometria/consultas.py`), así que las dos no se separan cuando cambia un término.

# %%
BASE = T.consulta_scopus
print(f"Amenazas: {len(DESASTRES_AMENAZAS)} | contexto: {len(DESASTRES_CONTEXTO)} | exclusiones: {len(DESASTRES_EXCLUIR)}")
print(f"Largo de la consulta: {len(BASE):,} caracteres")
print(BASE[:300], "…")

def consulta(pais: str | None = None, anio: int | None = None, desde: int | None = None) -> str:
    """Agrega país, años y tipo de documento. El paréntesis mantiene los AND NOT dentro del tema,
    porque Scopus evalúa AND NOT al final."""
    q = f"({BASE})"
    if pais:
        q += f" AND AFFILCOUNTRY({EN_SCOPUS[pais]})"
    if anio:
        q += f" AND PUBYEAR = {anio}"
    elif desde:
        q += f" AND PUBYEAR > {desde - 1}"
    else:
        q += f" AND PUBYEAR > {ANIOS[0] - 1} AND PUBYEAR < {ANIOS[1] + 1}"
    return q + " AND DOCTYPE(ar)"

# %% [markdown]
# :::{note} Por qué POST
# Con los filtros, la consulta pasa de 4.000 caracteres. Codificada en la URL de un GET supera el límite del servidor de Elsevier, que responde `413 Payload Too Large`. La API acepta la misma consulta en el cuerpo de un POST, sin ese límite. El cliente `cienciometria.scopus` lo hace así.
# :::
#
# ## 2. Conteos por país y año
#
# Un conteo cuesta una petición y no descarga registros: es la forma barata de comparar coberturas. Se piden los mismos seis países y diez años del corpus de OpenAlex.

# %%
if HAY_CLAVE:
    filas = [{"pais": iso, "anio": a, "scopus": scopus.contar(consulta(iso, a), f"conteo_{iso}_{a}")}
             for iso in PAISES for a in range(ANIOS[0], ANIOS[1] + 1)]
    conteos = pd.DataFrame(filas)
    conteos.to_csv(T.salidas / "scopus_conteos.csv", index=False)   # agregados: se pueden publicar
elif (T.salidas / "scopus_conteos.csv").exists():
    conteos = pd.read_csv(T.salidas / "scopus_conteos.csv")
    print("Sin clave: se usan los conteos agregados guardados en salidas/desastres/.")
else:
    conteos = None
    print("Sin clave ni conteos guardados: se omite la comparación.")

# %% [markdown]
# Del lado de OpenAlex se cuentan las obras de cada país y año en las tablas del capítulo 1 (conteo completo: una obra cuenta para cada país coautor, igual que en Scopus).

# %%
obras = pd.read_parquet(T.procesados / "obras.parquet")
obra_pais = pd.read_parquet(T.procesados / "obra_pais.parquet")
oa_conteos = (obra_pais.merge(obras[["work_id", "anio"]]).groupby(["pais", "anio"]).size()
              .rename("openalex").reset_index())

if conteos is not None:
    comp = conteos.merge(oa_conteos, on=["pais", "anio"], how="outer").fillna(0)
    por_pais = comp.groupby("pais")[["scopus", "openalex"]].sum().astype(int).rename(index=PAISES)
    por_pais["openalex / scopus"] = (por_pais.openalex / por_pais.scopus).round(2)
    fig = go.Figure()
    for col, color in [("scopus", CATEGORICA[1]), ("openalex", CATEGORICA[0])]:
        fig.add_bar(x=por_pais.index, y=por_pais[col], name=col.capitalize(), marker_color=color,
                    text=por_pais[col], textposition="outside")
    fig.update_layout(barmode="group", title=f"Artículos sobre desastres por país, {ANIOS[0]}–{ANIOS[1]}: Scopus y OpenAlex",
                      yaxis_title="Artículos (conteo completo)", height=440)
    nota(fig, "Fuentes: Scopus (Elsevier), conteos agregados; OpenAlex (CC0). Misma consulta en las dos bases.").show()
    display(por_pais.sort_values("scopus", ascending=False))

# %% [markdown]
# La razón OpenAlex / Scopus resume la diferencia de cobertura, pero no dice **cuáles** artículos difieren. Para eso hay que comparar registro a registro.
#
# ## 3. Colombia: solapamiento por DOI
#
# Se descargan los registros de Colombia en la vista `STANDARD` (título, revista, año, DOI, citas) y se cruzan con OpenAlex por DOI. El DOI es el identificador común más confiable, aunque no todos los artículos lo tienen.

# %%
def doi_normal(x):
    if not isinstance(x, str) or not x:
        return None
    return x.lower().replace("https://doi.org/", "").strip()

oa_co = obras[obras.work_id.isin(obra_pais[obra_pais.pais == "CO"].work_id)].copy()
oa_co["doi_n"] = oa_co.doi.map(doi_normal)

if HAY_CLAVE:
    regs = []
    for a in range(ANIOS[0], ANIOS[1] + 1):    # por año: cada consulta queda bajo el tope de 5.000
        regs += scopus.descargar(consulta("CO", a), f"registros_CO_{a}")
    sc_co = pd.DataFrame({"eid": [r.get("eid") for r in regs],
                          "doi_n": [doi_normal(r.get("prism:doi")) for r in regs],
                          "anio": [int(r.get("prism:coverDate", "0")[:4]) for r in regs],
                          "revista": [r.get("prism:publicationName") for r in regs]}).drop_duplicates("eid")
    verificar(len(sc_co) == conteos.query("pais == 'CO'").scopus.sum(),
              "se descargaron todos los artículos de Colombia que cuenta Scopus")

    d_sc, d_oa = set(sc_co.doi_n.dropna()), set(oa_co.doi_n.dropna())
    solap = pd.Series({
        "Scopus: artículos": len(sc_co),
        "Scopus: con DOI (%)": round(sc_co.doi_n.notna().mean() * 100, 1),
        "OpenAlex: artículos": len(oa_co),
        "OpenAlex: con DOI (%)": round(oa_co.doi_n.notna().mean() * 100, 1),
        "DOI en ambas": len(d_sc & d_oa),
        "DOI solo en Scopus": len(d_sc - d_oa),
        "DOI solo en OpenAlex": len(d_oa - d_sc),
        "Jaccard (DOI)": round(len(d_sc & d_oa) / len(d_sc | d_oa), 2),
    })
    pd.DataFrame(solap).to_csv(T.salidas / "scopus_solapamiento_CO.csv", header=["valor"])
    display(solap.to_frame("valor"))
elif (T.salidas / "scopus_solapamiento_CO.csv").exists():
    display(pd.read_csv(T.salidas / "scopus_solapamiento_CO.csv", index_col=0))

# %% [markdown]
# **¿Dónde publican los artículos que solo están en Scopus?** El conteo por revista es un agregado y se puede mostrar; los registros, no.

# %%
if HAY_CLAVE:
    solo_sc = sc_co[sc_co.doi_n.notna() & ~sc_co.doi_n.isin(d_oa)]
    display(solo_sc.revista.value_counts().head(12).rename_axis("revista (solo en Scopus)").to_frame("artículos"))

# %% [markdown]
# **¿Por qué OpenAlex no los recuperó?** Hay dos explicaciones posibles, y conviene separarlas porque llevan a conclusiones distintas: o el artículo **no está** en OpenAlex (cobertura), o está pero **la consulta no lo encontró** (sin resumen, términos solo en las palabras clave, otro tipo de documento o país sin asignar). Se buscan en OpenAlex por DOI, cien a la vez, y se clasifica cada uno.

# %%
from cienciometria import openalex as oa

if HAY_CLAVE:
    faltan = sorted(d_sc - d_oa)
    encontrados = {}
    for i, lote in enumerate(oa.en_lotes(faltan, 50)):
        for r in oa.descargar("works", T.cache(f"doi_solo_scopus_CO_{i}"), "doi:" + "|".join(lote),
                              select=["id", "doi", "type", "publication_year", "authorships", "abstract_inverted_index"]):
            encontrados[doi_normal(r.get("doi"))] = r

    def motivo(doi):
        r = encontrados.get(doi)
        if r is None:
            return "1. No está en OpenAlex"
        paises = {c for a in r.get("authorships") or [] for c in a.get("countries") or []}
        if "CO" not in paises:
            return "2. Está, sin afiliación colombiana"
        if r.get("type") != "article" or not ANIOS[0] <= (r.get("publication_year") or 0) <= ANIOS[1]:
            return "3. Está, con otro tipo de documento o año"
        if not r.get("abstract_inverted_index"):
            return "4. Está, sin resumen en OpenAlex"
        return "5. Está, con resumen, pero no coincide con la consulta"

    motivos = pd.Series([motivo(d) for d in faltan]).value_counts().sort_index()
    motivos = pd.DataFrame({"artículos": motivos, "%": (motivos / motivos.sum() * 100).round(1)})
    motivos.to_csv(T.salidas / "scopus_motivos_faltantes_CO.csv")
    display(motivos)
elif (T.salidas / "scopus_motivos_faltantes_CO.csv").exists():
    display(pd.read_csv(T.salidas / "scopus_motivos_faltantes_CO.csv", index_col=0))

# %% [markdown]
# :::{important} Lectura de los resultados
# - **OpenAlex encuentra más que Scopus en los seis países**, entre 1,2 y 1,6 veces más. La diferencia es mayor en Perú y Brasil, que publican más en revistas regionales.
# - En Colombia, menos de la mitad de los DOI del conjunto está en las dos bases (Jaccard 0,48).
# - De los 367 artículos que solo devuelve Scopus, **apenas 13 (3,5 %) no están en OpenAlex**. El resto sí está, pero la consulta no lo recupera. En la mayoría de los casos (63 %) el artículo tiene resumen en OpenAlex: la coincidencia en Scopus viene casi siempre de las **palabras clave de autor**, que `TITLE-ABS-KEY` incluye y OpenAlex no tiene. Otro 12,5 % no tiene resumen en OpenAlex, y un 15 % no tiene asignada la afiliación colombiana.
# - Conclusión para un informe: la brecha entre las dos bases **no es sobre todo de cobertura sino de campos de búsqueda y de calidad de los metadatos**. Comparar países con una u otra fuente cambia los números absolutos, pero ambas pierden artículos por razones distintas, y eso debe declararse.
# :::
#
# ## 4. El alcance original: Colombia desde 2000
#
# La consulta se escribió para Colombia, desde el año 2000 y con todo tipo de documento. Este conteo reproduce ese alcance.

# %%
if HAY_CLAVE:
    q_original = f"({BASE}) AND AFFILCOUNTRY(colombia) AND PUBYEAR > 1999"
    print(f"Colombia, desde 2000, todos los tipos de documento: {scopus.contar(q_original, 'conteo_CO_original'):,}")

# %% [markdown]
# ## 5. Qué declarar en un informe técnico
#
# - **Cobertura:** Scopus y OpenAlex no indexan las mismas revistas. OpenAlex incluye más revistas regionales y en acceso abierto diamante; Scopus aplica una selección editorial. Ninguna base es «la verdad»: la razón OpenAlex / Scopus por país dice cuánto cambiaría una comparación entre países si se cambia de fuente.
# - **Campos de búsqueda:** `TITLE-ABS-KEY` incluye palabras clave de autor; la versión de OpenAlex busca solo en título y resumen. La sección 3 muestra que esta es la causa principal de la diferencia en Colombia, por encima de la cobertura.
# - **Licencia:** los registros de Scopus no se redistribuyen; se publican conteos y porcentajes.
#
# ## Ejercicios
#
# 1. **Precisión de una muestra.** Toma 50 artículos que solo estén en Scopus y 50 que solo estén en OpenAlex, lee título y resumen y marca cuáles tratan realmente de riesgo de desastres. ¿Qué base tiene más falsos positivos con esta consulta?
# 2. **Efecto de las palabras clave.** Cambia `TITLE-ABS-KEY` por `TITLE-ABS` en `consulta()` y repite el conteo de Colombia. ¿Cuántos artículos entran solo por las palabras clave?
# 3. **Otro país.** Repite la sección 3 para Chile o México. ¿El solapamiento por DOI es parecido al de Colombia?
# 4. **Dimensions.** Si tu organización tiene acceso, repite la comparación con Dimensions y construye un diagrama de Venn de las tres bases.
