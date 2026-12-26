using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

/// Sparks, rings, trails and other light, and the numbers that jump out of whoever is hit.
public class Fx : MonoBehaviour
{
    public static Fx It; ParticleSystem dots, puffs, stars; Material glow, veil, dome, column; Mesh ball, tube;
    class Live { public float t, len; public Action<float, float> step; public Action end; }
    readonly List<Live> live = new();
    public static Fx Make()
    {
        It = new GameObject("Fx").AddComponent<Fx>(); var f = It; Material M(string n) => Resources.Load<Material>("Materials/" + n); f.glow = M("glow"); f.veil = M("veil"); f.dome = M("dome"); f.column = M("column");
        ParticleSystem Many(string name, string mat, int most, AnimationCurve grow, bool own)
        {
            var go = new GameObject(name); go.transform.SetParent(f.transform); var q = go.AddComponent<ParticleSystem>(); var m = q.main; m.simulationSpace = ParticleSystemSimulationSpace.World; m.maxParticles = most; m.playOnAwake = false; m.loop = false; m.startSpeed = 0; var e = q.emission; e.enabled = false; var s = q.shape; s.enabled = false; var size = q.sizeOverLifetime; size.enabled = true; size.size = new ParticleSystem.MinMaxCurve(1, grow);
            var r = go.GetComponent<ParticleSystemRenderer>(); r.sharedMaterial = M(mat); r.shadowCastingMode = ShadowCastingMode.Off; r.maxParticleSize = 3; if (own) r.SetActiveVertexStreams(new List<ParticleSystemVertexStream> { ParticleSystemVertexStream.Position, ParticleSystemVertexStream.Color, ParticleSystemVertexStream.UV, ParticleSystemVertexStream.StableRandomX, ParticleSystemVertexStream.AgePercent }); return q;
        }
        f.dots = Many("Sparks", "spark", 1500, new AnimationCurve(new Keyframe(0, 1), new Keyframe(.6f, .7f), new Keyframe(1, 0)), false); var d = f.dots.GetComponent<ParticleSystemRenderer>(); d.sortingFudge = -5; d.renderMode = ParticleSystemRenderMode.Stretch; d.lengthScale = 1; d.velocityScale = .045f; var drag = f.dots.limitVelocityOverLifetime; drag.enabled = true; drag.drag = 1.6f; drag.limit = 100;
        f.puffs = Many("Puffs", "puff", 260, new AnimationCurve(new Keyframe(0, .45f), new Keyframe(.3f, .85f), new Keyframe(1, 1.25f)), true); f.puffs.GetComponent<ParticleSystemRenderer>().sortingFudge = 5; f.stars = Many("Flashes", "flash", 60, new AnimationCurve(new Keyframe(0, .5f), new Keyframe(.25f, 1), new Keyframe(1, .75f)), true); f.stars.GetComponent<ParticleSystemRenderer>().sortingFudge = -10;
        f.ball = Round(28, 16); f.tube = Tube(); return f;
    }
    public class O { public int n = 10; public float speed = 3, up = 1.5f, size = .22f, life = .55f, fall = 6, spread = .1f; }
    static readonly O Plain = new();
    /// Fall is worked in as a single gravity per burst: light sparks float, others drop.
    public void Spark(Vector3 p, Color c, O o = null)
    {
        o ??= Plain; var m = dots.main; c = Bright(c, 1.7f);
        for (int i = 0; i < o.n; i++)
        {
            var d = UnityEngine.Random.onUnitSphere * o.speed * UnityEngine.Random.Range(.4f, 1.2f); d.y = d.y * .7f + o.up - o.fall * o.life * .35f;
            dots.Emit(new ParticleSystem.EmitParams { position = p + UnityEngine.Random.insideUnitSphere * o.spread, velocity = d, startColor = c, startSize = o.size * UnityEngine.Random.Range(.6f, 1.4f), startLifetime = o.life * UnityEngine.Random.Range(.6f, 1.3f) }, 1);
        }
    }
    static Color Bright(Color c, float k) { c = Rich(c); return new(Mathf.Min(1, c.r * k), Mathf.Min(1, c.g * k), Mathf.Min(1, c.b * k), 1); }
    /// Light adds up to white quickly, so pale colours are made fuller first.
    static Color Rich(Color c) { float m = Mathf.Max(.01f, c.r, c.g, c.b); return new(m * Mathf.Pow(c.r / m, 1.9f), m * Mathf.Pow(c.g / m, 1.9f), m * Mathf.Pow(c.b / m, 1.9f), c.a); }
    void Run(float len, Action<float, float> step, Action end = null) => live.Add(new Live { len = len, step = step, end = end });
    (Transform t, Material m) Show(Mesh mesh, Material mat, Color c, float power = 1.8f, float shape = -1) { if (mat == glow) c = Rich(c); var g = new GameObject("light"); g.transform.SetParent(transform); g.AddComponent<MeshFilter>().sharedMesh = mesh; var r = g.AddComponent<MeshRenderer>(); r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; var m = r.material = new Material(mat); m.color = new Color(c.r * power, c.g * power, c.b * power, c.a); if (shape >= 0) m.SetFloat(Kind, shape); return (g.transform, m); }
    void Gone(Transform t, Material m, Mesh own = null) { Destroy(t.gameObject); Destroy(m); if (own) Destroy(own); }
    static readonly int Kind = Shader.PropertyToID("_Shape"), Age = Shader.PropertyToID("_Age"), FlareAt = Shader.PropertyToID("_FlareAt"), FlareIs = Shader.PropertyToID("_FlareIs"), Flares = Shader.PropertyToID("_Flares");

    /// A short light that falls on the ground and on everyone near it. The four strongest are drawn.
    class Lamp { public Func<Vector3> at; public Color c; public float reach, len, t, now; }
    readonly List<Lamp> lamps = new(); readonly Vector4[] lampAt = new Vector4[4], lampIs = new Vector4[4];
    public void Lit(Func<Vector3> at, Color c, float reach = 5, float len = .4f, float power = 2) { c = Rich(c) * power; lamps.Add(new Lamp { at = at, c = c, reach = reach, len = len }); }
    public void Lit(Vector3 at, Color c, float reach = 5, float len = .4f, float power = 2) => Lit(() => at, c, reach, len, power);
    void Shine(float dt)
    {
        for (int i = lamps.Count - 1; i >= 0; i--) { var l = lamps[i]; l.t += dt; float k = l.t / l.len; if (k >= 1) { lamps.RemoveAt(i); continue; } l.now = Mathf.Min(1, k * 12) * (1 - k) * (1 - k); }
        lamps.Sort((a, b) => (b.now * b.c.maxColorComponent).CompareTo(a.now * a.c.maxColorComponent)); for (int i = 0; i < 4; i++) { if (i >= lamps.Count) { lampAt[i] = lampIs[i] = Vector4.zero; continue; } var l = lamps[i]; var p = l.at(); lampAt[i] = new(p.x, p.y, p.z, 1 / (l.reach * l.reach)); lampIs[i] = l.c * l.now; }
        Shader.SetGlobalVectorArray(FlareAt, lampAt); Shader.SetGlobalVectorArray(FlareIs, lampIs); Shader.SetGlobalFloat(Flares, lamps.Count);
    }
    void OnDestroy() => Shader.SetGlobalFloat(Flares, 0);

    /// A burst of light where something lands.
    public void Flash(Vector3 p, Color c, float size = 1.4f, float len = .16f) => stars.Emit(new ParticleSystem.EmitParams { position = p, startColor = Bright(c, 1.6f), startSize = size, startLifetime = len, velocity = Vector3.zero }, 1);
    /// Fire, or smoke when solid is 1.
    public void Cloud(Vector3 p, Color c, float solid, int n = 6, float size = 1, float speed = 1, float up = .6f, float len = .8f, float spread = .3f)
    {
        c = solid < .5f ? Rich(c) * .85f : c; c.a = solid; for (int i = 0; i < n; i++) { var d = UnityEngine.Random.insideUnitSphere * speed; d.y = Mathf.Abs(d.y) * .4f + up; puffs.Emit(new ParticleSystem.EmitParams { position = p + UnityEngine.Random.insideUnitSphere * spread, velocity = d, startColor = c, startSize = size * UnityEngine.Random.Range(.7f, 1.3f), startLifetime = len * UnityEngine.Random.Range(.7f, 1.2f), rotation = UnityEngine.Random.Range(-50f, 50f) }, 1); }
    }
    /// Dust that rolls outwards along the ground.
    public void Dust(Vector3 p, float r, int n = 12, float size = 1.1f) { var c = Earth; for (int i = 0; i < n; i++) { float a = (i + UnityEngine.Random.value) * Mathf.PI * 2 / n; var d = new Vector3(Mathf.Sin(a), 0, Mathf.Cos(a)); var q = World.It.On(p + d * r * .35f) + Vector3.up * .25f; c.a = 1; puffs.Emit(new ParticleSystem.EmitParams { position = q, velocity = d * r * UnityEngine.Random.Range(.6f, 1.1f) + Vector3.up * .35f, startColor = c, startSize = size * UnityEngine.Random.Range(.7f, 1.3f), startLifetime = UnityEngine.Random.Range(.6f, 1.05f), rotation = UnityEngine.Random.Range(-50f, 50f) }, 1); } }
    static Color Earth => Data.Zone.id == "vb" ? new Color(.86f, .9f, .96f) : new Color(.62f, .53f, .41f);

    static void Alpha(Material m, float a) { var c = m.color; c.a = a; m.color = c; }

    /// A band on the ground that follows its rise and fall.
    class Band
    {
        public readonly Mesh mesh = new(); readonly Vector3[] v; const int N = 56; readonly Vector3 at;
        readonly int M; public Band(Vector3 at, int steps = 3) { this.at = at; M = steps; v = new Vector3[(N + 1) * M]; var c = new Color[v.Length]; var u = new Vector2[v.Length]; var t = new List<int>(); for (int i = 0; i <= N; i++) for (int j = 0; j < M; j++) { int k = i * M + j; c[k] = Color.white; u[k] = new(i / (float)N, j / (M - 1f)); if (i < N && j < M - 1) t.AddRange(new[] { k, k + M, k + 1, k + 1, k + M, k + M + 1 }); } mesh.vertices = v; mesh.colors = c; mesh.uv = u; mesh.triangles = t.ToArray(); mesh.MarkDynamic(); }
        public void Set(float a, float b, float up = .07f) { for (int i = 0; i <= N; i++) { float q = i * Mathf.PI * 2 / N, s = Mathf.Sin(q), c = Mathf.Cos(q); for (int j = 0; j < M; j++) { float r = Mathf.Lerp(a, b, j / (M - 1f)), x = at.x + s * r, z = at.z + c * r; v[i * M + j] = new(x, World.It.Height(x, z) + up, z); } } mesh.vertices = v; mesh.RecalculateBounds(); }
    }
    public void Ring(Vector3 p, float r, Color c, float len = .5f) { var b = new Band(p, 5); var (t, m) = Show(b.mesh, glow, c, 1.9f, 4); b.Set(0, .2f, .1f); Run(len, (k, _) => { float q = .2f + r * (1 - (1 - k) * (1 - k) * (1 - k)); b.Set(q * .3f, q, .1f); Alpha(m, (1 - k) * (1 - k * .4f)); }, () => Gone(t, m, b.mesh)); if (r > 2) Lit(p + Vector3.up * .8f, c, r * 1.3f, len, 1.6f); }
    /// Signs that light up on the ground where something is being called.
    public void Circle(Vector3 p, float r, Color c, float len = 1) { var b = new Band(p, 8); var (t, m) = Show(b.mesh, glow, c, 2, 5); b.Set(0, r, .11f); Alpha(m, 0); Run(len, (k, _) => { float open = Mathf.Min(1, k * len / .22f); b.Set(0, r * (.55f + .45f * (1 - (1 - open) * (1 - open))), .11f); Alpha(m, Mathf.Min(1, open * 1.3f) * Mathf.Min(1, (1 - k) * 3)); }, () => Gone(t, m, b.mesh)); Lit(p + Vector3.up * .6f, c, r * 1.8f, len * 1.2f, 1.1f); }
    /// Burnt, frozen or cracked ground that fades.
    public void Scar(Vector3 p, float r, Color c, float len = 2.6f) { var b = new Band(p, 6); var (t, m) = Show(b.mesh, veil, c, 1, 12); b.Set(0, r, .06f); Run(len, (k, _) => { m.SetFloat(Age, k); Alpha(m, c.a); }, () => Gone(t, m, b.mesh)); }
    /// A circle that fills up before a heavy blow lands.
    public void Warn(Vector3 p, float r, float len, Color c)
    {
        var a = new Band(p); var b = new Band(p); var (ta, ma) = Show(a.mesh, veil, c, 1.3f); var (tb, mb) = Show(b.mesh, veil, c, 1.1f); a.Set(r * .95f, r, .09f); Alpha(ma, .9f); Alpha(mb, .32f); Run(len, (k, _) => b.Set(0, r * Mathf.Max(.02f, k)), () => { Gone(ta, ma, a.mesh); Gone(tb, mb, b.mesh); });
    }
    /// The mark under whoever is chosen.
    Band mark; Transform markT; Material markM;
    public void Mark(Unit u) { if (markT) { Destroy(markT.gameObject); Destroy(markM); Destroy(mark.mesh); markT = null; } if (u == null || !u.Puppet) return; mark = new Band(u.pos); (markT, markM) = Show(mark.mesh, veil, u.kind == Unit.Kind.Mob ? new Color(1, .3f, .2f, .85f) : new Color(.5f, .8f, 1, .8f), 1.2f); float r = u.size * 1.3f * (1 + Mathf.Sin(Time.time * 5) * .04f); mark.Set(r * .88f, r); }

    /// The bright trail of a swing.
    public void Slash(Vector3 at, float face, Color c, float r = 1.5f, float len = .24f)
    {
        const int n = 36, w = 5; var v = new Vector3[(n + 1) * w]; var k0 = new Color[v.Length]; var u = new Vector2[v.Length]; var tr = new List<int>(); const float span = 2.9f;
        for (int i = 0; i <= n; i++) { float x = i / (float)n, a = (.5f - x) * span, bow = Mathf.Sin(x * Mathf.PI); for (int j = 0; j < w; j++) { float y = j / (w - 1f), q = r * (1 - (1 - y) * (.2f + .4f * bow)); v[i * w + j] = new(Mathf.Sin(a) * q, (1 - y) * .05f, Mathf.Cos(a) * q); k0[i * w + j] = Color.white; u[i * w + j] = new(x, y); if (i < n && j < w - 1) { int k = i * w + j; tr.AddRange(new[] { k, k + w, k + 1, k + 1, k + w, k + w + 1 }); } } }
        var mesh = new Mesh { vertices = v, colors = k0, uv = u, triangles = tr.ToArray() }; var (t, m) = Show(mesh, glow, c, 2.1f, 6); t.position = at + Vector3.up * .74f; float lean = UnityEngine.Random.Range(-16f, 10f); Run(len * 1.35f, (k, _) => { float s = 1 - (1 - k) * (1 - k) * (1 - k); t.rotation = Quaternion.Euler(0, face * Mathf.Rad2Deg + 46 - s * 92, 0) * Quaternion.Euler(12, 0, lean); t.localScale = Vector3.one * (.92f + .12f * s); m.SetFloat(Age, k); Alpha(m, 1); }, () => Gone(t, m, mesh));
        var ahead = at + new Vector3(Mathf.Sin(face), .5f, Mathf.Cos(face)) * r * .8f; if (r > 1.8f) { Lit(ahead, c, r * 1.8f, len * 1.6f, 1.5f); Spark(ahead + Vector3.up * .3f, c, new O { n = 7, speed = r * 1.6f, up = .6f, size = .12f, life = .35f, spread = r * .4f, fall = 2 }); }
    }
    public void Beam(Vector3 p, Color c, float r = .9f, float len = 1.1f)
    {
        var (t, m) = Show(tube, column, Rich(c), 1.35f); var (t2, m2) = Show(tube, column, Rich(c), 1.3f); t.position = t2.position = World.It.On(p); Circle(p, r * 1.5f, c, len); Lit(p + Vector3.up, c, r * 4, len, 1.5f);
        Run(len, (k, _) => { float a = Mathf.Sin(Mathf.Min(1, k * 5) * Mathf.PI / 2) * (1 - k); Alpha(m, a * .62f); Alpha(m2, a * .45f); t.localScale = new(r * (1 + k * .25f), 4.2f, r * (1 + k * .25f)); t2.localScale = new(r * .5f * (1 - k * .5f), 6, r * .5f * (1 - k * .5f)); for (int i = 0; i < 2; i++) { float q = k * 9 + i * Mathf.PI, y = k * 2.6f; if (k < .75f) Spark(p + new Vector3(Mathf.Sin(q) * r, .15f + y, Mathf.Cos(q) * r), c, new O { n = 1, speed = .12f, up = .5f, fall = 0, life = .6f, size = .26f, spread = .02f }); } if (UnityEngine.Random.value < .5f) Spark(p + new Vector3(UnityEngine.Random.Range(-r, r), .2f, UnityEngine.Random.Range(-r, r)), c, new O { n = 1, speed = .2f, up = 3.2f, fall = 0, life = .8f, size = .15f }); }, () => { Gone(t, m); Gone(t2, m2); });
    }
    /// A shield around someone, for as long as it holds.
    public Transform Dome(Func<Vector3> at, Color c, Func<bool> on, float r = 1.05f)
    {
        var (t, m) = Show(ball, dome, c, 1.7f); Lit(at(), c, r * 3, .6f, 1.4f); float a = 0; Action<float, float> step = (_, dt) => { t.position = at(); t.Rotate(0, dt * 40, 0); t.localScale = Vector3.one * r * (1 + Mathf.Sin(Time.time * 5) * .015f); a += ((on() ? 1 : 0) - a) * Mathf.Min(1, dt * 9); Alpha(m, a); }; Action again = null; again = () => { if (on() || a > .03f) Run(.5f, step, again); else Gone(t, m); }; step(0, 0); again(); return t;
    }
    /// A streak of light behind something that flies.
    TrailRenderer Tail(Transform t, Color c, float wide, float len) { var g = new GameObject("tail"); g.transform.SetParent(t, false); var r = g.AddComponent<TrailRenderer>(); var m = new Material(glow); m.SetFloat(Kind, 10); c = Rich(c); m.color = new(c.r * 2, c.g * 2, c.b * 2, 1); r.sharedMaterial = m; r.time = len; r.widthMultiplier = wide; r.widthCurve = new AnimationCurve(new Keyframe(0, 1), new Keyframe(1, .15f)); r.minVertexDistance = .05f; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; r.generateLightingData = false; return r; }
    /// Lets the streak fade where it is when what drew it has gone.
    void Loose(TrailRenderer r) { if (!r) return; r.transform.SetParent(transform, true); r.emitting = false; var m = r.sharedMaterial; Run(r.time + .05f, (_, _) => { }, () => { Destroy(m); if (r) Destroy(r.gameObject); }); }
    public void Shoot(Vector3 from, Func<Vector3> to, Color c, Action hit, float arc = .3f, bool arrow = false)
    {
        var (t, m) = Show(ball, glow, c, 2.2f, 9); t.localScale = arrow ? new Vector3(.04f, .04f, .42f) : Vector3.one * .17f; t.position = from; var tail = Tail(t, c, arrow ? .13f : .34f, arrow ? .12f : .22f); float len = Mathf.Max(.1f, Vector3.Distance(from, to()) / (arrow ? 24 : 19)); if (!arrow) { Lit(() => t ? t.position : from, c, 3.2f, len * 1.6f, 1.6f); Flash(from, c, .8f); }
        Run(len, (k, _) => { var q = Vector3.Lerp(from, to(), k) + Vector3.up * Mathf.Sin(k * Mathf.PI) * arc; if (arrow && k > 0 && (q - t.position).sqrMagnitude > 1e-5f) t.rotation = Quaternion.LookRotation(q - t.position); else if (arrow) t.rotation = Quaternion.LookRotation(to() - from + Vector3.up * arc * 3); t.position = q; if (!arrow) Spark(q, c, new O { n = 1, speed = .5f, up = 0, fall = 0, life = .4f, size = .2f }); }, () => { Loose(tail); var q = t.position; Gone(t, m); if (!arrow) Cloud(q, c, 0, 3, .7f, .8f, .3f, .35f, .1f); hit(); });
    }
    /// A great blade that comes down point first.
    public void Sword(Vector3 p, Color c, float len, Action hit)
    {
        var (g, m) = Show(Blade, glow, c, 1.45f, 11); var tail = Tail(g, c, 1.1f, .2f); tail.transform.localPosition = Vector3.up * 2; float y = World.It.Height(p.x, p.z); var turn = Quaternion.Euler(0, 25, 0); g.rotation = turn; g.position = new(p.x, y + 9, p.z); Circle(p, 4.2f, c, len + .7f);
        Run(len, (k, _) => { g.position = new(p.x, y + 9 * (1 - k * k), p.z); Alpha(m, Mathf.Min(1, k * 4)); }, () =>
        {
            Loose(tail); Ring(p, 5.2f, c, .6f); Ring(p, 3.2f, Color.white, .4f); Flash(new(p.x, y + .5f, p.z), c, 5.5f, .26f); Lit(new Vector3(p.x, y + 1.2f, p.z), c, 9, .7f, 3.4f); Dust(p, 4, 14); Scar(p, 2.6f, new Color(.09f, .07f, .04f, .6f)); Spark(new(p.x, y + .4f, p.z), c, new O { n = 60, speed = 9, up = 5, size = .28f, life = .8f }); hit();
            Run(.8f, (k, _) => { g.position = new(p.x, y - .35f, p.z); Alpha(m, 1 - k * k); if (UnityEngine.Random.value < .5f) Spark(new(p.x, y + UnityEngine.Random.Range(.3f, 4), p.z), c, new O { n = 1, speed = .4f, up = 1.2f, fall = 0, size = .2f, spread = .3f }); }, () => Gone(g, m));
        });
    }
    static Mesh blade; static Mesh Blade   // point down: a blade with a ridge, a guard with raised ends, a grip and a stone
    {
        get
        {
            if (blade) return blade; var v = new List<Vector3>(); var t = new List<int>(); void Tri(Vector3 a, Vector3 b, Vector3 c) { int k = v.Count; v.Add(a); v.Add(b); v.Add(c); t.Add(k); t.Add(k + 1); t.Add(k + 2); }
            void Rod(float x0, float y0, float x1, float y1, float w0, float w1, float d0, float d1, bool up) { Vector3 P(int i, bool top) { float x = top ? x1 : x0, y = top ? y1 : y0, w = top ? w1 : w0, d = top ? d1 : d0; return (i & 3) switch { 0 => up ? new(x - w, y, 0) : new(x, y - w, 0), 1 => new(x, y, -d), 2 => up ? new(x + w, y, 0) : new(x, y + w, 0), _ => new(x, y, d) }; } for (int i = 0; i < 4; i++) { Tri(P(i, false), P(i, true), P(i + 1, true)); Tri(P(i, false), P(i + 1, true), P(i + 1, false)); } }
            Rod(0, 0, 0, .7f, 0, .27f, 0, .07f, true); Rod(0, .7f, 0, 3.6f, .27f, .34f, .07f, .09f, true); Rod(-.95f, 3.95f, 0, 3.72f, .06f, .17f, .06f, .16f, false); Rod(0, 3.72f, .95f, 3.95f, .17f, .06f, .16f, .06f, false); Rod(0, 3.7f, 0, 4.6f, .09f, .08f, .09f, .08f, true); Rod(0, 4.55f, 0, 4.75f, .06f, .17f, .06f, .17f, true); Rod(0, 4.75f, 0, 4.98f, .17f, .02f, .17f, .02f, true);
            blade = new Mesh { vertices = v.ToArray(), triangles = t.ToArray(), colors = Enumerable.Repeat(Color.white, v.Count).ToArray() }; blade.RecalculateNormals(); return blade;
        }
    }
    /// Smoke where someone vanished or appeared.
    public void Puff(Vector3 p, Color c, int n = 22) { var dark = Color.Lerp(Rich(c), new Color(.16f, .14f, .22f), .55f); Cloud(p + Vector3.up * .7f, dark, 1, Mathf.Max(2, n / 3), 1.25f, 1.1f, .5f, .7f, .4f); Spark(p + Vector3.up * .8f, c, new O { n = n / 2, speed = 2.2f, up = .9f, size = .16f, life = .5f, fall = 0, spread = .35f }); if (n > 10) Lit(p + Vector3.up * .8f, c, 3.5f, .4f, 1.4f); }
    /// Something thin and fast that flies straight ahead.
    public void Bolt(Vector3 p, float way, float far, Color c, float len, float big)
    {
        var (t, m) = Show(ball, glow, c, 2.4f, 9); t.localScale = new Vector3(.06f, .06f, .62f) * big; t.rotation = Quaternion.Euler(0, way * Mathf.Rad2Deg, 0); var d = new Vector3(Mathf.Sin(way), 0, Mathf.Cos(way)); t.position = p + Vector3.up * .85f; var tail = Tail(t, c, .3f * big, .16f); if (big > 1) Lit(() => t ? t.position : p, c, 4, len * 1.5f, 1.8f); Run(len, (k, _) => { var q = p + d * far * k; q.y = World.It.Height(q.x, q.z) + .85f; t.position = q; Spark(q, c, new O { n = 1, speed = .8f, up = 0, fall = 0, life = .3f, size = .16f * big }); }, () => { Loose(tail); Gone(t, m); });
    }
    /// One arrow of a shower.
    public void Fall(Vector3 p, Color c, float wait)
    {
        var (t, m) = Show(ball, glow, c, 2.2f, 9); t.localScale = new Vector3(.045f, .7f, .045f); Alpha(m, 0); p = World.It.On(p); const float drop = .24f; Run(wait + drop, (k, _) => { float u = Mathf.Max(0, (k * (wait + drop) - wait) / drop); Alpha(m, u > 0 ? 1 : 0); t.position = p + Vector3.up * (.5f + (1 - u) * 9); }, () => { Gone(t, m); Flash(p + Vector3.up * .15f, c, .9f, .14f); Spark(p + Vector3.up * .1f, c, new O { n = 4, speed = 2, up = 2, size = .13f, life = .35f }); if (UnityEngine.Random.value < .3f) Dust(p, .8f, 2, .6f); });
    }
    /// A burning rock from the sky, or a star.
    public void Meteor(Vector3 p, Color c, Action hit, float big = 1)
    {
        var t = new GameObject("meteor").transform; t.SetParent(transform); t.gameObject.AddComponent<MeshFilter>().sharedMesh = Rock; var skin = t.gameObject.AddComponent<MeshRenderer>(); var rock = skin.material = new Material(Resources.Load<Material>("Materials/body")); rock.SetColor("_Flash", new Color(c.r, c.g, c.b, .35f)); var (halo, hm) = Show(ball, glow, c, 1, 9); t.localScale = Vector3.one * .36f * big; halo.localScale = Vector3.one * .62f * big; p = World.It.On(p); t.position = p + new Vector3(-4, 12, -2); var tail = Tail(t, c, .9f * big, .2f); Lit(() => t ? t.position : p, c, 7 * big, .9f, 2);
        Run(.42f * Mathf.Sqrt(big), (k, _) => { t.rotation = Quaternion.Euler(k * 400, k * 290, 0); halo.position = t.position = p + new Vector3(-(1 - k) * 4, (1 - k) * 12, -(1 - k) * 2); Alpha(hm, .4f); Cloud(t.position, c, 0, big > 1 ? 1 : 2, 1.1f * big, .5f, .4f, .45f, .15f * big); Spark(t.position, c, new O { n = 2, speed = 1.6f, up = 1, fall = 0, size = .2f * big, life = .5f, spread = .3f * big }); }, () =>
        {
            Loose(tail); Gone(halo, hm); Destroy(rock); Destroy(t.gameObject); var q = p + Vector3.up * .5f; Flash(q, c, 4.6f * big, .24f); Lit(q + Vector3.up * .5f, c, 7 * big, .6f, 3.4f); Ring(p, 3.4f * big, c, .45f); if (big > 1) Ring(p, 3, Color.white, .4f); Cloud(q, c, 0, (int)(9 * big), 1.7f * big, 2.6f, 1.1f, .6f, .5f * big); Cloud(q + Vector3.up * .3f, new Color(.2f, .17f, .16f), 1, (int)(4 * big), 1.8f * big, 1, 1.3f, 1.3f, .5f * big); Dust(p, 2.8f * big, 8); Scar(p, 1.9f * big, new Color(.05f, .035f, .025f, .8f), 3); Spark(q, c, new O { n = (int)(30 * big), speed = 8, up = 5, size = .22f, life = .8f }); Main.Shake(.12f * big); hit();
        });
    }
    static Mesh rock; static Mesh Rock   // a lump with glowing cracks
    {
        get { if (rock) return rock; rock = Round(18, 12); var v = rock.vertices; var c = new Color[v.Length]; var u = new Vector2[v.Length]; for (int i = 0; i < v.Length; i++) { var p = v[i]; float n = Mathf.PerlinNoise(p.x * 1.7f + 5, p.y * 1.7f + p.z * 1.3f + 5), k = Mathf.PerlinNoise(p.x * 2.6f + 9 + p.z, p.y * 2.6f + 3 - p.z); bool hot = Mathf.Abs(k - .5f) < .07f; v[i] = p * (.72f + n * .5f); c[i] = hot ? new Color(1, .5f, .14f) : new Color(.24f, .19f, .17f); u[i] = new(7.5f, hot ? 1 : 0); } rock.vertices = v; rock.colors = c; rock.uv2 = u; rock.uv = v.Select(p => new Vector2(p.x, p.y)).ToArray(); rock.RecalculateNormals(); rock.RecalculateTangents(); return rock; }
    }
    /// Spikes of ice that shoot up and melt.
    public void Ice(Vector3 p, float r)
    {
        for (int i = 0; i < 11; i++)
        {
            float a = i * 2.4f, d = i > 0 ? r * Mathf.Sqrt(i / 11f) : 0, h = 1.5f - d * .24f + UnityEngine.Random.value * .45f, w = .2f + UnityEngine.Random.value * .1f; var g = new GameObject("ice").transform; g.SetParent(transform); g.position = World.It.On(p + new Vector3(Mathf.Sin(a) * d, 0, Mathf.Cos(a) * d)) - Vector3.up * .08f; g.rotation = Quaternion.AngleAxis(d * 9 + 4, new Vector3(Mathf.Cos(a), 0, -Mathf.Sin(a))) * Quaternion.Euler(0, a * 57, 0);
            g.gameObject.AddComponent<MeshFilter>().sharedMesh = Spike; var s = g.gameObject.AddComponent<MeshRenderer>(); var m = s.material = new Material(Resources.Load<Material>("Materials/body")); float wait = d * .05f; g.localScale = Vector3.zero;
            Run(1.7f, (k, _) => { float t = k * 1.7f - wait, up = Mathf.Clamp01(t / .13f); up = up < 1 ? up : 1 + .12f * Mathf.Max(0, 1 - (t - .13f) * 8); g.localScale = t > 0 ? new Vector3(w, h * up, w) : Vector3.zero; m.SetFloat("_Fade", Mathf.Clamp01((1 - k) * 3.2f)); }, () => { Destroy(g.gameObject); Destroy(m); });
        }
        var c = new Color(.6f, .88f, 1); var on = World.It.On(p) + Vector3.up * .5f; Ring(p, r + .8f, c, .6f); Scar(p, r + .5f, new Color(.72f, .9f, 1, .75f), 2.4f); Flash(on, c, 4, .22f); Lit(on + Vector3.up * .5f, c, r * 2.2f, .9f, 2); Cloud(on, new Color(.8f, .92f, 1), 1, 9, 1.5f, 1.5f, .25f, 1.3f, r * .5f); Spark(on, c, new O { n = 46, speed = 5, up = 3, size = .17f, spread = r * .5f });
    }
    static Mesh spike; static Mesh Spike   // a six-sided crystal, blue at the foot and white at the tip, made of glass
    {
        get
        {
            if (spike) return spike; var v = new List<Vector3>(); var c = new List<Color>(); var u = new List<Vector2>(); var t = new List<int>(); Vector3 P(int i, float y, float r) { float a = i * Mathf.PI / 3; return new(Mathf.Sin(a) * r, y, Mathf.Cos(a) * r); } Color C(float y) => Color.Lerp(new Color(.2f, .5f, .82f), new Color(.68f, .9f, 1), y);
            void Side(params Vector3[] q) { int k = v.Count; foreach (var p in q) { v.Add(p); c.Add(C(p.y)); u.Add(new(12.5f, .22f)); } for (int i = 2; i < q.Length; i++) t.AddRange(new[] { k, k + i - 1, k + i }); }
            for (int i = 0; i < 6; i++) { Side(P(i, 0, .8f), P(i + 1, 0, .8f), P(i + 1, .62f, 1), P(i, .62f, 1)); Side(P(i, .62f, 1), P(i + 1, .62f, 1), new Vector3(.1f, 1, 0)); }
            spike = new Mesh { vertices = v.ToArray(), triangles = t.ToArray(), colors = c.ToArray(), uv = v.Select(p => new Vector2(p.x, p.y)).ToArray(), uv2 = u.ToArray() }; spike.RecalculateNormals(); if (Vector3.Dot(spike.normals[0], v[0] + v[1]) < 0) { t.Reverse(); spike.triangles = t.ToArray(); spike.RecalculateNormals(); } spike.RecalculateTangents(); spike.RecalculateBounds(); return spike;
        }
    }
    /// Light over something that lies on the ground.
    public (Transform, Material) Column(Color c, float r, float h) { var q = Show(tube, column, c, 1.2f); q.t.localScale = new(r, h, r); Alpha(q.m, .5f); return q; }

    static Mesh cube; static Mesh Cube { get { if (cube) return cube; var g = GameObject.CreatePrimitive(PrimitiveType.Cube); cube = Instantiate(g.GetComponent<MeshFilter>().sharedMesh); cube.colors = System.Linq.Enumerable.Repeat(Color.white, cube.vertexCount).ToArray(); DestroyImmediate(g); return cube; } }
    static Mesh Round(int a, int b) { var v = new List<Vector3>(); var t = new List<int>(); for (int j = 0; j <= b; j++) for (int i = 0; i <= a; i++) { float p = j * Mathf.PI / b, q = i * Mathf.PI * 2 / a; v.Add(new(Mathf.Sin(p) * Mathf.Cos(q), Mathf.Cos(p), Mathf.Sin(p) * Mathf.Sin(q))); if (i < a && j < b) { int k = j * (a + 1) + i; t.AddRange(new[] { k, k + 1, k + a + 1, k + 1, k + a + 2, k + a + 1 }); } } var m = new Mesh { vertices = v.ToArray(), normals = v.ToArray(), triangles = t.ToArray() }; m.colors = System.Linq.Enumerable.Repeat(Color.white, v.Count).ToArray(); return m; }
    static Mesh Tube() { const int n = 28; var v = new Vector3[(n + 1) * 2]; var u = new Vector2[v.Length]; var t = new List<int>(); for (int i = 0; i <= n; i++) { float a = i * Mathf.PI * 2 / n; for (int j = 0; j < 2; j++) { v[i * 2 + j] = new(Mathf.Sin(a), j, Mathf.Cos(a)); u[i * 2 + j] = new(i / (float)n, j); } if (i < n) { int k = i * 2; t.AddRange(new[] { k, k + 1, k + 2, k + 1, k + 3, k + 2 }); } } var m = new Mesh { vertices = v, uv = u, triangles = t.ToArray() }; m.colors = System.Linq.Enumerable.Repeat(Color.white, v.Length).ToArray(); m.RecalculateNormals(); return m; }

    public void Tick(float dt) { Shine(dt); for (int i = live.Count - 1; i >= 0; i--) { var l = live[i]; l.t += dt; l.step(Mathf.Min(1, l.t / l.len), dt); if (l.t >= l.len) { live.RemoveAt(i); l.end?.Invoke(); } } }
}
