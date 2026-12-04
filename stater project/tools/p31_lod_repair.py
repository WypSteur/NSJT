"""Offline identity-only repair of the two failed project-generated LOD nodes.

Never touches a runtime profile, source mesh, prior release or installation.
The failed package stays frozen. Only two generated DAE member payloads change.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

from p22_registry import CanonicalRegistry, fingerprint
from p30_backend import NS, json_bytes
from p25r_scene import sha, safe_path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT/'build/p30_connector/release02'
PIN = 'a9b7aa26ced329e191b573124010affcaf43c9b72136eced49b7c0516ed36255'
Q = '{'+NS+'}'


def repair_dae(payload):
    root = ET.fromstring(payload)
    parents = root.findall('./'+Q+'library_visual_scenes/'+Q+'visual_scene/'+Q+'node/'+Q+'node')
    if len(parents)!=1 or parents[0].get('name')!='start01':
        raise ValueError('Unsupported generated LOD hierarchy')
    nodes = parents[0].findall(Q+'node')
    if len(nodes)!=1 or len(nodes[0].findall(Q+'instance_geometry'))!=1:
        raise ValueError('Ambiguous generated mesh node')
    node = nodes[0]; old_name = node.get('name', '')
    if not old_name.endswith('_a0') or node.get('id')!=old_name:
        raise ValueError('Expected the uniquely identified failed zero LOD')
    new_name = old_name[:-3]+'_a300'
    if any(e.get('id')==new_name for e in root.iter()):
        raise ValueError('Generated replacement ID collision')
    # Bounded serialized start-tag attribute span, after semantic identification.
    # No global mesh/name/text replacement or XML reserialization.
    before = ('<node id="'+old_name+'" name="'+old_name+'"').encode()
    after = ('<node id="'+new_name+'" name="'+new_name+'"').encode()
    if payload.count(before)!=1:
        raise ValueError('Unsupported or ambiguous attribute serialization')
    offset = payload.index(before)
    corrected = payload[:offset]+after+payload[offset+len(before):]
    new = ET.fromstring(corrected)
    target = new.find('.//'+Q+'node[@id="'+new_name+'"]')
    if target is None: raise ValueError('Missing corrected mesh node')
    target.set('id', old_name); target.set('name', old_name)
    if ET.tostring(new)!=ET.tostring(root):
        raise ValueError('Protected XML changed')
    ids = [e.get('id') for e in ET.fromstring(corrected).iter() if e.get('id')]
    if len(ids)!=len(set(ids)): raise ValueError('Duplicate generated IDs')
    for e in ET.fromstring(corrected).iter():
        for key in ('url','source','target'):
            val=e.get(key,'')
            if val.startswith('#') and val[1:] not in ids:
                raise ValueError('Unresolved local XML reference')
    return corrected, {'old_node':old_name,'new_node':new_name,
                       'attributes_changed':['node.id','node.name'],
                       'all_other_bytes_unchanged':True}


def build(output):
    output=Path(output).resolve()
    if output.parent!=(ROOT/'build/p31_lod_fix').resolve() or output.exists() or not output.name.startswith('release'):
        raise ValueError('Fresh ignored p31_lod_fix release required')
    package=OLD/'not_so_japan_toge.zip'
    if sha(package)!=PIN:raise ValueError('Frozen failed package changed')
    old_result=json.loads((OLD/'build_result.local.json').read_text())
    if sha(OLD/'registry.json')!=old_result['registry_sha256'] or sha(OLD/'manifest.json')!=old_result['manifest_sha256']:
        raise ValueError('Frozen registry or manifest changed')
    manifest=json.loads((OLD/'manifest.json').read_text()); records={v['path']:v for v in manifest['files']}
    registry=CanonicalRegistry.load(OLD/'registry.json'); old_registry=registry.to_dict()
    overlay={}; changes=[]
    with zipfile.ZipFile(package) as source:
        if len(source.namelist())!=len(records) or set(source.namelist())!=set(records):
            raise ValueError('Frozen package membership mismatch')
        for name in sorted(records):
            payload=source.read(name)
            if hashlib.sha256(payload).hexdigest()!=records[name]['sha256']:
                raise ValueError('Frozen payload mismatch')
            if '/art/generated/connectors/' in name and name.endswith('.dae'):
                repaired,change=repair_dae(payload);overlay[name]=repaired
                change.update(path=name,old_sha256=records[name]['sha256'],new_sha256=hashlib.sha256(repaired).hexdigest())
                changes.append(change)
        if len(changes)!=2:raise ValueError('Expected exactly deck and support repair')
    materials=[r for r in old_registry['resources'] if r['resource_type']=='generated_connector_materials']
    if len(materials)!=1:raise ValueError('Ambiguous material dependency')
    bindings=[]
    for c in changes:
        record=registry.register(resource_type='generated_connector_mesh',
            archive_sha256=fingerprint({'repair':'nsjt-p31-positive-lod-1','prior_package':PIN}),
            virtual_path=c['path'],content_sha256=c['new_sha256'],
            semantics={'role':Path(c['path']).name,'repair':'positive LOD300; numerical geometry unchanged'},
            dependencies={'material_definitions':materials[0]['canonical_id']},extension='.dae',
            runtime_role='project_generated_connector',equivalence='exact',
            provenance={'origin':'Project-generated LOD repair','previous_payload':c['old_sha256']},
            evidence={'identity_only_patch':True})
        bindings.append({'path':c['path'],'canonical_id':record['canonical_id']})
    updated=registry.to_dict()
    for key,identity in [('resources','canonical_id'),('sources','source_id')]:
        now={v[identity]:v for v in updated[key]}
        if any(now[v[identity]]!=v for v in old_registry[key]):raise ValueError('Historical registry mapping changed')
    registry.validate();output.mkdir(parents=True)
    for name,payload in overlay.items():
        target=output/'overlay'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(payload)
    result={'schema':'nsjt-p31-lod-repair-1','prior_package_sha256':PIN,'changes':changes,
            'changed_package_members':2,'unchanged_package_members':len(records)-2,
            'geometry_numeric_text_topology_transforms_materials_scene_forest_unchanged':True,
            'source_zip_runtime_dependencies':[],'registry_append_only':True,'bindings':bindings,
            'native_render_collision_crossing':'Unknown; corrected package not run',
            'runtime_authorized':False,'independent_qa':'Pending'}
    for c in changes:records[c['path']].update(sha256=c['new_sha256'],size_bytes=len(overlay[c['path']]))
    manifest.update(runtime_authorized=False,runtime_launched=False,native_acceptance='Unknown; LOD repair untested',p31_lod_repair=result)
    manifest['files']=[records[n] for n in sorted(records)]
    # Deterministic streamed ZIP: no materialized copy of the canonical library.
    target=output/'not_so_japan_toge.zip'
    with zipfile.ZipFile(package) as source,zipfile.ZipFile(target,'x') as dest:
        for name in sorted(records):
            safe_path(name);info=zipfile.ZipInfo(name,(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info._compresslevel=9
            if name in overlay:dest.writestr(info,overlay[name],compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
            else:
                with source.open(name) as inp,dest.open(info,'w') as out:
                    for chunk in iter(lambda:inp.read(1024*1024),b''):out.write(chunk)
    (output/'manifest.json').write_bytes(json_bytes(manifest));registry.save(output/'registry.json')
    result.update(package_sha256=sha(target),package_bytes=target.stat().st_size,
                  registry_sha256=sha(output/'registry.json'),manifest_sha256=sha(output/'manifest.json'))
    (output/'repair_result.local.json').write_bytes(json_bytes(result))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True)
    print(json.dumps(build(parser.parse_args().output),indent=2))
