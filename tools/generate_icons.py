"""Build the journal's white, transparent device glyphs with Pillow.

Run from any directory: python tools/generate_icons.py
Pass --preview to also render a contact sheet at actual UI sizes.
"""
from argparse import ArgumentParser
from itertools import product
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "shared" / "assets" / "icons"
GRID = 24
SCALE = 32
STROKE = 1.75


class Glyph:
    """Vector primitives use centerline coordinates on a shared 24-unit grid."""

    def __init__(self):
        self.mask = Image.new("L", (GRID * SCALE,) * 2)
        self.draw = ImageDraw.Draw(self.mask)

    @staticmethod
    def bounds(left, top, right, bottom):
        return (round(left * SCALE), round(top * SCALE),
                round(right * SCALE) - 1, round(bottom * SCALE) - 1)

    def dot(self, x, y, r=STROKE / 2):
        self.draw.ellipse(self.bounds(x-r, y-r, x+r, y+r), fill=255)

    def path(self, *points):
        self.draw.line([(round(x * SCALE), round(y * SCALE)) for x, y in points],
                       fill=255, width=round(STROKE * SCALE), joint="curve")
        for x, y in points:
            self.dot(x, y)

    def box(self, left, top, right, bottom, radius=2):
        pad = STROKE / 2
        bounds = self.bounds(left-pad, top-pad, right+pad, bottom+pad)
        self.draw.rounded_rectangle(bounds, (radius+pad)*SCALE, outline=255,
                                    width=round(STROKE*SCALE))

    def ring(self, x, y, r):
        self.box(x-r, y-r, x+r, y+r, r)

    def image(self, size=192, color="white"):
        icon = Image.new("RGBA", (size, size), color)
        icon.putalpha(self.mask.resize(icon.size, Image.Resampling.LANCZOS))
        return icon


def glyphs():
    icons = {}
    g = icons["default"] = Glyph()
    for x, y in product((3, 14), repeat=2):
        g.box(x, y, x+7, y+7)

    g = icons["desktop"] = Glyph()
    g.box(5.5, 2, 18.5, 22, 2.5)
    g.path((9, 6), (15, 6))
    g.path((9, 10), (12, 10))
    g.ring(12, 16.5, 2)

    g = icons["monitor"] = Glyph()
    g.box(2, 3.5, 22, 17, 2.5)
    g.path((12, 17), (12, 21))
    g.path((7.5, 21), (16.5, 21))

    g = icons["HDD"] = Glyph()
    g.box(4, 2, 20, 22, 2.5)
    g.ring(12, 10, 4.5)
    g.dot(12, 10)
    g.dot(8, 18.2)
    g.path((12, 18.2), (16, 18.2))

    g = icons["phone"] = Glyph()
    g.box(5.5, 2, 18.5, 22, 3)
    g.path((10.5, 5), (13.5, 5))
    g.dot(12, 18.5, 1)

    g = icons["tablet"] = Glyph()
    g.box(2, 4, 22, 20, 2.5)
    g.path((10, 16.5), (14, 16.5))

    g = icons["laptop"] = Glyph()
    g.box(4, 4, 20, 16, 1.5)
    g.path((4, 16), (1.8, 19), (3, 20), (21, 20), (22.2, 19), (20, 16))

    g = icons["keyboard"] = Glyph()
    g.box(2, 5, 22, 19, 2.5)
    for x, y in product((5.2, 8.6, 12, 15.4, 18.8), (8.6, 12)):
        g.dot(x, y)
    g.path((8.6, 15.5), (15.4, 15.5))

    g = icons["wireless_mouse"] = Glyph()
    g.box(5, 2, 19, 22, 7)
    g.path((12, 6), (12, 9))

    g = icons["charger"] = Glyph()
    g.box(5, 7, 19, 19, 2.5)
    for x in (9, 15):
        g.path((x, 2), (x, 7))
    g.path((13, 10), (10.5, 13.2), (13.5, 13.2), (11, 16))
    g.path((12, 19), (12, 22))

    g = icons["data_cable"] = Glyph()
    g.box(2.3, 6, 9.3, 11, 1.4)
    g.path((4, 6), (4, 2.5), (7.6, 2.5), (7.6, 6))
    g.box(15.5, 8, 21, 12, 1.3)
    g.path((17, 8), (17, 5), (19.5, 5), (19.5, 8))
    g.path((5.8, 11), (5.8, 15), (6.3, 17.5), (7.6, 19.4), (9.6, 20.6),
           (12, 21), (14.5, 20.6), (16.5, 19.4), (17.8, 17.5), (18.3, 15), (18.3, 12))

    g = icons["docking_station"] = Glyph()
    g.box(2, 9.5, 22, 19.5, 2.4)
    g.path((12, 9.5), (12, 4), (17, 4))
    g.box(17, 2.5, 21.5, 5.5, 1)
    g.path((5.5, 14.5), (8.5, 14.5))
    g.path((12, 14.5), (15, 14.5))
    g.dot(18.5, 14.5)

    g = icons["router"] = Glyph()
    g.box(2, 12.5, 22, 20, 2.4)
    g.path((4.5, 12.5), (4.5, 6))
    g.path((19.5, 12.5), (19.5, 6))
    g.path((8, 5), (10, 3.9), (12, 3.5), (14, 3.9), (16, 5))
    g.path((10.1, 8.2), (12, 7.6), (13.9, 8.2))
    g.dot(6, 16.25)
    g.dot(9.5, 16.25)
    g.path((15, 16.25), (18, 16.25))

    g = icons["bluetooth_earphone"] = Glyph()
    for side in (-1, 1):
        x = 12 + side*5
        g.box(x-3.8, 3, x+3.8, 11, 3.7)
        g.path((x+side*3.8, 7), (x+side*3.8, 19), (x+side*3, 20.5),
               (x+side*1, 20.5), (x, 19), (x, 15))
        g.dot(x-side*.5, 7)

    g = icons["over_ear_headphones"] = Glyph()
    g.path((3, 15), (3, 11), (3.7, 7.6), (5.6, 4.9), (8.6, 3), (12, 2.4),
           (15.4, 3), (18.4, 4.9), (20.3, 7.6), (21, 11), (21, 15))
    g.box(3, 12, 8.5, 21, 2.3)
    g.box(15.5, 12, 21, 21, 2.3)

    g = icons["USB_flash_drive"] = Glyph()
    g.box(5.5, 8, 18.5, 22, 2.8)
    g.path((8, 8), (8, 2), (16, 2), (16, 8))
    g.dot(10.5, 5, .8)
    g.dot(13.5, 5, .8)
    g.path((12, 12), (12, 15))

    g = icons["microphone"] = Glyph()
    g.box(8.5, 2, 15.5, 14, 3.5)
    g.path((5, 10.5), (5.4, 13.5), (6.9, 15.8), (9.3, 17.2), (12, 17.6),
           (14.7, 17.2), (17.1, 15.8), (18.6, 13.5), (19, 10.5))
    g.path((12, 17.6), (12, 22))
    g.path((8.5, 22), (15.5, 22))

    g = icons["webcam"] = Glyph()
    g.ring(12, 10, 8)
    g.ring(12, 10, 3.5)
    g.path((7, 16.4), (4, 21.5), (20, 21.5), (17, 16.4))

    g = icons["speaker"] = Glyph()
    g.box(5, 2, 19, 22, 2.5)
    g.ring(12, 14.5, 4)
    g.dot(12, 6.5, 1.35)

    g = icons["projecter"] = Glyph()
    g.box(2, 6, 22, 18, 2.5)
    g.ring(15.7, 12, 3.2)
    g.path((5.5, 10.3), (8.5, 10.3))
    g.path((5.5, 13.7), (8.5, 13.7))
    for x in (6, 18):
        g.path((x, 18), (x, 20))

    g = icons["game_console"] = Glyph()
    g.box(2, 5, 22, 19, 3)
    for x in (7, 17):
        g.path((x, 5), (x, 19))
    g.dot(4.4, 9)
    g.dot(19.6, 15)

    g = icons["gamepad"] = Glyph()
    g.path((6, 5.5), (18, 5.5), (20, 6.4), (21, 8.5), (22, 16.5), (21.6, 18.2),
           (20.4, 19), (19, 18.5), (15.5, 15), (8.5, 15), (5, 18.5), (3.6, 19),
           (2.4, 18.2), (2, 16.5), (3, 8.5), (4, 6.4), (6, 5.5))
    g.path((6, 10.2), (10, 10.2))
    g.path((8, 8.2), (8, 12.2))
    g.dot(15, 11.5, 1)
    g.dot(17.5, 9, 1)

    g = icons["watch"] = Glyph()
    g.box(5, 5, 19, 19, 4)
    g.path((8, 5), (8.5, 2), (15.5, 2), (16, 5))
    g.path((8, 19), (8.5, 22), (15.5, 22), (16, 19))
    g.path((12, 8.5), (12, 12), (14.5, 13.5))

    g = icons["drone"] = Glyph()
    g.box(9.5, 9.5, 14.5, 14.5, 1.5)
    for x, y in product((-1, 1), repeat=2):
        g.ring(12+x*6.7, 12+y*6.7, 3.2)
        g.path((12+x*2, 12+y*2), (12+x*6.7, 12+y*6.7))

    g = icons["printer"] = Glyph()
    g.path((6, 8), (6, 2.5), (18, 2.5), (18, 8))
    g.path((6, 17.5), (3, 17.5), (2, 16.5), (2, 9.5), (3.5, 8), (20.5, 8),
           (22, 9.5), (22, 16.5), (21, 17.5), (18, 17.5))
    g.box(6, 14.5, 18, 21.5, 1.2)
    g.dot(17.5, 11.3)

    g = icons["power_bank"] = Glyph()
    g.box(4.5, 2, 19.5, 22, 3)
    for x in (9, 12, 15):
        g.dot(x, 6)
    g.path((13, 10), (9.5, 14), (14.5, 14), (11, 18))

    g = icons["camera"] = Glyph()
    g.path((4, 6.5), (7, 6.5), (9, 3.5), (15, 3.5), (17, 6.5), (20, 6.5),
           (21.5, 7.1), (22, 8.5), (22, 18.5), (21.5, 20), (20, 20.5), (4, 20.5),
           (2.5, 20), (2, 18.5), (2, 8.5), (2.5, 7.1), (4, 6.5))
    g.ring(12, 13, 4.2)
    g.dot(18.5, 10)

    g = icons["camera_lens"] = Glyph()
    g.path((4, 5), (4.8, 3.8), (7.5, 2.7), (12, 2.3), (16.5, 2.7), (19.2, 3.8),
           (20, 5), (19.2, 6.2), (16.5, 7.3), (12, 7.7), (7.5, 7.3), (4.8, 6.2), (4, 5))
    g.path((4, 5), (4, 18.5), (5, 20), (7.5, 21), (12, 21.5),
           (16.5, 21), (19, 20), (20, 18.5), (20, 5))
    g.path((4, 13.5), (7.5, 15), (12, 15.5), (16.5, 15), (20, 13.5))
    for x in (8, 12, 16):
        g.path((x, 7.5), (x, 11.5))

    g = icons["flash"] = Glyph()
    g.box(4, 2, 20, 10, 2)
    g.path((7.5, 6), (16.5, 6))
    g.path((7, 10), (7, 18), (8, 19), (16, 19), (17, 18), (17, 10))
    g.path((12, 19), (12, 22))
    g.path((9, 22), (15, 22))
    g.dot(12, 14.5, 1)

    g = icons["lamp"] = Glyph()
    g.path((7, 3), (17, 3), (21, 14), (3, 14), (7, 3))
    g.path((12, 14), (12, 21))
    g.path((7.5, 21), (16.5, 21))
    g.path((17, 14), (17, 17))

    g = icons["TV"] = Glyph()
    g.box(2, 4, 22, 17.5, 2.3)
    g.path((7, 17.5), (5, 20.5))
    g.path((17, 17.5), (19, 20.5))
    g.path((10.2, 8), (14.8, 10.8), (10.2, 13.6), (10.2, 8))
    return icons


def controls():
    icons = {}
    for name, start, end in (("export", 15, 3), ("import", 3, 15)):
        g = icons[name] = Glyph()
        g.path((3, 14), (3, 19), (4, 20), (20, 20), (21, 19), (21, 14))
        g.path((12, start), (12, end))
        y = end + (start - end) * .38
        g.path((7.5, y), (12, end), (16.5, y))

    g = icons["table"] = Glyph()
    g.box(2.5, 4, 21.5, 20)
    g.path((3, 9.5), (21, 9.5))
    g.path((3, 15), (21, 15))
    g.path((10, 10), (10, 20))

    g = icons["backup"] = Glyph()
    g.box(2, 4, 22, 9, 1.2)
    g.box(4, 9, 20, 21, 1.4)
    g.path((10, 13), (14, 13))

    g = icons["refresh"] = Glyph()
    for sign in (1, -1):
        g.path(*[(12+sign*x, 12+sign*y) for x, y in
                 [(-9, -2), (-8, -5), (-6, -7), (-3, -8.5), (0, -9),
                  (3, -8.5), (6, -7), (9, -4)]])
        g.path((12+4*sign, 12-4*sign), (12+9*sign, 12-4*sign), (12+9*sign, 12-9*sign))

    g = icons["folder"] = Glyph()
    g.path((2, 18), (2, 5), (3.5, 3.5), (9, 3.5), (12, 7), (20, 7),
           (22, 9), (22, 18), (20, 20), (4, 20), (2, 18))

    g = icons["info"] = Glyph()
    g.ring(12, 12, 9.5)
    g.dot(12, 8, 1.15)
    g.path((12, 12), (12, 16.5))

    g = icons["calendar"] = Glyph()
    g.box(3, 5, 21, 21)
    g.path((3, 10), (21, 10))
    for x in (8, 16):
        g.path((x, 3), (x, 7))
    g.path((8, 15), (11, 15))
    return icons


def preview(icons):
    rows = (len(icons)+4)//5
    sheet = Image.new("RGB", (5*190, rows*86), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (name, glyph) in enumerate(icons.items()):
        x, y = i%5*190+8, i//5*86+4
        for offset, size in ((0, 22), (50, 26), (102, 30)):
            draw.rounded_rectangle((x+offset, y, x+offset+43, y+43), 11, "#E4F4EF")
            value = glyph.image(size, "#08786B")
            sheet.paste(value, (x+offset+22-size//2, y+22-size//2), value)
        draw.text((x, y+49), name, "#192F32", font_size=14)
    path = ROOT / "build" / "check" / "sheet.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    icons = glyphs()
    DEST.mkdir(exist_ok=True, parents=True)
    for name, glyph in icons.items():
        glyph.image().save(DEST / f"{name}.png", optimize=True)
    (DEST / "ui").mkdir(exist_ok=True)
    for name, glyph in controls().items():
        glyph.image().save(DEST / "ui" / f"{name}.png", optimize=True)
    if args.preview:
        preview(icons)
