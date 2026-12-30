"""Draw Miku Live: a pixel concert where each light stick in the crowd is one week of contributions.

In the workflow:  GITHUB_TOKEN=... python3 art/miku_live.py USER OUT_DIR
On your computer: python3 art/miku_live.py USER OUT_DIR weeks.json
                  (weeks.json is a list of weekly totals, for example [3, 0, 12])

Writes miku-live-light.svg and miku-live-dark.svg. If anything fails, it stops
with an error and writes nothing, so the last published picture stays online.
"""
import base64
import json
import math
import os
import random
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from pixel import banded, dither, png, png_size, rgb, sprite, sprite_css, svg, text_path

W, H = 352, 136
SING_FRAMES, BEAM_FRAMES, STICK_FRAMES, LEVELS = 24, 4, 12, 5
THEMES = {
    "dark": dict(sky=["#0d1117", "#0f1b26", "#112733", "#143540", "#18454d"], teal="#2f8f94", pink="#8c3a74",
                 top=["#1f5b62", "#2a7378"], rim="#49beba", side=["#1a7f83", "#12555f"], spot="#5fe0d6",
                 screen="#0a1c24", pit="#07141b", bar="#1f6a70", bar2="#6e2f5e", text="#d8f6f3"),
    "light": dict(sky=["#f4fffd", "#e6faf7", "#d5f4f0", "#c2ece8", "#aee2df"], teal="#8fe3dc", pink="#f7b3d6",
                  top=["#ffffff", "#e3f7f5"], rim="#31beba", side=["#31beba", "#168592"], spot="#a5ece5",
                  screen="#ffffff", pit="#1c5c69", bar="#a9e8e2", bar2="#f7c1dd", text="#24545a"),
}
QUERY = """query($user: String!) { user(login: $user) { contributionsCollection {
  contributionCalendar { weeks { contributionDays { contributionCount } } } } } }"""


def fetch_weeks(user):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"user": user}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    if reply.get("errors"):
        sys.exit(f"GitHub said: {reply['errors']}")
    calendar = reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [sum(d["contributionCount"] for d in w["contributionDays"]) for w in calendar["weeks"]]


def background(t):
    """Sky, moving light beams, screen and stage, as a strip of frames."""
    sky, top, side = ([rgb(c) for c in t[k]] for k in ("sky", "top", "side"))
    colour = {k: rgb(t[k]) for k in ("teal", "pink", "rim", "spot", "screen", "pit")}
    rows = []
    for y in range(H):
        for frame in range(BEAM_FRAMES):
            lean = -0.45 + 0.3 * frame
            for x in range(W):
                p = banded(x, y, y / 105, sky)
                for i, start in enumerate((40, 92, 260, 312)):
                    centre = start + y * lean * (1 if i % 2 else -1)
                    if abs(x - centre) < 3 + y * 0.2 and dither(x, y, 0.85 - y / 110):
                        p = colour["pink" if i % 2 else "teal"]
                if dither(x, y, (y - 72) / 34):  # the dark crowd around the stage
                    p = colour["pit"]
                corner = max(110 - x, x - 241, 0) + max(11 - y, 0)  # rounded screen
                if 104 <= x < 248 and 5 <= y < 88 and corner < 9:
                    edge = x in (104, 105, 246, 247) or y in (5, 6) or corner > 6
                    p = colour["rim"] if edge else colour["screen"]
                dx = (x - 175.5) / 116
                for lift, paint in ((7, "side"), (0, "top")):
                    dy = (y - 95 - lift) / 11
                    if dx * dx + dy * dy < 1 or (paint == "side" and abs(dx) < 1 and 95 <= y < 102):
                        r = dx * dx + dy * dy
                        if paint == "side":
                            p = side[dither(x, y, abs(dx))]
                        elif r > 0.86:
                            p = colour["rim"]
                        elif ((x - 175.5) / 36) ** 2 + ((y - 96) / 5) ** 2 < 1:
                            p = colour["spot"]
                        else:
                            p = top[dither(x, y, 0.5 + dy / 2)]
                rows.append(p)
    return png(W * BEAM_FRAMES, H, rows)


def crowd(weeks):
    """One light stick per week, in three arcs around the stage, oldest on the left. Busier weeks are longer and swing more."""
    sheet = (Path(__file__).parent / "lights.png").read_bytes()
    width, height = png_size(sheet)
    w, h = width // STICK_FRAMES, height // (2 * LEVELS)
    busiest = max(weeks) or 1
    people = []
    for i, week in enumerate(weeks):
        column, row = divmod(i, 3)
        level = 1 + min(3, int(4 * math.sqrt(week / busiest))) if week else 0
        angle = math.pi * (1 - (i + 0.5) / len(weeks))
        x, y = 176 + (132 + row * 17) * math.cos(angle), 92 + (26 + row * 9) * math.sin(angle)
        look = (LEVELS if y > 108 else 0) + level  # smaller when far away
        people.append((y, f'<svg x="{round(x) - w // 2}" y="{round(y) - h + 2}" width="{w}" height="{h}" viewBox="0 {look * h} {w} {h}">'
                          f'<use href="#lights" class="light" style="animation-delay:-{1.8 - column * 0.05:.2f}s"/></svg>'))
    uri = "data:image/png;base64," + base64.b64encode(sheet).decode()
    body = f'<defs><image id="lights" class="px" width="{width}" height="{height}" href="{uri}"/></defs>'
    return body + "".join(p for _, p in sorted(people, key=lambda p: p[0])), sprite_css("light", w, STICK_FRAMES, 1.8)


def draw(weeks, t):
    r = random.Random(39)
    sing = (Path(__file__).parent / "miku-sing.png").read_bytes()
    body = sprite(background(t), BEAM_FRAMES, 0, 0, "beams")
    for i in range(17):  # equalizer on the screen
        h = r.randint(5, 13) * 4
        body += (f'<rect class="eq" x="{109 + i * 8}" y="{84 - h}" width="6" height="{h}" fill="{t["bar2" if i % 4 == 2 else "bar"]}"'
                 f' style="animation-delay:-{r.uniform(0, 2):.2f}s"/>')
    body += sprite(sing, SING_FRAMES, 119, 14, "sing")
    for i, (x, y) in enumerate([(111, 26), (235, 22), (236, 46), (110, 48)]):
        body += f'<path class="note" style="animation-delay:-{i * 0.8}s" fill="{"#e8489f" if i % 2 else "#31beba"}" d="{text_path("♪", x, y)}"/>'
    body += f'<path fill="{t["text"]}" d="{text_path(f"{sum(weeks):,} contributions", 8, 9)}{text_path("in the last year", 8, 20)}"/>'
    lights, light_css = crowd(weeks)
    body += lights
    css = light_css + sprite_css("sing", png_size(sing)[0] // SING_FRAMES, SING_FRAMES, 2.4) + (
        ".beams{animation:beams 4.8s step-end infinite}@keyframes beams{0%{transform:none}16%,84%{transform:translateX(-352px)}"
        "33%,67%{transform:translateX(-704px)}50%{transform:translateX(-1056px)}}"
        ".eq{transform-box:fill-box;transform-origin:50% 100%;animation:eq .8s steps(4) infinite alternate}@keyframes eq{from{transform:scaleY(.2)}}"
        ".note{animation:note 3.2s steps(8) infinite}@keyframes note{0%{opacity:0;transform:translateY(6px)}40%{opacity:1}100%{opacity:0;transform:translateY(-10px)}}")
    return svg(W, H, f"Pixel Hatsune Miku singing to a crowd: {sum(weeks):,} GitHub contributions in the last year, one light stick per week", css, body)


def main():
    user, out = sys.argv[1], Path(sys.argv[2])
    weeks = json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv) > 3 else fetch_weeks(user)
    weeks = weeks[-53:]
    if not weeks:
        sys.exit("No weeks found")
    pictures = {name: draw(weeks, theme) for name, theme in THEMES.items()}
    for picture in pictures.values():
        ET.fromstring(picture)  # never publish broken XML
    out.mkdir(parents=True, exist_ok=True)
    for name, picture in pictures.items():
        (out / f"miku-live-{name}.svg").write_text(picture, encoding="utf-8")
    print(f"{len(weeks)} weeks, {sum(weeks)} contributions")


if __name__ == "__main__":
    main()
