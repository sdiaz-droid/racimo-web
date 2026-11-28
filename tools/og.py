import json, re, subprocess, os, html as H
# Imágenes para compartir (og:image) 1200x630 por producto e idioma: og/<es|pt|en>/<producto|inicio>.png.
# Nexus las toma por convención al publicar www.racimo.tech (ogImagenPorConvencion). Se suben con los estáticos.
import sys
RW = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); OUT = os.path.join(RW, "og")
CHROME = os.path.expanduser("~/Library/Caches/ms-playwright/chromium-1255/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
idx = open(f"{RW}/dist/index.html").read()
svg = re.search(r'<svg class="wordmark".*?</svg>', idx, re.S).group(0)
dic = {l: json.load(open(f"{RW}/tools/i18n/{l}.json")) for l in ["pt", "en"]}
t = lambda s, l: s if l == "es" else dic[l].get(s, s)
PRODS = {"channel-manager": ("Channel Manager", "Una tarifa, todos los canales"), "motor-de-reservas": ("Motor de reservas", "Reservas directas, sin comisiones"),
         "sitio-web": ("Sitio web", "El sitio del hotel, listo en minutos"), "pms": ("PMS", "Toda la operación en una grilla"), "rms": ("RMS", "La tarifa justa, cada día"),
         "crm": ("CRM", "Todos los canales, una bandeja"), "pos": ("POS", "Del pedido a la habitación"), "huesped-plus": ("Huésped+", "El hotel en el teléfono del huésped"),
         "agentes-de-ia": ("Agentes de IA", "Responde, cotiza y reserva solo"), "publicidad-digital": ("Publicidad digital", "Que lo encuentren y le reserven directo")}
PIE = {"es": "Tecnología hotelera en marca blanca para resellers", "pt": "Tecnologia hoteleira white label para revendedores", "en": "White-label hotel technology for resellers"}
HOME = {"es": ("Somos tu equipo complementario", "Diez uvas, una sola marca: la tuya."), "pt": ("Somos a sua equipe complementar", "Dez uvas, uma só marca: a sua."),
        "en": ("We're your complementary team", "Ten grapes, one brand: yours.")}
fonts = os.path.abspath(f"{RW}/assets/fonts")
def pagina(titulo, bajada, pie):
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:Outfit;font-weight:600;src:url(file://{fonts}/Outfit-SemiBold.ttf)}}
@font-face{{font-family:Inter;font-weight:400;src:url(file://{fonts}/Inter-Regular.ttf)}}
@font-face{{font-family:Inter;font-weight:500;src:url(file://{fonts}/Inter-Medium.ttf)}}
html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
body{{background:#f5efe6;color:#1c1a17;font-family:Inter;position:relative}}
.w{{position:absolute;left:80px;top:72px;height:62px;width:auto}}
.f{{position:absolute;right:96px;top:170px;width:290px;height:auto}}
.t{{position:absolute;left:80px;top:196px;width:740px}}
h1{{margin:0;font:600 {92 if len(titulo) < 16 else 76}px/1.04 Outfit;letter-spacing:-.02em}}
.b{{margin:26px 0 0;font:500 36px/1.25 Inter;color:#1f4a3a}}
.p{{position:absolute;left:80px;bottom:64px;margin:0;font:400 24px/1.3 Inter;color:#77706a}}
</style></head><body>{svg.replace('class="wordmark"', 'class="w"')}
<svg class="f" viewBox="85 106 75 86"><path fill="#00f068" d="{re.findall(r'<path fill="#00f068" d="(M 140.84 110.84.*?Z M 140.84 110.84)', svg, re.S)[0]}"/><path fill="#6c63ff" d="{re.findall(r'<path fill="#6c63ff" d="(M 158.29 190.61.*?Z M 158.29 190.61)', svg, re.S)[0]}"/></svg>
<div class="t"><h1>{H.escape(titulo)}</h1><p class="b">{H.escape(bajada)}</p></div><p class="p">{H.escape(pie)}</p></body></html>"""
def render(nombre, contenido):
    f = os.path.abspath(f"{OUT}/_tmp.html"); open(f, "w").write(contenido)
    png = os.path.abspath(f"{OUT}/{nombre}.png"); os.makedirs(os.path.dirname(png), exist_ok=True)
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", f"--screenshot={png}", "--window-size=1200,630",
                    f"file://{f}"], capture_output=True); assert os.path.getsize(png) > 10000, png
for l in ["es", "pt", "en"]:
    render(f"{l}/inicio", pagina(*HOME[l], PIE[l]))
    for slug, (n, b) in PRODS.items():
        render(f"{l}/{slug}", pagina(t(n, l), t(b, l), PIE[l]))
os.remove(f"{OUT}/_tmp.html")
print(sum(len(fs) for _, _, fs in os.walk(OUT)), "imágenes")
