using System.Collections.Generic;
using UnityEngine;

/// Anyone who stands on the ground: the hero, monsters, townspeople and the simulated adventurers.
public class Unit
{
    public enum Kind { Me, Mob, Bot, Npc }
    public readonly Kind kind; public string name; public Puppet Puppet; public Vector3 pos; public float face, want, hp = 1, max = 1, tall = 1.5f, size = .5f; public bool dead; float turning; Vector3 from;
    public Unit(Kind kind, string name, Puppet p) { this.kind = kind; this.name = name; Puppet = p; }
    public void Place(Vector3 p, float turn) { pos = World.It.On(p); face = want = turn; Sync(1); }
    public void Look(Vector3 at) { if ((at - pos).sqrMagnitude > .0001f) want = Mathf.Atan2(at.x - pos.x, at.z - pos.z); }
    public static float Flat(Vector3 a, Vector3 b) => new Vector2(a.x - b.x, a.z - b.z).magnitude;
    public static float Wrap(float a) => Mathf.Atan2(Mathf.Sin(a), Mathf.Cos(a));
    /// Turns towards where it wants to face, stands on the ground, and tells the body how fast all that went.
    public void Sync(float dt)
    {
        if (dt >= 1) { face = want; turning = 0; from = pos; Puppet.Pace = Puppet.Spin = 0; }
        else if (dt > 0)
        {
            float k = tall > 2.6f ? 70 : 230, c = 2 * Mathf.Sqrt(k), h = dt / 3; for (int i = 0; i < 3; i++) { turning += (Wrap(want - face) * k - turning * c) * h; face += turning * h; }
            float v = Mathf.Min(9, Flat(pos, from) / dt); Puppet.Pace += (v - Puppet.Pace) * Mathf.Min(1, dt * 16); Puppet.Spin = turning; from = pos;
        }
        float y = World.It.Height(pos.x, pos.z); pos.y = dt >= 1 ? y : pos.y + (y - pos.y) * Mathf.Min(1, dt * 18); Puppet.transform.SetPositionAndRotation(pos, Quaternion.Euler(0, face * Mathf.Rad2Deg, 0));
    }
    public Vector3 Head => pos + Vector3.up * tall; public Vector3 Chest => pos + Vector3.up * tall * .55f; public float Facing => Mathf.Max(.2f, Mathf.Cos(want - face));
}
public class MobUnit : Unit
{
    public readonly Data.Mob spec; public readonly Vector3 home; public readonly float reach; public Unit foe; public float wait = Random.value * 4, next, gone, stuck, stun, stomp = 6, slowed, venomT, venomLeft, venomNext, shovedT;  public Vector3 shoved; public float rush, idle; public Vector3? goal; public bool back, shield; public int steps;
    public MobUnit(Data.Mob s, Data.Den d) : base(Kind.Mob, s.name, Puppet.Make(Guise.Of(s), s.scale, false)) { spec = s; home = new(d.x, 0, -d.z); reach = d.r; tall = s.tall; size = s.size; hp = max = s.hp; }
}
public class BotUnit : Unit { public List<Vector3> path = new(); public float wait = Random.value * 6, next, rush; public MobUnit foe; public Data.Item weapon; public BotUnit(string n, Puppet p) : base(Kind.Bot, n, p) { } }
public class NpcUnit : Unit { public readonly Data.Person who; public bool hailed; public NpcUnit(Data.Person w, Puppet p) : base(Kind.Npc, w.name, p) { who = w; } }
public class Drop { public Data.Stack item; public int gold; public Transform shape; public Vector3 from, pos; public float t; }
