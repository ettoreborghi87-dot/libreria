// La libreria: apre la scheda del libro e fa ruotare il libro in 3D.
(() => {
  const finestra = document.querySelector('.finestra');
  const contenuto = finestra.querySelector('.contenuto');
  const schede = document.querySelector('.schede');
  const lento = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let attiva = null;

  function apri(id, daHash) {
    const scheda = document.getElementById('scheda-' + id);
    if (!scheda) return;
    chiudiScheda();
    attiva = scheda;
    scheda.hidden = false;
    contenuto.appendChild(scheda);
    if (!finestra.open) finestra.showModal();
    finestra.scrollTop = 0;
    if (!daHash) history.pushState(null, '', '#' + id);
    document.title = scheda.querySelector('.s-titolo').textContent + ' · La libreria';
    prepara(scheda);
  }

  function chiudiScheda() {
    if (attiva) { attiva.hidden = true; schede.appendChild(attiva); attiva = null; }
  }

  function chiudi() {
    if (finestra.open) finestra.close();
  }

  finestra.addEventListener('close', () => {
    chiudiScheda();
    document.title = document.querySelector('title').dataset.base || document.title;
    if (location.hash) history.replaceState(null, '', location.pathname + location.search);
  });
  finestra.querySelector('.chiudi').addEventListener('click', chiudi);
  finestra.addEventListener('click', ev => { if (ev.target === finestra) chiudi(); });

  document.querySelector('title').dataset.base = document.title;

  document.addEventListener('click', ev => {
    const a = ev.target.closest('a[data-libro]');
    if (!a || ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
    ev.preventDefault();
    apri(a.dataset.libro);
  });

  function daHash() {
    const id = decodeURIComponent(location.hash.slice(1));
    if (id && document.getElementById('scheda-' + id)) apri(id, true);
    else chiudi();
  }
  addEventListener('popstate', daHash);
  if (location.hash) daHash();

  // ---------- libro 3D ----------
  function prepara(scheda) {
    const libro = scheda.querySelector('.libro3d');
    const bottone = scheda.querySelector('.gira');
    let ry = 26, rx = 6;
    const metti = (y, x) => { ry = y; rx = x; libro.style.setProperty('--ry', y + 'deg'); libro.style.setProperty('--rx', x + 'deg'); aggiornaBottone(); };
    const aggiornaBottone = () => {
      const a = ((ry % 360) + 360) % 360;
      bottone.textContent = (a > 90 && a < 270) ? 'Mostra il fronte' : 'Mostra il retro';
    };

    if (!libro.dataset.pronto) {
      libro.dataset.pronto = '1';
      bottone.addEventListener('click', () => {
        const a = ((ry % 360) + 360) % 360;
        const meta = (a > 90 && a < 270) ? 26 : 206;   // l'altro lato del libro
        libro.classList.add('anima');
        metti(meta + 360 * Math.round((ry - meta) / 360), 6);
      });

      let inizioX = 0, inizioY = 0, baseY = 0, baseX = 0, premuto = false;
      libro.addEventListener('pointerdown', ev => {
        premuto = true; inizioX = ev.clientX; inizioY = ev.clientY; baseY = ry; baseX = rx;
        libro.classList.remove('anima'); libro.classList.add('trascina');
        libro.setPointerCapture(ev.pointerId);
      });
      libro.addEventListener('pointermove', ev => {
        if (!premuto) return;
        const dx = ev.clientX - inizioX, dy = ev.clientY - inizioY;
        metti(baseY + dx * 0.6, Math.max(-25, Math.min(25, baseX - dy * 0.3)));
      });
      const fine = () => { premuto = false; libro.classList.remove('trascina'); };
      libro.addEventListener('pointerup', fine);
      libro.addEventListener('pointercancel', fine);
    }

    // ingresso: il libro gira verso il lettore
    libro.classList.remove('anima');
    metti(lento ? 26 : 75, 6);
    if (!lento) requestAnimationFrame(() => requestAnimationFrame(() => { libro.classList.add('anima'); metti(26, 6); }));
  }
})();
