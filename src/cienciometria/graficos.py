"""Estilo común de gráficos (Plotly).

Paleta categórica validada (validate_palette.js, modo claro: CVD y visión normal PASS;
contraste < 3:1 en 4 tonos → siempre con etiquetas directas o tabla al lado).
El color sigue al país, nunca a su posición en un ranking.
"""
import plotly.graph_objects as go
import plotly.io as pio

from . import PAISES

COLOR_PAIS = dict(zip(PAISES, ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]))
COLOR_PAIS_NOMBRE = {PAISES[k]: v for k, v in COLOR_PAIS.items()}
CATEGORICA = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
SECUENCIAL = ["#e3effc", "#b5d3f6", "#7fb2ee", "#4a92e6", "#257de0", "#1b5fae", "#12407a"]
TEXTO, TEXTO_2, REJILLA = "#191919", "#666666", "#ececec"

pio.templates["cti"] = go.layout.Template(layout=dict(
    font=dict(family="Inter, Helvetica, Arial, sans-serif", size=13, color=TEXTO),
    title=dict(font=dict(size=16), x=0, xanchor="left"),
    paper_bgcolor="#ffffff", plot_bgcolor="#ffffff", colorway=CATEGORICA,
    xaxis=dict(gridcolor=REJILLA, linecolor="#cccccc", zeroline=False, tickfont=dict(color=TEXTO_2)),
    yaxis=dict(gridcolor=REJILLA, linecolor="#cccccc", zeroline=False, tickfont=dict(color=TEXTO_2)),
    hovermode="closest", hoverlabel=dict(bgcolor="#ffffff", font=dict(color=TEXTO)),
    legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0, title_text=""), margin=dict(l=60, r=30, t=90, b=100),
))
pio.templates.default = "plotly_white+cti"


def nota(fig, texto: str):
    """Añade la fuente o advertencia dentro de la figura (viaja con ella)."""
    fig.add_annotation(text=texto, xref="paper", yref="paper", x=0, y=0, yshift=-80, showarrow=False,
                       xanchor="left", yanchor="top", font=dict(size=11, color=TEXTO_2))
    return fig
