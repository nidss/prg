#ifndef SURFACE_INCLUDED
#define SURFACE_INCLUDED
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DistanceFog.hlsl"

CBUFFER_START(UnityPerMaterial)
half4 _Tint, _Flash;
half _Detail, _Fade, _Sway, _Glow;
CBUFFER_END
TEXTURE2D_ARRAY(_Surfaces); SAMPLER(sampler_Surfaces);

// For each material: size of one tile in metres, how deep its pattern is, how rough and how metallic it is
// The numbers are in Light.cs. A table written here would be copied for every single pixel.
float4 _Kinds[20];

// Weather: x shadows of clouds, y haze near the ground. Flares: short lights of blows and spells, place and reach, colour.
TEXTURE2D(_Noise); SAMPLER(sampler_Noise); float4 _Weather, _FlareAt[4], _FlareIs[4]; half4 _Glare; float _Flares;
half4 Pattern(float2 uv, float k) { return SAMPLE_TEXTURE2D_ARRAY(_Surfaces, sampler_Surfaces, uv, k); }

// The pattern seen from three sides, for things that stand still in the world. Returns light and roughness, bends n.
half2 AllSides(float3 p, inout half3 n, float k, half deep)
{
    half3 w = pow(abs(n), 5); w /= w.x + w.y + w.z; w = saturate(w - .02); w /= w.x + w.y + w.z; float3 gx = ddx(p), gy = ddy(p); half4 x = .5, y = .5, z = .5;   // most faces need only one side
    UNITY_BRANCH if (w.x > 0) x = SAMPLE_TEXTURE2D_ARRAY_GRAD(_Surfaces, sampler_Surfaces, p.zy, k, gx.zy, gy.zy);
    UNITY_BRANCH if (w.y > 0) y = SAMPLE_TEXTURE2D_ARRAY_GRAD(_Surfaces, sampler_Surfaces, p.xz, k, gx.xz, gy.xz);
    UNITY_BRANCH if (w.z > 0) z = SAMPLE_TEXTURE2D_ARRAY_GRAD(_Surfaces, sampler_Surfaces, p.xy, k, gx.xy, gy.xy);
    half2 a = (x.xy * 2 - 1) * deep, b = (y.xy * 2 - 1) * deep, c = (z.xy * 2 - 1) * deep;
    n = normalize(n + half3(0, a.y, a.x) * w.x + half3(b.x, 0, b.y) * w.y + half3(c.x, c.y, 0) * w.z);
    return x.zw * w.x + y.zw * w.y + z.zw * w.z;
}

float Hash(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
float3 Swayed(float3 ws, float k) { float t = _Time.y; float2 d = float2(sin(t * 1.3 + ws.x * .35 + ws.z * .2) + .4 * sin(t * 3.1 + ws.x * 1.3), cos(t * 1.1 + ws.z * .4) + .4 * sin(t * 2.7 + ws.z * 1.1)); ws.xz += d * k; return ws; }

half3 LightUp(float3 ws, float4 cs, half3 n, half3 albedo, half rough, half metal, half ao, half3 glow, float kind, half3 smoothN)
{
    InputData i = (InputData)0; i.positionWS = ws; i.normalWS = n; i.viewDirectionWS = GetWorldSpaceNormalizeViewDir(ws); i.shadowCoord = TransformWorldToShadowCoord(ws); i.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(cs);
    i.bakedGI = SampleSH(n); i.shadowMask = half4(1, 1, 1, 1); i.preExposureMultiplier = GetPreExposureMultiplier();
    SurfaceData s = (SurfaceData)0; s.albedo = albedo; s.metallic = metal; s.smoothness = 1 - rough; s.occlusion = ao; s.alpha = 1; s.normalTS = half3(0, 0, 1);
    bool eye = kind == 13, glass = kind == 12; if (eye) { s.clearCoatMask = 1; s.clearCoatSmoothness = .96; }
    half3 c = UniversalFragmentPBR(i, s, false, true, false, eye, true, false, true).rgb;
    Light sun = GetMainLight(i.shadowCoord); half l = dot(smoothN, sun.direction), v = saturate(dot(n, i.viewDirectionWS)), shade = sun.shadowAttenuation; half3 lit = sun.color * sun.distanceAttenuation;
    if (kind == 1) c += albedo * half3(1, .28, .16) * lit * (.09 * smoothstep(-.35, .15, l) * smoothstep(.6, .05, l) * (.45 + .55 * shade)) + albedo * half3(.9, .4, .3) * i.bakedGI * .12;                              // blood under the skin
    else if (kind == 2) c += albedo * (i.bakedGI * .7 + lit * saturate(l * .5 + .5) * .22 * shade) * pow(1 - v, 3) * 1.5;                                                                         // fuzz of threads
    else if (kind == 5) { half3 h = normalize(sun.direction + i.viewDirectionWS); half up = normalize(cross(cross(smoothN, half3(0, 1, 0)) + 1e-4, smoothN)).y; half t = dot(h, normalize(half3(0, 1, 0) - smoothN * smoothN.y * .9 + n * .35)); c += albedo * lit * shade * pow(saturate(1 - t * t), 26) * .35 * saturate(l + .3); }
    else if (kind == 10 || kind == 16) c += albedo * half3(1.1, 1.25, .5) * lit * shade * pow(saturate(dot(-i.viewDirectionWS, normalize(sun.direction + n * .3))), 3) * .7;                   // sun through leaves
    else if (kind == 14) c += albedo * (lit * (.3 * shade + .06) * (pow(saturate(dot(-i.viewDirectionWS, sun.direction) * .5 + .5), 2) + .35) + i.bakedGI * (.35 + pow(1 - v, 2)));                 // light inside jelly
    half cloud = smoothstep(.53, .72, SAMPLE_TEXTURE2D(_Noise, sampler_Noise, ws.xz * .0085 + _Time.y * float2(.0055, .0024)).r) * _Weather.x; c *= lerp(1, half3(.62, .69, .82), cloud * (.25 + .75 * shade));
    UNITY_BRANCH if (_Flares > 0) for (int f = 0; f < 4; f++) { float3 d = _FlareAt[f].xyz - ws; half near = saturate(1 - dot(d, d) * _FlareAt[f].w); c += (albedo + .03) * _FlareIs[f].rgb * (near * near * saturate(dot(n, normalize(d)) * .65 + .35)); }
    return c + glow;
}
half Gust(float2 p) { return SAMPLE_TEXTURE2D(_Noise, sampler_Noise, p * .021 - _Time.y * float2(.05, .022)).r; }   // wind over the grass
// Haze lies low and thickens with distance; towards the sun it glows.
half3 Fogged(half3 c, float4 cs, float3 ws)
{
    float3 v = ws - _WorldSpaceCameraPos; float d = length(v); half s = saturate(dot(v / max(d, .01), _MainLightPosition.xyz)); s *= s * s; half h = _Weather.y * .16 * (1 - exp(-max(0, d - 9) * .016)) * exp(-max(0, ws.y) * .16);
    half3 far = unity_FogColor.rgb; return BlendDistanceFog(lerp(c, far, h), cs).rgb + (BlendDistanceFog(half3(0, 0, 0), cs).rgb + far * h) * _Glare.rgb * s;
}
#endif
