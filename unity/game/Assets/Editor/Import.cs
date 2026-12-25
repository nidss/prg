using System.Linq;
using UnityEditor;
using UnityEngine;

/// How the files that Blender writes become assets.
class Import : AssetPostprocessor
{
    public override uint GetVersion() => 4;
    static readonly string[] Loops = { "idle", "guard", "walk", "run", "box" };

    void OnPreprocessModel()
    {
        var m = (ModelImporter)assetImporter;
        m.materialImportMode = ModelImporterMaterialImportMode.None; m.importCameras = m.importLights = false; m.isReadable = true;
        m.animationType = ModelImporterAnimationType.Legacy; m.importNormals = ModelImporterNormals.Import; bool land = assetPath.Contains("/town-") || assetPath.Contains("/nature-"); m.importTangents = land ? ModelImporterTangents.None : ModelImporterTangents.CalculateMikk;   // land takes its pattern from the world, not from its own surface
        m.meshCompression = land ? ModelImporterMeshCompression.Medium : ModelImporterMeshCompression.Low; m.animationCompression = ModelImporterAnimationCompression.KeyframeReduction; m.skinWeights = ModelImporterSkinWeights.Standard;
        m.animationRotationError = m.animationPositionError = .15f; m.optimizeMeshVertices = m.optimizeMeshPolygons = true;
    }

    void OnPreprocessAnimation()
    {
        var m = (ModelImporter)assetImporter; var clips = m.defaultClipAnimations;
        foreach (var c in clips) { c.name = c.name.Split('|').Last(); c.wrapMode = Loops.Contains(c.name) ? WrapMode.Loop : WrapMode.ClampForever; }
        m.clipAnimations = clips;
    }

    void OnPreprocessTexture()
    {
        var t = (TextureImporter)assetImporter;
        if (assetPath.StartsWith("Assets/Resources/Towns")) { t.wrapMode = TextureWrapMode.Clamp; t.npotScale = TextureImporterNPOTScale.None; t.mipmapEnabled = false; t.maxTextureSize = 512; t.textureCompression = TextureImporterCompression.Compressed; return; }
        if (!assetPath.StartsWith("Assets/Art/surfaces")) return;
        t.textureShape = TextureImporterShape.Texture2DArray; t.sRGBTexture = false; t.mipmapEnabled = true; t.anisoLevel = 8; t.filterMode = FilterMode.Trilinear; t.wrapMode = TextureWrapMode.Repeat; t.maxTextureSize = 8192; t.alphaIsTransparency = false;
        var s = new TextureImporterSettings(); t.ReadTextureSettings(s); s.flipbookColumns = 5; s.flipbookRows = 4; t.SetTextureSettings(s);
    }
}
