# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Capítulo 3. Redes de colaboración, cocitación y flujos de conocimiento"
# short_title: "3. Redes de colaboración y citas"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/capitulos/03-redes.ipynb)
#
# :::{admonition} Qué entrena este capítulo
# :class: tip
# - **Analista 1 (STI Policy Analysis Specialist):** *Competence in network analysis tools (Gephi, networkx) for mapping policy actor relationships*; *Map … influence pathways and knowledge uptake dynamics*.
# - **Analista 2 (STI Data Analytics, Big Data and AI Specialist):** *Apply … network analysis to extract insights*; *analysis of … citation networks … and knowledge flows*.
# :::
#
# **Qué vas a practicar.**
# 1. Construir redes ponderadas a partir de tablas bibliográficas: países, instituciones y documentos.
# 2. Medir centralidad (grado, intermediación, vector propio) e identificar **intermediarios** (*brokers*).
# 3. Detectar comunidades con el algoritmo de **Leiden**.
# 4. Mapear la **base intelectual** de un campo con cocitación y su **frente de investigación** con acoplamiento bibliográfico.
# 5. Exportar a **Gephi** (GEXF) para diseño y exploración interactiva.

# %% tags=["colab"]
# Para ejecutar en Google Colab: clona el libro con sus datos e instala las dependencias.
# Fuera de Colab esta celda no hace nada.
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
import itertools
import igraph as ig
import leidenalg
import networkx as nx
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from cienciometria import PAISES, PROCESADOS, SALIDAS, verificar
from cienciometria import openalex as oa
from cienciometria.graficos import CATEGORICA, nota

obras = pd.read_parquet(PROCESADOS / "obras.parquet")
autorias = pd.read_parquet(PROCESADOS / "autorias.parquet")
referencias = pd.read_parquet(PROCESADOS / "referencias.parquet")
FUENTE = "Fuente: OpenAlex (CC0). Corpus del capítulo 1."

# %% [markdown]
# ## 1. Red de colaboración entre países
#
# Dos países se unen si comparten al menos un artículo; el peso es el número de artículos compartidos. Como los países grandes colaboran más con todos, se usa además la **fuerza de asociación de Salton**: $S_{ij} = c_{ij} / \sqrt{n_i n_j}$.

# %%
pais_obra = autorias.dropna(subset=["pais"]).drop_duplicates(["work_id", "pais"])
n_pais = pais_obra.pais.value_counts()
aristas = []
for _, g in pais_obra.groupby("work_id").pais:
    aristas += list(itertools.combinations(sorted(g), 2))
aristas = pd.Series(aristas).value_counts().rename("peso").reset_index()
aristas[["a", "b"]] = pd.DataFrame(aristas["index"].tolist())
aristas["salton"] = aristas.peso / np.sqrt(aristas.a.map(n_pais) * aristas.b.map(n_pais))

G = nx.Graph()
for r in aristas.itertuples():
    G.add_edge(r.a, r.b, weight=r.peso, salton=r.salton)
nx.set_node_attributes(G, n_pais.to_dict(), "articulos")
print(f"Países: {G.number_of_nodes()} | vínculos: {G.number_of_edges()} | densidad: {nx.density(G):.3f}")

# %%
centr = pd.DataFrame({
    "artículos": n_pais,
    "grado": dict(G.degree()),
    "grado_ponderado": dict(G.degree(weight="weight")),
    "intermediación": nx.betweenness_centrality(G, weight=lambda u, v, d: 1 / d["weight"]),
    "vector_propio": nx.eigenvector_centrality(G, weight="weight", max_iter=1000),
}).round(3)
centr.loc[list(PAISES)].sort_values("intermediación", ascending=False)

# %% [markdown]
# **Socios de Colombia** por volumen y por fuerza relativa: el ranking cambia. Los socios con Salton alto son relaciones *preferentes*, no solo grandes.

# %%
co = aristas[(aristas.a == "CO") | (aristas.b == "CO")].copy()
co["socio"] = np.where(co.a == "CO", co.b, co.a)
co.set_index("socio")[["peso", "salton"]].sort_values("peso", ascending=False).head(12).round(3)

# %% [markdown]
# ## 2. Red institucional de Colombia y comunidades de Leiden
#
# Nodos: instituciones con al menos un artículo en el corpus colombiano. Leiden (Traag et al., 2019) mejora a Louvain porque garantiza comunidades conectadas.

# %%
w_co = autorias[autorias.pais == "CO"].work_id.unique()
inst = autorias[autorias.work_id.isin(w_co)].dropna(subset=["institucion"]).drop_duplicates(["work_id", "institucion"])
n_inst = inst.institucion.value_counts()
pares = []
for _, g in inst.groupby("work_id").institucion:
    pares += list(itertools.combinations(sorted(g), 2))
e_inst = pd.Series(pares).value_counts()
e_inst = e_inst[e_inst >= 2]  # vínculos repetidos: filtra coautorías ocasionales
Gi = nx.Graph()
for (a, b), w in e_inst.items():
    Gi.add_edge(a, b, weight=int(w))
Gi = Gi.subgraph(max(nx.connected_components(Gi), key=len)).copy()

g_ig = ig.Graph.from_networkx(Gi)
part = leidenalg.find_partition(g_ig, leidenalg.ModularityVertexPartition, weights="weight", seed=1)
comunidad = {g_ig.vs[i]["_nx_name"]: c for c, miembros in enumerate(part) for i in miembros}
nx.set_node_attributes(Gi, comunidad, "comunidad")
pais_inst = inst.dropna(subset=["pais"]).groupby("institucion").pais.agg(lambda s: s.mode().iat[0]).to_dict()
nx.set_node_attributes(Gi, {n: pais_inst.get(n) or "?" for n in Gi}, "pais")
nx.set_node_attributes(Gi, {n: int(n_inst[n]) for n in Gi}, "articulos")
print(f"Componente principal: {Gi.number_of_nodes()} instituciones, {Gi.number_of_edges()} vínculos, "
      f"{len(part)} comunidades, modularidad = {part.modularity:.2f}")

# %% [markdown]
# :::{warning}
# **Desambiguación institucional.** «International Center for Tropical Agriculture» y «Alliance Bioversity International – CIAT» son la misma organización después de su fusión en 2019, pero OpenAlex las registra con identificadores distintos (ROR). Antes de un informe, se unifica con una tabla de equivalencias revisada a mano. Es el tipo de limpieza que distingue un análisis profesional de una salida automática.
# :::

# %%
bet = nx.betweenness_centrality(Gi, weight=lambda u, v, d: 1 / d["weight"])
resumen = pd.DataFrame({"comunidad": comunidad, "artículos": n_inst.reindex(Gi.nodes), "intermediación": bet,
                        "país": nx.get_node_attributes(Gi, "pais")})
print("Instituciones intermediarias (conectan comunidades):")
display(resumen.sort_values("intermediación", ascending=False).head(10).round(3))
print("Comunidades más grandes y su institución líder:")
resumen.sort_values("artículos", ascending=False).groupby("comunidad").head(1).set_index("comunidad").assign(
    tamaño=resumen.groupby("comunidad").size()).sort_values("tamaño", ascending=False).head(6)

# %%
pos = nx.spring_layout(Gi, weight="weight", seed=3, k=0.35)
fig = go.Figure()
ex, ey = [], []
for a, b in Gi.edges():
    ex += [pos[a][0], pos[b][0], None]; ey += [pos[a][1], pos[b][1], None]
fig.add_scatter(x=ex, y=ey, mode="lines", line=dict(width=0.5, color="#cccccc"), hoverinfo="skip", showlegend=False)
top_com = resumen.comunidad.value_counts().index[:8]
for i, c in enumerate(top_com):
    nodos = [n for n in Gi if comunidad[n] == c]
    fig.add_scatter(x=[pos[n][0] for n in nodos], y=[pos[n][1] for n in nodos], mode="markers",
                    marker=dict(size=[6 + 2.5 * np.sqrt(n_inst[n]) for n in nodos], color=CATEGORICA[i],
                                line=dict(width=1, color="#ffffff")),
                    text=nodos, hovertemplate="%{text}<extra></extra>",
                    name=f"Comunidad {c}: " + resumen[resumen.comunidad == c].artículos.idxmax()[:28])
fig.update_layout(title="Red de colaboración institucional del corpus colombiano (vínculos ≥ 2 artículos)",
                  xaxis=dict(visible=False), yaxis=dict(visible=False), height=650,
                  legend=dict(orientation="v", x=1.02, y=1))
nota(fig, FUENTE + " Tamaño = artículos; color = comunidad de Leiden (8 mayores).").show()

# %% [markdown]
# ## 3. Base intelectual: cocitación
#
# Dos referencias están cocitadas cuando un mismo artículo las cita a ambas (Small, 1973). Las referencias más cocitadas forman la **base intelectual** del campo: los trabajos sobre los que se construye. Tomamos las 120 referencias más citadas por el corpus y pedimos sus metadatos a OpenAlex en lotes de 50.

# %%
top_refs = referencias.ref_id.value_counts().head(120)
meta = []
for lote in oa.en_lotes(list(top_refs.index), 50):
    meta += oa.descargar("works", "refs_top", f"openalex:{'|'.join(lote)}",
                         select=["id", "title", "publication_year", "authorships", "primary_location"])
meta = pd.DataFrame([{"ref_id": oa.id_corto(m["id"]), "titulo": m["title"], "anio": m["publication_year"],
                      "primer_autor": (m["authorships"][0]["author"]["display_name"] if m["authorships"] else "")}
                     for m in meta]).set_index("ref_id")
meta["citas_en_corpus"] = top_refs
meta["etiqueta"] = (meta.primer_autor.where(meta.primer_autor != "").str.split().str[-1]
                    .fillna(meta.titulo.str.split().str[:3].str.join(" ")) + " " + meta.anio.astype(str))
meta.sort_values("citas_en_corpus", ascending=False).head(10)[["etiqueta", "titulo", "citas_en_corpus"]]

# %%
r_top = referencias[referencias.ref_id.isin(top_refs.index)]
cocit = []
for _, g in r_top.groupby("work_id").ref_id:
    cocit += list(itertools.combinations(sorted(g), 2))
cocit = pd.Series(cocit).value_counts()
Gc = nx.Graph()
for (a, b), w in cocit[cocit >= 3].items():
    Gc.add_edge(a, b, weight=int(w))
g_c = ig.Graph.from_networkx(Gc)
part_c = leidenalg.find_partition(g_c, leidenalg.ModularityVertexPartition, weights="weight", seed=1)
grupos = {g_c.vs[i]["_nx_name"]: k for k, m in enumerate(part_c) for i in m}
meta["grupo_cocitacion"] = pd.Series(grupos)
for k in range(min(5, len(part_c))):
    sub = meta[meta.grupo_cocitacion == k].sort_values("citas_en_corpus", ascending=False).head(4)
    print(f"\nGrupo {k} ({(meta.grupo_cocitacion == k).sum()} referencias):")
    for t in sub.itertuples():
        print(f"   · {t.etiqueta}: {str(t.titulo)[:90]}")

# %% [markdown]
# ## 4. Frente de investigación: acoplamiento bibliográfico
#
# Dos artículos del corpus están **acoplados** si citan referencias comunes (Kessler, 1963). A diferencia de la cocitación, el acoplamiento es inmediato (no espera citas futuras) y sirve para detectar **frentes emergentes**. Se calcula con álgebra de matrices dispersas: si $A$ es la matriz artículo × referencia, $A A^\top$ da las referencias compartidas.

# %%
from scipy import sparse
from sklearn.preprocessing import normalize

rec = obras[obras.anio >= 2022].work_id
r = referencias[referencias.work_id.isin(rec)]
r = r[r.ref_id.map(r.ref_id.value_counts()) >= 2]
fil = {w: i for i, w in enumerate(r.work_id.unique())}
col = {x: j for j, x in enumerate(r.ref_id.unique())}
A = sparse.csr_matrix((np.ones(len(r)), (r.work_id.map(fil), r.ref_id.map(col))), shape=(len(fil), len(col)))
S = normalize(A) @ normalize(A).T  # coseno de Salton
S.setdiag(0); S.eliminate_zeros()
S = sparse.triu(S).tocoo()
mask = S.data >= 0.2
Gb = nx.Graph()
inv = {i: w for w, i in fil.items()}
Gb.add_weighted_edges_from((inv[i], inv[j], v) for i, j, v in zip(S.row[mask], S.col[mask], S.data[mask]))
g_b = ig.Graph.from_networkx(Gb)
part_b = leidenalg.find_partition(g_b, leidenalg.ModularityVertexPartition, weights="weight", seed=1)
frente = pd.Series({g_b.vs[i]["_nx_name"]: k for k, m in enumerate(part_b) for i in m}, name="frente")
fr = obras.set_index("work_id").join(frente, how="inner")
tabla = (fr.groupby("frente").agg(artículos=("titulo", "size"), tema=("tema_principal", lambda s: s.mode().iat[0]),
                                   fwci_mediano=("fwci", "median"))
         .sort_values("artículos", ascending=False).head(8).round(2))
verificar(len(tabla) >= 3, "se detectaron al menos tres frentes de investigación 2022–2024")
tabla

# %% [markdown]
# ## 5. Exportar a Gephi
#
# Gephi lee GEXF con atributos de nodo (comunidad, país, artículos) para colorear y dimensionar. También se exportan nodos y aristas en CSV, el formato que piden Tableau, Power BI, Flourish o Kumu.

# %%
nx.write_gexf(Gi, SALIDAS / "red_instituciones_colombia.gexf")
nx.write_gexf(G, SALIDAS / "red_paises.gexf")
pd.DataFrame([{"source": a, "target": b, **d} for a, b, d in Gi.edges(data=True)]).to_csv(
    SALIDAS / "red_instituciones_aristas.csv", index=False)
resumen.rename_axis("id").to_csv(SALIDAS / "red_instituciones_nodos.csv")
print(sorted(p.name for p in SALIDAS.glob("red_*")))

# %% [markdown]
# :::{admonition} De redes de coautoría a redes de actores de política
# :class: note
# El mismo código le sirve al analista 1 cambiando qué es un nodo: ministerios, agencias, ONG y organismos internacionales; y qué es un vínculo: aparecer juntos en un documento de política, firmar el mismo instrumento o citarse. El capítulo 5 construye esa red de actores a partir de textos de política con reconocimiento de entidades (spaCy).
# :::
#
# ## Ejercicios
#
# 1. **Comparar algoritmos.** Detecta comunidades en la red institucional con Louvain (`nx.community.louvain_communities`) y compara con Leiden usando el índice de Rand ajustado (`sklearn.metrics.adjusted_rand_score`).
# 2. **Evolución temporal.** Construye la red de países para 2015–2019 y 2020–2024. ¿Qué socios ganaron centralidad para Colombia?
# 3. **Gephi.** Abre `salidas/red_instituciones_colombia.gexf` en Gephi, aplica ForceAtlas2, colorea por `comunidad`, dimensiona por `articulos` y exporta un PNG. Escribe un párrafo de interpretación para un público no técnico.
# 4. **Robustez.** Repite la cocitación con umbral ≥ 2 y ≥ 5. ¿Los grupos se mantienen? Discute cómo el umbral cambia las conclusiones.
