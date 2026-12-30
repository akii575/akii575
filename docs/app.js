import { creaScena } from './scena.js';

const radice = document.documentElement;
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const ID = ['orbit', 'monitor', 'store', 'pizzeria'];
const TESTI = {
  it: { titolo: 'Mattia Apicella, sviluppo web con agenti AI', scena: 'Sistema orbitale 3D. Frecce per cambiare pianeta, più e meno per lo zoom, Esc per uscire.', lingua: 'Lingua', nav: 'Progetti', pizza: 'Il nucleo è cotto a puntino.', sole: 'Forno spento. Si torna in orbita.' },
  en: { titolo: 'Mattia Apicella, web development with AI agents', scena: '3D orbital system. Arrow keys change planet, plus and minus zoom, Esc exits.', lingua: 'Language', nav: 'Projects', pizza: 'The core is baked to perfection.', sole: 'Oven off. Back to orbit.' },
};
let scena = null, attivo = null, provenienza = null;

function lingua(l, salva) {
  radice.lang = l;
  const t = TESTI[l];
  document.title = t.titolo;
  $('#scena')?.setAttribute('aria-label', t.scena);
  $('.lingua').setAttribute('aria-label', t.lingua);
  $('nav').setAttribute('aria-label', t.nav);
  $$('[data-lingua]').forEach(b => b.setAttribute('aria-pressed', b.dataset.lingua === l));
  if (salva) try { localStorage.setItem('lingua', l); } catch { /* navigazione privata */ }
  scena?.etichette(nomi());
}
const nomi = () => ID.map(id => $(`nav a[href="#${id}"]`).innerText.trim());

let timer;
function avviso(k) {
  const a = $('#avviso');
  a.textContent = TESTI[radice.lang][k];
  a.classList.add('su');
  clearTimeout(timer);
  timer = setTimeout(() => a.classList.remove('su'), 3200);
}

/* L'indirizzo e' l'unica fonte di verita': #orbit apre Orbit, vuoto mostra il sistema. */
function segui() {
  if (!scena) return;
  const id = ID.includes(location.hash.slice(1)) ? location.hash.slice(1) : null;
  if (id === attivo) return;
  if (!attivo) provenienza = document.activeElement;
  attivo = id;
  $$('article').forEach(a => a.classList.toggle('attivo', a.id === id));
  radice.classList.toggle('dentro', !!id);
  $('.comandi').hidden = !id;
  scena.vai(id);
  // dopo il salto all'ancora: prima il browser sposterebbe di nuovo il focus
  setTimeout(() => {
    if (id !== attivo) return;
    const f = id ? $(`#${id} h2`) : provenienza?.isConnected && provenienza !== document.body ? provenienza : $('#scena');
    f.focus({ preventScroll: true });
  }, 60);
}
function apri(id) {
  if (id) location.hash = id;
  else { history.pushState(null, '', location.pathname + location.search); segui(); }
}
function sposta(d) {
  const i = ID.indexOf(attivo);
  apri(ID[(i < 0 ? (d > 0 ? 0 : 3) : i + d + 4) % 4]);
}
function forno() { avviso(scena.pizza() ? 'pizza' : 'sole'); }

function statica() {
  scena?.ferma();
  scena = null;
  radice.classList.remove('tre-d', 'dentro', 'pronto');
  if (location.hash) $(location.hash)?.scrollIntoView();
}

lingua(radice.lang === 'it' ? 'it' : 'en');
$$('[data-lingua]').forEach(b => b.addEventListener('click', () => lingua(b.dataset.lingua, true)));

if (radice.classList.contains('tre-d')) {
  try {
    scena = await creaScena({ tela: $('#scena'), cartelli: $('#etichette'), id: ID, scegli: apri, forno, perso: statica });
    scena.etichette(nomi());
    radice.classList.add('pronto');
    segui();
    addEventListener('hashchange', segui);
    addEventListener('popstate', segui);
    $$('[data-vai]').forEach(b => b.addEventListener('click', () => +b.dataset.vai ? sposta(+b.dataset.vai) : apri(null)));
    $$('nav a').forEach((a, i) => ['pointerenter', 'focus'].forEach(e => a.addEventListener(e, () => scena?.indica(ID[i]))));
    $$('nav a').forEach(a => ['pointerleave', 'blur'].forEach(e => a.addEventListener(e, () => scena?.indica(null))));
    let battuti = '';
    addEventListener('keydown', e => {
      if (!scena || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === 'Escape' && attivo) apri(null);
      else if (e.key === 'ArrowRight') sposta(1);
      else if (e.key === 'ArrowLeft') sposta(-1);
      else if (e.key === '+' || e.key === '=') scena.zoom(.85);
      else if (e.key === '-') scena.zoom(1.18);
      else if (e.key.length === 1) {
        battuti = (battuti + e.key.toLowerCase()).slice(-5);
        if (battuti === 'pizza') forno();
      }
    });
  } catch (e) {
    console.warn('Vista 3D non disponibile, mostro la versione statica.', e);
    statica();
  }
}
