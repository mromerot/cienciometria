"""Escribe `estilo/cienciometria.css`: `banner/banner.css` + los íconos del libro.

Uso: `python3 estilo/construir_css.py` (después de cambiar `banner/banner.css`, un ícono o las tablas de abajo).

Íconos Lucide (lucide.dev, licencia ISC, en `estilo/iconos/`), como en el portal mromerot.github.io:
máscaras CSS (`::before`) que toman el color del texto, sin JavaScript. Al pasar el cursor, el ícono se
anima entero (sacudir, latir, rebotar…), con las mismas animaciones del portal. Se ponen en:
- el sidebar: páginas por el final de su dirección y carpetas por su título;
- las tarjetas de la portada: por la dirección del enlace;
- los títulos de sección de la portada: por su id.
Las direcciones se comparan por el final (`$=`) para que sirvan en local y con BASE_URL=/cienciometria.
"""
from pathlib import Path
from urllib.parse import quote

AQUI = Path(__file__).parent
RAIZ = AQUI.parent

# página (final de la dirección) -> (ícono, animación)
PAGINAS = {
    "modulos/fuentes": ("library", "hojear"),
    "modulos/limpieza": ("filter", "rebotar"),
    "modulos/indicadores": ("sigma", "subir"),
    "modulos/redes": ("waypoints", "latir"),
    "modulos/texto-politica": ("brain-circuit", "saltar"),
    "modulos/indicadores-cti": ("gauge", "girar"),
    "capitulos/pipeline-datos": ("database", "rebotar"),
    "capitulos/indicadores": ("chart-column", "subir"),
    "capitulos/redes": ("network", "latir"),
    "capitulos/nlp-temas": ("text-search", "oleaje"),
    "capitulos/ciencia-politica": ("landmark", "saltar"),
    "capitulos/textos-politica": ("scroll-text", "hojear"),
    "capitulos/atribucion-monitoreo": ("target", "latir"),
    "capitulos/tableros": ("layout-dashboard", "saltar"),
    "capitulos/bibliometrix-r": ("code", "oleaje"),
    "capitulos/big-data-nube": ("cloud", "vapor"),
    "capitulos/portafolio": ("folder-kanban", "rebotar"),
    "capitulos/case-study": ("globe", "girar"),
    "capitulos/prospectiva": ("sprout", "brisa"),
    "introduccion/introduccion": ("compass", "girar"),
    "desastres/introduccion": ("mountain", "sacudir"),
    "desastres/pipeline-datos": ("database", "rebotar"),
    "desastres/indicadores": ("chart-column", "subir"),
    "desastres/scopus": ("arrow-left-right", "oleaje"),
    "prospectiva/introduccion": ("telescope", "balancear"),
    "prospectiva/tendencias": ("trending-up", "subir"),
    "prospectiva/emergentes": ("radar", "girar"),
    "acerca/stack": ("layers", "subir"),
    "acerca/entorno": ("cog", "girar"),
}
# carpeta del sidebar (título en el toc de myst.yml) -> (ícono, animación)
CARPETAS = {
    "Cienciometría computacional: teoría y métodos": ("graduation-cap", "balancear"),
    "Cienciometría en Seguridad alimentaria e innovación agrícola": ("wheat", "brisa"),
    "Datos e indicadores": ("database-zap", "latir"),
    "Texto, IA y política": ("sparkles", "saltar"),
    "Comunicar y escalar": ("presentation", "rebotar"),
    "Portafolio": ("briefcase", "balancear"),
    "Prospectiva": ("telescope", "balancear"),
    "Cienciometría en Desastres": ("triangle-alert", "sacudir"),
    "Prospectiva científica computacional en Desastres": ("telescope", "balancear"),
    "Acerca de este sitio": ("info", "rebotar"),
}
# título de sección en la portada (id del h2) -> ícono de su carpeta
TITULOS = {
    "introducci-n": ("compass", "girar"),
    "cienciometr-a-computacional-teor-a-y-m-todos": CARPETAS["Cienciometría computacional: teoría y métodos"],
    "cienciometr-a-en-seguridad-alimentaria-e-innovaci-n-agr-cola": CARPETAS["Cienciometría en Seguridad alimentaria e innovación agrícola"],
    "cienciometr-a-en-desastres": CARPETAS["Cienciometría en Desastres"],
    "prospectiva-cient-fica-computacional-en-desastres": CARPETAS["Prospectiva científica computacional en Desastres"],
    "acerca-de-este-sitio": CARPETAS["Acerca de este sitio"],
}
INICIO = ("house", "rebotar")  # primera entrada del sidebar (la portada)

ANIMACIONES = """
/* Animaciones de los íconos (las mismas del portal mromerot.github.io) */
@keyframes ic-sacudir { 0%,100% { transform: rotate(0) } 20% { transform: rotate(-12deg) } 40% { transform: rotate(10deg) } 60% { transform: rotate(-6deg) } 80% { transform: rotate(4deg) } }
@keyframes ic-latir { 0%,100% { transform: scale(1) } 30% { transform: scale(1.18) } 55% { transform: scale(.96) } 75% { transform: scale(1.06) } }
@keyframes ic-rebotar { 0%,100% { transform: translateY(0) } 30% { transform: translateY(-22%) } 50% { transform: translateY(0) } 65% { transform: translateY(-9%) } 80% { transform: translateY(0) } }
@keyframes ic-balancear { 0%,100% { transform: rotate(0) } 25% { transform: rotate(14deg) } 55% { transform: rotate(-10deg) } 80% { transform: rotate(5deg) } }
@keyframes ic-brisa { 0%,100% { transform: rotate(0) translateX(0) } 35% { transform: rotate(-14deg) translateX(-6%) } 70% { transform: rotate(8deg) translateX(4%) } }
@keyframes ic-oleaje { 0%,100% { transform: translateX(0) } 25% { transform: translateX(-12%) } 75% { transform: translateX(12%) } }
@keyframes ic-subir { 0% { transform: translateY(18%) scale(.9); opacity: .4 } 60% { transform: translateY(-6%) scale(1.06); opacity: 1 } 100% { transform: none } }
@keyframes ic-vapor { 0%,100% { transform: translateY(0) } 25% { transform: translateY(-12%) rotate(-4deg) } 50% { transform: translateY(0) } 75% { transform: translateY(-6%) rotate(3deg) } }
@keyframes ic-hojear { 0%,100% { transform: perspective(60px) rotateY(0) } 35% { transform: perspective(60px) rotateY(28deg) } 70% { transform: perspective(60px) rotateY(-14deg) } }
@keyframes ic-saltar { 0%,100% { transform: scale(1) rotate(0) } 40% { transform: scale(1.16) rotate(-6deg) } 70% { transform: scale(.97) rotate(2deg) } }
@keyframes ic-girar { from { transform: rotate(0) } to { transform: rotate(360deg) } }
/* Al cargar, los íconos de la portada aparecen uno tras otro */
@keyframes ic-entrar { from { opacity: 0; transform: translateY(30%) scale(.7) } to { opacity: 1; transform: none } }
"""
ORIGEN = {"sacudir": "50% 15%", "balancear": "50% 95%", "brisa": "10% 90%"}


def uri_svg(icono: str) -> str:
    texto = (AQUI / "iconos" / f"{icono}.svg").read_text(encoding="utf-8")
    texto = texto[texto.index("<svg"):]  # sin el comentario de licencia (está en iconos/LICENSE)
    svg = " ".join(texto.split()).replace('stroke="currentColor"', 'stroke="black"')
    return "data:image/svg+xml," + quote(svg, safe=" =:/,';()-.")


# acceso directo al portal en la barra superior (partes/traducir.md)
PORTAL = '/* acceso directo al portal mromerot.github.io (hexágono del portal), parte navbar_end */\n:is(.myst-navbar-end, .myst-primary-sidebar-navbar-end) a[href="https://mromerot.github.io/"] { display: inline-flex; vertical-align: middle; width: 2.1rem; height: 2.1rem; margin-right: .5rem; border-radius: 999px; font-size: 0; color: transparent; text-decoration: none; background: url("data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 32 36\'%3E%3Cg fill=\'none\' stroke=\'%23E77500\' stroke-width=\'2.4\' stroke-linejoin=\'round\'%3E%3Cpath d=\'M16 2 30 10v16l-14 8L2 26V10z\'/%3E%3Cpath d=\'M16 10l7 4v8l-7 4-7-4v-8z\'/%3E%3C/g%3E%3C/svg%3E") center / 1.15rem no-repeat; border: 1px solid transparent; transition: border-color .2s, transform .2s; }\n:is(.myst-navbar-end, .myst-primary-sidebar-navbar-end) a[href="https://mromerot.github.io/"] > svg { display: none; }\n:is(.myst-navbar-end, .myst-primary-sidebar-navbar-end) a[href="https://mromerot.github.io/"]:is(:hover,:focus-visible) { border-color: #E77500; transform: rotate(30deg); }\n@media (prefers-reduced-motion: reduce) { :is(.myst-navbar-end, .myst-primary-sidebar-navbar-end) a[href="https://mromerot.github.io/"]:is(:hover,:focus-visible) { transform: none; } }\n'


def mascara(sel: str, icono: str, anim: str, hover: str) -> list[str]:
    u = uri_svg(icono)
    origen = f" transform-origin: {ORIGEN[anim]};" if anim in ORIGEN else ""
    return [
        f'{sel}::before {{ -webkit-mask-image: url("{u}"); mask-image: url("{u}");{origen} }}',
        f"{hover}::before {{ animation: ic-{anim} .9s cubic-bezier(.3,.7,.3,1) both; }}",
    ]


def reglas() -> str:
    sb = ".myst-primary-sidebar"
    sel_sb, sel_card, sel_h2, r = [], [], [], []
    # sidebar: portada, páginas y carpetas
    s = f'{sb} a.myst-toc-item[title="Infometría, cienciometría y bibliometría para CTI"]'
    sel_sb.append(s)
    r += mascara(s, *INICIO, hover=f"{s}:is(:hover,:focus-visible)")
    for ruta, (icono, anim) in PAGINAS.items():
        s = f'{sb} a.myst-toc-item[href$="/{ruta}"]'
        sel_sb.append(s)
        r += mascara(s, icono, anim, hover=f"{s}:is(:hover,:focus-visible)")
        c = f'a.myst-card[href$="/{ruta}"] .myst-card-title'
        sel_card.append(c)
        r += mascara(c, icono, anim, hover=f'a.myst-card[href$="/{ruta}"]:is(:hover,:focus-visible) .myst-card-title')
    for titulo, (icono, anim) in CARPETAS.items():
        s = f"{sb} .myst-toc-item > [title='{titulo}']"
        sel_sb.append(s)
        r += mascara(s, icono, anim, hover=f"{sb} .myst-toc-item:is(:hover,:focus-within) > [title='{titulo}']")
    for hid, (icono, anim) in TITULOS.items():
        h = f"article h2#{hid}"
        sel_h2.append(h)
        r += mascara(h, icono, anim, hover=f"{h}:hover")

    base = ("content: \"\"; display: inline-block; flex: none; background-color: currentColor; "
            "-webkit-mask-repeat: no-repeat; mask-repeat: no-repeat; -webkit-mask-position: center; mask-position: center; "
            "-webkit-mask-size: contain; mask-size: contain;")
    comunes = [
        "/* ---------------------------------------------------------------- íconos (generado por estilo/construir_css.py) */",
        ", ".join(f"{x}::before" for x in sel_sb)
        + f" {{ {base} width: 1.05em; height: 1.05em; margin-right: .55em; vertical-align: -0.15em; }}",
        ", ".join(f"{x}::before" for x in sel_card)
        + f" {{ {base} width: 1.5em; height: 1.5em; margin: 0 0 .55rem; display: block; color: var(--ic-acento); "
        "animation: ic-entrar .6s cubic-bezier(.22,1,.36,1) both; }",
        ", ".join(f"{x}::before" for x in sel_h2)
        + f" {{ {base} width: .95em; height: .95em; margin-right: .45em; vertical-align: -0.1em; color: var(--ic-acento); }}",
        # en las carpetas MyST pone el título en un div con title: fila flexible para el ícono
        ", ".join(f"{sb} .myst-toc-item > [title='{t}']" for t in CARPETAS) + " { display: flex; align-items: center; }",
        ":root { --ic-acento: #0f766e; } html.dark { --ic-acento: #5eead4; }",
        # entrada escalonada de las tarjetas de la portada
        *[f".myst-grid > a.myst-card:nth-child({i}) .myst-card-title::before {{ animation-delay: {0.05 * i:.2f}s; }}" for i in range(2, 13)],
    ]
    # botón de traducción (parte navbar_end, partes/traducir.md): ícono languages y forma de botón
    tr = ':is(.myst-navbar-end, .myst-primary-sidebar-navbar-end) a[href*="translate.goog"]'
    comunes += [
        f"{tr} {{ display: inline-flex; align-items: center; gap: .4em; padding: .3em .8em; border: 1px solid var(--ic-acento); "
        "border-radius: 999px; color: var(--ic-acento); font-size: .875rem; font-weight: 500; text-decoration: none; }",
        f"{tr}:is(:hover,:focus-visible) {{ background: var(--ic-acento); color: #fff; }} html.dark {tr}:is(:hover,:focus-visible) {{ color: #0b1f1d; }}",
        f"{tr} > svg {{ display: none; }}",
        f"{tr}::before {{ {base} width: 1.1em; height: 1.1em; }}",
    ]
    r += mascara(tr, "languages", "balancear", hover=f"{tr}:is(:hover,:focus-visible)")
    comunes.append(PORTAL)
    fin = "@media (prefers-reduced-motion: reduce) { .myst-primary-sidebar *::before, .myst-card-title::before, article h2::before, a[href*=\"translate.goog\"]::before { animation: none !important; } }"
    return "\n".join([ANIMACIONES.strip(), *comunes, *r, fin]) + "\n"


if __name__ == "__main__":
    base = (RAIZ / "banner" / "banner.css").read_text(encoding="utf-8")
    salida = AQUI / "cienciometria.css"
    salida.write_text(base.rstrip() + "\n\n" + reglas(), encoding="utf-8")
    print("escrito", salida.relative_to(RAIZ))
