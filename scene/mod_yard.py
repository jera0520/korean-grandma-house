"""mod_yard.py — 마당 바닥, 담 셋, 파란 대문, 담 밑에 기대 둔 것. 다른 모듈은 plan.ground_z(x, y)로 바닥 높이를 부른다(정본은 tex/yard/yard_shape.py)."""
import os, sys, math
import numpy as np
_H = os.path.dirname(os.path.abspath(__file__)); _T = os.path.join(_H, 'tex', 'yard'); sys.path.insert(0, _T) if _T not in sys.path else None
import yard_shape as S
from yard_shape import ground_z          # lib·bpy는 build() 때 불러온다(바닥 높이만 쓰는 쪽이 걸리지 않게)
C = M = P = None
fbm, st = S.fbm, S.st
# ================================================================ 바닥
def ax(a, b, lo, hi, fine=.024, coarse=.06):
    """a~b를 자르되 lo~hi는 촘촘하게"""
    f = lambda p, q, s: np.linspace(p, q, max(2, int(math.ceil((q - p) / s)) + 1)); return np.concatenate([f(a, lo, coarse)[:-1], f(lo, hi, fine), f(hi, b, coarse)[1:]])
def ground_mat():
    t = M.T('yard_ground'); p = t.pos(); x, y, z = t.xyz(p); uv = t.vec((x - S.X0) / (S.X1 - S.X0), (y - S.Y0) / (S.Y1 - S.Y0), 0.); O = lambda n: f'{C.OWN}/yard/{n}.png'; col = t.tex(O('ground_c'), uv, ext='EXTEND'); ch = lambda k: [M.K(t, o) for o in t.n('ShaderNodeSeparateColor', {0: k}).s.node.outputs][:3]
    wet, soil, agg = ch(t.tex(O('ground_a'), uv, True, ext='EXTEND')); crk, ro, moss = ch(t.tex(O('ground_b'), uv, True, ext='EXTEND')); H = (t.tex(O('ground_h'), uv, True, ext='EXTEND') * 28. - 14.); sd = soil.step(.46, .54)
    v = t.map(p, 1., 0., (.31, .17, 0.)); ph = lambda n, part, s, r=0.: t.tex(M.ph(n, part), t.map(v, 1. / s, r), part != 'diff')
    # 가까이서 보이는 낱알: 고운 시멘트 / 굵은 모래 / 흙
    a1, a2, a3 = ph('concrete_floor_02', 'diff', 1.05, 27), ph('gravel_concrete_02', 'diff', .72, 64), ph('dirt', 'diff', .95, 140); h1, h2, h3, h4 = ph('scuffed_cement', 'disp', .8, 27), ph('gravel_concrete_02', 'disp', .72, 64), ph('dirt', 'disp', .95, 140), ph('forest_ground_04', 'disp', 1.1, 75)
    lum = lambda c, m: t.n('ShaderNodeRGBToBW', {0: c}) / m
    d1, d2, d3 = (lum(a1, .165) - 1.) * .75 + 1., (lum(a2, .20) - 1.) * 1.30 + 1., (lum(a3, .088) - 1.) * .75 + 1.; g = t.rng(agg, .1, .7) * (1. - sd); k = d1 + (d2 - d1) * g; k = k + (d3 - k) * sd; k = k.max(.35).min(2.); spk = t.noise(p, 420., 2, .7); vd3, vc3 = t.voro(p, 78.), t.xyz(t.voro(p, 78., out=1)); big3 = vc3[0].step(.80, .86) * vd3.step(.46, .30)          # 드문드문 박힌 콩알만 한 자갈
    pl = t.n('ShaderNodeVectorMath', {0: p, 1: t.n('ShaderNodeVectorMath', {0: t.noise(p, 1.9, 2, out=1), 1: (.24, .24, 0.)}, operation='MULTIPLY')}, operation='ADD'); pw = t.map(t.n('ShaderNodeVectorMath', {0: pl, 1: t.n('ShaderNodeVectorMath', {0: t.noise(p, 60., 2, out=1), 1: (.012, .012, .012)}, operation='MULTIPLY')}, operation='ADD'), (1., 1., 0.)); vd, vc = t.voro(pw, 118.), t.xyz(t.voro(pw, 118., out=1))[0]; vd2, vc2 = t.voro(pw, 330.), t.xyz(t.voro(pw, 330., out=1))[0]; dome = vd.step(.62, .10); dome2 = vd2.step(.62, .10)           # 드러난 굵은 모래알: 큰 알(3~7mm)과 잔 알
    ga = ((g * 1.05 + .32) * (1. - sd * .5)) * (t.noise(p, 5.5, 5, .65).step(.30, .60) * .7 + .3) * (t.noise(p, 1.6, 5, .7).step(.34, .64) * .95 + .30); big_ = vc.step(.45, .75) * dome; vdz = t.n('ShaderNodeCameraData', out='View Distance'); f1, f2 = vdz.step(9., 3.) * .6 + .4, vdz.step(4.5, 1.6) * .75 + .25          # 화소보다 작아지는 낱알은 멀어지며 옅어진다(움직일 때 반짝이지 않게)
    k = k * (1. + ga * (((vc - .35) * 1.35 * dome - (1. - dome) * .34 + .04) * f1 + ((vc2 - .5) * .95 * dome2 - (1. - dome2) * .40 + .18) * f2 - .08)); k = k * (1. + big3 * ga.min(1.) * (vc3[1] - .42) * 1.1); k = k * (1. + (spk - .5) * .30 * f2); col = t.mul(col, t.gray(k))
    # 금: 그림에는 가장자리까지의 거리만 있고 여기서 자르므로 가까이서도 또렷하다
    d = (crk - .25) * 40. + (t.noise(p, 260., 3, .7) - .5) * 1.6 + (t.noise(p, 45., 4, .7) - .5) * 3.2; c = d.step(.55, -.55); lip = d.step(9., .0); fill = t.mix(moss.step(.15, .5), (.045, .036, .025), (.060, .070, .022)); col = t.mix(c * .92, col, fill); col = t.mix(lip * .22 * (1. - c), col, t.mul(col, (.6, .57, .5)))
    dry = 1. - t.math('GREATER_THAN', wet, .84); near = t.n('ShaderNodeCameraData', out='View Distance').step(16., 5.)
    hh = H * .7 + (h1 - .5) * 1.6 * (1. - sd) + ((h2 - .5) * (g * 2.6 + .7 * (1. - sd))) + ((h3 - .5) * 3.5 + (h4 - .5) * 6.) * sd + (spk - .5) * .35 * near + ga * (big_ * 1.7 + dome2 * 1.0 + big3 * 1.6) * near + moss.step(.2, .7) * (t.noise(p, 300., 3, .7) * 1.6); hh = hh - lip * .8 - c * 5.
    r = ro + (d1 - 1.) * -.25 + (spk - .5) * .10; r = r * dry + (1. - dry) * .05; b = t.bump(hh * dry, .0015); return t.done(color=col, rough=r.clamp().max(.045), nrm=b, spec=(1. - dry) * .32 + .18)
def ground():
    gm = ground_mat(); x = ax(S.X0, S.X1, -5.4, 2.4); y = ax(S.Y0, S.Y1, -6.1, S.Y1); X, Y = np.meshgrid(x, y); Z = ground_z(X, Y); b = C.B(1); b.grid(np.stack([X, Y, Z], 2), np.stack([X, Y], 2), rnd=.5); b.obj('yard_ground', [gm])
    so = M.pbr('yard_side', 'forest_ground_04', 1.6, 'world', val=.9, sat=.85, bump=.006, moss=((.07, .08, .03), .5)); b = C.B(2)
    for a, c in ((S.X0, -6.33), (5.93, S.X1)): X, Y = np.meshgrid(np.arange(a, c + .06, .06), np.arange(S.Y1 - .02, 6.2, .06)); b.grid(np.stack([X, Y, ground_z(X, Y) - .002 + fbm(X, Y, 1.2, 4, 300) * .02 * st(Y, S.Y1, .3)], 2), np.stack([X, Y], 2))
    b.obj('yard_side', [so])
def shard(V, r, lo, amp):
    """공을 평면 여러 장으로 깎은 모난 조각"""
    n = C.unit(r.normal(size=(11, 3))); d = r.uniform(lo, .95, 11); V = V * np.minimum(1, (d / np.maximum(V @ n.T, .05)).min(1))[:, None]; return V * (1 + 2 * amp * C.fbm(V * 2.5 + r.random() * 50, 3, 7))[:, None]
def litter():
    """잔돌·모래·흙 부스러기·솔잎: 금과 구석을 따라 모인다"""
    r = np.random.default_rng(41); st1 = grit_mat('yard_pebble', ((.30, .28, .245), (.24, .195, .145), (.36, .34, .30), (.19, .175, .16))); ce = grit_mat('yard_chip', ((.29, .275, .245), (.25, .235, .205), (.33, .315, .285), (.21, .20, .178))); so = grit_mat('yard_crumb', ((.24, .19, .135), (.18, .142, .10), (.30, .245, .175), (.21, .165, .115))); nd = M.plain('yard_needle', (.21, .115, .045), .7)
    pe, ch, cr, ne = [], [], [], []
    for i in range(6): b = C.B(50 + i); V, F = C.ico(2); b.add(shard(V, r, .80, .05) * (1, r.uniform(.65, .95), r.uniform(.45, .75)) + (0, 0, .35), F); pe.append(b.obj(f'yard_pebble{i}', [st1]))
    for i in range(5): b = C.B(60 + i); V, F = C.ico(3); b.add(shard(V, r, .50, .06) * (1.5, r.uniform(.9, 1.3), r.uniform(.45, .75)) + (0, 0, .25), F); ch.append(b.obj(f'yard_chip{i}', [ce], angle=30))
    for i in range(4): b = C.B(70 + i); V, F = C.ico(2); b.add(shard(V, r, .6, .22) * (1, .85, .62) + (0, 0, .25), F); cr.append(b.obj(f'yard_crumb{i}', [so]))
    for i in range(3):
        b = C.B(80 + i)
        for q in (-1, 1): t = np.linspace(0, 1, 7); b.tube(np.stack([t, q * t * (.05 + .05 * i) + .12 * t ** 2 * (i - 1), .02 + .06 * np.sin(t * 3)], 1), np.linspace(.012, .006, 7), 4, 0, False)
        ne.append(b.obj(f'yard_needle{i}', [nd]))
    n = 900000; x, y = r.uniform(-7.2, 7., n), r.uniform(-10.2, -.82, n); s = S.soil(x, y, True); near = lambda d, w: np.exp(-np.maximum(d, 0) / w)
    w = np.full(n, .004) + near(np.abs(s + .02), .05) * .50 + (s > 0) * .07 + near(-s, .35) * .06 + near(np.abs(y + .82), .025) * .22 + near(y + 10.2, .05) * .15 + near(x + 7.2, .06) * .15 + near(7. - x, .06) * .15
    for k in S.VX: a, lo, hi = S.VX[k]; w += near(np.abs(x - S.seam(k, y)), .025) * ((y > lo) & (y < hi)) * .22
    for k in S.HY: a, lo, hi = S.HY[k]; w += near(np.abs(y - S.seam(k, x)), .025) * ((x > lo) & (x < hi)) * .22
    w += near(np.abs(y + 1.05), .05) * .22 + near(np.hypot(x - .75, y + 2.35) - .4, .1) * .05; w *= np.clip(.55 + 2.2 * fbm(x, y, .9, 4, 77), .05, 2.); w *= np.where(S.seg(x, y, S.PATH) < .3, .35, 1.)
    I = np.flatnonzero(r.random(n) < w); q = np.stack([x[I], y[I], ground_z(x[I], y[I])], 1); s = s[I]; m = len(I); u = r.random(m); kind = np.where(u < np.where(s > 0, .30, .66), 0, np.where(u < .76, 1, 2)); kind = np.where((kind == 1) & (np.abs(s) > .3) & (r.random(m) < .8), 0, kind)
    size = lambda k, a, b, p: a * (b / a) ** (r.random(k) ** p)
    for nm, k, pr, (a, b, p) in (('yard_sand', 0, pe, (.0012, .0085, 2.4)), ('yard_chips', 1, ch, (.0025, .017, 2.8)), ('yard_crumbs', 2, cr, (.0014, .0058, 2.0))): J = kind == k; C.scatter(nm, pr, q[J] - np.array([0, 0, .0004]), np.stack([r.uniform(-12, 12, J.sum()), r.uniform(-12, 12, J.sum()), r.uniform(0, 360, J.sum())], 1), size(J.sum(), a, b, p), seed=k + 1)
    grit(pe, st1)
    k = 420; x, y = r.uniform(-7, 7, 60000), r.uniform(-10.1, -1, 60000); s0 = S.soil(x, y, True); J = np.flatnonzero((np.abs(s0 + .01) < .035) & (S.slab(x, y) != 7) & (fbm(x, y, 1.3, 3, 78) > -.02))[:k]; x, y = x[J], y[J]; k = len(J); C.scatter('yard_rubble', ch, np.stack([x, y, ground_z(x, y) - .003], 1), np.stack([r.uniform(-14, 14, k), r.uniform(-14, 14, k), r.uniform(0, 360, k)], 1), .006 * (6. ** (r.random(k) ** 2.4)), seed=14)      # 시멘트 가장자리가 부스러진 조각
    J = r.random(m) < .055; K = q[J] + np.stack([r.normal(size=J.sum()) * .03, r.normal(size=J.sum()) * .03, np.full(J.sum(), .0012)], 1); C.scatter('yard_needles', ne, K, None, r.uniform(.05, .09, J.sum()), seed=9); k = 60; a, d = r.uniform(0, 6.28, k), r.uniform(.25, 1.1, k); x, y = S.TREE[0] + np.cos(a) * d, S.TREE[1] + np.sin(a) * d; C.scatter('yard_stones', pe, np.stack([x, y, ground_z(x, y) - .006], 1), None, r.uniform(.004, .016, k) , seed=12); print('  yard 부스러기', m)
def grit(pe, mt):
    """발밑 가까이 쓸려 모인 굵은 모래: 비질 자국과 이음매를 따라(그림을 구울 때 남긴 sand.npy)"""
    g = np.random.default_rng(141); A = np.load(_T + '/sand.npy').astype(float) / 255; n = 900000; x, y = g.uniform(-6.9, 3.4, n), g.uniform(-7.4, -.83, n); d = S.seg(x, y, S.PATH); w = A[np.clip(((S.Y1 - y) / (S.Y1 - S.Y0) * A.shape[0]).astype(int), 0, A.shape[0] - 1), np.clip(((x - S.X0) / (S.X1 - S.X0) * A.shape[1]).astype(int), 0, A.shape[1] - 1)]
    J = np.flatnonzero(g.random(n) < (w ** 1.2 * .60 + .012) * np.clip((2.6 - d) / 1.2, 0, 1)); m = len(J); q = np.stack([x[J], y[J], ground_z(x[J], y[J]) - .0002], 1); C.scatter('yard_grit', pe, q, g.uniform(0, 360, (m, 3)), .0010 * (4.6 ** (g.random(m) ** 2.1)), seed=5); print('  yard 모래알', m)
def grit_mat(name, cs):
    """잔 부스러기: 낱개마다 색이 다르다"""
    t = M.T(name); o = t.math('FRACT', t.orand() * 7.13 + t.attr('rnd')); c = t.ramp(o, (0., cs[0]), (.33, cs[1]), (.66, cs[2]), (1., cs[3])); n = t.noise(t.objco(), 3., 4, .7); return t.done(color=t.mul(c, t.ramp(n, (.3, .7), (.7, 1.15))), rough=.88, spec=.25)
# ================================================================ 담 재질
def mudcol(t, p):
    """담 흙의 색과 요철: 짚 섞인 황갈색, 위는 기와에서 흐른 검은 물자국, 밑동은 젖어 짙고 이끼. 흙과 돌에 묻은 흙이 같이 쓴다"""
    x, y, z = t.xyz(p); u = x + y; a = t.tex(M.ph('clay_plaster', 'diff'), t.map(p, 1. / 1.1), box=True); b = t.tex(M.ph('brown_mud_dry', 'diff'), t.map(p, 1. / .9), box=True); n1, n2 = t.noise(p, 2.1, 6, .65), t.noise(p, 11., 5, .65); h = t.tex(M.ph('brown_mud_dry', 'disp'), t.map(p, 1. / .9), True, box=True)
    c = t.mix(n1.step(.40, .62), t.mul(t.hsv(a, .5, .66, .93), (1.01, .98, .88)), t.hsv(b, .5, .62, .90)); c = t.mul(c, t.ramp(n2, (.28, .62), (.72, 1.16)))
    s1, s2 = [t.noise(t.vec(u * f + z * k, z * g, q), 1., 2, .5).step(.665, .70) for f, k, g, q in ((26., 90., 90., 0.), (60., -120., 34., 4.))]; c = t.mix(s1.max(s2) * .55, c, (.40, .31, .17)); return c, h + s1.max(s2) * .25, n1, n2
def wallgrime(t, c, p, n1, n2, k=1.):
    """기와에서 흘러내린 검은 물줄기와 밑동의 습기"""
    x, y, z = t.xyz(p); u = x + y; ln = t.noise(t.vec(u * 6., 2.7, z * .35), 1., 5, .62); l2 = t.noise(t.vec(u * 27., 6.1, z * .7), 1., 4, .6); dn = t.rng(z + (ln - .5) * .9, .72, 1.44, 0., 1.); f = (dn * 1.15 + (ln - .5) * 1.7 + (l2 - .5) * .8 - .52).step(-.05, .55); c = t.mix(f * .74 * k, c, t.mul(c, (.27, .265, .255)))
    fo = t.rng(z + (n1 - .5) * .7 + (n2 - .5) * .25, .02, .46, 1., 0.); c = t.mix(fo * .66 * k, c, t.mul(c, (.44, .39, .32))); mo = (fo + (n2 - .5) * 1.8 + (n1 - .5) * .8 - .62).step(0., .35); return t.mix(mo * .55, c, t.mix(n2, (.055, .058, .030), (.115, .115, .055))), fo
def stone_mat(name, size=.9, val=1., mud=.55):
    """산돌: 돌마다 색과 밝기가 다르고(잿빛·짙은 갈색·붉은 갈색·검은 돌옷) 가장자리에는 담 흙이 묻어 있다(edge = 흙이 덮은 정도)"""
    if name in M._M and M._M[name].name in __import__('bpy').data.materials: return M._M[name]
    t = M.T(name); p = t.objco(); w = t.pos(); r = t.attr('rnd'); o = t.orand(); r2 = t.math('FRACT', r * 7.31 + o * 5.17); q = t.n('ShaderNodeVectorMath', {0: t.map(p, 1. / size), 1: t.vec(r2 * 9., r * 5., r2 * 3.)}, operation='ADD'); a, b = t.tex(M.ph('rock_boulder_dry', 'diff'), q, box=True), t.tex(M.ph('rock_surface', 'diff'), q, box=True); h1, h2 = t.tex(M.ph('rock_boulder_dry', 'disp'), q, True, box=True), t.tex(M.ph('rock_surface', 'disp'), q, True, box=True); f = r2.step(.45, .55); c = t.hsv(t.mix(f, a, b), .5, .55, 1.); h = h1 + (h2 - h1) * f
    tint = t.ramp(t.math('FRACT', r * 3.7 + o * 2.3), (0., (.92, .96, 1.)), (.20, (1.02, 1., .94)), (.34, (.80, .62, .47)), (.50, (.62, .64, .66)), (.64, (1.06, .93, .74)), (.80, (.96, .62, .46)), (1., (.70, .56, .44))); c = t.mul(c, tint); c = t.mul(c, t.gray(t.rng(t.math('FRACT', r2 * 11.3), 0., 1., .65 * val, 1.35 * val, False))); n3 = t.noise(w, 30., 5, .7); mc, mh, n1, n2 = mudcol(t, w)
    li = (n3 * .6 + t.noise(w, 4.3, 4) * .55 + (t.math('FRACT', r2 * 5.7) - .5) * .22).step(.58, .68); c = t.mix(li * .62, c, (.060, .060, .050)); l2 = (n3 * .6 + t.noise(w, 5.9, 3) * .5).step(.62, .68); c = t.mix(l2 * .35, c, (.30, .305, .26)); cv = (t.attr('edge') * 1.25 + (n2 - .5) * 1.5 + (n1 - .5) * .9 + (n3 - .5) * .5 - (1. - mud)).step(-.06, .10); c = t.mix(cv, c, mc); film = (n2 - .5) * .8 + .28; c = t.mix(film.clamp() * mud * .7, c, mc); c, fo = wallgrime(t, c, w, n1, n2)
    return t.done(color=c, rough=t.math('ADD', (n2 - .5) * .25, .86, clamp=True), bump=[(h + (mh - h) * cv, .008), (cv * (.5 + n3 * .5), .004), (t.noise(w, 170., 3, .7), .0009)], spec=.25)
def cement_mat(name, tex='gravel_concrete_02', size=.9, tint=(1., 1., 1.), top=1.62, val=1.2, sat=.5, wash=0., bump=.0025, black=.75, mossy=.7, blue=0.):
    """담 시멘트: 위에서 흘러내린 검은 물때, 밑에서 올라온 습기와 흙탕물 자국, 푸른 이끼. wash 바랜 회칠, blue 바랜 물감 자국"""
    if name in M._M and M._M[name].name in __import__('bpy').data.materials: return M._M[name]
    t = M.T(name); p = t.pos(); x, y, z = t.xyz(p); s = x + y * .83; r = t.attr('rnd'); q = t.n('ShaderNodeVectorMath', {0: t.map(p, 1. / size), 1: t.vec(r * 5.3, r * 3.1, r * 7.7)}, operation='ADD'); c = t.hsv(t.tex(M.ph(tex, 'diff'), q, box=True), .5, sat, val); h = t.tex(M.ph(tex, 'disp'), q, True, box=True); c = t.mul(c, tint); c = t.mul(c, t.gray(t.rng(r, 0., 1., .78, 1.16, False))); n1, n2, n3 = t.noise(p, 1.3, 6, .65), t.noise(p, 7., 6, .65), t.noise(p, 34., 4, .7); c = t.mul(c, t.ramp(n1, (.3, .74), (.7, 1.12)))
    if wash: f = ((n2 - .5) * 1.3 + (n1 - .5) * 1.6 + (n3 - .5) * .7 + wash - .5).step(-.10, .06); c = t.mix(f * .85, c, t.mix(n2, (.50, .49, .45), (.40, .385, .34)))
    if blue: f = ((n2 - .5) * 1.4 + (n1 - .5) * 1.4 + (n3 - .5) * .9 - .30 + blue + t.rng(z, .75, .95, -.0, -.5)).step(-.05, .05); c = t.mix(f * .7, c, (.16, .26, .27))
    ln = t.noise(t.vec(s * 7., 1.7, z * .35), 1., 5, .62); l2 = t.noise(t.vec(s * 31., 5.1, z * .8), 1., 4, .6); dn = t.rng(z + (t.noise(t.vec(s * 1.9, 9., 0.), 1., 3) - .5) * 1.3, top - 1.05, top, 0., 1.); bl = (dn * 1.25 + (ln - .5) * 2.0 + (l2 - .5) * .9 + (n3 - .5) * .5 - .55).step(-.05, .60); c = t.mix(bl * black, c, t.mul(c, (.24, .235, .225)))
    fo = t.rng(z + (n1 - .5) * 1.1 + (n2 - .5) * .45, .0, .42, 1., 0.); c = t.mix(fo * .60, c, t.mul(c, (.50, .45, .36))); mo = (fo * 1.0 + (n2 - .5) * 1.5 + (n3 - .5) * .8 + (n1 - .5) * .8 - .62).step(-.02, .34); mc = t.mix(n3, (.050, .054, .030), (.125, .128, .062)); c = t.mix(mo * mossy, c, mc); li = (n3 * .6 + n1 * .55).step(.62, .68) * (1. - mo); c = t.mix(li * .35, c, (.42, .43, .38)); hh = h + mo * (t.noise(p, 210., 3, .7)) * .5 - (n3 - .5).max(.13) * 1.2; return t.done(color=c, rough=t.math('ADD', (n2 - .5) * .22 - bl * .04, .86, clamp=True), bump=[(hh, bump), (t.noise(p, 520., 2, .6), .0005)], spec=.3)
def mud_mat():
    t = M.T('yard_mud'); p = t.pos(); c, h, n1, n2 = mudcol(t, p); g = t.noise(p, 60., 5, .72); gr = t.voro(p, 70.); gs = t.xyz(t.voro(p, 70., out=1))[0].step(.88, .92) * gr.step(.5, .3); c = t.mul(c, t.gray(t.rng(g, .3, .7, .82, 1.12, False))); c = t.mix(gs * .7, c, (.20, .182, .150)); c, fo = wallgrime(t, c, p, n1, n2); return t.done(color=c, rough=.93, bump=[(h, .012), (g + gs * .5, .005), (t.noise(p, 190., 3, .7), .0014)], spec=.15)
# ================================================================ 블록 담. 안쪽 면이 y=0, 몸통은 y<0, 길이 방향 x (0~L)
def block_wall(name, loc, rz, L, seed, mats, H=1.6, patch=(), miss=(), step=None):
    """mats = [블록, 줄눈·속, 미장, 갓]"""
    r = np.random.default_rng(seed); bw, bh, D = .40, .20, .15; n = int(round(H / bh)); b = C.B(seed); lean = lambda x: .012 * np.sin(x * .9 + seed) + .010 * np.sin(x * 2.3 + seed * 2)
    with b.at(loc, rz=rz):
        X, Z = np.meshgrid(np.arange(0, L + .03, .03), np.arange(-.05, H + .021, .02)); Yg = -.0085 + fbm(X, Z, 7., 3, seed) * .012 + st(fbm(X, Z, 1.1, 3, seed + 1), .10, .25) * .007 + lean(X); b.grid(np.stack([X, Yg, Z], 2), np.stack([X, Z], 2), 1, flip=True); X, Z = np.meshgrid([0, L], [-.05, H]); b.grid(np.stack([X, X * 0 - D + .012, Z], 2), mat=1)
        c, sz, R, mt, rn = [], [], [], [], []
        for j in range(n):
            x = -(.2 if j % 2 else 0.) - r.uniform(0, .03) * 0
            while x < L - .02:
                a, e = max(x, 0) + .005, min(x + bw, L) - .005; w = e - a; k = (int(round((x + .2) / .4)), j); x += bw
                if w < .05: continue
                g = lean((a + e) / 2); sag = .010 * math.sin((a + e) * .55 + seed); hz = bh - .010 - r.uniform(0, .004)
                if k in miss: chip_block(b, r, a, w, j * bh + .005 + sag, hz, D, g + r.normal() * .002); continue
                c.append((a + w / 2, -D / 2 + g + r.normal() * .0025, (j + .5) * bh + sag)); sz.append((w - r.uniform(0, .004), D, hz)); R.append(C.rot(r.normal() * .5, r.normal() * .35, r.normal() * .45)); rn.append(r.random())
        b.box(np.array(c), np.array(sz), np.array(R), .007, 0, 0, .02, np.array(rn))
        for x0, x1, z0, z1, q in patch:                                                     # 미장: 가장자리가 떨어져 나간 두께 있는 시멘트 켜
            X, Z = np.meshgrid(np.arange(x0 - .15, x1 + .15, .018), np.arange(max(z0 - .15, -.04), min(z1 + .15, H + .01), .018)); d = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Z - z0, z1 - Z)); d = np.where(z0 <= 0, np.minimum(X - x0, np.minimum(x1 - X, z1 - Z)), d); d = d + fbm(X, Z, 2.2, 5, q, .6) * .55 + .05; k = st(d, -.008, .010); Yp = lean(X) + .010 * k + fbm(X, Z, 3., 4, q + 3) * .008 - (1 - k) * .030 + fbm(X, Z, 30., 2, q + 5) * .0012; b.grid(np.stack([X, Yp, Z], 2), np.stack([X, Z], 2), 2, flip=True, edge=(np.exp(-(d / .03) ** 2)).ravel())
        x = -.03
        while x < L - .05:                                                                  # 갓: 두 발씩 부어 얹은 시멘트, 길이도 높이도 제각각
            w = min(r.uniform(.9, 1.7), L + .03 - x); hh = r.uniform(.04, .095); k = max(9, int(w / .035)); u = np.linspace(x, x + w - .008, k); pr = np.array([(.030, -.012), (.036, .004), (.034, hh * .72), (.018, hh), (-D / 2, hh + .014), (-D - .018, hh * .95), (-D - .034, hh * .6), (-D - .034, .0)]); G = np.zeros((len(pr), k, 3)); G[..., 0] = u; G[..., 1] = pr[:, :1] + lean(u); G[..., 2] = pr[:, 1:] + H + .010 * np.sin(u * .55 + seed); cb = st(fbm(u * 3.1, u * 0 + x, 1., 4, seed + 77), .13, .24); G[2:4, :, 1] -= cb * .035; G[3, :, 2] -= cb * hh * .45; G[4:, :, 2] += r.normal() * .008; G += np.stack([fbm(G[..., 0] * 3 + i * 9, G[..., 1] * 9 + G[..., 2] * 9, 1., 4, seed + i) * (.012 if i else .003) for i in range(3)], 2); q = r.random(); b.grid(G, None, 3, rnd=q, flip=True)
            for e, fl in ((0, False), (-1, True)): E = G[:, e]; m = E.mean(0); b.add(np.concatenate([E, m[None]]), np.array([(i, i + 1, len(E)) if fl else (i + 1, i, len(E)) for i in range(len(E) - 1)]), np.concatenate([E, m[None]])[:, 1:], 0., q, 3, False)
            x += w
    o = b.obj(name, mats); return o
def chip_block(b, r, a, w, z0, h, D, g):
    """모서리가 깨진 블록: 앞면을 잘게 나눠 떨어져 나간 자리를 판다. 깊이 깨진 데는 속 구멍이 드러난다"""
    X, Z = np.meshgrid(np.linspace(0, w, 34), np.linspace(0, h, 18)); sx, sz = r.choice([0, 1]), r.choice([0, 1, 1]); d = np.hypot((X - sx * w) * .8, Z - sz * h); R = r.uniform(.10, .17); q = int(r.integers(999)); k = st(R - d + fbm(X * 9, Z * 9, 1., 4, q) * .11, -.004, .010); dep = k * (.022 + .035 * np.clip((R - d) / R, 0, 1) + fbm(X, Z, 34., 3, q + 1) * .014); hole = (np.abs((X / w * 3) % 1 - .5) < .30) & (dep > .036); dep = np.where(hole, .10, dep); V = np.stack([a + X, g - dep, z0 + Z], 2); u = r.random(); b.grid(V, np.stack([X, Z], 2), 0, rnd=u, flip=True, edge=k.ravel() * .8); m = lambda x0, x1, zz0, zz1: b.box((a + (x0 + x1) / 2, g - D / 2 - .02, z0 + (zz0 + zz1) / 2), (x1 - x0, D - .05, zz1 - zz0), bev=.003, rnd=u); m(0, w, 0, h * .3); m(0, w, h * .3, h * .98)
# ================================================================ 흙돌담
HOLES = ((7.62, .98, .20, .13), (9.15, 1.12, .15, .11))                              # 장독 뒤 면에서 돌이 빠져 흙만 남은 두 자리(담 길이 x, 높이, 반지름 둘)
def dense_stones(L, top, xs, seed, old):
    """xs부터 끝까지 옆으로 누운 넓적한 돌을 층지어 채운다. (가운데 x, z, 너비, 높이) 목록"""
    r = np.random.default_rng(seed + 700); n = int((L - xs) / .01) + 1; gx = xs + np.arange(n) * .01; z = np.full(n, -.03); T_ = np.interp(gx, np.arange(len(top)) * .02, top); keep = [o for o in old if o[0] <= xs]; out = []
    for _ in range(6000):
        i = int(np.argmin(z - T_ + r.random(n) * .015)); lo = z[i]
        if lo - T_[i] > -.045: break
        a = e = i
        while a > 0 and z[a - 1] < lo + .035: a -= 1
        while e < n - 1 and z[e + 1] < lo + .035: e += 1
        gap = (e - a) * .01; hh = float(np.clip(r.lognormal(math.log(.082), .42), .040, .19)); w = float(np.clip(hh * r.uniform(1.5, 3.3), .07, .245))
        if gap < .055: z[a:e + 1] = lo + .036; continue
        if gap < w * 1.4: w = min(gap, .245); hh = min(hh, w * .8 + .015); e = min(e, a + int(w / .01))
        elif r.random() < .75: e = a + int(w / .01)                                                                                         # 왼쪽 돌 곁에 붙여 놓아 층이 이어진다
        else: a = e - int(w / .01)
        a, e = max(a, 0), min(e, n - 1); hh = min(hh, max(.045, float(T_[i] - lo) + .02)); c = float(gx[a] + gx[e]) / 2; zz = float(z[a:e + 1].mean()); w = (e - a) * .01; z[a:e + 1] = np.maximum(z[a:e + 1], zz + hh + .004); zc = zz + hh / 2
        if any(((c - x) / rx) ** 2 + ((zc - z_) / rz_) ** 2 < 1 for x, z_, rx, rz_ in HOLES): continue
        if any(abs(c - o[0]) < (w + o[2]) * .40 and abs(zc - o[1]) < (hh + o[3]) * .40 for o in keep): continue
        out.append((c, zc, w, hh))
    return out
def stone_wall(name, loc, rz, L, seed, mats, H=lambda x: 1.45 + 0 * x, sub=3, thick=.36, dense=None):
    """막돌을 황토에 켜켜이 박은 담. mats = [돌, 황토]. dense=x면 거기부터 끝까지는 넓적한 돌을 빽빽하게 층지어 쌓는다(그 앞쪽은 예전 그대로)"""
    r = np.random.default_rng(seed); b = C.B(seed); lod = {}
    for q in (1, 2, sub): v, f = C.ico(q); k = v[f].mean(1)[:, 1] > -.35; used = np.unique(f[k]); mp = np.full(len(v), -1); mp[used] = np.arange(len(used)); lod[q] = (v[used], mp[f[k]])
    cut = C.unit(r.normal(size=(60, 7, 3)) + np.array([0, .25, 0])); belly = lambda x, z: .030 * np.sin(x * 1.1 + seed) * np.sin(np.clip(z / 1.45, 0, 1) * 3.14) + .02 * np.sin(x * .47) - .035 * z; stones = []
    z = np.full(int(L / .02) + 2, -.04); gx = np.arange(len(z)) * .02                                                                     # 돌 윗선(쌓아 올라가는 높이)
    top = H(gx); guard = 0
    while guard < 4000:                                                                                                                  # 가장 낮은 자리를 찾아 그 자리에 맞는 돌을 얹는다 → 줄이 맞지 않는 막쌓기
        guard += 1; q = z - top; i = int(np.argmin(q + r.random(len(z)) * .02))
        if q[i] > -.05: break
        lo = z[i]; a = i
        while a > 0 and z[a - 1] < lo + .065: a -= 1
        e = i
        while e < len(z) - 1 and z[e + 1] < lo + .065: e += 1
        gap = (e - a) * .02; hh = float(np.clip(r.lognormal(math.log(.098), .50), .042, .25)) * (1.25 if lo < .2 else 1.); w = float(np.clip(hh * r.uniform(1.15, 2.8), .07, .40))
        if gap < .07: z[a:e + 1] = lo + .045; continue
        if gap < w * 1.35: w = gap; hh = min(hh, w * .95 + .02)
        else: k = int(r.integers(0, max(1, e - a - int(w / .02)) + 1)) if gap > w * 2.2 else (0 if r.random() < .5 else e - a - int(w / .02)); a += k; e = a + int(w / .02)
        a, e = max(a, 0), min(e, len(z) - 1); c = (a + e) / 2 * .02; w = max((e - a) * .02, .06); hh = min(hh, max(.05, float(top[i] - lo) + .05)); zz = float(z[a:e + 1].mean()); stones.append((c, zz + hh / 2, w, hh)); z[a:e + 1] = np.maximum(z[a:e + 1], zz + hh * (1 - .10 * np.abs(np.linspace(-1, 1, e - a + 1)) ** 2))
    A = np.array(stones); X, Z = np.meshgrid(np.arange(0, L + .022, .022), np.arange(-.06, float(top.max()) + .03, .022)); near = np.full(X.shape, 0.)
    for (c, zc, w, h) in stones: i0, i1 = np.searchsorted(X[0], [c - w * .8, c + w * .8]); s_ = np.s_[:, i0:i1]; d = np.hypot((X[s_] - c) / (w * .5), (Z[s_] - zc) / (h * .5)); near[s_] = np.maximum(near[s_], np.exp(-np.maximum(d - .9, 0) * 4.))
    D2 = dense_stones(L, top, dense, seed, stones) if dense else []; near2 = np.zeros(X.shape)
    for (c, zc, w, h) in D2: i0, i1 = np.searchsorted(X[0], [c - w * .8, c + w * .8]); s_ = np.s_[:, i0:i1]; d = (np.abs((X[s_] - c) / (w * .5)) ** 3 + np.abs((Z[s_] - zc) / (h * .5)) ** 3) ** (1 / 3); near2[s_] = np.maximum(near2[s_], np.exp(-np.maximum(d - .9, 0) * 4.))
    with b.at(loc, rz=rz):
        gone = st(-fbm(X, Z, 1.25, 4, seed + 6), .11, .24); ring = st(near, .30, .62) * (1 - st(near, .86, .99)) * st(fbm(X, Z, 2.4, 4, seed + 8), -.02, .16); furrow = st(fbm(X * 1., Z * .10, 8.5, 3, seed + 9), .07, .24) * st(Z, .25, 1.2)      # 떨어져 나간 자리, 돌 둘레의 틈, 빗물 골
        Yg = belly(X, Z) - .017 + near * .004 + fbm(X, Z, 4.5, 5, seed + 5, .6) * .036 + fbm(X, Z, 21., 3, seed + 7) * .010 - gone * .042 - ring * .024 - furrow * .012 + st(Z + fbm(X, Z * 0, 3., 3, seed + 4) * .10, .11, -.02) * .026; 
        if dense: hole = np.max([np.exp(-(((X - x) / rx) ** 2 + ((Z - z_) / rz_) ** 2) ** 1.5) for x, z_, rx, rz_ in HOLES], 0); Yd = belly(X, Z) - .026 + fbm(X, Z, 5.5, 4, seed + 15, .6) * .018 + fbm(X, Z, 21., 3, seed + 7) * .009 - st(near2, .30, .60) * (1 - st(near2, .86, .99)) * .010 - hole * .020 - furrow * .005 + st(Z + fbm(X, Z * 0, 3., 3, seed + 4) * .10, .11, -.02) * .022; f = st(X, dense - .20, dense + .12); Yg = Yg * (1 - f) + Yd * f
        tz = np.interp(X, gx, top); Zg = np.minimum(Z, tz); b.grid(np.stack([X, Yg, Zg], 2), np.stack([X, Z], 2), 1, flip=True); X2 = X[:1]; T_ = np.linspace(0, 1, 7)[:, None]; b.grid(np.stack([np.repeat(X2, 7, 0), belly(X2, 1.45) - .034 - T_ * (thick - .05) * np.ones_like(X2), tz[:1] + np.sin(T_ * 3.14) * .03 + fbm(X2, T_ * 3, 4., 3, 9) * .03], 2), mat=1); b.grid(np.stack(np.broadcast_arrays(X[::8], np.full_like(X[::8], -thick + .03), Zg[::8]), 2), mat=1)
        def put(c, zc, w, h, q, rn, dn):
            V0, F0 = lod[sub if min(w, h) > .125 else 2]; g = np.random.default_rng(q); bur = g.random() < (.0 if dn else .33); ang = g.random() < (.72 if dn else .62)       # bur 흙에 묻혀 끝만 보이는 돌, ang 모난 산돌, dn 빽빽한 자리
            if ang:
                s2 = np.sign(V0) * np.abs(V0) ** g.uniform(.42, .58); k = int(g.integers(5, 8)); th = (np.arange(k) + g.uniform(-.30, .30, k)) * 6.283 / k + g.uniform(0, 6.283); N = C.unit(np.concatenate([np.stack([np.cos(th), g.uniform(-.05, .30, k), np.sin(th)], 1), np.stack([g.normal(size=2) * .30, np.ones(2), g.normal(size=2) * .30], 1)])); dd = np.concatenate([g.uniform(.66, .92, k), g.uniform(.52, .80, 2)]); D = np.minimum(1, (dd / np.maximum(s2 @ N.T, .05)).min(1)); v = s2 * D[:, None] * (1 + 2 * .030 * C.fbm(V0 * 2.2 + (q % 997) * .37, 5, q % 1000))[:, None]
            else: s2 = np.sign(V0) * np.abs(V0) ** g.uniform(.62, .86); D = np.minimum(1, (g.uniform(.66, .90, 7) / np.maximum(s2 @ cut[q % 60].T, .05)).min(1)); v = s2 * (D * .9 + .1)[:, None] * (1 + 2 * g.uniform(.04, .09) * C.fbm(V0 * 1.8 + (q % 997) * .37, 5, q % 1000))[:, None]
            v = v / np.maximum(np.abs(v[:, [0, 2]]).max(0), .3)[[0, 0, 1]] * np.array([w * .5, 1., h * .5]) * (g.uniform(.80, .98) if bur else g.uniform(.90, 1.04) if not dn else g.uniform(1.06, 1.18)); dep = min(.10, .45 * min(w, h) + .02); v[:, 1] *= dep; a = math.radians(g.normal() * (5 if dn else 8) + (g.choice([-1, 1]) * 20 if g.random() < .07 else 0)); v = np.stack([v[:, 0] * math.cos(a) - v[:, 2] * math.sin(a), v[:, 1], v[:, 0] * math.sin(a) + v[:, 2] * math.cos(a)], 1); yf = float(v[:, 1].max()); y0 = float(belly(np.array(c), np.array(zc))) - yf + ((g.uniform(-.017, -.003) if bur else g.uniform(.001, .017)) if not dn else g.uniform(-.004, .013)); cv = np.clip((yf - v[:, 1] - .006) / (.028 if bur else .040), 0, 1) + (.30 if bur else -.05 if dn else 0.); b.add(v + np.array([c, y0, zc]), F0, v[:, [0, 2]], cv, rn, 0, True)
        for (c, zc, w, h) in stones:
            q, rn = int(r.integers(1 << 20)), r.random()
            if not dense or c <= dense: put(c, zc, w, h, q, rn, False)
        g2 = np.random.default_rng(seed + 900); [put(c, zc, w, h, int(g2.integers(1 << 20)), g2.random(), True) for (c, zc, w, h) in D2]
        n = int(L * 42); c, zc = r.uniform(.05, L - .05, n), r.uniform(.03, 1.38, n); i = np.clip((c / .022).astype(int), 0, X.shape[1] - 1); j = np.clip(((zc + .06) / .022).astype(int), 0, X.shape[0] - 1); ok = (near[j, i] < .80) & (zc < np.interp(c, gx, top) - .05)      # 틈에 박은 잔돌
        for x, zz, yy in zip(c[ok], zc[ok], Yg[j[ok], i[ok]]): s = r.uniform(.016, .042); v, f = lod[1]; v = shard(v, r, .45, .06) * (s * r.uniform(.9, 1.6), s * .7, s * r.uniform(.6, 1.)) + np.array([x, yy - s * .25, zz]); rn = r.random(); b.add(v, f, None, .35, rn, 0, True) if not dense or x <= dense else None
        if dense:                                                                                                                            # 빽빽한 자리의 틈에 끼운 쐐기돌
            n = int((L - dense) * 150); c, zc = g2.uniform(dense, L - .05, n), g2.uniform(.05, 1.38, n); i = np.clip((c / .022).astype(int), 0, X.shape[1] - 1); j = np.clip(((zc + .06) / .022).astype(int), 0, X.shape[0] - 1); ok = (near2[j, i] < .72) & (zc < np.interp(c, gx, top) - .05)
            for x, zz, yy in zip(c[ok], zc[ok], Yg[j[ok], i[ok]]): s = g2.uniform(.012, .028); v, f = lod[1]; b.add(shard(v, g2, .45, .06) * (s * g2.uniform(1., 1.9), s * .8, s * g2.uniform(.5, .9)) + np.array([x, yy - s * .15, zz]), f, None, .10, g2.random(), 0, True)
    o = b.obj(name, mats, angle=55); print(f'  {name} 돌 {len(stones)}' + (f' 빽빽한 자리 {len(D2)}' if dense else '')); return o, belly
def slates(name, loc, rz, L, seed, H, mat, st_mat):
    """담 위에 얹은 골슬레이트 조각들과 눌러 둔 돌"""
    r = np.random.default_rng(seed); b = C.B(seed); g = C.B(seed + 1); x = -.05
    while x < L - .1:
        w = min(r.uniform(.55, 1.0), L + .06 - x); d = r.uniform(.50, .62); n = int(w / .0105); u = np.linspace(0, w, n); v = np.linspace(0, d, 14); U, V = np.meshgrid(u, v); chip = fbm(u * 6, u * 0 + seed, 1., 4, int(r.integers(99))) * .07; V = V + (chip - .01) * (V / d) ** 3 - (chip[::-1]) * (1 - V / d) ** 3; hh = float(H(np.array(x + w / 2))); t0, t1 = r.uniform(-7, -2), r.normal() * 1.6; bend = -.05 * ((V / d - .5) * 2) ** 2; Zs = .0085 * np.cos(U / .063 * 2 * np.pi) + bend; P_ = np.stack([U - w / 2, d / 2 - V, Zs], 2) @ C.rot(t0, t1, r.normal() * 2.5).T + np.array([x + w / 2, -.16 + r.normal() * .02, hh + .062 + r.uniform(0, .012)])
        with b.at(loc, rz=rz): q = r.random(); b.grid(P_, np.stack([U, V], 2), rnd=q, flip=True); b.grid(P_ - np.array([0, 0, .006]), np.stack([U, V], 2), rnd=q); [b.grid(np.stack([E, E - np.array([0, 0, .006])]), rnd=q, flip=f) for E, f in ((P_[0], False), (P_[-1], True), (P_[:, 0], True), (P_[:, -1], False))]
        with g.at(loc, rz=rz):
            for _ in range(int(r.integers(1, 4))): s = r.uniform(.035, .10); g.blob((x + r.uniform(.12, w - .08), -.16 + r.uniform(-.12, .13), hh + .062 + s * .45), (s * r.uniform(1.1, 1.9), s * r.uniform(.8, 1.2), s * r.uniform(.45, .75)), 3, .20, 1.3, rnd=r.random())
        x += w - r.uniform(.04, .09)
    b.obj(name, [mat], angle=60); g.obj(name + '_돌', [st_mat])
def giwa(name, loc, rz, L, seed, H, mat, mud):
    """담 위 기와. 암키와를 두 켜로 겹쳐 깔고(아래 켜 길이의 절반이 물림) 이음마다 수키와를 덮고, 등에는 적새 한 켜와 등수키와. 한 장은 두께가 고른 닫힌 덩어리다.
    자리 (x 담 길이, s 등에서 처마로 내려온 길이, n 지붕면에서 뜬 높이). 아래 장 위에 얹히게 n을 정해 서로 파고들지 않는다"""
    r = np.random.default_rng(seed); b = C.B(seed); m = C.B(seed + 1); lf = C.B(seed + 2); PW = .218; TH = .018; Z0 = .104; ca, sa = math.cos(math.radians(19)), math.sin(math.radians(19)); H1 = lambda x: (H(np.asarray(x + .05)) - H(np.asarray(x - .05))) / .1; low = lambda x, k, f: float(fbm(np.array(x * f + k * 7.3), np.array(k * 3.1), 1., 2, seed + k)) * 2
    def arc(kind, n):
        """단면: 겉선과 속선 (x, 높이). f 암키와(오목) m 수키와(반원통) a 적새(살짝 볼록)"""
        if kind == 'm': t = np.linspace(np.pi, 0, n); o = np.stack([.066 * np.cos(t), .058 * np.sin(t)], 1); nn = C.unit(np.stack([np.cos(t) / .066, np.sin(t) / .058], 1)); return o, o - nn * .017
        w, d, s = (.0925, .032, 1) if kind == 'f' else (.085, .014, -1); R = (w * w + d * d) / (2 * d); t = np.linspace(-1, 1, n) * math.asin(w / R); o = np.stack([R * np.sin(t), s * (R - R * np.cos(t)) + (0 if s > 0 else d)], 1); nn = np.stack([-s * np.sin(t), np.cos(t)], 1); return o, o - nn * TH
    def tile(kind, place, d, n=11, brk=None, q=0., k=3):
        """기와 한 장: 둘레 고리(겉선+속선)를 길이 d만큼 끌고 양 끝을 막는다. 모서리는 2mm 둥글림. place(x, s, n)->세계. brk=(쪽, 깊이) 귀퉁이 깨짐"""
        o, i_ = arc(kind, n); mid = (o + i_) / 2; ring = np.concatenate([o, i_[::-1]]); mr = np.concatenate([mid, mid[::-1]]); c0 = ring.mean(0); sh = lambda e: ring + (mr - ring) * e; u = np.concatenate([np.linspace(-1, 1, n), np.linspace(1, -1, n)]); g = np.random.default_rng(int(q * 1e6)); st_ = [(0, .22), (.0025, 0)] + [(f, 0) for f in np.linspace(.12, .88, k - 2) * d] + [(d - .0025, 0), (d, .22)]; end = fbm(u * 2.2 + q * 50, u * 0, 1., 3, int(q * 997)) * .005; 
        if brk: end = end - brk[1] * st(u * brk[0] + fbm(u * 3 + q * 9, u * 0, 1., 3, 5) * .5, .05, .40) * (1 + .5 * fbm(u * 7, u * 0 + q, 1., 3, 6))
        V = []; sag = g.normal() * .0010
        for s, e in st_: x_ = sh(e); V.append(np.stack([x_[:, 0], s + end * (s / d) ** 2, x_[:, 1] + sag * math.sin(s / d * 3.14)], 1))
        V = np.concatenate(V); ns, N = len(st_), 2 * n; jx = np.arange(N); j2 = (jx + 1) % N; F = np.concatenate([np.stack([a_ * N + jx, a_ * N + j2, (a_ + 1) * N + j2, (a_ + 1) * N + jx], 1) for a_ in range(ns - 1)]); t = np.arange(n - 1); cap = np.stack([t, N - 1 - t, N - 2 - t, t + 1], 1); F = np.concatenate([F, cap, cap[:, ::-1] + (ns - 1) * N]); W = place(V[:, 0], V[:, 1], V[:, 2]); c_ = W.reshape(ns, N, 3)
        e1, e2 = c_[2, 1] - c_[2, 0], c_[3, 0] - c_[2, 0]; out = c_[2, n // 2] - c_[2, N - 1 - n // 2]; F = F[:, ::-1] if np.dot(np.cross(c_[2, n // 2 + 1] - c_[2, n // 2], c_[3, n // 2] - c_[2, n // 2]), out) < 0 else F      # 겉이 밖을 보게
        nook = (st(np.abs(V[:, 0]), .034, .062) * (np.tile(np.arange(N) < n, ns))) if kind == 'f' else (st(V[:, 2], .020, .002) if kind == 'm' else st(np.abs(V[:, 0]), .05, .085)); b.add(W, F, np.stack([V[:, 0] + 3 * q, V[:, 1]], 1), np.clip(nook, 0, 1), {'f': 0., 'm': .5, 'a': .25}[kind] + q * .2499, 0, True)
    def put(sd, xc, yaw, x0=0., s0=0., n0=0., tip=0., roll=0.):
        """지붕면 자리 → 담 자리. 담 윗선이 오르내리면 장마다 그 기울기로 민다. yaw는 장 가운데에서 돌림, tip은 처마 쪽이 들리는 몫"""
        h, dh = float(H(np.asarray(xc))), float(H1(xc)); cy, sy = math.cos(yaw), math.sin(yaw)
        def f(x, s, n):
            sm = s - .11; X = x * cy - sm * sy; s_ = x * sy + sm * cy + .11 + s0; n_ = n + n0 + tip * s + roll * x; X = X + xc + x0; return np.stack([X, -.17 + sd * (s_ * ca + n_ * sa), h + dh * (X - xc) + Z0 - s_ * sa + n_ * ca], 1)
        return f
    xs = []; x = .10
    while x < L - .04: xs.append(x); x += PW * r.uniform(1., 1.03)
    seen = [i for i, x in enumerate(xs) if 6.6 < x < 9.6]; nb = [int(q) for q in r.choice(seen, 3, replace=False)]                                   # 깨진 암키와 둘, 빠진 수키와 하나
    with b.at(loc, rz=rz), m.at(loc, rz=rz), lf.at(loc, rz=rz):
        for sd in (1, -1):
            na = 9 if sd > 0 else 5; cols = []
            for i, x in enumerate(xs):
                yaw = float(np.clip(low(x, 1 + sd, .9) * .045, -.045, .045)); sl = float(np.clip(low(x, 5 + sd, 1.7) * .012, -.010, .010)); cols.append((x, yaw, sl)); j = lambda s: float(np.clip(r.normal(), -1.8, 1.8)) * s; hit = sd > 0 and i in nb[:2]; y1, r1 = yaw + j(.009), j(.006)
                tile('f', put(sd, x, y1, j(.0008), .050 + sl + j(.004), 0., 0., r1), .220, na, (1 if i % 2 else -1, r.uniform(.05, .08)) if hit else None, r.random())
                tile('f', put(sd, x, y1 + j(.003), j(.0006), .014 + sl * .6 + j(.004), .0224, abs(j(.006)), r1 + j(.002)), .148, na, None, r.random())
                if sd > 0 and r.random() < .16:                                                                                                     # 골에 앉은 감잎
                    s_, x_ = r.uniform(.175, .235), r.uniform(-.03, .03); U, V = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(-1, 1, 9)); an = r.uniform(0, 6.28); wv = np.sqrt(np.clip(1 - V ** 2, 0, 1)) * (1 - .25 * V); sz = r.uniform(.026, .040); lx, ly = U * wv * sz * .62, V * sz; lz = .007 + .010 * np.abs(U) ** 1.5 * r.uniform(.3, 1.2) + .012 * V ** 2 * r.uniform(0, 1) + fbm(U * 2 + i, V * 2, 1., 3, i) * .006; Xl, Sl = lx * math.cos(an) - ly * math.sin(an) + x_, lx * math.sin(an) + ly * math.cos(an); base = .1497 - np.sqrt(.1497 ** 2 - np.clip(Xl, -.09, .09) ** 2); lf.grid(put(sd, x, yaw)(Xl.ravel(), Sl.ravel() + s_, (base + lz).ravel()).reshape(9, 7, 3), rnd=r.random())
                if sd > 0 and r.random() < .55:                                                                                                     # 솔잎
                    for _ in range(int(r.integers(2, 7))): s_, x_, an, ln = r.uniform(.165, .255), r.normal() * .022, r.uniform(-.9, .9), r.uniform(.035, .065); t = np.linspace(-.5, .5, 4); Xl = np.clip(x_ + t * ln * math.sin(an), -.08, .08); lf.tube(put(sd, x, yaw)(Xl, s_ + t * ln * math.cos(an), .1497 - np.sqrt(.1497 ** 2 - Xl ** 2) + .0025 + .002 * r.random()), .0006, 3, 1, False)
            for i in range(-1, len(cols)):
                a_, c_ = cols[max(i, 0)], cols[min(i + 1, len(cols) - 1)]; x = (a_[0] + c_[0]) / 2 if 0 <= i < len(cols) - 1 else (a_[0] - PW / 2 if i < 0 else c_[0] + PW / 2); yaw, sl = (a_[1] + c_[1]) / 2, (a_[2] + c_[2]) / 2; j = lambda s: float(np.clip(r.normal(), -1.8, 1.8)) * s; gone = sd > 0 and i == nb[2]; q = r.random(); lift = -.021 / .11
                pl = put(sd, x, yaw + j(.013), j(.0015), .081 + sl + j(.004), .0545, lift, j(.008))
                if not gone: tile('m', pl, .198 + j(.002), 12 if sd > 0 else 6, None, q)
                rc = r.uniform(.014, .045); an = np.linspace(0, np.pi, 11); k_ = np.linspace(0, 1, 5)[:, None]; bx, bz = .0455 * np.cos(an) * k_, .0385 * np.sin(an) * k_ - .010; dome = (.198 - rc) + .012 * (1 - k_ ** 2) + fbm(bx * 40 + i, bz * 40, 1., 4, 31) * .012                          # 수키와 속을 채운 흙(처마 끝에서 조금 물러나 있음)
                m.grid(pl(bx.ravel(), dome.ravel(), bz.ravel()).reshape(5, 11, 3), flip=sd > 0) if sd > 0 else None
                if sd > 0: v_ = np.linspace(.0 if not gone else .03, .198 - rc, 6)[:, None]; ax_ = np.linspace(0, np.pi, 11); w_ = 1.; Xm = .0455 * np.cos(ax_) * np.ones_like(v_); Zm = .0385 * np.sin(ax_) * np.ones_like(v_) * (1 if not gone else .55 + .25 * fbm(v_ * 30, ax_ * 1.5, 1., 4, 8)) - .010 + (fbm(v_ * 60, ax_ * 3, 1., 4, 9) * .012 if gone else 0); m.grid(pl(Xm.ravel(), (v_ * np.ones_like(ax_)).ravel(), Zm.ravel()).reshape(6, 11, 3), flip=False)
        # 등: 흙 둔덕, 적새, 등수키와
        def ridge(xc, z, yaw, dy, tp): h, dh = float(H(np.asarray(xc))), float(H1(xc)); return lambda x, s, n: np.stack([xc + s - ln / 2 - x * yaw, -.17 + dy + x + (s - ln / 2) * yaw, h + (dh + tp) * (s - ln / 2) + z + n], 1)
        for kind, z, x in (('a', Z0 + .068, .005), ('m', Z0 + .068 + .0185, -.13)):
            while x < L:
                ln = r.uniform(.255, .275); xc = x + ln / 2; tile(kind, ridge(xc, z + (.004 if kind == 'a' else .010) * r.random() ** 2, float(np.clip(low(xc, 9, 1.1) * .012 + r.normal() * .011, -.030, .030)), float(low(xc, 11, .8)) * .006 + float(np.clip(r.normal(), -1.5, 1.5)) * (.0015 if kind == 'a' else .004), float(np.clip(r.normal(), -1.6, 1.6)) * (.006 if kind == 'a' else .014)), ln, 7 if kind == 'a' else 12, None, r.random()); x += ln + r.uniform(.002, .006)
        u = np.arange(0, L + .06, .055); t = np.linspace(-1, 1, 11); U, T_ = np.meshgrid(u, t); c = np.sign(T_) * np.abs(T_) ** .55; m.grid(np.stack([U, -.17 - c * (.074 + fbm(U, T_ * 1.5, 9., 4, seed + 5) * .020), H(U) + Z0 - .055 + .108 * (1 - np.abs(T_) ** 3.5) + fbm(U, T_ * 2, 7., 3, seed + 6) * .006 * np.abs(T_)], 2))
        U, T_ = np.meshgrid(u, np.array([-1., -.8, 0., .8, 1.])); m.grid(np.stack([U, -.17 - T_ * (.044 + fbm(U, T_, 9., 3, seed + 7) * .010), H(U) + Z0 + .070 + .036 * (np.abs(T_) < .9)], 2))      # 등수키와 속을 채운 흙(틈으로 뒤가 비치지 않게)
        t = np.linspace(-1, 1, 11); U, T_ = np.meshgrid(u, t); m.grid(np.stack([U, -.17 - T_ * (.150 + fbm(U, T_ * 0, 6., 3, seed + 3) * .03), H(U) + .066 * (1 - np.abs(T_) ** 1.6) - .012 + fbm(U, T_ * 2, 9., 4, seed) * .030], 2))
    b.obj(name, [mat], angle=50); m.obj(name + '_흙', [mud]); lm = M.T('yard_giwa_leaf'); p = lm.pos(); q = lm.attr('rnd'); n = lm.noise(p, 60., 4, .6); lm = lm.done(color=lm.mix(n.step(.35, .7) * .7, lm.mix(q, (.230, .085, .030), (.140, .085, .040)), (.075, .045, .025)), rough=.7, bump=(n, .0008), spec=.3); lf.obj(name + '_낙엽', [lm], angle=70)
# ================================================================ 대문
def iron_paint(name, c=(.045, .135, .290), fade=(.24, .35, .43), rust=1., zlow=.0, rails=(1.58, .822)):
    """바랜 칠 입힌 철판: 골 등을 따라 세로로 허옇게 뜬 칠, 가로대(rails 높이) 밑 녹물, 모서리·아래쪽 녹, 녹물 줄기, 긁힌 자국"""
    t = M.T(name); p = t.pos(); x, y, z = t.xyz(p); o = t.objco(); n1, n2, n3 = t.noise(o, 2.1, 6, .62), t.noise(o, 11., 6, .68), t.noise(o, 60., 4, .7); e = t.attr('edge'); nb = t.noise(o, 1.15, 5, .6); ox, oy, oz = t.xyz(o); pan = 1. - oy.step(.0005, .004); top = oy.step(-.0155, -.0065) * pan; fv = t.noise(t.vec(ox * 9., 3., oz * 1.3), 1., 5, .62); fw = t.noise(t.vec(ox * 34., 5., oz * 2.4), 1., 4, .6)      # pan 문짝 철판(틀 말고), top 골 등
    old = (n1 * .7 + n2 * .35 + (nb - .5) * .9).step(.38, .80) * .85; new = (fv * .85 + fw * .4 + (n2 - .5) * .3).step(.50, .84) * (top * .52 + .14) + .10; k = t.mix(pan * new + (1. - pan) * old, c, fade); k = t.mul(k, t.gray(t.rng(t.attr('rnd'), 0., 1., .88, 1.06, False))); s = x + y; dr = t.noise(t.vec(s * 16., 2., z * .5), 1., 5, .65); k = t.mix(dr.step(.55, .80) * .35, k, t.mul(k, (.50, .50, .50))); lo = t.rng(z, zlow + .10, zlow + .75, 1., 0.); f = (e * .55 + lo * .55 + (n2 - .5) * 1.7 + (n3 - .5) * .8 + (n1 - .5) * .8 - .60 + (nb - .5) * .4 + (rust - 1.) * .3); ru = f.step(.0, .07); ed = f.step(-.10, .0) * (1. - ru); a = t.tex(M.ph('rusty_metal_04', 'diff'), t.map(o, 1. / .5), box=True); rc = t.mix(n3, t.hsv(a, .5, 1.25, 1.2), (.20, .075, .028)); dr2 = (t.noise(t.vec(s * 34., 7., z * .45), 1., 4, .6).step(.57, .70)) * t.noise(o, 3., 3).step(.40, .60) * .75
    k = t.mix(dr2, k, t.mix(.45, k, (.26, .115, .045)))
    for q, zr in enumerate(rails): d = t.rng(zr - oz, 0., .2, 0., .2, False); ln = t.noise(t.vec(ox * 9., 11. + q * 7., 0.), 1., 2).step(.36, .66) * .16 + .045; w_ = t.noise(t.vec(ox * 22., 31. + q * 5., oz * .8), 1., 3, .6).step(.535, .595); k = t.mix(w_ * ((1. - d / ln) * 1.5).clamp() * (oz - zr).step(.004, -.002) * pan * (n3 * .7 + .65).min(1.), k, t.mix(.78, k, (.215, .085, .032)))                 # 가로대 밑으로 흐른 녹물
    k = t.mix(ed * .55, k, (.34, .33, .30)); k = t.mix(ru, k, rc); k = M.dust(t, k, .5); k = t.mix(t.rng(z + (n2 - .5) * .3, zlow, zlow + .35, .55, 0.), k, (.21, .175, .125)); return t.done(color=k, rough=(n2 - .5) * .25 + .50 + ru * .32, bump=[(ru * n3 * 1.2 - ru * .25 + n3 * .10, .0016), (n1, .003)], spec=.42)
def leaf(b, w, h, r, milk=False):
    """철문 한 짝(돌쩌귀 x=0, 안쪽 +y). 틀은 각관, 판은 세로로 접은 골. mat 0 칠, 1 쇠"""
    fr, y0 = .040, .0; z1 = h; b.box([(fr / 2, 0, h / 2), (w - fr / 2, 0, h / 2)], [(fr, fr, h)] * 2, bev=.004, wear=.006); b.box([(w / 2, 0, fr / 2), (w / 2, 0, h - fr / 2), (w / 2, .004, h * .52)], [(w - .08, fr, fr), (w - .08, fr, fr), (w - .08, .030, fr)], bev=.004, wear=.006)
    N = 10; pt = (w - 2 * fr) / N; br = np.array([[-.0405, -.0275, .0275, .0405]]) + (np.arange(N)[:, None] + .5) * pt; hi = lambda q: np.interp(np.abs((q / pt) % 1 - .5) * pt, [.0275, .0405], [1., 0.]); prof = lambda q: np.mean([hi(q + s) for s in np.linspace(-.0024, .0024, 9)], 0)       # 접은 철판의 사다리꼴 골: 간격 9.3cm, 깊이 13mm, 옆면 45도, 접힌 모서리는 둥글게
    x = np.unique(np.round(np.concatenate([[-.004, w - 2 * fr + .004]] + [(br + s).ravel() for s in (-.0034, 0., .0034)]), 5)) + fr; z = np.linspace(fr - .004, h - fr + .004, 72); X, Z = np.meshgrid(x, z); Yp = -.0175 + .013 * prof(X - fr) + fbm(X, Z, 2.4, 3, int(r.integers(99))) * .006; ed = np.exp(-(np.minimum(np.minimum(X - fr, w - fr - X), np.minimum(Z - fr, h - fr - Z)) / .02) ** 2); q = r.random(); G = np.stack([X, Yp, Z], 2); b.grid(G, np.stack([X, Z], 2), 0, rnd=q, flip=True, edge=ed.ravel()); b.grid(G - np.array([0, .0016, 0]), np.stack([X, Z], 2), 0, rnd=q, edge=ed.ravel())
    for zz in (h * .30, h * .76): [b.blob((fr + (i + .5) * pt, -.0040, zz), (.008, .005, .008), 2, 0., seed=i, rnd=q) for i in range(N)]                # 골 등마다 박은 못머리
    n = 7; zt = h + .20                                                                                                                        # 위 장식: 가는 살, 고사리무늬, 창끝
    b.box((w / 2, 0, zt - .03), (w, .014, .022), bev=.002, wear=.003); g = np.linspace(.02, w - .02, n); b.box(np.stack([g, g * 0, np.full(n, h + .12)], 1), (.013, .013, .24), bev=.002, wear=.003); [b.lathe([(.0065, 0), (.012, .018), (.007, .038), (0, .066)], (a, 0, h + .24), 8) for a in g]
    for i in range(n - 1):
        c = (g[i] + g[i + 1]) / 2; t = np.linspace(0, 1, 26)
        for s in (-1, 1): a = t * 7.2; R = .030 * (1 - t * .78); b.tube(np.stack([c + s * (.032 - np.cos(a) * R), t * 0, h + .085 + np.sin(a) * R], 1), .0042, 6, 0, False)
    b.box([(w - .10, .030, h * .52), (w - .02, .032, h * .52)], [(.10, .012, .05), (.03, .02, .06)], bev=.003, mat=1); t = np.linspace(0, 6.283, 28); b.tube(np.stack([w - .115 + np.sin(t) * .038, .036 + .004 * np.cos(t), h * .60 - .040 + np.cos(t) * .038], 1), .0052, 8, 1, False); b.lathe([(0, 0), (.030, .0), (.028, .010), (.012, .020), (0, .022)], (0, 0, 0), 20, 1) if False else b.cyl((w - .115, .018, h * .60), (w - .115, .040, h * .60), .020, .012, 16, 1, 1); b.box([(.012, .022, h * .16), (.012, .022, h * .84)], [(.05, .018, .11)] * 2, bev=.004, mat=1)
    if milk: b.box((w * .30, -.002, .30), (.23, .012, .17), bev=.004, wear=.01); b.cyl((w * .30 - .10, .008, .392), (w * .30 + .10, .008, .392), .006, mat=1); b.box((w * .30, .008, .245), (.045, .010, .012), bev=.003, mat=1)
def sign(path, kind):
    """도로명판·초인종·전단지 그림(PIL)"""
def gate(pl, cap):
    r = np.random.default_rng(77); g0, g1 = P.GATE; y0 = P.YARD[2]; bl = iron_paint('yard_blue'); fe = M.plain('yard_fe', (.10, .095, .09), .5, metal=.7, wear=((.24, .12, .06), .8), spots=.3)
    for i, g in enumerate((g0, g1)):                                                                                                           # 기둥: 손으로 바른 시멘트, 모서리가 둥글게 닳음
        b = C.B(90 + i); w, d, h = .34, .31, 1.93 + .03 * i; n = 26; t = np.linspace(-1, 1, n); X, Y_, Z = [], [], []
        prof = []; 
        for (ax0, ay0), (ax1, ay1) in (((1, 1), (-1, 1)), ((-1, 1), (-1, -1)), ((-1, -1), (1, -1)), ((1, -1), (1, 1))): q = np.linspace(0, 1, 15)[:-1]; prof += [(ax0 + (ax1 - ax0) * a, ay0 + (ay1 - ay0) * a) for a in q]
        prof = np.array(prof + prof[:1]); L = np.linalg.norm(np.stack([np.sign(prof[:, 0]) * np.abs(prof[:, 0]) ** 1, prof[:, 1]], 1), ord=9, axis=1); prof = prof / L[:, None]; z = np.linspace(-.06, h, 76); G = np.zeros((len(z), len(prof), 3)); G[..., 0] = prof[:, 0] * w / 2; G[..., 1] = prof[:, 1] * d / 2; G[..., 2] = z[:, None]; ns = fbm(G[..., 0] * 5 + G[..., 1] * 7 + i * 7, G[..., 2] * 2.2, 1., 5, 200 + i) * .016; G[..., :2] *= (1 + ns / .17)[..., None]; G[..., 0] += .012 * np.sin(z[:, None] * 1.3 + i * 2); b.grid(G, None, 0, flip=False, rnd=.4 + .2 * i)
        with b.at((g, y0 - .085, 0)): pass
        cz = h - .01; cp = np.array([(.0, .13), (.10, .125), (.205, .075), (.215, .06), (.215, .012), (.205, .0), (.15, -.006), (0, -.006)])[::-1]; a = np.linspace(0, 2 * np.pi, 61); sq = 1 / np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a))) ; sq = np.minimum(sq, 1.30); GG = np.stack([cp[:, :1] * sq * np.cos(a), cp[:, :1] * sq * np.sin(a) * .95, np.repeat(cp[:, 1:], 61, 1) + cz], 2); GG = GG + np.stack([fbm(GG[..., 0] * 6 + k * 5, GG[..., 1] * 6 + GG[..., 2] * 9, 1., 4, 210 + i) * .012 for k in range(3)], 2); b.grid(GG, None, 1); b.obj(f'yard_pillar{i}', [pl, cap], (g, y0 - .085, 0), (0, .5 * (1 if i else -1), r.normal() * .8))
    ti = M.T('yard_tile'); p = ti.objco(); rn = ti.attr('rnd'); k = ti.mix(rn.step(.3, .7), (.42, .30, .20), (.30, .19, .12)); n = ti.noise(p, 20., 5, .65); k = ti.mix(n.step(.5, .8) * .5, k, (.22, .20, .17)); ti = ti.done(color=k, rough=(n - .5) * .4 + .28, bump=(n, .0006), spec=.5); b = C.B(95); s = .097                      # 길 쪽 면과 문 쪽 옆면의 타일(몇 장 떨어짐)
    for i, g in enumerate((g0, g1)):
        for j in range(17):
            for q in range(3):
                if r.random() > (.80 if j > 3 else .55): continue
                b.box((g + (q - 1) * .103, y0 - .085 - .160, .16 + j * .103), (s, .010, s), C.rot(0, r.normal() * .8, 0), .003)
                if q < 2 and r.random() < .85: b.box((g + (1 if i == 0 else -1) * .176, y0 - .13 - (q - .5) * .103, .16 + j * .103), (.010, s, s), C.rot(r.normal() * .8, 0, 0), .003)
    b.obj('yard_tiles', [ti]); h = 1.62
    b = C.B(96); leaf(b, 1.015, h, r, True); b.obj('yard_leafW', [bl, fe], (g0 + .185, y0 - .06, .075), (.3, -.35, 1.2)); b = C.B(97); leaf(b, 1.015, h, r); b.warp(lambda v: v * np.array([-1, 1, 1])); b.F = [f[:, ::-1] for f in b.F]; b.obj('yard_leafE', [bl, fe], (g1 - .185, y0 - .06, .085), (0, .5, 61.))
    b = C.B(98); [b.cyl((g + s_ * .165, y0 - .06, z), (g + s_ * .195, y0 - .06, z), .013, mat=0) for g, s_ in ((g0, 1), (g1, -1)) for z in (.36, 1.44)]; X, Y_ = np.meshgrid(np.linspace(g0 + .16, g1 - .16, 60), np.linspace(-.13, .13, 7)); b.obj('yard_hinge', [fe])
def mailbox():
    """대문 안쪽 기둥에 매단 우편함과 전단지, 길 쪽 도로명판·초인종"""
    g = P.GATE[1]; y = P.YARD[2] - .085; w = M.plain('yard_mail', (.34, .060, .045), .55, wear=((.17, .08, .045), .9), dus=.8, spots=.5, grim=(1.0, 1.2, (.10, .085, .065), .5)); b = C.B(101); q = .155 + .012
    with b.at((g + .01, y + q + .055, 1.18), rx=1.5, ry=2.): b.box((0, 0, 0), (.235, .11, .27), bev=.006); b.box((0, .006, .148), (.255, .140, .030), C.rot(-9, 0, 0), .006); b.box((0, .057, .060), (.17, .006, .022), bev=.002, mat=1); b.box((.0, .057, -.05), (.12, .004, .07), bev=.002, mat=2)
    b.obj('yard_mailbox', [w, M.plain('yard_dark', (.02, .02, .02), .7), M.plain('yard_whitepl', (.62, .61, .57), .5)]); O = f'{C.OWN}/yard/'
    b = C.B(102)
    for i, (dx, rz, ry, hh) in enumerate(((-.045, 6, 9, .20), (.02, -5, -4, .23), (.055, 3, -13, .17))): u = np.linspace(0, 1, 9); X, V = np.meshgrid(np.linspace(-.5, .5, 9) * .125, u); G = np.stack([X, .020 * (V - .3) ** 2 * (2 - i) + .008 * np.sin(X * 40 + i), V * hh], 2) @ C.rot(-6 + i * 5, ry, rz).T + np.array([g + .01 + dx, y + q + .055 - .012 + i * .012, 1.30]); b.grid(G, np.stack([(X / .125 + .5 + i) / 3., V], 2))
    b.obj('yard_flyer', [M.own('yard_flyer', 'yard/flyer', (1., 1.), .35, coat=.2)]); b = C.B(103); b.box((g + .0, y - .172, 1.62), (.30, .006, .20), bev=.002, mat=1); b.grid([[(g - .15, y - .1765, 1.52), (g + .15, y - .1765, 1.52)], [(g - .15, y - .1765, 1.72), (g + .15, y - .1765, 1.72)]], [[(0, 0), (1, 0)], [(0, 1), (1, 1)]], 0); b.box((g + .06, y - .175, 1.36), (.065, .02, .10), bev=.004, mat=2); b.cyl((g + .06, y - .183, 1.345), (g + .06, y - .190, 1.345), .011, mat=1); b.box((g - .06, y - .162, 1.36), (.10, .003, .20), bev=.001, mat=3); b.obj('yard_plate', [M.own('yard_road', 'yard/road', (1., 1.), .35), M.metal('yard_alu', (.6, .6, .6), .4), M.plain('yard_ivory', (.55, .52, .43), .45), M.plain('yard_ghost', (.42, .41, .38), .8)])
# ================================================================ 담 밑에 기대 둔 것
def leaning():
    r = np.random.default_rng(201); W = lambda x, y: float(ground_z(np.array(x), np.array(y))); wd = M.pbr('yard_handle', 'rough_wood', .8, sat=.9, val=1.1, wear=((.42, .34, .24), .5)); ru = M.T('yard_rust'); o = ru.objco(); n = ru.noise(o, 14., 6, .7); a = ru.tex(M.ph('rusty_metal_04', 'diff'), ru.map(o, 1. / .3), box=True); ru = ru.done(color=ru.mix(n.step(.4, .7), ru.hsv(a, .5, 1.1, 1.), (.17, .075, .035)), rough=(n - .5) * .3 + .75, bump=(n, .0015), metal=.25); y0 = P.YARD[2]
    # 삽: 자루 끝 손잡이, 날은 휜 판
    b = C.B(210); x = -.62; z = W(x, y0 + .3)
    with b.at((x, y0 + .27, z), rx=11.5, rz=6): b.tube([(0, 0, .28), (.004, 0, .6), (-.003, 0, .95), (.0, 0, 1.16)], [.016, .0155, .0155, .0145], 12, 0, wob=.05); t = np.linspace(-1, 1, 11); b.tube(np.stack([t * .055, t * 0, 1.16 + .10 * (1 - np.abs(t) ** 6) - .0], 1), .008, 8, 1); b.cyl((-.055, 0, 1.165), (.055, 0, 1.165), .013, mat=0); U, V = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(0, 1, 14)); ww = .105 * np.where(V < .35, np.sqrt(np.clip(V / .35, .02, 1)), 1.); G = np.stack([U * ww, .030 * U ** 2 - .035 * np.sin(V * 3.1) * .5, V * .30], 2); b.grid(G, mat=1); b.grid(G + np.array([0, .003, 0]), mat=1, flip=True); b.tube([(0, .0, .22), (0, 0, .32), (0, 0, .42)], [.010, .020, .019], 12, 1)
    # 괭이
    with b.at((-.36, y0 + .22, W(-.36, y0 + .3)), rx=9., rz=-14, ry=3.5): b.tube([(0, 0, .02), (.006, 0, .5), (-.004, 0, 1.0), (0, 0, 1.30)], [.0165, .016, .015, .0155], 12, 0, wob=.06); U, V = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(0, 1, 9)); G = np.stack([U * (.045 + .035 * V), .02 + V * .17, 1.26 - .06 * V ** 1.6], 2); b.grid(G, mat=1); b.grid(G + np.array([0, 0, .005]), mat=1, flip=True); b.cyl((0, 0, 1.235), (0, 0, 1.30), .024, mat=1)
    b.obj('yard_tools', [wd, ru])
    # 사다리: 통나무로 엮은 것
    b = C.B(220); x0 = .75; z = W(x0, y0 + .5)
    with b.at((x0, y0 + .52, z), rx=15.5, rz=2., ry=1.5):
        for q in (-1, 1): t = np.linspace(0, 1, 9); b.tube(np.stack([q * (.21 - .035 * t) + .010 * np.sin(t * 5 + q), .006 * np.sin(t * 7), t * 2.15 - .02], 1), .030 - .006 * t, 12, 0, wob=.10)
        for i in range(6): zz = .28 + i * .325; b.tube([(-.245, .004, zz + r.normal() * .008), (0, .010, zz), (.245, .004, zz + r.normal() * .010)], .0165, 10, 0, wob=.12); [b.tube(np.stack([q * .20 + .036 * np.cos(np.linspace(0, 12, 30)) * .9, .036 * np.sin(np.linspace(0, 12, 30)), zz + np.linspace(-.018, .018, 30)], 1), .0028, 5, 1, False) for q in (-1, 1)]
    b.obj('yard_ladder', [M.pbr('yard_logs', 'rough_wood', .9, sat=.7, val=.95), M.plain('yard_wire', (.16, .15, .14), .5, metal=.6)])
    # 빈 화분·벽돌·연탄재
    tc = M.plain('yard_pot', (.185, .080, .050), .72, spots=.45, dus=.9, bump=.0008, grim=(-.02, .20, (.12, .105, .08), .8), wear=((.30, .17, .12), .5)); so = M.pbr('yard_potsoil', 'brown_mud_dry', .4, 'obj', val=.6)
    def pot(x, y, R, h, i, tip=None):
        b = C.B(230 + i); b.lathe([(R * .3, .012), (R * .70, .004), (R * .73, .0), (R * .76, .012), (R * .98, h * .84), (R * 1.07, h * .85), (R * 1.09, h * .99), (R * 1.02, h), (R * .96, h * .97), (R * .70, .03), (0, .03)], k=44, wob=lambda a, z: 1 + .012 * np.sin(a * 2 + i)); u = np.linspace(0, 6.283, 25); q = np.linspace(0, 1, 6)[:, None]; b.grid(np.stack([q * R * .92 * np.cos(u), q * R * .92 * np.sin(u), h * (.70 + .08 * i % .1) + fbm(q * np.cos(u) * 4, q * np.sin(u) * 4, 1., 4, i) * .03], 2), mat=1) if tip is None else None; o = b.obj(f'yard_pot{i}', [tc, so], (x, y, W(x, y) - .002) if tip is None else (x, y, W(x, y) + R * 1.0), (0, 0, r.uniform(0, 360)) if tip is None else tip); return o
    pot(-4.12, y0 + .22, .135, .22, 0); pot(-4.40, y0 + .19, .105, .17, 1); pot(-4.27, y0 + .46, .085, .13, 2, (83, 0, 35)); pot(1.62, y0 + .24, .15, .25, 3)
    bk = M.T('yard_brick'); p = bk.objco(); n1, n2 = bk.noise(p, 8., 6, .7), bk.noise(p, 90., 4, .7); rn = bk.attr('rnd'); k = bk.mix(rn, (.215, .088, .056), (.155, .066, .046)); k = bk.mix(n1.step(.36, .62) * .8, k, (.21, .175, .14)); k = bk.mix((n2 * .5 + n1 * .5).step(.55, .62) * .5, k, (.10, .105, .07)); k, f = M.edges(bk, k, (.42, .20, .13), .5); bk = bk.done(color=k, rough=.85, bump=(n2 + n1, .002)); b = C.B(240)
    for i, (x, y, k, a, tl) in enumerate(((.02, y0 + .15, 0, 4, 0), (.24, y0 + .17, 0, -7, 0), (.05, y0 + .15, 1, 1, 0), (.26, y0 + .14, 1, 9, 0), (.13, y0 + .16, 2, -12, 0), (.44, y0 + .30, 0, 58, 0), (-.13, y0 + .36, 0, 101, 0), (6.7, -7.9, 0, 80, 0), (6.72, -8.12, 0, 93, 0), (6.71, -8., 1, 85, 0))): b.box((x, y, W(x, y) + .0285 + k * .058), (.19, .09, .057), C.rot(r.normal() * 1.2, r.normal() * 1.2, a), .004, wear=.008)
    b.obj('yard_bricks', [bk]); as_ = M.T('yard_ash'); p = as_.objco(); n1, n2 = as_.noise(p, 9., 6, .7), as_.noise(p, 70., 4, .7); k = as_.mix(n1.step(.38, .66), (.50, .345, .235), (.58, .52, .44)); k = as_.mix(n2.step(.60, .75) * .5, k, (.30, .16, .10)); as_ = as_.done(color=k, rough=.95, bump=(n2 + n1 * .6, .0035), spec=.15)
    for i, (x, y, z, rt) in enumerate(((-.86, y0 + .20, 0, (0, 0, 10)), (-.875, y0 + .205, .143, (2, 2, 47)))): briq(f'yard_briq{i}', as_, (x, y, W(x, y) + z - .002), rt, i)
    # 슬레이트 조각: 서쪽 담 밑과 동쪽 담 밑
    sl = slate_mat(); b = C.B(250)
    for x, y, rz, w, h, an in ((-7.02, -8.85, -90, .62, .78, 14), (-6.93, -9.02, -88, .55, .52, 19), (6.82, -8.75, 90, .7, .9, 13), (6.72, -8.60, 92, .5, .6, 18)):
        U, V = np.meshgrid(np.linspace(0, w, int(w / .0105)), np.linspace(0, h, 20)); q = int(r.integers(99)); V = V + fbm(U * 5, V * 0, 1., 4, q) * .10 * (V / h) ** 2; G = np.stack([U - w / 2, .0085 * np.cos(U / .063 * 6.283), V], 2); rn = r.random()
        with b.at((x, y, W(x, y) - .01), rz=rz):
            with b.at((0, 0, 0), rx=an, ry=r.normal() * 5): b.grid(G, np.stack([U, V], 2), rnd=rn); b.grid(G + np.array([0, .006, 0]), np.stack([U, V], 2), rnd=rn, flip=True); [b.grid(np.stack([E, E + np.array([0, .006, 0])]), rnd=rn, edge=1.) for E in (G[-1], G[:, 0], G[:, -1])]
    b.obj('yard_slate_lean', [sl])
def briq(name, mat, loc, rt, seed):
    """연탄재: 구멍 스물두 개 뚫린 원통(다 탄 것이라 허옇고 이가 빠짐)"""
    R, h, r = .075, .142, np.random.default_rng(300 + seed); b = C.B(300 + seed); b.lathe([(R * .97, .0), (R, .004), (R, h - .004), (R * .97, h)], k=56, wob=lambda a, z: 1 - .05 * st(fbm(a * 2.2, z * 14, 1., 4, 300 + seed), .14, .24)); hs = [(0, 0)] + [(.024 * math.cos(a), .024 * math.sin(a)) for a in np.arange(6) * 1.0472] + [(.050 * math.cos(a), .050 * math.sin(a)) for a in np.arange(14) * .4488 + .1]
    n = 46; u = np.linspace(-R, R, n * 2); X, Y_ = np.meshgrid(u, u); d = np.min([np.hypot(X - a, Y_ - c) for a, c in hs], 0); rr = np.hypot(X, Y_); s = np.where(rr > R * .97, R * .97 / np.maximum(rr, 1e-6), 1.); dep = st(d, .0072, .0050) * .045 + fbm(X, Y_, 40., 4, seed) * .004 + (rr > R * .97) * .002; b.grid(np.stack([X * s, Y_ * s, h - dep], 2)); b.obj(name, [mat], loc, rt)
def slate_mat():
    t = M.T('yard_slate'); u = t.uv(); p = t.pos(); r = t.attr('rnd'); n1, n2 = t.noise(p, 3., 6, .65), t.noise(p, 28., 5, .7); c = t.mix(n1.step(.35, .7), (.27, .265, .25), (.17, .165, .155)); c = t.mul(c, t.gray(t.rng(r, 0., 1., .8, 1.2, False))); c = t.mix((n2 * .6 + n1 * .5).step(.58, .66) * .6, c, (.055, .058, .045)); c = t.mix((t.noise(p, 40., 4, .7) * .6 + t.noise(p, 5., 3) * .5).step(.62, .68) * .5, c, (.40, .41, .34)); return t.done(color=c, rough=.88, bump=[(n2, .002), (t.noise(p, 300., 2), .0005)], spec=.25)
def giwa_mat():
    """회흑·회갈 기와. rnd = 종류(0~.5 암키와·적새, .5~1 수키와)와 장마다의 번호, edge = 겹친 틈"""
    t = M.T('yard_giwa'); p = t.pos(); r = t.attr('rnd'); e = t.attr('edge'); u, v, _ = t.xyz(t.uv()); male = t.math('GREATER_THAN', r, .49999); q = t.math('FRACT', r * 4., 0.); q2 = t.math('FRACT', q * 7.31, 0.); q3 = t.math('FRACT', q * 13.7, 0.); N = t.xyz(t.nrm()); n1, n2, n3 = t.noise(p, 6., 6, .65), t.noise(p, 38., 6, .72), t.noise(p, 170., 4, .7)
    c = t.mix(q, (.024, .026, .030), (.076, .076, .075)); c = t.mix(q2.step(.55, .95) * .75, c, (.098, .076, .056)); c = t.mul(c, t.gray(.72 + n1 * .30 + n2 * .26))                                # 장마다 다른 회흑, 몇 장은 회갈
    w = t.noise(t.vec(u * 42., q * 40., v * 5.), 1., 5, .65); c = t.mix(w.step(.47, .62) * .70, c, t.mul(c, (.42, .42, .43))); w2 = t.noise(t.vec(u * 30., q * 40. + 9., v * 9.), 1., 5, .6); c = t.mix(w2.step(.56, .70) * .45, c, (.122, .120, .113))          # 물 흐른 자국, 마른 자국
    top = N[2].step(.45, .97); c = t.mix(top * (n2 * .7 + n1 * .5).step(.42, .78) * (male * .45 + .20), c, (.140, .132, .116))                                                          # 등에 앉은 허연 먼지
    li = (n2 * .7 + t.noise(p, 11., 5, .7) * .45 + q3 * .10).step(.655, .70); c = t.mix(li * .45, c, (.160, .163, .142)); bk = (t.noise(p, 24., 6, .75) * .7 + n1 * .45).step(.555, .645); c = t.mix(bk * .74, c, (.016, .017, .014))                 # 돌옷: 허연 점과 검은 얼룩
    ms = (e * .62 + N[1].step(.05, .75) * .30 + (n1 - .5) * 1.5 + (n2 - .5) * 1.1 + (q3 - .5) * .35).step(.53, .73); c = t.mix(ms * .85, c, t.mix(n3, (.030, .034, .012), (.078, .080, .032)))                                                # 틈과 북쪽 면의 이끼
    return t.done(color=c, rough=(n1 - .5) * .3 + .76 + ms * .15, bump=[(n2 * .6 + n1, .0016), (n3 * (ms * 2.5 + .5), .0008)], spec=.35)
def vine():
    """마른 덩굴: 동남쪽 블록 담에 걸친 호박 덩굴과 오그라든 잎"""
    r = np.random.default_rng(401); vm = M.plain('yard_vine', (.19, .135, .075), .85, spots=.3); b = C.B(400); L = []; y0 = P.YARD[2]
    for i in range(13):
        x, z = r.uniform(3.3, 5.6), 1.70; d = np.array([r.normal() * .5, -1.]); Q = [(x - r.normal() * .1, y0 - .16, z - .02), (x, y0 - .02, z + .02), (x, y0 + .045, z - .03)]
        for k in range(int(r.integers(14, 42))): d = d + r.normal(size=2) * .34 + np.array([0, -.10]); d /= np.linalg.norm(d); x += d[0] * .045; z += d[1] * .045; 
        x, z = Q[-1][0], Q[-1][2]; d = np.array([r.normal() * .8, -.6])
        for k in range(int(r.integers(12, 40))):
            d = d + r.normal(size=2) * .30 + np.array([0, -.08]); d /= np.linalg.norm(d); x += d[0] * .045; z += d[1] * .045
            if z < .15: break
            Q.append((x, y0 + .016 + .014 * r.random(), z)); 
            if r.random() < .34: L.append((x + r.normal() * .02, y0 + .035, z - .01))
        b.tube(Q, np.linspace(.0052, .0022, len(Q)), 6, 0, False, wob=.15)
    b.obj('yard_vines', [vm]); t = M.T('yard_dryleaf'); u = t.uv(); n = t.noise(t.pos(), 30., 5, .7); o = t.attr('rnd'); c = t.mix(n, (.23, .145, .070), (.115, .070, .035)); b_ = t.bump(n, .002); sh = t.bsdf(color=c, rough=.8, nrm=b_, spec=.2); lf = t.end(t.lucent(sh, c, .3, b_)); pr = []
    for i in range(5):
        b = C.B(410 + i); a = np.linspace(-2.7, 2.7, 25); R = (.55 + .28 * np.abs(np.cos(a * 1.25)) ** 1.5) * (1 + r.normal(size=25) * .05); q = np.linspace(0, 1, 7)[:, None]; X, Y_ = q * R * np.cos(a), q * R * np.sin(a); cu = r.uniform(.6, 1.3); Z = cu * (.55 * X ** 2 + .8 * np.abs(Y_) ** 1.6) + fbm(X * 3, Y_ * 3, 1., 3, i) * .35; b.grid(np.stack([X * (1 - .25 * cu * np.abs(X)), Y_ * (1 - .35 * cu * np.abs(Y_)), Z], 2)); pr.append(b.obj(f'yard_leaf{i}', [lf]))
    L = np.array(L); n = len(L); C.scatter('yard_vineleaf', pr, L, np.stack([r.uniform(50, 130, n), r.uniform(-40, 40, n), r.uniform(0, 360, n)], 1), r.uniform(.035, .075, n), seed=4)
# 아래 넷은 툇마루 호박(mod_maru.py)의 모양 함수를 옮긴 것
def spl(P, n=8):
    P = np.asarray(P, float); Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); t = np.linspace(0, 1, n, endpoint=False)[:, None]; o = []
    for i in range(1, len(Q) - 2): a, b, c, d = Q[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(o + [P[-1:]])
def st3(*a): return np.stack(np.broadcast_arrays(*a), -1)
def gourd(b, R, h, nr, green, seed):
    """늙은 호박: 갈래 너비와 골 깊이가 제각각, 한쪽이 눌려 납작함. edge = 골, rnd = 덜 익은 푸른 자리"""
    r = b.r; w = 1 + r.normal(size=nr).clip(-1.6, 1.6) * .20; bd = np.concatenate([[0], np.cumsum(w) / w.sum()]) * 2 * math.pi; dp = .45 + 1.15 * r.random(nr); lb = 1 + r.normal(size=nr) * .030; md = (r.random(nr) < .5) * .5; th = np.linspace(0, math.pi, 40); ph = np.linspace(0, 2 * math.pi, 133); T, P = np.meshgrid(th, ph, indexing='ij'); S = np.sin(T); cp, sp = np.cos(P), np.sin(P)
    j = np.mod(P + .055 * np.sin(T * 1.7 + seed) + .07 * C.fbm(st3(cp * 1.6, sp * 1.6, T * .9 + seed), 3, seed) * 2, 2 * math.pi); I = (np.searchsorted(bd, j.ravel(), 'right') - 1).clip(0, nr - 1).reshape(j.shape); u = (j - bd[I]) / (bd[I + 1] - bd[I]); c = 2 * u - 1; bu = np.clip(1 - np.abs(c) ** 2.1, 0, 1) ** .55; gr = 1 - bu; de = dp[I] * (1 - u) + dp[(I + 1) % nr] * u; mi = md[I] * np.exp(-(c / .16) ** 2)
    rr = R * (1 + .075 * C.fbm(st3(cp * .8 + seed, sp * .8, np.cos(T) * .8), 2, seed) * 2) * (1 + (lb[I] - 1) * bu) * (1 - (.135 * de * gr + .018 * mi) * S ** .55) * (1 + .012 * C.fbm(st3(cp * 6, sp * 6, T * 5 + seed), 3, 9) * 2); X, Y = rr * S ** .80 * cp, rr * S ** .80 * sp; ct = np.cos(T); Z = h * np.sign(ct) * np.abs(ct) ** .92 - (.036 * (ct > 0) - .022 * (ct < 0)) * np.exp(-(S / .30) ** 2) - .012 * de * gr * S ** .5 * (ct > 0) * np.exp(-((S - .45) / .3) ** 2); G = np.stack([X, Y, Z], 2)
    q = 1.1 + seed; ax = np.array((math.cos(q), math.sin(q), .10)); s = G @ C.unit(ax); lim = R * .74; o = np.maximum(s - lim, 0); G = G - (o - o / (1 + o / (R * .10)))[..., None] * C.unit(ax); G[..., 2] = np.where(G[..., 2] < -h * .84, -h * .84 + (G[..., 2] + h * .84) * .35, G[..., 2]); G[..., 2] += .010 * G[..., 0] / R
    gd = 1.35; gn = green * np.clip(.75 * C.smooth(cp * math.cos(gd) + sp * math.sin(gd) + .9 * C.fbm(st3(cp * 2, sp * 2, T * 2.), 3, 21) * 2, .30, .95) + .55 * gr * (ct > -.1) * C.smooth(C.fbm(st3(cp * 2.2, sp * 2.2, 5.), 2, 23) * 2, -.2, .3), 0, 1); b.add(G.reshape(-1, 3), C._grid_idx(40, 133)[:, ::-1], np.stack([P * R, T * h * 1.5], 2).reshape(-1, 2), np.clip(gr * (.45 + .6 * de), 0, 1).ravel(), gn.ravel(), 0); return G[0].mean(0)
def kkokji(b, o, ln, bend, tw):
    """호박 꼭지: 마른 나무처럼 다섯 모로 골지고 비틀린 자루. 밑은 별 모양으로 퍼지고 끝은 잘린 자리"""
    r = b.r; C_ = spl([(0, 0, -.006), (.002, .001, ln * .25), (bend * .25, .004, ln * .58), (bend, .010, ln * .92)], 9); n = len(C_); u = np.linspace(0, 1, n); a = np.linspace(0, 2 * math.pi, 71); T = C.unit(np.gradient(C_, axis=0)); F = C.frame(T, (0, 1, 0)); R = np.interp(u, [0, .10, .24, .55, .86, 1], [.0400, .0255, .0155, .0112, .0128, .0145])[:, None]; aa = a[None] + tw * u[:, None]; rg = (.5 + .5 * np.cos(5 * aa + .5 * np.sin(aa))) ** 1.4; Q = R * (.70 + .42 * rg) * (1 + .16 * C.fbm(st3(np.cos(aa) * 2, np.sin(aa) * 2, u[:, None] * 5), 3, 7) * 2)
    G = C_[:, None] + F[:, None, :, 1] * (Q * np.cos(a))[..., None] + F[:, None, :, 2] * (Q * np.sin(a))[..., None]; e = np.clip(1 - rg * 1.3, 0, 1) * np.ones_like(Q); cap = [G[-1] * (1 - k) + C_[-1] * k + T[-1] * z for k, z in ((.10, .0010), (.35, .0006), (.70, -.0016), (1., -.0026))]; G = np.concatenate([G, np.array(cap)]); e = np.concatenate([e, np.array([.1, .25, .7, .9])[:, None] * np.ones((1, 71))]); L = np.concatenate([u * ln, ln + np.arange(1, 5) * .003]); b.grid(G + o, st3(L[:, None], a[None] * .014)[..., :2], 1, edge=e, rnd=.5)
def pumpkin():
    """담 위에 올려 둔 늙은 호박"""
    t = M.T('yard_hobak'); p = t.objco(); e = t.attr('edge'); gn = t.attr('rnd'); z = t.xyz(p)[2]; n, m, f = t.noise(p, 8., 6, .65), t.noise(p, 34., 6, .72), t.noise(p, 150., 4, .7); k = t.mix(n.step(.34, .66), (.260, .098, .020), (.150, .072, .020)); k = t.mix(m.step(.50, .62) * .4, k, (.085, .042, .016)); k = t.mix(gn * .5, k, (.075, .070, .028)); bl = (e.step(.10, .55) * .9 + (m - .5) * 1.5 + (f - .5) * .7).step(.15, .95); k = t.mix(bl * .35, k, (.260, .190, .110)); k = t.mix(e.step(.62, 1.) * .65, k, (.055, .028, .012)); k = t.mix(t.rng(z + (n - .5) * .12, -.10, -.03, .75, 0.), k, (.045, .032, .020)); mt = t.done(color=k, rough=(.58 + (n - .5) * .16 + bl * .10).clamp(), spec=.32, bump=[(n, .0035), (m, .0020), (f, .0006)])
    t = M.T('yard_hkk'); p = t.objco(); e = t.attr('edge'); n = t.noise(p, 55., 5, .65); k = t.mix(n, (.190, .150, .098), (.095, .072, .045)); k = t.mix(e.step(.25, .9) * .8, k, (.030, .022, .015)); st_ = t.done(color=k, rough=.85, spec=.2, bump=(n, .0014)); b = C.B(420); o = gourd(b, .162, .100, 11, .25, 7); kkokji(b, o, .072, .030, 1.9); tl = (5, -4, 40); W = np.concatenate(b.V) @ C.rot(*tl).T; b.obj('yard_hobak', [mt, st_], (-4.42, P.YARD[2] - .15, 1.462 - W[:, 2].min()), tl, angle=70)
# ================================================================
def build():
    global C, M, P
    from lib import core as C_, mats as M_
    import plan as P_
    C, M, P = C_, M_, P_
    x0, x1, y0, y1 = P.YARD; g0, g1 = P.GATE; ground(); litter()
    blk = cement_mat('yard_block', 'gravel_concrete_02', .8, (.955, 1., .92), val=1.14, sat=.30); mor = cement_mat('yard_mortar', 'dirty_concrete', 1.2, (.84, .865, .80), val=.92, sat=.6); pla = cement_mat('yard_plaster', 'worn_mossy_plasterwall', 1.9, (.97, 1., .90), val=1.06, sat=.6, wash=.42, blue=.10); cap = cement_mat('yard_cap', 'dirty_concrete', 1.1, (.78, .81, .73), top=1.9, val=.85, sat=.6, black=.85, mossy=.4); pil = cement_mat('yard_pillar', 'worn_mossy_plasterwall', 1.6, (.97, .99, .88), top=2.0, val=1.0, sat=.6, wash=.30)
    ch = lambda n, s, c, j: {(int(a), int(b_)) for a, b_ in zip(np.random.default_rng(s).integers(1, c, n), np.random.default_rng(s + 1).integers(0, j, n))}
    L = x1 - (g1 + .15) + .15; block_wall('yard_wallS', (g1 + .15, y0, 0), 0, L, 11, [blk, mor, pla, cap], patch=((-.2, 1.5, -.1, 1.62, 21), (3.0, 4.4, -.1, .75, 23), (6.1, 8.6, .7, 1.62, 25)), miss=ch(11, 5, 20, 8))
    Le = 1.0 - y0; block_wall('yard_wallE', (x1, y0, 0), 90, Le, 12, [blk, mor, pla, cap], patch=((1.6, 4.2, -.1, 1.0, 31), (6.3, 8.0, .3, 1.62, 33)), miss=ch(9, 9, 26, 8))
    stn = stone_mat('yard_stone', .8, .60, .50); mud = mud_mat(); Hs = lambda x: 1.44 + .05 * np.sin(np.asarray(x) * 1.3) + .03 * np.sin(np.asarray(x) * 3.1); Ls = g0 - .15 - x0 + .25; stone_wall('yard_wallSW', (x0 - .25, y0 + .03, 0), 0, Ls, 13, [stn, mud], Hs); Hw = lambda x: 1.42 + .06 * np.sin(np.asarray(x) * .8 + 2.) + .03 * np.sin(np.asarray(x) * 2.7); stone_wall('yard_wallW', (x0, 1.0, 0), -90, 1.0 - y0 + .2, 14, [stn, mud], Hw, dense=5.75)
    sl = slate_mat(); slates('yard_slates', (x0 - .25, y0 + .03, 0), 0, Ls, 15, Hs, sl, stn); giwa('yard_giwa', (x0, 1.0, 0), -90, 1.0 - y0 + .1, 16, Hw, giwa_mat(), mud)
    gate(pil, cap); mailbox(); leaning(); vine(); pumpkin()
