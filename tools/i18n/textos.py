"""Qué textos de una página se traducen y cómo se reemplazan.

Lo usan `extraer.py` (arma el catálogo en español) y `construir.py` (arma el sitio en
cada idioma). Un texto es: el contenido visible entre etiquetas (fuera de <script>,
<style> y <svg>), o un atributo que el navegador muestra (alt, aria-label, title,
placeholder) o comparte (las <meta> de descripción y OpenGraph), o un string de los
JS del formulario (ver JS_TRADUCIBLES).
"""
import re

PAGINAS = ['index.html', 'agentes-de-ia/index.html', 'channel-manager/index.html', 'crm/index.html',
           'huesped-plus/index.html', 'motor-de-reservas/index.html', 'pms/index.html', 'pos/index.html',
           'publicidad-digital/index.html', 'rms/index.html', 'sitio-web/index.html']
JS_TRADUCIBLES = ['assets/consulta.js', 'assets/contornos.js']

BLOQUES_SIN_TEXTO = re.compile(r'(<(script|style|svg)\b[^>]*>.*?</\2\s*>|<!--.*?-->)', re.S | re.I)
ATRIBUTOS = re.compile(r'(\b(?:alt|aria-label|title|placeholder)\s*=\s*")([^"]*)(")', re.I)
META = re.compile(r'(<meta\b[^>]*\b(?:name|property)\s*=\s*"(?:description|og:title|og:description|twitter:title|twitter:description)"[^>]*\bcontent\s*=\s*")([^"]*)(")', re.I)
LETRA = re.compile(r'[A-Za-zÁÉÍÓÚáéíóúÑñ]{2,}')
# Strings de JS: literales con letras y al menos un espacio o una tilde (frases, no claves).
JS_STR = re.compile(r"""('(?:[^'\\\n]|\\.)*'|`(?:[^`\\]|\\.)*`)""")


def _traducible(t: str) -> bool:
    t = t.strip()
    return bool(t) and bool(LETRA.search(t)) and not t.startswith(('http', '/', '#', '{', 'var(', '--'))


def textos_html(html: str):
    """Los textos traducibles de un HTML, en orden de aparición."""
    out = []
    for parte in BLOQUES_SIN_TEXTO.split(html)[::3]:
        if parte is None:
            continue
        for seg in re.split(r'<[^>]+>', parte):
            if _traducible(seg):
                out.append(' '.join(seg.split()))
    for m in ATRIBUTOS.finditer(html):
        if _traducible(m.group(2)):
            out.append(m.group(2).strip())
    for m in META.finditer(html):
        if _traducible(m.group(2)):
            out.append(m.group(2).strip())
    t = re.search(r'<title>(.*?)</title>', html, re.S)
    if t and _traducible(t.group(1)):
        out.append(' '.join(t.group(1).split()))
    return out


def traducir_html(html: str, cat: dict, svg: dict = None) -> str:
    """Reemplaza cada texto por su traducción (si falta, queda en español)."""
    def seg_sub(parte: str) -> str:
        def r(m):
            seg = m.group(0)
            clave = ' '.join(seg.split())
            if not _traducible(seg) or clave not in cat:
                return seg
            ini = seg[:len(seg) - len(seg.lstrip())]
            fin = seg[len(seg.rstrip()):]
            return ini + cat[clave] + fin
        # Entre etiquetas, al principio, al final, o el trozo entero (texto entre dos <svg>).
        return re.sub(r'(?<=>)[^<]+(?=<)|^[^<]+(?=<)|(?<=>)[^<]+$|^[^<]+$', r, parte)

    def svg_sub(bloque: str) -> str:
        # En un <svg> solo se traducen sus <text>/<tspan> (los nombres en las uvas),
        # con su propio diccionario: van partidos en dos renglones.
        if not svg or not bloque.lower().startswith('<svg'):
            return bloque
        def r(m):
            clave = ' '.join(m.group(2).split())
            return m.group(1) + svg.get(clave, m.group(2)) + '<'
        return re.sub(r'(<(?:text|tspan)\b[^>]*>)([^<]+)<', r, bloque)

    trozos = BLOQUES_SIN_TEXTO.split(html)
    salida = []
    i = 0
    while i < len(trozos):
        salida.append(seg_sub(trozos[i]) if trozos[i] else '')
        if i + 1 < len(trozos):
            salida.append(svg_sub(trozos[i + 1]))  # <script>/<style> intactos; del <svg>, solo sus textos
        i += 3
    html = ''.join(salida)
    esc = lambda s: s.replace('"', '&quot;')
    html = ATRIBUTOS.sub(lambda m: m.group(1) + esc(cat.get(m.group(2).strip(), m.group(2))) + m.group(3), html)
    html = META.sub(lambda m: m.group(1) + esc(cat.get(m.group(2).strip(), m.group(2))) + m.group(3), html)
    html = re.sub(r'<title>(.*?)</title>', lambda m: '<title>' + cat.get(' '.join(m.group(1).split()), m.group(1)) + '</title>', html, flags=re.S)
    return html


def textos_js(js: str):
    out = []
    for m in JS_STR.finditer(js):
        s = m.group(0)[1:-1]
        if LETRA.search(s) and (' ' in s or re.search(r'[áéíóúñ¿¡]', s)) and not s.startswith(('http', '/', 'input', '.', '#')) and 'querySelector' not in s:
            out.append(s)
    return out


def traducir_js(js: str, cat: dict) -> str:
    def r(m):
        s = m.group(0)
        q, cuerpo = s[0], s[1:-1]
        t = cat.get(cuerpo)
        if t is None:
            return s
        if q == "'":
            t = t.replace("\\'", "'").replace("'", "\\'")
        return q + t + q
    return JS_STR.sub(r, js)
