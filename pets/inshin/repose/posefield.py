"""Posture field for Inshin (model space: metres, Y up, front +Z).

deform(P, kind) maps original positions to the new pose:
  1. head scaled by HEAD_S around the head/neck junction (smooth taper through the upper neck)
  2. chest opened: sternum/breast area lifted & pushed forward a little, chest widened,
     shoulders (and the whole arms) pulled back and slightly down, and pulled in (narrower shoulders)
  3. spine posture: lower torso shifted forward (belly out) + front belly rounded a little,
     upper body bent back around a spine line near the back (chest faces up = opens),
     neck counter-bent so the head stays almost upright (chin up a touch)
Arms (and the separate hand mesh) follow the shoulder rigidly (translation only) so hands do not swing.
Veils use the same field without the arm override.
All weights are computed from ORIGINAL positions, so the map is one smooth function per mesh kind.
"""
import numpy as np

P = dict(
    HEAD_S=0.90, head_pivot=(0.0, 1.575, -0.025), head_y=(1.53, 1.60), strand_y=(1.50, 1.63), strand_r=(0.055, 0.09),
    head_r=(0.11, 0.15), head_ry=(1.60, 1.64),
    spine_z=-0.04,
    lean_deg=5.5, lean_y=(1.20, 1.44),          # upper body bends back (chest opens upward)
    neck_deg=3.5, neck_y=(1.50, 1.585),         # neck counter-bend (net head tilt = neck_deg - lean_deg, chin up)
    belly_shift=0.012, belly_y=(1.06, 1.24),    # lower torso / spine shifted forward
    bulge=0.006, bulge_y=(1.13, 1.22, 1.30, 1.37), bulge_x=(0.06, 0.12), bulge_z=(0.0, 0.06),
    chest_lift=(0.0, 0.003, 0.010), chest_widen=0.04, chest_y=(1.33, 1.41, 1.48, 1.54), chest_x=(0.12, 0.18), chest_z=(-0.02, 0.05),
    shoulder=(0.0, -0.002, -0.012), sh_x=(0.10, 0.19), sh_y=(1.26, 1.40), sh_top=(1.555, 1.60),
    narrow=0.018, nar_x=(0.12, 0.21), nar_y=(1.30, 1.40), nar_top=(1.57, 1.63),   # shoulders pulled in (each side)
    arm_x=(0.16, 0.26), arm_y=(1.00, 1.08), shoulder_ref=(0.17, 1.42, -0.03),
)

def S(a, b, t):
    t = np.clip((t - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)

def bump(y, a, b, c, d):
    return S(a, b, y) * (1 - S(c, d, y))

# ---- spine curve (precomputed table) ----
_YS = np.linspace(-1.0, 3.0, 40001)
def _phi(y, p=P):
    return (-np.radians(p['lean_deg']) * S(*p['lean_y'], y) + np.radians(p['neck_deg']) * S(*p['neck_y'], y))
def _build(p=P):
    ph = _phi(_YS, p)
    dy = np.diff(_YS)
    cy = np.concatenate([[_YS[0]], _YS[0] + np.cumsum(np.cos(0.5 * (ph[1:] + ph[:-1])) * dy)])
    cz = np.concatenate([[0.0], np.cumsum(np.sin(0.5 * (ph[1:] + ph[:-1])) * dy)])
    cz = cz + p['spine_z'] + p['belly_shift'] * S(*p['belly_y'], _YS)
    return ph, cy, cz
_PH, _CY, _CZ = _build()

def bend(Q):
    """Q: (n,3) positions -> bent positions (slice at height y rotated about spine point C(y))."""
    y = Q[:, 1]
    ph = np.interp(y, _YS, _PH); cy = np.interp(y, _YS, _CY); cz = np.interp(y, _YS, _CZ)
    d = Q[:, 2] - P['spine_z']
    out = Q.copy()
    out[:, 1] = cy - d * np.sin(ph)
    out[:, 2] = cz + d * np.cos(ph)
    return out

def head_scale(X):
    p = P; piv = np.array(p['head_pivot'])
    x, y, z = X[:, 0], X[:, 1], X[:, 2]
    r = np.hypot(x - piv[0], z - piv[2])
    # neck core tapers over head_y; the hair strands beside the neck (larger r) over the longer strand_y ramp
    k = S(*p['strand_r'], r)
    lo = p['head_y'][0] + (p['strand_y'][0] - p['head_y'][0]) * k
    hi = p['head_y'][1] + (p['strand_y'][1] - p['head_y'][1]) * k
    t = np.clip((y - lo) / (hi - lo), 0, 1); w = t * t * (3 - 2 * t)
    # shoulders / shoulder ornaments (far from the neck axis, below the head) are left alone
    w = w * (1 - S(*p['head_r'], r) * (1 - S(*p['head_ry'], y)))
    s = 1 - (1 - p['HEAD_S']) * w
    return piv + (X - piv) * s[:, None]

def chest_disp(X, arms=True, narrow=True):
    p = P
    x, y, z = X[:, 0], X[:, 1], X[:, 2]
    ax = np.abs(x)
    D = np.zeros_like(X)
    # sternum / chest lift + widen
    wc = bump(y, *p['chest_y']) * S(*p['chest_z'], z) * (1 - S(*p['chest_x'], ax))
    D += wc[:, None] * np.array(p['chest_lift'])
    D[:, 0] += p['chest_widen'] * x * wc
    # front belly rounding
    wb = bump(y, *p['bulge_y']) * S(*p['bulge_z'], z) * (1 - S(*p['bulge_x'], ax))
    D[:, 2] += p['bulge'] * wb
    # shoulders back / out / down (+ arms)
    ws = S(*p['sh_x'], ax) * S(*p['sh_y'], y)
    ws = ws * (1 - S(*p['sh_top'], y))
    sh = np.array(p['shoulder'])
    D[:, 0] += np.sign(x) * sh[0] * ws
    D[:, 1] += sh[1] * ws
    D[:, 2] += sh[2] * ws
    # narrower shoulders: deltoids / shoulder tops / upper back sides pulled toward the centre (breasts left alone)
    if narrow:
        D[:, 0] -= np.sign(x) * p['narrow'] * narrow_weight(X)
    return D

def narrow_weight(X):
    p = P
    return S(*p['nar_x'], np.abs(X[:, 0])) * S(*p['nar_y'], X[:, 1]) * (1 - S(*p['nar_top'], X[:, 1]))

def arm_weight(X):
    p = P
    return S(*p['arm_x'], np.abs(X[:, 0])) * S(*p['arm_y'], X[:, 1])

def _torso(X, arms):
    X1 = head_scale(X)
    X2 = X1 + chest_disp(X, arms)
    return bend(X2)

def _joint_shift(sign):
    """Displacement of the shoulder joint centre under the torso field (arms follow it rigidly, translation only)."""
    j = np.array([[sign * P['shoulder_ref'][0], P['shoulder_ref'][1], P['shoulder_ref'][2]]])
    X1 = head_scale(j); X2 = X1 + chest_disp(j, False, narrow=False)
    return (bend(X2) - j)[0]
_JS = {1: _joint_shift(1.0), -1: _joint_shift(-1.0)}

def deform(X, kind='body'):
    """kind: 'body' / 'hands' / 'legs' (arm override on) or 'veils' (no arm override)."""
    X = np.asarray(X, dtype=np.float64)
    arms = kind != 'veils'
    T = _torso(X, arms=False)
    if not arms:
        return T
    wa = arm_weight(X)
    sh = np.where(X[:, :1] >= 0, _JS[1], _JS[-1])
    A = X + sh
    A[:, 0] -= np.sign(X[:, 0]) * P['narrow']          # arms move in with the narrower shoulders
    return T * (1 - wa[:, None]) + A * wa[:, None]

def jacobian(X, kind='body', h=2e-5):
    X = np.asarray(X, dtype=np.float64)
    J = np.empty((len(X), 3, 3))
    for k in range(3):
        e = np.zeros(3); e[k] = h
        J[:, :, k] = (deform(X + e, kind) - deform(X - e, kind)) / (2 * h)
    return J

def transform_normals(X, N, kind='body'):
    J = jacobian(X, kind)
    Jit = np.linalg.inv(J).transpose(0, 2, 1)
    M = np.einsum('nij,nj->ni', Jit, N)
    return M / np.linalg.norm(M, axis=1, keepdims=True)
