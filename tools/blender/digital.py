"""Creatures that crawled out of the machines: a torn cube, a bug, a talking bubble, a pop-up window, a virus, an old robot and a walking server."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beasts import *

CY, MG, YL, WH, RD, GN = lit('#5ff0ff'), lit('#ff6ac0'), lit('#ffd76a'), lit('#f4fbff'), lit('#ff5a5a'), lit('#7dff9a')
INK, STEEL, IRON = '#1b2336', '#9aa8bc', '#48546c'; SHINE[STEEL] = .6
hover = lambda t, z=.1, k=.07: {'root@': (0, 0, z + wave(t) * k)}
def face(m, bone, x, y, z, s, eyes=CY, mouth=None, look='flat', back=False):
    """Eyes and a mouth made of light on a flat screen that faces -y. s: how wide the face is."""
    for d in (1, -1):
        if look == 'cross': [m.box((x + d * s * .28, y, z + s * .1), (s * .24, .03, s * .07), eyes, rot=(0, a, 0), bevel=0, bone=bone) for a in (45, -45)]
        else: m.box((x + d * s * .28, y, z + s * .1), (s * .15, .03, s * .24), eyes, rot=(0, d * (14 if look == 'angry' else 0), 0), bevel=0, bone=bone)
        if look == 'angry': m.box((x + d * s * .28, y - .005, z + s * .27), (s * .26, .03, s * .06), mouth or eyes, rot=(0, d * -22, 0), bevel=0, bone=bone)
    P = [(-.26, -.2), (-.13, -.3), (0, -.2), (.13, -.3), (.26, -.2)] if look != 'flat' else [(-.2, -.18), (-.08, -.27), (.08, -.27), (.2, -.18)]
    for (a, b), (c, e) in zip(P, P[1:]): L = math.hypot(c - a, e - b) * s; m.box((x + (a + c) / 2 * s, y, z + (b + e) / 2 * s), (L + s * .04, .03, s * .06), mouth or eyes, rot=(0, -math.degrees(math.atan2(e - b, c - a)), 0), bevel=0, bone=bone)


def glitch():   # a cube that did not load properly
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'low': ((0, 0, .3), (0, 0, .6), 'root'), 'mid': ((0, 0, .6), (0, 0, .95), 'low'), 'top': ((0, 0, 1.0), (0, 0, 1.3), 'mid'), 'bits': ((0, 0, .8), (0, 0, 1.2), 'root')}
    rig = skeleton('glitch', B); m = Model('body'); A, D = '#7a86c8', '#525c9c'
    for z, h, w, x, b, c in ((.42, .3, .84, .04, 'low', D), (.78, .4, .96, -.03, 'mid', A), (1.14, .3, .86, .07, 'top', D)):
        m.box((x, 0, z), (w, w * .92, h), c, bevel=.035, bone=b, top='#a0aae0'); m.box((x + .07, .03, z), (w, w * .9, h * .62), MG, bevel=.0, bone=b); m.box((x - .07, .03, z), (w, w * .9, h * .4), CY, bevel=.0, bone=b)
    m.box((-.03, -.455, .8), (.76, .03, .34), INK, bevel=.01, bone='mid'); face(m, 'mid', -.03, -.475, .8, .56, WH, look='angry')
    for x, y, z, s, c, b in ((.34, -.3, 1.38, .16, A, 'top'), (.12, .1, 1.4, .2, D, 'top'), (-.3, .2, 1.36, .12, CY, 'top'), (.3, .1, .16, .16, D, 'low'), (-.22, -.12, .12, .13, A, 'low'), (.02, .16, .06, .09, MG, 'low'), (.7, .1, .9, .13, A, 'bits'), (-.66, -.2, 1.2, .1, MG, 'bits'), (-.2, .72, .7, .14, D, 'bits'), (.3, -.7, 1.3, .08, CY, 'bits')): m.box((x, y, z), (s, s, s), c, bevel=0, bone=b)
    m.build(rig=rig, ao=.25, floor=False); jump = lambda t, n: (round(wave(t * 3, 1, n) * 2) / 2) * .05
    animate(rig, 'idle', 1.8, lambda t: {**hover(t, .12), 'bits': (0, 0, t * 360), 'mid@': (jump(t, .1), 0, 0), 'top@': (-jump(t, .4) * 1.5, 0, 0), 'top': (0, 0, wave(t) * 8)}, keys=24)
    animate(rig, 'walk', .7, lambda t: {**hover(t, .14, .05), 'bits': (0, 0, t * 360), 'low': (10, 0, wave(t) * 6), 'mid@': (jump(t, .1), 0, 0), 'top@': (-jump(t, .3) * 2, .03, 0)}, keys=20)
    animate(rig, 'attack', .7, lambda t: {'root@': (0, .1 * bump(t, 0, .3, .5) - .4 * bump(t, .35, .55, 1), .12), 'top@': (.34 * bump(t, 0, .3, .55), -.2 * bump(t, .35, .55, 1), .08 * bump(t, 0, .3, .6)), 'mid@': (-.24 * bump(t, .05, .33, .55), -.1 * bump(t, .35, .55, 1), 0), 'low': (20 * bump(t, .35, .55, 1), 0, 0), 'bits': (0, 0, t * 720)}, keys=18)
    animate(rig, 'hit', .35, lambda t: {'root@': (0, .1 * bump(t, 0, .3, 1), .12), 'mid@': (.18 * bump(t, 0, .3, 1), 0, 0), 'top@': (-.3 * bump(t, 0, .3, 1), 0, 0)})
    animate(rig, 'die', .9, lambda t: {'root@': (0, 0, .12 - .32 * ease(t * 1.6)), 'mid@': (.42 * ease(t * 1.5), .1 * ease(t), -.24 * ease(t * 1.5)), 'top@': (-.9 * ease(t * 1.5), -.1 * ease(t), -.36 * ease(t * 1.4)), 'top': (0, -24 * ease(t), 30 * ease(t)), 'bits@': (0, 0, -.7 * ease(t * 1.4))}, keys=16)
    animate(rig, 'roar', 1.6, lambda t: {'root@': (0, 0, .12 + .25 * bump(t, 0, .4, 1)), 'top@': (jump(t * 2, 0) * 4, 0, .3 * bump(t, 0, .3, 1)), 'mid@': (-jump(t * 2, .5) * 3, 0, .1 * bump(t, 0, .3, 1)), 'bits': (0, 0, t * 1080)}, keys=30)
    return rig, (0, 0, .85), 4.4


def bug():   # a beetle with a circuit on its back
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'body': ((0, .15, .42), (0, -.3, .45), 'root'), 'head': ((0, -.38, .44), (0, -.8, .44), 'body')}
    for s, n in SIDES:
        B[f'wing{n}'] = (X(s, (.03, -.3, .72)), X(s, (.3, .6, .5)), 'body'); B[f'feel{n}'] = (X(s, (.1, -.68, .62)), X(s, (.3, -1.0, 1.05)), 'head')
        for i in range(3): B[f'leg{n}{i}'] = (X(s, (.36, -.25 + i * .3, .4)), X(s, (.86, -.4 + i * .42, .02)), 'body')
    rig = skeleton('bug', B); m = Model('body'); C, H = '#3f9a7a', '#2a3f4e'
    m.clay([Blob((0, .12, .42), .4, squash=(1, 1.25, .62), color=H, bone='body')], h=.055, k=.05)
    for s, n in SIDES:
        m.clay([Blob((s * .2, .14, .5), .37, squash=(.72, 1.42, .74), color=C, bone=f'wing{n}'), Blob((s * -.2, .14, .5), .22, squash=(1, 3, 2), cut=True, color=C)], h=.05, k=.03, paint=grad('#2c6f5e', '#66c49a', .3, .82))
        for pts in ([(.13, -.2), (.13, .02), (.26, .16), (.26, .4)], [(.3, -.1), (.3, .04)], [(.12, .22), (.12, .46)]):
            z = lambda x, y: .5 + .27 * math.sqrt(max(.05, 1 - ((x - .2) / .27) ** 2 * .9 - ((y - .14) / .53) ** 2)) + .015
            for (a, b), (c, d) in zip(pts, pts[1:]): L = math.hypot(c - a, d - b); m.box((s * (a + c) / 2, (b + d) / 2, z((a + c) / 2, (b + d) / 2)), (.035, L + .03, .03), GN, rot=(math.degrees(math.atan2(z(c, d) - z(a, b), L)), 0, -s * math.degrees(math.atan2(c - a, d - b))), bevel=0, bone=f'wing{n}')
            a, b = pts[-1]; m.ball((s * a, b, z(a, b)), .04, YL, bone=f'wing{n}', n=6)
        m.cone((s * .1, -.66, .6), .022, .016, .34, H, rot=(38, s * 26, 0), n=5, bone=f'feel{n}'); m.ball((s * .24, -.84, .88), .055, GN, bone=f'feel{n}', n=8)
        m.ball((s * .17, -.66, .5), .14, INK, scale=(.9, .8, 1.05), bone='head', n=12); m.box((s * .185, -.77, .52), (.09, .03, .11), RD, rot=(0, s * 16, 0), bevel=0, bone='head')
        m.clay([Blob((s * .1, -.78, .36), .05, (s * .15, -.96, .32), .035, color=STEEL, bone='head'), Blob((s * .15, -.96, .32), .035, (s * .04, -1.06, .32), .012, color=STEEL, bone='head')], h=.03, k=.02)
        for i in range(3): y = -.25 + i * .3; m.clay([Blob((s * .3, y, .4), .055, (s * .66, y - .06 + i * .06, .58), .045, color=H, bone=f'leg{n}{i}'), Blob((s * .66, y - .06 + i * .06, .58), .045, (s * .9, y - .14 + i * .13, .02), .022, color=IRON, bone=f'leg{n}{i}')], h=.036, k=.02)
    m.clay([Blob((0, -.52, .44), .24, squash=(1.1, .9, .85), color=H, bone='head')], h=.045, k=.05); m.build(rig=rig, ao=.4, ao_len=.4)
    def step(t, k=1): return {f'leg{n}{i}': (0, s * (max(0, wave(t, 1, i / 3 + (.5 if s < 0 else 0)))) * -22 * k, wave(t, 1, i / 3 + (.25 if s > 0 else .75)) * 18 * k) for s, n in SIDES for i in range(3)}
    feel = lambda t, k=1: {'feelL': (wave(t, 2) * 10 * k, 0, 0), 'feelR': (wave(t, 2, .3) * 10 * k, 0, 0)}; spread = lambda k: {'wingL': (12 * k, -46 * k, -26 * k), 'wingR': (12 * k, 46 * k, 26 * k)}
    animate(rig, 'idle', 1.8, lambda t: {'body@': (0, 0, wave(t) * .02), 'head': (0, 0, wave(t) * 9), **feel(t), **spread(.12 * max(0, wave(t, 3)) * (t > .6))}, keys=20)
    animate(rig, 'walk', .5, lambda t: {**step(t), **feel(t), 'body@': (0, 0, abs(wave(t)) * .03), 'body': (0, 0, wave(t) * 4)}, keys=16)
    animate(rig, 'attack', .7, lambda t: {**spread(bump(t, 0, .3, .8)), 'root@': (0, .12 * bump(t, 0, .3, .5) - .5 * bump(t, .35, .52, 1), .3 * bump(t, .15, .42, .66)), 'body': (-20 * bump(t, 0, .3, .5) + 16 * bump(t, .35, .55, 1), 0, 0), 'head': (-20 * bump(t, 0, .3, .5) + 26 * bump(t, .35, .55, 1), 0, 0)}, keys=18)
    animate(rig, 'hit', .35, lambda t: {'body': (-14 * bump(t, 0, .3, 1), 0, 10 * bump(t, 0, .3, 1)), 'body@': (0, .1 * bump(t, 0, .3, 1), 0), **spread(.4 * bump(t, 0, .3, 1))})
    animate(rig, 'die', .9, lambda t: {'root': (0, 178 * ease(t * 1.5), 0), 'root@': (0, 0, .82 * ease(t * 1.5) + .3 * bump(t, 0, .3, .66)), **{f'leg{n}{i}': (0, s * 44 * ease(t * 1.3), 0) for s, n in SIDES for i in range(3)}})
    animate(rig, 'roar', 1.6, lambda t: {**spread(bump(t, 0, .3, 1) * (1 + .12 * wave(t, 12))), 'body': (-18 * bump(t, 0, .4, 1), 0, 0), 'head': (-14 * bump(t, 0, .3, 1), 0, wave(t, 5) * 6), **feel(t, 2)}, keys=30)
    return rig, (0, -.1, .5), 4.4


def chat():   # a speech bubble that never stops
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'body': ((0, 0, .5), (0, 0, 1.2), 'root'), 'top': ((0, 0, 1.3), (.1, 0, 1.6), 'body')}
    for s, n in SIDES: B[f'leg{n}'] = (X(s, (.2, 0, .5)), X(s, (.2, 0, .05)), 'root'); B[f'arm{n}'] = (X(s, (.56, 0, .92)), X(s, (.82, -.1, .7)), 'body')
    rig = skeleton('chat', B); m = Model('body'); C, D = '#5fa0dc', '#2c3a5c'
    m.clay([Blob((-.26, 0, 1.0), .36, (.26, 0, 1.0), .36, squash=(1, .62, 1), color=C, bone='body'), Blob((-.3, .0, .74), .14, (-.62, .02, .44), .02, squash=(1, .8, 1), color=C, bone='body')], h=.05, k=.09, paint=grad('#3f7ab8', '#8cc4f0', .5, 1.35))
    m.box((0, -.225, 1.02), (.82, .06, .42), D, bevel=.028, bone='body'); face(m, 'body', 0, -.262, 1.04, .56, WH, YL, 'flat')
    for i in range(3): m.ball(((-.17 + i * .17), .0, 1.52 + .07 * (i == 1)), .062, (CY, WH, CY)[i], bone='top', n=8)
    for s, n in SIDES:
        m.clay([Blob((s * .2, 0, .66), .1, (s * .2, 0, .16), .07, color=D, bone=f'leg{n}'), Blob((s * .2, -.05, .08), .1, (s * .2, -.16, .07), .085, squash=(1, 1, .8), color='#e8b04a', bone=f'leg{n}')], h=.04, k=.03)
        m.clay([Blob((s * .56, 0, .94), .065, (s * .76, -.06, .76), .05, color=D, bone=f'arm{n}'), Blob((s * .8, -.1, .72), .1, color='#e8b04a', bone=f'arm{n}')], h=.038, k=.03)
    m.build(rig=rig, ao=.35, ao_len=.5); talk = lambda t, k=1: {'top@': (0, 0, .05 * k * wave(t, 3)), 'body': (0, wave(t) * 4 * k, 0)}
    animate(rig, 'idle', 1.6, lambda t: {**talk(t), 'body@': (0, 0, .02 * wave(t, 2)), 'armL': (0, -20 - wave(t, 2) * 22, 0), 'armR': (0, 20 + wave(t, 2, .5) * 22, 0)}, keys=20)
    animate(rig, 'walk', .55, lambda t: {**post('legL', t, .5, 38, .16), **post('legR', t + .5, .5, 38, .16), 'body@': (0, 0, .05 * abs(wave(t, 1, .1))), 'body': (10, wave(t) * 5, 0), 'top@': (0, .05, .04 * wave(t, 2)), 'armL': (wave(t) * 44, -30, 0), 'armR': (-wave(t) * 44, 30, 0)}, keys=16)
    animate(rig, 'attack', .7, lambda t: {'body': (-24 * bump(t, 0, .3, .5) + 40 * bump(t, .35, .54, 1), 0, 0), 'root@': (0, .08 * bump(t, 0, .3, .5) - .42 * bump(t, .35, .54, 1), .2 * bump(t, .22, .42, .6)), 'armL': (-120 * bump(t, .1, .4, .8), 0, 0), 'armR': (-120 * bump(t, .1, .4, .8), 0, 0), 'top@': (0, 0, .25 * bump(t, .2, .5, 1))}, keys=18)
    animate(rig, 'hit', .35, lambda t: {'body': (-20 * bump(t, 0, .3, 1), 10 * bump(t, 0, .3, 1), 0), 'top@': (0, .1 * bump(t, 0, .3, 1), .12 * bump(t, 0, .3, 1))})
    animate(rig, 'die', .9, lambda t: {'root': (-84 * ease(t * 1.5), 0, 0), 'root@': (0, .2 * ease(t), .24 * ease(t * 1.5)), 'armL': (0, -50 * ease(t), 0), 'armR': (0, 50 * ease(t), 0), 'top@': (0, 0, .4 * ease(t))}, keys=16)
    animate(rig, 'roar', 1.6, lambda t: {**talk(t, 3), 'armL': (0, -110 * bump(t, 0, .3, 1), 0), 'armR': (0, 110 * bump(t, 0, .3, 1), 0), 'body@': (0, 0, .12 * bump(t, 0, .3, 1) * abs(wave(t, 4)))}, keys=30)
    return rig, (0, 0, .85), 4.4


def popup():   # a window nobody opened
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'body': ((0, 0, .9), (0, 0, 1.4), 'root'), 'back': ((0, .2, 1.0), (0, .2, 1.5), 'body'), 'cap': ((.5, 0, 1.36), (.7, 0, 1.36), 'body')}
    for s, n in SIDES: B[f'arm{n}'] = (X(s, (.72, 0, .95)), X(s, (1.0, -.2, .75)), 'body')
    rig = skeleton('popup', B); m = Model('body'); W, T = '#c3cede', '#5a68b0'
    for y, x, z, b, k in ((0, 0, .95, 'body', 1), (.2, .2, 1.13, 'back', .92), (.38, .38, 1.3, 'back', .82)):
        m.box((x, y, z), (1.4 * k, .13, 1.02 * k), W if b == 'body' else mix2(W, .16 if k > .9 else .3), bevel=.035, bone=b, top='#dbe4f0'); m.box((x, y - .015, z + .42 * k), (1.36 * k, .13, .16 * k), T, bevel=.02, bone=b, top='#7c8ad0')
    for i, c in enumerate((YL, GN)): m.box((.2 + i * .15, -.09, 1.37), (.1, .03, .08), c, bevel=0, bone='body')
    m.box((.56, -.1, 1.37), (.19, .07, .15), '#d8505a', bevel=.02, bone='cap'); [m.box((.56, -.142, 1.37), (.13, .02, .025), WH, rot=(0, a, 0), bevel=0, bone='cap') for a in (45, -45)]
    m.box((-.42, -.09, 1.37), (.4, .03, .03), WH, bevel=0, bone='body'); m.box((0, -.075, .92), (1.24, .04, .66), INK, bevel=.015, bone='body'); face(m, 'body', 0, -.105, .95, .74, CY, MG, 'angry')
    for s, n in SIDES:
        m.clay([Blob((s * .68, 0, .92), .06, (s * .92, -.1, .74), .05, color=IRON, bone=f'arm{n}')], h=.036, k=.02)
        m.prism([(s * .92, .98), (s * .92, .5), (s * 1.02, .6), (s * 1.09, .44), (s * 1.17, .48), (s * 1.1, .64), (s * 1.24, .66)][::s], -.22, -.1, '#eef3f8', bone=f'arm{n}')
    m.build(rig=rig, ao=.3, floor=False); lag = lambda t: {'back@': (wave(t, 1, -.15) * .04, 0, wave(t, 1, -.2) * .04)}
    animate(rig, 'idle', 1.8, lambda t: {**hover(t, .16), **lag(t), 'body': (0, wave(t, 1, .2) * 3, wave(t) * 5), 'armL': (wave(t) * 10, 0, 0), 'armR': (-wave(t) * 10, 0, 0)}, keys=20)
    animate(rig, 'walk', .8, lambda t: {**hover(t, .16, .05), 'body': (12, wave(t) * 6, 0), 'back@': (.03, .07, 0), 'armL': (-30 + wave(t) * 14, 0, 0), 'armR': (-30 - wave(t) * 14, 0, 0)}, keys=20)
    animate(rig, 'attack', .7, lambda t: {'root@': (0, .16 * bump(t, 0, .3, .5) - .5 * bump(t, .35, .54, 1), .16), 'body': (-26 * bump(t, 0, .3, .5) + 38 * bump(t, .35, .54, 1), 0, 0), 'back@': (0, .16 * bump(t, .3, .5, 1), .16 * bump(t, .3, .5, 1)), 'armL': (-100 * bump(t, .1, .42, .8), 0, 0), 'armR': (-100 * bump(t, .1, .42, .8), 0, 0)}, keys=18)
    animate(rig, 'hit', .35, lambda t: {'root@': (0, .12 * bump(t, 0, .3, 1), .16), 'body': (-18 * bump(t, 0, .3, 1), 0, 16 * bump(t, 0, .3, 1)), 'cap@': (0, -.05 * bump(t, 0, .3, 1), 0)})
    animate(rig, 'die', .9, lambda t: {'root@': (0, 0, .16 - .42 * ease(t * 1.6)), 'body': (-86 * ease(t * 1.6), 0, 0), 'body@': (0, .2 * ease(t), -.42 * ease(t * 1.6)), 'back@': (.2 * ease(t), 0, -.1 * ease(t)), 'armL': (0, -40 * ease(t), 0), 'armR': (0, 40 * ease(t), 0)}, keys=16)
    animate(rig, 'roar', 1.8, lambda t: {'root@': (0, 0, .16 + .2 * bump(t, 0, .35, 1)), 'back@': (.3 * bump(t, .1, .4, 1), .1, .36 * bump(t, .1, .4, 1)), 'body': (0, wave(t, 5) * 6, 0), 'armL': (0, -80 * bump(t, 0, .3, 1), 0), 'armR': (0, 80 * bump(t, 0, .3, 1), 0)}, keys=30)
    return rig, (0, 0, 1.0), 4.9
def mix2(c, k): return tuple(rgb(c) * (1 - k))


def virus():   # noise with spikes
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'body': ((0, 0, .62), (0, 0, 1.0), 'root'), 'eye': ((0, -.3, .66), (0, -.6, .66), 'body'), 'spin': ((0, 0, .62), (0, 0, 1.1), 'body')}
    rig = skeleton('virus', B); m = Model('body'); C, D = '#8a5cb4', '#3c2c5c'
    m.rock((0, 0, .62), .42, C, rough=.04, detail=2, top='#b88ae0'); [v[m.wgt].__setitem__(m._bone('body'), 1.) for v in m.bm.verts]
    g = (1 + math.sqrt(5)) / 2
    for i, p in enumerate([(0, a, b * g) for a in (1, -1) for b in (1, -1)] + [(a, b * g, 0) for a in (1, -1) for b in (1, -1)] + [(b * g, 0, a) for a in (1, -1) for b in (1, -1)] + [(a, b, c) for a in (1, -1) for b in (1, -1) for c in (1, -1)]):
        d = Vector(p).normalized()
        if d.y < -.72 and abs(d.z) < .6: continue
        o = Vector((0, 0, .62)) + d * .37; r = d.to_track_quat('Z', 'Y').to_euler(); L = .34 if i < 12 else .22; m.cone(tuple(o), .1, .035, L, D, rot=tuple(math.degrees(a) for a in r), n=6, bone='spin'); m.ball(tuple(o + d * L), .078 if i < 12 else .055, (MG, CY, YL)[i % 3], bone='spin', n=8)
    m.cone((0, -.3, .64), .26, .24, .14, D, rot=(90, 0, 0), n=16, bone='eye'); m.ball((0, -.41, .64), .2, '#f0ecf8', scale=(1, .5, 1), bone='eye', n=14); m.ball((0, -.485, .64), .115, MG, scale=(1, .4, 1), bone='eye', n=12); m.box((0, -.535, .64), (.05, .02, .13), INK, bevel=0, bone='eye'); m.box((0, -.44, .84), (.42, .12, .07), D, rot=(20, 0, 0), bevel=.02, bone='eye')
    m.build(rig=rig, ao=.3, floor=False); hop = lambda t: abs(sin(t * pi))
    animate(rig, 'idle', 1.6, lambda t: {**hover(t, .12), 'spin': (0, 0, wave(t) * 14), 'eye': (wave(t, 1, .3) * 8, 0, wave(t, 1, .1) * 18), 'body@': (.02 * wave(t, 6), 0, 0)}, keys=24)
    animate(rig, 'walk', .5, lambda t: {'root@': (0, 0, .04 + .3 * hop(t)), 'spin': (t * 360, 0, 0), 'body': (12, wave(t) * 6, 0)}, keys=20)
    animate(rig, 'attack', .65, lambda t: {'root@': (0, .16 * bump(t, 0, .3, .5) - .55 * bump(t, .35, .54, 1), .1 + .25 * bump(t, .2, .42, .62)), 'spin': (720 * ease(t), 0, 0), 'eye': (-14 * bump(t, 0, .3, .5), 0, 0)}, keys=20)
    animate(rig, 'hit', .35, lambda t: {'root@': (0, .16 * bump(t, 0, .3, 1), .12), 'body': (-24 * bump(t, 0, .3, 1), 0, 20 * bump(t, 0, .3, 1)), 'spin': (0, 0, 40 * bump(t, 0, .3, 1))})
    animate(rig, 'die', .9, lambda t: {'root@': (.5 * ease(t), 0, .1 - .24 * ease(t * 1.6) + .24 * bump(t, 0, .2, .5)), 'body': (0, 110 * ease(t * 1.3), 0), 'eye@': (0, .08 * ease(t), 0)}, keys=16)
    animate(rig, 'roar', 1.6, lambda t: {'root@': (0, 0, .12 + .3 * bump(t, 0, .4, 1)), 'spin': (0, 0, t * 1080), 'body@': (.05 * wave(t, 12), 0, 0)}, keys=36)
    return rig, (0, 0, .7), 4.4


def bot():   # an old robot that follows its rules to the letter
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'body': ((0, 0, .72), (0, 0, 1.3), 'root'), 'head': ((0, 0, 1.42), (0, 0, 1.8), 'body'), 'top': ((.2, .05, 2.04), (.3, .05, 2.4), 'head')}
    for s, n in SIDES: B[f'leg{n}'] = (X(s, (.22, 0, .72)), X(s, (.22, 0, .1)), 'root'); B[f'arm{n}'] = (X(s, (.5, 0, 1.24)), X(s, (.66, 0, .86)), 'body'); B[f'hand{n}'] = (X(s, (.66, 0, .86)), X(s, (.66, -.16, .5)), f'arm{n}')
    rig = skeleton('bot', B); m = Model('body'); C, D = '#b08a5c', IRON
    m.box((0, 0, 1.02), (.84, .58, .66), C, bevel=.07, bone='body', top='#d0ac7c', taper=1.1); m.box((0, -.31, 1.08), (.54, .05, .34), INK, bevel=.02, bone='body'); [m.box((-.16 + i * .11, -.345, 1.0 + h / 2), (.07, .02, h), (GN, YL, RD, GN)[i], bevel=0, bone='body') for i, h in enumerate((.1, .18, .07, .14))]; m.box((.3, -.31, .8), (.12, .04, .05), RD, bevel=0, bone='body')
    m.box((0, 0, .7), (.6, .44, .1), D, bevel=.03, bone='body'); [m.cone((0, 0, 1.35 + i * .045), .14 - .015 * (i % 2), .14 - .015 * (i % 2), .035, STEEL, n=10, bone='head') for i in range(3)]
    m.box((0, 0, 1.74), (.92, .66, .62), C, bevel=.09, bone='head', top='#d0ac7c'); m.box((0, .34, 1.72), (.6, .16, .42), D, bevel=.05, bone='head'); m.box((0, -.33, 1.76), (.76, .05, .46), INK, bevel=.03, bone='head'); face(m, 'head', 0, -.365, 1.76, .6, GN, look='angry')
    [m.box((x, -.37, z), (L, .015, .018), WH, rot=(0, a, 0), bevel=0, bone='head') for x, z, L, a in ((.26, 1.9, .16, 50), (.2, 1.82, .12, -20), (.31, 1.83, .1, 80))]   # a crack in the glass
    m.cone((.24, .05, 2.03), .02, .014, .34, STEEL, rot=(0, 18, 0), n=5, bone='top'); m.ball((.35, .05, 2.37), .06, RD, bone='top', n=8); m.cone((-.26, .05, 2.02), .02, .02, .1, STEEL, rot=(0, -30, 0), n=5, bone='head')
    for s, n in SIDES:
        m.box((s * .22, 0, .42), (.17, .2, .5), D, bevel=.04, bone=f'leg{n}'); m.box((s * .22, -.06, .09), (.3, .46, .18), C, bevel=.05, bone=f'leg{n}'); m.ball((s * .5, 0, 1.24), .14, STEEL, bone=f'arm{n}', n=10)
        m.box((s * .6, 0, 1.03), (.14, .14, .36), D, rot=(0, s * -18, 0), bevel=.03, bone=f'arm{n}'); m.cone((s * .66, -.02, .9), .11, .15, .3, C, rot=(160, 0, 0), n=10, bone=f'hand{n}')
        for d in (1, -1): m.box((s * .66 + d * .09, -.14, .52), (.06, .12, .22), STEEL, rot=(-10, d * 14, 0), bevel=.02, bone=f'hand{n}')
    m.build(rig=rig, ao=.4, ao_len=.6); tick = lambda t, n=4: round(wave(t) * n) / n
    animate(rig, 'idle', 2.0, lambda t: {'body@': (0, 0, .015 * wave(t, 2)), 'head': (0, 0, tick(t) * 18), 'armL': (tick(t, 2) * 6, 0, 0), 'armR': (-tick(t, 2) * 6, 0, 0)}, keys=24)
    animate(rig, 'walk', .9, lambda t: {**post('legL', t, .6, 26, .14), **post('legR', t + .5, .6, 26, .14), 'body': (0, wave(t, 1, .2) * 7, 0), 'body@': (0, 0, .03 * abs(wave(t))), 'armL': (wave(t) * 24, 0, 0), 'armR': (-wave(t) * 24, 0, 0), 'head': (0, -wave(t, 1, .2) * 6, 0)}, keys=20)
    animate(rig, 'attack', .8, lambda t: {'armL': (-140 * bump(t, 0, .34, .56) - 40 * bump(t, .4, .56, .9), 0, 0), 'armR': (-140 * bump(t, .04, .38, .6) - 40 * bump(t, .44, .6, .9), 0, 0), 'body': (-14 * bump(t, 0, .34, .5) + 28 * bump(t, .4, .58, 1), 0, 0), 'root@': (0, -.24 * bump(t, .38, .56, 1), 0)}, keys=20)
    animate(rig, 'hit', .35, lambda t: {'body': (-14 * bump(t, 0, .3, 1), 0, 8 * bump(t, 0, .3, 1)), 'head': (-10 * bump(t, 0, .3, 1), 0, 50 * bump(t, 0, .3, 1))})
    animate(rig, 'die', 1.0, lambda t: {'root': (82 * ease(t * 1.6 - .4), 0, 0), 'root@': (0, 0, .12 * ease(t * 1.6 - .4)), 'head': (0, 0, 70 * ease(t * 1.8)), 'head@': (0, 0, .12 * ease(t * 2)), 'armL': (-60 * ease(t), 0, 0), 'armR': (-20 * ease(t), 0, 0)}, keys=18)
    animate(rig, 'roar', 1.8, lambda t: {'head': (0, 0, t * 720), 'armL': (0, -110 * bump(t, 0, .3, 1), 0), 'armR': (0, 110 * bump(t, 0, .3, 1), 0), 'body': (0, wave(t, 6) * 4, 0)}, keys=30)
    return rig, (0, 0, 1.15), 5.9


def server():   # a rack that got up and left the data centre
    B = {'root': ((0, 0, 0), (0, 0, .2), None), 'body': ((0, 0, .6), (0, 0, 1.4), 'root'), 'fan': ((0, .42, 1.3), (0, .7, 1.3), 'body')}
    for s, n in SIDES: B[f'leg{n}'] = (X(s, (.32, 0, .6)), X(s, (.32, 0, .05)), 'root'); B[f'arm{n}'] = (X(s, (.7, 0, 1.75)), X(s, (.95, -.05, 1.2)), 'body'); B[f'fore{n}'] = (X(s, (.95, -.05, 1.2)), X(s, (1.0, -.2, .55)), f'arm{n}')
    for i, x in enumerate((-.3, .05, .34)): B[f'tail{i}'] = ((x, .1, 2.05), (x * 1.3, .5, 2.0), 'body')
    rig = skeleton('server', B); m = Model('body'); C, D = '#68788e', '#333e54'
    m.box((0, 0, 1.32), (1.24, .82, 1.44), D, bevel=.06, bone='body', top=C); [m.box((s * .6, 0, 1.32), (.12, .88, 1.5), C, bevel=.03, bone='body', top='#93a3b8') for s in (1, -1)]
    for i in range(5):
        z = .74 + i * .22; m.box((0, -.42, z), (1.04, .08, .18), '#4c5a74', bevel=.015, bone='body', top='#7686a0'); m.box((-.24, -.465, z), (.4, .02, .03), D, bevel=0, bone='body'); [m.box((.14 + k * .1, -.47, z), (.055, .02, .055), (GN, CY, YL, GN, RD)[(i * 3 + k * 2) % 5], bevel=0, bone='body') for k in range(4)]
    m.box((0, -.42, 1.86), (1.04, .1, .26), INK, bevel=.015, bone='body')
    for s in (1, -1): m.box((s * .26, -.48, 1.87), (.26, .03, .09), CY, rot=(0, s * -14, 0), bevel=0, bone='body')
    m.cone((0, .4, 1.3), .36, .36, .08, C, rot=(-90, 0, 0), n=18, bone='body'); [m.box((cos(a) * .17, .5, 1.3 + sin(a) * .17), (.3, .03, .11), STEEL, rot=(16, -math.degrees(a), 0), bevel=0, bone='fan') for a in (0, pi / 2, pi, 3 * pi / 2)]; m.ball((0, .5, 1.3), .07, CY, bone='fan', n=8)
    for i, (x, c) in enumerate(((-.3, '#c86a5a'), (.05, '#d8a850'), (.34, '#5a9ac0'))): m.clay([Blob((x, .05, 2.02), .045, (x * 1.1, .34, 2.24), .045, color=c, bone=f'tail{i}'), Blob((x * 1.1, .34, 2.24), .045, (x * 1.3, .62, 1.86), .04, color=c, bone=f'tail{i}')], h=.036, k=.02); m.box((x * 1.3, .64, 1.8), (.11, .09, .13), STEEL, bevel=.01, bone=f'tail{i}')
    for s, n in SIDES:
        m.box((s * .32, 0, .36), (.32, .4, .48), D, bevel=.05, bone=f'leg{n}'); m.box((s * .32, -.07, .1), (.44, .62, .2), C, bevel=.05, bone=f'leg{n}', top='#93a3b8')
        m.box((s * .8, 0, 1.78), (.42, .52, .34), C, rot=(0, s * 12, 0), bevel=.06, bone=f'arm{n}', top='#93a3b8'); m.box((s * .9, -.02, 1.42), (.24, .26, .46), D, rot=(0, s * -10, 0), bevel=.04, bone=f'arm{n}')
        m.box((s * .98, -.12, .86), (.46, .5, .62), C, bevel=.06, bone=f'fore{n}', top='#93a3b8'); [m.box((s * 1.215, -.12, .74 + k * .13), (.02, .3, .05), (CY, YL, CY)[k], bevel=0, bone=f'fore{n}') for k in range(3)]; m.box((s * .98, -.2, .5), (.36, .34, .16), D, bevel=.04, bone=f'fore{n}')
    m.build(rig=rig, ao=.4, ao_len=.7); fan = lambda t, k=1: {'fan': (0, t * 720 * k, 0)}
    animate(rig, 'idle', 2.0, lambda t: {**fan(t), 'body@': (0, 0, .025 * wave(t)), 'body': (wave(t) * 1.5, 0, 0), 'armL': (0, wave(t, 1, .2) * 4, 0), 'armR': (0, -wave(t, 1, .2) * 4, 0)}, keys=30)
    animate(rig, 'walk', 1.0, lambda t: {**fan(t, .5), **post('legL', t, .6, 24, .16), **post('legR', t + .5, .6, 24, .16), 'body': (4, wave(t, 1, .2) * 6, wave(t) * 5), 'body@': (0, 0, .04 * abs(wave(t))), 'armL': (wave(t) * 22, 0, 0), 'armR': (-wave(t) * 22, 0, 0)}, keys=30)
    animate(rig, 'attack', .9, lambda t: {**fan(t, .5), 'armL': (-150 * bump(t, 0, .36, .6), 0, -10 * bump(t, .1, .4, .8)), 'armR': (-150 * bump(t, 0, .36, .6), 0, 10 * bump(t, .1, .4, .8)), 'foreL': (-30 * bump(t, .1, .4, .7), 0, 0), 'foreR': (-30 * bump(t, .1, .4, .7), 0, 0), 'body': (-14 * bump(t, 0, .36, .5) + 30 * bump(t, .42, .6, 1), 0, 0), 'root@': (0, -.22 * bump(t, .4, .58, 1), 0)}, keys=24)
    animate(rig, 'hit', .4, lambda t: {'body': (-9 * bump(t, 0, .3, 1), 0, 9 * bump(t, 0, .3, 1)), 'armL': (0, -14 * bump(t, 0, .3, 1), 0), 'armR': (0, 14 * bump(t, 0, .3, 1), 0)})
    animate(rig, 'die', 1.2, lambda t: {'root': (-84 * ease(t * 1.5 - .3), 0, 0), 'root@': (0, .3 * ease(t * 1.5 - .3), .42 * ease(t * 1.5 - .3)), 'body': (10 * bump(t, 0, .2, .4), 0, 0), 'armL': (0, -36 * ease(t), 0), 'armR': (0, 36 * ease(t), 0)}, keys=18)
    animate(rig, 'roar', 2.0, lambda t: {**fan(t, 3), 'armL': (0, -76 * bump(t, 0, .3, 1), 0), 'armR': (0, 76 * bump(t, 0, .3, 1), 0), 'foreL': (0, -40 * bump(t, 0, .3, 1), 0), 'foreR': (0, 40 * bump(t, 0, .3, 1), 0), 'body': (-10 * bump(t, 0, .3, 1), wave(t, 8) * 2, 0)}, keys=40)
    return rig, (0, 0, 1.15), 6.6


run(dict(glitch=glitch, bug=bug, chat=chat, popup=popup, virus=virus, bot=bot, server=server), {})
