#!/usr/bin/env python3
"""
Render data/contributions.json as an ISOMETRIC CONTRIBUTION SKYLINE card:
the familiar year-of-days grid, tilted back and turned, every day standing up as
a bar as tall as its count. On load the bars drop in as a wave from the oldest
week to today. Light card, streak chips and a Less/More legend underneath.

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

W, H = 860, 520
M = 10                      # margin around the card, room for its shadow
PAD = 24
PALETTE = ["#ebedf0", "#b7e4c4", "#6fcf8c", "#2fb35a", "#16803c"]
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
WD = "Sun Mon Tue Wed Thu Fri Sat".split()
WEEKS = 53
FONT = "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Helvetica Neue', Inter, system-ui, sans-serif"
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


def text_w(s, size, bold=False):
    # ponytail: rough average glyph width; measure real fonts if a pill ever clips
    return len(s) * size * (0.58 if bold else 0.53)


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
    bx, by, bw, bh = M + PAD, M + PAD + 62, W - 2 * (M + PAD), 330
    pts = [proj(x, y, z) for x in (0, WEEKS) for y in (0, 7) for z in (0, 4.9)]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    padL, padB = 32, 22
    S = min((bw - padL - 4) / (x1 - x0), (bh - padB - 6) / (y1 - y0))
    ox = bx + padL + (bw - padL - 4 - (x1 - x0) * S) / 2 - x0 * S
    oy = by + 4 + (bh - padB - 6 - (y1 - y0) * S) / 2 - y0 * S

    def scr(x, y, z):
        u, v = proj(x, y, z)
        return ox + u * S, oy + v * S

    poly = lambda ps: " ".join(f"{x:.1f},{y:.1f}" for x, y in ps)
    out = []
    o = out.append

    o(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
      f'font-family="{FONT}" role="img" aria-label="Contribution skyline: {total} contributions in the last year">')
    o('<defs>'
      '<filter id="card" x="-5%" y="-5%" width="110%" height="115%">'
      '<feDropShadow dx="0" dy="8" stdDeviation="8" flood-color="#000" flood-opacity=".14"/></filter>'
      '<filter id="ground" x="-10%" y="-30%" width="120%" height="180%">'
      '<feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#000" flood-opacity=".18"/></filter>')
    # two visible faces per level, lit from the upper left, darker toward the ground
    for lvl, col in enumerate(PALETTE):
        for name, k in (("l", .9), ("f", .62)):
            o(f'<linearGradient id="{name}{lvl}" x1="0" y1="0" x2="0" y2="1">'
              f'<stop offset="0" stop-color="{shade(col, k)}"/><stop offset="1" stop-color="{shade(col, k * .8)}"/></linearGradient>')
    o('</defs>')
    if not static:
        o('<style>.b{animation:rise .7s cubic-bezier(.22,1,.36,1) both}'
          '@keyframes rise{from{opacity:0;transform:translateY(-26px)}to{opacity:1;transform:none}}'
          '@media (prefers-reduced-motion:reduce){.b{animation:none}}</style>')

    # card
    o(f'<rect x="{M}" y="{M}" width="{W - 2 * M}" height="{H - 2 * M}" rx="28" fill="#fff" '
      f'stroke="#000" stroke-opacity=".05" filter="url(#card)"/>')

    # header: title, total, and the Grid / Skyline pill (static, showing Skyline)
    tx, ty = M + PAD, M + PAD
    o(f'<text x="{tx}" y="{ty + 22}" font-size="22" font-weight="600" letter-spacing="-.48" fill="#1d1d1f">Contributions</text>')
    o(f'<text x="{tx}" y="{ty + 42}" font-size="13" fill="#6e6e73"><tspan font-weight="600" fill="#1d1d1f">{total:,}</tspan> contributions in the last year</text>')
    pw, ph = 180, 30
    px, py = W - M - PAD - pw, ty
    o(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="15" fill="#f2f2f4"/>')
    o(f'<rect x="{px + 77}" y="{py + 3}" width="{pw - 80}" height="{ph - 6}" rx="12" fill="#fff" stroke="#000" stroke-opacity=".08"/>')
    for ix, (lab, ic, col) in enumerate((("Grid", "grid", "#6e6e73"), ("Skyline", "city", "#1d1d1f"))):
        cx = px + 14 + ix * 86
        o(f'<path transform="translate({cx},{py + 8.5}) scale({13 / 256})" fill="{col}" d="{ICON[ic]}"/>')
        o(f'<text x="{cx + 19}" y="{py + 19.5}" font-size="13" font-weight="500" fill="{col}">{lab}</text>')

    # ground shadow
    o(f'<polygon points="{poly([scr(-.4, -.4, 0), scr(WEEKS + .4, -.4, 0), scr(WEEKS + .4, 7.4, 0), scr(-.4, 7.4, 0)])}" '
      f'fill="#f2f3f5" opacity=".55" filter="url(#ground)"/>')

    # bars, painted far to near; only the left and front faces face this camera
    gap = .2
    for i in sorted(range(len(cells)), key=lambda i: depth(cells[i]["w"] + .5, cells[i]["d"] + .5)):
        c = cells[i]
        hgt = .3 + c["v"] / mx * 4.6 if c["v"] > 0 else .06
        xa, xb = c["w"] + gap / 2, c["w"] + 1 - gap / 2
        ya, yb = c["d"] + gap / 2, c["d"] + 1 - gap / 2
        top = [scr(xa, ya, hgt), scr(xb, ya, hgt), scr(xb, yb, hgt), scr(xa, yb, hgt)]
        left = [scr(xa, yb, hgt), scr(xa, ya, hgt), scr(xa, ya, 0), scr(xa, yb, 0)]
        front = [scr(xb, yb, hgt), scr(xa, yb, hgt), scr(xa, yb, 0), scr(xb, yb, 0)]
        delay = "" if static else f' style="animation-delay:{.3 + c["w"] / WEEKS * 1.3:.2f}s"'
        col = shade(PALETTE[c["lvl"]], 1.08)
        dt = c["date"]
        o(f'<g class="b"{delay}><title>{c["v"] or "No"} contribution{"" if c["v"] == 1 else "s"} on '
          f'{WD[(dt.weekday() + 1) % 7]}, {MON[dt.month - 1]} {dt.day}</title>'
          f'<polygon points="{poly(left)}" fill="url(#l{c["lvl"]})"/>'
          f'<polygon points="{poly(front)}" fill="url(#f{c["lvl"]})"/>'
          f'<polygon points="{poly(top)}" fill="{col}" stroke="{col}" stroke-width="1.2" stroke-linejoin="round"/>')
        if c["v"] > 0:
            o(f'<polyline points="{poly([top[3], top[0], top[1]])}" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width=".8"/>')
        o('</g>')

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
        o(f'<text x="{x:.1f}" y="{y + 4:.1f}" font-size="11" fill="#86868b" opacity=".75">{MON[m - 1]}</text>')
    for d in (1, 3, 5):
        x, y = scr(-.35, d + .5, 0)
        o(f'<text x="{x - 2:.1f}" y="{y + 4:.1f}" font-size="11" fill="#86868b" opacity=".4" text-anchor="end">{WD[d]}</text>')

    # streak chips + legend
    cy = by + bh + 16
    chips = [("flame", "#ff9f0a", "Current streak", f"{current} days"),
             ("trophy", "#ffcc00", "Longest streak", f"{longest} days"),
             ("star", "#30d158", "Busiest day", f"{best['v']} on {MON[best['date'].month - 1]} {best['date'].day}")]
    x = M + PAD
    for ic, icol, lab, val in chips:
        w = 36 + text_w(lab, 12.5) + 6 + text_w(val, 12.5, True) + 12
        o(f'<rect x="{x}" y="{cy}" width="{w:.0f}" height="32" rx="16" fill="#f5f5f7"/>')
        o(f'<circle cx="{x + 18}" cy="{cy + 16}" r="10" fill="#fff"/>')
        o(f'<path transform="translate({x + 12.5},{cy + 10.5}) scale({11 / 256})" fill="{icol}" d="{ICON[ic]}"/>')
        o(f'<text x="{x + 36}" y="{cy + 20.5}" font-size="12.5"><tspan fill="#6e6e73">{lab}</tspan>'
          f'<tspan dx="6" font-weight="600" fill="#1d1d1f">{val}</tspan></text>')
        x += w + 8
    lx = W - M - PAD
    o(f'<text x="{lx}" y="{cy + 20}" font-size="11.5" fill="#86868b" text-anchor="end">More</text>')
    lx -= 36 + 5 * 17
    o(f'<text x="{lx - 6}" y="{cy + 20}" font-size="11.5" fill="#86868b" text-anchor="end">Less</text>')
    for k, col in enumerate(PALETTE):
        o(f'<rect x="{lx + k * 17}" y="{cy + 10.5}" width="11" height="11" rx="3" fill="{col}"/>')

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
