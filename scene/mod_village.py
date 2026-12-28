"""mod_village.py — 담 밖: 골목과 이웃집, 전봇대와 전선, 논, 산, 집 뒤 대숲과 솔. 나무 원형은 tex/village/make_plants.py와 make_plants2.py가 만든 plants.npz, plants2.npz를 읽는다.
담 너머는 눈높이에서 위로 2~15도만 보인다. 해를 마주 보는 쪽이라 산과 벽은 그늘이고, 공기빛(air)이 해 쪽으로 갈수록 밝다."""
import bpy, math, os
import numpy as np
from lib import core as C, mats as M, light
import plan as P
from plan import *
O = np.array([-1., -5.])          # 산을 둘러 세운 가운데(마당)
PL = {}
# ================================================================ 땅과 산
AZ = np.array([0, 30, 60, 80, 105, 125, 139, 155, 172, 190, 205, 222, 240, 262, 285, 310, 335, 360.])
FOOT = np.array([34, 36, 60, 120, 170, 230, 260, 235, 185, 150, 145, 165, 150, 110, 62, 42, 34, 34.])
DIST = np.array([170, 180, 230, 320, 410, 520, 560, 510, 420, 350, 330, 370, 350, 290, 215, 170, 165, 170.])
ELEV = np.array([13, 13, 11, 8.6, 6.4, 5.0, 4.4, 5.0, 8.4, 13.0, 14.0, 9.4, 6.8, 8.4, 11, 13.5, 14, 13.])
def n1(a, f, s, o=4): a = np.radians(np.asarray(a, float)); return C.fbm(np.stack([np.cos(a) * f + 40, np.sin(a) * f + 40, a * 0 + s], -1), o, int(s)) * 1.6
def near_par(az): return np.interp(az, AZ, FOOT) * (1 + .22 * n1(az, 6, 3)), np.interp(az, AZ, DIST) * (1 + .10 * n1(az, 5, 5)), np.interp(az, AZ, ELEV) * (1 + .30 * n1(az, 7, 7) + .12 * n1(az, 22, 9))
def polar(x, y): dx, dy = np.asarray(x, float) - O[0], np.asarray(y, float) - O[1]; return np.degrees(np.arctan2(dx, dy)) % 360, np.hypot(dx, dy)
def land(x, y):
    """담 밖 땅 높이"""
    x, y = np.asarray(x, float), np.asarray(y, float); az, r = polar(x, y); F, D, E = near_par(az); zr = D * np.tan(np.radians(E)); u = (r - F) / (D - F); up = C.smooth(u * .92 + .04, 0, 1); up = np.where(u < 1, up, 1 - .55 * C.smooth(u, 1, 2.2))
    q = np.stack([np.cos(np.radians(az)) * 16, np.sin(np.radians(az)) * 16, r / 260.], -1); rav = np.abs(C.fbm(q, 3, 21)) * 3.2; body = np.clip(u * 4, 0, 1) * np.clip((1.05 - u) * 2.2, 0, 1); hz = zr * up * (1 - .42 * np.clip(1 - rav, 0, 1) * body) + np.clip(u, 0, 1) * 3. * C.fbm(np.stack([x / 26, y / 26, x * 0], -1), 3, 33)
    back = 7. * C.smooth(y, 6.2, 36.) * C.smooth(x, -75, -16) * C.smooth(-x, -75, -20) + .5 * C.smooth(y, 6.5, 8.) ; low = -.55 * C.smooth(-y, 25., 31.) * C.smooth(r, 24, 34)
    flat = .05 * C.fbm(np.stack([x / 3.1, y / 3.1, x * 0], -1), 3, 5) * C.smooth(r, 12, 20); return np.where(u > 0, hz, 0) + back + low + flat
def sun_dir(t): return t.n('ShaderNodeVectorMath', {0: t.n('ShaderNodeNewGeometry', out='Incoming'), 1: (-1., -1., -1.)}, operation='MULTIPLY')
MIST = .03        # 고침 2: 땅에 깔리는 안개. .34이던 때 논과 산 밑동이 하늘색으로 떠 바다로 읽혔다
def air(t, sh, L=5600., mist=MIST, zh=11., k=1.):
    """공기빛: 멀수록 그 방향 지평선 하늘빛이 섞인다. 낮은 곳은 아침 안개가 더 낀다(볼륨 대신)"""
    d = t.n('ShaderNodeCameraData', out='View Distance'); x, y, z = t.xyz(sun_dir(t)); v = t.map(t.vec(x, y, .115), 1., math.degrees(math.radians(light.ROT))); e = t.g.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(C.PH + '/hdri/syferfontein_18d_clear_puresky_4k.exr', check_existing=True); t.put(e.inputs[0], v); col = t.mul(M.K(t, e.outputs[0]), (.76, .88, 1.08)); col = t.mul(col, t.gray(t.rng(x * -math.sin(math.radians(SUN_AZ)) + y * -math.cos(math.radians(SUN_AZ)), -.95, -.55, .50, 1.)))        # 해 쪽 산은 공기빛을 반으로(솔숲과 갈잎 색이 남게)
    ex = lambda q: t.math('EXPONENT', q * -1.); pz = t.xyz(t.pos())[2]; f = 1. - ex(d * (k / L)); n = t.noise(t.map(t.pos(), (.011, .011, .05)), 1., 3, .55).step(.25, .75); m = ex(pz.max(0.) / zh) * (1. - ex((d - 120.).max(0.) / 260.)) * n * mist; f = (f + m * (1. - f)).clamp(); em = t.n('ShaderNodeEmission', {0: col, 1: 1.}); t.m.cycles.emission_sampling = 'NONE'; return t.n('ShaderNodeMixShader', {0: f, 1: sh, 2: em})
def m_far(name, c1, c2, trans=.25, L=5600., mist=MIST, rough=.8, tint=None, dim=None):
    """먼 나무: 나무마다 색이 다르고(c1~c2), 큰 얼룩으로 다시 흔들린다"""
    t = M.T(name); r = t.orand(); p = t.pos(); q = t.attr('rnd'); c = t.mix(r, c1, c2); c = t.mul(c, t.gray(t.rng(q, 0., 1., .72, 1.28, False))); c = t.mul(c, t.gray(t.rng(t.math('FRACT', r * 7.31), 0., 1., dim[0], dim[1], False))) if dim else c; c = t.mul(c, t.gray(t.rng(t.noise(p, .021, 3), .3, .7, .78, 1.25))); s = t.bsdf(color=c, rough=rough, spec=.04); s = t.lucent(s, c, trans) if trans else s; return t.end(air(t, s, L, mist))
PB, PA = 23., 41.        # 논 한 배미의 크기(b쪽, a쪽). 좌표는 p를 14도 돌린 것
def paddy(x, y): c, q = math.cos(math.radians(14)), math.sin(math.radians(14)); return x * c - y * q, x * q + y * c
def unpaddy(a, b): c, q = math.cos(math.radians(14)), math.sin(math.radians(14)); return a * c + b * q, -a * q + b * c
def m_ground(name, far=False):
    """산바닥(가랑잎)·논(벼 그루터기 줄)·논두렁(마른 풀)·마을 흙을 자리로 나눠 칠한다"""
    t = M.T(name); p = t.pos(); x, y, z = t.xyz(p); n = t.noise(p, .13, 6, .62); f = t.noise(p, 1.9, 6, .7); w = t.map(p, 1., 14.); a, b, _ = t.xyz(w)
    lit = t.mix(f.step(.3, .7), (.085, .055, .032), (.19, .130, .075)); lit = t.mix(n.step(.45, .6) * .6, lit, (.16, .135, .070))
    # 논: 벼 줄은 a쪽(방위 104도)으로 뻗어 마루에서 보면 멀리 모인다. 셋에 하나는 가을갈이한 짙은 흙. 콤바인이 지나며 흘린 짚이 2.4m마다 띠로 깔린다
    i_, j_ = t.math('FLOOR', b / PB), t.math('FLOOR', a / PA); cr = t.n('ShaderNodeTexWhiteNoise', {'W': i_ * 1.7 + j_ * 3.1}, noise_dimensions='1D'); plow = t.math('FLOORED_MODULO', i_ + j_ * 2. + 1., 3.).step(.5, .4); wob = (t.noise(p, .35, 3) - .5) * .25; row = t.math('SINE', (b + wob) * 20.944) * .5 + .5; sw = t.math('SINE', (b + wob * 2.) * 2.618) * .5 + .5
    pad = t.mix(row.step(.3, .85) * f.step(.2, .6), (.062, .040, .020), (.195, .132, .056)); pad = t.mix(sw.step(.62, .95) * f.step(.3, .55) * .75, pad, (.260, .182, .080)); pad = t.mix(t.noise(p, .3, 4).step(.52, .7) * .55, pad, (.084, .060, .032)); fur = t.math('SINE', (b + wob) * 9.) * .5 + .5; pl = t.mix(fur.step(.2, .8) * f.step(.2, .7), (.042, .028, .017), (.104, .070, .041)); pad = t.mix(plow, pad, pl); pad = t.mul(pad, t.gray(t.rng(cr, 0., 1., .78, 1.18, False)))
    e1 = t.math('ABSOLUTE', t.math('FRACT', b / PB) - .5) * PB; e2 = t.math('ABSOLUTE', t.math('FRACT', a / PA) - .5) * PA; ed = ((f - .5) * .8 + e1).step(PB / 2 - .75, PB / 2 - .5).max(((f - .5) * .8 + e2).step(PA / 2 - .75, PA / 2 - .5)); dike = t.mix(f.step(.35, .65), (.155, .107, .046), (.082, .072, .030)); pad = t.mix(ed, pad, dike)
    az = 0.; col = t.mix(t.attr('edge'), pad, lit); soil = t.mix(f.step(.3, .7), (.13, .098, .068), (.25, .20, .145)); soil = t.mix(n.step(.42, .62) * .8, soil, t.mix(f.step(.4, .6), (.24, .185, .10), (.115, .125, .045))); d = t.n('ShaderNodeVectorMath', {0: p, 1: (-1., -5., 0.)}, operation='SUBTRACT'); col = t.mix(t.n('ShaderNodeVectorMath', {0: d}, out='Value', operation='LENGTH').step(27., 23.), col, soil); return t.end(air(t, t.bsdf(color=col, rough=1., spec=0., bump=[(f, .05), (row, .02)])))
def mesh_land():
    m = m_ground('village_ground'); b = C.B(1); g = np.linspace(-62, 62, 156); X, Y = np.meshgrid(g + O[0], g + O[1]); Z = land(X, Y) - .06; f = C._grid_idx(156, 156); c = np.stack([X, Y, Z], 2).reshape(-1, 3); m0 = c[f].mean(1); k = np.hypot(m0[:, 0] - O[0], m0[:, 1] - O[1]) < 60; k &= ~((m0[:, 0] > -7.8) & (m0[:, 0] < 7.6) & (m0[:, 1] > -10.4) & (m0[:, 1] < .2)); u = lambda c: C.smooth((polar(c[:, 0], c[:, 1])[1] - near_par(polar(c[:, 0], c[:, 1])[0])[0]) / 14., -.3, .7); b.add(c, f[k], c[:, :2], np.maximum(u(c), C.smooth(c[:, 1], 7, 10)), .5)
    az = np.radians(np.arange(0, 360.01, .75)); s = np.linspace(0, 1, 80) ** 1.7; R = 58 + s * 900; A, R = np.meshgrid(az, R); X, Y = O[0] + np.sin(A) * R, O[1] + np.cos(A) * R; Z = land(X, Y); c = np.stack([X, Y, Z], 2).reshape(-1, 3); b.grid(np.stack([X, Y, Z], 2), np.stack([X, Y], 2), edge=u(c), rnd=.5, flip=True); b.obj('village_land', [m])
def rmf(x, y, L, seed, o=6):
    """산줄기 무늬: 등성이는 날카롭고 골은 깊다(0~1)"""
    w = np.stack([C.fbm(np.stack([x / L * .7, y / L * .7, x * 0 + 3.3 * k], -1), 2, seed + 40 + k) for k in range(2)], -1) * .9; h, a, g, tot = 0., 1., 1., 0.
    for k in range(o): f = 2.03 ** k / L; c, s_ = math.cos(k * .9), math.sin(k * .9); q = 1.06 - np.sqrt(.012 + np.square(2 * C.noise3(np.stack([(x * c - y * s_) * f + w[..., 0], (x * s_ + y * c) * f + w[..., 1], x * 0 + k * 7.7], -1), seed + k) - 1)); q = np.clip(q, 0, 1) ** 1.25 * g; h = h + q * a; tot += a; g = np.clip(q * 1.5, .15, 1); a *= .44
    return h / tot
def ridge(name, r0, r1, L, el, seed, mat, az=(62, 342), step=.36, rows=56):
    """먼 산 한 겹: 진짜 높낮이 땅이라 산줄기가 앞뒤로 겹쳐 보인다. el(방위) 능선 높이(도)"""
    az = np.arange(az[0], az[1] + .01, step); a = np.radians(az); u = np.linspace(0, 1, rows)[:, None]; R = r0 * (r1 / r0) ** u; X, Y = O[0] + np.sin(a) * R, O[1] + np.cos(a) * R; env = C.smooth(u, 0, .72) * (1 - .35 * C.smooth(u, .85, 1.)); Q = rmf(X, Y, L, seed); H = env * (.50 + .80 * Q) * (1 + .5 * C.fbm(np.stack([X / L * .45, Y / L * .45, X * 0 + 5], -1), 2, seed + 9)); E = H / R; top = E.max(0); k = np.exp(-np.linspace(-2, 2, 41) ** 2); k /= k.sum(); top = np.convolve(np.pad(top, 20, mode='edge'), k, 'valid'); Z = H * np.tan(np.radians(el(az))) / top; Z[0] = -10
    G = np.stack([X, Y, Z], 2); b = C.B(seed); b.grid(G, G[..., :2], rnd=.5, edge=np.clip((Q - np.percentile(Q, 8)) / (np.percentile(Q, 92) - np.percentile(Q, 8)), 0, 1), flip=True); b.obj(name, [mat]); return G
_g = near_par(np.array([203.]))
GRAVE = [float(O[i] + (np.sin, np.cos)[i](math.radians(203.)) * (_g[0][0] * .42 + _g[1][0] * .58)) for i in (0, 1)]
def grave():
    """앞산 볕 드는 자리의 묘 두 기(나무를 걷어 낸 풀밭)"""
    t = M.T('village_grave'); p = t.pos(); n = t.noise(p, .9, 5, .65); t = t.end(air(t, t.bsdf(color=t.mix(n.step(.3, .7), (.135, .105, .052), (.235, .185, .100)), rough=1., spec=0.))); x, y = GRAVE; b = C.B(77); q = np.linspace(0, 1, 26)[:, None]; a = np.linspace(0, 2 * np.pi, 49)[None]; X, Y = x + np.cos(a) * q * 9 * (1 + .12 * np.sin(a * 3 + 1)), y + np.sin(a) * q * 8; Z = land(X, Y) + .35 - q * .6
    for dx, dy, R_, h in ((-3.4, .8, 2.6, 1.7), (3.2, -.4, 2.3, 1.5)): d = np.hypot(X - x - dx, Y - y - dy) / R_; Z = Z + h * np.sqrt(np.clip(1 - d * d, 0, 1))
    b.grid(np.stack([X, Y, Z], 2), np.stack([X, Y], 2)); b.obj('village_grave', [t])
def m_ridge(name, L, mist, sc, val=1., con=1.):
    """먼 산: 솔숲과 활엽수가 얼룩지고 나무 결이 도드라진다"""
    t = M.T(name); p = t.pos(); n = t.noise(p, sc * .06, 6, .62); f = t.voro(p, sc); g = t.noise(p, sc * 1.6, 3, .7); c = t.mix(n.step(.50, .60), (.026, .035, .018), t.mix(g.step(.35, .65), (.040, .031, .021), (.055, .045, .032))); c = t.mul(c, t.gray(t.rng(t.attr('edge'), .15, .75, .55, 1.25))); c = t.mul(c, t.gray(t.rng(f, .1, .8, (1. + .22 * con) * val, (1. - .32 * con) * val))); return t.end(air(t, t.bsdf(color=c, rough=1., spec=0., bump=[(1. - f, .06 / sc)]), L, mist))
# ================================================================ 나무 원형과 흩뿌리기
def proto(name, mats, up=None):
    b = C.B(0); g = lambda k: PL[f'{name}_{k}']; b.add(g('V'), g('F'), g('U'), 0., g('R'), g('K')); return b.obj('village_p_' + name, mats, angle=80)
def strew(name, protos, P_, rot=None, sc=1., pick=None, seed=0, base=None):
    """C.scatter에 무더기 밑동 자리를 주어(흔들 때 그 자리를 축으로 돈다)"""
    P_ = np.asarray(P_, float); base = P_.mean(0) * np.array([1, 1, 0]) if base is None else np.asarray(base, float); o = C.scatter(name, protos, P_ - base, rot, sc, pick, seed); o.location = base; return o
def woods():
    r = np.random.default_rng(11); tw, pn, dl = m_far('village_ftwig', (.072, .058, .047), (.118, .094, .075), .12, dim=(.65, 1.2)), m_far('village_fpine', (.026, .040, .014), (.052, .066, .022), .30), m_far('village_fdry', (.085, .050, .028), (.150, .094, .052), .26, dim=(.7, 1.15)); bk = m_far('village_fbark', (.036, .029, .023), (.070, .057, .046), 0., dim=(.7, 1.2))
    dec = [proto(f'fdec{i}', [bk, tw, dl]) for i in range(7)]; pin = [proto(f'fpin{i}', [bk, pn, dl]) for i in range(5)]; pr = dec + pin; near = [proto(f'ndec{i}', [bk, tw, dl]) for i in range(7)]
    n = 60000; az = r.uniform(62, 352, n); F, D, E = near_par(az); u = r.random(n) * 1.16 - .02; R = F + (D - F) * u; keep = r.random(n) < R / 520. * 1.5; keep &= r.random(n) < np.interp(az, (62, 85, 240, 300, 352), (.5, 1, 1, .85, .6)); x, y = O[0] + np.sin(np.radians(az)) * R, O[1] + np.cos(np.radians(az)) * R; d = C.fbm(np.stack([x / 55, y / 55, x * 0], -1), 3, 51); clear = C.fbm(np.stack([x / 70, y / 70, x * 0 + 9], -1), 2, 61); keep &= ~((clear > .20) & (u < .55)); keep &= u > .02 + .05 * r.random(n); keep &= np.hypot(x - GRAVE[0], y - GRAVE[1]) > 8.5 + 3 * r.random(n)
    x, y, d, u, az, R = [q[keep] for q in (x, y, d, u, az, R)]; m = len(x); mix = d * 2.4 + (u - .5) * .35 + r.normal(size=m) * .22; ip = np.where(mix > .06, 7 + r.choice(5, m, p=(.30, .28, .26, .08, .08)), np.where(r.random(m) < .42, 4 + r.integers(0, 3, m), r.integers(0, 4, m))); sc = r.uniform(.55, 1.15, m) * np.interp(u, (0, .1, 1), (.7, 1, .92)); z = land(x, y) - .3; ip = np.where((R < 150) & (ip < 7), ip + 12, ip)        # 150m 안은 잔가지가 가는 원형
    # 해 쪽은 우듬지까지 13도 아래
    top = np.degrees(np.arctan2(z + 11 * sc - 1.4, R)); ok = (np.abs(az - SUN_AZ) > 20) | (top < 11.5); C.scatter('village_woods', pr + near, np.stack([x, y, z], 1)[ok], np.stack([r.normal(size=m) * 3, r.normal(size=m) * 3, r.random(m) * 360], 1)[ok], sc[ok], ip[ok]); print('산 나무', ok.sum(), flush=True); return pr
def mountains(pr):
    el2 = lambda a: np.interp(a, (0, 60, 100, 139, 165, 200, 235, 260, 300, 360), (9, 8, 8.6, 7.2, 9.6, 8.6, 9.8, 9.5, 9, 9)); el3 = lambda a: np.interp(a, (0, 60, 100, 125, 139, 160, 180, 200, 230, 260, 300, 360), (9, 9, 10.2, 9.6, 8.6, 9.6, 12., 12.6, 11.2, 11.4, 10, 9))
    G2 = ridge('village_ridge2', 640., 1900., 620., el2, 71, m_ridge('village_mr2', 5200., MIST, .15, .8)); G3 = ridge('village_ridge3', 1900., 3750., 1250., el3, 83, m_ridge('village_mr3', 4600., MIST, .09, .85, .9))
    grave(); r = np.random.default_rng(12); A = G2[:-1, :-1]; el_ = np.arctan2(G2[..., 2] + 5, np.hypot(G2[..., 0] - O[0], G2[..., 1] - O[1])); up = np.maximum.accumulate(el_, 0); vis = (el_[1:, 1:] >= up[1:, 1:] - .0015) & (G2[1:, 1:, 2] > 25); I, J = np.nonzero(vis); n = 64000; k = r.integers(0, len(I), n); f, g = r.random((n, 1)), r.random((n, 1)); i, j = I[k], J[k]; q = (G2[i, j] * (1 - g) + G2[i, j + 1] * g) * (1 - f) + (G2[i + 1, j] * (1 - g) + G2[i + 1, j + 1] * g) * f; C.scatter('village_woods2', pr, q - np.array([0, 0, 1.5]), None, r.uniform(.70, 1.30, n), np.where(C.fbm(q / 260., 3, 91) + r.normal(size=n) * .06 > -.06, r.integers(7, 12, n), np.where(r.random(n) < .7, r.integers(4, 7, n), r.integers(0, 4, n))))
    # 맨 뒤 산: 등성이마다 나무 윤곽을 세운다(민둥 모래언덕으로 보이던 것)
    el_ = np.arctan2(G3[..., 2] + 5, np.hypot(G3[..., 0] - O[0], G3[..., 1] - O[1])); up = np.maximum.accumulate(el_, 0); vis = (el_ >= up - 1e-5) & (G3[..., 2] > 40); nx = np.zeros_like(vis); nx[:-1] = vis[1:]; crest = vis & ~nx; crest[-1] = False; I, J = np.nonzero(crest[:-1, :-1]); I2, J2 = np.nonzero(vis[:-1, :-1]); n = 46000; k, k2 = r.integers(0, len(I), n), r.integers(0, len(I2), n); w = r.random(n) < .70; i, j = np.where(w, I[k], I2[k2]), np.where(w, J[k], J2[k2]); f, g = r.random((n, 1)) * np.where(w, .5, 1.)[:, None], r.random((n, 1)); q = (G3[i, j] * (1 - g) + G3[i, j + 1] * g) * (1 - f) + (G3[i + 1, j] * (1 - g) + G3[i + 1, j + 1] * g) * f; C.scatter('village_woods3', pr, q - np.array([0, 0, 2.]), None, r.uniform(.75, 1.45, n), np.where(C.fbm(q / 420., 3, 93) + r.normal(size=n) * .06 > -.10, r.integers(7, 12, n), r.integers(0, 7, n)))
# ================================================================ 집 뒤 대숲과 솔
def m_bam():
    t = M.T('village_culm'); p = t.pos(); r = t.orand(); q = t.attr('rnd'); u = t.xyz(t.uv())[0]; c = t.mix(r, (.095, .108, .040), (.200, .180, .078)); c = t.mix((q - .7) * 3.3, c, (.20, .19, .085)); c = t.mix(t.noise(p, 1.7, 5, .6).step(.5, .75) * .5, c, (.10, .11, .07)); cu = t.done(color=c, rough=.6, spec=.2, bump=(t.noise(p, 30., 3), .001))
    t = M.T('village_bamleaf'); r, q = t.orand(), t.attr('rnd'); p = t.pos(); c = t.mix(q, (.026, .040, .014), (.078, .094, .031)); c = t.mix(r.step(.5, 1.) * .38, c, (.165, .150, .062)); c = t.mix(q.step(.93, .97), c, (.34, .27, .14)); c = t.mul(c, t.gray(t.rng(t.noise(p, .55, 3), .3, .7, .75, 1.2))); s = t.lucent(t.bsdf(color=c, rough=.60, spec=.16), t.mul(c, (1.15, 1.1, .75)), .24); return cu, t.end(s)
def field():
    """담 너머 벼 벤 논: 논두렁과 마른 풀, 그루터기 줄, 볏짚 뭉치, 짚가리와 볏단. 11~13초에 방위 85~92도와 113~131도로 보인다"""
    r = np.random.default_rng(91); st = m_dryleaf('village_stubble', (.130, .088, .038), (.285, .205, .092), .28); dg = m_dryleaf('village_dikegrass', (.118, .082, .034), (.270, .195, .086), .30); sw = m_dryleaf('village_ricestraw', (.175, .121, .052), (.375, .275, .130), .22); co = m_dryleaf('village_strawcore', (.060, .044, .024), (.105, .080, .045), 0.)
    t = M.T('village_dike'); p = t.pos(); f = t.noise(p, 2.3, 6, .7); t = t.end(air(t, t.bsdf(color=t.mix(f.step(.3, .7), (.066, .047, .023), (.170, .118, .052)), rough=1., spec=0., bump=(f, .06)))); lo, hi = 76., 140.
    ok = lambda x, y, r0=27., r1=1.: (lambda az, R: (az > lo) & (az < hi) & (R > r0) & (R < near_par(az)[0] * r1) & ~((x > 13) & (x < 27) & (y > -12) & (y < 5)) & ~((y > -18) & (x < 48) & (y < -11)))(*polar(x, y))
    b = C.B(92); H_ = np.array([(-.95, -.10), (-.55, .13), (-.28, .27), (0, .30), (.28, .26), (.55, .12), (.95, -.10)]); T = []
    for ax, step in ((0, PB), (1, PA)):
        for k in range(-12, 13):
            u = np.arange(-230, 231, 2.0); v = k * step + .16 * np.sin(u * .21 + k) + .10 * np.sin(u * .53 + 2 * k); x, y = unpaddy(u, v) if ax == 0 else unpaddy(v, u); g = ok(x, y); e = np.flatnonzero(np.diff(np.r_[0, g.astype(int), 0]))
            for i0, i1 in zip(e[::2], e[1::2]):
                if i1 - i0 < 4: continue
                U, V_ = u[i0:i1], v[i0:i1]; S_ = V_[:, None] + H_[None, :, 0]; X, Y = unpaddy(U[:, None] + 0 * S_, S_) if ax == 0 else unpaddy(S_, U[:, None] + 0 * S_); Z = land(X, Y) + H_[None, :, 1] * (1 + .35 * C.fbm(np.stack([X * .6, Y * .6, X * 0], -1), 2, 94)); b.grid(np.stack([X, Y, Z], 2), np.stack([X, Y], 2), rnd=.5, flip=ax == 1); m = len(U) * 7; a_ = r.uniform(U[0], U[-1], m); c_ = np.interp(a_, U, V_) + r.normal(size=m) * .30; T.append(np.stack(unpaddy(a_, c_) if ax == 0 else unpaddy(c_, a_), 1))
    b.obj('village_dikes', [t]); q = np.concatenate(T); d = np.hypot(q[:, 0] - O[0], q[:, 1] - O[1]); q = q[r.random(len(q)) < np.interp(d, (40, 110, 200), (1., .8, .5))]; n = len(q); w = [proto(k, [dg, dg]) for k in ('weed1', 'weed2', 'weed3')]; C.scatter('village_dikeweed', w, np.stack([q[:, 0], q[:, 1], land(q[:, 0], q[:, 1]) + .20], 1), None, r.uniform(.45, 1.15, n), r.choice(3, n, p=(.45, .25, .30)))
    # 그루터기: 갈아 놓은 배미는 비운다
    sb = [proto(f'stub{i}', [st]) for i in range(3)]; A, B_ = np.meshgrid(np.arange(-20, 130, 1.46), np.arange(-120, 60, .30)); A = A + r.uniform(-.2, .2, A.shape); A, B_ = A.ravel(), B_.ravel(); x, y = unpaddy(A, B_); i_, j_ = np.floor(B_ / PB), np.floor(A / PA); e = np.minimum(PB / 2 - np.abs(B_ / PB - i_ - .5) * PB, PA / 2 - np.abs(A / PA - j_ - .5) * PA); az, R = polar(x, y); g = ok(x, y) & (R < 112) & (e > 1.1) & ((i_ + 2 * j_ + 1) % 3 != 0) & (r.random(len(x)) < .94); x, y = x[g], y[g]; n = len(x); C.scatter('village_stubs', sb, np.stack([x, y, land(x, y) - .005], 1), np.stack([r.normal(size=n) * 2, r.normal(size=n) * 2, -14 + r.normal(size=n) * 1.2 + 180 * r.integers(0, 2, n)], 1), r.uniform(.85, 1.2, n)); print('논 그루터기', n, '두렁 풀', len(q), flush=True)
    at = lambda az, R: (-1.2 + R * math.sin(math.radians(az)), .5 + R * math.cos(math.radians(az)))        # 마루에 선 카메라에서 본 방위와 거리
    ba = [proto(f'sbale{i}', [sw, m_bale()]) for i in range(2)]; Q = np.array([at(*q) for q in ((118.6, 66), (120.9, 84), (124.3, 73), (126.4, 47), (128.2, 61), (125.4, 104), (87.2, 47), (89.6, 60))]); z = land(Q[:, 0], Q[:, 1]) + .58; k = len(Q); C.scatter('village_strawbales', ba, np.stack([Q[:, 0], Q[:, 1], z], 1), np.stack([np.zeros(k), np.zeros(k), np.array([-14, 40, 60, 38, -24, 75, 10, -60.])], 1), r.uniform(.95, 1.08, k))
    sk = [proto(f'stack{i}', [sw, co]) for i in range(2)]; Q = np.array([at(*q) for q in ((122.5, 64), (116.9, 52))]); C.scatter('village_strawstack', sk, np.stack([Q[:, 0], Q[:, 1], land(Q[:, 0], Q[:, 1]) - .03], 1), np.array([[1.5, -2, 30], [-2, 1.5, 200.]]), 1., np.array([0, 1])); sh = [proto(f'sheaf{i}', [sw]) for i in range(3)]; P_, W_ = [], []
    for c in Q:
        for i in range(9): a = r.uniform(0, 6.28); d_ = r.uniform(1.25, 1.5) if i < 6 else r.uniform(1.8, 3.2); P_.append((c[0] + d_ * math.cos(a), c[1] + d_ * math.sin(a))); W_.append((0, -r.uniform(8, 20), math.degrees(a)) if i < 6 else (r.normal() * 5, 82, r.random() * 360))
    P_ = np.array(P_); C.scatter('village_sheaves', sh, np.stack([P_[:, 0], P_[:, 1], land(P_[:, 0], P_[:, 1]) + np.array([0. if w_[1] < 0 else .14 for w_ in W_])], 1), np.array(W_), r.uniform(.85, 1.1, len(P_)))
def m_bale():
    """비닐 없이 만 볏짚 뭉치: 말린 결이 둘레로 돈다"""
    t = M.T('village_strawbale'); u, v, _ = t.xyz(t.uv()); g = t.noise(t.vec(u * 1.5, v * 34., 1.), 1., 4, .7); n = t.noise(t.pos(), 1.6, 4); c = t.mix(g.step(.3, .7), (.085, .062, .033), (.285, .220, .125)); c = t.mul(c, t.gray(t.rng(n, .3, .7, .72, 1.15))); return t.end(air(t, t.bsdf(color=c, rough=1., spec=0., bump=(g, .012))))
SWAY = []
def bamboo():
    cu, lf = m_bam(); pr = [proto(f'bam{i}', [cu, lf]) for i in range(8)]; r = np.random.default_rng(21); n = 1700; x, y = r.uniform(-19, 16, n), 7.2 + 12.5 * r.random(n) ** 1.15; e = C.fbm(np.stack([x / 5.5, y / 5.5, x * 0], -1), 3, 7); keep = e > np.interp(x, (-19, -13, -8, 4, 10, 16), (.12, -.10, -.22, -.22, -.12, .06)); x, y = x[keep][:700], y[keep][:700]; n = len(x); z = land(x, y) - .1; sc = r.uniform(.70, 1.12, n) * (1.02 + .62 * C.fbm(np.stack([x / 3.2, y / 7, x * 0], -1), 2, 17)).clip(.74, 1.22); av = lambda u, v: np.degrees(np.arctan2(u + 2.65, v + 5.95)); sc = sc * np.min([1 - .34 * np.exp(-((av(x, y) - av(q[0], q[1])) / 3.2) ** 2) * (y < q[1] + 1) for q in (PINES[2], PINES[3])], 0); rt = np.stack([r.normal(size=n) * 3.5, r.normal(size=n) * 3.5, r.random(n) * 360], 1); g = np.clip(((x + 19) / 35 * 7).astype(int), 0, 6); pk = r.integers(0, 8, n)
    for k in range(7):
        I = g == k
        if I.any(): o = strew(f'village_bam_{k}', pr, np.stack([x, y, z], 1)[I], rt[I], sc[I], pk[I]); SWAY.append((o, k))
    print('대', n, flush=True)
def m_pinebark():
    t = M.T('village_pinebark'); p = t.pos(); u = t.uv(); z = t.xyz(p)[2]; h = t.tex(M.ph('bark_brown_02', 'disp'), t.map(u, 1. / .9, 0.), True); d = t.tex(M.ph('bark_brown_02', 'diff'), t.map(u, 1. / .9, 0.)); red = t.mix(t.noise(p, 3., 5).step(.3, .7), (.21, .088, .045), (.33, .165, .085)); f = (z + (t.noise(p, 1.3, 3) - .5) * 3.).step(5.0, 8.6); c = t.mix(f, t.mul(d, (.85, .74, .66)), red); c = t.mul(c, t.gray(t.rng(h, .1, .8, .6, 1.2))); return t.done(color=c, rough=.85, spec=.2, bump=(h, .012))
def m_needle():
    t = M.T('village_needle'); q = t.attr('rnd'); p = t.pos(); c = t.mix(q, (.030, .052, .018), (.078, .105, .034)); c = t.mix(q.step(.955, .99) * .6, c, (.20, .12, .045)); c = t.mul(c, t.gray(t.rng(t.noise(p, .8, 3), .3, .7, .75, 1.25))); return t.end(t.lucent(t.bsdf(color=c, rough=.5, spec=.3), c, .22))
PINES = ((-10.8, 12.5, 1.0, 0, 40), (-15.8, 9.0, .92, 1, 200), (-5.2, 17.5, 1.30, 3, 100), (4.3, 13.2, 1.16, 1, 300), (9.6, 13.2, 1.28, 2, 20), (15.2, 10.6, .95, 0, 160), (-21., 3.5, .86, 2, 250), (-24.5, -1., .8, 3, 10))
def pines():
    bk, nd = m_pinebark(), m_needle(); tr = [proto(f'ptr{i}', [bk]) for i in range(4)]; [C.hide(o) for o in tr]; cl = [proto(f'pcl{i}', [m_twig('village_pinetwig', (.070, .045, .028), (.12, .075, .045)), nd]) for i in range(4)]; r = np.random.default_rng(22); Q, S, RT = [], [], []
    for i, (x, y, s, v, rz) in enumerate(PINES): z = float(land(x, y)) - .15; o = C.dup(tr[v], (x, y, z), (0, 0, rz), s, f'village_pine{i}'); o.hide_render = o.hide_viewport = False; c = PL[f'ptr{v}_C'] * s; Rz = C.rot(0, 0, rz); Q.append(c @ Rz.T + np.array([x, y, z])); S.append(r.uniform(.75, 1.25, len(c)) * s); RT.append(np.stack([r.normal(size=len(c)) * 14, r.normal(size=len(c)) * 14, r.random(len(c)) * 360], 1))
    C.scatter('village_pinetuft', cl, np.concatenate(Q), np.concatenate(RT), np.concatenate(S), seed=5)
def m_twig(name, a, b): t = M.T(name); p = t.pos(); c = t.mix(t.noise(p, 6., 5, .65).step(.3, .7), a, b); c = t.mix(t.noise(p, 2.2, 4).step(.55, .75) * .28, c, (.165, .165, .140)); return t.end(air(t, t.bsdf(color=c, rough=.85, spec=.2, bump=(t.noise(p, 40., 4), .004))))
def m_dryleaf(name, a, b, trans=.35): t = M.T(name); q = t.attr('rnd'); c = t.mix(q, a, b); return t.end(air(t, t.lucent(t.bsdf(color=c, rough=.75, spec=.2), c, trans)))
def fallen(m, i):
    r = np.random.default_rng(580 + i); b = C.B(580 + i); u = np.linspace(0, 1, 6); w = .032 * np.sin(np.pi * np.clip(u * .95 + .04, 0, 1)) ** .8; b.grid(np.stack([np.stack([u * .10 - .05, s_ * w, .018 * (1 + .5 * i / 3) * (s_ * s_ + (u - .5) ** 2 * 2) + .003 * r.normal(size=6)], 1) for s_ in (-1, -.5, 0, .5, 1)]), rnd=r.random()); return b.obj(f'village_p_fallen{i}', [m])
def gardens():
    """마을의 빈 가지 나무, 덤불, 마른 풀"""
    tw = m_twig('village_twig', (.052, .042, .034), (.108, .090, .074)); dl = m_dryleaf('village_oakleaf', (.105, .062, .033), (.21, .135, .075), .28); st = m_dryleaf('village_straw', (.20, .150, .075), (.42, .335, .20)); pl = m_dryleaf('village_plume', (.25, .215, .160), (.40, .355, .285), .45); gr = m_dryleaf('village_grass', (.055, .080, .022), (.22, .185, .070)); T = {k: proto(k, [tw, dl]) for k in ('jujube', 'zelk', 'gam2', 'oakl', 'bush')}; [C.hide(o) for o in T.values()]; r = np.random.default_rng(31)
    for i, (k, x, y, s, rz) in enumerate(TREES + [('gam2', 27 + 5.2 * (j % 3) + r.normal() * .5, -17 + 5.0 * (j // 3) + r.normal() * .5, r.uniform(.8, 1.0), r.random() * 360) for j in range(15) if not (j % 3 == 0 and 1 < j // 3 < 4)]): o = C.dup(T[k], (x, y, float(land(x, y)) - .05), (0, 0, rz), s, f'village_tree{i}'); o.hide_render = o.hide_viewport = False
    # 집 뒤·옆 비탈과 산자락의 덤불·참나무
    n = 170; az = np.concatenate([r.uniform(262, 350, 110), r.uniform(70, 108, 60)]); R = np.concatenate([r.uniform(14, 62, 110), r.uniform(26, 75, 60)]); x, y = O[0] + np.sin(np.radians(az)) * R, O[1] + np.cos(np.radians(az)) * R; k = ((x < -13.5) | (x > 13)) & ~((x > -19.5) & (x < -9) & (y > -9.5) & (y < 0)) & ~((x > 13) & (x < 27) & (y > -12) & (y < 5)); x, y = x[k], y[k]; m = len(x); C.scatter('village_scrub', [T['bush'], T['oakl'], T['gam2']], np.stack([x, y, land(x, y) - .1], 1), None, r.uniform(.6, 1.1, m), r.choice(3, m, p=(.60, .28, .12)))
    w = [proto(f'weed{i}', [tw, st]) for i in range(4)] + [proto('weed0', [tw, gr]), proto('weed3', [tw, gr])]; e = [proto(f'eok{i}', [tw, st, pl]) for i in range(2)]; Q = []
    for x0, x1, y0, y1, n in ((-9, 9, -13.95, -13.62, 170), (-9, 1.5, -15.1, -13.9, 160), (-9.5, -7.6, -10, 1, 120), (7.4, 9.4, -10, 1, 90), (10, 30, -16, 6, 420), (-14, -7.6, -10, 3, 120)): Q.append(np.stack([r.uniform(x0, x1, n), r.uniform(y0, y1, n), np.zeros(n)], 1))
    q = np.concatenate(Q); q[:, 2] = land(q[:, 0], q[:, 1]) - .02; n = len(q); C.scatter('village_weed', w, q, None, r.uniform(.35, 1.0, n) * np.where(q[:, 1] < -13.6, .75, 1.1), r.choice(6, n, p=(.2, .2, .14, .2, .14, .12))); n = 420; x = r.uniform(-9, 9, n); y = -11.5 - 4.2 * r.random(n) ** .55; k = r.random(n) < np.where(y < -13.3, 1., .35); C.scatter('village_fallen', [fallen(dl, i) for i in range(4)], np.stack([x, y, land(x, y) * 0 + .028], 1)[k], np.stack([r.normal(size=n) * 14, r.normal(size=n) * 14, r.random(n) * 360], 1)[k], r.uniform(.6, 1.2, k.sum())); n = 90; x = np.concatenate([r.uniform(-40, 45, 60), r.uniform(-14, -9.5, 30)]); y = np.concatenate([r.choice([-34., -47., -57.], 60) + r.normal(size=60) * .5, r.uniform(-3, 6, 30)]); C.scatter('village_eok', e, np.stack([x, y, land(x, y) - .05], 1), None, r.uniform(.7, 1.2, n))
# 종류, x, y, 크기, 돌림
TREES = [('jujube', -10.4, -16.0, .95, 20), ('gam2', 1.9, -17.2, .98, 60), ('zelk', -29, -31, 1.10, 0), ('zelk', 15, -45, .95, 90), ('gam2', 14.4, -16.4, 1.0, 200), ('jujube', 11.9, -23.5, .9, 100), ('gam2', -12.4, -12.0 + 14, 1.05, 140), ('gam2', 13.2, -2.0, .9, 10), ('gam2', 16.5, 3.6, 1.0, 250), ('oakl', -20.5, -13.5, .8, 30), ('jujube', 12., 6., .9, 0), ('oakl', -3.5, -27., .85, 70), ('gam2', 4.4, -29., 1.05, 330)]
# ================================================================ 집·전봇대·차
def slope(b, p0, ux, us, W, S, prof, du, rows, clip, mat=0, rnd=None):
    """지붕 한 면: p0 처마 왼쪽(밖에서 볼 때), ux 처마 방향, us 올라가는 방향. prof(u,s) 골 높이, clip(u,s) 남길 자리"""
    ux, us = C.unit(ux), C.unit(us); nn = np.cross(ux, us); u = np.linspace(0, W, int(round(W / du)) + 1); s = np.asarray(rows if np.ndim(rows) else np.linspace(0, S, int(round(S / rows)) + 1)); U, V = np.meshgrid(u, s); G = np.asarray(p0, float) + U[..., None] * ux + V[..., None] * us + prof(U, V)[..., None] * nn
    f = C._grid_idx(len(s), len(u)); q = G.reshape(-1, 3); uv = np.stack([U, V], 2).reshape(-1, 2); m = uv[f].mean(1); k = clip(m[:, 0], m[:, 1]); b.add(q, f[k], uv, 0., rnd if rnd is not None else .5, mat, True)
def p_slate(seed, pitch=.13, amp=.019, sw=.98, sl=1.42, tilt=.010):
    r = np.random.default_rng(seed); J = r.random((60, 60, 3))
    def f(u, s): i = np.floor(u / sw).astype(int) % 60; st = s + J[i, 0, 0] * .10; j = np.floor(st / sl).astype(int) % 60; fr = st / sl - np.floor(st / sl); w = J[i, j]; return amp * np.cos(2 * np.pi * u / pitch) + .016 * (1 - fr) + (w[..., 1] - .5) * tilt + (w[..., 2] - .5) * tilt * 2 * (u / sw - np.floor(u / sw) - .5) - .035 * C.smooth(np.sin(u * .42 + seed) * np.sin(s * .8 + .4 + seed), .4, 1.)
    return f
def p_tile(seed, pw=.30, cl=.34, amp=.030):
    r = np.random.default_rng(seed); J = r.random((80, 40, 2))
    def f(u, s): i = np.floor(u / pw).astype(int) % 80; j = np.floor(s / cl + 1e-6).astype(int) % 40; fu = u / pw - np.floor(u / pw); fr = np.clip(s / cl + 1e-6 - np.floor(s / cl + 1e-6), 0, 1); w = J[i, j]; return amp * np.where(fu < .42, np.sin(np.pi * fu / .42), -.32 * np.sin(np.pi * (fu - .42) / .58)) + .030 * (1 - fr) + (w[..., 0] - .5) * .012 - .02 * np.sin(u * .5 + seed) * np.sin(s * .9)
    return f, lambda S: np.sort(np.concatenate([[k * cl + q for q in (0., .012, cl * .5, cl - .004)] for k in range(int(S / cl) + 1)]))
def cap(b, p, q, r=.10, L=.36, mat=1, k=9, seed=0, fin=False):
    """용마루·추녀마루: 반달 덮개를 겹쳐 얹는다"""
    p, q = np.asarray(p, float), np.asarray(q, float); d = q - p; n = max(1, int(np.linalg.norm(d) / L)); d = d / n; e = C.unit(d); R = C.frame(e)[0]; rr = np.random.default_rng(seed); a = np.linspace(-.25, np.pi + .25, k)
    for i in range(n):
        z = rr.normal(size=2) * .008; c0, c1 = p + d * (i - .06), p + d * (i + 1); G = [c + R[:, 1] * (np.cos(a) * w)[:, None] + R[:, 2] * (np.sin(a) * w * .92)[:, None] + np.array([0, 0, h]) for c, w, h in ((c0, r * .82, z[0] - .012), (c0, r * 1.07, z[0]), (c0 + d * .1, r * 1.07, z[0]), (c0 + d * .13, r, z[0]), (c1, r * .94, z[1]))]; b.grid(np.array(G), mat=mat, flip=True)
    if fin: b.lathe([(0, 0), (r * .8, 0), (r * 1.0, .05), (r * .5, .11), (r * .72, .17), (r * .42, .27), (r * .12, .37), (0, .40)], p + np.array([0, 0, r * .6]), 14, mat)
def m_roof(name, c, fade, grey, pitch, worn=.45, lich=.35, streak=.5, tile=None, swap=0.):
    """바랜 칠 지붕: 판마다 색이 다르고, 골에 때가 끼고, 비 흐른 줄과 벗겨진 자리, 버짐"""
    t = M.T(name); uv = t.uv(); u, s, _ = t.xyz(uv); p = t.pos(); n = t.noise(p, .55, 6, .65); m = t.noise(p, 9., 6, .7); cu, cs = tile or (.98, 1.42); w = t.n('ShaderNodeTexWhiteNoise', {'Vector': t.vec(t.math('FLOOR', u / cu), t.math('FLOOR', s / cs), 3.)}, noise_dimensions='3D'); ph_ = t.math('COSINE', u * (6.2832 / pitch)) if not tile else t.math('FRACT', u / pitch).step(.02, .2) * 2. - 1.
    k = t.mix(n.step(.3, .7), c, fade); k = t.mul(k, t.gray(t.rng(w, 0., 1., .70, 1.24, False))); ln = t.noise(t.vec(u * 7., s * .35, 1.), 1., 5, .65); k = t.mix(ln.step(.48, .75) * streak, k, t.mul(k, (.42, .40, .37))); wr = (t.noise(p, 2.3, 7, .72) + (ph_ * .5 + .5) * .06 + (w - .5) * .10).step(.62 - worn * .16, .68 - worn * .16); k = t.mix(wr * .9, k, t.mul(grey, t.gray(m * .7 + .65)))
    k = t.mix(w.step(.955, .96) * swap, k, t.mul((.36, .355, .33), t.gray(m * .6 + .7)))
    k = t.mix(((s + (n - .5) * 1.2).step(.55, .0) * m.step(.3, .6)) * .6, k, (.060, .054, .042)); k = t.mix((m.step(.60, .68) * n.step(.48, .62)) * .55, k, (.075, .070, .050))
    vl = (ph_ * -1.).step(.2, 1.); k = t.mix(vl * .42 * t.noise(p, 3., 4).step(.25, .6), k, (.045, .040, .034)); fr = t.math('FRACT', s / cs); k = t.mix(fr.step(.075, .0) * .75, k, (.035, .032, .028)); li = t.voro(t.n('ShaderNodeVectorMath', {0: p, 1: t.n('ShaderNodeVectorMath', {0: t.noise(p, 14., 3, out=1), 1: (.10,) * 3}, operation='MULTIPLY')}, operation='ADD'), 11.).step(.42, .28) * t.noise(p, 1.3, 4).step(.48, .66); k = t.mix(li * lich, k, (.30, .31, .25))
    return t.end(air(t, t.bsdf(color=k, rough=t.math('ADD', m * .3 + wr * .15, .42, clamp=True), spec=.35, bump=[(m, .004), (wr * -1., .0012)])))
def m_wall(name, tex, bands, size=1.8, dirt=.6, top=2.6, tint=(1, 1, 1), val=1., sat=.5):
    """칠한 시멘트벽: bands [(아래높이, 색)…]. 밑동 습기, 처마 밑 빗물 줄, 금, 벗겨짐"""
    t = M.T(name); p = t.pos(); x, y, z = t.xyz(p); v = t.map(p, 1. / size); d = t.hsv(t.tex(M.ph(tex, 'diff'), v, box=True), .5, sat, val); h = t.tex(M.ph(tex, 'disp'), v, True, True); g = t.n('ShaderNodeRGBToBW', {0: d}); c = bands[0][1]; zz = z + (t.noise(p, 2.1, 3) - .5) * .03
    for zb, cc in bands[1:]: c = t.mix(zz.step(zb - .008, zb + .008), c, cc)
    k = t.mul(c, t.gray((g / .33).min(1.35).max(.55))); pe = (t.noise(p, 1.7, 7, .7) + (h - .5) * .12).step(.60, .625); k = t.mix(pe * .9, k, t.mul(d, tint)); k = M.grime(t, k, 0., .75, (.085, .078, .055), .75); k = M.grime(t, k, top, top - .5, (.10, .09, .075), .35); k = M.streak(t, k, top, 1.5, (.33, .31, .28), dirt, 5.); return t.end(air(t, t.bsdf(color=k, rough=.85, spec=.25, bump=[(h, .006), (pe * -1., .002)])))
def m_brick(name):
    t = M.T(name); uv = t.uv(); p = t.pos(); b = t.g.nodes.new('ShaderNodeTexBrick'); q = t.n('ShaderNodeVectorMath', {0: uv, 1: t.vec((t.noise(p, 9., 2) - .5) * .006, (t.noise(p, 7., 2) - .5) * .006, 0.)}, operation='ADD'); [t.put(b.inputs[i], v) for i, v in (('Vector', q), ('Color1', (.23, .085, .055)), ('Color2', (.32, .135, .085)), ('Mortar', (.30, .28, .25)), ('Scale', 1.), ('Mortar Size', .0055), ('Mortar Smooth', .2), ('Bias', -.1), ('Brick Width', .20), ('Row Height', .067))]; k = M.K(t, b.outputs[0]); fa = M.K(t, b.outputs[1]); k = t.mul(k, t.gray(t.noise(p, 1.1, 6, .65) * .9 + .55)); k = M.grime(t, k, 0., .6); k = M.streak(t, k, 2.7, 1.3, (.4, .38, .35), .5, 4.); return t.end(air(t, t.bsdf(color=k, rough=.85, spec=.25, bump=[(fa * -1. + t.noise(p, 60., 4) * .25, .006)])))
def wall(b, L, H, T_, holes, mat=0, z0=0.):
    """x로 뻗은 벽(바깥이 -y). holes [(x0,x1,z0,z1)]. 뚫린 자리를 비운 상자들"""
    X = sorted({0., L, *[h[0] for h in holes], *[h[1] for h in holes]})
    for a, c in zip(X[:-1], X[1:]):
        z = z0
        for h in sorted([h for h in holes if h[0] <= a + 1e-6 and h[1] >= c - 1e-6], key=lambda q: q[2]) + [None]:
            e = h[2] if h else H
            if e - z > .004: b.box(((a + c) / 2, T_ / 2, (z + e) / 2), (c - a + .0005, T_, e - z), bev=.0015, mat=mat, grain=0, wear=.003, rnd=.5)
            z = h[3] if h else z
def sash(b, x0, x1, z0, z1, T_=.16, n=2, fr=0, gl=1, cu=2, dk=3, out=.02, bars=None, w=.045, curtain=True):
    """새시 창: 바깥 틀, 짝마다 얇은 틀, 유리, 뒤에 커튼과 어둠"""
    cx, cz, W, H = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0; y = .035
    for z, s in ((z0, 1), (z1, -1)): b.box((cx, y - out / 2 - .01, z + s * w / 2), (W, .10, w), bev=.003, mat=fr)
    for x, s in ((x0, 1), (x1, -1)): b.box((x + s * w / 2, y - out / 2 - .01, cz), (w, .098, H), bev=.003, mat=fr)
    for i in range(n):
        a, c = x0 + w * .8 + i * (W - w * 1.6) / n, x0 + w * .8 + (i + 1) * (W - w * 1.6) / n; yy = y + (.018 if i % 2 else -.012)
        for x in (a + .018, c - .018): b.box((x, yy, cz), (.038, .026, H - w * 1.7), bev=.002, mat=fr)
        for z in (z0 + w + .018, z1 - w - .018): b.box(((a + c) / 2, yy, z), (c - a, .026, .040), bev=.002, mat=fr)
        b.grid([[(a, yy, z0 + w), (c, yy, z0 + w)], [(a, yy, z1 - w), (c, yy, z1 - w)]], mat=gl)
    if bars: [b.cyl((x, -.03, z0 + .02), (x, -.03, z1 - .02), .008, k=6, mat=fr) for x in np.arange(x0 + .08, x1 - .04, bars)]; b.box((cx, -.03, z0 + H * .3), (W, .012, .02), mat=fr); b.box((cx, -.03, z0 + H * .75), (W, .012, .02), mat=fr)
    if curtain: u = np.linspace(x0, x1, 60); f = .02 * np.sin(u * 46) + .012 * np.sin(u * 77 + 1); g_ = (u < x0 + W * .80); b.grid(np.stack([np.stack([u[g_], T_ + .03 + f[g_], u[g_] * 0 + z], 1) for z in (z0, z1)]), mat=cu)
    b.box((cx, T_ + .5, cz), (W + .5, .02, H + .5), mat=dk)
def gutter(b, x0, x1, y, z, mat, seed=0, r=.055):
    """물받이(PVC 반원)와 걸쇠"""
    a = np.linspace(-.1, np.pi + .1, 9); X = np.linspace(x0, x1, 24); s = np.random.default_rng(seed).normal(size=24).cumsum() * .0018; G = np.stack([np.stack([X, y - np.cos(a[i]) * r + 0 * X, z + s - np.sin(a[i]) * r], 1) for i in range(9)]); b.grid(G, mat=mat); b.grid(G * np.array([1, 1, 1]) + np.array([0, 0, .006]), mat=mat, flip=True); [b.box((x, y, z - r * .4), (.03, r * 2.25, r * 1.5), mat=mat, bev=.01) for x in np.arange(x0 + .4, x1, 1.1)]
def hip_roof(b, W, D, z, rise, inset, kind, seed, r=.10, du=None, fin=False, hi=('N', 'E', 'W', 'S'), crude=0.):
    """가운데 원점, 처마 높이 z. 밖에서 볼 때 왼→오로 u"""
    S1, S2 = math.hypot(D / 2, rise), math.hypot(inset, rise); f = p_slate(seed) if kind == 'slate' else p_tile(seed)[0]; rw = (lambda S: crude or .071) if kind == 'slate' else p_tile(seed)[1]; du = du or (.13 / 6 if kind == 'slate' else .30 / 9); c1 = lambda u, s: s < S1 * np.minimum(np.minimum(u, W - u) / inset, 1) + .02; c2 = lambda u, s: s < S2 * np.minimum(u, D - u) / (D / 2) + .02
    V = np.array([(-W / 2, -D / 2, z), (W / 2, -D / 2, z), (W / 2 - inset, 0, z + rise), (-W / 2 + inset, 0, z + rise)]); b.add(V, [[0, 1, 2, 3]], V[:, :2], smooth=False)
    if 'N' in hi: slope(b, (W / 2, D / 2, z), (-1, 0, 0), (0, -D / 2, rise), W, S1, f, du, rw(S1), c1)
    if 'E' in hi: slope(b, (W / 2, -D / 2, z), (0, 1, 0), (-inset, 0, rise), D, S2, f, du, rw(S2), c2)
    if 'W' in hi: slope(b, (-W / 2, D / 2, z), (0, -1, 0), (inset, 0, rise), D, S2, f, du, rw(S2), c2)
    a, e = np.array([-W / 2 + inset, 0, z + rise + .02]), np.array([W / 2 - inset, 0, z + rise + .02]); cap(b, a - np.array([.06, 0, 0]), e + np.array([.06, 0, 0]), r * 1.12, seed=seed); [cap(b, (sx * W / 2, sy * D / 2, z + .035), (sx * (W / 2 - inset), 0, z + rise + .02), r, seed=seed + 3) for sx in (-1, 1) for sy in (-1, 1)]
    if fin: [b.lathe([(0, 0), (.085, 0), (.105, .05), (.05, .11), (.075, .17), (.045, .27), (.012, .37), (0, .40)], (x, 0, z + rise + .08), 14, 1) for x in (a[0], e[0])]
    V = np.array([(-W / 2 + .04, -D / 2 + .04, z - .03), (W / 2 - .04, -D / 2 + .04, z - .03), (W / 2 - .04, D / 2 - .04, z - .03), (-W / 2 + .04, D / 2 - .04, z - .03)]); b.add(V, [[3, 2, 1, 0]], V[:, :2], mat=2, smooth=False); s1 = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
    for (ax_, ay), (bx, by) in zip(s1[:-1], s1[1:]): b.beam((ax_ * (W / 2 - .03), ay * (D / 2 - .03), z - .035), (bx * (W / 2 - .03), by * (D / 2 - .03), z - .035), .03, .10, mat=3)
def siraegi(name, x0, x1, y, z, seed, m):
    """처마 밑에 널어 둔 시래기"""
    r = np.random.default_rng(seed); xs = x0 + np.cumsum(r.uniform(.035, .13, 90)); xs = xs[(xs < x1) & (np.sin(xs * 5.3) + r.normal(size=90) * .5 > -.85)]; n = len(xs); pr = [proto(f'sira{i}', [m[0]]) for i in range(6)]; C.scatter(name, pr, np.stack([xs, y + r.normal(size=n) * .015, z - .02 * np.sin(np.pi * (xs - x0) / (x1 - x0)) + .01], 1), np.stack([r.normal(size=n) * 4, r.normal(size=n) * 4, r.random(n) * 360], 1), r.uniform(.62, 1.15, n), seed=seed); b = C.B(seed); m = [m[1]] * 2
    b.tube(np.stack([np.linspace(x0 - .1, x1 + .1, 12), np.full(12, y), z + .01 - .02 * np.sin(np.linspace(0, 3.14, 12))], 1), .006, 5, 1); b.obj(name + '_rope', m)
def dish(b, p, look, r=.40, mat=0, arm=1):
    """접시 안테나"""
    R = C.frame(np.asarray(look, float))[0]; t = np.linspace(0, 1, 8); a = np.linspace(0, 2 * np.pi, 33); G = np.stack([np.stack([.16 * t[i] ** 2 + 0 * a, r * t[i] * np.cos(a), r * 1.08 * t[i] * np.sin(a)], 1) for i in range(8)]) @ R.T + np.asarray(p); b.grid(G, mat=mat); b.grid(G - R[:, 0] * .006, mat=mat, flip=True); f = np.asarray(p) + R[:, 0] * r * 1.15 - R[:, 2] * r * .25; b.cyl(np.asarray(p) - R[:, 2] * r, f, .010, k=6, mat=arm); b.cyl(f - R[:, 0] * .06, f + R[:, 0] * .07, .028, k=10, mat=arm); b.cyl(np.asarray(p) - R[:, 0] * .02, np.asarray(p) - R[:, 0] * .12 - np.array([0, 0, .5]), .022, k=8, mat=arm)
def lpg(b, x, y, z, mat, h=1.15, r=.165):
    b.lathe([(0, 0), (r * .92, 0), (r * .92, .05), (r, .07), (r, h * .72), (r * .93, h * .80), (r * .6, h * .87), (r * .25, h * .895), (0, h * .9)], (x, y, z), 28, mat); a = np.linspace(.6, 5.7, 20); b.grid(np.stack([np.stack([x + r * .55 * np.cos(a), y + r * .55 * np.sin(a), z + a * 0 + q], 1) for q in (h * .85, h)]), mat=mat); b.cyl((x, y, z + h * .88), (x, y, z + h * .98), .022, k=8, mat=mat + 1)
def common():
    global MT
    MT = dict(alu=M.metal('village_alu', (.50, .50, .50), .42), glass=M.glass('village_glass', .22, (.80, .86, .85)), cur=M.cloth('village_cur', (.46, .40, .31)), dark=M.plain('village_dark', (.018, .017, .016), .9), conc=M.pbr('village_conc', 'dirty_concrete', 1.3, 'world', sat=.6, val=1.05, bump=.004), wood=M.pbr('village_wood', 'weathered_planks', 1.1, sat=.8, val=.75), pvcw=M.plastic('village_pvcw', (.46, .45, .41), .3), pvco=M.plastic('village_pvco', (.36, .115, .045), .35), steel=M.plain('village_steel', (.33, .335, .33), .45, metal=.5, wear=((.16, .085, .05), .6), spots=.25), wire=M.plain('village_wire', (.020, .020, .021), .85, spec=.10), porc=M.plain('village_porc', (.52, .50, .46), .22, coat=.4), gas=M.plain('village_gas', (.235, .245, .24), .55, wear=((.15, .07, .035), .9), spots=.42), blk=M.plain('village_blk', (.025, .025, .026), .75))
def m_tank(x0, y0, z0):
    """노란 물탱크: 바랜 겉, 어깨에 앉은 먼지, 테마다 아래로 흐른 검은 물때"""
    t = M.T('village_tank'); p = t.pos(); x, y, z = t.xyz(p); an = t.math('ARCTAN2', y - y0, x - x0); z = z - z0; n = t.noise(p, 2.1, 6, .65); m = t.noise(p, 13., 5, .7); c = t.mix(n.step(.3, .7), (.200, .150, .066), (.265, .210, .110)); up = t.xyz(t.nrm())[2]; sun = (t.xyz(t.nrm())[0] * math.sin(math.radians(SUN_AZ)) + t.xyz(t.nrm())[1] * math.cos(math.radians(SUN_AZ))).step(-.2, .9); c = t.mix(sun * .5, c, (.40, .345, .225)); c = t.mix(up.step(.25, .9) * n.step(.25, .6) * .65, c, (.36, .33, .27))
    ln = t.noise(t.vec(an * 3.4 + (n - .5) * .5, z * .55, 2.), 1., 4, .6).step(.50, .72) * m.step(.25, .6); ln2 = t.noise(t.vec(an * 9. + (m - .5) * .3, z * 1.6, 5.), 1., 4, .65).step(.50, .78); fr = t.math('FRACT', (z - .05) / .21); w = (1. - fr).step(.0, .55) * z.step(1.02, .95); c = t.mix(ln * z.step(1.15, .9) * z.step(-.1, .5) * .50, c, (.090, .076, .050)); c = t.mix(ln2 * z.step(1.1, .8) * .30, c, (.090, .076, .050)); c = t.mix(fr.step(.80, .95) * z.step(1.02, .9) * n.step(.42, .62) * m.step(.35, .6) * .30, c, (.095, .080, .054)); c = t.mix(m.step(.62, .74) * .35, c, (.09, .08, .055)); return t.end(air(t, t.bsdf(color=c, rough=.55, spec=.35, bump=(m, .001))))
def m_tyre():
    """지붕을 누르는 헌 타이어: 볕에 삭아 회갈색, 옆면에 흙물 자국, 위에 먼지. edge = 홈"""
    t = M.T('village_tyre'); p = t.pos(); u = t.uv(); n, m = t.noise(p, 5., 5, .65), t.noise(p, 38., 5, .7); up = t.xyz(t.nrm())[2]; k = t.mix(n.step(.3, .7), (.020, .019, .018), (.046, .043, .039)); k = t.mix(m.step(.48, .70) * .5, k, (.088, .078, .064)); k = t.mix(up.step(.35, .95) * n.step(.25, .6) * .65, k, (.125, .112, .092)); k = t.mix(t.attr('edge') * .8, k, (.010, .009, .008)); return t.end(air(t, t.bsdf(color=k, rough=.88, spec=.18, bump=[(m, .002)])))
def m_oldblock():
    """지붕에 얹은 헌 블록 조각: 비바람에 검어진 시멘트, 모서리는 닳아 허옇고 위와 북쪽에 이끼. edge = 닳은 모서리"""
    t = M.T('village_oldblock'); p = t.pos(); n, m, f = t.noise(p, 7., 6, .65), t.noise(p, 42., 5, .72), t.noise(p, 150., 3, .7); up = t.xyz(t.nrm())[2]; k = t.mix(n.step(.3, .7), (.115, .106, .092), (.200, .186, .160)); k = t.mul(k, t.gray(t.rng(t.attr('rnd'), 0., 1., .62, 1.12, False))); k = t.mix(m.step(.52, .66) * .55, k, (.058, .053, .044)); k = t.mix(t.attr('edge') * m.step(.35, .6) * .55, k, (.225, .212, .184)); mo = (up * .35 + (n - .5) * 1.9 + (m - .5) * 1.1 + .22).step(.30, .62); k = t.mix(mo * .85, k, t.mix(f, (.028, .034, .012), (.082, .088, .034))); li = t.voro(p, 26.).step(.24, .14) * n.step(.48, .6); k = t.mix(li * .5, k, (.175, .178, .145)); return t.end(air(t, t.bsdf(color=k, rough=.95, spec=.12, bump=[(m, .010), (f, .003), (mo, .006)])))
def chunk(size, seed, cuts=5, chip=.03, sub=4, p=9.):
    """모서리가 닳고 귀가 떨어진 블록 조각(가운데 원점). 점, 면, 닳은 모서리(1)"""
    r = np.random.default_rng(seed); V, F = C.ico(sub); q = V / (np.abs(V) ** p).sum(1, keepdims=True) ** (1 / p); h = np.asarray(size) / 2; P = q * h; e = C.smooth(np.sort(np.abs(q), 1)[:, 1], .80, .97)
    for i in range(cuts): n = C.unit(r.choice([-1., 1.], 3) * (r.uniform(.5, 1.), r.uniform(.4, 1.), r.uniform(.25, .9))); d = P @ n; o = np.maximum(d - (d.max() - r.uniform(.3, 1.) * chip) + .008 * 2 * C.fbm(P * 30 + i, 3, seed + i), 0); P = P - n * o[:, None] * .92; e = np.maximum(e, C.smooth(o, .001, .010) * .5)
    return P + C.unit(P / h ** 2) * (.0035 * 2 * C.fbm(P * 26 + seed, 4, seed))[:, None] * min(1., size[2] / .08), F, e
def roofload(b):
    """지붕을 누르는 타이어와 블록(고침 3). 휘고 물결치는 지붕 점(b.V[1] = 북쪽 비탈)에 면을 맞추고, 골마루 가운데 가장 높은 데에 닿을 때까지 법선 쪽으로 내린다"""
    from mathutils import kdtree; N_ = b.V[1]
    def sit(x, y, P, yaw, sink, name):
        """P(밑면 근처가 -z)를 (x,y) 비탈에 앉힌 점. 놓인 자리의 지붕 점마다 물건 밑면까지 거리를 재서 가장 가까운 데가 -sink가 되게"""
        rad = np.hypot(P[:, 0], P[:, 1]).max() + .02; K = N_[np.hypot(N_[:, 0] - x, (N_[:, 1] - y)) < rad]; A = np.stack([K[:, 0], K[:, 1], np.ones(len(K))], 1); g = np.linalg.lstsq(A, K[:, 2], rcond=None)[0]; n = C.unit(np.array([-g[0], -g[1], 1.])); ax = C.unit(np.cross((0, 1., 0), n)); R = np.stack([ax, np.cross(n, ax), n], 1) @ C.rot(0, 0, yaw); o = np.array([x, y, g @ (x, y, 1)])
        L = (K - o) @ R; lo = P[P[:, 2] < np.median(P[:, 2])]; kd = kdtree.KDTree(len(lo)); [kd.insert((v[0], v[1], 0), i) for i, v in enumerate(lo)]; kd.balance(); q = [kd.find((v[0], v[1], 0)) for v in L]; i_, d_ = np.array([v[1] for v in q]), np.array([v[2] for v in q]); m = d_ < .014; gap = lo[i_[m], 2] - L[m, 2]; h = -gap.min() - sink; tp = (L[m, 2] > np.percentile(L[m, 2], 70)) & (np.hypot(L[m, 0], L[m, 1]) < rad * .8); print(f'지붕 물건 {name}: 비탈 {math.degrees(math.acos(n[2])):.1f}도, 가장 가까운 틈 {1000 * (gap.min() + h):.1f}mm, 밑에 든 골마루 {tp.sum()}점의 틈 가운데값 {1000 * np.median((gap + h)[tp]):.1f}mm, 닿은 비율 {100 * ((gap + h)[tp] < .001).mean():.0f}%', flush=True); return (P + (0, 0, h)) @ R.T + o
    # 타이어: 바깥지름 60cm, 너비 17cm. 바닥에 닿은 옆구리가 무게로 조금 눌린다
    R, W = .300, .168; pr = [(.176, -.046), (.190, -.066), (.215, -.080), (.243, -.084), (.268, -.080), (.286, -.070), (.2965, -.060), (.3000, -.048), (.3000, -.034), (.2935, -.032), (.2935, -.026), (.3008, -.024), (.3012, -.004), (.2940, -.003), (.2940, .003), (.3012, .004), (.3008, .024), (.2935, .026), (.2935, .032), (.3000, .034), (.3000, .048), (.2965, .060), (.286, .070), (.268, .080), (.243, .084), (.215, .080), (.190, .066), (.176, .046), (.184, .040), (.200, .058), (.225, .070), (.262, .068), (.280, .050), (.285, .0), (.280, -.050), (.262, -.068), (.225, -.070), (.200, -.058), (.184, -.040), (.176, -.046)]; k = 80; t = C.B(406); a_ = lambda a, z: 1 + .006 * np.sin(a * 2 + 1) - .0075 * (np.mod(a * 40 / (2 * np.pi), 1) < .22) * (np.abs(np.abs(z) - .052) < .012); t.lathe(pr, (0, 0, 0), k, 0, edge=[float(q[0] in (.2935, .2940)) for q in pr], wob=a_); P = t.V[0]; P = P + np.stack([0 * P[:, 0], 0 * P[:, 0], .010 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 2 + .6)], 1) * .6
    b.add(sit(-.9, 1.75, P, 20, .013, '타이어'), t.F[0], t.U[0], t.E[0], .5, 5)
    # 블록 조각: 큰 것 둘(반 토막, 납작한 것)과 붉은 벽돌만 한 것 둘
    for i, (x, y, sz, yaw, cu, ch, nm) in enumerate(((-2.6, .52, (.36, .185, .095), 9, 6, .050, '용마루 옆 블록'), (.95, 1.25, (.20, .095, .058), -28, 4, .016, '작은 벽돌'), (2.2, .62, (.19, .092, .058), 17, 4, .016, '작은 벽돌'), (-3.5, 1.9, (.31, .19, .115), -14, 7, .060, '귀퉁이 블록'))):
        P, F, e = chunk(sz, 4060 + i, cu, ch, 3); b.add(sit(x, y, P, yaw, .009, nm), F, P[:, :2], e, (.35, .8, .6, .15)[i], 6)
def house1():
    """대문 건너 파란 슬레이트 집. 우리가 보는 쪽은 북쪽 뒷벽"""
    cx, cy, W, D = -4.3, -18.6, 9.4, 5.2; y = cy + D / 2; wl = m_wall('village_w1', 'painted_plaster_wall', [(0, (.105, .20, .145)), (.92, (.34, .42, .42)), (1.06, (.60, .585, .52))], 2., .75, 2.45); L = MT; mats = [L['alu'], L['glass'], L['cur'], L['dark'], wl, L['wood'], L['pvcw'], L['steel']]; b = C.B(401)
    H = [(.9, 2.3, 1.10, 1.95), (5.05, 6.35, 1.02, 1.98), (6.95, 7.72, .06, 2.02)]        # 북벽을 밖에서 볼 때 왼쪽이 동쪽
    with b.at((cx + W / 2, y, 0), rz=180):
        wall(b, W, 2.5, .16, H, 4); sash(b, *H[0], bars=.11, n=2); sash(b, *H[1], n=2)
        x0, x1, z0, z1 = H[2]; b.box(((x0 + x1) / 2, .02, 1.04), (x1 - x0, .05, 1.96), mat=0, bev=.004); b.box(((x0 + x1) / 2, -.012, 1.50), (.52, .02, .84), mat=1); b.box(((x0 + x1) / 2, -.010, .55), (.54, .02, .70), mat=6); b.cyl((x1 - .10, -.05, 1.0), (x1 - .10, -.05, 1.12), .014, k=6, mat=0); b.box(((x0 + x1) / 2, -.22, .06), (1.05, .45, .14), mat=4, bev=.015)
        [b.box(((h[0] + h[1]) / 2, -.03, h[2] - .04), (h[1] - h[0] + .16, .10, .06), mat=4, bev=.01) for h in H[:2]]; b.box((6.62, -.015, 1.60), (.20, .10, .28), mat=6, bev=.012); b.tube([(6.62, -.03, 1.74), (6.6, -.03, 2.1), (6.75, -.03, 2.42)], .009, 5, 7); b.tube([(4.6, -.05, .2), (4.6, -.06, 1.2), (4.62, -.05, 1.9), (4.9, -.05, 2.05), (7.9, -.05, 2.10)], .010, 5, 7)
        b.tube([(3.9, .1, 1.35), (3.9, -.28, 1.35), (3.9, -.30, 1.40), (3.9, -.30, 2.62)], .055, 12, 0); b.lathe([(0, .10), (.10, .06), (.11, .0), (.05, .0)], (3.9, -.30, 2.62), 16, 0)
    for x, rz, LL in ((cx - W / 2, -90, D), (cx + W / 2, 90, D)):
        with b.at((x, cy + (D / 2 if rz < 0 else -D / 2), 0), rz=rz): wall(b, LL, 2.5, .16, [(1.6, 2.9, 1.0, 2.0)], 4); sash(b, 1.6, 2.9, 1.0, 2.0)
    b.box((cx, cy - D / 2 + .08, 1.25), (W, .16, 2.5), mat=4); b.obj('village_h1_wall', mats)
    rf = m_roof('village_roofblue', (.062, .108, .168), (.170, .218, .252), (.215, .205, .185), .13, .80, .6, .95, None, 1.); rc = M.plain('village_capblue', (.052, .098, .155), .5, spots=.35, wear=((.24, .235, .22), .7)); b = C.B(402); hip_roof(b, W + 1.3, D + 1.5, 2.52, 1.62, 2.7, 'slate', 5, .085)
    b.warp(lambda v: v + np.stack([0 * v[:, 0], .018 * np.sin(v[:, 0] * 2.1), -.055 * np.exp(-((v[:, 0] + 1.2) / 1.5) ** 2) * C.smooth(v[:, 2], 2.6, 4.) + .022 * np.sin(v[:, 0] * .9 + 1) + .03 * C.fbm(v * .8, 3, 44)], 1)); roofload(b)
    b.obj('village_h1_roof', [rf, rc, L['wood'], L['wood'], L['conc'], m_tyre(), m_oldblock()], (cx, cy, 0)); yo = cy + D / 2 + .75; b = C.B(403); b.beam(np.stack([np.linspace(cx - 5.1, cx + 5.1, 20), np.full(20, yo - .06), np.full(20, 2.42)], 1), np.stack([np.linspace(cx - 5.1, cx + 5.1, 20), np.full(20, yo - .8), np.full(20, 2.62)], 1), .07, .07, mat=0); gutter(b, cx - 5.35, cx + 5.35, yo + .05, 2.46, 1, 3); b.tube([(cx - 4.9, yo + .05, 2.40), (cx - 4.9, yo - .05, 2.28), (cx - 4.68, yo - .66, 2.16), (cx - 4.68, yo - .70, 2.0), (cx - 4.68, yo - .70, .1)], .038, 10, 1); dish(b, (cx + 3.55, cy + .9, 3.98), (-.25, -.76, .60), .29, 2, 3); b.obj('village_h1_eave', [L['wood'], L['pvco'], M.plain('village_dish', (.50, .49, .46), .5, wear=((.2, .1, .05), .6), spots=.25), L['steel']])
    siraegi('village_siraegi', -4.6, -1.55, yo - .34, 2.36, 404, [m_dryleaf('village_sira', (.085, .092, .035), (.215, .180, .085), .3), M.plain('village_noggun', (.33, .25, .12), .9)])
    # 옥상이 있는 덧집과 파란 물탱크
    ax0, ay0 = 2.15, -17.7; b = C.B(405)
    with b.at((ax0 + 1.35, ay0 + 1.5, 0), rz=180): wall(b, 2.7, 2.62, .15, [(.8, 1.6, 1.35, 1.95)], 4); sash(b, .8, 1.6, 1.35, 1.95)
    b.box((ax0, ay0, 1.3), (2.68, 2.7, 2.6), mat=4); b.box((ax0, ay0, 2.67), (3.0, 3.3, .13), mat=5, bev=.012); [b.box((ax0 + dx, ay0 + dy, 2.86), (w, l, .26), mat=5, bev=.01) for dx, dy, w, l in ((-1.42, 0, .1, 3.2), (1.42, 0, .1, 3.2), (0, 1.58, 2.9, .1), (0, -1.58, 2.9, .1))]; b.obj('village_annex', [L['alu'], L['glass'], L['cur'], L['dark'], m_wall('village_w1b', 'worn_plaster_wall', [(0, (.42, .41, .37))], 2.2, .8, 2.6), L['conc']])
    b = C.B(406); R = .56; z0 = 3.02; pr = [(0, 0), (R * .955, 0), (R * .985, .012), (R, .04)]
    for i in range(4): pr += [(R, .15 + i * .21), (R, .178 + i * .21), (R * 1.010, .183 + i * .21), (R * 1.030, .193 + i * .21), (R * 1.035, .205 + i * .21), (R * 1.030, .217 + i * .21), (R * 1.010, .227 + i * .21), (R, .233 + i * .21)]
    q = np.linspace(0, np.pi / 2, 13)[1:]; pr += [(R * (.40 + .60 * math.cos(a_) ** .80), .955 + .285 * math.sin(a_) ** .92) for a_ in q[:-1]] + [(R * .405, 1.245), (R * .395, 1.262), (R * .392, 1.325), (R * .375, 1.348), (R * .335, 1.362), (0, 1.372)]; b.lathe(pr, (ax0 + .25, ay0 + .3, z0), 72); b.lathe([(R * .402, 0), (R * .43, .004), (R * .43, .03), (R * .40, .036)], (ax0 + .25, ay0 + .3, z0 + 1.285), 48); [b.box((ax0 + .25 + s * .35, ay0 + .3, z0 - .08), (.12, 1.1, .16), mat=1) for s in (-1, 1)]; b.tube([(ax0 + .25 + R, ay0 + .3, z0 + .12), (ax0 + 1.0, ay0 + .5, z0 + .1), (ax0 + 1.05, ay0 + 1.45, z0 - .05), (ax0 + 1.05, ay0 + 1.72, z0 - .25), (ax0 + 1.05, ay0 + 1.66, 1.0)], .02, 8, 2); b.obj('village_tank', [m_tank(ax0 + .25, ay0 + .3, z0), L['conc'], M.cloth('village_lag', (.40, .39, .36))])
def house2():
    """감나무 뒤 벽돌색 기와를 얹은 개량집(붉은 벽돌)"""
    L = MT; cx, cy, W, D = 8.2, -20.2, 8.6, 6.2; y = cy + D / 2; bk = m_brick('village_brick'); b = C.B(421); H = [(.9, 2.3, 1.0, 2.0), (3.6, 4.4, 1.35, 1.95), (5.6, 7.3, .95, 2.05)]
    with b.at((cx + W / 2, y, 0), rz=180): wall(b, W, 2.8, .18, H, 4); [sash(b, *h, bars=.12 if i != 1 else None) for i, h in enumerate(H)]; b.box((W / 2, -.02, 2.72), (W + .02, .06, .18), mat=5)
    with b.at((cx - W / 2, y, 0), rz=-90): wall(b, D, 2.8, .18, [(1.2, 2.9, 1.0, 2.05)], 4); sash(b, 1.2, 2.9, 1.0, 2.05); b.box((D / 2, -.02, 2.72), (D, .06, .18), mat=5)
    b.box((cx + W / 2 - .09, cy, 1.4), (.18, D, 2.8), mat=4, grain=1); b.box((cx, cy - D / 2 + .09, 1.4), (W, .18, 2.8), mat=4, grain=0); b.obj('village_h2_wall', [L['alu'], L['glass'], L['cur'], L['dark'], bk, M.pbr('village_band', 'worn_plaster_wall', 1.5, 'world', val=1.05, sat=.5)])
    rf = m_roof('village_rooftile', (.245, .072, .040), (.330, .140, .085), (.20, .17, .15), .30, .10, .5, .6, (.30, .34)); rc = M.plain('village_captile', (.235, .070, .040), .55, spots=.4, wear=((.32, .28, .24), .5)); b = C.B(422); hip_roof(b, W + 1.5, D + 1.5, 2.86, 1.95, 2.9, 'tile', 6, .115, fin=True); b.obj('village_h2_roof', [rf, rc, L['pvcw'], M.plain('village_fascia', (.50, .47, .40), .7, spots=.3)], (cx, cy, 0)); b = C.B(423); gutter(b, cx - 5., cx + 5., y + .82, 2.80, 0, 5, .06); b.tube([(cx - 4.7, y + .80, 2.75), (cx - 4.6, y + .1, 2.5), (cx - 4.36, y + .08, 2.3), (cx - 4.36, y + .08, .1)], .04, 10, 0); b.obj('village_h2_gut', [L['pvcw']])
    b = C.B(424); b.cyl((cx - 1.2, cy + 1.7, 3.2), (cx - 1.2, cy + 1.7, 5.05), .075, k=14, seg=5, mat=0, wob=.01); b.lathe([(0, .16), (.13, .09), (.15, 0), (.05, 0)], (cx - 1.2, cy + 1.7, 5.1), 16, 0); [b.cyl((cx + 2.2 + q * .0, cy + .2, 4.4), (cx + 2.2, cy + .2, 6.2), .018, k=8, mat=1) for q in (0,)]; [b.cyl((cx + 2.2 - l, cy + .2 + .02 * i, 6.12 - i * .13), (cx + 2.2 + l, cy + .2 + .02 * i, 6.12 - i * .13), .006, k=5, mat=1) for i, l in enumerate((.55, .48, .42, .36))]; b.obj('village_h2_flue', [L['alu'], L['steel']])
def house3():
    """지붕에 풀이 난 빈 흙집(남서)"""
    L = MT; cx, cy, W, D = -15.2, -18.4, 7.2, 4.6; y = cy + D / 2; md = m_wall('village_mud', 'brown_mud_dry', [(0, (.27, .185, .115)), (1.9, (.33, .245, .165))], 1.5, .7, 2.1, (.9, .72, .55), .9, .8); wd = M.pbr('village_oldwood', 'rough_wood', 1.1, val=.45, sat=.8); b = C.B(441); H = [(1.1, 1.9, .35, 1.75), (4.2, 5.1, .9, 1.6)]
    with b.at((cx + W / 2, y, 0), rz=180):
        wall(b, W, 2.15, .16, H, 0); [b.box((x, -.01, 1.08), (.15, .19, 2.16), mat=1, bev=.02) for x in (.06, 2.6, 4.9, W - .06)]; b.box((W / 2, -.01, 1.95), (W, .17, .13), mat=1, bev=.02); b.box((1.5, .05, 1.05), (.78, .04, 1.38), mat=1); b.box((4.65, .3, 1.25), (1.1, .02, .9), mat=2); [b.box((4.2 + .13 * i, .02, 1.25), (.02, .02, .7), mat=1) for i in range(1, 7)]
    with b.at((cx + W / 2, cy - D / 2, 0), rz=90): wall(b, D, 2.15, .16, [(2.0, 2.7, .1, 1.7)], 0); [b.box((x, -.01, 1.08), (.15, .19, 2.16), mat=1, bev=.02) for x in (.06, 2.3, D - .06)]; b.box((2.35, .4, .9), (.9, .02, 1.7), mat=2)
    b.box((cx, cy - D / 2 + .08, 1.07), (W, .16, 2.14), mat=0); b.box((cx - W / 2 + .08, cy, 1.07), (.16, D, 2.14), mat=0); b.obj('village_h3_wall', [md, wd, L['dark']]); rf = m_roof('village_roofgrey', (.20, .195, .18), (.29, .28, .255), (.15, .145, .13), .13, .3, .75, .6); b = C.B(442); hip_roof(b, W + 1.3, D + 1.5, 2.16, 1.55, 2.3, 'slate', 9, .085)
    def sag(v): v = v.copy(); k = np.exp(-((v[:, 0] - .8) / 1.7) ** 2); v[:, 2] -= .20 * k * C.smooth(v[:, 2], 2.2, 3.6) + .05 * np.sin(v[:, 0] * 1.1); return v
    b.warp(sag); b.obj('village_h3_roof', [rf, M.plain('village_capgrey', (.21, .20, .18), .8, spots=.4), wd, wd], (cx, cy, 0)); r = np.random.default_rng(443); n = 75; u = r.uniform(-3.6, 3.6, n); v = r.uniform(-.1, 2.9, n) ** 1.; k = np.minimum(1, (4.25 - np.abs(u)) / 2.3); v = v * k; z = 2.2 + 1.55 * (1 - v / 3.05) - .15; p = np.stack([cx + u, cy + v, z], 1); e = n // 3; p[:e, 1] = cy + 2.95; p[:e, 2] = 2.2; q = (C.fbm(p * 1.1, 2, 4) > -.12); C.scatter('village_h3_weed', [o for o in bpy.data.objects if o.name.startswith('village_p_weed')][:4], p[q], None, r.uniform(.5, 1.25, q.sum()), seed=4)
def house4():
    """동쪽 담 너머 밭 건너, 옥색 강판 지붕 집과 비닐하우스들"""
    L = MT; cx, cy, W, D = 20.5, -4.2, 9., 5.6; wl = m_wall('village_w4', 'white_plaster_02', [(0, (.30, .17, .10)), (.55, (.62, .60, .54))], 2., .5, 2.6); b = C.B(461)
    with b.at((cx, cy, 0), rz=90):
        with b.at((W / 2, D / 2, 0), rz=180): wall(b, W, 2.6, .16, [(1.5, 3.2, .9, 2.0), (4.4, 5.3, .1, 2.0), (6.3, 7.9, .9, 2.0)], 4); [sash(b, *h) for h in ((1.5, 3.2, .9, 2.0), (4.4, 5.3, .1, 2.0), (6.3, 7.9, .9, 2.0))]
        b.box((0, -.2, 1.3), (W, D - .5, 2.55), mat=4)
    b.obj('village_h4_wall', [L['alu'], L['glass'], L['cur'], L['dark'], wl]); rf = m_roof('village_rooftq', (.115, .345, .300), (.235, .430, .385), (.30, .30, .28), .20, .05, .12, .35, None); b = C.B(462); hip_roof(b, W + 1.2, D + 1.4, 2.66, 1.5, 2.6, 'slate', 12, .09, .034, fin=True, crude=.142); b.obj('village_h4_roof', [rf, M.plain('village_caporange', (.38, .105, .035), .5, spots=.3), L['pvcw'], M.plain('village_fascia2', (.36, .10, .035), .6)], (cx, cy, 0), (0, 0, 90)); vn = M.T('village_vinyl'); p = vn.pos(); n = vn.noise(vn.map(p, (.6, 6., 2.)), 1., 5, .6); vn = vn.end(air(vn, vn.lucent(vn.bsdf(color=vn.mix(n, (.20, .21, .20), (.36, .365, .35)), rough=.35, bump=(n, .03)), (.6, .62, .62), .5))); fr = L['steel']; qu = M.T('village_quilt'); p = qu.pos(); n = qu.noise(p, .8, 6, .65); quilt = qu.end(air(qu, qu.bsdf(color=qu.mix(n.step(.3, .7), (.052, .060, .050), (.120, .122, .100)), rough=.9, spec=.1, bump=(n, .05))))
    for i, (x, y, rz, Lg) in enumerate(((62, -24, 12, 26), (69, -23, 12, 26), (-36, -44, 100, 30))):
        b = C.B(463 + i); X = np.linspace(-Lg / 2, Lg / 2, 73); a = np.linspace(0, np.pi, 19); k = 1 + .010 * np.cos(X * 2 * np.pi / .72); G = np.stack([np.stack([np.cos(q) * 3. * k, X, np.maximum(np.sin(q), 0) ** .8 * 2.5 * k], 1) for q in a]); b.grid(G, flip=True); [b.add(np.concatenate([G[:, e], [[0, X[e], 0]]]), np.stack([np.arange(18), np.arange(1, 19), np.full(18, 19)], 1), mat=0) for e in (0, -1)]; [b.beam((-3.02 * sg, X[0], .28), (-3.02 * sg, X[-1], .28), .04, .5, mat=1) for sg in (-1, 1)]; b.grid(np.stack([np.stack([np.cos(q) * 3.06 + 0 * X, X, np.maximum(np.sin(q), 0) ** .8 * 2.5 + .05 + .025 * np.sin(X * 5 + q * 4)], 1) for q in np.linspace(.62, 2.35, 15)]), mat=2, flip=True); [b.tube(np.stack([np.full(20, 3.06 * math.cos(q)), np.linspace(X[0], X[-1], 20), np.full(20, math.sin(q) ** .8 * 2.5 + .08)], 1), .09, 7, 2, wob=.04) for q in (.60, 2.37)]; [b.box((0, X[e] + (.03 if e else -.03), 1.0), (1.2, .04, 1.95), mat=3) for e in (0, -1)]; b.obj(f'village_vh{i}', [vn, fr, quilt, L['dark']], (x, y, float(land(x, y))), (0, 0, rz))
def hamlet():
    """들 건너 멀리 보이는 집들"""
    L = MT; K = [m_roof('village_rfar0', (.06, .13, .22), (.16, .23, .29), (.22, .21, .2), .20, .4, .2, .5), m_roof('village_rfar1', (.23, .08, .045), (.31, .15, .09), (.2, .18, .16), .30, .2, .2, .5, (.30, .34)), m_roof('village_rfar2', (.17, .17, .165), (.26, .26, .25), (.13, .125, .12), .13, .3, .5, .5)]; wl = m_wall('village_wfar', 'white_plaster_02', [(0, (.56, .54, .48))], 2., .6, 2.6); r = np.random.default_rng(71)
    for i, (x, y, w, d, k, rz) in enumerate(((-24, -60, 10, 6, 1, 12), (-39, -53, 9, 6, 0, -20), (-37, -69, 11, 7, 2, 8), (-56, -62, 9, 6, 1, 30), (31, -66, 10, 6, 0, -8), (44, -58, 9, 6, 2, 14), (17, -76, 11, 7, 1, 4), (-11, -84, 10, 6, 0, -6), (-50, -34, 9, 6, 2, 62), (62, -30, 10, 6, 1, 80), (54, -8, 9, 6, 0, 86))):
        b = C.B(700 + i); hip_roof(b, w + 1.3, d + 1.3, 2.7, 1.7, 2.7, 'slate' if k != 1 else 'tile', 30 + i, .1, .065 if k != 1 else .10, hi=('N', 'E', 'W'), crude=.24); b.box((0, 0, 1.3), (w, d, 2.8), mat=4, bev=.01); [b.box((q, d / 2 + .01, 1.5), (1.5, .04, 1.0), mat=5) for q in (-w * .28, w * .22)]; b.obj(f'village_far{i}', [K[k], K[k], L['pvcw'], L['wood'], wl, L['dark']], (x, y, float(land(x, y))), (0, 0, rz))
def sway():
    """대숲이 두세 초에 한 번 아주 살짝 기운다(31~40초)"""
    fr = np.arange(900, 1201, 8)
    for o, k in SWAY:
        for a, i, p0 in ((.62, 0, .7), (.46, 1, 2.1)): C.key(o, 'rotation_euler', fr, [math.radians(a * (math.sin(f / 30 * 2.1 + k * .55 + p0) * .6 + math.sin(f / 30 * 3.7 + k * .9) * .3) * (.55 + .45 * math.sin(f / 30 * .9 + k * .3))) for f in fr], i)
def bales():
    """논에 둔 볏짚 뭉치(담 너머로는 거의 안 보이는 먼 것들). 보이는 것은 field()에"""
    r = np.random.default_rng(6); o = [q for q in bpy.data.objects if q.name.startswith('village_p_sbale')][:2]; q = np.array([(-7, -38), (-4, -44), (2.5, -39), (6, -49), (11, -41), (-13, -47), (18, -52), (24, -37), (-20, -52), (3, -56)], float) + r.normal(size=(10, 2)); C.scatter('village_bales', o, np.stack([q[:, 0], q[:, 1], land(q[:, 0], q[:, 1]) + .58], 1), np.stack([np.zeros(10), np.zeros(10), r.random(10) * 180], 1), 1.)
# ---------------------------------------------------------------- 전봇대와 전선
def m_pole():
    t = M.T('village_pole'); p = t.pos(); x, y, z = t.xyz(p); n = t.noise(p, 2.2, 6, .65); s = t.noise(t.vec(x * 34., y * 34., z * .5), 1., 4, .6); c = t.mix(n.step(.3, .7), (.30, .29, .27), (.40, .39, .365)); c = t.mix(s.step(.5, .75) * .55, c, (.14, .135, .125)); st_ = t.math('FRACT', (z * 1.2 + t.math('ARCTAN2', y + 13.8, x - 9.) * .16)).step(.49, .51); b = z.step(.55, .56) * z.step(1.95, 1.94); c = t.mix(b * .9, c, t.mix(st_, (.035, .034, .032), (.46, .32, .035))); return t.done(color=c, rough=.85, spec=.25, bump=(t.noise(p, 30., 5), .003))
def pole(x, y, mp, h=9., seed=0, rz=0, arm=True, trans=False, horn=None, lamp=None, box=None):
    """시멘트 전봇대. arm 완금과 애자"""
    L = MT; r = np.random.default_rng(seed); z0 = float(land(x, y)); b = C.B(500 + seed); lean = r.normal(size=2) * .06
    with b.at((x, y, z0), rz=rz, rx=r.normal() * .5, ry=r.normal() * .5):
        b.cyl((0, 0, -.2), (0, 0, h), .165, .098, 24, 10, 0)
        [b.cyl((0, 0, z), (.215 * (1 if i % 2 else -1), 0, z), .009, k=6, mat=1) for i, z in enumerate(np.arange(1.9, h - .7, .42))]
        if arm:
            for z, w in ((h - .28, 1.5),) + (((h - 1.45, 1.2),) if trans or seed % 2 else ()):
                b.box((0, .13, z), (w, .075, .075), mat=1, bev=.004); b.beam((-.38, .13, z - .02), (0, .10, z - .42), .035, .01, mat=1); b.beam((.38, .13, z - .02), (0, .10, z - .42), .035, .01, mat=1)
            for q in (-.66, .05, .66): b.lathe([(0, 0), (.022, 0), (.022, .07), (.055, .08), (.062, .095), (.03, .12), (.052, .135), (.057, .15), (.028, .175), (.036, .20), (.022, .225), (0, .23)], (q, .13, h - .245), 14, 2)
            for i in range(3): b.cyl((0, .13, h - 2.0 - i * .22), (0, .19, h - 2.0 - i * .22), .012, k=6, mat=1); b.lathe([(0, -.04), (.036, -.04), (.040, -.015), (.026, 0), (.040, .015), (.036, .04), (0, .04)], (0, .21, h - 2.0 - i * .22), 12, 2)
        if trans:
            with b.at((-.42, .05, h - 2.55)): b.lathe([(0, 0), (.235, 0), (.245, .03), (.245, .66), (.255, .68), (.255, .72), (.10, .78), (0, .79)], k=28, mat=3); [b.box((.25 * math.cos(a), .25 * math.sin(a), .35), (.09, .012, .5), C.rot(0, 0, math.degrees(a)), mat=3) for a in np.linspace(.4, 5.9, 14)]; [b.lathe([(0, 0), (.03, 0), (.045, .04), (.025, .07), (.04, .10), (.02, .15), (0, .16)], (q, 0, .76), 10, 2) for q in (-.12, .12)]; b.box((.30, 0, .2), (.16, .08, .08), mat=1); b.box((.30, 0, .55), (.16, .08, .08), mat=1)
        if horn is not None:
            for a, dz in horn:
                with b.at((0, 0, h - 3.0 + dz), rz=a): b.lathe([(.022, 0), (.03, .04), (.05, .12), (.09, .20), (.16, .27), (.235, .315), (.24, .32), (.232, .322), (.155, .28), (.085, .21), (.04, .12), (0, .10)], k=28, mat=4) if False else None; R0 = C.rot(0, 90, 0); pr = np.array([(.03, .10), (.034, .16), (.055, .24), (.095, .31), (.165, .375), (.235, .415), (.242, .42), (.232, .424), (.155, .385), (.085, .32), (.04, .24), (0, .22)]); an = np.linspace(0, 2 * np.pi, 29); G = np.stack([np.stack([np.full(29, q[1]) + .10, q[0] * np.cos(an), q[0] * np.sin(an)], 1) for q in pr]); b.grid(G, mat=4); b.cyl((.03, 0, 0), (.21, 0, 0), .058, k=16, mat=3); b.box((.12, 0, -.09), (.03, .10, .14), mat=1)
        if lamp is not None:
            with b.at((0, 0, h - 3.6), rz=lamp): b.tube([(0, 0, 0), (.3, 0, .22), (.7, 0, .36), (1.05, 0, .40)], .022, 8, 1); b.box((1.18, 0, .395), (.46, .17, .06), mat=3, bev=.02); b.box((1.20, 0, .362), (.34, .13, .008), mat=2)
        if box is not None:
            with b.at((0, 0, 0), rz=box): b.box((.19, 0, 3.1), (.13, .26, .40), mat=3, bev=.012); b.box((.19, 0, h - 3.45), (.12, .34, .16), mat=5, bev=.02); b.cyl((.17, .05, 3.3), (.14, .05, h - 2.2), .016, k=7, mat=1); t = np.linspace(0, 4 * np.pi, 60); b.tube(np.stack([.20 + t * .001, .20 * np.cos(t), h - 3.95 + .20 * np.sin(t)], 1), .009, 5, 5); b.tube(np.stack([.215 + t * .001, .02 + .17 * np.cos(t + 1), h - 3.97 + .16 * np.sin(t + 1)], 1), .007, 5, 5)
        for z in (h - 2.9, h - 3.3, 2.7): b.lathe([(.135, -.02), (.142, -.02), (.142, .02), (.135, .02)], (0, 0, z), 20, 1)
    b.obj(f'village_pole{seed}', [mp, L['steel'], L['porc'], L['gas'], M.plain('village_horn', (.36, .365, .35), .4, spots=.3), L['blk']]); return np.array([x, y, z0])
def wires():
    mp = m_pole(); A = pole(-9.5, -13.8, mp, 9., 1, 0, trans=True, horn=((-120, 0.), (55, .28)), lamp=80, box=180); B_ = pole(9., -13.8, mp, 9., 2, 0, lamp=100, box=0); D = pole(27., -14.5, mp, 9., 3, 3); W_ = pole(-29., -14.2, mp, 9., 4, -2, lamp=80); E = pole(46., -16., mp, 9., 5, 4); S_ = pole(3.6, -33., mp, 8.6, 6, 80); S2 = pole(-3.5, -62., mp, 8.6, 7, 80); L = MT; b = C.B(560); r = np.random.default_rng(56)
    def w(p, q, sag, rr=.006, n=30, wob=0.):
        t = np.linspace(0, 1, n)[:, None]; G = np.asarray(p, float) + (np.asarray(q, float) - np.asarray(p, float)) * t; G[:, 2] -= 4 * sag * (t * (1 - t))[:, 0]
        if wob: G += np.cumsum(r.normal(size=G.shape), 0) * wob * np.sin(t * np.pi)
        b.tube(G, rr, 4 if rr < .008 else 5, 0, False); return G        # 1px보다 가는 줄은 네모(고침 3, 타이어와 블록이 더한 만큼 덜기)
    ch = [W_, A, B_, D, E]
    for p, q in zip(ch[:-1], ch[1:]):
        for k, dx in enumerate((-.66, .05, .66)): w(p + (dx * .2, .13 + dx * .35, 8.97), q + (dx * .2, .13 + dx * .35, 8.97), r.uniform(.38, .72), .0065)
        for i in range(3):
            G = w(p + (0, .21, 7. - i * .22), q + (0, .21, 7. - i * .22), r.uniform(.45, .85), .0075)
            if p is A and i == 0: perch = G
        m = w(p + (0, .14, 5.72), q + (0, .14, 5.72), .78, .013, 60, .003); t = np.arange(420) / 419.; mm = np.stack([np.interp(t * 59, np.arange(60), m[:, c]) for c in range(3)], 1); rr_ = .016 + .012 * C.fbm(np.stack([t * 40, t * 0, t * 0], 1), 2, 57); b.tube(mm + np.stack([0 * t, rr_ * np.cos(t * 330), rr_ * np.sin(t * 330)], 1), .0035, 4, 0, False)
        for i in range(6): w(p + (r.normal() * .05, .10 + r.random() * .10, 5.74 + r.uniform(-.55, .22)), q + (r.normal() * .05, .10 + r.random() * .10, 5.70 + r.uniform(-.6, .25)), r.uniform(.45, 1.55), r.choice((.0035, .005, .007)), 46, .012)
        for e_, sg in ((p, 1), (q, -1)):
            for _ in range(2): a_ = np.linspace(0, 1, 24); d_ = (q - p) / np.linalg.norm(q - p) * sg; L_, z_ = r.uniform(.5, 1.5), 5.7 + r.uniform(-.4, .1); g_ = e_ + np.array([0, .16, z_]) + d_ * (a_ * L_)[:, None]; g_[:, 2] -= .28 * r.uniform(.5, 1.6) * np.sin(a_ * np.pi) - .02 * a_; b.tube(g_, .0045, 5, 0, False)
    for p, q in ((B_, S_), (S_, S2)): [w(p + (0, 0, 7. - i * .22), q + (0, 0, 6.7 - i * .22), r.uniform(.4, .8), .007) for i in range(3)]; w(p + (0, 0, 5.6), q + (0, 0, 5.5), .9, .012)
    e = np.array(WIRE_IN); w(B_ + (0, .21, 6.78), e, .42, .0065); w(B_ + (0, .21, 6.56), e + (.05, 0, -.02), .50, .0065); w(B_ + (0, .16, 5.6), e + (-.12, 0, .02), .62, .0045); anc = []
    def drop(p, q, sag, out=(0, 1, 0), wl=.8, rr=.0055, down=1.0):
        """집으로 내려오는 줄: 처마 밑 쇠팔 끝의 애자에 묶이고, 거기서 벽까지 늘어진 뒤 벽을 타고 내려간다"""
        q = np.asarray(q, float); o = np.asarray(out, float); w(p, q, sag, rr); anc.append((q, o, wl)); k = q - o * wl; b.tube([q, q - o * .10 - np.array([0, 0, .10]), q - o * wl * .55 - np.array([0, 0, .13]), k + o * .03 - np.array([0, 0, .06]), k + o * .02 - np.array([0, 0, .25]), k + o * .02 - np.array([0, 0, down])], rr, 5, 0, False)
    drop(A + (0, .1, 6.6), (-8.35, -15.02, 2.36), .24, wl=.98); drop(A + (0, .1, 6.38), (-8.14, -15.02, 2.36), .30, wl=.98); drop(A + (0, .1, 5.5), (-3.62, -15.02, 2.34), .42, rr=.005, wl=.98); drop(B_ + (0, -.1, 6.6), (6.6, -16.12, 2.66), .16, wl=.98); drop(B_ + (0, -.1, 5.5), (6.85, -16.12, 2.66), .22, rr=.005, wl=.98); drop(A + (0, 0, 5.6), (-12.2, -15.2, 2.02), .45, rr=.005, wl=.90); drop(B_ + (0, .1, 6.6), (16.86, -7.5, 2.50), .4, (-1, 0, 0), .85)
    b.obj('village_wires', [L['wire']]); b = C.B(561)
    for q, o, wl in anc:        # 벽에서 처마 밖으로 나온 쇠팔과 흰 애자
        k = q - o * wl; s_ = np.cross(o, (0, 0, 1.)); z_ = np.array([0, 0, .055]); b.beam(k - z_, q + o * .05 - z_, .035, .035, mat=0); b.beam(k - np.array([0, 0, .42]), q - o * wl * .35 - z_, .025, .025, mat=0); b.box(k - np.array([0, 0, .24]), np.abs(o) * .012 + np.abs(s_) * .06 + np.array([0, 0, .50]), mat=0, bev=.002); b.lathe([(0, -.05), (.012, -.05), (.028, -.045), (.034, -.02), (.020, -.004), (.020, .006), (.034, .022), (.028, .045), (.012, .052), (0, .052)], q, 14, 1)
    q = anc[0][0] - anc[0][1] * .80; b.box(q + np.array([.10, .055, -1.02]), (.21, .11, .30), mat=2, bev=.012); b.lathe([(0, .02), (.062, .018), (.068, 0), (.068, -.03)], (0, 0, 0), 20, 3) if False else None; b.obj('village_wirearms', [L['steel'], L['porc'], L['pvcw'], L['glass']])
    # 참새
    t = M.T('village_sparrow'); p = t.objco(); z = t.xyz(p)[2]; t = t.done(color=t.mix(z.step(-.02, .02), (.34, .29, .22), t.mix(t.noise(p, 90., 3).step(.4, .6), (.13, .065, .032), (.05, .035, .025))), rough=.8); b = C.B(570)
    with b.at(ry=-28): b.blob((0, 0, 0), (.062, .034, .036), 3, .02); b.blob((.055, 0, .028), (.028, .025, .024), 2, .01); b.box((-.085, 0, -.004), (.065, .020, .006), mat=0); b.cyl((.078, 0, .026), (.094, 0, .022), .006, .001, 6, mat=1)
    o = b.obj('village_p_sparrow', [t, L['blk']]); k = np.array([.44, .455, .49, .58, .60]) * (len(perch) - 1); return o, np.stack([np.interp(k, np.arange(len(perch)), perch[:, i]) for i in range(3)], 1)
def truck(x=2.3, y=-12.6):
    """골목에 세워 둔 파란 1톤 트럭(짐칸에 덮개). 앞이 서쪽"""
    L = MT; pn = M.plain('village_truckblue', (.030, .085, .215), .30, coat=.5, spots=.18, dus=.45, wear=((.20, .10, .06), .3)); gl = M.plain('village_truckglass', (.012, .015, .018), .05, coat=1., spots=.05); tp = M.cloth('village_tarp', (.060, .115, .085), weave=.004, rough=.6, fade=.5, bump=.002, dirty=.35); b = C.B(601); z = np.array([(.0, .42), (-.03, .62), (.0, .98), (.10, 1.10), (.42, 1.80), (.55, 1.925), (.75, 1.965), (1.35, 1.965), (1.50, 1.93), (1.56, 1.84), (1.58, .42)])        # 옆모습(x,z)
    n = len(z); w = np.array([.80, .83, .84, .83, .73, .67, .62, .62, .67, .73, .84]); s = np.array([-1, -.94, -.8, .8, .94, 1]); G = np.zeros((n, 6, 3)); G[..., 0] = z[:, :1]; G[..., 1] = s[None] * w[:, None]; G[..., 2] = z[:, 1:] - np.array([.035, .008, 0, 0, .008, .035])[None] * (z[:, 1:] > 1.7)
    with b.at((x, y, 0)):
        b.grid(G, flip=False); [b.add(np.concatenate([np.stack([z[:, 0], np.full(n, sg * 1.) * w, G[:, 0, 2]], 1), [[.9, sg * .80, 1.]]]), np.stack([np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)], 1)[:, ::sg]) for sg in (-1, 1)]
        for sg in (-1, 1): Q = np.array([(.30, 1.15), (.56, 1.74), (.66, 1.80), (1.38, 1.80), (1.38, 1.15)]); V = np.stack([Q[:, 0], sg * (np.interp(Q[:, 1], (1.1, 1.93), (.835, .68)) + .012), Q[:, 1]], 1); b.add(V, [[0, 1, 2, 3][::sg], [0, 3, 4, 4][::sg]], V[:, :2], mat=1); b.cyl((.18, sg * .86, 1.2), (.10, sg * 1.02, 1.3), .012, k=6, mat=2); b.box((.08, sg * 1.04, 1.36), (.05, .16, .30), mat=2, bev=.03)
        V = np.array([(.115, -.74, 1.13), (.115, .74, 1.13), (.41, .66, 1.77), (.41, -.66, 1.77)]) + np.array([-.012, 0, .006]); b.add(V, [[3, 2, 1, 0]], V[:, 1:], mat=1)
        b.box((3.12, 0, .62), (2.90, 1.68, .10), mat=0); [b.box((3.12, sg * .83, .86), (2.90, .03, .38), mat=0, bev=.006) for sg in (-1, 1)]; b.box((4.56, 0, .86), (.03, 1.68, .38), mat=0); b.box((2.9, 0, .42), (3.6, .7, .14), mat=2)
        for wx in (.62, 3.45):
            for sg in (-1, 1): b.cyl((wx, sg * .60, .30), (wx, sg * .79, .30), .30, k=30, mat=2, bev=.12); b.cyl((wx, sg * .785, .30), (wx, sg * .80, .30), .17, k=20, mat=3)
        # 덮개: 활대 위 천이 사이마다 처진다
        X = np.linspace(1.70, 4.60, 130); a = np.linspace(0, np.pi, 31); sg_ = .085 * np.abs(np.sin((X - 1.70) / 2.9 * np.pi * 4)) ** .8; G = np.stack([np.stack([X + .01 * np.sin(a_ * 9), np.sign(np.cos(a_)) * np.abs(np.cos(a_)) ** .42 * (.84 - sg_ * .6), 1.02 + np.abs(np.sin(a_)) ** .55 * (1.12 - sg_)], 1) for a_ in a]); hem = np.clip(1.55 - G[..., 2], 0, 1); G[..., 1] += np.sign(G[..., 1]) * hem * (.05 * np.sin(G[..., 0] * 31 + 3 * C.fbm(G * 2, 2, 5)) + .06 * C.fbm(G * np.array([11., 1, 1.5]), 3, 66)); dg = G @ np.array([[3., 1.2, 0], [2.2, -1.6, 1], [3.4, 1, 2.2]]).T; G = G + .035 * np.stack([0 * dg[..., 0], np.abs(C.fbm(dg * np.array([.6, 3., 2.]), 3, 71)) * np.sign(G[..., 1]), -np.abs(C.fbm(dg * np.array([.6, 3., 2.]), 3, 72))], 2) * 2; G = G + .05 * np.stack([C.fbm(G * np.array([9., 3.2, 3.2]) + i * 7, 4, 60 + i) for i in range(3)], 2); b.grid(G, mat=4, flip=True); f_ = G[:, 0]; b.add(np.concatenate([f_, [[1.70, 0, 1.1]]]), np.stack([np.arange(30), np.arange(1, 31), np.full(30, 31)], 1), mat=4); [b.tube(G[:, i] * np.array([1, 1.012, 1.004]), .006, 5, 5, False) for i in (13, 46, 80, 113)]; b.box((.95, 0, 1.985), (.9, 1.0, .03), mat=0, bev=.012); b.cyl((.62, .60, 1.95), (.40, .64, 2.55), .004, k=5, mat=2); [b.box((1.62, sg * .55, 2.02), (.04, .05, .55), mat=2) for sg in (-1, 1)]; b.box((1.62, 0, 2.27), (.04, 1.2, .045), mat=2)
    b.obj('village_truck', [pn, gl, L['blk'], L['steel'], tp, M.plain('village_ropey', (.42, .33, .05), .8)])
def lane():
    """골목: 시멘트 길, 대문 앞 이음, 이웃집 밭담과 살림"""
    L = MT; t = M.T('village_lane'); p = t.pos(); x, y, z = t.xyz(p); a = t.tex(M.ph('concrete_floor_damaged_01', 'diff'), t.map(p, 1. / 1.9, 8.)); a2 = t.tex(M.ph('concrete_floor_worn_001', 'diff'), t.map(p, 1. / 2.7, 31.)); h = t.tex(M.ph('concrete_floor_damaged_01', 'disp'), t.map(p, 1. / 1.9, 8.), True); n = t.noise(p, .8, 6, .65); c = t.mix(n.step(.35, .65), t.hsv(a, .5, .5, .95), t.hsv(a2, .5, .5, .95)); w = y + (t.noise(p, .9, 4) - .5) * .5; tr = (w + 11.75).max((w + 11.75) * -1.).step(.42, .1).max((w + 13.0).max((w + 13.0) * -1.).step(.40, .1)); c = t.mix(tr * .35, c, t.mul(c, (.62, .60, .57))); e = (w.step(-13.15, -13.65)).max(w.step(-11.75, -11.45) * .7) * t.noise(p, 4., 6, .7).step(.25, .6); c = t.mix(e * .85, c, t.mix(t.noise(p, 30., 4), (.085, .062, .042), (.17, .13, .09))); ck = t.voro(t.n('ShaderNodeVectorMath', {0: p, 1: t.n('ShaderNodeVectorMath', {0: t.noise(p, 1.3, 5, .7, out=1), 1: (.7,) * 3}, operation='MULTIPLY')}, operation='ADD'), .42, 'DISTANCE_TO_EDGE').step(.010, .003); sl = t.math('ABSOLUTE', t.math('FRACT', x / 4.1 + (t.noise(p, 2., 3) - .5) * .008) - .5).step(.4985, .4995); ck = ck.max(sl); c = t.mix(ck * .85, c, (.035, .030, .022)); lm = t.done(color=c, rough=.88, spec=.3, bump=[(h, .006), (ck * -1., .004)])
    X = np.linspace(-34, 48, 330); Y = np.concatenate([np.linspace(-11.39, -12.0, 12), np.linspace(-12.1, -13.72, 16), [-13.76, -13.8]]); G, H_ = np.meshgrid(X, Y); gz = np.asarray(P.ground_z(np.clip(G, -8.3, 8.1), np.full_like(G, -11.4)), float) + 0 * G; k = C.smooth(-11.4 - H_, 0, .6) if False else C.smooth(-(H_ + 11.4), 0, .6); Z = gz * (1 - k) + k * (.012 + .012 * C.fbm(np.stack([G, H_, G * 0], -1) * .7, 3, 8)); Z[-2:] -= np.array([[.03], [.10]]); b = C.B(620); b.grid(np.stack([G, H_, Z], 2), np.stack([G, H_], 2), rnd=.5, flip=True)
    for a_, c_ in ((-34, -8.35), (8.15, 48)): b.sheet(a_, c_, -11.42, -10.3, .004, .4)
    b.obj('village_lane', [lm]); b = C.B(621); r = np.random.default_rng(62)
    # 뒷벽 밑 살림: 가스통, 고무통, 양파망, 장작, 낡은 화분, 블록
    lpg(b, -2.95, -15.55, .02, 0); lpg(b, -3.34, -15.52, .02, 0, 1.12); b.tube([(-2.95, -15.55, 1.10), (-2.8, -15.75, 1.28), (-2.75, -15.92, 1.5)], .010, 6, 2); q = [(0, 0), (.24, 0), (.31, .46), (.325, .47), (.325, .50), (.30, .50), (.295, .46), (.23, .05), (0, .05)]; b.lathe(q, (-1.15, -15.42, .02), 36, 3); b.lathe([(0, 0), (.13, 0), (.17, .22), (.185, .23), (.16, .23), (.12, .05), (0, .05)], (-.62, -15.3, .02), 24, 4)
    for i in range(26): b.cyl((-6.3 + r.normal() * .03 + (i % 7) * .16, -15.95, .10 + (i // 7) * .13), (-6.3 + r.normal() * .03 + (i % 7) * .16, -15.40 + r.normal() * .04, .10 + (i // 7) * .13), r.uniform(.045, .07), k=10, mat=5, wob=.08)
    [b.box((-.15 + r.normal() * .05 + (i % 2) * .42, -15.55 + r.normal() * .03, .10 + (i // 2) * .19), (.39, .15, .19), C.rot(0, 0, r.normal() * 6), mat=6, bev=.006) for i in range(5)]; b.box((-1.9, -14.45, .05), (1.9, .10, .14), C.rot(0, 0, 1.5), mat=6, bev=.01); b.box((-3.75, -14.40, .05), (1.7, .10, .14), C.rot(0, 0, -1.), mat=6, bev=.01); b.cyl((-1.62, -15.95, 1.35), (-1.58, -15.55, .02), .012, k=8, mat=5); b.obj('village_backyard', [L['gas'], L['steel'], M.plain('village_hose', (.30, .10, .04), .6), M.plastic('village_redtub', (.32, .045, .030), .4), M.plastic('village_pail', (.05, .16, .30), .4), M.pbr('village_log', 'bark_brown_02', .5, val=.9), L['conc']])
def cart(x=-3.45, y=-12.95):
    """경운기: 앞머리와 짐칸. 대문 틈으로는 짐칸 뒤만 보인다"""
    L = MT; bl = M.plain('village_cartblue', (.035, .105, .19), .55, wear=((.21, .10, .055), 1.), spots=.4, dus=.5); rd = M.plain('village_cartred', (.27, .035, .025), .5, wear=((.20, .10, .06), .8), spots=.3, dus=.4); b = C.B(640)
    with b.at((x, y, 0), rz=2.):
        for i in range(4): b.box((0, -.42 + i * .28, .66), (1.9, .272, .03), mat=2, bev=.003)
        for sg in (-1, 1): b.box((0, sg * .58, .83), (1.92, .03, .30), mat=0, bev=.005); [b.box((q, sg * .605, .82), (.045, .03, .36), mat=0, bev=.004) for q in (-.85, -.28, .28, .85)]
        b.box((.965, 0, .83), (.03, 1.16, .30), mat=0, bev=.005); b.box((-.965, 0, .83), (.03, 1.16, .30), mat=0, bev=.005); [b.box((.985, q, .82), (.02, .045, .36), mat=0) for q in (-.4, 0, .4)]
        for sg in (-1, 1):
            b.cyl((.1, sg * .60, .31), (.1, sg * .76, .31), .31, k=36, mat=3, bev=.14); b.cyl((.1, sg * .755, .31), (.1, sg * .775, .31), .165, k=24, mat=1); a = np.linspace(0, 2 * np.pi, 23)[:-1]; [b.box((.1 + math.cos(q) * .312, sg * (.64 + .06 * (i % 2)), .31 + math.sin(q) * .312), (.03, .10, .035), C.rot(0, -math.degrees(q), 0), mat=3, bev=.004) for i, q in enumerate(a)]
        b.beam((-.9, 0, .55), (-1.75, 0, .45), .07, .07, mat=0); b.box((-.45, 0, .55), (1.0, .08, .08), mat=0)
        b.box((-2.75, 0, .62), (.72, .44, .46), mat=1, bev=.04); b.box((-2.95, -.02, .92), (.36, .34, .20), mat=1, bev=.05); b.cyl((-2.35, .27, .55), (-2.35, .33, .55), .20, k=26, mat=0); b.box((-2.55, .30, .60), (.75, .05, .34), mat=0, bev=.06); b.tube([(-2.9, .05, 1.0), (-2.9, .05, 1.28), (-2.86, .05, 1.34)], .022, 8, 4)
        for sg in (-1, 1): b.tube([(-2.35, sg * .13, .75), (-1.95, sg * .24, .98), (-1.45, sg * .36, 1.08), (-1.15, sg * .37, 1.05)], .016, 8, 4); b.tube([(-1.38, sg * .365, 1.07), (-1.12, sg * .37, 1.05)], .021, 8, 3); b.cyl((-2.55, sg * .30, .29), (-2.55, sg * .47, .29), .29, k=30, mat=3, bev=.14); [b.box((-2.55 + math.cos(q) * .30, sg * .39, .29 + math.sin(q) * .30), (.035, .16, .04), C.rot(0, -math.degrees(q), 0), mat=3) for q in np.linspace(0, 6.28, 16)[:-1]]
        r = np.random.default_rng(64); [b.blob((r.uniform(-.7, .75), r.uniform(-.42, .42), .80 + r.uniform(0, .13)), (.20, .13, .10), 3, .16, 1.6, mat=5, R=C.rot(r.normal() * 12, r.normal() * 12, r.random() * 180)) for _ in range(12)]
    b.obj('village_cart', [bl, rd, L['wood'], L['blk'], L['steel'], M.cloth('village_sack', (.36, .34, .29), weave=.004, bump=.002, dirty=.4)])
def shed():
    """서쪽 담 너머 함석 헛간과 시든 밭"""
    L = MT; cx, cy = -14.6, -5.0; b = C.B(660); f = lambda u, s: .010 * np.sign(np.sin(u * 2 * np.pi / .19)) * np.minimum(1, np.abs(np.sin(u * 2 * np.pi / .19)) * 2.5) + .010 * np.sin(u * .9) ; W, D, h1, h2 = 6.2, 4.2, 2.35, 3.0; rs = math.hypot(D, h2 - h1)
    slope(b, (cx + D / 2 + .3, cy - W / 2 - .2, h1), (0, 1, 0), (-D, 0, h2 - h1), W + .4, rs + .3, f, .19 / 8, .5, lambda u, s: s > -1); slope(b, (cx + D / 2, cy - W / 2, 0), (0, 1, 0), (0, 0, 1), W, h1, f, .19 / 8, .5, lambda u, s: ~((u > 3.3) & (u < 5.0) & (s < 2.0)), 1); slope(b, (cx - D / 2, cy - W / 2, 0), (1, 0, 0), (0, 0, 1), D, h2, f, .19 / 8, .5, lambda u, s: s < h2 - .09 - (h2 - h1) * u / D, 1); slope(b, (cx + D / 2, cy + W / 2, 0), (-1, 0, 0), (0, 0, 1), D, h2, f, .19 / 8, .5, lambda u, s: s < h1 - .04 + (h2 - h1) * u / D, 1); b.box((cx + .3, cy + 1.1, 1.0), (.05, 2.4, 2.2), mat=2); b.box((cx + D / 2 + .33, cy, h1 - .06), (.05, W + .4, .12), mat=3); r = np.random.default_rng(66); [b.box((cx + r.uniform(-1.2, 1.8), cy + r.uniform(-2.8, 2.8), h1 + .28 + .155 * (2.3 - 0) * .5), (.39, .15, .19), C.rot(0, 8, r.random() * 180), mat=4, bev=.01) for _ in range(0)]
    b.obj('village_shed', [m_roof('village_roofshed', (.23, .24, .235), (.33, .335, .32), (.24, .125, .07), .19, .55, .1, .6), M.pbr('village_tin', 'worn_corrugated_iron', 1.6, 'uv', sat=.8, val=.75), L['dark'], L['wood'], L['conc']])
def built():
    common(); house1(); house2(); house3(); house4(); bales(); hamlet(); sway(); truck(); lane(); cart(); shed(); o, q = wires(); C.hide(o); C.scatter('village_sparrows', [o], q + np.array([0, 0, .043]), np.array([[0, 0, 80], [0, 0, 105], [0, 0, 250], [0, 0, 60], [0, 0, 95.]]), 1.)
# ================================================================ 끝
def build():
    global PL
    SWAY.clear(); PL = dict(np.load(f'{C.OWN}/village/plants.npz')); PL.update(np.load(f'{C.OWN}/village/plants2.npz')); mesh_land(); field(); pr = woods(); mountains(pr); bamboo(); pines(); gardens(); built()
