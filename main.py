#!/usr/bin/env python3
"""news-image-20261129: sum up Sunday 29 November 2026's world news in one image.

Draws a newspaper front page (1024x1024 PNG) with pure standard library:
a small built-in 5x7 bitmap font, a pixel canvas, and a hand-rolled PNG
encoder. No network, no randomness, no timestamps: the same bytes every run.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- font: 5x7
# Each glyph is 7 rows of 5 cells ('#' = ink, '.' = empty). All text is
# rendered in capitals, so only A-Z, 0-9 and common punctuation are needed.
FONT = {
    'A': (" .###. ", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".....", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".....", ".....", ".....", ".....", "....."),
    '-': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    '(': ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ')': (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    '/': ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    '%': ("#...#", "#..#.", "...#.", "..#..", ".#...", ".#..#", "#...#"),
    '!': (".#...", ".#...", ".#...", ".#...", ".#...", ".....", ".#..."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '&': (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    '+': (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    '=': (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
}
# Normalise: every glyph row must be exactly 5 chars (strip stray spaces).
FONT = {k: tuple(r.strip()[:5].ljust(5, '.') for r in v) for k, v in FONT.items()}

# ---------------------------------------------------------------- canvas
PAPER = (247, 243, 234)
INK = (26, 26, 26)
NAVY = (26, 42, 74)
RED = (178, 34, 34)
BLUE = (31, 93, 168)
TEAL = (15, 118, 110)
ORANGE = (214, 110, 24)
GOLD = (198, 148, 28)
GREY = (110, 110, 104)
LIGHT = (232, 226, 212)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            base = (yy * self.w + x) * 3
            self.px[base:base + w * 3] = bytes(c) * w

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.rect(x0 - t // 2, y0 - t // 2, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5)
            self.rect(cx - dx, yy, 2 * dx + 1, 1, c)

    def ring(self, cx, cy, r, c, t=2):
        for a in range(0, 360):
            import math
            x = int(cx + r * math.cos(math.radians(a)))
            y = int(cy + r * math.sin(math.radians(a)))
            self.rect(x - t // 2, y - t // 2, t, t, c)


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, s, x, y, scale, color):
    s = s.upper()
    cx = x
    for ch in s:
        g = FONT.get(ch, FONT['?'])
        for ry, row in enumerate(g):
            for rx, cell in enumerate(row):
                if cell == '#':
                    cv.rect(cx + rx * scale, y + ry * scale, scale, scale, color)
        cx += 6 * scale
    return cx


def wrap(s, scale, max_w):
    words, lines, cur = s.upper().split(), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_para(cv, s, x, y, scale, color, max_w, leading=4):
    for line in wrap(s, scale, max_w):
        draw_text(cv, line, x, y, scale, color)
        y += 7 * scale + leading
    return y


# ---------------------------------------------------------------- PNG encoder
def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    data = zlib.compress(bytes(raw), 9)

    def chunk(kind, payload):
        c = struct.pack(">I", len(payload)) + kind + payload
        return c + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", data) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- stories
# Events reported on Sunday 29 November 2026 (any time zone), as reported
# by major news services that day. Headlines are short; bodies are factual.
LEAD = {
    "kicker": "TAIWAN  -  LOCAL ELECTIONS",
    "headline": "TAIWAN VOTES",
    "sub": "FOR CHANGE",
    "body": ("The opposition KMT wins 11 of 22 mayor and county posts, "
             "beating the ruling DPP's 10. Voters also back restarting "
             "nuclear power: 62% yes in the referendum."),
}

CARDS = [
    {
        "kicker": "SPAIN  -  ELECTION DAY",
        "headline": "SPAIN VOTES TODAY",
        "body": ("Snap general election: 38.7 million voters choose "
                 "350 Congress seats, 176 for a majority. Polls open "
                 "09:00 to 20:00 CET."),
        "color": RED, "icon": "ballot",
    },
    {
        "kicker": "STRAIT OF HORMUZ",
        "headline": "TANKERS HIT MINES",
        "body": ("Iran's navy says two more tankers exploded and caught "
                 "fire after striking mines near Khasab port."),
        "color": ORANGE, "icon": "ship",
    },
    {
        "kicker": "AFGHANISTAN  -  KUNAR",
        "headline": "SCHOOL BLAST KILLS 10",
        "body": ("An explosion at a mining-explosives depot beside a "
                 "school in Asadabad kills 10 and wounds 110, most "
                 "of them children."),
        "color": TEAL, "icon": "school",
    },
    {
        "kicker": "CALIFORNIA  -  USA",
        "headline": "QUAKE RATTLES L.A.",
        "body": ("A magnitude 5.0 quake strikes off the California "
                 "coast; tremors are felt across Los Angeles. Smoke "
                 "is seen at Chevron's El Segundo refinery."),
        "color": BLUE, "icon": "quake",
    },
]

ALSO = [
    "DAVIS CUP: ALCARAZ LEADS SPAIN PAST BRITAIN 2-0 INTO THE FINAL",
    "ISRAEL: NETANYAHU OFFERS RIVAL EISENKOT FIRST TURN AS PM IN UNITY TALKS",
    "HACKERS BREACH U.S. AIR FORCE CLOUD ONE, REUTERS REPORTS",
    "MACY'S 100TH PARADE STEPS OFF AFTER FIRST-EVER STORM DELAY",
    "GAZA: FUNERALS FOR TWO MSF WORKERS KILLED OUTSIDE A CLINIC",
    "KARACHI: BUILDING COLLAPSE TOLL REACHES 11",
]


# ---------------------------------------------------------------- icons
def icon_ballot(cv, x, y, s, c):
    cv.rect(x, y + 14 * s, 30 * s, 16 * s, c)          # box
    cv.rect(x - 2 * s, y + 11 * s, 34 * s, 4 * s, c)   # lid
    cv.rect(x + 12 * s, y + 11 * s, 6 * s, 2 * s, PAPER)
    cv.line(x + 8 * s, y + 6 * s, x + 13 * s, y + 11 * s, RED, 2 * s)
    cv.line(x + 13 * s, y + 11 * s, x + 22 * s, y, RED, 2 * s)


def icon_ship(cv, x, y, s, c):
    cv.rect(x, y + 12 * s, 30 * s, 8 * s, c)           # hull
    cv.rect(x + 4 * s, y + 6 * s, 8 * s, 6 * s, c)     # bridge
    cv.rect(x + 16 * s, y + 4 * s, 4 * s, 8 * s, c)    # funnel
    cv.line(x + 2 * s, y + 24 * s, x + 10 * s, y + 20 * s, BLUE, s)
    cv.line(x + 10 * s, y + 20 * s, x + 18 * s, y + 24 * s, BLUE, s)
    cv.line(x + 18 * s, y + 24 * s, x + 26 * s, y + 20 * s, BLUE, s)
    cv.disc(x + 26 * s, y + 2 * s, 3 * s, ORANGE)      # blast


def icon_school(cv, x, y, s, c):
    cv.line(x + 15 * s, y, x + 30 * s, y + 10 * s, c, 2 * s)
    cv.line(x + 15 * s, y, x, y + 10 * s, c, 2 * s)
    cv.rect(x + 3 * s, y + 10 * s, 24 * s, 16 * s, c)
    cv.rect(x + 12 * s, y + 17 * s, 6 * s, 9 * s, PAPER)
    cv.rect(x + 6 * s, y + 13 * s, 4 * s, 4 * s, PAPER)
    cv.rect(x + 20 * s, y + 13 * s, 4 * s, 4 * s, PAPER)


def icon_quake(cv, x, y, s, c):
    cv.rect(x + 2 * s, y + 4 * s, 8 * s, 22 * s, c)
    cv.rect(x + 12 * s, y + 10 * s, 8 * s, 16 * s, c)
    cv.rect(x + 22 * s, y + 2 * s, 8 * s, 24 * s, c)
    cv.line(x, y + 28 * s, x + 8 * s, y + 23 * s, RED, 2 * s)
    cv.line(x + 8 * s, y + 23 * s, x + 15 * s, y + 28 * s, RED, 2 * s)
    cv.line(x + 15 * s, y + 28 * s, x + 23 * s, y + 23 * s, RED, 2 * s)
    cv.line(x + 23 * s, y + 23 * s, x + 30 * s, y + 28 * s, RED, 2 * s)


ICONS = {"ballot": icon_ballot, "ship": icon_ship,
         "school": icon_school, "quake": icon_quake}


# ---------------------------------------------------------------- layout
def draw_page(cv):
    mx = 28  # margin
    # --- masthead ---
    cv.rect(mx, 24, W - 2 * mx, 118, NAVY)
    title = "THE WORLD IN ONE DAY"
    draw_text(cv, title, mx + (W - 2 * mx - text_w(title, 6)) // 2, 38, 6, PAPER)
    date = "SUNDAY, 29 NOVEMBER 2026"
    draw_text(cv, date, mx + (W - 2 * mx - text_w(date, 3)) // 2, 96, 3, GOLD)
    cv.hline(mx, 150, W - 2 * mx, RED, 4)

    # --- lead story: Taiwan ---
    y = 168
    draw_text(cv, LEAD["kicker"], mx, y, 2, RED)
    y += 26
    draw_text(cv, LEAD["headline"], mx, y, 5, INK)
    draw_text(cv, LEAD["sub"], mx, y + 46, 5, INK)
    y += 100
    draw_para(cv, LEAD["body"], mx, y, 2, INK, 600, leading=5)
    # ballot-box art on the right
    icon_ballot(cv, 700, 210, 4, BLUE)
    draw_text(cv, "11 - 10", 700, 340, 3, INK)
    draw_text(cv, "KMT - DPP SEATS", 700, 368, 2, GREY)
    cv.hline(mx, 408, W - 2 * mx, INK, 3)

    # --- four story cards, 2 x 2 ---
    cw, chh = (W - 2 * mx - 24) // 2, 196
    cy0 = 428
    for i, card in enumerate(CARDS):
        cx = mx + (i % 2) * (cw + 24)
        cy = cy0 + (i // 2) * (chh + 16)
        cv.rect(cx, cy, cw, chh, (255, 255, 255))
        cv.rect(cx, cy, cw, 5, card["color"])
        draw_text(cv, card["kicker"], cx + 14, cy + 16, 2, card["color"])
        draw_text(cv, card["headline"], cx + 14, cy + 42, 3, INK)
        draw_para(cv, card["body"], cx + 14, cy + 84, 2, INK, cw - 150, leading=4)
        ICONS[card["icon"]](cv, cx + cw - 132, cy + 96, 3, card["color"])
    cv.hline(mx, 852, W - 2 * mx, INK, 3)

    # --- also today ---
    y = 868
    draw_text(cv, "ALSO TODAY", mx, y, 2, RED)
    y += 28
    col_w = (W - 2 * mx - 24) // 2
    for i, item in enumerate(ALSO):
        ix = mx + (i % 2) * (col_w + 24)
        iy = y + (i // 2) * 30
        cv.disc(ix + 4, iy + 6, 3, RED)
        draw_text(cv, item, ix + 16, iy, 1, INK) if text_w(item, 1) <= col_w - 16 \
            else draw_para(cv, item, ix + 16, iy, 1, INK, col_w - 16, leading=2)
    # --- footer ---
    cv.hline(mx, 976, W - 2 * mx, GREY, 2)
    draw_text(cv, "ALL EVENTS REPORTED ON 29 NOVEMBER 2026 - ONE DAY'S WORLD NEWS",
              mx, 990, 1, GREY)


# ---------------------------------------------------------------- main
def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = Canvas(W, H, PAPER)
    draw_page(cv)
    data = png_bytes(cv)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
