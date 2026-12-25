"""Draws the seamless close-up patterns of every material on one sheet, five across: red and green hold the slope,
blue how light it is and alpha how rough. Run with Blender's Python: blender -b -P surfaces.py"""
import numpy as np, os, zlib, struct
N = 512; Y, X = np.mgrid[0:N, 0:N] / N; tau = 2 * np.pi
def noise(f, seed, fy=None):
    """Smooth value noise that repeats; f cells across, fy down."""
    fy = fy or f; r = np.random.default_rng(seed).random((fy, f)); x, y = X * f, Y * fy; i, j = x.astype(int), y.astype(int); u, v = x - i, y - j; u, v = u * u * u * (u * (u * 6 - 15) + 10), v * v * v * (v * (v * 6 - 15) + 10)
    a = lambda dj, di: r[(j + dj) % fy, (i + di) % f]; return (a(0, 0) * (1 - u) + a(0, 1) * u) * (1 - v) + (a(1, 0) * (1 - u) + a(1, 1) * u) * v
def fbm(f, seed, n=5, gain=.5, fy=None): return sum(noise(f * 2 ** i, seed + i, (fy or f) * 2 ** i) * gain ** i for i in range(n) if f * 2 ** i <= N) / sum(gain ** i for i in range(n) if f * 2 ** i <= N)
def cells(n, seed, wide=1.):
    """Distance to the nearest point, to the edge between points, and a number for each cell."""
    r = np.random.default_rng(seed); g = np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2); p = (g + .5 + (r.random((n * n, 2)) - .5) * .85) / n; v = r.random(n * n)
    d1 = np.full((N, N), 9.); d2 = d1.copy(); w = np.zeros((N, N))
    ci, cj = (X * n).astype(int), (Y * n).astype(int)
    for a in range(-2, 3):
        for b in range(-2, 3):
            k = ((cj + b) % n) * n + (ci + a) % n; q = p[k]; dx = X - q[..., 0]; dy = Y - q[..., 1]; dx -= np.round(dx); dy -= np.round(dy); d = np.hypot(dx * wide, dy) * n
            near = d < d1; d2 = np.where(near, d1, np.minimum(d2, d)); w = np.where(near, v[k], w); d1 = np.where(near, d, d1)
    return d1, d2 - d1, w
lift = lambda a, lo, hi: np.clip((a - lo) / (hi - lo), 0, 1) ** 2 * (3 - 2 * np.clip((a - lo) / (hi - lo), 0, 1))
def layer(h, light, rough, steep):
    """h in the units of steep: how strongly the height bends the light."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * steep; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * steep; n = np.sqrt(dx * dx + dy * dy + 1)
    return np.stack([-dx / n * .5 + .5, dy / n * .5 + .5, np.clip(light, 0, 1), np.clip(rough, 0, 1)], -1)   # rows go down in a picture, so dy turns around
half = np.full((N, N), .5)
def bricks(nx, ny, gap, seed, shift=.5):
    row = (Y * ny).astype(int); x = (X * nx + shift * (row % 2)) % nx; col = x.astype(int); u, v = x - col, Y * ny - row; e = np.minimum(np.minimum(u, 1 - u) * ny / nx * 1., np.minimum(v, 1 - v)); val = np.random.default_rng(seed).random((ny, nx))[row, col]; return lift(e, gap * .4, gap * 1.6), val
def make():
    out = []; f = fbm(4, 1); g = fbm(32, 9, 4)
    out.append(layer(fbm(8, 3), .5 + (f - .5) * .3, .5 + (g - .5) * .5, 1.2))                                                      # 0 plain
    d, e, w = cells(60, 4); out.append(layer(lift(e, 0, .5) * .3 + fbm(16, 5) * .6, .5 + (f - .5) * .2, .5 + (g - .5) * .5, 1.2))    # 1 skin
    t = 48; a, b = np.sin(X * tau * t / 2) ** 2, np.sin(Y * tau * t / 2) ** 2; over = ((X * t).astype(int) + (Y * t).astype(int)) % 2; w = np.where(over, a ** .6 * (.6 + .4 * b), b ** .6 * (.6 + .4 * a)); out.append(layer(w + g * .7 + f * 1.5, .5 + (w - .6) * .3 + (g - .5) * .35 + (f - .5) * .25, .5 + (g - .5) * .3, 1.5))   # 2 cloth
    d, e, w = cells(44, 6); d2, e2, _ = cells(18, 7); h = lift(e, 0, .35) + .5 * lift(e2, 0, .25); out.append(layer(h + fbm(4, 8) * 1.2, .44 + (h - 1) * .16 + (fbm(5, 11) - .5) * .6, .52 - (h - 1) * .25 + (f - .5) * .6, 1.1))   # 3 leather
    s = fbm(4, 12, 4, .7, 128); q = fbm(3, 13, 6, .6); out.append(layer(s * .5 + q * .8, .5 + (q - .5) * .4 + (s - .5) * .2, .5 + (q - .5) * 1.1 + (s - .5) * .4, 1.))   # 4 metal
    s = fbm(64, 14, 3, .7, 2); s2 = fbm(20, 15, 3, .6, 1); h = s * .6 + s2 * .9; out.append(layer(h * 1.6, .5 + (h - .75) * .9, .5 + (s - .5) * .4, 1.5))   # 5 hair
    p = fbm(12, 16, 6, .62); out.append(layer(p * 1.7, .5 + (p - .5) * .22 + (fbm(2, 17, 3) - .5) * .08, .5 + (g - .5) * .4, 1.5))   # 6 plaster
    p = fbm(6, 18, 7, .6); d, e, w = cells(5, 19); c = lift(e + (p - .5) * .4, .0, .09); out.append(layer(p * 3.2 + c * .4, .5 + (p - .5) * .8 - (1 - c) * .18, .5 + (p - .5) * .5, 2.))   # 7 stone
    x = fbm(3, 20, 3, .5, 1); r = np.sin((X * 8 + x * 5) * tau) * .5 + .5; s = fbm(96, 21, 2, .6, 3); h = r * .5 + s * .8; out.append(layer(h, .5 + (r - .5) * .32 + (s - .5) * .45, .5 + (s - .5) * .5, 1.4))   # 8 wood
    c, v = bricks(4, 6, .035, 22); p = fbm(12, 23, 5); out.append(layer(c * 1.6 + p * .7 + v * .25, .5 + (v - .5) * .28 + (p - .5) * .3 - (1 - c) * .3, .5 + (p - .5) * .5, 1.8))   # 9 roof
    d, e, w = cells(22, 24, 1.5); p = fbm(8, 25, 4); h = lift(1 - d, .1, .8); out.append(layer(h * 1.8 + w * .8, .42 + h * .25 + (w - .5) * .45 + (p - .5) * .3, .5 + (w - .5) * .3, 1.8))   # 10 leaf
    d, e, w = cells(26, 26); h = lift(e, 0, .5) * (1 - d * .35); p = fbm(6, 27, 4); out.append(layer(h * 2.4 + p, .5 + (h - .6) * .3 + (w - .5) * .22 + (p - .5) * .3, .52 - (h - .6) * .4, 1.9))   # 11 hide
    out.append(layer(fbm(2, 28, 2), .5 + (f - .5) * .1, half, .8)); out.append(layer(half, half, half, 0)); q = fbm(5, 29, 3); out.append(layer(q * 2, .5 + (q - .5) * .4, half, 1.2))   # 12 glass 13 eye 14 jelly
    s = fbm(14, 30, 5, .62, 3); h = np.abs(s - .5) * 2; out.append(layer(h * 5, .3 + h * .9, .5 + (s - .5) * .4, 2.2))   # 15 bark
    b1 = fbm(48, 31, 3, .7, 24); b2 = fbm(80, 32, 2, .7, 48); p = fbm(4, 33, 4); h = b1 + b2 * .8; out.append(layer(h * 2.4, .5 + (h - .9) * .9 + (p - .5) * .5, .5 + (b2 - .5) * .3, 2.))   # 16 grass
    d, e, w = cells(26, 34); p = fbm(5, 35, 6, .6); peb = lift(.42 - d, 0, .25) * (w > .62); out.append(layer(p * 3 + peb * 1.4, .5 + (p - .5) * .75 + peb * (w - .7) * .7, .5 - peb * .2, 1.8))   # 17 soil
    s = np.sin((Y * 14 + fbm(4, 36, 4) * 2.4) * tau) * .5 + .5; p = fbm(128, 37, 2); out.append(layer(s * 1.2 + p * .8, .5 + (s - .5) * .1 + (p - .5) * .35, half, 1.2))   # 18 sand
    c, v = bricks(3, 4, .02, 38); p = fbm(14, 39, 6, .62); q = fbm(3, 40, 3); out.append(layer(c * 2 + p * .8, .5 + (v - .5) * .26 + (p - .5) * .35 + (q - .5) * .25 - (1 - c) * .34, .5 + (p - .5) * .5 + (1 - c) * .2, 1.7))   # 19 paving
    return out
L = make(); rows = 4; sheet = np.concatenate([np.concatenate(L[r * 5:r * 5 + 5], 1) for r in range(rows)], 0); a = (sheet * 255 + .5).astype(np.uint8); h, w = a.shape[:2]
raw = b''.join(b'\0' + a[i].tobytes() for i in range(h)); ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game', 'Assets', 'Art', 'surfaces.png')
open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 6)) + ch(b'IEND', b'')); print('SHEET', w, h, os.path.getsize(path) // 1024, 'kB')
