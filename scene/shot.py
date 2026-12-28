"""shot.py — Blender 안에서 집을 짓고 그림을 뽑는다. house.py가 부른다.
영상 장면(--frames)은 4일차 영상과 같은 카메라 길, 같은 초점, 같은 씨앗으로 그린다. 가장자리를 3% 넓게 그려 두면 post/phone.py가 손떨림을 넣으며 1080x1350으로 자른다."""
import builtins, bpy, sys, os, argparse, time, math, json, numpy as np
_open = builtins.open      # 한국어 윈도에서도 글 파일을 UTF-8로 읽게
def _u8(f, mode='r', *a, **k):
    if 'b' not in mode and len(a) < 2: k.setdefault('encoding', 'utf-8')
    return _open(f, mode, *a, **k)
builtins.open = _u8
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/scene')
ap = argparse.ArgumentParser(); A = ap.add_argument
A('--frames', default=''); A('--cam', default=''); A('--look', default=''); A('--fov', type=float, default=60.); A('--res', default=''); A('--spp', type=int, default=64); A('--exr', required=True); A('--jobs', required=True); A('--save', default=''); A('--light', action='store_true')
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:]); t0 = time.time(); os.makedirs(a.exr, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import assemble as AS, plan
from mathutils import Vector
AS.build([m for m in AS.MODS if not (a.cam and m == 'body')])      # body는 휴대폰을 든 사람의 그림자. 내가 정한 자리에서 볼 때는 뺀다
if AS.FAILED: print('실패한 모듈', AS.FAILED, flush=True); sys.exit(3)
s = bpy.context.scene; W, H = map(int, (a.res or ('1080x1350' if a.cam else '1112x1390')).split('x')); AS.settings(W, H, a.spp, True)
over = H / plan.RES[1] if H > plan.RES[1] and not a.cam else 1.; cam = AS.camera(math.degrees(2 * math.atan(math.tan(math.radians(a.fov if a.cam else 72.) / 2) * over)))
if a.light: s.render.use_simplify = True; s.cycles.texture_limit_render = '1024'      # 그림을 1024로 줄여 메모리를 아낀다
s.cycles.volume_biased = True; s.cycles.volume_step_rate = 3.
for o in bpy.data.objects:
    if o.type == 'VOLUME' and o.name.startswith('kitchen_fire'): o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = False
d = cam.data.dof; d.use_dof = True; d.aperture_fstop = 6.2
if a.cam:
    p, q = [Vector([float(v) for v in x.split(',')]) for x in (a.cam, a.look)]; cam.animation_data_clear(); cam.rotation_mode = 'QUATERNION'; cam.location = p; cam.rotation_quaternion = (q - p).to_track_quat('-Z', 'Y'); d.focus_distance = (q - p).length; F = [1336]      # 1336번 장: 부엌에 불이 타고 있는 때
else:
    for i, z in enumerate(json.load(open(R + '/scene/focus.json'))): d.focus_distance = z; d.keyframe_insert('focus_distance', frame=i + 1)
    F = [min(max(int(f), 1), plan.FRAMES) for f in a.frames.split(',')]
print(f'지은 시간 {time.time() - t0:.0f}초', flush=True)
import OpenImageIO as oi
def slim(src, dst):
    """여러 겹 EXR에서 색(half)과 깊이(half)만 따로 남긴다"""
    i = oi.ImageInput.open(src); c = z = None; k = 0
    while i.seek_subimage(k, 0):
        sp = i.spec(); nm = list(sp.channelnames); x = i.read_image(k, 0, 0, sp.nchannels, oi.FLOAT); q = lambda t: next((j for j, n in enumerate(nm) if n.endswith(t)), None)
        if q('Combined.R') is not None: c = x[..., [q('Combined.R'), q('Combined.G'), q('Combined.B')]]
        if q('Depth.Z') is not None: z = x[..., [q('Depth.Z')]]
        k += 1
    i.close()
    for path, x, names, comp in ((dst[:-4] + '_z.exr', np.minimum(z, 6e4), ('Z',), 'zip'), (dst, c, ('R', 'G', 'B'), 'dwaa:30')):
        sp = oi.ImageSpec(x.shape[1], x.shape[0], x.shape[2], oi.HALF); sp.channelnames = names; sp['compression'] = comp; o = oi.ImageOutput.create(path); o.open(path, sp); o.write_image(np.ascontiguousarray(x.astype('f4'))); o.close()
    os.remove(src)
s.view_layers[0].use_pass_z = True; im = s.render.image_settings
try: im.media_type = 'MULTI_LAYER_IMAGE'
except Exception: pass
im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA'; jobs = []
for f in F:
    t = time.time(); s.frame_set(f); s.cycles.seed = f * 7919 % 100003; e = os.path.join(a.exr, 'cam_00001.exr' if a.cam else f'f_{f:05d}.exr'); s.render.filepath = os.path.join(a.exr, 'raw.exr'); bpy.ops.render.render(write_still=True); slim(s.render.filepath, e); jobs.append(e); print(f'그림 {len(jobs)}/{len(F)} {time.time() - t:.0f}초', flush=True)
if a.save: bpy.ops.wm.save_as_mainfile(filepath=a.save, compress=True); print('저장', a.save, flush=True)
json.dump(jobs, open(a.jobs, 'w'))
