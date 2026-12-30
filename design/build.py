#!/usr/bin/env python3
"""Disegna gli SVG del profilo. Regole visive: design/SISTEMA.md

Uso:  pip install fonttools brotli && python3 design/build.py
Animazioni solo CSS (transform, opacity, stroke-dashoffset): cosi' prefers-reduced-motion
le puo' fermare. Con SMIL non sarebbe possibile.
"""
import math, random
from html import escape
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

# ---------- sistema ----------
NOTTE, CARTA, SOLE, BRACE, GHIACCIO = "#0A1F26", "#EEF1E8", "#F4B740", "#F0532D", "#9CCFCB"
SINE = "cubic-bezier(.364,0,.636,1)"
THEMES = {
    "dark": dict(bg=NOTTE, fg=CARTA, line=GHIACCIO, lo=.38, soft=.8, halo=.34),
    "light": dict(bg=CARTA, fg=NOTTE, line=NOTTE, lo=.32, soft=.82, halo=.42),
}
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif"
FONT = instantiateVariableFont(TTFont(ROOT / "docs/fonts/big-shoulders.woff2"), {"wght": 850})


def n(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def title(text, size, x=0, y=0, anchor="start", track=0):
    """Testo -> tracciato. Restituisce (d, larghezza)."""
    gs, cmap, k = FONT.getGlyphSet(), FONT.getBestCmap(), size / FONT["head"].unitsPerEm
    width = sum(gs[cmap[ord(c)]].width * k + track for c in text) - track
    cx = x - (width / 2 if anchor == "middle" else 0)
    pen = SVGPathPen(gs, ntos=lambda v: n(v))
    for c in text:
        g = gs[cmap[ord(c)]]
        g.draw(TransformPen(pen, (k, 0, 0, -k, cx, y)))
        cx += g.width * k + track
    return pen.getCommands(), width


BASE_CSS = f"""
text{{font-family:{SANS}}}
.o *,.a{{transform-box:view-box}}
.ox{{animation:ox var(--h) {SINE} infinite alternate}}
.oy{{animation:oy var(--h) {SINE} infinite alternate}}
.fr{{animation:fr var(--t) step-end infinite}}
.bk{{animation:bk var(--t) step-end infinite}}
.spin{{animation:spin var(--t) linear infinite}}
@keyframes ox{{from{{transform:translateX(var(--a))}}to{{transform:translateX(calc(-1*var(--a)))}}}}
@keyframes oy{{from{{transform:translateY(calc(-1*var(--b))) scale(var(--s0))}}to{{transform:translateY(var(--b)) scale(var(--s1))}}}}
@keyframes fr{{0%{{opacity:1}}50%,100%{{opacity:0}}}}
@keyframes bk{{0%{{opacity:0}}50%,100%{{opacity:1}}}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
"""
END_CSS = "@media (prefers-reduced-motion:reduce){*{animation-play-state:paused!important}}"


class Doc:
    def __init__(s, w, h, theme, label, desc):
        s.w, s.h, s.th, s.label, s.desc = w, h, THEMES[theme], label, desc
        s.theme, s.defs, s.css, s.body = theme, [], [], []
        s.uid = 0

    def id(s, p="i"):
        s.uid += 1
        return f"{p}{s.uid}"

    def add(s, *x):
        s.body += x

    def radial(s, stops, cx=.5, cy=.5, r=.5):
        i = s.id("g")
        st = "".join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a}"' if a != 1 else "") + "/>" for o, c, a in stops)
        s.defs.append(f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}">{st}</radialGradient>')
        return f"url(#{i})"

    def linear(s, stops, x1=0, y1=0, x2=1, y2=0):
        i = s.id("g")
        st = "".join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a}"' if a != 1 else "") + "/>" for o, c, a in stops)
        s.defs.append(f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{st}</linearGradient>')
        return f"url(#{i})"

    def clip(s, inner):
        i = s.id("c")
        s.defs.append(f'<clipPath id="{i}">{inner}</clipPath>')
        return f"url(#{i})"

    def save(s, name):
        frame = s.clip(f'<rect width="{s.w}" height="{s.h}" rx="10"/>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {s.h}" width="{s.w}" height="{s.h}" role="img" aria-labelledby="t d">\n'
               f'<title id="t">{escape(s.label)}</title>\n<desc id="d">{escape(s.desc)}</desc>\n'
               f'<style>{BASE_CSS}{"".join(s.css)}{END_CSS}</style>\n<defs>{"".join(s.defs)}</defs>\n'
               f'<g clip-path="{frame}">\n' + "\n".join(s.body) + "\n</g>\n</svg>\n")
        (OUT / name).write_text(svg)
        print(f"{name:34}{len(svg)/1024:7.1f} KB")


# ---------- spazio ----------
def space(d, lx, ly, seed=7, count=70, quiet=None):
    """Fondo, luce del nucleo e tre strati di stelle a velocita' diverse (parallasse)."""
    t = d.th
    d.add(f'<rect width="{d.w}" height="{d.h}" fill="{t["bg"]}"/>')
    glow = d.radial([(0, SOLE, t["halo"] * .6), (.45, SOLE, t["halo"] * .16), (1, SOLE, 0)])
    R = max(d.w, d.h) * .62
    d.add(f'<circle cx="{n(lx)}" cy="{n(ly)}" r="{n(R)}" fill="{glow}"/>')
    if quiet:  # niente stelle dietro al testo
        x, y, w, h = quiet
        sky = d.clip(f'<path clip-rule="evenodd" d="M0 0H{d.w}V{d.h}H0ZM{x} {y}h{w}v{h}h{-w}Z"/>')
        d.add(f'<g clip-path="{sky}">')
    rnd = random.Random(seed)
    for k, (dur, r, op) in enumerate([(420, .7, .45), (280, 1, .6), (180, 1.5, .8)]):
        dots = ""
        for _ in range(count // (k + 1)):
            x, y = rnd.uniform(0, d.w), rnd.uniform(0, d.h)
            for dx in (0, d.w):
                dots += f"M{n(x+dx)} {n(y)}h0"
        d.add(f'<path class="a drift" style="--w:-{d.w}px;--t:{dur}s" d="{dots}" stroke="{t["fg"]}" stroke-width="{r*1.5}" stroke-linecap="round" opacity="{op if d.theme=="dark" else op*.6:.2f}"/>')
    if quiet:
        d.add("</g>")
    d.css.append(".drift{animation:drift var(--t) linear infinite}@keyframes drift{to{transform:translateX(var(--w))}}")


def orbiter(d, cx, cy, a, b, tilt, T, th0, content, k=.22, shade=0):
    """Corpo su orbita circolare vista in prospettiva. Ritorna (dietro, davanti).
    x = a cos, y = b sin: due oscillazioni sinusoidali sfasate di un quarto di giro."""
    p = th0 / 360
    x, y = a * math.cos(math.radians(th0)), b * math.sin(math.radians(th0))
    s = 1 + k * math.sin(math.radians(th0))
    front = math.sin(math.radians(th0)) > 0

    def layer(cls, vis):
        return (f'<g class="o"><g transform="translate({n(cx)} {n(cy)}) rotate({tilt})">'
                f'<g class="{cls}" opacity="{int(vis)}" style="--t:{T}s;animation-delay:{n(-p*T)}s">'
                f'<g class="ox" style="--a:{n(a)}px;--h:{T/2}s;animation-delay:{n(-p*T)}s;transform:translateX({n(x)}px)">'
                f'<g class="oy" style="--b:{n(b)}px;--s0:{n(1-k)};--s1:{n(1+k)};--h:{T/2}s;animation-delay:{n(-(p+.25)*T)}s;transform:translateY({n(y)}px) scale({n(s)})">'
                f'<g transform="rotate({-tilt})">{content}</g></g></g></g></g></g>')
    return layer("bk", not front), layer("fr", front)


def orbit_line(d, cx, cy, a, b, tilt, half, w=1, op=None, ticks=False):
    t = d.th
    sw = 1 if half == "front" else 0
    path = f"M{n(-a)} 0A{n(a)} {n(b)} 0 0 {0 if sw else 1} {n(a)} 0"
    op = op if op is not None else t["lo"]
    out = f'<path d="{path}" fill="none" stroke="{t["line"]}" stroke-width="{w}" opacity="{n(op * (1.5 if sw else .8))}"/>'
    if ticks:
        q = ""
        for i in range(0, 180, 5):
            th = math.radians(i + (0 if sw else 180))
            L = 1.04
            c, s_ = math.cos(th), math.sin(th)
            q += f"M{n(a*c)} {n(b*s_)}L{n(a*L*c)} {n(b*L*s_)}"
        q += f"M{n(-a*1.04)} 0A{n(a*1.04)} {n(b*1.04)} 0 0 {0 if sw else 1} {n(a*1.04)} 0"
        out += f'<path d="{q}" fill="none" stroke="{t["line"]}" stroke-width="1" opacity="{n(op * (1.4 if sw else .7))}"/>'
    return f'<g transform="translate({n(cx)} {n(cy)}) rotate({tilt})">{out}</g>'


def satellite(d, r, tint=BRACE):
    """Agente AI: corpo, due pannelli, antenna."""
    p = f'<g transform="scale({n(r/10)})">'
    for sx in (-1, 1):
        x = 5 if sx > 0 else -17
        p += (f'<rect x="{x}" y="-4.5" width="12" height="9" fill="{GHIACCIO}" stroke="{NOTTE}" stroke-width="1"/>'
              f'<path d="M{x+4} -4.5v9M{x+8} -4.5v9M{x} 0h12" stroke="{NOTTE}" stroke-width=".7"/>')
    p += (f'<path d="M0 -6V-11" stroke="{d.th["fg"]}" stroke-width="1.2"/><circle cy="-12" r="1.8" fill="{tint}"/>'
          f'<rect x="-4.5" y="-6" width="9" height="12" rx="2" fill="{CARTA}" stroke="{NOTTE}" stroke-width="1"/>'
          f'<rect x="-2.3" y="-3.4" width="4.6" height="3" fill="{tint}"/></g>')
    return p


# ---------- pianeti: tutti a raggio R, centrati in 0,0 ----------
def shade_for(d, R, lx=-.35, ly=-.4, dark=.78, r=None):
    g = d.radial([(0, NOTTE, 0), (.5, NOTTE, .06), (.78, NOTTE, dark * .5), (1, NOTTE, dark)], .5 + lx / 2, .5 + ly / 2, .82)
    return f'<circle r="{n(r or R)}" fill="{g}"/>'


def p_orbit(d, R, big=False):
    """ORBIT - sfera di vetro con tre anelli (vita, progetti, agenti) attorno a un nucleo."""
    glass = d.radial([(0, GHIACCIO, .1), (.62, GHIACCIO, .2), (.88, GHIACCIO, .55), (1, GHIACCIO, .95)])
    back = d.radial([(0, NOTTE, .72), (1, NOTTE, .95)])
    core = d.radial([(0, CARTA, 1), (.35, SOLE, 1), (1, BRACE, 1)], .4, .38, .62)
    halo = d.radial([(0, SOLE, .75), (1, SOLE, 0)])
    o = f'<circle r="{R}" fill="{back}"/><circle r="{n(R*.62)}" fill="{halo}"/>'
    rings = [(.86, 14, 20, 0, CARTA), (.68, -48, 15, 5, SOLE), (.5, 72, 11, 3, BRACE)]
    front = ""
    for q, rot, T, off, col in rings:
        rr, w = q * R, max(1.2, R * .022)
        ph = off / T
        c0 = math.cos(math.pi * 2 * ph)
        st = f"--h:{T/2}s;animation-delay:{n(-ph*T)}s"
        o += (f'<g transform="rotate({rot})"><circle class="flip" style="{st};transform:scaleX({n(c0)})" r="{n(rr)}" fill="none" stroke="{col}" stroke-width="{n(w)}" vector-effect="non-scaling-stroke"/>'
              f'</g>')
        bx, by = rr * .8, rr * -.6
        front += (f'<g transform="rotate({rot}) translate(0 {n(by)})"><circle class="ox" style="--a:{n(bx)}px;{st};transform:translateX({n(bx*c0)}px)" r="{n(max(1.8,R*.052))}" fill="{col}"/></g>')
    o += f'<circle class="a pulse" r="{n(R*.24)}" fill="{core}"/>' + front
    o += f'<circle r="{R}" fill="{glass}"/>'
    # riflessi: finestra di luce in alto a sinistra, rimbalzo in basso a destra
    shine = d.linear([(0, CARTA, .85), (1, CARTA, .04)], 0, 0, .8, 1)
    warm = d.radial([(0, SOLE, .5), (1, SOLE, 0)], .5, .5, .5)
    o += (f'<ellipse transform="rotate(-42) translate(0 {n(-.6*R)})" rx="{n(.5*R)}" ry="{n(.24*R)}" fill="{shine}"/>'
          f'<ellipse transform="rotate(135) translate(0 {n(-.8*R)})" rx="{n(.5*R)}" ry="{n(.14*R)}" fill="{warm}"/>')
    d.css.append(f".flip{{animation:flip var(--h) {SINE} infinite alternate}}@keyframes flip{{from{{transform:scaleX(1)}}to{{transform:scaleX(-1)}}}}"
                 f".pulse{{animation:pulse 4s {SINE} infinite alternate}}@keyframes pulse{{to{{transform:scale(1.12)}}}}")
    return o


def p_monitor(d, R, big=False):
    """AGENT MONITOR - sfera affettata in dischi: ogni disco e' una riga di terminale che scorre."""
    o = ""
    N, gap, k = 8 if big else 6, .045, .2
    H = 2 / N
    side = d.linear([(0, NOTTE, 1), (.3, GHIACCIO, .5), (.45, GHIACCIO, .34), (1, NOTTE, 1)])
    rnd = random.Random(4)
    for i in reversed(range(N)):
        y0, y1 = -1 + i * H + gap / 2, -1 + (i + 1) * H - gap / 2
        r = math.sqrt(1 - ((y0 + y1) / 2) ** 2) * R
        ry, a, b = r * k, y0 * R, y1 * R
        band = f"M{n(-r)} {n(a)}V{n(b)}A{n(r)} {n(ry)} 0 0 0 {n(r)} {n(b)}V{n(a)}A{n(r)} {n(ry)} 0 0 1 {n(-r)} {n(a)}Z"
        o += f'<path d="{band}" fill="{NOTTE}"/><path d="{band}" fill="{side}" stroke="{GHIACCIO}" stroke-width="{n(max(.5,R*.008))}" stroke-opacity=".55"/>'
        # riga di caratteri: trattini lungo il bordo curvo, periodo intero = loop perfetto
        rows = 1
        for q in range(rows):
            yy = a + (b - a) * ((q + 1) / (rows + 1)) + (0 if rows > 1 else 0)
            u = R * .05
            dash = [rnd.choice([1, 2, 3, 5]) * u if j % 2 == 0 else rnd.choice([.7, 1, 2.4]) * u for j in range(10)]
            per = sum(dash)
            sp = rnd.choice([9, 12, 15]) * per / (R * 1.4)
            col = [GHIACCIO, CARTA, SOLE][(i + q) % 3]
            o += (f'<path class="run" style="--p:{n(per if (i % 2) else -per)}px;--t:{n(sp)}s" d="M{n(-r*.985)} {n(yy)}A{n(r)} {n(ry)} 0 0 0 {n(r*.985)} {n(yy)}" fill="none" stroke="{col}" '
                  f'stroke-width="{n(R*(.07 if big else .085))}" stroke-dasharray="{" ".join(n(v) for v in dash)}"/>')
        top = d.linear([(0, GHIACCIO, .85), (.55, GHIACCIO, .4), (1, NOTTE, .6)])
        o += f'<ellipse cy="{n(a)}" rx="{n(r)}" ry="{n(ry)}" fill="{NOTTE}"/><ellipse cy="{n(a)}" rx="{n(r)}" ry="{n(ry)}" fill="{top}" stroke="{GHIACCIO}" stroke-width="{n(max(.5,R*.008))}"/>'
    # cursore: l'unico punto acceso
    o += f'<rect class="blink" x="{n(-R*.07)}" y="{n(-R*.93)}" width="{n(R*.2)}" height="{n(R*.09)}" fill="{BRACE}" transform="skewX(-20)"/>'
    d.css.append(".run{animation:run var(--t) linear infinite}@keyframes run{to{stroke-dashoffset:var(--p)}}"
                 ".blink{animation:blink 2.4s step-end infinite}@keyframes blink{60%{opacity:.15}}")
    return o


def p_shop(d, R, big=False):
    """NEGOZIO BAMBINI - gomitolo che rotola, con un filo libero e un bottone per luna."""
    clip = d.clip(f'<circle r="{R}"/>')
    o = f'<circle r="{R}" fill="{BRACE}"/><g clip-path="{clip}"><g class="a spin" style="--t:60s">'
    # fasci di cerchi paralleli su una sfera, visti in proiezione
    bands = [(10, 74, SOLE, 1), (95, 62, GHIACCIO, .95), (50, 66, SOLE, .62), (-40, 70, CARTA, .5), (20, 58, BRACE, .3)]
    m = 7 if big else 4
    for rot, inc, col, span in bands:
        ci = math.cos(math.radians(inc))
        w = span * R * 1.6 / (2 * m + 1)
        seg = under = ""
        for j in range(-m, m + 1):
            h = j / (m + .5) * span * .8
            rr, off = math.sqrt(max(0, 1 - h * h)) * R, h * R * math.sin(math.radians(inc))
            seg += f"M{n(-rr)} {n(off)}A{n(rr)} {n(rr*ci)} 0 0 0 {n(rr)} {n(off)}"
        o += f'<g transform="rotate({rot})" fill="none"><path d="{seg}" stroke="{NOTTE}" stroke-width="{n(w)}"/><path d="{seg}" stroke="{col}" stroke-width="{n(w*.72)}"/>'
        if big:  # torsione del filo
            o += f'<path d="{seg}" stroke="{NOTTE}" stroke-opacity=".16" stroke-width="{n(w*.72)}" stroke-dasharray="{n(R*.02)} {n(R*.05)}"/>'
        o += "</g>"
    o += "</g>" + shade_for(d, R, dark=.86) + "</g>"
    tail = f"M{n(.55*R)} {n(.8*R)}C{n(1.1*R)} {n(1.25*R)} {n(1.35*R)} {n(.55*R)} {n(1.7*R)} {n(.95*R)}S{n(2.1*R)} {n(1.3*R)} {n(2.35*R)} {n(.9*R)}"
    o = f'<g class="a sway"><path d="{tail}" fill="none" stroke="{NOTTE}" stroke-width="{n(R*.13)}" stroke-linecap="round" opacity=".5"/><path d="{tail}" fill="none" stroke="{SOLE}" stroke-width="{n(R*.09)}" stroke-linecap="round"/></g>' + o
    d.css.append(f".sway{{animation:sway 6s {SINE} infinite alternate}}@keyframes sway{{from{{transform:rotate(-5deg)}}to{{transform:rotate(6deg)}}}}")
    return o


def p_pizza(d, R, big=False):
    """PIZZERIA - pianeta di crosta cotta con uno spicchio che si stacca e mostra gli strati."""
    f1, f2 = math.radians(38), math.radians(62)
    s1, s2 = math.sin(f1), math.sin(f2)
    clip = d.clip(f'<circle r="{R}"/>')
    crust = d.radial([(0, SOLE, 1), (.6, BRACE, 1), (1, BRACE, 1)], .3, .26, .95)
    rnd = random.Random(11)

    def spots(count, xr):
        q = ""
        for _ in range(count):
            a, r = rnd.uniform(0, 6.28), math.sqrt(rnd.random()) * .95
            x, y = r * math.cos(a) * xr, r * math.sin(a)
            w = rnd.uniform(.03, .11) * R
            f = math.sqrt(max(.08, 1 - r * r))
            q += f'<ellipse transform="translate({n(x*R)} {n(y*R)}) rotate({n(math.degrees(a))})" rx="{n(w*f)}" ry="{n(w)}"/>'
        return q
    o = (f'<circle r="{R}" fill="{crust}"/><g clip-path="{clip}"><g fill="{NOTTE}" opacity=".3">{spots(46 if big else 14,1)}</g>'
         f'<g fill="{CARTA}" opacity=".3">{spots(20 if big else 5,1)}</g></g>' + shade_for(d, R, dark=.8))
    # facce del taglio: strati concentrici, meta' ellisse per faccia
    face = ""
    for q, col in [(1, NOTTE), (.97, SOLE), (.8, CARTA), (.73, BRACE), (.36, SOLE)]:
        r = q * R
        face += (f'<path d="M0 {n(-r)}A{n(r*s1)} {n(r)} 0 0 0 0 {n(r)}Z" fill="{col}"/>'
                 f'<path d="M0 {n(-r)}A{n(r*s2)} {n(r)} 0 0 1 0 {n(r)}Z" fill="{col}"/>')
    o += face
    dl = d.linear([(0, NOTTE, .15), (1, NOTTE, .62)], 1, 0, 0, 0)
    o += f'<path d="M0 {-R}A{n(R*s1)} {R} 0 0 0 0 {R}Z" fill="{dl}"/>'
    gl = d.radial([(0, SOLE, .9), (1, SOLE, 0)])
    o += f'<circle class="a pulse" r="{n(R*.42)}" fill="{gl}"/>'
    # la fetta: spigolo diritto, strati, crosta curva
    def dee(rx, ry):
        return f"M0 {n(-ry)}A{n(rx)} {n(ry)} 0 0 1 0 {n(ry)}Z"
    lc = d.clip(f'<path d="{dee(.86*R, R)}"/>')
    sl = f'<path d="{dee(.86*R, R)}" fill="{crust}"/><g clip-path="{lc}"><g fill="{NOTTE}" opacity=".3">{spots(40 if big else 8, .9)}</g><g fill="{CARTA}" opacity=".35">{spots(14 if big else 3, .9)}</g></g>'
    sd = d.linear([(0, NOTTE, 0), (.5, NOTTE, .12), (1, NOTTE, .75)])
    sl += f'<path d="{dee(.86*R, R)}" fill="{sd}"/>'
    for q, col in [(1, NOTTE), (.97, SOLE), (.8, CARTA), (.73, BRACE), (.36, SOLE)]:
        sl += f'<path d="{dee(.58*R*q, R*q)}" fill="{col}"/>'
    o += f'<g class="a slice"><g transform="translate({n(R*.98)} {n(-R*.12)}) rotate(20) scale(.86)">{sl}</g></g>'
    d.css.append(f".slice{{animation:slice 7s {SINE} infinite alternate}}@keyframes slice{{to{{transform:translate({n(R*.16)}px,{n(-R*.05)}px)}}}}"
                 f".pulse{{animation:pulse 4s {SINE} infinite alternate}}@keyframes pulse{{to{{transform:scale(1.12)}}}}")
    return f'<g transform="translate({n(-R*.22)} {n(R*.06)}) rotate(-14) scale(.88)">{o}</g>'


# ---------- nucleo ----------
def sun(d, cx, cy, R):
    t = d.th
    halo = d.radial([(0, SOLE, .0), (.6, SOLE, t["halo"] + .2), (.74, BRACE, t["halo"] * .28), (1, BRACE, 0)])
    body = d.radial([(0, BRACE, 0), (.55, BRACE, .04), (.8, BRACE, .5), (1, BRACE, 1)], .4, .34, .74)
    lume = d.radial([(0, CARTA, .5), (1, CARTA, 0)], .36, .28, .5)
    clip = d.clip(f'<circle r="{R}"/>')
    rnd = random.Random(3)
    gran = ""
    # macchie solari allungate che scorrono: due copie affiancate, loop senza scatto
    for _ in range(70):
        x, y = rnd.uniform(-R, R), rnd.uniform(-.92, .92) * R
        w, h = rnd.uniform(.04, .3) * R, rnd.uniform(.004, .013) * R
        for dx in (0, 2 * R):
            gran += f'<ellipse cx="{n(x+dx)}" cy="{n(y)}" rx="{n(w)}" ry="{n(h)}"/>'
            if x + w > R and dx == 0:
                gran += f'<ellipse cx="{n(x-2*R)}" cy="{n(y)}" rx="{n(w)}" ry="{n(h)}"/>'
    d.css.append(f".sunmap{{animation:sunmap 80s linear infinite}}@keyframes sunmap{{to{{transform:translateX({-2*R}px)}}}}"
                 f".breath{{animation:breath 9s {SINE} infinite alternate}}@keyframes breath{{to{{transform:scale(1.07)}}}}")
    return (f'<g transform="translate({cx} {cy})"><circle class="a breath" r="{n(R*1.6)}" fill="{halo}"/><circle r="{R}" fill="{CARTA}"/><circle r="{R}" fill="{SOLE}"/><circle r="{R}" fill="{lume}"/><circle r="{R}" fill="{body}"/>'
            f'<g clip-path="{clip}" transform="rotate(-8)"><g class="a sunmap" fill="{BRACE}" opacity=".42">{gran}</g></g></g>')


def hero(theme, phone=False, site=False):
    W, H = (360, 480) if phone else (880, 510)
    d = Doc(W, H, theme, "Mattia Apicella. Costruisco prodotti web coordinando agenti AI.",
            "Il nome attraversa un sole. Attorno orbitano quattro pianeti, i progetti, e tre satelliti, gli agenti AI. Disponibile per collaborazioni e lavori.")
    t = d.th
    cx, cy, R, tilt = (180, 178, 104, -14) if phone else (440, 196, 142, -9)
    space(d, cx, cy, count=40 if phone else 80, quiet=(16, 346, 344, 116) if phone else (30, 412, 640, 84))
    if phone:
        size = 108
        a1, _ = title("Mattia", size, cx, cy - 6, "middle")
        a2, _ = title("Apicella", 91, cx, cy + 71, "middle")
        name = a1 + a2
        orbs = [(134, 88), (148, 98), (162, 107), (174, 115)]
        rad = [13, 15, 16, 16]
    else:
        name, wd = title("Mattia Apicella", 138, cx, cy + 50, "middle")
        orbs = [(236, 90), (296, 113), (356, 136), (412, 157)]
        rad = [25, 30, 32, 33]
    makers = [p_pizza, p_monitor, p_shop, p_orbit]
    periods, starts = [44, 62, 84, 110], ([84, 306, 128, 252] if phone else [97, 312, 142, 236])
    back, front = [], []
    for i, (a, b) in enumerate(orbs):
        last = i == 3
        back.append(orbit_line(d, cx, cy, a, b, tilt, "back", ticks=last))
        front.append(orbit_line(d, cx, cy, a, b, tilt, "front", ticks=last))
    for i in (0, 1, 2, 3):
        a, b = orbs[i]
        bk, fr = orbiter(d, cx, cy, a, b, tilt, periods[i], starts[i], makers[i](d, rad[i]), k=.26)
        back.append(bk); front.append(fr)
    # agenti: orbite piu' strette, veloci e molto inclinate
    k = .62 if phone else 1
    for a, b, tl, T, s0 in [(208, 40, 38, 26, 172), (226, 46, -52, 34, 325), (196, 60, 74, 30, 346)] if phone else [(208, 40, 38, 26, 200), (226, 46, -52, 34, 12), (196, 60, 74, 30, 352)]:
        a, b = a * k, b * k
        back.append(orbit_line(d, cx, cy, a, b, tl, "back", op=t["lo"] * .55))
        front.append(orbit_line(d, cx, cy, a, b, tl, "front", op=t["lo"] * .55))
        bk, fr = orbiter(d, cx, cy, a, b, tl, T, s0, satellite(d, 7.5 if phone else 10), k=.25)
        back.append(bk); front.append(fr)
    d.add(*back, sun(d, cx, cy, R))
    d.add(f'<path d="{name}" fill="{t["fg"]}"/>')
    if theme == "dark":  # dove il nome passa sul sole diventa scuro
        c = d.clip(f'<circle cx="{cx}" cy="{cy}" r="{R}"/>')
        d.add(f'<path clip-path="{c}" d="{name}" fill="{NOTTE}"/>')
    d.add(*front)
    if site:  # nel sito la frase e' testo HTML
        d.h = 340 if phone else 410
        return d.save(f'hero-{"phone-" if phone else ""}{theme}.svg')
    if phone:
        for i, l in enumerate(["Costruisco prodotti web", "coordinando agenti AI."]):
            d.add(f'<text x="24" y="{372+i*27}" font-size="21.5" font-weight="650" fill="{t["fg"]}">{l}</text>')
        d.add(f'<circle cx="30" cy="444.5" r="5" fill="{BRACE}"/><text x="44" y="450" font-size="15.5" fill="{t["fg"]}" fill-opacity="{t["soft"]}">Disponibile per nuovi lavori</text>')
    else:
        d.add(f'<text x="40" y="446" font-size="27" font-weight="650" fill="{t["fg"]}">Costruisco prodotti web coordinando agenti AI.</text>'
              f'<circle cx="46" cy="474.5" r="5.5" fill="{BRACE}"/><text x="62" y="480" font-size="17.5" fill="{t["fg"]}" fill-opacity="{t["soft"]}">Disponibile per collaborazioni e lavori</text>')
    d.save(f'hero-{"phone-" if phone else ""}{theme}.svg')


# ---------- schede ----------
CARDS = {
    "orbit": dict(name="Orbit", make=p_orbit, done=False,
                  problem=["Vita, progetti e agenti stanno", "in app diverse. Orbit li riunisce", "in un unico spazio 3D personale."],
                  tech=["Next.js, Supabase, Vercel,", "widget Scriptable per iPhone"]),
    "monitor": dict(name="Agent Monitor", make=p_monitor, done=True, size=(70, 54),
                    problem=["Più agenti al lavoro insieme:", "chi procede, chi aspetta? Qui lo", "stato si legge a colpo d\u2019occhio."],
                    tech=["Stile terminale, su web,", "iPhone e Windows"]),
    "negozio": dict(name="Negozio bambini", make=p_shop, done=False, size=(66, 45),
                    problem=["Abbigliamento per bambini online,", "per un cliente: dalla scelta sul", "telefono al pagamento."],
                    tech=["Shopify"]),
    "pizzeria": dict(name="Gestionale Pizzeria", make=p_pizza, done=True, size=(58, 41),
                     problem=["Ordini, consegne e magazzino", "in un solo posto, con la stampa", "automatica in cucina."],
                     tech=[]),
}


def status(d, x, y, done):
    """Orbita chiusa = concluso, orbita ancora aperta = in corso."""
    t, r = d.th, 9
    L = 2 * math.pi * r
    o = f'<g transform="translate({x+r+2} {y})"><circle r="{r}" fill="none" stroke="{t["fg"]}" stroke-width="1.5" opacity=".3"/>'
    if done:
        o += f'<circle r="{r}" fill="none" stroke="{SOLE if d.theme=="dark" else NOTTE}" stroke-width="3"/><circle r="3" fill="{SOLE}"/>'
    else:
        o += (f'<g class="a spin" style="--t:8s"><circle r="{r}" fill="none" stroke="{BRACE}" stroke-width="3" stroke-linecap="round" stroke-dasharray="{n(L*.6)} {n(L)}"/></g>')
    return o + f'<text x="{r+11}" y="6" font-size="17" font-weight="650" fill="{t["fg"]}">{"Concluso" if done else "In corso"}</text></g>'


def card(key, theme, phone=False):
    c = CARDS[key]
    W, H = (360, 500) if phone else (880, 340)
    d = Doc(W, H, theme, f'{c["name"]}, {"concluso" if c["done"] else "in corso"}',
            " ".join(c["problem"]) + (" " + " ".join(c["tech"]) + "." if c["tech"] else ""))
    t = d.th
    cx, cy, R = (212, 128, 92) if phone else (650, 168, 124)
    space(d, -40 if not phone else 20, -60, seed=21, count=36 if phone else 70, quiet=(16, 236, 330, 250) if phone else (30, 24, 380, 300))
    back, front = [], []
    spec = [(1.62, .4, -16, 30, 25), (2.05, .46, -16, 46, 160)]
    for i, (a, b, tl, T, s0) in enumerate(spec):
        a, b = a * R, b * R
        back.append(orbit_line(d, cx, cy, a, b, tl, "back", ticks=i == 1))
        front.append(orbit_line(d, cx, cy, a, b, tl, "front", ticks=i == 1))
        bk, fr = orbiter(d, cx, cy, a, b, tl, T, s0, satellite(d, 11 if phone else 14), k=.3)
        back.append(bk); front.append(fr)
    d.add(*back, f'<g transform="translate({cx} {cy})">{c["make"](d, R, True)}</g>', *front)
    x = 24 if phone else 40
    y = 306 if phone else 104
    size, fs, lh = (62, 17.5, 25) if phone else (84, 20, 29)
    size = c.get("size", (84, 62))[phone]
    p, _ = title(c["name"], size, x - 2, y)
    d.add(f'<path d="{p}" fill="{t["fg"]}"/>')
    for i, l in enumerate(c["problem"]):
        d.add(f'<text x="{x}" y="{n(y+(38 if phone else 46)+i*lh)}" font-size="{fs}" fill="{t["fg"]}">{escape(l)}</text>')
    yt = y + (128 if phone else 146)
    for i, l in enumerate(c["tech"]):
        d.add(f'<text x="{x}" y="{n(yt+i*21)}" font-size="15.5" fill="{t["fg"]}" fill-opacity="{t["soft"]}">{escape(l)}</text>')
    if phone:
        d.add(status(d, 24, 34, c["done"]))
    else:
        d.add(status(d, 40, 304, c["done"]))
    d.save(f'card-{key}-{"phone-" if phone else ""}{theme}.svg')


# ---------- pulsante ----------
def button():
    d = Doc(420, 88, "dark", "Entra in orbita", "Pulsante: apre il sito 3D interattivo.")
    d.add(f'<rect x="2" y="2" width="416" height="84" rx="42" fill="{SOLE}" stroke="{NOTTE}" stroke-width="3"/>')
    p, _ = title("Entra in orbita", 40, 112, 58)
    bk, fr = orbiter(d, 62, 44, 25, 10, -24, 6, 40, f'<circle r="5.5" fill="{CARTA}" stroke="{NOTTE}" stroke-width="2"/>', k=.25)
    ring = f'<ellipse transform="translate(62 44) rotate(-24)" rx="25" ry="10" fill="none" stroke="{NOTTE}" stroke-width="1.5" opacity=".55"/>'
    d.add(ring, bk, f'<circle cx="62" cy="44" r="13" fill="{BRACE}"/>', fr, f'<path d="{p}" fill="{NOTTE}"/>')
    d.add(f'<path class="a go" d="M354 44h24M368 33l11 11-11 11" fill="none" stroke="{NOTTE}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
    d.css.append(f".go{{animation:go 1.6s {SINE} infinite alternate}}@keyframes go{{from{{transform:translateX(-5px)}}to{{transform:translateX(5px)}}}}")
    d.save("entra-in-orbita.svg")


# ---------- come lavoro ----------
STEPS = [("Idea", "Definisco problema", "e obiettivo"), ("Agenti", "Claude Code e", "Copilot costruiscono"),
         ("Revisione", "Controllo il lavoro", "e lo correggo"), ("Pubblicazione", "Il prodotto", "va online")]


def flow(theme, phone=False):
    W, H = (360, 640) if phone else (880, 330)
    d = Doc(W, H, theme, "Come lavoro: idea, agenti, revisione, pubblicazione",
            "Un'idea parte da me, gli agenti AI la costruiscono, io la controllo e poi va online. Lo stesso pianeta prende forma a ogni passo.")
    t = d.th
    space(d, W if not phone else 180, -40 if not phone else H + 40, seed=5, count=40, quiet=(150, 20, 200, 600) if phone else (30, 215, 820, 100))
    R = 40 if phone else 46
    pts = [(84, 86 + i * 156) for i in range(4)] if phone else [(118 + i * 215, 118) for i in range(4)]
    D = 16
    # rotta e impulso che la percorre
    (x0, y0), (x1, y1) = pts[0], pts[3]
    d.add(f'<path d="M{x0} {y0}L{x1} {y1}" stroke="{t["line"]}" stroke-width="1.5" stroke-dasharray="2 7" stroke-linecap="round" opacity=".7"/>')
    step = 156 if phone else 215
    ax = "Y" if phone else "X"
    kf = "".join(f"{a}%,{b}%{{transform:translate{ax}({v*step}px)}}" for a, b, v in [(0, 10, 0), (24, 36, 1), (50, 62, 2), (76, 90, 3)])
    d.css.append(f".imp{{animation:imp {D}s {SINE} infinite}}@keyframes imp{{{kf}100%{{transform:translate{ax}({3*step}px)}}}}"
                 f".impf{{animation:impf {D}s linear infinite}}@keyframes impf{{0%{{opacity:0}}4%,90%{{opacity:1}}96%,100%{{opacity:0}}}}"
                 f".lit{{animation:lit {D}s linear infinite}}@keyframes lit{{0%{{opacity:.0}}3%,12%{{opacity:1}}24%,100%{{opacity:0}}}}")
    halo = d.radial([(0, SOLE, .7), (.5, SOLE, .28), (1, SOLE, 0)])
    for i, (x, y) in enumerate(pts):
        d.add(f'<circle class="lit" style="animation-delay:{n(-D + D*.26*i)}s" cx="{x}" cy="{y}" r="{R*1.75}" fill="{halo}" opacity="{int(i==0)}"/>')
    d.add(f'<g class="impf"><g class="imp"><circle cx="{x0}" cy="{y0}" r="{R+9}" fill="none" stroke="{SOLE if theme=="dark" else BRACE}" stroke-width="3"/></g></g>')

    clip = d.clip(f'<circle r="{R}"/>')
    lit = d.radial([(0, SOLE, 1), (.55, BRACE, 1), (1, BRACE, 1)], .34, .3, .85)
    bg = t["bg"]
    # 1 idea: solo il contorno, con la scintilla al centro
    d.add(f'<g transform="translate({pts[0][0]} {pts[0][1]})"><circle r="{R}" fill="{bg}"/><circle class="a spin" style="--t:40s" r="{R}" fill="none" stroke="{t["fg"]}" stroke-width="2" stroke-dasharray="5 6.5"/>'
          f'<circle class="a pulse" r="{n(R*.24)}" fill="{BRACE}"/></g>')
    # 2 agenti: meta' costruita, satelliti attorno
    x, y = pts[1]
    build = f'<g transform="translate({x} {y})"><circle r="{R}" fill="{bg}"/><circle r="{R}" fill="none" stroke="{t["fg"]}" stroke-width="2" stroke-dasharray="5 6.5"/><g clip-path="{clip}">'
    for j in range(5):
        h = 2 * R / 8
        yy = R - (j + 1) * h
        build += f'<rect class="lay" style="animation-delay:{n(-.9*j)}s" x="{-R}" y="{n(yy+1)}" width="{2*R}" height="{n(h-2)}" fill="{[BRACE, SOLE][j%2]}"/>'
    build += "</g></g>"
    d.css.append(f".lay{{animation:lay 4.5s {SINE} infinite alternate}}@keyframes lay{{from{{opacity:1}}to{{opacity:.45}}}}.pulse{{animation:pulse 4s {SINE} infinite alternate}}@keyframes pulse{{to{{transform:scale(1.25)}}}}")
    bks, frs = [], []
    for T, s0, tl in [(12, 20, -20), (15, 150, 32), (18, 275, -62)]:
        bk, fr = orbiter(d, x, y, R * 1.45, R * .5, tl, T, s0, satellite(d, 9), k=.25)
        bks.append(bk); frs.append(fr)
    d.add(*bks, build, *frs)
    # 3 revisione: anello di controllo che scorre, segno di spunta
    x, y = pts[2]
    d.add(f'<g transform="translate({x} {y})"><circle r="{R}" fill="{lit}"/><g clip-path="{clip}"><circle r="{R}" fill="{NOTTE}" opacity=".45"/><g class="a scan"><rect x="{-R}" y="-26" width="{2*R}" height="26" fill="{CARTA}" opacity=".28"/><path d="M{-R} 0H{R}" stroke="{CARTA}" stroke-width="3"/></g></g>'
          f'<path d="M-15 1l10 11 20 -23" fill="none" stroke="{CARTA}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
          + "".join(f'<path transform="rotate({a})" d="M{R+4} {-R-4+14}V{-R-4}H{R+4-14}" fill="none" stroke="{t["fg"]}" stroke-width="2"/>' for a in (0, 90, 180, 270)) + "</g>")
    d.css.append(f".scan{{animation:scan 4s {SINE} infinite alternate}}@keyframes scan{{from{{transform:translateY({-R*.9:.0f}px)}}to{{transform:translateY({R*1.2:.0f}px)}}}}")
    # 4 online: pianeta finito, illuminato, con la sua orbita
    x, y = pts[3]
    a, b = R * 1.5, R * .42
    moon = f'<circle r="6" fill="{CARTA}" stroke="{NOTTE}" stroke-width="1.5"/>'
    bk, fr = orbiter(d, x, y, a, b, -18, 10, 50, moon, k=.25)
    d.add(orbit_line(d, x, y, a, b, -18, "back", 1.5, .8), bk, f'<g transform="translate({x} {y})"><circle r="{R}" fill="{lit}"/>{shade_for(d, R, dark=.6)}</g>', orbit_line(d, x, y, a, b, -18, "front", 1.5, .66), fr)
    for i, ((x, y), (h, l1, l2)) in enumerate(zip(pts, STEPS)):
        if phone:
            p, _ = title(h, 31, 166, y - 8)
            d.add(f'<path d="{p}" fill="{t["fg"]}"/><text x="166" y="{y+16}" font-size="15.5" fill="{t["fg"]}">{l1}</text><text x="166" y="{y+36}" font-size="15.5" fill="{t["fg"]}">{l2}</text>')
        else:
            p, _ = title(h, 34, x, 246, "middle")
            d.add(f'<path d="{p}" fill="{t["fg"]}"/><text x="{x}" y="273" font-size="16" text-anchor="middle" fill="{t["fg"]}">{l1}</text><text x="{x}" y="294" font-size="16" text-anchor="middle" fill="{t["fg"]}">{l2}</text>')
    d.save(f'come-lavoro-{"phone-" if phone else ""}{theme}.svg')


# ---------- satelliti dei visitatori: qui solo il modello, li aggiunge .github/satelliti/satelliti.py ----------
def visitors(theme, phone=False):
    W, H = (360, 520) if phone else (880, 460)
    d = Doc(W, H, theme, "Lancia il tuo satellite", "@@DESC@@")
    t = d.th
    cx, cy = (180, 306) if phone else (440, 258)
    space(d, cx, cy, seed=9, count=40 if phone else 70, quiet=(14, 14, 330, 96) if phone else (30, 20, 400, 90))
    rings = [(50, 50), (96, 98), (142, 148)] if phone else [(150, 52), (265, 98), (380, 146)]
    d.add(*[orbit_line(d, cx, cy, a, b, 0, "back", ticks=i == 2) for i, (a, b) in enumerate(rings)], "@@DIETRO@@")
    R = 26 if phone else 36
    d.add(sun(d, cx, cy, R))
    d.add(*[orbit_line(d, cx, cy, a, b, 0, "front", ticks=i == 2) for i, (a, b) in enumerate(rings)], "@@DAVANTI@@")
    p, _ = title("Lancia il tuo satellite", 37 if phone else 46, 24 if phone else 40, 56 if phone else 64)
    d.add(f'<path d="{p}" fill="{t["fg"]}"/><text x="{24 if phone else 40}" y="{82 if phone else 94}" font-size="{16 if phone else 18}" fill="{t["fg"]}">@@CONTA@@</text>')
    global OUT
    keep, OUT = OUT, ROOT / ".github/satelliti"
    d.save(f'modello-{"phone-" if phone else ""}{theme}.svg')
    OUT = keep


# ---------- immagini per la versione statica del sito ----------
def site():
    global OUT
    keep, OUT = OUT, ROOT / "docs/img"
    OUT.mkdir(parents=True, exist_ok=True)
    hero("dark", False, site=True)
    hero("dark", True, site=True)
    for key, c in CARDS.items():
        d = Doc(320, 280, "dark", c["name"], "Pianeta del progetto " + c["name"])
        d.add(f'<g transform="translate(150 140)">{c["make"](d, 104, True)}</g>')
        d.save(f"pianeta-{key}.svg")
    OUT = keep


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    button()
    for th in THEMES:
        for ph in (False, True):
            hero(th, ph)
            flow(th, ph)
            visitors(th, ph)
            for key in CARDS:
                card(key, th, ph)
    site()
