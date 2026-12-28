#!/usr/bin/env python3
"""phone.py — 깨끗한 렌더(선형 EXR)를 휴대폰이 찍은 것처럼 바꾼다. 우리가 쓴 코드(원리는 gary-hometown-3d의 post/README.md 설명을 읽고 배움).
  look <in.exr> <out.jpg> [--ev x]                    한 장을 저절로 밝기 맞춰 보기(미리보기)
  meter <EXR폴더> <ae.json>                            프레임마다 밝기·흰색 재고 휴대폰처럼 늦게 따라가게 하기
  frames <EXR폴더> <PNG폴더> --ae ae.json [-j 4]        본편 프레임
  sheet <폴더> <out.jpg> [--cols 6] [--w 270]           한 장에 모아 보기"""
import os, sys, json, math, glob, re
import numpy as np, cv2
cv2.setNumThreads(3)
def layers(p):
    """EXR 한 장의 층 이름 → 배열(여러 겹이면 'ViewLayer.Combined' 같은 이름)"""
    import OpenEXR
    with OpenEXR.File(str(p)) as f:
        o = {}
        for part in f.parts:
            for k, c in part.channels.items(): o[k] = np.asarray(c.pixels, 'f4')
        return o
def read(p, z=False):
    """선형 색(h,w,3). z=True면 (색, 깊이)"""
    o = layers(p); k = next((k for k in o if k.split('.')[-1] in ('RGB', 'RGBA', 'Combined') and o[k].ndim == 3), None)
    if k: x = o[k][..., :3]
    else: q = {k.split('.')[-1]: k for k in o if 'Depth' not in k and 'Z' != k.split('.')[-1]}; x = np.stack([o[q[c]] for c in 'RGB'], -1)
    x = np.nan_to_num(x, nan=0., posinf=1e4)
    if not z: return x
    q = str(p)[:-4] + '_z.exr'; o = layers(q) if os.path.exists(q) else o; d = next((o[k] for k in o if 'Depth' in k or k.split('.')[-1] == 'Z'), None); return x, (None if d is None else d.reshape(x.shape[:2]))
LW = np.array([.2126, .7152, .0722], 'f4')
def warp(x, X, Y, border=cv2.BORDER_REFLECT):
    """밝기 차가 큰 테두리에서 검은 줄이 안 생기게, 눌러 놓은 값으로 옮겨 그리고 되돌린다"""
    return np.expm1(np.maximum(cv2.remap(np.log1p(x * 8), X, Y, cv2.INTER_CUBIC, borderMode=border), 0)) / 8
def blur(x, s): return cv2.GaussianBlur(x, (0, 0), max(s, .01), borderType=cv2.BORDER_REFLECT)
# ---- 밝기 재기: 가운데를 더 보고, 아주 밝은 곳(창밖)은 덜 본다 ----
def meter(x, key=.165):
    Y = x @ LW; h, w = Y.shape; yy, xx = np.mgrid[0:h, 0:w]; W = np.exp(-((xx / w - .5) / .34) ** 2 - ((yy / h - .52) / .36) ** 2) + .22; L = np.log2(np.maximum(Y, 1e-5)); m = (W * L).sum() / W.sum()
    for _ in range(4): q = np.clip(L, m - 4.2, m + 1.9); m = (W * q).sum() / W.sum()
    ev = math.log2(key) - m; hot = (W * (Y * 2 ** ev > 5.)).sum() / W.sum(); return ev - min(.8, hot * 2.6)                                                          # 창밖이 너무 날아가면 조금 눌러 준다
def white(x, ev, k=.62):
    """휴대폰 흰색 맞추기: 회색에 가까운 면들의 색을 모아 빛 색을 어림하고 그 k만큼을 뺀다. 불빛처럼 아주 노란 빛은 덜 뺀다"""
    y = x * 2 ** ev; Y = y @ LW; c = y / np.maximum(Y[..., None], 1e-4); sat = np.abs(np.log2(np.maximum(c, 1e-3))).max(-1); W = np.clip((Y - .02) / .1, 0, 1) * np.clip((3.2 - Y) / 1.5, 0, 1) * np.exp(-(sat / SW) ** 2) * (Y + .08) ** YP
    if W.sum() < 300: return np.ones(3)
    g = np.exp((np.log(np.maximum(c, 1e-3)) * W[..., None]).sum((0, 1)) / W.sum()); g = np.clip(g / g[1], .55, 1.75); g = g ** (k * np.clip(1.25 - .55 * abs(math.log2(g[0] / g[2])), .45, 1.)); return (1 / g) / float((1 / g) @ LW)
BLACK = .15
KEEP = .8; SW = .70; YP = .7; CS = (1.32, .45, .62)
EV = np.array([-10, -8, -7, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6.]); CODE = np.array([0, .002, .005, .012, .027, .057, .112, .200, .326, .488, .676, .856, .964, .996, 1., 1.])
def tone(Y, lift=0.): e = np.log2(np.maximum(Y, 1e-6) / .18); return np.interp(e, EV, CODE)
def small(x, n=360.):
    k = min(1., n / max(x.shape[:2])); return x if k == 1. else cv2.resize(x.astype('f4'), None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
def black(x, ev, wb, t=BLACK):
    """검은 점: 작게 그려 가장 어두운 5%의 밝기를 재고, 그것이 t(실물 사진의 값)가 되게 얼마나 내릴지"""
    k = 270. / max(x.shape[:2]); q = cv2.resize(x.astype('f4'), None, fx=k, fy=k, interpolation=cv2.INTER_AREA); c, b = np.percentile(render(q, ev, wb, bp=0., lens=False) @ LW, (1, 5)); return float(np.clip(min((b - t) / (1 - t), c - .025), 0, .16))
SHP = (.40, .04, .010, .020)      # 선명화: 가는 결, 굵은 결, 어두운 테 한도, 밝은 테 한도. 12-26 14:45에 (.75, .13, .032, .05)에서 낮춤 — 윤곽 둘레 테가 실물 휴대폰 사진(밝은 쪽 4, 어두운 쪽 2)의 두세 배였고 이름 가린 고르기에서 여덟 번 다 꼴찌였다. 밝기·그늘·색은 23:32 판 그대로
def render(x, ev, wb=(1, 1, 1), noise=0., seed=0, shadow=.36, high=.30, sat=.98, lens=True, bp=None):
    """x 선형 → 0~1 화면 값. shadow 그늘 끌어올림, high 하늘 누르기, noise 감도(어두울수록 큼)"""
    h, w = x.shape[:2]; s = max(h, w) / 1350.; bp = black(x, ev, wb) if bp is None else bp; x = x * np.asarray(wb, 'f4') * 2. ** ev
    if lens:
        yy, xx = np.mgrid[0:h, 0:w].astype('f4'); cx, cy = (xx + .5 - w / 2) / (w / 2), (yy + .5 - h / 2) / (h / 2); r2 = (cx * cx * (w / h) ** 2 + cy * cy) / (1 + (w / h) ** 2); k = .006
        X = np.stack([warp(x[..., c], (cx * (1 - k + k * r2 + d * r2) * w / 2 + w / 2 - .5), (cy * (1 - k + k * r2 + d * r2) * h / 2 + h / 2 - .5)) for c, d in ((0, .0006), (1, 0), (2, -.0006))], -1); x = np.maximum(X, 0) * (2 ** (-.32 * r2))[..., None]
    g = np.minimum(x, 14.); x = x * .982 + blur(g, 9 * s) * .010 + blur(g, 42 * s) * .005 + blur(g, 170 * s) * .003                                                       # 밝은 곳이 번짐
    if noise > 0:
        r = np.random.default_rng(seed); n = r.normal(size=x.shape).astype('f4'); n = blur(n, .55) * 1.6; x = np.maximum(x + n * np.sqrt(np.maximum(x, 0) * 2.2e-4 + 6e-6) * noise * np.array([1.5, .85, 1.7], 'f4'), 0)
    Y = np.maximum(x @ LW, 1e-6); L = np.log2(Y / .18); z = cv2.resize(L.astype('f4'), (max(8, w // 4), max(8, h // 4)), interpolation=cv2.INTER_AREA); R = int(max(z.shape) * .05); q = (2 * R + 1,) * 2; m = cv2.blur(z, q); v = cv2.blur(z * z, q) - m * m; a = v / (v + .18); b = m - a * m; B = cv2.resize(cv2.blur(a, q), (w, h)) * L + cv2.resize(cv2.blur(b, q), (w, h))      # 큰 덩어리 밝기
    d = np.where(B < 0, -B * shadow * np.clip((B + 7.5) / 4.5, 0, 1), -np.maximum(B - .6, 0) * high); T = tone(Y * 2 ** d); C = x / Y[..., None]; lin = np.where(T <= .04045, T / 12.92, ((T + .055) / 1.055) ** 2.4); hl = np.clip((np.log2(np.maximum(Y * 2 ** d, 1e-6) / .18) - 2.5) / 2.4, 0, 1); hl = hl * hl * (3 - 2 * hl); o = lin[..., None] * (1 + (C - 1) * (sat * np.clip(CS[0] - T * CS[1], CS[2], 1.05) * (1 - .86 * hl))[..., None])      # 아주 밝은 곳은 색이 빠져 하얘진다
    
    mx = np.maximum(o.max(-1), 1e-6)[..., None]; over = np.maximum(mx - 1, 0); keep = o / np.maximum(mx, 1.); wash = o + (1 - o) * np.clip(over * .8, 0, 1); kk = KEEP * (1 - hl)[..., None]; o = np.clip(np.clip(o, 0, 1) * (1 - kk) * .5 + np.clip(wash, 0, 1) * (1 - kk) * .5 + keep * kk, 0, 1); o = np.where(o <= .0031308, 12.92 * o, 1.055 * np.power(np.maximum(o, 1e-8), 1 / 2.4) - .055); y = o @ LW; u = (y - blur(y.astype('f4'), .9 * s)) * SHP[0] + (y - blur(y.astype('f4'), 3. * s)) * SHP[1]; lim = np.where(u < 0, SHP[2], SHP[3]); u = lim * np.tanh(u / lim); o = o + u[..., None]; y = np.maximum(o @ LW, 1e-3); u = (y - bp) / (1 - bp); u = .5 * (u + np.sqrt(u * u + (bp * .3) ** 2)); o = o * (u / y)[..., None]; return np.clip(o * (1 - .007) + .007, 0, 1)
def save(p, o, q=93): os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True); cv2.imencode(p[-4:], (o[..., ::-1] * 255 + np.random.default_rng(1).random(o.shape) * .9).astype('u1'), [cv2.IMWRITE_JPEG_QUALITY, q] if p.endswith('jpg') else [cv2.IMWRITE_PNG_COMPRESSION, 2])[1].tofile(p)
# ---- 카메라가 도는 동안의 흐림과 센서 읽기 기울기(카메라 길에서 셈한다) ----
CAM = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scene', 'camera.json'); READOUT = .011; OVER = 1.03      # 센서를 위에서 아래로 읽는 시간(초), 본편은 가장자리를 3% 넓게 그려 잘라 쓴다
def shutter(ev): return float(np.clip(2. ** (ev + .4) / 1200., 1 / 2000., 1 / 48.))
class Cam:
    def __init__(s, path=CAM):
        J = json.load(open(path)); s.fps = J['fps']; s.q = np.array([f['q'] for f in J['frames']]); s.p = np.array([f['p'] for f in J['frames']]); s.n = len(s.q)
    def R(s, t):
        x = np.clip(t * s.fps, 0, s.n - 1.001); i = int(x); a, b = s.q[i], s.q[i + 1]; b = -b if a @ b < 0 else b; q = a + (b - a) * (x - i); w, x, y, z = q / np.linalg.norm(q); return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
def move(x, frame, ev, cam, out=(1080, 1350), fov=72., wb=None):
    """렌더 한 장(넓게 그린 것)에 셔터 흐림과 읽기 기울기를 넣고 본편 크기로 자른다"""
    h, w = x.shape[:2]; W, H = out; F = H / 2 / math.tan(math.radians(fov / 2)); k = h / (H * OVER) if h > H * 1.001 or w > W * 1.001 else h / H; f = F * k; t0 = (frame - 1) / cam.fps; R0 = cam.R(t0).T; T = shutter(ev); gy, gx = np.meshgrid(np.linspace(-.5, .5, 25) * H, np.linspace(-.5, .5, 13) * W, indexing='ij'); d = np.stack([gx, -gy, np.full_like(gx, -F)], -1)
    def at(tau): m = np.stack([d[j] @ (R0 @ cam.R(t0 + tau + READOUT * (j / 24. - .5))).T for j in range(25)]); return np.stack([m[..., 0] / -m[..., 2] * f + w / 2 - .5, -m[..., 1] / -m[..., 2] * f + h / 2 - .5], -1).astype('f4')
    L = np.linalg.norm(at(T / 2) - at(-T / 2), axis=-1).max(); n = int(np.clip(math.ceil(L / 1.6), 1, 17)); o = 0
    v = np.clip((L - 3.) / 6., 0, 1); v = float(v * v * (3 - 2 * v))
    if wb is not None and v > 0:      # 12-26 22:05: 빨리 돌 때 햇볕 든 얇은 테두리가 네모 띠로 번졌다(79번 감나무 줄기·물탱크). 휴대폰은 밝은 곳을 짧게 찍어 합치니, 번지는 길이가 3~9화소를 넘을수록 밝은 표본의 몫을 줄인다. 3화소 아래 장은 앞 판과 바이트까지 같다
        n = int(np.clip(math.ceil(L / 1.2), 1, 40)); u = np.maximum((x * np.asarray(wb, 'f4')) @ LW, 0) * 2. ** ev; u = (1 / (1 + v * np.maximum(u - .25, 0) / .2)).astype('f4'); y = (x * u[..., None]).astype('f4'); q = 0
        for tau in (np.arange(n) + .5) / n - .5: e = 1 - .55 * v * (2 * tau) ** 2; g = grid(at(tau * T), W, H); o = o + warp(y, g[..., 0], g[..., 1], cv2.BORDER_REPLICATE) * e; q = q + warp(u, g[..., 0], g[..., 1], cv2.BORDER_REPLICATE) * e
        return np.maximum(o / np.maximum(q, 1e-6)[..., None], 0), L
    for tau in ((np.arange(n) + .5) / n - .5) * T: g = grid(at(tau), W, H); o = o + warp(x, g[..., 0], g[..., 1], cv2.BORDER_REPLICATE)
    return np.maximum(o / n, 0), L
def grid(m, W, H):
    """성긴 격자(25x13, 양 끝이 화면 끝)를 화소마다의 값으로 곧게 늘린다"""
    X = (np.arange(W) + .5) / W * (m.shape[1] - 1); Y = (np.arange(H) + .5) / H * (m.shape[0] - 1); X, Y = np.meshgrid(X.astype('f4'), Y.astype('f4')); return cv2.merge([cv2.remap(m[..., 0], X, Y, cv2.INTER_LINEAR), cv2.remap(m[..., 1], X, Y, cv2.INTER_LINEAR)])
# ---- 해가 렌즈에 곧장 들 때의 번짐(12-26: 해 자리가 살구색 얼룩뿐이라 배경 그림 같았다) ----
SUN = np.array([math.sin(math.radians(139.3)) * math.cos(math.radians(20.7)), math.cos(math.radians(139.3)) * math.cos(math.radians(20.7)), math.sin(math.radians(20.7))])
GR, GL = np.array([0, 18, 28, 38, 50, 64, 84, 112, 150, 210, 320, 560, 1400.]), np.array([70, 50, 24, 9, 3.2, 1.15, .42, .155, .06, .022, .007, .0018, .0002])      # 화면값 화소 거리 → 번짐 밝기(.18이 가운데 밝기)
_sv = os.path.join(os.path.dirname(CAM), 'sunvis.json'); SUNV = json.load(open(_sv))['v'] if os.path.exists(_sv) else {}
def glare(x, f, ev, wb, z, cam, fov=72., k=1.):
    """해의 둥근 면이 하늘로 보이는 몫만큼 흰 번짐·빛살·렌즈 얼룩을 앞 물건 위에까지 더한다. 가지나 전봇대가 가리면 줄어든다"""
    H, W = x.shape[:2]; c = cam.R((f - 1) / cam.fps).T @ SUN
    if c[2] > -.05 or z is None: return x
    F = H / 2 / math.tan(math.radians(fov / 2)); u, v = c[0] / -c[2] * F + W / 2 - .5, -c[1] / -c[2] * F + H / 2 - .5; out = max(-u, u - W, -v, v - H, 0)
    if out > 200: return x
    h, w = z.shape; Fr = h / 2 / (math.tan(math.radians(fov / 2)) * (OVER if h > 1350 or w > 1080 else 1.)); a, b = np.clip(c[0] / -c[2] * Fr + w / 2 - .5, 0, w - 1), np.clip(-c[1] / -c[2] * Fr + h / 2 - .5, 0, h - 1); s = max(4.4 * Fr / F, 1.1); q = int(4 * s) + 2; y0, y1, x0, x1 = max(0, int(b) - q), min(h, int(b) + q + 1), max(0, int(a) - q), min(w, int(a) + q + 1)
    yy, xx = np.mgrid[y0:y1, x0:x1]; g = np.clip(s + .5 - np.hypot(xx - a, yy - b), 0, 1); q = g * (z[y0:y1, x0:x1] > 2500); V = float(q.sum() / max(g.sum(), 1e-6)) * (1 - out / 200) * k
    t = SUNV.get(str(f)) if k == 1. else None
    if t is not None and t < 1.:      # 앞뒤 장과 섞은 값(scene/sunvis.json)
        if t < .0005: return x
        if q.sum() > 0: u, v = u + (float((q * xx).sum() / q.sum()) - a) * F / Fr, v + (float((q * yy).sum() / q.sum()) - b) * F / Fr
        V = t
    elif V < .004: return x
    else: u, v = u + (float((q * xx).sum() / q.sum()) - a) * F / Fr, v + (float((q * yy).sum() / q.sum()) - b) * F / Fr; V = V ** .8      # 가려졌으면 보이는 조각 쪽으로
    yy, xx = np.mgrid[0:H, 0:W].astype('f4'); r, th = np.hypot(xx - u, yy - v), np.arctan2(yy - v, xx - u); m = np.exp(np.interp(np.log(r + 6), np.log(GR + 6), np.log(GL))); rg = np.random.default_rng(5); ray = 0.
    for t, w_, a_ in zip(np.arange(14) * math.pi / 7 + rg.normal(0, .13, 14), rg.uniform(.018, .05, 14), rg.uniform(.35, 1., 14)): d = np.abs((th - t + math.pi) % (2 * math.pi) - math.pi); ray = ray + a_ * np.exp(-(d / w_) ** 2)
    m = m + ray * np.interp(r, (0, 34, 60, 95, 150, 230, 330), (0, 0, .75, .20, .065, .018, 0)); L = (m * V)[..., None] * np.array([1., .965, .905], 'f4')
    for kk, rad, amp, col in ((-1., 9.5, .085, (.30, 1., .62)), (-.52, 24., .010, (.55, .60, 1.)), (-1.35, 40., .006, (1., .62, .45))): d = np.hypot(xx - (W / 2 + (u - W / 2) * kk), yy - (H / 2 + (v - H / 2) * kk)); L = L + (amp * V * np.clip((rad - d) / (rad * .35), 0, 1) * (.6 + .4 * np.clip(d / rad, 0, 1)))[..., None] * np.array(col, 'f4')
    return x + (L * 2. ** (-.3)).astype('f4') / np.asarray(wb, 'f4')
# ---- 앞뒤 장을 겹쳐 잡티와 깜박임을 줄인다(깊이로 자리를 맞추고, 움직인 것은 버린다) ----
def stable(path, f, cam, fov=72., r=2, z_ok=.02):
    x, z = read(path(f), True); h, w = x.shape[:2]; F = h / 2 / (math.tan(math.radians(fov / 2)) * (OVER if h > 1350 or w > 1080 else 1.))
    if z is None: return x
    z = cv2.erode(z.astype('f4'), np.ones((3, 3)))      # 가는 선이 점선이 되지 않게 둘레 3x3에서 가장 앞 물건의 깊이로 자리를 맞춘다
    yy, xx = np.mgrid[0:h, 0:w].astype('f4'); d = np.stack([(xx + .5 - w / 2) / F, -(yy + .5 - h / 2) / F, -np.ones_like(xx)], -1); zz = np.minimum(z, 3000.); P = (d * zz[..., None]) @ cam.R((f - 1) / cam.fps).T.astype('f4') + cam.p[f - 1].astype('f4'); lg = np.log1p(x * 8); lo, hi = cv2.erode(lg, np.ones((3, 3))), cv2.dilate(lg, np.ones((3, 3))); m = (hi - lo) * .3 + .015; lo, hi = lo - m, hi + m; o, W = lg.copy(), np.ones((h, w), 'f4')
    for g in range(f - r, f + r + 1):
        if g == f or not os.path.exists(path(g)): continue
        y, zy = read(path(g), True); zy = cv2.erode(zy.astype('f4'), np.ones((3, 3))); c = (P - cam.p[g - 1].astype('f4')) @ cam.R((g - 1) / cam.fps).astype('f4'); q = np.maximum(-c[..., 2], 1e-3); u, v = c[..., 0] / q * F + w / 2 - .5, -c[..., 1] / q * F + h / 2 - .5; s = cv2.remap(np.log1p(np.maximum(y, 0) * 8).astype('f4'), u, v, cv2.INTER_CUBIC, borderValue=(0, 0, 0)); sz = cv2.remap(np.minimum(zy, 3000.), u, v, cv2.INTER_NEAREST, borderValue=-1); ok = (np.abs(sz - q) < z_ok * q + .01) & (u > 0) & (u < w - 1) & (v > 0) & (v < h - 1); off = np.maximum(np.maximum(lo - s, s - hi), 0).max(-1); k = ok * np.exp(-off * 9) * (.9 if abs(g - f) == 1 else .75); o += np.clip(s, lo, hi) * k[..., None]; W += k
    return np.expm1(o / W[..., None]) / 8
num = lambda f: int((re.findall(r'(\d+)', os.path.basename(f)) or ['0'])[-1])
key = lambda f: ([float(q) for q in re.findall(r'\d+(?:\.\d+)?', os.path.basename(f)[:-4])][-1:] or [0.], os.path.basename(f))
def frames_of(d): return sorted([f for f in glob.glob(d + '/*.exr') if not f.endswith('_z.exr')], key=num)
# ---- 휴대폰처럼 늦게 따라가는 밝기 ----
def follow(F, ev, fps=30, late=5, up=4.2, down=7.5, w0=5.2, z=.80, dead=.20):
    n = max(F) + 1; f = np.arange(min(F), n); g = np.interp(f, F, ev); o = np.zeros(len(f)); e = g[0]; v = 0.; aim = g[0]
    for i in range(len(f)):
        s = g[max(0, i - late)]
        if abs(s - aim) > dead or abs(aim - e) > dead: aim = s
        a = w0 * w0 * (aim - e) - 2 * z * w0 * v; v = np.clip(v + a / fps, -down, up); e += v / fps; o[i] = e
    return {int(k): float(x) for k, x in zip(f, o)}
def main():
    a = sys.argv[1:]; c = a.pop(0) if a else ''; opt = lambda k, d=None: (a.pop(a.index(k) + 1), a.remove(k))[0] if k in a else d
    if c == 'look': ev = opt('--ev'); x = read(a[0]); e = meter(x) + float(ev or 0); save(a[1], render(x, e, white(x, e), lens='--nolens' not in a)); print(f'IMG {a[1]} ev {e:.2f}')
    elif c == 'meter':
        fs = frames_of(a[0]); X = [small(read(f)) for f in fs]; F = [num(f) for f in fs]; e = [meter(x) for x in X]; A = follow(F, e); W = np.array([white(x, q) for x, q in zip(X, e)]); n = np.arange(min(F), max(F) + 1); W = np.stack([np.interp(n, F, W[:, i]) for i in range(3)], 1); k = np.exp(-np.arange(90) / 40.); k /= k.sum(); W = np.stack([np.convolve(np.pad(W[:, i], (89, 0), mode='edge'), k, 'valid') for i in range(3)], 1); G = {int(i): w for i, w in zip(n, W)}; B = np.interp(n, F, [black(x, A[q], G[q]) for x, q in zip(X, F)]); g = np.exp(-np.arange(-45, 46) ** 2 / (2 * 15. ** 2)); B = np.convolve(np.pad(B, 45, mode='edge'), g / g.sum(), 'valid'); json.dump({'ev': A, 'wb': {i: [float(q) for q in w] for i, w in G.items()}, 'bp': {int(i): float(q) for i, q in zip(n, B)}}, open(a[1], 'w')); print('AE', len(F), '장', 'ev %.2f~%.2f' % (min(A.values()), max(A.values())))
    elif c == 'frames':
        ae = json.load(open(opt('--ae'))); j = int(opt('-j', '4')); fs = frames_of(a[0]); os.makedirs(a[1], exist_ok=True)
        from multiprocessing import Pool
        J = [(f, f'{a[1]}/f{num(f):05d}.png', ae['ev'][str(num(f))], ae['wb'][str(num(f))], ae.get('bp', {}).get(str(num(f)))) for f in fs if not os.path.exists(f'{a[1]}/f{num(f):05d}.png')]
        with Pool(j) as p: p.map(one, J, 2)
        print('PNG', len(J), '장')
    elif c == 'video':
        # 휴대폰이 한 번 묶고(HEVC 9Mbps), 올리기용으로 한 번 더 묶는다(H.264). 쓰는 법: python post/phone.py video <png폴더> <소리.wav|-> <나올.mp4>
        import subprocess as sp; t = a[2] + '.phone.mp4'; q = ['ffmpeg', '-v', 'error', '-y', '-nostdin']; n0 = min(int(re.search(r'(\d+)\.png$', f).group(1)) for f in glob.glob(a[0] + '/*.png')); col = ['-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv']; vf = 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p'
        sp.run(q + ['-framerate', '30', '-start_number', str(n0), '-i', a[0] + '/f%05d.png', '-vf', vf, '-c:v', 'hevc_videotoolbox', '-b:v', '11M', '-maxrate', '16M', '-g', '30', '-tag:v', 'hvc1'] + col + [t], check=True)
        au = ['-i', a[1], '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-map', '0:v', '-map', '1:a', '-shortest'] if a[1] != '-' else ['-an']
        sp.run(q + ['-i', t] + au + ['-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-g', '60', '-movflags', '+faststart'] + col + [a[2]], check=True); print('VIDEO', a[2], os.path.getsize(a[2]) // 1024, 'KB')
    elif c == 'sheet':
        cols, W = int(opt('--cols', '6')), int(opt('--w', '270')); fs = [f for q in a[:-1] for f in (sorted(glob.glob(q + '/*.[jp][pn]g'), key=key) if os.path.isdir(q) else [q])]; I = [cv2.imread(f) for f in fs]; bad = [f for f, i in zip(fs, I) if i is None]; print('못 읽음', bad) if bad else None; fs, I = [f for f, i in zip(fs, I) if i is not None], [i for i in I if i is not None]; T = [cv2.resize(i, (W, int(i.shape[0] * W / i.shape[1])), interpolation=cv2.INTER_AREA) for i in I]; H = max(t.shape[0] for t in T) + 16; S = np.full((H * ((len(T) + cols - 1) // cols), W * cols, 3), 24, 'u1')
        for i, (t, f) in enumerate(zip(T, fs)): y, x = i // cols * H, i % cols * W; S[y + 16:y + 16 + t.shape[0], x:x + W] = t; cv2.putText(S, os.path.basename(f)[:-4], (x + 3, y + 12), 0, .38, (120, 255, 255), 1, cv2.LINE_AA)
        cv2.imwrite(a[-1], S, [cv2.IMWRITE_JPEG_QUALITY, 88]); print('SHEET', a[-1], S.shape)
    else: print(__doc__)
CAMS = [None]
def one(j):
    f, p, ev, wb, bp = j; n = num(f); CAMS[0] = CAMS[0] or Cam(); d = os.path.dirname(f); x = stable(lambda k: f'{d}/f_{k:05d}.exr', n, CAMS[0]); x, _ = move(x, n, ev, CAMS[0], wb=wb if n < 1174 else None); x = glare(x, n, ev, wb, read(f, True)[1] if 440 < n < 760 else None, CAMS[0]); iso = np.clip((ev - 1.) / 4., .15, 1.6)
    save(p, render(x, ev, wb, noise=.45 + iso * .85, seed=n, bp=bp))
if __name__ == '__main__': main()
