"""Build the profile images from GitHub's public data and local design settings."""

import argparse
from datetime import date
from html import escape
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
USER = "scinloop"
TAGLINE = "Tools, projects & learning notes"
PALETTES = {
    "light": dict(bg="#f5f9fc", border="#c9dbe7", ink="#112739", muted="#426076",
                  accent="#006c72", grid="#dce8ef", zero="#d8e6ee",
                  levels=("#80cfca", "#45b5af", "#208e8c", "#067072")),
    "dark": dict(bg="#101a25", border="#314458", ink="#e7f4fc", muted="#a1b9cb",
                 accent="#75e6d4", grid="#233446", zero="#263b4e",
                 levels=("#347672", "#349d91", "#4fc5b2", "#75e6d4")),
}


def request(url, api=False):
    headers = {"User-Agent": f"{USER}-profile-assets", "Accept-Language": "en-US"}
    token = os.getenv("GH_TOKEN")
    if api:
        headers["Accept"] = "application/vnd.github+json"
        if token:
            headers["Authorization"] = f"Bearer {token}"
    return urlopen(Request(url, headers=headers), timeout=30)


class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.labels = {}
        self.tooltip = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "ContributionCalendar-day" in attrs.get("class", "").split():
            self.cells[attrs["id"]] = (date.fromisoformat(attrs["data-date"]), int(attrs["data-level"]))
        if tag == "tool-tip" and attrs.get("for") in self.cells:
            self.tooltip = attrs["for"]
            self.labels[self.tooltip] = ""

    def handle_data(self, data):
        if self.tooltip:
            self.labels[self.tooltip] += data

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tooltip = None

    def days(self):
        entries = []
        for key, (day, level) in self.cells.items():
            match = re.match(r"(No|[\d,]+) contributions?\b", self.labels.get(key, "").strip())
            if not match or not 0 <= level <= 4:
                raise ValueError(f"Unrecognized GitHub calendar cell for {day}")
            raw = match[1]
            count = 0 if raw == "No" else int(raw.replace(",", ""))
            if bool(count) != bool(level):
                raise ValueError(f"Inconsistent GitHub calendar cell for {day}")
            entries.append((day, level, count))
        entries.sort()
        if not 365 <= len(entries) <= 373 or (entries[-1][0] - entries[0][0]).days != len(entries) - 1:
            raise ValueError("Expected a contiguous year of GitHub calendar data")
        return entries[-365:]


def fetch_data():
    parser = CalendarParser()
    with request(f"https://github.com/users/{USER}/contributions") as response:
        parser.feed(response.read().decode())
    days = parser.days()

    base = f"https://api.github.com/users/{USER}"
    with request(base, api=True) as response:
        user = json.load(response)
    repos = []
    page = 1
    while True:
        query = urlencode({"type": "owner", "per_page": 100, "page": page})
        with request(f"{base}/repos?{query}", api=True) as response:
            batch = json.load(response)
            has_next = 'rel="next"' in response.headers.get("Link", "")
        repos.extend(batch)
        if not has_next:
            break
        page += 1
    public = [repo for repo in repos if not repo["private"]]
    original = [repo for repo in public if not repo["fork"]]
    stats = [
        ("PUBLIC REPOS", len(public)),
        ("REPO STARS", sum(repo["stargazers_count"] for repo in original)),
        ("FOLLOWERS", user["followers"]),
        ("CONTRIBUTIONS", sum(count for _, _, count in days)),
    ]
    print(f"{days[0][0]} to {days[-1][0]} | {dict(stats)}")
    return days, stats


def svg(width, height, title, content):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}" role="img"><title>{escape(title)}</title>\n'
            f'{content}\n</svg>\n')


def label(x, y, value, size, color, bold=False, mono=True):
    font = "monospace" if mono else "system-ui, sans-serif"
    weight = ' font-weight="700"' if bold else ""
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-family="{font}"{weight}>{escape(str(value))}</text>')


def panel(height, p):
    return (f'<rect x=".5" y=".5" width="959" height="{height - 1}" rx="18" '
            f'fill="{p["bg"]}" stroke="{p["border"]}"/>')


def banner(p):
    grid = "".join(f'<path d="M{x} 25v208 M566 {y}h362"/>'
                   for x, y in zip(range(566, 927, 24), range(44, 213, 12)))
    lines = ('<path d="M574 160h55l35-35h46l37-38h47l45 45h65"/>'
             '<path opacity=".55" d="M601 195h88l38-37h56l19 19h70l29-29"/>'
             '<path opacity=".35" d="M634 67h89l23 23m72-37h45l35 35"/>')
    nodes = "".join(f'<circle cx="{x}" cy="{y}" r="4"/>' for x, y in
                    [(574, 160), (710, 125), (794, 87), (904, 132), (601, 195), (872, 177),
                     (634, 67), (818, 53)])
    return svg(960, 258, f"{USER} · GitHub profile", panel(258, p) + f'''
<g stroke="{p["grid"]}" fill="none">{grid}</g>
<g stroke="{p["accent"]}" fill="none" stroke-width="1.5" stroke-linejoin="round">{lines}</g>
<g stroke="{p["accent"]}" fill="{p["bg"]}" stroke-width="1.5">{nodes}</g>
<rect x="48" y="49" width="22" height="3" rx="1.5" fill="{p["accent"]}"/>
{label(82, 55, "GITHUB PROFILE", 16, p["muted"], True)}
{label(44, 149, USER, 84, p["ink"], True, mono=False)}
<path d="M48 176h476" stroke="{p["border"]}"/>
{label(48, 214, "PROJECTS / CODE / EXPERIMENTS", 20, p["accent"], True)}
''')


def typing(p):
    steps = len(TAGLINE)
    # textLength makes one animation step match one monospace character.
    width = steps * 22
    return svg(960, 62, TAGLINE, f'''
<style>
.reveal {{ transform-origin: 66px 0; animation: type 7s steps({steps}, end) infinite; }}
.cursor {{ animation: blink 1s step-end infinite; }}
.caret {{ animation: follow 7s steps({steps}, end) infinite; }}
@keyframes type {{ 0%, 7% {{ transform: scaleX(0); }} 48%, 100% {{ transform: scaleX(1); }} }}
@keyframes follow {{ 0%, 7% {{ transform: translateX(-{width}px); }} 48%, 100% {{ transform: translateX(0); }} }}
@keyframes blink {{ 50% {{ opacity: 0; }} }}
@media (prefers-reduced-motion: reduce) {{ .reveal, .cursor, .caret {{ animation: none; }} }}
</style>
<defs>
  <clipPath id="typing"><rect class="reveal" x="66" y="0" width="{width + 2}" height="62"/></clipPath>
</defs>
{label(27, 43, "›", 36, p["accent"], True)}
<text x="66" y="43" textLength="{width}" lengthAdjust="spacingAndGlyphs" fill="{p["ink"]}"
  font-size="34" font-family="monospace" clip-path="url(#typing)">{escape(TAGLINE)}</text>
<g class="caret"><rect class="cursor" x="{69 + width}" y="17" width="4" height="31" rx="2" fill="{p["accent"]}"/></g>
''')


def statistics(stats, p):
    parts = [panel(154, p)]
    for index, (name, count) in enumerate(stats):
        x = 32 + index * 236
        if index:
            parts.append(f'<path d="M{x - 20} 32v90" stroke="{p["border"]}"/>')
        parts.extend([label(x, 52, name, 18, p["muted"], True),
                      label(x, 110, f"{count:,}", 42, p["ink"], True, mono=False)])
    title = ", ".join(f"{name.lower()} {count:,}" for name, count in stats)
    return svg(960, 154, title, "\n".join(parts))


def prism(x, y, height, color, outline):
    a = (x, y - height)
    b = (x + 13, y + 4 - height)
    c = (x + 6, y + 9 - height)
    d = (x - 7, y + 5 - height)
    floor_c = (c[0], c[1] + height)
    faces = [
        ((d, c, floor_c, (d[0], d[1] + height)), .72),
        ((c, b, (b[0], b[1] + height), floor_c), .51),
        ((a, b, c, d), 1),
    ]
    result = []
    for vertices, shade in faces:
        points = " ".join(f"{px},{py:.1f}" for px, py in vertices)
        fill = "#" + "".join(f"{round(int(color[i:i+2], 16) * shade):02x}" for i in (1, 3, 5))
        result.append(f'<polygon points="{points}" fill="{fill}" stroke="{outline}" stroke-width=".65"/>')
    return "".join(result)


def contributions(days, p):
    total = sum(count for _, _, count in days)
    first, last = days[0][0], days[-1][0]
    date_range = f"{first:%Y.%m.%d} — {last:%Y.%m.%d}"
    peak = max(count for _, _, count in days)
    parts = [
        panel(318, p),
        label(32, 48, f"{total:,} CONTRIBUTIONS", 23, p["ink"], True),
        label(32, 77, date_range, 17, p["muted"]),
    ]
    tiles = []
    week_offset = (first.weekday() + 1) % 7  # GitHub weeks start on Sunday.
    for index, (_, level, count) in enumerate(days):
        week, weekday = divmod(index + week_offset, 7)
        x = 87 + 15 * week - 8 * weekday
        y = 124 + 1.7 * week + 6.2 * weekday
        height = 3 + (58 * math.log1p(count) / math.log1p(peak) if count else 0)
        color = p["levels"][level - 1] if level else p["zero"]
        tiles.append((y, x, height, color))
    parts.extend(prism(x, y, height, color, p["bg"])
                 for y, x, height, color in sorted(tiles))
    parts.append(label(32, 280, "LESS", 16, p["muted"], True))
    for index, color in enumerate((p["zero"], *p["levels"])):
        parts.append(f'<rect x="{88 + index * 23}" y="266" width="17" height="17" rx="3" fill="{color}"/>')
    parts.append(label(210, 280, "MORE", 16, p["muted"], True))
    return svg(960, 318, f"{total:,} GitHub contributions, {date_range}", "\n".join(parts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design-only", action="store_true", help="Rebuild banner and typing offline")
    args = parser.parse_args()
    data = None if args.design_only else fetch_data()
    images = {}
    for theme, palette in PALETTES.items():
        images[f"banner-{theme}"] = banner(palette)
        images[f"typing-{theme}"] = typing(palette)
        if data:
            days, stats = data
            images[f"stats-{theme}"] = statistics(stats, palette)
            images[f"contributions-{theme}"] = contributions(days, palette)
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    for name, content in images.items():
        target = assets / f"{name}.svg"
        target.write_bytes(content.encode("utf-8"))


if __name__ == "__main__":
    main()
