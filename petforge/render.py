"""petforge.render - visual verification harness (Cycles on CPU) and sheets.

Two halves:

* Blender side (needs ``bpy``): :func:`render_view`, :func:`render_views`,
  :func:`render_silhouette` - studio-lit Cycles renders (camera-relative key /
  fill / rim area lights, neutral gray backdrop, soft ground shadow) from
  named camera presets in several modes (clay, wire, flat colours, own
  materials, attribute preview, silhouette mask).
* Pillow side (no Blender): :func:`contact_sheet`, :func:`comparison_sheet`,
  :func:`subject_mask`, :func:`mask_iou`, :func:`silhouette_overlay` - labeled
  grids and "ours | reference" comparisons with silhouette IoU.

EEVEE and Workbench crash in this headless environment; only Cycles CPU is
used.  Typical cost on 4 cores: a 768 px clay view takes about 5 s at the
default 12 samples + OpenImageDenoise (the first render of a process pays
~2 s extra to load the denoiser); a silhouette mask takes 0.3 s.

Camera presets (the creature faces -Y, its left side is +X, Z is up)
-------------------------------------------------------------------
``front``   orthographic, camera on -Y: the face; creature's left on image right
``back``    orthographic, camera on +Y
``left``    orthographic, camera on +X: the creature's left side, head on image left
``right``   orthographic, camera on -X: head on image right
``top``     orthographic from above, image up = +Y (head toward image bottom)
``bottom``  orthographic from below, image up = -Y (head toward image top)
``hero_34`` perspective three-quarter front view from the creature's front-left
            (head on image left, tail behind on the right), like the design hero art
``back_34`` perspective three-quarter rear view from behind-right (head on image right)
``front_34_r`` mirror of ``hero_34`` (camera at the creature's front-right)

IMPORTANT: comparison sheets contain crops of the private reference art.
Always write them outside the git repository (e.g. the scratchpad).

Example
-------
>>> from petforge import render                                       # doctest: +SKIP
>>> shots = render.render_views(objs, ["front", "left", "hero_34"],
...                             "build/shots", prefix="blockout", mode="clay")  # doctest: +SKIP
>>> render.contact_sheet([(k, v) for k, v in shots.items()], "build/shots/sheet.png")  # doctest: +SKIP
"""
from __future__ import annotations

import math
import os
import time
from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence, Union

import numpy as np

__all__ = [
    "CameraPreset",
    "CAMERA_PRESETS",
    "ORTHO_VIEWS",
    "camera_preset",
    "RENDER_MODES",
    "BACKDROP",
    "setup_cycles",
    "render_view",
    "render_views",
    "render_silhouette",
    "contact_sheet",
    "comparison_sheet",
    "subject_mask",
    "mask_bbox",
    "mask_iou",
    "silhouette_overlay",
    "load_mask",
]

Color = Sequence[float]
PathLike = Union[str, os.PathLike]

#: area-light watts per (relative power * distance^2); calibrated so that the
#: default clay peaks around 85 % brightness without clipping
_LIGHT_GAIN = 2.2
#: strength of the uniform white ambient light
_WORLD_STRENGTH = 0.12
#: neutral mid-gray of the design sheets (sRGB 0..255)
BACKDROP = (108, 111, 118)
RENDER_MODES = ("clay", "wire", "flat", "material", "silhouette", "attr:<name>")


# ---------------------------------------------------------------------------
# camera presets
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CameraPreset:
    """A named camera.

    ``direction`` points from the subject toward the camera, ``up`` is the
    world vector shown as "up" in the image.  ``ortho`` selects orthographic
    projection; perspective cameras use ``focal_mm`` on a 36 mm sensor.
    """

    name: str
    direction: tuple[float, float, float]
    up: tuple[float, float, float] = (0.0, 0.0, 1.0)
    ortho: bool = True
    focal_mm: float = 70.0


def camera_preset(
    name: str,
    azimuth_deg: float,
    elevation_deg: float = 0.0,
    ortho: bool = False,
    focal_mm: float = 70.0,
) -> CameraPreset:
    """Custom camera from spherical angles.

    ``azimuth_deg`` 0 = straight in front of the creature (camera on -Y),
    positive values move the camera toward the creature's left (+X), 180 is
    directly behind.  ``elevation_deg`` raises the camera above the horizon.
    """
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    d = (math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))
    return CameraPreset(name, d, (0.0, 0.0, 1.0), ortho, focal_mm)


CAMERA_PRESETS: dict[str, CameraPreset] = {
    "front": CameraPreset("front", (0.0, -1.0, 0.0)),
    "back": CameraPreset("back", (0.0, 1.0, 0.0)),
    "left": CameraPreset("left", (1.0, 0.0, 0.0)),
    "right": CameraPreset("right", (-1.0, 0.0, 0.0)),
    "top": CameraPreset("top", (0.0, 0.0, 1.0), up=(0.0, 1.0, 0.0)),
    "bottom": CameraPreset("bottom", (0.0, 0.0, -1.0), up=(0.0, -1.0, 0.0)),
    "hero_34": camera_preset("hero_34", 38.0, 12.0),
    "back_34": camera_preset("back_34", 218.0, 15.0),
    "front_34_r": camera_preset("front_34_r", -38.0, 12.0),
}
ORTHO_VIEWS = ("front", "back", "left", "right", "top", "bottom")


def _resolve_view(view) -> CameraPreset:
    if isinstance(view, CameraPreset):
        return view
    try:
        return CAMERA_PRESETS[view]
    except KeyError:
        raise ValueError(
            f"unknown camera preset {view!r}; available: {sorted(CAMERA_PRESETS)} "
            "(or pass a CameraPreset / camera_preset(...))"
        ) from None


def _camera_axes(preset: CameraPreset) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Camera basis in world space: (right, up, back) with back = toward camera."""
    z = np.asarray(preset.direction, dtype=np.float64)
    z = z / np.linalg.norm(z)
    up = np.asarray(preset.up, dtype=np.float64)
    x = np.cross(up, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.cross((0.0, 1.0, 0.0), z)
    x = x / np.linalg.norm(x)
    y = np.cross(z, x)
    return x, y, z


def _as_size(resolution) -> tuple[int, int]:
    if isinstance(resolution, (int, float)):
        return int(resolution), int(resolution)
    w, h = resolution
    return int(w), int(h)


def _world_points(objects, max_points: int = 200000) -> np.ndarray:
    """World-space vertices of mesh objects (subsampled if huge)."""
    chunks = []
    for o in objects:
        n = len(o.data.vertices)
        if n == 0:
            continue
        co = np.empty(n * 3, dtype=np.float32)
        o.data.vertices.foreach_get("co", co)
        m = np.array(o.matrix_world, dtype=np.float64)
        chunks.append(co.reshape(-1, 3).astype(np.float64) @ m[:3, :3].T + m[:3, 3])
    if not chunks:
        raise ValueError("nothing to frame: the objects have no vertices")
    pts = np.concatenate(chunks, axis=0)
    if len(pts) > max_points:
        step = int(math.ceil(len(pts) / max_points))
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        pts = np.concatenate([pts[::step], corners], axis=0)
    return pts


@dataclass
class _Framing:
    location: np.ndarray
    rotation: np.ndarray        # 3x3, columns right / up / back
    ortho_scale: float | None
    focal_mm: float
    units_per_pixel: float
    center: np.ndarray
    distance: float
    half_w: float               # ortho: half extents (m); perspective: tan(half fov)
    half_h: float

    def project(self, pts: np.ndarray, size: tuple[int, int]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """World points -> pixel coordinates ``(px, py)`` and depth along the view."""
        rel = (pts - self.location) @ self.rotation
        depth = -rel[:, 2]
        if self.ortho_scale is not None:
            nx, ny = rel[:, 0] / self.half_w, rel[:, 1] / self.half_h
        else:
            d = np.maximum(depth, 1e-9)
            nx, ny = rel[:, 0] / (d * self.half_w), rel[:, 1] / (d * self.half_h)
        w, h = size
        return (nx * 0.5 + 0.5) * w, (0.5 - ny * 0.5) * h, depth


def _frame(preset: CameraPreset, pts: np.ndarray, size: tuple[int, int], margin: float,
           ortho_scale: float | None, center: np.ndarray | None) -> _Framing:
    x, y, z = _camera_axes(preset)
    w, h = size
    px = pts @ x
    py = pts @ y
    pz = pts @ z
    rot = np.stack([x, y, z], axis=1)
    radius = float(np.linalg.norm(pts.max(axis=0) - pts.min(axis=0))) * 0.5 + 1e-6
    if preset.ortho:
        if center is None:
            cx, cy = 0.5 * (px.min() + px.max()), 0.5 * (py.min() + py.max())
        else:
            cx, cy = float(center @ x), float(center @ y)
        cz = 0.5 * (pz.min() + pz.max())
        if ortho_scale is None:
            width = 2.0 * max(px.max() - cx, cx - px.min())
            height = 2.0 * max(py.max() - cy, cy - py.min())
            ortho_scale = max(width * max(1.0, h / w), height * max(1.0, w / h)) * (1.0 + 2.0 * margin)
        dist = (pz.max() - cz) + 4.0 * radius + 0.1
        c = x * cx + y * cy + z * cz
        half_big = 0.5 * float(ortho_scale)
        half_w = half_big if w >= h else half_big * w / h
        half_h = half_big * h / w if w >= h else half_big
        return _Framing(c + z * dist, rot, float(ortho_scale), preset.focal_mm,
                        float(ortho_scale) / max(w, h), c, dist, half_w, half_h)
    # perspective: fit all points into the frustum, re-centring twice
    sensor = 36.0
    tan_big = (sensor * 0.5) / preset.focal_mm
    tan_h = tan_big if w >= h else tan_big * w / h
    tan_v = tan_big * h / w if w >= h else tan_big
    c = 0.5 * (pts.min(axis=0) + pts.max(axis=0)) if center is None else np.asarray(center, float)
    dist = radius
    for _ in range(4):
        rel = pts - c
        rx, ry, rz = rel @ x, rel @ y, rel @ z
        dist = float(np.max(np.maximum(rz + np.abs(rx) / tan_h, rz + np.abs(ry) / tan_v)))
        dist *= 1.0 + 2.0 * margin
        if center is not None:
            break
        depth = np.maximum(dist - rz, 1e-6)
        nx, ny = rx / depth / tan_h, ry / depth / tan_v
        mid_depth = float(np.median(depth))
        shift_x = 0.5 * (nx.min() + nx.max()) * tan_h * mid_depth
        shift_y = 0.5 * (ny.min() + ny.max()) * tan_v * mid_depth
        if abs(shift_x) + abs(shift_y) < 1e-5 * radius:
            break
        c = c + x * shift_x + y * shift_y
    upp = 2.0 * dist * tan_big / max(w, h)
    return _Framing(c + z * dist, rot, None, preset.focal_mm, upp, c, dist, tan_h, tan_v)


# ---------------------------------------------------------------------------
# Blender scene helpers
# ---------------------------------------------------------------------------

def setup_cycles(scene=None, samples: int = 12, denoise: bool | None = None, threads: int = 0):
    """Configure a scene for fast, deterministic Cycles CPU rendering.

    Transparent film, Standard view transform (no filmic tone curve), few
    bounces.  ``denoise=None`` (auto) uses OpenImageDenoise when the build has
    it: 12 samples + denoising is cleaner and faster than 48 raw samples.
    Without a denoiser the sample count is tripled instead.  ``denoise=False``
    renders exactly ``samples`` raw samples.  ``threads=0`` uses all cores.
    """
    import bpy

    scene = bpy.context.scene if scene is None else scene
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.device = "CPU"
    cy.samples = int(samples)
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    cy.max_bounces = 3
    cy.diffuse_bounces = 2
    cy.glossy_bounces = 1
    cy.transmission_bounces = 2
    cy.transparent_max_bounces = 12
    cy.sample_clamp_indirect = 4.0
    cy.seed = 0
    cy.use_denoising = False
    if denoise or denoise is None:
        try:
            cy.denoiser = "OPENIMAGEDENOISE"
            cy.use_denoising = True
        except (TypeError, AttributeError):
            cy.use_denoising = False
            if denoise is None:
                cy.samples = int(samples) * 3
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.resolution_percentage = 100
    scene.render.use_file_extension = True
    if threads > 0:
        scene.render.threads_mode = "FIXED"
        scene.render.threads = int(threads)
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    except TypeError:
        pass
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    return scene


def _emission_material(name: str, color: Color, strength: float = 1.0):
    import bpy

    mat = bpy.data.materials.get(name)
    if mat is not None:
        bpy.data.materials.remove(mat)
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
    em.inputs["Strength"].default_value = float(strength)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


class _Studio:
    """Temporary camera, lights, ground and world; removed on exit."""

    def __init__(self, scene, framing: _Framing, preset: CameraPreset, size, ground_z: float | None,
                 lights: bool, world_strength: float, radius: float):
        import bpy

        self.scene = scene
        self.created = []
        self.prev_camera = scene.camera
        self.prev_world = scene.world
        self.prev_res = (scene.render.resolution_x, scene.render.resolution_y)
        scene.render.resolution_x, scene.render.resolution_y = size

        cam = bpy.data.cameras.new("_pf_cam")
        cam.clip_start = max(framing.distance * 0.01, 1e-4)
        cam.clip_end = framing.distance * 4.0 + 100.0 * radius
        if preset.ortho:
            cam.type = "ORTHO"
            cam.ortho_scale = framing.ortho_scale
        else:
            cam.type = "PERSP"
            cam.sensor_width = 36.0
            cam.sensor_fit = "AUTO"
            cam.lens = framing.focal_mm
        cam_obj = bpy.data.objects.new("_pf_cam", cam)
        scene.collection.objects.link(cam_obj)
        cam_obj.matrix_world = self._matrix(framing.rotation, framing.location)
        scene.camera = cam_obj
        self.created.append(cam_obj)

        world = bpy.data.worlds.new("_pf_world")
        if world.node_tree is None:
            world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg is None:
            world.node_tree.nodes.clear()
            bg = world.node_tree.nodes.new("ShaderNodeBackground")
            wo = world.node_tree.nodes.new("ShaderNodeOutputWorld")
            world.node_tree.links.new(bg.outputs["Background"], wo.inputs["Surface"])
        bg.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs["Strength"].default_value = float(world_strength)
        scene.world = world
        self.world = world

        x, y, z = framing.rotation[:, 0], framing.rotation[:, 1], framing.rotation[:, 2]
        c = framing.center
        if lights:
            # camera-relative three point lighting: key upper-left, fill right, rim behind
            up = np.array([0.0, 0.0, 1.0])
            rig = [
                ("key", -0.6 * x + 0.4 * y + 0.7 * z + 0.6 * up, 3.6, 1.4, (1.0, 0.98, 0.95)),
                ("fill", 0.9 * x + 0.05 * y + 0.45 * z + 0.1 * up, 0.6, 3.0, (0.93, 0.96, 1.0)),
                ("rim", 0.25 * x + 0.3 * y - 0.9 * z + 0.6 * up, 2.0, 1.5, (1.0, 1.0, 1.0)),
            ]
            for name, d, power, size_rel, col in rig:
                d = d / np.linalg.norm(d)
                dist = 4.0 * radius
                light = bpy.data.lights.new(f"_pf_{name}", "AREA")
                light.shape = "DISK"
                light.size = size_rel * radius
                # watts scaled with distance^2 so exposure is scale independent
                light.energy = power * _LIGHT_GAIN * dist * dist
                light.color = col
                lo = bpy.data.objects.new(f"_pf_{name}", light)
                scene.collection.objects.link(lo)
                lz = d
                lx = np.cross((0.0, 0.0, 1.0), lz)
                if np.linalg.norm(lx) < 1e-6:
                    lx = np.array([1.0, 0.0, 0.0])
                lx = lx / np.linalg.norm(lx)
                ly = np.cross(lz, lx)
                lo.matrix_world = self._matrix(np.stack([lx, ly, lz], axis=1), c + d * dist)
                self.created.append(lo)

        if ground_z is not None:
            # true ray-traced contact shadow (shadow catcher disc); roughly
            # 2.5x slower than the default 2D blob shadow
            r_disc = 2.6 * radius
            ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
            ring = [(c[0] + r_disc * math.cos(a), c[1] + r_disc * math.sin(a), ground_z) for a in ang]
            me = bpy.data.meshes.new("_pf_ground")
            me.from_pydata(ring, [], [tuple(range(len(ring)))])
            g = bpy.data.objects.new("_pf_ground", me)
            scene.collection.objects.link(g)
            g.is_shadow_catcher = True
            self.created.append(g)

    @staticmethod
    def _matrix(rot: np.ndarray, loc: np.ndarray):
        import mathutils

        m = np.eye(4)
        m[:3, :3] = rot
        m[:3, 3] = loc
        return mathutils.Matrix(m.tolist())

    def close(self) -> None:
        import bpy

        self.scene.camera = self.prev_camera
        self.scene.world = self.prev_world
        self.scene.render.resolution_x, self.scene.render.resolution_y = self.prev_res
        for o in self.created:
            data = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if data is not None and data.users == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Camera):
                    bpy.data.cameras.remove(data)
                elif isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)
        if self.world.users == 0:
            bpy.data.worlds.remove(self.world)


class _MaterialSwap:
    """Temporarily replace all materials of some mesh objects."""

    def __init__(self, objects, material):
        self.saved = {}
        for o in objects:
            me = o.data
            if me.name in self.saved:
                continue
            # clearing the slots resets every polygon's material_index to 0,
            # so multi-material meshes need their indices saved as well
            index = np.zeros(len(me.polygons), dtype=np.int32)
            if len(me.polygons):
                me.polygons.foreach_get("material_index", index)
            self.saved[me.name] = (me, [m for m in me.materials], index)
            me.materials.clear()
            me.materials.append(material)

    def restore(self) -> None:
        for me, mats, index in self.saved.values():
            me.materials.clear()
            for m in mats:
                me.materials.append(m)
            if len(index) == len(me.polygons) and len(index):
                me.polygons.foreach_set("material_index", index)
                me.update()


class _HideOthers:
    """Hide every renderable object that is not in the keep list."""

    def __init__(self, scene, keep):
        keep_names = {o.name for o in keep}
        self.changed = []
        for o in scene.objects:
            if o.name not in keep_names and not o.hide_render:
                o.hide_render = True
                self.changed.append(o)

    def restore(self) -> None:
        for o in self.changed:
            o.hide_render = False


def _make_wire_objects(objects, thickness: float, material):
    import bpy

    out = []
    for o in objects:
        if len(o.data.polygons) == 0:
            continue
        me = o.data.copy()
        me.materials.clear()
        me.materials.append(material)
        w = bpy.data.objects.new("_pf_wire_" + o.name, me)
        w.matrix_world = o.matrix_world.copy()
        bpy.context.scene.collection.objects.link(w)
        mod = w.modifiers.new("wire", "WIREFRAME")
        mod.thickness = thickness
        mod.use_replace = True
        mod.use_even_offset = False
        mod.use_relative_offset = False
        mod.use_boundary = True
        mod.offset = 0.0
        w.visible_shadow = False
        out.append(w)
    return out


def _blob_shadow(pts: np.ndarray, framing: "_Framing", size: tuple[int, int], ground_z: float) -> np.ndarray:
    """Soft fake ground shadow as an alpha map ``(H, W)`` in 0..1.

    The subject's vertices are dropped onto the ground plane and splatted into
    the image: a wide faint footprint plus a darker contact layer from the
    parts close to the ground.  Costs milliseconds instead of a second
    ray-traced pass.
    """
    from scipy import ndimage

    w, h = size
    height = max(float(pts[:, 2].max()) - ground_z, 1e-9)
    ground = pts.copy()
    ground[:, 2] = ground_z
    px, py, depth = framing.project(ground, size)
    ok = depth > 0
    scale = max(w, h)

    def layer(sel, grow, blur, alpha):
        hist, _, _ = np.histogram2d(py[sel], px[sel], bins=(h, w), range=((0, h), (0, w)))
        m = hist > 0
        if not m.any():
            return np.zeros((h, w), dtype=np.float32)
        m = ndimage.binary_dilation(m, iterations=max(1, int(round(grow * scale))))
        return alpha * ndimage.gaussian_filter(m.astype(np.float32), blur * scale)

    near = ok & (pts[:, 2] - ground_z < 0.14 * height)
    a = layer(ok, 0.006, 0.022, 0.26)
    b = layer(near, 0.004, 0.010, 0.30)
    return np.clip(a + b - a * b, 0.0, 1.0)


def _composite(path: str, transparent: bool, background: Color, shadow: np.ndarray | None = None) -> None:
    """Flatten a transparent render onto the backdrop colour (in place)."""
    if transparent:
        return
    from PIL import Image

    im = Image.open(path).convert("RGBA")
    base = np.empty((im.height, im.width, 3), dtype=np.float32)
    base[:] = np.asarray(background, dtype=np.float32)[:3]
    if shadow is not None:
        base *= (1.0 - shadow)[..., None]
    bg = Image.fromarray(base.astype(np.uint8)).convert("RGBA")
    bg.alpha_composite(im)
    bg.convert("RGB").save(path)


def _target_objects(objects):
    import bpy

    if objects is None:
        objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render]
    else:
        objs = [o for o in objects if o is not None and o.type == "MESH"]
    objs = [o for o in objs if not o.name.startswith("_pf_")]
    if not objs:
        raise ValueError("render: no mesh objects to render")
    return objs


def render_view(
    objects,
    view="front",
    out_path: PathLike = "render.png",
    *,
    mode: str = "clay",
    resolution: int | tuple[int, int] = 768,
    samples: int = 12,
    denoise: bool | None = None,
    transparent: bool = False,
    background: Color = BACKDROP,
    margin: float = 0.06,
    ortho_scale: float | None = None,
    center: Sequence[float] | None = None,
    ground: bool | str = True,
    ground_z: float | None = None,
    clay_color: Color = (0.62, 0.62, 0.64),
    wire_color: Color = (0.03, 0.04, 0.06),
    wire_px: float = 1.2,
    colors: Mapping[str, Color] | None = None,
    attr_range: tuple[float, float] = (-1.0, 1.0),
    mask_path: PathLike | None = None,
) -> dict:
    """Render one view of some mesh objects with Cycles (CPU).

    Parameters
    ----------
    objects : mesh objects to show (``None`` = all visible meshes).  Every
        other object is hidden for the render.
    view : a preset name from :data:`CAMERA_PRESETS` or a :class:`CameraPreset`.
    out_path : PNG path (directories are created).
    mode :
        ``"clay"``       matte light-gray override material.
        ``"wire"``       clay plus dark wireframe of the real polygon edges.
        ``"flat"``       lit flat colour per object: ``colors[name]`` (linear
                         RGB) or the object's ``color``.
        ``"material"``   the objects' own materials.
        ``"attr:NAME"``  per-vertex float attribute through a blue->white ramp
                         (``attr_range`` maps to 0..1), e.g. ``"attr:side"``.
        ``"silhouette"`` white-on-transparent mask (alpha = coverage), no
                         lights or ground; written as an RGBA PNG.
    resolution : pixels, ``768`` or ``(width, height)``.
    samples, denoise : Cycles quality (see :func:`setup_cycles`).
    transparent : keep the alpha channel instead of compositing on ``background``.
    background : backdrop colour, sRGB 0..255.
    margin : free border around the subject as a fraction of the frame.
    ortho_scale, center : override the automatic framing (world units / point);
        use the values returned by a previous call to keep several renders
        registered to each other.
    ground, ground_z : soft ground shadow at height ``ground_z`` (default:
        the lowest point of the objects).  ``True`` / ``"blob"`` draws a fast
        2D drop shadow under the subject, ``"catcher"`` ray-traces a real
        shadow with a Cycles shadow catcher (about 2.5x slower), ``False``
        disables it.  Skipped for views from below and transparent output.
    wire_px : wire line width in pixels.
    mask_path : also write the silhouette mask of the same view here.

    Returns a dict: ``path``, ``view``, ``mode``, ``ortho_scale``, ``center``,
    ``units_per_pixel``, ``time`` (seconds) and ``mask`` (if requested).
    """
    import bpy

    from . import bl

    t0 = time.perf_counter()
    preset = _resolve_view(view)
    objs = _target_objects(objects)
    size = _as_size(resolution)
    scene = setup_cycles(samples=1 if mode == "silhouette" else samples,
                         denoise=False if mode == "silhouette" else denoise)
    pts = _world_points(objs)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    radius = float(np.linalg.norm(hi - lo)) * 0.5 + 1e-6
    framing = _frame(preset, pts, size, margin, ortho_scale,
                     None if center is None else np.asarray(center, dtype=np.float64))
    looking_up = preset.direction[2] < -0.2
    silhouette = mode == "silhouette"
    if ground not in (True, False, "blob", "catcher"):
        raise ValueError("ground must be True, False, 'blob' or 'catcher'")
    gz = None
    if ground and not looking_up and not silhouette:
        gz = float(lo[2]) if ground_z is None else float(ground_z)
        gz -= 1e-4 * radius
    catcher_z = gz if ground == "catcher" else None
    blob = gz is not None and ground != "catcher" and not transparent

    out_path = os.path.abspath(os.fspath(out_path))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    studio = _Studio(scene, framing, preset, size, catcher_z, lights=not silhouette,
                     world_strength=0.0 if silhouette else _WORLD_STRENGTH, radius=radius)
    hide = _HideOthers(scene, objs + studio.created)
    swap = None
    wires = []
    temp_mats = []
    saved_colors = {}
    try:
        if mode == "clay" or mode == "wire":
            mat = bl.flat_material("_pf_clay", clay_color, roughness=0.75)
            temp_mats.append(mat)
            swap = _MaterialSwap(objs, mat)
            if mode == "wire":
                wmat = _emission_material("_pf_wire", wire_color, 1.0)
                temp_mats.append(wmat)
                wires = _make_wire_objects(objs, 2.0 * wire_px * framing.units_per_pixel, wmat)
        elif mode == "flat":
            mat = bl.flat_material("_pf_flat", (0.8, 0.8, 0.8), roughness=0.75, use_object_color=True)
            temp_mats.append(mat)
            swap = _MaterialSwap(objs, mat)
            if colors:
                for o in objs:
                    if o.name in colors:
                        saved_colors[o.name] = tuple(o.color)
                        bl.set_object_color(o, colors[o.name])
        elif mode == "material":
            pass
        elif mode == "silhouette":
            mat = _emission_material("_pf_mask", (1.0, 1.0, 1.0), 1.0)
            temp_mats.append(mat)
            swap = _MaterialSwap(objs, mat)
        elif mode.startswith("attr:"):
            mat = bl.attribute_material("_pf_attr", mode[5:], vmin=attr_range[0], vmax=attr_range[1])
            temp_mats.append(mat)
            swap = _MaterialSwap(objs, mat)
        else:
            raise ValueError(f"unknown render mode {mode!r}; use one of {RENDER_MODES}")

        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        if not os.path.exists(out_path):
            raise RuntimeError(f"Cycles did not write {out_path}")
        if not silhouette:
            shadow = _blob_shadow(pts, framing, size, gz) if blob else None
            _composite(out_path, transparent, background, shadow)
    finally:
        bl.delete_objects(wires)
        if swap is not None:
            swap.restore()
        for name, col in saved_colors.items():
            o = bpy.data.objects.get(name)
            if o is not None:
                o.color = col
        hide.restore()
        studio.close()
        for m in temp_mats:
            if m.users == 0:
                bpy.data.materials.remove(m)

    result = {
        "path": out_path,
        "view": preset.name,
        "mode": mode,
        "ortho_scale": framing.ortho_scale,
        "center": framing.center.tolist(),
        "units_per_pixel": framing.units_per_pixel,
        "time": time.perf_counter() - t0,
    }
    if mask_path is not None and not silhouette:
        m = render_view(
            objs, preset, mask_path, mode="silhouette", resolution=size, margin=margin,
            ortho_scale=framing.ortho_scale, center=framing.center,
        )
        result["mask"] = m["path"]
    return result


def render_silhouette(
    objects,
    view="front",
    out_path: PathLike = "mask.png",
    *,
    resolution: int | tuple[int, int] = 768,
    margin: float = 0.06,
    ortho_scale: float | None = None,
    center: Sequence[float] | None = None,
) -> dict:
    """Silhouette mask of a view: RGBA PNG, white where the subject is,
    alpha = coverage.  Load it with :func:`load_mask`."""
    return render_view(
        objects, view, out_path, mode="silhouette", resolution=resolution,
        margin=margin, ortho_scale=ortho_scale, center=center,
    )


def render_views(
    objects,
    views: Sequence = ("front", "left", "back", "hero_34"),
    out_dir: PathLike = "build/shots",
    *,
    prefix: str = "view",
    mode: str = "clay",
    same_scale: bool = True,
    masks: bool = False,
    **kwargs,
) -> dict[str, str]:
    """Render several views; returns ``{view name: png path}``.

    Files are ``{out_dir}/{prefix}_{view}_{mode}.png`` (and ``..._mask.png``
    with ``masks=True``).  With ``same_scale=True`` all orthographic views
    share one scale and one framing centre, so proportions can be compared
    between front / side / back panels.  Extra keyword arguments go to
    :func:`render_view`.
    """
    objs = _target_objects(objects)
    out_dir = os.fspath(out_dir)
    presets = [_resolve_view(v) for v in views]
    size = _as_size(kwargs.get("resolution", 768))
    margin = kwargs.get("margin", 0.06)
    shared_scale = None
    shared_center = None
    if same_scale and "ortho_scale" not in kwargs:
        pts = _world_points(objs)
        scales = [
            _frame(p, pts, size, margin, None, None).ortho_scale for p in presets if p.ortho
        ]
        if scales:
            shared_scale = max(scales)
            shared_center = 0.5 * (pts.min(axis=0) + pts.max(axis=0))
    out: dict[str, str] = {}
    tag = mode.replace(":", "-")
    for p in presets:
        kw = dict(kwargs)
        if p.ortho and shared_scale is not None:
            kw["ortho_scale"] = shared_scale
            kw.setdefault("center", shared_center)
        path = os.path.join(out_dir, f"{prefix}_{p.name}_{tag}.png")
        if masks:
            kw["mask_path"] = os.path.join(out_dir, f"{prefix}_{p.name}_mask.png")
        res = render_view(objs, p, path, mode=mode, **kw)
        out[p.name] = res["path"]
    return out


# ---------------------------------------------------------------------------
# Pillow side: sheets and comparisons (no Blender)
# ---------------------------------------------------------------------------

def _font(size: int):
    from PIL import ImageFont

    for name in ("DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _open_rgb(path_or_image, background: Color = BACKDROP):
    from PIL import Image

    im = path_or_image if isinstance(path_or_image, Image.Image) else Image.open(os.fspath(path_or_image))
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, tuple(int(c) for c in background) + (255,))
        bg.alpha_composite(im)
        return bg.convert("RGB")
    return im.convert("RGB")


def contact_sheet(
    items: Sequence[tuple[str, PathLike]],
    out_path: PathLike,
    *,
    columns: int | None = None,
    cell: int | tuple[int, int] | None = None,
    title: str | None = None,
    background: Color = BACKDROP,
    label_height: int = 30,
    padding: int = 8,
) -> str:
    """Grid of labeled images.

    ``items`` is a list of ``(label, image path)``.  Images are scaled to fit
    ``cell`` (default: the size of the first image, capped at 640 px) keeping
    their aspect ratio.  Returns the output path.
    """
    from PIL import Image, ImageDraw

    if not items:
        raise ValueError("contact_sheet needs at least one image")
    images = [(label, _open_rgb(path, background)) for label, path in items]
    if cell is None:
        w0, h0 = images[0][1].size
        k = min(1.0, 640.0 / max(w0, h0))
        cell = (int(w0 * k), int(h0 * k))
    cw, ch = _as_size(cell)
    n = len(images)
    if columns is None:
        columns = int(math.ceil(math.sqrt(n))) if n > 3 else n
    rows = int(math.ceil(n / columns))
    title_h = 44 if title else 0
    sheet_w = padding + columns * (cw + padding)
    sheet_h = title_h + padding + rows * (ch + label_height + padding)
    sheet = Image.new("RGB", (sheet_w, sheet_h), tuple(int(c * 0.82) for c in background))
    draw = ImageDraw.Draw(sheet)
    if title:
        draw.text((padding + 2, 8), title, fill=(245, 245, 245), font=_font(24))
    font = _font(18)
    for i, (label, im) in enumerate(images):
        r, c = divmod(i, columns)
        x = padding + c * (cw + padding)
        y = title_h + padding + r * (ch + label_height + padding)
        k = min(cw / im.width, ch / im.height)
        thumb = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
        tile = Image.new("RGB", (cw, ch), tuple(int(c) for c in background))
        tile.paste(thumb, ((cw - thumb.width) // 2, (ch - thumb.height) // 2))
        sheet.paste(tile, (x, y))
        draw.rectangle([x, y + ch, x + cw, y + ch + label_height], fill=(40, 42, 48))
        draw.text((x + 8, y + ch + 5), str(label), fill=(240, 240, 240), font=font)
    out_path = os.path.abspath(os.fspath(out_path))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sheet.save(out_path)
    return out_path


def load_mask(path: PathLike, threshold: float = 0.5) -> np.ndarray:
    """Load a silhouette render (alpha channel) or a gray mask as a bool array."""
    from PIL import Image

    im = Image.open(os.fspath(path))
    if im.mode in ("RGBA", "LA"):
        a = np.asarray(im.getchannel("A"), dtype=np.float32) / 255.0
    else:
        a = np.asarray(im.convert("L"), dtype=np.float32) / 255.0
    return a >= threshold


def subject_mask(
    image,
    *,
    background: Color | None = None,
    tolerance: float = 30.0,
    keep: str = "largest",
    close_px: int = 3,
) -> np.ndarray:
    """Foreground mask of a reference crop or a render (bool ``(H, W)``).

    Images with an alpha channel use alpha.  Otherwise the background colour
    is estimated from the image border (median) unless given, pixels farther
    than ``tolerance`` (RGB distance, 0..441) from it count as subject; small
    gaps are closed, holes are filled and with ``keep="largest"`` only the
    largest connected blob survives (drops captions and stray marks).
    """
    from PIL import Image
    from scipy import ndimage

    im = image if isinstance(image, Image.Image) else Image.open(os.fspath(image))
    if im.mode in ("RGBA", "LA"):
        alpha = np.asarray(im.getchannel("A"), dtype=np.float32) / 255.0
        if float(alpha.min()) < 0.5:
            mask = alpha >= 0.5
            return _clean_mask(mask, keep, 0)
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32)
    if background is None:
        b = max(2, min(rgb.shape[0], rgb.shape[1]) // 50)
        border = np.concatenate(
            [rgb[:b].reshape(-1, 3), rgb[-b:].reshape(-1, 3), rgb[:, :b].reshape(-1, 3), rgb[:, -b:].reshape(-1, 3)]
        )
        background = np.median(border, axis=0)
    dist = np.linalg.norm(rgb - np.asarray(background, dtype=np.float32), axis=2)
    mask = dist > tolerance
    del ndimage
    return _clean_mask(mask, keep, close_px)


def _clean_mask(mask: np.ndarray, keep: str, close_px: int) -> np.ndarray:
    from scipy import ndimage

    if close_px > 0:
        st = ndimage.generate_binary_structure(2, 1)
        mask = ndimage.binary_closing(mask, structure=st, iterations=close_px, border_value=0)
    mask = ndimage.binary_fill_holes(mask)
    if keep == "largest":
        lab, n = ndimage.label(mask)
        if n > 1:
            sizes = ndimage.sum(mask, lab, index=np.arange(1, n + 1))
            mask = lab == (1 + int(np.argmax(sizes)))
    elif keep != "all":
        raise ValueError("keep must be 'largest' or 'all'")
    return mask


def mask_bbox(mask: np.ndarray) -> tuple[int, int, int, int]:
    """Bounding box ``(x0, y0, x1, y1)`` (exclusive max) of a bool mask."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        raise ValueError("mask is empty")
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def _align_masks(a: np.ndarray, b: np.ndarray, align: str, height: int) -> tuple[np.ndarray, np.ndarray]:
    """Bring two masks onto one canvas by aligning their bounding boxes."""
    from PIL import Image

    def crop(m):
        x0, y0, x1, y1 = mask_bbox(m)
        return m[y0:y1, x0:x1]

    ca, cb = crop(a), crop(b)

    def scaled(m, w, h):
        im = Image.fromarray((m * 255).astype(np.uint8)).resize((max(1, w), max(1, h)), Image.BILINEAR)
        return np.asarray(im) >= 128

    if align == "stretch":
        w = int(round(height * 0.5 * (ca.shape[1] / ca.shape[0] + cb.shape[1] / cb.shape[0])))
        return scaled(ca, w, height), scaled(cb, w, height)
    if align == "height":
        wa = int(round(height * ca.shape[1] / ca.shape[0]))
        wb = int(round(height * cb.shape[1] / cb.shape[0]))
        ha = hb = height
    elif align == "fit":
        # same bounding-box diagonal
        da = math.hypot(*ca.shape)
        db = math.hypot(*cb.shape)
        ha = height
        wa = int(round(height * ca.shape[1] / ca.shape[0]))
        k = da / db * (height / ca.shape[0])
        hb = int(round(cb.shape[0] * k))
        wb = int(round(cb.shape[1] * k))
    else:
        raise ValueError("align must be 'height', 'fit' or 'stretch'")
    sa, sb = scaled(ca, wa, ha), scaled(cb, wb, hb)
    w, h = max(wa, wb), max(ha, hb)
    out_a = np.zeros((h, w), dtype=bool)
    out_b = np.zeros((h, w), dtype=bool)
    out_a[(h - ha) // 2:(h - ha) // 2 + ha, (w - wa) // 2:(w - wa) // 2 + wa] = sa
    out_b[(h - hb) // 2:(h - hb) // 2 + hb, (w - wb) // 2:(w - wb) // 2 + wb] = sb
    return out_a, out_b


def mask_iou(ours: np.ndarray, reference: np.ndarray, align: str = "height", height: int = 512) -> float:
    """Intersection-over-union of two silhouettes after aligning bounding boxes.

    ``align="height"`` (default) scales both masks uniformly so their bounding
    boxes have the same height and centres them on each other (penalises
    wrong proportions); ``"fit"`` matches the bounding-box diagonals;
    ``"stretch"`` forces identical bounding boxes (compares outline shape only).
    """
    a, b = _align_masks(np.asarray(ours, bool), np.asarray(reference, bool), align, height)
    union = np.count_nonzero(a | b)
    return float(np.count_nonzero(a & b) / union) if union else 0.0


def silhouette_overlay(
    ours: np.ndarray,
    reference: np.ndarray,
    align: str = "height",
    height: int = 512,
    background: Color = (30, 32, 38),
):
    """Colour overlay of two aligned silhouettes as a PIL image.

    White = both agree, orange = only ours (too much), blue = only the
    reference (missing).
    """
    from PIL import Image

    a, b = _align_masks(np.asarray(ours, bool), np.asarray(reference, bool), align, height)
    rgb = np.empty(a.shape + (3,), dtype=np.uint8)
    rgb[:] = np.asarray(background, dtype=np.uint8)
    rgb[a & b] = (235, 235, 235)
    rgb[a & ~b] = (240, 140, 40)
    rgb[~a & b] = (60, 130, 240)
    return Image.fromarray(rgb)


def _sibling_mask(render_path: PathLike) -> str | None:
    """Mask written next to a render by ``render_views(..., masks=True)``:
    ``prefix_view_mode.png`` -> ``prefix_view_mask.png`` (if it exists)."""
    stem, ext = os.path.splitext(os.fspath(render_path))
    if "_" not in os.path.basename(stem):
        return None
    cand = stem.rsplit("_", 1)[0] + "_mask" + ext
    return cand if os.path.exists(cand) and cand != os.fspath(render_path) else None


def _crop_to_subject(im, mask: np.ndarray, height: int, pad: float = 0.06):
    """Crop an RGB image to its subject and scale the subject to ``height`` px."""
    from PIL import Image

    x0, y0, x1, y1 = mask_bbox(mask)
    k = height / max(y1 - y0, 1)
    p = int(round(pad * (y1 - y0)))
    box = (x0 - p, y0 - p, x1 + p, y1 + p)
    # pad with the border colour when the box leaves the image
    canvas = Image.new("RGB", (box[2] - box[0], box[3] - box[1]), im.getpixel((0, 0)))
    canvas.paste(im, (-box[0], -box[1]))
    return canvas.resize(
        (max(1, int(round(canvas.width * k))), max(1, int(round(canvas.height * k)))), Image.LANCZOS
    )


def comparison_sheet(
    items: Sequence[tuple],
    out_path: PathLike,
    *,
    height: int = 420,
    overlay: bool = True,
    align: str = "height",
    ref_tolerance: float = 30.0,
    background: Color = BACKDROP,
    title: str | None = None,
) -> dict:
    """Side-by-side sheet "ours | reference [| silhouette overlay]" per view.

    Parameters
    ----------
    items : list of ``(view name, our render, reference)`` or
        ``(view name, our render, reference, our mask)``.

        * *our render*: path of a render (RGB on backdrop or RGBA).
        * *reference*: an image path, or ``(path, (x0, y0, x1, y1))`` to use a
          crop of a larger sheet (pixel box).
        * *our mask* (optional): path of the matching silhouette render.
          Without it the mask written by ``render_views(..., masks=True)``
          next to the render (``..._mask.png``) is used when present;
          otherwise the subject is segmented from the render's backdrop,
          which also catches the ground shadow - so prefer real masks.
    out_path : where to save the sheet.  MUST be outside the git repository
        when reference art is involved (reference images are private).
    height : subject height in pixels; both subjects are scaled to it.
    overlay : add the silhouette overlay column and the IoU score.
    align : bounding-box alignment for overlay and IoU (see :func:`mask_iou`).
    ref_tolerance : colour distance used to segment the reference subject.

    Returns ``{"path": ..., "iou": {view name: score}}``.
    """
    from PIL import Image, ImageDraw

    if not items:
        raise ValueError("comparison_sheet needs at least one item")
    rows = []
    scores: dict[str, float] = {}
    for item in items:
        if len(item) == 3:
            name, ours_path, ref = item
            ours_mask_path = None
        elif len(item) == 4:
            name, ours_path, ref, ours_mask_path = item
        else:
            raise ValueError("items must be (view, ours, reference[, ours_mask]) tuples")
        ours_im = _open_rgb(ours_path, background)
        if ours_mask_path is None:
            ours_mask_path = _sibling_mask(ours_path)
        if ours_mask_path is not None:
            ours_mask = load_mask(ours_mask_path)
        else:
            raw = Image.open(os.fspath(ours_path))
            ours_mask = subject_mask(raw, tolerance=18.0)
        if isinstance(ref, (tuple, list)) and len(ref) == 2 and not isinstance(ref[0], (int, float)):
            ref_im = Image.open(os.fspath(ref[0])).convert("RGB").crop(tuple(int(v) for v in ref[1]))
        else:
            ref_im = Image.open(os.fspath(ref)).convert("RGB")
        ref_mask = subject_mask(ref_im, tolerance=ref_tolerance)
        cells = [
            _crop_to_subject(ours_im, ours_mask, height),
            _crop_to_subject(ref_im, ref_mask, height),
        ]
        labels = [f"{name} - ours", f"{name} - reference"]
        if overlay:
            score = mask_iou(ours_mask, ref_mask, align=align, height=height)
            scores[str(name)] = score
            cells.append(silhouette_overlay(ours_mask, ref_mask, align=align, height=height))
            labels.append(f"overlay  IoU {score:.3f}")
        rows.append((cells, labels))

    pad, label_h = 10, 30
    title_h = 44 if title else 0
    n_cols = max(len(c) for c, _ in rows)
    col_w = [0] * n_cols
    for cells, _ in rows:
        for i, c in enumerate(cells):
            col_w[i] = max(col_w[i], c.width)
    row_h = [max(c.height for c in cells) for cells, _ in rows]
    sheet_w = pad + sum(w + pad for w in col_w)
    sheet_h = title_h + pad + sum(h + label_h + pad for h in row_h)
    sheet = Image.new("RGB", (sheet_w, sheet_h), tuple(int(c * 0.82) for c in background))
    draw = ImageDraw.Draw(sheet)
    font = _font(18)
    if title:
        draw.text((pad + 2, 8), title, fill=(245, 245, 245), font=_font(24))
    y = title_h + pad
    for (cells, labels), rh in zip(rows, row_h):
        x = pad
        for i, (c, lab) in enumerate(zip(cells, labels)):
            tile = Image.new("RGB", (col_w[i], rh), tuple(int(v) for v in background))
            tile.paste(c, ((col_w[i] - c.width) // 2, (rh - c.height) // 2))
            sheet.paste(tile, (x, y))
            draw.rectangle([x, y + rh, x + col_w[i], y + rh + label_h], fill=(40, 42, 48))
            draw.text((x + 8, y + rh + 5), lab, fill=(240, 240, 240), font=font)
            x += col_w[i] + pad
        y += rh + label_h + pad
    out_path = os.path.abspath(os.fspath(out_path))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sheet.save(out_path)
    return {"path": out_path, "iou": scores}
