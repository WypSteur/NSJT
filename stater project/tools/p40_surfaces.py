"""Finite semantic surface contract shared by terrain, clearance and export.

XY footprints only accelerate finite queries. They never assign ownership.
Source detail candidates, serialized activation, reviewed functions and native
observations are deliberately separate. Registration changes no source data.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from numbers import Integral
import hashlib
import json
import re

import numpy as np
import shapely

from p40r3_domains import BranchSoilSampler

SCHEMA = 'nsjt-semantic-surfaces/2'
ROLES = frozenset({'ground', 'road', 'cliff', 'foundation', 'obstacle',
                   'visual', 'design_reference', 'unknown'})
SOIL_ROLES = frozenset({'ground'})
SUPPORT_ROLES = frozenset({'ground', 'road', 'foundation'})
COLLISION_TYPES = frozenset({'Visible Mesh Final', 'Collision Mesh', 'Visible Mesh'})
CONTROLLER_MEMBER = 'levels/not_so_japan_toge/mainLevel.lua'
# Reviewed exact frozen P35 controller: contexts table plus one log callback.
# It does not execute either original controller or change scene activation.
REVIEWED_CONTROLLER_SHA256 = '07cafc40377c0fef322d207d5214de5894be7b1ec3f3ea28b8353296626f449f'


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def _freeze(value):
    if isinstance(value,dict):return MappingProxyType({k:_freeze(v)for k,v in value.items()})
    if isinstance(value,(list,tuple)):return tuple(_freeze(v)for v in value)
    return value


def _plain(value):
    if isinstance(value,(dict,MappingProxyType)):return {k:_plain(v)for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [_plain(v)for v in value]
    return value


def _unresolved_facets(triangles):
    q=np.asarray(triangles,float)
    edge=q[:,1:]-q[:,:1]
    area=np.linalg.norm(np.cross(edge[:,0],edge[:,1]),axis=1)
    scale=np.linalg.norm(edge,axis=2).max(1)
    return area<=np.finfo(float).eps*scale*scale*16


def _facet_ids(values,count):
    raw=tuple(range(count))if values is None else tuple(values)
    if any(isinstance(i,bool)or not isinstance(i,Integral)or i<0 for i in raw):
        raise ValueError('Nonnegative exact integer source facet identities required')
    ids=tuple(int(i)for i in raw)
    if len(ids)!=count or len(set(ids))!=len(ids):
        raise ValueError('Unique source-qualified facet identity per triangle required')
    return ids


def _frozen_triangles(triangles):
    # Bytes-backed storage cannot be made writable by a downstream adapter.
    q=np.asarray(triangles,dtype='<f8')
    return np.frombuffer(q.tobytes(),dtype='<f8').reshape(q.shape)


def review_activation(archive):
    """Recognize the actually reviewed controller, not a Lua regex safety proof.

    Any changed or additional level Lua invalidates this bounded review. Engine
    native detail selection and future/global code remain separately unknown.
    """
    members = sorted(n for n in archive.namelist()
                     if n.startswith('levels/not_so_japan_toge/') and n.lower().endswith('.lua'))
    raw = archive.read(CONTROLLER_MEMBER) if CONTROLLER_MEMBER in members else b''
    digest = hashlib.sha256(raw).hexdigest()
    return {'schema': 'nsjt-reviewed-activation/2', 'controller_member': CONTROLLER_MEMBER,
            'controller_sha256': digest, 'level_lua_members': members,
            'reviewed': members == [CONTROLLER_MEMBER] and digest == REVIEWED_CONTROLLER_SHA256,
            'evidence': 'Exact frozen P35 contexts-table/log-only callback reviewed; original CK callbacks not executed',
            'native_detail_selection': 'Unknown; all declared detail facets are conservative candidates',
            'global_engine_activation': 'Unknown; no native observation is inferred'}


def activation_policy(record, review):
    """Generalize active_surface_policy without turning omitted fields active."""
    collision = record.get('collisionType')
    physical = True if collision in COLLISION_TYPES else False if collision == 'None' else None
    render = record.get('isRenderEnabled')
    visible = (render and record.get('hidden') is not True) if type(render) is bool else None
    return {'controller_reviewed': bool(review.get('reviewed')),
            'collision_enabled': physical, 'render_enabled': visible,
            'hidden': record.get('hidden', 'omitted'),
            'serialized_collisionType': collision if collision is not None else 'omitted',
            'serialized_isRenderEnabled': render if render is not None else 'omitted',
            'collision_basis': 'Explicit serialized collision setting, not measured contact',
            'visual_basis': 'Serialized only; false flag does not disprove observed source rendering',
            'native_contact': 'Unknown', 'native_visual_role': 'Unknown'}


def filename_hints(names):
    """Non-authoritative search hints; never used by support/sample decisions."""
    out = set()
    for name in names:
        for token in ('ground', 'mountain', 'road', 'wall', 'soko', 'distant', 'sky'):
            if re.search(r'(?:^|_)' + token, Path(name).stem, re.I):
                out.add(token)
    return sorted(out)


@dataclass(frozen=True)
class SurfacePatch:
    surface_id: str
    branch_id: str
    triangles: np.ndarray
    role: str
    consumer: str
    facet_ids: tuple
    activation: dict
    evidence: dict
    provenance: dict
    hints: tuple = ()
    geometry_scope: str = 'conservative_all_declared_details'

    def __post_init__(self):
        for field in ('activation','evidence','provenance'):
            object.__setattr__(self,field,_freeze(getattr(self,field)))

    @property
    def function_reviewed(self):
        return bool(self.evidence.get('reviewed') and self.evidence.get('basis')
                    and self.evidence.get('reference'))

    @property
    def collision_candidate(self):
        return (self.activation.get('controller_reviewed') is True
                and self.activation.get('collision_enabled') is True)

    @property
    def physical_support(self):
        return self.collision_candidate and self.function_reviewed and self.role in SUPPORT_ROLES

    @property
    def soil(self):
        return self.physical_support and self.role in SOIL_ROLES

    @property
    def clearance_obstacle(self):
        # Unknown/unreviewed colliders remain conservative obstacles. Review is
        # mandatory for ownership, not a way to make uncertain geometry vanish.
        return self.activation.get('collision_enabled') is not False and not self.soil

    def contract(self):
        return {'id': self.surface_id, 'branch_id': self.branch_id, 'role': self.role,
                'consumer': self.consumer, 'source_facet_ids': list(self.facet_ids),
                'geometry_scope': self.geometry_scope,
                'geometry_sha256': hashlib.sha256(self.triangles.astype('<f8').tobytes()).hexdigest(),
                'activation': _plain(self.activation), 'function_evidence': _plain(self.evidence),
                'provenance': _plain(self.provenance), 'filename_hints_only': list(self.hints),
                'physical_support_candidate': self.physical_support, 'soil_candidate': self.soil,
                'clearance_obstacle': self.clearance_obstacle,
                'inactive_reference_only': self.activation.get('collision_enabled') is False,
                'native_contact_qualified': False,
                'visual_role_qualified': bool(self.function_reviewed
                    and self.evidence.get('native_visual_observation', False) is True
                    and self.evidence.get('native_visual_reference')),
                'bounds_xyz_m': [self.triangles.min((0, 1)).tolist(), self.triangles.max((0, 1)).tolist()]}


@dataclass(frozen=True)
class UnqualifiedDetail:
    """Preserved original facet evidence which is not a finite surface model.

    Degenerate details cannot supply a plane, normal, soil or contact support.
    Possible native colliders block a clearance claim until separately resolved.
    """
    detail_id: str
    branch_id: str
    consumer: str
    triangles: np.ndarray
    facet_ids: tuple
    activation: dict
    provenance: dict
    reason: str

    def __post_init__(self):
        object.__setattr__(self,'activation',_freeze(self.activation))
        object.__setattr__(self,'provenance',_freeze(self.provenance))

    @property
    def clearance_blocker(self):return self.activation.get('collision_enabled') is not False

    @property
    def physical_support(self):return False

    @property
    def soil(self):return False

    def contract(self):
        return {'id':self.detail_id,'branch_id':self.branch_id,'consumer':self.consumer,
                'source_facet_ids':list(self.facet_ids),'reason':self.reason,
                'geometry_sha256':hashlib.sha256(self.triangles.astype('<f8').tobytes()).hexdigest(),
                'activation':_plain(self.activation),'provenance':_plain(self.provenance),
                'disposition':'Exact original conservative detail retained; no finite surface authority',
                'physical_support_candidate':False,'soil_candidate':False,
                'clearance_blocker':self.clearance_blocker,'native_contact_qualified':False,
                'bounds_xyz_m':[self.triangles.min((0,1)).tolist(),self.triangles.max((0,1)).tolist()]}


class SurfaceRegistry:
    """Explicit finite surfaces; same-XY sheets are never combined implicitly."""
    def __init__(self, *, activation_review=None):
        self.activation_review = dict(activation_review or {})
        self.surfaces = {}
        self.unqualified_details = {}
        self._indexes = {}

    def register(self, consumer, triangles, *, branch_id, role='unknown', facet_ids=None,
                 record=None, evidence=None, provenance=None, names=(),
                 geometry_scope='conservative_all_declared_details', surface_id=None):
        q = np.asarray(triangles, dtype=float)
        if q.ndim != 3 or q.shape[1:] != (3, 3) or not len(q) or not np.isfinite(q).all():
            raise ValueError('Nonempty finite actual triangular geometry required')
        if np.any(_unresolved_facets(q)):
            raise ValueError('Degenerate or numerically unresolved finite source facet')
        if not isinstance(branch_id, str) or not branch_id or role not in ROLES:
            raise ValueError('Explicit nonempty branch identity and known semantic role required')
        ids=_facet_ids(facet_ids,len(q))
        if any(s.consumer==consumer and set(ids).intersection(s.facet_ids)
               for s in self.unqualified_details.values()):
            raise ValueError('Quarantined original detail cannot also receive finite surface authority')
        evidence = dict(evidence or {})
        # A reviewed classification may not smuggle a filename in as proof.
        if evidence.get('reviewed') and evidence.get('basis') in ('filename', 'filename_pattern', 'name'):
            raise ValueError('Filename hints cannot qualify a surface function')
        identity = surface_id or 'surface_' + _digest([consumer, branch_id, role, ids])[:24]
        if identity in self.surfaces or identity in self.unqualified_details:
            raise ValueError('Duplicate stable surface identity')
        frozen = _frozen_triangles(q)
        patch = SurfacePatch(identity, branch_id, frozen, role, consumer, ids,
                             activation_policy(record or {}, self.activation_review), evidence,
                             dict(provenance or {}), tuple(filename_hints(names)), geometry_scope)
        self.surfaces[identity] = patch
        self._indexes.clear()
        return patch

    def register_unqualified_detail(self,consumer,triangles,*,branch_id,facet_ids=None,
                                    record=None,provenance=None,reason,detail_id=None):
        """Account for exact unsupported original detail without inventing support.

        Only degenerate/numerically unresolved finite triangles enter this
        disposition. Valid surfaces must retain their normal semantic contract.
        Reviewed source-role facets still reject degeneration rather than being
        silently downgraded by this method.
        """
        q=np.asarray(triangles,float)
        if q.ndim!=3 or q.shape[1:]!=(3,3) or not len(q) or not np.isfinite(q).all():
            raise ValueError('Exact nonempty finite original triangle payload required')
        if not np.all(_unresolved_facets(q)):
            raise ValueError('Valid finite surfaces cannot be hidden in unqualified detail')
        if not isinstance(branch_id,str)or not branch_id or not isinstance(reason,str)or not reason.strip():
            raise ValueError('Explicit unqualified branch and reason required')
        ids=_facet_ids(facet_ids,len(q))
        if any(s.consumer==consumer and set(ids).intersection(s.facet_ids)
               for s in list(self.surfaces.values())+list(self.unqualified_details.values())):
            raise ValueError('Original facet already has a source disposition')
        identity=detail_id or 'unqualified_'+_digest([consumer,branch_id,ids])[:24]
        if identity in self.surfaces or identity in self.unqualified_details:
            raise ValueError('Duplicate stable source-detail identity')
        detail=UnqualifiedDetail(identity,branch_id,consumer,_frozen_triangles(q),ids,
                                 activation_policy(record or {},self.activation_review),
                                 dict(provenance or {}),reason)
        self.unqualified_details[identity]=detail
        return detail

    @classmethod
    def from_source_cache(cls, cache, reviewed_roles=(), *, consumers=None, names=None):
        """Adapt existing SourceCache with explicit reviewed scoped role records.

        Each role row carries consumer, branch_id, optional facet_ids, role,
        basis/reference/reviewed. Unassigned facets retain an unknown branch and
        conservative clearance role. All original triangle arrays stay exact.
        """
        registry = cls(activation_review=review_activation(cache.archive))
        rows = {}
        for row in reviewed_roles:
            rows.setdefault(row['consumer'], []).append(row)
        for consumer in sorted(consumers if consumers is not None else cache.scene):
            source = cache.get(consumer); q = np.asarray(source['triangles'],float); used = set()
            for row in rows.get(consumer, []):
                ids = list(range(len(q)))if 'facet_ids'not in row else list(_facet_ids(row['facet_ids'],len(row['facet_ids'])))
                if set(ids) & used or any(i < 0 or i >= len(q) for i in ids):
                    raise ValueError('Overlapping or missing reviewed source facet disposition')
                used.update(ids)
                registry.register(consumer, q[ids], branch_id=row['branch_id'], role=row['role'],
                                  facet_ids=ids, record=source['record'], evidence=row,
                                  provenance={'shape': source['shape'], 'source': source.get('provenance')},
                                  names=(names or {}).get(consumer, ()))
            rest = sorted(set(range(len(q))) - used)
            if rest:
                invalid=_unresolved_facets(q[rest]); valid=np.asarray(rest,int)[~invalid]
                if len(valid):registry.register(consumer, q[valid], branch_id=consumer + ':unqualified-detail',
                                  facet_ids=valid, record=source['record'],
                                  provenance={'shape': source['shape'], 'source': source.get('provenance')},
                                  names=(names or {}).get(consumer, ()))
                unresolved=np.asarray(rest,int)[invalid]
                if len(unresolved):registry.register_unqualified_detail(consumer,q[unresolved],
                    branch_id=consumer+':unqualified-detail',facet_ids=unresolved,record=source['record'],
                    provenance={'shape':source['shape'],'source':source.get('provenance'),
                                'geometry_scope':'conservative_all_declared_details'},
                    reason='Original unreviewed detail is degenerate or numerically unresolved under the unchanged scale-aware finite-surface predicate')
        return registry

    def clearance_issues(self,*,branch_id=None):
        return [s.contract()for _,s in sorted(self.unqualified_details.items())
                if s.clearance_blocker and(branch_id is None or s.branch_id==branch_id)]

    def require_clearance_ready(self,*,branch_id=None):
        issues=self.clearance_issues(branch_id=branch_id)
        if issues:
            raise ValueError('Unqualified original detail blocks finite clearance: '+','.join(r['id']for r in issues))
        return True

    def select(self, *, branch_id, purpose='soil'):
        if not isinstance(branch_id,str) or not branch_id:
            raise ValueError('Explicit branch required; no first/highest-hit ownership')
        if purpose not in ('soil', 'support', 'clearance', 'all'):
            raise ValueError('Unknown finite-surface query purpose')
        if purpose=='clearance':self.require_clearance_ready(branch_id=branch_id)
        return [s for _, s in sorted(self.surfaces.items()) if s.branch_id == branch_id
                and (purpose == 'all' or purpose == 'soil' and s.soil
                     or purpose == 'support' and s.physical_support
                     or purpose == 'clearance' and s.clearance_obstacle)]

    def sample(self, xy, *, branch_ids, purpose='soil'):
        """Branch-qualified finite sampling using the existing soil sampler.

        Missing requested branches remain missing. Walls do not become scalar
        soil. Ambiguity within a badly assigned folded branch remains invalid.
        """
        xy = np.asarray(xy, float).reshape(-1, 2)
        if not np.isfinite(xy).all():
            raise ValueError('Finite XY samples required')
        if branch_ids is None or len(branch_ids) != len(xy) or any(not isinstance(x,str) or not x for x in branch_ids):
            raise ValueError('One explicit branch identity per sample required')
        z = np.full(len(xy), np.nan); valid = np.zeros(len(xy), bool)
        ambiguous = np.zeros(len(xy), bool); normal = np.full((len(xy), 3), np.nan)
        surface = np.full(len(xy), '', dtype=object); facet = np.full(len(xy), -1, int)
        for branch in sorted(set(branch_ids)):
            selected = self.select(branch_id=branch, purpose=purpose)
            if not selected:
                continue
            key = (branch, purpose)
            if key not in self._indexes:
                q = np.concatenate([s.triangles for s in selected]); n = len(q)
                sampler = BranchSoilSampler(q.reshape(-1, 3), np.arange(n*3).reshape(-1, 3),
                                            np.full(n, branch, dtype=object))
                identities = [(s.surface_id, i) for s in selected for i in s.facet_ids]
                self._indexes[key] = sampler, identities
            sampler, identities = self._indexes[key]
            ids = np.flatnonzero(np.asarray(branch_ids) == branch)
            result = sampler.sample(xy[ids], [branch]*len(ids))
            z[ids] = result['z']; valid[ids] = result['valid']; ambiguous[ids] = result['ambiguous']
            normal[ids] = result['normal']
            for qi, ti in zip(ids[result['valid']], result['triangle_id'][result['valid']]):
                surface[qi], facet[qi] = identities[int(ti)]
        return {'z': z, 'valid': valid, 'ambiguous': ambiguous, 'normal': normal,
                'surface_id': surface, 'source_facet_id': facet, 'branch_id': np.asarray(branch_ids)}

    def finite_support(self, xyz, *, branch_id, tolerance_m=1e-7):
        """Actual 3D finite point/facet support; XY coincidence is insufficient."""
        p = np.asarray(xyz, float).reshape(-1, 3)
        if not np.isfinite(p).all() or not np.isfinite(tolerance_m) or tolerance_m <= 0:
            raise ValueError('Finite positions and declared positive metric tolerance required')
        patches = self.select(branch_id=branch_id, purpose='support')
        result = [[] for _ in p]
        for patch in patches:
            q = patch.triangles; low = q.min(1); high = q.max(1)
            for qi, point in enumerate(p):
                ids = np.flatnonzero(np.all(point >= low-tolerance_m, 1) & np.all(point <= high+tolerance_m, 1))
                for ti in ids:
                    tr = q[ti]; a, b = tr[1:]-tr[0]; n = np.cross(a, b); n /= np.linalg.norm(n)
                    d = float((point-tr[0])@n)
                    if abs(d) > tolerance_m:
                        continue
                    foot = point-d*n
                    # Local orthonormal scale avoids world-coordinate cancellation.
                    sides = [np.cross(y-x, foot-x)@n / np.linalg.norm(y-x)
                             for x, y in zip(tr, np.roll(tr, -1, axis=0))]
                    distance=abs(d)
                    if min(sides)<0:
                        edge=np.roll(tr,-1,axis=0)-tr
                        u=np.clip(np.sum((point-tr)*edge,axis=1)/np.sum(edge*edge,axis=1),0,1)
                        distance=float(np.linalg.norm(point-(tr+u[:,None]*edge),axis=1).min())
                    if distance<=tolerance_m:
                        result[qi].append({'surface_id': patch.surface_id,
                                           'facet_id': patch.facet_ids[int(ti)],
                                           'normal_gap_m': abs(d), 'finite_distance_m':distance,
                                           'branch_id': branch_id})
        return result

    def contract(self):
        rows = [s.contract() for _, s in sorted(self.surfaces.items())]
        value = {'schema': SCHEMA, 'activation_review': self.activation_review,
                 'surfaces': rows, 'xy_footprints_establish_ownership': False,
                 'implicit_height_selection': False, 'native_contact': 'Unknown'}
        # Optional section preserves all previously pinned contract hashes when
        # no unsupported detail exists, while making incomplete clearance loud.
        if self.unqualified_details:
            value['unqualified_details']=[s.contract()for _,s in sorted(self.unqualified_details.items())]
            value['source_facet_disposition']={
                'finite_facets':sum(len(s.facet_ids)for s in self.surfaces.values()),
                'unqualified_retained_facets':sum(len(s.facet_ids)for s in self.unqualified_details.values()),
                'clearance_gate':'Blocked'if self.clearance_issues()else'No possible-collider unresolved detail',
                'clearance_blocking_detail_ids':[r['id']for r in self.clearance_issues()]}
        value['contract_sha256'] = _digest(value)
        return value

    def write(self, directory):
        path = Path(directory); path.mkdir(parents=True, exist_ok=False)
        contract = self.contract(); arrays = {}
        for ordinal, row in enumerate(contract['surfaces']):
            key = 'surface_' + str(ordinal); arrays[key] = self.surfaces[row['id']].triangles
            row['geometry_key'] = key
        for ordinal,row in enumerate(contract.get('unqualified_details',[])):
            key='unqualified_'+str(ordinal);arrays[key]=self.unqualified_details[row['id']].triangles
            row['geometry_key']=key
        np.savez_compressed(path/'surfaces.npz', **arrays)
        contract['geometry_file_sha256'] = hashlib.sha256((path/'surfaces.npz').read_bytes()).hexdigest()
        (path/'registry.json').write_text(json.dumps(contract, sort_keys=True, indent=2, allow_nan=False)+'\n')
        return contract

    @classmethod
    def read(cls, directory):
        """Verify the shared contract and exact finite payload on every adapter."""
        path=Path(directory); saved=json.loads((path/'registry.json').read_text())
        if saved.get('schema')!=SCHEMA:
            raise ValueError('Semantic surface contract V2 required')
        if hashlib.sha256((path/'surfaces.npz').read_bytes()).hexdigest()!=saved['geometry_file_sha256']:
            raise ValueError('Finite semantic geometry changed')
        registry=cls(activation_review=saved['activation_review'])
        with np.load(path/'surfaces.npz',allow_pickle=False)as data:
            expected={r['geometry_key']for r in saved['surfaces']+saved.get('unqualified_details',[])}
            if expected!=set(data.files):raise ValueError('Semantic payload has unreferenced or missing geometry arrays')
            for row in saved['surfaces']:
                q=data[row['geometry_key']]
                if hashlib.sha256(q.astype('<f8').tobytes()).hexdigest()!=row['geometry_sha256']:
                    raise ValueError('Finite semantic surface payload mismatch')
                activation=row['activation']
                record={'collisionType':activation['serialized_collisionType'],
                        'isRenderEnabled':activation['serialized_isRenderEnabled'],
                        'hidden':activation['hidden']}
                patch=registry.register(row['consumer'],q,branch_id=row['branch_id'],role=row['role'],
                                        facet_ids=row['source_facet_ids'],record=record,
                                        evidence=row['function_evidence'],provenance=row['provenance'],
                                        geometry_scope=row['geometry_scope'],surface_id=row['id'])
                # Hints are retained data and cannot influence qualification.
                registry.surfaces[row['id']]=SurfacePatch(**{**patch.__dict__,'hints':tuple(row['filename_hints_only'])})
            for row in saved.get('unqualified_details',[]):
                q=data[row['geometry_key']]
                if hashlib.sha256(q.astype('<f8').tobytes()).hexdigest()!=row['geometry_sha256']:
                    raise ValueError('Unqualified original detail payload mismatch')
                activation=row['activation']
                record={'collisionType':activation['serialized_collisionType'],
                        'isRenderEnabled':activation['serialized_isRenderEnabled'],'hidden':activation['hidden']}
                registry.register_unqualified_detail(row['consumer'],q,branch_id=row['branch_id'],
                    facet_ids=row['source_facet_ids'],record=record,provenance=row['provenance'],
                    reason=row['reason'],detail_id=row['id'])
        if registry.contract()['contract_sha256']!=saved['contract_sha256']:
            raise ValueError('Semantic contract changed or cannot be reproduced')
        return registry
