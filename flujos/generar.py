"""Genera los diagramas de flujo animados de los capítulos (SVG + CSS, sin bibliotecas).

Cada diagrama es un HTML autocontenido en flujos/flujo-NN-*.html que el libro sirve como
archivo estático (myst.yml → static_files) y muestra con un iframe después de
«Qué vas a practicar». Estilo: el mismo azul marino y la misma paleta del banner.

Uso:  python flujos/generar.py
"""
from pathlib import Path
from html import escape

AQUI = Path(__file__).parent
ANCHO = 920

TIPOS = {  # color, nombre en la leyenda
    "fuente": ("#257de0", "Fuente de datos"),
    "proceso": ("#00b894", "Transformación o análisis"),
    "control": ("#f2a600", "Control o decisión"),
    "almacen": ("#f47230", "Datos guardados"),
    "salida": ("#ee7fac", "Resultado"),
}
LINEA, FALLA = "#6b8cc4", "#f47230"


class Nodo:
    def __init__(self, x, y, tipo, titulo, sub="", sec="", w=160, opcional=False):
        self.x, self.y, self.tipo, self.titulo, self.w, self.sec, self.opc = x, y, tipo, titulo, w, sec, opcional
        self.sub = [s for s in sub.split("|") if s]
        self.h = 34 + 14 * len(self.sub)
        # ancho mínimo para que el título no choque con la marca de sección ni el texto se salga
        minimo = max(11 + 6.9 * len(titulo) + (8 + 6.5 * len(sec) if sec else 0) + 9,
                     *(16 + 5.5 * len(s) for s in self.sub or [""]))
        if minimo > w:
            print(f"  aviso: «{titulo}» necesita {minimo:.0f} px y tiene {w}")

    @property
    def x2(self): return self.x + self.w
    @property
    def y2(self): return self.y + self.h
    @property
    def cx(self): return self.x + self.w / 2
    @property
    def cy(self): return self.y + self.h / 2


def ruta(a, b):
    """Conector ortogonal entre dos nodos."""
    if b.x >= a.x2 + 8:
        s, e = (a.x2, a.cy), (b.x, b.cy)
    elif b.x2 <= a.x - 8:
        s, e = (a.x, a.cy), (b.x2, b.cy)
    elif b.y >= a.y2:
        s, e = (a.cx, a.y2), (b.cx, b.y)
        if abs(s[0] - e[0]) < 1:
            return [s, e]
        my = (s[1] + e[1]) / 2
        return [s, (s[0], my), (e[0], my), e]
    else:
        s, e = (a.cx, a.y), (b.cx, b.y2)
        if abs(s[0] - e[0]) < 1:
            return [s, e]
        my = (s[1] + e[1]) / 2
        return [s, (s[0], my), (e[0], my), e]
    if abs(s[1] - e[1]) < 1:
        return [s, e]
    mx = (s[0] + e[0]) / 2
    return [s, (mx, s[1]), (mx, e[1]), e]


def largo(pts):
    return sum(abs(x2 - x1) + abs(y2 - y1) for (x1, y1), (x2, y2) in zip(pts, pts[1:]))


def svg_nodo(n):
    color = TIPOS[n.tipo][0]
    guion = ' stroke-dasharray="5 4"' if n.opc or n.tipo == "control" else ""
    t = [f'<g class="nodo"><rect x="{n.x}" y="{n.y}" width="{n.w}" height="{n.h}" rx="9" '
         f'fill="{color}" fill-opacity=".13" stroke="{color}" stroke-width="1.6"{guion}/>']
    t.append(f'<text x="{n.x + 11}" y="{n.y + 21}" class="tit">{escape(n.titulo)}</text>')
    for i, s in enumerate(n.sub):
        t.append(f'<text x="{n.x + 11}" y="{n.y + 37 + 14 * i}" class="sub">{escape(s)}</text>')
    if n.sec:
        t.append(f'<text x="{n.x2 - 9}" y="{n.y + 20}" class="sec" fill="{color}" text-anchor="end">{escape(n.sec)}</text>')
    t.append("</g>")
    return "".join(t)


def html(numero, titulo, descripcion, nodos, aristas, alto):
    capas_l, capas_p, capas_t = [], [], []
    for i, ar in enumerate(aristas):
        a, b = nodos[ar[0]], nodos[ar[1]]
        op = ar[2] if len(ar) > 2 else {}
        pts = op.get("pts") or ruta(a, b)
        d = "M" + " L".join(f"{x:.0f} {y:.0f}" for x, y in pts)
        color = FALLA if op.get("falla") else LINEA
        clase = "flujo opc" if op.get("opcional") else "flujo"
        capas_l.append(f'<path class="{clase}" d="{d}" stroke="{color}" marker-end="url(#f{"r" if op.get("falla") else "a"})"/>')
        if not op.get("opcional"):
            dur = max(1.4, largo(pts) / 95)
            ini = op.get("paso", i) * 0.45
            punto = FALLA if op.get("falla") else TIPOS[b.tipo][0]
            capas_p.append(f'<circle r="4" fill="{punto}" class="punto"><animateMotion dur="{dur:.1f}s" '
                           f'begin="{ini:.2f}s" repeatCount="indefinite" path="{d}"/></circle>')
        if op.get("etq"):
            (x1, y1), (x2, y2) = max(zip(pts, pts[1:]), key=lambda s: abs(s[1][0] - s[0][0]) + abs(s[1][1] - s[0][1]))
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            w = 6.2 * len(op["etq"]) + 10
            capas_t.append(f'<rect x="{mx - w / 2:.0f}" y="{my - 9:.0f}" width="{w:.0f}" height="17" rx="4" class="etqf"/>'
                           f'<text x="{mx:.0f}" y="{my + 4:.0f}" class="etq" text-anchor="middle"'
                           f'{" fill=" + chr(34) + FALLA + chr(34) if op.get("falla") else ""}>{escape(op["etq"])}</text>')
    usados = list(dict.fromkeys(n.tipo for n in nodos.values()))
    ley, x = [], 14
    for tp in usados:
        color, nombre = TIPOS[tp]
        ley.append(f'<rect x="{x}" y="{alto - 22}" width="11" height="11" rx="3" fill="{color}" fill-opacity=".3" stroke="{color}"/>'
                   f'<text x="{x + 17}" y="{alto - 12.5}" class="ley">{nombre}</text>')
        x += 30 + 6.3 * len(nombre)
    ley.append(f'<text x="{ANCHO - 14}" y="{alto - 12.5}" class="ley" text-anchor="end">§ = sección del capítulo</text>')
    cuerpo = "\n".join(capas_l + capas_t + [svg_nodo(n) for n in nodos.values()] + capas_p + ley)
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Capítulo {numero}: {escape(titulo)}</title>
<style>
  html, body {{ margin: 0; height: 100%; }}
  body {{ background: radial-gradient(120% 140% at 15% 10%, #16325c 0%, #0d1f3c 50%, #070f20 100%);
         font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
  svg {{ display: block; width: 100%; height: 100%; }}
  .tit {{ fill: #e8eefb; font-size: 13.5px; font-weight: 650; }}
  .sub {{ fill: #b8c6e3; font-size: 10.8px; }}
  .sec {{ font-size: 11px; font-weight: 700; }}
  .ley {{ fill: #8fa2c6; font-size: 10.5px; }}
  .etq {{ fill: #b8c6e3; font-size: 10.5px; font-style: italic; }}
  .etqf {{ fill: #0d1f3c; }}
  .flujo {{ fill: none; stroke-width: 1.6; stroke-dasharray: 6 5; }}
  .flujo.opc {{ opacity: .5; }}
  .punto {{ filter: drop-shadow(0 0 4px currentColor); }}
  @media (prefers-reduced-motion: no-preference) {{
    .flujo {{ animation: corre 0.9s linear infinite; }}
  }}
  @keyframes corre {{ to {{ stroke-dashoffset: -11; }} }}
</style></head>
<body>
<svg viewBox="0 0 {ANCHO} {alto}" role="img" aria-labelledby="t d" preserveAspectRatio="xMidYMid meet">
<title id="t">Flujo de trabajo del capítulo {numero}: {escape(titulo)}</title>
<desc id="d">{escape(descripcion)}</desc>
<defs>
  <marker id="fa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M1 1L9 5L1 9" fill="none" stroke="{LINEA}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></marker>
  <marker id="fr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M1 1L9 5L1 9" fill="none" stroke="{FALLA}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></marker>
</defs>
{cuerpo}
</svg>
<script>
  // Sin animación si la persona pidió reducir el movimiento
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) {{
    document.querySelectorAll('.punto').forEach(c => c.remove());
    document.querySelector('svg').pauseAnimations();
  }}
</script>
</body></html>
"""


N = Nodo
DIAGRAMAS = {}

# ---------- Capítulo 1: pipeline de datos ----------
n = {
    "api": N(20, 70, "fuente", "API de OpenAlex", "una consulta por país|cursor + select", "§1"),
    "crudos": N(200, 70, "almacen", "Datos en bruto", "JSON tal como llega|datos/crudos", "§1"),
    "dedup": N(380, 70, "proceso", "Deduplicar", "una obra, varias|consultas de país", "§2"),
    "norm": N(560, 70, "proceso", "Normalizar", "JSON anidado → tablas:|obras, autorías, temas…", "§2"),
    "ctrl": N(740, 70, "control", "Controles", "verificar(): ¿únicas?|¿años y países válidos?", "§3"),
    "pq": N(740, 210, "almacen", "Parquet", "una tabla por archivo|datos/procesados", "§4"),
    "db": N(560, 210, "almacen", "DuckDB", "vistas sobre Parquet", "§4"),
    "sql": N(380, 210, "salida", "Preguntas en SQL", "joins, agregados|ventanas", "§5"),
    "caps": N(200, 210, "salida", "Insumo de los", "capítulos 2 a 10", ""),
    "scopus": N(20, 210, "fuente", "Scopus (opcional)", "misma ingesta|con licencia", "§6", opcional=True),
}
a = [("api", "crudos", {"paso": 0}), ("crudos", "dedup", {"paso": 1}), ("dedup", "norm", {"paso": 2}),
     ("norm", "ctrl", {"paso": 3}), ("ctrl", "pq", {"paso": 4, "etq": "pasa"}), ("pq", "db", {"paso": 5}),
     ("db", "sql", {"paso": 6}), ("sql", "caps", {"paso": 7}),
     ("scopus", "crudos", {"opcional": True}),
     ("ctrl", "api", {"falla": True, "paso": 6, "etq": "falla: el pipeline se detiene; revisar la consulta",
                      "pts": [(820, 70), (820, 40), (100, 40), (100, 70)]})]
DIAGRAMAS["01-pipeline"] = ("1", "Pipeline de datos y SQL",
    "De la API de OpenAlex a datos en bruto, deduplicación, normalización en tablas, controles de calidad que "
    "detienen el proceso si fallan, Parquet y DuckDB, y preguntas en SQL que alimentan el resto del libro.", n, a, 320)

# ---------- Capítulo 4: texto, temas y aprendizaje automático ----------
n = {
    "corpus": N(20, 60, "almacen", "Corpus del cap. 1", "títulos y resúmenes", ""),
    "spacy": N(200, 60, "proceso", "spaCy", "lemas, palabras vacías|frases nominales", "§1"),
    "tfidf": N(380, 60, "proceso", "TF-IDF", "matriz documento-|término", "§2"),
    "nmf": N(560, 60, "proceso", "NMF", "número de temas con|criterio explícito", "§2"),
    "prev": N(740, 60, "salida", "Prevalencia", "por país y temas|emergentes", "§3"),
    "val": N(740, 200, "control", "Validación externa", "temas vs. topics|de OpenAlex (AMI)", "§4", w=170),
    "clf": N(380, 200, "proceso", "Clasificador", "¿acción climática?|regresión logística", "§5"),
    "ev": N(560, 200, "control", "Evaluación", "métricas en prueba|y coeficientes", "§5"),
}
a = [("corpus", "spacy", {"paso": 0}), ("spacy", "tfidf", {"paso": 1}), ("tfidf", "nmf", {"paso": 2}),
     ("nmf", "prev", {"paso": 3}), ("nmf", "val", {"paso": 3}), ("tfidf", "clf", {"paso": 3}), ("clf", "ev", {"paso": 4})]
DIAGRAMAS["04-nlp-temas"] = ("4", "Texto, temas y aprendizaje automático",
    "El corpus pasa por spaCy y TF-IDF; de ahí salen dos ramas: temas no supervisados con NMF, que se miden por "
    "país y se validan contra OpenAlex, y un clasificador supervisado que se evalúa e interpreta.", n, a, 310)

# ---------- Capítulo 5: de la ciencia a la política ----------
n = {
    "inf": N(20, 50, "fuente", "Informes insignia", "de la FAO desde 2020", "§2"),
    "pdf": N(200, 50, "proceso", "PDF → texto", "pypdf, con caché", "§2"),
    "doi": N(380, 50, "proceso", "Extraer DOI", "de las referencias", "§2"),
    "emp": N(560, 50, "control", "Emparejar", "con OpenAlex en lotes|tasa de emparejamiento", "§2"),
    "tr": N(740, 50, "almacen", "Trazas", "ciencia → política|trazas_fao.parquet", "§2"),
    "corpus": N(20, 190, "almacen", "Corpus del cap. 1", "artículos con DOI", ""),
    "cit": N(200, 190, "fuente", "Obras citantes", "informes y organismos|de política (OpenAlex)", "§1"),
    "ind": N(560, 190, "salida", "Indicadores de uptake", "tasa, desfase, revistas|y países", "§1–2", w=230),
    "wiki": N(200, 320, "fuente", "Wikipedia", "menciones de los|artículos", "§3"),
    "att": N(560, 320, "salida", "Atención social", "comparada con las|citas académicas", "§3", w=230),
}
a = [("inf", "pdf", {"paso": 0}), ("pdf", "doi", {"paso": 1}), ("doi", "emp", {"paso": 2}), ("emp", "tr", {"paso": 3}),
     ("tr", "ind", {"paso": 4}), ("corpus", "cit", {"paso": 0}), ("cit", "ind", {"paso": 1}),
     ("corpus", "wiki", {"paso": 0}), ("wiki", "att", {"paso": 1})]
DIAGRAMAS["05-ciencia-politica"] = ("5", "De la ciencia a la política",
    "Tres rutas: citas desde documentos de política registradas en OpenAlex; la réplica del método Overton, que "
    "extrae DOI de informes en PDF y los empareja con OpenAlex; y las menciones en Wikipedia como atención social.",
    n, a, 410)

# ---------- Capítulo 6: documentos de política a escala ----------
n = {
    "inf": N(20, 190, "fuente", "Informes de política", "texto de los PDF|(caché del cap. 5)", ""),
    "seg": N(200, 190, "proceso", "Segmentar", "párrafos limpios", "§1"),
    "mar": N(400, 20, "proceso", "Marcos discursivos", "libro de códigos", "§2", w=180),
    "cod": N(400, 105, "proceso", "Codificación", "dos codificadores", "§3", w=180),
    "act": N(400, 190, "proceso", "Actores (NER)", "entidades con spaCy", "§4", w=180),
    "dif": N(400, 275, "proceso", "Difusión", "conceptos: ciencia → política", "§5", w=180),
    "vin": N(400, 360, "proceso", "Vínculos candidatos", "similitud de texto", "§6", w=180),
    "mar2": N(660, 20, "salida", "Evolución de marcos", "por año", "", w=200),
    "kap": N(660, 105, "control", "Acuerdo κ de Cohen", "¿el código es fiable?", "", w=200),
    "red": N(660, 190, "salida", "Red de actores", "de política", "", w=200),
    "des": N(660, 275, "salida", "Desfase temporal", "del artículo al informe", "", w=200),
    "par": N(660, 360, "salida", "Pares artículo ↔ pasaje", "para revisión humana", "", w=200),
    "fl": N(20, 460, "fuente", "FAOLEX", "leyes y políticas|nacionales (CSV)", "§7"),
    "tri": N(400, 460, "proceso", "Códigos trilingües", "en + es + pt: resúmenes en|el idioma del documento", "§7", w=180),
    "pais": N(660, 460, "salida", "Marcos por país", "seis países", "§7", w=200),
}
a = [("inf", "seg", {"paso": 0})] + [("seg", k, {"paso": 1}) for k in ("mar", "cod", "act", "dif", "vin")] + \
    [(k, v, {"paso": 2}) for k, v in (("mar", "mar2"), ("cod", "kap"), ("act", "red"), ("dif", "des"), ("vin", "par"))] + \
    [("fl", "tri", {"paso": 0}), ("tri", "pais", {"paso": 1})]
DIAGRAMAS["06-textos-politica"] = ("6", "Documentos de política a escala",
    "El texto de los informes se segmenta y alimenta cinco análisis: marcos discursivos, codificación con acuerdo "
    "entre codificadores, red de actores, difusión de conceptos y vínculos candidatos con artículos. FAOLEX aplica "
    "el libro de códigos, en tres idiomas, a la legislación de seis países.", n, a, 565)

# ---------- Capítulo 7: atribución y monitoreo ----------
n = {
    "af": N(20, 60, "proceso", "Afirmación de", "contribución|+ teoría del cambio", "§1"),
    "pr": N(200, 60, "control", "Pruebas de", "process tracing|aro, pistola humeante…", "§2"),
    "ba": N(380, 60, "proceso", "Actualización", "bayesiana|prior → posterior", "§2"),
    "co": N(560, 60, "salida", "Confianza", "por artículo, para|todas las trazas", "§3"),
    "mo": N(740, 60, "salida", "Monitoreo", "marco con línea base|calculada con los datos", "§5"),
    "ev": N(200, 220, "fuente", "Evidencia", "trazas de los|capítulos 5 y 6", ""),
    "se": N(470, 220, "control", "Sensibilidad", "¿cambia la conclusión|con otros supuestos?", "§4"),
}
a = [("af", "pr", {"paso": 0}), ("ev", "pr", {"paso": 0}), ("pr", "ba", {"paso": 1}), ("ba", "co", {"paso": 2}),
     ("co", "mo", {"paso": 3}),
     ("co", "se", {"paso": 3, "pts": [(640, 122), (640, 252), (630, 252)]}),
     ("se", "ba", {"paso": 4, "pts": [(470, 252), (460, 252), (460, 122)]})]
DIAGRAMAS["07-atribucion-monitoreo"] = ("7", "Atribución y monitoreo",
    "Una afirmación de contribución se contrasta con la evidencia mediante las pruebas del process tracing; la "
    "confianza se actualiza con lógica bayesiana, se somete a análisis de sensibilidad y termina en un marco de "
    "monitoreo con línea base.", n, a, 330)

# ---------- Capítulo 8: tableros ----------
n = {
    "tab": N(20, 165, "almacen", "Tablas del cap. 1", "+ enlaces de política|del cap. 5", ""),
    "do": N(260, 30, "almacen", "dim_obra", "título, año, revista", "§1"),
    "he": N(260, 165, "almacen", "hechos_obra_pais", "citas, FWCI, top 10 %|acceso abierto", "§1", w=170),
    "dp": N(260, 300, "almacen", "dim_pais", "código y nombre", "§1"),
    "ir": N(490, 165, "control", "Integridad", "¿todo hecho tiene|su dimensión?", "§1"),
    "csv": N(710, 70, "salida", "CSV para Tableau", "y Power BI|(relación 1:*)", "§1", w=190),
    "html": N(710, 250, "salida", "Tablero HTML", "Plotly, filtros|y notas de lectura", "§2–3", w=190),
}
a = [("tab", "do", {"paso": 0}), ("tab", "he", {"paso": 0}), ("tab", "dp", {"paso": 0}),
     ("do", "he", {"paso": 1, "etq": "work_id"}), ("dp", "he", {"paso": 1, "etq": "pais"}),
     ("he", "ir", {"paso": 2}), ("ir", "csv", {"paso": 3}), ("ir", "html", {"paso": 3})]
DIAGRAMAS["08-tableros"] = ("8", "Tableros",
    "Las tablas del corpus se reorganizan en un modelo en estrella (una tabla de hechos y dos dimensiones), se "
    "verifica la integridad referencial y se exportan a CSV para Tableau y Power BI y a un tablero HTML.", n, a, 390)

# ---------- Capítulo 10: big data y nube ----------
n = {
    "s3": N(20, 60, "fuente", "Snapshot de OpenAlex", "Parquet en S3|cientos de GB", "", w=170),
    "man": N(210, 60, "control", "Manifiesto", "registros y tamaño|antes de procesar", "§1"),
    "dk": N(390, 60, "proceso", "DuckDB remoto", "proyección de columnas|filtros empujados", "§2–3", w=170),
    "wk": N(580, 60, "proceso", "Obras: muestra", "de particiones|UNNEST de listas", "§3"),
    "cs": N(760, 60, "control", "Costo y tiempo", "extrapolar a toda|la base", "§4", w=150),
    "ins": N(580, 210, "proceso", "Instituciones", "entidad completa|por HTTP", "§2"),
    "lk": N(760, 210, "almacen", "Data lake local", "Parquet particionado|(estilo hive)", "§5", w=150),
}
a = [("s3", "man", {"paso": 0}), ("man", "dk", {"paso": 1}), ("dk", "wk", {"paso": 2}), ("wk", "cs", {"paso": 3}),
     ("dk", "ins", {"paso": 2}), ("ins", "lk", {"paso": 3}), ("cs", "lk", {"paso": 4})]
DIAGRAMAS["10-big-data-nube"] = ("10", "Big data y nube",
    "Antes de procesar se lee el manifiesto del snapshot; DuckDB consulta el Parquet remoto pidiendo solo las "
    "columnas y filas necesarias; con una muestra se estima el costo de procesar todo y los resultados se guardan "
    "en un data lake particionado.", n, a, 310)


if __name__ == "__main__":
    css = []
    for slug, (num, tit, desc, nodos, aristas, alto) in DIAGRAMAS.items():
        (AQUI / f"flujo-{slug}.html").write_text(html(num, tit, desc, nodos, aristas, alto), encoding="utf-8")
        print(f"flujo-{slug}.html  {ANCHO}×{alto}")
