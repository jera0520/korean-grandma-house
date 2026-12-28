"""mod_jang.py — 장독대: 강돌 단, 옹기 열일곱, 뚜껑들, 뚜껑 열린 간장독, 소쿠리·정화수·바가지·행주, 담 밑 국화. 1.5~2.5m 앞에서 4초 보인다."""
import math, os, numpy as np, bpy
from lib import core as C, mats as M
import plan as P
from mod_tree import leaf_geo, leaf_mat, blades, grass_mat, wood_mat
gz = P.ground_z; U = C.unit; A3 = np.array; X0, X1, Y0, Y1, ZT = P.JANG
def curve(P_, n):
    """점을 지나는 부드러운 곡선(캣멀롬)"""
    P_ = np.asarray(P_, float); Q = np.concatenate([[2 * P_[0] - P_[1]], P_, [2 * P_[-1] - P_[-2]]]); o = []; m = len(P_) - 1; k = max(2, n // m)
    for i in range(1, m + 1):
        t = np.linspace(0, 1, k, endpoint=False)[:, None]; a, b, c, d = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(o + [P_[-1:]])
# ================================================================ 재질
def cement_mat():
    """단 윗면: 굵은 모래 시멘트. edge = 독 밑에 물이 고였다 마른 검은 자리"""
    t = M.T('jang_cement'); p = t.pos(); g = lambda n, k, s, r=0., d=False: t.tex(M.ph(n, k), t.map(p, 1. / s, r), d, True); m = t.noise(p, 1.5, 6, .65); n = t.noise(p, 8., 6, .7); c = t.mix(m.step(.42, .60), t.hsv(g('gravel_concrete_02', 'diff', .62), .5, .6, .44), t.hsv(g('dirty_concrete', 'diff', .9, 30.), .5, .8, .42)); h = g('gravel_concrete_02', 'disp', .62, 0., True)
    st_ = (t.noise(p, 3.2, 7, .72, .5)).step(.44, .62); c = t.mix(st_ * .80, c, t.mul(c, (.34, .32, .27))); e = (t.attr('edge') + (n - .5) * .7).step(.30, .75); c = t.mix(e * .72, c, t.mul(c, (.34, .30, .25))); wh = (t.attr('edge') + (n - .5) * .5).step(.16, .26) * (t.attr('edge') + (n - .5) * .5).step(.42, .30); c = t.mix(wh * .10, c, (.42, .40, .36))
    pw = t.n('ShaderNodeVectorMath', {0: p, 1: t.n('ShaderNodeVectorMath', {0: t.noise(p, 5., 5, .7, out=1), 1: (.16, .16, .16)}, operation='MULTIPLY')}, operation='ADD'); cr = t.voro(t.map(pw, (1., 1., .2)), 1.15, 'DISTANCE_TO_EDGE'); ck = cr.step(.0036, .0008) * t.noise(p, 1.1, 2).step(.40, .52); c = t.mix(ck * .75, c, (.050, .042, .030)); c = t.mix(cr.step(.035, .0) * t.noise(p, 1.1, 2).step(.40, .52) * .4, c, t.mul(c, (.5, .5, .4)))
    f = t.noise(p, 120., 4, .7); ms = (t.noise(p, 4.6, 7, .72) + t.attr('edge') * .06 - h * .12 + t.rng(t.xyz(p)[2], .10, .24, .10, 0.)).step(.49, .64); c = t.mix(ms * .78, c, t.mix(f, (.034, .042, .014), (.085, .095, .034))); mv = t.xyz(p)[2]; c = t.mix(t.rng(mv + (n - .5) * .12, .0, .14, .7, 0.), c, (.13, .10, .068)); sl = (t.attr('soil') + (n - .5) * .35 + (f - .5) * .25).step(.38, .60); c = t.mix(sl * .96, c, t.mix(t.noise(p, 34., 5, .7), (.030, .021, .014), (.090, .066, .042))); return t.done(color=c, rough=(n - .5) * .2 + .84 - e * .20, bump=[(h - ck * .7, .0065), (n + ms * f * .6, .0045)], spec=.3)
def onggi_mat(lid=False):
    """옹기. rnd: 독마다 다른 바탕(0 검은 잿물 ~ .5 밤색 ~ 1 붉은 맨흙), edge: 독은 높이 비율 0~1, 뚜껑은 1이면 잿물 없는 윗면. uv: (돌아간 각 0~1, 높이 비율 + 무늬 번호*2)"""
    t = M.T('jang_lid' if lid else 'jang_onggi'); p = t.objco(); w = t.pos(); r = t.attr('rnd'); e = t.attr('edge'); q = t.n('ShaderNodeVectorMath', {0: p, 1: t.vec(r * 31., r * 17., r * 9.)}, operation='ADD'); u, v, _ = t.xyz(t.uv()); nz = t.xyz(t.nrm())[2]
    c = t.ramp(r, (0., (.022, .0155, .012)), (.35, (.030, .0160, .0110)), (.62, (.042, .0190, .0105)), (.85, (.066, .026, .012)), (1., (.090, .037, .018))); hi = t.ramp(r, (0., (.030, .0185, .0125)), (.35, (.046, .0200, .0105)), (.62, (.074, .0280, .0115)), (1., (.135, .056, .026)))
    n = t.noise(t.map(q, (7., 7., 1.5)), 1., 6, .62, .7); n2 = t.noise(q, 2.6, 5, .6); s = t.noise(q, 85., 4, .65); k = t.mix(n.step(.36, .66), c, hi); k = t.mix(n2.step(.55, .75) * .35, k, t.mul(hi, (1.15, 1.25, 1.1))); ol = t.attr('hue'); r2 = t.math('FRACT', r * 7.31 + ol * .37); r3 = t.math('FRACT', r * 13.7 + .21); k = t.mix(ol, k, t.mix(n.step(.34, .68), (.040, .0245, .0095), (.082, .050, .019)))          # hue 1 = 누런 잿물
    flat3 = lambda a, b, c: t.map(q, (a, b, c)); bd = t.noise(flat3(.35, .35, 27.), 1., 4, .6); k = t.mul(k, t.gray(t.rng(bd, .3, .7, .78, 1.18)))          # 물레를 돌리며 훑은 넓은 띠
    dr = t.noise(t.map(q, (24., 24., 1.1)), 1., 4, .55).step(.56, .70) * t.noise(q, 1.9, 3).step(.45, .62); k = t.mix(dr * .30, k, (.088, .050, .020))                     # 잿물이 줄줄 흐른 자리
    ring = t.noise(t.map(q, (.6, .6, 150.)), 1., 3, .6); k = t.mul(k, t.gray(t.rng(ring, .3, .7, .86, 1.12))); sc = t.voro(q, 3.1).step(.17, .10) * t.noise(q, 1.3, 2).step(.5, .6); k = t.mix(sc * .55, k, (.120, .072, .040)); pit = t.voro(q, 120.).step(.14, .05); k = t.mix(pit * .5, k, (.015, .010, .008))
    ru = (ring - .5) * .06 + (n - .5) * .14 + sc * .25 + ol * .06; H = [(n2, .0026), (bd, .0013), (ring, .0007), (t.noise(q, 24., 3, .5), .0010), (s, .00040)]
    if lid:
        top = (e + (t.noise(q, 16., 5, .7) - .5) * .7).step(.42, .62) * r3.step(.04, .16); rr = t.attr('rr'); ph = t.noise(q, 7., 6, .7); cl = t.mix(ph.step(.3, .7), (.088, .038, .020), (.170, .074, .036)); cl = t.mix(t.noise(q, 4., 5, .7).step(.52, .72) * .6, cl, (.052, .033, .024)); k = t.mix(top * .92, k, cl); ru = ru + top * .46
        st = (.60 - rr + (t.noise(q, 9., 6, .72) - .5) * .75).step(.0, .20) * top * r2.step(.10, .45); k = t.mix(st * .80, k, t.mix(ph, (.022, .017, .013), (.050, .037, .027))); eg = st.step(.03, .30) * st.step(.95, .45); k = t.mix(eg * .42, k, (.27, .215, .150)); ru = ru + eg * .1          # 빗물이 고였다 마른 자리와 허연 테
        md = t.noise(q, 11., 7, .74, .6).step(.52, .66) * nz.step(.3, .8) * t.noise(q, 3., 3).step(.35, .6); k = t.mix(md * .50, k, t.mix(s, (.150, .112, .072), (.235, .185, .125))); ru = ru + md * .4; H.append((md * s, .0010))          # 마른 흙물
        du = nz.step(.45, .95) * t.noise(w, 6., 5, .62).step(.30, .70); k = t.mix(du * .24, k, (.25, .220, .175)); ru = ru + du * .30; li = (t.rng(e, .0, .3, 1., 0.)) * t.noise(q, 20., 6, .72).step(.55, .70); k = t.mix(li * .35, k, (.20, .165, .115)); ru = ru + li * .3
    else:
        hl = t.rng(t.noise(flat3(15., 15., 0.), 1., 2, .5), .28, .72, .16, .92, False); run = t.noise(flat3(19., 19., .7), 1., 3, .55, .3).step(.44, .60) * (e - hl).step(-.05, .09) * r2.step(.22, .40); k = t.mix(run * .66, k, t.mul(k, (.42, .38, .36))); ru = ru - run * .06; H.append((run, .0004))          # 잿물이 두껍게 흘러 굳은 줄
        bf = (.105 - e + (t.noise(flat3(10., 10., 0.), 1., 3, .6) - .5) * .20 + (t.noise(q, 40., 4) - .5) * .02).step(-.006, .010) * r3.step(.50, .56); k = t.mix(bf * .85, k, t.mix(n, (.085, .043, .025), (.150, .078, .044))); ru = ru + bf * .5; H.append((bf * -1., .0010))          # 잿물이 안 묻은 밑동
        pt = t.tex(C.OWN + '/jang/pat2.png', t.vec(u, t.attr('pat'), 0.), True); k = t.mix(pt * .74, k, t.mix(n, (.125, .064, .030), (.190, .108, .054))); ru = ru + pt * .22; H.append((pt * -1., .0012))
        du = (nz.step(.05, .95) * .55 + .45) * e.step(.52, .98) * (t.noise(flat3(16., 16., 3.), 1., 5, .62).step(.32, .70) * .6 + t.noise(q, 5., 5, .7).step(.42, .66) * .5); k = t.mix(du * .27, k, (.200, .168, .125)); ru = ru + du * .20
        rn = t.noise(flat3(30., 30., .7), 1., 3, .5).step(.58, .68) * t.rng(e, .05, .9, .4, 1.); k = t.mix(rn * .07, k, (.24, .20, .15)); ru = ru + rn * .10
        sl = t.attr('salt'); sf = (r3.step(.25, .75) * .75 + .20).max(sl); sa = t.rng(e + (n - .5) * .5, .06, .52, 1., 0.) * t.noise(q, 6.5, 7, .74, .5).step(.50, .66) * t.noise(q, 1.6, 3).step(.40, .58); sr = e.step(.78, .93) * t.noise(q, 26., 6, .74).step(.52, .68) * t.noise(q, 4., 3).step(.42, .6); fl = t.noise(flat3(31., 31., .8), 1., 4, .6).step(.54, .68) * t.rng(e + (n2 - .5) * .5, .38, .97, 0., 1.) * t.noise(q, 60., 4, .7).step(.30, .55) * sl; sa = ((sa + sr * .7) * sf + fl * .55).clamp(); k = t.mix(sa * .58, k, t.mix(s, (.36, .335, .29), (.56, .54, .50))); ru = ru + sa * .55; H.append((sa * s, .0012))                                   # 소금꽃
        sp = t.rng(e + (t.noise(q, 14., 5, .7) - .5) * .26, .0, .19, 1., 0.); dt = t.voro(q, 62.).step(.30, .20) * t.voro(q, 62., out=1).step(.45, .55) * t.rng(e + (n2 - .5) * .3, .06, .44, 1., 0.) + t.voro(q, 130.).step(.32, .20) * t.rng(e + (n2 - .5) * .2, .04, .34, .8, 0.); sp = (sp * .85 + dt * .75).clamp(); k = t.mix(sp * .78, k, t.mix(s, (.120, .090, .058), (.175, .135, .090))); ru = ru + sp * .5; H.append((dt, .0006))          # 처맛물에 튄 흙
    return t.done(color=k, rough=(ru + t.rng(r3, 0., 1., .10, .24, False) + t.noise(q, 3.4, 5, .65).step(.45, .72) * .16).clamp().max(.08), bump=H, spec=.50)
def ss_mat(): return M.metal('jang_ss', (.60, .60, .61), .30, .0016, .35)
def basin_mat():
    """오래 쓴 양은 대야: 허옇게 삭은 자리, 눌린 자국, 돌려 닦은 긁힘, 물 흐른 때, 윗면 먼지"""
    t = M.T('jang_basin'); p = t.objco(); w = t.pos(); no = lambda sc, d=5, r=.65, ds=0.: t.noise(p, sc, d, r, ds); nz = t.xyz(t.nrm())[2]; n = no(7., 6, .7, .5); ox = (no(5., 7, .74, .8).step(.42, .60) * .75 + no(24., 6, .75).step(.48, .66) * .45).clamp(); sr = t.noise(t.map(p, (3., 3., 260.)), 1., 4, .7).step(.56, .70) * no(13., 4).step(.35, .60); sx = t.noise(t.map(p, (240., 9., 60.), 34.), 1., 3, .6, .4).step(.62, .72) * no(9., 4).step(.45, .60); dr = t.noise(t.map(p, (42., 42., 2.4)), 1., 5, .65).step(.52, .68) * nz.step(.92, .5)
    k = t.mix(n.step(.3, .7), (.350, .336, .305), (.235, .222, .197)); k = t.mix(ox * .70, k, (.185, .176, .156)); k = t.mix(dr * .60, k, (.105, .090, .068)); k = t.mix((sr + sx).clamp() * .45, k, (.55, .54, .50)); du = nz.step(.6, .98) * no(11., 6, .7).step(.36, .62); k = t.mix(du * .60, k, (.150, .126, .092)); sp = t.voro(p, 46.).step(.16, .08) * no(6., 3).step(.45, .6); k = t.mix(sp * .7, k, (.085, .070, .052))
    return t.done(color=k, metal=(1. - ox * .28 - du * .55 - dr * .30 - sp * .5).clamp(), rough=(.31 + ox * .20 + du * .3 + (n - .5) * .25 + dr * .15 - (sr + sx) * .06).clamp(), bump=[(no(8.5, 2, .4), .0050), (no(21., 3, .5), .0014), (sr + sx, .0003), (no(90., 3), .0002)], spec=.4)
def rubber_mat():
    """볕에 바랜 붉은 고무 대야: 허옇게 뜬 자리, 긁힘, 물 흐른 흙때, 윗면 흙먼지"""
    t = M.T('jang_redm'); p = t.objco(); no = lambda sc, d=5, r=.65, ds=0.: t.noise(p, sc, d, r, ds); x, y, z = t.xyz(p); nz = t.xyz(t.nrm())[2]; n, m, f = no(4.5, 6, .68, .5), no(18., 6, .72), no(120., 4, .7)
    k = t.mix(n.step(.32, .68), (.160, .043, .018), (.095, .024, .011)); k = t.mix((nz.step(-.1, 1.) * .5 + .3) * m.step(.38, .66) * .62, k, (.250, .110, .066)); lo = t.rng(z + (m - .5) * .05, .0, .065, 1., 0.); k = t.mix(lo * .62, k, t.mix(f, (.105, .078, .052), (.170, .130, .088)))
    dr = t.noise(t.map(p, (36., 36., 1.8)), 1., 5, .65).step(.51, .66) * nz.step(.92, .5); k = t.mix(dr * .55, k, (.105, .070, .046)); d2 = t.noise(t.map(p, (55., 55., 2.2), 20.), 1., 4, .6).step(.60, .70) * nz.step(.92, .5); k = t.mix(d2 * .35, k, (.270, .180, .130))
    s1 = t.noise(t.map(p, (7., 210., 40.), 28.), 1., 3, .6, .3).step(.63, .70) * no(8., 4).step(.42, .58); s2 = t.noise(t.map(p, (180., 8., 40.), 11.), 1., 3, .6, .3).step(.64, .71) * no(10., 4).step(.45, .60); sc = (s1 + s2).clamp(); k = t.mix(sc * .60, k, (.300, .165, .115)); du = nz.step(.55, .97) * (no(8., 6, .72).step(.34, .62) * .8 + f.step(.55, .7) * .25); k = t.mix(du.clamp() * .66, k, t.mix(f, (.150, .115, .078), (.240, .195, .140)))
    sp = t.voro(p, 70.).step(.20, .10) * no(5., 3).step(.42, .58); k = t.mix(sp * .65, k, (.085, .062, .042)); return t.done(color=k, rough=(.56 + (n - .5) * .3 + du * .25 + lo * .2 - sc * .05).clamp(), bump=[(m, .0011), (sc * -1., .0005), (f, .0003)], spec=.35)
def glasslid_mat():
    """유리 뚜껑: 안쪽에 맺힌 물방울과 김"""
    t = M.T('jang_glass'); p = t.objco(); d = t.voro(p, 210.); d2 = t.voro(p, 420.); dr = d.step(.55, .1) + d2.step(.5, .1) * .5; m = t.noise(p, 7., 5, .65); b = t.bump(dr * m.step(.35, .55), .0022); fr = t.n('ShaderNodeFresnel', {'IOR': 1.5, 'Normal': b}); g = t.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': .03, 'Normal': b}); a = t.n('ShaderNodeBsdfTransparent', {0: (.80, .87, .84)}); s = t.n('ShaderNodeMixShader', {0: fr * 1.5 + .02, 1: a, 2: g}); return t.end(t.n('ShaderNodeMixShader', {0: m.step(.35, .75) * .30 + .07, 1: s, 2: t.n('ShaderNodeBsdfDiffuse', {0: (.55, .58, .57)})}))
def cloth_net():
    """성긴 나일론 그물: 올 사이로 독 속이 비친다. 볕을 받은 올만 희끗하다"""
    t = M.T('jang_net'); u, v, _ = t.xyz(t.uv()); wa = lambda x: (t.math('SINE', x * 6.283 / .0030) * .5 + .5).step(.82, .97); w = wa(u + t.noise(t.uv(), 60., 2) * .002).max(wa(v + t.noise(t.uv(), 45., 2) * .002)); n = t.noise(t.pos(), 9., 4); fold = 1. - t.math('ABSOLUTE', t.n('ShaderNodeVectorMath', {0: t.nrm(), 1: t.n('ShaderNodeNewGeometry', out='Incoming')}, operation='DOT_PRODUCT', out='Value')); sh = t.bsdf(color=t.mix(n.step(.35, .7), (.24, .25, .23), (.34, .34, .31)), rough=.6, spec=.3)
    return t.end(t.n('ShaderNodeMixShader', {0: (w * .46 + .03 + fold.step(.60, .99) * .30).clamp(), 1: t.n('ShaderNodeBsdfTransparent', {0: (1, 1, 1)}), 2: t.lucent(sh, (.32, .32, .30), .30)}))
# ================================================================ 단
# ================================================================ 둘레돌: 평면으로 깎은 산돌과 강돌을 두세 층으로 끼워 쌓는다
def rock_mat():
    """둘레돌: 돌마다 바탕색(tone)·화강암 알갱이(gran)·이끼(lich)가 다르다. cem 위로 묻은 시멘트, dirt 틈의 흙"""
    t = M.T('jang_rock'); p = t.pos(); r = t.attr('rnd'); q = t.n('ShaderNodeVectorMath', {0: p, 1: t.vec(r * 31.7, r * 17.3, r * 9.1)}, operation='ADD'); z = t.xyz(p)[2]; up = t.xyz(t.nrm())[2]; tone, gr, lc, ce, di, ed = t.attr('tone', 'Color'), t.attr('gran'), t.attr('lich'), t.attr('cem'), t.attr('dirt'), t.attr('edge')
    tx = lambda k, part, s, d=False: t.tex(M.ph(k, part), t.map(q, 1. / s), d, True); n, m, f = t.noise(q, 9., 6, .68), t.noise(q, 48., 5, .7), t.noise(q, 260., 3, .7); h = t.mix(r.step(.45, .55), tx('rock_boulder_dry', 'disp', .50, True), tx('rock_face_03', 'disp', .62, True))
    a = t.hsv(tx('rock_boulder_dry', 'diff', .50), .5, .16, 2.35); b = t.hsv(tx('rock_face_03', 'diff', .62), .5, .42, 4.6); c = t.mul(tone, t.con(t.mix(r.step(.45, .55), a, b), 1.25)); c = t.mul(c, t.ramp(n, (.30, .62), (.52, 1.), (.72, 1.30))); c = t.mul(c, t.ramp(m, (.32, .72), (.66, 1.22)))
    g = t.voro(q, 330., 'F1', 1); gx = t.xyz(g); c = t.mix(gr * gx[0].step(.70, .74) * .75, c, t.mul(c, (1.75, 1.72, 1.66))); c = t.mix(gr * gx[1].step(.80, .83) * .85, c, t.mul(c, (.22, .22, .24))); c = t.mix((1. - gr) * f.step(.60, .72) * .35, c, t.mul(c, (.45, .45, .45)))
    ws = (t.noise(q, 5.5, 5, .7, .4)).step(.55, .70); c = t.mix(ws * .50, c, t.mul(c, (.64, .53, .40)))                       # 쇳물 든 누런 자리
    c = t.mix((ed * .9 + (m - .5) * 1.2).step(.62, .95) * .45, c, t.mul(c, (1.5, 1.47, 1.42)))                                # 닳고 깨진 모서리
    l1 = (t.noise(q, 15., 7, .74, .5) + (t.noise(q, 4.3, 3) - .5) * .8).step(.60, .68) * lc * up.step(-.2, .5); c = t.mix(l1 * .55, c, t.mix(f, (.105, .115, .085), (.225, .235, .185))); l2 = (t.voro(t.map(q, 1., 0., (3., 5., 1.)), 41.) + (m - .5) * .7).step(.24, .14) * up.step(-.3, .4); c = t.mix(l2 * .62, c, (.020, .020, .018))   # 잿빛 이끼, 검버섯
    ms = (t.noise(p, 7., 6, .72) + di * .16 - up * .02).step(.60, .70); c = t.mix(ms * .55, c, t.mix(f, (.022, .028, .010), (.058, .066, .022)))
    mud = t.rng(z + (t.noise(p, 11., 5, .7) - .5) * .16, .0, .10, 1., 0.); so = t.mix(m, (.050, .036, .023), (.115, .084, .054)); c = t.mix(mud * .66, c, so); dk = (di + (m - .5) * .55 + (n - .5) * .5).step(.38, .80); c = t.mix(dk * .93, c, t.mul(so, (.42, .40, .38))); du = up.step(.50, .97) * t.noise(q, 12., 6, .75).step(.44, .64); c = t.mix(du * .32, c, so)
    ck = (ce + (m - .5) * .45 + (f - .5) * .22).step(.44, .56); cc = t.mul(t.hsv(t.tex(M.ph('gravel_concrete_02', 'diff'), t.map(p, 1. / .62), False, True), .5, .6, .50), t.ramp(n, (.3, .60), (.7, 1.1))); c = t.mix(ck * .94, c, cc)
    return t.done(color=c, rough=(.80 + (m - .5) * .30 + dk * .1).clamp(), bump=[(t.math('MULTIPLY', h, 1.) + n * .5, .0075), (m, .0040), (f + ck * .8, .0014)], spec=.32)
def hull(c, half, pl, r, k, sub, rgh=1.):
    """평면 pl[(방향, 가운데서 거리)]으로 깎은 돌. k 모서리 날카로움(5 강돌, 28 깨진 돌). 점·면·모서리 정도·겉인지 재는 함수"""
    N = U(A3([p[0] for p in pl], float)); D = np.maximum(A3([p[1] for p in pl], float), .008); half = A3(half, float); ga = lambda q: (np.maximum(q @ N.T / D, 1e-6) ** k).sum(1) ** (1. / k); V, F = C.ico(sub); d = V * half; g = ga(d); P = d / g[:, None]; w = np.sort(d @ N.T / D, 1) / g[:, None]; e = C.smooth(w[:, -2], .80, .99); s0 = float(half.min()); sd = r.uniform(0, 90); o = U(P / half ** 1.0)
    P = P + o * (s0 * .16 * C.fbm(P * (.55 / s0) + sd, 3, 5) + rgh * (.0065 * C.fbm(P * 34 + sd, 4, 8) + .0042 * C.fbm(P * 95 + sd, 3, 3)))[:, None]; return P + c, F, e, lambda q: ga(q - c), o
PAL = (((.026, .029, .033), .10, .27), ((.088, .071, .052), .15, .27), ((.180, .171, .154), 1., .25), ((.086, .063, .045), .1, .08), ((.055, .058, .046), .2, .11))      # 짙은 회청, 갈회색, 밝은 화강암, 쇳물 든 갈색, 푸른 회색
class Rim: pass
def rim(r):
    """둘레돌 자리: 면마다 (길이 s, 바깥 o, 높이 z)로 칸을 나누고 칸 안에 돌 하나를 깎는다"""
    out = []; gap = lambda: r.uniform(.003, .010); keep = [(q[0], q[1], q[3] * SH[q[4]][0][0]) for q in T] + [(-4.53, -5.50, .15)]
    def stone(M3, org, s0, s1, z0, z1, of, ob, tl=0., tr=0., pal=None, ang=False, far=False):
        L, H, W = s1 - s0, z1 - z0, of - ob; c = A3([(s0 + s1) / 2, (of + ob) / 2, (z0 + z1) / 2]); hf = A3([L, W, H]) / 2; tn = lambda a: r.normal() * a
        pl = [((-math.cos(tl), tn(.14), math.sin(tl)), hf[0]), ((math.cos(tr), tn(.14), -math.sin(tr)), hf[0]), ((tn(.09), 1, tn(.13)), hf[1]), ((0, -1, 0), hf[1]), ((tn(.07), tn(.09), 1), hf[2]), ((tn(.08), tn(.08), -1), hf[2])]
        riv = r.random() < .26 and not ang; k = r.uniform(5., 8.) if riv else r.uniform(17, 34); sup = lambda n: (np.abs(n) * hf).sum(); fat = riv and max(L, H) > .17; k = 13 + k if fat else k
        for _ in range(r.integers(4, 8)): n = U(r.normal(size=3) * (1, 1, 1)); pl.append((n, sup(n) * r.uniform(.66, .86)))
        for _ in range(7 if ang else 0): n = U(r.normal(size=3) * (1, 1, .8)); pl.append((n, sup(n) * r.uniform(.60, .80)))
        if fat: r2 = np.random.default_rng(int(L * 1e6)); pl += [(n, sup(n) * r2.uniform(.68, .97)) for n in U(r2.normal(size=(20, 3)))]          # 큰 돌은 둥글면 감자처럼 보여 깎는다
        for _ in range(0 if riv else 22): n = U(r.normal(size=3)); pl.append((n, sup(n) * r.uniform(.80, 1.0)))
        P, F, e, g, o = hull(A3([0., 0, 0]), hf, pl, r, k, (3 if far else 5 if max(L, H) > .185 else 4), .45 if riv and not fat else 1.); q = Rim(); w = A3([p[2] for p in PAL]); i = r.choice(len(PAL), p=w / w.sum()) if pal is None else pal; q.tone = A3(PAL[i][0]) * r.uniform(.72, 1.30) * (1 + r.normal(size=3) * .035); q.gran = PAL[i][1]; q.lich = r.uniform(.2, 1.) if r.random() < .55 else 0.
        lo = P + c; side = C.smooth(of - lo[:, 1], .014, .050) * C.smooth(z1 - lo[:, 2], .010, .032); q.dirt = np.maximum(side, C.smooth(-o[:, 2], .35, .9) * .8); q.V = lo @ M3.T + org; q.F = F; q.e = e; q.c = c @ M3.T + org; q.g = lambda X: g((X - q.c) @ M3); q.z1 = z1; q.R = np.abs(P).max() * 1.1; q.top = z1 > ZT - .04; q.o = o @ M3.T; out.append(q)
    CW, CD = ((.190, .262), (.205, .250)), .118          # 모퉁이 돌 둘: 아래는 동쪽 면을 따라, 위는 북쪽 면을 따라 길다
    for M3, org, a, b_, ax, cw in ((A3([[1., 0, 0], [0, 1, 0], [0, 0, 1]]), (0, Y1, 0), X0, X1, 0, 0), (A3([[0., 1, 0], [1, 0, 0], [0, 0, 1]]), (X1, 0, 0), Y0, Y1, 1, 1), (A3([[1., 0, 0], [0, -1, 0], [0, 0, 1]]), (0, Y0, 0), X0, X1, 0, None), (A3([[0., -1, 0], [1, 0, 0], [0, 0, 1]]), (X0, 0, 0), Y0, Y1, 1, None)):
        org = A3(org, float); vis = cw is not None; e1 = b_ - (max(CW[0][cw], CW[1][cw]) if vis else 0.); s = a - .02; tj = 0.; near = lambda m: vis and (m > -5.75 if ax == 0 else m > -6.3)
        def deep(s0, s1, d):          # 독과 소쿠리 밑으로는 돌을 넣지 않는다
            if not vis: return d
            for x, y, R in keep:
                m, n = (x, Y1 - y) if ax == 0 else (y, X1 - x)
                if s0 - R < m < s1 + R: d = min(d, n - R - .015)
            return max(d, .045)
        while s < e1 - .03:
            big = r.random() < .26; G_ = r.uniform(.19, .31) if big else r.uniform(.34, .66); G_ = e1 - s if e1 - s - G_ < .10 else G_; t1 = r.normal() * .10; ex = lambda: r.uniform(.016, .056); hi = lambda: ZT + r.uniform(-.016, .024)
            if big and G_ < .33: g0 = gap(); stone(M3, org, s + g0, s + G_ - gap(), -.03, hi(), ex(), -deep(s, s + G_, r.uniform(.09, .20)), tj, t1, far=not near(s + G_ / 2))
            else:
                three = r.random() < .42; zs = [-.03, .085 + r.normal() * .010, .160 + r.normal() * .010, None] if three else [-.03, .122 + r.normal() * .016, None]
                for l in range(len(zs) - 1):
                    top_ = l == len(zs) - 2; u = s; tl = tj
                    while u < s + G_ - .02:
                        L = r.uniform(.13, .30) if r.random() < .74 else r.uniform(.07, .12); L = s + G_ - u if s + G_ - u - L < .08 else L; tr = t1 if u + L > s + G_ - .02 else r.normal() * .16; z0 = zs[l] + (gap() + r.normal() * .004 if l else 0); z1 = hi() if top_ else zs[l + 1] - gap() + r.normal() * .004; o1 = ex() + (.010 if l == 0 else 0); stone(M3, org, u + gap(), u + L - gap(), z0, z1, o1, -deep(u, u + L, r.uniform(.05, .15)) if top_ else -.07, tl, tr, far=not near(u + L / 2)); u += L; tl = tr
            s += G_; tj = t1
    I = np.eye(3); nz = A3([0., 0, 0])
    for l, (z0, z1) in enumerate(((-.03, CD - .006), (CD + .006, ZT + .006))):
        w, d = CW[l]; stone(I, A3([0., 0, 0]), X1 - w + .008, X1 + (.060, .034)[l], z0, z1, Y1 + (.052, .036)[l], Y1 - d + .008, pal=(4, 2)[l], ang=True)
    for q in out[-2:]: q.dirt = q.dirt * 0 + C.smooth(-q.o[:, 2], .3, .9) * .8
    return out
def chips(b, r, n, put, lo, hi, sub=2):
    """깨진 잔돌"""
    A = []
    for i in range(n): L = lo * (hi / lo) ** (r.random() ** 1.7); hf = A3([L, L * r.uniform(.55, .95), L * r.uniform(.35, .75)]) / 2; pl = [(U(v), (np.abs(U(v)) * hf).sum() * r.uniform(.62, .95)) for v in r.normal(size=(13, 3))] + [(v, abs(v @ hf)) for v in np.concatenate([np.eye(3), -np.eye(3)])]; P, F, e, g, o = hull(A3([0., 0, 0]), hf, pl, r, r.uniform(8, 26), sub, L / .12); c = put(L); P = P @ C.rot(r.normal() * 22, r.normal() * 22, r.uniform(0, 360)).T + c; w = A3([p[2] for p in PAL]); j = r.choice(len(PAL), p=w / w.sum()); b.add(P, F, P[:, :2], e, r.random()); A.append((len(P), A3(PAL[j][0]) * r.uniform(.7, 1.3), PAL[j][1]))
    return A
def paint(o, n, tone, gran, lich, cem, dirt):
    """돌 재질이 읽는 값을 점마다 적는다"""
    a = o.data.attributes; a.new('tone', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[np.broadcast_to(tone, (n, 3)), np.ones(n)].astype('f4').ravel())
    for k, v in (('gran', gran), ('lich', lich), ('cem', cem), ('dirt', dirt)): a.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.broadcast_to(np.asarray(v, float), (n,)).astype('f4'))
def stand():
    r = np.random.default_rng(int(os.environ.get('JSEED', '5'))); ce = cement_mat(); M.pbr('jang_stone', 'rock_boulder_dry', .55, 'world', val=.40, sat=.85, var=.42, bump=.005, spots=.2, grim=(-.02, .20, (.085, .065, .042), .8), moss=((.045, .055, .020), .7), dus=.10); st = rock_mat(); RK = rim(r)
    top = lambda X, Y: -.002 + C.fbm(np.stack([X * 1.7, Y * 1.7, X * 0], -1), 3, 4) * .030 + C.fbm(np.stack([X * 9, Y * 9, X * 0], -1), 4, 7) * .012
    ins = lambda X, Y: np.minimum(np.minimum(X1 - X, Y1 - Y), np.minimum(X - X0, Y - Y0)); f2 = lambda X, Y, k, o, s: C.fbm(np.stack([X * k, Y * k, X * 0 + s], -1), o, s)
    end_ = lambda X, Y: .030 + f2(X, Y, 4.2, 2, 21) * .19 + f2(X, Y, 13., 3, 22) * .075 + f2(X, Y, 60., 3, 23) * .020          # 시멘트가 끝나는 자리: 바깥 금에서 안쪽으로 몇 m(음수면 돌 위로 넘침)
    def cem(X, Y):
        """시멘트 윗면 높이와 흙이 드러난 정도"""
        d = ins(X, Y); e = np.clip(end_(X, Y), -.03, .125); s = C.smooth(e - d, -.004, .012); z = ZT + top(X, Y) - C.smooth(e + .06 - d, 0, .07) * .006; return z - s * (.030 + f2(X, Y, 30., 3, 24) * .022) - C.smooth(.012 - d, 0, .03) * .02, s
    def near_(P, z):
        """점에서 가장 가까운 윗돌까지 대강 거리"""
        X = np.c_[P, z]; D = np.full(len(X), 9.)
        for q in RK:
            if not q.top: continue
            i = np.flatnonzero((np.abs(X[:, 0] - q.c[0]) < q.R + .03) & (np.abs(X[:, 1] - q.c[1]) < q.R + .03))
            if len(i): v = X[i]; g = q.g(v); D[i] = np.minimum(D[i], (1 - 1 / np.maximum(g, .02)) * np.linalg.norm(v - q.c, axis=1))
        return D
    ax_ = lambda a, b_, h1, h2: np.concatenate([np.arange(a + .03, b_ - 1.35, .016), np.arange(b_ - 1.35, b_ - .19, h2), np.arange(b_ - .19, b_ - .0201, h1)]); x, y = ax_(X0, X1, .0042, .0085), ax_(Y0, Y1, .0042, .0085); XX, YY = np.meshgrid(x, y); Z, so = cem(XX, YY); fl = ins(XX, YY) < .24; D = np.full(XX.shape, 9.); D[fl] = near_(np.stack([XX[fl], YY[fl]], 1), Z[fl]); w = f2(XX, YY, 16., 3, 25); Z = Z + C.smooth(.022 - D, 0, .022) * (C.smooth(w, -.02, .10) * .011 - C.smooth(-w, .0, .09) * .012)
    lip = lambda m, a: np.clip(C.fbm(np.stack([m * 6.5, m * 0 + a, m * 0], -1), 3, 31) * .13 + C.fbm(np.stack([m * 38, m * 0 + a, m * 0], -1), 3, 32) * .035, -.035, .040); sx, sy = C.smooth(.085 - (X1 - XX), 0, .065) - C.smooth(.085 - (XX - X0), 0, .065), C.smooth(.085 - (Y1 - YY), 0, .065) - C.smooth(.085 - (YY - Y0), 0, .065); X_, Y_ = XX + sx * lip(YY, 3.), YY + sy * lip(XX, 8.); Z = Z - np.maximum(np.abs(sx), np.abs(sy)) ** 4 * .010
    b = C.B(1); b.grid(np.stack([X_, Y_, Z], 2), np.stack([XX, YY], 2)); V = b.V[0]; b.E[0] = np.max([np.exp(-np.maximum(np.hypot(V[:, 0] - q[0], V[:, 1] - q[1]) - q[3] * .5, 0) / .055) for q in T], 0); S_ = [so.ravel()]
    # 돌 뒤를 메운 흙: 윗면 끝에서 꺾여 내려간다
    for ax, fx, a, c, n0 in ((0, x[-1], y[0], y[-1], 1), (1, y[-1], x[-1], x[0], 1), (1, y[0], x[0], x[-1], -1), (0, x[0], y[-1], y[0], -1)):
        m = np.linspace(a, c, int(abs(c - a) / .009) + 1); z_ = np.linspace(0, 1, 26); mm, zz = np.meshgrid(m, z_); q = np.stack([mm * 14, zz * 4, mm * 0 + ax * 7 + n0], -1); oo = (C.fbm(q, 4, 6) * .040 + C.fbm(q * 4, 3, 9) * .016) * C.smooth(zz, 0, .12) + n0 * lip(mm, 3. if ax == 0 else 8.) * (1 - C.smooth(zz, .03, .14)); x_, y_ = (fx + n0 * oo, mm) if ax == 0 else (mm, fx + n0 * oo); t0 = np.interp(m, y, Z[:, -1 if n0 > 0 else 0]) if ax == 0 else np.interp(m, x, Z[-1 if n0 > 0 else 0]); b.grid(np.stack([x_, y_, t0 + (-.04 - t0) * zz], 2)); S_.append(np.clip(zz * 7 - .1, 0, 1).ravel())
    o = b.obj('jang_top', [ce], angle=180); o.data.attributes.new('soil', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(S_).astype('f4'))
    b = C.B(2); A = [[], [], [], [], []]
    for q in RK:
        V = q.V; h, s = cem(V[:, 0], V[:, 1]); d = ins(V[:, 0], V[:, 1]); up = h - V[:, 2]; k = f2(V[:, 0], V[:, 1], 7., 3, 26) * 1.7 + f2(V[:, 0], V[:, 1], 28., 3, 27) * .6; on = C.smooth(d - np.clip(end_(V[:, 0], V[:, 1]), -.03, .125) + .055, 0, .06); c = np.clip(C.smooth(up + .022 + k * .046, 0, .020) * on, 0, 1) * (V[:, 2] > ZT - .055) if q.top else np.zeros(len(V)); V = V + q.o * (c * .0032)[:, None]; b.add(V, q.F, V[:, :2], q.e, r.random()); n = len(V)
        for a, v in zip(A, (np.broadcast_to(q.tone, (n, 3)), np.full(n, q.gran), np.full(n, q.lich), c, q.dirt)): a.append(v)
    def side(L):
        for _ in range(40):          # 돌 몸에 박히지 않고 틈에만 끼운다
            v = side_(L)
            if min(q.g(v[None])[0] for q in RK) > 1.02: return v
        return v - (0, 0, 9)
    def side_(L):
        s = r.random(); z = r.choice((.125, .085, .16, .205, .02)) + r.normal() * .02; o_ = r.uniform(-.012, .016); return A3([r.uniform(X0, X1), Y1 + o_, z]) if s < .55 else A3([X1 + o_, r.uniform(Y0, Y1), z])
    for n, tn, gr in chips(b, r, 95, side, .018, .062, 3): [a.append(v) for a, v in zip(A, (np.broadcast_to(tn, (n, 3)), np.full(n, gr), np.zeros(n), np.zeros(n), np.full(n, .42)))]
    o = b.obj('jang_stones', [st], angle=180); paint(o, sum(len(v) for v in A[1]), np.concatenate(A[0]), *[np.concatenate(a) for a in A[1:]])
    def topz(X, Y):
        """물건을 올릴 높이: 시멘트와 둘레돌 가운데 높은 쪽"""
        X, Y = np.asarray(X, float), np.asarray(Y, float); z = cem(X, Y)[0].copy()
        for q in RK:
            if q.top:
                i = np.flatnonzero((np.abs(X - q.c[0]) < q.R) & (np.abs(Y - q.c[1]) < q.R))
                if len(i):
                    lo, hi = np.full(len(i), q.c[2]), np.full(len(i), q.c[2] + .25)
                    for _ in range(12): md = (lo + hi) / 2; k = q.g(np.c_[X[i], Y[i], md]) < 1; lo, hi = np.where(k, md, lo), np.where(k, hi, md)
                    z[i] = np.maximum(z[i], np.where(q.g(np.c_[X[i], Y[i], np.full(len(i), q.c[2])]) < 1, lo, -9))
        return z - ZT
    pr = []
    for i in range(6): g = C.B(20 + i); (n, tn, gr), = chips(g, r, 1, lambda L: A3([0., 0, 0]), 2., 2., 3); o = g.obj(f'jang_peb{i}', [st]); paint(o, n, tn, 0., 0., 0., .2); pr.append(o)
    n = 1900; x, y = r.uniform(X0 + .03, X1 - .03, n), r.uniform(Y0 + .03, Y1 - .03, n); i = topz(x, y) - (cem(x, y)[0] - ZT) < .003; x, y = x[i], y[i]; n = len(x); C.scatter('jang_pebbles', pr, np.stack([x, y, ZT + topz(x, y) - .0006], 1), np.stack([r.normal(size=n) * 14, r.normal(size=n) * 14, r.uniform(0, 360, n)], 1), .0016 * 5. ** (r.random(n) ** 2.4), seed=3); topz.RK = RK; return topz
# ================================================================ 독
SH = {  # 모양: (반지름 비율, 높이 비율) — 밑, 배, 어깨, 목. 경상도 독은 어깨가 벌고 입과 밑이 좁다
 'a': ((.50, 0), (.68, .16), (.90, .40), (1., .64), (.955, .80), (.80, .915), (.665, .962)), 'b': ((.54, 0), (.76, .18), (.95, .40), (1., .58), (.93, .77), (.77, .905), (.68, .955)), 'c': ((.46, 0), (.60, .14), (.83, .38), (.985, .66), (.98, .80), (.84, .915), (.66, .965)),
 'd': ((.60, 0), (.80, .20), (.96, .42), (1., .60), (.92, .80), (.80, .92), (.735, .96)), 'e': ((.52, 0), (.80, .20), (.98, .44), (.97, .64), (.84, .82), (.70, .92), (.63, .955)), 'f': ((.66, 0), (.84, .22), (.95, .45), (1., .66), (.96, .82), (.87, .92), (.80, .96)), 'g': ((.50, 0), (.66, .15), (.88, .37), (1., .61), (.97, .77), (.83, .90), (.70, .957)), 'h': ((.56, 0), (.72, .16), (.90, .36), (1., .56), (.96, .74), (.82, .89), (.71, .955))}
class Jar: pass
KEEPV = {}          # 뚜껑 점(제자리 좌표): 기댈 때 닿는 자리를 셈한다
T = [  # x, y, 높이, 반지름, 모양, 바탕, 무늬, 띠, 뚜껑
 (-6.42, -7.20, .84, .330, 'a', .55, 2, (.82, .73), 'flat'), (-6.44, -6.52, .80, .315, 'c', .80, 0, (.83,), 'knob'), (-6.40, -5.88, .72, .285, 'g', .42, 3, (.80,), 'ss'), (-6.46, -5.41, .50, .180, 'f', .12, -1, (.86,), 'flat'),
 (-5.79, -7.24, .62, .255, 'b', .10, 1, (.82,), 'flat'), (-5.80, -6.72, .64, .250, 'a', .33, 0, (.83, .75), 'flat'), (-5.78, -6.22, .55, .225, 'h', .56, 3, (.79,), 'red'), (-5.84, -5.77, .47, .195, 'e', .72, 2, (.78,), 'flat'), (-5.98, -5.40, .34, .140, 'd', .16, -1, (.82,), 'flat'),
 (-5.24, -7.24, .50, .212, 'e', .0, 2, (.80,), 'knob'), (-5.26, -6.80, .47, .203, 'c', .24, 1, (.82,), 'glass'), (-5.24, -6.36, .52, .212, 'g', .50, 0, (.80,), 'flat'), (-5.31, -5.93, .44, .186, 'b', .66, -1, (.80,), 'net'), (-5.44, -5.54, .39, .162, 'h', .14, 3, (.80,), 'glass'),
 (-4.78, -7.12, .38, .165, 'd', .03, 2, (.80,), 'flat'), (-4.80, -6.14, .43, .186, 'a', .20, 1, (.80,), 'open'), (-4.95, -5.70, .31, .133, 'e', .52, -1, (.78,), 'gourd'), (-4.82, -6.72, .34, .148, 'f', .06, -1, (.84,), 'flat'), (-4.46, -6.76, .25, .113, 'b', .58, -1, (.80,), 'flat'), (-4.45, -7.24, .29, .128, 'c', .70, -1, (.80,), 'flat')]
HUE = {1: .9, 2: .55, 5: .5, 11: 1., 12: .9, 17: .75, 19: .4}          # 누런 잿물이 섞인 독
SALT = {15: 1., 7: .8, 1: .9, 13: .55, 8: .8, 18: .6, 16: .35}          # 간장이 배어 나와 소금꽃이 핀 독
TONE = {1: .35, 5: .06, 10: .06, 13: .10, 15: .34, 16: .66, 18: .82, 0: .48, 12: .4, 7: .66}          # 밤색·흑갈색·붉은 맨흙이 갈리게
def tag(o, **kw):
    """점마다 값 하나를 적는다(재질이 읽는다)"""
    n = len(o.data.vertices); [o.data.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.full(n, v, 'f4') if np.ndim(v) == 0 else np.asarray(v, 'f4')) for k, v in kw.items()]; return o
def jar(i, x, y, H, R, sh, tone, pat, mats, r, top, band=(.80,), fill=None):
    """독 하나. fill: 속에 담긴 것의 윗면이 아가리에서 얼마나 아래인지(m)"""
    q = curve(SH[sh], 60); w_ = np.hanning(17)[1:-1]; w_ /= w_.sum(); g_ = np.pad(q[:, 0], 7, mode='reflect', reflect_type='odd'); q[:, 0] = np.convolve(g_, w_, 'valid'); pr = [(a * R, z * H) for a, z in q]; rm = pr[-1][0]; lip = .016 + .012 * R; pr += [(rm + lip * .25, H * .972), (rm + lip * .85, H * .980), (rm + lip * 1.05, H * .989), (rm + lip * .85, H * .998), (rm + lip * .2, H * 1.001), (rm - lip * .35, H * .996), (rm - lip * .5, H * .982), (rm - lip * .4, H * .960)]; inn = [(rm * .99, H * .93), (rm * 1.12, H * .88), (rm * 1.2, H * .80)] if fill else [(rm * .6, H * .955), (0, H * .955)]; pr += inn; pr = A3(pr)
    for zb in band:       # 어깨에 돌린 띠
        for o in (0, .016) if H > .5 else (0,): pr[:len(q), 0] += .0032 * np.exp(-((pr[:len(q), 1] - zb * H - o) / .0042) ** 2)
    zz = pr[:, 1]; ph = r.uniform(0, 6.28, 6); el = r.uniform(.004, .013); k = 104
    wob = lambda A, z: 1 + el * np.cos(2 * A + ph[0]) + .010 * np.cos(A + ph[1]) * np.sin(np.pi * np.clip(z / H, 0, 1)) + .0035 * np.cos(3 * A + ph[2] + z * 6) + .003 * np.cos(5 * A + ph[3] - z * 9)
    # 띠를 살리려고 높이를 촘촘히 다시 나눈다
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pr, axis=0).T))]); n = len(q); s = np.unique(np.concatenate([np.linspace(0, L[n - 1], 90), L[n - 1:]])); q2 = np.stack([np.interp(s, L, pr[:, 0]), np.interp(s, L, pr[:, 1])], 1)
    for zb in band:
        for o in (0, .016) if H > .5 else (0,): q2[:90, 0] += 0
    b = C.B(1000 + i); b.lathe(q2, (0, 0, 0), k, 0, tone, wob=wob); A = np.linspace(0, 1, k + 1); vv = np.repeat(q2[:, 1:] / H, k + 1, 1); b.U[0] = np.stack([np.broadcast_to(A, vv.shape).ravel(), vv.ravel()], 1); b.E[0] = np.clip(vv.ravel(), 0, 1)
    o = b.obj(f'jang_dok{i:02d}', [mats['on']]); pv = (.5 + (vv.ravel() - (band[0] - .20 if len(band) else .6)) / .22 * 1.) if pat >= 0 else np.full(vv.size, -9.)      # 무늬 띠: 어깨 띠 바로 아래
    pv = (3 - pat + np.clip(pv, .012, .988)) / 4. if pat >= 0 else np.full(vv.size, (3 + .012) / 4.); o.data.attributes.new('pat', 'FLOAT', 'POINT').data.foreach_set('value', pv.astype('f4')); tag(o, hue=HUE.get(i, 0.), salt=SALT.get(i, 0.)); rot = (r.normal() * .9, r.normal() * .9, r.uniform(0, 360)); rot = (*rot[:2], math.degrees(math.atan2(-5.45 - y, -3.62 - x)) - 360 * (.0, .21, .20, .0)[pat] + (rot[2] - 180) * .09) if pat in (1, 2) else rot; z = ZT + float(top(A3([x]), A3([y]))[0]) - .003; o.location = (x, y, z); o.rotation_euler = [math.radians(a) for a in rot]; j = Jar(); j.o, j.x, j.y, j.z, j.H, j.R, j.rm, j.lip, j.top, j.rot, j.wob, j.prof = o, x, y, z, H, R, rm, lip, z + H, rot, wob, q2; return j
def lid(i, j, tone, mats, r, kind='flat', s=1., off=(0, 0), tilt=None, lift=0.):
    """소래기(엎어 덮은 옹기 뚜껑): 전이 벌고 윗면이 판판, 옆에 귀 둘"""
    R = (j.rm + j.lip) * 1.05 * s; h = R * r.uniform(.40, .54); b = C.B(2000 + i); ft = r.uniform(.64, .76)
    pr = [(R * .93, .000), (R * 1.02, .001), (R * 1.055, .007), (R * 1.05, .014), (R * 1.0, .021), (R * .965, .030), (R * .93, h * .42), (R * .86, h * .72), (R * (ft + .07), h * .93), (R * ft, h * .995), (R * (ft - .04), h)] ; q = curve(pr, 40)
    pr2 = [(R * .5, h * .985), (R * .22, h * .97)] + ([(0, h * .965)] if kind == 'flat' else [(.040, h * .97), (.034, h + .010), (.036, h + .022), (.026, h + .030), (0, h + .032)]); q = np.concatenate([q, pr2]); n1 = len(q) - len(pr2) - 6; e = np.concatenate([np.zeros(n1), np.linspace(.1, 1, 6), np.ones(len(pr2))]); ph = r.uniform(0, 6.28, 3); b.lathe(q, (0, 0, 0), 96, 0, tone, e, wob=lambda A, z: 1 + .009 * np.cos(2 * A + ph[0]) + .005 * np.cos(3 * A + ph[1]))
    for a in (0, np.pi):       # 귀
        t = np.linspace(-1, 1, 9); w = .016 + .10 * R; cx = R * .93 + (.006 + .07 * R) * (1 - t ** 2); b.tube(np.stack([cx * np.cos(a) - np.sin(a) * t * w, cx * np.sin(a) + np.cos(a) * t * w, np.full(9, h * .50) - .010 * (1 - t ** 2)], 1), np.interp(np.abs(t), (0, 1), (.0035 + .018 * R, .005 + .025 * R)), 7, 0, True, rnd=tone)
    V_ = np.concatenate(b.V); o = tag(b.obj(f'jang_lid{i:02d}', [mats['lid']], angle=60), rr=np.hypot(V_[:, 0], V_[:, 1]) / R, hue=HUE.get(i, 0.) if i % 3 else 0.); o.location = (j.x + off[0], j.y + off[1], j.top - .010 + lift); rr = tilt or (j.rot[0] + r.normal() * 1.9, j.rot[1] + r.normal() * 1.9, r.uniform(0, 360)); o.rotation_euler = [math.radians(a) for a in rr]; o['h'] = h; o['R'] = R; KEEPV[o.name] = V_; return o
def lean(o, j, top, deg=18.):
    """벗긴 뚜껑을 독 옆구리에 기대 세움(보는 쪽에서 왼편). 전 아래는 바닥에, 위는 독 몸에 닿을 때까지 밀어 붙인다. deg 곧게 선 데서 누운 각"""
    h = U(A3([.661, -.543, 0])); q = math.radians(deg); n = h * math.cos(q) + A3([0, 0, math.sin(q)]); f = C.frame(n)[0]; Rm = np.stack([f[:, 1], f[:, 2], f[:, 0]], 1); V = KEEPV[o.name] @ Rm.T; Rj = C.rot(*j.rot); V = V[(V @ h) < np.quantile(V @ h, .75)]; hz = h
    def at(d): c = A3([j.x, j.y, 0]) + hz * d; X = V + c; lo = X[:, 2] < X[:, 2].min() + .02; return c + A3([0, 0, 1.]) * float((ZT + top(X[lo, 0], X[lo, 1]) - X[lo, 2]).max())
    def gap(d): P = (V + at(d) - (j.x, j.y, j.z)) @ Rj; return float((np.hypot(P[:, 0], P[:, 1]) - np.interp(P[:, 2], j.prof[:92, 1], j.prof[:92, 0]) * j.wob(np.arctan2(P[:, 1], P[:, 0]), P[:, 2])).min())
    a, b = .10, .60
    for _ in range(40): m = (a + b) / 2; a, b = (a, m) if gap(m) > .0004 else (m, b)
    o.location = tuple(at(b)); o.rotation_euler = [math.radians(v) for v in euler_of(Rm)]; return o
def lidtop(o): return o.location.z + o['h'] * .985
def jars():
    r = np.random.default_rng(77); top = stand(); mats = {'on': onggi_mat(), 'lid': onggi_mat(True)}; st = bpy.data.materials['jang_stone']; ss = ss_mat(); J = []
    lids = {}
    for i, (x, y, H, R, sh, tone, pat, band, kind) in enumerate(T):
        tone = TONE.get(i, tone); j = jar(i, x + r.normal() * .012, y + r.normal() * .012, H, R, sh, tone, pat, mats, r, top, band, .03 if kind in ('open', 'net', 'glass') else None); J.append(j); c = (j.x, j.y, j.top); lt = min(.9, max(.0, tone + r.normal() * .16)) if r.random() < .6 else r.uniform(.0, .8)
        if kind in ('flat', 'knob'): lids[i] = lid(i, j, lt, mats, r, kind, r.uniform(.96, 1.10), (r.normal() * .007, r.normal() * .007))
        elif kind == 'open': soy(j, mats, r); lids[i] = lean(lid(i, j, .72, mats, r, 'flat', 1.0), j, top)
        elif kind == 'ss':
            Q = (j.rm + j.lip) * 1.22; h = Q * .46; b = C.B(3000 + i); b.lathe(curve([(Q * 1.09, .002), (Q * 1.10, .006), (Q * 1.07, .009), (Q * 1.0, .008), (Q * .985, .020), (Q * .95, h * .55), (Q * .84, h * .90), (Q * .72, h * .985), (Q * .4, h * 1.0), (0, h * .99)], 60), k=96, wob=lambda A, z: 1 + .010 * np.cos(2 * A + 1) + .006 * np.cos(5 * A)); o = b.obj('jang_ssbowl', [basin_mat()], angle=50); o.location = (c[0] + .01, c[1], c[2] - h * .30); o.rotation_euler = (math.radians(2.5), math.radians(-1.6), .4); o['h'] = h; o['R'] = Q; lids[i] = o
        elif kind == 'red':       # 빛바랜 고무 대야를 엎고 벽돌로 누름
            Q = (j.rm + j.lip) * 1.16; h = Q * .50; b = C.B(3000 + i); b.lathe(curve([(Q * 1.12, .0), (Q * 1.13, .010), (Q * 1.09, .015), (Q * 1.03, .013), (Q * 1.0, .03), (Q * .93, h * .6), (Q * .86, h * .93), (Q * .80, h), (Q * .74, h * .985), (Q * .4, h * .975), (0, h * .97)], 66), k=80, wob=lambda A, z: 1 + .014 * np.cos(2 * A + .6) + .004 * np.cos(28 * A) * (z > h * .3) * (z < h * .9)); o = b.obj('jang_redbowl', [rubber_mat()], angle=60); o.location = (c[0], c[1], c[2] - .028); o.rotation_euler = (math.radians(-2), math.radians(2), 1.); o['h'] = h; o['R'] = Q; lids[i] = o
            b = C.B(3100); b.box((0, 0, .028), (.19, .09, .057), bev=.005); b.jit(.0016, 22.); q = b.obj('jang_brick', [M.pbr('jang_brickm', 'dirty_concrete', .5, 'obj', tint=(1.25, .50, .32), val=.50, bump=.004)]); q.location = (c[0] + .01, c[1] - .01, lidtop(o) - .001); q.rotation_euler = (0, 0, .5)
        elif kind == 'glass':
            Q = (j.rm + j.lip) * 1.08; h = Q * .30; b = C.B(3000 + i); a = np.linspace(0, 1, 14); b.lathe([(Q * (1 - q ** 2 * 1) if q < 1 else 0, h * math.sin(q * math.pi / 2)) for q in a], k=72); b.lathe(curve([(Q * .985, -.004), (Q * 1.03, -.005), (Q * 1.045, .002), (Q * 1.03, .009), (Q * .985, .008), (Q * .965, .002)], 24), k=80, mat=1); b.lathe(curve([(.010, h - .001), (.011, h + .008), (.021, h + .013), (.023, h + .021), (.017, h + .027), (0, h + .028)], 24), k=28, mat=2); o = b.obj(f'jang_glid{i}', [bpy.data.materials.get('jang_glass') or glasslid_mat(), ss, M.plain('jang_knob', (.03, .03, .032), .4)], angle=50); o.location = (c[0] + .004, c[1], c[2] + .003); o.rotation_euler = (math.radians(1.5), math.radians(-1), 0); o['h'] = h; o['R'] = Q
            Z = j.H - .045; rr = j.rm * 1.0; b = C.B(3200 + i); G = np.linspace(0, 1, 26); A = np.linspace(0, 2 * np.pi, 65); X = rr * G[:, None] * np.cos(A); Y = rr * G[:, None] * np.sin(A); b.grid(np.stack([X, Y, Z + C.fbm(np.stack([X * 22, Y * 22, X * 0], 2), 4, i) * .030 - .012 * G[:, None] ** 2], 2)); o = b.obj(f'jang_paste{i}', [M.plain('jang_doen', (.150, .082, .030), .42, spots=.3, bump=.003, sc=60.) if i % 2 else M.plain('jang_gochu', (.215, .022, .010), .30, spots=.3, bump=.003, sc=50.)]); o.location = (j.x, j.y, j.z)
        elif kind == 'net':
            Q = j.rm + j.lip * 1.12; k = 420; A = np.linspace(0, 2 * np.pi, k + 1); g = r.uniform(0, 6.28, 7); pl = np.abs(np.sin(A * 19 + g[0] + .8 * np.sin(A * 3 + g[3]))) ** .7 * .55 + np.abs(np.sin(A * 31 + g[1] + .9 * np.sin(A * 2 + g[4]))) ** .8 * .45 - .5; hem = .55 * np.sin(A * 2 + g[2]) + .30 * np.sin(A * 5 + g[5]) + .15 * np.sin(A * 13 + g[6]); rows = []          # pl 고무줄에 조여 생긴 잔주름, hem 삐뚤빼뚤한 단
            for q in np.linspace(0, 1, 16): rows.append((Q * q, .003 - .016 * (1 - q ** 2) , .10 * q ** 5))
            rows += [(Q * 1.012, -.004, .16), (Q * 1.008, -.014, .24), (Q * .990, -.024, .30), (Q * .983, -.030, .30), (Q * 1.005, -.038, .55), (Q * 1.030, -.050, .85), (Q * 1.045, -.064, 1.), (Q * 1.050, -.078, 1.1)]; V = A3([[((R_ + .0070 * w * pl[a]) * math.cos(A[a]), (R_ + .0070 * w * pl[a]) * math.sin(A[a]), z + (.0022 * math.sin(A[a] * 7 + g[0]) * (R_ / Q) ** 3 * (w < .2)) - .011 * max(0., w - .5) * hem[a]) for a in range(k + 1)] for R_, z, w in rows]); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(A3([q[:2] for q in rows]), axis=0).T))]); b = C.B(3000 + i); X_ = L[:, None] * np.cos(A); Y_ = L[:, None] * np.sin(A); b.grid(V, np.stack([X_, Y_], 2)); [b.tube(np.stack([(Q * .990 + .0012 * q) * np.cos(A[::3]), (Q * .990 + .0012 * q) * np.sin(A[::3]), -.0275 + .0026 * q + .0012 * np.sin(A[::3] * 3 + q)], 1), .0014, 6, 1, False) for q in (0, 1)]; o = b.obj('jang_netlid', [cloth_net(), M.plain('jang_band', (.34, .20, .07), .5)], angle=180); o.location = c; b = C.B(3300); G = np.linspace(0, 1, 14); X, Y = np.meshgrid(G, A); b.grid(np.stack([X * j.rm * np.cos(Y), X * j.rm * np.sin(Y), j.H - .05 + X * 0], 2)); q = b.obj('jang_netin', [M.plain('jang_jeot', (.055, .035, .020), .25)]); q.location = (j.x, j.y, j.z)
        elif kind == 'gourd': lids[i] = lid(i, j, .8, mats, r, 'flat'); bagaji((c[0], c[1], lidtop(lids[i])), r)
    # 눌러 둔 돌
    for i, s in ((0, .075), (4, .06), (5, .052), (15, 0)):
        if s: o = press(i, s); o.location = (J[i].x + r.normal() * .012, J[i].y + r.normal() * .012, lidtop(lids[i]) - .003); o.rotation_euler = (0, 0, r.uniform(0, 6))
    mend(J[7]); ag = np.arange(0, 6.28, .2); dipper((-4.50, -6.06, ZT + float(np.quantile(top(-4.50 + .058 * np.cos(ag), -6.06 + .058 * np.sin(ag)), .85)) - .002), r); bowl(J[9], lids[9]) if 9 in lids and False else bowl(J[14], lids[14]); towel(J, lids); droppings(lids, np.random.default_rng(41)); return J, lids, top
def press(i, s):
    """뚜껑 눌러 둔 돌: 냇돌을 평면으로 깎아 둘레돌과 같은 재질로"""
    r = np.random.default_rng(3400 + i); hf = A3([s, s * .80, s * .46]); sup = lambda n: (np.abs(n) * hf).sum(); pl = [((0, 0, -1), hf[2] * .80), ((0, 0, 1), hf[2])] + [(n, np.linalg.norm(n * hf) * r.uniform(.84, 1.10)) for n in U(r.normal(size=(26, 3)) * (1, 1, .8))]; P, F, e, g, o_ = hull(A3([0., 0, 0]), hf, pl, r, {0: 13., 4: 17., 5: 12.}[i], 4, .55); P[:, 2] -= np.quantile(P[:, 2], .02); b = C.B(3400 + i); b.add(P, F, P[:, :2], e, r.random()); o = b.obj(f'jang_press{i}', [bpy.data.materials['jang_rock']], angle=180); j = {0: 0, 4: 2, 5: 1}[i]; paint(o, len(P), A3(PAL[j][0]) * {0: 2.2, 4: .75, 5: 1.1}[i], PAL[j][1], {0: .6, 4: .3, 5: .8}[i], 0., C.smooth(.012 - P[:, 2], 0, .012) * .55); return o
def soy(j, mats, r):
    """뚜껑 열린 간장독: 까만 간장에 뜬 붉은 고추·숯·대추"""
    z = j.H - .030; R = j.rm * 1.0; t = M.T('jang_soy'); p = t.pos(); n = t.noise(p, 26., 4, .6); f = t.noise(p, 11., 6, .72); film = f.step(.60, .68) * .35; sh = t.done(color=t.mix(film, (.010, .0045, .002), (.12, .085, .05)), rough=t.math('ADD', film * .25, .015), bump=(n, .0004), spec=.5); b = C.B(3500); A = np.linspace(0, 2 * np.pi, 97); G = np.linspace(0, 1, 30); X = R * G[:, None] * np.cos(A); Y = R * G[:, None] * np.sin(A); b.grid(np.stack([X, Y, z + .0018 * C.smooth(G, .97, 1.)[:, None] + 0 * X], 2)); 
    ch = M.plain('jang_chilim', (.20, .010, .007), .25, spots=.35, coat=.4, sc=60.); sk = M.pbr('jang_charm', 'bark_brown_02', .25, 'obj', val=.12, sat=.2, bump=.004); dj = M.plain('jang_jujube', (.16, .028, .012), .35, bump=.002, sc=90.); stem = M.plain('jang_cstem', (.16, .15, .06), .6)
    for x, y, a, L in ((.045, -.020, .5, .082), (.015, -.062, 2.9, .070), (-.020, .030, 1.7, .076)): t_ = np.linspace(0, 1, 14); c = np.stack([(t_ - .5) * L, .014 * np.sin(t_ * 3.0), .004 + .003 * np.sin(t_ * 3)], 1) @ C.rot(0, 0, math.degrees(a)).T + (x, y, z); b.tube(c, .0064 * np.sin(np.pi * np.clip(t_ * .86 + .12, 0, 1)) ** .55, 12, 1, True, wob=.06); b.tube(c[0] + A3([[0, 0, 0], [-.012 * math.cos(a), -.012 * math.sin(a), .003], [-.024 * math.cos(a + .3), -.024 * math.sin(a + .3), .006]]), [.0045, .0022, .0020], 6, 4)
    for x, y, a, s in ((.070, .048, .3, 1.), (-.060, -.030, 1.2, .8)):
        with b.at((x, y, z + .004), rz=math.degrees(a)): b.box((0, 0, 0), (.055 * s, .026 * s, .020 * s), bev=.004, mat=2, rnd=.5)
    for x, y in ((.02, .075), (.085, .005), (-.03, -.080)): b.blob((x, y, z + .002), (.013, .010, .009), 3, .10, 3., 3)
    o = b.obj('jang_soy', [sh, ch, sk, dj, stem], angle=60); o.location = (j.x, j.y, j.z)
def bagaji(c, r):
    """박 바가지 엎어 둔 것: 껍질의 잔 요철과 얼룩, 닳은 전, 벌어진 금"""
    fi, th = np.meshgrid(np.linspace(0, np.pi / 2, 34) ** 1., np.linspace(0, 2 * np.pi, 129), indexing='ij'); W = np.stack([np.cos(fi) * np.cos(th), np.cos(fi) * np.sin(th), np.sin(fi)], 2).reshape(-1, 3); f = C._grid_idx(34, 129); lon = np.clip(W[:, 0], -1, 1); wd = np.where(lon > .55, np.interp(lon, (.55, .75, .92, .98, 1.), (.835, .43, .34, .24, .0)) / np.maximum(np.sqrt(1 - lon ** 2), 1e-3), 1.); X = W * (.076, .076, .060); X[:, 0] += C.smooth(lon, .5, 1.) * .065; X[:, 1] *= wd; X[:, 2] *= np.minimum(wd * .95, 1.)
    o_ = U(W * (1, 1, 1.25) + (0, 0, .02)); body = C.smooth(.95 - lon, 0, .3); X = X + o_ * (.0056 * C.fbm(X * 15, 2, 41) + .0011 * C.fbm(X * 55, 3, 42))[:, None] * (.05 + .95 * body)[:, None]; X[:, 2] = np.where(W[:, 2] < 1e-6, 0., X[:, 2]) + (.0020 + .0036 * C.fbm(X * 24, 2, 44)) * C.smooth(W[:, 2], .25, 0.); X[:, :2] *= (1 - .075 * C.smooth(X[:, 2], .016, 0.) * body)[:, None]
    n1 = lambda a, k, sd: C.fbm(np.stack([a * k, a * 0 + 3., a * 0], 1), 4, sd); yc = -.010 + n1(X[:, 0], 34., 45) * .034 + n1(X[:, 0], 150., 46) * .007; d1 = X[:, 1] - yc; yb = -.012 + .62 * (X[:, 0] + .022) + n1(X[:, 0], 70., 47) * .016; d2 = X[:, 1] - yb; X = X + o_ * (C.smooth(d1, -.0005, .0012) * C.smooth(d1, .035, .0) * C.smooth(X[:, 0], .045, -.01) * .0013)[:, None]          # 금 한쪽이 살짝 들린다
    b = C.B(3600); b.add(X, f, X[:, :2]); t = M.T('jang_gourdm'); p = t.objco(); px, py, pz = t.xyz(p); no = lambda sc, d=5, r_=.65, ds=0.: t.noise(p, sc, d, r_, ds); n = no(22., 6); c_ = t.mix(n.step(.3, .7), (.108, .054, .019), (.185, .106, .040)); c_ = t.mix(t.noise(p, 9., 6, .72, .5).step(.47, .64) * .85, c_, (.052, .025, .0105)); c_ = t.mix(no(6., 5, .7, .8).step(.54, .70) * .5, c_, (.225, .150, .066)); c_ = t.mix(t.voro(p, 150.).step(.20, .07) * n.step(.35, .6) * .65, c_, (.040, .021, .011)); c_ = t.mix(t.voro(p, 47.).step(.13, .06) * .55, c_, (.036, .020, .012)); g1 = (px + (n - .5) * .05).step(.045, .085); c_ = t.mix(g1 * .75, c_, (.060, .030, .0125))
    fz = t.noise(t.map(p, (6., 60., 60.)), 1., 5, .7).step(.55, .72); c_ = t.mix(fz * .30, c_, (.235, .165, .085)); j = pz + (no(45., 5, .7) - .5) * .012; c_ = t.mix(t.rng(j, .004, .018, 1., 0.) * .65, c_, (.045, .028, .018)); rb = t.rng(j, .0065, .0035, 0., 1.); c_ = t.mix(rb * .85, c_, (.030, .019, .012))          # 손때, 거뭇한 물때, 닳아 속살이 난 전
    a1, a2 = t.math('ABSOLUTE', t.attr('ckd') * .1), t.math('ABSOLUTE', t.attr('ckb') * .1); wn = t.noise(t.vec(px * 90., 1., 0.), 1., 4, .7); w1 = (t.rng(wn, .32, .52, .0004, .0010) + t.rng(wn, .50, .66, 0., .0013)) * px.step(.046, -.02); ck = t.math('DIVIDE', a1, w1 + .00001).step(1.25, .70) * px.step(.046, .036); w2 = t.rng(wn, .3, .7, .0002, .0008) * px.step(.030, -.012); c2 = t.math('DIVIDE', a2, w2 + .00001).step(1.3, .7) * px.step(-.022, -.019) * px.step(.030, .020); fr = a1.step(.0042, .0008) * n.step(.35, .6) * px.step(.046, .03); c_ = t.mix(fr * .45, c_, (.27, .195, .110)); ck = t.math('MAXIMUM', ck, c2 * .85); c_ = t.mix(ck, c_, (.0075, .005, .0035)); top = t.xyz(t.nrm())[2].step(.5, 1.) * no(34.).step(.42, .68); c_ = t.mix(top * .20, c_, (.27, .23, .17))
    o = tag(b.obj('jang_bagaji', [t.done(color=c_, rough=((n - .5) * .34 + .43 + ck * .4 + rb * .3 - g1 * .10 + top * .12).clamp(), bump=[(no(60., 4), .0007), (no(260., 3), .0003), (t.voro(p, 150.).step(.22, .05) * -1., .0004), (ck * -1., .0022)], spec=.42)], angle=180), ckd=d1 * 10., ckb=d2 * 10.); s = o.modifiers.new('두께', 'SOLIDIFY'); s.thickness = .005; o.location = (c[0] - .01, c[1], c[2] + .0002); o.rotation_euler = (0, 0, 2.2)
def dipper(c, r):
    """파란 플라스틱 바가지에 스텐 국자 걸쳐 둠"""
    b = C.B(3650); b.lathe(curve([(0, .004), (.050, .003), (.066, .012), (.082, .050), (.092, .086), (.0955, .087), (.0955, .083), (.0935, .081), (.091, .083), (.079, .049), (.063, .015), (.048, .007), (0, .008)], 70), k=72, wob=lambda A, z: 1 + .02 * np.cos(2 * A) * np.clip(z / .08, 0, 1)); t = np.linspace(0, 1, 14); w = np.interp(t, (0, .2, .8, 1), (.021, .014, .015, .010)); z = .080 - .012 * t ** 2; x = .090 + .118 * t; u = np.linspace(-1, 1, 7); b.grid(np.stack([x[:, None] + 0 * u, w[:, None] * u, z[:, None] - .010 * u ** 2], 2)); b.grid(np.stack([x[:, None] + 0 * u, w[:, None] * u, z[:, None] - .010 * u ** 2 - .003], 2), flip=True); ro = (math.radians(1.2), math.radians(-1.6), 2.6); o = b.obj('jang_dipper', [M.plastic('jang_bluepl', (.012, .052, .125), .22, .42, .9)], angle=50); o.location = c; o.rotation_euler = ro
    # 국자: 머리는 바가지 바닥에 닿고 자루는 테두리에 얹힌다. 뚜껑과 독의 반대쪽(세계 방위 az)으로 눕힌다
    az = math.radians(-14.) - ro[2]; tl = math.radians(25.); Rc, dp, hr = .0388, .022, .035; e = A3([math.cos(az), math.sin(az), 0]); f = A3([-e[1], e[0], 0]); up = A3([0, 0, 1.]); nn = up * math.cos(tl) + e * math.sin(tl); g = e * math.cos(tl) - up * math.sin(tl); c0 = e * -.031 + up * .0314; b = C.B(3660)
    a_ = np.linspace(0, 1, 16) * math.asin(hr / Rc); ou = [(Rc * math.sin(q), (Rc - dp) - Rc * math.cos(q)) for q in a_]; in_ = [((Rc - .0011) * math.sin(q), (Rc - dp) - (Rc - .0011) * math.cos(q)) for q in a_[::-1]]; V = A3(ou + [(hr + .0011, .0004), (hr + .0010, .0013), (hr - .0002, .0012)] + in_); b.lathe(V, (0, 0, 0), 48); b.V[0] = c0 + b.V[0] @ np.stack([g, f, nn]); n0 = c0 + g * hr
    p = A3([n0 - g * .004 - nn * .006, n0 + g * .0012 + nn * .001, n0 + g * .006 + nn * .012, e * .052 + up * .0580, e * .0948 + up * .0886, e * .150 + up * .1290, e * .186 + up * .1500, e * .199 + up * .1535, e * .2045 + up * .1500, e * .2035 + up * .1450]); q = curve(p, 60); w = np.interp(np.linspace(0, 1, len(q)), (0, .10, .3, .8, 1), (.0062, .0052, .0040, .0050, .0036)); b.tube(q, w, 12, 0, True, squash=.26); [b.blob(n0 + g * .0016 + f * k + nn * -.0010, (.0017, .0017, .0017), 2, 0) for k in (-.0028, .0028)]
    o = b.obj('jang_ladle', [bpy.data.materials['jang_ss']]); o.location = c; o.rotation_euler = ro
    # 맑은 물 조금: 물낯은 세계에서 수평, 바가지 안벽까지
    Rw = C.rot(*np.degrees(ro)); nw = Rw.T @ up; ip = A3([(.048, .007), (.063, .015), (.079, .049), (.091, .083)]); A = np.linspace(0, 2 * np.pi, 73); z = np.full(73, .029)
    for _ in range(12): rr = np.interp(z, ip[:, 1], ip[:, 0]) * (1 + .02 * np.cos(2 * A) * np.clip(z / .08, 0, 1)) + .0006; z = (.029 - nw[0] * rr * np.cos(A) - nw[1] * rr * np.sin(A)) / nw[2]
    k = np.linspace(0, 1, 9)[:, None]; b = C.B(3670); b.grid(np.stack([k * rr * np.cos(A), k * rr * np.sin(A), .029 / nw[2] + k * (z - .029 / nw[2])], 2)); t = M.T('jang_water2'); w_ = t.end(t.n('ShaderNodeMixShader', {0: t.n('ShaderNodeFresnel', {'IOR': 1.33}) * 1.1, 1: t.n('ShaderNodeBsdfTransparent', {0: (.84, .90, .91)}), 2: t.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': .015, 'Normal': t.bump(t.noise(t.pos(), 22., 2), .0006)})})); o = b.obj('jang_dipwater', [w_], angle=180); o.location = c; o.rotation_euler = ro
def mend(j):
    """금 가서 철사로 동여맨 독"""
    b = C.B(3700); r = b.r; z = np.linspace(.96, .34, 40) * j.H; a = 5.95 - math.radians(j.rot[2]) + np.cumsum(r.normal(size=40) * .035); a = a - a.mean() + math.radians(10) - math.radians(j.rot[2]); R = np.interp(z, j.prof[:92, 1], j.prof[:92, 0]); R = R * j.wob(a, z) + .0002; b.tube(np.stack([R * np.cos(a), R * np.sin(a), z], 1), np.interp(np.linspace(0, 1, 40), (0, .8, 1), (.0016, .0010, .0002)), 4, 1, False)
    for z0 in (.86, .60, .585, .36):
        A = np.linspace(0, 2 * np.pi, 121); zz = z0 * j.H + .004 * np.sin(A + 1); R = np.interp(zz, j.prof[:92, 1], j.prof[:92, 0]) * j.wob(A, zz) + .0018; b.tube(np.stack([R * np.cos(A), R * np.sin(A), zz], 1), .0014, 5, 0, False); q = math.radians(28 - j.rot[2]); t = np.linspace(0, 1, 26); R0 = np.interp(z0 * j.H, j.prof[:92, 1], j.prof[:92, 0]); c = np.stack([(R0 + .003 + t * .018) * np.cos(q) - np.sin(q) * .012 * t, (R0 + .003 + t * .018) * np.sin(q) + np.cos(q) * .012 * t, z0 * j.H - t * .012], 1)
        for g in (0, np.pi): b.tube(c + np.stack([np.cos(t * 30 + g) * .0016 * -math.sin(q), np.cos(t * 30 + g) * .0016 * math.cos(q), np.sin(t * 30 + g) * .0016], 1), .0012, 5, 0)
    o = b.obj('jang_mend', [M.plain('jang_wire', (.085, .048, .030), .7, metal=.4), M.plain('jang_crack', (.012, .009, .007), .95)]); o.location = j.o.location; o.rotation_euler = j.o.rotation_euler
def bowl(j, l):
    """정화수 사발"""
    b = C.B(3800); b.lathe(curve([(.026, 0), (.027, .008), (.030, .010), (.050, .024), (.064, .046), (.069, .062), (.0665, .0635), (.061, .047), (.047, .028), (.02, .016), (0, .015)], 60), k=72, wob=lambda A, z: 1 + .006 * np.cos(2 * A)); t = M.T('jang_sabal'); p = t.objco(); n = t.noise(p, 30., 5, .6); z = t.xyz(p)[2]; c = t.mix(n, (.60, .60, .57), (.68, .68, .64)); c = t.mix(t.math('SINE', t.noise(t.map(p, (14., 14., 14.)), 1., 2) * 40. + z * 900.).step(.8, .95) * t.rng(z, .050, .056, 0., 1.) * t.rng(z, .058, .060, 1., 0.) * .6, c, (.08, .13, .30)); b2 = t.done(color=c, rough=.14, spec=.5, bump=(n, .0003)); A = np.linspace(0, 6.2832, 49); G = np.linspace(0, 1, 6); b.grid(np.stack([.0615 * G[:, None] * np.cos(A), .0615 * G[:, None] * np.sin(A), .050 + 0 * G[:, None] * A], 2), mat=1); t = M.T('jang_water'); p = t.pos(); w = t.end(t.n('ShaderNodeMixShader', {0: t.n('ShaderNodeFresnel', {'IOR': 1.33}) * 1.1, 1: t.n('ShaderNodeBsdfTransparent', {0: (.86, .92, .93)}), 2: t.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': .01, 'Normal': t.bump(t.noise(p, 40., 2), .0004)})})); o = b.obj('jang_bowl', [b2, w], angle=60); o.location = (l.location.x, l.location.y, lidtop(l) - .001)
def towel_mat(w, h):
    """물 빠진 소창 행주: 파란 줄 셋, 접어 박은 단, 물자국 테, 간장 자국, 말라 굳은 잔주름"""
    t = M.T('jang_towelm'); q = t.uv(); u, v, _ = t.xyz(q); no = lambda sc, d=5, r=.6, ds=0., o=0.: t.noise(t.map(q, 1., 0., (o, o * .7, 0.)), sc, d, r, ds); n, m, f = no(9.), no(38., 5, .65, 0., 3.), no(230., 3, .7, 0., 5.)
    k = t.mix(n.step(.32, .70), (.415, .402, .352), (.340, .320, .262)); k = t.mix(no(5., 6, .7, .6, 7.).step(.50, .72) * .50, k, (.250, .222, .162)); sl = t.noise(t.map(q, (900., 26., 1.)), 1., 3, .6) + t.noise(t.map(q, (26., 900., 1.)), 1., 3, .6); k = t.mul(k, t.gray(t.rng(sl, .7, 1.3, .86, 1.10)))          # 굵기가 고르지 않은 올
    e = t.math('MINIMUM', v, h - v) + (n - .5) * .003; st = (e - .0290).step(-.0008, .0008) * (e - .0400).step(.0008, -.0008) + (e - .0445).step(-.0006, .0006) * (e - .0480).step(.0006, -.0006) + (e - .0520).step(-.0006, .0006) * (e - .0555).step(.0006, -.0006); k = t.mix(st.clamp() * t.rng(m, .30, .66, .95, .55) * t.rng(no(6., 4, .6, 0., 11.), .35, .65, 1., .65), k, (.042, .090, .185))
    w1 = no(6.5, 6, .62, .8, 17.); td = t.math('ABSOLUTE', w1 - .56); k = t.mix(w1.step(.55, .60) * .30, k, (.205, .150, .088)); k = t.mix(td.step(.014, .002) * m.step(.3, .6) * .50, k, (.150, .098, .050))          # 젖었다 마른 테
    sp = (t.voro(t.map(q, 1., 0., (.13, .37, 0.)), 13.) + (m - .5) * .5).step(.17, .09); k = t.mix(sp * .60, k, (.120, .062, .030)); d = t.math('MINIMUM', t.math('MINIMUM', u, w - u), t.math('MINIMUM', v, h - v)); dg = d.step(.012, .0) * m.step(.35, .65); k = t.mix(dg * .42, k, (.205, .185, .145))
    al = t.math('SINE', (u + v) * 6.283 / .0046); ss = (d - .0078).step(-.0007, 0.) * (d - .0086).step(.0007, 0.); k = t.mix(ss * al.step(-.2, .3) * .55, k, (.150, .140, .125)); rg = lambda x: 1. - t.math('ABSOLUTE', x - .5) * 2.; cr = rg(no(26., 3, .5, .9, 21.)) ** 7. + rg(no(52., 3, .5, .7, 29.)) ** 7. * .5
    H = [(cr, .0011), (no(70., 4, .6, 0., 33.), .0009), (sl * .5 - ss * .8, .0006), (f, .0004)]; sh = t.bsdf(color=k, rough=.93, bump=H, spec=.12, sheen=.12); return t.end(t.lucent(sh, t.mul(k, (1.06, 1., .88)), t.rng(d, .0080, .0092, .16, .30)))
def towel(J, L):
    """행주: 열한 번째 독 뚜껑 가장자리에 걸쳐 널어 말린 것. 늘어진 꼴은 tex/jang/make_towel3.py의 천 계산(블렌더)에서 온다. 독·뚜껑 자리를 바꾸면 다시 돌린다"""
    d = np.load(os.environ.get('TOWEL') or C.OWN + '/jang/towel_v3.npz'); Q, x, y = d['V'].astype(float)[::2, ::2], d['x'][::2], d['y'][::2]; w, h = float(x[-1] - x[0]), float(y[-1]); X, Y = np.meshgrid(x - x[0], y); N = U(np.cross(np.gradient(Q, axis=0), np.gradient(Q, axis=1))); e = np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y)); hm = C.smooth(.0092 - e, 0, .0016)
    sd = np.where(np.minimum(X, w - X) < np.minimum(Y, h - Y), Y, X); pk = C.fbm(np.stack([sd * 95, e * 60, X * 0 + 4], 2), 2, 4) * 2; th = .00085 + hm * (.00075 + .00035 * pk); o_, i_ = Q + N * th[..., None], Q - N * np.minimum(th, .0014)[..., None]; uv = np.stack([X, Y], 2); b = C.B(3900); b.grid(o_, uv, flip=True); b.grid(i_, uv)
    ring = lambda A: np.concatenate([A[0, :-1], A[:-1, -1], A[-1, :0:-1], A[::-1, 0]]); tx, ty = U(np.gradient(Q, axis=1)), U(np.gradient(Q, axis=0)); out = np.zeros_like(Q); out[0] -= ty[0]; out[-1] += ty[-1]; out[:, 0] -= tx[:, 0]; out[:, -1] += tx[:, -1]; b.grid(np.stack([ring(o_), ring(Q + U(out + 1e-9) * .0012), ring(i_)]), np.stack([ring(uv)] * 3))
    r = np.random.default_rng(3901); R_ = ring(np.arange(Q.shape[0] * Q.shape[1]).reshape(Q.shape[:2])[..., None])[:, 0]; Pf, Of = Q.reshape(-1, 3), U(out + 1e-9).reshape(-1, 3); lo = R_[Pf[R_, 2] < np.quantile(Pf[:, 2], .45)]
    for k in range(9):          # 풀린 올: 아래쪽 자락에서 늘어진다
        i = int(r.choice(lo)) if k > 3 else int(lo[(len(lo) // 3 + k * 2) % len(lo)]); L_ = r.uniform(.008, .030); s = np.linspace(0, 1, 9)[:, None]; g = Of[i] * (1, 1, .2); p = Pf[i] - Of[i] * .002 + g * L_ * .55 * s * (1 - .5 * s) + A3([0, 0, -1.]) * L_ * s ** 1.6 + np.stack([np.sin(s[:, 0] * r.uniform(3, 8) + k), np.cos(s[:, 0] * r.uniform(3, 8) + k * 2), s[:, 0] * 0], 1) * .0022 * s; b.tube(p, .00042, 4, 1, False)
    b.obj('jang_towel', [towel_mat(w, h), M.plain('jang_towelth', (.32, .30, .25), .9)], angle=180)
def droppings(L, r):
    """뚜껑 위에 말라붙은 새똥 두 점"""
    m = M.plain('jang_ddong', (.52, .51, .46), .9, var=.2, spots=.3, bump=.001, sc=300.); d = M.plain('jang_ddong2', (.060, .062, .042), .85); b = C.B(3950)
    for i, a, q in ((17, 1.0, .42), (7, .3, .30)):
        o = L[i]; x, y, z = o.location.x + math.cos(a) * o['R'] * q, o.location.y + math.sin(a) * o['R'] * q, lidtop(o) + .0004
        for k in range(8): s = (.0085, .006, .0045, .0035, .003, .0022, .002, .0016)[k]; e = r.uniform(0, 6.28); w = (0, .008, .010, .015, .019, .022, .027, .030)[k]; b.blob((x + w * math.cos(e), y + w * math.sin(e) * .6, z), (s, s * r.uniform(.6, .95), .0011), 2, .22, 2.5, 0)
        b.blob((x + .001, y, z + .0008), (.0042, .0030, .0012), 2, .25, 2.5, 1)
    b.obj('jang_ddongs', [m, d], angle=180)
# ================================================================ 소쿠리
def euler_of(M):
    """회전행렬 → 도(x, y, z 차례). C.rot의 거꾸로"""
    return np.degrees([math.atan2(M[2, 1], M[2, 2]), math.asin(max(-1., min(1., -M[2, 0]))), math.atan2(M[1, 0], M[0, 0])])
def lay(pr, x, y, rot, sc, pick, R, Rm, H, sink, q=1., gap=.013):
    """채반 바닥에 하나씩 내려놓는다(채반 좌표). 테두리에서 gap 안으로 밀고, 바닥 기울기를 따라 눕히고, 바닥과 먼저 놓인 것 위에 얹는다. H = 지금까지 쌓인 높이(칸 4mm), sink 먼저 놓인 것에 파고들어도 되는 깊이. 돌려주는 것: 채반 자리, 세계 회전(도)"""
    PV = [C.verts(o) for o in pr]; fl = lambda a, b: .0038 + .030 * (np.hypot(a, b) / R) ** 4; out, ro = [], []; ix = lambda a: np.clip(((a + R) / .004).astype(int), 0, len(H) - 1)
    for i in range(len(x)):
        p = A3([x[i], y[i]]); M = C.rot(*rot[i]); V0 = PV[pick[i]] * sc[i]
        for _ in range(30):
            d = np.hypot(*p); sl = math.atan(.12 / R * (d / R) ** 3) if d > 1e-6 else 0.; ax = A3([p[1], -p[0]]) / max(d, 1e-6); K_ = A3([[0, 0, ax[1]], [0, 0, -ax[0]], [-ax[1], ax[0], 0]]); T_ = np.eye(3) + math.sin(sl) * K_ + (1 - math.cos(sl)) * K_ @ K_; V = V0 @ (T_ @ M).T; X = V[:, :2] + p; e = np.hypot(X[:, 0], X[:, 1]); j = e.argmax()
            if e[j] < R - gap: break
            p = p - X[j] / e[j] * (e[j] - R + gap + .0006)
        h = H[ix(X[:, 0]), ix(X[:, 1])]; k = h > 0; z = max((fl(X[:, 0], X[:, 1]) - V[:, 2]).max(), np.quantile((h - V[:, 2])[k], q) - sink if k.any() else -9.); np.maximum.at(H, (ix(X[:, 0]), ix(X[:, 1])), V[:, 2] + z); out.append((*p, z)); ro.append(euler_of(Rm @ T_ @ M))
    return A3(out), A3(ro)
def basket(c, R, name, r):
    """대나무 채반과 말리는 것(무말랭이와 붉은 고추)"""
    b = C.B(4000); g = np.arange(-R + .012, R - .006, .0145)
    for ax in (0, 1):
        for i, p in enumerate(g):
            L = math.sqrt(max(R * R - p * p, 0)); n = max(5, int(L * 2 / .007)); s = np.linspace(-L, L, n); z = .0020 * np.sin((s / .0145 + i + ax) * np.pi) * (1 if ax else -1) + .030 * (np.hypot(s, p) / R) ** 4; q = np.stack([s, np.full(n, p), z], 1) if ax == 0 else np.stack([np.full(n, p), s, z], 1); w = .0055 * r.uniform(.8, 1.15); f = np.zeros((n, 3)); f[:, 1 - ax if ax == 0 else 0] = w; f = np.where(np.arange(3) == (1 if ax == 0 else 0), w, 0.) * np.ones((n, 1)); b.add(np.stack([q - f, q + f], 1).reshape(-1, 3), C._grid_idx(n, 2)[:, ::(1 if ax == 0 else -1)], np.stack([np.repeat(s, 2), np.tile([0, .011], n)], 1), 0., r.random())
    A = np.linspace(0, 6.2832, 90)
    for dz, rr, k in ((.030, R + .003, .0052), (.040, R + .001, .0045), (.021, R - .001, .0045)): b.tube(np.stack([rr * np.cos(A), rr * np.sin(A), dz + .001 * np.sin(A * 7)], 1), k, 7, 0, False, wob=.08)
    for a in np.arange(0, 6.28, .115): e = A3([math.cos(a), math.sin(a), 0]); tt = np.linspace(0, 6.2832, 9); b.tube(e * R + np.outer(np.cos(tt) * .0085, e) + np.outer(np.sin(tt) * .0135, (0, 0, 1.)) + (0, 0, .031) + np.outer(tt * .0010, (-e[1], e[0], 0)), .0011, 3, 0, False)
    t = M.T('jang_bamboo'); p = t.objco(); u, v, _ = t.xyz(t.uv()); n = t.noise(t.vec(u * 14., v * 500., t.attr('rnd') * 9.), 1., 4, .6); k = t.mix(n.step(.3, .7), (.43, .29, .125), (.30, .185, .075)); k = t.mul(k, t.gray(t.rng(t.attr('rnd'), 0., 1., .72, 1.15, False))); k = t.mix(t.noise(p, 14., 5, .7).step(.55, .75) * .5, k, (.14, .095, .055)); o = b.obj(name, [t.done(color=k, rough=.5, bump=(n, .0006))], angle=60); o.location = c; tl = (4., -3., 25.); o.rotation_euler = [math.radians(a) for a in tl]; Rm = C.rot(*tl)
    mm = M.plain('jang_mu', (.56, .47, .30), .75, var=.35, spots=.2, sss=.05, sc=120.); pr = []
    for i in range(5): q = C.B(4100 + i); tt = np.linspace(0, 1, 7); q.tube(np.stack([(tt - .5), .16 * np.sin(tt * 3 + i) * (1 + i * .2), .10 * np.sin(tt * 4 + i * 2)], 1), .085 * (1 + .35 * np.sin(tt * 9 + i)), 5, 0, True, squash=.6); pr.append(q.obj(f'jang_mup{i}', [mm]))
    n = 420; a = r.uniform(0, 6.28, n); q = R * .86 * np.sqrt(r.random(n)); x, y = q * np.cos(a), q * np.sin(a); K = (x * .5 + y * .86) < .035; x, y = x[K], y[K]; n = len(x); r.random(n); rt = np.stack([r.normal(size=n) * 11, r.normal(size=n) * 11, r.uniform(0, 360, n)], 1); sc = r.uniform(.026, .046, n); pk = np.random.default_rng(4).integers(0, 5, n); H = np.zeros((int(2 * R / .004) + 2,) * 2); W_, rt = lay(pr, x, y, rt, sc, pk, R, Rm, H, .002, .62); C.scatter('jang_mumal', pr, W_ @ Rm.T + c, rt, sc, pk)
    cm = M.plain('jang_drych', (.150, .010, .007), .26, var=.6, spots=.3, coat=.3, bump=.0016, sc=45.); sm = M.plain('jang_drst', (.28, .22, .10), .7); pr = []
    for i in range(5):
        q = C.B(4200 + i); tt = np.linspace(0, 1, 16); cv = np.stack([(tt - .5), (.05 + .055 * i) * np.sin(tt * 3.1) * (-1) ** i, .02 * np.sin(tt * 5 + i)], 1); q.tube(cv, .068 * np.sin(np.pi * np.clip(tt * .84 + .13, 0, 1)) ** .6 * (1 + .12 * np.sin(tt * 23 + i)), 9, 0, True, wob=.12, squash=.7); q.tube(A3([cv[0], cv[0] + (-.05, .01, .02), cv[0] + (-.17, .05 * (-1) ** i, .012)]), [.045, .018, .015], 6, 1); pr.append(q.obj(f'jang_chp{i}', [cm, sm]))
    n = 90; a = r.uniform(0, 6.28, n); q = R * .84 * np.sqrt(r.random(n)); x, y = q * np.cos(a), q * np.sin(a); K = (x * .5 + y * .86) > .045; x, y = x[K], y[K]; n = len(x); r.random(n); rt = np.stack([r.normal(size=n) * 5, r.normal(size=n) * 3, r.uniform(0, 360, n)], 1); sc = r.uniform(.075, .105, n); pk = np.random.default_rng(5).integers(0, 5, n); W_, rt = lay(pr, x, y, rt, sc, pk, R, Rm, H, .004, .60, .017); C.scatter('jang_chilis', pr, W_ @ Rm.T + c, rt, sc, pk)
# ================================================================ 국화
def mums(c, R, H, name, col, n, r, seed):
    """서리 맞은 작은 국화 한 무더기: 줄기가 벌어지고 몇 송이는 시듦"""
    t = M.T(name + '_pet'); u, v, _ = t.xyz(t.uv()); rr = t.orand(); k = t.mix(v.step(.0, 1.), t.mul(col, (.80, .72, .8)), col); k = t.mix(rr.step(.68, .92) * v.step(.2, 1.), k, (.26, .165, .085)); k = t.mul(k, t.gray(t.rng(t.attr('rnd'), 0., 1., .78, 1.12, False))); k = t.mix(t.noise(t.pos(), 380., 2, .8).step(.52, .72) * v.step(.5, 1.) * .35, k, (.70, .72, .74)); pm = t.end(t.lucent(t.bsdf(color=k, rough=.6, spec=.25), k, .35)); ce = M.plain('jang_mumc', (.46, .24, .025), .85, bump=.002, sc=300.); gr = grass_mat('jang_mumleaf', (.045, .060, .022), (.060, .095, .030), (.12, .085, .04), .22, .5); pr = []
    for i in range(4):
        b = C.B(seed + i)
        for lay, (m, L, up) in enumerate(((17, 1., .15 + .1 * i), (13, .82, .55 + .1 * i), (8, .58, .95))):
            for q in range(m): a = q / m * 6.283 + lay * .2 + r.normal() * .06; l = L * r.uniform(.86, 1.06); s = np.linspace(0, 1, 6); an = up * (1 - .4 * s) + r.normal() * .10 - (.5 * s ** 2 * (i == 3)) * 2.; x = .12 + np.cumsum(np.cos(an)) / 6 * l * .88; z = np.cumsum(np.sin(an)) / 6 * l * .88; w = l * .135 * np.sin(np.pi * (s * .78 + .16)) ** .6; V = np.stack([np.stack([x, -w, z + w * .35], 1), np.stack([x, w * 0, z], 1), np.stack([x, w, z + w * .35], 1)], 1) @ C.rot(0, 0, math.degrees(a)).T; b.add(V.reshape(-1, 3), C._grid_idx(6, 3), np.stack([np.tile([0, .5, 1], 6), np.repeat(s, 3)], 1), 0., r.random())
        b.blob((0, 0, .06), (.17, .17, .12), 2, .1, 5., 1); b.tube(A3([[0, 0, .02], [.02, 0, -.6], [.0, .05, -1.4]]), .035, 5, 2, False); pr.append(b.obj(f'{name}_f{i}', [pm, ce, gr], angle=180))
    a = r.uniform(0, 6.283, n); q = np.sqrt(r.random(n)); x, y = R * q * np.cos(a), R * q * np.sin(a); z = H * (1 - .62 * q ** 2.4) * (1 - .30 * r.random(n) ** 2.5); C.scatter(name, pr, np.stack([c[0] + x, c[1] + y, c[2] + z], 1), np.stack([-np.sin(a) * q * 42 + r.normal(size=n) * 15, np.cos(a) * q * 42 + r.normal(size=n) * 15, r.uniform(0, 360, n)], 1), r.uniform(.015, .025, n), seed=seed); b = C.B(seed + 9)
    for i in range(n):
        if i % 2 == 0: s = np.linspace(0, 1, 6)[:, None]; e = A3([x[i], y[i], z[i]]); b.tube(e * (1, 1, 0) * (.15 + .85 * s ** 1.2) + A3([0, 0, 1.]) * z[i] * s + r.normal(size=3) * .004 * s, .0016, 4, 1, False)
        for _ in range(9):
            f = r.uniform(.12, .93); w0 = A3([x[i] * (.2 + .8 * f), y[i] * (.2 + .8 * f), z[i] * f]) + r.normal(size=3) * .012; L = r.uniform(.028, .052); s = np.linspace(0, 1, 9); w = L * .34 * np.sin(np.pi * s ** 1.1) ** .7 * (1 - .42 * (np.sin(s * 24) > .1)); V = np.stack([np.stack([s * L, -w, w * .3], 1), np.stack([s * L, w * 0, -.3 * L * s ** 2], 1), np.stack([s * L, w, w * .3], 1)], 1).reshape(-1, 3) @ (C.rot(0, 0, r.uniform(0, 360)) @ C.rot(0, r.uniform(-20, 65), 0)).T; b.add(V + w0, C._grid_idx(9, 3), np.stack([np.tile([0, .5, 1], 9), np.repeat(s, 3)], 1), 0., r.random())
    o = b.obj(name + '_l', [gr, wood_mat('jang_mumst', (.10, .085, .04), (.17, .12, .06), 40.)], angle=180); o.location = c
# ================================================================ 내려앉은 것
def lie(V, k):
    """낙엽을 눕힌다: 잎이 놓인 면을 눕히고 말린 높이를 k배로 줄인다"""
    if k >= 1.: return V
    q = np.c_[V[:, :2], np.ones(len(V))]; z = V[:, 2] - q @ np.linalg.lstsq(q, V[:, 2], rcond=None)[0]; return np.c_[V[:, :2], z * k]
def bits(J, L, top):
    r = np.random.default_rng(91); lm = leaf_mat('jang_leaf', .15, .7, .5); b = C.B(5000)
    def put(x, y, z, big=False, cell=None, tl=9, flat=1.): V, F, uv, e = leaf_geo(r.uniform(.09, .125), int(r.choice((0, 1, 3, 5, 7, 8, 9, 10, 12, 13, 15))) if cell is None else cell, r, r.uniform(.3, 1.) if not big else 1.8, r.uniform(0, .3), r.uniform(-.4, .7), r.uniform(-.6, .6), .04, int(r.integers(0, 2))); V = V - A3([0, .055, 0]); V = lie(V, flat); V = V @ C.rot(r.normal() * tl, r.normal() * tl, r.uniform(0, 360)).T; V[:, 2] -= np.quantile(V[:, 2], .05); b.add(V + (x, y, z + .001), F, uv, e, r.random())
    for i, c in ((1, 1), (2, 5), (8, 8), (10, 0), (11, 9), (17, 3), (3, 12), (19, 10)):
        if i in L and i not in (2, 14): o = L[i]; a = r.uniform(0, 6.28); d = o['R'] * .30; put(*((-5.02, -6.42, ZT + float(top(A3([-5.02]), A3([-6.42]))[0])) if i == 11 else (o.location.x + d * math.cos(a), o.location.y + d * math.sin(a), lidtop(o))), False, c, 5)          # 11번 뚜껑에는 행주가 있어 잎은 독 사이 바닥에
    k = 0
    while k < 30:
        x, y = r.uniform(X0 + .1, X1 - .07), r.uniform(Y0 + .1, Y1 - .07)
        if all(math.hypot(x - j.x, y - j.y) > j.prof[0, 0] + .035 for j in J) and math.hypot(x + 4.53, y + 5.5) > .2 and math.hypot(x + 4.66, y + 6.36) > .16 and math.hypot(x + 4.52, y + 6.06) > .2: put(x, y, ZT + float(top(A3([x]), A3([y]))[0]), r.random() < .3, None, 3., .26); k += 1
    b.obj('jang_leaves', [lm], angle=180); dry = grass_mat('jang_dry', (.16, .115, .055), (.40, .30, .15), (.48, .38, .22)); gr = bpy.data.materials['jang_mumleaf']; b = C.B(5100)
    r2 = np.random.default_rng(92); near = lambda p: min((q.g(p[None])[0] for q in top.RK if np.abs(p - q.c).max() < q.R + .05), default=9.)
    def crack(east):
        """둘레돌 사이 흙이 고일 만한 틈: 자리는 비었고 바로 밑과 옆은 돌"""
        for _ in range(400):
            o_ = r2.uniform(-.020, .002); z = r2.uniform(.05, .19); p = A3([X1 + o_, r2.uniform(Y0 + .1, Y1 - .05), z]) if east else A3([r2.uniform(X0 + .1, X1 - .05), Y1 + o_, z])
            if near(p) > 1.03 and near(p - (0, 0, .018)) < 1.02 and near(p + ((.02, 0, .03) if east else (0, .02, .03))) > 1.03: return p
    for i in range(34):
        s = r.random(); w = s < .35; x, y = ((X1, r.uniform(Y0, Y1)) if s < .35 else (r.uniform(X0, X1), Y1) if s < .6 else (X1 + .02, r.uniform(Y0, Y1)) if s < .8 else (r.uniform(X0, X1), Y1 + .03)); s < .6 and r.random(); n = int(r.integers(7, 22))
        if s < .6:          # 돌 틈에 뿌리를 둔 풀: 위로 솟았다가 바깥으로 늘어진다
            blades(C.B(0), n, r, (.04, .17), .0022, .02, (.1, 1.1), int(r.random() < .3)); p = crack(w)
            if p is None: continue
            with b.at(p - (0, 0, .012), rx=0 if w else -16, ry=16 if w else 0): blades(b, max(7, n), r2, (.035, .12), .0017, .008, (.02, .55), int(r2.random() < .3))
        else:
            x, y = (X1 + .072, y) if s < .8 else (x, Y1 + .072)
            with b.at((x, y, float(gz(A3([x]), A3([y]))[0]) - .004)): blades(b, n, r, (.04, .17), .0022, .02, (.1, 1.1), int(r.random() < .3))
    for i in range(16): 
        x, y = r.uniform(X0 + .1, X1), r.uniform(Y0 + .1, Y1)
        if all(math.hypot(x - j.x, y - j.y) > j.prof[0, 0] + .015 for j in J) and math.hypot(x + 4.52, y + 5.8) > .52:
            with b.at((x, y, ZT - .004)): blades(b, 9, r, (.03, .09), .002, .012, (.2, 1.2), 0)
    b.obj('jang_grass', [dry, gr], angle=180)
def build():
    J, L, top = jars(); r = np.random.default_rng(8); basket((-4.53, -5.50, ZT + .018), .185, 'jang_sokuri', r); z = lambda x, y: float(gz(A3([x]), A3([y]))[0]); mums((-5.72, -4.94, z(-5.72, -4.94)), .27, .40, 'jang_mumY', (.50, .27, .016), 130, r, 6000); mums((-6.62, -4.80, z(-6.62, -4.8)), .30, .46, 'jang_mumP', (.25, .055, .145), 120, r, 6100); mums((-4.52, -7.86, z(-4.52, -7.86)), .22, .34, 'jang_mumY2', (.50, .27, .018), 70, r, 6200); bits(J, L, top)
