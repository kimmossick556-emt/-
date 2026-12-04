import sys, time, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))
import bpy, bmesh, numpy as np
from petforge import bl, render

src, name, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
t = time.time()
bl.reset_scene()
bpy.ops.import_scene.gltf(filepath=src, merge_vertices=True)
obj = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
obj.name = name
me = obj.data
print("import", time.time()-t, "verts", len(me.vertices), "faces", len(me.polygons), "loops", len(me.loops))
print("matrix", [list(r) for r in obj.matrix_world])
co = np.empty(len(me.vertices)*3); me.vertices.foreach_get("co", co); co = co.reshape(-1,3)
print("bbox", co.min(0), co.max(0))
bm = bmesh.new(); bm.from_mesh(me)
nm_e = sum(1 for e in bm.edges if not e.is_manifold)
bnd = sum(1 for e in bm.edges if e.is_boundary)
# connected components
import scipy.sparse as sp, scipy.sparse.csgraph as cg
ed = np.empty(len(me.edges)*2, dtype=np.int64); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1,2)
A = sp.coo_matrix((np.ones(len(ed)), (ed[:,0], ed[:,1])), shape=(len(co),)*2)
nc, lab = cg.connected_components(A, directed=False)
sizes = np.bincount(lab)
print("nonmanifold edges", nm_e, "boundary", bnd, "components", nc, "largest", np.sort(sizes)[::-1][:8])
bm.free()
print("uv layers", [u.name for u in me.uv_layers], "materials", [m.name for m in me.materials])
for img in bpy.data.images: print("image", img.name, img.size[:], img.colorspace_settings.name)
bl.save_blend(os.path.join(out, f"{name}_hi.blend"))
shots = render.render_views([obj], ["front", "left", "top", "hero_34", "back_34"], out, prefix=name, mode="material", resolution=640, samples=8)
render.contact_sheet([(k, v) for k, v in shots.items()], os.path.join(out, f"{name}_sheet.png"), title=name)
print("done", time.time()-t)
