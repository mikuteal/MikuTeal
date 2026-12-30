"""Turn the contribution snake into chibi Miku and a musical trail.

Usage: python3 miku.py FILE.svg [FILE.svg ...]   (edits files in place)

Only the four snake shapes are swapped; their animation is kept. If the SVG
does not look as expected, it is left alone, so the plain snake is published.
"""
import re
import sys
import xml.etree.ElementTree as ET

# Every shape is drawn around 0,0 and then moved to the middle of its cell.
MIKU = """
<g class="tail-l"><path d="M-7-6C-14-8-17 0-15 7-14.500 11-13 13-11 15-11 10-9 6-8 1Z" fill="#39C5BB" stroke="#168F87" stroke-width=".7"/></g>
<g class="tail-r"><path d="M7-6C14-8 17 0 15 7 14.500 11 13 13 11 15 11 10 9 6 8 1Z" fill="#39C5BB" stroke="#168F87" stroke-width=".7"/></g>
<circle cy="-1" r="9.500" fill="#39C5BB" stroke="#168F87" stroke-width=".7"/>
<ellipse cy="2" rx="7.600" ry="6.600" fill="#FFE9DC"/>
<path d="M-8.600 2C-9.500-7-4-9.500 0-9.500S9.500-7 8.600 2C7.500 0 6.500-1.500 6-3.500 5-2 4-1.300 2.500-1 2.600-2 2.400-3 2-4 .5-2-2-1-4.500-.8-4-1.800-3.900-2.600-4-3.500-5.500-2-7.500 0-8.600 2Z" fill="#4FD8CE"/>
<rect x="-10" y="-8" width="3.400" height="4.600" rx="1" fill="#E8489F"/>
<rect x="6.600" y="-8" width="3.400" height="4.600" rx="1" fill="#E8489F"/>
<ellipse cx="-3.300" cy="2.600" rx="1.400" ry="2" fill="#0E5F5A"/>
<ellipse cx="3.300" cy="2.600" rx="1.400" ry="2" fill="#0E5F5A"/>
<circle cx="-2.900" cy="1.900" r=".6" fill="#FFF"/>
<circle cx="3.700" cy="1.900" r=".6" fill="#FFF"/>
<ellipse cx="-5.400" cy="5" rx="1.300" ry=".8" fill="#FF9EBF"/>
<ellipse cx="5.400" cy="5" rx="1.300" ry=".8" fill="#FF9EBF"/>
<path d="M-1.300 5.200Q0 6.900 1.300 5.200Z" fill="#D6457F" stroke="#D6457F" stroke-width=".5" stroke-linejoin="round"/>
"""
NOTE = """
<ellipse cx="-2" cy="4" rx="3" ry="2.300" transform="rotate(-18 -2 4)" fill="#E8489F"/>
<path d="M.6 3.500V-6C2-3.500 5-3.500 4.500 0" fill="none" stroke="#E8489F" stroke-width="1.600" stroke-linecap="round" stroke-linejoin="round"/>
"""
LEEK = """
<g transform="rotate(35)">
<path d="M-1.500-1C-2-4-4-6-5-7-1.500-6.500-.5-5 0-8 .5-5 1.500-6.500 5-7 4-6 2-4 1.500-1Z" fill="#27B47C"/>
<rect x="-1.700" y="-1.500" width="3.400" height="9" rx="1.500" fill="#F4FFF8" stroke="#27B47C" stroke-width=".7"/>
</g>
"""
STAR = """
<path d="M0-5.500 1.500-1.800 5.400-1.700 2.300.7 3.400 4.600 0 2.300-3.400 4.600-2.300.7-5.400-1.700-1.500-1.800Z" fill="#FFC94D" stroke="#E8A21A" stroke-width=".5" stroke-linejoin="round"/>
"""
PARTS = [MIKU, NOTE, LEEK, STAR]

STYLE = """<style>
.tail-l{transform-origin:-7px -6px;animation:sway .5s ease-in-out infinite alternate}
.tail-r{transform-origin:7px -6px;animation:sway .5s ease-in-out infinite alternate-reverse}
@keyframes sway{from{transform:rotate(-7deg)}to{transform:rotate(7deg)}}
@media (prefers-reduced-motion:reduce){.tail-l,.tail-r{animation:none}}
</style>"""

SEGMENT = re.compile(r'<rect class="s s(\d+)"[^>]*/>')


def transform(svg):
    found = [int(n) for n in SEGMENT.findall(svg)]
    if sorted(found) != list(range(len(PARTS))):
        raise ValueError(f"expected snake parts 0-{len(PARTS) - 1}, found {found}")
    # Draw the head last so Miku stays in front of her trail.
    drawn = "".join(
        f'<g class="s s{i}"><g transform="translate(8 8)">{PARTS[i].strip()}</g></g>'
        for i in reversed(range(len(PARTS)))
    )
    svg = SEGMENT.sub("", svg)
    end = svg.rindex("</svg>")
    svg = svg[:end] + STYLE + drawn + svg[end:]
    ET.fromstring(svg)  # never publish broken XML
    return svg


for path in sys.argv[1:]:
    try:
        with open(path, encoding="utf-8") as f:
            result = transform(f.read())
        with open(path, "w", encoding="utf-8") as f:
            f.write(result)
        print(f"{path}: Miku is on stage")
    except (OSError, ValueError, ET.ParseError) as error:
        print(f"::warning::{path}: kept the plain snake ({error})")
