#!/usr/bin/env python3
"""news-image-20261203: one image summing up Thursday 3 December 2026.

A dense one-page illustrated newspaper front page, drawn entirely by this
program: stdlib only, no fonts, no images, no network at runtime.
Writes a deterministic 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png
(or /output/entry.png).

Every story in the image happened, or was first reported, on Thursday
3 December 2026. Sources and the checked-and-excluded near-misses are
recorded in SOURCES.md next to this file.
"""

import os
import struct
import zlib

W, H = 1024, 1024

CREAM = (253, 246, 227)   # paper
PAPER2 = (247, 238, 214)  # slightly darker paper for panels
INK = (26, 26, 26)        # black ink
RED = (192, 57, 43)       # accent red
DARKRED = (140, 35, 25)
OCEAN = (208, 226, 235)   # pale blue sea on the map
LAND = (158, 172, 132)    # muted green land on the map
WHITE = (255, 255, 255)
GREY = (120, 112, 96)

# ---------------------------------------------------------------- font
# 5x7 bitmap font, uppercase + digits + punctuation. Each glyph is 7 rows
# of 5 characters, '#' = ink.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '°': ("01100", "10010", "10010", "01100", "00000", "00000", "00000"),
    '•': ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
}

# ---------------------------------------------------------------- icons
# Small 10x10 pixel icons drawn in the kicker bar of each card.
ICONS = {
    'missile': ("....##....",
                "...####...",
                "...####...",
                "....##....",
                "....##....",
                "...####...",
                "..######..",
                ".########.",
                "....##....",
                "...#..#..."),
    'train': (".########.",
              ".#......#.",
              ".#.####.#.",
              ".#.#..#.#.",
              ".#.####.#.",
              ".#......#.",
              ".########.",
              "...#..#...",
              "..######..",
              ".........."),
    'tower': ("...##.....",
              "..####....",
              "..####....",
              "..#.##....",
              "..####....",
              "..####....",
              ".######...",
              ".######...",
              "########..",
              ".........."),
    'chip': (".########.",
              ".#......#.",
              ".#.####.#.",
              ".#.#..#.#.",
              ".#.####.#.",
              ".#......#.",
              ".########.",
              "..#.#.#...",
              "..#.#.#...",
              ".........."),
    'chart': ("..........",
              "........#.",
              ".......##.",
              "...#..#...",
              "..#.#.#...",
              "..#.#.....",
              ".#...#....",
              ".#........",
              "##########",
              ".........."),
    'pawn': ("....##....",
              "...####...",
              "...####...",
              "....##....",
              "....##....",
              "...####...",
              "..######..",
              ".########.",
              "##########",
              ".........."),
    'rocket': ("....##....",
               "...####...",
               "..#.##.#..",
               "..######..",
               "..######..",
               "...####...",
               "...####...",
               "....##....",
               "...#..#...",
               "..#....#.."),
    'wave': ("..........",
              ".##..##...",
              "##..##..##",
              "..........",
              "...##..##.",
              "..##..##..",
              "..........",
              ".##..##...",
              "##..##..##",
              ".........."),
    'gavel': ("..#####...",
              ".#######..",
              "..#####...",
              "....##....",
              "...##.....",
              "..##......",
              ".##.......",
              "##........",
              "..........",
              ".........."),
    'tent': ("....##....",
              "...####...",
              "..######..",
              ".########.",
              "##########",
              ".#......#.",
              ".#..##..#.",
              ".#......#.",
              "##########",
              ".........."),
    'sun': ("...#..#...",
              "....##....",
              ".########.",
              ".########.",
              "##########",
              ".########.",
              ".########.",
              "....##....",
              "...#..#...",
              ".........."),
    'case': ("...####...",
              "..######..",
              ".########.",
              ".########.",
              ".########.",
              ".########.",
              ".########.",
              "..........",
              "..........",
              ".........."),
    'coin': ("..######..",
              ".########.",
              ".##..###..",
              ".##..##...",
              ".#####....",
              ".##..###..",
              ".##...##..",
              ".########.",
              "..######..",
              ".........."),
}

# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set_px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def hline(self, x, y, w, c, thick=1):
        self.fill_rect(x, y, w, thick, c)

    def rect(self, x, y, w, h, c, thick=1):
        self.fill_rect(x, y, w, thick, c)
        self.fill_rect(x, y + h - thick, w, thick, c)
        self.fill_rect(x, y, thick, h, c)
        self.fill_rect(x + w - thick, y, thick, h, c)

    def fill_circle(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def fill_poly(self, pts, c):
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                x0 = int(round(xs[i]))
                x1 = int(round(xs[i + 1]))
                if x1 > x0:
                    self.fill_rect(x0, y, x1 - x0, 1, c)

    def text(self, x, y, s, color, scale=1):
        s = s.upper()
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT['?'])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == '1':
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, color)
            cx += 6 * scale
        return cx - x

    def text_w(self, s, scale=1):
        return len(s) * 6 * scale

    def text_center(self, x, y, w, s, color, scale=1):
        tw = self.text_w(s.upper(), scale)
        self.text(x + (w - tw) // 2, y, s, color, scale)

    def icon(self, x, y, name, color):
        grid = ICONS[name]
        for row in range(10):
            for col in range(10):
                if grid[row][col] == '#':
                    self.set_px(x + col, y + row, color)


def wrap(text, max_w, scale):
    """Greedy word wrap; returns a list of lines fitting max_w pixels."""
    max_chars = max_w // (6 * scale)
    words = text.split(' ')
    lines = []
    cur = ''
    for wd in words:
        trial = wd if not cur else cur + ' ' + wd
        if len(trial) <= max_chars:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- stories
# (kicker, kicker colour, icon, headline, sub-text)
# All verified as happened / first reported on Thu 3 Dec 2026; see SOURCES.md.
CARDS = [
    ("UKRAINE - WAR", (192, 57, 43), 'missile',
     "RUSSIAN STRIKE HITS KYIV MALL",
     "4 KILLED, 12 WOUNDED; GERMANY SUMMONS ENVOY"),
    ("CHINA - DIPLOMACY", (140, 35, 25), 'train',
     "KIM ENDS CHINA STATE VISIT",
     "FIRST STATE VISIT IN 44 YEARS; BEIJING CONFIRMS"),
    ("SAUDI ARABIA - CONFLICT", (30, 122, 64), 'tower',
     "MISSILE DEBRIS HITS RIYADH TOWER",
     "FOUR HURT AS HOUTHI MISSILE IS INTERCEPTED"),
    ("USA - TECH", (31, 78, 121), 'chip',
     "HUANG GRILLED IN SENATE",
     "CONCEDES NVIDIA CHIPS ARE SMUGGLED TO CHINA"),
    ("JAPAN - MARKETS", (212, 84, 0), 'chart',
     "JAPAN, US TALK AS YEN SLIDES",
     "KATAYAMA, BESSENT AGREE TO COORDINATE ON FX"),
    ("GENEVA - CHESS", (108, 52, 131), 'pawn',
     "GUKESH HELD TO DRAW IN GAME 8",
     "SINDAROV LEADS 5-3 WITH SIX GAMES LEFT"),
    ("SPACE", (26, 82, 118), 'rocket',
     "EUROPA CLIPPER SWINGS PAST EARTH",
     "CLOSEST AT 20:14 UTC, 3,200 KM WEST OF AFRICA"),
    ("NEPAL - DISASTER", (126, 81, 9), 'wave',
     "NEPAL DECLARES 3,915 DEAD",
     "MISSING FROM AUGUST FLOODS; TOLL NOW 5,366"),
    ("S KOREA - JUSTICE", (136, 14, 79), 'gavel',
     "KIM KEON HEE TERM UPHELD: 5 YEARS",
     "TOTAL NOW NINE YEARS FOR EX-FIRST LADY"),
    ("GAZA - CRISIS", (176, 96, 0), 'tent',
     "GAZA STORM FLOODS 67 SHELTER SITES",
     "4,902 FAMILIES HIT; CHILD, 5, DROWNS"),
    ("AUSTRALIA - WEATHER", (214, 138, 0), 'sun',
     "SYDNEY SWELTERS AT 40 DEGREES",
     "FIRST SUMMER HEATWAVE GRIPS NEW SOUTH WALES"),
    ("USA - ECONOMY", (17, 122, 101), 'case',
     "JOBLESS CLAIMS FALL TO 181,000",
     "LOWEST SINCE MAY 1969; LABOUR MARKET HOLDS"),
]

# Wide 13th card.
WIDE = ("CRYPTO - MARKETS", (120, 40, 140), 'coin',
        "BITCOIN CRASHES BELOW $53,000",
        "NSA QUANTUM WARNING SPARKS $1.8BN IN LIQUIDATIONS")

ALSO = [
    "INDIA: PARLIAMENT CLEARS 850-SEAT PLAN",
    "WMO: STRONGEST EL NINO ON RECORD",
    "NOVEMBER: FIRST MONTH PAST 2°C",
    "TESLA MEETS AS SPACEX MERGER LOOMS",
    "LA: RECORD STORM RAIN, 23% OF YEAR",
    "SRI LANKA FLOOD TOLL RISES AGAIN",
    "RESSA ENDS ICC TESTIMONY (DUTERTE)",
    "ISRAEL: SIX BENNETT MKS DEFECT",
    "FORT HOOD: FIRING-SQUAD PATH CLEARED",
]

# Near-misses: first reported 1-2 Dec (or 30 Nov), NOT 3 Dec news.
NOTBOX = [
    "MAURITANIA BOAT, 224 DEAD - 1 DEC",
    "BUFFETT DIES AT 96 - 1 DEC",
    "BOUGAINVILLE VOTE FAILS - 2 DEC",
    "EPSTEIN BILL II PASSES SENATE - 2 DEC",
    "PAPUA UNREST, 17 KILLED - 2 DEC",
    "SUDAN FAMINE WARNING - 2 DEC",
    "TRUMP $1.5TN BUDGET POST - 2 DEC",
    "GAZA 20,000 TENTS FLOODED - 2 DEC",
]

NUMBERS_1 = "4 KILLED KYIV • 4 HURT RIYADH • 5-3 CHESS • 44 YEARS • 41 MOVES"
NUMBERS_2 = "181,000 CLAIMS • 20:14 UTC • 3,915 NEPAL • 40C SYDNEY • 177-65 DELHI"

FOOTER = [
    "SOURCES: REUTERS, AP, BBC, CNN, NASA/JPL, WMO, US DEPT. OF LABOR, COINDESK, KOREA JOONGANG DAILY,",
    "THE HINDU BUSINESSLINE, LA TIMES, RAPPLER, AL JAZEERA, NDRRMA, GAZA GOVT. MEDIA OFFICE, BOM, CHESS.COM, US SENATE.",
    "EVERY STORY HAPPENED OR WAS FIRST REPORTED ON THURSDAY 3 DECEMBER 2026. DETAILS AND NEAR-MISSES: SOURCES.MD",
]

# Stylised continents as rough lon/lat polygons (equirectangular).
CONTINENTS = [
    # North America
    [(-170, 70), (-140, 70), (-120, 72), (-95, 80), (-80, 73), (-75, 60),
     (-60, 47), (-70, 42), (-80, 32), (-85, 30), (-97, 26), (-105, 20),
     (-95, 16), (-83, 9), (-90, 14), (-105, 20), (-117, 33), (-125, 40),
     (-130, 55), (-150, 60), (-165, 60)],
    # South America
    [(-80, 10), (-70, 11), (-60, 5), (-52, 5), (-40, -5), (-35, -8),
     (-40, -20), (-48, -28), (-58, -35), (-65, -41), (-70, -52),
     (-73, -37), (-70, -20), (-77, -12), (-80, -3)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 48), (0, 51), (5, 53), (8, 57), (10, 59),
     (18, 56), (21, 55), (24, 59), (28, 60), (30, 70), (40, 68), (45, 68),
     (40, 60), (35, 55), (30, 50), (28, 45), (23, 40), (19, 42), (12, 44),
     (8, 44), (3, 43), (-2, 37)],
    # Africa
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (32, 31), (35, 28),
     (43, 12), (51, 11), (48, 2), (40, -5), (36, -18), (32, -28),
     (26, -34), (19, -35), (15, -27), (12, -18), (9, -1), (9, 4),
     (-8, 5), (-13, 8)],
    # Asia
    [(30, 36), (35, 36), (43, 38), (48, 38), (50, 42), (55, 45), (60, 45),
     (68, 55), (70, 68), (75, 72), (80, 73), (90, 75), (100, 77),
     (110, 76), (120, 73), (130, 72), (140, 72), (150, 70), (160, 66),
     (162, 60), (158, 52), (150, 45), (142, 40), (135, 35), (130, 31),
     (127, 35), (122, 38), (120, 32), (115, 23), (110, 20), (108, 12),
     (105, 9), (100, 8), (97, 16), (92, 21), (88, 22), (80, 13), (77, 8),
     (72, 20), (66, 25), (60, 25), (57, 26), (52, 26), (48, 29),
     (44, 29), (40, 30), (36, 36)],
    # South-East Asian islands
    [(95, 5), (100, 0), (105, -5), (110, -7), (115, -8), (120, -10),
     (125, -8), (130, -4), (135, -4), (140, -8), (141, -8), (141, 0),
     (136, 2), (130, 1), (125, 2), (120, 1), (115, 2), (110, 1),
     (105, 2), (100, 6)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (124, -33), (129, -32),
     (132, -32), (137, -35), (140, -38), (145, -38), (150, -37),
     (153, -32), (153, -27), (146, -19), (142, -11), (137, -12),
     (132, -12), (126, -14), (122, -17), (117, -20)],
]

# Map pins: (card number, lon, lat).
PINS = [
    (1, 30.5, 50.4),    # Kyiv
    (2, 116.4, 39.9),   # Beijing
    (3, 46.7, 24.7),    # Riyadh
    (4, -77.0, 38.9),   # Washington DC
    (5, 139.7, 35.7),   # Tokyo
    (6, 6.1, 46.2),     # Geneva
    (7, -25.0, 5.0),    # Atlantic, west of Africa (Clipper flyby)
    (8, 85.3, 27.7),    # Kathmandu
    (9, 127.0, 37.5),   # Seoul
    (10, 34.5, 31.5),   # Gaza
    (11, 151.2, -33.9), # Sydney
    (12, -87.6, 41.9),  # Chicago (US jobless claims)
    (13, -122.4, 37.8), # San Francisco (Bitcoin)
]


def draw_card(cv, x, y, w, h, kicker, kcolor, icon, headline, sub):
    cv.fill_rect(x, y, w, h, PAPER2)
    cv.rect(x, y, w, h, INK, 1)
    cv.fill_rect(x, y, w, 20, kcolor)
    cv.text(x + 8, y + 3, kicker, WHITE, 2)
    cv.icon(x + w - 18, y + 5, icon, WHITE)
    hl = wrap(headline, w - 16, 3)
    assert len(hl) <= 2, "headline too long: %r -> %r" % (headline, hl)
    yy = y + 24
    for line in hl:
        cv.text(x + 8, yy, line, INK, 3)
        yy += 23
    sb = wrap(sub, w - 16, 2)
    assert len(sb) <= 2, "sub too long: %r -> %r" % (sub, sb)
    yy = y + 72
    for line in sb:
        cv.text(x + 8, yy, line, INK, 2)
        yy += 16


def draw_map(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, OCEAN)
    cv.rect(x, y, w, h, INK, 1)

    def proj(lon, lat):
        px = x + (lon + 180.0) / 360.0 * w
        py = y + (85.0 - lat) / 145.0 * h
        return (int(round(px)), int(round(py)))

    for cont in CONTINENTS:
        cv.fill_poly([proj(lon, lat) for lon, lat in cont], LAND)
    for num, lon, lat in PINS:
        px, py = proj(lon, lat)
        cv.fill_circle(px, py, 7, RED)
        label = str(num)
        tw = cv.text_w(label, 1)
        cv.text(px - tw // 2, py - 3, label, WHITE, 1)


def build():
    cv = Canvas(W, H, CREAM)
    cv.rect(4, 4, W - 8, H - 8, INK, 2)

    # Masthead.
    cv.text_center(16, 10, W - 32, "THE WORLD IN ONE DAY", INK, 6)
    cv.hline(16, 56, W - 32, RED, 3)

    # Date line + statement.
    cv.text_center(16, 62, W - 32, "THURSDAY 3 DECEMBER 2026", INK, 4)
    cv.text_center(16, 94, W - 32,
                   "EVERY STORY BELOW HAPPENED OR WAS FIRST REPORTED ON THIS DAY.",
                   DARKRED, 2)

    # 13 story cards: 3 columns x 4 rows + 1 wide card.
    cw, ch, gap = 325, 104, 6
    x0, y0 = 16, 114
    for i, card in enumerate(CARDS):
        cx = x0 + (i % 3) * (cw + gap)
        cy = y0 + (i // 3) * (ch + gap)
        draw_card(cv, cx, cy, cw, ch, *card)

    wy = y0 + 4 * ch + 3 * gap + gap
    kicker, kcolor, icon, headline, sub = WIDE
    cv.fill_rect(x0, wy, 3 * cw + 2 * gap, 64, PAPER2)
    cv.rect(x0, wy, 3 * cw + 2 * gap, 64, INK, 1)
    cv.fill_rect(x0, wy, 3 * cw + 2 * gap, 20, kcolor)
    cv.text(x0 + 8, wy + 3, kicker, WHITE, 2)
    cv.icon(x0 + 3 * cw + 2 * gap - 18, wy + 5, icon, WHITE)
    cv.text(x0 + 8, wy + 24, headline, INK, 3)
    cv.text(x0 + 8, wy + 47, sub, INK, 2)

    # World map with numbered pins.
    my = wy + 64 + 6
    cv.text_center(16, my, W - 32, "THE WORLD ON 3 DECEMBER - 13 PINS",
                   INK, 2)
    draw_map(cv, 16, my + 16, W - 32, 96)

    # Also on 3 December.
    ay = my + 16 + 96 + 6
    cv.text(16, ay, "ALSO ON 3 DECEMBER", RED, 2)
    cv.hline(16, ay + 16, W - 32, INK, 1)
    colw = 488
    for i, item in enumerate(ALSO):
        col = i % 2
        row = i // 2
        cv.text(16 + col * (colw + 16), ay + 20 + row * 15,
                "• " + item, INK, 2)

    # Not 3 December box.
    ny = ay + 20 + 5 * 15 + 6
    box_h = 84
    cv.fill_rect(16, ny, W - 32, box_h, PAPER2)
    cv.rect(16, ny, W - 32, box_h, RED, 2)
    cv.text(24, ny + 6, "NOT 3 DECEMBER - CHECKED AND LEFT OUT (TRUE DATE SHOWN)",
            RED, 2)
    for i, item in enumerate(NOTBOX):
        col = i % 2
        row = i // 2
        cv.text(24 + col * (colw + 8), ny + 24 + row * 15,
                "X " + item, INK, 2)

    # Thursday in numbers.
    sy = ny + box_h + 6
    cv.text_center(16, sy, W - 32, "THURSDAY IN NUMBERS", INK, 2)
    cv.text_center(16, sy + 18, W - 32, NUMBERS_1, DARKRED, 2)
    cv.text_center(16, sy + 34, W - 32, NUMBERS_2, DARKRED, 2)

    # Sources footer.
    fy = sy + 34 + 16
    for i, line in enumerate(FOOTER):
        cv.text(16, fy + i * 9, line, GREY, 1)
    # Nothing may cross the outer frame (bottom edge at y = 1018).
    assert fy + 2 * 9 + 7 <= 1016, "footer overflows frame: %d" % fy

    return cv


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        start = y * cv.w * 3
        raw += cv.px[start:start + cv.w * 3]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    cv = build()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(cv, path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, cv.w, cv.h))


if __name__ == "__main__":
    main()
