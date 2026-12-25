using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

/// Saved games: one file each in the folder the system keeps for this game. In a browser that folder is its own storage for this site.
[Serializable] public class Progress { public string id, url = ""; public int[] got; public bool done; }
[Serializable] public class Hero
{
    public string name = "Hero", job = "knight", town = "golang"; public int level = 1, xp, gold = 20; public float hp = 9999, mp = 9999; public List<Data.Stack> bag = new(); public Data.Stack weapon = new(), suit = new(); public List<Progress> quests = new(); public float x, z; public bool placed;
    public Progress Of(string id) => quests.Find(q => q.id == id);
    public static Hero Fresh(string name, string job = "knight") { var d = Data.HeroOf(job); var h = new Hero { name = name, job = d.id, weapon = new(d.weapon), suit = new(d.suit) }; h.bag.Add(new("potion_hp", 3)); h.bag.Add(new("warp", 2)); h.Tidy(); return h; }
    /// Puts right whatever a damaged or edited file may hold.
    public void Tidy()
    {
        name = string.IsNullOrWhiteSpace(name) ? "Hero" : name.Trim()[..Mathf.Min(14, name.Trim().Length)]; job = Data.HeroOf(job).id; town = Data.TownOf(town).id; level = Mathf.Clamp(level, 1, 99); xp = Mathf.Clamp(xp, 0, Data.Need(level) - 1); gold = Mathf.Clamp(gold, 0, 1000000000);
        Data.Stack Ok(Data.Stack s) { var i = Data.It(s?.id); return i == null ? new("", 0) : new(s.id, i.stack ? Mathf.Clamp(s.n, 1, 9999) : 1, Mathf.Clamp(s.r, 0, 3)); }
        bag = (bag ?? new()).Take(Game.Bag).Select(Ok).ToList(); while (bag.Count < Game.Bag) bag.Add(new("", 0)); weapon = Ok(weapon); suit = Ok(suit); if (weapon.Is && !Data.It(weapon.id).Weapon) weapon = new("", 0); if (suit.Is && !Data.It(suit.id).Suit) suit = new("", 0);
        quests = (quests ?? new()).Where(q => Data.Quests.Any(d => d.id == q.id)).GroupBy(q => q.id).Select(g => g.First()).ToList(); foreach (var q in quests) { var goals = Data.Q(q.id).goals; var had = q.got ?? Array.Empty<int>(); q.got = goals.Select((g, i) => i < had.Length ? Mathf.Clamp(had[i], 0, g.n) : 0).ToArray(); }
        if (float.IsNaN(hp)) hp = 9999; if (float.IsNaN(mp)) mp = 9999; if (float.IsNaN(x + z) || float.IsInfinity(x + z)) placed = false;
    }
}
[Serializable] public class Saved { public string id, hero; public bool auto; public long time; public Hero data; public DateTime When => DateTimeOffset.FromUnixTimeSeconds(time).LocalDateTime; }

public static class Saves
{
    public const bool Web =
#if UNITY_WEBGL && !UNITY_EDITOR
        true;
#else
        false;
#endif
    public static string Folder = Web ? "/idbfs/ai-quest/saves" : Path.Combine(Application.persistentDataPath, "saves");
    static string At(string id) => Path.Combine(Folder, id + ".json");
    public static string NewId() => Guid.NewGuid().ToString("N")[..12];
    public static bool Keep(Saved s)
    {
        try { Directory.CreateDirectory(Folder); if (Web) { File.WriteAllText(At(s.id), JsonUtility.ToJson(s)); return true; } var tmp = At(s.id) + ".new"; File.WriteAllText(tmp, JsonUtility.ToJson(s, true)); if (File.Exists(At(s.id))) File.Replace(tmp, At(s.id), null); else File.Move(tmp, At(s.id)); return true; }
        catch (Exception e) { Debug.LogWarning("SAVE " + e.Message); return false; }
    }
    public static void Drop(string id) { try { File.Delete(At(id)); } catch (Exception e) { Debug.LogWarning("SAVE " + e.Message); } }
    public static List<Saved> All()
    {
        var l = new List<Saved>(); if (!Directory.Exists(Folder)) return l;
        foreach (var f in Directory.GetFiles(Folder, "*.json")) try { var s = JsonUtility.FromJson<Saved>(File.ReadAllText(f)); if (s?.data == null) continue; s.id = Path.GetFileNameWithoutExtension(f); if (string.IsNullOrEmpty(s.hero)) s.hero = s.id; s.data.Tidy(); l.Add(s); } catch (Exception e) { Debug.LogWarning($"SAVE cannot read {Path.GetFileName(f)}: {e.Message}"); }
        return l.OrderByDescending(s => s.time).ToList();
    }
}
