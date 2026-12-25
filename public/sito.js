// Forti in Cristo · Libri: piccoli comportamenti comuni a tutte le pagine
{
  const lento = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // I link interni (I libri, Chi sono, Leggi una pagina…) scorrono la pagina senza aggiungere #… all'indirizzo,
  // così chi copia o condivide il link apre sempre la pagina dall'inizio.
  document.querySelectorAll('a[href*="#"]').forEach(a => a.addEventListener('click', ev => {
    const url = new URL(a.href, location.href);
    if (url.pathname !== location.pathname) return;
    const el = url.hash && document.getElementById(url.hash.slice(1));
    if (!el) return;
    ev.preventDefault();
    el.scrollIntoView({ behavior: lento ? 'auto' : 'smooth' });
    // anche chi usa la tastiera o un lettore di schermo si sposta davvero in quel punto
    if (!el.hasAttribute('tabindex')) el.setAttribute('tabindex', '-1');
    el.focus({ preventScroll: true });
  }));

  // Un link condiviso con #… che arriva da fuori dal sito: si parte dall'alto.
  if (location.hash && !document.referrer.startsWith(location.origin)) {
    history.replaceState(null, '', location.pathname + location.search);
    scrollTo(0, 0);
    addEventListener('load', () => scrollTo(0, 0));
  }

  // Pagina libro: miniature Copertina / Quarta
  const vista = document.getElementById('vista');
  const bottoni = document.querySelectorAll('.miniature button');
  bottoni.forEach(b => b.addEventListener('click', () => {
    vista.srcset = b.dataset.srcset;
    vista.src = b.dataset.srcset.split(' ')[0];
    vista.alt = b.dataset.alt;
    bottoni.forEach(x => x.setAttribute('aria-pressed', String(x === b)));
  }));
}

// Accesso nascosto alle statistiche: 5 tocchi di seguito su «© … Forti in Cristo» a fondo pagina
{
  const firma = document.querySelector('.firma-piede');
  let tocchi = 0, timer;
  if (firma) firma.addEventListener('click', () => {
    tocchi++;
    clearTimeout(timer);
    timer = setTimeout(() => { tocchi = 0; }, 2500);
    if (tocchi >= 5) { tocchi = 0; location.href = '/admin'; }
  });
}
