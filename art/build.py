"""Rebuild the drawings that do not change daily: sprites, dance and banners.

Run `python3 art/build.py` after editing miku3d.c or this file. Needs a C compiler (cc).
"""
import random
import subprocess
import tempfile
from pathlib import Path

from pixel import banded, png, rgb, sprite, sprite_css, svg, text_path, text_width

ART = Path(__file__).parent
ASSETS = ART.parent / "assets"

# Chubby letters for the banner. "#" is the letter, "o" is the pink heart on the i.
STEM = ["###"] * 9
CHUBBY = [
    [".##.....##.", "####...####", "#####.#####", "###########", "###########", "###.###.###", "###..#..###", "###.....###", "###.....###", "###.....###", ".#.......#."],
    ["oo.oo", "ooooo", ".ooo.", "..o..", ".....", "..#..", ".###.", ".###.", ".###.", ".###.", "..#.."],
    [".#......", "###.....", "###.....", "###..##.", "###.####", "#######.", "######..", "######..", "#######.", "###.####", ".#...##."],
    ["", "", "", "", ".#....#.", "###..###", "###..###", "###..###", "###..###", "########", ".######."],
    [".#########.", "###########", "###########", "....###....", "....###....", "....###....", "....###....", "....###....", "....###....", "....###....", ".....#....."],
    ["", "", "", "", ".######.", "########", "###..###", "########", "###.....", "#######.", ".######."],
    ["", "", "", "", ".######.", "########", ".....###", ".#######", "###..###", "########", ".####.##"],
    [".#.", *STEM, ".#."],
]


def render(program, name, rows=1):
    """Run the 3D renderer and lay its frames out in a grid."""
    run = subprocess.run([program, name], capture_output=True, check=True)
    width, height, frames = map(int, run.stderr.split())
    flat = [tuple(run.stdout[i:i + 4]) for i in range(0, len(run.stdout), 4)]
    columns = frames // rows
    grid = [p for r in range(rows) for y in range(height) for f in range(r * columns, (r + 1) * columns)
            for p in flat[(f * height + y) * width:(f * height + y + 1) * width]]
    return png(width * columns, height * rows, grid), width, height, columns


def lights(program):
    """All light sticks in one sheet: a row per look (2 sizes x 5 levels), a column per frame."""
    pixels = []
    for size in range(2):
        for level in range(5):
            run = subprocess.run([program, "stick", str(size), str(level)], capture_output=True, check=True)
            width, height, frames = map(int, run.stderr.split())
            flat = [tuple(run.stdout[i:i + 4]) for i in range(0, len(run.stdout), 4)]
            pixels += [p for y in range(height) for f in range(frames) for p in flat[(f * height + y) * width:(f * height + y + 1) * width]]
    return png(width * frames, height * 10, pixels)


def dance(grid, width, height, columns, rows):
    floor = "".join(f'<rect x="{70 - w}" y="{y}" width="{w * 2}" height="1"/>' for y, w in ((98, 15), (99, 22), (100, 25), (101, 25), (102, 22), (103, 15)))
    body = f'<g fill="#31beba" opacity=".35">{floor}</g>' + sprite(grid, columns, 0, 0, "dance", rows)
    return svg(width, height, "Pixel Hatsune Miku dancing and spinning", sprite_css("dance", width, columns, 5.4, height, rows), body)


def banner(leek, width, height, frames, dark):
    W, H, r = 352, 76, random.Random(39)
    sky = [rgb(c) for c in (("#0b2a2e", "#0c1c24", "#0d1117", "#1a1220", "#2a1226") if dark else ("#c9f3ef", "#e6fbf9", "#ffffff", "#fdf0f7", "#fbdcec"))]
    back = png(W, H, [banded(x, y, (x / W + y / H) / 2, sky) for y in range(H) for x in range(W)])
    body = sprite(back, 1, 0, 0, "back")
    for x, y in [(18, 14), (44, 30), (70, 9), (98, 20), (140, 7), (196, 5), (250, 10), (276, 24), (300, 8), (322, 28), (338, 12), (8, 40)]:
        c = r.choice(["#31beba", "#31beba", "#e8489f"])
        shape = f"M{x} {y - 2}h1v2h2v1h-2v2h-1v-2h-2v-1h2z" if r.random() < 0.6 else f"M{x} {y}h1v1h-1z"
        body += f'<path class="star" style="animation-delay:-{r.uniform(0, 3):.1f}s" fill="{c}" d="{shape}"/>'
    for i in range(44):  # equalizer
        h = r.randint(1, 5) * 2 if 12 < i < 32 else r.randint(3, 11) * 2
        body += (f'<rect class="eq" x="{i * 8 + 1}" y="{H - h}" width="6" height="{h}" fill="{"#e8489f" if i % 8 == 5 else "#31beba"}" opacity="{0.7 if dark else 0.55}"'
                 f' style="animation-duration:{r.uniform(0.9, 1.8):.2f}s;animation-delay:-{r.uniform(0, 2):.2f}s"/>')
    outline = "#0b2a33" if dark else "#ffffff"
    scale, x = 2, (W - 2 * (sum(len(max(g, key=len)) for g in CHUBBY) + 2 * 7)) // 2
    for n, glyph in enumerate(CHUBBY):  # every letter hops on its own
        def cells(mark, dx=0, rows=range(11)):
            return "".join(f"M{x + dx + i * scale} {17 + dx + j * scale}h{scale}v{scale}h-{scale}z"
                           for j, row in enumerate(glyph) for i, c in enumerate(row) if c in mark and j in rows)
        body += (f'<g class="hop" style="animation-delay:{n * 0.12 - 2.4:.2f}s">'
                 f'<path fill="{outline}" stroke="{outline}" stroke-width="4" stroke-linejoin="round" d="{cells("#o")}{cells("#o", 2)}"/>'
                 f'<path fill="#10606c" d="{cells("#o", 2)}{cells("#o", 1)}"/><path fill="#31beba" d="{cells("#")}"/>'
                 f'<path fill="#e8489f" d="{cells("o")}"/><path fill="#8ff0e4" d="{cells("#", 0, range(0, 2) if n in (0, 2, 4, 7) else range(4, 7) if n == 1 else range(4, 5))}"/></g>')
        x += (len(max(glyph, key=len)) + 2) * scale
    tag = "♪ full-stack web & mobile developer ♪"
    body += f'<path fill="{"#d8f6f3" if dark else "#24545a"}" d="{text_path(tag, (W - text_width(tag)) // 2, 49)}"/>'
    body += sprite(leek, frames, 17, 3, "leek") + sprite(leek, frames, W - 17 - width, 3, "leek")
    css = sprite_css("leek", width, frames, 1.6) + (
        ".hop{animation:hop 2.4s step-end infinite}@keyframes hop{0%,20%{transform:none}4%,16%{transform:translateY(-2px)}8%,12%{transform:translateY(-3px)}}"
        ".star{animation:star 3s steps(3) infinite alternate}@keyframes star{from{opacity:.15}}"
        ".eq{transform-box:fill-box;transform-origin:50% 100%;animation:eq 1.4s steps(5) infinite alternate}@keyframes eq{from{transform:scaleY(.2)}}")
    return svg(W, H, "MikuTeal, full-stack web and mobile developer", css, body)


with tempfile.TemporaryDirectory() as tmp:
    program = f"{tmp}/miku3d"
    subprocess.run(["cc", "-O2", "-o", program, str(ART / "miku3d.c"), "-lm"], check=True)
    (ART / "miku-sing.png").write_bytes(render(program, "sing")[0])
    (ART / "lights.png").write_bytes(lights(program))
    (ASSETS / "miku-dance.svg").write_text(dance(*render(program, "dance", 6), 6), encoding="utf-8")
    leek = render(program, "leek")
    for name in ("light", "dark"):
        (ASSETS / f"banner-{name}.svg").write_text(banner(*leek, name == "dark"), encoding="utf-8")
