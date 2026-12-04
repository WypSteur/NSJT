"""Separate diagnostic overlay on accepted P22R assets. Never stage or launch.

Canonical registry semantics remain source-equivalent. Tints are explicitly
non-production overrides, not a registry migration or new source equivalence.
"""
import argparse
import copy
import json
from pathlib import Path

import p22_import as common
import p22r_import as reference
from p21_probe import sha
from p22s_observe import lua_fragment

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / 'build/p22r/release01'
PIN = '8f1a27321d2585d6f9b5fb97cb6b091ba7fea93932d1d7cb2ce3db10a5043aa0'
BASE = reference.BASE
CONFIG = ROOT / 'configs/p22s_binding.json'
VARIANTS = ('diagnostic', 'reference_observed')


def read_config(path=CONFIG):
    cfg = common.plain_json(Path(path).read_text()) if not isinstance(path, dict) else copy.deepcopy(path)
    expected = {'schema': 'nsjt-binding-discriminator-1', 'seed': 2202,
                'akina': [1, 0, 0, 1], 'akagi': [0, 0, 1, 1],
                'field': 'Stages/0/baseColorFactor', 'interval_s': 1.0, 'max_samples': 300}
    if cfg != expected:
        raise ValueError('Only reviewed red/blue material-only discriminator is supported')
    return cfg


def observed_lua(meta, cfg):
    names = [r['generated']['name'] for r in meta['derivative_instances'] + meta['source_control']['instances']]
    materials = [r['generated']['name'] for r in meta['derivative_materials']] + [common.SLOT]
    script = common.instrumentation(names, materials)
    # Exact, unique edits to project-authored Lua; never source-resource edits.
    edits = {
        'local M = {}': 'local M = {}\n' + lua_fragment(names, cfg['interval_s'], cfg['max_samples']),
        'r.layers[tostring(layer)]=maps': 'maps.baseColorFactor=m:getField("baseColorFactor",layer)\n    r.layers[tostring(layer)]=maps',
        'r.skin=o:getField("skin",0)': 'r.skin=o:getField("skin",0);r.instanceColor=o:getField("instanceColor",0);r.useInstanceRenderData=o:getField("useInstanceRenderData",0)',
        'function M.onClientStartMission() elapsed=0;pending=true end': 'function M.onClientStartMission() elapsed=0;pending=true;p22sObserverReset() end',
        'function M.onUpdate(dtReal)': 'function M.onUpdate(dtReal)\n  p22sObserverUpdate(dtReal)',
        'P22_CANONICAL_CONSUMER': 'P22S_BINDING_CONSUMER',
        'P22_CANONICAL_DEFINITION': 'P22S_BINDING_DEFINITION'}
    for before, after in edits.items():
        if script.count(before) != 1:
            raise ValueError('Project instrumentation changed; review exact insertion')
        script = script.replace(before, after)
    return script.encode()


def assemble(variant='diagnostic', cfg=CONFIG):
    if variant not in VARIANTS:
        raise ValueError('Unknown fixture variant')
    cfg = read_config(cfg)
    if sha(REFERENCE / 'japan_p22_canonical.zip') != PIN:
        raise ValueError('Accepted reference changed')
    reference.verify(REFERENCE)
    meta = common.plain_json((REFERENCE / 'manifest.json').read_text())
    base_game = common.plain_json((REFERENCE / 'base_game_dependencies.json').read_text())
    original = {p.relative_to(REFERENCE).as_posix(): p.read_bytes()
                for p in (REFERENCE / 'levels').rglob('*') if p.is_file()}
    files = dict(original); overlays = []
    for row in meta['derivative_materials']:
        before = copy.deepcopy(row['generated']); after = copy.deepcopy(before)
        if 'baseColorFactor' in before['Stages'][0]:
            raise ValueError('Reference factor unexpectedly authored; review diagnostic')
        if variant == 'diagnostic':
            after['Stages'][0]['baseColorFactor'] = cfg[row['pilot']]
            files[row['output']] = common.json_bytes({after['name']: after})
        overlays.append({'pilot': row['pilot'], 'identity': before['name'], 'mapTo': before['mapTo'],
            'definition_file': row['output'], 'production_definition': before,
            'fixture_definition': after, 'override_field': cfg['field'] if variant == 'diagnostic' else None,
            'registry_semantics': 'Source-equivalent provenance retained; diagnostic override is not registered as equivalent'})
    files[BASE+'mainLevel.lua'] = observed_lua(meta, cfg)
    info = common.plain_json(files[BASE+'info.json'])
    info['title'] = 'NSJT P2.2S ' + ('RED Akina BLUE Akagi diagnostic' if variant == 'diagnostic' else 'source-equivalent observation')
    info['description'] = 'Private, bounded material/camera observation fixture; no roads or production acceptance.'
    files[BASE+'info.json'] = common.json_bytes(info)
    allowed = {BASE+'info.json', BASE+'mainLevel.lua'}
    if variant == 'diagnostic': allowed.update(r['definition_file'] for r in overlays)
    changed = {p for p in files if files[p] != original[p]}
    if changed != allowed or set(files) != set(original):
        raise ValueError('Unexpected accepted-reference delta')
    # Existing validator uses source-equivalent semantic rows. Only permitted
    # overlay bytes are normalized for its material-preservation comparison.
    normal = dict(files)
    for row in overlays: normal[row['definition_file']] = original[row['definition_file']]
    graph = reference.validate(normal, meta, base_game)
    report = {'schema': 'nsjt-binding-fixture-1', 'variant': variant, 'config': cfg,
        'status': 'Verified static; native binding Unknown', 'reference_package_sha256': PIN,
        'reference': str(REFERENCE), 'changed_reference_files': sorted(changed),
        'overlays': overlays, 'source_equivalent': variant != 'diagnostic',
        'production_registry_unchanged': True, 'source_zip_runtime_dependencies': [],
        'protected_DAE_DDS_scene_bytes_unchanged': True, 'required_unresolved_references': 0,
        'effective_binding_verdict': 'Unknown; requires rendered discriminator plus provenance and consumer evidence',
        'stipple_equivalence': 'Tinted diagnostic cannot prove equivalent shading; use separate observation-only fixture',
        'rights': 'Unknown; private local experimentation only'}
    return files, report, graph


def build(output, variant='diagnostic'):
    out = Path(output).resolve()
    if out.exists() or not out.is_relative_to(ROOT/'build/p22s_binding'):
        raise ValueError('Use fresh ignored build/p22s_binding output; never overwrite')
    files, report, graph = assemble(variant)
    out.mkdir(parents=True)
    for p, data in files.items():
        dest = out / common.safe_member(p); dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(data)
    for p, data in [('manifest.json', report), ('dependency_report.json', graph)]:
        (out/p).write_bytes(common.json_bytes(data))
    for p in ['registry.json', 'base_game_dependencies.json']:
        (out/p).write_bytes((REFERENCE/p).read_bytes())
    (out/'japan_p22_canonical.zip').write_bytes(common.package_bytes(files))
    (out/'files.sha256.json').write_bytes(common.json_bytes({p.relative_to(out).as_posix():sha(p) for p in out.rglob('*') if p.is_file()}))
    return verify(out)


def verify(output):
    out = Path(output)
    ledger = common.plain_json((out/'files.sha256.json').read_text())
    if ledger != {p.relative_to(out).as_posix():sha(p) for p in out.rglob('*') if p.is_file() and p.name != 'files.sha256.json'}:
        raise ValueError('Build ledger mismatch')
    report = common.plain_json((out/'manifest.json').read_text())
    files, expected, graph = assemble(report['variant'], report['config'])
    actual = {p.relative_to(out).as_posix():p.read_bytes() for p in (out/'levels').rglob('*') if p.is_file()}
    if actual != files or report != expected or common.plain_json((out/'dependency_report.json').read_text()) != graph:
        raise ValueError('Unexpected diagnostic/reference delta')
    if (out/'japan_p22_canonical.zip').read_bytes() != common.package_bytes(files):
        raise ValueError('Package mismatch')
    for p in ['registry.json', 'base_game_dependencies.json']:
        if (out/p).read_bytes() != (REFERENCE/p).read_bytes(): raise ValueError('Production provenance changed')
    return {'status': 'Verified static; runtime Unknown', 'variant': report['variant'],
        'package_sha256': sha(out/'japan_p22_canonical.zip'), 'runtime_files':len(files),
        'original_source_zip_runtime_dependencies': 0, 'required_unresolved_references': 0,
        'registry_unchanged':True, 'effective_binding_verdict':'Unknown'}


def main():
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('build');p.add_argument('output',type=Path);p.add_argument('--variant',choices=VARIANTS,default='diagnostic')
    p=sub.add_parser('verify');p.add_argument('output',type=Path)
    a=parser.parse_args();print(json.dumps(build(a.output,a.variant) if a.command=='build' else verify(a.output),indent=2))


if __name__=='__main__':main()
