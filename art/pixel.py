"""Small pixel-art helpers: a font, a PNG writer and sprite animation for SVG."""
import base64
import struct
import zlib

FONT = {k: v.split("/") for k, v in {
    "M": "10001/11011/10101/10101/10001/10001/10001", "T": "11111/00100/00100/00100/00100/00100/00100",
    "a": "0000/0000/0110/0001/0111/1001/0111", "b": "1000/1000/1110/1001/1001/1001/1110",
    "c": "000/000/011/100/100/100/011", "d": "0001/0001/0111/1001/1001/1001/0111",
    "e": "0000/0000/0110/1001/1111/1000/0111", "f": "011/100/110/100/100/100/100",
    "h": "1000/1000/1110/1001/1001/1001/1001", "i": "1/0/1/1/1/1/1",
    "k": "1000/1000/1001/1010/1100/1010/1001", "l": "1/1/1/1/1/1/1",
    "m": "00000/00000/11010/10101/10101/10101/10101", "n": "0000/0000/1110/1001/1001/1001/1001",
    "o": "0000/0000/0110/1001/1001/1001/0110", "p": "0000/0000/1110/1001/1001/1001/1110/1000/1000",
    "r": "000/000/101/110/100/100/100", "s": "0000/0000/0111/1000/0110/0001/1110",
    "t": "010/010/111/010/010/010/011", "u": "0000/0000/1001/1001/1001/1001/0111",
    "v": "00000/00000/10001/10001/01010/01010/00100", "w": "00000/00000/10001/10001/10101/10101/01010",
    "y": "0000/0000/1001/1001/1001/0111/0001/0001/0110", "-": "000/000/000/111", " ": "00",
    "&": "01100/10010/10100/01000/10101/10010/01101", ",": "00/00/00/00/00/01/01/10",
    "0": "0110/1001/1001/1001/1001/1001/0110", "1": "010/110/010/010/010/010/111",
    "2": "0110/1001/0001/0010/0100/1000/1111", "3": "1110/0001/0001/0110/0001/0001/1110",
    "4": "1001/1001/1001/1111/0001/0001/0001", "5": "1111/1000/1110/0001/0001/1001/0110",
    "6": "0110/1000/1000/1110/1001/1001/0110", "7": "1111/0001/0010/0010/0100/0100/0100",
    "8": "0110/1001/1001/0110/1001/1001/0110", "9": "0110/1001/1001/0111/0001/0001/0110",
    "♪": "00100/00110/00101/00100/11100/11100",
}.items()}


def text_width(text, scale=1):
    return (sum(len(FONT[c][0]) + 1 for c in text) - 1) * scale


def text_path(text, x, y, scale=1, rows=range(9)):
    """SVG path data for text; `rows` can pick only some pixel rows."""
    d = ""
    for char in text:
        for j, row in enumerate(FONT[char]):
            i = 0
            while i < len(row):
                n = 0
                while i + n < len(row) and row[i + n] == "1":
                    n += 1
                if n and j in rows:
                    d += f"M{x + i * scale} {y + j * scale}h{n * scale}v{scale}h-{n * scale}z"
                i += n or 1
        x += (len(FONT[char][0]) + 1) * scale
    return d


def png(width, height, pixels):
    """Indexed PNG from a flat list of (r, g, b, a) tuples, at most 256 colours."""
    palette = sorted(set(pixels), key=lambda c: c[3])
    if len(palette) > 256:
        raise ValueError(f"{len(palette)} colours is too many")
    index = {c: i for i, c in enumerate(palette)}
    raw = b"".join(b"\0" + bytes(index[c] for c in pixels[y * width:(y + 1) * width]) for y in range(height))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 3, 0, 0, 0))
            + chunk(b"PLTE", b"".join(bytes(c[:3]) for c in palette)) + chunk(b"tRNS", bytes(c[3] for c in palette))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def png_size(data):
    return struct.unpack(">II", data[16:24])


def sprite(data, columns, x, y, cls, rows=1):
    """One window onto a grid of frames. Animate it with sprite_css()."""
    width, height = png_size(data)
    width, height = width // columns, height // rows
    uri = "data:image/png;base64," + base64.b64encode(data).decode()
    return (f'<svg x="{x}" y="{y}" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
            f'<g class="{cls}-rows"><image class="px {cls}" width="{width * columns}" height="{height * rows}" href="{uri}"/></g></svg>')


def sprite_css(cls, width, columns, seconds, height=0, rows=1):
    css = (f".{cls}{{animation:{cls} {seconds / rows:g}s steps({columns}) infinite}}"
           f"@keyframes {cls}{{to{{transform:translateX(-{width * columns}px)}}}}")
    if rows > 1:
        css += (f".{cls}-rows{{animation:{cls}-rows {seconds:g}s steps({rows}) infinite}}"
                f"@keyframes {cls}-rows{{to{{transform:translateY(-{height * rows}px)}}}}")
    return css


def svg(width, height, label, css, body, radius=5):
    clip = f'<clipPath id="r"><rect width="{width}" height="{height}" rx="{radius}"/></clipPath>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width * 2.5:g}" height="{height * 2.5:g}" role="img" aria-label="{label}">'
            f"<defs>{clip}</defs><style>.px{{image-rendering:pixelated}}{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
            f'<g clip-path="url(#r)" shape-rendering="crispEdges">{body}</g></svg>\n')


BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]


def dither(x, y, amount):
    """True for `amount` (0 to 1) of the pixels, in a regular pattern."""
    return amount * 16 > BAYER[(y % 4) * 4 + x % 4] + 0.5


def rgb(code):
    return tuple(int(code[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def banded(x, y, t, colours):
    """Dithered gradient through a list of colours; t goes from 0 to 1."""
    t = min(max(t, 0), 0.999) * (len(colours) - 1)
    return colours[int(t) + dither(x, y, t % 1)]
