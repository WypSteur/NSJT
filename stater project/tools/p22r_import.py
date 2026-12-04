"""P2.2R source-span DAE fixture; no runtime staging or game launch.

Keep the canonical registry and existing material/DDS bytes unchanged. Replace
only two derivative DAE payloads and add explicitly diagnostic source controls.
The frozen v1 builder is retained for historical package reproduction.
"""
import argparse
import copy
import json
from pathlib import Path
import re
import zipfile

import numpy as np

import p22_import as old
from p22_dae import convert_dae, verify_dae, VERSION
from p1_geometry import parse_dae
from p21_probe import sha

ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/'configs/p22r_comparison.json'
BASELINE=ROOT/'build/p22_canonical/prototype02'
FAILED_PIN='7e3f996d550e11464442b6435253f247f9cdf61068ea0eb55ae15222bed02964'
LEVEL=old.LEVEL
BASE='levels/'+LEVEL+'/'
CONTROL_DAE=BASE+'art/diagnostic_source_control/akina_UNMODIFIED_SOURCE.dae'
CONTROL_MATERIAL=BASE+'art/diagnostic_source_control/source_equivalent.materials.json'


def read_config(path=CONFIG):
    c=old.plain_json(Path(path).read_text(encoding='utf-8-sig')) if not isinstance(path,dict) else copy.deepcopy(path)
    keys={'schema','seed','level','source_control_pilot','source_control_original_flags_position_m',
          'source_control_visibility_position_m','source_control_material_identity','add_selector_preview','rights'}
    if (set(c)!=keys or c['schema']!='nsjt-collada-comparison-1' or c['level']!=LEVEL
            or type(c['seed']) is not int or c['seed']!=2202 or c['source_control_pilot']!='akina'
            or c['source_control_material_identity']!=old.SLOT or c['add_selector_preview'] is not False):
        raise ValueError('Unsupported comparison configuration; no unrelated preview/material experiment')
    for k in ['source_control_original_flags_position_m','source_control_visibility_position_m']:
        if np.asarray(c[k]).shape!=(3,) or not np.isfinite(c[k]).all():raise ValueError('Invalid source control position')
    return c


def baseline_check(baseline):
    baseline=Path(baseline)
    if sha(baseline/'japan_p22_canonical.zip')!=FAILED_PIN:
        raise ValueError('Historical failed package pin differs; never replace it')
    old.verify(baseline)


def assemble(sources,template,baseline=BASELINE,config=CONFIG):
    cfg=read_config(config);baseline=Path(baseline)
    baseline_check(baseline)
    # This exact persisted registry is an input, not silently migrated/replaced.
    files,meta,registry=old.assemble(sources,template,registry_in=baseline/'registry.json')
    original_files={p.relative_to(baseline).as_posix():p.read_bytes()
                    for p in (baseline/'levels').rglob('*') if p.is_file()}
    if files!=original_files:raise ValueError('Frozen baseline cannot reproduce historical content')
    comparisons=[]
    for row in meta['meshes']:
        c=meta['source_consumers'][row['pilot']]
        with zipfile.ZipFile(c['archive']) as z:source=z.read(c['shape_member'])
        derived,comparison=convert_dae(source,row['slot_map'])
        verify_dae(source,derived,row['slot_map'])
        comparisons.append({'pilot':row['pilot'],'source_archive_sha256':c['archive_sha256'],
            'source_member':c['shape_member'],'source_bytes':len(source),'failed_bytes':len(files[row['output']]),
            'generated_bytes':len(derived),'failed_sha256':old.digest(files[row['output']]),
            'generated_sha256':old.digest(derived),'output':row['output'],'comparison':comparison})
        files[row['output']]=derived
    c=meta['source_consumers']['akina']
    with zipfile.ZipFile(c['archive']) as z:control=z.read(c['shape_member'])
    files[CONTROL_DAE]=control
    # Only one original-slot control avoids contaminating another source control
    # with the conflicting original identity. Its fields/textures match Akina.
    ak=next(r for r in meta['materials'] if r['pilot']=='akina')
    definition=copy.deepcopy(ak['generated'])
    definition['name']=definition['mapTo']=old.SLOT
    files[CONTROL_MATERIAL]=old.json_bytes({old.SLOT:definition})
    control_instances=[]
    for diagnostic in (False,True):
        name='nsjt_SOURCE_CONTROL_akina_'+('visibility_diagnostic' if diagnostic else 'original_flags')
        pos=cfg['source_control_visibility_position_m' if diagnostic else 'source_control_original_flags_position_m']
        after={k:copy.deepcopy(v) for k,v in c['source_scene'].items() if not k.startswith('_')
               and k not in ('name','persistentId','position','__parent')}
        after.update(old.obj(meta['config'],name,'TSStatic','nsjt_props',position=pos,shapeName='/'+CONTROL_DAE))
        if diagnostic:after['isRenderEnabled']=True
        control_instances.append({'role':'unmodified source-DAE import control','pilot':'akina',
            'diagnostic_visibility':diagnostic,'generated':after,'source':c['source_scene'],
            'translation_m':(np.asarray(pos)-c['source_scene']['position']).tolist(),'added_yaw_degrees':0,'stage_scale':1})
    path=BASE+'main/MissionGroup/nsjt_props/items.level.json'
    original_objects=[old.plain_json(line) for line in files[path].decode().splitlines() if line]
    files[path]=b''.join(old.canonical(o)+b'\n' for o in original_objects+[r['generated'] for r in control_instances])
    info=old.plain_json(files[BASE+'info.json'])
    info['title']='NSJT P2.2R COLLADA comparison'
    info['description']='Private XML-import comparison: unmodified Akina source control plus two identity-only derivatives. No road test.'
    files[BASE+'info.json']=old.json_bytes(info)
    names=[r['generated']['name'] for r in meta['instances']+control_instances]
    materials=[r['generated']['name'] for r in meta['materials']]+[old.SLOT]
    lua=old.instrumentation(names,materials)
    # These are known project-authored log labels, not source resource rewriting.
    lua=lua.replace('P22_CANONICAL_CONSUMER','P22R_CONSUMER').replace('P22_CANONICAL_DEFINITION','P22R_DEFINITION')
    files[BASE+'mainLevel.lua']=lua.encode('utf-8')
    registry_bytes=old.canonical(registry.to_dict())+b'\n'
    # Registry serialization is supplied by its own existing canonical writer.
    from p22_registry import canonical_bytes
    registry_bytes=canonical_bytes(registry.to_dict())+b'\n'
    if registry_bytes!=(baseline/'registry.json').read_bytes():raise ValueError('Existing canonical registry changed')
    allowed={r['output'] for r in meta['meshes']}|{BASE+'info.json',path,BASE+'mainLevel.lua'}
    changed=[p for p in original_files if files[p]!=original_files[p]]
    if set(changed)!=allowed or set(files)-set(original_files)!={CONTROL_DAE,CONTROL_MATERIAL}:
        raise ValueError('Undeclared fixture change')
    report={'schema':'nsjt-collada-comparison-build-1','converter_version':VERSION,
        'status':'Verified by static tests only; native import Unknown','config':cfg,
        'baseline_build':str(baseline.resolve()),'baseline_package_sha256':FAILED_PIN,
        'registry_sha256':old.digest(registry_bytes),'registry_unchanged':True,
        'source_consumers':meta['source_consumers'],'derivative_materials':meta['materials'],
        'textures':meta['textures'],'derivative_instances':meta['instances'],
        'mesh_comparisons':comparisons,'source_control':{
            'output':CONTROL_DAE,'source_archive_sha256':c['archive_sha256'],'source_member':c['shape_member'],
            'source_sha256':c['shape_sha256'],'generated_sha256':old.digest(control),'byte_identical':True,
            'material_output':CONTROL_MATERIAL,'material':definition,'instances':control_instances,
            'scope':'Diagnostic only; original slot alias, not a production canonical variant'},
        'changed_baseline_files':sorted(changed),'added_files':sorted(set(files)-set(original_files)),
        'canonical_materials_and_DDS_unchanged':True,'selector_preview_fix':False,
        'known_UI_issue':'Original auto-requested _preview.png remains absent; unrelated UI issue deliberately separate',
        'source_zip_runtime_dependencies':[],'rights':meta['rights'],
        'protected_geometry_and_physics':'Unchanged attributes/topology/LOD; source carG collision None; native contact untested'}
    return files,report,registry_bytes


def validate(files,meta,base_game):
    """Reuse the baseline graph validator on its exact subset, then control edges."""
    trimmed=dict(files);trimmed.pop(CONTROL_DAE);trimmed.pop(CONTROL_MATERIAL)
    path=BASE+'main/MissionGroup/nsjt_props/items.level.json'
    objects=[old.plain_json(x) for x in files[path].decode().splitlines() if x]
    control_names={r['generated']['name'] for r in meta['source_control']['instances']}
    trimmed[path]=b''.join(old.canonical(o)+b'\n' for o in objects if o['name'] not in control_names)
    graph=old.validate_graph(trimmed,meta,base_game)
    if len(objects)!=6 or {o['name'] for o in objects}!=control_names|{r['generated']['name'] for r in meta['derivative_instances']}:
        raise ValueError('Unexpected control/derivative instance set')
    all_objects=[old.plain_json(x) for p,d in files.items() if p.endswith('/items.level.json')
                 for x in d.decode().splitlines() if x]
    if len({o['persistentId'] for o in all_objects})!=len(all_objects) or len({o['name'] for o in all_objects})!=len(all_objects):
        raise ValueError('Duplicate scene ID/name')
    if old.digest(files[CONTROL_DAE])!=meta['source_control']['source_sha256']:
        raise ValueError('Source import control is not byte-identical')
    mat=old.plain_json(files[CONTROL_MATERIAL])
    if mat!={old.SLOT:meta['source_control']['material']}:raise ValueError('Control material changed')
    all_materials=[m for p,d in files.items() if p.endswith('.materials.json') for m in old.plain_json(d).values()]
    if len(all_materials)!=4 or len({m['name'] for m in all_materials})!=4 or len({m['mapTo'] for m in all_materials})!=4:
        raise ValueError('Duplicate material runtime identity')
    for r in meta['source_control']['instances']:
        if next(o for o in objects if o['name']==r['generated']['name'])!=r['generated']:raise ValueError('Control instance changed')
    parsed=parse_dae(files[CONTROL_DAE])
    if parsed['errors'] or parsed['unsupported'] or {m['name'] for m in parsed['materials'].values()}!={old.SLOT}:
        raise ValueError('Unexpected source control DAE')
    edges=graph['edges']
    for layer,field,ref in old.material_texture_edges(mat[old.SLOT]):
        target=ref.lstrip('/')[:-4]+'.dds'
        if target not in files:raise ValueError('Unresolved control texture')
        edges.append({'owner':CONTROL_MATERIAL,'field':'Stages/%s/%s'%(layer,field),'target':target,'kind':'packaged-cooked-dds'})
    edges.append({'owner':CONTROL_DAE,'field':'DAE/material-name','target':old.SLOT,'kind':'diagnostic-original-slot-material'})
    for r in meta['source_control']['instances']:
        edges.append({'owner':r['generated']['name'],'field':'shapeName','target':CONTROL_DAE,'kind':'packaged-unmodified-source-control'})
    graph.update(edges=sorted(edges,key=old.canonical),scene_objects=len(all_objects),materials=4,
                 source_control_count=1,derivative_mesh_count=2,TSStatic_count=6,
                 known_optional_UI_reference_omission='_preview.png')
    return graph


def build(sources,template,output,base_game_file,baseline=BASELINE,config=CONFIG):
    out=Path(output).resolve()
    if out.exists() or not out.is_relative_to(ROOT/'build/p22r'):
        raise ValueError('Use a new output under ignored build/p22r; never overwrite')
    base=old.plain_json(Path(base_game_file).read_text(encoding='utf-8-sig'));old.check_base_game(base)
    files,meta,registry=assemble(sources,template,baseline,config)
    graph=validate(files,meta,base);payload=old.package_bytes(files)
    out.mkdir(parents=True)
    for name,data in files.items():
        dest=out/old.safe_member(name);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    for name,data in [('manifest.json',meta),('dependency_report.json',graph),('base_game_dependencies.json',base),
                      ('mesh_verification.json',meta['mesh_comparisons'])]:
        (out/name).write_bytes(old.json_bytes(data))
    (out/'registry.json').write_bytes(registry)
    (out/'japan_p22_canonical.zip').write_bytes(payload)
    ledger={f.relative_to(out).as_posix():sha(f) for f in sorted(out.rglob('*')) if f.is_file()}
    (out/'files.sha256.json').write_bytes(old.json_bytes(ledger))
    return verify(out)


def verify(output):
    out=Path(output)
    actual={p.relative_to(out).as_posix():sha(p) for p in out.rglob('*') if p.is_file() and p.name!='files.sha256.json'}
    if actual!=old.plain_json((out/'files.sha256.json').read_text()):raise ValueError('Build file ledger mismatch')
    meta=old.plain_json((out/'manifest.json').read_text());base=old.plain_json((out/'base_game_dependencies.json').read_text())
    old.check_base_game(base)
    files={p.relative_to(out).as_posix():p.read_bytes() for p in (out/'levels').rglob('*') if p.is_file()}
    if validate(files,meta,base)!=old.plain_json((out/'dependency_report.json').read_text()):raise ValueError('Graph differs')
    if old.package_bytes(files)!=(out/'japan_p22_canonical.zip').read_bytes():raise ValueError('ZIP differs')
    baseline=Path(meta['baseline_build']);first=next(iter(meta['source_consumers'].values()))
    template=Path(base['template_archive'])
    expected,report,registry=assemble(Path(first['archive']).parent,template,baseline,meta['config'])
    if expected!=files or report!=meta or registry!=(out/'registry.json').read_bytes():raise ValueError('Source-to-generated comparison differs')
    return {'status':'Verified by static test only','runtime_status':'Unknown; no launch/staging',
            'package_sha256':sha(out/'japan_p22_canonical.zip'),'package_bytes':(out/'japan_p22_canonical.zip').stat().st_size,
            'runtime_files':len(files),'source_controls':1,'source_control_instances':2,'derivative_meshes':2,
            'TSStatic_instances':6,'materials':4,'unique_DDS_payloads':4,'registry_unchanged':True,
            'original_source_zip_runtime_dependencies':0,'required_unresolved_references':0,
            'known_optional_UI_issue':'Missing selector preview remains separate'}


def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='command',required=True)
    b=s.add_parser('build')
    for k in ['sources','template','output','base-game']:b.add_argument('--'+k,type=Path,required=True)
    b.add_argument('--baseline',type=Path,default=BASELINE);b.add_argument('--config',type=Path,default=CONFIG)
    v=s.add_parser('verify');v.add_argument('output',type=Path)
    a=p.parse_args();r=verify(a.output) if a.command=='verify' else build(a.sources,a.template,a.output,a.base_game,a.baseline,a.config)
    print(json.dumps(r,indent=2))


if __name__=='__main__':main()
