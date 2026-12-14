"""Read-only actual-boundary adapters for the common V2 terrain constructor.

Historical generated interiors provide SOFT point samples only. Their triangles
are neither emitted as a successor mesh nor used as prescribed connectivity.
Only finite reviewed original/frozen-road support protects an anchor.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np
import shapely
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import cKDTree

from nsjt_paths import PROJECT_ROOT, data_root
from p40_surfaces import SurfaceRegistry
from p40r2_scenery import SourceCache
from p40_interfaces import CommonBoundaryGraph


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def save(path,value):Path(path).write_text(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n')


def boundary_loops(triangles):
    """Extract exact indexed exterior cycles, with no projection or welding."""
    t=np.asarray(triangles,int)
    edges=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1)
    edges,count=np.unique(edges,axis=0,return_counts=True)
    if np.any(count>2):raise ValueError('Historical selection has nonmanifold edges')
    boundary=edges[count==1];adj={int(i):[]for i in np.unique(boundary)}
    for a,b in boundary:adj[int(a)].append(int(b));adj[int(b)].append(int(a))
    if any(len(row)!=2 for row in adj.values()):raise ValueError('Boundary needs explicit noncycle/junction disposition')
    remaining={tuple(map(int,e))for e in boundary};loops=[]
    while remaining:
        a,b=min(remaining);loop=[a,b];remaining.remove((a,b))
        while loop[-1]!=loop[0]:
            next_vertex=next(i for i in sorted(adj[loop[-1]])if tuple(sorted((i,loop[-1])))in remaining)
            remaining.remove(tuple(sorted((next_vertex,loop[-1]))));loop.append(next_vertex)
        loops.append(loop)
    return loops


def frame_diagnostics(vertices,loops):
    """Report chart injectivity; do not make_valid a folded physical branch."""
    selected=np.unique(np.concatenate(loops));p=vertices[selected];origin=p.mean(0)
    _,_,basis=np.linalg.svd(p-origin,full_matrices=False)
    if np.linalg.det(basis)<0:basis[-1]*=-1
    result=[]
    for name,o,b in [('world_xy',np.zeros(3),np.eye(3)),('boundary_pca',origin,basis)]:
        rows=[]
        for loop in loops:
            local=(vertices[loop]-o)@b.T;poly=shapely.Polygon(local[:,:2])
            rows.append({'vertices':len(loop)-1,'valid':bool(poly.is_valid),'area_m2':float(poly.area),
                         'chart_height_range_m':float(np.ptp(local[:,2]))})
        result.append({'id':name,'frame':{'origin':o.tolist(),'basis':b.tolist()},'loops':rows,
                       'injective_boundary':all(r['valid']and r['area_m2']>0 for r in rows)})
    return result


class SoftDesignReference:
    """Point-cloud design guide; finite support must come from the registry.

    The declared bounded nearest extension covers only query roundoff beyond a
    historical design cloud's convex hull. It is not a physical support test.
    """
    def __init__(self,points,branch_id,frame=None,maximum_extension_m=.001):
        self.branch=branch_id;self.frame=frame or{'origin':[0.,0.,0.],'basis':np.eye(3).tolist()}
        self.origin=np.asarray(self.frame['origin']);self.basis=np.asarray(self.frame['basis'])
        local=(np.asarray(points)-self.origin)@self.basis.T
        xy,inverse=np.unique(local[:,:2],axis=0,return_inverse=True)
        lo=np.full(len(xy),np.inf);hi=np.full(len(xy),-np.inf)
        np.minimum.at(lo,inverse,local[:,2]);np.maximum.at(hi,inverse,local[:,2])
        if np.any(hi-lo>1e-7):raise ValueError('Soft design point cloud has multiple heights in one declared chart')
        heights=np.bincount(inverse,weights=local[:,2])/np.bincount(inverse)
        self.points=xy;self.heights=heights;self.tree=cKDTree(xy)
        self.interpolator=LinearNDInterpolator(xy,self.heights);self.extension=maximum_extension_m

    def __call__(self,branch,world):
        if branch!=self.branch:raise ValueError('Requested another design branch')
        xy=((np.asarray(world)-self.origin)@self.basis.T)[:,:2]
        z=np.asarray(self.interpolator(xy));missing=~np.isfinite(z)
        if missing.any():
            distance,index=self.tree.query(xy[missing])
            if np.any(distance>self.extension):raise ValueError('No bounded soft design reference at this chart position')
            z[missing]=self.heights[index]
        return z


class FiniteDesignReference:
    """Historical finite generated surface used only as a soft design guide.

    Sampling its existing triangles avoids point-cloud triangulation bridging
    holes or unrelated boundaries. No historical connectivity is prescribed to
    the successor constructor. Branch ambiguity remains an error. A small,
    explicit extension is permitted only for design-query roundoff.
    """
    def __init__(self,vertices,triangles,branch_id,maximum_extension_m=1e-7):
        from p40r3_domains import BranchSoilSampler
        self.branch=branch_id;self.extension=float(maximum_extension_m)
        if not np.isfinite(self.extension) or self.extension<0:
            raise ValueError('Finite nonnegative design-extension distance required')
        v=np.asarray(vertices,float);t=np.asarray(triangles,int).copy()
        normal=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
        usable=np.linalg.norm(normal,axis=1)>1e-12
        self.unusable_soft_facet_ids=np.flatnonzero(~usable).tolist()
        if not usable.any():raise ValueError('Finite soft design guide has no sampler-qualified facets')
        t=t[usable];normal=normal[usable]
        # Design-surface orientation is not a collision/ownership assertion.
        reverse=normal[:,2]<0;t[reverse]=t[reverse][:,[0,2,1]]
        self.sampler=BranchSoilSampler(v,t,np.full(len(t),branch_id))
        self.polygons=shapely.polygons(v[t][:,:,:2])
        self.tree=shapely.STRtree(self.polygons)

    def __call__(self,branch,world):
        if branch!=self.branch:raise ValueError('Requested another design branch')
        xy=np.asarray(world,float)[:,:2];result=self.sampler.sample(xy,[branch]*len(xy))
        if result['ambiguous'].any():raise ValueError('Finite soft design reference has ambiguous height branches')
        z=result['z'].copy()
        for i in np.flatnonzero(~result['valid']):
            point=shapely.Point(xy[i])
            x,y=xy[i];extent=self.extension
            candidates=self.tree.query(shapely.box(x-extent,y-extent,x+extent,y+extent))
            heights=[]
            for candidate in candidates:
                poly=self.polygons[int(candidate)]
                if poly.distance(point)>self.extension:continue
                projected=shapely.shortest_line(point,poly).coords[-1]
                answer=self.sampler.sample([projected],[branch])
                if not answer['valid'][0] or answer['ambiguous'][0]:
                    raise ValueError('Boundary design extension missing or ambiguous')
                heights.append(float(answer['z'][0]))
            if not heights:
                raise ValueError('No bounded finite soft design reference at this chart position')
            if np.ptp(heights)>self.sampler.tolerance:
                raise ValueError('Boundary design extension has ambiguous finite heights')
            z[i]=float(np.mean(heights))
        return z


def source_registry(config):
    root=data_root();roles=[]
    for row in config['source_roles']:
        row=dict(row);reference=root/row['reference'];row['reference']=str(reference)
        row['reference_sha256']=sha(reference);roles.append(row)
    cap_path=root/config['root_cap_report'];caps=load(cap_path)['source_cap_facets']
    for consumer,ids in sorted(caps.items()):
        roles.append({'consumer':consumer,'facet_ids':ids,'branch_id':'source:foundation:'+consumer,
            'role':'foundation','reviewed':True,'basis':'Retained bounded finite foundation/cap function, not an infinite plane or soil ownership',
            'reference':str(cap_path),'reference_sha256':sha(cap_path)})
    consumers=sorted({r['consumer']for r in roles}|{'p24_akina_4456273f90279ab7030c','p24_akina_b9a70580f505e0723fb9'})
    cache=SourceCache()
    unqualified=[]
    try:
        # Some unrelated all-detail original facets are exactly degenerate.
        # They retain explicit identities/payload/provenance, never become
        # finite hard support and are not silently normalized or removed.
        from p40_surfaces import review_activation
        registry=SurfaceRegistry(activation_review=review_activation(cache.archive))
        for consumer in consumers:
            source=cache.get(consumer);q=source['triangles'];used=set()
            for row in [r for r in roles if r['consumer']==consumer]:
                ids=list(row.get('facet_ids',range(len(q))));used.update(ids)
                registry.register(consumer,q[ids],branch_id=row['branch_id'],role=row['role'],facet_ids=ids,
                    record=source['record'],evidence=row,provenance={'shape':source['shape'],'source':source.get('provenance')})
            rest=np.array(sorted(set(range(len(q)))-used),int)
            if not len(rest):continue
            edge=q[rest,1:]-q[rest,:1];area=np.linalg.norm(np.cross(edge[:,0],edge[:,1]),axis=1)
            threshold=np.finfo(float).eps*np.linalg.norm(edge,axis=2).max(1)**2*16
            invalid=rest[area<=threshold];valid=rest[area>threshold]
            if len(invalid):
                unqualified.append({'consumer':consumer,'facet_ids':invalid.tolist(),'exact_triangles':q[invalid].tolist(),
                    'source_shape':source['shape'],'disposition':'Original degenerate conservative detail retained, no finite physical support; whole source clearance requires separate disposition'})
            if len(valid):registry.register(consumer,q[valid],branch_id=consumer+':unqualified-detail',facet_ids=valid,
                record=source['record'],provenance={'shape':source['shape'],'source':source.get('provenance')})
    finally:cache.close()
    road=config['frozen_road'];path=root/road['path']
    if sha(path)!=road['sha256']:raise ValueError('Frozen physical road changed')
    with np.load(path)as a:
        q=a['vertices'][a['triangles']];half=len(a['vertices'])//2
        ids=np.flatnonzero(np.all(a['triangles']<half,axis=1))
        normal=np.cross(q[ids,1]-q[ids,0],q[ids,2]-q[ids,0]);ids=ids[normal[:,2]>0]
        registry.register('frozen_p33_physical_road',q[ids],branch_id=road['branch_id'],role='road',facet_ids=ids,
            record={'collisionType':'Visible Mesh Final','isRenderEnabled':True},
            evidence={'reviewed':True,'basis':'Immutable top half of actual physical road deck; side and bottom branches excluded',
                      'reference':str(path),'reference_sha256':sha(path)},
            provenance={'path':str(path),'sha256':sha(path)},geometry_scope='frozen_generated_road_top')
    return registry,roles,unqualified


def graph_for_case(case, vertices, loops, anchors, registry_sha):
    """Make actual boundary inputs, not an output reconstruction of old faces."""
    if case['chart_policy']!='world_xy':
        return None,{'failed_invariant':'No injective declared scalar chart for the complete finite bank boundary; shared multichart construction required',
                     'practical_consequence':'Do not collapse root141 into world-XY or one PCA heightfield'}
    polygons=[shapely.Polygon(vertices[loop,:2])for loop in loops]
    if any(not p.is_valid for p in polygons):raise ValueError('Invalid actual boundary chart')
    # Exact polygon containment identifies holes. No buffered projection grants
    # physical ownership and no microscopic ring is silently discarded.
    parents=[]
    for i,p in enumerate(polygons):
        containers=[j for j,q in enumerate(polygons)if j!=i and q.area>p.area and q.contains(p.representative_point())]
        parents.append(min(containers,key=lambda j:polygons[j].area)if containers else None)
    depth=[]
    for i in range(len(loops)):
        d=0;j=parents[i]
        while j is not None:d+=1;j=parents[j]
        depth.append(d)
    graph=CommonBoundaryGraph(registry_sha);branch=case['branch_id']
    for i in sorted(set(int(x)for loop in loops for x in loop)):
        source=anchors.get(i);graph.add_vertex(case['id']+'/boundary/'+str(i),vertices[i],protected=bool(source),
                                            source=source,fixed_height=bool(source))
    for i,loop in enumerate(loops):
        graph.add_interface(case['id']+'/ring/'+str(i),[case['id']+'/boundary/'+str(v)for v in loop],branches=[branch])
    for i in range(len(loops)):
        if depth[i]%2:continue
        holes=[j for j in range(len(loops))if parents[j]==i]
        rings=[[(case['id']+'/ring/'+str(j),True)]for j in [i]+holes]
        graph.add_domain(case['id']+'/domain/'+str(i),branch,rings,maximum_grade=case['maximum_grade'])
    return graph,{'loop_parent':parents,'loop_depth':depth,'topology_copied_from_historical_interior':False}


def build(output,config_path=None):
    config_path=Path(config_path or PROJECT_ROOT/'configs/p40_v2_regressions.json');config=load(config_path)
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    code=output/'execution_version';code.mkdir()
    inputs={str(config_path):sha(config_path)}
    for p in [Path(__file__),PROJECT_ROOT/'tools/p40_surfaces.py',PROJECT_ROOT/'tools/p40_interfaces.py',config_path]:
        shutil.copyfile(p,code/p.name);inputs[str(p)]=sha(p)
    registry,roles,unqualified=source_registry(config);contract=registry.write(output/'source_registry')
    save(output/'reviewed_source_roles.json',roles);save(output/'unqualified_original_details.json',unqualified);reports=[]
    active=[s for s in registry.surfaces.values()if s.physical_support]
    for case in config['cases']:
        path=data_root()/case['path']
        if sha(path)!=case['sha256']:raise ValueError('Historical fixture changed: '+case['id'])
        inputs[str(path)]=sha(path);folder=output/case['id'];folder.mkdir()
        with np.load(path)as a:
            v=a['vertices'];ids=np.flatnonzero(a['roles']==case['role_selector']);t=a['triangles'][ids]
            if len(t)!=case['expected_faces']:raise ValueError('Historical selection scope changed')
            loops=boundary_loops(t);boundary_vertices=np.unique(np.concatenate(loops));anchors={}
            # Use explicit surface branches separately; never highest/first hit.
            p=v[boundary_vertices]
            for branch in sorted({s.branch_id for s in active}):
                hits=registry.finite_support(p,branch_id=branch,tolerance_m=config['source_anchor_metric_tolerance_m'])
                for i,rows in zip(boundary_vertices,hits):
                    if rows:anchors.setdefault(int(i),{'kind':'finite_reviewed_immutable_support','supports':[]})['supports'].extend(rows)
            points=np.unique(np.concatenate([v[np.unique(t)],v[t].mean(1)]),axis=0)
            np.savez_compressed(folder/'soft_design_samples.npz',samples_xyz=points,
                                branch_id=np.array(case['branch_id']),physical_support=np.array(False))
            np.savez_compressed(folder/'boundary_polylines.npz',
                                **{'loop_'+str(i):v[loop]for i,loop in enumerate(loops)},
                                **{'source_vertex_ids_'+str(i):np.array(loop)for i,loop in enumerate(loops)})
            graph,topology=graph_for_case(case,v,loops,anchors,contract['contract_sha256'])
            if graph is not None:save(folder/'interface_graph.json',graph.seal())
            report={'id':case['id'],'historical_input':str(path),'historical_sha256':sha(path),
                    'selected_historical_faces':len(t),'boundary_edges':sum(len(l)-1 for l in loops),
                    'boundary_loop_vertices':[len(l)-1 for l in loops],'hard_anchor_count':len(anchors),
                    'mutable_generated_boundary_vertices':len(boundary_vertices)-len(anchors),
                    'soft_design_samples':len(points),'old_interior_connectivity_emitted_as_new_mesh':False,
                    'chart_diagnostics':frame_diagnostics(v,loops),'topology':topology,
                    'native_ready':False,'constructor_called':False,'qualification':'Input adapter only; source/clearance/export gates remain required'}
            save(folder/'anchors.json',{str(k):row for k,row in sorted(anchors.items())});save(folder/'input.json',report)
            reports.append(report)
    save(output/'receipt.json',{'schema':'nsjt-v2-actual-regression-inputs/1','cases':reports,'inputs':inputs,
        'surface_registry_sha256':contract['contract_sha256'],'source_or_frozen_road_changed':False,
        'no_interior_output_mesh':True,'native_ready':False})
    return reports


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--config',type=Path)
    args=parser.parse_args();print(json.dumps(build(args.output,args.config)))
