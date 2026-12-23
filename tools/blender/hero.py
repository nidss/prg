"""The hero, the townspeople and the other players: one skeleton, one head, and all they can wear, set in motion."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outfits import *

# --- movement -----------------------------------------------------------------------------------
# Arms: x swings one forward (below 0) or back. For the right one, y above 0 lifts a hanging arm outward and z below 0
# takes a raised one outward; the left one is the mirror image.
HIP, KNEE, ANKLE, BALL, HEEL = (0, .42), (0, .235), (.01, .07), (-.13, 0), (.1, 0)
LEG = .8   # the poses below were drawn for a leg of .44
def stand(x=0, y=0, z=-.012, turn=0, roll=0, tilt=0, L=(0, 0, 0), R=(0, 0, 0), wide=0):
    """The hips moved and turned while each foot stays where it is told: (forward, up, toes down in degrees) from its place at rest."""
    x, y, z = x * LEG, y * LEG, z * LEG; out = {'hips@': (x, y, z), 'hips': (tilt, roll, turn)}
    for s, n, (fwd, up, pitch) in ((1, 'L', L), (-1, 'R', R)):
        fwd *= LEG; up *= LEG
        pv = BALL if pitch > 0 else HEEL; a = math.radians(pitch); dy, dz = ANKLE[0] - pv[0], ANKLE[1] - pv[1]
        ay, az = pv[0] - fwd + dy * cos(a) - dz * sin(a), pv[1] + up + dy * sin(a) + dz * cos(a)
        th, sh = reach_leg(HIP, KNEE, ANKLE, ay - y - s * .1 * sin(math.radians(turn)), az - z)
        out[f'leg{n}'] = (th - tilt, math.degrees(math.atan2(x, .35)) - roll - s * wide, -turn); out[f'shin{n}'] = (sh, 0, 0); out[f'foot{n}'] = (pitch - th - sh, 0, 0)
    return out
def gait(duty, step, lift, z, bob, lean, arm, elbow, strike, push, sway, yaw, twist, cape):
    """step: half the length of a stride on the ground. bob above 0 rises over the standing leg (walking), below 0 sinks onto it (running)."""
    def leg(u):
        along, air = stride(u, duty); u %= 1
        if air is None: k = u / duty; return -along * step, 0, -strike * max(0, 1 - k / .22) + push * max(0, (k - .55) / .45) ** 1.6
        return -along * step, lift * sin(pi * air) ** 1.3 * (1.25 - .5 * air), push * (1 - air) ** 1.4 * (1 + 1.2 * air) - strike * max(0, (air - .45) / .55) ** 1.5
    def f(t):
        c, mid = cos(t * 2 * pi), cos((t - duty / 2) * 2 * pi); up = cos((t - duty / 2) * 4 * pi); late = cos(t * 2 * pi - .5)
        p = stand(sway * mid, 0, z + bob * up, -yaw * c, -mid * 2.5, lean * .35, leg(t), leg(t + .5))
        p.update({'spine': (lean * .65 + up * (2 if bob < 0 else 1), mid * 2.5 + sway * 40 * mid, (twist + yaw) * c), 'head': (-lean * .8 - up * 1.5, 0, -twist * .85 * c),
                  'armL': (arm * c + lean * .2, 9, 0), 'armR': (-arm * c + lean * .2, -9, 0), 'foreL': (-elbow + elbow * .45 * late, 0, -9), 'foreR': (-elbow - elbow * .45 * late, 0, 9),
                  'handL': (6 * late, 0, 0), 'handR': (-6 * late, 0, 0), 'cape': (cape - up * 5, 0, c * 4)})
        return p
    return f
smooth, snap, settle = (lambda u: u * u * (3 - 2 * u)), (lambda u: u ** 2.2), (lambda u: 1 - (1 - u) ** 2.6)
def keyed(*ks):
    """Move between poses given as (time, pose, how to get there)."""
    def f(t):
        for (t0, a, *_), (t1, b, *how) in zip(ks, ks[1:]):
            if t <= t1 or b is ks[-1][1]:
                u = (how[0] if how else smooth)(min(1, max(0, (t - t0) / (t1 - t0)))); z = (0, 0, 0)
                return {n: tuple(x + (y - x) * u for x, y in zip(a.get(n, z), b.get(n, z))) for n in set(a) | set(b)}
    return f
def mix(a, b, k): return {n: tuple(x + (y - x) * k for x, y in zip(a.get(n, (0, 0, 0)), b.get(n, (0, 0, 0)))) for n in set(a) | set(b)}
def arms_down(**k): return {'armR': (2, -7, 0), 'armL': (2, 7, 0), 'foreR': (-16, 0, -6), 'foreL': (-16, 0, 6), **k}
def idle(t):
    """Breathing, while the weight passes slowly from one leg to the other."""
    br, w = sin(t * 4 * pi), sin(t * 2 * pi); lag = sin(t * 4 * pi - .7)
    return {**stand(w * .022, 0, -.016 + br * .003 - abs(w) * .004, w * 3, -w * 2.6, 0, wide=1), 'spine': (br * 1.5, w * 3.4, -w * 2), 'head': (-br * .9 + 1, -w * 1.6, sin(t * 2 * pi - .8) * 5),
            'armL': (2 + lag * 1.6, 7 + br * 1.4, 0), 'armR': (2 + lag * 1.6, -7 - br * 1.4, 0), 'foreL': (-16 - lag * 2, 0, 6), 'foreR': (-16 - lag * 2, 0, -6), 'cape': (lag * 2.5 - 1, 0, w * 2)}
R = idle(0)
def guard(t):
    """Ready to fight: knees bent, one foot ahead, never quite still."""
    br, w = sin(t * 4 * pi), sin(t * 2 * pi)
    return {**stand(w * .012, -.01, -.05 + br * .006, 16, 0, 4, L=(.09, 0, 0), R=(-.08, 0, 8), wide=2), 'spine': (8 + br * 1.6, 0, -8 + w * 2), 'head': (-9 - br, 0, -8),
            'armR': (-26 + br * 2, 6, -8), 'foreR': (-58 - br * 3, 0, 6), 'armL': (-20 - br * 2, -8, 0), 'foreL': (-72 + br * 3, 0, -22), 'cape': (6 + br * 3, 0, 0)}
G0 = guard(0)
animate(rig, 'idle', 5.2, idle)
animate(rig, 'guard', 1.8, guard)
animate(rig, 'walk', .8, gait(.6, .17, .05, -.03, .01, 3, 24, 22, 20, 42, .018, 7, 8, 8))
animate(rig, 'run', .44, gait(.25, .28, .15, -.06, -.03, 15, 48, 74, 10, 58, .014, 11, 15, 40))
look = lambda yaw, w: {**stand(w * .024, 0, -.018, w * 4, -w * 3, 0, wide=1), 'spine': (1, w * 3.6, yaw * .3), 'head': (-3, -w * 4, yaw * .75), 'armL': (2, 7, 0), 'armR': (2, -7, 0), 'foreL': (-16, 0, 6), 'foreR': (-16, 0, -6)}
animate(rig, 'look', 3.6, keyed((0, R), (.17, look(52, 1), settle), (.4, look(46, 1)), (.58, look(-50, -1), settle), (.8, look(-44, -1)), (1, R)))
high = {**stand(0, -.01, -.004, tilt=-3, L=(0, .0, 10), R=(0, .0, 10)), 'spine': (-13, 0, 0), 'head': (-16, 0, 8), 'armR': (-14, 112, 0), 'armL': (-14, -122, 0), 'foreR': (0, 26, 0), 'foreL': (0, -40, 0), 'cape': (12, 0, 0)}
animate(rig, 'stretch', 3., keyed((0, R), (.12, {**stand(z=-.03), 'spine': (8, 0, 0), 'head': (8, 0, 0), **arms_down()}), (.36, high, settle), (.62, mix(high, {**high, 'spine': (-15, 5, 8), 'head': (-14, 6, -8)}, 1)), (.82, {**stand(z=-.03), 'spine': (7, 0, 0), 'head': (4, 0, 0), **arms_down()}, snap), (1, R)))

# Strikes land a third of the way in: gather, whip through, carry past the mark, come to rest
back1 = {**stand(-.02, .035, -.05, -24, 0, -3, L=(.06, 0, 0), R=(-.07, 0, 6)), 'spine': (-9, 0, -34), 'head': (4, 0, 46), 'armR': (-40, 84, -30), 'foreR': (-50, 24, 0), 'handR': (-22, 0, 0), 'armL': (-54, -8, -8), 'foreL': (-50, 0, -14)}
hit1 = {**stand(.02, -.09, -.085, 22, 0, 9, L=(.2, 0, -2), R=(-.11, 0, 34)), 'spine': (17, 0, 34), 'head': (-14, 0, -44), 'armR': (-66, 0, 6), 'foreR': (-8, 0, 0), 'handR': (20, 0, 0), 'armL': (30, -26, 0), 'foreL': (-54, 0, 0), 'cape': (26, 0, 0)}
past1 = {**stand(.02, -.1, -.095, 28, 0, 12, L=(.2, 0, 0), R=(-.11, 0, 38)), 'spine': (23, 0, 46), 'head': (-18, 0, -54), 'armR': (-44, 0, 50), 'foreR': (-22, 0, 14), 'handR': (30, 0, 0), 'armL': (38, -30, 0), 'foreL': (-44, 0, 0), 'cape': (34, 0, 0)}
animate(rig, 'attack', .667, keyed((0, G0), (.19, back1, settle), (.32, hit1, snap), (.43, past1, settle), (.6, mix(past1, G0, .15)), (1, G0)))
back2 = {**stand(.02, .02, -.06, 26, 0, 2, L=(.1, 0, 0), R=(-.07, 0, 8)), 'spine': (8, 0, 44), 'head': (-6, 0, -56), 'armR': (-78, 0, 62), 'foreR': (-70, 0, 20), 'handR': (-10, 0, 0), 'armL': (22, -22, 0), 'foreL': (-50, 0, 0)}
hit2 = {**stand(-.02, -.07, -.075, -14, 0, 5, L=(.02, 0, 10), R=(.14, 0, 0)), 'spine': (8, 0, -22), 'head': (-8, 0, 32), 'armR': (-78, 0, 4), 'foreR': (-6, 0, 0), 'handR': (14, 0, 0), 'armL': (12, -28, 0), 'foreL': (-50, 0, 0), 'cape': (24, 0, 0)}
past2 = {**stand(-.025, -.075, -.08, -22, 0, 5, L=(.02, 0, 16), R=(.14, 0, 0)), 'spine': (5, 0, -40), 'head': (-6, 0, 54), 'armR': (-66, 0, -62), 'foreR': (-14, 0, 0), 'handR': (18, 0, 0), 'armL': (-6, -30, 0), 'foreL': (-56, 0, 0), 'cape': (30, 0, 0)}
animate(rig, 'attack2', .667, keyed((0, G0), (.19, back2, settle), (.32, hit2, snap), (.43, past2, settle), (.6, mix(past2, G0, .15)), (1, G0)))
# The bow stays upright in the outstretched hand while the other one draws
aim_ = lambda pull, rec=0: {**stand(0, .01, -.045, 34, 0, 0, L=(-.06, 0, 0), R=(.1, 0, 0), wide=2), 'spine': (-1 - rec, 0, 30), 'head': (0, 0, -60), 'armR': (-88 - rec, 0, -58), 'foreR': (-3, 0, 0), 'handR': (88 + rec, 0, 0), 'armL': (-86, 0, -58 + pull * 92), 'foreL': (-8, 20 + pull * 104, 0)}
loose = lambda rec: {**aim_(1, rec), 'armL': (-80, -20, 62), 'foreL': (-20, 66, 0)}
animate(rig, 'shoot', .7, keyed((0, G0), (.13, aim_(0), settle), (.29, aim_(1), smooth), (.34, loose(8), settle), (.6, loose(2)), (1, G0)))
animate(rig, 'zap', .7, keyed((0, G0), (.18, {**stand(0, .04, -.05, -20, 0, -4, L=(.05, 0, 0), R=(-.08, 0, 6)), 'spine': (-10, 0, -22), 'head': (4, 0, 36), 'armR': (-24, 24, -14), 'foreR': (-96, 0, 0), 'handR': (62, 0, 0), 'armL': (-64, 0, 6), 'foreL': (-26, 0, 0)}, settle),
    (.32, {**stand(0, -.09, -.08, 18, 0, 8, L=(.18, 0, 0), R=(-.1, 0, 30)), 'spine': (14, 0, 20), 'head': (-14, 0, -30), 'armR': (-86, 0, 14), 'foreR': (-6, 0, 0), 'handR': (66, 0, 0), 'armL': (30, -28, 0), 'foreL': (-50, 0, 0), 'cape': (28, 0, 0)}, snap), (.55, {**stand(0, -.08, -.075, 16, 0, 7, L=(.18, 0, 0), R=(-.1, 0, 26)), 'spine': (12, 0, 17), 'head': (-12, 0, -26), 'armR': (-78, 0, 12), 'foreR': (-10, 0, 0), 'handR': (62, 0, 0), 'armL': (24, -26, 0), 'foreL': (-50, 0, 0), 'cape': (16, 0, 0)}), (1, G0)))
def spin(t):
    u = min(1, max(0, (t - .12) / .7)); u = 1 - (1 - u) ** 1.9 if u > .5 else u * 1.4641; k = min(1, t / .16) * min(1, (1 - t) / .22); k = smooth(k); crouch = sin(pi * min(1, t / .2)) * .05
    p = stand(0, 0, -.05 * k - crouch, 0, 0, 0, L=(.07 * k, .02 * k, 24 * k), R=(-.08 * k, .06 * k, 34 * k), wide=8 * k)
    p.update({'root': (0, 0, -720 * u), 'armR': (-14 * k, 56 * k - 7, 0), 'armL': (-10 * k, -50 * k + 7, 0), 'foreR': (-16 + 8 * k, 0, 0), 'foreL': (-16 - 10 * k, 0, 0), 'spine': (9 * k, -7 * k, 16 * k), 'head': (-6 * k, 5 * k, -26 * k), 'cape': (55 * k, 0, 0)})
    return p
animate(rig, 'spin', .8, spin)
dip = {**stand(z=-.09, tilt=6), 'spine': (20, 0, 0), 'head': (10, 0, 0), 'armR': (-34, 8, 0), 'armL': (-34, -8, 0), 'foreR': (-78, 0, 0), 'foreL': (-78, 0, 0)}
up = {**stand(z=.0, tilt=-3, L=(0, 0, 16), R=(0, 0, 16)), 'armR': (-26, 94, 0), 'armL': (-26, -94, 0), 'foreR': (-6, 4, 0), 'foreL': (-6, -4, 0), 'handR': (10, 34, 0), 'spine': (-13, 0, 0), 'head': (-14, 0, 0), 'cape': (22, 0, 0)}
animate(rig, 'cast', .9, keyed((0, G0), (.2, dip, settle), (.38, up, snap), (.66, mix(up, dip, .08)), (1, R)))
animate(rig, 'hit', .4, keyed((0, R), (.22, {**stand(0, .075, -.05, 12, 0, -8, L=(.04, 0, -8), R=(-.12, 0, 0)), 'spine': (-15, 0, 14), 'head': (16, 4, 10), 'armL': (-44, -14, 0), 'armR': (-26, 20, 0), 'foreL': (-70, 0, -10), 'foreR': (-52, 0, 0)}, settle), (.5, {**stand(0, .03, -.045, 5, 0, 2, L=(.03, 0, 0), R=(-.08, 0, 0)), 'spine': (9, 0, 5), 'head': (-4, 0, 4), 'armL': (-14, 14, 0), 'armR': (-10, -14, 0), 'foreL': (-46, 0, 0), 'foreR': (-40, 0, 0)}), (1, R)))
knees = {**stand(0, .02, -.2, 6, 0, 6, L=(.02, 0, 20), R=(-.06, 0, 40)), 'spine': (24, 4, 8), 'head': (24, 0, 6), 'armL': (-8, 10, 0), 'armR': (4, -10, 0), 'foreL': (-24, 0, 0), 'foreR': (-18, 0, 0)}
fall = {**knees, 'hips@': (0, .06, -.2), 'root': (-34, 0, 0), 'root@': (0, .06, .02), 'spine': (-4, 0, 6), 'head': (-20, 0, 8), 'armL': (-50, -24, 0), 'armR': (-40, 24, 0)}
dead = {'root': (-86, 0, 0), 'root@': (0, .1, .12), 'armL': (-20, -40, 0), 'armR': (-26, 26, 0), 'foreL': (-34, 0, 0), 'foreR': (-14, 0, 0), 'legL': (-6, 9, 0), 'legR': (-22, -10, 0), 'shinR': (38, 0, 0), 'footL': (24, 0, 0), 'footR': (20, 0, 0), 'head': (6, 0, 22), 'spine': (0, 0, 4)}
animate(rig, 'die', 1.1, keyed((0, R), (.16, {**stand(0, .06, -.04, 8, 0, -8, R=(-.1, 0, 0)), 'spine': (-18, 0, 12), 'head': (-10, 0, 10), 'armL': (-30, -30, 0), 'armR': (-30, 30, 0), 'foreL': (-40, 0, 0), 'foreR': (-40, 0, 0)}, settle), (.42, knees), (.6, fall, snap), (.74, dead), (.82, {**dead, 'root': (-82, 0, 0), 'armL': (-30, -34, 0), 'armR': (-38, 20, 0), 'head': (-2, 0, 20)}, settle), (.92, dead, snap), (1, dead)))
def cheer(t):
    """Two hops with a crouch before each and a soft landing."""
    u = (t * 2) % 1; air = max(0, sin(pi * (u - .3) / .5)) if .3 < u < .8 else 0; low = max(0, cos(pi * (u - .16) / .3)) * .07 if u < .31 else max(0, sin(pi * (u - .8) / .2)) * .06 if u > .8 else 0; k = smooth(min(1, t / .15, (1 - t) / .15)); w = sin(t * 4 * pi)
    p = stand(0, 0, -.012 - low * k + .14 * air * k, L=(0, (.14 * air + .04 * air) * k, 34 * air * k), R=(0, (.14 * air + .0 * air) * k, 34 * air * k))
    return {**mix(R, {**R, 'armR': (-18, 94 - low * 500 + 10 * w, 0), 'armL': (-18, -94 + low * 500 + 10 * w, 0), 'foreR': (0, 6, 0), 'foreL': (0, -6, 0), 'spine': (-8 + low * 160, 0, 0), 'head': (-12, 6 * w, 0), 'cape': (24 * air, 0, 0)}, k), **p}
animate(rig, 'cheer', 1.5, cheer)
hello = lambda a: {**stand(.02, 0, -.016, 3, -2.5, 0, wide=1), 'spine': (-2, 5, 4), 'head': (-2, 7, 2), 'armL': (-14, -78 - a * .2, 0), 'foreL': (-6, -58 - a, 0), 'handL': (0, -a * .5, 0), 'armR': (3, -8, 0), 'foreR': (-18, 0, -6)}
animate(rig, 'wave', 1.7, keyed((0, R), (.2, hello(-14), settle), (.32, hello(20)), (.44, hello(-14)), (.56, hello(20)), (.7, hello(-6)), (1, R)))
def mirror(p): return {n[:-1] + 'RL'['LR'.index(n[-1])] if n[-1] in 'LR' and n != 'root' else n: (-v[0], v[1], v[2]) if n[-1] == '@' else (v[0], -v[1], -v[2]) for n, v in p.items()}
def boxer(t):
    """Fists up in front of the chest, weight on springs."""
    br, w = sin(t * 4 * pi), sin(t * 2 * pi)
    return {**stand(w * .02, -.01, -.06 + br * .012, 14, 0, 4, L=(.1, 0, 0), R=(-.08, 0, 10), wide=3), 'spine': (7 + br * 1.6, 0, -8 + w * 4), 'head': (-8 - br, 0, -6 - w * 3),
            'armR': (-34 + br * 4, 16, 0), 'foreR': (-112 - br * 5, 0, 26), 'armL': (-46 - br * 4, -16, 0), 'foreL': (-104 + br * 5, 0, -26), 'cape': (6 + br * 4, 0, 0)}
B0 = boxer(0)
wind = {**stand(-.01, .03, -.075, -22, 0, 0, L=(.08, 0, 0), R=(-.08, 0, 12)), 'spine': (4, 0, -32), 'head': (-4, 0, 44), 'armR': (18, 30, 0), 'foreR': (-118, 0, 0), 'armL': (-62, -10, 0), 'foreL': (-88, 0, -20)}
punch = {**stand(.02, -.1, -.08, 26, 0, 9, L=(.2, 0, 0), R=(-.12, 0, 36)), 'spine': (13, 0, 36), 'head': (-14, 0, -52), 'armR': (-84, 0, -26), 'foreR': (-4, 0, 0), 'armL': (10, -20, 0), 'foreL': (-112, 0, 0), 'cape': (26, 0, 0)}
jab = keyed((0, B0), (.18, wind, settle), (.32, punch, snap), (.46, mix(punch, B0, .06)), (.7, mix(punch, B0, .8)), (1, B0))
animate(rig, 'box', 1.4, boxer); animate(rig, 'jab', .6, jab); animate(rig, 'jab2', .6, lambda t: mix(mirror(jab(t)), B0, smooth(max(0, abs(t - .5) * 2 - .7) / .3)))
cutL = keyed((0, G0), (.19, mirror(back1), settle), (.32, mirror(hit1), snap), (.43, mirror(past1), settle), (.6, mix(mirror(past1), G0, .15)), (1, G0)); animate(rig, 'stab2', .667, cutL)
export('hero'); save_blend('hero')
