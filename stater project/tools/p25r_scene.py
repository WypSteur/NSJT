"""P2.5R bounded empty-SimGroup packaging derivative. No runtime operations.

Every accepted payload remains byte-identical. Only a zero-byte child file is
added for the retained cloud group, following the installed template convention.
A fresh release is required; source and completed releases are read-only inputs.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ACCEPTED = ROOT / 'build/p25_combined/release03'
PACKAGE_SHA = '60bcd9ecf0e97fb04d30252eb7cdf37f659c3770752b603bd8240f97c492b912'
MANIFEST_SHA = 'b3b2a3ca162c92078d9b0eeb3d50157847dc5c7ecc335be193511dd735241756'
REGISTRY_SHA = '56da9665c522a09bb765d00e2291a016e913a7f85574f7d028acecc1787270f7'
BASE = 'levels/not_so_japan_toge/'
GROUP = 'p25_akagi_c311f6c0187efd790aa4'
ADDED = (BASE + 'main/MissionGroup/p25_akagi_a7c8120e32031b651d44/'
         'p25_akagi_cd97805fc6d980e003b0/' + GROUP + '/items.level.json')


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024), b''): h.update(chunk)
    return h.hexdigest()


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()


def safe_path(value):
    p = PurePosixPath(value)
    if not value or p.is_absolute() or '..' in p.parts or '\\' in value or ':' in value:
        raise ValueError('Unsafe scene path: '+value)
    return p


def scene_files(tree):
    return {p.relative_to(tree).as_posix():p.read_bytes()
            for p in sorted(Path(tree).rglob('items.level.json'))}


def folder_closure(files):
    """Validate actual NDJSON locations, parents, identities and child-file closure.

    An empty child file contains no records; it must not contain an artificial
    empty JSON object or an additional SimGroup. Parent lookup is deliberately
    independent of dictionary traversal order.
    """
    records = []; names = {}; ids = {}; groups = {}; required = {}
    for path, payload in sorted(files.items()):
        folder = safe_path(path).parent
        for number, line in enumerate(payload.splitlines(), 1):
            if not line.strip(): continue
            row = json.loads(line)
            if not isinstance(row, dict) or not isinstance(row.get('name'), str) or not row['name']:
                raise ValueError('Invalid named scene record: '+path+':'+str(number))
            safe_path(row['name'])
            if '/' in row['name']: raise ValueError('Scene name cannot contain folder separators')
            if row['name'] in names: raise ValueError('Duplicate scene name: '+row['name'])
            names[row['name']] = (row, folder)
            if row.get('persistentId'):
                if row['persistentId'] in ids: raise ValueError('Duplicate scene persistent ID')
                ids[row['persistentId']] = row['name']
            records.append(row)
            if row.get('class') == 'SimGroup':
                child = str(folder/row['name']/'items.level.json')
                groups[row['name']] = row
                required[child] = row['name']
    for name, (row, folder) in names.items():
        parent = row.get('__parent')
        if parent:
            if parent not in groups: raise ValueError('Unresolved SimGroup parent: '+parent)
            parent_folder = names[parent][1]/parent
            if folder != parent_folder: raise ValueError('Record not in declared parent folder: '+name)
        elif str(folder) != BASE+'main':
            raise ValueError('Non-root record omitted parent: '+name)
    missing = sorted(set(required)-set(files))
    unexpected = sorted(set(files)-set(required)-{BASE+'main/items.level.json'})
    if unexpected: raise ValueError('Scene folders without owning SimGroup: '+str(unexpected))
    return {'scene_records':len(records), 'SimGroups':len(groups),
            'missing_child_files':missing,
            'empty_child_files':sorted(p for p in required if p in files and not files[p].strip()),
            'required_child_files':sorted(required),
            'classes':{c:sum(r.get('class')==c for r in records) for c in sorted({r['class'] for r in records})}}


def repaired_scene(files):
    before = folder_closure(files)
    if before['missing_child_files'] != [ADDED]:
        raise ValueError('Only the frozen known empty-cloud-group defect is supported')
    fixed = dict(files); fixed[ADDED] = b''
    after = folder_closure(fixed)
    if after['missing_child_files']: raise ValueError('Incomplete scene folder closure')
    if before['scene_records'] != after['scene_records']: raise ValueError('Scene inventory changed')
    return fixed, before, after


def verify_input():
    for name, expected in [('not_so_japan_toge.zip',PACKAGE_SHA),('manifest.json',MANIFEST_SHA),('registry.json',REGISTRY_SHA)]:
        if sha(ACCEPTED/name) != expected: raise ValueError('Frozen P2.5 input changed: '+name)
    manifest = json.loads((ACCEPTED/'manifest.json').read_bytes())
    expected_files = {r['path']:r for r in manifest['files']}
    tree = ACCEPTED/'engineering_tree'
    actual = {p.relative_to(tree).as_posix():p for p in tree.rglob('*') if p.is_file()}
    if set(actual) != set(expected_files): raise ValueError('Frozen tree membership changed')
    for name, path in actual.items():
        row = expected_files[name]
        if path.stat().st_size != row['size_bytes'] or sha(path) != row['sha256']:
            raise ValueError('Frozen payload changed: '+name)
    return manifest


def write_zip(target, tree, files):
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for row in sorted(files, key=lambda r:r['path']):
            name = row['path']; safe_path(name)
            info = zipfile.ZipInfo(name,date_time=(2020,1,1,0,0,0))
            info.compress_type = zipfile.ZIP_DEFLATED
            # One member at a time; preserve the established ZipInfo defaults.
            z.writestr(info,(tree/name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)


def build(output):
    output = Path(output).resolve()
    if output.parent != (ROOT/'build/p25r_combined').resolve() or not output.name.startswith('release') or output.exists():
        raise ValueError('Use a fresh ignored build/p25r_combined/release* directory')
    manifest = verify_input()
    _, before, after = repaired_scene(scene_files(ACCEPTED/'engineering_tree'))
    output.mkdir(parents=True)
    for name in ('engineering_tree','manifests','source_metadata'):
        shutil.copytree(ACCEPTED/name,output/name)
    shutil.copyfile(ACCEPTED/'registry.json',output/'registry.json')
    target = output/'engineering_tree'/ADDED
    target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(b'')
    revised = copy.deepcopy(manifest)
    revised['files'].append({'path':ADDED,'size_bytes':0,'sha256':hashlib.sha256(b'').hexdigest()})
    revised['files'].sort(key=lambda r:r['path'])
    revised['packaging_revision'] = {'schema':'nsjt-p25r-empty-group-1',
        'accepted_package_sha256':PACKAGE_SHA,'accepted_manifest_sha256':MANIFEST_SHA,
        'accepted_registry_sha256':REGISTRY_SHA,'changed_runtime_payloads':[],
        'added_runtime_payloads':[ADDED],'removed_runtime_payloads':[],
        'source_equivalent_scene_records_unchanged':True,
        'native_scene_loader_fix':'Unknown until separately approved native observation'}
    (output/'manifest.json').write_bytes(json_bytes(revised))
    (output/'NOT_RUNTIME_AUTHORIZED.txt').write_text('Static P2.5R derivative; no staging or launch authorized.\n',encoding='utf-8')
    evidence = {'schema':'nsjt-p25r-scene-packaging-1','before':before,'after':after,
        'only_added_runtime_member':ADDED,'new_payload_bytes':0,
        'accepted_payload_count':len(manifest['files']),'unchanged_payload_count':len(manifest['files']),
        'registry_sha256':sha(output/'registry.json'),
        'unchanged_source_counts':manifest['combined_original_counts'],
        'static_folder_closure':'Verified by test','native_error_absence':'Unknown; not launched'}
    (output/'packaging_revision.local.json').write_bytes(json_bytes(evidence))
    package = output/'not_so_japan_toge.zip'
    write_zip(package,output/'engineering_tree',revised['files'])
    record = {'path':package.name,'sha256':sha(package),'size_bytes':package.stat().st_size,
        'manifest_sha256':sha(output/'manifest.json'),'registry_sha256':sha(output/'registry.json'),
        'runtime_authorized':False,'native_acceptance':'Unknown','static_preparation_ready':True}
    (output/'package.local.json').write_bytes(json_bytes(record))
    return record


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    print(json.dumps(build(args.output),sort_keys=True))
