#!/usr/bin/env python3
"""news-image-20261203 -- sum up Thursday 3 December 2026 in one image.

A pure-stdlib Python 3.13 program. It draws a 1024x1024 newspaper-style
front page (masthead with the date, six illustrated story panels) straight
into a pixel buffer and writes it out as a PNG. No network, no files read,
no fonts loaded: the text is rendered with a small 5x7 bitmap font defined
below, and the PNG is encoded by hand (zlib + struct).

Deterministic: same input, same bytes, every run. Run twice, compare sha256.

Usage:
    python3 main.py            # writes /output/entry.png
    python3 main.py out.png    # writes out.png (handy for local testing)
"""

import struct
import sys
import zlib

# ---------------------------------------------------------------------------
# 5x7 bitmap font, drawn by hand. Each glyph is 7 rows of 5 cells; '#' is ink.
# Only capitals, digits and common punctuation are needed: every string the
# program prints is upper-cased first, so no lowercase glyphs exist.
# ---------------------------------------------------------------------------
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "&": (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "*": (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    "<": ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    ">": (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
}
# Characters that look like a hyphen when drawn: map them to the hyphen glyph.
for _alias in ("–", "—", "‐", "’", "‘", "“", "”", "…"):
    FONT.setdefault(_alias, FONT["-"] if _alias in ("–", "—", "‐") else
                   FONT["'"] if _alias in ("’", "‘") else
                   FONT['"'] if _alias in ("“", "”") else FONT["."])
del _alias



# ---------------------------------------------------------------------------
# Canvas: a flat RGB bytearray with simple filled-shape drawing.
# ---------------------------------------------------------------------------
class Canvas:
    def __init__(self, width, height, rgb):
        self.w = width
        self.h = height
        self.px = bytearray(rgb * (width * height))

    def fill_rect(self, x, y, w, h, rgb):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(rgb) * (x1 - x0)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            self.px[base:base + len(row)] = row

    def fill_circle(self, cx, cy, r, rgb):
        # Filled disc, scanline by scanline.
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, rgb)

    def line(self, x0, y0, x1, y1, rgb, thick=1):
        # Bresenham line, drawn thick by stamping small squares.
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        half = thick // 2
        while True:
            self.fill_rect(x0 - half, y0 - half, thick, thick, rgb)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def poly(self, points, rgb):
        # Filled polygon, scanline fill. Points are (x, y) pairs.
        ys = [p[1] for p in points]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[i]), y, int(xs[i + 1]) - int(xs[i]) + 1, 1, rgb)


# ---------------------------------------------------------------------------
# Text: glyph blitting, measuring and word wrap. All strings are upper-cased
# by the caller; unknown characters fall back to a blank glyph.
# ---------------------------------------------------------------------------
def glyph(ch):
    return FONT.get(ch, FONT[" "])


def text_width(text, scale):
    """Width in pixels of `text` drawn at `scale` (1px gap between glyphs)."""
    if not text:
        return 0
    return len(text) * 6 * scale - scale


def draw_text(c, x, y, text, scale, rgb, align="left"):
    """Draw `text` with its top-left at (x, y); align left/center/right."""
    text = text.upper()
    w = text_width(text, scale)
    if align == "center":
        x -= w // 2
    elif align == "right":
        x -= w
    cx = x
    for ch in text:
        g = glyph(ch)
        for row in range(7):
            bits = g[row]
            for col in range(5):
                if bits[col] == "#":
                    c.fill_rect(cx + col * scale, y + row * scale,
                                scale, scale, rgb)
        cx += 6 * scale
    return x + w


def wrap_text(text, scale, max_width):
    """Greedy word wrap; returns a list of lines that fit `max_width`."""
    words = text.upper().split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------------------
# PNG: hand-rolled encoder. One IDAT with filter-0 scanlines, fixed zlib
# level so the output is byte-identical on every run.
# ---------------------------------------------------------------------------
def png_bytes(c):
    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = c.w * 3
    for y in range(c.h):
        raw.append(0)  # filter: none
        raw += c.px[y * stride:(y + 1) * stride]
    idat = zlib.compress(bytes(raw), 6)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# Colours
# ---------------------------------------------------------------------------
PAPER = (246, 241, 231)   # warm newspaper cream
INK = (17, 17, 17)        # near-black
RED = (160, 30, 30)       # masthead accent
GREY = (51, 51, 51)       # body-copy grey
WHITE = (255, 255, 255)


def tint(rgb):
    """A pale tint of an accent colour for illustration backgrounds."""
    return tuple((v + PAPER[0] * 3) // 4 for v in rgb)


def shade(rgb):
    """A darker shade of an accent colour (for details)."""
    return tuple(v * 3 // 5 for v in rgb)


# ---------------------------------------------------------------------------
# Flat vector icons. Each draws inside a zone (x, y, w, h) in `accent`.
# ---------------------------------------------------------------------------
def icon_train(c, x, y, w, h, accent):
    cx = x + w // 2
    base = y + h - 14
    c.fill_rect(x + 20, base + 4, w - 40, 3, INK)          # track
    c.fill_rect(cx - 92, base - 34, 184, 34, accent)       # body
    c.fill_rect(cx - 92, base - 42, 184, 8, shade(accent)) # roof
    for wx in (cx - 78, cx - 30, cx + 18):
        c.fill_rect(wx, base - 28, 34, 18, WHITE)          # windows
    c.fill_circle(cx + 96, base - 17, 6, (255, 210, 63))    # headlamp
    for wx in (cx - 66, cx, cx + 66):
        c.fill_circle(wx, base + 2, 9, INK)                # wheels
        c.fill_circle(wx, base + 2, 3, WHITE)
    c.fill_rect(cx + 60, base - 56, 3, 14, INK)            # flag pole
    c.poly([(cx + 63, base - 56), (cx + 84, base - 51), (cx + 63, base - 46)],
           RED)                                             # flag


def icon_missile(c, x, y, w, h, accent):
    cx = x + w // 2
    base = y + h - 12
    for bx, bw, bh in ((x + 30, 34, 26), (x + 74, 26, 40), (x + 330, 30, 32),
                       (x + 368, 26, 22)):
        c.fill_rect(bx, base - bh, bw, bh, (120, 120, 120))  # skyline
    c.fill_rect(cx - 11, y + 20, 22, 44, accent)            # rocket body
    c.poly([(cx - 11, y + 20), (cx + 11, y + 20), (cx, y + 2)], accent)
    c.poly([(cx - 11, y + 58), (cx - 24, y + 74), (cx - 11, y + 68)], accent)
    c.poly([(cx + 11, y + 58), (cx + 24, y + 74), (cx + 11, y + 68)], accent)
    c.poly([(cx - 7, y + 64), (cx + 7, y + 64), (cx, y + 80)],
           (255, 180, 40))                                   # flame
    c.fill_rect(cx - 5, y + 32, 10, 18, WHITE)               # window
    # burst star where the debris falls
    sx, sy = x + w - 70, y + 16
    c.poly([(sx, sy - 12), (sx + 4, sy - 4), (sx + 12, sy), (sx + 4, sy + 4),
            (sx, sy + 12), (sx - 4, sy + 4), (sx - 12, sy), (sx - 4, sy - 4)],
           RED)


def icon_chip(c, x, y, w, h, accent):
    cx = x + w // 2
    cy = y + h // 2
    for i in range(4):
        off = -27 + i * 18
        c.fill_rect(cx + off, cy - 42, 8, 12, accent)        # top pins
        c.fill_rect(cx + off, cy + 30, 8, 12, accent)        # bottom pins
        c.fill_rect(cx - 42, cy + off, 12, 8, accent)        # left pins
        c.fill_rect(cx + 30, cy + off, 12, 8, accent)        # right pins
    c.fill_rect(cx - 30, cy - 30, 60, 60, accent)            # die
    c.fill_rect(cx - 18, cy - 18, 36, 36, WHITE)             # core
    draw_text(c, cx, cy - 10, "AI", 3, accent, align="center")


def icon_chart(c, x, y, w, h, accent):
    x0 = x + 60
    y0 = y + h - 16
    c.line(x0, y + 10, x0, y0, INK, 3)                       # y axis
    c.line(x0, y0, x + w - 50, y0, INK, 3)                   # x axis
    pts = [(x0 + 10, y + 22), (x0 + 70, y + 34), (x0 + 130, y + 30),
           (x0 + 190, y + 52), (x0 + 250, y + 64)]
    for i in range(len(pts) - 1):
        c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
               accent, 5)
    ex, ey = pts[-1]
    c.poly([(ex - 2, ey - 14), (ex + 12, ey - 2), (ex - 14, ey + 2)], RED)
    draw_text(c, x + w - 44, y + 8, "161", 3, RED, align="center")
    draw_text(c, x0 + 10, y + 6, "160.6", 2, GREY, align="left")


def icon_car(c, x, y, w, h, accent):
    cx = x + w // 2
    base = y + h - 16
    c.fill_rect(x + 30, base + 6, w - 60, 3, INK)             # ground
    c.poly([(cx - 96, base), (cx - 82, base - 24), (cx - 44, base - 30),
            (cx + 44, base - 30), (cx + 82, base - 24), (cx + 96, base)],
           accent)                                            # body
    c.poly([(cx - 52, base - 28), (cx - 38, base - 46), (cx + 38, base - 46),
            (cx + 52, base - 28)], WHITE)                     # cabin glass
    c.line(cx, base - 46, cx, base - 28, accent, 3)           # pillar
    for wx in (cx - 56, cx + 56):
        c.fill_circle(wx, base, 12, INK)                      # wheels
        c.fill_circle(wx, base, 5, WHITE)


def icon_chess(c, x, y, w, h, accent):
    cx = x + w // 2
    top = y + 2
    sq = 20
    for r in range(4):
        for col in range(4):
            if (r + col) % 2 == 0:
                c.fill_rect(cx - 40 + col * sq, top + r * sq, sq, sq, accent)
    c.fill_rect(cx - 42, top - 2, 84, 2, INK)
    c.fill_rect(cx - 42, top + 80, 84, 2, INK)
    c.fill_rect(cx - 42, top - 2, 2, 84, INK)
    c.fill_rect(cx + 40, top - 2, 2, 84, INK)
    # king standing on the board
    c.poly([(cx - 13, top + 78), (cx - 8, top + 40), (cx + 8, top + 40),
            (cx + 13, top + 78)], INK)
    c.fill_circle(cx, top + 32, 11, INK)
    c.fill_rect(cx - 1, top + 12, 3, 12, INK)
    c.fill_rect(cx - 6, top + 15, 13, 3, INK)


ICONS = {
    "train": icon_train,
    "missile": icon_missile,
    "chip": icon_chip,
    "chart": icon_chart,
    "car": icon_car,
    "chess": icon_chess,
}


# ---------------------------------------------------------------------------
# The six stories. Every one happened, or was first reported, on Thursday
# 3 December 2026 (see SOURCES.md for the proof of each).
# ---------------------------------------------------------------------------
STORIES = [
    dict(kicker="CHINA - DIPLOMACY", accent=(160, 30, 30), icon="train",
         headline=["KIM ENDS CHINA", "STATE VISIT"],
         label="KCNA: FIRST STATE VISIT IN 44 YEARS OVER AS KIM HEADS HOME BY TRAIN"),
    dict(kicker="SAUDI ARABIA - CONFLICT", accent=(180, 83, 9), icon="missile",
         headline=["MISSILE DEBRIS", "HITS RIYADH TOWER"],
         label="FOUR HURT AS DEBRIS FROM AN INTERCEPTED HOUTHI MISSILE FALLS ON AN OFFICE BLOCK"),
    dict(kicker="USA - TECH", accent=(46, 125, 50), icon="chip",
         headline=["HUANG FACES", "THE SENATE"],
         label="NVIDIA CHIEF IS SOLE WITNESS TODAY ON AI CHIPS REACHING CHINA"),
    dict(kicker="JAPAN - MARKETS", accent=(31, 58, 147), icon="chart",
         headline=["YEN AT 160.6 AS", "TOKYO CALLS US"],
         label="JAPAN FINANCE CHIEF MEETS US TREASURY TODAY OVER THE WEAK YEN"),
    dict(kicker="USA - BUSINESS", accent=(51, 65, 85), icon="car",
         headline=["TESLA VOTES", "TODAY IN AUSTIN"],
         label="SHAREHOLDERS DECIDE ON MUSK BOARD SEAT; SPACEX DEAL NOT ON BALLOT"),
    dict(kicker="SWITZERLAND - SPORT", accent=(15, 118, 110), icon="chess",
         headline=["GUKESH MUST WIN", "GAME 8 TODAY"],
         label="WORLD CHAMPION HAS WHITE TODAY, TRAILS SINDAROV 4.5-2.5 AFTER GAME 7 DRAW"),
]


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
W, H = 1024, 1024
MARGIN = 24
PANEL_W, PANEL_H = 480, 268
GRID_X, GRID_Y = MARGIN, 152
GAP = 10


def draw_panel(c, px, py, story):
    accent = story["accent"]
    # frame
    c.fill_rect(px, py, PANEL_W, PANEL_H, WHITE)
    c.fill_rect(px, py, PANEL_W, 2, INK)
    c.fill_rect(px, py + PANEL_H - 2, PANEL_W, 2, INK)
    c.fill_rect(px, py, 2, PANEL_H, INK)
    c.fill_rect(px + PANEL_W - 2, py, 2, PANEL_H, INK)
    # kicker band
    c.fill_rect(px + 2, py + 2, PANEL_W - 4, 28, accent)
    draw_text(c, px + 16, py + 10, story["kicker"], 2, WHITE)
    # illustration zone
    iz_y = py + 30
    c.fill_rect(px + 2, iz_y, PANEL_W - 4, 86, tint(accent))
    ICONS[story["icon"]](c, px + 16, iz_y, PANEL_W - 32, 86, accent)
    # headline, centred, up to two lines
    hx = px + PANEL_W // 2
    hy = iz_y + 86 + 10
    for i, line in enumerate(story["headline"]):
        draw_text(c, hx, hy + i * 30, line, 4, INK, align="center")
    # label, centred, wrapped to the panel width
    ly = hy + len(story["headline"]) * 30 + 6
    for i, line in enumerate(wrap_text(story["label"], 2, PANEL_W - 32)):
        draw_text(c, hx, ly + i * 15, line, 2, GREY, align="center")


def draw_image():
    c = Canvas(W, H, PAPER)
    # ---- masthead ----
    draw_text(c, W // 2, 18, "THE WORLD IN ONE PAGE", 2, RED, align="center")
    draw_text(c, W // 2, 42, "THURSDAY 3 DECEMBER 2026", 6, INK,
              align="center")
    c.fill_rect(MARGIN, 96, W - 2 * MARGIN, 3, INK)
    c.fill_rect(MARGIN, 101, W - 2 * MARGIN, 1, INK)
    draw_text(c, W // 2, 112,
              "EVERY STORY BELOW HAPPENED OR WAS FIRST REPORTED TODAY",
              2, GREY, align="center")
    # ---- six panels, 2 x 3 ----
    for i, story in enumerate(STORIES):
        px = GRID_X + (i % 2) * (PANEL_W + GAP)
        py = GRID_Y + (i // 2) * (PANEL_H + GAP)
        draw_panel(c, px, py, story)
    # ---- footer ----
    draw_text(c, W // 2, 986,
              "ALL ITEMS HAPPENED OR WERE FIRST REPORTED THU 3 DEC 2026 (ANY TIME ZONE)",
              2, GREY, align="center")
    draw_text(c, W // 2, 1004,
              "SOURCES: REUTERS - AP - KCNA - CHESS.COM - TESLA SEC FILING",
              2, GREY, align="center")
    return c


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    data = png_bytes(draw_image())
    with open(out, "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
