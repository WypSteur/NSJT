"""Versioned, metadata-only fix for the observed 0.40.5 selector rejection.

No original/previous release, source geometry or runtime profile is modified.
The native loader owns the level prefix for info.json UI image references.
"""
import argparse
import copy
import json
from pathlib import Path
import shutil
import zipfile

import p22_import as common
import p24r_finalize as accepted
from p24_assets import ROOT, digest
from p24_build import BASE, release_gate

ORIGIN=ROOT/'build/p24r_akina/release01'
OUTPUT=ROOT/'build/p24r_akina/release03'
ORIGIN_MANIFEST_SHA='07aac1fa91979b0c8e9560eb47a53e70094ec93b489227566c1971875dcc1267'
ORIGIN_PACKAGE_SHA='12779e42a98376d5004e3024f0e539447d38cc91812f5357173ff8aed20cf612'
FAILED_LOG=ROOT/'reports/p24r_candidate_runtime02/session_candidate01/runtime/beamng.log'
FAILED_LOG_SHA='362b6bc1f70ce5ae8a9da5821039ef3c7d491419c806747e9f794f64844c403c'
INSTALL=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive')
ENGINE={
 'lua/ge/extensions/core/levels.lua':'20d3586500d85dcf3ee554e5cc7b0959f68616088e2049c29e9da88975f0c123',
 'lua/ge/extensions/freeroam/freeroamConfigurator.lua':'8284592b01a402efdab0ef8fb1cf2d078af5403ff7c05759e0a6f483790977fb',
}


def read(path):return common.plain_json(Path(path).read_bytes())


def image_fields(info):
    for index,value in enumerate(info['previews']):yield ('previews',index),value
    for index,point in enumerate(info['spawnPoints']):yield ('spawnPoints',index,'preview'),point['preview']
    for index,element in enumerate(info['minimap']):yield ('minimap',index,'file'),element['file']


def set_field(value,keys,replacement):
    for key in keys[:-1]:value=value[key]
    value[keys[-1]]=replacement


def level_relative(value,files):
    if not isinstance(value,str) or not value.startswith('/'+BASE):
        raise ValueError('Expected explicit same-level canonical image path')
    member=value.lstrip('/')
    common.safe_member(member)
    if member not in files:raise ValueError('Referenced image is not packaged: '+member)
    relative=member[len(BASE):]
    if not relative or relative.startswith('/') or '..' in relative.split('/') or '\\' in relative:
        raise ValueError('Unsafe relative UI image path')
    return relative


def selector_resolution(info,files):
    """Model only the exact installed prefix/path-existence contract.

    This is static inspection, not native Lua execution or UI acceptance.
    """
    level_dir='/'+BASE.rstrip('/')
    resolved=[{'field':'/'.join(map(str,keys)),'source':value,
               'native_path':level_dir+'/'+value,
               'exists':(level_dir+'/'+value).lstrip('/') in files}
              for keys,value in image_fields(info)]
    preview_paths=[level_dir+'/'+value for value in info['previews']]
    main=level_dir+'/main/'
    validation=[{'path':p,'exists':p.lstrip('/') in files} for p in preview_paths]
    validation.append({'path':main,'exists':any(p.startswith(BASE+'main/') for p in files)})
    return {'resolved_ui_images':resolved,'validation_files':validation,
            'validation_would_pass':all(row['exists'] for row in validation),
            'native_selection_verified':False,
            'basis':'Installed core_levels prefixes all info UI image references; Freeroam validates level previews and entrypoint'}


def transform_info(info,files):
    result=copy.deepcopy(info);edits=[]
    for keys,value in image_fields(info):
        relative=level_relative(value,files)
        set_field(result,keys,relative)
        edits.append({'field':list(keys),'before':value,'after':relative,'same_payload':value.lstrip('/')})
    if len(edits)!=7:raise ValueError('Unexpected original UI image field set')
    if not all(row['exists'] for row in selector_resolution(result,files)['resolved_ui_images']):
        raise ValueError('UI metadata correction still contains a missing image')
    return result,edits


def inputs():
    if digest((ORIGIN/'manifest.json').read_bytes())!=ORIGIN_MANIFEST_SHA:raise ValueError('Frozen original candidate manifest changed')
    if digest((ORIGIN/'not_so_japan_toge.zip').read_bytes())!=ORIGIN_PACKAGE_SHA:raise ValueError('Frozen tested package changed')
    if digest(FAILED_LOG.read_bytes())!=FAILED_LOG_SHA:raise ValueError('Failed selector evidence changed')
    for member,expected in ENGINE.items():
        if digest((INSTALL/member).read_bytes())!=expected:raise ValueError('Observed native selector implementation changed')
    accepted.verify(ORIGIN)
    manifest=read(ORIGIN/'manifest.json')
    files={row['path']:(ORIGIN/'runtime_tree'/row['path']).read_bytes() for row in manifest['files']}
    info=read(ORIGIN/'runtime_tree'/BASE/'info.json')
    before=selector_resolution(info,files)
    if before['validation_would_pass']:raise ValueError('Expected observed selector defect is absent')
    fixed,edits=transform_info(info,files)
    files[BASE+'info.json']=common.json_bytes(fixed)
    report={'schema':'nsjt-p24r-selector-correction-1','status':'Verified static metadata correction; native selection/load Unknown',
        'failed_native_log_sha256':FAILED_LOG_SHA,'source_package_sha256':ORIGIN_PACKAGE_SHA,
        'installed_evidence':[{'path':str(INSTALL/p),'sha256':sha} for p,sha in ENGINE.items()],
        'edits':edits,'before':before,'after':selector_resolution(fixed,files),
        'changed_runtime_files':[BASE+'info.json'],'geometry_scene_forest_unchanged':True,
        'registry_unchanged':True,'image_payloads_unchanged':True,
        'spawn_ids_and_geometry_unchanged':True,'native_selection_verified':False,
        'missing_preview_policy':'No fabricated fallback: both existing packaged spawn images now resolve through supported relative metadata',
        'signature_warning':'setSpawnPoint warning observed; no engine/signature changes, not the traced validation failure cause'}
    manifest.update(schema='nsjt-p24r-akina-selector-candidate-1',
                    compiler_pass='p24r-installed-selector-metadata-1',
                    selector_correction={k:report[k] for k in ['source_package_sha256','changed_runtime_files','geometry_scene_forest_unchanged','native_selection_verified']},
                    selector_correction_report='manifests/selector_correction.json',
                    files=[{'path':p,'size_bytes':len(b),'sha256':digest(b)} for p,b in sorted(files.items())])
    release_gate(manifest)
    return files,report,manifest


def build(output=OUTPUT):
    output=Path(output).resolve()
    if output.parent!=(ROOT/'build/p24r_akina').resolve() or not output.name.startswith('release') or output.exists():
        raise ValueError('Only a fresh ignored P24R release directory may be written')
    files,report,manifest=inputs()
    package=common.package_bytes(files)
    manifest['runtime_package']={'path':'not_so_japan_toge.zip','size_bytes':len(package),'sha256':digest(package)}
    output.mkdir(parents=True)
    for path,payload in files.items():
        target=output/'runtime_tree'/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(payload)
    shutil.copy2(ORIGIN/'registry.json',output/'registry.json')
    shutil.copytree(ORIGIN/'source_metadata',output/'source_metadata')
    shutil.copytree(ORIGIN/'manifests',output/'manifests')
    (output/'manifests/selector_correction.json').write_bytes(common.json_bytes(report))
    (output/'manifest.json').write_bytes(common.json_bytes(manifest))
    (output/'not_so_japan_toge.zip').write_bytes(package)
    return {'output':str(output),'package':manifest['runtime_package'],'changed_runtime_files':report['changed_runtime_files'],
            'metadata_image_reference_edits':len(report['edits']),'native_selection':'Unknown'}


def verify(output=OUTPUT):
    output=Path(output);files,report,manifest=inputs();actual=read(output/'manifest.json')
    if {k:v for k,v in actual.items() if k!='runtime_package'}!={k:v for k,v in manifest.items() if k!='runtime_package'}:raise ValueError('Revised candidate manifest mismatch')
    tree=output/'runtime_tree';paths={p.relative_to(tree).as_posix() for p in tree.rglob('*') if p.is_file()}
    if paths!=set(files):raise ValueError('Unexpected or missing runtime payload')
    for path,payload in files.items():
        if (tree/path).read_bytes()!=payload:raise ValueError('Unexpected payload mutation: '+path)
    for folder in ['source_metadata','manifests']:
        old={p.relative_to(ORIGIN/folder).as_posix():p.read_bytes() for p in (ORIGIN/folder).rglob('*') if p.is_file()}
        new={p.relative_to(output/folder).as_posix():p.read_bytes() for p in (output/folder).rglob('*') if p.is_file()}
        if folder=='manifests':old['selector_correction.json']=common.json_bytes(report)
        if old!=new:raise ValueError('Source preservation manifest/provenance changed')
    if (output/'registry.json').read_bytes()!=(ORIGIN/'registry.json').read_bytes():raise ValueError('Canonical registry changed')
    package=actual['runtime_package'];target=output/package['path']
    if package['path']!='not_so_japan_toge.zip' or digest(target.read_bytes())!=package['sha256'] or target.stat().st_size!=package['size_bytes']:raise ValueError('Revised package pin mismatch')
    with zipfile.ZipFile(target) as z:
        if len(z.namelist())!=len(files) or set(z.namelist())!=set(files):raise ValueError('Unexpected package members')
        if any(z.read(p)!=b for p,b in files.items()):raise ValueError('ZIP/tree payload mismatch')
    return {'status':'Verified static UI correction; native acceptance Unknown','files':len(files),
            'image_reference_edits':len(report['edits']),'validation_paths':report['after']['validation_files'],
            'source_counts':actual['source_counts'],'package':package}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['build','verify']);parser.add_argument('--output',type=Path,default=OUTPUT)
    a=parser.parse_args();print(json.dumps(build(a.output) if a.command=='build' else verify(a.output),indent=2))
