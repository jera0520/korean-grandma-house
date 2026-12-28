"""assemble.py — 모듈을 다 모아 한 장면으로. 모듈은 build() 하나만 내놓으면 된다."""
import bpy, os, sys, math, json, time, importlib, traceback, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H) if H not in sys.path else None
from lib import core as C, light
import plan
MODS = ['house', 'room', 'table', 'maru', 'kitchen', 'yard', 'madang', 'jang', 'tree', 'village', 'body']
def sane(meshes, who=''):
    """블렌더를 끄는 망가진 그물을 찾아 비운다(이름을 찍는다): NaN, 없는 점을 가리키는 면, 터무니없이 큰 면"""
    for me in meshes:
        n, L = len(me.polygons), len(me.loops)
        if not n: continue
        v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); t = np.empty(n, 'i4'); me.polygons.foreach_get('loop_total', t); li = np.empty(L, 'i4'); me.loops.foreach_get('vertex_index', li); bad = []
        if not np.isfinite(v).all(): bad.append(f'NaN {int((~np.isfinite(v)).sum())}')
        if np.abs(v[np.isfinite(v)]).max(initial=0) > 1e5: bad.append('너무 먼 점')
        if t.max() > 256 or t.min() < 3: bad.append(f'면 크기 {t.min()}~{t.max()}')
        if L and (li.max() >= len(me.vertices) or li.min() < 0): bad.append('없는 점을 가리킴')
        if bad: print(f'BUILD {who} 망가진 그물 실패: {me.name} {bad}', flush=True); me.clear_geometry()
FAILED = []
def fallen(names, who=''):
    """물리 계산에서 바닥을 뚫고 떨어진 것을 지운다(땅 밑 5m보다 아래)"""
    for q in [o for o in bpy.data.objects if o.name in names and o.type == 'MESH' and not o.hide_render]:
        if q.matrix_world.translation.z < -5 and (q.matrix_world @ __import__('mathutils').Vector(q.bound_box[1])).z < -5: print(f'BUILD {who} 땅 밑으로 떨어진 것 지움: {q.name} z {q.matrix_world.translation.z:.0f}', flush=True); bpy.data.objects.remove(q)
def build(mods=None, skip=(), day='day'):
    light.setup(**({'sun': 0.} if day == 'soft' else {})); mods = MODS if (not mods or mods == ['all']) else mods; import block
    for m in mods:
        if m in skip: continue
        t = time.time(); n = len(bpy.data.objects)
        if os.environ.get('MOD_' + m): print(f'BUILD {m} 다른 판을 씀: {os.environ["MOD_" + m]}', flush=True)      # MOD_kitchen=mod_kitchen_w 처럼 주면 살아 있는 파일 대신 그 사본으로 짓는다(고치는 동안 긴 렌더에 섞이지 않게)
        only = [q for q in os.environ.get('REAL', '').split(',') if q and q != 'all']; real = os.path.exists(f'{H}/mod_{m}.py') and (not only or m in only); f = None if real else getattr(block, m, None)
        if not real and not f: continue
        old = set(bpy.data.meshes.keys()); had = set(bpy.data.objects.keys())
        try: C.begin(m); (importlib.import_module(os.environ.get('MOD_' + m) or 'mod_' + m).build if real else f)(); sane([q for q in bpy.data.meshes if q.name not in old], m); bpy.context.view_layer.update(); fallen(set(bpy.data.objects.keys()) - had, m); print(f'BUILD {m}{"" if real else "(대강 모형)"} {time.time() - t:.1f}s 물건 {len(bpy.data.objects) - n}', flush=True)
        except Exception: FAILED.append(m); print(f'BUILD {m} 실패\n' + ''.join(traceback.format_exc().splitlines(True)[-6:]), flush=True)
    if bpy.context.scene.rigidbody_world: bpy.ops.rigidbody.world_remove()
def settings(w, h, spp, final):
    s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = w, h, 100, plan.FPS; p = bpy.context.preferences.addons['cycles'].preferences; gpu = None
    for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):      # 있는 그래픽카드를 찾아 쓰고, 없으면 CPU로 그린다
        try: p.compute_device_type = kind; p.get_devices()
        except Exception: continue
        if any(d.type == kind for d in p.devices): gpu = kind; break
    for d in p.devices: d.use = d.type == gpu
    print('그리는 장치', gpu or 'CPU', flush=True)
    c = s.cycles; c.device = 'GPU' if gpu else 'CPU'; c.samples = spp; c.use_adaptive_sampling = not final; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; c.denoising_use_gpu = bool(gpu); c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 10, 6, 4, 6, 24; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 8.; c.sample_clamp_direct = 0.; c.blur_glossy = .6
    r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'DWAA'; r.image_settings.color_mode = 'RGB'; r.use_file_extension = False; r.use_persistent_data = final; r.use_motion_blur = False; s.view_settings.view_transform = 'Raw'
    if not final: r.use_simplify = True; c.texture_limit_render = '1024'        # 미리보기는 그림을 1024로 줄여 메모리를 아낀다
def camera(fov=72.):
    s = bpy.context.scene; d = bpy.data.cameras.new('CAM'); d.sensor_fit = 'VERTICAL'; d.sensor_height = 24.; d.angle_y = math.radians(fov); d.clip_start, d.clip_end = .02, 4000.; o = bpy.data.objects.new('CAM', d); s.collection.objects.link(o); s.camera = o; p = H + '/camera.json'
    if os.path.exists(p):
        J = json.load(open(p)); o.rotation_mode = 'QUATERNION'
        for i, f in enumerate(J['frames']): o.location = f['p']; o.rotation_quaternion = f['q']; o.keyframe_insert('location', frame=i + 1); o.keyframe_insert('rotation_quaternion', frame=i + 1)
        s.frame_start, s.frame_end = 1, len(J['frames'])
    return o
