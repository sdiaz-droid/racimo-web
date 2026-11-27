"""Arma el sitio publicable de racimo.tech, en todos los países e idiomas, en dist/.

Uso:  python3 tools/i18n/construir.py     (después: tools/publicar.sh)

Fuente: el sitio en español tal como está en la raíz del repo (index.html y una
carpeta por producto). Salida, en dist/:

  /                         home, «Otros países» en español
  /producto/<producto>/     cada producto
  /es-ar/, /es-cl/, /es-co/, /es-mx/, /es-pe/   lo mismo por país (mismo texto en
                            español; cambia el país que trae elegido el formulario)
  /pt/, /en/                portugués e inglés (textos de tools/i18n/pt.json y en.json)

Arriba de cada página va el selector de país, que lleva a la MISMA página en el otro
país. Las direcciones viejas (/channel-manager/, /google-ads…) redirigen con 301.
"""
import json
import re
import shutil
from pathlib import Path

from textos import JS_TRADUCIBLES, PAGINAS, traducir_html, traducir_js

RAIZ = Path(__file__).resolve().parents[2]
AQUI = Path(__file__).resolve().parent
DIST = RAIZ / 'dist'
ORIGEN = 'https://www.racimo.tech'

# código, prefijo de URL, lang/hreflang, idioma de los textos, nombre en el selector, bandera, país del formulario
LOCALES = [
    ('es', '', 'es', 'es', 'Otros países', '🌎', None),
    ('es-ar', '/es-ar', 'es-AR', 'es', 'Argentina', '🇦🇷', 'Argentina'),
    ('es-cl', '/es-cl', 'es-CL', 'es', 'Chile', '🇨🇱', 'Chile'),
    ('es-co', '/es-co', 'es-CO', 'es', 'Colombia', '🇨🇴', 'Colombia'),
    ('es-mx', '/es-mx', 'es-MX', 'es', 'México', '🇲🇽', 'México'),
    ('es-pe', '/es-pe', 'es-PE', 'es', 'Perú', '🇵🇪', 'Perú'),
    ('pt', '/pt', 'pt', 'pt', 'Português', '🇧🇷', None),
    ('en', '/en', 'en', 'en', 'English', '🌐', None),
]
TITULO_SELECTOR = {'es': 'País', 'pt': 'País e idioma', 'en': 'Country and language'}

PRODUCTOS = [p.split('/')[0] for p in PAGINAS if '/' in p]
# Alias cortos que se pueden decir en voz alta (racimo.tech/producto/channelmanager).
ALIAS = {'channelmanager': 'channel-manager', 'motor': 'motor-de-reservas', 'sitioweb': 'sitio-web',
         'web': 'sitio-web', 'huesped': 'huesped-plus', 'guestapp': 'huesped-plus', 'ia': 'agentes-de-ia',
         'agentes': 'agentes-de-ia', 'ads': 'publicidad-digital', 'publicidad': 'publicidad-digital'}
# Las de vercel.json, ahora hacia /producto/.
REDIRECCIONES_VIEJAS = {'/google-ads': 'publicidad-digital', '/marketing-digital': 'sitio-web', '/guestapp': 'huesped-plus'}

# Los nombres dentro de las uvas (texto del <svg>, partido en dos renglones).
SVG_TEXTOS = {
    'pt': {'Sitio Web': 'Site', 'Publicidad': 'Publicidade'},
    'en': {'Motor de': 'Booking', 'reservas': 'engine', 'Sitio Web': 'Website', 'Publicidad': 'Digital',
           'digital': 'ads', 'Agentes': 'AI', 'de IA': 'agents'},
}

# Strings de JS anidados dentro de otro template (el extractor no los ve sueltos).
JS_ANIDADOS = {
    'pt': {'`Faltan ${malos.length} datos`': '`Faltam ${malos.length} dados`'},
    'en': {'`Faltan ${malos.length} datos`': '`${malos.length} fields are missing`'},
}

NO_SE_COPIA ={'.git', 'tools', 'dist', 'node_modules', 'vercel.json', '.DS_Store', '.vercel', '.github'}

CSS_SELECTOR = """<style id="pais-css">
.pais{position:relative;pointer-events:auto;margin-left:8px;font-size:14px}
.pais>summary{list-style:none;display:inline-flex;align-items:center;gap:6px;height:40px;padding:0 12px;border-radius:999px;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.04);color:var(--fg-2,#cfcfcf);cursor:pointer;white-space:nowrap}
.pais>summary::-webkit-details-marker{display:none}
.pais>summary:hover,.pais[open]>summary{color:var(--white,#fff)}
.pais ul{position:absolute;right:0;top:calc(100% + 8px);min-width:220px;margin:0;padding:6px;list-style:none;background:rgba(22,22,22,.97);border:1px solid rgba(255,255,255,.11);border-radius:14px;box-shadow:0 18px 40px rgba(0,0,0,.45);z-index:60}
.pais li a{display:flex;align-items:center;gap:10px;padding:9px 12px;border-radius:9px;color:var(--fg-2,#cfcfcf);text-decoration:none}
.pais li a:hover,.pais li a[aria-current]{background:rgba(255,255,255,.07);color:var(--white,#fff)}
.pais .pais-t{display:block;padding:6px 12px 4px;font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--fg-3,#8a8a8a)}
@media(max-width:960px){.pais .pais-n{display:none}}
</style>"""

JS_SELECTOR = """<script>(function(){var d=document.querySelector('details.pais');if(!d)return;document.addEventListener('click',function(e){if(d.open&&!d.contains(e.target))d.open=false});document.addEventListener('keydown',function(e){if(e.key==='Escape')d.open=false});d.querySelectorAll('a[data-loc]').forEach(function(a){a.addEventListener('click',function(){try{localStorage.setItem('racimo-pais',a.getAttribute('data-loc'))}catch(_){}})})})();</script>"""


def ruta_de(pagina: str) -> str:
    """'index.html' → '' ; 'pms/index.html' → 'producto/pms'."""
    return '' if pagina == 'index.html' else 'producto/' + pagina.split('/')[0]


def url(prefijo: str, ruta: str) -> str:
    return f'{prefijo}/{ruta}/' if ruta else f'{prefijo}/'


def reescribir_links(html: str, prefijo: str) -> str:
    prods = '|'.join(map(re.escape, PRODUCTOS))
    # Productos: /pms/ , /pms/#x , /pms → {prefijo}/producto/pms/
    html = re.sub(rf'(href=")/({prods})/?((?:#[^"]*)?)"', lambda m: f'{m.group(1)}{prefijo}/producto/{m.group(2)}/{m.group(3)}"', html)
    # Home: / y /#x
    html = re.sub(r'(href=")/((?:#[^"]*)?)"', lambda m: f'{m.group(1)}{prefijo}/{m.group(2)}"', html)
    # Archivos relativos → absolutos (la home los pedía relativos y en /es-ar/ se romperían).
    html = re.sub(r'((?:href|src|poster|data-src|data-poster)=")(assets|video)/', r'\1/\2/', html)
    html = re.sub(r'url\((["\']?)(assets|video)/', r'url(\1/\2/', html)
    return html


def valores_de_opciones(html: str) -> str:
    """Cada <option> lleva su valor en español, así el correo llega igual en cualquier idioma."""
    def r(m):
        attrs, texto = m.group(1), m.group(2)
        if 'value=' in attrs:
            return m.group(0)
        return f'<option{attrs} value="{texto.strip()}">{texto}</option>'
    return re.sub(r'<option([^>]*)>([^<]*)</option>', r, html)


def elegir_pais(html, pais):
    if not pais:
        return html
    def sel(m):
        bloque = m.group(0).replace(' disabled selected>', ' disabled>')
        return bloque.replace(f'value="{pais}">', f'value="{pais}" selected>', 1)
    return re.sub(r'<select id="f-pais".*?</select>', sel, html, flags=re.S)


def selector(loc_actual, ruta: str) -> str:
    codigo, _, _, idioma, nombre, bandera, _ = loc_actual
    items = []
    for c, pre, _, _, n, b, _ in LOCALES:
        cur = ' aria-current="true"' if c == codigo else ''
        items.append(f'<li><a href="{url(pre, ruta)}" hreflang="{c}" data-loc="{c}"{cur}><span aria-hidden="true">{b}</span>{n}</a></li>')
    t = TITULO_SELECTOR[idioma]
    return (f'<details class="pais"><summary aria-label="{t}: {nombre}"><span aria-hidden="true">{bandera}</span>'
            f'<span class="pais-n">{nombre}</span></summary><ul><li><span class="pais-t">{t}</span></li>{"".join(items)}</ul></details>')


def head_extra(ruta: str, loc) -> str:
    _, pre, lang, _, _, _, _ = loc
    out = [f'<link rel="canonical" href="{ORIGEN}{url(pre, ruta)}">', '<link rel="icon" type="image/png" href="/assets/favicon.png">']
    for c, p, l, _, _, _, _ in LOCALES:
        out.append(f'<link rel="alternate" hreflang="{l}" href="{ORIGEN}{url(p, ruta)}">')
    out.append(f'<link rel="alternate" hreflang="x-default" href="{ORIGEN}{url("", ruta)}">')
    return '\n'.join(out)


def armar(pagina: str, fuente: str, loc, cats: dict) -> str:
    codigo, pre, lang, idioma, _, _, pais = loc
    ruta = ruta_de(pagina)
    h = valores_de_opciones(fuente)
    h = reescribir_links(h, pre)
    h = elegir_pais(h, pais)
    if idioma != 'es':
        h = traducir_html(h, cats[idioma], SVG_TEXTOS[idioma])
        for j in JS_TRADUCIBLES:
            nombre = Path(j).name
            h = re.sub(rf'(src=")/assets/{re.escape(nombre)}', rf'\1/assets/i18n/{idioma}/{nombre}', h)
    h = re.sub(r'<html\b[^>]*>', lambda m: re.sub(r'\slang="[^"]*"', '', m.group(0))[:-1] + f' lang="{lang}">', h, count=1)
    h = re.sub(r'<link rel="canonical"[^>]*>\s*', '', h)
    h = h.replace('</head>', head_extra(ruta, loc) + '\n' + CSS_SELECTOR + '\n</head>', 1)
    # El selector va justo antes del botón de contacto del encabezado.
    h, n = re.subn(r'(<a class="btn m-cta")', selector(loc, ruta) + r'\1', h, count=1)
    if n == 0:
        raise SystemExit(f'{pagina}: no encontré el encabezado (a.btn.m-cta) para poner el selector')
    h = h.replace('</body>', JS_SELECTOR + '\n</body>', 1)
    return h


def main():
    cats = {i: json.loads((AQUI / f'{i}.json').read_text(encoding='utf-8')) for i in ('pt', 'en')}
    for i, cat in cats.items():
        vacios = sum(1 for v in cat.values() if not v)
        if vacios:
            print(f'AVISO {i}: {vacios} textos sin traducir (salen en español)')
        cats[i] = {k: v for k, v in cat.items() if v}

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    paginas_dirs = {p.split('/')[0] for p in PAGINAS if '/' in p}
    for item in RAIZ.iterdir():
        if item.name in NO_SE_COPIA or item.name in paginas_dirs or item.name == 'index.html' or item.suffix == '.md':
            continue
        if item.is_dir():
            shutil.copytree(item, DIST / item.name, ignore=shutil.ignore_patterns('.DS_Store', '*.jsx', '*.md'))
        else:
            shutil.copy2(item, DIST / item.name)

    for idioma in ('pt', 'en'):
        for j in JS_TRADUCIBLES:
            destino = DIST / 'assets/i18n' / idioma / Path(j).name
            destino.parent.mkdir(parents=True, exist_ok=True)
            js = traducir_js((RAIZ / j).read_text(encoding='utf-8'), cats[idioma])
            for es, tr in JS_ANIDADOS[idioma].items():
                js = js.replace(es, tr)
            destino.write_text(js, encoding='utf-8')

    urls = []
    for pagina in PAGINAS:
        fuente = (RAIZ / pagina).read_text(encoding='utf-8')
        for loc in LOCALES:
            ruta = ruta_de(pagina)
            destino = DIST / loc[1].lstrip('/') / ruta / 'index.html'
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(armar(pagina, fuente, loc, cats), encoding='utf-8')
            urls.append((ruta, loc))

    redir = ['/producto / 301', '/producto/ / 301']
    for p in PRODUCTOS:
        redir.append(f'/{p} /producto/{p}/ 301')
        redir.append(f'/{p}/* /producto/{p}/ 301')
    for corto, p in ALIAS.items():
        redir.append(f'/producto/{corto} /producto/{p}/ 301')
        redir.append(f'/producto/{corto}/ /producto/{p}/ 301')
    for viejo, p in REDIRECCIONES_VIEJAS.items():
        redir.append(f'{viejo} /producto/{p}/ 301')
        redir.append(f'{viejo}/* /producto/{p}/ 301')
    (DIST / '_redirects').write_text('\n'.join(redir) + '\n', encoding='utf-8')

    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for ruta, loc in urls:
        alts = ''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{ORIGEN}{url(p, ruta)}"/>' for _, p, l, *_ in LOCALES)
        sitemap.append(f'<url><loc>{ORIGEN}{url(loc[1], ruta)}</loc>{alts}</url>')
    sitemap.append('</urlset>')
    (DIST / 'sitemap.xml').write_text('\n'.join(sitemap) + '\n', encoding='utf-8')
    (DIST / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {ORIGEN}/sitemap.xml\n', encoding='utf-8')
    (DIST / '404.html').write_text(
        '<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="robots" content="noindex"><title>Página no encontrada · Racimo.tech</title></head>'
        '<body style="margin:0;min-height:100vh;display:grid;place-items:center;background:#111;color:#eee;font-family:system-ui,sans-serif;text-align:center">'
        '<div><h1 style="font-weight:500">Página no encontrada</h1><p><a style="color:#8f88ff" href="/">Ir al inicio de Racimo.tech</a></p></div></body></html>',
        encoding='utf-8')
    print(f'dist/: {len(urls)} páginas ({len(PAGINAS)} × {len(LOCALES)} países/idiomas), {len(redir)} redirecciones')


if __name__ == '__main__':
    main()
