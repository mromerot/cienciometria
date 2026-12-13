"""Consultas booleanas largas, escritas una vez y traducidas a cada base de datos.

La consulta de desastres viene de una búsqueda en Scopus de tres bloques:
(amenazas) AND (contexto de riesgo) AND NOT (exclusiones). Las listas de abajo son los
términos de Scopus; `a_scopus()` las devuelve tal cual y `a_openalex()` las traduce.

Diferencias que la traducción corrige (OpenAlex, modo exacto, sin stemming):
- Los comodines (*) solo funcionan en el modo exacto (`title_and_abstract.search.exact`).
- Scopus empareja plurales y variantes ortográficas solo; el modo exacto no. Por eso se
  agrega * a la última palabra (storm → storm*, vulnerability → vulnerabilit*) y la
  variante estadounidense de «modelling».
- En las exclusiones se escriben los plurales a mano (gene OR genes): «gene*» atraparía «general».
- Las tildes no importan («el niño» = «el nino»).
Cambio de contenido respecto a la consulta original: «vulcan*» → «volcan*» (vulcan* no
encuentra volcano ni volcanic).
"""
from __future__ import annotations

DESASTRES_AMENAZAS = [
    'avalanche*', 'cyclone', '"debris flow"', 'drought', '"el niño"', '"el niño southern oscillation"', 'ENSO',
    '"la niña"', 'earthquake*', 'erosion', 'flood*', 'geohazard', '"ground motion"', 'heatwave', 'hurricane*',
    'landslide*', 'storm', '"storm surges"', 'tsunami*', '"technological risk"', '"technological hazard"',
    '"volcanic eruption"', 'volcan*', 'wildfire*']

DESASTRES_CONTEXTO = [
    '"annual average loss"', '"build back better"', '"building code"', '"building typology"', '"capacity assessment"',
    '"capacity development"', '"coping capacity"', '"contingency planning"', '"critical infrastructure"', 'damage',
    'disaster*', '"decision making"', '"disaster education"', '"disaster loss database"', '"disaster management"',
    '"disaster risk"', '"disaster risk assessment"', '"disaster risk governance"', '"disaster resilience"',
    '"disaster risk information"', '"disaster risk management"', '"disaster risk reduction"', '"early warning system"',
    '"economic loss*"', 'evacuation', '"extensive disaster risk"', '"earthquake engineering"', '"emerging risks"',
    'erupt*', 'exposure', '"exposure database"', '"exposed elements"', 'fire', '"forest fire*"', '"fire hazards"',
    '"fire detection"', '"flood control"', '"flow discharge*"', 'geohazard', '"global earthquake model"',
    '"fragility function"', '"ground motion prediction equation"', '"hazardous event"', 'hazard', '"hazard assessment"',
    '"hazard curve"', '"biological hazards"', '"environmental hazards"', '"geological hazards"', '"geophysical hazards"',
    '"hydrometeorological hazards"', '"multi-hazard"', '"technological hazards"', '"heavy rainfall"', 'hydrodynamic*',
    '"hydrolog* modelling"', 'impact*', '"intensive disaster risk"', 'knowledge', '"lesson* learn*"',
    '"loss exceedance curve"', '"loss probability distribution"', 'mitigation', 'modelling',
    '"national platform for disaster risk reduction"', '"natural disaster*"', '"natural risk"', '"natural hazard*"',
    'neotectonic*', '"peak ground acceleration"', '"peak ground displacement"', '"peak ground velocity"', 'precipitation',
    'prediction', 'prevention', '"probability of exceedance"', '"probabilistic hazard assessment"',
    '"probabilistic risk assessment"', '"probabilistic seismic hazard"', '"probabilistic seismic risk"', '"return period"',
    '"probable maximum loss"', '"residual risk"', '"response spectrum"', '"risk analysis"', '"risk assessment"',
    '"risk management"', '"risk model*"', '"risk perception"', '"risk transfer"', 'retrofitting', '"seismic assessment"',
    '"seismic catalogue"', '"seismic fault*"', '"seismic hazard*"', '"seismicity model"', '"seismic deaggregation"',
    '"seismic record*"', '"seismic risk"', '"seismic* paramet*"', 'seismology', 'simulation', '"site effects"',
    '"social vulnerability index"', '"spectral acceleration"', '"spectral displacement"', '"spectral velocity"',
    '"structural measures"', '"non-structural measures"', '"structural response"', '"underlying disaster risk drivers"',
    '"urban risk"', 'vulnerability', '"vulnerability index"', '"vulnerability function"', 'adaptation',
    '"nature-based solution*"', 'resilience', '"risk reduction"', 'emergenc*', '"emergency response"', '"disaster relief"',
    '"humanitarian supply chain"', '"humanitarian logistics"', '"disaster preparedness"', '"shelter construction"',
    '"rapid deployment houses"', '"rapid deployment shelter"', '"emergency housing"', '"emergency shelter materials"',
    '"modular construction"', 'preparedness', '"reconstruction processes"', 'reconstruction', 'recovery',
    'rehabilitation', 'response', '"sendai framework"', 'sendai']

DESASTRES_EXCLUIR = [
    '"agricultural management"', 'arthropathy', 'bean', 'cariology', 'cassava', 'crop', 'dental', 'gene', 'genomic',
    'genoty*', 'legume', 'loci', 'microbiome', 'micronutrient*', 'niche*', '"phaseolus vulgaris"', '"plant yield"',
    'phosphorus', 'protein', 'rice', 'sorghum', '"zea may"']

# Exclusiones con plurales explícitos para el modo exacto de OpenAlex
DESASTRES_EXCLUIR_OA = [
    '"agricultural management"', 'arthropath*', 'bean', 'beans', 'cariology', 'cassava', 'crop', 'crops', 'dental',
    'gene', 'genes', 'genomic*', 'genoty*', 'legume*', 'loci', 'microbiome*', 'micronutrient*', 'niche*',
    '"phaseolus vulgaris"', '"plant yield*"', 'phosphorus', 'protein*', 'rice', 'sorghum', '"zea may*"']

_SIN_PLURAL = {'ENSO', 'sendai', 'knowledge', '"el niño"', '"el niño southern oscillation"', '"la niña"'}


def _plural(t: str) -> list[str]:
    """Agrega * a la última palabra y, si dice «modelling», también la variante «modeling»."""
    if t in _SIN_PLURAL or t.endswith('*') or t.endswith('*"'):
        out = [t]
    else:
        comillas = t.endswith('"')
        base = t[:-1] if comillas else t
        if base.split()[-1].strip('"').endswith('y') and len(base.split()[-1]) > 4:
            base = base[:-1]  # vulnerability → vulnerabilit* (cubre el plural -ies)
        out = [base + '*' + ('"' if comillas else '')]
    return out + [x.replace('modelling', 'modeling') for x in out if 'modelling' in x]


def _ajustar(terminos: list[str]) -> list[str]:
    return list(dict.fromkeys(x for t in terminos for x in _plural(t)))


def _o(terminos: list[str]) -> str:
    return "(" + " OR ".join(terminos) + ")"


def desastres_openalex() -> str:
    """Valor para el filtro `title_and_abstract.search.exact` de OpenAlex."""
    return (_o(_ajustar(DESASTRES_AMENAZAS)) + " AND " + _o(_ajustar(DESASTRES_CONTEXTO))
            + " NOT " + _o(DESASTRES_EXCLUIR_OA))


def desastres_scopus() -> str:
    """La consulta de Scopus (sin país ni años, que se agregan al usarla)."""
    return (f"TITLE-ABS-KEY{_o(DESASTRES_AMENAZAS)} AND TITLE-ABS-KEY{_o(DESASTRES_CONTEXTO)} "
            + " ".join(f"AND NOT {t}" for t in DESASTRES_EXCLUIR))
