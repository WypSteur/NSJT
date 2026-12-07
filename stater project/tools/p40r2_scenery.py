"""Local generated-terrain fitting using retained source-contact evidence.

Original shapes and placements are read-only.  Regions, rather than individual
triangle pairs, receive explicit generated-only clearance envelopes.  XY
coverage and topology are retained; protected interface vertices reject a
conflicting fit.  A successful local fit is not full-world clearance acceptance.
"""
from __future__ import annotations
import argparse,collections,copy,hashlib,json,zipfile
from pathlib import Path
import numpy as np
import shapely
from scipy.spatial import cKDTree
from p40r_clearance import (DATA,BASE,BASE_SHA,load,save,sha,lines,
    payload_triangles,source_obstacles,actual_points,TerrainIndex,classify_contact)

PAIRS=DATA/'p40r/clearance_seed05_attribution01/pairs.json'
CRITICAL={'transverse interior/interior crossing','coplanar positive-area overlap'}
STRONG=['p24_akina_2ad2b3a425b128266a0d','p24_akina_e4e9712cbb408139ee92',
 'levels/not_so_japan_toge/forest/NSJT_FOREST_TYPE_2a9d1bfc387db6fe73319629e677e92c8cdad2f2e08514e49f9e4771b6145c54.forest4.json:230']

def group_regions(pairs,vertices,triangles):
    """Connected contacted facets per source consumer/declared source node.

    Shared generated vertices connect physical neighborhoods.  Different source
    detail nodes are kept distinct and taxonomy counts retained, not collapsed
    into a claim that every closed-set contact is an unintended penetration.
    """
    v,t=np.asarray(vertices),np.asarray(triangles);buckets=collections.defaultdict(list)
    for row in pairs:
        part=row.get('part')or{};node=tuple(part.get('node_path')or[part.get('node','')])
        buckets[(row['source'],row['kind'],node)].append(row)
    result=[]
    for (consumer,kind,node),rows in sorted(buckets.items()):
        faces=sorted({int(r['generated_face'])for r in rows})
        if any(f<0 or f>=len(t)for f in faces):raise ValueError('Contact facet does not exist in retained terrain')
        parent={f:f for f in faces};owner={}
        def find(x):
            while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
            return x
        def union(a,b):
            a,b=find(a),find(b)
            if a!=b:parent[max(a,b)]=min(a,b)
        for face in faces:
            for vertex in t[face]:
                vertex=int(vertex)
                if vertex in owner:union(face,owner[vertex])
                else:owner[vertex]=face
        components=collections.defaultdict(list)
        for row in rows:components[find(int(row['generated_face']))].append(row)
        for component in components.values():
            ids=sorted({int(r['generated_face'])for r in component});critical=[r for r in component if r['classification']in CRITICAL]
            seed=json.dumps([consumer,node,ids],separators=(',',':')).encode();points=v[t[ids]].reshape(-1,3)
            result.append({'id':'p40r2_region_'+hashlib.sha256(seed).hexdigest()[:20],
              'consumer':consumer,'kind':kind,'source_node_path':list(node),
              'generated_faces':ids,'source_facets':sorted({int(r['source_facet'])for r in component}),
              'critical_generated_faces':sorted({int(r['generated_face'])for r in critical}),
              'critical_source_facets':sorted({int(r['source_facet'])for r in critical}),
              'contact_counts':dict(collections.Counter(r['classification']for r in component)),
              'bounds_m':[points.min(0).tolist(),points.max(0).tolist()],
              'interpretation':'All-declared-detail geometry; ordinary shared/T/root contacts and source alpha/LOD semantics remain distinct.'})
    return result

class SourceCache:
    def __init__(self):
        if sha(BASE)!=BASE_SHA:raise ValueError('Accepted original world changed')
        self.archive=zipfile.ZipFile(BASE);self.scene={r['id']:r for r in source_obstacles(self.archive)}
        self.defs=json.loads(self.archive.read('levels/not_so_japan_toge/art/forest/managedItemData.json'))
        self.cache={};self.local={};self.forest={}
    def close(self):self.archive.close()
    def semantic_registry(self,reviewed_roles=(),*,consumers=None,names=None):
        """One reviewed finite contract for construction/clearance consumers.

        Cached all-detail payloads remain conservative candidates. Registration
        cannot infer soil authority from a filename, AABB or material name.
        """
        from p40_surfaces import SurfaceRegistry
        return SurfaceRegistry.from_source_cache(self,reviewed_roles,consumers=consumers,names=names)
    def get(self,consumer):
        if consumer in self.cache:return self.cache[consumer]
        if consumer in self.scene:
            source=self.scene[consumer];r=source['record'];path=r['shapeName'];kind='original_scene'
        else:
            member,ordinal=consumer.rsplit(':',1)
            if member not in self.forest:self.forest[member]=lines(self.archive.read(member))
            r=self.forest[member][int(ordinal)-1];path=self.defs[r['type']]['shapeFile'];kind='original_forest';source={}
        if path not in self.local:self.local[path]=payload_triangles(self.archive.read(path.lstrip('/')))
        local,meta=self.local[path]
        if kind=='original_scene':world=actual_points(local.reshape(-1,3),r).reshape(-1,3,3)
        else:world=local@np.asarray(r['rotationMatrix']).reshape(3,3)*r['scale']+r['pos']
        result={'triangles':world,'metadata':meta,'record':r,'kind':kind,'shape':path,'provenance':source.get('provenance')}
        self.cache[consumer]=result;return result

def correction_envelopes(regions,vertices,triangles,sources,consumers=None,clearance=.025,blend=25.,forest_root_band=.05):
    """Create bounded generated-design envelopes, preserving source identity.

    For a scene region, its cap is below the lowest actual source vertex of
    the participating critical facets.  This is a conservative local clearance
    design, not an inferred solid or a replacement for source geometry.  Forest
    cap follows the original plant's local root plane, retaining normal shallow
    root contact.  Exact facet contacts are independently rechecked afterward.
    """
    v,t=np.asarray(vertices),np.asarray(triangles);answer=[]
    for region in regions:
        if consumers is not None and region['consumer']not in consumers:continue
        if not region['critical_generated_faces']:continue
        source=sources.get(region['consumer']);r=source['record']
        core=shapely.union_all(shapely.polygons(v[t[region['critical_generated_faces']],:2]))
        if core.is_empty:raise ValueError('Empty actual-contact correction core')
        if source['kind']=='original_forest':
            rotation=np.asarray(r['rotationMatrix']).reshape(3,3);up=rotation[2];up=up/np.linalg.norm(up)
            if up[2]<=.2:raise ValueError('Unsupported near-horizontal original root plane')
            cap={'kind':'original_local_root_plane','origin':r['pos'],'up':up.tolist(),'permitted_local_height_m':forest_root_band}
        else:
            facets=source['triangles'][region['critical_source_facets']]
            cap={'kind':'below_actual_contact_facets','z_m':float(facets[:,:,2].min()-clearance),'clearance_m':clearance,
              'actual_source_facet_minimum_z_m':float(facets[:,:,2].min())}
        answer.append({'id':region['id'],'consumer':region['consumer'],'kind':source['kind'],
          'core':core,'blend_m':float(blend),'cap':cap,'source_facets':region['critical_source_facets'],
          'source_shape':source['shape'],'source_provenance':source['provenance'],
          'seed_parent_faces':region['critical_generated_faces'],'contact_counts_before':region['contact_counts']})
    return answer

def cap_heights(envelope,xy):
    c=envelope['cap'];xy=np.asarray(xy)
    if c['kind']=='below_actual_contact_facets':return np.full(len(xy),c['z_m'])
    origin=np.asarray(c['origin']);up=np.asarray(c['up'])
    return origin[2]+(c['permitted_local_height_m']-(xy-origin[:2])@up[:2])/up[2]

def correction_constraints(envelopes):
    return [{**{k:v for k,v in e.items()if k!='core'},'core_geojson':shapely.to_geojson(e['core']),
             'generated_design_only':True}for e in envelopes]

def correct_geometry(vertices,triangles,envelopes,protected_vertices=None,max_generated_slope_degrees=50.,protected_tolerance=1e-6):
    """Same-XY/topology downward fit with explicit protected-vertex rejection.

    Regions are applied deterministically.  Existing slope over the design cap
    may remain but cannot worsen.  No component is partially accepted after a
    failed interface/slope test.  Coverage is unchanged exactly, not patched by
    deleting scenery or introducing generic support floors.
    """
    v=np.asarray(vertices,float).copy();t=np.asarray(triangles,int);initial=v.copy()
    protected=np.zeros(len(v),bool)if protected_vertices is None else np.asarray(protected_vertices,bool)
    if len(protected)!=len(v):raise ValueError('Protected vertex mask length mismatch')
    points=shapely.points(v[:,:2]);ledger=[]
    def slope(a):
        n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);return np.degrees(np.arctan2(np.linalg.norm(n[:,:2],axis=1),abs(n[:,2])))
    for e in sorted(envelopes,key=lambda e:e['id']):
        distance=shapely.distance(points,e['core']);active=distance<e['blend_m'];ids=np.flatnonzero(active)
        cap=cap_heights(e,v[ids,:2]);s=np.clip(distance[ids]/e['blend_m'],0,1);weight=1-(6*s**5-15*s**4+10*s**3)
        z=np.minimum(v[ids,2],v[ids,2]+weight*(cap-v[ids,2]));delta=v[ids,2]-z;changed=ids[delta>1e-10]
        record={'id':e['id'],'consumer':e['consumer'],'candidate_vertices':len(ids),'vertices_requiring_change':len(changed),
          'maximum_downward_displacement_m':float(delta.max())if len(delta)else 0.,'source_geometry_changed':False,
          'cap':e['cap'],'core_area_m2':float(e['core'].area),'blend_m':e['blend_m']}
        conflict=ids[protected[ids]&(delta>protected_tolerance)]
        if len(conflict):
            record.update(status='Rejected protected interface conflict',protected_conflict_count=len(conflict),protected_conflict_examples=v[conflict[:12]].tolist());ledger.append(record);continue
        trial=v.copy();trial[ids,2]=z;faces=np.flatnonzero(np.any(np.isin(t,changed),axis=1))if len(changed)else np.empty(0,int)
        before=slope(v[t[faces]]);after=slope(trial[t[faces]])
        worsened=(after>max_generated_slope_degrees+1e-8)&(after>before+1e-8)
        record.update(affected_triangles=len(faces),maximum_slope_before_degrees=float(before.max())if len(before)else 0.,maximum_slope_after_degrees=float(after.max())if len(after)else 0.)
        if np.any(worsened):record.update(status='Rejected generated slope limit',slope_violations=int(worsened.sum()))
        else:v=trial;record['status']='Applied generated-only local fit'
        ledger.append(record)
    if not np.array_equal(v[:,:2],initial[:,:2])or not np.array_equal(v[protected],initial[protected]):raise ValueError('Coverage/protected interface regression')
    return v,t.copy(),{'regions':ledger,'vertices_changed':int(np.sum(v[:,2]!=initial[:,2])),
      'xy_coverage_unchanged':True,'topology_unchanged':True,'protected_vertices_unchanged':True,'source_placements_changed':0,
      'gate':'Requires actual consumer and neighbor clearance; ordinary roots/shared contacts independently attributed'}

def recheck_consumers(vertices,triangles,consumers,sources):
    index=TerrainIndex(vertices,triangles);answer=[]
    for key in consumers:
        source=sources.get(key);row=source['record'];frame=None
        if source['kind']=='original_forest':frame={'position':row['pos'],'rotationMatrix':row['rotationMatrix']}
        found=index.compare_triangles(source['triangles'],root_z=row['pos'][2]if frame else None,root_frame=frame,include_all_pairs=True)
        kinds=collections.Counter();above=0
        for si,gi in found['all_contact_pairs']:
            info=classify_contact(source['triangles'][si],index.tri[gi]);kinds[info['classification']]+=1
            if frame and info.get('witnesses'):
                local=(np.asarray(info['witnesses'])-row['pos'])@np.linalg.inv(np.asarray(row['rotationMatrix']).reshape(3,3))
                above+=int(local[:,2].max()>.15)
        answer.append({'consumer':key,'kind':source['kind'],'classification_counts':dict(kinds),
          'above_original_root_band_pairs':above if frame else None,'burial_screen_max_m':found['max_burial_sample_depth_m'],
          'native_active_lod_alpha_and_contact':'Unknown; do not waive actual geometry intrusion'})
    return answer

def native_source_controls(consumers,sources,pairs=None,source_ground=None):
    """Same consumer/facet controls against actual immutable source ground.

    Original contacts elsewhere are not sufficient: retain exact facet matches,
    nearest original-contact segment distances and a separate collision-node
    count.  This establishes what is source-native, never an automatic waiver
    for an additional generated intersection.
    """
    pairs=load(PAIRS)if pairs is None else pairs
    if source_ground is None:source_ground=np.load(DATA/'p40/context01/boundaries.npz')['source_triangles']
    idx=TerrainIndex(source_ground.reshape(-1,3),np.arange(len(source_ground)*3).reshape(-1,3));answers=[]
    for consumer in consumers:
        source=sources.get(consumer);original=source['triangles'];new=[r for r in pairs if r['source']==consumer and r['classification']in CRITICAL]
        facets=sorted({r['source_facet']for r in new});found=idx.compare_triangles(original[facets],burial_screen=False,include_all_pairs=True)
        controls=collections.defaultdict(list);counts=collections.Counter();max_root=None
        for si,gi in found['all_contact_pairs']:
            si=facets[si];info=classify_contact(original[si],idx.tri[gi]);counts[info['classification']]+=1
            if info.get('witnesses'):controls[si].append(np.asarray(info['witnesses'],float))
            if source['kind']=='original_forest'and info.get('witnesses'):
                r=source['record'];local=(np.asarray(info['witnesses'])-r['pos'])@np.linalg.inv(np.asarray(r['rotationMatrix']).reshape(3,3))
                value=float(local[:,2].max());max_root=value if max_root is None else max(max_root,value)
        matches=[];collision_new=0
        for row in new:
            part=row.get('part')or{};is_collision=any(str(n).lower().startswith('colmesh')for n in part.get('node_path',[]));collision_new+=int(is_collision)
            witnesses=np.asarray(row.get('witnesses',[]),float);curves=controls.get(row['source_facet'],[]);distances=[]
            if len(witnesses)and curves:
                for p in witnesses:
                    candidates=[]
                    for curve in curves:
                        if len(curve)==1:candidates.append(float(np.linalg.norm(p-curve[0])));continue
                        # Every convex contact witness set spans one segment
                        # (or coplanar polygon); all witness chords are actual
                        # contact subsets of the same original facet pair.
                        for a in curve:
                            for b in curve:
                                d=b-a;den=d@d;u=np.clip((p-a)@d/den,0,1)if den>1e-20 else 0.
                                candidates.append(float(np.linalg.norm(p-a-u*d)))
                    distances.append(min(candidates))
            matches.append({'generated_face':row['generated_face'],'source_facet':row['source_facet'],
              'source_node_path':part.get('node_path'),'same_original_facet_contact_exists':bool(curves),
              'nearest_original_contact_distance_min_m':min(distances)if distances else None,
              'nearest_original_contact_distance_max_m':max(distances)if distances else None,
              'original_collision_node':is_collision})
        answers.append({'consumer':consumer,'generated_critical_pairs':len(new),'original_same_facet_contact_counts':dict(counts),
          'generated_pairs_with_same_facet_source_control':sum(r['same_original_facet_contact_exists']for r in matches),
          'generated_collision_node_pairs':collision_new,'original_same_facet_max_local_up_height_m':max_root,
          'matches':matches,'interpretation':'Exact original same-facet contact is a control; nonzero extension distance remains a generated increment. Alpha/LOD/native contact Unknown; not an automatic penetration waiver.'})
    return answers

def coplanar_collision_ownership(vertices,triangles,sources,consumers,collision_enabled=None,tolerance=1e-7):
    """Conform generated faces and delegate exact coplanar collider overlap.

    Only an original hidden-render, explicit Visible Mesh Final consumer with
    one declared source node qualifies.  Generated render coverage remains;
    its precisely supported overlapping patch becomes noncolliding because
    the unchanged original physical surface owns that patch.  This does not
    disable collision around transverse penetrations or inferred source solids.
    """
    from p40r2_ownership import _parts,_barycentric,_densify_polygon
    v=np.asarray(vertices,float);t=np.asarray(triangles,int);gen=v[t];polys=shapely.polygons(gen[:,:,:2]);tree=shapely.STRtree(polys)
    enabled=np.ones(len(t),bool)if collision_enabled is None else np.asarray(collision_enabled,bool)
    if len(enabled)!=len(t):raise ValueError('Collision ledger length mismatch')
    claims=collections.defaultdict(list);source_reports=[]
    gn=np.cross(gen[:,1]-gen[:,0],gen[:,2]-gen[:,0]);gn/=np.linalg.norm(gn,axis=1)[:,None]
    for consumer in consumers:
        source=sources.get(consumer);record=source['record'];nodes={tuple(p['node_path'])for p in source['metadata']['geometry_parts']}
        if source['kind']!='original_scene'or record.get('isRenderEnabled')is not False or record.get('collisionType')!='Visible Mesh Final':raise ValueError('Source collision ownership requires explicit original hidden-render collider')
        if len(nodes)!=1:raise ValueError('Multiple source detail nodes require verified native final-detail disposition')
        src=source['triangles'];sn=np.cross(src[:,1]-src[:,0],src[:,2]-src[:,0]);length=np.linalg.norm(sn,axis=1)
        usable=(length>1e-12)&(abs(sn[:,2])>.8*length);ids=np.flatnonzero(usable);sp=shapely.polygons(src[ids,:,:2]);st=shapely.STRtree(sp);pairs=st.query(polys,predicate='intersects');area=0.;facets=set()
        for gi,sj in zip(*pairs):
            si=int(ids[sj]);normal=sn[si]/length[si]
            if np.linalg.norm(np.cross(gn[gi],normal))>1e-8 or np.max(abs((gen[gi]-src[si,0])@normal))>1e-6:continue
            piece=polys[gi].intersection(sp[sj])
            if piece.area<=1e-10:continue
            claims[int(gi)].append((consumer,si,piece,sp[sj]));area+=piece.area;facets.add(si)
        source_reports.append({'consumer':consumer,'shape':source['shape'],'source_collisionType':record['collisionType'],'source_isRenderEnabled':False,'declared_source_nodes':[list(x)for x in nodes],
          'source_facets':sorted(facets),'raw_claim_area_m2':float(area),'policy':'Exact actual original supporting collider owns only its coplanar overlap; generated render retained, generated collision removed. Native ground contact acceptance remains separate.'})
    if not claims:return {'vertices':v.copy(),'triangles':t.copy(),'collision_enabled':enabled.copy(),'collision_owner':['']*len(t),'parent_triangle':np.arange(len(t)),
      'report':{'source_claims':source_reports,'delegated_projected_area_m2':0.,'surface_coverage_preserved':True,'new_generated_vertices':0}}
    pieces={};cutpoints=[];claimed_total=0.
    for face,rows in claims.items():
        byconsumer=collections.defaultdict(list)
        # Use the original collider polygon for one direct Boolean operation.
        # Subtracting a previously rounded intersection from its parent can
        # create near-zero retraced spikes along almost coincident edges.
        for consumer,_,_,poly in rows:byconsumer[consumer].append(poly)
        unions={k:shapely.union_all(p)for k,p in byconsumer.items()};names=sorted(unions)
        for i,k in enumerate(names):
            for other in names[:i]:
                if unions[k].intersection(unions[other]).area>1e-10:raise ValueError('Overlapping original collider claims require typed equivalence evidence')
        allclaimed=shapely.union_all(list(unions.values()));claimed_total+=polys[face].intersection(allclaimed).area
        pieces[face]=[(p,'')for p in _parts(polys[face].difference(allclaimed))]
        for name,poly in unions.items():pieces[face].extend((p,name)for p in _parts(polys[face].intersection(poly)))
        for poly,_ in pieces[face]:cutpoints.extend(shapely.get_coordinates(poly))
    cutpoints=np.unique(np.asarray(cutpoints),axis=0);ptree=shapely.STRtree(shapely.points(cutpoints));touched=set(claims)
    touched.update(map(int,tree.query(shapely.points(cutpoints),predicate='dwithin',distance=tolerance)[1]))
    original_tree=cKDTree(v);extra=[];faces=[];flags=[];owners=[];parents=[];max_error=0.;max_snap=0.
    def densify_claim(poly,parent):
        # Propagate cuts only along an original parent edge.  Boolean-internal
        # edges already share their exact endpoints; inserting nearby points
        # there can manufacture a microscopic backtracking spike.
        def ring(coords):
            coords=np.asarray(coords);answer=[]
            for a,b in zip(coords[:-1],coords[1:]):
                d=b-a;den=d@d;insert=[(0.,a)]
                if den<=1e-24:continue
                original=False
                for p,q in zip(parent[:,:2],np.roll(parent[:,:2],-1,axis=0)):
                    edge=q-p;length=np.linalg.norm(edge)
                    da,db=a-p,b-p
                    if length and max(abs(edge[0]*da[1]-edge[1]*da[0]),abs(edge[0]*db[1]-edge[1]*db[0]))/length<=1e-9:original=True;break
                if original:
                    for j in ptree.query(shapely.LineString([a,b]),predicate='dwithin',distance=1e-9):
                        point=cutpoints[j];u=float((point-a)@d/den);foot=a+u*d
                        if 1e-10<u<1-1e-10 and np.linalg.norm(point-foot)<=1e-9:insert.append((u,foot))
                for _,p in sorted(insert,key=lambda x:x[0]):
                    if not answer or np.linalg.norm(p-answer[-1])>1e-9:answer.append(p)
            if answer:answer.append(answer[0])
            return answer
        return shapely.Polygon(ring(poly.exterior.coords),[ring(r.coords)for r in poly.interiors])
    def add(point):
        nonlocal max_snap
        gap,i=original_tree.query(point)
        if gap<=tolerance:max_snap=max(max_snap,float(gap));return int(i)
        for j,q in enumerate(extra):
            gap=np.linalg.norm(point-q)
            if gap<=tolerance:max_snap=max(max_snap,float(gap));return len(v)+j
        extra.append(point.copy());return len(v)+len(extra)-1
    for i,face in enumerate(t):
        if i not in touched:faces.append(face.tolist());flags.append(bool(enabled[i]));owners.append('');parents.append(i);continue
        for poly,sourceowner in pieces.get(i,[(polys[i],'')]):
            dense=densify_claim(poly,gen[i])if i in claims else _densify_polygon(poly,cutpoints,ptree,tolerance)
            if not dense.is_valid:raise ValueError('Invalid collision-ownership conformance polygon: '+str(i)+' '+str(poly.area)+' '+shapely.is_valid_reason(dense)+' '+dense.wkt)
            for piece in shapely.get_parts(shapely.constrained_delaunay_triangles(dense)):
                if piece.area<=1e-12:continue
                xy=np.asarray(piece.exterior.coords)[:-1];zz=_barycentric(xy,gen[i]);ids=[add(np.r_[p,z])for p,z in zip(xy,zz)]
                if len(set(ids))<3:raise ValueError('Collision-ownership split collapsed')
                xyz=np.asarray([v[j]if j<len(v)else extra[j-len(v)]for j in ids]);n=np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])
                if n@gn[i]<0:ids.reverse()
                max_error=max(max_error,float(np.max(abs((xyz-gen[i,0])@gn[i]))));faces.append(ids);flags.append(bool(enabled[i])and not bool(sourceowner));owners.append(sourceowner);parents.append(i)
    nv=np.r_[v,np.asarray(extra).reshape(-1,3)];nt=np.asarray(faces,int);area_before=float(shapely.area(polys).sum());area_after=float(shapely.area(shapely.polygons(nv[nt,:2])).sum())
    if abs(area_before-area_after)>1e-6:raise ValueError('Collision ownership changed terrain render coverage')
    return {'vertices':nv,'triangles':nt,'collision_enabled':np.asarray(flags,bool),'collision_owner':owners,'parent_triangle':np.asarray(parents,int),
      'report':{'schema':'nsjt-p40r2-source-collider-ownership/1','source_claims':source_reports,'delegated_projected_area_m2':float(claimed_total),
        'generated_triangles_before':len(t),'generated_triangles_after':len(nt),'new_generated_vertices':len(extra),'conformed_parent_faces':len(touched),
        'source_owned_render_only_faces':sum(bool(x)for x in owners),'render_area_before_m2':area_before,'render_area_after_m2':area_after,
        'surface_coverage_preserved':True,'maximum_plane_error_m':max_error,'maximum_coordinate_snap_m':max_snap,
        'source_payload_changed':False,'physics_owner':'Original declared source collider; native contact/ground-model behavior Unknown until test'}}

def build(output,terrain=None,consumers=None,protect_boundary=True):
    output=Path(output);terrain=Path(terrain or DATA/'p40r/terrain_seed05/regional_geometry.npz')
    if output.exists():raise ValueError('Fresh scenery correction output required')
    a=np.load(terrain);v,t=a['vertices'],a['triangles'];regions=group_regions(load(PAIRS),v,t);sources=SourceCache();consumers=consumers or STRONG
    try:
        envelopes=correction_envelopes(regions,v,t,sources,consumers)
        edges=np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1);unique,count=np.unique(edges,axis=0,return_counts=True);protected=np.zeros(len(v),bool)
        if protect_boundary:protected[np.unique(unique[count==1])]=True
        before=recheck_consumers(v,t,consumers,sources);new,nt,ledger=correct_geometry(v,t,envelopes,protected)
        after=recheck_consumers(new,nt,consumers,sources)
        output.mkdir(parents=True);np.savez_compressed(output/'geometry.npz',vertices=new,triangles=nt)
        save(output/'regions.json',regions);save(output/'constraints.json',correction_constraints(envelopes));save(output/'fit_ledger.json',ledger)
        result={'schema':'nsjt-p40r2-regional-source-scenery-fit/1','terrain_sha256':sha(terrain),'contacts_sha256':sha(PAIRS),'baseline_sha256':BASE_SHA,
          'source_geometry_and_placements_changed':False,'old_and_new_coverage_identical':True,'source_consumers':consumers,'physical_regions':len(regions),
          'applied_regions':sum(r['status']=='Applied generated-only local fit'for r in ledger['regions']),
          'rejected_regions':sum(r['status']!='Applied generated-only local fit'for r in ledger['regions']),
          'before':before,'after':after,'native_ready':False,'output_geometry_sha256':sha(output/'geometry.npz')}
        save(output/'result.json',result);return result
    finally:sources.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--terrain',type=Path);a=p.parse_args();print(json.dumps(build(a.output,a.terrain)))
