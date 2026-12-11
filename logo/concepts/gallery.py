"""Builds the single-file HTML gallery: every concept as an inline SVG sprite whose colours are CSS variables,
so the page can recolour all logos live with a scheme picker.

Run:  python3 logo/concepts/gallery.py <out.html>
"""
import html
import json
import sys

import build

# key: (style label, type filter, joke level 1-3, 16px verdict, idea, watch-out)
INFO = {
    "a": ("Pixel letter", "symbol", 1, "OK",
          "Your initial lit up in a contribution graph, like people who draw pictures in their GitHub history.",
          "Busy at tiny sizes: the grey grid turns to haze, so the favicon would drop the grey squares."),
    "b": ("Wordmark", "lettering", 2, "Weak",
          "The a is censored, just like the [REDACTED] placeholders all over your site.",
          "It's wide, so it gets small as a square icon. Strongest as the name next to another symbol."),
    "c": ("Pictogram", "symbol", 3, "Strong", "The contribution square is a tissue box.",
          "Very obvious. Great if you want a laugh, not one for a CV."),
    "d": ("Pixel art", "symbol", 2, "OK", "One drop, drawn in contribution squares, heating up towards the bottom.",
          "At a glance it can read as a pixel Christmas tree."),
    "e": ("Abstract", "symbol", 1, "OK", "Four bars of a bar chart, crossed out like a tally of five.",
          "The tally reading takes a second, and at 16px it's mostly stripes."),
    "f": ("Pictogram", "symbol", 1, "Strong", "A padlock built from contribution squares: the most private repo you own.",
          "Lock icons are everywhere; the squares are the only thing that makes it yours."),
    "g": ("Pictogram", "character", 2, "Strong",
          "Incognito mode, except the lenses are contribution squares. Private, but tracked.",
          "Close in spirit to the browser incognito icon (that's the joke), so the square lenses have to stay."),
    "h": ("Avatar", "character", 2, "Strong",
          "The default avatar with a censor bar over its eyes: an anonymous contributor.",
          "The silhouette is generic, so all the personality sits in the bar."),
    "i": ("Pictogram", "symbol", 3, "Strong", "A sock whose ribbed cuff is a row of contribution squares.",
          "Some people won't get it. The ones who do will laugh out loud."),
    "j": ("Code wordmark", "lettering", 2, "OK",
          "<fap />: a self-closing tag. Developers get it about one second later.",
          "Code brackets are the most common dev-tool logo going, so the pun has to carry it."),
    "k": ("Badge", "symbol", 1, "Weak",
          "An official-looking seal for very unofficial data: FAP-GITHUB • FULL OBSERVABILITY.",
          "The ring text can't be read below about 48px, so tiny versions only show the middle."),
    "l": ("Mascot", "character", 2, "Strong",
          "A contribution square with an unimpressed face and one bead of sweat.",
          "This is a first sketch of a character; a mascot needs a bit more personality work to feel finished."),
    "m": ("Isometric 3D", "symbol", 1, "OK",
          "Your contribution graph as a tiny 3D city. The tallest tower is your record day.",
          "It needs three shades per colour, so the one-colour version leans on thin gaps."),
    "n": ("Retro", "symbol", 1, "Strong",
          "A synthwave sun in your heat colours, called Afterglow. The logo looks innocent; the name doesn't.",
          "Retro suns are everywhere right now, so it's the most trend-driven option."),
    "o": ("Split shape", "symbol", 2, "Strong", "Half heart, half bar chart: self-love, measured.",
          "Hearts are common, so the bars are what make it yours."),
    "p": ("App icon", "symbol", 2, "Strong", "A calendar with a heart on it: every day is a date with yourself.",
          "Out of context it could pass for a dating or anniversary app."),
    "q": ("Chart + letter", "symbol", 1, "OK", "Your Distribution of Modes donut chart, with an f in the hole.",
          "A letter inside a ring is a common app-icon shape."),
    "r": ("Luxury monogram", "lettering", 1, "OK",
          "Deadpan luxury: a couture monogram and spaced-out serif type for a habit tracker.",
          "It hides the joke completely. That's either the point or the problem."),
    "s": ("Blackletter", "lettering", 1, "Weak", "fap-github as a black-metal band logo.",
          "Blackletter gets muddy when small, and the lone f looks a bit like a dagger."),
    "t": ("Script", "lettering", 1, "OK", "Retro script with a baseball-jersey swoosh, like a 1950s diner sign.",
          "Script lettering is hard to read at 16px."),
}
RECOMMEND = "g"
NEW = set("jklmnopqrst")

# Colour schemes for the picker. Roles: bg, ink (main), sub (secondary text), cold (empty cell), h1..h4 (heat ramp,
# low -> high), acc (censor bars), pop (light detail such as the tissue).
SCHEMES = [
    ("Dashboard", "Your site, dark", "#0A0A0A #FFFFFF #8C8C8C #1E1E1E #FFD700 #FF8C00 #FF4500 #B01208 #FF4500 #FFFFFF"),
    ("Dashboard Light", "Your site, light", "#F0F2F5 #16181D #6B7280 #DADDE2 #FFC300 #FF8C00 #FF4500 #8B0000 #FF4500 #16181D"),
    ("Stat Card", "The purple from your stats card", "#111111 #FFFFFF #8C8C8C #232323 #E2CCFF #C79BFF #A259FF #6C00F8 #A259FF #FFFFFF"),
    ("Classic Green", "Contribution-graph green", "#0D1117 #E6EDF3 #7D8590 #161B22 #0E4429 #006D32 #26A641 #39D353 #39D353 #E6EDF3"),
    ("Neon", "Your pygal NeonStyle chart colours", "#0B0B12 #F8F8F2 #899CA1 #1C1C28 #8CEDFF #B6E354 #FF5995 #9E6FFE #F92672 #F8F8F2"),
    ("Eggplant", "Purples, with a green stem", "#1A0B24 #F3E8FF #A08BB5 #2A1638 #D8B4FE #B47AEA #8B3FD1 #5B1A9A #7BD88F #F3E8FF"),
    ("Vaporwave", "Mall at 3am", "#1B0F2E #FFFB96 #B9A7D9 #2A1B44 #05FFA1 #01CDFE #FF71CE #B967FF #FF71CE #FFFB96"),
    ("Amber CRT", "Old terminal glow", "#120C00 #FFCC66 #9C7A33 #251A05 #FFE08A #FFB000 #FF8A00 #B35C00 #FFB000 #FFE08A"),
    ("Ocean", "Deep teal", "#06141B #E6FBFF #7FA6B3 #0F2530 #A6F0F5 #5CE1E6 #2BB3C0 #1B7F9E #5CE1E6 #E6FBFF"),
    ("Lotion", "Clean, cool blue", "#F6F7FB #151A33 #6A7090 #E1E5F2 #BFD0FF #8AA6FF #4F72FF #1F3FD6 #4F72FF #151A33"),
    ("Blush", "Pinks on pale pink", "#FFF1F3 #2B0A12 #8F5A66 #FADDE3 #FFB3C6 #FF758F #FF4D6D #C9184A #C9184A #2B0A12"),
    ("Mint", "Fresh greens", "#EFFAF5 #08261B #4C7566 #D3EFE3 #9BE7C4 #4FD1A0 #18A874 #0B6E4F #18A874 #08261B"),
    ("Newsprint", "Greys and one red", "#FFFFFF #111111 #6B6B6B #E6E6E6 #BDBDBD #8A8A8A #4D4D4D #111111 #E10600 #111111"),
    ("Hazard", "Warning-label yellow", "#FFD400 #111111 #4A3F00 #EBC300 #FFFFFF #FF8A00 #E5262A #111111 #111111 #111111"),
]
ROLES = ["bg", "ink", "sub", "cold", "h1", "h2", "h3", "h4", "acc", "pop"]


def sprite():
    out = []
    for key, name, fn in build.CONCEPTS:
        out.append(f'<symbol id="s-{key}" viewBox="0 0 256 256">{build.resolve(fn("var"), "var")}</symbol>')
        body, w = build.lockup_body(key, fn, "var")
        out.append(f'<symbol id="l-{key}" viewBox="0 0 {w:.0f} 256">{build.resolve(body, "var")}</symbol>')
    return ('<svg width="0" height="0" style="position:absolute;overflow:hidden" aria-hidden="true" focusable="false">'
            + "".join(out) + "</svg>")


def lockup_width(key):
    fn = dict((k, f) for k, _, f in build.CONCEPTS)[key]
    return build.lockup_body(key, fn, "hex")[1]


def use(key, kind="s", size=None, label=None):
    vb = f"0 0 {lockup_width(key):.0f} 256" if kind == "l" else "0 0 256 256"
    dims = f' width="{size}" height="{size}"' if size else ""
    aria = f' role="img" aria-label="{html.escape(label)}"' if label else ' aria-hidden="true"'
    return f'<svg viewBox="{vb}"{dims}{aria}><use href="#{kind}-{key}"/></svg>'


def meter(level):
    cells = "".join(f'<i class="cell{" on" if n < level else ""}"></i>' for n in range(3))
    label = {1: "Subtle", 2: "Knowing wink", 3: "Full cheek"}[level]
    return f'<span class="meter" title="Joke level: {label}">{cells}<span>{label}</span></span>'


def card(key, name):
    style, typ, level, tiny, idea, risk = INFO[key]
    K = key.upper()
    rec = key == RECOMMEND
    sizes = "".join(use(key, size=s) for s in (64, 32, 16))
    badge = '<span class="pick">My pick</span>' if rec else ('<span class="new">New</span>' if key in NEW else "")
    return f'''
<article class="card{' rec' if rec else ''}" data-level="{level}" data-type="{typ}" id="concept-{key}">
  <div class="tiles">
    <figure class="tile mono">{use(key, label=name + " in black")}</figure>
    <figure class="tile scheme">{use(key, label=name + " in the chosen colours")}</figure>
  </div>
  <figure class="lockup scheme">{use(key, "l", label=name + " with the name")}</figure>
  <div class="sizes"><div class="mono">{sizes}</div><div class="scheme">{sizes}</div></div>
  <div class="meta">
    <div class="titlerow"><h3><span class="letter">{K}</span>{html.escape(name)}</h3>{badge}</div>
    <div class="facts"><span class="kind">{style}</span>{meter(level)}<span class="tiny tiny-{tiny.lower()}">16px: {tiny}</span></div>
    <p class="idea">{html.escape(idea)}</p>
    <p class="risk"><b>Watch out:</b> {html.escape(risk)}</p>
    <button class="star" type="button" id="star-{key}" aria-pressed="false" data-key="{K}" data-name="{html.escape(name)}">
      <svg viewBox="0 0 16 16" aria-hidden="true"><rect x="1" y="1" width="14" height="14" rx="3"/></svg><span>Add to shortlist</span>
    </button>
  </div>
</article>'''


def swatches():
    out = []
    for i, (name, hint, cols) in enumerate(SCHEMES):
        c = cols.split()
        ramp = "".join(f'<i style="background:{x}"></i>' for x in c[4:8])
        out.append(f'<button class="sw" type="button" id="sw-{i}" data-i="{i}" aria-pressed="false" title="{html.escape(hint)}">'
                   f'<span class="ramp" style="background:{c[0]}">{ramp}</span><span class="swn">{html.escape(name)}</span></button>')
    out.append('<button class="sw" type="button" id="sw-custom" data-i="custom" aria-pressed="false" title="Pick your own colours">'
               '<span class="ramp custom-ramp" style="background:var(--custom-bg)"><i style="background:var(--custom-c1)"></i>'
               '<i style="background:color-mix(in oklab, var(--custom-c1) 66%, var(--custom-c2))"></i>'
               '<i style="background:color-mix(in oklab, var(--custom-c1) 33%, var(--custom-c2))"></i>'
               '<i style="background:var(--custom-c2)"></i></span><span class="swn">Make your own</span></button>')
    return "".join(out)


def tabs():
    return "".join(f'<a class="tab" href="#concept-{k}"><span class="ficon scheme">{use(k, size=14)}</span>'
                   f'<span>{k.upper()} · fap-github</span></a>' for k, _, _ in build.CONCEPTS)


PAGE = r'''<title>fap-github Logo Concepts</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@500;700;800&family=Inter:wght@400;500;600&family=Inconsolata:wght@500;700&display=swap">
<style>
/* Layout: intro + recommendation, a sticky colour-scheme bar, then a wall of concept cards; shortlist docks at the bottom.
   Dark-first, taken from the dashboard itself (#0a0a0a page, #111 cards, purple stat accent, heat-ramp squares).
   Logo colours live in --c-* variables: .mono tiles pin them to black/white, .scheme tiles use the picked scheme. */
:root {
  --bg: #0a0a0a; --card: #111111; --line: #262a31; --fg: #f4f4f5; --muted: #9a9aa3;
  --accent: #a259ff; --accent-ink: #ffffff; --chip: #1e1e1e; --hot: #ff8c00;
  --display: "Montserrat", "Helvetica Neue", Arial, sans-serif;
  --body: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif;
  --mono: "Inconsolata", ui-monospace, "SFMono-Regular", Menlo, monospace;
  --c-bg: #0A0A0A; --c-ink: #FFFFFF; --c-sub: #8C8C8C; --c-cold: #1E1E1E; --c-h1: #FFD700; --c-h2: #FF8C00;
  --c-h3: #FF4500; --c-h4: #B01208; --c-acc: #FF4500; --c-pop: #FFFFFF;
  --custom-bg: #101418; --custom-ink: #FFFFFF; --custom-c1: #7CFFCB; --custom-c2: #FF3CAC;
  color-scheme: dark;
}
@media (prefers-color-scheme: light) {
  :root:not([data-theme="dark"]) { --bg: #f0f2f5; --card: #ffffff; --line: #dfe3e8; --fg: #1d1f23; --muted: #5d6470;
    --accent: #6c00f8; --chip: #e3e6ea; --hot: #e06a00; color-scheme: light; }
}
:root[data-theme="light"] { --bg: #f0f2f5; --card: #ffffff; --line: #dfe3e8; --fg: #1d1f23; --muted: #5d6470;
  --accent: #6c00f8; --chip: #e3e6ea; --hot: #e06a00; color-scheme: light; }

* { box-sizing: border-box; }
body { background: var(--bg); color: var(--fg); font: 15px/1.55 var(--body); }
.wrap { max-width: 1240px; margin: 0 auto; padding-block: 40px 120px;
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }
.mono { --c-bg: #FFFFFF; --c-paper: #FFFFFF; --c-ink: #111111; --c-sub: #111111; --c-cold: #E2E2E2; --c-h1: #111111;
  --c-h2: #111111; --c-h3: #111111; --c-h4: #111111; --c-acc: #111111; --c-pop: #111111; background: #FFFFFF; }
.scheme { --c-paper: var(--c-bg); background: var(--c-bg); }

header { display: grid; gap: 28px; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); align-items: start; }
@media (max-width: 860px) { header { grid-template-columns: minmax(0, 1fr); } }
.eyebrow { font: 700 12px/1 var(--mono); letter-spacing: .12em; text-transform: uppercase; color: var(--muted); }
h1 { font: 800 clamp(30px, 5vw, 52px)/1.04 var(--display); letter-spacing: -.02em; margin: 10px 0 14px; text-wrap: balance; }
.redact { display: inline-block; width: .56em; height: .52em; background: var(--fg); border-radius: 3px; vertical-align: baseline; }
.redact.sm { border-radius: 2px; }
.intro p { margin: 0 0 10px; max-width: 60ch; color: var(--muted); }
.intro p b { color: var(--fg); font-weight: 600; }
.pickbox { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 22px; display: grid; gap: 12px; }
.pickbox h2 { font: 700 13px/1 var(--mono); letter-spacing: .1em; text-transform: uppercase; color: var(--accent); margin: 0; }
.pickbox .big { font: 700 22px/1.25 var(--display); margin: 0; text-wrap: balance; color: var(--fg); }
.pickbox p { margin: 0; color: var(--muted); }
.pickbox p b { color: var(--fg); font-weight: 600; }
.pickbox ul { margin: 0; padding-left: 18px; color: var(--muted); display: grid; gap: 4px; }
.pickbox a { color: var(--fg); }

body::before { content: ""; position: fixed; inset: 0 0 auto; height: env(safe-area-inset-top, 0px); z-index: 10; background: var(--bg); }
.picker { position: sticky; top: env(safe-area-inset-top, 0px); z-index: 5; margin: 36px 0 0; padding-block: 12px;
  background: color-mix(in srgb, var(--bg) 94%, transparent); backdrop-filter: blur(8px); border-bottom: 1px solid var(--line); }
.picker-row { display: flex; align-items: flex-start; gap: 12px; }
.picker-row .label { padding-top: 12px; }
.picker .label { font: 700 12px/1.2 var(--mono); letter-spacing: .1em; text-transform: uppercase; color: var(--muted); flex: none; }
.swatches { display: flex; flex-wrap: wrap; gap: 8px; padding: 2px; min-width: 0; }
@media (max-width: 700px) { .swatches { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: thin; } }
.sw { flex: none; display: flex; align-items: center; gap: 8px; padding: 5px 10px 5px 5px; border-radius: 10px; border: 1px solid var(--line);
  background: var(--card); color: var(--fg); font: 600 12.5px/1 var(--body); cursor: pointer; white-space: nowrap; }
.sw[aria-pressed="true"] { border-color: var(--fg); box-shadow: 0 0 0 1px var(--fg); }
.ramp { display: grid; grid-template-columns: repeat(4, 7px); gap: 2px; padding: 5px; border-radius: 6px; box-shadow: inset 0 0 0 1px rgba(127,127,127,.25); }
.ramp i { width: 7px; height: 14px; border-radius: 2px; display: block; }
.custom[hidden], .card[hidden], .empty[hidden] { display: none; }
.custom { display: flex; flex-wrap: wrap; gap: 8px 16px; padding-top: 10px; align-items: center; }
.custom label { display: inline-flex; align-items: center; gap: 8px; font: 500 13px/1 var(--body); color: var(--muted); }
.custom input[type="color"] { width: 34px; height: 26px; padding: 0; border: 1px solid var(--line); border-radius: 6px; background: none; cursor: pointer; }

.section-h { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin: 34px 0 14px; }
.section-h h2 { font: 700 20px/1.2 var(--display); margin: 0; }
.section-h p { margin: 0; color: var(--muted); font-size: 14px; }
.tabbar-scroll { overflow-x: auto; border-radius: 12px; }
.tabbar { display: flex; gap: 2px; background: #1b1c1f; padding: 8px 8px 0; min-width: max-content; border-radius: 12px; }
.tab { display: flex; align-items: center; gap: 8px; padding: 9px 14px; background: #2a2b2f; color: #d9d9de; border-radius: 9px 9px 0 0;
  font: 500 13px/1 var(--body); text-decoration: none; white-space: nowrap; }
.tab:hover, .tab:focus-visible { background: #35363b; outline: none; }
.ficon { width: 16px; height: 16px; border-radius: 4px; display: grid; place-items: center; }
.ficon svg { display: block; }

.filters { display: flex; flex-wrap: wrap; gap: 8px 18px; align-items: center; }
.fgroup { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.fgroup > span { font: 700 11.5px/1 var(--mono); letter-spacing: .08em; text-transform: uppercase; color: var(--muted); margin-right: 2px; }
.chip { font: 600 13px/1 var(--body); padding: 8px 12px; border-radius: 999px; border: 1px solid var(--line); background: var(--card); color: var(--fg); cursor: pointer; }
.chip[aria-pressed="true"] { background: var(--fg); color: var(--bg); border-color: var(--fg); }
.chip:focus-visible, .star:focus-visible, .copy:focus-visible, .sw:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.count { font: 500 13px/1 var(--mono); color: var(--muted); }

.grid { display: grid; gap: 18px; grid-template-columns: repeat(3, minmax(0, 1fr)); }
@media (max-width: 1040px) { .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 640px) { .grid { grid-template-columns: minmax(0, 1fr); } }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 16px; overflow: hidden; display: flex; flex-direction: column; min-width: 0; scroll-margin-top: 90px; }
.card.rec { border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent); }
.tiles { display: grid; grid-template-columns: 1fr 1fr; }
.tile { margin: 0; aspect-ratio: 1; display: grid; place-items: center; padding: 14%; max-width: 100%; }
.tile svg { width: 100%; height: auto; display: block; aspect-ratio: 1; }
.lockup { margin: 0; padding: 14px 18px; height: 84px; display: flex; align-items: center; border-top: 1px solid rgba(127,127,127,.15); }
.lockup svg { height: 56px; width: auto; max-width: 100%; display: block; }
.sizes { display: grid; grid-template-columns: 1fr 1fr; }
.sizes > div { display: flex; align-items: flex-end; gap: 14px; padding: 12px 14px; }
.sizes svg { display: block; flex: none; }
.meta { padding: 16px 18px 18px; display: grid; gap: 10px; flex: 1; align-content: start; }
.titlerow { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.meta h3 { font: 700 18px/1.2 var(--display); margin: 0; display: flex; align-items: center; gap: 10px; }
.letter { font: 700 13px/1 var(--mono); width: 26px; height: 26px; display: grid; place-items: center; border-radius: 6px; background: var(--chip); color: var(--fg); }
.pick, .new { font: 700 11px/1 var(--mono); letter-spacing: .1em; text-transform: uppercase; padding: 6px 8px; border-radius: 6px; }
.pick { color: var(--accent-ink); background: var(--accent); }
.new { color: var(--fg); background: var(--chip); }
.facts { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; font: 500 13px/1 var(--mono); color: var(--muted); }
.meter { display: inline-flex; align-items: center; gap: 3px; }
.meter .cell { width: 11px; height: 11px; border-radius: 3px; background: var(--chip); display: inline-block; }
.meter .cell.on { background: var(--hot); }
.meter span { margin-left: 6px; }
.tiny-strong { color: var(--fg); }
.idea { margin: 0; font-size: 15px; }
.risk { margin: 0; font-size: 13.5px; color: var(--muted); }
.risk b { color: var(--fg); font-weight: 600; }
.star { justify-self: start; display: inline-flex; align-items: center; gap: 8px; margin-top: 4px; font: 600 13px/1 var(--body); padding: 9px 12px 9px 10px;
  border-radius: 9px; border: 1px solid var(--line); background: transparent; color: var(--fg); cursor: pointer; }
.star svg { width: 14px; height: 14px; fill: var(--chip); stroke: var(--muted); stroke-width: 1; }
.star[aria-pressed="true"] { border-color: var(--hot); }
.star[aria-pressed="true"] svg { fill: var(--hot); stroke: var(--hot); }
.empty { color: var(--muted); padding: 30px 0; }

.dock { position: fixed; left: 0; right: 0; bottom: 0; z-index: 6; background: color-mix(in srgb, var(--card) 92%, transparent); backdrop-filter: blur(8px);
  border-top: 1px solid var(--line); padding-block: 12px calc(12px + env(safe-area-inset-bottom, 0px));
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }
.dock-in { max-width: 1240px; margin: 0 auto; display: flex; flex-wrap: wrap; align-items: center; gap: 10px 16px; }
.dock .label { font: 700 12px/1 var(--mono); letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
.dock output { font: 500 14px/1.4 var(--body); flex: 1; min-width: 0; }
.dock output:empty::before { content: "Nothing yet. Tap \201CAdd to shortlist\201D on the ones you like."; color: var(--muted); }
.copy { font: 600 13px/1 var(--body); padding: 10px 14px; border-radius: 9px; border: 0; background: var(--accent); color: var(--accent-ink); cursor: pointer; }
.copy:disabled { opacity: .45; cursor: default; }
.hint { font-size: 12.5px; color: var(--muted); }
#reply-text { position: absolute; left: -9999px; }
@media (prefers-reduced-motion: no-preference) { .tile, .lockup, .sizes > div { transition: background-color .25s ease; } }
</style>

__SPRITE__
<div class="wrap">
  <header>
    <div class="intro">
      <div class="eyebrow">Logo concepts · round 2 · 20 directions</div>
      <h1>f<span class="redact" aria-label="a"></span>p-github needs a face</h1>
      <p>Each concept is shown in <b>plain black</b> (the test every logo has to pass) and in <b>whichever colour scheme you pick</b> in the bar below. It starts on your dashboard's own heat colours.</p>
      <p>Under each one: the logo next to the name, and the real <b>64, 32 and 16 pixel</b> sizes, because 16px is how it'll look as a browser tab icon.</p>
      <p>The <b>joke level</b> squares tell you how loudly each one says what the project is about. The 11 marked <b>New</b> were added in this round.</p>
    </div>
    <aside class="pickbox" aria-labelledby="pick-h">
      <h2 id="pick-h">My recommendation</h2>
      <p class="big">Still G · Incognito</p>
      <p>It's the whole project in one picture: the thing everyone does in incognito mode, <b>tracked like GitHub commits</b>. It's clear at 16px, works in plain black, and the lenses take any colour scheme.</p>
      <p><b>Best of the new batch:</b> <a href="#concept-l">L · Sweaty</a>. A mascot gets you a README face, stickers and a 404 page for free. <a href="#concept-o">O · Self Love</a> is the runner-up.</p>
      <ul>
        <li>Mix and match: any icon works with the <a href="#concept-b">B · Redacted</a> name (f<span class="redact sm" aria-label="a"></span>p-github).</li>
        <li>Want it to match the heatmap exactly? <a href="#concept-a">A · Contribution f</a></li>
        <li>Want the quietest one? <a href="#concept-r">R · Maison</a> or <a href="#concept-f">F · Private Repo</a></li>
        <li>Want people to laugh out loud? <a href="#concept-c">C · Tissue Box</a></li>
      </ul>
    </aside>
  </header>

  <div class="picker" role="region" aria-label="Colour scheme">
    <div class="picker-row">
      <span class="label">Colours</span>
      <div class="swatches" role="group" aria-label="Colour schemes">__SWATCHES__</div>
    </div>
    <div class="custom" id="custom" hidden>
      <label for="cc-bg">Background <input type="color" id="cc-bg" value="#101418"></label>
      <label for="cc-ink">Text <input type="color" id="cc-ink" value="#ffffff"></label>
      <label for="cc-c1">Ramp from <input type="color" id="cc-c1" value="#7cffcb"></label>
      <label for="cc-c2">to <input type="color" id="cc-c2" value="#ff3cac"></label>
    </div>
  </div>

  <div class="section-h">
    <h2>As a browser tab</h2>
    <p>Real 16px icons on a tile in your scheme. Click one to jump to it.</p>
  </div>
  <div class="tabbar-scroll"><nav class="tabbar" aria-label="Concepts as browser tabs">__TABS__</nav></div>

  <div class="section-h">
    <h2>All twenty <span class="count" id="count"></span></h2>
    <div class="filters">
      <div class="fgroup" role="group" aria-label="Filter by joke level"><span>Joke</span>
        <button class="chip" type="button" id="j-0" data-f="level" data-v="0" aria-pressed="true">Any</button>
        <button class="chip" type="button" id="j-1" data-f="level" data-v="1" aria-pressed="false">Subtle</button>
        <button class="chip" type="button" id="j-2" data-f="level" data-v="2" aria-pressed="false">Wink</button>
        <button class="chip" type="button" id="j-3" data-f="level" data-v="3" aria-pressed="false">Cheeky</button>
      </div>
      <div class="fgroup" role="group" aria-label="Filter by kind"><span>Kind</span>
        <button class="chip" type="button" id="t-0" data-f="type" data-v="0" aria-pressed="true">Any</button>
        <button class="chip" type="button" id="t-s" data-f="type" data-v="symbol" aria-pressed="false">Symbols</button>
        <button class="chip" type="button" id="t-c" data-f="type" data-v="character" aria-pressed="false">Characters</button>
        <button class="chip" type="button" id="t-l" data-f="type" data-v="lettering" aria-pressed="false">Lettering</button>
      </div>
    </div>
  </div>
  <section class="grid" id="grid">__CARDS__</section>
  <p class="empty" id="empty" hidden>No concepts match both filters. Try "Any" on one of them.</p>
</div>

<div class="dock" role="region" aria-label="Your shortlist">
  <div class="dock-in">
    <span class="label">Shortlist</span>
    <output id="shortlist" aria-live="polite"></output>
    <span class="hint" id="copy-hint">Copy it, then paste it into Claude Code.</span>
    <button class="copy" type="button" id="copy" disabled>Copy my reply</button>
    <textarea id="reply-text" aria-hidden="true" tabindex="-1" readonly></textarea>
  </div>
</div>

<script>
(function () {
  var SCHEMES = __SCHEMES__;
  var ROLES = ["bg", "ink", "sub", "cold", "h1", "h2", "h3", "h4", "acc", "pop"];
  var root = document.documentElement;
  function store(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function load(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }

  /* ---- colour schemes ---- */
  var sws = Array.prototype.slice.call(document.querySelectorAll(".sw"));
  var custom = document.getElementById("custom");
  var inputs = { bg: "cc-bg", ink: "cc-ink", c1: "cc-c1", c2: "cc-c2" };
  var schemeName = "Dashboard";
  function setVar(role, v) { root.style.setProperty("--c-" + role, v); }
  function applyCustom() {
    var v = {};
    Object.keys(inputs).forEach(function (k) { v[k] = document.getElementById(inputs[k]).value; root.style.setProperty("--custom-" + k, v[k]); });
    setVar("bg", v.bg); setVar("ink", v.ink); setVar("pop", v.ink);
    setVar("sub", "color-mix(in oklab, " + v.ink + " 55%, " + v.bg + ")");
    setVar("cold", "color-mix(in oklab, " + v.bg + " 86%, " + v.ink + ")");
    setVar("h1", v.c1); setVar("h4", v.c2); setVar("acc", v.c2);
    setVar("h2", "color-mix(in oklab, " + v.c1 + " 66%, " + v.c2 + ")");
    setVar("h3", "color-mix(in oklab, " + v.c1 + " 33%, " + v.c2 + ")");
    store("fap-logo-custom", JSON.stringify(v));
  }
  function pick(i) {
    sws.forEach(function (b) { b.setAttribute("aria-pressed", b.dataset.i === String(i) ? "true" : "false"); });
    custom.hidden = i !== "custom";
    if (i === "custom") { applyCustom(); schemeName = "my own colours"; }
    else {
      var s = SCHEMES[+i];
      ROLES.forEach(function (r, n) { setVar(r, s[2][n]); });
      schemeName = s[0];
    }
    store("fap-logo-scheme", String(i));
    renderShortlist();
  }
  sws.forEach(function (b) { b.addEventListener("click", function () { pick(b.dataset.i === "custom" ? "custom" : +b.dataset.i); }); });
  Object.keys(inputs).forEach(function (k) { document.getElementById(inputs[k]).addEventListener("input", applyCustom); });
  try {
    var saved = JSON.parse(load("fap-logo-custom") || "null");
    if (saved) Object.keys(inputs).forEach(function (k) { if (saved[k]) document.getElementById(inputs[k]).value = saved[k]; });
  } catch (e) {}
  Object.keys(inputs).forEach(function (k) { root.style.setProperty("--custom-" + k, document.getElementById(inputs[k]).value); });

  /* ---- filters ---- */
  var chips = Array.prototype.slice.call(document.querySelectorAll(".chip"));
  var cards = Array.prototype.slice.call(document.querySelectorAll(".card"));
  var filt = { level: "0", type: "0" };
  function applyFilters() {
    var shown = 0;
    cards.forEach(function (c) {
      var ok = (filt.level === "0" || c.dataset.level === filt.level) && (filt.type === "0" || c.dataset.type === filt.type);
      c.hidden = !ok; if (ok) shown++;
    });
    document.getElementById("count").textContent = shown === cards.length ? "" : "(" + shown + " shown)";
    document.getElementById("empty").hidden = shown > 0;
  }
  chips.forEach(function (c) {
    c.addEventListener("click", function () {
      chips.forEach(function (o) { if (o.dataset.f === c.dataset.f) o.setAttribute("aria-pressed", o === c ? "true" : "false"); });
      filt[c.dataset.f] = c.dataset.v; applyFilters();
    });
  });

  /* ---- shortlist ---- */
  var KEY = "fap-logo-shortlist";
  var picked = [];
  try { picked = JSON.parse(load(KEY) || "[]"); } catch (e) { picked = []; }
  var stars = Array.prototype.slice.call(document.querySelectorAll(".star"));
  var out = document.getElementById("shortlist"), copyBtn = document.getElementById("copy"), hint = document.getElementById("copy-hint");
  var names = {};
  stars.forEach(function (b) { names[b.dataset.key] = b.dataset.name; });
  picked = picked.filter(function (k) { return names[k]; });
  function reply() {
    if (!picked.length) return "";
    var list = picked.map(function (k) { return k + " (" + names[k] + ")"; });
    var col = schemeName === "Dashboard" ? "" : " I liked the " + schemeName + " colours.";
    return (picked.length === 1 ? "Let's go with " + list[0] + "." : "I like " + list.join(", ") + ". Help me pick between them.") + col;
  }
  function renderShortlist() {
    picked.sort();
    stars.forEach(function (b) {
      var on = picked.indexOf(b.dataset.key) > -1;
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.querySelector("span").textContent = on ? "On your shortlist" : "Add to shortlist";
    });
    out.textContent = reply();
    copyBtn.disabled = !picked.length;
    store(KEY, JSON.stringify(picked));
  }
  stars.forEach(function (b) {
    b.addEventListener("click", function () {
      var k = b.dataset.key, i = picked.indexOf(k);
      if (i > -1) picked.splice(i, 1); else picked.push(k);
      renderShortlist();
    });
  });
  copyBtn.addEventListener("click", function () {
    var text = reply();
    function fallback() {
      var ta = document.getElementById("reply-text");
      ta.value = text; ta.select();
      hint.textContent = "Couldn't copy automatically. Select the text on the left and copy it.";
    }
    try { navigator.clipboard.writeText(text).then(function () { hint.textContent = "Copied. Paste it into Claude Code."; }, fallback); }
    catch (e) { fallback(); }
  });

  var s0 = load("fap-logo-scheme");
  pick(s0 === "custom" ? "custom" : (s0 !== null && SCHEMES[+s0] ? +s0 : 0));
  applyFilters();
})();
</script>
'''


def main(out):
    schemes = [[n, h, c.split()] for n, h, c in SCHEMES]
    page = (PAGE.replace("__SPRITE__", sprite()).replace("__SWATCHES__", swatches()).replace("__TABS__", tabs())
            .replace("__CARDS__", "".join(card(k, n) for k, n, _ in build.CONCEPTS))
            .replace("__SCHEMES__", json.dumps(schemes)))
    with open(out, "w") as fh:
        fh.write(page)
    print("wrote", out, f"{len(page) / 1024:.0f} KB")


if __name__ == "__main__":
    main(sys.argv[1])
