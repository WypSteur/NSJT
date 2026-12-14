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

def legacy_generate(output,context_path,constraint_path,coverage_path,config=None):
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

def construct_from_boundaries(graph, target, *, config=None, bounds=None, linear_constraints=None):
    """Joint connected-domain construction from an already shared interface graph.

    ``target(branch_id, world_xyz)`` supplies soft DESIGN elevations in the
    domain's local third axis. It conveys no source ownership. Every protected
    interface remains exact. Separate branches never compete by highest-hit.
    ``bounds`` optionally supplies finite per-node lower/upper design caps.
    """
    from p40_interfaces import CommonBoundaryGraph
    from p40r5_adaptive import shared_arrangement
    from p40r5_constraints import solve_facets
    c={'maximum_triangles':600000,'maximum_component_triangles':24000,
       'maximum_refinement_passes':4,'target_error_m':.10,'lp_seconds':30.,
       'soft_fit_is_acceptance':True}
    c.update(config or {})
    if type(c['soft_fit_is_acceptance'])is not bool:
        raise ValueError('Explicit boolean soft-fit acceptance policy required')
    document=graph.seal() if isinstance(graph,CommonBoundaryGraph) else CommonBoundaryGraph.from_contract(graph).seal()
    nodes=document['vertices']; ids=[r['id'] for r in nodes]; lookup={key:i for i,key in enumerate(ids)}
    vertices=[np.asarray(r['xyz'],float) for r in nodes]; fixed=[r['fixed_height'] for r in nodes]
    protected=[r['protected'] for r in nodes]; face_rows=[]; branch_rows=[]; history=[]; required=[]
    vertex_branches={key:set() for key in ids}
    for row in document['domains']:
        for ring in row['vertex_rings']:
            for key in ring:vertex_branches[key].add(row['branch_id'])
    if any(len(branches)>1 and not fixed[lookup[key]] for key,branches in vertex_branches.items()):
        raise ValueError('Mutable shared interfaces across distinct branches require one joint chart; declare a common branch or fixed physical junction')
    components=[]
    for branch in sorted({r['branch_id'] for r in document['domains']}):
        remaining={r['id']:r for r in document['domains'] if r['branch_id']==branch}
        while remaining:
            key=min(remaining); group=[remaining.pop(key)]
            joined={key for r in group for ring in r['vertex_rings'] for key in ring}
            while True:
                attached=[key for key,row in remaining.items()
                    if joined.intersection(key for ring in row['vertex_rings'] for key in ring)]
                if not attached:break
                for key in sorted(attached):
                    row=remaining.pop(key);group.append(row)
                    joined.update(key for ring in row['vertex_rings'] for key in ring)
            components.append((branch,group))
    for branch,domains in components:
        frame=domains[0]['frame']; basis=np.asarray(frame['basis'],float); origin=np.asarray(frame['origin'],float)
        if any(r['frame']!=frame for r in domains):
            raise ValueError('One connected chart requires one explicit common local frame')
        relevant=sorted({key for r in domains for ring in r['vertex_rings'] for key in ring})
        # Stable translation improves predicates without altering protected XYZ.
        frame_points=np.array([(np.asarray(vertices[lookup[key]])-origin)@basis.T for key in relevant])
        offset=np.floor(frame_points[:,:2].min(0)/512.)*512.
        xy_map={}; point_local={}; polygons=[]; segments=[]
        for key in relevant:
            i=lookup[key]; p=(vertices[i]-origin)@basis.T; xy=tuple(p[:2]-offset)
            if xy in xy_map and xy_map[xy]!=i:
                raise ValueError('Same chart has distinct vertex identities at the same XY; declare separate branches or a common junction')
            xy_map[xy]=i; point_local[i]=np.r_[xy,p[2]]
        for row in domains:
            rings=[[point_local[lookup[key]][:2] for key in ring] for ring in row['vertex_rings']]
            polygon=Polygon(rings[0],rings[1:])
            if polygon.is_empty or not polygon.is_valid or polygon.area<=0:
                raise ValueError('Invalid finite semantic domain boundary')
            polygons.append(polygon)
            for ring in row['vertex_rings']:
                for a,b in zip(ring[:-1],ring[1:]):
                    ia,ib=lookup[a],lookup[b]
                    segments.append((ia,ib)); required.append((branch,tuple(sorted((ia,ib)))))
        # Same-branch overlap is ambiguous ownership, not two stacked sheets.
        for i,p in enumerate(polygons):
            if any(p.intersection(q).area>0 for q in polygons[:i]):
                raise ValueError('Overlapping soil domains require a unique owner or separate explicit height branches')
        cells,_,_,_,arrangement=shared_arrangement(polygons,[],[],[],precision=None)
        local_faces=[]
        numerical=64*np.finfo(float).eps*max(1.,np.max(abs(frame_points)))
        def node(xy):
            key=tuple(map(float,xy))
            if key in xy_map: return xy_map[key]
            hard=[]
            for a,b in segments:
                aa,bb=point_local[a],point_local[b]; d=bb[:2]-aa[:2]; den=d@d
                if not den: continue
                u=float((np.array(key)-aa[:2])@d/den)
                if -numerical<=u<=1+numerical and np.linalg.norm(np.array(key)-aa[:2]-u*d)<=numerical:
                    if fixed[a] and fixed[b]: hard.append(float(aa[2]+u*(bb[2]-aa[2])))
            if hard and np.ptp(hard)>max(numerical,1e-8):
                raise ValueError('Same-branch boundary intersection has incompatible finite heights')
            chart_xy=np.array(key)+offset; provisional=origin+np.r_[chart_xy,hard[0] if hard else 0.]@basis
            label='generated/'+branch+'/'+'/'.join(float(x).hex() for x in provisional)
            if label in lookup:raise ValueError('Disconnected chart generated identity collision; explicit physical branch/junction required')
            i=len(vertices); xy_map[key]=i; lookup[label]=i; ids.append(label)
            vertices.append(provisional); fixed.append(bool(hard)); protected.append(False)
            point_local[i]=np.r_[key,hard[0] if hard else 0.]
            return i
        for cell in cells:
            for triangle in shapely.get_parts(shapely.constrained_delaunay_triangles(cell)):
                coords=np.asarray(triangle.exterior.coords)[:3]
                face=[node(p) for p in coords]
                first,second=coords[1]-coords[0],coords[2]-coords[0]
                if first[0]*second[1]-first[1]*second[0]<0:face[1],face[2]=face[2],face[1]
                local_faces.append(face)
        faces=np.asarray(local_faces,int)
        if not len(faces):raise ValueError('Finite domain produced no physical construction')
        last_valid=None
        def unfinished_preview(reason):
            preview=None
            if last_valid is not None:
                previous_vertices,previous_faces,previous_ids,previous_iteration=last_valid
                preview={'vertices':previous_vertices,'triangles':np.r_[np.asarray(face_rows,int).reshape(-1,3),previous_faces],
                    'branch_ids':np.array(branch_rows+[branch]*len(previous_faces)),
                    'vertex_ids':np.array(previous_ids)}
            return preview,{'schema':'nsjt-boundary-first-construction/2','construction_qualified':False,
                'failed_invariant':reason,'fit_history':history,'interface_graph_sha256':document['contract_sha256'],
                'surface_registry_sha256':document['surface_registry_sha256'],'native_ready':False,
                'engineering_preview_only':preview is not None,'complete_domain_coverage_qualified':False,
                'preview_iteration':None if last_valid is None else previous_iteration,
                'remaining_gates':['complete common-domain construction','source/Forest/vehicle clearance','physical ownership','meaningful visual coverage','actual serialized partitions']}
        for iteration in range(int(c['maximum_refinement_passes'])+1):
            if len(face_rows)+len(faces)>c['maximum_triangles']:
                raise ValueError('Actual cumulative construction exceeds unchanged global triangle cap')
            used,inverse=np.unique(faces,return_inverse=True); compact=inverse.reshape(-1,3)
            local=np.array([point_local[int(i)] for i in used]); xy=local[:,:2]
            world=np.array([origin+np.r_[p[:2]+offset,0.]@basis for p in local])
            desired=np.asarray(target(branch,world),float)
            if desired.shape!=(len(used),) or not np.isfinite(desired).all():
                raise ValueError('Soft design reference missing; no cross-branch or zero-height fill')
            fixed_values={j:float(local[j,2]) for j,i in enumerate(used) if fixed[int(i)]}
            lower=upper=None
            if bounds is not None:lower,upper=bounds(branch,world)
            if len(faces)>c['maximum_component_triangles']:
                raise ValueError('Connected construction exceeds bounded component solve budget; partition through shared interfaces first')
            constraint_world=world.copy()
            # Preserve exact original anchor coordinates at the finite 3D
            # constraint boundary; subtract/add chart offsets need not round
            # back to the same binary representation of an immutable point.
            for j,i in enumerate(used):
                if protected[int(i)]:constraint_world[j]=vertices[int(i)]
            extra=None if linear_constraints is None else linear_constraints(branch,constraint_world,compact)
            z,fit=solve_facets(xy,compact,desired,fixed_values,lower,upper,
                maximum_grade=min(r['maximum_grade'] for r in domains),time_limit_seconds=c['lp_seconds'],extra_linear=extra)
            fit.update(branch_id=branch,iteration=iteration)
            history.append(fit)
            if z is None:
                reason=('Optimization budget exhausted before design accuracy qualification'if fit.get('solver_status')==1
                    else'Joint finite boundary/cap/gradient construction is unqualified in this declared chart')
                return unfinished_preview(reason)
            for j,i in enumerate(used):
                i=int(i); point_local[i][2]=z[j]
                if not protected[i]:vertices[i]=origin+np.r_[local[j,:2]+offset,z[j]]@basis
            # Finite field-error samples guide conforming disposable interior
            # edge refinement. The pre-established common boundary stays fixed.
            centers=np.array([point_local[int(i)] for i in faces.ravel()]).reshape(-1,3,3).mean(1)
            world_centers=origin+np.c_[centers[:,:2]+offset,np.zeros(len(centers))]@basis
            target_centers=np.asarray(target(branch,world_centers),float)
            if not np.isfinite(target_centers).all():raise ValueError('Missing interior design data')
            bad=abs(target_centers-centers[:,2])>c['target_error_m']
            fit['maximum_centroid_design_error_m']=float(np.max(abs(target_centers-centers[:,2]),initial=0))
            fit['soft_landscape_fit_is_hard_gate']=c['soft_fit_is_acceptance']
            last_valid=(np.asarray(vertices,float).copy(),faces.copy(),list(ids),iteration)
            if not c['soft_fit_is_acceptance'] or not bad.any() or iteration==c['maximum_refinement_passes']:break
            if len(face_rows)+len(faces)+2*int(bad.sum())>c['maximum_triangles']:
                raise ValueError('Unchanged global triangle cap exceeded')
            boundary_locked={tuple(sorted(edge)) for edge in segments}
            marked={tuple(sorted((int(a),int(b)))) for face in faces[bad]
                for a,b in zip(face,np.roll(face,-1)) if tuple(sorted((int(a),int(b)))) not in boundary_locked}
            if marked:
                remap={int(old):new for new,old in enumerate(used)}
                newxy,newfaces,_=split_edges(xy,compact,np.zeros(len(compact),int),
                    {tuple(sorted((remap[a],remap[b])))for a,b in marked})
                global_nodes=list(map(int,used))
                global_nodes.extend(node(p) for p in newxy[len(used):])
                faces=np.asarray(global_nodes,int)[newfaces]
            else:
                output=[]
                for j,face in enumerate(faces):
                    if not bad[j]:output.append(face);continue
                    i=node(centers[j,:2]); point_local[i][2]=target_centers[j]
                    a,b,d=map(int,face);output.extend(((a,b,i),(b,d,i),(d,a,i)))
                faces=np.asarray(output,int)
        if c['soft_fit_is_acceptance'] and bad.any():
            return unfinished_preview('Finite target-error goal not met within adaptive component budget')
        face_rows.extend(faces.tolist());branch_rows.extend([branch]*len(faces))
    v=np.asarray(vertices,float);t=np.asarray(face_rows,int)
    edges={branch:set() for branch in set(branch_rows)}
    incidence={branch:{} for branch in set(branch_rows)}
    for f,branch in zip(t,branch_rows):
        for a,b in zip(f,np.roll(f,-1)):
            edge=tuple(sorted((int(a),int(b))));edges[branch].add(edge)
            incidence[branch][edge]=incidence[branch].get(edge,0)+1
    overincident=[{'branch_id':branch,'edge':[ids[a],ids[b]],'incidence':count}
        for branch,counts in incidence.items() for (a,b),count in counts.items() if count>2]
    if overincident:
        return None,{'schema':'nsjt-boundary-first-construction/2','construction_qualified':False,
            'failed_invariant':'Generated common complex has nonmanifold edges','edges':overincident,'native_ready':False}
    missing=[{'branch_id':branch,'edge':[ids[a],ids[b]]} for branch,(a,b) in sorted(set(required)) if (a,b) not in edges[branch]]
    required_set=set(required)
    new_open=[{'branch_id':branch,'edge':[ids[a],ids[b]]} for branch,counts in incidence.items()
        for (a,b),count in counts.items() if count==1 and (branch,(a,b))not in required_set]
    if new_open:
        return None,{'schema':'nsjt-boundary-first-construction/2','construction_qualified':False,
            'failed_invariant':'Actual triangulation leaves an unassigned internal open edge','edges':new_open,'native_ready':False}
    # Export an actual mesh only if every required common edge survives CDT.
    if missing:
        return None,{'schema':'nsjt-boundary-first-construction/2','construction_qualified':False,
            'failed_invariant':'Triangulation omitted a required explicit common edge','missing_edges':missing,
            'fit_history':history,'native_ready':False}
    result={'vertices':v,'triangles':t,'branch_ids':np.array(branch_rows),'vertex_ids':np.array(ids)}
    report={'schema':'nsjt-boundary-first-construction/2','construction_qualified':True,
        'interface_graph_sha256':document['contract_sha256'],'surface_registry_sha256':document['surface_registry_sha256'],
        'vertices':len(v),'triangles':len(t),'fit_history':history,'missing_required_edges':[],
        'protected_vertices_exact':all(np.array_equal(v[i],nodes[i]['xyz']) for i in range(len(nodes)) if nodes[i]['protected']),
        'qualification_scope':'Finite common-boundary topology, constrained chart fitting and sampled design accuracy only',
        'fitting_policy':{'historical_generated_shape_is_immutable':False,
            'sampled_soft_fit_is_acceptance':c['soft_fit_is_acceptance'],
            'soft_target_error_m':c['target_error_m'],
            'hard_constraints':['shared finite interfaces','protected XYZ','declared facet grade','explicit finite lower/upper caps'],
            'landscape_acceptance':'Requires separate visible continuity and physical-clearance evidence'},
        'remaining_gates':['source/Forest/vehicle clearance','physical ownership','meaningful visual coverage','actual serialized partitions'],
        'native_ready':False,'original_geometry_changed':False}
    return result,report


def generate(output,context_path,constraint_path=None,coverage_path=None,config=None):
    """Production V2 requires the semantic registry and common boundary graph."""
    from p40_interfaces import CommonBoundaryGraph
    from p40_surfaces import SurfaceRegistry
    from nsjt_paths import retained_path
    cfg=dict(config or {}); context=load(context_path)
    if context.get('schema')!='nsjt-p40-landscape-context/2':
        raise ValueError('Projection-only legacy context is not qualified V2 soil ownership')
    if not cfg.get('interface_contract') or not cfg.get('design_reference'):
        raise ValueError('V2 requires explicit common interfaces and branch-qualified soft design reference')
    registry_path=retained_path(context['semantic_surface_registry'])
    registry=SurfaceRegistry.read(registry_path.parent)
    contract=load(cfg['interface_contract']); graph=CommonBoundaryGraph.from_contract(contract)
    if contract['surface_registry_sha256']!=registry.contract()['contract_sha256']:
        raise ValueError('Boundary graph refers to another semantic registry')
    from p40r3_domains import BranchSoilSampler
    reference=np.load(cfg['design_reference']); sampler=BranchSoilSampler(reference['vertices'],reference['triangles'],reference['branch_ids'])
    if any(row['frame']['basis']!=np.eye(3).tolist() or row['frame']['origin']!=[0.,0.,0.] for row in contract['domains']):
        raise ValueError('This scalar design-reference adapter requires world-XYZ charts; explicit chart design data required for finite 3D banks')
    def target(branch,world):
        answer=sampler.sample(world[:,:2],[branch]*len(world))
        if not answer['valid'].all():raise ValueError('Soft design branch missing or ambiguous')
        return answer['z']
    geometry,report=construct_from_boundaries(graph,target,config=cfg.get('construction'))
    output=Path(output)
    if output.exists():raise ValueError('Fresh V2 construction output required')
    output.mkdir(parents=True);save(output/'construction.json',report)
    save(output/'interface_graph.json',contract)
    if geometry is not None:
        name='regional_geometry.npz'if report['construction_qualified']else'engineering_preview.npz'
        np.savez_compressed(output/name,**geometry)
    return report


def regression_constructions(inputs,output):
    """Replay real boundary fixtures through the production constructor.

    No old interior topology is adopted. A failed representative gate stops
    regional promotion, environment generation and standalone packaging.
    """
    import shutil
    from p40_interfaces import CommonBoundaryGraph
    from p40_fixture_inputs import FiniteDesignReference
    from nsjt_paths import retained_path
    inputs,output=Path(inputs),Path(output)
    if output.exists():raise ValueError('Fresh representative construction output required')
    output.mkdir(parents=True);version=output/'execution_code';version.mkdir()
    pins={}
    for path in sorted(set([Path(__file__),*Path(__file__).parent.glob('p40*.py'),Path(__file__).parent/'nsjt_paths.py'])):
        shutil.copyfile(path,version/path.name);pins[str(path)]=sha(path)
    regression_config=ROOT/'configs/p40_v2_regressions.json'
    shutil.copyfile(regression_config,version/regression_config.name);pins[str(regression_config)]=sha(regression_config)
    source=load(inputs/'receipt.json');receipt={'schema':'nsjt-terrain-v2-representative-construction/2',
        'input_receipt_sha256':sha(inputs/'receipt.json'),'execution_code':pins,'cases':[],
        'source_or_frozen_road_changed':False,'native_ready':False,'complete_zip_created':False}
    for case in source['cases']:
        name=case['id'];folder=inputs/name;out=output/name;out.mkdir()
        input_pins={str(p):sha(p)for p in folder.iterdir()if p.is_file()}
        start=time.perf_counter()
        if not (folder/'interface_graph.json').is_file():
            result={'construction_qualified':False,'failed_invariant':case['topology']['failed_invariant'],
                'practical_consequence':case['topology'].get('practical_consequence'),'native_ready':False}
        else:
            try:
                graph=CommonBoundaryGraph.from_contract(load(folder/'interface_graph.json')).editable_successor()
                simplification=graph.simplify_generated_chains(maximum_deviation_m=1e-4)
                document=graph.seal();save(out/'interface_graph.json',document)
                save(out/'generated_boundary_simplification.json',simplification)
                cloud=np.load(folder/'soft_design_samples.npz');branch=str(cloud['branch_id'])
                historical=retained_path(case['historical_input'],case['historical_sha256'])
                with np.load(historical)as a:
                    config=load(regression_config)
                    selection=next(row['role_selector'] for row in config['cases'] if row['id']==name)
                    target=FiniteDesignReference(a['vertices'],a['triangles'][a['roles']==selection],branch)
                geometry,result=construct_from_boundaries(graph,target,config={'maximum_refinement_passes':6})
                result['soft_design_reference']={'path':str(historical),'sha256':case['historical_sha256'],
                    'use':'Finite historical design queries only; connectivity not prescribed to new mesh',
                    'unusable_soft_facet_ids':target.unusable_soft_facet_ids,
                    'physical_support_authority':False,'maximum_design_extension_m':target.extension}
                if geometry is not None:
                    geometry_filename='geometry.npz'if result['construction_qualified']else'engineering_preview.npz'
                    np.savez_compressed(out/geometry_filename,**geometry)
                    result['geometry_file']=geometry_filename;result['geometry_sha256']=sha(out/geometry_filename)
            except (ValueError,np.linalg.LinAlgError)as error:
                result={'construction_qualified':False,'failed_invariant':str(error),'native_ready':False,
                    'exception_type':type(error).__name__,'no_tolerance_or_density_waiver':True}
        result.update(id=name,input_hashes=input_pins,elapsed_seconds=time.perf_counter()-start)
        if any(sha(p)!=pin for p,pin in input_pins.items()):raise ValueError('Frozen boundary fixture changed during construction')
        save(out/'construction.json',result);receipt['cases'].append(result)
    receipt['representative_constructions_passed']=all(r['construction_qualified']for r in receipt['cases'])
    receipt['regional_promotion']='Requires physical/clearance/export qualification'if receipt['representative_constructions_passed']else'Blocked by actual representative construction'
    if any(sha(p)!=pin for p,pin in pins.items()):raise ValueError('Construction code changed during execution')
    save(output/'receipt.json',receipt)
    return receipt


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--context',type=Path)
    p.add_argument('--constraints',type=Path);p.add_argument('--coverage',type=Path);p.add_argument('--config',type=Path)
    p.add_argument('--regression-inputs',type=Path);p.add_argument('--legacy-projection-evidence',action='store_true');a=p.parse_args()
    if a.regression_inputs:r=regression_constructions(a.regression_inputs,a.output)
    elif a.context:r=(legacy_generate if a.legacy_projection_evidence else generate)(a.output,a.context,a.constraints,a.coverage,None if a.config is None else load(a.config))
    else:p.error('--context or --regression-inputs required')
    print(json.dumps({k:r[k]for k in ('construction_qualified','representative_constructions_passed','regional_promotion','native_ready')if k in r}))
