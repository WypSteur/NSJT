"""Independent read-only source/tree comparison; writes only this QA directory.

No production converter or scene/forest compiler is imported. XML comparison
uses stdlib ElementTree plus source-span complements independently checked
against the actual original and generated files. Native compatibility Unknown.
"""
import collections
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / 'Initial D The Arcade Map Ports/gameproject_akina_day_dry.zip'
PIN = '77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e'
BASE = 'levels/not_so_japan_toge/'
Q = '{http://www.collada.org/2005/11/COLLADASchema}'


def sha(b): return hashlib.sha256(b).hexdigest()
def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def lines(b): return [json.loads(s) for s in b.decode('utf-8-sig').splitlines() if s.strip()]
def protected_xml(root):
    return [(e.tag, dict(e.attrib), e.text) for e in root.iter()
            if e.tag in {Q+x for x in ('float_array','p','vcount','matrix','geometry','node','input','accessor','param','vertices')}]


def authorized_semantic_pair(old,new,slots,uris,parent=''):
    if old.tag!=new.tag or len(old)!=len(new) or old.tail!=new.tail or set(old.attrib)!=set(new.attrib): return False
    tag=old.tag.removeprefix(Q)
    expected_text=uris.get(old.text,old.text) if tag=='init_from' and parent=='image' else old.text
    if expected_text!=new.text: return False
    for key,value in old.attrib.items():
        expected=value
        if tag=='material' and key=='name': expected=slots.get(value,value)
        elif (tag,key) in {('material','id'),('triangles','material'),('polylist','material'),('instance_material','symbol')}:
            if value.endswith('-material') and value[:-9] in slots: expected=slots[value[:-9]]+'-material'
        elif tag=='effect' and key=='id':
            if value.endswith('-effect') and value[:-7] in slots: expected=slots[value[:-7]]+'-effect'
        elif (tag,key)==('instance_effect','url'):
            if value.startswith('#') and value.endswith('-effect') and value[1:-7] in slots: expected='#'+slots[value[1:-7]]+'-effect'
        elif (tag,key)==('instance_material','target'):
            if value.startswith('#') and value.endswith('-material') and value[1:-9] in slots: expected='#'+slots[value[1:-9]]+'-material'
        if new.attrib[key]!=expected: return False
    return all(authorized_semantic_pair(a,b,slots,uris,tag) for a,b in zip(old,new))


def review(build):
    tree = build/'engineering_tree'
    manifest = load(build/'manifest.json')
    reports = {k:load(build/'manifests'/(k+'.json')) for k in
               ('assets','scene','forest_terrain','controller','base_game','source_disposition')}
    checks = []
    def check(name, condition, detail=None):
        checks.append({'check':name,'passed':bool(condition),'detail':detail})
    check('immutable_original_sha256', sha(SOURCE.read_bytes())==PIN)
    check('blocked_not_runtime_candidate', manifest['runtime_ready'] is False and
          manifest['runtime_package'] is None and bool(manifest['blockers']) and
          not list(build.glob('*.zip')))
    check('identity_stage_placement', manifest['placement']=={'translation_m':[0,0,0],'yaw_degrees':0,'scale':1})
    check('original_zip_runtime_dependencies_empty', manifest['source_zip_runtime_dependencies']==[])
    files = {p.relative_to(tree).as_posix():p for p in tree.rglob('*') if p.is_file()}
    check('tree_hash_manifest_complete',set(files)=={r['path'] for r in manifest['files']} and all(
        p['size_bytes']==files[p['path']].stat().st_size and p['sha256']==sha(files[p['path']].read_bytes())
        for p in manifest['files']))
    registry = load(build/'registry.json')
    seed = load(ROOT/'build/p23_roads/release01/pair/registry.json')
    for kind,key,ignored in [('resources','canonical_id',{'source_aliases'}),('sources','source_id',{'decision'})]:
        new={r[key]:r for r in registry[kind]}
        check('persistent_seed_'+kind+'_unchanged',all(r[key] in new and
              {k:v for k,v in r.items() if k not in ignored}==
              {k:v for k,v in new[r[key]].items() if k not in ignored} for r in seed[kind]),len(seed[kind]))
    assets = reports['assets']
    resolved_edge_bad=[]
    for edge in assets['edges']:
        if not edge.get('canonical_id'): continue
        target=edge['target'].lstrip('/')
        if target not in files and not (target.endswith('.png') and target[:-4]+'.dds' in files):
            resolved_edge_bad.append(edge)
    check('all_declared_resolved_asset_edges_have_packaged_payload',not resolved_edge_bad,resolved_edge_bad)
    material_aliases=[r for r in assets['materials'] if r.get('generated',{}).get('class','').lower()=='material']
    unique_outputs={r['output'] for r in material_aliases}
    generated_materials=[next(iter(load(files[p]).values())) for p in sorted(unique_outputs)]
    check('canonical_material_names_and_mapTo_unique',len({r['name'] for r in generated_materials})==len(generated_materials)
          and len({r['mapTo'] for r in generated_materials})==len(generated_materials)
          and all(r['name']==r['mapTo'] for r in generated_materials)
          and all(next(iter(load(files[r['output']]).values()))==r['generated'] for r in material_aliases),
          {'source_material_aliases':len(material_aliases),'unique_active_material_definitions':len(generated_materials)})
    with zipfile.ZipFile(SOURCE) as archive:
        original_members={n for n in archive.namelist() if not n.endswith('/')}
        normalized={n.replace('\\','/').lstrip('/').casefold():n for n in original_members}
        edge_bad=[]
        for edge in assets['edges']:
            if not edge.get('canonical_id') or edge['field']=='image/init_from': continue
            ref=edge['source_reference'].replace('\\','/').lstrip('/').casefold()
            source=normalized.get(ref)
            if source is None and ref.endswith('.png'): source=normalized.get(ref[:-4]+'.dds')
            if source!=edge['source_member']: edge_bad.append(edge)
        check('material_texture_edges_match_actual_original_vfs_payloads',not edge_bad,edge_bad)
        ledger=reports['source_disposition']
        check('all_archive_entries_have_one_disposition',len(ledger)==len(archive.namelist()) and
              {r['source_member'] for r in ledger}==set(archive.namelist()))
        check('all_1058_original_file_members_disposed',len(original_members)==1058 and
              {r['source_member'] for r in ledger if not r['source_member'].endswith('/')}==original_members)
        check('all_744_dae_sources_accounted', {r['source_member'] for r in assets['meshes']}==
              {n for n in original_members if n.endswith('.dae')} and len(assets['meshes'])==744)
        lexical_bad=[]; numeric_bad=[]; geometry_bad=[]; semantic_bad=[]; references_bad=[]
        for row in assets['meshes']:
            old=archive.read(row['source_member']); new=files[row['output']].read_bytes()
            a=b=0; complements_ok=True
            for edit in row['preservation']['authorized_value_spans']:
                start,end=edit['source_start'],edit['source_end']
                gs,ge=edit['generated_start'],edit['generated_end']
                complements_ok &= (start>=a and gs>=b and old[a:start]==new[b:gs] and
                                   old[start:end]==edit['source'].encode() and new[gs:ge]==edit['generated'].encode())
                a,b=end,ge
            complements_ok &= old[a:]==new[b:]
            if not complements_ok: lexical_bad.append(row['source_member'])
            original,generated=ET.fromstring(old),ET.fromstring(new)
            ids=[e.get('id') for e in generated.iter() if e.get('id')]
            local_refs=[v[1:] for e in generated.iter() for k,v in e.attrib.items()
                        if k in {'url','source','target'} and v.startswith('#')]
            if len(ids)!=len(set(ids)) or any(v not in ids for v in local_refs): references_bad.append(row['source_member'])
            if not authorized_semantic_pair(original,generated,row['slot_map'],row['uri_map']): semantic_bad.append(row['source_member'])
            if protected_xml(original)!=protected_xml(generated): geometry_bad.append(row['source_member'])
            def numbers(root): return [(e.tag,e.text) for e in root.iter()
                                      if e.tag in {Q+x for x in ('float_array','p','vcount','matrix')}]
            if numbers(original)!=numbers(generated): numeric_bad.append(row['source_member'])
        check('all744_xml_byte_complements_identical',not lexical_bad,lexical_bad)
        check('all744_numeric_text_topology_and_transforms_identical',not numeric_bad,numeric_bad)
        check('all744_geometry_and_lod_xml_fields_identical',not geometry_bad,geometry_bad)
        check('all744_only_permitted_xml_identity_and_image_uri_changes',not semantic_bad,semantic_bad)
        check('all744_generated_ids_unique_and_local_references_resolve',not references_bad,references_bad)
        media=[r for r in assets['resources'] if r.get('payload_unchanged')]
        check('all_media_and_terrain_payloads_byte_identical',all(
              archive.read(r['source_member'])==files[r['output']].read_bytes() for r in media),len(media))
        # Names and registered material/path references are the only allowed changes.
        material_bad=[]
        for row in assets['materials']:
            if not row.get('generated'): continue
            old=row['source']; generated=next(iter(load(files[row['output']]).values()))
            def strip(value,key=''):
                if isinstance(value,dict): return {k:strip(v,k) for k,v in value.items()
                    if k not in {'name','mapTo','cubemap','baseColorMap','colorMap','normalMap','detailMap',
                    'detailNormalMap','roughnessMap','opacityMap','emissiveMap','ambientOcclusionMap',
                    'metallicMap','diffuseMap','cubeFace'}}
                if isinstance(value,list): return [strip(v,key) for v in value]
                return value
            if strip(old)!=strip(generated): material_bad.append(row['source_name'])
        check('material_nonidentity_nondependency_fields_preserved',not material_bad,material_bad)
        scene=reports['scene']; scene_bad=[]; omissions=0; source_mount_refs=[]
        source_cache={}
        for row in scene['objects']:
            member=row['source_member']
            if member not in source_cache:
                source_cache[member]=archive.read(member).decode('utf-8-sig').splitlines()
            old=json.loads(source_cache[member][row['source_line']-1])
            new=lines(files[row['output_file']].read_bytes())[row['output_line']-1]
            allowed={'name','persistentId','__parent','cloneOrigin'}
            allowed.update(r['field'].split('/')[0] for r in scene['references'] if r['source']==row['source'])
            if {k:v for k,v in old.items() if k not in allowed}!={k:v for k,v in new.items() if k not in allowed}:
                scene_bad.append(row['source'])
            if 'position' not in old:
                omissions+=1
                if 'position' in new: scene_bad.append(row['source']+' position synthesized')
            if ('collisionType' in old)!=('collisionType' in new) or old.get('collisionType')!=new.get('collisionType'):
                scene_bad.append(row['source']+' collision altered')
            if 'levels/gameproject_akina_day_dry/' in json.dumps(new).casefold(): source_mount_refs.append(row['source'])
        check('all1047_scene_record_nonreference_values_and_omissions_preserved',not scene_bad and len(scene['objects'])==1047,scene_bad)
        check('all1008_tsstatic_collision_flags_preserved',scene['counts']['TSStatic_collisionType']==
              {'<omitted>':1,'None':657,'Visible Mesh Final':350})
        check('generated_scene_has_no_original_akina_level_path_dependency',not source_mount_refs,source_mount_refs)
        forest=reports['forest_terrain']; forest_bad=[]; total=0
        typed={r['source_key']:r['canonical_name'] for r in forest['forest_definitions']}
        for row in forest['forest_files']:
            old=lines(archive.read(row['source_member'])); new=lines(files[row['canonical_member']].read_bytes())
            if len(old)!=len(new): forest_bad.append(row['source_member']+' count')
            for a,b in zip(old,new):
                target=typed[a['type']]
                if b.get('type')!=target or {k:v for k,v in a.items() if k!='type'}!={k:v for k,v in b.items() if k!='type'}:
                    forest_bad.append(row['source_member']+' instance '+str(total))
                total+=1
        check('all44024_forest_positions_rotations_scales_ctxid_and_fields_preserved',not forest_bad and total==44024,forest_bad)
        original_types=json.loads(archive.read('levels/gameproject_akina_day_dry/art/forest/managedItemData.json'))
        new_types=load(files[BASE+'art/forest/managedItemData.json'])
        def nonidentity(d):return {k:v for k,v in d.items() if k not in {'name','internalName','shapeFile'}}
        check('all20_forest_type_physical_wind_fields_preserved',len(new_types)==20 and all(
              nonidentity(d)==nonidentity(new_types[typed[k]]) for k,d in original_types.items()))
        check('terrain_exact_original_binary',archive.read('levels/gameproject_akina_day_dry/terrain.ter')==
              files[forest['terrain']['canonical_member']].read_bytes())
    check('one_project_controller_no_original_execution',reports['controller']['world_controller_count']==1 and
          reports['controller']['source_controller_executed'] is False and
          files[BASE+'mainLevel.lua'].read_bytes().startswith(b'-- Project-owned P2.4 single-world controller'))
    result={'schema':'nsjt-p24-independent-qa-1','status':'Verified by independent static comparison only',
            'build':str(build),'checks':checks,'checks_passed':sum(c['passed'] for c in checks),
            'checks_total':len(checks),'failures':[c for c in checks if not c['passed']],
            'runtime_compatibility':'Unknown','runtime_ready':False,
            'native_game_started':False,'third_party_payloads_transmitted':False,
            'scope_limitations':['Blocked engineering tree; no complete-stage runtime acceptance',
                                'No in-game forest, terrain, controller or full-stage collision evidence',
                                'Semantic material reference closure is not an effective rendering proof']}
    target=OUT/('result.json' if build.name=='release01' else 'result_'+build.name+'.json')
    target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'checks_passed':result['checks_passed'],'checks_total':len(checks),'failures':result['failures']}))
    return not result['failures']

if __name__=='__main__':
    sys.exit(0 if review(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'build/p24_akina/release01') else 1)
