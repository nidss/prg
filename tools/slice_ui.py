"""Cut monsters, HUD, banners and panels out of the rendered Figma frames in tools/src/frames.

usage: python tools/slice_ui.py
"""
import os
import cv2
import numpy as np
from scipy import ndimage as nd
from PIL import Image

ROOT = os.path.join(os.path.dirname(__file__), '..')
F = f'{ROOT}/tools/src/frames/'
UI, MON = f'{ROOT}/public/assets/ui/', f'{ROOT}/public/assets/mon/'
rd = lambda p: cv2.imread(p)[:, :, :3]
go, world = rd(F + 'golang.png'), rd(F + 'world.png')
go0, world0 = rd(f'{ROOT}/tools/src/golang.png'), rd(f'{ROOT}/tools/src/world.png')


def nearest(img, hole):
    i = nd.distance_transform_edt(hole, return_distances=False, return_indices=True)
    return img[i[0], i[1]]


def save(path, bgr, alpha=None, scale=1):
    h, w = bgr.shape[:2]
    if scale != 1:
        size = (round(w * scale), round(h * scale))
        bgr = cv2.resize(bgr, size, interpolation=cv2.INTER_CUBIC)
        if alpha is not None:
            alpha = cv2.resize(alpha.astype(np.float32), size, interpolation=cv2.INTER_CUBIC)
            alpha = np.clip((cv2.GaussianBlur(alpha, (0, 0), .55 * scale) - .3) / .4, 0, 1)
    rgb = bgr[..., ::-1]
    if alpha is not None:
        rgb = np.dstack([rgb, (np.clip(alpha, 0, 1) * 255).astype(np.uint8)])
    Image.fromarray(rgb.astype(np.uint8)).save(path, quality=90, method=4, exact=True)


def diff_mask(comp, base, glow=None):
    a, c = base.astype(float), comp.astype(float)
    d = np.abs(a - c).max(2) > 12
    if glow is not None:  # soft red halo = map blended towards one colour
        v = np.array(glow, float) - a
        k = np.clip(((c - a) * v).sum(2) / (v * v).sum(2), 0, 1)
        d &= ~((np.abs(c - (a + k[..., None] * v)).max(2) < 16) & (k < .75))
    return d


def cut(comp, mask, box, path, scale=2, minus=(), fill=80, keep=.01):
    x0, y0, x1, y1 = box
    m = mask[y0:y1, x0:x1].copy()
    for a, b, c, d in minus:
        m[max(b - y0, 0):d - y0, max(a - x0, 0):c - x0] = False
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
    holes, k = nd.label(~m)
    edge = set(np.concatenate([holes[0], holes[-1], holes[:, 0], holes[:, -1]]))
    for i, n in enumerate(nd.sum(~m, holes, range(1, k + 1)), 1):
        if n < fill and i not in edge:
            m |= holes == i
    lab, k = nd.label(m, np.ones((3, 3)))
    sz = nd.sum(m, lab, range(1, k + 1))
    m = np.isin(lab, 1 + np.flatnonzero(sz >= sz.max() * keep))
    ys, xs = np.nonzero(m)
    a, b, c, d = max(xs.min() - 3, 0), max(ys.min() - 3, 0), xs.max() + 4, ys.max() + 4
    m, im = m[b:d, a:c], comp[y0:y1, x0:x1][b:d, a:c]
    core = nd.binary_erosion(m)
    save(path, nearest(im, ~core), m, scale)
    print(os.path.basename(path), im.shape[1], im.shape[0])


# --- monsters -------------------------------------------------------------
mm = diff_mask(go, go0, (90, 90, 255))
cut(go, mm, (1405, 912, 1605, 1012), MON + 'm1.webp')
cut(go, mm, (1150, 612, 1418, 752), MON + 'm2.webp', minus=[(1215, 600, 1274, 636)])
cut(go, mm, (190, 372, 450, 522), MON + 'm6.webp', minus=[(325, 350, 385, 384)])
cut(go, mm, (190, 742, 600, 940), MON + 'm4.webp', minus=[(400, 700, 465, 832)])
cut(go, mm, (630, 485, 872, 645), MON + 'm5.webp')
cut(go, mm, (958, 300, 1190, 474), MON + 'm8.webp', minus=[(1104, 270, 1166, 306)])
cut(go, mm, (1355, 160, 1610, 348), MON + 'm9.webp', minus=[(1415, 120, 1477, 213)])
cut(go, mm, (1515, 525, 1827, 624), MON + 'm10.webp')


def under_label(box, a=.7):
    """The number label is 70% white over the bones: take the white off again, then paint over the digit."""
    x0, y0, x1, y1 = box
    out = go.copy()
    p, b = go[y0:y1, x0:x1].astype(float), go0[y0:y1, x0:x1].astype(float)
    h, w = p.shape[:2]
    pill = np.zeros((h, w), np.uint8)
    r = h // 2
    cv2.rectangle(pill, (r, 0), (w - r - 1, h - 1), 1, -1)
    cv2.circle(pill, (r, r), r, 1, -1); cv2.circle(pill, (w - r - 1, r), r, 1, -1)
    ring = cv2.morphologyEx(pill, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    raw = (p - 255 * a) / (1 - a)
    digit = nd.binary_dilation(raw.min(2) < -25, iterations=2) & (pill > 0)
    clean = np.where(pill[..., None] > 0, np.clip(raw, 0, 255), p)
    clean[np.abs(clean - b).max(2) < 22] = b[np.abs(clean - b).max(2) < 22]
    out[y0:y1, x0:x1] = cv2.inpaint(clean.astype(np.uint8), (digit | (ring & (np.abs(p - b).max(2) > 12))).astype(np.uint8), 3, cv2.INPAINT_TELEA)
    return out


bones = under_label((718, 907, 772, 937))
leaves = bones[..., 1].astype(int) - bones[..., 2] > 10  # shadow that fell on the trees
cut(bones, diff_mask(bones, go0, (90, 90, 255)) & ~leaves, (622, 915, 870, 1000), MON + 'bone.webp', fill=20,
    minus=[(746, 915, 758, 931)])
# quest 3 is only drawn as bones in the design, so its living form is a recoloured #8
hsv = Image.open(MON + 'm8.webp')
al, h = hsv.getchannel('A'), np.array(hsv.convert('RGB').convert('HSV'))
h[..., 0] = h[..., 0] + 178
h[..., 1] = np.clip(h[..., 1] * .85, 0, 255)
r = Image.fromarray(h, 'HSV').convert('RGB'); r.putalpha(al); r.save(MON + 'm3.webp', quality=90, exact=True)

# --- world banners --------------------------------------------------------
bm = diff_mask(world, world0)
for n, x, y, w, hh in [('ruby', 1363, 826, 195, 77), ('python', 1615, 558, 195, 76), ('php', 881, 934, 195, 77), ('java', 220, 930, 195, 77),
                       ('perl', 500, 580, 195, 77), ('vb', 32, 567, 215, 77), ('golang', 147, 322, 195, 77), ('swift', 867, 558, 195, 77),
                       ('css', 1062, 153, 195, 75), ('kotlin', 1490, 274, 195, 75)]:
    cut(world, bm, (x - 3, y - 5, x + w + 4, y + hh + 6), UI + f'banner-{n}.webp', fill=4000)

# --- HUD ------------------------------------------------------------------
hm = diff_mask(go, go0)


def solid(box, path, img=go, scale=2):
    x0, y0, x1, y1 = box
    save(path, img[y0:y1, x0:x1], None, scale)


def blank_text(img, box, thr=70):
    """paint lettering out of a dark plank by interpolating its own rows"""
    x0, y0, x1, y1 = box
    p = img[y0:y1, x0:x1]
    m = nd.binary_dilation(p.max(2) > thr, iterations=3)
    for r in range(p.shape[0]):
        if (~m[r]).any():
            p[r, m[r]] = np.median(p[r, ~m[r]], 0)


hud = go.copy()
blank_text(hud, (152, 21, 276, 52), 140); blank_text(hud, (152, 67, 276, 98), 140)
blank_text(hud, (1588, 22, 1660, 52), 140); blank_text(hud, (1742, 22, 1804, 52), 140)
cut(hud, hm, (12, 12, 109, 117), UI + 'avatar.webp', fill=9999)
cut(hud, hm, (110, 13, 300, 59), UI + 'pill-map.webp', fill=9999)
cut(hud, hm, (110, 60, 300, 106), UI + 'pill-user.webp', fill=9999)
cut(hud, hm, (1533, 8, 1674, 64), UI + 'count-star.webp', fill=9999)
cut(hud, hm, (1680, 8, 1820, 64), UI + 'count-coin.webp', fill=9999)
solid((303, 15, 347, 58), UI + 'btn-down.webp')
for n, y in dict(home=35, user=120, rank=205, quest=290).items():
    solid((1847, y, 1898, y + 50), UI + f'btn-{n}.webp')
solid((1827, 1030, 1920, 1080), UI + 'btn-logout.webp')
cut(go, hm, (1840, 936, 1910, 1012), UI + 'logo.webp', fill=9999)
if True:  # the logo sits on the sidebar, so it needs a shape instead of a diff
    p = go[938:1008, 1842:1908]
    yy, xx = np.mgrid[:70, :66]
    save(UI + 'logo.webp', p, (((xx - 33) / 31.5) ** 2 + ((yy - 34) / 32.) ** 2 < 1), 2)
bar = world[:, 1827:1920].copy()
bar[30:345] = world[400:715, 1827:1920]; bar[840:1030] = world[400:590, 1827:1920]
save(UI + 'sidebar.webp', bar, None, 2)
cut(go, hm, (1040, 852, 1102, 912), UI + 'cursor.png', scale=1, fill=9999)

# --- panels ---------------------------------------------------------------


def blank_paper(img, box, sigma=22):
    """erase everything written on the parchment, keeping its soft shading"""
    x0, y0, x1, y1 = box
    p = img[y0:y1, x0:x1].astype(np.float32)
    ok = ((p.min(2) > 175) & (p.max(2) - p.min(2) < 75)).astype(np.float32)
    ok = nd.binary_erosion(ok, iterations=2).astype(np.float32) + 1e-4
    k = cv2.GaussianBlur(ok, (0, 0), sigma)
    s = np.dstack([cv2.GaussianBlur(p[..., i] * ok, (0, 0), sigma) / k for i in range(3)])
    f = np.zeros(ok.shape, np.float32); f[8:-8, 8:-8] = 1
    f = cv2.GaussianBlur(f, (0, 0), 4)[..., None]
    img[y0:y1, x0:x1] = (p * (1 - f) + s * f).astype(np.uint8)


a = rd(F + 'approve.png')
save(UI + 'btn-close.webp', a[64:106, 708:750].copy(), None, 2)
blank_text(a, (128, 64, 330, 106), 95)
blank_paper(a, (112, 192, 686, 770))
a[62:108, 704:754] = a[62:108, 640:690]
save(UI + 'panel-quest.webp', a)
b = cv2.resize(rd(F + 'submit.png'), (800, 1100), interpolation=cv2.INTER_CUBIC)
save(UI + 'btn-ok.webp', b[941:984, 627:671].copy(), None, 2)
save(UI + 'heart.webp', b[200:233, 601:633].copy(), None, 2)
blank_text(b, (128, 62, 330, 108), 95)
blank_paper(b, (112, 192, 686, 1003))
save(UI + 'panel-quest-tall.webp', b)

side = cv2.resize(rd(F + 'profile.png'), (377, 1080), interpolation=cv2.INTER_CUBIC)
save(UI + 'btn-gear.webp', side[24:66, 25:67].copy(), None, 2)
save(UI + 'btn-prev.webp', side[985:1026, 92:133].copy(), None, 2)
save(UI + 'btn-next.webp', side[985:1026, 252:293].copy(), None, 2)
for i, n in enumerate(['golang', 'java', 'kotlin', 'swift', 'php', 'perl']):
    y = 312 + 89 * i
    p = side[y:y + 69, 97:160]
    yy, xx = np.mgrid[:69, :63]
    m = (((xx - 31.5) / 31) ** 2 + ((yy - 31.5) / 31.5) ** 2 < 1) | (((xx - 31.5) / 29.5) ** 2 + ((yy - 37) / 31) ** 2 < 1)
    save(UI + f'lang-{n}.webp', p, m, 2)
blank_paper(side, (74, 292, 300, 850), 16)
blank_text(side, (110, 194, 262, 224), 110)
side[984:1027, 90:294] = side[1030:1031, 90:294]
for x0 in (22, 306):  # corner buttons become real buttons
    side[22:68, x0:x0 + 48] = side[82:128, 40:88]
rib = side[12:36, 148:226]
rib[:] = side[14:15, 142:143]
save(UI + 'panel-side.webp', side)

lb = rd(F + 'lb2.png')
for i, y in enumerate((300, 360, 421)):
    save(UI + f'medal-{i + 1}.webp', lb[y:y + 34, 253:281], None, 2)

# only available from the zoomed-out page render: small, so kept to small slots
page = rd(F + 'page.png'); K = 4000 / 14851
pg = lambda x, y, w, h: page[round((y + 8004) * K):round((y + 8004 + h) * K), round((x + 3614) * K):round((x + 3614 + w) * K)]
for n, x, y in [('python', 4074, -3391), ('blank', 2929, -3392)]:
    p = pg(x, y, 178.4, 194)
    hh, ww = p.shape[:2]
    yy, xx = np.mgrid[:hh, :ww]
    save(UI + f'lang-{n}.webp', p, ((xx - ww / 2) / (ww / 2 - .5)) ** 2 + ((yy - ww / 2) / (ww / 2)) ** 2 < 1, 3)
c = pg(516, -3072, 1564, 839).astype(np.float32).min(2)
al = cv2.GaussianBlur(cv2.resize(np.clip((c - 230) / 23, 0, 1), None, fx=2.6, fy=2.6, interpolation=cv2.INTER_CUBIC), (0, 0), 1.5)
save(UI + 'clouds.webp', np.full(al.shape + (3,), 255, np.uint8), al)
cat = pg(2769 + 700, -8004 + 500, 520, 160)
g = cv2.GaussianBlur(cv2.resize(cat.min(2).astype(np.float32), None, fx=6, fy=6, interpolation=cv2.INTER_CUBIC), (0, 0), 3)
save(UI + 'cat.webp', np.repeat((np.clip((g - 105) / 45, 0, 1) * 255).astype(np.uint8)[..., None], 3, 2))

# --- home -----------------------------------------------------------------
home = rd(F + 'home.png')
gc = np.full(home.shape[:2], cv2.GC_BGD, np.uint8)
hsv = cv2.cvtColor(home, cv2.COLOR_BGR2HSV)
box = np.zeros(gc.shape, bool)
cv2.fillPoly(t := box.astype(np.uint8), [np.array([(354, 150), (375, 128), (500, 132), (625, 150), (628, 205), (612, 236), (664, 230), (668, 265), (580, 315), (552, 306), (556, 280), (368, 272), (362, 215)], np.int32)], 1)
box = t.astype(bool)
hot = box & ((hsv[..., 0] < 6) | (hsv[..., 0] > 172)) & (hsv[..., 1] > 170)
yel = box & (hsv[..., 0] > 17) & (hsv[..., 0] < 30) & (hsv[..., 1] > 190) & (hsv[..., 2] > 215)
near = nd.binary_dilation(hot, iterations=6)
gc[box] = cv2.GC_PR_BGD
gc[box & near] = cv2.GC_PR_FGD
gc[hot | (yel & near)] = cv2.GC_FGD
cv2.grabCut(home, gc, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
m = nd.binary_fill_holes(cv2.morphologyEx(((gc == 1) | (gc == 3)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)))
save(UI + 'title.webp', nearest(home, ~nd.binary_erosion(m))[122:320, 348:674], m[122:320, 348:674], 3)
hole = nd.binary_dilation(m, iterations=4)
hole[336:386, 466:572] = True   # PLAY
hole[552:568, 455:568] = True   # screen-size note
clean = cv2.inpaint(home, hole.astype(np.uint8), 7, cv2.INPAINT_TELEA)
clean[:48, :48] = cv2.inpaint(home, np.pad(np.ones((47, 46), np.uint8), ((0, 577 - 47), (0, 1024 - 46))), 5, cv2.INPAINT_TELEA)[:48, :48]
up = cv2.resize(clean, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
up = np.clip(up.astype(np.float32) * 1.7 - cv2.GaussianBlur(up, (0, 0), 1.6).astype(np.float32) * .7, 0, 255).astype(np.uint8)
save(UI + 'home.webp', up)

# depth for the parallax shader: sky far, street near
hs = cv2.cvtColor(clean, cv2.COLOR_BGR2HSV).astype(int)
sky = ((hs[..., 0] > 88) & (hs[..., 0] < 118) & (hs[..., 2] > 170)) | ((hs[..., 1] < 45) & (hs[..., 2] > 215))
sky = cv2.morphologyEx(sky.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
lab, _ = nd.label(sky)
sky = np.isin(lab, np.setdiff1d(np.unique(lab[0]), [0]))
H, W = sky.shape
yy = np.mgrid[:H, :W][0] / H
depth = np.where(sky, 0, .3 + .7 * np.clip((yy - .15) / .8, 0, 1) ** 1.4)
depth = cv2.GaussianBlur(nd.grey_dilation(depth, 9).astype(np.float32), (0, 0), 6)
cv2.imwrite(UI + 'home-depth.png', (depth * 255).astype(np.uint8))
