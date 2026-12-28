"""core.py — 모양 만들기 도구. 단위 m, +X 동, +Y 북(집 안쪽), +Z 위.
쓰는 법: C.begin('jang'); b = C.B(seed); b.box(…); b.lathe(…); o = b.obj('독', [재질…]).
조각마다 UV(미터 단위, u가 나뭇결 방향), edge(모서리 1 → 안쪽 0, 닳음 표현), rnd(조각 난수 0~1)가 붙는다. 재질(lib/mats)이 이 셋을 읽는다."""
import bpy, math, os, sys, json, time
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PH = ROOT + '/ph'; OWN = ROOT + '/tex'
_C = [None]
def begin(name):
    """모듈 이름의 모음을 만들고 앞으로 만드는 물건을 거기에 넣는다."""
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    _C[0] = c; return c
def here(): return _C[0] or bpy.context.scene.collection
def link(o, c=None): (c or here()).objects.link(o); return o
def rot(rx=0, ry=0, rz=0): return np.array(Euler((math.radians(rx), math.radians(ry), math.radians(rz))).to_matrix())
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def frame(d, up=(0, 0, 1)):
    """방향 d를 x축으로 하는 회전행렬 (n,3,3): 열 = 앞, 옆, 위"""
    d = unit(np.atleast_2d(np.asarray(d, float))); up = np.broadcast_to(np.asarray(up, float), d.shape).copy(); up[np.abs((d * up).sum(1)) > .985] = (0, 1, 0)
    y = unit(np.cross(up, d)); return np.stack([d, y, np.cross(d, y)], 2)

# ---------------------------------------------------------------- 잡음
def _h(a, b, c, s):
    n = (a * 374761393 + b * 668265263 + c * 2147483647 % 4294967291 + s * 974711) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.
def noise3(P, seed=0):
    """값 잡음 0~1. P (…,3)"""
    P = np.asarray(P, float); i = np.floor(P).astype(np.int64); f = P - i; f = f * f * (3 - 2 * f); r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2]); r = r + w * _h(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return r
def fbm(P, oct=4, seed=0, gain=.5):
    """여러 겹 잡음, 가운데 0, 대략 -0.5~0.5"""
    P = np.asarray(P, float); P = np.concatenate([P, np.zeros(P.shape[:-1] + (3 - P.shape[-1],))], -1) if P.shape[-1] < 3 else P; s, a, t = 0, 1., 0
    for k in range(oct): s = s + a * (noise3(P * 2 ** k + 17.3 * k, seed + k * 31) - .5); t += a; a *= gain
    return s / t
def smooth(x, a=0., b=1.): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- 조각 모으기
def _grid_idx(h, w, wrap=False):
    i = np.arange(h - 1)[:, None] * w; j = np.arange(w - 1)[None]; return np.stack([i + j, i + j + 1, i + w + j + 1, i + w + j], 2).reshape(-1, 4)
def _boxT():
    """모서리 띠가 있는 상자: 면마다 4x4점. 돌려주는 것: 점(부호, 띠 안쪽인지, 축), 면"""
    P, F4, F3, idx = [], [], [], {}
    lv = [(-1, 0), (-1, 1), (1, 1), (1, 0)]       # (쪽, 안쪽인가)
    for ax in range(3):
        o1, o2 = (ax + 1) % 3, (ax + 2) % 3
        for sg in (-1, 1):
            for i, (a, ia) in enumerate(lv):
                for j, (c, ic) in enumerate(lv): idx[(ax, sg, i, j)] = len(P); P.append((ax, sg, a, ia, c, ic))
            for i in range(3):
                for j in range(3): q = [idx[(ax, sg, i, j)], idx[(ax, sg, i + 1, j)], idx[(ax, sg, i + 1, j + 1)], idx[(ax, sg, i, j + 1)]]; F4.append(q if sg > 0 else q[::-1])
    def at(ax, s):       # 면 ax에서 꼭짓점 부호 s=(sx,sy,sz)인 바깥 귀퉁이
        o1, o2 = (ax + 1) % 3, (ax + 2) % 3; return idx[(ax, s[ax], 0 if s[o1] < 0 else 3, 0 if s[o2] < 0 else 3)]
    for ax in range(3):  # ax 방향으로 뻗은 모서리 12개
        o1, o2 = (ax + 1) % 3, (ax + 2) % 3
        for a in (-1, 1):
            for c in (-1, 1):
                for k in range(3):
                    # o1 면(부호 a)에서: 면 안 좌표 축은 (o1+1)=o2, (o1+2)=ax
                    p = [idx[(o1, a, 0 if c < 0 else 3, t)] for t in (k, k + 1)]; q = [idx[(o2, c, t, 0 if a < 0 else 3)] for t in (k, k + 1)]
                    f = [p[0], p[1], q[1], q[0]]; F4.append(f if a * c < 0 else f[::-1])
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1): f = [at(0, (sx, sy, sz)), at(1, (sx, sy, sz)), at(2, (sx, sy, sz))]; F3.append(f if sx * sy * sz > 0 else f[::-1])
    return np.array(P), np.array(F4), np.array(F3)
_BP, _B4, _B3 = _boxT()
def ico(sub=2):
    """공 모양 삼각망 (점, 면)"""
    t = (1 + 5 ** .5) / 2; V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    V = [np.array(v) / np.linalg.norm(v) for v in V]
    for _ in range(sub):
        m, G = {}, []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in m: v = V[a] + V[b]; V.append(v / np.linalg.norm(v)); m[k] = len(V) - 1
            return m[k]
        for a, b, c in F: x, y, z = mid(a, b), mid(b, c), mid(c, a); G += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        F = G
    return np.array(V), np.array(F)

class B:
    def __init__(s, seed=0): s.r = np.random.default_rng(seed); s.V, s.U, s.E, s.R, s.F, s.M, s.S = [], [], [], [], [], [], []; s.n = 0; s._T = [np.eye(4)]
    # 자리 옮기기: with b.at((x,y,z), rz=30): 안에서 더한 조각이 함께 옮겨진다
    class _At:
        def __init__(a, s, M): a.s, a.M = s, M
        def __enter__(a): a.s._T.append(a.s._T[-1] @ a.M); return a.s
        def __exit__(a, *x): a.s._T.pop()
    def at(s, loc=(0, 0, 0), rx=0, ry=0, rz=0, sc=1.): M = np.eye(4); M[:3, :3] = rot(rx, ry, rz) @ np.diag(np.broadcast_to(np.asarray(sc, float), (3,))); M[:3, 3] = loc; return B._At(s, M)
    def add(s, V, F, uv=None, edge=0., rnd=None, mat=0, smooth=True):
        """점 V(n,3), 면 F(배열 또는 배열들의 목록), uv(n,2) 미터, edge·rnd는 수 하나나 (n,)"""
        V = np.asarray(V, float).reshape(-1, 3); n = len(V)
        if not n: return s
        T = s._T[-1]; W = V @ T[:3, :3].T + T[:3, 3]; flip = np.linalg.det(T[:3, :3]) < 0
        uv = V[:, :2] if uv is None else np.asarray(uv, float).reshape(-1, 2); s.V.append(W); s.U.append(uv); s.E.append(np.broadcast_to(np.asarray(edge, float).ravel() if np.ndim(edge) else edge, (n,))); s.R.append(np.broadcast_to(s.r.random() if rnd is None else (np.asarray(rnd, float).ravel() if np.ndim(rnd) else rnd), (n,)))
        for f in (F if isinstance(F, list) else [F]):
            f = np.atleast_2d(np.asarray(f, np.int64))       # 면 하나만 [0,1,2,3]으로 줘도 된다
            if not f.size: continue
            f = f[:, ::-1] if flip else f; s.F.append(f + s.n); s.M.append(np.broadcast_to(np.asarray(mat, np.int32), (len(f),))); s.S.append(np.full(len(f), smooth))
        s.n += n; return s
    def box(s, c, size, R=None, bev=.004, mat=0, grain=None, wear=.012, rnd=None, sm=True):
        """상자(여러 개 한 번에). c(n,3) 가운데, size 온 크기, R(3,3)/(n,3,3) 회전, bev 모깎기, grain 결 방향 축(없으면 가장 긴 쪽), wear 닳는 띠 너비"""
        c = np.atleast_2d(np.asarray(c, float)); size = np.atleast_2d(np.asarray(size, float)); n = max(len(c), len(size)); c, size = np.broadcast_to(c, (n, 3)), np.broadcast_to(size, (n, 3)); h = size / 2; b = np.minimum(np.broadcast_to(bev, (n,))[:, None], h.min(1, keepdims=True) * .6); w = np.minimum(wear, h * .45)
        ax, sg, a, ia, d, ic = _BP.T; o1, o2 = (ax + 1) % 3, (ax + 2) % 3; k = np.arange(96); P = np.zeros((n, 96, 3)); P[:, k, ax] = sg * h[:, ax]; P[:, k, o1] = a * (h[:, o1] - b - ia * w[:, o1]); P[:, k, o2] = d * (h[:, o2] - b - ic * w[:, o2])
        g = np.argmax(size, 1) if grain is None else np.full(n, grain); r = s.r.random(n) if rnd is None else np.broadcast_to(rnd, (n,)); U = np.zeros((n, 96, 2))
        for q in range(3):
            I = g == q
            if I.any(): e1, e2 = (q + 1) % 3, (q + 2) % 3; L = P[I]; U[I, :, 0] = np.where(ax == q, L[..., e1], L[..., q]); U[I, :, 1] = np.where(ax == q, L[..., e2], np.where(ax == e1, L[..., e2], L[..., e1]))
        U += (r[:, None, None] * np.array([7.13, 3.71])); E = np.broadcast_to(1. - ((ia > 0) & (ic > 0)), (n, 96))
        if R is not None: P = np.einsum('nij,nkj->nki', np.broadcast_to(np.asarray(R, float), (n, 3, 3)), P)
        of = (np.arange(n) * 96)[:, None, None]; m = np.asarray(mat); m4, m3 = (np.repeat(m, len(_B4)), np.repeat(m, 8)) if m.ndim else (m, m); base = len(s.F); s.add((P + c[:, None]).reshape(-1, 3), [(_B4[None] + of).reshape(-1, 4)], U.reshape(-1, 2), E.ravel(), np.repeat(r, 96), m4, sm)
        f3 = (_B3[None] + of).reshape(-1, 3) + s.n - n * 96; f3 = f3[:, ::-1] if np.linalg.det(s._T[-1][:3, :3]) < 0 else f3; s.F.append(f3); s.M.append(np.broadcast_to(np.asarray(m3, np.int32), (len(f3),))); s.S.append(np.full(len(f3), sm)); return s
    def beam(s, p0, p1, w, h, bev=.004, mat=0, up=(0, 0, 1), rnd=None, wear=.012):
        """p0→p1 각재(여러 개). w 옆 너비, h 위아래 두께. 결은 길이 방향"""
        p0, p1 = np.atleast_2d(np.asarray(p0, float)), np.atleast_2d(np.asarray(p1, float)); L = np.linalg.norm(p1 - p0, axis=1); n = len(L); return s.box((p0 + p1) / 2, np.stack([L, np.broadcast_to(w, (n,)), np.broadcast_to(h, (n,))], 1), frame(p1 - p0, up), bev, mat, 0, wear, rnd)
    def grid(s, P, uv=None, mat=0, smooth=True, edge=0., rnd=None, flip=False):
        """격자면 P(h,w,3). uv 없으면 격자 길이로 잰 미터"""
        P = np.asarray(P, float); h, w = P.shape[:2]
        if uv is None: u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P.mean(0), axis=0), axis=1))]); v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P.mean(1), axis=0), axis=1))]); uv = np.stack(np.broadcast_arrays(u[None], v[:, None]), 2)
        f = _grid_idx(h, w); return s.add(P.reshape(-1, 3), f[:, ::-1] if flip else f, np.asarray(uv).reshape(-1, 2), edge, rnd, mat, smooth)
    def sheet(s, x0, x1, y0, y1, z=0., step=.05, fn=None, mat=0, rnd=.5):
        """바닥 같은 판. fn(X,Y)->높이. UV는 세계 x,y"""
        x = np.linspace(x0, x1, max(2, int(round((x1 - x0) / step)) + 1)); y = np.linspace(y0, y1, max(2, int(round((y1 - y0) / step)) + 1)); X, Y = np.meshgrid(x, y); Z = np.full_like(X, z) if fn is None else z + fn(X, Y); return s.grid(np.stack([X, Y, Z], 2), np.stack([X, Y], 2), mat, rnd=rnd)
    def cyl(s, p0, p1, r0, r1=None, k=16, seg=1, mat=0, cap=True, bev=.08, wob=0., rnd=None):
        """원기둥(하나). seg 마디, wob 자연목처럼 울퉁불퉁한 정도(반지름 비율)"""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float); r1 = r0 if r1 is None else r1; t = np.linspace(0, 1, seg + 1); P = p0 + (p1 - p0) * t[:, None]; r = r0 + (r1 - r0) * t; return s.tube(P, r, k, mat, cap, bev, wob, rnd)
    def tube(s, P, r, k=10, mat=0, cap=True, bev=.08, wob=0., rnd=None, squash=1.):
        """점줄 P를 따라가는 관. r은 수나 점마다 배열. squash 위아래 납작"""
        P = np.asarray(P, float); n = len(P); r = np.broadcast_to(np.asarray(r, float), (n,)).copy(); T = unit(np.gradient(P, axis=0)); N = np.zeros((n, 3)); f0 = frame(T[0])[0]; N[0] = f0[:, 1]
        for i in range(1, n): v = N[i - 1] - T[i] * (N[i - 1] @ T[i]); l = np.linalg.norm(v); N[i] = v / l if l > 1e-6 else frame(T[i])[0][:, 1]
        Bn = np.cross(T, N); a = np.linspace(0, 2 * np.pi, k + 1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); rr = np.repeat(r[:, None], k + 1, 1); q = s.r.random() if rnd is None else rnd
        if wob: Q = np.stack(np.broadcast_arrays(L[:, None] / max(r.max(), 1e-4) * .35, np.cos(a) * .9 + q * 50, np.sin(a) * .9), 2); rr = rr * (1 + wob * 2 * fbm(Q, 3, 5))
        V = P[:, None] + N[:, None] * (rr * np.cos(a))[..., None] + Bn[:, None] * (rr * np.sin(a) * squash)[..., None]; uv = np.stack(np.broadcast_arrays(L[:, None] + q * 7.1, a * r.max() + q * 3.3), 2)
        s.add(V.reshape(-1, 3), _grid_idx(n, k + 1), uv.reshape(-1, 2), 0., q, mat, True)
        if cap:
            for i, sg in ((0, -1), (n - 1, 1)): s._cap(V[i, :k], T[i] * sg, r[i] * bev, mat, q)
        return s
    def _cap(s, R, d, b, mat, q):
        c = R.mean(0); k = len(R); I = c + (R - c) * (1 - min(.35, b / max(np.linalg.norm(R - c, axis=1).mean(), 1e-6))) + d * b * .8; V = np.concatenate([R, I, [c + d * b * .8]]); j = np.arange(k); j1 = (j + 1) % k; f4 = np.stack([j, j1, k + j1, k + j], 1); f3 = np.stack([k + j, k + j1, np.full(k, 2 * k)], 1); nn = np.cross(R[1] - R[0], R[2] - R[1])
        if nn @ d < 0: f4, f3 = f4[:, ::-1], f3[:, ::-1]
        M = frame(d)[0]; uv = (V - c) @ M[:, 1:]; s.add(V, [f4, f3], uv + q * 5.7, np.concatenate([np.ones(k), np.ones(k), [0]]), q, mat, True)
    def lathe(s, prof, c=(0, 0, 0), k=48, mat=0, rnd=None, edge=0., arc=360., wob=None):
        """돌림 모양. prof [(r,z)…]를 c 둘레로 돌린다(점 순서가 아래→위면 바깥이 겉면). wob(a,z)->반지름 배수"""
        p = np.asarray(prof, float); a = np.linspace(0, math.radians(arc), k + 1); q = s.r.random() if rnd is None else rnd; r = np.repeat(p[:, :1], k + 1, 1); z = np.repeat(p[:, 1:], k + 1, 1); A = np.broadcast_to(a, r.shape); r = r * wob(A, z) if wob else r
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); V = np.stack([r * np.cos(A), r * np.sin(A), z], 2) + np.asarray(c, float); uv = np.stack([A * p[:, 0].max() + q * 5.1, np.repeat(L[:, None], k + 1, 1) + q * 2.3], 2)
        e = np.broadcast_to(np.repeat(np.broadcast_to(np.asarray(edge, float), (len(p),))[:, None], k + 1, 1), r.shape); return s.add(V.reshape(-1, 3), _grid_idx(len(p), k + 1), uv.reshape(-1, 2), e.ravel(), q, mat, True)
    def blob(s, c, r, sub=3, amp=.08, freq=2., mat=0, seed=None, R=None, rnd=None, flat=0.):
        """울퉁불퉁한 덩이(돌·감자·감). r 반지름(수 또는 3개), amp 울퉁불퉁, flat 밑면 납작(0~1)"""
        V, F = ico(sub); q = int(s.r.integers(1 << 30)) if seed is None else seed; r = np.broadcast_to(np.asarray(r, float), (3,)); D = 1 + amp * 2 * fbm(V * freq + (q % 997) * .37, 4, q % 1000); P = V * D[:, None]
        if flat: P[:, 2] = np.maximum(P[:, 2], -1 + flat)
        P = P * r; P = P if R is None else P @ np.asarray(R).T; uv = np.stack([np.arctan2(V[:, 1], V[:, 0]) * r[0], V[:, 2] * r[2]], 1); return s.add(P + np.asarray(c, float), F, uv, 0., rnd, mat, True)
    def warp(s, fn):
        """지금까지 모은 점 모두에 fn(V)->V"""
        s.V = [fn(v) for v in s.V]; return s
    def jit(s, amp=.002, freq=3., seed=0):
        """손으로 만든 듯한 비뚤어짐"""
        return s.warp(lambda v: v + 2 * amp * np.stack([fbm(v * freq + 11 * i, 3, seed + i) for i in range(3)], 1))
    def mesh(s, name, mats, angle=38):
        me = bpy.data.meshes.new(name)
        if not s.V: return me
        V = np.concatenate(s.V); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); cnt = np.concatenate([np.full(len(f), f.shape[1], 'i4') for f in s.F]); lv = np.concatenate([f.ravel() for f in s.F]).astype('i4')
        me.loops.add(len(lv)); me.loops.foreach_set('vertex_index', lv); me.polygons.add(len(cnt)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype('i4')); me.polygons.foreach_set('material_index', np.concatenate(s.M).astype('i4'))
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate(s.U)[lv].astype('f4').ravel())
        for k, a in (('edge', s.E), ('rnd', s.R)): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(a).astype('f4'))
        for m in mats: me.materials.append(m)
        me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.concatenate(s.S)); me.set_sharp_from_angle(angle=math.radians(angle)); return me
    def obj(s, name, mats, loc=(0, 0, 0), rot=(0, 0, 0), angle=38, c=None):
        """모은 조각을 물건 하나로. mats는 재질 목록(mat 번호 순서). rot는 도"""
        o = bpy.data.objects.new(name, s.mesh(name, mats if isinstance(mats, (list, tuple)) else [mats], angle)); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; return link(o, c)

# ---------------------------------------------------------------- 물건 다루기
def dup(o, loc, rot=(0, 0, 0), sc=1., name=None):
    """메시를 같이 쓰는 복사(가벼움). rot 도"""
    n = bpy.data.objects.new(name or o.name, o.data); n.location = loc; n.rotation_euler = [math.radians(a) for a in rot]; n.scale = (sc,) * 3 if np.isscalar(sc) else sc; return link(n)
def hide(o):
    """원형(복사용)만 두고 화면에서는 뺀다"""
    o.hide_render = True; o.hide_viewport = True; return o
def scatter(name, protos, P, rot=None, sc=1., pick=None, seed=0):
    """protos(물건 목록)를 점 P(n,3)에 흩뿌린다. rot(n,3) 도(없으면 z로 아무렇게나), sc 수나 (n,), pick(n,) 몇 번째 원형. 원형은 저절로 숨긴다"""
    P = np.atleast_2d(np.asarray(P, float)); n = len(P); r = np.random.default_rng(seed); rot = np.stack([np.zeros(n), np.zeros(n), r.random(n) * 360], 1) if rot is None else np.broadcast_to(np.asarray(rot, float), (n, 3)); sc = np.broadcast_to(np.asarray(sc, float), (n,)); pick = r.integers(0, len(protos), n) if pick is None else np.asarray(pick)
    src = bpy.data.collections.new(name + '_src')
    for i, o in enumerate(protos):
        q = bpy.data.objects.new(f'{name}_p{i:03d}', o.data); src.objects.link(q); hide(o)
    me = bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co', P.astype('f4').ravel()); me.attributes.new('irot', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.radians(rot).astype('f4').ravel()); me.attributes.new('isc', 'FLOAT', 'POINT').data.foreach_set('value', sc.astype('f4')); me.attributes.new('ipick', 'INT', 'POINT').data.foreach_set('value', pick.astype('i4')); me.update()
    ob = link(bpy.data.objects.new(name, me)); g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N, K = g.nodes, g.links
    gi, go, ci, ip = N.new('NodeGroupInput'), N.new('NodeGroupOutput'), N.new('GeometryNodeCollectionInfo'), N.new('GeometryNodeInstanceOnPoints'); ci.inputs['Collection'].default_value = src; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; ip.inputs['Pick Instance'].default_value = True
    def at(nm, ty): a = N.new('GeometryNodeInputNamedAttribute'); a.data_type = ty; a.inputs['Name'].default_value = nm; return a.outputs[0]
    e = N.new('FunctionNodeEulerToRotation'); K.new(at('irot', 'FLOAT_VECTOR'), e.inputs[0]); K.new(gi.outputs[0], ip.inputs['Points']); K.new(ci.outputs[0], ip.inputs['Instance']); K.new(at('ipick', 'INT'), ip.inputs['Instance Index']); K.new(e.outputs[0], ip.inputs['Rotation']); K.new(at('isc', 'FLOAT'), ip.inputs['Scale']); K.new(ip.outputs[0], go.inputs[0]); ob.modifiers.new('뿌리기', 'NODES').node_group = g; return ob
def ph_model(name, pick=None):
    """폴리헤이븐 모델(CC0, scene/ph/model/<이름>)을 불러온다. pick: 물건 이름에 든 낱말. 물건 목록을 돌려준다(링크된 상태)"""
    with bpy.data.libraries.load(f'{PH}/model/{name}/{name}.blend', link=False) as (src, dst): dst.objects = [n for n in src.objects if pick is None or pick in n]
    return [link(o) for o in dst.objects if o and o.type == 'MESH']
def cached(path, fn):
    """오래 걸리는 계산(천·더미 물리)을 scene/tex/<path>.npz에 저장해 두고 다시 쓴다. fn()->배열 사전"""
    p = f'{OWN}/{path}.npz'
    if not os.path.exists(p): os.makedirs(os.path.dirname(p), exist_ok=True); np.savez_compressed(p + '.tmp.npz', **fn()); os.replace(p + '.tmp.npz', p)
    return dict(np.load(p))
def verts(o, ev=False):
    """물건의 점(세계 좌표)"""
    if ev: o = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = o.data; v = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); M = np.array(o.matrix_world); return v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
def set_verts(o, V):
    M = np.linalg.inv(np.array(o.matrix_world)); V = np.asarray(V) @ M[:3, :3].T + M[:3, 3]; o.data.vertices.foreach_set('co', V.astype('f4').ravel()); o.data.update()
def drape(o, hit, frames=70, mass=.25, stiff=12., bend=.6, pin=None, quality=8, gap=.004, wind=None, sew=False):
    """천 o를 hit(부딪힐 물건들) 위에 떨어뜨려 가라앉은 점(세계 좌표)을 돌려준다. pin (n,) 0~1 고정 정도. cached()와 같이 쓴다"""
    s = bpy.context.scene; f0 = s.frame_current; s.frame_start, s.frame_end = 1, max(s.frame_end, frames)
    for h in hit: m = h.modifiers.new('hit', 'COLLISION'); h.collision.thickness_outer = gap; h.collision.cloth_friction = 12
    m = o.modifiers.new('cloth', 'CLOTH'); c = m.settings; c.quality = quality; c.mass = mass; c.tension_stiffness = c.compression_stiffness = c.shear_stiffness = stiff; c.bending_stiffness = bend; c.air_damping = 1.; m.collision_settings.distance_min = gap; m.collision_settings.use_self_collision = True; m.collision_settings.self_distance_min = gap * .8; m.collision_settings.collision_quality = 4; m.point_cache.frame_end = frames
    if pin is not None: g = o.vertex_groups.new(name='pin'); [g.add([i], float(w), 'REPLACE') for i, w in enumerate(pin) if w > 0]; c.vertex_group_mass = 'pin'
    for f in range(1, frames + 1): s.frame_set(f); bpy.context.view_layer.update()
    V = verts(o, True); o.modifiers.remove(m)
    for h in hit: h.modifiers.remove(h.modifiers['hit'])
    s.frame_set(f0); return V
def settle(objs, floor, frames=90, mass=.2, friction=.7, bounce=.05, shape='CONVEX_HULL', margin=.001):
    """물건들을 떨어뜨려 쌓는다(귤·고구마·장작). 끝난 뒤의 행렬 (n,4,4)를 돌려주고 물건에도 적용한다. cached()와 같이 쓴다"""
    s = bpy.context.scene; f0 = s.frame_current
    if s.rigidbody_world is None: bpy.ops.rigidbody.world_add()
    w = s.rigidbody_world; w.collection = w.collection or bpy.data.collections.new('RB'); w.substeps_per_frame = 12; w.solver_iterations = 20; w.point_cache.frame_end = max(frames, w.point_cache.frame_end)
    for o, a in [(o, True) for o in objs] + [(o, False) for o in floor]:
        w.collection.objects.link(o); q = o.rigid_body; q.type = 'ACTIVE' if a else 'PASSIVE'; q.collision_shape = shape if a else 'MESH'; q.friction = friction; q.restitution = bounce; q.use_margin = True; q.collision_margin = margin
        if a: q.mass = mass; q.linear_damping = .1; q.angular_damping = .3
    for f in range(1, frames + 1): s.frame_set(f)
    d = bpy.context.evaluated_depsgraph_get(); M = np.array([np.array(o.evaluated_get(d).matrix_world) for o in objs])
    for o in objs + floor: w.collection.objects.unlink(o)
    for o, m in zip(objs, M): o.matrix_world = Matrix(m)
    s.frame_set(f0); return M
def wire(name, p, q, sag=.15, r=.004, mat=None, n=24, k=6):
    """늘어진 줄(전선·빨랫줄·노끈)"""
    p, q = np.asarray(p, float), np.asarray(q, float); t = np.linspace(0, 1, n)[:, None]; P = p + (q - p) * t; P[:, 2] -= 4 * sag * (t * (1 - t))[:, 0]; b = B(); b.tube(P, r, k, 0); return b.obj(name, [mat])
def key(o, path, frames, vals, index=-1, mode='LINEAR'):
    """값을 프레임마다 못 박는다(직선 보간)"""
    for f, v in zip(frames, vals): setattr(o, path, v) if index < 0 else getattr(o, path).__setitem__(index, v); o.keyframe_insert(path, index=index, frame=float(f))
