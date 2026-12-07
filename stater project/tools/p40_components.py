"""Finite 3D terrain components beside boundary-first scalar soil domains.

A local component retains its actual 3D topology. It is never flattened into a
heightfield, proximity-welded or promoted from bounded qualification to complete
world closure. Attachment requires explicit common identities and exact XYZ.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np
import shapely

from nsjt_paths import PROJECT_ROOT,data_root
from p40_surfaces import SurfaceRegistry,_freeze,_plain
from p40_interfaces import CommonBoundaryGraph
from p40r4_junction import segment_triangle_interval,interval_union


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def save(path,value):Path(path).write_text(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n')
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def edge_incidence(triangles):
    result={}
    for face_id,face in enumerate(np.asarray(triangles,int)):
        for a,b in zip(face,np.roll(face,-1)):
            result.setdefault(tuple(sorted((int(a),int(b)))),[]).append((face_id,int(a),int(b)))
    return result


@dataclass(frozen=True)
class FiniteComponent:
    component_id: str
    branch_id: str
    vertices: np.ndarray
    triangles: np.ndarray
    vertex_ids: tuple
    source_vertex_indices: tuple
    source_face_indices: tuple
    source_geometry_sha256: str
    local_qualification: dict
    face_attributes: dict = None

    @classmethod
    def from_selection(cls,vertices,triangles,face_ids,*,component_id,branch_id,
                       source_geometry_sha256,local_qualification,source_vertex_ids=None,face_attributes=None):
        v=np.asarray(vertices,float);t=np.asarray(triangles)
        if v.ndim!=2 or v.shape[1]!=3 or not np.isfinite(v).all() or t.ndim!=2 or t.shape[1]!=3:
            raise ValueError('Finite indexed actual component geometry required')
        if not np.issubdtype(t.dtype,np.integer) or np.any(t<0) or np.any(t>=len(v)):
            raise ValueError('Exact valid original triangle indices required')
        faces=np.asarray(face_ids)
        if faces.ndim!=1 or not len(faces) or not np.issubdtype(faces.dtype,np.integer) or np.any(faces<0) or np.any(faces>=len(t)) or len(np.unique(faces))!=len(faces):
            raise ValueError('Unique explicit selected source faces required')
        if not component_id or not branch_id or len(source_geometry_sha256)!=64:
            raise ValueError('Stable component/branch and retained geometry hash required')
        int(source_geometry_sha256,16)
        faces=np.sort(faces);used,inverse=np.unique(t[faces],return_inverse=True);compact=inverse.reshape(-1,3)
        q=v[used][compact];cross=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
        scale=np.linalg.norm(q[:,1:]-q[:,:1],axis=2).max(1)
        if np.any(np.linalg.norm(cross,axis=1)<=np.finfo(float).eps*scale*scale*16):
            raise ValueError('Selected component contains unresolved original/generated facets')
        if source_vertex_ids is None:ids=tuple(component_id+'/input-vertex/'+str(int(i))for i in used)
        else:
            if len(source_vertex_ids)!=len(v):raise ValueError('One explicit identity per source vertex required')
            ids=tuple(str(source_vertex_ids[int(i)])for i in used)
        if len(set(ids))!=len(ids)or any(not i for i in ids):raise ValueError('Unique nonempty component vertex identities required')
        vv=np.frombuffer(v[used].astype('<f8').tobytes(),dtype='<f8').reshape(-1,3)
        tt=np.frombuffer(compact.astype('<i8').tobytes(),dtype='<i8').reshape(-1,3)
        attributes={}
        for key,value in (face_attributes or{}).items():
            value=np.asarray(value)
            if value.ndim<1 or len(value)!=len(t):raise ValueError('One source attribute value per original face required')
            attributes[key]=value[faces].tolist()
        return cls(component_id,branch_id,vv,tt,ids,tuple(map(int,used)),tuple(map(int,faces)),
                   source_geometry_sha256,_freeze(dict(local_qualification)),_freeze(attributes))

    @property
    def boundary_edges(self):return np.array([e for e,rows in edge_incidence(self.triangles).items()if len(rows)==1],int).reshape(-1,2)

    def contract(self):
        incidence=edge_incidence(self.triangles)
        document={'schema':'nsjt-finite-terrain-component/2','id':self.component_id,'branch_id':self.branch_id,
            'representation':'finite_3d_triangle_component','scalar_heightfield_required':False,
            'source_geometry_sha256':self.source_geometry_sha256,'source_face_indices':list(self.source_face_indices),
            'source_vertex_indices':list(self.source_vertex_indices),'vertex_ids':list(self.vertex_ids),
            'geometry_sha256':hashlib.sha256(self.vertices.astype('<f8').tobytes()+self.triangles.astype('<i8').tobytes()).hexdigest(),
            'vertices':len(self.vertices),'triangles':len(self.triangles),'boundary_edges':len(self.boundary_edges),
            'nonmanifold_edges':[list(e)for e,rows in incidence.items()if len(rows)>2],
            'local_qualification':_plain(self.local_qualification),'whole_boundary_qualified':False,
            'face_attributes':_plain(self.face_attributes or{}),
            'native_ready':False,'qualification_policy':'Bounded retained evidence is not complete-world or new-interface acceptance'}
        document['contract_sha256']=digest(document)
        return document


def hybrid_interface_contract(component,graph_contract):
    """Companion links finite topology to the same semantic interface authority.

    No fake scalar domain is inserted for folded banks. Matching interface
    identities must carry exactly the finite component's actual world XYZ.
    """
    graph=CommonBoundaryGraph.from_contract(graph_contract).seal()
    nodes={r['id']:r for r in graph['vertices']};lookup={key:i for i,key in enumerate(component.vertex_ids)}
    links=[];boundary={tuple(sorted((component.vertex_ids[a],component.vertex_ids[b])))for a,b in component.boundary_edges}
    for interface in graph['interfaces']:
        ids=interface['sampled_vertex_ids'];found=[key in lookup for key in ids]
        # A regional edge can start at a shared component junction and leave
        # into ordinary terrain. That is not a finite-component interface.
        if any(found) and not all(found):continue
        if not all(found):continue
        if any(tuple(sorted((a,b)))not in boundary for a,b in zip(ids[:-1],ids[1:])):
            raise ValueError('Common graph chain is not an actual external component boundary')
        for key in ids:
            if not np.array_equal(component.vertices[lookup[key]],nodes[key]['xyz']):
                raise ValueError('Finite component and common graph disagree on exact XYZ')
        links.append({'interface_id':interface['id'],'vertex_ids':ids})
    document={'schema':'nsjt-hybrid-terrain-interfaces/2','component_contract_sha256':component.contract()['contract_sha256'],
        'common_graph_sha256':graph['contract_sha256'],'surface_registry_sha256':graph['surface_registry_sha256'],
        'finite_component_id':component.component_id,'branch_id':component.branch_id,'shared_interfaces':links,
        'component_boundary_edges':[[component.vertex_ids[a],component.vertex_ids[b]]for a,b in component.boundary_edges],
        'domain_representation':'finite_3d_component; exclude from scalar chart construction',
        'scalar_grade_limit_applicable':False,
        'remaining_boundary_disposition_required':True,'native_ready':False}
    document['contract_sha256']=digest(document)
    return document


def add_component_domains(graph,component):
    """Register fixed finite 3D boundary cycles without any XY construction.

    ``rocky_boundary`` is a typed 3D domain, not an ordinary soil heightfield.
    Its graph grade field is unused: actual topology lives in the hash-bound
    finite component companion. The scalar constructor must not process it.
    """
    incidence=edge_incidence(component.triangles)
    if any(len(rows)>2 for rows in incidence.values()):raise ValueError('Nonmanifold finite component cannot define common boundary cycles')
    boundary=component.boundary_edges;adj={int(i):[]for i in np.unique(boundary)}
    for a,b in boundary:adj[int(a)].append(int(b));adj[int(b)].append(int(a))
    if not adj or any(len(row)!=2 for row in adj.values()):
        raise ValueError('Finite component boundary is not a degree-two cycle graph; explicit junction disposition required')
    remaining={tuple(map(int,edge))for edge in boundary};cycles=[]
    while remaining:
        a,b=min(remaining);cycle=[a,b];remaining.remove((a,b))
        while cycle[-1]!=cycle[0]:
            choices=[i for i in sorted(adj[cycle[-1]])if tuple(sorted((i,cycle[-1])))in remaining]
            if not choices:raise ValueError('Finite component boundary has an unsupported open chain')
            nxt=choices[0];remaining.remove(tuple(sorted((nxt,cycle[-1]))));cycle.append(nxt)
        if len(cycle)<4:raise ValueError('Finite boundary cycle has fewer than three distinct vertices')
        cycles.append(cycle)
    for i in sorted(adj):
        key=component.vertex_ids[i];p=component.vertices[i]
        if key in graph.vertices:
            existing=graph.vertices[key]
            if not np.array_equal(existing['xyz'],p)or not existing['fixed_height']:
                raise ValueError('Existing common vertex lacks exact fixed finite-component authority')
            continue
        graph.add_vertex(key,p,protected=False,fixed_height=True,source={
            'kind':'retained_generated_finite_component','component_id':component.component_id,
            'component_contract_sha256':component.contract()['contract_sha256'],
            'source_vertex_index':component.source_vertex_indices[i],
            'original_stage_anchor':False})
    rings=[]
    for ordinal,cycle in enumerate(cycles):
        identity=component.component_id+'/finite-boundary/'+str(ordinal)
        graph.add_interface(identity,[component.vertex_ids[i]for i in cycle],branches=[component.branch_id],
            source={'kind':'exact_finite_3d_component_cycle','component_id':component.component_id})
        rings.append([(identity,True)])
    identity=component.component_id+'/finite-domain'
    graph.add_domain(identity,component.branch_id,rings,role='rocky_boundary',maximum_grade=1.)
    return [identity]


def component_boundary_graph(surface_registry_sha256,component):
    """Companion-only 3D common graph; never requires planar ring validity."""
    graph=CommonBoundaryGraph(surface_registry_sha256)
    add_component_domains(graph,component)
    return graph


def orient_component_to_interfaces(component,regional,bindings,*,reference_normal=None):
    """Reconcile only generated winding, preserving every XYZ and face payload.

    Orientability is solved on actual component adjacency. Each connected
    component then receives at most one global reversal to match exact retained
    boundary directions. Conflicting retained demands reject instead of moving,
    deleting or independently flipping neighboring source/retained geometry.
    """
    v,t,ids=_regional(regional);lookup={key:i for i,key in enumerate(ids)}
    own={key:i for i,key in enumerate(component.vertex_ids)}
    for key,target in bindings.items():
        if key not in own or target not in lookup or not np.array_equal(component.vertices[own[key]],v[lookup[target]]):
            raise ValueError('Winding reconciliation requires exact explicit common XYZ')
    incidence=edge_incidence(component.triangles);adj=[[]for _ in component.triangles]
    for edge,rows in incidence.items():
        if len(rows)>2:raise ValueError('Nonmanifold component cannot receive an orientable winding')
        if len(rows)==2:
            (f,a,b),(g,c,d)=rows;relation=int(a==c and b==d)
            adj[f].append((g,relation));adj[g].append((f,relation))
    states=np.full(len(component.triangles),-1,int);groups=[]
    for root in range(len(states)):
        if states[root]>=0:continue
        states[root]=0;queue=[root];group=[]
        while queue:
            face=queue.pop();group.append(face)
            for other,relation in adj[face]:
                desired=states[face]^relation
                if states[other]>=0 and states[other]!=desired:
                    raise ValueError('Component is not consistently orientable')
                if states[other]<0:states[other]=desired;queue.append(other)
        groups.append(sorted(group))
    # Scope the retained edge query to bound component vertices.
    mark=np.zeros(len(v),bool)
    if bindings:mark[[lookup[target]for target in bindings.values()]]=True
    re={}
    for face_id in np.flatnonzero(np.any(mark[t],axis=1)):
        for a,b in zip(t[face_id],np.roll(t[face_id],-1)):
            re.setdefault(tuple(sorted((int(a),int(b)))),[]).append((int(a),int(b)))
    required={};conflicts=[]
    for edge,rows in incidence.items():
        if len(rows)!=1:continue
        face,a,b=rows[0];ka,kb=component.vertex_ids[a],component.vertex_ids[b]
        if ka not in bindings or kb not in bindings:continue
        aa,bb=lookup[bindings[ka]],lookup[bindings[kb]];neighbors=re.get(tuple(sorted((aa,bb))),[])
        if len(neighbors)>1:raise ValueError('Retained interface is already nonmanifold')
        if len(neighbors)==1:
            ra,rb=neighbors[0];required.setdefault(face,[]).append(int(aa==ra and bb==rb))
    normal=None if reference_normal is None else np.asarray(reference_normal,float)
    if normal is not None and(normal.shape!=(3,)or not np.isfinite(normal).all()or np.linalg.norm(normal)==0):
        raise ValueError('Finite nonzero optional generated orientation reference required')
    flipped=states.copy()
    for group in groups:
        demands={int(want^states[face])for face in group for want in required.get(face,[])}
        if len(demands)>1:
            conflicts.append({'component_faces':group,'retained_orientation_demands':[0,1]});continue
        if demands:reverse=next(iter(demands))
        elif normal is not None:
            q=component.vertices[component.triangles[group]]
            n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n[states[group]==1]*=-1
            reverse=int(float(n.sum(0)@normal)<0)
        else:reverse=0
        flipped[group]^=reverse
    if conflicts:
        return None,{'schema':'nsjt-component-winding/2','orientation_qualified':False,
            'failed_invariant':'Connected generated component receives incompatible retained winding demands',
            'conflicts':conflicts,'geometry_coordinates_changed':False,'native_ready':False}
    tt=component.triangles.copy();mask=flipped.astype(bool);tt[mask]=tt[mask][:,[0,2,1]]
    qualification=_plain(component.local_qualification)
    qualification['generated_winding_reconciliation']={'input_component_sha256':component.contract()['contract_sha256'],
        'flipped_face_indices':np.flatnonzero(mask).tolist(),'native_effect':'Unknown until new native validation'}
    result=FiniteComponent(component.component_id,component.branch_id,component.vertices,
        np.frombuffer(tt.astype('<i8').tobytes(),dtype='<i8').reshape(-1,3),component.vertex_ids,
        component.source_vertex_indices,component.source_face_indices,component.source_geometry_sha256,
        _freeze(qualification),component.face_attributes)
    return result,{'schema':'nsjt-component-winding/2','orientation_qualified':True,
        'flipped_faces':int(mask.sum()),'geometry_coordinates_changed':False,'face_attributes_changed':False,
        'topology_changed':False,'native_ready':False}


def _regional(regional):
    v=np.asarray(regional['vertices'],float);t=np.asarray(regional['triangles'])
    ids=tuple(map(str,regional['vertex_ids']))
    if v.ndim!=2 or v.shape[1]!=3 or not np.isfinite(v).all()or t.ndim!=2 or t.shape[1]!=3 or not np.issubdtype(t.dtype,np.integer)or np.any(t<0)or np.any(t>=len(v)):
        raise ValueError('Finite indexed regional geometry required')
    if len(ids)!=len(v)or len(set(ids))!=len(ids):raise ValueError('Unique explicit regional vertex identities required')
    return v,t,ids


def qualify_boundary(component,regional,*,bindings=None,registry=None,source_surface_ids=(),tolerance_m=1e-7):
    """Independent exact-ID topology plus actual finite 3D physical contacts."""
    v,t,ids=_regional(regional);bindings=dict(bindings or{});lookup={key:i for i,key in enumerate(ids)}
    if not np.isfinite(tolerance_m)or tolerance_m<=0:raise ValueError('Declared positive finite contact tolerance required')
    own={key:i for i,key in enumerate(component.vertex_ids)}
    for key,target in bindings.items():
        if key not in own or target not in lookup:raise ValueError('Binding references absent explicit common vertex')
        if not np.array_equal(component.vertices[own[key]],v[lookup[target]]):raise ValueError('Exact shared XYZ required; no snapping or tolerance welding')
    # Only faces touching explicitly bound boundary vertices can share these
    # interfaces. Keep the whole-region test finite without a world edge table.
    bound_vertices={lookup[target]for target in bindings.values()}
    mask=np.zeros(len(v),bool)
    if bound_vertices:mask[list(bound_vertices)]=True
    candidate_faces=np.flatnonzero(np.any(mask[t],axis=1))
    regional_edges={}
    for face_id in candidate_faces:
        face=t[int(face_id)]
        for a,b in zip(face,np.roll(face,-1)):
            regional_edges.setdefault(tuple(sorted((int(a),int(b)))),[]).append((int(face_id),int(a),int(b)))
    component_edges=edge_incidence(component.triangles)
    source=[]
    if source_surface_ids and registry is None:raise ValueError('Finite source references require their semantic registry')
    for key in source_surface_ids:
        s=registry.surfaces[key]
        if not s.physical_support:raise ValueError('Source boundary support must have reviewed physical function')
        q=s.triangles;polys=shapely.box(q[:,:,0].min(1),q[:,:,1].min(1),q[:,:,0].max(1),q[:,:,1].max(1))
        source.append((s,shapely.STRtree(polys)))
    rows=[]
    for edge in component.boundary_edges:
        a,b=map(int,edge);keys=[component.vertex_ids[a],component.vertex_ids[b]];q=component.vertices[[a,b]]
        targets=[bindings.get(key)for key in keys];neighbors=[];source_intervals=[]
        if all(target is not None for target in targets):
            ra,rb=(lookup[target]for target in targets);neighbors=regional_edges.get(tuple(sorted((ra,rb))),[])
        exact=False;wrong_orientation=False
        if len(neighbors)==1:
            _,ca,cb=component_edges[tuple(sorted((a,b)))][0];_,ra,rb=neighbors[0]
            exact=(bindings.get(component.vertex_ids[ca])==ids[rb]and bindings.get(component.vertex_ids[cb])==ids[ra])
            wrong_orientation=not exact
        for surface,tree in source:
            for ti in tree.query(shapely.box(*q[:,:2].min(0),*q[:,:2].max(0))):
                interval=segment_triangle_interval(q,surface.triangles[int(ti)],tolerance_m)
                if interval:source_intervals.append({'interval':list(interval),'surface_id':surface.surface_id,'source_facet_id':surface.facet_ids[int(ti)]})
        coverage=interval_union([r['interval']for r in source_intervals])
        status=('Exact shared 3D regional edge'if exact else'Nonmanifold regional attachment'if len(neighbors)>1 else
                'Shared edge orientation conflict'if wrong_orientation else'Finite reviewed source contact'if coverage==[[0.,1.]]else'Unresolved finite boundary')
        rows.append({'vertex_ids':keys,'xyz_m':q.tolist(),'length_m':float(np.linalg.norm(q[1]-q[0])),
                     'status':status,'regional_neighbor_count':len(neighbors),'source_contact_coverage':coverage,'source_contacts':source_intervals})
    unsupported=[r for r in rows if r['status']not in ('Exact shared 3D regional edge','Finite reviewed source contact')]
    return {'schema':'nsjt-finite-component-boundary-qualification/2','component_id':component.component_id,
        'component_contract_sha256':component.contract()['contract_sha256'],'rows':rows,
        'boundary_edges':len(rows),'unresolved_edges':len(unsupported),
        'unresolved_length_m':sum(r['length_m']for r in unsupported),'complete_finite_boundary_qualified':not unsupported,
        'status_counts':{s:sum(r['status']==s for r in rows)for s in sorted({r['status']for r in rows})},
        'scope':'Exact topology and finite source boundary contact only; source/vehicle/Forest clearance, visual and export gates separate',
        'native_ready':False}


def attach_component(regional,component,bindings,*,registry=None,source_surface_ids=()):
    """Attach to a released regional mesh through explicit exact common IDs.

    Caller must remove the superseded generated domain first. No automatic
    face deletion, prefix overwrite, coordinate movement or proximity merge.
    """
    v,t,ids=_regional(regional)
    proof=qualify_boundary(component,regional,bindings=bindings,registry=registry,source_surface_ids=source_surface_ids)
    lookup={key:i for i,key in enumerate(ids)};vertices=list(v);identities=list(ids);mapping=[]
    for key,p in zip(component.vertex_ids,component.vertices):
        if key in bindings:mapping.append(lookup[bindings[key]]);continue
        if key in lookup:raise ValueError('Existing common identity needs an explicit attachment binding')
        mapping.append(len(vertices));vertices.append(p);identities.append(key)
    appended=np.asarray(mapping,int)[component.triangles]
    mark=np.zeros(len(v),bool);old_nodes=np.asarray(mapping,int)
    old_nodes=old_nodes[old_nodes<len(v)]
    mark[old_nodes]=True
    touching=np.sum(mark[t],axis=1)
    canonical={tuple(sorted(map(int,f)))for f in t[touching==3]}
    if any(tuple(sorted(map(int,f)))in canonical for f in appended):
        raise ValueError('Component duplicates a retained regional face; release its domain before attachment')
    # Incremental exact topology check: only edges introduced/used by the new
    # component can gain incidence. Unrelated world edges need no rebuilt table.
    incidence=edge_incidence(appended);old_count={}
    for face in t[touching>=2]:
        for a,b in zip(face,np.roll(face,-1)):
            edge=tuple(sorted((int(a),int(b))))
            if edge in incidence:old_count[edge]=old_count.get(edge,0)+1
    bad=[edge for edge,rows in incidence.items()if len(rows)+old_count.get(edge,0)>2]
    if bad:raise ValueError('Attachment creates a nonmanifold shared edge')
    result={'vertices':np.asarray(vertices,float),'triangles':np.concatenate([t,appended]),'vertex_ids':np.array(identities),
            'branch_ids':np.r_[np.asarray(regional.get('branch_ids',['regional']*len(t))),np.full(len(appended),component.branch_id)]}
    proof['retained_vertices_exact']=np.array_equal(result['vertices'][:len(v)],v)
    proof['retained_faces_exact']=np.array_equal(result['triangles'][:len(t)],t)
    return result,proof


def finite_cap_check(component,registry,cap_surface_ids,*,tolerance_m=1e-7,cap_face_assignments=None):
    """Finite convex clipping of actual 3D faces against reviewed upper caps.

    A cap only applies inside its actual triangular XY footprint. Vertical cap
    facets are reported, not extrapolated into scalar height authorities.
    """
    if not np.isfinite(tolerance_m)or tolerance_m<=0:raise ValueError('Finite cap residual tolerance required')
    q=component.vertices[component.triangles];boxes=shapely.box(q[:,:,0].min(1),q[:,:,1].min(1),q[:,:,0].max(1),q[:,:,1].max(1));tree=shapely.STRtree(boxes)
    violations=[];vertical=[];checks=0;maximum=-np.inf
    for key in cap_surface_ids:
        source=registry.surfaces[key]
        if not source.physical_support or source.role!='foundation':raise ValueError('Explicit reviewed finite foundation cap required')
        for ti,cap in enumerate(source.triangles):
            local=cap-cap[0];normal=np.cross(local[1],local[2]);length=np.linalg.norm(normal)
            if abs(normal[2])<=64*np.finfo(float).eps*length:
                vertical.append({'surface_id':key,'source_facet_id':source.facet_ids[ti]});continue
            sign=1 if normal[2]>0 else-1
            allowed=None if cap_face_assignments is None else set(cap_face_assignments.get(key,()))
            if allowed is not None and any(not isinstance(i,(int,np.integer))or i<0 or i>=len(q)for i in allowed):
                raise ValueError('Explicit finite component face references required for cap assignment')
            for face_id in tree.query(shapely.box(*cap[:,:2].min(0),*cap[:,:2].max(0))):
                if allowed is not None and int(face_id)not in allowed:continue
                polygon=[p-cap[0]for p in q[int(face_id)]]
                for a,b in zip(local,np.roll(local,-1,axis=0)):
                    edge=b[:2]-a[:2]
                    def side(p):return sign*(edge[0]*(p[1]-a[1])-edge[1]*(p[0]-a[0]))
                    clipped=[]
                    for p,r in zip(polygon,polygon[1:]+polygon[:1]):
                        dp,dr=side(p),side(r)
                        if dp>=0:clipped.append(p)
                        if(dp<0 and dr>0)or(dp>0 and dr<0):clipped.append(p+(r-p)*(dp/(dp-dr)))
                    polygon=clipped
                    if not polygon:break
                if not polygon:continue
                p=np.asarray(polygon);cap_z=-(p[:,:2]@normal[:2])/normal[2]
                residual=float(np.max(p[:,2]-cap_z));checks+=1;maximum=max(maximum,residual)
                if residual>tolerance_m:violations.append({'component_face':int(face_id),'surface_id':key,'source_facet_id':source.facet_ids[ti],'maximum_above_cap_m':residual})
    return {'schema':'nsjt-finite-component-cap-check/2','finite_overlap_checks':checks,'maximum_above_cap_m':None if not np.isfinite(maximum)else maximum,
            'violations':violations,'vertical_source_facets_require_3d_policy':vertical,
            'finite_caps_passed':not violations,'cap_assignment_scope':
                'Explicit component-face cap assignments'if cap_face_assignments is not None else'Unscoped all-component upper-cap stress; not retained soil-only cap acceptance',
            'whole_source_clearance_qualified':False,'native_ready':False}


def actual_examples(output):
    """Bounded regression evidence; this creates no regional/full-world build."""
    root=data_root();output=Path(output);output.mkdir(parents=True,exist_ok=False)
    execution=output/'execution_version';execution.mkdir()
    for p in [Path(__file__),PROJECT_ROOT/'tools/p40_surfaces.py',PROJECT_ROOT/'tools/p40_interfaces.py']:
        shutil.copyfile(p,execution/p.name)
    registry_path=root/'p40_v2/fixture_inputs02/source_registry';registry=SurfaceRegistry.read(registry_path)
    support_ids=[key for key,s in registry.surfaces.items()if s.physical_support]
    cap_ids=[key for key,s in registry.surfaces.items()if s.role=='foundation'and s.physical_support]
    cases=[('crossing02',root/'p40r5/adaptive12/geometry.npz',[5,6],root/'p40r5/adaptive12/report.json'),
           ('root141',root/'p40r7/joint07/geometry.npz',[7],root/'p40r7/joint07/report.json')]
    reports=[]
    for name,path,roles,report_path in cases:
        folder=output/name;folder.mkdir();local=load(report_path)
        with np.load(path)as a:
            selected=np.flatnonzero(np.isin(a['roles'],roles));source_ids=np.array(['retained-artifact/'+name+'/vertex/'+str(i)for i in range(len(a['vertices']))])
            component=FiniteComponent.from_selection(a['vertices'],a['triangles'],selected,component_id=name,
                branch_id='generated:'+name+':finite-component',source_geometry_sha256=sha(path),
                local_qualification={'retained_report':str(report_path),'sha256':sha(report_path),
                    'bounded_qualified':local.get('qualified',local.get('candidate_passed',local.get('status')=='Passed bounded constrained construction')),
                    'scope':'Retained bounded component evidence only; external interfaces independently inspected'},source_vertex_ids=source_ids,
                face_attributes={key:a[key]for key in ('owners','roles','collision_enabled')if key in a.files})
            rest=np.flatnonzero(~np.isin(np.arange(len(a['triangles'])),selected));used=np.unique(a['triangles'][rest]);remap=np.full(len(a['vertices']),-1,int);remap[used]=np.arange(len(used))
            regional={'vertices':a['vertices'][used],'triangles':remap[a['triangles'][rest]],'vertex_ids':source_ids[used]}
            shared=set(regional['vertex_ids']);bindings={key:key for key in component.vertex_ids if key in shared}
            proof=qualify_boundary(component,regional,bindings=bindings,registry=registry,source_surface_ids=support_ids)
            oriented,winding=orient_component_to_interfaces(component,regional,bindings,reference_normal=[0.,0.,1.])
            save(folder/'generated_winding_qualification.json',winding)
            save(folder/'component.json',component.contract());save(folder/'boundary_qualification.json',proof)
            np.savez_compressed(folder/'component_geometry.npz',vertices=component.vertices,triangles=component.triangles,
                                vertex_ids=np.array(component.vertex_ids),source_vertex_indices=np.array(component.source_vertex_indices),source_face_indices=np.array(component.source_face_indices))
            cap=finite_cap_check(component,registry,cap_ids)if name=='root141'else{'scope':'No root foundation cap assigned to crossing02'}
            save(folder/'finite_cap_qualification.json',cap)
            if name=='root141':
                base=root/'p40r3/source_collision_owner01/geometry.npz'
                with np.load(base)as old:
                    before=old['vertices'];after=a['vertices'][:len(before)];changed=np.flatnonzero(np.any(before!=after,axis=1))
                    np.savez_compressed(folder/'coupled_generated_prefix_changes.npz',vertex_indices=changed,before=before[changed],after=after[changed])
                    save(folder/'coupled_dependency.json',{'reference_sha256':sha(base),'changed_generated_vertices':len(changed),
                        'maximum_displacement_m':float(np.linalg.norm(after[changed]-before[changed],axis=1).max(initial=0)),
                        'auto_applied':False,'scope':'Retained local fit dependencies; regional replacement must jointly satisfy caps/root function, not blindly copy this prefix'})
            reports.append({'id':name,'faces':len(component.triangles),'boundary':proof['status_counts'],
                            'unresolved_edges':proof['unresolved_edges'],'unresolved_length_m':proof['unresolved_length_m'],
                            'all_rim_unscoped_cap_stress_passed':cap.get('finite_caps_passed'),
                            'generated_winding_qualified':winding['orientation_qualified'],
                            'whole_closure_qualified':False,'native_ready':False})
    # Actual retained artifact lineage is established before index reuse. The
    # same integer can name unrelated NEW vertices in sibling descendants.
    ancestor=root/'p40r3/coverage_composition03/geometry.npz';owner=root/'p40r3/source_collision_owner01/geometry.npz'
    with np.load(ancestor)as parent,np.load(owner)as base,np.load(cases[0][1])as adaptive,np.load(cases[1][1])as joint:
        n=len(parent['vertices']);count=min(len(base['vertices']),len(adaptive['vertices']))
        collision=np.arange(n,count)[np.any(base['vertices'][n:count]!=adaptive['vertices'][n:count],axis=1)]
        changed=np.flatnonzero(np.any(joint['vertices'][:len(base['vertices'])]!=base['vertices'],axis=1))
        selected=np.flatnonzero(np.isin(adaptive['roles'],cases[0][2]));touch=np.intersect1d(changed,np.unique(adaptive['triangles'][selected]))
        save(output/'retained_lineage.json',{'schema':'nsjt-finite-component-lineage/2',
            'ancestor':str(ancestor),'ancestor_sha256':sha(ancestor),'ancestor_vertices':n,
            'adaptive_retains_exact_ancestor_prefix':bool(np.array_equal(adaptive['vertices'][:n],parent['vertices'])),
            'source_owner_extension_vertices':len(base['vertices'])-n,
            'numeric_indices_with_different_descendant_meanings':collision.tolist(),
            'joint_changed_base_vertices':len(changed),'joint_changed_indices_used_by_actual_adaptive_new_faces':touch.tolist(),
            'interpretation':'Numeric index alias is not common vertex identity. Branch-qualify new descendant vertices; do not deform unrelated component geometry.',
            'source_or_generated_vertex_modified_by_this_check':False})
    save(output/'receipt.json',{'schema':'nsjt-v2-hybrid-components/2','cases':reports,'source_registry_sha256':registry.contract()['contract_sha256'],
        'original_or_road_changed':False,'full_zip_created':False,'native_ready':False,
        'unqualified_source_details_retained_separately':str(root/'p40_v2/fixture_inputs02/unqualified_original_details.json'),
        'unqualified_source_details_sha256':sha(root/'p40_v2/fixture_inputs02/unqualified_original_details.json')})
    return reports


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    print(json.dumps(actual_examples(args.output)))
