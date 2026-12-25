using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

/// Who a body belongs to: which model it is, whose hair and face it has, and the colours that differ from how it was modelled.
public class Guise
{
    public string model, face, hair, eyes, top, legs, scarf; public Data.Tint tint; public bool Plain => hair == null && eyes == null && top == null && scarf == null && tint == null;
    public string Key => $"{model}:{face}:{hair}{eyes}{top}{legs}{scarf}:{tint?.hue}:{tint?.sat}:{tint?.light}";
    public Guise(string model, string face = null, Data.Tint tint = null) { this.model = model; this.face = face; this.tint = tint is { light: > 0 } ? tint : null; }

    public static Guise Of(Hero s) => new(Game.Outfit(s.suit.id), s.job, Data.It(s.suit.id)?.tint);
    public static Guise Of(Data.Mob m) => new(m.rig, null, m.tint);
    /// Goldport's five were modelled one by one. Everyone else wears one of the outfits, or the clothes of someone like them.
    public static Guise Of(Data.Person p)
    {
        if (p.town == "golang") return new(p.id); var l = p.look; string face = l.hair switch { "short" => "knight", "knot" => "brawler", "tail" => "ranger", "long" => "cloth", _ => "mage" }; Guise g;
        if (!string.IsNullOrEmpty(l.suit)) { var own = Data.It("suit_" + l.suit); g = new(Game.Outfit("suit_" + l.suit), face, own?.tint); if (!string.IsNullOrEmpty(l.cape)) g.scarf = l.cape; }
        else g = new(l.hair switch { "long" => "sage", "tail" => "mira", "bob" => "repo", _ => "suit_cloth" }) { top = l.top, legs = l.legs, scarf = Data.TownOf(p.town).look.accent }; if (g.model == "suit_cloth") g.face = "knight"; g.hair = l.hairColor; g.eyes = l.eyes; return g;
    }
}

/// Gives a mesh other colours. What a corner is made of decides which of the new ones it takes; its shade stays.
/// An outfit keeps its leather, linen, metal and gold thread; only the tunic and the scarf turn into the town's colours.
public static class Dye
{
    static readonly Dictionary<string, Mesh> done = new();
    // hair, tunic, hem, trousers, linen, scarf, as unity/art/people.py has them
    static readonly Dictionary<string, string[]> Made = new()
    {
        ["sage"] = new[] { "#e6e2ea", "#4b3f86", "#d0a24a", "#38325c", "#cfc6e6", "#d8b25a" }, ["mira"] = new[] { "#b8562c", "#d9a23a", "#8a4a2c", "#6a4460", "#f0e6d2", "#4f8a78" }, ["repo"] = new[] { "#2f3553", "#3f8278", "#d8d0b8", "#3a3f5c", "#e8e2d4", "#c8643c" },
        ["suit_cloth"] = new[] { "", "#4f7f86", "#e4d3a4", "#6a5a4c", "#efe6d4", "#d08a3c" }, ["suit_knight"] = new[] { "", "#56607a", "#d8b25a", "#5a5f6c", "#c9ccd2", "#2c4aa8" }, ["suit_ranger"] = new[] { "", "#4a6a38", "#a88a4a", "#8a7450", "#d8cba8", "#7a4a2a" },
        ["suit_mage"] = new[] { "", "#5a3f8c", "#d8b25a", "#38325c", "#d4c8e8", "#c06a9c" }, ["suit_brawler"] = new[] { "", "#b85a2a", "#e6c48a", "#3a4a4e", "#e8dcc4", "#1f7f7a" }, ["suit_shadow"] = new[] { "", "#2f2f40", "#6a3aa8", "#25252f", "#4a4a5c", "#a02845" },
    };
    static readonly Dictionary<string, string> Hair = new() { ["knight"] = "#cfa264", ["brawler"] = "#40353a", ["mage"] = "#b793d6", ["shadow"] = "#464a96", ["ranger"] = "#b8562e", ["cloth"] = "#5b3a2c" };
    public static void Clear() { foreach (var m in done.Values) if (m) UnityEngine.Object.Destroy(m); done.Clear(); }

    static Vector3 Lin(Color c) => new(Mathf.Pow(c.r, 2.2f), Mathf.Pow(c.g, 2.2f), Mathf.Pow(c.b, 2.2f));
    static Color Back(Vector3 v, float a) => new(Mathf.Pow(Mathf.Clamp01(v.x), .4545f), Mathf.Pow(Mathf.Clamp01(v.y), .4545f), Mathf.Pow(Mathf.Clamp01(v.z), .4545f), a);
    static float Light(Vector3 v) => v.x * .3f + v.y * .59f + v.z * .11f;
    /// The web version's colours are toys' colours; cloth and hair in this one are calmer.
    static Vector3 Calm(string hex, float sat, float light) { Color.RGBToHSV(Data.Hex(hex), out var h, out var s, out var v); return Lin(Color.HSVToRGB(h, s * sat, v * light)); }
    static Vector3 Shift(Vector3 c, Data.Tint t)
    {
        float y = Vector3.Dot(c, new(.299f, .587f, .114f)), i = Vector3.Dot(c, new(.596f, -.274f, -.322f)), q = Vector3.Dot(c, new(.211f, -.523f, .312f)), a = -t.hue * Mathf.Deg2Rad, k = Mathf.Cos(a), s = Mathf.Sin(a), u = (k * i - s * q) * t.sat, v = (s * i + k * q) * t.sat;
        return new Vector3(y + .956f * u + .621f * v, y - .272f * u - .647f * v, y - 1.106f * u + 1.703f * v) * t.light;
    }
    static float Off(Vector3 c, Vector3 b) { float l = c.magnitude + 1e-4f, m = b.magnitude + 1e-4f, k = Mathf.Log(l / m); return (c / l - b / m).sqrMagnitude + .012f * k * k; }

    public static void Paint(Transform body, Guise g)
    {
        if (g.Plain) return; foreach (var r in body.GetComponentsInChildren<Renderer>(true))
        {
            var s = r as SkinnedMeshRenderer; var f = s ? null : r.GetComponent<MeshFilter>(); var m = s ? s.sharedMesh : f ? f.sharedMesh : null; if (!m) continue; bool look = r.name == "look"; if (g.model.StartsWith("suit_") && !look && r.name != "body") continue;
            var d = Copy(m, look, g); if (s) s.sharedMesh = d; else f.sharedMesh = d;
        }
    }
    /// One thing, such as an outfit lying on the ground.
    public static void Paint(MeshFilter f, Data.Tint t) { if (t is { light: > 0 }) f.sharedMesh = Copy(f.sharedMesh, false, new Guise("thing", null, t)); }
    static Mesh Copy(Mesh m, bool look, Guise g)
    {
        var key = m.name + m.GetEntityId() + g.Key; if (done.TryGetValue(key, out var had) && had) return had; var o = UnityEngine.Object.Instantiate(m); var c = o.colors; var made = o.uv2;
        Made.TryGetValue(g.model, out var was); var from = was?.Select(x => x == "" ? Vector3.one : Lin(Data.Hex(x))).ToArray(); bool person = was != null; string hairWas = look ? Hair[g.face] : was?[0]; Vector3 hair0 = string.IsNullOrEmpty(hairWas) ? Vector3.one : Lin(Data.Hex(hairWas)), hair1 = g.hair == null ? Vector3.one : Calm(g.hair, .78f, .86f), iris = g.eyes == null ? default : Lin(Data.Hex(g.eyes)); if (g.eyes != null) iris /= Mathf.Max(iris.x, iris.y, iris.z);
        var to = new Vector3?[6]; if (g.top != null) { to[1] = Calm(g.top, .7f, .74f); to[3] = Calm(g.legs, .8f, .9f); } if (g.scarf != null) to[5] = Calm(g.scarf, .8f, .8f);
        for (int i = 0; i < c.Length; i++)
        {
            int k = Mathf.FloorToInt(made[i].x); if (made[i].y > .5f) { if (!person && !look && g.tint != null && k != 13) c[i] = Back(Shift(Lin(c[i]), g.tint), c[i].a); continue; } var q = Lin(c[i]);
            if (k == 5 && (person || look)) { if (g.hair != null) q = hair1 * Mathf.Min(1.5f, Light(q) / Light(hair0)); else continue; }
            else if (k == 13) { float top = Mathf.Max(q.x, q.y, q.z), low = Mathf.Min(q.x, q.y, q.z); if (g.eyes == null || top < .02f || top - low < top * .3f) continue; q = iris * top; }
            else if (k == 1) continue;
            else if (look || person && k == 4) { if (!look || g.scarf == null || k != 2) continue; q = to[5].Value * Mathf.Min(1.4f, Light(q) * 5); }
            else
            {
                if (person && (k != 2 || g.Plain)) continue; if (person) { int best = 1; float d = 9; for (int j = 1; j < 6; j++) { float e = Off(q, from[j]); if (e < d) { d = e; best = j; } } if (to[best] is Vector3 n) { c[i] = Back(n * Mathf.Min(1.5f, q.magnitude / from[best].magnitude), c[i].a); continue; } if (best != 1 && (best != 5 || g.model == "suit_ranger")) continue; }
                if (g.tint == null) continue; q = Shift(q, g.tint);
            }
            c[i] = Back(q, c[i].a);
        }
        o.colors = c; o.name = m.name; return done[key] = o;
    }
}
