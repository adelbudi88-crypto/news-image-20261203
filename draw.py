"""Procedural renderer for "The Day in Pictures — 3 December 2026".

A make.fun news-image entry (news-image-20261203). Draws one 1024x1024
newspaper front-page collage with PIL vector shapes + bundled DejaVu fonts.

Layout (1024x1024, 6px cream gutters):
  banner   (0,0,1024,96)            "3 DECEMBER 2026" / "THE DAY IN PICTURES"
  Buffett  (0,102,640,760)         640x658 = 40.2% of the page (lead story)
  Kim      (646,102,1024,424)      Beijing state visit
  Caine    (646,430,1024,760)      Michael Caine
  Space    (0,766,506,1024)        China space weapon
  MSF      (512,766,1024,1024)     MSF staff killed in Gaza

Each panel: an illustration on top, a solid dark text band below with a
headline (capitals, high contrast) + one sublabel fact. No network, no
clock, no randomness: two runs produce byte-identical PNGs.

A text registry refuses to build if any two text ink boxes touch, or if
any text leaves its panel. Run: python3 draw.py  (writes entry.png here)
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")

W, H = 1024, 1024
PAPER = (247, 243, 232)      # newsprint cream
NAVY = (20, 33, 61)          # masthead / Buffett band
GOLD = (232, 184, 75)
WHITE = (255, 255, 255)
INK = (24, 24, 24)

# ------------------------------------------------------------------ fonts
def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)

F_SERIF_B = lambda s: font("DejaVuSerif-Bold.ttf", s)
F_SANS_B = lambda s: font("DejaVuSans-Bold.ttf", s)
F_SANS = lambda s: font("DejaVuSans.ttf", s)

# ------------------------------------------------------- text registry
BOXES = []  # (x0, y0, x1, y1, label)

def text(draw, xy, s, fnt, fill, anchor="la", label=""):
    x, y = xy
    bbox = draw.textbbox((x, y), s, font=fnt, anchor=anchor)
    BOXES.append((bbox[0], bbox[1], bbox[2], bbox[3], label or s[:24]))
    draw.text((x, y), s, font=fnt, fill=fill, anchor=anchor)

def check_boxes(panels):
    # every text box inside its panel, no two boxes touching
    for (x0, y0, x1, y1, label) in BOXES:
        inside = any(px0 - 1 <= x0 and y0 >= py0 - 1 and x1 <= px1 + 1 and y1 <= py1 + 1
                     for (px0, py0, px1, py1) in panels)
        if not inside:
            raise SystemExit(f"TEXT OUT OF PANEL: {label} box=({x0},{y0},{x1},{y1})")
    for i in range(len(BOXES)):
        for j in range(i + 1, len(BOXES)):
            a, b = BOXES[i], BOXES[j]
            # 2px tolerance: boxes must not intersect
            if a[0] < b[2] - 2 and b[0] < a[2] - 2 and a[1] < b[3] - 2 and b[1] < a[3] - 2:
                raise SystemExit(f"TEXT OVERLAP: '{a[4]}' vs '{b[4]}'")
    print(f"text registry OK: {len(BOXES)} text boxes, 0 overlaps, all inside panels")

# ------------------------------------------------------------- helpers
def band(draw, box, color):
    draw.rectangle(box, fill=color)

def headline(draw, cx, y, lines, fnt, fill=WHITE, gap=6):
    """Centered multi-line headline. Returns y below the last line."""
    for line in lines:
        w = draw.textlength(line, font=fnt)
        text(draw, (cx - w / 2, y), line, fnt, fill, label=line)
        y += fnt.size + gap
    return y

def sublabel(draw, cx, y, s, fnt, fill):
    w = draw.textlength(s, font=fnt)
    text(draw, (cx - w / 2, y), s, fnt, fill, label=s)

# --------------------------------------------------------- illustrations
def draw_buffett(d, box):
    """Stylised portrait: rising chart + suit, glasses, white hair."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    d.rectangle(box, fill=(27, 58, 75))  # deep teal
    # rising stock chart (gold) behind the portrait
    pts = [(x0 + 30, y1 - 90), (x0 + 150, y1 - 170), (x0 + 250, y1 - 130),
           (x0 + 380, y1 - 230), (x0 + 500, y1 - 300), (x1 - 40, y1 - 380)]
    d.line(pts, fill=GOLD, width=7, joint="curve")
    # arrowhead
    d.polygon([(x1 - 40, y1 - 380), (x1 - 72, y1 - 372), (x1 - 52, y1 - 348)], fill=GOLD)
    # faint grid
    for gx in range(x0 + 80, x1 - 40, 80):
        d.line([(gx, y0 + 20), (gx, y1 - 20)], fill=(255, 255, 255, 18), width=1)
    # suit (shoulders)
    d.polygon([(cx - 190, y1), (cx - 150, y1 - 120), (cx + 150, y1 - 120),
               (cx + 190, y1)], fill=(16, 24, 44))
    # white shirt
    d.polygon([(cx - 52, y1 - 118), (cx + 52, y1 - 118), (cx, y1 - 30)], fill=WHITE)
    # red tie
    d.polygon([(cx - 16, y1 - 112), (cx + 16, y1 - 112), (cx + 22, y1 - 55),
               (cx, y1 - 28), (cx - 22, y1 - 55)], fill=(178, 34, 34))
    # head
    d.ellipse([cx - 105, y0 + 95, cx + 105, y0 + 305], fill=(232, 195, 158))
    # white hair (top cap)
    d.pieslice([cx - 105, y0 + 95, cx + 105, y0 + 305], 180, 360, fill=(240, 240, 240))
    d.rectangle([cx - 105, y0 + 150, cx + 105, y0 + 205], fill=(240, 240, 240))
    # ears
    d.ellipse([cx - 118, y0 + 195, cx - 98, y0 + 235], fill=(232, 195, 158))
    d.ellipse([cx + 98, y0 + 195, cx + 118, y0 + 235], fill=(232, 195, 158))
    # glasses: two round lenses + bridge + temples
    d.ellipse([cx - 88, y0 + 195, cx - 18, y0 + 255], outline=(20, 20, 20), width=6)
    d.ellipse([cx + 18, y0 + 195, cx + 88, y0 + 255], outline=(20, 20, 20), width=6)
    d.line([(cx - 18, y0 + 222), (cx + 18, y0 + 222)], fill=(20, 20, 20), width=6)
    d.line([(cx - 88, y0 + 222), (cx - 108, y0 + 218)], fill=(20, 20, 20), width=5)
    d.line([(cx + 88, y0 + 222), (cx + 108, y0 + 218)], fill=(20, 20, 20), width=5)
    # eyes + smile
    d.ellipse([cx - 62, y0 + 222, cx - 48, y0 + 234], fill=(20, 20, 20))
    d.ellipse([cx + 48, y0 + 222, cx + 62, y0 + 234], fill=(20, 20, 20))
    d.arc([cx - 40, y0 + 255, cx + 40, y0 + 295], 20, 160, fill=(120, 60, 40), width=5)
    # gold "96" badge, top right of the illustration
    bx, by = x1 - 78, y0 + 28
    d.ellipse([bx - 42, by - 42, bx + 42, by + 42], fill=GOLD, outline=(255, 255, 255), width=3)
    bw = d.textlength("96", font=F_SANS_B(40))
    text(d, (bx - bw / 2, by - 28), "96", F_SANS_B(40), NAVY, label="badge 96")

def draw_kim(d, box):
    """Beijing skyline silhouette + armoured train, red/gold."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(122, 31, 31))
    # gold sun disc
    d.ellipse([x1 - 120, y0 + 14, x1 - 44, y0 + 90], fill=GOLD)
    # skyline silhouette (dark)
    d.rectangle([x0, y1 - 96, x1, y1], fill=(58, 13, 13))
    towers = [(x0 + 12, 70), (x0 + 62, 110), (x0 + 132, 60), (x0 + 196, 96),
              (x0 + 252, 54), (x0 + 312, 88)]
    for tx, th in towers:
        d.rectangle([tx, y1 - 96 - th, tx + 44, y1 - 96], fill=(58, 13, 13))
    # lit windows on towers
    for tx, th in towers:
        for wy in range(y1 - 96 - th + 12, y1 - 100, 22):
            d.rectangle([tx + 8, wy, tx + 16, wy + 8], fill=(255, 214, 120))
            d.rectangle([tx + 28, wy, tx + 36, wy + 8], fill=(255, 214, 120))
    # Tiananmen-style gate (centre)
    gx = (x0 + x1) // 2
    d.rectangle([gx - 52, y1 - 150, gx + 52, y1 - 96], fill=(40, 8, 8))
    d.rectangle([gx - 66, y1 - 162, gx + 66, y1 - 150], fill=(40, 8, 8))
    d.ellipse([gx - 14, y1 - 142, gx + 14, y1 - 114], fill=GOLD)
    # armoured train (dark green) along the bottom
    d.rectangle([x0 + 8, y1 - 52, x1 - 8, y1 - 14], fill=(31, 61, 43))
    d.rectangle([x0 + 8, y1 - 52, x0 + 74, y1 - 14], fill=(20, 42, 30))
    for wx in range(x0 + 84, x1 - 16, 30):
        d.rectangle([wx, y1 - 44, wx + 18, y1 - 26], fill=(255, 230, 150))
    # wheels
    for wx in range(x0 + 30, x1 - 20, 46):
        d.ellipse([wx, y1 - 16, wx + 16, y1 - 2], fill=(12, 12, 12))
    # red flag on the gate
    d.line([(gx, y1 - 162), (gx, y1 - 196)], fill=(255, 255, 255), width=3)
    d.polygon([(gx, y1 - 196), (gx + 30, y1 - 188), (gx, y1 - 180)], fill=(255, 60, 60))

def draw_caine(d, box):
    """Spotlit silhouette portrait + clapperboard + film reel."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    d.rectangle(box, fill=(43, 43, 43))
    # spotlight circle
    d.ellipse([cx - 105, y0 + 6, cx + 105, y0 + 216], fill=(214, 196, 150))
    # head + shoulders silhouette
    d.ellipse([cx - 62, y0 + 42, cx + 62, y0 + 166], fill=(26, 26, 26))
    d.polygon([(cx - 108, y1), (cx - 78, y0 + 150), (cx + 78, y0 + 150),
               (cx + 108, y1)], fill=(26, 26, 26))
    # white shirt + bow tie hint
    d.polygon([(cx - 22, y0 + 152), (cx + 22, y0 + 152), (cx, y0 + 178)], fill=(240, 240, 240))
    d.polygon([(cx - 20, y0 + 176), (cx, y0 + 168), (cx + 20, y0 + 176),
               (cx, y0 + 184)], fill=(20, 20, 20))
    # clapperboard, bottom right
    bx0, by0 = x1 - 108, y1 - 66
    d.rectangle([bx0, by0, bx0 + 92, by0 + 52], fill=(16, 16, 16), outline=WHITE, width=2)
    for i in range(5):
        sx = bx0 + i * 19
        d.polygon([(sx, by0), (sx + 10, by0), (sx + 2, by0 + 14), (sx - 8, by0 + 14)],
                  fill=WHITE)
    d.line([(bx0, by0 + 14), (bx0 + 92, by0 + 14)], fill=WHITE, width=2)
    tw = d.textlength("93", font=F_SANS_B(24))
    text(d, (bx0 + 46 - tw / 2, by0 + 20), "93", F_SANS_B(24), GOLD, label="clap 93")
    # film reel, bottom left
    rx, ry = x0 + 52, y1 - 34
    d.ellipse([rx - 34, ry - 34, rx + 34, ry + 34], fill=(200, 200, 200),
              outline=(20, 20, 20), width=3)
    for k in range(5):
        import math
        a = math.radians(k * 72 - 90)
        hx, hy = rx + int(20 * math.cos(a)), ry + int(20 * math.sin(a))
        d.ellipse([hx - 8, hy - 8, hx + 8, hy + 8], fill=(20, 20, 20))
    d.ellipse([rx - 7, ry - 7, rx + 7, ry + 7], fill=(20, 20, 20))

def draw_space(d, box):
    """Night sky, satellite, orbit arc, Earth curve."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(8, 10, 22))
    # stars (fixed positions, deterministic)
    stars = [(30, 24), (90, 60), (150, 18), (210, 44), (280, 20), (340, 66),
             (410, 26), (460, 52), (60, 110), (180, 96), (320, 120), (430, 96),
             (120, 140), (250, 132), (380, 140), (40, 150), (480, 130)]
    for sx, sy in stars:
        r = 2 if (sx + sy) % 3 else 3
        d.ellipse([x0 + sx - r, y0 + sy - r, x0 + sx + r, y0 + sy + r], fill=WHITE)
    # red star (China)
    sx, sy = x1 - 70, y0 + 30
    d.polygon([(sx, sy - 14), (sx + 4, sy - 4), (sx + 15, sy - 4), (sx + 7, sy + 3),
               (sx + 10, sy + 14), (sx, sy + 7), (sx - 10, sy + 14), (sx - 7, sy + 3),
               (sx - 15, sy - 4), (sx - 4, sy - 4)], fill=(255, 60, 60))
    # orbit arc (gold ellipse outline)
    d.ellipse([x0 + 20, y0 + 30, x1 - 20, y1 - 10], outline=GOLD, width=3)
    # satellite: body + two solar panels + dish (kept clear of the Earth)
    cx, cy = (x0 + x1) // 2, y0 + 64
    d.rectangle([cx - 105, cy - 14, cx - 34, cy + 14], fill=(70, 110, 180))
    d.rectangle([cx + 34, cy - 14, cx + 105, cy + 14], fill=(70, 110, 180))
    d.line([(cx - 105, cy - 14), (cx - 34, cy - 14)], fill=(140, 190, 255), width=2)
    d.line([(cx + 34, cy - 14), (cx + 105, cy - 14)], fill=(140, 190, 255), width=2)
    d.rectangle([cx - 34, cy - 22, cx + 34, cy + 22], fill=(180, 180, 190),
                outline=(40, 40, 40), width=2)
    d.ellipse([cx - 10, cy - 8, cx + 10, cy + 8], fill=(255, 60, 60))
    d.line([(cx + 34, cy), (cx + 62, cy - 26)], fill=(200, 200, 200), width=4)
    d.ellipse([cx + 52, cy - 38, cx + 74, cy - 16], outline=(200, 200, 200), width=3)
    # Earth curve at the bottom (low, so the satellite stays fully visible)
    d.pieslice([x0 - 140, y1 - 30, x1 + 140, y1 + 230], 180, 360, fill=(40, 90, 170))
    d.arc([x0 - 140, y1 - 30, x1 + 140, y1 + 230], 180, 360, fill=(120, 190, 255), width=4)

def draw_msf(d, box):
    """Clinic building + ambulance, red-cross emblem."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(107, 107, 94))  # muted olive-grey
    # ground
    d.rectangle([x0, y1 - 34, x1, y1], fill=(70, 70, 60))
    # clinic building (white): x 538-780, y 786-876
    bx0, by0, bx1 = x0 + 26, y0 + 20, x0 + 268
    d.rectangle([bx0, by0, bx1, y1 - 34], fill=(245, 245, 240))
    d.rectangle([bx0, by0, bx1, by0 + 14], fill=(200, 40, 40))
    # red cross emblem, centred high on the wall (clear of the door)
    ex, ey = (bx0 + bx1) // 2, by0 + 40
    d.rectangle([ex - 18, ey - 6, ex + 18, ey + 6], fill=(200, 40, 40))
    d.rectangle([ex - 6, ey - 18, ex + 6, ey + 18], fill=(200, 40, 40))
    # two windows flanking the door (fully inside the building)
    for wx in (bx0 + 18, bx0 + 184):
        d.rectangle([wx, by0 + 60, wx + 40, by0 + 90], fill=(90, 130, 170))
    # door (below the cross, no overlap)
    d.rectangle([ex - 20, y1 - 66, ex + 20, y1 - 34], fill=(60, 60, 60))
    # ambulance (white van, right side)
    vx0, vy0 = x1 - 210, y1 - 92
    d.rectangle([vx0, vy0, vx0 + 150, vy0 + 44], fill=(250, 250, 250))
    d.polygon([(vx0 + 150, vy0 + 8), (vx0 + 196, vy0 + 22), (vx0 + 196, vy0 + 44),
               (vx0 + 150, vy0 + 44)], fill=(250, 250, 250))
    d.rectangle([vx0 + 14, vy0 + 10, vx0 + 58, vy0 + 30], fill=(140, 190, 220))
    d.rectangle([vx0 + 96, vy0 + 12, vx0 + 112, vy0 + 28], fill=(200, 40, 40))
    d.rectangle([vx0 + 104, vy0 + 4, vx0 + 120, vy0 + 20], fill=(200, 40, 40))
    d.rectangle([vx0 + 104, vy0 + 12, vx0 + 120, vy0 + 28], fill=(200, 40, 40))
    # small cross on the van side
    d.rectangle([vx0 + 66, vy0 + 12, vx0 + 88, vy0 + 18], fill=(200, 40, 40))
    d.rectangle([vx0 + 74, vy0 + 4, vx0 + 80, vy0 + 26], fill=(200, 40, 40))
    # wheels
    for wx in (vx0 + 30, vx0 + 130, vx0 + 172):
        d.ellipse([wx - 13, vy0 + 40, wx + 13, vy0 + 58], fill=(18, 18, 18))
        d.ellipse([wx - 5, vy0 + 48, wx + 5, vy0 + 58], fill=(160, 160, 160))

# ------------------------------------------------------------------ render
def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    panels = [
        (0, 0, 1024, 96),      # banner
        (0, 102, 640, 760),    # Buffett
        (646, 102, 1024, 424),  # Kim
        (646, 430, 1024, 760),  # Caine
        (0, 766, 506, 1024),    # Space
        (512, 766, 1024, 1024),  # MSF
    ]

    # ---- masthead banner
    d.rectangle([0, 0, 1024, 96], fill=NAVY)
    d.rectangle([0, 92, 1024, 96], fill=GOLD)
    w = d.textlength("3 DECEMBER 2026", font=F_SERIF_B(46))
    text(d, (512 - w / 2, 6), "3 DECEMBER 2026", F_SERIF_B(46), WHITE, label="masthead date")
    w = d.textlength("THE DAY IN PICTURES", font=F_SANS_B(21))
    text(d, (512 - w / 2, 60), "THE DAY IN PICTURES", F_SANS_B(21), GOLD, label="masthead title")

    # ---- 1. BUFFETT (lead, 40.2% of the page)
    band(d, (0, 102, 640, 760), NAVY)
    draw_buffett(d, (0, 102, 640, 540))
    y = headline(d, 320, 556, ["WARREN BUFFETT", "DIES AT 96"], F_SANS_B(46))
    sublabel(d, 320, y + 8, "BERKSHIRE HATHAWAY · LEGENDARY INVESTOR", F_SANS(20), (200, 210, 225))

    # ---- 2. KIM IN BEIJING
    band(d, (646, 102, 1024, 424), (92, 20, 20))
    draw_kim(d, (646, 102, 1024, 290))
    y = headline(d, 835, 298, ["KIM IN BEIJING", "FIRST STATE VISIT", "IN 15 YEARS"], F_SANS_B(27))
    sublabel(d, 835, y + 4, "ARRIVES BY ARMOURED TRAIN", F_SANS(15), (255, 214, 120))

    # ---- 3. MICHAEL CAINE
    band(d, (646, 430, 1024, 760), (31, 31, 31))
    draw_caine(d, (646, 430, 1024, 610))
    y = headline(d, 835, 622, ["MICHAEL CAINE", "DIES AT 93"], F_SANS_B(30))
    sublabel(d, 835, y + 6, "TWO-TIME OSCAR WINNER", F_SANS(17), GOLD)

    # ---- 4. CHINA SPACE WEAPON
    band(d, (0, 766, 506, 1024), (10, 12, 26))
    draw_space(d, (0, 766, 506, 910))
    y = headline(d, 253, 918, ["CHINA TESTED", "SPACE WEAPON"], F_SANS_B(27))
    sublabel(d, 253, y + 4, "PENTAGON CONFIRMS OCTOBER TEST", F_SANS(15), (160, 200, 255))

    # ---- 5. MSF GAZA
    band(d, (512, 766, 1024, 1024), (61, 61, 51))
    draw_msf(d, (512, 766, 1024, 910))
    y = headline(d, 768, 918, ["MSF STAFF KILLED", "IN GAZA STRIKE"], F_SANS_B(27))
    sublabel(d, 768, y + 4, "TWO AID WORKERS DEAD AT CLINIC", F_SANS(15), (255, 200, 190))

    check_boxes(panels)
    return img

def main():
    img = render()
    out = os.path.join(HERE, "entry.png")
    img.save(out, format="PNG")
    import hashlib
    data = open(out, "rb").read()
    print(f"entry.png: {img.size[0]}x{img.size[1]}, {len(data)} bytes, "
          f"sha256 {hashlib.sha256(data).hexdigest()}")

if __name__ == "__main__":
    main()
