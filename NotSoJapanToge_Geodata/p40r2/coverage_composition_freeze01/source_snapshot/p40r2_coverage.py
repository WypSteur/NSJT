"""Bounded additions for actual P4.0R driver-view missing-land witnesses.

Uses retained design geography and actual serialized predecessor seam edges.
It is a generated-only ownership component, not a separately ready world.
"""
from pathlib import Path
import argparse,json,math
import numpy as np
import shapely
from shapely.geometry import Polygon,LineString,Point,box,shape,mapping
from p40r_visibility import load,sha,jb,reconstructed_field,verified_context
from p40r_terrain import split_edges,SegmentConstraints

DEFAULT={'schema':'nsjt-p40r2-coverage-config/1','maximum_edge_m':96.,'outer_boundary_spacing_m':32.,
 'error_m':2.,'maximum_passes':10,'maximum_triangles':30000,'seam_blend_m':32.,'xy_tolerance_m':1e-7,
 'numerical_component_maximum_area_m2':1e-4,'numerical_component_maximum_mean_width_m':2e-7,'available_reference_cell_m':32.}

def boundary_segments(vertices,triangles):
    edges=np.sort(np.r_[triangles[:,[0,1]],triangles[:,[1,2]],triangles[:,[2,0]]],axis=1)
    unique,count=np.unique(edges,axis=0,return_counts=True)
    if np.any(count>2):raise ValueError('Nonmanifold predecessor mesh')
    return vertices[unique[count==1]]

def clipped_authority(segments,boundary,tolerance=1e-7):
    """New cell corners may split an old edge; Z remains exact old edge linear Z."""
    result=[]
    for segment in segments:
        g=LineString(segment[:,:2]).intersection(boundary)
        for part in (list(g.geoms)if hasattr(g,'geoms')else[g]):
            if part.geom_type!='LineString'or part.length<=tolerance:continue
            xy=np.asarray(part.coords)[[0,-1]];d=segment[1]-segment[0];u=(xy-segment[0,:2])@d[:2]/(d[:2]@d[:2])
            xyz=segment[0]+u[:,None]*d;xyz[:,:2]=xy;result.append(xyz)
    return np.asarray(result,float).reshape(-1,2,3)

def actual_footprint(segments,nominal_domain):
    # Polygonize the real serialized free edges; nominal GeoJSON differs by
    # tiny predecessor welding errors and cannot define an exact new seam.
    parts=shapely.polygonize(shapely.linestrings(segments[:,:,:2]))
    selected=[p for p in parts.geoms if nominal_domain.covers(p.representative_point())]
    if not selected:raise ValueError('Predecessor actual boundary could not be polygonized')
    return shapely.union_all(selected)

def dispose_numerical_components(domain,config):
    retained=[];rejected=[]
    for p in (list(domain.geoms)if hasattr(domain,'geoms')else[domain]):
        mean_width=2*p.area/p.length if p.length else 0.
        if p.area<=config['numerical_component_maximum_area_m2'] and mean_width<=config['numerical_component_maximum_mean_width_m']:
            rejected.append({'area_m2':p.area,'twice_area_over_perimeter_m':mean_width,'bounds_xy':p.bounds,'geometry':mapping(p),
                'disposition':'Submicrometre nominal/serialized clipping component; not a meaningful coverage cell, retained as measured numerical evidence'})
        else:retained.append(p)
    return shapely.union_all(retained),rejected

def reference_supported_domain(domain,expected,step):
    """Finite conservative data-support screen; no new geography or nodata fill."""
    x0,y0,x1,y1=domain.bounds;cells=[];probes=[]
    for ix in range(math.floor(x0/step),math.ceil(x1/step)):
        for iy in range(math.floor(y0/step),math.ceil(y1/step)):
            cell=box(ix*step,iy*step,(ix+1)*step,(iy+1)*step)
            if not cell.intersects(domain):continue
            cells.append(cell);probes.extend((ix*step+u*step,iy*step+v*step)for u in(0,.5,1)for v in(0,.5,1))
    finite=np.isfinite(expected(np.asarray(probes))['z']).reshape(-1,9).all(1)
    supported=shapely.union_all([g for g,keep in zip(cells,finite)if keep]);rejected=[g for g,keep in zip(cells,finite)if not keep]
    return domain.intersection(supported),{'sampled_cell_m':step,'sampled_points_per_cell':9,'rejected_cells':len(rejected),
        'rejected_intersection_area_m2':shapely.union_all(rejected).intersection(domain).area,
        'policy':'Clip only unavailable outer cell margins; every mandatory uncovered witness must remain. Actual adaptive queries still reject unexpected nodata; no extrapolation or new download.'}

def densified_ring(ring,authority,spacing,tolerance):
    old=np.asarray(ring.coords)[:,:2];result=[];anchors=authority.reshape(-1,3)[:,:2]
    for a,b in zip(old[:-1],old[1:]):
        d=b-a;length=np.linalg.norm(d);parameters=[0.,1.]
        if length<=tolerance:continue
        if len(anchors):
            u=(anchors-a)@d/(length*length);foot=a+u[:,None]*d
            parameters.extend(u[(u>0)&(u<1)&(np.linalg.norm(foot-anchors,axis=1)<tolerance)].tolist())
        # Additional lattice points only on exterior edges, not inherited seams.
        midpoint=(a+b)*.5
        on_seam=len(authority)and min(LineString(s[:,:2]).distance(Point(midpoint))for s in authority)<tolerance
        if not on_seam:parameters.extend(np.linspace(0,1,max(1,math.ceil(length/spacing))+1).tolist())
        for u in sorted(set(parameters))[:-1]:
            p=a+u*d
            if len(anchors):
                dist=np.linalg.norm(anchors-p,axis=1);j=int(dist.argmin())
                if dist[j]<min(tolerance,1e-10):p=anchors[j].copy()
            if not result or np.linalg.norm(p-result[-1])>1e-9:result.append(p)
    if len(result)>1 and np.linalg.norm(result[-1]-result[0])<1e-9:result.pop()
    return result

def triangulate_domain(domain,authority,config):
    vertices=[];faces=[];lookup={}
    polygons=list(domain.geoms)if hasattr(domain,'geoms')else[domain]
    for polygon in polygons:
        if polygon.geom_type!='Polygon':continue
        outer=densified_ring(polygon.exterior,authority,config['outer_boundary_spacing_m'],config['xy_tolerance_m'])
        holes=[densified_ring(r,authority,config['outer_boundary_spacing_m'],config['xy_tolerance_m'])for r in polygon.interiors]
        dense=Polygon(outer,holes)
        if not dense.is_valid:raise ValueError('Invalid exact-boundary coverage polygon')
        for triangle in shapely.constrained_delaunay_triangles(dense).geoms:
            xy=np.asarray(triangle.exterior.coords)[:3,:2];ab=xy[1]-xy[0];ac=xy[2]-xy[0];signed=ab[0]*ac[1]-ab[1]*ac[0]
            if abs(signed)<1e-12:continue
            if signed<0:xy=xy[::-1]
            ids=[]
            for p in xy:
                key=tuple(p)
                if key not in lookup:lookup[key]=len(vertices);vertices.append(p)
                ids.append(lookup[key])
            faces.append(ids)
    return np.asarray(vertices,float),np.asarray(faces,int)

class PatchField:
    def __init__(self,expected,authority,blend=32.):
        if not len(authority):raise ValueError('Disconnected coverage additions need an explicit separate landscape policy')
        self.expected=expected;self.authority=SegmentConstraints(authority);self.blend=blend
    def __call__(self,xy):
        xy=np.asarray(xy,float);raw=self.expected(xy)['z'];distance,z,ids=self.authority.nearest(xy)
        s=self.authority.segments[ids];d=s[:,1]-s[:,0];u=np.clip(np.sum((xy-s[:,0,:2])*d[:,:2],axis=1)/np.sum(d[:,:2]**2,axis=1),0,1);foot=s[:,0]+u[:,None]*d
        ref=self.expected(foot[:,:2])['z'];w=np.maximum(0,1-distance/self.blend);w=w*w*(3-2*w)
        result=raw+(z-ref)*w
        result[distance<1e-8]=z[distance<1e-8]
        if not np.isfinite(result).all():raise ValueError('Demonstrated new geographic coverage gap; no extrapolation/zero fill')
        return result

def refine_patch(xy,faces,field,authority,config):
    owners=np.zeros(len(faces),int);tree=shapely.STRtree(shapely.linestrings(authority[:,:,:2]));history=[]
    for iteration in range(config['maximum_passes']+1):
        v=np.c_[xy,field(xy)];tri=v[faces];queries=np.r_[tri[:,[0,1],:2].mean(1),tri[:,[1,2],:2].mean(1),tri[:,[2,0],:2].mean(1),tri[:,:,:2].mean(1)]
        linear=np.r_[tri[:,[0,1],2].mean(1),tri[:,[1,2],2].mean(1),tri[:,[2,0],2].mean(1),tri[:,:,2].mean(1)];error=abs(field(queries)-linear);bad=(error.reshape(4,-1)>config['error_m']).any(0)
        edge=np.stack((faces,faces[:,[1,2,0]]),axis=2).reshape(-1,2);length=np.linalg.norm(xy[edge[:,1]]-xy[edge[:,0]],axis=1);marked={tuple(sorted(map(int,e)))for e in edge[length>config['maximum_edge_m']]}
        marked|={tuple(sorted(map(int,e)))for f in faces[bad]for e in(f[[0,1]],f[[1,2]],f[[2,0]])}
        # Preserve existing exact seam segmentation. The integration compiler
        # must split predecessor edges at declared cell-cut points, not weld by rounding.
        selected=[]
        for e in sorted(marked):
            mid=xy[list(e)].mean(0);near=tree.query_nearest(Point(mid));seam=any(LineString(authority[j,:,:2]).distance(Point(mid))<config['xy_tolerance_m']for j in np.atleast_1d(near))
            if not seam:selected.append(e)
        history.append({'iteration':iteration,'triangles':len(faces),'samples':len(error),'maximum_error_m':float(error.max()),'samples_over_tolerance':int((error>config['error_m']).sum()),'split_edges':len(selected)})
        if not selected:return v,faces,history
        if iteration==config['maximum_passes']:break
        if len(faces)+3*len(selected)>config['maximum_triangles']:raise ValueError('Bounded coverage patch budget exceeded')
        xy,faces,owners=split_edges(xy,faces,owners,set(selected))
    return v,faces,history

def generate(terrain,visibility,context_path,output,code_receipt,config=None):
    terrain=Path(terrain);visibility=Path(visibility);output=Path(output);c=dict(DEFAULT,**(config or {}))
    if output.exists():raise ValueError('Fresh coverage output required')
    context=verified_context(context_path);report=load(visibility/'report.json');a=np.load(terrain/'regional_geometry.npz');old=shape(load(terrain/'domain.geojson'));saved=np.load(terrain/'mapping.npz')
    if report['provenance']['inputs'][str(terrain/'regional_geometry.npz')]!=sha(terrain/'regional_geometry.npz'):raise ValueError('Visibility witnesses belong to a different terrain')
    probes=load(visibility/'expected_ground_probes.json');missing=[p for p in probes if p['status']=='uncovered_expected_ground_visible'];cells=sorted({(math.floor(p['expected_xyz'][0]/report['config']['coverage_cell_m']),math.floor(p['expected_xyz'][1]/report['config']['coverage_cell_m']))for p in missing})
    if not cells:raise ValueError('No demonstrated missing-land cells; no speculative enlargement')
    size=report['config']['coverage_cell_m'];request=shapely.union_all([box(ix*size,iy*size,(ix+1)*size,(iy+1)*size)for ix,iy in cells]);map_domain=shapely.convex_hull(shapely.multipoints(saved['world']))
    protected=load(context['protected_geojson']);exclude=shapely.union_all([shape(f['geometry'])for f in protected['features']if f['properties']['role']in('source_ground','road_lane')]);planes=np.load(r'D:\NotSoJapanToge_Geodata\p40r\inputs01\source_planes.npz')['triangles'];exclude=exclude.union(shapely.union_all(shapely.polygons(planes[:,:,:2])))
    original_edges=boundary_segments(a['vertices'],a['triangles']);actual_old=actual_footprint(original_edges,old)
    frames=load(context['candidate_path'])['frames'];expected,dem,replay=reconstructed_field(context,frames,terrain,code_receipt)
    try:
        domain=request.intersection(map_domain).difference(actual_old.union(exclude));domain,numerical=dispose_numerical_components(domain,c)
        domain,reference_clip=reference_supported_domain(domain,expected,c['available_reference_cell_m']);authority=clipped_authority(original_edges,domain.boundary,c['xy_tolerance_m'])
        if domain.is_empty or not domain.is_valid:raise ValueError('No valid bounded extra coverage')
        if not all(domain.covers(Point(p['expected_xyz'][:2]))for p in missing):raise ValueError('Reference clipping would lose a demonstrated mandatory target; further bounded data investigation required')
        field=PatchField(expected,authority,c['seam_blend_m']);xy,t=triangulate_domain(domain,authority,c);v,t,history=refine_patch(xy,t,field,authority,c)
        seam_sample=np.r_[authority[:,0],authority[:,1],authority.mean(1)];seam_error=abs(field(seam_sample[:,:2])-seam_sample[:,2])
    finally:dem.close()
    polys=shapely.polygons(v[t,:2]);union=shapely.union_all(polys);coverage_error=domain.symmetric_difference(union).area;overlap=sum(p.area for p in polys)-union.area
    result={'schema':'nsjt-p40r2-coverage-patch/1','config':c,'original_missing_probes':len(missing),'nominated_cells':cells,'extra_area_m2':domain.area,'vertices':len(v),'triangles':len(t),'sampled_error_history':history,'sampled_error_gate':'Passed'if history[-1]['samples_over_tolerance']==0 else'Blocked','maximum_exact_seam_field_error_m':float(seam_error.max()),'actual_patch_domain_symmetric_difference_m2':coverage_error,'actual_internal_overlap_m2':max(0.,overlap),'actual_old_generated_overlap_m2':union.intersection(actual_old).area,'nominal_vs_serialized_predecessor_footprint_m2':old.symmetric_difference(actual_old).area,'actual_protected_XY_overlap_m2':union.intersection(exclude).area,'seam_segments':len(authority),'seam_authority':'Exact serialized seed05 boundary edges, with linear new cell-cut points; unified compiler must conform both sides at every cut','collisionType':'None','collision_policy':'Distant visual landscape, no substitute road support or physical deck; untouched source/road remain collision authorities','world_mapping':'Same saved positive mapping; no extrapolation or new downloads','native_rendering':'Unknown','integrated_ready':False,'remaining_gate':'Compose with unified ownership, conform generated-to-generated interface and rerun full clearance/visibility','reference':replay,'inputs':{str(p):sha(p)for p in [terrain/'regional_geometry.npz',terrain/'domain.geojson',terrain/'mapping.npz',visibility/'report.json',visibility/'expected_ground_probes.json',Path(context_path),Path(code_receipt),Path(__file__)]}}
    result['numerical_component_dispositions']={'count':len(numerical),'total_area_m2':sum(p['area_m2']for p in numerical),'policy':'Only components below BOTH explicit area and submicrometre mean-width limits are excluded; geometry retained in numerical_components.json'}
    result['reference_support_screen']=reference_clip
    output.mkdir(parents=True);np.savez_compressed(output/'geometry.npz',vertices=v,triangles=t);np.savez_compressed(output/'seam_authority.npz',segments=authority)
    (output/'domain.geojson').write_bytes(jb(mapping(domain)));(output/'request_cells.geojson').write_bytes(jb(mapping(request)));(output/'missing_witnesses.json').write_bytes(jb(missing));(output/'numerical_components.json').write_bytes(jb(numerical));(output/'manifest.json').write_bytes(jb(result));return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--terrain',required=True,type=Path);p.add_argument('--visibility',required=True,type=Path);p.add_argument('--context',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--build-code-receipt',required=True,type=Path);args=p.parse_args();r=generate(args.terrain,args.visibility,args.context,args.output,args.build_code_receipt);print(json.dumps({k:r[k]for k in('extra_area_m2','vertices','triangles','sampled_error_gate','maximum_exact_seam_field_error_m')}))
