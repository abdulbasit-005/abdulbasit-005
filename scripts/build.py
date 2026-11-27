#!/usr/bin/env python3
"""Draw every card in assets/ and write README.md.

Reads profile.json (your content) and data/github.json (from fetch_github.py).
Each card is drawn four times: light and dark, desktop and phone.
Standard library only.
"""
import json
import os
from datetime import date
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

THEMES = {
    "light": {
        "surface": "#f6f8fa", "border": "#d8dee4", "ink": "#1f2328", "muted": "#59636e",
        "accent": "#0b7a75", "accent_soft": "#d5f0ee", "chip": "#ffffff",
        "heat": ["#e6eaef", "#a8dcd8", "#5cbcb5", "#16928a", "#0b5e59"],
    },
    "dark": {
        "surface": "#151b23", "border": "#2a313c", "ink": "#e6edf3", "muted": "#9198a1",
        "accent": "#3ad6c6", "accent_soft": "#123a38", "chip": "#0d1117",
        "heat": ["#1f2630", "#0f4a46", "#127069", "#1ea295", "#3ad6c6"],
    },
}

DESKTOP_W, PHONE_W = 900, 440
CARD_W, CARD_PHONE_W = 440, 260

# ---------------------------------------------------------------- text helpers


def x(s):
    return escape(str(s), quote=True)


def text_width(s, size, bold=False, mono=False):
    """Rough rendered width; errs wide so text never overflows."""
    if mono:
        return len(s) * size * 0.61
    w = 0.0
    for ch in s:
        if ch in "il.,:;'|!tfjrI ":
            w += 0.31
        elif ch in "mwMW@%":
            w += 0.86
        elif ch.isupper() or ch in "&":
            w += 0.67
        elif ch.isdigit():
            w += 0.57
        else:
            w += 0.54
    return w * size * (1.07 if bold else 1.0)


def wrap(s, size, max_w, bold=False):
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if cur and text_width(trial, size, bold) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def t(xp, yp, s, size, fill, weight=400, mono=False, anchor="start", spacing=0, opacity=None):
    extra = f' letter-spacing="{spacing}"' if spacing else ""
    extra += f' text-anchor="{anchor}"' if anchor != "start" else ""
    extra += f' fill-opacity="{opacity}"' if opacity is not None else ""
    return (f'<text x="{xp:.1f}" y="{yp:.1f}" font-family="{MONO if mono else SANS}" '
            f'font-size="{size}" font-weight="{weight}" fill="{fill}"{extra}>{x(s)}</text>')


def svg(w, h, body, title):
    style = (
        "<style>"
        ".wave{transform-box:fill-box;transform-origin:center;animation:wave 1.8s ease-in-out infinite}"
        "@keyframes wave{0%,100%{transform:scaleY(.3)}50%{transform:scaleY(1)}}"
        ".blink{animation:blink 1.2s step-end infinite}@keyframes blink{50%{opacity:0}}"
        "@media (prefers-reduced-motion:reduce){.wave,.blink{animation:none}}"
        "</style>"
    )
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{x(title)}"><title>{x(title)}</title>{style}{body}</svg>')


def frame(w, h, c, r=16):
    return f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{r}" fill="{c["surface"]}" stroke="{c["border"]}"/>'


def header(xp, yp, label, c, w):
    """Small mono section label with a hairline running to the right edge."""
    lw = text_width(label, 12, mono=True) + 1.8 * len(label)
    return (t(xp, yp, label, 12, c["accent"], 700, mono=True, spacing=1.8)
            + f'<line x1="{xp + lw + 12:.1f}" y1="{yp - 4}" x2="{w - xp}" y2="{yp - 4}" stroke="{c["border"]}"/>')


def chip(xp, yp, label, c, size=13, h=28, mono=False):
    cw = text_width(label, size, mono=mono) + 22
    body = (f'<rect x="{xp:.1f}" y="{yp}" width="{cw:.1f}" height="{h}" rx="8" fill="{c["chip"]}" stroke="{c["border"]}"/>'
            + t(xp + 11, yp + h / 2 + size * 0.36, label, size, c["ink"], 500, mono=mono))
    return body, cw


def chips_flow(x0, y0, max_x, items, c, size=13, h=28, gap=8, mono=False):
    """Lay chips left to right, wrapping. Returns (svg, bottom y)."""
    out, cx, cy = [], x0, y0
    for item in items:
        cw = text_width(item, size, mono=mono) + 22
        if cx > x0 and cx + cw > max_x:
            cx, cy = x0, cy + h + gap
        body, _ = chip(cx, cy, item, c, size, h, mono)
        out.append(body)
        cx += cw + gap
    return "".join(out), cy + h


# ---------------------------------------------------------------- cards


def waveform(x0, cy, width, height, c, bars=30):
    """Animated voice waveform: a nod to the voice-agent work."""
    step = width / bars
    bw = step * 0.5
    shape = [0.35, 0.55, 0.8, 0.5, 0.95, 0.65, 0.4, 0.75, 1.0, 0.6, 0.45, 0.85, 0.55, 0.3, 0.7]
    out = []
    for i in range(bars):
        hgt = height * shape[i % len(shape)]
        delay = -((i * 0.37) % 1.8)
        op = 0.35 + 0.65 * (1 - abs(i - bars / 2) / (bars / 2))
        out.append(f'<rect class="wave" style="animation-delay:{delay:.2f}s" x="{x0 + i * step:.1f}" y="{cy - hgt / 2:.1f}" '
                   f'width="{bw:.1f}" height="{hgt:.1f}" rx="{bw / 2:.1f}" fill="{c["accent"]}" fill-opacity="{op:.2f}"/>')
    return "".join(out)


def card_hero(p, c, phone):
    w = PHONE_W if phone else DESKTOP_W
    pad = 26 if phone else 40
    body = []
    # status pill
    pill = p["open_to"]
    pw = text_width(pill, 12, mono=True) + 40
    body.append(f'<rect x="{pad}" y="{pad}" width="{pw:.1f}" height="28" rx="14" fill="{c["accent_soft"]}"/>')
    body.append(f'<circle class="blink" cx="{pad + 15}" cy="{pad + 14}" r="4" fill="{c["accent"]}"/>')
    body.append(t(pad + 27, pad + 18.5, pill, 12, c["accent"], 600, mono=True))
    y = pad + 28
    name_size = 38 if phone else 50
    y += name_size + 22
    body.append(t(pad, y, p["name"], name_size, c["ink"], 800, spacing=-0.5))
    title_size = 19 if phone else 23
    y += title_size + 14
    body.append(t(pad, y, p["title"], title_size, c["accent"], 700))
    tag_size = 16 if phone else 17
    tag_w = (w - 2 * pad) if phone else 500
    for line in wrap(p["tagline"], tag_size, tag_w):
        y += tag_size + 9
        body.append(t(pad, y, line, tag_size, c["muted"]))
    y += 34
    body.append(t(pad, y, f'{p["location"]}  ·  github.com/{p["username"]}', 12.5, c["muted"], 500, mono=True))
    if phone:
        y += 26
        body.append(waveform(pad, y + 22, w - 2 * pad, 40, c, bars=26))
        h = y + 22 + 20 + pad
    else:
        h = max(y + pad, 270)
        wx = 590
        body.append(waveform(wx, h / 2 - 8, w - pad - wx, 120, c, bars=30))
        body.append(t(w - pad, h / 2 + 76, "voice  ·  rag  ·  automation", 12, c["muted"], 500, mono=True, anchor="end"))
    return svg(w, h, frame(w, h, c) + "".join(body), f'{p["name"]}, {p["title"]}')


ICONS = {
    "portfolio": lambda xp, cy, col: (f'<circle cx="{xp + 8}" cy="{cy}" r="7.5" fill="none" stroke="{col}" stroke-width="1.8"/>'
                                      f'<ellipse cx="{xp + 8}" cy="{cy}" rx="3.4" ry="7.5" fill="none" stroke="{col}" stroke-width="1.5"/>'
                                      f'<line x1="{xp + 0.5}" y1="{cy}" x2="{xp + 15.5}" y2="{cy}" stroke="{col}" stroke-width="1.5"/>'),
    "linkedin": lambda xp, cy, col: (f'<rect x="{xp}" y="{cy - 8}" width="16" height="16" rx="3.5" fill="{col}"/>'
                                     f'<text x="{xp + 8}" y="{cy + 4.3}" text-anchor="middle" font-family="{SANS}" font-size="11" font-weight="800" fill="#fff">in</text>'),
    "email": lambda xp, cy, col: (f'<rect x="{xp}" y="{cy - 6.5}" width="17" height="13" rx="2.5" fill="none" stroke="{col}" stroke-width="1.8"/>'
                                  f'<polyline points="{xp + 1},{cy - 5} {xp + 8.5},{cy + 1} {xp + 16},{cy - 5}" fill="none" stroke="{col}" stroke-width="1.8"/>'),
    "resume": lambda xp, cy, col: (f'<path d="M{xp + 2} {cy - 8}h8l5 5v11h-13z" fill="none" stroke="{col}" stroke-width="1.8" stroke-linejoin="round"/>'
                                   f'<line x1="{xp + 5}" y1="{cy + 1}" x2="{xp + 12}" y2="{cy + 1}" stroke="{col}" stroke-width="1.6"/>'
                                   f'<line x1="{xp + 5}" y1="{cy + 4.5}" x2="{xp + 12}" y2="{cy + 4.5}" stroke="{col}" stroke-width="1.6"/>'),
}


def card_badge(kind, label, c):
    h = 46
    w = round(text_width(label, 15.5, bold=True) * 1.12 + 84)
    body = (f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{(h - 2) / 2}" fill="{c["surface"]}" stroke="{c["border"]}" stroke-width="1.2"/>'
            + ICONS[kind](20, h / 2, c["accent"])
            + t(46, h / 2 + 5.5, label, 15.5, c["ink"], 650)
            + t(w - 22, h / 2 + 5, "↗", 14, c["muted"], 600, anchor="end"))
    return svg(w, h, body, label)


def card_now(p, c, phone):
    w = PHONE_W if phone else DESKTOP_W
    pad = 24 if phone else 36
    body = [header(pad, pad + 14, "RIGHT NOW", c, w)]
    y = pad + 30
    for item in p["now"]:
        lines = wrap(item, 16, w - 2 * pad - 22)
        for i, line in enumerate(lines):
            y += 27 if i == 0 else 22
            if i == 0:
                body.append(f'<rect x="{pad}" y="{y - 9}" width="8" height="8" rx="2" fill="{c["accent"]}"/>')
            body.append(t(pad + 22, y, line, 16, c["ink"], 500))
    y += 28
    tiles = p["highlights"]
    # phone: 2 per row when the count is even, otherwise one full-width tile per row
    cols = (2 if len(tiles) % 2 == 0 else 1) if phone else len(tiles)
    gap = 12
    tw_ = (w - 2 * pad - gap * (cols - 1)) / cols
    th = 112 if phone else 118
    for i, tile in enumerate(tiles):
        tx = pad + (i % cols) * (tw_ + gap)
        ty = y + (i // cols) * (th + gap)
        body.append(f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{tw_:.1f}" height="{th}" rx="12" fill="{c["chip"]}" stroke="{c["border"]}"/>')
        body.append(t(tx + 16, ty + 46, tile["value"], 30 if phone else 34, c["accent"], 800, spacing=-0.5))
        body.append(t(tx + 16, ty + 74, tile["label"], 13.5 if phone else 14.5, c["ink"], 600))
        note = tile["note"]
        nsize = 10.5 if phone else 11.5
        while text_width(note, nsize, mono=True) > tw_ - 28 and len(note) > 4:
            note = note[:-2].rstrip() + "…"
        body.append(t(tx + 16, ty + 96, note, nsize, c["muted"], 500, mono=True))
    rows = -(-len(tiles) // cols)
    h = y + rows * th + (rows - 1) * gap + pad
    return svg(w, h, frame(w, h, c) + "".join(body), "Right now")


STATUS = {"live": "LIVE", "private": "PRIVATE", "repo": "OPEN SOURCE"}


def status_mark(xr, y, status, c, size):
    label = STATUS[status]
    lw = text_width(label, size, mono=True) + 0.8 * len(label)
    out = t(xr, y, label, size, c["accent"] if status == "live" else c["muted"], 700, mono=True, anchor="end", spacing=0.8)
    dx = xr - lw - 10
    if status == "live":
        out += f'<circle class="blink" cx="{dx:.1f}" cy="{y - size * 0.36:.1f}" r="3.5" fill="{c["accent"]}"/>'
    elif status == "private":
        out += (f'<rect x="{dx - 4.5:.1f}" y="{y - size * 0.7:.1f}" width="9" height="7" rx="1.5" fill="{c["muted"]}"/>'
                f'<path d="M{dx - 2.6:.1f} {y - size * 0.7:.1f}v-2.2a2.6 2.6 0 0 1 5.2 0v2.2" fill="none" stroke="{c["muted"]}" stroke-width="1.4"/>')
    return out


def card_project(pr, c, phone, right_side):
    """Project card. Cards sit two per row, so each one carries transparent margin on
    its inner side and bottom: that is the gap between cards (README can't set CSS)."""
    inner = card_project_body(pr, c, phone)
    w = CARD_PHONE_W if phone else CARD_W
    m = 14 if phone else 16
    h = int(inner[1])
    return svg(w + m, h + m, f'<g transform="translate({m if right_side else 0},0)">{inner[0]}</g>', pr["name"])


def card_project_body(pr, c, phone):
    w = CARD_PHONE_W if phone else CARD_W
    pad = 18 if phone else 26
    body = []
    if phone:
        h = 214
        body.append(t(pad, 34, pr["kind"].upper(), 12.5, c["muted"], 600, mono=True, spacing=0.6))
        body.append(status_mark(w - pad, 34, pr["status"], c, 12.5))
        body.append(t(pad, 74, pr["name"], 27, c["ink"], 800, spacing=-0.3))
        y = 76
        for line in wrap(pr["summary"], 17.5, w - 2 * pad)[:4]:
            y += 26
            body.append(t(pad, y, line, 17.5, c["muted"]))
    else:
        h = 268
        body.append(t(pad, 44, pr["kind"].upper(), 12, c["muted"], 600, mono=True, spacing=0.8))
        body.append(status_mark(w - pad, 44, pr["status"], c, 12))
        body.append(t(pad, 82, pr["name"], 25, c["ink"], 800, spacing=-0.3))
        y = 84
        for line in wrap(pr["summary"], 15, w - 2 * pad)[:2]:
            y += 22
            body.append(t(pad, y, line, 15, c["muted"]))
        y = max(y, 128) + 8
        for point in pr["points"][:3]:
            y += 23
            body.append(t(pad, y, "→", 14, c["accent"], 700))
            body.append(t(pad + 22, y, point, 14.5, c["ink"], 500))
        cx, cy = pad, h - pad - 26
        for tech in pr["tech"]:
            cw = text_width(tech, 12, mono=True) + 22
            if cx + cw > w - pad:
                break
            b, _ = chip(cx, cy, tech, c, size=12, h=26, mono=True)
            body.append(b)
            cx += cw + 7
    return frame(w, h, c, r=14) + "".join(body), h


def card_experience(p, c, phone):
    w = PHONE_W if phone else DESKTOP_W
    pad = 24 if phone else 36
    body = [header(pad, pad + 14, "EXPERIENCE", c, w)]
    y = pad + 34
    entries = list(p["experience"])
    rail_x = pad + 6 if phone else pad + 168
    content_x = rail_x + 24
    first_y = None
    for e in entries:
        current = e["end"].lower() == "present"
        dates = f'{e["start"]} – {"now" if current else e["end"]}'.upper()
        if phone:
            y += 24
            dot_y = y - 5
            body.append(t(content_x, y, dates, 11.5, c["accent"] if current else c["muted"], 600, mono=True))
            y += 26
            body.append(t(content_x, y, e["company"], 19, c["ink"], 800))
            y += 22
            body.append(t(content_x, y, e["role"], 15, c["accent"], 600))
            y += 20
            body.append(t(content_x, y, e["where"], 11.5, c["muted"], 500, mono=True))
            for pt in e["points"]:
                for i, line in enumerate(wrap(pt, 14.5, w - content_x - pad - 18)):
                    y += 22 if i == 0 else 19
                    if i == 0:
                        body.append(t(content_x, y, "→", 13, c["accent"], 700))
                    body.append(t(content_x + 18, y, line, 14.5, c["muted"]))
            y += 18
        else:
            y += 30
            dot_y = y - 6
            body.append(t(pad, y, dates, 12, c["accent"] if current else c["muted"], 600, mono=True))
            body.append(t(content_x, y, e["company"], 20, c["ink"], 800))
            rx = content_x + text_width(e["company"], 20, bold=True) + 12
            body.append(t(rx, y, e["role"], 16, c["accent"], 600))
            body.append(t(w - pad, y, e["where"], 12, c["muted"], 500, mono=True, anchor="end"))
            y += 28
            px = content_x
            for pt in e["points"]:
                body.append(t(px, y, "→", 13, c["accent"], 700))
                body.append(t(px + 18, y, pt, 14.5, c["muted"]))
                px += 18 + text_width(pt, 14.5) + 28
            y += 22
        first_y = dot_y if first_y is None else first_y
        fill = c["accent"] if current else c["surface"]
        body.append(f'<circle cx="{rail_x}" cy="{dot_y}" r="6" fill="{fill}" stroke="{c["accent"]}" stroke-width="2"/>')
        last_dot = dot_y
    ed = p["education"]
    y += 14 if phone else 18
    body.append(f'<line x1="{pad}" y1="{y}" x2="{w - pad}" y2="{y}" stroke="{c["border"]}" stroke-dasharray="3 5"/>')
    y += 30
    if phone:
        body.append(t(pad, y, ed["degree"], 15, c["ink"], 700))
        y += 21
        body.append(t(pad, y, f'{ed["school"]}  ·  {ed["years"]}', 11.5, c["muted"], 500, mono=True))
    else:
        body.append(t(pad, y, "EDUCATION", 12, c["muted"], 600, mono=True, spacing=1))
        body.append(t(content_x, y, ed["degree"], 16, c["ink"], 700))
        body.append(t(content_x + text_width(ed["degree"], 16, bold=True) + 12, y, ed["school"], 15, c["muted"]))
        body.append(t(w - pad, y, ed["years"], 12, c["muted"], 500, mono=True, anchor="end"))
    h = y + pad
    rail = f'<line x1="{rail_x}" y1="{first_y}" x2="{rail_x}" y2="{last_dot}" stroke="{c["border"]}" stroke-width="2"/>'
    return svg(w, h, frame(w, h, c) + rail + "".join(body), "Experience")


def card_stack(p, c, phone):
    w = PHONE_W if phone else DESKTOP_W
    pad = 24 if phone else 36
    body = [header(pad, pad + 14, "TOOLKIT", c, w)]
    y = pad + 38
    for row in p["stack"]:
        if phone:
            body.append(t(pad, y + 4, row["group"].upper(), 11.5, c["accent"], 700, mono=True, spacing=1))
            chips, bottom = chips_flow(pad, y + 14, w - pad, row["items"], c, size=13.5, h=30)
        else:
            body.append(t(pad, y + 19, row["group"].upper(), 12, c["accent"], 700, mono=True, spacing=1))
            chips, bottom = chips_flow(pad + 110, y, w - pad, row["items"], c, size=14, h=30)
        body.append(chips)
        y = bottom + (20 if phone else 12)
    h = y + pad - (8 if phone else 0)
    return svg(w, h, frame(w, h, c) + "".join(body), "Toolkit")


def levels(counts):
    nz = sorted(v for v in counts if v > 0)
    if not nz:
        return [0] * len(counts)
    q = [nz[int(len(nz) * f)] for f in (0.25, 0.5, 0.75)]
    return [0 if v == 0 else 1 + sum(v > th for th in q) for v in counts]


def card_activity(p, gh, c, phone):
    w = PHONE_W if phone else DESKTOP_W
    pad = 24 if phone else 36
    days = gh["days"]
    total = sum(d["count"] for d in days)
    active = sum(1 for d in days if d["count"])
    body = [header(pad, pad + 14, "ON GITHUB", c, w)]
    y = pad + 64
    num = f"{total:,}"
    big = 34 if phone else 40
    body.append(t(pad, y, num, big, c["accent"], 800, spacing=-0.5))
    body.append(t(pad + text_width(num, big, bold=True) + 12, y - 4, "contributions in the last year", 14.5 if phone else 15.5, c["ink"], 500))
    stats = [f"{active} active days", f'{gh["public_repos"]} public repos']
    if gh.get("stars"):
        stats.append(f'{gh["stars"]} stars')
    if phone:
        y += 26
        body.append(t(pad, y, "  ·  ".join(stats), 12, c["muted"], 500, mono=True))
    else:
        body.append(t(w - pad, y - 4, "  ·  ".join(stats), 12.5, c["muted"], 500, mono=True, anchor="end"))

    # heatmap: weeks as columns, Sunday on top
    first = date.fromisoformat(days[0]["date"])
    offset = (first.weekday() + 1) % 7  # Sunday = 0
    lv = levels([d["count"] for d in days])
    n_weeks = -(-(len(days) + offset) // 7)
    show_weeks = 22 if phone else n_weeks
    start_week = n_weeks - show_weeks
    gap = 3
    cell = min(15.0, (w - 2 * pad - gap * (show_weeks - 1)) / show_weeks)
    grid_w = show_weeks * cell + (show_weeks - 1) * gap
    gx = pad + ((w - 2 * pad) - grid_w) / 2 if phone else pad
    gy = y + 44
    last_month, last_label_x = None, -99
    for i, d in enumerate(days):
        idx = i + offset
        wk, dow = divmod(idx, 7)
        if wk < start_week:
            continue
        cx = gx + (wk - start_week) * (cell + gap)
        cy = gy + dow * (cell + gap)
        body.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="2.5" fill="{c["heat"][lv[i]]}"/>')
        dt = date.fromisoformat(d["date"])
        if dow == 0 or i == 0:
            if dt.month != last_month and (wk - start_week) < show_weeks - 2 and cx - last_label_x > 34:
                body.append(t(cx, gy - 10, dt.strftime("%b"), 11, c["muted"], 500, mono=True))
                last_label_x = cx
            last_month = dt.month
    y = gy + 7 * (cell + gap) + 22
    right = gx + grid_w
    body.append(t(right, y, "more", 11, c["muted"], 500, mono=True, anchor="end"))
    lx = right - text_width("more", 11, mono=True) - 8
    for k in range(4, -1, -1):
        lx -= 14
        body.append(f'<rect x="{lx:.1f}" y="{y - 10}" width="11" height="11" rx="2" fill="{c["heat"][k]}"/>')
    body.append(t(lx - 6, y, "less", 11, c["muted"], 500, mono=True, anchor="end"))
    note = p["github"].get("note")
    if note:
        if phone:
            for line in wrap(note, 13, w - 2 * pad):
                y += 24
                body.append(t(pad, y, line, 13, c["muted"], 500))
        else:
            body.append(t(gx, y, note, 13, c["muted"], 500))
    h = y + pad
    return svg(w, h, frame(w, h, c) + "".join(body), "GitHub activity")


# ---------------------------------------------------------------- README


def write_card(name, render):
    for theme, c in THEMES.items():
        for phone in (False, True):
            out = render(c, phone)
            if out is None:
                continue
            suffix = ("-phone" if phone else "") + f"-{theme}"
            with open(os.path.join(ASSETS, f"{name}{suffix}.svg"), "w", encoding="utf-8") as f:
                f.write(out)


def picture(name, alt, width="100%", href=None, phone=True, height=None):
    src = []
    if phone:
        src.append(f'<source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="assets/{name}-phone-dark.svg">')
        src.append(f'<source media="(max-width: 600px)" srcset="assets/{name}-phone-light.svg">')
    src.append(f'<source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">')
    size = f'height="{height}"' if height else f'width="{width}"'
    tag = f'<picture>{"".join(src)}<img src="assets/{name}-light.svg" {size} alt="{x(alt)}"></picture>'
    return f'<a href="{x(href)}">{tag}</a>' if href else tag


def main():
    p = json.load(open(os.path.join(ROOT, "profile.json"), encoding="utf-8"))
    gh_path = os.path.join(ROOT, "data", "github.json")
    gh = json.load(open(gh_path, encoding="utf-8")) if os.path.exists(gh_path) else None
    os.makedirs(ASSETS, exist_ok=True)
    for f in os.listdir(ASSETS):
        if f.endswith(".svg"):
            os.remove(os.path.join(ASSETS, f))

    links = p["links"]
    md = ["<!-- Generated by scripts/build.py from profile.json. Edit that file, not this one. -->"]

    write_card("hero", lambda c, ph: card_hero(p, c, ph))
    md.append(picture("hero", f'{p["name"]}. {p["title"]}. {p["tagline"]} {p["location"]}. {p["open_to"]}.',
                      href=links.get("portfolio")))

    badges = []
    for kind, label, href in [
        ("portfolio", "Portfolio", links.get("portfolio")),
        ("linkedin", "LinkedIn", links.get("linkedin")),
        ("email", "Email me", f'mailto:{links["email"]}' if links.get("email") else None),
        ("resume", "Resume", links.get("resume") if links.get("resume") and os.path.exists(os.path.join(ROOT, links["resume"])) else None),
    ]:
        if not href:
            continue
        for theme, c in THEMES.items():
            with open(os.path.join(ASSETS, f"badge-{kind}-{theme}.svg"), "w", encoding="utf-8") as f:
                f.write(card_badge(kind, label, c))
        badges.append(picture(f"badge-{kind}", label, href=href, phone=False, height=46))
    md.append('<p align="center">\n' + "\n".join(badges) + "\n</p>")

    write_card("now", lambda c, ph: card_now(p, c, ph))
    hl = "; ".join(f'{h["value"]} {h["label"]} ({h["note"]})' for h in p["highlights"])
    md.append(picture("now", f'Right now: {"; ".join(p["now"])}. Highlights: {hl}.'))

    cards = []
    for i, pr in enumerate(p["projects"]):
        write_card(f'project-{pr["id"]}', lambda c, ph, pr=pr, i=i: card_project(pr, c, ph, i % 2 == 1))
        alt = f'{pr["name"]} ({pr["kind"]}, {STATUS[pr["status"]].lower()}): {pr["summary"]} {"; ".join(pr["points"])}. Built with {", ".join(pr["tech"])}.'
        cards.append(picture(f'project-{pr["id"]}', alt, width="49%", href=pr.get("url")))
    md.append('<p align="center">\n' + "\n".join(cards) + "\n</p>")

    write_card("experience", lambda c, ph: card_experience(p, c, ph))
    exp = "; ".join(f'{e["role"]} at {e["company"]}, {e["where"]} ({e["start"]} to {e["end"]}): {", ".join(e["points"])}' for e in p["experience"])
    ed = p["education"]
    md.append(picture("experience", f'Experience: {exp}. Education: {ed["degree"]}, {ed["school"]}, {ed["years"]}.'))

    write_card("stack", lambda c, ph: card_stack(p, c, ph))
    md.append(picture("stack", "Toolkit: " + "; ".join(f'{r["group"]}: {", ".join(r["items"])}' for r in p["stack"])))

    if gh and p["github"].get("show_activity"):
        write_card("activity", lambda c, ph: card_activity(p, gh, c, ph))
        total = sum(d["count"] for d in gh["days"])
        md.append(picture("activity", f'GitHub: {total} contributions in the last year, {gh["public_repos"]} public repos. {p["github"].get("note", "")}'))

    contact = f'<a href="mailto:{x(links["email"])}">{x(links["email"])}</a>' if links.get("email") else ""
    md.append(f'<p align="center"><sub>{x(p["title"])} · {x(p["location"])} · {contact}<br>'
              f'Cards rebuilt daily from live GitHub data</sub></p>')

    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(md) + "\n")
    print(f"Wrote README.md and {len(os.listdir(ASSETS))} files in assets/.")


if __name__ == "__main__":
    main()
