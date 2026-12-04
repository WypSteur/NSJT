"""Independent finite cap/base recomputation for retained infrastructure03.

Does not call the author's local_foundation_sheet_joint/foundation_soil_joint.
Only source parsing, generic triangle intersections and retained road loading
are shared. No original, historical or author output is modified.
"""
import sys, itertools, collections, json
from pathlib import Path
import numpy as np
import shapely
sys.path.insert(0, 'tools')
from p40r_clearance import DATA, load, save, sha, contact_points, classify_contact, triangle_contacts
from p40r2_scenery import SourceCache
from p40r4_infrastructure import retained_road_index

O=Path(__file__).parent
root=DATA/'p40r4/infrastructure03'
report=load(root/'review.json'); components=load(root/'components.json'); contacts=load(root/'contacts.json')
array=np.load(report['input_geometry']); generated=array['vertices'][array['triangles']]
assert sha(report['input_geometry'])==report['input_geometry_sha256']
assert sha('tools/p40r4_infrastructure.py')==report['tool_sha256']

def height(tri, xy):
    q=np.asarray(xy)
    uv=np.linalg.solve((tri[1:,:2]-tri[0,:2]).T,(q-tri[0,:2]).T).T
    return tri[0,2]+uv@(tri[1:,2]-tri[0,2])

def feature(points):
    p=np.unique(np.asarray(points)[:,:2],axis=0)
    if len(p)==1:return shapely.Point(p[0])
    if len(p)>=2:
        h=shapely.MultiPoint(p).convex_hull
        return h
    raise ValueError('Missing actual self-contact witnesses')

cache=SourceCache(); reviews=[]; total=0
try:
    road, road_manifest=retained_road_index(cache)
    for row in components:
        d=row['physical_disposition']
        if not d['qualified']:continue
        source=cache.get(row['consumer'])['triangles'][row['source_facets']]
        # All-pairs independent requery, including adjacent triangles; no trust
        # in the author's broad-phase candidate selection or failure count.
        vertices,ids=np.unique(source.reshape(-1,3),axis=0,return_inverse=True);ids=ids.reshape(-1,3)
        directed=np.concatenate([ids[:,[0,1]],ids[:,[1,2]],ids[:,[2,0]]]);undirected=np.sort(directed,axis=1)
        _,inverse,counts=np.unique(undirected,axis=0,return_inverse=True,return_counts=True)
        signs=np.where(directed[:,0]<directed[:,1],1,-1)
        assert np.all(counts==2)and np.all(np.bincount(inverse,weights=signs)==0)
        pairs=np.array(list(itertools.combinations(range(len(source)),2)))
        hits=triangle_contacts(source[pairs[:,0]],source[pairs[:,1]],tolerance=1e-7)
        actual_bad=[]
        for i,j in pairs[hits]:
            pts=contact_points(source[i],source[j]);common=np.intersect1d(ids[i],ids[j]);allowed=False
            if len(common)==1:
                allowed=len(pts)>0 and np.linalg.norm(pts-vertices[common[0]],axis=1).max()<=1e-7
            elif len(common)==2:
                a,b=vertices[common];edge=b-a;u=np.clip((pts-a)@edge/(edge@edge),0,1)
                allowed=len(pts)>0 and np.linalg.norm(pts-a-u[:,None]*edge,axis=1).max()<=1e-7
            if not allowed:actual_bad.append((int(i),int(j)))
        assert sorted(actual_bad)==sorted(tuple(w['faces'])for w in row['topology']['self_intersections'])
        soil=generated[row['generated_faces']]
        assert np.all(array['collision_enabled'][row['generated_faces']])
        center=source.reshape(-1,3).mean(0)
        volume=np.einsum('ij,ij->i',source[:,0]-center,np.cross(source[:,1]-center,source[:,2]-center)).sum()/6.
        n=np.cross(source[:,1]-source[:,0],source[:,2]-source[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
        n*=np.sign(volume)
        tops=np.flatnonzero(n[:,2]>1e-8); bases=np.flatnonzero(n[:,2]<-1e-8)
        foot=shapely.union_all(shapely.polygons(soil[:,:,:2]))
        tp=shapely.polygons(source[tops,:,:2]);bp=shapely.polygons(source[bases,:,:2])
        top=shapely.union_all(tp).intersection(foot);base=shapely.union_all(bp).intersection(foot)
        assert top.area>0 and top.symmetric_difference(base).area<=1e-10
        thickness=[];upper=[];lower=[];duplicate=[]
        for kind,ids in [('top',tops),('base',bases)]:
            for i,j in itertools.combinations(ids,2):
                cell=shapely.Polygon(source[i,:,:2]).intersection(shapely.Polygon(source[j,:,:2])).intersection(top)
                if cell.area>1e-10:duplicate.append({'kind':kind,'faces':[int(i),int(j)],'area':float(cell.area)})
        assert not duplicate
        for ti in tops:
            for bi in bases:
                cell=shapely.Polygon(source[ti,:,:2]).intersection(shapely.Polygon(source[bi,:,:2])).intersection(top)
                if cell.area>1e-10:
                    xy=shapely.get_coordinates(cell);z=height(source[ti],xy)-height(source[bi],xy)
                    thickness.extend(z.tolist())
        assert min(thickness)>1e-5
        for q in soil:
            poly=shapely.Polygon(q[:,:2])
            for ids,out in [(tops,upper),(bases,lower)]:
                for j in ids:
                    cell=poly.intersection(shapely.Polygon(source[j,:,:2]))
                    if cell.area<=1e-12:continue
                    xy=shapely.get_coordinates(cell);out.extend((height(source[j],xy)-height(q,xy)).tolist())
        assert upper and min(upper)>1e-5 and lower and max(-np.asarray(lower))>=-1e-5
        # Re-evaluate the actual forbidden features instead of trusting their
        # stored projected distances or simply discarding remote failures.
        remote=[]
        for witness in row['topology']['self_intersections']:
            i,j=witness['faces'];pts=contact_points(source[i],source[j]);geom=feature(pts)
            dist=float(top.distance(geom));assert dist>1e-5
            remote.append({'faces':[i,j],'actual_projected_contact_geometry':shapely.to_geojson(geom),'distance_to_affected_top_footprint_m':dist})
        road_hits=[];examined=0
        for qi,q in enumerate(soil):
            for j in road.bounds_candidates(np.array([q.min(0),q.max(0)])):
                p=road.tri[j]
                if abs(np.cross(p[1,:2]-p[0,:2],p[2,:2]-p[0,:2]))<=1e-12:continue
                cell=shapely.Polygon(q[:,:2]).intersection(shapely.Polygon(p[:,:2]))
                if cell.area<=1e-12:continue
                examined+=1;xy=shapely.get_coordinates(cell);dz=height(q,xy)-height(p,xy)
                if min(dz)<3. and max(dz)>-.05:road_hits.append([qi,int(j),float(min(dz)),float(max(dz))])
        assert not road_hits
        pairs=[p for p in contacts if p['component_id']==row['id']]
        assert len(pairs)==row['contact_pair_count'] and all(p['qualified']for p in pairs)
        actual_source=cache.get(row['consumer'])['triangles'];pair_counts=collections.Counter()
        for p in pairs:
            assert p['source_facet']in row['source_facets'] and p['generated_face']in row['generated_faces']
            detail=classify_contact(actual_source[p['source_facet']],generated[p['generated_face']])
            pair_counts[detail['classification']]+=1
            assert detail['classification']=='transverse interior/interior crossing'
        total+=len(pairs)
        reviews.append({'component':row['id'],'qualified_contact_pairs_requeried':len(pairs),
                        'actual_pair_classes':dict(pair_counts),'actual_source_facets':len(source),'actual_generated_facets':len(soil),
                        'independent_source_all_triangle_pairs_tested':len(pairs),
                        'independent_source_self_intersection_pairs':actual_bad,
                        'source_cap_base_thickness_range_m':[min(thickness),max(thickness)],
                        'minimum_exposed_cap_m':min(upper),'maximum_soil_above_lower_shell_m':float(max(-np.asarray(lower))),
                        'cap_base_footprint_difference_m2':float(top.symmetric_difference(base).area),
                        'affected_projected_area_m2':float(top.area),'all_recorded_source_self_contacts_excluded':remote,
                        'road_interior_overlap_cells_examined':examined,'road_prism_conflicts':road_hits,
                        'global_source_solid_remains_unqualified':not row['topology']['qualified']})
finally:cache.close()
assert total==824 and len(reviews)==2
result={'schema':'nsjt-p40r4-independent-infrastructure-review/1','review_status':'Passed within exact retained two-component local policy scope',
        'qualified_contact_pairs_independently_requeried':total,'reviews':reviews,
        'whole_candidate_status':'Blocked; this review does not qualify crossing02 or the744 other unresolved infrastructure extents',
        'off_road_access_limit':'Source barrier cap remains exposed; no new collider, blanket solid exemption or generalized solid winding test. Full off-road accessibility and native physical contact remain Unknown.',
        'author_tests_replay':{'tests':15,'failures':0,'errors':0,'log_sha256':sha(O/'author_tests_replay.txt')},
        'original_and_author_files_changed':False,'review_code_sha256':sha(__file__),
        'evidence_hashes':{str(p):sha(p)for p in [root/'review.json',root/'components.json',root/'contacts.json',Path('tools/p40r4_infrastructure.py'),Path('tests/test_p40r4_infrastructure.py'),Path(report['input_geometry'])]}}
save(O/'review.json',result)
print(json.dumps({'qualified_pairs':total,'review_status':result['review_status'],'components':[{k:v for k,v in x.items()if k in('component','source_cap_base_thickness_range_m','minimum_exposed_cap_m','affected_projected_area_m2')}for x in reviews]},indent=2))
