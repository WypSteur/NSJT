"""Independent source-derived expectations. Does NOT import the compiler math.

Scalar column rotation intentionally differs from the NumPy compiler path.
Forest serialization is not inferred here. No game, staging, or original writes.
"""
import math
import numpy as np


def rotate_vector(vector, placement):
    x, y, z = vector
    a = math.radians(placement['yaw_degrees']); c, s = math.cos(a), math.sin(a)
    return [c*x-s*y, s*x+c*y, z]


def source_point(value, placement):
    anchor = placement.get('source_anchor_xy_m', [0, 0])
    r = rotate_vector([value[0]-anchor[0], value[1]-anchor[1], value[2]], placement)
    return [r[i]+placement['translation_xyz_m'][i] for i in range(3)]


def source_columns(source_rotation, placement):
    if len(source_rotation) != 9: raise ValueError('Nine original column components required')
    return [rotate_vector(source_rotation[i:i+3], placement) for i in (0, 3, 6)]


def geometry(vertices, source_rotation, source_position, source_scale, placement):
    columns = [source_rotation[i:i+3] for i in (0, 3, 6)]
    result = []
    for vertex in vertices:
        scaled = [vertex[i]*source_scale[i] for i in range(3)]
        local = [sum(columns[j][i]*scaled[j] for j in range(3)) + source_position[i] for i in range(3)]
        result.append(source_point(local, placement))
    return np.array(result)


def verify_scene_record(row, source, canonical, placement, defaults):
    cls = source['class']; fields = {'position', 'rotationMatrix', 'nodes'}
    if {k: v for k, v in row.items() if k not in fields} != {k: v for k, v in canonical.items() if k not in fields}:
        raise ValueError('Canonical nontransform fields changed: ' + row['name'])
    p = source.get('position', defaults.get(cls, {}).get('position'))
    if p is None: raise ValueError('Missing independently witnessed position')
    expected = {'position': source_point(p, placement)}
    if not np.allclose(row['position'], expected['position'], atol=1e-10, rtol=0):
        raise ValueError('Position does not preserve rigid source relationship')
    matrix = source.get('rotationMatrix')
    if matrix is None and cls not in ('DecalRoad', 'PointLight'):
        matrix = defaults.get(cls, {}).get('rotationMatrix')
        if matrix is None: raise ValueError('Unwitnessed source rotation omission')
    if matrix is not None:
        expected['expected_native_columns'] = source_columns(matrix, placement)
        if not np.allclose(np.array(row.get('rotationMatrix', [])).reshape(3, 3),
                           expected['expected_native_columns'], atol=1e-14, rtol=0):
            raise ValueError('Native basis violates source-preserving rigid transform: ' + row['name'])
    elif 'rotationMatrix' in row:
        raise ValueError('Omitted class orientation must not be invented')
    if cls == 'DecalRoad':
        expected['nodes'] = [source_point(n[:3], placement)+n[3:] for n in source['nodes']]
        if not np.allclose(row['nodes'], expected['nodes'], atol=1e-10, rtol=0):
            raise ValueError('World road nodes double-transformed or distorted')
    return expected
