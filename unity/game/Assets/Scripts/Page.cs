using System.Runtime.InteropServices;

/// The page around the game in a browser: it keeps its loading bar up until the first town is there.
public static class Page
{
#if UNITY_WEBGL && !UNITY_EDITOR
    [DllImport("__Internal")] static extern void PageSay(float k);
    [DllImport("__Internal")] static extern void PageReady();
    [DllImport("__Internal")] static extern void PageFail();
    [DllImport("__Internal")] static extern void PageFull();
    public static void Say(float k) => PageSay(k);
    public static void Ready() => PageReady();
    public static void Fail() => PageFail();
    public static void Full() => PageFull();
#else
    public static void Say(float k) { }
    public static void Ready() { }
    public static void Fail() { }
    public static void Full() { }
#endif
}
