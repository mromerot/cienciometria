"""Preparación del entorno en Google Colab (no importa pandas ni numpy a propósito)."""
import importlib.metadata as md
import os
import subprocess
import sys
from pathlib import Path

REQ = Path(__file__).resolve().parents[2] / "requirements-colab.txt"
# módulo importado -> distribución en PyPI; si cambian estando ya cargados, hay que reiniciar
_SENSIBLES = {"numpy": "numpy", "pandas": "pandas", "sklearn": "scikit-learn",
              "scipy": "scipy", "pyarrow": "pyarrow", "plotly": "plotly"}


def preparar() -> None:
    cargados = {m: md.version(d) for m, d in _SENSIBLES.items() if m in sys.modules}
    print("Instalando dependencias del libro (la primera vez tarda 1–2 minutos)…")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(REQ)], check=True)
    cambiados = [d for m, d in _SENSIBLES.items() if m in cargados and md.version(d) != cargados[m]]
    if cambiados:
        print(f"Se actualizaron {', '.join(cambiados)}. Colab reiniciará el entorno: "
              "cuando termine, vuelve a ejecutar esta celda y sigue con el cuaderno.")
        sys.stdout.flush()
        os.kill(os.getpid(), 9)
    print("✔ Entorno listo")
