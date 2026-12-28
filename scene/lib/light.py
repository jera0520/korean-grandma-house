"""light.py — 해와 하늘. 모듈은 전등이나 불빛만 스스로 둔다."""
import bpy, math
from mathutils import Vector
from . import core as C
import plan
def setup(sun=11., sky=1., fill=1.9, cap=9., color=(1., .885, .69), soft=.45):
    """sun 해 세기(하늘 그림을 잰 값: 하늘 1일 때 해 13.5), sky 카메라에 보이는 하늘 밝기, fill 그늘을 채우는 하늘빛을 몇 배로(휴대폰이 그늘을 끌어올리는 만큼), soft 그 빛의 파란색을 얼마나 뺄지"""
    s = bpy.context.scene; l = bpy.data.lights.new('SUN', 'SUN'); l.energy = sun; l.color = color; l.angle = math.radians(.55); o = bpy.data.objects.new('SUN', l); s.collection.objects.link(o); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(plan.SUN).to_track_quat('Z', 'Y')
    w = bpy.data.worlds.new('SKY'); s.world = w; w.use_nodes = True; g = w.node_tree; g.nodes.clear(); N, L = g.nodes.new, g.links.new
    out, bg, tc, mp, env, lp = N('ShaderNodeOutputWorld'), N('ShaderNodeBackground'), N('ShaderNodeTexCoord'), N('ShaderNodeMapping'), N('ShaderNodeTexEnvironment'), N('ShaderNodeLightPath'); env.image = bpy.data.images.load(C.PH + '/hdri/sky_smooth_4k.exr', check_existing=True)
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(ROT)); L(tc.outputs['Generated'], mp.inputs[0]); L(mp.outputs[0], env.inputs[0])
    cl = N('ShaderNodeMix'); cl.data_type = 'RGBA'; cl.blend_type = 'DARKEN'; cl.inputs[0].default_value = 1.; cl.inputs[7].default_value = (cap, cap, cap, 1); L(env.outputs[0], cl.inputs[6])                 # 그림 속 해는 눌러 둔다(해는 등으로 따로)
    st = N('ShaderNodeMix'); st.data_type = 'FLOAT'; st.inputs[2].default_value = sky * fill; st.inputs[3].default_value = sky; m = N('ShaderNodeMath'); m.operation = 'MAXIMUM'; L(lp.outputs['Is Camera Ray'], m.inputs[0]); L(lp.outputs['Is Glossy Ray'], m.inputs[1]); L(m.outputs[0], st.inputs[0]); hs, mc = N('ShaderNodeHueSaturation'), N('ShaderNodeMix'); hs.inputs['Saturation'].default_value = 1. - soft; L(cl.outputs[2], hs.inputs['Color']); mc.data_type = 'RGBA'; L(m.outputs[0], mc.inputs[0]); L(hs.outputs[0], mc.inputs[6]); L(cl.outputs[2], mc.inputs[7]); L(mc.outputs[2], bg.inputs[0]); L(st.outputs[0], bg.inputs[1]); L(bg.outputs[0], out.inputs[0])
    w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024; return o
ROT = 13.3        # 하늘 그림의 해(방위 126도)를 우리 해(139.3도)에 맞춘다
def portal(name, loc, look, sx, sy):
    """문·창 구멍에 세우는 빛 길잡이(렌더 잡티가 줄어든다). look: 빛이 들어가는 쪽 점"""
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = sx, sy; l.cycles.is_portal = True; o = bpy.data.objects.new(name, l); C.link(o); o.location = loc; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y'); return o
def lamp(name, loc, power, color=(1., .62, .32), r=.03):
    l = bpy.data.lights.new(name, 'POINT'); l.energy = power; l.color = color; l.shadow_soft_size = r; o = bpy.data.objects.new(name, l); C.link(o); o.location = loc; return o
