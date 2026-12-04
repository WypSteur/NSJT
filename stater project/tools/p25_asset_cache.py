"""Immutable local compilation cache for already verified Akagi resource bytes."""
import argparse
import json
from pathlib import Path
import p25_assets as assets
from p22_registry import CanonicalRegistry
import p22_import as common
from p24_assets import digest
from p25_forest_terrain import file_sha

ROOT=Path(__file__).resolve().parents[1]
PINS=['tools/p25_assets.py','tools/p24_assets.py','tools/p24_dae.py','tools/p22_dae.py',
      'tools/p22_registry.py','tools/p22_import.py']


def build(output):
    output=Path(output).resolve()
    if output.parent!=(ROOT/'build/p25_assets').resolve() or output.exists():raise ValueError('Fresh private cache only')
    result=assets.compile_assets();output.mkdir(parents=True)
    for p,b in result['files'].items():
        target=output/'files'/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
    result['registry'].save(output/'registry.json')
    data={k:v for k,v in result.items() if k not in ('registry','files')}
    data['code_pins']={p:file_sha(ROOT/p) for p in PINS}
    data['seed_sha256']=file_sha(assets.SEED_REGISTRY)
    data['payloads']=[{'path':p,'size':len(b),'sha256':digest(b)} for p,b in sorted(result['files'].items())]
    (output/'cache.json').write_bytes(common.json_bytes(data))
    print(json.dumps({'output':str(output),'files':len(result['files'])}))


def load(output):
    output=Path(output);data=common.plain_json((output/'cache.json').read_bytes())
    if data['code_pins']!={p:file_sha(ROOT/p) for p in PINS}:raise ValueError('Resource compiler changed; fresh cache required')
    if data['seed_sha256']!=file_sha(assets.SEED_REGISTRY) or file_sha(assets.SOURCE)!=assets.SOURCE_SHA256:
        raise ValueError('Immutable inputs changed')
    actual={p.relative_to(output/'files').as_posix():p for p in (output/'files').rglob('*') if p.is_file()}
    if set(actual)!={r['path'] for r in data['payloads']}:raise ValueError('Cache member mismatch')
    files={}
    for row in data['payloads']:
        b=actual[row['path']].read_bytes()
        if len(b)!=row['size'] or digest(b)!=row['sha256']:raise ValueError('Compiled cache payload changed')
        files[row['path']]=b
    return {'files':files,'registry':CanonicalRegistry.load(output/'registry.json'),
            **{k:data[k] for k in ('report','asset_paths','symbols')}}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['build','verify']);p.add_argument('--output',required=True)
    a=p.parse_args()
    if a.command=='build':build(a.output)
    else:print(json.dumps({'verified_files':len(load(a.output)['files'])}))
