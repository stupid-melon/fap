"""Builds every logo concept for fap-github as SVG.

Run:  python3 logo/concepts/build.py
Writes, per concept X:  X-symbol-mono.svg, X-symbol-dark.svg, X-lockup-mono.svg, X-lockup-dark.svg

Artwork is written with colour *roles* ("@ink", "@h3", "@h2/0.7" = h2 darkened to 70 %) instead of hex values.
`resolve()` turns roles into hex for the files on disk, or into CSS variables (--c-ink …) for the HTML gallery,
which is what lets the gallery recolour every logo live.
"""
import math
import os
import re

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

OUT = os.path.dirname(os.path.abspath(__file__))

FONTS = {
    "Medium": "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-Medium.otf",
    "SemiBold": "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-SemiBold.otf",
    "Bold": "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-Bold.otf",
    "ExtraBold": "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-ExtraBold.otf",
    "Mono": "/home/mark/.fonts/Inconsolata/Inconsolata-ExtraBold.ttf",
    "Play": "/usr/share/fonts/texlive-playfair/PlayfairDisplay-Regular.otf",
    "PlayBlack": "/usr/share/fonts/texlive-playfair/PlayfairDisplay-Black.otf",
    "Frak": "/usr/share/fonts/texlive-qualitype/QTFraktur.otf",
    "Script": "/usr/share/fonts/texlive-lobster2/LobsterTwo-BoldItalic.otf",
}

# ---------------------------------------------------------------- palettes (for the files on disk)
# Heat ramp comes straight from main.py's calplot colormap (white -> gold -> orange -> orangered -> darkred).
PAL = {
    "mono": dict(bg=None, paper="#FFFFFF", ink="#111111", sub="#111111", cold="#E2E2E2", acc="#111111", pop="#111111",
                 h1="#111111", h2="#111111", h3="#111111", h4="#111111"),
    "dark": dict(bg="#0A0A0A", paper="#0A0A0A", ink="#FFFFFF", sub="#8C8C8C", cold="#1E1E1E", acc="#FF4500",
                 pop="#FFFFFF", h1="#FFD700", h2="#FF8C00", h3="#FF4500", h4="#B01208"),
}
ROLE = re.compile(r"@(\w+)(?:/([\d.]+))?")


def _hex_mix(hx, f):
    r, g, b = (int(hx[i:i + 2], 16) for i in (1, 3, 5))
    return "#{:02X}{:02X}{:02X}".format(*(round(v * f) for v in (r, g, b)))


def resolve(markup, pal):
    """pal: a PAL dict (-> hex) or "var" (-> style="fill:var(--c-role)")."""
    if pal != "var":
        return ROLE.sub(lambda m: _hex_mix(pal[m[1]], float(m[2])) if m[2] else pal[m[1]], markup)

    def css(m):
        v = f"var(--c-{m[1]})"
        return f"color-mix(in oklab, {v} {float(m[2]) * 100:.0f}%, #000)" if m[2] else v

    def tag(m):
        body = m[0]
        styles = []
        for prop in ("fill", "stroke"):
            a = re.search(rf'\s{prop}="(@[^"]+)"', body)
            if a:
                styles.append(f"{prop}:{ROLE.sub(css, a[1])}")
                body = body.replace(a[0], "")
        if styles:
            body = body[:-2] + f' style="{";".join(styles)}"/>' if body.endswith("/>") else \
                body[:-1] + f' style="{";".join(styles)}">'
        return body

    return re.sub(r"<[a-zA-Z][^<>]*>", tag, markup)


# ---------------------------------------------------------------- type helpers
_fonts = {}


def font(name):
    if name not in _fonts:
        _fonts[name] = TTFont(FONTS[name])
    return _fonts[name]


def _fmt(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def adv(ch, name, size):
    f = font(name)
    return f["hmtx"][f.getBestCmap()[ord(ch)]][0] * size / f["head"].unitsPerEm


def xheight(name, size):
    return font(name)["OS/2"].sxHeight * size / font(name)["head"].unitsPerEm


def text_path(text, name, size, x, baseline, tracking=0.0):
    """Outline `text`. Returns (path d, advance width)."""
    f = font(name)
    gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
    sc = size / f["head"].unitsPerEm
    parts, cx = [], x
    for ch in text:
        g = cmap[ord(ch)]
        pen = SVGPathPen(gs, _fmt)
        gs[g].draw(TransformPen(pen, (sc, 0, 0, -sc, cx, baseline)))
        parts.append(pen.getCommands())
        cx += hmtx[g][0] * sc + tracking
    return " ".join(parts), cx - x - tracking


def text_bounds(text, name, size, tracking=0.0):
    """(xmin, ymin, xmax, ymax) in svg coords for text set at x=0, baseline=0."""
    f = font(name)
    gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
    sc = size / f["head"].unitsPerEm
    bp = BoundsPen(gs)
    cx = 0
    for ch in text:
        g = cmap[ord(ch)]
        gs[g].draw(TransformPen(bp, (sc, 0, 0, -sc, cx, 0)))
        cx += hmtx[g][0] * sc + tracking
    return bp.bounds


def text_centered(text, name, size, cx, cy, tracking=0.0):
    x0, y0, x1, y1 = text_bounds(text, name, size, tracking)
    return text_path(text, name, size, cx - (x0 + x1) / 2, cy - (y0 + y1) / 2, tracking)[0]


def text_on_circle(text, name, size, cx, cy, r_base, start_deg=0.0, fill_circle=True):
    """Set text clockwise around a circle (baseline radius r_base), first char centred at start_deg (0 = top)."""
    f = font(name)
    gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
    circ = 2 * math.pi * r_base
    natural = sum(hmtx[cmap[ord(c)]][0] for c in text) * size / f["head"].unitsPerEm
    if natural > circ * 0.94:
        size *= circ * 0.94 / natural
        natural = circ * 0.94
    sc = size / f["head"].unitsPerEm
    track = (circ - natural) / len(text) if fill_circle else size * 0.05
    parts, s = [], -adv(text[0], name, size) / 2
    for ch in text:
        g = cmap[ord(ch)]
        w = hmtx[g][0] * sc
        th = math.radians(start_deg) + (s + w / 2) / r_base
        px, py = cx + r_base * math.sin(th), cy - r_base * math.cos(th)
        c, si = math.cos(th), math.sin(th)
        pen = SVGPathPen(gs, _fmt)
        dx, dy = px - w / 2 * c, py - w / 2 * si
        gs[g].draw(TransformPen(pen, (c * sc, si * sc, si * sc, -c * sc, dx, dy)))
        parts.append(pen.getCommands())
        s += w + track
    return " ".join(parts)


# ---------------------------------------------------------------- shape helpers

def svg(w, h, body, bg=None, title="fap-github logo concept"):
    back = f'<rect width="{w:.0f}" height="{h:.0f}" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" '
            f'height="{h:.0f}" role="img"><title>{title}</title>{back}{body}</svg>\n')


def rect(x, y, w, h, r, fill):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{fill}"/>'


def path(d, fill, extra=""):
    return f'<path d="{d}" fill="{fill}"{extra}/>'


def poly(pts):
    return "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + " Z"


# ================================================================ round 1 concepts
# Each takes mode ("hex" or "var") and returns role-coloured markup on a 256 x 256 canvas.

def a_contrib_f(mode):
    """A lowercase f lit up inside a 7-row contribution graph."""
    pitch, s = 32, 27
    off = (256 - (7 * pitch - (pitch - s))) / 2
    hot = {(0, 3): "h2", (0, 4): "h1", (0, 5): "h2", (1, 3): "h3", (2, 2): "h2", (2, 3): "h4", (2, 4): "h3",
           (3, 3): "h3", (4, 3): "h4", (5, 3): "h3", (6, 3): "h4"}
    return "".join(rect(off + c * pitch, off + r * pitch, s, s, 5, "@" + hot.get((r, c), "cold"))
                   for r in range(7) for c in range(7))


def b_redacted(mode):
    """f[censor bar]p: the a has been redacted."""
    size = 134
    wf, wa, wp = (adv(c, "ExtraBold", size) for c in "fap")
    fb, pb = text_bounds("f", "ExtraBold", size), text_bounds("p", "ExtraBold", size)
    x0 = (256 - (wf + wa + wp)) / 2
    base = 128 - (fb[1] + pb[3]) / 2
    xh = xheight("ExtraBold", size)
    d1, _ = text_path("f", "ExtraBold", size, x0, base)
    d2, _ = text_path("p", "ExtraBold", size, x0 + wf + wa, base)
    return path(f"{d1} {d2}", "@ink") + rect(x0 + wf + wa * 0.06, base - xh, wa * 0.88, xh, 3, "@acc")


def c_tissue(mode):
    """The contribution square is a tissue box: one tissue pops out of the top."""
    box = ('M44 150 Q44 124 70 124 H78 A12 12 0 0 1 90 136 A10 10 0 0 0 100 146 H156 '
           'A10 10 0 0 0 166 136 A12 12 0 0 1 178 124 H186 Q212 124 212 150 V206 Q212 232 186 232 '
           'H70 Q44 232 44 206 Z')
    tissue = 'M102 136 C100 110 92 86 74 60 C98 72 112 74 126 68 C144 60 162 48 182 30 C176 62 162 98 154 136 Z'
    return path(box, "@h3") + path(tissue, "@pop")


def d_drop(mode):
    """A droplet drawn in contribution squares, heating up towards the bottom."""
    pitch, s = 22, 18
    widths = [1, 1, 3, 3, 5, 5, 7, 7, 7, 5, 3]
    tone = ["h1", "h1", "h1", "h2", "h2", "h2", "h3", "h3", "h3", "h4", "h4"]
    y0 = (256 - (len(widths) * pitch - (pitch - s))) / 2
    out = []
    for r, wd in enumerate(widths):
        x_start = 128 - (wd * pitch - (pitch - s)) / 2
        out += [rect(x_start + c * pitch, y0 + r * pitch, s, s, 3.5, "@" + tone[r]) for c in range(wd)]
    return "".join(out)


def e_tally(mode):
    """Four bars of a bar chart, crossed out like a tally of five."""
    bars = [(42, 92, "h1"), (90, 68, "h2"), (138, 82, "h3"), (186, 52, "h4")]
    x1, y1 = 30, 190
    x2, y2 = 226, y1 - 196 * math.tan(math.radians(30))
    line = f'<line x1="{x1}" y1="{y1}" x2="{x2:.2f}" y2="{y2:.2f}" stroke-linecap="round" '
    b = "".join(rect(x, top, 28, 222 - top, 14, "@" + t) for x, top, t in bars)
    slash = line + 'stroke="@ink" stroke-width="28"/>'
    if mode == "var":  # gallery: knock out with a halo in the tile colour
        return f'<g transform="translate(0 -9)">{b}{line}stroke="@paper" stroke-width="52"/>{slash}</g>'
    mask = ('<mask id="m-e" maskUnits="userSpaceOnUse" x="0" y="0" width="256" height="256">'
            f'<rect width="256" height="256" fill="#fff"/>{line}stroke="#000" stroke-width="52"/></mask>')
    return f'<defs>{mask}</defs><g transform="translate(0 -9)"><g mask="url(#m-e)">{b}</g>{slash}</g>'


def f_lock(mode):
    """A padlock whose body is a 3x3 block of contribution squares: the most private repo."""
    s, pitch = 40, 48
    bx, by = 128 - (3 * pitch - 8) / 2, 102
    tones = [["h2", "h1", "h2"], ["h3", "h4", "h2"], ["h4", "h3", "h3"]]
    cells = "".join(rect(bx + c * pitch, by + r * pitch, s, s, 6, "@" + tones[r][c]) for r in range(3) for c in range(3))
    lx, rx_ = bx + s / 2, bx + 2 * pitch + s / 2
    r = (rx_ - lx) / 2
    shackle = (f'<path fill="none" stroke="@ink" stroke-width="22" stroke-linecap="round" '
               f'd="M{lx:.2f} {by - 12:.2f} V70 A{r:.2f} {r:.2f} 0 0 1 {rx_:.2f} 70 V{by - 12:.2f}"/>')
    return shackle + cells


def g_incognito(mode):
    """Incognito mode (hat + glasses), except the lenses are contribution squares: private, but tracked."""
    crown = 'M82.82 86 L93 48 C95 38 103 34 113 38 L128 46.66 L143 38 C153 34 161 38 163 48 L173.18 86 Z'
    band_below = 'M78 104 L80.14 96 H175.86 L178 104 Z'
    brim = ('M24 120 C24 112 30 108 38 108 H218 C226 108 232 112 232 120 C232 128 226 132 218 132 H38 '
            'C30 132 24 128 24 120 Z')
    bridge = '<path fill="none" stroke="@ink" stroke-width="12" stroke-linecap="round" d="M114 176 Q128 166 142 176"/>'
    return path(f"{crown} {band_below} {brim}", "@ink") + bridge + rect(44, 156, 72, 64, 14, "@h2") + \
        rect(140, 156, 72, 64, 14, "@h3")


def h_anon(mode):
    """The default avatar with a censor bar over the eyes: an anonymous contributor."""
    head = 'M82.04 62 A56 56 0 0 1 173.96 62 Z M74.97 112 A56 56 0 0 0 181.03 112 Z'
    body = 'M36 240 V214 C36 178 74 162 128 162 C182 162 220 178 220 214 V240 Z'
    return f'<g transform="translate(0 -10)">{path(head + " " + body, "@ink")}{rect(32, 70, 192, 34, 3, "@acc")}</g>'


def i_sock(mode):
    """A sock whose ribbed cuff is a row of contribution squares."""
    leg = ('M78 76 H158 V150 L196 166 C222 177 230 196 222 214 C215 230 196 236 176 232 '
           'L112 220 C88 215 78 196 78 172 Z')
    cuff = "".join(rect(78 + i * 28, 28, 24, 40, 5, "@" + t) for i, t in enumerate(["h1", "h2", "h3"]))
    return f'<g transform="translate(-22 0)">{path(leg, "@h4")}{cuff}</g>'


# ================================================================ round 2 concepts

def j_selfclosing(mode):
    """<f/> : a self-closing tag."""
    size = 104
    x0, y0, x1, y1 = text_bounds("<f/>", "Mono", size)
    x, base = 128 - (x0 + x1) / 2, 128 - (y0 + y1) / 2
    w = adv("<", "Mono", size)
    d_lt, _ = text_path("<", "Mono", size, x, base)
    d_f, _ = text_path("f", "Mono", size, x + w, base)
    d_end, _ = text_path("/>", "Mono", size, x + 2 * w, base)
    return path(f"{d_lt} {d_end}", "@h3") + path(d_f, "@ink")


def k_seal(mode):
    """An official seal for very unofficial data."""
    ring = ('<circle cx="128" cy="128" r="{r}" fill="none" stroke="@ink" stroke-width="{w}"/>')
    txt = text_on_circle("FAP-GITHUB • FULL OBSERVABILITY • ", "Bold", 21, 128, 128, 94.5)
    pitch, s = 30, 25
    g0 = 128 - (3 * pitch - (pitch - s)) / 2
    tones = [["h1", "h2", "h1"], ["h2", "h4", "h3"], ["h1", "h3", "h2"]]
    grid = "".join(rect(g0 + c * pitch, g0 + r * pitch, s, s, 4, "@" + tones[r][c]) for r in range(3) for c in range(3))
    return ring.format(r=122, w=5) + ring.format(r=84, w=3) + path(txt, "@ink") + grid


def l_sweaty(mode):
    """A contribution square with an unimpressed face and one bead of sweat."""
    body = rect(30, 72, 160, 160, 40, "@h3")
    eyes = 'M69 136 H95 A13 13 0 0 1 69 136 Z M125 136 H151 A13 13 0 0 1 125 136 Z'
    mouth = rect(96, 180, 28, 9, 4.5, "@paper")
    drop = 'M212 32 C212 32 229 56 229 67 A17 17 0 0 1 195 67 C195 56 212 32 212 32 Z'
    return body + path(eyes, "@paper") + mouth + path(drop, "@pop")


def m_skyline(mode):
    """The contribution graph as a little 3D city; the tallest tower is the record day."""
    s = 46
    a, b = s * math.cos(math.radians(30)), s * math.sin(math.radians(30))
    H = [[2, 3, 1], [3, 2, 4], [1, 4, 5]]
    unit = 15
    tone = {1: "h1", 2: "h2", 3: "h3", 4: "h3", 5: "h4"}
    ins = 0.09
    tops = [(i + j) * b - H[i][j] * unit for i in range(3) for j in range(3)]
    y_min, y_max = min(tops), 6 * b
    y0 = 128 - (y_min + y_max) / 2

    def P(i, j, h=0.0):
        return 128 + (i - j) * a, y0 + (i + j) * b - h

    out = []
    for i, j in sorted(((i, j) for i in range(3) for j in range(3)), key=lambda t: t[0] + t[1]):
        h = H[i][j] * unit
        c = tone[H[i][j]]
        i0, i1, j0, j1 = i + ins, i + 1 - ins, j + ins, j + 1 - ins
        top = [P(i0, j0, h), P(i1, j0, h), P(i1, j1, h), P(i0, j1, h)]
        left = [P(i0, j1, h), P(i1, j1, h), P(i1, j1), P(i0, j1)]
        right = [P(i1, j0, h), P(i1, j1, h), P(i1, j1), P(i1, j0)]
        st = ' stroke="@paper" stroke-width="2.5" stroke-linejoin="round"'
        out += [path(poly(left), f"@{c}/0.74", st), path(poly(right), f"@{c}/0.52", st), path(poly(top), f"@{c}", st)]
    return "".join(out)


def n_afterglow(mode):
    """A synthwave sun in the heat ramp. The name does the joking."""
    cx, cy, r = 128, 124, 98
    bands = [(cy - r, 100, "h1"), (106, 134, "h2"), (141, 162, "h3"), (170, 185, "h4"), (194, 202, "h4")]

    def xs(y):
        d = math.sqrt(max(r * r - (y - cy) ** 2, 0))
        return cx - d, cx + d

    out = []
    for y1, y2, t in bands:
        (l1, r1), (l2, r2) = xs(y1), xs(y2)
        out.append(path(f"M{l1:.2f} {y1:.2f} H{r1:.2f} A{r} {r} 0 0 1 {r2:.2f} {y2:.2f} H{l2:.2f} "
                        f"A{r} {r} 0 0 1 {l1:.2f} {y1:.2f} Z", "@" + t))
    out.append(rect(26, 212, 204, 11, 5.5, "@ink"))
    return "".join(out)


def o_selflove(mode):
    """Half heart, half bar chart: self-love, measured."""
    sc, cy = 6.4, 118

    def hp(t):
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        return 128 + x * sc, cy - y * sc

    left = [hp(math.radians(180 + k * 0.5)) for k in range(361)]  # bottom tip -> left lobe -> top dip
    full = [hp(math.radians(k * 0.25)) for k in range(1441)]
    out = [path(poly(left), "@h3")]
    bw, gap = 19, 5.5
    for n, t in enumerate(["h1", "h2", "h3", "h4"]):
        x0 = 128 + gap + n * (bw + gap)
        xc = x0 + bw / 2
        ys = [p[1] for p in full if abs(p[0] - xc) < 1.2]
        top, bot = min(ys), max(ys)
        out.append(rect(x0, top, bw, bot - top, bw / 2, "@" + t))
    return "".join(out)


def p_datenight(mode):
    """A calendar with a heart on it: every day is a date with yourself."""
    head = 'M40 82 Q40 58 64 58 H192 Q216 58 216 82 V94 H40 Z'
    heart = ('M128 196 C102 178 90 162 90 147 C90 133 100 124 111 124 C119 124 125 128 128 135 '
             'C131 128 137 124 145 124 C156 124 166 133 166 147 C166 162 154 178 128 196 Z')
    body = f'M40 102 H216 V200 Q216 224 192 224 H64 Q40 224 40 200 Z {heart}'
    rings = "".join(f'<rect x="{x}" y="34" width="22" height="44" rx="11" fill="@ink" stroke="@paper" stroke-width="7"/>'
                    for x in (73, 161))
    return path(head, "@h3") + path(body, "@ink", ' fill-rule="evenodd"') + rings


def q_modering(mode):
    """The Distribution of Modes donut chart, with an f in the hole."""
    cx = cy = 128
    ro, ri = 114, 80
    shares = [(0.44, "h1"), (0.26, "h2"), (0.18, "h3"), (0.12, "h4")]
    gap = math.radians(5)
    a = math.radians(-90) + gap / 2
    out = []
    for share, t in shares:
        a2 = a + share * 2 * math.pi - gap
        big = 1 if (a2 - a) > math.pi else 0
        p = lambda r, ang: (cx + r * math.cos(ang), cy + r * math.sin(ang))
        (x1, y1), (x2, y2), (x3, y3), (x4, y4) = p(ro, a), p(ro, a2), p(ri, a2), p(ri, a)
        out.append(path(f"M{x1:.2f} {y1:.2f} A{ro} {ro} 0 {big} 1 {x2:.2f} {y2:.2f} L{x3:.2f} {y3:.2f} "
                        f"A{ri} {ri} 0 {big} 0 {x4:.2f} {y4:.2f} Z", "@" + t))
        a = a2 + gap
    out.append(path(text_centered("f", "ExtraBold", 132, 130, 128), "@ink"))
    return "".join(out)


def r_maison(mode):
    """Deadpan luxury: a couture monogram for a habit tracker."""
    return ('<circle cx="128" cy="128" r="114" fill="none" stroke="@h1" stroke-width="4"/>'
            '<circle cx="128" cy="128" r="104" fill="none" stroke="@h1" stroke-width="1.5"/>'
            + path(text_centered("F", "PlayBlack", 168, 128, 128), "@ink"))


def s_metal(mode):
    """fap-github as a black-metal band logo."""
    return path(text_centered("f", "Frak", 240, 128, 128), "@h3")


def t_diner(mode):
    """A retro script f with a baseball-jersey swoosh."""
    d = text_centered("f", "Script", 210, 132, 116)
    return path(d, "@ink") + path(swoosh(48, 214, 214), "@h3")


def swoosh(x0, x1, y):
    w = x1 - x0
    return (f"M{x0:.2f} {y:.2f} C{x0 + w * 0.35:.2f} {y + 22:.2f} {x0 + w * 0.75:.2f} {y + 8:.2f} {x1:.2f} {y - 22:.2f} "
            f"C{x0 + w * 0.72:.2f} {y - 2:.2f} {x0 + w * 0.36:.2f} {y + 8:.2f} {x0:.2f} {y:.2f} Z")


CONCEPTS = [
    ("a", "Contribution f", a_contrib_f), ("b", "Redacted", b_redacted), ("c", "Tissue Box", c_tissue),
    ("d", "Heat Drop", d_drop), ("e", "Tally Chart", e_tally), ("f", "Private Repo", f_lock),
    ("g", "Incognito", g_incognito), ("h", "Anonymous", h_anon), ("i", "Sock", i_sock),
    ("j", "Self-Closing", j_selfclosing), ("k", "The Seal", k_seal), ("l", "Sweaty", l_sweaty),
    ("m", "Skyline", m_skyline), ("n", "Afterglow", n_afterglow), ("o", "Self Love", o_selflove),
    ("p", "Date Night", p_datenight), ("q", "Mode Ring", q_modering), ("r", "Maison", r_maison),
    ("s", "Black Metal", s_metal), ("t", "Diner", t_diner),
]


# ================================================================ lockups (all return body, width)

def wm_standard(x, size=132):
    base = 128 + xheight("ExtraBold", size) / 2
    d1, w1 = text_path("fap", "ExtraBold", size, x, base, tracking=-2)
    d2, w2 = text_path("-github", "Medium", size, x + w1 + size * 0.02, base, tracking=-1)
    return path(d1, "@ink") + path(d2, "@sub"), w1 + size * 0.02 + w2


def wm_redacted(x, size=150):
    base = 128 + xheight("ExtraBold", size) / 2
    d1, w1 = text_path("f", "ExtraBold", size, x, base)
    aw, xh = adv("a", "ExtraBold", size), xheight("ExtraBold", size)
    d2, w2 = text_path("p", "ExtraBold", size, x + w1 + aw, base)
    d3, w3 = text_path("-github", "Medium", size, x + w1 + aw + w2 + size * 0.02, base, tracking=-1)
    return (path(f"{d1} {d2}", "@ink") + rect(x + w1 + aw * 0.06, base - xh, aw * 0.88, xh, 3, "@acc") +
            path(d3, "@sub"), w1 + aw + w2 + size * 0.02 + w3)


def wm_code(x, size=120):
    base = 128 + xheight("Mono", size) / 2 + 4
    parts, cx = [], x
    for txt, role in (("<", "h3"), ("fap", "ink"), ("-github", "sub"), (" />", "h3")):
        d, w = text_path(txt, "Mono", size, cx, base)
        parts.append(path(d, "@" + role))
        cx += w
    return "".join(parts), cx - x


def wm_maison(x):
    d1, w1 = text_path("FAP-GITHUB", "Play", 74, x, 146, tracking=13)
    d2, w2 = text_path("EST. 2021  ·  PERSONAL ANALYTICS", "SemiBold", 17, x + 2, 188, tracking=5.5)
    return path(d1, "@ink") + path(d2, "@sub"), max(w1, w2)


def wm_metal(x, size=190):
    base = 160
    d1, w1 = text_path("fap", "Frak", size, x, base)
    d2, w2 = text_path("-github", "Frak", size, x + w1, base)
    return path(d1, "@h3") + path(d2, "@ink"), w1 + w2


def wm_diner(x, size=168):
    base = 150
    d, w = text_path("fap-github", "Script", size, x, base, tracking=-3)
    return path(d, "@ink") + path(swoosh(x + 8, x + w - 10, 205), "@h3"), w


SPECIAL = {"b": (False, wm_redacted), "j": (False, wm_code), "r": (True, wm_maison),
           "s": (False, wm_metal), "t": (False, wm_diner)}


def lockup_body(key, fn, mode):
    with_symbol, wm = SPECIAL.get(key, (True, wm_standard))
    if with_symbol:
        x = 256 + 28
        body, w = wm(x)
        body = fn(mode) + body
    else:
        x = 40
        body, w = wm(x)
    return body, x + w + 40


def main():
    for key, name, fn in CONCEPTS:
        for pal in ("mono", "dark"):
            p = PAL[pal]
            with open(os.path.join(OUT, f"{key}-symbol-{pal}.svg"), "w") as fh:
                fh.write(svg(256, 256, resolve(fn("hex"), p), p["bg"], f"fap-github - {name}"))
            body, w = lockup_body(key, fn, "hex")
            with open(os.path.join(OUT, f"{key}-lockup-{pal}.svg"), "w") as fh:
                fh.write(svg(w, 256, resolve(body, p), p["bg"], f"fap-github - {name}"))
    print("built", len(CONCEPTS), "concepts")


if __name__ == "__main__":
    main()
