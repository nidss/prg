// The land: grass, trodden paths, river banks, paved streets with a line of light along the kerb, and old paving at the ruins.
Shader "Game/Ground"
{
    Properties { _Surfaces ("Patterns", 2DArray) = "" {} _Soil ("Colours", 2D) = "white" {} _Mask ("Path, shore, ruins, kerb", 2D) = "black" {} _Stone ("Paving", Color) = (.6,.6,.58,1) _Neon ("Light", Color) = (.35,.81,.91,1) _Paving ("Slabs, pixels, hexagons, planks, circuit", Float) = 0 _Floor ("What the open land is", Float) = 16 _Cliff ("Bare rock", Color) = (.63,.59,.55,1) _Ruin ("Old paving", Color) = (.63,.61,.63,1) _Lawn ("Shade of the land", Color) = (.925,.953,.893,1) _Grey ("Less colour", Float) = .14 _Heat ("Light from lava", Color) = (0,0,0,1) }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry+10" }
        HLSLINCLUDE
        #pragma target 3.5
        #include "Surface.hlsl"
        TEXTURE2D(_Soil); SAMPLER(sampler_Soil); TEXTURE2D(_Mask); SAMPLER(sampler_Mask); half4 _Stone, _Neon, _Cliff, _Ruin, _Lawn, _Heat; float _Paving, _Floor, _Grey;
        struct In { float4 p : POSITION; float3 n : NORMAL; };
        struct Out { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; };
        Out Vert(In i) { Out o; o.ws = TransformObjectToWorld(i.p.xyz); o.cs = TransformWorldToHClip(o.ws); o.n = i.n; return o; }
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            float2 H2(float2 p) { return frac(sin(float2(dot(p, float2(127.1, 311.7)), dot(p, float2(269.5, 183.3)))) * 43758.5453); }
            float VN(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(H2(i).x, H2(i + float2(1, 0)).x, f.x), lerp(H2(i + float2(0, 1)).x, H2(i + 1).x, f.x), f.y); }
            float2 Mod(float2 a, float2 b) { return a - b * floor(a / b); }
            // One tile: how much of it is stone and not gap, its own shade, and how much of it is a line of light
            float3 Tile(float2 p)
            {
                float w = max(.012, (fwidth(p.x) + fwidth(p.y)) * .7);
                if (_Paving < 1.5) { float2 e = .5 - abs(frac(p) - .5); return float3(smoothstep(0, .025 + w, min(e.x, e.y)), H2(floor(p)).x * 1.7 - .3, 0); }
                if (_Paving < 2.5) { float2 s = float2(1, 1.732), q = p / 1.5, a = Mod(q, s) - s * .5, b = Mod(q + s * .5, s) - s * .5, g = dot(a, a) < dot(b, b) ? a : b, u = abs(g); float d = .5 - max(u.x, dot(u, float2(.5, .866))); return float3(smoothstep(0, .025 + w, d), H2(floor((q - g) * 4 + .5)).x, 0); }
                if (_Paving < 3.5) { float g = p.y / .5, i = floor(g), x = (p.x + H2(float2(i, 3)).x * 5) / 3.2, e = min((.5 - abs(frac(g) - .5)) * .5, (.5 - abs(frac(x) - .5)) * 3.2); return float3(smoothstep(0, .02 + w, e), H2(float2(i, floor(x))).x + (VN(p * float2(1.4, 14)) - .5) * .5, 0); }
                float2 g = p / 2.6, i = floor(g), f = (frac(g) - .5) * 2.6, r = H2(i); if (r.x < .5) f = float2(-f.y, f.x); if (r.y < .5) f.x = -f.x;
                float t = min(abs(f.y - .5), abs(length(f - float2(1.3, -1.3)) - .8)); t = min(t, abs(length(f - float2(-.6, -.6)) - .16)); float2 e = 1.3 - abs(f); return float3(smoothstep(0, .025 + w, min(e.x, e.y)), r.x * .7, smoothstep(.035 + w * .5, .012, t));
            }
            // One pattern at two sizes, turned, so that it never shows where it repeats
            half4 Twice(float2 p, float k, float size) { half4 a = Pattern(p / size, k), b = Pattern(float2(p.y, -p.x) / (size * 3.7) + .37, k); return half4((a.xy * 2 - 1) * .8 + (b.xy * 2 - 1).yx * float2(-1, 1) * .35, a.zw * .65 + b.zw * .35); }
            half4 Frag(Out i) : SV_Target
            {
                float2 p = i.ws.xz, uv = float2((p.x + 115) / 230, (p.y + 122) / 282); half4 m = SAMPLE_TEXTURE2D(_Mask, sampler_Mask, uv); half3 soil = SAMPLE_TEXTURE2D(_Soil, sampler_Soil, uv).rgb;
                half4 g = Twice(p, _Floor, 1.7), s = Twice(p, 17, 2.3), a = Twice(p, 18, 1.9); float shore = (m.g - .5) * 8, kerb = (m.a - .5) * 2;
                half path = smoothstep(.25, .75, m.r + (s.z - .5) * .9 - (g.z - .5) * .5), bank = smoothstep(2.6, 1.7, shore + (g.z - .5) * 2.2), dirt = max(path, bank), wet = smoothstep(1.1, .1, shore);
                half4 q = lerp(lerp(g, s, path), a, bank); soil = lerp(soil, dot(soil, .333), _Grey); half3 c = soil * lerp(lerp(pow(abs(_Lawn.rgb), 2.2), 1, dirt), half3(.8, .76, .7), bank) * (.42 + q.z * 1.16); half r = lerp(lerp(.93, .9, dirt), .34, wet); c *= 1 - wet * .38; if (_Floor > 15.5 && _Floor < 16.5) c *= lerp(lerp(.86, 1.14, Gust(p)), 1, dirt); half3 bump = half3(q.xy * lerp(1.0, .75, dirt), 0); half3 glow = _Heat.rgb * smoothstep(2.4, .3, shore) * (.5 + g.z);
                float steep = smoothstep(.86, .7, i.n.y); if (steep > 0) { half3 n2 = i.n; half2 w = AllSides(i.ws / 1.9, n2, 7, 1); c = lerp(c, pow(abs(_Cliff.rgb), 2.2) * (.4 + w.x * 1.2), steep); }
                if (m.b > .02) { half4 t = Pattern(p / 3.1 + .2, 7); half on = saturate(smoothstep(.2, .6, m.b + (t.z - .5) * 1.2)); c = lerp(c, pow(abs(_Ruin.rgb), 2.2) * (.3 + t.z * 1.35), on); bump = lerp(bump, half3((t.xy * 2 - 1) * 1.2, 0), on); r = lerp(r, .82, on); }
                float w = max(.02, fwidth(kerb)), on = smoothstep(w, -w, kerb);
                if (on > .001)
                {
                    half4 t; float edge = smoothstep(-.32 - w, -.32 + w, kerb); half3 q3 = half3(1, .5, 0); if (_Paving < .5) t = Pattern(p / 2.4, 19); else { q3 = Tile(p); t = _Paving < 1.5 ? Pattern(p / 1.1, 6) : _Paving < 2.5 ? Pattern(p / 1.9, 7) : _Paving < 3.5 ? Pattern(p.yx / 1.2, 8) : Pattern(p / 1.5, 6); t.z = lerp(.5, t.z, _Paving < 2.5 && _Paving > 1.5 ? .5 : .8); t.xy = lerp(.5, t.xy, .55); } half3 slab = pow(abs(_Stone.rgb), 2.2) * lerp((_Paving < .5 ? half3(1.04, 1.1, 1.2) : 1) * (.46 + t.z * 1.3) * (.8 + q3.y * .42) * lerp(.36, 1, q3.x), 1.3, edge); half line_ = smoothstep(.045 + w, .03, abs(kerb + .4));
                    c = lerp(c, slab, on); bump = lerp(bump, half3((t.xy * 2 - 1) * (1 - edge) * .9, 0), on); r = lerp(r, .62 + (t.w - .5) * .4, on); glow = pow(abs(_Neon.rgb), 2.2) * (line_ * .9 + q3.z * .42 * (1 - edge) * smoothstep(-.5, -.9, kerb)) * on;
                }
                half3 n = normalize(i.n + half3(bump.x, 0, bump.y)); half3 o = LightUp(i.ws, i.cs, n, c, r, 0, saturate(.7 + q.z * .6), glow, 17, normalize(i.n)); return half4(Fogged(o, i.cs, i.ws), 1);
            }
            ENDHLSL
        }
        Pass { Tags { "LightMode"="DepthOnly" } ColorMask R
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            half4 Frag(Out i) : SV_Target { return i.cs.z; }
            ENDHLSL }
        Pass { Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareNormalsTexture.hlsl"
            half4 Frag(Out i) : SV_Target { return half4(PackNormalWSToTexture(normalize(i.n)), 0); }
            ENDHLSL }
        Pass { Tags { "LightMode"="ShadowCaster" } ColorMask 0
            HLSLPROGRAM
            #pragma vertex Cast
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection;
            Out Cast(In i) { Out o = Vert(i); o.cs = ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(o.ws, o.n, _LightDirection))); return o; }
            half4 Frag(Out i) : SV_Target { return 0; }
            ENDHLSL }
    }
}
