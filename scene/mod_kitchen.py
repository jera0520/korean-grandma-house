"""mod_kitchen.py — 부엌 속: 부뚜막·아궁이 불·가마솥과 김·그을은 벽·장작·할머니 자리·살림. 자리 숫자는 plan.py, 그림은 tex/kitchen/make_tex.py, 불은 tex/kitchen/make_fire.py."""
import bpy, os, math, json, time, traceback, numpy as np
from lib import core as C, mats as M, light
from lib.core import B, fbm, smooth as sm
from plan import *
O = C.OWN + '/kitchen/'; SX0, SX1, SY0, SY1, SZ = STOVE; X0, X1, Y0, Y1 = -6.2, -3.4, .12, 4.5; FY, CY = SOT[0][1], SOT[1][1]      # 불 있는 아궁이, 식은 아궁이
def f2(X, Y, f=1., o=3, s=0, z=0.): return 2 * fbm(np.stack(np.broadcast_arrays(np.asarray(X, float) * f, np.asarray(Y, float) * f, z), -1), o, s)      # 대략 -1~1
def png16(p):
    """우리 높이 그림(16비트) → 미터 배열(위가 0행)"""
    im = M.image(p, True); w, h = im.size; a = np.empty(w * h * im.channels, 'f4'); im.pixels.foreach_get(a); return (a.reshape(h, w, im.channels)[::-1, :, 0] * 65535 - 32768) / 1e6
def bil(A, r, c):
    h, w = A.shape; r, c = np.clip(r, 0, h - 1.001), np.clip(c, 0, w - 1.001); i, j = r.astype(int), c.astype(int); a, b = r - i, c - j; return A[i, j] * (1 - a) * (1 - b) + A[i, j + 1] * (1 - a) * b + A[i + 1, j] * a * (1 - b) + A[i + 1, j + 1] * a * b
def nets(D, o, h):
    """거리장 D(nx,ny,nz)의 0면을 네모 면으로(surface nets). o 첫 점, h 간격"""
    S = D < 0; nx, ny, nz = D.shape; c = np.zeros((nx - 1, ny - 1, nz - 1), 'u1'); cs = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    for i, j, k in cs: c += S[i:nx - 1 + i, j:ny - 1 + j, k:nz - 1 + k]
    I = np.argwhere((c > 0) & (c < 8)); idx = np.full(c.shape, -1, 'i4'); idx[tuple(I.T)] = np.arange(len(I)); v = {q: D[I[:, 0] + q[0], I[:, 1] + q[1], I[:, 2] + q[2]] for q in cs}; P = np.zeros((len(I), 3)); n = np.zeros(len(I))
    for a in cs:
        for ax in range(3):
            if a[ax]: continue
            b = list(a); b[ax] = 1; b = tuple(b); f = (v[a] < 0) != (v[b] < 0); t = v[a][f] / (v[a][f] - v[b][f]); q = np.tile(np.array(a, float), (f.sum(), 1)); q[:, ax] = t; P[f] += q; n[f] += 1
    V = (I + P / n[:, None]) * h + np.asarray(o); F = []
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3; s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[ax] = slice(0, -1); s1[ax] = slice(1, None); s0[u] = s1[u] = s0[w] = s1[w] = slice(1, -1); A, Bq = S[tuple(s0)], S[tuple(s1)]
        for sg, m in ((0, A & ~Bq), (1, ~A & Bq)):
            E = np.argwhere(m); 
            if not len(E): continue
            E[:, u] += 1; E[:, w] += 1; q = []
            for du, dw in ((-1, -1), (0, -1), (0, 0), (-1, 0)): e = E.copy(); e[:, u] += du; e[:, w] += dw; q.append(idx[tuple(e.T)])
            q = np.stack(q, 1); F.append(q if sg == 0 else q[:, ::-1])
    return V, np.concatenate(F)
def grid3(lo, hi, h): ax = [np.arange(a, b + h, h, dtype='f4') for a, b in zip(lo, hi)]; return np.meshgrid(*ax, indexing='ij')
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def cap3(P, a, b, r0, r1=None):
    """캡슐 거리"""
    a, b = np.asarray(a, 'f4'), np.asarray(b, 'f4'); r1 = r0 if r1 is None else r1; d = b - a; t = np.clip(sum((P[i] - a[i]) * d[i] for i in range(3)) / max(d @ d, 1e-9), 0, 1); return np.sqrt(sum((P[i] - a[i] - d[i] * t) ** 2 for i in range(3))) - (r0 + (r1 - r0) * t)
def ringp(c, R, r, b, mat=0, k=8, n=40, R2=None, rot=None):
    a = np.linspace(0, 2 * np.pi, n + 1); P = np.stack([R * np.cos(a), (R2 or R) * np.sin(a), a * 0], 1); P = P if rot is None else P @ rot.T; b.tube(P + np.asarray(c, float), r, k, mat, False)
# ================================================================ 재질
def m_own2(name, base, wh, inner=None, fine=.0004, hk=1.):
    """우리가 그린 그림(색·반들·16비트 높이) + 잔 모래결"""
    t = M.T(name); u = t.uv(); v = t.map(u, (1. / wh[0], 1. / wh[1], 1.)); c = t.tex(O + base + '_c.png', v, ext='EXTEND'); r = t.tex(O + base + '_r.png', v, True, ext='EXTEND'); h = t.tex(O + base + '_h.png', v, True, ext='EXTEND'); p = t.pos(); g, f = t.noise(p, 420., 3, .7), t.noise(p, 130., 4, .65)
    c = t.mul(c, t.gray(g * .55 + f * .35 + .56)); return t, c, r, h, g, f, p
SKC = tuple(float(q) for q in os.environ.get('SKC', '.30,.21,.14').split(','))      # 아궁이 둘레 옅은 그을음
RIM = float(os.environ.get('RIM', '.045'))
SOOT = float(os.environ.get('SOOT', '1.'))      # 아궁이 둘레 그을음의 바닥값 배수(0이면 고침 5까지의 새까만 판)
FRV = float(os.environ.get('FRV', '.55'))
STN = tuple(float(q) for q in os.environ.get('STN', '.50,.43,.34').split(','))      # 앞면에 드러난 돌만 어둡고 누렇게(12-26 14:56: 처음 보는 눈 둘이 「허옇게 번진 돌, 녹은 바위」를 꼽음). 돌은 그림에서 빨강/파랑 비가 1.36 아래라 흙(1.6~)과 갈린다
def m_stove():
    t, c, r, h, g, f, p = m_own2('kitchen_stove', 'stove', (2.6, 1.3)); r0_, _, b0_ = t.xyz(c); stn = 1. - (r0_ / (b0_ + .002)).step(1.36, 1.58); x, y, z = t.xyz(p); n = t.noise(p, 9., 5, .65); q = (t.attr('edge') + (n - .5) * .5).step(.12, .55); jb = t.rng(x, -4.208, -4.188) * t.rng(t.math('ABSOLUTE', y - FY), .25, .19) * t.rng(z, .34, .29); q = q.max(jb); hot = t.rng(x, -4.19, -4.02) * t.rng(t.math('ABSOLUTE', y - FY), .30, .22); blk = t.mix(f, (.0040, .0024, .0014), (.0150, .0090, .0052)); blk = t.mix(hot * n.step(.42, .62) * .75, blk, (.040, .0125, .0055)); sk = t.rng(t.math('ABSOLUTE', y - FY + .02), .36, .15) * t.rng(z + (n - .5) * .10, .50, .37) * t.rng(z, .15, .24) * (f * .5 + n * .8).step(.30, .62); c = t.mix(sk, c, t.mul(c, SKC)); blk = t.mul(blk, t.gray(1. - jb * t.rng(n, .35, .62, .92, .45))); c = t.mix(q, t.mul(t.mul(c, (.77, .71, .63)), t.gray((t.xyz(c)[0] * (1. / .245)).max(.10) ** .85)), blk)
    s1, s2, s3 = t.xyz(t.mix((f * .55 + n * .45).step(.30, .72), tuple(SOOT * q_ for q_ in (.018, .0120, .0082)), tuple(SOOT * q_ for q_ in (.080, .054, .037)))); r_, g_, b_ = t.xyz(c); c = t.vec(r_.max(s1), g_.max(s2), b_.max(s3))      # 그을음 바닥값: 칠 그림의 검정이 두 번 눌려 새까매지던 것(실물 위턱은 가운데 64, 우리는 8이었다)
    r_, g_, b_ = t.xyz(c); ap = (r_ / (b_ + .004)).step(2.6, 4.2); c = t.mix(ap * .75, c, t.mul(t.hsv(c, .5, .62, .80), (.96, 1., 1.02))); fr = t.rng(x, -4.150, -4.190) * t.rng(z + (n - .5) * .05, .465, .395); c = t.mix(fr, c, t.mul(c, t.gray(t.rng(z + (n - .5) * .22, .02, .40, FRV * .62, FRV)))); tp = t.rng(z + (n - .5) * .02, .425, .450); c = t.mix(tp, c, t.mul(t.mul(c, (.60, .57, .54)), t.gray(t.rng(t.noise(p, 3.1, 5, .62), .34, .62, .58, 1.12) * t.rng(y, .85, 1.75, .55, 1.)))); ry = t.math('ABSOLUTE', y - FY) - .150 + (n - .5) * .045 + (f - .5) * .02; bk = t.rng(ry, RIM, -.004) * t.rng(z - .270 + (n - .5) * .020, .010, -.004) * t.rng(x, -3.92, -4.06); c = t.mix(bk * .92, c, t.mix((f * .6 + n * .5).step(.35, .75), (.022, .009, .004), (.150, .070, .030))); c = t.mix(stn * fr, c, t.mul(c, STN)); iq = 1. - q; return t.done(color=c, rough=(r + (g - .5) * .2 + q * .5).clamp(), bump=[(h * iq, .0655), (n * q, .030), (f * q, .012), (g, .0013), (f, .0022)], spec=(.26 - (jb.max(q) * 1.6 + sk * .95).clamp() * .26).clamp())
def soot_base(t, p, top=2.0, val=1.):
    """그을은 흙벽(부엌 온 데 같이 쓰는 셈)"""
    x, y, z = t.xyz(p); n, m, f = t.noise(p, 1.7, 7, .62), t.noise(p, 11., 6, .65), t.noise(p, 160., 4, .7); s = t.xyz(t.hsv(t.tex(M.ph('worn_plaster_wall', 'diff'), t.map(p, .55), box=True), .5, 0., 1.))[0]; h = t.tex(M.ph('clay_plaster', 'disp'), t.map(p, .8), True, box=True)
    c = t.mix((n * .7 + s * .5).step(.35, .85), (.084 * val, .055 * val, .028 * val), (.170 * val, .124 * val, .068 * val)); fa = (n * .75 + m * .42).step(.665, .685); c = t.mix(fa, c, t.mix(m, (.13, .072, .036), (.23, .14, .076))); c = t.mul(c, t.gray(f * .5 + .74)); wet = t.rng(z + (n - .5) * .5, .10, .50, 1., 0.); c = t.mix(wet * .7, c, t.mul(c, (.52, .44, .36)))
    so = t.rng(z + (n - .5) * 1.25 + (m - .5) * .25, .75, top - .3, 0., 1.); c = t.mix(so * .95, c, t.mix(m.step(.5, .75), (.0125, .0078, .0040), (.034, .0205, .0095))); st = t.noise(t.map(p, (7., 7., .5)), 1., 4, .6).step(.56, .7) * t.rng(z, 2.6, 1.0, .2, 1.); c = t.mix(st * .35, c, t.mul(c, (.5, .47, .44)))
    ck = t.voro(t.map(t.n('ShaderNodeVectorMath', {0: p, 1: t.vec(m * .2, n * .2, n * .3)}, operation='ADD'), 1.3), 1., 'DISTANCE_TO_EDGE'); ck = (1. - ck.step(.0015, .009)) * t.noise(p, 2.1, 3).step(.5, .62); c = t.mix(ck * .8, c, (.012, .010, .008)); return c, (t.rng(m, .2, .8, .68, .95, False) - so * .20).clamp(), h * .6 + m * .5 - fa * .35 - ck * .7, f, so
def m_wall():
    t = M.T('kitchen_wall'); p = t.pos(); c, r, h, f, so = soot_base(t, p); return t.done(color=c, rough=r, bump=[(h, .012), (f, .0009)], spec=so * -.195 + .22)
def m_east():
    """부뚜막 뒤 벽: 그린 그림을 가운데에, 둘레는 온 벽과 같은 셈으로 이어 준다"""
    t, c, r, h, g, f, p = m_own2('kitchen_east', 'wall', (3.2, 1.6)); x, y, z = t.xyz(p); c2, r2, h2, f2_, so = soot_base(t, p); r_, g_, b_ = t.xyz(c); c = t.mix((r_ / (b_ + .004)).step(2.3, 3.6) * .8, c, t.mul(t.hsv(c, .5, .55, .72), (.95, 1., 1.03))); n = t.noise(p, 4., 5, .65) - .5; e = t.rng(y + n * .4, .42, .80) * t.rng(y + n * .4, 3.42, 3.05) * t.rng(z + n * .35, 1.90, 1.55); return t.done(color=t.mix(e, c2, t.mul(t.mul(c, (.40, .380, .345)), t.gray(t.rng(z + n * .35, .56, 1.10, 1., .15) * t.rng(z, .95, 1.35, .50, .78)))), rough=r2 + (r - r2) * e, bump=[(h * e, .0655), (h2 * (1. - e), .012), (g, .0006), (f, .001)], spec=t.rng(z, .7, 1.3, .22, .05))
def m_floor():
    t = M.T('kitchen_floor'); p = t.pos(); x, y, z = t.xyz(p); v = t.map(t.vec(x + 5.30, y - .70, 0.), (1. / 1.4, 1. / 2.05, 1.)); a = t.tex(O + 'floor_c.png', v, ext='CLIP'); al = M.K(t, a.s.node.outputs[1]); r = t.tex(O + 'floor_r.png', v, True, ext='EXTEND'); h = t.tex(O + 'floor_h.png', v, True, ext='EXTEND')
    n, m, f, g = t.noise(p, 1.6, 6, .6), t.noise(p, 12., 6, .65), t.noise(p, 140., 4, .7), t.noise(p, 420., 3, .7); s = t.tex(M.ph('dirt_floor', 'diff'), t.map(p, .8), box=True); sh = t.tex(M.ph('dirt_floor', 'disp'), t.map(p, .8), True, box=True); b = t.mul(t.hsv(s, .5, .84, .60), (.66, .55, .41)); b = t.mix(n.step(.3, .7) * .6, b, t.mul(b, (.55, .50, .46))); ce = (n * .8 + m * .3).step(.60, .625); b = t.mix(ce * .55, b, t.mix(m, (.084, .066, .044), (.165, .134, .088)))
    c = t.mix(al, b, a); md = t.math('SQRT', (x + 4.16) * (x + 4.16) + (y - FY) * (y - FY) * .8); c = t.mul(c, t.gray((g * .55 + f * .4 + .53) * .34 * t.rng(md + (m - .5) * .16, .12, .52, .30, 1.))); wk = t.math('SQRT', (x + 4.75) * (x + 4.75) + (y - .5) * (y - .5) * .35).step(1.1, .3); R = t.rng(m, .25, .75, .66, .94, False) - wk * .16; R = R + (r - R) * al
    return t.done(color=c, rough=(R + (g - .5) * .15).clamp(), bump=[(h * al, .0655), ((sh * .7 + ce * .3) * (1. - al), .010), (m, .004), (f, .0014), (g, .0006)], spec=.16)
def m_wood(name, c0=(.020, .016, .013), c1=(.060, .044, .032), rough=(.35, .8), tex='rough_wood', gloss=.0, size=.8, dus=.0, spec=.13):
    """부엌 나무: 연기와 손때로 검게 결은 것"""
    t = M.T(name); u = t.uv(); r = t.attr('rnd'); v = t.map(t.n('ShaderNodeVectorMath', {0: u, 1: t.vec(r * 13.1, r * 7.7, 0.)}, operation='ADD'), 1. / size, 90.); s = t.xyz(t.hsv(t.tex(M.ph(tex, 'diff'), v), .5, 0., 1.))[0]; h = t.tex(M.ph(tex, 'disp'), v, True) if M.ph(tex, 'disp') else s; p = t.pos(); n, f = t.noise(p, 6., 6, .65), t.noise(p, 200., 3); c = t.mix((s * 1.6 + n * .4 - .1).clamp(), c0, c1); e = t.attr('edge'); c = t.mix(e * n.step(.4, .7) * .55, c, tuple(q * 2.2 for q in c1)); c = M.dust(t, c, dus) if dus else c; return t.done(color=c, rough=(t.rng(n, .2, .8, rough[0], rough[1], False) + (f - .5) * .12).clamp(), bump=[(h, .003), (f, .0004)], coat=gloss, crough=.45, spec=spec)
SOOTX = (-4.52, -4.19)
WTINT = [float(q) for q in os.environ.get('WTINT', '.80,.43,.06').split(',')]
LSPEC = float(os.environ.get('LSPEC', '.0')); WCHAR = float(os.environ.get('WCHAR', '.85'))
def burn(t, c, h, b, p, r):
    """장작이 탄 자리: b 0(성함)~1(다 탐). 눌은 갈색 → 숯(네모로 갈라짐) → 흰 재 → 틈의 붉은 숯불"""
    n, m = t.noise(p, 34., 5, .65), t.noise(p, 190., 3, .7); k = b + (n - .5) * .34; wx = t.xyz(p)[0]; c = t.mix(t.rng(wx + (n - .5) * .10, -4.50, -4.30), c, t.mul(c, tuple(WTINT))); c = t.mix(t.rng(wx + (n - .5) * .16, -4.42, -4.27) * WCHAR, c, (.030, .013, .004)); deep = t.rng(wx, -4.27, -4.17); sm_ = (t.rng(wx, *SOOTX) * 1.15 + (n - .5) * 1.1 + (m - .5) * .5).clamp() * t.rng(wx, -4.60, -4.44); c = t.mix(sm_ * .88, c, t.mix(m, (.020, .0145, .0105), (.058, .040, .027))); sc = k.step(.06, .40); ch = k.step(.34, .56); as_ = (k * .55 + (n - .5) * 1.1 + (m - .5) * .40).step(.60, .86); u = t.uv(); vo = t.voro(t.map(t.n('ShaderNodeVectorMath', {0: u, 1: t.vec(n * .030, m * .010 + n * .02, 0.)}, operation='ADD'), (46., 88., 1.)), 1., 'DISTANCE_TO_EDGE'); gap = (1. - vo.step(.01, .20)) * (m * .7 + n * .6).step(.42, .75); c = t.mix(sc * .9, c, t.mul(c, (.30, .19, .12))); c = t.mix(ch, c, t.mix(m, (.0085, .0075, .0070), (.026, .023, .021))); c = t.mix(as_ * ch * t.rng(deep, 0., 1., .62, .10, False), c, t.mix(m, (.15, .143, .132), (.40, .385, .36))); H = h * (1. - ch) - gap * ch * .9 + m * .15
    hot = k.step(.58, .95) * (gap * .45 + (n * .8 + m * .35).step(.48, .80) * .8).clamp() * t.noise(p, 9., 4, .6).step(.42, .66); return c, H, ch, hot
def m_split(name='kitchen_split', val=1.):
    """쪼갠 참나무 속: 곧은 결, 뜯긴 올, 묵어 잿빛 도는 자리. edge = 탄 정도"""
    t = M.T(name); u = t.uv(); x, y, _ = t.xyz(u); r = t.attr('rnd'); b = t.attr('edge'); p = t.objco(); a = t.noise(t.vec(x * 3.2 + r * 40., y * 230., r * 9.), 1., 5, .62, .25); g = t.noise(t.vec(x * 9. + r * 20., y * 700., 0.), 1., 3, .6); n = t.noise(t.vec(x * 5., y * 16., r * 30.), 1., 5, .6); c = t.mix(a.step(.28, .72), (.120, .078, .043), (.285, .205, .122)); c = t.mix(t.noise(t.vec(x * 1.6 + r * 9., y * 24., r * 50.), 1., 3, .5, .4).step(.46, .66) * .60, c, t.mul(c, (.58, .44, .34))); c = t.mix(g.step(.52, .72) * .55, c, (.070, .046, .028)); kn = t.voro(t.vec(x * 3.1 + r * 17., y * 9., r * 5.), 1.); c = t.mix(kn.step(.20, .05) * .8, c, (.045, .024, .013))
    old = (t.noise(t.vec(x * 2.3 + r * 60., y * 11., r * 21.), 1., 6, .68) * .9 + r * .45 - .12).step(.40, .62); c = t.mix(old * .80, c, t.mix(a.step(.3, .7), (.075, .068, .060), (.205, .188, .162))); c = t.mix(n.step(.40, .70) * .7, c, t.mul(c, (.50, .46, .43))); c = t.mul(c, t.gray(t.rng(r, 0., 1., .70 * val, 1.10 * val, False))); c, H, ch, hot = burn(t, c, a + g * .5, b, t.pos(), r); return t.done(color=c, rough=(.76 + g * .2 - ch * .1).clamp(), bump=[(H, .0052), (g, .0009)], spec=LSPEC, emit=HOT(t, hot), estr=(hot ** 1.6) * EMB)
HOT = lambda t, h: t.ramp(h, (0., (.60, .022, .0008)), (.5, (1., .085, .0030)), (1., (1., .235, .018)))
def m_bark(name='kitchen_bark', val=1.):
    t = M.T(name); u = t.uv(); r = t.attr('rnd'); b = t.attr('edge'); v = t.map(t.n('ShaderNodeVectorMath', {0: u, 1: t.vec(r * 3.1, r * 5.7, 0.)}, operation='ADD'), 2.6, 90.); s = t.hsv(t.tex(M.ph('bark_brown_02', 'diff'), v), .47, .42, .95); h = t.tex(M.ph('bark_brown_02', 'disp'), v, True); c = t.mul(s, (.95, .82, .70)); n = t.noise(t.objco(), 7., 5); c = t.mix(n.step(.5, .75) * .5, c, (.21, .20, .180)); c = t.mul(c, t.gray(t.rng(r, 0., 1., .62 * val, .95 * val, False))); c, H, ch, hot = burn(t, c, h * 1.4, b, t.pos(), r); return t.done(color=c, rough=.88, bump=(H, .009), spec=LSPEC, emit=HOT(t, hot), estr=(hot ** 1.6) * EMB)
def m_logend(name='kitchen_logend', val=1.):
    """장작 마구리: 나이테와 방사 금, 톱 자국"""
    t = M.T(name); u = t.uv(); x, y, _ = t.xyz(u); r = t.attr('rnd'); b = t.attr('edge'); d = t.math('SQRT', x * x + y * y); n = t.noise(t.vec(x + r * 9., y, 0.), 28., 4, .6); g = t.math('SINE', (d + (n - .5) * .007) * 1500.) * .5 + .5; an = t.math('ARCTAN2', y, x); ck = t.noise(t.vec(an * 1.9, r * 30., d * 5.), 1.5, 2, .5).step(.655, .69) * d.step(.004, .020); sw = t.noise(t.vec(x * 40., y * 700., r), 1., 3); c = t.mix(g * .85 + n * .25, (.115, .064, .032), (.34, .235, .135)); c = t.mix(d.step(.0, .05), t.mul(c, (.72, .62, .55)), c); c = t.mul(c, t.gray(sw * .5 + .74)); c = t.mix(n.step(.4, .7) * .5, c, t.mul(c, (.6, .6, .62))); c = t.mix(ck, c, (.022, .015, .010)); c = t.mul(c, t.gray(t.rng(r, 0., 1., .75 * val, 1.05 * val, False))); c, H, ch, hot = burn(t, c, g * .2 + sw * .5 - ck * 2., b, t.pos(), r); return t.done(color=c, rough=.85, bump=(H, .0022), spec=LSPEC, emit=(1., .085, .003), estr=(hot ** 1.6) * EMB)
EMB = float(os.environ.get('EMB', '.008'))
IRS, IRR, IRK, IRC = [float(q) for q in os.environ.get('IRON', '.032,-.06,.11,.022').split(',')]      # 무쇠 반사, 거칠기 더하기, 물자국
def m_iron(name='kitchen_iron', lid=False, base=0.):
    """무쇠: 기름 먹어 반들한 검정, 돌려 깎은 결, 녹 기운, 흘러 마른 흰 물자국, 먼지"""
    t = M.T(name); p = t.objco(); x, y, z = t.xyz(p); rr = t.math('SQRT', x * x + y * y); an = t.math('ARCTAN2', y, x); n, m, f = t.noise(p, 7., 6, .65), t.noise(p, 46., 5, .7), t.noise(p, 330., 4, .7); tl = t.noise(t.vec(rr * 260. if lid else z * 260., an * .35, 0.), 1., 3, .6)
    c = t.mix((n * .6 + m * .5).step(.35, .75), (.0125, .0102, .0080), (.047, .037, .028)); c = t.mix((n * .7 + m * .6).step(.66, .86) * .6, c, (.082, .046, .026)); c = t.mix((m * .7 + f * .4).step(.60, .74) * .55, c, (.120, .100, .076))
    if lid: e = (t.rng(rr, .19, .262) * .8 + (n * .8 + m * .5).step(.70, .92) * .7).clamp() * m.step(.38, .62); c = t.mix(e * .22, c, (.17, .155, .13)); ss = t.noise(t.vec(an * 2.2, rr * 420., 3.), 1., 2).step(.66, .72) * n.step(.5, .62); c = t.mix(ss * .22, c, (.22, .20, .17)); R = .30 + n * .26 + (m - .5) * .5 + e * .22 + (f - .5) * .2
    else:
        s = t.noise(t.vec(an * 30. + (n - .5) * 1.5, z * 2.6, 0.), 1., 5, .68).step(.54, .68) * t.noise(t.vec(an * 4., 7., z * 6.), 1., 3).step(.30, .55) * t.rng(z, base + .15, base + .10); c = t.mix(s * (m * 1.1 + .1).clamp() * .85, c, t.mix(m, (.12, .10, .076), (.34, .31, .255))); s2 = t.noise(t.vec(an * 26., z * .8, 5.), 1., 4, .6).step(.60, .70) * t.rng(z, base + .125, base + .02); c = t.mix(s2 * .8, c, (.14, .062, .026)); lo = t.rng(z + (m - .5) * .05 + (n - .5) * .03, base + .075, base + .0); c = t.mix(lo * .85, c, t.mix(m, (.048, .029, .018), (.17, .125, .085))); R = .32 + n * .26 + (m - .5) * .46 + (f - .5) * .2 + s * .25 + lo * .3
    c = M.dust(t, t.mul(c, tuple(IRC * q for q in (1.02, 1., .97))), .003, (.20, .18, .155)); rg = t.noise(t.vec(an * .8, rr * 300., 9.), 1., 2).step(.60, .70) * m.step(.35, .62) if lid else None; c = t.mix(rg * .16 + ss * .30, c, (.060, .056, .049)) if lid else t.mix(s * n.step(.38, .62) * (m * 1.1 + .1).clamp() * IRK, c, (.070, .064, .054)); return t.done(color=c, rough=(R + IRR).clamp().max(.22), bump=[(tl, .0011), (m, .0024), (f, .0009), (n, .003)], spec=IRS, coat=.0, crough=.4)
def m_stone(name='kitchen_stone', soot=True):
    t = M.T(name); p = t.pos(); s = t.hsv(t.tex(M.ph('rock_boulder_dry', 'diff'), t.map(p, 1.3), box=True), .5, .7, .8); h = t.tex(M.ph('rock_boulder_dry', 'disp'), t.map(p, 1.3), True, box=True); n, m = t.noise(p, 12., 6, .65), t.noise(p, 90., 4, .7); c = t.mul(s, (.80, .70, .60)); z = t.xyz(p)[2]; k = (t.rng(z, .385, .33) + (n - .5) * .9).clamp(); c = t.mix(k * .97, c, t.mix(m, (.0095, .0082, .0075), (.036, .030, .026))) if soot else c; return t.done(color=c, rough=(.72 + (m - .5) * .3).clamp(), bump=[(h, .012), (m, .0016)], spec=.35)
def m_char():
    """숯과 재: orand마다 붉은 정도가 다르다"""
    t = M.T('kitchen_char'); p = t.objco(); r = t.orand(); w = t.pos(); n, m = t.noise(p, 60., 4, .65), t.noise(p, 260., 3, .7); up = t.xyz(t.nrm())[2]; c = t.mix(m, (.008, .007, .007), (.034, .031, .029)); a = (up * .45 + (n - .5) * 1.5 + r * .5).step(.35, .75); x, y, z = t.xyz(w); ins = t.rng(x, -4.26, -4.14); c = t.mix(a * t.rng(ins, 0., 1., .75, .22, False), c, t.mix(m, (.085, .080, .074), (.24, .23, .212))); near = t.math('SQRT', (x + 3.98) * (x + 3.98) * .75 + (y - FY) * (y - FY)).step(.23, .05); hot = near * (1. - a * .75) * (n * .8 + r * .55).step(.42, .85); return t.done(color=c, rough=.92, bump=(n + m * .5, .003), spec=.2, emit=HOT(t, hot), estr=(hot ** 1.5) * EMB * 1.6)
# ================================================================ 1 껍데기
def ceil_z(y): return 3.62 - .31 * np.abs(np.asarray(y, float) - 2.3)
def shell():
    b = B(1); wob = lambda A, Z, s: .016 * f2(A, Z, 1.2, 3, s) + .005 * f2(A, Z, 6., 3, s + 1); wm, em = m_wall(), m_east()
    def side(x, sg, seed, mat, uv=None):
        y = np.linspace(Y0 - .02, Y1 + .02, 200); v = np.linspace(0, 1, 170)[:, None]; Yy = np.broadcast_to(y, (170, 200)); Zz = v * (ceil_z(y) + .04); P = np.stack([x + sg * wob(Yy, Zz, seed), Yy, Zz], 2); b.grid(P, np.stack([3.5 - Yy, Zz - .35], 2), mat, rnd=.5, flip=sg > 0)
    side(X1, 1, 5, 1); side(X0, 1, 9, 0); V = b.V[-1]; b.F[-1] = b.F[-1][:, ::-1]      # 서쪽 벽은 +x를 본다
    def cross(y, seed, holes, flip):
        X = sorted({X0 - .02, X1 + .02, *[q for h in holes for q in h[:2]]}); Z = sorted({0., 3.0, *[q for h in holes for q in h[2:]]})
        for a, c in zip(X, X[1:]):
            for e, f in zip(Z, Z[1:]):
                if any(h[0] - 1e-6 <= a and c <= h[1] + 1e-6 and h[2] - 1e-6 <= e and f <= h[3] + 1e-6 for h in holes): continue
                x = np.linspace(a, c, max(3, int((c - a) / .03))); z = np.linspace(e, f, max(3, int((f - e) / .03))); XX, ZZ = np.meshgrid(x, z); b.grid(np.stack([XX, y + wob(XX, ZZ, seed), ZZ], 2), np.stack([XX, ZZ], 2), 0, rnd=.5, flip=flip)
    cross(Y0 + .005, 13, [(KDOOR[0] - .10, KDOOR[1] + .10, 0., KDOOR[3] + .12)], True); cross(Y1, 17, [WIN], False); b.obj('kitchen_walls', [wm, em])
    b = B(2); d = [(X0 - .05, X1 + .05)]; sl = M.pbr('kitchen_soot', 'brown_mud_dry', 1.2, 'world', val=.055, sat=.95, rough=(.8, .98), bump=.012, spec=.04); wd = m_wood('kitchen_raft', (.0055, .0041, .0030), (.015, .0105, .0066), (.75, .98), spec=.05)
    y = np.linspace(Y0 - .03, Y1 + .03, 90); x = np.linspace(X0 - .05, X1 + .05, 70); XX, YY = np.meshgrid(x, y); b.grid(np.stack([XX, YY, ceil_z(YY) + .03 + .02 * f2(XX, YY, 2.5, 3, 4)], 2), np.stack([XX, YY], 2), 0, flip=True); r = b.r; q = X0 + .06
    while q < X1:
        for a, c in ((Y0 - .02, 2.36), (Y1 + .02, 2.24)): t = np.linspace(0, 1, 12); P = np.stack([q + (r.normal() * .03) * t + .012 * r.normal() + .012 * f2(t * 2, q * 7, 1., 2, 3), a + (c - a) * t, ceil_z(a + (c - a) * t) - .035 + .010 * f2(t * 2.4, q * 3, 1., 2, 9)], 1); b.tube(P, r.uniform(.040, .058) * (1 + .1 * f2(t * 3, q, 1., 2, 2)), 12, 1, True, .1, .07)
        q += r.uniform(.30, .40)
    for y, z, R in ((2.30, 3.50, .085), (1.15, 2.72, .075), (3.45, 2.76, .070)): x = np.linspace(X0 - .03, X1 + .03, 24); b.tube(np.stack([x, y + .02 * f2(x, 0, .9, 2, 3), z + .025 * f2(x, 2, .8, 2, 5)], 1), R * (1 + .12 * f2(x, 7, 1.4, 2, 7)), 16, 1, True, .1, .06)
    b.obj('kitchen_ceil', [sl, wd])
WIN = (-5.35, -4.62, 1.38, 1.94)
WINW = float(os.environ.get('WINW', '.6')); BAMB = float(os.environ.get('BAMB', '.15'))
def window():
    """북쪽 살창: 굵은 살 아홉, 밖은 밝은 대숲"""
    x0, x1, z0, z1 = WIN; wd = m_wood('kitchen_salwood', (.016, .013, .011), (.055, .042, .031)); b = B(6); y = Y1
    for z in (z0 - .03, z1 + .03): b.beam((x0 - .08, y - .01, z), (x1 + .08, y - .01, z + b.r.normal() * .004), .13, .075, .008)
    for x in (x0 - .03, x1 + .03): b.beam((x, y - .01, z0 - .02), (x + b.r.normal() * .004, y - .01, z1 + .02), .075, .12, .008, up=(0, 1, 0))
    for x in np.linspace(x0 + .06, x1 - .06, 9): b.beam((x + b.r.normal() * .006, y - .012, z0), (x + b.r.normal() * .006, y - .012, z1), .024 + b.r.random() * .007, .024, .004, up=C.unit([b.r.normal() * .5, 1, 0]))
    b.obj('kitchen_salchang', [wd]); t = M.T('kitchen_bamboo'); p = t.pos(); I = t.n('ShaderNodeNewGeometry', out='Incoming'); ix, iy, iz = t.xyz(I); x, y_, z = t.xyz(p); far = lambda d: (x + ix / iy * d, z + iz / iy * d); xa, za = far(1.2); xb, zb = far(2.6)
    lf = t.noise(t.vec(xa * 9. + za * 7., za * 13. - xa * 5., 3.), 1., 5, .7); lb = t.noise(t.vec(xb * 6. + zb * 4., zb * 8. - xb * 3., 8.), 1., 5, .68); c = t.ramp(lb, (.38, (.010, .013, .008)), (.52, (.050, .058, .034)), (.62, (.150, .160, .105)), (.74, (.42, .43, .36))); c = t.mix(lf.step(.50, .60) * .85, c, t.mix(t.noise(t.vec(xa * 30., za * 34., 1.), 1., 3).step(.35, .65), (.026, .034, .015), (.125, .140, .066)))
    for k, (sx, w, tl) in enumerate(((-5.62, .026, .06), (-5.30, .021, -.05), (-5.07, .028, .02), (-4.74, .022, .09), (-4.52, .025, -.03), (-4.18, .027, .05), (-3.80, .024, -.06), (-6.05, .026, .03))): d = (xa - sx - (za - 1.6) * tl) * (1. / w); q = t.math('ABSOLUTE', d); nd = t.math('ABSOLUTE', t.math('FRACT', za * 2.9 + k * .37) - .5).step(.475, .495); st = t.mix(t.rng(d, -1., .8), (.150, .165, .085), (.028, .034, .017)); c = t.mix(q.step(1.05, .92), c, t.mix(nd * .7, st, (.21, .21, .15)))
    c = t.mul(t.hsv(c, .5, .40, 1.), (1.07, 1., .84)); em = t.n('ShaderNodeEmission', {0: c, 1: BAMB}); q = em.s.node.inputs[1]
    for f, k in ((1, 1.), (1160, 1.), (1184, 8.), (1206, 32.)): q.default_value = BAMB * k; q.keyframe_insert('default_value', frame=f)      # 부엌에 들어서면 눈이 어둠에 맞아 창이 희게 날아간다
    b = B(7); yy = Y1 + .016; b.add([(x0, yy, z0), (x1, yy, z0), (x1, yy, z1), (x0, yy, z1)], np.array([[0, 1, 2, 3]])); o = b.obj('kitchen_bamboo', [t.end(em)]); o.visible_shadow = o.visible_diffuse = False
    b = B(8); [b.box(c, s, bev=.002) for c, s in (((x0 - .005, Y1 + .008, (z0 + z1) / 2), (.01, .02, z1 - z0)), ((x1 + .005, Y1 + .008, (z0 + z1) / 2), (.01, .02, z1 - z0)), (((x0 + x1) / 2, Y1 + .008, z0 - .005), (x1 - x0, .02, .01)), (((x0 + x1) / 2, Y1 + .008, z1 + .005), (x1 - x0, .02, .01)))]; b.obj('kitchen_winedge', [bpy.data.materials['kitchen_wall']])
    l = bpy.data.lights.new('kitchen_winlight', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = x1 - x0 - .06, z1 - z0 - .06; l.energy = WINW; l.color = (1., .975, .88); o = bpy.data.objects.new('kitchen_winlight', l); C.link(o); o.location = ((x0 + x1) / 2, Y1 - .055, (z0 + z1) / 2); o.rotation_euler = (math.radians(-90), 0, 0); o.visible_camera = False; light.portal('kitchen_portal', (-4.7, -.02, 1.02), (-4.7, 2., 1.), 1., 1.95)
FH = [None]
def floor_h(x, y):
    """부엌 바닥 높이"""
    x, y = np.asarray(x, float), np.asarray(y, float); z = .008 * f2(x, y, 1.1, 3, 3) + .003 * f2(x, y, 5., 3, 4) - .010 * np.exp(-((x + 4.72) / .4) ** 2 - ((y - .45) / .5) ** 2)
    if FH[0] is None: FH[0] = png16(O + 'floor_h.png')
    return z + bil(FH[0], (2.75 - y) * 1000 - .5, (x + 5.30) * 1000 - .5) * ((x > -5.3) & (x < -3.9) & (y > .7) & (y < 2.75))
def floor():
    ax = lambda a, b, c, d, h, H: np.concatenate([np.arange(a, b, H), np.arange(b, c, h), np.arange(c, d + H, H)]); x = ax(X0 - .02, -5.1, -3.6, X1 + .02, .007, .035); y = ax(Y0 - .06, .75, 2.75, Y1 + .02, .007, .035); XX, YY = np.meshgrid(x, y); b = B(3); b.grid(np.stack([XX, YY, floor_h(XX, YY)], 2), np.stack([XX, YY], 2), 0, rnd=.5); b.obj('kitchen_ground', [m_floor()])
# ================================================================ 2 부뚜막
def stove_mesh():
    h = .0055; X, Y, Z = grid3((-4.29, .80, -.035), (-3.36, 3.40, .53), h); w1 = f2(Y[0, :, :], Z[0, :, :], 2.2, 3, 21)[None]; w2 = f2(X[:, :, 0], Y[:, :, 0], 2.4, 3, 22)[:, :, None]; x0 = SX0 - .030 * np.clip(1 - Z / SZ, 0, 1) ** 2 + .013 * w1; top = SZ + .009 * w2 - .010 * sm(-X, 4.05, 4.25); r = .042 + .012 * w1; q = [x0 - X, Z - top, np.abs(Y - (SY0 + SY1) / 2) - (SY1 - SY0) / 2 + .012 * w1]; D = np.sqrt(sum(np.maximum(a + r, 0) ** 2 for a in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]) + r, 0) - r
    for a, L_, tl, zc in ((FY, .275, .035, .322), (CY, .25, -.05, .312)): e = [np.abs(X + 4.155 - .015 * w1) - .066, np.abs(Y - a - .012) - L_ - .025 * w1, np.abs(Z - zc - tl * (Y - a) - .010 * f2(Y[0], Z[0], 7., 2, 51)[None]) - .040 - .012 * f2(Y[0], Z[0], 5., 2, 52)[None]]; rr = .014; d = np.sqrt(sum(np.maximum(k + rr, 0) ** 2 for k in e)) + np.minimum(np.maximum(np.maximum(e[0], e[1]), e[2]) + rr, 0) - rr + .006 * f2(Y[0], Z[0], 26., 3, 53)[None]; D = smin(D, d, .008)
    nn = f2(Y[0], Z[0], 9., 3, 31)[None] * .015 + f2(Y[0], Z[0], 30., 3, 32)[None] * .0075 + .006 * f2(X[:, :, 0], Y[:, :, 0], 22., 2, 33)[:, :, None]
    for a, hw, hh in ((FY, .150, .272), (CY, .148, .262)): e = [np.abs(Y - a - .008 * w1) - hw - .02 * np.clip(.12 - Z, 0, 1), Z - hh]; rr = .055; d = np.sqrt(sum(np.maximum(k + rr, 0) ** 2 for k in e)) + np.minimum(np.maximum(*e) + rr, 0) - rr + nn; d = np.maximum(d, X + 3.70); ch = (np.sqrt(((X + 3.84) / .29) ** 2 + ((Y - a) / .27) ** 2 + ((Z - .10) / .30) ** 2) - 1) * .27; d = smin(d, ch, .03); D = -smin(-D, d, .016)
    ec = np.exp(-((Y - SY0) / .13) ** 2 - ((X - SX0) / .12) ** 2) * (1 - .45 * sm(Z, .30, .46)); q = ec > .02; D[q] += ec[q] * (.017 + .013 * f2((X + Y * .8)[q], (Z + X * .5)[q], 11., 3, 61, Y[q] * 4) + .008 * f2((X - Y)[q], Z[q], 34., 2, 62)) * (.35 + .65 * sm(Z[q], .03, .14))      # 닳고 떨어져 나간 귀퉁이
    H = png16(O + 'stove_h.png'); k = 2048 / 2.6; N = np.abs(D) < .03; s = (-3.4 - X[N]) + (SZ - Z[N]); D[N] -= bil(H, s * k - .5, (Y[N] - .80) * k - .5) * np.maximum(1 - sm(X[N] - x0[N], .008, .026), sm(Z[N], .40, .44)); V, F = nets(D, (-4.29, .80, -.035), h); keep = (V[F].max(1)[:, 0] < -3.375) & (V[F].max(1)[:, 2] > -.03); return dict(V=V.astype('f4'), F=F[keep].astype('i4'))
def rock(s, seed, sub=5, p=5., rough=.010, cuts=7):
    r = np.random.default_rng(seed); V, F = C.ico(sub); q = V / (np.abs(V) ** p).sum(1, keepdims=True) ** (1 / p); P = q * np.asarray(s) / 2
    for i in range(cuts): n = C.unit(r.normal(size=3)); d = P @ n; e = d - (d.max() - r.uniform(.006, .022)); P = P - n * np.maximum(e, 0)[:, None] * .9
    return P + C.unit(q) * (rough * 2 * fbm(P * 11 + seed, 4, seed) + rough * .5 * fbm(P * 40 + seed, 3, seed))[:, None], F
def stove():
    d = C.cached('kitchen/stove5', stove_mesh); b = B(10); V, F = d['V'], d['F']; s = np.clip((-3.4 - V[:, 0]) + (SZ - V[:, 2]), 0, 1.3); x0 = SX0 - .030 * np.clip(1 - V[:, 2] / SZ, 0, 1) ** 2; inn = sm(V[:, 0] - x0, .010, .040) * sm(.44 - V[:, 2], 0, .02); dx = V[:, 0] - x0; ed = np.minimum(V[:, 1] - SY0, SY1 - V[:, 1]); en = (ed < .035) & (dx > .03) & (V[:, 2] < SZ - .025); inn = inn * sm(ed, .035, .055); u = np.where(en, np.where(V[:, 1] < 2, .06 + dx * .6, 2.54 - dx * .6), V[:, 1] - .80); s = np.where(en, .80 + (SZ - V[:, 2]), s)      # 남·북 옆면은 앞면 그림을 모서리에서 접어 잇는다
    b.add(V, F, np.stack([u, 1.3 - s], 1), edge=inn, rnd=.5); b.obj('kitchen_stove', [m_stove()], angle=180)
# ================================================================ 3 가마솥
def sot(name, x, y, r, seed, tilt=(1.2, -.8), sink=0.):
    SZ = STOVE[4] - sink; ir, il = m_iron(name + '_ir', False, STOVE[4]), m_iron(name + '_il', True); k = r / .275; b = B(seed); wb = lambda A, z: 1 + .004 * np.sin(A * 2 + 1) + .0025 * np.sin(A * 5); z = SZ
    prof = [(.02, z - .27 * k), (.12 * k, z - .25 * k), (.20 * k, z - .18 * k), (.25 * k, z - .09 * k), (.268 * k, z - .02), (.2765 * k, z + .010), (.2835 * k, z + .040 * k), (.2850 * k, z + .066 * k), (.2850 * k, z + .070 * k), (.2905 * k, z + .073 * k), (.2925 * k, z + .078 * k), (.2905 * k, z + .083 * k), (.2830 * k, z + .086 * k), (.2790 * k, z + .100 * k), (.2700 * k, z + .122 * k), (.2600 * k, z + .138 * k), (.2560 * k, z + .143 * k), (.2520 * k, z + .143 * k), (.2480 * k, z + .134 * k), (.2470 * k, z + .10 * k), (.24 * k, z + .02)]
    b.lathe(prof, (0, 0, 0), 128, 0, wob=wb); o = b.obj(name, [ir], (x, y, 0), angle=55); b = B(seed + 1); L = [(.2580, -.010), (.2650, -.009), (.2675, -.004), (.2670, .002), (.2640, .0055), (.2560, .0085), (.2500, .0120)]; R = np.linspace(.247, .022, 90); dome = lambda q: .0135 + .078 * (1 - (q / .250) ** 2) ** 1.0; Zr = dome(R)
    for c, w, a in ((.232, .0016, .0016), (.226, .0016, .0016), (.186, .0018, .0022), (.180, .0018, .0018), (.174, .0018, .0022), (.112, .0016, .0018), (.106, .0016, .0018), (.052, .0020, .0022)): Zr = Zr + a * np.exp(-((R - c) / w) ** 2)
    L += [(q, zz) for q, zz in zip(R, Zr)]; zt = Zr[-1]; L += [(.0290, zt + .002), (.0235, zt + .006), (.0215, zt + .013), (.0220, zt + .022), (.0255, zt + .031), (.0275, zt + .0345), (.0265, zt + .0375), (.0170, zt + .0392), (0.0001, zt + .0388)]; L = [(.2520, -.006), *L]; b.lathe([(q * k, zz * k) for q, zz in L], (0, 0, 0), 144, 0, wob=lambda A, z: 1 + .0016 * np.sin(A * 3 + 2)); l = b.obj(name + '_lid', [il], (x + .003, y - .002, z + .1495 * k), (tilt[0], tilt[1], seed * 37 % 360), angle=60); return o, l
SINK, SINK2 = .060, .036      # 솥을 부뚜막에 묻은 깊이
def sots(): (x, y, r), (x2, y2, r2) = SOT; sot('kitchen_sot', x, y, r, 20, sink=SINK); sot('kitchen_sot2', x2, y2, r2, 24, (.5, .6), SINK2)
# ================================================================ 4 장작
def logm(b, p0, p1, R, a0, a1, burn=(0., 0.), res=.010, seed=0, side=.0035, tw=0., taper=.0, bw=.16):
    """쪼갠 장작 하나. 껍질 호 a0~a1(도), 나머지는 쪼갠 면. burn=(앞 끝에서 탄 길이, 뒤 끝에서 탄 길이) m. 재질 0 껍질 1 속 2 마구리"""
    r = np.random.default_rng(seed); p0, p1 = np.asarray(p0, float), np.asarray(p1, float); L = np.linalg.norm(p1 - p0); n = max(6, int(L / res)); t = np.linspace(0, 1, n + 1); FR = C.frame(p1 - p0)[0]; a0, a1 = math.radians(a0), math.radians(a1); na = max(5, int(R * (a1 - a0) / side)); full = a1 - a0 > 6.2; A = np.linspace(a0, a1, na + 1); arc = np.stack([np.cos(A), np.sin(A)], 1) * R; q = r.random(); segs = [(arc, 0)]; ns = max(4, int(R / side)); cen = np.array([r.normal() * .06, r.normal() * .06]) * R
    if not full: f = np.linspace(0, 1, ns + 1)[:, None]; segs += [(arc[-1] + (cen - arc[-1]) * f, 1), (cen + (arc[0] - cen) * f, 1)]
    bow = np.stack([f2(t * 1.3, seed * 1.7, 1., 2, 3), f2(t * 1.3, seed * 2.9, 1., 2, 4)], 1) * R * bw; s = t * L; bu = np.maximum(sm(burn[0] - s, -.09, .20) if burn[0] else 0 * s, sm(burn[1] - (L - s), -.09, .20) if burn[1] else 0 * s); sh = 1 - .30 * bu ** 2 * (1 + .5 * f2(t * 9, seed, 1., 2, 8)); ends = [[], []]; u0 = 0.
    for P, m in segs:
        w = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); W, S = np.meshgrid(w, s); d = np.gradient(P, axis=0); N = C.unit(np.stack([d[:, 1], -d[:, 0]], 1))
        if m == 0: h = .0035 * f2(S * 16, W * 60, 1., 3, seed) + .002 * f2(S * 50, W * 130, 1., 2, seed + 1)
        else: a_ = f2(S * 1.1, W * 26 + seed * 3, 1., 2, seed + 5); h = R * .20 * np.sign(a_) * np.abs(a_) ** .6 * (R > .03) + .0050 * f2(S * 2.2, W * 60 + seed, 1., 3, seed + 2) + .0026 * f2(S * 6, W * 210, 1., 2, seed + 3); h = h * np.clip(np.minimum(w, w[-1] - w) / .006, 0, 1)
        h = h - bu[:, None] * .004 * np.abs(f2(S * 60, W * 70, 1., 2, seed + 4)) ; Q = P[None] * (1 - taper * t)[:, None, None] * sh[:, None, None] + N[None] * h[..., None] + bow[:, None]
        if tw: an = tw * t; Q = np.stack([Q[..., 0] * np.cos(an)[:, None] - Q[..., 1] * np.sin(an)[:, None], Q[..., 0] * np.sin(an)[:, None] + Q[..., 1] * np.cos(an)[:, None]], 2)
        sk = R * .28 * f2(Q[..., 0] / R * 1.1 + seed, Q[..., 1] / R * 1.1, 1., 2, seed + 9); V = p0 + (p1 - p0) * t[:, None, None] + FR[:, 1] * Q[..., :1] + FR[:, 2] * Q[..., 1:] + FR[:, 0] * (sk * (np.clip(1 - s / .05, 0, 1) + np.clip(1 - (L - s) / .05, 0, 1))[:, None])[..., None]; b.grid(V, np.stack([S, W + u0], 2), m, edge=np.repeat(bu[:, None], len(w), 1).ravel(), rnd=q, flip=True); ends[0].append(Q[0][:-1]); ends[1].append(Q[-1][:-1]); u0 += w[-1]
    for i, sg in ((0, -1), (1, 1)):
        Q = np.concatenate(ends[i]); ce = Q.mean(0); m = len(Q); kf = lambda a: R * .28 * f2(a[:, 0] / R * 1.1 + seed, a[:, 1] / R * 1.1, 1., 2, seed + 9); rg = [Q, ce + (Q - ce) * .97, ce + (Q - ce) * .6, ce + (Q - ce) * .25]; dz = [0, .0025, .0025 + .003 * r.random(), .003]; V = np.concatenate([p0 + (p1 - p0) * i + FR[:, 1] * a[:, :1] + FR[:, 2] * a[:, 1:] + FR[:, 0] * kf(a)[:, None] + FR[:, 0] * sg * (e + .0016 * f2(a[:, 0], a[:, 1], 70., 2, seed + 7))[:, None] for a, e in zip(rg, dz)] + [[p0 + (p1 - p0) * i + FR[:, 1] * ce[0] + FR[:, 2] * ce[1] + FR[:, 0] * (sg * .003 + kf(ce[None])[0])]]); j = np.arange(m); j1 = (j + 1) % m; f4 = np.concatenate([np.stack([j + m * k, j1 + m * k, j1 + m * (k + 1), j + m * (k + 1)], 1) for k in range(3)]); f3 = np.stack([j + 3 * m, j1 + 3 * m, np.full(m, 4 * m)], 1); uv = np.concatenate([*rg, [ce]]); fl = sg > 0; nn = np.cross(V[f4[0][1]] - V[f4[0][0]], V[f4[0][2]] - V[f4[0][1]]); flip = nn @ FR[:, 0] * sg < 0; b.add(V, [f4[:, ::-1] if flip else f4, f3[:, ::-1] if flip else f3], uv, bu[0 if i == 0 else -1], q, 2)
FIRELOGS = (((-3.84, 1.560, .100), (-4.67, 1.395, .060), .056, 226, 318, (.56, 0.), 3, .30, -.16), ((-3.86, 1.47, .085), (-4.60, 1.62, .040), .044, -40, 118, (.52, 0.), 7, -.35, .10), ((-3.92, 1.675, .080), (-4.50, 1.790, .034), .032, 0, 360, (.42, 0.), 11, .2, .10),
            ((-3.86, 1.525, .130), (-4.515, 1.262, .040), .040, 150, 262, (.48, 0.), 29, -.25, .12), ((-3.90, 1.600, .155), (-4.440, 1.520, .098), .030, 205, 325, (.42, 0.), 31, .45, .0), ((-3.92, 1.665, .160), (-4.395, 1.690, .092), .025, 190, 300, (.36, 0.), 37, -.5, .1),
            ((-3.72, 1.40, .070), (-4.10, 1.485, .150), .034, 40, 200, (.5, .2), 15, 0, 0), ((-3.74, 1.70, .075), (-4.08, 1.615, .150), .032, -30, 120, (.5, .25), 19, 0, 0), ((-3.70, 1.55, .13), (-4.04, 1.545, .180), .028, 0, 360, (.5, .3), 23, 0, 0),
            ((-3.95, 1.445, .165), (-4.63, 1.485, .100), .0125, 0, 360, (.36, 0.), 41, .1, .25), ((-3.96, 1.62, .185), (-4.56, 1.705, .058), .0105, 0, 360, (.34, 0.), 43, -.1, .3))
def firewood():
    mt = [m_bark(), m_split(), m_logend()]; b = B(40)
    for p0, p1, R, a0, a1, bu, sd, tw, tp in FIRELOGS: logm(b, p0, p1, R, a0, a1, bu, .007, sd, .003, tw, tp, .42)
    r = np.random.default_rng(77)      # 쪼갠 면에서 일어난 거스러미
    for p0, p1, R, a0, a1, bu, sd, tw, tp in FIRELOGS[:6]:
        if a1 - a0 > 300 or sd == 29: continue
        p0, p1 = np.asarray(p0), np.asarray(p1); FR = C.frame(p1 - p0)[0]; L = np.linalg.norm(p1 - p0)
        for _ in range(int(16 * R / .04)):
            s0 = r.uniform(.42, .93) * L; g = math.radians(a1 + (a0 + 360 - a1) * r.uniform(.15, .85)); q = p0 + FR[:, 0] * s0 + (FR[:, 1] * math.cos(g) + FR[:, 2] * math.sin(g)) * R * r.uniform(.25, .55); l = r.uniform(.03, .10); sg = r.choice([-1, 1]); u = np.linspace(0, 1, 6)[:, None]; up = FR[:, 1] * math.cos(g) + FR[:, 2] * math.sin(g); b.tube(q + FR[:, 0] * sg * l * u + up * (r.uniform(.004, .014) * u ** 2), np.linspace(.0017, .0004, 6) * r.uniform(.6, 1.3), 5, 1)
    b.obj('kitchen_firelogs', mt, angle=50); return mt
def ashes():
    """아궁이 속 재 무더기, 숯, 앞바닥 부스러기"""
    r = np.random.default_rng(50); ch = m_char(); P = []
    for i in range(6): V, F = C.ico(2); b = B(i); q = r.uniform(.6, 1.2, 3); n = C.unit(r.normal(size=(7, 3))); V = V * q; [None for _ in ()]; 
    for i in range(6):
        V, F = C.ico(3); q = np.array([1.35, .8, .7]) * r.uniform(.8, 1.2, 3); V = V * q
        for k in range(9): n = C.unit(r.normal(size=3)); d = V @ n; V = V - n * np.maximum(d - r.uniform(.45, .8), 0)[:, None]
        V = V * (1 + .10 * f2(V[:, 0] * 2, V[:, 1] * 2 + V[:, 2] * 3, 1., 3, i))[:, None]; b = B(i); b.add(V, F, V[:, :2]); o = b.obj(f'kitchen_ch{i}', [ch], angle=35); P.append(o)
    n = 900; a = r.uniform(0, 6.283, n); q = np.sqrt(r.random(n)); x = -3.97 + .29 * q * np.cos(a); y = FY + .16 * q * np.sin(a) * np.where(x < -4.1, .95, 1.3); z = .022 + .055 * np.exp(-((x + 3.88) / .16) ** 2 - ((y - FY) / .13) ** 2) + r.uniform(-.008, .010, n); s = r.uniform(.005, .012, n) * np.where(r.random(n) < .18, 1.8, 1.); C.scatter('kitchen_embers', P, np.stack([x, y, z], 1), r.uniform(0, 360, (n, 3)), s, seed=5)
    n = 520; x = -4.22 - np.abs(r.normal(size=n)) * .22; y = FY + r.normal(size=n) * .20; k = r.random(n) < .22; y = np.where(k, CY + r.normal(size=n) * .16, y); s = np.where(r.random(n) < .85, r.uniform(.0014, .0045, n), r.uniform(.005, .011, n)); C.scatter('kitchen_chbits', P, np.stack([x, y, floor_h(x, y) + s * .35], 1), r.uniform(0, 360, (n, 3)), s, seed=6)
    b = B(51); X, Y = np.meshgrid(np.linspace(-4.26, -3.58, 90), np.linspace(-.27, .27, 80)); Z = .012 + .050 * np.exp(-((X + 3.86) / .17) ** 2 - (Y / .16) ** 2) + .010 * f2(X, Y, 14., 4, 3) - .030 * sm(-X, 4.16, 4.26)
    for a in (FY, CY): b.grid(np.stack([X, Y + a, Z * (1 if a == FY else .7)], 2), np.stack([X, Y], 2), 0)
    t = M.T('kitchen_ash'); p = t.pos(); n, m = t.noise(p, 30., 6, .7), t.noise(p, 300., 3, .7); c = t.mix(n.step(.3, .7), (.030, .026, .023), (.185, .172, .155)); c = t.mix(t.noise(p, 70., 5, .75).step(.44, .60), c, (.018, .016, .015)); x, y, z = t.xyz(p); c = t.mul(c, t.gray(t.rng(x, -4.28, -4.14, .55, .22))); hot = t.math('SQRT', (x + 3.92) * (x + 3.92) + (y - FY) * (y - FY)).step(.21, .05) * n.step(.44, .62); b.obj('kitchen_ashbed', [t.done(color=c, rough=.95, bump=[(n, .010), (m, .0012)], spec=.2, emit=(1., .075, .0025), estr=(hot ** 1.6) * EMB * 1.1)])
    [C.hide(o) for o in P]
def twigs():
    """바닥에 흩어진 솔잎·콩대·나무 부스러기"""
    r = np.random.default_rng(60); tn = M.plain('kitchen_straw', (.095, .052, .026), .7, var=.45, spots=.3); dk = M.plain('kitchen_twig', (.050, .033, .022), .85, var=.4, spots=.3); as_ = M.plain('kitchen_jaetti', (.20, .19, .175), .95, var=.3, spots=.4); bk = M.plain('kitchen_barkbit', (.085, .058, .040), .9, var=.5, spots=.5, bump=.0015, sc=70.); P = []
    for i in range(5):      # 솔잎: 한 눈에서 두 가닥
        b = B(i + 60); L = r.uniform(.055, .085); t = np.linspace(0, 1, 7); w = r.uniform(.10, .22); [b.tube(np.stack([t * L * (1 - .03 * (sg > 0)), sg * L * (w * t * .5 + r.uniform(-.05, .05) * t * t), .0008 + .004 * t * (1 - t) * (sg + 1.4)], 1), np.linspace(.00052, .00022, 7), 4, 0) for sg in (-1, 1)]; b.tube(np.array([(-.004, 0, .0006), (.003, 0, .0008)]), .0009, 5, 1); P.append(b.obj(f'kitchen_nd{i}', [tn, dk]))
    for i in range(3):      # 부러진 잔가지
        b = B(i + 70); L = r.uniform(.035, .095); m = 6; q = np.cumsum(np.concatenate([[[0, 0, 0]], np.stack([np.full(m, L / m), r.normal(size=m) * L * .035, r.normal(size=m) * L * .015], 1)]), 0); b.tube(q, np.linspace(.0018, .0010, m + 1), 6, 0, wob=.15); b.tube(np.array([q[3], q[3] + [L * .12, L * .11, .002]]), [.0009, .0003], 5, 0); P.append(b.obj(f'kitchen_tw{i}', [dk]))
    for i in range(4):      # 떨어진 껍질 조각: 모난 납작한 것, 조금 휨
        b = B(i + 80); V, F = C.ico(3); V = V * (1., r.uniform(.4, .75), .14)
        for _ in range(6): v = C.unit(np.append(r.normal(size=2), 0.)); q = V @ v; V = V - v * np.maximum(q - q.max() * r.uniform(.45, .8), 0)[:, None]
        V[:, 2] += .22 * V[:, 0] ** 2 + .05 * f2(V[:, 0] * 3, V[:, 1] * 3, 1., 2, i); b.add(V * r.uniform(.006, .014), F, V[:, :2]); P.append(b.obj(f'kitchen_bit{i}', [bk], angle=30))
    for i in range(2): b = B(i + 90); V, F = C.ico(2); V = V * (1., .7, .25) * (1 + .4 * f2(V[:, 0] * 2, V[:, 1] * 3, 1., 2, i))[:, None]; b.add(V * r.uniform(.0025, .0045), F, V[:, :2]); P.append(b.obj(f'kitchen_jaet{i}', [as_]))
    n = 330; k = r.random(n); x = np.where(k < .6, r.normal(-4.55, .28, n), r.uniform(X0 + .1, SX0 - .05, n)); y = np.where(k < .6, r.normal(1.70, .42, n), r.uniform(.3, 4.4, n)); ok = (x < SX0 - .04) & (x > X0 + .05) & (y > .2) & (y < 4.45); x, y = x[ok], y[ok]; n = len(x); rt = np.stack([r.normal(size=n) * 5, r.normal(size=n) * 5, r.uniform(0, 360, n)], 1); pk = r.choice(len(P), n, p=np.array([.09] * 5 + [.05] * 3 + [.065] * 4 + [.07] * 2)); C.scatter('kitchen_litter', P, np.stack([x, y, floor_h(x, y) + .0016], 1), rt, r.uniform(.7, 1.25, n), pick=pk, seed=8); [C.hide(o) for o in P]
# ================================================================ 5 불빛
LW3 = [float(q) for q in os.environ.get('LW3', '.22,.22,.055').split(',')]; F0 = 1135; FLAME = float(os.environ.get('FLAME', '0')); LICK = float(os.environ.get('LICK', '.96')); GLOW = float(os.environ.get('GLOW', '.035')); LAMP = float(os.environ.get('LAMP', '1.'))      # 불 1장이 놓이는 프레임, 불꽃 세기
FIRE = next((q for q in (os.environ.get('FIRE', 'fire5'), 'fire4', 'fire3', 'fire2') if os.path.exists(O + q + '.json') and os.path.exists(O + q + '_vdb/f_0252.vdb')), 'fire2')      # 불 저장본. 없으면 옛 것
FLAME = FLAME or (3.6 if FIRE == 'fire5' else 13.)      # fire5는 속이 찬 불이라 약하게
def fire():
    p = O + FIRE + '.json'; J = json.load(open(p)) if os.path.exists(p) else None; f = np.arange(1, FRAMES + 1); t = f / 30.
    def fl(s, a): g = np.random.default_rng(s); q = np.exp(g.uniform(math.log(.8), math.log(8), 14)); return 1 + a * sum(np.sin(2 * math.pi * k * t + g.uniform(0, 6.28)) * k ** -.5 for k in q) / 3.2
    mv, my = np.ones(FRAMES), np.full(FRAMES, FY)
    if J: L = np.array(J['L']); n = len(L); m = L[:, 3] / L[:, 3].mean(); i = f - F0; k = (i >= 0) & (i < n); mv[k] = m[i[k]] ** 2.2; my[k] = L[i[k], 1]
    for i, (loc, pw, R, c) in enumerate((((-4.00, FY - .06, .205), LW3[0], .050, FCOL), ((-3.98, FY + .03, .205), LW3[1], .050, FCOL), ((-4.165, FY - .01, .175), LW3[2], .030, (1., .27, .012)))):
        o = light.lamp(f'kitchen_firelamp{i}', loc, pw, c, R); v = np.maximum(fl(71 + i, .42) * mv, .40) * pw * LAMP; s0 = 990; C.key(o.data, 'energy', f[s0:], v[s0:]); C.key(o, 'location', f[s0::2], loc[2] + .025 * (fl(90 + i, .8)[s0::2] - 1), 2); C.key(o, 'location', f[s0::2], loc[1] + (my[s0::2] - FY) * 1.3 + .02 * (fl(95 + i, .7)[s0::2] - 1), 1); o.visible_camera = False
    l = bpy.data.lights.new('kitchen_fireglow', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = .24, .15; l.color = FCOL; l.spread = math.radians(165); o = C.link(bpy.data.objects.new('kitchen_fireglow', l)); o.location = (-4.13, FY, .185); o.rotation_euler = (0, math.radians(90), 0); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = C.Vector((-1., 0., -.35)).to_track_quat('-Z', 'Y'); o.visible_camera = False; v = np.maximum(fl(75, .42) * mv, .40) * GLOW * LAMP; C.key(l, 'energy', f[990:], v[990:])      # 문 밖으로 쏟아지는 불빛: 장작·바닥·소반 다리까지
    D = O + FIRE + '_vdb/'
    if not J or not os.path.exists(D + 'f_0001.vdb'): return
    v = bpy.data.volumes.new('kitchen_fire'); v.filepath = D + 'f_0001.vdb'; v.is_sequence = True; v.frame_start = F0; v.frame_duration = J['f']; v.frame_offset = 0; v.sequence_mode = 'EXTEND'; o = C.link(bpy.data.objects.new('kitchen_fire', v)); o.visible_shadow = False; o.visible_diffuse = False
    t = M.T('kitchen_flame'); d = t.attr('flame'); px, py, pz = t.xyz(t.pos()); tm = t.math('ADD', pz, 0.); q = tm.s.node.inputs[1]
    for f_, v_ in ((F0, 0.), (F0 + 300, -FV * 10.)): q.default_value = v_; q.keyframe_insert('default_value', frame=f_)
    for kf in [k for fc in fcs(t.m.node_tree) for k in fc.keyframe_points]: kf.interpolation = 'LINEAR'
    wv = t.noise(t.vec(px * 9., py * 9., tm * 5.), 1., 2, .5) - .5; n1 = t.noise(t.vec((px + wv * .035) * FQT, (py + wv * .045) * FQT, tm * FQT * .05), 1., 3, .6); n2 = t.noise(t.vec(px * 26., py * 26., tm * 6. + 3.), 1., 2, .5); hz = t.rng(pz, .09, .30); er = (1. - (n1 * .62 + n2 * .38).step(.36, .60)) * (hz * .55 + .30) * FTEAR; d = ((d - er * .55) * (1. / .62)).clamp() * (1. - t.rng(px, -4.200, -4.232) * .72) * (1. - t.rng(px, -4.202, -4.216) * t.rng(pz, .225, .268) * LICK) * (1. - t.rng(px, -4.196, -4.210) * t.rng(py, FY + .076, FY + .100)) * (1. - t.rng(px, -4.198, -4.212) * t.rng(t.math('ABSOLUTE', py - FY), .125, .150))      # 세로로 긴 결이 위로 흐르며 불을 혀로 찢는다
    if FIRE == 'fire5':      # 화질 단계가 회색보다 2.5단 밝은 곳부터 색을 뺀다. 가장자리 +1단 주황, 혀 +2.4단 노랑, 심지만 +5단. 흡수를 같이 두어 겹쳐도 더 밝아지지 않는다
        d = d * (1. - t.rng(px, -4.10, -4.14) * t.rng(t.math('ABSOLUTE', py - FY), .118, .150)); hc = t.ramp(d, *[(a, tuple(FS * b * q for q in c_)) for a, b, c_ in FLC]); sg = (d ** 1.4) * FSIG; e = t.n('ShaderNodeEmission', {0: hc, 1: sg}); ab = t.n('ShaderNodeVolumeAbsorption', {0: (0., 0., 0.), 1: sg}); t.g.links.new(t.n('ShaderNodeAddShader', {0: e, 1: ab}).s, t.out.inputs[1])
    else: c = t.ramp(d, (0., (1., .17, .0)), (.20, (1., .26, .001)), (.55, (1., .41, .003)), (.90, (1., .62, .014)), (1., (1., .68, .022))); e = t.n('ShaderNodeEmission', {0: c, 1: (d ** FEXP) * FLAME}); t.g.links.new(e.s, t.out.inputs[1])
    v.materials.append(t.m)
    try: t.m.cycles.homogeneous_volume = False
    except Exception: pass
FS = float(os.environ.get('FS', '1.')) / 392.; FSIG = float(os.environ.get('FSIG', '140')); FLC = eval(os.environ.get('FLC', '') or '((0., 2.0, (1., .085, .0)), (.28, 2.8, (1., .13, .001)), (.50, 3.4, (1., .26, .002)), (.68, 4.8, (1., .48, .008)), (.80, 13., (1., .66, .045)), (1., 34., (1., .76, .10)))')      # 392 = 2의 8.61제곱(1370번 노출)
FQT = float(os.environ.get('FQT', '40' if FIRE == 'fire5' else '95'))
FV, FTEAR = [float(q) for q in os.environ.get('FTEAR', '1.35,2.0' if FIRE == 'fire5' else '1.35,1.25').split(',')]      # 결이 오르는 빠르기(m/초), 찢는 세기
KEYW = float(os.environ.get('KEYW', '1.15')); GOB = float(os.environ.get('GOB', '1'))
def daylight():
    """문에서 비껴 드는 한 줄기 빛과, 문의 서쪽·아래쪽에서 오는 하늘빛을 줄이는 가림판(고침 3). 가림판은 카메라와 반사에 안 보이고 해는 그대로 지나간다"""
    t = M.T('kitchen_gobo'); d = t.math('ABSOLUTE', t.n('ShaderNodeVectorMath', {0: t.n('ShaderNodeNewGeometry', out='Incoming'), 1: t.vec(*SUN)}, out='Value', operation='DOT_PRODUCT')); k = t.math('GREATER_THAN', d, .99985); a = t.math('MAXIMUM', k, 0.); q = a.s.node.inputs[1]
    for f, v in ((1, 1.), (1224, 1.), (1260, 1. - GOB)): q.default_value = v; q.keyframe_insert('default_value', frame=f)
    t.end(t.n('ShaderNodeMixShader', {0: a, 1: t.n('ShaderNodeBsdfDiffuse', {0: (0, 0, 0)}), 2: t.n('ShaderNodeBsdfTransparent', {0: (1, 1, 1)})})); b = B(222)
    for x0, x1, z0, z1, y in ((-5.32, GX, 0., 2.12, .165), (GX, -4.12, 0., GZ, .165)): b.add([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], np.array([[0, 1, 2, 3]]))
    o = b.obj('kitchen_gobo', [t.m]); o.visible_camera = o.visible_glossy = False; [(setattr(o, 'hide_render', h_), o.keyframe_insert('hide_render', frame=f_)) for f_, h_ in ((1, True), (1224, False))]      # 카메라가 문을 지나 30cm 들어온 뒤에야 생기고, 그때부터 서서히 짙어진다
    l = bpy.data.lights.new('kitchen_key', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = .24, .52; l.color = (1., .965, .90); l.spread = math.radians(KSP); o = C.link(bpy.data.objects.new('kitchen_key', l)); o.location = KP; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (C.Vector(KT) - C.Vector(KP)).to_track_quat('-Z', 'Y'); o.visible_camera = False
    for f, v in ((1, 0.), (1180, 0.), (1222, KEYW * .45), (1268, KEYW)): l.energy = v; l.keyframe_insert('energy', frame=f)
FCOL = tuple(float(q) for q in os.environ.get('FCOL', '1.,.115,.0005').split(',')); FEXP = float(os.environ.get('FEXP', '3.5' if FIRE == 'fire5' else '4.5')); STD = float(os.environ.get('STD', '.085')); GX, GZ, KSP = [float(q) for q in os.environ.get('GXZ', '-4.60,.95,62').split(',')]; KP, KT = [tuple(float(q) for q in os.environ.get(k, d).split(',')) for k, d in (('KP', '-4.17,.22,1.30'), ('KT', '-3.68,1.74,.57'))]
# ================================================================ 6 뒤 벽 살림, 시렁
def beamwall():
    b = B(90); wd = m_wood('kitchen_beam', (.006, .005, .0044), (.024, .018, .013), (.55, .95), dus=.05, spec=.08); y = np.linspace(Y0, Y1, 40)
    for z, h, x in ((1.285, .115, X1 - .012),): V = []; b.beam((x, Y0, z), (x, Y1, z + .012), .075, h, .010, 0)
    for yy in (.95, 3.05): b.beam((X1 - .008, yy, SZ), (X1 - .008, yy + .012, 3.2), .10, .085, .010, 0, up=(0, 1, 0))
    b.jit(.004, 1.6, 4); b.obj('kitchen_jungbang', [wd]); b = B(91)      # 시렁: 긴 장대 둘을 까치발에 걸침
    for x, z in ((X1 - .16, 1.86), (X1 - .40, 1.875)): yy = np.linspace(1.0, 4.42, 24); b.tube(np.stack([x + .012 * f2(yy, x, .9, 2, 3), yy, z + .014 * f2(yy, x * 5, .8, 2, 5) - .012 * np.sin((yy - 1) / 3.42 * math.pi)], 1), .023 * (1 + .1 * f2(yy, x, 2., 2, 7)), 12, 0, wob=.05)
    for yy in (1.12, 2.7, 4.3): b.beam((X1, yy, 1.815), (X1 - .47, yy, 1.835), .045, .05, .006); b.beam((X1, yy, 1.52), (X1 - .33, yy, 1.80), .035, .035, .005)
    b.obj('kitchen_sirung', [wd])
# 12-26 14:45: 처음 보는 눈 둘이 짚은 김·주걱·행주만 새 판(mod_kitchen_w)의 것으로 바꿨다. 부뚜막·불·벽은 고침 5 그대로
def steam():
    """솥뚜껑 틈의 김: 계산한 그림을 얹은 판 석 장(뚜껑 자리, 뒤, 앞). 프레임마다 세로축으로 돌아 카메라를 본다. 스스로 조금 밝아 어느 각도에서도 바탕보다 어두워지지 않는다. 1078프레임부터 움직인다"""
    D = O + 'steam6/'; x, y, r_ = SOT[0]; W_ = float(os.environ.get('STEAM', '.0150')); J = json.load(open(os.path.dirname(os.path.dirname(C.OWN)) + '/scene/camera.json'))['frames']; fr = np.arange(940, FRAMES + 1, 3); cam = np.array([J[f - 1]['p'] for f in fr])
    for i, (dx, dy, dz, off, op, w, mir) in enumerate(((.262, .02, .0, 0, .86, .84, 1),)):
        t = M.T(f'kitchen_steam{i}'); u = t.uv(); v = t.map(u, (1. / w, 1. / 1.12, 1.)); q = t.tex(D + 's_0001.png', v, True, ext='CLIP'); nd = q.s.node; im = nd.image = bpy.data.images.load(D + 's_0001.png', check_existing=False); im.colorspace_settings.name = 'Non-Color'; im.source = 'SEQUENCE'; iu = nd.image_user; iu.frame_duration = 310; iu.frame_start = 1078; iu.frame_offset = off; iu.use_cyclic = False; iu.use_auto_refresh = True
        a_, b_, _ = t.xyz(u); near = b_.step(.0, .03) * t.rng(b_, .10, .86, 1., 0.)      # 뒤쪽 틈에서 가장 짙고 위로 가며 옅어진다. 아랫도리는 뚜껑에 가려 뚜껑 뒤에서 피어오른다
        a = ((t.xyz(q)[0] ** 1.1) * op * near * .88 - .010).clamp(); sh = t.n('ShaderNodeEmission', {0: (1., .94, .85), 1: a * W_});      # 빛을 받는 몫(Diffuse)을 두면 깊이 자료에 한 점짜리 구멍이 생겨, 앞뒤 장을 겹치는 화질 단계에서 희고 검은 점으로 튄다(12-26). 스스로 내는 빛만 쓴다
        sh = t.n('ShaderNodeAddShader', {0: t.n('ShaderNodeBsdfTransparent', {0: t.gray(1. - a * .60)}), 1: sh}); m = t.end(sh)
        c = np.array([x + dx, y + dy, SZ - SINK + .125 + dz]); f = cam - c; an = np.unwrap(np.arctan2(f[:, 0], -f[:, 1])); b = B(i); b.add(np.array([(-w / 2 * mir, 0, 0), (w / 2 * mir, 0, 0), (-w / 2 * mir, 0, 1.12), (w / 2 * mir, 0, 1.12)]), np.array([[0, 1, 3, 2]]), [(0, 0), (w, 0), (0, 1.12), (w, 1.12)]); o = b.obj(f'kitchen_steam{i}', [m], tuple(c)); C.key(o, 'rotation_euler', fr, an, 2); [(setattr(o, 'hide_render', h_), o.keyframe_insert('hide_render', frame=f_)) for f_, h_ in ((1, True), (1079, False))]; o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
def jori(b, c, s=1., rx=0., rz=0., n=27, seed=0, nail=None):
    """조리: 가는 대오리를 부챗살로 펴고 가로로 엮은 것. 자루가 아래"""
    r = np.random.default_rng(seed)
    with b.at(c, rx=rx, rz=rz, sc=s):
        W = lambda v: .012 + .083 * np.sin(np.clip(v, 0, 1) * math.pi * .60).clip(0) ** .9; S = lambda u, v: np.stack(np.broadcast_arrays(-(.052 * np.sin(np.pi * np.clip(v, 0, 1) ** .75).clip(0) * (1 - .55 * u * u) + .012), W(v) * np.sin(u * 1.35) / np.sin(1.35), .165 * np.maximum(v, 0) ** .92 * (1 - .10 * u * u)), -1)
        for u in np.linspace(-1, 1, n): v = np.linspace(-.02, 1, 14); P = S(np.full(14, u + r.normal() * .012), v); tl = np.stack([-.010 + .004 * r.normal(size=5), u * .010 + np.linspace(0, 1, 5) * u * .012 * r.uniform(0, 2), np.linspace(-.155 - r.random() * .035, -.01, 5)], 1); b.tube(np.concatenate([tl, P]), .00125 * r.uniform(.8, 1.2), 5, 0)
        for v in np.concatenate([np.linspace(.16, .97, 25)]): u = np.linspace(-1.02, 1.02, n * 2 + 1); P = S(u, np.full_like(u, v + r.normal() * .003)); P[:, 0] += .0014 * np.where(np.arange(len(u)) % 4 < 2, 1, -1) * (1 if int(v * 100) % 2 else -1); b.tube(P, .0010, 5, 0)
        ringp((-.010, 0, -.010), .0125, .0022, b, 0); ringp((-.010, 0, -.016), .0125, .0022, b, 0); ringp((-.010, 0, -.075), .0115, .0022, b, 0); ringp((-.010, 0, -.080), .0115, .0022, b, 0); u = np.linspace(-1.03, 1.03, 30); b.tube(S(u, np.full(30, 1.)), .0026, 6, 0); e = [S(np.array([k]), np.array([1.]))[0] for k in (-.16, .16)]
    if nail is not None:      # 테에 맨 노끈 고리가 못에 걸린다
        A = C.rot(rx, 0, rz) * s; p0, p1 = [np.asarray(c) + A @ q for q in e]; w = np.asarray(nail); tp = w + np.array([-.004, 0, .0035]); b.tube(np.array([p0 + [0, 0, -.006], p0 * .5 + tp * .5 + [-.003, .003, 0], tp + [0, .0035, -.002], tp, tp + [0, -.0035, -.002], p1 * .5 + tp * .5 + [-.003, -.003, 0], p1 + [0, 0, -.006]]), .0013, 6, 0)
# 12-26 14:45: 처음 보는 눈 둘이 짚은 김·주걱·행주만 새 판(mod_kitchen_w)의 것으로 바꿨다. 부뚜막·불·벽은 고침 5 그대로
def tools():
    """벽에 걸린 살림: 조리 둘, 나무 주걱, 바가지, 국자, 석쇠, 소쿠리"""
    st = M.plain('kitchen_jori', (.155, .110, .066), .62, var=.35, spots=.4, bump=.0004, sc=90., dus=.25); b = B(110); xw = X1 - .058; jori(b, (xw, 1.885, 1.070), 1.0, 5, 7, 27, 1, (X1 - .080, 1.875, 1.288)); jori(b, (xw - .004, 1.640, 1.062), .93, -7, -12, 25, 2, (X1 - .080, 1.662, 1.284)); b.obj('kitchen_jori', [st])
    t = M.T('kitchen_jugeok'); u = t.uv(); a, c_, _ = t.xyz(u); q = t.vec(a * 5., c_ * 120., 2.); g, g2 = t.noise(q, 1., 6, .65), t.noise(t.vec(a * 14., c_ * 420., 5.), 1., 3); n, m = t.noise(u, 16., 6, .65), t.noise(u, 90., 4, .7); k = t.mix(g.step(.3, .7), (.030, .023, .017), (.078, .060, .043)); k = t.mix(g2.step(.55, .75) * .5, k, (.045, .028, .017)); k = t.mix(n.step(.45, .68) * .65, k, t.mul(k, (.42, .37, .33))); hd = (t.rng(a + (n - .5) * .05 + (g - .5) * .035, .205, .315)).clamp(); k = t.mix(t.rng(a + (n - .5) * .10, .10, .27) * .60, k, t.mul(k, (.34, .29, .25))); k = t.mix(hd, k, t.mix((m * .5 + n * .7 + g * .3).step(.45, 1.0), (.0008, .0006, .0005), (.0024, .0018, .0014))); k = t.mix(t.rng(a + (n - .5) * .05, .07, .0) * .8, k, (.030, .021, .015)); ed = t.attr('edge') * (n * .6 + m * .6).step(.52, .72); k = t.mix(ed * (.75 - hd * .68), k, (.105, .080, .057)); wd = t.done(color=k, rough=(.55 + (n - .5) * .5 - hd * .10).clamp(), bump=[(g, .0014), (g2, .0004)], spec=.13 - hd * .112 - hd * .10); L = .462; t = np.linspace(0, 1, 46); w = .7 * np.where(t < .60, .017 + .004 * t, .0195 + .058 * np.sin(np.clip((t - .60) / .40, 0, 1) * math.pi * .72) ** 1.1); w[-6:] *= np.sqrt(np.clip(1 - (np.arange(6) / 5.6) ** 2, .02, 1)); u = np.linspace(-1, 1, 17); T_, U = np.meshgrid(t, u, indexing='ij'); w = w * (1 + .02 * f2(t * 3, 0, 1., 2, 5)); th = .0068 * (1 - .45 * sm(T_, .6, .95)) * np.sqrt(np.clip(1 - np.abs(U) ** 4, 0, 1)) + .0008; cup = -.0085 * sm(T_, .62, .85) * (1 - U * U); b = B(111)
    with b.at((X1 - .196, 1.262, SZ + .004), ry=22., rz=0): 
        for sg in (1, -1): P = np.stack([sg * th + cup, U * w[:, None], T_ * L], 2); b.grid(P, np.stack([T_ * L, U * w[:, None]], 2), 0, edge=(np.abs(U) > .9).astype(float), flip=sg > 0)
    b.obj('kitchen_jugeok', [wd]); b = B(112); al = M.metal('kitchen_sts', (.135, .130, .122), .50, .0006, .8); ye = M.metal('kitchen_yangeun', (.62, .52, .30), .40, .0016, .6)
    # 국자(스테인리스)와 걸개, 석쇠
    y = 2.475; hc = np.array([xw + .022, y + .004, .925]); Rm = C.rot(0, -62, 0); rim = hc + Rm @ np.array([.0400, 0, .0025]); rim = rim if rim[2] > hc[2] else hc + Rm @ np.array([-.0400, 0, .0025]); lo = hc + Rm @ np.array([np.sign((Rm.T @ (rim - hc))[0]) * .033, 0, -.013]); P = np.array([(xw + .020, y, 1.225), (xw + .012, y, 1.20), (xw + .018, y + .001, 1.10), rim * .75 + np.array([xw + .018, y + .001, 1.10]) * .25, rim + (rim - lo) * .10, rim * .4 + lo * .6, lo]); tt = np.linspace(0, 1, 40); P = np.stack([np.interp(tt, np.linspace(0, 1, 7), P[:, i]) for i in range(3)], 1); P = np.concatenate([P[:1], (P[:-2] + P[1:-1] * 2 + P[2:]) / 4, P[-1:]]); b.tube(P, .0050, 10, 0, squash=.42)
    with b.at(tuple(hc), ry=-62): b.lathe([(.001, -.028), (.018, -.025), (.032, -.014), (.0395, .002), (.0405, .003), (.0385, .003), (.031, -.012), (.017, -.023), (.001, -.026)], (0, 0, 0), 36)
    ringp((xw + .022, y, 1.232), .008, .0018, b, 0, rot=C.rot(0, 90, 0)); b.obj('kitchen_gukja', [al]); b = B(113); y0, z0 = 2.80, .90
    for i in range(12): q = i / 11 * .24 - .12; b.cyl((xw + .012, y0 + q, z0 - .13), (xw + .012, y0 + q, z0 + .13), .0011, None, 5); b.cyl((xw + .0135, y0 - .12, z0 + q * 1.08), (xw + .0135, y0 + .12, z0 + q * 1.08), .0011, None, 5)
    b.tube([(xw + .012, y0 - .12, z0 - .13), (xw + .012, y0 + .12, z0 - .13), (xw + .012, y0 + .12, z0 + .13), (xw + .012, y0 - .12, z0 + .13), (xw + .012, y0 - .12, z0 - .13)], .0028, 6); b.tube([(xw + .012, y0 - .03, z0 + .13), (xw + .008, y0, z0 + .30), (xw + .012, y0 + .03, z0 + .13)], .0028, 6); b.obj('kitchen_seoksoe', [M.plain('kitchen_wire', (.05, .038, .030), .6, metal=.6, spots=.5, dus=.3)])
    # 못
    b = B(114); [b.cyl((X1 - .03, yy, z), (X1 - .078, yy + .002, z + .006), .0022, None, 7) for yy, z in ((1.875, 1.284), (1.662, 1.280), (2.475, 1.240), (2.80, 1.215), (1.085, 1.29))]; b.obj('kitchen_nails', [M.plain('kitchen_nail', (.03, .022, .018), .6, metal=.7)])
    # 바가지(박)
    b = B(115); R = lambda A, z: 1 + .05 * np.cos(A) + .02 * np.sin(A * 3)
    with b.at((X1 - .075, 1.095, 1.155), ry=-96): b.lathe([(.001, -.062), (.03, -.060), (.058, -.046), (.078, -.020), (.085, .006), (.0845, .009), (.081, .008), (.074, -.018), (.055, -.042), (.028, -.055), (.001, -.057)], (0, 0, 0), 60, wob=R)
    b.obj('kitchen_bagaji', [M.plain('kitchen_bak', (.33, .20, .085), .5, spots=.55, var=0., bump=.0008, dus=.25, grim=(1.25, 1.05, (.10, .08, .06), .5))])
def kettle():
    """양은 주전자: 부뚜막 오른쪽 뒤"""
    m = m_yangeun(); bk = M.plain('kitchen_bake', (.018, .017, .016), .45); b = B(120); s = 1.
    K = np.array([(.001, 0), (.066, 0), (.0765, .003), (.091, .017), (.1030, .037), (.1080, .060), (.1055, .083), (.095, .106), (.079, .124), (.0640, .1335), (.0585, .1375), (.0572, .1430), (.0540, .1432)]); q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]); u = np.linspace(0, q[-1], 90); K = np.stack([np.interp(u, q, K[:, i]) for i in (0, 1)], 1)
    for _ in range(26): K[2:-6] = (K[1:-7] + 2 * K[2:-6] + K[3:-5]) / 4      # 통을 둥글게
    b.lathe(K, (0, 0, 0), 128, 0, wob=lambda A, z: 1 + .0035 * np.sin(A * 2 + 1) * np.sin(z * 30)); b.lathe([(.0605, .1405), (.0600, .1435), (.0560, .1465), (.0470, .1510), (.0360, .1548), (.0240, .1578), (.0120, .1597), (.001, .1602)], (0, 0, 0), 96); b.lathe([(.006, .159), (.0055, .166), (.0095, .1695), (.0135, .1735), (.0145, .1785), (.0128, .1835), (.0080, .1868), (.001, .1878)], (0, 0, 0), 40, 1)
    t = np.linspace(0, 1, 34); P = np.stack([.092 + .087 * t + .012 * np.sin(t * 6.28), 0 * t, .060 + .087 * t ** 1.4 + .006 * np.sin(t * 6.28)], 1); b.tube(P, np.linspace(.023, .0095, 34), 30, 0, False); ringp(P[-1], .0098, .0011, b, 0, rot=C.rot(0, 52, 0)); a = np.linspace(.12, math.pi - .12, 44); H = np.stack([.0885 * np.cos(a), 0 * a, .121 + .121 * np.sin(a) ** .8], 1); b.tube(H, .0026, 10, 0); b.tube(H[14:30], np.concatenate([[.0045, .0066], np.full(12, .0074), [.0066, .0045]]), 14, 1)
    for sg in (1, -1):      # 얇은 양은 귀: 몸통에 리벳 둘로 붙고 구멍에 손잡이 철사가 꿰인다
        with b.at((sg * .0870, 0, .1235), ry=sg * 14): b.box((0, 0, -.004), (.0016, .026, .020), bev=.0007); b.cyl((-.0008, 0, .007), (.0008, 0, .007), .0095, None, 24); [b.cyl((sg * .0006, k, -.007), (sg * .0026, k, -.007), .0026, .0018, 12) for k in (-.008, .008)]; b.cyl((-.0045, 0, .009), (.0045, 0, .009), .0030, None, 12)
    b.obj('kitchen_jujeon', [m, bk], (-3.645, 1.072, SZ + .006), (0, 0, 158))
def m_yangeun(name='kitchen_jujeon', c=(.175, .135, .075)):
    """오래 쓴 양은: 노란 막이 닳아 허옇고, 밑은 불에 그을리고, 물때와 잔 흠"""
    t = M.T(name); p = t.objco(); z = t.xyz(p)[2]; n, m, f = t.noise(p, 11., 6, .65), t.noise(p, 70., 5, .7), t.noise(t.map(p, (6., 6., 60.)), 6., 3); k = t.mix((n * .7 + m * .5).step(.45, .75) * .7, c, (.14, .130, .112)); k = t.mix(m.step(.55, .75) * .45, k, (.17, .13, .09)); so = (t.rng(z, .095, .012) + (n - .5) * 1.0 + (m - .5) * .3).clamp(); k = t.mix(so * .92, k, (.022, .018, .015)); return t.done(color=M.dust(t, k, .16), rough=(.30 + n * .26 + (m - .5) * .3 + so * .3).clamp(), bump=[(t.noise(p, 13., 2), .0022), (f, .0003), (m, .0004)], metal=(1. - so * .8 - m.step(.55, .75) * .3).clamp())
def glove(P, c, a, s=1., curl=.0, open_=False):
    """목장갑 한 짝의 거리장: 손등이 위, 손가락이 +a 쪽"""
    ca, sa = math.cos(a), math.sin(a); Q = [((P[0] - c[0]) * ca + (P[1] - c[1]) * sa) / s, (-(P[0] - c[0]) * sa + (P[1] - c[1]) * ca) / s, (P[2] - c[2]) / s]; zz = Q[2] * 1.7; q = (Q[0], Q[1], zz); d = np.sqrt(np.maximum(np.abs(Q[0]) - .038, 0) ** 2 + np.maximum(np.abs(Q[1]) - .032, 0) ** 2 + zz ** 2) - .014
    for i, (y, L, an) in enumerate(((-.034, .066, -.12), (-.012, .078, -.02), (.012, .074, .06), (.033, .058, .20))): e = (.046 + L * math.cos(an), y + L * math.sin(an), curl * (.010 + .006 * i)); d = smin(d, cap3(q, (.038, y, 0), e, .0125, .0105), .006)
    d = smin(d, cap3(q, (-.022, -.030, 0), (.030, -.074, .004), .0135, .0110), .010); w = np.sqrt((np.maximum(np.abs(Q[0] + .078) - .034, 0)) ** 2 + np.maximum(np.abs(Q[1]) - .026, 0) ** 2 + zz ** 2) - .0125 + .0012 * np.sin(Q[1] * 1400); d = smin(d, w, .012); h_ = np.sqrt(np.maximum(np.abs(Q[0] + .118) - .040, 0) ** 2 + np.maximum(np.abs(Q[1] - .001) - .026, 0) ** 2 + (zz * .82) ** 2) - .0072; return (np.maximum(d, -h_) if open_ else d) * s * .62
GLOVES = os.environ.get('GLOVES', '0') == '1'
def seat():
    """할머니 자리: 앉은뱅이 나무 의자와 헌 방석, 벗어 둔 목장갑"""
    x, y = SEAT; z = float(floor_h(x, y)); wd = m_wood('kitchen_seatw', (.034, .026, .014), (.115, .086, .048), (.35, .8), 'worn_planks', dus=.12); b = B(100); rz = -24
    with b.at((x, y, z), rz=rz): b.box((0, 0, .135), (.33, .225, .024), bev=.006); [b.box((q, 0, .064), (.022, .20, .122), bev=.004, grain=1) for q in (-.125, .125)]; b.box((0, 0, .072), (.24, .02, .045), bev=.003)
    b.jit(.002, 5.); b.obj('kitchen_seat', [wd])
    if not GLOVES: return      # 끝 장면에서 잘린 손으로 읽혀 장갑과 방석을 뺐다(고침 5)
    n = 90; u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)); e = np.clip((1 - np.abs(u) ** 5) * (1 - np.abs(v) ** 5), 0, 1) ** .60; sx, sy = .158 * (1 - .05 * (v * v) * (1 - u * u)), .112 * (1 - .06 * (u * u)); dn = .30 * np.exp(-((u + .1) / .50) ** 2 - ((v - .05) / .45) ** 2) + .32 * np.exp(-(u / .10) ** 2 - (v / .11) ** 2); X, Y = u * sx * (1 - .03 * v ** 2), v * sy; zt = e * (.052 * (1 - dn)) + .0030 * f2(X, Y, 16., 3, 5) * e + .002 * e * np.sin(u * 14 + 3 * f2(X, Y, 9., 2, 8)) * np.abs(u) ** 2; b = B(101); hang_ = -.012 * np.clip(np.abs(u) * sx - .150, 0, 1) / .5 - .014 * np.clip(np.abs(v) * sy - .108, 0, 1) / .5
    with b.at((x, y, z + .150), rz=rz + 9): uv = np.stack([X, Y], 2); b.grid(np.stack([X, Y, .004 + zt + hang_ * .8], 2), uv, 0, rnd=.5); b.grid(np.stack([X, Y, .002 - e * .008 + hang_ * .8], 2), uv, 0, rnd=.5, flip=True); q = np.concatenate([np.stack([X[0], Y[0], hang_[0] * .8 + .003], 1), np.stack([X[:, -1], Y[:, -1], hang_[:, -1] * .8 + .003], 1), np.stack([X[-1], Y[-1], hang_[-1] * .8 + .003], 1)[::-1], np.stack([X[:, 0], Y[:, 0], hang_[:, 0] * .8 + .003], 1)[::-1]])[::2]; b.tube(q, .0032, 6, 1)
    t = M.T('kitchen_bangseok'); uu = t.uv(); a, c_, _ = t.xyz(uu); n1, n2 = t.noise(uu, 9., 6, .65), t.noise(uu, 60., 4, .7); S = lambda q, f, lo: t.math('SINE', q * f).step(lo, lo + .05); w = t.math('SINE', a * 6283. / 1.6) * t.math('SINE', c_ * 6283. / 1.6); k = t.mix(S(a, 75., .2) * .85, (.034, .022, .016), (.115, .078, .046)); k = t.mix(S(c_, 75., .2) * .55, k, (.125, .062, .040)); k = t.mix(S(a, 75., .93) * .8, k, (.030, .034, .037)); k = t.mix(S(c_, 75., .93) * .8, k, (.030, .034, .037)); k = t.mix(n1.step(.35, .75) * .55, k, t.mul(k, (.50, .44, .38))); k = t.mix(n2.step(.55, .75) * .3, k, (.23, .20, .17)); m1 = t.done(color=t.mul(k, t.gray(w * .10 + .92)), rough=.92, sheen=.3, bump=[(w, .0004), (n2, .0012)], spec=.2); b.obj('kitchen_bangseok', [m1, M.cloth('kitchen_piping', (.10, .06, .055))], angle=80)
    def gl():
        """고무장갑 한 짝(납작하게 눌린 것): 손가락 +x, 손목 끝 -x. 바깥선은 2차원 거리, 두께는 자리마다 다르게"""
        h = .0020; P = grid3((-.245, -.100, -.020), (.135, .080, .028), h); x, y = P[0][:, :, 0], P[1][:, :, 0]; Q = (x, y, 0 * x); d = np.hypot(np.maximum(np.abs(x) - .022, 0), np.maximum(np.abs(y) - .019, 0)) - .023
        for y0, L, an, r in ((-.031, .060, -.13, .0098), (-.0105, .074, -.03, .0104), (.0115, .069, .05, .0104), (.0325, .052, .19, .0094)): d = smin(d, cap3(Q, (.030, y0, 0), (.040 + L * math.cos(an), y0 + L * math.sin(an), 0), r + .001, r), .005)
        d = smin(d, cap3(Q, (-.028, -.020, 0), (.022, -.070, 0), .0145, .0108), .012); u = np.clip((-.030 - x) / .205, 0, 1); d = smin(d, np.maximum(np.abs(y + .001) - (.0365 + .0195 * u ** 1.3), np.maximum(-.235 - x, x + .020)), .022)
        g = lambda c, w: np.exp(-((x - c) / w) ** 2); T_ = .0066 - .0022 * sm(-x, .02, .10) + .0030 * sm(-x, .185, .232) + .0021 * g(-.232, .0030) + .0011 * (g(-.219, .0022) + g(-.209, .0022) + g(-.199, .0022)) + .0008 * f2(x, y, 26., 3, 5); zc = .0032 * np.sin(x * 190 + 3 * f2(x, y, 14., 2, 4)) * np.exp(-((x + .060) / .034) ** 2) + .0030 * f2(x, y, 13., 3, 9) + .0022 * f2(x * 2.2, y * .6, 20., 2, 12) + 1.1 * np.maximum(x - .055, 0) ** 2
        z = P[2] - zc[:, :, None]; T_ = T_[:, :, None]; D = np.hypot(np.maximum(d[:, :, None] + T_, 0), z) - T_; sl = np.maximum(np.maximum(np.abs(z) - (.0010 + .0042 * sm(-x, .185, .235))[:, :, None], (d + .0042)[:, :, None]), (x + .150)[:, :, None]); D = np.maximum(D, -sl); V, F = nets(D, (-.245, -.100, -.020), h); return dict(V=V.astype('f4'), F=F.astype('i4'))
    d = C.cached('kitchen/gomu3', gl); V0 = d['V'].astype(float); b = B(102); ed = -.112
    for i, (gx, gy, yaw, mir, up) in enumerate(((-.066, -.004, 84., 1, 0.), (.046, -.064, -66., 1, .0105))):      # 한 짝은 손목이, 겹쳐 얹은 짝은 손가락이 앞 모서리로 늘어진다
        V = V0 * (1, mir, 1); a = math.radians(yaw); X_, Y_ = gx + V[:, 0] * math.cos(a) - V[:, 1] * math.sin(a), gy + V[:, 0] * math.sin(a) + V[:, 1] * math.cos(a); zs = lambda px, py: bil(zt, np.clip((py / .112 + 1) / 2 * (n - 1), 0, n - 1), np.clip((px / .158 + 1) / 2 * (n - 1), 0, n - 1)); lift = up * (1 - .55 * sm(X_, .02, .10)) if i else 0.; r_ = .017; sg = np.where(Y_ < 0, 1., -1.); s = np.maximum(np.abs(Y_) + ed, 0); th = np.minimum(s / r_, 1.50); hang = np.maximum(s - 1.50 * r_, 0); Yc = np.clip(Y_, ed, -ed); base = zs(X_, Yc) + .0045 + lift; nz_ = V[:, 2] + .0055
        Yb = Yc - sg * (r_ * np.sin(th) + hang * .07 + np.sin(th) * lift * .8); Zb = base - r_ * (1 - np.cos(th)) - hang; Zb = Zb; b.add(np.stack([X_ + .012 * hang / .1 * (1 if i else -1), Yb - sg * np.sin(th) * nz_, Zb + np.cos(th) * nz_], 1), d['F'] if mir > 0 else d['F'][:, ::-1], np.stack([V0[:, 0], V0[:, 1]], 1), rnd=.3 + .4 * i, mat=0)
    t = M.T('kitchen_jangap'); u_ = t.uv(); p = t.objco(); a, c_, _ = t.xyz(u_); n1, n2, n3 = t.noise(p, 13., 5, .65), t.noise(p, 75., 4, .7), t.noise(p, 420., 2, .6); k = t.mix(n1.step(.3, .75), GOMU, tuple(q * w for q, w in zip(GOMU, (.70, .62, .62)))); k = t.mix(t.rng(a, .055, .120) * n2.step(.35, .7) * .45, k, (.36, .145, .125)); k = t.mix((n1 * .6 + n2 * .5).step(.52, .74) * .50, k, (.12, .070, .055)); m = t.done(color=k, rough=(.43 + (n2 - .5) * .40 + (n1 - .5) * .25).clamp(), bump=[(n2, .0009), (n3, .00025)], spec=.38, sss=.04, sscale=.003); b.obj('kitchen_jangap', [m], (x, y, z + .150), (0, 0, rz + 9), angle=80)
GOMU = (.225, .036, .040)
def kindling():
    """불쏘시개: 콩대 한 줌, 구긴 신문지, 부지깽이, 라이터"""
    r = np.random.default_rng(130); b = B(130); cx, cy = -4.47, 1.06
    def stick(p, d, L, R, dep=0):      # 마디마다 조금씩 꺾이는 잔가지. 끝은 뾰족하거나 부러짐
        m = max(3, int(L / .035)); P = [np.asarray(p, float)]; d = C.unit(d); K = []
        for j in range(m): d = C.unit(d + r.normal(size=3) * (.17, .17, .09) * (1 + .5 * (r.random() < .25))); P.append(P[-1] + d * L / m); K.append(d)
        P = np.array(P); P[:, 2] = np.maximum(P[:, 2], floor_h(P[:, 0], P[:, 1]) + R); sn = r.random() < .45 and dep == 0; rr = np.linspace(R, R * (.62 if sn else .22), m + 1); b.tube(P, rr * (1 + .10 * r.normal(size=m + 1)), 7 if R > .0014 else 5, 0, wob=.10, rnd=r.random())
        if sn: v = K[-1]; [b.tube(np.array([P[-1] - v * .004, P[-1] + (v + r.normal(size=3) * .25) * r.uniform(.004, .010)]), [R * .34, R * .06], 4, 0) for _ in range(3)]
        if dep < 2:
            sd = 1
            for j in range(1, m):
                if r.random() < (.72 if dep == 0 else .45): sd = -sd; v = K[j]; w = C.unit(np.cross(v, (0, 0, 1)) + 1e-6); a_ = math.radians(r.uniform(28, 55)); q = v * math.cos(a_) + (w * sd + np.array([0, 0, r.normal() * .5])) * math.sin(a_); stick(P[j], q, L * r.uniform(.18, .42) * (1 - .5 * j / m), rr[j] * r.uniform(.45, .65), dep + 1)
    for i in range(30):
        a = math.radians(r.normal(24, 13) if i % 5 else r.uniform(-50, 95)); L = r.uniform(.26, .50); ox, oy = r.normal() * .040, r.normal() * .048; h = .008 + .055 * r.random() * math.exp(-(oy / .06) ** 2); e = np.array([math.cos(a), math.sin(a), r.normal() * .06]); stick((cx + ox - e[0] * L / 2, cy + oy - e[1] * L / 2, h), e, L, r.uniform(.0014, .0031))
    t = M.T('kitchen_kongdae'); u = t.uv(); q = t.attr('rnd'); n, m = t.noise(t.objco(), 40., 5, .65), t.noise(t.map(u, (8., 300., 1.)), 1., 3); c = t.mix(q, (.050, .032, .021), (.135, .088, .054)); c = t.mix(n.step(.42, .68) * .6, c, (.026, .018, .013)); c = t.mix(t.noise(t.objco(), 90., 3, .6).step(.60, .72) * .45, c, (.17, .145, .115)); c = t.mul(c, t.gray(m * .7 + .6)); b.obj('kitchen_kongdae', [t.done(color=c, rough=.78, bump=(m + n, .0008)), M.plain('kitchen_kkoji', (.33, .25, .15), .7, var=.4)]); st = M.plain('kitchen_bujikkaeng', (.030, .024, .021), .55, metal=.55, spots=.6, wear=((.10, .05, .025), .5)); b = B(131); P = np.array([(-4.335, 1.215, .012), (-4.55, 1.19, .013), (-4.80, 1.150, .014), (-5.02, 1.105, .016)]); t_ = np.linspace(0, 1, 16); P = np.stack([np.interp(t_, np.linspace(0, 1, 4), P[:, i]) for i in range(3)], 1); P[:, 1] += .012 * np.sin(t_ * 5); P[:, 2] = floor_h(P[:, 0], P[:, 1]) + .0085; b.tube(P, .0072, 10, 0, wob=.05); b.obj('kitchen_bujikkaeng', [st])
def lighter():
    b = B(140); b.box((0, 0, .0055), (.056, .0225, .0105), bev=.0035, mat=0); b.box((.0335, 0, .0055), (.013, .0215, .0100), bev=.0015, mat=1); b.cyl((.041, -.006, .0070), (.041, .006, .0070), .0042, None, 14, mat=1); b.box((.040, 0, .0030), (.010, .009, .004), bev=.001, mat=2); b.obj('kitchen_lighter', [M.plain('kitchen_ltbody', (.035, .13, .15), .22, spots=.1, sss=.2, coat=.3), M.metal('kitchen_ltcap', (.6, .6, .58), .3, .0002), M.plain('kitchen_ltbtn', (.42, .05, .035), .4)], (-4.125, 1.235, SZ + .0015), (0, 1, 62))
def woodpile():
    """서쪽 벽 밑 장작더미: 굵기·길이가 제각각인 쐐기꼴 장작을 떨어뜨려 쌓고, 몇 개는 비스듬히 얹히거나 바닥에 굴러 있다"""
    mt = [m_bark('kitchen_pbark', .46), m_split('kitchen_psplit', .35), m_logend('kitchen_pend', .45)]; P = []; r = np.random.default_rng(151); A = (48, 74, 96, 62, 360, 118, 52, 84, 360, 66, 104, 58, 142, 78, 360, 45)
    for i, a in enumerate(A): b = B(i + 150); R = r.uniform(.075, .105) if a < 60 else r.uniform(.058, .088) if a < 110 else r.uniform(.050, .066); R = R if a < 200 else r.uniform(.022, .046); L = r.uniform(.165, .232); g = r.uniform(0, 360); logm(b, (-L, 0, 0), (L, 0, 0), R, g, g + a, (0., 0.), .022, i + 40, .0065, r.normal() * .1); V = np.concatenate(b.V); c = V.mean(0); b.warp(lambda v: v - c); P.append(b.obj(f'kitchen_wd{i}', mt, angle=50))
    N, NX = 66, 6
    def sim():
        bx = B(1); y0, y1, x0, x1 = 1.52, 2.86, X0 + .02, X0 + .60; bx.box((x0 + .6, (y0 + y1) / 2, -.05), (2.4, 3.2, .1), bev=.001); bx.box((x0 - .05, 2.2, 1.), (.1, 3., 2.4), bev=.001); bx.box((x1 + .015, 2.2, .7), (.03, 1.34, 1.5), bev=.001); [bx.box((x0 + .27, y, 1.), (.56, .1, 2.4), bev=.001) for y in (y0 - .05, y1 + .05)]; fl = bx.obj('kitchen_tmpbox', []); ob = []; rr = np.random.default_rng(8); k = np.concatenate([np.concatenate([rr.permutation(len(A)) for _ in range(5)])[:N], (1, 5, 8)])
        for i in range(N): top = i >= N - NX; ob.append(C.dup(P[k[i]], (x0 + .275 + rr.normal() * .022, y0 + .12 + (i % 8) * .157 + rr.normal() * .01, .12 + (i // 8) * .19 + rr.random() * .03 + .06 * top), (rr.uniform(0, 360), rr.normal() * 2, 180 * int(rr.integers(2)) + (rr.normal() * 5 if not top else rr.choice([-1, 1]) * rr.uniform(14, 30)))))
        for q, (x, y, a) in zip(k[N:], ((-5.36, 1.98, 63), (-5.42, 2.62, 104), (-5.33, 2.33, 25))): ob.append(C.dup(P[q], (x, y, .13), (rr.uniform(0, 360), 0, a)))
        bpy.context.view_layer.update(); M_ = C.settle(ob, [fl], 120, .6, .8); [bpy.data.objects.remove(o) for o in ob + [fl]]; return dict(M=M_, k=k)
    d = C.cached('kitchen/pile2', sim)
    for m, k in zip(d['M'], d['k']): o = C.dup(P[int(k)], (0, 0, 0), name='kitchen_pile'); o.matrix_world = C.Matrix(m)
    [C.hide(o) for o in P]; b = B(170)
    for y in (1.49, 2.90): b.tube([(X0 + .30, y, 0), (X0 + .29, y + .005, .6), (X0 + .31, y - .004, 1.18)], .026, 10, 0, wob=.08)
    b.obj('kitchen_malttuk', [mt[0]])
def bowl(b, c, r, h, mat=0, up=True, k=40, th=.0028, foot=.45):
    t = np.linspace(0, 1, 9); O_ = [(.001, .004)] + [(r * foot, 0.)] + [(r * (foot + (1 - foot) * q ** .55), h * (.06 + .94 * q ** 1.25)) for q in t]; I_ = [(max(.001, a - th), z) for a, z in O_[::-1][:-2]]; pr = O_ + [(r - th * .3, h + .001)] + I_ + [(.001, h * .10)]; pr = pr if up else [(a, h - z) for a, z in pr]; b.lathe(pr if up else pr, c, k, mat)
def cupboard():
    """찬장: 유리 미닫이 두 짝, 안에 사발과 접시"""
    x0, x1, y0, y1, H = -4.33, -3.45, 4.12, 4.47, 1.62; w = M.pbr('kitchen_chan', 'fine_grained_wood', 1.0, val=1.0, sat=.9, rough=(.35, .7), wear=((.24, .16, .09), .5), dus=.25, grim=(1.9, .9, (.10, .08, .06), .55)); b = B(180); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; W, D = x1 - x0, y1 - y0
    for x in (x0 + .011, x1 - .011): b.box((x, cy, H / 2 + .04), (.022, D, H - .08), bev=.003, mat=1)
    for z in (.10, .72, 1.10, 1.36, H): b.box((cx, cy, z), (W + (.03 if z == H else -.02), D + (.02 if z == H else -.01), .020), bev=.003)
    b.box((cx, y1 - .006, H / 2), (W - .02, .008, H - .1)); [b.box((x, y, .05), (.045, .045, .10), bev=.003) for x in (x0 + .03, x1 - .03) for y in (y0 + .03, y1 - .03)]
    for i, (a, c) in enumerate(((x0 + .022, cx + .02), (cx - .02, x1 - .022))):
        y = y0 + .012 + .016 * i
        for x in (a + .017, c - .017): b.box((x, y, 1.165), (.034, .014, .85), bev=.002)
        for z in (.755, 1.575): b.box(((a + c) / 2, y, z), (c - a, .014, .034), bev=.002)
        b.box(((a + c) / 2, y + .01, .41), (c - a - .008, .016, .58), bev=.003); b.box(((a + c) / 2, y - .002, .41), (c - a - .11, .010, .46), bev=.004); b.blob(((c - .05) if i == 0 else a + .05, y - .010, .45), .011, 2, .02)
    ws = M.pbr('kitchen_chanside', 'fine_grained_wood', 1.0, val=.42, sat=.8, rough=(.82, .97), wear=((.10, .07, .045), .15), spec=.08, grim=(1.9, .5, (.08, .06, .045), .6)); o = b.obj('kitchen_chanjang', [w, ws]); wl = bpy.data.objects.get('kitchen_winlight')
    if wl: q = bpy.data.collections.new('kitchen_nowin'); q.objects.link(o); wl.light_linking.receiver_collection = q; q.collection_objects[0].light_linking.link_state = 'EXCLUDE'      # 창 바로 옆이라 옆 널 모서리만 전등 띠처럼 타던 것
    g = B(181); [g.add([(a, y0 + .012 + .016 * i, .77), (c, y0 + .012 + .016 * i, .77), (c, y0 + .012 + .016 * i, 1.56), (a, y0 + .012 + .016 * i, 1.56)], np.array([[0, 1, 2, 3]])) for i, (a, c) in enumerate(((x0 + .05, cx - .01), (cx + .01, x1 - .05)))]; o = g.obj('kitchen_changlass', [M.glass('kitchen_glass', .30)]); o.visible_shadow = False
    d = B(182); r = d.r
    for z in (.73, 1.11, 1.37):
        x = x0 + .10
        while x < x1 - .09:
            R = r.uniform(.050, .085); n = int(r.integers(2, 6)); m = int(r.integers(0, 3))
            for i in range(n): bowl(d, (x + r.normal() * .003, cy + .02 + r.normal() * .01, z + .002 + i * (.020 if R < .07 else .012)), R, .05 if R < .07 else .026, m, True, 28)
            x += R * 2 + r.uniform(.01, .04)
    d.obj('kitchen_dishes', [M.plain('kitchen_white', (.58, .57, .53), .22, coat=.4, spots=.1), M.plain('kitchen_celadon', (.30, .37, .32), .25, coat=.4), M.metal('kitchen_bab', (.55, .55, .54), .25)]); e = B(183); bowl(e, (cx - .15, cy, H + .012), .17, .13, 0, False, 48); e.lathe([(.001, 0), (.16, 0), (.165, .012), (.16, .016), (.001, .010)], (cx + .22, cy, H + .012), 48, 1); e.obj('kitchen_chantop', [M.plastic('kitchen_bg1', (.30, .06, .05), .3), bpy.data.materials['kitchen_yangeun']])
def sink():
    """서쪽 벽 안쪽: 스테인리스 싱크대, 두 구 가스레인지, 바구니, 세제, 고무장갑"""
    x0, x1, y0, y1, H = X0 + .02, X0 + .55, 3.02, 4.36, .82; lam = M.plain('kitchen_lam', (.46, .45, .40), .38, spots=.22, wear=((.22, .17, .12), .8), grim=(0., .45, (.22, .18, .13), .8)); st = M.metal('kitchen_sus', (.50, .50, .49), .28, .0012, .6, 40.); bk = M.plain('kitchen_black', (.02, .02, .02), .4, spots=.3); b = B(190); cy = (y0 + y1) / 2; b.box(((x0 + x1) / 2 - .01, cy, .44), (x1 - x0 - .04, y1 - y0 - .02, .70), bev=.002); n = 3
    for i in range(n): w = (y1 - y0 - .02) / n; y = y0 + .01 + w * (i + .5); b.box((x1 - .012, y, .45 + b.r.normal() * .003), (.018, w - .006, .64), bev=.003); b.box((x1 + .004, y + (w * .36 if i % 2 else -w * .36), .60), (.014, .012, .10), bev=.004, mat=1)
    b.box(((x0 + x1) / 2 - .03, cy, .05), (x1 - x0 - .1, y1 - y0 - .05, .10), mat=2); b.obj('kitchen_sinkbox', [lam, st, bk]); b = B(191); yb0, yb1, xb0, xb1 = 3.20, 3.66, x0 + .09, x1 - .07
    for a, c, e, f in ((x0, x1, y0, yb0), (x0, x1, yb1, y1), (x0, xb0, yb0, yb1), (xb1, x1, yb0, yb1)): b.box(((a + c) / 2, (e + f) / 2, H), (c - a, f - e, .012), bev=.001)
    b.box((x1 - .004, cy, H - .014), (.010, y1 - y0, .036), bev=.003); b.box((x0 + .005, cy, H + .05), (.010, y1 - y0, .10), bev=.002); zb = H - .16; b.box(((xb0 + xb1) / 2, (yb0 + yb1) / 2, zb), (xb1 - xb0, yb1 - yb0, .004)); [b.box(((xb0 + xb1) / 2, y, H - .08), (xb1 - xb0, .004, .16)) for y in (yb0, yb1)]; [b.box((x, (yb0 + yb1) / 2, H - .08), (.004, yb1 - yb0, .16)) for x in (xb0, xb1)]; b.tube([(x0 + .04, 3.42, H), (x0 + .04, 3.42, H + .20), (x0 + .07, 3.42, H + .25), (x0 + .17, 3.42, H + .24), (x0 + .20, 3.42, H + .19)], .009, 10); b.obj('kitchen_sus_top', [st]); b = B(192)      # 가스레인지
    cx, gy = (x0 + x1) / 2 + .02, 4.02; b.box((cx, gy, H + .055), (.36, .56, .085), bev=.008); [b.lathe([(.001, .012), (.045, .012), (.050, .004), (.052, 0)], (cx, gy + q, H + .098), 28, 1) for q in (-.14, .14)]
    for q in (-.14, .14):
        ringp((cx, gy + q, H + .125), .085, .004, b, 1); [b.beam((cx + .03 * math.cos(a), gy + q + .03 * math.sin(a), H + .132), (cx + .10 * math.cos(a), gy + q + .10 * math.sin(a), H + .130), .006, .008, .001, 1) for a in np.arange(5) * 1.257]; b.cyl((cx + .18, gy + q, H + .055), (cx + .205, gy + q, H + .055), .018, .016, 20, mat=1)
    b.obj('kitchen_gas', [st, bk]); m2 = bpy.data.materials['kitchen_yangeun']; b = B(193); b.lathe([(.001, 0), (.105, 0), (.112, .006), (.112, .115), (.118, .118), (.116, .121), (.109, .118), (.001, .118)], (0, 0, 0), 60); b.lathe([(.117, .121), (.10, .136), (.03, .148), (.012, .150), (.012, .163), (.017, .168), (.001, .172)], (0, 0, 0), 60); [b.tube([(sg * .112, -.03, .085), (sg * .145, -.02, .09), (sg * .145, .02, .09), (sg * .112, .03, .085)], .004, 6) for sg in (-1, 1)]; b.obj('kitchen_naembi', [m2], (cx, gy + .14, H + .135), (0, 0, 40)); b = B(194); bowl(b, (x0 + .24, 3.88 - .85 + .10, H + .010), .13, .10, 0, True, 44); b.obj('kitchen_sinkbag', [M.plastic('kitchen_mint', (.16, .33, .27), .3)]); b = B(195)
    b.lathe([(.001, 0), (.034, 0), (.036, .01), (.036, .13), (.026, .165), (.013, .18), (.013, .20), (.001, .20)], (x0 + .09, 3.70, H + .006), 28, 0, wob=lambda A, z: 1 - .22 * np.sin(A) ** 2); b.cyl((x0 + .09, 3.70, H + .20), (x0 + .09, 3.70, H + .228), .012, None, 14, mat=1); b.obj('kitchen_seje', [M.plastic('kitchen_sejeb', (.34, .42, .10), .15, .3), M.plastic('kitchen_sejec', (.55, .53, .48), .2)])
def glovehang():
    """싱크대 앞에 걸어 둔 고무장갑"""
    def f():
        P = grid3((-.16, -.12, -.03), (.16, .12, .03), .003); d = glove(P, (.0, 0., 0.), 0., 1.12, .2); V, F = nets(d, (-.16, -.12, -.03), .003); return dict(V=V.astype('f4'), F=F.astype('i4'))
    d = C.cached('kitchen/gomu1', f); m = M.plain('kitchen_gomu', (.42, .115, .13), .42, spots=.2, sss=.05); b = B(196); b.add(d['V'], d['F'], d['V'][:, :2]); o = b.obj('kitchen_gomu', [m], (X0 + .60, 3.33, .70), (0, 82, 3)); C.dup(o, (X0 + .605, 3.47, .68), (0, 80, -6))
def shelfstuff():
    """시렁 위: 소반, 쟁반, 바구니, 전기밥솥 상자. 천장에서 내려온 알전구"""
    z = 1.916; b = B(199); [b.beam((X1 - .28 + q, 1.06, 1.907 + e), (X1 - .28 + q + b.r.normal() * .004, 4.36, 1.907 + e), w, .015, .003) for q, w, e in ((-.078, .158, 0.), (.082, .150, .001))]; b.jit(.0015, 2.); b.obj('kitchen_sirungnul', [m_wood('kitchen_nul', (.010, .0078, .006), (.040, .030, .021), (.6, .95), 'worn_planks', dus=.35, spec=.08)]); b = B(200); cx = X1 - .28
    def soban(y, R, h, tilt=0.):
        with b.at((cx, y, z), ry=tilt): b.lathe([(.001, h - .012), (R - .012, h - .012), (R, h + .008), (R - .004, h + .010), (R - .016, h - .001), (.001, h - .001)], (0, 0, 0), 12, 0); [b.beam((R * .72 * math.cos(a), R * .72 * math.sin(a), 0), (R * .66 * math.cos(a), R * .66 * math.sin(a), h - .01), .028, .016, .004) for a in np.arange(4) * 1.5708 + .785]; [b.beam((R * .70 * math.cos(a), R * .70 * math.sin(a), .05), (R * .70 * math.cos(a + 1.5708), R * .70 * math.sin(a + 1.5708), .05), .012, .014, .002) for a in np.arange(4) * 1.5708 + .785]
    soban(1.42, .20, .20); soban(1.95, .175, .18); b.obj('kitchen_soban', [m_wood('kitchen_sobanw', (.030, .012, .007), (.115, .050, .026), (.3, .7), 'fine_grained_wood', dus=.45)], angle=30); b = B(201); b.lathe([(.001, .0), (.19, 0), (.215, .02), (.219, .02), (.194, -.004), (.001, -.004)], (cx, 1.42, z + .222), 60, 0); bowl(b, (cx + .02, 1.95, z + .195), .15, .10, 0, False, 50); b.lathe([(.001, 0), (.14, 0), (.15, .01), (.15, .15), (.156, .155), (.148, .155), (.142, .012), (.001, .008)], (cx, 2.42, z + .015), 56, 0); b.obj('kitchen_yangs', [m_yangeun('kitchen_yange2', (.54, .50, .42))]); bx = M.pbr('kitchen_boxp', 'plywood', .8, val=1.15, sat=.75, dus=.4) ; b = B(202); b.box((cx, 2.98, z + .16), (.31, .36, .30), bev=.003); b.box((cx - .156, 2.98, z + .17), (.0015, .22, .13), mat=1, bev=0.0004); b.obj('kitchen_boxes', [bx, M.plain('kitchen_boxl', (.16, .20, .28), .6, spots=.3)]); b = B(203)
    for i, (y, R, h) in enumerate(((3.45, .19, .13), (3.86, .17, .12))): bowl(b, (cx, y, z + .01), R, h, i, i == 1, 48, .004, .62)
    b.obj('kitchen_bags', [M.plain('kitchen_dae', (.20, .135, .070), .7, var=.3, spots=.4, sc=120., bump=.0018, dus=.3), M.plastic('kitchen_bluebg', (.07, .16, .30), .35)]); bk = M.plain('kitchen_cord', (.05, .042, .035), .6, dus=.4); b = B(204); b.tube([(-4.86, 2.31, 3.42), (-4.862, 2.31, 3.0), (-4.858, 2.312, 2.62)], .0032, 6, 0); b.cyl((-4.858, 2.312, 2.62), (-4.858, 2.312, 2.555), .017, .021, 16); b.lathe([(.012, .0), (.014, -.018), (.029, -.052), (.030, -.066), (.020, -.088), (.001, -.095)], (-4.858, 2.312, 2.556), 24, 1); b.obj('kitchen_bulb', [bk, M.plain('kitchen_bulbg', (.42, .37, .28), .12, coat=.5, spots=.5)])
def wiring():
    """뒤에 단 전기: 중방을 따라간 전선, 콘센트, 못에 걸친 행주"""
    iv = M.plain('kitchen_ivory', (.20, .172, .115), .55, spots=.5, sc=25., dus=.2); co = M.plain('kitchen_cord2', (.10, .088, .068), .65, spots=.5, dus=.2); b = B(210); x = X1 - .058; yy = np.linspace(.2, 2.98, 60); z = 1.350 + .006 * f2(yy, 0, 1.7, 3, 4) - .010 * np.abs(np.sin(yy * 3.1)); b.tube(np.stack([np.full_like(yy, x + .012), yy, z], 1), .0034, 6, 0); P = np.array([(x + .012, 1.40, 1.345), (x + .004, 1.395, 1.31), (x + .006, 1.40, 1.26), (x + .028, 1.40, 1.21)]); b.tube(P, .0034, 6, 0); b.obj('kitchen_wire2', [co]); b = B(211); b.box((X1 - .012, 1.40, 1.165), (.030, .078, .118), bev=.006); [b.cyl((X1 - .0285, 1.40, zz), (X1 - .0272, 1.40, zz), .0195, None, 28, mat=2) for zz in (1.191, 1.140)]; [ringp((X1 - .0275, 1.40, zz), .0203, .0014, b, 0, rot=C.rot(0, 90, 0)) for zz in (1.191, 1.140)]; [b.cyl((X1 - .0295, 1.40 + q, zz + e), (X1 - .0284, 1.40 + q, zz + e), .0034, None, 10, mat=1) for zz, e in ((1.191, .002), (1.140, -.001)) for q in (-.0095, .0095)]; b.obj('kitchen_socket', [iv, M.plain('kitchen_hole', (.006, .006, .006), .6), M.plain('kitchen_sockin', (.030, .025, .017), .6, spots=.4)])
    # 행주: 못에 한 귀퉁이가 걸려 늘어짐
    u, v = np.meshgrid(np.linspace(-1, 1, 70), np.linspace(0, 1, 80)); w = .020 + .105 * v ** .62 * (1 - .18 * v); fo = np.sin(u * 7.5 + 1.2 * f2(u, v, 1.5, 2, 5)) * (.014 * (1 - .35 * v)); X = X1 - .046 - .010 * np.sin(v * 3) + fo * .8; Y = 2.075 + u * w + .008 * np.sin(v * 5); Z = 1.262 - v * .285 - .055 * np.abs(u) ** 1.6 * v + .035 * u * v; b = B(212); b.grid(np.stack([X, Y, Z], 2), np.stack([u * .14, v * .3], 2), 0, rnd=.5); t = M.T('kitchen_haengju'); q = t.uv(); a, c_, _ = t.xyz(q); n, m = t.noise(q, 14., 6, .65), t.noise(q, 60., 4, .7); wv = t.math('SINE', a * 6283. / 1.8) * t.math('SINE', c_ * 6283. / 1.8); k = t.mix(n.step(.3, .7), (.33, .315, .27), (.15, .130, .095)); k = t.mix(t.math('SINE', c_ * 90.).step(.88, .94) * .6, k, (.14, .045, .040)); k = t.mix(m.step(.55, .72) * .4, k, (.075, .058, .042)); b1 = t.bump(wv * .5 + m * .4, .0007); sh = t.bsdf(color=k, rough=.95, nrm=b1, sheen=.2, spec=.15); b.obj('kitchen_haengju', [t.end(t.lucent(sh, k, .18, b1))], angle=80); b = B(213); b.cyl((X1 - .03, 2.075, 1.262), (X1 - .078, 2.077, 1.268), .0024, None, 7); b.obj('kitchen_nail2', [bpy.data.materials['kitchen_nail']])
BEAM = .0003
def beam():
    """문으로 든 해가 옅은 연기에 비친 빛줄기: 고른 발광 볼륨(잡티가 없고 싸다)"""
    s = np.array(SHADOW); k0, k1 = KDOOR[0] + .03, KDOOR[1] - .03; b = B(220); z0, z1 = .06, 1.93; L = 2.02; P = []
    for h in (0., L):
        for x, z in ((k0, z0 + 0.), (k1, z0 + 0.), (k1, z1), (k0, z1)): P.append((x + s[0] * h, .14 + s[1] * h, z - h))
    P = np.array(P); V = []      # 바닥과 서쪽 벽에서 자른다
    for i in range(4): a, c = P[i], P[i + 4]; t = np.linspace(0, 1, 60); Q = a + (c - a) * t[:, None]; ok = (Q[:, 2] > .012) & (Q[:, 0] > X0 + .02); j = np.argmin(ok) - 1 if not ok.all() else 59; V.append(Q[max(j, 1)])
    P[4:] = V; b.add(P, np.array([[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]), smooth=False); t = M.T('kitchen_bitjulgi'); e = t.n('ShaderNodeEmission', {0: (1., .87, .68), 1: BEAM}); t.g.links.new(e.s, t.out.inputs[1]); o = b.obj('kitchen_bitjulgi', [t.m]); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    q = e.s.node.inputs[1]      # 서서히 켜지고 서서히 사라진다(뚝 끊기면 뿌옇던 화면이 갑자기 또렷해진다)
    for f, v in ((1010, 0.), (1060, BEAM), (1190, BEAM), (1245, 0.)): q.default_value = v; q.keyframe_insert('default_value', frame=f)
    for f, h in ((1, True), (1010, False), (1246, True)): o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
def sparks():
    """이따금 튀는 불티"""
    r = np.random.default_rng(230); m = M.emit('kitchen_bulti', (1., .22, .020), .10)
    for i, f0 in enumerate((1236, 1251, 1254, 1290, 1312, 1316, 1319, 1347, 1368)):
        b = B(i); b.tube(np.array([(-.006, 0, 0), (0, 0, 0), (.005, 0, 0)]), [.0004, .0009, .0005], 6, 0); o = b.obj(f'kitchen_bulti{i}', [m]); p = np.array([-4.12 + r.normal() * .03, FY + r.normal() * .07, .13 + r.random() * .08]); v = np.array([-r.uniform(.5, 1.3), r.normal() * .45, r.uniform(.5, 1.3)]); n = int(r.integers(9, 17)); o.rotation_mode = 'QUATERNION'; o.visible_diffuse = o.visible_shadow = False
        for k in range(-1, n + 1): t = max(k, 0) / 30.; q = p + v * t + np.array([0, 0, -1.6]) * t * t + .012 * r.normal(size=3) * (k > 0); d = v + np.array([0, 0, -3.2]) * t; o.location = q; o.rotation_quaternion = C.Vector(d).to_track_quat('X', 'Z'); sc = 0. if k in (-1, n) else 1. - .5 * k / n; o.scale = (sc,) * 3; [o.keyframe_insert(a, frame=f0 + k) for a in ('location', 'rotation_quaternion', 'scale')]
        for fc in fcs(o):
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
def fcs(o):
    a = o.animation_data.action
    try: return list(a.fcurves)
    except AttributeError: return [f for l in a.layers for st in l.strips for cb in st.channelbags for f in cb.fcurves]
# 12-26 14:45: 처음 보는 눈 둘이 짚은 김·주걱·행주만 새 판(mod_kitchen_w)의 것으로 바꿨다. 부뚜막·불·벽은 고침 5 그대로
def topstuff():
    """부뚜막 위: 솥뚜껑에 얹은 행주, 솥 사이 바가지와 스테인리스 양푼, 수저, 아궁이 앞 옅은 연기"""
    # 행주: 솥뚜껑 겉을 그대로 타고 내려와 테두리에서 3~5cm 늘어진다. 뚜껑에서 뜨는 것은 접힌 주름 세 줄뿐
    x, y, r = SOT[1]; k = r / .275; n = 96; a, b_ = np.meshgrid(np.linspace(-.150, .150, n), np.linspace(-.118, .118, n)); Rm = .2678 * k; g = B(240); LQ = np.array([0., .05, .1, .15, .2, .247, .250, .256, .264, .267, .2678]); LZ = np.array([*(.0135 + .078 * (1 - (LQ[:6] / .250) ** 2)), .0120, .0085, .0055, .002, -.002]); an = math.radians(29); c, s = math.cos(an), math.sin(an)
    for lay, (ox, oy, up) in enumerate(((0., 0., .0052), (.009, -.006, .0040))):      # 두 겹으로 접은 것
        A = a * (1 + .020 * np.sin(b_ * 31 + 1 + lay)) + .0045 * f2(a, b_, 9., 2, 1 + lay); Bb = b_ * (1 + .022 * np.sin(a * 23 + 2 * lay)) + .0045 * f2(a, b_, 9., 2, 4 + lay); px = A * c - Bb * s - .108 + ox; py = A * s + Bb * c - .058 + oy; rr = np.hypot(px, py) + 1e-6; over = np.maximum(rr - Rm, 0); th = np.arctan2(py, px)
        fo = sum(h_ * np.exp(-((Bb - b0 - m_ * A - .014 * np.sin(A * 13 + b0 * 40)) / w_) ** 2) * sm(-A, e_, e_ + .10) for h_, b0, m_, w_, e_ in ((.0050, -.052, .34, .0120, -.06), (.0040, .034, -.30, .0100, .00)))      # 접힌 주름
        hang = 1 - np.exp(-over / .010); rad = np.minimum(rr, Rm) + hang * (.0026 + .0042 * np.clip(.35 + f2(th * 2.6, .5, 1., 2, 12), 0, 1)) + (fo * .6 + (0 if lay else .0016)) * hang; zz = np.interp(np.minimum(rr, Rm) / k, LQ, LZ) * k - over * (.93 + .10 * f2(th * 3.1, 2., 1., 2, 14)) + (up + fo * (1 - hang) + .0008 * f2(a, b_, 42., 2, 9)) * (1 - hang * .8)
        X_, Y_ = px / rr * rad, py / rr * rad; Zt = SZ - SINK2 + .1495 * k + zz + Y_ * math.tan(math.radians(.5)) - X_ * math.tan(math.radians(.6)); g.grid(np.stack([x + .003 + X_, y - .002 + Y_, Zt], 2), np.stack([a + .3 * lay, b_ + .1 * lay], 2), 0, rnd=.4)
    hm_ = bpy.data.materials['kitchen_haengju'].copy(); hm_.name = 'kitchen_haengju2'      # 볕을 바로 받아 하얗게 날던 것: 같은 천을 조금 누렇고 어둡게
    for nd in [q for q in hm_.node_tree.nodes if q.type in ('BSDF_PRINCIPLED', 'BSDF_TRANSLUCENT')]:
        s_ = nd.inputs['Base Color' if nd.type == 'BSDF_PRINCIPLED' else 'Color']; src = s_.links[0].from_socket; mx = hm_.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.; mx.inputs[7].default_value = (.60, .565, .49, 1.); hm_.node_tree.links.new(src, mx.inputs[6]); hm_.node_tree.links.new(mx.outputs[2], s_)
    g.obj('kitchen_haengju2', [hm_], angle=80)
    b = B(241); bowl(b, (-3.590, 2.170, SZ + .006), .135, .085, 0, True, 56, .0016, .55); b.obj('kitchen_yangpun', [M.metal('kitchen_sus2', (.42, .42, .41), .30, .0015, .75)]); b = B(242); bx, by, bz = -3.590, 2.170, SZ + .006; b.lathe([(.001, .0560), (.05, .0560), (.10, .0560), (.1215, .0566)], (bx, by, bz), 56, 1)      # 물
    az = math.radians(104); dv = np.array([math.cos(az), math.sin(az), 0.]); hd = np.array([bx, by, bz + .049]) + dv * .022
    with b.at(tuple(hd), ry=0, rx=-12): b.lathe([(.001, -.030), (.018, -.027), (.034, -.015), (.0430, .002), (.0440, .0035), (.0420, .0035), (.033, -.012), (.017, -.024), (.001, -.027)], (0, 0, 0), 48)
    q0 = hd + dv * .040; rimp = np.array([bx, by, bz + .0885]) + dv * .1375; sl = C.unit(rimp - q0); tp = rimp + sl * .165; P = np.array([hd + dv * .030 + [0, 0, -.014], q0 + [0, 0, .002], q0 + sl * .05 + [0, 0, .004], rimp, rimp * .5 + tp * .5 + [0, 0, .003], tp, tp + sl * .014 + [0, 0, -.006], tp + sl * .012 + [0, 0, -.020], tp + sl * .002 + [0, 0, -.022]]); w = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); tt = np.linspace(0, w[-1], 60); P = np.stack([np.interp(tt, w, P[:, i]) for i in range(3)], 1); [P.__setitem__(slice(1, -1), (P[:-2] + 2 * P[1:-1] + P[2:]) / 4) for _ in range(4)]; b.tube(P, np.interp(tt / w[-1], (0, .2, .55, 1), (.0050, .0042, .0062, .0066)), 12, 0, squash=.40)
    wt = M.T('kitchen_mul'); wp = wt.pos(); wt.done(color=(.020, .021, .019), rough=.05, bump=(wt.noise(wp, 22., 2, .5), .0016), spec=.55); b.obj('kitchen_mulgukja', [bpy.data.materials['kitchen_sts'], wt.m])
    # 아궁이에서 새는 연기: 김 그림을 어둡고 옅게
    D = O + 'steam/'; t = M.T('kitchen_smoke'); u = t.uv(); w = .42; qv = t.tex(D + 's_0001.png', t.map(u, (1. / w, 1. / .62, 1.)), True, ext='CLIP'); nd = qv.s.node; im = nd.image = bpy.data.images.load(D + 's_0001.png', check_existing=False); im.colorspace_settings.name = 'Non-Color'; im.source = 'SEQUENCE'; iu = nd.image_user; iu.frame_duration = 340; iu.frame_start = 1050; iu.frame_offset = 100; iu.use_auto_refresh = True; vv = t.xyz(u)[1]; al = t.xyz(qv)[0] * SMK * t.rng(vv, .02, .16) * t.rng(vv, .60, .25); sh = t.n('ShaderNodeMixShader', {0: al.clamp(), 1: t.n('ShaderNodeBsdfTransparent', {0: (1, 1, 1)}), 2: t.n('ShaderNodeBsdfDiffuse', {0: (.50, .44, .37)})}); m = t.end(sh); cam = np.array([-5.14, 1.08, 1.06]); c0 = np.array([-4.265, FY + .02, .16]); f = cam - c0; f[2] = 0; f = C.unit(f); sd = np.array([-f[1], f[0], 0.]); g = B(244); g.add(np.array([c0 + sd * (i - .5) * w + np.array([0, 0, j * .62]) for j in (0, 1) for i in (0, 1)]), np.array([[0, 1, 3, 2]]), [(0, 0), (w, 0), (0, .62), (w, .62)]); o = g.obj('kitchen_smoke', [m]); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
SMK = float(os.environ.get('SMK', '.02'))      # 아궁이 앞 연기 짙기
SEAT = (-4.50, 2.42)      # 1344장부터 화면 밖
PARTS = ['shell', 'window', 'floor', 'stove', 'sots', 'firewood', 'ashes', 'twigs', 'fire', 'steam', 'daylight', 'beamwall', 'tools', 'kettle', 'seat', 'kindling', 'lighter', 'woodpile', 'cupboard', 'sink', 'glovehang', 'shelfstuff', 'wiring', 'beam', 'sparks', 'topstuff']
def build():
    only = [q for q in os.environ.get('KIT', '').split(',') if q]
    for n in PARTS:
        if (only and n not in only) or n in os.environ.get('KITSKIP', '').split(','): continue
        t = time.time()
        try: globals()[n]()
        except Exception: print(f'BUILD kitchen.{n} 실패\n' + ''.join(traceback.format_exc().splitlines(True)[-5:]), flush=True); continue
        if time.time() - t > 2: print(f'BUILD kitchen.{n} {time.time() - t:.1f}s', flush=True)
