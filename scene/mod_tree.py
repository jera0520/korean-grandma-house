"""mod_tree.py — 감나무(역광 5초), 감·잎·까치집·장대, 낙엽과 풀, 담 안 텃밭. 뼈대는 tex/tree/make_tree.py가 numpy로 짜서 tree.npz에 두고, 여기서는 불러 그물로 세운다."""
import math, os, numpy as np, bpy
from lib import core as C, mats as M
import plan as P
T = P.TREE; gz = P.ground_z; WIND = float(os.environ.get('TREE_WIND', 1))      # WIND 0이면 바람 없음(가지·잎이 멈춘다)
U = C.unit; X3 = np.array
# ================================================================ 재질
def bark_mat():
    """감나무 껍질. bk: 조각 크기를 1로 친 가지 좌표(가지가 가늘수록 조각도 잘다), bl: 미터로 잰 가지 좌표, edge: 가지 굵기(m), rnd: 새긴 조각 가운데 1·틈 0"""
    t = M.T('tree_bark'); p = t.pos(); L = t.attr('bl', 'Vector'); R = t.attr('edge'); q = t.attr('rnd'); big = R.step(.008, .024); va = lambda a, b, op='ADD': t.n('ShaderNodeVectorMath', {0: a, 1: b}, operation=op); n = t.noise(L, 9., 6, .65); f = t.noise(L, 70., 5, .7)
    k0 = t.attr('bk', 'Vector'); k = va(k0, va(t.noise(k0, 1.5, 4, .6, out=1), (.85, .85, .85), 'MULTIPLY')); e1 = t.voro(k, 1., 'DISTANCE_TO_EDGE').step(.01, .15); e2 = t.voro(k, 2.3, 'DISTANCE_TO_EDGE').step(.0, .12); dp = t.noise(L, 4.2, 4, .6).step(.30, .64) * .72 + .16; dp = dp * t.rng(R, .055, .15, .68, 1.); e3 = t.voro(k, 4.6, 'DISTANCE_TO_EDGE').step(.0, .14); gp = 1. - (1. - e1) * dp - (1. - e2) * .42 * (1.1 - dp) - (1. - e3) * .16
    pl = t.mix(n.step(.35, .7), (.108, .096, .081), (.068, .058, .048)); pl = t.mix(f.step(.52, .8) * .45, pl, (.150, .141, .124)); tn = t.mix(t.voro(k, 1., out=1), (.86, .86, .86), (1.08, 1.07, 1.05)); ck = t.mix(n, (.050, .042, .034), (.066, .056, .045)); c1 = t.mix((gp * (q.step(.0, .35) * .16 + .84)).clamp(), ck, t.mul(pl, tn))
    ws = t.noise(t.map(L, (30., 30., 1.5)), 1., 5, .62).step(.50, .66) * t.noise(L, 1.9, 3).step(.38, .60); c1 = t.mix(ws * .62, c1, t.mul(c1, (.46, .43, .40)))          # 빗물이 갈래에서 흘러내린 검은 줄
    tw = t.mix(t.noise(L, 28., 4, .6).step(.35, .7), (.040, .031, .024), (.062, .051, .041)); tw = t.mix(t.voro(L, 260.).step(.22, .10) * .5, tw, (.074, .062, .050)); c = t.mix(big, tw, c1)
    nx, ny, nz = t.xyz(t.nrm()); li = t.noise(L, 7.5, 7, .72, .4).step(.545, .60) * t.noise(L, 1.7, 3).step(.40, .60) * (big * .94 + .06); c = t.mix(li * (f * .5 + .40), c, t.mix(f, (.150, .170, .128), (.250, .262, .215))); ye = t.noise(L, 12., 5, .7).step(.64, .68) * t.noise(L, 2.1, 3).step(.5, .65) * big; c = t.mix(ye * .55, c, (.26, .185, .050))
    up = (nz * .55 + ny * .35 + (t.noise(L, 5.5, 6, .7) - .5) * 2.2 - gp * .18).step(.50, .92) * R.step(.022, .055); c = t.mix(up * .62, c, t.mix(f, (.046, .058, .022), (.098, .110, .052)))          # 굵은 가지 등과 북쪽에 낀 이끼
    z = t.xyz(p)[2]; ms = (t.rng(z, .0, 1.25, 1., 0.) * .8 + ny * .25 + (t.noise(L, 11., 6, .7) - .5) * 2.0 - gp * .25).step(.52, .86); c = t.mix(ms * .8, c, t.mix(f, (.050, .062, .018), (.105, .115, .040))); c = t.mix(t.rng(z + (n - .5) * .3, .0, .22, .55, 0.), c, (.16, .125, .085)); dq = (R * .036).min(.0062)
    return t.done(color=c, rough=(f - .5) * .16 + .82, bump=[(gp * big, dq), (f * .7 + t.noise(L, 240., 3, .7) * .3, .0018), (t.noise(L, 26., 5, .7), .003)], spec=.10)
def lcoord(o, K, L):
    """가지 좌표를 그물 점에 적어 둔다"""
    for n, v in (('bk', K), ('bl', L)): o.data.attributes.new(n, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.astype('f4').ravel())
def leaf_mat(name, tr=.42, dry=0., frost=0.):
    """감잎: 앞은 그림, 뒤(그물 뒷면)는 허옇게 바랜 뒷면. edge = 잎 가장자리"""
    t = M.T(name); u = t.uv(); c = t.tex(C.OWN + '/tree/leaf_c.png', u, ext='EXTEND'); h = t.tex(C.OWN + '/tree/leaf_h.png', u, True, ext='EXTEND'); r = t.math('FRACT', t.orand() * 5.31 + t.attr('rnd')); r2 = t.math('FRACT', r * 7.77); p = t.pos(); bk = t.n('ShaderNodeNewGeometry', out='Backfacing')
    c = t.hsv(c, t.rng(r, 0., 1., .497 if dry else .485, .514, False), t.rng(r2, 0., 1., .80, 1.02, False) * (1. - dry * .16), t.rng(r, 0., 1., .52 if dry else .74, .98 if dry else 1.12, False)); c = c if dry else t.mix(r2 * .50 + .12, c, (.215, .115, .048)); un = t.mix(.62, c, t.mix(r2, (.225, .150, .078), (.175, .140, .078))) if dry else t.mix(.38, c, (.28, .16, .065)); c2 = t.mix(bk, c, un); n = t.noise(p, 30., 5, .7)
    if dry: c2 = t.mix(r2 * .45 + .30, c2, t.mix(t.math('FRACT', r * 3.3), (.150, .108, .068), (.165, .155, .112)))
    if dry: c2 = t.mix(n.step(.55, .8) * .22, c2, (.19, .145, .095))
    if frost: y = t.xyz(p)[1]; w = t.rng(y + (t.noise(p, 1.3, 4) - .5) * .5, -7.5, -7.1, 1., 0.); w = (w + t.rng(y, -1.55, -1.3, 0., 0.)).clamp(); fr = w * (t.attr('edge') * .8 + t.noise(p, 400., 2, .8).step(.45, .75) * .5) * t.xyz(t.nrm())[2].step(.0, .7); c2 = t.mix((fr * frost).clamp(), c2, (.62, .66, .70))
    N = t.bump(h, .0022 if dry else .0016); sh = t.bsdf(color=c2, rough=(n - .5) * .25 + (.72 if dry else .60), nrm=N, spec=.12); return t.end(t.lucent(sh, t.hsv(c, .494, 1.30 if dry else 1.06, .9 if dry else .66), tr, N))
def gam_mat(name='tree_gam', c=(.52, .138, .009), c2=(.57, .160, .011), soft=0., v=0):
    """감 살갗. uv x = 꼭지 0 → 배꼽 1, uv y = 멍(0~1), edge = 새가 쪼은 속살, rnd = 감마다의 빛깔.
    속으로 새어 나온 빛은 셈해 둔 발광으로 넣되, 해가 바로 닿는 쪽에는 더하지 않는다(더하면 허옇게 넘쳐 흰 테가 된다). 해 닿는 쪽 바탕은 노란 주황으로 낮춰 역광 사진처럼 비치게 한다"""
    t = M.T(name); p = t.objco(); r = t.attr('rnd'); r2 = t.math('FRACT', r * 7.31); n = t.noise(p, 14., 5, .6); w, br, _ = t.xyz(t.uv()); e = t.attr('edge')
    k = t.mix(n.step(.3, .7), c, c2); k = t.mix(r.step(.45, 1.) * .62, k, (.46, .058, .008)); k = t.mix(r.step(.32, .0) * .55, k, (.60, .185, .013)); k = t.mix((t.noise(p, 9., 4, .6).step(.45, .8) * .10 * (1. - soft)), k, (.66, .36, .22))
    s = t.noise(t.map(p, (30., 30., 90.)), 1., 5, .75).step(.71, .77) * t.noise(p, 11., 2).step(.50, .60); k = t.mix(s * .7, k, (.05, .022, .012)); br = (br + (t.noise(p, 34., 5, .75) - .5) * 1.5 * br.step(.0, .22)).step(.25, .85); k = t.mix(br * .74, k, t.mix(n, (.030, .013, .008), (.060, .022, .011))); k = t.mix(e.step(.2, .7), k, t.mix(n, (.30, .036, .008), (.55, .13, .02))); nv = (w + r2 * .014).step(.974, .990); k = t.mix(nv * t.rng(r2, 0., 1., .92, .45, False), k, (.035, .016, .008))
    ns = t.n('ShaderNodeVectorMath', {0: t.nrm(), 1: tuple(P.SUN)}, operation='DOT_PRODUCT', out='Value'); lit = ns.step(-.02, .30); k = t.mix(lit, k, t.mul(t.mix(.35, k, (.60, .27, .020)), (.42, .50, .30))); inn = (ns.step(-.42, .06) * 1.55 + ns.step(-1., -.3) * .12 + .20) * (1. - lit * .92)
    ec = t.mix(ns.step(-.35, .10), t.mix(r, (1., .086, .006), (1., .052, .004)), t.mix(r, (1., .195, .012), (1., .118, .008)))
    # 그늘 쪽 바탕은 넷에 하나만 남기고, 그만큼의 하늘빛·마당빛은 셈해서 발광에 더한다. 빛 표본이 모자라 생기던 붉은 점무늬(딸기 같은 결)를 없앤다
    va = lambda a, b, op: t.n('ShaderNodeVectorMath', {0: a, 1: b}, operation=op); nz = t.xyz(t.nrm())[2]; fc = t.n('ShaderNodeLayerWeight', {'Blend': .35}, out='Facing'); am = (1. - lit) * (nz * -.46 + .72) * (1. - w.step(.20, .02) * .50) * (1. - fc * .30) * .110; es = inn * (1. - fc * .42) * (nz * -.34 + .82) * t.rng(r2, 0., 1., .55, 1.15, False) * (1. - e * .5) * (1. - br * .85) * (1. - nv) * (.130 + soft * .032); em = va(va(ec, t.gray(es), 'MULTIPLY'), va(k, t.gray(am), 'MULTIPLY'), 'ADD'); k = t.mul(k, t.gray(lit * .78 + .22))
    return t.done(color=k, rough=(n - .5) * .14 + (.52 - soft * .06) - e * .12, bump=[(t.noise(p, 11., 1, .4), .0016)], sss=0., spec=(1. - lit) * .08, emit=em, estr=1.)
def burst_mat():
    """바닥에 떨어져 물러 터진 감: 껍질은 어둡고 거의 번들거리지 않고, 터진 자리(edge)만 젖어 있다"""
    t = M.T('tree_burst'); p = t.objco(); n = t.noise(p, 40., 5, .65); f = t.noise(p, 260., 3, .7); e = t.attr('edge'); k = t.mix(n.step(.3, .7), (.170, .030, .008), (.270, .066, .012)); k = t.mix(t.noise(p, 22., 4, .7).step(.52, .66) * .75, k, (.045, .017, .009)); k = t.mix(f.step(.55, .75) * .25, k, (.22, .17, .12)); k = t.mix(e.step(.25, .6), k, t.mix(n, (.22, .030, .006), (.36, .085, .012))); return t.done(color=k, rough=.62 + (n - .5) * .2 - e.step(.35, .7) * .28, bump=[(n, .0016), (f, .0005)], spec=.12 + e.step(.35, .7) * .16)
def wood_mat(name, a, b, sc=14., rough=.8):
    """마른 것(꽃받침·마른 대·싸리): 낱개마다 색이 다르다"""
    t = M.T(name); p = t.objco(); n = t.noise(p, sc, 5, .65); r = t.attr('rnd'); return t.done(color=t.mul(t.mix(n.step(.3, .7), a, b), t.gray(t.rng(r, 0., 1., .65, 1.25, False))), rough=rough, bump=(t.noise(p, sc * 9, 4, .7), .0008), spec=.25)
def grass_mat(name, a, b, tip, tr=.3, frost=.35):
    """풀잎: 밑은 a, 위는 b, 끝은 tip. uv v = 밑 0 → 끝 1. 그늘진 데서는 끝에 서리"""
    t = M.T(name); u, v, _ = t.xyz(t.uv()); r = t.attr('rnd'); r1 = t.math('FRACT', r * 3.7 + t.orand()); p = t.pos(); c = t.mix(v.step(.0, .5), a, b); c = t.mix(v.step(.55, 1.) * r1.step(.2, .8), c, tip); c = t.mul(c, t.gray(t.rng(r1, 0., 1., .62, 1.25, False))); y = t.xyz(p)[1]; w = t.rng(y, -7.4, -7.0, 1., 0.); c = t.mix(w * v.step(.25, .9) * (t.noise(p, 300., 2, .8).step(.35, .7)) * frost, c, (.66, .70, .74)); return t.end(t.lucent(t.bsdf(color=c, rough=.62, spec=.3), t.hsv(c, .5, 1.1, 1.4), tr))
# ================================================================ 모양
def hw(v): return .305 * np.clip(np.sin(np.pi * np.clip(v, 0, 1) ** .84), 0, 1) ** .80 * (1 - .30 * C.smooth(v, .68, 1.))
def leaf_geo(L, cell, r, curl=.5, fold=.25, bend=.6, twist=.3, wave=.03, bite=0, nu=9, nv=14, pet=.12, pr=.011):
    """감잎 한 장: 밑동이 원점, +y로 뻗고 +z가 앞면. 돌려주는 것 V, F, UV, edge"""
    v = np.linspace(0, 1, nv); u = np.linspace(-1, 1, nu); w = hw(v) * r.uniform(.84, 1.02); UU, VV = np.meshgrid(u, v); X = UU * w[:, None]; tx = X.copy()
    for _ in range(bite): b0, s, d = r.uniform(.2, .9), r.choice((-1, 1)), r.uniform(.06, .20); m = np.exp(-((VV - b0) / r.uniform(.03, .07)) ** 2) * (UU * s > 0) * np.abs(UU) ** 2; X = X * (1 - m * d * 1.6); tx = X
    ph = r.uniform(0, 6.28, 4); Z = fold * np.abs(X) + wave * np.sin(VV * 11 + ph[0] + (UU > 0) * 1.7) * np.abs(UU) ** 2 + wave * .6 * np.sin(VV * 19 + ph[1]) * np.abs(UU) ** 3 * np.sign(UU); k = curl * (.6 + .8 * VV) * (1 + .4 * np.sin(ph[2])); ang = X * k * 6.; sx = np.where(np.abs(k) > .02, np.sin(ang) / (k * 6. + 1e-9), X); Z = Z + np.where(np.abs(k) > .02, (1 - np.cos(ang)) / (k * 6. + 1e-9), 0); a = twist * (VV - .2); X2, Z2 = sx * np.cos(a) - Z * np.sin(a), sx * np.sin(a) + Z * np.cos(a)
    th = np.cumsum(np.concatenate([[0], np.full(nv - 1, bend / (nv - 1))]) * (1 + .7 * np.sin(v * 5 + ph[3]))); cy = np.concatenate([[0], np.cumsum(np.cos(th[1:]) / (nv - 1))]); cz = np.concatenate([[0], np.cumsum(np.sin(th[1:]) / (nv - 1))]); V = np.stack([X2, cy[:, None] - Z2 * np.sin(th)[:, None], cz[:, None] + Z2 * np.cos(th)[:, None]], 2) * L
    V[..., 1] += pet * L; i, j = divmod(cell, 4); uv = np.stack([(j + np.clip(tx / .68 + .5, .01, .99)) / 4, 1 - (i + 1 - np.clip(VV, .004, .996)) / 4], 2); e = np.maximum(np.abs(UU), C.smooth(VV, .85, 1.)) ** 5; n = nu * nv; F = C._grid_idx(nv, nu)
    # 잎자루
    t = np.linspace(0, 1, 5); pp = np.stack([.01 * np.sin(t * 3), t * pet, .012 * np.sin(t * 2.5)], 1) * L; q = np.array([(1, 0), (-.5, .87), (-.5, -.87)]) * pr * L; pv = pp[:, None] + np.stack([q[:, 0], q[:, 0] * 0, q[:, 1]], 1)[None]; a0 = np.arange(4)[:, None] * 3; b0 = np.arange(3)[None]; pf = np.stack([a0 + b0, a0 + (b0 + 1) % 3, a0 + 3 + (b0 + 1) % 3, a0 + 3 + b0], 2).reshape(-1, 4) + n; puv = np.tile(np.array([[(j + .5) / 4, 1 - (i + 1 - .5) / 4]]), (15, 1)); return np.concatenate([V.reshape(-1, 3), pv.reshape(-1, 3)]), np.concatenate([F, pf]), np.concatenate([uv.reshape(-1, 2), puv]), np.concatenate([e.ravel(), np.zeros(15)])
def gam_geo(s, r, soft=False, peck=False, nu=40, nv=24, f0=None):
    """감 하나: 꼭지가 +z. 납작하고 네모난 듯 둥글다"""
    a = np.linspace(0, 2 * np.pi, nu, endpoint=False); q = np.linspace(0, np.pi, nv); A, Q = np.meshgrid(a, q); f = (r.uniform(.74, .84) if not soft else r.uniform(.82, .92)) if f0 is None else f0; sx = np.sin(Q); R = np.sign(sx) * np.abs(sx) ** .88; Z = np.cos(Q); Z = np.sign(Z) * np.abs(Z) ** 1.06 * f; lob = 1 + r.uniform(.006, .038) * np.cos(4 * A) * np.sin(Q) ** .7 + r.uniform(0, .025) * np.cos(2 * A + r.uniform(0, 6)); R = R * lob; Z = Z - .13 * np.exp(-(Q / .42) ** 2) + .07 * np.exp(-((np.pi - Q) / .26) ** 2) - .020 * np.exp(-((np.pi - Q) / .06) ** 2); gr = np.cos(4 * A) * (.020 * np.exp(-(Q / .7) ** 2) - .022 * np.exp(-((np.pi - Q) / .75) ** 2)); Z = Z + gr
    if soft: R = R * (1 + .10 * C.smooth(Q, 1.2, 2.4)); Z = np.where(Z < 0, Z * 1.10, Z * .92)
    V = np.stack([R * np.cos(A), R * np.sin(A), Z], 2); V = V * (1 + .05 * C.fbm(V * 1.4 + r.random() * 40, 3, 3))[..., None]; e = np.zeros(A.shape)
    if peck:
        d = U(np.array([r.normal() * .3 - .5, 1.0, .25 + r.random() * .3])); w = (U(V) @ d) + C.fbm(V * 5 + 9, 3, 8) * .32; e = C.smooth(w, .74, .82); V = V * (1 - .48 * C.smooth(w, .74, .95) - .06 * e * C.fbm(V * 12, 3, 2))[..., None]
    i = np.arange(nv - 1)[:, None] * nu; j = np.arange(nu)[None]; F = np.stack([i + j, i + nu + j, i + nu + (j + 1) % nu, i + (j + 1) % nu], 2).reshape(-1, 4); return V.reshape(-1, 3) * s / 2, F, e.ravel()
def calyx_geo(s, r, curl=1.):
    """마른 꽃받침 네 잎과 꼭지"""
    V, F, n = [], [], 0
    for k in range(4):
        a = k * np.pi / 2 + r.normal() * .12 + .4; nu, nv = 7, 7; v = np.linspace(0, 1, nv); w = np.array([.20, .30, .36, .36, .30, .18, .03]) * r.uniform(.85, 1.1); L = r.uniform(.56, .80); c = r.uniform(.2, 2.3) * curl; Y = L * np.sin(v * c) / c; Zc = L * (1 - np.cos(v * c)) / c; u = np.linspace(-1, 1, nu); UU, VV = np.meshgrid(u, v); X = UU * w[:, None]; Z = Zc[:, None] + .10 * UU ** 2 * r.uniform(-.6, 1.4) + .03 * np.sin(VV * 9 + UU * 4 + r.uniform(0, 6)); Q = np.stack([X, Y[:, None] + .06 + 0 * X, Z], 2).reshape(-1, 3) @ C.rot(0, 0, math.degrees(a)).T; V.append(Q); F.append(C._grid_idx(nv, nu) + n); n += nu * nv
    return np.concatenate(V) * s / 2 * 1.02, np.concatenate(F)
# ================================================================ 바람
def wind_field(V):
    """세계 자리 → 흔들림 두 결(m). 밑동 0, 바깥 끝 3cm 안팎. 자리에만 따르므로 붙은 것끼리 어긋나지 않는다"""
    V = np.asarray(V, float); d = np.hypot(V[:, 0] - T[0], V[:, 1] - T[1]); w = np.clip((V[:, 2] - 1.5) / 4., 0, 1) ** 1.4 * .7 + np.clip(d / 2.5, 0, 1.2) ** 2 * .8; n = [C.noise3(V * .8 + 7 * i, 90 + i) for i in range(4)]; a = X3([-.72, .62, .0]) * (w * .024 * (.5 + n[0]))[:, None]; a[:, 2] = -w * .010 * n[1]; b = np.stack([w * .013 * (n[2] - .3) * 2, w * .013 * (n[3] - .3) * 2, w * .010 * (n[0] - .5) * 2], 1); return a, b
F0, F1, ST = 400, 1250, 4      # 14~41초만 흔들린다
def gust(f):
    """바람의 세기: 두세 초에 한 번 살짝"""
    t = np.asarray(f) / 30.; e = .32 + .68 * np.clip(np.sin(t * 2.25 + 1.1) * .6 + np.sin(t * .93 + .3) * .55, 0, 1); return e * np.clip((np.asarray(f) - F0) / 40, 0, 1) * np.clip((F1 - np.asarray(f)) / 40, 0, 1)
def sway(o, keys):
    """keys: [(움직인 점, 프레임→값)…]를 모양 열쇠로"""
    if not WIND: return
    o.shape_key_add(name='밑'); V = C.verts(o); f = np.arange(F0, F1 + 1, ST)
    for i, (D, fn) in enumerate(keys): k = o.shape_key_add(name=f'바람{i}'); k.slider_min, k.slider_max = -2., 2.; k.data.foreach_set('co', (V + D * WIND).astype('f4').ravel()); C.key(k, 'value', f, [float(a) for a in fn(f)])
V1 = lambda f: gust(f) * (.55 + .45 * np.sin(f / 30. * 2.9)); V2 = lambda f: gust(f + 9) * np.sin(f / 30. * 4.3 + 1.)
# ================================================================ 감나무
def fat(V, F, R, g=.0011):
    """잔가지를 겉으로 1.1mm 굵게(반지름 3mm 아래만, 7mm부터는 그대로). 저장된 햇가지 지름이 3~4mm라 하늘 앞에서 안 보여 감과 잎이 떠 보였다. 실물 감나무 햇가지는 5~8mm(12-26 07:19)"""
    V = np.asarray(V, float); a, b, c, d = (V[F[:, k]] for k in range(4)); n = np.cross(c - a, d - b); N = np.zeros_like(V); [np.add.at(N, F[:, k], n) for k in range(4)]; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-15
    return N * (g * (1 - C.smooth(np.asarray(R, float), .003, .007)))[:, None]
def nest_out(b, c, S, n=210):
    """까치집 밖으로 삐친 긴 가지. 둥근 윤곽을 깨고 가장자리로 하늘이 비치게 한다(속심은 .66배로 줄이고 겉가지는 넷에 하나를 뺐다, 12-26 08:12: 세 번 잇달아 「공 같다, 속까지 찼다」)"""
    r = np.random.default_rng(31); t = np.linspace(-.5, .5, 6)
    for i in range(n):
        u = U(r.normal(size=3)); p = c + u * S * r.uniform(.70, 1.02); a = U(np.cross(u, r.normal(size=3))); out = r.uniform(.45, 1.1) if i % 3 == 0 else r.uniform(-.15, .35); q = U(a + u * out)
        L = r.uniform(.20, .38) if i % 4 else r.uniform(.40, .66); w = U(np.cross(q, r.normal(size=3))) * L * r.uniform(.02, .13); th = r.uniform(.0013, .0030) if i % 5 else r.uniform(.0035, .0052)
        b.tube(p + u * L * .25 * out + q * (t * L)[:, None] + w * (4 * t * t - .5)[:, None], th * (1 - .45 * (t + .5)), 6, 0, False)
def tree():
    d = np.load(C.OWN + '/tree/tree.npz'); bk = bark_mat(); r = np.random.default_rng(7); G = X3([0, 0, float(gz(X3([T[0]]), X3([T[1]]))[0])])
    b = C.B(1); b.add(d['BV'] + G, d['BF'], d['BU'], d['BR'], d['BQ']); o = b.obj('tree_trunk', [bk], angle=80); lcoord(o, d['BK'], d['BL']); V = C.verts(o); a, c = wind_field(V); sway(o, [(a, V1), (c, V2)])
    b = C.B(2); b.add(d['V'] + G + fat(d['V'], d['F'], d['R']), d['F'], d['U'], d['R'], d['Q']); o = b.obj('tree_twigs', [bk], angle=180); lcoord(o, d['VK'], d['VL']); a, c = wind_field(C.verts(o)); sway(o, [(a, V1), (c, V2)])
    # 톱으로 자른 자리
    S = d['stub'] + G; q = d['stubr'][-1] * .985; n = U(S[-1] - S[-2]); b = C.B(3); k = 40; A = np.linspace(0, 2 * np.pi, k, endpoint=False); fr = C.frame(n)[0]; rg = np.linspace(0, 1, 9)[1:]; Q = [[S[-1] + n * (.004 - .010 * (s > .99) - .003 * (s > .87)) + (fr[:, 1] * math.cos(t) + fr[:, 2] * math.sin(t)) * q * s * (1 + .03 * math.sin(3 * t)) for t in A] for s in rg]; Q = X3(Q); V = np.concatenate([[S[-1] + n * .004], Q.reshape(-1, 3)]); i = np.arange(7)[:, None] * k + 1; j = np.arange(k)[None]; F4 = np.stack([i + j, i + k + j, i + k + (j + 1) % k, i + (j + 1) % k], 2).reshape(-1, 4); F3 = np.stack([0 * j[0], 1 + j[0], 1 + (j[0] + 1) % k], 1); uv = np.concatenate([[(0, 0)], np.stack([np.repeat(rg[:, None], k, 1) * q, np.tile(A, (8, 1)) * .02], 2).reshape(-1, 2)])
    t = M.T('tree_cut'); u, v, _ = t.xyz(t.uv()); p = t.pos(); rn = t.math('SINE', u * 2600. + t.noise(p, 40., 3) * 5.); n1 = t.noise(p, 60., 5, .7); cc = t.mix(rn.step(-.4, .8), (.150, .126, .098), (.185, .156, .122)); cc = t.mix(n1.step(.50, .75) * .5, cc, (.10, .085, .07)); cc = t.mix(u.step(.045, .056), cc, (.11, .092, .075)); b.add(V, [F4, F3], uv); b.obj('tree_cut', [t.done(color=cc, rough=.85, bump=(rn * .4 + n1, .0015))])
    # 감
    sk = [gam_mat(), gam_mat('tree_gam_soft', (.46, .050, .008), (.56, .090, .011), 1.), wood_mat('tree_calyx', (.085, .056, .034), (.150, .106, .062), 60.)]; b = C.B(4); N = len(d['gam']); soft = d['gsoft'] > .84; r0, r = r, np.random.default_rng(70); eye = X3([-.37, -3.97, 1.42]); vis = np.flatnonzero(d['clr'] & ~soft); pk = set(r.choice(vis, 6, False).tolist())          # 까치가 쪼은 것 여섯
    for i in range(N):
        s = d['gs'][i]; c = d['gam'][i] + G; ax = U(d['gax'][i]); top = d['gtop'][i] + G; f = float(d['gf'][i]); KU, KV = (40, 26) if np.linalg.norm(c - eye) < 3. or i in pk else (28, 20); V, F, e = gam_geo(s, r, soft[i], i in pk, KU, KV, f); fr = C.frame(ax)[0]; R = np.stack([fr[:, 1], fr[:, 2], ax], 1) @ C.rot(0, 0, r.uniform(0, 360)); q = np.repeat(np.linspace(0, 1, KV), KU)
        bd = U(r.normal(size=3) - (0, 0, .5)); br = C.smooth(U(V) @ bd, r.uniform(.30, .7), 1.) * (r.random() < .17 or i in pk and r.random() < .6)          # 다섯에 하나는 한쪽이 멍들었다
        b.add(V @ R.T + c, F, np.stack([q, br * np.ones(len(V))], 1), e, r.random(), 1 if soft[i] else 0); V, F = calyx_geo(s, r); V[:, 2] += s * .5 * (f - .13) + .001; b.add(V @ R.T + c, F, V[:, :2], 0., None, 2)
        st = d['gstem'][i] + G; tp = top - ax * .004; m = (tp + st) / 2 + r.normal(size=3) * .0008; b.tube(X3([tp, tp * .4 + m * .6, m * .5 + st * .5, st]), [.0042, .0030, .0029, .0034], 7, 2, False)          # 짧고 굵은 꼭지: 가지 한가운데서 나온다
    r = r0       # 꽃받침만 남은 꼭지(딴 자리)
    I = r.choice(len(d['leafp']), 9, False)
    for i in range(len(d['cap'])): V, F = calyx_geo(.050, r, 1.2); b.add(V @ C.rot(r.uniform(-50, 50), r.uniform(-50, 50), 0).T + d['cap'][i] + G - (0, 0, .004), F, V[:, :2], 0., None, 2)
    for m_ in sk[:2]: m_.cycles.emission_sampling = 'NONE'          # 감을 등불로 세지 않게 한다: 감마다 빛 표본을 나눠 가지면 겉이 딸기처럼 거칠어진다
    o = b.obj('tree_gams', sk, angle=180); a, c = wind_field(C.verts(o)); sway(o, [(a, V1), (c, V2)])
    # 남은 잎: 셋으로 나눠 따로 팔랑인다
    lm = leaf_mat('tree_leaf', .40); b = C.B(5); n = len(d['leafp']); K = [[], [], []]
    for i in range(n):
        L = d['leafL'][i]; V, F, uv, e = leaf_geo(L, int(r.choice(8, p=[.18, .18, .14, .16, .10, .09, .06, .09])), r, r.uniform(.25, 1.3), r.uniform(.1, .5), r.uniform(-.9, 1.1), r.uniform(-.8, .8), .035, int(r.random() < .35), pet=.19, pr=.018); az = r.uniform(0, 360); dn = -r.uniform(48, 88); R = C.rot(0, 0, az) @ C.rot(dn, 0, 0) @ C.rot(0, r.uniform(-40, 40), 0); p = d['leafp'][i] + G; W0 = V @ R.T; b.add(W0 + p, F, uv, e, r.random()); g = i % 3
        W1 = (V @ C.rot(0, r.uniform(16, 34) * r.choice((-1, 1)), 0).T) @ (C.rot(0, 0, r.uniform(6, 16)) @ C.rot(r.uniform(7, 18), 0, 0) @ R).T; [K[j].append((W1 - W0) if j == g else W0 * 0) for j in range(3)]
    o = b.obj('tree_leaves', [lm], angle=180); a, c = wind_field(C.verts(o)); sway(o, [(a, V1), (c, V2)] + [(np.concatenate(K[j]), (lambda f, j=j: gust(f + 11 * j) * np.sin(f / 30. * (6.1 + 1.3 * j) + 2.1 * j) * 1.1)) for j in range(3)])
    HL = int(os.environ.get('HIDE_LEAF', 360))      # 방 안과 툇마루에서 문 너머로 보이는 동안(1~HL번, 감이 화면에 드는 장은 1~89·215~332·446~763이라 333~390에서 바꾼다)은 남은 잎을 숨긴다: 초점이 흐려지면 잔가지가 옅어져 잎만 하늘에 뜬 조각으로 보인다(12-26 처음 보는 눈). 서쪽 벽을 볼 때(나무가 안 보일 때) 다시 켠다
    for f, h in ((0, False), (HL, False), (HL + 1, True)): o.visible_camera = h; o.keyframe_insert('visible_camera', frame=f)          # 그림자는 그대로 두어 150→151번에 방바닥 빛이 튀지 않게
    # 떨어지는 잎
    for i in range(len(d['fx'])):
        V, F, uv, e = leaf_geo(.115 + .012 * i, (1, 0, 3, 5)[i % 4], r, .5 + .2 * i, .2, .5, .3, .03, 1); V = V - X3([0, .045 if i else .045, 0]); b = C.B(60 + i); b.add(V, F, uv, e, .3 + .17 * i); o = b.obj(f'tree_fall{i}', [lm], angle=180); f = np.arange(0, 1386); X = d['fx'][i]; mv = np.flatnonzero(np.abs(np.diff(X[:, 2])) > 1e-6); a, z = mv[0], mv[-1] + 1; f = np.unique(np.concatenate([[0, a], np.arange(a, z + 1, 2), [z]])); X = X.copy(); X[:a + 1] = X[a]
        for k in range(3): C.key(o, 'location', f + 1, X[f, k], k); C.key(o, 'rotation_euler', f + 1, np.radians(d['fr'][i][f, k]), k)
    # 까치집
    b = C.B(6); nf = d['NF']; b.add(d['NV'] + G, nf[np.modf(d['NQ'][nf[:, 0]] * 97.3)[0] > .24], None, d['nR'], d['NQ']); nest_out(b, d['nest'] + G, d['nestS']); o = b.obj('tree_nest', [wood_mat('tree_stick', (.135, .108, .084), (.255, .218, .175), 40.)], angle=180); a, c = wind_field(C.verts(o)); sway(o, [(a, V1), (c, V2)])
    F = d['coreF']; tri = F[:, 2] == F[:, 3]; b = C.B(7); b.add((d['coreV'] - d['nest']) * .66 + d['nest'] + G, [F[~tri], F[tri][:, :3]]); o = b.obj('tree_nest_mud', [M.plain('tree_mud', (.052, .039, .028), .95, bump=.012, sc=45.)]); a, c = wind_field(C.verts(o)); sway(o, [(a, V1), (c, V2)])
    door(d, G, sk, HL)
    pole()
def gam_far():
    """문 너머 9m 밖의 감(지름 10픽셀 안팎). 실물 사진처럼 해 쪽(왼쪽 위)은 노란 주황, 반대쪽과 둘레는 짙은 붉은 주황. 작은 픽셀에서도 둥글어 보이게 명암 차를 크게 둔다"""
    t = M.T('tree_gam_far'); r = t.attr('rnd'); r2 = t.math('FRACT', r * 7.31); ns = t.n('ShaderNodeVectorMath', {0: t.nrm(), 1: tuple(P.SUN)}, operation='DOT_PRODUCT', out='Value'); nz = t.xyz(t.nrm())[2]; fc = t.n('ShaderNodeLayerWeight', {'Blend': .35}, out='Facing')
    a = ns.step(-1., .10); ec = t.mix(a, t.mix(r, (1., .112, .007), (1., .064, .005)), t.mix(r, (1., .330, .022), (1., .215, .013))); es = (a * .80 + .32) * (1. - fc * .50) * (nz * .10 + .95) * t.rng(r2, 0., 1., .86, 1.14, False) * .185
    return t.done(color=t.mul((.24, .115, .008), t.gray(ns.step(-.02, .30) * .82 + .18)), rough=.55, spec=.08, emit=t.n('ShaderNodeVectorMath', {0: ec, 1: t.gray(es)}, operation='MULTIPLY'), estr=1.)
def far_geo(s, r, f, nu=30, nv=20):
    """멀리서 볼 둥근 감: 꼭지가 +z, 조금 납작하고 아주 옅게 네모난 기"""
    a = np.linspace(0, 2 * np.pi, nu, endpoint=False); q = np.linspace(0, np.pi, nv); A, Q = np.meshgrid(a, q); sx = np.abs(np.sin(Q)); R = sx ** .92 * (1 + r.uniform(.004, .018) * np.cos(4 * A) * sx ** .7); Z = np.cos(Q); Z = np.sign(Z) * np.abs(Z) ** 1.04 * f - .07 * np.exp(-(Q / .40) ** 2); V = np.stack([R * np.cos(A), R * np.sin(A), Z], 2); V = V * (1 + .02 * C.fbm(V * 1.2 + r.random() * 40, 3, 3))[..., None]
    i = np.arange(nv - 1)[:, None] * nu; j = np.arange(nu)[None]; F = np.stack([i + j, i + nu + j, i + nu + (j + 1) % nu, i + (j + 1) % nu], 2).reshape(-1, 4); return V.reshape(-1, 3) * s / 2, F
def door(d, G, sk, HL, big=1.38, more=34):
    """문 너머(1~HL번)에서만: 감을 붙은 자리에서 1.38배로, 가는 가지를 2.6mm 더 굵게(감은 반지름 2.1mm가 넘는 가지에만 단다: 더 가는 데 단 것은 처음 보는 눈이 「떠 있다」고 했다), 빈 가지에 감 몇 송이를 더. 9m 밖에서는 지름 6.5cm가 7픽셀이고 잔가지가 반 픽셀도 안 돼, 감이 하늘에 뜬 납작한 조각으로 보였다(12-26 10:56 처음 보는 눈 셋)"""
    import bpy, json
    def once(o, D): V = C.verts(o); o.shape_key_add(name='밑') if o.data.shape_keys is None else None; k = o.shape_key_add(name='문너머'); k.data.foreach_set('co', (V + D).astype('f4').ravel()); C.key(k, 'value', (0, 333, 390), (1., 1., 0.))      # 감나무가 화면 밖인 333~390번에 천천히 되돌린다(한 번에 끄면 문짝 위 가지 그늘이 튄다)
    o = bpy.data.objects['tree_twigs']; V = d['V'] + G + fat(d['V'], d['F'], d['R']); assert len(V) == len(C.verts(o)) and np.abs(C.verts(o) - V).max() < 1e-3, '잔가지 점 차례'; twg = o; thick = fat(d['V'], d['F'], d['R'], .0026)
    o = bpy.data.objects['tree_gams']; V = C.verts(o); g = d['gam'] + G; st = d['gstem'] + G; I = np.concatenate([np.linalg.norm(v[:, None] - g[None], axis=2).argmin(1) for v in np.array_split(V, 60)]); D = (V - st[I]) * (big - 1); D[np.linalg.norm(V - g[I], axis=1) > .085] = 0; once(o, D)
    # 12-26 13:20 문 너머에서는 감을 통째로 바꿔 단다. 처음 보는 눈이 두 번 잇달아 「녹은 덩어리, 찢긴 조각, 떠 있다」고 했다: 둘셋이 겹쳐 한 덩이가 되고, 위로 뻗은 검은 꽃받침이 윤곽을 뾰족하게 자르고, 하늘에 녹는 가는 가지에 달려서였다
    # → 하늘 앞에서도 검게 보이는 굵은 가지에만, 서로 떨어뜨려 하나씩(일곱에 하나는 둘이 나란히), 둥글고 납작한 꽃받침으로, 해 쪽과 그늘 쪽 명암을 또렷이
    o.visible_camera = False
    for f, h in ((0, False), (HL, False), (HL + 1, True)): o.visible_camera = h; o.keyframe_insert('visible_camera', frame=f)
    r = np.random.default_rng(1226); FR = json.load(open(C.ROOT + '/camera.json'))['frames']; fl = 675 / math.tan(math.radians(36))
    def cam_(n):
        q = FR[n - 1]['q']; w, x, y, z = q; M_ = X3([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]]); c0 = X3(FR[n - 1]['p'])
        def px(p): c = (np.atleast_2d(p) - c0) @ M_; z_ = np.minimum(c[:, 2], -.1); return np.stack([540 + fl * c[:, 0] / -z_, 675 - fl * c[:, 1] / -z_], 1), -z_
        return px
    PX = [cam_(n) for n in (1, 40, 80, 250, 290, 325)]; VV = d['V']; R_ = np.asarray(d['R'], float); N = fat(VV, d['F'], R_ * 0, 1.); I = np.flatnonzero((R_ > .0033) & (R_ < .0085) & (VV[:, 2] + G[2] > 1.9)); I = r.permutation(I)[:9000]; P0 = VV[I] - N[I] * R_[I][:, None] + G; RR = R_[I]
    UV = [px(P0) for px in PX]; put = []; cnt = 0; dn = C.fbm(P0 * 1.15 + 3.7, 2, 5)          # 많이 달린 가지와 빈 가지
    for i in range(len(P0)):
        if cnt >= 104: break
        if r.random() > C.smooth(dn[i], -.20, .22) * .96 + .04: continue
        if put and np.linalg.norm(X3([q[0] for q in put]) - P0[i], axis=1).min() < .175: continue
        bad = False
        for (u, z_), px in zip(UV, PX):
            if not (0 < u[i, 0] < 1080 and 0 < u[i, 1] < 1350): continue
            w = np.array([UV_[0][j] for UV_, j in ((UVk, q[2]) for UVk in [(u, z_)] for q in put)]) if put else np.zeros((0, 2))
            if len(w) and np.linalg.norm(w - u[i], axis=1).min() < fl * .125 / z_[i]: bad = True; break
        if bad: continue
        two = r.random() < .20; put.append((P0[i], RR[i], i, two)); cnt += 1 + two
    Q0 = X3([q[0] for q in put]) - G; dq = np.concatenate([np.linalg.norm(v[:, None] - Q0[None], axis=2).min(1) for v in np.array_split(VV, 40)]); wq = np.clip(1.15 - dq / .50, 0, 1); once(twg, thick + N * (.0036 * wq * (1 - C.smooth(R_, .004, .011)))[:, None])          # 감이 달린 가지는 둘레 50cm까지 3.6mm 더 굵게: 초점이 흐려지면 가는 가지가 하늘빛에 묻혀 감이 떠 보인다
    b = C.B(41); far = gam_far(); cal = wood_mat('tree_calyx_far', (.150, .112, .070), (.215, .165, .105), 60.); nf = 0
    for p0, rr, i, two in put:
        sd = r.choice((-1, 1))
        for k in range(1 + two):
            s = r.uniform(.054, .077) * big; f = float(r.uniform(.84, .96)); off = X3([sd * (k - .5) * s * 1.06, r.normal() * .012, 0]) if two else X3([r.normal() * .006, r.normal() * .006, 0]); ax = U(X3([0, 0, 1.]) - off * 2.2 + r.normal(size=3) * .07); top = p0 + off * .92 - (0, 0, rr + .0085 + (.010 if two else 0.) + k * r.uniform(0, .012)); c = top - ax * s * .5 * f
            V, F = far_geo(s, r, f); fr = C.frame(ax)[0]; R = np.stack([fr[:, 1], fr[:, 2], ax], 1) @ C.rot(0, 0, r.uniform(0, 360)); b.add(V @ R.T + c, F, None, 0., r.random(), 0)
            V, F = calyx_geo(s * .66, r, .45); V[:, 2] = V[:, 2] * .45 + s * .5 * (f - .085); b.add(V @ R.T + c, F, V[:, :2], 0., None, 1); b.tube(X3([c + ax * s * .5 * (f - .10), top * .6 + p0 * .4, p0]), [.0046, .0038, .0040], 7, 1, False); nf += 1
    far.cycles.emission_sampling = 'NONE'; o = b.obj('tree_gams_door', [far, cal], angle=180); o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False; a, c = wind_field(C.verts(o)); sway(o, [(a, V1), (c, V2)])
    for f, h in ((0, False), (HL, False), (HL + 1, True)): o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
    print('문 너머 감', nf, '자리', len(put), '첫 장 문 안에 든 것', int(sum(105 < PX[0](q[0])[0][0, 0] < 560 and 50 < PX[0](q[0])[0][0, 1] < 330 for q in put)))
def pole():
    """감 따는 장대: 대나무 끝에 철사 고리와 그물 주머니. 굵은 가지(높이 2.5m)에 기대 옆으로 13도 기운다(12-26 07:17, 전에는 가지에서 4~6cm 떨어져 곧게 서 있었음)"""
    B = X3([[-.866, -.5, 0], [.5, -.866, 0], [0, 0, 1.]]); w = lambda p: X3([*T, 0.]) + X3(p, float) @ B; p0 = X3([-.205, -7.534, 0.]); p0[2] = gz(p0[0], p0[1]) + .005; p1 = X3([.579, -7.169, 3.705]); b = C.B(8); L = np.linalg.norm(p1 - p0); s = [0.]
    while s[-1] < L: s.append(s[-1] + .19 + .012 * len(s) + .02 * b.r.random())
    s = X3(s[:-1] + [L]); P_, R_ = [], []
    for i in range(len(s)):
        q = s[i] / L; r0 = .0175 - .0085 * q
        for ds, k in ((-.012, 1.), (-.004, 1.07), (0, 1.0), (.004, 1.06), (.012, 1.)):
            x = min(max(s[i] + ds, 0), L); P_.append(x); R_.append(r0 * k)
    P_ = X3(P_); o = np.argsort(P_, kind='stable'); P_ = P_[o] + np.arange(len(P_)) * 1e-6; R_ = X3(R_)[o]; t = P_ / L; Q = p0 + (p1 - p0) * t[:, None]; Q[:, 0] += .010 * np.sin(t * 4.654); b.tube(Q, R_, 12, 0)
    t = M.T('tree_bamboo'); u, v, _ = t.xyz(t.uv()); p = t.pos(); n = t.noise(p, 12., 5, .6); c = t.mix(n.step(.3, .7), (.33, .25, .115), (.24, .165, .075)); c = t.mix(t.noise(t.vec(u * 3., v * 260., 0.), 1., 4, .6).step(.45, .7) * .5, c, (.17, .115, .055)); c = t.mix(t.noise(p, 40., 4, .7).step(.62, .78) * .3, c, (.10, .07, .045)); bm = t.done(color=c, rough=(n - .5) * .3 + .62, bump=(n, .0006))
    d = U(p1 - p0); f = C.frame(d)[0]; c = p1 + d * .10 + f[:, 1] * .02; A = np.linspace(0, 2 * np.pi, 41); ax1, ax2 = U(d + X3([0, 0, -.2])), f[:, 1]; ring = c + (ax1 * np.cos(A)[:, None] * .105 + ax2 * np.sin(A)[:, None] * .085); b.tube(ring, .0024, 6, 1, False); b.tube(X3([p1 - d * .14 + f[:, 2] * .012, p1 + f[:, 2] * .008, ring[20]]), .0022, 6, 1); b.tube(X3([p1 - d * .10 - f[:, 2] * .012, p1 - f[:, 2] * .008, ring[20]]), .0022, 6, 1)
    for i in range(7): a = np.linspace(0, 6.28, 9); b.tube(p1 - d * (.02 + .012 * i) + (f[:, 1] * np.cos(a)[:, None] + f[:, 2] * np.sin(a)[:, None]) * .0125, .0016, 4, 2, False)
    m, K = 30, 15; a = np.arange(m) * 2 * np.pi / m; h = np.linspace(0, 1, K); rr = np.interp(h, (0, .25, .7, .92, 1.), (1., .94, .80, .5, .16)); cen = c + np.outer(h, X3([.02, -.01, -.27])); 
    def pt(i, j): q = a[i % m] + .5 * (j % 2) * 2 * np.pi / m; return cen[j] + (ax1 * math.cos(q) * .105 + ax2 * math.sin(q) * .085) * rr[j] + X3([.006 * math.sin(3 * q + j * .7), .006 * math.cos(2 * q + j), 0]) * h[j]
    for j in range(K - 1):
        for i in range(m): q = pt(i, j); b.tube(X3([q, pt(i, j + 1)]), .00085, 3, 2, False); b.tube(X3([q, pt(i - 1 + 2 * (j % 2), j + 1)]), .00085, 3, 2, False)
    b.obj('tree_pole', [bm, M.metal('tree_wire', (.20, .18, .16), .55), M.plain('tree_net', (.05, .16, .30), .6, dus=.0)])
# ================================================================ 낙엽
def litter():
    r = np.random.default_rng(12); gm = leaf_mat('tree_litter', .10, 1., .75); pr = []; cells = [8, 9, 10, 11, 12, 8, 14, 10, 8, 5, 10, 14, 7, 8, 4, 11, 9, 13, 5, 10]
    for i, c in enumerate(cells):
        big = i % 4 == 3; V, F, uv, e = leaf_geo(1., c, r, r.uniform(.12, .55) * r.choice((-1, 1, 1)) if not big else r.uniform(1.0, 2.0), r.uniform(-.10, .20), r.uniform(-.5, .5) if not big else r.uniform(.5, 1.4), r.uniform(-.40, .40), .026, int(r.random() < .3), 11, 15); V = V - X3([0, .6, 0])
        if i % 3 == 2: V = V * (-1, 1, -1)           # 뒤집힌 잎
        a = np.linalg.lstsq(np.c_[V[:, :2], np.ones(len(V))], V[:, 2], rcond=None)[0]; V[:, 2] -= V[:, :2] @ a[:2]; h_ = np.ptp(np.quantile(V[:, 2], (.03, .97))); V[:, 2] *= min(1., (.18 if big else (.075, .10, .13)[i % 3]) / h_); V[:, 2] -= np.quantile(V[:, 2], .10); V[:, 2] = np.where(V[:, 2] < 0, V[:, 2] * .25, V[:, 2]); b = C.B(100 + i); b.add(V, F, uv, e, i / 20); pr.append(b.obj(f'tree_lt{i}', [gm], angle=180))
    x0, x1, y0, y1 = P.YARD; n = 90000; x, y = r.uniform(x0 + .04, x1 - .04, n), r.uniform(y0 + .04, -.84, n); d = np.hypot(x - T[0], (y - T[1])); fb = C.fbm(np.stack([x * .9, y * .9, x * 0], 1), 4, 8); fb2 = C.fbm(np.stack([x * 3, y * 3, x * 0], 1), 3, 9); ed = lambda q, w: np.exp(-np.maximum(q, 0) / w)
    jx0, jx1, jy0, jy1, _ = P.JANG; ja = np.maximum(np.maximum(jx0 - x, x - jx1), np.maximum(jy0 - y, y - jy1)); w = .0030 + .16 * np.exp(-(d / 1.05) ** 2) + .026 * np.exp(-(d / 2.4) ** 2) + .15 * ed(y - y0, .16) + .10 * ed(x - x0, .14) + .11 * ed(x1 - x, .20) + .10 * ed(-.82 - y, .10) * (x > .2) + .05 * ed(-.82 - y, .08) + .10 * ed(np.maximum(ja, 0), .10) * (ja > 0) + .22 * ed(np.hypot(x - x0, y + 1.0), .55) + .16 * ed(np.hypot(x - x1, y - y0), .8); w = w * np.clip(.35 + 3.2 * (fb + .18) + 2. * fb2, .03, 2.2)
    path = X3([(-1.2, -.3), (-1.1, -1.35), (-.95, -2.1), (-.7, -3.05), (-.4, -3.9), (-1.45, -4.35), (-2.45, -4.75), (-3.6, -5.45), (-2.7, -5.93), (-3.35, -4.45), (-4.05, -2.85), (-4.6, -1.2), (-4.7, -.3)]); dp = np.full(n, 9.)
    for a, c in zip(path[:-1], path[1:]): v = c - a; t = np.clip(((x - a[0]) * v[0] + (y - a[1]) * v[1]) / (v @ v), 0, 1); dp = np.minimum(dp, np.hypot(x - a[0] - v[0] * t, y - a[1] - v[1] * t))
    dk = P.DECK; tp = P.TAP; w = w * np.where(dp < .4, .25, 1.) * np.where((ja < .02), 0., 1.) * np.where((x > tp[0]) & (x < tp[1]) & (y > tp[2]) & (y < tp[3]), .15, 1.) * np.where((x > 3.4) & (y < -7.6), .12, 1.) * np.where((x > P.GATE[0] - .1) & (x < P.GATE[1] + .1) & (y < y0 + .5), .4, 1.); w = w * 800. / w.sum(); I = np.flatnonzero(r.random(n) < w); q = np.stack([x[I], y[I], gz(x[I], y[I]) + .0012 + .004 * r.random(len(I)) ** 4], 1); m = len(I); L = r.uniform(.080, .138, m); tl = 1.6 + 3.5 * (r.random(m) < .2); C.scatter('tree_litter', pr, q, np.stack([r.normal(size=m) * tl, r.normal(size=m) * tl, r.uniform(0, 360, m)], 1), L, seed=3)
    # 쓸다 만 더미
    k = 420; a = r.uniform(0, 6.28, k); R = .60 * np.sqrt(r.random(k)) * (1 + .2 * np.sin(a * 3)); lx, ly = R * np.cos(a) * 1.15, R * np.sin(a) * .85; H = lambda u: .205 * np.clip(1 - (u / .64) ** 1.5, 0, 1); h = H(R) * r.random(k) ** .30; h[r.random(k) < .5] = -1; h = np.where(h < 0, H(R), h); s = np.degrees(np.arctan(.30 * np.clip(R / .4, 0, 1.2))); px, py = 2.6 + lx, -7.4 + ly; az = r.uniform(0, 360, k); tx, ty = r.normal(size=k) * 20 + s * np.sin(a) * -1, r.normal(size=k) * 20 + s * np.cos(a); C.scatter('tree_pile', pr, np.stack([px, py, gz(px, py) + .006 + h], 1), np.stack([tx, ty, az], 1), r.uniform(.080, .135, k), seed=5); k = 60; a = r.uniform(-2.6, .4, k); R = .62 + r.exponential(.28, k); px, py = 2.6 + R * np.cos(a), -7.4 + R * np.sin(a) * .8; C.scatter('tree_pile2', pr, np.stack([px, py, gz(px, py) + .004], 1), np.stack([r.normal(size=k) * 4, r.normal(size=k) * 4, r.uniform(0, 360, k)], 1), r.uniform(.080, .135, k), seed=6)
    # 떨어진 가지와 꽃받침
    st = wood_mat('tree_fallen', (.095, .070, .050), (.175, .145, .112), 50.); tw = []
    for i in range(4):
        b = C.B(130 + i); z = [X3([0, 0, .015])]; d_ = X3([1., 0, 0])
        for j in range(7): d_ = U(d_ + X3([0, (-1) ** j * r.uniform(.1, .35), r.normal() * .05])); z.append(z[-1] + d_ * .15)
        z = X3(z); b.tube(z, np.linspace(.016, .007, 8), 5, 0)
        for j in (2, 4, 5): e = U(d_ + X3([0, (-1) ** j * r.uniform(.6, 1.1), .1])); b.tube(X3([z[j], z[j] + e * .13, z[j] + e * .25 + (0, 0, -.01)]), [.009, .007, .004], 4, 0)
        tw.append(b.obj(f'tree_tw{i}', [st]))
    k = 70; a = r.uniform(0, 6.28, k); R = 2.3 * r.random(k) ** .7; px, py = T[0] + R * np.cos(a), T[1] + R * np.sin(a); C.scatter('tree_twigfall', tw, np.stack([px, py, gz(px, py)], 1), None, r.uniform(.05, .30, k), seed=7)
    # 터진 홍시
    b = C.B(140); mt = [burst_mat(), wood_mat('tree_calyx2', (.12, .08, .05), (.21, .155, .095), 60.)]; t = M.T('tree_juice'); p = t.pos(); e = t.attr('edge'); n = t.noise(p, 30., 5, .7); al = (1. - e + (n - .5) * .8).step(.25, .55); mt.append(t.done(color=t.mix(n, (.060, .020, .009), (.120, .038, .014)), rough=.60, spec=.10, alpha=al * .70, bump=(n, .0012)))
    for i, (px, py) in enumerate(((.62, -5.75), (1.95, -6.05), (.35, -6.7), (1.5, -5.35), (2.0, -7.0))):
        s = .072; V, F, e = gam_geo(s, r, True, False, 56, 36); sq = r.uniform(.46, .62); V = V * (1.22, 1.12, sq); V = V * (1 + .16 * C.fbm(V * 26 + i * 9, 3, 4))[:, None]; g_ = U(X3([r.normal(), r.normal(), .9])); sd = np.abs(U(V) @ U(np.cross(g_, r.normal(size=3))) + .16 * C.fbm(V * 45 + i * 3, 3, 6)); fr_ = (U(V) @ g_ > .25); e = C.smooth(.17 - sd, 0, .10) * fr_; V = V * (1 - .22 * e)[:, None]; lo_ = V[:, 2].min() * .62; V[:, 2] = np.maximum(V[:, 2], lo_) - lo_; z = float(gz(px, py)) - .001; R = C.rot(0, 0, r.uniform(0, 360)); b.add(V @ R.T + (px, py, z), F, V[:, :2], e, r.random(), 0); top_ = V[:, 2].max(); V, F = calyx_geo(s, r, .6); b.add(V @ (C.rot(r.uniform(-14, 14), r.uniform(-14, 14), 0)).T + (px, py, z + top_ - .004), F, V[:, :2], 0., None, 1); A = np.linspace(0, 2 * np.pi, 33); q = np.linspace(0, 1, 6); RR = np.outer(q, .072 * (1 + .30 * np.sin(A * 2 + i) + .2 * np.sin(A * 3 + 2 * i))); G = np.stack([px + RR * np.cos(A), py + RR * np.sin(A), RR * 0], 2); G[..., 2] = gz(G[..., 0], G[..., 1]) + .0022; b.grid(G, mat=2, edge=np.repeat(q[:, None], 33, 1), rnd=.5)
    b.obj('tree_hongsi', mt, angle=180)
def broom():
    """싸리비: 더미에 걸쳐 눕혀 둠"""
    b = C.B(150); r = b.r; p0, p1 = X3([3.42, -6.72, .03]), X3([2.72, -7.22, .20]); d = U(p1 - p0); f = C.frame(d)[0]
    for i in range(13): a = r.uniform(0, 6.28); o = (f[:, 1] * math.cos(a) + f[:, 2] * math.sin(a)) * r.uniform(.002, .014); b.tube(X3([p0 + o * .9 + d * r.uniform(-.03, .03), (p0 + p1) / 2 + o, p1 + o * 1.2]), [.0045, .005, .0045], 5, 0)
    for i in range(170):
        a = r.uniform(0, 6.28); q = r.random() ** .5; o = f[:, 1] * math.cos(a) + f[:, 2] * math.sin(a) * .7; s = p1 - d * r.uniform(.0, .16) + o * .016 * q; L = r.uniform(.42, .66); e = s + d * L + o * q * .17 + X3([0, 0, -.09 * L]) ; m = s + d * L * .5 + o * q * .055 + r.normal(size=3) * .006; e[2] = max(e[2], .02); b.tube(X3([s, m, m * .45 + e * .55 + r.normal(size=3) * .008, e]), [.0024, .0018, .0013, .0007], 4, 0, False)
    for s, c in ((.10, 1), (.16, 1), (-.02, 1), (-.32, 1), (-.36, 1)): A = np.linspace(0, 6.28 * 3, 40); rr = .019 if s < .05 else .023; b.tube(p1 + d * (s * .5) + (f[:, 1] * np.cos(A)[:, None] + f[:, 2] * np.sin(A)[:, None]) * rr + d * (A[:, None] * .0008), .0016, 4, c, False)
    b.obj('tree_broom', [wood_mat('tree_ssari', (.165, .095, .055), (.27, .18, .11), 30.), M.plain('tree_string', (.05, .22, .33), .6)], angle=180)
# ================================================================ 풀
def blades(b, n, r, L=(.10, .26), w=.0035, spread=.035, lean=(.1, .9), mat=0, seg=6):
    """풀포기 하나: 휘어 처지는 잎 n장"""
    a = r.uniform(0, 6.28, n); l = r.uniform(*L, n); th = r.uniform(*lean, n); k = r.uniform(.4, 1.9, n); t = np.linspace(0, 1, seg); an = th[:, None] + k[:, None] * t[None] ** 1.5; dr = np.concatenate([np.zeros((n, 1)), np.cumsum((np.sin(an[:, 1:]) + np.sin(an[:, :-1])) / 2, 1)], 1) / (seg - 1) * l[:, None]; dz = np.concatenate([np.zeros((n, 1)), np.cumsum((np.cos(an[:, 1:]) + np.cos(an[:, :-1])) / 2, 1)], 1) / (seg - 1) * l[:, None]; bx = r.normal(size=(n, 2)) * spread * .5; c = np.stack([bx[:, :1] + np.cos(a)[:, None] * dr, bx[:, 1:] + np.sin(a)[:, None] * dr, np.maximum(dz, .003)], 2); W = w * r.uniform(.6, 1.3, n)[:, None] * (1 - t[None] ** 2 * .92); tw = a[:, None] + np.pi / 2 + r.uniform(-.8, .8, n)[:, None] * t; s = np.stack([np.cos(tw) * W, np.sin(tw) * W, W * 0], 2); V = np.stack([c - s, c + s], 2).reshape(-1, 3); uv = np.stack([np.tile([0., 1.], n * seg), np.tile(np.repeat(t, 2), n)], 1); i = (np.arange(n)[:, None] * seg * 2 + np.arange(seg - 1)[None] * 2).reshape(-1, 1); b.add(V, np.concatenate([i, i + 1, i + 3, i + 2], 1), uv, 0., np.repeat(r.random(n), seg * 2), mat)
def rosette(b, r, n=13, L=.07, lob=.4, mat=0):
    """땅에 붙은 냉이·민들레 잎"""
    for i in range(n):
        a = i * 2.4 + r.normal() * .2; l = L * r.uniform(.55, 1.1); t = np.linspace(0, 1, 15); w = l * .17 * np.sin(np.pi * t ** 1.5) ** .6 * (1 - lob * (np.sin(t * 34 + r.uniform(0, 6)) > .1)) + .0012; z = .006 + l * (.30 * np.sin(t * 2.2) * r.uniform(.3, 1.1)) * (1 - t * .4); x = l * t; V = np.stack([np.stack([x, -w, z + w * .3], 1), np.stack([x, w * 0, z], 1), np.stack([x, w, z + w * .3], 1)], 1) @ C.rot(0, 0, math.degrees(a)).T; b.add(V.reshape(-1, 3), C._grid_idx(15, 3), np.stack([np.tile([0, .5, 1], 15), np.repeat(t, 3)], 1), 0., r.random(), mat)
def grass():
    r = np.random.default_rng(22); dry = grass_mat('tree_drygrass', (.18, .125, .060), (.42, .315, .160), (.50, .40, .24)); gr = grass_mat('tree_weed', (.060, .066, .024), (.062, .080, .026), (.13, .065, .038), .25, .5); pr = []
    for i in range(7): b = C.B(200 + i); blades(b, (34, 60, 22, 80, 45, 26, 50)[i], r, ((.05, .13), (.10, .24), (.04, .09), (.12, .32), (.07, .16), (.14, .36), (.05, .12))[i], .0028, (.03, .05, .02, .07, .04, .03, .06)[i], ((.1, .9), (.05, .7), (.3, 1.2), (.1, 1.0), (.5, 1.3), (0., .5), (.2, 1.2))[i]); i == 1 and blades(b, 8, r, (.04, .10), .003, .04, (.2, .8), 1); pr.append(b.obj(f'tree_tuft{i}', [dry, gr], angle=180))
    ro = []
    for i in range(4): b = C.B(210 + i); rosette(b, r, (13, 10, 16, 9)[i], (.060, .085, .05, .10)[i], (.45, .30, .55, .35)[i]); ro.append(b.obj(f'tree_ros{i}', [gr], angle=180))
    x0, x1, y0, y1 = P.YARD; Q, R, K = [], [], []
    def put(x, y, s, k): Q.append((x, y)); R.append(s); K.append(k)
    def line(n, fx, fy, sm=(.5, 1.2), jit=.04):
        c = r.random(max(3, n // 5))
        for _ in range(n): u = np.clip(c[r.integers(len(c))] + r.normal() * .03, .01, .99); put(fx(u) + r.normal() * jit, fy(u) + abs(r.normal()) * jit * .5, r.uniform(*sm), int(r.integers(7)))
    line(46, lambda u: -1. + u * 7.9, lambda u: y0 + .05); line(30, lambda u: x0 + .06, lambda u: -10. + u * 8.6, jit=.03); line(20, lambda u: x0 + .1 + u * 3.3, lambda u: y0 + .24); line(50, lambda u: x1 - .10 - .25 * r.random(), lambda u: -10. + u * 8.6, (.6, 1.5), .06); line(16, lambda u: .4 + u * 5.4, lambda u: -.86, (.3, .7), .015)
    try:
        import mod_yard, yard_shape as S       # 시멘트 금을 따라
        for k in ('v1', 'v2', 'v3', 'v4'): a, lo, hi = S.VX[k]; [put(float(S.seam(k, y)), y, r.uniform(.25, .6), int(r.integers(3))) for y in r.uniform(lo, hi, 12)]
        for k in ('h1', 'h2'): a, lo, hi = S.HY[k]; [put(x, float(S.seam(k, x)), r.uniform(.25, .55), int(r.integers(3))) for x in r.uniform(lo, hi, 14)]
        x, y = r.uniform(x0, x1, 9000), r.uniform(y0, -1, 9000); s = S.soil(x, y); I = np.flatnonzero((s > .03) & (r.random(9000) < .16))[:170]
    except Exception: x, y = r.uniform(5.8, x1, 60), r.uniform(y0, -1, 60); I = np.arange(60)
    I = [i for i in I if not (3.3 < x[i] < 6.9 and y[i] < -7.5) and math.hypot(x[i] - T[0], y[i] - T[1]) > .32]; [put(x[i], y[i], r.uniform(.4, 1.1), int(r.integers(7))) for i in I[::2]]; Q = X3(Q); keep = np.ones(len(Q), bool); path = ((-1.2, -.3), (-.95, -2.1), (-.4, -3.9), (-1.45, -4.35), (-3.6, -5.45), (-2.7, -5.93), (-4.05, -2.85), (-4.7, -.3))
    for a, c in zip(path[:-1], path[1:]): a, c = X3(a), X3(c); v = c - a; t = np.clip(((Q - a) @ v) / (v @ v), 0, 1); keep &= (np.linalg.norm(Q - a - v * t[:, None], axis=1) > .33) | (X3(R) < .45)
    keep &= ~((Q[:, 0] > P.GATE[0] - .1) & (Q[:, 0] < P.GATE[1] + .1) & (Q[:, 1] < y0 + .4)); Q, R, K = Q[keep], X3(R)[keep], X3(K)[keep]; n = len(Q); C.scatter('tree_grass', pr, np.c_[Q, gz(Q[:, 0], Q[:, 1]) - .002], np.stack([r.normal(size=n) * 6, r.normal(size=n) * 6, r.uniform(0, 360, n)], 1), R, K, seed=8)
    J = r.choice(len(I), min(46, len(I)), False); a = X3([(x[I[j]], y[I[j]]) for j in J]); e = X3([(r.uniform(x0 + .15, x1), y0 + r.uniform(.05, .35)) for _ in range(22)]); a = np.concatenate([a, e]); C.scatter('tree_rosette', ro, np.c_[a, gz(a[:, 0], a[:, 1])], None, r.uniform(.6, 1.35, len(a)), seed=9)
# ================================================================ 텃밭
def garden():
    x0, x1, y0, y1 = 3.5, 6.72, -9.98, -7.68; r = np.random.default_rng(31); so = M.pbr('tree_soil', 'brown_mud_dry', 1.1, 'world', val=.62, sat=.95, bump=.012, spots=.25); rid = (-8.05, -8.82, -9.58)
    def Hf(X, Y): h = sum(np.exp(-((Y - q) / .21) ** 2) for q in rid) * .125; e = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y)); return (h + .045 + C.fbm(np.stack([X * 3, Y * 3, X * 0], -1), 4, 3) * .07 + C.fbm(np.stack([X * 14, Y * 14, X * 0], -1), 3, 5) * .035) * C.smooth(e, 0, .14) - .012
    b = C.B(300); b.sheet(x0, x1, y0, y1, 0., .028, Hf); b.obj('tree_bed', [so], angle=180); z = lambda x, y: float(Hf(np.array([x]), np.array([y]))[0])
    b = C.B(301); k = 42
    for i in range(k): u = i / k * (x1 - x0 + y1 - y0); (px, py) = (x0 + u, y1 + r.normal() * .015) if u < x1 - x0 else (x0 - .01 + r.normal() * .015, y1 - (u - x1 + x0)); s = r.uniform(.030, .095); az = 0 if u < x1 - x0 else 90; w = r.random(); (w < .42 and i % 2 == 0) and b.box((px, py, .020 + r.normal() * .006), (.19 * r.choice((1, 1, .55)), .09, .057), R=C.rot(r.normal() * 7, r.normal() * 6, az + r.normal() * 9), bev=.006, mat=1) or (.42 < w < .80) and b.blob((px + r.normal() * .03, py + r.normal() * .03, s * .08), (s * 1.3, s * r.uniform(.6, .95), s * r.uniform(.45, .75)), 2, .34, 1.7, R=C.rot(0, 0, r.uniform(0, 180)))
    b.jit(.004, 9.); b.obj('tree_bedstone', [M.pbr('tree_stone', 'rock_boulder_dry', .5, 'world', val=.45, sat=.8, bump=.006, moss=((.07, .08, .03), .5), grim=(-.01, .05, (.09, .065, .04), .8)), M.pbr('tree_brick', 'dirty_concrete', .5, 'world', tint=(1.25, .58, .38), val=.62, bump=.004, grim=(-.01, .06, (.09, .065, .04), .7), moss=((.07, .08, .03), .5))])
    # 검은 비닐 멀칭: 가운데 두둑에 찢긴 채
    b = C.B(302)
    for a, c in ((3.72, 4.95), (5.35, 6.35)):
        X, V = np.meshgrid(np.arange(a, c, .022), np.linspace(-.31, .31, 30)); w = .10 * C.fbm(np.stack([X * 4, V * 0 + a, V * 0], 2), 3, 3); Y = rid[1] + V * (1 + w * 2); Z = Hf(X, Y) + .010 + .016 * np.abs(C.fbm(np.stack([X * 6, V * 22, V * 0], 2), 3, 4)) + .05 * np.clip(np.abs(V) - .27, 0, 1) * 6 * np.maximum(0, C.fbm(np.stack([X * 7, V * 0, V * 0], 2), 3, 6)); f = C._grid_idx(*X.shape); cen = np.stack([X, Y, Z], 2).reshape(-1, 3)[f].mean(1); hole = np.zeros(len(f), bool)
        for h in np.arange(a + .2, c, .30): hole |= np.hypot(cen[:, 0] - h, cen[:, 1] - rid[1]) < .055 + .03 * C.fbm(cen * 20, 2, 7)
        hole |= C.fbm(cen * (3.5, 5, 0) + 5, 4, 8) > .20; b.add(np.stack([X, Y, Z], 2).reshape(-1, 3), f[~hole], np.stack([X, Y], 2).reshape(-1, 2))
    b.obj('tree_mulch', [M.plain('tree_vinyl', (.018, .018, .020), .30, dus=.35, bump=.0015, sc=60.)], angle=180)
    # 배추: 뽑고 남은 다섯 포기
    t = M.T('tree_baechu'); u, v, _ = t.xyz(t.uv()); p = t.pos(); n = t.noise(p, 30., 5, .65); rb = (1. - (u - .5).max((u - .5) * -1.) * 2.); c = t.mix(v.step(.1, .75), (.46, .50, .34), t.mix(t.attr('rnd'), (.085, .118, .036), (.175, .190, .060))); c = t.mix(rb.step(.70, .92) * t.rng(v, .5, 1., 1., .25), c, (.52, .54, .42)); c = t.mix(n.step(.46, .62) * v.step(.45, 1.) * .75, c, (.27, .20, .095)); c = t.mix(v.step(.5, 1.) * t.noise(p, 250., 2, .8).step(.4, .7) * .4, c, (.62, .68, .68)); cm = t.end(t.lucent(t.bsdf(color=c, rough=.5, bump=(t.noise(p, 70., 4, .6), .004)), t.hsv(c, .5, 1.1, 1.3), .25)); b = C.B(303)
    for x, yy, s in ((3.95, 0, 1.), (4.42, 0, .8), (5.6, 0, 1.05), (6.1, 0, .7), (5.05, 2, .85)):
        y = rid[yy]; zz = z(x, y) - .01
        for i in range(22):
            q = i / 21; a = i * 2.4 + r.normal() * .15; L = s * (.17 + .13 * q) * r.uniform(.9, 1.1); W = L * .42; th0 = .05 + .95 * q ** 1.4; k = -1.2 * (1 - q) + 1.0 * q ** 2; tt = np.linspace(0, 1, 9); an = th0 + k * tt; dr = np.concatenate([[0], np.cumsum(np.sin(an[1:]))]) / 8 * L + .015 * s; dz = np.concatenate([[0], np.cumsum(np.cos(an[1:]))]) / 8 * L; uu = np.linspace(-1, 1, 9); w = W * (.35 + .65 * np.sin(np.pi * tt * .62)) * (1 - .3 * C.smooth(tt, .8, 1.)); UU, TT = np.meshgrid(uu, tt); ru = .016 * s * np.sin(UU * 9 + r.uniform(0, 6)) * np.abs(UU) ** 2 * TT + .012 * s * np.sin(TT * 14 + r.uniform(0, 6)) * UU ** 2; V = np.stack([dr[:, None] - (w[:, None] * UU) ** 2 * 2.2 / max(s, .1) * (1 - q * .6) + ru, w[:, None] * UU, dz[:, None] + ru], 2); V[..., 2] = np.maximum(V[..., 2], .004); b.add(V.reshape(-1, 3) @ C.rot(0, 0, math.degrees(a)).T + (x, y, zz), C._grid_idx(9, 9), np.stack([(UU + 1) / 2, TT], 2).reshape(-1, 2), 0., r.random())
    b.obj('tree_cabbage', [cm], angle=180)
    # 뽑은 자국과 남은 뿌리, 버린 겉잎
    b = C.B(304)
    for x in np.arange(3.8, 6.6, .36): 
        if r.random() < .7: y = rid[2] + r.normal() * .03; b.blob((x, y, z(x, y) + .004), (.026, .026, .022), 2, .2, 3.); 
    b.obj('tree_stump', [wood_mat('tree_root', (.24, .22, .14), (.36, .33, .22), 30.)])
    # 대파 한 줄
    b = C.B(305); t = M.T('tree_pa'); u, v, _ = t.xyz(t.uv()); p = t.pos(); n = t.noise(p, 25., 4); c = t.mix(v.step(.12, .34), (.55, .55, .45), t.mix(n, (.050, .115, .040), (.10, .18, .065))); c = t.mix(v.step(.86, 1.) * t.attr('rnd').step(.3, .6), c, (.42, .34, .17)); pm = t.done(color=c, rough=.42, bump=(n, .002), sss=.05)
    for i in range(17):
        x = 3.78 + i * .162 + r.normal() * .02; y = rid[0] + .17 + r.normal() * .012
        if 3.75 < x < 4.6 and i % 3 == 0: continue
        z0 = z(x, y) - .02; ld = r.normal(size=2) * .06
        for j in range(int(r.integers(4, 7))):
            L = r.uniform(.30, .50); a = r.uniform(0, 6.28) if j else 0; o = X3([math.cos(a), math.sin(a), 0]) ; br = r.random() < .35; tt = np.linspace(0, 1, 11); sp = r.uniform(.05, .20); cx = X3([x, y, z0]) + np.outer(tt ** 1.8 * sp, o) + np.outer(tt, X3([*ld, 0])); h = tt * L
            if br: h = np.where(tt > .62, L * (.62 + (tt - .62) * -.7), h); cx = cx + np.outer(np.maximum(tt - .62, 0) * .32, o)
            cx[:, 2] += h; rr = np.interp(tt, (0, .2, .3, .7, 1), (.008, .008, .0075, .006, .0012)); k = len(b.V); b.tube(cx, rr, 7, 0, False, rnd=r.random()); b.U[k] = np.stack([b.U[k][:, 1], np.repeat(tt, 8)], 1)
    b.obj('tree_daepa', [pm], angle=180)
    # 마른 고춧대, 지지대, 끈
    b = C.B(306); xs = np.arange(3.85, 6.5, .42)
    for i, x in enumerate(xs):
        y = rid[2] + .02 + r.normal() * .03; z0 = z(x, y) - .02; top = r.uniform(.55, .85)
        def br(p, d, L, R0, lv):
            q = [p]
            for _ in range(5): d = U(d + r.normal(size=3) * .13 + X3([0, 0, .05])); q.append(q[-1] + d * L / 5)
            b.tube(X3(q), np.linspace(R0, R0 * .55, 6), 6 - lv, 0, False)
            if lv < 3:
                for _ in range(3 if lv else 2): a = r.normal(size=3); a -= d * (a @ d); br(q[int(r.integers(2, 6))], U(d + U(a) * r.uniform(.6, .9)), L * .55, R0 * .55, lv + 1)
            elif r.random() < .25: e = q[-1]; b.tube(X3([e, e + (.004, 0, -.03), e + (.012, .004, -.065)]), [.004, .0055, .001], 5, 3, False)
        br(X3([x, y, z0]), X3([r.normal() * .1, r.normal() * .1, 1.]), top * .55, .0075, 0)
        if i % 2 == 0: b.cyl((x + .06, y + .03, z0 - .02), (x + .06 + r.normal() * .05, y + .03 + r.normal() * .04, z0 + 1.05 + r.normal() * .05), .0085, None, 10, 1, 1)
    for h in (.42, .74):
        A = np.linspace(xs[0] - .02, xs[-1] + .1, 40); b.tube(np.stack([A, np.full(40, rid[2] + .05) + .012 * np.sin(A * 9), h + .10 + .03 * np.sin(A * 7.4) - .02], 1), .0016, 4, 2, False)
    b.tube(X3([(6.42, rid[2] + .05, .78), (6.46, rid[2] + .07, .5), (6.50, rid[2] + .02, .25), (6.6, rid[2] + .08, .17)]), .0016, 4, 2, False)
    b.obj('tree_pepper', [wood_mat('tree_stalk', (.26, .20, .13), (.40, .325, .225), 30.), M.plain('tree_stake', (.055, .13, .085), .45, wear=((.20, .11, .06), .9)), M.plain('tree_twine', (.42, .10, .09), .7), M.plain('tree_chili', (.30, .035, .018), .4)], angle=180)
def build(): tree(); litter(); broom(); grass(); garden()
