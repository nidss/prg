using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Networking;

/// Models and lands, each in a file of its own beside the game, so that a browser only fetches what the town it goes to needs.
/// A Mac app reads them when they are asked for; the editor takes them from the project.
public static class Files
{
    static readonly Dictionary<string, AssetBundle> open = new();
    static string Folder => Application.streamingAssetsPath + "/files/";
    public static string Town(string id) => "land-" + id;

    /// Everything that a scene in this town will ask for.
    static HashSet<string> Needs(string town)
    {
        var l = new HashSet<string> { Town(town), "gear", "gear2", "arms", "swordsman", "zero", "mango", "commit" }; foreach (var h in Data.Heroes) { l.Add("look_" + h.id); l.Add(Game.Outfit(h.suit)); } foreach (var i in Data.Items) if (i.Suit) l.Add(Game.Outfit(i.id));
        foreach (var m in Data.Mobs) if (m.town == town) l.Add(m.rig); foreach (var p in Data.People) if (p.town == town) { var g = Guise.Of(p); l.Add(g.model); if (g.face != null) l.Add("look_" + g.face); } return l;
    }
    public static bool Have(string town) => !Saves.Web || Needs(town).All(open.ContainsKey);
    /// Fetches what is missing. Says how far it is, from 0 to 1, and in the end whether all of it came.
    public static IEnumerator Fetch(string town, Action<float> far, Action<bool> done)
    {
        var left = Needs(town).Where(n => !open.ContainsKey(n)).ToList(); int all = left.Count; var way = new List<(string n, UnityWebRequest r)>(); var tries = new Dictionary<string, int>(); bool ok = true; float got = 0;
        while (left.Count + way.Count > 0)
        {
            while (left.Count > 0 && way.Count < 6) { var n = left[0]; left.RemoveAt(0); var r = UnityWebRequestAssetBundle.GetAssetBundle(Folder + n); r.SendWebRequest(); way.Add((n, r)); }
            yield return null;
            for (int i = way.Count - 1; i >= 0; i--)
            {
                var (n, r) = way[i]; if (!r.isDone) continue; way.RemoveAt(i); var b = r.result == UnityWebRequest.Result.Success ? DownloadHandlerAssetBundle.GetContent(r) : null;
                if (b) { open[n] = b; got++; } else if ((tries[n] = tries.GetValueOrDefault(n) + 1) < 3) left.Add(n); else { Debug.LogWarning($"FILES {n}: {r.error}"); ok = false; } r.Dispose();
            }
            far((got + way.Sum(w => Mathf.Clamp01(w.r.downloadProgress))) / Mathf.Max(1, all));
        }
        done(ok);
    }
    /// Lets go of what only other towns use. Nothing of theirs may be on the scene any more.
    public static void Trim(string town) { var keep = Needs(town); foreach (var n in open.Keys.Where(n => !keep.Contains(n)).ToList()) { open[n].Unload(true); open.Remove(n); } }

#if UNITY_EDITOR
    static T[] All<T>(string file, string path) where T : UnityEngine.Object => UnityEditor.AssetDatabase.LoadAllAssetsAtPath(path).OfType<T>().Where(a => !a.name.StartsWith("__")).ToArray();
    static T One<T>(string file, string path) where T : UnityEngine.Object => UnityEditor.AssetDatabase.LoadAssetAtPath<T>(path);
#else
    static AssetBundle Of(string file) { if (open.TryGetValue(file, out var b)) return b; if (Saves.Web) throw new Exception("FILES not here: " + file); return open[file] = AssetBundle.LoadFromFile(Folder + file); }
    static T[] All<T>(string file, string path) where T : UnityEngine.Object => Of(file).LoadAssetWithSubAssets<T>(path);
    static T One<T>(string file, string path) where T : UnityEngine.Object => Of(file).LoadAsset<T>(path);
#endif
    public static GameObject Model(string name) => One<GameObject>(name, $"Assets/Models/{name}.fbx");
    public static GameObject Model(string name, string town) => One<GameObject>(Town(town), $"Assets/Models/{name}.fbx");
    public static AnimationClip[] Clips(string name) => All<AnimationClip>(name, $"Assets/Models/{name}.fbx");
    public static TextAsset Land(string town, string name) => One<TextAsset>(Town(town), $"Assets/World/{town}/{name}");
}
