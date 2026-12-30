"""Draw the past year of GitHub contributions as an object-detection scene.

Usage: python3 scripts/contributions.py <username>
Writes assets/contributions-{dark,light}.svg. Standard library only.
"""
import re
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
THEMES = {
    "dark": dict(bg="#0d1117", line="#30363d", fg="#f0f6fc", muted="#9198a1",
                 cells=["#161b22", "#1f3a5f", "#1f5fa8", "#388bfd", "#79c0ff"],
                 streak="#3fb950", week="#ffa657", on_label="#0d1117"),
    "light": dict(bg="#ffffff", line="#d1d9e0", fg="#1f2328", muted="#59636e",
                  cells=["#ebeff3", "#cfe5ff", "#80bdff", "#2f81f7", "#0a4a9e"],
                  streak="#1a7f37", week="#bc4c00", on_label="#ffffff"),
}
W, H, STEP, CELL, TOP = 860, 240, 15, 12, 86


def fetch(user):
    """Return {date: (count, level)} from the public contribution calendar."""
    req = urllib.request.Request(f"https://github.com/users/{user}/contributions",
                                 headers={"User-Agent": "profile-readme"})
    html = urllib.request.urlopen(req, timeout=30).read().decode()
    counts = {}
    for target, text in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)', html):
        n = re.match(r"\s*([\d,]+) contribution", text)
        counts[target] = int(n[1].replace(",", "")) if n else 0
    days = {}
    for tag in re.findall(r"<td[^>]*data-date=[^>]*>", html):
        attr = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        days[date.fromisoformat(attr["data-date"])] = (counts[attr["id"]], int(attr["data-level"]))
    if len(days) < 300:
        sys.exit(f"Only parsed {len(days)} days; GitHub's markup may have changed.")
    return dict(sorted(days.items()))


def longest_streak(days):
    best, run = [], []
    for day, (count, _) in days.items():
        run = run + [day] if count else []
        if len(run) > len(best):
            best = run
    return best


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def render(days, t):
    first = min(days)
    start = first - timedelta(days=(first.weekday() + 1) % 7)  # weeks start on Sunday
    week = lambda d: (d - start).days // 7
    left = (W - (week(max(days)) + 1) * STEP + STEP - CELL) / 2
    x = lambda d: left + week(d) * STEP
    y = lambda d: TOP + (d - start).days % 7 * STEP

    cells = "\n".join(
        f'<rect class="c" x="{x(d):g}" y="{y(d)}" width="{CELL}" height="{CELL}" rx="2.5" '
        f'fill="{t["cells"][lvl]}" style="animation-delay:{week(d) * .035:.2f}s"/>'
        for d, (_, lvl) in days.items())

    def box(ds, label, color, below, delay):
        x1, x2 = min(map(x, ds)) - 4, max(map(x, ds)) + CELL + 4
        y1, y2 = min(map(y, ds)) - 4, max(map(y, ds)) + CELL + 4
        width = len(label) * 9 + 14
        lx = min(max(x1 - 1, 12), W - 12 - width)
        # Labels sit outside the grid so they never cover cells or each other.
        ly = TOP + 7 * STEP + 5 if below else TOP - 34
        edge, cx = (y2, ly) if below else (y1, ly + 24), (x1 + x2) / 2
        return (f'<g class="b" style="animation-delay:{delay}s">'
                f'<path d="M{cx:g} {edge[0]:g}V{edge[1]:g}" stroke="{color}" stroke-width="2"/>'
                f'<rect x="{x1:g}" y="{y1:g}" width="{x2 - x1:g}" height="{y2 - y1:g}" fill="none" stroke="{color}" stroke-width="2.5"/>'
                f'<rect x="{lx:g}" y="{ly}" width="{width}" height="24" fill="{color}"/>'
                f'<text x="{lx + 7:g}" y="{ly + 17}" font-size="15" font-weight="600" fill="{t["on_label"]}" '
                f'textLength="{width - 14}" lengthAdjust="spacingAndGlyphs">{label}</text></g>')

    boxes, total = [], sum(c for c, _ in days.values())
    if total:
        weeks = {}
        for d in days:
            weeks.setdefault(week(d), []).append(d)
        busiest = max(weeks.values(), key=lambda ds: sum(days[d][0] for d in ds))
        peak = sum(days[d][0] for d in busiest)
        streak = longest_streak(days)
        boxes = [box(streak, f"longest_streak {plural(len(streak), 'day')}", t["streak"], False, 2.2),
                 box(busiest, f"busiest_week {plural(peak, 'contribution')}", t["week"], True, 2.6)]
    title = f"{total:,} contributions in the last year"
    newline = "\n"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="title">
<title id="title">{title}</title>
<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"DejaVu Sans Mono",monospace}}
.c{{animation:show .3s linear both}}
.b{{animation:show .2s linear both}}
.s{{opacity:0;animation:scan 2s linear}}
@keyframes show{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes scan{{from{{transform:translateX(0);opacity:.9}}to{{transform:translateX({W - 2 * left:g}px);opacity:.9}}}}
@media (prefers-reduced-motion:reduce){{.c,.b,.s{{animation:none}}}}
</style>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t["bg"]}" stroke="{t["line"]}"/>
<text x="{left:g}" y="32" font-size="18" font-weight="600" fill="{t["fg"]}">{title}</text>
{cells}
<rect class="s" x="{left:g}" y="{TOP - 6}" width="3" height="{7 * STEP + 9}" fill="{t["streak"]}"/>
{newline.join(boxes)}
</svg>
'''


if __name__ == "__main__":
    data = fetch(sys.argv[1])
    for name, theme in THEMES.items():
        (ASSETS / f"contributions-{name}.svg").write_text(render(data, theme))
