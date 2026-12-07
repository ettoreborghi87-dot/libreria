#!/usr/bin/env python3
"""Crea le immagini di un libro per il sito dal PDF della copertina KDP (brossura).

Uso:  python3 strumenti/copertine.py <id> <copertina_brossura.pdf> <dorso_in_pollici>
Esempio: python3 strumenti/copertine.py vol2 "Pensieri del mattino Vol2 - brossura KDP.pdf" 0.9725

Formato 5,5 x 8,5 pollici con 0,125" di smarginatura. Rende il PDF a 300 dpi e crea in public/img/:
  <id>-fronte-600.webp, -1000.webp, -1650.webp   copertina
  <id>-retro-1000.webp, -1650.webp              quarta di copertina
  <id>-social.jpg                               anteprima 1200x630 per Facebook/WhatsApp
"""
import os, subprocess, sys, tempfile
from PIL import Image, ImageFilter

DPI, SMARG, LARG, ALT = 300, 0.125, 5.5, 8.5
ident, pdf, dorso = sys.argv[1], sys.argv[2], float(sys.argv[3])
radice = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(radice, 'public', 'img')
with tempfile.TemporaryDirectory() as t:
    subprocess.run(['pdftoppm', '-r', str(DPI), '-png', '-singlefile', pdf, os.path.join(t, 'c')], check=True)
    im = Image.open(os.path.join(t, 'c.png')).convert('RGB')
px = lambda v: round(v * DPI)
box = lambda x0, x1: (px(x0), px(SMARG), px(x1), px(SMARG + ALT))
retro = im.crop(box(SMARG, SMARG + LARG))
fronte = im.crop(box(SMARG + LARG + dorso, SMARG + 2 * LARG + dorso))

def salva(img, nome, larg):
    h = round(img.height * larg / img.width)
    img.resize((larg, h), Image.LANCZOS).save(f'{out}/{ident}-{nome}-{larg}.webp', quality=90, method=6)

for l in (600, 1000, 1650):
    salva(fronte, 'fronte', l)
for l in (1000, 1650):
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
