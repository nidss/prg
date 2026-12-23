"""Field monsters and the boss. Each one is an AI problem come to life."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

WHICH, PREVIEW = (sys.argv[sys.argv.index('--') + 1:] + [None, None])[:2]
sin, cos, pi = math.sin, math.cos, math.pi
X = lambda s, p: (p[0] * s, p[1], p[2])
wave = lambda t, n=1, o=0: sin((t * n + o) * 2 * pi)
def ease(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)
def bump(t, a, b, c):
    """0 at a, 1 at b, back to 0 at c."""
    return ease((t - a) / (b - a)) if t < b else (lambda u: 1 - ease(u * 1.25) - .1 * sin(pi * max(0, u * 1.6 - .6)) * (u > .375))(min(1, (t - b) / (c - b)))
def eye(m, p, r, bone, iris='#ffcf33', slit=True, turn=0, side=1):
    m.ball(p, r, '#fff7e0', bone=bone, n=12)
    d = Vector((side * cos(math.radians(turn)), -sin(math.radians(turn)), .08)).normalized(); q = Vector(p) + d * r * .62
    m.ball(q, r * .62, iris, bone=bone, n=10); q = Vector(p) + d * r * 1.0
    m.ball(q, r * .3, '#1d1016', scale=(1, 1, 1.5 if slit else 1), bone=bone, n=8); m.ball(q + Vector((0, -.2 * r, .32 * r)), r * .13, '#ffffff', bone=bone, n=6)
def spots(p, c, color, seed, size, n, where):
    rng = np.random.default_rng(seed); q = p[where]
    if not len(q): return c
    for i in rng.integers(0, len(q), n): c = dab(c, color, size * rng.uniform(.6, 1.2) - np.linalg.norm(p - q[i], axis=1), .025)
    return c


def slime():
    """Token Slime: jelly with a few loose tokens inside."""
    rig = skeleton('slime', {'root': ((0, 0, 0), (0, 0, .2), None), 'low': ((0, 0, .05), (0, 0, .4), 'root'), 'top': ((0, 0, .4), (0, 0, .8), 'low')})
    m = Model('body'); C = '#39b98f'
    def paint(p, c):
        k = np.clip(p[:, 2] / .8, 0, 1)[:, None]; c = rgb('#1f8f7a') * (1 - k) + rgb('#86f0c0') * k
        c = dab(c, '#e8fff4', .1 - np.linalg.norm((p - np.array([-.2, -.26, .6])) * [1, .7, 1.6], axis=1), .05)
        for s in (1, -1): c = dab(c, '#ff9d9d', .055 - np.linalg.norm((p - np.array([s * .28, -.38, .3])) * [1, .6, 1.4], axis=1), .05)
        return c
    m.clay([Blob((0, 0, .3), .44, squash=(1.08, 1.05, .82), color=C, bone='low'), Blob((0, 0, .5), .28, color=C, bone='top'), Blob((.02, .02, .74), .1, (.09, .04, .86), .03, color=C, bone='top'),
            Blob((0, 0, .06), .45, squash=(1.15, 1.12, .2), color=C, bone='root'), Blob((0, 0, -.25), .28, squash=(3, 3, 1), cut=True)], h=.045, k=.14, paint=paint, spread=.12)
    for s in (1, -1):
        m.ball((s * .15, -.4, .4), .07, '#10302c', scale=(.8, .5, 1.2), bone='low'); m.ball((s * .15 + .02, -.436, .435), .022, '#ffffff', bone='low', n=8)
    m.ball((0, -.445, .31), .05, '#10302c', scale=(1.3, .4, .7), bone='low'); m.ball((0, -.455, .295), .03, '#ff7a86', scale=(1.2, .4, .6), bone='low', n=8)
    for x, y, z, r in ((.33, -.2, .5, 20), (-.36, .02, .42, -30), (.1, .32, .62, 50)): m.box((x, y, z), (.13, .13, .13), '#ffd75a', rot=(r, r * .7, r), bevel=.025, bone='low', top='#fff0a8')
    m.build(rig=rig, ao=.3)
    def sq(a): return {'low@': (0, 0, a * .05), 'top@': (0, 0, a * .12)}
    animate(rig, 'idle', 1.6, lambda t: {**sq(wave(t)), 'top': (wave(t, 1, .2) * 4, wave(t) * 4, 0)})
    def hop(t):
        """Gather, spring, stretch in the air, land and wobble."""
        air = sin(pi * (t - .28) / .42) if .28 < t < .7 else 0; low = bump(t, .04, .22, .32) + 1.1 * bump(t, .66, .76, .94); wob = .35 * bump(t, .84, .92, 1)
        return {'root@': (0, 0, air * .34), **sq(1.5 * air - 1.7 * low + wob), 'low': (14 * bump(t, .2, .34, .5) - 16 * bump(t, .45, .64, .8), 0, 0), 'top': (-10 * bump(t, .22, .38, .55) + 16 * bump(t, .62, .74, .95), 0, 0)}
    animate(rig, 'walk', .7, hop)
    animate(rig, 'attack', .7, lambda t: {'root@': (0, -.6 * bump(t, .3, .55, 1) + .15 * bump(t, 0, .28, .4), .28 * bump(t, .3, .45, .6)), 'low': (26 * bump(t, .3, .55, .9), 0, 0), **sq(-1.8 * bump(t, 0, .25, .4) + 1.8 * bump(t, .35, .5, .8))})
    animate(rig, 'hit', .35, lambda t: {'low': (-22 * bump(t, 0, .3, 1), 0, 14 * bump(t, 0, .3, 1)), **sq(-2 * bump(t, 0, .3, 1))})
    animate(rig, 'die', .8, lambda t: {'low@': (0, 0, -.12 * ease(t * 1.4)), 'top@': (0, 0, -.42 * ease(t * 1.4)), 'top': (40 * ease(t), 0, 0)})
    return rig, (0, 0, .42), 3.6


def biped(name, S, back, belly, mark, big, pattern):
    """Raptor and tyrant share a build; big thickens the head and legs and shortens the arms."""
    f = 1.22 if big else 1.
    neck, head = ((0, -.62, 1.5), (0, -.98, 1.66)) if big else ((0, -.52, 1.42), (0, -.72, 1.68))
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'hips': ((0, .1, 1.05), (0, -.25, 1.15), 'root'), 'chest': ((0, -.25, 1.15), (0, neck[1], neck[2]), 'hips'), 'head': (neck, (0, head[1] - .4, head[2]), 'chest'),
         'jaw': ((0, head[1] + .02, head[2] - .12), (0, head[1] - .45, head[2] - .16), 'head'), 'tail1': ((0, .3, 1.08), (0, .85, 1.12), 'hips'), 'tail2': ((0, .85, 1.12), (0, 1.35, 1.2), 'tail1'), 'tail3': ((0, 1.35, 1.2), (0, 1.9, 1.36), 'tail2')}
    for s, n in ((1, 'L'), (-1, 'R')):
        B[f'leg{n}'] = (X(s, (.24, .08, 1.0)), X(s, (.28, -.14, .6)), 'hips'); B[f'shin{n}'] = (X(s, (.28, -.14, .6)), X(s, (.28, .16, .24)), f'leg{n}'); B[f'foot{n}'] = (X(s, (.28, .16, .24)), X(s, (.28, -.12, .05)), f'shin{n}')
        B[f'arm{n}'] = (X(s, (.2, -.42, 1.2)), X(s, (.26, -.56, 1.0)), 'chest'); B[f'fore{n}'] = (X(s, (.26, -.56, 1.0)), X(s, (.24, -.74, .96)), f'arm{n}')
    B = {k: (tuple(c * S for c in a), tuple(c * S for c in b), p) for k, (a, b, p) in B.items()}
    rig = skeleton(name, B); m = Model('body')
    b = lambda a, ra, z=None, rb=None, bone=None, col=back, sq=(1, 1, 1): Blob([c * S for c in a], ra * S, [c * S for c in z] if z else None, rb * S if rb else None, color=col, bone=bone, squash=sq)
    hx, hy, hz = head
    blobs = [b((0, .12, 1.06), .3 * f, (0, -.25, 1.14), .29 * f, 'hips'), b((0, -.25, 1.14), .29 * f, (0, -.42, 1.24), .24 * f, 'chest'), b((0, -.42, 1.26), .22 * f, neck, .17 * f, 'chest'), b(neck, .17 * f, head, .17 * f, 'head'),
             b((0, hy, hz + .02), .2 * f, (0, hy - .38, hz - .02), .115 * f, 'head', sq=(.95, 1, .9)), b((0, .3, 1.08), .25 * f, (0, .85, 1.12), .15 * f, 'tail1'), b((0, .85, 1.12), .15 * f, (0, 1.35, 1.2), .08 * f, 'tail2'), b((0, 1.35, 1.2), .08 * f, (0, 1.95, 1.38), .02, 'tail3')]
    for s in (1, -1): blobs += [b((s * .1, hy - .05, hz + .14 * f), .07 * f, (s * .07, hy - .22, hz + .1 * f), .05, 'head')]
    def paint(p, c):
        q = p / S; axis = np.interp(-q[:, 1], [-1.9, -.85, 0, .4, -neck[1], -hy, .5 - hy], [1.36, 1.12, 1.08, 1.2, neck[2], hz, hz - .05])
        c = dab(c, belly, axis - .09 * f - q[:, 2], .1)
        return pattern(q, c, axis)
    m.clay(blobs, h=.05 * S, k=.1 * S, paint=paint, spread=.08 * S)
    m.clay([b((0, hy + .06, hz - .14 * f), .1 * f, (0, hy - .36, hz - .17 * f), .065 * f, 'jaw', belly, (1.15, 1, .7))], h=.035 * S, k=.03, paint=lambda p, c: dab(c, back, .02 * S - (p[:, 2] - (hz - .22 * f) * S) if False else np.full(len(p), -1.)))
    for s, n in ((1, 'L'), (-1, 'R')):
        legs = [b((s * .22, .1, 1.02), .2 * f, (s * .29, -.12, .62), .115 * f, f'leg{n}'), b((s * .29, -.12, .62), .11 * f, (s * .28, .16, .25), .065 * f, f'shin{n}'), b((s * .28, .16, .25), .065 * f, (s * .28, -.02, .07), .07 * f, f'foot{n}')] + [b((s * .28, -.02, .07), .06 * f, (s * .28 + d, -.2 + abs(d) * .5, .05), .045 * f, f'foot{n}') for d in (-.09, 0, .09)]
        m.clay(legs, h=.042 * S, k=.05 * S, paint=lambda p, c: dab(c, mark, .5 - p[:, 2] / S - .3, .16), spread=.06 * S)
        for d in (-.09, 0, .09): m.cone([c * S for c in (s * .28 + d * 1.05, -.225 + abs(d) * .5, .05)], .03 * f * S, .002, .12 * S, '#f7edd2', rot=(97, 0, d * -200 * 0), n=6, bone=f'foot{n}')
        a = .72 if big else 1
        m.clay([b((s * .2, -.42, 1.2), .085 * f * a, (s * .28, -.42 - .14 * a, 1.2 - .2 * a), .055, f'arm{n}'), b((s * .28, -.42 - .14 * a, 1.2 - .2 * a), .055, (s * .25, -.42 - .32 * a, 1.2 - .24 * a), .042, f'fore{n}')], h=.034 * S, k=.03 * S)
        for d in (-.03, .03): m.cone([c * S for c in (s * .25 + d, -.42 - .34 * a, 1.2 - .24 * a)], .02 * S, .002, .09 * S, '#f7edd2', rot=(118, 0, 0), n=5, bone=f'fore{n}')
        eye(m, [c * S for c in (s * .165 * f, hy - .06, hz + .08 * f)], .058 * f * S, 'head', turn=42, side=s)
        m.box([c * S for c in (s * .17 * f, hy - .07, hz + .15 * f)], (.1 * f * S, .17 * f * S, .035 * S), back, rot=(16, s * 14, s * 12), bevel=.012 * S, bone='head')
        for i in range(5 if big else 4):
            y = hy - .16 - i * .058; m.cone([c * S for c in (s * (.115 - i * .013) * f, y, hz - .06 * f)], .021 * f * S, .002, .075 * f * S, '#fffbea', rot=(180, 0, 0), n=5, bone='head')
            m.cone([c * S for c in (s * (.095 - i * .012) * f, y + .03, hz - .15 * f)], .018 * f * S, .002, .06 * f * S, '#fffbea', n=5, bone='jaw')
        m.ball([c * S for c in (s * .045, hy - .47 if big else hy - .455, hz + .04)], .016 * S, '#3a1c1c', bone='head', n=6)
    for i in range(9 if big else 7):  # crest down the back
        u = i / (8 if big else 6); y = hy + .12 + u * (1.5 - hy) * .72; z = float(np.interp(-y, [-1.9, -.85, 0, .4, -neck[1], -hy], [1.36, 1.12, 1.08, 1.2, neck[2], hz])) + float(np.interp(-y, [-1.35, -.85, 0, .4, -neck[1], -hy], [.07, .14, .29, .24, .16, .18])) * f
        r = (.055 + .035 * sin(u * pi)) * f; m.cone([c * S for c in (0, y, z - .03)], r * S, .003, r * 2.6 * S, mark, rot=(-34, 0, 0), n=5, bone=('head' if u < .15 else 'chest' if u < .4 else 'hips' if u < .68 else 'tail1'), smooth=False, scale=(.45, 1, 1))
    m.build(rig=rig, ao=.45, ao_len=.6 * S, keep=.55)
    duty, step, lift = (.56, .36, .2) if big else (.42, .42, .3)
    def legs(t, dx, dz):
        """Both feet through a stride, toes gripping the ground, while the hips are at (dx to the side, dz up)."""
        out = {}
        for n, u in (('L', t % 1), ('R', (t + .5) % 1)):
            along, air = stride(u, duty); k = u / duty
            pitch = 46 * max(0, (k - .5) / .5) ** 1.5 if air is None else 46 * (1 - air) ** 1.3 * (1 + air) - 14 * max(0, air - .5)
            up = 0 if air is None else lift * sin(pi * air) ** 1.2; a = math.radians(pitch); y, z = .16 + .12, .24      # turning on the toes
            ay, az = -.12 + along * step + y * cos(a) - z * sin(a), up + y * sin(a) + z * cos(a)
            th, sh = reach_leg((.08, 1.0), (-.14, .6), (.16, .24), ay, az - dz)
            out |= {f'leg{n}': (th, math.degrees(math.atan2(dx, 1)), 0), f'shin{n}': (sh, 0, 0), f'foot{n}': (pitch - th - sh, 0, 0)}
        return out
    def tail(t, k, n=1): return {'tail1': (0, 0, wave(t, n) * 9 * k), 'tail2': (0, 0, wave(t, n, -.12) * 13 * k), 'tail3': (0, 0, wave(t, n, -.24) * 16 * k)}
    animate(rig, 'idle', 2.2, lambda t: {**tail(t, 1), 'hips@': (0, 0, (wave(t) - 1) * .012 * S), 'chest': (wave(t) * 2.5, 0, 0), 'head': (-wave(t) * 2, 0, wave(t, 1, .1) * 8), 'jaw': (max(0, wave(t)) * 7, 0, 0), 'armL': (wave(t) * 5, 0, 0), 'armR': (wave(t) * 5, 0, 0)})
    def walk(t):
        c, mid, up = cos(t * 2 * pi), cos((t - duty / 2) * 2 * pi), cos((t - duty / 2) * 4 * pi); dx, dz = .05 * mid, -.09 + (.025 if big else -.035) * up
        return {**legs(t, dx, dz), 'hips@': (dx * S, 0, dz * S), 'hips': (2 - up * 1.5, -mid * 3, -c * 5), 'chest': (2 + up * 2, mid * 3, c * 9), 'head': (-3 - up * 4, 0, -c * 5), 'jaw': (4 + 4 * up, 0, 0),
                'tail1': (up * 3, 0, c * 10), 'tail2': (up * 4, 0, cos(t * 2 * pi - .7) * 12), 'tail3': (up * 4, 0, cos(t * 2 * pi - 1.4) * 14), 'armL': (c * 12 - 6, 0, 0), 'armR': (-c * 12 - 6, 0, 0), 'foreL': (-10 - up * 6, 0, 0), 'foreR': (-10 - up * 6, 0, 0)}
    animate(rig, 'walk', 1.0 if big else .5, walk); print(name, 'walks at', round(2 * step * S / duty / (1.0 if big else .5), 2))
    animate(rig, 'attack', 1.0 if big else .7, lambda t: {'hips': (-16 * bump(t, 0, .3, .5) + 20 * bump(t, .35, .55, 1), 0, 0), 'chest': (-14 * bump(t, 0, .3, .5) + 16 * bump(t, .35, .55, 1), 0, 0), 'head': (-20 * bump(t, 0, .3, .5) + 10 * bump(t, .4, .55, 1), 0, 0), 'jaw': (46 * bump(t, .1, .42, .56), 0, 0),
        'root@': (0, (.14 * bump(t, 0, .3, .45) - .42 * bump(t, .35, .55, 1)) * S, 0), 'tail1': (-14 * bump(t, .3, .5, 1), 0, 0), 'armL': (-40 * bump(t, .3, .5, 1), 0, 0), 'armR': (-40 * bump(t, .3, .5, 1), 0, 0)}, keys=18)
    animate(rig, 'roar', 1.8, lambda t: {'hips': (-14 * bump(t, 0, .3, 1), 0, 0), 'chest': (-12 * bump(t, 0, .3, 1), 0, 0), 'head': (-14 * bump(t, 0, .3, 1), 0, wave(t, 5) * 6 * bump(t, .2, .5, 1)), 'jaw': (50 * bump(t, .1, .35, 1), 0, 0), **tail(t, 2, 3)}, keys=30)
    animate(rig, 'hit', .4, lambda t: {'chest': (-14 * bump(t, 0, .3, 1), 0, 12 * bump(t, 0, .3, 1)), 'head': (-12 * bump(t, 0, .3, 1), 0, 16 * bump(t, 0, .3, 1)), 'jaw': (24 * bump(t, 0, .3, 1), 0, 0)})
    animate(rig, 'die', 1.1, lambda t: {'root': (0, 84 * ease(t * 1.5 - .25), 0), 'root@': (0, 0, .3 * S * ease(t * 1.5 - .25)), 'head': (18 * ease(t * 2), 0, 0), 'jaw': (26 * ease(t * 2), 0, 0), 'legL': (-26 * ease(t), 0, 0), 'legR': (20 * ease(t), 0, 0), 'tail1': (0, 0, 14 * ease(t)), 'tail2': (0, 0, 20 * ease(t))}, keys=16)
    return rig, (0, .15 * S, .95 * S), 7.6 * S


def raptor():
    """Overfit Raptor: it has learned one pattern far too well, stripes everywhere."""
    def stripes(q, c, axis):
        s = np.sin(q[:, 1] * 17 + np.sin(q[:, 2] * 9) * .8); return dab(c, '#3b2178', np.where(q[:, 2] > axis - .04, (s - .45) * .06, -1), .03)
    return biped('raptor', .78, '#8a55d6', '#ead7ff', '#ff7ac2', False, stripes)
def tyrant():
    """The Hallucinator: sure of itself, and wrong. Its hide shimmers with false colours."""
    def shimmer(q, c, axis):
        c = spots(q, c, '#ff9d2e', 3, .1, 26, q[:, 2] > axis + .05); return spots(q, c, '#ffe27a', 5, .05, 24, q[:, 2] > axis + .05)
    return biped('tyrant', 1.9, '#c23a34', '#f6d3a4', '#5b1b3f', True, shimmer)


def stego():
    """Data Leaker: plates like server racks, dripping with other people's data."""
    S = 1.; back, belly, mark = '#d98b3a', '#ffe2ae', '#38b6c9'
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'body': ((0, .3, .8), (0, -.4, .75), 'root'), 'neck': ((0, -.5, .72), (0, -.85, .6), 'body'), 'head': ((0, -.85, .6), (0, -1.2, .52), 'neck'), 'tail1': ((0, .55, .74), (0, 1.0, .66), 'body'), 'tail2': ((0, 1.0, .66), (0, 1.55, .74), 'tail1')}
    for s, n in ((1, 'L'), (-1, 'R')): B[f'fl{n}'] = (X(s, (.27, -.38, .6)), X(s, (.29, -.4, .06)), 'body'); B[f'hl{n}'] = (X(s, (.29, .34, .66)), X(s, (.31, .32, .06)), 'body')
    rig = skeleton('stego', B); m = Model('body')
    def paint(p, c):
        c = dab(c, belly, .56 - p[:, 2] + .12 * np.abs(p[:, 1]), .12); return spots(p, c, '#a85a1c', 4, .07, 34, p[:, 2] > .85)
    m.clay([Blob((0, .36, .8), .42, (0, -.3, .74), .36, squash=(.95, 1, 1), color=back, bone='body'), Blob((0, -.4, .7), .25, (0, -.82, .6), .16, color=back, bone='neck'), Blob((0, -.86, .6), .17, (0, -1.14, .52), .1, color=back, bone='head'),
            Blob((0, .6, .76), .27, (0, 1.0, .66), .15, color=back, bone='tail1'), Blob((0, 1.0, .66), .15, (0, 1.58, .74), .05, color=back, bone='tail2')], h=.05, k=.12, paint=paint, spread=.08)
    for s, n in ((1, 'L'), (-1, 'R')):
        for b, x, y, z, r in ((f'fl{n}', .27, -.38, .6, .13), (f'hl{n}', .29, .34, .66, .17)):
            m.clay([Blob((s * x, y, z), r, (s * (x + .02), y, .12), r * .72, color=back, bone=b), Blob((s * (x + .02), y - .03, .06), r * .8, squash=(1, 1.1, .7), color='#a85a1c', bone=b)], h=.042, k=.04)
            for d in (-.06, 0, .06): m.ball((s * (x + .02) + d, y - r * .95, .045), .032, '#fff2d4', scale=(.9, 1, .9), bone=b, n=6)
        eye(m, (s * .13, -.94, .68), .05, 'head', iris='#48d8f0', slit=False, turn=35, side=s); m.ball((s * .05, -1.205, .56), .014, '#5a2a10', bone='head', n=6)
    m.box((0, -1.15, .47), (.13, .1, .012), '#8a3f1c', bevel=.004, bone='head')
    for i in range(7):  # paired plates
        u = i / 6; y = -.52 + u * 1.45; z = float(np.interp(y, [-.6, -.3, .36, .6, 1.0], [.92, 1.1, 1.22, 1.02, .8])); k = .2 + .24 * sin(u * pi) ** .8; s = 1 if i % 2 else -1
        out = [(-k * .42, 0), (-k * .62, k * .5), (-k * .2, k * 1.05), (k * .12, k * 1.25), (k * .55, k * .6), (k * .42, 0)]
        vs = m.prism([(a + y, b + z - .06) for a, b in out], -.03, .03, '#1f8ea6', bone='body' if y < .55 else 'tail1', top='#9ff3ff', axis='x')
        bmesh.ops.transform(m.bm, matrix=Matrix.Translation((s * .07, y, z)) @ Matrix.Rotation(math.radians(s * 14), 4, 'Y') @ Matrix.Translation((0, -y, -z)), verts=vs)
    for y, s in ((1.4, 1), (1.4, -1), (1.54, 1), (1.54, -1)): m.cone((s * .03, y, .73), .035, .003, .28, '#fff2d4', rot=(-30, s * 62, 0), n=6, bone='tail2')
    m.build(rig=rig, ao=.45, ao_len=.5, keep=.6)
    animate(rig, 'idle', 2.6, lambda t: {'tail1': (0, 0, wave(t) * 10), 'tail2': (0, 0, wave(t, 1, -.15) * 14), 'neck': (wave(t) * 4, 0, 0), 'head': (-wave(t) * 5, 0, wave(t, 1, .2) * 10), 'body@': (0, 0, wave(t) * .012)})
    def walk(t):
        """Four beats: hind, fore, other hind, other fore."""
        a, c = sin(t * 2 * pi), cos(t * 2 * pi); thud = abs(sin(t * 4 * pi + .5))
        return {**post('hlL', t, .64, 24, .11), **post('flL', t + .75, .64, 26, .11), **post('hlR', t + .5, .64, 24, .11), **post('flR', t + .25, .64, 26, .11), 'body': (sin(t * 4 * pi) * 1.5, c * 3.5, a * 4), 'body@': (c * .025, 0, thud * .035 - .02), 'neck': (thud * 4, 0, -a * 5),
                'head': (-thud * 5, 0, -a * 4), 'tail1': (thud * 3, 0, -c * 11), 'tail2': (thud * 4, 0, -cos(t * 2 * pi - .8) * 15)}
    animate(rig, 'walk', .9, walk); print('stego walks at', round(4 * sin(math.radians(25)) * .55 / 2 / .64 / .9, 2))
    animate(rig, 'attack', .9, lambda t: {'root': (0, 0, 35 * bump(t, 0, .3, .5) - 120 * bump(t, .35, .6, 1)), 'tail1': (0, 0, 30 * bump(t, 0, .3, .5) - 34 * bump(t, .4, .6, 1)), 'tail2': (0, 0, 36 * bump(t, 0, .32, .5) - 40 * bump(t, .42, .62, 1)), 'body@': (0, 0, -.05 * bump(t, .1, .4, .8))}, keys=20)
    animate(rig, 'hit', .4, lambda t: {'body': (0, 0, 8 * bump(t, 0, .3, 1)), 'neck': (-16 * bump(t, 0, .3, 1), 0, 14 * bump(t, 0, .3, 1)), 'body@': (0, .06 * bump(t, 0, .3, 1), 0)})
    animate(rig, 'die', 1.0, lambda t: {'root': (0, 88 * ease(t * 1.5 - .3), 0), 'root@': (0, 0, .36 * ease(t * 1.5 - .3)), 'neck': (20 * ease(t * 2), 0, 0), 'tail1': (0, 0, 18 * ease(t)), 'flL': (-14 * ease(t), 0, 0), 'hlL': (14 * ease(t), 0, 0)}, keys=16)
    return rig, (0, .1, .7), 6.4


Model.facet = {'slime': .16, 'raptor': .17, 'stego': .15, 'tyrant': .16}[WHICH]
reset()
rig, target, dist = {'slime': slime, 'raptor': raptor, 'stego': stego, 'tyrant': tyrant}[WHICH]()
export(WHICH); save_blend(WHICH)
if PREVIEW:
    studio(520, 420, target, dist, yaw=-42, pitch=16)
    for i, (n, t) in enumerate((('idle', 0), ('walk', .25), ('attack', .5))): play(rig, n, t); shot(f'{PREVIEW}/{WHICH}{i}.png')
