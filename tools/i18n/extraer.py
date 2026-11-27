"""Arma el catálogo de textos en español y marca qué falta traducir en cada idioma.

Uso:  python3 tools/i18n/extraer.py

Escribe tools/i18n/es.json ({texto: página donde aparece primero}) y, para cada idioma
de IDIOMAS, agrega a tools/i18n/<idioma>.json los textos nuevos con valor "" (sin
borrar lo ya traducido). Un valor vacío se publica en español: correr esto después de
cambiar textos y completar lo que quede vacío.
"""
import json
from pathlib import Path

from textos import JS_TRADUCIBLES, PAGINAS, textos_html, textos_js

RAIZ = Path(__file__).resolve().parents[2]
AQUI = Path(__file__).resolve().parent
IDIOMAS = ['pt', 'en']


def main():
    cat = {}
    for p in PAGINAS:
        for t in textos_html((RAIZ / p).read_text(encoding='utf-8')):
            cat.setdefault(t, p)
    for j in JS_TRADUCIBLES:
        for t in textos_js((RAIZ / j).read_text(encoding='utf-8')):
            cat.setdefault(t, j)
    (AQUI / 'es.json').write_text(json.dumps(cat, ensure_ascii=False, indent=1), encoding='utf-8')
    for idioma in IDIOMAS:
        f = AQUI / f'{idioma}.json'
        viejo = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
        nuevo = {t: viejo.get(t, '') for t in cat}
        f.write_text(json.dumps(nuevo, ensure_ascii=False, indent=1), encoding='utf-8')
        faltan = sum(1 for v in nuevo.values() if not v)
        print(f'{idioma}: {len(nuevo)} textos, {faltan} sin traducir')


if __name__ == '__main__':
    main()
