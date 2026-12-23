"""Lay out the big walkable maps from the cut-out sprites.

usage: python tools/build_maps.py [preview folder [map ...]]

Writes src/data/<map>.json (scenery, towns, quests, bridges) and public/assets/<map>/land.webp, a stack of
smooth grey fields (water, light sand, dark sand, road, snow, lava). The shader cuts each field at one half, which
keeps the edges sharp at every zoom. Sprite sizes come from tools/sprites.json. All units are map pixels.
"""
import json, math, os, re, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SIZE = json.load(open(f'{ROOT}/tools/sprites.json'))
LAYERS = ('water', 'light', 'dark', 'road', 'snow', 'lava')
Q = 4  # one field texel covers 4x4 map pixels


def spline(pts, step=6):
    """Catmull-Rom curve through the points, evenly sampled."""
    p = np.array([pts[0], *pts, pts[-1]], float)
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        n = max(2, int(np.hypot(*(c - b)) / step))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack([*out, p[-1:]])


def tinted(im, hue, sat, light, leaves):
    """The same colour change the sprite shader makes, for the preview."""
    a = np.asarray(im).astype(float); c, t = a[..., :3] / 255, math.radians(hue)
    grey = c.mean(2, keepdims=True)
    k = np.ones(3) / math.sqrt(3)
    turned = c * math.cos(t) + np.cross(np.broadcast_to(k, c.shape), c) * math.sin(t) + k * (c @ k)[..., None] * (1 - math.cos(t))
    m = np.clip((c[..., 1:2] - c[..., :1] + .02) / .08, 0, 1) if leaves else 1  # tree trunks keep their colour
    a[..., :3] = np.clip(c + ((grey + (turned - grey) * sat) * light - c) * m, 0, 1) * 255
    return Image.fromarray(a.astype(np.uint8))


class Map:
    def __init__(self, name, w, h, seed):
        self.name, self.w, self.h = name, w, h
        self.rng = np.random.default_rng(seed)
        self.items, self.keep, self.bridges = [], [], []
        self.f = {k: np.zeros((h // Q, w // Q), np.float32) for k in LAYERS}
        self.tints = {}  # sprite name pattern -> hue turn in degrees, saturation and brightness factors

    # --- ground ---
    def noise(self, scale):
        s = scale / Q
        n = cv2.GaussianBlur(self.rng.standard_normal((self.h // Q, self.w // Q)).astype(np.float32), (0, 0), s, sigmaY=s * .45)
        return n / n.std()

    def patches(self, key, scale, cut):
        self.f[key] = np.maximum(self.f[key], np.clip(.5 + (self.noise(scale) - cut) * .8, 0, 1))

    def fill(self, key, pts):
        cv2.fillPoly(self.f[key], [np.int32(np.array(pts) / Q * 16)], 1, cv2.LINE_AA, 4)

    def line(self, key, curve, width):
        cv2.polylines(self.f[key], [np.int32(curve / Q * 16)], False, 1, round(width / Q), cv2.LINE_AA, 4)

    def smooth(self, key, s):
        self.f[key] = cv2.GaussianBlur(self.f[key], (0, 0), s)

    def at(self, key, x, y):
        return self.f[key][min(self.h // Q - 1, max(0, int(y / Q))), min(self.w // Q - 1, max(0, int(x / Q)))]

    def wet(self, x, y): return max(self.at('water', x, y), self.at('lava', x, y))

    def roads(self, routes, width=46):
        """Draw the roads and put a bridge wherever one crosses a river."""
        self.lines = [spline(r) for r in routes]
        for c in self.lines:
            self.line('road', c, width)
            wet = [self.wet(*p) > .3 for p in c] + [False]
            start = None
            for i, w in enumerate(wet):
                if w and start is None: start = i
                if not w and start is not None:
                    a, b = c[max(0, start - 1)], c[min(len(c) - 1, i)]
                    mid, d = (a + b) / 2, b - a
                    if all(math.hypot(mid[0] - o['x'], mid[1] - o['y']) > 90 for o in self.bridges):
                        self.bridges.append(dict(x=round(mid[0]), y=round(mid[1]), len=round(math.hypot(*d) + 34), deg=round(math.degrees(math.atan2(d[1], d[0])))))
                    start = None
        self.track = np.vstack(self.lines)

    # --- scenery ---
    def put(self, tex, cx, base, s=1., flip=False, kind='prop', lift=0, tint=None):
        w, h = SIZE[tex][:2]
        o = dict(tex=tex, x=round(cx - w * s / 2), base=round(base), w=round(w * s), h=round(h * s), kind=kind, lift=lift, flip=int(flip))
        t = tint or next((v for k, v in self.tints.items() if re.search(k, tex)), None)
        if t: o['tint'] = [*t, int(bool(re.search('tree|forest|wood|bush|grove|pines', tex)))]
        self.items.append(o)

    def check(self, spots):
        """Warn about hand-placed scenery that stands on a road or hides a monster."""
        for o in self.items:
            if o['kind'] != 'prop': continue
            x0, x1, b, h, t = o['x'] + o['w'] * .1, o['x'] + o['w'] * .9, o['base'], o['h'], self.track
            on = (t[:, 0] > x0 - 20) & (t[:, 0] < x1 + 20) & (t[:, 1] > b - h * .8) & (t[:, 1] < b + 24)
            hid = [i + 1 for i, (x, y) in enumerate(spots) if x0 - 110 < x < x1 + 110 and b - h * .9 < y < b + 130]
            if on.any() or hid: print('  ', self.name, o['tex'], o['x'] + o['w'] // 2, b, 'road' if on.any() else '', hid or '')

    def clear(self, x, y, r):
        self.keep.append((x, y, r))

    def free(self, tex, cx, base, s, gap):
        w, h = SIZE[tex][0] * s, SIZE[tex][1] * s
        x0, x1, y0, y1 = cx - w / 2, cx + w / 2, base - h * .42, base
        if x0 < 20 or x1 > self.w - 20 or base - h < 0 or y1 > self.h - 30: return False
        for u in np.linspace(x0 - 30, x1 + 30, 7):
            if max(self.wet(u, v) for v in (y0 - 20, base - 10, base + 30)) > .15: return False
        # stay off the road and do not hide it either
        t = self.track
        if ((t[:, 0] > x0 - 34) & (t[:, 0] < x1 + 34) & (t[:, 1] > base - h * .72) & (t[:, 1] < base + 40)).any(): return False
        for x, y, r in self.keep:
            if x0 - r < x < x1 + r and base - h - r * .4 < y < base + r: return False
        for o in self.items:
            if o['kind'] != 'prop': continue
            if x0 - gap < o['x'] + o['w'] and x1 + gap > o['x'] and y0 - gap * .6 < o['base'] and y1 + gap * .6 > o['base'] - o['h'] * .42: return False
        return True

    def scatter(self, n, pick, gap=26):
        """Try n random spots; pick(x, y) names the sprites that grow there."""
        for _ in range(n):
            x, y = self.rng.uniform(40, self.w - 40), self.rng.uniform(120, self.h - 40)
            names = pick(x, y)
            if not names: continue
            tex, s, flip = names[self.rng.integers(len(names))], self.rng.uniform(.88, 1.15), self.rng.random() < .5
            if self.free(tex, x, y, s, gap): self.put(tex, x, y, s, flip)

    def sky(self, clouds, n, birds=(), m=0, spots=()):
        for i in range(n):
            for _ in range(40):  # from the camera a cloud covers what lies about 200 px behind it; keep that off the monsters
                x, y = (i + self.rng.uniform(.2, .8)) * self.w / n, self.rng.uniform(.12, .95) * self.h
                if all(abs(x - u) > 330 or abs(y - 140 - v) > 210 for u, v in spots): break
            self.put(clouds[i % len(clouds)], x, y, 1.1, kind='cloud', lift=int(self.rng.uniform(260, 340)))
        for i in range(m): self.put(birds[i % len(birds)], (i + self.rng.uniform(.2, .8)) * self.w / m, self.rng.uniform(.2, .9) * self.h, kind='birds', lift=70)

    # --- output ---
    def save(self, extra, preview, marks):
        self.items.sort(key=lambda o: o['base'])
        stack = np.vstack([self.f[k] for k in LAYERS])
        os.makedirs(f'{ROOT}/public/assets/{self.name}', exist_ok=True)
        Image.fromarray((np.clip(stack, 0, 1) * 255).astype(np.uint8)).convert('RGB').save(f'{ROOT}/public/assets/{self.name}/land.webp', quality=88, method=6)
        json.dump(dict(size=[self.w, self.h], items=self.items, bridges=self.bridges, **extra), open(f'{ROOT}/src/data/maps/{self.name}.json', 'w'), separators=(',', ':'))
        print(f'{self.name:7}', len(self.items), 'items', len(self.bridges), 'bridges', os.path.getsize(f'{ROOT}/public/assets/{self.name}/land.webp') // 1024, 'kB land')
        if preview: self.preview(preview, marks)

    def preview(self, folder, marks):
        col = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in json.load(open(f'{ROOT}/src/data/palettes.json'))[self.name].items()}
        k = 2
        im = np.zeros((self.h // Q, self.w // Q, 3)) + col['base']
        for n in ('dark', 'light', 'snow', 'road', 'water', 'lava'): im[self.f[n] > .5] = col[n]
        o = Image.fromarray(im.astype(np.uint8)).resize((self.w // k, self.h // k))
        d = ImageDraw.Draw(o)
        for b in self.bridges:
            a = math.radians(b['deg']); u = np.array([math.cos(a), math.sin(a)]) * b['len'] / 2
            d.line([((b['x'] - u[0]) / k, (b['y'] - u[1]) / k), ((b['x'] + u[0]) / k, (b['y'] + u[1]) / k)], fill=(150, 95, 50), width=46 // k)
        for i in self.items:
            if i['kind'] in ('cloud', 'birds'): continue
            s = Image.open(f"{ROOT}/public/assets/{i['tex']}.webp").convert('RGBA').resize((max(1, i['w'] // k), max(1, i['h'] // k)))
            if i['flip']: s = s.transpose(Image.FLIP_LEFT_RIGHT)
            if 'tint' in i: s = tinted(s, *i['tint'])
            o.paste(s, (i['x'] // k, (i['base'] - i['h'] - i['lift']) // k), s)
        for name, x, y in marks:
            d.ellipse((x / k - 7, y / k - 7, x / k + 7, y / k + 7), fill=(230, 30, 60)); d.text((x / k + 9, y / k - 6), name, fill=(120, 0, 40))
        o.save(f'{folder}/map_{self.name}.png')


def world(preview):
    m = Map('world', 4800, 3000, 7)
    towns = dict(golang=(620, 900), css=(2560, 730), kotlin=(3780, 930), swift=(2330, 1640), perl=(1330, 1880), vb=(430, 1700),
                 java=(700, 2660), php=(2250, 2660), ruby=(3440, 2360), python=(4250, 1850))
    t = towns
    m.patches('light', 170, .55); m.patches('dark', 120, 1.05)
    m.fill('water', [(3050, -50), (3150, 120), (3480, 230), (3790, 330), (3990, 520), (3930, 720), (4010, 900), (4330, 1000), (4440, 1200), (4340, 1400), (4500, 1560), (4900, 1610), (4900, -50)])
    m.smooth('water', 14)
    m.fill('water', cv2.ellipse2Poly((1720, 1180), (210, 88), 0, 0, 360, 8)); m.fill('water', cv2.ellipse2Poly((1880, 1230), (120, 60), 0, 0, 360, 8))
    m.fill('water', cv2.ellipse2Poly((632, 2520), (104, 44), 4, 0, 360, 8))
    m.smooth('water', 3.2)
    m.roads([
        [t['golang'], (780, 1060), (1010, 1180), (1120, 1450), (1040, 1700), (1180, 1870), t['perl']],
        [t['golang'], (950, 960), (1300, 880), (1650, 920), (2050, 820), t['css']],
        [t['css'], (2900, 800), (3250, 900), (3520, 990), t['kotlin']],
        [t['css'], (2730, 950), (2620, 1250), (2720, 1500), (2560, 1690), t['swift']],
        [t['swift'], (2050, 1760), (1750, 1720), (1550, 1870), t['perl']],
        [t['perl'], (1050, 1970), (760, 1860), t['vb']],
        [t['perl'], (1300, 2150), (1080, 2350), (980, 2600), t['java']],
        [t['java'], (1000, 2790), (1500, 2730), (1850, 2780), t['php']],
        [t['php'], (2650, 2740), (3000, 2620), (3150, 2420), t['ruby']],
        [(2560, 1690), (2900, 1800), (3050, 2050), (3150, 2420)],
        [t['kotlin'], (3700, 1200), (3850, 1450), (4000, 1750), t['python']],
        [t['python'], (4150, 2100), (3850, 2310), t['ruby']],
    ])
    for x, y in towns.values():
        cv2.ellipse(m.f['road'], (x // Q, y // Q), (30, 13), 0, 0, 360, 1, -1); m.clear(x, y, 130)
    m.smooth('road', 2.2)

    w = 'world/'
    m.put(w + 'obelisk', 620, 800); m.put(w + 'tree1', 440, 790); m.put(w + 'tree3', 800, 800); m.put(w + 'tree4', 460, 690); m.put(w + 'tree5', 790, 690); m.put(w + 'tree2', 370, 860)
    m.put(w + 'cavehill', 2560, 630); m.put(w + 'forestM', 2735, 640)
    m.put(w + 'lighthouse', 3780, 832)
    m.put(w + 'castle', 2330, 1545)
    m.put(w + 'perlhill', 1330, 1785)
    m.put('golang/peak', 430, 1590, .95); m.put('golang/peak', 210, 1530, .8, True); m.put('golang/peak', 640, 1520, .72)
    ox, oy = 700 - 288, 2570 - 895  # the oasis keeps its own arrangement
    for n, cx, base in (('oasis', 288, 895), ('palm3', 124, 908), ('palm2', 139, 895), ('palm1', 110, 846), ('palm5', 434, 988), ('palm6', 356, 951)): m.put(w + n, cx + ox, base + oy)
    m.put(w + 'dome', 2250, 2560)
    m.put(w + 'skycastle', 3440, 2262, kind='float', lift=26)
    m.put(w + 'cave', 4250, 1752, 1.15); m.put(w + 'pines', 4440, 1745); m.put(w + 'pines', 4080, 1680, flip=True); m.put(w + 'pines', 4500, 1850)
    m.put(w + 'seatower', 4420, 560, 1.2, kind='sea'); m.put(w + 'boat', 4170, 800, kind='boat'); m.put(w + 'boat', 4640, 1240, .9, True, kind='boat'); m.put(w + 'boat', 3560, 170, .7, True, kind='boat')
    m.put(w + 'balloon', 2870, 2030, 1.15, kind='balloon'); m.clear(2870, 2010, 70)
    # the northern range, two rows deep
    for i, x in enumerate(range(160, 3000, 235)): m.put(w + ['peakC', 'peakD', 'peakE'][i % 3], x, 262 + 22 * math.sin(i * 2.1), 1.05, i % 2 == 1)
    for i, x in enumerate(range(300, 2900, 330)): m.put(w + ['peakE', 'peakC', 'peakD'][i % 3], x, 420 + 40 * math.sin(i * 1.7), 1, i % 2 == 0)
    for n, x, y, f in (('hamlet2', 1180, 1010, 0), ('hamlet3', 1500, 800, 0), ('hamlet4', 3060, 730, 0), ('hamlet5', 2880, 1240, 1), ('hamletNW', 900, 1560, 0), ('hamlet6', 1560, 2560, 0),
                       ('hamlet5', 3560, 1500, 0), ('hamlet3', 2700, 2560, 1), ('hamlet2', 3680, 2620, 1), ('hamlet6', 1820, 1580, 1), ('hamlet4', 4400, 2230, 1), ('hamletNW', 3330, 1740, 0)):
        m.put(w + n, x, y, 1.05, f)

    def pick(x, y):
        a = lambda *n: [w + i for i in n]
        if y < 620: return a('forestM', 'grove4') if y > 480 else None
        if x < 1250 and y < 1330: return a('tree1', 'tree2', 'tree3', 'tree4', 'tree5', 'tree3', 'tree4')
        if x < 1500 and y > 2080: return a('palm1', 'palm4', 'palm5', 'palm9', 'palm4', 'palm1', 'palm5', 'rocks2')
        if x > 3650 and y > 1450: return a('pines', 'pines', 'grove4', 'rocks1', 'forestM')
        if y > 2400: return a('palm9', 'palm4', 'grove1', 'grove4', 'forestM', 'grove6')
        return a('forestM', 'forestM', 'grove1', 'grove4', 'grove5', 'grove6', 'grove4', 'rocks2')
    m.scatter(2600, pick, 46)
    m.sky([w + f'cloud{i}' for i in (1, 2, 3, 4, 5)], 13, [w + f'birds{i}' for i in (1, 2, 3, 5)], 12)
    m.save(dict(spots={k: list(v) for k, v in towns.items()}, start=[2560, 1790]), preview, [(k, *v) for k, v in towns.items()])


def golang(preview):
    m = Map('golang', 3600, 2400, 11)
    q = {1: (2650, 2070), 2: (2350, 1560), 3: (1350, 1960), 4: (620, 2100), 5: (1250, 1370), 6: (560, 1140), 7: (1180, 690), 8: (2060, 860), 9: (2950, 700), 10: (3120, 1510)}
    m.patches('light', 150, .9); m.patches('dark', 130, .7)
    m.fill('snow', [(-50, -50), (3650, -50), (3650, 900), (3350, 820), (3250, 960), (2900, 830), (2600, 900), (2350, 640), (2000, 560), (1750, 640), (1500, 560), (1300, 800), (900, 720), (760, 860), (420, 720), (-50, 800)])
    m.smooth('snow', 12); m.f['snow'] = np.clip(m.f['snow'] + m.noise(70) * .13, 0, 1)
    for r in ([(-60, 1350), (400, 1325), (780, 1400), (1000, 1260), (850, 1010), (1010, 840), (1480, 900), (1740, 710), (1500, 490), (1800, 340), (2200, 250), (2150, -60)],
              [(2010, 1690), (2300, 1800), (2700, 1730), (3000, 1850), (3300, 1760), (3660, 1800)],
              [(-60, 1790), (400, 1750), (850, 1780), (1010, 1950), (890, 2150), (1000, 2460)]):
        m.line('water', spline(r), 40)
    m.fill('water', cv2.ellipse2Poly((1990, 1690), (120, 52), 0, 0, 360, 8))
    m.smooth('water', 2.4)
    m.roads([
        [(1800, 2290), (2150, 2200), (2650, 2130)],
        [(1800, 2290), (1750, 2050), (1690, 1700), (1740, 1410), (1880, 1150), (2060, 920)],
        [(1740, 1410), (2050, 1500), (2350, 1620)],
        [(2350, 1620), (2720, 1530), (3120, 1570)],
        [(2650, 2130), (2950, 2030), (3060, 1780), (3120, 1570)],
        [(1750, 2050), (1350, 2020), (1120, 2090), (850, 2100), (620, 2160)],
        [(1350, 2020), (1300, 1700), (1250, 1430)],
        [(1250, 1430), (1500, 1480), (1740, 1410)],
        [(1250, 1430), (1060, 1390), (800, 1230), (560, 1200)],
        [(560, 1200), (640, 960), (850, 780), (1180, 750)],
        [(1180, 750), (1430, 720), (1680, 800), (2060, 920)],
        [(2060, 920), (2450, 900), (2750, 790), (2950, 760)],
        [(2950, 760), (3170, 1000), (3080, 1300), (3120, 1570)],
    ], 40)
    for x, y in q.values():
        cv2.ellipse(m.f['road'], (x // Q, (y + 45) // Q), (34, 13), 0, 0, 360, 1, -1); m.clear(x, y, 150)
    m.clear(1800, 2290, 170)
    m.smooth('road', 2)

    g = 'golang/'
    m.put(g + 'capital', 250, 1040, 1.15); m.put(g + 'city', 230, 1990, 1.1)
    m.put(g + 'villageN', 1900, 780, 1.1); m.put(g + 'village2', 1500, 1290, 1.1); m.put(g + 'village3', 3370, 1470, 1.1); m.put(g + 'village2', 2330, 2010, 1.05, True); m.put(g + 'village3', 2590, 720, 1.05, True)
    m.put(g + 'forest4', 2540, 1330); m.put(g + 'forest3', 2790, 1420, .9); m.put(g + 'forest5', 2260, 1390, .9)
    m.put(g + 'peak', 640, 1700, 1.05); m.put(g + 'peak', 2790, 480, 1.25, True); m.put(g + 'peak', 3120, 430, 1.35); m.put(g + 'peak', 3400, 560, 1.1, True); m.put(g + 'pinesE', 3330, 810, .9)
    m.put(g + 'peak', 200, 520, 1.3); m.put(g + 'peak', 520, 440, 1.2, True); m.put(g + 'peak', 860, 500, 1.1); m.put(g + 'peak', 1200, 380, 1.1, True)
    m.put(g + 'peak', 2420, 400, 1); m.put(g + 'pinesA', 420, 700, .85); m.put(g + 'pinesA', 1080, 560, .7)
    m.put(g + 'pinesN', 1640, 260, 1.05); m.put(g + 'pinesN', 1980, 520); m.put(g + 'pinesN', 2230, 560, .95, True); m.put(g + 'swamp', 3428, 2330)

    def pick(x, y):
        a = lambda *n: [g + i for i in n]
        if m.at('snow', x, y) > .45: return a('pinesN', 'pinesN', 'pinesA')
        return a('woodS', 'woodE', 'woodSW', 'forest5', *[f'tree{i}' for i in (1, 2, 3, 5, 7, 9, 12, 13, 14, 15)], *[f'bush{i}' for i in range(1, 6)])
    for n, x, y in (('label-capital', 262, 1090), ('label-city', 420, 1990), ('label-village', 1905, 815), ('label-village', 1500, 1328), ('label-village', 3370, 1505)): m.put(g + n, x, y, kind='label'); m.clear(x, y - 10, 70)
    m.scatter(2200, pick, 44)
    m.sky([g + f'cloud{i}' for i in range(1, 6)], 10)
    m.save(dict(spots={str(k): list(v) for k, v in q.items()}, start=[1800, 2210], exit=[1800, 2325]), preview, [(str(k), *v) for k, v in q.items()])


def town(name, seed, spots, start, routes, land, build, pick, clouds=9, birds=0, tints=None, n=1700, gap=46, names=()):
    """One language map: 3400x2300, eight quests, a signpost at the south edge."""
    m = Map(name, 3400, 2300, seed)
    m.tints = tints or {}
    m.patches('light', 150, .8); m.patches('dark', 130, .85)
    land(m)
    at = {'S': (start, 2190), **{i + 1: (x, y + 45) for i, (x, y) in enumerate(spots)}}
    m.roads([[at.get(p, p) if not isinstance(p, tuple) else p for p in r] for r in routes], 40)
    for x, y in spots:
        cv2.ellipse(m.f['road'], (x // Q, (y + 45) // Q), (34, 13), 0, 0, 360, 1, -1); m.clear(x, y, 150)
    m.clear(start, 2190, 170)
    m.smooth('road', 2)
    build(m)
    m.check(spots)
    # a name lies below the monster that lives there, or at a point of its own
    names = [(t[0], *t[1]) if isinstance(t[1], tuple) else (t[0], spots[t[1] - 1][0] + t[2], spots[t[1] - 1][1] + 142) for t in names]
    for text, x, y in names: m.clear(x, y, 100)
    m.scatter(n, lambda x, y: pick(m, x, y), gap)
    m.sky([f'world/cloud{i}' for i in range(1, 6)], clouds, [f'world/birds{i}' for i in (1, 2, 3, 5)], birds, spots)
    m.save(dict(spots={str(i + 1): list(v) for i, v in enumerate(spots)}, start=[start, 2110], exit=[start, 2225], names=[list(v) for v in names]), PREVIEW, [(str(i + 1), *v) for i, v in enumerate(spots)] + [v for v in names])


def river(m, key, width, *lines):
    for r in lines: m.line(key, spline(r), width)


def lake(m, x, y, rx, ry, key='water'): m.fill(key, cv2.ellipse2Poly((x, y), (rx, ry), 0, 0, 360, 8))


def java(_):
    def land(m): lake(m, 3010, 1960, 190, 70); lake(m, 2850, 1990, 110, 45); m.smooth('water', 3)

    def build(m):
        w = 'world/'
        m.put(w + 'castle', 2500, 1405, 1.25); m.put(w + 'peakD', 170, 1130, 1.15); m.put(w + 'peakC', 640, 1160, .9, True)
        m.put(w + 'peakC', 760, 840, 1.1); m.put(w + 'peakE', 990, 770, .9, True)
        for x, y, s in ((1560, 330, 1.7), (1800, 380, 1.9), (2050, 320, 1.6)): m.put(w + 'forestM', x, y, s)
        m.put(w + 'cave', 2900, 455, 1.7); m.put(w + 'peakD', 3180, 430, 1, True); m.put('extra/crystal1', 2760, 480, .8, tint=[200, 1, 1.15]); m.put('extra/crystal2', 3040, 480, .8, tint=[200, 1, 1.15])
        m.put('golang/tree2', 1750, 1010, 3); m.put(w + 'cavehill', 1180, 1650, 1.2); m.put(w + 'perlhill', 1450, 1500, .9)
        m.put(w + 'hamlet6', 480, 500, 1.2); m.put(w + 'hamlet3', 2150, 2010, 1.1); m.put(w + 'balloon', 1290, 1320, 1.2, kind='balloon', tint=[210, 1, 1.1])

    def pick(m, x, y):
        if x > 2350 and y > 1650: return ['world/palm1', 'world/palm4', 'world/palm5', 'world/palm9']
        if y > 1750: return ['world/palm4', 'world/palm9', 'world/rocks2', 'world/grove1']
        return ['world/grove1', 'world/grove4', 'world/grove6', 'world/rocks2', 'world/forestM', 'world/palm1', 'world/palm9']
    town('java', 21, [(2500, 1530), (1750, 1830), (900, 1800), (520, 1290), (1150, 1000), (1750, 1110), (480, 590), (2900, 570)], 1700, [
        ['S', (1730, 2030), 2], [2, (2150, 1850), 1], [2, (1300, 1950), 3], [3, (650, 1600), 4], [4, (830, 1230), 5], [5, (1450, 1120), 6], [6, (2100, 1300), 1],
        [4, (380, 950), 7], [7, (900, 540), (1300, 560), (1900, 600), (2450, 700), 8], [8, (3050, 1050), (2900, 1450), 1]], land, build, pick, names=[('Lonely Desert', 3, 0), ('Spelltower', 4, -170), ('Huge Branch', 6, 0), ('Crystal Den', 8, -60), ('Tooki', 7, -210), ('Ghost Castle', 1, 130)], birds=5)


def kotlin(_):
    def land(m):
        m.fill('water', [(-50, 1420), (420, 1440), (760, 1560), (930, 1800), (1290, 2030), (1480, 2350), (-50, 2350)]); m.smooth('water', 10)
        river(m, 'lava', 44, [(1520, 930), (1250, 1000), (900, 960), (450, 1020), (-60, 1000)], [(1700, 940), (2050, 1130), (2500, 1090), (2900, 1190), (3460, 1120)], [(1610, 960), (1650, 1250), (1420, 1520), (1100, 1560), (820, 1640)])
        m.smooth('lava', 2.4)

    def build(m):
        w = 'world/'
        m.put('extra/volcano', 1610, 965, 1.25)
        m.put(w + 'cloud1', 1610, 700, 1.2, kind='cloud', lift=330, tint=[0, .1, 1.05]); m.put(w + 'cloud5', 1680, 690, 1.3, kind='cloud', lift=440, tint=[0, .1, 1.05])
        m.put(w + 'seatower', 420, 1960, 1.4, kind='sea'); m.put(w + 'boat', 980, 2140, kind='boat'); m.put(w + 'boat', 230, 1660, .8, True, kind='boat')
        m.put(w + 'castle', 2950, 610, 1.3); m.put(w + 'peakD', 3220, 560, 1.2); m.put(w + 'peakC', 2620, 470, 1.1, True); m.put(w + 'cave', 3130, 960, 1.4)
        m.put(w + 'hamletNW', 420, 500, 1.3); m.put(w + 'hamlet2', 2150, 440, 1.4); m.put(w + 'hamlet3', 2420, 1620, 1.2); m.put(w + 'hamlet6', 1700, 1730, 1.1); m.put(w + 'balloon', 720, 1330, 1.3, kind='balloon', tint=[170, 1, 1.15])

    def pick(m, x, y):
        near = min(np.hypot(m.lava[:, 0] - x, m.lava[:, 1] - y))
        if near < 330: return ['extra/baretree1', 'extra/baretree2', 'extra/baretree3']
        return ['world/grove1', 'world/grove4', 'world/grove5', 'world/tree1', 'world/tree3', 'world/tree4', 'world/tree5', 'world/forestM']
    Map.lava = np.vstack([spline(r) for r in ([(1520, 930), (900, 960), (-60, 1000)], [(1700, 940), (2500, 1090), (3460, 1120)], [(1610, 960), (1650, 1250), (820, 1640)])])
    town('kotlin', 22, [(2100, 1880), (2800, 1640), (1950, 1410), (2950, 730), (2150, 560), (1000, 560), (420, 610), (980, 1240)], 2300, [
        ['S', (2220, 2040), 1], [1, (2450, 1800), 2], [1, (1980, 1650), 3], [2, (3060, 1380), (2850, 1050), 4], [4, (2600, 690), 5], [5, (1700, 430), (1300, 470), 6], [6, 7],
        [6, (1100, 850), 8], [3, (1700, 1530), (1300, 1400), 8]], land, build, pick, names=[('Smoky City', 7, 0), ('Farvillage', 5, 0), ('Kings View', 4, -190), ('Stone Maze', (3130, 1000)), ('Shorefarm', (2420, 1660)), ('Waterport', (420, 2000))], birds=5,
        tints={'peak|cave$|castle|perlhill': [0, .18, .82], 'forestM': [35, .5, .95]})


def css(_):
    def land(m):
        m.fill('water', [(1900, 1870), (2350, 1880), (2800, 1740), (3460, 1760), (3460, 2350), (1900, 2350), (1820, 2060)]); m.smooth('water', 9)
        river(m, 'water', 62, [(-60, 1020), (420, 1010), (860, 1100), (830, 1420), (1080, 1720), (1500, 1760), (1960, 1960)]); m.smooth('water', 2.4)

    def build(m):
        w = 'world/'
        m.put(w + 'castle', 1700, 590, 1.35)
        for x, y in ((1520, 640), (1880, 640), (1700, 660)): m.put(w + 'cloud1', x, y, .9, kind='cloud', lift=30)
        m.put(w + 'lighthouse', 2300, 1800, 1.3); m.put(w + 'seatower', 2850, 2080, 1.4, kind='sea'); m.put(w + 'boat', 3200, 1960, kind='boat'); m.put(w + 'boat', 2380, 2160, .8, True, kind='boat')
        m.put(w + 'cave', 260, 1600, 1.8); m.put(w + 'peakD', 300, 420, 1.2); m.put(w + 'peakC', 560, 380, 1)
        for x, y in ((3130, 330), (3260, 560), (3180, 800), (3300, 1010), (2960, 300)): m.put(w + 'forestM', x, y, 1.6, tint=[-30, .8, .85])
        for t, x, y in (('hamlet2', 1000, 520), ('hamlet5', 2450, 670), ('hamletNW', 2160, 1370), ('hamlet4', 2700, 1160), ('hamlet6', 1220, 1330), ('hamlet3', 2120, 960), ('hamlet5', 400, 2060)): m.put(w + t, x, y, 1.2)
        m.put(w + 'balloon', 580, 930, 1.5, kind='balloon', tint=[130, 1, 1.2])

    def pick(m, x, y):
        if y < 420: return ['world/palm1', 'world/palm9', 'world/grove1', 'world/grove4']
        return ['world/tree1', 'world/tree3', 'world/tree4', 'world/tree5', 'world/tree1', 'world/grove1', 'world/grove5', 'world/forestM']
    town('css', 23, [(500, 1740), (1480, 1440), (2200, 1500), (2980, 1330), (2450, 800), (1700, 760), (900, 650), (2850, 560)], 950, [
        ['S', (700, 1980), 1], ['S', (1220, 1930), (1330, 1640), 2], [2, (1850, 1540), 3], [3, (2600, 1450), 4], [4, (3010, 1000), 8], [8, (2650, 700), 5], [5, (2080, 850), 6], [6, (1300, 760), 7],
        [7, (1150, 1010), 2], [3, (2380, 1150), 5], [1, (430, 1350), (480, 880), 7]], land, build, pick, names=[('Skullrock', 1, -130), ('Palmvillage', 7, -90), ('Sky High Castle', 6, 0), ('Watchtower', 5, 180), ('Riverfort', (400, 2105)), ('Litetower', (2300, 1845)), ('Wetport', (2850, 2125))], clouds=12, birds=4,
        tints={'peak|cave$': [0, .2, .85], 'forestM': [35, .45, .95], 'castle': [0, .45, .95]})


def perl(_):
    def land(m): lake(m, 2330, 1330, 170, 66); lake(m, 760, 1130, 130, 50); m.smooth('water', 3)

    def build(m):
        w = 'world/'
        for i, x in enumerate(range(150, 3400, 250)): m.put(w + ['peakC', 'peakD', 'peakE'][i % 3], x, 300 + 40 * math.sin(i * 2.3), 1.2, i % 2 == 1)
        for i, x in enumerate((760, 1580, 2480, 3060)): m.put(w + ['peakE', 'peakC', 'peakD', 'peakE'][i], x, 520, 1.05, i % 2 == 0)
        m.put('extra/volcano', 260, 560, .7); m.put('golang/tree2', 1700, 1260, 2.8)
        m.put(w + 'peakD', 250, 1900, 1.4); m.put(w + 'peakC', 3150, 1420, 1.1); m.put(w + 'peakE', 3200, 2080, 1.2, True); m.put(w + 'perlhill', 2560, 840, 1, tint=[0, .15, .75]); m.put(w + 'perlhill', 1450, 690, .8, True, tint=[0, .15, .75])
        for t, x, y in (('hamletNW', 560, 1390), ('hamlet2', 1180, 1720), ('hamlet5', 2650, 1590), ('hamlet6', 1100, 800), ('hamlet4', 2880, 890), ('hamlet3', 2080, 1900)): m.put(w + t, x, y, 1.3)
        m.put(w + 'balloon', 180, 1270, 1.5, kind='balloon', tint=[110, 1.3, 1.1])

    def pick(m, x, y):
        if x < 1100 and 1000 < y < 1700: return ['golang/tree7', 'golang/tree12', 'golang/tree5', 'world/grove1']
        return ['world/forestM', 'world/forestM', 'world/grove1', 'world/grove4', 'world/grove5', 'world/grove6', 'extra/conifer', 'world/rocks2']
    town('perl', 24, [(1200, 1850), (520, 1530), (1700, 1380), (2620, 1710), (2850, 1020), (2050, 740), (1130, 920), (420, 760)], 1900, [
        ['S', (1550, 2080), 1], ['S', (2200, 2010), 4], [1, (850, 1800), 2], [1, (1420, 1600), 3], [3, (2150, 1580), 4], [4, (2920, 1450), 5], [5, (2450, 960), 6], [6, (1600, 860), 7], [7, (750, 900), 8], [3, (1380, 1180), 7], [2, (380, 1150), 8]],
        land, build, pick, names=[('Eldy Tower', 7, -130), ('East Rage', 2, -100), ('Wooden Rage', 1, -130), ('Dolman Tower', 4, 140)], birds=5, tints={'peak': [0, .1, .52], 'rocks': [0, .15, .75], 'forestM': [-18, .9, 1.05], 'golang/tree(7|12|5)': [-75, .75, .95]})


def python(_):
    def land(m):
        m.fill('snow', [(1500, -50), (1700, 160), (2100, 250), (2350, 420), (2800, 380), (3100, 520), (3460, 480), (3460, -50)]); m.smooth('snow', 12); m.f['snow'] = np.clip(m.f['snow'] + m.noise(60) * .13, 0, 1)
        river(m, 'water', 46, [(-60, 1130), (500, 1170), (1200, 1210), (1800, 1310), (2350, 1210), (2850, 1010)]); lake(m, 2950, 970, 250, 105); m.smooth('water', 2.4)

    def build(m):
        w, g, blue = 'world/', 'golang/', [165, .5, 1]
        m.put(g + 'capital', 3000, 1420, 1.25, tint=blue); m.put(g + 'city', 600, 1540, 1.1, tint=blue); m.put(g + 'capital', 440, 690, .95, True, tint=blue); m.put(g + 'city', 2170, 1600, .95, True, tint=blue); m.put(g + 'villageN', 2650, 420, 1.6)
        for x, y, s in ((160, 420, 1), (400, 330, .9), (250, 640, .7), (2230, 990, .6), (2010, 1020, .5), (1150, 2070, .7), (3180, 2130, 1), (2860, 2160, .8), (2620, 1960, .5), (1240, 1480, .5)): m.put(g + 'peak', x, y, s, x % 3 == 0)
        for x, y in ((3130, 330), (3300, 420), (2980, 280)): m.put(g + 'pinesA', x, y, .7)
        for x, y in ((1000, 1420), (330, 1960), (1900, 1520)): m.put(g + 'forest3', x, y, .7)

    def pick(m, x, y):
        if m.at('snow', x, y) > .45: return ['extra/conifer', 'golang/pinesN']
        return ['extra/conifer', 'extra/cypress', 'extra/cypress', 'golang/tree14', 'golang/tree11', 'golang/tree5', 'golang/woodS', 'golang/bush3']
    town('python', 25, [(800, 1760), (1520, 1660), (2350, 1720), (3000, 1540), (1580, 900), (650, 810), (1180, 470), (2550, 560)], 1900, [
        ['S', (1700, 1960), 2], ['S', (2150, 1960), 3], [2, (1150, 1760), 1], [3, (2700, 1660), 4], [1, (330, 1500), (430, 1100), 6], [2, (1620, 1300), 5], [5, (1100, 960), 6], [5, (2050, 780), 8], [6, (850, 560), 7], [7, (1800, 520), 8], [3, (2520, 1350), (2380, 980), 8]],
        land, build, pick, clouds=8, birds=4, tints={'golang/(tree|forest|wood|bush)': [-22, .5, .82], 'golang/peak': [0, 1, .78], 'pinesA|pinesN': [-80, .6, 1]})


def vb(_):
    line = [(2330, -60), (2260, 280), (1780, 480), (1900, 790), (1480, 1040), (1260, 1340), (720, 1480), (520, 1880), (330, 2360)]

    def land(m):
        m.fill('snow', [*spline(line, 30), (3460, 2360), (3460, -60)])
        river(m, 'water', 58, line); lake(m, 1650, 260, 130, 50); lake(m, 2620, 330, 170, 66); m.smooth('water', 2.4); m.smooth('snow', 2)

    def build(m):
        w, g, black = 'world/', 'golang/', [180, .22, .34]
        m.put(g + 'capital', 3190, 1290, 1.35, tint=black); m.put(g + 'city', 2300, 1680, 1.15, tint=black); m.put(g + 'city', 2600, 610, 1, True, tint=black)
        for x, y in ((2830, 1300), (3340, 1340), (2150, 1720), (2450, 1730), (2440, 640), (2740, 650), (2560, 1130), (2160, 1330)): m.put('extra/flame', x, y, 1.1)
        m.put(g + 'capital', 1330, 500, 1, tint=[165, .55, 1]); m.put(w + 'hamlet4', 670, 950, 1.4); m.put(w + 'hamlet2', 1750, 170, 1.2); m.put(w + 'hamlet5', 850, 780, 1.2)
        for x, y, s in ((170, 330, 1.2), (430, 280, 1), (180, 620, .9)): m.put(g + 'peak', x, y, s, tint=[170, 1.6, .88])
        for x, y, s in ((3220, 1880, 1.2), (3000, 2060, .8), (3280, 1600, .8), (3280, 640, .8)): m.put(g + 'peak', x, y, s, x % 2 == 0, tint=[0, 1, .72])
        for x, y in ((700, 330), (820, 270), (190, 900)): m.put(w + 'pines', x, y, 1.2)

    def pick(m, x, y):
        if m.at('snow', x, y) > .45: return ['extra/baretree1', 'extra/baretree2', 'extra/baretree3']
        return ['world/grove1', 'world/grove4', 'world/grove5', 'world/grove6', 'world/forestM', 'world/pines']
    town('vb', 26, [(1500, 1760), (2300, 1800), (850, 1880), (3000, 1410), (2600, 740), (1330, 620), (560, 1110), (680, 470)], 1750, [
        ['S', (1680, 1990), 1], ['S', (2050, 1990), 2], [1, (1200, 1890), 3], [1, (1130, 1560), (850, 1280), 7], [2, (2750, 1720), 4], [4, (2950, 1010), 5], [5, (2150, 700), (1700, 660), 6], [6, (950, 930), 7], [6, (1000, 520), 8], [7, (420, 800), 8], [1, (1850, 1450), (2250, 1100), 5]],
        land, build, pick, birds=8, tints={'forestM': [-18, .9, 1.05]})


def swift(_):
    def land(m): river(m, 'water', 54, [(3460, 720), (2850, 760), (2480, 1080), (2000, 1000), (1550, 1060), (1050, 1230), (930, 1700), (1120, 2360)]); lake(m, 2480, 1080, 170, 66); m.smooth('water', 2.4)

    def build(m):
        w = 'world/'
        m.put(w + 'castle', 2200, 420, 1.4); m.put(w + 'skycastle', 480, 480, 1, kind='float', lift=60); m.put(w + 'balloon', 1330, 1500, 1.4, kind='balloon', tint=[80, 1.2, 1.2]); m.put(w + 'balloon', 2820, 1560, 1.1, kind='balloon', tint=[200, 1.2, 1.2])
        for x, y, s, t in ((1250, 330, 1.1, 'peakC'), (1500, 280, 1.2, 'peakD'), (2900, 330, 1.2, 'peakE'), (3150, 400, 1.1, 'peakC'), (180, 1800, 1.2, 'peakD'), (430, 1900, 1, 'peakE')): m.put(w + t, x, y, s, x % 4 == 0)
        for t, x, y in (('hamlet2', 1700, 1670), ('hamletNW', 3250, 1180), ('hamlet5', 640, 1220), ('hamlet3', 1000, 640), ('hamlet6', 2650, 1660), ('hamlet4', 2520, 790)): m.put(w + t, x, y, 1.25)
        m.put(w + 'cavehill', 2120, 2050, 1.1)

    def pick(m, x, y):
        return ['golang/tree1', 'golang/tree2', 'golang/tree5', 'golang/tree9', 'golang/tree12', 'golang/tree14', 'golang/woodS', 'golang/woodE', 'golang/bush2', 'golang/bush3', 'world/rocks2']
    town('swift', 27, [(1700, 1790), (2650, 1770), (3000, 1290), (2050, 1390), (1400, 770), (600, 1330), (480, 620), (2200, 540)], 1500, [
        ['S', (1580, 1990), 1], [1, (2150, 1780), 2], [2, (3050, 1650), 3], [1, (1850, 1600), 4], [4, (2500, 1400), 3], [4, (2100, 950), 8], [8, (1800, 700), 5], [5, (950, 780), 7], [7, (420, 950), 6], [6, (950, 1480), 1], [3, (3080, 900), (2750, 600), 8]],
        land, build, pick, clouds=16, birds=12, tints={'golang/(tree(1|9|12|14)|woodE)': [-62, 1.25, 1.08], 'golang/(tree|wood|bush)': [-88, 1.3, 1.05], 'peak|rocks|cavehill': [-14, .8, 1]})


def php(_):
    def land(m): lake(m, 1700, 1100, 420, 165); river(m, 'water', 50, [(2060, 1130), (2500, 930), (2900, 1000), (3460, 880)], [(1350, 1130), (900, 1230), (500, 1500), (-60, 1480)]); m.smooth('water', 2.4)

    def build(m):
        w = 'world/'
        m.put(w + 'dome', 1650, 420, 1.5); m.put(w + 'dome', 290, 1050, 1.2, tint=[230, .9, 1]); m.put(w + 'dome', 3090, 1210, 1.3, True, tint=[190, .9, 1]); m.put(w + 'dome', 2350, 1680, 1.2, tint=[230, .9, 1]); m.put(w + 'dome', 1700, 1160, .8, tint=[60, .9, 1.1], kind='sea')
        m.put(w + 'obelisk', 800, 440, 1.3); m.put(w + 'castle', 2550, 480, 1.1); m.put(w + 'cavehill', 1100, 1690, 1.2)
        for x, y, s, t in ((240, 400, 1.1, 'peakD'), (3100, 380, 1.2, 'peakC'), (2880, 420, 1, 'peakE'), (3200, 1700, 1.1, 'peakD'), (1200, 330, 1, 'peakC')): m.put(w + t, x, y, s, x % 4 == 0)
        for t, x, y in (('hamlet6', 700, 1850), ('hamlet2', 2050, 600), ('hamletNW', 2800, 1980)): m.put(w + t, x, y, 1.25)

    def pick(m, x, y):
        return ['golang/tree1', 'golang/tree2', 'golang/tree9', 'golang/tree12', 'golang/bush1', 'golang/bush3', 'golang/bush5', 'golang/woodS', 'world/tree1', 'world/tree4', 'world/palm9']
    town('php', 28, [(1100, 1800), (2350, 1790), (2900, 1330), (2500, 610), (1650, 550), (800, 570), (480, 1160), (1700, 1510)], 1700, [
        ['S', (1720, 1850), 8], [8, (1400, 1720), 1], [8, (2050, 1680), 2], [2, (2700, 1660), 3], [3, (2800, 1000), 4], [4, (2100, 700), 5], [5, (1200, 640), 6], [6, (550, 850), 7], [7, (650, 1550), 1]],
        land, build, pick, birds=6, tints={'golang/(tree(1|12)|woodS)': [165, .85, 1.05], 'golang/(tree|bush)': [205, .8, 1.05], 'world/tree': [90, .9, 1.1], 'peak|cavehill': [200, .45, .9], 'castle': [230, .6, 1]})


def ruby(_):
    def land(m): river(m, 'lava', 44, [(-60, 1430), (520, 1440), (1050, 1240), (1500, 1100), (2100, 1230), (2380, 1510), (2900, 1600), (3460, 1540)]); lake(m, 1150, 1060, 150, 60); m.smooth('lava', 2.4); m.smooth('water', 3)

    def build(m):
        w = 'world/'
        m.put(w + 'skycastle', 2950, 440, 1.15, kind='float', lift=30); m.put(w + 'cave', 1050, 570, 1.7); m.put(w + 'cave', 420, 980, 1.4, True); m.put(w + 'castle', 1900, 760, 1.2)
        for x, y, s, t in ((200, 420, 1.2, 'peakC'), (480, 360, 1.1, 'peakD'), (760, 400, 1, 'peakE'), (1500, 330, 1.2, 'peakD'), (2300, 330, 1.2, 'peakC'), (2560, 380, 1, 'peakE'), (3220, 1080, 1.1, 'peakD'), (3150, 2060, 1.2, 'peakC'), (220, 2060, 1.1, 'peakE')): m.put(w + t, x, y, s, x % 4 == 0)
        for x, y, s in ((880, 600, 1.4), (1230, 610, 1.2), (270, 1000, 1.2), (790, 1010, 1.4), (2990, 1110, 1.6), (2480, 1330, 1.2), (1380, 1420, 1.5), (640, 1660, 1.6)): m.put('extra/crystal1', x, y, s)
        for t, x, y in (('hamlet5', 2400, 1700), ('hamlet2', 860, 1690), ('hamletNW', 2350, 900)): m.put(w + t, x, y, 1.25)

    def pick(m, x, y): return ['extra/crystal1', 'extra/crystal2', 'extra/crystal2', 'golang/tree1', 'golang/tree5', 'golang/tree9', 'golang/tree14', 'golang/bush2', 'golang/bush4', 'extra/baretree2', 'world/rocks2']
    town('ruby', 29, [(2250, 1820), (1500, 1540), (720, 1800), (440, 1110), (1050, 710), (1900, 890), (2700, 1230), (2950, 570)], 2000, [
        ['S', (2100, 2000), 1], [1, (1850, 1720), 2], [2, (1100, 1760), 3], [3, (420, 1600), 4], [4, (650, 850), 5], [5, (1450, 860), 6], [6, (2350, 1010), 7], [7, (2720, 1700), 1], [7, (2850, 900), 8], [2, (1700, 1250), 6]],
        land, build, pick, birds=5, tints={'golang/(tree|bush)': [-105, .95, .95], 'peak|rocks': [-38, .75, .82], 'cave$|castle$': [-30, .9, .95]})


ALL = [world, golang, java, kotlin, css, perl, python, vb, swift, php, ruby]
if __name__ == '__main__':
    PREVIEW = sys.argv[1] if len(sys.argv) > 1 else None
    for f in ALL:
        if len(sys.argv) < 3 or f.__name__ in sys.argv[2:]: f(PREVIEW)
