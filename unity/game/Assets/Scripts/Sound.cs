using System.Collections.Generic;
using UnityEngine;

/// Short sounds, worked out when the game starts.
public static class Sound
{
    static readonly Dictionary<string, AudioClip> clips = new(); static AudioSource source; const int Rate = 44100;
    public static bool Off { get => PlayerPrefs.GetInt("mute", 0) == 1; set => PlayerPrefs.SetInt("mute", value ? 1 : 0); }
    /// A note: when it starts, how long, how loud, from which pitch to which, and how bright (0 round, 1 sharp).
    static void Tone(float[] o, float at, float len, float vol, float from, float to, float bright = 0, float noise = 0)
    {
        double phase = 0; int a = (int)(at * Rate), n = (int)(len * Rate); var r = new System.Random(3); float was = 0;
        for (int i = 0; i < n && a + i < o.Length; i++)
        {
            float t = i / (float)n, f = from * Mathf.Pow(to / from, t); phase += f / Rate; float x = (float)(phase * 2 * System.Math.PI), s = Mathf.Sin(x) + bright * (Mathf.Sin(2 * x) * .4f + Mathf.Sin(3 * x) * .3f); was += ((float)r.NextDouble() * 2 - 1 - was) * .35f;
            o[a + i] += (s * (1 - noise) + was * noise * 2) * vol * Mathf.Min(1, i / 90f) * Mathf.Pow(1 - t, 2.2f);
        }
    }
    static void Make(string name, float len, System.Action<float[]> f) { var d = new float[(int)(len * Rate)]; f(d); var c = AudioClip.Create(name, d.Length, 1, Rate, false); c.SetData(d, 0); clips[name] = c; }
    public static void Load(GameObject on)
    {
        source = on.AddComponent<AudioSource>(); source.spatialBlend = 0; if (clips.Count > 0) return;
        Make("click", .1f, d => Tone(d, 0, .08f, .22f, 480, 660)); Make("step", .1f, d => Tone(d, 0, .08f, .14f, 130, 70, 0, .7f)); Make("swing", .25f, d => Tone(d, 0, .2f, .2f, 300, 140, 0, .95f));
        Make("hit", .25f, d => { Tone(d, 0, .18f, .3f, 180, 55, .5f, .35f); Tone(d, 0, .05f, .16f, 1100, 400, .6f); }); Make("coin", .4f, d => { Tone(d, 0, .12f, .14f, 988, 988, .4f); Tone(d, .08f, .28f, .14f, 1319, 1319, .4f); });
        Make("no", .3f, d => Tone(d, 0, .25f, .16f, 200, 115, .8f)); Make("roar", 1.2f, d => { Tone(d, 0, 1.1f, .4f, 95, 48, 1f, .45f); Tone(d, .05f, .9f, .2f, 150, 70, 1f, .3f); }); Make("win", .9f, d => { float[] f = { 523, 659, 784, 1047 }; for (int i = 0; i < 4; i++) Tone(d, i * .1f, .45f, .17f, f[i], f[i], .25f); });
    }
    public static void Play(string name, float vol = 1) { if (!Off && source && clips.TryGetValue(name, out var c)) source.PlayOneShot(c, vol); }
}
