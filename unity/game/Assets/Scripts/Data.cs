using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

/// The words and numbers of the game, written by unity/tools/export.mjs from the web version.
public static class Data
{
    [Serializable] public class Stack { public string id = ""; public int n = 1, r; public bool Is => !string.IsNullOrEmpty(id); public Stack() { } public Stack(string id, int n = 1, int r = 0) { this.id = id; this.n = n; this.r = r; } }
    [Serializable] public class Tint { public float hue, sat, light; }
    [Serializable] public class Item { public string id, name, text, slot, shot; public int price, level; public string model; public Tint tint; public float atk, def, hp, mp, range, speed, heal, mana; public bool stack, home; public bool Weapon => slot == "weapon"; public bool Suit => slot == "suit"; public bool Worn => !string.IsNullOrEmpty(slot); }
    [Serializable] public class Rare { public string name, color; public float k; }
    [Serializable] public class Den { public float x, z, r; public int n; }
    [Serializable] public class Loot { public string id; public float p; }
    [Serializable] public class Mob { public string id, town, name, rig, greets, falls; public int level, hp, atk, xp; public int[] gold; public float speed, range, every, sight, scale, size, tall, respawn; public bool boss, angry; public Tint tint; public Den[] zone; public Loot[] loot; }
    [Serializable] public class Face { public string hair, hairColor, eyes, top, legs, suit, cape; }
    [Serializable] public class Person { public string id, town, name, job, hello, weapon; public Face look; public float x, z, turn; public bool shop; }
    [Serializable] public class Goal { public string kind, what, text; public int n; }
    [Serializable] public class Quest { public string id, town, from, to, after, name, text, done; public int level, xp, gold; public Goal[] goals; public Stack[] items; public string End => string.IsNullOrEmpty(to) ? from : to; }
    [Serializable] public class Ask { public string q, why; public string[] a; }
    [Serializable] public class Asks { public string id; public Ask[] list; }
    [Serializable] public class Skill { public string id, name, text, color, icon; public float reach, mp, cd; public int level; }
    [Serializable] public class Trait { public string name, text; }
    [Serializable] public class Job { public string id; public Trait trait; public Skill[] skills; }
    [Serializable] public class Hero { public string id, name, weapon, suit; }
    [Serializable] public class Places { public string meadow, watch, west, east, ruin; }
    [Serializable] public class Water { public string kind, deep, shallow, foam; }
    [Serializable] public class Sky { public string low, high, fog, sun, up, down; public float near, far, power, fill; }
    [Serializable] public class Air { public float fall, drift, size; public int n; public bool glow; public string color, color2; }
    [Serializable] public class Look { public Water water; public Sky sky; public Air air; public string pave, ruin, edge, accent; public int paving; public float grass, coast; }
    [Serializable] public class Town { public string id, name, topic, subject, shop; public Places places; public int[] level; public Look look; public string[] mobs, stock, chat; public Ask[] claims; }
    [Serializable] public class Bot { public string name, weapon; }
    [Serializable] public class Word { public string en, text; }
    [Serializable] class All { public Town[] zones; public Item[] items; public Rare[] rarity; public Hero[] heroes; public Mob[] mobs; public Person[] people; public Quest[] quests; public Asks[] ask; public Bot[] bots; public Job[] jobs; public Word[] ui; }

    static All all; static Dictionary<string, Item> items; static Dictionary<string, string> words;
    public static string Lang = "th";
    /// The town one is in, and all ten.
    public static Town Zone { get; private set; } public static Town TownOf(string id) => all.zones.FirstOrDefault(z => z.id == id) ?? all.zones[0]; public static void Go(string id) => Zone = TownOf(id);
    public static Town[] Zones => all.zones; public static Rare[] Rarity => all.rarity; public static Hero[] Heroes => all.heroes; public static Item[] Items => all.items; public static Mob[] Mobs => all.mobs; public static Person[] People => all.people; public static Quest[] Quests => all.quests;
    public static Ask[] Claims => Zone.claims; public static Town Here => Zone; public static string[] Chatter => Zone.chat; public static Bot[] Bots => all.bots; public static Job JobOf(string id) => all.jobs.FirstOrDefault(j => j.id == id) ?? all.jobs[0]; public static Hero HeroOf(string id) => all.heroes.FirstOrDefault(h => h.id == id) ?? all.heroes[0];
    public static Item It(string id) => items.TryGetValue(id ?? "", out var i) ? i : null;
    public static Mob M(string id) => all.mobs.First(m => m.id == id);
    public static Quest Q(string id) => all.quests.First(q => q.id == id);
    public static Person Who(string id) => all.people.First(p => p.id == id);
    public static Ask[] Questions(string id) => all.ask.First(a => a.id == id).list;
    public static int Need(int level) => Mathf.RoundToInt(55 * Mathf.Pow(level, 1.55f));
    public static Color Hex(string s) => ColorUtility.TryParseHtmlString(s, out var c) ? c : Color.white;

    // What only this version says
    static readonly Dictionary<string, string> Own = new()
    {
        ["On the way to {0}..."] = "กำลังเดินทางไป {0}...", ["That town could not be fetched. Check the connection and try again."] = "โหลดเมืองนี้ไม่สำเร็จ เช็กอินเทอร์เน็ตแล้วลองใหม่", ["You arrive in {0}."] = "มาถึง {0} แล้ว",
        ["Saves stay on this computer. The game also saves by itself while you play. When you come back you can choose which one to play."] = "เซฟเก็บไว้ในเครื่องนี้ ระหว่างเล่นเกมจะเซฟให้เองด้วย กลับมาเล่นอีกครั้งจะเลือกเซฟได้",
        ["Could not save to this computer."] = "เซฟลงเครื่องไม่ได้", ["Quit"] = "ออกจากเกม", ["Show the save folder"] = "เปิดโฟลเดอร์เซฟ", ["Start"] = "เริ่มเล่น", ["What is your name?"] = "ตั้งชื่อตัวละคร", ["Choose a class"] = "เลือกอาชีพ", ["Hidden"] = "ล่องหน", ["Faster"] = "เร่งความเร็ว", ["The portal"] = "ประตูวาร์ป", ["Worn"] = "สวมอยู่", ["Full screen"] = "เต็มจอ", ["Sound"] = "เสียง",
    };
    public static void Load(string lang)
    {
        Lang = lang == "en" ? "en" : "th"; all = JsonUtility.FromJson<All>(Resources.Load<TextAsset>("Data/" + Lang).text); items = all.items.ToDictionary(i => i.id); words = all.ui.ToDictionary(w => w.en, w => w.text); Go(Zone?.id);
        if (Lang == "th") foreach (var (k, v) in Own) words[k] = v;
    }
    /// The text in the chosen language, with {0} and {1} filled in.
    public static string T(string en, params object[] a) { var s = words.TryGetValue(en, out var t) ? t : en; for (int i = 0; i < a.Length; i++) s = s.Replace("{" + i + "}", Convert.ToString(a[i], System.Globalization.CultureInfo.InvariantCulture)); return s; }
}
