"""Independent P3.2 actual-artifact QA. Read sources; write only this QA folder."""
from pathlib import Path
import collections,hashlib,json,math,copy,sys,xml.etree.ElementTree as ET,zipfile
import numpy as np
from pyproj import CRS,Geod
from shapely.geometry import Polygon

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from p32_geo_frame import GeoFrame
from p32_stage import point,transform_record
from p32_routes import build_graph,discover,overlap_length
from p32_compare import compare
from p32_layout import layout_proposals
from p1_geometry import load_scene_records

STORE=Path(r'D:\NotSoJapanToge_Geodata\p32')
OUT=Path(__file__).resolve().parent
checks=[];pins={}
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def read(p):
    p=Path(p);pins[str(p)]=sha(p)
    return json.loads(p.read_text(encoding='utf-8-sig'))
def check(name,condition,evidence):
    checks.append({'name':name,'status':'Passed' if condition else 'Failed','evidence':evidence})
    if not condition:raise AssertionError(name)
def dae(data):
    root=ET.fromstring(data);ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
    mesh=root.find('.//c:geometry/c:mesh',ns)
    vertex=mesh.find('c:vertices/c:input',ns).get('source')[1:]
    array=mesh.find("c:source[@id='"+vertex+"']/c:float_array",ns)
    v=np.fromstring(array.text,sep=' ').reshape(-1,3)
    tris=mesh.find('c:triangles',ns);stride=1+max(int(i.get('offset','0')) for i in tris.findall('c:input',ns))
    off=int(next(i for i in tris.findall('c:input',ns) if i.get('semantic')=='VERTEX').get('offset','0'))
    t=np.fromstring(tris.find('c:p',ns).text,sep=' ',dtype=int).reshape(-1,stride)[:,off].reshape(-1,3)
    return root,v,t

def main():
    package=Path(sys.argv[1]) if len(sys.argv)>1 else STORE/'build/partial02'
    frame=GeoFrame();crs=CRS.from_epsg(6677)
    check('EPSG6677 native axis not assumed XY', [a.direction for a in crs.axis_info]==['north','east'],frame.metadata())
    geod=Geod(ellps='GRS80');origin=np.array(frame.to_local(139,36.48))
    errors=[]
    for lon,lat in [(138.8,36.35),(139.25,36.35),(138.8,36.6),(139.25,36.6),(139,36.48)]:
        q=frame.to_local(lon,lat);ll=frame.to_geographic(*q);errors.append(max(abs(ll[0]-lon),abs(ll[1]-lat)))
    north=frame.to_local(*geod.fwd(139,36.48,0,100)[:2]);east=frame.to_local(*geod.fwd(139,36.48,90,100)[:2])
    check('Independent geodesic true north and east at origin',abs(north[0])<.01 and north[1]>99.9 and abs(east[1])<.01 and east[0]>99.9,{'north_100m_local':list(north),'east_100m_local':list(east)})
    check('AOI roundtrip',max(errors)<1e-10,{'maximum_degrees':max(errors)})
    raw_records=[]
    for meta in sorted((STORE/'raw').rglob('*.download.json')):
        if meta.name=='osm_highways.download.json':continue
        r=read(meta);p=meta.with_name(meta.name.removesuffix('.download.json'))
        ok=p.is_file() and p.stat().st_size==r['size'] and sha(p)==r['sha256']
        if not ok:raise AssertionError(str(p))
        raw_records.append({'file':str(p),'sha256':r['sha256'],'url':r['url'],'bytes':r['size']})
    check('Actual raw payload provenance/hash coverage',len(raw_records)>350,{'records':len(raw_records),'bytes':sum(r['bytes'] for r in raw_records)})
    sources=read(ROOT/'reports/p32_foundation01/source_relocation.local.json')['original_archives']
    check('All13 relocated originals remain hash-identical',len(sources)==13 and all(Path(r['current_path']).stat().st_size==r['bytes'] and sha(r['current_path'])==r['sha256'] for r in sources),{'archives':len(sources)})
    accepted=read(ROOT/'reports/p32_foundation01/accepted_baseline.local.json')
    check('Accepted P31 package and registry unchanged',sha(accepted['package'])==accepted['sha256'] and sha(accepted['registry_path'])==accepted['registry_sha256'],accepted)
    dem=read(STORE/'processed/dem_report.json');mlit=read(STORE/'processed/mlit_report.json')
    check('Processed dataset closure',sha(dem['file'])==dem['sha256'] and sha(mlit['road_file'])==mlit['road_sha256'] and sha(mlit['landuse_file'])==mlit['landuse_sha256'],{'dem':dem['sha256'],'landuse':mlit['landuse_sha256'],'mlit_roads':mlit['road_sha256']})
    raw=read(STORE/'raw/osm_highways.json');graph=build_graph(raw)
    bundle=read(ROOT/'reports/p32_routes01/final02/real_routes.json')
    graph_checks=[]
    for r in bundle['routes']:
        ids=r['osm_node_ids'];edges=r['osm_edges']
        assert len(edges)==len(ids)-1
        for u,v,e in zip(ids,ids[1:],edges):
            assert graph.has_edge(u,v,e['id']) and graph[u][v][e['id']]==e
        graph_checks.append({'id':r['id'],'nodes':len(ids),'edges':len(edges),'distance_m':sum(e['length_m'] for e in edges),'rural_zoning_fraction':r['rural_zoning_fraction']})
    paths=discover(graph,bundle['access_anchors']['start_osm_node'],bundle['access_anchors']['end_osm_node'])
    check('Three actual directed OSM routes and deterministic planner',len(paths)==3 and all(p[0]==r['osm_node_ids'] and p[1]==r['osm_edges'] for p,r in zip(paths,bundle['routes'])),graph_checks)
    overlap=[[overlap_length(a[1],b[1]) for b in paths] for a in paths]
    check('Route diversity actual directed edge coverage',all(overlap[i][j]<=.78 for i in range(3) for j in range(i)),overlap)
    comparison=read(ROOT/'reports/p32_routes01/comparison01.json');recomputed=compare(bundle)
    check('Actual soft comparison cannot promote hard rejected route',comparison['input_sha256']==sha(ROOT/'reports/p32_routes01/final02/real_routes.json') and all(comparison[k]==v for k,v in recomputed.items()) and comparison['selected_engineered_full_route'] is None,{'context_ranking':comparison['ranked_context_candidates'],'selected_engineered_route':comparison['selected_engineered_full_route'],'resampling_hausdorff_m':[r['resampling_hausdorff_m'] for r in comparison['routes']]})
    placements=read(ROOT/'reports/p32_stages01/placement_hypotheses.local.json')
    matching=read(ROOT/'reports/p32_stages01/road_matching.local.json');compression=read(ROOT/'reports/p32_routes01/final02/compression_candidates.json')
    layouts=read(ROOT/'reports/p32_routes01/layout_proposals01.json');expected_layouts=layout_proposals(matching,compression)
    check('Twelve unapplied rigid layouts retain every rejected screen',layouts==expected_layouts and len(layouts['layouts'])==12 and all(not l['applied'] and not l['runtime_ready'] and l['screening']=='Rejected by screening' and l['destination_planar_residual_m']<1e-8 for l in layouts['layouts']),{'layouts':len(layouts['layouts']),'applied':False,'native_ready':False})
    audit=read(ROOT/'reports/p32_stages01/geographic_transform_audit.local.json')
    counts=[]
    for stage in audit['stages']:
        rows=stage['scene_records'];sid=stage['id'];ts=placements[sid]
        assert ts==stage['placement_proposal']
        terrain=[r for r in rows if r['class']=='TerrainBlock']
        assert len(terrain)==1 and terrain[0]['generated_analysis'] is None and terrain[0]['status']['status']=='Blocked'
        q=point([1.2,3.4,-0.0],ts);assert np.signbit(q[2])
        counts.append({'id':sid,'scene':len(rows),'dae':len(stage['source_DAE']),'forest':sum(r['count'] for r in stage['forest_partitions']),'blocking_classes':stage['blocking_classes']})
    check('Source coverage and TerrainBlock yaw fail closed',sum(s['scene'] for s in counts)==2448 and sum(s['dae'] for s in counts)==1355 and sum(s['forest'] for s in counts)==69337,counts)
    source_checks=[]
    for stage in audit['stages']:
        ts=stage['placement_proposal'];angle=math.radians(ts['yaw_degrees']);c,s=math.cos(angle),math.sin(angle)
        r=np.array([[c,-s,0],[s,c,0],[0,0,1.]])
        def independent_point(p):
            xy=r[:2,:2]@(np.asarray(p[:2])-np.asarray(ts['source_anchor_xy_m']))+np.asarray(ts['translation_xy_m'])
            return [float(xy[0]),float(xy[1]),copy.deepcopy(p[2])]
        bysource={a['source']:a for a in stage['scene_records']};spatial=0;forest_count=0
        with zipfile.ZipFile(stage['source_archive']) as sourcezip:
            original=load_scene_records(sourcezip)
            for row in original:
                key=row['_member']+':'+str(row['_line']);item=bysource[key]
                assert hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()==item['source_sha256']
                out=item['generated_analysis']
                if out is None:continue
                if item['status']['status']=='Proposed':
                    if 'position' in row:
                        expected=independent_point(row['position']);np.testing.assert_allclose(out['position'],expected,rtol=0,atol=1e-10)
                        assert out['position'][2]==row['position'][2]
                    if 'rotationMatrix' in row:
                        expected=(r@np.asarray(row['rotationMatrix']).reshape(3,3)).ravel()
                        np.testing.assert_allclose(out['rotationMatrix'],expected,rtol=0,atol=1e-12)
                        assert out['rotationMatrix'][6:]==row['rotationMatrix'][6:]
                    assert out.get('scale')==row.get('scale') and out.get('collisionType')==row.get('collisionType')
                    if row['class']=='DecalRoad':
                        assert len(row['nodes'])==len(out['nodes'])
                        for a,b in zip(row['nodes'],out['nodes']):
                            np.testing.assert_allclose(b[:3],independent_point(a[:3]),rtol=0,atol=1e-10);assert b[2:]==a[2:]
                    spatial+=1
            for d in stage['source_DAE']:assert hashlib.sha256(sourcezip.read(d['member'])).hexdigest()==d['sha256']
            for part in stage['forest_partitions']:
                payload=sourcezip.read(part['member']);assert hashlib.sha256(payload).hexdigest()==part['source_sha256']
                forest=[json.loads(line) for line in payload.splitlines() if line.strip()];changed=[]
                for a in forest:
                    b=copy.deepcopy(a);b['pos']=independent_point(a['pos']);b['rotationMatrix']=(r@np.asarray(a['rotationMatrix']).reshape(3,3)).ravel().tolist();changed.append(b)
                    assert b['pos'][2]==a['pos'][2] and b['rotationMatrix'][6:]==a['rotationMatrix'][6:]
                assert len(forest)==part['count']
                assert hashlib.sha256(json.dumps(changed,sort_keys=True,allow_nan=False).encode()).hexdigest()==part['transformed_sha256']
                forest_count+=len(forest)
        source_checks.append({'stage':stage['id'],'source_records_compared':len(original),'proposed_spatial_records_checked':spatial,'source_DAE_hashes_compared':len(stage['source_DAE']),'independently_recomputed_forest_records':forest_count})
    check('Actual all-scene all-forest and DAE source comparisons',sum(x['source_records_compared'] for x in source_checks)==2448 and sum(x['independently_recomputed_forest_records'] for x in source_checks)==69337,source_checks)
    invariants=read(ROOT/'reports/p32_stages01/road_invariants.local.json')
    check('Four actual source road invariants scoped honestly',len(invariants['checks'])==4 and all(c['all_vertex_Z_exact'] and c['maximum_edge_length_difference_m']<1e-8 for c in invariants['checks']),invariants)
    manifest=read(package/'manifest.json');result=read(package/'build_result.json');report=read(package/'report.json')
    zpath=package/'p32_geo_overlay.NOT_RUNTIME.zip'
    check('Partial package exact hash and blocked contract',sha(zpath)==result['package_sha256'] and not manifest['runtime_ready'] and not report['runtime_ready'],result)
    meshes={}
    with zipfile.ZipFile(zpath) as z:
        names=z.namelist();assert len(names)==len(set(names)) and set(names)==set(manifest['files'])
        assert not any(n.endswith('main.level.json') or n.endswith('.zip') or 'gameproject_' in n for n in names)
        scene=[json.loads(line) for line in z.read('p32_partial/scene_patch.jsonl').splitlines()]
        for n,v in manifest['files'].items():
            b=z.read(n);assert len(b)==v['bytes'] and hashlib.sha256(b).hexdigest()==v['sha256']
            if n.endswith('.dae'):
                tree,verts,tris=dae(b);assert any(e.get('name','').endswith('_a300') for e in tree.iter())
                assert np.isfinite(verts).all() and tris.min()>=0 and tris.max()<len(verts)
                meshes[Path(n).stem]=(verts,tris)
        forest=json.loads(z.read('p32_partial/forest_patch.json'))['placements']
        materials=json.loads(z.read('levels/not_so_japan_toge/art/generated/p32_geo/main.materials.json'))
        assert len({s['name'] for s in scene})==len(scene) and len({s['persistentId'] for s in scene})==len(scene)
        assert len({f['instance_id'] for f in forest})==len(forest)==51
    verts,tris=meshes['road'];edges=collections.Counter()
    for tri in tris:
        for a,b in zip(tri,np.roll(tri,1)):edges[tuple(sorted([int(a),int(b)]))]+=1
    check('Actual exported road closed collision deck',all(v==2 for v in edges.values()),{'vertices':len(verts),'triangles':len(tris),'edge_valences':dict(collections.Counter(edges.values()))})
    top=report['road_top_triangles'];n=(top//4+1);sections=verts[:n*3].reshape(n,3,3)
    lane=Polygon(np.concatenate([sections[:,0,:2],sections[::-1,2,:2]]));areas=[]
    for name,(v,t) in meshes.items():
        if name=='road':continue
        for tri in t:areas.append(Polygon(v[tri,:2]).intersection(lane).area)
    check('No exported terrain triangle hides road support',lane.is_valid and max(areas)<1e-7,{'terrain_triangles':len(areas),'maximum_lane_overlap_m2':max(areas)})
    check('Road physical material and explicit collision settings',materials['NSJT_P32_RURAL_ASPHALT']['groundType']=='ASPHALT_OLD' and all(s['collisionType']=='Visible Mesh Final' for s in scene),{'material_names':list(materials),'scene_objects':len(scene),'new_managers':0})
    old=read(accepted['registry_path']);new=read(package/'registry.json');prior={r['canonical_id']:r for r in old['resources']};now={r['canonical_id']:r for r in new['resources']}
    check('Canonical registry append only',all(now[k]==v for k,v in prior.items()),{'accepted_resources':len(prior),'generated_resources_added':len(now)-len(prior)})
    check('Explicit partial limitations retained',all(k in report for k in ['source_endpoint_seams','protected_clearance','native_status']) and not report['original_zip_runtime_dependencies'],{k:report[k] for k in ['source_endpoint_seams','protected_clearance','native_status']})
    repeat=OUT/'repeat_build01/p32_geo_overlay.NOT_RUNTIME.zip'
    check('Independent clean actual component rebuild byte identical',repeat.is_file() and repeat.read_bytes()==zpath.read_bytes(),{'independent_copy':str(repeat),'sha256':sha(repeat),'bytes':repeat.stat().st_size})
    pins.update({str(p):sha(p) for p in sorted((ROOT/'tools').glob('p32*.py'))})
    pins[str(Path(__file__))]=sha(Path(__file__))
    pins[str(zpath)]=sha(zpath)
    output={'schema':'nsjt-p32-independent-qa-1','verdict':'Passed bounded static partial-artifact scope','native_readiness':'BLOCKED','checks':checks,'pins':pins,'raw_verified_records':raw_records,'limitations':['No BeamNG staging or launch','Stage road matches remain geometric proposals, not independently named-landmark verified orientations','TerrainBlock yaw and absent source-class defaults remain blockers','No original-stage junction or full-width obstacle clearance is present in partial prototype','GSI ground samples are not measured bridge/tunnel road deck elevations','Generated vegetation base heights use unadapted DEM; visual root/terrain contact unknown','No source or numerical physical equivalence inferred from static topology']}
    (OUT/'actual_qa.local.json').write_text(json.dumps(output,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'verdict':output['verdict'],'checks':len(checks),'pins':len(pins),'output':str(OUT/'actual_qa.local.json')}))

if __name__=='__main__':main()
