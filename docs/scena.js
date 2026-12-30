import * as T from './lib/three.js';

// ---------- sistema visivo: vedi design/SISTEMA.md ----------
const HEX = { notte: '#0A1F26', carta: '#EEF1E8', sole: '#F4B740', brace: '#F0532D', ghiaccio: '#9CCFCB' };
const C = Object.fromEntries(Object.entries(HEX).map(([k, v]) => [k, new T.Color(v)]));
const TAU = Math.PI * 2;
const R_SOLE = 2.6;
const morbido = t => t * t * t * (t * (t * 6 - 15) + 10);

function caso(seme) { // casuale ripetibile
  return () => { seme = (seme * 16807) % 2147483647; return seme / 2147483647; };
}
function tela(w, h, disegna) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  disegna(c.getContext('2d'), w, h);
  const t = new T.CanvasTexture(c);
  t.colorSpace = T.SRGBColorSpace;
  return t;
}
const std = (color, o = {}) => new T.MeshStandardMaterial({ color, roughness: .6, metalness: 0, ...o });

const RUMORE = `
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float ru(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),
 mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){return .5*ru(p)+.27*ru(p*2.1)+.15*ru(p*4.3)+.08*ru(p*8.7);}`;

// ---------- nucleo ----------
function creaSole(seg) {
  const u = { t: { value: 0 }, pizza: { value: 0 }, sole: { value: C.sole }, brace: { value: C.brace }, carta: { value: C.carta }, notte: { value: C.notte }, gh: { value: C.ghiaccio } };
  const m = new T.Mesh(new T.SphereGeometry(R_SOLE, seg, seg), new T.ShaderMaterial({
    uniforms: u,
    vertexShader: `varying vec3 p,n,v;void main(){p=normalize(position);n=normalize(normalMatrix*normal);vec4 w=modelViewMatrix*vec4(position,1.);v=normalize(-w.xyz);gl_Position=projectionMatrix*w;}`,
    fragmentShader: `uniform float t,pizza;uniform vec3 sole,brace,carta,notte,gh;varying vec3 p,n,v;${RUMORE}
void main(){
 float f=max(dot(normalize(n),normalize(v)),0.);
 vec3 q=vec3(p.x*2.2,p.y*8.,p.z*2.2);
 float a=fbm(q+vec3(t*.05,0.,t*.03)+ru(p*4.+t*.04)*1.2);
 vec3 c=mix(sole,brace,smoothstep(.52,.8,a)*.75);
 float luce=max(dot(normalize(n),normalize(vec3(-.4,.55,.75))),0.);
 c=mix(c,carta,pow(luce,5.)*.38);
 c=mix(c,brace,pow(1.-f,2.)*.95);
 vec3 pz=c;
 if(pizza>.001){float z=fbm(p*3.2+7.);
 pz=mix(brace,brace*.72,fbm(p*9.));
 pz=mix(pz,carta,smoothstep(.5,.56,z));
 pz=mix(pz,sole,smoothstep(.5,.56,z)*smoothstep(.45,.75,fbm(p*12.))*.7);
 pz=mix(pz,mix(gh,notte,.62),smoothstep(.69,.71,ru(p*3.6+20.)));
 pz=mix(pz,mix(sole,brace,fbm(p*6.)*.8),smoothstep(.42,.3,f));
 pz*=.72+.42*luce;}
 gl_FragColor=vec4(mix(c,pz,smoothstep(0.,1.,clamp(pizza*2.-(p.y*.5+.5),0.,1.))),1.);
 #include <colorspace_fragment>
}`,
  }));
  const alone = new T.Sprite(new T.SpriteMaterial({
    depthWrite: false, transparent: true, blending: T.AdditiveBlending, opacity: .6,
    map: tela(256, 256, (g, w) => {
      const q = g.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2);
      [[0, 1], [.38, .9], [.46, .42], [.62, .16], [.8, .05], [1, 0]].forEach(([s, a]) => q.addColorStop(s, `rgba(${s < .45 ? '244,183,64' : '240,120,50'},${a})`));
      g.fillStyle = q; g.fillRect(0, 0, w, w);
    }),
  }));
  alone.scale.setScalar(R_SOLE * 5);
  m.add(alone);
  return { m, u, alone };
}

// ---------- il nome che attraversa il sole ----------
function creaNome() {
  const u = { map: { value: null }, r: { value: R_SOLE }, a: { value: 1 }, carta: { value: C.carta }, notte: { value: C.notte } };
  const m = new T.Mesh(new T.PlaneGeometry(1, 1), new T.ShaderMaterial({
    uniforms: u, transparent: true, depthWrite: false,
    vertexShader: `varying vec2 q;varying vec3 w;void main(){q=uv;vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}`,
    fragmentShader: `uniform sampler2D map;uniform float r,a;uniform vec3 carta,notte;varying vec2 q;varying vec3 w;
void main(){float k=texture2D(map,q).a*a;if(k<.01)discard;
 vec3 d=normalize(w-cameraPosition);float l=length(cross(d,cameraPosition));float e=fwidth(l);
 gl_FragColor=vec4(mix(notte,carta,smoothstep(r-e,r+e,l)),k);
 #include <colorspace_fragment>
}`,
  }));
  let righe = 0;
  return {
    m, u,
    adatta(n) {
      if (n === righe) return;
      righe = n;
      u.map.value?.dispose();
      const testo = n === 1 ? ['Mattia Apicella'] : ['Mattia', 'Apicella'];
      const W = n === 1 ? 2048 : 1024, H = n === 1 ? 480 : 920;
      u.map.value = tela(W, H, g => {
        g.fillStyle = '#fff'; g.textAlign = 'center';
        let y = 0, cima = 0;
        const giu = [];
        testo.forEach(s => {
          g.font = '850 100px "Big Shoulders"';
          const px = 100 * (W * .97) / g.measureText(s).width;
          g.font = `850 ${px}px "Big Shoulders"`;
          y += px * (n === 1 ? .9 : y ? .83 : .82);
          cima ||= y - px * .72;
          giu.push([s, y, g.font]);
        });
        const su = H / 2 - (cima + y) / 2; // centro ottico sul centro del sole
        giu.forEach(([s, yy, f]) => { g.font = f; g.fillText(s, W / 2, yy + su); });
      });
      const w = n === 1 ? 14.6 : 7.9;
      m.scale.set(w, w * H / W, 1);
    },
  };
}

// ---------- pianeti: ognuno con forma, materiale e movimento propri ----------
function pianetaOrbit(R, seg) {
  const g = new T.Group();
  const nucleo = new T.Mesh(new T.SphereGeometry(R * .24, 32, 24), std(C.sole, { emissive: C.brace, emissiveIntensity: .7 }));
  g.add(nucleo);
  const anelli = [[.84, .4, C.carta], [.67, 1.5, C.sole], [.49, 2.6, C.brace]].map(([q, a, col], i) => {
    const asse = new T.Group(), giro = new T.Group();
    asse.rotation.set(a, 0, a * .8);
    const mat = std(col, { emissive: col, emissiveIntensity: .45, roughness: .35 });
    giro.add(new T.Mesh(new T.TorusGeometry(R * q, R * .015, 8, seg * 2), mat));
    const perla = new T.Mesh(new T.SphereGeometry(R * .055, 16, 12), mat);
    perla.position.x = R * q;
    giro.add(perla);
    asse.add(giro); g.add(asse);
    return { giro, perla, r: R * q, v: [.32, -.42, .56][i] };
  });
  g.add(new T.Mesh(new T.SphereGeometry(R, seg, seg), new T.ShaderMaterial({
    transparent: true, depthWrite: false,
    uniforms: { gh: { value: C.ghiaccio }, carta: { value: C.carta }, notte: { value: C.notte } },
    vertexShader: `varying vec3 n,v;void main(){n=normalize(normalMatrix*normal);vec4 w=modelViewMatrix*vec4(position,1.);v=normalize(-w.xyz);gl_Position=projectionMatrix*w;}`,
    fragmentShader: `uniform vec3 gh,carta,notte;varying vec3 n,v;void main(){
 vec3 N=normalize(n);float f=pow(1.-max(dot(N,normalize(v)),0.),2.2);
 float s=smoothstep(.84,.97,dot(N,normalize(vec3(-.52,.6,.62))));
 float b=smoothstep(.9,1.,dot(N,normalize(vec3(.6,-.62,.45))))*.35;
 gl_FragColor=vec4(mix(mix(notte,gh,.25+f),carta,max(s*.8,b)),clamp(.16+f*.85+s*.5+b,0.,1.));
 #include <colorspace_fragment>
}`,
  })));
  return { g, muovi(t) {
    anelli.forEach(a => { a.giro.rotation.x = t * a.v; const k = t * a.v * 1.7; a.perla.position.set(Math.cos(k) * a.r, Math.sin(k) * a.r, 0); });
    nucleo.scale.setScalar(1 + .06 * Math.sin(t * .8));
  } };
}

function pianetaMonitor(R, seg) {
  const g = new T.Group(), N = 8, H = 2 / N, r = caso(77);
  const metallo = std(C.ghiaccio, { roughness: .42, metalness: .25 });
  const dischi = [];
  for (let i = 0; i < N; i++) {
    const y = -1 + (i + .5) * H, q = Math.sqrt(1 - y * y) * R;
    const riga = tela(1024, 64, (c, w, h) => {
      c.fillStyle = HEX.notte; c.fillRect(0, 0, w, h);
      c.fillStyle = [HEX.ghiaccio, HEX.carta, HEX.sole][i % 3];
      for (let x = 14; x < w - 60;) { const l = [16, 16, 34, 52, 84][Math.floor(r() * 5)]; c.fillRect(x, 22, l, 22); x += l + [12, 12, 12, 40][Math.floor(r() * 4)]; }
    });
    const lato = std('#ffffff', { map: riga, emissive: '#ffffff', emissiveMap: riga, emissiveIntensity: .55, roughness: .85 });
    const d = new T.Mesh(new T.CylinderGeometry(q, q, H * R * .84, seg), [lato, metallo, metallo]);
    d.position.y = y * R;
    d.userData.v = (i % 2 ? -1 : 1) * (.16 + r() * .22);
    g.add(d); dischi.push(d);
  }
  const cursore = new T.Mesh(new T.BoxGeometry(R * .2, R * .05, R * .1), std(C.brace, { emissive: C.brace, emissiveIntensity: .9 }));
  cursore.position.y = R * 1.01;
  g.add(cursore);
  g.rotation.set(.12, 0, -.14);
  return { g, muovi(t) { dischi.forEach(d => { d.rotation.y = t * d.userData.v; }); cursore.visible = t % 1.6 < 1; } };
}

class Fascia extends T.Curve { // filo avvolto a spirale su una sfera
  constructor(r, n, giri, amp) { super(); Object.assign(this, { r, giri, amp }); this.n = n.clone().normalize(); this.u = new T.Vector3(.3, 1, .2).cross(this.n).normalize(); this.w = this.n.clone().cross(this.u); }
  getPoint(t, o = new T.Vector3()) {
    const h = (t * 2 - 1) * this.amp, a = t * this.giri * TAU, q = Math.sqrt(1 - h * h);
    return o.copy(this.n).multiplyScalar(h).addScaledVector(this.u, q * Math.cos(a)).addScaledVector(this.w, q * Math.sin(a)).multiplyScalar(this.r);
  }
}
function pianetaNegozio(R, seg) {
  const g = new T.Group(), palla = new T.Group(), f = R * .042, passi = seg > 40 ? 44 : 30;
  const trama = tela(32, 32, (c, w) => {
    c.fillStyle = '#fff'; c.fillRect(0, 0, w, w); c.strokeStyle = 'rgba(10,31,38,.3)'; c.lineWidth = 6;
    for (const x of [-32, 0, 32]) { c.beginPath(); c.moveTo(x, 32); c.lineTo(x + 32, 0); c.stroke(); }
  });
  trama.wrapS = trama.wrapT = T.RepeatWrapping;
  palla.add(new T.Mesh(new T.SphereGeometry(R * .93, 32, 24), std(C.notte)));
  [[[0, 1, .1], .93, C.sole], [[1, .1, .2], .8, C.ghiaccio], [[.5, .8, -.6], .5, C.carta], [[-.7, .6, .5], .36, C.sole], [[.25, .55, .9], .26, C.brace]].forEach(([n, amp, col], i) => {
    const giri = Math.round(2 * amp * R / (f * 2.02));
    const m = trama.clone(); m.repeat.set(giri * 34, 1);
    palla.add(new T.Mesh(new T.TubeGeometry(new Fascia(R * (.93 + i * .022), new T.Vector3(...n), giri, amp), giri * passi, f, 6), std(col, { map: m, roughness: .95 })));
  });
  const coda = new T.Group();
  coda.add(new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3([[.2, -.98, .3], [.8, -1.12, .4], [1.35, -.8, .25], [1.8, -1.05, 0], [2.3, -.75, -.2]].map(p => new T.Vector3(...p).multiplyScalar(R))), 60, f, 8), std(C.sole, { roughness: .95 })));
  const punta = new T.Mesh(new T.SphereGeometry(f, 10, 8), std(C.sole, { roughness: .95 })); punta.position.set(2.3 * R, -.75 * R, -.2 * R); coda.add(punta);
  g.add(palla, coda);
  return { g, muovi(t) { palla.rotation.set(t * .1, t * .17, 0); coda.rotation.set(.08 * Math.sin(t * .7), .12 * Math.sin(t * .5), .05 * Math.sin(t)); } };
}

function pianetaPizzeria(R, seg) {
  const g = new T.Group(), r = caso(31), A = 1.75, da = 4.0;
  const crosta = tela(1024, 512, (c, w, h) => {
    c.fillStyle = HEX.brace; c.fillRect(0, 0, w, h);
    const macchia = (col, a, n, k) => {
      for (let i = 0; i < n; i++) {
        const x = r() * w, y = h * (.06 + r() * .88), s = (k * (.3 + r())), f = 1 / Math.max(.3, Math.sin(Math.PI * y / h));
        for (const dx of [-w, 0, w]) { c.globalAlpha = a * (.5 + r() * .5); c.fillStyle = col; c.beginPath(); c.ellipse(x + dx, y, s * f, s, 0, 0, TAU); c.fill(); }
      }
    };
    macchia(HEX.sole, .2, 260, 46); macchia(HEX.notte, .3, 110, 12); macchia(HEX.carta, .3, 46, 10); macchia(HEX.notte, .22, 260, 4);
  });
  const strati = tela(512, 512, (c, w) => {
    [[1, HEX.notte], [.975, HEX.sole], [.8, HEX.carta], [.73, HEX.brace], [.36, HEX.sole]].forEach(([q, col]) => { c.fillStyle = col; c.beginPath(); c.arc(w / 2, w / 2, q * w / 2, 0, TAU); c.fill(); });
    for (let i = 0; i < 900; i++) { c.globalAlpha = .1; c.fillStyle = i % 2 ? HEX.notte : HEX.carta; c.beginPath(); c.arc(r() * w, r() * w, 1 + r() * 4, 0, TAU); c.fill(); }
  });
  const mCrosta = std('#ffffff', { map: crosta, roughness: .85, bumpMap: crosta, bumpScale: 2 });
  const mStrati = std('#ffffff', { map: strati, roughness: .7, side: T.DoubleSide, emissive: '#ffffff', emissiveMap: strati, emissiveIntensity: .22 });
  const faccia = phi => { const m = new T.Mesh(new T.CircleGeometry(R, seg, -Math.PI / 2, Math.PI), mStrati); m.rotation.y = Math.PI + phi; return m; };
  const spicchio = (a, l) => { const s = new T.Group(); s.add(new T.Mesh(new T.SphereGeometry(R, seg, seg, a, l), mCrosta), faccia(a), faccia(a + l)); return s; };
  const corpo = spicchio(da + A, TAU - A), fetta = spicchio(da, A);
  const via = new T.Vector3(-Math.cos(da + A / 2), 0, Math.sin(da + A / 2)), lato = new T.Vector3(0, 1, 0).cross(via);
  g.add(corpo, fetta);
  g.rotation.z = -.22;
  return { g, guarda: Math.atan2(via.x, via.z), muovi(t) { // la fetta scivola di lato e mostra gli strati
    const k = 1.12 + .14 * Math.sin(t * .45);
    fetta.position.copy(via).multiplyScalar(R * .3).addScaledVector(lato, R * k); fetta.position.y = R * .14; fetta.rotation.y = -1.05; } };
}

function creaSatellite(k, tinta) {
  const g = new T.Group(), pann = std(C.ghiaccio, { roughness: .35, metalness: .3, emissive: C.ghiaccio, emissiveIntensity: .12 });
  g.add(new T.Mesh(new T.BoxGeometry(.9, 1.2, .9), std(C.carta, { emissive: C.carta, emissiveIntensity: .15 })));
  for (const s of [-1, 1]) for (let i = 0; i < 3; i++) { const p = new T.Mesh(new T.BoxGeometry(.72, .95, .06), pann); p.position.x = s * (1 + i * .78); g.add(p); }
  const asta = new T.Mesh(new T.CylinderGeometry(.05, .05, 1, 6), std(C.carta)); asta.position.y = 1;
  const luce = new T.Mesh(new T.SphereGeometry(.2, 10, 8), std(tinta, { emissive: tinta, emissiveIntensity: 1 })); luce.position.y = 1.55;
  g.add(asta, luce);
  g.scale.setScalar(k);
  return g;
}

function cerchio(r, n = 180) {
  const p = [];
  for (let i = 0; i < n; i++) p.push(Math.cos(i / n * TAU) * r, 0, Math.sin(i / n * TAU) * r);
  return new T.BufferGeometry().setAttribute('position', new T.Float32BufferAttribute(p, 3));
}

// ---------- scena ----------
export async function creaScena({ tela: canvas, cartelli, id: ID, scegli, forno, perso }) {
  await document.fonts.load('850 100px "Big Shoulders"', 'Mattia Apicella');
  const leggero = matchMedia('(pointer:coarse)').matches || innerWidth < 760;
  const fermo = matchMedia('(prefers-reduced-motion:reduce)');
  const seg = leggero ? 36 : 64;
  const render = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  let densita = Math.min(devicePixelRatio, leggero ? 1.5 : 2);
  render.setPixelRatio(densita);
  render.setClearColor(C.notte);
  const mondo = new T.Scene(), sistema = new T.Group(), cam = new T.PerspectiveCamera(26, 1, .1, 400);
  mondo.add(sistema);

  const centro = new T.PointLight('#ffffff', 2.6, 0, 0);
  sistema.add(centro, new T.HemisphereLight(C.ghiaccio, C.brace, 1));
  const ripieno = new T.DirectionalLight('#ffffff', 1.9);
  ripieno.position.set(-.5, .7, 1);
  cam.add(ripieno, ripieno.target); ripieno.target.position.set(0, 0, -1);
  mondo.add(cam);

  // stelle su tre distanze: la profondita' nasce dalla parallasse
  const r = caso(9);
  const cieli = [[leggero ? 120 : 260, 150, .5], [leggero ? 60 : 120, 90, .5], [leggero ? 18 : 36, 55, .5]].map(([n, d, s]) => {
    const p = [];
    for (let i = 0; i < n; i++) { const z = r() * 2 - 1, a = r() * TAU, q = Math.sqrt(1 - z * z), k = d * (.8 + r() * .4); p.push(q * Math.cos(a) * k, z * k, q * Math.sin(a) * k); }
    const m = new T.Points(new T.BufferGeometry().setAttribute('position', new T.Float32BufferAttribute(p, 3)),
      new T.PointsMaterial({ color: C.carta, size: s, transparent: true, opacity: .75, depthWrite: false, map: tela(32, 32, (g, w) => { g.fillStyle = '#fff'; g.beginPath(); g.arc(w / 2, w / 2, w / 2 - 2, 0, TAU); g.fill(); }) }));
    mondo.add(m);
    return m;
  });

  const sole = creaSole(seg), nome = creaNome();
  sistema.add(sole.m);
  mondo.add(nome.m);

  const linea = new T.LineBasicMaterial({ color: C.ghiaccio, transparent: true, opacity: .24 });
  const piatto = new T.Group();
  piatto.rotation.z = .1;
  sistema.add(piatto);
  const fatti = {
    pizzeria: [4.9, .74, pianetaPizzeria, 18, 1.2, 3.9], store: [6.35, .92, pianetaNegozio, 25, 2.2, 4.25], monitor: [7.8, .86, pianetaMonitor, 34, 5.3, 4.6], orbit: [9.3, .95, pianetaOrbit, 45, 4.15, 4.9],
  };
  const pianeti = {}, bersagli = [];
  for (const [id, [dist, R, crea, periodo, fase, stretta]] of Object.entries(fatti)) {
    const p = crea(R, seg), g = new T.Group();
    const luna = creaSatellite(R * .1, C.brace), giro = new T.Group();
    giro.rotation.set(.35, 0, .3); luna.position.x = R * 1.75; giro.add(luna);
    g.add(p.g, giro);
    const hit = new T.Mesh(new T.SphereGeometry(R * (leggero ? 1.7 : 1.3), 12, 8));
    hit.visible = false; hit.userData.id = id;
    g.add(hit); bersagli.push(hit);
    const anello = new T.LineLoop(cerchio(1), linea);
    piatto.add(anello, g);
    const e = document.createElement('span');
    e.dataset.id = id;
    cartelli.append(e);
    pianeti[id] = { ...p, corpo: g, giro, luna, dist, stretta, anello, R, periodo, fase, e, s: 1, pos: new T.Vector3() };
  }
  // agenti attorno al nucleo
  const agenti = [[3.7, .9, .3, 12, 0], [4.05, -1.05, -.4, 16, 2.4]].map(([d, x, z, periodo, fase]) => {
    const asse = new T.Group(), perno = new T.Group(), s = creaSatellite(.13, C.brace);
    asse.rotation.set(x, 0, z); s.position.x = d; perno.add(s); asse.add(perno);
    sistema.add(asse);
    return { perno, s, periodo, fase };
  });

  const nucleoHit = sole.m;
  const ctrl = new T.OrbitControls(cam, canvas);
  Object.assign(ctrl, { enableDamping: true, dampingFactor: .06, enablePan: false, rotateSpeed: .55, minPolarAngle: .25, maxPolarAngle: 2.6 });

  let W = 1, H = 1, verticale = false, dove = null, viaggio = null, sopra = null, spinto = null, caldo = 0, voglia = 0;
  const sposto = new T.Vector2(), spostoA = new T.Vector2(), mira = new T.Vector2(), mouse = new T.Vector2();
  let testi = [];
  const casa = new T.Vector3(), v1 = new T.Vector3(), v2 = new T.Vector3(), su = new T.Vector3(0, 1, 0);

  function misura() {
    W = innerWidth; H = innerHeight; verticale = W / H < 1;
    render.setSize(W, H, false);
    cam.aspect = W / H;
    nome.adatta(verticale ? 2 : 1);
    // in verticale le orbite si stringono ai lati, cosi' i pianeti restano nello schermo
    for (const id of ID) { const p = pianeti[id]; p.anello.scale.set(verticale ? p.stretta : p.dist, 1, p.dist); }
    const largo = verticale ? 12.2 : 21.2, tan = Math.tan(cam.fov * Math.PI / 360);
    const d = Math.max(largo / 2 / (tan * cam.aspect), (verticale ? 15 : 12.4) / 2 / tan);
    casa.set(0, Math.sin(verticale ? .5 : .34), Math.cos(verticale ? .5 : .34)).multiplyScalar(d);
    limiti();
    bersaglioSposto();
    if (!dove && !viaggio) cam.position.copy(casa);
    if (dove && !viaggio) parti(dove, 0);
    cam.updateProjectionMatrix();
    testi = ['header', 'nav', '.aiuto', '.lingua'].map(s => document.querySelector(s).getBoundingClientRect());
  }
  function limiti() {
    const p = dove && pianeti[dove];
    ctrl.minDistance = p ? p.R * 2.6 : R_SOLE * 2.6;
    ctrl.maxDistance = p ? p.R * 20 : casa.length() * 1.7;
  }
  function bersaglioSposto() {
    if (dove) spostoA.set(verticale ? 0 : -.2, verticale ? .27 : 0);
    else spostoA.set(0, verticale ? .13 : .085);
  }
  function arrivo(id, o) { // punto di vista: di lato, con la luce del sole addosso al pianeta
    if (!id) return o.copy(casa);
    const p = pianeti[id];
    p.corpo.getWorldPosition(p.pos);
    v2.copy(p.pos).normalize();
    const fianco = verticale && id === 'pizzeria'; // in verticale e' vicina al sole: vista di fianco, cosi' il sole resta fuori
    o.crossVectors(su, v2).normalize().multiplyScalar(fianco ? .94 : .72).addScaledVector(v2, fianco ? -.1 : -.62).addScaledVector(su, .34).normalize();
    return o.multiplyScalar(p.R * (verticale ? 14.5 : 8.6)).add(p.pos);
  }
  function parti(id, durata = 2.1) {
    viaggio = { id, t: 0, durata: fermo.matches ? 0 : durata, da: cam.position.clone(), daMira: ctrl.target.clone(), s: sposto.clone() };
    ctrl.enabled = false;
  }

  // ---------- puntatore ----------
  const raggio = new T.Raycaster();
  function colpito(x, y) {
    mira.set(x / W * 2 - 1, 1 - y / H * 2);
    raggio.setFromCamera(mira, cam);
    const h = raggio.intersectObjects([...bersagli, nucleoHit], false)[0];
    return h ? h.object.userData.id || 'nucleo' : null;
  }
  let tocchi = 0, ultimo = 0;
  canvas.addEventListener('pointerdown', e => { spinto = { x: e.clientX, y: e.clientY, t: e.timeStamp }; });
  canvas.addEventListener('pointerup', e => {
    const s = spinto; spinto = null;
    if (!s || !e.isPrimary || Math.hypot(e.clientX - s.x, e.clientY - s.y) > 8 || e.timeStamp - s.t > 600) return;
    const c = colpito(e.clientX, e.clientY);
    if (c && c !== 'nucleo') { if (c !== dove) scegli(c); }
    else if (c === 'nucleo' && !dove) {
      tocchi = e.timeStamp - ultimo < 700 ? tocchi + 1 : 1; ultimo = e.timeStamp;
      if (tocchi === 5) { tocchi = 0; forno(); }
    }
  });
  addEventListener('pointermove', e => {
    mouse.set(e.clientX / W * 2 - 1, e.clientY / H * 2 - 1);
    if (e.target === canvas && e.pointerType === 'mouse' && !spinto && !dove) { const c = colpito(e.clientX, e.clientY); sopra = c === 'nucleo' ? null : c; canvas.classList.toggle('sopra', !!sopra); }
  });
  canvas.addEventListener('pointerleave', () => { sopra = null; canvas.classList.remove('sopra'); });
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); render.setAnimationLoop(null); perso(); });
  addEventListener('resize', misura);

  // ---------- ciclo ----------
  let t = 0, orbita = 0, prima = 0, lenti = 0, visti = 0;
  function passo(ora) {
    const vero = (ora - prima) / 1000 || 0, dt = Math.min(vero, .05); prima = ora;
    const vivo = !fermo.matches;
    if (vivo) { t += dt; if (!dove) orbita += dt; }
    // se il dispositivo fatica si abbassa la risoluzione
    if (vero < 2 && ++visti > 20) { lenti += vero > .03 ? 1 : -1; lenti = Math.max(0, lenti); if (lenti > 25 && densita > .7) { densita = Math.max(.65, densita * .8); render.setPixelRatio(densita); render.setSize(W, H, false); lenti = 0; } }

    for (const id of ID) {
      // in verticale stesso passo e un quarto di giro di distanza: i pianeti non si urtano
      const p = pianeti[id], a = verticale ? 1.1 + ID.indexOf(id) * TAU / 4 - orbita / 30 * TAU : p.fase - orbita / p.periodo * TAU;
      p.corpo.position.set(Math.cos(a) * (verticale ? p.stretta : p.dist), 0, Math.sin(a) * p.dist);
      p.muovi(t);
      p.giro.rotation.y = t * .35; p.luna.rotation.y = -t * .2;
      const via = dove && dove !== id; // dentro un pianeta gli altri si ritirano: non coprono la scena
      const s = via ? 0 : sopra === id ? 1.18 : 1;
      p.s += (s - p.s) * (vivo ? via ? .06 : .12 : 1);
      p.corpo.visible = p.s > .01;
      p.corpo.scale.setScalar(Math.max(p.s, .001));
    }
    agenti.forEach(a => { a.perno.rotation.y = a.fase + orbita / a.periodo * TAU; });
    sole.u.t.value = t;
    sole.m.rotation.y = t * .02;
    sole.alone.scale.setScalar(R_SOLE * (5 + .16 * Math.sin(t * .7)));
    caldo += (voglia - caldo) * (vivo ? .03 : 1);
    sole.u.pizza.value = caldo;
    if (vivo && !dove) { // il sistema si inclina verso il puntatore
      sistema.rotation.x += (mouse.y * .07 - sistema.rotation.x) * .04;
      sistema.rotation.z += (-mouse.x * .05 - sistema.rotation.z) * .04;
      cieli.forEach((c, i) => { c.rotation.y += (mouse.x * .02 * (i + 1) - c.rotation.y) * .04; c.rotation.x += (mouse.y * .02 * (i + 1) - c.rotation.x) * .04; });
    }
    mondo.updateMatrixWorld();
    const inViaggio = !!viaggio;
    if (viaggio) {
      viaggio.t = viaggio.durata ? Math.min(1, viaggio.t + Math.min(vero, .3) / viaggio.durata) : 1;
      const k = morbido(viaggio.t);
      arrivo(viaggio.id, v1);
      cam.position.lerpVectors(viaggio.da, v1, k);
      const l = cam.position.length(); // mai attraverso il sole
      if (l < R_SOLE * 1.7) cam.position.multiplyScalar(R_SOLE * 1.7 / Math.max(l, .001));
      v2.set(0, 0, 0); if (viaggio.id) v2.copy(pianeti[viaggio.id].pos);
      ctrl.target.lerpVectors(viaggio.daMira, v2, k);
      sposto.lerpVectors(viaggio.s, spostoA, k);
      cam.lookAt(ctrl.target);
      if (viaggio.t === 1) { viaggio = null; ctrl.enabled = true; limiti(); }
    } else { sposto.lerp(spostoA, .15); ctrl.update(); }
    cam.setViewOffset(W, H, sposto.x * W, sposto.y * H, W, H);
    cam.updateMatrixWorld();

    // il taglio della pizza resta rivolto a chi guarda, finche' non ci si entra
    if (dove !== 'pizzeria' || inViaggio) {
      const p = pianeti.pizzeria;
      p.corpo.getWorldPosition(p.pos);
      p.g.rotation.y = Math.atan2(cam.position.x - p.pos.x, cam.position.z - p.pos.z) - p.guarda - .18;
    }

    // il nome guarda sempre la camera, appena davanti al sole
    const u = nome.u.a, meta = dove ? 0 : 1;
    u.value += (meta - u.value) * (vivo ? .09 : 1);
    nome.m.visible = u.value > .02;
    v1.copy(cam.position).normalize();
    nome.m.position.copy(v1).multiplyScalar(R_SOLE * 1.03);
    nome.m.quaternion.copy(cam.quaternion);
    render.render(mondo, cam);
    scrivi();
    canvas.dataset.fermo = viaggio ? '' : '1';
  }
  function scrivi() {
    for (const id of ID) {
      const p = pianeti[id];
      p.corpo.getWorldPosition(p.pos);
      const lontano = cam.position.distanceTo(p.pos);
      // nascosta dal sole?
      v1.copy(p.pos).sub(cam.position).normalize();
      const lungo = -v1.dot(cam.position), scarto = v2.copy(cam.position).addScaledVector(v1, lungo).length();
      const coperto = lungo < lontano && scarto < R_SOLE + p.R * .3;
      v1.copy(p.pos).project(cam);
      const x = (v1.x + 1) / 2 * W, y = (1 - v1.y) / 2 * H;
      const px = p.R / lontano / Math.tan(cam.fov * Math.PI / 360) * H / 2;
      p.e.dataset.x = x.toFixed(1); p.e.dataset.y = y.toFixed(1); p.e.dataset.coperto = coperto ? 1 : 0;
      // dietro al sole il nome sta sopra il pianeta, davanti sta sotto: cosi' non finisce sulle lettere
      const ey = lontano > cam.position.length() ? y - px * 1.15 - 26 : y + px * 1.2 + 4, mezzo = p.e.offsetWidth / 2;
      const urta = testi.some(q => x + mezzo > q.left - 8 && x - mezzo < q.right + 8 && ey + 24 > q.top && ey < q.bottom) || x - mezzo < 0 || x + mezzo > W;
      p.e.style.transform = `translate(${x.toFixed(1)}px,${ey.toFixed(1)}px) translateX(-50%)`;
      p.e.style.opacity = dove || coperto || urta || !canvas.dataset.fermo ? 0 : 1;
      p.e.classList.toggle('sopra', sopra === id);
    }
  }

  misura();
  render.setAnimationLoop(passo);
  document.addEventListener('visibilitychange', () => render.setAnimationLoop(document.hidden || !canvas.isConnected ? null : passo));

  return {
    vai(id) { dove = id; sopra = null; canvas.classList.remove('sopra'); bersaglioSposto(); parti(id); },
    indica(id) { sopra = id; },
    zoom(k) { if (viaggio) return; v1.copy(cam.position).sub(ctrl.target); v1.setLength(Math.min(ctrl.maxDistance, Math.max(ctrl.minDistance, v1.length() * k))); cam.position.copy(ctrl.target).add(v1); },
    ferma() { render.setAnimationLoop(null); canvas.remove(); },
    pizza() { voglia = voglia ? 0 : 1; return !!voglia; },
    etichette(n) { ID.forEach((id, i) => { pianeti[id].e.textContent = n[i]; }); misura(); },
  };
}
