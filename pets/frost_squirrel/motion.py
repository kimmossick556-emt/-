"""Step 4 - the "Idle_Wind" clip: the frost squirrel standing in a gusty breeze.

A seamless 6 s loop (every term is periodic in the clip length), sampled per frame:

* gusts: one slow swell per loop, arriving later the further downwind a bone is,
* body : breathing, a slight brace against the gust, small look-around of the head,
* fur  : ears, ear fans, cheeks and chest fluff are pressed back and flutter,
* tail : sways as a whole, its lobes lag behind and flutter,
* wind ribbons / wisps: lean downwind and carry travelling waves from root to tip,
* effect bones: wind streaks circle the animal, frost glints ride a rising spiral.
"""
from __future__ import annotations

import numpy as np

CLIP = "Idle_Wind"
FPS = 30
SECONDS = 6.0
FRAMES = int(FPS * SECONDS)
GUST_SPEED = 1.3            # m/s: how fast a gust front crosses the animal
TAU = 2.0 * np.pi


# ---- tiny quaternion helpers (w, x, y, z) ------------------------------------------------
def q_axis(axis, angle):
    a = np.asarray(axis, float)
    n = np.linalg.norm(a)
    if n < 1e-9:
        return np.array([1.0, 0.0, 0.0, 0.0])
    s = np.sin(angle / 2.0) / n
    return np.array([np.cos(angle / 2.0), a[0] * s, a[1] * s, a[2] * s])


def q_mul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return np.array([aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw])


def gust(t: float, delay: float = 0.0) -> float:
    """Wind strength 0.25 .. 1 at time t (seconds); periodic in SECONDS."""
    p = TAU * (t - delay) / SECONDS
    return float(np.clip(0.62 + 0.30 * np.sin(p - 0.6) + 0.10 * np.sin(2 * p + 1.3) + 0.05 * np.sin(3 * p + 0.4), 0.25, 1.0))


def bump(u: float, rise: float = 0.18, fall: float = 0.35) -> float:
    """0 -> 1 -> 0 over u in 0..1 with smooth ends."""
    def s(x):
        x = min(max(x, 0.0), 1.0)
        return x * x * (3 - 2 * x)
    return s(u / rise) * (1.0 - s((u - (1.0 - fall)) / fall))


def build_actions(arm_obj, rig: dict, fx: dict | None) -> list:
    import bpy
    from mathutils import Quaternion, Vector
    from .assemble import to_bl

    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, FRAMES
    wind = to_bl(np.array(rig["wind"]))
    up = np.array([0.0, 0.0, 1.0])
    fwd = to_bl(np.array(rig["frame"]["F"]))
    left = to_bl(np.array(rig["frame"]["S"]))
    deg = np.radians

    bones = {b.name: b for b in arm_obj.data.bones}
    rest_q = {n: np.array(b.matrix_local.to_quaternion()) for n, b in bones.items()}
    rest_head = {n: np.array(b.head_local) for n, b in bones.items()}
    direction = {n: np.array(b.tail_local - b.head_local) / max((b.tail_local - b.head_local).length, 1e-9)
                 for n, b in bones.items()}
    delay = {n: float(rest_head[n] @ wind) / GUST_SPEED for n in bones}

    def local(name, q_world):
        """Armature-space rotation delta -> the bone's own pose rotation."""
        r = rest_q[name]
        r_inv = r * np.array([1, -1, -1, -1])
        return q_mul(q_mul(r_inv, q_world), r)

    def wind_axes(name):
        d = direction[name]
        a1 = np.cross(d, wind)
        if np.linalg.norm(a1) < 0.2:
            a1 = np.cross(d, up)
        a1 /= np.linalg.norm(a1)
        a2 = np.cross(d, a1)
        return a1, a2 / np.linalg.norm(a2), float(np.linalg.norm(np.cross(d, wind)))

    chains = []
    for k, c in enumerate(rig["chains"]):
        names = [f"{c['prefix']}_{chr(97 + i)}" for i in range(c["bones"])]
        chains.append({"names": names, "k1": (3, 4, 5, 4, 3)[k % 5], "k2": (5, 7, 6, 5, 7)[(k * 2) % 5],
                       "phase": 0.9 * k, "amp": 1.0 if c["prefix"].startswith("ribbon") else 0.8})
    lobes = [("tail_low_a", "tail_low_b"), ("tail_back_a", "tail_back_b"), ("tail_mid_a", "tail_mid_b"),
             ("tail_top_a", "tail_top_b"), ("tail_front_a", "tail_front_b")]
    tail_chain = ["tail_01", "tail_02", "tail_03", "tail_04", "tail_05"]
    swirl_axis = np.array([0.0, 0.0, 1.0])

    action = bpy.data.actions.new(CLIP)
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = action
    pose = arm_obj.pose.bones

    def key(name, frame, rot=None, loc=None, scale=None):
        pb = pose[name]
        if rot is not None:
            pb.rotation_quaternion = Quaternion(rot.tolist())
            pb.keyframe_insert("rotation_quaternion", frame=frame, group=name)
        if loc is not None:
            pb.location = Vector(loc.tolist())
            pb.keyframe_insert("location", frame=frame, group=name)
        if scale is not None:
            pb.scale = Vector(scale.tolist())
            pb.keyframe_insert("scale", frame=frame, group=name)

    for frame in range(FRAMES + 1):
        t = (frame % FRAMES) / FPS
        p = TAU * t / SECONDS
        g = gust(t, delay["chest"])

        # ---- body ------------------------------------------------------------------------
        lean_axis = np.cross(up, wind)
        breath = 0.5 + 0.5 * np.sin(2 * p - 0.5)
        key("hips", frame,
            rot=local("hips", q_mul(q_axis(lean_axis, deg(0.9 * g + 0.4 * np.sin(2 * p + 0.3))),
                                    q_axis(fwd, deg(0.6 * np.sin(p + 1.1))))),
            loc=np.array(bones["hips"].matrix_local.to_3x3().inverted() @ Vector((up * (0.0025 * breath - 0.002 * g)).tolist())))
        key("spine", frame, rot=local("spine", q_axis(lean_axis, deg(-0.5 * g + 0.5 * breath))))
        s = 1.0 + 0.014 * breath
        key("chest", frame, rot=local("chest", q_axis(lean_axis, deg(-0.4 * g))), scale=np.array([s, s, s]))
        key("neck", frame, rot=local("neck", q_axis(left, deg(1.2 * g - 0.6))), scale=np.array([1 / s, 1 / s, 1 / s]))
        gh = gust(t, delay["head"])
        head_q = q_mul(q_axis(up, deg(3.2 * np.sin(p + 0.8) + 1.1 * np.sin(2 * p + 2.0))),
                       q_mul(q_axis(left, deg(2.4 * gh - 1.0 + 0.5 * np.sin(3 * p))), q_axis(fwd, deg(1.6 * np.sin(p + 2.2)))))
        key("head", frame, rot=local("head", head_q))

        # ---- fur on the head and chest ---------------------------------------------------
        for name, lean, amp, k1, ph in (
                ("ear.L", 4.0, 2.2, 11, 0.0), ("ear_tip.L", 6.0, 4.0, 11, -0.9),
                ("ear.R", 4.0, 2.2, 13, 1.7), ("ear_tip.R", 6.0, 4.0, 13, 0.8),
                ("ear_fan.L", 4.5, 3.0, 9, 2.4), ("ear_fan.R", 4.5, 3.0, 10, 4.0),
                ("cheek.L", 3.5, 2.6, 8, 1.0), ("cheek.R", 3.5, 2.6, 9, 3.1),
                ("chest_fluff", 2.5, 2.4, 7, 0.5)):
            a1, a2, cross = wind_axes(name)
            gb = gust(t, delay[name])
            flutter = amp * (0.35 + 0.65 * gb)
            q = q_mul(q_axis(a1, deg(lean * gb * max(cross, 0.4) + flutter * np.sin(k1 * p + ph))),
                      q_axis(a2, deg(0.6 * flutter * np.sin((k1 + 2) * p + 1.3 * ph + 0.7))))
            key(name, frame, rot=local(name, q))

        # ---- tail -------------------------------------------------------------------------
        for i, name in enumerate(tail_chain):
            a1, a2, cross = wind_axes(name)
            gb = gust(t, delay[name])
            q = q_mul(q_axis(a1, deg((0.5 + 0.25 * i) * gb)),
                      q_mul(q_axis(a2, deg((1.2 + 0.25 * i) * np.sin(p - 0.55 * i + 0.4) + 0.7 * np.sin(2 * p - 0.8 * i))),
                            q_axis(direction[name], deg(0.8 * np.sin(p - 0.5 * i + 2.0)))))
            key(name, frame, rot=local(name, q))
        for j, pair in enumerate(lobes):
            for i, name in enumerate(pair):
                a1, a2, cross = wind_axes(name)
                gb = gust(t, delay[name])
                k1 = (3, 4, 5, 4, 3)[j]
                amp = (2.1, 4.2)[i] * (0.4 + 0.6 * gb)
                q = q_mul(q_axis(a1, deg((1.5, 2.5)[i] * gb * max(cross, 0.4) + amp * np.sin(k1 * p - 1.0 * i + 1.3 * j))),
                          q_axis(a2, deg(0.7 * amp * np.sin((k1 + 1) * p - 1.2 * i + 2.1 * j))))
                key(name, frame, rot=local(name, q))

        # ---- wind ribbons and wisps: lean + travelling waves -----------------------------
        for c in chains:
            n = len(c["names"])
            for i, name in enumerate(c["names"]):
                a1, a2, cross = wind_axes(name)
                gb = gust(t, delay[name])
                grow = ((i + 1) / n) ** 1.2
                wave = c["amp"] * (0.45 + 0.55 * gb)
                th1 = 3.2 * gb * cross * (0.5 + 0.5 * grow) + 6.5 * wave * grow * np.sin(c["k1"] * p - 0.95 * i + c["phase"])
                th2 = 4.0 * wave * grow * np.sin(c["k2"] * p - 1.15 * i + 1.7 * c["phase"] + 0.6)
                tw = 5.0 * wave * grow * np.sin((c["k1"] + 1) * p - 0.8 * i + 0.5 * c["phase"])
                q = q_mul(q_axis(a1, deg(th1)), q_mul(q_axis(a2, deg(th2)), q_axis(direction[name], deg(tw))))
                key(name, frame, rot=local(name, q))

        # ---- effect -----------------------------------------------------------------------
        if fx:
            for k, part in enumerate(fx["streaks"]):
                name = part["name"]
                turns = (1, 2, 1, 1, 2, 1, 2, 1)[k % 8]
                life = (2, 3, 2, 3, 2, 2, 3, 2)[k % 8]
                u = (life * t / SECONDS + 0.29 * k) % 1.0
                # always present: the ribbon swells and thins (never to nothing) while it circles
                thick = 0.40 + 0.60 * bump(u, 0.20, 0.35) * (0.85 + 0.15 * gust(t))
                radial = 0.92 + 0.14 * np.sin(TAU * u) ** 2
                axis = direction[name]
                key(name, frame, rot=local(name, q_axis(axis, TAU * turns * t / SECONDS + 0.9 * k)),
                    scale=np.array([radial, thick, radial]))
            for k, part in enumerate(fx["glints"]):
                name = part["name"]
                u = (2 * t / SECONDS + k / len(fx["glints"])) % 1.0
                ang = TAU * (0.65 * u + 0.17 * k) + 0.6 * k
                radius = 0.40 + 0.10 * np.sin(TAU * u + k)
                height = 0.12 + 0.56 * u + 0.03 * np.sin(TAU * 2 * u + k)
                centre = np.array([radius * np.cos(ang), radius * np.sin(ang), height]) + np.array([-0.02, 0.03, 0.0])
                offset = centre - rest_head[name]
                size = max(bump(u, 0.15, 0.30) * (0.9 + 0.25 * np.sin(TAU * 5 * u + k)), 0.001)
                key(name, frame, rot=local(name, q_axis(swirl_axis, TAU * 1.5 * u + k)),
                    loc=np.array(bones[name].matrix_local.to_3x3().inverted() @ Vector(offset.tolist())),
                    scale=np.array([size, size, size]))

    # rest pose for the viewport
    for pb in pose:
        pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
        pb.location = Vector((0, 0, 0))
        pb.scale = Vector((1, 1, 1))
    scene.frame_set(0)
    return [CLIP]
