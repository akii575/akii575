// Prima del disegno della pagina: se WebGL c'e' si prepara la vista 3D, altrimenti resta la pagina statica.
(function () {
  var r = document.documentElement, q = new URLSearchParams(location.search), l;
  try { l = q.get('lang') || localStorage.getItem('lingua'); } catch (e) { l = q.get('lang'); }
  if (!l) l = /^it\b/i.test(navigator.language || '') ? 'it' : 'en'; // prima visita: lingua del browser
  if (l === 'it') r.lang = 'it';
  try {
    var c = document.createElement('canvas'), g = c.getContext('webgl2');
    if (g) {
      r.classList.add('tre-d');
      var x = g.getExtension('WEBGL_lose_context');
      if (x) x.loseContext();
    }
  } catch (e) { /* statica */ }
})();
