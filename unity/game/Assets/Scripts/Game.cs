using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using static Data;
using R = UnityEngine.Random;

/// The rules: moving, fighting, bag, quests; the skills are in Skills.cs. What the player sees and presses is in UI and Main.
public partial class Game
{
    public const int Bag = 24; const float Size = 1.15f;
    public Hero s; public string hero = Saves.NewId(), own = Saves.NewId();
    public readonly Unit me; public readonly List<MobUnit> mobs = new(); public readonly List<NpcUnit> npcs = new(); public readonly List<BotUnit> bots = new(); public readonly List<Drop> drops = new();
    public Unit target; public bool auto, paused, started; public List<Vector3> path = new(); public readonly Dictionary<string, float> cool = new(); public float guard, guardFor, safe, homing;
    Action then; MobUnit prey; readonly List<(float t, Action f)> later = new(); (Vector3 from, Vector3 to, float t, float len, float high)? dash; float swing, reroute, fight, saved, chat = 8, sinceHeal, trapped, going; Vector2 vel; bool warned;
    readonly World w = World.It; readonly Fx fx = Fx.It; public UI ui; string dressed;

    public Game(Hero s)
    {
        this.s = s; me = new Unit(Unit.Kind.Me, s.name, Puppet.Make(new Guise("swordsman", "knight"), Size, true)) { size = .45f, tall = 1.48f }; me.Place(w.Start, 0); dressed = me.Puppet.Who.Key; Dress();
        foreach (var p in People) if (p.town == Zone.id) { var n = new NpcUnit(p, Puppet.Make(Guise.Of(p), Size, true)); n.Place(Free(new(p.x, 0, -p.z)), World.Turn(p.turn) * Mathf.Deg2Rad); n.Puppet.Hold(p.town == "golang" ? p.id == "byte" ? "sword_iron" : null : string.IsNullOrEmpty(p.weapon) ? null : p.weapon); npcs.Add(n); }
        foreach (var id in Here.mobs) { var m = M(id); foreach (var d in m.zone) for (int i = 0; i < d.n; i++) { var u = new MobUnit(m, d); Settle(u); mobs.Add(u); } }
        var looks = new Dictionary<string, string> { ["ZeroShot"] = "zero", ["MaMuang"] = "mango", ["SirCommit"] = "commit" };
        foreach (var b in Bots) if (looks.TryGetValue(b.name, out var model)) { var u = new BotUnit(b.name, Puppet.Make(new Guise(model), Size, true)) { weapon = It(model == "zero" ? b.weapon : "sword_iron"), hp = 32 * M(Here.mobs[0]).atk }; u.max = u.hp; u.Puppet.Hold(u.weapon.id); u.Place(w.Walks[R.Range(0, w.Walks.Length)], R.value * 6.28f); bots.Add(u); }
    }
    void Settle(MobUnit m) { for (int i = 0; i < 60; i++) { float a = R.value * 6.28f, r = Mathf.Sqrt(R.value) * m.reach; var p = m.home + new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * r; if (w.Solid(p)) continue; m.Place(p, m.spec.boss ? Mathf.PI : a); return; } m.Place(m.home, 0); }
    Vector3 Free(Vector3 p) { if (!w.Solid(p)) return w.On(p); for (float r = .5f; r < 8; r += .5f) for (float a = 0; a < 6.28f; a += .5f) { var q = p + new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * r; if (!w.Solid(q)) return w.On(q); } return w.On(p); }

    // --- the player's numbers --------------------------------------------------------------------------------
    public struct Stats { public float hp, mp, atk, def, range, speed; public string shot; }
    public Stats Now
    {
        get
        {
            Item a = It(s.weapon.id), b = It(s.suit.id); float ka = a == null ? 1 : Rarity[s.weapon.r].k, kb = b == null ? 1 : Rarity[s.suit.r].k; int l = s.level;
            return new Stats { hp = Mathf.Round(92 + 18 * l + (b?.hp ?? 0) * kb), mp = Mathf.Round((42 + 8 * l + (b?.mp ?? 0) * kb + (a?.mp ?? 0) * ka) * (s.job == "mage" ? 1.25f : 1)), atk = Mathf.Round(5 + 2.2f * l + (a?.atk ?? 0) * ka), def = Mathf.Round(l * .8f + (b?.def ?? 0) * kb), range = a == null || a.range == 0 ? 1.8f : a.range, speed = (a == null || a.speed == 0 ? .7f : a.speed) * (haste > 0 ? .75f : 1), shot = a?.shot };
        }
    }
    /// The model of an outfit; beginners of the other classes start in theirs.
    public static string Outfit(string id) { if (id == "suit_new_knight") return "swordsman"; var own = It(id)?.model; if (!string.IsNullOrEmpty(own)) id = own; return id is "suit_knight" or "suit_ranger" or "suit_brawler" or "suit_mage" or "suit_shadow" or "suit_cloth" ? id : "suit_cloth"; }
    public void Dress() { var b = Guise.Of(s); if (b.Key != dressed) { me.Puppet.Body(b); dressed = b.Key; } me.Puppet.Hold(s.weapon.id); me.name = s.name; Clamp(); }
    void Clamp() { var t = Now; me.max = t.hp; s.hp = Mathf.Min(s.hp, t.hp); s.mp = Mathf.Min(s.mp, t.mp); me.hp = s.hp; }
    public bool InTown => w.InTown(me.pos);
    /// Take up a hero, new or saved.
    public void Enter(Hero h, string hero, string own) { s = h; haste = hide = swift = guard = guardFor = 0; sure = false; cool.Clear(); later.Clear(); Stop(); dash = null; auto = false; target = null; wish = default; swing = homing = 0; this.hero = hero; this.own = own; var at = new Vector3(h.x, 0, h.z); if (!h.placed || w.Solid(at) || -h.z < -80) at = w.Start; me.dead = false; me.Puppet.Revive(); me.Place(at, 0); if (s.hp <= 0) s.hp = 9999; Dress(); }
    public bool Save(string id = null)
    {
        if (!started) return false; id ??= own; s.x = me.pos.x; s.z = me.pos.z; s.placed = true; s.town = Zone.id; bool ok = Saves.Keep(new Saved { id = id, hero = hero, auto = id == own, time = DateTimeOffset.UtcNow.ToUnixTimeSeconds(), data = s }); if (!ok && !warned) { warned = true; ui.Log(T("Could not save to this computer."), "bad"); } return ok;
    }

    // --- bag and money ------------------------------------------------------------------------------------------
    public int Count(string id) => s.bag.Where(b => b.id == id).Sum(b => b.n);
    public bool Give(Stack i)
    {
        if (It(i.id).stack) { var had = s.bag.Find(b => b.id == i.id); if (had != null) { had.n += i.n; Gained(); return true; } }
        int free = s.bag.FindIndex(b => !b.Is); if (free < 0) return false; s.bag[free] = new(i.id, i.n, i.r); Gained(); return true;
    }
    void Gained() { CheckItems(); ui.Refresh(); }
    public void Take(string id, int n) { for (int i = 0; i < s.bag.Count && n > 0; i++) { var b = s.bag[i]; if (b.id != id) continue; int k = Mathf.Min(n, b.n); b.n -= k; n -= k; if (b.n <= 0) s.bag[i] = new("", 0); } CheckItems(); }
    public float Cool(string k) => cool.TryGetValue(k, out var v) ? v : 0;
    public void Use(int i)
    {
        var b = s.bag[i]; if (!b.Is || me.dead) return; var it = It(b.id);
        if (it.Worn)
        {
            if (it.level > s.level) { ui.Toast(T("Needs level {0}", it.level), "bad"); Sound.Play("no"); return; }
            if (it.Weapon) { s.bag[i] = s.weapon; s.weapon = b; } else { s.bag[i] = s.suit; s.suit = b; } Dress(); Sound.Play("click"); fx.Ring(me.pos, 1.4f, Hex(Rarity[b.r].color), .4f);
        }
        else if (it.home) GoHome();
        else if (it.heal > 0 || it.mana > 0)
        {
            var t = Now; if (Cool("potion") > 0) return; if ((it.heal <= 0 || s.hp >= t.hp) && (it.mana <= 0 || s.mp >= t.mp)) { ui.Toast(T("Already full")); return; }
            cool["potion"] = 1.5f; Take(b.id, 1); float part = it.id == "elixir" ? .67f : .25f; if (it.heal > 0) Heal(Mathf.Max(it.heal, t.hp * part)); if (it.mana > 0) { float n = Mathf.Round(Mathf.Max(it.mana, t.mp * part)); s.mp = Mathf.Min(t.mp, s.mp + n); ui.Number(me.Head, "+" + n + " MP", "mana"); }
            Sound.Play("win", .6f); fx.Spark(me.pos + Vector3.up * .6f, it.heal > 0 ? Hex("#ff6b6b") : Hex("#6ba4ff"), new Fx.O { n = 18, speed = 1, up = 2.4f, fall = 0, spread = .4f });
        }
        ui.Refresh(); Save();
    }
    public void Quick(string id) { int i = s.bag.FindIndex(b => b.id == id); if (i >= 0) Use(i); else { ui.Toast(T("No {0} left", It(id).name), "bad"); Sound.Play("no"); } }
    void Heal(float n) { var t = Now; float was_ = s.hp; s.hp = Mathf.Min(t.hp, s.hp + n); me.hp = s.hp; if (n > 5) ui.Number(me.Head, "+" + Mathf.Round(s.hp - was_), "heal"); }
    public void Gain(int xp, int gold)
    {
        if (s.job == "cloth") xp = Mathf.RoundToInt(xp * 1.15f); s.gold += gold; s.xp += xp; if (xp > 0) ui.Log(gold > 0 ? T("You gain {0} EXP and {1} gold.", xp, gold) : T("You gain {0} EXP.", xp), "xp");
        while (s.xp >= Need(s.level))
        {
            s.xp -= Need(s.level); s.level++; var t = Now; s.hp = t.hp; s.mp = t.mp; Clamp(); fx.Beam(me.pos, Hex("#ffd45c"), 1.1f, 1.6f); fx.Ring(me.pos, 4, Hex("#ffd45c"), .9f); Sound.Play("win"); if (!me.Puppet.Busy) me.Puppet.Act("cheer");
            var k = Skills.FirstOrDefault(q => q.level == s.level); ui.Banner(T("Level {0}", s.level), k != null ? T("New skill: {0}", k.name) : T("You feel stronger")); ui.Log(T("Level up! You are now level {0}.", s.level), "good");
        }
        ui.Refresh();
    }

    // --- moving ---------------------------------------------------------------------------------------------------
    public bool Go(Vector3 to, Action then = null) { path = w.Route(me.pos, to); this.then = then; prey = null; if (path.Count > 0) return true; this.then = null; return false; }
    public void Stop() { path.Clear(); then = null; prey = null; }
    public void Click(Unit u) { if (u is MobUnit) { target = u; auto = true; Stop(); } else if (u is NpcUnit n) Talk(n); else if (u is BotUnit) { target = u; auto = false; } }
    public void Talk(NpcUnit n)
    {
        void Meet() { Stop(); me.Look(n.pos); n.Look(me.pos); auto = false; target = null; ui.Dialog(n); }
        float d = Unit.Flat(me.pos, n.pos); if (d < 2.6f) Meet(); else { auto = false; if (!Go(n.pos + (me.pos - n.pos) / d * 1.5f, Meet)) ui.Toast(T("Cannot get there from here")); }
    }
    public NpcUnit Near => npcs.Find(n => Unit.Flat(n.pos, me.pos) < 3.2f);
    public bool AtGate => Unit.Flat(me.pos, w.Portal) < 4.6f;

    // --- fighting --------------------------------------------------------------------------------------------------
    MobUnit Aim => target is MobUnit { dead: false } m ? m : null;
    public MobUnit Nearest(float range = 16) { MobUnit best = null; float d = range; foreach (var m in mobs) { if (m.dead) continue; float q = Unit.Flat(m.pos, me.pos) - (m.foe == me ? 4 : 0); if (q < d) { d = q; best = m; } } return best; }
    public void Cycle() { var l = mobs.Where(m => !m.dead && Unit.Flat(m.pos, me.pos) < 22).OrderBy(m => Unit.Flat(m.pos, me.pos)).ToList(); if (l.Count > 0) target = l[(l.IndexOf(target as MobUnit) + 1) % l.Count]; }
    public void Attack() { if (Aim == null) target = Nearest(); if (Aim != null) { auto = true; Stop(); } else ui.Toast(T("Nothing to fight nearby")); }
    static readonly Color Cream = new(1, .95f, .77f), Amber = new(1, .69f, .36f);
    public void Hit(MobUnit m, float k, Color c, bool always = false)
    {
        if (m.dead) return; bool crit = always || R.value < (s.job == "shadow" ? .26f : .13f); hide = 0; if (sure) { sure = false; k *= 2; } if (s.job == "brawler" && ++blows % 6 == 0) { k *= 2; c = Color.white; } if (s.job == "ranger" && Unit.Flat(m.pos, me.pos) > 6) k *= 1.15f; float n = Now.atk * k * R.Range(.87f, 1.13f) * (crit ? 1.8f : 1);
        if (m.shield) { ui.Number(m.Head, T("Immune"), "dull"); fx.Spark(m.Chest, Amber, new Fx.O { n = 6 }); Sound.Play("no"); return; }
        if (m.stun > 0) n *= 1.35f; n = Mathf.Max(1, Mathf.Round(n)); m.hp -= n; m.Puppet.Hurt(); fight = 6; ui.Number(m.Head, n + (crit ? "!" : ""), crit ? "crit" : "dealt"); fx.Flash(m.Chest, c, crit ? 2.3f : 1.5f); fx.Lit(m.Chest, c, crit ? 4 : 2.8f, .25f, crit ? 2 : 1.2f); fx.Spark(m.Chest, c, new Fx.O { n = crit ? 22 : 11, speed = crit ? 7 : 5, size = .17f }); Sound.Play("hit"); if (crit || k > 1.5f) Main.Shake(k > 2.5f ? .3f : .12f);
        if (!m.back) m.foe = me; if (!m.Puppet.Busy && !m.spec.boss) m.Puppet.Act("hit"); if (m.hp <= 0) { Kill(m, true); return; }
        if (m.spec.boss && m.steps < 2 && m.hp / m.max < (m.steps == 0 ? .7f : .35f)) Raise(m);
    }
    void Stun(MobUnit m, float t) { if (!m.dead && !m.shield) m.stun = Mathf.Max(m.stun, m.spec.boss ? t * .4f : t); }
    void Raise(MobUnit m)
    {
        m.steps++; m.shield = true; m.Puppet.Act("roar"); Sound.Play("roar"); auto = false; fx.Dome(() => m.pos + Vector3.up * m.tall * .46f, new Color(1, .6f, .22f), () => m.shield && !m.dead, Mathf.Max(2.4f, m.tall * .78f)); ui.Banner(T("Confident Nonsense"), T("Find what is wrong with its claim")); After(1.1f, () => { if (!m.dead && m.shield && !me.dead) ui.Claim(m); });
    }
    /// What happens once the player has answered the boss.
    public void Answered(MobUnit m, bool right)
    {
        if (right) { m.shield = false; m.stun = 5.5f; m.Puppet.Act("hit", .5f); target = m; auto = true; fx.Spark(m.Chest, Amber, new Fx.O { n = 70, speed = 8, size = .4f, life = .9f }); fx.Ring(m.pos, 6, Amber, .7f); Sound.Play("win"); ui.Log(T("The claim falls apart. {0} is stunned!", m.name), "good"); }
        else { m.hp = Mathf.Min(m.max, m.hp + m.max * .04f); s.hp = Mathf.Max(1, s.hp - Now.hp * .12f); me.hp = s.hp; me.Puppet.Hurt(); Sound.Play("no"); ui.Log(T("It grows more certain and your head spins."), "bad"); After(.8f, () => { if (!m.dead && m.shield && !me.dead) ui.Claim(m); }); }
    }
    void Kill(MobUnit m, bool mine)
    {
        m.dead = true; m.gone = 0; m.foe = null; m.shield = false; m.Puppet.Act("die"); if (target == m) { target = null; auto = false; if (mine) { target = mobs.Find(o => !o.dead && o.foe == me && Unit.Flat(o.pos, me.pos) < 9); auto = target != null; } } if (!mine) return;
        int gap = s.level - m.spec.level; Gain(Mathf.Max(1, Mathf.RoundToInt(m.spec.xp * (gap > 3 ? Mathf.Max(.2f, 1 - (gap - 3) * .2f) : 1))), 0); Fall(m.pos, null, R.Range(m.spec.gold[0], m.spec.gold[1] + 1));
        foreach (var l in m.spec.loot) if (R.value < l.p) { float q = R.value; Fall(m.pos, new Stack(l.id, 1, !It(l.id).Worn ? 0 : m.spec.boss ? q < .3f ? 3 : 2 : q < .03f ? 3 : q < .14f ? 2 : q < .42f ? 1 : 0), 0); }
        Progress("kill", m.spec.id); if (m.spec.boss) { ui.Banner(T("Victory!"), m.spec.falls ?? ""); Sound.Play("win"); }
    }
    static Dictionary<string, Transform> shapes;
    public static string Shape(string id) => id switch { "coins" => "coins", "fist_test" or "fist_new" => "fist", "dagger_diff" or "dagger_new" => "dagger", "sword_new" => "sword_iron", "staff_new" => "staff_star", "bow_new" => "bow", _ => It(id)?.model is { Length: > 0 } own ? own : id };
    public static Transform Thing(string id) { shapes ??= new[] { "gear", "gear2" }.SelectMany(n => Files.Model(n).GetComponentsInChildren<MeshFilter>()).ToDictionary(f => f.name, f => f.transform); var p = shapes.TryGetValue(Shape(id), out var q) ? q : shapes["chip"]; var o = UnityEngine.Object.Instantiate(p); o.localPosition = Vector3.zero; Dye.Paint(o.GetComponent<MeshFilter>(), It(id)?.tint); o.GetComponent<Renderer>().sharedMaterial = Resources.Load<Material>("Materials/body"); return o; }
    void Fall(Vector3 at, Stack item, int gold)
    {
        var g = new GameObject("drop").transform; var o = Thing(item?.id ?? "coins"); var it = item == null ? null : It(item.id); o.SetParent(g, false); if (it?.Weapon == true) { g.localScale = Vector3.one * .95f; o.localRotation = Quaternion.Euler(0, 0, 50) * o.localRotation; o.localPosition = Vector3.up * .4f; } else { g.localScale = Vector3.one * (item == null ? 1 : 1.25f); o.localPosition = Vector3.up * .1f; }
        if (it?.Worn == true) { var (t, _) = fx.Column(Hex(Rarity[item.r].color), .13f + item.r * .05f, 1.7f + item.r * 1.1f); t.SetParent(g, false); }
        float a = R.value * 6.28f, r = R.Range(.5f, 1.6f); var p = at + new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * r; if (w.Solid(p)) p = at; g.position = at; drops.Add(new Drop { item = item, gold = gold, shape = g, from = at, pos = w.On(p) });
    }
    void PickUp(Drop d)
    {
        if (d.item != null && !Give(d.item)) { if (d.t > 1) { ui.Toast(T("Your bag is full"), "bad"); d.t = -4; } return; } drops.Remove(d); UnityEngine.Object.Destroy(d.shape.gameObject); var c = d.item != null ? Hex(Rarity[d.item.r].color) : Hex("#ffd45c");
        if (d.gold > 0) { s.gold += d.gold; ui.Number(me.Head, T("+{0} gold", d.gold), "gold"); ui.Refresh(); } if (d.item != null) { ui.Loot(d.item); ui.Log(T("You pick up {0}.", It(d.item.id).name), "loot", c); } fx.Spark(d.pos + Vector3.up * .4f, c, new Fx.O { n = 9, up = 2.4f }); Sound.Play("coin", .8f);
    }

    // --- being hit -------------------------------------------------------------------------------------------------
    void Harm(float n, MobUnit by)
    {
        if (me.dead) return; StopHome(); if (safe > 0 || hide > 0) { ui.Number(me.Head, T("Miss"), "dull"); return; } var t = Now; float d = Mathf.Max(1, Mathf.Round(n * R.Range(.88f, 1.12f) * 40 / (40 + t.def) * (s.job == "knight" ? .88f : 1)));
        if (guard > 0) { float held = Mathf.Min(d, guard); guard -= held; d -= held; if (guard <= 0) fx.Ring(me.pos, 2.4f, Hex("#6fc4ff"), .4f); if (d <= 0) { fight = 6; ui.Number(me.Head, T("Blocked"), "dull"); return; } }
        s.hp -= d; me.hp = s.hp; fight = 6; me.Puppet.Hurt(); ui.Number(me.Head, "-" + d, "taken"); ui.Hurt(); Sound.Play("hit", .7f); if (!me.Puppet.Busy && swing <= .2f) me.Puppet.Act("hit"); if (target == null && path.Count == 0) { target = by; auto = true; }
        if (s.hp > 0) return; s.hp = me.hp = 0; me.dead = true; Stop(); auto = false; target = null; me.Puppet.Act("die"); Sound.Play("no"); ui.Log(T("{0} defeated you.", by.name), "bad"); foreach (var m in mobs) if (m.foe == me) { m.foe = null; m.back = true; } After(1.3f, () => ui.Fallen(by.name));
    }
    public void Wake() { var t = Now; s.hp = t.hp; s.mp = t.mp; me.dead = false; haste = hide = swift = 0; Clamp(); me.Puppet.Revive(); me.Place(w.Start, 0); fx.Beam(me.pos, Hex("#9fe8ff")); ui.Refresh(); Save(); }
    public void GoHome()
    {
        if (homing > 0 || me.dead) return; if (InTown) { Sound.Play("no"); ui.Toast(T("You are in town already")); return; } if (Count("warp") == 0) { ui.Toast(T("No {0} left", It("warp").name), "bad"); Sound.Play("no"); return; }
        Stop(); auto = false; homing = 3; Sound.Play("click"); ui.Log(T("The way home is opening..."), "good");
    }
    void StopHome() { if (homing <= 0) return; homing = 0; Sound.Play("no"); ui.Toast(T("The way home closed"), "bad"); }
    void WaitHome(float dt)
    {
        float k = 1 - homing / 3; var c = Hex("#7df0ff"); if (!me.Puppet.Busy) me.Puppet.Act("cast", .8f); for (int i = 0; i < 3; i++) { float a = Time.time * 3.8f + i * 2.09f, r = 1.5f - k * .7f; fx.Spark(me.pos + new Vector3(Mathf.Cos(a) * r, .1f + k * 2, Mathf.Sin(a) * r), c, new Fx.O { n = 1, speed = .1f, up = .8f, size = .4f, life = .5f, fall = 0, spread = .02f }); }
        if (R.value < dt * 2.5f) fx.Ring(me.pos, 1.7f, c, .6f); if ((homing -= dt) > 0) return; homing = 0; Take("warp", 1); fx.Beam(me.pos, c, .8f, .8f); foreach (var m in mobs) if (m.foe == me) m.foe = null; target = null; me.Place(w.Start, 0); fx.Beam(me.pos, c, 1, 1.3f); Sound.Play("win"); ui.Log(T("Back in {0}.", Zone.name), "good"); ui.Refresh(); Save();
    }
    public void After(float t, Action f) => later.Add((t, f));

    // --- quests -------------------------------------------------------------------------------------------------------
    public enum At { Locked, Open, On, Ready, Done }
    public At Status(Quest q)
    {
        var p = s.Of(q.id); if (p != null) return p.done ? At.Done : q.goals.Select((g, i) => p.got[i] >= g.n).All(x => x) ? At.Ready : At.On; return s.level >= q.level && (string.IsNullOrEmpty(q.after) || s.Of(q.after)?.done == true) ? At.Open : At.Locked;
    }
    public string Mark(string id) { var m = ""; foreach (var q in Quests) { var a = Status(q); if (a == At.Ready && q.End == id) return "?"; if (a == At.Open && q.from == id) m = "!"; else if (a == At.On && q.End == id && m == "") m = "…"; } return m; }
    public void Accept(Quest q) { s.quests.Add(new Progress { id = q.id, got = new int[q.goals.Length] }); CheckItems(); ui.Log(T("Quest accepted: {0}", q.name), "quest"); ui.Refresh(); Save(); Sound.Play("click"); }
    public void Progress(string kind, string what, int n = 1)
    {
        foreach (var q in Quests) if (Status(q) == At.On) for (int i = 0; i < q.goals.Length; i++) { var g = q.goals[i]; var p = s.Of(q.id); if (g.kind != kind || g.what != what || p.got[i] >= g.n) continue; p.got[i] = Mathf.Min(g.n, p.got[i] + n); ui.Log($"{q.name}: {p.got[i]}/{g.n}", "quest"); if (Status(q) == At.Ready) { ui.Toast(T("{0}: ready to hand in", q.name), "good"); Sound.Play("win", .7f); } } ui.Refresh();
    }
    public void Hand(string id, string url) { var p = s.Of(id); if (p == null || p.done) return; p.got[0] = 1; p.url = url; ui.Refresh(); Save(); Sound.Play("win"); }
    void CheckItems() { foreach (var q in Quests) { var p = s.Of(q.id); if (p == null || p.done) continue; for (int i = 0; i < q.goals.Length; i++) if (q.goals[i].kind == "item") p.got[i] = Mathf.Min(q.goals[i].n, Count(q.goals[i].what)); } }
    public bool Finish(Quest q)
    {
        if (Status(q) != At.Ready) return false; int need = q.items.Count(i => !(It(i.id).stack && Count(i.id) > 0)); if (s.bag.Count(b => !b.Is) < need) { ui.Toast(T("Make room in your bag first"), "bad"); return false; }
        foreach (var g in q.goals) if (g.kind == "item") Take(g.what, g.n); s.Of(q.id).done = true; foreach (var i in q.items) Give(i); ui.Log(T("Quest complete: {0}", q.name), "quest"); Gain(q.xp, q.gold); Sound.Play("win"); Save(); return true;
    }
    public void Visit(string id) { var n = npcs.Find(x => x.who.id == id); if (n != null) Talk(n); else Gate(); }
    /// Walk to the portal and choose where it leads.
    public void Gate() { void Open() { Stop(); me.Look(w.Portal); ui.Travel(); } if (me.dead) return; if (AtGate) Open(); else { auto = false; if (!Go(w.Front(3.2f), Open)) ui.Toast(T("Cannot get there from here")); } }
    /// A town opens a level before its first monsters suit you.
    public bool Opens(Town z) => s.level >= z.level[0] - 1 || z.id == "golang";
    /// The town to go to next: the nearest with work left, once this one has none.
    public Town Onward { get { bool Left(Town z) => Quests.Any(q => q.town == z.id && q.goals[0].kind != "repo" && s.Of(q.id)?.done != true); return Left(Zone) ? null : Zones.SkipWhile(z => z.id != Zone.id).FirstOrDefault(Left) ?? Zones.FirstOrDefault(Left); } }
    public void Arrive() { me.Place(w.Front(4.2f), w.PortalTurn * Mathf.Deg2Rad); fx.Beam(me.pos, Hex("#8fe8ff"), .9f, 1.2f); Sound.Play("win"); }
    /// Walk to wherever a quest needs you next.
    public void Follow(Quest q)
    {
        if (me.dead) return; var a = Status(q); var p = s.Of(q.id); var g = q.goals.Where((x, i) => p != null && p.got[i] < x.n).FirstOrDefault(); if (a == At.Ready || g == null || g.kind is "quiz" or "repo") { Visit(q.End); return; } if (g.kind == "talk") { Visit(g.what); return; }
        if (q.town != Zone.id) { Gate(); return; } bool Has(MobUnit x) => x.spec.loot.Any(l => l.id == g.what); var key = g.kind == "kill" ? g.what : Here.mobs[0]; var m = mobs.Where(x => !x.dead && (g.kind == "item" ? !x.spec.boss && x.spec.level <= s.level + 1 && Has(x) : x.spec.id == key)).OrderBy(x => Unit.Flat(x.pos, me.pos)).FirstOrDefault(); var d = M(key).zone[0];
        auto = false; if (Go(m?.pos ?? new Vector3(d.x, 0, -d.z - (M(key).boss ? 12 : 0)), () => { Stop(); if (m is { dead: false }) Click(m); })) prey = m; else ui.Toast(T("Cannot get there from here"));
    }
    /// The name of the place one is in.
    public string Place { get { float x = me.pos.x, z = -me.pos.z; var p = Zone.places; return InTown ? Zone.name : Unit.Flat(me.pos, w.Arena) < w.ArenaR + 4 ? p.ruin : z > -20 ? p.meadow : z > -46 && Mathf.Abs(x) < 16 ? p.watch : x < 0 ? p.west : p.east; } }

    // --- every frame -----------------------------------------------------------------------------------------------------
    public void Tick(float dt, Vector3 steer, Vector3 eye)
    {
        for (int i = later.Count - 1; i >= 0; i--) { var l = later[i]; l.t -= dt; if (l.t <= 0) { later.RemoveAt(i); l.f(); } else later[i] = l; }
        if (!paused) { TickMe(dt, steer); foreach (var m in mobs) TickMob(m, dt); } foreach (var b in bots) TickBot(b, dt);
        foreach (var n in npcs) { float d = Unit.Flat(n.pos, me.pos); if (d > 6) n.want = World.Turn(n.who.turn) * Mathf.Deg2Rad; if (d < 5.5f && !n.hailed && started) { n.hailed = true; n.Puppet.Act("wave"); } else if (d > 16) n.hailed = false; n.Puppet.Gaze = d < 8 ? me.Head : null; n.Sync(dt); }
        foreach (var u in All) { u.Puppet.Seen(u == me || Unit.Flat(u.pos, eye) < 62 && !(u is MobUnit { dead: true } m && m.gone > 4) && !(!started && u is BotUnit && Unit.Flat(u.pos, me.pos) < 5)); u.Puppet.Tick(paused && u.kind is (Unit.Kind.Me or Unit.Kind.Mob) ? dt * .25f : dt); }
        for (int i = drops.Count - 1; i >= 0; i--) { var d = drops[i]; d.t += dt; float k = Mathf.Clamp01(d.t / .45f); if (!d.shape) continue; d.shape.position = Vector3.Lerp(d.from, d.pos, k) + Vector3.up * (Mathf.Sin(k * Mathf.PI) * 1.2f + (d.item != null ? .1f + Mathf.Sin(d.t * 2.4f) * .05f : 0)); if (d.item != null) d.shape.Rotate(0, dt * 80, 0, UnityEngine.Space.World); if (!me.dead && d.t > .6f && Unit.Flat(d.pos, me.pos) < 1.7f) PickUp(d); else if (d.t > 90) { drops.RemoveAt(i); UnityEngine.Object.Destroy(d.shape.gameObject); } }
        if (!started) return; if ((saved += dt) > 6) { saved = 0; Save(); } if ((chat -= dt) < 0) { chat = R.Range(14f, 36f); ui.Say(bots[R.Range(0, bots.Count)].name, Chatter[R.Range(0, Chatter.Length)]); }
    }
    public IEnumerable<Unit> All { get { yield return me; foreach (var m in mobs) yield return m; foreach (var n in npcs) yield return n; foreach (var b in bots) yield return b; } }

    void TickMe(float dt, Vector3 steer)
    {
        var t = Now; var p = me.Puppet; foreach (var k in cool.Keys.ToList()) cool[k] = Mathf.Max(0, cool[k] - dt); swing -= dt; fight -= dt; guardFor = Mathf.Max(0, guardFor - dt); safe = Mathf.Max(0, safe - dt); haste = Mathf.Max(0, haste - dt); hide = Mathf.Max(0, hide - dt); swift = Mathf.Max(0, swift - dt); if (hide <= 0) sure = false; p.Ghost(hide > 0); if (hide > 0 && R.value < .4f) fx.Spark(me.pos + Vector3.up * .7f, Hex("#8f98d8"), new Fx.O { n = 1, speed = .5f, up = .5f, size = .3f, spread = .4f, fall = 0 }); if (guardFor <= 0) guard = 0;
        if (me.dead) { dash = null; vel = Vector2.zero; going = 0; me.Sync(dt); return; } Wish(dt); p.Ready = fight > 0 || auto && Aim != null;
        if ((sinceHeal += dt) > 1) { sinceHeal = 0; bool calm = fight <= 0; if (s.hp < t.hp) s.hp = Mathf.Min(t.hp, s.hp + t.hp * (calm ? .035f : .004f)); s.mp = Mathf.Min(t.mp, s.mp + (calm ? t.mp * .04f : s.job == "mage" ? 2.4f : 1.2f)); me.hp = s.hp; }
        if (dash is var (from, to, dt0, len, high)) { float k0 = Mathf.Min(1, dt0 / len), k = Mathf.Min(1, (dt0 + dt) / len); bool ok = w.Slide(ref me.pos, (to - from) * (k - k0)); vel = Vector2.zero; going = 0; me.Sync(dt); p.transform.position += Vector3.up * Mathf.Sin(k * Mathf.PI) * high; dash = k >= 1 || !ok ? null : (from, to, dt0 + dt, len, high); return; }
        if (homing > 0) { if (steer != Vector3.zero || path.Count > 0 || auto) StopHome(); else { WaitHome(dt); me.Sync(dt); return; } }
        float v = swift > 0 ? 7.2f : 5.4f; bool moving = false, hold = swing > .35f && p.Busy;
        if (steer != Vector3.zero)
        {
            Stop(); if (w.Solid(me.pos)) me.pos = Free(me.pos); float k = hold && target != null ? .5f : 1; vel += (new Vector2(steer.x, steer.z) * v * k - vel) * Mathf.Min(1, dt * 13); going = vel.magnitude; w.Slide(ref me.pos, new(vel.x * dt, 0, vel.y * dt)); me.want = Mathf.Atan2(steer.x, steer.z); moving = true; if (auto && Aim != null && swing <= 0) auto = false;
        }
        else if (path.Count > 0)
        {
            if (prey is { dead: false } && Unit.Flat(prey.pos, me.pos) < t.range + prey.size + 1) { Click(prey); return; } float last = path.Count == 1 ? Unit.Flat(path[0], me.pos) : 99; going = Mathf.Min(v, going + 26 * dt, Mathf.Sqrt(48 * last) + 1.2f); vel = Vector2.zero; float left = going * dt;
            while (left > 0 && path.Count > 0) { var q = path[0]; float d = Unit.Flat(q, me.pos); if (d > .05f) me.Look(q); if (d <= left) { me.pos = new(q.x, me.pos.y, q.z); left -= d; path.RemoveAt(0); } else { var y = me.pos.y; me.pos += (q - me.pos) / d * left; me.pos.y = y; left = 0; } } moving = true; if (path.Count == 0) { var f = then; then = null; f?.Invoke(); }
        }
        else if (auto && target is MobUnit m)
        {
            float d = Unit.Flat(m.pos, me.pos); if (m.dead) { target = null; auto = false; }
            else if (d > t.range + m.size)
            {
                if (!p.Busy || swing <= .3f)
                {
                    reroute -= dt; going = Mathf.Min(v, going + 26 * dt); vel = Vector2.zero; float step = Mathf.Min(d - (t.range + m.size) * .85f, going * dt); var way = (m.pos - me.pos) / d; way.y = 0;
                    if (d < 9 && w.Slide(ref me.pos, way * step)) { me.Look(m.pos); moving = true; trapped += dt; } else if (reroute <= 0) { reroute = .5f; var r = w.Route(me.pos, m.pos); if (r.Count > 0) { path = r.Take(1).ToList(); then = null; moving = true; } } if (trapped > 1.6f) { trapped = 0; path = w.Route(me.pos, m.pos).Take(2).ToList(); }
                }
            }
            else
            {
                trapped = 0; me.Look(m.pos);
                if (swing <= 0 && !m.shield)
                {
                    swing = t.speed; p.Strike(Mathf.Max(1, .62f / t.speed)); Sound.Play("swing", .7f); var c = string.IsNullOrEmpty(t.shot) ? Color.white : Hex(t.shot);
                    After(.21f, () => { if (me.dead) return; if (!string.IsNullOrEmpty(t.shot)) Fly(m, 1, c); else { fx.Slash(me.pos, me.want, c, 1.5f); if (Unit.Flat(m.pos, me.pos) < t.range + m.size + 1.2f) Hit(m, 1, Cream); } });
                }
            }
        }
        if (!moving) { going = 0; if (vel.sqrMagnitude > .05f) { w.Slide(ref me.pos, new(vel.x * dt, 0, vel.y * dt)); vel *= Mathf.Max(0, 1 - dt * 15); } }
        if (p.Stepped) { p.Stepped = false; if (moving) { Sound.Play("step"); if (!InTown) fx.Spark(me.pos + Vector3.up * .08f, new Color(.4f, .34f, .24f), new Fx.O { n = 2, speed = .6f, up = .7f, size = .22f, life = .35f, fall = 1 }); } }
        var talk = target == null ? Near : null; p.Gaze = target is { dead: false } ? target.Chest : talk?.Head;
        foreach (var o in mobs)   // nobody walks through a monster
        {
            if (o.dead) continue; float q = Unit.Flat(o.pos, me.pos), min = o.size * .95f + .3f; if (q >= min) continue; float a = q > .01f ? Mathf.Atan2(me.pos.x - o.pos.x, me.pos.z - o.pos.z) : 0;
            if (path.Count > 0) { var g = path[0]; float side = (me.pos.z - o.pos.z) * (g.x - me.pos.x) - (me.pos.x - o.pos.x) * (g.z - me.pos.z); a += (side < 0 ? -1 : 1) * v * dt / min; if (Unit.Flat(g, o.pos) < min + .1f) { path.RemoveAt(0); if (path.Count == 0) { var f = then; then = null; f?.Invoke(); } } }
            var x = o.pos + new Vector3(Mathf.Sin(a), 0, Mathf.Cos(a)) * min; if (!w.Solid(x)) me.pos = new(x.x, me.pos.y, x.z);
        }
        me.Sync(dt);
    }

    void TickMob(MobUnit m, float dt)
    {
        var sp = m.spec; var p = m.Puppet; if (m.dead) { m.gone += dt; if (m.gone > 2.4f) p.transform.position = m.pos - Vector3.up * (m.gone - 2.4f) * .9f; if (m.gone > sp.respawn && (Unit.Flat(m.pos, me.pos) > 9 || sp.boss)) { m.dead = false; m.hp = m.max; m.back = m.shield = false; m.steps = 0; m.stun = m.slowed = m.venomT = m.shovedT = 0; p.Seen(true); p.Revive(); Settle(m); } return; }
        float far = Unit.Flat(m.pos, me.pos); if (far > 80) return;
        if (m.venomT > 0 && !m.shield) { m.venomT -= dt; if ((m.venomNext -= dt) <= 0) { m.venomNext = .5f; float n = Mathf.Max(1, Mathf.Round(m.venomLeft / 10)); m.hp -= n; ui.Number(m.Head, n.ToString(), "venom"); fx.Spark(m.Chest, Hex("#7be07a"), new Fx.O { n = 4, speed = 1.2f, up = 1 }); if (m.hp <= 0) { m.venomT = 0; Kill(m, true); return; } } }
        if (m.shovedT > 0) { m.shovedT -= dt; w.Slide(ref m.pos, m.shoved * dt); } m.slowed = Mathf.Max(0, m.slowed - dt); if (m.slowed > 0 && R.value < .25f) fx.Spark(m.pos + Vector3.up * .5f, Hex("#a8e8ff"), new Fx.O { n = 1, speed = .6f, up = .6f, spread = m.size, fall = 0 }); float pace = m.slowed > 0 ? .45f : 1; p.Slow = pace;
        if (m.stun > 0) { m.stun -= dt; if (R.value < .2f) fx.Spark(m.pos + Vector3.up * m.tall, Hex("#ffe45c"), new Fx.O { n = 1, speed = 1.6f, up = .4f, fall = 0 }); m.Sync(dt); return; } if (m.shield) { m.Look(me.pos); m.Sync(dt); return; }
        float away = Unit.Flat(m.pos, m.home); if (m.foe != null && (m.foe.dead || away > m.reach + (sp.boss ? 17 : 15))) { m.foe = null; m.back = true; }
        if (m.back) { m.hp = Mathf.Min(m.max, m.hp + m.max * dt * .5f); if (away < m.reach * .7f || (m.stuck += dt) > 9) { m.back = false; m.stuck = 0; m.steps = 0; m.hp = m.max; } }
        else if (m.foe == null && sp.angry && !me.dead && hide <= 0 && far < sp.sight && started && !InTown) { m.foe = me; if (sp.boss) { p.Act("roar"); Sound.Play("roar"); ui.Banner(sp.name, sp.greets ?? ""); m.wait = 1.6f; } }
        m.next -= dt * pace; m.wait -= dt; Vector3? goal = null; float speed = sp.speed * pace; bool moving = false;
        if (m.back) goal = m.home;
        else if (m.foe != null)
        {
            var f = m.foe; float d = Unit.Flat(f.pos, m.pos), hit = sp.range + f.size * .5f;
            if (sp.boss && (m.stomp -= dt) < 0 && d < 11 && !p.Busy) { m.stomp = 7.5f; m.wait = 1.7f; var at = f.pos; fx.Warn(at, 3.6f, 1.15f, Hex("#ff3b2e")); p.Act("roar", 1.4f); Sound.Play("roar", .7f); After(1.15f, () => { if (m.dead || m.shield) return; fx.Ring(at, 5, Hex("#ff7a3c"), .5f); fx.Dust(at, 4, 14, 1.4f); fx.Scar(at, 2.8f, new Color(.08f, .06f, .05f, .6f)); fx.Spark(at + Vector3.up * .3f, Hex("#ff9d4c"), new Fx.O { n = 40, speed = 6, up = 4, size = .4f }); Sound.Play("hit"); Main.Shake(.3f); if (Unit.Flat(me.pos, at) < 3.7f) Harm(sp.atk * 1.7f, m); }); }
            else if (d > hit) { if (m.wait <= 0) goal = f.pos; }
            else if (m.next <= 0 && !p.Busy && m.wait <= 0) { m.next = sp.every; p.Act("attack"); After(p.Length("attack") * .5f, () => { if (m.dead || m.stun > 0 || m.shield || f.dead || Unit.Flat(f.pos, m.pos) >= hit + .7f) return; if (f == me) Harm(sp.atk, m); else { f.hp -= sp.atk; f.Puppet.Hurt(); } }); }
            m.Look(f.pos);
        }
        else if (m.goal != null) { goal = m.goal; speed *= .5f; m.idle += dt; if (Unit.Flat(goal.Value, m.pos) < .5f || m.idle > 7) { m.goal = null; m.idle = 0; m.wait = R.Range(2f, 8f); goal = null; } }
        else if (m.wait < 0) { float a = R.value * 6.28f, r = R.value * m.reach; m.goal = m.home + new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * r; m.idle = 0; }
        if (goal is Vector3 g && !(p.Busy && m.foe != null))
        {
            var d = g - m.pos; d.y = 0; float l = Mathf.Max(.01f, d.magnitude); m.want = Mathf.Atan2(d.x, d.z); if (w.Solid(m.pos)) m.pos += (m.home - m.pos) * dt * .3f; m.rush = Mathf.Max(.3f, m.rush + (speed * m.Facing - m.rush) * Mathf.Min(1, dt * 5)); float y = m.pos.y; moving = w.Slide(ref m.pos, d / l * Mathf.Min(l, m.rush * dt)); m.pos.y = y; if (!moving) m.goal = null;
            foreach (var o in mobs) { if (o == m || o.dead) continue; float q = Unit.Flat(o.pos, m.pos), min = o.size + m.size; if (q < min && q > .01f) { var x = m.pos + (m.pos - o.pos) * ((min - q) * .5f / q); x.y = y; if (!w.Solid(x)) m.pos = x; } }
        }
        if (!moving) m.rush = 0; p.Gaze = m.foe != null ? m.foe.Chest : far < 7 && !me.dead ? me.Chest : null; m.Sync(dt);
    }

    static readonly Vector3[] Meadow = { new(-20, 0, -6), new(24, 0, -4), new(12, 0, 6), new(-12, 0, 4) };
    /// The simulated adventurers stroll about town and pick on slimes.
    void TickBot(BotUnit b, float dt)
    {
        var p = b.Puppet; b.next -= dt; b.wait -= dt; if (b.hp <= 0 && !b.dead) { b.dead = true; b.wait = 6; p.Act("die"); } if (b.dead) { if (b.wait < 0) { b.dead = false; b.hp = b.max; b.foe = null; b.path.Clear(); p.Revive(); b.Place(w.Walks[R.Range(0, w.Walks.Length)], 0); } return; }
        bool moving = false; b.rush = Mathf.Min(4.5f * b.Facing + .1f, b.rush + 14 * dt); if (b.foe != null && (b.foe.dead || b.foe.foe == me || target == b.foe)) { if (b.foe.foe == b) b.foe.foe = null; b.foe = null; b.wait = R.Range(1f, 3f); }
        if (b.foe != null)
        {
            var m = b.foe; float d = Unit.Flat(m.pos, b.pos), range = b.weapon.range + .4f; b.Look(m.pos); if (d > range) { var way = (m.pos - b.pos) / d; way.y = 0; moving = w.Slide(ref b.pos, way * b.rush * dt); }
            else if (b.next < 0) { b.next = 1.1f; p.Strike(); m.foe ??= b; void Land() { if (m.dead) return; m.hp -= Mathf.Max(6, m.max * .05f) * R.Range(.8f, 1.4f); m.Puppet.Hurt(); fx.Spark(m.Chest, Color.white, new Fx.O { n = 5 }); if (m.hp <= 0) Kill(m, m.foe == me); } After(.2f, () => { if (!string.IsNullOrEmpty(b.weapon.shot)) fx.Shoot(b.Chest, () => m.Chest, Hex(b.weapon.shot), Land); else { fx.Slash(b.pos, b.face, Color.white, 1.3f); Land(); } }); }
        }
        else if (b.path.Count > 0) { var q = b.path[0]; float d = Unit.Flat(q, b.pos), k = b.rush * dt; b.Look(q); if (d <= k) b.path.RemoveAt(0); else { float y = b.pos.y; b.pos += (q - b.pos) / d * k; b.pos.y = y; } moving = true; if (b.path.Count == 0) b.wait = R.Range(2f, 8f); }
        else if (b.wait < 0)
        {
            b.hp = Mathf.Min(b.max, b.hp + 40); b.wait = 1; var m = mobs.Find(o => o.spec.id == Here.mobs[0] && !o.dead && o.foe == null && Unit.Flat(o.pos, b.pos) < 13); if (m != null && R.value < .8f) b.foe = m; else { var spot = R.value < .5f ? Meadow[R.Range(0, 4)] : w.Walks[R.Range(0, w.Walks.Length)]; b.path = w.Route(b.pos, spot + new Vector3(R.Range(-2f, 2f), 0, R.Range(-2f, 2f))); }
        }
        if (!moving) b.rush = 0; p.Ready = b.foe != null; p.Gaze = b.foe != null ? b.foe.Chest : Unit.Flat(b.pos, me.pos) < 4 ? me.Head : null; b.Sync(dt);
    }
}
