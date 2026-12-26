// Light without a body. _Shape: 0 as painted, 1 round spark, 2 shield, 3 column, 4 shock wave, 5 circle of signs, 6 swing, 7 fire and smoke, 8 flash, 9 ball of light, 10 trail, 11 blade of light, 12 mark on the ground.
Shader "Game/Glow"
{
    Properties { _Shape ("Shape", Float) = 0 [HDR] _Color ("Colour", Color) = (1,1,1,1) _Age ("Age", Range(0,1)) = 0 _Src ("Src", Float) = 5 _Dst ("Dst", Float) = 1 }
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
            half4 _Color; half _Shape, _Src, _Dst, _Age;
            CBUFFER_END
            TEXTURE2D(_Noise); SAMPLER(sampler_Noise);
            struct I { float4 p : POSITION; half3 n : NORMAL; half4 c : COLOR; float4 uv : TEXCOORD0; };   // particles: uv, a number of their own, age
            struct O { float4 cs : SV_POSITION; half4 c : COLOR; float4 uv : TEXCOORD0; half3 n : TEXCOORD1; float3 ws : TEXCOORD2; float3 os : TEXCOORD3; };
            O V(I i) { O o; o.os = i.p.xyz; o.ws = TransformObjectToWorld(i.p.xyz); o.cs = TransformWorldToHClip(o.ws); o.c = i.c; o.uv = i.uv; o.n = TransformObjectToWorldNormal(i.n); return o; }
            half4 N(float2 p) { return SAMPLE_TEXTURE2D_LOD(_Noise, sampler_Noise, p, 0); }
            half Line(float d, float wide, float soft) { return smoothstep(wide + soft, wide, abs(d)); }
            float Hash(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
            half Signs(float2 uv, float soft)
            {
                float r = uv.y, a = uv.x, t = _Time.y; half s = Line(r - .965, .008, soft) + Line(r - .885, .004, soft) * .8 + Line(r - .6, .006, soft) * .8;
                float k = (a + t * .02) * 72, id = floor(k); s += smoothstep(.36, .3, abs(frac(k) - .5)) * step(.905, r) * step(r, .905 + .035 * (.4 + step(.75, frac(id / 6)))) * .8;   // scale
                float g = frac(a - t * .035) * 22, cell = floor(g); float2 q = float2(frac(g) * 5 - .5, (r - .655) / .19 * 5), dotAt = floor(q); if (q.x > 0 && q.x < 4 && q.y > 0 && q.y < 5) { float on = step(.45, Hash(float2(cell * 7.1 + dotAt.x, dotAt.y + 3 + floor(t * 1.5 + cell * .37)))); float2 e = abs(frac(q) - .5); s += on * smoothstep(.46, .34, max(e.x, e.y)) * .75; }   // numbers that keep changing
                float2 p = float2(sin(a * 6.2832 + t * .5), cos(a * 6.2832 + t * .5)) * r / .6; float2 u = float2(p.x + p.y, p.x - p.y) * .7071; float one = max(abs(p.x), abs(p.y)) - .69, two = max(abs(u.x), abs(u.y)) - .69; s += (Line(one, .012, soft * 1.6) + Line(two, .012, soft * 1.6)) * .75 * step(r, .6);
                return s + pow(saturate(r), 6) * .16 * step(r, .965);
            }
            half4 F(O i) : SV_Target
            {
                half4 c = _Color * i.c; float2 uv = i.uv.xy; float t = _Time.y; half face = abs(dot(normalize(i.n + 1e-5), GetWorldSpaceNormalizeViewDir(i.ws)));
                if (_Shape < .5) return c;
                if (_Shape < 1.5) { float d = length(uv - .5) * 2; half a = saturate(1 - d); c.a *= pow(a, 1.6); c.rgb *= 1 + pow(a, 5) * 1.6; }
                else if (_Shape < 2.5)
                {
                    half e = 1 - face; float3 q = normalize(i.os); float2 h = float2(atan2(q.z, q.x) * 3.82, q.y * 6.2), s = float2(1, 1.732), a = h - s * floor(h / s) - s * .5, b = h + s * .5; b = b - s * floor(b / s) - s * .5; float2 g = abs(dot(a, a) < dot(b, b) ? a : b); half cell = .5 - max(g.x, dot(g, float2(.5, .866)));
                    half n = N(q.xy * .35 + float2(q.z * .3, t * .12)).g, sweep = smoothstep(.12, 0, abs(frac(q.y * .5 - t * .35) - .5)); c.a *= .05 + pow(e, 2.2) * 1.05 + smoothstep(.06, .0, cell) * (.12 + n * n * .7 + sweep * .35) + sweep * .06;
                }
                else if (_Shape < 3.5) { half n = N(float2(uv.x * 2, uv.y * .22 - t * .55)).b, m = N(float2(uv.x + .3, uv.y * .12 - t * .3)).g; c.a *= pow(saturate(1 - uv.y), 1.6) * (.3 + smoothstep(.35, .8, n) * 1.1 + m * .5) * smoothstep(0, .75, face); }
                else if (_Shape < 4.5) { half n = N(float2(uv.x * 3, uv.y * .5 - t * .5)).b, m = N(float2(uv.x * 7, uv.y * .3)).a; half edge = smoothstep(1, .965, uv.y) * smoothstep(.86, .97, uv.y); c.a *= edge + pow(saturate(uv.y), 3.5) * smoothstep(1, .95, uv.y) * smoothstep(.25, .85, n * .7 + m * .4) * .9; c.rgb *= 1 + edge * 1.2; }
                else if (_Shape < 5.5) c.a *= Signs(uv, max(.006, fwidth(uv.y) * 1.2)) * smoothstep(_Age - .02, _Age, 1 - uv.y * .5);
                else if (_Shape < 6.5)
                {
                    half n = N(float2(uv.x * .7 - _Age * .6, uv.y * .55)).b, m = N(float2(uv.x * .35 - _Age * .4, uv.y * 1.4 + .3)).a, tip = smoothstep(1, .93, uv.y), body = pow(saturate(uv.y), 2.4) * tip, ends = smoothstep(0, .3, uv.x) * smoothstep(1, .93, uv.x);
                    half keep = saturate((body * 1.25 + n * .55 + uv.x * .35 - _Age * 1.75) * 3); c.a *= body * ends * keep * (.45 + m * .9); half core = smoothstep(.74, .93, uv.y) * tip * ends; c.rgb = lerp(c.rgb, max(c.rgb, .9) * 2, core * keep * (1 - _Age) * .75);
                }
                else if (_Shape < 7.5)   // alpha says how much of it is smoke
                {
                    half age = i.uv.w, own = i.uv.z; float2 q = uv - .5; half n = N(uv * .33 + own * 7.7 + float2(0, -age * .12)).g, m = N(uv * .6 + own * 3.1 + float2(0, -age * .25)).b; half body = 1 - length(q) * 2; body = saturate(body * 1.5 + (n - .5) * 1.1 + (m - .5) * .7);
                    half a = smoothstep(age * .85, age * .85 + .5, body) * smoothstep(1, .7, length(q) * 2) * smoothstep(1, .75, age), smoke = i.c.a, hot = saturate(body * 1.7 - age * 2.2 + .15) * (1 - smoke); half3 col = lerp(_Color.rgb * i.c.rgb * lerp(1, .55 + body * .5 + q.y * .7, smoke), half3(1.35, 1.3, 1.15) * (.12 + i.c.rgb), hot * .6); a *= lerp(.85, .5, smoke); return half4(col * a, a * lerp(.12, 1, smoke));
                }
                else if (_Shape < 8.5) { float2 q = (uv - .5) * 2; float d = length(q), a = atan2(q.y, q.x) + i.uv.z * 6.28; half ray = pow(abs(cos(a * 2)), 26) + pow(abs(cos(a * 3 + 1)), 40) * .6; half k = saturate(1 - d); c.a *= saturate(pow(k, 3.2) * 1.5 + ray * k * k * .9) * smoothstep(1, .5, i.uv.w); c.rgb = lerp(c.rgb, 2.2, pow(k, 5)); }
                else if (_Shape < 9.5) { half k = pow(face, 1.4); c.a *= k; c.rgb = lerp(c.rgb, max(c.rgb, 1) * 1.7, k * k * k); }
                else if (_Shape < 10.5) { half k = saturate(1 - abs(uv.y - .5) * 2), n = N(float2(uv.x * .8 - t * .9, uv.y * .3)).b; c.a *= pow(k, 1.3) * lerp(1, n * 1.5, uv.x); c.rgb = lerp(c.rgb, max(c.rgb, 1) * 1.6, pow(k, 6) * (1 - uv.x)); }
                else if (_Shape < 11.5) { half n = N(i.os.xy * float2(.3, .12) - float2(0, t * .5)).b; c.a *= .3 + (1 - face) * .6 + smoothstep(.55, .85, n) * .4; c.rgb = lerp(c.rgb, max(c.rgb, 1) * 1.5, pow(1 - face, 2) * .7); }
                else { half n = N(uv * float2(1, .3) + _Age * .05).g, m = N(float2(uv.x * 4, uv.y * .5)).b; c.a *= smoothstep(1, .35, uv.y + (n - .5) * .7) * (.55 + m * .7) * (1 - _Age * _Age); }
                return half4(c.rgb, saturate(c.a));
            }
            ENDHLSL
        }
    }
}
