// Forti in Cristo · Libri — Worker
// Serve il sito statico (cartella public/) e la pagina privata /admin con le statistiche.
//
// Impostazioni su Cloudflare (Workers & Pages → libreria → Settings → Variables and Secrets):
//   ADMIN_PASSWORD  (Secret)  la password per entrare in /admin
//   CF_API_TOKEN    (Secret)  API token con il solo permesso «Account Analytics: Read»
// ACCOUNT_ID e SITE_TAG sono in wrangler.jsonc (non sono segreti).

import PAGINE from './pagine.js';

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const p = url.pathname;
    if (p === '/admin' || p.startsWith('/admin/') || p.startsWith('/api/')) {
      if (!env.ADMIN_PASSWORD) return pagina(configurazione(), 503);
      if (!autorizzato(request, env)) {
        return new Response('Accesso riservato', {
          status: 401,
          headers: { 'WWW-Authenticate': 'Basic realm="Forti in Cristo - statistiche", charset="UTF-8"', 'Cache-Control': 'no-store' },
        });
      }
      if (p === '/api/statistiche') return statistiche(url, env);
      return pagina(ADMIN_HTML);
    }
    return env.ASSETS.fetch(request);
  },
};

function autorizzato(request, env) {
  const h = request.headers.get('Authorization') || '';
  if (!h.startsWith('Basic ')) return false;
  let dec = '';
  try { dec = new TextDecoder().decode(Uint8Array.from(atob(h.slice(6)), c => c.charCodeAt(0))); } catch { return false; }
  const pw = dec.slice(dec.indexOf(':') + 1);
  // confronto a tempo costante
  const a = new TextEncoder().encode(pw), b = new TextEncoder().encode(env.ADMIN_PASSWORD);
  let diff = a.length ^ b.length;
  for (let i = 0; i < Math.max(a.length, b.length); i++) diff |= (a[i] || 0) ^ (b[i] || 0);
  return diff === 0;
}

function pagina(html, status = 200) {
  return new Response(html, {
    status,
    headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex', 'Referrer-Policy': 'no-referrer' },
  });
}

function json(dati, status = 200) {
  return new Response(JSON.stringify(dati), { status, headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' } });
}

async function statistiche(url, env) {
  if (!env.CF_API_TOKEN) return json({ errore: 'Manca CF_API_TOKEN nelle impostazioni del progetto su Cloudflare.' }, 503);
  // il token incollato può avere spazi o un a capo in più: si ripulisce
  const token = String(env.CF_API_TOKEN).replace(/^\s*Bearer\s+/i, '').replace(/\s+/g, '');
  const giorni = Math.min(Math.max(parseInt(url.searchParams.get('giorni') || '7', 10) || 7, 1), 31);
  const fine = new Date();
  const inizio = new Date(fine.getTime() - giorni * 86400000);
  const filtro = { AND: [{ datetime_geq: inizio.toISOString(), datetime_leq: fine.toISOString() }, { siteTag: env.SITE_TAG }, { bot: 0 }] };
  const gruppo = (nome, dim, limite, ordine) =>
    `${nome}: rumPageloadEventsAdaptiveGroups(limit: ${limite}, filter: $filtro, orderBy: [${ordine}]) { count sum { visits } ${dim ? `dimensions { ${dim} }` : ''} }`;
  const query = `query($account: string, $filtro: AccountRumPageloadEventsAdaptiveGroupsFilter_InputObject) {
    viewer { accounts(filter: { accountTag: $account }) {
      ${gruppo('totali', '', 1, 'count_DESC')}
      ${gruppo('perGiorno', 'date', 40, 'date_ASC')}
      ${gruppo('pagine', 'requestPath', 20, 'count_DESC')}
      ${gruppo('provenienza', 'refererHost', 10, 'count_DESC')}
      ${gruppo('dispositivi', 'deviceType', 5, 'count_DESC')}
      ${gruppo('paesi', 'countryName', 8, 'count_DESC')}
    } }
  }`;
  let r;
  try {
    r = await fetch('https://api.cloudflare.com/client/v4/graphql', {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, variables: { account: env.ACCOUNT_ID, filtro } }),
    });
  } catch (e) {
    return json({ errore: 'Cloudflare non risponde: ' + e.message }, 502);
  }
  const testo = await r.text();
  let dati = null;
  try { dati = JSON.parse(testo); } catch {}
  if (!r.ok || !dati || dati.errors?.length) {
    // diagnosi senza mai mostrare la chiave: lunghezza e verifica del token presso Cloudflare
    let verifica = '';
    try {
      const v = await fetch('https://api.cloudflare.com/client/v4/user/tokens/verify', { headers: { Authorization: `Bearer ${token}` } });
      const vj = await v.json().catch(() => ({}));
      verifica = vj.success ? 'la chiave è valida' : 'la chiave NON è valida (' + (vj.errors?.map(x => x.message).join('; ') || v.status) + ')';
    } catch { verifica = 'verifica della chiave non riuscita'; }
    const dettaglio = dati?.errors?.map(x => x.message).join('; ') || testo.slice(0, 160).replace(/\s+/g, ' ');
    return json({ errore: `Cloudflare ha risposto ${r.status}: ${dettaglio}. Controllo: la chiave ha ${token.length} caratteri (di solito 40) e ${verifica}.` }, 502);
  }
  const acc = dati.data?.viewer?.accounts?.[0] || {};
  const somma = g => ({ viste: g.count || 0, visite: g.sum?.visits || 0 });
  const t = acc.totali?.[0] ? somma(acc.totali[0]) : { viste: 0, visite: 0 };
  return json({
    giorni,
    totali: t,
    perGiorno: (acc.perGiorno || []).map(g => ({ data: g.dimensions.date, ...somma(g) })),
    pagine: (acc.pagine || []).map(g => ({ nome: PAGINE[g.dimensions.requestPath] || g.dimensions.requestPath, ...somma(g) })),
    provenienza: (acc.provenienza || []).map(g => ({ nome: nomeFonte(g.dimensions.refererHost), ...somma(g) })),
    dispositivi: (acc.dispositivi || []).map(g => ({ nome: { mobile: 'Telefono', desktop: 'Computer', tablet: 'Tablet' }[g.dimensions.deviceType] || g.dimensions.deviceType || 'Altro', ...somma(g) })),
    paesi: (acc.paesi || []).map(g => ({ nome: g.dimensions.countryName || 'Sconosciuto', ...somma(g) })),
  });
}

function nomeFonte(h) {
  if (!h) return 'Diretto (link aperto o scritto a mano)';
  if (/facebook|fb\.|m\.facebook|l\.facebook/.test(h)) return 'Facebook';
  if (/instagram/.test(h)) return 'Instagram';
  if (/tiktok/.test(h)) return 'TikTok';
  if (/whatsapp|wa\.me/.test(h)) return 'WhatsApp';
  if (/google/.test(h)) return 'Google';
  if (/bing/.test(h)) return 'Bing';
  if (/workers\.dev|pages\.dev/.test(h)) return 'Dal sito stesso';
  return h;
}

function configurazione() {
  return `<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Statistiche</title>
<body style="font:16px/1.6 system-ui,sans-serif;max-width:36rem;margin:3rem auto;padding:0 1.25rem;color:#1c1c1c">
<h1 style="font-size:1.5rem">Statistiche non ancora attive</h1>
<p>Manca la password <code>ADMIN_PASSWORD</code> nelle impostazioni del progetto <b>libreria</b> su Cloudflare (Settings → Variables and Secrets).</p>
<p><a href="/" style="color:#1f4d3f">‹ Torna al sito</a></p></body></html>`;
}

const ADMIN_HTML = `<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Statistiche · Forti in Cristo</title>
<link rel="stylesheet" href="/style.css">
<style>
  .adm { padding-top: 1.5rem; padding-bottom: 3rem; }
  .adm-top { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 1rem; margin-bottom: 1.5rem; }
  .adm h1 { font-size: clamp(1.7rem, 5vw, 2.2rem); margin: 0; }
  .periodo { display: flex; gap: .4rem; }
  .periodo button { font: 600 .9rem "Inter", sans-serif; padding: .55rem .9rem; border-radius: 6px; border: 1px solid var(--linea); background: #fff; color: var(--testo); cursor: pointer; }
  .periodo button[aria-pressed="true"] { background: #13261f; border-color: #13261f; color: #f3efe6; }
  .numeri { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; margin-bottom: 2rem; }
  .numero { background: #13261f; color: #f3efe6; border-radius: 10px; padding: 1.1rem 1.25rem; }
  .numero b { display: block; font: 600 clamp(2rem, 8vw, 2.8rem)/1.1 var(--titoli); color: #e0b25c; }
  .numero span { font-size: .9rem; color: #d6d0c2; }
  .blocchi { display: grid; gap: 1.5rem; }
  @media (min-width: 48rem) { .blocchi { grid-template-columns: 1fr 1fr; } .largo2 { grid-column: 1 / -1; } }
  .blocco { border: 1px solid var(--linea); border-radius: 10px; padding: 1rem 1.25rem 1.25rem; }
  .blocco h2 { font-size: 1.15rem; margin: .2rem 0 .9rem; }
  .riga { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: .2rem .75rem; margin: .55rem 0; font-size: .95rem; }
  .riga .barra { grid-column: 1 / -1; height: 6px; background: #eef0ed; border-radius: 3px; overflow: hidden; }
  .riga .barra i { display: block; height: 100%; background: #e0b25c; border-radius: 3px; }
  .riga b { font-variant-numeric: tabular-nums; }
  .giorni { display: flex; align-items: flex-end; gap: 3px; height: 9rem; }
  .giorni div { flex: 1; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; min-width: 0; height: 100%; }
  .giorni i { width: 100%; max-width: 2.2rem; background: #23463b; border-radius: 3px 3px 0 0; min-height: 2px; }
  .giorni small { font-size: .7rem; color: var(--tenue); margin-top: .3rem; white-space: nowrap; }
  .vuoto, .errore { color: var(--tenue); font-size: .95rem; }
  .errore { color: #8a2b14; background: #fbe9e3; padding: .75rem 1rem; border-radius: 8px; }
  .nota { font-size: .85rem; color: var(--tenue); margin-top: 2rem; }
</style>
</head>
<body>
<header class="barra"><div class="largo barra-in"><a class="marchio" href="/">Forti in Cristo <span>Statistiche</span></a><nav><a href="/">‹ Torna al sito</a></nav></div></header>
<main class="largo adm">
  <div class="adm-top">
    <h1>Statistiche del sito</h1>
    <div class="periodo" role="group" aria-label="Periodo">
      <button type="button" data-giorni="1">Oggi</button>
      <button type="button" data-giorni="7" aria-pressed="true">7 giorni</button>
      <button type="button" data-giorni="30">30 giorni</button>
    </div>
  </div>
  <div id="contenuto"><p class="vuoto">Carico i dati…</p></div>
  <p class="nota">Dati di Cloudflare Web Analytics, senza cookie. «Visite» = persone che entrano nel sito; «pagine viste» = tutte le pagine aperte. I numeri arrivano con qualche minuto di ritardo; i visitatori con blocchi pubblicità possono non essere contati.</p>
  <p><a class="bottone" href="/">Torna al sito</a></p>
</main>
<script>
{
  const box = document.getElementById('contenuto');
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const lista = (titolo, righe, campo) => {
    if (!righe.length) return '<section class="blocco"><h2>' + titolo + '</h2><p class="vuoto">Ancora nessun dato.</p></section>';
    const max = Math.max(...righe.map(r => r[campo]), 1);
    return '<section class="blocco"><h2>' + titolo + '</h2>' + righe.map(r =>
      '<div class="riga"><span>' + esc(r.nome) + '</span><b>' + r[campo] + '</b><span class="barra"><i style="width:' + Math.round(r[campo] / max * 100) + '%"></i></span></div>').join('') + '</section>';
  };
  const mesi = ['gen','feb','mar','apr','mag','giu','lug','ago','set','ott','nov','dic'];
  async function carica(giorni) {
    box.innerHTML = '<p class="vuoto">Carico i dati…</p>';
    let d;
    try { d = await (await fetch('/api/statistiche?giorni=' + giorni, { cache: 'no-store' })).json(); }
    catch (e) { box.innerHTML = '<p class="errore">Non riesco a leggere le statistiche. Riprova tra poco.</p>'; return; }
    if (d.errore) { box.innerHTML = '<p class="errore">' + esc(d.errore) + '</p>'; return; }
    const maxG = Math.max(...d.perGiorno.map(g => g.viste), 1);
    const grafico = d.perGiorno.length > 1 ? '<section class="blocco largo2"><h2>Pagine viste giorno per giorno</h2><div class="giorni">' +
      d.perGiorno.map(g => { const [y, m, dd] = g.data.split('-'); return '<div title="' + g.viste + ' pagine viste"><i style="height:' + Math.max(2, Math.round(g.viste / maxG * 100)) + '%"></i><small>' + (+dd) + ' ' + mesi[+m - 1] + '</small></div>'; }).join('') +
      '</div></section>' : '';
    box.innerHTML =
      '<div class="numeri"><div class="numero"><b>' + d.totali.visite + '</b><span>visite</span></div><div class="numero"><b>' + d.totali.viste + '</b><span>pagine viste</span></div></div>' +
      '<div class="blocchi">' + grafico + lista('Pagine più viste', d.pagine, 'viste') + lista('Da dove arrivano', d.provenienza, 'visite') +
      lista('Dispositivo', d.dispositivi, 'visite') + lista('Paese', d.paesi, 'visite') + '</div>';
  }
  document.querySelectorAll('.periodo button').forEach(b => b.addEventListener('click', () => {
    document.querySelectorAll('.periodo button').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    carica(b.dataset.giorni);
  }));
  carica(7);
}
</script>
</body>
</html>`;
