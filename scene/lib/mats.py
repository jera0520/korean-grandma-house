"""mats.py — 재질. 원칙: 한 가지 색으로만 된 면은 없다, 반들거림이 똑같은 면도 없다. 반사색은 0.03~0.8 사이, 빨강·초록·노랑을 끝까지 올리지 않는다(실제 사진 채도 가운데값 15~23%). 때는 온 데가 있다: 물은 위에서 흐르고 습기는 아래에서 올라온다.
UV는 미터(core.B가 붙여 줌), edge는 모서리 1, rnd는 조각 난수."""
import bpy, os, math, time
from .core import PH, OWN
_I, _M = {}, {}
def image(path, data=False):
    k = (path, data)
    if k not in _I or _I[k].name not in bpy.data.images:
        im = bpy.data.images.load(path, check_existing=False); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; _I[k] = im
        for w in range(12):        # 맥미니가 바쁘면 파일을 못 여는 때가 있다. 잠깐 쉬고 다시 연다
            if im.size[0] > 0: break
            time.sleep(.5); im.reload()
        else: print('Error 그림을 못 읽음', path, flush=True)
    return _I[k]
def ph(tex, part):
    for e in ('jpg', 'png', 'exr'):
        p = f'{PH}/{tex}/{part}.{e}'
        if os.path.exists(p): return p
class K:
    """노드 소켓 하나. + - * / 와 min/max/pow, .mix 로 셈한다"""
    def __init__(k, t, s): k.t, k.s = t, s
    def __add__(k, b): return k.t.math('ADD', k, b)
    __radd__ = __add__
    def __sub__(k, b): return k.t.math('SUBTRACT', k, b)
    def __rsub__(k, b): return k.t.math('SUBTRACT', b, k)
    def __mul__(k, b): return k.t.math('MULTIPLY', k, b)
    __rmul__ = __mul__
    def __truediv__(k, b): return k.t.math('DIVIDE', k, b)
    def __pow__(k, b): return k.t.math('POWER', k, b)
    def clamp(k): return k.t.math('ADD', k, 0., clamp=True)
    def min(k, b): return k.t.math('MINIMUM', k, b)
    def max(k, b): return k.t.math('MAXIMUM', k, b)
    def step(k, a, b): return k.t.rng(k, a, b, 0., 1.)          # a→b에서 0→1, 부드럽게
class T:
    """재질 하나를 짜는 판. t = T('이름'); t.done(color=…, rough=…, bump=(높이소켓, 0.003))"""
    def __init__(t, name):
        t.m = bpy.data.materials.new(name); t.m.use_nodes = True; t.g = t.m.node_tree; t.g.nodes.clear(); t.out = t.g.nodes.new('ShaderNodeOutputMaterial'); t._uv = None
    def put(t, sock, v):
        if isinstance(v, K): t.g.links.new(v.s, sock)
        elif v is not None:
            d = sock.default_value
            if hasattr(d, '__len__') and not isinstance(d, str): v = tuple(v) if hasattr(v, '__len__') else (v,) * len(d); v = v + (1.,) if len(d) == 4 and len(v) == 3 else v
            sock.default_value = v
    def n(t, kind, inp=None, out=0, **kw):
        x = t.g.nodes.new(kind)
        for k, v in kw.items(): setattr(x, k, v)
        for k, v in (inp or {}).items(): t.put(x.inputs[k], v)
        return K(t, x.outputs[out])
    def math(t, op, a, b=0., c=0., clamp=False): return t.n('ShaderNodeMath', {0: a, 1: b, 2: c} if op in ('MULTIPLY_ADD', 'SMOOTH_MIN') else {0: a, 1: b}, operation=op, use_clamp=clamp)
    def rng(t, v, a, b, c=0., d=1., smooth=True): return t.n('ShaderNodeMapRange', {0: v, 1: a, 2: b, 3: c, 4: d}, interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
    def attr(t, name, out='Fac'): return t.n('ShaderNodeAttribute', attribute_name=name, out=out)
    # 좌표
    def uv(t):
        if t._uv is None: t._uv = t.n('ShaderNodeUVMap', uv_map='UVMap')
        return t._uv
    def pos(t): return t.n('ShaderNodeNewGeometry', out='Position')
    def nrm(t): return t.n('ShaderNodeNewGeometry', out='Normal')
    def objco(t): return t.n('ShaderNodeTexCoord', out='Object')
    def orand(t): return t.n('ShaderNodeObjectInfo', out='Random')
    def xyz(t, v): x = t.n('ShaderNodeSeparateXYZ', {0: v}); return [K(t, o) for o in x.s.node.outputs]
    def vec(t, x=0., y=0., z=0.): return t.n('ShaderNodeCombineXYZ', {0: x, 1: y, 2: z})
    def map(t, v, sc=1., rot=0., loc=(0, 0, 0)): return t.n('ShaderNodeMapping', {'Vector': v, 'Scale': (sc,) * 3 if isinstance(sc, (int, float)) else sc, 'Rotation': (0, 0, math.radians(rot)) if isinstance(rot, (int, float)) else [math.radians(a) for a in rot], 'Location': loc})
    # 무늬
    def noise(t, v, sc=5., det=5., rough=.55, dist=0., out=0): return t.n('ShaderNodeTexNoise', {'Vector': v, 'Scale': sc, 'Detail': det, 'Roughness': rough, 'Distortion': dist}, out)
    def voro(t, v, sc=5., feat='F1', out=0, rand=1.): return t.n('ShaderNodeTexVoronoi', {'Vector': v, 'Scale': sc, 'Randomness': rand}, out, feature=feat)
    def ramp(t, f, *st):
        x = t.n('ShaderNodeValToRGB', {0: f}); e = x.s.node.color_ramp.elements
        while len(e) < len(st): e.new(.5)
        for i, (p, c) in enumerate(st): e[i].position = p; e[i].color = (c, c, c, 1) if isinstance(c, (int, float)) else (*c[:3], 1)
        return x
    def mix(t, f, a, b, mode='MIX'):
        x = t.g.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = mode; x.clamp_factor = True; t.put(x.inputs[0], f); t.put(x.inputs[6], a); t.put(x.inputs[7], b); return K(t, x.outputs[2])
    def mul(t, a, b): return t.mix(1., a, b, 'MULTIPLY')
    def gray(t, v): return t.n('ShaderNodeCombineColor', {0: v, 1: v, 2: v})
    def hsv(t, c, h=.5, s=1., v=1.): return t.n('ShaderNodeHueSaturation', {'Color': c, 'Hue': h, 'Saturation': s, 'Value': v})
    def con(t, c, k=1., mid=.3): return c if k == 1. else t.n('ShaderNodeBrightContrast', {0: c, 1: 0., 2: (k - 1.)})
    def tex(t, path, v, data=False, box=False, ext='REPEAT', blend=.25):
        x = t.g.nodes.new('ShaderNodeTexImage'); x.image = image(path, data); x.extension = ext; x.interpolation = 'Linear'
        if box: x.projection = 'BOX'; x.projection_blend = blend
        t.put(x.inputs[0], v); return K(t, x.outputs[0])
    # 끝
    def bump(t, h, dist=.003, strength=1., nrm=None): i = {'Height': h, 'Distance': dist, 'Strength': strength}; i.update({'Normal': nrm} if nrm is not None else {}); return t.n('ShaderNodeBump', i)
    def bsdf(t, color=(.5, .5, .5), rough=.6, bump=None, metal=0., spec=.5, coat=0., crough=.1, sheen=0., sss=0., sscale=.01, srad=(1., .4, .2), trans=0., ior=1.5, emit=None, estr=0., alpha=1., nrm=None):
        x = t.g.nodes.new('ShaderNodeBsdfPrincipled'); P = {'Base Color': color, 'Roughness': rough, 'Metallic': metal, 'Specular IOR Level': spec, 'Coat Weight': coat, 'Coat Roughness': crough, 'Sheen Weight': sheen, 'Subsurface Weight': sss, 'Subsurface Scale': sscale, 'Subsurface Radius': srad, 'Transmission Weight': trans, 'IOR': ior, 'Alpha': alpha}
        for k, v in P.items(): t.put(x.inputs[k], v)
        if emit is not None: t.put(x.inputs['Emission Color'], emit); t.put(x.inputs['Emission Strength'], estr)
        N = nrm
        if bump is not None:
            for h, d in (bump if isinstance(bump, list) else [bump]): N = t.bump(h, d, 1., N)
        if N is not None: t.put(x.inputs['Normal'], N)
        return K(t, x.outputs[0])
    def lucent(t, sh, color, k=.35, nrm=None):
        """빛이 비치는 것(창호지·천·잎): sh에 뒤로 새는 빛을 k만큼 섞는다"""
        i = {'Color': color}; i.update({'Normal': nrm} if nrm is not None else {}); return t.n('ShaderNodeMixShader', {0: k, 1: sh, 2: t.n('ShaderNodeBsdfTranslucent', i)})
    def end(t, sh): t.g.links.new(sh.s, t.out.inputs[0]); _M[t.m.name] = t.m; return t.m
    def done(t, **k): return t.end(t.bsdf(**k))
# ---------------------------------------------------------------- 때와 닳음(여러 재질이 같이 쓴다)
def grime(t, col, z0, z1, c=(.10, .085, .065), k=.6, sc=2.2):
    """세계 높이 z0에서 z1로 가며 옅어지는 때(z0>z1이면 위에서 내려오는 때)"""
    p = t.pos(); z = t.xyz(p)[2]; w = abs(z1 - z0); f = t.rng(z + (t.noise(p, sc, 6, .65) - .5) * w * 1.1, z0, z1, 1., 0.); return t.mix(f * k, col, t.mul(col, tuple(min(1., x * 2.6) for x in c)))
def streak(t, col, z0, L=.6, c=(.35, .33, .30), k=.5, sc=9.):
    """z0에서 아래로 L만큼 흐른 물자국(세로줄)"""
    p = t.pos(); x, y, z = t.xyz(p); a = t.noise(t.vec((x + y) * sc, 0., z * .5), 1., 4, .6); ln = t.noise(t.vec((x + y) * sc * .35, 3., 0.), 1., 2); f = t.rng(z, z0 - L, z0, 0., 1.) * a.step(.5, .72) * ln.step(.3, .7) * t.rng(z, z0, z0 + .01, 1., 0.); return t.mix(f * k, col, t.mul(col, c))
def dust(t, col, k=.4, c=(.42, .37, .30)):
    """위를 보는 면에 앉은 먼지"""
    f = t.xyz(t.nrm())[2].step(.35, .95) * t.noise(t.pos(), 7., 5, .6).step(.25, .75); return t.mix(f * k, col, c)
def edges(t, col, c, k=.8, sc=26., lo=.62):
    """모서리가 닳아 속 색 c가 드러남(core.B.box의 edge 속성)"""
    e = t.attr('edge'); f = (e * .75 + (t.noise(t.pos(), sc, 5, .7) - .5) * 1.5 + (t.noise(t.pos(), 3.1, 3) - .5) * .7).step(lo, lo + .18); return t.mix(f * k, col, c), f
# ---------------------------------------------------------------- 사진 재질
def pbr(name, tex, size=1.5, co='uv', rot=0., tint=None, sat=1., val=1., con=1., rough=(.35, .95), bump=.003, spots=.18, var=.12, two=True, wear=None, grim=None, drip=None, dus=0., coat=0., sheen=0., spec=.4, fine=0., metal=0., moss=None):
    """폴리헤이븐 스캔 재질. size: 그림 한 장이 몇 m, co: 'uv'(조각 UV, 결이 u) 'obj'(상자 투영) 'world', rot: 결이 안 맞으면 90
    tint 곱하는 색, sat·val·con 채도·밝기·대비, rough 반들거림을 이 사이로, bump 요철 높이(m), spots 큰 얼룩, var 조각마다 밝기 차이, two 두 크기를 섞어 반복 티 없애기
    wear=(속색,세기) 모서리 닳음, grim=(z0,z1,색,세기), drip=(z0,길이,세기), dus 먼지, moss=(색,세기) 위·틈 이끼"""
    if name in _M and _M[name].name in bpy.data.materials: return _M[name]
    t = T(name); box = co != 'uv'; v = t.uv() if co == 'uv' else t.objco() if co == 'obj' else t.pos(); r = t.attr('rnd'); q = t.vec(r * 13.7, r * 7.9, 0.) if co == 'uv' else None
    v1 = t.map(v, 1. / size, rot); v1 = t.n('ShaderNodeVectorMath', {0: v1, 1: q}, operation='ADD') if q else v1; c = t.tex(ph(tex, 'diff'), v1, box=box); h = t.tex(ph(tex, 'disp'), v1, True, box) if ph(tex, 'disp') else t.noise(v, 20.); ro = t.tex(ph(tex, 'rough'), v1, True, box)
    if two: v2 = t.map(v1, .731, 0., (.37, .61, .13)); f = t.noise(v, 1.1 / size, 3).step(.42, .58); c = t.mix(f, c, t.tex(ph(tex, 'diff'), v2, box=box)); h = t.mix(f, h, t.tex(ph(tex, 'disp'), v2, True, box)) if ph(tex, 'disp') else h
    c = t.con(t.hsv(c, .5, sat, val), con); c = t.mul(c, tint) if tint else c; p = t.pos()
    if spots: c = t.mul(c, t.ramp(t.noise(p, .9, 5, .62), (.32, 1. - spots * 1.5), (.66, 1.)))
    if var: c = t.mul(c, t.gray(t.rng(r, 0., 1., 1. - var, 1. + var * .6, False)))
    ro = t.rng(ro, .15, .95, rough[0], rough[1], False) + (t.noise(p, 3.3, 4) - .5) * .16; H = h
    if fine: H = h + t.noise(p, 900., 2) * fine
    if moss: f = (t.xyz(t.nrm())[2] * .5 + (t.noise(p, 5., 6, .7) - .5) * 1.9 - h * .35).step(.42, .72); c = t.mix(f * moss[1], c, moss[0])
    if grim: c = grime(t, c, *grim)
    if drip: c = streak(t, c, drip[0], drip[1], k=drip[2])
    if wear: c, f = edges(t, c, *wear); H = H - f * .4
    if dus: c = dust(t, c, dus)
    return t.done(color=c, rough=ro.clamp(), bump=(H, bump), coat=coat, sheen=sheen, spec=spec, metal=metal)
def own(name, base, wh, rough=None, bump=.004, spec=.4, coat=0., grim=None, dus=0., sheen=0., sat=1., val=1., alpha=False, trans=0.):
    """우리가 그린 그림 재질: scene/tex/<base>_c.png(색) _r.png(반들거림) _h.png(높이). wh=(가로 m, 세로 m) → 미터 UV를 0~1로"""
    if name in _M and _M[name].name in bpy.data.materials: return _M[name]
    t = T(name); v = t.map(t.uv(), (1. / wh[0], 1. / wh[1], 1.)); P = lambda k: next((f'{OWN}/{base}_{k}.{e}' for e in ('png', 'jpg') if os.path.exists(f'{OWN}/{base}_{k}.{e}')), None); x = t.tex(P('c'), v, ext='EXTEND'); c = t.hsv(x, .5, sat, val) if (sat, val) != (1., 1.) else x
    ro = t.tex(P('r'), v, True, ext='EXTEND') if P('r') else (rough if rough is not None else .7); h = (t.tex(P('h'), v, True, ext='EXTEND'), bump) if P('h') else None
    if grim: c = grime(t, c, *grim)
    if dus: c = dust(t, c, dus)
    sh = t.bsdf(color=c, rough=ro, bump=h, spec=spec, coat=coat, sheen=sheen, alpha=K(t, x.s.node.outputs[1]) if alpha else 1.); return t.end(t.lucent(sh, c, trans) if trans else sh)
# ---------------------------------------------------------------- 자주 쓰는 재질
def plain(name, c, rough=.6, var=.1, spots=.12, bump=.0006, metal=0., coat=0., spec=.5, sss=0., wear=None, dus=0., grim=None, sc=40., sheen=0.):
    """무늬 없는 물건(칠·플라스틱·쇠). 그래도 얼룩과 잔 흠이 들어간다"""
    if name in _M and _M[name].name in bpy.data.materials: return _M[name]
    t = T(name); p = t.objco(); n = t.noise(p, 3.7, 6, .65); m = t.noise(p, sc, 4, .6); k = t.mul(c, t.ramp(n, (.3, 1. - spots * 1.6), (.7, 1.))); k = t.mul(k, t.gray(t.rng(t.attr('rnd'), 0., 1., 1. - var, 1. + var * .5, False))) if var else k; ro = t.math('ADD', (n - .5) * .22 + (m - .5) * .14, rough, clamp=True); H = m
    if grim: k = grime(t, k, *grim)
    if wear: k, f = edges(t, k, *wear); H = m - f * .8
    if dus: k = dust(t, k, dus)
    return t.done(color=k, rough=ro, bump=(H, bump), metal=metal, coat=coat, spec=spec, sss=sss, sheen=sheen)
def plastic(name, c, fade=.22, rough=.42, dirt=.5):
    """햇빛에 바랜 플라스틱(고무대야·바가지·소쿠리): 위쪽이 허옇게 바래고 가는 흠과 물때"""
    if name in _M and _M[name].name in bpy.data.materials: return _M[name]
    t = T(name); p = t.objco(); z = t.xyz(t.nrm())[2]; n = t.noise(p, 5., 6, .65); g = t.noise(t.map(p, (3., 3., 60.)), 4., 3, .6); w = tuple(x * .62 + .17 for x in c); k = t.mix((z.step(-.2, 1.) * .7 + n.step(.45, .75) * .5) * fade, c, w); k = t.mix(n.step(.52, .8) * dirt * .5, k, (.30, .27, .22)); return t.done(color=k, rough=t.math('ADD', (n - .5) * .3 + (g - .5) * .18, rough, clamp=True), bump=[(g, .0004), (n, .0008)], spec=.45, sss=.04)
def metal(name, c=(.62, .62, .62), rough=.32, dent=.0012, dull=.4, brush=0.):
    """양은·스테인리스·알루미늄: 우그러짐, 물때, 흐려진 자리"""
    if name in _M and _M[name].name in bpy.data.materials: return _M[name]
    t = T(name); p = t.objco(); n = t.noise(p, 4., 6, .65); s = t.noise(p, 70., 3, .6); d = t.noise(p, 9., 2, .4); k = t.mix(n.step(.45, .78) * dull, c, tuple(x * .55 for x in c)); b = [(d, dent), (s, .00015)]
    if brush: b.append((t.noise(t.map(p, (brush, brush, 2.)), 6., 2), .0001))
    return t.done(color=k, rough=t.math('ADD', n * .35 + (s - .5) * .12, rough - .12, clamp=True), bump=b, metal=1.)
def cloth(name, c=(.5, .5, .5), pic=None, wh=(1., 1.), weave=.0011, rough=.9, sheen=.35, trans=.0, fade=.15, bump=.0006, dirty=.0):
    """천. pic이 있으면 무늬 그림(scene/tex 안 경로), wh는 그림 한 장 크기. weave 올 간격(m), trans 비침"""
    if name in _M and _M[name].name in bpy.data.materials: return _M[name]
    t = T(name); u = t.uv(); k = t.tex(f'{OWN}/{pic}', t.map(u, (1. / wh[0], 1. / wh[1], 1.))) if pic else t.mul(c, t.gray(t.rng(t.attr('rnd'), 0., 1., .9, 1.06, False))); x, y, _ = t.xyz(t.map(u, 1. / weave)); w = t.math('SINE', x * 6.283) * t.math('SINE', y * 6.283); n = t.noise(u, 6., 6, .65); k = t.mix(n.step(.35, .75) * fade, k, t.hsv(k, .5, .75, 1.2)); k = t.mix(n.step(.55, .85) * dirty, k, (.22, .18, .13)); k = t.mul(k, t.gray(w * .05 + .97)); H = w * .5 + t.noise(u, 1. / weave * .12, 3); b = t.bump(H, bump); sh = t.bsdf(color=k, rough=rough, nrm=b, sheen=sheen, spec=.2); return t.end(t.lucent(sh, k, trans, b) if trans else sh)
def hanji(name='hanji', age=.4, k=.55):
    """창호지: 섬유 올, 누렇게 뜬 자리, 빛이 비침"""
    if name in _M and _M[name].name in bpy.data.materials: return _M[name]
    t = T(name); u = t.uv(); f = t.noise(t.map(u, (30., 260., 1.), 23.), 1., 4, .7) * .5 + t.noise(t.map(u, (240., 34., 1.), -31.), 1., 4, .7) * .5; n = t.noise(u, 2.6, 5, .6); c = t.mix(n.step(.35, .8) * age, (.80, .76, .66), (.62, .50, .33)); c = t.mul(c, t.gray(f * .35 + .80)); b = t.bump(f, .0003); return t.end(t.lucent(t.bsdf(color=c, rough=.85, nrm=b, spec=.2), c, k, b))
def glass(name='glass', dirt=.13, tint=(.93, .97, .95), wavy=.0004):
    """얇은 창유리(두께 없는 판에 쓴다): 비침 + 반사 + 물때"""
    if name in _M and _M[name].name in bpy.data.materials: return _M[name]
    t = T(name); p = t.pos(); b = t.bump(t.noise(p, 2.5, 2), wavy); g = t.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': .015, 'Normal': b}); a = t.n('ShaderNodeBsdfTransparent', {0: tint}); fr = t.n('ShaderNodeFresnel', {'IOR': 1.5, 'Normal': b}); s = t.n('ShaderNodeMixShader', {0: fr * 1.7, 1: a, 2: g}); d = t.noise(p, 3.1, 7, .7).step(.4, .85) * dirt; return t.end(t.n('ShaderNodeMixShader', {0: d, 1: s, 2: t.n('ShaderNodeBsdfDiffuse', {0: (.55, .53, .48)})}))
def glaze(name='onggi', c=(.075, .034, .016), hi=(.17, .085, .040), rough=.16):
    """옹기 유약: 흘러내린 짙고 옅은 자리, 손가락 물결 자국은 모양으로, 먼지와 물자국"""
    if name in _M and _M[name].name in bpy.data.materials: return _M[name]
    t = T(name); p = t.objco(); x, y, z = t.xyz(p); r = t.orand(); q = t.n('ShaderNodeVectorMath', {0: p, 1: t.vec(r * 31., r * 17., r * 9.)}, operation='ADD'); n = t.noise(t.map(q, (5., 5., 1.3)), 1., 6, .6, .8); s = t.noise(q, 60., 4, .6); k = t.mix(n.step(.34, .68), c, hi); k = t.mul(k, t.gray(t.rng(r, 0., 1., .75, 1.2, False))); k = t.mix(t.voro(q, 95.).step(.16, .05) * .35, k, (.02, .012, .008)); k = dust(t, k, .55); f = t.noise(q, 2.2, 6, .7).step(.5, .8); k = t.mix(f * .28, k, (.34, .30, .24)); return t.done(color=k, rough=t.math('ADD', f * .35 + (s - .5) * .10, rough, clamp=True), bump=[(n, .0012), (s, .0003)], spec=.6)
def emit(name, c, k):
    if name in _M and _M[name].name in bpy.data.materials: return _M[name]
    t = T(name); return t.end(t.n('ShaderNodeEmission', {0: c, 1: k}))
def hold(name='hold'):
    """완전히 가리는 검은 막(보이지 않는 뒤쪽)"""
    return plain(name, (.02, .02, .02), .9)
