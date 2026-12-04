"""Deterministic complete-source Akina compiler with an explicit release gate.

Writes only a fresh ignored build directory. A blocked compilation is a complete
disposition/engineering tree, NOT a stageable complete-stage candidate. No game,
profile, installation, registry or Steam mutations are implemented here.
"""
from __future__ import annotations
import argparse
import copy
import json
from pathlib import Path
import zipfile

import p22_import as common
from p24_assets import compile_assets, path_key, walk, assign, digest, ROOT, LEVEL
from p24_scene import compile_scene, SYMBOL_FIELDS
from p24_forest_terrain import (SOURCE, SOURCE_SHA256, inspect_requirements,
                               compile_forest_terrain, TERRAIN_MATERIAL_MEMBER)
from p24_controller import compile_controller
from p1_geometry import load_scene_records

BASE = 'levels/' + LEVEL + '/'
DEFAULT_BUILD = ROOT / 'build/p24_akina/release02'
CONFIG = ROOT / 'configs/p24_akina.json'


def merge(files, extra):
    for path, payload in extra.items():
        common.safe_member(path)
        if path in files and files[path] != payload:
            raise ValueError('Conflicting compiler outputs: ' + path)
        files[path] = payload


def release_gate(manifest):
    """Static gate never claims native compatibility, and cannot waive blockers."""
    if manifest.get('blockers') or not manifest.get('dependency_closure_complete'):
        raise ValueError('Complete-stage release blocked: unresolved required source contracts')
    expected = {'source_records':1047, 'TSStatic':1008, 'forest_placements':44024,
                'forest_types':20, 'DAE':744, 'material_definitions':81, 'source_members':1058}
    if manifest.get('source_counts') != expected:
        raise ValueError('Complete-stage source completeness mismatch')
    if manifest.get('source_zip_runtime_dependencies') != []:
        raise ValueError('Original stage ZIP runtime dependency')
    if manifest.get('placement') != {'translation_m':[0,0,0],'yaw_degrees':0,'scale':1}:
        raise ValueError('Unauthorized stage placement')
    return True


def config_read(path=CONFIG):
    value=common.plain_json(Path(path).read_bytes())
    if value != {'schema':'nsjt-complete-stage-1','compiler_version':1,'seed':2401,
        'level':LEVEL,'stage':'akina','translation_m':[0,0,0],'yaw_degrees':0,'scale':1,
        'preserve_source_field_omissions':True,'source_zip_runtime_dependencies':False,
        'controller':'project-owned-scoped-read-only-freeroam',
        'unresolved_required_resource_policy':'block-release-retain-engineering-tree',
        'terrain_material_policy':'defer-ambiguous-registration-preserve-source-binary',
        'connectors':False,'runtime_authorized':False}:
        raise ValueError('Only the authorized identity-placement Akina static scope is supported')
    return value


def compile_all(config=CONFIG):
    cfg=config_read(config)
    assets = compile_assets()
    registry, files = assets['registry'], assets['files']
    asset_report = assets['report']
    requirements = inspect_requirements()
    names = {}
    by_member = {r['source_member']:r for r in asset_report['resources'] if r['kind']=='mesh'}
    typed_ledger = []
    media_by_path={path_key(r['source_member']):r for r in asset_report['resources'] if r['kind'] in ('texture','image')}
    # Canonical typed forest resources have stable registry identities, while
    # native managedItemData discovery owns the compiled type table.
    for row in requirements['definitions']:
        kind, key, definition = row['kind'], row['source_key'], row['definition']
        deps = {}
        if kind == 'forest_type':
            member = next((k for k in by_member if path_key(k)==path_key(definition['shapeFile'])), None)
            if member is None:
                raise ValueError('Required forest mesh is not canonically imported')
            deps['shapeFile'] = by_member[member]['canonical_id']
        semantic = {k:v for k,v in definition.items() if k not in ('name','internalName')}
        if kind == 'forest_type':
            semantic['shapeFile'] = 'canonical://' + deps['shapeFile']
        else:
            for edge in requirements['asset_references']:
                if edge.get('source_key')!=key or edge['source_member']!=row['source_member']:
                    continue
                media=media_by_path.get(path_key(edge['source_path']))
                if media:
                    deps[edge['field']]=media['canonical_id']
                    semantic[edge['field']]='canonical://'+media['canonical_id']
                else:
                    semantic[edge['field']]='unavailable://'+digest(edge['source_path'].encode())
        resource = registry.register(resource_type=kind, archive_sha256=SOURCE_SHA256,
            virtual_path=row['source_member'], original_name=key,
            content_sha256=digest(common.canonical(definition)), semantics=semantic,
            dependencies=deps, equivalence='unique', extension='.json',
            provenance={**common.RIGHTS,'archive_name':SOURCE.name},
            evidence={'status':'Verified by static source comparison','basis':'Typed definition; all nonidentity attributes retained'},
            transformation_history=[{'operation':'typed canonical registration','version':1}])
        names[kind + ':' + key] = resource['runtime_name']
        typed_ledger.append({**row,'canonical_id':resource['canonical_id'],
                             'canonical_name':resource['runtime_name'],
                             'output':BASE + resource['output_path'],
                             'disposition':'Canonically imported' if kind=='forest_type' else
                                           'Blocked pending terrain material lookup/dependency resolution'})
    forest = compile_forest_terrain(assets['asset_paths'], names, defer_terrain_registration=True)
    merge(files, forest['files'])
    managed = common.plain_json(files[BASE+'art/forest/managedItemData.json'])
    for row in typed_ledger:
        if row['kind']=='forest_type':
            files[row['output']] = common.json_bytes(managed[row['canonical_name']])
    # Exact source spellings are bridged only after canonical/source resolution.
    from p24_base_game import inspect as inspect_base_game
    base = inspect_base_game()
    paths = {k:'/'+v.lstrip('/') for k,v in base['asset_paths'].items()}
    symbolic = {**base['reference_names'], **assets['symbols']}
    canonical = {path_key(k):v for k,v in assets['asset_paths'].items()}
    with zipfile.ZipFile(SOURCE) as archive:
        records = load_scene_records(archive)
        source_info = common.plain_json(archive.read('levels/gameproject_akina_day_dry/info.json'))
        for record in records:
            for keys, value in walk(record):
                if not isinstance(value,str) or not value:
                    continue
                if value.startswith(('/levels/','levels/','/art/','art/','/core/','core/','/vehicles/','vehicles/')):
                    normalized = path_key(value)
                    target = canonical.get(normalized)
                    if not target and normalized.endswith('.png'):
                        candidate = canonical.get(normalized[:-4]+'.dds')
                        if candidate:
                            target = candidate[:-4]+'.png'
                    if target:
                        paths[value] = target
        scene_files, scene = compile_scene(paths, symbolic)
        merge(files, scene_files)
        controller_materials = {r['source_name']:r['generated']['name'] for r in asset_report['materials']
                                if r.get('generated',{}).get('class','').lower()=='material'}
        controller = compile_controller(scene, controller_materials)
        merge(files, controller['files'])
        info = copy.deepcopy(scene['spawn_metadata']['generated'])
        for keys, value in list(walk(info)):
            if isinstance(value,str):
                relative = 'levels/gameproject_akina_day_dry/' + value
                output = canonical.get(path_key(value)) if value.startswith(('/levels/','levels/')) else canonical.get(path_key(relative))
                if output:
                    assign(info, keys, output)
        info['title'] = 'Not so Japan Toge — Akina engineering compilation (BLOCKED)'
        info['description'] = 'Private incomplete P2.4 engineering tree. Not approved for native staging. No connector.'
        # Preserve original credits and feature claims in the ledger; they are
        # not native validation of this imported level.
        info.pop('license', None)
        files[BASE+'info.json'] = common.json_bytes(info)
        files[BASE+'main.decals.json'] = archive.read('levels/gameproject_akina_day_dry/main.decals.json')
        sites_member = 'levels/gameproject_akina_day_dry/city.sites.json'
        sites = common.plain_json(archive.read(sites_member))
        sites['dir'] = '/' + BASE
        for index, spot in enumerate(sites.get('parkingSpots',[])):
            spot['name'] = 'akina__' + spot['name']
        files[BASE+'city.sites.json'] = common.json_bytes(sites)
        # Keep raw unsupported/optional editor, plate, CK and gameplay metadata
        # outside the runtime tree. No unadapted source controller is executed.
        metadata = {r['source_member']:archive.read(r['source_member']) for r in asset_report['members']
                    if not r['source_member'].endswith('/') and not r['outputs']}

    blockers = [dict(scope='assets',**b) for b in asset_report['blockers']]
    for scope, report in [('scene',scene),('forest_terrain',forest['report']),
                          ('controller',controller['report']),('base_game',base['report'])]:
        blockers.extend(dict(scope=scope,**b) for b in report.get('blockers',[]))
    # Optional disabled satellite feature is not a driving-geometry omission.
    # It still prevents a claim of complete source behavior/resource equivalence.
    for b in blockers:
        b['impact'] = 'required-resource-or-contract' if b['scope']!='controller' else 'controller-adapter'
        if 'satview' in str(b.get('owner','')) or 'akina_sat' in str(b.get('source_reference','')):
            b['impact'] = 'disabled-source-bigmap-feature'
        if b.get('code')=='UNRESOLVED_CLONE_PROVENANCE':
            b['impact'] = 'native-effect-unknown-source-metadata-retained'
    source_counts = {'source_records':len(scene['objects']), 'TSStatic':scene['counts']['classes']['TSStatic'],
        'forest_placements':forest['report']['counts']['forest_placements'],
        'forest_types':forest['report']['counts']['forest_types'], 'DAE':len(asset_report['meshes']),
        'material_definitions':len(asset_report['materials']),
        'source_members':sum(not r['source_member'].endswith('/') for r in asset_report['members'])}
    ledger = copy.deepcopy(asset_report['members'])
    source_scene_members = {r['source_member'] for r in scene['objects']}
    forest_members = {r['source_member']:r['canonical_member'] for r in forest['report']['forest_files']}
    for row in ledger:
        member = row['source_member']
        if member in source_scene_members:
            selected = [r for r in scene['objects'] if r['source_member']==member]
            row.update(disposition='Canonically imported', outputs=sorted({r['output_file'] for r in selected}),
                       reason='All source scene records preserved with deterministic identities/reference remaps')
        elif member in forest_members:
            row.update(disposition='Canonically imported',outputs=[forest_members[member]],
                       reason='Every original forest instance retained; only type identity rewritten')
        elif member.endswith('managedItemData.json'):
            row.update(disposition='Canonically imported',outputs=[BASE+'art/forest/managedItemData.json'],
                       reason='All20 typed forest definitions preserve wind/physics fields and canonical shape relationships')
        elif member == TERRAIN_MATERIAL_MEMBER:
            row.update(disposition='Blocked pending a specific technical requirement',outputs=[],
                       reason='Duplicate ASPHALT internalName/persistentId and missing stale diffuseMap; no winner guessed')
        elif member.endswith('terrain.terrain.json'):
            row.update(disposition='Canonically imported',outputs=[forest['report']['terrain']['canonical_metadata_member']],
                       reason='Native datafile rewritten; optional authoring heightmap pointer retained in provenance only')
        elif member.endswith('mainlevel.lua'):
            row.update(disposition='Replaced by a documented project-owned equivalent',outputs=[BASE+'mainLevel.lua'],
                       reason='Single scoped read-only freeroam controller; dynamic feature equivalence explicitly blocked')
        elif member.endswith('city.sites.json'):
            row.update(disposition='Canonically imported',outputs=[BASE+'city.sites.json'],
                       reason='Original parking geometry retained at identity placement; stage-prefixed names/current-level directory')
        elif member.endswith('main.decals.json'):
            row.update(disposition='Canonically imported',outputs=[BASE+'main.decals.json'],reason='Empty source decal instance table preserved byte-identically')
        elif member.endswith('/info.json'):
            row.update(disposition='Replaced by a documented project-owned equivalent',outputs=[BASE+'info.json'],
                       reason='Project title/scope; both mapped source spawns and existing available previews; original feature claims retained as metadata')
        elif not row['outputs']:
            row['reason'] = ('Source directory retained in inventory' if member.endswith('/') else
                             'Exact source metadata retained outside runtime tree; source UI/license-plate/editor/CK behavior not silently activated')
        relevant_blocks = [b for b in blockers if b.get('owner','').startswith(member) or b.get('source')==member]
        if relevant_blocks:
            row['blockers'] = relevant_blocks
            row['disposition'] = 'Imported geometry/definition with explicit blocked source dependency' if row['outputs'] else 'Blocked pending a specific technical requirement'
    registry.validate()
    manifest = {'schema':'nsjt-p24-complete-akina-1','seed':2401,'level':LEVEL,'config':cfg,
        'status':'INCOMPLETE BLOCKED ENGINEERING TREE — not a complete-stage runtime candidate',
        'source_sha256':SOURCE_SHA256,'source_counts':source_counts,
        'source_directory_entries':sum(r['source_member'].endswith('/') for r in asset_report['members']),
        'placement':{'translation_m':[0,0,0],'yaw_degrees':0,'scale':1},
        'source_zip_runtime_dependencies':[],'dependency_closure_complete':False,
        'runtime_ready':False,'runtime_launched':False,'full_source_behavior_equivalent':False,
        'blockers':blockers,'optional_behavior_limitations':controller['report']['complete_acceptance_blockers'],
        'source_to_generated_ledger':'manifests/source_disposition.json',
        'files':[{'path':p,'size_bytes':len(b),'sha256':digest(b)} for p,b in sorted(files.items())],
        'rights':common.RIGHTS,'runtime_package':None}
    from p24_ground_models import inspect as inspect_ground_models
    reports = {'assets':asset_report,'scene':scene,'forest_terrain':forest['report'],
               'controller':controller['report'],'base_game':base['report'],
               'typed_resources':typed_ledger,'source_disposition':ledger,
               'ground_models':inspect_ground_models()}
    return {'files':files,'metadata':metadata,'registry':registry,'manifest':manifest,'reports':reports}


def write_build(output=DEFAULT_BUILD):
    output = Path(output).resolve()
    intended = (ROOT/'build/p24_akina').resolve()
    if output.parent != intended or not output.name.startswith('release') or output.exists():
        raise ValueError('Only a fresh release directory within build/p24_akina is allowed')
    result = compile_all()
    output.mkdir(parents=True)
    for path, payload in result['files'].items():
        target = output/'engineering_tree'/path
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(payload)
    for path, payload in result['metadata'].items():
        common.safe_member(path)
        target = output/'source_metadata'/path
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(payload)
    for name, value in result['reports'].items():
        path = output/'manifests'/(name+'.json')
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(common.json_bytes(value))
    result['registry'].save(output/'registry.json')
    (output/'manifest.json').write_bytes(common.json_bytes(result['manifest']))
    # Packaging is deliberately unavailable while required source ambiguity exists.
    (output/'NOT_RUNTIME_READY.txt').write_text(result['manifest']['status']+'\n',encoding='utf-8')
    print(json.dumps({'output':str(output),'status':result['manifest']['status'],
                      'counts':result['manifest']['source_counts'],'blockers':len(result['manifest']['blockers'])}))


def verify_tree(output=DEFAULT_BUILD):
    output = Path(output)
    manifest = common.plain_json((output/'manifest.json').read_bytes())
    actual = {str(p.relative_to(output/'engineering_tree')).replace('\\','/'):p
              for p in (output/'engineering_tree').rglob('*') if p.is_file()}
    if set(actual) != {r['path'] for r in manifest['files']}:
        raise ValueError('Unexpected/missing engineering payload')
    for row in manifest['files']:
        payload = actual[row['path']].read_bytes()
        if len(payload)!=row['size_bytes'] or digest(payload)!=row['sha256']:
            raise ValueError('Engineering payload mismatch: '+row['path'])
    if digest(SOURCE.read_bytes())!=manifest['source_sha256']:
        raise ValueError('Source archive changed')
    from p22_registry import CanonicalRegistry
    CanonicalRegistry.load(output/'registry.json').validate()
    if any(output.glob('*.zip')):
        raise ValueError('Blocked engineering tree must not have a runtime ZIP')
    return {'status':'Verified by static hashes only','files':len(actual),'runtime_ready':False,
            'blockers':len(manifest['blockers'])}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['build','verify'])
    parser.add_argument('--output',type=Path,default=DEFAULT_BUILD)
    args=parser.parse_args()
    if args.command=='build':write_build(args.output)
    else:print(json.dumps(verify_tree(args.output)))


if __name__=='__main__':main()
