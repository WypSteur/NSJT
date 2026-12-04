"""Typed native scene transform contract /2; Forest JSON is intentionally absent.

Mathematical matrices multiply column vectors. Scene nine-number arrays contain
successive native columns. Source authoring precision and local scale survive.
"""
import copy
import math
import numpy as np
from p32_placement import validate

SCHEMA = 'nsjt-native-scene-transform/2'
SPATIAL = {'TSStatic', 'SpawnSphere', 'SpotLight', 'PointLight', 'SFXEmitter', 'SFXSpace', 'DecalRoad'}


def finite(value, shape):
    out = np.asarray(value, dtype=float)
    if out.shape != shape or not np.isfinite(out).all():
        raise ValueError('Invalid finite transform shape: ' + str(shape))
    return out


def yaw_basis(placement):
    validate(placement)
    a = math.radians(placement['yaw_degrees']); c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]])


def decode_scene_basis(values):
    return finite(values, (9,)).reshape(3, 3).T.copy()


def encode_scene_basis(matrix):
    return finite(matrix, (3, 3)).T.ravel().tolist()


def transform_position(value, placement):
    R = yaw_basis(placement)
    anchor = np.array([*placement.get('source_anchor_xy_m', [0, 0]), 0.], float)
    return (R @ (finite(value, (3,)) - anchor) + placement['translation_xyz_m']).tolist()


def transform_direction(value, placement):
    return (yaw_basis(placement) @ finite(value, (3,))).tolist()


def transform_normal(value, placement):
    # Whole-stage transform is rigid, so normal rotates like a direction.
    # Never normalize away authored magnitude. Object scale has a distinct path.
    return transform_direction(value, placement)


def compose_scene_orientation(source_values, placement):
    return encode_scene_basis(yaw_basis(placement) @ decode_scene_basis(source_values))


def apply_tsstatic_local_geometry(vertices, source_rotation, source_position, source_scale, placement):
    """TSStatic: authored local scale, source native basis, source position, stage.

    getTransform() bases exclude separate getScale(); do not insert scale into
    emitted rotationMatrix or normalize it. This function is not ForestItem API.
    """
    v = np.asarray(vertices, float)
    if v.ndim != 2 or v.shape[1] != 3 or not np.isfinite(v).all():
        raise ValueError('Finite Nx3 local vertices required')
    local = (v * finite(source_scale, (3,))) @ decode_scene_basis(source_rotation).T
    source = local + finite(source_position, (3,))
    R = yaw_basis(placement)
    anchor = np.array([*placement.get('source_anchor_xy_m', [0, 0]), 0.])
    return (source - anchor) @ R.T + placement['translation_xyz_m']


def transform_local_normal(value, source_rotation, source_scale, placement):
    scale = finite(source_scale, (3,))
    if np.any(scale == 0):
        raise ValueError('Singular authored scale has no normal transform')
    native = decode_scene_basis(source_rotation)
    try:
        normal = np.linalg.solve(native.T, finite(value, (3,)) / scale)
    except np.linalg.LinAlgError as exc:
        raise ValueError('Singular source basis') from exc
    return transform_normal(normal, placement)


def transform_source_quaternion_xyzw(value, placement):
    """Site parking loader uses quat(data.rot), saves {rot.x,rot.y,rot.z,rot.w}.

    Preserve source quaternion magnitude; compose q_yaw * q_source.
    """
    yaw_basis(placement)
    x, y, z, w = finite(value, (4,))
    a = math.radians(placement['yaw_degrees']) / 2; c, s = math.cos(a), math.sin(a)
    return [float(c*x-s*y), float(c*y+s*x), float(c*z+s*w), float(c*w-s*z)]


def transform_world_spline_node(value, placement, *, dialect):
    if dialect == 'DecalRoad/4':
        a = finite(value, (4,))
        return transform_position(a[:3], placement) + [float(a[3])]
    if dialect == 'MeshRoad/8':
        a = finite(value, (8,))
        return transform_position(a[:3], placement) + a[3:5].tolist() + transform_normal(a[5:], placement)
    raise ValueError('Unsupported world spline node dialect')


def spatial_record(canonical, source, placement, evidence):
    yaw_basis(placement)
    cls = source['class']
    if cls not in SPATIAL:
        raise ValueError('Unsupported scene transform class: ' + cls)
    out = copy.deepcopy(canonical); used = []
    p = source.get('position')
    if p is None:
        p = evidence.get(cls, {}).get('position')
        if p is None: raise ValueError('Unobserved missing position for ' + cls)
        used.append('position')
    out['position'] = transform_position(p, placement)
    rotation = source.get('rotationMatrix')
    if rotation is None and cls in {'DecalRoad', 'PointLight'}:
        out.pop('rotationMatrix', None)
    else:
        if rotation is None:
            rotation = evidence.get(cls, {}).get('rotationMatrix')
            if rotation is None: raise ValueError('Unobserved missing rotation for ' + cls)
            used.append('rotationMatrix')
        out['rotationMatrix'] = compose_scene_orientation(rotation, placement)
    if cls == 'DecalRoad':
        if not source.get('nodes'): raise ValueError('Missing source road nodes')
        out['nodes'] = [transform_world_spline_node(n, placement, dialect='DecalRoad/4') for n in source['nodes']]
    if any(out.get(k) != v for k, v in canonical.items() if k not in {'position', 'rotationMatrix', 'nodes'}):
        raise ValueError('Nontransform canonical field changed')
    return out, used
