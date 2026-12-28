"""block.py — 아직 안 지은 모듈 자리에 세우는 대강 모형(자리·크기 기준). mod_<이름>.py가 생기면 그 모듈은 이 모형을 쓰지 않는다."""
import math, numpy as np
from lib import core as C, mats as M, light
from plan import *
import plan as P
def _wall(b, x0, x1, y0, y1, z0, z1, hole=None, mat=0):
    """x로 뻗은 벽, hole=(hx0,hx1,hz0,hz1)"""
    Q = [(x0, x1, z0, z1)] if not hole else [(x0, hole[0], z0, z1), (hole[1], x1, z0, z1), (hole[0], hole[1], z0, hole[2]), (hole[0], hole[1], hole[3], z1)]
    for a, c, e, f in Q:
        if c - a > .001 and f - e > .001: b.box(((a + c) / 2, (y0 + y1) / 2, (e + f) / 2), (c - a, y1 - y0, f - e), mat=mat, bev=.002)
def house():
    wd = M.pbr('bk_wood', 'rough_wood', 1.2, val=.55); ps = M.pbr('bk_plaster', 'worn_plaster_wall', 2.2, 'world', val=1.1); ce = M.pbr('bk_cement', 'concrete_floor_02', 2., 'world'); rf = M.pbr('bk_roof', 'grey', 1., 'world') if False else M.plain('bk_roof', (.16, .155, .15), .85); bd = M.pbr('bk_board', 'weathered_brown_planks', 1.6, val=.8)
    b = C.B(1); b.box((1.35, .125, .15), (9.7, 1.85, .30), mat=0, bev=.02); b.box((-5., -.35, .06), (3.0, .9, .12), mat=0, bev=.02); b.obj('bk_gidan', [ce])
    b = C.B(2); x = np.arange(-3.2, 5.85, .19); b.box(np.stack([x + .095, np.full_like(x, .565), np.full_like(x, .73)], 1), (.186, .97, .04), grain=1); b.beam((-3.3, .12, .66), (5.9, .12, .66), .12, .1); b.obj('bk_maru', [bd]) ; b = C.B(3)
    for c in COLS: b.box((c, 0, 1.47), (.17, .17, 2.35 if c > -3.4 else 2.9))
    b.beam((-6.3, 0, 2.72), (5.9, 0, 2.72), .16, .2); y = np.linspace(-6.4, 6., 34); b.beam(np.stack([y, np.full_like(y, EAVE_Y), np.full_like(y, EAVE_Z + .05)], 1), np.stack([y, np.full_like(y, 1.2), np.full_like(y, EAVE_Z + .05 + 2.15 * .55)], 1), .09, .09); b.obj('bk_frame', [wd]); b = C.B(4)
    _wall(b, ANBANG[0], ANBANG[1], WALL_Y, WALL_Y + .1, .3, 3., (DOOR[0], DOOR[1], DOOR[2], DOOR[3])); _wall(b, MARUBANG[0], 5.9, WALL_Y, WALL_Y + .1, .3, 3., (.7, 2.8, .8, 2.5)); _wall(b, KIT[0], KIT[1], 0, .12, 0, 3., KDOOR); b.box((-6.3, 2.3, 1.5), (.12, 4.6, 3.)); b.box((5.9, 2.8, 1.5), (.12, 3.6, 3.)); b.box((-.2, BACK_Y, 1.5), (12.2, .12, 3.)); b.box((-3.3, .55, 1.6), (.1, 1.1, 2.7)); b.obj('bk_walls', [ps])
    e0, e1 = -7.1, 6.7; z = EAVE_Z + .14; V = np.array([(e0, EAVE_Y, z), (e1, EAVE_Y, z), (4.4, RIDGE_Y, RIDGE_Z), (-4.8, RIDGE_Y, RIDGE_Z), (e0, 5.65, z), (e1, 5.65, z)]); b = C.B(5); b.add(V, [[(0, 1, 2, 3), (5, 4, 3, 2)], [(1, 5, 2), (4, 0, 3)]], V[:, :2], smooth=False); b.obj('bk_roof', [rf]); hj = M.hanji('bk_hanji')
    for s, x0, rz in ((-1, DOOR[0], -9), (1, DOOR[1], 180 + 118)):      # 서쪽 짝은 거의 닫혀 창호지가 빛나고, 동쪽 짝은 바깥으로 열림
        b = C.B(6); w, h = .74, DOOR[3] - DOOR[2]
        with b.at((x0, WALL_Y - .02, DOOR[2]), rz=rz):
            for q in (0, w): b.box((q * .96 + .015, 0, h / 2), (.045, .035, h), mat=0)
            for q in (0, h): b.box((w / 2, 0, q * .97 + .02), (w, .035, .045), mat=0)
            g = np.linspace(.07, w - .05, 9); b.box(np.stack([g, np.zeros(9), np.full(9, h / 2)], 1), (.010, .018, h), mat=0, wear=.002); b.box(np.stack([np.full(7, w / 2), np.zeros(7), np.array([.3, .36, .8, .86, .92, 1.4, 1.46])], 1), (w, .018, .010), mat=0, wear=.002); b.grid([[(0, .012, 0), (w, .012, 0)], [(0, .012, h), (w, .012, h)]], mat=1)
        b.obj('bk_doorleaf', [wd, hj])
def room():
    x0, x1, y0, y1 = ROOM; fl = M.pbr('bk_jangpan', 'old_linoleum_flooring_01', 1.1, 'world', rough=(.12, .5), two=False, coat=.2); wp = M.plain('bk_paper', (.62, .56, .46), .85); b = C.B(1); b.sheet(x0, x1, y0, y1, Z_ROOM, .5); b.obj('bk_floor', [fl]); b = C.B(2); b.box(((x0 + x1) / 2, y1 + .05, 1.9), (3.6, .1, 2.3)); b.box((x0 - .04, 2.55, 1.9), (.08, 2.8, 2.3)); b.box((x1 + .04, 2.55, 1.9), (.08, 2.8, 2.3)); b.box((-1.5, 2.55, CEIL + .03), (3.6, 2.9, .06)); b.obj('bk_roomwall', [wp]); b = C.B(3); b.box((-2.75, 3.6, 1.75), (.85, .6, 1.85)); b.box((-.3, 3.6, 1.1), (.9, .45, .55)); b.obj('bk_closet', [M.pbr('bk_dark', 'old_wooden_floor_02', 1.2)])
    b = C.B(4); b.box((-.45, 2.6, .86), (.9, 1.5, .12), bev=.05); b.obj('bk_yo', [M.plain('bk_red', (.42, .06, .08), .9)]); light.portal('bk_portal', (-1.6, 1.04, 1.73), (-1.6, 3., 1.5), 1.5, 1.6)
def table():
    x, y, r = TABLE; al = M.metal('bk_alu'); b = C.B(1); b.lathe([(0, 1.066), (r - .02, 1.066), (r, 1.085), (r + .004, 1.083), (r - .012, 1.055), (0, 1.055)], (x, y, 0), 64); [b.cyl((x + .2 * math.cos(a), y + .2 * math.sin(a), Z_ROOM), (x + .17 * math.cos(a), y + .17 * math.sin(a), 1.055), .006) for a in (.7, 2.3, 3.9, 5.5)]; b.obj('bk_sang', [al]); b = C.B(2); [b.blob((x + dx, y + dy, 1.095), (.032, .032, .028), 3, .03) for dx, dy in ((.05, .1), (.12, .07), (.09, .15))]; b.obj('bk_gyul', [M.plain('bk_orange', (.75, .26, .02), .45)]); b = C.B(3); b.lathe([(0, 1.066), (.03, 1.066), (.038, 1.145), (.035, 1.145), (.028, 1.075), (0, 1.075)], (x - .1, y + .05, 0), 40); b.obj('bk_cup', [M.plain('bk_white', (.75, .74, .7), .25)])
def maru():
    b = C.B(1); [b.box((x, .3, 2.2), (.13, .11, .2), bev=.03) for x in (.6, .85, 1.1, 1.35)]; b.obj('bk_meju', [M.plain('bk_meju', (.32, .19, .09), .9)]); b = C.B(2); b.box((-1.55, -.28, .4), (.9, .38, .2), bev=.04); b.obj('bk_daetdol', [M.pbr('bk_stone', 'concrete_floor_02', 1.)])
def kitchen():
    dk = M.pbr('bk_soot', 'worn_plaster_wall', 1.6, 'world', val=.35, sat=.8); b = C.B(1); b.sheet(KIT[0] + .1, KIT[1], .1, 4.5, Z_KIT, .5); b.obj('bk_kfloor', [M.pbr('bk_dirt', 'dirt_floor', 1.4, 'world', val=.6)]); x0, x1, y0, y1, z = STOVE; b = C.B(2)
    b.box(((x0 + x1) / 2, (y0 + y1) / 2, z / 2 + .0), (x1 - x0, y1 - y0, z), bev=.03); b.box((-3.36, 2.3, 1.5), (.06, 4.5, 3.)); b.box((-6.2, 2.3, 1.5), (.06, 4.5, 3.)); b.box((-4.8, 4.5, 1.5), (3., .06, 3.)); b.obj('bk_stove', [dk]); b = C.B(3)
    for x, y, r in SOT: b.lathe([(0, z + .22), (r * .5, z + .20), (r * .96, z + .13), (r * 1.08, z + .11), (r * 1.06, z + .08), (r, z + .07), (r * .98, z)], (x, y, 0), 48)
    b.obj('bk_sot', [M.metal('bk_iron', (.05, .05, .055), .5)]); b = C.B(4); b.box((x0 - .005, 1.55, .17), (.02, .34, .3), bev=.05); b.obj('bk_fire', [M.emit('bk_fire', (1., .32, .06), 14.)]); light.lamp('bk_firelamp', (-4.3, 1.55, .25), 14.); light.portal('bk_kportal', (-4.7, -.02, 1.), (-4.7, 2, 1.), 1., 1.95)
def yard():
    x0, x1, y0, y1 = YARD; b = C.B(1); b.sheet(x0 - .3, x1 + .3, y0 - .3, -.3, 0., 1.); b.obj('bk_ground', [M.pbr('bk_yard', 'concrete_floor_02', 2.6, 'world', val=1.15, sat=.7)]); w = M.pbr('bk_block', 'worn_mossy_plasterwall', 2., 'world'); b = C.B(2); h = WALL_H
    b.box(((x0 + GATE[0]) / 2, y0 - .08, h / 2), (GATE[0] - x0, .15, h)); b.box(((x1 + GATE[1]) / 2, y0 - .08, h / 2), (x1 - GATE[1], .15, h)); b.box((x0 - .08, (y0 + 1.) / 2, h / 2), (.15, 1. - y0, h)); b.box((x1 + .08, (y0 + 1.) / 2, h / 2), (.15, 1. - y0, h)); [b.box((g, y0 - .08, .95), (.32, .3, 1.95)) for g in GATE]; b.obj('bk_dam', [w]); b = C.B(3); g0, g1 = GATE; b.box((g0 + .62, y0 - .05, .95), (1.02, .04, 1.7))
    with b.at((g1 - .16, y0 - .05, 0), rz=62): b.box((-.52, 0, .95), (1.02, .04, 1.7))
    b.obj('bk_gate', [M.plain('bk_blue', (.03, .13, .42), .45)])
def madang():
    b = C.B(4); p, q = map(np.array, LINE); u, v = np.meshgrid(np.linspace(.22, .62, 30), np.linspace(0, 1, 20)); X = p + (q - p) * u[..., None]; X[..., 2] += -.12 - v * 1.35; X[..., 1] += .04 * np.sin(u * 60) * v; b.grid(X); b.obj('bk_blanket', [M.cloth('bk_cloth', (.6, .22, .25), trans=.35)]); C.wire('bk_line', p, q, .12, .004, M.plain('bk_rope', (.1, .3, .2), .7)); b = C.B(5); b.box(((DECK[0] + DECK[1]) / 2, (DECK[2] + DECK[3]) / 2, DECK[4] - .03), (DECK[1] - DECK[0], DECK[3] - DECK[2], .05)); [b.box((x, y, .17), (.09, .09, .34)) for x in (DECK[0] + .1, DECK[1] - .1) for y in (DECK[2] + .1, DECK[3] - .1)]; b.obj('bk_deck', [M.pbr('bk_deck', 'weathered_planks', 1.5)]); b = C.B(6); [b.lathe([(0, .02), (r, .02), (r * 1.25, h), (r * 1.18, h), (r * .95, .04), (0, .04)], (x, y, 0), 48) for x, y, r, h in ((-6.2, -2.6, .36, .3), (-5.8, -3.1, .26, .24))]; b.obj('bk_daeya', [M.plastic('bk_red2', (.45, .05, .03))])
def jang():
    x0, x1, y0, y1, z = JANG; b = C.B(1); b.box(((x0 + x1) / 2, (y0 + y1) / 2, z / 2), (x1 - x0, y1 - y0, z), bev=.03); b.obj('bk_jd', [M.pbr('bk_jdst', 'old_stone_wall', 1.6, 'obj')]); g = M.glaze('bk_onggi'); r = np.random.default_rng(3)
    for i in range(13):
        h = [.75, .62, .5, .38][min(3, i // 3)]; x = x0 + .35 + (i % 4) * .62 + r.random() * .08; y = y0 + .4 + (i // 4) * .56 + r.random() * .08; R = h * .36; b = C.B(i); t = np.linspace(0, 1, 14); b.lathe([(0, 0)] + [(R * (.62 + .62 * math.sin(math.pi * (q * .82 + .1)) ** 1.2 * (1 - .15 * q)), q * h) for q in t] + [(R * .8, h * 1.03)]); b.lathe([(R * .95, h * 1.01), (R * .97, h * 1.05), (R * .5, h * 1.13), (0, h * 1.15)]); b.obj(f'bk_dok{i}', [g], (x, y, z))
def tree():
    r = np.random.default_rng(5); b = C.B(1); tip = []
    def grow(p, d, L, R, k):
        n = 6; Q = [p]
        for i in range(n): d = C.unit(d + r.normal(size=3) * .16 + np.array([0, 0, .05 if k < 2 else -.02])); Q.append(Q[-1] + d * L / n)
        b.tube(Q, np.linspace(R, R * .55, n + 1), max(4, 12 - k * 2), 0, False)
        if k >= 5: tip.append(Q[-1]); return
        for _ in range(3 if k else 4): a = r.normal(size=3); a -= d * (a @ d); grow(Q[r.integers(3, n + 1)], C.unit(d + C.unit(a) * r.uniform(.6, 1.1)), L * r.uniform(.6, .82), R * .52, k + 1)
    grow(np.array([TREE[0], TREE[1], -.05]), np.array([.06, .02, 1.]), 1.5, .15, 0); b.obj('bk_tree', [M.pbr('bk_bark', 'tree_bark_03', .7, val=.5)]); T = np.array(tip); T = T[(T[:, 2] > 2.)]; I = r.choice(len(T), min(70, len(T)), False); g = C.B(2); g.blob((0, 0, -.04), (.036, .036, .032), 3, .03); o = g.obj('bk_gam', [M.plain('bk_gam', (.72, .15, .015), .35, sss=.1)]); C.scatter('bk_gams', [o], T[I], seed=1); o.hide_render = True
def village():
    g = M.plain('bk_hill', (.10, .085, .055), .95, sc=3.); b = C.B(1)
    for k, (d, h, s) in enumerate(((95, 15, .02), (190, 38, .011), (420, 74, .005))):
        a = np.linspace(0, 2 * np.pi, 180); H = h * (.55 + 1.5 * (C.fbm(np.stack([np.cos(a) * 2.2 + k * 9, np.sin(a) * 2.2, a * 0], 1), 4, 3 + k) + .28)); az = (90 - np.degrees(a)) % 360; H = np.minimum(H, d * math.tan(math.radians(13)) * (1 - .55 * np.exp(-((az - SUN_AZ) / 26) ** 2))); P0 = np.stack([np.cos(a) * d, np.sin(a) * d, a * 0 - 1.], 1); P1 = np.stack([np.cos(a) * d * 1.5, np.sin(a) * d * 1.5, H], 1); b.grid(np.stack([P0, P0 * .4 + P1 * .6, P1]), rnd=k / 3)
    b.obj('bk_hills', [g]); b = C.B(2); b.sheet(-160, 160, -160, 160, -.06, 20.); b.obj('bk_field', [M.pbr('bk_field', 'dirt', 9., 'world', val=.9)]); b = C.B(3)
    for x, y, w, l, h, m in ((-8, -19, 9, 6, 2.6, 0), (6, -21, 8, 6, 2.8, 1), (-17, -9, 6, 8, 2.6, 1), (15, -7, 6, 9, 2.7, 0)):
        b.box((x, y, h / 2), (w, l, h), mat=2); z = h + 1.5; V = np.array([(x - w * .58, y - l * .6, h), (x + w * .58, y - l * .6, h), (x + w * .58, y + l * .6, h), (x - w * .58, y + l * .6, h), (x - w * .5, y, z), (x + w * .5, y, z)]); b.add(V, [[(0, 1, 5, 4), (2, 3, 4, 5)], [(1, 2, 5), (3, 0, 4)]], V[:, :2], mat=m, smooth=False)
    b.obj('bk_houses', [M.plain('bk_rblue', (.05, .16, .35), .6), M.plain('bk_rorange', (.45, .13, .05), .6), M.plain('bk_hw', (.55, .53, .47), .8)]); b = C.B(4); [b.cyl((x, y, 0), (x, y, 8), .15, .1) for x, y in ((-9.5, -13.5), (9, -13.8), (27, -14))]; b.obj('bk_poles', [M.plain('bk_pole', (.4, .39, .37), .8)]); [C.wire(f'bk_w{i}', (-9.5, -13.5, 7.2 + i * .3), (9, -13.8, 7.2 + i * .3), .5, .012, M.plain('bk_wire', (.02, .02, .02), .5)) for i in range(3)]
