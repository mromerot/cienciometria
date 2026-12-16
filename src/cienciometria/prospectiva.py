"""Herramientas de la sección «Prospectiva científica computacional en Desastres».

Diccionarios de búsqueda (amenazas, procesos de la gestión del riesgo, tecnologías emergentes y motores
de cambio) y funciones para contar menciones por año, comparar periodos y clasificar señales según los
atributos de Rotolo et al. (2015). Los patrones son expresiones regulares en inglés y español que se
buscan en el título, las palabras clave y el resumen de cada obra (en minúsculas). Una obra cuenta una
vez por término aunque lo mencione varias veces.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Diccionarios
# ---------------------------------------------------------------------------
AMENAZAS = {
    "Sismos": r"earthquake|seismic|seism|terremoto|sismo",
    "Volcanes": r"volcan|eruption|lahar|pyroclastic|erupci",
    "Movimientos en masa": r"landslide|mass movement|debris flow|slope (?:failure|instabilit|stabilit)|rockfall|deslizamiento|remoci[oó]n en masa",
    "Inundaciones": r"flood|inundaci",
    "Avenidas torrenciales": r"flash flood|torrential|avenida torrencial|debris flood",
    "Sequía": r"drought|sequ[ií]a",
    "Tsunami": r"tsunami",
    "Amenazas costeras": r"coastal (?:hazard|erosion|flood|risk)|sea[- ]level rise|storm surge|erosi[oó]n costera",
    "Ciclones tropicales": r"hurricane|tropical cyclone|tropical storm|hurac[aá]n",
    "Incendios forestales": r"wildfire|forest fire|bushfire|incendio forestal",
    "Calor extremo": r"heat ?wave|extreme heat|heat stress|ola de calor|calor extremo",
    "El Niño y La Niña": r"\benso\b|el ni[nñ]o|la ni[nñ]a",
    "Epidemias": r"epidemic|pandemic|covid|dengue|outbreak|epidemia|pandemia",
    "Tecnológicas": r"technological (?:hazard|risk|accident)|industrial accident|natech|oil spill|derrame",
}

PROCESOS = {
    "Conocimiento del riesgo": r"hazard (?:assessment|map|model)|risk (?:assessment|analysis|map|model)|vulnerabilit|exposure|susceptib|monitoring|early warning|evaluaci[oó]n del riesgo|amenaza|monitoreo",
    "Reducción del riesgo": r"mitigation|retrofit|land[- ]use planning|building code|nature-based|ecosystem-based|risk reduction|adaptation|mitigaci[oó]n|reforzamiento|ordenamiento territorial|adaptaci[oó]n",
    "Manejo de desastres": r"emergency (?:response|management)|disaster response|humanitarian|evacuation|relief|recovery|reconstruction|preparedness|respuesta|evacuaci[oó]n|reconstrucci[oó]n|recuperaci[oó]n|preparaci[oó]n",
}

# Tecnologías y métodos que señalan UNDRR (2025), la UIT y otros (2026), la OMM (2023) y la literatura reciente.
TECNOLOGIAS = {
    "Aprendizaje automático": r"machine learning|aprendizaje autom[aá]tico|random forest|xgboost|support vector|gradient boosting",
    "Aprendizaje profundo": r"deep learning|neural network|convolutional|\blstm\b|aprendizaje profundo|redes? neuronal",
    "IA generativa y modelos de lenguaje": r"generative (?:ai|artificial|adversarial)|large language model|\bllms?\b|chatgpt|\bgpt-?\d|ia generativa|modelos? de lenguaje",
    "IA explicable o informada por la física": r"explainab|\bxai\b|\bshap\b|interpretable (?:machine|models?|ai)|physics-informed|\bpinns?\b",
    "Sensores remotos y satélites": r"remote sensing|teledetecci[oó]n|satellite|sat[eé]lite|sentinel|landsat|modis",
    "Radar de apertura sintética (SAR, InSAR)": r"\binsar\b|\bsar\b|synthetic aperture|radar de apertura",
    "Drones": r"\buavs?\b|\bdrones?\b|unmanned aerial|no tripulad",
    "LiDAR": r"\blidar\b",
    "Internet de las cosas y sensores de bajo costo": r"\biot\b|internet of things|internet de las cosas|wireless sensor|low-cost (?:sensors?|seismometers?|monitoring)|sensores? de bajo costo|\bmems\b|arduino|raspberry",
    "Sistemas de alerta temprana": r"early warning|alerta temprana",
    "Gemelos digitales y BIM": r"digital twin|gemelos? digital|\bbim\b|building information model",
    "Plataformas en la nube y Earth Engine": r"google earth engine|cloud computing|computaci[oó]n en la nube|data cubes?|big data",
    "Ciencia ciudadana y redes sociales": r"citizen science|ciencia ciudadana|crowdsourc|social media|twitter|volunteered geographic|redes sociales",
    "Realidad virtual y aumentada": r"virtual reality|augmented reality|mixed reality|realidad (?:virtual|aumentada|mixta)",
    "Proyecciones climáticas (CMIP)": r"\bcmip\d?\b|climate projection|proyecciones? clim",
    "Soluciones basadas en la naturaleza": r"nature-based|basadas? en la naturaleza|ecosystem-based",
    "Riesgo compuesto y en cascada": r"compound (?:events?|risks?|floods?|hazards?|extremes?)|cascading|multi-hazard|multihazard|multiamenaza|riesgos? (?:compuestos?|en cascada|sist[eé]micos?)|systemic risk",
    "Financiamiento del riesgo": r"parametric insurance|seguros? param[eé]tric|catastrophe bonds?|\bcat bonds?|risk financ|financiaci[oó]n del riesgo|protecci[oó]n financiera",
    "Atribución de eventos extremos": r"(?:event|extreme|climate)[- ]attribution|attribution (?:of|to) (?:extreme|climate change|anthropogenic)",
    "Flujos reproducibles y código abierto": r"github|open[- ]source (?:code|software|tool)|c[oó]digo abierto|\bjupyter\b|docker|reproducib",
}

# Motores de cambio (megatendencias del Centro Común de Investigación de la Comisión Europea).
MOTORES = {
    "Cambio climático": r"climate change|cambio clim[aá]tico|global warming|calentamiento global",
    "Urbanización": r"urbani[sz]|urban growth|crecimiento urbano|informal settlement|asentamientos? informal|urban expansion",
    "Demografía y migración": r"demograph|demogr[aá]f|ageing|aging population|envejecimiento|migrant|migrante|displaced|desplazad|refugee",
    "Desigualdad y pobreza": r"inequalit|desigualdad|inequit|poverty|pobreza|social vulnerability|vulnerabilidad social",
    "Infraestructura crítica": r"critical infrastructure|infraestructura cr[ií]tica|lifelines?|power (?:grid|system)|road network|water supply|\bbridges?\b|\bdams?\b",
    "Salud": r"(?<!structural )\bhealth\b(?! monitoring)|\bsalud\b(?! estructural)|epidemi|pandemi|covid|disease|enfermedad|mortality",
    "Gobernanza": r"governance|gobernanza|public polic|pol[ií]ticas? p[uú]blicas?|institutional|institucional",
    "Digitalización": r"digitali[sz]|digital transformation|transformaci[oó]n digital|mobile app|web platform|cyber|ciber",
    "Inteligencia artificial": r"artificial intelligence|inteligencia artificial|machine learning|deep learning|neural network",
    "Seguridad alimentaria y recursos": r"food security|seguridad alimentaria|water scarcity|escasez de agua|supply chains?|cadenas? de suministro",
}


# ---------------------------------------------------------------------------
# Funciones
# ---------------------------------------------------------------------------
# Falsos positivos de la consulta de desastres (ver Módulo 5): «flooding» en la recuperación de petróleo,
# «erosion» en el mecanizado, «storm» en la tormenta de citocinas de la COVID-19 y la medicina clínica.
TEMAS_FUERA = r"Enhanced Oil Recovery|Abrasive Machining|COVID-19 Clinical|Long-Term Effects of COVID|COVID-19 Impact on Reproduction|SARS-CoV-2 and COVID-19 Research"
CAMPOS_FUERA = {"Dentistry", "Immunology and Microbiology", "Biochemistry, Genetics and Molecular Biology", "Materials Science"}


def en_alcance(obras: pd.DataFrame) -> pd.Series:
    """True para las obras que tratan de riesgo de desastres; quita temas y campos fuera de alcance."""
    clinica = (obras.campo == "Medicine") & (obras.subcampo != "Public Health, Environmental and Occupational Health")
    return ~(obras.tema_principal.fillna("").str.contains(TEMAS_FUERA) | obras.campo.isin(CAMPOS_FUERA) | clinica)


def texto(obras: pd.DataFrame) -> pd.Series:
    """Título, palabras clave y resumen en minúsculas: el texto donde se buscan los patrones."""
    return obras[["titulo", "palabras_clave", "resumen"]].fillna("").astype(str).agg(" ".join, axis=1).str.lower()


def marcar(textos: pd.Series, diccionario: dict[str, str]) -> pd.DataFrame:
    """Matriz obra × término (booleana): True si la obra menciona el término."""
    return pd.DataFrame({k: textos.str.contains(p, regex=True) for k, p in diccionario.items()}, index=textos.index)


def tasas(marcas: pd.DataFrame, anios: pd.Series, p1: range, p2: range) -> pd.DataFrame:
    """Menciones por año y tasa por cada 100 obras en dos periodos (descuenta el crecimiento del total)."""
    n1, n2 = anios.isin(p1).sum(), anios.isin(p2).sum()
    filas = []
    for t in marcas.columns:
        serie = anios[marcas[t]].value_counts().reindex(list(p1) + list(p2), fill_value=0)
        t1 = serie[list(p1)].sum() / n1 * 100
        t2 = serie[list(p2)].sum() / n2 * 100
        filas.append({"termino": t, "total": int(serie.sum()), "anios_presencia": int((serie > 0).sum()),
                      "primer_anio": int(serie[serie > 0].index.min()) if serie.sum() else np.nan,
                      "tasa_p1": t1, "tasa_p2": t2, "razon": t2 / t1 if t1 else np.inf if t2 else np.nan})
    return pd.DataFrame(filas).set_index("termino")


def senal(fila: pd.Series, minimo: int = 10, anios_min: int = 3, crecimiento: float = 1.5) -> str:
    """Clasificación operativa inspirada en Rotolo et al. (2015): emergente, estable, decreciente o señal débil."""
    if fila.total == 0:
        return "Ausente"
    if fila.total < minimo or fila.anios_presencia < anios_min:
        return "Señal débil"
    if fila.razon >= crecimiento:
        return "Emergente"
    if fila.razon <= 1 / crecimiento:
        return "Decreciente"
    return "Estable"
