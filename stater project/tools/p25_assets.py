"""Complete Akagi canonical resource compilation, never runtime staging.

An unresolved source edge is a recorded blocker, not a fabricated payload.
Blocked output is an engineering tree only and cannot be released by this API.
"""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import uuid
import zipfile

import p22_import as common
from p22_registry import CanonicalRegistry, material_semantics
from p24_dae import convert_dae, verify_dae, inspect_dae, source_material_names, VERSION
from p21_probe import PILOTS
from p24_assets import digest, path_key, walk, assign, texture_edges, TEXTURE_FIELDS, MEDIA

ROOT = Path(__file__).resolve().parents[1]
LEVEL = 'not_so_japan_toge'
SOURCE_SHA256 = PILOTS['akagi'][1]
SOURCE = ROOT.parent / 'Initial D The Arcade Map Ports' / (PILOTS['akagi'][0] + '.zip')
SEED_REGISTRY = ROOT / 'build/p24r_akina/release03/registry.json'


def namespaced_persistent_id(member, name, canonical_id):
    """Generated identity only, scoped to exact immutable source and resource."""
    identity='nsjt:p25:material:'+SOURCE_SHA256+':'+member+':'+name+':'+canonical_id
    return str(uuid.uuid5(uuid.NAMESPACE_URL,identity))


def compile_assets(source=SOURCE, registry_in=SEED_REGISTRY, level=LEVEL):
    source = Path(source)
    if common.digest(source.read_bytes()) != SOURCE_SHA256:
        raise ValueError('Immutable Akagi archive mismatch')
    registry = copy.deepcopy(registry_in) if isinstance(registry_in, CanonicalRegistry) else CanonicalRegistry.load(Path(registry_in))
    initial = registry.to_dict()
    seed_hash = digest(common.canonical(initial)) if isinstance(registry_in, CanonicalRegistry) else digest(Path(registry_in).read_bytes())
    sharing_deferrals, persistent_id_remappings = [], []
    files, asset_paths, symbols, resources, blockers, edges = {}, {}, {}, [], [], []
    members, materials, meshes = [], [], []
    base = 'levels/' + level + '/'
    source_mapping = {(r['resource_type'], r['virtual_path'], r['original_name']): r
                      for r in initial['sources'] if r['archive_sha256'] == SOURCE_SHA256}
    outputs_by_member = {}
    aliases = {}

    def put(path, data):
        common.safe_member(path)
        if path in files and files[path] != data:
            raise ValueError('Conflicting canonical payload: ' + path)
        files[path] = data

    def registration(kind, member, payload, semantics, *, name='', deps=None, extension='', context=None,
                     equivalence='exact', old_compatible=False):
        existing = source_mapping.get((kind, member, name))
        if existing:
            resource = registry.resources[existing['canonical_id']]
            if existing['content_sha256'] != digest(payload):
                raise ValueError('Existing canonical source payload changed')
            if not old_compatible:
                raise ValueError('Existing registry semantics require explicit compatibility check')
            if deps is not None and resource['dependencies'] != deps:
                raise ValueError('Existing resource dependency contract changed')
            return resource
        kwargs = dict(resource_type=kind, archive_sha256=SOURCE_SHA256, virtual_path=member,
            original_name=name, content_sha256=digest(payload), semantics=semantics, dependencies=deps,
            extension=extension, context=context, equivalence=equivalence,
            provenance={**common.RIGHTS, 'archive_name': source.name},
            evidence={'status':'Verified by static test', 'complete_semantics':True,
                      'basis':'Typed source fields preserved; generated identities/references only'},
            transformation_history=[{'operation':'P2.5 Akagi canonical resource compilation','version':1}])
        # Alias lists are derived from source mappings. Do not mutate an accepted
        # seed resource's aliases by adding a new stage source to that resource.
        trial = CanonicalRegistry(); trial.resources = registry.resources.copy()
        candidate = trial.register(**kwargs)
        if candidate['canonical_id'] in {r['canonical_id'] for r in initial['resources']}:
            sharing_deferrals.append({'source_member':member,'resource_type':kind,'source_name':name,
                'equivalent_seed_candidate':candidate['canonical_id'],'reason':'Accepted seed alias lists remain exactly frozen; explicit unique source variant instead of alias extension'})
            kwargs['equivalence']='unique'
        return registry.register(**kwargs)

    def record(member, resource, output, kind, **extra):
        outputs_by_member.setdefault(member, []).append(output)
        resources.append({'source_member':member, 'canonical_id':resource['canonical_id'],
                          'output':output, 'kind':kind, **extra})

    with zipfile.ZipFile(source) as archive:
        index = {path_key(n): n for n in archive.namelist() if not n.endswith('/')}
        if len(index) != sum(not n.endswith('/') for n in archive.namelist()):
            raise ValueError('Ambiguous source member aliases')

        def resolve(reference, relative_to=None):
            value = reference
            if not re.match(r'^/?(?:levels|art|vehicles|core)/', value, re.I) and relative_to:
                value = str(PurePosixPath(relative_to).parent / value)
            try:
                key = path_key(value)
            except ValueError:
                return None
            candidates = [index[key]] if key in index else []
            if key.endswith('.png') and key[:-4] + '.dds' in index:
                candidates.append(index[key[:-4] + '.dds'])
            if len(candidates) > 1:
                raise ValueError('Ambiguous raw/cooked texture edge: ' + reference)
            return candidates[0] if candidates else None

        def unavailable(reference, owner, field):
            output = '/' + base + 'art/unavailable/' + digest(reference.encode()) + PurePosixPath(reference).suffix
            blockers.append({'code':'MISSING_SOURCE_DEPENDENCY','owner':owner,'field':field,
                             'source_reference':reference,'generated_reference':output,
                             'disposition':'Blocked pending original payload or supported behavior disposition'})
            return output

        # Complete source media, including currently unused resources, remain traceable.
        for member in sorted(index.values()):
            suffix = PurePosixPath(member).suffix.lower()
            if suffix not in MEDIA:
                continue
            payload = archive.read(member)
            if suffix == '.dds':
                if payload[:4] != b'DDS ' or len(payload) < 128:
                    raise ValueError('Invalid source DDS')
                ext = next((x for x in ('.color.dds','.normal.dds','.data.dds') if member.lower().endswith(x)), '.dds')
                semantics = {'cooked_format':'dds','interpretation_suffix':ext}
                context = {'interpretation_suffix':ext}
                kind = 'texture'
            elif suffix in {'.png','.jpg','.jpeg'}:
                ext, kind = suffix, 'image'
                semantics = {'encoded_image_format':suffix, 'interpretation':'source field; no recooking'}
                context = None
            else:
                ext, kind, context = suffix, 'audio', None
                semantics = {'encoded_audio_format':suffix,'payload':'unchanged'}
            resource = registration(kind, member, payload, semantics, extension=ext, context=context, old_compatible=True)
            output = base + resource['output_path']
            put(output, payload)
            asset_paths['/' + member] = '/' + output
            record(member, resource, output, kind, source_sha256=digest(payload), payload_unchanged=True)

        def resource_edge(reference, owner, field):
            member = resolve(reference)
            if member and '/' + member in asset_paths:
                output = asset_paths['/' + member]
                row = next(r for r in resources if r['source_member'] == member)
                # Logical PNG names are paired with byte-identical cooked DDS members.
                if reference.lower().endswith('.png') and output.endswith('.dds'):
                    output = output[:-4] + '.png'
                edges.append({'owner':owner,'field':field,'source_reference':reference,
                              'target':output,'canonical_id':row['canonical_id'],'source_member':member})
                return output, row['canonical_id']
            return unavailable(reference, owner, field), None

        definitions = []
        for member in sorted(index.values()):
            if member.endswith('.materials.json'):
                for name, definition in common.plain_json(archive.read(member)).items():
                    definitions.append((member, name, definition))
        # CubemapData precedes materials which name it. Terrain has its own typed compiler.
        for member, name, definition in sorted(definitions, key=lambda r:(r[2]['class'] != 'CubemapData', r[0], r[1])):
            cls = definition['class']
            if cls == 'TerrainMaterial':
                materials.append({'source_member':member,'source_name':name,'source':definition,
                                  'disposition':'Source metadata retained for P2.5 typed terrain compiler; active native terrain policy requires explicit disposition'})
                continue
            if cls not in ('Material','material','CubemapData'):
                raise ValueError('Unreviewed material resource class: ' + cls)
            generated, semantic, dependencies = copy.deepcopy(definition), copy.deepcopy(definition), {}
            for keys, value in texture_edges(definition):
                field = '/'.join(map(str, keys))
                output, rid = resource_edge(value, member + ':' + name, field)
                assign(generated, keys, output)
                assign(semantic, keys, 'canonical://' + rid if rid else 'unavailable://' + digest(value.encode()))
                if rid:
                    dependencies[field] = rid
            if definition.get('cubemap'):
                original = definition['cubemap']
                if original not in symbols:
                    raise ValueError('Unresolved source CubemapData symbol: ' + original)
                generated['cubemap'] = symbols[original]
                dependency = next(r for r in resources if r.get('source_name') == original)
                semantic['cubemap'] = 'canonical://' + dependency['canonical_id']
                dependencies['cubemap'] = dependency['canonical_id']
            resource = registration('material' if cls.lower() == 'material' else 'cubemap', member,
                common.canonical(definition), material_semantics(semantic), name=name, deps=dependencies,
                extension='.materials.json', equivalence='semantic' if cls.lower() == 'material' else 'unique',
                old_compatible=True)
            generated['name'] = resource['runtime_name']
            if cls.lower() == 'material':
                generated['mapTo'] = resource['runtime_name']
            if 'persistentId' in definition:
                replacement=namespaced_persistent_id(member,name,resource['canonical_id'])
                generated['persistentId']=replacement
                persistent_id_remappings.append({'source_member':member,'source_name':name,
                    'canonical_id':resource['canonical_id'],'source_persistent_id':definition['persistentId'],
                    'generated_persistent_id':replacement,'operation':'Deterministic UUIDv5 identity-only remapping; all shader/physical fields preserved'})
            output = base + resource['output_path']
            put(output, common.json_bytes({resource['runtime_name']:generated}))
            # Keep existing accepted registry semantics; only independently necessary identities change.
            symbols[name] = resource['runtime_name']
            if definition.get('mapTo'):
                aliases.setdefault(definition['mapTo'], []).append(resource['runtime_name'])
            record(member, resource, output, 'material-definition', source_name=name)
            materials.append({'source_member':member,'source_name':name,'source':definition,'generated':generated,
                              'canonical_id':resource['canonical_id'],'output':output,
                              'disposition':'Canonically imported'})

        for alias, targets in aliases.items():
            if len(set(targets)) == 1:
                symbols[alias] = targets[0]
            elif alias in symbols:
                raise ValueError('Source identity collides with an ambiguous mapTo')
        for member in sorted(index.values()):
            if not member.endswith('.dae'):
                continue
            payload = archive.read(member)
            try:
                inspected = inspect_dae(payload)
                slots = source_material_names(payload)
            except ValueError as error:
                blockers.append({'code':'UNSUPPORTED_DAE_DIALECT','owner':member,'source_sha256':digest(payload),'reason':str(error),'disposition':'Blocked; original bytes retained in immutable source archive, no approximation emitted'})
                continue
            mapping, dependencies = {}, {}
            for slot in slots:
                if slot not in symbols:
                    blockers.append({'code':'MISSING_MESH_MATERIAL','owner':member,'source_reference':slot})
                    mapping[slot] = 'NSJT_UNAVAILABLE_' + digest(slot.encode())
                else:
                    mapping[slot] = symbols[slot]
                    dependency = next(r for r in resources if r.get('canonical_id') and registry.resources[r['canonical_id']]['runtime_name']==symbols[slot])
                    dependencies['material/' + slot] = dependency['canonical_id']
            uri_map = {}
            for dependency in inspected['external_dae_dependencies']:
                uri = dependency['uri'] if isinstance(dependency, dict) else dependency
                target = resolve(uri, member)
                if target and '/' + target in asset_paths:
                    uri_map[uri] = asset_paths['/' + target]
                    image_resource = next(r for r in resources if r['source_member']==target)
                    dependencies['image/'+uri] = image_resource['canonical_id']
                    edges.append({'owner':member,'field':'image/init_from','source_reference':uri,
                                  'target':uri_map[uri],'canonical_id':image_resource['canonical_id'],
                                  'source_member':target})
                else:
                    uri_map[uri] = unavailable(uri, member, 'image/init_from')
                    edges.append({'owner':member,'field':'image/init_from','source_reference':uri,
                                  'target':uri_map[uri],'canonical_id':None,'source_member':None,
                                  'resolution':'Blocked missing source authoring payload'})
            old = source_mapping.get(('mesh', member, ''))
            if old:
                resource = registry.resources[old['canonical_id']]
                if resource['dependencies'] != dependencies or old['content_sha256'] != digest(payload):
                    raise ValueError('Accepted road mesh source/dependencies changed')
            else:
                resource = registration('mesh', member, payload,
                    {'source_payload_sha256':digest(payload), 'preservation':'strict source attribute/image URI spans; every other byte unchanged'},
                    deps=dependencies, extension='.dae', equivalence='unique')
            generated, preservation = convert_dae(payload, mapping, uri_map or None)
            verify_dae(payload, generated, mapping, uri_map or None)
            output = base + resource['output_path']
            put(output, generated)
            asset_paths['/' + member] = '/' + output
            row = {'source_member':member,'source_sha256':digest(payload),'output':output,
                   'canonical_id':resource['canonical_id'],'slot_map':mapping,'uri_map':uri_map,
                   'preservation':preservation,'source_inspection':inspected}
            meshes.append(row)
            record(member, resource, output, 'mesh', source_sha256=digest(payload), generated_sha256=digest(generated))

        terrain_member = 'levels/gameproject_akagi/terrain.ter'
        payload = archive.read(terrain_member)
        resource = registration('terrain', terrain_member, payload, {'format':'source terrain; no reinterpretation','binary':'unchanged'}, extension='.ter', old_compatible=True)
        output = base + resource['output_path']
        put(output, payload)
        asset_paths['/' + terrain_member] = '/' + output
        record(terrain_member, resource, output, 'terrain', source_sha256=digest(payload), payload_unchanged=True)

        # Every archive entry has a disposition, including directory and optional editor/UI metadata.
        for info in archive.infolist():
            member = info.filename
            members.append({'source_member':member,'source_size_bytes':info.file_size,
                'source_sha256':None if info.is_dir() else digest(archive.read(member)),
                'outputs':sorted(set(outputs_by_member.get(member,[]))),
                'disposition':'Canonically imported' if outputs_by_member.get(member) else 'Source metadata retained',
                'reason':'Typed runtime resource conversion' if outputs_by_member.get(member) else
                         'Directory or source scene/forest/controller/gameplay/editor/UI data; disposition refined by integrated compiler'})
    registry.validate()
    # Append-only means every accepted seed record, including derived alias and
    # decision fields, is exactly retained. No source reassignment or migration.
    now = registry.to_dict()
    for category, identity in [('sources','source_id'),('resources','canonical_id')]:
        current={r[identity]:r for r in now[category]}
        for old in initial[category]:
            if current.get(old[identity])!=old:
                raise ValueError('Accepted seed '+category+' record changed: '+old[identity])
    if digest(source.read_bytes()) != SOURCE_SHA256:
        raise ValueError('Source changed during compilation')
    return {'files':files,'asset_paths':asset_paths,'symbols':symbols,'registry':registry,
            'report':{'schema':'nsjt-p25-akagi-assets-1','status':'Verified by static tests only',
                'source_sha256':SOURCE_SHA256,'seed_registry_sha256':seed_hash,
                'level':level,'resources':resources,'materials':materials,'meshes':meshes,
                'members':members,'edges':edges,'blockers':blockers,'converter_version':VERSION,
                'ambiguous_source_aliases':{k:v for k,v in aliases.items() if len(set(v)) > 1},
                'seed_alias_sharing_deferred':sharing_deferrals,'seed_records_unchanged':True,
                'persistent_id_remappings':persistent_id_remappings,
                'source_zip_runtime_dependencies':[],'runtime_verified':False}}
