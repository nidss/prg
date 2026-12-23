"""Slice a flat 1920x1080 map illustration into a clean ground plus standing sprites.

usage: python tools/slice_map.py world|golang
Reads tools/src/<map>.png, writes public/assets/<map>/*.webp and src/data/<map>.json.
Needs: pip install opencv-python-headless numpy scipy pillow
"""
import json, os, sys
import cv2
import numpy as np
from scipy import ndimage as nd
from PIL import Image

ROOT = os.path.join(os.path.dirname(__file__), '..')
SCALE = 2  # sprites are upscaled so their edges stay crisp when the camera zooms in

GROUND = {
    'world': 'e1db99 f3edbd cfc981 cfc381 dbd593 81bdd5 99c9e1 519fbd eae4ab d8d28d',
    'golang': 'ede1bd e1d5b1 cfd5d5 cfcfd5 8db1b7 cfc3a5 bdb199 e7dbb7 dbcfa5 dbc9a5 a8a08a d0d2d4',
}


def R(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# name, region polygon, options. Listed front to back: the first to claim a pixel keeps it.
# cls: colour class, open: keep gaps see-through, base: ground contact line, lift: height above ground
WORLD = [
    ('cloud1', R(80, 70, 255, 148), dict(cls='cloud', lift=95, base=185)),
    ('cloud2', R(350, 0, 522, 78), dict(cls='cloud', lift=165, base=215)),
    ('cloud3', R(678, 80, 850, 156), dict(cls='cloud', lift=100, base=245)),
    ('cloud4', R(965, 8, 1137, 84), dict(cls='cloud', lift=130, base=200)),
    ('cloud5', R(1278, 48, 1368, 110), dict(lift=70, base=170)),
    ('cloud6', R(1496, 648, 1580, 706), dict(cls='cloud', lift=190, base=890)),
    ('peakC', [(350, 250), (346, 205), (355, 195), (368, 185), (372, 165), (390, 150), (408, 115), (425, 92), (437, 87), (447, 90), (450, 75), (465, 60), (490, 57), (532, 51), (545, 62), (548, 80), (565, 95), (590, 110), (602, 120), (606, 150), (612, 166), (632, 168), (634, 250)], {}),
    ('peakD', [(706, 244), (705, 195), (713, 187), (726, 177), (730, 157), (748, 142), (766, 107), (783, 84), (795, 80), (802, 60), (805, 0), (850, 0), (860, 25), (880, 50), (893, 44), (905, 55), (925, 90), (945, 105), (960, 115), (965, 150), (992, 156), (992, 244)], {}),
    ('peakE', [(1012, 210), (1012, 165), (1033, 145), (1037, 125), (1055, 110), (1073, 75), (1090, 50), (1102, 48), (1110, 40), (1118, 10), (1135, 8), (1150, 0), (1197, 0), (1207, 25), (1230, 40), (1234, 60), (1252, 65), (1270, 85), (1274, 122), (1300, 122), (1300, 215)], {}),
    ('peakA', R(0, 0, 168, 172), dict(base=165)),
    ('peakB', R(168, 0, 415, 195), dict(base=190)),
    ('peakF', R(415, 0, 722, 130), dict(base=125)),
    ('peakG', R(655, 0, 890, 180), dict(base=140)),
    ('peakH', R(880, 0, 1140, 140), dict(base=136)),
    ('hamletNW', R(0, 166, 148, 272), dict(comp=1)),
    ('obelisk', R(140, 195, 352, 362), dict(comp=1)),
    ('tree1', R(50, 336, 136, 418), {}), ('tree2', R(154, 402, 203, 469), {}),
    ('tree3', R(210, 369, 306, 460), {}), ('tree4', R(306, 330, 430, 410), dict(comp=1)),
    ('tree5', R(309, 454, 395, 535), {}),
    ('rocks1', R(577, 275, 739, 336), {}), ('grove1', R(875, 259, 942, 328), {}),
    ('grove2', R(1153, 319, 1218, 384), {}),
    ('cavehill', R(980, 178, 1322, 306), dict(comp=1)), ('forestE', R(1322, 176, 1600, 345), dict(comp=1)),
    ('lighthouse', R(1586, 192, 1712, 392), {}),
    ('boat', [(1722, 322), (1722, 270), (1770, 172), (1782, 172), (1830, 290), (1830, 322)], dict(kind='boat')),
    ('seatower', R(1660, 0, 1810, 200), {}),
    ('hamlet2', R(508, 370, 625, 492), {}), ('forestM', R(644, 360, 797, 445), {}),
    ('grove3', R(822, 446, 887, 502), {}), ('hamlet3', R(825, 383, 940, 446), dict(comp=1)),
    ('forestS', [(808, 725), (808, 640), (850, 622), (880, 606), (912, 612), (940, 636), (975, 655), (975, 725)], {}),
    ('castle', [(845, 640), (845, 560), (905, 540), (905, 392), (1082, 392), (1082, 640)], {}),
    ('hamlet4', R(1302, 418, 1424, 483), {}), ('hamlet5', R(1366, 474, 1488, 598), {}),
    ('rocks2', R(1113, 505, 1308, 580), {}), ('grove4', R(1531, 535, 1597, 602), {}),
    ('grove5', R(1597, 557, 1662, 623), dict(comp=1)),
    ('perlhill', R(425, 585, 790, 692), {}),
    ('darkwood', [(1752, 736), (1752, 698), (1782, 685), (1790, 660), (1786, 618), (1920, 618), (1920, 736)], {}),
    ('cave', R(1644, 586, 1812, 696), {}),
    ('alp3', R(0, 648, 72, 738), {}), ('alp2', R(0, 578, 92, 668), {}), ('alp1', R(0, 466, 152, 606), {}),
    ('skycastle', R(1372, 604, 1580, 960), dict(lift=26, base=952, kind='float', open=1, keep=1, norebuild=1)),
    ('palm3', R(98, 858, 146, 912), dict(open=1)), ('palm2', R(112, 810, 166, 897), dict(open=1)),
    ('palm1', R(72, 706, 146, 848), dict(open=1)), ('palm4', R(60, 926, 122, 1010), dict(open=1)),
    ('palm5', R(400, 852, 470, 992), dict(open=1)), ('palm7', R(230, 898, 280, 970), dict(open=1)),
    ('palm6', R(322, 800, 390, 954), dict(open=1)), ('oasis', R(148, 744, 432, 934), dict(open=1, base=895)),
    ('grove6', R(735, 724, 804, 795), {}), ('balloon', R(1258, 762, 1345, 880), dict(open=1, kind='balloon', skip=1)),
    ('dome', R(893, 782, 1072, 957), dict(open=1)), ('pines', R(1630, 806, 1806, 877), {}),
    ('forestS2', R(714, 860, 846, 935), {}), ('hamlet6', R(511, 864, 652, 938), {}),
    ('palm8', R(1736, 965, 1800, 1070), dict(open=1)), ('palm9', R(1684, 890, 1762, 1064), dict(open=1)),
    ('birds1', R(1440, 18, 1496, 76), dict(kind='birds', open=1, lift=60)), ('birds2', R(1222, 382, 1274, 440), dict(kind='birds', open=1, lift=60)),
    ('birds3', R(454, 484, 508, 542), dict(kind='birds', open=1, lift=60)), ('birds4', R(614, 768, 668, 826), dict(kind='birds', open=1, lift=60)),
    ('birds5', R(1584, 696, 1636, 754), dict(kind='birds', open=1, lift=60)), ('birds6', R(1356, 968, 1408, 1024), dict(kind='birds', open=1, lift=60)),
]

GOLANG = [
    ('cloud1', R(276, 18, 364, 68), dict(cls='cloud', lift=150, base=250)), ('cloud2', R(500, 40, 680, 102), dict(cls='cloud', lift=110, base=205)),
    ('cloud3', R(1286, 124, 1386, 180), dict(cls='cloud', lift=120, base=275)), ('cloud4', R(1545, 176, 1748, 246), dict(cls='cloud', lift=140, base=300)),
    ('cloud5', R(1728, 68, 1826, 122), dict(cls='cloud', lift=170, base=290)),
    ('capital', [(34, 288), (280, 288), (280, 479), (219, 479), (219, 526), (34, 526)], dict(cls='warm', base=521)),
    ('pinesA', R(256, 112, 660, 418), dict(cls='teal')), ('pinesNW', R(0, 30, 250, 220), dict(cls='teal')),
    ('pinesN', R(758, 0, 990, 142), dict(cls='teal')),
    ('alpW', R(0, 0, 452, 412), dict(cls='snow')), ('ridgeN', R(452, 40, 772, 250), dict(cls='snow', base=245)),
    ('villageN', R(980, 232, 1096, 328), dict(cls='warm')),
    ('tree1', R(1188, 286, 1260, 375), {}), ('tree2', R(1140, 387, 1233, 470), {}), ('tree3', R(470, 432, 536, 507), {}),
    ('tree4', R(794, 426, 866, 504), {}), ('tree5', R(697, 453, 784, 535), {}), ('tree6', R(279, 519, 344, 594), {}),
    ('tree7', R(1772, 567, 1838, 641), {}), ('tree8', R(529, 624, 600, 705), {}), ('tree9', R(766, 686, 838, 779), {}),
    ('tree10', R(1341, 754, 1433, 838), {}), ('tree11', R(1540, 877, 1614, 941), {}), ('tree12', R(556, 878, 622, 953), {}),
    ('tree13', R(457, 960, 523, 1035), {}), ('tree14', R(11, 984, 106, 1069), {}), ('tree15', R(45, 789, 144, 874), dict(comp=1)),
    ('bush1', R(938, 640, 996, 680), {}), ('bush2', R(1383, 676, 1442, 716), {}), ('bush3', R(1299, 687, 1371, 729), {}),
    ('bush4', R(295, 817, 346, 854), {}), ('bush5', R(1470, 722, 1534, 760), dict(cls='greenred')),
    ('village2', R(554, 409, 657, 489), {}), ('village3', R(1795, 647, 1898, 726), {}),
    ('city', [(86, 1036), (86, 796), (340, 796), (340, 993), (244, 993), (244, 1036)], dict(cls='warm')),
    ('woodW', R(4, 556, 236, 740), {}),
    ('woodSW', R(443, 722, 663, 858), dict(cls='green')),
    ('peak', R(247, 517, 534, 808), dict(cls='snow', hull=[(250, 748), (266, 645), (298, 665), (312, 690), (332, 604), (358, 625), (385, 575), (420, 535), (452, 518), (455, 545), (470, 540), (474, 640), (490, 665), (502, 646), (530, 715), (512, 770), (478, 772), (455, 795), (405, 806), (370, 785), (335, 787), (285, 768), (283, 740)])),
    ('woodS', R(650, 812, 866, 942), {}), ('woodE', R(1643, 777, 1860, 907), {}),
    ('swamp', R(1578, 920, 1920, 1078), {}),
    ('forest7', [(1230, 982), (1230, 872), (1300, 850), (1345, 855), (1440, 850), (1520, 850), (1520, 982)], dict(cls='green')),
    ('forest8', [(1432, 884), (1432, 806), (1470, 758), (1545, 758), (1640, 808), (1640, 884)], dict(cls='green')),
    ('forest6', [(1138, 870), (1138, 800), (1118, 740), (1120, 694), (1215, 694), (1346, 780), (1346, 870)], dict(cls='green')),
    ('forest5', R(845, 680, 1150, 846), dict(cls='green')),
    ('forest9', [(1520, 806), (1520, 690), (1560, 668), (1590, 648), (1690, 648), (1690, 806)], dict(cls='green')),
    ('forest4', [(1066, 680), (1066, 610), (1150, 600), (1215, 560), (1215, 440), (1524, 440), (1524, 560), (1665, 640), (1665, 680)], dict(cls='green', text=1)),
    ('forest3', [(770, 622), (770, 480), (858, 440), (1000, 440), (1230, 480), (1230, 622)], dict(cls='green')),
    ('forest2', [(946, 466), (946, 420), (990, 372), (1114, 372), (1114, 466)], dict(cls='green')),
    ('forest1', R(986, 322, 1114, 380), dict(cls='green')),
    ('pinesE', R(1346, 240, 1812, 498), dict(cls='teal')), ('pinesNE', R(1642, 0, 1920, 148), dict(cls='teal')),
    ('pinesN2', R(1440, 10, 1700, 226), dict(cls='teal', base=235)),
    ('alpE2', [(1470, 380), (1470, 230), (1530, 80), (1640, 160), (1770, 10), (1850, 100), (1900, 310), (1790, 380)], dict(cls='snow', base=350)),
    ('alpE1', R(1140, 20, 1500, 290), dict(cls='snow')),
]
# leftovers to wipe from the ground, and river stretches hidden behind sprites
EXTRA = {'world': [], 'golang': [(1500, 30, 1720, 150), (770, 40, 830, 110), (280, 5, 370, 70), (505, 35, 680, 100), (1390, 285, 1440, 305), (15, 660, 30, 685), (244, 990, 268, 1008), (360, 760, 380, 790)]}
LABELS = {'golang': [(215, 478, 360, 522), (550, 486, 660, 522), (870, 280, 978, 316), (1792, 724, 1900, 762), (235, 990, 425, 1056), (960, 940, 1078, 984)]}
RIVERS = {'golang': [
    (12, [(280, 533), (340, 531), (460, 529)]), (12, [(562, 370), (520, 371), (492, 386), (500, 412), (530, 430), (600, 446), (660, 465)]),
    (11, [(760, 730), (800, 729), (842, 723)]), (15, [(100, 911), (150, 922), (215, 918), (290, 902)]), (17, [(560, 886), (600, 896), (635, 912)]),
    (12, [(455, 996), (490, 1001), (525, 1000)]), (12, [(478, 638), (440, 652)]), (12, [(540, 662), (570, 652), (605, 648)]),
    (11, [(875, 720), (930, 698), (1000, 686), (1060, 687), (1098, 698), (1098, 716), (1140, 738), (1220, 743)]),
    (11, [(1420, 762), (1370, 782), (1345, 800), (1360, 818), (1435, 824), (1520, 812), (1590, 803)]), (9, [(1640, 806), (1650, 835), (1670, 868)]),
    (13, [(972, 80), (942, 92), (945, 112), (985, 132)]),
]}
SPEC = {'world': WORLD, 'golang': GOLANG}


def classes(im):
    b, g, r = [im[..., i].astype(int) for i in range(3)]
    near = lambda hx, t: np.min([np.sqrt((r - int(h[:2], 16)) ** 2 + (g - int(h[2:4], 16)) ** 2 + (b - int(h[4:], 16)) ** 2) for h in hx.split()], 0) < t
    teal = near('57878d 457575 4b7b7b 518181', 26)
    cloud_go = near('99d5e1 b7e1e1 a8dbe1', 20)
    return dict(teal=teal, green=(g > r + 14) & (g > b + 40) | (r > 190) & (g > 100) & (g < 170) & (b < 90),
                greenred=(b < 130), warm=(r > b + 45) & (r > g + 18), cloud=(b > 195), cloud_go=cloud_go,
                snow=(np.abs(r - b) < 14) & (r > 195))


def fill_nearest(img, hole):
    idx = nd.distance_transform_edt(hole, return_distances=False, return_indices=True)
    return img[idx[0], idx[1]]


def main(name):
    im = cv2.imread(f'{ROOT}/tools/src/{name}.png')[:, :, :3]
    d = np.full(im.shape[:2], 1e9)
    for h in GROUND[name].split():
        c = np.array([int(h[i:i + 2], 16) for i in (4, 2, 0)])
        d = np.minimum(d, np.sqrt(((im.astype(int) - c) ** 2).sum(2)))
    raw = cv2.morphologyEx((d > 17).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    solid = nd.binary_fill_holes(cv2.morphologyEx(raw, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
    thin = (d > 17)
    lab, _ = nd.label(solid, np.ones((3, 3)))
    cls = classes(im)
    if name == 'golang':
        cls['cloud'] = cls['cloud_go']
    taken = np.zeros(solid.shape, bool)
    out, dest = [], f'{ROOT}/public/assets/{name}'
    os.makedirs(dest, exist_ok=True)
    clouds = np.zeros(solid.shape, bool)
    for n, poly, o in SPEC[name]:
        reg = np.zeros(solid.shape, np.uint8)
        cv2.fillPoly(reg, [np.array(poly, np.int32)], 1)
        reg = reg.astype(bool)
        m = reg & (thin if o.get('open') else solid)
        if o.get('comp'):  # only the component that dominates the region
            ids = lab[m & ~taken]
            m &= lab == np.bincount(ids[ids > 0]).argmax()
        if 'cls' in o:
            c = cls[o['cls']] & reg
            if o['cls'] in ('snow', 'cloud', 'teal', 'green', 'warm'):
                c = cv2.morphologyEx(c.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool)
                c = nd.binary_fill_holes(c)
            m &= c
        if 'hull' in o:  # shading that matches the ground colour would leave gaps
            hull = np.zeros(solid.shape, np.uint8)
            cv2.fillPoly(hull, [np.array(o['hull'], np.int32)], 1)
            m |= hull.astype(bool)
        m &= ~taken
        l2, k = nd.label(m, np.ones((3, 3)))  # drop crumbs left over from neighbours
        if k > 1 and o.get('kind') != 'birds' and not o.get('keep'):
            sz = nd.sum(m, l2, range(1, k + 1))
            m &= np.isin(l2, 1 + np.flatnonzero(sz >= max(24, sz.max() * .02)))
        if not m.any():
            print('EMPTY', n); continue
        front = taken.copy()
        taken |= m
        if n.startswith('cloud'):
            clouds |= m
        ys, xs = np.nonzero(m)
        out.append([n, m, front, o, xs.min(), ys.min(), xs.max() + 1, ys.max() + 1])
    items = []
    for n, m, front, o, x0, y0, x1, y1 in out:
        orig, by, m = m, y1, m.copy()
        if n[:4] in ('peak', 'fore', 'alpE', 'alpW', 'pine', 'ridg', 'alp1', 'alp2'):  # tuck under the neighbour in front
            m = m | (nd.binary_dilation(m, iterations=16) & nd.binary_dilation(front & ~clouds, iterations=2))
        if not n.startswith('cloud') and not o.get('norebuild'):  # rebuild what the clouds were hiding
            grow = nd.binary_dilation(m, iterations=34) & clouds & nd.binary_fill_holes(m | clouds)
            m = m | (grow & (nd.binary_closing(np.pad(m, 60), np.ones((3, 3)), iterations=40)[60:-60, 60:-60]))
        # the picture cuts tall things off at its top edge: round those flat tops
        runs, k = nd.label(m[2])
        for r in range(1, k + 1):
            cols = np.flatnonzero(runs == r)
            if len(cols) < 8:
                continue
            t = np.linspace(-1, 1, len(cols))
            depth = min(46, len(cols) * .42) * np.abs(t) ** 1.7 + 2.5 * np.sin(t * 9) + 3
            for x, cutoff in zip(cols, depth):
                m[:int(max(0, cutoff)), x] = False
        ys, xs = np.nonzero(m)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        p = 4
        X0, Y0, X1, Y1 = max(x0 - p, 0), max(y0 - p, 0), min(x1 + p, 1920), min(y1 + p, 1080)
        sm = m[Y0:Y1, X0:X1]
        src = orig[Y0:Y1, X0:X1] & ~nd.binary_dilation(clouds, iterations=2)[Y0:Y1, X0:X1] if not n.startswith('cloud') else sm
        core = nd.binary_erosion(src) if src.sum() > 900 and not o.get('open') else src
        col = fill_nearest(im[Y0:Y1, X0:X1], ~core)
        w, h = X1 - X0, Y1 - Y0
        col = cv2.resize(col, (w * SCALE, h * SCALE), interpolation=cv2.INTER_CUBIC)
        a = cv2.resize(sm.astype(np.float32), (w * SCALE, h * SCALE), interpolation=cv2.INTER_CUBIC)
        a = cv2.GaussianBlur(a, (0, 0), .8 if o.get('open') else 1.3)
        a = np.clip((a - .32) / .36, 0, 1)
        rgba = np.dstack([col[..., ::-1], (a * 255).astype(np.uint8)])
        Image.fromarray(rgba).save(f'{dest}/{n}.webp', quality=88, method=4, exact=True)
        kind = o.get('kind') or ('cloud' if n.startswith('cloud') else 'prop')
        items.append(dict(id=n, x=int(X0), y=int(Y0), w=int(w), h=int(h), base=int(o.get('base', by)), lift=o.get('lift', 0), kind=kind))
    river = np.sqrt(((im.astype(int) - [183, 177, 141]) ** 2).sum(2)) < 26
    keep = nd.binary_dilation(im.min(2) > 225, iterations=3) | nd.binary_dilation(river, iterations=4)
    crumbs = (d > 17) & ~taken & ~keep
    for x0, y0, x1, y1 in LABELS.get(name, []):  # place names stay painted on the ground
        crumbs[y0:y1, x0:x1] = False
    cl, k = nd.label(crumbs, np.ones((3, 3)))
    cs = nd.sum(crumbs, cl, range(1, k + 1))
    crumbs = np.isin(cl, 1 + np.flatnonzero(cs < (420 if name == 'world' else 26)))
    for x0, y0, x1, y1 in EXTRA[name]:
        crumbs[y0:y1, x0:x1] |= (d > 6)[y0:y1, x0:x1]
    hole = nd.binary_dilation(taken | crumbs, iterations=3)
    # do not smear white path dashes, birds or map labels into the filled area
    bad = hole | (nd.binary_dilation(d > 17, iterations=2) & nd.binary_dilation(hole, iterations=40))
    g = im.copy()
    if name == 'golang':  # rivers are redrawn below instead of being smeared
        bad |= nd.binary_dilation(river, iterations=3)
    f = cv2.medianBlur(fill_nearest(im, bad), 31)
    f = cv2.GaussianBlur(f, (0, 0), 3)
    g[hole] = f[hole]
    for w, pts in RIVERS.get(name, []):
        line = np.zeros(hole.shape, np.uint8)
        cv2.polylines(line, [np.array(pts, np.int32)], False, 255, w, cv2.LINE_AA)
        a = (cv2.GaussianBlur(line, (0, 0), 1) / 255. * nd.binary_dilation(hole, iterations=2))[..., None]
        g = (g * (1 - a) + np.array([179, 174, 138]) * a).astype(np.uint8)
    big = cv2.resize(g, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(f'{dest}/ground.webp', big, [cv2.IMWRITE_WEBP_QUALITY, 88])
    water = {'world': '81bdd5 99c9e1 519fbd', 'golang': '8db1b7'}[name]
    wd = np.min([np.sqrt(((g.astype(int) - [int(h[4:], 16), int(h[2:4], 16), int(h[:2], 16)]) ** 2).sum(2)) for h in water.split()], 0)
    wm = cv2.GaussianBlur(cv2.morphologyEx((wd < 20).astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), (0, 0), 1.2)
    cv2.imwrite(f'{dest}/water.png', wm)
    os.makedirs(f'{ROOT}/src/data', exist_ok=True)
    json.dump(items, open(f'{ROOT}/src/data/{name}.json', 'w'), separators=(',', ':'))
    print(name, len(items), 'sprites')


main(sys.argv[1])
