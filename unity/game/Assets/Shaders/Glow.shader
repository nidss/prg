// Light without a body: sparks, rings, trails, columns, shields. _Shape: 0 as painted, 1 round spark, 2 shield, 3 column.
Shader "Game/Glow"
{
    Properties { _Shape ("Shape", Float) = 0 [HDR] _Color ("Colour", Color) = (1,1,1,1) _Src ("Src", Float) = 5 _Dst ("Dst", Float) = 1 }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+20" "IgnoreProjector"="True" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" } Blend [_Src] [_Dst] ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            half4 _Color; half _Shape, _Src, _Dst;
            CBUFFER_END
            struct I { float4 p : POSITION; half3 n : NORMAL; half4 c : COLOR; float2 uv : TEXCOORD0; };
            struct O { float4 cs : SV_POSITION; half4 c : COLOR; float2 uv : TEXCOORD0; half3 n : TEXCOORD1; float3 ws : TEXCOORD2; float3 os : TEXCOORD3; };
            O V(I i) { O o; o.os = i.p.xyz; o.ws = TransformObjectToWorld(i.p.xyz); o.cs = TransformWorldToHClip(o.ws); o.c = i.c; o.uv = i.uv; o.n = TransformObjectToWorldNormal(i.n); return o; }
            half4 F(O i) : SV_Target
            {
                half4 c = _Color * i.c;
                if (_Shape > 2.5) c.a *= pow(saturate(1 - i.uv.y), 1.7);
                else if (_Shape > 1.5) { half e = 1 - abs(dot(normalize(i.n), GetWorldSpaceNormalizeViewDir(i.ws))); float3 q = normalize(i.os); float2 g = abs(frac(float2(atan2(q.z, q.x) * 2.864, q.y * 4)) - .5); c.a *= .05 + pow(e, 2.5) * .8 + smoothstep(.43, .5, max(g.x, g.y)) * .14; }
                else if (_Shape > .5) { float d = length(i.uv - .5) * 2; c.a *= pow(saturate(1 - d), 1.6); }
                return c;
            }
            ENDHLSL
        }
    }
}
