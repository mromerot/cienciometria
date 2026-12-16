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
# **Qué vas a practicar.**
# 1. Construir redes ponderadas a partir de tablas bibliográficas: países, instituciones y documentos.
# 2. Medir centralidad (grado, intermediación, vector propio) e identificar **intermediarios** (*brokers*).
# 3. Detectar comunidades con el algoritmo de **Leiden**.
# 4. Mapear la **base intelectual** de un campo con cocitación y su **frente de investigación** con acoplamiento bibliográfico.
# 5. Exportar a **Gephi** (GEXF) para diseño y exploración interactiva.
#
# **De dónde parte este capítulo.** Al iniciar, se leen de disco las tablas `obras`, `autorias` y `referencias` que el capítulo 1 ya guardó en `datos/procesados/*.parquet`: aquí no se vuelven a descargar ni a calcular. A partir de ellas, cada sección construye un grafo (red) distinto con networkx/igraph que queda solo **en memoria** mientras se explora; solo las redes de países e instituciones de Colombia, con sus comunidades y medidas de centralidad, se guardan en disco —por primera vez en este capítulo— en la sección 5, como archivos GEXF y CSV dentro de `salidas/`.
#
# :::{note} Teoría y contexto
# La teoría de las redes de colaboración y citación (cocitación, acoplamiento, comunidades, centralidad) está en el [Módulo 4](../modulos/04-redes.ipynb).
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
    os.chdir("/content/cienciometria/capitulos")
    from cienciometria.colab import preparar
    preparar()

# %%
import itertools  # módulo estándar para combinaciones y productos de listas (se usa para formar pares de países/instituciones)
import igraph as ig  # librería de grafos en C, más rápida que networkx; aquí solo se usa para correr Leiden
import leidenalg  # implementación del algoritmo de detección de comunidades de Leiden, que trabaja sobre grafos de igraph
import networkx as nx  # librería de grafos en Python puro: construir, medir centralidad y exportar las redes
import numpy as np  # operaciones numéricas (raíces, matrices) con el alias np
import pandas as pd  # tablas de datos (DataFrames) con el alias pd
import plotly.graph_objects as go  # gráficos interactivos, con el alias go
from cienciometria import PAISES, PROCESADOS, SALIDAS, verificar  # paquete propio: países del estudio, ruta de datos procesados, ruta de salidas y función de controles de calidad
from cienciometria import openalex as oa  # cliente propio para la API de OpenAlex, con el alias oa
from cienciometria.graficos import CATEGORICA, nota  # paleta de colores categóricos validada y función para anotar la fuente al pie de los gráficos

# Estas tres tablas ya fueron creadas y guardadas en disco por el capítulo 1 (datos/procesados/*.parquet); aquí solo se leen, no se recalculan.
obras = pd.read_parquet(PROCESADOS / "obras.parquet")  # lee de disco la tabla de obras (una fila por artículo)
autorias = pd.read_parquet(PROCESADOS / "autorias.parquet")  # lee de disco la tabla de autorías (autor × institución × artículo)
referencias = pd.read_parquet(PROCESADOS / "referencias.parquet")  # lee de disco la tabla de referencias (artículo citante → artículo citado)
FUENTE = "Fuente: OpenAlex (CC0). Corpus del capítulo 1."  # texto fijo que se agrega al pie de los gráficos de este capítulo

# %% [markdown]
# ## 1. Red de colaboración entre países
#
# Dos países se unen si comparten al menos un artículo; el peso es el número de artículos compartidos. Como los países grandes colaboran más con todos, se usa además la **fuerza de asociación de Salton**: $S_{ij} = c_{ij} / \sqrt{n_i n_j}$.
#
# El grafo `G` que se construye en esta sección parte de la tabla `autorias`, ya leída en memoria en la celda anterior (viene del Parquet del capítulo 1); el grafo mismo queda solo en memoria por ahora y se guarda en disco (GEXF) hasta la sección 5.

# %%
pais_obra = autorias.dropna(subset=["pais"]).drop_duplicates(["work_id", "pais"])  # descarta autorías sin país y deja un solo par (artículo, país), aunque ese país tenga varios autores en la misma obra
n_pais = pais_obra.pais.value_counts()  # cuántos artículos tiene cada país (tamaño de cada nodo)
aristas = []  # lista vacía: va a quedar un par de países por cada artículo que comparten
for _, g in pais_obra.groupby("work_id").pais:  # recorre los países de cada artículo, agrupados por work_id
    aristas += list(itertools.combinations(sorted(g), 2))  # agrega todas las combinaciones de 2 países de esa obra (si hay 3 países, salen 3 pares)
aristas = pd.Series(aristas).value_counts().rename("peso").reset_index()  # cuenta cuántas veces se repite cada par de países: ese conteo es el peso del vínculo
aristas[["a", "b"]] = pd.DataFrame(aristas["index"].tolist())  # separa la columna de pares (tuplas) en dos columnas, país a y país b
aristas["salton"] = aristas.peso / np.sqrt(aristas.a.map(n_pais) * aristas.b.map(n_pais))  # fuerza de asociación de Salton: peso dividido por la raíz del producto de artículos de cada país

G = nx.Graph()  # crea un grafo vacío (no dirigido) para la red de países
for r in aristas.itertuples():  # recorre cada fila (par de países) de la tabla de aristas
    G.add_edge(r.a, r.b, weight=r.peso, salton=r.salton)  # agrega el vínculo entre esos dos países, con su peso y su salton como atributos
nx.set_node_attributes(G, n_pais.to_dict(), "articulos")  # guarda en cada nodo cuántos artículos tiene ese país, como atributo "articulos"
print(f"Países: {G.number_of_nodes()} | vínculos: {G.number_of_edges()} | densidad: {nx.density(G):.3f}")  # imprime el tamaño de la red y su densidad (proporción de pares conectados sobre todos los posibles)

# %%
centr = pd.DataFrame({  # tabla con una fila por país y una columna por medida de centralidad
    "artículos": n_pais,  # número de artículos del país (tamaño)
    "grado": dict(G.degree()),  # grado: con cuántos países distintos colabora
    "grado_ponderado": dict(G.degree(weight="weight")),  # grado ponderado: suma de los pesos (artículos compartidos) de todos sus vínculos
    "intermediación": nx.betweenness_centrality(G, weight=lambda u, v, d: 1 / d["weight"]),  # betweenness: qué tan seguido el país queda en el camino más corto entre otros dos; se usa 1/peso porque la función busca caminos "cortos" y un peso alto debe equivaler a una distancia corta
    "vector_propio": nx.eigenvector_centrality(G, weight="weight", max_iter=1000),  # eigenvector: importancia del país según la importancia de sus vecinos, no solo su cantidad de vínculos
}).round(3)  # redondea todos los valores a 3 decimales
centr.loc[list(PAISES)].sort_values("intermediación", ascending=False)  # muestra solo los seis países del estudio, ordenados de mayor a menor intermediación

# %% [markdown]
# **Socios de Colombia** por volumen y por fuerza relativa: el ranking cambia. Los socios con Salton alto son relaciones *preferentes*, no solo grandes.

# %%
co = aristas[(aristas.a == "CO") | (aristas.b == "CO")].copy()  # filtra solo los vínculos donde Colombia participa (como a o como b)
co["socio"] = np.where(co.a == "CO", co.b, co.a)  # columna nueva: el país socio, sea que haya quedado en a o en b
co.set_index("socio")[["peso", "salton"]].sort_values("peso", ascending=False).head(12).round(3)  # las 12 colaboraciones con más artículos compartidos, con su peso y su salton

# %% [markdown]
# ## 2. Red institucional de Colombia y comunidades de Leiden
#
# Nodos: instituciones con al menos un artículo en el corpus colombiano. Leiden (Traag et al., 2019) mejora a Louvain porque garantiza comunidades conectadas.
#
# Igual que el grafo de países, la red institucional `Gi` y las comunidades que detecta Leiden se construyen a partir de `autorias` (ya en memoria) y quedan ellas mismas solo en memoria; se exportan a disco en la sección 5.

# %%
w_co = autorias[autorias.pais == "CO"].work_id.unique()  # ids de artículos con al menos una autoría colombiana
inst = autorias[autorias.work_id.isin(w_co)].dropna(subset=["institucion"]).drop_duplicates(["work_id", "institucion"])  # autorías de esos artículos, sin institución vacía y sin repetir el mismo par (artículo, institución)
n_inst = inst.institucion.value_counts()  # cuántos artículos tiene cada institución (tamaño de cada nodo)
pares = []  # lista vacía: va a quedar un par de instituciones por cada artículo que comparten
for _, g in inst.groupby("work_id").institucion:  # recorre las instituciones de cada artículo, agrupadas por work_id
    pares += list(itertools.combinations(sorted(g), 2))  # agrega todas las combinaciones de 2 instituciones de esa obra
e_inst = pd.Series(pares).value_counts()  # cuenta cuántas veces se repite cada par de instituciones: ese conteo es el peso del vínculo
e_inst = e_inst[e_inst >= 2]  # vínculos repetidos: filtra coautorías ocasionales
Gi = nx.Graph()  # crea un grafo vacío para la red institucional
for (a, b), w in e_inst.items():  # recorre cada par de instituciones con su peso
    Gi.add_edge(a, b, weight=int(w))  # agrega el vínculo con su peso
Gi = Gi.subgraph(max(nx.connected_components(Gi), key=len)).copy()  # se queda solo con el componente conectado más grande (descarta instituciones aisladas del resto de la red)

g_ig = ig.Graph.from_networkx(Gi)  # convierte el grafo de networkx a un grafo de igraph, porque leidenalg solo trabaja con igraph
part = leidenalg.find_partition(g_ig, leidenalg.ModularityVertexPartition, weights="weight", seed=1)  # detecta comunidades con Leiden, optimizando la modularidad; seed fija el resultado para que sea reproducible
comunidad = {g_ig.vs[i]["_nx_name"]: c for c, miembros in enumerate(part) for i in miembros}  # diccionario institución → número de comunidad, recuperando el nombre original de cada nodo
nx.set_node_attributes(Gi, comunidad, "comunidad")  # guarda la comunidad de cada institución como atributo del nodo
pais_inst = inst.dropna(subset=["pais"]).groupby("institucion").pais.agg(lambda s: s.mode().iat[0]).to_dict()  # país más frecuente de cada institución (por si aparece con más de un código de país)
nx.set_node_attributes(Gi, {n: pais_inst.get(n) or "?" for n in Gi}, "pais")  # guarda el país de cada institución como atributo del nodo ("?" si no se encontró)
nx.set_node_attributes(Gi, {n: int(n_inst[n]) for n in Gi}, "articulos")  # guarda el número de artículos de cada institución como atributo del nodo
print(f"Componente principal: {Gi.number_of_nodes()} instituciones, {Gi.number_of_edges()} vínculos, "
      f"{len(part)} comunidades, modularidad = {part.modularity:.2f}")  # imprime el tamaño de la red, cuántas comunidades salieron y qué tan bien definidas están (modularidad)

# %% [markdown]
# :::{warning}
# **Desambiguación institucional.** «International Center for Tropical Agriculture» y «Alliance Bioversity International – CIAT» son la misma organización después de su fusión en 2019, pero OpenAlex las registra con identificadores distintos (ROR). Antes de un informe, se unifica con una tabla de equivalencias revisada a mano. Es el tipo de limpieza que distingue un análisis profesional de una salida automática.
# :::

# %%
bet = nx.betweenness_centrality(Gi, weight=lambda u, v, d: 1 / d["weight"])  # intermediación de cada institución; se usa 1/peso porque un vínculo fuerte debe contar como una distancia corta
resumen = pd.DataFrame({"comunidad": comunidad, "artículos": n_inst.reindex(Gi.nodes), "intermediación": bet,
                        "país": nx.get_node_attributes(Gi, "pais")})  # tabla con una fila por institución: su comunidad, artículos, intermediación y país
print("Instituciones intermediarias (conectan comunidades):")
display(resumen.sort_values("intermediación", ascending=False).head(10).round(3))  # las 10 instituciones con mayor intermediación (las que conectan comunidades distintas)
print("Comunidades más grandes y su institución líder:")
resumen.sort_values("artículos", ascending=False).groupby("comunidad").head(1).set_index("comunidad").assign(
    tamaño=resumen.groupby("comunidad").size()).sort_values("tamaño", ascending=False).head(6)  # por cada comunidad, su institución con más artículos y el tamaño total de la comunidad; las 6 comunidades más grandes

# %%
pos = nx.spring_layout(Gi, weight="weight", seed=3, k=0.35)  # calcula una posición (x, y) para cada nodo con un algoritmo de resortes: los nodos muy conectados quedan más cerca; seed fija el resultado
fig = go.Figure()  # crea la figura vacía de plotly
ex, ey = [], []  # listas de coordenadas de los vínculos, para dibujarlos todos en una sola capa de fondo
for a, b in Gi.edges():  # recorre cada vínculo (par de instituciones conectadas)
    ex += [pos[a][0], pos[b][0], None]; ey += [pos[a][1], pos[b][1], None]  # agrega el punto inicial, el final y None (para que plotly corte la línea entre un vínculo y el siguiente)
fig.add_scatter(x=ex, y=ey, mode="lines", line=dict(width=0.5, color="#cccccc"), hoverinfo="skip", showlegend=False)  # dibuja todos los vínculos como líneas grises finas, de fondo
top_com = resumen.comunidad.value_counts().index[:8]  # las 8 comunidades con más instituciones
for i, c in enumerate(top_com):  # recorre esas comunidades, con un índice i para asignar color
    nodos = [n for n in Gi if comunidad[n] == c]  # instituciones que pertenecen a esta comunidad
    fig.add_scatter(x=[pos[n][0] for n in nodos], y=[pos[n][1] for n in nodos], mode="markers",
                    marker=dict(size=[6 + 2.5 * np.sqrt(n_inst[n]) for n in nodos], color=CATEGORICA[i],
                                line=dict(width=1, color="#ffffff")),
                    text=nodos, hovertemplate="%{text}<extra></extra>",
                    name=f"Comunidad {c}: " + resumen[resumen.comunidad == c].artículos.idxmax()[:28])  # dibuja los nodos de esta comunidad: tamaño según artículos (raíz cuadrada para que no crezca demasiado), color de la paleta, y nombre de leyenda con su institución más grande
fig.update_layout(title="Red de colaboración institucional del corpus colombiano (vínculos ≥ 2 artículos)",
                  xaxis=dict(visible=False), yaxis=dict(visible=False), height=650,
                  legend=dict(orientation="v", x=1.02, y=1))  # título, sin ejes (no tienen significado en un layout de red) y leyenda a la derecha
nota(fig, FUENTE + " Tamaño = artículos; color = comunidad de Leiden (8 mayores).").show()  # agrega la nota de fuente al pie y muestra el gráfico

# %% [markdown]
# ## 3. Base intelectual: cocitación
#
# Dos referencias están cocitadas cuando un mismo artículo las cita a ambas (Small, 1973). Las referencias más cocitadas forman la **base intelectual** del campo: los trabajos sobre los que se construye. Tomamos las 120 referencias más citadas por el corpus y pedimos sus metadatos a OpenAlex en lotes de 50.
#
# La tabla `referencias` ya está en memoria desde el inicio del capítulo (se leyó del Parquet del capítulo 1); lo que es nuevo aquí es pedirle a la API de OpenAlex el título, año y primer autor de esas 120 referencias, con la misma caché en `datos/crudos/` del capítulo 1: si ya se pidieron antes, no se vuelven a descargar.

# %%
top_refs = referencias.ref_id.value_counts().head(120)  # las 120 referencias (obras citadas) más veces citadas dentro del propio corpus
meta = []  # lista vacía donde se van a acumular los metadatos de esas 120 referencias
for lote in oa.en_lotes(list(top_refs.index), 50):  # divide los 120 ids en lotes de 50 (límite práctico de la API)
    meta += oa.descargar("works", "refs_top", f"openalex:{'|'.join(lote)}",
                         select=["id", "title", "publication_year", "authorships", "primary_location"])  # pide (o lee de la caché en datos/crudos/) los metadatos de ese lote de obras
meta = pd.DataFrame([{"ref_id": oa.id_corto(m["id"]), "titulo": m["title"], "anio": m["publication_year"],
                      "primer_autor": (m["authorships"][0]["author"]["display_name"] if m["authorships"] else "")}
                     for m in meta]).set_index("ref_id")  # convierte la lista de diccionarios en una tabla, con el id corto como índice
meta["citas_en_corpus"] = top_refs  # agrega cuántas veces cada referencia fue citada dentro del corpus
meta["etiqueta"] = (meta.primer_autor.where(meta.primer_autor != "").str.split().str[-1]
                    .fillna(meta.titulo.str.split().str[:3].str.join(" ")) + " " + meta.anio.astype(str))  # etiqueta corta tipo "Apellido año"; si no hay primer autor, usa las primeras palabras del título
meta.sort_values("citas_en_corpus", ascending=False).head(10)[["etiqueta", "titulo", "citas_en_corpus"]]  # las 10 referencias más citadas dentro del corpus

# %%
r_top = referencias[referencias.ref_id.isin(top_refs.index)]  # se queda solo con las citas a esas 120 referencias top (artículo citante → referencia top)
cocit = []  # lista vacía: va a quedar un par de referencias por cada artículo que las cita a ambas
for _, g in r_top.groupby("work_id").ref_id:  # recorre las referencias top citadas por cada artículo
    cocit += list(itertools.combinations(sorted(g), 2))  # agrega todas las combinaciones de 2 referencias citadas juntas por ese artículo (cocitación)
cocit = pd.Series(cocit).value_counts()  # cuenta cuántas veces aparece cocitado cada par de referencias: ese conteo es el peso del vínculo
Gc = nx.Graph()  # crea un grafo vacío para la red de cocitación
for (a, b), w in cocit[cocit >= 3].items():  # recorre los pares cocitados al menos 3 veces (descarta cocitaciones ocasionales)
    Gc.add_edge(a, b, weight=int(w))  # agrega el vínculo entre esas dos referencias, con su peso
g_c = ig.Graph.from_networkx(Gc)  # convierte el grafo a igraph para poder correr Leiden
part_c = leidenalg.find_partition(g_c, leidenalg.ModularityVertexPartition, weights="weight", seed=1)  # detecta comunidades (grupos temáticos) de referencias cocitadas
grupos = {g_c.vs[i]["_nx_name"]: k for k, m in enumerate(part_c) for i in m}  # diccionario referencia → número de grupo, recuperando el id original
meta["grupo_cocitacion"] = pd.Series(grupos)  # agrega a la tabla de metadatos el grupo de cocitación de cada referencia
for k in range(min(5, len(part_c))):  # recorre hasta los primeros 5 grupos (o menos, si salieron menos)
    sub = meta[meta.grupo_cocitacion == k].sort_values("citas_en_corpus", ascending=False).head(4)  # las 4 referencias más citadas de ese grupo
    print(f"\nGrupo {k} ({(meta.grupo_cocitacion == k).sum()} referencias):")  # imprime el número del grupo y cuántas referencias tiene en total
    for t in sub.itertuples():  # recorre esas 4 referencias
        print(f"   · {t.etiqueta}: {str(t.titulo)[:90]}")  # imprime su etiqueta y los primeros 90 caracteres del título

# %% [markdown]
# ## 4. Frente de investigación: acoplamiento bibliográfico
#
# Dos artículos del corpus están **acoplados** si citan referencias comunes (Kessler, 1963). A diferencia de la cocitación, el acoplamiento es inmediato (no espera citas futuras) y sirve para detectar **frentes emergentes**. Se calcula con álgebra de matrices dispersas: si $A$ es la matriz artículo × referencia, $A A^\top$ da las referencias compartidas.
#
# Esta sección reutiliza `obras` y `referencias`, ambas ya en memoria desde el inicio del capítulo (no hay lectura de disco ni llamada a la API nueva); la red de acoplamiento `Gb` que resulta, igual que las anteriores, queda solo en memoria.

# %%
from scipy import sparse  # matrices dispersas (la mayoría de celdas en cero): necesarias porque artículo × referencia tiene muchísimas combinaciones vacías
from sklearn.preprocessing import normalize  # normaliza cada fila de una matriz para que su longitud (norma) sea 1

rec = obras[obras.anio >= 2022].work_id  # ids de artículos recientes (2022 en adelante): el "frente de investigación" se mira solo en lo más nuevo
r = referencias[referencias.work_id.isin(rec)]  # referencias citadas únicamente por esos artículos recientes
r = r[r.ref_id.map(r.ref_id.value_counts()) >= 2]  # descarta referencias citadas solo una vez (no sirven para acoplar artículos entre sí)
fil = {w: i for i, w in enumerate(r.work_id.unique())}  # diccionario que asigna a cada artículo citante un número de fila (0, 1, 2, …)
col = {x: j for j, x in enumerate(r.ref_id.unique())}  # diccionario que asigna a cada referencia un número de columna
A = sparse.csr_matrix((np.ones(len(r)), (r.work_id.map(fil), r.ref_id.map(col))), shape=(len(fil), len(col)))  # matriz dispersa artículo × referencia: 1 si el artículo cita esa referencia, 0 si no
S = normalize(A) @ normalize(A).T  # coseno de Salton
S.setdiag(0); S.eliminate_zeros()  # pone en cero la diagonal (un artículo no se acopla consigo mismo) y limpia los ceros explícitos para ahorrar memoria
S = sparse.triu(S).tocoo()  # se queda solo con la mitad superior de la matriz (S es simétrica: cada par ya estaría dos veces) y la pasa a formato de coordenadas (fila, columna, valor)
mask = S.data >= 0.2  # filtro: solo se conservan los pares de artículos con un acoplamiento de al menos 0,2
Gb = nx.Graph()  # crea un grafo vacío para la red de acoplamiento bibliográfico
inv = {i: w for w, i in fil.items()}  # diccionario inverso: de número de fila otra vez al id del artículo
Gb.add_weighted_edges_from((inv[i], inv[j], v) for i, j, v in zip(S.row[mask], S.col[mask], S.data[mask]))  # agrega un vínculo (artículo, artículo, peso) por cada par que pasó el filtro
g_b = ig.Graph.from_networkx(Gb)  # convierte el grafo a igraph para correr Leiden
part_b = leidenalg.find_partition(g_b, leidenalg.ModularityVertexPartition, weights="weight", seed=1)  # detecta comunidades de artículos acoplados: cada una es un posible frente de investigación
frente = pd.Series({g_b.vs[i]["_nx_name"]: k for k, m in enumerate(part_b) for i in m}, name="frente")  # serie: id de artículo → número de frente
fr = obras.set_index("work_id").join(frente, how="inner")  # une esa asignación de frente con la tabla de obras, quedándose solo con los artículos que entraron a la red
tabla = (fr.groupby("frente").agg(artículos=("titulo", "size"), tema=("tema_principal", lambda s: s.mode().iat[0]),
                                   fwci_mediano=("fwci", "median"))
         .sort_values("artículos", ascending=False).head(8).round(2))  # por cada frente: cuántos artículos tiene, su tema más frecuente y su FWCI mediano; los 8 frentes más grandes
verificar(len(tabla) >= 3, "se detectaron al menos tres frentes de investigación 2022–2024")  # falla si salieron menos de tres frentes (la detección no tendría sentido para el capítulo)
tabla

# %% [markdown]
# ## 5. Exportar a Gephi
#
# Hasta aquí, las redes `G` (países) y `Gi` (instituciones), con sus comunidades de Leiden y sus medidas de centralidad, solo existen en memoria: se perderían al cerrar el kernel. Aquí, por primera vez en este capítulo, se guardan localmente en disco, en `salidas/`. Gephi lee GEXF con atributos de nodo (comunidad, país, artículos) para colorear y dimensionar. También se exportan nodos y aristas en CSV, el formato que piden Tableau, Power BI, Flourish o Kumu.

# %%
nx.write_gexf(Gi, SALIDAS / "red_instituciones_colombia.gexf")  # guarda en disco la red institucional, en formato GEXF (con los atributos de nodo: comunidad, país, artículos), para abrirla en Gephi
nx.write_gexf(G, SALIDAS / "red_paises.gexf")  # guarda en disco la red de países, también en GEXF
pd.DataFrame([{"source": a, "target": b, **d} for a, b, d in Gi.edges(data=True)]).to_csv(
    SALIDAS / "red_instituciones_aristas.csv", index=False)  # guarda los vínculos de la red institucional como tabla CSV (origen, destino y sus atributos)
resumen.rename_axis("id").to_csv(SALIDAS / "red_instituciones_nodos.csv")  # guarda los nodos (instituciones) y sus atributos como tabla CSV
print(sorted(p.name for p in SALIDAS.glob("red_*")))  # lista los archivos "red_*" que quedaron en la carpeta de salidas

# %% [markdown]
# :::{admonition} De redes de coautoría a redes de actores de política
# :class: note
# El mismo código le sirve al análisis de políticas cambiando qué es un nodo: ministerios, agencias, ONG y organismos internacionales; y qué es un vínculo: aparecer juntos en un documento de política, firmar el mismo instrumento o citarse. El capítulo 5 construye esa red de actores a partir de textos de política con reconocimiento de entidades (spaCy).
# :::
#
# ## Ejercicios
#
# 1. **Comparar algoritmos.** Detecta comunidades en la red institucional con Louvain (`nx.community.louvain_communities`) y compara con Leiden usando el índice de Rand ajustado (`sklearn.metrics.adjusted_rand_score`).
# 2. **Evolución temporal.** Construye la red de países para 2015–2019 y 2020–2024. ¿Qué socios ganaron centralidad para Colombia?
# 3. **Gephi.** Abre `salidas/red_instituciones_colombia.gexf` en Gephi, aplica ForceAtlas2, colorea por `comunidad`, dimensiona por `articulos` y exporta un PNG. Escribe un párrafo de interpretación para un público no técnico.
# 4. **Robustez.** Repite la cocitación con umbral ≥ 2 y ≥ 5. ¿Los grupos se mantienen? Discute cómo el umbral cambia las conclusiones.

# %% [markdown]
# ## Lecturas y recursos
#
# - Newman [@newman2001] sobre la estructura de las redes de colaboración científica.
# - Katz y Martin [@katz1997] sobre qué cuenta como colaboración en investigación.
# - Small [@small1973] y Kessler [@kessler1963], los artículos que definieron la cocitación y el acoplamiento bibliográfico.
# - Traag, Waltman y van Eck [@traag2019] sobre el algoritmo de Leiden para detectar comunidades.
#
# ## Conclusiones
#
# 1. **Brasil es el intermediario de la región.** En la red de 155 países, Brasil tiene la mayor intermediación (0,27), seguido de México (0,21) y Colombia (0,12).
# 2. **Los socios de Colombia están fuera de la región.** Por volumen, Estados Unidos (181 artículos), Kenia (160), Italia (152), Francia (126) y el Reino Unido (112). Por fuerza relativa (Salton) son preferentes Italia (0,29), Kenia (0,26) y Francia (0,25), países con sedes de centros del CGIAR y de la FAO. Con México (0,06) y Brasil (0,03) los vínculos son débiles.
# 3. **Una red institucional con un centro claro.** El componente principal tiene 378 instituciones y 9 comunidades (modularidad 0,37). La comunidad del CIAT es la mayor (151 instituciones) y el CIAT conecta casi todas las demás (intermediación 0,87). La Universidad Nacional de Colombia lidera la segunda comunidad (52).
# 4. **Dos bases intelectuales.** La cocitación separa un grupo sobre dietas, salud y sostenibilidad (la Comisión EAT-Lancet, el informe SOFI 2020) de otro sobre intensificación sostenible y la demanda mundial de alimentos (Godfray, Foley, Tilman).
# 5. **Los frentes de 2022–2024** son la seguridad alimentaria y la salud, la fertilización, la sostenibilidad agrícola, el desarrollo rural y las actitudes de los consumidores.
