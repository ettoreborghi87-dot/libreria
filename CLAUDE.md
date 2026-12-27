# Sito «Forti in Cristo · Libri» di Ettore Borghi

Sito statico che mostra i libri KDP di Ettore (copertine, descrizioni, formati, prezzi, link Amazon).
Pubblicato su Cloudflare collegato a questo repository: ogni push su `main` va online da solo.
Rispondi sempre in italiano.

## Struttura
- `libri.json`: TUTTI i dati dei libri. È l'unico file da modificare per prezzi, link, stati e testi.
- `strumenti/genera.py`: rigenera `public/index.html` e le pagine dei libri `public/libri/<id>.html` da `libri.json`. Va lanciato dopo ogni modifica.
- `strumenti/copertine.py <id> <pdf brossura> <dorso pollici>`: rende il PDF a 300 dpi e crea copertina (160/600/1000/1650 px), quarta e anteprima social in `public/img/`.
- `public/`: il sito vero e proprio (index.html, libri/, style.css, sito.js, img/, fonts/). Solo questa cartella va online.
- `wrangler.jsonc`: configurazione Cloudflare: pubblica `./public` e fa girare `src/worker.js` solo per `/admin` e `/api/*`.
- `src/worker.js`: pagina privata `/admin` con le statistiche (Cloudflare Web Analytics via API GraphQL), protetta da password (Basic Auth). Segreti impostati da Ettore nel pannello Cloudflare (libreria → Settings → Variables and Secrets): `ADMIN_PASSWORD`, `CF_API_TOKEN` (permesso «Account Analytics: Read»). Non scriverli mai nel repository (è pubblico) e non chiederli in chat. `src/pagine.js` è generato da genera.py (nomi leggibili delle pagine).
- Accesso nascosto: 5 tocchi su «© … Forti in Cristo» a piè di pagina aprono `/admin` (in `public/sito.js`).

## Quando Ettore chiede «aggiorna il sito»
1. Leggi lo stato dei libri sul Mac: `il-tuo-os-ettore/context/kdp.md` (libri pubblicati, prezzi al cliente, ASIN) e lo `STATO.md` di ogni libro. Gli ASIN e i prezzi senza IVA si leggono anche dallo Scaffale KDP (kdp.amazon.com/it_IT/bookshelf) con Claude in Chrome.
2. Copertine nuove: sono nella cartella LIBRI sull'hard disk esterno (sul Mac `/Volumes/Untitled/KinkamiQuesto/LIBRI/<progetto>/copertine/stampa/`). Prendi il PDF della **brossura** e lancia `strumenti/copertine.py`. Il dorso in pollici è nel doc di stato (oppure: pagine × 0,0025 per carta crema).
3. Aggiorna `libri.json`:
   - `stato`: `disponibile` (con ASIN: compaiono i pulsanti «Acquista su Amazon»), `in-arrivo` (in revisione KDP: prezzi visibili, niente link), `prossimamente` (niente prezzi).
   - `formati`: prezzo **al cliente** con la virgola (es. "14,90") e ASIN di ogni formato.
   - `sito.aggiornato`: data di oggi (compare a piè di pagina accanto ai prezzi).
   - `anteprima`: la lettura mostrata in «Leggi una pagina» (giorno, titolo facoltativo, versetto, riferimento, paragrafi) presa dalla traduzione del libro (di solito il primo giorno): Winslow da `KDP_Pensieri_del_mattino\traduzione\MM_mese.md`, Spurgeon da `KDP_Assegni_della_fede\traduzione\MM_mese.md` (testi dopo la seconda rilettura di stile dell'8/12). Se Ettore rivede i manoscritti, riallineare anche le anteprime.
   - `sito.facebook`, `sito.tiktok`, `sito.email`: se compilati compaiono in «Chi sono» e a piè di pagina. `sito.analytics_token`: token di Cloudflare Web Analytics (statistiche senza cookie).
   - `gruppi` (in cima al file): i gruppi della home, nell'ordine in cui compaiono, con titolo e testo. Ogni libro sta nel gruppo scritto nel suo campo `serie` (`mattino`, `sera`, `spurgeon`); senza gruppo finisce in fondo, in «Altri libri». `volumi: true` = edizioni della stessa opera: nella pagina compare il riquadro dei volumi, col testo scelto da genera.py (un volume, due volumi, due volumi e completa) in base a «Volume primo», «Volume secondo» o «Edizione completa» nel sottotitolo. `compagno` = il gruppo a cui rimanda (Mattino e Sera). Quando esce il volume 2 della sera va aggiornato a mano il `testo` del gruppo `sera`.
   - `in_evidenza: true` su un libro lo mette in cima alla home al posto dell'ultimo uscito. Di norma non si usa: in cima resta l'ultimo già in vendita.
   - Nuovo libro: copia un blocco esistente, nuovo `id` (= nome delle immagini e della pagina), `dorso_pollici` (serve per ritagliare la copertina).
4. Prezzi: se possibile verificali su Amazon.it (il browser integrato di Claude blocca Amazon: chiedi a Ettore o usa Claude in Chrome). Altrimenti usa quelli impostati su KDP (doc di stato).
5. `python3 strumenti/genera.py`, poi controlla la pagina (screenshot desktop e mobile) e fai commit + push su `main`.
   Sul Mac non ci sono credenziali git: Ettore accede a GitHub nel browser dell'app e i file si caricano da `github.com/ettoreborghi87-dot/libreria/upload/main/<cartella>`, un file alla volta con 4 secondi di attesa, controllando l'elenco prima di «Commit changes».
6. Dopo il push Cloudflare pubblica in uno-tre minuti. **Ogni commit fa partire una pubblicazione: se si fanno più commit di fila, aspettare che la pubblicazione del precedente sia finita (2-3 minuti) prima del successivo.** Il 27/12/2026 sei commit a pochi secondi l'uno dall'altro hanno lasciato online la penultima versione (home vecchia, pagine nuove), anche se tutte le pubblicazioni risultavano riuscite.
7. Alla fine confronta i file online con quelli del Mac (con `curl`, aggiungendo `?n=<numero a caso>` per evitare copie in memoria), **home compresa**. Le pagine dei libri rispondono 307 senza `.html`: normale.

## Stile (non cambiare senza chiedere)
Marchio (7/12): «Forti in Cristo» (il ministero di Ettore su Facebook/TikTok) come nome del sito; il nome di Ettore resta in «Chi sono», nelle traduzioni e a piè di pagina. Posizionamento: non solo traduzioni. Titolo «Libri per la vita cristiana»: devozionali, classici della fede e libri per meditare la Bibbia, scritti o tradotti da Ettore (in futuro anche opere sue, es. commentari ai Salmi).
Ettore ha chiesto un sito «semplice ma professionale e funzionale» (la prima versione con scaffale e libro 3D è stata scartata: troppo elaborata e immagini sgranate).
Variante A (scelta il 7/12): barra in alto, apertura, «Chi sono» e piede in verde scuro (#13261f/#23463b) con pulsante dorato #e0b25c; catalogo e pagine dei libri su bianco, testo #1c1c1c. Tutti i pulsanti (anche «Acquista su Amazon») in oro #e0b25c con testo scuro; verde #1f4d3f per link e titoli. Titoli Source Serif 4 (600), testo Inter, ospitati in `public/fonts/` (niente Google Fonts, niente cookie).
Copertine piatte in alta risoluzione con srcset. Home: apertura con l'ultimo libro disponibile, libri divisi in gruppi, «Chi sono». Pagina libro: copertina e quarta, formati e prezzi con «Acquista su Amazon» in evidenza, descrizione, riquadro dei volumi, rimando Mattino/Sera, dettagli, una pagina da leggere, altri libri.
