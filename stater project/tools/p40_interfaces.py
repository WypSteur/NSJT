"""Shared semantic interfaces established before generated terrain meshing.

Identities are explicit. Proximity never merges vertices or different sheets.
Sampling requests from every incident domain are reconciled on one authority.
Original assets are read-only; only these generated construction records change.
"""
from __future__ import annotations
import copy
import hashlib
import json
import numpy as np


def contract_digest(document):
    value={k:v for k,v in document.items() if k!='contract_sha256'}
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


class CommonBoundaryGraph:
    schema='nsjt-terrain-interfaces/2'

    def __init__(self, surface_registry_sha256):
        if not isinstance(surface_registry_sha256,str) or len(surface_registry_sha256)!=64:
            raise ValueError('Hash-bound semantic surface registry required')
        int(surface_registry_sha256,16)
        self.registry_hash=surface_registry_sha256
        self.vertices={}; self.interfaces={}; self.domains={}; self._sealed=None

    def _mutable(self):
        if self._sealed is not None:
            raise ValueError('Sealed boundary graph is immutable')

    def add_vertex(self, identity, xyz, *, protected=False, fixed_height=None, source=None):
        self._mutable(); p=np.asarray(xyz,float)
        if not isinstance(identity,str) or not identity or p.shape!=(3,) or not np.isfinite(p).all():
            raise ValueError('Explicit vertex identity and finite XYZ required')
        if protected and fixed_height is False:
            raise ValueError('Protected immutable anchors require fixed heights')
        row={'id':identity,'xyz':p.tolist(),'protected':bool(protected),
             'fixed_height':bool(protected if fixed_height is None else fixed_height),'source':source}
        if identity in self.vertices and self.vertices[identity]!=row:
            raise ValueError('Conflicting common vertex authority: '+identity)
        self.vertices[identity]=row
        return identity

    def add_interface(self, identity, vertex_ids, *, branches, required=True, source=None):
        self._mutable(); ids=list(vertex_ids); branches=sorted(set(branches))
        if identity in self.interfaces or len(ids)<2 or not branches or any(i not in self.vertices for i in ids):
            raise ValueError('Unique finite interface with declared branches required')
        q=np.array([self.vertices[i]['xyz'] for i in ids])
        lengths=np.linalg.norm(np.diff(q,axis=0),axis=1)
        if np.any(lengths<=0):
            raise ValueError('Coincident interface vertices require explicit topology simplification')
        self.interfaces[identity]={'id':identity,'vertex_ids':ids,'branches':branches,
            'required':bool(required),'source':source,'requested_stations':[]}
        return identity

    def request_samples(self, identity, stations):
        self._mutable(); values=np.asarray(stations,float).reshape(-1)
        if not np.isfinite(values).all() or np.any((values<0)|(values>1)):
            raise ValueError('Finite normalized common-interface stations required')
        self.interfaces[identity]['requested_stations'].extend(values.tolist())

    def simplify_generated_chains(self, maximum_deviation_m=1e-4):
        """Remove only disposable degree-two controls on the shared graph.

        The bound is a declared generated-design approximation, not an enlarged
        source contact tolerance. Protected/fixed/source-authoritative controls
        and junction vertices are retained. No coordinate is moved or welded.
        """
        self._mutable()
        if not np.isfinite(maximum_deviation_m) or maximum_deviation_m<0:
            raise ValueError('Finite nonnegative generated design bound required')
        uses={key:0 for key in self.vertices}
        for row in self.interfaces.values():
            for key in row['vertex_ids']: uses[key]+=1
        removed=[]
        for identity,row in sorted(self.interfaces.items()):
            ids=row['vertex_ids']; keep=[ids[0]]; i=1
            original_points=np.array([self.vertices[key]['xyz'] for key in ids])
            center=original_points.mean(0)
            _,_,plane=np.linalg.svd(original_points-center,full_matrices=False)
            import shapely
            def valid_chain(candidate):
                # Conservative topology screen in a stable local chart. A
                # noninjective spatial loop is retained, never flattened.
                points=np.array([self.vertices[key]['xyz'] for key in candidate])
                projected=(points-center)@plane[:2].T
                if candidate[0]==candidate[-1]:
                    return len(set(candidate[:-1]))>=3 and shapely.Polygon(projected).is_valid and shapely.Polygon(projected).area>0
                return shapely.LineString(projected).is_simple
            original_valid=valid_chain(ids)
            while i<len(ids)-1:
                key=ids[i]; node=self.vertices[key]
                a=np.array(self.vertices[keep[-1]]['xyz']); p=np.array(node['xyz']); b=np.array(self.vertices[ids[i+1]]['xyz'])
                d=b-a; den=float(d@d); u=float((p-a)@d/den) if den else -1.
                error=float(np.linalg.norm(p-a-u*d)) if den else np.inf
                # Every previously removed point must still meet this NEW
                # segment's bound. This prevents transitive collapse drift.
                chain=[np.array(self.vertices[j]['xyz']) for j in ids[ids.index(keep[-1])+1:i+1]]
                complete=bool(den and all(0<=float((q-a)@d/den)<=1 and
                    np.linalg.norm(q-a-float((q-a)@d/den)*d)<=maximum_deviation_m for q in chain))
                candidate=keep+ids[i+1:]
                if (original_valid and valid_chain(candidate) and uses[key]==1 and not node['protected'] and not node['fixed_height'] and
                        node['source'] is None and 0<u<1 and error<=maximum_deviation_m and complete):
                    removed.append({'interface':identity,'vertex':key,'maximum_design_deviation_m':error})
                else: keep.append(key)
                i+=1
            row['vertex_ids']=keep+[ids[-1]]
        return removed

    def add_domain(self, identity, branch_id, rings, *, role='ordinary_terrain', maximum_grade=1., frame=None):
        self._mutable()
        if identity in self.domains or not rings or not branch_id or not np.isfinite(maximum_grade) or maximum_grade<=0:
            raise ValueError('Unique branch-qualified finite domain and positive grade required')
        normalized=[]
        for ring in rings:
            refs=[]
            for key,forward in ring:
                if key not in self.interfaces or branch_id not in self.interfaces[key]['branches']:
                    raise ValueError('Domain interface belongs to another height branch')
                refs.append([key,bool(forward)])
            if not refs: raise ValueError('Empty common boundary ring')
            normalized.append(refs)
        if frame is None: frame={'origin':[0.,0.,0.],'basis':np.eye(3).tolist()}
        o=np.asarray(frame['origin'],float); basis=np.asarray(frame['basis'],float)
        if o.shape!=(3,) or basis.shape!=(3,3) or not np.isfinite(np.r_[o,basis.ravel()]).all() or not np.allclose(basis@basis.T,np.eye(3),atol=1e-12,rtol=0) or np.linalg.det(basis)<0:
            raise ValueError('Right-handed orthonormal local construction frame required')
        self.domains[identity]={'id':identity,'branch_id':branch_id,'rings':normalized,'role':role,
            'maximum_grade':float(maximum_grade),'frame':copy.deepcopy(frame)}

    def seal(self):
        if self._sealed is not None: return copy.deepcopy(self._sealed)
        nodes=copy.deepcopy(self.vertices); interfaces=copy.deepcopy(self.interfaces)
        for key,row in sorted(interfaces.items()):
            ids=row['vertex_ids']; points=np.array([nodes[i]['xyz'] for i in ids])
            lengths=np.linalg.norm(np.diff(points,axis=0),axis=1); cumulative=np.r_[0.,np.cumsum(lengths)]
            stations=cumulative/cumulative[-1]; exact={float(s):identity for s,identity in zip(stations,ids)}
            requested=sorted(set(stations.tolist()+row['requested_stations']))
            sampled=[]
            for station in requested:
                if station in exact: sampled.append(exact[station]); continue
                ordinal=min(int(np.searchsorted(stations,station,side='right')-1),len(points)-2)
                fraction=(station-stations[ordinal])/(stations[ordinal+1]-stations[ordinal])
                xyz=points[ordinal]+fraction*(points[ordinal+1]-points[ordinal])
                identity='interface/'+key+'/'+float(station).hex()
                if identity in nodes:
                    raise ValueError('Generated sample identity collides with an explicit authority')
                fixed=nodes[ids[ordinal]]['fixed_height'] and nodes[ids[ordinal+1]]['fixed_height']
                nodes[identity]={'id':identity,'xyz':xyz.tolist(),'protected':False,'fixed_height':bool(fixed),
                    'source':{'interface':key,'authority_segment':[ids[ordinal],ids[ordinal+1]],'fraction':float(fraction)}}
                sampled.append(identity)
            row['sampled_vertex_ids']=sampled
        domains=copy.deepcopy(self.domains)
        for row in domains.values():
            loops=[]
            for refs in row['rings']:
                loop=[]
                for key,forward in refs:
                    ids=interfaces[key]['sampled_vertex_ids']; ids=ids if forward else ids[::-1]
                    if loop and loop[-1]!=ids[0]:
                        raise ValueError('Common boundary has unjoined explicit endpoint identities')
                    loop.extend(ids if not loop else ids[1:])
                if len(loop)<4 or loop[-1]!=loop[0]:
                    raise ValueError('Common domain boundary must be an explicitly closed ring')
                loops.append(loop)
            row['vertex_rings']=loops
        used=sorted({i for row in domains.values() for ring in row['vertex_rings'] for i in ring})
        used_interfaces={key for row in domains.values() for ring in row['rings'] for key,_ in ring}
        if used_interfaces!=set(interfaces):
            raise ValueError('Every declared common interface needs a domain disposition')
        result={'schema':self.schema,'surface_registry_sha256':self.registry_hash,
            'vertices':[nodes[i] for i in used],'interfaces':[interfaces[k] for k in sorted(interfaces)],
            'domains':[domains[k] for k in sorted(domains)],
            'identity_policy':'Explicit shared IDs and finite interface stations; no proximity or XY welding'}
        result['contract_sha256']=contract_digest(result); self._sealed=result
        return copy.deepcopy(result)

    def editable_successor(self):
        """Explicit generated successor; the original sealed contract survives."""
        result=type(self).from_contract(self.seal())
        result._sealed=None
        return result

    @classmethod
    def from_contract(cls, document):
        if document.get('schema')!=cls.schema or document.get('contract_sha256')!=contract_digest(document):
            raise ValueError('Invalid or changed semantic interface contract')
        result=cls(document['surface_registry_sha256'])
        nodes={r['id']:r for r in document['vertices']}
        if len(nodes)!=len(document['vertices']): raise ValueError('Duplicate graph vertex identity')
        anchors={key for row in document['interfaces'] for key in row['vertex_ids']}
        for key in sorted(anchors):
            row=nodes[key]
            result.add_vertex(key,row['xyz'],protected=row['protected'],fixed_height=row['fixed_height'],source=row['source'])
        for row in document['interfaces']:
            result.add_interface(row['id'],row['vertex_ids'],branches=row['branches'],required=row['required'],source=row['source'])
            result.request_samples(row['id'],row['requested_stations'])
        for row in document['domains']:
            result.add_domain(row['id'],row['branch_id'],row['rings'],role=row['role'],maximum_grade=row['maximum_grade'],frame=row['frame'])
        if result.seal()!=document:
            raise ValueError('Interface contract topology or sampled authorities changed')
        return result
