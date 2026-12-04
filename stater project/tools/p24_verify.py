"""Deep source-versus-generated verification of the P2.4 engineering tree."""
import argparse
import copy
import json
from pathlib import Path
import zipfile

from p24_assets import digest, walk, texture_edges, SEED_REGISTRY
from p24_build import DEFAULT_BUILD, verify_tree, release_gate, BASE
from p24_dae import verify_dae
from p24_forest_terrain import SOURCE, DEFINITION_MEMBER
from p24_scene import SYMBOL_FIELDS
from p1_geometry import load_scene_records
from p22_registry import CanonicalRegistry
import p22_import as common


def verify(output=DEFAULT_BUILD, *, all_meshes=True):
    output=Path(output)
    summary=verify_tree(output)
    tree=output/'engineering_tree'
    read=lambda name:common.plain_json((output/'manifests'/(name+'.json')).read_bytes())
    assets,scene,forest=read('assets'),read('scene'),read('forest_terrain')
    ledger=read('source_disposition')
    checks={}
    with zipfile.ZipFile(SOURCE) as archive:
        if {r['source_member'] for r in ledger}!=set(archive.namelist()) or len(ledger)!=len(archive.namelist()):
            raise ValueError('Incomplete or duplicate source disposition ledger')
        checks['source_file_members']=sum(not r['source_member'].endswith('/') for r in ledger)
        for row in ledger:
            if not row['source_member'].endswith('/') and digest(archive.read(row['source_member']))!=row['source_sha256']:
                raise ValueError('Source-member ledger digest mismatch')
        meshes=assets['meshes'] if all_meshes else assets['meshes'][:1]
        for row in meshes:
            verify_dae(archive.read(row['source_member']), (tree/row['output']).read_bytes(),row['slot_map'],row['uri_map'] or None)
        checks['DAE_source_comparisons']=len(meshes)
        for row in assets['resources']:
            if row['kind'] in ('texture','image','audio','terrain'):
                if archive.read(row['source_member'])!=(tree/row['output']).read_bytes():
                    raise ValueError('Source media/terrain payload changed')
        checks['unchanged_media_and_terrain_source_mappings']=sum(r['kind'] in ('texture','image','audio','terrain') for r in assets['resources'])
        source_records={r['_member']+':'+str(r['_line']):r for r in load_scene_records(archive)}
        objects=[]
        for p in sorted(tree.rglob('items.level.json')):
            objects.extend(common.plain_json(line) for line in p.read_bytes().splitlines() if line)
        by_name={r['name']:r for r in objects}
        if len(objects)!=1047 or len(by_name)!=1047 or len({r['persistentId'] for r in objects})!=1047:
            raise ValueError('Scene count or unique identity mismatch')
        refs={}
        for r in scene['references']:
            if r['kind'] in ('asset-path','symbolic-resource'):
                refs.setdefault(r['source'],{})[r['field']]=r['generated']
        old_names=scene['source_name_to_generated']
        for row in scene['objects']:
            old=source_records[row['source']]
            expected={k:copy.deepcopy(v) for k,v in old.items() if k not in ('_member','_line')}
            expected.update(name=row['generated_name'],persistentId=row['generated_persistentId'])
            for field in ('__parent','cloneOrigin'):
                if field in expected:expected[field]=old_names.get(expected[field],expected[field])
            def remap(value,field=''):
                if isinstance(value,dict):return {k:remap(v,field+'/'+k if field else k) for k,v in value.items()}
                if isinstance(value,list):return [remap(v,field+'/'+str(i)) for i,v in enumerate(value)]
                target=refs.get(row['source'],{}).get(field,value)
                if target!=value and not (field.split('/')[-1] in SYMBOL_FIELDS or
                    isinstance(value,str) and value.lower().lstrip('/').startswith(('levels/','art/','core/','vehicles/'))):
                    raise ValueError('Unapproved scene field remap')
                return target
            expected=remap(expected)
            if expected!=by_name[row['generated_name']]:raise ValueError('Source scene nonidentity/omission mismatch: '+row['source'])
        checks['scene_records_exact_except_identities_and_declared_references']=len(objects)
        types=common.plain_json((tree/BASE/'art/forest/managedItemData.json').read_bytes())
        source_types=common.plain_json(archive.read(DEFINITION_MEMBER))
        typemap={r['source_key']:r['canonical_name'] for r in forest['forest_definitions']}
        if len(types)!=20 or len(typemap)!=20:raise ValueError('Forest type coverage loss')
        for old,definition in source_types.items():
            actual=types[typemap[old]]
            protected=lambda v:{k:x for k,x in v.items() if k not in ('name','internalName','shapeFile')}
            if protected(definition)!=protected(actual):raise ValueError('Forest wind/physics attribute mutation')
        count=0
        for file in forest['forest_files']:
            old=[common.plain_json(l) for l in archive.read(file['source_member']).splitlines() if l.strip()]
            actual=[common.plain_json(l) for l in (tree/file['canonical_member']).read_bytes().splitlines() if l.strip()]
            if len(old)!=len(actual):raise ValueError('Forest instance count loss')
            for before,after in zip(old,actual):
                expected={**before,'type':typemap[before['type']]}
                if expected!=after:raise ValueError('Forest placement/ctxid/reference mutation')
            count+=len(actual)
        if count!=44024:raise ValueError('Complete forest placement loss')
        checks['forest_instances_all_attributes_compared']=count
        checks['forest_types_all_nonidentity_fields_compared']=len(types)
        for row in assets['materials']:
            if 'generated' not in row:continue
            original=row['source']
            actual=common.plain_json((tree/row['output']).read_bytes())[row['generated']['name']]
            expected=copy.deepcopy(original)
            expected['name']=row['generated']['name']
            if original['class'].lower()=='material':expected['mapTo']=row['generated']['name']
            for keys,_ in texture_edges(original):
                node=row['generated']
                for k in keys:node=node[k]
                from p24_assets import assign
                assign(expected,keys,node)
            if original.get('cubemap'):expected['cubemap']=row['generated']['cubemap']
            if actual!=expected:raise ValueError('Material nonidentity field mutation')
        checks['material_definitions_nonidentity_fields_compared']=sum('generated' in r for r in assets['materials'])
    new=CanonicalRegistry.load(output/'registry.json').to_dict()
    old=CanonicalRegistry.load(SEED_REGISTRY).to_dict()
    for category,identifier,ignored in [('sources','source_id',{'decision'}),('resources','canonical_id',{'source_aliases'})]:
        actual={r[identifier]:r for r in new[category]}
        for row in old[category]:
            trim=lambda r:{k:v for k,v in r.items() if k not in ignored}
            if trim(row)!=trim(actual[row[identifier]]):raise ValueError('Persistent registry continuity failed')
        checks['preserved_seed_'+category]=len(old[category])
    manifest=common.plain_json((output/'manifest.json').read_bytes())
    try:release_gate(manifest)
    except ValueError:checks['blocked_release_refused']=True
    else:raise ValueError('Blocked engineering tree unexpectedly passed release gate')
    return {**summary,'verification':'Verified by source comparison; no native test', 'checks':checks,'all_meshes':all_meshes}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=DEFAULT_BUILD)
    args=parser.parse_args()
    print(json.dumps(verify(args.output),sort_keys=True,indent=2))
