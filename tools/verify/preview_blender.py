"""블렌더(Cycles) 미리보기: 세계수 LOD0 메시 + 새 문양 + HQ_ZoneFX 가 실제로 만든 Beam·입자·조명(fx_dump.json)을 가산 혼합 카드로 그려 본다.
로블록스 렌더러와 똑같지는 않다. 빛줄기 자리·폭·겹침, 문양, 전체 구도를 확인하는 용도."""
import bpy, json, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix
D = 'src/PetRPG_HQ_v5.2/'
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'work/prev'
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
RES = (int(ARGS[1]), int(ARGS[2])) if len(ARGS) > 2 else (960, 540)
SAMPLES = int(ARGS[3]) if len(ARGS) > 3 else 48
VIEWS = ARGS[4].split(',') if len(ARGS) > 4 else ['A']
WITH_FX = (ARGS[5] != 'nofx') if len(ARGS) > 5 else True
OLD = (len(ARGS) > 5 and ARGS[5] == 'old')
os.makedirs(OUT, exist_ok=True)
def B(p): return Vector((p[0], -p[2], p[1]))          # 로블록스(+Y 위) -> 블렌더(+Z 위)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'; scene.cycles.samples = SAMPLES; scene.cycles.use_denoising = True
scene.cycles.transparent_max_bounces = 96; scene.cycles.max_bounces = 4; scene.cycles.diffuse_bounces = 2; scene.cycles.glossy_bounces = 1
scene.cycles.use_adaptive_sampling = True; scene.cycles.adaptive_threshold = 0.03
scene.render.resolution_x, scene.render.resolution_y = RES; scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'OPEN_EXR'; scene.render.image_settings.color_depth = '32'
scene.view_settings.view_transform = 'Standard'
scene.render.threads_mode = 'FIXED'; scene.render.threads = 4

# ---------------------------------------------------------------- 하늘·해·땅
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.42, 0.60, 0.95, 1); bg.inputs[1].default_value = 1.1
SUN = Vector((-0.33, 0.91, 0.24)).normalized()
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 3.2; sun.angle = math.radians(2.5); sun.color = (1.0, 0.96, 0.86)
so = bpy.data.objects.new('Sun', sun); scene.collection.objects.link(so)
so.rotation_euler = (-B(SUN)).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, -0.05)); ground = bpy.context.object
gm = bpy.data.materials.new('Ground'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.16, 0.36, 0.09, 1); gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95
ground.data.materials.append(gm)

# ---------------------------------------------------------------- 세계수 메시 (LOD0)
def import_lod0(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    keep = []
    for o in new:
        if o.type == 'MESH' and o.name.split('.')[0].endswith('LOD0') and 'FXTex' not in o.name: keep.append(o)
        else: bpy.data.objects.remove(o, do_unlink=True)
    return keep
pl = json.load(open(D + 'Data/placements.json'))['placements']
cache = {}
NOSHADOW = ('Canopy', 'Blossoms', 'TreeUpper', 'Island', 'Waterfall')
for p in pl:
    if not p['a'].startswith('WT_'): continue
    if p['a'] == 'WT_HolyLight' and not OLD: continue
    if p['a'] not in cache:
        cache[p['a']] = import_lod0(f"{D}Roblox_Import/{p['g']}/{p['a']}.glb"); first = True
    else: first = False
    for o in cache[p['a']]:
        if not first:
            o2 = o.copy(); scene.collection.objects.link(o2); o = o2
        o.rotation_mode = 'XYZ'      # glTF 가져오기는 쿼터니언 모드로 만들어서, 바꾸지 않으면 회전이 안 먹음
        o.location = B((p['x'], p['y'] - p.get('k', 0), p['z'])); o.rotation_euler = (0, 0, math.radians(p['r'])); o.scale = (p['s'],) * 3
        if any(k in o.name for k in NOSHADOW) or 'HolyLight' in o.name: o.visible_shadow = False
if not OLD:
    for o in import_lod0('work/holy_out/WT_HolyLight.glb'): o.visible_shadow = False
print('objects', len(bpy.data.objects))
if OLD:      # 옛 빛줄기: 네온 + 반투명 0.94 / 0.9 흉내
    for o in bpy.data.objects:
        if 'HolyLight_Rays' in o.name:
            m = bpy.data.materials.new(o.name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
            outn = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
            em.inputs[0].default_value = (1, 0.95, 0.72, 1); em.inputs[1].default_value = 1.6; mix.inputs[0].default_value = 0.1 if 'Core' in o.name else 0.06
            nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], outn.inputs[0])
            o.data.materials.clear(); o.data.materials.append(m)

# ---------------------------------------------------------------- 이펙트 (가산 혼합 카드)
fx = json.load(open('work/fx_dump.json'))
TEXDIR = 'work/holy_out/textures/'
images = {}
def tex_image(name):
    key = name.replace('tex:', '')
    if key not in images:
        img = bpy.data.images.load(os.path.abspath(f'{TEXDIR}WT_HolyLight_FXTex_{key}_ColorMap.png')); img.alpha_mode = 'STRAIGHT'
        images[key] = img
    return images[key]
GAIN = 1.4          # 세계수 구역 노출(0.5) 보정
def add_material(name, tex, ramp=None, c0=None, c1=None, strength=1.0, vcol=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    N = nt.nodes.new; Lk = nt.links.new
    outn = N('ShaderNodeOutputMaterial'); add = N('ShaderNodeAddShader'); trn = N('ShaderNodeBsdfTransparent'); em = N('ShaderNodeEmission')
    uv = N('ShaderNodeTexCoord'); im = N('ShaderNodeTexImage'); im.image = tex_image(tex); im.extension = 'CLIP'
    Lk(uv.outputs['UV'], im.inputs['Vector'])
    mul = N('ShaderNodeMath'); mul.operation = 'MULTIPLY'; Lk(im.outputs['Alpha'], mul.inputs[0])
    colmix = N('ShaderNodeMixRGB'); colmix.blend_type = 'MULTIPLY'; colmix.inputs[0].default_value = 1.0; Lk(im.outputs['Color'], colmix.inputs[1])
    if vcol:
        vc = N('ShaderNodeVertexColor'); vc.layer_name = 'Col'
        Lk(vc.outputs['Color'], colmix.inputs[2]); mul.inputs[1].default_value = strength * GAIN
    else:
        sep = N('ShaderNodeSeparateXYZ'); Lk(uv.outputs['UV'], sep.inputs[0])
        cr = N('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'LINEAR'
        els = cr.color_ramp.elements
        for i, (t, v) in enumerate(ramp):
            e = els[i] if i < 2 and i < len(els) else els.new(t)
            e.position = t; e.color = (1 - v, 1 - v, 1 - v, 1)
        Lk(sep.outputs['X'], cr.inputs[0])
        grad = N('ShaderNodeMixRGB'); grad.inputs[1].default_value = (*c0, 1); grad.inputs[2].default_value = (*c1, 1); Lk(sep.outputs['X'], grad.inputs[0])
        Lk(grad.outputs[0], colmix.inputs[2])
        m2 = N('ShaderNodeMath'); m2.operation = 'MULTIPLY'; Lk(cr.outputs['Color'], m2.inputs[0]); m2.inputs[1].default_value = strength * GAIN
        Lk(m2.outputs[0], mul.inputs[1])
    Lk(colmix.outputs[0], em.inputs['Color']); Lk(mul.outputs[0], em.inputs['Strength'])
    Lk(trn.outputs[0], add.inputs[0]); Lk(em.outputs[0], add.inputs[1]); Lk(add.outputs[0], outn.inputs['Surface'])
    return m
def camera_only(o):
    o.visible_diffuse = False; o.visible_glossy = False; o.visible_transmission = False; o.visible_volume_scatter = False; o.visible_shadow = False
def srgb2lin(c): return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

fx_objs = []
def build_fx(cam_pos):
    for o in fx_objs: bpy.data.objects.remove(o, do_unlink=True)
    fx_objs.clear()
    if not WITH_FX or OLD: return
    cp = Vector(cam_pos)
    # ---- Beam
    for bi, b in enumerate(fx['beams']):
        p0, p1 = B(b['p0']), B(b['p1']); axis = (p1 - p0).normalized(); SEG = 8
        verts, uvs, faces = [], [], []
        for s in range(SEG + 1):
            t = s / SEG; c = p0.lerp(p1, t); w = b['w0'] + (b['w1'] - b['w0']) * t
            side = axis.cross(cp - c)
            side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
            verts += [c - side * w / 2, c + side * w / 2]; uvs += [(t, 0), (t, 1)]
            if s: i = len(verts) - 4; faces.append((i, i + 1, i + 3, i + 2))
        me = bpy.data.meshes.new(f'beam{bi}'); me.from_pydata([tuple(v) for v in verts], [], faces)
        uvl = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li in poly.loop_indices: uvl.data[li].uv = uvs[me.loops[li].vertex_index]
        ob = bpy.data.objects.new(f'beam{bi}', me); scene.collection.objects.link(ob); camera_only(ob)
        me.materials.append(add_material(f'beam{bi}', b['tex'], b['tr'], srgb2lin(b['c0']), srgb2lin(b['c1']), b['bright']))
        fx_objs.append(ob)
    # ---- 입자 (정상 상태의 한 순간을 뽑아서 카드로)
    rnd = random.Random(7)
    def seq(s, u):
        for i in range(1, len(s)):
            if u <= s[i][0]:
                a, b2 = s[i - 1], s[i]; f = (u - a[0]) / max(b2[0] - a[0], 1e-9); return a[1] + (b2[1] - a[1]) * f
        return s[-1][1]
    groups = {}
    for e in fx['emitters']:
        R = np.array(e['cf']['r']).reshape(3, 3); P = np.array(e['cf']['p'])
        n = {'Top': (0, 1, 0), 'Bottom': (0, -1, 0)}.get(e['dir'], (0, 1, 0)); wdir = R @ np.array(n, float)
        lm = (e['life'][0] + e['life'][1]) / 2; count = max(1, int(round(e['rate'] * lm)))
        for _ in range(min(count, 400)):
            life = rnd.uniform(*e['life']); age = rnd.uniform(0, life); u = age / life
            loc = np.array([rnd.uniform(-0.5, 0.5) * e['size'][k] for k in range(3)])
            pos = P + R @ loc + wdir * rnd.uniform(*e['speed']) * age + 0.5 * np.array(e['acc']) * age * age
            sz = seq(e['sizeSeq'], u); al = 1 - seq(e['tr'], u)
            if sz <= 0.01 or al <= 0.005: continue
            col = [e['c0'][k] + (e['c1'][k] - e['c0'][k]) * u for k in range(3)]
            groups.setdefault(e['tex'], []).append((pos, sz, al * e['bright'], srgb2lin(col), e['orient'], wdir, e['squash']))
    for tex, plist in groups.items():
        verts, faces, uvs, cols = [], [], [], []
        for (pos, sz, al, col, orient, wdir, squash) in plist:
            c = B(pos); h = sz / 2
            if orient == 'VelocityPerpendicular':
                nrm = B(wdir).normalized(); ang = rnd.uniform(0, math.tau)
                t1 = nrm.orthogonal().normalized(); t2 = nrm.cross(t1)
                ax = t1 * math.cos(ang) + t2 * math.sin(ang); ay = nrm.cross(ax); hx = hy = h
            else:
                f = (cp - c).normalized()
                if orient == 'FacingCameraWorldUp':
                    ay = Vector((0, 0, 1)); ax = ay.cross(f).normalized(); hx, hy = h / (1 + squash), h * (1 + squash)
                else:
                    up = Vector((0, 0, 1)); ax0 = up.cross(f).normalized(); ay0 = f.cross(ax0); ang = rnd.uniform(0, math.tau)
                    ax = ax0 * math.cos(ang) + ay0 * math.sin(ang); ay = f.cross(ax); hx = hy = h
            i = len(verts)
            verts += [c - ax * hx - ay * hy, c + ax * hx - ay * hy, c + ax * hx + ay * hy, c - ax * hx + ay * hy]
            uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]; cols += [(col[0] * al, col[1] * al, col[2] * al, 1)] * 4; faces.append((i, i + 1, i + 2, i + 3))
        me = bpy.data.meshes.new('pt_' + tex); me.from_pydata([tuple(v) for v in verts], [], faces)
        uvl = me.uv_layers.new(name='UVMap'); ca = me.color_attributes.new(name='Col', type='FLOAT_COLOR', domain='CORNER')
        for poly in me.polygons:
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index; uvl.data[li].uv = uvs[vi]; ca.data[li].color = cols[vi]
        ob = bpy.data.objects.new('pt_' + tex, me); scene.collection.objects.link(ob); camera_only(ob)
        me.materials.append(add_material('pt_' + tex, tex, vcol=True)); fx_objs.append(ob)
    # ---- 조명
    for i, s in enumerate(fx['spots']):
        ld = bpy.data.lights.new(f'spot{i}', 'SPOT'); ld.energy = 5.0e4 * s['bright']; ld.spot_size = math.radians(s['angle'] * 1.25); ld.spot_blend = 0.75
        ld.color = srgb2lin(s['color']); ld.shadow_soft_size = 2.0
        ob = bpy.data.objects.new(f'spot{i}', ld); scene.collection.objects.link(ob)
        ob.location = B(s['p']); ob.rotation_euler = B(s['look']).to_track_quat('-Z', 'Y').to_euler(); fx_objs.append(ob)
    for i, s in enumerate(fx['points']):
        ld = bpy.data.lights.new(f'pt{i}', 'POINT'); ld.energy = 2.0e4 * s['bright']; ld.color = srgb2lin(s['color']); ld.shadow_soft_size = 3
        ob = bpy.data.objects.new(f'ptl{i}', ld); scene.collection.objects.link(ob); ob.location = B(s['p']); fx_objs.append(ob)

# ---------------------------------------------------------------- 카메라·렌더·후처리(빛 번짐 + 톤)
camd = bpy.data.cameras.new('Cam'); camd.sensor_fit = 'VERTICAL'; camd.clip_end = 6000; cam = bpy.data.objects.new('Cam', camd)
scene.collection.objects.link(cam); scene.camera = cam
VIEWDEF = {
    'A': ((8, 14, 152), (0, 66, 0), 70),          # 도착 지점에서 올려다봄
    'B': ((24, 34, 96), (-8, 38, 0), 70),         # 성소 앞
    'C': ((70, 100, 118), (-4, 16, 12), 60),      # 문양 내려다봄
    'D': ((260, 150, 620), (0, 250, 0), 55),      # 멀리서 (수관 빛 번짐 + 하늘 빛기둥)
    'E': ((-17, 19.6, 93), (4, 43, 6), 78),       # 아랫단 길 위, 눈높이에서 심장 쪽
    'T': ((0.5, 110, 1.0), (0, 0, 0), 100),       # 위에서 (점검용, 잎 지붕 아래)
}
def post(exr, jpg, bloom=True):
    img = bpy.data.images.load(exr); w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]; bpy.data.images.remove(img)
    if bloom:
        from scipy.ndimage import gaussian_filter
        hi = np.clip(a - 1.05, 0, 12)
        acc = np.zeros_like(a)
        for sig, wgt in ((w / 400, 0.5), (w / 130, 0.32), (w / 45, 0.18)):
            acc += wgt * np.stack([gaussian_filter(hi[..., c], sig) for c in range(3)], -1)
        a = a + acc * 1.1
    x = a * 0.62
    x = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)       # ACES 근사 톤 곡선
    x = np.clip(x, 0, 1); x = np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)
    from PIL import Image
    Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)).save(jpg, quality=92)
for v in VIEWS:
    pos, tgt, fov = VIEWDEF[v]
    cam.location = B(pos); cam.rotation_euler = (B(tgt) - B(pos)).to_track_quat('-Z', 'Y').to_euler(); camd.angle_y = math.radians(fov)
    build_fx(B(pos))
    tag = 'old' if OLD else ('fx' if WITH_FX else 'nofx')
    exr = os.path.abspath(f'{OUT}/{v}_{tag}.exr'); scene.render.filepath = exr
    bpy.ops.render.render(write_still=True)
    post(exr, f'{OUT}/{v}_{tag}.jpg'); os.remove(exr)
    print('rendered', v, tag)
