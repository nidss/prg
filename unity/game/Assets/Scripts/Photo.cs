using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering.Universal;

/// Pictures of people, monsters and things for the windows, taken far under the land.
public static class Photo
{
    static readonly Dictionary<string, Texture> done = new(); static Camera cam; static readonly Vector3 Room = new(0, -400, 0);
    static Texture Shoot(string key, GameObject g, Vector3 at, float yaw, float pitch, float dist, float fov, int w, int h, Color back)
    {
        if (!cam) { cam = new GameObject("Photo").AddComponent<Camera>(); cam.enabled = false; cam.clearFlags = CameraClearFlags.SolidColor; cam.nearClipPlane = .05f; cam.farClipPlane = 40; cam.gameObject.AddComponent<UniversalAdditionalCameraData>().renderShadows = false; }
        foreach (var r in g.GetComponentsInChildren<Renderer>()) r.sharedMaterial = Resources.Load<Material>("Materials/body");
        var q = Quaternion.Euler(pitch, yaw, 0); cam.transform.SetPositionAndRotation(Room + at - q * Vector3.forward * dist, q); cam.fieldOfView = fov; cam.backgroundColor = back; var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4, name = key }; rt.Create();
        var sun = RenderSettings.sun.transform; var was = sun.rotation; sun.rotation = Quaternion.Euler(Light.Sun); bool fog = RenderSettings.fog; RenderSettings.fog = false; Light.Weather(false); cam.targetTexture = rt; cam.Render(); cam.targetTexture = null; Light.Weather(true); RenderSettings.fog = fog; sun.rotation = was; g.SetActive(false); Object.Destroy(g); return done[key] = rt;
    }
    static GameObject Stand(Guise who, string clip, float t, string weapon = null)
    {
        var model = who.model;
        var g = new GameObject("sitter"); g.transform.SetPositionAndRotation(Room, Quaternion.Euler(0, 180, 0)); var b = Object.Instantiate(Files.Model(model), g.transform, false); Puppet.Face(b.transform, who.face); Dye.Paint(b.transform, who); var c = Files.Clips(model).FirstOrDefault(x => x.name == clip); if (c) c.SampleAnimation(b, t * c.length);
        var shown = weapon switch { "sword_iron" or "sword_new" => "sword", "bow_new" => "bow", "staff_new" => "staff_star", "dagger_diff" or "dagger_new" => "dagger", "fist_test" or "fist_new" => "fist", _ => weapon }; if (shown != null && b.GetComponentsInChildren<Renderer>().All(r => r.name != shown)) Puppet.Arm(b.transform, shown); foreach (var r in b.GetComponentsInChildren<Renderer>()) if (r.name is not ("body" or "tool" or "look")) r.gameObject.SetActive(r.name == shown); return g;
    }
    static readonly Color Slate = new(.17f, .24f, .32f), Rust = new(.34f, .24f, .22f), Dark = new(.1f, .14f, .2f);
    // how high the face is and how far to stand off, for each kind of monster
    static readonly Dictionary<string, (float y, float d)> Beasts = new() { ["slime"] = (.45f, 3f), ["raptor"] = (.95f, 4.6f), ["server"] = (1.25f, 6.8f), ["tyrant"] = (2.5f, 9f), ["popup"] = (1f, 5f), ["crab"] = (.5f, 4.4f), ["glitch"] = (.95f, 4.9f), ["bug"] = (.5f, 4.4f), ["chat"] = (1f, 5f), ["serpent"] = (.95f, 5f), ["wisp"] = (1.1f, 4.9f), ["bot"] = (1.45f, 5.6f), ["mammoth"] = (1.3f, 6.6f), ["virus"] = (.75f, 4.2f), ["drone"] = (1.15f, 4.8f), ["shroom"] = (.65f, 3.6f), ["dragon"] = (2.2f, 10f) };
    public static Texture Face(Guise who)
    {
        var key = "face:" + who.Key; if (done.TryGetValue(key, out var t) && t) return t; bool mob = Beasts.TryGetValue(who.model, out var at); var (y, d) = mob ? at : (.98f, 1.75f);
        return Shoot(key, Stand(who, "idle", 0), new Vector3(0, y, 0), mob ? 35 : 16, 3, d, 24, 160, 160, mob ? Rust : Slate);
    }
    public static Texture Full(Guise who, string weapon) { var key = $"full:{who.Key}:{weapon}"; if (done.TryGetValue(key, out var t) && t) return t; return Shoot(key, Stand(who, "guard", 0, weapon), new Vector3(0, .7f, 0), 20, 6, 4.1f, 24, 392, 500, Slate); }
    public static Texture Item(string id)
    {
        var spec = Data.It(id); bool dyed = spec?.tint is { light: > 0 }; if (!dyed) id = Game.Shape(id); var key = "item:" + id; if (done.TryGetValue(key, out var t) && t) return t;
        if (id.StartsWith("suit_")) { return Shoot(key, Stand(new Guise(Game.Outfit(id), "knight", spec?.tint), "idle", 0), new Vector3(0, .5f, 0), 20, 6, 1.9f, 22, 112, 112, Dark); }
        var o = Game.Thing(id); var g = new GameObject("thing"); g.transform.position = Room; o.SetParent(g.transform, false); bool blade = Data.It(id)?.Weapon == true; if (blade) o.localRotation = Quaternion.Euler(0, 0, -42) * o.localRotation; var b = o.GetComponent<Renderer>().bounds; float s = Mathf.Max(b.size.x, b.size.y, b.size.z * .8f);
        return Shoot(key, g, b.center - Room, blade ? 180 : 205, blade ? 0 : 24, s * 2.9f, 24, 112, 112, Dark);
    }
    public static void Clear() { foreach (var t in done.Values) if (t) Object.Destroy(t); done.Clear(); }
}
