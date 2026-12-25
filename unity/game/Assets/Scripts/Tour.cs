using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Networking;
using UnityEngine.UIElements;

/// A test player: started with -tour folder it plays the game by itself, takes pictures and writes down what happened.
/// It keeps its saves in that folder, away from the player's own.
public class Tour : MonoBehaviour
{
    static string folder; static bool part2; static string town; static int crossed; Main m => Main.It; Game g => m.game; int shots; readonly List<float> times = new(); bool timing;
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)] static void Before() { var a = Args(); int j = Array.IndexOf(a, "-saves"); if (j >= 0) Saves.Folder = a[j + 1]; int i = Array.IndexOf(a, "-tour"); if (i < 0) return; folder = Saves.Web ? "/idbfs/tour/" + a[i + 1] : a[i + 1]; int k = Array.IndexOf(a, "-town"); if (k >= 0) town = a[k + 1]; Directory.CreateDirectory(folder); Saves.Folder = Path.Combine(folder, "saves"); if (Directory.Exists(Saves.Folder)) Directory.Delete(Saves.Folder, true); }
    void Start() { if (folder == null) { Destroy(this); return; } Application.logMessageReceived += Wrong; StartCoroutine(Array.IndexOf(Args(), "-bench") >= 0 ? Bench() : part2 ? Again() : town != null ? Visit() : Play()); }
    void OnDestroy() => Application.logMessageReceived -= Wrong;
    static readonly HashSet<string> seen = new(); void Wrong(string t, string at, LogType k) { if (k is LogType.Error or LogType.Exception && seen.Add(t)) Say("WRONG " + t + " | " + at.Replace("\n", " < ")); }
    /// In a browser the address holds the arguments (?tour=name&town=css&for=60), and only on this computer: words and pictures go back to the server the page came from.
    static string[] Args()
    {
        if (!Saves.Web) return Environment.GetCommandLineArgs(); var u = new Uri(Application.absoluteURL); if (!u.Host.EndsWith("localhost")) return Array.Empty<string>();
        return u.Query.TrimStart('?').Split('&', StringSplitOptions.RemoveEmptyEntries).SelectMany(x => { var p = x.Split('=', 2); return p.Length > 1 ? new[] { "-" + p[0], Uri.UnescapeDataString(p[1]) } : new[] { "-" + p[0] }; }).ToArray();
    }
    static void Post(string file, byte[] data) { var r = new UnityWebRequest(new Uri(new Uri(Application.absoluteURL), "/tour/" + folder.Split('/')[^1] + "/" + file).ToString(), "POST") { uploadHandler = new UploadHandlerRaw(data) }; r.SendWebRequest().completed += _ => r.Dispose(); }
    static void Say(string t) { if (Saves.Web) { Post("tour.txt", System.Text.Encoding.UTF8.GetBytes($"{Time.realtimeSinceStartup,6:0.0} {t}\n")); return; } File.AppendAllText(Path.Combine(folder, "tour.txt"), $"{Time.realtimeSinceStartup,6:0.0} {t}\n"); }
    void Update() { if (timing) times.Add(Time.unscaledDeltaTime * 1000); }
    IEnumerator Shot(string name) { yield return new WaitForEndOfFrame(); var t = ScreenCapture.CaptureScreenshotAsTexture(); var file = $"{shots++:00}-{name}.png"; if (Saves.Web) Post(file, t.EncodeToPNG()); else File.WriteAllBytes(Path.Combine(folder, file), t.EncodeToPNG()); Destroy(t); }
    IEnumerator Wait(float s) { yield return new WaitForSecondsRealtime(s); }
    void Speed(string where) { timing = false; if (times.Count == 0) return; times.Sort(); Say($"FRAME {where}: middle {times[times.Count / 2]:0.0} ms, worst 1% {times[(int)(times.Count * .99f)]:0.0} ms, longest {times[^1]:0.0} ms, {times.Count} frames"); times.Clear(); }
    VisualElement Find(string text) => m.ui.root.Query<Label>().Where(l => l.text == text && l.panel != null && l.resolvedStyle.display != DisplayStyle.None).ToList().LastOrDefault();
    bool Press(string text) { var e = Find(text); if (e == null) return false; while (e != null && e.pickingMode != PickingMode.Position) e = e.parent; if (e == null) return false; using var c = ClickEvent.GetPooled(); c.target = e; e.SendEvent(c); return true; }
    bool PressFrom(params string[] any) => any.Any(Press);
    string T(string s) => Data.T(s);

    IEnumerator Play()
    {
        Say($"START {Data.Lang} {Screen.width}x{Screen.height} {SystemInfo.graphicsDeviceName}"); yield return Wait(2.5f); var a = Args(); int jobAt = Array.IndexOf(a, "-job"); if (Array.IndexOf(a, "-skills") is var q and > 0) { yield return Skills(a[q + 1].Split(',')); Say("END"); Application.Quit(); yield break; }
        if (jobAt > 0) { if (!Press(T(Data.HeroOf(a[jobAt + 1]).name))) Say("WRONG no class to press"); yield return Wait(1); } yield return Shot("title"); if (!Press(T("Start"))) Say("WRONG no start button"); yield return Wait(1.6f); yield return Shot("help"); m.ui.Close(); times.Clear(); timing = true; yield return Wait(3); Speed("town, standing"); yield return Shot("town");
        // Pointing: does the mouse find people, monsters and ground?
        foreach (var u in g.All) { if (u == g.me || u.dead) continue; var p = m.cam.WorldToScreenPoint(u.Chest); if (p.z < 1 || p.z > 25 || p.x < 0 || p.y < 0 || p.x > Screen.width || p.y > Screen.height) continue; var (found, _) = m.Under(p); Say($"POINT {u.name}: {(found == u ? "found" : found?.name ?? "nothing")}"); } var (_, ground) = m.Under(new Vector2(Screen.width * .5f, Screen.height * .2f)); Say($"POINT ground {ground}");
        bool Over(float x, float y) => m.ui.Over(new Vector2(Screen.width * x, Screen.height * y)); Say($"MOUSE free middle {!Over(.5f, .5f)}, free ground {!Over(.3f, .4f)}, on skill 1 {Over(.345f, .073f)}, on map {Over(.927f, .88f)}, on quest {Over(.9f, .635f)}");
        var from = g.me.pos; m.Forced = Vector3.forward; timing = true; yield return Wait(.9f); yield return Shot("run"); yield return Wait(1); m.Forced = Vector3.zero; Speed("town, running"); Say($"RUN {Unit.Flat(from, g.me.pos):0.0} m in 1.9 s"); yield return Wait(.5f);
        foreach (var id in new[] { "bag", "map", "save", "log" }) { m.ui.Toggle(id); yield return Wait(.4f); yield return Shot(id); m.ui.Close(); }
        yield return Quests(); yield return Shot("end"); g.target = null; var slime = g.mobs.OrderBy(x => Unit.Flat(x.pos, g.me.pos)).First(x => !x.dead && x.spec.id == "slime"); m.game.me.Place(slime.pos + Vector3.back * 4, 0); yield return Wait(1.2f); yield return Shot("slimes"); float yaw = m.yaw, far = m.far, pitch = m.pitch; g.me.Place(World.It.Start, 0);
        foreach (var (w, s) in new[] { ("sword_iron", "suit_new_knight"), ("sword_rune", "suit_knight"), ("staff_star", "suit_mage"), ("dagger_diff", "suit_shadow"), ("fist_test", "suit_brawler"), ("bow", "suit_ranger") }) { if (Data.It(w) == null || Data.It(s) == null) { Say($"WRONG no {w} or {s}"); continue; } g.s.weapon = new(w); g.s.suit = new(s); g.Dress(); m.yaw = 200; m.far = 3; m.pitch = 8; g.me.Puppet.Ready = true; g.Stop(); g.target = null; typeof(Game).GetField("fight", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).SetValue(g, 5f); yield return Wait(1.1f); yield return Shot("hold-" + w); g.me.Puppet.Strike(); yield return Wait(.2f); yield return Shot("hit-" + w); } m.yaw = yaw; m.far = far; m.pitch = pitch; if (Array.IndexOf(Args(), "-short") < 0) { Say("SAVE " + g.Save(Saves.NewId()) + " files " + Saves.All().Count); part2 = true; Main.Language(); } else { Say("END"); Application.Quit(); }
    }
    static bool Mine(Data.Quest q) => q.town == Data.Zone.id;
    /// One of the other towns: a hero of the right level walks to the portal, picks the town, looks around and plays all its quests.
    IEnumerator Visit()
    {
        var a = Args(); int at = Array.IndexOf(a, "-job"); var job = at > 0 ? a[at + 1] : "knight"; var want = Data.TownOf(town);
        if (crossed == 0)
        {
            crossed = 1; yield return Wait(2); var h = Hero.Fresh("Hero", job); h.level = want.level[0]; h.gold = 400; var kind = h.weapon.id.Split('_')[0]; Data.Item Best(Func<Data.Item, bool> f) => All().Where(x => x.level <= h.level - 1 && f(x)).OrderByDescending(x => x.atk + x.def).FirstOrDefault();
            h.weapon = new(Best(x => x.Weapon && x.id.StartsWith(kind)).id, 1, 1); h.suit = new(Best(x => x.Suit).id, 1, 1); h.bag[0] = new("potion_hp", 25); foreach (var q in Data.Quests) if (Array.FindIndex(Data.Zones, z => z.id == q.town) < Array.IndexOf(Data.Zones, want)) h.quests.Add(new Progress { id = q.id, done = true, got = q.goals.Select(g => g.n).ToArray() }); h.Tidy();
            Say($"HERO {job} level {h.level} with {h.weapon.id} and {h.suit.id}"); m.Enter(h, Saves.NewId(), Saves.NewId()); yield return Wait(1); var on = g.Onward; Say($"ONWARD {on?.id}"); yield return Shot("tracker"); if (!Press(T("Take the portal in town"))) { Say("WRONG no way on in the tracker"); g.Gate(); }
            float t0 = Time.time; while (m.ui.Shown != "travel" && Time.time - t0 < 40) yield return null; if (m.ui.Shown != "travel") Say("WRONG portal window did not open"); yield return Wait(.5f); yield return Shot("ten"); if (!Press(want.name)) Say("WRONG cannot press the town"); yield return null; Say("LEAVING " + m.ui.Shown); yield break;
        }
        if (Data.Zone.id != town) Say("WRONG arrived in " + Data.Zone.id); yield return Wait(1); Say($"ARRIVED {Data.Zone.id} at {g.me.pos}, portal {World.It.Portal}, stuck {World.It.Solid(g.me.pos)}, people {g.npcs.Count}, monsters {g.mobs.Count}, others {g.bots.Count}"); yield return Shot("arrive"); times.Clear(); timing = true; yield return Wait(2.5f); Speed("town, standing");
        foreach (var n in g.npcs) { var way = Quaternion.Euler(0, World.Turn(n.who.turn), 0); if (World.It.Route(World.It.Start, n.pos).Count == 0) Say("WRONG no way to " + n.name); g.me.Place(n.pos + way * new Vector3(1.6f, 0, 2.2f), 0); g.me.Look(n.pos); m.yaw = World.Turn(n.who.turn) + 180; m.pitch = 7; m.far = 3; yield return Wait(.8f); yield return Shot("who-" + n.who.id); }
        m.pitch = 24; m.far = 7.6f; m.yaw = 0; foreach (var id in Data.Here.mobs) { var x = g.mobs.First(q => q.spec.id == id); if (World.It.Route(World.It.Start, x.home).Count == 0) Say("WRONG no way to " + id); }
        m.ui.Toggle("map"); yield return Wait(.4f); yield return Shot("map"); m.ui.Close(); g.me.Place(World.It.Start, 0); yield return Wait(.6f); yield return Shot("start"); yield return Quests(); yield return Shot("end"); Say("SAVE " + g.Save(Saves.NewId()) + " files " + Saves.All().Count); town = null; part2 = true; Main.Language();
    }
    static IEnumerable<Data.Item> All() => Data.Quests.SelectMany(q => q.items).Select(i => i.id).Concat(Data.Zones.SelectMany(z => z.stock)).Distinct().Select(Data.It);

    /// How long a frame takes with parts of the picture switched off, one after the other, in town and out among the grass.
    IEnumerator Bench()
    {
        yield return Wait(2); m.Enter(Hero.Fresh("Hero"), Saves.NewId(), Saves.NewId()); yield return Wait(1); m.ui.Close(); var urp = (UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset)UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline; var eye = m.cam.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>(); var sheet = Resources.Load<Material>("Materials/world").GetTexture("_Surfaces"); var dim = urp.shadowDistance; var ms = urp.msaaSampleCount; var smooth = eye.antialiasing; int an = sheet.anisoLevel; 
        void Ao(bool on) { foreach (var d in urp.rendererDataList) foreach (var f in d.rendererFeatures) f.SetActive(on); }
        var all = new (string n, Action on, Action off)[] { ("as it is", null, null), ("no shade in corners", () => Ao(false), () => Ao(true)), ("msaa 1", () => urp.msaaSampleCount = 1, () => urp.msaaSampleCount = ms), ("no smaa", () => eye.antialiasing = 0, () => eye.antialiasing = smooth), ("aniso 1", () => { QualitySettings.anisotropicFiltering = AnisotropicFiltering.Disable; }, () => { QualitySettings.anisotropicFiltering = AnisotropicFiltering.ForceEnable; }), ("no shadows", () => urp.shadowDistance = .1f, () => urp.shadowDistance = dim), ("no post", () => eye.renderPostProcessing = false, () => eye.renderPostProcessing = true), ("half size", () => urp.renderScale = .5f, () => urp.renderScale = 1), ("no land", () => World.Still = true, () => World.Still = false), ("no people", () => { foreach (var u in g.All) u.Puppet.gameObject.SetActive(false); m.enabled = false; }, () => m.enabled = true), ("no words", () => m.ui.root.style.display = DisplayStyle.None, () => m.ui.root.style.display = DisplayStyle.Flex) };
        foreach (var (where, at) in new[] { ("town", World.It.Start), ("meadow", World.It.On(-20, 0)) }) { g.me.Place(at, 0); yield return Wait(1.5f); foreach (var (n, on, off) in all) { on?.Invoke(); yield return Wait(.5f); times.Clear(); timing = true; yield return Wait(1.6f); Speed($"{where}, {n}"); off?.Invoke(); } yield return Shot(where); }
        Say("END");
    }

    /// After changing the language the same hero should stand there again.
    IEnumerator Again()
    {
        yield return Wait(2); Say($"AGAIN {Data.Lang} in {Data.Zone.id} started {g.started} level {g.s.level} gold {g.s.gold} quests {g.s.quests.Count(q => q.done)}"); yield return Shot("english"); m.ui.Toggle("bag"); yield return Wait(.4f); yield return Shot("bag-en"); if (Saves.Web) Say("END"); part2 = false; folder = null; Main.Language(); if (Saves.Web) yield break; var f = Path.GetDirectoryName(Saves.Folder); File.AppendAllText(Path.Combine(f, "tour.txt"), "END\n"); Application.Quit();
    }

    /// Every skill of some classes, among slimes that cannot fall.
    IEnumerator Skills(string[] jobs)
    {
        m.ui.Close(); var slimes = g.mobs.Where(x => x.spec.id == "slime").Take(5).ToList(); var raptor = g.mobs.First(x => x.spec.id == "raptor"); bool Clear(Vector3 p) { for (float x = -4; x <= 5; x += .5f) for (float z = -7; z <= 4; z += .5f) if (World.It.Solid(p.x + x, p.z + z)) return false; return true; } var mid = slimes[0].home; for (int i = 0; i < 4000 && !Clear(mid); i++) mid = slimes[0].home + new Vector3(UnityEngine.Random.Range(-14f, 14f), 0, UnityEngine.Random.Range(-14f, 14f)); bool first = true;
        foreach (var job in jobs)
        {
            var h = Data.HeroOf(job); var s = Hero.Fresh(Data.T(h.name), job); s.level = 6; if (first) m.Enter(s, Saves.NewId(), Saves.NewId()); else { g.Enter(s, Saves.NewId(), Saves.NewId()); m.ui.Refresh(); } first = false; yield return Wait(.2f);
            foreach (var (n, turn) in new[] { ("front", 200f), ("back", 20f) }) { g.auto = false; g.target = null; g.Stop(); g.me.Place(mid + Vector3.back * 14, 0); foreach (var u in slimes) u.foe = null; m.yaw = turn; m.pitch = 8; m.far = 3; typeof(Game).GetField("fight", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).SetValue(g, 5f); yield return Wait(1); yield return Shot($"{job}-0-{n}"); }
            for (int i = 0; i < 4; i++)
            {
                var k = g.Skills[i]; g.cool.Clear(); s.hp = s.mp = 9999; g.auto = false; g.target = null; g.Stop(); g.me.Puppet.Revive(); g.me.Place(mid + Vector3.back * (string.IsNullOrEmpty(g.Now.shot) ? 2 : 5), 0); for (int j = 0; j < slimes.Count; j++) { var u = slimes[j]; u.dead = false; u.max = u.hp = 5000; u.foe = null; u.slowed = u.stun = u.venomT = 0; u.wait = 3; u.goal = null; u.Place(mid + (j == 0 ? Vector3.zero : new Vector3(Mathf.Sin(j * 1.57f) * 2, 0, Mathf.Cos(j * 1.57f) * 2)), 3.1f); }
                m.yaw = 25; m.pitch = 24; m.far = 8; yield return Wait(.7f); g.target = slimes[0]; float hp = slimes.Sum(x => x.hp), mine = g.s.hp = g.Now.hp * .5f, mp = g.s.mp = g.Now.mp; g.Cast(i); yield return Wait(.32f); yield return Shot($"{job}-{i + 1}-{k.id}-a"); yield return Wait(.4f); yield return Shot($"{job}-{i + 1}-{k.id}-b"); yield return Wait(k.id == "rain" ? 3 : 1.3f);
                Say($"SKILL {job} {k.id}: damage {hp - slimes.Sum(x => x.hp):0} on {slimes.Count(x => x.hp < x.max)}, health {g.s.hp - mine:+0;-0;0}, mana {g.s.mp - mp:+0;-0;0}, attack {g.Now.atk}, slowed {slimes.Count(x => x.slowed > 0)} stunned {slimes.Count(x => x.stun > 0)} poisoned {slimes.Count(x => x.venomT > 0)}, shield {g.guard}, haste {g.haste:0.0} hide {g.hide:0.0} swift {g.swift:0.0}, cooling {g.Cool(k.id):0.0}");
            }
        }
    }

    /// Plays every quest the way a player would, by the same buttons.
    IEnumerator Quests()
    {
        float limit = float.Parse(Args().SkipWhile(a => a != "-for").Skip(1).FirstOrDefault() ?? "240"), began = Time.realtimeSinceStartup; HashSet<string> once = new(), used = new(); int deaths = 0, falls = 0; float stuck = 0, tick = 0; var at = g.me.pos; string doing = "";
        IEnumerator Once(string n) { if (once.Add(n)) { float was = Time.timeScale; Time.timeScale = 1; yield return Wait(.35f); yield return Shot(n); Time.timeScale = was; } } Time.timeScale = 3; times.Clear(); timing = true;
        while (Time.realtimeSinceStartup - began < limit)
        {
            yield return null; if ((tick += Time.unscaledDeltaTime) < .12f) continue; tick = 0; var ui = m.ui;
            if (ui.Shown == "fallen") { yield return Once("fallen"); deaths++; Say($"DEATH at level {g.s.level}"); Press(T("Return to town")); continue; } if (g.me.dead) continue;
            if (ui.Shown is "quiz" or "claim") { yield return Once(ui.Shown); if (!Press(T("Continue"))) { var all = Data.Quests.SelectMany(q => q.goals).Where(x => x.kind == "quiz").SelectMany(x => Data.Questions(x.what)).Concat(Data.Claims); foreach (var a in all) if (Find(a.q) != null) { if (!once.Contains("wrong") && ui.Shown == "quiz") { once.Add("wrong"); Press(a.a[1]); yield return Wait(.2f); yield return Once("quiz-wrong"); } else Press(a.a[0]); break; } } continue; }
            if (ui.Shown == "talk") { yield return Once("talk"); var f = ui.root.Q<TextField>(); if (f != null) { f.value = "github.com/owner/repo"; Press(T("Hand in")); continue; } if (Find(T("Accept")) != null) yield return Once("offer"); if (PressFrom(T("Complete quest"), T("Accept"))) continue; var go = ui.root.Query<Label>(className: "go").ToList().FirstOrDefault(l => l.text.StartsWith("! ") || Data.Quests.Any(q => l.text == Data.T("Start: {0}", q.name) || l.text == Data.T("Hand in: {0}", q.name))); if (go != null) { Press(go.text); continue; } if (Find(T("See the wares")) != null && !once.Contains("shop")) { Press(T("See the wares")); yield return Once("shop"); } ui.Close(); continue; }
            if (ui.Shown != "") { ui.Close(); continue; }
            for (int i = 0; i < g.s.bag.Count; i++) { var b = g.s.bag[i]; var it = Data.It(b.id); if (it == null || !it.Worn || it.level > g.s.level || it.Weapon && !it.id.StartsWith(Data.HeroOf(g.s.job).weapon.Split('_')[0])) continue; var old = it.Weapon ? g.s.weapon : g.s.suit; float V(Data.Stack s) { var x = Data.It(s.id); return x == null ? 0 : (x.atk + x.def) * Data.Rarity[s.r].k; } if (V(b) > V(old)) { Say($"WEAR {it.id} rarity {b.r}"); g.Use(i); yield return Once("wear-" + it.id); break; } }
            if (g.s.hp < g.Now.hp * .45f && g.Count("potion_hp") > 0) g.Quick("potion_hp"); if (g.s.hp < g.Now.hp * .7f && g.s.level >= g.Skills[2].level && g.Cool(g.Skills[2].id) <= 0 && g.s.mp >= g.Skills[2].mp) { g.Cast(2); yield return Once("skill-" + g.Skills[2].id); }
            var t = g.target as MobUnit; if (t is { dead: false }) { float d = Unit.Flat(t.pos, g.me.pos) - t.size; if (!t.shield) { for (int i = 3; i >= 0; i--) { var k = g.Skills[i]; if (i == 2 || d > (k.reach > 0 ? k.reach - 1 : k.reach == 0 ? g.Now.range : 2.4f) || g.s.level < k.level || g.Cool(k.id) > 0 || g.s.mp < k.mp) continue; float hp = g.mobs.Sum(x => x.hp); g.Cast(i); if (g.Cool(k.id) <= 0) break; used.Add(k.id); yield return new WaitForSeconds(.3f); yield return Once("skill-" + k.id); break; } } if (d < 4.5f) yield return Once("fight-" + t.spec.id); }
            if (falls < 1 && g.drops.Count(x => x.item != null) > 1) { falls++; yield return Once("drops"); }
            bool busy = g.path.Count > 0 || g.auto; if (Unit.Flat(at, g.me.pos) > .3f || g.me.Puppet.Busy) { stuck = 0; at = g.me.pos; } else if ((stuck += .12f) > 6) { Say($"STUCK {doing} at {g.me.pos} target {g.target?.name} auto {g.auto} path {g.path.Count}"); stuck = 0; g.Stop(); g.auto = false; g.target = null; g.me.Place(World.It.Start, 0); } if (busy) continue;
            var q2 = Data.Quests.FirstOrDefault(q => Mine(q) && g.Status(q) == Game.At.Ready) ?? Data.Quests.FirstOrDefault(q => Mine(q) && g.Status(q) == Game.At.On) ?? Data.Quests.FirstOrDefault(q => Mine(q) && g.Status(q) == Game.At.Open); if (q2 == null) { if (Data.Quests.Where(Mine).All(q => g.Status(q) == Game.At.Done)) { Say("ALL QUESTS DONE"); break; } g.target = g.Nearest(200); if (g.target != null && !g.Go(g.target.pos, null)) g.target = null; var near = g.target; if (near != null) { m.game.Click(near); if (Unit.Flat(near.pos, g.me.pos) > 8) g.Go(near.pos, () => g.Click(near)); } continue; }
            var st = g.Status(q2); var now = q2.id + " " + st; if (now != doing) { doing = now; Say($"QUEST {now} level {g.s.level} hp {g.s.hp:0}/{g.Now.hp} gold {g.s.gold} potions {g.Count("potion_hp")}"); } if (st == Game.At.Open) g.Visit(q2.from); else g.Follow(q2);
        }
        Say($"USED {g.s.job} {string.Join(" ", used)} weapon {g.s.weapon.id}"); Say($"FROZEN {g.All.Count(u => u.Puppet.Frozen)} of {g.All.Count(u => u.Puppet.gameObject.activeSelf)} seen"); Time.timeScale = 1; Speed("out fighting, three times as fast"); Say($"PLAYED {Time.realtimeSinceStartup - began:0} s level {g.s.level} gold {g.s.gold} done {Data.Quests.Count(q => Mine(q) && g.s.Of(q.id)?.done == true)}/{Data.Quests.Count(Mine)} deaths {deaths} bag {string.Join(",", g.s.bag.Where(b => b.Is).Select(b => b.id + "x" + b.n + "r" + b.r))}"); m.ui.Close();
        if (g.Count("warp") > 0 && !g.InTown) { g.GoHome(); yield return Wait(1.5f); yield return Shot("home"); yield return Wait(2.5f); Say("HOME in town " + g.InTown); }
    }
}
