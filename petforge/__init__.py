"""petforge - procedural modeling toolkit for stylized game pets.

Modules
-------
curves   3D spline / frame / spiral utilities (numpy only)
locks    parametric fur-lock, feather and wind-ribbon generator (numpy only)
sdf      signed-distance toolkit for the plush base body (numpy only)
mesh     MeshData container and mesh sanity checks (numpy only)
meshing  SDF -> marching cubes (numpy + scikit-image) and quad remesh (Blender)
bl       Blender helpers (needs ``bpy``)
render   Cycles verification renders, contact sheets, reference comparison
demo     ``python3 -m petforge.demo`` builds and renders a test scene

Conventions: meters, Z up, the creature faces -Y, its left side is +X, feet
on Z=0.  ``bpy`` is imported lazily, only by the functions that need Blender.
"""

__version__ = "0.1.0"

__all__ = ["curves", "locks", "sdf", "mesh", "meshing", "bl", "render"]
