using System.Collections.Generic;
using System.Linq;
using UnityEngine;

/// A body that moves: standing, walking and running are mixed by speed, single movements lie on top, the head follows whoever matters.
public class Puppet : MonoBehaviour
{
    static readonly Dictionary<string, (float len, float most)> Stride = new() { ["slime"] = (1.3f, 1.7f), ["raptor"] = (1.56f, 2.6f), ["tyrant"] = (2.44f, 1.35f), ["server"] = (1.1f, 1.5f), ["crab"] = (1.1f, 2.4f), ["wisp"] = (2.4f, 1.2f), ["shroom"] = (.8f, 2.4f), ["serpent"] = (1.5f, 1.8f), ["drone"] = (2.4f, 1.6f), ["mammoth"] = (.95f, 1.35f), ["dragon"] = (1.6f, 1.15f), ["glitch"] = (2.2f, 1.4f), ["bug"] = (.95f, 2.6f), ["chat"] = (1.1f, 2.4f), ["popup"] = (2.2f, 1.4f), ["virus"] = (1.7f, 2f), ["bot"] = (.95f, 1.6f) };
    static readonly string[] Whole = { "die", "spin", "roar", "cheer" }, Rests = { "idle", "guard", "box", "look", "stretch" };
    const float WalkStep = .453f, RunStep = 1.79f;
    class Shot { public string name; public float w, legs, long_, speed, t; public bool gone; }

    Transform body, head, turnT; Animation anim; public Guise Who { get; private set; } string Kind => Who.model; bool person; float scale = 1;
    Quaternion rest; readonly Dictionary<string, float> mix = new(); readonly List<Shot> shots = new(); readonly List<Renderer> skins = new(); Material mat;
    string stance = "guard", at = "idle"; string[] moves = { "attack", "attack2" }; bool other;
    public float Pace, Spin, Slow = 1; public bool Ready, Stepped; public Vector3? Gaze; float phase, bored, lean, leanV, bank, was, yaw, nod, flash;

    public static Puppet Make(Guise who, float scale, bool person)
    {
        var p = new GameObject(who.model).AddComponent<Puppet>(); p.scale = scale; p.person = person; p.phase = Random.value; p.bored = 4 + Random.value * 10; p.turnT = new GameObject("turn").transform; p.turnT.SetParent(p.transform, false); p.transform.localScale = Vector3.one * scale; p.Body(who); return p;
    }
    /// Another body in the same place, such as when the hero changes clothes.
    public void Body(Guise who)
    {
        var model = who.model;
        if (body) { Destroy(body.gameObject); if (mat) Destroy(mat); } Who = who; name = model; skins.Clear(); mix.Clear(); shots.Clear();
        body = Instantiate(Files.Model(model), turnT, false).transform; rest = body.localRotation; Face(body, who.face); Dye.Paint(body, who); if (!body.TryGetComponent(out anim)) anim = body.gameObject.AddComponent<Animation>(); anim.playAutomatically = false; anim.Stop(); anim.cullingType = AnimationCullingType.AlwaysAnimate;
        mat = new Material(Resources.Load<Material>("Materials/body")); foreach (var r in body.GetComponentsInChildren<Renderer>()) Skin(r);
        var all = body.GetComponentsInChildren<Transform>(); head = all.FirstOrDefault(t => t.name == "head"); var clips = Files.Clips(model); var spine = all.FirstOrDefault(t => t.name == "spine");
        foreach (var c in clips)
        {
            if (!anim.GetClip(c.name)) anim.AddClip(c, c.name); var a = anim[c.name]; if (a == null) continue; a.layer = 0; a.enabled = false; a.weight = 0;
            if (person && spine) { anim.AddClip(c, c.name + "_low"); var b = anim[c.name + "_low"]; b.layer = 0; b.enabled = false; b.weight = 0; a.AddMixingTransform(spine, true); foreach (var t in all) if (t.name is "root" or "hips") b.AddMixingTransform(t, false); else if (t.name is "legL" or "legR") b.AddMixingTransform(t, true); }
        }
        foreach (var n in Rests.Concat(new[] { "walk", "run" })) if (anim[n] != null) { mix[n] = n == "idle" ? 1 : 0; Each(n, (a, _) => { a.enabled = true; a.wrapMode = WrapMode.Loop; a.speed = n is "walk" or "run" ? 0 : n == "idle" ? Random.Range(.9f, 1.1f) : 1; a.normalizedTime = Random.value; }); }
        at = "idle"; Apply(0);
    }
    /// Hair, brows and eyes are a file of their own that moves with the bones of any outfit.
    public static void Face(Transform body, string look)
    {
        if (!string.IsNullOrEmpty(look)) Bind(body, Files.Model("look_" + look).GetComponentInChildren<SkinnedMeshRenderer>(), "look");
    }
    /// What only the other nine towns forge is a file of its own too; a body takes a weapon from it when it needs one.
    public static Renderer Arm(Transform body, string weapon)
    {
        var from = Files.Model("arms").GetComponentsInChildren<SkinnedMeshRenderer>().FirstOrDefault(r => r.name == weapon); return from && body.GetComponentsInChildren<Transform>().Any(t => t.name == "handR") ? Bind(body, from, weapon) : null;
    }
    static SkinnedMeshRenderer Bind(Transform body, SkinnedMeshRenderer from, string name)
    {
        var bones = body.GetComponentsInChildren<Transform>().GroupBy(t => t.name).ToDictionary(g => g.Key, g => g.First()); var like = body.GetComponentsInChildren<SkinnedMeshRenderer>().First(r => r.name == "body");
        var o = new GameObject(name).AddComponent<SkinnedMeshRenderer>(); o.transform.SetParent(like.transform.parent, false); o.transform.SetLocalPositionAndRotation(like.transform.localPosition, like.transform.localRotation); o.transform.localScale = like.transform.localScale; o.sharedMesh = from.sharedMesh; o.bones = from.bones.Select(b => bones[b.name]).ToArray(); o.rootBone = bones[from.rootBone.name]; o.localBounds = from.localBounds; return o;
    }
    void Skin(Renderer r) { r.sharedMaterial = mat; skins.Add(r); if (r is SkinnedMeshRenderer s) { s.updateWhenOffscreen = false; var b = s.localBounds; b.Expand(b.size.magnitude * .35f); s.localBounds = b; s.quality = SkinQuality.Bone4; } }
    /// Half there, for someone who does not want to be seen.
    public void Ghost(bool on) { if (mat) mat.SetFloat("_Fade", on ? .4f : 1); }
    void Each(string n, System.Action<AnimationState, bool> f) { var a = anim[n]; if (a != null) f(a, false); var b = person ? anim[n + "_low"] : null; if (b != null) f(b, true); }

    /// Which of the things that are part of the body is seen in its hand, and how it is used.
    public void Hold(string item)
    {
        var kind = (item ?? "fist").Split('_')[0]; stance = kind == "fist" ? "box" : "guard"; moves = kind switch { "dagger" => new[] { "attack", "stab2" }, "fist" => new[] { "jab", "jab2" }, "bow" => new[] { "shoot", "shoot" }, "staff" => new[] { "zap", "zap" }, _ => new[] { "attack", "attack2" } };
        string mesh = item switch { "sword_iron" or "sword_new" => "sword", "bow_new" => "bow", "staff_new" => "staff_star", "dagger_diff" or "dagger_new" => "dagger", "fist_test" or "fist_new" => "fist", _ => item }; if (mesh != null && Data.It(item)?.Weapon == true && skins.All(r => r.name != mesh) && Arm(body, mesh) is { } more) Skin(more); foreach (var r in skins) if (r.name is not ("body" or "tool" or "look")) r.enabled = r.name == mesh;
    }
    public bool Busy => shots.Any(s => !s.gone);
    public float Length(string n) { var a = anim[n]; return a == null ? 0 : a.length; }
    public void Act(string n, float speed = 1)
    {
        if (anim[n] == null) return; foreach (var s in shots) s.gone = true; shots.RemoveAll(s => s.name == n); Each(n, (a, _) => { a.enabled = true; a.wrapMode = WrapMode.ClampForever; a.time = 0; a.speed = speed; a.weight = 0; }); shots.Add(new Shot { name = n, long_ = anim[n].length, speed = speed });
    }
    public void Strike(float speed = 1) { other = !other; Act(person ? moves[other ? 1 : 0] : "attack", speed); }
    public void Revive() { foreach (var s in shots) Each(s.name, (a, _) => { a.enabled = false; a.weight = 0; }); shots.Clear(); Pace = Spin = was = 0; }
    public void Hurt() => flash = 1;
    /// Hidden when far away. The engine forgets what was playing meanwhile, so it is started again.
    public void Seen(bool on)
    {
        if (gameObject.activeSelf == on) return; gameObject.SetActive(on); if (!on) return;
        foreach (var n in mix.Keys) Each(n, (a, _) => { a.enabled = true; a.wrapMode = WrapMode.Loop; }); foreach (var q in shots) Each(q.name, (a, _) => { a.enabled = true; a.wrapMode = WrapMode.ClampForever; a.time = Mathf.Min(q.t, a.length); });
    }
    public bool Frozen => gameObject.activeSelf && anim["idle"] != null && !anim["idle"].enabled;

    static float Smooth(float v, float a, float b) { v = Mathf.Clamp01((v - a) / (b - a)); return v * v * (3 - 2 * v); }
    static float Near(float from, float to, float k) => from + (to - from) * Mathf.Min(1, k);
    float low = 1, up = 1, go;
    /// Before the engine moves the bones: how much of each movement there is.
    public void Tick(float dt)
    {
        dt *= Slow; if (dt <= 0 || !gameObject.activeSelf) return; float v = Pace / (person ? 1 : scale), fast = person ? Smooth(v, 1.3f, 3.2f) : 0; go = person ? Smooth(v, .12f, .7f) : Smooth(v, .08f, .5f); var (len, most) = Stride.TryGetValue(Kind, out var q) ? q : (1, 2);
        float turns = person ? Mathf.Clamp(v / WalkStep, .9f, 2.3f) * (1 - fast) + Mathf.Clamp(v / RunStep, 1.7f, 3.1f) * fast : Mathf.Clamp(v / len, .45f, most), before = phase; if (go > .02f) { phase = (phase + dt * turns) % 1; if (Mathf.Floor(before * 2) != Mathf.Floor(phase * 2)) Stepped = true; }
        if (person)
        {
            if (go > .1f || Ready || Busy) { at = Ready ? stance : "idle"; bored = 5 + Random.value * 12; } else if (at is "guard" or "box") at = "idle";
            else if ((bored -= dt) < 0) { if (at == "idle") { at = Random.value < .7f ? "look" : "stretch"; if (anim[at] == null) at = "idle"; else { Each(at, (a, _) => a.time = 0); bored = anim[at].length - .3f; } } else { at = "idle"; bored = 7 + Random.value * 14; } }
            if (!mix.ContainsKey(at)) at = mix.ContainsKey("guard") && Ready ? "guard" : "idle";
        }
        foreach (var n in Rests) if (mix.ContainsKey(n)) mix[n] = Near(mix[n], n == at ? 1 : 0, dt * 7);
        up = low = 1;
        for (int i = shots.Count - 1; i >= 0; i--)
        {
            var s = shots[i]; s.t += dt * s.speed; float left = (s.long_ - s.t) / Mathf.Max(.1f, s.speed); bool last = s.name == "die"; if (!last && left < .02f || go > .3f && s.name is "cheer" or "wave" && go > .3f) s.gone = true;
            float want = s.gone || !last && left < .18f ? 0 : 1; s.w += Mathf.Clamp(want - s.w, -dt / (s.gone ? .1f : .18f), dt / .07f); s.legs = Near(s.legs, Whole.Contains(s.name) ? 1 : 1 - go, dt * 14); float a = s.w * up, b = s.w * (person ? s.legs : 1) * low; up -= a; low -= b;
            Each(s.name, (x, legs) => { x.weight = legs ? b : a; x.speed = s.speed * Slow; }); if (s.gone && s.w <= 0) { Each(s.name, (x, _) => { x.enabled = false; x.weight = 0; }); shots.RemoveAt(i); }
        }
        Apply(fast);
        float push = (v - was) / dt; was = v; float h = Mathf.Min(dt, .033f); leanV += ((Mathf.Clamp(push * .011f, -.2f, .16f) * low - lean) * 130 - leanV * 15) * h; lean += leanV * h; bank = Near(bank, Mathf.Clamp(-Spin * v * (person ? .011f : .014f), -.2f, .2f) * low, dt * 8); turnT.localRotation = Quaternion.Euler(lean * Mathf.Rad2Deg, 0, bank * Mathf.Rad2Deg);
        if (flash > 0) { flash = Mathf.Max(0, flash - dt * 6); mat.SetColor("_Flash", new Color(1, .82f, .74f, flash * .45f)); }
    }
    void Apply(float fast)
    {
        float still = 0; foreach (var n in Rests) if (mix.TryGetValue(n, out var m)) still += m; if (still <= 0) still = 1;
        foreach (var n in mix.Keys) { float k = n == "walk" ? go * (1 - fast) : n == "run" ? go * fast : (1 - go) * mix[n] / still; if (!person && n == "walk") k = go; bool gait = n is "walk" or "run"; Each(n, (a, legs) => { a.weight = k * (legs ? low : up); if (!person) a.weight = k * up; if (gait) a.normalizedTime = phase; else a.speed = Slow; }); }
    }
    /// After the engine has moved the bones: eyes on whoever matters.
    public void Late(float dt)
    {
        if (!head || !gameObject.activeSelf) return; float y = 0, n = 0;
        if (Gaze is Vector3 g) { var d = g - transform.position; float w = Mathf.DeltaAngle(transform.eulerAngles.y, Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg); if (Mathf.Abs(w) < 109) { y = Mathf.Clamp(w, -54, 54); n = Mathf.Clamp(-Mathf.Atan2(d.y - (person ? 1.02f * scale : 1.2f * scale), new Vector2(d.x, d.z).magnitude + .5f) * Mathf.Rad2Deg, -22, 22); } }
        yaw = Near(yaw, y, dt * 5); nod = Near(nod, n, dt * 5); head.rotation = Quaternion.AngleAxis(yaw * up, Vector3.up) * Quaternion.AngleAxis(nod * up, transform.right) * head.rotation;
    }
    void OnDestroy() { if (mat) Destroy(mat); }
}
