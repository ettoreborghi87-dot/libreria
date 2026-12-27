#!/usr/bin/env python3
"""Genera il sito da libri.json: public/index.html e una pagina per libro in public/libri/<id>.html.

Uso:  python3 strumenti/genera.py
Immagini di ogni libro in public/img/ (le crea strumenti/copertine.py).
"""
import json, html, os, datetime, re

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(RADICE, 'public')
dati = json.load(open(os.path.join(RADICE, 'libri.json'), encoding='utf-8'))
sito, libri = dati['sito'], dati['libri']
GRUPPI = {g['id']: g for g in dati.get('gruppi', [])}
AUTORI = {a['id']: a for a in json.load(open(os.path.join(RADICE, 'autori.json'), encoding='utf-8'))['autori']}
e = lambda s: html.escape(str(s), quote=True)

MESI = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio',
        'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre']
ag = datetime.date.fromisoformat(sito['aggiornato'])
DATA_AGG = f"{ag.day} {MESI[ag.month - 1]} {ag.year}"
BASE = sito.get('indirizzo', '').rstrip('/')

STATI = {'disponibile': 'Disponibile', 'in-arrivo': 'In arrivo su Amazon', 'prossimamente': 'Prossimamente'}


def lega(testo):
    """Testo HTML-escaped con le ultime due parole unite da spazio non divisibile:
    evita che l'ultima parola resti da sola a capo (anche sui telefoni vecchi)."""
    t = e(testo)
    p = t.rsplit(' ', 1)
    return p[0] + '&nbsp;' + p[1] if len(p) == 2 and len(p[1]) < 14 else t


def amazon(asin):
    return f'https://www.amazon.it/dp/{asin}'


def prezzo_min(l):
    fs = [f for f in l['formati'] if f['prezzo']]
    if l['stato'] == 'disponibile' and any(f['asin'] for f in fs):   # solo i formati già in vendita
        fs = [f for f in fs if f['asin']]
    p = [float(f['prezzo'].replace(',', '.')) for f in fs]
    return f"da {min(p):.2f} €".replace('.', ',') if p else ''


def parti_titolo(l):
    """(titolo, riga sotto il titolo): il volume va nella seconda riga."""
    s = l['sottotitolo']
    return (l['titolo'], s.split('·', 1)[1].strip()) if '·' in s else (l['titolo'], s)


def unito(testo):
    """Testo HTML-escaped in cui i periodi (gennaio-giugno) non si spezzano a capo dopo il trattino."""
    return re.sub(r'(\w+-\w+)', r'<span class="unito">\1</span>', e(testo))


def libri_di(gruppo_id):
    return [l for l in libri if l.get('serie') == gruppo_id]


def copertina(l, pre, sizes, cls='', eager=False):
    t, sub = parti_titolo(l)
    i = l['id']
    return (f'<img class="{cls}" src="{pre}img/{i}-fronte-1000.webp" '
            f'srcset="{pre}img/{i}-fronte-600.webp 600w, {pre}img/{i}-fronte-1000.webp 1000w, {pre}img/{i}-fronte-1650.webp 1650w" '
            f'sizes="{sizes}" width="1650" height="2550" alt="{e(f"Copertina di {t}, {sub}")}" '
            f'{"fetchpriority=high" if eager else "loading=lazy"} decoding="async">')


def testa(titolo, descrizione, pre, og_img, canonico):
    og = f'{BASE}/{og_img}' if BASE else og_img
    # online gli indirizzi sono senza .html (Cloudflare rimanda /libri/vol1.html a /libri/vol1)
    ind = f"{BASE}/{re.sub(r'(index)?[.]html$', '', canonico)}"
    can = f'<link rel="canonical" href="{ind}">\n<meta property="og:url" content="{ind}">\n' if BASE else ''
    qui = lambda sez: ' aria-current="page"' if canonico == sez else ''
    return f'''<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titolo)}</title>
<meta name="description" content="{e(descrizione)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(titolo)}">
<meta property="og:description" content="{e(descrizione)}">
<meta property="og:image" content="{e(og)}">
<meta property="og:locale" content="it_IT">
<meta name="theme-color" content="#13261f">
<meta name="twitter:card" content="summary_large_image">
{can}<link rel="icon" href="{pre}img/icona.svg" type="image/svg+xml">
<link rel="preload" href="{pre}fonts/inter-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{pre}fonts/source-serif-4-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{pre}style.css">
</head>
<body>
<a class="salta" href="#contenuto">Vai al contenuto</a>
<header class="barra">
  <div class="largo barra-in">
    <a class="marchio" href="{pre}index.html">Forti in Cristo <span>Libri</span></a>
    <nav aria-label="Menu principale">
      <a href="{pre}index.html#libri">I libri</a>
      <a href="{pre}autori/index.html"{qui('autori/index.html')}>Autori</a>
      <a href="{pre}index.html#chi-sono">Chi sono</a>
    </nav>
  </div>
</header>
'''


def link_social():
    v = []
    if sito.get('facebook'):
        v.append(f'<a href="{e(sito["facebook"])}" target="_blank" rel="noopener">Facebook</a>')
    if sito.get('tiktok'):
        v.append(f'<a href="{e(sito["tiktok"])}" target="_blank" rel="noopener">TikTok</a>')
    return v


def piede(pre):
    soc = link_social()
    contatti = []
    if soc:
        contatti.append('Forti in Cristo su ' + ' e '.join(soc))
    if sito.get('email'):
        contatti.append(f'Scrivimi: <a href="mailto:{e(sito["email"])}">{e(sito["email"])}</a>')
    riga = f'<p class="contatti">{". ".join(contatti)}</p>' if contatti else ''
    an = (f"<script defer src='https://static.cloudflareinsights.com/beacon.min.js' "
          f"data-cf-beacon='{{\"token\": \"{e(sito['analytics_token'])}\"}}'></script>") if sito.get('analytics_token') else ''
    return f'''
<footer class="piede">
  <div class="largo">
    {riga}
    <p>I libri si acquistano su Amazon.it. Prezzi aggiornati al {DATA_AGG}: Amazon può modificarli o applicare sconti.</p>
    <p class="firma-piede">© {ag.year} Forti in Cristo · Ettore Borghi</p>
  </div>
</footer>
<script src="{pre}sito.js" defer></script>
{an}
</body>
</html>
'''


SIZES_CARTA = '(min-width: 64rem) 14.5rem, (min-width: 40rem) 28vw, 44vw'


def piede_carta(l):
    pm = prezzo_min(l) if l['stato'] != 'prossimamente' else ''
    prezzo = f'<span class="carta-prezzo">{e(pm)}</span>' if pm else ''
    return f'<span class="carta-piede"><span class="etichetta et-{e(l["stato"])}">{e(STATI[l["stato"]])}</span>{prezzo}</span>'


def carta(l, pre):
    """Carta con autore e titolo per esteso (pagine degli autori, «Altri libri»)."""
    t, sub = parti_titolo(l)
    return f'''
      <li class="carta">
        <a href="{pre}libri/{e(l["id"])}.html">
          <span class="carta-cop">{copertina(l, pre, SIZES_CARTA)}</span>
          <span class="carta-testo">
            <span class="carta-autore">{e(l["autore"])}</span>
            <span class="carta-titolo">{e(t)}</span>
            <span class="carta-sub">{unito(sub)}</span>
            {piede_carta(l)}
          </span>
        </a>
      </li>'''


def carta_volume(l):
    """Carta dentro un gruppo di volumi: il titolo è già sopra, qui conta quale volume è."""
    _, sub = parti_titolo(l)
    nome, _, periodo = sub.partition(': ')
    return f'''
          <li class="carta">
            <a href="libri/{e(l["id"])}.html">
              <span class="carta-cop">{copertina(l, '', "(min-width: 64rem) 14.5rem, (min-width: 40rem) 28vw, 7rem")}</span>
              <span class="carta-testo">
                <span class="carta-titolo">{e(nome)}</span>
                <span class="carta-sub">{unito(periodo[:1].upper() + periodo[1:])}</span>
                {piede_carta(l)}
              </span>
            </a>
          </li>'''


def carta_sola(l, volumi):
    """L'unico libro di un gruppo: copertina a sinistra e descrizione accanto, così non resta un vuoto."""
    t, sub = parti_titolo(l)
    return f'''
          <li class="carta sola">
            <a href="libri/{e(l["id"])}.html">
              <span class="carta-cop">{copertina(l, '', "(min-width: 64rem) 14.5rem, (min-width: 40rem) 28vw, 7rem")}</span>
              <span class="carta-testo">
                <span class="carta-titolo">{unito(sub) if volumi else e(t)}</span>
                {'' if volumi else f'<span class="carta-sub">{unito(sub)}</span>'}
                <span class="carta-desc">{lega(l["descrizione"][0])}</span>
                {piede_carta(l)}
              </span>
            </a>
          </li>'''


def gruppo(gr, suoi):
    volumi = gr.get('volumi')
    if len(suoi) == 1:
        carte = carta_sola(suoi[0], volumi)
    else:
        carte = ''.join(carta_volume(l) if volumi else carta(l, '') for l in suoi)
    au = AUTORI.get(gr.get('autore_id'))
    # se il gruppo porta già il nome dell'autore, il link è alla biografia
    firma = ''
    if au:
        testo = f'di {e(au["nome_breve"])}' if volumi else 'Leggi la biografia'
        firma = f'<p class="gruppo-autore"><a href="autori/{e(au["id"])}.html">{testo}</a></p>'
    testo = f'<p>{lega(gr["testo"])}</p>' if gr.get('testo') else ''
    return f'''
      <section class="gruppo" id="{e(gr["id"])}" aria-labelledby="t-{e(gr["id"])}">
        <div class="gruppo-testa">
          <h3 id="t-{e(gr["id"])}">{e(gr["titolo"])}</h3>
          {firma if volumi else testo}
          {testo if volumi else firma}
        </div>
        <ul class="griglia volumi">{carte}
        </ul>
      </section>'''


# ================= home =================
soc = link_social()
segui = (f'<p class="segui">Per sapere quando esce un nuovo libro, segui Forti in Cristo su {" e ".join(soc)}.</p>' if soc else '')
blocchi = [(gr, libri_di(k)) for k, gr in GRUPPI.items()]
# un libro senza gruppo (o con un gruppo che non esiste) non sparisce: finisce in fondo
sciolti = [l for l in libri if l.get('serie') not in GRUPPI]
if sciolti:
    blocchi.append(({'id': 'altri-libri', 'titolo': 'Altri libri'}, sciolti))
elenco = ''.join(gruppo(gr, suoi) for gr, suoi in blocchi if suoi)
# in evidenza: il libro con "in_evidenza": true in libri.json; se non c'è, l'ultimo uscito
# (a parità di data, quello più in basso nell'elenco)
disponibili = [(l.get('uscita', ''), n, l) for n, l in enumerate(libri) if l['stato'] == 'disponibile']
novita = max(disponibili)[2] if disponibili else libri[0]
novita = next((l for l in libri if l.get('in_evidenza')), novita)
nota_novita = 'In arrivo su Amazon' if novita['stato'] == 'in-arrivo' else prezzo_min(novita)
nt, _ = parti_titolo(novita)
home = testa(f"{sito['titolo']}: {sito['sottotitolo'].lower()}",
             "Devozionali, classici della fede e libri per meditare la Bibbia, scritti o tradotti da Ettore Borghi. In brossura, copertina rigida e Kindle su Amazon.",
             '', f'img/{novita["id"]}-social.jpg', '')
home += f'''
<main id="contenuto">
  <section class="apertura">
    <div class="largo apertura-in">
      <div class="apertura-testo">
        <h1>Libri per la vita cristiana</h1>
        <p class="lead">Devozionali, classici della fede e libri per meditare la Bibbia, scritti o tradotti da Ettore Borghi. In brossura, copertina rigida e Kindle su Amazon.</p>
        <p><a class="bottone" href="#libri">Vedi i libri</a></p>
      </div>
      <a class="apertura-libro" href="libri/{e(novita["id"])}.html">
        {copertina(novita, '', "(min-width: 33rem) 19rem, 58vw", 'ombra', eager=True)}
        <span class="didascalia"><strong>{e(nt)}</strong><br>{e(novita["autore"])}, {e(nota_novita[0].lower() + nota_novita[1:])}</span>
      </a>
    </div>
  </section>

  <section class="sezione" id="libri" aria-labelledby="t-libri">
    <div class="largo">
      <h2 id="t-libri">I libri</h2>
{elenco}
    </div>
  </section>

  <section class="sezione chi" id="chi-sono" aria-labelledby="t-chi">
    <div class="largo chi-in">
      <h2 id="t-chi">Chi sono</h2>
      <div>
      <p>Mi chiamo Ettore Borghi e sono un cristiano evangelico. Con Forti in Cristo condivido contenuti biblici, e qui pubblico libri che aiutano a leggere la Bibbia e a camminare con Dio ogni giorno.</p>
      <p>Alcuni sono classici della fede che traduco in italiano, come le opere di Spurgeon e di Winslow: traduzioni integrali, in un italiano di oggi, con i versetti della Riveduta di Giovanni Luzzi. Altri sono lavori miei, come i commentari biblici a cui sto lavorando.</p>
      {segui}
      </div>
    </div>
  </section>
</main>
'''
home += piede('')
open(os.path.join(PUB, 'index.html'), 'w', encoding='utf-8').write(home)

# ================= pagine dei libri =================
def meta(l):
    """'primo', 'secondo' o 'completa', dal sottotitolo in libri.json."""
    sub = parti_titolo(l)[1].lower()
    return 'completa' if 'completa' in sub else 'secondo' if 'secondo' in sub else 'primo'


def riquadro_volumi(l):
    """«Quale edizione scegliere?»: il testo dipende da quali volumi ci sono in libri.json."""
    gr = GRUPPI.get(l.get('serie'), {})
    if not gr.get('volumi'):
        return ''
    fratelli = libri_di(l['serie'])
    parti = {meta(x) for x in fratelli}
    t = e(gr['titolo'])
    if parti == {'primo', 'secondo', 'completa'}:
        tit = 'Quale edizione scegliere?'
        testo = (f"{t} esce in {len(fratelli)} edizioni con la stessa traduzione: i due volumi, uno per semestre, oppure "
                 "tutto l'anno in un solo libro. Puoi cominciare dal volume del periodo in cui ti trovi.")
    elif parti == {'primo', 'secondo'}:
        tit = 'Quale volume scegliere?'
        testo = f"{t} è diviso in due volumi, uno per semestre. Puoi cominciare dal volume del periodo in cui ti trovi."
    elif parti == {'primo'}:
        tit = 'I volumi'
        testo = f"{t} è diviso in due volumi, uno per semestre. Il secondo, da luglio a dicembre, non è ancora uscito."
    else:
        raise SystemExit(f"Riquadro dei volumi: caso non previsto per «{gr['titolo']}» ({sorted(parti)}). Aggiungere il testo in genera.py.")
    righe = []
    for x in fratelli:
        nome = unito(parti_titolo(x)[1])
        nome = f'<strong aria-current="page">{nome}</strong>' if x['id'] == l['id'] else f'<a href="{e(x["id"])}.html">{nome}</a>'
        prezzo = f' · <span class="unito">{e(prezzo_min(x))}</span>' if x['stato'] != 'prossimamente' and prezzo_min(x) else ''
        righe.append(f'<li><span class="ed-nome">{nome} <span class="etichetta et-{e(x["stato"])}">{e(STATI[x["stato"]])}</span></span>'
                     f'<span class="ed-det">{e(x["dettagli"][0])} · <span class="unito">{x["pagine"]} pagine</span>{prezzo}</span></li>')
    return f'''
      <section class="edizioni" aria-labelledby="t-edizioni">
        <h2 id="t-edizioni">{tit}</h2>
        <p>{testo}</p>
        <ul>{"".join(righe)}</ul>
      </section>'''


def riquadro_compagno(l):
    """Rimando fra Mattino e Sera: al volume dello stesso periodo, se c'è, altrimenti al primo del gruppo."""
    gr = GRUPPI.get(l.get('serie'), {})
    suoi = libri_di(gr.get('compagno')) if gr.get('compagno') else []
    if not suoi:
        return ''
    x = next((x for x in suoi if meta(x) == meta(l)), suoi[0])
    xt, xs = parti_titolo(x)
    return f'''
      <a class="compagno" href="{e(x["id"])}.html">
        <img src="../img/{e(x["id"])}-fronte-160.webp" alt="" width="160" height="247" loading="lazy" decoding="async">
        <span class="comp-testo">
          <span class="comp-momento">{e(gr["momento"])}</span>
          <span class="comp-titolo">{e(xt)}</span>
          <span class="carta-sub">{unito(xs)}</span>
          {piede_carta(x)}
        </span>
      </a>'''


def altri_libri(l):
    """Un libro per ogni altro gruppo (l'ultimo uscito, o il primo se non è uscito niente), più quelli senza gruppo."""
    scelti = []
    for k in GRUPPI:
        suoi = libri_di(k)
        if suoi and k != l.get('serie'):
            usciti = [x for x in suoi if x['stato'] == 'disponibile']
            scelti.append(max(usciti, key=lambda x: x.get('uscita', '')) if usciti else suoi[0])
        elif suoi and not GRUPPI[k].get('volumi'):
            scelti += [x for x in suoi if x['id'] != l['id']]
    return scelti + [x for x in sciolti if x['id'] != l['id']]


os.makedirs(os.path.join(PUB, 'libri'), exist_ok=True)
for l in libri:
    t, sub = parti_titolo(l)
    i, pre = l['id'], '../'
    righe = []
    for f in l['formati']:
        if l['stato'] == 'disponibile' and f['asin']:
            az = (f'<a class="bottone" href="{amazon(f["asin"])}" target="_blank" rel="noopener" '
                  f'aria-label="Acquista su Amazon: {e(t)}, {e(f["tipo"])}">Acquista su Amazon</a>')
        elif l['stato'] in ('in-arrivo', 'disponibile'):   # disponibile senza ASIN: quel formato non è ancora uscito
            az = '<span class="nota">In arrivo</span>'
        else:
            az = '<span class="nota">Prossimamente</span>'
        prezzo = f'{e(f["prezzo"])} €' if f['prezzo'] else ''
        righe.append(f'<li><span class="f-tipo">{e(f["tipo"])}</span><span class="f-prezzo">{prezzo}</span>{az}</li>')
    desc = ''.join(f'<p>{lega(p)}</p>' for p in l['descrizione'])
    det = ''.join(f'<li>{e(x)}</li>' for x in l['dettagli'])
    altri = ''.join(carta(x, pre) for x in altri_libri(l))
    # «Leggi una pagina»
    ap = l.get('anteprima')
    anteprima, leggi = '', ''
    if ap:
        tit_ap = f'<h3>{lega(ap["titolo"])}</h3>' if ap.get('titolo') else ''
        corpo_ap = ''.join(f'<p>{lega(x)}</p>' for x in ap['testo'])
        anteprima = f'''
  <section class="anteprima" id="anteprima" aria-labelledby="t-anteprima">
    <h2 id="t-anteprima">Leggi una pagina</h2>
    <p class="ant-nota">Dal libro, la lettura del {e(re.sub(r"^1 ", "1° ", ap["giorno"]))}.</p>
    <article class="pagina">
      <p class="pg-giorno">{e(ap["giorno"])}</p>
      {tit_ap}
      <blockquote class="pg-versetto"><p>«{lega(ap["versetto"] + "»")}</p><footer>{e(ap["riferimento"])}</footer></blockquote>
      {corpo_ap}
    </article>
    <p class="dopo-lettura"><a href="#t-formati">Vedi formati e prezzi</a></p>
  </section>'''
        leggi = '<p class="leggi"><a href="#anteprima">Leggi una pagina del libro</a></p>'
    # «Quale formato scegliere?»
    GUIDA = {'Brossura': 'copertina flessibile, il formato più economico e leggero.',
             'Copertina rigida': 'più robusta e curata, ideale da tenere a lungo o da regalare.',
             'Kindle': "si legge sul Kindle o con l'app Kindle gratuita su telefono, tablet e computer."}
    voci = ''.join(f'<li><strong>{e(f["tipo"])}</strong>: {GUIDA[f["tipo"]]}</li>' for f in l['formati'] if f['tipo'] in GUIDA)
    guida = (f'<details class="guida"><summary>Quale formato scegliere?</summary><ul>{voci}</ul></details>'
             if len(l['formati']) > 1 else '')
    serie = riquadro_volumi(l)
    comp = riquadro_compagno(l)
    avviso = {'in-arrivo': 'Il libro è in pubblicazione su Amazon: i link arriveranno a giorni.',
              'prossimamente': "Il libro è in preparazione: prezzi e link arriveranno all'uscita."}.get(l['stato'], '')
    if avviso:
        invito = (f'<p>Vuoi sapere quando esce? Segui Forti in Cristo:</p><p class="avviso-link">{"".join(link_social())}</p>'
                  if link_social() else '')
        avviso = f'<div class="avviso"><p>{avviso}</p>{invito}</div>'
    ld = {"@context": "https://schema.org", "@type": "Book", "name": f"{t}. {sub}", "inLanguage": "it",
          "author": {"@type": "Person", "name": l['autore']}, "translator": {"@type": "Person", "name": "Ettore Borghi"},
          "numberOfPages": l['pagine'], "description": " ".join(l['descrizione'])}
    off = [{"@type": "Offer", "name": f['tipo'], "price": f['prezzo'].replace(',', '.'), "priceCurrency": "EUR",
            "url": amazon(f['asin'])} for f in l['formati'] if f['asin'] and f['prezzo'] and l['stato'] == 'disponibile']
    if off:
        ld['offers'] = off
    breve = " ".join(l['descrizione'])
    breve = breve if len(breve) < 160 else breve[:155].rsplit(' ', 1)[0] + '…'
    pg = testa(f"{t}: {sub} · {l['autore']}", breve, pre, f'img/{i}-social.jpg', f'libri/{i}.html')
    fronte_set = f'{pre}img/{i}-fronte-600.webp 600w, {pre}img/{i}-fronte-1000.webp 1000w, {pre}img/{i}-fronte-1650.webp 1650w'
    retro_set = f'{pre}img/{i}-retro-1000.webp 1000w, {pre}img/{i}-retro-1650.webp 1650w'
    pg += f'''
<main class="largo libro" id="contenuto">
  <p class="briciole"><a href="../index.html#libri">Tutti i libri</a></p>
  <div class="libro-in">
    <div class="testa-libro">
      <p class="s-autore"><a href="../autori/{e(l["autore_id"])}.html">{e(l["autore"])}</a> ({e(l["anni_autore"])})</p>
      <h1>{e(t)}</h1>
      <p class="s-sub">{unito(sub)}</p>
    </div>
    <div class="galleria">
      <img id="vista" class="ombra" src="{pre}img/{i}-fronte-1000.webp" srcset="{fronte_set}" sizes="(min-width: 37rem) 25rem, 68vw" width="1650" height="2550" alt="Copertina di {e(t)}" fetchpriority="high">
      <div class="miniature" role="group" aria-label="Scegli la vista">
        <button type="button" aria-pressed="true" data-srcset="{fronte_set}" data-alt="Copertina di {e(t)}"><img src="{pre}img/{i}-fronte-160.webp" alt="" width="160" height="247">Copertina</button>
        <button type="button" aria-pressed="false" data-srcset="{retro_set}" data-alt="Quarta di copertina di {e(t)}"><img src="{pre}img/{i}-retro-160.webp" alt="" width="160" height="247">Quarta</button>
      </div>
    </div>

    <div class="scheda">
      {avviso}
      <section class="acquisto" aria-labelledby="t-formati">
        <h2 id="t-formati">Formati e prezzi</h2>
        <ul class="formati">{"".join(righe)}</ul>
        {guida}
      </section>
      {leggi}
      <div class="s-desc">{desc}</div>
      <p class="chi-era"><a href="../autori/{e(l["autore_id"])}.html">Chi era {e(AUTORI[l["autore_id"]]["nome_breve"])}?</a> Leggi la biografia.</p>
      {serie}
      {comp}
      <h2>Dettagli</h2>
      <ul class="dettagli">{det}<li>Titolo originale: <i>{e(l["originale"])}</i></li></ul>
    </div>
  </div>
{anteprima}

  <section class="altri" aria-labelledby="t-altri">
    <h2 id="t-altri">Altri libri</h2>
    <ul class="griglia elenco">{altri}
    </ul>
    <p class="tutti"><a href="../index.html#libri">Vedi tutti i libri</a></p>
  </section>
</main>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
'''
    pg += piede(pre)
    open(os.path.join(PUB, 'libri', f'{i}.html'), 'w', encoding='utf-8').write(pg)

# ================= autori =================
os.makedirs(os.path.join(PUB, 'autori'), exist_ok=True)
pre = '../'
voci = []
for a_ in AUTORI.values():
    n = sum(1 for l in libri if l.get('autore_id') == a_['id'])
    voci.append(f'''
      <li class="autore-voce">
        <a href="{e(a_["id"])}.html">
          <span class="iniziale" aria-hidden="true">{e(a_["nome"].split()[-1][0])}</span>
          <span class="av-testo"><span class="av-nome">{e(a_["nome"])}</span>
          <span class="av-anni">{e(a_["anni"])} · {n} {'libro' if n == 1 else 'libri'} in biblioteca</span>
          <span class="av-riga">{lega(a_["riga"])}</span></span>
        </a>
      </li>''')
pg = testa('Gli autori · Forti in Cristo', 'Chi sono gli autori dei libri di Forti in Cristo: biografie di Charles H. Spurgeon, Octavius Winslow e degli altri pastori e scrittori presenti nella biblioteca.', pre, f'img/{novita["id"]}-social.jpg', 'autori/index.html')
pg += f'''
<main class="largo autori" id="contenuto">
  <h1>Gli autori</h1>
  <p class="lead-autori">Pastori e scrittori dei libri della biblioteca: chi erano, cosa hanno vissuto e perché vale la pena leggerli ancora oggi.</p>
  <ul class="elenco-autori">{"".join(voci)}
  </ul>
</main>
'''
pg += piede(pre)
open(os.path.join(PUB, 'autori', 'index.html'), 'w', encoding='utf-8').write(pg)

for a_ in AUTORI.values():
    suoi = [l for l in libri if l.get('autore_id') == a_['id']]
    indice = ''.join(f'<li><a href="#s{k}">{e(sz["titolo"])}</a></li>' for k, sz in enumerate(a_['sezioni']))
    corpo = ''.join(f'<section id="s{k}"><h2>{e(sz["titolo"])}</h2>' + ''.join(f'<p>{lega(x)}</p>' for x in sz['paragrafi']) + '</section>'
                    for k, sz in enumerate(a_['sezioni']))
    descr = a_['riga']
    pg = testa(f"{a_['nome']} ({a_['anni']}): biografia · Forti in Cristo", descr, pre,
               f'img/{suoi[0]["id"]}-social.jpg' if suoi else f'img/{novita["id"]}-social.jpg', f"autori/{a_['id']}.html")
    pg += f'''
<main class="largo autore" id="contenuto">
  <p class="briciole"><a href="index.html">Tutti gli autori</a></p>
  <header class="autore-testa">
    <span class="iniziale grande" aria-hidden="true">{e(a_["nome"].split()[-1][0])}</span>
    <div>
      <h1>{e(a_["nome"])}</h1>
      <p class="autore-anni">{e(a_["anni"])}</p>
      <p class="autore-riga">{lega(a_["riga"])}</p>
    </div>
  </header>
  <div class="autore-in">
    <nav class="indice" aria-label="In questa pagina"><p>In questa pagina</p><ul>{indice}<li><a href="#libri-autore">I suoi libri</a></li></ul></nav>
    <article class="bio">{corpo}</article>
  </div>
  <section class="altri" id="libri-autore" aria-labelledby="t-suoi">
    <h2 id="t-suoi">I libri di {e(a_["nome_breve"])} in biblioteca</h2>
    <ul class="griglia">{"".join(carta(l, pre) for l in suoi)}
    </ul>
  </section>
</main>
'''
    pg += piede(pre)
    open(os.path.join(PUB, 'autori', f"{a_['id']}.html"), 'w', encoding='utf-8').write(pg)

# nomi leggibili delle pagine per la pagina /admin delle statistiche
pagine_js = {'/': 'Home', '/index.html': 'Home'}
for l in libri:
    t, sub = parti_titolo(l)
    for path in (f"/libri/{l['id']}.html", f"/libri/{l['id']}"):
        pagine_js[path] = f"{t} – {sub}"
pagine_js['/autori/index.html'] = pagine_js['/autori/'] = pagine_js['/autori'] = 'Autori'
for a_ in AUTORI.values():
    pagine_js[f"/autori/{a_['id']}.html"] = pagine_js[f"/autori/{a_['id']}"] = f"Autore: {a_['nome']}"
open(os.path.join(RADICE, 'src', 'pagine.js'), 'w', encoding='utf-8').write(
    '// Generato da strumenti/genera.py: non modificare a mano\nexport default ' + json.dumps(pagine_js, ensure_ascii=False, indent=2) + ';\n')

print('Generati: index.html +', len(libri), 'pagine libro')
