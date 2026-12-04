import sys, os
import bpy, numpy as np
name, work = sys.argv[1], sys.argv[2]
bpy.ops.wm.open_mainfile(filepath=os.path.join(work, f"{name}_lo.blend"))
me = bpy.data.objects[name].data
v = np.empty(len(me.vertices)*3); me.vertices.foreach_get("co", v)
f = np.empty(len(me.polygons)*3, dtype=np.int64); me.polygons.foreach_get("vertices", f)
np.savez(os.path.join(work, f"{name}_lo.npz"), v=v.reshape(-1,3), f=f.reshape(-1,3))
print(name, v.reshape(-1,3).min(0), v.reshape(-1,3).max(0))
