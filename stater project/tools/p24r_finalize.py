"""Complete the accepted P24 engineering compiler with observed terrain evidence.

Versioned incremental pass: never reconvert accepted meshes or edit old releases.
Only fresh ignored build directories are writable. No staging or game launch.
"""
from __future__ import annotations
import argparse
import copy
import json
from pathlib import Path
import shutil
import zipfile

import p22_import as common
from p24_assets import ROOT, digest, path_key
from p24_build import BASE, DEFAULT_BUILD, verify_tree, release_gate
from p24_forest_terrain import SOURCE, SOURCE_SHA256, TERRAIN_MATERIAL_MEMBER
from p24r_contracts import interpret_terrain

ACCEPTED_MANIFEST_SHA = 'b92978c6b25ffa493a72da0604e013dbf79db246ea10bdbabfe3ecd9c684c6d1'
REGISTRY_SHA = '305513c988f3e6ef21943f78f1f4fdf08c9c8caa596b6c02239f5ac8b114edd9'
OBSERVATION = ROOT/'reports/p24r_reference_review/observation.local.json'
OBSERVATION_SHA = 'ca001bb01722483313f386c485a664374a4b9d6c3f2b17eff48c044431f6ea1d'
LOGGER_LINES = ROOT/'reports/p24r_runtime01/session_reference01/logger_lines.local.json'
LOGGER_LINES_SHA = '95c67082139243f17e21384e36bf3f46c17e43a70b2267be2702d606168391ff'
DEFAULT_OUTPUT = ROOT/'build/p24r_akina/release01'
ACTIVE_KEY = 'ASPHALT'
INACTIVE_KEY = 'ASPHALT-51011c0e-adbb-44f0-8f9e-6d4592296b43'
CLOUD = 'levels/gameproject_akina_day_dry/main/missiongroup/level_objects/cloud/items.level.json:'
SOUND = 'levels/gameproject_akina_day_dry/main/missiongroup/sounds/items.level.json:4'
SATELLITE = 'levels/gameproject_akina_day_dry/art/satview/satview.dae'
AUTHOR_URI = '/mnt/Data_SSD/gry/etko/akagi_sat.png'
TERRAIN_BRIDGE = BASE+'art/terrain/main.materials.json'


def read(path):
    return common.plain_json(Path(path).read_bytes())


def checked_observation():
    if digest(OBSERVATION.read_bytes()) != OBSERVATION_SHA or digest(LOGGER_LINES.read_bytes()) != LOGGER_LINES_SHA:
        raise ValueError('Reviewed source-reference evidence changed')
    lines = read(LOGGER_LINES)
    if len(lines) != 1 or '|I|' not in lines[0] or 'P24R_REFERENCE|' not in lines[0]:
        raise ValueError('Expected exactly one successful read-only observation')
    raw = json.loads(lines[0].split('P24R_REFERENCE|',1)[1].strip())
    value = read(OBSERVATION)
    if value != raw:
        raise ValueError('Parsed evidence does not match frozen native record')
    validate_binding(value)
    return value


def validate_binding(value):
    decision = interpret_terrain(value)
    if decision.get('variant') != 'available-Akina-texture-variant':
        raise ValueError('Actual TerrainBlock binding does not establish the selected source variant')
    selected = value['selectedMaterials'][0]['material']
    vector = value.get('materialsVector',[])
    if len(vector)!=1 or vector[0].get('luaOneBasedIndex')!=1 or vector[0].get('material')!=selected:
        raise ValueError('Independent native material vector disagrees')
    if selected.get('persistentId')!='51011c0e-adbb-44f0-8f9e-6d4592296b43':
        raise ValueError('Unexpected source terrain identity')
    registered = value.get('registeredDefinitions',[])
    if len(registered)!=2 or selected not in registered:
        raise ValueError('Expected original duplicate registration evidence')
    other = next(r for r in registered if r!=selected)
    if other.get('id')==selected.get('id') or other.get('diffuseMap')!='levels/st_kamuro_judge/art/terrain/LookImTerrainLOL.dds':
        raise ValueError('Inactive duplicate does not match original evidence')
    return decision


def disposition(block):
    """Exact source-contract policy, deliberately not a generic error waiver."""
    b=block
    if b.get('scope')=='forest_terrain' and b.get('code')=='TERRAIN_TYPED_REGISTRATION_UNRESOLVED' and b.get('source_member')==TERRAIN_MATERIAL_MEMBER:
        return ('resolved-mandatory','One observed selected variant; duplicate remains provenance-only, .ter lookup unchanged')
    if b.get('scope')=='assets' and b.get('code')=='MISSING_SOURCE_DEPENDENCY' and b.get('owner')==SATELLITE and b.get('field')=='image/init_from' and b.get('source_reference')==AUTHOR_URI:
        return ('optional-disabled-bigmap','Preserve accepted DAE/URI mapping and cooked texture; hidden noncolliding source object; no bigmap activation')
    if b.get('scope')=='scene' and b.get('code')=='UNRESOLVED_CLONE_PROVENANCE' and b.get('source')==CLOUD+'1' and b.get('field')=='cloneOrigin' and b.get('value')=='clouds':
        return ('retained-dynamic-provenance','CloudLayer reflection lists dynamic metadata; missing literal retained; native effect Unknown')
    if b.get('scope') in ('scene','base_game') and b.get('source')==CLOUD+'2' and b.get('field')=='cubemap0' and b.get('value',b.get('reference'))=='cubemap_ckmorning':
        return ('retained-dynamic-provenance','Exact CloudLayer dynamic field, no invented CubemapData; effect and visual equivalence Unknown')
    if b.get('scope') in ('scene','base_game') and b.get('source')==SOUND and b.get('field')=='track' and b.get('value',b.get('reference'))=='event:>Ambient>3D Shared>Airplanes':
        return ('optional-ambience-unknown','Emitter retained; no exact native track match, no proof of binding/playback; not a geometry/contact dependency')
    raise ValueError('Unresolved mandatory or unexpected contract: '+json.dumps(block,sort_keys=True))


def terrain_payload(typed, assets, observation):
    validate_binding(observation)
    rows=[r for r in typed if r['kind']=='terrain_material']
    if {r['source_key'] for r in rows}!={ACTIVE_KEY,INACTIVE_KEY} or len(rows)!=2:
        raise ValueError('Unexpected typed terrain source set')
    active=next(r for r in rows if r['source_key']==ACTIVE_KEY)
    inactive=next(r for r in rows if r['source_key']==INACTIVE_KEY)
    definition=copy.deepcopy(active['definition'])
    selected=observation['selectedMaterials'][0]['material']
    for field in ('diffuseMap','internalName','groundmodelName','persistentId'):
        if definition.get(field)!=selected.get(field):
            raise ValueError('Typed source definition does not match observed selected fields')
    matches=[r for r in assets['resources'] if path_key(r['source_member'])==path_key(definition['diffuseMap']) and r['kind']=='texture']
    if len(matches)!=1:raise ValueError('Selected terrain texture has no unique canonical resource')
    texture=matches[0]
    definition['diffuseMap']='/'+texture['output']
    definition['name']=active['canonical_name']
    files={active['output']:common.json_bytes(definition),
           TERRAIN_BRIDGE:common.json_bytes({active['canonical_name']:definition})}
    return files, {'active':{**active,'generated':definition,'disposition':'Canonically imported; selected by direct original TerrainBlock observation'},
                   'inactive':{**inactive,'disposition':'Source metadata retained; excluded from active registration for this observed single TerrainBlock',
                               'universally_obsolete_proven':False},
                   'texture':texture,'native_discovery_bridge':TERRAIN_BRIDGE,
                   'lookup_strategy':'Preserve .ter ASPHALT lookup and source internalName; exactly one active TerrainMaterial',
                   'native_canonical_registration':'Unknown until new native test', 'terrain_contact':'Unknown'}


def dependency_check(files, assets, scene, forest, terrain):
    """Check accepted canonical path edges plus the newly completed typed edge."""
    checked=[]
    def require(path, owner):
        key=path.lstrip('/')
        if key not in files:
            # Existing compiler records source image spellings with verified DDS
            # cooked counterpart. This does not fabricate an authoring image.
            cooked=key[:-4]+'.dds' if key.endswith('.png') else None
            if not cooked or cooked not in files:raise ValueError('Missing required canonical dependency: '+owner+' -> '+path)
            checked.append({'owner':owner,'target':path,'cooked_target':cooked})
        else:checked.append({'owner':owner,'target':path})
    for edge in assets['edges']:
        target=edge.get('target')
        if edge.get('owner')==SATELLITE and edge.get('field')=='image/init_from' and edge.get('source_reference')==AUTHOR_URI and target=='/'+BASE+'art/unavailable/cae228dca1d70038d1a0326884694e9d88e377ab1ec6a742620d3c976a0a65da.png':
            # This exact disabled authoring edge is preserved, not resolved.
            continue
        if target and target.lstrip('/').startswith(BASE):require(target,edge['owner'])
    for edge in scene['references']:
        target=edge.get('generated')
        if edge['kind']=='asset-path' and isinstance(target,str) and target.lstrip('/').startswith(BASE):require(target,edge['source'])
    for row in forest['forest_definitions']:require(row['canonical_shape'],row['source_key'])
    require(terrain['active']['generated']['diffuseMap'],ACTIVE_KEY)
    require('/'+forest['terrain']['canonical_member'],'TerrainBlock')
    return {'schema':'nsjt-p24r-required-dependencies-1','status':'Verified by static declared-path closure',
            'required_unresolved':[],'canonical_edges_checked':len(checked),'edges':checked,
            'base_game_boundary':'Unchanged installed declarations/hashes in manifests/base_game.json; opaque audio internals remain Unknown',
            'original_zip_runtime_dependencies':[]}


def compile_completion():
    if digest((DEFAULT_BUILD/'manifest.json').read_bytes())!=ACCEPTED_MANIFEST_SHA or digest((DEFAULT_BUILD/'registry.json').read_bytes())!=REGISTRY_SHA:
        raise ValueError('Accepted compiler inputs changed')
    verify_tree(DEFAULT_BUILD)
    obs=checked_observation()
    manifest=read(DEFAULT_BUILD/'manifest.json')
    reports={p.stem:read(p) for p in (DEFAULT_BUILD/'manifests').glob('*.json')}
    if len(manifest['blockers'])!=7:raise ValueError('Unexpected engineering contract set')
    contracts=[{'original_blocker':b,'disposition':disposition(b)[0],'reason':disposition(b)[1],
                'evidence_sha256':OBSERVATION_SHA,'native_acceptance':'Unknown'} for b in manifest['blockers']]
    files={r['path']:(DEFAULT_BUILD/'engineering_tree'/r['path']).read_bytes() for r in manifest['files']}
    extra,terrain=terrain_payload(reports['typed_resources'],reports['assets'],obs)
    if set(extra)&set(files):raise ValueError('Terrain completion would overwrite accepted output')
    files.update(extra)
    info=read(DEFAULT_BUILD/'engineering_tree'/BASE/'info.json')
    info.update(title='Not so Japan Toge — Akina technical candidate',
                description='Private P2.4R complete Akina dry-freeroam native test candidate; native acceptance pending. No connector.',
                features='Complete source geometry and forest; scoped dry freeroam. Optional source gameplay/audio limitations documented.')
    files[BASE+'info.json']=common.json_bytes(info)
    dependencies=dependency_check(files,reports['assets'],reports['scene'],reports['forest_terrain'],terrain)
    ledger=copy.deepcopy(reports['source_disposition'])
    for row in ledger:
        if row['source_member']==TERRAIN_MATERIAL_MEMBER:
            row.update(disposition='Canonically imported selected variant; inactive duplicate source metadata retained',
                       outputs=sorted(extra),reason='Direct native TerrainBlock/vector observation establishes selected source variant; original source file retained in metadata')
        if row.get('blockers'):
            row['contract_dispositions']=[{'original':b,'disposition':disposition(b)[0],'reason':disposition(b)[1]} for b in row.pop('blockers')]
            if row['source_member']!=TERRAIN_MATERIAL_MEMBER:
                row['disposition']='Canonically imported with explicit optional source-behavior limitation' if row['outputs'] else 'Source metadata retained with explicit optional limitation'
    reports['source_disposition']=ledger
    # Historical component reports remain unchanged evidence, not current gates.
    reports['p24r_resolution']={'schema':'nsjt-p24r-completion-1','evidence_sha256':OBSERVATION_SHA,
        'original_reference_result':'Direct original source terrain attachment observed; no canonical native test yet',
        'terrain':terrain,'contracts':contracts,
        'historical_component_reports':'assets/scene/forest_terrain/base_game retain original pre-resolution blockers verbatim; this exact-source disposition overlay is authoritative for dry-freeroam readiness only',
        'cloneOrigin_policy':'Keep accepted scene bytes: existing target clouds1 remains mapped to deterministic generated identity as provenance; missing clouds literal retained. No native inheritance/effect claim.',
        'readiness':{'engineering_assembly':'Complete, statically verified',
                     'dry_freeroam_technical_candidate':'Prepared; native validation pending',
                     'full_source_behavior_acceptance':'Unknown / incomplete'},
        'unchanged_scope':['all744DAE','all1047scene records','all44024forest placements','allsource media/terrain bytes','registry identities','one project-owned controller']}
    reports['required_dependencies']=dependencies
    oldfiles={r['path']:r for r in manifest['files']}
    delta={'added':sorted(set(files)-set(oldfiles)),
           'changed':[p for p,b in sorted(files.items()) if p in oldfiles and digest(b)!=oldfiles[p]['sha256']],
           'removed':sorted(set(oldfiles)-set(files))}
    if delta['added']!=sorted(extra) or delta['changed']!=[BASE+'info.json'] or delta['removed']:
        raise ValueError('Unexpected change to accepted engineering outputs')
    manifest.update(schema='nsjt-p24r-akina-candidate-1',compiler_pass='p24r-incremental-native-evidence-1',
        status='DRY-FREEROAM TECHNICAL CANDIDATE — native validation pending',
        dependency_closure_complete=True, runtime_ready=False, runtime_preparation_ready=True,
        native_acceptance='Unknown',blockers=[],
        historical_engineering_manifest_sha256=ACCEPTED_MANIFEST_SHA,registry_sha256=REGISTRY_SHA,
        source_reference_evidence_sha256=OBSERVATION_SHA,accepted_tree_delta=delta,
        optional_contract_dispositions='manifests/p24r_resolution.json',
        required_dependency_closure='manifests/required_dependencies.json',
        files=[{'path':p,'size_bytes':len(b),'sha256':digest(b)} for p,b in sorted(files.items())])
    release_gate(manifest)  # Existing strict count/placement/no-source-ZIP checks.
    return files,reports,manifest


def build(output=DEFAULT_OUTPUT):
    output=Path(output).resolve()
    if output.parent!=(ROOT/'build/p24r_akina').resolve() or not output.name.startswith('release') or output.exists():
        raise ValueError('Only fresh ignored P24R release directories are allowed')
    files,reports,manifest=compile_completion()
    package=common.package_bytes(files)
    manifest['runtime_package']={'path':'not_so_japan_toge.zip','size_bytes':len(package),'sha256':digest(package)}
    output.mkdir(parents=True)
    for path,payload in files.items():
        target=output/'runtime_tree'/path
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(payload)
    shutil.copy2(DEFAULT_BUILD/'registry.json',output/'registry.json')
    shutil.copytree(DEFAULT_BUILD/'source_metadata',output/'source_metadata')
    # Retain the complete original terrain JSON (not originally copied by P24).
    with zipfile.ZipFile(SOURCE) as archive:
        target=output/'source_metadata'/TERRAIN_MATERIAL_MEMBER
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.read(TERRAIN_MATERIAL_MEMBER))
    for name,value in reports.items():
        target=output/'manifests'/(name+'.json');target.parent.mkdir(exist_ok=True);target.write_bytes(common.json_bytes(value))
    (output/'manifest.json').write_bytes(common.json_bytes(manifest))
    (output/manifest['runtime_package']['path']).write_bytes(package)
    return {'output':str(output),'package':manifest['runtime_package'],'delta':manifest['accepted_tree_delta'],
            'status':manifest['status'],'counts':manifest['source_counts']}


def verify(output=DEFAULT_OUTPUT,deep=False):
    output=Path(output)
    expected,reports,manifest=compile_completion()
    actual=read(output/'manifest.json')
    package=actual['runtime_package']
    if {k:v for k,v in actual.items() if k!='runtime_package'}!={k:v for k,v in manifest.items() if k!='runtime_package'}:
        raise ValueError('Candidate manifest differs from evidence-driven compilation')
    if digest((output/'registry.json').read_bytes())!=REGISTRY_SHA:raise ValueError('Accepted canonical identities changed')
    for name,value in reports.items():
        if read(output/'manifests'/(name+'.json'))!=value:raise ValueError('Candidate disposition report changed: '+name)
    old_metadata={p.relative_to(DEFAULT_BUILD/'source_metadata').as_posix():p.read_bytes()
                  for p in (DEFAULT_BUILD/'source_metadata').rglob('*') if p.is_file()}
    with zipfile.ZipFile(SOURCE) as source:
        old_metadata[TERRAIN_MATERIAL_MEMBER]=source.read(TERRAIN_MATERIAL_MEMBER)
    new_metadata={p.relative_to(output/'source_metadata').as_posix():p.read_bytes()
                  for p in (output/'source_metadata').rglob('*') if p.is_file()}
    if old_metadata!=new_metadata:raise ValueError('Source provenance metadata changed or incomplete')
    tree=output/'runtime_tree'
    paths={p.relative_to(tree).as_posix() for p in tree.rglob('*') if p.is_file()}
    if paths!=set(expected):raise ValueError('Unexpected/missing runtime payload')
    for path,payload in expected.items():
        if (tree/path).read_bytes()!=payload:raise ValueError('Runtime payload differs: '+path)
    target=output/package['path']
    if package['path']!='not_so_japan_toge.zip' or digest(target.read_bytes())!=package['sha256'] or target.stat().st_size!=package['size_bytes']:
        raise ValueError('Pinned package mismatch')
    with zipfile.ZipFile(target) as archive:
        if len(archive.namelist())!=len(expected) or set(archive.namelist())!=set(expected):raise ValueError('Unexpected package contents')
        for path,payload in expected.items():
            if archive.read(path)!=payload:raise ValueError('Package payload mismatch: '+path)
    deep_result=None
    if deep:
        # Do not relax the accepted source-preservation verifier. Its full checks
        # plus byte-for-byte preservation of every protected candidate payload
        # establish transitive preservation independently of new terrain policy.
        from p24_verify import verify as original_verify
        deep_result=original_verify(DEFAULT_BUILD,all_meshes=True)
    return {'status':'Verified by static comparison; native acceptance Unknown','files':len(paths),
            'counts':actual['source_counts'],'package':package,'deep_accepted_source_verification':deep_result}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['build','verify'])
    parser.add_argument('--output',type=Path,default=DEFAULT_OUTPUT)
    parser.add_argument('--deep',action='store_true')
    args=parser.parse_args()
    print(json.dumps(build(args.output) if args.command=='build' else verify(args.output,args.deep),indent=2))
