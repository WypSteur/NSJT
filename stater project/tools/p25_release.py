"""Static release gate and deterministic private packaging; never runtime staging."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile
import p22_import as common
from p22_registry import canonical_bytes
from p25_build import ROOT, BASE, EXPECTED, compile_all, read, verify_tree
from p25_forest_terrain import file_sha


def validate_manifest(m):
    if m.get('schema')!='nsjt-p25-combined-world-1' or m.get('level')!='not_so_japan_toge':raise ValueError('One canonical world only')
    if m.get('source_counts')!=EXPECTED or m.get('combined_original_counts')!={'scene':2448,'TSStatic':2362,'DAE':1355,'forest':69337,'forest_types':35}:
        raise ValueError('Complete source scope mismatch')
    if m.get('blockers') or m.get('static_dependency_closure_complete') is not True:raise ValueError('Mandatory static blockers remain')
    if m.get('runtime_launched') is not False or m.get('runtime_authorized') is not False or m.get('runtime_ready') is not False:
        raise ValueError('Static release is not native acceptance/authorization')
    if m.get('source_zip_runtime_dependencies')!=[] or m.get('full_source_behavior_equivalent') is not False:raise ValueError('Invalid dependency/behavior claim')
    if m.get('placements',{}).get('akina')!={'translation_m':[0,0,0],'yaw_degrees':0,'scale':1}:raise ValueError('Akina placement regression')
    p=m.get('placements',{}).get('akagi',{})
    if p.get('translation_m')!=[4760.9279,0,0] or p.get('yaw_degrees')!=0 or p.get('scale')!=1 or p.get('artistic_layout') is not False:
        raise ValueError('Unreviewed Akagi transform')
    paths=[r['path'] for r in m['files']]
    if len(paths)!=len(set(paths)) or any(not p.startswith(BASE) or '\\' in p or '..' in p.split('/') for p in paths):raise ValueError('Unsafe/multi-level package scope')
    # The accepted 0.40.5 folder-based level is exposed natively as
    # main.level.json; its packaged entry is main/items.level.json.
    if BASE+'main/items.level.json' not in paths:raise ValueError('Missing accepted folder-based authored entrypoint')
    return True


def verify_qa(path,build):
    qa=read(path)
    if Path(qa['build']).resolve()!=Path(build).resolve() or qa['failures'] or not qa['checks'] or not all(v is True for v in qa['checks'].values()):
        raise ValueError('Independent full candidate QA required')
    if qa['checks_passed']!=qa['checks_total'] or qa['checks_total']<55:raise ValueError('Incomplete source comparison')
    return qa


def package(build,cache,qa_path):
    build=Path(build).resolve();verify_tree(build)
    m=read(build/'manifest.json');validate_manifest(m);qa=verify_qa(qa_path,build)
    target=build/'not_so_japan_toge.zip'
    repeat_record=ROOT/'reports/p25_release/repeat.local.json'
    if target.exists() or repeat_record.exists():raise ValueError('Preserve existing release/repeat evidence')
    repeated=compile_all(cache)
    comparisons={'manifest':common.json_bytes(repeated['manifest'])==(build/'manifest.json').read_bytes(),
        'registry':canonical_bytes(repeated['registry'].to_dict())+b'\n'==(build/'registry.json').read_bytes(),
        'reports':all(common.json_bytes(v)==(build/'manifests'/(k+'.json')).read_bytes() for k,v in repeated['reports'].items()),
        'runtime_payloads':all(hashlib.sha256(b).hexdigest()==r['sha256'] and len(b)==r['size_bytes']
              for r in m['files'] for b in [repeated['files'][r['path']]]),
        'metadata':all(b==(build/'source_metadata/akagi'/p).read_bytes() for p,b in repeated['metadata'].items())}
    if not all(comparisons.values()):raise ValueError('Repeat assembly differs: '+str(comparisons))
    # Use the same fixed, sorted ZIP convention as prior accepted compilers.
    def write_zip(path,items):
        with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for p,payload in sorted(items):
                common.safe_member(p)
                info=zipfile.ZipInfo(p,date_time=(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(info,payload,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    repeat_record.parent.mkdir(parents=True)
    second=repeat_record.parent/'repeat_not_so_japan_toge.zip'
    write_zip(target,((r['path'],(build/'engineering_tree'/r['path']).read_bytes()) for r in m['files']))
    write_zip(second,repeated['files'].items())
    a,b=file_sha(target),file_sha(second)
    if a!=b:raise ValueError('Actual repeat ZIP bytes differ')
    record={'status':'Verified by repeat static compilation and actual ZIP hash equality',
        'comparisons':comparisons,'package_sha256':a,'repeat_package_sha256':b,
        'source_counts':m['combined_original_counts'],'runtime_payloads':len(m['files']),
        'runtime_payload_bytes':sum(r['size_bytes'] for r in m['files']),
        'registry_sha256':file_sha(build/'registry.json'),'manifest_sha256':file_sha(build/'manifest.json'),
        'qa_path':str(Path(qa_path).resolve()),'qa_sha256':file_sha(qa_path),
        'native_compatibility':'Unknown; not staged or launched'}
    repeat_record.write_bytes(common.json_bytes(record))
    (build/'package.local.json').write_bytes(common.json_bytes({'path':target.name,'size_bytes':target.stat().st_size,'sha256':a,
        'manifest_sha256':record['manifest_sha256'],'registry_sha256':record['registry_sha256'],
        'repeat_evidence':str(repeat_record),'repeat_evidence_sha256':file_sha(repeat_record),
        'independent_qa':str(Path(qa_path).resolve()),'independent_qa_sha256':file_sha(qa_path),
        'static_preparation_ready':True,'runtime_authorized':False,'native_acceptance':'Unknown'}))
    print(json.dumps({'package':str(target),'sha256':a,'size_bytes':target.stat().st_size,'repeat_identical':True}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--build',required=True);p.add_argument('--cache',required=True);p.add_argument('--qa',required=True)
    a=p.parse_args();package(a.build,a.cache,a.qa)
