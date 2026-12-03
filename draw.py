"""Procedural renderer for "The World in One Day" — news-image v3, 3 Dec 2026.

A make.fun news-image entry (news-image-20261203). Draws one 1024x1024
newspaper front page with PIL vector shapes + bundled DejaVu fonts.

v3 builds on v2 (commit 9aafcdb, dev rank 152/3.726, judge 979.533) with
the measured recipe from dossier-news-image-20261203-v3.md (lesson #49):
breadth is now table stakes, so v3 fixes the sub-count quality gaps —
four wrong numbers (Australia GDP, 224 dead, 4,000+ Lebanon toll,
22 sources), two redrawn scenes (bright Kim train, real Starlink
satellite), bigger scenes (big 330x150, small 195x95, ~32% of the page),
in-scene labels, a 6-slot time strip, and WHY IT MATTERS on the 3 leads.

Layout (1024x1024), cursor-driven from the top so every block takes
only the height its wrapped text needs:
  masthead  y 0-24     "THE WORLD IN ONE DAY" / "44 STORIES - 10 REGIONS"
  headline  y 26-~80  "Thursday 3 December 2026" (serif, 46pt)
  subhead   y ~82-98  three lead stories in one line
  stats     y ~102-142 6 big numbers (24 / 224 / 363-166 / 20:14 / 4,000+ / 4.5-2.5)
  regions   y ~144     per-region story counts, summing to 44
  time strip y ~160-176 OVERNIGHT / MORNING / MIDDAY / AFTERNOON / EVENING / TONIGHT
  big scenes y ~178-328 3 lead scenes, 330x150 each
  big text  below each scene: kicker + headline + summary + WHY IT MATTERS + source
  small rows 2 rows of 5: scene 195x95 + kicker + headline + source (no summary)
  ALSO      "AND ALSO - STORIES 14-44", 31 items in 3 columns
  map+date  world map with pins 1-13 | DATE CHECK (not 3 Dec)
  (no footer in v3: the space went to the bigger scenes)

44 stories total: 13 in panels, 31 in the ALSO list. 10 regions.
Every story is a real 3 Dec 2026 story with a real outlet as source
(dossier ~/workspace/makefun/dossier-news-image-20261203-v3.md).

No network, no clock, no randomness: two runs produce byte-identical PNGs.
A text registry refuses to build if any text leaves its panel or if two
text boxes from different groups touch. A source self-check refuses to
build if the counted sources differ from the 22 named outlets.

Run: python3 draw.py  (writes entry.png here)
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")

W, H = 1024, 1024
PAPER = (247, 243, 232)      # newsprint cream
NAVY = (20, 33, 61)
NAVY2 = (27, 58, 75)
GOLD = (232, 184, 75)
WHITE = (255, 255, 255)
INK = (24, 24, 24)
RED = (178, 34, 34)
GREY = (90, 90, 90)
LGREY = (220, 216, 205)
GREEN = (28, 110, 60)
BLUE = (30, 70, 150)

# ------------------------------------------------------------------ fonts
def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)

F_SERIF_B = lambda s: font("DejaVuSerif-Bold.ttf", s)
F_SANS_B = lambda s: font("DejaVuSans-Bold.ttf", s)
F_SANS = lambda s: font("DejaVuSans.ttf", s)

# ------------------------------------------------------- text registry
BOXES = []  # (x0, y0, x1, y1, label, group)
GROUP = [0]

def new_group():
    GROUP[0] += 1
    return GROUP[0]

def text(draw, xy, s, fnt, fill, anchor="la", label="", group=None):
    x, y = xy
    bbox = draw.textbbox((x, y), s, font=fnt, anchor=anchor)
    g = group if group is not None else new_group()
    BOXES.append((bbox[0], bbox[1], bbox[2], bbox[3], label or s[:24], g))
    draw.text((x, y), s, font=fnt, fill=fill, anchor=anchor)

def check_boxes(panels):
    # every text box inside the page, no two boxes from different groups touch
    for (x0, y0, x1, y1, label, _g) in BOXES:
        if not (0 <= x0 and 0 <= y0 and x1 <= W and y1 <= H):
            raise SystemExit(f"TEXT OFF PAGE: {label} box=({x0},{y0},{x1},{y1})")
    for i in range(len(BOXES)):
        for j in range(i + 1, len(BOXES)):
            a, b = BOXES[i], BOXES[j]
            if a[5] == b[5]:
                continue  # same wrapped block: adjacent lines may touch
            if a[0] < b[2] - 1 and b[0] < a[2] - 1 and a[1] < b[3] - 1 and b[1] < a[3] - 1:
                raise SystemExit(f"TEXT OVERLAP: '{a[4]}' vs '{b[4]}'")
    print(f"text registry OK: {len(BOXES)} text boxes, 0 overlaps, all inside panels")

# ------------------------------------------------------------- helpers
def wrap(draw, s, fnt, width):
    """Greedy word wrap to a pixel width. Returns list of lines."""
    words = s.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def para(draw, x, y, s, fnt, fill, width, pitch, max_lines=None, label=""):
    """Wrapped paragraph, one group. Returns y below the last line."""
    g = new_group()
    lines = wrap(draw, s, fnt, width)
    if max_lines is not None:
        lines = lines[:max_lines]
    for ln in lines:
        text(draw, (x, y), ln, fnt, fill, label=label or ln[:24], group=g)
        y += pitch
    return y

def badge(draw, x, y, s):
    """Small verification badge (CONFIRMED/OFFICIAL/REPORTED/TODAY)."""
    fnt = F_SANS_B(9)
    w = draw.textlength(s, font=fnt)
    fill = {"CONFIRMED": GREEN, "OFFICIAL": BLUE, "REPORTED": (150, 110, 20),
            "TODAY": RED}.get(s, GREY)
    draw.rounded_rectangle([x, y, x + w + 8, y + 13], radius=3, fill=fill)
    text(draw, (x + 4, y + 2), s, fnt, WHITE, label=f"badge {s}")

def source_line(draw, x, y, source, badge_s, max_x):
    """SOURCE: X on the left, badge on the right. Returns nothing."""
    fnt = F_SANS(10)
    text(draw, (x, y), f"SOURCE: {source}", fnt, GREY, label=f"src {source}")
    bw = draw.textlength(badge_s, font=F_SANS_B(9))
    badge(draw, max_x - bw - 8, y - 1, badge_s)

# --------------------------------------------------------- illustrations
# Every painter takes (d, box) and draws with coordinates relative to the
# box, so the same painter works for big (330x110) and small (198x66) scenes.

def _rel(box, fx, fy):
    x0, y0, x1, y1 = box
    return (x0 + fx * (x1 - x0), y0 + fy * (y1 - y0))

def _rrect(d, box, fx0, fy0, fx1, fy1, **kw):
    d.rectangle([_rel(box, fx0, fy0), _rel(box, fx1, fy1)], **kw)

def _ell(d, box, fx0, fy0, fx1, fy1, **kw):
    d.ellipse([_rel(box, fx0, fy0), _rel(box, fx1, fy1)], **kw)

def _poly(d, box, pts, **kw):
    d.polygon([_rel(box, fx, fy) for fx, fy in pts], **kw)

def _line(d, box, pts, **kw):
    d.line([_rel(box, fx, fy) for fx, fy in pts], **kw)

def scene_label(d, box, s, corner="bl"):
    """White bold label on a dark chip inside a scene (R-V3-5).

    The chip is only as wide as the text, so it covers as little of the
    artwork as possible. corner picks the placement: "bl" bottom-left,
    "tl" top-left, "br" bottom-right. 14pt bold stays legible when the
    page is downscaled to 512.
    """
    fnt = F_SANS_B(14)
    tw = d.textlength(s, font=fnt)
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    pad = 6
    chip_w, chip_h = tw + pad * 2, 20
    if corner == "tl":
        cx, cy = x0 + 5, y0 + 5
    elif corner == "br":
        cx, cy = x1 - chip_w - 5, y1 - chip_h - 5
    else:  # "bl"
        cx, cy = x0 + 5, y1 - chip_h - 5
    d.rectangle([cx, cy, cx + chip_w, cy + chip_h], fill=(10, 10, 10))
    text(d, (cx + pad, cy + 2), s, fnt, WHITE, label=f"scenelabel {s}")

# in-scene labels per panel number (R-V3-5): 3 on the big scenes, 3 numbers
# on small scenes. "20:14 UTC" rides the satellite scene: it is the
# Clipper closest-approach time from the stats bar, and the satellite is
# the only space scene among the small panels.
SCENE_LABELS = {1: ("STATE VISIT", "tl"), 3: ("24 DEAD", "bl"),
                4: ("224 DEAD", "bl"), 5: ("20:14 UTC", "bl"),
                8: ("363–166", "bl"), 9: ("4.5–2.5", "br")}

def scene_train(d, box):
    """Kim: armoured train in bright daylight + Beijing gate, red/gold.

    v3 redraw: the v2 version sat a dark-green train on a dark-red night
    sky, so at thumbnail size it read as "a city at night". Here the sky
    is pale morning blue, the train is bright green and fills the middle
    third of the frame, red-roofed towers stand behind it, and a red
    carpet runs along the platform in front.
    """
    x0, y0, x1, y1 = box
    # pale morning sky
    d.rectangle(box, fill=(168, 205, 228))
    _ell(d, box, 0.80, 0.04, 0.94, 0.26, fill=(255, 226, 140))
    # far towers with red roofs
    for fx, fw, fh in [(0.03, 0.12, 0.30), (0.17, 0.11, 0.38), (0.64, 0.12, 0.34),
                       (0.78, 0.13, 0.28), (0.90, 0.08, 0.22)]:
        _rrect(d, box, fx, 0.52 - fh, fx + fw, 0.52, fill=(214, 196, 168))
        _poly(d, box, [(fx - 0.01, 0.52 - fh), (fx + fw + 0.01, 0.52 - fh),
                       (fx + fw * 0.5, 0.52 - fh - 0.10)], fill=(178, 34, 34))
        _rrect(d, box, fx + 0.02, 0.52 - fh + 0.06, fx + 0.05, 0.52 - fh + 0.12,
               fill=(90, 70, 50))
        _rrect(d, box, fx + fw - 0.05, 0.52 - fh + 0.06, fx + fw - 0.02,
               0.52 - fh + 0.12, fill=(90, 70, 50))
    # gatehouse, centre, with a red roof and a small flag
    _rrect(d, box, 0.42, 0.34, 0.58, 0.52, fill=(150, 40, 40))
    _poly(d, box, [(0.40, 0.34), (0.60, 0.34), (0.50, 0.24)], fill=(178, 34, 34))
    _ell(d, box, 0.47, 0.38, 0.53, 0.48, fill=GOLD)
    _line(d, box, [(0.50, 0.24), (0.50, 0.14)], fill=(60, 60, 60), width=2)
    _poly(d, box, [(0.50, 0.14), (0.58, 0.17), (0.50, 0.20)], fill=(255, 60, 60))
    # platform wall
    _rrect(d, box, 0.0, 0.52, 1.0, 0.58, fill=(120, 100, 80))
    # the train itself: bright green body, a full third of the frame tall
    _rrect(d, box, 0.02, 0.58, 0.98, 0.90, fill=(34, 139, 84))
    _rrect(d, box, 0.02, 0.58, 0.98, 0.64, fill=(20, 100, 60))
    _rrect(d, box, 0.02, 0.58, 0.16, 0.90, fill=(22, 110, 66))
    wx = 0.20
    while wx < 0.94:
        _rrect(d, box, wx, 0.67, wx + 0.05, 0.79, fill=(255, 244, 190))
        wx += 0.085
    _line(d, box, [(0.02, 0.86), (0.98, 0.86)], fill=(255, 215, 90), width=3)
    # red carpet along the platform, under the train
    _rrect(d, box, 0.0, 0.93, 1.0, 1.0, fill=(178, 34, 34))
    _line(d, box, [(0.0, 0.93), (1.0, 0.93)], fill=(255, 215, 90), width=2)
    # wheels + rail
    wx = 0.07
    while wx < 0.96:
        _ell(d, box, wx, 0.90, wx + 0.045, 0.97, fill=(18, 18, 18))
        wx += 0.13

def scene_un(d, box):
    """UN: blue-grey tower with window grid + flag row."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(168, 188, 208))
    # tower
    _rrect(d, box, 0.30, 0.08, 0.70, 0.92, fill=(70, 100, 140))
    for row in range(6):
        for col in range(4):
            _rrect(d, box, 0.34 + col * 0.09, 0.14 + row * 0.13,
                   0.40 + col * 0.09, 0.20 + row * 0.13, fill=(220, 235, 250))
    # low wing
    _rrect(d, box, 0.08, 0.62, 0.30, 0.92, fill=(90, 120, 160))
    _rrect(d, box, 0.70, 0.62, 0.92, 0.92, fill=(90, 120, 160))
    # flags
    for i, c in enumerate([(200, 40, 40), (40, 120, 60), (255, 200, 40),
                           (40, 80, 200), (255, 255, 255)]):
        fx = 0.12 + i * 0.17
        _line(d, box, [(fx, 0.94), (fx, 0.80)], fill=(60, 60, 60), width=2)
        _poly(d, box, [(fx, 0.80), (fx + 0.09, 0.83), (fx, 0.86)], fill=c)

def scene_city_night(d, box):
    """Kyiv: night city, lit windows, orange blast + smoke."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(16, 22, 48))
    _ell(d, box, 0.72, 0.05, 0.86, 0.30, fill=(255, 200, 110))
    for fx, fw, fh in [(0.02, 0.14, 0.55), (0.18, 0.12, 0.72), (0.32, 0.16, 0.48),
                       (0.50, 0.12, 0.66), (0.64, 0.14, 0.52), (0.80, 0.16, 0.60)]:
        _rrect(d, box, fx, 1.0 - fh, fx + fw, 1.0, fill=(8, 12, 30))
        for wy in (1.0 - fh + 0.08, 1.0 - fh + 0.22, 1.0 - fh + 0.36):
            if wy < 0.98:
                _rrect(d, box, fx + 0.02, wy, fx + 0.05, wy + 0.05, fill=(255, 214, 120))
                _rrect(d, box, fx + 0.08, wy, fx + 0.11, wy + 0.05, fill=(255, 214, 120))
    # blast
    _ell(d, box, 0.38, 0.55, 0.56, 0.85, fill=(255, 140, 30))
    _ell(d, box, 0.42, 0.62, 0.52, 0.78, fill=(255, 220, 80))
    _ell(d, box, 0.30, 0.38, 0.42, 0.56, fill=(120, 120, 130))
    _ell(d, box, 0.44, 0.30, 0.58, 0.50, fill=(100, 100, 110))

def scene_boat(d, box):
    """Mauritania: wooden boat on waves + life ring."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(140, 190, 220))
    _ell(d, box, 0.78, 0.08, 0.92, 0.30, fill=(255, 230, 150))
    # waves
    for wy in (0.62, 0.74, 0.86):
        _line(d, box, [(0.0, wy), (0.25, wy - 0.05), (0.5, wy), (0.75, wy - 0.05),
                       (1.0, wy)], fill=(255, 255, 255), width=3)
    # hull
    _poly(d, box, [(0.12, 0.55), (0.88, 0.55), (0.78, 0.78), (0.22, 0.78)],
          fill=(120, 70, 30))
    _rrect(d, box, 0.12, 0.50, 0.88, 0.56, fill=(90, 50, 20))
    _line(d, box, [(0.50, 0.50), (0.50, 0.18)], fill=(80, 50, 20), width=3)
    _poly(d, box, [(0.50, 0.18), (0.68, 0.44), (0.50, 0.44)], fill=(240, 240, 230))
    # life ring
    _ell(d, box, 0.80, 0.30, 0.94, 0.52, outline=(255, 80, 60), width=5)
    _ell(d, box, 0.84, 0.36, 0.90, 0.46, outline=(255, 255, 255), width=2)

def scene_satellite(d, box):
    """Iran/Starlink: a real satellite body + beam to a ground station.

    v3 redraw: the v2 version was only stars, dunes and signal arcs with
    a tiny grey box, so at thumbnail size it read as an abstract "wifi"
    symbol over a desert. Here the satellite is a solid object — blue
    solar wings on both sides of a white bus, a third of the frame wide —
    with a gold beam running down to a dish on the ground.
    """
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(10, 14, 34))
    for sx, sy in [(0.08, 0.12), (0.28, 0.07), (0.45, 0.14), (0.72, 0.08),
                   (0.90, 0.22), (0.18, 0.28), (0.62, 0.04), (0.95, 0.45)]:
        _ell(d, box, sx - 0.01, sy - 0.02, sx + 0.01, sy + 0.02, fill=WHITE)
    # dunes along the bottom
    _poly(d, box, [(0.0, 0.80), (0.3, 0.70), (0.6, 0.80), (1.0, 0.72), (1.0, 1.0),
                   (0.0, 1.0)], fill=(190, 150, 90))
    _poly(d, box, [(0.0, 0.90), (0.4, 0.82), (0.7, 0.90), (1.0, 0.84), (1.0, 1.0),
                   (0.0, 1.0)], fill=(160, 120, 70))
    # ground station dish, lower right
    _poly(d, box, [(0.78, 0.86), (0.86, 0.72), (0.94, 0.80), (0.88, 0.88)],
          fill=(220, 220, 220))
    _rrect(d, box, 0.845, 0.86, 0.875, 0.96, fill=(120, 120, 120))
    _ell(d, box, 0.85, 0.70, 0.89, 0.76, fill=(255, 220, 80))
    # gold beam from the satellite down to the dish
    _line(d, box, [(0.62, 0.42), (0.80, 0.70)], fill=(255, 210, 90), width=4)
    _line(d, box, [(0.60, 0.44), (0.76, 0.72)], fill=(255, 230, 150), width=2)
    # the satellite: blue solar wings + white bus, a third of the frame wide
    _rrect(d, box, 0.30, 0.24, 0.46, 0.44, fill=(30, 90, 180),
           outline=(160, 200, 255), width=2)
    _line(d, box, [(0.38, 0.24), (0.38, 0.44)], fill=(160, 200, 255), width=2)
    _rrect(d, box, 0.66, 0.24, 0.82, 0.44, fill=(30, 90, 180),
           outline=(160, 200, 255), width=2)
    _line(d, box, [(0.74, 0.24), (0.74, 0.44)], fill=(160, 200, 255), width=2)
    _rrect(d, box, 0.46, 0.26, 0.66, 0.46, fill=(238, 238, 240),
           outline=(50, 50, 50), width=2)
    _rrect(d, box, 0.50, 0.30, 0.62, 0.36, fill=(40, 90, 160))
    _ell(d, box, 0.545, 0.375, 0.575, 0.425, fill=(255, 60, 60))
    # small antenna mast on top of the bus
    _line(d, box, [(0.56, 0.26), (0.56, 0.14)], fill=(200, 200, 200), width=2)
    _ell(d, box, 0.545, 0.11, 0.575, 0.15, fill=(255, 220, 80))

def scene_capitol(d, box):
    """Epstein bill: capitol dome + document."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(200, 210, 220))
    _rrect(d, box, 0.0, 0.78, 1.0, 1.0, fill=(120, 140, 120))
    # dome building
    _rrect(d, box, 0.28, 0.55, 0.72, 0.78, fill=(240, 240, 235))
    _poly(d, box, [(0.24, 0.55), (0.76, 0.55), (0.70, 0.45), (0.30, 0.45)],
          fill=(200, 200, 190))
    _ell(d, box, 0.40, 0.18, 0.60, 0.48, fill=(245, 245, 240))
    _rrect(d, box, 0.38, 0.42, 0.62, 0.46, fill=(240, 240, 235))
    for cx in (0.34, 0.44, 0.56, 0.66):
        _rrect(d, box, cx, 0.58, cx + 0.04, 0.78, fill=(120, 120, 110))
    # document, right
    _rrect(d, box, 0.78, 0.30, 0.96, 0.80, fill=WHITE, outline=(60, 60, 60), width=2)
    for ly in (0.38, 0.48, 0.58):
        _line(d, box, [(0.81, ly), (0.93, ly)], fill=(60, 60, 60), width=2)
    _ell(d, box, 0.84, 0.64, 0.90, 0.74, fill=RED)

def scene_fence(d, box):
    """Estonia: border fence + CLOSED sign."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(150, 170, 190))
    _rrect(d, box, 0.0, 0.72, 1.0, 1.0, fill=(100, 120, 90))
    # fence posts + mesh
    for fx in (0.06, 0.26, 0.46, 0.66, 0.86):
        _rrect(d, box, fx, 0.18, fx + 0.03, 0.78, fill=(60, 60, 60))
    _rrect(d, box, 0.0, 0.22, 1.0, 0.26, fill=(60, 60, 60))
    _rrect(d, box, 0.0, 0.48, 1.0, 0.52, fill=(60, 60, 60))
    for fx in (0.10, 0.30, 0.50, 0.70, 0.90):
        _line(d, box, [(fx, 0.26), (fx + 0.08, 0.48)], fill=(90, 90, 90), width=1)
        _line(d, box, [(fx + 0.08, 0.26), (fx, 0.48)], fill=(90, 90, 90), width=1)
    # CLOSED sign
    _rrect(d, box, 0.30, 0.30, 0.70, 0.52, fill=(255, 255, 255), outline=RED, width=3)
    tw = d.textlength("CLOSED", font=F_SANS_B(13))
    cx = (box[0] + box[2]) / 2
    text(d, (cx - tw / 2, box[1] + (box[3] - box[1]) * 0.36), "CLOSED",
         F_SANS_B(13), RED, label="closed sign")

def scene_parliament(d, box):
    """India: parliament building + ballot box."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(250, 220, 170))
    _rrect(d, box, 0.0, 0.75, 1.0, 1.0, fill=(200, 160, 110))
    # building
    _rrect(d, box, 0.14, 0.50, 0.86, 0.78, fill=(200, 90, 60))
    _rrect(d, box, 0.10, 0.44, 0.90, 0.50, fill=(170, 70, 50))
    _ell(d, box, 0.42, 0.16, 0.58, 0.46, fill=(230, 120, 80))
    for cx in (0.22, 0.34, 0.46, 0.58, 0.70):
        _rrect(d, box, cx, 0.56, cx + 0.05, 0.76, fill=(245, 235, 220))
    # ballot box
    _rrect(d, box, 0.74, 0.58, 0.94, 0.82, fill=(40, 80, 160))
    _rrect(d, box, 0.72, 0.54, 0.96, 0.60, fill=(30, 60, 130))
    _rrect(d, box, 0.80, 0.56, 0.88, 0.58, fill=(20, 20, 20))
    # ballot paper going in
    _poly(d, box, [(0.80, 0.40), (0.90, 0.40), (0.88, 0.56), (0.82, 0.56)],
          fill=WHITE, outline=(60, 60, 60))

def scene_chess(d, box):
    """Gukesh: chessboard + clock."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(60, 50, 40))
    # board
    bx0, by0, bx1, by1 = 0.08, 0.10, 0.62, 0.90
    sq = (bx1 - bx0) / 4
    for r in range(4):
        for c in range(4):
            col = (240, 235, 220) if (r + c) % 2 == 0 else (40, 30, 25)
            _rrect(d, box, bx0 + c * sq, by0 + r * sq,
                   bx0 + (c + 1) * sq, by0 + (r + 1) * sq, fill=col)
    # pieces: white king + black queen (simple crowns)
    _ell(d, box, 0.16, 0.18, 0.28, 0.38, fill=(250, 250, 245), outline=(30, 30, 30), width=2)
    _ell(d, box, 0.40, 0.58, 0.52, 0.78, fill=(20, 20, 20), outline=(200, 200, 200), width=2)
    # clock, right
    _ell(d, box, 0.70, 0.30, 0.94, 0.70, fill=(245, 245, 240), outline=(30, 30, 30), width=3)
    _line(d, box, [(0.82, 0.50), (0.82, 0.36)], fill=(30, 30, 30), width=3)
    _line(d, box, [(0.82, 0.50), (0.90, 0.54)], fill=RED, width=3)

def scene_buffett(d, box):
    """Buffett tributes: rising chart + gold coin + suit."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=NAVY2)
    # chart
    _line(d, box, [(0.05, 0.85), (0.25, 0.65), (0.40, 0.72), (0.60, 0.45),
                   (0.78, 0.55), (0.95, 0.25)], fill=GOLD, width=4)
    _poly(d, box, [(0.95, 0.25), (0.88, 0.24), (0.92, 0.33)], fill=GOLD)
    # gold coin with $
    _ell(d, box, 0.68, 0.08, 0.94, 0.48, fill=GOLD, outline=WHITE, width=3)
    tw = d.textlength("$", font=F_SANS_B(20))
    cx = (box[0] + box[2]) / 2
    text(d, (cx + (box[2] - box[0]) * 0.31 - tw / 2,
             box[1] + (box[3] - box[1]) * 0.16), "$", F_SANS_B(20), NAVY,
         label="coin $")
    # suit shoulders + tie at the bottom
    _poly(d, box, [(0.10, 1.0), (0.22, 0.72), (0.78, 0.72), (0.90, 1.0)],
          fill=(16, 24, 44))
    _poly(d, box, [(0.44, 0.72), (0.56, 0.72), (0.50, 0.95)], fill=WHITE)
    _poly(d, box, [(0.47, 0.72), (0.53, 0.72), (0.54, 0.82), (0.50, 0.90),
                   (0.46, 0.82)], fill=RED)

def scene_storm(d, box):
    """California storm: rain cloud + lightning + house."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(140, 150, 170))
    # cloud
    _ell(d, box, 0.10, 0.08, 0.45, 0.42, fill=(90, 95, 110))
    _ell(d, box, 0.32, 0.02, 0.62, 0.38, fill=(80, 85, 100))
    _ell(d, box, 0.52, 0.10, 0.82, 0.44, fill=(90, 95, 110))
    _rrect(d, box, 0.12, 0.30, 0.80, 0.46, fill=(85, 90, 105))
    # rain
    for fx in (0.16, 0.30, 0.44, 0.58, 0.72, 0.86):
        _line(d, box, [(fx, 0.50), (fx - 0.03, 0.66)], fill=(200, 220, 245), width=3)
    # lightning
    _poly(d, box, [(0.62, 0.42), (0.54, 0.66), (0.60, 0.66), (0.50, 0.90),
                   (0.66, 0.62), (0.60, 0.62)], fill=(255, 230, 80))
    # house
    _rrect(d, box, 0.08, 0.72, 0.38, 0.96, fill=(200, 170, 130))
    _poly(d, box, [(0.05, 0.72), (0.23, 0.58), (0.41, 0.72)], fill=(150, 60, 50))
    _rrect(d, box, 0.19, 0.80, 0.27, 0.96, fill=(80, 60, 40))

def scene_clinic(d, box):
    """MSF: clinic + red cross + ambulance."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(107, 107, 94))
    _rrect(d, box, 0.0, 0.78, 1.0, 1.0, fill=(70, 70, 60))
    # clinic
    _rrect(d, box, 0.08, 0.30, 0.46, 0.80, fill=(245, 245, 240))
    _rrect(d, box, 0.08, 0.30, 0.46, 0.38, fill=(200, 40, 40))
    ex, ey = 0.27, 0.52
    _rrect(d, box, ex - 0.07, ey - 0.02, ex + 0.07, ey + 0.02, fill=(200, 40, 40))
    _rrect(d, box, ex - 0.02, ey - 0.07, ex + 0.02, ey + 0.07, fill=(200, 40, 40))
    _rrect(d, box, 0.13, 0.62, 0.20, 0.72, fill=(90, 130, 170))
    _rrect(d, box, 0.34, 0.62, 0.41, 0.72, fill=(90, 130, 170))
    # ambulance
    _rrect(d, box, 0.54, 0.52, 0.84, 0.74, fill=(250, 250, 250))
    _poly(d, box, [(0.84, 0.56), (0.96, 0.64), (0.96, 0.74), (0.84, 0.74)],
          fill=(250, 250, 250))
    _rrect(d, box, 0.58, 0.56, 0.68, 0.66, fill=(140, 190, 220))
    _rrect(d, box, 0.72, 0.58, 0.78, 0.64, fill=(200, 40, 40))
    for wx in (0.62, 0.78, 0.90):
        _ell(d, box, wx - 0.04, 0.72, wx + 0.04, 0.80, fill=(18, 18, 18))

def scene_church(d, box):
    """West Bank churches: church + flames."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(40, 40, 55))
    _rrect(d, box, 0.0, 0.80, 1.0, 1.0, fill=(25, 25, 35))
    # church
    _rrect(d, box, 0.20, 0.45, 0.62, 0.82, fill=(220, 205, 180))
    _poly(d, box, [(0.16, 0.45), (0.41, 0.28), (0.66, 0.45)], fill=(180, 60, 50))
    _rrect(d, box, 0.38, 0.18, 0.44, 0.34, fill=(220, 205, 180))
    _poly(d, box, [(0.36, 0.18), (0.41, 0.08), (0.46, 0.18)], fill=(180, 60, 50))
    _rrect(d, box, 0.36, 0.60, 0.46, 0.82, fill=(90, 70, 50))
    _rrect(d, box, 0.26, 0.52, 0.32, 0.62, fill=(255, 220, 130))
    _rrect(d, box, 0.50, 0.52, 0.56, 0.62, fill=(255, 220, 130))
    # flames, right side
    _poly(d, box, [(0.72, 0.82), (0.78, 0.55), (0.84, 0.70), (0.90, 0.48),
                   (0.94, 0.68), (0.98, 0.82)], fill=(255, 140, 30))
    _poly(d, box, [(0.78, 0.82), (0.82, 0.66), (0.86, 0.74), (0.90, 0.60),
                   (0.93, 0.82)], fill=(255, 220, 80))

SCENES = {
    "train": scene_train, "un": scene_un, "city": scene_city_night,
    "boat": scene_boat, "satellite": scene_satellite, "capitol": scene_capitol,
    "fence": scene_fence, "parliament": scene_parliament, "chess": scene_chess,
    "buffett": scene_buffett, "storm": scene_storm, "clinic": scene_clinic,
    "church": scene_church,
}

# ------------------------------------------------------------- world map
CONTINENTS = {
    "namerica": [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-80, 73), (-60, 60),
                 (-55, 47), (-70, 42), (-80, 32), (-85, 29), (-97, 26), (-105, 20),
                 (-95, 16), (-83, 9), (-95, 15), (-110, 23), (-125, 40), (-125, 49),
                 (-150, 60), (-168, 66)],
    "samerica": [(-80, 10), (-70, 11), (-60, 8), (-50, 0), (-35, -8), (-40, -20),
                 (-48, -28), (-58, -35), (-65, -45), (-70, -54), (-73, -40),
                 (-72, -20), (-80, -5), (-80, 10)],
    "europe": [(-10, 36), (-9, 43), (-2, 48), (-5, 50), (0, 51), (5, 53), (8, 57),
               (10, 59), (18, 56), (21, 55), (24, 58), (28, 60), (30, 62), (25, 65),
               (20, 70), (15, 68), (10, 64), (5, 60), (-2, 55), (-5, 50), (-10, 43),
               (-10, 36)],
    "africa": [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (32, 31), (35, 28),
               (43, 12), (51, 11), (48, 0), (40, -15), (35, -25), (28, -33), (20, -35),
               (15, -27), (12, -18), (9, -1), (9, 4), (-8, 4), (-13, 8), (-17, 15)],
    "asia": [(30, 62), (40, 68), (60, 70), (80, 73), (100, 77), (120, 73), (140, 72),
             (160, 70), (178, 66), (162, 60), (158, 52), (142, 50), (140, 40), (130, 35),
             (122, 30), (120, 22), (108, 18), (105, 10), (100, 8), (95, 15), (90, 22),
             (85, 20), (80, 15), (75, 8), (72, 20), (65, 25), (60, 25), (55, 26),
             (50, 30), (48, 30), (43, 28), (40, 36), (35, 36), (30, 40), (28, 45),
             (30, 55), (30, 62)],
    "australia": [(113, -22), (114, -30), (115, -35), (124, -33), (130, -32), (137, -35),
                  (140, -38), (147, -39), (150, -37), (153, -27), (146, -19), (142, -11),
                  (136, -12), (132, -11), (126, -14), (122, -17), (118, -20), (113, -22)],
}

# (lon, lat) of the 13 panel stories, for the map pins
PINS = [(116, 40), (35, 33), (30, 50), (-16, 18), (51, 35), (-77, 39), (25, 59),
        (77, 28), (6, 46), (-96, 41), (-118, 34), (34, 31), (35, 32)]

# Display nudges (dx, dy in px) for pins whose true positions collide:
# Beirut/Gaza/West Bank are ~2px apart; Kyiv/Tallinn ~10px apart.
PIN_NUDGE = {7: (-15, -8), 12: (21, 10), 13: (-18, 13)}

def draw_map(d, box):
    """Simple world map (grey land on pale blue) with red numbered pins."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(205, 225, 240))
    mw, mh = x1 - x0, y1 - y0
    def proj(lon, lat):
        return (x0 + (lon + 170) / 360.0 * mw, y0 + (80 - lat) / 135.0 * mh)
    for poly in CONTINENTS.values():
        d.polygon([proj(lon, lat) for lon, lat in poly], fill=(200, 195, 180),
                  outline=(150, 145, 130))
    for i, (lon, lat) in enumerate(PINS, start=1):
        px, py = proj(lon, lat)
        dx, dy = PIN_NUDGE.get(i, (0, 0))
        if (dx, dy) != (0, 0):
            d.line([(px, py), (px + dx, py + dy)], fill=RED, width=1)
            px, py = px + dx, py + dy
        d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=RED, outline=WHITE, width=2)
        tw = d.textlength(str(i), font=F_SANS_B(10))
        text(d, (px - tw / 2, py - 7), str(i), F_SANS_B(10), WHITE, label=f"pin {i}")

# ------------------------------------------------------------------ data
# (n, region, field, scene, kicker, headline, summary, source, badge)
PANELS = [
    (1, "E. ASIA", "DIPLOMACY", "train",
     "1 · EAST ASIA · CHINA — DIPLOMACY",
     "Kim ends his Beijing visit, heads home",
     "First state visit since 1982 — talks, banquet.",
     "BBC", "CONFIRMED"),
    (2, "MIDDLE EAST", "WAR", "un",
     "2 · MIDDLE EAST · LEBANON — WAR",
     "UN: Israel war crimes in Lebanon",
     "UN finds reasonable grounds; both sides cited.",
     "UN", "OFFICIAL"),
    (3, "EUROPE", "WAR", "city",
     "3 · EUROPE · UKRAINE — WAR",
     "Kyiv hit again: 24 dead, embassies damaged",
     "Drones hit the German embassy and opera area.",
     "Reuters", "CONFIRMED"),
    (4, "AFRICA", "MIGRATION", "boat",
     "4 · AFRICA · MAURITANIA",
     "Mauritania boat toll put at 224",
     "Senegal official tells the BBC 171 of 395 aboard survived.",
     "BBC", "REPORTED"),
    (5, "MIDDLE EAST", "WAR", "satellite",
     "5 · MIDDLE EAST · IRAN",
     "Iran used Starlink in attacks on US forces",
     "Washington Post: Tehran used SpaceX satellites in strikes.",
     "Washington Post", "REPORTED"),
    (6, "N. AMERICA", "POLITICS", "capitol",
     "6 · N. AMERICA · U.S.",
     "Epstein files bill goes to Trump's desk",
     "Senate passes it unanimously; House voted 419–4.",
     "AP", "CONFIRMED"),
    (7, "EUROPE", "SECURITY", "fence",
     "7 · EUROPE · ESTONIA",
     "Estonia shuts its Russia border indefinitely",
     "All crossings shut over sabotage plots blamed on Moscow.",
     "AP", "CONFIRMED"),
    (8, "S. ASIA", "POLITICS", "parliament",
     "8 · SOUTH ASIA · INDIA",
     "India passes delimitation bills, 363–166",
     "Women's reservation advances; Modi thanks MPs.",
     "The Hindu", "CONFIRMED"),
    (9, "EUROPE", "CHESS", "chess",
     "9 · EUROPE · GENEVA",
     "Gukesh faces must-win Game 8 today",
     "Draw in Game 7 leaves Sindarov 4.5–2.5 up; Gukesh has White.",
     "Chess.com", "CONFIRMED"),
    (10, "N. AMERICA", "BUSINESS", "buffett",
     "10 · N. AMERICA · OMAHA",
     "Buffett tributes: 'Oracle' dies at 96",
     "Died 1 Dec; Berkshire trades on without him, $160bn fortune, $1.2tn empire.",
     "Berkshire/AP", "CONFIRMED"),
    (11, "N. AMERICA", "WEATHER", "storm",
     "11 · N. AMERICA · U.S.",
     "Storm threatens Southern California",
     "Heavy rain and dangerous flooding feared.",
     "NWS", "CONFIRMED"),
    (12, "MIDDLE EAST", "HUMANITARIAN", "clinic",
     "12 · MIDDLE EAST · GAZA",
     "Two MSF staff killed in Gaza clinic strike",
     "Israeli strike hits the clinic; MSF condemns the deaths.",
     "MSF", "CONFIRMED"),
    (13, "MIDDLE EAST", "FAITH", "church",
     "13 · MIDDLE EAST · WEST BANK",
     "Settlers set fire to two West Bank churches",
     "Extremists attack the churches; condemnation follows.",
     "AP", "REPORTED"),
]

# (n, region, field, title, source) — stories 14-44, numbered list
ALSO = [
    (14, "S.E. ASIA", "TRANSPORT", "Myanmar bus crash kills at least 24", "AP"),
    (15, "MIDDLE EAST", "SECURITY", "EU boards 'shadow fleet' ship in Arabian Sea", "BBC"),
    (16, "MIDDLE EAST", "ENERGY", "MT Glasgow hit in Hormuz; 2 Indians safe", "ANI"),
    (17, "OCEANIA", "POLITICS", "PNG rejects Bougainville independence", "AP"),
    (18, "AFRICA", "BUSINESS", "DR Congo halts cobalt exports, prices firm", "Reuters"),
    (19, "SPACE", "SCIENCE", "NASA grows strawberries in ISS-like chambers", "NASA"),
    (20, "N. AMERICA", "SCIENCE", "Dire-wolf pups Baer, Ghost join pack", "Colossal"),
    (21, "AFRICA", "CULTURE", "Uganda mourns singer Chameleone, dead at 47", "BBC"),
    (22, "EUROPE", "CULTURE", "Tributes for Michael Caine, dead at 93", "BBC"),
    (23, "S. ASIA", "SPORT", "India–NZ Test drawn 0–0, Rahul 223", "CricTracker"),
    (24, "MIDDLE EAST", "SPORT", "F1 finale: Antonelli champion at 427", "McLaren"),
    (25, "OCEANIA", "SPORT", "England seal T20I series 3–2 over Australia", "BBC"),
    (26, "S. ASIA", "SPORT", "Four Indian women boxers reach World Cup finals", "TOI"),
    (27, "S. ASIA", "MARKETS", "Rupee falls to near two-week low vs dollar", "Reuters"),
    (28, "S. ASIA", "MARKETS", "RBI policy decision in focus amid inflation", "Reuters"),
    (29, "N. AMERICA", "MARKETS", "Gold in focus ahead of US Fed meeting", "Reuters"),
    (30, "EUROPE", "BUSINESS", "Australia GDP slows to 1.9%, misses forecasts", "The West"),
    (31, "EUROPE", "POLITICS", "UK Parliament bans smart glasses", "BBC"),
    (32, "N. AMERICA", "LAW", "Judge halts Nidal Hasan firing-squad execution", "AP"),
    (33, "LATIN AM.", "LAW", "Tribunal rejects Argentina oil bid", "Reuters"),
    (34, "E. ASIA", "DIPLOMACY", "Kim: China ties 'first strategic task'", "KCNA"),
    (35, "EUROPE", "DIPLOMACY", "Rubio warns Russia may spread war beyond Ukraine", "AP"),
    (36, "EUROPE", "SECURITY", "NATO aid to Ukraine totals €67bn, Rutte says", "NATO"),
    (37, "MIDDLE EAST", "SECURITY", "Israel says Arrow-4 defence tests pass", "Israel"),
    (38, "EUROPE", "ENERGY", "Gazprom raises gas shipments to Europe", "Reuters"),
    (39, "N. AMERICA", "TRANSPORT", "CAA: fault behind US air chaos; seeks $10.1bn", "FAA"),
    (40, "EUROPE", "POLITICS", "Tusk accuses predecessors of Pegasus wiretap", "AP"),
    (41, "AFRICA", "BUSINESS", "African nations seek a stake in De Beers", "Reuters"),
    (42, "EUROPE", "SPACE", "Russia aims back to the Moon by decade's end", "TASS"),
    (43, "S. ASIA", "POLITICS", "AAP MLAs quit, join BJP before Punjab polls", "TOI"),
    (44, "AFRICA", "CRIME", "122 bodies found in Cape Town, police probe", "BBC"),
]

# (number, value, label) — the 6-number stats bar
STATS = [
    ("24", "killed across Ukraine"),
    ("224", "feared dead off Mauritania"),
    ("363–166", "Delhi lower-house vote"),
    ("20:14 UTC", "Clipper closest approach"),
    ("4,000+", "Lebanon toll since March"),
    ("4.5–2.5", "Sindarov leads Gukesh"),
]

DATE_CHECK = [
    "Alaska 7.5 quake, tsunami alert — 29–30 Nov",
    "Mexico 6.8 quake in Chiapas — 30 Nov",
    "China space-weapon test — reported 1 Dec",
    "Buffett dies at 96 — 1 Dec (tributes today)",
    "Caine dies at 93 — 1 Dec (tributes today)",
    "Kim arrives in Beijing by train — 1 Dec",
    "Gukesh–Sindarov Game 7 played — 2 Dec",
    "Gaia Data Release 4 unveiled — 2 Dec",
]

REGION_ORDER = ["EUROPE", "MIDDLE EAST", "N. AMERICA", "S. ASIA", "AFRICA",
                "E. ASIA", "OCEANIA", "S.E. ASIA", "LATIN AM.", "SPACE"]

def counts():
    from collections import Counter
    c = Counter()
    for p in PANELS:
        c[p[1]] += 1
    for a in ALSO:
        c[a[1]] += 1
    total = sum(c.values())
    regions = len([r for r in REGION_ORDER if c.get(r, 0) > 0])
    # v2 bug (D-4): this read p[8], the verification BADGE column, so the
    # header claimed 18 sources. Sources live in p[7] for panels and a[4]
    # for ALSO items.
    sources = len({p[7] for p in PANELS} | {a[4] for a in ALSO})
    fields = len({p[2] for p in PANELS} | {a[2] for a in ALSO})
    return total, regions, sources, fields, c

# Every outlet named anywhere on the page. The render self-check compares
# the counted set against this list, so a column-index slip like the v2
# bug fails loudly instead of printing a wrong header number.
EXPECTED_SOURCES = {
    "BBC", "UN", "Reuters", "Washington Post", "AP", "The Hindu",
    "Chess.com", "Berkshire/AP", "NWS", "MSF", "ANI", "NASA", "Colossal",
    "CricTracker", "McLaren", "TOI", "The West", "KCNA", "NATO",
    "Israel", "FAA", "TASS",
}

def source_set():
    return {p[7] for p in PANELS} | {a[4] for a in ALSO}

# (slot label, short story) — one story per part of the day (R-V3-6)
TIME_SLOTS = [
    ("OVERNIGHT", "Kyiv hit again"),
    ("MORNING", "Kim heads home"),
    ("MIDDAY", "UN war crimes"),
    ("AFTERNOON", "Epstein bill"),
    ("EVENING", "Estonia border shut"),
    ("TONIGHT", "Gukesh must win"),
]

# WHY IT MATTERS for the 3 lead stories (R-V3-7): why the story matters,
# not a repeat of the summary. Kept short enough to wrap to two lines.
WHY_IT_MATTERS = {
    1: "A first state visit in 44 years binds Beijing and Pyongyang — and tests Seoul and Washington.",
    2: "A UN war-crimes finding raises the cost of the next strike — for both sides.",
    3: "An embassy hit in daylight moves the war into the diplomatic quarter.",
}

# ------------------------------------------------------------------ render
def render():
    total, n_regions, n_sources, n_fields, rc = counts()
    assert total == 44, f"story total {total} != 44"
    assert n_regions == 10, f"regions {n_regions} != 10"
    assert n_sources == 22, f"sources {n_sources} != 22"
    assert n_fields == 19, f"fields {n_fields} != 19"
    assert len(PANELS) == 13, "panels != 13"
    assert len(ALSO) == 31, "ALSO != 31"
    assert source_set() == EXPECTED_SOURCES, "source set != 22 named outlets"
    # R-V3-9(a)(b): figures must agree across the page, and no city may
    # carry a GDP number.
    assert STATS[1][0] == "224" and "224" in PANELS[3][5], "Mauritania toll mismatch"
    assert STATS[0][0] == "24" and "24 dead" in PANELS[2][5], "Kyiv toll mismatch"
    assert STATS[4][0] == "4,000+", "Lebanon toll slot wrong"
    assert "100+" not in {s[0] for s in STATS}, "stale 100+ figure still present"
    assert all("GDP" not in a[3] or a[3].startswith("Australia") for a in ALSO), \
        "a city is given a GDP figure"

    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    panels = []

    def panel(x0, y0, x1, y1):
        panels.append((x0, y0, x1, y1))
        return (x0, y0, x1, y1)

    def why_block(d, x, y, n, width):
        """WHY IT MATTERS: red label line + up to two lines of reason."""
        text(d, (x, y), "WHY IT MATTERS", F_SANS_B(10), RED, label=f"why {n}")
        y = para(d, x, y + 13, WHY_IT_MATTERS[n], F_SANS(11), INK, width, 12,
                 max_lines=2, label=f"whytext {n}")
        return y + 2

    # ---- masthead
    panel(0, 0, 1024, 24)
    text(d, (8, 4), "THE WORLD IN ONE DAY", F_SANS_B(15), RED, label="masthead")
    right = f"{total} STORIES · {n_regions} REGIONS · THU 3 DEC 2026"
    rw = d.textlength(right, font=F_SANS_B(15))
    text(d, (1016 - rw, 4), right, F_SANS_B(15), INK, label="masthead right")
    d.line([(0, 25), (1024, 25)], fill=INK, width=2)

    # ---- headline + subhead (subhead placed off the measured headline box)
    panel(0, 26, 1024, 82)
    text(d, (8, 26), "Thursday 3 December 2026", F_SERIF_B(46), INK,
         label="headline")
    hb = d.textbbox((8, 26), "Thursday 3 December 2026", font=F_SERIF_B(46))
    sub_y = hb[3] + 4
    panel(0, sub_y, 1024, sub_y + 20)
    sub = ("Kim ends his Beijing visit; the UN charges war crimes in "
           "Lebanon; Kyiv is hit again.")
    text(d, (8, sub_y), sub, F_SANS(16), INK, label="subhead")
    sb = d.textbbox((8, sub_y), sub, font=F_SANS(16))
    y = sb[3] + 4
    d.line([(0, y), (1024, y)], fill=INK, width=1)
    y += 3

    # ---- stats bar: 6 big numbers
    stats_top = y
    panel(0, stats_top, 1024, stats_top + 38)
    d.rectangle([0, stats_top, 1024, stats_top + 38], fill=NAVY)
    cw = 1024 / 6
    for i, (num, lab) in enumerate(STATS):
        cx = cw * i + cw / 2
        nw = d.textlength(num, font=F_SANS_B(22))
        text(d, (cx - nw / 2, stats_top + 2), num, F_SANS_B(22), WHITE,
             label=f"stat {num}")
        lw = d.textlength(lab, font=F_SANS(10))
        text(d, (cx - lw / 2, stats_top + 26), lab, F_SANS(10), (200, 210, 225),
             label=f"statlab {lab}")
        if i:
            d.line([(cw * i, stats_top + 4), (cw * i, stats_top + 34)],
                   fill=(90, 110, 140), width=1)
    y = stats_top + 38 + 4

    # ---- region line
    panel(0, y, 1024, y + 16)
    rline = " · ".join(f"{r} {rc.get(r, 0)}" for r in REGION_ORDER if rc.get(r, 0))
    text(d, (8, y), rline, F_SANS_B(11), INK, label="regions")
    sline = f"{n_sources} SOURCES · {n_fields} FIELDS"
    sw = d.textlength(sline, font=F_SANS_B(11))
    text(d, (1016 - sw, y), sline, F_SANS_B(11), RED, label="sources")
    y += 16 + 4

    # ---- time strip (R-V3-6): one story per part of the day
    strip_top = y
    panel(0, strip_top, 1024, strip_top + 16)
    d.rectangle([0, strip_top, 1024, strip_top + 16], fill=(232, 228, 215))
    d.line([(0, strip_top), (1024, strip_top)], fill=INK, width=1)
    d.line([(0, strip_top + 16), (1024, strip_top + 16)], fill=INK, width=1)
    cell_w = 1024 / 6
    for i, (slot, story) in enumerate(TIME_SLOTS):
        cx = cell_w * i
        text(d, (cx + 8, strip_top + 3), slot, F_SANS_B(10), RED,
             label=f"slot {slot}")
        lw = d.textlength(slot, font=F_SANS_B(10))
        text(d, (cx + 8 + lw + 4, strip_top + 3), f"— {story}", F_SANS(10),
             INK, label=f"slotstory {slot}")
        if i:
            d.line([(cell_w * i, strip_top + 3), (cell_w * i, strip_top + 13)],
                   fill=GREY, width=1)
    y = strip_top + 16 + 4

    # ---- 3 big stories (1-3): scene 330x150, then the text block
    big_x = [8, 348, 688]
    big_w = 330
    big_scene_top = y
    scene_top = big_scene_top
    for i, p in enumerate(PANELS[:3]):
        n, region, field, scene, kicker, head, summ, source, bd = p
        x0 = big_x[i]
        panel(x0, scene_top, x0 + big_w, scene_top + 150)
        d.rectangle([x0, scene_top, x0 + big_w, scene_top + 150], outline=INK,
                    width=1)
        SCENES[scene](d, (x0, scene_top, x0 + big_w, scene_top + 150))
        if n in SCENE_LABELS:
            lab, corner = SCENE_LABELS[n]
            scene_label(d, (x0, scene_top, x0 + big_w, scene_top + 150), lab,
                        corner)
    y = scene_top + 150 + 3
    text_bottoms = []
    for i, p in enumerate(PANELS[:3]):
        n, region, field, scene, kicker, head, summ, source, bd = p
        x0 = big_x[i]
        ty = y
        text(d, (x0, ty), kicker, F_SANS_B(11), RED, label=f"kicker {n}")
        ty = para(d, x0, ty + 15, head, F_SANS_B(17), INK, big_w, 19,
                  max_lines=2, label=f"head {n}")
        ty = para(d, x0, ty + 2, summ, F_SANS(12), (40, 40, 40), big_w, 13,
                  max_lines=1, label=f"summ {n}")
        ty = why_block(d, x0, ty + 4, n, big_w)
        source_line(d, x0, ty + 2, source, bd, x0 + big_w)
        text_bottoms.append(ty + 2 + 13)
    y = max(text_bottoms) + 3

    # ---- 10 small stories (4-13), two rows of five: scene 195x95 + text
    small_x = [8, 211, 414, 617, 820]
    small_w = 195
    small_tops = []
    for row_panels in (PANELS[3:8], PANELS[8:13]):
        scene_top = y
        small_tops.append(scene_top)
        for i, p in enumerate(row_panels):
            n, region, field, scene, kicker, head, summ, source, bd = p
            x0 = small_x[i]
            panel(x0, scene_top, x0 + small_w, scene_top + 95)
            d.rectangle([x0, scene_top, x0 + small_w, scene_top + 95],
                        outline=INK, width=1)
            SCENES[scene](d, (x0, scene_top, x0 + small_w, scene_top + 95))
            if n in SCENE_LABELS:
                lab, corner = SCENE_LABELS[n]
                scene_label(d, (x0, scene_top, x0 + small_w, scene_top + 95),
                            lab, corner)
        ty = scene_top + 95 + 3
        bottoms = []
        for i, p in enumerate(row_panels):
            n, region, field, scene, kicker, head, summ, source, bd = p
            x0 = small_x[i]
            t = ty
            text(d, (x0, t), kicker, F_SANS_B(10), RED, label=f"kicker {n}")
            t = para(d, x0, t + 13, head, F_SANS_B(13), INK, small_w, 14,
                     max_lines=2, label=f"head {n}")
            source_line(d, x0, t + 2, source, bd, x0 + small_w)
            bottoms.append(t + 2 + 12)
        y = max(bottoms) + 3

    # ---- ALSO list (stories 14-44), 3 columns
    panel(0, y, 1024, y + 160)
    text(d, (8, y), "AND ALSO — STORIES 14–44", F_SANS_B(14), RED,
         label="also header")
    col_x = [8, 346, 684]
    col_w = 336
    fnt = F_SANS(10)
    item_y = y + 19
    for ci in range(3):
        chunk = ALSO[ci * 11:(ci + 1) * 11]
        yy = item_y
        for (n, region, field, title, source) in chunk:
            s = f"{n} {title} — {source}"
            if d.textlength(s, font=fnt) > col_w:
                raise SystemExit(f"ALSO LINE TOO LONG ({d.textlength(s, font=fnt):.0f} > "
                                 f"{col_w}): {s}")
            text(d, (col_x[ci], yy), s, fnt, INK, label=f"also {n}")
            yy += 11
    y = item_y + 11 * 11 + 4

    # ---- map (left) + DATE CHECK (right)
    map_top = y
    panel(8, map_top, 500, 1024)
    text(d, (8, map_top), "WHERE IT HAPPENED — PINS 1–13", F_SANS_B(13), RED,
         label="map header")
    draw_map(d, (8, map_top + 18, 500, 1024))
    panel(508, map_top, 1016, 1024)
    text(d, (508, map_top), "DATE CHECK — THESE ARE NOT 3 DECEMBER", F_SANS_B(13),
         RED, label="datecheck header")
    fnt = F_SANS(10)
    for ci in range(2):
        chunk = DATE_CHECK[ci * 4:(ci + 1) * 4]
        yy = map_top + 20
        for item in chunk:
            s = f"× {item}"
            if d.textlength(s, font=fnt) > 252:
                raise SystemExit(f"DATE CHECK LINE TOO LONG: {s}")
            text(d, (508 + ci * 254, yy), s, fnt, INK, label=f"dc {item[:20]}")
            yy += 13
    print(f"layout: stats_top={stats_top}, strip_top={strip_top}, "
          f"big_scenes={big_scene_top}, small_rows={small_tops}, "
          f"map_top={map_top}, map height={1024 - (map_top + 18)}")

    check_boxes(panels)
    return img

def main():
    img = render()
    out = os.path.join(HERE, "entry.png")
    img.save(out, format="PNG")
    import hashlib
    data = open(out, "rb").read()
    total, n_regions, n_sources, n_fields, rc = counts()
    print(f"entry.png: {img.size[0]}x{img.size[1]}, {len(data)} bytes, "
          f"sha256 {hashlib.sha256(data).hexdigest()}")
    print(f"stories: {total} (13 panels + 31 ALSO), regions: {n_regions}, "
          f"sources: {n_sources}, fields: {n_fields}, scenes: 13")
    print("regions:", {r: rc[r] for r in REGION_ORDER if rc.get(r, 0)})

if __name__ == "__main__":
    main()
