#!/usr/bin/env python3
"""Crea le immagini di un libro per il sito dal PDF della copertina KDP (brossura).

Uso:  python3 strumenti/copertine.py <id> <copertina_brossura.pdf> <dorso_in_pollici>
Esempio: python3 strumenti/copertine.py vol2 "Pensieri del mattino Vol2 - brossura KDP.pdf" 0.9725

Formato 5,5 x 8,5 pollici con 0,125" di smarginatura. Rende il PDF a 300 dpi e crea in public/img/:
  <id>-fronte-160.webp, -600.webp, -1000.webp, -1650.webp   copertina
  <id>-retro-160.webp, -1000.webp, -1650.webp   quarta di copertina (160: miniature)
  <id>-social.jpg                               anteprima 1200x630 per Facebook/WhatsApp
"""
import os, shutil, subprocess, sys, tempfile
from PIL import Image, ImageFilter

DPI, SMARG, LARG, ALT = 300, 0.125, 5.5, 8.5
ident, pdf, dorso = sys.argv[1], sys.argv[2], float(sys.argv[3])
radice = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(radice, 'public', 'img')
with tempfile.TemporaryDirectory() as t:
    if shutil.which('pdftoppm'):
        subprocess.run(['pdftoppm', '-r', str(DPI), '-png', '-singlefile', pdf, os.path.join(t, 'c')], check=True)
        im = Image.open(os.path.join(t, 'c.png')).convert('RGB')
    else:
        # Senza poppler: le copertine di Ettore sono una sola immagine a tutta pagina, si prende quella.
        from pypdf import PdfReader
        pag = PdfReader(pdf).pages[0]
        attesa = (round(float(pag.mediabox.width) / 72 * DPI), round(float(pag.mediabox.height) / 72 * DPI))
        if len(pag.images) != 1 or (pag.extract_text() or '').strip():
            sys.exit('Il PDF non è una sola immagine: serve poppler (pdftoppm).')
        im = pag.images[0].image.convert('RGB')
        if abs(im.width - attesa[0]) > 2 or abs(im.height - attesa[1]) > 2:
            sys.exit(f'Immagine {im.size}, attesa {attesa} a {DPI} dpi: serve poppler.')
px = lambda v: round(v * DPI)
box = lambda x0, x1: (px(x0), px(SMARG), px(x1), px(SMARG + ALT))
retro = im.crop(box(SMARG, SMARG + LARG))
# Il colore del dorso può sconfinare di qualche millimetro sul retro (sul libro stampato gira sulla piega):
# sul sito si vedrebbe come una riga scura sul bordo destro, quindi si tagliano le colonne più scure della carta.
import statistics
g = retro.convert('L')
fascia = (round(g.height * .15), round(g.height * .45))
media = lambda x: sum(g.getpixel((x, y)) for y in range(fascia[0], fascia[1], 7)) / len(range(fascia[0], fascia[1], 7))
carta = statistics.median(media(x) for x in range(g.width - 160, g.width - 60, 4))
taglio = 0
while taglio < px(0.2) and media(g.width - 1 - taglio) < carta - 25:
    taglio += 1
if taglio:
    taglio += 3
    retro = retro.crop((0, 0, retro.width - taglio, retro.height))
print('retro: tolti', taglio, 'px a destra')
fronte = im.crop(box(SMARG + LARG + dorso, SMARG + 2 * LARG + dorso))

def salva(img, nome, larg):
    h = round(img.height * larg / img.width)
    img.resize((larg, h), Image.LANCZOS).save(f'{out}/{ident}-{nome}-{larg}.webp', quality=90, method=6)

for l in (160, 600, 1000, 1650):
    salva(fronte, 'fronte', l)
for l in (160, 1000, 1650):
    salva(retro, 'retro', l)

# anteprima social: copertina su sfondo sfocato della copertina stessa
W, H = 1200, 630
sf = fronte.resize((W, round(fronte.height * W / fronte.width)), Image.LANCZOS)
sf = sf.crop((0, (sf.height - H) // 2, W, (sf.height - H) // 2 + H)).filter(ImageFilter.GaussianBlur(28))
sf = Image.blend(sf, Image.new('RGB', (W, H), (20, 20, 20)), 0.45)
c = fronte.resize((round(fronte.width * 560 / fronte.height), 560), Image.LANCZOS)
sf.paste(c, ((W - c.width) // 2, 35))
sf.save(f'{out}/{ident}-social.jpg', quality=88)
print('Fatto:', ident)
