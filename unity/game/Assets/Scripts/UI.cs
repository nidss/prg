using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.UIElements;
using UnityEngine.TextCore.Text;
using static Data;
using V = UnityEngine.UIElements.VisualElement;
using R = UnityEngine.Random;

/// Everything flat: bars, names over heads, windows, and the opening screen.
public class UI
{
    public Game g; public readonly V root; readonly V names, nums, hud, veil; V tip; readonly PanelSettings settings; public static Texture MapPicture;
    static FontAsset regular, bold;

    // --- building blocks -------------------------------------------------------------------------------------
    static V Box(V to, string cls = "", bool pick = false) { var e = new V { pickingMode = pick ? PickingMode.Position : PickingMode.Ignore }; foreach (var c in cls.Split(' ', StringSplitOptions.RemoveEmptyEntries)) e.AddToClassList(c); to?.Add(e); return e; }
    static Label Text(V to, string text, string cls = "", bool heavy = false) { var e = new Label(text) { pickingMode = PickingMode.Ignore, enableRichText = false, focusable = false }; foreach (var c in cls.Split(' ', StringSplitOptions.RemoveEmptyEntries)) e.AddToClassList(c); if (heavy) e.style.unityFontDefinition = FontDefinition.FromSDFFont(bold); to?.Add(e); return e; }
    static T On<T>(T e, Action f) where T : V { e.pickingMode = PickingMode.Position; e.RegisterCallback<ClickEvent>(_ => f()); return e; }
    static Label Go(V to, string text, Action f, string cls = "") => On(Text(to, text, "go " + cls, true), f);
    static V Pic(V to, Texture t, string cls = "pic") { var e = Box(to, cls); e.style.backgroundImage = Background.FromRenderTexture(t as RenderTexture); return e; }
    static (V bar, V fill, Label text) Bar(V to, string cls) { var b = Box(to, "bar " + cls); return (b, Box(b, "fill"), Text(b, "", "", true)); }
    static void Fill(V fill, float k) => fill.style.width = Length.Percent(Mathf.Clamp01(k) * 100);
    static void Has(V e, string cls, bool on) => e.EnableInClassList(cls, on);
    static void Set(Label l, string t) { if (l.text != t) l.text = t; }

    /// A drawing written the way SVG writes paths, on a 24 by 24 field.
    static void Arc(Painter2D p, Vector2 a, Vector2 b, float rx, float ry, bool large, bool sweep, float k)   // as SVG has it, for ellipses that are not turned
    {
        if (a == b) return; var m = (a - b) / 2; float x = m.x / rx, y = m.y / ry, l = x * x + y * y; if (l > 1) { rx *= Mathf.Sqrt(l); ry *= Mathf.Sqrt(l); x = m.x / rx; y = m.y / ry; l = 1; } float q = Mathf.Sqrt(Mathf.Max(0, (1 - l) / l)) * (large == sweep ? -1 : 1); var c = new Vector2(q * y * rx, -q * x * ry) + (a + b) / 2;
        float s = Mathf.Atan2((a.y - c.y) / ry, (a.x - c.x) / rx), d = Mathf.Atan2((b.y - c.y) / ry, (b.x - c.x) / rx) - s; if (sweep && d < 0) d += Mathf.PI * 2; if (!sweep && d > 0) d -= Mathf.PI * 2; int n = Mathf.CeilToInt(Mathf.Abs(d) / .2f); for (int i = 1; i <= n; i++) { float t = s + d * i / n; p.LineTo(new Vector2(c.x + Mathf.Cos(t) * rx, c.y + Mathf.Sin(t) * ry) * k); }
    }
    static V Drawing(V to, string path, Color c)
    {
        var e = Box(to, "svg"); var parts = Regex.Matches(path, @"[a-zA-Z]|-?(?:\d+\.?\d*|\.\d+)").Select(m => m.Value).ToArray();
        e.generateVisualContent += x =>
        {
            var p = x.painter2D; float k = e.contentRect.width / 24; if (!(k > 0)) return; p.fillColor = c; p.BeginPath(); Vector2 at = default, start = default, bend = default; char cmd = 'M', last = 'M'; int i = 0; float N() => float.Parse(parts[i++], CultureInfo.InvariantCulture);
            while (i < parts.Length)
            {
                if (char.IsLetter(parts[i][0])) { cmd = parts[i++][0]; if (cmd is 'z' or 'Z') { p.ClosePath(); at = start; last = 'z'; continue; } } bool rel = char.IsLower(cmd); var o = rel ? at : Vector2.zero; Vector2 P() { float a = N(), b = N(); return o + new Vector2(a, b); }
                switch (char.ToUpper(cmd))
                {
                    case 'M': at = start = P(); p.MoveTo(at * k); cmd = rel ? 'l' : 'L'; break; case 'L': at = P(); p.LineTo(at * k); break; case 'H': at.x = o.x + N(); p.LineTo(at * k); break; case 'V': at.y = o.y + N(); p.LineTo(at * k); break;
                    case 'C': { var a = P(); bend = P(); at = P(); p.BezierCurveTo(a * k, bend * k, at * k); break; } case 'S': { var a = char.ToUpper(last) is 'C' or 'S' ? at * 2 - bend : at; bend = P(); at = P(); p.BezierCurveTo(a * k, bend * k, at * k); break; }
                    case 'A': { float rx = N(), ry = N(); N(); bool l = N() > 0, s = N() > 0; var to = P(); Arc(p, at, to, rx, ry, l, s, k); at = to; break; } default: return;
                } last = cmd;
            } p.Fill(FillRule.OddEven);
        }; return e;
    }

    public UI(PanelSettings settings, GameObject on)
    {
        this.settings = settings; var doc = on.AddComponent<UIDocument>(); doc.panelSettings = settings; root = doc.rootVisualElement; root.Clear(); root.styleSheets.Add(Resources.Load<StyleSheet>("UI/game")); root.AddToClassList("root"); root.pickingMode = PickingMode.Ignore;
        FontAsset F(int w) { FontAsset A(string s) => FontAsset.CreateFontAsset(Resources.Load<Font>($"Fonts/Kanit-{s}-{w}")); var a = A("latin"); a.fallbackFontAssetTable = new List<FontAsset> { A("thai") }; return a; }
        if (!regular) { regular = F(400); bold = F(600); } root.style.unityFontDefinition = FontDefinition.FromSDFFont(regular);
        names = Box(root, "layer"); nums = Box(root, "layer"); hud = Box(root, "layer gone"); veil = Box(root, "layer veil gone"); Build();
    }
    /// Whether the pointer is over something that can be pressed.
    public bool Over(Vector2 mouse) { var p = RuntimePanelUtils.ScreenToPanel(root.panel, new Vector2(mouse.x, Screen.height - mouse.y)); return root.panel.Pick(p) != null; }
    Vector2 Mouse => RuntimePanelUtils.ScreenToPanel(root.panel, new Vector2(Input.mousePosition.x, Screen.height - Input.mousePosition.y));

    // --- what is always there --------------------------------------------------------------------------------------
    V mug, foe, foeFace, boons, disc, map, dots, track, chat, toasts, loots, banner, red; Label level, who, foeName, place, hint, bannerA, bannerB; (V bar, V fill, Label text) hp, mp, foeHp, exp; readonly List<(V slot, Skill k, V wait, Label left)> skills = new(); readonly List<(V slot, string id, V wait, Label count)> quick = new(); string foeWas = "", placeWas = "", boonsWas = ""; float zoom = 2.6f, bannerT = 9, redT = 9;
    readonly List<(V e, float t, float len)> passing = new();
    void Build()
    {
        red = Box(hud, "layer red"); red.style.backgroundImage = Background.FromTexture2D(Vignette());
        var me = Box(hud, "me"); mug = On(Box(me, "mug"), () => Toggle("bag")); level = Text(me, "1", "level", true); var side = Box(me, "side"); who = Text(side, "", "who", true); hp = Bar(side, "hp"); mp = Bar(side, "mp"); boons = Box(side, "boons");
        foe = Box(hud, "card foe gone"); foeFace = Box(foe, "face"); var f = Box(foe, "grow"); foeName = Text(f, "", "name", true); foeHp = Bar(f, "hp");
        var mini = Box(hud, "mini"); disc = Box(mini, "disc", true); map = Box(disc); map.style.position = Position.Absolute; map.style.backgroundImage = Background.FromRenderTexture(MapPicture as RenderTexture); dots = Box(disc, "layer"); dots.generateVisualContent += x => Dots(x.painter2D, dots.contentRect, zoom, new Vector2(g.me.pos.x, g.me.pos.z), 1); disc.RegisterCallback<WheelEvent>(e => { zoom = Mathf.Clamp(zoom * (e.delta.y > 0 ? .9f : 1.1f), 1.5f, 6); e.StopPropagation(); }); On(disc, () => Toggle("map"));
        place = Text(mini, "", "card place", true); var nav = Box(mini, "nav"); foreach (var (id, t) in new[] { ("map", "Map"), ("log", "Quests"), ("save", "Save"), ("help", "Help") }) On(Text(nav, T(t), "chip"), () => Toggle(id)); On(Text(nav, Lang == "th" ? "EN" : "ไทย", "chip"), Main.Language);
        track = Box(hud, "track"); chat = Box(hud, "chat"); loots = Box(hud, "loots");
        var low = Box(hud, "low"); var row = Box(low, "row"); mine = Box(row, "row");
        Box(row).style.width = 10; foreach (var (id, key) in new[] { ("potion_hp", "5"), ("potion_mp", "6"), ("warp", "7") }) { var s = On(Box(row, "slot", true), () => { if (id == "warp") g.GoHome(); else g.Quick(id); }); Pic(s, Photo.Item(id)); var wait = Box(s, "wait"); Text(s, key, "key", true); var c = Text(s, "", "count", true); Tip(s, () => ItemTip(new Stack(id), false)); quick.Add((s, id, wait, c)); }
        var bag = On(Box(row, "slot", true), () => Toggle("bag")); Drawing(bag, "M8 7V5c0-2 2-3 4-3s4 1 4 3v2h2c1 0 2 1 2 2v10c0 2-1 3-3 3H7c-2 0-3-1-3-3V9c0-1 1-2 2-2h2zM10 7h4V5c0-1-1-1-2-1s-2 0-2 1v2zM4 13v2h16v-2z", Hex("#d9b266")); Text(bag, "B", "key", true); exp = Bar(low, "exp");
        hint = On(Text(hud, "", "card hint gone"), () => { if (g.Near != null) g.Talk(g.Near); else if (g.AtGate) Travel(); }); toasts = Box(root, "toasts"); banner = new V { pickingMode = PickingMode.Ignore }; banner.AddToClassList("banner"); root.Insert(root.IndexOf(veil), banner); bannerA = Text(banner, "", "a", true); bannerB = Text(banner, "", "c", true); tip = Box(root, "card tip gone");
    }
    V mine; string mineWas;
    /// The four skills of the hero's class.
    void Mine()
    {
        if (mineWas == g.s.job) return; mineWas = g.s.job; mine.Clear(); skills.Clear(); HideTip(); for (int i = 0; i < 4; i++) { int n = i; var k = g.Skills[i]; var s = On(Box(mine, "slot", true), () => g.Cast(n)); Drawing(s, k.icon, Hex(k.color)); var wait = Box(s, "wait"); var left = Text(s, "", "left", true); Text(s, (i + 1).ToString(), "key", true); Tip(s, () => SkillTip(k)); skills.Add((s, k, wait, left)); }
    }
    static Texture2D Vignette() { const int n = 64; var t = new Texture2D(n, n, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp }; for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) { float u = x / (n - 1f) * 2 - 1, v = y / (n - 1f) * 2 - 1, d = Mathf.Max(Mathf.Abs(u), Mathf.Abs(v)) * .5f + new Vector2(u, v).magnitude * .4f; t.SetPixel(x, y, new Color(.85f, .1f, .08f, Mathf.SmoothStep(0, 1, (d - .55f) / .5f))); } t.Apply(); return t; }

    // --- short messages ---------------------------------------------------------------------------------------------------
    void Passing(V e, float len) { e.style.opacity = 0; passing.Add((e, 0, len)); }
    public void Toast(string t, string kind = "") { foreach (var o in toasts.Children().OfType<Label>().Where(l => l.text == t).ToList()) { o.RemoveFromHierarchy(); passing.RemoveAll(p => p.e == o); } while (toasts.childCount > 2) { var o = toasts[0]; toasts.RemoveAt(0); passing.RemoveAll(p => p.e == o); } Passing(Text(toasts, t, "card toast " + kind), 2.4f); }
    public void Loot(Stack s) { var it = It(s.id); var c = Hex(Rarity[s.r].color); while (loots.childCount > 3) { var o = loots[0]; loots.RemoveAt(0); passing.RemoveAll(p => p.e == o); } var e = Box(loots, "card loot"); e.style.borderLeftColor = c; Pic(e, Photo.Item(s.id)); Text(e, it.name).style.color = c; Passing(e, 3.6f); }
    public void Banner(string a, string b) { bannerA.text = a; bannerB.text = b; bannerT = 0; Has(banner, "gone", false); }
    public void Log(string t, string kind = "", Color? c = null) { var e = Text(chat, t, kind); if (c is Color q) e.style.color = q; Trim(); }
    public void Say(string name, string t) { var e = Box(chat, "said"); Text(e, "BOT", "badge", true); Text(e, name, "bot gap", true).style.flexShrink = 0; Text(e, t, "grow"); Trim(); }
    void Trim() { while (chat.childCount > 9) chat.RemoveAt(0); }
    public void Hurt() => redT = 0;
    readonly List<(Label e, Vector3 at, float t, float dx)> flying = new();
    public void Number(Vector3 at, string t, string kind) { if (flying.Count > 40) { flying[0].e.RemoveFromHierarchy(); flying.RemoveAt(0); } var e = Text(nums, t, "num " + kind, true); e.style.opacity = 0; flying.Add((e, at, 0, R.Range(-24f, 24f))); }

    // --- drawn on every change ------------------------------------------------------------------------------------------------
    string mugWas;
    public void Refresh()
    {
        if (g == null) return; var s = g.s; Mine(); who.text = s.name; level.text = s.level.ToString(); var body = Guise.Of(s); if (mugWas != body.Key) { mugWas = body.Key; mug.style.backgroundImage = Background.FromRenderTexture((RenderTexture)Photo.Face(body)); }
        foreach (var (slot, id, _, count) in quick) { int n = g.Count(id); Set(count, n.ToString()); Has(slot, "off", n == 0); } foreach (var (slot, k, _, left) in skills) { Has(slot, "off", s.level < k.level); if (s.level < k.level) Set(left, "Lv " + k.level); }
        track.Clear(); var on = Quests.Where(q => g.Status(q) is Game.At.On or Game.At.Ready).OrderBy(q => q.town == Zone.id ? 0 : 1).Take(4).ToList(); var next = Quests.FirstOrDefault(q => q.town == Zone.id && g.Status(q) == Game.At.Open); var onward = g.Onward; if (on.Count > 0 || next != null || onward != null) Text(track, T("Quests"), "head", true);
        foreach (var q in on) { bool r = g.Status(q) == Game.At.Ready; var e = On(Box(track, r ? "task ready" : "task"), () => { Close(); g.Follow(q); }); Text(e, q.name, "t", true); if (r) Text(e, T("Return to {0}", Who(q.End).name), "good"); else for (int i = 0; i < q.goals.Length; i++) Text(e, q.goals[i].text + (q.goals[i].n > 1 && q.goals[i].kind != "quiz" ? $"  {s.Of(q.id).got[i]}/{q.goals[i].n}" : "")); }
        if (on.Count < 2 && next != null) { var e = On(Box(track, "task fresh"), () => { Close(); g.Visit(next.from); }); Text(e, "! " + T("New quest"), "t", true); Text(e, T("Talk to {0}", Who(next.from).name)); }
        if (onward != null) { bool can = g.Opens(onward); var e = On(Box(track, can ? "task fresh" : "task"), () => { Close(); if (can) g.Gate(); else BigMap(); }); Text(e, T("Next town: {0}", onward.name), "t", true); Text(e, can ? T("Take the portal in town") : T("Reach level {0} to travel there", onward.level[0] - 1)); }
        if (open == "bag") Pack(); if (open == "shop") Shop(); if (open == "log") QuestLog();
    }

    // --- drawn on every frame ----------------------------------------------------------------------------------------------------
    class Plate { public V e, life, fill; public Label name, mark; }
    readonly Dictionary<object, Plate> plates = new(); V vitals; V vHp, vMp;
    bool At(Vector3 p, Camera c, out Vector2 at) { at = default; if (c.WorldToViewportPoint(p).z < .3f) return false; at = RuntimePanelUtils.CameraTransformWorldToPanel(root.panel, p, c); var r = root.contentRect; return at.x > -80 && at.y > -40 && at.x < r.width + 80 && at.y < r.height + 60; }
    void Put(V e, Vector2 p, float ax, float ay) { e.style.translate = new Translate(p.x, p.y); e.style.marginLeft = -e.resolvedStyle.width * ax; e.style.marginTop = -e.resolvedStyle.height * ay; }
    Plate Tag(object key, Vector3 at, bool see, Camera c, Func<Plate> make)
    {
        plates.TryGetValue(key, out var p); var q = Vector2.zero; if (!see || !At(at, c, out q)) { if (p != null) Has(p.e, "gone", true); return null; } if (p == null) plates[key] = p = make(); Has(p.e, "gone", false); Put(p.e, q, .5f, 1); return p;
    }
    public void Frame(float dt, Camera cam)
    {
        for (int i = passing.Count - 1; i >= 0; i--) { var (e, t, len) = passing[i]; t += dt; float k = t / len; e.style.opacity = k < .08f ? k / .08f : k > .8f ? (1 - k) / .2f : 1; passing[i] = (e, t, len); if (k >= 1) { e.RemoveFromHierarchy(); passing.RemoveAt(i); } }
        if ((bannerT += dt) < 2.8f) { banner.style.opacity = Mathf.Min(1, bannerT / .25f, (2.8f - bannerT) / .5f); banner.style.scale = new Scale(Vector2.one * Mathf.Lerp(.75f, 1, 1 - Mathf.Pow(1 - Mathf.Min(1, bannerT / .25f), 3))); } else Has(banner, "gone", true);
        if (g == null || !g.started) return; redT += dt; red.style.opacity = redT < .5f ? Mathf.Sin(redT / .5f * Mathf.PI) * .4f : 0; var s = g.s; var st = g.Now; var me = g.me;
        for (int i = flying.Count - 1; i >= 0; i--) { var (e, at, t, dx) = flying[i]; t += dt; flying[i] = (e, at, t, dx); if (t > .95f) { e.RemoveFromHierarchy(); flying.RemoveAt(i); continue; } if (!At(at, cam, out var p)) { e.style.opacity = 0; continue; } float k = t / .95f; Put(e, p + new Vector2(dx, -58 * k), .5f, .5f); e.style.opacity = k < .1f ? k * 10 : k > .7f ? (1 - k) / .3f : 1; e.style.scale = new Scale(Vector2.one * (k < .14f ? .5f + k / .14f * .75f : Mathf.Lerp(1.25f, 1, (k - .14f) / .1f))); }
        Fill(hp.fill, s.hp / st.hp); Set(hp.text, $"{Mathf.Ceil(s.hp)} / {st.hp}"); Fill(mp.fill, s.mp / st.mp); Set(mp.text, $"{Mathf.Ceil(s.mp)} / {st.mp}"); int need = Need(s.level); Fill(exp.fill, s.xp / (float)need); Set(exp.text, $"EXP {s.xp} / {need}");
        foreach (var (slot, k, wait, left) in skills) { float c = g.Cool(k.id); wait.style.height = Length.Percent(c / k.cd * 100); if (s.level >= k.level) { Set(left, c > 0 ? Mathf.Ceil(c).ToString() : ""); Has(slot, "dry", s.mp < k.mp); } } foreach (var (_, id, wait, _) in quick) wait.style.height = Length.Percent(id == "warp" ? g.homing / 3 * 100 : g.Cool("potion") / 1.5f * 100);
        string Left(string t, float v) => v > 0 ? T(t) + " " + Mathf.Ceil(v) : ""; var b = (g.guardFor > 0 && g.guard > 0 ? T("Shield") + " " + g.guard : "") + "|" + Left("Going home", g.homing) + "|" + Left("Hidden", g.hide) + "|" + Left("Faster", Mathf.Max(g.haste, g.swift)); if (b != boonsWas) { boonsWas = b; boons.Clear(); var q = b.Split('|'); void Boon(string t, string c) { if (t == "") return; var e = Text(boons, t, "boon", true); e.style.color = Hex(c); e.style.borderTopColor = e.style.borderBottomColor = e.style.borderLeftColor = e.style.borderRightColor = Hex(c); } Boon(q[0], "#6fc4ff"); Boon(q[1], "#7df0ff"); Boon(q[2], "#b4bcf0"); Boon(q[3], "#7ee08a"); }
        var u = g.target; Has(foe, "gone", u == null); if (u != null) { var m = u as MobUnit; var n = m != null ? $"Lv {m.spec.level}  {m.name}" : u.name; if (n != foeWas) { foeWas = n; foeName.text = n; foeFace.style.backgroundImage = Background.FromRenderTexture((RenderTexture)Photo.Face(u.Puppet.Who)); Has(foe, "boss", m?.spec.boss == true); } Has(foe, "shield", m?.shield == true); Fill(foeHp.fill, u.hp / u.max); Set(foeHp.text, $"{Mathf.Ceil(Mathf.Max(0, u.hp))} / {u.max}"); }
        Plates(cam); Minimap(); var near = me.dead || open != "" ? null : g.Near; bool gate = near == null && !me.dead && open == "" && g.AtGate; Has(hint, "gone", near == null && !gate); if (near != null || gate) Set(hint, "F   " + (near != null ? T("Talk to {0}", near.name) : T("Travel to another town")));
        if (g.Place != placeWas) { placeWas = g.Place; place.text = placeWas; if (bannerT > 2.8f) Banner(placeWas, About(placeWas)); } g.paused = open is "quiz" or "claim" or "fallen"; MoveTip(); if (open == "map") bigDots.MarkDirtyRepaint();
    }
    string About(string p) { var z = Zone.places; string L(string id) { var m = M(id); return T("Level {0}: ", m.level) + m.name; } return p == Zone.name ? Zone.subject : p == z.meadow ? L(Here.mobs[0]) : p == z.west ? L(Here.mobs[1]) : p == z.east ? L(Here.mobs[2]) : p == z.ruin ? T("Boss: {0}", M(Here.mobs[3]).name) : T("The road north"); }
    void Plates(Camera cam)
    {
        var eye = g.me.pos; Plate New(string cls, string name, string job = null, bool mark = false, bool life = false) { var p = new Plate { e = Box(names, "tag " + cls) }; if (mark) p.mark = Text(p.e, "", "mark", true); p.name = Text(p.e, name, "name plate", true); if (job != null) Text(p.e, job, "job"); if (life) { var (l, f, _) = Bar(p.e, "life"); p.life = l; p.fill = f; } return p; }
        foreach (var m in g.mobs) { bool hot = m == g.target; var p = Tag(m, m.Head + Vector3.up * .22f, !m.dead && Unit.Flat(m.pos, eye) < (hot ? 60 : 22), cam, () => New("mob", $"Lv {m.spec.level} {m.name}", null, false, true)); if (p == null) continue; Has(p.e, "hot", hot); Has(p.life, "gone", !hot && m.hp >= m.max); Fill(p.fill, m.hp / m.max); }
        foreach (var n in g.npcs) { var p = Tag(n, n.pos + Vector3.up * 1.68f, Unit.Flat(n.pos, eye) < 55, cam, () => New("npc", n.name, n.who.job, true)); if (p == null) continue; var k = g.Mark(n.who.id); Set(p.mark, k); Has(p.mark, "gone", k == ""); Has(p.mark, "wait", k == "…"); p.mark.style.translate = new Translate(0, k == "…" ? 0 : Mathf.Sin(Time.time * 5) * 4); }
        foreach (var b in g.bots) Tag(b, b.pos + Vector3.up * 1.68f, !b.dead && Unit.Flat(b.pos, eye) < 32, cam, () => New("bots", "BOT  " + b.name)); Tag(g.me, eye + Vector3.up * 1.68f, true, cam, () => New("you", g.s.name));
        foreach (var d in g.drops) if (d.item != null) Tag(d, d.pos + Vector3.up * .9f, Unit.Flat(d.pos, eye) < 20, cam, () => { var p = New("fall", It(d.item.id).name); p.name.style.color = Hex(Rarity[d.item.r].color); return p; }); foreach (var k in plates.Keys.Where(k => k is Drop d && !g.drops.Contains(d)).ToList()) { plates[k].e.RemoveFromHierarchy(); plates.Remove(k); }
        if (vitals == null) { vitals = Box(names, "vitals"); vHp = Bar(vitals, "hp").fill; vMp = Bar(vitals, "mp").fill; } if (At(g.me.Puppet.transform.position - Vector3.up * .12f, cam, out var q)) { var s = g.s; var t = g.Now; vitals.style.translate = new Translate(q.x - 44, q.y + 6); Fill(vHp, s.hp / t.hp); Fill(vMp, s.mp / t.mp); vHp.style.opacity = s.hp < t.hp * .3f ? .6f + Mathf.Sin(Time.time * 8) * .4f : 1; }
    }
    void Minimap() { float k = zoom; map.style.width = 230 * k; map.style.height = 282 * k; var c = new Vector2(87, 87); map.style.translate = new Translate(c.x - (g.me.pos.x + 115) * k, c.y - (160 - g.me.pos.z) * k); dots.MarkDirtyRepaint(); }
    void Dots(Painter2D p, Rect r, float k, Vector2 mid, float size)
    {
        if (g == null) return; var c = r.size / 2; Vector2 P(Vector3 q) => c + new Vector2(q.x - mid.x, mid.y - q.z) * k; void Dot(Vector3 q, float s, Color f) { p.BeginPath(); p.Arc(P(q), s * size, 0, 360); p.fillColor = f; p.strokeColor = new Color(.04f, .06f, .1f); p.lineWidth = 1.2f; p.Fill(); p.Stroke(); }
        foreach (var m in g.mobs) if (!m.dead) Dot(m.pos, m.spec.boss ? 6 : 3, m.foe == g.me ? new Color(1, .35f, .24f) : m.spec.boss ? new Color(1, .18f, .18f) : new Color(.88f, .42f, .38f)); foreach (var b in g.bots) Dot(b.pos, 3, new Color(.56f, .82f, 1)); foreach (var n in g.npcs) Dot(n.pos, g.Mark(n.who.id) is "!" or "?" ? 5.5f : 3.6f, g.Mark(n.who.id) == "?" ? new Color(.64f, .94f, .63f) : new Color(1, .83f, .36f)); if (g.path.Count > 0) Dot(g.path[^1], 2.6f, new Color(.5f, 1, .66f));
        var at = P(g.me.pos); float a = g.me.face; Vector2 Q(float x, float y) => at + new Vector2(x * Mathf.Cos(a) - y * Mathf.Sin(a), x * Mathf.Sin(a) + y * Mathf.Cos(a)) * size; p.BeginPath(); p.MoveTo(Q(0, -9)); p.LineTo(Q(6, 7)); p.LineTo(Q(0, 3.5f)); p.LineTo(Q(-6, 7)); p.ClosePath(); p.fillColor = Color.white; p.strokeColor = new Color(.04f, .06f, .1f); p.lineWidth = 1.6f; p.Fill(); p.Stroke();
    }

    // --- windows ------------------------------------------------------------------------------------------------------------------------
    string open = ""; public bool Busy => open != ""; public string Shown => open; Action<int> choose; NpcUnit npc; readonly List<Ask> asked = new();
    V Window(string id, string title, string cls = "", bool close = true, bool dark = false, bool down = false) { open = id; choose = null; veil.Clear(); Has(veil, "gone", false); Has(veil, "dark", dark); Has(veil, "down", down); veil.pickingMode = dark ? PickingMode.Position : PickingMode.Ignore; HideTip(); var b = Box(veil, "box " + cls, true); if (title != "") { var t = Box(b, "top"); Text(t, title, "h1", true); if (close) On(Text(t, "×", "x", true), Close); } return b; }
    public void Close() { if (open is "claim" or "fallen" or "leaving") return; Shut(); }
    void Shut() { open = ""; choose = null; veil.Clear(); Has(veil, "gone", true); HideTip(); }
    public void Toggle(string id) { if (open is "quiz" or "claim" or "fallen" or "leaving") return; if (open == id) { Close(); return; } Sound.Play("click"); switch (id) { case "bag": Pack(); break; case "map": BigMap(); break; case "log": QuestLog(); break; case "help": Help(); break; case "save": SaveList(); break; } }
    /// A key pressed while a window is open. True when the window used it.
    public bool Key(int n) { if (choose == null) return false; choose(n); return true; }
    static ScrollView Scroll(V to, float height) { var s = new ScrollView(ScrollViewMode.Vertical) { horizontalScrollerVisibility = ScrollerVisibility.Hidden, mouseWheelScrollSize = 40 }; s.style.maxHeight = height; to.Add(s); return s; }

    V Cell(V to, Stack s, Action f, bool worn = false) { if (s == null || !s.Is) return Box(to, "slot empty"); var e = Box(to, "slot", true); var c = Hex(Rarity[s.r].color); if (s.r > 0) e.style.borderTopColor = e.style.borderBottomColor = e.style.borderLeftColor = e.style.borderRightColor = c; Pic(e, Photo.Item(s.id)); if (s.n > 1) Text(e, s.n.ToString(), "count", true); if (f != null) On(e, f); Tip(e, () => ItemTip(s, worn)); return e; }
    void Grid(V to, Action<int> f) { var e = Box(to, "grid"); for (int i = 0; i < g.s.bag.Count; i++) { int n = i; Cell(e, g.s.bag[i], () => f(n)); } var r = Box(to, "row"); var c = Pic(r, Photo.Item("coins")); c.style.width = c.style.height = 32; c.style.borderTopLeftRadius = c.style.borderTopRightRadius = c.style.borderBottomLeftRadius = c.style.borderBottomRightRadius = 8; c.style.marginRight = 8; r.style.marginTop = 8; Text(r, T("{0} gold", g.s.gold), "gold", true); }
    void Pack()
    {
        var st = g.Now; var b = Box(Window("bag", T("Bag")), "row"); b.style.alignItems = Align.FlexStart; var d = Box(b, "doll"); Pic(d, Photo.Full(Guise.Of(g.s), g.s.weapon.id), "full"); var w = Box(d, "worn"); Cell(w, g.s.weapon, null, true); Cell(w, g.s.suit, null, true);
        foreach (var (n, v) in new[] { ("Attack", st.atk), ("Defence", st.def), ("Health", st.hp), ("Mana", st.mp) }) { var r = Box(d, "stat"); Text(r, T(n), "dim"); Text(r, v.ToString(), "", true); } var j = JobOf(g.s.job); Text(d, $"{T(HeroOf(j.id).name)}: {j.trait.name}. {j.trait.text}", "trait"); var q = Box(b); Grid(q, g.Use); Text(q, T("Click to wear or use."), "dim");
    }
    static int Worth(Stack s) => Mathf.Max(1, Mathf.RoundToInt(It(s.id).price * .4f * Rarity[s.r].k));
    float scrolled;
    void Shop()
    {
        var b = Box(Window("shop", Here.shop), "row"); b.style.alignItems = Align.FlexStart; var l = Scroll(b, 420); l.style.width = 312; l.style.marginRight = 18;
        foreach (var id in new[] { "potion_hp", "potion_mp", "elixir", "warp" }.Concat(Here.stock).Distinct()) { var it = It(id); var e = On(Box(l, g.s.gold < it.price ? "ware poor" : "ware"), () => { scrolled = l.scrollOffset.y; Buy(id); }); Pic(e, Photo.Item(id)); Text(e, it.name, "grow", true); Text(e, T("{0} g", it.price), "gold"); Tip(e, () => ItemTip(new Stack(id), false)); }
        l.schedule.Execute(() => l.scrollOffset = new(0, scrolled)); var q = Box(b); Grid(q, Sell); Text(q, T("Click your items to sell them."), "dim");
    }
    void Buy(string id) { var it = It(id); if (g.s.gold < it.price) { Sound.Play("no"); Toast(T("Not enough gold"), "bad"); return; } if (!g.Give(new Stack(id))) { Toast(T("Your bag is full"), "bad"); return; } g.s.gold -= it.price; Sound.Play("coin"); Refresh(); g.Save(); }
    void Sell(int i) { var b = g.s.bag[i]; if (!b.Is) return; g.s.gold += Worth(b); if (b.n > 1) b.n--; else g.s.bag[i] = new("", 0); g.Progress("none", ""); Sound.Play("coin"); Refresh(); g.Save(); }
    void Gifts(V to, Quest q) { var e = Box(to, "gifts"); Text(e, q.xp + " EXP", "pill", true); Text(e, T("{0} gold", q.gold), "pill", true); foreach (var i in q.items) Cell(e, i, null); }
    void QuestLog()
    {
        var b = Window("log", T("Quests")); var l = Scroll(b, 560); foreach (var st in new[] { Game.At.Ready, Game.At.On, Game.At.Open, Game.At.Done }) foreach (var q in Quests.Where(q => g.Status(q) == st && (st != Game.At.Open || q.town == Zone.id)).OrderBy(q => q.town == Zone.id ? 0 : 1))
        {
            var e = Box(l, "entry " + st.ToString().ToLower()); var t = Box(e, "row between"); Text(t, q.name + (q.town == Zone.id ? "" : "  ·  " + TownOf(q.town).name), "h3", true); Text(t, st == Game.At.Done ? T("Done") : st == Game.At.Ready ? T("Ready") : st == Game.At.On ? T("In progress") : "Lv " + q.level, st == Game.At.Ready ? "good" : "dim"); Text(e, q.text, "dim"); if (st == Game.At.Done) continue;
            for (int i = 0; i < q.goals.Length; i++) Text(e, q.goals[i].text + (st == Game.At.Open ? "" : $"  ({g.s.Of(q.id).got[i]}/{q.goals[i].n})"), "goal"); Gifts(e, q); var r = Box(e, "row"); if (st == Game.At.Open) Go(r, T("Find {0}", Who(q.from).name), () => { Close(); g.Visit(q.from); }); else Go(r, T("Go there"), () => { Close(); g.Follow(q); });
        }
        int shut = Quests.Count(q => q.town == Zone.id && g.Status(q) == Game.At.Locked); if (shut > 0) Text(b, T("{0} more quests in {1} open as you go on.", shut, Zone.name), "dim");
    }
    V bigDots;
    void BigMap()
    {
        var b = Window("map", T("{0} and the North", Zone.name)); const float k = 2.35f; float w = 200 * k, h = 262 * k; var mid = new Vector2(0, 19); var e = Box(b, "", true); e.style.width = w; e.style.height = h; e.style.overflow = Overflow.Hidden; e.style.borderTopLeftRadius = e.style.borderTopRightRadius = e.style.borderBottomLeftRadius = e.style.borderBottomRightRadius = 10; var m = Box(e); m.style.position = Position.Absolute; m.style.width = 230 * k; m.style.height = 282 * k; m.style.backgroundImage = Background.FromRenderTexture(MapPicture as RenderTexture); m.style.translate = new Translate(w / 2 - 115 * k, h / 2 - (160 - mid.y) * k);
        bigDots = Box(e, "layer"); bigDots.generateVisualContent += x => Dots(x.painter2D, bigDots.contentRect, k, mid, 1.2f); var p = Zone.places; Den D(int i) => M(Here.mobs[i]).zone[0]; bool home = Zone.id == "golang"; foreach (var (t, x, z) in new[] { (Zone.name, 0f, -88f), (T("Portal"), World.It.Portal.x, World.It.Portal.z - 7), home ? (p.meadow, -34, 2) : (p.meadow, D(0).x, -D(0).z), home ? (p.west, -40, 64) : (p.west, D(1).x, -D(1).z), home ? (p.east, 40, 67) : (p.east, D(2).x, -D(2).z), (p.ruin, World.It.Arena.x * .8f, World.It.Arena.z + 19) }) { var l = Text(Box(e, "tag"), t, "name", true); l.style.fontSize = 15; l.parent.style.width = 160; l.parent.style.translate = new Translate(w / 2 + (x - mid.x) * k - 80, h / 2 + (mid.y - z) * k - 12); }
        e.RegisterCallback<ClickEvent>(c => { var at = new Vector3(mid.x + (c.localPosition.x - w / 2) / k, 0, mid.y - (c.localPosition.y - h / 2) / k); g.auto = false; if (g.Go(at)) Close(); else Toast(T("Cannot walk there"), "bad"); }); var low = Box(b, "row between"); Text(low, T("Click the map to walk there."), "dim"); Go(low, T("All towns"), Travel, "dull");
    }
    /// The ten towns. By the portal a click steps through; from anywhere else it walks there first.
    public void Travel()
    {
        var b = Window("travel", T("Ten towns")); bool near = g.AtGate; var l = Box(b, "towns"); foreach (var z in Zones)
        {
            bool here = z.id == Zone.id, can = g.Opens(z); var all = Quests.Where(q => q.town == z.id).ToList(); int done = all.Count(q => g.Status(q) == Game.At.Done); var e = On(Box(l, here ? "city here" : can ? "city" : "city shut", true), () => { if (here) { Close(); return; } if (!can) { Sound.Play("no"); Toast(T("{0} opens at level {1}", z.name, z.level[0] - 1), "bad"); return; } if (near) Main.It.Depart(z.id); else { Close(); g.Gate(); } });
            var pic = Box(e, "view"); if (Resources.Load<Texture2D>("Towns/" + z.id) is { } t) pic.style.backgroundImage = Background.FromTexture2D(t); Text(e, z.name, "t", true); Text(e, z.topic, "topic"); Text(e, here ? T("You are here") : can ? T("Level {0} to {1}", z.level[0], z.level[1]) : T("Opens at level {0}", z.level[0] - 1), here ? "good" : can ? "gold" : "dim"); Text(e, T("{0}/{1} quests", done, all.Count), "dim");
        }
        Text(b, near ? T("Pick a town to step through.") : T("Pick a town to walk to the portal first."), "dim");
    }
    public void Leaving(string town) { Has(hud, "gone", true); title?.RemoveFromHierarchy(); title = null; foreach (var p in plates.Values) Has(p.e, "gone", true); if (vitals != null) Has(vitals, "gone", true); var b = Window("leaving", "", "", false, true); Text(b, T("On the way to {0}...", town), "h2 gold", true); way = Text(b, "", "dim"); }
    Label way; public void Far(float k) => way.text = Mathf.RoundToInt(k * 100) + "%"; public void Lost() => way.text = T("That town could not be fetched. Check the connection and try again.");
    void Help()
    {
        var b = Window("help", T("How to play")); b.style.width = 540; foreach (var (t, d, a) in new (string, string, object[])[] { ("Move", "{0} or click the ground", new object[] { "W A S D" }), ("Look around", "Drag with the right button or press {0}, wheel to zoom", new object[] { "Q E" }), ("Fight", "Click a monster, or {0}. {1} next target", new object[] { "Space", "Tab" }), ("Skills", "{0} to {1}", new object[] { "1", "4" }), ("Potions", "{0}", new object[] { "5 6" }), ("Home Link", "{0} takes you back to town. Shops sell it and monsters drop it", new object[] { "7" }), ("Talk", "{0} or click a person", new object[] { "F" }), ("Panels", "{0} bag {1} quests {2} map {3} save", new object[] { "B", "J", "M", "K" }), ("Quests", "Click one on the right to walk there", new object[0]), ("Travel", "Use the portal in town to reach the other nine towns", new object[0]) }) { var r = Box(b, "row"); r.style.alignItems = Align.FlexStart; r.style.marginBottom = 6; var n = Text(r, T(t), "gold", true); n.style.width = 130; n.style.flexShrink = 0; Text(r, T(d, a), "grow"); }
        Text(b, T("This is a single-player game. Characters marked BOT are computer-controlled."), "dim").style.marginTop = 8; var o = Box(b, "row wrap"); Go(o, Sound.Off ? T("Turn sound on") : T("Turn sound off"), () => { Sound.Off = !Sound.Off; Help(); }); Go(o, T("Full screen"), Main.Full, "dull"); Go(o, Lang == "th" ? "English" : "ไทย", Main.Language, "dull"); Go(o, T("Back to the start"), () => Main.Restart(null), "dull");
    }
    static string When(Saved s) => s.When.ToString("d MMM yyyy HH:mm", CultureInfo.GetCultureInfo("en-GB"));
    V One(V to, Saved s, bool on = false) { var e = Box(to, on ? "save on" : "save"); Pic(e, Photo.Face(Guise.Of(s.data)), "face"); var t = Box(e, "grow"); var r = Box(t, "row"); Text(r, s.data.name, "gap", true); Text(r, T("Level {0}", s.data.level), "gold"); Text(t, $"{T(HeroOf(s.data.job).name)}, {TownOf(s.data.town).name}, {T("quests done: {0}", s.data.quests.Count(q => q.done))}", "small"); Text(t, When(s) + (s.auto ? ", " + T("autosave") : ""), "small"); return e; }
    void SaveList()
    {
        var b = Window("save", T("Save")); b.style.width = 580; var r = Box(b, "row"); Go(r, T("Save now"), () => Kept(g.Save(Saves.NewId()))); Go(r, T("Back to the start"), () => { if (g.Save()) Main.Restart(null); else Kept(false); }, "dull"); var mine = Saves.All().Where(s => !s.auto && s.hero == g.hero).ToList(); var l = Scroll(b, 380); l.style.marginTop = 14;
        foreach (var s in mine) { var e = One(l, s); Go(e, T("Save over"), () => Sure(T("Save over this one?"), T("The older save is replaced by the game as it is now."), T("Save over"), () => Kept(g.Save(s.id))), "dull").style.marginTop = 0; On(Text(e, "×", "x", true), () => Sure(T("Delete this save?"), T("This cannot be undone."), T("Delete"), () => { Saves.Drop(s.id); SaveList(); })); } Text(b, T("Saves stay on this computer. The game also saves by itself while you play. When you come back you can choose which one to play."), "dim").style.marginTop = 10;
    }
    void Kept(bool ok) { Sound.Play(ok ? "coin" : "no"); SaveList(); Toast(ok ? T("Saved") : T("Could not save to this computer."), ok ? "good" : "bad"); }
    void Sure(string title, string text, string yes, Action f) { var b = Window("sure", title, "", true, true); b.style.width = 420; Text(b, text); var r = Box(b, "row"); Go(r, yes, f, "danger"); Go(r, T("Cancel"), SaveList, "dull"); }
    public void Fallen(string by) { var b = Window("fallen", T("You were defeated"), "", false, true); b.style.width = 440; Text(b, T("{0} was too much this time. Nothing is lost; you keep your gold and gear.", by)); Go(Box(b, "row"), T("Return to town"), () => { Shut(); g.Wake(); }); }

    // --- talking ------------------------------------------------------------------------------------------------------------------------------
    V Speak(string text, Quest q = null) { var b = Window("talk", "", "talk", false, false, true); Pic(b, Photo.Face(npc.Puppet.Who), "big"); var s = Box(b, "grow"); var r = Box(s, "row"); Text(r, npc.name, "h1 gap", true); Text(r, npc.who.job, "dim"); Text(s, text).style.marginTop = 4; if (q != null) { Text(s, q.name, "h3 gold", true).style.marginTop = 8; } return s; }
    public void Dialog(NpcUnit n)
    {
        npc = n; var id = n.who.id; Sound.Play("click"); g.Progress("talk", id); var ready = Quests.FirstOrDefault(q => g.Status(q) == Game.At.Ready && q.End == id);
        if (ready != null) { var s = Speak(ready.done, ready); Gifts(s, ready); Go(Box(s, "row"), T("Complete quest"), () => { if (g.Finish(ready)) { if (g.Mark(id) != "" && g.Mark(id) != "…") Dialog(n); else Close(); } }); return; }
        var on = Quests.Where(q => g.Status(q) == Game.At.On && q.End == id).ToList(); var wait = on.Find(q => q.goals[0].kind is "kill" or "item"); var b = Speak(wait != null ? T("{0}. You have {1} of {2}.", wait.goals[0].text, g.s.Of(wait.id).got[0], wait.goals[0].n) : n.who.hello); var r = Box(b, "row wrap");
        foreach (var q in Quests.Where(q => g.Status(q) == Game.At.Open && q.from == id)) Go(r, "! " + q.name, () => Offer(q)); foreach (var q in on) if (q.goals[0].kind == "quiz") Go(r, T("Start: {0}", q.name), () => Quiz(q)); else if (q.goals[0].kind == "repo") Go(r, T("Hand in: {0}", q.name), () => Repo(q)); if (n.who.shop) Go(r, T("See the wares"), () => { Sound.Play("click"); scrolled = 0; Shop(); }); Go(r, T("Goodbye"), Close, "dull");
    }
    void Offer(Quest q) { Sound.Play("click"); var s = Speak(q.text, q); foreach (var x in q.goals) Text(s, x.text + (x.n > 1 && x.kind != "quiz" ? $" ({x.n})" : ""), "goal"); Gifts(s, q); var r = Box(s, "row"); Go(r, T("Accept"), () => { g.Accept(q); if (q.goals[0].kind == "quiz") Quiz(q); else if (q.goals[0].kind == "repo") Dialog(npc); else Close(); }); Go(r, T("Not now"), () => Dialog(npc), "dull"); }
    static List<X> Mix<X>(IEnumerable<X> a) => a.OrderBy(_ => R.value).ToList();
    /// Questions one after another; a wrong one is explained and asked again at the end.
    void Quiz(Quest q) { var goal = q.goals[0]; var list = Mix(Questions(goal.what)).Take(goal.n).ToList(); int right = 0; void Next() { if (list.Count == 0) { Shut(); g.Progress("quiz", goal.what, goal.n); Dialog(npc); return; } var a = list[0]; Question("quiz", q.name, a, T("{0} of {1}", right, goal.n), ok => { list.RemoveAt(0); if (ok) right++; else list.Add(a); Next(); }); } Next(); }
    void Question(string id, string title, Ask a, string step, Action<bool> then)
    {
        var b = Window(id, title, id, id != "claim", true); Text(b, step, "dim"); Text(b, a.q, "h2", true); var opts = Mix(a.a.Select((t, i) => (t, ok: i == 0))); var es = new List<V>(); bool told = false; var end = Box(b);
        void Pick(int i) { if (told || i < 0 || i >= opts.Count) return; told = true; bool ok = opts[i].ok; Sound.Play(ok ? "coin" : "no"); for (int j = 0; j < es.Count; j++) if (opts[j].ok) es[j].AddToClassList("yes"); if (!ok) es[i].AddToClassList("no"); Text(end, ok ? T("Right.") : T("Not quite."), ok ? "good" : "bad", true); Text(end, a.why); void Next() { Sound.Play("click"); then(ok); } Go(Box(end, "row"), T("Continue"), Next); choose = n => { if (n == -1) Next(); }; }
        for (int i = 0; i < opts.Count; i++) { int n = i; var e = On(Box(b, "opt"), () => Pick(n)); Text(e, "ABCD"[i].ToString(), "key", true); Text(e, opts[i].t, "grow"); es.Add(e); } end.BringToFront(); choose = Pick;
    }
    public void Claim(MobUnit m) { if (asked.Count == 0) asked.AddRange(Mix(Claims)); var a = asked[0]; asked.RemoveAt(0); Question("claim", T("{0} claims", m.name), a, T("What is wrong with that?"), ok => { Shut(); g.Answered(m, ok); }); }
    void Repo(Quest q)
    {
        var s = Speak(T("Paste the link to your repository. Make sure it is public and the README says how to run it."), q); var f = new TextField { maxLength = 200 }; f.AddToClassList("field"); f.textEdition.placeholder = "github.com/owner/repo"; s.Add(f); var err = Text(s, "", "bad"); var r = Box(s, "row");
        void Send() { if (!Regex.IsMatch(f.value.Trim(), @"^(https?://)?(www\.)?github\.com/[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}/?(\.git)?$")) { err.text = T("Enter a link such as github.com/owner/repo"); Sound.Play("no"); return; } g.Hand(q.id, f.value.Trim()); Dialog(npc); } Go(r, T("Hand in"), Send); Go(r, T("Later"), () => Dialog(npc), "dull"); f.schedule.Execute(() => f.Focus()); f.RegisterCallback<KeyDownEvent>(e => { if (e.keyCode is KeyCode.Return or KeyCode.KeypadEnter) Send(); }, TrickleDown.TrickleDown);
    }

    // --- what a thing is ---------------------------------------------------------------------------------------------------------------------------
    void Tip(V e, Action fill) { e.RegisterCallback<PointerEnterEvent>(_ => { tip.Clear(); fill(); Has(tip, "gone", false); MoveTip(); }); e.RegisterCallback<PointerLeaveEvent>(_ => HideTip()); }
    void HideTip() { if (tip != null) Has(tip, "gone", true); }
    void MoveTip() { if (tip.ClassListContains("gone")) return; var m = Mouse; var r = root.contentRect; float w = 244, h = float.IsNaN(tip.resolvedStyle.height) ? 100 : tip.resolvedStyle.height; tip.style.left = Mathf.Min(r.width - w - 8, m.x + 16); tip.style.top = Mathf.Clamp(m.y - h - 10, 8, r.height - h - 8); }
    void SkillTip(Skill k, bool when = true) { Text(tip, k.name, "t", true).style.color = Hex(k.color); Text(tip, k.text); Text(tip, T("{0} MP, {1} s", k.mp, k.cd) + (when && g.s.level < k.level ? T(", unlocks at level {0}", k.level) : ""), "dim"); }
    void ItemTip(Stack s, bool worn)
    {
        var i = It(s.id); var ra = Rarity[s.r]; Text(tip, i.name, "t", true).style.color = Hex(ra.color); Text(tip, i.Worn ? T(i.Suit ? "{0} outfit" : i.range > 5 ? "{0} ranged weapon" : "{0} melee weapon", T(ra.name)) : i.home ? T("Travel item") : i.heal > 0 || i.mana > 0 ? T("Potion") : T("Material"), "dim"); void Line(string n, float v) { if (v > 0) Text(tip, $"{T(n)} +{Mathf.Round(v * ra.k)}", "", true); } Line("Attack", i.atk); Line("Defence", i.def); Line("Health", i.hp); Line("Mana", i.mp); Text(tip, i.text);
        if (i.Worn && !worn) { float Main_(Stack x) { var y = It(x.id); return y == null ? 0 : Mathf.Round((i.Weapon ? y.atk : y.def) * Rarity[x.r].k); } float d = Main_(s) - Main_(i.Weapon ? g.s.weapon : g.s.suit); if (d != 0) Text(tip, T(i.Weapon ? "{0} attack against what you wear" : "{0} defence against what you wear", (d > 0 ? "+" : "") + d), d > 0 ? "good" : "bad"); } if (i.level > g.s.level) Text(tip, T("Needs level {0}", i.level), "bad"); Text(tip, T("Sells for {0} gold", Worth(s)), "dim");
    }

    // --- the opening screen ------------------------------------------------------------------------------------------------------------------------------
    V title; string pick; bool making; static string job = "knight", named = "";
    public void Title(Action<Hero, string, string> enter)
    {
        title?.RemoveFromHierarchy(); title = Box(root, "title", true); var slots = Saves.All(); if (slots.Count == 0) making = true; Text(title, "Prior Squad Quest", "logo", true); Text(title, Zone.name, "under"); var l = Box(title, "tongue"); foreach (var (id, n) in new[] { ("th", "ไทย"), ("en", "EN") }) On(Text(l, n, id == Lang ? "chip on" : "chip"), () => { if (id != Lang) Main.Language(); });
        if (making)
        {
            Text(title, T("Monsters made of AI mistakes have overrun the north. Make a hero and find out what went wrong.")).style.marginBottom = 12; Text(title, T("What is your name?"), "gold", true); var f = new TextField { maxLength = 14 }; f.AddToClassList("field"); f.textEdition.placeholder = T("Hero"); title.Add(f); f.value = named; f.RegisterValueChangedCallback(e => named = e.newValue);
            Text(title, T("Choose a class"), "gold", true).style.marginTop = 6; var cards = Box(title, "row between"); var kit = Box(title, "kit"); void Choose(string id, bool swing) { job = id; g.s = Hero.Fresh("Hero", id); g.Dress(); if (swing) { g.me.Puppet.Strike(); Sound.Play("click"); } foreach (var c in cards.Children()) Has(c, "on", c.userData as string == id); kit.Clear(); var j = JobOf(id); foreach (var k in j.skills) { var e = Box(kit, "can", true); Drawing(e, k.icon, Hex(k.color)); Text(e, k.name, "grow"); Tip(e, () => SkillTip(k, false)); } Text(kit, $"{j.trait.name}: {j.trait.text}", "dim").style.marginTop = 4; }
            foreach (var h in Heroes) { var c = On(Box(cards, "who", true), () => Choose(h.id, true)); c.userData = h.id; Pic(c, Photo.Face(new Guise(Game.Outfit(h.suit), h.id)), "face"); Text(c, T(h.name)); } if (g != null) Choose(job, false); else title.schedule.Execute(() => Choose(job, false));
            void Start() { var h = Hero.Fresh(string.IsNullOrWhiteSpace(f.value) ? T("Hero") : f.value, job); making = false; named = ""; Sound.Play("win"); enter(h, Saves.NewId(), Saves.NewId()); Help(); } Go(title, T("Start"), Start).style.marginTop = 14; if (slots.Count > 0) Go(title, T("Back to saves"), () => { making = false; Title(enter); }, "dull"); f.schedule.Execute(() => f.Focus()); f.RegisterCallback<KeyDownEvent>(e => { if (e.keyCode is KeyCode.Return or KeyCode.KeypadEnter) Start(); }, TrickleDown.TrickleDown);
        }
        else
        {
            if (slots.All(s => s.id != pick)) pick = slots[0].id; Text(title, T("Choose a save"), "h3 gold", true).style.marginBottom = 6; var list = Scroll(title, 380); void Play(Saved s) { Sound.Play("win"); var own = s.auto ? s.id : slots.Find(x => x.auto && x.hero == s.hero && JsonUtility.ToJson(x.data.quests.Select(q => q.id + q.done).ToArray()) == null)?.id ?? Saves.NewId(); enter(s.data, s.hero, own); }
            foreach (var s in slots) { var e = On(One(list, s, s.id == pick), () => { pick = s.id; Show(s.data); foreach (var c in list.Children()) Has(c, "on", c.userData as string == pick); }); e.userData = s.id; e.RegisterCallback<ClickEvent>(c => { if (c.clickCount == 2) Play(s); }); var x = Text(e, "×", "x", true); x.pickingMode = PickingMode.Position; x.RegisterCallback<ClickEvent>(c => { c.StopPropagation(); Ask(s); }); }
            void Ask(Saved s) { title.Clear(); Text(title, T("Delete this save?"), "h1", true); One(title, s).style.marginTop = 12; Text(title, T("This cannot be undone."), "bad"); var r = Box(title, "row"); Go(r, T("Delete"), () => { Saves.Drop(s.id); Title(enter); }, "danger"); Go(r, T("Cancel"), () => Title(enter), "dull"); }
            Go(title, T("Play"), () => Play(slots.Find(s => s.id == pick))); var row = Box(title, "row"); Go(row, T("New hero"), () => { making = true; Title(enter); }, "dull"); Show(slots.Find(s => s.id == pick).data);
        }
        if (!Saves.Web) Go(title, T("Quit"), Application.Quit, "dull");
    }
    void Show(Hero h) { if (g == null) return; g.s = h; g.Dress(); }
    public void Begin() { title?.RemoveFromHierarchy(); title = null; Has(hud, "gone", false); foreach (var p in plates.Values) p.e.RemoveFromHierarchy(); plates.Clear(); Refresh(); Log(T("Welcome to {0}.", Zone.name) + " " + T("Press H or Help to see how to play."), "good"); }
}
