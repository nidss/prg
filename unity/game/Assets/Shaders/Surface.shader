// Everything that is modelled: colour and shade sit on the corners, uv1.x says what it is made of, uv1.y how much it glows.
Shader "Game/Surface"
{
    Properties
    {
        _Surfaces ("Patterns", 2DArray) = "" {}
        _Tint ("Tint", Color) = (1,1,1,1)
        _Flash ("Flash", Color) = (0,0,0,0)
        _Detail ("Size of the pattern", Float) = 1
        _Fade ("Fade", Range(0,1)) = 1
        _Sway ("Sway", Float) = 0
        _Glow ("Glow", Float) = 2.4
        [Toggle(_ALLSIDES)] _AllSides ("Pattern from all sides", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #pragma target 3.5
        #pragma shader_feature_local _ALLSIDES
        #pragma multi_compile_local_fragment _ _OPEN   // only what may stand before the hero: a pixel that may vanish keeps the card from skipping what is hidden
        #pragma multi_compile_instancing
        #include "Surface.hlsl"
        struct In { float4 p : POSITION; float3 n : NORMAL; float4 t : TANGENT; float4 c : COLOR; float2 uv : TEXCOORD0; float2 made : TEXCOORD1; UNITY_VERTEX_INPUT_INSTANCE_ID };
        struct Out { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; half4 t : TEXCOORD2; half4 c : TEXCOORD3; float2 uv : TEXCOORD4; nointerpolation float2 made : TEXCOORD5; };
        Out Vert(In i)
        {
            Out o = (Out)0; UNITY_SETUP_INSTANCE_ID(i); o.ws = TransformObjectToWorld(i.p.xyz);
            #if defined(_ALLSIDES)
            if (_Sway > 0) o.ws = Swayed(o.ws, _Sway * saturate(i.p.y * .25) * (floor(i.made.x) == 10 || floor(i.made.x) == 16));
            #endif
            o.cs = TransformWorldToHClip(o.ws); o.n = TransformObjectToWorldNormal(i.n); o.t = half4(TransformObjectToWorldDir(i.t.xyz), i.t.w * GetOddNegativeScale()); o.c = half4(pow(abs(i.c.rgb), 2.2), i.c.a); o.uv = i.uv; o.made = i.made; return o;
        }
        void Melt(float4 cs)
        {
            #if !defined(_ALLSIDES)
            if (_Fade < 1) clip(_Fade - Hash(floor(cs.xy)) - .001);
            #endif
        }
        float4 _Hero;   // where the hero stands; w 0 switches this off
        // Whatever stands between the eye and the hero, or right before the eye, opens up.
        void Part(float4 cs, float3 ws)
        {
            #if defined(_ALLSIDES) && defined(_OPEN)
            if (_Hero.w < .5) return; float3 v = _Hero.xyz - _WorldSpaceCameraPos, p = ws - _WorldSpaceCameraPos; float L = length(v); v /= L; float t = dot(p, v), r = length(p - v * t) * L / max(t, .05);
            float open = t > 0 && t < L - .9 ? 1 - smoothstep(.95, 1.75, r) * .999 : 0; open = max(open, 1 - (_Sway > 0 ? smoothstep(2.6, 5.2, length(p)) : smoothstep(.9, 2.4, length(p)))); clip(1 - open * 1.02 - Hash(floor(cs.xy)) * .98 - .001);
            #endif
        }
        ENDHLSL

        Pass
        {
            Name "ForwardLit" Tags { "LightMode"="UniversalForward" } Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            half4 Frag(Out i, bool front : SV_IsFrontFace) : SV_Target
            {
                Melt(i.cs); Part(i.cs, i.ws); float k = clamp(floor(i.made.x), 0, 19); float4 kind = _Kinds[(int)k]; half3 n = normalize(i.n) * (front || k == 10 || k == 16 || k == 2 && _Sway > 0 ? 1 : -1), flat = n; half2 q; if (k == 10 && _Sway == 0) n = flat = normalize(n * (front ? 1 : -1) * .6 + half3(0, 1, 0)); float size = kind.x * _Detail;
                #if defined(_ALLSIDES)
                q = AllSides(i.ws / size, n, k, kind.y);
                #else
                float2 uv = i.uv / size; if (k == 5) uv = i.uv * float2(1.1, .8); half4 a = Pattern(uv, k); half2 d = (a.xy * 2 - 1) * kind.y; half3 t = normalize(i.t.xyz - n * dot(n, i.t.xyz) + 1e-5), b = cross(n, t) * i.t.w; n = normalize(n + t * d.x + b * d.y); q = a.zw;
                #endif
                half3 c = i.c.rgb * _Tint.rgb * lerp(1, q.x * 2, k == 13 || k == 12 ? 0 : k == 1 ? .25 : k == 5 ? .5 : .8);
                if (k == 1) c = lerp(c, dot(c, .333) * half3(1.42, 1.0, .74), .34) * 1.1;
                #if defined(_ALLSIDES)
                if (k == 16 || k == 10) c *= lerp(.8, 1.2, Gust(i.ws.xz));
                #endif
                half r = saturate(kind.z + (q.y - .5) * .45 * (k != 13)); half ao = k == 1 || k == 13 ? 1 : saturate(.75 + q.x * .5);
                half3 glow = i.c.rgb * i.made.y * _Glow; half3 o = LightUp(i.ws, i.cs, n, saturate(c) * (1 - .75 * i.made.y), r, kind.w * (1 - i.made.y), ao, glow, k, flat);
                #if !defined(_ALLSIDES)
                if (k != 13) { half away = 1 - saturate(dot(flat, GetWorldSpaceNormalizeViewDir(i.ws))); o += away * away * away * saturate(flat.y * .5 + .65) * SampleSH(half3(0, 1, 0)) * (.1 + c * .8); }   // the sky around the edge of living things
                #endif
                o = lerp(o, _Flash.rgb, _Flash.a * (.45 + .55 * pow(1 - saturate(dot(flat, GetWorldSpaceNormalizeViewDir(i.ws))), 2)));
                return half4(Fogged(o, i.cs, i.ws), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster" Tags { "LightMode"="ShadowCaster" } ColorMask 0 Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex Cast
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection;
            Out Cast(In i) { Out o = Vert(i); o.cs = ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(o.ws, o.n, _LightDirection))); return o; }
            half4 Frag(Out i) : SV_Target { Melt(i.cs); return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ColorMask R Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            half4 Frag(Out i) : SV_Target { Melt(i.cs); Part(i.cs, i.ws); return i.cs.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals" Tags { "LightMode"="DepthNormals" } Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareNormalsTexture.hlsl"
            half4 Frag(Out i, bool front : SV_IsFrontFace) : SV_Target { Melt(i.cs); Part(i.cs, i.ws); return half4(PackNormalWSToTexture(normalize(i.n) * (front ? 1 : -1)), 0); }
            ENDHLSL
        }
    }
}
