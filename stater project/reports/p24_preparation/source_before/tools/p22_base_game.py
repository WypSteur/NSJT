"""Inspect the bounded installed dependency closure used by the carG fixture.

This reads known ZIP members, not a generic VFS search or engine registration
implementation. PNG->DDS and the one JSON .link chain are observed candidates;
native case/alias resolution, shaders, caches and marker rendering remain
runtime questions. Never writes installation or profiles, or copies payloads.
"""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

from p21b_material import read_support


SCHEMA = 'nsjt-base-game-dependencies-1'
ROOT = Path(__file__).resolve().parents[1]
ENV_MEMBER = 'levels/template/main/MissionGroup/sky_and_sun/items.level.json'
SPAWN_MEMBER = 'levels/template/main/MissionGroup/PlayerDropPoints/items.level.json'
DEFINITIONS = {
    'BNG_Sky_02_cubemap': ('art/cubemaps/BNG_Sky_02/materials.json', 'CubemapData'),
    'BNG_Sunflare_3': ('art/datablocks/lights.datablocks.json', 'LightFlareData'),
    'Moon_Glow_Mat': ('art/skies/night/materials.json', 'Material'),
    'NightCubemap': ('art/skies/night/materials.json', 'CubemapData'),
    'SpawnSphereMarker': ('core/art/datablocks/markers.datablocks.json', 'MissionMarkerData'),
}
SYMBOL_FIELDS = {'globalEnviromentMap': 'BNG_Sky_02_cubemap',
                 'flareType': 'BNG_Sunflare_3', 'moonMat': 'Moon_Glow_Mat',
                 'nightCubemap': 'NightCubemap', 'dataBlock': 'SpawnSphereMarker'}
GRADIENTS = {
    'ambientScaleGradientFile': 'art/sky_gradients/default/gradient_ambient.png',
    'colorizeGradientFile': 'art/sky_gradients/default/gradient_colorize.png',
    'fogScaleGradientFile': 'art/sky_gradients/default/gradient_fog.png',
    'nightFogGradientFile': 'art/sky_gradients/default/gradient_fog.png',
    'nightGradientFile': 'art/sky_gradients/default/gradient_ambient.png',
    'sunScaleGradientFile': 'art/sky_gradients/default/gradient_sunscale.png',
}


def _json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('Duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(data.decode('utf-8-sig'), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def _member(reference):
    if not isinstance(reference, str) or '\\' in reference or ':' in reference:
        raise ValueError('Unsupported virtual reference')
    result = reference.lstrip('/')
    if not result or any(x in ('', '.', '..') for x in result.split('/')):
        raise ValueError('Unsafe virtual reference')
    return result


def _link(data):
    value = _json(data)
    if not isinstance(value, dict) or set(value) != {'path', 'type'} or value['type'] != 'normal':
        raise ValueError('Unsupported .link fields or type')
    _member(value['path'])
    if not value['path'].endswith('.color.png'):
        raise ValueError('Unsupported .link target format')
    return value


def inspect(template_path):
    """Return deterministic byte-backed declarations for the observed fixture.

    Reject unfamiliar requested symbols, gradients, definition dependency
    fields or .link shapes. The template path determines the installed root;
    no registry/process/Steam/profile mutations or implicit fallback mounts.
    """
    template = Path(template_path).resolve()
    if template.name != 'template.zip':
        raise ValueError('Expected installed template.zip')
    installed = template.parents[2]
    engine = installed / 'gameengine.zip'
    sky = installed / 'content/assets/materials/sky.zip'
    evidence, paths, symbols, definitions, dependencies = {}, {}, {}, [], []
    with ExitStack() as stack:
        archives = {str(p): stack.enter_context(zipfile.ZipFile(p)) for p in (template, engine, sky)}
        indices = {}
        for path, archive in archives.items():
            index = {}
            for name in archive.namelist():
                index.setdefault(name.lower(), []).append(name)
            indices[path] = index

        def read(archive_path, requested):
            archive_path = str(archive_path)
            matches = indices[archive_path].get(_member(requested).lower(), [])
            if len(matches) != 1:
                raise ValueError('Missing or ambiguous installed member: ' + requested)
            member = matches[0]
            data = archives[archive_path].read(member)
            item = dict(archive=archive_path, member=member, sha256=hashlib.sha256(data).hexdigest())
            evidence[(archive_path, member)] = item
            return data, item

        def path_reference(requested, consumer, field, allow_link=False):
            member = _member(requested)
            archive = sky if member.startswith('assets/materials/sky/') else engine
            available = indices[str(archive)]
            if member.lower() in available:
                _, proof = read(archive, member)
                chain, resolution = [proof], 'observed-casefold-exact-member'
            elif allow_link and (member + '.link').lower() in available:
                data, link_proof = read(archive, member + '.link')
                link = _link(data)
                # This is intentionally a single supported installed chain,
                # not a recursive path-alias or compiled-texture resolver.
                if requested != 'art/special/BNG_sunFlare_3.png' or link['path'] != '/art/special/BNG_sunFlare_3.color.png':
                    raise ValueError('Uninspected .link chain')
                _, target_proof = read(archive, _member(link['path'])[:-4] + '.dds')
                chain, resolution = [link_proof, target_proof], 'observed-link-and-compiled-dds-candidate'
            elif member.endswith('.png') and (member[:-4] + '.dds').lower() in available:
                _, proof = read(archive, member[:-4] + '.dds')
                chain, resolution = [proof], 'observed-compiled-dds-candidate'
            else:
                raise ValueError('Unresolved installed file dependency: ' + requested)
            entry = dict(requested=requested, resolution=resolution, evidence_chain=chain)
            if requested in paths and paths[requested] != entry:
                raise ValueError('Ambiguous logical dependency')
            paths[requested] = entry
            dependencies.append(dict(consumer=consumer, field=field, **entry))

        env_data, env_proof = read(template, ENV_MEMBER)
        env = [_json(line.encode('utf-8')) for line in env_data.decode('utf-8-sig').splitlines() if line.strip()]
        selected = [r for r in env if r.get('class') in ('LevelInfo', 'ScatterSky')]
        if len(selected) != 2 or {r['class'] for r in selected} != {'LevelInfo', 'ScatterSky'}:
            raise ValueError('Unexpected template environment')
        spawn_data, spawn_proof = read(template, SPAWN_MEMBER)
        spawns = [_json(line.encode('utf-8')) for line in spawn_data.decode('utf-8-sig').splitlines() if line.strip()]
        if len(spawns) != 1 or spawns[0].get('class') != 'SpawnSphere':
            raise ValueError('Unexpected template spawn convention')
        requested = {}
        for record in selected + spawns:
            for field, identity in SYMBOL_FIELDS.items():
                if field not in record:
                    continue
                logical = record[field]
                if not isinstance(logical, str) or logical.lower() != identity.lower() or identity in requested:
                    raise ValueError('Unexpected or repeated requested base-game symbol')
                requested[identity] = dict(logical=logical, field=field, consumer=record.get('name', 'template SpawnSphere'),
                                           source=spawn_proof if record['class'] == 'SpawnSphere' else env_proof)
            for field, value in record.items():
                if field.lower().endswith('gradientfile'):
                    if GRADIENTS.get(field) != value:
                        raise ValueError('Uninspected sky gradient')
                    path_reference(value, record['name'], field)
        if set(requested) != set(DEFINITIONS):
            raise ValueError('Incomplete template symbol set')
        for identity, (member, cls) in DEFINITIONS.items():
            data, proof = read(engine, member)
            objects = _json(data)
            matches = [value for value in objects.values() if isinstance(value, dict) and value.get('name') == identity]
            if len(matches) != 1 or matches[0].get('class') != cls:
                raise ValueError('Missing or unexpected installed definition: ' + identity)
            definition = matches[0]
            request = requested[identity]
            symbols[request['logical']] = dict(identity=identity, **proof,
                definition=definition, requested_field=request['field'], template_source=request['source'],
                case_relation='identical' if request['logical'] == identity else 'case-variant; native resolution unverified')
            definitions.append(dict(identity=identity, definition=definition, **proof))
            if cls == 'CubemapData':
                if set(definition) != {'name', 'class', 'persistentId', 'cubeFace'} or len(definition['cubeFace']) != 6:
                    raise ValueError('Uninspected CubemapData fields')
                expected_faces = ([f'/art/cubemaps/BNG_Sky_02/cubemap/skybox_{i}.dds' for i in range(1, 7)]
                                  if identity == 'BNG_Sky_02_cubemap' else
                                  [f'/art/skies/night/skybox_{i}.color.png' for i in range(1, 7)])
                if definition['cubeFace'] != expected_faces:
                    raise ValueError('Uninspected cubemap face references')
                for i, reference in enumerate(definition['cubeFace']):
                    path_reference(reference, identity, 'cubeFace.' + str(i))
            elif cls == 'LightFlareData':
                if set(definition) != {'name', 'class', 'persistentId', 'Elements', 'flareTexture'}:
                    raise ValueError('Uninspected LightFlareData fields')
                if any(set(element) - {'elementDist', 'elementRect', 'elementRotate', 'elementScale',
                                       'elementTint', 'elementUseLightColor'} for element in definition['Elements']):
                    raise ValueError('Uninspected flare element fields')
                if definition['flareTexture'] != 'art/special/BNG_sunFlare_3.png':
                    raise ValueError('Uninspected flare reference')
                path_reference(definition['flareTexture'], identity, 'flareTexture', allow_link=True)
            elif cls == 'Material':
                if set(definition) != {'name', 'mapTo', 'class', 'persistentId', 'Stages', 'translucent'}:
                    raise ValueError('Uninspected Moon material fields')
                for i, stage in enumerate(definition['Stages']):
                    if set(stage) - {'colorMap', 'emissive', 'vertColor'}:
                        raise ValueError('Uninspected Moon material stage')
                    if stage.get('colorMap'):
                        if stage['colorMap'] != '/assets/materials/sky/Moon_Glow_Mat/moon_wglow.color.png':
                            raise ValueError('Uninspected Moon material reference')
                        path_reference(stage['colorMap'], identity, 'Stages.' + str(i) + '.colorMap')
            elif cls == 'MissionMarkerData':
                if set(definition) != {'name', 'class', 'persistentId', 'category', 'shapeFile'}:
                    raise ValueError('Uninspected marker fields')
                if definition['shapeFile'] != 'core/art/shapes/spawn_arrow.DAE':
                    raise ValueError('Uninspected marker shape reference')
                path_reference(definition['shapeFile'], identity, 'shapeFile')
                marker_bytes, _ = read(engine, definition['shapeFile'])
                marker = ET.fromstring(marker_bytes)
                for element in marker.iter():
                    if element.tag.split('}')[-1] in {'image', 'init_from'} or any(
                            key in {'url', 'target', 'source'} and not value.startswith('#')
                            for key, value in element.attrib.items()):
                        raise ValueError('Uninspected marker DAE external dependency')

    support = read_support(template)
    for item in support['evidence']:
        with zipfile.ZipFile(item['archive']) as archive:
            actual = hashlib.sha256(archive.read(item['member'])).hexdigest()
        if item['sha256'] != actual:
            raise ValueError('Support evidence changed during inspection')
        evidence[(item['archive'], item['member'])] = item
    floor_reference = support['definition']['Stages'][0]['baseColorMap']
    if (floor_reference != '/assets/materials/baked_props/sg_grid_original/sg_grid_original_b.color.png'
            or set(support['definition']) != {'name', 'mapTo', 'class', 'Stages', 'version'}
            or any(set(stage) - {'baseColorMap', 'metallicFactor', 'roughnessFactor'}
                   for stage in support['definition']['Stages'])):
        raise ValueError('Uninspected support-floor dependency fields')
    floor = dict(requested=floor_reference, resolution='observed-support-floor-compiled-dds-candidate',
                 evidence_chain=support['evidence'])
    paths[floor_reference] = floor
    dependencies.append(dict(consumer='sg_grid_original', field='Stages.0.baseColorMap', **floor))
    if len(paths) != 20 or len(symbols) != 5:
        raise ValueError('Observed dependency scope changed')
    return dict(schema=SCHEMA, template_archive=str(template),
                status='Observed installed declarations and Verified byte hashes; runtime resolution Unknown',
                paths=dict(sorted(paths.items())), symbols=dict(sorted(symbols.items())),
                evidence=[evidence[key] for key in sorted(evidence)],
                declaration=dict(environment_source=env_proof, spawn_source=spawn_proof,
                                 definitions=definitions, file_dependencies=dependencies,
                                 support_floor=support, logical_path_count=len(paths),
                                 symbol_count=len(symbols), unique_evidence_members=len(evidence)),
                scope_limit='Declared fixture content closure only. Native global registration/case resolution, '
                            'compiled-texture/link interpretation, engine shaders/caches and marker embedded '
                            'effects require runtime; no claim of complete transitive engine dependency closure.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--template', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / 'reports') or output.exists():
        raise ValueError('Use a new private ignored reports output; never overwrite')
    result = inspect(args.template)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')
    print(json.dumps(dict(status=result['status'], paths=len(result['paths']),
                          symbols=len(result['symbols']), evidence=len(result['evidence']))))


if __name__ == '__main__':
    main()
