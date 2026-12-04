import sys, time, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))
import bpy, bmesh, numpy as np
from petforge import bl, render

name, work, target = sys.argv[1], sys.argv[2], int(sys.argv[3])
t = time.time()
bpy.ops.wm.open_mainfile(filepath=os.path.join(work, f"{name}_hi.blend"))
hi = bpy.data.objects[name]
# face to Blender -Y (glTF +Z forward), left side = +X
import mathutils
hi.matrix_world = mathutils.Matrix.Rotation(np.pi/2, 4, 'Z') @ hi.matrix_world
bpy.context.view_layer.objects.active = hi
for o in bpy.context.scene.objects: o.select_set(o == hi)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
hi.name = name + "_hi"
lo = hi.copy(); lo.data = hi.data.copy(); lo.name = name
bpy.context.scene.collection.objects.link(lo)
# drop imported custom normals: plain smooth shading so exported normals = baked tangent frame
with bpy.context.temp_override(object=lo, active_object=lo, selected_objects=[lo], selected_editable_objects=[lo]):
    if lo.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
lo.data.shade_smooth()
nt = len(hi.data.polygons)
ratio = target / nt
for it in range(6):
    m = lo.modifiers.new("dec", 'DECIMATE')
    m.decimate_type = 'COLLAPSE'; m.ratio = ratio; m.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    ev = lo.evaluated_get(dg)
    n = len(ev.data.polygons)
    print("ratio", ratio, "->", n, "tris", time.time()-t, flush=True)
    if n <= target and n >= target - 40:
        break
    lo.modifiers.remove(m)
    ratio *= (target - 10) / n
with bpy.context.temp_override(object=lo, active_object=lo):
    bpy.ops.object.modifier_apply(modifier=m.name)
me = lo.data
bm = bmesh.new(); bm.from_mesh(me)
print("final tris", len(me.polygons), "verts", len(me.vertices),
      "nonmanifold", sum(1 for e in bm.edges if not e.is_manifold),
      "boundary", sum(1 for e in bm.edges if e.is_boundary),
      "tri-only", all(len(f.verts) == 3 for f in bm.faces))
# degenerate faces
areas = np.array([f.calc_area() for f in bm.faces]); print("min area", areas.min(), "n<1e-10", (areas < 1e-10).sum())
bm.free()
hi.hide_render = True
bl.save_blend(os.path.join(work, f"{name}_lo.blend"))
shots = render.render_views([lo], ["front", "hero_34"], work, prefix=name+"_lo", mode="wire", resolution=900, samples=8)
shots2 = render.render_views([lo], ["front", "hero_34"], work, prefix=name+"_lo", mode="material", resolution=900, samples=8)
print("done", time.time()-t)
