"""Creatures of the other nine towns. The game recolours them, so one body serves several places."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

sin, cos, pi = math.sin, math.cos, math.pi
X = lambda s, p: (p[0] * s, p[1], p[2])
wave = lambda t, n=1, o=0: sin((t * n + o) * 2 * pi)
def ease(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)
def bump(t, a, b, c): return ease((t - a) / (b - a)) if t < b else (lambda u: 1 - ease(u * 1.25) - .1 * sin(pi * max(0, u * 1.6 - .6)) * (u > .375))(min(1, (t - b) / (c - b)))
SIDES = ((1, 'L'), (-1, 'R'))
def eye(m, p, r, bone, iris='#ffcf33', turn=0, side=1, slit=1.0, white='#fffdf2'):
    m.ball(p, r, white, bone=bone, n=12); d = Vector((side * sin(math.radians(turn)), -cos(math.radians(turn)), .05)).normalized()
    m.ball(Vector(p) + d * r * .6, r * .64, iris, bone=bone, n=10); m.ball(Vector(p) + d * r * .98, r * .32, '#1d1016', scale=(1, 1, slit), bone=bone, n=8); m.ball(Vector(p) + d * r * 1.06 + Vector((0, 0, .3 * r)), r * .15, '#ffffff', bone=bone, n=6)
def grad(lo, hi, z0, z1): return lambda p, c: rgb(lo) + (rgb(hi) - rgb(lo)) * np.clip((p[:, 2] - z0) / (z1 - z0), 0, 1)[:, None]


def crab():
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'body': ((0, .1, .42), (0, -.35, .5), 'root')}
    for s, n in SIDES:
        B[f'arm{n}'] = (X(s, (.42, -.3, .45)), X(s, (.72, -.5, .55)), 'body'); B[f'claw{n}'] = (X(s, (.72, -.5, .55)), X(s, (.66, -.95, .62)), f'arm{n}')
        for i in range(3): B[f'leg{n}{i}'] = (X(s, (.4, -.05 + i * .22, .4)), X(s, (.85, -.1 + i * .3, .02)), 'body')
    rig = skeleton('crab', B); m = Model('body'); C, D = '#e8664a', '#ffd9b0'
    m.clay([Blob((0, .08, .46), .42, squash=(1.2, 1, .62), color=C, bone='body'), Blob((0, -.18, .42), .3, squash=(1.25, 1, .6), color=C, bone='body'), Blob((0, 0, .1), .4, squash=(1.4, 1.2, .3), cut=True)], h=.05, k=.1, paint=lambda p, c: dab(rgb('#c8432f') * (1 - np.clip((p[:, 2] - .3) / .4, 0, 1)[:, None]) + rgb('#ff9068') * np.clip((p[:, 2] - .3) / .4, 0, 1)[:, None], D, .36 - p[:, 2], .06))
    for i in range(5): a = -.9 + i * .45; m.cone((sin(a) * .4, .2 + cos(a) * .22, .6), .07, .005, .2, D, rot=(-38 * cos(a), 38 * sin(a), 0), n=5, bone='body', smooth=False)
    for s, n in SIDES:
        m.clay([Blob((s * .4, -.28, .44), .09, (s * .72, -.5, .54), .08, color=C, bone=f'arm{n}')], h=.045, k=.04)
        big = 1.15 if s > 0 else .95
        m.clay([Blob((s * .72, -.6, .58), .17 * big, (s * .7, -.8, .62), .13 * big, squash=(.8, 1, 1.05), color=C, bone=f'claw{n}'), Blob((s * .8, -.85, .64), .08 * big, (s * .7, -1.08, .66), .025, color='#fff0d8', bone=f'claw{n}'), Blob((s * .6, -.85, .6), .07 * big, (s * .64, -1.05, .62), .022, color='#fff0d8', bone=f'claw{n}')], h=.045, k=.03)
        for i in range(3):
            y = -.05 + i * .22; m.clay([Blob((s * .38, y, .4), .07, (s * .72, y - .02 + i * .05, .5), .055, color=C, bone=f'leg{n}{i}'), Blob((s * .72, y - .02 + i * .05, .5), .055, (s * .92, y - .06 + i * .1, .02), .025, color='#a83424', bone=f'leg{n}{i}')], h=.04, k=.02)
        m.cone((s * .16, -.4, .6), .03, .025, .2, C, n=6, bone='body'); eye(m, (s * .16, -.42, .85), .085, 'body', '#2f2a4a', side=s, turn=8)
    m.box((0, -.5, .43), (.2, .03, .03), '#7a2418', bevel=.008, bone='body')
    m.build(rig=rig, ao=.4, ao_len=.4)
    def step(t, k=1): return {f'leg{n}{i}': (0, s * (max(0, wave(t, 1, i / 3 + (.5 if s < 0 else 0)))) * -22 * k, wave(t, 1, i / 3 + (.25 if s > 0 else .75)) * 16 * k) for s, n in SIDES for i in range(3)}
    animate(rig, 'idle', 1.8, lambda t: {'body@': (0, 0, wave(t) * .02), 'armL': (0, 0, wave(t) * 6), 'armR': (0, 0, -wave(t, 1, .3) * 6), 'clawL': (wave(t, 1, .1) * 8, 0, 0), 'clawR': (wave(t, 1, .6) * 8, 0, 0)})
    animate(rig, 'walk', .6, lambda t: {**step(t), 'body@': (wave(t) * .03, 0, abs(wave(t)) * .04), 'body': (0, wave(t) * 4, 0)}, keys=16)
    animate(rig, 'attack', .7, lambda t: {'armL': (24 * bump(t, 0, .3, .55), 0, 40 * bump(t, 0, .28, .5) - 34 * bump(t, .35, .52, .9)), 'armR': (24 * bump(t, 0, .3, .55), 0, -40 * bump(t, 0, .28, .5) + 34 * bump(t, .35, .52, .9)), 'root@': (0, -.35 * bump(t, .3, .52, 1), .1 * bump(t, .2, .4, .6))}, keys=16)
    animate(rig, 'hit', .35, lambda t: {'body': (-16 * bump(t, 0, .3, 1), 0, 10 * bump(t, 0, .3, 1)), 'body@': (0, .08 * bump(t, 0, .3, 1), 0)})
    animate(rig, 'die', .9, lambda t: {'root': (0, 176 * ease(t * 1.5), 0), 'root@': (0, 0, .75 * ease(t * 1.5) + .3 * bump(t, 0, .3, .66)), **{f'leg{n}{i}': (0, s * 38 * ease(t * 1.3), 0) for s, n in SIDES for i in range(3)}})
    animate(rig, 'roar', 1.6, lambda t: {'body': (12 * bump(t, 0, .4, 1), 0, 0), 'armL': (30 * bump(t, 0, .3, 1), 0, 34 * bump(t, 0, .3, 1)), 'armR': (30 * bump(t, 0, .3, 1), 0, -34 * bump(t, 0, .3, 1)), 'clawL': (wave(t, 5) * 18, 0, 0), 'clawR': (wave(t, 5, .5) * 18, 0, 0)}, keys=24)
    return rig, (0, -.1, .5), 4.2


def wisp():
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'body': ((0, 0, .7), (0, 0, 1.3), 'root'), 'tail': ((0, .05, .7), (0, .25, .2), 'body')}
    for s, n in SIDES: B[f'arm{n}'] = (X(s, (.34, -.05, .95)), X(s, (.62, -.25, .8)), 'body')
    rig = skeleton('wisp', B); m = Model('body')
    paint = grad('#3f56c8', '#c8f2ff', .2, 1.45)
    m.clay([Blob((0, 0, 1.08), .38, squash=(1, .95, 1), color='#ffffff', bone='body'), Blob((0, .03, .8), .33, (0, .1, .5), .2, color='#ffffff', bone='body'), Blob((0, .1, .5), .2, (.06, .28, .12), .02, color='#ffffff', bone='tail'), Blob((0, .04, 1.38), .16, (.1, .16, 1.78), .015, color='#ffffff', bone='body'),
            Blob((-.16, .06, 1.34), .1, (-.26, .14, 1.56), .012, color='#ffffff', bone='body'), Blob((.2, .06, 1.3), .1, (.34, .12, 1.48), .012, color='#ffffff', bone='body')], h=.055, k=.1, paint=paint)
    for s, n in SIDES:
        m.clay([Blob((s * .32, -.03, .95), .1, (s * .62, -.24, .84), .085, color='#ffffff', bone=f'arm{n}'), Blob((s * .62, -.24, .84), .085, (s * .7, -.4, .92), .02, color='#ffffff', bone=f'arm{n}')], h=.045, k=.05, paint=paint)
        m.ball((s * .145, -.335, 1.12), .085, '#172042', scale=(.8, .45, 1.3), rot=(0, s * -12, s * 20), bone='body', n=10); m.ball((s * .13, -.375, 1.165), .026, '#ffffff', bone='body', n=6)
    m.ball((0, -.36, .95), .06, '#172042', scale=(1.5, .5, .8), bone='body', n=8)
    for i in range(3): m.ball(((-.45, .5, -.1)[i], (.3, .2, .45)[i], (.55, .45, 1.2)[i]), .06, '#eaffff', bone='tail' if i < 2 else 'body', n=6)
    m.build(rig=rig, ao=.15, floor=False)
    hov = lambda t, k=1: {'root@': (0, 0, .18 + wave(t) * .09 * k)}
    animate(rig, 'idle', 2.0, lambda t: {**hov(t), 'tail': (wave(t, 1, .2) * 14, 0, wave(t) * 16), 'armL': (0, wave(t) * 10, 0), 'armR': (0, -wave(t) * 10, 0)})
    animate(rig, 'walk', 1.0, lambda t: {**hov(t, .6), 'body': (14, 0, wave(t) * 5), 'tail': (24 + wave(t, 2) * 8, 0, wave(t) * 18), 'armL': (0, 20, -20), 'armR': (0, -20, 20)})
    animate(rig, 'attack', .7, lambda t: {'root@': (0, .2 * bump(t, 0, .3, .5) - .5 * bump(t, .35, .55, 1), .18), 'body': (-20 * bump(t, 0, .3, .5) + 26 * bump(t, .35, .55, 1), 0, 0), 'armL': (0, 0, 60 * bump(t, .1, .35, .6) - 60 * bump(t, .4, .58, 1)), 'armR': (0, 0, -60 * bump(t, .1, .35, .6) + 60 * bump(t, .4, .58, 1))}, keys=16)
    animate(rig, 'hit', .35, lambda t: {'root@': (0, .16 * bump(t, 0, .3, 1), .18), 'body': (-24 * bump(t, 0, .3, 1), 0, 20 * bump(t, 0, .3, 1))})
    animate(rig, 'die', .9, lambda t: {'root@': (0, 0, .18 - .75 * ease(t)), 'body': (50 * ease(t), 0, 200 * ease(t)), 'tail': (70 * ease(t), 0, 0)})
    animate(rig, 'roar', 1.6, lambda t: {'root@': (0, 0, .18 + .35 * bump(t, 0, .4, 1)), 'body': (-14 * bump(t, 0, .4, 1), 0, wave(t, 4) * 8), 'armL': (0, -50 * bump(t, 0, .4, 1), 0), 'armR': (0, 50 * bump(t, 0, .4, 1), 0)}, keys=22)
    return rig, (0, 0, .95), 4.6


def golem():
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'hips': ((0, 0, .75), (0, 0, 1.0), 'root'), 'chest': ((0, 0, 1.0), (0, 0, 1.7), 'hips'), 'head': ((0, -.15, 1.72), (0, -.2, 2.1), 'chest')}
    for s, n in SIDES:
        B[f'arm{n}'] = (X(s, (.62, 0, 1.6)), X(s, (.86, -.05, 1.05)), 'chest'); B[f'fore{n}'] = (X(s, (.86, -.05, 1.05)), X(s, (.92, -.18, .45)), f'arm{n}'); B[f'leg{n}'] = (X(s, (.28, 0, .75)), X(s, (.32, 0, .05)), 'hips')
    rig = skeleton('golem', B); m = Model('body'); S, S2, S3, G = '#9a8f88', '#7a706e', '#5f5759', '#ffb347'
    def stone(p, r, c, bone, sc=(1, 1, 1), seed=0, top=None, rot=(0, 0, 0)):
        n0 = set(m.bm.verts); m.rock(p, r, c, scale=sc, seed=seed, rough=.1, top=top, rot=rot, detail=1)
        for v in m.bm.verts:
            if v not in n0: v[m.wgt][m._bone(bone)] = 1.
    stone((0, 0, .85), .38, S2, 'hips', (1.15, .9, .8), 1, S); stone((0, .02, 1.4), .62, S2, 'chest', (1.2, .85, .92), 2, '#b8aca2'); stone((0, .2, 1.75), .34, S, 'chest', (1.5, .9, .7), 3, '#7da04e'); stone((0, -.24, 1.88), .3, S, 'head', (1.1, .95, .9), 4, '#c4b8ac')
    m.box((0, -.5, 1.94), (.5, .12, .12), S3, bevel=.03, bone='head'); m.box((0, -.46, 1.7), (.36, .16, .1), S3, bevel=.03, bone='head')
    for s, n in SIDES:
        m.ball((s * .12, -.5, 1.84), .06, G, scale=(1.2, .6, .8), bone='head', n=8, top='#fff0a0')
        stone((s * .72, 0, 1.56), .3, S, f'arm{n}', (1, 1, .95), 5 + s, '#b8aca2'); stone((s * .84, -.03, 1.2), .2, S3, f'arm{n}', (1, 1, 1.2), 7 + s); stone((s * .92, -.12, .72), .3, S, f'fore{n}', (.95, 1, 1.25), 9 + s, '#b8aca2'); stone((s * .92, -.2, .36), .26, S2, f'fore{n}', (1.1, 1.1, .8), 11 + s)
        stone((s * .3, 0, .5), .22, S3, f'leg{n}', (1, 1, 1.3), 13 + s); stone((s * .32, -.05, .16), .26, S2, f'leg{n}', (1.05, 1.3, .65), 15 + s, S)
        for z in (1.62, 1.44): m.box((s * .62, -.32, z), (.05, .12, .1), G, bevel=.015, bone='chest')
    m.cone((0, -.52, 1.36), .16, .16, .08, S3, rot=(90, 0, 0), n=6, bone='chest', smooth=False); m.cone((0, -.56, 1.36), .1, .02, .08, G, rot=(90, 0, 0), n=6, bone='chest', smooth=False, top='#fff0a0')
    m.build(rig=rig, ao=.5, ao_len=.6)
    animate(rig, 'idle', 2.6, lambda t: {'chest': (wave(t) * 2, 0, 0), 'armL': (wave(t) * 3, -4, 0), 'armR': (wave(t) * 3, 4, 0), 'head': (0, 0, wave(t, 1, .2) * 10)})
    def walk(t):
        """Stone is heavy: it tips over the standing leg, then drops onto the other."""
        c, mid, thud = cos(t * 2 * pi), cos((t - .3) * 2 * pi), max(0, cos((t * 2 - .1) * 2 * pi)) ** 2
        return {**post('legL', t, .6, 24, .16), **post('legR', t + .5, .6, 24, .16), 'hips@': (mid * .07, 0, .02 - thud * .07), 'hips': (2, -mid * 4, -c * 8), 'chest': (4 + thud * 4, mid * 5, c * 16), 'head': (-4 + thud * 5, 0, -c * 10),
                'armL': (c * 24 - 4, 0, 0), 'armR': (-c * 24 - 4, 0, 0), 'foreL': (-14 + c * 8, 0, 0), 'foreR': (-14 - c * 8, 0, 0)}
    animate(rig, 'walk', 1.1, walk)
    animate(rig, 'attack', .95, lambda t: {'armL': (-150 * bump(t, 0, .38, .62), 0, 0), 'armR': (-150 * bump(t, 0, .38, .62), 0, 0), 'foreL': (-20 * bump(t, .4, .58, 1), 0, 0), 'foreR': (-20 * bump(t, .4, .58, 1), 0, 0), 'chest': (-14 * bump(t, 0, .35, .5) + 34 * bump(t, .42, .58, 1), 0, 0), 'root@': (0, -.25 * bump(t, .4, .58, 1), 0)}, keys=20)
    animate(rig, 'hit', .4, lambda t: {'chest': (-10 * bump(t, 0, .3, 1), 0, 14 * bump(t, 0, .3, 1)), 'head': (0, 0, 18 * bump(t, 0, .3, 1))})
    animate(rig, 'die', 1.1, lambda t: {'root': (-86 * ease(t * 1.5 - .2), 0, 0), 'root@': (0, .3 * ease(t * 1.5 - .2), .35 * ease(t * 1.5 - .2)), 'armL': (0, 40 * ease(t), 0), 'armR': (0, -40 * ease(t), 0), 'head': (-20 * ease(t), 0, 20 * ease(t))}, keys=16)
    animate(rig, 'roar', 1.8, lambda t: {'chest': (-16 * bump(t, 0, .3, 1), 0, wave(t, 4) * 4), 'head': (-20 * bump(t, 0, .3, 1), 0, 0), 'armL': (-30 * bump(t, 0, .3, 1), -50 * bump(t, 0, .3, 1), 0), 'armR': (-30 * bump(t, 0, .3, 1), 50 * bump(t, 0, .3, 1), 0)}, keys=26)
    return rig, (0, 0, 1.1), 6.6


def shroom():
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'body': ((0, 0, .1), (0, 0, .6), 'root'), 'cap': ((0, 0, .62), (0, 0, 1.1), 'body')}
    for s, n in SIDES: B[f'foot{n}'] = (X(s, (.15, 0, .16)), X(s, (.17, -.08, .02)), 'root'); B[f'arm{n}'] = (X(s, (.27, -.02, .5)), X(s, (.45, -.1, .36)), 'body')
    rig = skeleton('shroom', B); m = Model('body')
    m.clay([Blob((0, 0, .3), .28, (0, 0, .62), .22, color='#fff0d4', bone='body')], h=.05, k=.05, paint=grad('#e3c49a', '#fff6e4', .1, .7))
    m.clay([Blob((0, 0, .8), .56, squash=(1, 1, .68), color='#e2495a', bone='cap'), Blob((0, 0, .5), .5, squash=(1.5, 1.5, .5), cut=True)], h=.06, k=.05, paint=lambda p, c: dab(grad('#b32a4a', '#ff7a6a', .6, 1.15)(p, c), '#ffe9cf', .72 - p[:, 2] + (np.hypot(p[:, 0], p[:, 1]) < .47) * .2 - .16, .03))
    for i, (a, e) in enumerate(((0.2, 50), (1.5, 35), (2.6, 55), (3.9, 32), (5.0, 48), (0, 88))): d = Vector((sin(a) * cos(math.radians(e)), -cos(a) * cos(math.radians(e)), sin(math.radians(e)) * .68)); m.ball(Vector((0, 0, .8)) + d * .55, .1 - .012 * (i % 3), '#fff4dc', scale=(1, 1, .6), bone='cap', n=8)
    for s, n in SIDES:
        m.ball((s * .17, -.05, .07), .12, '#c99a6a', scale=(.95, 1.35, .65), bone=f'foot{n}', n=8); m.clay([Blob((s * .25, -.02, .5), .06, (s * .45, -.12, .36), .07, color='#fff0d4', bone=f'arm{n}')], h=.035, k=.02)
        m.ball((s * .105, -.245, .47), .048, '#2c1a2a', scale=(.8, .5, 1.3), bone='body', n=10); m.ball((s * .095, -.27, .495), .016, '#ffffff', bone='body', n=6); m.box((s * .11, -.265, .565), (.1, .02, .022), '#8a5a3c', rot=(0, s * -18, 0), bevel=.005, bone='body')
    m.ball((0, -.265, .375), .04, '#7a2a3a', scale=(1.4, .4, .7), bone='body', n=8)
    m.build(rig=rig, ao=.4, ao_len=.4)
    animate(rig, 'idle', 1.8, lambda t: {'body': (0, wave(t) * 3, 0), 'cap': (wave(t, 1, .25) * 3, -wave(t) * 5, 0), 'body@': (0, 0, wave(t, 2) * .012), 'armL': (0, wave(t) * 8, 0), 'armR': (0, -wave(t) * 8, 0)})
    animate(rig, 'walk', .6, lambda t: {'footL@': (0, -wave(t) * .12, max(0, wave(t, 1, .25)) * .1), 'footR@': (0, wave(t) * .12, max(0, -wave(t, 1, .25)) * .1), 'body': (6, wave(t) * 8, 0), 'cap': (0, -wave(t) * 10, 0), 'body@': (0, 0, abs(wave(t)) * .05), 'armL': (wave(t) * 30, 0, 0), 'armR': (-wave(t) * 30, 0, 0)}, keys=16)
    animate(rig, 'attack', .7, lambda t: {'body': (-20 * bump(t, 0, .3, .5) + 46 * bump(t, .35, .55, 1), 0, 0), 'cap': (-16 * bump(t, 0, .3, .5) + 20 * bump(t, .35, .55, 1), 0, 0), 'root@': (0, -.4 * bump(t, .3, .55, 1), .16 * bump(t, .25, .42, .58))}, keys=16)
    animate(rig, 'hit', .35, lambda t: {'body': (-20 * bump(t, 0, .3, 1), 0, 0), 'cap': (-14 * bump(t, 0, .3, 1), 0, 16 * bump(t, 0, .3, 1))})
    animate(rig, 'die', .9, lambda t: {'root': (-88 * ease(t * 1.6), 0, 0), 'root@': (0, 0, .24 * ease(t * 1.6)), 'cap': (-14 * ease(t), 0, 0), 'armL': (0, -50 * ease(t), 0), 'armR': (0, 50 * ease(t), 0)})
    animate(rig, 'roar', 1.5, lambda t: {'cap': (0, 0, wave(t, 3) * 20), 'body@': (0, 0, .1 * abs(wave(t, 3))), 'armL': (0, -60 * bump(t, 0, .3, 1), 0), 'armR': (0, 60 * bump(t, 0, .3, 1), 0)}, keys=20)
    return rig, (0, 0, .55), 4.0


def serpent():
    N = 7; pts = [(0, .1, 1.35), (0, .22, .95), (.0, .1, .5), (.22, .18, .16), (.62, .5, .13), (.35, 1.0, .12), (-.3, 1.1, .11), (-.62, .75, .08), (-.55, .4, .05)]
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 's1': ((.22, .18, .16), (0, .1, .5), 'root'), 's2': ((0, .1, .5), (0, .22, .95), 's1'), 's3': ((0, .22, .95), (0, .1, 1.35), 's2'), 'head': ((0, .1, 1.35), (0, -.35, 1.45), 's3'), 'jaw': ((0, .0, 1.3), (0, -.32, 1.28), 'head'), 't1': ((.62, .5, .13), (.35, 1.0, .12), 'root'), 't2': ((-.3, 1.1, .11), (-.55, .4, .05), 't1')}
    rig = skeleton('serpent', B); m = Model('body'); R = [.17, .2, .23, .25, .25, .22, .17, .11, .03]; bn = ['s3', 's2', 's1', 'root', 't1', 't1', 't2', 't2']
    def paint(p, c):
        c = grad('#1f8a5c', '#7fd86a', 0, 1.5)(p, c); s = np.sin(p[:, 0] * 9 + p[:, 1] * 11 + p[:, 2] * 13); c = dab(c, '#f2d24a', (s - .72) * .08, .02)
        return dab(c, '#f7efc0', np.where((p[:, 1] < .1) & (np.abs(p[:, 0]) < .13) & (p[:, 2] > .35), .05, -1), .04)
    m.clay([Blob(pts[i], R[i], pts[i + 1], R[i + 1], color='#4fb866', bone=bn[i]) for i in range(8)] + [Blob((0, .08, 1.42), .21, (0, -.28, 1.42), .13, squash=(1.1, 1, .8), color='#4fb866', bone='head')], h=.052, k=.06, paint=paint, spread=.08)
    m.clay([Blob((0, .28, 1.12), .3, squash=(1.35, .3, 1.1), color='#4fb866', bone='s3')], h=.05, k=.03, paint=lambda p, c: dab(grad('#1f8a5c', '#5fc86a', .8, 1.5)(p, c), '#f2d24a', .2 - np.hypot(p[:, 0], (p[:, 2] - 1.12) * 1.2) * 1.0 if False else np.abs(p[:, 0]) - .27, .04))
    m.clay([Blob((0, .02, 1.3), .1, (0, -.3, 1.3), .07, squash=(1.2, 1, .6), color='#f7efc0', bone='jaw')], h=.04, k=.02)
    for s in (1, -1):
        eye(m, (s * .15, -.12, 1.53), .065, 'head', '#ff6a3c', side=s, turn=42, slit=1.6); m.cone((s * .07, -.33, 1.36), .022, .002, .13, '#ffffff', rot=(180, 0, 0), n=5, bone='head'); m.cone((s * .12, .12, 1.56), .05, .004, .2, '#f2d24a', rot=(-40, s * 22, 0), n=5, bone='head', smooth=False)
        m.box((s * .02, -.52, 1.3), (.014, .2, .01), '#ff4d6a', rot=(0, 0, s * 8), bevel=0, bone='jaw')
    m.build(rig=rig, ao=.4, ao_len=.4)
    animate(rig, 'idle', 2.2, lambda t: {'s1': (0, wave(t) * 4, 0), 's2': (0, -wave(t, 1, .1) * 7, 0), 's3': (0, wave(t, 1, .2) * 7, 0), 'head': (0, 0, wave(t, 1, .3) * 10), 'jaw': (max(0, wave(t, 2)) * 8, 0, 0), 't2': (0, 0, wave(t) * 8)})
    animate(rig, 'walk', .8, lambda t: {'s1': (6, wave(t) * 12, 0), 's2': (4, -wave(t, 1, .15) * 16, 0), 's3': (-10, wave(t, 1, .3) * 12, 0), 'root': (0, 0, wave(t) * 9), 't1': (0, 0, wave(t, 1, .4) * 14), 't2': (0, 0, wave(t, 1, .6) * 26)}, keys=16)
    animate(rig, 'attack', .75, lambda t: {'s1': (-18 * bump(t, 0, .35, .5) + 26 * bump(t, .4, .55, 1), 0, 0), 's2': (-14 * bump(t, 0, .35, .5) + 26 * bump(t, .4, .55, 1), 0, 0), 's3': (-10 * bump(t, 0, .35, .5) + 14 * bump(t, .4, .55, 1), 0, 0), 'head': (-24 * bump(t, .4, .55, 1), 0, 0), 'jaw': (48 * bump(t, .15, .48, .7), 0, 0), 'root@': (0, -.35 * bump(t, .38, .55, 1), 0)}, keys=18)
    animate(rig, 'hit', .35, lambda t: {'s2': (-14 * bump(t, 0, .3, 1), 0, 0), 's3': (-14 * bump(t, 0, .3, 1), 12 * bump(t, 0, .3, 1), 0), 'jaw': (20 * bump(t, 0, .3, 1), 0, 0)})
    animate(rig, 'die', 1.0, lambda t: {'s1': (40 * ease(t * 1.4), 42 * ease(t * 1.4), 0), 's2': (36 * ease(t * 1.4), 14 * ease(t), 0), 's3': (10 * ease(t), 0, 0), 'head': (-10 * ease(t), 0, 30 * ease(t)), 'jaw': (24 * ease(t), 0, 0)}, keys=16)
    animate(rig, 'roar', 1.8, lambda t: {'s1': (-10 * bump(t, 0, .3, 1), 0, 0), 's3': (-14 * bump(t, 0, .3, 1), wave(t, 4) * 6, 0), 'head': (-10 * bump(t, 0, .3, 1), 0, 0), 'jaw': (52 * bump(t, .1, .35, 1), 0, 0)}, keys=26)
    return rig, (0, .3, .75), 5.0


def drone():
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'body': ((0, 0, .95), (0, 0, 1.4), 'root'), 'eye': ((0, -.3, 1.1), (0, -.6, 1.1), 'body'), 'rotor': ((0, 0, 1.52), (0, 0, 1.75), 'body')}
    for s, n in SIDES: B[f'arm{n}'] = (X(s, (.42, 0, 1.0)), X(s, (.6, -.2, .62)), 'body')
    rig = skeleton('drone', B); m = Model('body'); W, D, Y = '#eef2f6', '#4a5470', '#ffb93c'
    m.rock((0, 0, 1.1), .46, '#c4cede', scale=(1, .95, .9), rough=0, detail=2, top=W); [v[m.wgt].__setitem__(m._bone('body'), 1.) for v in m.bm.verts]
    m.cone((0, 0, 1.06), .485, .485, .09, D, n=12, bone='body', smooth=False); m.cone((0, -.34, 1.12), .27, .24, .14, D, rot=(90, 0, 0), n=12, bone='eye', smooth=False); m.ball((0, -.46, 1.12), .19, '#3ce0ff', scale=(1, .5, 1), bone='eye', n=12, top='#c8fbff'); m.ball((0, -.54, 1.12), .08, '#12304a', scale=(1, .5, 1), bone='eye', n=8); m.ball((-.05, -.57, 1.18), .03, '#ffffff', bone='eye', n=6)
    m.cone((0, 0, 1.5), .1, .07, .16, D, n=8, bone='body'); [m.box((cos(a) * .36, sin(a) * .36, 1.68), (.62, .11, .025), Y, rot=(8, 0, math.degrees(a)), bevel=.008, bone='rotor', top='#ffe08a') for a in (0, pi * 2 / 3, pi * 4 / 3)]; m.ball((0, 0, 1.69), .07, D, bone='rotor', n=8)
    for s, n in SIDES:
        m.cone((s * .42, 0, 1.02), .1, .1, .1, Y, rot=(0, s * 90, 0), n=8, bone=f'arm{n}'); m.clay([Blob((s * .5, 0, 1.0), .05, (s * .64, -.1, .8), .05, color=D, bone=f'arm{n}'), Blob((s * .64, -.1, .8), .05, (s * .56, -.28, .62), .06, color=D, bone=f'arm{n}')], h=.035, k=.02)
        for d in (-.05, .05): m.cone((s * .56 + d, -.3, .62), .03, .004, .2, W, rot=(125, d * 200, 0), n=5, bone=f'arm{n}', smooth=False)
        m.box((s * .3, .32, 1.25), (.08, .16, .2), Y, rot=(20, 0, s * -30), bevel=.02, bone='body')
    m.cone((0, 0, .58), .1, .2, .14, D, n=8, bone='body', smooth=False); m.cone((0, 0, .36), .01, .12, .24, '#7ae8ff', n=8, bone='body', top='#ffffff')
    m.build(rig=rig, ao=.3, floor=False)
    hov = lambda t, k=1: {'root@': (0, 0, .1 + wave(t) * .07 * k), 'rotor': (0, 0, t * 720)}
    animate(rig, 'idle', 1.6, lambda t: {**hov(t), 'eye': (0, 0, wave(t, 1, .2) * 14), 'armL': (wave(t) * 6, 0, 0), 'armR': (wave(t, 1, .5) * 6, 0, 0)}, keys=24)
    animate(rig, 'walk', .8, lambda t: {**hov(t, .5), 'body': (16, wave(t) * 4, 0), 'armL': (30, 0, 0), 'armR': (30, 0, 0)}, keys=24)
    animate(rig, 'attack', .7, lambda t: {'root@': (0, .15 * bump(t, 0, .3, .5) - .45 * bump(t, .35, .55, 1), .1), 'rotor': (0, 0, t * 360), 'body': (-16 * bump(t, 0, .3, .5) + 30 * bump(t, .35, .55, 1), 0, 0), 'armL': (-90 * bump(t, .15, .45, .8), 0, 0), 'armR': (-90 * bump(t, .15, .45, .8), 0, 0)}, keys=18)
    animate(rig, 'hit', .35, lambda t: {'root@': (0, .12 * bump(t, 0, .3, 1), .1), 'body': (-20 * bump(t, 0, .3, 1), 18 * bump(t, 0, .3, 1), 0)})
    animate(rig, 'die', .9, lambda t: {'root@': (0, 0, .1 - .62 * ease(t * 1.7) + .12 * bump(t, .55, .7, .9)), 'body': (30 * ease(t * 1.6), 40 * ease(t * 1.6), 60 * ease(t)), 'armL': (0, -40 * ease(t), 0), 'armR': (0, 40 * ease(t), 0)}, keys=16)
    animate(rig, 'roar', 1.6, lambda t: {'root@': (0, 0, .1 + .3 * bump(t, 0, .4, 1)), 'rotor': (0, 0, t * 720), 'body': (0, 0, wave(t, 5) * 10), 'armL': (0, -60 * bump(t, 0, .3, 1), 0), 'armR': (0, 60 * bump(t, 0, .3, 1), 0)}, keys=30)
    return rig, (0, 0, 1.0), 4.6


def mammoth():
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'body': ((0, .35, 1.2), (0, -.35, 1.25), 'root'), 'head': ((0, -.55, 1.45), (0, -1.05, 1.4), 'body'), 't1': ((0, -1.05, 1.25), (0, -1.25, .85), 'head'), 't2': ((0, -1.25, .85), (0, -1.3, .4), 't1'), 'tail': ((0, .85, 1.2), (0, 1.05, .8), 'body')}
    for s, n in SIDES: B[f'fl{n}'] = (X(s, (.34, -.38, .85)), X(s, (.36, -.4, .05)), 'body'); B[f'hl{n}'] = (X(s, (.34, .5, .85)), X(s, (.36, .5, .05)), 'body'); B[f'ear{n}'] = (X(s, (.38, -.62, 1.6)), X(s, (.72, -.5, 1.4)), 'head')
    rig = skeleton('mammoth', B); m = Model('body'); C = '#7f8fb8'; P = grad('#5f6c96', '#b4c2e6', .1, 1.9)
    m.clay([Blob((0, .38, 1.15), .52, (0, -.3, 1.25), .5, squash=(.95, 1, 1), color=C, bone='body'), Blob((0, -.7, 1.5), .4, (0, -.95, 1.35), .28, squash=(1.05, 1, 1.05), color=C, bone='head'), Blob((0, -.62, 1.86), .22, color=C, bone='head'), Blob((0, .85, 1.22), .1, (0, 1.05, .8), .035, color=C, bone='tail'),
            Blob((0, -1.05, 1.22), .19, (0, -1.24, .85), .13, color=C, bone='t1'), Blob((0, -1.24, .85), .13, (0, -1.27, .5), .1, color=C, bone='t2'), Blob((0, -1.27, .5), .1, (0, -1.44, .34), .075, color=C, bone='t2')], h=.075, k=.12, paint=P, spread=.1)
    for s, n in SIDES:
        for b, y in ((f'fl{n}', -.38), (f'hl{n}', .5)):
            m.clay([Blob((s * .33, y, .9), .23, (s * .36, y, .14), .19, color=C, bone=b)], h=.07, k=.04, paint=P)
            for d in (-.1, 0, .1): m.ball((s * .36 + d, y - .19, .07), .055, '#fff2d4', bone=b, n=6)
        m.clay([Blob((s * .58, -.55, 1.5), .3, squash=(1, .22, 1.15), color=C, bone=f'ear{n}')], h=.05, k=.02, paint=lambda p, c, s=s: dab(P(p, c), '#f0a8b8', .2 - np.hypot((p[:, 0] - s * .6), (p[:, 2] - 1.48) * .9) + np.where(p[:, 1] < -.55, 0, -1), .05))
        T = [(s * .2, -1.05, 1.16), (s * .28, -1.4, .98), (s * .27, -1.72, 1.06), (s * .2, -1.92, 1.34)]; m.clay([Blob(T[i], .085 - i * .02, T[i + 1], .065 - i * .02, color='#fff4d8', bone='head') for i in range(3)], h=.045, k=.03)
        eye(m, (s * .27, -1.03, 1.56), .065, 'head', '#2f2a4a', side=s, turn=32); m.box((s * .27, -1.05, 1.65), (.17, .08, .04), '#4f5a84', rot=(0, s * 16, s * 24), bevel=.012, bone='head')
    for i in range(7): m.cone(((-.16, .14, -.05, .1, -.12, .02, .06)[i], -.62 + (i % 3) * .08, 1.98), .07, .004, .2, '#4f5a84', rot=(18 - i * 6, (-30, 26, -8, 14, -20, 4, 10)[i], 0), n=5, bone='head', smooth=False)
    m.box((0, .1, 1.72), (.75, .8, .07), '#d2563f', bevel=.02, bone='body', top='#ff8a5c'); [m.box((s * .4, .1, 1.5), (.06, .8, .42), '#d2563f', rot=(0, s * 14, 0), bevel=.02, bone='body', top='#ff8a5c') for s in (1, -1)]
    m.build(rig=rig, ao=.45, ao_len=.6)
    animate(rig, 'idle', 2.6, lambda t: {'t1': (wave(t) * 6, 0, wave(t, 1, .2) * 8), 't2': (wave(t, 1, .2) * 10, 0, wave(t, 1, .35) * 14), 'earL': (0, 0, wave(t, 2) * 9), 'earR': (0, 0, -wave(t, 2) * 9), 'head': (wave(t) * 3, 0, 0), 'tail': (0, 0, wave(t, 2) * 18), 'body@': (0, 0, wave(t) * .012)})
    def walk(t):
        """Four beats: hind, fore, other hind, other fore."""
        a, c = sin(t * 2 * pi), cos(t * 2 * pi); thud = abs(sin(t * 4 * pi + .5))
        return {**post('hlL', t, .66, 22, .14), **post('flL', t + .75, .66, 24, .14), **post('hlR', t + .5, .66, 22, .14), **post('flR', t + .25, .66, 24, .14), 'body': (sin(t * 4 * pi) * 1.2, c * 3.5, a * 3), 'body@': (c * .04, 0, thud * .045 - .03), 'head': (thud * 6 - 3, -c * 2, a * 5),
                't1': (thud * 5, 0, c * 9), 't2': (thud * 6, 0, cos(t * 2 * pi - .8) * 14), 'earL': (0, 0, thud * 16), 'earR': (0, 0, -thud * 16), 'tail': (0, 0, c * 16)}
    animate(rig, 'walk', 1.0, walk)
    animate(rig, 'attack', .95, lambda t: {'body': (-22 * bump(t, 0, .35, .55), 0, 0), 'flL': (-34 * bump(t, .05, .35, .55), 0, 0), 'flR': (-34 * bump(t, .05, .35, .55), 0, 0), 'head': (-16 * bump(t, 0, .35, .5) + 26 * bump(t, .42, .58, 1), 0, 0), 't1': (-60 * bump(t, 0, .35, .6), 0, 0), 'root@': (0, -.4 * bump(t, .4, .58, 1), .12 * bump(t, .1, .35, .55))}, keys=20)
    animate(rig, 'hit', .4, lambda t: {'body': (0, 0, 7 * bump(t, 0, .3, 1)), 'head': (-14 * bump(t, 0, .3, 1), 0, 14 * bump(t, 0, .3, 1)), 't1': (-30 * bump(t, 0, .3, 1), 0, 0)})
    animate(rig, 'die', 1.1, lambda t: {'root': (0, 86 * ease(t * 1.5 - .3), 0), 'root@': (0, 0, .5 * ease(t * 1.5 - .3)), 'head': (16 * ease(t), 0, 0), 't1': (0, 0, 20 * ease(t)), 'flL': (-16 * ease(t), 0, 0), 'hlL': (12 * ease(t), 0, 0)}, keys=16)
    animate(rig, 'roar', 1.8, lambda t: {'body': (-10 * bump(t, 0, .3, 1), 0, 0), 'head': (-18 * bump(t, 0, .3, 1), 0, wave(t, 4) * 4), 't1': (-80 * bump(t, 0, .3, 1), 0, 0), 't2': (-50 * bump(t, 0, .3, 1), 0, 0), 'earL': (0, 0, -30 * bump(t, 0, .3, 1)), 'earR': (0, 0, 30 * bump(t, 0, .3, 1))}, keys=26)
    return rig, (0, -.2, 1.0), 7.4


def dragon():
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'body': ((0, .3, 1.35), (0, -.4, 1.6), 'root'), 'n1': ((0, -.55, 1.8), (0, -.85, 2.3), 'body'), 'n2': ((0, -.85, 2.3), (0, -1.05, 2.75), 'n1'), 'head': ((0, -1.05, 2.75), (0, -1.6, 2.75), 'n2'), 'jaw': ((0, -1.1, 2.62), (0, -1.55, 2.56), 'head'), 't1': ((0, .6, 1.25), (0, 1.3, .9), 'body'), 't2': ((0, 1.3, .9), (0, 2.0, .7), 't1'), 't3': ((0, 2.0, .7), (0, 2.7, .85), 't2')}
    for s, n in SIDES:
        B[f'leg{n}'] = (X(s, (.38, .2, 1.2)), X(s, (.46, .1, .08)), 'body'); B[f'arm{n}'] = (X(s, (.36, -.5, 1.45)), X(s, (.42, -.75, .9)), 'body'); B[f'wa{n}'] = (X(s, (.3, .0, 2.0)), X(s, (1.35, .25, 2.75)), 'body'); B[f'wb{n}'] = (X(s, (1.35, .25, 2.75)), X(s, (2.6, .5, 2.35)), f'wa{n}')
    rig = skeleton('dragon', B); m = Model('body'); C, BL, MK = '#5fa8d8', '#e8f6ff', '#2f5f9a'
    def paint(p, c):
        c = grad('#3f78b8', '#9fdcf4', .3, 2.8)(p, c); return dab(c, BL, np.where((np.abs(p[:, 0]) < .3), np.where(p[:, 1] < -.2, (-.35 - p[:, 1]) - np.maximum(0, p[:, 2] - 1.75) * .62 + .02, 1.15 - p[:, 2] - .12), -1) * .5, .06)
    m.clay([Blob((0, .35, 1.32), .5, (0, -.35, 1.55), .48, squash=(.95, 1, 1), color=C, bone='body'), Blob((0, -.5, 1.72), .34, (0, -.85, 2.3), .22, color=C, bone='n1'), Blob((0, -.85, 2.3), .22, (0, -1.05, 2.75), .19, color=C, bone='n2'), Blob((0, -1.08, 2.8), .25, (0, -1.55, 2.72), .15, squash=(1.05, 1, .82), color=C, bone='head'),
            Blob((0, .6, 1.25), .36, (0, 1.3, .9), .23, color=C, bone='t1'), Blob((0, 1.3, .9), .23, (0, 2.0, .7), .13, color=C, bone='t2'), Blob((0, 2.0, .7), .13, (0, 2.7, .85), .03, color=C, bone='t3')], h=.08, k=.14, paint=paint, spread=.1)
    m.clay([Blob((0, -1.1, 2.6), .14, (0, -1.5, 2.56), .1, squash=(1.1, 1, .6), color=BL, bone='jaw')], h=.05, k=.02)
    for s, n in SIDES:
        m.clay([Blob((s * .36, .22, 1.2), .3, (s * .46, .0, .7), .19, color=C, bone=f'leg{n}'), Blob((s * .46, .0, .7), .17, (s * .46, .16, .2), .12, color=C, bone=f'leg{n}'), Blob((s * .46, .1, .1), .14, (s * .46, -.2, .07), .1, squash=(1.2, 1, .7), color=MK, bone=f'leg{n}')], h=.07, k=.06)
        m.clay([Blob((s * .34, -.5, 1.42), .15, (s * .46, -.62, 1.08), .1, color=C, bone=f'arm{n}'), Blob((s * .46, -.62, 1.08), .1, (s * .4, -.88, .98), .07, color=C, bone=f'arm{n}')], h=.055, k=.04)
        for d in (-.09, 0, .09): m.cone((s * .46 + d, -.28, .06), .045, .003, .17, '#fff6e0', rot=(98, 0, 0), n=5, bone=f'leg{n}'); m.cone((s * .4 + d * .6, -.93, .97), .025, .003, .13, '#fff6e0', rot=(120, 0, 0), n=5, bone=f'arm{n}')
        A, W1, W2 = (s * .28, .0, 1.98), (s * 1.35, .25, 2.78), (s * 2.65, .55, 2.3)
        m.clay([Blob(A, .1, W1, .075, color=MK, bone=f'wa{n}'), Blob(W1, .075, W2, .025, color=MK, bone=f'wb{n}')], h=.05, k=.03)
        tips = [(s * 2.65, .55, 2.3), (s * 2.15, .8, 1.55), (s * 1.45, .9, 1.35), (s * .75, .75, 1.4), (s * .3, .35, 1.6)]
        for a, b, bn in ((0, 1, 'wb'), (1, 2, 'wb'), (2, 3, 'wa'), (3, 4, 'wa')):
            p, q = Vector(tips[a]), Vector(tips[b]); mid = (p + q) / 2 + (Vector(W1) - (p + q) / 2) * .2; hub = Vector(W1)
            for tri in ((hub, p, mid), (hub, mid, q)) + (((hub, q, Vector(A)),) if b == 4 else ()):
                for fl in (1, -1):
                    f = m.bm.faces.new([m.bm.verts.new(v + Vector((0, fl * .012, 0))) for v in (tri if fl > 0 else tri[::-1])])
                    for v in f.verts:
                        near = min(1, (v.co - hub).length / 1.4); v[m.col] = (*(rgb('#8ad0f0') * (1 - near) + rgb('#e4f6ff') * near), 1); k = 1. if bn == 'wa' or (v.co - hub).length < .1 else 0
                        v[m.wgt][m._bone(f'wa{n}')] = k; v[m.wgt][m._bone(f'wb{n}')] = 1 - k
        for t in tips[1:4]: m.clay([Blob(W1, .04, t, .015, color=MK, bone=('wb' if abs(t[0]) > 1.4 else 'wa') + n)], h=.04, k=.02)
        eye(m, (s * .19, -1.2, 2.9), .08, 'head', '#ffb02e', side=s, turn=48, slit=1.7); m.box((s * .19, -1.2, 3.0), (.16, .24, .05), MK, rot=(14, s * 12, s * 10), bevel=.015, bone='head')
        m.clay([Blob((s * .13, -.95, 2.98), .075, (s * .3, -.62, 3.28), .045, color='#fff2d0', bone='head'), Blob((s * .3, -.62, 3.28), .045, (s * .28, -.45, 3.55), .01, color='#fff2d0', bone='head')], h=.04, k=.03); m.ball((s * .06, -1.68, 2.79), .025, '#173050', bone='head', n=6)
        for i in range(4): m.cone((s * (.12 - i * .015), -1.3 - i * .1, 2.64), .025, .002, .1, '#ffffff', rot=(180, 0, 0), n=5, bone='head')
    S = [(-1.0, 3.0, 'head', .1), (-.78, 2.62, 'n2', .13), (-.55, 2.25, 'n1', .16), (-.25, 2.08, 'body', .18), (.1, 1.98, 'body', .19), (.45, 1.82, 'body', .18), (.8, 1.55, 't1', .16), (1.15, 1.25, 't1', .14), (1.55, 1.02, 't2', .12), (1.95, .85, 't2', .1), (2.3, .82, 't3', .08)]
    for y, z, b, r in S: m.cone((0, y, z - .04), r * .8, .004, r * 2.0, MK, rot=(-30, 0, 0), n=5, bone=b, smooth=False, scale=(.4, 1, 1))
    m.build(rig=rig, ao=.4, ao_len=.8)
    flap = lambda t, k, n=1: {'waL': (0, -wave(t, n) * 16 * k, 0), 'waR': (0, wave(t, n) * 16 * k, 0), 'wbL': (0, -wave(t, n, -.12) * 18 * k, 0), 'wbR': (0, wave(t, n, -.12) * 18 * k, 0)}
    tail = lambda t, k=1: {'t1': (0, 0, wave(t) * 8 * k), 't2': (0, 0, wave(t, 1, -.12) * 12 * k), 't3': (0, 0, wave(t, 1, -.24) * 16 * k)}
    animate(rig, 'idle', 2.8, lambda t: {**flap(t, .6), **tail(t), 'n1': (wave(t) * 4, 0, 0), 'n2': (-wave(t) * 4, 0, wave(t, 1, .2) * 6), 'head': (0, 0, wave(t, 1, .3) * 8), 'jaw': (max(0, wave(t)) * 6, 0, 0)}, keys=16)
    animate(rig, 'walk', 1.1, lambda t: {**flap(t, .5), **tail(t, 1.2), **post('legL', t, .6, 26, .2), **post('legR', t + .5, .6, 26, .2), 'body': (2, -cos((t - .3) * 2 * pi) * 4, -cos(t * 2 * pi) * 5), 'body@': (cos((t - .3) * 2 * pi) * .07, 0, .03 - .08 * max(0, cos((t * 2 - .1) * 2 * pi)) ** 2), 'n1': (wave(t, 2) * 3, 0, -wave(t) * 5), 'armL': (wave(t) * 10, 0, 0), 'armR': (-wave(t) * 10, 0, 0)}, keys=16)
    animate(rig, 'attack', 1.0, lambda t: {'body': (-12 * bump(t, 0, .35, .5) + 14 * bump(t, .4, .58, 1), 0, 0), 'n1': (-26 * bump(t, 0, .35, .5) + 34 * bump(t, .4, .58, 1), 0, 0), 'n2': (-14 * bump(t, 0, .35, .5) + 24 * bump(t, .4, .58, 1), 0, 0), 'head': (-22 * bump(t, .4, .58, 1), 0, 0), 'jaw': (44 * bump(t, .1, .48, .7), 0, 0), 'root@': (0, -.5 * bump(t, .4, .58, 1), 0), 'waL': (0, -40 * bump(t, 0, .35, .7), 0), 'waR': (0, 40 * bump(t, 0, .35, .7), 0)}, keys=20)
    animate(rig, 'hit', .4, lambda t: {'n1': (-14 * bump(t, 0, .3, 1), 0, 10 * bump(t, 0, .3, 1)), 'head': (-12 * bump(t, 0, .3, 1), 0, 14 * bump(t, 0, .3, 1)), 'jaw': (24 * bump(t, 0, .3, 1), 0, 0)})
    animate(rig, 'die', 1.3, lambda t: {'root': (0, 78 * ease(t * 1.5 - .3), 0), 'root@': (0, 0, .4 * ease(t * 1.5 - .3)), 'n1': (30 * ease(t * 1.4), 0, 0), 'n2': (24 * ease(t * 1.4), 0, 0), 'jaw': (26 * ease(t), 0, 0), 'waL': (0, 50 * ease(t), 0), 'waR': (0, -30 * ease(t), 0)}, keys=18)
    animate(rig, 'roar', 2.0, lambda t: {'body': (-12 * bump(t, 0, .3, 1), 0, 0), 'n1': (-18 * bump(t, 0, .3, 1), 0, 0), 'n2': (-10 * bump(t, 0, .3, 1), 0, wave(t, 5) * 5), 'jaw': (50 * bump(t, .1, .3, 1), 0, 0), 'waL': (0, -46 * bump(t, 0, .3, 1), 0), 'waR': (0, 46 * bump(t, 0, .3, 1), 0), 'wbL': (0, -30 * bump(t, 0, .3, 1), 0), 'wbR': (0, 30 * bump(t, 0, .3, 1), 0), **tail(t, 2)}, keys=30)
    return rig, (0, .2, 1.6), 11.5


def run(all, facets):
    """Build the creature named after `--`, save it, and take three pictures of it if a folder follows."""
    which, folder = (sys.argv[sys.argv.index('--') + 1:] + [None, None])[:2]
    Model.facet = facets.get(which, .16); reset(); rig, target, dist = all[which](); export(which); save_blend(which)
    if folder:
        studio(520, 420, target, dist, yaw=-38, pitch=14)
        for i, (n, t) in enumerate((('idle', .2), ('walk', .25), ('attack', .5))): play(rig, n, t); shot(f'{folder}/{which}{i}.png')

if __name__ == '__main__': run(dict(crab=crab, wisp=wisp, golem=golem, shroom=shroom, serpent=serpent, drone=drone, mammoth=mammoth, dragon=dragon), dict(golem=.2, serpent=.17, drone=.3, dragon=.17))
