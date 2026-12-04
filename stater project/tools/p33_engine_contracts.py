"""Read-only evidence extraction for P3.3 native transform contracts.

This inventories actual omitted source fields and installed Lua call sites. It
does not emulate native constructors, promote upstream code to current-engine
proof, or grant permission to export/launch a rotated TerrainBlock.
"""
from __future__ import annotations
import argparse
import collections
import hashlib
import json
from pathlib import Path
import zipfile

from p1_geometry import load_scene_records

ROOT = Path(__file__).resolve().parents[1]
INSTALL = Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive')
SOURCE_DIR = Path(r'D:\Initial D The Arcade Map Ports')
SPATIAL_CLASSES = {'TSStatic', 'TerrainBlock', 'SpawnSphere', 'SpotLight',
                   'PointLight', 'SFXEmitter', 'SFXSpace', 'DecalRoad'}
FILES = {
    'global_terrain_selects_first': ('lua/ge/extensions/core/terrain.lua',
                                    'terrain = scenetree.findObject(terrains[1])'),
    'global_terrain_height_forwards_to_selected': ('lua/ge/extensions/core/terrain.lua',
                                                 'return terrain:getHeight(point)'),
    'terrain_import_xyz': ('lua/ge/extensions/editor/terrainEditor.lua',
                           'terrBlock:setPosition(vec3(terrainImpExp.transformPos'),
    'terrain_world_height_to_local': ('lua/ge/extensions/editor/terrainEditor.lua',
                                    'terrainBlock:getHeight(vec3(hit.pos.x,hit.pos.y,0)) - terrainBlock:getPosition().z'),
    'terrain_world_grid_conversion': ('lua/ge/extensions/editor/roadArchitect/terraform.lua',
                                    'te:worldToGridByPoint2I'),
    'terrain_grid_world_conversion': ('lua/ge/extensions/editor/roadArchitect/terraform.lua',
                                    'te:gridToWorldByPoint2I'),
    'terrain_world_bounds': ('lua/ge/extensions/editor/roadArchitect/terraform.lua',
                             'local extents = tb:getWorldBox():getExtents()'),
    'terrain_material_attachment': ('lua/ge/extensions/editor/terrainEditor.lua',
                                  'local mtls = terrainBlock:getMaterials()'),
    'terrain_skip_surface_alignment': ('lua/ge/extensions/editor/objectTool.lua',
                                       'o:getClassName() ~= "TerrainBlock"'),
}


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def source_omissions(archive):
    """Source omission is data, never an implicit identity/zero assignment."""
    archive = Path(archive)
    with zipfile.ZipFile(archive) as zf:
        records = load_scene_records(zf)
    counts = collections.defaultdict(lambda: collections.Counter())
    examples = []
    for obj in records:
        cls = obj['class']
        if cls not in SPATIAL_CLASSES:
            continue
        counts[cls]['total'] += 1
        missing = [key for key in ('position', 'rotationMatrix', 'scale') if key not in obj]
        for key in missing:
            counts[cls]['omitted_' + key] += 1
        if missing:
            examples.append({'source': obj['_member'] + ':' + str(obj['_line']),
                             'name': obj.get('name'), 'class': cls,
                             'omitted_fields': missing,
                             'present_transform': {key: obj[key] for key in
                                                   ('position', 'rotationMatrix', 'scale') if key in obj}})
    return {'archive': str(archive), 'sha256': sha256(archive),
            'scene_records': len(records), 'classes': dict(counts),
            'omitted_records': examples,
            'default_semantics': 'Not inferred by this inventory'}


def installed_evidence(installation):
    result = {}
    for key, (relative, needle) in FILES.items():
        path = Path(installation) / relative
        lines = path.read_text(encoding='utf-8-sig').splitlines()
        matches = [i for i, line in enumerate(lines) if needle in line]
        result[key] = {'file': str(path), 'sha256': sha256(path),
                       'status': 'Observed installed Lua call sites' if matches else 'Unknown: expected call site absent',
                       'native_implementation_proved': False,
                       'matches': [{'line': i + 1,
                                    'excerpt': '\n'.join(lines[max(0, i - 2):i + 3])} for i in matches]}
    return result


def historical_native_evidence(path):
    path = Path(path)
    observations = json.loads(path.read_text())
    rows = []
    for row in observations:
        rows.append({'kind': row.get('kind'), 'mission': row.get('mission'),
                     'omitted_position_TSStatic_witness': row.get('positions', {}).get('p25_omitted_position_witness'),
                     'terrains': {name: {'position': terrain.get('position'),
                                        'selected': terrain.get('selected'),
                                        'squareSize': terrain.get('squareSize')}
                                  for name, terrain in row.get('terrains', {}).items()}})
    return {'file': str(path), 'sha256': sha256(path), 'engine_scope': 'Frozen P2.5 0.40.5; not a new 0.40.6 test',
            'observations': rows, 'rotation_default_proved': False,
            'audio_default_proved': False, 'terrain_yaw_proved': False}


def collect(source_dir=SOURCE_DIR, installation=INSTALL):
    source_dir, installation = Path(source_dir), Path(installation)
    return {'schema': 'nsjt-p33-engine-transform-evidence/1',
            'operation': 'Read-only static collection; no game launch or staging',
            'engine': {'executable': str(installation / 'Bin64/BeamNG.drive.x64.exe'),
                       'sha256': sha256(installation / 'Bin64/BeamNG.drive.x64.exe')},
            'source_omissions': {
                stage: source_omissions(source_dir / name) for stage, name in
                [('akina', 'gameproject_akina_day_dry.zip'), ('akagi', 'gameproject_akagi.zip')]},
            'installed_lua': installed_evidence(installation),
            'historical_native': historical_native_evidence(
                ROOT / 'reports/p25_runtime02/session_candidate01/observations.local.json'),
            'current_native_contract': {
                'terrain_XYZ': 'Documented; installed import/getHeight-Z call sites agree, current selected placements untested',
                'terrain_yaw_rendering': 'Unknown', 'terrain_yaw_height_sampling': 'Unknown',
                'terrain_yaw_collision': 'Unknown', 'terrain_yaw_material_alignment': 'Unknown',
                'terrain_yaw_bounds': 'Unknown',
                'TSStatic_omitted_rotation': 'Inferred from historical upstream constructor; not native-verified',
                'SFXEmitter_omitted_transform': 'Inferred from historical upstream constructor; not native-verified',
                'SFXSpace_omitted_rotation': 'Inferred from historical upstream constructor; not native-verified',
                'rotated_world_release': 'BLOCKED'}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, default=SOURCE_DIR)
    parser.add_argument('--installation', type=Path, default=INSTALL)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    encoded = (json.dumps(collect(args.source_dir, args.installation), indent=2, sort_keys=True) + '\n').encode()
    if args.output.exists() and args.output.read_bytes() != encoded:
        raise ValueError('Refusing to overwrite different evidence; select a fresh output path')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not args.output.exists():
        args.output.write_bytes(encoded)
    print(json.dumps({'output': str(args.output), 'sha256': hashlib.sha256(encoded).hexdigest(),
                      'native_rotated_release': 'BLOCKED'}))


if __name__ == '__main__':
    main()
