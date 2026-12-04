"""Deterministic offline driver visibility against actual serialized triangles.

No native camera is inferred. Missing rays are not automatically defects: a
missing-ground screen additionally needs a declared expected landscape surface.
The optional DEM-inspired surface is design/reference data, never imported mesh.
"""
from __future__ import annotations
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box, shape, mapping

ROOT=Path(__file__).resolve().parents[1]
DEFAULT={'schema':'nsjt-p40r-driver-visibility/1','route_spacing_m':600.,
 'cockpit_height_m':1.25,'chase_height_m':3.,'chase_setback_m':6.,
 'lateral_degrees':[-90,-60,-30,0,30,60,90],
 'pitch_degrees':[-25,-12,-6,-2,0,3,7,15],
 'distance_samples_m':[250,500,750,1000,1500,2000,2500,3000,3500,4000,5000,6000],
 'maximum_range_m':6000.,'coverage_cell_m':512.,'coverage_concavity_ratio':.12,'default_ground_height_tolerance_m':.10,
 'boundary_sample_spacing_m':100.,'seed':4001}
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def jb(v):return (json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()

def verified_context(path):
    context=load(path)
    for key,artifact_name in [('boundary_npz','boundaries.npz'),('protected_geojson','protected.geojson')]:
        expected=context.get('artifact_hashes',{}).get(artifact_name)
        if not expected or sha(context[key])!=expected:raise ValueError('Retained actual source context changed: '+artifact_name)
    expected=context.get('input_hashes',{}).get(context['candidate_path'])
    if not expected or sha(context['candidate_path'])!=expected:raise ValueError('Frozen selected road candidate changed')
    return context

class TriangleScene:
    """Median-split BVH with exact two-sided Moller-Trumbore leaf tests."""
    def __init__(self,layers,leaf_size=24):
        arrays=[];labels=[];self.layer_names=[]
        for i,(name,triangles) in enumerate(layers):
            a=np.asarray(triangles,float)
            if a.shape[1:]!=(3,3) or not np.isfinite(a).all():raise ValueError('Finite Nx3x3 triangles required')
            arrays.append(a);labels.extend([i]*len(a));self.layer_names.append(name)
        if not arrays or sum(map(len,arrays))==0:raise ValueError('Nonempty geometry required')
        self.triangles=np.concatenate(arrays);self.labels=np.asarray(labels,int)
        self.a=self.triangles[:,0];self.e1=self.triangles[:,1]-self.a;self.e2=self.triangles[:,2]-self.a
        self.normals=np.cross(self.e1,self.e2);length=np.linalg.norm(self.normals,axis=1)
        self.normals/=np.maximum(length[:,None],1e-30)
        lo=self.triangles.min(1);hi=self.triangles.max(1);centers=(lo+hi)*.5;self.nodes=[]
        def build(ids):
            low=lo[ids].min(0);high=hi[ids].max(0);node=len(self.nodes);self.nodes.append(None)
            if len(ids)<=leaf_size:self.nodes[node]=(low,high,None,None,ids)
            else:
                axis=int(np.argmax(np.ptp(centers[ids],axis=0)));order=ids[np.argsort(centers[ids,axis],kind='stable')];middle=len(order)//2
                left=build(order[:middle]);right=build(order[middle:]);self.nodes[node]=(low,high,left,right,None)
            return node
        build(np.arange(len(self.triangles)))

    @staticmethod
    def _box(o,d,lo,hi,limit,minimum):
        nonzero=np.abs(d)>1e-14
        if np.any((~nonzero)&((o<lo-1e-9)|(o>hi+1e-9))):return None
        low=np.full(3,-np.inf);high=np.full(3,np.inf)
        low[nonzero]=np.minimum((lo[nonzero]-o[nonzero])/d[nonzero],(hi[nonzero]-o[nonzero])/d[nonzero])
        high[nonzero]=np.maximum((lo[nonzero]-o[nonzero])/d[nonzero],(hi[nonzero]-o[nonzero])/d[nonzero])
        near=max(float(low.max()),minimum);far=min(float(high.min()),limit)
        return near if near<=far+1e-9 else None

    def ray(self,origin,direction,maximum=6000.,minimum=.10):
        o=np.asarray(origin,float);d=np.asarray(direction,float);norm=np.linalg.norm(d)
        if o.shape!=(3,) or d.shape!=(3,) or not np.isfinite(np.r_[o,d]).all() or norm<1e-12:raise ValueError('Finite nonzero 3D ray required')
        d=d/norm;best=float(maximum);found=-1;stack=[(0,0.)]
        while stack:
            ni,_=stack.pop();lo,hi,left,right,ids=self.nodes[ni]
            near=self._box(o,d,lo,hi,best,minimum)
            if near is None:continue
            if ids is None:
                children=[]
                for child in (left,right):
                    q=self._box(o,d,self.nodes[child][0],self.nodes[child][1],best,minimum)
                    if q is not None:children.append((child,q))
                stack.extend(sorted(children,key=lambda x:x[1],reverse=True));continue
            p=np.cross(np.broadcast_to(d,(len(ids),3)),self.e2[ids]);det=np.einsum('ij,ij->i',self.e1[ids],p)
            good=np.abs(det)>1e-11
            inv=np.zeros(len(ids));inv[good]=1/det[good];tv=o-self.a[ids]
            u=np.einsum('ij,ij->i',tv,p)*inv;q=np.cross(tv,self.e1[ids]);v=q@d*inv;tt=np.einsum('ij,ij->i',self.e2[ids],q)*inv
            good&=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(tt>=minimum)&(tt<=best+1e-8)
            if good.any():
                ix=np.flatnonzero(good);j=ix[np.argmin(tt[ix])];best=float(tt[j]);found=int(ids[j])
        if found<0:return None
        return {'distance_m':best,'triangle':found,'layer':self.layer_names[int(self.labels[found])],
                'point':(o+d*best).tolist(),'normal_dot_ray':float(self.normals[found]@d),'normal_xyz':self.normals[found].tolist()}

def declared_cameras(frames,config=None):
    c=dict(DEFAULT);c.update(config or {});s=np.asarray([f['distance_m']for f in frames]);p=np.asarray([f['position']for f in frames],float)
    if len(p)<3 or np.any(np.diff(s)<=0):raise ValueError('Ordered nondegenerate road frames required')
    tang=np.gradient(p,axis=0);tang/=np.linalg.norm(tang,axis=1)[:,None]
    grade=tang[:,2];turn=np.linalg.norm(np.gradient(tang[:,:2],axis=0),axis=1)
    indices=set(np.searchsorted(s,np.arange(0,s[-1],c['route_spacing_m'])).tolist()+[0,len(s)-1])
    # Objective feature samples supplement distance sampling, not manual patches.
    for array in (grade,-grade,turn):
        for i in np.argsort(array)[-5:]:
            if all(abs(float(s[i]-s[j]))>150 for j in indices):indices.add(int(i))
    rows=[]
    for i in sorted(indices):
        tags=['junction_or_original_stage_approach']if i in (0,len(s)-1) else ['route_interval_or_geometric_extremum']
        for direction in (1,-1):
            forward=tang[i]*direction;forward[2]=0;forward/=np.linalg.norm(forward)
            for kind,height,setback in [('cockpit',c['cockpit_height_m'],0),('chase',c['chase_height_m'],c['chase_setback_m'])]:
                eye=p[i]-forward*setback+[0,0,height]
                rows.append({'id':f'frame{i}_{direction}_{kind}','road_frame':int(i),'chainage_m':float(s[i]),
                             'kind':kind,'travel_direction':direction,'eye_xyz':eye.tolist(),
                             'forward_xy':forward[:2].tolist(),'selection':tags,
                             'status':'Declared approximate offline camera, not recovered native pose'})
    return rows

def coverage_envelope(existing,missing_xy,cell=512.,concavity=None):
    """Nominate visible-ground cells, optionally close regional gaps by hull.

    Hull closure intentionally includes interstitial land not directly nominated
    by a ray; it prevents disconnected floating landscape islands. The added
    grid-cell list records nominations, not every piece of resulting land.
    """
    cells=sorted(set((math.floor(float(x)/cell),math.floor(float(y)/cell)) for x,y in np.asarray(missing_xy).reshape(-1,2)))
    additions=[box(ix*cell,iy*cell,(ix+1)*cell,(iy+1)*cell)for ix,iy in cells]
    domain=shapely.union_all([existing,*additions])
    if concavity is not None and additions:
        if not 0<=concavity<=1:raise ValueError('Declared concavity ratio must be between0and1')
        domain=shapely.concave_hull(domain,ratio=float(concavity),allow_holes=False)
    return domain,cells

def repaired_composition(terrain_geometry,repaired_geometry):
    """A repair package is a full generated mesh, not an additive overlay."""
    terrain_geometry=Path(terrain_geometry);repaired_geometry=Path(repaired_geometry)
    summary_path=repaired_geometry.with_name('summary.json');summary=load(summary_path)
    if summary['input_sha256']!=sha(terrain_geometry):raise ValueError('Boundary repair was not built from selected terrain; no old/new mesh mixing')
    a=np.load(repaired_geometry);v=a['vertices'];t=a['triangles']
    if len(t)!=summary['output_triangles']or not np.isfinite(v).all():raise ValueError('Boundary repair output does not match declared actual composition')
    return v,t,summary_path

def visible_boundaries(scene,triangles,cameras,spacing=100.,maximum=4000.):
    """Check actual finite mesh boundary samples by exact 3D line of sight.

    A visible boundary is an observation, not automatically a hole. Coincident
    neighboring source surfaces can provide an intended seam; owner/normal
    continuity remains the separate boundary solver's acceptance responsibility.
    """
    tris=np.asarray(triangles,float)
    v,ix=np.unique(np.round(tris.reshape(-1,3),7),axis=0,return_inverse=True);t=ix.reshape(-1,3)
    edges=np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1);u,count=np.unique(edges,axis=0,return_counts=True)
    edge=v[u[count==1]];mid=edge.mean(1)
    if not len(mid):return {'actual_mesh_boundary_edges':0,'sample_count':0,'visible_samples':[]}
    _,first=np.unique(np.floor(mid[:,:2]/spacing).astype(int),axis=0,return_index=True);samples=mid[np.sort(first)];visible=[]
    for camera in cameras:
        eye=np.asarray(camera['eye_xyz']);delta=samples-eye;length=np.linalg.norm(delta,axis=1)
        for index in np.flatnonzero((length<maximum)&(length>2)):
            hit=scene.ray(eye,delta[index],maximum=float(length[index])-.25)
            if hit is None:
                elevation=float(np.degrees(np.arctan2(delta[index,2],np.linalg.norm(delta[index,:2]))))
                visible.append({'camera':camera['id'],'sample_index':int(index),'world_xyz':samples[index].tolist(),
                    'range_m':float(length[index]),'elevation_degrees':elevation,
                    'classification':'Visible finite generated boundary; seam/landscape ownership must determine whether intentional'})
    return {'actual_mesh_boundary_edges':len(edge),'sample_count':len(samples),'sample_spacing_grid_m':spacing,
            'visible_samples':visible,'distinct_visible_samples':len(set(x['sample_index']for x in visible)),
            'status':'Actual sampled 3D line-of-sight evidence; not native rendering or a guaranteed continuous-boundary assessment'}

def analyze(layers,frames,coverage,output,*,config=None,expected_surface=None,provenance=None,envelope_seed=None,boundary_triangles=None):
    """Write actual ray evidence and visibility-driven proposed coverage.

    expected_surface(xy)->z array or {'z','tolerance_m'} is design data only.
    An unoccluded expected point outside actual coverage is a risk, never proof
    of native void; expected profile uncertainty is retained explicitly.
    """
    out=Path(output)
    if out.exists():raise ValueError('Fresh visibility output required')
    c=dict(DEFAULT);c.update(config or {});scene=TriangleScene(layers);cams=declared_cameras(frames,c)
    rays=[];probes=[];missing=[];distances=np.asarray(c['distance_samples_m'],float)
    coverage=shapely.make_valid(coverage)
    for camera in cams:
        eye=np.asarray(camera['eye_xyz']);heading=math.atan2(*camera['forward_xy'][::-1])
        for lateral in c['lateral_degrees']:
            az=heading+math.radians(lateral);xy_dir=np.array([math.cos(az),math.sin(az)])
            for pitch in c['pitch_degrees']:
                elevation=math.radians(pitch);direction=np.r_[xy_dir*math.cos(elevation),math.sin(elevation)]
                hit=scene.ray(eye,direction,c['maximum_range_m'])
                rays.append({'camera':camera['id'],'lateral_degrees':lateral,'pitch_degrees':pitch,'hit':hit,
                             'classification':'geometry_hit'if hit else ('normal_sky_or_unresolved_horizon'if pitch>=0 else 'unresolved_downward_ray')})
            if expected_surface is None:continue
            xy=eye[:2]+distances[:,None]*xy_dir;expected=expected_surface(xy)
            z=np.asarray(expected['z']if isinstance(expected,dict)else expected,float)
            tolerance=np.broadcast_to(np.asarray(expected.get('tolerance_m',c['default_ground_height_tolerance_m'])if isinstance(expected,dict)else c['default_ground_height_tolerance_m'],float),z.shape)
            if np.any(~np.isfinite(tolerance))or np.any(tolerance<=0):raise ValueError('Positive finite expected-surface construction tolerances required')
            inside=shapely.covers(coverage,shapely.points(xy))
            for point,zz,distance,covered,tol in zip(xy,z,distances,inside,tolerance):
                if not np.isfinite(zz):
                    probes.append({'camera':camera['id'],'lateral_degrees':lateral,'range_xy_m':float(distance),'status':'reference_coverage_unknown'});continue
                target=np.r_[point,zz];vector=target-eye;length=np.linalg.norm(vector);pitch=float(np.degrees(np.arctan2(vector[2],distance)))
                hit=scene.ray(eye,vector,maximum=max(.11,float(length)-.25))
                visible=hit is None
                # Positive-elevation reference land can be relevant foothills;
                # this is not a request to fill arbitrary upward sky rays.
                full_hit=scene.ray(eye,vector,maximum=c['maximum_range_m'])if visible else hit
                actual_vertical=None;height_match=None;actual_surface_visible=False
                if visible and covered:
                    # A projected footprint or a remote low plane is never
                    # sufficient. Locate actual 3D geometry at the target XY
                    # within the explicitly declared interpolation tolerance.
                    actual_vertical=scene.ray(np.r_[point,zz+tol+.25],[0,0,-1],maximum=2*float(tol)+.5)
                    if actual_vertical is not None:
                        height_match=abs(actual_vertical['point'][2]-zz)
                        if height_match<=tol+1e-8 and actual_vertical['normal_xyz'][2]>1e-5:
                            actual_target=np.asarray(actual_vertical['point']);to_actual=actual_target-eye
                            actual_surface_visible=scene.ray(eye,to_actual,maximum=max(.11,float(np.linalg.norm(to_actual))-.25))is None
                if not visible:status='expected_ground_occluded'
                elif not covered:status='uncovered_expected_ground_visible'
                elif actual_surface_visible:status='expected_ground_realized_by_actual_visible_surface'
                elif full_hit is not None:status='actual_surface_visible_beyond_expected_target'
                else:status='expected_skyline_unrealized_inside_footprint'
                probes.append({'camera':camera['id'],'lateral_degrees':lateral,'range_xy_m':float(distance),'expected_xyz':target.tolist(),
                               'expected_elevation_degrees':pitch,'status':status,'occluder':hit,'actual_full_ray_hit':full_hit,
                               'actual_vertical_surface':actual_vertical,'actual_expected_height_error_m':height_match,'declared_height_tolerance_m':float(tol),
                               'target_inside_actual_XY_footprint':bool(covered)})
                if visible and not covered:missing.append(point.tolist())
    envelope,cells=coverage_envelope(coverage if envelope_seed is None else envelope_seed,missing,c['coverage_cell_m'],c.get('coverage_concavity_ratio'))
    counts={status:sum(r['status']==status for r in probes)for status in sorted(set(r['status']for r in probes))}
    undersides=sum(r['hit']is not None and r['hit']['layer']=='generated_regional'and r['hit']['normal_xyz'][2]>1e-5 and r['hit']['normal_dot_ray']>1e-5 for r in rays)
    report={'schema':c['schema'],'config':c,'cameras':cams,'camera_count':len(cams),'ray_count':len(rays),
        'layer_triangle_counts':{name:len(tri)for name,tri in layers},'ground_probe_counts':counts,
        'actual_coverage_area_m2':float(coverage.area),'proposed_coverage_area_m2':float(envelope.area),
        'coverage_closure_policy':'Visible expected-ground grid nominations plus declared concave regional closure; interstitial land is generated for coherent landscape continuity, not claimed directly ray-required',
        'added_grid_cells':cells,'native_rendering':'Unknown','generator_sha256':sha(__file__),
        'visible_generated_underside_ray_hits':undersides,
        'gate':'Blocked'if counts.get('uncovered_expected_ground_visible',0)or undersides else ('Unknown'if expected_surface is None or counts.get('reference_coverage_unknown',0)or counts.get('expected_skyline_unrealized_inside_footprint',0)or counts.get('actual_surface_visible_beyond_expected_target',0)else 'Passed bounded sampled geometric model'),
        'limitations':['Finite declared camera/ray sampling, not complete continuous visual coverage',
          'Source triangle layer may contain multiple LODs; occlusion is conditional on supplied geometry, not native LOD selection',
          'No foliage alpha/render shader occlusion model; terrain/ground faces only',
          'Expected landscape is declared adapted DEM design data, not a measured native skyline',
          'A distant actual surface beyond an expected target is not proof of expected landscape compatibility; category remains Unknown unless actual same-XY geometry matches declared height tolerance and 3D line of sight',
          'Underside screen applies only to positively Z-oriented regional heightfield facets; source/vertical transition normals are not classified as defects',
          'A ray miss into sky is never automatically an error'],'provenance':provenance or {}}
    expected_version=(provenance or {}).get('expected_mapping',{}).get('height_function_version_status')
    if expected_version and expected_version!='Matched generating code'and report['gate'].startswith('Passed'):
        report['gate']='Unknown: intended function version differs from mesh compiler'
    dependency_pins=(provenance or {}).get('expected_mapping',{}).get('height_function_dependencies_verified',(provenance or {}).get('expected_mapping',{}).get('height_function_dependencies_fully_embedded'))
    if dependency_pins is False and report['gate'].startswith('Passed'):
        report['gate']='Unknown: geodata factory build-time pin requires supplementary receipt'
    out.mkdir(parents=True)
    if boundary_triangles is not None:
        boundary=visible_boundaries(scene,boundary_triangles,cams,c['boundary_sample_spacing_m'],min(4000,c['maximum_range_m']))
        (out/'visible_boundaries.json').write_bytes(jb(boundary));report['boundary_screen']={k:v for k,v in boundary.items()if k!='visible_samples'}
    (out/'report.json').write_bytes(jb(report));(out/'rays.json').write_bytes(jb(rays));(out/'expected_ground_probes.json').write_bytes(jb(probes))
    (out/'adaptivecoverage.geojson').write_bytes(jb({'type':'Feature','properties':{'role':'visibility_driven_proposed_coverage','not_final_artistic_extent':True},'geometry':mapping(envelope)}))
    return report

def reference_field(context,frames,bounds):
    """Extended positive geographic map + retained DEM, no obsolete foundation."""
    from p40_mapping import RegionalMapping,matched_anchors
    from p40_terrain import SurfaceField
    from p32_geo_frame import GeoFrame
    from p32_geodata import DemSampler
    routes=load(context.get('reference_routes_path',ROOT/'reports/p32_routes01/final02/real_routes.json'))
    candidate=load(context['candidate_path']);reference=next(r for r in routes['routes']if r['id']==candidate['reference_route'])['local_xy_m']
    w,r=matched_anchors(frames,reference,33);adapter=RegionalMapping(w,r,bounds)
    gf=GeoFrame(*routes['frame']['origin_lonlat']);path=Path(context.get('dem_path',r'D:\NotSoJapanToge_Geodata\p32\processed\dem_gsi_mercator.tif'))
    if sha(path)!=routes['dem_sha256']:raise ValueError('Retained DEM hash mismatch')
    dem=DemSampler(path)
    def heights(xy):return dem.sample(*gf.to_geographic(xy[:,0],xy[:,1]))
    field=SurfaceField(adapter,heights,lambda xy:np.zeros(len(xy),int),frames,reference)
    return lambda xy:field.sample(np.asarray(xy))['z'],dem,adapter.report()

def build_dependency_receipt(path,compiled_field_code):
    """Verify supplementary saved code evidence without rewriting a manifest.

    The historical receipt was captured during computation, not before launch.
    It pins the files it actually records; it cannot establish continuous process
    isolation or retroactively turn a during-build snapshot into preflight.
    """
    path=Path(path);receipt=load(path);hashes=receipt.get('hashes',{})
    if receipt.get('schema')!='nsjt-offline-code-receipt/1' or not hashes:raise ValueError('Unsupported or empty build code receipt')
    by_name={}
    for source,expected in hashes.items():
        source=Path(source)
        if source.name in by_name:raise ValueError('Ambiguous duplicate receipt dependency basename')
        if sha(source)!=expected:raise ValueError('Supplementary build dependency changed: '+str(source))
        by_name[source.name]=expected
    if by_name.get('p40r_terrain.py')!=compiled_field_code:raise ValueError('Supplementary receipt is not the selected mesh compiler')
    if 'p40r_geodata.py' not in by_name:raise ValueError('Supplementary geodata factory receipt missing')
    return {'path':str(path),'sha256':sha(path),'hashes':hashes,'timing':receipt.get('timing','Unspecified'),
            'status':'Current dependency files match saved during-build receipt; not a pre-build snapshot'},by_name

def reconstructed_field(context,frames,terrain,code_receipt=None):
    """Reload saved mapping and the current declared successor height function.

    Queries outside the saved positive map return NaN, not an extrapolated new
    regional geography. Actual triangles remain the independent occlusion data.
    """
    from scipy.spatial import Delaunay
    from p40_terrain import SurfaceField
    from p40r_terrain import ReconstructedField
    from p32_geo_frame import GeoFrame
    from p40r_geodata import make_design_dem
    terrain=Path(terrain);manifest=load(terrain/'manifest.json');saved=np.load(terrain/'mapping.npz')
    field_code=sha(Path(__file__).with_name('p40r_terrain.py'));compiled_field_code=next((v for k,v in manifest.get('provenance',{}).items()if k.replace('\\','/').endswith('/p40r_terrain.py')),None)
    geodata_code=sha(Path(__file__).with_name('p40r_geodata.py'));compiled_geodata_code=next((v for k,v in manifest.get('provenance',{}).items()if k.replace('\\','/').endswith('/p40r_geodata.py')),None)
    embedded_geodata_code=compiled_geodata_code;supplementary=None
    if code_receipt:
        supplementary,pins=build_dependency_receipt(code_receipt,compiled_field_code)
        if compiled_geodata_code is not None and compiled_geodata_code!=pins['p40r_geodata.py']:raise ValueError('Manifest and supplementary geodata pins disagree')
        compiled_geodata_code=pins['p40r_geodata.py']
    world=saved['world'];source=saved['source'];triangulation=Delaunay(world)
    if not np.array_equal(triangulation.simplices,saved['simplices']):raise ValueError('Saved mapping simplex order cannot be reproduced')
    a=world[triangulation.simplices];b=source[triangulation.simplices]
    ma=np.stack((a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=2);mb=np.stack((b[:,1]-b[:,0],b[:,2]-b[:,0]),axis=2)
    determinant=np.linalg.det(mb@np.linalg.inv(ma))
    if np.any(determinant<=0):raise ValueError('Saved mapping has folded cells')
    class SavedAdapter:
        def sample(self,xy):
            xy=np.asarray(xy,float);cell=triangulation.find_simplex(xy,tol=1e-10)
            if np.any(cell<0):raise ValueError('Query outside successor saved regional map')
            transform=triangulation.transform[cell];uv=np.einsum('nij,nj->ni',transform[:,:2],xy-transform[:,2]);weights=np.c_[uv,1-uv.sum(1)]
            return {'source_xy':np.einsum('ni,nij->nj',weights,source[triangulation.simplices[cell]]),'simplex':cell,
                'jacobian_determinant':determinant[cell],'confidence':np.full(len(xy),.5)}
    routes=load(context.get('reference_routes_path',ROOT/'reports/p32_routes01/final02/real_routes.json'))
    candidate=load(context['candidate_path']);reference=next(r for r in routes['routes']if r['id']==candidate['reference_route'])['local_xy_m']
    gf=GeoFrame(*routes['frame']['origin_lonlat']);path=Path(context.get('dem_path',r'D:\NotSoJapanToge_Geodata\p32\processed\dem_gsi_mercator.tif'))
    if sha(path)!=routes['dem_sha256']:raise ValueError('Retained DEM hash mismatch')
    config=manifest['config'];design_path=Path(config.get('design_dem_path',path))
    if design_path!=path:
        extension=load(config['design_dem_manifest'])
        if extension['original_sha256']!=sha(path)or extension['new_sha256']!=sha(design_path)or not extension['old_finite_pixels_preserved']:raise ValueError('Unverified successor design DEM extension')
    dem=make_design_dem(config,path)
    def heights(xy):return dem.sample(*gf.to_geographic(xy[:,0],xy[:,1]))
    base=SurfaceField(SavedAdapter(),heights,lambda xy:np.zeros(len(xy),int),frames,reference,config=config)
    constraints=np.load(terrain/'active_constraints.npz');field=ReconstructedField(base,constraints['segments'],constraints['road_edges'],config)
    def sample(xy):
        xy=np.asarray(xy,float);inside=triangulation.find_simplex(xy,tol=1e-10)>=0;z=np.full(len(xy),np.nan);tol=np.full(len(xy),config['far_error_m'])
        if inside.any():
            values=field.sample(xy[inside]);z[inside]=values['z'];d=values['distance_to_road']
            qualified=np.where(d<config['near_band_m'],config['near_error_m'],np.where(d<config['middle_band_m'],config['middle_error_m'],config['far_error_m']))
            qualified=np.where(values['distance_to_source']<20.,np.minimum(qualified,config['near_error_m']),qualified);tol[inside]=qualified
        return {'z':z,'tolerance_m':tol}
    return sample,dem,{'policy':'Saved successor positive mapping plus current declared ReconstructedField; no extrapolation outside verified map',
        'mapping_sha256':sha(terrain/'mapping.npz'),'constraints_sha256':sha(terrain/'active_constraints.npz'),'design_dem_sha256':sha(design_path),
        'terrain_generator_sha256':field_code,'mesh_compiler_sha256':compiled_field_code,'config':config,'minimum_saved_jacobian':float(determinant.min()),
        'geodata_factory_current_sha256':geodata_code,'geodata_factory_embedded_build_sha256':embedded_geodata_code,
        'height_function_dependencies_fully_embedded':field_code==compiled_field_code and geodata_code==embedded_geodata_code,
        'height_function_dependencies_verified':field_code==compiled_field_code and geodata_code==compiled_geodata_code,
        'supplementary_dependency_receipt':supplementary,
        'supplementary_dependency_policy':'If factory build-time pin is absent, retain separate before/after code receipt; do not rewrite frozen manifest',
        'height_function_version_status':'Matched generating code'if field_code==compiled_field_code else 'Current intended function versus historical mesh; do not claim historical function reproduction'}

def run(context_path,terrain,output,config=None,include_foundation=True,boundary_geometry=None,code_receipt=None):
    context=verified_context(context_path);candidate=load(context['candidate_path']);frames=candidate['frames'];terrain=Path(terrain)
    q=np.load(context['boundary_npz']);a=np.load(terrain/'regional_geometry.npz');deckpath=Path(context['candidate_path']).with_name('geometry.npz');deck=np.load(deckpath)
    layers=[('source_all_selected_LODs',q['source_triangles']),('generated_regional',a['vertices'][a['triangles']]),('protected_road',deck['vertices'][deck['triangles']])]
    inputs={str(Path(context_path)):sha(context_path),str(terrain/'regional_geometry.npz'):sha(terrain/'regional_geometry.npz'),str(deckpath):sha(deckpath),str(context['boundary_npz']):sha(context['boundary_npz'])}
    coverage=shape(load(terrain/'domain.geojson'));envelope_seed=coverage;source=load(context['protected_geojson'])
    if boundary_geometry:
        boundary_geometry=Path(boundary_geometry);cv,ct,summary_path=repaired_composition(terrain/'regional_geometry.npz',boundary_geometry)
        # The repair output is a COMPLETE replacement composition, including
        # retargeted generated faces. Appending it would duplicate old terrain.
        layers[1]=('generated_regional',cv[ct]);inputs[str(boundary_geometry)]=sha(boundary_geometry);inputs[str(summary_path)]=sha(summary_path)
        coverage=shapely.union_all([coverage,*shapely.polygons(cv[ct,:2])])
    plane_path=Path(context.get('option_b_triangles',r'D:\NotSoJapanToge_Geodata\p40r\inputs01\source_planes.npz'))
    if plane_path.exists():
        planes=np.load(plane_path)['triangles'];layers.append(('protected_option_b_planes',planes));inputs[str(plane_path)]=sha(plane_path)
        coverage=shapely.union_all([coverage,*shapely.polygons(planes[:,:,:2])])
    coverage=shapely.union_all([coverage,*[shape(f['geometry'])for f in source['features']if f['properties']['role']in ('source_ground','road_lane')]])
    if include_foundation:
        fp=Path(context['landscape_path']);fp=fp/'terrain_geometry.npz'if fp.is_dir()else fp;f=np.load(fp);layers.append(('historical_generated_foundation',f['vertices'][f['triangles']]))
        coverage=shapely.union_all([coverage,*[shape(x['geometry'])for x in source['features']if x['properties']['role']=='frozen_landscape03']]);inputs[str(fp)]=sha(fp)
    p=np.asarray([f['position']for f in frames]);bounds=np.array([p[:,:2].min(0)-6100,p[:,:2].max(0)+6100])
    expected,dem,mapping_report=reconstructed_field(context,frames,terrain,code_receipt)if(terrain/'active_constraints.npz').exists()else reference_field(context,frames,bounds)
    try:return analyze(layers,frames,coverage,output,config=config,expected_surface=expected,envelope_seed=envelope_seed,boundary_triangles=layers[1][1],provenance={'inputs':inputs,'expected_mapping':mapping_report,'optional_planes':'Exact source plane triangles included'if plane_path.exists()else 'Not supplied; finite plane visibility remains a model limitation','foundation_included':include_foundation,'proposal_seed':'Actual generated terrain domain only; existing source and Option B coverage are occluders, not requested new terrain'})
    finally:dem.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--context',required=True,type=Path);parser.add_argument('--terrain',required=True,type=Path);parser.add_argument('--output',required=True,type=Path);parser.add_argument('--config',type=Path);parser.add_argument('--without-foundation',action='store_true');parser.add_argument('--boundary-geometry',type=Path,help='Complete repaired mesh with matching summary.json; replaces regional mesh, never appended');parser.add_argument('--build-code-receipt',type=Path,help='Supplementary historical code receipt; checked without mutating frozen mesh manifest');args=parser.parse_args()
    result=run(args.context,args.terrain,args.output,load(args.config)if args.config else None,not args.without_foundation,args.boundary_geometry,args.build_code_receipt)
    print(json.dumps({key:result[key]for key in ('camera_count','ray_count','ground_probe_counts','actual_coverage_area_m2','proposed_coverage_area_m2','gate')}))
