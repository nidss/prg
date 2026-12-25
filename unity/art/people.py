"""The townspeople and other players: who they are, and how the swordsman's body is dressed as them."""
import math, numpy as np, bpy
from form import *
STAY = {'idle', 'look', 'stretch', 'wave', 'cheer', 'walk', 'run', 'guard', 'attack', 'cast', 'hit'}
ARMOUR = ('pauldron', 'lame', 'rim', 'rivet'); SCARF = ('scarf', 'tail', 'fringe', 'knot')
#        hair colour, style, eyes, tunic, hem, trousers, sleeves, scarf, leather, skirt length, what is left out, what is added
WHO = dict(
    byte=dict(hair='#5b3a2c', eyes='#3a86cc', tunic='#7a2f33', hem='#c9963a', trousers='#4a4a52', scarf='#d9c9a0', leather='#4a3324', drop=('tail', 'fringe', 'knot')),
    sage=dict(hair='#e6e2ea', style='long', eyes='#6a6880', tunic='#4b3f86', hem='#d0a24a', trousers='#38325c', linen='#cfc6e6', scarf='#d8b25a', leather='#5a4466', skirt=1.62, drop=ARMOUR + ('sword', 'strap', 'pouch', 'flap', 'star'), hand=True, more='circlet'),
    mira=dict(hair='#b8562c', style='tail', eyes='#3f9a70', tunic='#d9a23a', hem='#8a4a2c', trousers='#6a4460', linen='#f0e6d2', scarf='#4f8a78', leather='#7a4a2c', skirt=1.4, drop=ARMOUR + ('sword', 'tail', 'fringe', 'knot', 'star'), hand=True),
    repo=dict(hair='#2f3553', style='bob', eyes='#c8843a', tunic='#3f8278', hem='#d8d0b8', trousers='#3a3f5c', linen='#e8e2d4', scarf='#c8643c', leather='#5a4030', skirt=1.15, drop=ARMOUR + ('sword', 'star'), hand=True, more='glasses'),
    lin=dict(hair='#3b2a24', style='tail', eyes='#8a5fc0', tunic='#4a6a38', hem='#a88a4a', trousers='#8a7450', linen='#d8cba8', scarf='#6a4a2c', leather='#6a4226', drop=('sword', 'lame', 'star'), hand=True, more='bow'),
    zero=dict(hair='#d88fb0', style='bob', eyes='#8a5fc0', tunic='#7a4a9c', hem='#e0c070', trousers='#4a3a68', linen='#ece2f2', scarf='#5fa8b8', leather='#5a3a5c', skirt=1.5, drop=ARMOUR + ('sword', 'strap', 'star'), hand=True),
    mango=dict(hair='#464a96', style='long', eyes='#3f9a70', tunic='#2f323e', hem='#7a4ab8', trousers='#262832', linen='#4a4e60', scarf='#6a3aa8', leather='#2e2a30', drop=ARMOUR + ('star',)),
    commit=dict(hair='#2c2a2c', eyes='#cf4a48', tunic='#5a6472', hem='#c3cad3', trousers='#3c414c', scarf='#2f6f9c', leather='#3e2e26', drop=()))

# the hero in every outfit; hair, brows and eyes come from the looks below, so that any hero can wear any of them
HERO = dict(
    suit_knight=dict(tunic='#56607a', hem='#d8b25a', trousers='#5a5f6c', linen='#c9ccd2', scarf='#2c4aa8', leather='#3c2c24'),
    suit_ranger=dict(tunic='#4a6a38', hem='#a88a4a', trousers='#8a7450', linen='#d8cba8', scarf='#7a4a2a', leather='#6a4226', drop=('lame', 'tail', 'fringe', 'knot'), more='quiver'),
    suit_brawler=dict(tunic='#b85a2a', hem='#e6c48a', trousers='#3a4a4e', linen='#e8dcc4', scarf='#1f7f7a', leather='#54321f', drop=ARMOUR, more='headband'),
    suit_mage=dict(tunic='#5a3f8c', hem='#d8b25a', trousers='#38325c', linen='#d4c8e8', scarf='#c06a9c', leather='#5a4466', skirt=1.62, drop=ARMOUR, more='hat'),
    suit_shadow=dict(tunic='#2f2f40', hem='#6a3aa8', trousers='#25252f', linen='#4a4a5c', scarf='#a02845', leather='#2a2628', drop=('rim',), more='ears'),
    suit_cloth=dict(tunic='#4f7f86', hem='#e4d3a4', trousers='#6a5a4c', linen='#efe6d4', scarf='#d08a3c', leather='#6b4630', drop=ARMOUR + ('tail', 'fringe', 'knot', 'star'), more='pack'))
LOOK = dict(look_knight=dict(), look_brawler=dict(hair='#40353a', style='topknot', eyes='#e08a1c', scarf='#1f7f7a'), look_mage=dict(hair='#b793d6', style='bob', eyes='#a03be0'), look_shadow=dict(hair='#464a96', style='bob', eyes='#e08a1c'),
    look_ranger=dict(hair='#b8562e', style='tail', eyes='#6cb52c', scarf='#4a6a38'), look_cloth=dict(hair='#5b3a2c', style='long', eyes='#8a5fc0'))
FACE = ('cap', 'hair', 'hair2', 'knot2', 'brow', 'eyeL', 'eyeR')   # what a look is made of
WHO.update(HERO); WHO.update(LOOK)
def both(a, b): WHO[a + '+' + b] = {**LOOK[b], **HERO.get(a, {})}; HERO[a + '+' + b] = 1   # dressed and with a face, for pictures

def iris(me, who):
    """Blue eyes become the colour this person has."""
    if 'eyes' not in WHO[who]: return
    want = lin(WHO[who]['eyes']); top = want.max()
    for c in me.color_attributes['col'].data:
        r, g, b, _ = c.color
        if b > r * 1.25 and b > .02: k = b / .62; c.color = (*np.clip(want / top * .62 * k + (1 - k) * .0, 0, 1), 1)

def dress(S, who, MADE, KEEP, CLASS):
    w = WHO[who]; hands = {}
    for a, b in (('hair', 'hair'), ('tunic', 'tunic'), ('goldthread', 'hem'), ('trousers', 'trousers'), ('linen', 'linen'), ('scarf', 'scarf')):
        if b in w: MADE[a] = (MADE[a][0], w[b])
    if 'leather' in w: c = lin(w['leather']); MADE['leather'] = ('leather', tuple(c)); MADE['leather_tan'] = ('leather', tuple(np.clip(c * 1.7, 0, 1))); MADE['sole'] = ('leather', tuple(c * .4))
    drop = w.get('drop', ()); name = lambda o: o.name.split('.')[0]
    for o, *_ in list(S.PARTS):
        if name(o) in drop: S.PARTS[:] = [q for q in S.PARTS if q[0] is not o]; bpy.data.objects.remove(o)
    if w.get('hand'):   # an open right hand, the left one's twin
        L = next(o for o, *_ in S.PARTS if o.name == 'handL'); R = next(o for o, *_ in S.PARTS if o.name == 'handR'); S.PARTS[:] = [q for q in S.PARTS if q[0] is not R]; bpy.data.objects.remove(R)
        o = L.copy(); o.data = L.data.copy(); bpy.context.scene.collection.objects.link(o); o.name = 'handR'
        for v in o.data.vertices: v.co.x = -v.co.x
        o.data.flip_normals()
        for g in o.vertex_groups: g.name = g.name + '#'
        for g in o.vertex_groups: n = g.name[:-1]; g.name = n[:-1] + 'RL'['LR'.index(n[-1])] if n[-1] in 'LR' else n
        S.PARTS.append((o, ('foreR', 'handR'), 5))
    if 'skirt' in w:
        for o, *_ in S.PARTS:
            if name(o) in ('skirt0', 'skirt1', 'hem'):
                for v in o.data.vertices:
                    if v.co.z < .47: d = .47 - v.co.z; v.co.z = .47 - d * w['skirt']; k = 1 - .1 * (w['skirt'] - 1) * d / .17; v.co.x *= k; v.co.y *= k
    new = []; H = S.HC; J = S.J; HAIR = S.HAIR
    def add(o, *bones, power=5):   # tied to its bones straight away, as everything else already is
        for n in bones: o.vertex_groups.new(name=n).add(range(len(o.data.vertices)), 1 / len(bones), 'REPLACE')
        S.PARTS.append((o, bones, power)); return o
    def hang(a, down, out, width, seed, turn=0., start=30): # a lock from the side of the head that falls to a height
        d = S.way(a, start); e = S.way(a, -8); f = S.way(a + turn, 0); pts = [(*S.skull(d, .03), width * .6, .02), (*S.skull(S.way(a, start * .4), .045), width, .027), (*S.skull(e, .042), width, .027)]; p = S.skull(e, .042); q = V((p.x + f.x * out, p.y + f.y * out, down))
        pts += [(*(p.lerp(q, .5) + V((f.x, f.y, 0)) * .014), width * .92, .025), (*p.lerp(q, .88), width * .62, .019), (*q, .0006, .0006)]; new.append(lock('lock', pts, HAIR, V((0, .006, (p.z + down) / 2 + .1)), tint=.94 + J(.05), seed=seed))
    st = w.get('style'); i = 200
    if st == 'long':
        for a in np.arange(96, 266, 17.): q = a if a < 180 else a - 360; i += 1; hang(q, .60 + J(.03) + .05 * abs(180 - a) / 84, -.03, .056, i)
        for a in np.arange(108, 254, 24.): q = a if a < 180 else a - 360; i += 1; hang(q, .66 + J(.03), -.01, .05, i, start=45)
    if st == 'bob':
        for a in np.arange(72, 290, 15.5): q = a if a < 180 else a - 360; i += 1; hang(q, .80 + J(.008), -.026, .054, i)
        for a in np.arange(80, 284, 25.): q = a if a < 180 else a - 360; i += 1; hang(q, .825 + J(.01), -.008, .05, i, start=48)
    if st == 'tail':
        R = S.skull(S.way(180, 3 if who in LOOK else 22), .03)
        for k in range(9): a = k * tau / 9; x, z = cos(a) * .03, sin(a) * .026; i += 1; new.append(lock('lock', [(R.x + x * .4, R.y - .01, R.z + z * .4, .02, .016), (R.x + x * 1.5, R.y + .06, R.z + .03 + z * 1.4, .034, .026), (R.x + x * 2.1, R.y + .105, R.z - .06 + z, .038, .028), (R.x + x * 1.9, R.y + .1, R.z - .17, .032, .024), (R.x + x + J(.02), R.y + .07, R.z - .285 + J(.03), .0006, .0006)], HAIR, V((R.x, R.y + .06, R.z - .08)), tint=.98 + J(.06), seed=i))
        add(cord('knot2', [R + V((cos(a) * .03, .018, sin(a) * .028)) for a in np.linspace(0, tau, 12, endpoint=False)], .011, S.RED, closed=True), 'head'); MADE['scarf'] = ('cloth', w['scarf'])
    if st == 'topknot':
        U = S.way(180, 66); R = S.skull(U, .035); c = R + U * .062; d = Clay(tuple(c - V((.1, .1, .1))), tuple(c + V((.1, .1, .1))), .003); d.add(d.ell(c, (.058, .055, .056))); o = d.build('hair2', HAIR, lambda p, n: np.ones(3) * .8, 2); new.append(o)
        x = U.cross(V((1, 0, 0))).normalized(); y = U.cross(x)
        for k in range(8): a = k * tau / 8; r = x * cos(a) + y * sin(a); e = x * cos(a + .9) + y * sin(a + .9); i += 1; new.append(lock('lock', [(*(R + r * .034), .02, .014), (*(c + r * .058 - U * .01), .03, .02), (*(c + e * .044 + U * .042), .026, .018), (*(c - r * .012 + U * .062), .0006, .0006)], HAIR, c, tint=.96 + J(.06), seed=i))
        for k in range(4): a = k * tau / 4 + .5; r = x * cos(a) + y * sin(a); i += 1; new.append(lock('lock', [(*(c + U * .03), .018, .014), (*(c + U * .075 + r * .03), .018, .013), (*(c + U * (.1 + J(.02)) + r * .075), .0006, .0006)], HAIR, c, tint=1.05, seed=i))
        add(cord('knot2', [R + U * .012 + (x * cos(a) + y * sin(a)) * .04 for a in np.linspace(0, tau, 12, endpoint=False)], .012, S.RED, closed=True), 'head')
    if new: o = join('hair2', new); KEEP['hair2'] = 11000; add(o, 'head')
    more = w.get('more')
    if more == 'glasses':
        for s in (1, -1): add(cord('glass', [S.on(s * S.EX + cos(a) * .056, S.EZ + sin(a) * .05, .012) for a in np.linspace(0, tau, 22, endpoint=False)], .0042, S.GOLD, closed=True, n=8, sub=2), 'head')
        add(cord('glass', [S.on(x, S.EZ + .012, .016) for x in np.linspace(-.03, .03, 5)], .0036, S.GOLD, n=8), 'head')
    if more == 'circlet':
        add(cord('glass', [S.skull(S.way(a, 34 - 10 * abs(a) / 180), .058) for a in np.linspace(-180, 165, 24)], .0055, S.GOLD, closed=True, n=8, sub=3), 'head')
    if more == 'bow':   # on the back
        c = V((.0, .185, .56)); u = V((.5, .1, .86)).normalized(); f = V((0, 1, 0)); pts = [c + u * t * .42 + f * (.075 * (1 - t * t) - .03 + (.03 if abs(t) > .95 else 0)) for t in np.linspace(-1, 1, 15)]
        add(cord('bow', pts, [.006 + .008 * (1 - abs(t)) for t in np.linspace(-1, 1, 15)], S.TAN, n=10, sub=3), 'chest'); add(cord('bow', [pts[0], pts[-1]], .0016, S.LINEN, n=6), 'chest')
    if more == 'headband':
        ring = lambda a: S.way(a, 27 - 9 * abs(a) / 180); az = np.linspace(-180, 165, 24); add(strap('band2', [S.skull(ring(a), .078 - .02 * abs(a) / 180) for a in az], [ring(a) for a in az], .036, .006, S.RED, 3, True), 'head'); K = S.skull(ring(180), .07)
        d = Clay(tuple(K - V((.05, .05, .05))), tuple(K + V((.05, .05, .05))), .0025); d.add(d.ell(K, (.024, .018, .02))); add(d.build('knot3', S.RED, None, 2), 'head')
        for s, L in ((1, .24), (-1, .19)): add(grid('ribbon', [[V((K.x + s * (.015 + .11 * t) + (u - .5) * .008, K.y + .012 + .05 * t + .014 * sin(t * 7 + s), K.z - L * t + (u - .5) * (.03 + .016 * t))) for u in np.linspace(0, 1, 7)] for t in np.linspace(0, 1, 20)], S.RED, thick=.004), 'head')
    if more == 'hat':
        u = V((.03, .2, .98)).normalized(); c = H + V((0, .03, .118)); at = lambda h, y=0.: c + u * h + V((0, y, 0)); wave = lambda a, t: .016 * sin(rad(a) * 3 + .6) * max(0, 1 - t * 5) + .005 * wob(a * .02, t * 9, 3)
        add(tube('hat', [(at(-.045), .415, .405), (at(-.028), .37, .36), (at(-.008), .30, .295), (at(.004), .252, .247), (at(.04), .236, .232), (at(.11), .192, .188), (at(.19, .014), .148, .144), (at(.27, .045), .09, .088), (at(.33, .1), .046, .045), (at(.352, .165), .022, .022), (at(.345, .205), .004, .004)], S.BLUE, 64, 5, wave, .008), 'head')
        add(tube('band2', [(at(.012), .254, .249), (at(.03), .246, .242), (at(.055), .235, .231)], S.RED, 64, 4, None, .007), 'head'); d = V((.42, -.9, .1)).normalized(); add(S.star(c + u * .034 + V((d.x * .266, d.y * .262, 0)), d, .046), 'head')
    if more == 'ears':
        ring = lambda a: S.way(a, 34 - 10 * abs(a) / 180); az = np.linspace(-180, 165, 24); add(strap('band2', [S.skull(ring(a), .056) for a in az], [ring(a) for a in az], .026, .006, S.BLUE, 3, True), 'head')
        for s in (1, -1):
            U = S.way(s * 40, 52); R = S.skull(U, .035); t = (U + V((s * .12, 0, .5))).normalized(); fwd = V((s * .25, -1, .1)); add(tube('ear', [(R, .062, .03), (R + t * .05, .054, .026), (R + t * .1, .034, .018), (R + t * .135, .014, .009), (R + t * .15, .002, .002)], S.BLUE, 28, 5, cap=True), 'head')
            fwd = (fwd - t * fwd.dot(t)).normalized(); add(tube('ear', [(R + fwd * .017 + t * .03, .034, .014), (R + fwd * .017 + t * .06, .030, .013), (R + fwd * .013 + t * .095, .017, .009), (R + fwd * .009 + t * .118, .002, .002)], S.RED, 20, 4, cap=True), 'head')
        def skin(a, z): d = V((sin(rad(a)), -cos(rad(a)), 0)); h = S.FACE.ray_cast(V((0, .006, z)) + d * .5, -d); return h[0] + d * .008
        add(grid('mask', [[skin(a, .806 + (.882 + .03 * math.exp(-(a / 10) ** 2) - .806) * t) for a in np.linspace(-74, 74, 45)] for t in np.linspace(0, 1, 14)], S.RED, thick=.004), 'head')
    if more == 'quiver':
        u = V((.5, .12, .86)).normalized(); c = V((-.045, .158, .5)); x = u.cross(V((0, 1, 0))).normalized(); y = u.cross(x); add(tube('quiver', [(c, .03, .028), (c + u * .012, .037, .034), (c + u * .12, .04, .037), (c + u * .24, .045, .042)], S.TAN, 32, 5, None, .005, cap=False), 'chest')
        for h, r in ((.02, .041), (.225, .0475)): add(cord('rim2', [c + u * h + (x * cos(a) + y * sin(a) * .93) * r for a in np.linspace(0, tau, 16, endpoint=False)], .006, S.BROWN, closed=True, n=8, sub=2), 'chest')
        for k, (a, L) in enumerate(((.4, .1), (1.9, .075), (3.3, .11), (4.9, .085), (0, .125))):
            p = c + u * .06 + (x * cos(a) + y * sin(a)) * (.022 if k < 4 else 0); q = p + u * (.18 + L); add(cord('arrow', [p, p.lerp(q, .5), q], .0042, S.LINEN, n=6, sub=2), 'chest')
            for w in (0, tau / 3, 2 * tau / 3): o = x * cos(a + w) + y * sin(a + w); add(grid('feather', [[q - u * h + o * r * e for r in (0, .5, 1)] for h, e in ((.004, .012), (.02, .02), (.05, .018), (.062, .002))], S.RED if k % 2 else S.THREAD, thick=.002), 'chest')
    if more == 'pack':
        d = Clay((-.14, .06, .43), (.14, .3, .74), .0035); d.add(d.box((0, .168, .575), (.092, .05, .1), .034, (-6, 0, 0))); add(d.build('pack', S.TAN, None, 3), 'chest'); d = Clay((-.14, .06, .43), (.14, .3, .74), .0035); d.add(d.box((0, .172, .64), (.099, .056, .046), .032, (-6, 0, 0))); add(d.build('pack2', S.BROWN, None, 3), 'chest')
        d = Clay((-.14, .16, .43), (.14, .3, .6), .003); d.add(d.box((0, .222, .53), (.056, .02, .04), .016, (-6, 0, 0))); add(d.build('pack3', S.BROWN, None, 3), 'chest'); add(tube('roll', [(V((-.105, .165, .708)), .034, .034), (V((0, .165, .708)), .036, .036), (V((.105, .165, .708)), .034, .034)], S.RED, 24, 5, None, x=(0, 0, 1), cap=True), 'chest')
        for s in (1, -1): add(cord('rim2', [V((s * .062, .165 + cos(a) * .039, .708 + sin(a) * .039)) for a in np.linspace(0, tau, 14, endpoint=False)], .005, S.BROWN, closed=True, n=8, sub=2), 'chest')
        for x in (.045, -.045): d = Clay((x - .02, .2, .58), (x + .02, .26, .63), .0015); d.add(d.box((x, .232, .602), (.009, .007, .011), .003)); add(d.build('stud', S.GOLD, None, 1), 'chest')
    if who in LOOK: return set()
    if who in HERO: return None
    for n in list(KEEP): KEEP[n] = int(KEEP[n] * .52)
    KEEP['head'] = 9000; KEEP['eyeL'] = KEEP['eyeR'] = 1900; return STAY
