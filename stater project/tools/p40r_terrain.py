"""Successor generated-only terrain; frozen road and source shapes are inputs.

Replaces the obsolete generated foundation instead of preserving its heights.
Adaptive conforming edge splits retain one surface and shared chunk vertices.
All error statements are explicitly finite sampled construction screens.
"""
from pathlib import Path
import argparse,json,time
import numpy as np
import shapely
from shapely.geometry import shape,Polygon,box,LineString,mapping
from p40_context import ROOT,DATA,BASE,BASE_SHA,load,sha,save,CANDIDATE
from p40_terrain import clip_chunk,boundary_edges,SurfaceField,jb
from p40_mapping import RegionalMapping,matched_anchors

DEFAULT={'schema':'nsjt-p40r-terrain-config/1','seed':4001,'chunk_size_m':512.,
 'boundary_spacing_m':16.,'near_spacing_m':16.,'middle_spacing_m':32.,'far_spacing_m':96.,
 'near_band_m':80.,'middle_band_m':500.,'reference_relief_factor':.30,
 'source_adaptation_m':240.,'road_adaptation_m':100.,
 'close_previous_construction_moat_m':.081,
 'near_error_m':.10,'middle_error_m':.50,'far_error_m':2.,
 'maximum_refinement_passes':6,'maximum_triangles':600000}

class SegmentConstraints:
    def __init__(self,segments,*,upper_exterior_ownership=False):
        self.segments=np.asarray(segments,float).reshape(-1,2,3)
        self.upper_exterior_ownership=upper_exterior_ownership
        self.boundary_ambiguities={}
        if not len(self.segments)or not np.isfinite(self.segments).all():raise ValueError('Finite nonempty 3D constraints required')
        if np.any(np.linalg.norm(np.diff(self.segments[:,:,:2],axis=1)[:,0],axis=1)<1e-9):raise ValueError('Vertical constraint needs a separate 3D representation')
        self.tree=shapely.STRtree(shapely.linestrings(self.segments[:,:,:2]))
    def nearest(self,xy):
        xy=np.asarray(xy,float);pairs=self.tree.query_nearest(shapely.points(xy),all_matches=True)
        queries,targets=pairs;s=self.segments[targets];d=s[:,1]-s[:,0]
        u=np.clip(np.sum((xy[queries]-s[:,0,:2])*d[:,:2],axis=1)/np.sum(d[:,:2]**2,axis=1),0,1);feet=s[:,0]+u[:,None]*d
        q,first,counts=np.unique(queries,return_index=True,return_counts=True);ids=np.empty(len(xy),int);ids[q]=targets[first];z=np.empty(len(xy));z[q]=feet[first,2];distance=np.empty(len(xy));distance[q]=np.linalg.norm(xy[q]-feet[first,:2],axis=1)
        for query,index,count in zip(q[counts>1],first[counts>1],counts[counts>1]):
            alternatives=feet[index:index+count]
            if np.ptp(alternatives[:,:2],axis=0).max()<1e-5:
                if np.ptp(alternatives[:,2])>.1 and not self.upper_exterior_ownership:raise ValueError('Multi-valued constraint needs explicit exterior ownership/3D treatment')
                # Only valid for the boundary solver's already qualified first
                # vertical-hit exterior. Lower cliff branches remain a 3D gate.
                chosen=int(np.argmax(alternatives[:,2]));z[query]=alternatives[chosen,2];ids[query]=targets[index+chosen]
            else:z[query]=alternatives[:,2].mean()
        if self.upper_exterior_ownership:
            # Exact-distance ties are insufficient after native rigid transforms:
            # geometrically coincident feet can differ by sub-nanometre XY.
            # Query an explicit physical tolerance, then apply the independently
            # qualified first-vertical-hit rule only within the same-foot cluster.
            more=self.tree.query(shapely.points(xy),predicate='dwithin',distance=distance+1e-5)
            qq,ss=more;s=self.segments[ss];d=s[:,1]-s[:,0];u=np.clip(np.sum((xy[qq]-s[:,0,:2])*d[:,:2],axis=1)/np.sum(d[:,:2]**2,axis=1),0,1);feet=s[:,0]+u[:,None]*d
            exact=self.segments[ids];ed=exact[:,1]-exact[:,0];eu=np.clip(np.sum((xy-exact[:,0,:2])*ed[:,:2],axis=1)/np.sum(ed[:,:2]**2,axis=1),0,1);oldfoot=exact[:,0]+eu[:,None]*ed
            same=np.linalg.norm(feet[:,:2]-oldfoot[qq,:2],axis=1)<=1e-5
            order=np.lexsort((ss[same],-feet[same,2],qq[same]));sortq=qq[same][order];_,first=np.unique(sortq,return_index=True)
            z[sortq[first]]=feet[same,2][order][first];ids[sortq[first]]=ss[same][order][first]
            ambiguous=(~same)&(abs(feet[:,2]-z[qq])>.1)&(distance[qq]<.01)
            for query in np.unique(qq[ambiguous]):self.boundary_ambiguities[tuple(xy[query])]='Distinct XY feet with incompatible source heights; explicit 3D seam review required'
        return distance,z,ids

    def blended_height(self,xy,radius,nearest=None):
        """Continuous compact Shepard blend of actual 3D segment projections.

        A nearest segment's height jumps at its Voronoi boundary. Summing all
        nearby segment contributions avoids that artificial discontinuity.
        Segment length weights reduce dependence on authoring tessellation.
        True multivalued boundary limits remain an explicit separate 3D gate.
        """
        xy=np.asarray(xy,float)
        ds,zs,_=self.nearest(xy) if nearest is None else nearest
        q,ids=self.tree.query(shapely.points(xy),predicate='dwithin',distance=radius)
        s=self.segments[ids];d=s[:,1]-s[:,0];length=np.linalg.norm(d[:,:2],axis=1)
        u=np.clip(np.sum((xy[q]-s[:,0,:2])*d[:,:2],axis=1)/length**2,0,1)
        foot=s[:,0]+u[:,None]*d;distance=np.linalg.norm(xy[q]-foot[:,:2],axis=1)
        compact=np.maximum(1-(distance/radius)**2,0)**2
        weights=compact*np.minimum(length,16.)/np.maximum(distance,1e-6)**3
        denom=np.bincount(q,weights,minlength=len(xy));num=np.bincount(q,weights*foot[:,2],minlength=len(xy))
        result=np.divide(num,denom,out=zs.copy(),where=denom>0)
        result[ds<1e-7]=zs[ds<1e-7]
        return result

class ReconstructedField:
    def __init__(self,base,source_segments,road_segments,config):
        self.base=base;self.source=SegmentConstraints(source_segments,upper_exterior_ownership=True);self.road=SegmentConstraints(road_segments);self.config=config;self.multisurface_conflicts={}
    def sample(self,xy):
        xy=np.asarray(xy,float)
        if len(xy)>8192:
            parts=[self.sample(xy[i:i+8192])for i in range(0,len(xy),8192)]
            return {k:np.concatenate([p[k]for p in parts])for k in parts[0]}
        r=self.base.sample(xy);source_near=self.source.nearest(xy);road_near=self.road.nearest(xy)
        ds,zs,_=source_near;dr,zr,_=road_near
        conflicts=(ds<1e-7)&(dr<1e-7)&(abs(zs-zr)>.1)
        if np.any(conflicts):
            if not self.config.get('allow_multisurface_engineering_seed',False):raise ValueError('Co-located incompatible road/source constraints require 3D transition')
            for p,a,b in zip(xy[conflicts],zs[conflicts],zr[conflicts]):self.multisurface_conflicts[tuple(p)]={'world_xy':p.tolist(),'source_upper_z':float(a),'protected_road_edge_z':float(b),'status':'Requires explicit 3D source-cliff transition; not a passed heightfield joint'}
        source_guide=self.source.blended_height(xy,self.config['source_adaptation_m'],source_near)
        road_guide=self.road.blended_height(xy,self.config['road_adaptation_m'],road_near)
        weights=[]
        for d,radius in [(ds,self.config['source_adaptation_m']),(dr,self.config['road_adaptation_m'])]:
            u=np.clip(1-d/radius,0,1);u=u*u*(3-2*u)
            weights.append(u/(np.maximum(d,.000001)**2))
        w=np.c_[np.full(len(xy),1/120.**2),*weights];w/=w.sum(axis=1)[:,None]
        r['z']=np.sum(w*np.c_[r['z'],source_guide,road_guide],axis=1)
        r['z'][dr<1e-7]=zr[dr<1e-7]
        r['distance_to_road']=dr;r['distance_to_source']=ds
        return r

def split_edges(xy,faces,owners,marked):
    """All incident triangles share each new edge midpoint (red/green splits)."""
    points=list(np.asarray(xy));mid={}
    for edge in sorted(marked):mid[edge]=len(points);points.append((xy[edge[0]]+xy[edge[1]])*.5)
    output=[];newowners=[]
    for face,owner in zip(faces,owners):
        f=list(map(int,face));edges=[tuple(sorted((f[i],f[(i+1)%3])))for i in range(3)];flags=[e in mid for e in edges];n=sum(flags)
        if n==0:parts=[f]
        elif n==3:
            a,b,c=f;ab,bc,ca=[mid[e]for e in edges];parts=[[a,ab,ca],[ab,b,bc],[ca,bc,c],[ab,bc,ca]]
        else:
            # Rotate so edge0 is the split edge for one, or edges0+1 for two.
            k=flags.index(True)if n==1 else next(i for i in range(3)if flags[i]and flags[(i+1)%3])
            a,b,c=f[k:]+f[:k];ab=mid[tuple(sorted((a,b)))]
            if n==1:parts=[[a,ab,c],[ab,b,c]]
            else:
                bc=mid[tuple(sorted((b,c)))];parts=[[b,bc,ab],[a,ab,c],[ab,bc,c]]
        output.extend(parts);newowners.extend([owner]*len(parts))
    return np.asarray(points),np.asarray(output,int),np.asarray(newowners,int)

def error_samples(xy,faces,field,config):
    z=field.sample(xy)['z'];v=np.c_[xy,z];q=v[faces];queries=np.concatenate([q[:,:2,:2].mean(1),q[:,1:,:2].mean(1),(q[:,[2,0],:2]).mean(1),q[:,:,:2].mean(1)])
    intended=field.sample(queries);linear=np.concatenate([q[:,:2,2].mean(1),q[:,1:,2].mean(1),q[:,[2,0],2].mean(1),q[:,:,2].mean(1)])
    distance=intended['distance_to_road'];tol=np.where(distance<config['near_band_m'],config['near_error_m'],np.where(distance<config['middle_band_m'],config['middle_error_m'],config['far_error_m']))
    if 'distance_to_source'in intended:tol=np.where(intended['distance_to_source']<20.,np.minimum(tol,config['near_error_m']),tol)
    error=abs(intended['z']-linear);ratio=(error/tol).reshape(4,-1)
    worst=np.argsort(-error)[:20]
    witnesses=[{'world_xy':queries[i].tolist(),'intended_z':float(intended['z'][i]),'triangle_z':float(linear[i]),'error_m':float(error[i]),'tolerance_m':float(tol[i]),'distance_to_road_m':float(distance[i]),'distance_to_source_m':float(intended.get('distance_to_source',np.full(len(error),np.inf))[i])} for i in worst]
    return v,ratio.max(0),{'samples':len(error),'maximum_sample_error_m':float(error.max(initial=0)),'samples_over_tolerance':int((error>tol).sum()),'maximum_error_to_tolerance_ratio':float(ratio.max(initial=0)),'worst_witnesses':witnesses}

def refine(xy,t,owners,field,config):
    history=[]
    for iteration in range(config['maximum_refinement_passes']+1):
        v,ratio,report=error_samples(xy,t,field,config);report.update(iteration=iteration,vertices=len(xy),triangles=len(t));history.append(report)
        if not np.any(ratio>1):return v,t,owners,history
        if iteration==config['maximum_refinement_passes']or len(t)>config['maximum_triangles']:break
        bad=t[ratio>1];marked={tuple(sorted(map(int,e)))for f in bad for e in (f[[0,1]],f[[1,2]],f[[2,0]])}
        predicted=sum(1+sum(tuple(sorted((int(f[i]),int(f[(i+1)%3]))))in marked for i in range(3))for f in t)
        if predicted>config['maximum_triangles']:
            history[-1]['stop_reason']='Predicted conforming split exceeds configured triangle budget';break
        xy,t,owners=split_edges(xy,t,owners,marked)
    return v,t,owners,history

def generate(output,context_path,constraint_path,coverage_path,config=None):
    started=time.perf_counter();output=Path(output);c=dict(DEFAULT,**(config or {}));context=load(context_path)
    if output.exists():raise ValueError('Fresh successor terrain directory required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Frozen world changed')
    candidate=load(CANDIDATE);frames=candidate['frames'];cross=np.asarray([f['cross_section']for f in frames]);road=LineString([f['position'][:2]for f in frames])
    lane=Polygon(np.r_[cross[:,0,:2],cross[::-1,-1,:2]])
    protected=load(context['protected_geojson']);ground=shape(next(f['geometry']for f in protected['features']if f['properties']['role']=='source_ground'))
    coverage=shape(load(coverage_path)['geometry']if load(coverage_path).get('type')=='Feature'else load(coverage_path))
    # Close only the predecessor's recorded 8cm construction moat; this is not
    # a uniform regional coverage enlargement or an invented source footprint.
    coverage=coverage.buffer(c['close_previous_construction_moat_m'])
    planes_path=DATA/'p40r/inputs01/source_planes.npz';planes=np.load(planes_path)['triangles'];plane_mask=shapely.union_all(shapely.polygons(planes[:,:,:2]))
    exclusions=ground.union(lane).union(plane_mask);domain=coverage.difference(exclusions)
    if domain.is_empty or not domain.is_valid:raise ValueError('Invalid visibility-derived domain')
    routes=load(context['reference_routes_path']);ref=next(r for r in routes['routes']if r['id']==candidate['reference_route'])['local_xy_m']
    size=c['chunk_size_m'];bounds=np.array([np.floor(np.array(domain.bounds[:2])/size)*size,np.ceil(np.array(domain.bounds[2:])/size)*size]);w,r=matched_anchors(frames,ref,33);adapter=RegionalMapping(w,r,bounds+[[-1,-1],[1,1]])
    from p32_geo_frame import GeoFrame
    from p32_geodata import DemSampler
    import rasterio
    gf=GeoFrame(*routes['frame']['origin_lonlat']);dem_path=DATA/'p32/processed/dem_gsi_mercator.tif';land_path=DATA/'p32/processed/mlit_landuse_2021.tif'
    if sha(dem_path)!=routes['dem_sha256']or sha(land_path)!=routes['landuse_sha256']:raise ValueError('Cached geography changed')
    design_dem=Path(c.get('design_dem_path',dem_path))
    if design_dem!=dem_path:
        extension=load(c['design_dem_manifest'])
        if extension['original_sha256']!=sha(dem_path)or extension['new_sha256']!=sha(design_dem)or not extension['old_finite_pixels_preserved']:raise ValueError('Unverified bounded DEM extension')
    from p40r_geodata import make_design_dem
    dem=make_design_dem(c,design_dem);land=rasterio.open(land_path)
    def h(q):return dem.sample(*gf.to_geographic(q[:,0],q[:,1]))
    def l(q):return np.array([v[0]for v in land.sample(zip(*gf.to_geographic(q[:,0],q[:,1])),indexes=1)],int)
    # Land-use classification does not enter Z; omit it during repeated error
    # queries and sample the actual cached raster once for final vertices.
    base=SurfaceField(adapter,h,lambda q:np.zeros(len(q),int),frames,ref,config=c)
    original_segments=np.load(constraint_path)['segments'];source_segments=[]
    boundary_zone=domain.boundary.buffer(.01)
    for segment in original_segments:
        g=LineString(segment[:,:2]).intersection(boundary_zone);parts=list(g.geoms)if hasattr(g,'geoms')else[g]
        d=segment[1]-segment[0];denom=d[:2]@d[:2]
        if denom<1e-16:continue
        for part in parts:
            if part.geom_type!='LineString'or part.length<1e-6:continue
            xy=np.asarray(part.coords)[[0,-1]];u=np.clip((xy-segment[0,:2])@d[:2]/denom,0,1);source_segments.append(segment[0]+u[:,None]*d)
    source_segments=np.asarray(source_segments)
    road_segments=np.concatenate([np.stack((cross[:-1,i],cross[1:,i]),axis=1)for i in [0,-1]])
    field=ReconstructedField(base,source_segments,road_segments,c)
    vertices=[];faces=[];owners=[];lookup={};chunks=[]
    try:
        for ix in range(int(bounds[0,0]/size),int(bounds[1,0]/size)):
            for iy in range(int(bounds[0,1]/size),int(bounds[1,1]/size)):
                cell=box(ix*size,iy*size,(ix+1)*size,(iy+1)*size)
                if not cell.intersects(domain):continue
                distance=cell.distance(road);spacing=c['near_spacing_m']if distance<c['near_band_m']else c['middle_spacing_m']if distance<c['middle_band_m']else c['far_spacing_m']
                raw=clip_chunk(domain,cell.bounds,spacing,c['boundary_spacing_m']);owner=len(chunks)
                for face in raw:
                    ids=[]
                    for p in face:
                        key=tuple(np.round(p,7))
                        if key not in lookup:lookup[key]=len(vertices);vertices.append(key)
                        ids.append(lookup[key])
                    faces.append(ids);owners.append(owner)
                chunks.append({'id':f'p40r_terrain_{ix}_{iy}','bounds_xy':list(cell.bounds),'spacing_m':spacing,'distance_from_road_m':float(distance),'collisionType':'Visible Mesh Final'if distance<c['middle_band_m']else'None'})
        initial=field.sample(np.asarray(vertices))
        if not np.isfinite(initial['z']).all():
            output.mkdir(parents=True);bad=~np.isfinite(initial['z']);save(output/'failed_geographic_coverage.json',{'status':'Blocked before refinement','world_xy':np.asarray(vertices)[bad].tolist(),'source_xy':initial['source_xy'][bad].tolist(),'no_zero_fill':True});raise ValueError('Missing actual geographic coverage; failed samples preserved')
        v,t,owners,history=refine(np.asarray(vertices),np.asarray(faces),np.asarray(owners),field,c)
        order=np.argsort(owners,kind='stable');t=t[order];owners=owners[order]
        for i,chunk in enumerate(chunks):
            indices=np.flatnonzero(owners==i);chunk['triangle_range']=[int(indices[0]),int(indices[-1]+1)]if len(indices)else[0,0]
        base.landuse=l;s=field.sample(v[:,:2]);lon,lat=gf.to_geographic(s['source_xy'][:,0],s['source_xy'][:,1])
    finally:dem.close();land.close()
    if not np.isfinite(v).all():raise ValueError('Missing actual geographic coverage; no zero fill')
    report={'schema':'nsjt-p40r-regional-terrain/1','candidate':candidate['id'],'config':c,'chunks':chunks,'vertices':len(v),'triangles':len(t),'coverage_area_m2':domain.area,'mapping':adapter.report(),
      'foundation_policy':'Supersedes old generated foundation entirely; original road/source/planes unchanged','runtime_ready':False,'native_visual_contact':'Unknown',
      'source_constraints_supplied':len(original_segments),'source_constraints_on_successor_domain':len(source_segments),
      'unresolved_multisurface_seed_conflicts':len(field.multisurface_conflicts),
      'unresolved_source_boundary_distinct_foot_queries':len(field.source.boundary_ambiguities),
      'plane_policy':'Conservative exact finite-plane XY exclusion; no claim that all multi-height terrain above planes would be physically invalid',
      'sampled_error_history':history,'sampled_error_gate':'Passed'if history[-1]['samples_over_tolerance']==0 else'Blocked',
      'error_scope':'Finite edge-midpoint+face-centroid construction screen, not continuous analytical supremum guarantee',
      'DEM_interpolation':'Explicit bilinear gameplay design interpolation; optional normalized Gaussian smoothing in source projected metres, no nodata filling; original GSI raster/measurements unchanged',
      'provenance':{str(p):sha(p)for p in [BASE,Path(context_path),Path(constraint_path),Path(coverage_path),CANDIDATE,dem_path,design_dem,land_path,Path(__file__)]}}
    output.mkdir(parents=True);np.savez_compressed(output/'regional_geometry.npz',vertices=v,triangles=t,source_xy=s['source_xy'],dem_height=s['dem_height'],landuse=s['landuse_code'],confidence=s['confidence'],source_lonlat=np.c_[lon,lat],boundary_edges=boundary_edges(v,t))
    np.savez_compressed(output/'mapping.npz',world=adapter.world,source=adapter.source,simplices=adapter.triangulation.simplices)
    save(output/'manifest.json',report);save(output/'domain.geojson',mapping(domain));save(output/'exclusions.geojson',mapping(exclusions))
    np.savez_compressed(output/'active_constraints.npz',segments=source_segments,road_edges=road_segments)
    save(output/'multisurface_seed_conflicts.json',list(field.multisurface_conflicts.values()))
    save(output/'source_boundary_query_ambiguities.json',[{'xy':list(k),'status':v}for k,v in field.source.boundary_ambiguities.items()])
    save(output/'build_metrics.json',{'elapsed_seconds':time.perf_counter()-started,'meaning':'Observed offline build time, excluded from deterministic geometry manifest'})
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--context',type=Path,required=True);p.add_argument('--constraints',type=Path,required=True);p.add_argument('--coverage',type=Path,required=True);p.add_argument('--config',type=Path);a=p.parse_args();r=generate(a.output,a.context,a.constraints,a.coverage,None if a.config is None else load(a.config));print(json.dumps({k:r[k]for k in ['vertices','triangles','coverage_area_m2','sampled_error_gate']}))
