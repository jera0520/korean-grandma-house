"""mod_table.py — 양은상과 그 위(믹스커피·귤·돋보기·약봉지·사탕·신문), 상 옆 바닥(방석·휴지·귤 상자)."""
import bpy, math, numpy as np
from mathutils import Vector
from lib import core as C, mats as M
from plan import *
TX, TY, TR = TABLE[0] - .055, TABLE[1] - .070, TABLE[2]; ZT = 1.075; pi = math.pi  # 도면 자리에서 문 쪽으로 9cm: 첫 장에서 찻잔·안경·신문에 해가 걸친다                     # ZT 상 바닥(그릇 놓이는 면)
W3 = lambda x, y, z=0.: (TX + x, TY + y, ZT + z)
def spl(P, n=8):
    """점들을 지나는 매끈한 줄"""
    P = np.asarray(P, float); Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); t = np.linspace(0, 1, n, endpoint=False)[:, None]; o = []
    for i in range(1, len(Q) - 2): a, b, c, d = Q[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(o + [P[-1:]])
def rings(R, H): return [(r, z) for r, z in zip(R, H)]
def smoothprof(P, n=5): return spl(P, n)
def disk(b, prof, k=96, mat=0, off=(0, 0), fn=None):
    """돌림 모양인데 UV는 위에서 내려다본 평면(미터)"""
    p = np.asarray(prof, float); a = np.linspace(0, 2 * pi, k + 1); X, Y = p[:, :1] * np.cos(a), p[:, :1] * np.sin(a); Z = np.repeat(p[:, 1:], k + 1, 1); Z = Z + fn(X, Y) if fn else Z; b.grid(np.stack([X, Y, Z], 2), np.stack([X + off[0], Y + off[1]], 2), mat, rnd=0.)
# ------------------------------------------------------------------ 재질
def tex(n): return f'{C.OWN}/table/{n}.png'
def m_tray():
    t = M.T('table_tray'); v = t.map(t.uv(), 1 / .56); c = t.tex(tex('tray_c'), v, ext='EXTEND'); a = M.K(t, c.s.node.outputs[1]); m = t.tex(tex('tray_m'), v, True, ext='EXTEND'); r, nm, h = t.xyz(m); p = t.objco(); n = t.noise(p, 6., 5, .6); al = t.mix(n.step(.35, .75), (.66, .66, .65), (.52, .52, .515)); s = t.noise(p, 34., 3, .6)
    return t.done(color=t.mix(a, al, t.hsv(c, .5, 1.12, 1.0)), metal=t.math('SUBTRACT', 1., nm * .86, clamp=True), rough=(r + (n - .5) * .20 + (s - .5) * .07).clamp(), bump=[(t.noise(p, 11., 2, .4), .0007), (h, .00022)], spec=.45)
def m_alu(name='table_alu', rough=.27, tint=(.68, .68, .67)):
    t = M.T(name); p = t.objco(); x, y, z = t.xyz(p); n = t.noise(p, 7., 6, .65); s = t.noise(p, 90., 3, .6); g = t.noise(t.uv(), 1., 2) ; u, v, _ = t.xyz(t.uv()); ln = t.noise(t.vec(u * 3., v * 1500., 0.), 1., 2); k = t.mix(n.step(.42, .8) * .5, tint, tuple(q * .62 for q in tint)); d = t.noise(p, 38., 5, .7).step(.58, .74); k = t.mix(d * .35, k, (.20, .17, .13)); return t.done(color=k, metal=1., rough=(n * .22 + (s - .5) * .10 + d * .2 + rough - .10).clamp(), bump=[(t.noise(p, 13., 2, .4), .0010), (ln, .00005)])
def m_china(name, pic=None, wh=(1., 1.), tint=(.74, .72, .67), dim=1., soft=0.):
    t = M.T(name); p = t.objco(); n = t.noise(p, 30., 5, .6); c = t.tex(tex(pic), t.map(t.uv(), (1 / wh[0], 1 / wh[1], 1.)), ext='EXTEND') if pic else t.mix(n.step(.3, .8), tint, tuple(q * .93 for q in tint)); c = t.mul(c, tuple(q * dim for q in (.90, .89, .87))) if pic else c; c = t.mix(t.noise(p, 55., 6, .7).step(.62, .8) * .20, c, (.42, .33, .22)); return t.done(color=c, rough=(.09 + soft * .10 + (n - .5) * .10).clamp(), spec=.55 - soft * .15, coat=.4 - soft * .22, crough=.05 + soft * .20, bump=(t.noise(p, 45., 2), .0002), sss=.05, sscale=.003)
GLOW = .0034          # 그늘진 귤 앞면을 휴대폰 HDR이 끌어올리는 만큼(그늘 앞면이 받는 빛의 절반쯤)
def m_orange(name='table_gyul', aged=0.):
    t = M.T(name); p = t.objco(); r = t.orand(); q = t.n('ShaderNodeVectorMath', {0: p, 1: t.vec(r * 7., r * 13., r * 3.)}, operation='ADD'); n = t.noise(q, 38., 5, .6); g = t.noise(q, 19., 4, .6); x, y, z = t.xyz(p); k = t.mix(n.step(.3, .75), (.90, .285, .0070), (.86, .225, .0050)); k = t.mix(g.step(.46, .72) * .60, k, (.92, .360, .014)); k = t.mix(t.noise(q, 27., 3, .6, .5).step(.56, .74) * .40, k, (.78, .175, .0045));          # 12-26 13:15 귤빛으로: 붉은 주황은 그늘에서 갈색이 되어 처음 보는 눈이 「단감, 밀랍 모형」이라 했다
    k = t.mix(z.step(.012, .027) * g.step(.42, .62) * .45, k, (.50, .33, .04)); k = t.mix(t.noise(q, 95., 4, .7).step(.68, .75) * .5, k, (.34, .17, .06))
    m_ = t.noise(q, 60., 3, .6).step(.38, .62); d1 = t.voro(q, 430.).step(.04, .34); d2 = t.voro(q, 215.).step(.02, .20); d = d1 * (m_ * .7 + .3) + d2 * (1. - m_ * .6); k = t.mix((1. - d2) * .35, k, (.60, .165, .008)); return t.done(color=k, rough=((.62 if aged else .40) + (n - .5) * .16).clamp(), spec=.15 if aged else .32, coat=0. if aged else .13, crough=.26, bump=[(d, .00020 if aged else .00052), (n, .0004 if aged else .00028)], sss=.10 if aged else .28, sscale=.006 if aged else .011, srad=(1., .42, .08), **({} if aged else dict(emit=k, estr=GLOW)))
def m_simple(name, c, c2, sc=60., rough=.6, bump=.0003, **k):
    t = M.T(name); p = t.objco(); n = t.noise(p, sc, 5, .65); return t.done(color=t.mix(n.step(.3, .72), c, c2), rough=(rough + (n - .5) * .25).clamp(), bump=(t.noise(p, sc * 3.1, 3), bump), **k)
def m_paper(name, pic=None, wh=(1., 1.), c=(.72, .70, .64), trans=.18, rough=.8, val=.86, crease=.0006):
    t = M.T(name); u = t.uv(); k = t.mul(t.tex(tex(pic), t.map(u, (1 / wh[0], 1 / wh[1], 1.)), ext='EXTEND'), (val, val * .985, val * .95)) if pic else c; n = t.noise(t.pos(), 25., 6, .65); f = t.noise(u, 900., 2); k = t.mul(k, t.gray(n * .22 + .87)); b = t.bump(n, crease); b = t.bump(f, .00006, 1., b); return t.end(t.lucent(t.bsdf(color=k, rough=rough, nrm=b, spec=.25), k, trans, b))
def m_film(name, haze=.22, tint=(.95, .96, .96), hc=(.72, .73, .72), rough=.12, pic=None):
    """얇은 비닐: 비침 + 번들거림 + 뿌연 빛"""
    t = M.T(name); p = t.objco(); w = t.bump(t.noise(p, 70., 4, .6, .6), .0009); g = t.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': rough, 'Normal': w}); a = t.n('ShaderNodeBsdfTransparent', {0: tint}); fr = t.n('ShaderNodeFresnel', {'IOR': 1.5, 'Normal': w}); s = t.n('ShaderNodeMixShader', {0: (fr * 1.5).clamp(), 1: a, 2: g}); d = t.lucent(t.n('ShaderNodeBsdfDiffuse', {0: hc, 'Normal': w}), hc, .5, w); return t.end(t.n('ShaderNodeMixShader', {0: (t.noise(p, 40., 4) * .5 + .75) * haze, 1: s, 2: d}))
def m_lens():
    t = M.T('table_lens'); g = t.n('ShaderNodeBsdfGlass', {'Color': (.97, .98, .97), 'Roughness': 0., 'IOR': 1.5}); a = t.n('ShaderNodeBsdfTransparent', {0: (.88, .89, .87)}); lp = t.n('ShaderNodeLightPath', out='Is Shadow Ray'); return t.end(t.n('ShaderNodeMixShader', {0: lp, 1: g, 2: a}))
def m_coffee():
    t = M.T('table_coffee'); p = t.objco(); x, y, _ = t.xyz(p); r = t.math('SQRT', x * x + y * y); a = t.math('ARCTAN2', y, x); w = t.noise(t.vec(x * 40., y * 40., 0.), 1., 3); s = t.noise(t.vec((r * 210. + a * .9 + w * 2.6), a * .55 + w * .8, 0.), 1., 4, .6); k = t.mix(s.step(.42, .66), (.235, .108, .042), (.42, .235, .115)); k = t.mix(r.step(.0325, .0372) * (w * .8 + .4), k, (.52, .33, .18)); return t.done(color=k, rough=.045, spec=.5, sss=.25, sscale=.004, srad=(1., .5, .25), bump=(t.noise(p, 60., 2), .00006))
def m_tort():
    t = M.T('table_tort'); p = t.objco(); n = t.noise(p, 75., 4, .6, 1.2); k = t.mix(n.step(.40, .60), (.055, .018, .008), (.30, .115, .030)); return t.done(color=k, rough=.16, coat=.6, spec=.5, bump=(t.noise(p, 300., 2), .00005))
STEAM = .062                                                      # 김 진하기
PH = ((1.6, 1., 26., .0036), (2.1, .35, 21., .0060), (1.1, .25, 30., .0030)); PR = .8; AM = 1.1; NN = 1.1        # 가닥 셋의 박자를 가깝게 둔다: 반대로 엇갈리면 동그란 고리로 보인다
B0 = (.0, .012, .92); B1 = 2.1                                     # 밑동: 커피 낯에서의 진하기와 다 진해지는 높이, 낯 전체에 깔리는 몫
def m_steam():
    """김: 카메라를 보는 얇은 판. 시간은 값 하나에 못 박는다"""
    t = M.T('table_steam'); g = t.g; v = g.nodes.new('ShaderNodeValue'); v.name = 'TIME'; T = M.K(t, v.outputs[0])
    for f in range(-60, 331, 15): v.outputs[0].default_value = f / 30.; v.outputs[0].keyframe_insert('default_value', frame=f)
    r = t.attr('rnd'); u, z, _ = t.xyz(t.uv()); al = None            # 세 가닥이 서로 꼬이며 오르고, 위로 갈수록 넓게 풀려 옅어진다. 커피 낯에서는 거의 안 보이게 시작한다
    dr = (t.noise(t.vec(r * 9. + 2., z * 6. - T * .30, T * .07), 1., 1, .4) - .5) * z * 1.5
    for i, (ph, a, k_, wd) in enumerate(PH):
        n = t.noise(t.vec(r * 17. + i * 3.1, z * 16. - T * .62, T * .12), 1., 2, .5) - .5; c = dr + t.math('SINE', z * k_ - T * (1.15 + .2 * i) + r * PR + ph) * ((z * .120 + .0070) * AM) * t.rng(z, .0, .16, 1.3, .8) + n * ((z * .95 + .008) * NN); w = z * (.090 + .024 * i) + wd * .80; q = (u - c) / w
        sh = t.noise(t.vec(u * 26. + i * 5., z * 21. - T * .85, r * 20. + T * .2), 1., 2, .5).step(.25, .75); lf = t.noise(t.vec(r * 5. + i * 2.7, z * 13. - T * .52, 3. + i), 1., 1).step(.30, .66); al_ = t.math('EXPONENT', q * q * -1.) * (sh * .6 + .4) * (lf * .8 + .2) * t.math('DIVIDE', .0050, w + .0036) * a; al = al_ if al is None else al + al_
    v0 = u / .030; al = al + t.math('EXPONENT', v0 * v0 * -1.) * t.rng(z, .002, .035, B1, 0.); al = al * t.rng(z, B0[0], B0[1], B0[2], 1.) * t.rng(z, .050, .150, 1., 0.) * (1. - r * .55) * STEAM
    wh = (.93, .95, .97); d = t.n('ShaderNodeMixShader', {0: .5, 1: t.n('ShaderNodeBsdfDiffuse', {0: wh}), 2: t.n('ShaderNodeBsdfTranslucent', {0: wh})}); lp = t.n('ShaderNodeLightPath', out='Is Camera Ray'); t.m.cycles.emission_sampling = 'NONE'; return t.end(t.n('ShaderNodeMixShader', {0: al.clamp() * lp, 1: t.n('ShaderNodeBsdfTransparent', {0: (1, 1, 1)}), 2: d}))
# ------------------------------------------------------------------ 상
DENT = ((.27, .4, .030, -.0022), (.285, 2.6, .022, -.0030), (.24, 4.0, .035, .0016), (.13, 1.2, .05, -.0012), (.24, 5.3, .055, -.0010), (.17, 3.1, .045, .0011))
def dent(x, y):
    z = .0026 * C.fbm(np.stack([x * 6, y * 6, x * 0 + 3.], -1), 3, 5) * 2
    for r, a, s, d in DENT: z = z + d * np.exp(-((x - r * math.cos(a)) ** 2 + (y - r * math.sin(a)) ** 2) / (2 * s * s))
    return z - .0012 * np.exp(-(x * x + y * y) / .02)
def tray():
    b = C.B(1); r = np.concatenate([[.0001], np.linspace(.012, .258, 30)]); al = m_alu()
    disk(b, [(q, 0.) for q in r] + [(.2615, .0002)], 128, 0, (.28, .28), dent)
    P = smoothprof([(.2615, .0002), (.2655, .0010), (.2700, .0052), (.2735, .0125), (.2775, .0168), (.2830, .0180), (.2890, .0184), (.2945, .0200), (.2985, .0196), (.3008, .0168), (.2998, .0132), (.2965, .0122), (.2945, .0140)], 4); n = len(P); a = np.linspace(0, 2 * pi, 289); X, Y = P[:, :1] * np.cos(a), P[:, :1] * np.sin(a); s = C.smooth(P[:, 0], .262, .30)[:, None]; Z = P[:, 1:] + dent(X, Y) + .0012 * np.sin(a * 2 + .7) * s + .0004 * np.sin(a * 5 + 2.) * s; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); b.grid(np.stack([X, Y, Z], 2), np.stack(np.broadcast_arrays(a * .29, L[:, None]), 2), 1, rnd=.4)
    U = [(.2965, .0118), (.281, .0168), (.2725, .0100), (.2655, -.0004), (.2600, -.0012), (.15, -.0013), (.0001, -.0013)]; p = np.array(U); X, Y = p[:, :1] * np.cos(a), p[:, :1] * np.sin(a); b.grid(np.stack([X, Y, p[:, 1:] + dent(X, Y)], 2), None, 1, rnd=.5)
    b.obj('table_sang', [m_tray(), al], W3(0, 0), angle=50)
    wire = m_alu('table_wire', .30, (.52, .52, .52))          # 접는 다리: 철사 한 가닥이 못에서 내려와 발에서 고리를 짓고 다시 올라간다
    for nm, who in (('table_dari', (0, 1)), ('table_dari2', (2, 3))):          # 뒤쪽 두 다리는 상에 가려 그림자만 보인다. 처음 보는 눈 넷이 잇달아 「다리인지 그림자인지 모를 검은 두 줄」을 가장 먼저 짚어 그림자를 끈다(12-26 13:45)
        b = C.B(2)
        for i in who:
            q = pi / 4 + i * pi / 2 + .12; e = np.array([math.cos(q), math.sin(q), 0]); s = np.array([-e[1], e[0], 0]); u = np.array([0, 0, 1.]); f = lambda r, t, z: e * r + s * t + u * z; lean = (.012, -.008, .004, .015)[i]; h = -(ZT - Z_ROOM) + .0035
            P = [f(.150, .062, -.007), f(.172, .060, -.008), f(.186, .055, -.020), f(.214 + lean, .031, h * .52), f(.236 + lean, .010, h + .024), f(.243 + lean, .007, h + .004), f(.256 + lean, .003, h), f(.262 + lean, -.001, h + .007), f(.254 + lean, -.005, h + .013), f(.243 + lean, -.009, h + .010), f(.235 + lean, -.012, h + .026), f(.213 + lean, -.033, h * .52), f(.186, -.055, -.020), f(.172, -.060, -.008), f(.150, -.062, -.007)]; b.tube(spl(P, 6), .0023, 10, 0, rnd=i / 4)
            for t in (.058, -.058):
                with b.at(tuple(f(.176, t, -.0055)), rz=math.degrees(q)): b.box((0, 0, 0), (.045, .020, .0016), bev=.0006); b.cyl((-.02, 0, -.003), (.02, 0, -.003), .0048, k=10)
            b.tube(spl([f(.203 + lean * .4, .041, h * .30), f(.200, 0, h * .30 - .004), f(.203 + lean * .4, -.041, h * .30)], 6), .0017, 8, 0)
        b.obj(nm, [wire], W3(0, 0)).visible_shadow = who[0] == 0
# ------------------------------------------------------------------ 커피
def cup():
    cx, cy = -.105, -.085; g = m_china('table_white'); gd = M.metal('table_gold', (.62, .42, .16), .24, .0002, .5)
    b = C.B(3); S = smoothprof([(.0001, .0062), (.024, .0062), (.0262, .0050), (.034, .0056), (.050, .0092), (.0640, .0150), (.0715, .0190)], 5); wv = lambda X, Y: .0009 * np.cos(np.arctan2(Y, X) * 10) * C.smooth(np.hypot(X, Y), .055, .073)
    disk(b, S, 100, 0, (.075, .075), wv); disk(b, smoothprof([(.0715, .0190), (.0727, .0196), (.0731, .0192)], 3), 100, 1, (0, 0), wv); disk(b, smoothprof([(.0731, .0192), (.0700, .0166), (.055, .0085), (.040, .0028), (.0382, .0), (.0350, .0), (.0342, .0022), (.0001, .0030)], 3), 80, 2, (0, 0)); b.obj('table_batchim', [m_china('table_saucer', 'saucer_c', (.15, .15)), gd, g], W3(cx, cy, .0004), (0, 0, 25), angle=60)
    b = C.B(4); O = smoothprof([(.0238, .0046), (.0262, .0072), (.0305, .0135), (.0352, .0245), (.0384, .0390), (.0403, .0540), (.0412, .0615)], 5); b.lathe(O, k=96, mat=0, rnd=0.); b.lathe(smoothprof([(.0412, .0615), (.0416, .0632), (.0411, .0643), (.0402, .0641), (.0398, .0630)], 3), k=96, mat=1); I = smoothprof([(.0398, .0630), (.0388, .0540), (.0368, .0390), (.0334, .0250), (.0280, .0140), (.018, .0092), (.0001, .0085)], 4); b.lathe(I, k=72, mat=2); b.lathe([(.0001, .0030), (.0195, .0030), (.0202, .0), (.0226, .0), (.0236, .0012), (.0238, .0046)], k=64, mat=2); b.lathe([(.02400, .0049), (.02425, .0052), (.0246, .0056)], k=64, mat=1)
    H = spl([(.0392, 0, .0500), (.0455, 0, .0545), (.0560, 0, .0535), (.0625, 0, .0440), (.0600, 0, .0320), (.0500, 0, .0225), (.0372, 0, .0190), (.0335, 0, .0200)], 6); n = len(H); b.tube(H, .0033 + .0012 * np.abs(np.linspace(-1, 1, n)) ** 3, 14, 2, squash=1.5); b.tube(spl([(.0590, 0, .0560), (.0610, 0, .0545), (.0640, 0, .0510)], 4), [.0012, .0021, .0022, .0022, .0022, .0021, .0020, .0016, .0010], 8, 1)
    o = b.obj('table_jan', [m_china('table_cup', 'cup_c', (.264, .080), dim=.74, soft=1.), gd, g], W3(cx, cy, .0066), (0, 0, 196), angle=60)
    b = C.B(5); r = np.concatenate([[.0001], np.linspace(.004, .0372, 18), [.0382, .0388]]); disk(b, np.stack([r, np.where(r > .0362, np.maximum(r - .0362, 0) ** 1.6 * 6.5, 0)], 1), 72); o = b.obj('table_keopi', [m_coffee()], W3(cx, cy, .0066 + .0545))
    b = C.B(6); q = b.r                                          # 가장자리 거품
    V, F = C.ico(2)
    for i in range(95):
        a = q.normal() * .9 + (2.2 if i % 3 else 5.0); R = .0004 + .0011 * q.random() ** 2.5; d = .0372 - R * .8 - .0045 * q.random() ** 3; b.add(np.stack([V[:, 0], V[:, 1], V[:, 2] * .8], 1) * R + (d * math.cos(a), d * math.sin(a), .0002), F)
    for i in range(16): a, d = q.random() * 6.28, .028 * q.random() ** .5; R = .0004 + .0006 * q.random(); b.add(V * R + (d * math.cos(a), d * math.sin(a), -.0001), F)
    t = M.T('table_foam'); lay = t.n('ShaderNodeLayerWeight', {'Blend': .35}, 1); b.obj('table_geopum', [t.done(color=t.mix(lay, (.40, .24, .12), (.66, .50, .34)), rough=.05, coat=.8, sss=.2, sscale=.001)], W3(cx, cy, .0066 + .0545))
    # 찻숟가락: 받침 앞쪽에 걸쳐 둠
    b = C.B(7); L = np.linspace(0, 1, 40); wd = np.interp(L, [0, .03, .09, .16, .23, .27, .32, .6, .9, .97, 1], [.0002, .0068, .0112, .0118, .0082, .0042, .0026, .0030, .0056, .0050, .0006]); dp = np.interp(L, [0, .04, .14, .24, .30, 1], [0, .0032, .0052, .0022, 0, 0]); z = np.interp(L, [0, .14, .30, .42, .7, 1], [.003, -.0005, .0040, .0100, .0120, .0085]); z = np.convolve(np.pad(z, 3, 'edge'), np.ones(7) / 7, 'valid'); v = np.linspace(-1, 1, 13); X = np.repeat(L[:, None] * .128, 13, 1); Y = wd[:, None] * v; Zt = z[:, None] - dp[:, None] * (1 - v ** 2) - .0004 * v ** 2
    b.grid(np.stack([X, Y, Zt], 2)); b.grid(np.stack([X, Y, Zt - .0011 * (1 - v ** 6)], 2), flip=True); b.obj('table_sutgarak', [m_alu('table_steel', .27, (.62, .61, .59))], W3(cx + .056, cy + .042, .0219), (0, 6.2, 176), angle=70)
    b = C.B(8); k = np.linspace(-.14, .14, 40); z = np.linspace(0, .235, 36)          # 김
    for i, (rz, dy) in enumerate(((0, 0), (15, .007), (-17, -.007))):
        b = C.B(8 + i); X, Z = np.meshgrid(k, z); b.grid(np.stack([X, .010 * np.sin(Z * 21 + i) * (Z / .1), Z], 2), np.stack([X, Z], 2), rnd=(0., .55, 1.)[i]); o = b.obj(f'table_gim{i}', [bpy.data.materials.get('table_steam') or m_steam()], W3(cx, cy + dy, .0612), (0, 0, rz + 8)); o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
        for f, h in ((0, False), (258, False), (259, True)): o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
# ------------------------------------------------------------------ 귤
def gyul_mesh(b, R, seed, flat=1.):
    """꼭지가 겉과 같은 높이로 붙은 귤. flat 납작한 정도(1이 보통)"""
    r = np.random.default_rng(seed); th = np.linspace(0, pi, 72); ph = np.linspace(0, 2 * pi, 97); T, P = np.meshgrid(th, ph, indexing='ij'); s = np.sin(T); c = np.cos(T); q = r.random() * 6
    rr = 1 + .012 * np.cos(10 * P + q) * s ** 3 + .020 * np.cos(2 * P + q) * s ** 2 + .034 * C.fbm(np.stack([s * np.cos(P) * 1.6 + seed, s * np.sin(P) * 1.6, c * 1.6], -1), 3, seed); X, Y = R * rr * s * np.cos(P), R * rr * s * np.sin(P); hz = R * (.690 + .040 * r.random()) * flat; Z = hz * rr * np.tanh(1.15 * c) / math.tanh(1.15); d = np.hypot(X, Y) / R; up_ = c > 0
    Z = Z - hz * .050 * np.exp(-(d / .20) ** 2) * (~up_) * -1 + up_ * hz * (.085 * np.exp(-((d - .10) / .19) ** 2) - .060 * np.exp(-(d / .085) ** 2) + .017 * np.cos(8 * P + 1.7 * np.sin(P * 2 + q)) * np.exp(-((d - .25) / .12) ** 2))           # 꼭지 둘레는 솟고 주름지며 한가운데와 배꼽은 옴폭
    Z = Z - R * .05 * np.exp(-(((X - R * .6) ** 2 + (Y - R * .3) ** 2) / (R * .4) ** 2)) * up_ * (seed % 2); b.grid(np.stack([X, Y, Z], 2), np.stack([P * R, T * R], 2), 0, flip=True); a = np.linspace(0, 2 * pi, 41); e = 1 + .50 * np.abs(np.cos(2.5 * a + .3)) ** 1.8 * (1 + .25 * np.sin(a * 2 + q)); z0 = float(Z[1:5].mean())
    b.grid(np.stack([np.stack([k * e * np.cos(a), k * e * np.sin(a), z0 + 0 * a + dz + .00025 * np.sin(a * 3 + q) * (k > .002)], 1) for k, dz in ((.0001, .0016), (.0009, .0017), (.0013, .0010), (.0022, .0009), (.0031, .0007), (.0035, .0003), (.0036, -.0006))]), None, 1, flip=False); b.blob((0, 0, float(Z[-4:].mean())), (.0012, .0012, .0005), 1, .2, mat=1); return hz
def gyul(name, x, y, z, R, seed, rot, m, flat=1.):
    """어느 쪽으로 굴려 놓아도 상에 닿게 앉힌다"""
    b = C.B(seed); gyul_mesh(b, R, seed, flat); V = np.concatenate(b.V) @ C.rot(*rot).T; return b.obj(name, m, (x, y, z - V[:, 2].min() - .0004), rot, angle=60)
def wedge(b, R=.0275, H=.0225, h=.285, seed=0, mat=0, az=0., n=(30, 34), cres=0.):
    """귤 알맹이 한 쪽(쐐기꼴). 축이 z, 등이 az(라디안) 쪽. edge에 흰 속껍질이 많은 자리(꼭지 둘레·골)를 적는다"""
    r = np.random.default_rng(seed); t = np.linspace(.02, pi - .02, n[0])[:, None]; a = np.linspace(0, 2 * pi, n[1])[None]; c, s_ = np.cos(a), np.sin(a); q = .5 + .5 * np.sign(c) * np.abs(c) ** .42; f = np.sign(s_) * np.abs(s_) ** .36; S = np.sin(t); R = R * (1 + .05 * (r.random() - .5)); ro = R * S ** .80 + .0008; zo = -H * np.cos(t) * (1 - .26 * np.exp(-(S / .30) ** 2)); zi = -H * .60 * np.cos(t); ri = .0010 + cres * R * S ** 1.4; zi = zi + (-H * .90 * np.cos(t) - zi) * min(1, cres * 3); rad = ri + (ro - ri) * q; Z = zi + (zo - zi) * q; hh = h * (1 + .05 * (r.random() - .5)); Y = (rad + (ro * .55 - rad) * .5 * (cres > 0)) * math.tan(hh) * (1.25 if cres else 1.) * f; X = rad * (1 - (.035 if cres else .052) * np.abs(f) ** 2.6)
    m = C.fbm(np.stack([X * 240 + seed, Y * 240, Z * 240], -1), 3, seed) * .0009; X = X + m * q; Z = Z + m * .5; ed = np.clip(np.exp(-(S / .26) ** 2) * (np.cos(t) > 0) * 1. + np.exp(-(S / .20) ** 2) * .7 + .55 * np.abs(f) ** 10 * (q > .75), 0, 1); ca, sa = math.cos(az), math.sin(az); b.grid(np.stack([X * ca - Y * sa, X * sa + Y * ca, -Z], 2), np.stack([Y + seed * .1, np.broadcast_to(t * R, Y.shape)], 2), mat, rnd=r.random(), edge=np.broadcast_to(ed, Y.shape).reshape(-1), flip=True)
def kkagut():
    """벗긴 귤: 다섯 갈래로 벌어져 끝이 말린 껍질, 그 위에 여덟 쪽이 붙은 알맹이, 떼어 낸 두 쪽. 꼭지 쪽 별 모양이 사람 눈(북쪽 위)에 보이게 기울인다"""
    ox, oy = .045, .046; sk = m_orange('table_peel', 1.); t = M.T('table_pith'); p = t.objco(); n = t.noise(p, 190., 5, .7); e = t.attr('edge'); g = t.noise(p, 45., 4, .6); fb = t.noise(t.map(p, (1., 1., 1.)), 420., 4, .7); k = t.mix(n.step(.35, .7), (.85, .77, .61), (.80, .65, .43)); k = t.mix(g.step(.45, .75) * .55, k, (.78, .46, .16)); k = t.mix(fb.step(.5, .7) * .4, k, (.86, .80, .68)); k = t.mix((e * (g * 1.4 + .1)).clamp() * .80, k, (.78, .34, .05)); w = t.done(color=k, rough=.88, bump=[(n, .0010), (g, .0016), (fb, .0003)], sss=.15, sscale=.002, spec=.2, emit=k, estr=GLOW * .45)
    # 알맹이는 겉껍질보다 옅고 흰 실이 보인다(12-26 처음 보는 눈 셋: 「겉껍질과 같은 진한 주황, 흰 속줄이 없다」)
    def flesh(nm, wk, c1, c2):
        t = M.T(nm); u = t.uv(); p = t.objco(); e = t.attr('edge'); r_ = t.attr('rnd'); f = t.noise(t.map(u, (520., 95., 1.)), 1., 4, .7).step(.54, .64); f2 = t.noise(p, 150., 4, .7).step(.50, .72); g = t.noise(p, 70., 4, .6); k = t.mix(g.step(.3, .7), c1, c2); k = t.mul(k, t.gray(r_ * .22 + .88)); wh = ((e * .62 + f * .50 + f2 * .34 + .05) * wk).clamp(); k = t.mix(wh, k, (.90, .77, .54)); return t.done(color=k, rough=(.34 + wh * .45).clamp(), bump=[(wh, .0003), (t.noise(p, 420., 3), .00035)], sss=.55, sscale=.011, srad=(1., .48, .15), spec=.42, coat=.12, crough=.25, emit=k, estr=GLOW * 1.1)
    fl = flesh('table_flesh', .80, (.92, .400, .070), (.89, .310, .042)); fl2 = flesh('table_flesh2', .22, (.90, .270, .016), (.84, .200, .010))
    b = C.B(21); r = np.random.default_rng(3)
    def flap(L, W, th, bend, seed, cup=.0030, thick=.0017, skew=0.):
        """껍질 한 갈래. th(u) 바닥에서 들린 각(도), bend 옆으로 휜 정도, 가장자리는 손으로 찢은 듯 들쭉날쭉. 위가 흰 속"""
        nu, nv = 46, 23; u = np.linspace(0, 1, nu); v = np.linspace(-1, 1, nv); ds = L / (nu - 1); T = np.radians(th(u)); d = np.concatenate([[0], np.cumsum(np.cos(T[1:]) * ds)]); z = np.concatenate([[0], np.cumsum(np.sin(T[1:]) * ds)]); w0 = W * np.minimum(.42 + 1.5 * u, 1.) * np.clip(1 - np.maximum((u - .62) / .385, 0) ** 3.2, 0, 1) ** .45
        side = np.stack([1 + .46 * C.fbm(np.stack([u * 3.2 + seed, u * 0 + s, u * 0], -1), 3, seed) * 2 + .17 * C.fbm(np.stack([u * 15 + seed, u * 0 + s, u * 0], -1), 3, seed + 1) * 2 for s in (0, 5)], 1); wl = np.where(v[None] < 0, side[:, :1], side[:, 1:]); q = w0[:, None] * v[None] * np.maximum(wl, .3) + skew * W * (u[:, None] ** 2); up = cup * v[None] ** 2 * np.sin(np.clip(u * 1.1, 0, 1) * pi)[:, None] ** .7 * (1 + .5 * np.sign(v)[None] * math.sin(seed)) + .0011 * C.fbm(np.stack([u[:, None] * L * 85 + seed + 0 * q, q * 85, 0 * q], -1), 3, seed); nx, nz = -np.sin(T)[:, None], np.cos(T)[:, None]; A = bend * (d / L)[:, None]
        tk = thick * (1 - .75 * np.abs(v)[None] ** 7) * np.minimum(1, (1 - u[:, None]) * 16 + .25); ed = np.clip(np.maximum(np.abs(v)[None] ** 6, u[:, None] ** 9), 0, 1); uv = np.stack([d[:, None] + 0 * q, q], 2)
        rg = (.0050 * C.fbm(np.stack([v * 2.6 + seed, v * 0, v * 0], -1), 3, seed) * 2 + .0014 * C.fbm(np.stack([v * 11, v * 0 + seed, v * 0], -1), 2, seed) * 2)[None] * C.smooth(u, .70, 1.)[:, None]
        def F(h): X = d[:, None] + nx * h + rg; Z = z[:, None] + nz * h; return np.stack([X * np.cos(A) - q * np.sin(A), X * np.sin(A) + q * np.cos(A), Z], 2)
        lo, hi = F(up), F(up + tk); m = min(lo[..., 2].min(), hi[..., 2].min()); lo[..., 2] -= min(m, 0); hi[..., 2] -= min(m, 0); b.grid(lo, uv, 0, flip=True); b.grid(hi, uv, 1, edge=np.broadcast_to(ed, q.shape).reshape(-1))
    S1 = lambda a0, a1, u0, u1: (lambda u: a0 + a1 * C.smooth(u, u0, u1))
    for a0, L, W, th, bend, cup, skew in ((112, .061, .0185, S1(2, 16, .5, 1.), .35, .0030, .25), (48, .062, .0160, S1(3, 171, .56, .74), -.2, .0020, -.2), (176, .046, .0205, S1(4, 30, .45, 1.), -.45, .0040, .3), (322, .057, .0130, S1(2, 22, .55, 1.), .6, .0022, -.35), (248, .038, .0170, S1(3, 40, .4, 1.), .2, .0030, 0.)):       # 둘째 갈래는 끝이 접혀 겉(주황)이 위로
        with b.at((.0035 * math.cos(a0), .0035 * math.sin(a0), .0004), rz=a0): flap(L, W, th, bend, int(a0), cup, skew=skew)
    with b.at((-.052, .050, .0062), rx=180, rz=36): flap(.036, .0165, S1(-8, 26, .2, 1.), .4, 77, .0050, skew=.3)                      # 따로 떨어진 조각: 겉이 위
    b.obj('table_kkeopjil', [sk, w], W3(ox, oy, .0006), angle=70); b = C.B(22); R, H = .0280, .0232; Q = C.rot(-30, 6, 0); cz = .0250
    K = 11; st = 2 * pi / K; az0 = math.radians(90 + 8); keep = list(range(K))           # 12-26 12:37 온전한 알맹이로: 먹은 세 쪽 자리가 비면 하트처럼 보인다
    with C.B._At(b, np.block([[Q, np.array([[0], [0], [cz]])], [np.zeros((1, 3)), np.ones((1, 1))]])):
        for k in keep: wedge(b, R, H, st / 2 * .985, k + 2, 0, az0 + k * st + .03 * (r.random() - .5))
        def on_(t, f): S = math.sin(t); ro = R * S ** .80 * .985; return np.array([ro * math.cos(f), ro * math.sin(f), H * math.cos(t) * (1 - .26 * math.exp(-(S / .30) ** 2)) + .0002])
        for k in keep:                                              # 골을 따라 내려가는 흰 실과 옆으로 번지는 잔 실
            f0 = az0 + (k + .5) * st; T = np.linspace(.10, r.uniform(.55, 1.9), 12); b.tube([on_(q, f0 + .07 * math.sin(q * 5 + k * 1.7)) * .985 for q in T], np.linspace(.00070, .00022, 12) * (1 + .5 * np.sin(np.arange(12) * 1.9 + k)), 5, 1, False)
            for j in range(2): f1 = f0 + r.uniform(-.55, .1) * st; T = np.linspace(.14, r.uniform(.6, 1.5), 9); dr = r.normal() * .16; b.tube([on_(q, f1 + dr * (q - .1) + .03 * math.sin(q * 9 + j)) for q in T], np.linspace(.00050, .00016, 9), 4, 1, False)
        b.blob((0, 0, H * .60), (.0030, .0030, .0014), 2, .25, 3., mat=1)
    with b.at((.036, .040, .0066), rx=97, ry=6, rz=228):            # 떼어 낸 한 쪽: 껍질 끝에 걸쳐 누워 있다. 등과 배에 흰 실
        with b.at((-.013, 0, 0)):
            R2, H2 = .0225, .0190; wedge(b, R2, H2, st / 2, 41, 2, 0., cres=.34)
            for f1, t0, t1, w_ in ((.33, .25, 1.9, .00042), (.27, .5, 1.5, .00028), (.36, 1.3, 2.7, .00034), (.20, .9, 2.2, .00024)): T = np.linspace(t0, t1, 14); b.tube([np.array([(R2 * math.sin(q) ** .80 + .0009) * math.cos(f1 + .05 * math.sin(q * 6)), (R2 * math.sin(q) ** .80 + .0009) * math.sin(f1 + .05 * math.sin(q * 6)), H2 * math.cos(q) * (1 - .26 * math.exp(-(math.sin(q) / .30) ** 2))]) for q in T], np.linspace(w_ * 1.5, w_ * .6, 14), 5, 1, False)
            b.tube(spl([(.004, .001, H2 * .74), (.007, .003, H2 * .95), (.013, .002, H2 * 1.12), (.017, -.003, H2 * 1.10)], 5), .00042, 5, 1, False)
    fl.cycles.emission_sampling = fl2.cycles.emission_sampling = w.cycles.emission_sampling = 'NONE'; b.obj('table_almaengi', [fl, w, fl2], W3(ox, oy, .002), angle=70); b = C.B(23)
    for i in range(7): x, y = r.normal(size=2) * .020; b.blob((x, y + .02, .0004), .0005 + .0006 * r.random(), 1, .5, 3)
    b.obj('table_silkkeopjil', [w], W3(ox - .01, oy + .01, .0004))
def gyuls():
    t = M.T('table_kkokji'); p = t.objco(); n = t.noise(p, 300., 4, .6); m = [m_orange(), t.done(color=t.mix(n.step(.35, .65), (.235, .265, .085), (.30, .235, .125)), rough=.8, bump=(n, .0003), spec=.25)]; m[0].cycles.emission_sampling = 'NONE'          # 귤을 등불로 세지 않는다
    for i, (x, y, z, R, rot, fl) in enumerate(((.108, -.062, 0, .0335, (12, -8, 20), 1.), (.163, -.022, .0013, .0278, (-14, 22, 140), 1.02), (.097, .004, 0, .0312, (-27, 5, -22), 1.), (.207, -.070, 0, .0340, (9, 13, 60), .98))): gyul(f'table_gyul{i}', *W3(x, y, z + float(dent(np.array(x), np.array(y)))), R, 31 + i, rot, m, fl)
    return m
# ------------------------------------------------------------------ 종이와 약
def news():
    """접은 신문 다섯 겹: 접힌 등(오른쪽)만 둥글고, 열린 쪽(왼쪽)은 낱장이 2~6mm씩 어긋나며 살짝 들뜬다. 귀퉁이는 네모"""
    b = C.B(41); n = 40; H = .135; r = np.random.default_rng(17); K = 5
    top = (0., .0030, .0052, .0098, .0128); bot = (.0170, .0135, .0190, .0150, .0205); yo = (0., -.0022, .0026, -.0036, .0014); ro = (0., .5, -.6, .9, -.35)
    for k in range(K):
        R = .0024 - k * .00038; s = np.linspace(0, 1, 40); L0, L1 = .147 + top[k], .147 + bot[k]; a = np.linspace(0, pi, 13)[1:-1]; X = np.concatenate([.0735 - R - (1 - s) * L0, .0735 - R + R * np.sin(a), .0735 - R - s * L1]); Z = np.concatenate([s * 0 + 2 * R, R + R * np.cos(a), s * 0]) + (.0024 - R); u = np.concatenate([.147 - (1 - s) * L0, .147 + a / pi * .006, .153 + s * L1]); tp = np.concatenate([s * 0 + 1, .5 + .5 * np.cos(a), s * 0]); y = np.linspace(-H / 2, H / 2, n); XX, YY = np.meshgrid(X, y); ZZ = np.repeat(Z[None], n, 0); TP = np.repeat(tp[None], n, 0)
        g = C.smooth(-XX, -.045, .080); lift = g ** 1.4 * (.0062 - .00125 * k) * (1 + .35 * np.sin(YY * 30 + k * 1.7)) * (1 - .85 * np.exp(-((YY - .008) / .022) ** 2)) + (.0020 - .0002 * k) * C.smooth(-XX - YY, .075, .135) * (k < 2); w = .0010 * C.fbm(np.stack([XX * 15 + k * .15, YY * 15, XX * 0], -1), 3, 9) * 2; ZZ = ZZ + TP * (lift + w * .8 + .0010) + (1 - TP) * (.0001 + .0004 * k * 0 + np.maximum(w, 0) * .15); q = math.radians(ro[k]); Xr = XX - .0735; XX2 = .0735 + Xr * math.cos(q) - YY * math.sin(q); Y2 = Xr * math.sin(q) + YY * math.cos(q) + yo[k]
        b.grid(np.stack([XX2, Y2, ZZ], 2), np.stack(np.broadcast_arrays(np.clip(u, .001, .299)[None], y[:, None] + H / 2 + .073 - .012 * k * (k > 0)), 2), 0, rnd=.5)
    b.obj('table_sinmun', [m_paper('table_news', 'news_c2', (.30, .21), trans=.20, val=1.04)], W3(-.142, .046, .0012), (0, 0, 180 + 11), angle=80)
def pillow(b, w, h, fn, uv0=(0, 0), nx=30, ny=44, mat=0, back=None):
    x = np.linspace(0, w, nx); y = np.linspace(0, h, ny); X, Y = np.meshgrid(x, y); zt, zb = fn(X, Y); b.grid(np.stack([X - w / 2, Y - h / 2, zt], 2), np.stack([X + uv0[0], Y + uv0[1]], 2), mat, rnd=.5); b.grid(np.stack([X - w / 2, Y - h / 2, zb], 2), np.stack([X + (uv0[0] if back is None else back[0]), Y + (uv0[1] if back is None else back[1])], 2), mat, rnd=.5, flip=True)
def yak():
    """얇은 종이 약봉지: 가운데 접힌 금, 잔구김, 약이 든 자리가 볼록하고 왼쪽 아래 귀퉁이가 들떴다"""
    w, h = .076, .095; PL = ((.026, .017, .0044, .0072), (.044, .013, .0040, .0066), (.057, .020, .0036, .0060))
    def f(X, Y):
        e = np.clip(np.minimum(np.minimum(X, w - X), Y) / .006, 0, 1); d = Y - h / 2 - .0012 * np.sin(X * 60); fold = .0026 * np.exp(-np.abs(d) / .010); bl = 0
        for x0, y0, a, sg in PL: bl = np.maximum(bl, a * np.exp(-(((X - x0) ** 2 + (Y - y0) ** 2) / (sg * sg)) ** 1.3))
        an = np.arctan2(Y - .016, X - .040); rr = np.hypot(X - .040, Y - .016); rad = .00055 * np.sin(an * 11 + 2 * np.sin(an * 3)) * np.exp(-((rr - .017) / .008) ** 2); p = np.stack([X * 70, Y * 70, X * 0], -1); cr = -np.abs(C.fbm(p, 4, 3)) * .0022 + .0009 * C.fbm(p * .4, 3, 8) * 2; lift = .0085 * C.smooth((.022 - X) + (.020 - Y), .0, .042) ** 1.3 + .0030 * C.smooth(Y - .6 * (X - w), .085, .13)
        lo = fold * .8 + lift + np.maximum(cr + .0012, 0) * .5 + .0001; return lo + .00022 + e * (bl + rad + .0005 + cr * .35 + .0004), lo
    b = C.B(51); pillow(b, w, h, f, nx=110, ny=136); x, y = .191, .031; b.obj('table_yakbongtu', [m_paper('table_bag', 'yakji_c', (w, h), trans=.12, val=1.10, crease=.0005)], W3(x, y, float(dent(np.array(x), np.array(y))) + .0003), (0, 0, 196), angle=60)
def stick():
    """윗부분을 뜯어 부은 노란 커피믹스 봉지: 납작해진 몸, 벌어진 입, 은빛 속, 뜯긴 조각, 흘린 가루"""
    L, W = .165, .026; t = M.T('table_mix'); c = t.tex(tex('mix_c'), t.uv(), ext='EXTEND'); p = t.objco(); n = t.noise(p, 90., 4, .6, .4); mt = t.done(color=t.mul(c, (1.0, .98, .95)), rough=(.55 + n * .14).clamp(), coat=0., spec=.14, bump=(n, .0004)); al = m_alu('table_mixsok', .24, (.74, .74, .73)); r = np.random.default_rng(12); cx, cy = .119, .1130
    def body(b, x0, x1, seed, jag, full):
        x = np.linspace(x0, x1, 100 if full else 14); v = np.linspace(0, 1, 21); y = v * 2 - 1; s = np.clip((x - x0) / .012, 0, 1); op = C.smooth(x, x1 - .035, x1) if full else x * 0; J = jag * C.fbm(np.stack([v * 9, v * 0 + seed, v * 0], -1), 3, seed) * 2
        X = x[:, None] + J[None] * (C.smooth(x, x1 - .012, x1) if full else C.smooth(-x, -x0 - .006, -x0))[:, None]; q = C.smooth(s) * (1 - .55 * op) if full else x * 0; wd = W / 2 * (1 - .06 * q); cr = C.fbm(np.stack([X * 60, y[None] * 1.6 + 0 * X, X * 0 + seed], -1), 4, seed) * 2; ed = (1 - y ** 2)[None]
        base = (.0016 * np.sin(x * 34 + seed) + .0020)[:, None] if full else .0024 + (x - x0)[:, None] * .22 * (1 + y[None] * .5); top = base + (q[:, None] * .0036 * ed ** .7 * (1 + .5 * cr) + op[:, None] * .0062 * ed ** .8 + .0002) + .0008 * cr * ed ** .3; bot = np.maximum(base - q[:, None] * .0010 * ed + .0005 * cr * ed ** .3, .0002); top = np.maximum(top, bot + .0002); Y = wd[:, None] * y[None] if full else np.broadcast_to(W / 2 * y[None], X.shape)
        u = X / L; b.grid(np.stack([X, Y, top], 2), np.stack([u, .5 + .5 * np.broadcast_to(v, X.shape)], 2), 0, rnd=.5); b.grid(np.stack([X, Y, bot], 2), np.stack([u, .5 - .5 * np.broadcast_to(v, X.shape)], 2), 0, rnd=.5, flip=True); k = -34 if full else 0; b.grid(np.stack([X, Y, top - .00012], 2)[k:], None, 1, flip=True); b.grid(np.stack([X, Y, bot + .00012], 2)[k:], None, 1)
    b = C.B(61); body(b, 0., L - .012, 61, .0016, True); b.warp(lambda V: V - np.array([L / 2, 0, 0])); b.obj('table_makdae0', [mt, al], W3(cx, cy, .0037), (0, 1.5, 157), angle=60)
# ------------------------------------------------------------------ 돋보기안경
GZ = .0100                                                        # 안경이 신문에 닿는 높이
def glasses():
    b = C.B(71); fr = m_tort(); a = np.linspace(0, 2 * pi, 65); ex = 2 / 2.7; ox = lambda A, B, s: np.stack([s * .0335 + A * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** ex, B * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** ex - .0012 * s * np.cos(a) * 0 - .002 * (np.cos(a) * s) * (np.sin(a) < 0), a * 0], 1)
    for s in (-1, 1): P = ox(.0265, .0198, s); r = .0018 + .0007 * (np.sin(a) > .2) * np.sin(a); b.tube(P[:-1].tolist() + [P[0]], r, 10, 0, False, squash=1.25)
    b.tube(spl([(-.0085, .0070, .0), (-.0045, .0105, .0012), (.0045, .0105, .0012), (.0085, .0070, .0)], 5), .0022, 10); b.tube(spl([(-.0075, -.002, 0), (-.0060, -.0055, -.003), (-.0072, -.0100, -.0045)], 4), .0014, 8); b.tube(spl([(.0075, -.002, 0), (.0060, -.0055, -.003), (.0072, -.0100, -.0045)], 4), .0014, 8)
    for s in (-1, 1): b.tube(spl([(s * .0585, .0085, 0), (s * .0635, .0098, -.0005), (s * .0662, .0098, -.0045)], 4), .0025, 10); b.box((s * .0660, .0098, -.0065), (.0036, .0050, .0060), bev=.0006, mat=1)
    for s, z, d in ((1, -.0090, 0.), (-1, -.0145, .0012)): b.tube(spl([(s * .0655, .0098, z), (s * .030, .0092 + d, z - .001), (-s * .018, .0076, z - .0015), (-s * .038, .0045, z - .001), (-s * .056, -.0095, z), (-s * .064, -.0185, z + .001)], 6), np.linspace(.0024, .0030, 31), 10, 0, squash=.62)
    o = b.obj('table_angyeong', [fr, M.metal('table_hinge', (.5, .42, .28), .3, .0001)], (0, 0, 0)); b = C.B(72); rr = np.linspace(.0001, 1, 9)[:, None]
    for s in (-1, 1):
        for sd in (1, -1): P = ox(.0258, .0191, s); c = np.array([s * .0335, 0, 0]); Q = c + (P - c)[None] * rr[..., None]; Q[..., 2] = sd * (.0024 * (1 - rr ** 2) + .0004) ; b.grid(Q, None, 0, flip=sd < 0)
    l = b.obj('table_al', [m_lens()], (0, 0, 0)); l.visible_shadow = True
    R = Vector(W3(-.140, .072, .0212 + GZ)); E = (math.radians(68), 0, math.radians(180 - 22))
    for q in (o, l): q.rotation_euler = E; q.location = R
# ------------------------------------------------------------------ 사탕 그릇
def candy():
    bx, by = .040, -.164; b = C.B(81); b.lathe(smoothprof([(.0001, .0010), (.0190, .0010), (.0205, .0), (.0225, .0004), (.0290, .0070), (.0390, .0175), (.0455, .0280), (.0478, .0330), (.0486, .0334), (.0484, .0322), (.0455, .0262), (.0385, .0170), (.0280, .0076), (.0200, .0026), (.0001, .0022)], 4), k=80); bowl = b.obj('table_jongji', [m_alu('table_bowl', .20, (.60, .60, .59))], W3(bx, by), angle=60)
    def wrap(name, c, c2):
        t = M.T(name); p = t.objco(); n = t.noise(p, 230., 4, .6); q = t.noise(p, 95., 3, .5); k = t.mix(q.step(.35, .7), c, c2); return t.end(t.lucent(t.bsdf(color=k, rough=.13, coat=1., crough=.05, spec=.7, metal=.25, bump=[(n, .0005), (q, .0006)]), k, .52))
    ws = [wrap('table_wrapr', (.62, .012, .018), (.80, .035, .030)), wrap('table_wrapg', (.80, .47, .055), (.88, .60, .12)), wrap('table_wrapn', (.018, .30, .070), (.05, .42, .11))]
    def one(i, loc, rz, ry, name, L=.0265):
        """동그란 알을 비닐로 싸 양 끝을 비튼 사탕: 알, 잘록한 목, 부채처럼 퍼진 꼬리"""
        b = C.B(90 + i); r = b.r; a, c = .0118, .0104; th = np.linspace(0, 2 * pi, 61); S_ = np.linspace(-1, 1, 81); x = np.sign(S_) * (np.abs(S_) ** .92) * L; ax = np.abs(x); core = c * np.sqrt(np.clip(1 - (x / a) ** 2, 0, 1)); q = np.clip((ax - a * .97) / (L - a * .97), 0, 1); neck = .0021 + .0098 * q ** .85; ph = r.random() * 6; pl = 1 + (.30 * np.cos(9 * th + ph) + .14 * np.cos(17 * th + ph * 2))[None] * np.minimum(q * 5, 1)[:, None]; wr = 1 + .035 * np.cos(14 * th + ph)[None] * C.smooth(ax, a * .45, a * .98)[:, None] * (q == 0)[:, None]
        R1 = np.maximum(core[:, None] * wr, neck[:, None] * pl * (ax > a * .80)[:, None]); fl = 1 - .62 * C.smooth(q, 0, .5); Y = R1 * np.cos(th)[None]; Z = R1 * np.sin(th)[None] * fl[:, None]; X = x[:, None] + np.sign(x)[:, None] * (.0016 * np.cos(5 * th + ph) + .0010 * np.cos(13 * th))[None] * (q ** 3)[:, None]; Z = Z + (q ** 1.5)[:, None] * .0022 * np.sin(Y * 520 + ph); tw = np.minimum(q * 3, 1) * np.where(x > 0, r.uniform(-.7, .7), r.uniform(-.7, .7)); Y, Z = Y * np.cos(tw)[:, None] - Z * np.sin(tw)[:, None], Y * np.sin(tw)[:, None] + Z * np.cos(tw)[:, None]
        Z = Z + (q ** 2 * .004 * r.uniform(-.2, 1))[:, None]; b.grid(np.stack([X, Y, Z], 2), flip=True); return b.obj(name, [ws[i % 3]], loc, (r.uniform(-20, 20), ry, rz), angle=60)
    pf = np.array([(0, .0022), (.0200, .0026), (.0280, .0076), (.0385, .0170), (.0455, .0262), (.0484, .0322)]); D = []; R0 = .0112       # 그릇에 쌓기: 알을 공으로 보고 아래로 내려 닿는 높이를 셈한다
    P = [(.017 * math.cos(k), .017 * math.sin(k)) for k in (.4, 1.97, 3.54, 5.11)] + [(.0275 * math.cos(k * pi / 3 + .3), .0275 * math.sin(k * pi / 3 + .3)) for k in range(6)] + [(.0125 * math.cos(k), .0125 * math.sin(k)) for k in (1.2, 3.35, 5.4)]
    co = [0, 1, 2, 1, 0, 2, 1, 0, 1, 2, 2, 0, 1]; yw = [10, 80, 150, 40, 100, 20, 70, 130, 170, 50, 160, 35, 95]
    for k, (x, y) in enumerate(P):
        z = .0135; rr = math.hypot(x, y); g = np.linspace(-R0, R0, 41); q = np.abs(rr + g); w = q < .0484; z = max(z, float((np.interp(q[w], pf[:, 0], pf[:, 1]) + np.sqrt(R0 ** 2 - g[w] ** 2)).max()))
        for X in D: d2 = (x - X[0]) ** 2 + (y - X[1]) ** 2; z = max(z, X[2] + math.sqrt(max((2 * R0 * .97) ** 2 - d2, 0)))
        D.append((x, y, z)); one(co[k] + 3 * k, W3(bx + x, by + y, z + .0014), yw[k] if k > 9 else math.degrees(math.atan2(y, x)) + 90 + (0 if k < 4 else (yw[k] % 40) - 20), (0, 0, 0, 0, 12, -14, 8, -10, 15, -8, -12, 9, 14)[k], f'table_satang_{k:02d}', .0160 if k < 4 else .0235 if k < 10 else .0265)
# ------------------------------------------------------------------ 상 옆 바닥
def m_velvet():
    """어두운 자주 비로드: 결이 누운 쪽에 따라 어두운 데와 밝은 데가 갈리고, 비스듬히 볼수록 밝다. edge는 누빈 골(실이 먹은 자리)"""
    t = M.T('table_velvet'); u = t.uv(); p = t.objco(); a = t.noise(u, 9., 4, .55, 1.4); b_ = t.noise(t.map(u, (7., 26., 1.), 33.), 1., 4, .6, .6); nap = (a * .6 + b_ * .4).step(.40, .62); lw = t.n('ShaderNodeLayerWeight', {'Blend': .5}, 1); e = t.attr('edge'); fine = t.noise(u, 1100., 2, .6); w = t.noise(u, 34., 5, .65)
    k = t.mix(nap, (.0260, .0052, .0082), (.0440, .0085, .0132)); k = t.mul(k, t.gray((lw * lw * 1.25 + .62) * (fine * .7 + .65) * (w * .7 + .65))); k = t.mix(e * .60, k, (.0130, .0032, .0048)); vw = t.n('ShaderNodeVectorMath', {0: t.n('ShaderNodeNewGeometry', out='Incoming'), 1: (SUN[0] / .9354, SUN[1] / .9354, 0.)}, operation='DOT_PRODUCT', out=1); bk = t.rng(vw, -.18, .0, 1., 0.) * t.n('ShaderNodeLightPath', out='Is Camera Ray'); wx, wy, _ = t.xyz(t.pos()); sd = t.math('MINIMUM', wy - 2.236, wx * .509 + wy * .862 - .890); bk = bk * t.rng(sd, -.004, .040, 0., 1.); w_ = (1. - bk) * .42; k = t.mix(bk, k, t.mul(k, (2.1, 2.1, 2.1))); N_ = t.n('ShaderNodeVectorMath', {0: t.n('ShaderNodeVectorMath', {0: t.vec(w_, w_, w_), 1: tuple(-q for q in SUN), 2: t.nrm()}, operation='MULTIPLY_ADD')}, operation='NORMALIZE'); dst = t.noise(u, 60., 5, .7).step(.60, .80) * t.xyz(t.nrm())[2].step(.8, 1.); k = t.mix(dst * .015, k, (.10, .075, .070))
    return t.done(color=k, rough=.98, spec=0., nrm=N_, bump=[(nap, .0006), (fine, .0004)])
def floor():
    z0 = Z_ROOM; b = C.B(101); n = 211; u = np.linspace(-1, 1, n); U, V = np.meshgrid(u, u); H = .225; f3 = lambda x, y, z, o, sd: C.fbm(np.stack([x, y, U * 0 + z], -1), o, sd); X = U * H * (1 - .05 * (1 - V ** 2) * np.abs(U)); Y = V * H * (1 - .05 * (1 - U ** 2) * np.abs(V)); X = X + .012 * f3(U * 1.5, V * 1.5, 0, 3, 1); Y = Y + .012 * f3(U * 1.5, V * 1.5, 5, 3, 2)
    ed = np.clip((1 - np.abs(U) ** 5) * (1 - np.abs(V) ** 5), 0, 1) ** .46; LQ = .62; U1, V1 = U + .030 * f3(U * 2, V * 2, 1, 2, 11), V + .030 * f3(U * 2, V * 2, 7, 2, 12); qa, qc = (U1 + V1) / LQ, (U1 - V1) / LQ; m_ = LQ * H / 2 ** .5; da, dc = np.abs(qa - np.round(qa)) * m_, np.abs(qc - np.round(qc)) * m_; hem = np.minimum(1 - np.abs(U), 1 - np.abs(V)) * H; bd = C.smooth(hem, .012, .062); puff = (1 - np.exp(-(da / .020) ** 1.1)) * (1 - np.exp(-(dc / .020) ** 1.1)); puff = .80 + (puff - .80) * bd                    # 마름모로 누빈 골
    rk = lambda d_, l_, sd: np.exp(-(d_ / .013) ** 2) * np.sin(l_ * m_ / .0175 * 2 * pi + 5 * f3(U * 5, V * 5, sd, 3, sd)) * (.6 + 1.4 * f3(U * 4, V * 4, sd + 3, 2, sd)); puck = rk(da, qc, 21) + rk(dc, qa, 25); bt = [(0, 0), (LQ / 2, LQ / 2), (-LQ / 2, LQ / 2), (LQ / 2, -LQ / 2), (-LQ / 2, -LQ / 2)]; pin = sum(np.exp(-(((U1 - x) ** 2 + (V1 - y) ** 2) * H * H / .017 ** 2)) for x, y in bt); lump = f3(U * 3.2, V * 3.2, 2, 4, 6) * .015 + f3(U * 9, V * 9, 4, 3, 9) * .004
    sit = np.exp(-(((U + .05) ** 2 + (V - .1) ** 2) / .30)); Z = .010 + ed * (.026 + (.0215 - .006 * sit) * puff - .007 * sit + lump * (.20 + .35 * bd) + .00055 * puck * bd - .0095 * pin); Z = np.maximum(Z, .009); Z = Z + .0003 * np.sin((U + V) * H / .012 * 2 * pi + 4 * f3(U * 4, V * 4, 8, 2, 5)) * np.exp(-((hem - .012) / .010) ** 2); seam = np.clip(np.maximum(np.exp(-(da / .0032) ** 2), np.exp(-(dc / .0032) ** 2)) + .8 * np.exp(-(hem / .004) ** 2), 0, 1); uv = np.stack([U * .23 + .23, V * .23 + .23], 2)
    b.grid(np.stack([X, Y, Z], 2), uv, 0, edge=seam.reshape(-1)); b.grid(np.stack([X, Y, .012 - .010 * ed], 2)[::5, ::5], uv[::5, ::5], 0, flip=True); e = np.concatenate([np.stack([X[0], Y[0], Z[0]], 1), np.stack([X[:, -1], Y[:, -1], Z[:, -1]], 1)[1:], np.stack([X[-1], Y[-1], Z[-1]], 1)[::-1][1:], np.stack([X[:, 0], Y[:, 0], Z[:, 0]], 1)[::-1][1:]])[::3]; b.tube(np.vstack([e, e[:1]]), .0040, 8, 1, False)
    for x, y in bt: k = np.argmin((U1 - x) ** 2 + (V1 - y) ** 2); b.lathe([(.0105, -.004), (.0106, -.0008), (.0090, .0010), (.0060, .0019), (.0028, .0022), (.0001, .0023)], (X.flat[k], Y.flat[k], Z.flat[k] + .0008), 24, 0, edge=[1, .6, 0, 0, 0, 0])
    b.obj('table_bangseok', [m_velvet(), M.cloth('table_piping', (.026, .0050, .0095), sheen=0., fade=.05)], (-2.13, 2.40, z0 + .001), (0, 0, 14), angle=80)
    # 두루마리 휴지
    # 옆으로 누운 두루마리: 감긴 겹이 보이는 옆면(+Y), 종이 심, 눌려 덜 둥근 꼴, 풀려 바닥에 누운 두 칸
    t = M.T('table_tissue'); u = t.uv(); ux, uy, _ = t.xyz(u); e = t.attr('edge'); p = t.objco(); n = t.noise(p, 26., 5, .6); ln = t.noise(t.vec(ux * 1500., uy * 2., 0.), 1., 3, .7); ln2 = t.noise(t.vec(ux * 380., uy * 5., 3.), 1., 3, .6); q = t.math('SINE', ux * (2 * pi / .0052)) * t.math('SINE', uy * (2 * pi / .0052)); k = t.mul((.50, .49, .455), t.gray(n * .26 + .86)); k = t.mix(e * (ln.step(.62, .40) * .55 + ln2.step(.56, .38) * .50).clamp(), k, (.20, .185, .155)); cr = t.math('ABSOLUTE', (t.math('MODULO', ux + 9.0, .112) - .056)); pf = t.rng(cr, .0, .0011, 1., 0.) * t.math('SINE', uy * (2 * pi / .0060)).step(-.3, .1); k = t.mix((1. - e) * pf * .55, k, (.22, .205, .175)); b_ = t.bump(ln * e + ln2 * e, .0011); b_ = t.bump(q * (1. - e), .00011, 1., b_); b_ = t.bump(n, .0012, 1., b_); pa = t.end(t.lucent(t.bsdf(color=k, rough=.96, nrm=b_, spec=.1), k, .16, b_))
    b = C.B(105); wh = .098; Rr = lambda a, y: .0545 * (1 + .016 * np.sin(a * 2 + .7) + .010 * np.sin(a * 3 + 2.) + .005 * C.fbm(np.stack([np.cos(a) * 3, np.sin(a) * 3, y * 30], -1), 3, 2)); a = np.linspace(0, 2 * pi, 121); sq = .93; zc = .0545 * sq * 1.02
    yv = np.array([-.5, -.488, -.47, -.2, 0, .2, .47, .488, .5]) * wh; A, Y_ = np.meshgrid(a, yv); r_ = Rr(A, Y_) * np.where(np.abs(Y_) > .0489, .972, np.where(np.abs(Y_) > .0478, .993, 1.)); b.grid(np.stack([r_ * np.cos(A), Y_, zc + np.maximum(r_ * np.sin(A) * sq, -zc + .0006)], 2), np.stack([A * .0545, Y_], 2), 0, flip=True)
    for sg in (1, -1):                                             # 옆면: 겹마다 조금씩 어긋나 가운데로 갈수록 밀려 나온다
        g = np.linspace(0, 1, 46); A, G_ = np.meshgrid(a, g); r_ = .0212 + (Rr(A, 0 * A + sg * wh / 2) * .972 - .0212) * G_; dy = .0022 * np.sin((1 - G_) * 2.4) + .0011 * C.fbm(np.stack([G_ * 34, np.cos(A) * .8, np.sin(A) * .8], -1), 3, 4) * np.sin(np.pi * G_) ** .3 * 2; b.grid(np.stack([r_ * np.cos(A), sg * (wh / 2 + dy), zc + np.maximum(r_ * np.sin(A) * sq, -zc + .0006)], 2), np.stack([r_, A * .05], 2), 0, flip=sg > 0, edge=1.)
        A, G_ = np.meshgrid(a, [0., 1., 1.]); q_ = np.array([.0212, .0212, .0198])[:, None]; yy = np.array([-.02, .0008, .0008])[:, None]; b.grid(np.stack([q_ * np.cos(A), sg * (wh / 2 + .0016 + yy + 0 * A), zc + q_ * np.sin(A) * sq], 2), None, 1, flip=sg > 0)
    b.grid(np.stack([.0198 * np.cos(A[:1]).repeat(2, 0), np.array([-1, 1.])[:, None] * wh / 2 * np.ones((2, 121)), zc + .0198 * np.sin(A[:1]).repeat(2, 0) * sq], 2), None, 1)
    s1 = np.radians(np.linspace(350, 270, 16)); L = np.linspace(0, .236, 60)[1:]; x1 = np.concatenate([(.0545 * 1.012) * np.cos(s1), -L]); z1 = np.concatenate([zc + (.0545 * 1.012) * np.sin(s1) * sq, .0012 + .0052 * np.sin(np.clip(L / .10, 0, 1) * pi) ** 2 + .0040 * np.sin(np.clip((L - .10) / .10, 0, 1) * pi) ** 2 + .020 * C.smooth(L, .195, .250) ** 1.6]); z1 = np.maximum(z1, .0010); sl = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x1), np.diff(z1)))]); yv = np.linspace(-.0485, .0485, 26); YY = np.repeat(yv[None], len(x1), 0); XX = np.repeat(x1[:, None], 26, 1); T_ = C.smooth(-XX, .0, .20); ZZ = z1[:, None] + T_ * (.0026 * np.abs(C.fbm(np.stack([XX * 22, YY * 26, XX * 0], -1), 3, 6)) * 2 + .0030 * (np.abs(YY) / .0485) ** 4); YY = YY + T_ * .022 * (np.maximum(-XX, 0) / .236) ** 1.5; XX = XX + (XX < -.234) * .0016 * np.sin(YY * 900)
    b.grid(np.stack([XX, YY, ZZ], 2), np.stack([np.repeat(sl[:, None], 26, 1), yv[None] * np.ones_like(XX)], 2), 0); b.obj('table_hyuji', [pa, m_simple('table_core', (.27, .18, .105), (.20, .13, .075), 80., .9)], (-2.415, 2.055, z0 + .001), (0, 0, -64), angle=60)
    # 플라스틱 소쿠리에 담긴 귤(상자는 안방 모듈에 이미 있다)
    b = C.B(110); a = np.linspace(0, 2 * pi, 97); pf = spl([(.0, .012), (.045, .010), (.080, .010), (.098, .020), (.110, .045), (.120, .075), (.126, .092)], 5); L = pf[:, 0]
    for k in range(56): q = k * 2 * pi / 56; w = pf[(L > (.050 if k % 2 else .078)) & (L < .1238)]; b.tube(np.stack([w[:, 0] * math.cos(q), w[:, 0] * math.sin(q), w[:, 1]], 1), .0016, 5, 0, False)
    for h in (6, 9, 12, 15, 17, 20, 22, 25, 28): b.tube(np.stack([pf[h, 0] * np.cos(a), pf[h, 0] * np.sin(a), pf[h, 1] + 0 * a], 1), .0019, 5, 0, False)
    b.lathe([(.0001, .0085), (.044, .0085), (.044, .0115), (.0001, .0115)], k=48); b.lathe(smoothprof([(.1215, .0850), (.1222, .0915), (.1290, .0945), (.1365, .0935), (.1392, .0880), (.1368, .0862), (.1290, .0872), (.1215, .0850)], 3), k=96); b.lathe([(.078, 0), (.081, 0), (.082, .010), (.078, .010)], k=64); b.jit(.0015, 5)
    BX = (-2.27, 1.60); b.obj('table_sokuri', [M.plastic('table_sokuri', (.42, .085, .10), .35, .4, .4)], (*BX, z0 + .001), (2, 0, 35), angle=60); r = np.random.default_rng(17); base = [bpy.data.objects[f'table_gyul{i}'] for i in range(4)]
    Q = [C.dup(base[i % 4], (BX[0] + x, BX[1] + y, z0 + z), r.random(3) * 360, .96 + r.random() * .1, f'table_gyulb{i}') for i, (x, y, z) in enumerate(((-.048, -.028, .050), (.022, -.050, .052), (.050, .018, .050), (-.020, .046, .054), (.006, .000, .118), (-.050, .024, .122), (.048, -.030, .120)))]
    # 손으로 띄워 놓던 것을 자리만 셈해 쌓는다: 돌려 놓은 모양을 공으로 보고 소쿠리 안쪽과 서로에 닿을 때까지 가라앉힌다
    from mathutils import Matrix
    RD = np.array([.0335, .0278, .0312, .0340]); rr = np.array([RD[i % 4] * o.scale[0] for i, o in enumerate(Q)]) * .905; c = np.array([np.array(o.location) - (BX[0], BX[1], z0 + .001) for o in Q]); bp = np.asarray(pf); bp = np.vstack([[-.05, .0115], bp])
    for it in range(900):
        c[:, 2] -= .0006 if it < 700 else .0001
        for _ in range(6):
            for i in range(7):
                for j in range(i): d = c[i] - c[j]; l = np.linalg.norm(d) + 1e-9; k = rr[i] + rr[j] - l; (c.__setitem__(i, c[i] + d / l * k / 2), c.__setitem__(j, c[j] - d / l * k / 2)) if k > 0 else None
                h = math.hypot(c[i, 0], c[i, 1]) + 1e-9; q = np.array((h, c[i, 2])) - bp; l = np.linalg.norm(q, axis=1); k = l.argmin(); g = rr[i] + .0016 - l[k]; (c.__setitem__(i, (c[i, 0] * (h + q[k, 0] / l[k] * g) / h, c[i, 1] * (h + q[k, 0] / l[k] * g) / h, c[i, 2] + q[k, 1] / l[k] * g))) if g > 0 else None
    for i, o in enumerate(Q):
        o.location = c[i] + (BX[0], BX[1], z0 + .001)
        if c[i, 2] > .075: o.rotation_euler = [math.radians(a) for a in ((25, -20, 40), (-35, 15, 200), (70, 10, 310))[i % 3]]
def build():
    tray(); cup(); gyuls(); kkagut(); news(); yak(); stick(); glasses(); candy(); floor()
