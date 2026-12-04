"""Independent P25-to-P25R exact payload, scene-folder and repeat review."""
from pathlib import Path, PurePosixPath
import argparse
import collections
import hashlib
import json
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = ROOT / 'build/p25_combined/release03'
ADDED = 'levels/not_so_japan_toge/main/MissionGroup/p25_akagi_a7c8120e32031b651d44/p25_akagi_cd97805fc6d980e003b0/p25_akagi_c311f6c0187efd790aa4/items.level.json'

def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()
def digest(b): return hashlib.sha256(b).hexdigest()
def files(p): return {f.relative_to(p).as_posix(): f for f in p.rglob('*') if f.is_file()}

def review(build, repeat):
    build=build.resolve()
    repeat=repeat.resolve() if repeat else None
    checks = {}; details = {}
    def check(k,v,detail=None):
        checks[k] = bool(v)
        if detail is not None: details[k]=detail
    accepted = load(OLD/'manifest.json'); revised = load(build/'manifest.json')
    a=files(OLD/'engineering_tree'); b=files(build/'engineering_tree')
    changed=[n for n in a.keys()&b.keys() if sha(a[n]) != sha(b[n])]
    check('only_one_zero_byte_runtime_file_added',set(b)-set(a)=={ADDED} and not(set(a)-set(b)) and b[ADDED].read_bytes()==b'')
    check('every2025_accepted_runtime_payload_exact',len(a)==2025 and not changed,changed)
    check('frozen_accepted_package_sha',sha(OLD/'not_so_japan_toge.zip')=='60bcd9ecf0e97fb04d30252eb7cdf37f659c3770752b603bd8240f97c492b912')
    check('canonical_registry_exact',sha(OLD/'registry.json')==sha(build/'registry.json')=='56da9665c522a09bb765d00e2291a016e913a7f85574f7d028acecc1787270f7')
    for folder in ('manifests','source_metadata'):
        l=files(OLD/folder);r=files(build/folder)
        check(folder+'_complete_exact',l.keys()==r.keys() and all(sha(l[k])==sha(r[k]) for k in l))
    members = {r['path']:r for r in revised['files']}
    check('new_manifest_every_actual_payload_hash',members.keys()==b.keys() and all(members[k]['sha256']==sha(v) and members[k]['size_bytes']==v.stat().st_size for k,v in b.items()))
    with zipfile.ZipFile(OLD/'not_so_japan_toge.zip') as za, zipfile.ZipFile(build/'not_so_japan_toge.zip') as zb:
        an=za.namelist();bn=zb.namelist()
        check('package_duplicate_paths_absent',len(bn)==len(set(bn)))
        check('package_exact_members',set(bn)==set(b) and set(bn)-set(an)=={ADDED})
        check('all2025_actual_old_new_compressed_payloads_exact',all(za.read(n)==zb.read(n) for n in an))
        check('every_packaged_payload_hash_matches_tree',all(digest(zb.read(n))==sha(b[n]) for n in bn))
        check('one_authored_level_no_source_zip',all(n.startswith('levels/not_so_japan_toge/') and not n.lower().endswith('.zip') for n in bn) and revised['source_zip_runtime_dependencies']==[])
        scene={};records=[]
        accepted_records=[]
        for name in an:
            if name.endswith('items.level.json'):
                accepted_records.extend(json.loads(x) for x in za.read(name).splitlines() if x.strip())
        accepted_names={r['name']:r for r in accepted_records}
        for name in bn:
            if name.endswith('items.level.json'):
                scene[name]=[json.loads(x) for x in zb.read(name).splitlines() if x.strip()]
                records.extend(scene[name])
        names={r['name']:r for r in records};ids=[r['persistentId'] for r in records if r.get('persistentId')]
        check('names_and_ids_unique',len(names)==len(records) and len(ids)==len(set(ids)))
        groups={};locations={}
        for path,rows in scene.items():
            for row in rows:
                locations[row['name']]=str(PurePosixPath(path).parent)
                if row['class']=='SimGroup':groups[row['name']]=str(PurePosixPath(path).parent/row['name'])
        missing=[folder+'/items.level.json' for folder in groups.values() if folder+'/items.level.json' not in scene]
        check('all20_actual_SimGroups_have_childfiles',len(groups)==20 and not missing,missing)
        badparents=[r['name'] for r in records if r.get('__parent') and groups.get(r['__parent'])!=locations[r['name']]]
        check('all_scene_parents_resolve_and_match_folder',not badparents,badparents)
        check('emptycloud_retained_exact_and_zero_children',names['p25_akagi_c311f6c0187efd790aa4']==accepted_names['p25_akagi_c311f6c0187efd790aa4'] and scene[ADDED]==[])
        classes=collections.Counter(r['class'] for r in records)
        details['native_static_classes']=dict(classes)
        check('accepted2437_active_scene_records_unchanged',len(records)==2437 and names==accepted_names)
        check('ownership_1Forest_2Terrain_3Cloud_4spawns',all(classes[k]==v for k,v in [('Forest',1),('TerrainBlock',2),('CloudLayer',3),('SpawnSphere',4)]))
    left=dict(accepted);right=dict(revised);left.pop('files');right.pop('files');right.pop('packaging_revision')
    check('no_other_manifest_semantics_changed',left==right)
    foresta={k:v for k,v in a.items() if '/forest/' in k or '/forest_type/' in k}
    check('all_forest_payloads_exact',all(sha(v)==sha(b[k]) for k,v in foresta.items()))
    details['forest_file_count']=len(foresta)
    check('retained_all_source_counts',accepted['combined_original_counts']==revised['combined_original_counts']=={'DAE':1355,'TSStatic':2362,'forest':69337,'forest_types':35,'scene':2448})
    if repeat:
        c=files(repeat)
        d=files(build)
        check('entire_actual_repeat_artifact_set_and_bytes',c.keys()==d.keys() and all(sha(c[k])==sha(d[k]) for k in d))
        check('actual_repeat_zip_sha',sha(build/'not_so_japan_toge.zip')==sha(repeat/'not_so_japan_toge.zip'))
    result={'status':'Verified static independent comparison; no native loading claim','build':str(build),'checks':checks,'passed':sum(checks.values()),'total':len(checks),'details':details,'failures':[k for k,v in checks.items() if not v],'package_sha256':sha(build/'not_so_japan_toge.zip'),'native_scene_error_absence':'Unknown; no new engine start'}
    target=HERE/'combined_review.local.json'
    if target.exists():raise SystemExit('Preserve previous QA output; choose fresh directory')
    target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))
    if result['failures']:raise SystemExit(1)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('build',type=Path);p.add_argument('--repeat',type=Path);args=p.parse_args();review(args.build,args.repeat)
