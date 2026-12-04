import sys, time, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))
import bpy
from petforge import render

name, work, size = sys.argv[1], sys.argv[2], int(sys.argv[3])
t = time.time()
bpy.ops.wm.open_mainfile(filepath=os.path.join(work, f"{name}_lo.blend"))
hi, lo = bpy.data.objects[name + "_hi"], bpy.data.objects[name]
hi.hide_render = False
scene = bpy.context.scene
render.setup_cycles(scene, samples=4, denoise=False, threads=2)
mat = lo.data.materials[0].copy(); mat.name = name + "_mat"
lo.data.materials[0] = mat
img = bpy.data.images.new(name + "_normal", size, size, alpha=False, float_buffer=False)
img.colorspace_settings.name = "Non-Color"
nodes = mat.node_tree.nodes
tex = nodes.new("ShaderNodeTexImage"); tex.image = img; tex.name = "bake_target"
nodes.active = tex
for o in scene.objects: o.select_set(False)
hi.select_set(True); lo.select_set(True)
bpy.context.view_layer.objects.active = lo
bk = scene.render.bake
bk.use_selected_to_active = True
bk.cage_extrusion = 0.008
bk.max_ray_distance = 0.03
bk.margin = 16
bk.margin_type = 'EXTEND'
bk.normal_space = 'TANGENT'
bpy.ops.object.bake(type='NORMAL')
print("baked", time.time() - t, flush=True)
img.filepath_raw = os.path.join(work, f"{name}_normal_baked.png")
img.file_format = 'PNG'
img.save()
# wire baked map into the low-poly material instead of the original normal map
nm = [n for n in nodes if n.type == 'NORMAL_MAP'][0]
old = nm.inputs['Color'].links[0].from_node
mat.node_tree.links.new(tex.outputs['Color'], nm.inputs['Color'])
nodes.remove(old)
hi.hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, f"{name}_lo_baked.blend"), compress=True)
print("done", time.time() - t)
