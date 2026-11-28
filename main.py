#!/usr/bin/env python3
"""news-image-20261128 — poster of the world's news, Saturday 28 November 2026.

Pure Python stdlib. Draws a 1024x1024 poster with a hand-built vector font
and a hand-written PNG encoder (zlib + struct). No network, no external
fonts, no image libraries. Deterministic: same bytes on every run.

Run:  python3 main.py
Writes entry.png next to this file (or to /output/entry.png when /output
exists, which is where the make.fun grader expects it).
"""

import hashlib
import math
import os
import struct
import sys
import zlib

# ---------------------------------------------------------------------------
# Vector font.
# Glyphs are polylines on a grid: x in 0..6, y in 0..10 for capitals and
# digits (cap height 10, baseline 10); lowercase uses x-height top 3 and
# descenders down to 13. Each glyph is a string of strokes separated by
# "|", each stroke a space-separated list of "x,y" points.
# ---------------------------------------------------------------------------
GLYPHS = {
    "A": "0,10 0,3 3,0 6,3 6,10|1,6 5,6",
    "B": "0,10 0,0 4,0 6,2 6,4 4,5 0,5|4,5 6,6 6,8 4,10 0,10",
    "C": "6,2 4,0 1,0 0,2 0,8 1,10 4,10 6,8",
    "D": "0,10 0,0 4,0 6,2 6,8 4,10 0,10",
    "E": "6,0 0,0 0,10 6,10|0,5 4,5",
    "F": "0,10 0,0 6,0|0,5 4,5",
    "G": "6,2 4,0 1,0 0,2 0,8 1,10 4,10 6,8 6,5 3,5",
    "H": "0,0 0,10|6,0 6,10|0,5 6,5",
    "I": "3,0 3,10|1,0 5,0|1,10 5,10",
    "J": "1,0 5,0 5,8 4,10 1,10 0,8",
    "K": "0,0 0,10|6,0 0,5|2,4 6,10",
    "L": "0,0 0,10 6,10",
    "M": "0,10 0,0 3,6 6,0 6,10",
    "N": "0,10 0,0 6,10 6,0",
    "O": "2,0 4,0 6,2 6,8 4,10 2,10 0,8 0,2 2,0",
    "P": "0,10 0,0 4,0 6,2 6,4 4,6 0,6",
    "Q": "2,0 4,0 6,2 6,8 4,10 2,10 0,8 0,2 2,0|4,7 6,10",
    "R": "0,10 0,0 4,0 6,2 6,4 4,6 0,6|3,5 6,10",
    "S": "6,1 4,0 1,0 0,2 1,4 3,5 5,6 6,7 6,9 4,10 1,10 0,9",
    "T": "0,0 6,0|3,0 3,10",
    "U": "0,0 0,8 1,10 5,10 6,8 6,0",
    "V": "0,0 3,10 6,0",
    "W": "0,0 1,10 3,5 5,10 6,0",
    "X": "0,0 6,10|6,0 0,10",
    "Y": "0,0 3,5 6,0|3,5 3,10",
    "Z": "0,0 6,0 0,10 6,10",
    "a": "5,10 5,3 4,3 2,3 1,4 1,9 2,10 4,10 5,9",
    "b": "1,0 1,10|1,6 3,5 5,6 5,9 4,10 2,10 1,9",
    "c": "5,4 4,3 2,3 1,4 1,9 2,10 4,10 5,9",
    "d": "5,0 5,10|5,6 3,5 1,6 1,9 2,10 4,10 5,9",
    "e": "5,4 4,3 2,3 1,4 1,9 2,10 4,10 5,9|1,6 5,6",
    "f": "2,10 2,1 3,0 4,1 5,2|1,4 4,4",
    "g": "1,4 2,3 4,3 5,4 5,9 4,10 2,10 1,9|5,9 5,12 4,13 2,13 1,12",
    "h": "1,0 1,10|1,5 3,3 5,4 5,10",
    "i": "3,3 3,10|3,0 3,1",
    "j": "4,3 4,11 3,13 1,13 0,12|4,0 4,1",
    "k": "1,0 1,10|5,3 1,7|2,6 5,10",
    "l": "3,0 3,10",
    "m": "1,10 1,3 3,3 3,10|3,5 4,3 5,4 5,10",
    "n": "1,10 1,3 3,3 5,4 5,10",
    "o": "2,3 4,3 5,4 5,9 4,10 2,10 1,9 1,4 2,3",
    "p": "1,3 1,13|1,6 3,5 5,6 5,9 4,10 2,10 1,9",
    "q": "5,3 5,13|5,6 3,5 1,6 1,9 2,10 4,10 5,9",
    "r": "1,10 1,3|1,5 3,3 5,4",
    "s": "5,4 4,3 2,3 1,4 2,6 4,7 5,8 4,10 2,10 1,9",
    "t": "1,3 5,3|3,0 3,10 4,10 5,9",
    "u": "1,3 1,9 2,10 4,10 5,9 5,3",
    "v": "1,3 3,10 5,3",
    "w": "1,3 2,10 3,6 4,10 5,3",
    "x": "1,3 5,10|5,3 1,10",
    "y": "1,3 3,9 5,3|3,9 3,12 1,13",
    "z": "1,3 5,3 1,10 5,10",
    "0": "2,0 4,0 6,2 6,8 4,10 2,10 0,8 0,2 2,0",
    "1": "2,1 3,0 3,10|1,10 5,10",
    "2": "0,2 1,0 4,0 6,2 6,4 0,10 6,10",
    "3": "1,0 4,0 6,2 6,4 3,5 6,6 6,9 4,10 1,10 0,9",
    "4": "5,0 0,7 6,7|4,0 4,10",
    "5": "6,0 0,0 0,4 4,4 6,6 6,9 4,10 0,10",
    "6": "6,1 4,0 1,0 0,2 0,9 1,10 4,10 6,8 6,6 4,5 1,5",
    "7": "0,0 6,0 2,10",
    "8": "2,0 4,0 6,2 6,4 4,5 2,5 0,4 0,2 2,0|2,5 4,5 6,7 6,9 4,10 2,10 0,9 0,7 2,5",
    "9": "6,9 6,1 5,0 2,0 0,2 0,4 1,5 4,5 6,6 6,8",
    ".": "3,9 3,10",
    ",": "3,9 3,10 2,12",
    ":": "3,3 3,4|3,8 3,9",
    ";": "3,3 3,4|3,8 3,9 2,11",
    "!": "3,0 3,7|3,9 3,10",
    "?": "1,2 2,0 4,0 5,2 5,4 3,6 3,7|3,9 3,10",
    "-": "1,5 5,5",
    "'": "3,0 3,2",
    '"': "2,0 2,2|4,0 4,2",
    "(": "4,0 2,2 2,8 4,10",
    ")": "2,0 4,2 4,8 2,10",
    "/": "1,10 5,0",
    "%": "0,0 6,10|1,2 2,2 2,4 1,4|4,6 5,6 5,8 4,8",
    "+": "3,2 3,8|0,5 6,5",
    "=": "1,3 5,3|1,7 5,7",
    "$": "3,0 3,10|5,2 4,1 2,1 1,2 2,4 4,5 5,6 5,8 4,9 2,9 1,8",
    "*": "3,1 3,9|1,3 5,7|5,3 1,7",
    "_": "1,10 5,10",
    " ": "",
}

# Characters not in the font are mapped here so text never breaks.
FALLBACK = {"\u2014": "-", "\u2013": "-", "\u2019": "'", "\u2018": "'",
            "\u201c": '"', "\u201d": '"', "\u00b7": ".", "\u2022": "."}

ADVANCE = 7.0   # glyph advance width in font units
LINE_EM = 14.0  # full glyph-box height in font units (descenders to 13)


def _parse_glyphs():
    out = {}
    for ch, spec in GLYPHS.items():
        strokes = []
        if spec:
            for stroke in spec.split("|"):
                pts = []
                for pair in stroke.split():
                    x, y = pair.split(",")
                    pts.append((float(x), float(y)))
                strokes.append(pts)
        out[ch] = strokes
    return out


PARSED = _parse_glyphs()


# ---------------------------------------------------------------------------
# Canvas: plain RGB buffer with filled-rect, line, polygon and text drawing.
# ---------------------------------------------------------------------------
class Canvas:
    def __init__(self, width, height, bg):
        self.w = width
        self.h = height
        self.px = bytearray(bg * (width * height))

    def _set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = color

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, int(x))
        y0 = max(0, int(y))
        x1 = min(self.w, int(x + w))
        y1 = min(self.h, int(y + h))
        for yy in range(y0, y1):
            base = yy * self.w * 3
            for xx in range(x0, x1):
                i = base + xx * 3
                self.px[i:i + 3] = color

    def hline(self, x, y, w, color):
        self.fill_rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.fill_rect(x, y, 1, h, color)

    def draw_line(self, x0, y0, x1, y1, color, thick=1):
        """Thick line via Bresenham with a square brush."""
        dx = x1 - x0
        dy = y1 - y0
        steps = int(max(abs(dx), abs(dy)))
        if steps == 0:
            steps = 1
        r = thick // 2
        for s in range(steps + 1):
            t = s / steps
            cx = int(round(x0 + dx * t))
            cy = int(round(y0 + dy * t))
            self.fill_rect(cx - r, cy - r, thick, thick, color)

    def draw_polyline(self, pts, color, thick=1, closed=False):
        seq = list(pts) + ([pts[0]] if closed and len(pts) > 1 else [])
        for a, b in zip(seq, seq[1:]):
            self.draw_line(a[0], a[1], b[0], b[1], color, thick)

    def fill_polygon(self, pts, color):
        """Scanline fill of a simple polygon (float coords allowed)."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    if y2p != y1p:
                        xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
            xs.sort()
            for a, b in zip(xs[0::2], xs[1::2]):
                self.fill_rect(int(math.ceil(a)), y, max(0, int(math.floor(b)) - int(math.ceil(a)) + 1), 1, color)

    def fill_circle(self, cx, cy, r, color):
        r = int(r)
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            half = int(math.sqrt(max(0, r * r - dy * dy)))
            self.fill_rect(cx - half, y, half * 2 + 1, 1, color)

    def circle_outline(self, cx, cy, r, color, thick=2):
        for k in range(360):
            a = math.radians(k)
            self.fill_rect(int(round(cx + r * math.cos(a))) - thick // 2,
                           int(round(cy + r * math.sin(a))) - thick // 2,
                           thick, thick, color)


# ---------------------------------------------------------------------------
# Text: measure, draw, wrap. scale = cap-height / 10. (x, y) is the top-left
# of the glyph box; the baseline sits 10 * scale below y.
# ---------------------------------------------------------------------------
def _norm(ch):
    return FALLBACK.get(ch, ch)


def text_width(text, scale, tracking=0.0):
    w = 0.0
    for ch in text:
        ch = _norm(ch)
        if ch not in PARSED:
            ch = "?"
        w += ADVANCE * scale + tracking
    return w - tracking if text else 0.0


def draw_text(c, text, x, y, scale, color, tracking=0.0, align="left"):
    """Draw text; y is the top of the cap-height box."""
    if align == "center":
        x = x - text_width(text, scale, tracking) / 2
    elif align == "right":
        x = x - text_width(text, scale, tracking)
    thick = max(1, int(round(scale * 0.85)))
    cx = float(x)
    for ch in text:
        ch = _norm(ch)
        if ch not in PARSED:
            ch = "?"
        for stroke in PARSED[ch]:
            pts = [(cx + px * scale, y + py * scale) for px, py in stroke]
            c.draw_polyline(pts, color, thick)
        cx += ADVANCE * scale + tracking
    return cx


def wrap_text(text, scale, max_width, tracking=0.0):
    """Greedy word wrap; returns a list of lines (never splits a word)."""
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale, tracking) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------------------
# PNG encoder (truecolour, 8-bit, filter 0). Deterministic by construction.
# ---------------------------------------------------------------------------
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(c):
    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = c.w * 3
    for y in range(c.h):
        raw.append(0)  # filter: None
        raw += c.px[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


# ---------------------------------------------------------------------------
# Colours
# ---------------------------------------------------------------------------
PAPER = bytes([0xF5, 0xEF, 0xE3])
CARD = bytes([0xFF, 0xFD, 0xF6])
INK = bytes([0x14, 0x20, 0x2E])
NAVY = bytes([0x16, 0x23, 0x3A])
NAVY_LIGHT = bytes([0xC9, 0xD2, 0xDE])
GOLD = bytes([0xE8, 0xC8, 0x7A])
GOLD_DARK = bytes([0xB8, 0x8A, 0x2E])
GREY = bytes([0x6B, 0x72, 0x80])
BORDER = bytes([0xD8, 0xD0, 0xBC])
WHITE = bytes([0xFF, 0xFF, 0xFF])

STORY_COLORS = [
    bytes([0xB3, 0x40, 0x2E]),  # red    - Kunar
    bytes([0x2E, 0x5A, 0x88]),  # blue   - Ukraine
    bytes([0x2E, 0x7D, 0x6B]),  # teal   - Taiwan
    bytes([0xA8, 0x6F, 0x1C]),  # amber  - Victoria
    bytes([0x6B, 0x4E, 0x8E]),  # purple - Kenya
    bytes([0x4A, 0x6B, 0x7A]),  # slate  - Riyadh
]

# ---------------------------------------------------------------------------
# The day's six stories (researched 29 Nov 2026 from AP / Reuters / AFP /
# Anadolu / SPA / RFE/RL reporting of 28 November 2026).
# ---------------------------------------------------------------------------
STORIES = [
    {
        "num": "1", "tag": "DISASTER - AFGHANISTAN",
        "headline": "Blast beside school kills seven pupils",
        "body": "A depot blast beside a school in Asadabad killed seven pupils and injured nearly 100.",
        "source": "AP / Reuters", "icon": "burst",
    },
    {
        "num": "2", "tag": "WAR - UKRAINE",
        "headline": "Record drone night over Russia",
        "body": "Russia claims a record 1,246 drones downed in one night. Kyiv offered a Black Sea ceasefire.",
        "source": "Reuters / RFE/RL", "icon": "drone",
    },
    {
        "num": "3", "tag": "POLITICS - TAIWAN",
        "headline": "Taiwan votes as China circles",
        "body": "Taiwan voted for mayors in 22 cities and on nuclear power, as 33 Chinese warplanes circled.",
        "source": "AP / Reuters", "icon": "ballot",
    },
    {
        "num": "4", "tag": "POLITICS - AUSTRALIA",
        "headline": "Labor falls after 12 years",
        "body": "Conservatives swept Victoria's state poll. Jess Wilson, 36, becomes the state's premier.",
        "source": "AP / Reuters", "icon": "columns",
    },
    {
        "num": "5", "tag": "JUSTICE - KENYA",
        "headline": "Cult leader guilty of 123 deaths",
        "body": "A court convicted Paul Mackenzie over the deaths of 123 followers who fasted in Shakahola.",
        "source": "AP / Reuters", "icon": "gavel",
    },
    {
        "num": "6", "tag": "CONFLICT - RIYADH",
        "headline": "Missile aimed at Riyadh shot down",
        "body": "Saudi defences downed a Houthi cruise missile aimed at Riyadh, the third weapon type in 72 hours.",
        "source": "Anadolu / SPA / AFP", "icon": "shield",
    },
]


# ---------------------------------------------------------------------------
# Small pictograms, drawn in a 56x56 box at (x, y).
# ---------------------------------------------------------------------------
def draw_icon(c, kind, x, y, color):
    if kind == "burst":
        pts = []
        for k in range(16):
            r = 26 if k % 2 == 0 else 11
            a = math.pi * k / 8 - math.pi / 2
            pts.append((x + 28 + r * math.cos(a), y + 28 + r * math.sin(a)))
        c.fill_polygon(pts, color)
        c.fill_circle(x + 28, y + 28, 7, WHITE)
    elif kind == "drone":
        c.draw_line(x + 8, y + 8, x + 48, y + 48, color, 4)
        c.draw_line(x + 48, y + 8, x + 8, y + 48, color, 4)
        for cx, cy in ((8, 8), (48, 8), (8, 48), (48, 48)):
            c.fill_circle(x + cx, y + cy, 6, color)
        c.fill_circle(x + 28, y + 28, 7, color)
    elif kind == "ballot":
        c.fill_rect(x + 10, y + 22, 36, 28, color)
        c.fill_rect(x + 20, y + 12, 16, 8, WHITE)
        c.draw_line(x + 16, y + 38, x + 24, y + 46, WHITE, 4)
        c.draw_line(x + 24, y + 46, x + 40, y + 28, WHITE, 4)
    elif kind == "columns":
        pts = [(x + 28, y + 4), (x + 52, y + 18), (x + 4, y + 18)]
        c.fill_polygon(pts, color)
        for i in range(3):
            c.fill_rect(x + 8 + i * 16, y + 22, 7, 22, color)
        c.fill_rect(x + 4, y + 46, 48, 5, color)
    elif kind == "gavel":
        c.fill_polygon([(x + 8, y + 8), (x + 48, y + 8), (x + 48, y + 22),
                        (x + 8, y + 22)], color)
        c.draw_line(x + 28, y + 22, x + 28, y + 48, color, 5)
        c.fill_rect(x + 4, y + 48, 48, 4, color)
    elif kind == "shield":
        pts = [(x + 28, y + 4), (x + 50, y + 12), (x + 50, y + 28),
               (x + 28, y + 52), (x + 6, y + 28), (x + 6, y + 12)]
        c.fill_polygon(pts, color)
        c.draw_line(x + 18, y + 28, x + 26, y + 36, WHITE, 4)
        c.draw_line(x + 26, y + 36, x + 40, y + 20, WHITE, 4)


# ---------------------------------------------------------------------------
# Poster layout — 1024 x 1024, generous margins, airy type.
# ---------------------------------------------------------------------------
W, H = 1024, 1024


def build_poster():
    c = Canvas(W, H, PAPER)

    # ---- header band ------------------------------------------------------
    c.fill_rect(0, 0, W, 216, NAVY)
    draw_text(c, "THE WORLD IN ONE DAY", 48, 34, 2.0, GOLD, tracking=4.0)
    draw_text(c, "28 NOVEMBER 2026", 48, 66, 6.8, WHITE, tracking=3.0)
    draw_text(c, "Saturday  -  six stories that defined the day, from Kunar to Taipei.",
              48, 158, 1.9, NAVY_LIGHT, tracking=0.5)
    c.fill_rect(48, 200, W - 96, 3, GOLD)

    # ---- story grid: 2 columns x 3 rows -----------------------------------
    margin, gap = 40, 20
    col_w = (W - 2 * margin - gap) // 2
    row_h = 230
    top = 228
    warnings = []
    for idx, s in enumerate(STORIES):
        col = idx % 2
        row = idx // 2
        x = margin + col * (col_w + gap)
        y = top + row * (row_h + 13)
        color = STORY_COLORS[idx]

        # card + accent bar
        c.fill_rect(x, y, col_w, row_h, CARD)
        c.fill_rect(x, y, col_w, row_h, BORDER)  # placeholder, overdrawn below
        c.fill_rect(x + 1, y + 1, col_w - 2, row_h - 2, CARD)
        c.fill_rect(x, y, 10, row_h, color)

        inner_x = x + 26
        inner_w = col_w - 26 - 18

        # number chip + category tag
        c.fill_circle(inner_x + 13, y + 29, 13, color)
        draw_text(c, s["num"], inner_x + 13, y + 18, 1.6, WHITE, align="center")
        draw_text(c, s["tag"], inner_x + 34, y + 19, 1.6, color, tracking=1.0)

        # pictogram, top right
        draw_icon(c, s["icon"], x + col_w - 74, y + 8, color)

        # headline, up to 2 lines
        head_lines = wrap_text(s["headline"], 2.4, inner_w, tracking=0.5)
        if len(head_lines) > 2:
            warnings.append("%s: headline wraps to %d lines" % (s["tag"], len(head_lines)))
        hy = y + 56
        for line in head_lines[:2]:
            draw_text(c, line, inner_x, hy, 2.4, INK, tracking=0.5)
            hy += 30

        # summary, up to 3 lines
        body_lines = wrap_text(s["body"], 1.6, inner_w, tracking=0.3)
        if len(body_lines) > 3:
            warnings.append("%s: body wraps to %d lines" % (s["tag"], len(body_lines)))
        by = hy + 8
        for line in body_lines[:3]:
            draw_text(c, line, inner_x, by, 1.6, INK, tracking=0.3)
            by += 22

        # source line, pinned to the card bottom
        draw_text(c, "Source: " + s["source"], inner_x, y + row_h - 26, 1.4, GREY, tracking=0.3)

    # ---- footer ------------------------------------------------------------
    c.fill_rect(48, 952, W - 96, 2, BORDER)
    draw_text(c, "Sources: AP - Reuters - AFP - Anadolu - SPA - RFE/RL",
              48, 966, 1.5, GREY, tracking=0.3)
    draw_text(c, "make.fun - news-image-20261128", W - 48, 966, 1.5, GREY,
              tracking=0.3, align="right")
    return c, warnings


def output_path():
    if os.path.isdir("/output"):
        return "/output/entry.png"
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "entry.png")


def main():
    c, warnings = build_poster()
    data = encode_png(c)
    path = output_path()
    with open(path, "wb") as f:
        f.write(data)
    digest = hashlib.sha256(data).hexdigest()
    print("wrote %s" % path)
    print("size: %d bytes" % len(data))
    print("sha256: %s" % digest)
    print("dimensions: %dx%d" % (W, H))
    for w in warnings:
        print("WARNING: " + w)
    if len(data) > 1048576:
        print("ERROR: over the 1 MiB limit")
        return 1
    if warnings:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
