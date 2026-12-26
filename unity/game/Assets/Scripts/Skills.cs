using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using static Data;
using R = UnityEngine.Random;

/// What each class can do. Names, prices and pictures of the skills come from the web version's data.
public partial class Game
{
    public Skill[] Skills => JobOf(s.job).skills;
    /// What a skill leaves on the hero for a while: seconds of striking faster, being unseen and running faster; the next blow is certain.
    public float haste, hide, swift; bool sure; int blows; (int i, float t) wish;

    static float Way(Vector3 from, Vector3 to) => Mathf.Atan2(to.x - from.x, to.z - from.z);
    static Vector3 To(float a, float far = 1) => new(Mathf.Sin(a) * far, 0, Mathf.Cos(a) * far);
    IEnumerable<MobUnit> Around(Vector3 p, float r) => mobs.Where(m => !m.dead && Unit.Flat(m.pos, p) < r + m.size).ToList();
    /// Everything alive in front of the hero, up to half an angle to each side.
    IEnumerable<MobUnit> Before(float r, float half) => Around(me.pos, r).Where(o => Unit.Flat(o.pos, me.pos) < 1.2f || Mathf.Abs(Unit.Wrap(Way(me.pos, o.pos) - me.want)) < half);
    void Mend(float part, Color c) { Heal(Now.hp * part); fx.Beam(me.pos, c, .9f, 1); Sound.Play("win", .7f); }
    void Slow(MobUnit m, float t) { if (!m.dead) m.slowed = Mathf.Max(m.slowed, m.spec.boss ? t / 2 : t); }
    void Venom(MobUnit m, float part) { if (m.dead || m.shield) return; m.venomT = 5; m.venomLeft = Now.atk * part; m.venomNext = .5f; }
    void Shove(MobUnit m, float far) { if (m.dead || m.spec.boss) return; var d = m.pos - me.pos; d.y = 0; m.shoved = d / Mathf.Max(.01f, d.magnitude) * far / .22f; m.shovedT = .22f; }
    void Unseen() { foreach (var m in mobs) if (m.foe == me) m.foe = null; }
    void Leap(Vector3 to, float len, float shy, float high, bool back = false) { float d = Mathf.Max(.01f, Unit.Flat(to, me.pos)), k = Mathf.Max(0, d - shy) / d; path.Clear(); dash = (me.pos, Vector3.Lerp(me.pos, to, k), 0, len, high); if (!back) me.Look(to); }
    void Fly(MobUnit m, float k, Color c, float arc = .3f) => fx.Shoot(me.Chest, () => m.Chest, c, () => Hit(m, k, c), arc, s.weapon.id.StartsWith("bow"));

    bool Bound => dash != null || me.Puppet.Busy && swing > .3f;
    /// A key pressed in the middle of a blow counts as soon as the blow is over.
    void Wish(float dt) { if (wish.t <= 0) return; wish.t -= dt; if (Bound) return; wish.t = 0; Cast(wish.i); }
    public void Cast(int i)
    {
        var k = Skills[i]; if (me.dead || paused) return; if (s.level < k.level) { ui.Toast(T("{0} unlocks at level {1}", k.name, k.level)); return; } if (Cool(k.id) > 0) return; if (Bound) { wish = (i, .6f); return; } if (s.mp < k.mp) { Sound.Play("no"); ui.Toast(T("Not enough MP"), "bad"); return; }
        var m = Aim; if (k.reach >= 0) { target = m ??= Nearest(); if (m == null) { ui.Toast(T("No target")); return; } if (Unit.Flat(m.pos, me.pos) > (k.reach > 0 ? k.reach : Now.range + .6f) + m.size) { auto = true; Stop(); ui.Toast(T("Too far away")); return; } me.Look(m.pos); auto = true; } else if (m != null) me.Look(m.pos);
        path.Clear(); then = null; StopHome(); fight = 6; s.mp -= k.mp; cool[k.id] = k.cd; Sound.Play("swing"); Play(k.id, m, Hex(k.color));
    }

    /// Those that need an enemy have one in m.
    void Play(string id, MobUnit m, Color c)
    {
        var p = me.Puppet; var from = me.pos; var at = m != null ? m.pos : from;
        switch (id)
        {
            // --- swordsman
            case "bash": p.Strike(1); swing = .6f; After(.24f, () => { fx.Slash(me.pos, me.want, c, 2.3f); Hit(m, 1.8f, c); Stun(m, 1.5f); fx.Spark(m.Chest, Hex("#fff0b0"), new Fx.O { n = 26, speed = 6, size = .35f }); }); break;
            case "cleave": p.Act("spin", 1.1f); swing = .65f; After(.22f, () => { fx.Slash(me.pos, me.want, c, 3.5f, .3f); fx.Slash(me.pos, me.want, Color.white, 2.5f, .3f); foreach (var o in Before(3.6f, 1.35f)) { Hit(o, 1.7f, c); target ??= o; } }); break;
            case "guard": p.Act("cast", 1.2f); fx.Ring(from, 2.2f, c, .5f); swing = .5f; Mend(.2f, c); if (guardFor <= 0) fx.Dome(() => me.pos + Vector3.up * .75f, c, () => guardFor > 0 && guard > 0); guard = Mathf.Round(Now.hp * .35f); guardFor = 8; break;
            case "judge": Leap(at, .42f, m.size + 1.1f, 2.2f); p.Act("attack", .9f); swing = .8f; safe = .5f; fx.Sword(at, c, .44f, () => { Main.Shake(.35f); foreach (var o in Around(at, 4.3f)) { Hit(o, 3.3f, c); Stun(o, .8f); } }); break;
            // --- fighter
            case "combo":
                swing = .85f; for (int i = 0; i < 4; i++) { int n = i; After(.05f + i * .18f, () => { if (m.dead || me.dead) return; me.Look(m.pos); p.Strike(1.7f); After(.09f, () => { fx.Slash(me.pos, me.want + (n % 2 == 0 ? .35f : -.35f), c, 1.35f, .16f); Hit(m, .52f, c); if (n == 3) Shove(m, 1.4f); }); }); } break;
            case "quake":
                p.Act("spin", 1.2f); swing = .7f; After(.3f, () => { Main.Shake(.3f); fx.Ring(from, 5, c, .5f); fx.Ring(from, 3.4f, Color.white, .35f); fx.Dust(from, 4.5f, 20, 1.5f); fx.Scar(from, 3.4f, new Color(.09f, .065f, .045f, .65f)); fx.Flash(from + Vector3.up * .3f, c, 4, .2f); for (int i = 0; i < 10; i++) fx.Spark(w.On(from + To(i * .628f, 2.2f)) + Vector3.up * .2f, c, new Fx.O { n = 4, up = 6, speed = 2, size = .2f }); foreach (var o in Around(from, 3.9f)) { Hit(o, 1.35f, c); Stun(o, .9f); Shove(o, 1.8f); target ??= o; } }); break;
            case "breath": p.Act("cheer", 1.6f); swing = .4f; Mend(.35f, c); fx.Ring(from, 2.6f, c, .6f); haste = 8; break;
            case "push":
                Leap(at, .24f, m.size + .7f, 0); p.Strike(1.1f); swing = .7f; safe = .35f; for (int i = 1; i < 8; i++) fx.Spark(Vector3.Lerp(from, at, i / 8f) + Vector3.up * .7f, c, new Fx.O { n = 6, speed = 1.6f, up = .6f, size = .35f, life = .4f, fall = 0 });
                After(.26f, () => { var q = m.pos; Main.Shake(.3f); fx.Ring(q, 4.4f, c, .45f); fx.Flash(m.Chest, c, 4, .2f); fx.Cloud(m.Chest, c, 0, 7, 1.3f, 2.4f, .5f, .4f); fx.Dust(q, 3, 10); fx.Slash(me.pos, me.want, c, 2.6f); foreach (var o in Around(q, 3.6f)) if (o != m) { Hit(o, 1.3f, c); Shove(o, 1.8f); } Hit(m, 3, c); Shove(m, 2.2f); }); break;
            // --- witch
            case "bolts": p.Strike(1); swing = .6f; fx.Circle(from, 1.2f, c, .8f); for (int i = 0; i < 3; i++) { int n = i; After(.16f + i * .13f, () => { var side = To(me.want + Mathf.PI / 2, (n - 1) * .5f); fx.Shoot(me.Chest + side + Vector3.up * .5f, () => m.Chest, c, () => Hit(m, .68f, c), 1.4f); }); } break;
            case "frost": p.Act("cast", 1.3f); swing = .6f; fx.Circle(at, 3.6f, c, .8f); fx.Circle(from, 1.2f, c, .8f); After(.28f, () => { fx.Ice(at, 3.2f); Sound.Play("hit"); foreach (var o in Around(at, 3.7f)) { Hit(o, 1.25f, c); Slow(o, 4); } }); break;
            case "cache": p.Act("cast", 1.2f); swing = .5f; Mend(.3f, c); { float n = Mathf.Round(Now.mp * .25f); s.mp = Mathf.Min(Now.mp, s.mp + n); ui.Number(me.Head + Vector3.up * .35f, "+" + n + " MP", "mana"); } break;
            case "meteor": p.Act("cast"); swing = .7f; fx.Circle(at, 4.4f, c, 1.5f); fx.Circle(from, 1.2f, c, .9f); for (int i = 0; i < 5; i++) { var q = at + To(i * 2.4f + .5f, i > 0 ? 1.9f : 0); After(.25f + i * .2f, () => fx.Meteor(q, c, () => { Sound.Play("hit"); foreach (var o in Around(q, 3.3f)) Hit(o, .8f, c); })); } break;
            // --- shadow
            case "backdoor":
            {
                float a = Way(from, at), r = m.size + .9f; fx.Puff(from, c); foreach (var d in new[] { 0, .5f, -.5f, 1, -1, 1.6f, -1.6f }) { var q = at + To(a + d, r); if (w.Solid(q)) continue; me.Place(q, Way(q, at)); break; }
                fx.Puff(me.pos, c); me.Look(at); p.Strike(1.5f); swing = .5f; After(.14f, () => { fx.Slash(me.pos, me.want, c, 2); Hit(m, 1.25f, c, true); }); break;
            }
            case "fan": p.Strike(1.2f); swing = .6f; After(.18f, () => { for (int i = -3; i < 4; i++) fx.Bolt(me.pos, me.want + i * .2f, 7, c, .26f, .6f); After(.12f, () => { foreach (var o in Before(7, .8f)) { Hit(o, 1, c); Venom(o, .9f); target ??= o; } }); }); break;
            case "fade": fx.Puff(from, c, 40); p.Act("cast", 1.6f); swing = .3f; Mend(.25f, c); hide = 4; sure = true; auto = false; Unseen(); break;
            case "diffs":
                safe = swing = 1.5f; fx.Puff(from, c); for (int i = 0; i < 8; i++) { int n = i; After(.08f + i * .16f, () => { if (m.dead || me.dead) return; var q = m.pos + To(n * 2.4f + 1, m.size + .95f); if (!w.Solid(q)) me.Place(q, Way(q, m.pos)); me.Look(m.pos); p.Strike(2); fx.Puff(me.pos, c, 5); fx.Slash(me.pos, me.want, n % 2 == 1 ? Color.white : c, 2.1f, .18f); Hit(m, .44f, c); }); } break;
            // --- archer
            case "pierce":
                p.Strike(1.1f); swing = .6f; After(.24f, () => { var o0 = me.pos; float a = Way(o0, m.pos); var d = To(a); fx.Bolt(o0, a, 14, c, .34f, 1.5f); foreach (var o in mobs) { var q = o.pos - o0; float along = q.x * d.x + q.z * d.z; var hit = o; if (!o.dead && along > 0 && along < 14 && Mathf.Abs(q.x * d.z - q.z * d.x) < o.size + .7f) After(along / 42, () => Hit(hit, 1.85f, c)); } }); break;
            case "volley": p.Strike(1); swing = .65f; { var list = Around(from, 13).Where(o => o != m).OrderBy(o => Unit.Flat(o.pos, from)).Prepend(m).Take(5).ToList(); After(.24f, () => { for (int i = 0; i < list.Count; i++) { var o = list[i]; After(i * .04f, () => Fly(o, 1.25f, c, 1.2f)); } }); } break;
            case "rollback": { float a = target != null ? Way(target.pos, from) : me.face + Mathf.PI; fx.Puff(from, c); Leap(from + To(a, 6), .36f, 0, 1.1f, true); safe = .4f; swing = .3f; Mend(.3f, c); swift = 5; break; }
            case "rain":
                p.Strike(.9f); swing = .6f; fx.Circle(at, 4, c, 3.6f); for (int i = 0; i < 7; i++) After(.4f + i * .42f, () => { for (int j = 0; j < 9; j++) fx.Fall(at + To(R.value * 6.28f, Mathf.Sqrt(R.value) * 3.8f), c, R.value * .25f); After(.2f, () => { foreach (var o in Around(at, 4)) Hit(o, .52f, c); }); }); break;
            // --- newcomer
            case "slash": p.Strike(1.1f); swing = .6f; After(.2f, () => { fx.Slash(me.pos, me.want, c, 2.2f); if (string.IsNullOrEmpty(Now.shot)) Hit(m, 1.9f, c); else Fly(m, 1.9f, c); }); break;
            case "spin": p.Act("spin"); swing = .7f; foreach (var t in new[] { .2f, .48f }) After(t, () => { fx.Slash(me.pos, me.face, c, 2.9f, .26f); fx.Slash(me.pos, me.face + Mathf.PI, c, 2.9f, .26f); foreach (var o in Around(me.pos, 3.2f)) { Hit(o, .7f, c); target ??= o; } }); break;
            case "heal": p.Act("cast", 1.2f); swing = .5f; Mend(.4f, c); break;
            case "nova": p.Act("cast", 1.2f); swing = .6f; fx.Circle(at, 4, c, 1); fx.Circle(from, 1.2f, c, .9f); After(.3f, () => fx.Meteor(at, c, () => { Sound.Play("hit"); foreach (var o in Around(at, 4.4f)) Hit(o, 3.2f, c); }, 1.7f)); break;
        }
    }
}
