"""Version 2: rigid XYZ translation plus yaw; original source assets stay local.

The frozen XY-only v1 module/reports remain reproducible. World-Z values may
change by ONE constant per stage; relative heights, grades and banking may not.
"""
import copy, math
import p32_stage as v1

SCHEMA='nsjt-geographic-stage-placement/2'


def validate(value):
    allowed={'schema','yaw_degrees','translation_xyz_m','source_anchor_xy_m','scale'}
    if set(value)-allowed or value.get('schema')!=SCHEMA:
        raise ValueError('Explicit v2 rigid XYZ schema required; pitch/roll/deformation prohibited')
    xyz=v1.finite(value.get('translation_xyz_m'),3)
    v1.validate_placement(as_v1(value))
    return value


def as_v1(value):
    return {'schema':v1.SCHEMA,'yaw_degrees':value.get('yaw_degrees'),
            'translation_xy_m':value.get('translation_xyz_m',[None,None])[:2],
            'source_anchor_xy_m':value.get('source_anchor_xy_m',[0,0]),'scale':value.get('scale')}


def from_v1(value,translation_z_m=0.):
    v1.validate_placement(value)
    out={'schema':SCHEMA,'yaw_degrees':value['yaw_degrees'],
         'translation_xyz_m':[*value['translation_xy_m'],translation_z_m],
         'source_anchor_xy_m':copy.deepcopy(value.get('source_anchor_xy_m',[0,0])),'scale':1}
    return validate(out)


def point(value,placement):
    validate(placement);out=v1.point(value,as_v1(placement));dz=placement['translation_xyz_m'][2]
    if dz:out[2]=out[2]+dz
    return out


def direction(value,placement):
    validate(placement);return v1.direction(value,as_v1(placement))


def rotation(value,placement):
    validate(placement);return v1.rotation(value,as_v1(placement))


def transform_record(record,placement,*,defaults=None):
    validate(placement)
    out,status=v1.transform_record(record,as_v1(placement),defaults=defaults)
    if out is None or status['status']=='Source metadata retained':return out,status
    dz=placement['translation_xyz_m'][2]
    if dz:
        out['position'][2]+=dz
        if record['class']=='DecalRoad':
            for node in out['nodes']:node[2]+=dz
    return out,{'status':'Proposed','reason':'Rigid XYZ/yaw mathematical derivative; native class/default gates retained'}


def transform_forest(record,placement):
    validate(placement);out=v1.transform_forest(record,as_v1(placement));dz=placement['translation_xyz_m'][2]
    if dz:out['pos'][2]+=dz
    return out
