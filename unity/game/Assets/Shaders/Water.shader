Shader "Game/Water"
{
    Properties { _Mask ("Shore", 2D) = "black" {} _Deep ("Deep", Color) = (.07,.3,.42,1) _Shallow ("Shallow", Color) = (.3,.62,.64,1) _Foam ("Foam", Color) = (.934,.963,.972,1) _Kind ("Water, lava or ice", Float) = 0 }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-10" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" } Blend SrcAlpha OneMinusSrcAlpha ZWrite Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Surface.hlsl"
            TEXTURE2D(_Mask); SAMPLER(sampler_Mask); half4 _Deep, _Shallow, _Foam; float _Kind;
            struct O { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; };
            O V(float4 p : POSITION) { O o; o.ws = TransformObjectToWorld(p.xyz); o.cs = TransformWorldToHClip(o.ws); return o; }
            float N(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(Hash(i), Hash(i + float2(1, 0)), f.x), lerp(Hash(i + float2(0, 1)), Hash(i + 1), f.x), f.y); }
            float H(float2 p) { if (_Kind > 1.5) return N(p * 2.3) * .05 + N(p * .5) * .12; float t = _Time.y; return N(p * .8 + float2(t * .45, t * .1)) * .6 + N(p * 1.9 + float2(t * .7, -t * .2)) * .28 + N(p * 4.3 + float2(t * .6, t * .5)) * .07; }
            half4 F(O i) : SV_Target
            {
                float2 p = i.ws.xz; float s = (SAMPLE_TEXTURE2D(_Mask, sampler_Mask, float2((p.x + 115) / 230, (p.y + 122) / 282)).g - .5) * 8; clip(2.4 - s);
                if (_Kind > .5 && _Kind < 1.5)   // a dark crust that cracks open
                {
                    float2 l = p * float2(.62, 1.15) - float2(_Time.y * .16, 0); float d = N(p * 5) * .12, k = abs(N(l + _Time.y * .03) + N(l * 2.3 - _Time.y * .03) * .5 - .75 + d - .06), hot = smoothstep(.2, .0, k), rim = smoothstep(-.9, .5, s + d * 4);
                    half3 crust = _Shallow.rgb * .05 * (.5 + N(p * 7) * .9), c0 = lerp(crust, _Shallow.rgb * .9, smoothstep(.32, .12, k)); c0 = lerp(c0, _Deep.rgb * 1.3, hot); c0 = lerp(c0, _Foam.rgb * 1.5, smoothstep(.05, .0, k)); c0 = lerp(c0, _Deep.rgb * 1.5, rim * .7); return half4(Fogged(c0, i.cs, i.ws), smoothstep(1.7, 1.1, s));
                }
                float e = .1, h = H(p); float3 n = normalize(float3(h - H(p + float2(e, 0)), e * 7, h - H(p + float2(0, e)))), v = GetWorldSpaceNormalizeViewDir(i.ws); Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws)); half shade = .35 + .65 * sun.shadowAttenuation;
                half deep = smoothstep(.4, -3.4, s); half3 c = lerp(_Shallow.rgb, _Deep.rgb, deep); c = c * (sun.color * .3 * shade + SampleSH(half3(0, 1, 0)) * .55);
                float crack = 0; if (_Kind > 1.5) { crack = max(smoothstep(.03, .0, min(abs(N(p * .55) - .5), abs(N(p * .8 + 9) - .5))) * .7, smoothstep(.5, .85, N(p * .3 + 4) * .7 + N(p * 2.1) * .3) * .6); c = lerp(c, _Foam.rgb * (sun.color * .3 * shade + .3), crack); } half f = .03 + (_Kind > 1.5 ? .45 : .9) * pow(1 - saturate(dot(n, v)), 5); half3 r = GlossyEnvironmentReflection(reflect(-v, n), .08, 1); c = lerp(c, r, saturate(f)); c += sun.color * sun.shadowAttenuation * pow(saturate(dot(n, normalize(v + sun.direction))), 380) * 2.4;
                if (_Kind < .5)   // light that dances on the bottom, and glints on the waves
                {
                    half2 q = SAMPLE_TEXTURE2D(_Noise, sampler_Noise, p * .11 + _Time.y * float2(.012, .02)).gb, u = SAMPLE_TEXTURE2D(_Noise, sampler_Noise, p * .083 + .4 - _Time.y * float2(.017, .009)).gb; half web = 1 - abs(q.x - u.x) * 5; c += _Shallow.rgb * sun.color * sun.shadowAttenuation * pow(saturate(web), 5) * (1 - deep) * .32;
                    float3 n2 = normalize(n + float3(q.y - .5, 0, u.y - .5) * .9); c += sun.color * sun.shadowAttenuation * pow(saturate(dot(n2, normalize(v + sun.direction))), 260) * 1.6;
                }
                float foam = smoothstep(.0, .55, s + h * 1.2 - .25 + .18 * sin(s * 7 - _Time.y * 1.7) * (_Kind < .5)); foam *= smoothstep(1.3, .4, s) ; half a = lerp(.62, .94, deep); c = lerp(c, _Foam.rgb * (sun.color * .4 * shade + .35), foam * .62); a = max(a, foam * .7); if (_Kind > 1.5) a = .97; a *= smoothstep(1.6, .7, s);
                return half4(Fogged(c, i.cs, i.ws), a);
            }
            ENDHLSL
        }
    }
}
