using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

/// The land of one town: its ground, everything that stands on it, and where one can walk.
/// Files hold the web version's numbers, whose z runs south; here z runs north.
public class World : MonoBehaviour
{
    [Serializable] class Spots { public string name; public float[] at; }
    [Serializable] class Plan { public float x, z0, z1, cell; public int w, h; public float[] arena, town, start, hub, hall, portal, walks, decks; public float bridge; public Spots[] spots; }

    public static World It; public static bool Still;   // draws nothing, to see what drawing costs
    Plan plan; float[] high; byte[] solid, tall; const int NX = 461, NZ = 565;
    public Vector3 Arena, Hub, Portal; public float ArenaR, PortalTurn; public Vector3[] Walks; public Texture2D Mask; Texture2D soil;
    readonly Dictionary<string, Mesh> shapes = new();
    class Patch { public Mesh near, far; public Material mat, open; public Matrix4x4[] at; public Bounds box; public Vector3 mid; public float reach; public bool shadow; }
    readonly List<Patch> patches = new(); Transform spin; readonly List<Transform> flyers = new(); Material plant, solidMat, plantOpen, solidOpen; Vector3 hero; bool spanned; readonly List<(Vector3 mid, Quaternion back, float x, float z)> decks = new(); Data.Town zone;

    public static float Turn(float web) => 180 - web * Mathf.Rad2Deg;
    public static World Make() { Dye.Clear(); It = new GameObject("World").AddComponent<World>(); It.Build(); return It; }

    void Build()
    {
        zone = Data.Zone; byte[] File(string n) => Files.Land(zone.id, n + ".bytes").bytes; plan = JsonUtility.FromJson<Plan>(Files.Land(zone.id, "world.json").text); solid = File("solid"); tall = File("tall"); spanned = Array.Exists(plan.spots, s => s.name == "bridge");
        var raw = File("height"); var mm = new short[raw.Length / 2]; Buffer.BlockCopy(raw, 0, mm, 0, raw.Length); high = Array.ConvertAll(mm, v => v / 500f);
        Arena = new(plan.arena[0], 0, -plan.arena[1]); ArenaR = plan.arena[2]; Hub = new(plan.hub[0], plan.hub[2], -plan.hub[1]); Portal = On(plan.portal[0], -plan.portal[1]); PortalTurn = Turn(plan.portal[2]);
        Walks = new Vector3[plan.walks.Length / 2]; for (int i = 0; i < Walks.Length; i++) Walks[i] = On(plan.walks[i * 2], -plan.walks[i * 2 + 1]);
        solidMat = Resources.Load<Material>("Materials/world"); plant = Resources.Load<Material>("Materials/plant"); solidOpen = new Material(solidMat); solidOpen.EnableKeyword("_OPEN"); plantOpen = new Material(plant); plantOpen.EnableKeyword("_OPEN"); Texture2D Pic(string n, bool color) { var t = new Texture2D(2, 2, TextureFormat.RGBA32, color, !color) { wrapMode = TextureWrapMode.Clamp, anisoLevel = 4, name = n }; t.LoadImage(File(n)); return t; } Mask = Pic("mask", false); soil = Pic("soil", true);
        foreach (var file in new[] { "town-" + zone.id, "nature-" + zone.id }) foreach (var f in Files.Model(file, zone.id).GetComponentsInChildren<MeshFilter>()) shapes[f.name] = Upright(f);
        if (plan.decks != null) for (int i = 0; i + 2 < plan.decks.Length; i += 3) { var b = shapes["deck"].bounds; decks.Add((new(plan.decks[i], 0, -plan.decks[i + 1]), Quaternion.Inverse(Quaternion.Euler(0, 180 - plan.decks[i + 2], 0)), b.extents.x, b.extents.z)); }
        Ground(); foreach (var s in plan.spots) Place(s); Grass(); Life();
    }

    /// Bakes the turn that a file from Blender carries into the mesh itself.
    static Mesh Upright(MeshFilter f)
    {
        var m = Instantiate(f.sharedMesh); var q = Quaternion.Euler(-90, 0, 0); var v = m.vertices; var n = m.normals; for (int i = 0; i < v.Length; i++) { v[i] = q * v[i]; n[i] = q * n[i]; }
        m.vertices = v; m.normals = n; m.tangents = null; m.RecalculateBounds(); m.name = f.name; return m;
    }

    void Ground()
    {
        var v = new Vector3[NX * NZ]; var n = new Vector3[v.Length]; for (int j = 0; j < NZ; j++) for (int i = 0; i < NX; i++) v[j * NX + i] = new(-115 + i * .5f, high[j * NX + i], 160 - j * .5f);
        for (int j = 0; j < NZ; j++) for (int i = 0; i < NX; i++) { float a = high[j * NX + Mathf.Max(0, i - 1)], b = high[j * NX + Mathf.Min(NX - 1, i + 1)], c = high[Mathf.Max(0, j - 1) * NX + i], d = high[Mathf.Min(NZ - 1, j + 1) * NX + i]; n[j * NX + i] = new Vector3(a - b, 1, d - c).normalized; }
        var mat = new Material(Resources.Load<Material>("Materials/ground")); mat.SetTexture("_Surfaces", solidMat.GetTexture("_Surfaces")); mat.SetTexture("_Soil", soil); if (zone.id != "golang") Tone(mat); mat.SetTexture("_Mask", Mask); const int S = 47;
        for (int cj = 0; cj < NZ - 1; cj += S - 1) for (int ci = 0; ci < NX - 1; ci += S - 1)
        {
            int w = Mathf.Min(S, NX - ci), h = Mathf.Min(S, NZ - cj); var a = new Vector3[w * h]; var b = new Vector3[w * h]; var t = new List<int>(); for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) { a[j * w + i] = v[(cj + j) * NX + ci + i]; b[j * w + i] = n[(cj + j) * NX + ci + i]; if (i < w - 1 && j < h - 1) { int k = j * w + i; t.AddRange(new[] { k, k + 1, k + w, k + 1, k + w + 1, k + w }); } }
            var m = new Mesh { vertices = a, normals = b, triangles = t.ToArray() }; m.RecalculateBounds(); Piece("ground", m, mat, Vector3.zero, Quaternion.identity);
        }
        var water = new Material(Resources.Load<Material>("Materials/water")); water.SetTexture("_Mask", Mask); var wet = zone.look.water; float far = zone.look.coast > 0 ? 380 : 0; if (zone.id != "golang") { bool lava = wet.kind == "lava"; water.SetFloat("_Kind", lava ? 1 : wet.kind == "ice" ? 2 : 0); water.SetColor("_Deep", Data.Hex(wet.deep) * (lava ? 1 : .78f)); water.SetColor("_Shallow", Data.Hex(wet.shallow) * (lava ? 1 : .9f)); water.SetColor("_Foam", Data.Hex(wet.foam)); } var q = new Mesh { vertices = new Vector3[] { new(-115 - far, 0, -122 - far), new(-115 - far, 0, 160 + far), new(115 + far, 0, 160 + far), new(115 + far, 0, -122 - far) }, triangles = new[] { 0, 1, 2, 0, 2, 3 }, normals = new[] { Vector3.up, Vector3.up, Vector3.up, Vector3.up } }; q.RecalculateBounds(); Piece("water", q, water, new(0, wet.kind == "ice" ? -.55f : -.75f, 0), Quaternion.identity).shadowCastingMode = ShadowCastingMode.Off;
    }
    /// The colours of a land that is not Goldport's.
    void Tone(Material m)
    {
        var l = zone.look; Color C(string s, float k) { var c = Data.Hex(s) * k; c.a = 1; return c; } m.SetFloat("_Paving", l.paving); m.SetFloat("_Grey", .3f); m.SetColor("_Stone", C(l.pave, 1.14f)); m.SetColor("_Neon", Data.Hex(l.accent)); Color.RGBToHSV(Data.Hex(l.ruin), out var rh, out var rs, out var rv); m.SetColor("_Ruin", Color.HSVToRGB(rh, rs * .5f, Mathf.Clamp(rv, .42f, .62f))); m.SetColor("_Cliff", C(l.edge, 1.02f)); bool dry = l.grass < .4f; bool snow = l.water.kind == "ice"; m.SetFloat("_Floor", snow ? 17 : dry ? 18 : l.water.kind == "lava" ? 17 : 16); m.SetColor("_Lawn", snow ? new Color(1.02f, 1.06f, 1.12f) : dry ? new Color(.86f, .85f, .84f) : new Color(.92f, .93f, .91f)); if (l.water.kind == "lava") m.SetColor("_Heat", new Color(.5f, .13f, .02f));
    }
    /// What drifts through the air, as one mesh whose shader keeps it around the eye.
    void Breeze()
    {
        var a = zone.look.air; if (a == null || a.n == 0) return; var r = new System.Random(9); float R() => (float)r.NextDouble(); var v = new List<Vector3>(); var uv = new List<Vector2>(); var t = new List<int>(); for (int i = 0; i < a.n; i++) { var p = new Vector3(R(), R(), R()); int k = v.Count; for (int j = 0; j < 4; j++) { v.Add(p); uv.Add(new(j is 1 or 2 ? 1 : 0, j / 2)); } t.AddRange(new[] { k, k + 1, k + 2, k, k + 2, k + 3 }); }
        var m = new Mesh { vertices = v.ToArray(), uv = uv.ToArray(), triangles = t.ToArray(), bounds = new Bounds(Vector3.zero, Vector3.one * 2000) }; var q = new Material(Resources.Load<Material>("Materials/air")); q.SetColor("_One", Data.Hex(a.color)); q.SetColor("_Two", Data.Hex(a.color2)); q.SetVector("_Move", new Vector4(a.fall, a.drift, a.size, a.glow ? 1 : 0)); q.SetFloat("_Dst", a.glow ? 1 : 10); Piece("air", m, q, Vector3.zero, Quaternion.identity).shadowCastingMode = ShadowCastingMode.Off;
    }
    MeshRenderer Piece(string name, Mesh m, Material mat, Vector3 at, Quaternion turn) { var g = new GameObject(name); g.transform.SetParent(transform); g.transform.SetPositionAndRotation(at, turn); g.AddComponent<MeshFilter>().sharedMesh = m; var r = g.AddComponent<MeshRenderer>(); r.sharedMaterial = mat; return r; }
    public Mesh Shape(string name) => shapes.TryGetValue(name, out var m) ? m : null;

    const float Cell = 21;
    void Place(Spots s)
    {
        if (!shapes.TryGetValue(s.name, out var mesh)) return; bool wild = s.name.StartsWith("tree") || s.name == "pine" || s.name is "bush" or "berry" || s.name.StartsWith("flower"); bool small = s.name.StartsWith("flower") || s.name is "mushroom" or "stump" or "bush" or "berry"; shapes.TryGetValue(s.name + "_far", out var far);
        var cells = new Dictionary<(int, int), List<Matrix4x4>>();
        for (int i = 0; i < s.at.Length; i += 5)
        {
            float x = s.at[i], z = -s.at[i + 1], k = s.at[i + 3]; var turn = Quaternion.Euler(0, s.name == "bridge" ? 90 : Turn(s.at[i + 2]), 0); var size = s.name == "wall" ? new Vector3(k, 1, 1) : s.name == "bridge" ? new Vector3(1, 1.3f, 1) : Vector3.one * k;
            var key = (Mathf.FloorToInt(x / Cell), Mathf.FloorToInt(z / Cell)); if (!cells.TryGetValue(key, out var l)) cells[key] = l = new(); l.Add(Matrix4x4.TRS(new(x, s.name == "deck" ? 0 : s.at[i + 4], z), turn, size));
        }
        if (!wild && !small && s.name != "bridge" && mesh.bounds.size.y > 2.2f && Mathf.Min(mesh.bounds.size.x, mesh.bounds.size.z) > .5f && Mathf.Max(mesh.bounds.size.x, mesh.bounds.size.z) > 1.8f) foreach (var l in cells.Values) foreach (var m in l) { var o = new GameObject(s.name); o.transform.SetParent(transform); o.transform.SetPositionAndRotation(m.GetPosition(), m.rotation); o.transform.localScale = m.lossyScale; o.AddComponent<MeshCollider>().sharedMesh = mesh; }   // only for the camera
        foreach (var l in cells.Values) Add(mesh, far, wild ? plant : solidMat, l, small ? 70 : 1e9f, !s.name.StartsWith("flower"));
    }
    void Add(Mesh near, Mesh far, Material mat, List<Matrix4x4> l, float reach, bool shadow)
    {
        var b = new Bounds(l[0].GetPosition(), Vector3.zero); foreach (var m in l) { float r = near.bounds.extents.magnitude * m.lossyScale.x + near.bounds.center.magnitude * m.lossyScale.x; b.Encapsulate(new Bounds(m.GetPosition(), Vector3.one * r * 2)); }
        patches.Add(new Patch { near = near, far = far, mat = mat, open = mat == plant ? plantOpen : solidOpen, at = l.ToArray(), box = b, mid = b.center, reach = reach, shadow = shadow });
    }
    void Grass()
    {
        var r = new System.Random(5); float R() => (float)r.NextDouble(); var cells = new Dictionary<(int, int), List<Matrix4x4>>(); const float C = 12; var px = Mask.GetPixels32(); int w = Mask.width, h = Mask.height;
        for (int i = 0; i < (int)(95000 * zone.look.grass); i++)
        {
            float x = (R() * 2 - 1) * 88, z = -90 + R() * 220; var m = px[Mathf.Clamp((int)((z + 122) / 282 * h), 0, h - 1) * w + Mathf.Clamp((int)((x + 115) / 230 * w), 0, w - 1)]; float shore = (m.g / 255f - .5f) * 8, kerb = (m.a / 255f - .5f) * 2;
            if (m.r > 50 || m.b > 30 || shore < 2.4f || kerb < .12f || Mathf.PerlinNoise(x * .13f + 40, z * .13f + 40) < .33f || Solid(x, z)) continue;
            var key = (Mathf.FloorToInt(x / C), Mathf.FloorToInt(z / C)); if (!cells.TryGetValue(key, out var l)) cells[key] = l = new(); l.Add(Matrix4x4.TRS(On(x, z), Quaternion.FromToRotation(Vector3.up, Vector3.Lerp(Vector3.up, Slope(x, z), .7f)) * Quaternion.Euler(0, R() * 360, 0), Vector3.one * (.75f + R() * .75f)));
        }
        foreach (var l in cells.Values) Add(shapes["grass"], shapes["grass_far"], plant, l, 46, false);
    }
    void Life()
    {
        Breeze(); spin = Piece("spin", shapes["spin"], solidOpen, Hub + Vector3.up * 3.4f, Quaternion.identity).transform; for (int i = 0; i < 6; i++) flyers.Add(Piece("flyer", shapes["flyer"], solidMat, Vector3.zero, Quaternion.identity).transform);
    }

    // --- where one can walk ---------------------------------------------------------------------------------
    int At(float x, float z) { int i = Mathf.FloorToInt((x + plan.x) / plan.cell), j = Mathf.FloorToInt((-z - plan.z0) / plan.cell); return i < 0 || j < 0 || i >= plan.w || j >= plan.h ? -1 : j * plan.w + i; }
    public bool Solid(float x, float z) { int c = At(x, z); return c < 0 || solid[c] == 1; }
    public bool Solid(Vector3 p) => Solid(p.x, p.z);
    public float Wall(Vector3 p) { int c = At(p.x, p.z); return c < 0 ? 0 : tall[c] / 10f; }
    float Land(float x, float z) { float u = Mathf.Clamp((x + 115) * 2, 0, NX - 1.001f), v = Mathf.Clamp((160 - z) * 2, 0, NZ - 1.001f); int i = (int)u, j = (int)v; u -= i; v -= j; int k = j * NX + i; return Mathf.Lerp(Mathf.Lerp(high[k], high[k + 1], u), Mathf.Lerp(high[k + NX], high[k + NX + 1], u), v); }
    Vector3 Slope(float x, float z) => new Vector3(Land(x - .4f, z) - Land(x + .4f, z), .8f, Land(x, z - .4f) - Land(x, z + .4f)).normalized;
    public float Height(float x, float z) { float g = Land(x, z), b = Mathf.Abs(-z - plan.bridge); foreach (var d in decks) { var p = d.back * new Vector3(x - d.mid.x, 0, z - d.mid.z); if (Mathf.Abs(p.x) < d.x && Mathf.Abs(p.z) < d.z) return Mathf.Max(g, .16f); } return spanned && Mathf.Abs(x) < 2.2f && b < 6.1f ? Mathf.Max(g, 1.3f * 1.15f * (1 - b * b / 36) + .16f) : g; }
    public Vector3 On(float x, float z) => new(x, Height(x, z), z);
    public Vector3 On(Vector3 p) => On(p.x, p.z);
    public bool InTown(Vector3 p) => Mathf.Abs(p.x) < plan.town[0] && -p.z > plan.town[1] && -p.z < plan.town[2];
    public Vector3 Start => On(plan.start[0], -plan.start[1]);
    public Vector3 Front(float d) => On(Portal + Quaternion.Euler(0, PortalTurn, 0) * Vector3.forward * d);

    static readonly float[] Bend = { 0, .5f, -.5f, 1, -1, 1.4f, -1.4f };
    /// One step, sliding along whatever is in the way.
    public bool Slide(ref Vector3 p, Vector3 d)
    {
        foreach (var a in Bend) { float c = Mathf.Cos(a), s = Mathf.Sin(a), k = a == 0 ? 1 : c * .9f + .1f, x = p.x + (d.x * c - d.z * s) * k, z = p.z + (d.x * s + d.z * c) * k; if (Solid(x, z)) continue; p = On(x, z); return true; }
        return false;
    }
    public bool Clear(Vector3 a, Vector3 b) { int n = Mathf.CeilToInt(Vector2.Distance(new(a.x, a.z), new(b.x, b.z)) / .35f); for (int i = 1; i <= n; i++) if (Solid(Vector3.Lerp(a, b, i / (float)n))) return false; return true; }

    float[] cost; int[] from, mark, shut; int visit; readonly List<(float f, int c)> heap = new();
    void Push(float f, int c) { int i = heap.Count; heap.Add((f, c)); while (i > 0) { int p = (i - 1) / 2; if (heap[p].f <= heap[i].f) break; (heap[p], heap[i]) = (heap[i], heap[p]); i = p; } }
    int Pop() { int c = heap[0].c, n = heap.Count - 1; heap[0] = heap[n]; heap.RemoveAt(n); for (int i = 0; ;) { int l = 2 * i + 1, m = i; if (l < n && heap[l].f < heap[m].f) m = l; if (l + 1 < n && heap[l + 1].f < heap[m].f) m = l + 1; if (m == i) return c; (heap[m], heap[i]) = (heap[i], heap[m]); i = m; } }
    Vector3 Mid(int c) => On(-plan.x + (c % plan.w + .5f) * plan.cell, -(plan.z0 + (c / plan.w + .5f) * plan.cell));
    /// Corners to walk to, around obstacles; empty when there is no way.
    public List<Vector3> Route(Vector3 a, Vector3 b)
    {
        var way = new List<Vector3>();
        if (Solid(b)) { bool ok = false; Vector3 best = b; float near = 1e9f; for (float r = .5f; r < 6 && !ok; r += .5f) for (float t = 0; t < 6.28f; t += .4f) { var p = b + new Vector3(Mathf.Cos(t) * r, 0, Mathf.Sin(t) * r); if (Solid(p) || (p - a).sqrMagnitude > near) continue; near = (p - a).sqrMagnitude; best = p; ok = true; } if (!ok) return way; b = On(best); }
        if (Clear(a, b)) { way.Add(b); return way; }
        int start = At(a.x, a.z), goal = At(b.x, b.z), W = plan.w, H = plan.h; if (start < 0 || goal < 0) return way; cost ??= new float[W * H]; from ??= new int[W * H]; mark ??= new int[W * H]; shut ??= new int[W * H]; visit++; heap.Clear();
        float Guess(int c) { int dx = Mathf.Abs(c % W - goal % W), dz = Mathf.Abs(c / W - goal / W); return Mathf.Max(dx, dz) + .414f * Mathf.Min(dx, dz); }
        cost[start] = 0; mark[start] = visit; from[start] = -1; Push(Guess(start), start);
        while (heap.Count > 0)
        {
            int c = Pop();
            if (c == goal) { var pts = new List<Vector3>(); for (int k = c; k != start; k = from[k]) pts.Add(Mid(k)); pts.Reverse(); var at = a; for (int i = 0; i < pts.Count;) { int j = Mathf.Min(pts.Count - 1, i + 60); while (j > i && !Clear(at, pts[j])) j--; way.Add(at = pts[j]); i = j + 1; } return way; }
            if (shut[c] == visit) continue; shut[c] = visit; int cx = c % W, cz = c / W;
            for (int dx = -1; dx < 2; dx++) for (int dz = -1; dz < 2; dz++)
            {
                int nx = cx + dx, nz = cz + dz; if (dx == 0 && dz == 0 || nx < 0 || nz < 0 || nx >= W || nz >= H) continue; int n = nz * W + nx; if (solid[n] == 1 || shut[n] == visit || dx != 0 && dz != 0 && (solid[cz * W + nx] == 1 || solid[nz * W + cx] == 1)) continue;
                float g = cost[c] + (dx != 0 && dz != 0 ? 1.414f : 1); if (mark[n] == visit && g >= cost[n]) continue; mark[n] = visit; cost[n] = g; from[n] = c; Push(g + Guess(n), n);
            }
        }
        return way;
    }

    // --- drawing ----------------------------------------------------------------------------------------------
    public void Draw(Vector3 eye, Camera cam = null)
    {
        if (Still) return; foreach (var p in patches)
        {
            float d = Vector2.Distance(new(p.mid.x, p.mid.z), new(eye.x, eye.z)); if (d > p.reach) continue; bool far = p.far && d > (p.reach < 60 ? 24 : 40);
            var rp = new RenderParams(d < 60 && Before(p, eye) ? p.open : p.mat) { worldBounds = p.box, shadowCastingMode = p.shadow && d < 80 ? ShadowCastingMode.On : ShadowCastingMode.Off, receiveShadows = true, camera = cam };
            for (int i = 0; i < p.at.Length; i += 511) Graphics.RenderMeshInstanced(rp, far ? p.far : p.near, 0, p.at, Mathf.Min(511, p.at.Length - i), i);
        }
    }
    /// Whether some of it may stand between the eye and the hero, or right before the eye.
    bool Before(Patch p, Vector3 eye) { if (p.box.SqrDistance(eye) < (p.mat == plant ? 28 : 7)) return true; var way = hero - eye; int n = Mathf.CeilToInt(way.magnitude); for (int i = 1; i <= n; i++) if (p.box.SqrDistance(eye + way * i / n) < 4) return true; return false; }
    public void Tick(Vector3 eye, Vector3 hero)
    {
        this.hero = hero; float t = Time.time; Draw(eye); spin.SetPositionAndRotation(Hub + Vector3.up * (3.4f + Mathf.Sin(t * 1.1f) * .12f), Quaternion.Euler(0, t * -28, 0));
        for (int i = 0; i < flyers.Count; i++) { float way = i % 2 == 1 ? 1 : -1, a = t * (.09f + i * .011f) * way + i * 2.1f, r = 11 + i * 3.4f; flyers[i].SetPositionAndRotation(new(Hub.x * .4f + Mathf.Cos(a) * r, 7.4f + i * .55f + Mathf.Sin(t * 1.7f + i * 2) * .18f, -(50 + (-Hub.z - 50) * .4f + Mathf.Sin(a) * r * .9f)), Quaternion.Euler(0, a * Mathf.Rad2Deg + (way > 0 ? 180 : 0), 0)); }
    }
}
