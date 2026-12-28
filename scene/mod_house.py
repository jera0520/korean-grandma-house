"""mod_house.py — 집 겉: 기단·댓돌·기둥·툇마루·바깥벽·안방문·마루방 새시·작은방·부엌문·지붕·처마 밑·전기·굴뚝. 자리 숫자는 plan.py, 그림은 tex/house/make_tex.py."""
import math, traceback, numpy as np, bpy
from lib import core as C, mats as M
from plan import *
O = C.OWN + '/house/'; T, B, fbm, sm = M.T, C.B, C.fbm, C.smooth
SL = (RIDGE_Z - 2.83) / (RIDGE_Y - EAVE_Y); TH = math.atan(SL); CT, ST = math.cos(TH), math.sin(TH)      # 지붕 경사
def roof_z(y): return 2.83 + SL * (np.asarray(y, float) - EAVE_Y)            # 슬레이트 가운데 높이
def raft_z(y): return EAVE_Z + .052 + SL * (np.asarray(y, float) - EAVE_Y)   # 서까래 가운데 높이
# ================================================================ 재질
def plume(t, x, y, z, n, m):
    """부엌문 위로 번진 그을음(0~1, 세계 자리). 문 한가운데가 가장 짙고 위로 갈수록 퍼지며 옅어진다. 부엌 앞 말고는 0"""
    hz = (z - 1.98).max(0.); ax = t.math('ABSOLUTE', x + 4.70 + (n - .5) * .5); d = ((ax - hz * .20 - .72) / (hz * .28 + .18)).max(0.); return (t.math('EXPONENT', (d * d) * -1., 0.) * z.step(1.90, 2.06) * y.step(.7, .3) * y.step(-1.25, -.35) * (1.06 - hz * .24) * (m * .7 + n * .6 + .42).clamp()).clamp()
def W(name, tex='rough_wood', rot=90, size=.75, tint=(1, 1, 1), sat=1., val=1., con=1., ro=(.45, .92), bp=.0022, foot=None, hand=None, sun=0., soot=None, wear=None, dus=0., var=.14, spec=.22, gloss=0., plum=0.):
    """묵은 나무. foot=(z0,z1,k) 물 먹은 밑동, hand=(z,폭,k) 손때, sun 앞(-y)을 보는 면이 허옇게 바램, soot=(z0,z1,k) 위로 갈수록 그을음"""
    if name in M._M and M._M[name].name in bpy.data.materials: return M._M[name]
    t = T(name); u = t.uv(); p = t.pos(); r = t.attr('rnd'); v = t.map(u, 1. / size, rot); v = t.n('ShaderNodeVectorMath', {0: v, 1: t.vec(r * 13.7, r * 7.9, 0.)}, operation='ADD'); c = t.tex(M.ph(tex, 'diff'), v); q = M.ph(tex, 'disp'); f = t.noise(t.map(u, (14., 420., 1.)), 1., 5, .65)
    h = t.tex(q, v, True) if q else f; ra = t.tex(M.ph(tex, 'rough'), v, True); c = t.con(t.hsv(c, .5, sat, val), con); c = t.mul(c, tint); n = t.noise(p, 1.7, 6, .65); m = t.noise(p, 9., 5, .65); c = t.mul(c, t.gray(n * .75 + .62)); c = t.mul(c, t.gray(f * .55 + .72)); c = t.mul(c, t.gray(t.rng(r, 0., 1., 1. - var, 1. + var, False))); R = t.rng(ra, .2, .95, ro[0], ro[1], False) + (n - .5) * .18; nx, ny, nz = t.xyz(t.nrm()); x, y, z = t.xyz(p)
    if sun: s = (ny * -1.).step(.2, .9) * (m * .6 + n * .7).step(.35, .85) * sun; c = t.mix(s, c, t.mul(t.gray(f * .5 + .75), (.30, .265, .215)))
    if hand: g = (z - hand[0]) / hand[1]; g = t.math('EXPONENT', (g * g) * -1., 0.) * (m * .8 + .5).clamp() * hand[2]; c = t.mix(g, c, t.mul(c, (.50, .40, .32))); R = R - g * .30
    if foot: g = t.rng(z + (m - .5) * abs(foot[1] - foot[0]) * 1.4, foot[0], foot[1], 1., 0.) * foot[2]; c = t.mix(g, c, t.mul(c, (.26, .235, .21))); R = R + g * .1; spec = g * -spec * .7 + spec
    if soot: k2 = t.noise(t.map(u, (2.2, 34., 1.)), 1., 5, .62); g = (t.rng(z + (n - .5) * .5, soot[0], soot[1], 0., 1.) * soot[2]).clamp(); c = t.mix(g, c, t.mix(.11, t.mul((.013, .0105, .0085), t.gray(f * 1.2 + k2 * 1.5 - .05)), t.mul(c, (.5, .45, .4)))); R = R + g * .25; spec = g * -.16 + spec
    if plum: g = plume(t, x, y, z, n, m) * plum; c = t.mix(g, c, t.mul((.0210, .0168, .0130), t.gray(f * 1.1 + .45))); R = R + g * .2; spec = g * -spec * .9 + spec
    H = h + (f - .5) * .5
    if wear: c, e = M.edges(t, c, *wear); H = H - e * .3
    if dus: c = M.dust(t, c, dus)
    if gloss: R = R - gloss
    return t.done(color=c, rough=R.clamp().max(.16), bump=(H, bp), spec=spec.clamp() if isinstance(spec, M.K) else spec)
def m_iron(): return M.plain('house_iron', (.050, .036, .028), .52, spots=.5, bump=.0009, metal=.55, sc=110., wear=((.16, .13, .11), .5))
def m_alu(): return M.plain('house_alu', (.33, .335, .33), .45, spots=.35, bump=.0004, metal=.72, sc=60., dus=.45, grim=(.75, 1.0, (.16, .13, .10), .5))
def m_paper():
    t = T('house_paper'); u = t.uv(); x = t.tex(O + 'door_c.png', u, ext='EXTEND'); tc = t.tex(O + 'door_t.png', u, ext='EXTEND'); h = t.tex(O + 'door_h.png', u, True, ext='EXTEND'); b = t.bump(h, .007); sh = t.lucent(t.bsdf(color=x, rough=.82, nrm=b, spec=.2, sheen=.08), tc, .56, b); a = M.K(t, x.s.node.outputs[1]); return t.end(t.n('ShaderNodeMixShader', {0: a, 1: t.n('ShaderNodeBsdfTransparent', {0: (1, 1, 1)}), 2: sh}))
def m_wall(name, img, x0, w, z0, h, band, up=(1., .94, .80), v1=1.18, dado=(.215, .262, .230), soot=False, mud=None, side=None):
    """회벽 + 아래쪽 옥색 칠한 시멘트. img: R 벗겨짐 거리, G 금 거리, B 얼룩"""
    t = T(name); p = t.pos(); x, y, z = t.xyz(p); x = y + side if side is not None else x; u = t.vec((x - x0) / w, (z - z0) / h); a = t.tex(O + img, u, True, ext='EXTEND'); pl, cr, st = t.xyz(a); w2 = t.vec(x, z, 0.); s1 = t.tex(M.ph('painted_plaster_wall', 'diff'), t.map(w2, .52)); d1 = t.tex(M.ph('painted_plaster_wall', 'disp'), t.map(w2, .52), True); s2 = t.tex(M.ph('concrete_floor_02', 'diff'), t.map(w2, .55, 20.)); d2 = t.tex(M.ph('concrete_floor_02', 'disp'), t.map(w2, .55, 20.), True); s3 = t.tex(M.ph('brown_mud_dry', 'diff'), t.map(w2, .8)); d3 = t.tex(M.ph('brown_mud_dry', 'disp'), t.map(w2, .8), True)
    n1, n2, n3 = t.noise(p, 34., 5, .65), t.noise(p, 3.2, 6, .62), t.noise(p, 130., 3, .6); lo = (z + (n2 - .5) * .012).step(band + .003, band - .003)
    U = t.mul(t.hsv(s1, .5, .12, v1), up); U = t.mul(U, t.gray(n2 * .55 + .70)); U = t.mul(U, t.gray(t.noise(p, 9., 6, .7) * .5 + .76)); g = t.xyz(t.hsv(s1, .5, 0., 1.))[0]; D = t.mul(t.gray(g * 1.25 + .48), dado); D = t.mix(n2.step(.42, .72) * .55, D, t.mul(t.gray(g * 1.1 + .55), tuple(q * .66 + .105 for q in dado))); Dc = t.mul(s2, (1.25, 1.22, 1.22)); Uc = t.mul(s3, (1.9, 1.75, 1.55)); pn = pl + (n1 - .5) * .20; pf = pn.step(.485, .515); lip = pn.step(.40, .485) * (1. - pf); flk = (n1 * .6 + n2 * .5 + n3 * .2).step(.735, .765) * lo * .85
    c = t.mix(pf, t.mix(lo, U, D), t.mix(lo, Uc, Dc)); c = t.mix(flk, c, Dc); c = t.mix(lip * .22, c, (.75, .72, .64)); ck = 1. - (cr + (n1 - .5) * .10).step(.015, .075); c = t.mix(ck * .85, c, (.035, .028, .022)); st = (st * (n2 * 1.5 + .75) + (n1 - .5) * st * .9).clamp(); c = t.mix(st * .92, c, t.mul(c, (.40, .335, .26))); k = t.noise(t.map(p, (160., 160., 7.)), 1., 3, .6); c = t.mix((z.step(band, band + 1.6) * k.step(.50, .78) * .34), c, t.mul(c, (.6, .55, .48)))
    R = t.rng(n2, .2, .8, .66, .92, False) - lo * (1. - pf) * .14; H = d1 * .35 + n3 * .05 + (1. - pf) * .55 * (1. - flk) + pf * (t.mix(lo, d3, d2)) * .5 + lip * .3 - ck * 1.1
    if mud: g = t.rng(z + (n1 - .5) * .16 + (n2 - .5) * .30, mud[0], mud[1], 1., 0.); c = t.mix(g * mud[2], c, t.mix(n1.step(.3, .7), (.15, .105, .068), (.24, .18, .125)))
    if soot: s = (t.tex(O + 'soot_k.png', u, True, ext='EXTEND') + (n1 - .5) * .12).clamp(); c = t.mix(s.step(.02, 1.) * .96, c, t.mul((.013, .011, .0088), t.gray(n1 * 1.6 + n2 * 1.0 + .1))); R = R + s * .1
    return t.done(color=c, rough=R.clamp(), bump=[(H, .0042), (d2, .0008)], spec=.14 if soot else .2)
def m_wallk():
    """부엌 바깥벽: tex/house/make_wallk.py가 그린 그림(색·높이·그을음). 가까이에서 보이는 잔 결만 얹는다"""
    t = T('house_wallk'); p = t.pos(); x, y, z = t.xyz(p); u = t.vec((x + 6.5) / 3.4, z / 3.4, 0.); c = t.tex(O + 'wallk2_c.png', u, ext='EXTEND'); h = t.tex(O + 'wallk2_h.png', u, True, ext='EXTEND'); r, s, pe = t.xyz(t.tex(O + 'wallk2_r.png', u, True, ext='EXTEND')); n, m = t.noise(p, 260., 4, .7), t.noise(p, 46., 5, .7); c = t.mul(c, t.gray((n * .55 + m * .50) * (s * .55 + .75) + .46)); return t.done(color=c, rough=r, bump=[(h, .013), (n + m * 1.2, .0011)], spec=(1. - s * 1.5).clamp() * .15 + .004)
def m_cement():
    """기단 윗면·앞면: 덧바른 시멘트, 금, 흙 튐, edge=1이면 깨진 자리"""
    t = T('house_cement'); p = t.pos(); x, y, z = t.xyz(p); nz = t.xyz(t.nrm())[2]; u = t.uv(); a = t.tex(M.ph('concrete_floor_02', 'diff'), t.map(u, .62)); h = t.tex(M.ph('concrete_floor_02', 'disp'), t.map(u, .62), True); b = t.tex(M.ph('concrete_floor_damaged_01', 'diff'), t.map(u, .34, 12.)); hb = t.tex(M.ph('concrete_floor_damaged_01', 'disp'), t.map(u, .34, 12.), True); n1, n2, n3 = t.noise(p, 1.4, 6, .62), t.noise(p, 11., 6, .68), t.noise(p, 240., 2, .6); c = t.mix(n1.step(.42, .62), t.mul(a, (.90, .95, 1.17)), t.mul(b, (2.1, 2.5, 3.4)))
    q = t.voro(t.n('ShaderNodeVectorMath', {0: t.map(p, (1., 1., .4)), 1: t.vec((t.noise(p, 3.2, 3, .5) - .5) * .34 + (t.noise(p, 21., 3, .5) - .5) * .022, (t.noise(p, 3.9, 3, .5) - .5) * .34 + (t.noise(p, 24., 3, .5) - .5) * .022, 0.)}, operation='ADD'), .62, 'DISTANCE_TO_EDGE'); ck = 1. - q.step(.0004, .0004 + n2 * .0022); ck = ck * n1.step(.36, .43); br = (t.attr('edge') + (n2 - .5) * .9).step(.42, .55); rs = t.tex(M.ph('old_stone_wall', 'diff'), t.map(u, .85, 4.)); rh = t.tex(M.ph('old_stone_wall', 'disp'), t.map(u, .85, 4.), True); c = t.mix(br, c, t.mul(t.mul(rs, (.62, .56, .50)), t.gray(n2 * .9 + .35))); c = t.mix(ck * .85, c, (.060, .049, .037)); c = t.mul(c, t.gray(n2 * .42 + .80))
    fr = 1. - nz.step(.3, .75); c = t.mix(fr, c, t.mul(c, (.66, .63, .58))); md = t.rng(z + (n2 - .5) * .20 + (n1 - .5) * .12, .03, .24, 1., 0.) * fr; dr = t.noise(t.map(p, (26., 26., 1.6)), 1., 4, .6).step(.46, .72) * fr; c = t.mix(dr * .55, c, t.mul(c, (.36, .33, .29))); c = t.mix(md * .88, c, t.mix(n2, (.085, .058, .036), (.185, .135, .090))); ms = fr * (n2 * .7 + n1 * .5).step(.58, .75) * t.rng(z, .02, .24, 1., .15); c = t.mix(ms * .45, c, (.055, .062, .028)); wl = nz.step(.5, .9) * t.rng(y + (n2 - .5) * .4, .05, .9, 0., 1.); c = t.mix(wl * .62, c, t.mul(t.mix(n2, (.17, .135, .10), (.29, .24, .185)), (1, 1, 1))); so = None
    for a_, b_, e_, f_ in [(-1.2, -.28, .47, .18), (-2.12, -.36, .20, .13)] + [(k_, 0., .15, .14) for k_ in COLS[1:]] + [(k_, .17, .06, .06) for k_ in (-3.17, -2.02, -.80, .30, 1.28, 2.22, 3.10)]: d_ = t.math('ABSOLUTE', x - a_) - e_; g_ = t.math('ABSOLUTE', y - b_) - f_; g_ = d_.max(g_); so = g_ if so is None else so.min(g_)
    so = t.rng(so + (n2 - .5) * .085 + (n1 - .5) * .05, .0, .055, 1., 0.) * nz.step(.5, .9); c = t.mix(so * .85, c, t.mix(n2.step(.3, .7), (.058, .042, .028), (.165, .125, .085))); wet = n1.step(.56, .68) * nz.step(.6, .95) * .35; c = t.mix(wet, c, t.mul(c, (.5, .5, .52)))
    R = t.rng(n2, .2, .8, .70, .93, False) - wet * .35 + br * .05; return t.done(color=c, rough=R.clamp(), bump=[(h * .8 + n2 * .5 - ck * 1.2 - br * n2 * .8 + br * rh * 2.2, .0055), (n3 + hb, .0012)], spec=.3)
def m_stone(name, tint=(.66, .62, .54), tex='rock_boulder_dry', size=.9, top=.0, cx=None, foot=None):
    """자연석. top: 디딘 가운데가 반질(세기), cx=(x,y) 그 가운데"""
    t = T(name); p = t.pos(); o = t.objco(); v = t.map(o, 1. / size, (0, 0, 0), (.13, .37, .71)); c = t.tex(M.ph(tex, 'diff'), v, box=True); h = t.tex(M.ph(tex, 'disp'), v, True, True); n, n2, n3 = t.noise(p, 6., 6, .65), t.noise(p, 38., 5, .7), t.noise(p, 300., 2); r = t.attr('rnd'); c = t.mul(t.hsv(c, .5, .75, 1.), tint); c = t.mul(c, t.gray(t.rng(r, 0., 1., .72, 1.15, False))); c = t.mul(c, t.gray(n2 * .9 + .55)); c = t.mix(n.step(.55, .75) * .35, c, (.20, .13, .075)); c = t.mix((t.voro(p, 160.).step(.22, .10) * n3.step(.45, .6)) * .5, c, (.05, .042, .035)); z = t.xyz(p)[2]; nz = t.xyz(t.nrm())[2]; sd = 1. - nz.step(.15, .75); c = t.mix(sd * n.step(.35, .62) * .8, c, t.mul(c, (1.12, .84, .56))); c = t.mix((1. - nz.step(-.5, .1)) * .5, c, t.mul(c, (.5, .44, .38))); c = t.mix(n2.step(.56, .70) * n.step(.42, .6) * .55, c, t.mul(c, (.40, .37, .34))); c = t.mix(t.voro(p, 420.).step(.30, .12) * n3.step(.40, .6) * .35, c, (.030, .028, .026)); c = t.mix((t.attr('edge') + (n3 - .5) * .05 + (n2 - .5) * .10).step(.90, .965) * .85, c, (.030, .024, .018)); R = t.rng(n, .2, .8, .72, .95, False)
    lc = t.voro(t.n('ShaderNodeVectorMath', {0: p, 1: t.vec(n2 * .02, n * .03, 0.)}, operation='ADD'), 15.); li = lc.step(.20, .12) * n.step(.5, .62) * nz.step(-.2, .6); c = t.mix(li * .5, c, t.mix(n2, (.20, .20, .165), (.36, .345, .29))); c = t.mix(t.noise(p, 3.1, 5, .7).step(.52, .66) * .5, c, t.mul(c, (.55, .50, .46)))
    if foot: g = t.rng(z + (n2 - .5) * .05 + (n - .5) * .05, foot[0], foot[1], 1., 0.) * foot[2]; c = t.mix(g, c, t.mix(n2, (.060, .043, .029), (.155, .115, .078)))
    if top: x, y, _ = t.xyz(p); d = ((x - cx[0]) / .30); e = ((y - cx[1]) / .13); g = t.math('EXPONENT', (d * d + e * e) * -1., 0.) * nz.step(.5, .9) * (n2 * .7 + .55).clamp(); c = t.mix(g * top, c, t.mul(t.mix(.4, c, (.33, .30, .25)), (.86, .83, .78))); R = R - g * .42; h = h * (1. - g * .7); n2 = n2 * (1. - g * .8)
    return t.done(color=c, rough=R.clamp(), bump=[(h + n2 * .9 + n * .4, .011), (n3, .0014)], spec=.3)
def m_board(name, tex):
    """툇마루 널. UV는 그림 좌표 그대로(널 하나에 스캔 널 하나). 문 앞은 반들, 앞쪽은 비바람에 회색, 벽 밑은 먼지"""
    t = T(name); u = t.uv(); p = t.pos(); x, y, z = t.xyz(p); r = t.attr('rnd'); c = t.tex(M.ph(tex, 'diff'), u); h = t.tex(M.ph(tex, 'disp'), u, True); ra = t.tex(M.ph(tex, 'rough'), u, True); n, m = t.noise(p, 2.6, 6, .65), t.noise(p, 19., 5, .68); f = t.noise(t.map(p, (420., 11., 30.)), 1., 5, .68); hv = t.xyz(t.hsv(c, .5, 0., 1.))[0]
    k = (1.02, .97, .73) if tex == 'wood_trunk_wall' else (.62, .68, .64); c = t.mul(t.hsv(c, .5, .62, .86), k); c = t.mul(c, t.ramp(t.noise(p, 1.3, 5, .6), (.33, .62), (.66, 1.12))); c = t.mul(c, t.gray(t.rng(r, 0., 1., .58, 1.28, False))); c = t.mul(c, t.gray(f * .8 + .60)); c = t.mix((f * .8 + m * .3).step(.66, .78) * .0 + (1. - f).step(.60, .74) * .45, c, t.mul(c, (.45, .40, .35))); d = (x + 1.35) / 1.25; e = (y - .72) / .42; pol = t.math('EXPONENT', (d * d + e * e) * -1., 0.); wk = t.rng(y + (n - .5) * .25, .25, .5, 0., 1.) * t.rng(y + (n - .5) * .2, .75, .95, 1., 0.); pol = (pol + wk * .32) * (m * .7 + .55).clamp()
    gy = t.rng(y + (n - .5) * .34 + (f - .5) * .12, .10, .42, 1., 0.) * (f * .8 + m * .5).step(.42, .85); c = t.mix(gy * .62, c, t.mul(t.gray(f * .7 + .65), (.150, .130, .108))); wn = (f * .7 + n * .6 + pol * .10).step(.70, .92); c = t.mix(wn * .40, c, (.120, .088, .060)); c = t.mix(pol * .42, c, t.mul(c, (.74, .60, .48))); ds = t.rng(y + (m - .5) * .16, .80, 1.0, 0., 1.) * m.step(.25, .7); c = t.mix(ds * .5, c, (.17, .142, .110)); sp = t.noise(p, 46., 3, .6).step(.70, .78) * n.step(.4, .7); c = t.mix(sp * .5, c, (.035, .026, .02)); e2 = t.attr('edge'); c = t.mix(e2.step(.05, .6) * .85, c, (.020, .015, .011)); blk = t.noise(t.map(p, (9., 2.2, 1.)), 1., 5, .7).step(.60, .74) * n.step(.35, .6); c = t.mix(blk * .55, c, t.mul(c, (.42, .38, .35))); ne = 1. - e2.step(.02, .4)
    R = t.rng(ra, .2, .95, .40, .80, False) + (m - .5) * .22 - pol * .30 + gy * .18 + ds * .25 + e2 * .3; return t.done(color=c, rough=R.clamp().max(.17), bump=[(h * (1. - pol * .5), .0022), (f, .0007), (n, .0025)], spec=ne * .32, coat=pol * ne * .18, crough=.22)
def m_roof():
    """바랜 벽돌색 칠을 한 슬레이트. UV는 roof_m2 그림 좌표(u*14-7.2 = 골을 세는 자리), edge는 골(1)과 마루(0). rnd .9 넘으면 갈아 끼운 장"""
    t = T('house_roof'); u = t.uv(); p = t.pos(); x, y, z = t.xyz(p); r0 = t.attr('rnd'); r = r0.min(.9); a, g, mo = t.xyz(t.tex(O + 'roof_m2.png', u, True, ext='EXTEND')); ru = t.tex(O + 'roof_r.png', u, True, ext='EXTEND'); n, m, k = t.noise(p, 2.1, 6, .65), t.noise(p, 24., 5, .7), t.noise(t.map(p, (60., 5., 5.)), 1., 5, .65); s = t.tex(M.ph('asbestos_sheet_02', 'diff'), t.map(p, (.9, .9, .9)), box=True); sg = t.xyz(t.hsv(s, .5, 0., 1.))[0]
    vl = t.attr('edge'); ux, uy, _ = t.xyz(u); gi = t.math('FLOOR', (ux * 14. - 7.2) / .13 + .5); go = t.n('ShaderNodeTexWhiteNoise', {'Vector': t.vec(gi, t.math('FLOOR', uy * 3.78 / 1.67) + r0 * 40., 0.)}, noise_dimensions='2D')                                    # 골마다 다른 바램
    col = t.mix(r, (.104, .060, .036), (.074, .047, .032)); col = t.mix(n.step(.35, .7) * .6, col, (.118, .088, .060)); col = t.mix(go * go * .72, col, (.130, .112, .084)); col = t.mul(col, t.gray(k * .55 + go * .24 + .60)); gr = t.mul(t.gray(sg * 1.7 + .45), (.118, .110, .098)); q = a + (m - .5) * .30 + (r - .5) * .16 + (k - .5) * .22 - vl * .05 + (go - .5) * .10; pf = q.step(.49, .55); c = t.mix(pf, col, gr); lip = q.step(.40, .49) * (1. - pf); c = t.mix(lip * .28, c, (.19, .135, .100))
    nw = r0.step(.915, .925); bl = r0.step(.955, .965); c = t.mix(nw, c, t.mul(t.mul(t.mix(bl, (.140, .134, .121), (.104, .117, .124)), t.gray(sg * .9 + .62)), t.gray(k * .5 + n * .5 + .5)))                                                                  # 갈아 끼운 장: 맨 회색, 푸른 회색
    q2 = t.noise(p, 85., 5, .78); q3 = t.noise(p, 9.5, 6, .72); c = t.mul(c, t.gray((q2 * 1.5 + q3 * .9 - .42).clamp() * .95 + .22)); c = t.mix((q2 * .7 + q3 * .7).step(.86, .96) * .55, c, (.19, .185, .155))                       # 잔 때 알갱이와 허연 지의류
    dk = (g * 1.3 + vl * .55 * (n + .35) + (n * .7 + k * .6).step(.68, .92) * .5).clamp() * (1. - nw * .15); c = t.mix(dk * .82, c, t.mul(c, (.30, .285, .265))); mk = (mo * (.45 + vl * .75) * (m * 1.3 + .35)).clamp() * (1. - nw * .2); c = t.mix(mk * .86, c, t.mix(m.step(.35, .65), (.026, .028, .015), t.mix(n.step(.42, .6), (.098, .096, .062), (.056, .062, .026)))); c = t.mix((ru * 1.1).clamp() * .8 * (1. - nw * .7), c, (.105, .046, .024))
    return t.done(color=c, rough=(t.rng(m, .2, .8, .70, .95, False)).clamp(), bump=[(m * .7 + (1. - pf) * .4 + mk * m * 2.2, .0035), (k, .001)], spec=.25)
def m_lime():
    """서까래 사이 앙토: 흰 회, 누런 연기 때, 떨어져 흙이 드러난 자리"""
    t = T('house_lime'); p = t.pos(); x, y, z = t.xyz(p); n, m, f = t.noise(p, 2.4, 6, .65), t.noise(p, 26., 5, .68), t.noise(p, 170., 3); s = t.tex(M.ph('painted_plaster_wall', 'diff'), t.map(p, .7), box=True); c = t.mul(t.hsv(s, .5, .5, 1.02), (1., .93, .78)); c = t.mix(n.step(.30, .7) * .75, c, t.mul(c, (.60, .50, .38))); c = t.mix((t.noise(p, 11., 6, .7) * .8 + n * .5).step(.62, .85) * .5, c, t.mul(c, (.42, .32, .23))); ck = t.voro(t.map(t.n('ShaderNodeVectorMath', {0: p, 1: t.vec(m * .16, n * .22, 0.)}, operation='ADD'), (3.1, 5.2, 0.)), 1., 'DISTANCE_TO_EDGE'); ck = (1. - ck.step(.002, .014)) * t.noise(p, 3.7, 3).step(.45, .6); fa = (n * .8 + m * .35).step(.70, .72); c = t.mix(ck * .55, c, (.09, .065, .045)); c = t.mix(fa, c, t.mix(m, (.10, .065, .038), (.26, .17, .10))); rn = t.rng(y + (n - .5) * .16 + (m - .5) * .05, -.80, -.60, 1., 0.); c = t.mix(rn * .75, c, t.mul(c, (.50, .39, .28))); ex = (t.attr('edge') * 1.25 + (m - .5) * 1.1 + (n - .5) * .7).step(.50, .66); st_ = t.noise(t.map(p, (30., 160., 160.), (0, 0, 24)), 1., 3, .6).step(.62, .70); c = t.mix(ex, c, t.mix(st_ * .7, t.mix(m, (.060, .039, .023), (.155, .104, .062)), (.23, .17, .095))); c = t.mix(t.rng(y, -.2, 1., 0., .45), c, t.mul(c, (.55, .46, .37))); c = t.mix(plume(t, x, y, z, n, m) * .95, c, t.mul((.0160, .0125, .0095), t.gray(m * 1.2 + .4))); return t.done(color=c, rough=.9, bump=[(m * .5 + (1. - fa) * .9 - ck * .4 + (1. - ex) * .5 + ex * m * 1.6, .006), (f, .0006)], spec=.2)
def m_under():
    """슬레이트 밑면: 묵은 시멘트 회색, 골 따라 샌 물자국, 허연 백태, 처마 끝은 젖어 검고 안쪽은 그을음"""
    t = T('house_under'); p = t.pos(); x, y, z = t.xyz(p); vl = t.attr('edge'); n, m, k = t.noise(p, 2.3, 6, .65), t.noise(p, 28., 5, .7), t.noise(t.map(p, (36., 2.4, 2.4)), 1., 5, .65); sg = t.xyz(t.hsv(t.tex(M.ph('asbestos_sheet_02', 'diff'), t.map(p, (.9, .9, .9)), box=True), .5, 0., 1.))[0]; h = t.noise(p, 190., 3, .6)
    c = t.mul(t.gray(sg * 1.3 + m * .5 + .42), (.150, .137, .118)); c = t.mix(k.step(.50, .72) * .62, c, (.078, .055, .036)); c = t.mix((n * .7 + m * .4).step(.60, .78) * .45, c, (.235, .222, .190)); c = t.mix(vl * m.step(.35, .65) * .35, c, (.060, .050, .038)); c = t.mix(t.rng(y + (m - .5) * .06 + (k - .5) * .05, -1.045, -.985, 1., 0.) * .7, c, (.042, .039, .028))
    g = t.rng(z, 2.75, 3.3, 1., 0.) * t.rng(y, -.84, -.60, 0., 1.); c = t.mix(g * .85, c, (.020, .017, .014)); return t.done(color=c, rough=.93, bump=[(k * .5 + m * .7, .0022), (h, .0004)], spec=.12)
def m_end():
    """서까래·기둥 마구리: 나이테와 방사 금. UV는 가운데가 0"""
    t = T('house_end'); u = t.uv(); x, y, _ = t.xyz(u); r = t.attr('rnd'); r2 = t.math('FRACT', r * 17.3); d0 = t.math('SQRT', x * x + y * y); w = t.noise(t.vec(x + r * 31., y, r * 7.), 22., 5, .7); w2 = t.noise(t.vec(x + r * 11., y, r * 3.), 9., 3, .6); X_, Y_ = x + (r - .5) * .022 + (w2 - .5) * .030, y + (r2 - .5) * .020 + (w - .5) * .010; d = t.math('SQRT', X_ * X_ + Y_ * Y_); n = t.noise(t.vec(x + r * 9., y, 0.), 60., 4, .7)
    g = t.math('SINE', (d + (n - .5) * .004) * 2100.) * .5 + .5; an = t.math('ARCTAN2', Y_, X_); ck = t.noise(t.vec(an * 1.45, r * 30., d * 5.), 2.4, 3, .6).step(.575, .615) * d.step(.002, .010); c = t.mix(w * .8 + w2 * .3, (.0165, .0137, .0112), (.041, .0348, .0285)); c = t.mul(c, t.gray(g * (w2 * .7 + .15) + n * .7 + .22)); c = t.mix(w2.step(.46, .62) * .75, c, (.0095, .0079, .0066)); c = t.mul(c, t.gray(t.rng(r, 0., 1., .60, 1.12, False))); c = t.mix(d0.step(.030, .054) * .55, c, (.013, .0108, .0088)); c = t.mix(ck, c, (.0045, .0036, .003)); return t.done(color=c, rough=.94, bump=(g * .25 - ck * 2.2 + w * .8, .004), spec=.08)
def m_rubber(name, c, r=.5): return M.plain(name, c, r, spots=.2, bump=.0002)
def m_tin(): return M.plain('house_tin', (.25, .255, .255), .52, spots=.45, bump=.0008, metal=.75, sc=35., grim=(2.6, 2.80, (.17, .075, .035), .35), dus=.3)
# ================================================================ 모양
def timber(b, p0, p1, w, h, seg=.05, rad=.010, wob=.004, checks=0, mat=0, endm=None, up=(0, 0, 1), k=5, rnd=None, cd=.018, cap=(True, True), side=None, bow=0.):
    """길이로 비뚤고 모가 닳고 세로로 갈라진 각재. checks 갈라진 금 수, cd 금 깊이, side: 금이 놓일 면 각도 목록(라디안, 0=옆(+n), pi/2=위)"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); L = np.linalg.norm(p1 - p0); n = max(3, int(L / seg) + 1); F = C.frame(p1 - p0, up)[0]; q = b.r.random() if rnd is None else rnd; s0 = int(q * 9999); t = np.linspace(0, 1, n); r = b.r
    pts, nr = [], []; a, c = w / 2, h / 2; R = min(rad, a * .9, c * .9)
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for g in np.linspace(0, math.pi / 2, 5): g = g + i * math.pi / 2; pts.append((sx * (a - R) + R * math.cos(g), sy * (c - R) + R * math.sin(g))); nr.append((math.cos(g), math.sin(g)))
        nx = ((-1, 1), (-1, -1), (1, -1), (1, 1))[i]; g = (i + 1) * math.pi / 2; e0 = np.array(pts[-1]); e1 = np.array((nx[0] * (a - R) + R * math.cos(g), nx[1] * (c - R) + R * math.sin(g)))
        for f in np.linspace(0, 1, k + 2)[1:-1]: pts.append(tuple(e0 + (e1 - e0) * f)); nr.append((math.cos(g), math.sin(g)))
    pts, nr = np.array(pts), np.array(nr); per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); tot = per[-1] + np.linalg.norm(pts[0] - pts[-1]); base = np.concatenate([per, [tot]]); PX = np.concatenate([pts, pts[:1]]); NX = np.concatenate([nr, nr[:1]]); ks = []
    for j in range(checks):
        an = (side[j % len(side)] if side else r.uniform(0, 2 * math.pi)); d = np.array([math.cos(an), math.sin(an)]); s_ = base[:-1][np.argmax(pts @ d / np.maximum(np.linalg.norm(pts * 0 + d), 1e-9) - .35 * np.abs(pts @ np.array([-d[1], d[0]]) - r.uniform(-.35, .35) * min(w, h)))]; t0, tl = r.uniform(-.1, .75), r.uniform(.3, .95); (all(abs(s_ - q_[0]) > .028 for q_ in ks) and .02 < s_ < tot - .02) and ks.append((s_, t0, t0 + tl, r.uniform(.5, 1.) * cd, r.uniform(.0016, .0045)))
    kp = [v for v in base if all(abs(v - q_[0]) > .0135 for q_ in ks)]; S = np.repeat(np.array(kp)[None], n, 0); dep = np.zeros_like(S)
    for s_, t0, t1, d, ww in ks:
        env = np.clip(np.sin(np.pi * np.clip((t - t0) / (t1 - t0), 0, 1)), 0, 1) ** .6; ctr = s_ + np.clip(.009 * 2 * fbm(np.stack([t * L * 2.2, t * 0 + s_ * 40], 1), 3, s0 % 99), -.008, .008); add = np.stack([ctr - np.maximum(ww * env, .0007), ctr, ctr + np.maximum(ww * env, .0007)], 1); S = np.concatenate([S, add], 1); dep = np.concatenate([dep, np.stack([env * 0, env * d, env * 0], 1)], 1)
    S = np.clip(S, 0, tot); o = np.argsort(S, 1, kind='stable'); S, dep = np.take_along_axis(S, o, 1), np.take_along_axis(dep, o, 1); X = np.stack([np.interp(S, base, PX[:, i]) for i in (0, 1)], 2); N = np.stack([np.interp(S, base, NX[:, i]) for i in (0, 1)], 2); wx = np.stack([np.broadcast_to((t * L)[:, None] * 1.1, S.shape), X[..., 0] * 9 + q * 40, X[..., 1] * 9], 2); X = X + N * (2 * wob * fbm(wx, 3, s0 % 77) - dep)[..., None]; cen = p0 + (p1 - p0) * t[:, None] + F[:, 1] * (wob * 2.4 * fbm(np.stack([t * L * .8 + q * 30], 1), 2, 3))[:, None] + F[:, 2] * (wob * 1.6 * fbm(np.stack([t * L * .8 + q * 50], 1), 2, 4))[:, None] - np.array([0., 0., bow]) * np.sin(np.pi * t)[:, None]; V = cen[:, None] + X[..., :1] * F[:, 1] + X[..., 1:] * F[:, 2]; uv = np.stack([np.broadcast_to((t * L)[:, None], S.shape), S], 2)
    cn = np.exp(-(np.min(np.abs(S[..., None] - base[[2, 2 + 5 + k, 2 + 2 * (5 + k), 2 + 3 * (5 + k)]]), 2) / .012) ** 2); m = S.shape[1]; b.add(V.reshape(-1, 3), C._grid_idx(n, m), uv.reshape(-1, 2), cn.ravel(), q, mat, True)
    for i, sg in ((0, -1), (n - 1, 1)):
        if cap[0 if i == 0 else 1]: ce = V[i].mean(0); VV = np.concatenate([V[i], [ce]]); j = np.arange(m - 1); f = np.stack([j, j + 1, np.full(m - 1, m)], 1); f = f if sg > 0 else f[:, ::-1]; b.add(VV, f, np.stack([(VV - ce) @ F[:, 1], (VV - ce) @ F[:, 2]], 1), 0., q, mat if endm is None else endm, True)
    return b
def log(b, P, r, k=14, mat=0, endm=None, wob=.05, rnd=None):
    """둥근 통나무(서까래·도리). 앞 끝(P[0])에 마구리"""
    q = b.r.random() if rnd is None else rnd; b.tube(P, r, k, mat, False, 0., wob, q); V = b.V[-1].reshape(len(P), k + 1, 3)[0]; T_ = b._T[-1]; ce = V.mean(0); d = C.unit(np.asarray(P[0], float) - np.asarray(P[1], float)); F = C.frame(d)[0]; VV = np.concatenate([V, [ce + d * .004]]); j = np.arange(k); f = np.stack([j + 1, j, np.full(k, k + 1)], 1); nn = np.cross(V[1] - V[0], ce - V[0]); f = f if nn @ d < 0 else f[:, ::-1]; b.add(VV, f, np.stack([(VV - ce) @ F[:, 1], (VV - ce) @ F[:, 2]], 1), 0., q, mat if endm is None else endm, True)
def ring(b, c, R, r, mat=0, tilt=(0, 0, 0), k=8, n=28, sq=1.):
    a = np.linspace(0, 2 * np.pi, n + 1); P = np.stack([R * np.cos(a), a * 0, R * sq * np.sin(a)], 1) @ C.rot(*tilt).T + np.asarray(c, float); b.tube(P, r, k, mat, False)
def cable(b, P, r=.004, mat=0, n=10, sag=None, k=6):
    """점들을 잇는 부드러운 전선. sag 구간마다 처짐(m)"""
    P = np.asarray(P, float); o = []
    for i in range(len(P) - 1): t = np.linspace(0, 1, n, endpoint=False)[:, None]; q = P[i] + (P[i + 1] - P[i]) * t; s = (sag[i] if sag is not None and np.ndim(sag) else (sag or 0.)); q[:, 2] -= 4 * s * (t * (1 - t))[:, 0]; o.append(q)
    b.tube(np.concatenate(o + [P[-1:]]), r, k, mat)
def rbox(c, s, sub=5, p=7., seed=0, rough=.012, top=.004, taper=.06):
    """모가 닳은 네모 돌: 점, 면"""
    V, F = C.ico(sub); q = V / (np.abs(V) ** p).sum(1, keepdims=True) ** (1 / p); h = np.asarray(s, float) / 2; P = q * h; P[:, :2] *= (1 - taper * (P[:, 2:] / h[2])); nz = np.clip(np.abs(q[:, 2]) ** 6, 0, 1); d = 2 * fbm(P * 9 + seed * 3.1, 5, seed) * rough * (1 - nz) + 2 * fbm(P * 5 + seed, 4, seed + 7) * top * nz * 2 + 2 * fbm(P * 2.6 + seed, 2, seed + 3) * rough * .9 * (1 - nz * .7); P = P + C.unit(q * (1, 1, 1.6)) * d[:, None]; return P + np.asarray(c, float), F
def hew(s, sub=6, seed=0, p=10., cuts=9, depth=(.008, .030), rough=.010, top=.0025, skew=.05, crack=None):
    """정으로 쪼아 다듬은 자연석: 윗면은 평평하고, 옆은 거칠게 떨어져 나간 면, 모는 깨짐. 돌려주는 것: 점, 면, 금(1)"""
    r = np.random.default_rng(seed); V, F = C.ico(sub); q = V / (np.abs(V) ** p).sum(1, keepdims=True) ** (1 / p); h = np.asarray(s, float) / 2; u, v = q[:, 0], q[:, 1]; k = r.uniform(-skew, skew, (4, 2)); w = np.stack([(1 - u) * (1 - v), (1 + u) * (1 - v), (1 + u) * (1 + v), (1 - u) * (1 + v)], 1) / 4; P = q * h; P[:, :2] += (w @ k) * h[:2] * 2; P[:, :2] *= 1 + .05 * (-q[:, 2:]) ; zt = h[2]
    for i in range(cuts):                                                       # 떨어져 나간 면
        a = r.uniform(0, 2 * math.pi); el = r.choice([r.uniform(-.15, .30), r.uniform(.5, .95)], p=[.55, .45]); n = np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)]); d = P @ n; e = d - (d.max() - r.uniform(*depth) * (1.5 if el > .4 else 1.)) + .006 * 2 * fbm(P * 16 + i * 3.3, 3, seed + i); P = P - n * np.maximum(e, 0)[:, None] * .9
    tp = sm(P[:, 2], zt * .55, zt * .93) * sm(q[:, 2], .80, .97); N = C.unit(np.stack([q[:, 0] ** 7, q[:, 1] ** 7, q[:, 2] ** 7], 1)); a = fbm(P * (13, 13, 17) + seed, 5, seed + 40, .58); rg = 1 - 4 * np.abs(fbm(P * 7.5 + seed * 1.7, 4, seed + 41)); P = P + N * ((1 - tp) * rough * (2.2 * a + .75 * (rg - .55)) + tp * top * 2 * fbm(P * 6 + seed, 4, seed + 42))[:, None]; ck = np.zeros(len(P))
    if crack:
        (x0, y0), ang, l = crack; t = P[:, 0] - x0; g = (t * math.cos(ang) + (P[:, 1] - y0) * math.sin(ang) + (zt - P[:, 2]) * .55) + .030 * fbm(P * 9, 4, seed + 60); ck = np.exp(-(g / .018) ** 2) * sm(l - np.abs(t), 0, .05) * sm(-q[:, 1] * (1 if y0 < 0 else -1), -.35, .15); P = P - N * (sm(ck, .45, 1.) * .009)[:, None]
    return P, F, ck
def stone(b, c, s, **k): P, F = rbox((0, 0, 0), s, **k); R = C.rot(0, 0, b.r.uniform(-7, 7)); b.add(P @ R.T + np.asarray(c, float), F, P[:, :2], 0.)
def walls(b, x0, x1, z0, z1, yf, holes=(), step=.035, mat=0):
    """y를 yf(x,z)로 주는 울퉁불퉁한 벽면(-y를 봄). holes [(x0,x1,z0,z1)]"""
    X = sorted({x0, x1, *[min(max(v, x0), x1) for h in holes for v in h[:2]]}); Z = sorted({z0, z1, *[min(max(v, z0), z1) for h in holes for v in h[2:]]})
    for a, c in zip(X, X[1:]):
        for e, f in zip(Z, Z[1:]):
            if any(h[0] - 1e-6 <= a and c <= h[1] + 1e-6 and h[2] - 1e-6 <= e and f <= h[3] + 1e-6 for h in holes): continue
            x = np.linspace(a, c, max(2, int((c - a) / step) + 2)); z = np.linspace(e, f, max(2, int((f - e) / step) + 2)); XX, ZZ = np.meshgrid(x, z); b.grid(np.stack([XX, yf(XX, ZZ), ZZ], 2), np.stack([XX, ZZ], 2), mat, rnd=.5)
# ================================================================ 1·2 기단, 댓돌
CHIP = ((-2.72, .24, .13), (.55, .34, .15), (2.05, .14, .09), (3.7, .36, .16), (5.35, .18, .10), (-.35, .09, .06), (-1.62, .10, .07), (1.35, .08, .05))      # 모서리가 깨진 자리 x, 반너비, 깊이
def gidan():
    b = B(3); x = np.arange(-3.5, 6.2001, .021); r = .022
    s = np.concatenate([np.linspace(0, 1.55, 40)[:-1], np.linspace(1.55, 1.83, 15), 1.83 + np.linspace(0, r * 1.57, 7)[1:], 1.83 + r * 1.57 + np.linspace(0, .33, 20)[1:]]); X, S = np.meshgrid(x, s); a = np.clip((S - 1.83) / r, 0, math.pi / 2); Y = 1.05 - np.minimum(S, 1.83) - r * np.sin(a); dn = np.clip(S - 1.83 - r * 1.57, 0, None); Z = .30 - r * (1 - np.cos(a)) - dn; top = S < 1.84
    Yt = np.maximum(Y, -.78); Z = Z + (1 - sm(dn, 0., .22)) * (.007 * 2 * fbm(np.stack([X * 1.3, Yt * 1.3], 2), 4, 2) - .012 * sm(-Yt, .45, .80)); Y = Y + (S > 1.5) * sm(S, 1.5, 1.83) * (.028 * 2 * fbm(np.stack([X * 1.1, X * 0], 2), 3, 5) + .020 * 2 * fbm(np.stack([X * 4.5, Z * 7], 2), 4, 6) + .010 * 2 * fbm(np.stack([X * 17, Z * 14], 2), 3, 8)) - .028 * sm(dn, .10, .30); E = np.zeros_like(X)
    for cx, w, d in CHIP: q = np.sqrt(((X - cx) / w) ** 2 + ((S - 1.85) / (d * 1.15)) ** 2) + .62 * 2 * fbm(np.stack([X * 6.5, S * 6.5], 2), 3, 9); m = 1 - sm(q, .70, 1.0); E = np.maximum(E, m); Y = Y + m * d * .42; Z = Z - m * d * .26 * (1 - sm(S, 1.86, 2.0)) + m * .012 * 2 * fbm(np.stack([X * 13, S * 13], 2), 3, 4)
    b.grid(np.stack([X, Y, Z], 2), np.stack([X, S], 2), 0, edge=E, rnd=.4, flip=True); b.box((6.19, .12, .13), (.02, 1.84, .33)); b.box((-3.494, .14, .13), (.02, 1.82, .325), bev=.008); b.obj('house_gidan', [m_cement()])
    b = B(4); x = np.arange(-6.6, -3.49, .035); s = np.concatenate([np.linspace(0, .80, 24), .80 + np.linspace(0, .03, 6)[1:], .83 + np.linspace(0, .15, 8)[1:]]); X, S = np.meshgrid(x, s); a = np.clip((S - .80) / .018, 0, math.pi / 2); Y = .02 - np.minimum(S, .80) - .018 * np.sin(a); Z = .12 - .018 * (1 - np.cos(a)) - np.clip(S - .83, 0, None) + (1 - sm(S, .84, .94)) * .008 * 2 * fbm(np.stack([X * 1.7, np.maximum(Y, -.77) * 1.7], 2), 4, 12); Y = Y + sm(S, .6, .8) * (.03 * 2 * fbm(np.stack([X * 1.3, X * 0], 2), 3, 15) + .008 * 2 * fbm(np.stack([X * 8, Z * 8], 2), 3, 16)); E = np.zeros_like(X)
    for cx, w, d in ((-4.05, .22, .08), (-5.7, .15, .06), (-6.4, .2, .1)): q = np.sqrt(((X - cx) / w) ** 2 + ((S - .82) / d) ** 2) + .5 * 2 * fbm(np.stack([X * 16, S * 16], 2), 3, 19); m = 1 - sm(q, .72, 1.02); E = np.maximum(E, m); Y = Y + m * d * .4; Z = Z - m * d * .35 * (1 - sm(S, .82, .92))
    b.grid(np.stack([X, Y, Z], 2), np.stack([X + 3, S], 2), 0, edge=E, rnd=.6, flip=True); b.obj('house_gidan_k', [m_cement() if False else bpy.data.materials['house_cement']]); st = m_stone('house_rubble', (.42, .37, .31), size=.55); b = B(6)
    for cx, w, d in CHIP:
        for i in range(max(1, int(w * 11))): u = cx + b.r.uniform(-.8, .8) * w; z = b.r.uniform(.08, .20); P_, F_ = rbox((0, 0, 0), (b.r.uniform(.10, .19), .13, b.r.uniform(.07, .12)), 4, 5., int(b.r.integers(99)), .014, .010, .1); b.add(P_ @ C.rot(b.r.normal() * 8, b.r.normal() * 9, b.r.normal() * 12).T + np.array([u, -.735 + .055 + b.r.uniform(-.012, .012), z]), F_, P_[:, :2])
    for i in range(58): x = b.r.uniform(-3.4, 6.1); w = b.r.uniform(.06, .17); b.blob((x, -.775 + .022 * b.r.random(), b.r.uniform(.02, .16)), (w, .040, b.r.uniform(.035, .065)), 2 if any(abs(x - c_) < w_ + w + .05 for c_, w_, _ in CHIP) else 1, .13, 2.)
    for i in range(46): x = b.r.uniform(-6.4, 6.1); q = b.r.uniform(.006, .024); y = -.83 - abs(b.r.normal()) * .05; x > -3.35 and b.blob((x, y, q * .4), (q * 1.3, q, q * .7), 2, .16)
    b.obj('house_rubble', [st]); P, F, ck = hew((.965, .40, .24), 6, 5, 11., 12, (.010, .034), .0125, .0028, .055, ((-.24, -.19), 1.02, .30)); P[:, 2] += .1175 - np.median(P[P[:, 2] > .10, 2]); b = B(7); b.add(P, F, P[:, :2], ck); b.obj('house_daetdol', [m_stone('house_dds', (.47, .425, .365), 'rock_boulder_dry', 1.05, 1., (-1.2, -.30), (.30, .365, .8))], (-1.2, -.28, .3825)); b = B(8); P, F, ck = hew((.45, .30, .14), 5, 23, 6., 9, (.012, .045), .010, .004, .22); b.add(P, F, P[:, :2], 0.); b.obj('house_didim', [m_stone('house_dds2', (.60, .56, .52), 'rock_surface', .8, foot=(.30, .345, .8))], (-2.12, -.36, .345), (0, 0, 8))
def foot():
    """부엌 앞 시멘트 턱 밑: 크기가 제각각인 돌이 반쯤 묻히고, 쓸려 온 흙이 쌓이고, 마른 풀이 났다(사람이 밟는 x -5.1~-4.25에는 큰 돌이 없다)"""
    r = np.random.default_rng(640); st = m_stone('house_rub2', (.40, .355, .30), size=.5, foot=(-.01, .035, .85)); b = B(641); gz = lambda x, y: float(np.asarray(ground_z(np.array([x]), np.array([y])))[0]); walk = lambda x: -5.12 < x < -4.22
    x = np.linspace(-6.5, -3.38, 130); v = np.linspace(0, 1, 12); XX, V = np.meshgrid(x, v); wd = .05 + .13 * np.clip(.5 + 2 * fbm(np.stack([x * 1.9, x * 0], 1), 3, 641), 0, 1); wd = wd * np.where((x > -5.12) & (x < -4.22), .55, 1.) + .038 * 2 * fbm(np.stack([x * 15, x * 0], 1), 3, 644); ht = .012 + wd * .30 + .012 * 2 * fbm(np.stack([x * 7, x * 0], 1), 3, 642); YY = -.785 - V * (wd + .03)[None]; G_ = np.asarray(ground_z(XX, YY), float); ZZ = G_ + (ht[None] * (1 - V) ** 1.7 + .010 * 2 * fbm(np.stack([XX * 22, YY * 22], 2), 4, 643) * (1 - V) ** .6) - .010 * V ** 3; b2 = B(642); b2.grid(np.stack([XX, YY, ZZ], 2), np.stack([XX, YY], 2), 0, flip=True)
    t = T('house_hulk'); p = t.pos(); n, m, k = t.noise(p, 7., 6, .7), t.noise(p, 55., 5, .72), t.noise(p, 300., 3, .7); c = t.mix(n.step(.3, .7), (.075, .055, .037), (.165, .128, .088)); c = t.mul(c, t.gray(m * .9 + .5)); c = t.mix(k.step(.62, .72) * .6, c, (.27, .24, .19)); c = t.mix(k.step(.38, .28) * .6, c, (.03, .024, .018)); b2.obj('house_hulk', [t.done(color=c, rough=.95, bump=[(m + n * .6, .007), (k, .0018)], spec=.12)])
    def top(u, w_): i = int(np.argmin(np.abs(x - u))); return float(np.interp(-w_, -YY[:, i], ZZ[:, i])) if w_ > YY[-1, i] else gz(u, w_)      # 흙더미 겉 높이
    R_ = []      # (무더기 가운데, 퍼짐, 개수): 몰린 데와 빈 데가 있다. 크기 1~9cm, 큰 것은 드물다
    for cx, sg, n, mx in ((-6.24, .10, 15, .09), (-5.76, .06, 9, .085), (-5.37, .05, 6, .06), (-4.93, .05, 5, .026), (-4.10, .055, 13, .09), (-3.83, .03, 4, .05), (-3.55, .05, 7, .075)):
        for k in range(n): R_.append((cx + r.normal() * sg, min(.011 * math.exp(abs(r.normal()) * 1.05), mx) if k else mx, abs(r.normal()) * .055))
    for _ in range(11): R_.append((r.uniform(-6.45, -3.42), r.uniform(.010, .022), abs(r.normal()) * .16))
    for i, (u, w, o) in enumerate(R_):
        w = min(w, .026) if walk(u) else w; y = -.797 - w * .30 - o; kd = r.random(); d, h = w * r.uniform(.55, .95), w * r.uniform(.40, .80); mt = 0
        if kd < .30: d, h, mt = w * r.uniform(.6, 1.), max(w * r.uniform(.22, .40), .007), 1                                                 # 턱에서 떨어진 시멘트 조각(납작하고 모남)
        P, F, _ = hew((w, d, h), 2 if w < .020 else 3 if w < .055 else 4, 900 + i, r.uniform(5., 9.) if mt else r.uniform(2.4, 5.5), 7, (w * .05, w * .20), w * .055, w * .02, .22); P = P @ C.rot(r.normal() * 17, r.normal() * 17, r.uniform(0, 360)).T; b.add(P + np.array([u, y, top(u, y) + h * r.uniform(-.12, .30)]), F, P[:, :2], 0., None, mt)
    b.obj('house_rubble_w', [st, M.pbr('house_smtbit', 'dirty_concrete', .5, 'obj', tint=(1.05, 1., .92), val=1.15, spots=.4, var=.35, bump=.002, grim=(-.01, .06, (.10, .075, .05), .8))]); g = T('house_drygrass'); u = g.uv(); q = g.attr('rnd'); _, vv, _ = g.xyz(u); c = g.mix(q, (.155, .110, .058), (.33, .265, .155)); c = g.mix(vv.step(.55, 0.) * .7, c, (.075, .062, .032)); gm = g.end(g.lucent(g.bsdf(color=c, rough=.8, spec=.15), c, .3)); b = B(643)
    for x in (-6.45, -6.22, -6.03, -5.90, -5.68, -5.45, -5.27, -5.16, -4.12, -4.00, -3.82, -3.70, -3.56, -3.47):
        x += r.normal() * .02; y0 = -.80 - r.uniform(.0, .09); L0 = r.uniform(.05, .15)
        for _ in range(int(r.integers(9, 30))): a = r.uniform(0, 6.283); L = L0 * r.uniform(.45, 1.15); be = r.uniform(.25, 1.25); s = np.linspace(0, 1, 6); hd = np.stack([math.cos(a) * L * be * s ** 1.6, math.sin(a) * L * be * s ** 1.6 - .012 * s, L * (s - .55 * be * s ** 2.2)], 1); px_, py_ = x + r.normal() * .014, y0 + r.normal() * .010; hd = hd + (px_, py_, gz(px_, py_) + .004); w = .0021 * (1 - s) ** .7 + .0003; o = np.array([-math.sin(a), math.cos(a), 0.]); b.grid(np.stack([hd - o * w[:, None], hd + o * w[:, None]], 1), np.stack([np.stack([s * 0, s], 1), np.stack([s * 0 + 1, s], 1)], 1), 0, rnd=r.random())
    b.obj('house_drygrass', [gm])
# ================================================================ 3 뼈대
def frame():
    wd = W('house_post', 'rough_wood', 90, .62, (.86, .72, .57), 1., .56, 1.1, foot=(.36, .74, .9), hand=(1.35, .42, .55), sun=.30, wear=((.19, .15, .105), .45, 20., .66)); bm = W('house_beam', 'rough_wood', 90, .8, (.62, .50, .38), 1.05, .62, 1.05, sun=.35, dus=.35, plum=.90); en = m_end(); st = m_stone('house_jucho', (.55, .51, .45), 'rock_boulder_dry', .8, foot=(.30, .35, .8)); b = B(11); s = B(12)
    for i, x in enumerate(COLS):
        z0 = .37 if x > -6 else .24; timber(b, (x, 0, z0), (x, 0, 3.02), .17, .17, .045, .014, .006, 4, 0, 1, up=(0, 1, 0), side=(math.pi * 1.5, math.pi, 0, math.pi * 1.45)); P, F, _ = hew((.36 + .05 * math.sin(i * 2.3), .33 + .04 * math.cos(i * 1.7), .18), 5, 50 + i * 7, (4., 7., 5., 8., 4.5)[i], 9, (.012, .050), .011, .005, .16); s.add(P @ C.rot(0, 0, 21 * i).T + np.array([x, 0, z0 - .075]), F, P[:, :2])
        if x > -6: timber(b, (x, 1.075, .30), (x, 1.075, 3.62), .15, .15, .07, .010, .004, 2, 0, up=(0, 1, 0), side=(math.pi * 1.5,)); timber(b, (x, .06, 2.72), (x, 1.03, 2.735), .12, .16, .07, .012, .004, 2, 2)
    b.obj('house_cols', [wd, en, bm]); s.obj('house_jucho', [st]); b = B(13); xs = [-6.45, -3.3, .3, 3.1, 6.05]
    for a, c in zip(xs, xs[1:]): timber(b, (a, 0, 2.715), (c, 0, 2.72 + b.r.uniform(-.008, .008)), .13, .17, .07, .012, .005, 3, 0, side=(math.pi, 0, math.pi * 1.5)); timber(b, (a, 0, 2.965), (c, 0, 2.965), .075, .10, .1, .006, .003, 1, 0)
    for y, z, r in ((0, 3.088, .083), (1.10, 3.62, .085)):
        P = np.linspace((-6.9, y, z), (6.5, y, z), 60); P[:, 2] += .012 * 2 * fbm(P[:, :1] * .7, 2, 3); P[:, 1] += .015 * 2 * fbm(P[:, :1] * .6, 2, 8); log(b, P, r + .008 * 2 * fbm(P[:, :1] * 1.1, 2, 4), 16, 0, 1, .05)
    # 벽 뼈대(인방·중방): 벽에서 2cm 안팎 나옴
    Y = 1.055; R = ((-3.3, .3, 2.68, .13), (.3, 3.1, 2.60, .13), (3.1, 5.9, 2.62, .12), (-3.3, DOOR[0] - .08, 1.415, .105), (DOOR[1] + .08, .3, 1.415, .105), (3.1, 3.42, 1.415, .10), (4.23, 5.9, 1.36, .10))
    for a, c, z, h in R: timber(b, (a + .06, Y, z), (c - .06, Y, z + b.r.uniform(-.01, .01)), .075, h, .05, .013, .006, 2, 0, side=(math.pi * 1., math.pi * 1.5), cap=(False, False), bow=.0075)
    timber(b, (-6.22, .035, 2.42), (-3.38, .035, 2.42), .10, .12, .05, .015, .008, 3, 0, side=(math.pi, math.pi * 1.4), bow=.009); timber(b, (-6.22, .035, .80), (-5.38, .035, .80), .09, .11, .07, .008, .005, 1, 0, side=(math.pi,)); timber(b, (-4.02, .035, .80), (-3.38, .035, .80), .09, .11, .07, .008, .005, 1, 0, side=(math.pi,)); b.obj('house_beams', [bm, en])
# ================================================================ 4 툇마루
STRIP = dict(wood_trunk_wall=(0, [(20, 262), (290, 578), (604, 850), (876, 1136), (1163, 1434), (1462, 1726), (1752, 2030)], 1.25), weathered_brown_planks=(1, [(92, 226), (248, 383), (406, 540), (564, 698), (722, 857), (881, 1013), (1037, 1169), (1193, 1326), (1350, 1484), (1508, 1641), (1665, 1801), (1825, 1961)], 1.8))
def boards():
    b = B(21); r = b.r; tx = list(STRIP); joist = [-3.17, -2.02, -.80, .30, 1.28, 2.22, 3.10, 4.05, 5.0, 5.80]
    def plank(x0, x1, y0, y1, zt):
        k = 0 if r.random() < .68 else 1; ax, L, size = STRIP[tx[k]]; a, c = L[r.integers(len(L))]; w = x1 - x0; o = np.array([0, 0, .0022, .006, w * .28, w * .5, w * .72, w - .006, w - .0022, w, w]); dz = np.array([-.024, -.0035, -.0008, 0, 0, 0, 0, 0, -.0008, -.0035, -.024]); y = np.concatenate([[y0, y0], np.linspace(y0 + .004, y1 - .004, 15), [y1, y1]]); ey = np.concatenate([[-.024, -.004], np.zeros(15), [-.004, -.024]]); cup = r.normal() * .0011; tw = r.normal() * .0010; X, Y = np.meshgrid(x0 + o, y); un = (o - w / 2) / (w / 2); Z = zt + np.minimum(dz[None], ey[:, None]) + cup * (un ** 2)[None] + tw * un[None] * ((y - y0) / (y1 - y0) - .5)[:, None] * 2
        Z -= .0045 * np.exp(-((X + 1.32) / .42) ** 2 - ((Y - .80) / .26) ** 2) + .0025 * np.exp(-((Y - .34) / .12) ** 2) * (np.abs(X + 1.2) < .9); X = X + .0012 * 2 * fbm(np.stack([Y * 4, X * 0 + x0 * 9], 2), 2, 5); vv = (a + (c - a) * np.clip(o / w, 0, 1)) / 2048; fl = r.random() < .5; vv = vv[::-1] if fl else vv; uu = (y - y0) / size * r.uniform(.92, 1.1) + r.random(); UV = np.stack([np.broadcast_to(vv[None], X.shape), np.broadcast_to(uu[:, None], X.shape)], 2); UV = UV if ax == 0 else UV[..., ::-1]; e = (np.minimum(dz[None], ey[:, None]) < -.002).astype(float); b.grid(np.stack([X, Y, Z], 2), UV, k, edge=e)
    for a, c in zip(joist, joist[1:]):
        a, c = a + .058, c - .058; ws = []; L = c - a
        while sum(ws) < L - .10: ws.append(r.uniform(.12, .20))
        ws = np.array(ws) * L / sum(ws); x = a
        for w in ws: g = r.uniform(.0010, .0026); plank(x + g, x + w - g, .212, .955, .750 + r.uniform(-.0022, .0016)); x += w
    b.obj('house_boards', [m_board('house_bd0', tx[0]), m_board('house_bd1', tx[1])]); bm = W('house_gwiteul', 'rough_wood', 90, .85, (.88, .73, .56), 1., .50, 1.1, (.38, .9), sun=.42, wear=((.20, .155, .11), .45, 16., .62), dus=.12); jo = W('house_joist', 'rough_wood', 90, .7, (.72, .60, .47), .9, .50, 1., (.35, .75), gloss=.06); en = bpy.data.materials['house_end']; b = B(22)
    for a, c in ((-3.21, .30), (.302, 3.10), (3.102, 5.92)): timber(b, (a, .146, .690), (c, .146, .690), .134, .124, .045, .019, .006, 5, 0, 2, side=(math.pi, math.pi * .97, math.pi * .5, math.pi * 1.03, math.pi), cd=.012)
    timber(b, (-3.21, 1.000, .705), (5.9, 1.000, .705), .086, .096, .06, .006, .003, 2, 1, side=(math.pi / 2,), cd=.006)
    for x in joist: timber(b, (x, .206, .694), (x, .962, .694), .114, .112, .06, .005, .002, 1, 1, side=(math.pi / 2,), cd=.007); timber(b, (x, .17, .33), (x, .17, .632), .10, .095, .08, .012, .008, 1, 1, up=(0, 1, 0))
    def dish(v): v = v.copy(); k = (v[:, 2] > .73) & (v[:, 1] < .24); v[k, 2] -= .008 * np.exp(-((v[k, 0] + 1.22) / .34) ** 2) + .003 * np.exp(-((v[k, 0] + 2.6) / .5) ** 2); return v
    b.warp(dish); b.obj('house_gwiteul', [bm, jo, en]); b = B(23)
    for x in joist: b.blob((x, .17, .315), (.10, .09, .035), 3, .1, 2.)
    b.obj('house_dongba', [bpy.data.materials['house_jucho']])
# ================================================================ 5 벽
KH = (KDOOR[0] - .085, KDOOR[1] + .085, 0., KDOOR[3] + .10); SASH = (.7, 2.8, .75, 2.5); JD = (3.5, 4.15, .90, 2.30); JW = (4.50, 5.24, 1.50, 2.22)
def ywall(X, Z, y0=WALL_Y, band=1.36): return y0 + .010 * 2 * fbm(np.stack([X * 1.1, Z * 1.1], -1), 3, 4) + .0035 * 2 * fbm(np.stack([X * 6, Z * 6], -1), 3, 5) - .009 * (1 - sm(Z, band - .012, band + .006))
def bwalls():
    wa = m_wall('house_wall', 'wall_a.png', -3.4, 9.4, .3, 3.4, 1.36); wk = m_wallk(); b = B(31); e = .06
    walls(b, -3.25, 5.92, .30, 3.775, ywall, [(DOOR[0] - .07, DOOR[1] + .07, .755, DOOR[3] + .09), (SASH[0] - .05, SASH[1] + .05, SASH[2], SASH[3] + .05), (JD[0] - e, JD[1] + e, JD[2] - .1, JD[3] + e), (JW[0] - e, JW[1] + e, JW[2] - e, JW[3] + e)]); b.obj('house_wallA', [wa]); b = B(32); walls(b, -6.42, -3.2, 0., 3.20, lambda X, Z: ywall(X, Z, .0, .745), [KH]); b.obj('house_wallK', [wk])
    b = B(33); b.box((-3.2655, .55, 1.57), (.063, 1.06, 3.12), mat=0); X, Z = np.meshgrid(np.linspace(.08, 1.055, 40), np.linspace(.30, 3.12, 90)); b.grid(np.stack([-3.222 + .006 * 2 * fbm(np.stack([X * 1.4, Z * 1.4], 2), 3, 4) - .005 * (1 - sm(1.36 - Z, -.006, .012)), X, Z], 2), np.stack([X, Z], 2), 2); b.box((-3.27, .75, 3.25), (.06, .62, .4), mat=0); b.box((-6.32, 2.35, 1.6), (.13, 4.7, 3.3), mat=1); b.box((5.9, 2.85, 1.6), (.13, 3.6, 3.5)); b.box((1.3, BACK_Y - .02, 1.6), (9.2, .12, 3.3)); b.box((-4.8, BACK_Y - .02, 1.6), (3., .12, 3.3), mat=1); b.box((-3.27, 2.85, 1.57), (.06, 3.5, 3.1), mat=1); b.box((.3, 2.85, 1.9), (.06, 3.4, 3.6)); b.box((3.1, 2.85, 1.9), (.06, 3.4, 3.6)); b.box((3.1, 2.8, 2.98), (5.6, 3.5, .05)); b.box((3.1, 2.8, .77), (5.6, 3.5, .05)); b.obj('house_shell', [M.pbr('house_shell', 'painted_plaster_wall', 2., 'world', tint=(1., .92, .78), val=1.1), M.pbr('house_shellk', 'painted_plaster_wall', 2., 'world', tint=(1., .85, .66), val=.35, grim=(3.2, 1.4, (.02, .017, .014), .9)), m_wall('house_side', 'wall_a.png', -3.4, 9.4, .3, 3.4, 1.36, up=(1., .93, .78), v1=1.10, dado=(.200, .245, .215), mud=(.30, .62, .75), side=-3.42)])
    # 벽 속(두께): 위쪽 빈틈으로 빛이 새지 않게
    b = B(34); q = [(-3.25, DOOR[0] - .07, .30, 3.74), (DOOR[1] + .07, .3, .30, 3.74), (DOOR[0] - .07, DOOR[1] + .07, DOOR[3] + .09, 3.74), (DOOR[0] - .07, DOOR[1] + .07, .3, .75), (.3, SASH[0] - .05, .3, 3.74), (SASH[1] + .05, JD[0] - e, .3, 3.74), (SASH[0] - .05, SASH[1] + .05, SASH[3] + .05, 3.74), (JD[1] + e, JW[0] - e, .3, 3.74), (JW[1] + e, 5.9, .3, 3.74), (JD[0] - e, JD[1] + e, JD[3] + e, 3.74), (JW[0] - e, JW[1] + e, JW[3] + e, 3.74), (JW[0] - e, JW[1] + e, .3, JW[2] - e)]
    for a, c, z0, z1 in q: b.box(((a + c) / 2, 1.105, (z0 + z1) / 2), (c - a, .078, z1 - z0), bev=.002)
    for a, c, z0, z1 in ((-6.35, KH[0], 0, 3.2), (KH[1], -3.25, 0, 3.2), (KH[0], KH[1], KH[3], 3.2)): b.box(((a + c) / 2, .062, (z0 + z1) / 2), (c - a, .09, z1 - z0), bev=.002)
    b.obj('house_core', [M.pbr('house_core', 'brown_mud_dry', 1.2, 'world', val=1.1)])
# ================================================================ 6 안방문
K_ = 1.63; VB = np.linspace(.107, .633, 9); HB = (.085, .125, .165, .72, .76, .80, .84, .88, 1.43, 1.47, 1.51)
def leaf(b, east, W_=.74, H=1.622, vb=VB, hb=HB, handle=True, off=None, deco=True):
    """띠살문 한 짝: 돌쩌귀 쪽이 x 0, 바깥이 -y. 종이는 방 쪽(y .031). 재질 0 살 1 종이 2 쇠"""
    r = b.r; s = .046; y = .015
    for x in (s / 2, W_ - s / 2): timber(b, (x, y, 0), (x, y, H), s, .030, .05, .003, .0012, 1, 0, up=(0, 1, 0), side=(math.pi * 1.5, math.pi * .5), cd=.004)
    for z, h in ((.035, .070), (H - .024, .048)): timber(b, (s, y, z), (W_ - s, y, z), .0295, h, .06, .003, .001, 1, 0, side=(math.pi,), cd=.004, cap=(False, False))
    n = len(vb); d = r.normal(size=(n, 2)) * .0011; a = np.stack([vb + d[:, 0], np.full(n, .0215), np.full(n, .06)], 1); c = np.stack([vb + d[:, 1], np.full(n, .0215), np.full(n, H - .04)], 1); m = len(hb); hb = np.asarray(hb); e = r.normal(size=(m, 2)) * .0011
    for i in range(n): timber(b, a[i], c[i], .0098 + r.normal() * .0005, .0172, .045, .0014, .0006, 0, 0, up=(0, 1, 0), k=2, cap=(False, False))
    for i in range(m): timber(b, (.04, .0218, hb[i] + e[i, 0]), (W_ - .04, .0218, hb[i] + e[i, 1]), .0164, .0098 + r.normal() * .0005, .045, .0014, .0006, 0, 0, k=2, cap=(False, False))
    x = np.linspace(.031, W_ - .030, 60); z = np.linspace(.048, H - .033, 130); X, Z = np.meshgrid(x, z); nb = np.min(np.abs(X[..., None] - vb), 2); hh = np.min(np.abs(Z[..., None] - hb), 2); inn = sm(X, .05, .075) * sm(W_ - X, .05, .075) * sm(Z, .075, .10) * sm(H - Z, .055, .08); Y = .0308 + .0011 * inn * sm(np.minimum(nb, hh), .006, .03) * 2 * fbm(np.stack([X * 9 + east * 7, Z * 5], 2), 3, 3 + east) + .0006 * (1 - inn) * (1 + 2 * fbm(np.stack([X * 30, Z * 30], 2), 2, 6)); uo = .5 * east if off is None else off; b.grid(np.stack([X, Y, Z], 2), np.stack([X / K_ + uo, Z / K_ + (0 if off is None else .02)], 2), 1, rnd=.5, flip=True)
    if handle:
        hx, hz = W_ - .021, .815
        for sg, y0 in ((-1, -.001), (1, .0325)): b.lathe([(0, .0016), (.013, .0014), (.0185, .0006), (.0195, 0)][::-1], (0, 0, 0), 20, 2) if False else None; q = np.linspace(0, 2 * np.pi, 21); D = np.stack([np.concatenate([[0], np.cos(q) * .012, np.cos(q) * .0195]), np.concatenate([[.0022], q * 0 + .0018, q * 0 + .0003]), np.concatenate([[0], np.sin(q) * .012, np.sin(q) * .0195])], 1); D[:, 1] *= sg; j = np.arange(20); f3 = np.stack([j * 0, j + 1, j + 2], 1); f4 = np.stack([j + 1, j + 22, j + 23, j + 2], 1); f3, f4 = (f3, f4) if sg < 0 else (f3[:, ::-1], f4[:, ::-1]); b.add(D + (hx, y0, hz), [f3, f4], D[:, [0, 2]], 0., None, 2); ring(b, (hx, y0 + sg * .006, hz), .0062, .0021, 2, (0, 0, 90), 7, 16); ring(b, (hx + .001, y0 + sg * .0085, hz - .0275), .0285, .0031, 2, (sg * 7, 0, 5), 9, 40)
        for dz in (-.017, .017): b.blob((hx - .013, -.002, hz + dz), (.0024, .0015, .0024), 2, .05, mat=2)
    for z in (.235, H - .27):
        b.cyl((-.002, -.009, z - .038), (-.002, -.009, z + .002), .0078, None, 14, 1, 2); b.cyl((-.002, -.009, z + .004), (-.002, -.009, z + .040), .0074, None, 14, 1, 2); b.box((.020, -.0026, z + .021), (.036, .0022, .026), bev=.0008, mat=2, wear=.003); [b.blob((.014 + .015 * i, -.0042, z + .021 + (-1) ** i * .006), (.0028, .0014, .0028), 2, .05, mat=2) for i in range(2)]
def strip(b, P0, P1, side, w=.028, amp=.006, seed=0, mat=0):
    """문풍지: P0→P1을 따라 붙인 종이 띠, side 쪽으로 w만큼 너풀거림"""
    P0, P1, side = np.asarray(P0, float), np.asarray(P1, float), C.unit(side); L = np.linalg.norm(P1 - P0); n = int(L / .012); t = np.linspace(0, 1, n); v = np.linspace(0, 1, 6); d = C.unit(P1 - P0); nn = np.cross(d, side); cu = v[None] ** 1.6; wv = 2 * fbm(np.stack(np.broadcast_arrays(t[:, None] * L * 14 + seed, v[None] * .8), 2), 3, seed); ww = w * (1 + .10 * 2 * fbm(np.stack([t * L * 40, t * 0 + seed], 1), 3, seed + 1))[:, None]; X = P0 + (P1 - P0) * t[:, None, None] + side * (v[None] * ww)[..., None] + nn * (cu * (wv * amp * 1.6 + amp * .35))[..., None]; uv = np.stack(np.broadcast_arrays(.462 + v[None] * .022, .04 + t[:, None] * L / K_ * .9), 2); b.grid(X, uv, mat, rnd=.5)
def m_punji():
    """문풍지 종이(고침 3): 해묵어 누렇게 뜬 한지. 올이 비치고, 빗물 얼룩 테와 손때. 창호지보다 한 톤 누렇고 어둡다. edge = 붙은 쪽 0 → 너풀거리는 끝 1"""
    t = T('house_punjip'); u = t.uv(); p = t.pos(); e = t.attr('edge'); r = t.attr('rnd'); f = t.noise(t.map(u, (520., 60., 1.), 17.), 1., 4, .7) * .5 + t.noise(t.map(u, (60., 420., 1.), -24.), 1., 4, .7) * .5; n = t.noise(p, 8., 5, .65); m = t.noise(p, 34., 5, .7); g = t.noise(p, 3.3, 4)
    c = t.mix(n.step(.34, .68), (.52, .488, .415), (.43, .390, .312)); c = t.mul(c, t.gray(f * .9 + .52)); c = t.mul(c, t.gray(t.rng(r, 0., 1., .78, 1.10, False))); q = m * .55 + n * .45; rg = t.math('ABSOLUTE', q - .53).step(.022, .003) * g.step(.42, .58); c = t.mix(rg * .30, c, (.185, .125, .070)); c = t.mix(q.step(.545, .60) * g.step(.42, .58) * .18, c, (.235, .170, .100)); c = t.mix(e.step(.30, .0) * m.step(.35, .65) * .45, c, (.15, .105, .065)); c = t.mix(e.step(.86, 1.) * m.step(.40, .62) * .35, c, (.20, .15, .10))
    cz = t.math('ABSOLUTE', t.noise(t.map(u, (13., 30., 1.), 14.), 1., 2, .4) - .5).step(.085, .0) * n.step(.30, .60); c = t.mix(cz * .30, c, (.20, .155, .10)); b = t.bump(f + m * .8 - cz * 1.2, .0018); return t.end(t.lucent(t.bsdf(color=c, rough=.88, nrm=b, spec=.12), t.mul(t.mul(c, (.88, .83, .70)), t.gray(((m * 1.1 + f * 1.5 - .42).clamp() * (1. - cz * .50)).max(.12))), .46, b))
def punji(b, P0, P1, side, w=.026, amp=1., seed=0, mat=0, glue=.0, lap=.006, neat=.8):
    """문풍지(고침 3): 손으로 찢은 한지 띠를 두세 장 이어 붙임. 끝은 들쭉날쭉하고 군데군데 뜯기거나 말린다. neat = 가지런한 정도(1이면 칼로 자른 듯 곧다). 0이던 12-26 아침 판은 처음 보는 눈 넷 가운데 셋이 「뜯긴 종이·빵 껍질」이라 했다. glue = 나무에 붙은 너비(m), 말린 정도는 각도로 쌓아 종이 길이가 늘지 않는다"""
    r = np.random.default_rng(seed); P0, P1, side = np.asarray(P0, float), np.asarray(P1, float), C.unit(side); L = np.linalg.norm(P1 - P0); d = C.unit(P1 - P0); nn = np.cross(d, side); s = 0.; v = np.linspace(0, 1, 11); j = 0
    while s < L - .01:
        ln = r.uniform(.30, .62); e = min(s + ln, L); e = L if L - e < .16 else e; a, c = max(s - lap, 0.), e; n = max(8, int((c - a) / .0060)); t = np.linspace(a, c, n); q = lambda f, o, k: 2 * fbm(np.stack([t * f + 7.7 * j, t * 0 + seed], 1), o, seed + k)
        wd = (w + glue) * (1 + (.05 * r.normal() + .075 * q(6., 3, 1)) * (1 - .6 * neat)) + (.0030 * q(85., 3, 2) + .0018 * q(300., 2, 3)) * (1 - .8 * neat)                              # 너비: 큰 어긋남 + 찢긴 잔결
        for _ in range(int(r.poisson((c - a) * 4.2 * (1 - .85 * neat)))): h = r.uniform(.004, .018); wd = wd - w * r.uniform(.15, .55) * np.clip(1 - np.abs(t - r.uniform(a, c)) / h, 0, 1) ** r.uniform(.5, 1.2)      # 뜯긴 자리
        wd = np.maximum(wd, glue + .003); th = .30 - .08 * neat + (.55 * q(7., 3, 4) + .25 * q(26., 2, 5)) * (1 - .55 * neat)
        for _ in range(int(r.integers(1, 3))): th = th + (1 - .7 * neat) * r.uniform(.9, 2.3) * (1 if r.random() < .7 else -.8) * np.exp(-((t - r.uniform(a, c)) / r.uniform(.022, .060)) ** 2)      # 말린 자리
        vg = np.clip((v[None] * wd[:, None] - glue) / np.maximum(wd[:, None] - glue, 1e-4), 0, 1); an = amp * th[:, None] * vg ** 1.35; dv = np.diff(v)[None] * wd[:, None]; am = (an[:, 1:] + an[:, :-1]) / 2; X = np.concatenate([np.zeros((n, 1)), np.cumsum(np.cos(am) * dv, 1)], 1); Y = np.concatenate([np.zeros((n, 1)), np.cumsum(np.sin(am) * dv, 1)], 1) + .0005 * (j % 2) + .0004 * (1 - vg) * q(60., 2, 6)[:, None]
        k0, k1 = np.clip(1 - (t - a) / .02, 0, 1), np.clip(1 - (c - t) / .02, 0, 1); T_ = t[:, None] + (k0 * (0 if a <= 0 else 1) * r.normal() * .006 + k1 * (0 if c >= L else 1) * r.normal() * .006)[:, None] * (v[None] - .3) + (k1[:, None] ** 3 * (0 if c >= L else 1) - k0[:, None] ** 3 * (0 if a <= 0 else 1)) * .0022 * 2 * fbm(np.stack([v * 9, v * 0 + j], 1), 2, seed)[None]
        G = P0 + d * T_[..., None] + side * X[..., None] + nn * Y[..., None]; b.grid(G, np.stack([v[None] * wd[:, None] + seed * .31, T_ + j * .77], 2), mat, edge=np.broadcast_to(v[None], X.shape).copy(), rnd=r.random()); s = e; j += 1
def door():
    wl = W('house_sal', 'rough_wood', 90, .55, (.98, .74, .50), 1.25, .58, 1.05, (.42, .86), .0007, hand=(1.72, .22, .45), sun=.16, var=.10); pp = m_paper(); ir = m_iron(); pj = m_punji(); MT = [wl, pp, ir, pj]; a, c = DOOR_LEAF; b = B(41)
    with b.at((DOOR[0] + .004, 1.031, DOOR[2] + .004), rz=a): leaf(b, 0); punji(b, (.7285, .0316, .001), (.7285, .0316, 1.621), (1, .02, 0), .021, 1., 3, 3, glue=.0115)
    b.obj('house_door_w', MT); b = B(47)      # 안쪽 문고리에 묶어 둔 헝겊 끈
    with b.at((DOOR[0] + .004, 1.031, DOOR[2] + .004), rz=a):
        for k, (dx, l) in enumerate(((-.004, .112), (.006, .088))):
            t = np.linspace(0, 1, 34); P = np.stack([.720 + dx * t * 2.4 + .005 * np.sin(t * 6 + k), .047 + .004 * np.sin(t * 5 + k), .765 - l * t], 1); q = np.linspace(-1, 1, 13); w = (.0045 + .0065 * sm(t, 0, .5)) * (1 + .12 * np.sin(t * 11 + k)); yy = .0030 * np.sin(q[None] * 7.5 + k * 2 + t[:, None] * 2.2) * (1 - .35 * t[:, None]); fr = -.004 * (np.abs(2 * fbm(np.stack([q * 9 + k * 5, q * 0], 1), 2, 3)))[None] * (t[:, None] > .97); X = np.stack([P[:, None, 0] + w[:, None] * q[None], P[:, None, 1] + yy, P[:, None, 2] + fr + q[None] * 0], 2); U = np.stack(np.broadcast_arrays(q[None] * .016 + k * .11, t[:, None] * l), 2); b.grid(X, U, 0); b.grid(X + (0, .0007, 0), U, 0, flip=True)
        b.blob((.721, .046, .764), (.0088, .0070, .0075), 4, .22, 3.5)
    b.obj('house_kkeun', [M.cloth('house_kkeunc', pic='house/curtain.png', wh=(.16, .16), weave=.0008, fade=.3, dirty=.7)]); b = B(42)
    with b.at((DOOR[1] - .004, 1.031, DOOR[2] + .004), rz=c, sc=(-1, 1, 1)): leaf(b, 1)
    b.obj('house_door_e', MT); fr = W('house_mun', 'rough_wood', 90, .7, (.84, .64, .45), 1.15, .52, 1.05, (.36, .82), .0014, hand=(1.75, .30, .6), sun=.22, wear=((.24, .17, .105), .45, 18., .64)); b = B(43); x0, x1, z0, z1 = DOOR; y0, y1 = 1.036, 1.172; ym, dy = (y0 + y1) / 2, y1 - y0
    for x, s in ((x0 - .042, 1), (x1 + .042, -1)): timber(b, (x, ym, z0 - .02), (x, ym, z1 + .02), .084, dy, .05, .005, .0022, 2, 0, up=(0, 1, 0), side=(math.pi * 1.5, math.pi * .5, 0), cd=.008, k=7); b.box((x + s * .048, 1.084, (z0 + z1) / 2), (.013, .020, z1 - z0 - .01), bev=.002)
    timber(b, (x0 - .13, ym, z1 + .052), (x1 + .13, ym, z1 + .052), dy + .012, .106, .05, .005, .0025, 2, 0, side=(math.pi, 0, math.pi * 1.5), cd=.008, k=7); b.box(((x0 + x1) / 2, 1.084, z1 - .007), (x1 - x0 - .02, .020, .014), bev=.002); b.obj('house_munteul', [fr]); th = W('house_threshold', 'fine_grained_wood', 90, .8, (.92, 1.06, 1.16), .60, 1.35, 1.05, (.30, .74), .0012, wear=((.20, .145, .095), .5, 14., .58), gloss=.05); b = B(44); timber(b, (x0 - .12, 1.099, .838), (x1 + .12, 1.099, .838), .162, .164, .04, .011, .002, 2, 0, side=(math.pi * .5, math.pi * .5), cd=.006, k=9)
    def worn(v): v = v.copy(); k = sm(v[:, 2], .86, .915); g = np.exp(-((v[:, 0] + 1.38) / .36) ** 2); v[:, 2] -= k * g * .015 * (1 + .25 * np.cos((v[:, 1] - 1.1) * 25)); v[:, 1] += k * g * .010 * np.sign(1.1 - v[:, 1]) * sm(np.abs(v[:, 1] - 1.1), .05, .08); return v
    b.warp(worn); b.obj('house_munjibang', [th]); b = B(45); punji(b, (x0 + .001, 1.076, z0 + .006), (x0 + .001, 1.076, z1 - .004), (1, .22, 0), .022, .8, 11); punji(b, (x1 - .001, 1.076, z1 - .004), (x1 - .001, 1.076, z0 + .006), (-1, .22, 0), .023, .8, 12); punji(b, (x0 + .006, 1.0745, z1 - .001), (x1 - .006, 1.0745, z1 - .001), (0, .22, -1), .021, .8, 13); b.obj('house_punji', [pj], angle=80); b = B(46)      # 문틀에 박힌 돌쩌귀 암짝과 못
    for x, s in ((x0, -1), (x1, 1)):
        for z in (z0 + .24, z0 + 1.356): b.box((x + s * .022, 1.0335, z - .012), (.036, .0024, .026), bev=.0008, wear=.003)
    for x, z in ((x0 - .05, 2.30), (x1 + .045, 2.44), (-1.62, 2.61), (-2.2, 2.615)): b.cyl((x, 1.040, z), (x + .002, 1.008, z + .006), .0018, None, 8); b.cyl((x + .002, 1.008, z + .006), (x + .002, 1.0065, z + .006), .0042, None, 10)
    b.obj('house_mun_nail', [ir])
# ================================================================ 7 마루방 새시, 작은방
def sash_panel(b, x0, x1, z0, z1, y, mid=None, w=.045, fd=.028):
    """새시 한 짝: 재질 0 알루미늄, 1 유리, 2 검은 고무"""
    for x in (x0 + w / 2, x1 - w / 2): b.box((x, y, (z0 + z1) / 2), (w, fd, z1 - z0), bev=.0025, wear=.004)
    for z, h in [(z0 + .035, .07), (z1 - .022, .044)] + ([(mid, .04)] if mid else []): b.box(((x0 + x1) / 2, y, z), (x1 - x0 - w * 1.9, fd * .92, h), bev=.0025, wear=.004)
    for a, c in ([(z0 + .07, mid - .02), (mid + .02, z1 - .044)] if mid else [(z0 + .07, z1 - .044)]):
        b.grid([[(x0 + w, y, a), (x1 - w, y, a)], [(x0 + w, y, c), (x1 - w, y, c)]], mat=1)
        for x in (x0 + w + .002, x1 - w - .002): b.box((x, y - fd * .40, (a + c) / 2), (.005, .006, c - a), bev=.001, mat=2)
        for z in (a + .002, c - .002): b.box(((x0 + x1) / 2, y - fd * .40, z), (x1 - x0 - 2 * w, .006, .005), bev=.001, mat=2)
def mbang():
    al, gl, rb = m_alu(), M.glass('house_glass', .20), m_rubber('house_rub', (.02, .02, .02)); wd = bpy.data.materials['house_mun']; x0, x1, z0, z1 = SASH; b = B(51); y = 1.085
    for x in (x0 + .012, x1 - .012): b.box((x, y, (z0 + z1) / 2), (.045, .085, z1 - z0), bev=.003)
    for z in (z0 + .018, z1 - .018): b.box(((x0 + x1) / 2, y, z), (x1 - x0, .085, .036), bev=.003)
    b.box(((x0 + x1) / 2, y - .014, z0 + .040), (x1 - x0 - .06, .004, .012), bev=.001); b.box(((x0 + x1) / 2, y + .020, z0 + .040), (x1 - x0 - .06, .004, .012), bev=.001); E = np.linspace(x0 + .03, x1 - .03, 5)
    for i, o in enumerate((0, .008, -.035, .0)): sash_panel(b, E[i] - .02 + o, E[i + 1] + .02 + o, z0 + .038, z1 - .034, y + (-.017 if i in (1, 2) else .017), mid=1.36)
    for i in (1, 2): b.box((E[2] + (-.045 if i == 1 else .012), y - .034, 1.52), (.018, .008, .11), bev=.003, mat=2)
    b.jit(.0012, 1.4, 5); b.obj('house_sash', [al, gl, rb]); b = B(52)
    for x in (x0 - .035, x1 + .035): timber(b, (x, 1.075, .76), (x, 1.075, z1 + .06), .075, .105, .06, .005, .003, 2, 0, up=(0, 1, 0), side=(math.pi * 1.5,))
    b.obj('house_sash_wood', [wd]); cu = M.cloth('house_curtain', pic='house/curtain.png', wh=(.55, .55), trans=.35, fade=.4, bump=.0004); b = B(53)
    for a, c, k, s in ((.74, 1.62, 15, 1), (2.42, 2.78, 7, 4)): u = np.linspace(0, 1, 150); v = np.linspace(0, 1, 24); U, V = np.meshgrid(u, v); Y = 1.215 + (.022 + .016 * V) * np.sin(U * k * 6.283 + 1.3 * np.sin(U * 9 + s) + V * .5) + .02 * 2 * fbm(np.stack([U * 4 + s, V * 2], 2), 2, s); X = a + (c - a) * (U + .012 * np.sin(U * k * 12.5)); b.grid(np.stack([X, Y, 2.42 - V * 1.60], 2), np.stack([U * (c - a) * 1.7, 1.6 - V * 1.6], 2))
    b.cyl((.6, 1.215, 2.44), (2.9, 1.215, 2.43), .008, None, 10); b.obj('house_curtain', [cu]); b = B(54); dk = W('house_furn', 'fine_grained_wood', 90, .6, (1.5, 1.2, 1.), 1.1, 1.2, gloss=.2); wt = M.plain('house_fridge', (.55, .54, .50), .3, coat=.3); b.box((2.72, 4.2, 1.62), (.62, .60, 1.62), bev=.02, mat=1); b.box((2.72, 3.895, 1.95), (.58, .012, .02), bev=.003, mat=0); b.box((1.35, 4.35, 1.25), (1.5, .40, .9), bev=.01); b.box((1.35, 4.14, 1.42), (1.46, .012, .012), bev=.002, mat=1); b.box((1.0, 4.35, 1.86), (.55, .30, .30), bev=.02, mat=1); b.box((1.75, 2.6, 1.0), (.9, .6, .035), bev=.01)
    for dx in (-.4, .4):
        for dy in (-.25, .25): b.box((1.75 + dx, 2.6 + dy, .9), (.04, .04, .2))
    b.obj('house_mb_in', [dk, wt])
def jageun():
    wl, pp, ir, fr = [bpy.data.materials[n] for n in ('house_sal', 'house_paper', 'house_iron', 'house_mun')]; x0, x1, z0, z1 = JD; b = B(56)
    with b.at((x0 + .004, 1.040, z0 + .004)): leaf(b, 0, x1 - x0 - .008, z1 - z0 - .010, np.linspace(.095, x1 - x0 - .105, 8), (.085, .125, .165, .60, .64, .68, .72, 1.22, 1.26, 1.30), off=.02)
    b.obj('house_jdoor', [wl, pp, ir]); b = B(57)
    for x in (x0 - .035, x1 + .035): timber(b, (x, 1.085, z0 - .02), (x, 1.085, z1 + .02), .070, .105, .06, .005, .003, 1, 0, up=(0, 1, 0), side=(math.pi * 1.5,))
    for z in (z0 - .055, z1 + .04): timber(b, (x0 - .1, 1.085, z), (x1 + .1, 1.085, z), .115, .09 if z > 1 else .13, .06, .006, .003, 1, 0, side=(math.pi,))
    a, c, e, f = JW
    for x in (a - .03, c + .03): timber(b, (x, 1.082, e - .05), (x, 1.082, f + .05), .062, .10, .07, .004, .003, 1, 0, up=(0, 1, 0))
    for z in (e - .03, f + .03): timber(b, (a - .09, 1.080, z), (c + .09, 1.080, z), .11, .062, .07, .004, .003, 1, 0)
    b.obj('house_jb_wood', [fr]); t = T('house_net'); u = t.uv(); p = t.pos(); n = t.noise(p, 6., 5, .65); k = n.step(.35, .75) * .22 + .50; s = t.bsdf(color=t.mix(n.step(.5, .7), (.050, .066, .060), (.13, .085, .05)), rough=.6); net = t.end(t.n('ShaderNodeMixShader', {0: k, 1: t.n('ShaderNodeBsdfTransparent', {0: (1, 1, 1)}), 2: s})); b = B(58); m = (a + c) / 2; sash_panel(b, a, m + .025, e, f, 1.105, w=.036); sash_panel(b, m - .025, c, e, f, 1.078, w=.036); sash_panel(b, a + .005, m + .02, e + .005, f - .005, 1.052, w=.026, fd=.016); b.jit(.001, 1.4, 6); o = b.obj('house_jwin', [bpy.data.materials['house_alu'], bpy.data.materials['house_glass'], bpy.data.materials['house_rub']]); b = B(59); b.grid([[(a + .03, 1.049, e + .06), (m, 1.049, e + .06)], [(a + .03, 1.049, f - .045), (m, 1.049, f - .045)]]); b.obj('house_net', [net]); b = B(60); u = np.linspace(0, 1, 70); v = np.linspace(0, 1, 12); U, V = np.meshgrid(u, v); b.grid(np.stack([a + (c - a) * U, 1.19 + .018 * np.sin(U * 60 + V), f - V * .8], 2), np.stack([U * 1.3, .8 - V * .8], 2)); b.obj('house_jcurtain', [M.cloth('house_cloth2', (.50, .46, .36), trans=.3)])
def ipchun():
    """기둥에 붙인 입춘첩 두 장: 지난 2월에 붙여 바래고 귀퉁이가 뜸"""
    from mathutils import kdtree
    m = M.own('house_ipchun', 'house/ipchun', (.22, .46), .85, alpha=True); q = C.verts(bpy.data.objects['house_cols']); q = q[(q[:, 1] < -.05) & (q[:, 1] > -.2) & (q[:, 2] > 1.2) & (q[:, 2] < 2.3)]; kd = kdtree.KDTree(len(q)); [kd.insert((v[0], v[2] * .5, 0), i) for i, v in enumerate(q)]; kd.balance(); front = lambda x, z: min(q[i][1] for _, i, _ in kd.find_n((x, z * .5, 0), 6))
    for k, (x, dx, rz, z) in enumerate(((-3.3, .004, 1.6, 1.50), (.3, -.005, -2.2, 1.485))):
        u = np.linspace(0, .11, 9); v = np.linspace(0, .46, 32); U, V = np.meshgrid(u, v); c, s_ = math.cos(math.radians(rz)), math.sin(math.radians(rz)); X, Z = (U - .055) * c - (V - .23) * s_, (U - .055) * s_ + (V - .23) * c; lift = .012 * sm(.10 - V, 0, .10) * sm(np.abs(U - (.11 if k else 0)), .10, .0) + .0022 * (2 * fbm(np.stack([U * 22 + k, V * 9], 2), 3, 5 + k)) + .007 * sm(V, .43, .46) * sm(U, .05, .11); b = B(180 + k); Yf = np.vectorize(front)(x + dx + X, z + .23 + Z); b.grid(np.stack([x + dx + X, Yf - .0022 - np.maximum(lift, 0), z + .23 + Z], 2), np.stack([U + .11 * (1 - k), V], 2), 0); b.obj(f'house_ipchun{k}', [m])
# ================================================================ 8 부엌문
def m_kwood(name, plank):
    """부엌 문틀·문짝: 회갈색 헌 소나무. 결을 따라 갈라지고, 밑은 물에 불어 짙고, 손 닿는 높이는 손때로 번들, 위는 그을음, 녹물은 돌쩌귀와 문고리 둘레에만"""
    t = T(name); u = t.uv(); p = t.pos(); x, y, z = t.xyz(p); r = t.attr('rnd'); q = t.n('ShaderNodeVectorMath', {0: u, 1: t.vec(r * 13.7, r * 7.9, 0.)}, operation='ADD'); v = t.map(q, 1. / .62, 90); s = t.xyz(t.hsv(t.tex(M.ph('rough_wood', 'diff'), v), .5, 0., 1.))[0]; h = t.tex(M.ph('rough_wood', 'disp'), v, True); n, m = t.noise(p, 2.1, 6, .65), t.noise(p, 13., 5, .68); w = (t.noise(t.map(q, (1.1, 5., 1.)), 1., 3, .5) - .5); qx, qy, _ = t.xyz(q); fv = t.vec(qx * 5., (qy + w * .05) * 300., 0.); f = t.noise(fv, 1., 5, .66); g2 = t.noise(t.vec(qx * 1.6, (qy + w * .05) * 74., 3.), 1., 4, .6)
    k = ((s - .16) * 1.5 + (f - .5) * 1.1 + (g2 - .5) * 1.2 + .42).clamp(); c = t.mix(k, (.0036, .0029, .0022) if plank else (.0120, .0092, .0068), (.0265, .0212, .0156) if plank else (.060, .048, .035)); g3 = t.noise(t.vec(qx * .9, (qy + w * .04) * 19., 7.), 1., 5, .66); c = t.mul(c, t.gray(n * .16 + g3 * .95 + .44)); dr = (t.noise(t.vec(qx * .55, qy * 11., 13.), 1., 5, .62) * .8 + g3 * .4).step(.60, .80); c = t.mix(dr * (.62 if plank else .4), c, t.mul(c, (.34, .30, .26))); c = t.mul(c, t.gray(t.rng(r, 0., 1., .52, 1.40, False))); ck = (1. - f).step(.60, .74) * (1. - g2).step(.44, .62); c = t.mix(ck * .85, c, (.006, .0046, .0034))
    kv = t.vec(qx * 1.7 + w * .10, qy * 8.0, 0.); kn = t.voro(kv, 1.); ko = t.voro(kv, 1., out=1); kn.s.node.voronoi_dimensions = ko.s.node.voronoi_dimensions = '2D'; ko = t.xyz(ko)[0].step(.52, .56); kr = t.math('SINE', kn * 95. + g2 * 5.) * .5 + .5; c = t.mix(kn.step(.30, .10) * ko * .45, c, t.mul(c, t.gray(kr * .8 + .30))); kn = (kn + (f - .5) * .04).step(.115, .080) * ko; c = t.mix(kn * .9, c, t.mul((.0068, .0044, .0030), t.gray(kr * .8 + .5)))                                                     # 어두운 옹이
    gy = (g3 * .9 + f * .5).step(.70, .92) * z.step(.4, .8) * (1. if plank else .45); c = t.mix(gy * .5, c, t.mul((.030, .0265, .0215) if plank else (.085, .075, .062), t.gray(f * .9 + .5)))                                                                      # 비바람에 허옇게 센 자리
    wt = t.rng(z + (g2 - .5) * .42 + (g3 - .5) * .36, .24, .50, 1., 0.); c = t.mix(wt * .92, c, t.mul(c, (.34, .305, .265))); c = t.mix(t.rng(z + (m - .5) * .12, .07, .17, 1., 0.) * .5, c, t.mul((.070, .054, .038), t.gray(m * .9 + .5)))      # 물에 분 밑동, 튄 흙
    nz = t.xyz(t.nrm()); hd = (z - 1.13) / .24; hd = t.math('EXPONENT', (hd * hd) * -1., 0.) * (m * .4 + g3 * .8 + .25).clamp(); R = .86 - k * .08; ax = t.math('ABSOLUTE', x + 4.70)
    if plank: hd = hd * ax.step(.62, .80); c = t.mix(hd * .75, c, t.mul(c, (.46, .38, .31))); R = R - hd * .44; st = t.rng(z + (n - .5) * .6, 1.45, 2.05, 0., 1.) * ax.step(1.05, .55); c = t.mix(st * .86, c, t.mul((.0052, .0044, .0036), t.gray(f * 1.2 + .4))); sp = (1. - st) * .06 + hd * .16 + .01
    else:
        inn = t.math('ABSOLUTE', nz[0]).step(.5, .9) * ax.step(.56, .52); st = (t.rng(z + (n - .5) * .45, .75, 1.75, 0., 1.) * (inn * .3 + .70) + inn * t.rng(z + (m - .5) * .3, .05, .7, .35, .95)).clamp(); top = z.step(1.95, 1.99); st = st.max(top * (.93 + (f - .5) * .3) - top * (m * 1. + n * .8).step(.95, 1.25) * .22); c = t.mix(st * .97, c, t.mul((.0034, .0027, .0021), t.gray(f * 1.3 + g2 * .5 + .15))); lip = top * t.rng(z + (m - .5) * .05, 1.995, 2.045, 1., 0.) * t.math('ABSOLUTE', x + 4.7 + (n - .5) * .3).step(.62, .35) * nz[2].step(-.6, -.15); hd = (hd * (inn * .2 + .5)).max(lip * .6); c = t.mix(lip * .8, c, (.0040, .0029, .0021)); R = R - hd * .42 * (m * .6 + .6); sp = (1. - st) * .10 + hd * .10 + .002
    ru = None
    for a, b in ((-5.204, .365), (-5.204, 1.705), (-4.196, .365), (-4.196, 1.705), (-5.642, 1.065), (-3.758, 1.065)): dx = x - a; dz = z - b; d = t.math('SQRT', dx * dx * 1.6 + dz * dz); e = (d + (m - .5) * .030 + (f - .5) * .030).step(.030, .012).max(t.math('EXPONENT', (dx * dx) * -2600., 0.) * dz.step(.01, -.02) * t.rng(dz, -.20, -.03, 0., .5)); ru = e if ru is None else ru.max(e)
    ru = ru * (m * .7 + f * .9).step(.55, .95) * (1. if plank else .25); c = t.mix(ru * .8, c, t.mix(m, (.0065, .0034, .0020), (.0190, .0098, .0050))); sp = sp * (1. - ru)
    H = h * .6 + f * .5 - ck * 1.1 + g2 * .4; return t.done(color=c, rough=R.clamp().max(.24), bump=[(H, .0030), (f, .0008)], spec=sp.clamp())
def kdoor():
    fr = m_kwood('house_kframe', False); x0, x1, z0, z1 = KDOOR; b = B(61)
    for x in (x0 - .05, x1 + .05): timber(b, (x, .035, .02), (x, .035, z1 + .02), .10, .135, .05, .008, .004, 2, 0, up=(0, 1, 0), side=(math.pi * 1.5,))
    timber(b, (x0 - .20, .030, z1 + .058), (x1 + .20, .030, z1 + .05), .150, .125, .04, .017, .009, 3, 0, side=(math.pi, math.pi * 1.4), bow=.006); q = B(62); timber(q, (x0 - .02, .035, .008), (x1 + .02, .035, .008), .15, .095, .05, .014, .004, 2, 0, side=(math.pi / 2, math.pi))
    def worn(v): v = v.copy(); v[:, 2] -= sm(v[:, 2], .02, .05) * .018 * np.exp(-((v[:, 0] + 4.68) / .28) ** 2); return v
    q.warp(worn); b.obj('house_kframe', [fr]); q.obj('house_ksill', [fr]); pl = m_kwood('house_kplank', True); ir = bpy.data.materials['house_iron']; b = B(63)
    for hx, sg, ang in ((x0 - .004, 1, 180 + 6.), (x1 + .004, -1, -174.)):      # 서쪽 짝은 바깥으로 젖혀 서쪽 벽에, 동쪽 짝은 동쪽 벽에
        with b.at((hx, -.052, z0 + .035), rz=ang if sg > 0 else -ang + 0., sc=(sg, 1, 1)):
            H = z1 - z0 - .06; ws = b.r.uniform(.10, .15, 4); ws *= .492 / ws.sum(); x = .002
            for w in ws: timber(b, (x + w / 2, .013, b.r.uniform(0, .012) * 2.4), (x + w / 2, .013, H - b.r.uniform(0, .01)), w - .004, .024, .06, .003, .0025, 1, 0, up=(0, 1, 0), side=(math.pi * 1.5,), cd=.006); x += w
            for z in (.22, H * .55, H - .20): timber(b, (.01, .040, z), (.485, .040, z + b.r.uniform(-.008, .008)), .030, .062, .06, .004, .002, 1, 0, side=(0,), cd=.005)
            for z in (.22, H * .55, H - .20):
                for w in np.cumsum(ws) - ws / 2: b.blob((w, -.0015, z + b.r.uniform(-.012, .012)), (.0055, .003, .0055), 2, .08, mat=1)
            for z in (.22, H * .55, H - .20):                                    # 보이는 쪽(띠장) 못: 널마다 하나둘, 대가리가 비뚤다
                for w in np.cumsum(ws) - ws / 2:
                    for q in ((-.022, .009), (.020, -.010))[:int(b.r.integers(1, 3))]: b.blob((w + q[0] + b.r.normal() * .005, .0555, z + q[1] + b.r.normal() * .004), (.0062, .0030, .0058), 2, .14, mat=2)
            ring(b, (.44, .034, 1.03), .029, .0036, 2, (-7, 0, 4)); ring(b, (.44, .030, 1.058), .007, .0026, 2, (0, 0, 90)); b.box((.44, .0262, 1.062), (.034, .002, .044), bev=.0008, mat=2)
            ring(b, (.44, -.010, .98), .030, .0036, 1, (6, 0, 0)); ring(b, (.44, -.006, 1.008), .007, .0024, 1, (0, 0, 90)); [b.cyl((-.006, .0, z), (-.006, .0, z + .06), .010, None, 12, mat=1) for z in (.25, H - .30)]
    b.obj('house_kdoor', [pl, ir, M.plain('house_knail', (.0095, .0056, .0036), .85, spots=.4, spec=.06, dus=0.)])
# ================================================================ 9 지붕
def sagz(x, y):
    """오래된 지붕이 내려앉은 만큼(m). 처마 끝은 0, 용마루 가운데가 가장 깊다"""
    x = np.asarray(x, float); q = np.clip((x + 4.8) / 9.2, 0, 1); return -(.050 * np.sin(np.pi * q) ** 1.3 + .030 * np.exp(-((x - 1.9) / .8) ** 2) + .016 * np.sin(q * 19.) * np.sin(np.pi * q)) * sm(RIDGE_Y - np.abs(np.asarray(y, float) - RIDGE_Y), EAVE_Y + .5, RIDGE_Y)
def rp(x, s, h): x, s, h = np.broadcast_arrays(x, s, h); y = EAVE_Y - .10 * CT + s * CT - h * ST; return np.stack([x, y, 2.83 - .10 * ST + s * ST + h * CT + sagz(x, y)], -1)      # 앞 경사면: s는 처마 끝에서 위로, h는 면에서 뜬 높이
def wx(x, j):
    """골 간격이 조금씩 밀린 만큼(m). j 몇째 줄(0이 처마)"""
    x = np.asarray(x, float); return .013 * 2 * fbm(np.stack([x * .8 + j * 11.3, x * 0], -1), 2, 21) + .0035 * np.sin(x * 9.7 + j * 2.1)
SWAP = {(0, 10): .94, (1, 3): .94, (1, 12): .98, (2, 7): .94}      # 갈아 끼운 장(줄, 칸): .94 맨 회색, .98 푸른 회색
def roof():
    rf = m_roof(); r = np.random.default_rng(7); r2 = np.random.default_rng(77); b = B(71); S1 = (RIDGE_Y - EAVE_Y) / CT + .10; XL, XR = -7.15, 6.75; hip = lambda x: np.minimum(np.minimum(.10 + (x - XL) * 3.3 / 2.35 / CT, .10 + (XR - x) * 3.3 / 2.35 / CT), S1); A, pw = .018, .13
    for j in range(3):
        s0 = j * 1.67
        for i in range(16):
            x0 = XL + i * .91 + (r2.uniform(-.012, .012) if i else 0.); x1 = min(x0 + .965, XR); 
            if x1 - x0 < .1: continue
            nx = int((x1 - x0) / pw * 10) + 1; ns = 12; x = np.linspace(x0, x1, nx); dS = r.normal() * .010; tl = r.normal() * .006; q = r.random(); q = SWAP.get((j, i), q * .9); lift = r.uniform(.000, .005); dS += r2.uniform(-.015, .015); top = np.minimum(hip(x), s0 + 1.82); bot = s0 + dS + tl * (x - x0) / .96 - (0 if j else .0); br = np.zeros(nx)
            if r.random() < .22: k = r.random() < .5; c = r.uniform(.05, .14); br = np.clip(c - (x - x0 if k else x1 - x), 0, None) * r.uniform(.4, .9) * (1 + .3 * np.sin(x * 90))
            bot = np.minimum(bot + br, top); 
            if (top - bot).max() < .05: continue
            v = np.linspace(0, 1, ns)[:, None]; S = bot + (top - bot) * v; X = np.broadcast_to(x, S.shape); lap = .0075 * (j > 0) * (1 - (S - s0) / 1.82) * 2 + .0045 * np.exp(-((X - x0) / .05) ** 2); Hh = A * np.cos(2 * np.pi * X / pw) + lap + lift * (1 - v) + .0025 * 2 * fbm(np.stack([X * 3, S * 2], 2), 2, 5); XW = X + wx(X, j); up = rp(XW, S, Hh); lo = rp(XW, S, Hh - .0065); vy = .5 - .5 * np.cos(2 * np.pi * X / pw); uv = np.stack([(X + 7.2) / 14., S / 3.78], 2); b.grid(up, uv, 0, rnd=q, edge=vy); b.grid(lo, uv, 1, rnd=q, flip=True, edge=vy); e = np.stack([lo[0], up[0]]); b.grid(e, np.stack([uv[0], uv[0]]), 0, rnd=q); b.grid(np.stack([lo[:, 0], up[:, 0]], 1)[:, ::-1], np.stack([uv[:, 0], uv[:, 0]], 1), 0, rnd=q); b.grid(np.stack([lo[:, -1], up[:, -1]], 1), np.stack([uv[:, -1], uv[:, -1]], 1), 0, rnd=q)
    # 뒤·옆면(자리만)
    x = np.linspace(XL, XR, 700); v = np.linspace(0, 1, 8)[:, None]; S = hip(x) * v; X = np.broadcast_to(x, S.shape); P = rp(X, S, A * np.cos(2 * np.pi * X / pw)); P[..., 1] = 2 * RIDGE_Y - P[..., 1]; b.grid(P, np.stack([(X + 7.2) / 14., S / 3.78], 2), 0, flip=True, edge=.5 - .5 * np.cos(2 * np.pi * X / pw)); b.grid(P - (0, 0, .012), np.stack([X, S], 2), 1)
    for xe, xr, sg in ((XL, -4.8, 1), (XR, 4.4, -1)): y = np.linspace(EAVE_Y - .09, 2 * RIDGE_Y - EAVE_Y + .09, 420); f = 1 - np.abs(y - RIDGE_Y) / (RIDGE_Y - EAVE_Y + .09); U = f * v; Y = np.broadcast_to(y, U.shape); P = np.stack([xe + (xr - xe) * U, Y, 2.78 + (RIDGE_Z - 2.78) * U + A * np.cos(2 * np.pi * Y / pw)], 2); b.grid(P, np.stack([(Y + 2.65) / 14., U * .9], 2), 0, flip=sg > 0, edge=.5 - .5 * np.cos(2 * np.pi * Y / pw)); b.grid(P - (0, 0, .012), np.stack([Y, U], 2), 1, flip=sg < 0)
    b.obj('house_roof', [rf, m_under()]); b = B(72)      # 용마루·추녀마루: 둥근 덮개를 겹쳐 얹음
    def ridge(p, q, R, n):
        p, q = np.asarray(p, float), np.asarray(q, float); D = q - p; L = np.linalg.norm(D); F = C.frame(D)[0]; a = np.linspace(-.12 * math.pi, 1.12 * math.pi, 15); ex = np.array([np.sign(math.cos(a[0])) * R * 1.55, -R * .36])
        for i in range(n):
            t = np.linspace(i / n - .012, (i + 1) / n + .02, 7); RR = R * (1 + .05 * (1 - np.linspace(0, 1, 7)) + .02 * b.r.normal()); pr = np.stack([np.cos(a), np.sin(a)], 1); pr = np.concatenate([[(1.75, -.52)], pr, [(-1.75, -.52)]]); V = p + D * t[:, None, None] + F[:, 1] * (pr[None, :, :1] * RR[:, None, None]) + F[:, 2] * (pr[None, :, 1:] * RR[:, None, None]) + (0, 0, b.r.normal() * .006); uv = np.stack(np.broadcast_arrays((V[..., 0] + 7.2) / 14., np.clip((V[..., 1] + 1.05) / 3.4, 0, .98)), 2); b.grid(V, uv, 0, rnd=b.r.random() * .9, flip=True, edge=.62); lo = V[0]; b.grid(np.stack([lo, lo * .985 + (p + D * t[0]) * .015]), np.stack([uv[0], uv[0]]), 0)
    ridge((-4.86, RIDGE_Y, RIDGE_Z + .02), (4.46, RIDGE_Y, RIDGE_Z + .02), .095, 10)
    for xe, xr in ((XL, -4.8), (XR, 4.4)):
        for y in (EAVE_Y - .06, 2 * RIDGE_Y - EAVE_Y + .06): ridge((xe + .02 * np.sign(xr), y, 2.83), (xr, RIDGE_Y, RIDGE_Z + .02), .080, 5)
    for x in (-4.84, 4.44): b.blob((x, RIDGE_Y, RIDGE_Z + .06), (.17, .14, .11), 3, .10)
    b.warp(lambda v: v + np.stack([v[:, 0] * 0, v[:, 0] * 0, sagz(v[:, 0], v[:, 1])], 1)); b.obj('house_ridge', [rf]); b = B(73)      # 못: 큰 머리와 고무 와셔
    for x in np.arange(-7.02, 6.7, .26):
        for s in (.20, .98, 1.78, 2.6, 3.42):
            X = round((x + r.normal() * .004) / pw) * pw
            if s < hip(np.array(X)) - .06 and r.random() > .1: p = rp(X + wx(X, min(int(s / 1.67), 2)), s + r.normal() * .012, A + .008); n = np.array([0, -ST, CT]); b.cyl(p, p + n * .003, .013, None, 8, mat=1, cap=True); b.cyl(p + n * .003, p + n * .0075, .008, .005, 8)
    b.obj('house_nails', [m_iron(), m_rubber('house_wash', (.03, .028, .026), .7)])
# ================================================================ 10 처마 밑
def eave():
    rw = W('house_raft', 'rough_wood', 90, .6, (.86, .64, .45), 1.05, .62, 1.05, (.55, .95), .0026, sun=.30, var=.30, spec=.15, plum=.88); en = bpy.data.materials['house_end']; b = B(81); r = b.r; x = -6.98; X = []
    while x < 6.62: X.append(x); x += r.uniform(.33, .42)
    for x in X:
        R = r.uniform(.043, .061); y1 = (.12 if x < -3.36 else 1.22); 
        if x < -6.4 or x > 6.0: y1 = -.95 + (abs(x + .2) - 0) * 0 + .95
        y = np.linspace(EAVE_Y + .01 + r.normal() * .022, y1, 22); z = raft_z(y) - .052 + R; q = r.random() * 40; P = np.stack([x + (y - .1) * r.normal() * .025 + .024 * 2 * fbm(np.stack([y * 1.2 + q, y * 0], 1), 2, 6), y, z + .012 * 2 * fbm(np.stack([y * 1.3 + q, y * 0 + 5], 1), 2, 7) * sm(y, -.8, -.2)], 1); log(b, P, R * (1 + .22 * (y - EAVE_Y) / 2.1 + .10 * fbm(np.stack([y * 4 + q, y * 0], 1), 2, 9)), 16, 0, 1, .10)
    for sx, xe in ((-1, -7.08), (1, 6.68)): P = np.linspace((xe, EAVE_Y - .03, EAVE_Z + .07), (xe - sx * .95, .35, EAVE_Z + .07 + 1.33 * SL), 10); timber(b, P[0], P[-1], .12, .13, .08, .012, .006, 2, 0, 1)
    b.obj('house_rafters', [rw, en]); b = B(82); x = np.arange(-7.02, 6.62, .015); rr = np.random.default_rng(822); XC = np.array(X)      # 흙은 처마 끝 13~15cm 안쪽에서 부서진 채 끝난다
    ye = -.800 + .013 * 2 * fbm(np.stack([x * 5.5, x * 0], 1), 3, 31) + .008 * 2 * fbm(np.stack([x * 34., x * 0], 1), 3, 32)
    for cx, w, dp in ((-5.9, .10, .05), (-2.62, .07, .045), (-1.72, .11, .035), (-.52, .06, .06), (.95, .12, .05), (2.35, .07, .04), (4.6, .13, .06)): ye += dp * np.exp(-np.abs((x - cx) / w) ** 3)      # 떨어져 나간 자리
    def zb(XX, YY): d = np.min(np.abs(XX[..., None] - XC), -1); return raft_z(YY) + .022 - .016 * sm(d, .03, .17) + .008 * 2 * fbm(np.stack([XX * 5, YY * 5], -1), 3, 3)
    for a, y1, nr in ((x < -3.36 + .015, .15, 20), (x > -3.36 - .015, 1.10, 36)):
        xa, e = x[a], ye[a]; q = np.linspace(0, 1, nr)[:, None] ** 1.7; YY = e + (y1 - e) * q; XX = np.broadcast_to(xa, YY.shape); D = YY - e; Z = zb(XX, YY) + .014 * (1 - sm(D, .0, .028)) + .0035 * 2 * fbm(np.stack([XX * 45, YY * 45], 2), 3, 9) * (1 - sm(D, .03, .10)); b.grid(np.stack([XX, YY, Z], 2), np.stack([XX, YY], 2), 0, flip=True, edge=1 - sm(D, .004, .055))
        v = np.linspace(0, 1, 7)[:, None]; hh = .082 + .016 * 2 * fbm(np.stack([xa * 16, xa * 0], 1), 3, 12); XX = np.broadcast_to(xa, (7, len(xa))); ZZ = Z[0] + hh * v; YY = e + .020 * np.sin(v * 2.4) + .010 * 2 * fbm(np.stack([XX * 28, ZZ * 40], 2), 3, 14) * (v > 0); b.grid(np.stack([XX, YY, ZZ], 2), np.stack([XX, ZZ], 2), 0, edge=1.)
    b.obj('house_angto', [m_lime()]); b = B(822)      # 산자: 서까래에 가로로 엮은 잔가지, 흙 끝에 삐져나온 짚
    for y0, dz in ((-.822, .026), (-.850, .031), (-.790, .024)):
        xx = -6.9 + rr.random() * .5
        while xx < 6.3:
            L = rr.uniform(.55, 1.5); t = np.linspace(0, 1, 14); q = rr.random() * 90; rad = rr.uniform(.0040, .0090); yy = y0 + rr.normal() * .010 + (t - .5) * rr.normal() * .022 + .016 * 2 * fbm(np.stack([t * 2.4 + q, t * 0], 1), 2, 41); b.tube(np.stack([xx + L * t, yy, raft_z(yy) + dz + .011 * 2 * fbm(np.stack([t * 3. + q, t * 0 + 4], 1), 2, 42)], 1), rad * (1.12 - .3 * t), 7, 0, wob=.10); xx += L + (rr.uniform(-.12, .10) if rr.random() < .7 else rr.uniform(.15, .6))
    for _ in range(210):
        q = int(rr.integers(0, len(x))); L = rr.uniform(.018, .060); a = rr.normal() * .55; z0 = float(zb(x[q:q + 1], ye[q:q + 1])[0]) + rr.uniform(.004, .05); P = np.array([(x[q], ye[q] + .015, z0), (x[q] + math.sin(a) * L * .5, ye[q] - math.cos(a) * L * .5, z0 + rr.normal() * .004), (x[q] + math.sin(a) * L, ye[q] - math.cos(a) * L, z0 - rr.uniform(-.002, .016))]); b.tube(P, rr.uniform(.0008, .0017), 4, 1, cap=False)
    b.obj('house_sanja', [M.plain('house_sanjam', (.085, .058, .036), .9, var=.5, spots=.35, bump=.0012, spec=.12), M.plain('house_jip', (.21, .155, .085), .85, var=.5, spots=.3, spec=.15)]); b = B(83)
    for i, (a, c) in enumerate(((-7.1, -4.3), (-4.3, -1.1), (-1.1, 2.4), (2.4, 4.9), (4.9, 6.7))): timber(b, (a, EAVE_Y + .045, 2.796), (c, EAVE_Y + .045, 2.796 + r.normal() * .003), .044, .060, .05, .007, .006, 3, 0, 1, side=(0, math.pi, math.pi * 1.5), cd=.010)      # 평고대: 서까래 끝 위에 얹혀 슬레이트를 받침
    b.obj('house_pyeong', [bpy.data.materials['house_beam'], en])
    # 함석 물받이: 동쪽만(서쪽은 슬레이트 골 단면이 그대로 보인다), 선홈통
    tn = m_tin(); b = B(84); x = np.linspace(1.42, 6.78, 60); a = np.linspace(-.05 * math.pi, 1.05 * math.pi, 11); R = .047; sag = .010 * np.sin((x - 1.42) * 2.9) - (x - 1.42) * .004 + .012 * 2 * fbm(x[:, None] * 1.3, 2, 4); yc, zc = -1.112, 2.800
    for o, fl in ((0, False), (.0015, True)): V = np.stack(np.broadcast_arrays(x[:, None], yc + (R - o) * np.cos(a)[None], (zc + sag)[:, None] - (R - o) * np.sin(a)[None]), 2); b.grid(V, None, 0, rnd=.3, flip=fl)
    for sgn in (0, -1): b.tube(np.stack([x, np.full_like(x, yc + R * math.cos(a[sgn])), zc + sag - R * math.sin(a[sgn])], 1), .004, 6)
    for q in np.arange(1.7, 6.8, .72): k = np.interp(q, x, sag); t = np.linspace(-.05 * math.pi, 1.0 * math.pi, 9); b.tube(np.concatenate([np.stack([t * 0 + q, yc + (R + .003) * np.cos(t), zc + k - (R + .003) * np.sin(t)], 1)[::-1], [(q, yc + R + .05, zc + k + .03)]]) if False else np.stack([t * 0 + q, yc + (R + .003) * np.cos(t), zc + k - (R + .003) * np.sin(t)], 1), .0035, 5); b.tube([(q, yc + R + .002, zc + k), (q, yc + .10, zc + k + .02), (q, yc + .186, zc + k + .012)], .0035, 5)
    for q in (3.2, 5.05): k = np.interp(q, x, sag); t = np.linspace(-.05 * math.pi, 1.05 * math.pi, 11); V = np.stack(np.broadcast_arrays(np.array([q - .02, q + .02])[:, None], yc + (R + .002) * np.cos(t)[None], zc + k - (R + .002) * np.sin(t)[None]), 2); b.grid(V, None, 0)
    e = np.interp(6.70, x, sag) + zc - R; b.tube([(6.70, yc, e + .01), (6.70, yc, e - .07), (6.60, -.92, e - .20), (6.12, -.18, e - .38), (6.04, -.05, e - .48), (6.04, -.05, 1.2), (6.05, -.05, .42), (6.10, -.14, .345)], .030, 12, cap=False)
    for z in (1.0, 1.95): b.box((6.04, -.02, z), (.075, .075, .018), bev=.002)
    b.obj('house_gutter', [tn])
# ================================================================ 11 요즘 것
def modern():
    bk, wh, gy = m_rubber('house_wire', (.018, .018, .018)), M.plastic('house_ivory', (.26, .235, .165), .12, .5), M.plain('house_box', (.36, .37, .35), .5, spots=.25, dus=.3); ce = M.plain('house_porc', (.62, .60, .55), .25, coat=.4); b = B(91); x, y, z = WIRE_IN
    for i, dx in enumerate((-.07, .07)): b.lathe([(.008, -.05), (.022, -.045), (.026, -.02), (.014, -.008), (.024, .008), (.020, .030), (.010, .036), (0, .037)], (x + dx, y - .03, z), 20, 1); b.cyl((x + dx, y - .03, z - .10), (x + dx, y - .03, z - .045), .005, None, 8, mat=2)
    b.box((x, y - .025, z - .10), (.30, .05, .05), bev=.004, mat=2); mt = (5.63, 1.0, 1.86)
    for i, dx in enumerate((-.07, .07)): cable(b, [(x + dx, y - .03, z + .02), (x + .05 + dx * .3, y + .10, 2.70), (x + .12, -.02, 2.585 + i * .012), (mt[0] - .02 + i * .02, .5, 2.63), (mt[0] - .02 + i * .02, 1.0, 2.52), (mt[0] - .02 + i * .02, 1.0, mt[2] + .10)], .0042, 0, sag=(.05, .02, .02, .0, .0))
    b.box((mt[0], 1.015, mt[2]), (.17, .05, .26), bev=.006, mat=3); b.lathe([(.066, 0), (.066, .055), (.055, .072), (0, .076)], (0, 0, 0), 28, 4) if False else None
    with b.at((mt[0], .990, mt[2] + .03), rx=90): b.lathe([(.068, 0), (.066, .050), (.054, .066), (0, .070)], (0, 0, 0), 32, 4)
    with b.at((mt[0], .985, mt[2] + .03), rx=90): b.lathe([(.055, .001), (.055, .030), (0, .031)], (0, 0, 0), 24, 1)
    b.box((mt[0] - .175, 1.02, mt[2] - .02), (.11, .045, .16), bev=.008, mat=1); cable(b, [(mt[0] - .03, 1.0, mt[2] - .13), (mt[0] - .06, .99, mt[2] - .24), (mt[0] - .16, .99, mt[2] - .22), (mt[0] - .175, 1.0, mt[2] - .10)], .0042, 0)
    # 계량기에서 처마 도리를 따라 부엌 두꺼비집까지. 군데군데 애자, 처짐이 다 다르다
    P = [(mt[0] - .175, 1.0, mt[2] + .06), (mt[0] - .18, 1.0, 2.53)] + [(q, .985, 2.545 + .012 * math.sin(q * 7)) for q in (4.9, 4.3, 3.2)] + [(3.08, .985, 2.55), (3.05, .10, 2.60)] + [(q, -.078, 2.655 + .010 * math.sin(q * 5)) for q in (2.75, 1.9, 1.0, .42)] + [(q, -.080, 2.645 + .012 * math.sin(q * 6)) for q in (.1, -.75, -1.7, -2.6, -3.18)] + [(-3.40, -.055, 2.60), (-3.52, -.028, 2.30), (-3.53, -.026, 1.98)]; r = b.r
    for o, k in ((0, 0), (.013, 0)): cable(b, [np.array(p) + (0, -o * .3, o) for p in P], .0034, k, sag=[r.uniform(.003, .022) for _ in P[1:]])
    for q in P[2:-3:1]: b.cyl((q[0], q[1] + .02, q[2] - .004), (q[0], q[1] - .012, q[2] - .004), .010, .008, 12, mat=1)
    b.box((-3.53, -.028, 1.87), (.150, .062, .205), bev=.010, mat=1); b.box((-3.53, -.062, 1.86), (.075, .012, .10), bev=.004, mat=5); b.box((-3.515, -.070, 1.875), (.018, .016, .032), bev=.003, mat=0); cable(b, [(-3.53, -.026, 1.77), (-3.52, -.030, 1.45), (-3.50, -.022, 1.05), (-3.47, -.02, .74)], .0040, 0); b.box((-3.47, -.022, .70), (.075, .035, .115), bev=.006, mat=1)
    # 처마 밑 LED 등과 줄 스위치
    b.box((1.22, .78, raft_z(.78) - .115), (.34, .13, .022), bev=.004, mat=2); L = (1.22, .78, raft_z(.78) - .15); b.box(L, (.36, .15, .045), bev=.018, mat=6); cable(b, [(L[0] + .15, L[1] + .02, L[2] + .02), (L[0] + .30, .92, L[2] + .03), (1.8, 1.0, 2.75), (1.8, .99, 2.555)], .0032, 1, sag=(.03, .02, 0)); sx = .10; cable(b, [(sx, .985, 2.555), (sx, .982, 2.24)], .0032, 1); b.box((sx, .990, 2.19), (.045, .030, .085), bev=.008, mat=1); cable(b, [(sx, .972, 2.15), (sx + .002, .970, 1.85), (sx - .002, .972, 1.66)], .0011, 1); b.blob((sx - .002, .972, 1.65), (.006, .006, .009), 2, .05, mat=1)
    # 인터넷 선: 처마 끝 → 창방 바깥 면 → 기둥(x .3) 안쪽 → 툇보 옆면 → 벽 구멍. 못으로 눌러 고정, 허공에 뜨는 곳 없음
    q = [(x - .3, y - .035, z - .13), (x - .31, y - .01, z - .235), (4.86, -.075, 2.705)] + [(k, -.075, 2.700 + .007 * math.sin(k * 5)) for k in (4.45, 4.02, 3.60, 3.22)] + [(3.195, -.094, 2.70), (3.005, -.094, 2.70), (2.97, -.075, 2.70)] + [(k, -.075, 2.698 + .007 * math.sin(k * 5)) for k in (2.55, 2.12, 1.70, 1.28, .86)] + [(.43, -.074, 2.690), (.425, -.066, 2.640), (.425, -.040, 2.626), (.420, .045, 2.626), (.395, .082, 2.645), (.369, .110, 2.690), (.368, .51, 2.694), (.368, .93, 2.688), (.385, 1.000, 2.655), (.432, 1.007, 2.605), (.440, 1.007, 2.530), (.440, 1.030, 2.46), (.441, 1.030, 2.26), (.440, .992, 2.10)]
    cable(b, q, .0028, 7, sag=[0, .035, .004] + [.005] * 3 + [0] * 3 + [.004, .006, .003, .007, .004, .004] + [0] * 5 + [.004, .006] + [0] * 7)
    for k, (cx, cy, cz) in enumerate(q):
        if k in (2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15): b.box((cx, cy + .001, cz), (.007, .009, .012), bev=.002, mat=1); b.cyl((cx, cy - .003, cz + .007), (cx, cy + .012, cz + .007), .0022, None, 6, mat=1)
        if k in (20, 21, 22): b.box((cx - .001, cy, cz), (.009, .007, .012), bev=.002, mat=1); b.cyl((cx + .004, cy, cz + .007), (cx - .012, cy, cz + .007), .0022, None, 6, mat=1)
    a = np.linspace(0, 6 * np.pi, 60); b.tube(np.stack([.46 + .055 * np.cos(a) + .004 * np.sin(a * .7), .978 + a * .0006, 2.03 + .062 * np.sin(a)], 1), .0028, 5, 7); b.box((.44, .99, 1.93), (.09, .03, .11), bev=.006, mat=1)
    b.obj('house_elec', [bk, ce, bpy.data.materials['house_beam'], gy, M.glass('house_mglass', .25), M.plain('house_red', (.045, .020, .016), .5), M.plain('house_led', (.36, .36, .33), .35, coat=.2), m_rubber('house_wire2', (.09, .085, .075))])
    # 접시 안테나
    b = B(92); st = M.metal('house_steel', (.50, .50, .49), .4); ds = M.plain('house_dish', (.38, .38, .36), .45, spots=.25, grim=(2.9, 3.3, (.2, .13, .08), .4), dus=.2); px, py = 3.42, EAVE_Y - .03; b.cyl((px, py, 2.70), (px, py, 3.30), .016, None, 12, mat=1); b.box((px, py + .03, 2.77), (.05, .06, .09), bev=.004, mat=1); b.tube([(px, py, 3.22), (px + .015, py + .30, 3.02), (px + .02, py + .46, 3.10)], .009, 8, 1)
    with b.at((px - .02, py - .06, 3.33), rx=70, rz=-14): t = np.linspace(0, .27, 9); b.lathe([(q, q * q * .55) for q in t] + [(.275, .042), (.272, .036)], (0, 0, 0), 40, 0); b.lathe([(q, q * q * .55 - .004) for q in t[::-1]], (0, 0, 0), 40, 0); b.tube([(0, -.26, .038), (0, -.17, .20), (0, -.02, .30)], .007, 8, 1); b.cyl((0, -.045, .325), (0, .02, .255), .020, .028, 14, mat=2); b.cyl((0, 0, -.004), (0, 0, -.07), .02, .028, 10, mat=1)
    cable(b, [(px, py - .1, 3.52), (px + .02, py + .02, 3.25), (px + .02, py + .02, 2.80), (px - .2, py + .02, 2.75)], .003, 3, sag=(-.02, 0, .01)); b.obj('house_dish', [ds, st, M.plain('house_lnb', (.45, .44, .40), .5), bk])
    # 기름보일러 연통(스테인리스)
    yeontong()
    # 에어컨 실외기(천 덮개)
    P, F = rbox((0, 0, 0), (.84, .36, .60), 5, 9., 33, .010, .006, .02); w = .020 * 2 * fbm(np.stack([P[:, 0] * 13, P[:, 1] * 13, P[:, 2] * 1.6], 1), 3, 4) * sm(-P[:, 2], -.30, .05); w = np.sign(w) * np.abs(w) ** 1.0 - .012 * np.exp(-((P[:, 2] + .06) / .035) ** 2); P[:, :2] *= (1 + w * 2.2 + .05 * sm(-P[:, 2], .18, .30))[:, None]; b = B(94); b.add(P, F, P[:, [0, 2]] + P[:, [1, 1]], 0.); b.warp(lambda v: np.where(np.arange(3) == 2, np.maximum(v, -.262), v)); g = np.linspace(0, 2 * np.pi, 80); b.tube(np.stack([.437 * np.sign(np.cos(g)) * np.abs(np.cos(g)) ** .3, .195 * np.sign(np.sin(g)) * np.abs(np.sin(g)) ** .3, -.06 + .012 * np.sin(g * 3)], 1), .0045, 6, 1, cap=False); b.box((-.28, 0, -.27), (.06, .30, .05), mat=2); b.box((.28, 0, -.27), (.06, .30, .05), mat=2); b.obj('house_aircon', [M.cloth('house_cover', (.042, .056, .062), weave=.0016, rough=.8, fade=.2, dirty=.8, bump=.0004), M.plain('house_cord', (.10, .16, .28), .8), bpy.data.materials['house_box']], (5.22, -.30, .605), (0, 0, 2))
def yeontong():
    """기름보일러 연통(고침 3): 벽을 둥글게 쪼아 낸 자리를 시멘트로 메우고, 얇은 둥근 받침을 대고, 주름 엘보로 90도 꺾어 올린다. 갓이 처마 그늘 선(z 2.38~2.42) 아래에 오도록 벽 구멍을 z 1.95로"""
    b = B(93); x, z, y0, R = -6.02, 1.95, .002, .050; r = b.r; yb = -.205; RE = .088
    a = np.linspace(0, 2 * np.pi, 73); q = np.linspace(0, 1, 9)[:, None]; ro = (.112 + .020 * 2 * fbm(np.stack([np.cos(a) * 1.6, np.sin(a) * 1.6], 1), 3, 7) + .007 * 2 * fbm(np.stack([np.cos(a) * 7, np.sin(a) * 7], 1), 2, 8)) * (1 + .16 * np.clip(-np.sin(a), 0, 1)); ro[-1] = ro[0]; rr = .049 + (ro[None] - .049) * q; h = .0095 * (1 - q ** 5) * (1 + .35 * 2 * fbm(np.stack([rr * np.cos(a) * 30, rr * np.sin(a) * 30], 2), 3, 9)) - .003 * q ** 9
    b.grid(np.stack([x + rr * np.cos(a), y0 - h, z + rr * np.sin(a)], 2), np.stack([rr * np.cos(a), rr * np.sin(a)], 2), 2, flip=True)                                                       # 덧바른 시멘트
    with b.at((x + .001, y0 - .0085, z - .001), rx=91.5, ry=.8): b.lathe([(.0835, -.001), (.0850, .0008), (.0838, .0024), (.074, .0042), (.060, .0068), (.0535, .0108), (.0512, .0112)], (0, 0, 0), 56, 0)                                                  # 둥근 받침
    for g in (.5, 2.55, 4.7): p = np.array((x + .069 * math.cos(g), y0 - .0135, z + .069 * math.sin(g))); b.cyl(p + (0, .006, 0), p - (0, .0015, 0), .0042, None, 8, mat=3)
    P = [(x, .03, z), (x, -.055, z), (x, yb + RE + .010, z)]; b.tube(P, R, 48, 0, cap=False)
    g = np.linspace(0, np.pi / 2, 85); E = np.stack([0 * g + x, yb + RE - RE * np.sin(g), z + RE - RE * np.cos(g)], 1); rp_ = np.where((g > .10) & (g < 1.47), .5 - .5 * np.cos((g - .10) / 1.37 * 7 * 2 * np.pi), 0.); b.tube(E, R * 1.018 + .0030 * rp_ ** 1.6, 48, 0, cap=False)                    # 주름 엘보
    zt = 2.272; zv = z + RE; b.tube([(x, yb, zv - .012), (x + .001, yb - .001, (zv + zt) / 2), (x + .003, yb - .002, zt)], R, 48, 0, cap=False); b.tube([(x + .003, yb - .002, zt - .055), (x + .003, yb - .002, zt - .008)], R - .0045, 40, 1, cap=False)
    for zz, dr in ((zv + .004, .0035), (zv + .030, .0032), (zt - .006, .0022)): e = np.linspace(-1, 1, 9); b.tube(np.stack([0 * e + x + .001, 0 * e + yb - .0005, zz + .0052 * e], 1), R + dr * np.sqrt(np.clip(1 - e * e, 0, 1)), 48, 0, cap=False)          # 이음 테
    e = np.linspace(-1, 1, 9); b.tube(np.stack([0 * e + x, yb + RE + .012 + .0052 * e, 0 * e + z], 1), R + .0036 * np.sqrt(np.clip(1 - e * e, 0, 1)), 48, 0, cap=False)
    c = np.array((x + .003, yb - .002, zt)); [b.tube([c + (math.cos(k) * R * 1.02, math.sin(k) * R * 1.02, -.030), c + (math.cos(k) * R * 1.03, math.sin(k) * R * 1.03, .002), c + (math.cos(k) * .064, math.sin(k) * .064, .042)], .0028, 6, 0) for k in (.3, 2.4, 4.5)]
    with b.at(tuple(c + (0, 0, .036)), rx=2.5, ry=-3): b.lathe([(.0835, .0005), (.0862, -.001), (.0868, .003), (.0835, .0065), (.045, .030), (.012, .045), (0, .046)], (0, 0, 0), 56, 0); b.lathe([(.083, .001), (.045, .026), (.0, .040)], (0, 0, 0), 40, 0)
    t = T('house_sus2'); p = t.pos(); px, py, pz = t.xyz(p); n, m, f = t.noise(p, 9., 5, .62), t.noise(p, 46., 5, .7), t.noise(t.map(p, (90., 90., 7.)), 1., 4, .6); dn = (t.xyz(t.nrm())[2] * .5 + .5); k = t.mix(n.step(.32, .70), (.27, .268, .26), (.150, .150, .147)); k = t.mul(k, t.gray(f * .35 + .80)); so = t.rng(pz + (n - .5) * .14 + (f - .5) * .12, 2.12, 2.31, 0., 1.) * (m * .8 + .45).clamp(); k = t.mix(so * .80, k, (.050, .042, .034)); du = (dn.step(.45, .95) * .5 + m.step(.52, .70) * .45) * n.step(.25, .6); k = t.mix(du * .55, k, (.150, .130, .102)); ht = t.rng(py + (n - .5) * .05, -.20, .0, 0., 1.) * n.step(.35, .65); k = t.mix(ht * .30, k, (.18, .130, .078)); ru = (m * .7 + f * .5).step(.64, .76) * n.step(.40, .56); k = t.mix(ru * .7, k, (.115, .055, .026))
    mt = t.done(color=k, rough=(.40 + (n - .5) * .22 + so * .25 + du * .30 + ru * .3 + (f - .5) * .12).clamp(), metal=((1. - so * .7) * (1. - du * .8) * (1. - ru) * .82).clamp(), spec=.4, bump=[(t.noise(p, 17., 3, .5), .0012), (m, .00025)])
    b.obj('house_yeontong', [mt, M.plain('house_pipein', (.02, .018, .016), .9), M.pbr('house_molt', 'dirty_concrete', .45, 'world', tint=(.98, .94, .86), val=.95, spots=.3, bump=.004), bpy.data.materials['house_iron']], angle=62)
def needles():
    """처마 끝 골과 겹친 자리에 쌓인 솔잎, 처마 끝 이끼 덩이"""
    r = np.random.default_rng(710); ob = []; ms = M.plain('house_solip', (.135, .080, .042), .85, var=.4, spots=.3)
    for i in range(4):
        b = B(711 + i)
        for _ in range(16): a = r.normal() * .9 + 1.57; L = r.uniform(.05, .085); c0 = r.normal(size=2) * (.012, .040); d = np.array([math.cos(a), math.sin(a)]) * L / 2; z = .003 + r.random() * .012; b.tube([(c0[0] - d[0], c0[1] - d[1], z), (c0[0] + r.normal() * .004, c0[1], z + .004), (c0[0] + d[0], c0[1] + d[1], z * .6)], .0011, 3, cap=False)
        ob.append(b.obj(f'house_needle{i}', [ms]))
    P, Q, S = [], [], []
    def at(x, s, h=-.012): j = min(max(int(s / 1.67), 0), 2); x = (np.floor(x / .13) + .5) * .13; return rp(x + wx(x, j) + r.normal() * .008, s, h)
    for _ in range(190):
        q = r.random(); s = .10 + abs(r.normal()) * .22 if q < .55 else (1.67 + r.uniform(.17, .42) if q < .75 else (3.34 + r.uniform(.12, .3) if q < .85 else r.uniform(.2, 3.5))); x = r.uniform(-6.7, 6.3); s = min(s, 3.6); (min(x + 7.05, 6.65 - x) * 1.6 > s) and (P.append(at(x, s)), Q.append((math.degrees(TH) + r.normal() * 5, r.normal() * 8, r.normal() * 14)), S.append(r.uniform(.6, 1.15)))
    C.scatter('house_needles', ob, P, Q, S, seed=5); t = T('house_moss'); p = t.pos(); n, m = t.noise(p, 30., 5, .7), t.noise(p, 220., 4, .7); c = t.mix(n.step(.35, .65), (.028, .031, .013), (.082, .086, .036)); c = t.mix(m.step(.58, .7) * .6, c, (.13, .12, .07)); mm = t.done(color=c, rough=.97, bump=[(m, .004), (n, .008)], spec=.05); b = B(716)
    for cx, w, k in ((-6.35, .5, 20), (-4.6, .35, 9), (-2.4, .3, 6), (.9, .5, 9), (3.1, .3, 6), (5.6, .6, 16)):
        for _ in range(k): x = cx + r.normal() * w; s = .025 + abs(r.normal()) * .075; q = r.uniform(.010, .030); -6.9 < x < 6.5 and b.blob(at(x, s, -.018), (q * 1.1, q * 1.7, q * .55), 2, .30, 2.6)
    b.obj('house_moss', [mm])
def litter():
    """지붕 골·물받이·기단 구석에 낀 마른 감잎과 솔잎"""
    r = np.random.default_rng(19); ob = []
    for i in range(5):
        u = np.linspace(-1, 1, 11); v = np.linspace(0, 1, 17); U, V = np.meshgrid(u, v); w = .027 * np.interp(V, (0, .05, .15, .30, .45, .60, .75, .87, .95, 1.), (.02, .36, .74, .97, 1., .88, .62, .33, .12, .0)) * (1 + .10 * fbm(np.stack([V * 9, U * 0 + i], 2), 2, 60 + i)); cu = r.uniform(.5, 1.35); sk = r.normal() * .010; lz = .030 * cu * (V - .38) ** 2 * (1.6 + .8 * np.sign(V - .38)) + .0; z = .42 * cu * np.abs(U) * w * (1 - .35 * np.abs(U)) + .013 * cu * np.abs(U) ** 3 * np.sin(V * 7 + i * 2 + np.sign(U)) + lz + .003 * 2 * fbm(np.stack([U * 2, V * 4], 2), 2, i); b = B(200 + i); b.grid(np.stack([U * w * (1 - .20 * cu * np.abs(U)) + sk * V ** 2, (V - .5) * .096, z], 2), np.stack([U * w, V * .09], 2), 0); b.tube([(0, -.047, lz[0, 0] + .0005), (.002, -.054, lz[0, 0] + .002), (.004 + sk, -.064, lz[0, 0] + .007)], .0011, 5); ob.append(b.obj(f'house_leaf{i}', [bpy.data.materials.get('house_leafm') or leafm()]))
    P, Q, S = [], [], []
    for _ in range(80): x = r.uniform(-6.8, 6.4); s = 3.6 * r.random() ** 2.2 + .03; x = (np.floor(x / .13) + .5) * .13 + r.normal() * .012; P.append(rp(x, s, -.004)); Q.append((math.degrees(TH) + r.normal() * 14, r.normal() * 16, r.normal() * 40)); S.append(r.uniform(.55, 1.))
    for _ in range(46): x = r.uniform(-3.2, 5.8); y = r.choice([r.uniform(-.74, -.3), r.uniform(.1, .95)], p=[.45, .55]); (abs(x + 1.2) < .75 and y < .2) or (P.append((x, y, .312)), Q.append((r.normal() * 14, r.normal() * 14, r.uniform(0, 360))), S.append(r.uniform(.6, 1.05)))
    for _ in range(26): P.append((r.uniform(1.5, 6.7), -1.112 + r.normal() * .012, 2.782)); Q.append((r.normal() * 40, r.normal() * 40, r.uniform(0, 360))); S.append(r.uniform(.6, .9))
    C.scatter('house_leaves', ob, P, Q, S, seed=2); ob = []; ms = M.plain('house_grit', (.20, .16, .115), .9, var=.55, spots=.3); sw = M.plain('house_straw', (.24, .175, .095), .8, spots=.4)      # 돌 둘레·벽 밑·구석의 흙부스러기, 지푸라기
    for i in range(4): b = B(210 + i); b.blob((0, 0, .0006), (.0036, .0030, .0022), 1, .25, 2.); ob.append(b.obj(f'house_crumb{i}', [ms]))
    for i in range(3): b = B(214 + i); L = .014 + .010 * i; b.tube([(-L, 0, .0015), (0, .0015 * i, .0022), (L, 0, .0015)], .0007, 4); ob.append(b.obj(f'house_straw{i}', [sw]))
    P, S, K = [], [], []
    def put(x, y): P.append((x, y, .3015 - .012 * float(sm(-y, .45, .80)))); a = r.random() < .16; K.append(int(r.integers(4, 7)) if a else int(r.integers(0, 4))); S.append(r.uniform(.7, 1.3) if a else .30 + 1.25 * r.random() ** 4)
    for cx, cy, hx, hy, n in [(-1.2, -.28, .47, .18, 260), (-2.12, -.36, .20, .13, 130)] + [(k, 0, .16, .15, 60) for k in COLS[1:]]:
        for _ in range(n): a = r.uniform(0, 2 * math.pi); d = abs(r.normal()) * .045; ux, uy = math.cos(a), math.sin(a); m = 1 / max(abs(ux), abs(uy)); put(cx + ux * m * hx + ux * d, cy + uy * m * hy + uy * d)
    for _ in range(520): put(r.uniform(-3.3, 5.8), 1.02 - abs(r.normal()) * .12)
    for _ in range(420): put(r.uniform(-3.3, 5.8), r.uniform(-.74, .9))
    C.scatter('house_crumbs', ob, P, None, S, K, seed=3)
def leafm(): t = T('house_leafm'); u = t.uv(); r = t.orand(); n = t.noise(u, 90., 5, .6); c = t.mix(r, (.20, .075, .028), (.13, .085, .050)); c = t.mix(n.step(.45, .7) * .7, c, (.060, .034, .020)); a_, v_, _ = t.xyz(u); a_ = t.math('ABSOLUTE', a_); sv = t.math('SINE', (v_ - a_ * .75) * 6.283 / .0125).step(.86, .97) * a_.step(.022, .014); mv = a_.step(.0014, .0006); ve = (mv + sv * .55).clamp(); c = t.mix(ve * .75, c, (.27, .165, .085)); c = t.mix(t.noise(u, 260., 3, .7).step(.62, .70) * .6, c, (.030, .018, .012)); return t.end(t.lucent(t.bsdf(color=c, rough=.7, bump=[(n, .0008), (ve, .0009)], spec=.25), c, .25))
# ================================================================ 12 굴뚝과 연기
def chimney():
    x, y, zt = CHIMNEY; bl = M.pbr('house_block', 'dirty_concrete', 1.1, val=.85, spots=.4); b = B(95); z = 0.; i = 0; bh = 2.6; r = np.random.default_rng(951)
    while z < bh - .1:
        for sx in (-.1, .1): b.box((x + (sx if i % 2 else 0), y + (0 if i % 2 else sx), z + .095), ((.195, .395, .185) if i % 2 else (.395, .195, .185)), bev=.006)
        z += .195; i += 1
    b.box((x, y, z / 2), (.36, .36, z)); b.box((x, y, z + .02), (.46, .46, .05), bev=.01); b.lathe([(.15, z + .04), (.125, z + .09), (.085, z + .115)], (x, y, 0), 24, 0); b.obj('house_chimney', [bl])
    # 함석 연통: 지름 16cm, 90cm 마디를 끼워 이음(마디마다 조금씩 어긋남), 삿갓 갓, 받침 철사 두 가닥
    b = B(951); z0 = z + .03; ztop = zt - .165; n = int(round((ztop - z0) / .90)); zz = np.linspace(z0, ztop, n + 1); ax = lambda q: np.array([x + .010 * math.sin(q * 1.3), y + .008 * math.sin(q * 1.7 + 1), q]); R0 = .079
    for a, c in zip(zz, zz[1:]):
        P = np.array([ax(q) for q in np.linspace(a, c + (.0 if c == zz[-1] else .045), 8)]) + np.array([*(r.normal(size=2) * .003), 0]); q = r.random(); b.tube(P, R0 * np.linspace(1.045, .985, 8), 28, 0, cap=False, rnd=q)
        for e in (.012, .045): b.tube([P[0] + (0, 0, e - .006), P[0] + (0, 0, e), P[0] + (0, 0, e + .006)], np.array([1.045, 1.095, 1.045]) * R0, 28, 0, cap=False, rnd=q)
        g = r.uniform(3.6, 5.8); d = np.array([math.cos(g), math.sin(g), 0]) * (R0 * 1.025); b.tube([P[0] + d, P[-1] + d * .96], .0032, 5, 0, cap=False, rnd=q)      # 접어 이은 세로 솔기
    T0 = ax(ztop); b.tube([T0 - (0, 0, .02), T0 - (0, 0, .30)], .073, 20, 1, cap=False); b.tube([T0 - (0, 0, .008), T0, T0 + (0, 0, .004)], (.078, .083, .078), 28, 0, cap=False)
    for g in (.5, 2.6, 4.7): d = np.array([math.cos(g), math.sin(g), 0]); b.tube([T0 + d * .081 - (0, 0, .07), T0 + d * .083, T0 + d * .105 + (0, 0, .085)], .0045, 5, 0)
    H0 = T0 + (.004, -.003, .078); b.lathe([(.152, -.004), (.156, .000), (.150, .006), (.085, .046), (.022, .081), (.012, .087), (0, .088)], H0, 32, 0, wob=lambda a, z: 1 + .018 * np.sin(a * 3 + 1) + .010 * np.sin(a * 7)); b.lathe([(.150, .001), (.02, .074)], H0, 32, 1)
    zb = zt - .47; b.tube([ax(zb) - (0, 0, .012), ax(zb), ax(zb) + (0, 0, .012)], R0 * 1.09, 28, 2, cap=False)
    for tx, ty, tz in ((-6.75, 4.85, 3.12), (-4.1, 3.75, 3.92)): d = C.unit(np.array([tx - x, ty - y, 0])); p0 = ax(zb) + d * R0 * 1.08; t = np.linspace(0, 1, 16)[:, None]; P = p0 + (np.array([tx, ty, tz]) - p0) * t; P[:, 2] -= (4 * .035 * t * (1 - t))[:, 0]; b.tube(P, .0026, 5, 2); a = np.linspace(0, 5 * 2 * math.pi, 40); b.tube(p0 + (P[1] - P[0]) * np.linspace(0, .7, 40)[:, None] + np.stack([np.cos(a), np.sin(a), a * 0], 1) * .005, .002, 4, 2)
    t = T('house_yt'); p = t.pos(); px, py, pz = t.xyz(p); n1, m, k = t.noise(p, 5.5, 6, .68), t.noise(p, 46., 5, .7), t.noise(t.map(p, (34., 34., 2.2)), 1., 5, .65); v = t.attr('rnd'); c = t.mix(v, (.088, .088, .085), (.135, .136, .132)); c = t.mul(c, t.gray(t.voro(p, 52., out=1) * .0 + m * .5 + .72)); so = t.rng(pz + (k - .5) * .70 + (n1 - .5) * .25, zt - .55, zt - .22, .25, 1.); c = t.mix(so * .88, c, t.mul(t.gray(m * .8 + k * .6 + .3), (.0125, .0108, .0092))); jz = t.math('FRACT', (pz - z0) / ((ztop - z0) / n)); ru = ((k * 1.1 + n1 * .5) * t.rng(jz, 0., .5, 1., .45)).step(.52, .74); c = t.mix(ru * .75, c, t.mix(m, (.060, .026, .013), (.150, .068, .030))); R_ = (.50 + (m - .5) * .3 + ru * .3 + so * .28); yt = t.done(color=c, rough=R_.clamp(), bump=[(n1, .003), (m + ru * .6, .0008)], metal=((1. - ru) * (1. - so) * .55).clamp(), spec=.3)
    b.obj('house_yeontong2', [yt, M.plain('house_sootin', (.012, .011, .010), .95, spec=.05), M.plain('house_cheolsa', (.075, .055, .042), .6, spots=.4, metal=.4)])
    # 연기: 카메라 쪽(남)을 보는 비치는 띠 셋. 무늬가 위로 흐르고(노드 값 키) 그림자는 만들지 않는다
    for i in range(3):
        n = 60; t = np.linspace(0, 1, n); cx = x - .02 - 2.9 * t ** 1.42 - .10 * i * t + .12 * np.sin(t * 7.5 + i * 2.1) * t ** .8; cy = y + .9 * t ** 1.4 + .06 * i - .06; cz = zt - .125 + 2.5 * t ** .80 + .10 * np.sin(t * 9 + i) * t; w = .095 + .66 * t ** .95; u = np.linspace(-1, 1, 9); V = np.stack(np.broadcast_arrays(cx[:, None] + w[:, None] * u[None], cy[:, None] + .0 * u[None], cz[:, None]), 2); b = B(96 + i); b.grid(V, np.stack(np.broadcast_arrays(u[None] * .5 + .5, t[:, None]), 2), 0, rnd=.5); g = T(f'house_smoke{i}'); U = g.uv(); a, v, _ = g.xyz(U); mp = g.map(g.pos(), 1.); nd = mp.s.node; so = nd.inputs['Location']
        for f in (900, 1200): so.default_value = ((f - 900) / 30 * .22 + 3.1 * i, i * 5.3 - (f - 900) / 30 * .10, -(f - 900) / 30 * .62); so.keyframe_insert('default_value', frame=f)
        for ac in g.g.animation_data.action.layers[0].strips[0].channelbags[0].fcurves if hasattr(g.g.animation_data.action, 'layers') else g.g.animation_data.action.fcurves:
            ac.extrapolation = 'LINEAR'
            for kp in ac.keyframe_points: kp.interpolation = 'LINEAR'
        q = g.noise(mp, 1.35 + .3 * i, 4, .50, .35); e = (a - .5) * 2.; ed = 1. - (e * e * 1.1 + (.5 - q) * 2.6).step(-.15, .95); al = ed * q.step(.24, .84) * g.rng(v, .0, .05, 0., 1.) * g.rng(v, .30, 1., 1., 0.) * g.rng(v, .0, .35, .55, 1.) * (.070 - .012 * i); sh = g.n('ShaderNodeAddShader', {0: g.n('ShaderNodeBsdfDiffuse', {0: (.72, .74, .78)}), 1: g.n('ShaderNodeBsdfTranslucent', {0: (.22, .23, .25)})}); mt = g.end(g.n('ShaderNodeMixShader', {0: al, 1: g.n('ShaderNodeBsdfTransparent', {0: (1, 1, 1)}), 2: sh})); o = b.obj(f'house_smoke{i}', [mt]); o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
def flutter():
    """바람: 문풍지가 두세 초에 한 번 파르르 떨고, 문고리 헝겊이 살짝 흔들린다(1~330프레임, 방 안에서 보이는 동안)"""
    x0, x1, z0, z1 = DOOR; f = np.arange(1, 334, 2); t = f / FPS; gust = sum(a * np.exp(-((t - c) / w) ** 2) for c, w, a in ((.9, .45, .8), (3.4, .5, .6), (6.3, .55, .7), (8.6, .5, 1.), (10.4, .4, .6)))
    def key(o, K):
        o.shape_key_add(name='b'); co = C.verts(o)
        for n, (D, v) in enumerate(K):
            k = o.shape_key_add(name=f'k{n}'); k.data.foreach_set('co', (co + D).astype('f4').ravel()); k.slider_min = -2.; k.slider_max = 2.
            for a, q in zip(f, v): k.value = float(q); k.keyframe_insert('value', frame=float(a))
    o = bpy.data.objects['house_punji']; v = C.verts(o); L, R_, U = np.clip((v[:, 0] - x0) / .026, 0, 1.2), np.clip((x1 - v[:, 0]) / .028, 0, 1.2), np.clip((z1 - v[:, 2]) / .026, 0, 1.2); w = np.minimum(np.minimum(L, R_), U) ** 1.4; s = v[:, 2] + v[:, 0] * .8; K = []
    for ph, fr, k in ((0., 6.3, 9.), (1.7, 8.1, 14.)): K.append((np.stack([w * 0, w * .0075 * np.sin(s * k + ph), w * 0], 1), gust * np.sin(t * fr * 6.283 + ph) + .10 * np.sin(t * 2.1 + ph)))
    key(o, K); o = bpy.data.objects['house_kkeun']; v = C.verts(o); w = np.clip((v[:, 2].max() - .012 - v[:, 2]) / .11, 0, 1) ** 1.3; key(o, [(np.stack([w * .016, w * .004, w * .002], 1), gust * .7 * np.sin(t * 1.35 * 6.283) + .12 * np.sin(t * 2.7)), (np.stack([w * .002, w * .010, w * 0], 1), gust * .6 + .1 * np.sin(t * 1.9 + 1))])
# ================================================================
def build():
    n0 = set(bpy.data.objects)
    for f in (gidan, foot, frame, boards, bwalls, door, mbang, jageun, ipchun, kdoor, roof, eave, modern, litter, needles, chimney, flutter):
        try: f()
        except Exception: print(f'Error house.{f.__name__}\n' + ''.join(traceback.format_exc().splitlines(True)[-5:]), flush=True)
    print('house 삼각형 %d' % sum(sum(len(p.vertices) - 2 for p in o.data.polygons) if len(o.data.polygons) < 10 else int(np.sum(np.array([0]) + (len(o.data.loops) - 2 * len(o.data.polygons)))) for o in bpy.data.objects if o not in n0 and o.type == 'MESH'), flush=True)
