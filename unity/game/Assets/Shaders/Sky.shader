Shader "Game/Sky"
{
    Properties { _Top ("Top", Color) = (.13,.34,.72,1) _Mid ("Middle", Color) = (.42,.66,.92,1) _Low ("Horizon", Color) = (.74,.84,.93,1) _Cloud ("Clouds", Range(0,1)) = .5 _Lit ("Clouds in the sun", Color) = (1.034,1.022,1,1) _Shade ("Clouds in the shade", Color) = (.864,.893,.944,1) }
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" } Cull Off ZWrite Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            half4 _Top, _Mid, _Low, _Lit, _Shade; half _Cloud;
            struct O { float4 cs : SV_POSITION; float3 d : TEXCOORD0; };
            O V(float4 p : POSITION) { O o; o.cs = TransformObjectToHClip(p.xyz); o.d = p.xyz; return o; }
            float H(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
            float N(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + 1), f.x), f.y); }
            float B(float2 p) { float s = 0, a = .5; for (int i = 0; i < 6; i++) { s += a * N(p); p = p * 2.03 + 7.1; a *= .5; } return s; }
            half4 F(O i) : SV_Target
            {
                float3 d = normalize(i.d); float y = max(d.y, 0); half3 c = lerp(_Low.rgb, _Mid.rgb, smoothstep(0, .22, y)); c = lerp(c, _Top.rgb, smoothstep(.12, .85, y));
                Light l = GetMainLight(); float s = saturate(dot(d, l.direction)); c += l.color * (pow(s, 1400) * 6 + pow(s, 90) * .22 + pow(s, 12) * .12 + pow(s, 3) * .05 * (1 - y));
                if (d.y > .015) { float2 p = d.xz / (d.y + .16) * 1.5 + _Time.y * .004; float a = B(p), b = B(p + l.direction.xz * .09); float m = smoothstep(1 - _Cloud * .95, 1.25 - _Cloud * .75, a * 1.35) * smoothstep(.015, .16, d.y); half3 w = lerp(_Shade.rgb, _Lit.rgb, saturate(.6 + (a - b) * 5)); w += l.color * pow(s, 10) * .3 * (1 - m); c = lerp(c, w, m * .9); }
                return half4(c, 1);
            }
            ENDHLSL
        }
    }
}
