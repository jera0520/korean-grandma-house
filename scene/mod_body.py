"""mod_body.py — 휴대폰을 든 사람. 카메라에는 안 보이고 그림자와 유리·텔레비전 반사에만 나온다.
camera.json(폰 자리·방향·몸 자리)과 steps.json(발 디딤)으로 프레임마다 자세를 셈해 PC2로 저장하고 메시 캐시로 튼다."""
import bpy, json, math, os, struct, hashlib, numpy as np
from lib import core as C, mats as M
H = os.path.dirname(os.path.abspath(__file__)); PC = H + '/tex/body/body.pc2'; U = C.unit
def ik(a, c, l1, l2, pole):
    """두 마디 관절: a→c 사이에서 꺾이는 자리"""
    d = c - a; L = np.linalg.norm(d, axis=1, keepdims=True); n = d / np.maximum(L, 1e-6); L = np.minimum(L, (l1 + l2) * .999); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = np.sqrt(np.maximum(l1 * l1 - x * x, 1e-6)); p = pole - n * (pole * n).sum(1, keepdims=True); return a + n * x + U(p) * h
def cap(rings, k=14):
    """마디 하나의 본: rings [(길이 자리 0~1, 옆 반지름, 앞뒤 반지름)…] → 점(길이, 옆, 앞뒤)과 면"""
    a = np.linspace(0, 2 * np.pi, k, endpoint=False); P = np.array([[(t, rx * math.cos(q), ry * math.sin(q)) for q in a] for t, rx, ry in rings]).reshape(-1, 3); n = len(rings); i = np.arange(n - 1)[:, None] * k; j = np.arange(k)[None]; F = np.stack([i + j, i + (j + 1) % k, i + k + (j + 1) % k, i + k + j], 2).reshape(-1, 4); return P, F
def rnd(r0, r1, n=4, sq=1., ov=.0):
    """끝이 둥근 관. ov: 끝이 마디 밖으로 나오는 비율"""
    s = [math.sin(q) for q in np.linspace(.12, math.pi / 2, n)]; c = [1 - math.cos(q) for q in np.linspace(.12, math.pi / 2, n)]; R = [(-ov * (1 - q), r0 * p, r0 * p * sq) for p, q in zip(s, c)]; R += [(t, r0 + (r1 - r0) * t, (r0 + (r1 - r0) * t) * sq) for t in (.33, .66)]; R += [(1 + ov * (1 - q), r1 * p, r1 * p * sq) for p, q in zip(s[::-1], c[::-1])]; return R
def pose():
    J = json.load(open(H + '/camera.json')); S = json.load(open(H + '/steps.json')); F = J['frames']; fps = J['fps']; n = len(F); t = np.arange(n) / fps; p = np.array([f['p'] for f in F]); q = np.array([f['q'] for f in F]); b = np.array([f['b'] for f in F]); w, x, y, z = q.T
    f = U(np.stack([-2 * (x * z + w * y), -2 * (y * z - w * x), -(1 - 2 * (x * x + y * y))], 1)); fh = U(f * [1, 1, 0]); rt = np.stack([fh[:, 1], -fh[:, 0], fh[:, 0] * 0], 1); up = np.tile([0, 0, 1.], (n, 1)); sit = np.array([k['s'] for k in F])[:, None]; cr = np.array([k['c'] for k in F])[:, None]
    sm = lambda v, k=9: np.stack([np.convolve(np.pad(v[:, i], k // 2, mode='edge'), np.ones(k) / k, 'valid') for i in range(v.shape[1])], 1); fh, rt = U(sm(fh, 13)), U(sm(rt, 13)); fl = b[:, 2:]
    eye = p - f * .30 + up * .02 - rt * .02; head = eye - fh * .07 + up * .03; pel = np.concatenate([b[:, :2], fl], 1) - fh * (.10 * sit + .14 * cr) + up * (.93 - .81 * sit - .55 * cr); neck = head - up * .15 - fh * .03; chest = pel + (neck - pel) * .72
    sh = {s: neck - up * .06 + rt * .19 * g + (pel - neck) * .04 for s, g in (('L', -1), ('R', 1))}; hand = {'R': p - f * .015 + rt * .045 - up * .055}      # 오른손만 폰을 든다. 왼팔은 늘어뜨리고(걸음 따라 흔들림) 앉으면 무릎에 얹는다
    # 발
    foot, yaw = {}, {}
    for s, g in (('L', -1), ('R', 1)):
        K = [k for k in S if k['foot'] == s]; P0 = np.concatenate([b[:, :2], fl], 1) + fh * (.30 * sit + .02) + rt * g * (.16 * sit + .10); O = P0.copy(); hd = np.arctan2(fh[:, 1], fh[:, 0])
        for i, k in enumerate(K):
            nx = K[i + 1]['t'] if i + 1 < len(K) else 1e9; a = k['t']; m = (t >= a) & (t < nx); O[m] = k['p']; hd[m] = k['yaw']
            pv = np.array(K[i - 1]['p']) if i else None; sw = min(.42, (a - (K[i - 1]['t'] if i else a - .5)) * .6); m = (t >= a - sw) & (t < a); u = ((t[m] - a + sw) / sw)[:, None]; e = u * u * (3 - 2 * u); fr = pv if pv is not None else P0[m]; O[m] = fr + (np.array(k['p']) - fr) * e + np.array([0, 0, .09]) * np.sin(np.pi * u)
        foot[s] = O + up * .09; yaw[s] = np.unwrap(hd)
    T = []        # (시작점, 끝점, 옆 방향, 본, 재질)
    jk = [(-.09, .10, .08), (-.08, .195, .15), (-.02, .212, .165), (.05, .214, .165), (.2, .20, .155), (.45, .198, .155), (.68, .212, .15), (.83, .205, .13), (.92, .165, .11), (.98, .105, .09), (1.10, .088, .085), (1.115, .05, .05)]; T += [(pel - up * .06, neck, rt, jk, 0)]; hr = [(-.04, .03, .03)] + [(.5 - .5 * math.cos(a), .099 * math.sin(a) ** .8, .116 * math.sin(a) ** .8) for a in np.linspace(.3, 2.95, 9)]; T += [(head - up * .13, head + up * .13, rt, hr, 1), (neck - up * .03, head - up * .05, rt, rnd(.055, .055), 2)]
    sat = np.clip(np.maximum(sit, cr) * 1.4, 0, 1); sat = sat * sat * (3 - 2 * sat); swing = np.clip(((foot['R'] - foot['L']) * fh).sum(1, keepdims=True), -.5, .5); swing = sm(np.repeat(swing, 3, 1), 9)[:, :1]
    for s, g in (('L', -1), ('R', 1)):
        hip = pel + rt * g * .095; kn = ik(hip, foot[s], .44, .43, fh + rt * g * (1.6 * sit + .5 * cr + .12)); hd = np.stack([np.cos(yaw[s]), np.sin(yaw[s]), yaw[s] * 0], 1); sd = np.stack([hd[:, 1], -hd[:, 0], hd[:, 0] * 0], 1); T += [(hip, kn, rt, rnd(.092, .066, ov=.1), 3), (kn, foot[s], rt, rnd(.066, .058, ov=.08), 3), (foot[s] - hd * .09 - up * .045, foot[s] + hd * .19 - up * .05, sd, rnd(.045, .043, sq=.85, ov=.08), 4)]
        if s == 'L': hand[s] = (sh[s] - up * .485 - rt * .095 + fh * (.06 + swing * .42)) * (1 - sat) + (kn + up * .085 + fh * .02) * sat; po = (-fh - rt * .45) * (1 - sat) + (-rt * .9 - up * .4) * sat
        else: po = -up * .75 + rt * .85 - fh * .15
        el = ik(sh[s], hand[s] - (f * .02 if s == 'R' else 0), .29, .27, po); T += [(sh[s], el, fh, rnd(.070, .058, ov=.12), 0), (el, hand[s], fh, rnd(.057, .044, ov=.1), 0), (hand[s] - (hand[s] - el) * .10, hand[s] + (hand[s] - el) * (.22 if s == 'R' else .28), f if s == 'R' else rt, rnd(.040, .032, sq=.6, ov=.2), 2)]
    ph = np.stack([w * 0 + 1, w * 0, w * 0], 1); r3 = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y)], 1); u3 = np.cross(-f, r3) * 1.; T += [(p - f * .006 - u3 * .078, p - f * .006 + u3 * .078, r3, [(0, .001, .001), (.002, .034, .004), (.04, .037, .0045), (.96, .037, .0045), (.998, .034, .004), (1, .001, .001)], 5)]
    return n, T
def bake():
    n, T = pose(); V, F, I, k0 = [], [], [], 0
    for a, c, side, ring, m in T:
        P, f = cap(ring, 16 if m != 5 else 4); d = c - a; e1 = U(side - U(d) * (side * U(d)).sum(1, keepdims=True)); e2 = np.cross(U(d), e1); V.append(a[:, None] + d[:, None] * P[None, :, :1] + e1[:, None] * P[None, :, 1:2] + e2[:, None] * P[None, :, 2:]); F.append(f + k0); I += [m] * len(f); k0 += len(P)
    V = np.concatenate(V, 1).astype('<f4'); os.makedirs(os.path.dirname(PC), exist_ok=True)
    with open(PC + '.tmp', 'wb') as g: g.write(struct.pack('<12siiffi', b'POINTCACHE2\0', 1, V.shape[1], 0., 1., n)); g.write(V.tobytes())
    os.replace(PC + '.tmp', PC); np.savez(PC[:-4] + '.npz', V0=V[0], F=np.concatenate(F), I=np.array(I), key=key()); return V
def key(): return hashlib.md5(open(H + '/camera.json', 'rb').read() + open(H + '/steps.json', 'rb').read() + open(os.path.abspath(__file__).replace('.pyc', '.py'), 'rb').read()).hexdigest()
def build():
    z = PC[:-4] + '.npz'
    if not (os.path.exists(z) and os.path.exists(PC) and str(np.load(z)['key']) == key()): bake()
    d = np.load(z); b = C.B(1); b.add(d['V0'], [d['F']], mat=d['I']); mt = [M.cloth('body_jacket', (.025, .032, .05), rough=.75), M.plain('body_hair', (.012, .010, .009), .5), M.plain('body_skin', (.42, .24, .16), .5, sss=.1), M.cloth('body_pants', (.03, .035, .05)), M.plain('body_shoe', (.35, .34, .32), .7), M.plain('body_phone', (.02, .02, .022), .2)]
    o = b.obj('body', mt, angle=80); o.visible_camera = bool(os.environ.get('BODY_SEE'));       # 모양을 볼 때만 BODY_SEE=1
    m = o.modifiers.new('움직임', 'MESH_CACHE'); m.cache_format = 'PC2'; m.filepath = PC; m.interpolation = 'LINEAR'; m.play_mode = 'SCENE'; m.frame_start = 1.; m.frame_scale = 1.; m.forward_axis = 'POS_Y'; m.up_axis = 'POS_Z'
