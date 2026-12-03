#!/usr/bin/env python3
"""The World on Thursday 3 December 2026 -- in one image.

A cream broadsheet front page summing up 3 December 2026's world news:
35 verified stories across 6 regions, a dotted world map with pins, a KPI
strip, two lead cards and a DATE CHECK box. Drawn from scratch with the
standard library only (no Pillow): a small bitmap font, flat-shape drawing
primitives and a hand-rolled deterministic PNG writer.

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py   (writes out/entry.png)
Two runs produce byte-identical output.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
CREAM = (246, 239, 220)
PAPER = (250, 245, 230)
INK = (26, 24, 20)
INK_SOFT = (74, 68, 58)
RED = (178, 34, 28)
BLUE = (31, 68, 120)
GOLD = (176, 124, 22)
RULE = (26, 24, 20)
FAINT = (214, 203, 178)
CARD = (255, 252, 242)
WHITE = (255, 255, 255)

REGION_COLORS = {
    "AP": (14, 110, 110),    # Asia-Pacific  teal
    "ME": (166, 94, 20),     # Middle East   amber
    "EU": (31, 68, 150),     # Europe        blue
    "AM": (46, 120, 52),     # Americas      green
    "AF": (176, 52, 32),     # Africa        brick
    "GL": (110, 62, 140),    # Global        purple
}

# ---------------------------------------------------------------- PNG writer
def _chunk(kind, data):
    c = struct.pack(">I", len(data)) + kind + data
    return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def write_png(path, width, height, pixels):
    """pixels: bytes of width*height*3 RGB, row-major. Deterministic."""
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter: none
        raw += pixels[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, width, height, bg):
        self.w = width
        self.h = height
        self.px = bytearray(bg * (width * height))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            row = bytes(color) * (x1 - x0)
            self.px[base:base + len(row)] = row

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def ring(self, cx, cy, r, color, thick=1):
        for t in range(thick):
            rr = r - t
            for a in range(360):
                import math
                x = int(round(cx + rr * math.cos(math.radians(a))))
                y = int(round(cy + rr * math.sin(math.radians(a))))
                self.set(x, y, color)

    def outline(self, x, y, w, h, color, thick=1):
        self.rect(x, y, w, thick, color)
        self.rect(x, y + h - thick, w, thick, color)
        self.rect(x, y, thick, h, color)
        self.rect(x + w - thick, y, thick, h, color)


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 cells, '1' = ink. Uppercase + digits + punctuation.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00000", "01100"),
    ",": ("00000", "00000", "00000", "00000", "00000", "00100", "01000"),
    ":": ("00000", "00100", "00000", "00000", "00000", "00100", "00000"),
    ";": ("00000", "00100", "00000", "00000", "00000", "00100", "01000"),
    "'": ("00100", "00100", "00000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "+": ("00000", "00000", "00100", "11111", "00100", "00000", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00000", "00000"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
}

# Characters that map onto plain ASCII glyphs.
ALIASES = {
    "\u2013": "-", "\u2014": "-", "\u2019": "'", "\u2018": "'",
    "\u201c": '"', "\u201d": '"', "\u00b7": ".", "\u00d7": "X",
    "\u2192": ">", "\u2022": ".", "\u00e9": "E", "\u00ed": "I",
    "\u00f3": "O", "\u00e0": "A", "\u00fc": "U", "\u00f1": "N",
}


def glyph(ch):
    ch = ALIASES.get(ch, ch)
    return FONT.get(ch.upper(), FONT["?"])


def text_width(text, scale):
    return sum(6 * scale for _ in text) - scale


def draw_text(cv, x, y, text, scale, color, align="left"):
    """Draw uppercase text; returns width drawn."""
    text = "".join(ALIASES.get(c, c) for c in text).upper()
    if align == "center":
        x -= text_width(text, scale) // 2
    elif align == "right":
        x -= text_width(text, scale)
    cx = x
    for ch in text:
        g = glyph(ch)
        for r in range(7):
            row = g[r]
            for c in range(5):
                if row[c] == "1":
                    cv.rect(cx + c * scale, y + r * scale, scale, scale, color)
        cx += 6 * scale
    return text_width(text, scale)


def wrap(text, max_chars):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if len(trial) <= max_chars:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

# ---------------------------------------------------------------- world map
# Coarse equirectangular land mask, 64 x 32 cells, drawn by hand from the
# shape of the continents. '.' = sea, 'L' = land.
LAND = [
    "................................................................",
    "......LLLLLL..................................................",
    "....LLLLLLLLLLLL..............................................",
    "....LLLLLLLLLLLLLL.................LLL......LLLLLLLLLLLLLLLLLL",
    ".....LLLLLLLLLLLLL.................LLLL....LLLLLLLLLLLLLLLLLLL",
    "......LLLLLLLLLLL..................LLLLL...LLLLLLLLLLLLLLLLLLL",
    ".......LLLLLLLLL....................LLL....LLLLLLLLLLLLLLLLLL.",
    "........LLLLLLLL....................LL.....LLLLLLLLLLLLLLLLL..",
    ".........LLLLLLL....................LLL....LLLLLLLLLLLLLLLL...",
    "..........LLLLLL.....................LL.....LLLLLLLLLLLLLLL...",
    "...........LLLLL............................LLLLLLLLLLLLL.....",
    "............LLLL...........................LLLLLLLLLLLL......",
    ".............LLL..............LLL..........LLLLLLLLLL.........",
    "..............LL.............LLLLL........LLLLLLLLLLL........",
    "..............LL..............LLLL........LLLLLLLLLL..........",
    "...............LL.............LLLL........LLLLLLLLL...........",
    "...............LLL.............LLL.........LLLLLLLL...........",
    "................LL..............LL.........LLLLLLL............",
    "................LLL.............LL..........LLLLLL............",
    ".................LL.............LL..........LLLLL.............",
    ".................LL..............L...........LLLL....LLLLL....",
    "..................L...........................LL....LLLLLL...",
    "..............................................L.....LLLLL....",
    "....................................................LLL......",
    "................................................................",
    "................................................................",
    "................................................................",
    "................................................................",
    "................................................................",
    "................................................................",
    "................................................................",
    "................................................................",
]

# (name, lon, lat) pins for the day's key locations.
PINS = [
    ("BEIJING", 116.4, 39.9),
    ("JAYAPURA", 140.7, -2.5),
    ("KYIV", 30.5, 50.4),
    ("NARVA", 28.2, 59.4),
    ("MADRID", -3.7, 40.4),
    ("PARIS", 2.35, 48.85),
    ("ANCHORAGE", -149.9, 61.2),
    ("LOS ANGELES", -118.2, 34.0),
    ("MEXICO CITY", -99.1, 19.4),
    ("NOUADHIBOU", -17.0, 20.9),
    ("CAPE TOWN", 18.4, -33.9),
    ("GAZA", 34.5, 31.5),
    ("HORMUZ", 56.5, 26.5),
    ("NEW DELHI", 77.2, 28.6),
]


def draw_map(cv, x, y, w, h):
    """Dotted land map with red pins inside the given box."""
    cols, rows = 64, 32
    cw, ch = w / cols, h / rows
    for r in range(rows):
        land_row = LAND[r].ljust(cols, ".")
        for c in range(cols):
            if land_row[c] == "L":
                px = int(x + c * cw + cw / 2)
                py = int(y + r * ch + ch / 2)
                cv.disc(px, py, 1, (120, 110, 88))
    for _name, lon, lat in PINS:
        px = int(x + (lon + 180.0) / 360.0 * w)
        py = int(y + (90.0 - lat) / 180.0 * h)
        cv.disc(px, py, 3, RED)
        cv.ring(px, py, 4, WHITE, 1)


# ---------------------------------------------------------------- stories
# (number, region, headline, source tag) -- every story verified against a
# wire/primary source on Thu 3 Dec 2026; contested tolls are attributed.
STORIES = [
    (1, "AP", "KIM MAKES FIRST STATE VISIT TO CHINA IN 44 YEARS; XI VOWS BACKING, NO DENUCLEARISATION TALK", "KCNA"),
    (2, "AP", "17 KILLED AS UNREST SWEEPS INDONESIA'S PAPUA; 300 BRIMOB DEPLOYED TO JAYAPURA", "WIREMINUTE"),
    (3, "AP", "NEW ASIA FORUM OPENS IN BALI; PRABOWO HOSTS LEADERS, EYES $30BN INVESTMENT", "INDONESIANOW"),
    (4, "AP", "PAPUA NEW GUINEA PARLIAMENT REJECTS BOUGAINVILLE INDEPENDENCE BID", "EDUCATION TIMES"),
    (5, "AP", "BUS CRASH IN MYANMAR KILLS AT LEAST 24, INCLUDING STUDENTS AND STAFF", "AIR MEDIA"),
    (6, "AP", "INDIA'S LOK SABHA PASSES DELIMITATION BILL 363-166; MODI THANKS MPS", "STUDMENTOR"),
    (7, "ME", "LNG TANKER GLASGOW HIT BY PROJECTILE NEAR HORMUZ; SECOND SHIP IN TWO DAYS", "GEOPOLITIKI"),
    (8, "ME", "UN FINDS REASONABLE GROUNDS ISRAEL COMMITTED WAR CRIMES IN LEBANON", "REUTERS"),
    (9, "ME", "SETTLER EXTREMISTS SET WEST BANK CHURCHES ABLAZE; VATICAN CONDEMNS ARSON", "SUMI NEWS"),
    (10, "ME", "TWO MSF STAFF KILLED IN GAZA CLINIC STRIKE; STORM FLOODS 20,000 TENTS", "PETERSWORLD"),
    (11, "ME", "TRUMP: US NO LONGER NEEDS IRAN DEAL; TEHRAN THREATENS GULF OIL EXPORTS", "GEOPOLITIKI"),
    (12, "ME", "EISENKOT STRIKES COALITION DEALS WITH BENNETT AND LAPID; BLOC STILL SHORT", "GEOPOLITIKI"),
    (13, "ME", "SAUDI ARABIA AND QATAR SIGN DEFENCE COOPERATION DEAL IN RIYADH", "PETERSWORLD"),
    (14, "EU", "RUSSIA POUNDS UKRAINE: 19 KILLED; GERMAN EMBASSY AND KYIV OPERA HIT", "DEV DISCOURSE"),
    (15, "EU", "UK SUMMONS RUSSIA'S TOP DIPLOMAT AFTER SHRAPNEL HITS AMBASSADOR'S HOME", "INDEPENDENT"),
    (16, "EU", "ESTONIA SHUTS ENTIRE RUSSIAN BORDER FOR AT LEAST SIX MONTHS", "EURONEWS"),
    (17, "EU", "SPAIN SWINGS RIGHT: PP-VOX PROJECTED 186 OF 350 SEATS; SANCHEZ QUITS PSOE", "WH NEWS"),
    (18, "EU", "PARIS COURT CONFIRMS 5-YEAR SENTENCE FOR EX-PRESIDENT SARKOZY", "PROMETHEUS"),
    (19, "EU", "UKRAINE SECURES $400M NEW AID AT NATO TALKS; PATRIOT SHORTAGE UNRESOLVED", "EUROPESAYS"),
    (20, "AM", "EPSTEIN FILES BILL CLEARS CONGRESS 419-4, UNANIMOUS SENATE; NOW ON TRUMP'S DESK", "CNN"),
    (21, "AM", "STORM THREATENS SOUTHERN CALIFORNIA; ONE PRESUMED DEAD IN LA FLASH FLOODS", "INOVATIF"),
    (22, "AM", "MEXICO LAWMAKERS CAMP INSIDE ELECTORAL AUTHORITY; PROTESTS PLANNED", "ARAB NEWS"),
    (23, "AM", "7.4 QUAKE OFF ALASKA TRIGGERS BRIEF TSUNAMI WARNING; 6.8 HITS MEXICO", "FOX WEATHER"),
    (24, "AM", "JUDGE HALTS FIRING-SQUAD EXECUTION OF FORT HOOD GUNMAN NIDAL HASAN", "AIR MEDIA"),
    (25, "AM", "TRUMP CLEARS SYRIA TO RECEIVE US MILITARY ASSISTANCE", "ARAB NEWS"),
    (26, "AF", "224 FEARED DEAD AFTER SENEGAL MIGRANT BOAT RUNS OUT OF FOOD OFF MAURITANIA", "BBC"),
    (27, "AF", "122 BODIES FOUND IN CAPE TOWN; FUNERAL PARLOUR FRAUD PROBE UNDER WAY", "CAPE TIMES"),
    (28, "AF", "DRC EBOLA NOW DEADLIEST EVER: 12,000+ CASES, 6,000 DEATHS SINCE MAY", "OXFAM"),
    (29, "AF", "DANGOTE REFINERY LISTS IN NIGERIA AFTER $2.05BN IPO, AFRICA'S BIGGEST", "REUTERS"),
    (30, "GL", "TWELVE WORLD RECORDS IN TWO DAYS AT SWIMMING WORLDS; MARCHAND 1:46.98", "NBC SPORTS"),
    (31, "GL", "CHESS WORLDS: GAME 7 DRAWN IN 48 MOVES; SINDAROV LEADS GUKESH 4.5-2.5", "CHESS.COM"),
    (32, "GL", "NASA TESTS STRAWBERRIES AND CUCUMBERS AS SPACE CROPS FOR MOON AND MARS", "NASA"),
    (33, "GL", "UN: HUMAN DEVELOPMENT PROGRESS AT HISTORIC LOW OUTSIDE COVID YEARS", "REUTERS"),
    (34, "GL", "GOOGLE TO INVEST $17BN IN NEW DATA-CENTRE CAMPUS IN GEORGIA, USA", "REUTERS"),
    (35, "GL", "UN CHIEF RACE: ECUADOR'S ESPINOSA QUITS AS NUSSEIBEH GAINS GROUND", "SUMI NEWS"),
]

KPI = [
    ("224", "FEARED DEAD - MAURITANIA BOAT (IOM VERIFYING)"),
    ("19", "KILLED IN ONE DAY OF STRIKES ON UKRAINE"),
    ("419-4", "HOUSE VOTE SENDS EPSTEIN BILL TO TRUMP"),
    ("1:46.98", "MARCHAND 200M MEDLEY - FIRST UNDER 1:49"),
    ("12", "WORLD RECORDS IN 2 DAYS, SWIMMING WORLDS"),
    ("186/350", "PP-VOX SEATS PROJECTED IN SPAIN"),
]

REGION_NAMES = [
    ("AP", "ASIA-PACIFIC"),
    ("ME", "MIDDLE EAST"),
    ("EU", "EUROPE"),
    ("AM", "AMERICAS"),
    ("AF", "AFRICA"),
    ("GL", "GLOBAL / SPORT / SCIENCE"),
]

# ---------------------------------------------------------------- layout
def draw_masthead(cv):
    draw_text(cv, W // 2, 18, "THE WORLD", 9, INK, align="center")
    draw_text(cv, W // 2, 86, "THURSDAY 3 DECEMBER 2026", 3, RED, align="center")
    cv.hline(24, 112, W - 48, RULE, 3)
    draw_text(cv, W // 2, 122, "35 STORIES  .  6 REGIONS  .  EVERY STORY SOURCED AND VERIFIED",
              2, INK_SOFT, align="center")
    cv.hline(24, 140, W - 48, GOLD, 1)


def draw_kpi_strip(cv, y):
    n = len(KPI)
    bw = (W - 48 - (n - 1) * 8) // n
    for i, (value, label) in enumerate(KPI):
        x = 24 + i * (bw + 8)
        cv.rect(x, y, bw, 46, CARD)
        cv.outline(x, y, bw, 46, FAINT, 1)
        draw_text(cv, x + bw // 2, y + 5, value, 2, RED, align="center")
        for j, line in enumerate(wrap(label, (bw - 12) // 6)[:2]):
            draw_text(cv, x + 6, y + 24 + j * 11, line, 1, INK_SOFT)


def draw_lead_train(cv, x, y, w, h):
    """Armoured train on a red carpet under two flags (Kim-Xi summit)."""
    cv.rect(x, y, w, h, (232, 222, 196))
    # sky band
    cv.rect(x, y, w, 30, (198, 214, 228))
    # flags on poles
    for fx, col in ((x + 26, (206, 17, 38)), (x + 52, (238, 28, 37))):
        cv.vline(fx, y + 4, 22, INK, 2)
        cv.rect(fx + 2, y + 4, 22, 13, col)
        cv.disc(fx + 13, y + 10, 3, WHITE)
    draw_text(cv, x + 88, y + 10, "BEIJING", 2, INK)
    # red carpet
    cv.rect(x, y + 30, w, 7, RED)
    # train body
    tx, ty = x + 14, y + 44
    cv.rect(tx, ty, w - 28, 28, (34, 34, 40))
    cv.rect(tx, ty, w - 28, 6, (178, 34, 28))
    for i in range(6):
        cv.rect(tx + 10 + i * 26, ty + 10, 18, 11, (198, 214, 228))
    cv.disc(tx + 22, ty + 30, 6, INK)
    cv.disc(tx + w - 50, ty + 30, 6, INK)
    cv.hline(x, y + h - 4, w, INK, 2)


def draw_lead_fire(cv, x, y, w, h):
    """Kyiv under fire: opera-house dome and a bus under a dark sky."""
    cv.rect(x, y, w, h, (232, 222, 196))
    cv.rect(x, y, w, 26, (52, 48, 52))
    # falling sparks
    for sx, sy in ((30, 6), (70, 14), (120, 5), (170, 18), (210, 8), (250, 16)):
        cv.disc(x + sx, y + sy, 2, GOLD)
    # opera house: dome + columns
    ox = x + 18
    cv.rect(ox, y + 56, 110, 8, INK)
    for i in range(5):
        cv.vline(ox + 8 + i * 22, y + 38, 18, INK, 3)
    cv.disc(ox + 55, y + 36, 14, (120, 96, 60))
    cv.rect(ox + 41, y + 36, 28, 4, (120, 96, 60))
    # bus
    bx = x + 150
    cv.rect(bx, y + 46, 120, 24, (31, 68, 120))
    for i in range(4):
        cv.rect(bx + 8 + i * 28, y + 52, 20, 10, (198, 214, 228))
    cv.disc(bx + 22, y + 74, 6, INK)
    cv.disc(bx + 96, y + 74, 6, INK)
    cv.hline(x, y + h - 4, w, INK, 2)


def draw_story_grid(cv, x, y, col_w, row_h):
    """Two columns of numbered stories; 18 rows per column."""
    half = 18
    for idx, (num, region, headline, source) in enumerate(STORIES):
        col = idx // half
        row = idx % half
        sx = x + col * col_w
        sy = y + row * row_h
        color = REGION_COLORS[region]
        cv.rect(sx, sy, 24, 18, color)
        draw_text(cv, sx + 12, sy + 2, str(num), 2, WHITE, align="center")
        draw_text(cv, sx + 30, sy + 2, region, 1, color)
        draw_text(cv, sx + 30 + 30, sy + 2, source, 1, INK_SOFT)
        max_chars = (col_w - 30) // 6
        lines = wrap(headline, max_chars)[:2]
        for j, line in enumerate(lines):
            draw_text(cv, sx + 30, sy + 16 + j * 13, line, 1, INK)


def draw_right_column(cv, x, y, w):
    # --- map panel
    cv.rect(x, y, w, 160, CARD)
    cv.outline(x, y, w, 160, FAINT, 1)
    draw_text(cv, x + 10, y + 8, "THE WORLD TODAY", 2, INK)
    draw_text(cv, x + w - 10, y + 8, "14 PINS", 1, RED, align="right")
    draw_map(cv, x + 8, y + 30, w - 16, 120)
    yy = y + 166
    # --- lead card: Kim-Xi
    cv.rect(x, yy, w, 190, CARD)
    cv.outline(x, yy, w, 193, FAINT, 1)
    draw_text(cv, x + 10, yy + 8, "LEAD STORY", 2, RED)
    draw_lead_train(cv, x + 10, yy + 28, w - 20, 84)
    lead = ("KIM'S FIRST STATE VISIT TO CHINA IN 44 YEARS. XI PLEDGES "
            "BACKING 'NO MATTER HOW THE SITUATION CHANGES'; KIM CALLS "
            "CLOSER TIES PYONGYANG'S 'PRIMARY STRATEGIC TASK'. NO "
            "DENUCLEARISATION MENTION.")
    for j, line in enumerate(wrap(lead, (w - 20) // 6)):
        draw_text(cv, x + 10, yy + 120 + j * 13, line, 1, INK)
    yy += 196
    # --- second lead: Kyiv
    cv.rect(x, yy, w, 164, CARD)
    cv.outline(x, yy, w, 167, FAINT, 1)
    draw_text(cv, x + 10, yy + 8, "KYIV UNDER FIRE", 2, RED)
    draw_lead_fire(cv, x + 10, yy + 28, w - 20, 84)
    kyiv = ("GERMAN EMBASSY AND OPERA HOUSE DAMAGED; 6 KILLED AT A "
            "KHARKIV BUS STATION; 10 DEAD IN KYIV. ZELENSKIY: "
            "'DESPICABLE' TERROR.")
    for j, line in enumerate(wrap(kyiv, (w - 20) // 6)):
        draw_text(cv, x + 10, yy + 120 + j * 13, line, 1, INK)
    yy += 170
    # --- DATE CHECK box
    cv.rect(x, yy, w, 104, (26, 24, 20))
    draw_text(cv, x + 10, yy + 8, "DATE CHECK", 2, GOLD)
    check = ("THURSDAY 3 DECEMBER 2026. EVERY STORY HAPPENED OR WAS "
             "FIRST REPORTED ON 2-3 DEC 2026. CONTESTED TOLLS ARE "
             "ATTRIBUTED: PAPUA 17 (POLICE); MAURITANIA 224 (BARGNY "
             "OFFICIAL; IOM VERIFYING).")
    for j, line in enumerate(wrap(check, (w - 20) // 6)):
        draw_text(cv, x + 10, yy + 28 + j * 13, line, 1, WHITE)
    yy += 110
    # --- region legend
    draw_text(cv, x, yy + 4, "REGIONS", 2, INK)
    for i, (code, name) in enumerate(REGION_NAMES):
        ly = yy + 24 + i * 15
        cv.rect(x, ly, 12, 12, REGION_COLORS[code])
        draw_text(cv, x + 18, ly - 1, code + "  " + name, 1, INK_SOFT)
    return yy + 24 + len(REGION_NAMES) * 15


def draw_footer(cv, y):
    cv.hline(24, y - 6, W - 48, GOLD, 1)
    cv.hline(24, y, W - 48, RULE, 2)
    draw_text(cv, W // 2, y + 8,
              "SOURCES: KCNA, BBC, REUTERS, UN, IOM, NBC SPORTS, CHESS.COM, NASA, FIDE AND WIRE REPORTS - VERIFIED 3 DEC 2026",
              1, INK_SOFT, align="center")
    draw_text(cv, W // 2, y + 22, "THE WORLD  .  35 STORIES  .  THURSDAY 3 DECEMBER 2026",
              1, INK_SOFT, align="center")


def build():
    cv = Canvas(W, H, CREAM)
    draw_masthead(cv)
    draw_kpi_strip(cv, 148)
    # stories: two columns on the left, right rail for map + leads
    grid_x, grid_y = 24, 212
    col_w = 330
    row_h = 42
    draw_story_grid(cv, grid_x, grid_y, col_w, row_h)
    cv.vline(grid_x + col_w + 6, grid_y, 18 * row_h, FAINT, 1)
    right_x = grid_x + 2 * col_w + 18
    right_w = W - 24 - right_x
    end_y = draw_right_column(cv, right_x, grid_y, right_w)
    draw_footer(cv, 976)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = build()
    path = os.path.join(out_dir, "entry.png")
    write_png(path, W, H, bytes(cv.px))
    print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
