"""mod_room.py — 안방 속. 서쪽 벽(가족사진·달력·시계·문갑·텔레비전)이 주인공, 바닥은 노란 비닐 장판."""
import bpy, math, json, os
import numpy as np
from mathutils import Matrix
from lib import core as C, mats as M, light
from plan import *
X0, X1, Y0, Y1 = ROOM; ZF = Z_ROOM; YS = Y0 + .026          # 남쪽 벽지 겉면(집 바깥벽이 y 1.17까지 온다)
TX = C.OWN + '/room/'; N3 = lambda *a: C.fbm(np.stack(np.broadcast_arrays(*[np.asarray(q, float) for q in a]), -1), 3)
W_ = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)      # 서쪽 벽: 오른쪽=+y, 위=+z, 앞=+x
S_ = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)     # 남쪽 벽: 오른쪽=-x, 위=+z, 앞=+y
N_ = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)     # 북쪽을 보고: 오른쪽=+x, 위=+z, 앞=-y
def mat4(p, R, roll=0, lean=0, yaw=0): Q = np.eye(4); Q[:3, :3] = R @ C.rot(0, 0, roll) @ C.rot(0, yaw, 0) @ C.rot(lean, 0, 0); Q[:3, 3] = p; return Q
def on(b, p, R, roll=0, lean=0, yaw=0): return C.B._At(b, mat4(p, R, roll, lean, yaw))
def curve(P, n=8):
    """점들을 부드럽게 잇는다"""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); t = np.linspace(0, 1, n, endpoint=False)[:, None]; o = []
    for i in range(1, len(Q) - 2): a, b, c, d = Q[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(o + [P[-1:]])
def cord(b, P, r=.0028, mat=0, n=8, k=8): return b.tube(curve(P, n), r, k, mat, True)
AT = {}
def pic(b, sheet, name, w, h, z=0., mat=0, crop=(0, 0, 1, 1), n=2, fn=None):
    """모음 그림의 한 칸을 붙인 판(왼쪽 아래가 -w/2,-h/2)"""
    if sheet not in AT: AT[sheet] = json.load(open(f'{TX}{sheet}.json'))
    x, y, a, c = AT[sheet][name]; g = np.linspace(0, 1, n); U, V = np.meshgrid(g, g); P = np.stack([(U - .5) * w, (V - .5) * h, np.full_like(U, z)], 2); P = P if fn is None else fn(P); uv = np.stack([x + a * (crop[0] + U * (crop[2] - crop[0])), y + c * (crop[1] + V * (crop[3] - crop[1]))], 2); return b.grid(P, uv, mat)
# ================================================================ 재질
def m_wall(name, mask, ax, a0, a1, z0=.75, z1=3.05, patch=False):
    t = M.T(name); p = t.pos(); q = t.xyz(p); a = q[ax]; z = q[2]; c = t.tex(TX + 'paper_c.png', t.map(t.uv(), (1 / .5, 1 / .75, 1.))); c = t.mul(c, (.755, .79, .86))
    if patch: c = t.tex(TX + 'paper_c.png', t.map(t.uv(), (1 / .84, 1 / 1.26, 1.), 0., (.31, .17, 0))); c = t.mul(t.hsv(c, .47, .85, 1.), (.80, .765, .69))
    if mask: r, y, b = t.xyz(t.tex(TX + mask, t.vec((a - a0) * (1 / (a1 - a0)), (z - z0) * (1 / (z1 - z0)), 0.), True, ext='EXTEND'))
    else: n = t.noise(p, 1.6, 6, .62); r, y, b = n.step(.55, .9) * .25, n * .3 + .45, n
    c = t.mix(y.step(.50, .24) * .6, c, t.hsv(c, .5, 1.5, 1.05)); c = t.mix(y.step(.50, 1.02) * .78, c, t.mul(c, (.79, .73, .60))); c = t.mix(r.clamp() * .92, c, t.mul(c, (.24, .19, .14))); f = t.noise(p, 420., 3, .6); rib = t.math('SINE', a * (2 * math.pi / .0062))
    return t.done(color=c, rough=t.math('ADD', (t.noise(p, 6., 4) - .5) * .22, .66, clamp=True), bump=[(b, .0065), (t.noise(p, 9., 4, .5), .0035), (f * .7 + rib * .10, .00022)], spec=.32)
def m_floor():
    t = M.T('room_jangpan'); u = t.uv(); p = t.pos(); x, y, _ = t.xyz(p); k = t.attr('rnd'); v = t.n('ShaderNodeVectorMath', {0: t.map(u, 1 / 1.32), 1: t.vec(k * 3.137, k * 1.713, 0.)}, operation='ADD'); g = 'old_linoleum_flooring_01'; c = t.tex(M.ph(g, 'diff'), v); h = t.tex(M.ph(g, 'disp'), v, True); ro = t.tex(M.ph(g, 'rough'), v, True)
    w, d, s = t.xyz(t.tex(TX + 'floor_m.png', t.vec((x + 3.25) * (1 / 3.5), (y - 1.10) * (1 / 2.9), 0.), True, ext='EXTEND')); d = d * t.rng(t.math('ABSOLUTE', y - 2.12), .004, .010, .45, 1.); c = t.hsv(c, .511, .70, .56); c = t.mix(w * .72, c, t.mul((.33, .25, .15), t.gray(t.noise(p, 9., 5, .6) * .5 + .72))); c = t.mix(t.noise(p, 1.2, 5, .6).step(.42, .75) * .35, c, t.mul(c, (.84, .74, .58))); c = t.mix(d.clamp() * .85, c, t.mul(c, (.40, .25, .12))); e = t.noise(t.map(p, (1., 1., 1.)), 2.4, 5, .6)
    r = (s * .27 + .065 + w * .12 + (ro - .5) * .10 + (t.noise(p, 34., 4, .6) - .5) * .12 + d * .16).clamp(); return t.done(color=c, rough=r, bump=[(e, .006), (t.noise(p, 11., 3, .5), .0010), (h, .0007), (t.noise(p, 260., 2), .00006)], spec=.55)
def m_ceil():
    t = M.T('room_ceil'); p = t.pos(); x, y, z = t.xyz(p); c = t.mul((.575, .59, .585), t.ramp(t.noise(p, 1.1, 6, .6), (.3, .86), (.7, 1.))); v = t.voro(t.map(p, 1.), 75., 'SMOOTH_F1'); e = t.noise(t.map(p, 1.), 38., 2, .5, 1.2).step(.44, .56); c = t.mul(c, t.gray(e * .05 + .95)); w = t.noise(p, 1.4, 6, .6, .4); c = t.mix(w.step(.60, .66) * w.step(.74, .665) * .40, c, (.34, .22, .10)); c = t.mix(w.step(.62, .72) * .30, c, (.42, .32, .18)); sm = t.math('SINE', (x + .9) * (math.pi / .9)); c = t.mul(c, t.gray(t.math('ABSOLUTE', sm).step(.0, .012) * .16 + .84)); return t.done(color=c, rough=.75, bump=[(e * .5 + v * .5, .0010), (t.noise(p, 3., 4), .012)], spec=.25)
def m_sheet(name, sheet, rough=.55, val=1., bump=.0004, coat=0., spec=.4):
    t = M.T(name); c = t.tex(f'{TX}{sheet}_c.png', t.uv(), ext='EXTEND'); p = t.pos(); c = t.mul(c, (val,) * 3) if val != 1. else c; n = t.noise(p, 8., 5, .6); return t.done(color=c, rough=t.math('ADD', (n - .5) * .2, rough, clamp=True), bump=(t.noise(p, 22., 4), bump), coat=coat, spec=spec)
def m_pglass():
    """액자 유리: 고른 먼지 막은 아주 옅게, 문 쪽(왼쪽) 귀퉁이에만 빛이 비스듬히 걸친다. UV는 0~1"""
    t = M.T('room_pglass'); u, v, _ = t.xyz(t.uv()); p = t.pos(); k = t.attr('rnd'); b = t.bump(t.noise(p, 2.5, 2), .00022); g = t.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': .03, 'Normal': b}); a = t.n('ShaderNodeBsdfTransparent', {0: (.95, .97, .95)}); fr = t.n('ShaderNodeFresnel', {'IOR': 1.5, 'Normal': b}); s = t.n('ShaderNodeMixShader', {0: fr * 1.1, 1: a, 2: g})
    q = u * .9 + (v * -1. + 1.) * (k * .5 + .35); w = t.rng(q, .06 + 0., .44, 1., 0.) * (t.noise(p, 1.7, 3) * .5 + .72); w2 = t.rng(q, .50, .52, 0., 1.) * t.rng(q, .60, .63, 1., 0.); d = t.noise(p, 3.1, 7, .7).step(.46, .88) * .045 + w * .15 + w2 * .035 + t.noise(p, 260., 2).step(.70, .78) * .10
    return t.end(t.n('ShaderNodeMixShader', {0: d, 1: s, 2: t.n('ShaderNodeBsdfDiffuse', {0: (.60, .60, .58)})}))
def m_wood(name, tex, size, tint=None, val=1., sat=1., gloss=.35, wear=None, dus=.25, coat=.35):
    """옻칠·니스 먹인 가구 나무"""
    return M.pbr(name, tex, size, rough=(gloss * .6, gloss + .25), tint=tint, val=val, sat=sat, bump=.0006, spots=.16, var=.10, wear=wear, dus=dus, coat=coat, two=False, spec=.45)
def m_screen():
    t = M.T('room_tv'); p = t.pos(); n = t.noise(p, 5., 6, .68); s = t.noise(t.map(p, (3., 3., 26.), (18., 0, 0)), 2.2, 4, .6); d = (n.step(.42, .85) * .60 + s.step(.50, .80) * .22); c = t.mix(d * .050, (.0045, .0048, .0058), (.40, .37, .32)); return t.done(color=c, rough=(d * .12 + .045).clamp(), spec=.62, bump=(t.noise(p, 1.7, 2), .0007))
def m_oldred(name, c):
    """오래 쓴 빨간 플라스틱: 화면에서 보일 만큼 굵은 손때(4~15mm), 윗면 먼지, 닳아 허연 모서리, 긁힌 자국, 바랜 자리"""
    t = M.T(name); p = t.pos(); e = t.attr('edge'); n = t.noise(p, 11., 5, .6); m_ = t.noise(p, 62., 5, .68, .4); f = t.noise(p, 210., 4, .7); z = t.xyz(t.nrm())[2]; k = t.mix(n.step(.35, .72) * .55, c, tuple(x * .72 + .016 for x in c)); g = m_.step(.50, .68); k = t.mix(g * .62, k, t.mul(k, (.36, .32, .30))); s1 = t.noise(t.map(p, (20., 160., 60.), (20, 35, 10)), 2., 3, .6).step(.66, .69); s2 = t.noise(t.map(p, (150., 26., 70.), (-15, 20, 40)), 2., 3, .6).step(.68, .71); s = s1.max(s2) * n.step(.36, .60); k = t.mix(s * .55, k, (.46, .23, .19)); k = t.mix((e * (f * 1.5 - .15)).clamp() * .42, k, (.42, .13, .105)); d = z.step(.20, .92) * (m_.step(.30, .72) * .22 + f.step(.40, .7) * .10 + .03); k = t.mix(d, k, (.30, .265, .225)); return t.done(color=k, rough=(d * .8 + g * .28 + n * .10 + .22).clamp(), bump=[(m_, .0005), (s, .0004), (f, .00016)], spec=.45)
def m_gyul():
    t = M.T('room_gyul'); p = t.objco(); n = t.noise(p, 14., 5, .6); q = t.noise(p, 420., 2); c = t.mix(n.step(.3, .75), (.56, .175, .012), (.62, .265, .022)); c = t.mix(t.noise(p, 45., 4).step(.62, .78) * .5, c, (.40, .22, .05)); return t.done(color=c, rough=(n * .2 + .30).clamp(), bump=[(q, .0005), (n, .0009)], spec=.45, sss=.10, sscale=.004)
def m_crnews():
    t = M.T('room_crnews'); c = t.tex(f'{TX}crnews_c.png', t.uv()); n = t.noise(t.pos(), 26., 4, .6); c = t.mul(t.hsv(c, .5, .8, .92), t.gray(n * .35 + .78)); sh = t.bsdf(color=c, rough=.85, bump=(t.noise(t.pos(), 60., 4), .0012), spec=.2); return t.end(t.lucent(sh, c, .18))
def m_lace():
    t = M.T('room_lace'); v = t.uv(); x = t.tex(TX + 'lace2_c.png', v); a = M.K(t, x.s.node.outputs[1]); p = t.pos(); n = t.noise(p, 11., 5, .6); c = t.mul(x, t.mix(n.step(.35, .75), (.78, .75, .67), (.62, .57, .47))); return t.end(t.lucent(t.bsdf(color=c, rough=.95, alpha=a, spec=.12, bump=[(a, .0011), (t.noise(p, 700., 2), .0004)]), c, .0))
def m_gawood():
    """붉은 갈색 무늬목에 니스. 면 끝까지 같은 색이고, 닳음은 손잡이 둘레·발 닿는 아래 턱·윗판 귀퉁이에만"""
    t = M.T('room_gawood'); u = t.uv(); p = t.pos(); x, y, z = t.xyz(p); r = t.attr('rnd'); q = t.vec(r * 13.7, r * 7.9, 0.); at = lambda s: t.n('ShaderNodeVectorMath', {0: t.map(u, 1 / s), 1: q}, operation='ADD'); a = t.tex(M.ph('plywood', 'diff'), at(.85)); b = t.tex(M.ph('wood_table_worn', 'diff'), at(1.3)); n = t.noise(p, 7., 5, .6); s = t.noise(p, 60., 4, .6)
    k = t.mix(.42, t.mul(a, (.345, .165, .078)), t.hsv(b, .497, .95, .37)); k = t.mul(k, t.gray(t.rng(r, 0., 1., .86, 1.08, False) * (n * .30 + .85)))
    hit = None                                                     # 손잡이 둘레 3cm: 손때로 어둡고 니스가 흐려졌다
    for ky, kz in KNOBS: d = t.math('SQRT', (y - ky) * (y - ky) * .55 + (z - kz) * (z - kz) * 1.2); h_ = t.rng(d + (s - .5) * .014, .010, .034, 1., 0.); hit = h_ if hit is None else hit.max(h_)
    k = t.mix(hit * .55, k, (.050, .026, .015)); foot = t.rng(z, ZF + .070, ZF + .088, 1., 0.) * t.rng(t.math('ABSOLUTE', y - 2.66), .06, .22, 1., 0.) * t.noise(t.map(p, (4., 11., 90.)), 1., 5, .65).step(.46, .62); k = t.mix(foot * .13, k, (.20, .115, .065)); cor = None
    for cy, w in ((CY[0] - .012, .013), (CY[1] + .012, .010)): d = t.math('SQRT', (x - (X0 + .396)) * (x - (X0 + .396)) + (y - cy) * (y - cy)); h_ = t.rng(d + (s - .5) * .012 + (z - CZ) * -.25, w * .6, w * 1.3, 1., 0.); cor = h_ if cor is None else cor.max(h_)
    k = t.mix(cor * .85, k, (.29, .175, .095)); sc = t.noise(t.map(u, (3., 260., 1.), 4.), 1., 3, .6).step(.70, .74) * n.step(.45, .65); k = t.mix(sc * .22, k, (.22, .13, .085)); k = M.dust(t, k, .22)
    return t.done(color=k, rough=(.30 + (n - .5) * .10 + hit * .16 + foot * .15 + cor * .3 + sc * .1).clamp(), coat=.30, crough=.16, spec=.42, bump=[(M.K(t, t.n('ShaderNodeRGBToBW', {0: a}).s), .00035), (cor * -1. - foot * .1, .0010), (t.noise(p, 3., 2), .0012)])
def m_label():
    """둥근 통에 감은 상표 종이(label_c.png)"""
    t = M.T('room_label'); c = t.tex(TX + 'label_c.png', t.uv(), ext='EXTEND'); a = M.K(t, c.s.node.outputs[1]); n = t.noise(t.pos(), 30., 5, .6); return t.done(color=t.mul(c, t.gray(n * .24 + .74)), rough=(n * .3 + .30).clamp(), spec=.4, alpha=a, bump=(t.noise(t.pos(), 90., 3), .0002))
def m_card(name, ink=False):
    """골판지: 3.7mm 골이 세로로 비치고 네 면이 같은 색. ink면 그 위에 바로 찍은 글자(같은 바탕에 잉크만 얹힌다)"""
    t = M.T(name); p = t.objco(); n = t.noise(p, 5., 5, .6); f = t.noise(t.map(p, (90., 90., 26.)), 4., 4, .7); g = t.noise(p, 900., 2); k = t.mul((.245, .150, .072), t.gray((n * .16 + .92) * (f * .20 + .90))); w_ = t.noise(p, 3.4, 6, .62, .5); k = t.mix(w_.step(.56, .60) * w_.step(.72, .61) * .35, k, t.mul(k, (.62, .54, .44))); k = M.grime(t, k, ZF, ZF + .07, (.16, .12, .08), .7, 9.)
    if not ink: u, v, _ = t.xyz(t.uv()); r = t.math('SINE', u * (2 * math.pi / .0037)); e = t.attr('edge'); k = t.mul(k, t.gray(r * .013 + .985)); k = t.mix((e - .35).clamp() * f.step(.35, .7) * .35, k, (.42, .31, .19)); return t.done(color=k, rough=.88, spec=.2, bump=[(r, .00007), (n, .0016), (g, .0001)])
    c = t.tex(TX + 'label_c.png', t.uv(), ext='EXTEND'); a = M.K(t, c.s.node.outputs[1]); return t.done(color=t.mul(c, t.gray(f * .30 + .74)), rough=.80, spec=.25, alpha=a * .92, bump=(n, .0016))
def m_petal(name, c):
    """바랜 천 꽃잎: 속은 짙고 가장자리는 허옇게 해지고 갈색 때, 윗면에 먼지"""
    t = M.T(name); p = t.pos(); e = t.attr('edge'); r = t.attr('rnd'); n = t.noise(p, 120., 5, .65); g = t.noise(p, 42., 4, .6); x, y, _ = t.xyz(t.map(t.uv(), 1 / .0011)); w = t.math('SINE', x * 6.283) * t.math('SINE', y * 6.283); k = t.mul(c, t.gray(t.rng(r, 0., 1., .70, 1.12, False) * (n * .5 + .75))); k = t.mix((e * -1.).clamp() * .8, k, t.mul(k, (.42, .34, .36))); k = t.mix((e.clamp() * (n * 1.3 + .1)).clamp() * .60, k, tuple(q * .45 + .26 for q in c)); k = t.mix(g.step(.52, .72) * .38, k, t.mul(k, (.60, .50, .38))); z = t.xyz(t.nrm())[2]; k = t.mix(z.step(.15, .9) * (n * .5 + .35) * .62, k, (.36, .33, .285)); return t.end(t.lucent(t.bsdf(color=k, rough=.92, spec=.12, sheen=.1, bump=[(w, .0002), (n, .0009)]), k, .12))
def m_amber():
    """갈색 약병: 속에 남은 물약 높이가 비친다(색으로만)"""
    t = M.T('room_amberb'); x, y, z = t.xyz(t.pos()); z = z - (CZ + .002); n = t.noise(t.pos(), 40., 4, .6); f = t.rng(z, .0345, .0360, 0., 1.); ln = t.rng(z, .0335, .0350, 0., 1.) * t.rng(z, .0352, .0366, 1., 0.); k = t.mix(f, (.055, .0165, .0045), (.215, .088, .022)); k = t.mix(ln * .7, k, (.36, .19, .07)); return t.done(color=t.mul(k, t.gray(n * .3 + .82)), rough=.10, coat=.5, crough=.04, spec=.6, bump=(n, .0002), sss=.15, sscale=.004)
def m_jagae():
    t = M.T('room_jagae'); x = t.tex(TX + 'jagae_c.png', t.uv(), ext='EXTEND'); a = M.K(t, x.s.node.outputs[1]); p = t.pos(); n = t.noise(p, 5., 6, .65); fr = t.n('ShaderNodeLayerWeight', {0: .4}, 1); c = t.hsv(x, fr * .25 + .42, .9, .80); c = M.dust(t, t.mix(n.step(.5, .85) * .10, c, (.30, .27, .22)), .5); return t.done(color=c, rough=(n * .18 + .04 + a * .08).clamp(), bump=[(n, .0004), (a, .0002)], coat=.4, spec=.55)
def m_cloth(name, pic, wh, quilt=None, fade=.18, dirty=.12, sheen=.25):
    return M.cloth(name, pic='room/' + pic, wh=wh, weave=.0012, sheen=sheen, fade=fade, bump=.0005, dirty=dirty)
def m_fabric(name, pic, wh, hue, sat, val):
    """무늬 그림의 빛깔만 돌려 쓰는 천"""
    t = M.T(name); u = t.uv(); p = t.pos(); c = t.hsv(t.tex(TX + pic, t.map(u, (1 / wh[0], 1 / wh[1], 1.))), hue, sat, val); n = t.noise(u, 9., 6, .65); c = t.mix(n.step(.4, .8) * .30, c, (.36, .35, .33)); x, y, _ = t.xyz(t.map(u, 1 / .0012)); w = t.math('SINE', x * 6.283) * t.math('SINE', y * 6.283); return t.done(color=c, rough=.92, sheen=.25, spec=.15, bump=[(w, .0003), (n, .0012)])
def mats():
    P = M.plain; m = {}
    m['wood'] = m_gawood(); m['wood2'] = m_wood('room_frwood', 'plywood', .5, (.98, .76, .55), .78, 1.12, .34, ((.50, .34, .18), .5)); m['wood3'] = m_wood('room_dkwood', 'wood_table_worn', .6, (.60, .52, .40), .75, .75, .28, ((.24, .13, .07), .5)); m['ply'] = M.pbr('room_ply', 'plywood', .9, rough=(.6, .95), tint=(.80, .66, .50), val=.62, sat=1.1, bump=.0008, spots=.3, grim=(2.7, 2.5, (.2, .15, .1), .5), two=False); m['stick'] = m_wood('room_bamboo', 'plywood', .4, (1.05, .86, .55), 1., 1.2, .4, None, .1)
    m['gold'] = P('room_gold', (.40, .26, .095), .42, metal=.75, spots=.25, bump=.0010, wear=((.16, .07, .035), .75, 40., .60), sc=90., dus=.35); m['white'] = P('room_offw', (.60, .575, .50), .38, spots=.10, dus=.35, grim=(ZF, ZF + .3, (.2, .16, .1), .3)); m['ivory'] = P('room_ivory', (.56, .49, .36), .40, spots=.18, wear=((.30, .22, .13), .4)); m['black'] = P('room_black', (.022, .022, .024), .40, dus=.45, spots=.2); m['gloss'] = P('room_piano', (.014, .014, .015), .14, dus=.35, coat=.3); m['cable'] = P('room_cable', (.03, .03, .032), .45, dus=.4); m['wcable'] = P('room_wcable', (.52, .50, .44), .45, dus=.3)
    m['mat'] = P('room_mat', (.60, .57, .49), .85, spots=.16); m['back'] = P('room_kraft', (.24, .15, .08), .9); m['nail'] = P('room_nail', (.28, .25, .22), .42, metal=.9, spots=.4); m['string'] = P('room_string', (.40, .35, .26), .85); m['red'] = M.plastic('room_redp', (.40, .035, .030), .20, .34, .35); m['pink'] = M.plastic('room_pinkp', (.52, .20, .22), .3, .4, .4); m['green'] = M.plastic('room_greenp', (.06, .24, .13), .3, .45); m['blue'] = M.plastic('room_bluep', (.08, .17, .34), .3, .42); m['steel'] = M.metal('room_steel', (.55, .54, .52), .3)
    m['glass'] = M.glass('room_glass', .20, wavy=.00022); m['cab'] = M.glass('room_cabglass', .08, (.80, .86, .84), .0009); m['pglass'] = m_pglass(); m['photo'] = m_sheet('room_photo', 'photo', .42, 1.55); m['print'] = m_sheet('room_print', 'print', .60, .82); m['crnews'] = m_crnews(); m['screen'] = m_screen(); m['lace'] = m_lace(); m['label'] = m_label(); m['ink'] = m_card('room_ink', True); m['card2'] = m_card('room_card2'); m['ambr'] = m_amber(); m['pill'] = P('room_pill', (.62, .55, .40), .4, var=.5); m['bagw'] = P('room_bagw', (.60, .59, .54), .8, spots=.12, bump=.0010); m['jagae'] = m_jagae(); m['lacq'] = P('room_lacq', (.012, .009, .008), .16, spots=.3, dus=.5, coat=.4)
    m['bojagi'] = m_fabric('room_bojagi', 'ibul_c.png', (.26, .26), .5, .62, 1.25); m['ivoryc'] = M.cloth('room_ivoryc', (.44, .42, .36), fade=.3, dirty=.3); m['cordu'] = M.cloth('room_cordu', (.090, .105, .075), weave=.0050, bump=.0018, fade=.25, dirty=.25, sheen=.12); m['velv'] = P('room_velvet', (.075, .012, .016), .9, sheen=.5, spots=.3, dus=.3); m['paper'] = P('room_paper', (.62, .60, .54), .8, spots=.10); m['tissue'] = P('room_tissue', (.70, .69, .66), .95, bump=.0012, sc=130.); m['card'] = P('room_card', (.33, .22, .12), .85, spots=.2, bump=.0008); m['news'] = P('room_news', (.33, .315, .28), .85, spots=.15); m['leaf'] = P('room_leaf', (.052, .108, .045), .62, var=.35, dus=.45, sc=300.); PC = lambda n, c, v: m_petal(n, c); m['petal'] = PC('room_petal', (.40, .125, .165), .3); m['petal2'] = PC('room_petal2', (.52, .38, .15), .2); m['petal3'] = PC('room_petal3', (.27, .17, .35), .2); m['petal4'] = PC('room_petal4', (.57, .50, .46), .2); m['stem'] = P('room_stem', (.10, .16, .06), .6, dus=.3); m['china'] = P('room_china', (.60, .62, .62), .16, spots=.08, dus=.25)
    m['ibul'] = m_cloth('room_ibul', 'ibul_c.png', (.62, .62), sheen=.45); m['vest'] = m_cloth('room_vest', 'vest_c.png', (.34, .34), dirty=.2); m['ibul2'] = m_cloth('room_ibul2', 'ibul_c.png', (.40, .40), fade=.35, dirty=.25, sheen=.5); m['hat'] = m_fabric('room_hatc', 'vest_c.png', (.30, .30), .30, .55, 1.35); m['maroon'] = M.cloth('room_maroon', (.17, .035, .055), fade=.2); m['cream'] = M.cloth('room_cream', (.56, .50, .40), weave=.003, bump=.0020, sheen=.6, fade=.3, dirty=.2); m['cardi'] = M.cloth('room_cardi', (.21, .145, .045), weave=.0036, bump=.0016, sheen=.4, fade=.25, dirty=.15); m['towel'] = M.cloth('room_towel', (.50, .47, .40), weave=.0024, bump=.0016, sheen=.5, fade=.3, dirty=.2); m['pinkc'] = M.cloth('room_pinkc', (.50, .27, .31), fade=.3, dirty=.1); m['navy'] = M.cloth('room_navy', (.05, .06, .10), fade=.2); m['yo'] = M.cloth('room_yo', (.52, .46, .38), fade=.25, dirty=.15); m['jangp'] = M.cloth('room_eheat', (.26, .16, .10), weave=.004, bump=.0008, fade=.3)
    m['amber'] = P('room_amber', (.20, .07, .015), .2, spots=.1); m['yog'] = P('room_yog', (.58, .44, .30), .4); m['bagp'] = P('room_vinyl', (.46, .47, .46), .34, bump=.0040, sc=26.); m['dust'] = P('room_dust', (.30, .27, .23), .95); m['hair'] = P('room_hair', (.05, .04, .035), .5); m['dead'] = P('room_lampoff', (.60, .59, .54), .35, spots=.12, sss=.05); return m
# ================================================================ 껍데기
def shell(m):
    wm, sm, em = m_wall('room_wallW', 'west_m.png', 1, 1.10, 4.0), m_wall('room_wallS', 'south_m.png', 0, -3.25, .25), m_wall('room_wallN', None, 0, 0, 1); hold = M.plain('room_core', (.35, .27, .18), .95); r = np.random.default_rng(4)
    b = C.B(1); b.box((X0 - .055, 2.55, 1.88), (.09, 3.0, 2.36), bev=.001); b.box((X1 + .055, 2.55, 1.88), (.09, 3.0, 2.36), bev=.001); b.box(((X0 + X1) / 2, Y1 + .055, 1.88), (3.6, .09, 2.36), bev=.001); b.box(((X0 + X1) / 2, 2.55, CEIL + .07), (3.6, 3.0, .10), bev=.001); b.obj('room_core', [hold])
    # 서쪽 벽지: 50cm 폭마다 무늬가 몇 mm 어긋난다. 구석은 뜬 채 둥글게 돌아간다
    def strips(edges, z0, z1, place, name, mat, seed, amp=.0022):
        b = C.B(seed)
        for i, (a, c) in enumerate(zip(edges, edges[1:])):
            n = max(3, int((c - a) / .02)); A, Z = np.meshgrid(np.linspace(a, c, n), np.linspace(z0, z1, max(3, int((z1 - z0) / .025)))); o = amp * 2 * N3(A * 1.6 + seed, Z * 1.6, 0) + .0012 * N3(A * 7, Z * 5, seed); o = np.maximum(o + .0025, .0002) + .0004 * (i % 2); du, dv = r.normal() * .004, r.normal() * .007 + (i % 2) * .375; b.grid(place(A, Z, o), np.stack([(A - a) + du, Z + dv + (A - a) * r.normal() * .006], 2), 0, rnd=i * .13 % 1)
        return b.obj(name, [mat])
    def west(A, Z, o): e = np.exp(-(A - Y0 - .02) / .035) * .020 * (1 + .8 * N3(Z * 4, 0, 3)) + np.exp(-(Y1 - A) / .03) * .012; return np.stack([X0 + o + e, A, Z], 2)
    strips([Y0, 1.52, 2.03, 2.52, 3.03, 3.52, Y1], ZF - .02, CEIL + .03, west, 'room_wall_w', wm, 11)
    south = lambda A, Z, o: np.stack([-A, YS + o + np.exp(-(-A - X0) / .03) * .012 * 0, Z], 2)       # A = -x 로 넣어 겉면이 방 쪽을 보게
    dx0, dx1, dz0, dz1 = DOOR
    for nm, e, z0, z1 in (('a', [-dx0 + .056, 2.70, -X0 + .005], ZF - .02, CEIL + .03), ('b', [-X1 - .01, .36, -dx1 - .056], ZF - .02, CEIL + .03), ('c', [-dx1 - .056, 1.35, 1.85, -dx0 + .056], dz1 + .072, CEIL + .03)): strips(e, z0, z1, south, 'room_wall_s' + nm, sm, 30 + ord(nm))
    # 헌 데를 덮은 다른 도배지: 문갑 왼쪽 아래와 문 옆(실물 01처럼)
    pw = m_wall('room_patchW', 'west_m.png', 1, 1.10, 4.0, patch=True); ps = m_wall('room_patchS', 'south_m.png', 0, -3.25, .25, patch=True); b = C.B(66)
    def patch(place, a0, a1, z0, z1, sd, mt):
        A, Z = np.meshgrid(np.linspace(a0, a1, max(8, int((a1 - a0) / .012))), np.linspace(z0, z1, max(8, int((z1 - z0) / .012)))); e = np.minimum(np.minimum(A - a0, a1 - A), np.minimum(Z - z0, z1 - Z)); A2 = A + .010 * N3(Z * 9, A * 2, sd) * 2 * np.exp(-e / .03); Z2 = Z + .008 * N3(A * 9, Z * 2, sd + 1) * 2 * np.exp(-e / .03); o = .0062 + .0030 * N3(A * 5, Z * 5, sd + 2) + .0045 * np.maximum(N3(A * 6, Z * 6, sd + 4), 0) * 2 * np.exp(-e / .025); b.grid(place(A2, Z2, np.maximum(o, .0042)), np.stack([A2 - a0, Z2], 2), mt, rnd=sd % 1); b.grid(place(A2, Z2, np.where(e < 1e-6, .0005, np.maximum(o, .0042) - .0004)), None, mt)
    patch(lambda A, Z, o: west(A, Z, o), 1.20, 1.985, .835, 1.135, 3.1, 0); patch(lambda A, Z, o: west(A, Z, o), 1.795, 1.945, 2.565, 2.70, 7.3, 0); patch(south, 2.425, 2.88, .835, 1.235, 5.2, 1); patch(south, .60, .775, .835, 1.31, 9.4, 1); b.obj('room_patch', [pw, ps])
    strips([X0, -2.7, -2.2, -1.7, -1.2, -.7, -.2, X1], ZF - .02, CEIL + .03, lambda A, Z, o: np.stack([A, Y1 - o, Z], 2), 'room_wall_n', em, 51); strips([-Y1, -3.45, -2.95, -2.45, -1.95, -1.45, -Y0], ZF - .02, CEIL + .03, lambda A, Z, o: np.stack([X1 - o, -A, Z], 2), 'room_wall_e', em, 61)
    # 천장지: 살짝 처지고, 벽으로 3~5cm 내려와 붙음
    b = C.B(2); cm = m_ceil(); xs, ys = np.linspace(X0, X1, 70), np.linspace(Y1, Y0, 56); X, Y = np.meshgrid(xs, ys); s = np.sin((X - X0) / (X1 - X0) * np.pi) * np.sin((Y - Y0) / (Y1 - Y0) * np.pi); b.grid(np.stack([X, Y, CEIL - .030 * s - .012 * (N3(X * 1.3, Y * 1.3, 1) + .3) * s], 2))
    t = np.linspace(0, 1, 7)
    for nm, L, f in (('w', np.linspace(Y0, Y1, 90), lambda a, o, z: (X0 + o, a, z)), ('s', np.linspace(-X1, -X0, 100), lambda a, o, z: (-a, YS + o, z)), ('n', np.linspace(X0, X1, 40), lambda a, o, z: (a, Y1 - o, z)), ('e', np.linspace(-Y1, -Y0, 40), lambda a, o, z: (X1 - o, -a, z))):
        A, T = np.meshgrid(L, t[::-1]); d = .040 + .016 * N3(A * 2.2, 0, len(nm) + ord(nm[0])) + .004 * N3(A * 14, 0, 5); o = .020 * (1 - T) ** 3 + .0055 + .003 * np.maximum(N3(A * 6, T * 0, 8), 0) * T * 3; b.grid(np.stack(np.broadcast_arrays(*f(A, o, CEIL + .001 - d * T)), 2), rnd=.4)
    b.obj('room_ceiling', [cm])
    # 장판 두 장(y=2.12에서 이음). 물결 1~2mm, 벽 밑은 굽도리로 말려 올라감
    fl = m_floor(); wave = lambda X, Y: .0040 * N3(X * 1.7, Y * 1.7, 2) + .0016 * N3(X * 5, Y * 5, 4)
    seam = lambda X: .00008 + .00017 * C.smooth(N3(X * 2.6, 0, 9) * 2 + .5 * N3(X * 9, 0, 4), -.35, .55)          # 들뜬 높이: 군데군데 붙어 줄이 끊긴다
    for i, (ya, yb) in enumerate(((Y0 + .030, 2.128), (2.12, Y1 - .030))):
        b = C.B(70 + i); lift = (lambda X, Y: wave(X, Y) + seam(X) * np.exp(-np.maximum(2.128 - Y, 0) / .012)) if i == 0 else wave; nx, ny = 140, int((yb - ya) / .014); X, Y = np.meshgrid(np.linspace(X0 + .030, X1 - .03, nx), np.linspace(ya, yb, ny)); Yw = Y + (i == 0) * C.smooth(Y, 2.06, 2.128) * (.0052 * N3(X * 1.9, 0, 6) + .0016 * N3(X * 11, 0, 7)); b.grid(np.stack([X, Yw, ZF + lift(X, Y)], 2), np.stack([X, Y], 2), 0, rnd=.21 + i * .37)
        if i == 0: E = Y[-1:]; Ew = Yw[-1:]; b.grid(np.stack([np.vstack([X[-1:], X[-1:]]), np.vstack([Ew, Ew]), np.vstack([ZF + wave(X[-1:], E) - .0001, ZF + lift(X[-1:], E)])], 2)[::-1], np.stack([np.vstack([X[-1:], X[-1:]]), np.vstack([E - .001, E])], 2)[::-1], 0, rnd=.21)          # 이음매 두께
        def skirt(L, f, uvf, seed):
            a = np.linspace(0, 1, 11); A, T = np.meshgrid(L, a); hh = .036 + .010 * N3(A * 2.3, 0, seed) + .003 * N3(A * 17, 0, seed); s = T * (.030 + hh); th = np.clip(s / .045, 0, 1) * 1.50; q = np.cumsum(np.cos(th), 0) / 11 * (.030 + hh); zz = np.cumsum(np.sin(th), 0) / 11 * (.030 + hh); q -= q[:1]; zz -= zz[:1]; off = np.clip(.028 - q, .0035, 1); off += T ** 3 * .008 * np.maximum(N3(A * 1.9, 0, seed + 3) + .05, 0) * 2; P = f(A, off + .002); b.grid(np.stack([P[0], P[1], ZF + wave(P[0], P[1]) * (1 - T) + zz], 2), uvf(A, s), 0, rnd=.21 + i * .37)
        L = np.linspace(-yb, -ya, 80); skirt(L, lambda A, o: (X0 + o, -A), lambda A, s: np.stack([X0 + .03 - s, -A], 2), 5 + i); L = np.linspace(ya, yb, 50); skirt(L, lambda A, o: (X1 - o, A), lambda A, s: np.stack([X1 - .03 + s, A], 2), 15 + i); L = np.linspace(X0 + .03, X1 - .03, 120)
        if i == 0: skirt(L, lambda A, o: (A, YS + o), lambda A, s: np.stack([A, Y0 + .03 - s], 2), 25)
        else: skirt(-L[::-1], lambda A, o: (-A, Y1 - o), lambda A, s: np.stack([-A, Y1 - .03 + s], 2), 35)
        b.obj(f'room_floor{i}', [fl])
    b = C.B(3); b.box(((X0 + X1) / 2, 2.55, ZF - .04), (3.6, 3.0, .06), bev=.001); b.obj('room_floorcore', [hold]); light.portal('room_portal', (-1.6, 1.04, 1.73), (-1.6, 3., 1.5), 1.5, 1.6)
# ================================================================ 액자
def mold(b, w, h, fw, prof, mat=0, orn=0., nseg=2):
    """액자 틀. 바깥 크기 w x h, 틀 너비 fw, prof [(안쪽에서 바깥으로 0~1, 앞으로 나온 높이 m)…]"""
    pr = np.array(prof, float); 
    for i in range(4):
        L = (w, h)[i % 2]; H = (h, w)[i % 2]; n = nseg if not orn else int(L / .006); t = np.linspace(-1, 1, n + 1); T, K = np.meshgrid(t, np.arange(len(pr))); a = pr[K, 0]; d = pr[K, 1].copy(); hl = L / 2 - fw + a * fw; X = T * hl; Y = -(H / 2 - fw + a * fw)
        if orn: q = np.exp(-((a - .5) / .22) ** 2); s = X / .034 * 2 * np.pi; d += orn * q * (np.abs(np.sin(s / 2)) ** .6 * .7 + .5 * np.sin(s * 2 + a * 9) * .5 - .35); q2 = np.exp(-((a - .06) / .05) ** 2); d += orn * .45 * q2 * np.abs(np.sin(X / .0065 * np.pi)); q3 = np.exp(-((a - .95) / .05) ** 2); d += orn * .35 * q3 * np.sin(X / .012 * np.pi)
        P = np.stack([X, Y, d], 2); c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][i]; Q = P.copy(); Q[..., 0] = c * P[..., 0] - s * P[..., 1]; Q[..., 1] = s * P[..., 0] + c * P[..., 1]; e = np.broadcast_to((np.abs(a - .5) > .38).astype(float), a.shape); b.grid(Q[::-1], np.stack([X + i * .37, a * fw + i * .11], 2)[::-1], mat, edge=e[::-1].reshape(-1), rnd=.2 + i * .17)
FLAT = [(0, .004), (0, .013), (.10, .016), (.85, .017), (.97, .015), (1, .011), (1, 0)]; ROUND = [(0, .004), (0, .010), (.18, .013), (.32, .020), (.6, .024), (.85, .019), (1, .010), (1, 0)]; ORN = [(0, .004), (0, .012)] + [(q, .014 + .016 * math.sin(q * math.pi * .9 + .2)) for q in np.linspace(.03, .97, 13)] + [(1, .010), (1, 0)]
def frame(m, i, name, y, z, w, h, fw, kind, lean, roll, matte=0., orn=0., prof=FLAT, band=0, crop=(0, 0, 1, 1), base=W_, x=X0, nail=True):
    """틀·유리·매트·사진·뒤판·못·끈을 한 물건으로"""
    b = C.B(200 + i); hb = h / 2; off = .0045 + math.sin(math.radians(lean)) * hb; p = np.array((x + off, y, z)) if base is W_ else np.array((x, y + off, z))
    with on(b, p, base, roll, lean):
        mold(b, w, h, fw, prof, 0, orn); iw, ih = w - 2 * fw, h - 2 * fw
        if band: mold(b, iw + .002, ih + .002, band, [(0, .010), (.3, .0125), (1, .013)], 7); mold(b, iw - 2 * band + .003, ih - 2 * band + .003, .0055, [(0, .005), (.2, .012), (.6, .0145), (1, .012)], 0); iw, ih = iw - 2 * band - .007, ih - 2 * band - .007
        if matte: b.grid([[(-iw / 2, -ih / 2, .0062), (iw / 2, -ih / 2, .0062)], [(-iw / 2, ih / 2, .0062), (iw / 2, ih / 2, .0062)]], mat=1); q = iw / 2 - matte, ih / 2 - matte; mold(b, 2 * q[0] + .003, 2 * q[1] + .003, .0025, [(0, .0050), (0, .0064), (1, .0066), (1, .005)], 1)
        pic(b, 'photo', name, iw - 2 * matte + .002, ih - 2 * matte + .002, .0066 if matte else .0050, 2, crop, 6, lambda P: P + np.stack([P[..., 0] * 0, P[..., 0] * 0, .0004 * N3(P[..., 0] * 9, P[..., 1] * 9, i)], 2)); b.grid([[(-iw / 2, -ih / 2, .0095), (iw / 2, -ih / 2, .0095)], [(-iw / 2, ih / 2, .0095), (iw / 2, ih / 2, .0095)]], [[(0, 0), (1, 0)], [(0, 1), (1, 1)]], mat=3, rnd=(i * .37 + .2) % 1.); b.box((0, 0, .001), (w - .012, h - .012, .003), mat=4, bev=.0005)
    if nail:
        top = p + base @ np.array([0, hb, 0]); bx = base @ np.array([0, 0, 1.]); nz = top + base @ np.array([.004, .032 + .01 * (i % 3), 0]); wl = np.array(nz); wl[0 if base is W_ else 1] = x; b.cyl(wl, wl + bx * .022, .0016, k=8, mat=5); b.cyl(wl + bx * .021, wl + bx * .0235, .0038, k=10, mat=5)
        for s in (-1, 1): e = p + base @ np.array([s * w * .22, hb - .012, .001]); b.tube([wl + bx * .010, e], .0009, 5, 6, False)
    fm = {'wood': m['wood2'], 'dark': m['wood3'], 'gold': m['gold'], 'black': m['gloss'], 'ivory': m['ivory']}[kind]; return b.obj('room_frame_' + name, [fm, m['mat'], m['photo'], m['pglass'], m['back'], m['nail'], m['string'], m['velv']], angle=30)
def photos(m):
    F = [('bw1', 2.015, 2.395, .245, .315, .026, 'wood', 6., .8, .0, 0, FLAT), ('bw2', 2.290, 2.375, .240, .305, .025, 'wood', 5., -1.4, .0, 0, FLAT), ('fam', 2.790, 2.330, .640, .510, .036, 'gold', 7., .5, .0, .0055, ORN), ('bw3', 3.270, 2.400, .235, .300, .024, 'dark', 5.5, 1.0, .0, 0, ROUND),
         ('coll', 2.185, 1.985, .500, .375, .020, 'dark', 4., -.9, .0, 0, FLAT), ('trip', 2.600, 1.930, .270, .205, .018, 'ivory', 5., 1.2, .0, 0, ROUND), ('dol', 2.850, 1.915, .185, .235, .017, 'black', 4., -.6, .016, 0, FLAT), ('wed', 3.080, 1.955, .215, .270, .021, 'gold', 6., 5.2, .0, .004, ORN), ('grad', 3.330, 2.000, .200, .255, .016, 'black', 5., -1.2, .014, 0, FLAT)]
    for i, (n, y, z, w, h, fw, k, le, ro, ma, orn, pr) in enumerate(F): frame(m, i, n, y, z, w, h, fw, k, le, ro, ma, orn, pr, .019 if n == 'fam' else 0)
# ================================================================ 달력·시계
def calendar(m):
    y, z, w, h = 1.655, 2.045, .42, .588; b = C.B(300)           # z = 위 끝
    for k, (cu, ln, dw) in enumerate(((1.0, 1.0, 0), (.55, .998, .002), (.20, .996, -.002))):
        n, c = 46, 22; s = np.linspace(0, 1, n) * h * ln; u = np.linspace(-.5, .5, c); S, U = np.meshgrid(s, u, indexing='ij'); amt = cu * (1.25 + .75 * np.clip(U + .5, 0, 1) + .25 * N3(U * 2, 0, k)); th = .012 + .045 * np.sin(S * 7 + U * 2) + amt * C.smooth(S, h * .90, h * 1.06) * 1.05; ds = s[1] - s[0]; o = .0050 - k * .0013 + np.cumsum(np.sin(th), 0) * ds + .0022 * N3(U * 3, S * 5, k); zz = z - np.cumsum(np.cos(th), 0) * ds + ds; P = np.stack([X0 + .004 + o, y + U * w + dw, zz], 2)
        if k == 0: x_, y_, a, c_ = json.load(open(TX + 'print.json'))['cal']; uv = np.stack([x_ + (U + .5) * a, y_ + c_ * (1 - S / h)], 2); b.grid(P[::-1], uv[::-1], 0); b.grid((P - np.stack([U * 0 + .0004, U * 0, U * 0], 2)), None, 1)
        else: b.grid(P[::-1], None, 1)
    with on(b, (X0 + .010, y, z), W_, .4): b.box((0, .004, 0), (w + .004, .020, .009), mat=2, bev=.002); b.cyl((-.10, .012, .001), (-.10, .012, .010), .003, k=8, mat=3); b.cyl((.10, .012, .001), (.10, .012, .010), .003, k=8, mat=3)
    nl = np.array([X0 + .002, y - .006, z + .075]); b.cyl(nl, nl + (.026, 0, .003), .0018, k=8, mat=3); b.cyl(nl + (.025, 0, .003), nl + (.028, 0, .003), .0045, k=10, mat=3); [b.tube([nl + (.016, 0, .002), (X0 + .014, y + s * .10, z + .012)], .0010, 5, 4, False) for s in (-1, 1)]; b.tube(curve([nl + (.016, 0, .001), nl + (.02, .012, -.03), nl + (.018, .009, -.062)], 6), .0010, 5, 4, False)
    b.obj('room_calendar', [m['print'], m['paper'], m['green'], m['nail'], m['string']])
def clock(m):
    y, z, R = 1.640, 2.365, .152; b = C.B(310)
    with on(b, (X0 + .004, y, z), W_, 1.5, 2.5):
        b.lathe([(R, 0), (R + .003, .012), (R + .001, .030), (R - .008, .038), (R - .018, .036), (R - .021, .026), (R - .021, .012)][::-1], k=72, mat=0, edge=[0, 0, 0, 1, 1, 0, 0]); b.lathe([(0, .0095), (R - .012, .0095)][::-1], k=48, mat=0); pic(b, 'print', 'clock', 2 * (R - .017), 2 * (R - .017), .0115, 1, n=2); a = np.linspace(0, 2 * np.pi, 49)[:, None]; rr = np.linspace(0, 1, 7)[None]; q = R - .020; b.grid(np.stack(np.broadcast_arrays(np.cos(a) * rr * q, np.sin(a) * rr * q, .0270 + .0035 * (1 - rr ** 2)), 2), mat=2)
    b.obj('room_clock', [m['wood3'], m['print'], m['glass']]); e = bpy.data.objects.new('room_clock_axis', None); C.link(e); e.matrix_world = Matrix(mat4((X0 + .004, y, z), W_, 1.5, 2.5)); e.empty_display_size = .01; hs = {}
    for n, L, w, zz, mt in (('h', .070, .0085, .0150, 'black'), ('m', .104, .0060, .0175, 'black'), ('s', .112, .0016, .0205, 'red')):
        b = C.B(311); wv = [(-w * .5, -L * .18), (w * .5, -L * .18), (w * .62, L * .55), (w * .12, L), (-w * .12, L), (-w * .62, L * .55)]; V = np.array([(p, q, k * .0011) for k in (0, 1) for p, q in wv]); b.add(V, [[tuple(range(6, 12))], [(i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6)]], smooth=False); b.lathe([(w * 1.1 + .0016, 0), (w * 1.1 + .0016, .0022), (0, .0026)], k=16); o = b.obj('room_clock_' + n, [m[mt]]); o.parent = e; o.location = (0, 0, zz); hs[n] = o
    T0 = 31 * 60 + 12; sec = np.arange(0, 47); f0 = sec * 30 + 1; an = lambda t: -np.radians(t * 6.); fr, va = [], []
    for s, f in zip(sec, f0): fr += [f, f + 1, f + 2, f + 4]; va += [an(T0 + s - 1), an(T0 + s + .10), an(T0 + s - .025), an(T0 + s)]          # 1초마다 뚝, 살짝 튕김
    C.key(hs['s'], 'rotation_euler', fr, va, 2); C.key(hs['m'], 'rotation_euler', [1, 1386], [an((T0 + q) / 60.) for q in (0, 46.2)], 2); C.key(hs['h'], 'rotation_euler', [1, 1386], [-math.radians(9 * 30 + (T0 + q) / 120.) for q in (0, 46.2)], 2)
# ================================================================ 문갑과 그 위
CZ = ZF + .452; CY = (1.92, 3.40); CD = .36; KNOBS = ((2.153, ZF + .004 + .075 + .084), (2.153, ZF + .004 + .247 + .084))                    # 문갑 윗면, 양 끝, 깊이, 서랍 손잡이 자리
def console(m):
    y0, y1 = CY; xb, xf = X0 + .022, X0 + .022 + CD; b = C.B(320); ym = (y0 + y1) / 2; L = y1 - y0; z0 = ZF + .004; T = .020
    b.box(((xb + xf) / 2 + .006, ym, CZ - .012), (CD + .016, L + .024, .024), mat=0, bev=.004, grain=1); b.box(((xb + xf) / 2, ym, z0 + .062), (CD - .012, L - .03, .018), mat=0, grain=1); b.box((xf - .035, ym, z0 + .026), (.018, L - .05, .052), mat=0, grain=1); b.box((xb + .006, ym, z0 + .24), (.006, L - .02, .40), mat=1, bev=.001, grain=1)
    for y in (y0 + .010, y1 - .010): b.box(((xb + xf) / 2, y, z0 + .215), (CD - .004, T, .430), mat=0, bev=.003, grain=2)
    yd = y0 + .46; b.box(((xb + xf) / 2 - .008, yd, z0 + .245), (CD - .03, .018, .355), mat=0, grain=2)
    for i, (za, zh) in enumerate(((z0 + .075, .168), (z0 + .247, .168))):                                   # 왼쪽 서랍 두 칸
        with b.at((xf - .008, (y0 + yd) / 2 + .003, za + zh / 2), rz=(.0, 1.3)[i], rx=.2): b.box((0, 0, 0), (.018, yd - y0 - .034, zh - .006), mat=0, bev=.004, grain=1); b.box((.0095, 0, 0), (.004, yd - y0 - .12, zh - .070), mat=0, bev=.0018, grain=1); b.lathe([(.007, 0), (.006, .010), (.012, .016), (.013, .022), (.008, .027), (0, .028)], k=20, mat=3) if False else None; b.cyl((.010, 0, 0), (.026, 0, 0), .006, .006, 12, mat=3); b.blob((.030, 0, 0), (.009, .013, .013), 2, .0, mat=3)
    b.box((xf - .012, (yd + y1) / 2, z0 + .418), (.024, y1 - yd - .02, .014), mat=0, grain=1); b.box((xf - .012, (yd + y1) / 2, z0 + .077), (.024, y1 - yd - .02, .012), mat=0, grain=1); b.box((xb + .11, (yd + y1) / 2, z0 + .245), (.17, y1 - yd - .03, .010), mat=0, grain=1)          # 윗·아랫 홈틀, 선반
    w = (y1 - yd) / 2 + .012
    for i, yc in enumerate((yd + w / 2 + .008, y1 - w / 2 - .034)):                                          # 유리 미닫이 두 짝(앞뒤로 겹침)
        xg = xf - .007 - i * .010; b.grid([[(xg, yc - w / 2, z0 + .082), (xg, yc + w / 2, z0 + .082)], [(xg, yc - w / 2, z0 + .412), (xg, yc + w / 2, z0 + .412)]], mat=2); q = yc + (w / 2 - .045) * (-1 if i == 0 else 1); b.lathe([(0, .0022), (.011, .0022), (.013, .0004)], (0, 0, 0), 20, 3) if False else None; b.cyl((xg, q, z0 + .25), (xg + .0022, q, z0 + .25), .013, k=24, mat=3)
        [b.box((xg, yc + s * w / 2, z0 + .247), (.006, .003, .330), mat=3, bev=.001) for s in (-1, 1)]
    b.jit(.0009, 2., 3).obj('room_mungap', [m['wood'], m['wood3'], m['cab'], m['steel'] if False else m['gold']])
    # 유리 안: 책, 과자 통, 앨범, 약상자, 그릇
    b = C.B(321); r = np.random.default_rng(8); y = yd + .05; bk = json.load(open(TX + 'print.json'))['books']
    def spine(k, T0, h, d):      # 책 하나: 겉장 두 장과 등은 색, 속지는 종이색. 등은 +x
        v0 = bk[1] + bk[3] * (1 - (k + 1) / 8); dv = bk[3] / 8; c = [(8, 9, 10, 11, 12, 13, 14, 15)[k]] * 3
        b.box((-.002, 0, h / 2), (d - .008, T0 - .005, h - .007), mat=1, bev=.0004); [b.box((0, s_ * (T0 / 2 - .0012), h / 2), (d, .0024, h), mat=c[0], bev=.0006) for s_ in (-1, 1)]; a = np.linspace(-1, 1, 7); X = d / 2 - .001 + .0035 * np.sqrt(1 - a ** 2 * .8); Y = a * T0 / 2; uv = np.stack([np.stack([np.full(7, bk[0] + bk[2] * (1 - q)), v0 + dv * (.04 + .92 * (a + 1) / 2)], 1) for q in (0, 1)]); b.grid(np.stack([np.stack([X, Y, np.full(7, q * h)], 1) for q in (0, 1)]), uv, 0)
    y += .005
    for k, T0, h, d, tl in ((1, .034, .158, .112, .5), (4, .013, .139, .100, -.6), (7, .024, .163, .118, .3), (2, .010, .128, .098, 1.2), (0, .041, .150, .108, -.3), (3, .016, .160, .115, 1.5), (6, .021, .134, .104, 7.), (5, .012, .146, .110, 11.)):
        with b.at((xb + .045 + d / 2 + .088 + r.uniform(-.012, .012), y + T0 / 2 + max(0, math.sin(math.radians(tl))) * h * .0, z0 + .072), rx=-tl): spine(k, T0, h, d)
        y += T0 + .0025 + max(0, math.sin(math.radians(tl)) * h * .16)
    z_ = z0 + .072
    for k, T0, h, d, rz in ((4, .026, .165, .120, 3.), (0, .018, .150, .112, -5.), (1, .012, .158, .108, 8.)):      # 눕힌 세 권
        with b.at((xb + .185, y + .115, z_ + T0 / 2), rz=rz):
            with C.B._At(b, mat4((0, h / 2, 0), np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float))): spine(k, T0, h, d)
        z_ += T0 + .0005
    tn = json.load(open(TX + 'print.json'))['tin']; q = 2.92; b.box((xb + .17, q, z0 + .115), (.15, .19, .075), mat=3, bev=.012)
    with on(b, (xb + .2456, q, z0 + .115), W_): pic(b, 'print', 'tin', .168, .058, 0, 0)
    b.box((xb + .16, 3.17, z0 + .10), (.16, .22, .055), mat=4); b.box((xb + .165, 3.18, z0 + .145), (.15, .20, .030), mat=2); b.box((xb + .11, 2.62, z0 + .285), (.13, .24, .065), mat=4); b.box((xb + .11, 2.63, z0 + .337), (.12, .20, .035), mat=1); [b.lathe([(0, 0), (.022, 0), (.043, .028), (.046, .046), (.043, .046), (.040, .03), (0, .006)], (xb + .11, 2.92 + .001 * i, z0 + .252 + i * .014), 32, 5) for i in range(5)]; [b.cyl((xb + .12, 3.08 + i * .052, z0 + .25), (xb + .12, 3.08 + i * .052, z0 + .25 + h), .020, k=20, mat=6 + i % 2) for i, h in enumerate((.10, .085, .11, .09))]
    bc = [(.19, .032, .028), (.030, .062, .115), (.46, .41, .27), (.048, .098, .052), (.27, .155, .050), (.55, .52, .47), (.105, .032, .070), (.022, .024, .032)]; b.obj('room_in_mungap', [m['print'], m['news'], m['paper'], m['blue'], m['card'], m['china'], m['amber'], m['white']] + [M.plain(f'room_bk{i}', c, .62, spots=.25, wear=((.50, .45, .36), .5), dus=.3) for i, c in enumerate(bc)])
def lace(m):
    """문갑 앞턱에 늘어뜨린 레이스. 앞으로 8~10cm 처지며 굵은 주름이 들쭉날쭉 지고, 전화기 앞은 3cm쯤 끌려 올라갔다. 양 끝에도 부채꼴 단을 두른다"""
    b = C.B(330); y0, y1 = 2.03, 3.29; xf = X0 + .022 + CD + .0150; D = .205; nu, nv = 420, 64; s = np.linspace(0, D, nv); u = np.linspace(0, 1, nu); r = .007; ph = np.cumsum(np.interp(u, np.linspace(0, 1, 13), [44, 70, 52, 38, 62, 80, 50, 40, 66, 48, 74, 56, 44])) / nu; am = np.interp(u, np.linspace(0, 1, 10), [.7, 1.1, .5, .9, 1.25, .6, 1.0, 1.35, .7, .9]); fo = (.5 + .5 * np.sin(ph)) ** 1.3 * am
    def lay(S, U):
        f = np.interp(U, u, fo); pull = .030 * np.exp(-((U - .705) / .045) ** 2) + .010 * np.exp(-((U - .30) / .08) ** 2) - .008 * np.exp(-((U - .52) / .10) ** 2); top = .112 + .014 * N3(U * 3, 0, 2) + .014 * (U - .4) + pull; a = np.clip((S - top) / r, 0, np.pi / 2); dn = np.maximum(S - top - r * np.pi / 2, 0); g = np.clip(dn / .085, 0, 1.3)
        x = np.where(S < top, xf - (top - S), xf + r * np.sin(a)) + g ** .75 * (.0045 + .0170 * f + .0035 * N3(U * 30, S * 6, 5)) + .0010 * N3(U * 60, S * 40, 9) * g; z = np.where(S < top, 0, -(r - r * np.cos(a)) - dn * (1 - .05 * f)); y = y0 + (y1 - y0) * U + g * .0075 * np.cos(np.interp(U, u, ph)) * np.interp(U, u, am) + .005 * N3(U * 4, S * 6, 3)
        rp = np.maximum(N3(U * 26 + S * 8, S * 9, 6), 0) * .0050 * (1 + 2.2 * np.exp(-((U - .705) / .07) ** 2)); z = z + CZ + .0016 + rp * (S < top) * np.clip((top - S) / .012, 0, 1); return np.stack([x, y, z], 2)
    S, U = np.meshgrid(s, u, indexing='ij'); b.grid(lay(S, U)[::-1], np.stack([U * 3., 1 - S / D], 2)[::-1])
    for e, d in ((0., -1), (1., 1)):                              # 옆단: 아래 부채꼴 무늬를 돌려 붙인다
        S, W = np.meshgrid(s[:-5], np.linspace(0, .0245, 6), indexing='ij'); P = lay(S, np.full_like(S, e)); P[..., 1] += d * W * .96; P[..., 0] += W * .10 * np.sin(S * 60) * (S > .12); P[..., 2] -= W * .05 * (S < .11); b.grid(P[::-1] if d > 0 else P, (np.stack([S / .42667 + .031, .1295 - W / D], 2))[::-1] if d > 0 else np.stack([S / .42667 + .031, .1295 - W / D], 2))
    b.obj('room_lace', [m['lace']], angle=80)
def tv(m):
    """32인치. 문 쪽으로 조금 돌아 있다. 꺼진 화면에 문과 바닥 햇빛이 비친다"""
    w, h = .735, .432; b = C.B(340); c = np.array((X0 + .185, 2.415, CZ + .050 + h / 2)); yaw = -5.5
    with on(b, c, W_, 0, -1.2, yaw):
        b.box((0, 0, -.012), (w, h, .024), mat=0, bev=.004); b.box((0, -.03, -.036), (w * .80, h * .62, .030), mat=0, bev=.012); bz = .0085; [b.box((s * (w / 2 - bz / 2), .004, .0005), (bz, h - .010, .004), mat=1, bev=.0012) for s in (-1, 1)]; b.box((0, h / 2 - bz / 2, .0005), (w, bz, .004), mat=1, bev=.0012); b.box((0, -h / 2 + .0085, .0008), (w, .017, .0046), mat=1, bev=.0014); iw, ih = w - 2 * bz, h - .0255; y_ = (.017 - bz) / 2; b.grid([[(-iw / 2, -ih / 2 + y_, .0007), (iw / 2, -ih / 2 + y_, .0007)], [(-iw / 2, ih / 2 + y_, .0007), (iw / 2, ih / 2 + y_, .0007)]], mat=2)
        for s in (-1, 1): cord(b, [(s * .25, -h / 2 + .004, -.012), (s * .262, -h / 2 - .030, -.010), (s * .275, -h / 2 - .045, .055), (s * .278, -h / 2 - .046, .085)], .0065, 1, 6); cord(b, [(s * .262, -h / 2 - .030, -.012), (s * .275, -h / 2 - .045, -.06), (s * .278, -h / 2 - .046, -.085)], .0065, 1, 6)
        b.box((w * .5 - .055, -h / 2 + .0075, .0035), (.005, .0025, .0012), mat=3, bev=.0004)
    b.obj('room_tv', [m['black'], m['gloss'], m['screen'], M.emit('room_led', (1., .05, .02), .25)])
def stuff(m):
    """문갑 위: 셋톱박스·공유기·리모컨·전화·약봉지·크림·저금통·조화·요구르트"""
    r = np.random.default_rng(12); b = C.B(350); xf = X0 + .022 + CD; z = CZ + .002
    with b.at((X0 + .20, 2.44, z + .020), rz=4): b.box((0, 0, 0), (.15, .22, .034), mat=0, bev=.004); b.box((.0752, .07, .002), (.001, .05, .012), mat=1, bev=.0003)
    with b.at((X0 + .285, 2.24, z + .012), rz=62): b.box((0, 0, 0), (.165, .044, .018), mat=0, bev=.006); [b.grid(P, uv, 2) for P, uv in [remote_face(.158, .040, .0093)]]
    with b.at((X0 + .315, 2.96, z + .011), rz=-74): b.box((0, 0, 0), (.140, .042, .016), mat=3, bev=.005); b.box((.0, 0, .0085), (.11, .028, .002), mat=1, bev=.0006)
    b.obj('room_remote', [m['black'], m['gloss'], m['print'], m['white']])
    # 전화기(큰 번호)
    b = C.B(351)
    with b.at((X0 + .195, 2.955, z), rz=6):
        V = np.array([(-.10, -.085, 0), (.10, -.085, 0), (.10, .085, 0), (-.10, .085, 0), (-.095, -.08, .062), (.095, -.08, .028), (.095, .08, .028), (-.095, .08, .062)]); b.box((0, 0, .012), (.205, .175, .024), mat=0, bev=.004, wear=.004); b.box((0, 0, .0225), (.2015, .1705, .004), mat=2, bev=.0006); sl = math.degrees(math.atan2(.034, .19))
        with b.at((0, 0, .034), ry=sl): b.box((0, 0, 0), (.198, .166, .026), mat=0, bev=.0045, wear=.004); phone_keys(b); b.box((-.062, -.052, .006), (.05, .058, .020), mat=0, bev=.0035, wear=.003)
        P = curve([(-.092, -.052, .078), (-.070, -.052, .089), (-.03, -.052, .088), (.03, -.052, .076), (.068, -.052, .063), (.090, -.052, .045)], 6); b.tube(P, np.interp(np.linspace(0, 1, len(P)), [0, .06, .2, .5, .8, .94, 1], [.018, .0215, .0190, .0165, .0190, .0215, .018]), 20, 0, True, .25, squash=.62)
        for q, zz in ((-.074, .077), (.074, .049)):
            with b.at((q, -.052, zz), ry=sl): b.cyl((0, 0, -.020), (0, 0, .004), .0215, .0225, 24, bev=.15)
        s = np.linspace(0, 1, 260); Q = curve([(.092, -.062, .052), (.12, -.10, .012), (.06, -.135, .008), (-.04, -.12, .007), (-.10, -.06, .010)], 65)[:260]; s = s[:len(Q)]; b.tube(Q + np.stack([np.cos(s * 260) * .0042, np.sin(s * 260) * .0042 * .4, np.sin(s * 260) * .0042], 1), .0014, 6, 0)
    b.obj('room_phone', [m_oldred('room_redphone', (.290, .021, .018)), m['print'], m['black'], m['ivory'], m['label']])
    # 약봉지: 하나는 배가 불러 벽에 기대 서고 위를 비뚤게 두 번 접었다. 하나는 전화기 옆에 누워 입에서 약포지가 나와 있다
    b = C.B(352); lb = json.load(open(TX + 'label.json')); g = np.linspace(-1, 1, 33)
    def lab(n, P, mt=0, flip=False, crop=(0, 0, 1, 1)):
        x_, y_, w_, h_ = lb[n]; h, w = P.shape[:2]; U, V = np.meshgrid(np.linspace(crop[0], crop[2], w), np.linspace(crop[1], crop[3], h)); b.grid(P, np.stack([x_ + U * w_, y_ + V * h_], 2), mt, flip=flip)
    def sack(w, h, fat, sd, v1, front=True):      # 앞뒤 두 장이 가운데로 부푼 종이봉지. v1: 그림을 위에서 어디까지 쓰나
        U, V = np.meshgrid(g, g); e = (1 - np.abs(U) ** 3.2) * (1 - np.abs(V) ** 4) ** .8; cr = .0030 * np.abs(N3(U * 3.1 + sd, V * 4.2, sd)) * 2 + .0016 * N3(U * 9, V * 11, sd + 3); q = fat * e * (.75 + .5 * np.exp(-((V + .25) / .55) ** 2)) * (1 + .5 * N3(U * 1.7, V * 1.7, sd + 5)) + cr * (.3 + e); X_ = U * w / 2 * (1 - .035 * e); Y_ = V * h / 2; lab('bag', np.stack([X_, Y_, .001 + q], 2), 0, crop=(0, 0, 1, v1)); b.grid(np.stack([X_, Y_, -.001 - q * .45], 2)[:, ::-1], None, 4)
    with on(b, (X0 + .112, 3.168, z + .066), W_, 2.5, -13, 5):
        sack(.112, .128, .0150, 2, .97); n = 25; a = np.linspace(-1, 1, n); T_ = np.linspace(0, 1, 9)              # 접어 내린 윗단(뒷면이 보인다): 왼쪽이 더 내려온 비뚤한 꼴
        for k, (dl, dr, of) in enumerate(((.026, .017, .0030), (.017, .010, .0062))): A, B_ = np.meshgrid(a, T_); L = (dl + (dr - dl) * (A + 1) / 2); b.grid(np.stack([A * .0565, .0655 - .0006 * k - L * B_ + .0016 * np.sin(B_ * np.pi), of + .0030 * np.sin(np.clip(B_ * 1.15, 0, 1) * np.pi) ** .6 + .0010 * N3(A * 3, B_ * 2, k + 9) + .0040 * B_ * (1 - np.abs(A) ** 3)], 2)[::-1], None, 4)
        b.tube(np.stack([a * .0565, .0652 + .0009 * np.sin(a * 5), .0025 + 0 * a], 1), .0026, 8, 4)
    F_ = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float); D_ = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float)               # D_: 글 위쪽이 벽 쪽(-x)으로 눕는다
    with on(b, (X0 + .304, 2.775, z + .0035), D_, 81):
        with b.at(sc=(.90, .90, 1.)): sack(.110, .147, .0085, 6, 1.)
        yy = np.linspace(0, .155, 40); xx = np.linspace(-.021, .021, 9); Yp, Xp = np.meshgrid(yy, xx, indexing='ij'); pk = np.abs(np.sin(Yp / .0517 * np.pi)) ** .5; zp = .0075 * np.exp(-Yp / .03) + .0036 * pk * (1 - (Xp / .021) ** 4) + .0010; ang = Yp * 3.3          # 약포지 석 장: 봉지 입에서 나와 옆으로 휜다
        Q_ = np.stack([.012 + Xp * np.cos(ang) + (1 - np.cos(ang)) * .30, .058 + np.sin(ang) * .30 - Xp * np.sin(ang), zp], 2); b.grid(Q_, None, 7)
        for k in range(3):
            for j in range(4): i_ = min(39, int((k + .5 + (j % 2 - .5) * .36) / 3 * 39)); c_ = Q_[i_, 2 + (j // 2) * 4]; b.blob(c_ + (0, 0, -.0012), ((.0042, .0042, .0018), (.0060, .0026, .0024))[j % 2], 2, 0, mat=8, rnd=(k + j * .37) % 1.)
    def can(x, y, prof, mt): b.lathe(prof, (X0 + x, y, z), 48, mt)
    def wrap(n, x, y, rr, z0, z1, mid, arc, nn=22): A = np.radians(np.linspace(mid - arc / 2, mid + arc / 2, nn)); lab(n, np.stack([np.stack([X0 + x + rr * np.cos(A), y + rr * np.sin(A), 0 * A + z + q], 1) for q in (z0, z1)]))
    rd = lambda R0, z0, z1, c0=.003, c1=.003: [(R0 - c0, z0), (R0 - c0 * .3, z0 + c0 * .3), (R0, z0 + c0), (R0, z1 - c1), (R0 - c1 * .3, z1 - c1 * .3), (R0 - c1, z1)]
    can(.285, 3.105, [(0, 0)] + rd(.0340, 0, .0355) + [(.0315, .0362)], 2); can(.285, 3.105, rd(.0350, .0368, .0545, .0012, .0035) + [(0, .0550)], 3); wrap('cream', .285, 3.105, .03425, .0045, .0315, -6, 190); a_ = np.linspace(-1, 1, 2); U, V = np.meshgrid(a_, a_); lab('lid', np.stack([X0 + .285 - V * .026, 3.105 + U * .026, 0 * U + z + .0553], 2))                    # 봄들녘 영양크림
    can(.300, 3.190, [(0, 0)] + rd(.0280, 0, .0290) + [(.0255, .0296)], 10); can(.300, 3.190, rd(.0288, .0302, .0455, .0010, .0030) + [(0, .0462)], 2); wrap('pinkc', .300, 3.190, .02825, .0040, .0255, 9, 200)
    can(.235, 3.255, [(0, 0)] + rd(.0210, 0, .0800, .002, .005) + [(.0130, .0815)], 9); can(.235, 3.255, rd(.0165, .0822, .1180, .0008, .0025) + [(0, .1185)], 5); wrap('tall', .235, 3.255, .02120, .0120, .0640, -14, 150)
    can(.205, 3.075, [(0, 0)] + rd(.0185, 0, .0760, .002, .004) + [(.0125, .0775)], 5); can(.205, 3.075, rd(.0160, .0782, .1030, .0008, .0020) + [(0, .1035)], 2); wrap('green', .205, 3.075, .01870, .0090, .0640, 4, 170)
    can(.300, 3.262, [(0, 0)] + rd(.0185, 0, .0520, .002, .006) + [(.0105, .0560), (.0105, .0590)], 6); q = np.linspace(0, 2 * np.pi, 181); pr = np.array([(.0128, .0585), (.0132, .0592), (.0132, .0765), (.0120, .0782), (0, .0786)]); K_ = np.where((pr[:, 1:] > .0588) & (pr[:, 1:] < .077), .00045 * np.sign(np.sin(q * 30))[None], 0) + pr[:, :1]; b.grid(np.stack([X0 + .300 + K_ * np.cos(q), 3.262 + K_ * np.sin(q), z + pr[:, 1:] + 0 * q], 2), None, 2); wrap('amber', .300, 3.262, .01870, .0080, .0440, -20, 165)
    b.obj('room_jars', [m['label'], m['paper'], m['white'], m['gold'], m['bagw'], m['green'], m['ambr'], m['tissue'], m['pill'], m['ivory'], m['pink']], angle=50)
    b = C.B(353)
    pig(m, b, (X0 + .255, 3.350, z), -38)
    # 요구르트 빈 병, 두루마리 휴지
    b = C.B(354)
    for x, y, t in ((.30, 1.985, 0), (.262, 2.012, 0), (.318, 2.035, 90)):
        with b.at((X0 + x, y, z + (.018 if t else 0)), rx=t, rz=t * .4): b.lathe([(0, .001), (.017, .001), (.0185, .006), (.0185, .026), (.0145, .036), (.0145, .044), (.0185, .054), (.0180, .070), (.0165, .074), (.0165, .072), (.012, .05), (0, .046)], k=28, mat=0); b.lathe([(.0188, .010), (.0188, .024)], k=28, mat=1)
    b.obj('room_yog', [m['yog'], m['red']]); flowers(m, (X0 + .115, 3.30, z))
def remote_face(L, W, z):
    x, y, a, c = json.load(open(TX + 'print.json'))['remote']; U, V = np.meshgrid([0, 1.], [0, 1.]); return np.stack([(V - .5) * -L, (U - .5) * W, U * 0 + z], 2)[::-1], np.stack([x + a * U, y + c * V], 2)[::-1]
def atlas_top(n, cx, cy, sx, sy, z):
    """윗면(위에서 내려다본) 판: 앞(+x)이 그림 아래"""
    x, y, a, c = json.load(open(TX + 'print.json'))[n]; U, V = np.meshgrid([0, 1.], [0, 1.]); return np.stack([cx + (.5 - V) * sx, cy + (U - .5) * sy, U * 0 + z], 2), np.stack([x + a * U, y + c * V], 2)
def phone_keys(b):
    """솟은 단추 열두 개와 누르스름한 단추 판, 이름 적는 종이 칸"""
    x, y, a, c = json.load(open(TX + 'print.json'))['phone']; cx, cy, z = .034, .030, .0130; b.box((cx, cy, z + .0004), (.124, .100, .0016), mat=0, bev=.0006, wear=.002)
    for j in range(4):
        for i in range(3):
            px, py = 70 + i * 110, 60 + j * 105; kx, ky = cx + (py / 440 - .5) * .116, cy + (px / 360 - .5) * .092; b.box((kx, ky, z + .0030), (.0200, .0218, .0050), mat=3, bev=.0012, wear=.002); g = np.array([-1, 1.]); U, V = np.meshgrid(g, g); b.grid(np.stack([kx - V * .0086, ky + U * .0096, U * 0 + z + .00562], 2), np.stack([x + a * (px + U * 36) / 360, y + c * (1 - (py - V * 33) / 440)], 2), 1)
def pig(m, b, p, rz):
    """빨간 돼지저금통: 통통한 몸, 앞으로 접힌 세모 귀, 몸에서 흘러내린 짧은 다리와 발굽 금, 동전 구멍, 가운데 이음 줄, 옆구리의 금빛 복"""
    B3 = (.0700, .0500, .0480)
    with b.at(p, rz=rz, sc=.92):
        with b.at((0, 0, .0545)):
            V, F = C.ico(6); th = np.arctan2(V[:, 2], V[:, 0]); P = V.copy(); fw = C.smooth(V[:, 0], .35, 1.); P[:, 1] *= 1 - .16 * fw; P[:, 2] = P[:, 2] * (1 - .10 * fw) + .02 * fw; P *= (1 + .010 * C.fbm(V * 2.2, 3, 4))[:, None]; sm = np.exp(-(V[:, 1] / .016) ** 2); P *= (1 + .010 * sm)[:, None]; b.add(P * B3, F, np.stack([np.arctan2(V[:, 1], V[:, 0]) * B3[0], P[:, 2] * B3[2]], 1), sm * .75)
            for s in (-1, 1):                                      # 귀: 밑동이 넓고 끝이 앞으로 꺾인 세모
                t_, u = np.meshgrid(np.linspace(0, 1, 16), np.linspace(-1, 1, 13), indexing='ij'); w = .0150 * (1 - t_ ** 1.7) ** .75 + .0008; an = np.radians(66 - 118 * C.smooth(t_, .22, .95)); ds = .0420 / 15; X = np.cumsum(np.cos(an), 0) * ds; Z = np.cumsum(np.sin(an), 0) * ds; cup = .0065 * (u ** 2) * (1 - t_ * .5); E = np.stack([X * .85 + cup, u * w, Z], 2); R = C.rot(s * -34, 0, s * 22); o = np.array((.029, s * .0245, .0305)); T = E - np.stack([np.cos(an + np.pi / 2), 0 * u, np.sin(an + np.pi / 2)], 2) * .0030 * (1 - np.abs(u) ** 6)[..., None]; eg = np.clip(np.maximum(np.abs(u) ** 5, t_ ** 8), 0, 1); b.grid(E @ R.T + o, None, 0, edge=eg.reshape(-1)); b.grid(T @ R.T + o, None, 0, flip=True, edge=eg.reshape(-1))
            for s in (-1, 1):
                for q, sp in ((.033, .0222), (-.034, .0222)): b.lathe([(0, -.0540), (.0112, -.0540), (.0130, -.0528), (.0133, -.0500), (.0126, -.0400), (.0130, -.0330), (.0148, -.0260), (.0176, -.0180), (.0140, -.0050)], (q, s * sp, 0), 28, 0, edge=[0, .5, 1, .4, 0, 0, 0, 0, 0]); b.box((q + .0126, s * sp, -.0490), (.0016, .0016, .0090), mat=1, bev=.0004)
            b.lathe([(0, .0165), (.0150, .0168), (.0186, .0160), (.0202, .0135), (.0200, .0100), (.0185, .0), (.0200, -.012)][::-1], (0, 0, 0), 36, 0, edge=[0, 0, .1, .8, 1, .3, 0]) if False else None
            a = np.linspace(0, 2 * np.pi, 41); pr = [(.0560, .0215), (.0640, .0192), (.0760, .0186), (.0800, .0192), (.0826, .0180), (.0832, .0160), (.0822, .0145), (.0820, 0)]; b.grid(np.stack([np.stack([x + 0 * a, r_ * np.cos(a), .003 + r_ * .92 * np.sin(a)], 1) for x, r_ in pr]), None, 0, edge=np.repeat([0, 0, .2, .7, 1, .5, 0, 0], 41), flip=False)
            [b.blob((.0822, s * .0066, .0035), (.0014, .0026, .0044), 2, 0, mat=1) for s in (-1, 1)]
            for s in (-1, 1): b.blob((.0572, s * .0205, .0195), (.0022, .0034, .0044), 3, 0, mat=1, R=C.rot(0, 0, s * 28)); b.blob((.0592, s * .0212, .0212), (.0008, .0009, .0010), 1, 0, mat=2)
            b.box((-.004, 0, .0478), (.0360, .0046, .0024), mat=1, bev=.0004); [b.box((-.004, s * .0037, .0484), (.0400, .0022, .0022), mat=0, bev=.0008, wear=.001) for s in (-1, 1)]; cord(b, [(-.066, 0, .008), (-.078, .004, .014), (-.083, -.004, .021), (-.077, -.006, .025), (-.074, .001, .021), (-.079, .004, .017)], .0028, 0)
            x_, y_, w_, h_ = json.load(open(TX + 'label.json'))['bok']; g = np.linspace(-1, 1, 15)
            for s in (-1, 1): U, V_ = np.meshgrid(g, g); X = -.006 - s * U * .0190; Z = .001 + V_ * .0190; Y = s * (B3[1] * np.sqrt(np.clip(1 - (X / B3[0]) ** 2 - (Z / B3[2]) ** 2, .05, 1)) + .0009); b.grid(np.stack([X, Y, Z], 2), np.stack([x_ + w_ * (U + 1) / 2, y_ + h_ * (V_ + 1) / 2], 2), 3)
    b.obj('room_pig', [m_oldred('room_redpig', (.290, .024, .021)), m['black'], m['white'], m['label']])
def flowers(m, p):
    """오래된 천 조화: 꽃잎이 겹겹이 오므라든 송이 여덟과 봉오리, 톱니 잎, 꺾인 철사 줄기. 송이마다 보는 쪽이 다르다"""
    b = C.B(360); r = np.random.default_rng(31); p = np.array(p); b.lathe([(0, 0), (.031, 0)] + [tuple(q) for q in curve([(.034, .0015), (.040, .014), (.052, .045), (.050, .078), (.030, .108), (.0265, .124), (.0335, .139)], 6)] + [(.0325, .1405), (.0305, .139), (.0235, .124), (.024, .10), (0, .08)], p, 64, 0)
    def petal(o, d, up, L, W, cup, curl, mt, rn, sd):
        """d 뻗는 쪽, up 꽃 속 쪽. 끝이 둥글고 가장자리가 물결친다"""
        sd_ = C.unit(np.cross(up, d)); t = np.linspace(0, 1, 10)[:, None]; u = np.linspace(-1, 1, 9)[None]; ed_ = np.clip(np.maximum(t ** 5, np.abs(u) ** 7 * t), 0, 1) - .8 * np.clip(1 - t / .45, 0, 1); w = W * np.where(t < .62, .22 + .78 * np.sin(np.clip(t / .62, 0, 1) * np.pi / 2) ** 1.1, np.sqrt(np.clip(1 - (np.maximum(t - .62, 0) / .40) ** 2.4, 0, 1))); th = curl[0] + (curl[1] - curl[0]) * t[:, 0] ** 1.5; ds = L / 9; a = np.concatenate([[0], np.cumsum(np.cos(th[1:]) * ds)])[:, None]; h = np.concatenate([[0], np.cumsum(np.sin(th[1:]) * ds)])[:, None]; rf = (.0011 + .06 * W) * t ** 2 * np.abs(u) ** 1.5 * np.sin(u * 5.5 + sd * 3 + t * 2.) + .0018 * t ** 3 * np.sin(u * 8 + sd * 7); h2 = h + cup * W * u ** 2 * (1 - .4 * t) + rf; b.grid(o + d * a[..., None] + sd_ * (w * u)[..., None] + up * h2[..., None], None, mt, rnd=rn, edge=np.broadcast_to(ed_, h2.shape).reshape(-1))
    def head(o, up, R_, mt, op=1.):
        up = C.unit(up); e1 = C.unit(np.cross(up, (.31, .22, .92))); e2 = np.cross(up, e1); rn = r.random(); k_ = 0
        for ring, (n, tl, sc, zz) in enumerate(((6, .10, 1., 0.), (6, .48, .90, .0015), (5, .90, .74, .003), (4, 1.22, .58, .004), (3, 1.42, .44, .005))):
            for k in range(n): g = k * 2 * np.pi / n + ring * .62 + r.normal() * .13; d = e1 * math.cos(g) + e2 * math.sin(g); tl2 = min(1.5, tl / op + r.normal() * .08); k_ += 1; petal(o + up * zz + d * .0012, C.unit(d), up, R_ * sc * r.uniform(.92, 1.08), R_ * .50 * sc * r.uniform(.9, 1.1), .30, (tl2 + .30, tl2 - .35 + ring * .13), mt, (rn + r.random() * .25) % 1., k_)
        b.lathe([(.0012, -.011), (.0030, -.009), (.0052, -.003), (.0058, .001)], (0, 0, 0), 10, 1) if False else None; q = o - up * .009; b.tube([q, q + up * .005, q + up * .0095], [.0016, .0040, .0052], 9, 1, False)
    def leaf(o, d, L, W, sd):
        d = C.unit(d); s_ = C.unit(np.cross(d, (0, 0, 1)) + 1e-6); n = np.cross(s_, d); t = np.linspace(0, 1, 15)[:, None]; u = np.linspace(-1, 1, 7)[None]; tooth = 1 + .10 * (((t * 7) % 1) - .5) * (np.abs(u) > .9); w = W * np.sin(np.pi * np.clip(t * .93 + .05, 0, 1)) ** .75 * tooth; h = .34 * np.abs(u) * w - (t ** 2) * L * r.uniform(.05, .45) + .0009 * np.sin(np.abs(u) * 3 - t * 24) * (np.abs(u) > .1) + .0016 * np.sin(t * 6 + sd); b.grid(o + d * (L * t)[..., None] + s_ * (w * u)[..., None] + n * h[..., None], None, 2, rnd=r.random()); b.tube(np.stack([o + d * L * q + n * (-(q ** 2) * 0. - .0004) for q in (0, .5)]), .0006, 4, 1, False)
    HD = [(.055, -.055, .245, (1., -.5, .25), .026, 3), (.060, .020, .232, (1., .1, .35), .027, 4), (.035, -.015, .292, (.7, -.1, .9), .025, 5), (.075, -.018, .196, (1., -.25, -.05), .024, 6), (.050, .066, .272, (.7, .6, .6), .024, 3), (-.005, .040, .305, (.35, .3, 1.), .023, 4), (.020, -.082, .285, (.6, -.8, .6), .022, 6), (.045, .072, .205, (.8, .7, .05), .022, 5), (.005, -.045, .328, (.5, -.3, 1.), .019, 3)]
    for i, (x, y, z, up, R_, mt) in enumerate(HD):
        tip = p + np.array((x, y, z)); up = C.unit(np.array(up)); bk = tip - up * .009; k1 = p + (x * .16 + .004, y * .16, .150); k2 = k1 + (bk - k1) * .45 + r.normal(size=3) * .009; k3 = bk - up * .020 + r.normal(size=3) * .003; b.tube(np.vstack([curve([p + (0, 0, .09), k1, k2], 4), curve([k2, k3, bk], 4)[1:]]), .0013, 6, 1, False); head(tip, up, R_ * r.uniform(.94, 1.06), mt, (1., .8, 1.15)[i % 3])
        for k in range(4): o = k1 + (k2 - k1) * r.uniform(.2, 1.); a = math.atan2(y, x + .02) + r.normal() * 1.1; leaf(o, (math.cos(a), math.sin(a), r.uniform(-.25, .75)), r.uniform(.034, .062), r.uniform(.0095, .0150), i + k)
    for i in range(5): a = r.uniform(-2.2, 1.6); o = p + (.04 * math.cos(a), .05 * math.sin(a), r.uniform(.21, .30)); b.tube(curve([p + (0, 0, .13), p + (.012 * math.cos(a), .012 * math.sin(a), .18), o], 5), .0009, 5, 1, False); b.blob(o, (.0055, .0055, .0080), 2, .10, mat=3 + i % 4); b.blob(o - (0, 0, .005), (.0045, .0045, .0042), 2, .1, mat=1)
    b.obj('room_flower', [m['china'], m['stem'], m['leaf'], m['petal'], m['petal2'], m['petal3'], m['petal4']], angle=80)
def wires(m):
    b = C.B(370); F = ZF + .006; w = X0
    b.box((w + .055, 1.775, F + .017), (.042, .245, .030), R=C.rot(0, 0, 8), mat=1, bev=.005); [b.box((w + .055 + .003 * i, 1.70 + i * .048, F + .046), (.028, .030, .030), R=C.rot(0, 0, 8 + i * 7), mat=0 if i % 2 else 1, bev=.005) for i in (0, 1, 3)]; b.cyl((w + .055, 1.873, F + .032), (w + .055, 1.873, F + .034), .004, k=12, mat=2)
    C1 = [([(w + .06, 1.70, F + .062), (w + .05, 1.69, F + .12), (w + .012, 1.80, F + .20), (w + .010, 1.905, F + .33), (w + .012, 1.98, CZ + .02), (w + .05, 2.12, CZ + .07), (w + .10, 2.28, CZ + .16)], .0034, 0), ([(w + .06, 1.75, F + .062), (w + .065, 1.77, F + .16), (w + .014, 1.86, F + .22), (w + .010, 1.915, F + .40), (w + .03, 2.02, CZ + .008), (w + .09, 2.20, CZ + .010), (w + .13, 2.36, CZ + .02)], .0026, 0), ([(w + .065, 1.845, F + .062), (w + .08, 1.86, F + .13), (w + .03, 1.88, F + .05), (w + .12, 1.86, F + .006), (w + .20, 1.80, F + .006), (w + .16, 1.70, F + .012), (w + .10, 1.76, F + .008), (w + .18, 1.86, F + .010), (w + .24, 1.74, F + .005), (w + .12, 1.66, F + .006), (w + .055, 1.655, F + .014)], .0030, 1),
          ([(w + .055, 1.66, F + .016), (w + .035, 1.55, F + .006), (w + .030, 1.40, F + .006), (w + .034, 1.28, F + .008), (w + .05, 1.215, F + .01), (w + .30, YS + .035, F + .006), (w + .72, YS + .028, F + .006)], .0036, 1), ([(w + .10, 2.36, CZ + .20), (w + .05, 2.40, CZ + .12), (w + .04, 2.55, CZ + .012), (w + .06, 2.70, CZ + .008), (w + .03, 2.84, CZ + .02), (w + .006, 2.86, CZ + .20), (w + .006, 2.865, 1.80)], .0026, 1), ([(w + .13, 2.50, CZ + .02), (w + .05, 2.62, CZ + .012), (w + .07, 2.76, CZ + .006), (w + .05, 2.86, CZ + .010), (w + .09, 2.92, CZ + .02)], .0022, 0)]
    for P, rr, mt in C1: cord(b, P, rr, mt)
    b.obj('room_wires', [m['cable'], m['wcable'], m['red']])
# ================================================================ 벽 아래·걸린 것
def hang(b, p, R, w, h, seed, mat=0, folds=7, gather=.35, amp=.018, n=(60, 50)):
    """못 하나에 걸린 천: 위는 모이고 아래로 퍼지며 세로 주름"""
    U, V = np.meshgrid(np.linspace(-1, 1, n[0]), np.linspace(0, 1, n[1])); g = gather + (1 - gather) * C.smooth(V, 0, .75) ** .8; x = U * w / 2 * g + .010 * N3(V * 2, U * 2, seed); f = np.sin(U * folds + 1.6 * N3(U * 2, V * 1.2, seed) * 4 + seed); y = -V * h * (1 - .05 * U ** 2) + .02 * (1 - V) ** 2 * (-(np.abs(U) ** 1.5)) * 2 + .006 * N3(U * 4, 0, seed + 1); z = .022 + amp * (.35 + .65 * V) * (f + 1) + .012 * (1 - V) * (1 - U ** 2) + .008 * N3(U * 3, V * 4, seed + 2)
    with on(b, p, R): P = np.stack([x, y, z], 2); b.grid(P, np.stack([U * w / 2, -V * h], 2), mat, flip=True); b.grid(P - (0, 0, .0022), np.stack([U * w / 2, -V * h], 2), mat)
def vest(m):
    """꽃무늬 누빔 조끼. 옷걸이에 걸려 문 옆 못에 매달림"""
    b = C.B(400); L, hw = .60, .245; p = (-2.755, YS + .062, 2.235); r = np.random.default_rng(3)
    with on(b, p, S_, 1.5):
        nx, nt = 60, 120; T = np.linspace(0, 1, nt)[:, None]; arm = lambda t: np.where(t < .36, .188 - .030 * np.sin(np.clip(t / .36, 0, 1) * np.pi * .62) + .062 * C.smooth(t, .22, .37) ** 1.4, .220 + (t - .36) * .050); inn = lambda t: np.where(t < .34, .070 * np.clip(1 - t / .34, 0, 1) ** .75, 0) + .0035
        for s in (-1, 1):
            q = np.linspace(0, 1, nx)[None]; xi, xo = inn(T), arm(T); X = xi + (xo - xi) * q; z = -L * T - .040 * (np.clip((X - .06) / .13, 0, 1)) * (1 - C.smooth(T, 0, .45)) + (.012 * q * (s > 0)) * C.smooth(T, .5, 1); D = .045 * np.sqrt(np.clip(1.02 - (X / .262) ** 2, 0, 1)) + .018 * np.sin(X * 26 + T * 3 + s) * C.smooth(T, .2, 1) + .010 * N3(X * 7, T * 4, s + 2); a, c = (X + z) / .046, (X - z) / .046; Q = (np.abs(np.sin(a * np.pi)) * np.abs(np.sin(c * np.pi))) ** .42; P = np.stack([s * X, z, D + .0130 * Q], 2); uv = np.stack([s * X + s * .013, z], 2); b.grid(P, uv, 0, flip=s > 0); b.grid(P - (0, 0, .012), uv, 2, flip=s < 0)
            for E, rr in ((P[:, 0], .0055), (P[:, -1], .0062), (P[-1], .0055), (P[0], .006)): b.tube(E[::2] - (0, 0, .004), rr, 8, 1)
            pk = [(s * .085, -.41, 0), (s * .175, -.375, 0)]; tt = np.linspace(0, 1, 9)[:, None]; I = lambda x, zz: P[int(np.argmin(np.abs(P[:, 30, 1] - zz))), int(np.argmin(np.abs(np.abs(P[60, :, 0]) - abs(x)))), 2]; K = np.array(pk[0]) + (np.array(pk[1]) - np.array(pk[0])) * tt; K[:, 2] = [I(k[0], k[1]) + .004 for k in K]; b.tube(K, .005, 8, 1)
        for i in range(5): b.lathe([(0, .0052), (.0075, .0045), (.0085, .001), (.0085, -.004)][::-1], (.0, -.235 - i * .082, .062 + .0 * i), 18, 3)
        U, V = np.meshgrid(np.linspace(-1, 1, 30), np.linspace(0, 1, 30)); b.grid(np.stack([U * (.185 + .05 * V), -.005 - .035 * np.clip((np.abs(U) * .185 - .06) / .13, 0, 1) * (1 - V) - V * L * .97, .004 + .010 * (1 - U ** 2)], 2), None, 2, flip=True); a = np.linspace(-1, 1, 21); b.tube(np.stack([a * .075, .012 - .030 * (1 - np.abs(a) ** 2.) + .008, .030 - .014 * np.abs(a) + .012], 1), .0095, 10, 1)                    # 깃
        hk = curve([(0, .004, .022), (0, .030, .022), (.012, .050, .022), (.004, .072, .020), (-.014, .064, .018)], 6); b.tube(hk, .0016, 6, 4); b.tube(curve([(-.175, -.040, .020), (-.09, -.010, .024), (0, .006, .024), (.09, -.010, .024), (.175, -.040, .020)], 6), .005, 8, 4)
    b.obj('room_vest', [m['vest'], m['maroon'], m['cream'], m['ivory'], m['blue']]); b = C.B(401); q = np.array((-2.755, YS, 2.300)); b.cyl(q, q + (0, .085, .004), .0022, k=8); b.obj('room_vestnail', [m['nail']])
def garment(m, name, p, mt, trim, seed):
    """목고리로 못에 건 윗옷. 팔을 벌린 옷본을 못 한 점에 걸어 떨어뜨린 천 계산"""
    st = .0125; xs, ys = np.arange(-.66, .661, st), np.arange(0, .661, st); X, Y = np.meshgrid(xs, ys); ax = np.abs(X); top = .045 * np.clip((ax - .07) / .16, 0, 1) + .06 * np.clip((ax - .23) / .43, 0, 1); inside = (Y >= top - .006) & ((ax < .235 + .02 * Y) | ((Y < top + .165 - .055 * np.clip((ax - .23) / .43, 0, 1)) & (ax < .66))); idx = -np.ones(X.shape, int); idx[inside] = np.arange(inside.sum()); q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], 2).reshape(-1, 4); q = q[(q >= 0).all(1)]; xx, yy = X[inside], Y[inside]
    g = .34 + .66 * C.smooth(yy + np.maximum(np.abs(xx) - .07, 0) * 1.2, 0, .20); V0 = np.stack([p[0] - xx * g, YS + .050 + .022 * np.sin(xx * 75) * (1 - g) * 1.4 + .012 * N3(xx * 5, yy * 5, seed), p[2] - yy], 1); pin = ((np.abs(xx) < .070) & (yy < .02)).astype(float); uv = np.stack([xx, -yy], 1)
    def sim():
        b = C.B(1); b.add(V0, q, uv); o = b.obj('room_tmpg', [m[mt]]); w = C.B(2); w.box((p[0], YS - .15, 1.7), (2., .3, 2.6)); w.box((X0 - .15, 1.6, 1.7), (.3, 1.6, 2.6)); w = w.obj('room_tmpgw', [m[mt]]); V = C.drape(o, [w], 110, .30, 9., .35, pin=pin, gap=.006); [bpy.data.objects.remove(z) for z in (o, w)]; return dict(V=V)
    sim.V0 = V0; V = C.cached('room/' + name, sim)['V']; b = C.B(seed); b.add(V, q, uv); edge = (np.abs(xx) < .008) & (yy > .02); K = V[edge][np.argsort(yy[edge])]; pt = K[:, 1].copy(); near = lambda i: V[np.hypot(*(uv - (0.012, -i)).T).argmin()]; [b.blob(near(.08 + .10 * i) + (0, .008, 0), (.0075, .004, .0075), 2, 0, mat=1) for i in range(6)]
    b.cyl((p[0], YS, p[2] - .004), (p[0], YS + .075, p[2] + .006), .0024, k=8, mat=2); o = b.obj('room_' + name, [m[mt], m[trim], m['nail']], angle=180); md = o.modifiers.new('so', 'SOLIDIFY'); md.thickness = .0035; md = o.modifiers.new('sub', 'SUBSURF'); md.levels = md.render_levels = 1
def clutter(m):
    """겹쳐 놓인 것: 고지서 집게, 밭일 모자, 끼운 사진, 감귤 상자, 방석, 접은 신문, 상비약"""
    b = C.B(500)
    for i, (dx, dz, ro, nm) in enumerate(((0, 0, 1.5, 'bill'), (.006, -.012, -3., 'bag'), (-.008, -.022, 4., 'bill'))):
        with on(b, (X0 + .014 - i * .0035, 1.375 + dx, 1.36 + dz), W_, ro, 3): pic(b, 'print', nm, .118, .158, 0, 0, n=9, fn=lambda P, i=i: P + np.stack([P[..., 0] * 0, P[..., 0] * 0, .016 * np.clip(-P[..., 1] / .079, 0, 1) ** 2 * (1 + i * .5) + .004 * np.sin(P[..., 0] * 30 + i)], 2)); b.grid([[(-.059, -.079, -.0008), (.059, -.079, -.0008)], [(-.059, .079, -.0008), (.059, .079, -.0008)]], mat=1)
    with on(b, (X0 + .012, 1.375, 1.442), W_, 1.): b.box((0, -.006, 0), (.052, .018, .016), mat=2, bev=.003); b.tube(curve([(-.014, .002, .004), (-.012, .020, .002), (0, .028, 0), (.012, .020, .002), (.014, .002, .004)], 5), .0011, 6, 3)
    b.obj('room_bills', [m['print'], m['paper'], m['black'], m['nail']]); b = C.B(501)                 # 모자: 챙이 넓은 꽃무늬 밭일 모자
    with on(b, (X0 + .050, 3.015, 1.655), W_, -8, 16):
        a = np.linspace(0, 2 * np.pi, 97); pr = np.array([(0, .098), (.035, .097), (.066, .088), (.082, .070), (.088, .040), (.090, .012), (.096, .004), (.118, -.002), (.142, .002), (.150, .006)]); A, K = np.meshgrid(a, np.arange(len(pr))); r_ = pr[K, 0] * (1 + .035 * np.sin(A * 2 + 1) + .02 * np.sin(A * 5)); z = pr[K, 1] * (1 + .10 * N3(np.cos(A) * 2, np.sin(A) * 2, 3)) + np.clip((pr[K, 0] - .09) / .06, 0, 1) * (.014 * np.sin(A * 3 + .6) + .010 * np.sin(A * 7)) + .012; P = np.stack([r_ * np.cos(A), r_ * np.sin(A) * 1.06, z], 2); b.grid(P[::-1], P[::-1, :, :2] + .07, 0); b.grid(P - (0, 0, .0018), None, 1); b.tube(P[-1], .0028, 6, 1); b.tube(P[5] + (0, 0, .004), .0050, 8, 1); cord(b, [(.088, -.02, .01), (.10, -.10, .012), (.06, -.20, .008), (.075, -.27, .010)], .0022, 2)
    b.obj('room_hat', [m['hat'], m['ivoryc'], m['string']]); b = C.B(502)
    with on(b, (X0 + .062, 2.535, 2.128), W_, 7, 7): pic(b, 'photo', 'coll', .088, .064, .004, 0, (.016, .238, .314, .522), 5, lambda P: P + np.stack([P[..., 0] * 0, P[..., 0] * 0, .006 * (P[..., 0] / .044) ** 2], 2)); b.grid([[(-.044, -.032, .003), (.044, -.032, .003)], [(-.044, .032, .003), (.044, .032, .003)]], mat=1)
    b.obj('room_tucked', [m['photo'], m['paper']]); b = C.B(503); w, d, h = .37, .27, .205; T = .005         # 감귤 상자(열린 채, 안에 신문지)
    with b.at((-2.610, 3.150, ZF + .006), rz=97):
        for sx, sy, lx, ly in ((0, -d / 2, w, T), (0, d / 2, w, T), (-w / 2, 0, T, d), (w / 2, 0, T, d)): b.box((sx, sy, h / 2), (lx + (T if ly == T else 0), ly, h), mat=0, bev=.0012)
        b.box((0, 0, .006), (w, d, .006), mat=0)
        for (sx, sy, rr, ln, wd) in ((0, -d / 2, (57, 0, 0), .13, w), (0, d / 2, (-128, 0, 0), .13, w), (w / 2, 0, (0, 112, 0), .13, d)):
            Rm = C.rot(*rr); dv = np.array([0, 0, 1.]) @ Rm.T; b.box(np.array((sx, sy, h)) + dv * ln / 2, ((wd - .004, T, ln) if rr[0] else (T, wd - .004, ln)), R=Rm, mat=0, bev=.0012)
        with C.B._At(b, mat4((0, -d / 2 - T / 2 - .0008, h * .5), N_)): pic(b, 'label', 'crate', w - .010, h - .006, 0, 1)
        with C.B._At(b, mat4((-w / 2 - T / 2 - .0008, 0, h * .5), np.array([[0, 0, -1], [-1, 0, 0], [0, 1, 0]], float))): None
        r = np.random.default_rng(41); g = np.linspace(-1, 1, 54); U, V = np.meshgrid(g, g)
        def crumple(cx, cy, z, sx, sy, amp, sd, rz):      # 접힌 면이 모난 구긴 종이: 칸마다 기울기가 다른 평면들의 이음
            q = r.random((30, 2)) * 2.3 - 1.15; gr_ = r.normal(size=(30, 2)) * 1.15; h0 = r.normal(size=30) * .35; D = np.hypot(U[..., None] - q[:, 0], V[..., None] - q[:, 1]); H = h0 + (U[..., None] - q[:, 0]) * gr_[:, 0] + (V[..., None] - q[:, 1]) * gr_[:, 1]; W = np.exp(-(D - D.min(-1, keepdims=True)) / .045); Z = (H * W).sum(-1) / W.sum(-1) * amp; ca, sa = math.cos(rz), math.sin(rz); a_ = U * sx * (1 - .10 * np.abs(N3(U * 2, V * 2, sd))) + .03 * N3(V * 3, U * 3, sd + 3) * sx * 3; c_ = V * sy + .03 * N3(U * 3, V * 3, sd + 5) * sy * 3; X_, Y_ = cx + a_ * ca - c_ * sa, cy + a_ * sa + c_ * ca; X_ = np.clip(X_, -w / 2 + .008, w / 2 - .008); Y_ = np.clip(Y_, -d / 2 + .008, d / 2 - .008); b.grid(np.stack([X_, Y_, z + Z], 2), np.stack([U * sx / .30 + sd * .37, V * sy / .30 + sd * .61], 2), 3)
        crumple(0, 0, h - .098, .20, .15, .020, 3, .1); crumple(-.075, .020, h - .060, .115, .105, .030, 7, .5); crumple(.105, -.035, h - .070, .10, .095, .028, 11, -.6)
        for i, (gx, gy, gz, gr_) in enumerate(((.055, .055, -.048, .029), (.000, -.055, -.050, .031), (.118, .070, -.052, .027), (.065, -.004, -.045, .030), (-.052, -.085, -.056, .028), (.135, .005, -.046, .026), (-.140, -.060, -.050, .027))):
            Rm = C.rot(r.uniform(-60, 60), r.uniform(-60, 60), r.uniform(0, 360)); b.blob((gx, gy, h + gz), (gr_, gr_, gr_ * .82), 4, .02, R=Rm, mat=4); b.blob(np.array((gx, gy, h + gz)) + Rm @ np.array((0, 0, gr_ * .81)), (.0035, .0035, .0018), 2, 0, R=Rm, mat=5)
    b.obj('room_crate', [m['card2'], m['ink'], m['news'], m['crnews'], m_gyul(), m['leaf']]); b = C.B(504)                                  # 방석과 그 위에 접은 신문
    with b.at((-2.700, 1.745, ZF + .004), rz=24):
        U, V = np.meshgrid(np.linspace(-1, 1, 61), np.linspace(-1, 1, 61)); e = np.maximum(np.abs(U), np.abs(V)); r_ = np.hypot(U, V); hgt = .052 * np.clip(1 - e ** 4, 0, 1) ** .5 * (1 - .70 * np.exp(-(r_ / .22) ** 2)) * (1 + .40 * N3(U * 2.5, V * 2.5, 2)) + .007 * np.abs(np.sin(np.arctan2(V, U) * 9)) * np.exp(-((r_ - .3) / .25) ** 2); X, Y = U * .215 * (1 - .05 * V ** 2), V * .215 * (1 - .05 * U ** 2); b.grid(np.stack([X, Y, .010 + hgt], 2)); b.grid(np.stack([X, Y, .010 - .010 * np.clip(1 - e ** 6, 0, 1)], 2)[::-1]); bd = np.concatenate([np.stack([X[0], Y[0]], 1), np.stack([X[:, -1], Y[:, -1]], 1), np.stack([X[-1, ::-1], Y[-1, ::-1]], 1), np.stack([X[::-1, 0], Y[::-1, 0]], 1)]); b.tube(np.column_stack([bd, np.full(len(bd), .011)])[::2], .0052, 8, 1, False)
        b.blob((0, 0, .032), (.012, .012, .006), 2, 0, mat=1)
        with b.at((.035, -.045, .062), rx=2, ry=-3, rz=-32): [b.box((0, .002 * i, .0022 * i), (.27, .19, .0016), mat=2, bev=.0006) for i in range(4)]; b.grid(*news_top(.268, .188, .0084), 3)
    b.obj('room_bangseok', [m['cordu'], m['maroon'], m['news'], m['print']])
def news_top(a, c, z):
    x, y, w, h = json.load(open(TX + 'print.json'))['news']; U, V = np.meshgrid([0, 1.], [0, 1.]); return np.stack([(U - .5) * a, (V - .5) * c, U * 0 + z], 2), np.stack([x + w * U, y + h * V], 2)
def southwall(m):
    garment(m, 'cardigan', (-3.035, YS, 2.26), 'cardi', 'ivory', 3); garment(m, 'jumper', (-.36, YS, 2.24), 'navy', 'ivory', 7)
    b = C.B(412)                                                                                         # 스위치·콘센트·전선 몰딩
    with on(b, (-.735, YS + .004, 2.02), S_, .8): b.box((0, 0, .004), (.072, .118, .009), mat=0, bev=.003); [b.box((0, .022 - i * .042, .0095), (.040, .036, .007), R=C.rot(4 if i else -4), mat=0, bev=.002) for i in (0, 1)]; [b.cyl((0, s * .050, .008), (0, s * .050, .0095), .0028, k=10, mat=1) for s in (-1, 1)]
    with on(b, (-.70, YS + .004, 1.10), S_, -1.2): b.box((0, 0, .004), (.075, .118, .009), mat=0, bev=.003); [b.lathe([(0, .0092), (.0185, .0092), (.0195, .0098)], (0, s * .028, 0), 28, 0) for s in (-1, 1)]; [b.cyl((q * .0095, .028, .009), (q * .0095, .028, .0099), .0024, k=10, mat=2) for q in (-1, 1)]; b.cyl((0, -.028, .009), (0, -.028, .042), .017, .015, 20, mat=0)
    b.box((-.735, YS + .009, 2.52), (.016, .012, .88), mat=0, bev=.002); b.box((-2.46, YS + .009, .99), (.075, .012, .118), mat=0, bev=.003); b.cyl((-2.46, YS + .012, .965), (-2.46, YS + .045, .965), .017, .015, 20, mat=0); cord(b, [(-2.46, YS + .045, .962), (-2.46, YS + .055, .92), (-2.47, YS + .04, .85), (-2.50, YS + .028, ZF + .008)], .0036, 0)
    cord(b, [(-.70, YS + .046, 1.072), (-.70, YS + .06, 1.02), (-.69, YS + .035, .90), (-.66, YS + .04, ZF + .010), (-.60, 1.40, ZF + .010), (-.66, 1.55, ZF + .012), (-.60, 1.66, ZF + .016)], .0034, 0); b.obj('room_switch', [m['ivory'], m['nail'], m['black']])
    b = C.B(413)                                                                                         # 파리채
    with on(b, (-2.475, YS + .012, 2.10), S_, 3.): b.tube([(0, -.33, .006), (0, .08, .008)], .0032, 8, 0); X_ = np.linspace(-.045, .045, 10); [b.box((x, -.385, .006), (.0022, .105, .0018), mat=0, bev=.0004) for x in X_]; [b.box((0, -.435 + i * .0114, .006), (.092, .0022, .0018), mat=0, bev=.0004) for i in range(10)]; b.tube([(-.046, -.437, .006), (.046, -.437, .006), (.046, -.333, .006), (-.046, -.333, .006), (-.046, -.437, .006)], .0024, 6, 0); b.cyl((0, .074, -.012), (0, .074, .016), .0016, k=6, mat=1)
    b.obj('room_swat', [m['pink'], m['nail']])
    b = C.B(414); zs = 2.665; b.box((-1.60, YS + .120, zs), (1.80, .225, .014), mat=3, bev=.002, grain=0); b.box((-1.60, YS + .226, zs - .004), (1.80, .014, .032), mat=3, bev=.003, grain=0); [b.box((x, YS + .075, zs - .055), (.022, .13, .085), mat=0, bev=.003) for x in (-2.40, -.80)]; b.box((-2.20, YS + .125, zs + .085), (.36, .20, .155), mat=1, bev=.004, R=C.rot(0, 0, 4)); b.box((-2.20, YS + .125 + .1012, zs + .085), (.050, .002, .154), mat=4, bev=.0004, R=C.rot(0, 0, 4)); b.box((-2.16, YS + .12, zs + .185), (.30, .17, .042), mat=2, bev=.004, R=C.rot(0, 0, -5)); b.box((-2.17, YS + .12, zs + .222), (.24, .15, .030), mat=5, bev=.004, R=C.rot(0, 0, 8)); b.box((-1.93, YS + .10, zs + .10), (.10, .15, .20), mat=5, bev=.005, R=C.rot(0, 0, -7)); b.box((-.86, YS + .115, zs + .065), (.25, .18, .115), mat=5, bev=.004, R=C.rot(0, 0, -6)); b.box((-.87, YS + .115, zs + .13), (.262, .19, .022), mat=5, bev=.004, R=C.rot(0, 0, -6)); [b.cyl((-1.02 + .012 * i, YS + .03, zs + .012), (-1.03 + .012 * i, YS + .215, zs + .30 + .01 * i), .009, k=10, mat=0) for i in range(0)]
    b.obj('room_shelf', [m['wood3'], m['card'], m['blue'], m['ply'], m['paper'], m['ivory']]); bundle(m, 'a', (-1.67, YS + .140, zs + .009), (.21, .115, .120), 'bojagi', 5); quilts(m, 'a', (-1.24, YS + .125, zs + .010), .44, .225, .25, ('ibul2', 'yo'), 3)
def quilts(m, n, p, w, d, h, ms, seed, rz=0):
    """갠 이불 몇 채: 접힌 등이 앞으로 보인다"""
    b = C.B(seed + 700); r = np.random.default_rng(seed); z = 0.
    for i, k in enumerate(ms):
        hh = h / len(ms); L = 2; dw = w * r.uniform(.92, 1.0)
        for j in range(L):
            c = z + hh * (j + .5) / L; u, a = np.meshgrid(np.linspace(-1, 1, 50), np.linspace(-np.pi * .5, np.pi * 1.5, 41)); rz = hh / L * .62; e = np.clip(1 - np.abs(u) ** 14, 0, 1) ** .4; prof = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .35; y = prof * (d / 2 * r.uniform(.92, 1.0) + .030 * N3(u * 2.2, a * .5, j + i * 7) * d / .22 + .006 * np.sin(u * 23 + 5 * N3(u * 2, a, 4) * 4)); zz = c + np.sin(a) * rz * (1 + .55 * N3(u * 3, np.sin(a) * 1.5, j + 3)) * e + .26 * hh / L * N3(u * 1.7, j * 3., i) - .012 * np.abs(u) ** 3; b.grid(np.stack([u * dw / 2 * (1 + .02 * np.sin(a)), y, zz], 2), np.stack([u * dw / 2 + i, y + zz], 2), i, flip=True)
        z += hh
    b.obj('room_quilts_' + n, [m[k] for k in ms], p, (0, 0, rz))
def bundle(m, n, p, s, mt, seed):
    """보자기에 싼 이불 보따리: 네 귀를 모아 매듭지어 굵은 주름이 매듭에서 퍼져 내려온다. 밑은 넓고 납작하다"""
    b = C.B(seed); V, F = C.ico(6); a = np.arctan2(V[:, 1], V[:, 0]); rad = np.hypot(V[:, 0], V[:, 1]); P = V.copy(); k = np.abs(P[:, :2]).max(1) / np.maximum(rad, 1e-6); P[:, :2] *= (1 / np.maximum(k, .5) ** .55)[:, None]; up = np.clip(V[:, 2], 0, 1); P[:, 2] = np.where(V[:, 2] < 0, np.maximum(V[:, 2] * 1.5, -.62), .80 * V[:, 2] ** 1.0 + .34 * np.exp(-(rad / .30) ** 1.6)); P *= (1 + .16 * C.fbm(V * 1.7 + seed, 4, seed))[:, None]
    g = np.exp(-((1 - V[:, 2]) / .95) ** 1.6) * np.clip(rad / .16, 0, 1); ph = a * 7 + 1.5 * np.sin(a * 2 + seed) + 2.2 * C.fbm(V * 1.5, 2, 2); pl = np.abs(np.sin(ph)) ** .55; P[:, 2] -= g * (1 - pl) * .33; P[:, :2] *= (1 - (.15 * (1 - pl) * np.clip(V[:, 2] + .55, 0, 1)))[:, None]; P[:, 2] += .035 * np.sin(a * 23 + 5 * C.fbm(V * 2, 2, 5)) * g; P = P * s + (0, 0, .62 * s[2]); b.add(P, F, np.stack([P[:, 0], P[:, 1] + P[:, 2]], 1), edge=0.)
    top = np.array((0, 0, P[rad < .1, 2].max() + .004)); b.blob(top, (.031, .025, .021), 4, .22, 2.6, seed=5); T = np.linspace(0, 2 * np.pi, 30); [b.tube(np.stack([.027 * np.cos(T) * math.cos(q) - .010 * np.sin(T) * math.sin(q), .027 * np.cos(T) * math.sin(q) + .010 * np.sin(T) * math.cos(q), .018 * np.sin(T)], 1) + top + (0, 0, .004), .0085 + .002 * np.sin(T * 3), 10, 0, False) for q in (.5, 1.9)]
    for i in range(4):                                             # 귀 넷: 솟았다가 늘어진다
        g = i * 1.57 + .5 + (.3, -.2, .1, -.35)[i]; L = (.125, .105, .135, .110)[i]; e = np.array([math.cos(g), math.sin(g), 0]); sd = np.array([-e[1], e[0], 0]); T, W = np.meshgrid(np.linspace(0, 1, 18), np.linspace(-1, 1, 11), indexing='ij'); wd = .010 + .036 * np.sin(np.clip(T * 1.12, 0, 1) * np.pi) ** .9 * (1 - .3 * T); hz = .055 * np.sin(np.clip(T * 1.7, 0, 1) * np.pi * .62) - .085 * T ** 2.2 * L / .12 + .007 * np.cos(W * 7 + i) * (1 - T * .4); Q = top + e * (T * L * (1 - .25 * T))[..., None] + sd * (W * wd)[..., None] + np.array([0, 0, 1]) * hz[..., None]; uv = np.stack([T * L, W * wd], 2) + i; b.grid(Q, uv); b.grid((Q - (0, 0, .0012))[::-1], uv[::-1])
    b.obj('room_bundle_' + n, [m[mt]], p, angle=80)
def corner(m):
    """남서 구석과 달력 밑: 방 빗자루, 효자손, 쓰레기통, 접은 방석"""
    b = C.B(420); q = np.array((X0 + .012, 1.262, 1.98)); b.cyl(q, q + (.03, 0, .003), .002, k=8, mat=2)
    with on(b, (X0 + .026, 1.262, 1.955), W_, -1.5): t = np.linspace(0, 1, 12); b.tube(np.stack([.004 * np.sin(t * 3), -.46 * t, .002 + 0 * t], 1), np.interp(t, [0, 1], [.0052, .0065]), 10, 0, wob=.05); fg = curve([(0, -.45, .002), (0, -.475, .006), (0, -.492, .020), (0, -.490, .034)], 4); [b.tube(fg + (k * .0085, 0, 0), .0032, 6, 0) for k in (-1.5, -.5, .5, 1.5)]; b.box((0, -.455, .003), (.036, .020, .006), mat=0, bev=.002); b.tube(curve([(0, .004, .0), (.006, .016, -.002), (0, .028, -.004), (-.006, .016, -.002), (0, .004, 0)], 5), .0009, 5, 3)
    b.obj('room_hyojason', [m['stick'], m['stick'], m['nail'], m['string']]); r = np.random.default_rng(6); b = C.B(421)        # 갈대 방비: 구석에 세움
    base = np.array((X0 + .10, 1.275, ZF + .004)); d = C.unit(np.array((-.055, -.055, 1.))); top = base + d * .98; b.tube([base + d * .42, base + d * .70, top], [.017, .014, .012], 14, 0, wob=.04); [b.tube(np.stack([base + d * h + (math.cos(g) * rr, math.sin(g) * rr, 0) for g in np.linspace(0, 6.4, 20)]), .0022, 6, 1) for h, rr in ((.40, .021), (.405, .021), (.41, .020), (.47, .018), (.475, .018), (.96, .0135))]
    for i in range(420): a = r.random() * 6.28; q = math.sqrt(r.random()); s = base + d * (.43 + r.uniform(-.02, .02)) + np.array((math.cos(a) * .015 * q, math.sin(a) * .015 * q, 0)); e = base + np.array((math.cos(a) * .085 * q + .012, math.sin(a) * .13 * q + .02, abs(r.normal()) * .02 + .002)); e[0] = max(e[0], X0 + .012); e[1] = max(e[1], YS + .01); mid = (s + e) / 2 + np.array((math.cos(a), math.sin(a), 0)) * .012 * q; b.tube(curve([s, mid, e], 3), .0011, 3, 2, False)
    b.obj('room_broom', [m['stick'], m['red'], M.plain('room_straw', (.36, .25, .12), .8, var=.4)])
    b = C.B(422); c = (X0 + .165, 1.535, ZF + .004)                                                        # 쓰레기통 + 검은 비닐
    b.lathe([(0, .004), (.082, .004), (.088, .010), (.108, .245), (.114, .250), (.114, .256), (.106, .256), (.100, .23), (.080, .02), (0, .016)], c, 56, 0); a = np.linspace(0, 2 * np.pi, 121); k = np.linspace(0, 1, 9); A, K = np.meshgrid(a, k); cr = N3(np.cos(A) * 4, np.sin(A) * 4, K * 2) * .026 + .0016 * np.sin(A * 17 + 4 * np.cos(A * 3)); prof = np.interp(K, [0, .3, .45, .55, 1], [.095, .101, .112, .121, .124 ]); zz = np.interp(K, [0, .3, .45, .55, 1], [.12, .235, .262, .258, .19]); b.grid(np.stack([c[0] + (prof + cr * (.3 + K)) * np.cos(A), c[1] + (prof + cr * (.3 + K)) * np.sin(A), c[2] + zz + cr * .8 * K], 2), mat=1); b.grid(np.stack([c[0] + (prof + cr * (.3 + K) - .0012) * np.cos(A), c[1] + (prof + cr * (.3 + K) - .0012) * np.sin(A), c[2] + zz + cr * .8 * K], 2)[::-1], mat=1)
    for i in range(7): b.blob((c[0] + r.normal() * .035, c[1] + r.normal() * .035, c[2] + .205 + r.random() * .03), r.uniform(.022, .036), 3, .35, 3., mat=2)
    b.obj('room_bin', [m['green'], m['bagp'], m['tissue']])
def closet(m):
    x0, x1, y0, y1 = X0 + .012, -2.50, 3.42, Y1 - .01; h = 1.84; b = C.B(430); z0 = ZF + .004; b.box(((x0 + x1) / 2, (y0 + y1) / 2 + .008, z0 + h / 2), (x1 - x0, y1 - y0 - .016, h), mat=0, bev=.004); b.box(((x0 + x1) / 2, (y0 + y1) / 2 - .006, z0 + h + .012), (x1 - x0 + .02, y1 - y0 + .012, .024), mat=0, bev=.005); w = (x1 - x0) / 2
    for i in (0, 1):
        with on(b, (x0 + w * (i + .5), y0, z0 + h * .5), N_): b.grid(np.stack([*np.meshgrid([-w / 2 + .0015, w / 2 - .0015], [-h / 2 + .002, h / 2 - .002]), np.full((2, 2), .003)], 2), np.stack(np.meshgrid([i * .5, i * .5 + .5], [0, 1.]), 2), 1); b.box((0, 0, 0), (w - .003, h - .004, .005), mat=0, bev=.0012); s = 1 if i == 0 else -1; b.box((s * (w / 2 - .022), .13, .006), (.030, .13, .004), mat=2, bev=.0015); b.tube(curve([(s * (w / 2 - .022), .165, .006), (s * (w / 2 - .022), .155, .024), (s * (w / 2 - .022), .105, .024), (s * (w / 2 - .022), .095, .006)], 5), .0035, 8, 2)
    b.obj('room_jang', [m['lacq'], m['jagae'], m['gold']]); b = C.B(431); t = z0 + h + .024; b.box((-2.98, 3.66, t + .10), (.38, .34, .20), R=C.rot(0, 0, 4), mat=0, bev=.004); b.box((-2.97, 3.655, t + .206), (.39, .35, .012), R=C.rot(0, 0, 4), mat=0, bev=.003); b.box((-2.985, 3.483, t + .11), (.10, .004, .05), R=C.rot(0, 0, 4), mat=1); b.obj('room_jangbox', [m['card'], m['paper']]); bundle(m, 'b', (-2.68, 3.66, t), (.17, .20, .13), 'maroon', 9)
    b = C.B(432); b.box((-.35, 3.64, ZF + .32), (1.0, .50, .62), mat=0, bev=.005); [b.box((-.35, 3.385, ZF + .13 + i * .19), (.94, .012, .175), mat=0, bev=.004) for i in range(3)]; [b.blob((-.35 + s * .25, 3.372, ZF + .13 + i * .19), .012, 2, 0, mat=1) for i in range(3) for s in (-1, 1)]; b.obj('room_seorap', [m['wood3'], m['gold']])
def bedding(m):
    """동쪽: 전기장판 위에 대충 개어 밀어 둔 요와 꽃이불, 메밀 베개"""
    b = C.B(440); X, Y = np.meshgrid(np.linspace(-.66, .13, 60), np.linspace(1.42, 3.22, 90)); e = np.minimum(np.minimum(X + .66, .13 - X), np.minimum(Y - 1.42, 3.22 - Y)); Z = ZF + .006 + .009 * C.smooth(e, 0, .012) + .004 * (N3(X * 3, Y * 3, 1) + .3); b.grid(np.stack([X, Y, Z], 2)); b.obj('room_jeongi', [m['jangp']]); quilts(m, 'b', (-.215, 2.50, ZF + .014), 1.02, .62, .40, ('yo', 'pinkc', 'ibul'), 8, 88)
    b = C.B(446); V, F = C.ico(5); P = np.sign(V) * np.abs(V) ** np.array([.62, .5, 1.]); P = P * (.115, .225, .050) * (1 + .10 * C.fbm(V * 3, 4, 3))[:, None]; e = np.exp(-((V[:, 2]) / .05) ** 2); P[:, :2] *= (1 + .03 * e)[:, None]
    with b.at((-.465, 1.545, ZF + .066), rz=-52): b.add(P, F, P[:, :2] * 1.5)
    b.obj('room_pillow', [m['vest']]); b = C.B(447)
    with b.at((-.52, 1.86, ZF + .030), rz=24): b.box((0, 0, 0), (.072, .125, .028), mat=0, bev=.008); b.cyl((0, .02, .013), (0, .02, .022), .021, .019, 24, mat=1); b.box((0, -.038, .0145), (.030, .012, .003), mat=2, bev=.001)
    cord(b, [(-.505, 1.915, ZF + .03), (-.47, 1.96, ZF + .02), (-.40, 1.93, ZF + .02), (-.36, 2.02, ZF + .022)], .0036, 0); b.obj('room_control', [m['ivory'], m['black'], m['red']])
def lamp(m):
    b = C.B(450); c = np.array((-1.90, 2.50, CEIL - .012)); b.box(c + (0, 0, -.018), (.50, .50, .030), mat=0, bev=.006); b.box(c + (0, 0, -.055), (.46, .46, .055), mat=1, bev=.022); p = c + (.10, -.20, -.07); b.tube(curve([p, p + (.002, .001, -.25), p + (-.003, .002, -.52), p + (.001, 0, -.66)], 5), .0010, 5, 2); b.blob(p + (.001, 0, -.665), .006, 2, .2, mat=2); b.tube(curve([p + (.001, 0, -.67), p + (.004, .003, -.69), p + (.007, -.002, -.70)], 4), .0014, 5, 2); b.obj('room_lamp', [m['ivory'], m['dead'], m['string']])
def litter(m):
    """바닥 부스러기·머리카락·실밥·구석 먼지"""
    r = np.random.default_rng(77); b = C.B(460); n = 260; P = np.stack([r.uniform(X0 + .04, -.7, n), r.uniform(Y0 + .06, 3.4, n)], 1); I = r.random(n) < .55; P[I, 0] = X0 + .035 + np.abs(r.normal(size=I.sum())) * .05; J = ~I & (r.random(n) < .4); P[J, 1] = Y0 + .06 + np.abs(r.normal(size=J.sum())) * .05
    for x, y in P: s = r.uniform(.0006, .0019); x = X0 + .04 if math.hypot(x + 1.9535, y - 1.946) < .015 else x; b.blob((x, y, ZF + .0015 + s * .4), (s * r.uniform(.8, 1.8), s, s * .6), 1, .3, 3., mat=int(r.integers(0, 3)))
    for i in range(46): x, y = (r.uniform(-3.1, -1.0), r.uniform(1.3, 3.3)); a = r.random() * 6.28; L = r.uniform(.03, .10); t = np.linspace(0, 1, 9); k = r.normal() * 2.4; an = a + k * t + np.sin(t * 5 + i) * .5; Q = np.stack([x + np.cumsum(np.cos(an)) * L / 9, y + np.cumsum(np.sin(an)) * L / 9, ZF + .0024 + .0022 * np.abs(np.sin(t * 4))], 1); b.tube(Q, .00016 if i % 5 else .00040, 3, 3 if i % 5 else 4, False)
    for i in range(20): x, y = (X0 + r.uniform(.03, .07), r.uniform(1.25, 3.4)) if i % 2 else (r.uniform(-3.1, -2.4), YS + r.uniform(.03, .07)); [b.tube(np.array((x, y, ZF + .006)) + np.cumsum(r.normal(size=(9, 3)) * (.004, .004, .0016), 0) * .6, .00022, 3, 0, False) for _ in range(9)]
    b.obj('room_litter', [m['dust'], M.plain('room_crumb', (.42, .28, .13), .8), M.plain('room_crumb2', (.10, .06, .04), .8), m['hair'], m['pinkc']])
def build():
    m = mats(); shell(m); photos(m); calendar(m); clock(m); console(m); lace(m); tv(m); stuff(m); wires(m); vest(m); southwall(m); clutter(m); corner(m); closet(m); bedding(m); lamp(m); litter(m)
    dg = sum(len(p.vertices) - 2 for o in C.here().objects if o.type == 'MESH' for p in o.data.polygons); print('ROOM 삼각형', dg, flush=True)
