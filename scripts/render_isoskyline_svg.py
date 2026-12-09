#!/usr/bin/env python3
"""
Render data/contributions.json as CONTRIBUTION CITY: the familiar year-of-days
grid, tilted back and turned, every day standing up as a bar as tall as its
count. Drawn in the same terminal-panel style as the other profile cards, and
the bars drop in week by week with the skyline panel's drop-and-settle motion.

SVG port of the ContributionSkyline React component (camera, lighting,
quartile colour levels and streak maths match it). A README <img> can't run JS,
so the Grid/Skyline toggle, dragging, hover and sound are not included.

Run by .github/workflows/update-profile-art.yml after fetch_contributions.py.
Set STATIC=1 to emit the finished frame with no animation.
"""
import datetime
import json
import math
import os

HERE = os.path.dirname(__file__)
IN_PATH = os.path.join(HERE, "..", "data", "contributions.json")
OUT_PATH = os.path.join(HERE, "..", "contrib-isoskyline.svg")

USER = os.environ.get("GH_PROFILE_USER", "Alistair77")

# the shared terminal-panel look of every card on the profile
W, PAD, TITLEBAR_H = 860, 22, 30
PLOT_Y, PLOT_H = 78, 276
H = PLOT_Y + PLOT_H + 10 + 24 + 34
INK, MUTED, FRAME = "#e6edf3", "#7d8590", "#1f6feb"
GREEN, GOLD = "#39d353", "#f2cc60"
PALETTE = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]   # GitHub's dark ramp
MONO = 0.6                  # monospace glyph width / font size
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
WD = "Sun Mon Tue Wed Thu Fri Sat".split()
WEEKS = 53
FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
ICON = {
    "grid": "M120 56v48a16 16 0 0 1-16 16H56a16 16 0 0 1-16-16V56a16 16 0 0 1 16-16h48a16 16 0 0 1 16 16m80-16h-48a16 16 0 0 0-16 16v48a16 16 0 0 0 16 16h48a16 16 0 0 0 16-16V56a16 16 0 0 0-16-16m-96 96H56a16 16 0 0 0-16 16v48a16 16 0 0 0 16 16h48a16 16 0 0 0 16-16v-48a16 16 0 0 0-16-16m96 0h-48a16 16 0 0 0-16 16v48a16 16 0 0 0 16 16h48a16 16 0 0 0 16-16v-48a16 16 0 0 0-16-16",
    "city": "M239.73 208H224V96a16 16 0 0 0-16-16h-44a4 4 0 0 0-4 4v124h-16V32.41a16.43 16.43 0 0 0-6.16-13a16 16 0 0 0-18.72-.69L39.12 72A16 16 0 0 0 32 85.34V208H16.27A8.18 8.18 0 0 0 8 215.47a8 8 0 0 0 8 8.53h224a8 8 0 0 0 8-8.53a8.18 8.18 0 0 0-8.27-7.47M76 184a8 8 0 0 1-8.53 8a8.18 8.18 0 0 1-7.47-8.28v-15.45a8.19 8.19 0 0 1 7.47-8.270a8 8 0 0 1 8.53 8Zm0-56a8 8 0 0 1-8.53 8a8.19 8.19 0 0 1-7.47-8.28v-15.45a8.19 8.19 0 0 1 7.47-8.27a8 8 0 0 1 8.53 8Zm40 56a8 8 0 0 1-8.53 8a8.18 8.18 0 0 1-7.47-8.26v-15.47a8.19 8.19 0 0 1 7.47-8.26a8 8 0 0 1 8.53 8Zm0-56a8 8 0 0 1-8.53 8a8.19 8.19 0 0 1-7.47-8.26v-15.47a8.19 8.19 0 0 1 7.47-8.26a8 8 0 0 1 8.53 8Z",
    "flame": "M173.79 51.48a221.3 221.3 0 0 0-41.67-34.34a8 8 0 0 0-8.24 0a221.3 221.3 0 0 0-41.67 34.34C54.59 80.48 40 112.47 40 144a88 88 0 0 0 176 0c0-31.53-14.59-63.52-42.21-92.52M96 184c0-27.67 22.53-47.28 32-54.3c9.48 7 32 26.63 32 54.3a32 32 0 0 1-64 0",
    "trophy": "M232 64h-24V48a8 8 0 0 0-8-8H56a8 8 0 0 0-8 8v16H24A16 16 0 0 0 8 80v16a40 40 0 0 0 40 40h3.65A80.13 80.13 0 0 0 120 191.61V216H96a8 8 0 0 0 0 16h64a8 8 0 0 0 0-16h-24v-24.42c31.94-3.23 58.44-25.64 68.08-55.58H208a40 40 0 0 0 40-40V80a16 16 0 0 0-16-16M48 120a24 24 0 0 1-24-24V80h24v32q0 4 .39 8Zm184-24a24 24 0 0 1-24 24h-.5a82 82 0 0 0 .5-8.9V80h24Z",
    "star": "M240 128a15.79 15.79 0 0 1-10.5 15l-63.44 23.07L143 229.5a16 16 0 0 1-30 0l-23.06-63.44L26.5 143a16 16 0 0 1 0-30l63.44-23.06L113 26.5a16 16 0 0 1 30 0l23.07 63.44L229.5 113a15.79 15.79 0 0 1 10.5 15",
}


def shade(hex_, k):
    n = int(hex_[1:], 16)
    f = lambda c: max(0, min(255, round(c + (255 - c) * (k - 1) if k >= 1 else c * k)))
    return "#%02x%02x%02x" % (f(n >> 16 & 255), f(n >> 8 & 255), f(n & 255))


def build_cells(days):
    """Last WEEKS columns of Sun..Sat rows ending on the last day, as in the component."""
    end = datetime.date.fromisoformat(days[-1]["date"])
    last_row = (end.weekday() + 1) % 7            # Sunday = 0
    count = (WEEKS - 1) * 7 + last_row + 1
    vals = [d["count"] for d in days][-count:]
    vals = [0] * (count - len(vals)) + vals
    pos = sorted(v for v in vals if v > 0) or [1]
    q = lambda f: pos[min(len(pos) - 1, int(len(pos) * f))]
    cut = [q(.25), q(.5), q(.75)]
    start = end - datetime.timedelta(days=count - 1)
    cells = []
    for i, v in enumerate(vals):
        lvl = 0 if v <= 0 else 1 if v <= cut[0] else 2 if v <= cut[1] else 3 if v <= cut[2] else 4
        cells.append({"w": i // 7, "d": i % 7, "v": v, "lvl": lvl,
                      "date": start + datetime.timedelta(days=i)})
    return cells


def stats(cells):
    longest = run = 0
    for c in cells:
        run = run + 1 if c["v"] > 0 else 0
        longest = max(longest, run)
    current = 0
    for c in reversed(cells):
        if c["v"] <= 0:
            break
        current += 1
    return current, longest, max(cells, key=lambda c: c["v"])


def render(data, static=False):
    cells = build_cells(data["days"])
    total = sum(c["v"] for c in cells)
    mx = max(1, max(c["v"] for c in cells))
    current, longest, best = stats(cells)

    # camera: the component's skyline pose (tilted 52deg back, turned -14deg)
    a, b = math.radians(-14), math.radians(52)
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    gx, gy = WEEKS / 2, 3.5
    proj = lambda x, y, z: ((x - gx) * ca - (y - gy) * sa, ((x - gx) * sa + (y - gy) * ca) * cb - z * sb)
    depth = lambda x, y: (x - gx) * sa + (y - gy) * ca

    # plot box, fitted so the ground and the tallest possible tower fit with labels
    bx, by, bw, bh = PAD, PLOT_Y, W - 2 * PAD, PLOT_H
    pts = [proj(x, y, z) for x in (0, WEEKS) for y in (0, 7) for z in (0, 4.9)]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    padL, padB, padT = 30, 20, 16
    S = min((bw - padL) / (x1 - x0), (bh - padB - padT) / (y1 - y0))
    ox = bx + padL + (bw - padL - (x1 - x0) * S) / 2 - x0 * S
    oy = by + padT + (bh - padB - padT - (y1 - y0) * S) / 2 - y0 * S

    def scr(x, y, z):
        u, v = proj(x, y, z)
        return ox + u * S, oy + v * S

    poly = lambda ps: " ".join(f"{x:.1f},{y:.1f}" for x, y in ps)
    out = []
    o = out.append

    o(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">')
    o(f'<title>Contribution city: {total} contributions in the last year, every day a bar as tall as its count</title>')
    o('<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
      '<stop offset="0" stop-color="#111722"/><stop offset="1" stop-color="#0a0e14"/></linearGradient>')
    # two visible faces per level, lit from the upper left, darker toward the ground
    for lvl, col in enumerate(PALETTE):
        for name, k in (("l", .78), ("f", .55)):
            o(f'<linearGradient id="{name}{lvl}" x1="0" y1="0" x2="0" y2="1">'
              f'<stop offset="0" stop-color="{shade(col, k)}"/><stop offset="1" stop-color="{shade(col, k * .7)}"/></linearGradient>')
    o('</defs>')
    if not static:
        # same motion language as the skyline panel: floors drop and settle, the label pops last
        o('<style>'
          '.b{opacity:0;animation:drop .45s cubic-bezier(.3,.7,.3,1) both}'
          '.p{opacity:0;transform-box:fill-box;transform-origin:center bottom;animation:pop .4s ease-out both}'
          '@keyframes drop{0%{opacity:0;transform:translateY(-70px)}55%{opacity:1;transform:translateY(2px)}'
          '75%{transform:translateY(-2px)}100%{opacity:1;transform:none}}'
          '@keyframes pop{0%{opacity:0;transform:scale(.4)}70%{opacity:1;transform:scale(1.15)}100%{opacity:1;transform:scale(1)}}'
          '@media (prefers-reduced-motion:reduce){.b,.p{animation:none;opacity:1}}</style>')

    # terminal frame, identical to the other panels
    o(f'<rect width="{W}" height="{H}" rx="12" fill="url(#bg)"/>'
      f'<rect width="{W}" height="{TITLEBAR_H}" rx="12" fill="#0b111b"/>'
      f'<rect y="{TITLEBAR_H - 12}" width="{W}" height="12" fill="#0b111b"/>'
      f'<line x1="0" y1="{TITLEBAR_H}" x2="{W}" y2="{TITLEBAR_H}" stroke="{FRAME}" stroke-opacity=".35"/>')
    for i, c in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        o(f'<circle cx="{22 + i * 16}" cy="{TITLEBAR_H / 2}" r="5" fill="{c}"/>')
    o(f'<text x="{W / 2}" y="{TITLEBAR_H / 2 + 4}" fill="{MUTED}" font-size="12" text-anchor="middle">'
      f'{USER}@github: ~$ contributions --3d</text>')

    # header, laid out like the trophy case's
    o(f'<path transform="translate({PAD + 2},51) scale({16 / 256})" fill="{GREEN}" d="{ICON["city"]}"/>')
    o(f'<text x="{PAD + 28}" y="65" fill="{GREEN}" font-size="15" font-weight="800" letter-spacing="3">CONTRIBUTION CITY</text>')
    o(f'<text x="{W - PAD}" y="64" fill="{INK}" font-size="12" font-weight="700" text-anchor="end">{total:,} '
      f'<tspan fill="{MUTED}" font-weight="400">contributions &#183; last 12 months</tspan></text>')

    # the ground plate
    o(f'<polygon points="{poly([scr(-.4, -.4, 0), scr(WEEKS + .4, -.4, 0), scr(WEEKS + .4, 7.4, 0), scr(-.4, 7.4, 0)])}" '
      f'fill="#0d1117" stroke="#30363d"/>')

    # bars, painted far to near; only the left and front faces face this camera
    gap = .2
    best_top = None
    for i in sorted(range(len(cells)), key=lambda i: depth(cells[i]["w"] + .5, cells[i]["d"] + .5)):
        c = cells[i]
        hgt = .3 + c["v"] / mx * 4.6 if c["v"] > 0 else .06
        xa, xb = c["w"] + gap / 2, c["w"] + 1 - gap / 2
        ya, yb = c["d"] + gap / 2, c["d"] + 1 - gap / 2
        top = [scr(xa, ya, hgt), scr(xb, ya, hgt), scr(xb, yb, hgt), scr(xa, yb, hgt)]
        left = [scr(xa, yb, hgt), scr(xa, ya, hgt), scr(xa, ya, 0), scr(xa, yb, 0)]
        front = [scr(xb, yb, hgt), scr(xa, yb, hgt), scr(xa, yb, 0), scr(xb, yb, 0)]
        if c is best:
            best_top = top
        delay = "" if static else f' style="animation-delay:{.35 + c["w"] * .05:.2f}s"'
        col = shade(PALETTE[c["lvl"]], 1.1)
        dt = c["date"]
        o(f'<g class="b"{delay}><title>{c["v"] or "No"} contribution{"" if c["v"] == 1 else "s"} on '
          f'{WD[(dt.weekday() + 1) % 7]}, {MON[dt.month - 1]} {dt.day}</title>'
          f'<polygon points="{poly(left)}" fill="url(#l{c["lvl"]})"/>'
          f'<polygon points="{poly(front)}" fill="url(#f{c["lvl"]})"/>'
          f'<polygon points="{poly(top)}" fill="{col}" stroke="{col}" stroke-width="1" stroke-linejoin="round"/>')
        if c["v"] > 0:
            o(f'<polyline points="{poly([top[3], top[0], top[1]])}" fill="none" stroke="#fff" stroke-opacity=".3" stroke-width=".8"/>')
        o('</g>')

    # the busiest day gets a gold count above its roof, as the skyline's tallest building does
    if best_top and best["v"] > 0:
        x = sum(p[0] for p in best_top) / 4
        y = min(p[1] for p in best_top) - 6
        delay = "" if static else f' style="animation-delay:{.35 + WEEKS * .05 + .3:.2f}s"'
        o(f'<g class="p"{delay}><line x1="{x:.1f}" y1="{y:.1f}" x2="{x:.1f}" y2="{y - 9:.1f}" stroke="{GOLD}" stroke-width="1.2"/>'
          f'<text x="{x:.1f}" y="{y - 13:.1f}" fill="{GOLD}" font-size="10.5" font-weight="700" text-anchor="middle">{best["v"]}</text></g>')

    # month labels along the ground's near edge, weekday labels on its left edge
    months = []
    for c in cells:
        if (c["d"] == 0 or c is cells[0]) and (not months or months[-1][1] != c["date"].month):
            months.append((c["w"], c["date"].month))
    # drop a label crowded by the next one (a partial first month)
    months = [mw for k, mw in enumerate(months) if k + 1 == len(months) or months[k + 1][0] - mw[0] >= 3]
    for w, m in months:
        if w > WEEKS - 2:
            continue
        x, y = scr(w + .1, 8.0, 0)
        o(f'<text x="{x:.1f}" y="{y + 4:.1f}" font-size="10.5" fill="{MUTED}">{MON[m - 1]}</text>')
    for d in (1, 3, 5):
        x, y = scr(-.35, d + .5, 0)
        o(f'<text x="{x - 2:.1f}" y="{y + 4:.1f}" font-size="10" fill="{MUTED}" opacity=".6" text-anchor="end">{WD[d]}</text>')

    # streak tags (the agent card's tag style) + legend (the skyline footer's)
    ty = PLOT_Y + PLOT_H + 10
    tags = [("flame", "#ffa657", "current streak", f"{current}d"),
            ("trophy", GOLD, "longest streak", f"{longest}d"),
            ("star", "#7ee787", "busiest day", f"{best['v']} on {MON[best['date'].month - 1]} {best['date'].day}")]
    x = PAD
    for ic, col, lab, val in tags:
        w = 30 + MONO * 11 * (len(lab) + 1 + len(val)) + 12
        o(f'<rect x="{x:.1f}" y="{ty}" width="{w:.1f}" height="24" rx="12" fill="#161b22" stroke="{col}" stroke-opacity=".45"/>')
        o(f'<path transform="translate({x + 10:.1f},{ty + 6.5}) scale({11 / 256})" fill="{col}" d="{ICON[ic]}"/>')
        o(f'<text x="{x + 28:.1f}" y="{ty + 16}" font-size="11"><tspan fill="{MUTED}">{lab}</tspan> '
          f'<tspan fill="{col}" font-weight="700">{val}</tspan></text>')
        x += w + 8
    lx = W - PAD - MONO * 10 * 4
    o(f'<text x="{W - PAD}" y="{ty + 16}" font-size="10" fill="{MUTED}" text-anchor="end">more</text>')
    lx -= 6 + 5 * 14
    for k, col in enumerate(PALETTE):
        o(f'<rect x="{lx + k * 14:.1f}" y="{ty + 7}" width="10" height="10" rx="2" fill="{col}" stroke="#30363d" stroke-width=".6"/>')
    o(f'<text x="{lx - 6:.1f}" y="{ty + 16}" font-size="10" fill="{MUTED}" text-anchor="end">less</text>')

    o(f'<text x="{W / 2}" y="{H - 16}" fill="{MUTED}" font-size="9.5" text-anchor="middle">'
      f'every day a bar as tall as its count &#183; oldest week on the left &#183; refreshed daily</text>')
    o(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="{FRAME}" stroke-opacity=".55"/>')
    o('</svg>')
    return "\n".join(out)


def main():
    with open(IN_PATH) as f:
        data = json.load(f)
    with open(OUT_PATH, "w") as f:
        f.write(render(data, static=bool(os.environ.get("STATIC"))))
    print(f"wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
