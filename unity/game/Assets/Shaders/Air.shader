// Petals, dust, embers, fireflies or snow that keep drifting in a box around the eye. The mesh holds places from 0 to 1.
Shader "Game/Air"
{
    Properties { _One ("One", Color) = (1,1,1,1) _Two ("Other", Color) = (1,1,1,1) _Move ("Fall, drift, size, glow", Vector) = (.5,.5,.1,0) _Dst ("Dst", Float) = 10 }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+10" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" } Blend SrcAlpha [_Dst] ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            half4 _One, _Two; float4 _Move;
            struct O { float4 cs : SV_POSITION; half4 c : COLOR; float2 uv : TEXCOORD0; };
            O V(float4 v : POSITION, float2 uv : TEXCOORD0)
            {
                O o; float3 box = float3(44, 22, 44), p = v.xyz * box, eye = _WorldSpaceCameraPos; float r = frac(v.x * 91.7 + v.y * 37.3), t = _Time.y;
                p.y -= t * _Move.x * (.7 + r * .6); p.x += t * _Move.y * .8 + sin(t * (.6 + r) + r * 40) * .9; p.z += cos(t * (.5 + r * .7) + r * 90) * .9;
                p = p - eye + box * .5; p = p - box * floor(p / box) - box * .5; float3 w = p + eye, right = UNITY_MATRIX_V[0].xyz, up = UNITY_MATRIX_V[1].xyz; float a = t * (r - .5) * 3 + r * 6.3; float2 q = (uv - .5) * _Move.z * (.6 + r * .8) * 1.3; q = float2(q.x * cos(a) - q.y * sin(a), (q.x * sin(a) + q.y * cos(a)) * (_Move.w > .5 ? 1 : .55 + .45 * sin(t * 2 + r * 50)));
                o.cs = TransformWorldToHClip(w + right * q.x + up * q.y); o.uv = uv; float d = length(p); o.c = lerp(_One, _Two, r); o.c.a = smoothstep(22, 14, length(p.xz)) * smoothstep(1.2, 3.5, d) * (_Move.w > .5 ? .55 + .45 * sin(t * (1 + r * 2) + r * 60) : .8); return o;
            }
            half4 F(O i) : SV_Target { float d = length(i.uv - .5) * 2; return half4(i.c.rgb * (_Move.w > .5 ? 1.5 : .85), i.c.a * (_Move.w > .5 ? pow(saturate(1 - d), 1.5) : smoothstep(1, .7, d))); }
            ENDHLSL
        }
    }
}
