using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

/// Sparks, rings, trails and other light, and the numbers that jump out of whoever is hit.
public class Fx : MonoBehaviour
{
    public static Fx It; ParticleSystem dots; Material glow, veil, dome, column; Mesh ball, tube;
    class Live { public float t, len; public Action<float, float> step; public Action end; }
    readonly List<Live> live = new();
    public static Fx Make()
    {
        It = new GameObject("Fx").AddComponent<Fx>(); var f = It; Material M(string n) => Resources.Load<Material>("Materials/" + n); f.glow = M("glow"); f.veil = M("veil"); f.dome = M("dome"); f.column = M("column");
        var go = new GameObject("Sparks"); go.transform.SetParent(f.transform); f.dots = go.AddComponent<ParticleSystem>(); var m = f.dots.main; m.simulationSpace = ParticleSystemSimulationSpace.World; m.maxParticles = 1500; m.playOnAwake = false; m.loop = false; m.startSpeed = 0; var e = f.dots.emission; e.enabled = false; var s = f.dots.shape; s.enabled = false;
        var size = f.dots.sizeOverLifetime; size.enabled = true; size.size = new ParticleSystem.MinMaxCurve(1, new AnimationCurve(new Keyframe(0, 1), new Keyframe(.6f, .7f), new Keyframe(1, 0))); var r = go.GetComponent<ParticleSystemRenderer>(); r.sharedMaterial = M("spark"); r.shadowCastingMode = ShadowCastingMode.Off; r.sortingFudge = -5;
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
    (Transform t, Material m) Show(Mesh mesh, Material mat, Color c, float power = 1.8f) { if (mat == glow) c = Rich(c); var g = new GameObject("light"); g.transform.SetParent(transform); g.AddComponent<MeshFilter>().sharedMesh = mesh; var r = g.AddComponent<MeshRenderer>(); r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; var m = r.material = new Material(mat); m.color = new Color(c.r * power, c.g * power, c.b * power, c.a); return (g.transform, m); }
    void Gone(Transform t, Material m, Mesh own = null) { Destroy(t.gameObject); Destroy(m); if (own) Destroy(own); }
    static void Alpha(Material m, float a) { var c = m.color; c.a = a; m.color = c; }

    /// A band on the ground that follows its rise and fall.
    class Band
    {
        public readonly Mesh mesh = new(); readonly Vector3[] v; const int N = 56; readonly Vector3 at;
        public Band(Vector3 at, bool soft) { this.at = at; v = new Vector3[(N + 1) * 3]; var c = new Color[v.Length]; var t = new List<int>(); for (int i = 0; i <= N; i++) { c[i * 3] = new(1, 1, 1, soft ? 0 : 1); c[i * 3 + 1] = Color.white; c[i * 3 + 2] = new(1, 1, 1, soft ? 0 : 1); if (i < N) for (int j = 0; j < 2; j++) { int k = i * 3 + j; t.AddRange(new[] { k, k + 3, k + 1, k + 1, k + 3, k + 4 }); } } mesh.vertices = v; mesh.colors = c; mesh.triangles = t.ToArray(); mesh.MarkDynamic(); }
        public void Set(float a, float b, float up = .07f) { for (int i = 0; i <= N; i++) { float q = i * Mathf.PI * 2 / N, s = Mathf.Sin(q), c = Mathf.Cos(q); for (int j = 0; j < 3; j++) { float r = Mathf.Lerp(a, b, j == 0 ? 0 : j == 1 ? .75f : 1), x = at.x + s * r, z = at.z + c * r; v[i * 3 + j] = new(x, World.It.Height(x, z) + up, z); } } mesh.vertices = v; mesh.RecalculateBounds(); }
    }
    public void Ring(Vector3 p, float r, Color c, float len = .5f) { var b = new Band(p, true); var (t, m) = Show(b.mesh, glow, c); Run(len, (k, _) => { float q = .2f + r * (1 - (1 - k) * (1 - k)); b.Set(q * .72f, q); Alpha(m, (1 - k) * .8f); }, () => Gone(t, m, b.mesh)); }
    /// A circle that fills up before a heavy blow lands.
    public void Warn(Vector3 p, float r, float len, Color c)
    {
        var a = new Band(p, false); var b = new Band(p, false); var (ta, ma) = Show(a.mesh, veil, c, 1.3f); var (tb, mb) = Show(b.mesh, veil, c, 1.1f); a.Set(r * .95f, r, .09f); Alpha(ma, .9f); Alpha(mb, .32f); Run(len, (k, _) => b.Set(0, r * Mathf.Max(.02f, k)), () => { Gone(ta, ma, a.mesh); Gone(tb, mb, b.mesh); });
    }
    /// The mark under whoever is chosen.
    Band mark; Transform markT; Material markM;
    public void Mark(Unit u) { if (markT) { Destroy(markT.gameObject); Destroy(markM); Destroy(mark.mesh); markT = null; } if (u == null || !u.Puppet) return; mark = new Band(u.pos, false); (markT, markM) = Show(mark.mesh, veil, u.kind == Unit.Kind.Mob ? new Color(1, .3f, .2f, .85f) : new Color(.5f, .8f, 1, .8f), 1.2f); float r = u.size * 1.3f * (1 + Mathf.Sin(Time.time * 5) * .04f); mark.Set(r * .88f, r); }

    /// The bright trail of a swing.
    public void Slash(Vector3 at, float face, Color c, float r = 1.5f, float len = .24f)
    {
        const int n = 30; var v = new Vector3[(n + 1) * 3]; var k0 = new Color[v.Length]; var tr = new List<int>(); const float span = 2.5f;
        for (int i = 0; i <= n; i++) { float u = i / (float)n, a = (u - .5f) * span, w = Mathf.Sin(u * Mathf.PI); for (int j = 0; j < 3; j++) { float q = r * (.52f + .48f * (j == 0 ? 0 : j == 1 ? .82f : 1)); v[i * 3 + j] = new(Mathf.Sin(a) * q, 0, Mathf.Cos(a) * q); k0[i * 3 + j] = new(1, 1, 1, w * (j == 0 ? 0 : j == 1 ? 1 : .25f)); } if (i < n) for (int j = 0; j < 2; j++) { int k = i * 3 + j; tr.AddRange(new[] { k, k + 3, k + 1, k + 1, k + 3, k + 4 }); } }
        var mesh = new Mesh { vertices = v, colors = k0, triangles = tr.ToArray() }; var (t, m) = Show(mesh, glow, c, 1.5f); t.position = at + Vector3.up * .72f; Run(len, (k, _) => { t.rotation = Quaternion.Euler(0, face * Mathf.Rad2Deg + 52 - k * 104, 0) * Quaternion.Euler(14, 0, -9); Alpha(m, .7f * (1 - k * k)); }, () => Gone(t, m, mesh));
    }
    public void Beam(Vector3 p, Color c, float r = .9f, float len = 1.1f)
    {
        var (t, m) = Show(tube, column, c, 1.4f); t.position = World.It.On(p); Run(len, (k, _) => { Alpha(m, Mathf.Sin(Mathf.Min(1, k * 4) * Mathf.PI / 2) * (1 - k) * .55f); t.localScale = new(r * (1 - k * .5f), 6, r * (1 - k * .5f)); if (UnityEngine.Random.value < .6f) Spark(p + new Vector3(UnityEngine.Random.Range(-r, r), .2f, UnityEngine.Random.Range(-r, r)), c, new O { n = 1, speed = .2f, up = 3.5f, fall = 0, life = .9f }); }, () => Gone(t, m));
    }
    /// A shield around someone, for as long as it holds.
    public Transform Dome(Func<Vector3> at, Color c, Func<bool> on, float r = 1.05f)
    {
        var (t, m) = Show(ball, dome, c, 1.5f); float a = 0; Action<float, float> step = (_, dt) => { t.position = at(); t.Rotate(0, dt * 40, 0); t.localScale = Vector3.one * r * (1 + Mathf.Sin(Time.time * 5) * .015f); a += ((on() ? 1 : 0) - a) * Mathf.Min(1, dt * 9); Alpha(m, a); }; Action again = null; again = () => { if (on() || a > .03f) Run(.5f, step, again); else Gone(t, m); }; step(0, 0); again(); return t;
    }
    public void Shoot(Vector3 from, Func<Vector3> to, Color c, Action hit, float arc = .3f, bool arrow = false)
    {
        var (t, m) = Show(ball, glow, c, 2.4f); t.localScale = arrow ? new Vector3(.035f, .035f, .42f) : Vector3.one * .11f; Run(Mathf.Max(.1f, Vector3.Distance(from, to()) / (arrow ? 24 : 19)), (k, _) => { var q = Vector3.Lerp(from, to(), k) + Vector3.up * Mathf.Sin(k * Mathf.PI) * arc; if (arrow && k > 0 && (q - t.position).sqrMagnitude > 1e-5f) t.rotation = Quaternion.LookRotation(q - t.position); else if (arrow) t.rotation = Quaternion.LookRotation(to() - from + Vector3.up * arc * 3); t.position = q; Spark(t.position, c, new O { n = arrow ? 1 : 2, speed = arrow ? .15f : .4f, up = 0, fall = 0, life = .3f, size = arrow ? .16f : .3f }); }, () => { Gone(t, m); hit(); });
    }
    /// A great blade that comes down point first.
    public void Sword(Vector3 p, Color c, float len, Action hit)
    {
        var g = new GameObject("blade").transform; g.SetParent(transform); var parts = new List<(Transform t, Material m)>(); void Part(Vector3 size, float up, float turn = 0) { var q = Show(Cube, glow, new Color(c.r, c.g, c.b, .9f), 1.5f); q.t.SetParent(g); q.t.localPosition = Vector3.up * up; q.t.localScale = size; q.t.localRotation = Quaternion.Euler(0, 0, turn); parts.Add(q); }
        Part(new(.46f, 3, .09f), 2.35f); Part(new(.33f, .33f, .09f), .85f, 45); Part(new(1.7f, .22f, .22f), 3.95f); Part(new(.18f, .95f, .18f), 4.5f); float y = World.It.Height(p.x, p.z);
        Run(len, (k, _) => g.position = new(p.x, y + 9 * (1 - k * k), p.z), () => { Ring(p, 5, c, .6f); Ring(p, 3.2f, Color.white, .4f); Spark(new(p.x, y + .4f, p.z), c, new O { n = 60, speed = 8, up = 4, size = .45f, life = .8f }); hit(); Run(.6f, (k, _) => { g.position = new(p.x, y - .5f, p.z); foreach (var q in parts) Alpha(q.m, .9f * (1 - k)); }, () => { foreach (var q in parts) Destroy(q.m); Destroy(g.gameObject); }); });
    }
    /// Smoke where someone vanished or appeared.
    public void Puff(Vector3 p, Color c, int n = 22) => Spark(p + Vector3.up * .8f, Rich(c) * .5f, new O { n = n, speed = 1.6f, up = .9f, size = .55f, life = .5f, fall = 0, spread = .35f });
    /// Something thin and fast that flies straight ahead.
    public void Bolt(Vector3 p, float way, float far, Color c, float len, float big)
    {
        var (t, m) = Show(ball, glow, c, 2.2f); t.localScale = new Vector3(.05f, .05f, .62f) * big; t.rotation = Quaternion.Euler(0, way * Mathf.Rad2Deg, 0); var d = new Vector3(Mathf.Sin(way), 0, Mathf.Cos(way)); Run(len, (k, _) => { var q = p + d * far * k; q.y = World.It.Height(q.x, q.z) + .85f; t.position = q; Spark(q, c, new O { n = 2, speed = .5f, up = 0, fall = 0, life = .3f, size = .26f * big }); }, () => Gone(t, m));
    }
    /// One arrow of a shower.
    public void Fall(Vector3 p, Color c, float wait)
    {
        var (t, m) = Show(ball, glow, c, 2); t.localScale = new Vector3(.035f, .6f, .035f); Alpha(m, 0); p = World.It.On(p); const float drop = .24f; Run(wait + drop, (k, _) => { float u = Mathf.Max(0, (k * (wait + drop) - wait) / drop); Alpha(m, u > 0 ? .9f : 0); t.position = p + Vector3.up * (.5f + (1 - u) * 9); }, () => { Gone(t, m); Spark(p + Vector3.up * .1f, c, new O { n = 4, speed = 1.6f, up = 1.8f, size = .22f, life = .3f }); });
    }
    /// A burning rock from the sky, or a star.
    public void Meteor(Vector3 p, Color c, Action hit, float big = 1)
    {
        var t = new GameObject("meteor").transform; t.SetParent(transform); var parts = new List<Material>(); for (int i = 0; i < 3; i++) { var (q, qm) = Show(Cube, glow, new Color(c.r, c.g, c.b, .6f), .6f); q.SetParent(t, false); q.localRotation = Quaternion.Euler(i * 45, i * 30, i * 45); q.localScale = Vector3.one * .4f; parts.Add(qm); } t.localScale = Vector3.one * big; p = World.It.On(p); Run(.42f * Mathf.Sqrt(big), (k, _) => { t.rotation = Quaternion.Euler(k * 400, k * 290, 0); t.position = p + new Vector3(-(1 - k) * 4, (1 - k) * 12, -(1 - k) * 2); Spark(t.position, c, new O { n = 4, speed = 1, up = 1, fall = 0, size = .5f * big, life = .45f, spread = .3f * big }); }, () => { foreach (var q in parts) Destroy(q); Destroy(t.gameObject); Ring(p, 3.4f * big, c, .45f); if (big > 1) Ring(p, 3, Color.white, .4f); Spark(p + Vector3.up * .4f, c, new O { n = (int)(34 * big), speed = 7, up = 4, size = .45f, life = .7f }); Main.Shake(.12f * big); hit(); });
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
        var c = new Color(.78f, .95f, 1); Ring(p, r + .8f, c, .6f); Spark(World.It.On(p) + Vector3.up * .5f, c, new O { n = 46, speed = 5, up = 3, size = .3f, spread = r * .5f });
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

    public void Tick(float dt) { for (int i = live.Count - 1; i >= 0; i--) { var l = live[i]; l.t += dt; l.step(Mathf.Min(1, l.t / l.len), dt); if (l.t >= l.len) { live.RemoveAt(i); l.end?.Invoke(); } } }
}
