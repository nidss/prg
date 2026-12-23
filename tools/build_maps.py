"""Lay out the two big walkable maps from the cut-out sprites.

usage: python tools/build_maps.py [preview folder]

Writes src/data/<map>.json (scenery, towns, quests, bridges) and public/assets/<map>/land.webp, a stack of
smooth grey fields (water, light sand, dark sand, road, snow). The shader cuts each field at one half, which
keeps the edges sharp at every zoom. Sprite sizes come from tools/sprites.json. All units are map pixels.
"""
import json, math, os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SIZE = json.load(open(f'{ROOT}/tools/sprites.json'))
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


class Map:
    def __init__(self, name, w, h, seed):
        self.name, self.w, self.h = name, w, h
        self.rng = np.random.default_rng(seed)
        self.items, self.keep, self.bridges = [], [], []
        self.f = {k: np.zeros((h // Q, w // Q), np.float32) for k in ('water', 'light', 'dark', 'road', 'snow')}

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

    def roads(self, routes, width=46):
        """Draw the roads and put a bridge wherever one crosses a river."""
        self.lines = [spline(r) for r in routes]
        for c in self.lines:
            self.line('road', c, width)
            wet = [self.at('water', *p) > .3 for p in c] + [False]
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
    def put(self, tex, cx, base, s=1., flip=False, kind='prop', lift=0):
        w, h = SIZE[tex][:2]
        self.items.append(dict(tex=tex, x=round(cx - w * s / 2), base=round(base), w=round(w * s), h=round(h * s), kind=kind, lift=lift, flip=int(flip)))

    def clear(self, x, y, r):
        self.keep.append((x, y, r))

    def free(self, tex, cx, base, s, gap):
        w, h = SIZE[tex][0] * s, SIZE[tex][1] * s
        x0, x1, y0, y1 = cx - w / 2, cx + w / 2, base - h * .42, base
        if x0 < 20 or x1 > self.w - 20 or base - h < 0 or y1 > self.h - 30: return False
        for u in np.linspace(x0 - 30, x1 + 30, 7):
            if max(self.at('water', u, v) for v in (y0 - 20, base - 10, base + 30)) > .15: return False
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

    def sky(self, clouds, n, birds=(), m=0):
        for i in range(n): self.put(clouds[i % len(clouds)], (i + self.rng.uniform(.2, .8)) * self.w / n, self.rng.uniform(.12, .95) * self.h, 1.1, kind='cloud', lift=int(self.rng.uniform(260, 340)))
        for i in range(m): self.put(birds[i % len(birds)], (i + self.rng.uniform(.2, .8)) * self.w / m, self.rng.uniform(.2, .9) * self.h, kind='birds', lift=70)

    # --- output ---
    def save(self, extra, preview, marks):
        self.items.sort(key=lambda o: o['base'])
        stack = np.vstack([self.f[k] for k in ('water', 'light', 'dark', 'road', 'snow')])
        os.makedirs(f'{ROOT}/public/assets/{self.name}', exist_ok=True)
        Image.fromarray((np.clip(stack, 0, 1) * 255).astype(np.uint8)).convert('RGB').save(f'{ROOT}/public/assets/{self.name}/land.webp', quality=88, method=6)
        json.dump(dict(size=[self.w, self.h], items=self.items, bridges=self.bridges, **extra), open(f'{ROOT}/src/data/{self.name}.json', 'w'), separators=(',', ':'))
        print(self.name, len(self.items), 'items', len(self.bridges), 'bridges', os.path.getsize(f'{ROOT}/public/assets/{self.name}/land.webp') // 1024, 'kB land')
        if preview: self.preview(preview, marks)

    def preview(self, folder, marks):
        col = dict(base=(224, 217, 155), dark=(208, 200, 134), light=(241, 237, 190), snow=(228, 230, 233), road=(247, 240, 205), water=(126, 187, 211))
        if self.name == 'golang': col.update(base=(236, 222, 187), dark=(224, 208, 170), light=(243, 233, 206), road=(250, 243, 222), water=(139, 176, 182))
        k = 2
        im = np.zeros((self.h // Q, self.w // Q, 3)) + col['base']
        for n in ('dark', 'light', 'snow', 'road', 'water'): im[self.f[n] > .5] = col[n]
        o = Image.fromarray(im.astype(np.uint8)).resize((self.w // k, self.h // k))
        d = ImageDraw.Draw(o)
        for b in self.bridges:
            a = math.radians(b['deg']); u = np.array([math.cos(a), math.sin(a)]) * b['len'] / 2
            d.line([((b['x'] - u[0]) / k, (b['y'] - u[1]) / k), ((b['x'] + u[0]) / k, (b['y'] + u[1]) / k)], fill=(150, 95, 50), width=46 // k)
        for i in self.items:
            if i['kind'] in ('cloud', 'birds'): continue
            s = Image.open(f"{ROOT}/public/assets/{i['tex']}.webp").convert('RGBA').resize((max(1, i['w'] // k), max(1, i['h'] // k)))
            if i['flip']: s = s.transpose(Image.FLIP_LEFT_RIGHT)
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


if __name__ == '__main__':
    folder = sys.argv[1] if len(sys.argv) > 1 else None
    world(folder); golang(folder)
