using System.Linq;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;

/// Starts the game, reads mouse and keys, and moves the camera.
public class Main : MonoBehaviour
{
    public static Main It; static string resume; static (Hero h, string hero, string own, bool gate)? coming; public Game game; public UI ui; public Camera cam; World world; Fx fx; UnityEngine.Light sun;
    public float yaw, pitch = 24, far = 7.6f; float giant, now = 7.6f, titleK = 1, shake; Vector3 focus; bool turning, title = true; Vector2 grab; Volume soft; Texture2D arrow, sword, talk; string over = ""; float look;

    public static void Shake(float k) { if (It) It.shake = Mathf.Max(It.shake, k); }
    public static void Language() { PlayerPrefs.SetString("lang", Data.Lang == "th" ? "en" : "th"); if (It.game.started) { It.game.Save(); Restart(It.game.own); } else Restart(null); }
    public static void Restart(string save) { if (It.game.started) It.game.Save(); PlayerPrefs.Save(); resume = save; Photo.Clear(); SceneManager.LoadScene(0); }
    public static void Full() { if (Saves.Web) { Page.Full(); return; } if (Screen.fullScreen) Screen.SetResolution(1440, 860, FullScreenMode.Windowed); else { var r = Screen.currentResolution; Screen.SetResolution(r.width, r.height, FullScreenMode.FullScreenWindow); } }

    /// The first time, a window that fills most of the screen, whatever its density.
    static void Window() { if (Saves.Web || System.Environment.GetCommandLineArgs().Contains("-screen-width") || PlayerPrefs.HasKey("window")) return; PlayerPrefs.SetInt("window", 1); var r = Screen.currentResolution; int w = Mathf.RoundToInt(r.width * .82f); Screen.SetResolution(w, Mathf.Min(Mathf.RoundToInt(w * .6f), Mathf.RoundToInt(r.height * .82f)), FullScreenMode.Windowed); }

    void Awake()
    {
        It = this; Shader.SetGlobalVector("_Hero", Vector4.zero); Application.targetFrameRate = Saves.Web ? -1 : 60; Window(); Data.Load(PlayerPrefs.GetString("lang", "th")); var town = coming?.h.town ?? (resume == null ? null : Saves.All().FirstOrDefault(x => x.id == resume))?.data.town ?? Saves.All().FirstOrDefault()?.data.town ?? "golang";
        if (Files.Have(town)) { Begin(); return; } enabled = false; Page.Say(0); void Get() => StartCoroutine(Files.Fetch(town, Page.Say, ok => { if (ok) Begin(); else Page.Fail(); })); Get();
    }
    void Begin()
    {
        enabled = true; var s = resume == null ? null : Saves.All().FirstOrDefault(x => x.id == resume); resume = null; var on = coming; coming = null; Data.Go(on?.h.town ?? s?.data.town ?? Saves.All().FirstOrDefault()?.data.town ?? "golang"); sun = Light.Daylight(Data.Zone.id == "golang" ? null : Data.Zone.look); Files.Trim(Data.Zone.id); cam = Light.Camera(); world = World.Make(); fx = Fx.Make(); Sound.Load(gameObject); UI.MapPicture = Picture();
        arrow = Resources.Load<Texture2D>("Cursors/arrow"); sword = Resources.Load<Texture2D>("Cursors/sword"); talk = Resources.Load<Texture2D>("Cursors/talk"); Point("");
        ui = new UI(Resources.Load<PanelSettings>("UI/panel"), gameObject); game = new Game(Hero.Fresh("Hero")) { ui = ui }; ui.g = game; focus = game.me.pos;
        if (on is var (h, hero, own, gate)) { titleK = 0; Enter(h, hero, own); if (gate) { game.Arrive(); focus = game.me.pos; yaw = World.It.PortalTurn; game.Save(); ui.Log(Data.T("You arrive in {0}.", Data.Zone.name), "good"); } } else if (s != null) { titleK = 0; Enter(s.data, s.hero, s.id); } else ui.Title(Enter); gameObject.AddComponent<Tour>(); Page.Ready();
    }
    /// Another town is another start of the scene, with the same hero.
    void Leave(Hero h, string hero, string own, bool gate) { coming = (h, hero, own, gate); ui.Leaving(Data.TownOf(h.town).name); StartCoroutine(Load()); System.Collections.IEnumerator Load() { yield return null; yield return null; bool ok = true; if (!Files.Have(h.town)) yield return Files.Fetch(h.town, ui.Far, k => ok = k); if (!ok) { h.town = Data.Zone.id; h.placed = false; ui.Lost(); } Photo.Clear(); if (!ok) yield return new WaitForSeconds(3); SceneManager.LoadScene(0); } }
    public void Depart(string town) { if (!game.started || !game.Opens(Data.TownOf(town))) return; game.Save(); game.started = false; game.s.town = town; game.s.placed = false; Sound.Play("win"); Leave(game.s, game.hero, game.own, true); }
    public void Enter(Hero h, string hero, string own) { if (h.town != Data.Zone.id) { Leave(h, hero, own, false); return; } game.Enter(h, hero, own); game.started = true; title = false; focus = game.me.pos; yaw = 0; ui.Begin(); game.Save(); }

    /// The land from above, for the maps.
    Texture Picture()
    {
        var c = new GameObject("Map").AddComponent<Camera>(); c.orthographic = true; c.orthographicSize = 141; c.aspect = 230f / 282; c.transform.SetPositionAndRotation(new Vector3(0, 120, 19), Quaternion.Euler(90, 0, 0)); c.farClipPlane = 200; c.clearFlags = CameraClearFlags.SolidColor; c.backgroundColor = new Color(.3f, .42f, .34f); var rt = new RenderTexture(1150, 1410, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { useMipMap = true, autoGenerateMips = true, filterMode = FilterMode.Trilinear }; bool fog = RenderSettings.fog; RenderSettings.fog = false; Light.Weather(false); c.targetTexture = rt; world.Draw(Vector3.zero, c); c.Render(); c.targetTexture = null; Light.Weather(true); RenderSettings.fog = fog; Destroy(c.gameObject); return rt;
    }
    void Point(string what) { if (what == over && Time.frameCount > 1) return; over = what; var t = what == "mob" ? sword : what == "npc" ? talk : arrow; UnityEngine.Cursor.SetCursor(t, what == "" ? new Vector2(4, 3) : new Vector2(3, 3), CursorMode.Auto); }

    /// What the pointer is on: someone, or a place on the ground.
    public (Unit unit, Vector3? at) Under(Vector2 mouse)
    {
        var ray = cam.ScreenPointToRay(mouse); Unit unit = null; float best = 1e9f; foreach (var u in game.All) { if (u == game.me || u.dead || !u.Puppet.gameObject.activeSelf) continue; foreach (var f in new[] { .25f, .7f }) { var p = u.pos + Vector3.up * u.tall * f; float d = Vector3.Distance(p, ray.origin); if (d < best && Vector3.Cross(ray.direction, p - ray.origin).magnitude < Mathf.Max(u.size, u.tall * .36f)) { best = d; unit = u; } } }
        float was = 0; for (float t = 1; t < 150; t += .4f + t * .012f)
        {
            var p = ray.GetPoint(t); float wall = world.Wall(p); if (wall > 0 && wall > p.y) return (t < best ? null : unit, null);
            if (world.Height(p.x, p.z) > p.y) { float a = was, b = t; for (int i = 0; i < 12; i++) { float m = (a + b) / 2; var q = ray.GetPoint(m); if (world.Height(q.x, q.z) > q.y) b = m; else a = m; } return (b < best - 2 ? null : unit, ray.GetPoint(b)); } was = t;
        } return (unit, null);
    }

    void Update()
    {
        if (game == null) return; if (Saves.Web) Ease();
        float dt = Mathf.Min(Time.deltaTime, .05f); Keys(dt); game.Tick(dt, Steer(), cam.transform.position); fx.Tick(dt); fx.Mark(game.target);
    }
    /// A computer that cannot keep up gets a coarser picture, step by step, for as long as the page is open.
    static float easeT, easeSum; static int easeN;
    void Ease()
    {
        float t = Time.unscaledDeltaTime; if (t > .4f || Time.timeSinceLevelLoad < 4) { easeT = easeSum = easeN = 0; return; } easeSum += t; easeN++; if ((easeT += t) < 2.5f) return; float mid = easeSum / easeN; easeT = easeSum = easeN = 0;
        var urp = (UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset)UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline; if (mid < .026f || urp.renderScale < .56f) return; urp.renderScale = Mathf.Max(.55f, urp.renderScale - .15f); if (urp.renderScale < .8f) urp.msaaSampleCount = 1; Debug.Log($"EASE {mid * 1000:0} ms, now {urp.renderScale:0.00}");
    }
    bool Typing => ui.root.focusController?.focusedElement is TextField or VisualElement { parent: TextField };
    /// What was pasted in the browser: the page hands it over, since the game itself cannot read the clipboard there.
    public void Paste(string text)
    {
        var f = ui?.root.focusController?.focusedElement as VisualElement; while (f != null && f is not TextField) f = f.parent; if (f is not TextField field) return;
        text = text.Replace("\r", "").Replace("\n", " ").Trim(); string v = field.value ?? ""; int a = Mathf.Clamp(Mathf.Min(field.cursorIndex, field.selectIndex), 0, v.Length), b = Mathf.Clamp(Mathf.Max(field.cursorIndex, field.selectIndex), 0, v.Length);
        text = text.Substring(0, Mathf.Clamp(field.maxLength < 0 ? text.Length : field.maxLength - v.Length + b - a, 0, text.Length)); field.value = v.Substring(0, a) + text + v.Substring(b); field.SelectRange(a + text.Length, a + text.Length);
    }
    void Keys(float dt)
    {
        var mouse = (Vector2)Input.mousePosition; bool flat = title || ui.Over(mouse);
        if (!title && Input.GetMouseButtonDown(1) && !flat) { turning = true; grab = mouse; } if (Input.GetMouseButtonUp(1)) turning = false;
        if (turning) { var d = mouse - grab; grab = mouse; float k = 860f / Mathf.Max(400, Screen.height); yaw += d.x * .3f * k; pitch = Mathf.Clamp(pitch - d.y * .23f * k, -6, 70); }
        if (!flat && !ui.Busy) far = Mathf.Clamp(far * (1 - Input.mouseScrollDelta.y * .06f), 2.8f, 15);
        if (title || Typing) return; if (Input.GetMouseButtonDown(0) && !flat) { if (ui.Busy) ui.Close(); else if (!game.me.dead) { var (u, at) = Under(mouse); if (u != null) game.Click(u); else if (at is Vector3 p) { game.auto = false; if (game.Go(p)) fx.Ring(game.path[^1], .7f, new Color(1, .95f, .7f), .45f); } } }
        if ((look -= dt) < 0) { look = .1f; var u = flat || ui.Busy || turning ? null : Under(mouse).unit; Point(u is MobUnit ? "mob" : u is NpcUnit ? "npc" : ""); }
        bool K(KeyCode c) => Input.GetKeyDown(c); if (K(KeyCode.Escape)) { if (ui.Busy) ui.Close(); else { game.target = null; game.auto = false; } return; }
        for (int i = 0; i < 4; i++) if (K(KeyCode.Alpha1 + i) || K(KeyCode.Keypad1 + i)) { if (!ui.Key(i) && !ui.Busy) game.Cast(i); return; } if (K(KeyCode.Return) || K(KeyCode.KeypadEnter)) { ui.Key(-1); return; }
        foreach (var (c, id) in new[] { (KeyCode.B, "bag"), (KeyCode.I, "bag"), (KeyCode.J, "log"), (KeyCode.L, "log"), (KeyCode.M, "map"), (KeyCode.H, "help"), (KeyCode.K, "save") }) if (K(c)) { ui.Toggle(id); return; }
        if (ui.Busy || game.me.dead) return; if (K(KeyCode.Space)) game.Attack(); if (K(KeyCode.Tab)) game.Cycle(); if (K(KeyCode.F)) { if (game.Near != null) game.Talk(game.Near); else if (game.AtGate) ui.Travel(); } if (K(KeyCode.Alpha5)) game.Quick("potion_hp"); if (K(KeyCode.Alpha6)) game.Quick("potion_mp"); if (K(KeyCode.Alpha7)) game.GoHome();
        yaw += ((Input.GetKey(KeyCode.Q) ? 1 : 0) - (Input.GetKey(KeyCode.E) ? 1 : 0)) * dt * 130;
    }
    public Vector3 Forced;
    Vector3 Steer()
    {
        if (Forced != Vector3.zero) return Forced; if (title || ui.Busy || Typing || Input.GetKey(KeyCode.LeftCommand)) return Vector3.zero; float x = 0, y = 0; if (Input.GetKey(KeyCode.D) || Input.GetKey(KeyCode.RightArrow)) x++; if (Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.LeftArrow)) x--; if (Input.GetKey(KeyCode.W) || Input.GetKey(KeyCode.UpArrow)) y++; if (Input.GetKey(KeyCode.S) || Input.GetKey(KeyCode.DownArrow)) y--;
        return x == 0 && y == 0 ? Vector3.zero : Quaternion.Euler(0, yaw, 0) * new Vector3(x, 0, y).normalized;
    }
    void LateUpdate()
    {
        if (game == null) return;
        float dt = Mathf.Min(Time.deltaTime, .05f); foreach (var u in game.All) u.Puppet.Late(dt); var p = game.me.pos; focus.x += (p.x - focus.x) * Mathf.Min(1, dt * 14); focus.z += (p.z - focus.z) * Mathf.Min(1, dt * 14); focus.y += (p.y - focus.y) * Mathf.Min(1, dt * 8); titleK += ((title ? 1 : 0) - titleK) * Mathf.Min(1, dt * 2.6f); if (titleK < .002f) titleK = 0;
        bool big = !title && game.target is MobUnit { dead: false } b0 && b0.spec.boss && Unit.Flat(b0.pos, p) < 20; giant += ((big ? 1 : 0) - giant) * Mathf.Min(1, dt * 2.5f);   // stand back from a boss
        float k = titleK, up = Mathf.Lerp(1.15f + giant * .75f, .8f, k), want = Mathf.Lerp(Mathf.Lerp(far, Mathf.Max(far, 11.5f), giant), 3.6f, k); var q = Quaternion.Euler(Mathf.Lerp(pitch, 5, k), yaw + k * 196, 0); var back = q * Vector3.back; var mid = focus + Vector3.up * up; float d = want; for (float t = 1; t < want; t += .25f) { var e = mid + back * t; if (world.Height(e.x, e.z) + .3f > e.y) { d = Mathf.Max(1.4f, t - .4f); break; } } if (Physics.SphereCast(mid, .28f, back, out var wall, want)) d = Mathf.Min(d, Mathf.Max(1.4f, wall.distance));
        now += (d - now) * Mathf.Min(1, dt * (d < now ? 16 : 4)); var eye = mid + back * now; eye.y = Mathf.Max(eye.y, world.Height(eye.x, eye.z) + .25f); shake = Mathf.Max(0, shake - dt * 1.4f); eye += Random.insideUnitSphere * shake * shake * .5f; cam.transform.SetPositionAndRotation(eye, Quaternion.LookRotation(mid - eye)); cam.ResetProjectionMatrix(); if (k > 0) { var m = cam.projectionMatrix; m.m02 -= .34f * k; cam.projectionMatrix = m; }
        if (!soft) { soft = new GameObject("Soft distance").AddComponent<Volume>(); soft.priority = 1; var far = soft.profile.Add<DepthOfField>(true); far.mode.value = DepthOfFieldMode.Gaussian; far.gaussianStart.value = 6; far.gaussianEnd.value = 30; far.gaussianMaxRadius.value = .8f; } soft.weight = k; soft.enabled = k > .02f;   // the town behind the hero on the title
        sun.transform.eulerAngles = Light.Sun + Vector3.up * (190 * k); Shader.SetGlobalVector("_Hero", new Vector4(p.x, p.y + .8f, p.z, title ? 0 : 1)); world.Tick(eye, p + Vector3.up * .8f); ui.Frame(dt, cam);
    }
    void OnApplicationQuit() { if (game?.started == true) game.Save(); }
    void OnApplicationFocus(bool on) { if (!on && game?.started == true) game.Save(); }
}
