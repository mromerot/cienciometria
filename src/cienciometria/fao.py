"""Texto de los informes insignia de la FAO (descarga una vez y guarda el texto en caché)."""
import gzip
import time

import requests
from pypdf import PdfReader

from . import CRUDOS

DIR_PDF = CRUDOS / "pdf_fao"


def texto_pdf(codigo: str) -> str:
    """Igual que en el capítulo 5: descarga el PDF (una sola vez) y devuelve su texto, también en caché."""
    DIR_PDF.mkdir(exist_ok=True)
    cache = DIR_PDF / f"{codigo}.txt.gz"
    if cache.exists():
        return gzip.open(cache, "rt").read()
    pdf = DIR_PDF / f"{codigo}.pdf"
    if not pdf.exists():
        r = requests.get(f"https://www.fao.org/3/{codigo}/{codigo}.pdf", timeout=180,
                         headers={"User-Agent": "libro-cienciometria/0.1"})
        if r.status_code != 200 or not r.headers.get("content-type", "").startswith("application/pdf"):
            return ""
        pdf.write_bytes(r.content)
        time.sleep(1)
    paginas = []
    for pag in PdfReader(pdf).pages:
        try:
            paginas.append(pag.extract_text() or "")
        except Exception:
            paginas.append("")
    texto = "\n".join(paginas)
    with gzip.open(cache, "wt") as f:
        f.write(texto)
    return texto
