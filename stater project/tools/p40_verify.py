"""Verify actual P4 overlay serialization and retain mandatory readiness failures.

Reads an immutable inherited ZIP plus a small overlay, without mounting either.
Exit 0 means the engineering audit was produced; --require-runtime exits 2 while
mandatory landscape gates remain open. No runtime authorization is implied.
"""
import argparse,json,zipfile
from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as ET
from p40_context import ROOT,DATA,BASE,BASE_SHA,load,sha,save,lines
from p22_registry import CanonicalRegistry

PREFIX='levels/not_so_japan_toge/'
ALLOWED_OVERRIDES={PREFIX+'art/forest/managedItemData.json',PREFIX+'main/MissionGroup/items.level.json'}

def native_records(raw):
    rows=lines(raw)
    if any(not isinstance(r,dict)for r in rows):raise ValueError('Native record must be an object')
    return rows

def preservation_policy(overrides):
    illegal=set(overrides)-ALLOWED_OVERRIDES
    if illegal:raise ValueError('Protected inherited member override: '+str(sorted(illegal)))

def readiness(terrain_review,conflicts,coverage):
    """Honest gates, separate from successful resource serialization."""
    issues=[]
    if terrain_review['road_lane_overlap_area_m2']>1e-5:issues.append('Generated terrain intrudes into protected road lane')
    if terrain_review['source_ground_overlap_area_m2']>1e-5:issues.append('Generated terrain intrudes into protected source ground')
    if terrain_review['open_edges_away_from_intended_domain_boundary']:issues.append('Unintended terrain interior open edges')
    if conflicts['conflict_count']:issues.append('Source-boundary height conflicts: '+str(conflicts['conflict_count']))
    if coverage['rays_with_possible_uncovered_footprint_within_4km']:issues.append('Conservative view coverage remains incomplete')
    issues.extend(['Full source-scenery 3D clearance remains unverified',
                   'Bounded terrain interpolation-error and view-derived coverage refinement remain incomplete'])
    return issues

def verify(overlay):
    overlay=Path(overlay);m=load(overlay/'manifest.json');checks=[]
    def require(label,condition):
        checks.append({'check':label,'passed':bool(condition)})
        if not condition:raise ValueError(label)
    require('Frozen inherited world exact SHA-256',sha(BASE)==BASE_SHA==m['baseline_sha256'])
    expected=load(ROOT/'reports/p33_verification03/baseline_integrity.local.json')['checks']
    source_checks=[{'path':r['path'],'sha256':sha(r['path']),'expected_sha256':r['expected_sha256']}for r in expected]
    require('All original/accepted 15 retained hash pins',len(source_checks)==15 and all(r['sha256']==r['expected_sha256']for r in source_checks))
    for path,pin in m['inputs'].items():require('Pinned build input '+path,sha(path)==pin)
    files={p.relative_to(overlay/'overlay').as_posix():p for p in (overlay/'overlay').rglob('*')if p.is_file()}
    require('Exact emitted overlay manifest file set',set(files)==set(m['files']))
    for member,pin in m['files'].items():require('Emitted SHA '+member,sha(files[member])==pin)
    old=load(BASE.parent/'registry.json');new=load(overlay/'registry.json');CanonicalRegistry.load(overlay/'registry.json').validate()
    before={r['canonical_id']:r for r in old['resources']};after={r['canonical_id']:r for r in new['resources']}
    require('Accepted registry resources byte-value unchanged',all(after.get(k)==v for k,v in before.items()))
    old_sources={r['source_id']:r for r in old['sources']};new_sources={r['source_id']:r for r in new['sources']}
    require('Accepted source aliases unchanged',all(new_sources.get(k)==v for k,v in old_sources.items()))
    with zipfile.ZipFile(BASE)as z:
        names=set(z.namelist());preservation_policy(names&set(files));effective=names|set(files)
        def read(n):return files[n].read_bytes()if n in files else z.read(n)
        for cid,r in after.items():
            if cid not in before:require('New canonical output exists '+cid,PREFIX+r['output_path']in effective)
        base_rows=[r for n in names if n.endswith('/items.level.json')for r in native_records(z.read(n))]
        rows=[r for n in sorted(effective)if n.endswith('/items.level.json')for r in native_records(read(n))]
        by_name={r['name']:r for r in rows if r.get('name')}
        names_list=[r['name']for r in rows if r.get('name')]
        ids=[r['persistentId']for r in rows if r.get('persistentId')]
        require('Unique complete scene names',len(names_list)==len(set(names_list)))
        require('Unique complete persistent IDs',len(ids)==len(set(ids)))
        require('All inherited scene records unchanged',all(by_name.get(r.get('name'))==r for r in base_rows if r.get('name')))
        groupfile=PREFIX+'main/MissionGroup/items.level.json'
        require('Inherited MissionGroup raw prefix unchanged',read(groupfile).startswith(z.read(groupfile)))
        for n in sorted(effective):
            if not n.endswith('/items.level.json'):continue
            for r in native_records(read(n)):
                if r.get('class')=='SimGroup':require('Group child file '+r['name'],n.rsplit('/',1)[0]+'/'+r['name']+'/items.level.json'in effective)
                if r.get('shapeName'):require('Shape reference '+r['name'],r['shapeName'].lstrip('/')in effective)
        ownership=Counter(r.get('class')for r in rows)
        require('One inherited Forest manager',ownership['Forest']==1)
        require('One inherited LevelInfo',ownership['LevelInfo']==1)
        require('No TerrainBlock introduced',ownership['TerrainBlock']==0)
        # Accepted BeamNG folder-level convention supplies main/items.level.json;
        # main.level.json is the native mission identity, not an emitted file.
        require('One authored folder-level root',{n.split('/')[1]for n in effective if n.startswith('levels/')}=={'not_so_japan_toge'} and PREFIX+'main/items.level.json'in effective)
        require('Inherited level/controller untouched',all(n not in files for n in names if n.endswith('.lua')or n.endswith('/main.level.json')))
        manager=PREFIX+'art/forest/managedItemData.json';old_defs=json.loads(z.read(manager));defs=json.loads(read(manager))
        require('Original 35 Forest definitions unchanged',len(old_defs)==35 and all(defs.get(k)==v for k,v in old_defs.items()))
        require('Six distinct Forest aliases appended',len(defs)==41)
        total=0;inherited=0;added=0
        for n in sorted(effective):
            if not n.endswith('.forest4.json'):continue
            rr=native_records(read(n));total+=len(rr)
            if n in names:
                require('Original forest member inherited '+n,n not in files);inherited+=len(rr)
            else:added+=len(rr)
            for r in rr:
                if r['type']not in defs:raise ValueError('Forest type unresolved: '+r['type'])
                if n not in names and Path(n).name!=r['type']+'.forest4.json':raise ValueError('Forest filename/type mismatch')
        require('Every original placement retained',inherited==69337)
        require('Every generated placement serialized',added==4579 and total==73916)
        for name,d in defs.items():require('Forest shape resolved '+name,d['shapeFile'].lstrip('/')in effective)
        # New DAE material bindings must resolve through actual emitted Material definitions.
        new_materials={}
        for n in files:
            if n.endswith('.materials.json'):
                for k,d in json.loads(read(n)).items():
                    require('Independent material name/mapTo '+k,d.get('name')==k==d.get('mapTo'));new_materials[k]=d
        require('Seven independent generated materials',len(new_materials)==7)
        for n in files:
            if not n.endswith('.dae'):continue
            raw=read(n);root=ET.fromstring(raw);ns='{http://www.collada.org/2005/11/COLLADASchema}'
            require('Generated DAE default namespace '+n,b'<COLLADA xmlns='in raw and b'ns0:'not in raw)
            materials={e.get('id'):e.get('name')for e in root.findall(ns+'library_materials/'+ns+'material')}
            instances={e.get('symbol'):e.get('target','').removeprefix('#')for e in root.iter(ns+'instance_material')}
            for p in root.iter(ns+'triangles'):
                target=instances.get(p.get('material'))
                require('Generated mesh material binding '+n,target in materials and materials[target]in new_materials)
        for d in new_materials.values():
            for stage in d.get('Stages',[]):
                for k,v in stage.items():
                    if k.endswith('Map')and isinstance(v,str)and v.startswith('/levels/'):
                        p=v.lstrip('/');require('Cooked texture resolves '+v,p in effective or p.replace('.png','.dds')in effective)
    tq=load(DATA/'p40/independent_terrain_qa02/result.json');conflicts=load(DATA/'p40/source_conflicts02/source_boundary_conflicts.json');coverage=load(DATA/'p40/previews03/driver_coverage_risks.json')
    terrain=Path(m['config']['terrain'])
    require('Boundary review bound to actual terrain',conflicts['terrain_file_sha256']==sha(terrain/'regional_geometry.npz'))
    require('Independent triangle review bound to actual terrain',tq['inputs'][str(terrain/'regional_geometry.npz')]==sha(terrain/'regional_geometry.npz'))
    blockers=readiness(tq,conflicts,coverage)
    return {'schema':'nsjt-p40-static-verification/1','date_local':'2026-12-01',
            'engineering_serialization':'Passed','runtime_readiness':'Blocked'if blockers else'Eligible for proposal',
            'staging_authorized':False,'launch_authorized':False,'checks':checks,'source_checks':source_checks,
            'overlay_manifest_sha256':sha(overlay/'manifest.json'),'registry_sha256':sha(overlay/'registry.json'),
            'baseline_member_count':len(names),'overlay_member_count':len(files),'new_registry_resources':len(after)-len(before),
            'overlay_bytes':sum(p.stat().st_size for p in files.values()),'integrated_zip_created':False,
            'forest_counts':{'original':inherited,'generated':added,'combined':total},'mandatory_blockers':blockers,
            'native_unverified':['New material appearance','New Forest aliases','Off-road collision/contact','New package method-specific query behavior'],
            'source_boundary_conflicts':conflicts['conflict_count'],'possible_exposure_rays':coverage['rays_with_possible_uncovered_footprint_within_4km']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--overlay',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--require-runtime',action='store_true');a=p.parse_args()
    if a.output.exists():raise ValueError('Fresh verification output required')
    r=verify(a.overlay);a.output.parent.mkdir(parents=True,exist_ok=True);save(a.output,r)
    print(json.dumps({k:r[k]for k in('engineering_serialization','runtime_readiness','overlay_bytes','source_boundary_conflicts')}))
    if a.require_runtime and r['mandatory_blockers']:raise SystemExit(2)
