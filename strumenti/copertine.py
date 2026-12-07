#!/usr/bin/env python3
"""Ritaglia la copertina KDP intera (PDF della brossura) in fronte, dorso e retro per il sito.

Uso:  python3 strumenti/copertine.py <id> <copertina_brossura.pdf> <dorso_in_pollici>
Esempio: python3 strumenti/copertine.py vol2 "Pensieri del mattino Vol2 - brossura KDP.pdf" 0.9725

Presuppone il formato 5,5 x 8,5 pollici con 0,125" di smarginatura (brossura KDP).
Crea in public/img/: <id>-fronte.webp, <id>-retro.webp, <id>-dorso.webp, <id>-fronte-piccola.webp
"""
import os, subprocess, sys, tempfile
from PIL import Image

DPI, SMARG, LARG, ALT = 220, 0.125, 5.5, 8.5
ident, pdf, dorso = sys.argv[1], sys.argv[2], float(sys.argv[3])
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'public', 'img')
with tempfile.TemporaryDirectory() as t:
    subprocess.run(['pdftoppm', '-r', str(DPI), '-jpeg', '-jpegopt', 'quality=95', '-singlefile', pdf,
                    os.path.join(t, 'c')], check=True)
    im = Image.open(os.path.join(t, 'c.jpg')).convert('RGB')
px = lambda v: round(v * DPI)
box = lambda x0, x1: (px(x0), px(SMARG), px(x1), px(SMARG + ALT))
parti = {
    'retro': im.crop(box(SMARG, SMARG + LARG)),
    'dorso': im.crop(box(SMARG + LARG, SMARG + LARG + dorso)),
    'fronte': im.crop(box(SMARG + LARG + dorso, SMARG + 2 * LARG + dorso)),
}
for nome, img in parti.items():
    w = round(img.width * 1500 / img.height)
    img.resize((w, 1500), Image.LANCZOS).save(f'{out}/{ident}-{nome}.webp', quality=86, method=6)
f = parti['fronte']
f.resize((540, round(540 * f.height / f.width)), Image.LANCZOS).save(f'{out}/{ident}-fronte-piccola.webp', quality=84, method=6)
print('Fatto:', ident)
