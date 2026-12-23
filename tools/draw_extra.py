"""Draw the few pieces of scenery the design's sprites do not cover.

usage: python tools/draw_extra.py    (writes public/assets/extra/*.webp and adds their sizes to tools/sprites.json)
"""
import json, math, os, random
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
S = 6  # drawn six times larger, saved at twice the map size


class Pic:
    def __init__(self, name, w, h):
        self.name, self.w, self.h = name, w, h
        self.im = Image.new('RGBA', (w * S, h * S))
        self.d = ImageDraw.Draw(self.im)

    def poly(self, color, *pts): self.d.polygon([(x * S, y * S) for x, y in pts], fill=color)
    def oval(self, color, x, y, rx, ry): self.d.ellipse([(x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S], fill=color)

    def limb(self, color, x0, y0, x1, y1, w0, w1):
        a = math.atan2(y1 - y0, x1 - x0) + math.pi / 2; c, s = math.cos(a), math.sin(a)
        self.poly(color, (x0 + c * w0, y0 + s * w0), (x1 + c * w1, y1 + s * w1), (x1 - c * w1, y1 - s * w1), (x0 - c * w0, y0 - s * w0))
        self.oval(color, x1, y1, w1, w1)

    def save(self, sizes):
        self.im.resize((self.w * 2, self.h * 2), Image.LANCZOS).save(f'{ROOT}/public/assets/extra/{self.name}.webp', quality=90, method=6)
        sizes[f'extra/{self.name}'] = [self.w, self.h]


def bare_tree(name, w, h, seed):
    p, r = Pic(name, w, h), random.Random(seed)

    def grow(x, y, a, length, width, depth):
        x1, y1 = x + math.cos(a) * length, y + math.sin(a) * length
        p.limb('#5a4a46', x, y, x1, y1, width, width * .68)
        p.limb('#7d6a63', x - width * .3, y, x1 - width * .2, y1, width * .3, width * .18)
        if depth:
            for turn in ((-.62, .5) if depth < 3 else (-.75, .05, .7)):
                grow(x1, y1, a + turn + r.uniform(-.18, .18), length * r.uniform(.62, .78), width * .62, depth - 1)
    p.poly('#5a4a46', (w * .5 - 11, h - 2), (w * .5 - 4, h - 16), (w * .5 + 4, h - 16), (w * .5 + 12, h - 2), (w * .5 + 3, h - 6), (w * .5 - 3, h - 1))
    grow(w * .5, h - 8, -math.pi / 2 + r.uniform(-.1, .1), h * .3, 4.6, 4)
    return p


def crystal(name, w, h, spikes):
    p = Pic(name, w, h)
    for cx, top, r, lean in spikes:
        b, m = h - 6, top + (h - top) * .3
        p.poly('#c2243c', (cx - r, b), (cx - r + lean * .7, m), (cx + lean, top), (cx + r + lean * .7, m), (cx + r, b), (cx, h - 1))
        p.poly('#ee5b6c', (cx - r, b), (cx - r + lean * .7, m), (cx + lean, top), (cx - r * .15 + lean * .7, m + 5), (cx - r * .15, h - 2))
        p.poly('#ffc0c4', (cx - r + lean * .7, m), (cx + lean, top), (cx - r * .15 + lean * .7, m + 5))
        p.poly('#8f1730', (cx + r * .55 + lean * .7, m + 3), (cx + r + lean * .7, m), (cx + r, b), (cx + r * .5, h - 3))
    return p


def volcano():
    p = Pic('volcano', 430, 350)
    p.poly('#8d8078', (4, 338), (60, 262), (92, 196), (136, 92), (164, 40), (262, 34), (296, 100), (336, 190), (372, 262), (426, 340), (330, 332), (240, 348), (130, 334))
    p.poly('#b3a598', (4, 338), (60, 262), (92, 196), (136, 92), (164, 40), (204, 52), (176, 120), (150, 200), (128, 262), (110, 320))
    p.poly('#6f635d', (262, 34), (296, 100), (336, 190), (372, 262), (426, 340), (360, 330), (318, 244), (286, 176), (258, 100))
    for x, y, a, b in ((86, 236, 16, 70), (206, 176, 12, 84), (300, 220, 12, 78), (238, 120, 9, 60)): p.poly('#6f635d', (x, y), (x + a, y + b * .4), (x - a * .4, y + b), (x - a * .2, y + b * .4))
    p.oval('#5b4d49', 213, 40, 51, 13); p.oval('#f0662a', 213, 41, 43, 9); p.oval('#ffc04a', 213, 40, 28, 5)
    p.poly('#f0662a', (178, 44), (190, 82), (182, 128), (198, 170), (190, 204), (210, 172), (204, 126), (216, 88), (222, 134), (238, 160), (232, 108), (246, 78), (250, 44))
    p.poly('#ffc04a', (196, 46), (203, 90), (199, 132), (206, 100), (212, 76), (226, 92), (232, 46))
    return p


def conifer(name, w, h):
    p = Pic(name, w, h)
    p.poly('#7a5836', (w * .44, h - 18), (w * .56, h - 18), (w * .58, h - 1), (w * .42, h - 1))
    for i in range(4):
        t, b, r = h * (.0 + i * .19), h * (.36 + i * .185), w * (.2 + i * .095)
        p.poly('#7f8a4b', (w * .5, t), (w * .5 + r, b), (w * .5 + r * .4, b - 5), (w * .5, b + 3), (w * .5 - r * .4, b - 5), (w * .5 - r, b))
        p.poly('#626d3b', (w * .5, t), (w * .5 + r, b), (w * .5 + r * .4, b - 5), (w * .5, b + 3))
    return p


def cypress():
    p = Pic('cypress', 40, 96)
    p.poly('#7a5836', (17, 76), (23, 76), (24, 95), (16, 95))
    p.oval('#7f8a4b', 20, 48, 15, 38); p.poly('#7f8a4b', (8, 30), (20, 0), (32, 30))
    p.poly('#626d3b', (20, 2), (32, 32), (35, 50), (32, 70), (20, 86), (26, 54))
    return p


def flame():
    p = Pic('flame', 34, 52)
    p.oval('#4b4242', 17, 46, 15, 5)
    p.poly('#f0662a', (4, 40), (6, 24), (12, 28), (14, 4), (24, 22), (28, 18), (30, 40), (17, 50))
    p.poly('#ffc04a', (9, 41), (12, 30), (16, 32), (18, 18), (24, 34), (25, 42), (17, 48))
    return p


if __name__ == '__main__':
    os.makedirs(f'{ROOT}/public/assets/extra', exist_ok=True)
    path = f'{ROOT}/tools/sprites.json'
    sizes = json.load(open(path))
    for pic in (bare_tree('baretree1', 104, 100, 4), bare_tree('baretree2', 92, 88, 9), bare_tree('baretree3', 116, 104, 21), volcano(), conifer('conifer', 64, 112), cypress(), flame(),
                crystal('crystal1', 92, 108, [(26, 48, 13, -10), (68, 40, 14, 10), (46, 4, 18, 2)]), crystal('crystal2', 118, 74, [(20, 36, 11, -8), (92, 26, 14, 12), (42, 12, 14, -4), (66, 32, 12, 4)])):
        pic.save(sizes)
    json.dump(sizes, open(path, 'w'), indent=0)
