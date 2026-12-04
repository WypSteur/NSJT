"""Read-only, bounded installed declarations for full Akina preparation.

No native process, registration, staging, installed writes or payload copies.
Opaque FMOD bank metadata is hashed, never interpreted as proof of an event.
"""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import zipfile

import p22_base_game as base

ROOT = Path(__file__).resolve().parents[1]
INSTALLED = Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive')
SOURCE = ROOT.parent / 'Initial D The Arcade Map Ports/gameproject_akina_day_dry.zip'
METADATA = ROOT / 'build/p22/preparation02/control/manifests/akina_dependencies.json'
SCHEMA = 'nsjt-p24-installed-declarations-1'
MANAGED = 'art/datablocks/managedDatablocks.datablocks.json'
CORE_LIGHTS = 'core/art/datablocks/lights.datablocks.json'
DEFINITIONS = {
    'rain_drop': (MANAGED, 'PrecipitationData'),
    'amb_rain_medium': (MANAGED, 'SFXProfile'),
    'Level_Building_Reverb_Medium': (MANAGED, 'SFXAmbience'),
    'Amb_ATT_Mountain': (MANAGED, 'SFXAmbience'),
    'Amb_EC_Forest_Main': (MANAGED, 'SFXAmbience'),
    'Amb_EC_Forest_Sparse': (MANAGED, 'SFXAmbience'),
    'BlinkLightAnim': (CORE_LIGHTS, 'LightAnimData'),
}
SYMBOL_FIELDS = {
    'ScatterSky': {'flareType', 'moonMat', 'nightCubemap'},
    'LevelInfo': {'soundAmbience'}, 'SFXSpace': {'soundAmbience'},
    'SpawnSphere': {'dataBlock'}, 'Precipitation': {'dataBlock'},
    'SFXEmitter': {'track', 'sourceGroup'}, 'PointLight': {'animationType'},
    'CloudLayer': {'cubemap0'},
}
CLOUDS = {
    'levels/Utah/art/skies/clouds_fluffy.dds': 'Utah.zip',
    'levels/Utah/art/skies/clouds_fluffy_horizon.dds': 'Utah.zip',
    '/levels/automation_test_track/art/skies/SkyNormals_02.dds': 'automation_test_track.zip',
}


def _definition(data, name, expected_class):
    objects = base._json(data)
    if not isinstance(objects, dict):
        raise ValueError('Expected installed definition dictionary')
    matches = [v for v in objects.values() if isinstance(v, dict) and v.get('name') == name]
    if len(matches) != 1 or matches[0].get('class') != expected_class:
        raise ValueError('Missing, ambiguous or incorrectly typed installed definition: ' + name)
    return matches[0]


def _source_requests(archive):
    """Only scene reference fields; retain exact member/line provenance."""
    symbols, paths = [], []
    for member in sorted(n for n in archive.namelist() if n.endswith('/items.level.json')):
        data = archive.read(member)
        for line, text in enumerate(data.decode('utf-8-sig').splitlines(), 1):
            if not text.strip():
                continue
            row = base._json(text.encode('utf-8'))
            cls = row.get('class')
            for field in sorted(SYMBOL_FIELDS.get(cls, ())):
                value = row.get(field)
                if value:
                    if not isinstance(value, str):
                        raise ValueError('Unexpected non-string scene reference')
                    symbols.append(dict(source=member + ':' + str(line), consumer=row.get('name'),
                                        consumer_class=cls, field=field, reference=value))
            if cls == 'CloudLayer' and row.get('texture'):
                paths.append(dict(source=member + ':' + str(line), consumer=row.get('name'),
                                  consumer_class=cls, field='texture', reference=row['texture']))
    return symbols, paths


def inspect(installed_root=INSTALLED, source_archive=SOURCE):
    """Return exact-source maps plus byte-backed evidence, edges and blockers.

    An identity in reference_names means an installed declaration or explicit
    installed API usage was observed. It never claims native registration or
    complete FMOD event decoding. Unresolved required references stay blockers.
    """
    installed = Path(installed_root).resolve()
    baseline = base.inspect(installed / 'content/levels/template.zip')
    evidence, edges, blockers, unknowns = {}, [], [], []
    asset_paths, reference_names = {}, {}
    with zipfile.ZipFile(source_archive) as source:
        source_symbols, source_paths = _source_requests(source)
    with ExitStack() as stack:
        archives, indices = {}, {}

        def read(archive_path, requested):
            archive_path = Path(archive_path)
            key = str(archive_path)
            if key not in archives:
                archives[key] = stack.enter_context(zipfile.ZipFile(archive_path))
                index = {}
                for name in archives[key].namelist():
                    index.setdefault(name.lower(), []).append(name)
                indices[key] = index
            matches = indices[key].get(base._member(requested).lower(), [])
            if len(matches) != 1:
                raise ValueError('Missing or ambiguous installed member: ' + requested)
            member = matches[0]
            data = archives[key].read(member)
            proof = dict(archive=key, member=member, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
            evidence[(key, member)] = proof
            return data, proof

        def loose(relative):
            path = installed / base._member(relative)
            data = path.read_bytes()
            proof = dict(file=str(path), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
            evidence[(str(path), '')] = proof
            return data, proof

        def baseline_symbol(request, identity):
            matches = [v for v in baseline['symbols'].values() if v['identity'] == identity]
            if len(matches) != 1:
                raise ValueError('Missing reused P22 base symbol')
            original = matches[0]
            definition = original['definition']
            read(original['archive'], original['member'])
            for reference in _definition_paths(definition):
                if reference not in baseline['paths']:
                    raise ValueError('Uninspected reused base definition path')
                declaration = baseline['paths'][reference]
                for proof in declaration['evidence_chain']:
                    read(proof['archive'], proof['member'])
                edges.append(dict(consumer=identity, field='installed-definition-path',
                                  reference=reference, resolution=declaration['resolution']))
            reference_names[request['reference']] = identity
            edges.append(dict(request, resolution='verified-installed-definition', native_identity=identity,
                              definition_class=definition['class'], evidence_member=original['member']))

        baseline_aliases = {v['identity'].lower(): v['identity'] for v in baseline['symbols'].values()}
        for request in source_paths:
            requested = request['reference']
            if requested not in CLOUDS:
                blockers.append(dict(request, reason='Uninspected external scene path'))
                continue
            try:
                _, proof = read(installed / 'content/levels' / CLOUDS[requested], requested)
                corrected = ('/' if requested.startswith('/') else '') + proof['member']
                asset_paths[requested] = corrected
                edges.append(dict(request, resolution='verified-installed-member', target=corrected, evidence=proof))
            except (ValueError, OSError, zipfile.BadZipFile) as exc:
                blockers.append(dict(request, reason=str(exc)))

        for request in source_symbols:
            name = request['reference']
            if name.lower() in baseline_aliases:
                baseline_symbol(request, baseline_aliases[name.lower()])
            elif name in DEFINITIONS:
                member, cls = DEFINITIONS[name]
                data, proof = read(installed / 'gameengine.zip', member)
                definition = _definition(data, name, cls)
                reference_names[name] = name
                edges.append(dict(request, resolution='verified-installed-definition', native_identity=name,
                                  definition_class=cls, evidence=proof))
                for field, reference, archive_name in _managed_dependencies(definition):
                    if archive_name is None:
                        edges.append(dict(consumer=name, field=field, reference=reference,
                                          resolution='declared-installed-engine-or-FMOD-reference; native resolution Unknown'))
                        unknowns.append(dict(consumer=name, field=field, reference=reference,
                                             reason='Installed declaration boundary; opaque engine/FMOD resolution not decoded'))
                    else:
                        _, dependency = read(installed / 'content' / archive_name, reference)
                        edges.append(dict(consumer=name, field=field, reference=reference,
                                          resolution='verified-installed-member', evidence=dependency))
            elif name == 'AudioChannelEnvironment':
                data, proof = loose('lua/ge/extensions/core/settings/audio.lua')
                needle = b"Engine.Audio.setChannelVolume('AudioChannelEnvironment', value)"
                if data.count(needle) != 1:
                    raise ValueError('Uninspected installed environment channel usage')
                reference_names[name] = name
                edges.append(dict(request, resolution='observed-explicit-installed-API-channel-usage',
                                  native_identity=name, evidence=proof, native_registration='Unknown'))
            else:
                blockers.append(dict(request, reason='No verified installed definition or exact event declaration; preserved unresolved'))

        # Bounded metadata proof for unresolved event names, not a guessed
        # FMOD string-table decoder and never the large assets/stream banks.
        audio_data, audio_proof = loose('lua/ge/extensions/core/audio.lua')
        if b"local asset_directory = '/art/sound/fmod/'..platformDir" not in audio_data:
            raise ValueError('Uninspected installed bank loader')
        for member in ['art/sound/fmod/desktop/main_preload.strings.bank',
                       'art/sound/fmod/desktop/ambient_maps.bank']:
            data, proof = read(installed / 'content/art_sound.zip', member)
            if len(data) > 256 * 1024:
                raise ValueError('FMOD metadata exceeds bounded inspection limit')
            edges.append(dict(consumer='installed FMOD loader', field='opaque-bank-metadata',
                              reference=member, resolution='byte-hashed-only; no decoded event identity claim', evidence=proof))
        unknowns.append(dict(reason='FMOD bank-set enumeration is observed in installed core audio Lua; event identities and engine registration remain Unknown', evidence=audio_proof))

    return dict(asset_paths=dict(sorted(asset_paths.items())), reference_names=dict(sorted(reference_names.items())),
                report=dict(schema=SCHEMA, status='Observed installed declarations and Verified byte hashes; unresolved blockers retained',
                            installed_root=str(installed), source_archive=str(Path(source_archive).resolve()),
                            evidence=[evidence[k] for k in sorted(evidence)],
                            edges=sorted(edges, key=lambda x: json.dumps(x, sort_keys=True)),
                            blockers=sorted(blockers, key=lambda x: json.dumps(x, sort_keys=True)),
                            unknowns=sorted(unknowns, key=lambda x: json.dumps(x, sort_keys=True)),
                            native_compatibility='Unknown', runtime_staged_or_launched=False,
                            payloads_copied=False,
                            scope='Exact original scene external cloud paths and typed reference fields; reuse P22 environment definitions, plus bounded rain/audio/light declarations. Opaque engine/FMOD defaults are explicitly outside decoded transitive closure.'))


def _definition_paths(definition):
    cls = definition['class']
    if cls == 'CubemapData':
        return definition['cubeFace']
    if cls == 'LightFlareData':
        return [definition['flareTexture']]
    if cls == 'Material':
        return [stage['colorMap'] for stage in definition['Stages'] if stage.get('colorMap')]
    if cls == 'MissionMarkerData':
        return [definition['shapeFile']]
    raise ValueError('Unsupported reused base definition')


def _managed_dependencies(definition):
    cls = definition['class']
    if cls == 'PrecipitationData':
        return [(field, definition[field], 'art_shapes.zip') for field in ['dropTexture', 'splashTexture']]
    if cls == 'SFXProfile':
        return [('filename', definition['filename'], 'art_sound.zip'),
                ('description', definition['description'], None)]
    if cls == 'SFXAmbience':
        return [('soundTrack', definition['soundTrack'], None)] if definition.get('soundTrack') else []
    if cls == 'LightAnimData':
        return []
    raise ValueError('Unsupported managed definition class')


if __name__ == '__main__':
    output = ROOT / 'reports/p24_base_game/installed_dependencies.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    result = inspect()
    output.write_text(json.dumps(result, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(asset_paths=len(result['asset_paths']), reference_names=len(result['reference_names']),
                          blockers=len(result['report']['blockers']), evidence=len(result['report']['evidence']))))
