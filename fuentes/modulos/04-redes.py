# ---
# jupyter:
#   kernelspec:
#     display_name: Python (cienciometria)
#     language: python
#     name: cienciometria
# ---

# %% [markdown]
# ---
# title: "Módulo 4. Redes y mapas del conocimiento científico"
# short_title: "M4. Redes y mapas"
# ---
#
# [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mromerot/cienciometria/blob/main/modulos/04-redes.ipynb)
#
# Los indicadores del [Módulo 3](03-indicadores.ipynb) cuentan; las redes relacionan. Una red de coautoría muestra quién trabaja con quién; una de acoplamiento bibliográfico agrupa los trabajos que leen lo mismo; una de cocitación revela qué obras la comunidad usa juntas como base intelectual. Cada red responde una pregunta distinta y ninguna es «el mapa» de un campo. Este módulo presenta los fundamentos, la teoría sobre la estructura social e intelectual de la ciencia y los métodos de detección de comunidades, y los aplica a la GRD colombiana en comparación con los otros cinco países.
#
# **Objetivos de aprendizaje.** Al terminar podrás:
# 1. Calcular y explicar medidas básicas de redes (grado, intermediación, densidad, componentes).
# 2. Distinguir coautoría, cocitación, acoplamiento bibliográfico, citación directa y palabras asociadas, y saber qué representa cada una.
# 3. Detectar comunidades con el algoritmo de Leiden y evaluar su estabilidad.
# 4. Etiquetar e interpretar los grupos de un mapa con evidencia de sus documentos.
#
# **Caso.** Corpus de GRD de los seis países; foco en Colombia.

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
from collections import Counter
from itertools import combinations

import igraph as ig
import leidenalg as la
import networkx as nx
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from scipy import sparse
from sklearn.metrics import adjusted_rand_score

from cienciometria import PAISES, SALIDAS, verificar
from cienciometria import openalex
from cienciometria.graficos import CATEGORICA, COLOR_PAIS_NOMBRE, nota
from cienciometria.temas import tema

T = tema("desastres")
SAL = SALIDAS / "modulos"; SAL.mkdir(parents=True, exist_ok=True)
obras = pd.read_parquet(T.procesados / "obras.parquet")
obra_pais = pd.read_parquet(T.procesados / "obra_pais.parquet")
autorias = pd.read_parquet(T.procesados / "autorias.parquet")
refs = pd.read_parquet(T.procesados / "referencias.parquet")
co_ids = set(obra_pais.loc[obra_pais.pais == "CO", "work_id"])
verificar(len(co_ids) > 1500, f"{len(co_ids):,} obras con Colombia y {len(refs):,} enlaces de referencia en el corpus".replace(",", "."))

# %% [markdown]
# ## A. Fundamentos de redes
#
# Una red (o grafo) tiene **nodos** y **aristas**. Se representa con una **matriz de adyacencia** *A*, donde *A*ᵢⱼ es el peso de la arista entre *i* y *j* (0 si no hay). Las medidas más usadas:
#
# | Medida | Qué mide | Lectura cienciométrica |
# |---|---|---|
# | Grado | número (o peso) de vecinos | con cuántos socios colabora una institución |
# | Intermediación | fracción de caminos más cortos que pasan por el nodo | quién hace de puente entre grupos |
# | Cercanía | inverso de la distancia media a los demás | qué tan rápido llega la información |
# | Densidad | aristas existentes ÷ posibles | qué tan conectado está el sistema |
# | Componentes | grupos desconectados entre sí | comunidades aisladas |
#
# Un ejemplo **sintético** de seis nodos (datos inventados para ilustrar) muestra cómo un nodo con pocos vecinos puede tener la mayor intermediación si conecta dos grupos:

# %%
A = np.array([[0, 1, 1, 0, 0, 0],
              [1, 0, 1, 0, 0, 0],
              [1, 1, 0, 1, 0, 0],
              [0, 0, 1, 0, 1, 1],
              [0, 0, 0, 1, 0, 1],
              [0, 0, 0, 1, 1, 0]])
nombres = ["A", "B", "C (puente)", "D (puente)", "E", "F"]
g_ej = nx.relabel_nodes(nx.from_numpy_array(A), dict(enumerate(nombres)))
pd.DataFrame({"grado": dict(g_ej.degree()), "intermediación": nx.betweenness_centrality(g_ej),
              "cercanía": nx.closeness_centrality(g_ej)}).round(2).assign(nota="datos sintéticos")

# %% [markdown]
# Las redes de colaboración científica tienen propiedades de «mundo pequeño»: pocos pasos separan a casi cualquier par de autores, y unos pocos autores muy conectados mantienen unida la red [@newman2001].
#
# ## B. Teoría y métodos
#
# ### B.1 La estructura social de la ciencia
#
# Price observó que en cada especialidad un grupo pequeño de científicos muy productivos mantiene contacto frecuente, se envía preprints y define la agenda: lo llamó **colegio invisible** [@price_beaver1966]. Crane lo puso a prueba con datos de comunicación entre investigadores y encontró una estructura de grupos conectados por unos pocos miembros centrales [@crane1969]. Las redes de coautoría son la huella medible de esa estructura, con las salvedades sobre coautoría y colaboración del Módulo 3 [@katz1997].
#
# ### B.2 La estructura intelectual: cocitación y acoplamiento
#
# Dos medidas de cercanía entre documentos, propuestas con diez años de diferencia, miran en direcciones opuestas:
#
# - **Acoplamiento bibliográfico** [@kessler1963]: dos artículos están acoplados si citan las mismas referencias. Es fijo desde la publicación y agrupa los trabajos **actuales** que comparten base: el **frente de investigación**.
# - **Cocitación** [@small1973]: dos documentos están cocitados si otros los citan juntos. Cambia con el tiempo y agrupa las obras que la comunidad usa como **base intelectual**. Con la idea de símbolo de concepto (Módulo 3), un grupo de cocitación es un conjunto de conceptos que se invocan juntos.
# - **Citación directa**: une a quien cita con quien es citado. Para clasificar grandes conjuntos de publicaciones, la citación directa representa mejor el frente de investigación que las otras dos [@boyack2010] y es la base de la clasificación por publicaciones del CWTS [@waltman2012dc].
# - **Palabras asociadas** (*co-word*): dos términos están relacionados si aparecen juntos en los mismos documentos. Callon y colaboradores lo propusieron para seguir cómo se traducen los problemas entre actores [@callon1983].
#
# Al construir estas redes, una obra con muchas referencias genera muchísimos pares. El conteo fraccionado reparte el peso para que esas obras no dominen la red [@perianes2016]; aquí se usa la normalización por coseno, que divide la coincidencia entre la raíz del producto de los totales.
#
# ### B.3 Detección de comunidades
#
# Una comunidad es un grupo de nodos más conectados entre sí que con el resto. La **modularidad** compara las aristas dentro de los grupos con las que habría por azar. El algoritmo de **Louvain** la optimiza de forma rápida [@blondel2008], pero puede producir comunidades internamente desconectadas; el algoritmo de **Leiden** lo corrige y es más rápido [@traag2019]. Ambos tienen un parámetro de **resolución**: valores altos producen más grupos y más pequeños. No hay una resolución «correcta»: es una decisión del analista que se documenta y cuya sensibilidad se prueba.
#
# ### B.4 Herramientas
#
# | Herramienta | Tipo | Uso |
# |---|---|---|
# | NetworkX | Python | medidas y ejemplos pequeños |
# | igraph + leidenalg | Python (núcleo en C/C++) | redes grandes y comunidades Leiden |
# | VOSviewer [@vaneck2010] | aplicación de escritorio (CWTS) | mapas de redes bibliométricas, visualización |
# | CiteSpace [@chen2006] | aplicación de escritorio | frentes de investigación y ráfagas en el tiempo |
# | [networkanalysis](https://github.com/CWTSLeiden/networkanalysis) | biblioteca Java (CWTS) | Leiden, Louvain y la disposición de VOSviewer |
# | [publicationclassification](https://github.com/CWTSLeiden/publicationclassification) | biblioteca Java (CWTS) | clasificación multinivel por citación directa |
#
# El repositorio de la escuela de verano del CWTS ([CSSS](https://github.com/CWTSLeiden/CSSS)) enseña estos métodos con igraph y leidenalg sobre datos de Web of Science; este módulo usa las mismas bibliotecas con datos de OpenAlex.
#
# ## C. Laboratorio
#
# **Pregunta.** ¿Qué estructura de colaboración e intelectual tiene la GRD en Colombia frente a los otros cinco países?
#
# ### C.1 Red de colaboración institucional de Colombia

# %%
au_co = autorias[autorias.work_id.isin(co_ids)].dropna(subset=["institucion_id"]).drop_duplicates(["work_id", "institucion_id"])
nombre_inst = au_co.drop_duplicates("institucion_id").set_index("institucion_id")[["institucion", "pais"]]
aristas = Counter()
for _, g in au_co.groupby("work_id"):
    ids_ = sorted(g.institucion_id)
    if 1 < len(ids_) <= 25:  # se omiten consorcios enormes, que conectan a todos con todos
        peso = 1 / (len(ids_) - 1)  # conteo fraccionado de la colaboración
        for a, b in combinations(ids_, 2):
            aristas[(a, b)] += peso
G = nx.Graph()
G.add_weighted_edges_from((a, b, w) for (a, b), w in aristas.items())
nx.set_node_attributes(G, nombre_inst.institucion.to_dict(), "nombre")
nx.set_node_attributes(G, nombre_inst.pais.to_dict(), "pais")
gc = G.subgraph(max(nx.connected_components(G), key=len)).copy()
resumen_red = pd.Series({"instituciones": G.number_of_nodes(), "vínculos": G.number_of_edges(),
                         "densidad": round(nx.density(G), 4),
                         "% de instituciones en el componente principal": round(gc.number_of_nodes() / G.number_of_nodes() * 100, 1),
                         "instituciones colombianas": sum(1 for _, p in G.nodes(data="pais") if p == "CO")}).to_frame("valor")
resumen_red

# %%
inter = nx.betweenness_centrality(gc, weight=None, k=min(500, gc.number_of_nodes()), seed=1)
cent = pd.DataFrame({"institución": nx.get_node_attributes(gc, "nombre"), "país": nx.get_node_attributes(gc, "pais"),
                     "socios": dict(gc.degree()), "intermediación": inter})
cent["intermediación"] = cent.intermediación.round(3)
cent.sort_values("intermediación", ascending=False).head(12)

# %% [markdown]
# La red tiene 1.582 instituciones, de las cuales solo 173 son colombianas: la mayoría de los nodos son socios extranjeros. Todas quedan en un único componente porque cada obra tiene al menos una institución colombiana. La intermediación identifica los **puentes**, las instituciones por las que pasa la colaboración entre grupos que de otro modo no se conectarían. La Universidad Nacional de Colombia es, de lejos, el principal puente (más de una cuarta parte de los caminos más cortos pasa por ella). Le siguen Los Andes, la Javeriana y la del Norte, y aparecen tres puentes extranjeros: el CNRS y el IRD franceses y el CONICET argentino. Una institución puede tener muchos socios sin ser puente si todos sus socios ya están conectados entre sí: el CNRS tiene más socios que la Javeriana pero menos intermediación. La intermediación se calcula con una muestra de 500 nodos para que sea rápida, así que es una aproximación.
#
# ### C.2 Acoplamiento bibliográfico: el frente de investigación colombiano
#
# Se construye la matriz obra × referencia de las obras colombianas, se calcula el acoplamiento (referencias compartidas) normalizado por coseno y se detectan comunidades con Leiden.

# %%
r_co = refs[refs.work_id.isin(co_ids)]
obras_idx = {w: i for i, w in enumerate(sorted(r_co.work_id.unique()))}
refs_idx = {r: j for j, r in enumerate(sorted(r_co.ref_id.unique()))}
M = sparse.csr_matrix((np.ones(len(r_co)), (r_co.work_id.map(obras_idx), r_co.ref_id.map(refs_idx))),
                      shape=(len(obras_idx), len(refs_idx)))
C = (M @ M.T).tocoo()                         # referencias compartidas entre pares de obras
n_refs = np.asarray(M.sum(axis=1)).ravel()
mask = (C.row < C.col) & (C.data >= 2)        # al menos 2 referencias en común
w = C.data[mask] / np.sqrt(n_refs[C.row[mask]] * n_refs[C.col[mask]])
g_ac = ig.Graph(n=len(obras_idx), edges=list(zip(C.row[mask], C.col[mask])), edge_attrs={"weight": w})
g_ac.vs["work_id"] = list(obras_idx)

def leiden(g, resolucion=1.0, semilla=42):
    p = la.find_partition(g, la.RBConfigurationVertexPartition, weights="weight",
                          resolution_parameter=resolucion, seed=semilla)
    return np.array(p.membership)

memb = leiden(g_ac)
tam = pd.Series(memb).value_counts()
conectadas = np.asarray(g_ac.degree()) > 0
verificar(conectadas.mean() > 0.6, f"{conectadas.mean():.0%} de las obras colombianas comparten ≥ 2 referencias con al menos otra")
print(f"Obras: {g_ac.vcount()}, aristas: {g_ac.ecount()}, grupos con ≥ 20 obras: {(tam >= 20).sum()}")

# %%
def etiquetar(ids_grupo, n=6):
    """Palabras clave más frecuentes de un grupo (de las palabras clave de OpenAlex)."""
    pc = obras.set_index("work_id").loc[ids_grupo, "palabras_clave"].dropna().str.split("; ").explode().str.lower()
    return ", ".join(pc.value_counts().head(n).index)

grupos = pd.DataFrame({"work_id": g_ac.vs["work_id"], "grupo": memb, "conectada": conectadas})
grupos = grupos[grupos.conectada]
principales = grupos.grupo.value_counts().loc[lambda s: s >= 20].index
frente = pd.DataFrame([{"grupo": int(k), "obras": (grupos.grupo == k).sum(),
                        "palabras clave más frecuentes": etiquetar(grupos.loc[grupos.grupo == k, "work_id"])}
                       for k in principales]).set_index("grupo")
frente

# %% [markdown]
# Cada grupo es un frente de investigación: obras colombianas que se apoyan en la misma literatura. Las etiquetas salen de las palabras clave de los propios documentos, no de una clasificación externa. Aparecen los grandes temas de la GRD colombiana: geodinámica de los Andes, variabilidad climática por El Niño y La Niña, sequía e incendios, erosión del suelo, erosión costera, volcanes activos (Galeras, Nevado del Ruiz), fragilidad sísmica, deslizamientos por lluvia, paleoclima, inundaciones urbanas y efectos de sitio sísmicos. Un grupo es un **falso positivo de la consulta**: «recuperación mejorada de petróleo» por inyección de polímeros (*polymer flooding*), que entró por la palabra *flooding*. El mapa sirve también para auditar la precisión del [Módulo 1](01-fuentes.ipynb). El [Módulo 5](05-texto-politica.ipynb) contrasta estos frentes con métodos de texto.
#
# ### C.3 ¿Qué tan estables son los grupos?

# %%
base = leiden(g_ac, 1.0)
sens = []
for res in [0.5, 0.75, 1.0, 1.5, 2.0]:
    for semilla in [1, 2, 3]:
        m_ = leiden(g_ac, res, semilla)
        sens.append({"resolución": res, "semilla": semilla, "grupos ≥ 20 obras": (pd.Series(m_).value_counts() >= 20).sum(),
                     "ARI frente a resolución 1, semilla 42": adjusted_rand_score(base[conectadas], m_[conectadas])})
sens = pd.DataFrame(sens).groupby("resolución").agg({"grupos ≥ 20 obras": "mean", "ARI frente a resolución 1, semilla 42": ["mean", "min"]}).round(2)
sens

# %% [markdown]
# El índice de Rand ajustado (ARI) mide cuánto coinciden dos particiones (1 = idénticas, 0 = como el azar). Con la misma resolución y otra semilla, el ARI es de 0,81 en promedio: el algoritmo tiene un componente de azar que mueve cerca de una quinta parte de las asignaciones, sobre todo en los bordes entre grupos. Al cambiar la resolución, el número de grupos grandes pasa de 9 a 17 y el ARI baja a 0,6. Los grupos grandes y nítidos (volcanes, ENSO, deslizamientos) se mantienen; los pequeños se parten o se funden. Un informe debe declarar la resolución y mostrar que las conclusiones no cambian con valores cercanos.
#
# ### C.4 Cocitación: la base intelectual
#
# Se toman las 300 obras más citadas por los artículos colombianos (estén o no en el corpus), se cuentan sus cocitaciones y se agrupan con Leiden. Sus títulos se recuperan de OpenAlex con caché.

# %%
top_refs = r_co.ref_id.value_counts().head(300)
rc = r_co[r_co.ref_id.isin(top_refs.index)]
cocit = Counter()
for _, g in rc.groupby("work_id"):
    for a, b in combinations(sorted(g.ref_id), 2):
        cocit[(a, b)] += 1
nodos = list(top_refs.index); idx = {r: i for i, r in enumerate(nodos)}
pares = [(idx[a], idx[b], c / np.sqrt(top_refs[a] * top_refs[b])) for (a, b), c in cocit.items() if c >= 2]
g_cc = ig.Graph(n=len(nodos), edges=[(a, b) for a, b, _ in pares], edge_attrs={"weight": [p for _, _, p in pares]})
m_cc = leiden(g_cc, 1.0)

meta = []
for lote in openalex.en_lotes(nodos, 50):
    meta += openalex.descargar("works", "desastres_m4_cocitadas", filtro="openalex:" + "|".join(lote),
                               select=["id", "display_name", "publication_year"])
titulos = {openalex.id_corto(m["id"]): f'{m["display_name"]} ({m["publication_year"]})' for m in meta}
verificar(len(titulos) >= 290, f"títulos recuperados para {len(titulos)} de las 300 obras más citadas")
base_int = pd.DataFrame({"ref_id": nodos, "grupo": m_cc, "citas desde Colombia": top_refs.values})
base_int["título"] = base_int.ref_id.map(titulos)
resumen_cc = (base_int.sort_values("citas desde Colombia", ascending=False).groupby("grupo")
              .agg(obras=("ref_id", "size"), **{"tres obras más citadas del grupo": ("título", lambda s: " · ".join(s.head(3).str[:70]))})
              .query("obras >= 10").sort_values("obras", ascending=False))
resumen_cc

# %% [markdown]
# La base intelectual de la GRD colombiana es **regional y temática**: la hidroclimatología de los Andes colombianos, la geodinámica del norte de los Andes, la geocronología y la evolución tectónica, el disparo de deslizamientos por infiltración de lluvia, la sensibilidad de la Amazonia a la sequía, la estratigrafía del volcán Galeras y los frentes fríos del Caribe. Comparada con el frente de investigación (C.2), muestra qué conocimiento previo sostiene cada línea. Cada grupo funciona como un conjunto de «símbolos de concepto» que la comunidad invoca junto.
#
# ### C.5 Palabras asociadas

# %%
pc = obras[obras.work_id.isin(co_ids)].set_index("work_id").palabras_clave.dropna().str.lower().str.split("; ")
frec = Counter(k for lista in pc for k in set(lista))
vocab = [k for k, _ in frec.most_common(120)]; iv = {k: i for i, k in enumerate(vocab)}
cow = Counter()
for lista in pc:
    for a, b in combinations(sorted({k for k in lista if k in iv}), 2):
        cow[(a, b)] += 1
ed = [(iv[a], iv[b], c / np.sqrt(frec[a] * frec[b])) for (a, b), c in cow.items() if c >= 3]
g_cw = ig.Graph(n=len(vocab), edges=[(a, b) for a, b, _ in ed], edge_attrs={"weight": [p for _, _, p in ed]})
m_cw = leiden(g_cw, 1.0)
temas_cw = (pd.DataFrame({"término": vocab, "grupo": m_cw, "frecuencia": [frec[k] for k in vocab]})
            .sort_values("frecuencia", ascending=False).groupby("grupo")
            .agg(términos=("término", "size"), principales=("término", lambda s: ", ".join(s.head(8))))
            .query("términos >= 5").sort_values("términos", ascending=False))
temas_cw

# %% [markdown]
# ### C.6 Citación directa en los seis países: un mapa al estilo CWTS
#
# Con las citas **entre obras del corpus** se construye una red de citación directa para los seis países y se agrupa con Leiden, como hace la clasificación por publicaciones del CWTS [@waltman2012dc] (aquí con un solo nivel y sin la ampliación con referencias externas). Luego se mide cuánto pesa cada país en cada grupo.

# %%
dentro = refs[refs.ref_id.isin(obras.work_id)]
ids_all = {w: i for i, w in enumerate(obras.work_id)}
g_dc = ig.Graph(n=len(ids_all), edges=list(zip(dentro.work_id.map(ids_all), dentro.ref_id.map(ids_all))))
g_dc.es["weight"] = 1.0
g_dc = g_dc.as_undirected(combine_edges="sum")
m_dc = leiden(g_dc, 0.5)
asig = pd.DataFrame({"work_id": list(ids_all), "grupo": m_dc, "grado": g_dc.degree()})
asig = asig[asig.grado > 0]
grandes = asig.grupo.value_counts().loc[lambda s: s >= 150].index
asig = asig[asig.grupo.isin(grandes)]
verificar(len(grandes) >= 5, f"{len(grandes)} grupos de citación directa con ≥ 150 obras; cubren {len(asig) / len(obras):.0%} del corpus")
mix = (obra_pais.merge(asig, on="work_id").assign(nombre=lambda d: d.pais.map(PAISES))
       .pivot_table(index="grupo", columns="nombre", values="work_id", aggfunc="count", fill_value=0))
etiq = {k: etiquetar(asig.loc[asig.grupo == k, "work_id"], 4) for k in mix.index}
cuota = mix.div(mix.sum(axis=0), axis=1)                    # qué parte de cada país cae en cada grupo
rca = cuota.div(mix.sum(axis=1) / mix.values.sum(), axis=0)  # ventaja relativa: cuota del país ÷ cuota del total
rca.index = [f"{k}: {etiq[k]}" for k in rca.index]
fig = px.imshow(rca.round(2), text_auto=True, color_continuous_scale="RdBu", color_continuous_midpoint=1, aspect="auto",
                labels={"color": "Especialización relativa"},
                title="Especialización de cada país en los grupos de citación directa (1 = promedio del corpus)")
fig.update_layout(height=120 + 38 * len(rca), margin=dict(l=380))
nota(fig, "Grupos de Leiden (resolución 0,5) en la red de citas entre obras del corpus; etiquetas: palabras clave más frecuentes.")
fig.show()

# %% [markdown]
# Un valor mayor que 1 indica que el país dedica a ese grupo una parte de su producción mayor que el promedio de los seis. El mapa muestra **especialización**, no tamaño. Colombia se especializa en deslizamientos (1,9), inundaciones urbanas y drenaje (1,8), erosión costera (1,7) y volcanes (1,4); Chile en el terremoto del Maule y los megaterremotos de subducción (3,8); México en la sismicidad de la Ciudad de México (3,4) y en el paleoclima y los ciclones (3,7); Perú en El Niño y la sequía (3,3); Brasil en sequía, incendios y erosión en la Amazonia. Dos grupos son de geología de cuencas sedimentarias (Paraná, Neuquén) sin relación directa con el riesgo: otra huella de la precisión de la consulta. Es el mismo índice de ventaja relativa que el Módulo 5 aplica a temas detectados con texto [@balassa1965].
#
# ## D. Ejercicios
#
# 1. **Conceptual.** Un comité quiere identificar los temas emergentes de la GRD colombiana. ¿Usarías cocitación o acoplamiento bibliográfico? Justifica con la diferencia entre base intelectual y frente de investigación.
# 2. **Computacional.** Repite el acoplamiento de C.2 con conteo completo (sin normalizar por coseno) y compara las particiones con el ARI. ¿Qué obras cambian de grupo y por qué?
# 3. **Caso colombiano.** Construye la red de colaboración solo con instituciones colombianas (excluye las extranjeras). ¿Cambian los puentes? ¿Qué regiones del país quedan en la periferia de la red?
#
# ## E. Lecturas y recursos
#
# | Tipo | Recurso |
# |---|---|
# | Artículo | @boyack2010, comparación de cocitación, acoplamiento y citación directa |
# | Artículo | @traag2019, el algoritmo de Leiden |
# | Artículo | @perianes2016, conteo completo y fraccionado en redes |
# | Revisión | @borner2003, visualización de dominios del conocimiento |
# | Repositorio | [CWTSLeiden/CSSS](https://github.com/CWTSLeiden/CSSS): cuadernos de redes con igraph y leidenalg de la escuela de verano del CWTS |
# | Software | [VOSviewer](https://www.vosviewer.com/) (CWTS), [CiteSpace](https://citespace.podia.com/) |
# | Diapositivas | Robinson-García, N. (2026). *Visualization tools: Overview and examples*. ESSS. [doi:10.5281/zenodo.22703624](https://doi.org/10.5281/zenodo.22703624) |
# | Capítulo | [cap. 3 del flujo agro](../capitulos/03-redes.ipynb), las mismas redes para seguridad alimentaria |
#
# ## F. Conclusiones y puente al Módulo 5
#
# - Cada red responde una pregunta: coautoría (quién trabaja con quién), acoplamiento (frente de investigación), cocitación (base intelectual), citación directa (clasificación) y palabras asociadas (vocabulario).
# - La intermediación identifica puentes; el grado, socios. No son lo mismo.
# - Las comunidades dependen de la resolución y de la semilla: se declara la resolución y se mide la estabilidad.
# - Las etiquetas de un grupo son una interpretación que se apoya en sus documentos.
#
# El [Módulo 5](05-texto-politica.ipynb) llega a los temas por otro camino, el texto de títulos y resúmenes, y cierra con el uso de la ciencia en la política.
#
# ## G. Quiz
#
# **1.** Dos artículos de 2024 citan muchas referencias en común. ¿Qué relación tienen?
# - a) Cocitación
# - b) Acoplamiento bibliográfico
# - c) Citación directa
#
# :::{dropdown} Respuesta
# **b.** El acoplamiento se basa en referencias compartidas y queda fijo desde la publicación.
# :::
#
# **2.** ¿Qué mide la intermediación de una institución en una red de coautoría?
# - a) Su número de socios
# - b) Cuánto pasa por ella la conexión entre otros pares de instituciones
# - c) Su número de artículos
#
# :::{dropdown} Respuesta
# **b.** Es la fracción de caminos más cortos que pasan por el nodo: identifica puentes.
# :::
#
# **3.** ¿Qué ventaja tiene Leiden sobre Louvain?
# - a) Garantiza comunidades internamente conectadas y es más rápido
# - b) No necesita parámetro de resolución
# - c) Siempre encuentra el número verdadero de comunidades
#
# :::{dropdown} Respuesta
# **a.** Louvain puede producir comunidades desconectadas por dentro. Ambos tienen resolución y ninguno conoce un número «verdadero».
# :::
#
# **4.** Un ARI de 0,9 entre dos ejecuciones con distinta semilla indica…
# - a) que las particiones son casi idénticas
# - b) que el 90 % de los nodos está en un solo grupo
# - c) que la red tiene 90 % de densidad
#
# :::{dropdown} Respuesta
# **a.** El ARI compara particiones: 1 es idéntico, 0 es lo esperado por azar.
# :::
#
# **5.** Según Price, un «colegio invisible» es…
# - a) una universidad sin sede física
# - b) un grupo pequeño de investigadores muy productivos en contacto frecuente que define la agenda de una especialidad
# - c) una red de revistas
#
# :::{dropdown} Respuesta
# **b.** Crane (1969) lo puso a prueba con datos de comunicación entre investigadores.
# :::
