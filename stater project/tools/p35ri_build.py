"""Complete corrected integrated release from measured scene/Forest contracts.

Streams the immutable prior package plus metadata; never extracts the full
asset library or launches/stages the game. Existing outputs are never replaced.
"""
import argparse
import copy
import hashlib
import io
import json
from pathlib import Path
import zipfile

import p35_world as world
import p35ri_contract as contract_builder
import p35r_forest_native as forest_native
from p35i_build import write_zip, verify_package
from p30_backend import json_bytes

SCENE=world.DATA/'p35r/scene02'
FAILED=world.DATA/'p35i/release01'
FAILED_SHA='978115181dff3dc3ce8587fab612113d4641341f30e19b1028a6dc1c8e1b9660'
SCENE_SHA='74129746bb7f640e9c24223212518f0a72e2cfe6ade20ec88efae1a4e5ec5e53'
OUT=world.DATA/'p35r/integrated01'


def digest(raw):return hashlib.sha256(raw).hexdigest()


def prepare():
    world.check_pins({FAILED/'not_so_japan_toge.zip':FAILED_SHA,SCENE/'manifest.json':SCENE_SHA})
    evidence=forest_native.load_verified_contract(forest_native.CONTRACT_PATH)
    scene=world.load(SCENE/'manifest.json');placements=scene['stage_placements']
    files={n:(SCENE/'overlay'/n).read_bytes() for n in scene['files']}
    if any(digest(v)!=scene['files'][n] for n,v in files.items()):raise ValueError('Scene recovery component changed')
    forest_files=[];total=0
    with zipfile.ZipFile(FAILED/'not_so_japan_toge.zip') as old:
        for stage,label in world.SOURCES.items():
            source_path=world.SOURCE/(label+'.zip')
            if world.sha(source_path)!=world.SOURCE_PINS[stage]:raise ValueError('Source archive changed')
            report=world.load(world.FORESTS[stage])
            with zipfile.ZipFile(source_path) as src:
                for f in report['forest_files']:
                    member=f['canonical_member'];source=world.lines(src.read(f['source_member']));previous=world.lines(old.read(member))
                    if len(source)!=len(previous) or len(source)!=f['count']:raise ValueError('Forest instance coverage changed')
                    generated=[];canonical_type=Path(member).name.removesuffix('.forest4.json')
                    for a,b in zip(source,previous):
                        if b['type']!=canonical_type or any(b.get(k)!=v for k,v in a.items() if k not in ('type','pos','rotationMatrix')):
                            raise ValueError('Canonical type/source metadata mismatch')
                        generated.append(forest_native.transform_record(a,canonical_type,placements[stage],evidence))
                    files[member]=world.ndjson(generated);total+=len(source)
                    forest_files.append({'stage':stage,'source_member':f['source_member'],'canonical_member':member,'count':len(source),
                        'source_sha256':digest(src.read(f['source_member'])),'failed_sha256':digest(old.read(member)),
                        'generated_sha256':digest(files[member]),'source_metadata_except_typed_transform_preserved':True,
                        'measured_convention':'column','native_uniform_scale':'separate from basis'})
        if total!=69337 or len(forest_files)!=35:raise ValueError('Complete Forest import missing')
        info=json.loads(old.read(world.BASE+'info.json'))
        info['title']='Not so Japan Toge - P3.5R Corrected Integrated Rural Test'
        info['description']='Complete rigid Akina and Akagi, measured native scene/Forest transforms, preserved 7.5 km rural connector and experimental finite source-terrain planes.'
        info['features']='Corrected source-preserving assembly. Native full-world rendering, planar contact and continuous traversal await this separately authorized test.'
        files[world.BASE+'info.json']=json_bytes(info)
        provenance=json.loads(old.read(world.BASE+'nsjt_build_provenance.json'))
        provenance.update(recovery='P3.5R native-correct scene/Forest columns',prior_failed_package_sha256=FAILED_SHA,
            measured_forest_contract_sha256=world.sha(forest_native.CONTRACT_PATH),native_full_world_accepted=False)
        files[world.BASE+'nsjt_build_provenance.json']=json_bytes(provenance)
    ledger=world.load(SCENE/'source_disposition.json')
    if len(ledger)!=2448:raise ValueError('Full source dispositions missing')
    return files,forest_files,ledger


def build(output=OUT):
    output=Path(output)
    if output.exists():raise ValueError('Fresh integrated release required')
    files,forests,ledger=prepare();prior=world.load(FAILED/'manifest.json')
    output.mkdir(parents=True);package=output/'not_so_japan_toge.zip'
    with zipfile.ZipFile(FAILED/'not_so_japan_toge.zip') as base:hashes,inherited=write_zip(package,base,files,[])
    report={'schema':'nsjt-p35r-integrated-release/2','level':'not_so_japan_toge','native_accepted':False,
        'runtime_staging_authorized':False,'game_launch_authorized':False,'static_assembly_ready':True,
        'package_sha256':world.sha(package),'package_bytes':package.stat().st_size,'files':hashes,
        'changed_or_new_members':sorted(set(prior['changed_or_new_members'])|set(files)),
        'recovery_changed_members':sorted(files),'excluded_obsolete_members':prior['excluded_obsolete_members'],
        'inherited_failed_package_payloads_unchanged':inherited,'original_ZIP_runtime_dependencies':[],
        'source_objects':2448,'original_DAE_resources':1355,'forest_placements':69337,'registry_entries':1985,
        'forest_convention':'Native-verified column triplets; scale separate',
        'measured_forest_contract_sha256':world.sha(forest_native.CONTRACT_PATH),
        'selected_route':'haruna_akagi_3_7500_3301','P33_road_landscape_payloads_changed':False,
        'inputs':{str(FAILED/'not_so_japan_toge.zip'):FAILED_SHA,str(SCENE/'manifest.json'):SCENE_SHA,
                  str(forest_native.CONTRACT_PATH):world.sha(forest_native.CONTRACT_PATH)}}
    report['static_package_verification']=verify_package(package,report)
    # Exact regression against every member that is not authorized metadata.
    with zipfile.ZipFile(package) as result,zipfile.ZipFile(FAILED/'not_so_japan_toge.zip') as before:
        if set(result.namelist())!=set(before.namelist()):raise ValueError('Unexpected resource addition/removal')
        for member in before.namelist():
            if member not in files and result.read(member)!=before.read(member):raise ValueError('Inherited resource changed')
    for name,obj in [('manifest.json',report),('source_disposition.json',ledger),('forest_manifest.json',forests),
                     ('registry.json',world.load(FAILED/'registry.json')),
                     ('transformation_ledger.json',world.load(SCENE/'transformation_ledger.json'))]:
        (output/name).write_bytes(json_bytes(obj))
    diagnostic=contract_builder.make(package,output/'manifest.json')
    (output/'diagnostic_contract.json').write_bytes(json_bytes(diagnostic))
    return report


def verify_repeat(output=OUT):
    """Repeat whole compressed output in memory, no redundant 550MB disk copy."""
    files,_,_=prepare();stream=io.BytesIO()
    with zipfile.ZipFile(FAILED/'not_so_japan_toge.zip') as base:write_zip(stream,base,files,[])
    expected=world.load(Path(output)/'manifest.json')['package_sha256']
    if digest(stream.getvalue())!=expected:raise ValueError('Complete package repeat not deterministic')
    return {'whole_zip_repeat_deterministic':True,'sha256':expected,'bytes':stream.tell()}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=OUT);p.add_argument('--repeat',action='store_true');a=p.parse_args()
    value=verify_repeat(a.output) if a.repeat else build(a.output)
    print(json.dumps({k:v for k,v in value.items() if k in ('package_sha256','package_bytes','static_package_verification','whole_zip_repeat_deterministic','sha256','bytes')}))
