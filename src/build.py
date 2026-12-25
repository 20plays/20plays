#!/usr/bin/env python3
"""Draws every picture in the README into ../assets.

    pip install uharfbuzz && python3 src/build.py

GitHub strips CSS and JavaScript from READMEs, so everything here is a
self-contained animated SVG. Text is drawn as outlines, because pictures
can't load web fonts. To add a project: add it to SIGNS, run this, then
put the new picture in README.md.
"""
import random, re
from html import escape
from pathlib import Path

import uharfbuzz as hb

HERE = Path(__file__).parent
OUT = HERE.parent / "assets"

TAGLINE = "Hawaiian rolls are pretty good"
SERVICES = ["Linux", "Networking", "Self-hosting"]

GREEN, BLUE, BROWN, YELLOW = "#00694f", "#0c4da2", "#6b3f1d", "#ffc82e"

# file name: (colour, title, logo, text)
SIGNS = {
    "telium": (GREEN, "Telium", "telium", "Decentralized, federated Discord alternative."),
    "rufix": (GREEN, "Rufix", "rufix", "Bootable USB creator similar to Rufus, made for Linux, and with extra features."),
    "coresplit": (GREEN, "CoreSplit", "coresplit", "Play videogames without other processes making you lag."),
    "livetube": (GREEN, "LiveTube", "livetube", "An Android app for playing YouTube in the background or with the screen off."),
    "inferencebuddy": (GREEN, "InferenceBuddy", "inferencebuddy", "Share your AI machine with friends while you’re away, and use theirs when you need it."),
    "buddybackup": (GREEN, "Buddybackup", "buddybackup", "Back up the files you can’t afford to lose and let a few friends keep encrypted copies."),
    "vice": (BLUE, "Vice", "vice", "Added a system tray icon, and fixed an install script bug that prevented many from installing it."),
    "vela": (BLUE, "Vela DE", "vela", "Fixed Xwayland quirks and a KWallet crash."),
    "website": (BROWN, "20plays.com", "catsmall", "More stuff lives here."),
    "gists": (BROWN, "GitHub Gists", None, "And more over here."),
}
# signs that share a row share a height
ROWS = [("telium", "rufix"), ("coresplit", "livetube"), ("inferencebuddy", "buddybackup"), ("vice", "vela"), ("website", "gists")]


# ── text ────────────────────────────────────────────────────

FONTS = {w: hb.Font(hb.Face(hb.Blob.from_file_path(str(HERE / f"fonts/overpass-{w}.ttf")))) for w in (500, 700, 800, 900)}


def shape(s, size, weight, spacing=0):
    """Returns (path data, width) for one line of text starting at 0,0."""
    font = FONTS[weight]
    buf = hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    k, x, out = size / font.face.upem, 0, []
    n = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        ox, oy = x + pos.x_offset * k, pos.y_offset * k
        pt = lambda *c: " ".join(n(ox + v * k) if i % 2 == 0 else n(-oy - v * k) for i, v in enumerate(c))
        pen = hb.DrawFuncs()
        pen.set_move_to_func(lambda a, b, _: out.append("M" + pt(a, b)))
        pen.set_line_to_func(lambda a, b, _: out.append("L" + pt(a, b)))
        pen.set_quadratic_to_func(lambda a, b, c, d, _: out.append("Q" + pt(a, b, c, d)))
        pen.set_cubic_to_func(lambda a, b, c, d, e, f, _: out.append("C" + pt(a, b, c, d, e, f)))
        pen.set_close_path_func(lambda _: out.append("Z"))
        font.draw_glyph(info.codepoint, pen, None)
        x += pos.x_advance * k + spacing * size
    return "".join(out), x - spacing * size


def text(s, x, y, size, weight=500, fill="#fff", spacing=0, anchor="start"):
    d, w = shape(s, size, weight, spacing)
    x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
    return f'<path transform="translate({x:.1f} {y})" fill="{fill}" d="{d}"/>'


def wrap(s, size, weight, width):
    lines = [""]
    for word in s.split():
        trial = f"{lines[-1]} {word}".strip()
        if shape(trial, size, weight)[1] <= width:
            lines[-1] = trial
        else:
            lines.append(word)
    return lines


def balanced(s, size, weight, width):
    """Wraps without leaving a lonely word on the last line."""
    best = wrap(s, size, weight, width)
    for w in range(width, 100, -10):
        lines = wrap(s, size, weight, w)
        if len(lines) > len(best):
            break
        fit = lines
    return fit


# ── parts ───────────────────────────────────────────────────

def art(name, x, y, w, h, extra=""):
    """Drops a picture from src/art into a box, keeping its proportions."""
    s = (HERE / f"art/{name}.svg").read_text()
    s = re.sub(r"<\?xml.*?\?>|<!--.*?-->", "", s, flags=re.S).strip()
    head, body = re.match(r"<svg(.*?)>(.*)</svg>", s, re.S).groups()
    box = re.search(r'viewBox="(.*?)"', head)
    box = box[1] if box else "0 0 {} {}".format(*(re.search(rf'\b{a}="([\d.]+)', head)[1] for a in ("width", "height")))
    return f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="{box}" {extra}>{body}</svg>'


def panel(x, y, w, h, colour, s=1):
    """A highway sign: coloured edge, white line, coloured face."""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{18*s}" fill="{colour}"/>'
            f'<rect x="{x+9*s}" y="{y+9*s}" width="{w-18*s}" height="{h-18*s}" rx="{10*s}" fill="none" stroke="#fff" stroke-width="{4*s}"/>')


def beam(y, w, h=34):
    """The steel truss the signs hang from."""
    zig = "".join(f"M{x} {y+h}l{h*.6:.0f} {-h}l{h*.6:.0f} {h}" for x in range(-10, w, round(h * 1.2)))
    return (f'<path d="{zig}" fill="none" stroke="#6b678c" stroke-width="5"/>'
            f'<path d="M0 {y+3}H{w}M0 {y+h-3}H{w}" stroke="#8a86a8" stroke-width="6"/>')


def save(name, w, h, body, title, style="", defs=""):
    calm = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}" if style else ""
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
        f"<title>{escape(title)}</title>" + (f"<style>{style}{calm}</style>" if style else "")
        + (f"<defs>{defs}</defs>" if defs else "") + body + "</svg>\n")


# ── the drive ───────────────────────────────────────────────

W, H, HORIZON = 1200, 560, 428
SKY = {
    "night": [(0, "#1a1156"), (.45, "#5b2aa0"), (.8, "#ff5a92"), (1, "#ffc487")],
    "day": [(0, "#2a5cc8"), (.45, "#8f8df0"), (.76, "#ffb0b0"), (1, "#ffe3a1")],
}
HERO_CSS = """
.spin{animation:spin 9s linear infinite}
.wheel{animation:spin .9s linear infinite}
.far{animation:pass 150s linear infinite}
.near{animation:pass 70s linear infinite}
.hills{animation:pass 240s linear infinite}
.dash{animation:dash .75s linear infinite}
.cat{animation:sway 2.6s ease-in-out infinite alternate}
.car{animation:bump .9s ease-in-out infinite alternate}
.tw{animation:tw 3s ease-in-out infinite alternate}
.shoot{opacity:0;animation:shoot 11s linear 3s infinite}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes pass{to{transform:translateX(-1200px)}}
@keyframes dash{to{transform:translateX(-200px)}}
@keyframes sway{from{transform:rotate(-5deg)}to{transform:rotate(4deg)}}
@keyframes bump{to{transform:translateY(-1.5px)}}
@keyframes tw{to{opacity:.15}}
@keyframes shoot{0%{opacity:0;transform:none}1%{opacity:1}6%,100%{opacity:0;transform:translate(-320px,130px)}}
""".replace("\n", "")


def mill(rnd, x, base, h):
    y, r, turn = base - h, h * .56, rnd.randrange(120)
    blades = "".join(f'<path transform="rotate({a+turn})" d="M0 0l{r*.09:.1f} {-r*.2:.1f}L{r*.02:.1f} {-r:.1f}l{-r*.05:.1f} {r*.8:.1f}z"/>' for a in (0, 120, 240))
    return (f'<g transform="translate({x:.0f} {y:.0f})"><path d="M{-h*.018:.1f} 0h{h*.036:.1f}l{h*.018:.1f} {h}h{-h*.072:.1f}z"/>'
            f'<g class="spin" style="animation-delay:-{turn/10}s">{blades}</g><circle r="{h*.03:.1f}"/></g>')


def loop(cls, colour, body):
    """A strip of scenery drawn twice, so it can slide past forever."""
    return f'<g class="{cls}" fill="{colour}">{body}<g transform="translate({W})">{body}</g></g>'


ICONS = [
    '<rect x="2" y="5" width="36" height="30" rx="5"/><path d="M9 14l7 6-7 6M20 27h10"/>',
    '<circle cx="20" cy="8" r="5.500"/><circle cx="7" cy="32" r="5.500"/><circle cx="33" cy="32" r="5.500"/><path d="M17 13l-7 14M23 13l7 14M13 32h14"/>',
    '<rect x="3" y="4" width="34" height="14" rx="3"/><rect x="3" y="22" width="34" height="14" rx="3"/><path d="M10 11h8M10 29h8M29 11h1M29 29h1"/>',
]


def hero(mode):
    rnd = random.Random(7)
    night = mode == "night"
    stops = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in SKY[mode])
    defs = (f'<linearGradient id="sky" x2="0" y2="1">{stops}</linearGradient>'
            '<linearGradient id="beam"><stop stop-color="#fff2b8" stop-opacity=".75"/><stop offset=".55" stop-color="#fff2b8" stop-opacity=".22"/><stop offset="1" stop-color="#fff2b8" stop-opacity="0"/></linearGradient>'
            '<linearGradient id="tail" x1="1" x2="0"><stop stop-color="#ff2b2b" stop-opacity=".65"/><stop offset="1" stop-color="#ff2b2b" stop-opacity="0"/></linearGradient>'
            '<linearGradient id="shot" x2="1"><stop stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="22"/></clipPath>')
    b = [f'<rect width="{W}" height="{HORIZON+4}" fill="url(#sky)"/>']
    if night:
        for i in range(120):
            tw = f' class="tw" style="animation-delay:-{rnd.random()*6:.1f}s"' if i % 4 == 0 else ""
            b.append(f'<circle{tw} cx="{rnd.random()*W:.0f}" cy="{rnd.random()**1.4*330:.0f}" r="{.7+rnd.random()*1.4:.1f}" fill="#fff" opacity="{.35+rnd.random()*.65:.2f}"/>')
        b.append('<g class="shoot"><path d="M900 290l90-37" stroke="url(#shot)" stroke-width="3" stroke-linecap="round"/></g>')
    b.append(loop("far", "#3b2378" if night else "#6f62b8", "".join(mill(rnd, 30 + i * 145 + rnd.random() * 50, HORIZON, 110 + rnd.random() * 70) for i in range(8))))
    ridge = "".join(f"L{x} {HORIZON-h}" for x, h in ((0, 18), (100, 32), (210, 20), (350, 42), (490, 23), (650, 36), (790, 17), (950, 40), (1080, 22), (1200, 18)))
    b.append(loop("hills", "#1b1150" if night else "#40348a", f"<path d='M0 {HORIZON+4}{ridge}h1V{HORIZON+4}z'/>"))
    b.append(loop("near", "#150d42" if night else "#2b2068", "".join(mill(rnd, 150 + i * 400 + rnd.random() * 90, HORIZON + 4, 225 + rnd.random() * 60) for i in range(3))))
    b.append(f'<rect y="{HORIZON}" width="{W}" height="{H}" fill="#0b0826"/><rect y="452" width="{W}" height="120" fill="#1a1638"/><rect y="450" width="{W}" height="4" fill="#cfc9ea"/>')
    b.append('<g class="dash" fill="%s">%s</g>' % (YELLOW, "".join(f'<rect x="{x}" y="529" width="90" height="7"/>' for x in range(0, W + 201, 200))))

    # the gantry
    b.append(beam(58, W))
    b.append(panel(56, 30, 748, 246, GREEN))
    b.append(text("20plays", 88, 184, 170, 900, spacing=-.055))
    b.append('<g transform="translate(684 80) scale(.84)"><rect width="106" height="68" rx="5" fill="#fff"/><path d="M0 7.600h106M0 23h106M0 38h106M0 53h106" stroke="#c8202f" stroke-width="7.600"/>'
             '<path d="M0 63.500h106" stroke="#c8202f" stroke-width="6"/><rect width="48" height="34.500" rx="4" fill="#26367d"/><g fill="#fff">'
             + "".join(f'<circle cx="{7+c*11.3:.1f}" cy="{6+r*7.5}" r="2"/>' for r in range(4) for c in range(4)) + "</g></g>")
    b.append(text(TAGLINE, 94, 247, 35, 700))
    b.append(panel(832, 36, 312, 222, BLUE))
    for i, (icon, s) in enumerate(zip(ICONS, SERVICES)):
        y = 62 + i * 60
        b.append(f'<g transform="translate(862 {y+4})" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round">{icon}</g>' + text(s, 920, y + 36, 34, 800))

    # the car, and the cat
    cw, cx, cy = 450, 120, 384
    k = cw / 1000
    at = lambda px, py: f"translate({cx+px*k:.1f} {cy+py*k:.1f})"
    glow = "" if night else ' opacity=".45"'
    b.append(f'<g class="car"><g{glow}><path d="M{cx+975*k:.0f} {cy+166*k:.0f}l430 34v66l-430 -84z" fill="url(#beam)"/><path d="M{cx+20*k:.0f} {cy+140*k:.0f}v30l-230 62v-44z" fill="url(#tail)"/></g>')
    b.append(f'<g transform="translate({cx+505*k:.0f} {cy+40*k:.0f})"><g class="cat">{art("cat", -61, -108, 122, 109)}</g></g>')
    b.append(art("car", cx, cy, cw, round(292 * k)))
    for px in (237, 817):
        spokes = "".join(f'<path transform="rotate({a})" d="M-4 -8L-6 -39H6L4 -8z"/>' for a in range(0, 360, 72))
        b.append(f'<g transform="{at(px, 222)} scale({k})"><g class="wheel"><circle r="42" fill="#1a1548"/><g fill="#7d73cf">{spokes}</g><circle r="42" fill="none" stroke="#7d73cf" stroke-width="6"/><circle r="10" fill="#a9a0ee"/></g></g>')
    b.append("</g>")
    save(f"hero-{mode}", W, H, f'<g clip-path="url(#frame)">{"".join(b)}</g>', "20plays, " + TAGLINE, HERO_CSS, defs)


# ── exit signs, two to a row ────────────────────────────────

ARROW = '<path transform="translate({} {})" d="M5 47L43 11M15 9h30v30" fill="none" stroke="#fff" stroke-width="10"/>'
BODY, LEAD = 32, 43


def sign(name, lines_in_row):
    colour, title, logo, words = SIGNS[name]
    h = 236 + lines_in_row * LEAD
    b = [beam(44, 824, 56), panel(12, 8, 800, h - 16, colour, 1.7), '<rect x="52" y="46" width="124" height="124" rx="18" fill="#fff"/>']
    if logo:
        b.append(art(logo, 62, 56, 104, 104))
    else:
        b.append('<path d="M94 84l-24 24 24 24M134 84l24 24-24 24M122 74l-16 68" fill="none" stroke="#6b3f1d" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>')
    b.append(text(title, 200, 128, 60, 900, spacing=-.025))
    for i, line in enumerate(balanced(words, BODY, 500, 650)):
        b.append(text(line, 54, 222 + i * LEAD, BODY))
    b.append(ARROW.format(720, h - 100))
    save(f"sign-{name}", 824, h, "".join(b), f"{title}: {words}")


def fat_dog():
    """Fat Dog gets a whole road to himself."""
    b = [beam(98, 1648, 56), panel(12, 60, 1624, 352, GREEN, 1.7)]
    b.append(text("Fat Dog Takeover", 62, 206, 118, 900, spacing=-.03))
    for i, line in enumerate(["Replaces every image on the internet with Fat Dog.", "This does exactly what it needs to do."]):
        b.append(text(line, 66, 292 + i * 62, 45))
    b.append(f'<clipPath id="c"><path d="M0 -50H1648V395H0z"/></clipPath><g clip-path="url(#c)"><g class="dog">{art("fatdog", 1240, 6, 330, 423)}</g></g>')
    save("sign-fatdog", 1648, 420, "".join(b), "Fat Dog Takeover",
         ".dog{transform-origin:1405px 420px;animation:dog 3.2s ease-in-out infinite alternate}@keyframes dog{from{transform:rotate(-1.5deg)}to{transform:rotate(1.5deg)}}")


# ── back of the car ─────────────────────────────────────────

def trunk():
    defs = ('<linearGradient id="t" x2="0" y2="1"><stop stop-color="#4a3f9e"/><stop offset=".6" stop-color="#2c2470"/><stop offset="1" stop-color="#1c1650"/></linearGradient>'
            '<radialGradient id="g"><stop stop-color="#ff2d2d" stop-opacity=".7"/><stop offset="1" stop-color="#ff2d2d" stop-opacity="0"/></radialGradient>')
    shell = "M0 330V120Q0 6 240 6H1408Q1648 6 1648 120V306Q1648 330 1624 330H24Q0 330 0 306z"
    b = [f'<path d="{shell}" fill="url(#t)"/><path d="M4 120Q4 9 240 9H1408Q1644 9 1644 120" fill="none" stroke="#a596ff" stroke-width="7"/>']
    for x in (56, 1112):
        b.append(f'<ellipse class="brake" cx="{x+240}" cy="172" rx="330" ry="150" fill="url(#g)"/>')
        b.append(f'<rect x="{x}" y="112" width="480" height="122" rx="22" fill="#ff2d2d"/>' + "".join(f'<rect x="{x+i*60-4}" y="112" width="8" height="122" fill="#c70f1c"/>' for i in range(1, 8)))
    b.append('<rect x="566" y="92" width="516" height="162" rx="22" fill="#fff"/><rect x="576" y="102" width="496" height="142" rx="14" fill="none" stroke="#1a2a7a" stroke-width="6"/>')
    b.append(art("catsmall", 594, 122, 106, 96) + text("20PLAYS", 706, 204, 82, 900, "#1a2a7a", -.02))
    save("trunk", 1648, 330, f'<clipPath id="s"><path d="{shell}"/></clipPath><g clip-path="url(#s)">{"".join(b)}</g>', "The back of the car, with the licence plate 20PLAYS",
         ".brake{animation:brake 6s ease-in-out infinite}@keyframes brake{0%,55%,100%{opacity:.35}62%,90%{opacity:1}}", defs)


if __name__ == "__main__":
    hero("night")
    hero("day")
    for row in ROWS:
        most = max(len(wrap(SIGNS[n][3], BODY, 500, 650)) for n in row)
        for n in row:
            sign(n, most)
    fat_dog()
    trunk()
    for f in sorted(OUT.glob("*.svg")):
        print(f"{f.stat().st_size/1024:6.0f} KB  {f.name}")
