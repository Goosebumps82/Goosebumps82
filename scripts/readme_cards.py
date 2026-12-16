"""Draw the guide-inspired pixel stats, language grid and yearly calendar cards."""
import datetime as dt
import html
import os
import sys

from city import fetch

FONT = 'font-family="Segoe UI,Arial,sans-serif"'
MONO = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"'
BG = '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#211324"/><stop offset=".52" stop-color="#151121"/><stop offset="1" stop-color="#0f1720"/></linearGradient><radialGradient id="glow"><stop stop-color="#fa5258" stop-opacity=".2"/><stop offset="1" stop-color="#fa5258" stop-opacity="0"/></radialGradient><filter id="depth" x="-20%" y="-20%" width="150%" height="160%"><feDropShadow dx="0" dy="5" stdDeviation="4" flood-color="#000" flood-opacity=".35"/></filter></defs>'


def svg_start(w, h, label):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(label)}">', BG, f'<rect width="{w}" height="{h}" rx="24" fill="url(#bg)"/><circle cx="{w-40}" cy="0" r="270" fill="url(#glow)"/>']


def shade(color, amount):
    value = color.lstrip("#")
    if len(value) != 6:
        return color
    rgb = [int(value[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(v * (1 - amount)):02x}" for v in rgb)


def iso_cube(x, y, size, color, title=""):
    top = f"{x},{y+4} {x+4},{y} {x+size+4},{y} {x+size},{y+4}"
    left = f"{x},{y+4} {x+size},{y+4} {x+size},{y+size+4} {x},{y+size+4}"
    right = f"{x+size},{y+4} {x+size+4},{y} {x+size+4},{y+size} {x+size},{y+size+4}"
    label = f"<title>{html.escape(title)}</title>" if title else ""
    return (f'<g filter="url(#depth)">{label}'
            f'<polygon points="{left}" fill="{shade(color,.48)}"/>'
            f'<polygon points="{right}" fill="{shade(color,.3)}"/>'
            f'<polygon points="{top}" fill="{color}"/></g>')


def stats_svg(d):
    out = svg_start(1200, 350, f'{d["total"]} contributions, {d["active"]} active days, {d["commits"]} commits, {d["prs"]} pull requests, {d["stars"]} stars and {d["repos"]} public repositories')
    out.append(f'<text x="36" y="38" fill="#fb777b" font-size="13" {MONO}>~/year-in-code · {dt.date.today():%d %b %Y}</text>')
    vals = [("CONTRIBUTIONS", d["total"], "last 12 months"), ("ACTIVE DAYS", d["active"], "last 12 months"), ("COMMITS", d["commits"], "last 12 months"), ("PULL REQUESTS", d["prs"], "last 12 months"), ("STARS", d["stars"], "public repos"), ("PUBLIC REPOS", d["repos"], "owned")]
    for i, (label, val, sub) in enumerate(vals):
        col, row = i % 3, i // 3
        x, y, w, h = 36 + col * 376, 66 + row * 126, 356, 108
        blocks = min(10, max(1, int((val or 0) ** .5)))
        out.append(f'<rect x="{x}" y="{y+5}" width="{w}" height="{h}" rx="15" fill="#08070d" fill-opacity=".8"/><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="15" fill="#fff" fill-opacity=".035" stroke="#fff" stroke-opacity=".13" filter="url(#depth)"/>')
        out.append(f'<text x="{x+18}" y="{y+25}" fill="#bdafbd" font-size="10" letter-spacing="1.2" {FONT}>{label}</text>')
        out.append(f'<text x="{x+18}" y="{y+71}" fill="#fff6f1" font-size="32" font-weight="800" {MONO}>{val:,}</text>')
        out.append(f'<text x="{x+18}" y="{y+91}" fill="#887b8b" font-size="10" {FONT}>{sub}</text>')
        for j in range(blocks):
            bx = x + w - 20 - (j % 5) * 13
            by = y + h - 18 - (j // 5) * 13
            out.append(iso_cube(bx, by, 7, "#fa6268"))
    out.append(f'<text x="36" y="337" fill="#786c7b" font-size="10" {MONO}>GitHub public profile data · refreshed daily</text></svg>')
    return ''.join(out)


def language_svg(d):
    w, h = 1200, 350
    out = svg_start(w, h, '100-square map of the language mix across public GitHub repositories')
    out.append(f'<text x="36" y="38" fill="#fb777b" font-size="13" {MONO}>~/language-mosaic · public repository code size</text>')
    languages = d["langs"][:6]
    total = sum(size for _, (size, _) in d["langs"]) or 1
    chosen = [(name, size, color) for name, (size, color) in languages]
    rest = total - sum(size for _, size, _ in chosen)
    if rest > 0:
        chosen.append(("Other", rest, "#74677a"))
    exact = [size * 100 / total for _, size, _ in chosen]
    counts = [int(p) for p in exact]
    for index in sorted(range(len(exact)), key=lambda i: exact[i]-counts[i], reverse=True)[:100-sum(counts)]:
        counts[index] += 1
    cells = [color for (_, _, color), count in zip(chosen, counts) for _ in range(count)][:100]
    for i, color in enumerate(cells):
        x, y = 40 + (i % 10) * 22, 76 + (i // 10) * 22
        out.append(iso_cube(x, y, 12, color, f'{color} language pixel {i+1}'))
    out.append(f'<text x="340" y="78" fill="#fff6f1" font-size="19" font-weight="700" {FONT}>A hundred pixels, your actual code</text>')
    out.append(f'<text x="340" y="104" fill="#b8aab8" font-size="12" {FONT}>Each square represents 1% of the language bytes in public repositories.</text>')
    for i, ((name, size, color), count) in enumerate(zip(chosen, counts)):
        x, y = 342 + (i % 2) * 320, 145 + (i // 2) * 48
        share = size / total * 100
        out.append(f'<rect x="{x}" y="{y-12}" width="11" height="11" rx="2" fill="{color}"/>')
        out.append(f'<text x="{x+20}" y="{y-2}" fill="#f5eaf2" font-size="14" {FONT}>{html.escape(name)}</text>')
        out.append(f'<text x="{x+280}" y="{y-2}" fill="#c7b8c4" font-size="12" text-anchor="end" {MONO}>{share:.1f}%</text>')
    out.append(f'<text x="36" y="337" fill="#786c7b" font-size="10" {MONO}>based on repository language bytes · refreshed daily</text></svg>')
    return ''.join(out)


def calendar_svg(d):
    weeks = d["weeks"][-52:]
    days = [day for week in weeks for day in week["contributionDays"]]
    out = svg_start(1200, 250, f'{d["total"]} contributions across the last 12 months and best streak of {d["streak"]} days')
    out.append(f'<text x="34" y="36" fill="#fb777b" font-size="13" {MONO}>~/yearly-pulse</text>')
    out.append(f'<text x="34" y="105" fill="#fff6f1" font-size="46" font-weight="800" {MONO}>{d["streak"]}</text>')
    out.append(f'<text x="36" y="132" fill="#d0c3d0" font-size="13" {FONT}>best-day streak</text>')
    out.append(f'<text x="36" y="167" fill="#fff6f1" font-size="21" font-weight="700" {FONT}>{d["active"]} active days</text>')
    out.append(f'<text x="36" y="190" fill="#938596" font-size="11" {FONT}>in the last 12 months</text>')
    x0, y0, pitch = 315, 76, 14
    for i, day in enumerate(days):
        col, row = i // 7, i % 7
        count = day["contributionCount"]
        color = "#302837" if count == 0 else ("#792b38" if count < 3 else "#b73c4a" if count < 6 else "#e85a63" if count < 10 else "#ff8d8e")
        out.append(iso_cube(x0+col*pitch, y0+row*pitch, 8, color, f'{day["date"]}: {count} contributions'))
    out.append(f'<text x="315" y="213" fill="#887b8b" font-size="10" {MONO}>52 weeks · each square is one day</text></svg>')
    return ''.join(out)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: readme_cards.py <github-user> <output-dir>")
    login, output = sys.argv[1:]
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GITHUB_TOKEN")
    data = fetch(login, token)
    os.makedirs(output, exist_ok=True)
    for filename, content in [("stats.svg", stats_svg(data)), ("language-grid.svg", language_svg(data)), ("yearly-pulse.svg", calendar_svg(data))]:
        with open(os.path.join(output, filename), "w", encoding="utf-8") as file:
            file.write(content)
    print(f"wrote live profile cards for {login}")
