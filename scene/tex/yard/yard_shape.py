"""yard_shape.py — 마당 바닥의 생김새(numpy만). mod_yard.ground_z와 make_ground.py(그림 굽기)가 같이 쓴다. 단위 m, 세계 좌표 x,y."""
import numpy as np
X0, X1, Y0, Y1 = -8.4, 8.2, -11.4, -.2            # 구운 그림이 덮는 자리(담 밖 1m까지)
W, H = 4096, 2764                                 # 1px = 4.05mm
PATH = np.array([(-1.2, -.3), (-1.2, -.75), (-1.1, -1.35), (-.95, -2.1), (-.7, -3.05), (-.4, -3.9), (-.62, -4.05), (-1.45, -4.35), (-2.45, -4.75), (-3.6, -5.45), (-3.3, -5.62), (-2.7, -5.93), (-3.35, -4.45), (-4.05, -2.85), (-4.6, -1.2), (-4.7, -.3)])
TREE, GATE = (1.3, -6.6), (-3.6, -1.2)
def _h(i, j, s): n = (i * 374761393 + j * 668265263 + s * 974711) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.
def noise(x, y, s=0):
    """값 잡음 0~1 (2차원)"""
    x, y = np.asarray(x, float), np.asarray(y, float); i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); f, g = x - i, y - j; f, g = f * f * f * (f * (f * 6 - 15) + 10), g * g * g * (g * (g * 6 - 15) + 10); a, b, c, d = _h(i, j, s), _h(i + 1, j, s), _h(i, j + 1, s), _h(i + 1, j + 1, s); return (a + (b - a) * f) * (1 - g) + (c + (d - c) * f) * g
def fbm(x, y, f=1., o=4, s=0, gain=.5):
    """여러 겹, 가운데 0, 대략 ±.5"""
    r, a, t = 0., 1., 0.
    for k in range(o): c, q = np.cos(k * 1.1 + .3), np.sin(k * 1.1 + .3); r = r + a * (noise((x * c - y * q) * f + 17.3 * k, (x * q + y * c) * f + 9.1 * k, s + k * 31) - .5); t += a; a *= gain; f *= 2.03
    return r / t * 1.3
def st(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lim(z, m): return m * np.tanh(z / m)
def seg(x, y, P):
    """점줄까지 거리"""
    d = np.full(np.broadcast(x, y).shape, 1e9); P = np.asarray(P, float)
    for p, q in zip(P[:-1], P[1:]): v = q - p; t = np.clip(((x - p[0]) * v[0] + (y - p[1]) * v[1]) / (v @ v + 1e-12), 0, 1); d = np.minimum(d, np.hypot(x - p[0] - v[0] * t, y - p[1] - v[1] * t))
    return d
def soil(x, y, gate=False):
    """흙바닥이면 양수, 시멘트면 음수(m, 대략 경계까지 거리). gate=True면 대문 양옆 경계도 거리로 이어져 부스러지게 그릴 수 있다(높이는 옛 값 그대로)"""
    w = fbm(x, y, .9, 3, 5) * .55; x, y = np.asarray(x, float), np.asarray(y, float); e = x - (5.55 + .35 * np.sin(y * .7 + 1.) + w); so = np.minimum(-9.25 - y + w * .8, y + 10.72 + w * .4); so = np.minimum(so, np.abs(x + 2.4) - 1.55 - w) if gate else np.where(np.abs(x + 2.4) < 1.55 + w, -1., so)      # 담 바로 밖 30cm까지 흙, 그 밖은 골목 시멘트
    an = np.arctan2(y - TREE[1], x - TREE[0]); t = 1.0 + w * 1.1 + .16 * np.sin(an * 2 + .7) + .10 * np.sin(an * 3 + 2.) - np.hypot((x - TREE[0]) * .92, y - TREE[1]); we = -7.02 - x + w * .5; return np.maximum(np.maximum(e, so), np.maximum(t, we))
# ---- 이음매: 해마다 조금씩 발라 온 판의 경계(살짝 구불거림) ----
def _w(u, s): return fbm(u, 0 * u + s, .42, 3, 40 + s) * .46 + fbm(u, 0 * u + s, 4., 4, 60 + s, .6) * .034
VX = {'v1': (-2.9, -7.95, -.75), 'v2': (1.95, -4.9, -.75), 'v3': (-.35, -10.3, -4.9), 'v4': (4.0, -9.6, -4.9)}; HY = {'h1': (-4.85, -7.3, 6.), 'h2': (-7.95, -7.3, -.35), 'h3': (-10.3, -4.1, -.7)}
_K = {k: i + 1 for i, k in enumerate(list(VX) + list(HY))}
def seam(k, u):
    """세로 이음매면 y→x, 가로 이음매면 x→y"""
    u = np.asarray(u, float); w = (VX.get(k) or HY[k])[0] + _w(u, _K[k]); return w + (fbm(u, 0 * u + 7.7, 1.05, 3, 301) * .20 + fbm(u, 0 * u + 2.2, 3.1, 3, 302) * .07 if k == 'v1' else fbm(u, 0 * u + 5.1, 1.25, 3, 310 + _K[k]) * .12 + fbm(u, 0 * u + 1.3, 3.7, 3, 320 + _K[k]) * .05)      # v1은 집 앞에서 길게 보이는 줄이라 더 휜다
def seamd(x, y):
    """가장 가까운 이음매까지 거리(m)"""
    d = np.full(np.broadcast(x, y).shape, 9.)
    for k, (c, a, b) in VX.items(): d = np.minimum(d, np.where((y > a) & (y < b), np.abs(x - seam(k, y)), 9.))
    for k, (c, a, b) in HY.items(): d = np.minimum(d, np.where((x > a) & (x < b), np.abs(y - seam(k, x)), 9.))
    return d
def slab(x, y):
    """판 번호 0~7: 0 수돗가 앞, 1 안방 앞, 2 동쪽 앞, 3 장독대, 4 가운데 남쪽, 5 감나무 쪽, 6 대문 앞, 7 골목, 8 동남쪽"""
    a = x < seam('v1', y); up = y > seam('h1', x); s = np.where(up, np.where(a, 0, np.where(x < seam('v2', y), 1, 2)), np.where(x < seam('v3', y), np.where(a, 3, 4), np.where(x < seam('v4', y), 5, 8))); s = np.where((y < seam('h2', x)) & (x < seam('v3', y)), 6, s); return np.where(y < seam('h3', x), 7, s)
DIP = ((.75, -2.35, .75, .55, .017), (-1.7, -8.0, .85, .6, .020))        # 꺼진 자리 x,y,반지름 둘,깊이 — 어제 물이 덜 마름
def dips(x, y): return [np.exp(-(((x - a) / p) ** 2 + ((y - b) / q) ** 2) ** 1.4) for a, b, p, q, d in DIP]
def ground_z(x, y):
    """마당 바닥 높이(m). 어디서나 ±3cm, 카메라 길과 기단 앞은 ±1cm"""
    x, y = np.asarray(x, float), np.asarray(y, float); tilt = .004 - .0007 * (-y - .8) * 1. - .0006 * np.abs(x + 1); z = tilt + fbm(x, y, .55, 3, 11) * .016 + fbm(x, y, 2.6, 2, 12) * .0035
    for k, d in zip(dips(x, y), DIP): z = z - k * d[4]
    s = st(soil(x, y), -.05, .16); z = z + s * (-.010 + fbm(x, y, 1.6, 4, 14, .6) * .020); hill = np.exp(-(((x - TREE[0]) ** 2 + (y - TREE[1]) ** 2) / .16)); z = z + hill * .02     # 흙은 조금 낮고 울퉁불퉁, 감나무 밑동은 도두룩
    k = np.maximum(1 - st(seg(x, y, PATH), .35, .9), st(y, -1.25, -.95)); return lim(z, .029) * (1 - k) + lim(z, .0095) * k
