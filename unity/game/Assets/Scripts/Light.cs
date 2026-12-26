using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

/// Sun, sky, haze and the camera that sees them.
public static class Light
{
    public static readonly Vector3 Sun = new(38, 34, 0);
    static Color Hex(string s) => Data.Hex(s);
    /// For each material: size of one tile in metres, how deep its pattern is, how rough and how metallic it is.
    static readonly Vector4[] Kinds = {
        new(0.5f, 0.3f, 0.62f, 0),  // plain
        new(0.09f, 0.35f, 0.5f, 0),  // skin
        new(0.13f, 0.8f, 0.86f, 0),  // cloth
        new(0.16f, 0.9f, 0.56f, 0),  // leather
        new(0.3f, 0.45f, 0.3f, 1),  // metal
        new(0.2f, 0.55f, 0.56f, 0),  // hair
        new(1.4f, 0.8f, 0.86f, 0),  // plaster
        new(1.6f, 1, 0.8f, 0),  // stone
        new(0.9f, 0.9f, 0.7f, 0),  // wood
        new(1.8f, 1, 0.72f, 0),  // roof
        new(0.9f, 1.1f, 0.7f, 0),  // leaf
        new(0.55f, 0.9f, 0.52f, 0),  // hide
        new(2, 0.12f, 0.06f, 0),  // glass
        new(1, 0, 0.1f, 0),  // eye
        new(0.7f, 0.6f, 0.16f, 0),  // jelly
        new(0.8f, 1.2f, 0.88f, 0),  // bark
        new(1.5f, 1.1f, 0.92f, 0),  // grass
        new(2.2f, 1, 0.93f, 0),  // soil
        new(1.6f, 0.8f, 0.9f, 0),  // sand
        new(2.4f, 1, 0.74f, 0)  // paving
    };
    /// Goldport's light was set by hand; the other towns make theirs from a few colours.
    public static UnityEngine.Light Daylight(Data.Look look = null)
    {
        Shader.SetGlobalVectorArray("_Kinds", Kinds); var go = new GameObject("Sun"); go.transform.eulerAngles = Sun; var l = go.AddComponent<UnityEngine.Light>(); l.type = LightType.Directional; l.color = new Color(1f, .92f, .78f); l.intensity = 3.35f; l.shadows = LightShadows.Soft; l.shadowStrength = .93f; go.AddComponent<UniversalAdditionalLightData>();
        RenderSettings.sun = l; RenderSettings.skybox = look == null ? Resources.Load<Material>("Materials/sky") : new Material(Resources.Load<Material>("Materials/sky")); RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = new Color(.58f, .72f, .97f) * .92f; RenderSettings.ambientEquatorColor = new Color(.6f, .62f, .64f) * .7f; RenderSettings.ambientGroundColor = new Color(.38f, .34f, .28f) * .75f;
        RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom; RenderSettings.customReflectionTexture = Mirror(look); RenderSettings.reflectionIntensity = .9f;
        RenderSettings.fog = true; RenderSettings.fogMode = FogMode.ExponentialSquared; RenderSettings.fogDensity = .0045f; RenderSettings.fogColor = new Color(.69f, .81f, .92f);
        if (look != null) Turn(look, l); Shader.SetGlobalTexture("_Noise", Noise); Weather(true); Shader.SetGlobalVector("_Glare", (Vector4)(l.color.linear * .42f)); Shader.SetGlobalFloat("_Flares", 0); var v = new GameObject("Look").AddComponent<Volume>(); v.isGlobal = true; v.sharedProfile = Resources.Load<VolumeProfile>("look"); return l;
    }

    /// Shadows of clouds and haze near the ground. Not for portraits and maps.
    public static void Weather(bool on) => Shader.SetGlobalVector("_Weather", on ? new Vector4(1, 1, 0, 0) : Vector4.zero);

    /// Four kinds of cloudiness, coarse to fine, that repeat without a seam: for clouds, wind, water, smoke and fire.
    static Texture2D noise; static Texture2D Noise
    {
        get
        {
            if (noise) return noise; const int n = 128; var r = new System.Random(7); var dots = new float[4096]; for (int i = 0; i < dots.Length; i++) dots[i] = (float)r.NextDouble(); var c = new Color32[n * n];
            float At(float x, float y, int cells, int seed) { int i = (int)x, j = (int)y; float u = x - i, v = y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); float D(int a, int b) => dots[((a % cells) * 57 + (b % cells) * 131 + seed) & 4095]; return Mathf.Lerp(Mathf.Lerp(D(i, j), D(i + 1, j), u), Mathf.Lerp(D(i, j + 1), D(i + 1, j + 1), u), v); }
            byte Mix(int x, int y, int cells, int seed) { float s = 0, a = .5f, all = 0; for (int o = 0; o < 4 && cells << o <= n / 2; o++, a *= .5f) { s += a * At(x / (float)n * (cells << o), y / (float)n * (cells << o), cells << o, seed + o * 977); all += a; } return (byte)(Mathf.Clamp01((s / all - .5f) * 1.5f + .5f) * 255); }
            for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) c[y * n + x] = new Color32(Mix(x, y, 4, 11), Mix(x, y, 8, 301), Mix(x, y, 16, 1501), Mix(x, y, 32, 2203));
            noise = new Texture2D(n, n, TextureFormat.RGBA32, true, true) { name = "noise", wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear }; noise.SetPixels32(c); noise.Apply(true, true); return noise;
        }
    }

    static void Turn(Data.Look look, UnityEngine.Light sun)
    {
        var s = look.sky; Color low = Hex(s.low), high = Hex(s.high), up = Hex(s.up), down = Hex(s.down); sun.color = Color.Lerp(Color.white, Hex(s.sun), .65f); sun.intensity = 3.25f * s.power / 2.8f; float k = s.fill / 2.1f;
        RenderSettings.ambientSkyColor = Color.Lerp(up, high, .3f) * .84f * k; RenderSettings.ambientEquatorColor = Color.Lerp(up, down, .5f) * .63f * k; RenderSettings.ambientGroundColor = down * .5f * k; RenderSettings.fogColor = Color.Lerp(Hex(s.fog), low, .4f); RenderSettings.fogDensity = .0045f * 175 / s.far;
        var m = RenderSettings.skybox; m.SetColor("_Low", low); m.SetColor("_Mid", Color.Lerp(low, high, .6f)); Color.RGBToHSV(high, out var h, out var c, out var v); m.SetColor("_Top", Color.HSVToRGB(h, Mathf.Min(1, c * 1.15f), v * .72f)); m.SetColor("_Lit", Color.Lerp(Color.white, Hex(s.sun), .7f) * Color.Lerp(low, Color.white, .6f)); m.SetColor("_Shade", Color.Lerp(low, high, .45f)); m.SetFloat("_Cloud", s.far < 150 ? .62f : .46f);
    }

    /// What shiny things reflect: a sky with a bright patch and dim ground, soft enough to look like a room of light.
    static Cubemap Mirror(Data.Look look)
    {
        Color low = new(.95f, .95f, .92f), high = new(.34f, .54f, .86f), near = new(.42f, .42f, .38f), deep = new(.2f, .19f, .16f), gleam = new(1, .93f, .8f); if (look != null) { low = Hex(look.sky.low); high = Hex(look.sky.high); near = Hex(look.sky.down) * .75f; deep = near * .45f; gleam = Hex(look.sky.sun); }
        const int n = 64; var c = new Cubemap(n, TextureFormat.RGBAHalf, true); var sun = Quaternion.Euler(Sun) * Vector3.back;
        for (int f = 0; f < 6; f++) for (int y = 0; y < n; y++) for (int x = 0; x < n; x++)
        {
            float u = (x + .5f) / n * 2 - 1, v = 1 - (y + .5f) / n * 2; var d = (f switch { 0 => new Vector3(1, v, -u), 1 => new Vector3(-1, v, u), 2 => new Vector3(u, 1, -v), 3 => new Vector3(u, -1, v), 4 => new Vector3(u, v, 1), _ => new Vector3(-u, v, -1) }).normalized;
            var k = d.y > 0 ? Color.Lerp(low, high, Mathf.Pow(d.y, .6f)) : Color.Lerp(near, deep, -d.y * 2);
            k += gleam * (Mathf.Pow(Mathf.Max(0, Vector3.Dot(d, sun)), 60) * 5); c.SetPixel((CubemapFace)f, x, y, k);
        }
        c.Apply(true); c.SmoothEdges(1); return c;
    }

    public static Camera Camera()
    {
        var go = new GameObject("Camera") { tag = "MainCamera" }; var c = go.AddComponent<Camera>(); c.fieldOfView = 42; c.nearClipPlane = .1f; c.farClipPlane = 400; c.allowHDR = true; c.allowMSAA = true; go.AddComponent<AudioListener>();
        var d = go.AddComponent<UniversalAdditionalCameraData>(); d.renderPostProcessing = true; d.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing; return c;
    }
}
