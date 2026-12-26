using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;

/// Makes the pipeline, the materials and the scene from nothing, so that none of it has to be set by hand.
public static class Setup
{
    const string Art = "Assets/Art/", Mat = "Assets/Resources/Materials/";

    static T Keep<T>(T o, string path) where T : UnityEngine.Object
    {
        var old = AssetDatabase.LoadAssetAtPath<T>(path); if (old) { EditorUtility.CopySerialized(o, old); return old; }
        AssetDatabase.CreateAsset(o, path); return o;
    }
    static void Set(UnityEngine.Object o, params (string, object)[] all)
    {
        var s = new SerializedObject(o);
        foreach (var (n, v) in all)
        {
            var p = s.FindProperty(n); if (p == null) { Debug.LogWarning($"SETUP no property {n} on {o.GetType().Name}"); continue; }
            switch (v) { case bool b: p.boolValue = b; break; case int i: p.intValue = i; break; case float f: p.floatValue = f; break; case Vector3 w: p.vector3Value = w; break; case UnityEngine.Object r: p.objectReferenceValue = r; break; }
        }
        s.ApplyModifiedPropertiesWithoutUndo(); EditorUtility.SetDirty(o);
    }

    public static void Make()
    {
        Directory.CreateDirectory("Assets/Resources/Materials"); Directory.CreateDirectory("Assets/Scenes"); AssetDatabase.Refresh();
        PlayerSettings.colorSpace = ColorSpace.Linear; PlayerSettings.productName = "AI Quest"; PlayerSettings.companyName = "nidss"; PlayerSettings.defaultScreenWidth = 1440; PlayerSettings.defaultScreenHeight = 860; PlayerSettings.fullScreenMode = FullScreenMode.Windowed; PlayerSettings.resizableWindow = true; PlayerSettings.runInBackground = true;
        PlayerSettings.SetApplicationIdentifier(UnityEditor.Build.NamedBuildTarget.Standalone, "io.github.nidss.aiquest");

        var urp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(Art + "Pipeline.asset");
        if (!urp)
        {
            var r = ScriptableObject.CreateInstance<UniversalRendererData>(); r.postProcessData = AssetDatabase.LoadAssetAtPath<PostProcessData>("Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset"); AssetDatabase.CreateAsset(r, Art + "Renderer.asset");
            var t = typeof(UniversalRendererData).Assembly.GetTypes().First(x => x.Name == "ScreenSpaceAmbientOcclusion" && typeof(ScriptableRendererFeature).IsAssignableFrom(x));
            var ao = (ScriptableRendererFeature)ScriptableObject.CreateInstance(t); ao.name = "Shade in corners"; AssetDatabase.AddObjectToAsset(ao, r);
            Set(ao, ("m_Settings.Intensity", 1.6f), ("m_Settings.Radius", .28f), ("m_Settings.DirectLightingStrength", .15f), ("m_Settings.Falloff", 70f));
            r.rendererFeatures.Add(ao); AssetDatabase.TryGetGUIDAndLocalFileIdentifier(ao, out _, out long id); var so = new SerializedObject(r); var map = so.FindProperty("m_RendererFeatureMap"); if (map != null) { map.arraySize = 1; map.GetArrayElementAtIndex(0).longValue = id; so.ApplyModifiedPropertiesWithoutUndo(); }
            EditorUtility.SetDirty(r); urp = UniversalRenderPipelineAsset.Create(r); AssetDatabase.CreateAsset(urp, Art + "Pipeline.asset");
        }
        urp.supportsHDR = true; urp.msaaSampleCount = 4; urp.shadowDistance = 62; urp.shadowCascadeCount = 4; urp.supportsCameraDepthTexture = true;
        Set(urp, ("m_MainLightShadowmapResolution", 4096), ("m_SoftShadowsSupported", true), ("m_SoftShadowQuality", 3), ("m_Cascade4Split", new Vector3(.09f, .24f, .52f)), ("m_ShadowDepthBias", .6f), ("m_ShadowNormalBias", .5f), ("m_AdditionalLightsPerObjectLimit", 4), ("m_AdditionalLightsRenderingMode", 1));
        GraphicsSettings.defaultRenderPipeline = urp; for (int i = 0; i < QualitySettings.names.Length; i++) { QualitySettings.SetQualityLevel(i, false); QualitySettings.renderPipeline = urp; QualitySettings.vSyncCount = 1; QualitySettings.anisotropicFiltering = AnisotropicFiltering.ForceEnable; QualitySettings.skinWeights = SkinWeights.FourBones; }

        var sheet = AssetDatabase.LoadAssetAtPath<Texture2DArray>(Art + "surfaces.png"); var surface = Shader.Find("Game/Surface"); Debug.Log($"SETUP sheet {sheet?.depth} {sheet?.width} shader {surface?.isSupported}");
        Material M(string name, bool sides, Action<Material> more = null) { var m = new Material(surface) { name = name, enableInstancing = true }; m.SetTexture("_Surfaces", sheet); m.SetFloat("_AllSides", sides ? 1 : 0); if (sides) m.EnableKeyword("_ALLSIDES"); more?.Invoke(m); return Keep(m, Mat + name + ".mat"); }
        M("body", false); M("world", true, m => m.SetFloat("_Cull", 0)); M("plant", true, m => { m.SetFloat("_Sway", .05f); m.SetFloat("_Cull", 0); });
        var sky = Keep(new Material(Shader.Find("Game/Sky")) { name = "sky" }, Mat + "sky.mat");

        foreach (var n in new[] { "Ground", "Water", "Air" }) Keep(new Material(Shader.Find("Game/" + n)) { name = n.ToLower() }, Mat + n.ToLower() + ".mat");
        void Glow(string n, float shape, float dst, float src = 5) { var m = new Material(Shader.Find("Game/Glow")) { name = n }; m.SetFloat("_Shape", shape); m.SetFloat("_Dst", dst); m.SetFloat("_Src", src); Keep(m, Mat + n + ".mat"); }
        Glow("glow", 0, 1); Glow("veil", 0, 10); Glow("spark", 1, 1); Glow("dome", 2, 1); Glow("column", 3, 1); Glow("puff", 7, 10, 1); Glow("flash", 8, 1);
        var panel = ScriptableObject.CreateInstance<PanelSettings>(); panel.name = "panel"; panel.themeStyleSheet = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>("Assets/Resources/UI/theme.tss"); panel.scaleMode = PanelScaleMode.ScaleWithScreenSize; panel.referenceResolution = new Vector2Int(1440, 860); panel.screenMatchMode = PanelScreenMatchMode.MatchWidthOrHeight; panel.match = .5f; Keep(panel, "Assets/Resources/UI/panel.asset");

        var p = AssetDatabase.LoadAssetAtPath<VolumeProfile>("Assets/Resources/look.asset"); if (p) AssetDatabase.DeleteAsset("Assets/Resources/look.asset");
        p = ScriptableObject.CreateInstance<VolumeProfile>(); AssetDatabase.CreateAsset(p, "Assets/Resources/look.asset");
        T Add<T>() where T : VolumeComponent { var c = p.Add<T>(true); c.name = typeof(T).Name; AssetDatabase.AddObjectToAsset(c, p); return c; }
        var tone = Add<Tonemapping>(); tone.mode.value = TonemappingMode.Neutral;
        var bloom = Add<Bloom>(); bloom.threshold.value = 1.05f; bloom.intensity.value = .42f; bloom.scatter.value = .66f;
        var grade = Add<ColorAdjustments>(); grade.postExposure.value = .3f; grade.contrast.value = 16; grade.saturation.value = 5;
        var split = Add<SplitToning>(); split.shadows.value = new Color(.46f, .495f, .56f); split.highlights.value = new Color(.53f, .505f, .47f); split.balance.value = 8;   // cool shade, warm light
        var vig = Add<Vignette>(); vig.intensity.value = .2f; vig.smoothness.value = .5f;
        EditorUtility.SetDirty(p); AssetDatabase.SaveAssets();

        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); var game = Type.GetType("Main, Assembly-CSharp"); if (game != null) new GameObject("Main", game);
        RenderSettings.skybox = sky; EditorSceneManager.SaveScene(scene, "Assets/Scenes/Main.unity"); EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene("Assets/Scenes/Main.unity", true) };
        AssetDatabase.SaveAssets(); Debug.Log("SETUP done");
    }

    /// One file for each model and one for each land, made beside the project and copied in only while a build runs.
    static void Pack(BuildTarget to, Action build)
    {
        var l = new List<AssetBundleBuild>(); AssetBundleBuild B(string n, params string[] files) => new() { assetBundleName = n, assetNames = files }; var models = Directory.GetFiles("Assets/Models", "*.fbx").Select(f => Path.GetFileNameWithoutExtension(f)).ToList();
        foreach (var n in models.Where(n => !n.StartsWith("town-") && !n.StartsWith("nature-"))) l.Add(B(n, $"Assets/Models/{n}.fbx")); foreach (var n in models.Where(n => n.StartsWith("town-")).Select(n => n[5..])) l.Add(B(Files.Town(n), Directory.GetFiles("Assets/World/" + n).Where(f => !f.EndsWith(".meta")).Append($"Assets/Models/town-{n}.fbx").Append($"Assets/Models/nature-{n}.fbx").ToArray()));
        string made = "Library/Files/" + to, put = "Assets/StreamingAssets"; Directory.CreateDirectory(made); if (!BuildPipeline.BuildAssetBundles(made, l.ToArray(), BuildAssetBundleOptions.ChunkBasedCompression | BuildAssetBundleOptions.StrictMode, to)) throw new Exception("files not made"); AssetDatabase.DeleteAsset(put);
        try { Directory.CreateDirectory(put + "/files"); foreach (var b in l) File.Copy($"{made}/{b.assetBundleName}", $"{put}/files/{b.assetBundleName}", true); AssetDatabase.Refresh(); foreach (var b in l) Debug.Log($"PACK {new FileInfo($"{made}/{b.assetBundleName}").Length / 1024} kB {b.assetBundleName}"); build(); } finally { AssetDatabase.DeleteAsset(put); }
    }

    /// Draws with this pipeline from now on. Loaded afresh each time: a build unloads what was loaded before it, and nothing would be written down in its place.
    static void Use(string pipeline)
    {
        var a = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(Art + pipeline + ".asset"); if (!a) throw new Exception("no " + pipeline);
        GraphicsSettings.defaultRenderPipeline = a; for (int i = 0; i < QualitySettings.names.Length; i++) { QualitySettings.SetQualityLevel(i, false); QualitySettings.renderPipeline = a; } AssetDatabase.SaveAssets();
    }

    /// The game as a Mac app: -to path/AI Quest.app
    public static void Mac()
    {
        Use("Pipeline"); PlayerSettings.SplashScreen.show = false; PlayerSettings.defaultIsNativeResolution = false; foreach (var id in new[] { "arrow", "sword", "talk" }) { var t = (TextureImporter)AssetImporter.GetAtPath($"Assets/Resources/Cursors/{id}.png"); if (t.textureType != TextureImporterType.Cursor) { t.textureType = TextureImporterType.Cursor; t.SaveAndReimport(); } }
        UnityEditor.Build.Reporting.BuildReport r = null; Pack(BuildTarget.StandaloneOSX, () => r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { "Assets/Scenes/Main.unity" }, locationPathName = Arg("-to", "../build/AI Quest.app"), target = BuildTarget.StandaloneOSX }));
        Debug.Log($"SETUP build {r.summary.result} {r.summary.totalSize / 1048576} MB {r.summary.totalTime.TotalSeconds:0} s, errors {r.summary.totalErrors}"); if (r.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) EditorApplication.Exit(1);
    }

    /// The game as a page for browsers: -to folder. It draws with a lighter copy of the pipeline.
    public static void Web()
    {
        AssetDatabase.DeleteAsset(Art + "PipelineWeb.asset"); AssetDatabase.CopyAsset(Art + "Pipeline.asset", Art + "PipelineWeb.asset"); var light = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(Art + "PipelineWeb.asset");
        light.shadowDistance = 42; light.shadowCascadeCount = 2; light.msaaSampleCount = 2; Set(light, ("m_MainLightShadowmapResolution", 2048), ("m_Cascade2Split", .22f), ("m_SoftShadowQuality", 2));
        PlayerSettings.SplashScreen.show = false; PlayerSettings.WebGL.template = "PROJECT:Quest"; PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Gzip; PlayerSettings.WebGL.decompressionFallback = true; PlayerSettings.WebGL.exceptionSupport = WebGLExceptionSupport.ExplicitlyThrownExceptionsOnly; PlayerSettings.WebGL.dataCaching = true; PlayerSettings.WebGL.nameFilesAsHashes = true;
        PlayerSettings.SetGraphicsAPIs(BuildTarget.WebGL, new[] { GraphicsDeviceType.OpenGLES3 }); PlayerSettings.WebGL.initialMemorySize = 256; PlayerSettings.insecureHttpOption = InsecureHttpOption.AlwaysAllowed;   // it only ever asks the server it came from, which is plain http when tried out at home
        try
        {
            Use("PipelineWeb"); UnityEditor.Build.Reporting.BuildReport r = null; Pack(BuildTarget.WebGL, () => r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { "Assets/Scenes/Main.unity" }, locationPathName = Arg("-to", "../build/web"), target = BuildTarget.WebGL, targetGroup = BuildTargetGroup.WebGL }));
            Debug.Log($"SETUP web {r.summary.result} {r.summary.totalSize / 1048576} MB {r.summary.totalTime.TotalSeconds:0} s, errors {r.summary.totalErrors}"); foreach (var g in r.packedAssets.SelectMany(a => a.contents).GroupBy(c => (c.sourceAssetPath, c.type.Name)).Select(g => (g.Key, size: g.Sum(c => (long)c.packedSize))).OrderByDescending(g => g.size).Take(400)) Debug.Log($"PACKED {g.size / 1024} kB {g.Key.Name} {g.Key.sourceAssetPath}"); if (r.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) EditorApplication.Exit(1);
        }
        finally { PlayerSettings.insecureHttpOption = InsecureHttpOption.NotAllowed; Use("Pipeline"); }
    }

    public static string Arg(string name, string or) { var a = Environment.GetCommandLineArgs(); int i = Array.IndexOf(a, name); return i >= 0 ? a[i + 1] : or; }

    /// Pictures of one model in a small studio: -model name -views "clip,time,yaw,pitch,dist,height;…" -out folder -size 700x800
    public static void Shoot()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); Light.Daylight();
        string name = Arg("-model", "swordsman"), outp = Arg("-out", "/tmp"); var size = Arg("-size", "700x800").Split('x').Select(int.Parse).ToArray();
        var pre = Files.Model(name); var world = Arg("-mat", "body");
        GameObject Put() { var g = UnityEngine.Object.Instantiate(pre); g.transform.rotation = Quaternion.Euler(0, 180, 0) * g.transform.rotation; foreach (var r in g.GetComponentsInChildren<Renderer>()) r.sharedMaterials = r.sharedMaterials.Select(_ => Resources.Load<Material>("Materials/" + world)).ToArray(); return g; }
        var go = Put(); foreach (var r in go.GetComponentsInChildren<Renderer>()) { var me = r is SkinnedMeshRenderer s ? s.sharedMesh : r.GetComponent<MeshFilter>().sharedMesh; Debug.Log($"SHOOT {r.name} {me.triangles.Length / 3} tris {me.vertexCount} verts bounds {r.bounds}"); }
        var clips = Files.Clips(name); Debug.Log("SHOOT clips " + string.Join(" ", clips.Select(c => c.name + ":" + c.length.ToString("0.00"))));
        var floor = GameObject.CreatePrimitive(PrimitiveType.Plane); floor.transform.localScale = Vector3.one * 5; var fm = new Material(Shader.Find("Universal Render Pipeline/Lit")); fm.color = new Color(.42f, .5f, .36f); fm.SetFloat("_Smoothness", .1f); floor.GetComponent<Renderer>().sharedMaterial = fm;
        var cam = Light.Camera(); int n = 0;
        foreach (var v in Arg("-views", "idle,0,20,8,3,.6").Split(';'))
        {
            var a = v.Split(','); float F(int i) => float.Parse(a[i], System.Globalization.CultureInfo.InvariantCulture); UnityEngine.Object.DestroyImmediate(go); go = Put(); var clip = clips.FirstOrDefault(c => c.name == a[0]); var turn = go.transform.rotation; if (clip) clip.SampleAnimation(go, F(1) * clip.length); go.transform.rotation = turn;
            var q = Quaternion.Euler(F(3), F(2), 0); cam.transform.SetPositionAndRotation(new Vector3(0, F(5), 0) - q * Vector3.forward * F(4), q); cam.fieldOfView = 28; Save(cam, size[0], size[1], $"{outp}/{name}{n++:00}.png");
        }
    }

    /// A row of living things: -models a,b,c -clip idle -t .2 -step 1.2
    public static void Row()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); Light.Daylight(); var size = Arg("-size", "2000x700").Split('x').Select(int.Parse).ToArray(); float N(string q) => float.Parse(q, System.Globalization.CultureInfo.InvariantCulture); var floor = GameObject.CreatePrimitive(PrimitiveType.Plane); floor.transform.localScale = Vector3.one * 12; var fm = new Material(Shader.Find("Universal Render Pipeline/Lit")); fm.color = new Color(.36f, .42f, .3f); fm.SetFloat("_Smoothness", .1f); floor.GetComponent<Renderer>().sharedMaterial = fm;
        var names = Arg("-models", "").Split(','); float step = N(Arg("-step", "1.2")), yaw = N(Arg("-turn", "165")); var clipsAt = Arg("-clip", "idle").Split(',');
        Data.Load("en"); var mobs = Data.Mobs; Dye.Clear(); for (int i = 0; i < names.Length; i++) { var mob = mobs.FirstOrDefault(m => m.id == names[i]); if (mob != null) names[i] = mob.rig; var g = UnityEngine.Object.Instantiate(Files.Model(names[i])); if (mob != null) { g.transform.localScale *= mob.scale > 0 ? Mathf.Min(1, mob.scale) : 1; Dye.Paint(g.transform, Guise.Of(mob)); } foreach (var r in g.GetComponentsInChildren<Renderer>()) r.sharedMaterial = Resources.Load<Material>("Materials/body"); var c = Files.Clips(names[i]).FirstOrDefault(q => q.name == clipsAt[i % clipsAt.Length]); if (c) c.SampleAnimation(g, N(Arg("-t", "0")) * c.length); var box = new GameObject(); g.transform.SetParent(box.transform, false); box.transform.SetPositionAndRotation(new((i - (names.Length - 1) / 2f) * step, 0, 0), Quaternion.Euler(0, yaw, 0)); }
        var cam = Light.Camera(); var a = Arg("-cam", "0,8,8,.6").Split(',').Select(N).ToArray(); var q2 = Quaternion.Euler(a[1], a[0], 0); cam.transform.SetPositionAndRotation(new Vector3(0, a[3], 0) - q2 * Vector3.forward * a[2], q2); cam.fieldOfView = 26; Save(cam, size[0], size[1], Arg("-out", "/tmp") + "/" + Arg("-name", "row") + ".png");
    }

    /// Pictures of whole lands: -town a,b -cam "yaw,pitch,dist,x,z;…"
    public static void Land()
    {
        Data.Load("en"); var size = Arg("-size", "1500x850").Split('x').Select(int.Parse).ToArray(); float N(string q) => float.Parse(q, System.Globalization.CultureInfo.InvariantCulture);
        foreach (var town in Arg("-town", "golang").Split(','))
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); Data.Go(town); Light.Daylight(town == "golang" ? null : Data.Zone.look); var w = World.Make(); int n = 0;
            foreach (var v in Arg("-cam", "0,24,12,0,-36").Split(';')) { var a = v.Split(',').Select(N).ToArray(); var cam = Light.Camera(); var q = Quaternion.Euler(a[1], a[0], 0); var at = w.On(a[3], a[4]) + Vector3.up; cam.transform.SetPositionAndRotation(at - q * Vector3.forward * a[2], q); w.Tick(cam.transform.position, cam.transform.position); Save(cam, size[0], size[1], $"{Arg("-out", "/tmp")}/{Arg("-name", "land")}{town}{n++}.png", () => w.Draw(cam.transform.position)); UnityEngine.Object.DestroyImmediate(cam.gameObject); }
        }
    }

    /// Every piece of a file side by side: -model town-golang -at "house_a,-10,0;hall,4,13" -cam "yaw,pitch,dist,x,y,z"
    public static void Lay()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); Light.Daylight(); var size = Arg("-size", "1500x850").Split('x').Select(int.Parse).ToArray(); var floor = GameObject.CreatePrimitive(PrimitiveType.Plane); floor.transform.localScale = Vector3.one * 12; var fm = new Material(Shader.Find("Universal Render Pipeline/Lit")); fm.color = new Color(.36f, .42f, .3f); fm.SetFloat("_Smoothness", .1f); floor.GetComponent<Renderer>().sharedMaterial = fm;
        var pre = Files.Model(Arg("-model", "")); float N(string q) => float.Parse(q, System.Globalization.CultureInfo.InvariantCulture); int i = 0;
        var at = Arg("-at", "").Split(';', StringSplitOptions.RemoveEmptyEntries).Select(a => a.Split(',')).ToDictionary(a => a[0]);
        foreach (var f in pre.GetComponentsInChildren<MeshFilter>())
        {
            if (at.Count > 0 && !at.ContainsKey(f.name)) continue; var go = UnityEngine.Object.Instantiate(f.gameObject); go.GetComponent<Renderer>().sharedMaterial = Resources.Load<Material>("Materials/" + Arg("-mat", "world"));
            go.transform.position = at.Count > 0 ? new Vector3(N(at[f.name][1]), at[f.name].Length > 3 ? N(at[f.name][3]) : 0, N(at[f.name][2])) : new Vector3(i % 7 * 5 - 15, 0, i / 7 * 6); go.transform.rotation = f.transform.rotation; i++; Debug.Log($"SHOOT {f.name} {f.transform.localScale} {f.transform.eulerAngles} {go.GetComponent<Renderer>().bounds.size}");
        }
        int n = 0; foreach (var v in Arg("-cam", "-10,24,47,3,2,4").Split(';')) { var a = v.Split(',').Select(N).ToArray(); var cam = Light.Camera(); var q = Quaternion.Euler(a[1], a[0], 0); cam.transform.SetPositionAndRotation(new Vector3(a[3], a[4], a[5]) - q * Vector3.forward * a[2], q); cam.fieldOfView = 36; Save(cam, size[0], size[1], $"{Arg("-out", "/tmp")}/lay{n++}.png"); UnityEngine.Object.DestroyImmediate(cam.gameObject); }
    }

    public static void Save(Camera cam, int w, int h, string path, Action again = null)
    {
        var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 1 }; cam.targetTexture = rt; cam.Render(); again?.Invoke(); cam.Render();
        RenderTexture.active = rt; var t = new Texture2D(w, h, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, w, h), 0, 0); t.Apply(); File.WriteAllBytes(path, t.EncodeToPNG()); cam.targetTexture = null; RenderTexture.active = null; Debug.Log("SHOOT saved " + path);
    }
}
