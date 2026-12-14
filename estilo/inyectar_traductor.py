"""Inyecta estilo/traducir.js al final del <head> de cada página compilada.

Uso: python3 estilo/inyectar_traductor.py _build/html
"""
import sys
from pathlib import Path

js = (Path(__file__).parent / "traducir.js").read_text(encoding="utf-8")
etiqueta = f"<script>{js}</script></head>"
raiz = Path(sys.argv[1] if len(sys.argv) > 1 else "_build/html")
n = 0
for f in raiz.rglob("*.html"):
    t = f.read_text(encoding="utf-8")
    if "translate.goog" not in t or "_x_tr_tl=en&_x_tr_hl=en\";" in t:
        continue  # sin botón (p. ej. el tablero) o ya inyectado
    f.write_text(t.replace("</head>", etiqueta, 1), encoding="utf-8")
    n += 1
print(f"traductor inyectado en {n} páginas")
