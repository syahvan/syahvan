"""Draw the newest songs from two public Spotify playlists. No login needed.

Usage: python3 scripts/music.py
Writes assets/music-{dark,light}.svg. Standard library only.
"""
import json
import re
import unicodedata
import urllib.request
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
PLAYLISTS = [  # (Spotify playlist ID, label, heading)
    ("03FZWn91Kj59R3B1ysRmoM", "headphones_on", "Movie and anime scores"),
    ("3son5CYztQaNjDBllTTTXr", "mic_on", "Karaoke night"),
]
SONGS = 5
THEMES = {
    "dark": dict(bg="#0d1117", card="#151b23", line="#30363d", fg="#f0f6fc", muted="#9198a1",
                 on="#0d1117", colors=["#d2a8ff", "#3fb950"], fills=["#4a2d5c", "#1d4a35"]),
    "light": dict(bg="#ffffff", card="#f6f8fa", line="#d1d9e0", fg="#1f2328", muted="#59636e",
                  on="#ffffff", colors=["#8250df", "#1a7f37"], fills=["#ead9fb", "#c9f0d5"]),
}
W, H = 860, 440


def fetch(playlist):
    req = urllib.request.Request(f"https://open.spotify.com/embed/playlist/{playlist}",
                                 headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=30).read().decode()
    data = json.loads(re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)[1])
    tracks = data["props"]["pageProps"]["state"]["data"]["entity"]["trackList"]
    if not tracks:
        raise SystemExit(f"Playlist {playlist} returned no songs; keeping the old panel.")
    return tracks


def shorten(text, limit):
    """Cut text to a display width, counting East Asian characters as two."""
    width = 0
    for i, ch in enumerate(text):
        width += 2 if unicodedata.east_asian_width(ch) in "WF" else 1
        if width > limit:
            return text[:i].rstrip() + "…"
    return text


def describe(track):
    title = track["title"]
    artist = track["subtitle"].replace("\xa0", " ").split(",")[0].strip()
    source = re.search(r"""from ['"‘“](.+?)['"’”](?!\w)""", title, re.I)
    title = re.sub(r"\s*(\(feat\..*?\)|\s-\s.*)$", "", title, flags=re.I)
    if source:
        artist += f" · {source[1]}"
    return escape(shorten(title, 34)), escape(shorten(artist, 42))


def vinyl(color, fill, t):
    return (f'<g class="spin"><circle r="36" fill="{fill}" stroke="{color}" stroke-width="3"/>'
            f'<g fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round">'
            f'<path d="M-26 0A26 26 0 0 1 0 -26M26 0A26 26 0 0 1 0 26M-19 0A19 19 0 0 1 0 -19M19 0A19 19 0 0 1 0 19"/></g>'
            f'<circle r="11" fill="{color}"/><circle r="3" fill="{t["bg"]}"/></g>')


def mic(color, fill, t):
    return (f'<g class="sway"><rect x="-13" y="-36" width="26" height="42" rx="13" fill="{fill}" stroke="{color}" stroke-width="3"/>'
            f'<path d="M-6 -22H6M-6 -13H6" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
            f'<path d="M-23 -8C-23 24 23 24 23 -8M0 16V34M-13 34H13" fill="none" stroke="{color}" stroke-width="3" stroke-linecap="round"/></g>')


def card(i, tracks, t):
    _, label, heading = PLAYLISTS[i]
    color, fill, x, y = t["colors"][i], t["fills"][i], 20 + i * 415, 56
    width = len(label) * 8.4 + 12
    bars = "".join(
        f'<rect class="bar" x="{x + 160 + k * 11}" y="{y + 78}" width="6" height="30" rx="3" fill="{color}" '
        f'style="animation-delay:-{(k * 7 % 10) / 7:.2f}s"/>' for k in range(20))
    songs = ""
    for k, track in enumerate(reversed(tracks[-SONGS:])):
        title, artist = describe(track)
        top = y + 168 + k * 42
        songs += (f'<circle cx="{x + 32}" cy="{top - 3}" r="4" fill="{color}"/>'
                  f'<text x="{x + 48}" y="{top}" font-size="16" font-weight="600" fill="{t["fg"]}">{title}</text>'
                  f'<text x="{x + 48}" y="{top + 18}" font-size="13.5" fill="{t["muted"]}">{artist}</text>')
    return (f'<rect x="{x}" y="{y}" width="405" height="366" rx="10" fill="{t["card"]}" stroke="{t["line"]}"/>'
            f'<g transform="translate({x + 79} {y + 83})">{(vinyl, mic)[i](color, fill, t)}</g>'
            f'<rect x="{x + 27}" y="{y + 36}" width="104" height="94" fill="none" stroke="{color}" stroke-width="2.5"/>'
            f'<rect x="{x + 26}" y="{y + 13}" width="{width:g}" height="23" fill="{color}"/>'
            f'<text class="m" x="{x + 32}" y="{y + 29}" font-size="14" font-weight="600" fill="{t["on"]}" '
            f'textLength="{width - 12:g}" lengthAdjust="spacingAndGlyphs">{label}</text>'
            f'<text x="{x + 160}" y="{y + 60}" font-size="19" font-weight="700" fill="{t["fg"]}">{heading}</text>'
            f'{bars}{songs}')


def render(playlists, t):
    cards = "\n".join(card(i, tracks, t) for i, tracks in enumerate(playlists))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="title">
<title id="title">Newest songs from my Spotify playlists</title>
<style>
text{{font-family:-apple-system,"Segoe UI",Helvetica,Arial,sans-serif}}
.m{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"DejaVu Sans Mono",monospace}}
.spin{{animation:spin 4s linear infinite}}
.sway{{animation:sway 2s ease-in-out infinite alternate}}
.bar{{transform-box:fill-box;transform-origin:bottom;animation:eq .7s ease-in-out infinite alternate}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
@keyframes sway{{from{{transform:rotate(-8deg)}}to{{transform:rotate(8deg)}}}}
@keyframes eq{{from{{transform:scaleY(.15)}}to{{transform:scaleY(1)}}}}
@media (prefers-reduced-motion:reduce){{.spin,.sway,.bar{{animation:none}}}}
</style>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t["bg"]}" stroke="{t["line"]}"/>
<text class="m" x="22" y="37" font-size="18" font-weight="600" fill="{t["fg"]}">off the clock: newest in my spotify playlists</text>
{cards}
</svg>
'''


if __name__ == "__main__":
    songs = [fetch(playlist) for playlist, _, _ in PLAYLISTS]
    for name, theme in THEMES.items():
        (ASSETS / f"music-{name}.svg").write_text(render(songs, theme), encoding="utf-8")
