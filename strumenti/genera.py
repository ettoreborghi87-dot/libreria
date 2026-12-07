#!/usr/bin/env python3
"""Genera index.html da libri.json.

Uso:  python3 strumenti/genera.py
Le immagini di ogni libro stanno in img/<id>-fronte.webp, -retro.webp, -dorso.webp,
-fronte-piccola.webp (vedi strumenti/copertine.py).
"""
import json, html, os, datetime

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dati = json.load(open(os.path.join(RADICE, 'libri.json'), encoding='utf-8'))
sito, libri = dati['sito'], dati['libri']
e = lambda s: html.escape(str(s), quote=True)

MESI = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio',
        'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre']
ag = datetime.date.fromisoformat(sito['aggiornato'])
data_agg = f"{ag.day} {MESI[ag.month-1]} {ag.year}"

STATI = {
    'disponibile': 'Disponibile su Amazon',
    'in-arrivo': 'In arrivo su Amazon',
    'prossimamente': 'Prossimamente',
}

def amazon(asin):
    return f'https://www.amazon.it/dp/{asin}'

def prezzo_min(l):
    p = [float(f['prezzo'].replace(',', '.')) for f in l['formati'] if f['prezzo']]
    return (f"da {min(p):.2f} €".replace('.', ',')) if p else ''

def titolo_breve(l):
    """Titolo + volume per distinguere i libri con lo stesso titolo."""
    s = l['sottotitolo']
    if '·' in s:
        return l['titolo'], s.split('·', 1)[1].strip()
    return l['titolo'], s

# ---------- scaffale ----------
ALT_SCAFFALE = 8.5  # pollici: altezza del libro
dorsi = []
for l in libri:
    t, sub = titolo_breve(l)
    rapporto = l['dorso_pollici'] / ALT_SCAFFALE
    dorsi.append(
        f'<a class="dorso" href="#{e(l["id"])}" data-libro="{e(l["id"])}" '
        f'style="--r:{rapporto:.4f}" aria-label="{e(t)}, {e(sub)}">'
        f'<img src="img/{e(l["id"])}-dorso.webp" alt="" width="{round(1500*rapporto)}" height="1500" '
        f'loading="eager" decoding="async"></a>')
disp = next((l for l in libri if l['stato'] == 'disponibile'), libri[0])
in_vetrina = (f'<a class="in-vetrina" href="#{e(disp["id"])}" data-libro="{e(disp["id"])}" '
              f'aria-label="{e(disp["titolo"])}">'
              f'<img src="img/{e(disp["id"])}-fronte-piccola.webp" alt="" width="540" height="835"></a>')

# ---------- griglia ----------
carte = []
for l in libri:
    t, sub = titolo_breve(l)
    pm = prezzo_min(l)
    carte.append(f'''
      <li class="carta stato-{e(l["stato"])}">
        <a href="#{e(l["id"])}" data-libro="{e(l["id"])}">
          <span class="carta-cop"><img src="img/{e(l["id"])}-fronte-piccola.webp" alt="Copertina di {e(t)}, {e(sub)}" width="540" height="835" loading="lazy" decoding="async"></span>
          <span class="carta-autore">{e(l["autore"])}</span>
          <span class="carta-titolo">{e(t)}</span>
          <span class="carta-sub">{e(sub)}</span>
          <span class="carta-stato">{e(STATI[l["stato"]])}</span>
          {f'<span class="carta-prezzo">{e(pm)}</span>' if pm and l["stato"] != "prossimamente" else ""}
        </a>
      </li>''')

# ---------- schede ----------
schede = []
for l in libri:
    t, sub = titolo_breve(l)
    righe = []
    for f in l['formati']:
        prezzo = f'{e(f["prezzo"])} €' if f['prezzo'] else ''
        if l['stato'] == 'disponibile' and f['asin']:
            azione = (f'<a class="compra" href="{amazon(f["asin"])}" target="_blank" rel="noopener">'
                      f'Acquista su Amazon</a>')
        elif l['stato'] == 'in-arrivo':
            azione = '<span class="attesa">In arrivo</span>'
        else:
            azione = '<span class="attesa">Prossimamente</span>'
        righe.append(f'<li><span class="f-tipo">{e(f["tipo"])}</span>'
                     f'<span class="f-prezzo">{prezzo}</span>{azione}</li>')
    desc = ''.join(f'<p>{e(p)}</p>' for p in l['descrizione'])
    det = ''.join(f'<li>{e(x)}</li>' for x in l['dettagli'])
    schede.append(f'''
    <article class="scheda" id="scheda-{e(l["id"])}" data-libro="{e(l["id"])}" data-dorso="{l["dorso_pollici"]}" style="--colore:{e(l["colore"])}" hidden>
      <div class="palco">
        <div class="libro3d" style="--d:{l["dorso_pollici"]/5.5:.4f}">
          <div class="faccia fronte"><img src="img/{e(l["id"])}-fronte.webp" alt="Copertina di {e(t)}" loading="lazy"></div>
          <div class="faccia retro"><img src="img/{e(l["id"])}-retro.webp" alt="Retro di copertina di {e(t)}" loading="lazy"></div>
          <div class="faccia costa"><img src="img/{e(l["id"])}-dorso.webp" alt="" loading="lazy"></div>
          <div class="faccia taglio destra"></div>
          <div class="faccia taglio sopra"></div>
          <div class="faccia taglio sotto"></div>
        </div>
        <button type="button" class="gira">Mostra il retro</button>
      </div>
      <div class="testo">
        <p class="s-autore">{e(l["autore"])} <span>({e(l["anni_autore"])})</span></p>
        <h2 class="s-titolo">{e(t)}</h2>
        <p class="s-sub">{e(sub)}</p>
        <blockquote class="s-frase">{e(l["frase"])}</blockquote>
        <div class="s-desc">{desc}</div>
        <h3 class="s-h">Formati</h3>
        <ul class="formati">{"".join(righe)}</ul>
        <ul class="dettagli">{det}<li>Titolo originale: <i>{e(l["originale"])}</i></li></ul>
      </div>
    </article>''')

# ---------- dati strutturati ----------
ld = []
for l in libri:
    t, sub = titolo_breve(l)
    voce = {"@type": "Book", "name": f"{t}. {l['sottotitolo']}", "inLanguage": "it",
            "author": {"@type": "Person", "name": l['autore']},
            "translator": {"@type": "Person", "name": "Ettore Borghi"},
            "numberOfPages": l['pagine'], "image": f"img/{l['id']}-fronte.webp",
            "description": " ".join(l['descrizione'])}
    off = [{"@type": "Offer", "price": f['prezzo'].replace(',', '.'), "priceCurrency": "EUR",
            "url": amazon(f['asin']), "name": f['tipo']}
           for f in l['formati'] if f['asin'] and f['prezzo'] and l['stato'] == 'disponibile']
    if off:
        voce["offers"] = off
    ld.append(voce)
ld_json = json.dumps({"@context": "https://schema.org", "@graph": ld}, ensure_ascii=False)

base = sito.get('indirizzo', '').rstrip('/')
og_img = f'{base}/img/anteprima-social.jpg' if base else 'img/anteprima-social.jpg'

pagina = f'''<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(sito["titolo"])} · {e(sito["sottotitolo"])}</title>
<meta name="description" content="Spurgeon, Winslow e altri pastori del passato in una traduzione italiana integrale e moderna: devozionali per ogni giorno dell'anno, in brossura, copertina rigida e Kindle su Amazon.">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(sito["titolo"])}">
<meta property="og:description" content="{e(sito["sottotitolo"])}: devozionali per ogni giorno dell'anno, su Amazon.">
<meta property="og:image" content="{e(og_img)}">
<meta property="og:locale" content="it_IT">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#22302f">
<link rel="icon" href="img/icona.svg" type="image/svg+xml">
<link rel="preload" href="fonts/im-fell-english-latin-400-italic.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="style.css">
<script type="application/ld+json">{ld_json}</script>
</head>
<body>
<a class="salta" href="#libri">Vai ai libri</a>

<header class="testata">
  <section class="intro">
    <p class="firma">Ettore Borghi</p>
    <h1>La libreria</h1>
    <p class="motto">Classici cristiani tradotti in italiano: pastori di ieri, una pagina per ogni giorno dell'anno.</p>
  </section>

  <section class="scaffale" aria-label="Scaffale dei libri">
    <div class="ripiano">
      <div class="fila">{"".join(dorsi)}{in_vetrina}</div>
      <div class="asse" aria-hidden="true"></div>
    </div>
    <p class="suggerimento">Tocca un libro per aprirlo</p>
  </section>
</header>

<main>
  <section class="catalogo" id="libri" aria-labelledby="titolo-libri">
    <h2 id="titolo-libri">Tutti i libri</h2>
    <ul class="griglia">{"".join(carte)}
    </ul>
  </section>

  <section class="chi" aria-labelledby="titolo-chi">
    <h2 id="titolo-chi">Chi traduce</h2>
    <p>Mi chiamo Ettore Borghi. Traduco in italiano classici cristiani di dominio pubblico, da Spurgeon ai puritani, perché tornino a essere letti ogni giorno.</p>
    <p>Le traduzioni sono integrali, senza tagli né aggiunte, in un italiano di oggi che resta fedele all'originale. I versetti sono tratti dalla Riveduta di Giovanni Luzzi.</p>
  </section>
</main>

<footer class="piede">
  <p>I libri si acquistano su Amazon.it. Prezzi aggiornati al {data_agg}: Amazon può cambiarli o applicare sconti.</p>
  <p>© {ag.year} Ettore Borghi</p>
</footer>

<dialog class="finestra" aria-label="Scheda del libro">
  <button type="button" class="chiudi" aria-label="Chiudi la scheda">Chiudi</button>
  <div class="contenuto"></div>
</dialog>

<div class="schede" hidden>{"".join(schede)}
</div>

<script src="app.js" defer></script>
</body>
</html>
'''
open(os.path.join(RADICE, 'public', 'index.html'), 'w', encoding='utf-8').write(pagina)
print('index.html generato:', len(libri), 'libri')
