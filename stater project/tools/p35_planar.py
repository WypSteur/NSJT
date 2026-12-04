"""Exact finite flat-source-terrain alternative, OFFLINE / NOT ACTIVE.

Only new project-owned resources are written. Original TerrainBlocks/binaries
are retained; active substitution, shaders, contact and terrain-query semantics
are deliberately not accepted by this geometry verifier.
"""
from __future__ import annotations
import argparse, copy, hashlib, json, math, uuid, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from p1_geometry import load_scene_records
from p24_forest_terrain import parse_terrain
from p30_backend import dae_mesh, json_bytes, NS
from p33_clearance import rigid_matrix
from p22_registry import CanonicalRegistry, fingerprint, material_semantics

ROOT=Path(__file__).resolve().parents[1]
ACCEPTED=ROOT/'build/p31_lod_fix/release01/not_so_japan_toge.zip'
ACCEPTED_SHA='77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3'
SOURCE=Path(r'D:\Initial D The Arcade Map Ports')
PLACEMENTS=Path(r'D:\NotSoJapanToge_Geodata\p33\engineering03\haruna_akagi_3_7500_3301\placements.json')
OBSERVATIONS=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\recovery_diagnostic01\observations.local.json')
REGISTRY=Path(r'D:\NotSoJapanToge_Geodata\p33\resources_landscape01\registry.json')
REFERENCE_PINS={PLACEMENTS:'4835309d293a870dc3e357afc3601124d628d9529e2d6dd7e1907f7148a6002e',
    OBSERVATIONS:'5cd14ad4b8a5db995e5ff1fcb1a90d50bf15fc4b47086e98a2399d744c620deb',
    REGISTRY:'b63c4d393907e858711bcc42f7163a36960cbec18ef5046beddbab59eb7885f9'}
OUT=Path(r'D:\NotSoJapanToge_Geodata\p35\planar01')
BASE='levels/not_so_japan_toge/art/generated/source_terrain_planar/v1/'
STAGES={'akina':('gameproject_akina_day_dry.zip','77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e'),
        'akagi':('gameproject_akagi.zip','8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f')}
TRIANGLES=np.array([[0,1,2],[0,2,3]],dtype=int)
UV=np.array([[0,0],[1,0],[1,1],[0,1]],float)


def digest(raw):return hashlib.sha256(raw).hexdigest()
def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def file_sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def identity(name):return str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p35/planar/1/'+name))


def finite(value,shape):
    a=np.asarray(value,float)
    if a.shape!=shape or not np.isfinite(a).all():raise ValueError('Invalid finite geometry/transform')
    return a


def source_surface(record,terrain,native_rows):
    """Resolve actual native tile span, retaining every authored basis factor."""
    if record.get('class')!='TerrainBlock' or record.get('maxHeight')!=0:
        raise ValueError('Only observed maxHeight0 TerrainBlocks supported')
    if terrain['material_count']!=1 or terrain['layer_histogram']!={'0':terrain['size']**2}:
        raise ValueError('Only observed single-layer source terrain supported')
    if terrain['stored_height_u16_min']!=terrain['stored_height_u16_max']:
        raise ValueError('Nonconstant source heights unsupported')
    if record.get('scale',[1,1,1])!=[1,1,1]:raise ValueError('Source scale must remain unit')
    r=finite(record['rotationMatrix'],(9,)).reshape(3,3)
    p=finite(record['position'],(3,))
    if np.linalg.det(r)<=0 or not np.allclose(r[[0,1],2],0,atol=0,rtol=0) or not np.allclose(r[2,:2],0,atol=0,rtol=0):
        raise ValueError('Unsupported source planar basis')
    step=float(record['squareSize']);n=int(terrain['size'])
    if not math.isfinite(step) or step<=0 or n!=256:raise ValueError('Unexpected source grid')
    # Native getWorldBox extents, not header sample-count convention, resolve
    # the endpoint interval count. P34 retained the original diagonal basis.
    if len(native_rows)!=2 or {r['variant'] for r in native_rows}!={'reference','yaw'}:
        raise ValueError('Both fixed native witnesses required')
    candidates=[]
    for intervals in (n-1,n):
        span=intervals*step;extent=np.abs(r)@np.array([span,span,0.])
        if all(np.max(np.abs(finite(o['bounds']['extents'],(3,))-extent))<=.003 for o in native_rows):candidates.append(intervals)
    if candidates!=[n]:raise ValueError('Native footprint does not uniquely establish256 intervals')
    span=n*step
    corners=np.array([[0,0,0],[span,0,0],[span,span,0],[0,span,0]],float)
    return corners@r.T,{'intervals':n,'grid_samples':n,'square_size_m':step,
        'nominal_span_m':span,'discarded_255_interval_span_m':(n-1)*step,
        'native_extent_tolerance_m':.003,'native_observed_extents_m':[o['bounds']['extents'] for o in native_rows],
        'source_basis_preserved':r.tolist(),'source_position_m':p.tolist(),
        'scope':'Finite native-observed bounds; native collision/visual footprint not established'}


def serialize(vertices,material,name):
    """Accepted project-owned COLLADA dialect, two upward surface triangles."""
    root=ET.fromstring(dae_mesh(vertices,TRIANGLES,material,name))
    q=lambda s:'{'+NS+'}'+s
    array=root.find('.//'+q('source')+"[@id='"+name+"-uv']/"+q('float_array'))
    array.text=' '.join(format(float(x),'.17g') for x in UV.flat)
    node=root.find('.//'+q('node')+"[@id='"+name+"_a300']")
    node.set('id',name+'_surface1000');node.set('name',name+'_surface1000')
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)


def decode(raw,name,material):
    root=ET.fromstring(raw);q=lambda s:'{'+NS+'}'+s
    ids=[e.get('id') for e in root.iter() if e.get('id')]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate DAE identities')
    for e in root.iter():
        for field in ('url','source','target'):
            v=e.get(field,'')
            if v.startswith('#') and v[1:] not in ids:raise ValueError('Unresolved DAE reference')
    # An existing ID is not necessarily the right resource type. Resolve the
    # actual draw binding from the geometry instance, through Material, to its
    # effect; never accept a geometry/source ID as a material target.
    materials=root.findall('./'+q('library_materials')+'/'+q('material'))
    effects=root.findall('./'+q('library_effects')+'/'+q('effect'))
    geometries=root.findall('./'+q('library_geometries')+'/'+q('geometry'))
    if len(materials)!=1 or materials[0].get('id')!=material+'-material' or materials[0].get('name')!=material:
        raise ValueError('Material identity/type mismatch')
    if len(effects)!=1 or effects[0].get('id')!=material+'-effect':raise ValueError('Effect identity/type mismatch')
    instances=materials[0].findall(q('instance_effect'))
    if len(instances)!=1 or instances[0].get('url')!='#'+material+'-effect':raise ValueError('Material effect target/type mismatch')
    if len(geometries)!=1 or geometries[0].get('id')!=name+'-mesh':raise ValueError('Geometry identity/type mismatch')
    def array(suffix,width):
        e=root.find('.//'+q('source')+"[@id='"+name+'-'+suffix+"']/"+q('float_array'))
        if e is None:raise ValueError('Missing serialized array')
        a=np.fromstring(e.text,sep=' ')
        if int(e.get('count'))!=a.size or a.size%width or not np.isfinite(a).all():raise ValueError('Invalid serialized array')
        return a.reshape(-1,width)
    v=array('positions',3);uv=array('uv',2);n=array('normals',3)
    t=root.find('.//'+q('triangles'))
    if t is None or t.get('count')!='2':raise ValueError('Exact two-triangle finite surface required')
    if t.get('material')!=material+'-material':raise ValueError('Unexpected material slot')
    idx=np.fromstring(t.find(q('p')).text,sep=' ',dtype=int).reshape(2,3,3)
    if not np.array_equal(idx[:,:,0],TRIANGLES) or not np.array_equal(idx[:,:,2],TRIANGLES):raise ValueError('Changed collision/UV topology')
    if np.any(idx[:,:,1]!=np.arange(2)[:,None]):raise ValueError('Changed normal indexing')
    if not np.array_equal(uv,UV) or v.shape!=(4,3) or n.shape!=(2,3):raise ValueError('Unexpected serialized vertex attributes')
    node=root.find('.//'+q('node')+"[@id='"+name+"_surface1000']")
    if node is None or list(node)[0].tag!=q('instance_geometry'):raise ValueError('Missing positive native detail')
    geometry_instances=node.findall(q('instance_geometry'))
    if len(geometry_instances)!=1 or geometry_instances[0].get('url')!='#'+name+'-mesh':raise ValueError('Scene geometry target/type mismatch')
    bindings=geometry_instances[0].findall('./'+q('bind_material')+'/'+q('technique_common')+'/'+q('instance_material'))
    if len(bindings)!=1 or bindings[0].get('symbol')!=t.get('material') or bindings[0].get('target')!='#'+materials[0].get('id'):
        raise ValueError('Consumer material target/type mismatch')
    return v,n


def verify(raw,name,material,local_vertices,source,placement,scene):
    """Compare actual serialized DAE + actual proposed scene to exact source."""
    v,n=decode(raw,name,material);stage=rigid_matrix(placement)
    r=finite(scene['rotationMatrix'],(9,)).reshape(3,3);p=finite(scene['position'],(3,))
    if scene.get('scale')!=[1,1,1] or scene.get('collisionType')!='Visible Mesh Final':raise ValueError('Changed candidate collision/scale')
    expected=(local_vertices+np.asarray(source['position']))@stage[:3,:3].T+stage[:3,3]
    actual=v@r.T+p
    dev=float(np.linalg.norm(actual-expected,axis=1).max())
    if dev>1e-9 or not np.array_equal(v,local_vertices):raise ValueError('Finite footprint/source-basis changed')
    faces=actual[TRIANGLES];norm=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0]);areas=np.linalg.norm(norm,axis=1)/2
    if min(areas)<=0 or not np.all(norm[:,2]>0):raise ValueError('Inverted/degenerate collision geometry')
    expected_area=np.linalg.norm(np.cross(expected[1]-expected[0],expected[3]-expected[0]))
    if abs(areas.sum()-expected_area)>1e-7:raise ValueError('Finite surface area changed')
    normal=norm[0]/np.linalg.norm(norm[0]);offset=-float(normal@expected[0])
    if np.max(np.abs(actual@normal+offset))>1e-9:raise ValueError('Plane mismatch')
    # Explicit engine-style float32 quantization bound, not native measurement.
    f32=(v.astype(np.float32)@r.astype(np.float32).T+p.astype(np.float32)).astype(float)
    f32_error=float(np.linalg.norm(f32-expected,axis=1).max())
    normal_expected=np.cross(local_vertices[1]-local_vertices[0],local_vertices[3]-local_vertices[0]);normal_expected/=np.linalg.norm(normal_expected)
    if not np.allclose(n,normal_expected,atol=1e-14,rtol=0):raise ValueError('Serialized normal mismatch')
    return {'geometry_status':'Verified by offline serialized-DAE comparison','serialized_max_corner_deviation_m':dev,
        'float32_simulation_max_corner_error_m':f32_error,'corners_world_m':actual.tolist(),
        'plane_normal_world':normal.tolist(),'plane_offset_m':offset,'surface_area_m2':float(areas.sum()),
        'source_area_m2':float(expected_area),'triangles':2,'vertices':4,
        'boundary_edges':4,'collision_mode':'Visible Mesh Final','surface_closed_volume':False,
        'finite_footprint_status':'Exact four corners, two-triangle complete convex quadrilateral, no extension',
        'bounds_world_m':[actual.min(axis=0).tolist(),actual.max(axis=0).tolist()],
        'plane_residual_m':float(np.max(np.abs(actual@normal+offset))),
        'visual_equivalence':'Unknown','material_equivalence':'Unknown','collision_contact_equivalence':'Unknown',
        'terrain_query_API_equivalence':'Not provided by TSStatic; adoption blocked if essential source query required'}


def artifacts():
    """Pure artifact composition, useful for deterministic tests without writes."""
    if file_sha(ACCEPTED)!=ACCEPTED_SHA:raise ValueError('Accepted package changed')
    for p,expected in REFERENCE_PINS.items():
        if file_sha(p)!=expected:raise ValueError('Fixed source evidence/registry changed: '+str(p))
    poses=load(PLACEMENTS);observations=load(OBSERVATIONS);files={};stages={};deps=[]
    registry=CanonicalRegistry.load(REGISTRY);before=copy.deepcopy(registry.to_dict())
    pins={str(p):file_sha(p) for p in (ACCEPTED,PLACEMENTS,OBSERVATIONS,REGISTRY)}
    with zipfile.ZipFile(ACCEPTED) as accepted:
        for stage,(filename,pin) in STAGES.items():
            archive=SOURCE/filename
            if file_sha(archive)!=pin:raise ValueError('Original source archive changed: '+stage)
            pins[str(archive)]=pin
            with zipfile.ZipFile(archive) as src:
                rows=[r for r in load_scene_records(src) if r['class']=='TerrainBlock']
                if len(rows)!=1:raise ValueError('Exactly one original terrain required')
                source=rows[0];original_member=source['terrainFile'].lstrip('/');original=src.read(original_member)
            accepted_scene=[json.loads(line) for m in accepted.namelist() if m.endswith('items.level.json')
                for line in accepted.read(m).decode('utf-8-sig').splitlines() if line.strip()]
            prefix='p24_' if stage=='akina' else 'p25_'
            terrains=[r for r in accepted_scene if r['class']=='TerrainBlock' and r['name'].startswith(prefix)]
            if len(terrains)!=1:raise ValueError('Canonical source TerrainBlock missing/ambiguous')
            canonical=terrains[0];terrain_member=canonical['terrainFile'].lstrip('/');ter=accepted.read(terrain_member);decoded=parse_terrain(ter)
            native=[o for o in observations if o.get('kind')=='terrain' and o.get('stage')==stage]
            v,footprint=source_surface(source,decoded,native)
            material_member='levels/not_so_japan_toge/art/terrain/'+('main' if stage=='akina' else 'akagi')+'.materials.json'
            defs=json.loads(accepted.read(material_member));matching=[m for m in defs.values() if m.get('internalName')==decoded['material_names'][0]]
            if len(matching)!=1:raise ValueError('Ambiguous canonical TerrainMaterial')
            original_mat=matching[0];texture=original_mat['diffuseMap'];payload=accepted.read(texture.lstrip('/'))
            if original_mat.get('groundmodelName')!='ASPHALT':raise ValueError('Unexpected source physical terrain association')
            dep={'virtual_path':texture,'sha256':digest(payload),'bytes':len(payload),'provider':'accepted immutable canonical package'}
            if dep not in deps:deps.append(dep)
            name='p35_'+stage+'_terrain_planar_v1'
            texture_rows=[x for x in registry.resources.values() if '/levels/not_so_japan_toge/'+x['output_path']==texture]
            if len(texture_rows)!=1:raise ValueError('Canonical terrain texture registry ambiguous')
            candidate={'class':'Material','version':1.5,'groundType':'ASPHALT',
                'Stages':[{'baseColorMap':texture,'roughnessFactor':1,'metallicFactor':0}]}
            matrow=registry.register(resource_type='material',archive_sha256=fingerprint({'generator':'p35-planar/1','stage':stage}),
                virtual_path='generated/p35/'+stage+'.material.json',content_sha256=fingerprint(candidate),
                semantics=material_semantics(candidate),extension='.materials.json',
                dependencies={'Stages[0].baseColorMap':texture_rows[0]['canonical_id']},equivalence='unique',
                provenance={'source_terrain_definition':original_mat,'status':'Proposed mesh representation; visual/contact equivalence Unknown'})
            mat=matrow['runtime_name']
            raw=serialize(v,mat,name)
            meshrow=registry.register(resource_type='generated_source_terrain_plane',archive_sha256=pin,
                virtual_path='generated/p35/'+stage+'.dae',content_sha256=digest(raw),
                semantics={'role':'exact finite source-flat-terrain alternative','source_basis':source['rotationMatrix'],
                    'native_span_m':footprint['nominal_span_m'],'source_terrain_sha256':digest(original)},
                dependencies={'surface_material':matrow['canonical_id']},extension='.dae',equivalence='unique',
                provenance={'source_member':original_member,'classification':'Experimental, explicit adoption approval required'})
            member='levels/not_so_japan_toge/'+meshrow['output_path'];files[member]=raw
            stage_matrix=rigid_matrix(poses[stage]);origin=stage_matrix[:3,:3]@np.asarray(source['position'])+stage_matrix[:3,3]
            scene={'name':name,'class':'TSStatic','persistentId':identity(name),'__parent':'MissionGroup',
                'shapeName':'/'+member,'position':origin.tolist(),'rotationMatrix':stage_matrix[:3,:3].ravel().tolist(),
                'scale':[1,1,1],'collisionType':'Visible Mesh Final','decalType':'None','isRenderEnabled':True}
            verification=verify(raw,name,mat,v,source,poses[stage],scene)
            material={**candidate,'name':mat,'mapTo':mat,'persistentId':identity(mat)}
            files['levels/not_so_japan_toge/'+matrow['output_path']]=json_bytes({mat:material})
            stages[stage]={'source_record':source,'stage_transform':poses[stage],
                'source_terrain':{'archive':str(archive),'member':original_member,'sha256':digest(original)},
                'canonical_terrain':{'member':terrain_member,'sha256':digest(ter),'retained_unchanged':True},
                'footprint_resolution':footprint,'scene':scene,'verification':verification,
                'mesh_id':meshrow['canonical_id'],'material_id':matrow['canonical_id'],
                'material_mapping':{'source_definition_member':material_member,'source_definition':original_mat,
                    'candidate_definition':material,'texture_dependency':dep,
                    'mapping_status':'Proposed mesh PBR material, not source TerrainMaterial shader equivalence',
                    'uv_policy':'One0..1 repeat over finite authored plane; original missing diffuseSize/default projection unresolved',
                    'tiling_equivalence':'Unknown','ground_association':'Source groundmodelName ASPHALT -> candidate groundType ASPHALT; native contact unverified'}}
    registry.validate();after=registry.to_dict()
    for category,key in (('resources','canonical_id'),('sources','source_id')):
        new={r[key]:r for r in after[category]}
        if any(new[r[key]]!=r for r in before[category]):raise ValueError('Prior canonical registry continuity broken')
    m={'schema':'nsjt-p35-planar/1','classification':'Experimental OFFLINE alternative, not active replacement or runtime release',
       'active_adoption_approved':False,'native_ready':False,'inputs':pins,'stages':stages,
       'scenes':[s['scene'] for s in stages.values()],'dependencies':deps,
       'files':{n:{'relative_file':'resources/'+n,'sha256':digest(b),'bytes':len(b)} for n,b in sorted(files.items())},
       'source_binaries_modified':False,'road_support_floor':False,'canonical_library_copied':False,
       'registry':{'relative_file':'registry.json','previous_resources':len(before['resources']),
            'new_resources':len(after['resources'])-len(before['resources']),'prior_entries_unchanged':True},
       'blockers':['Explicit source-representation adoption approval','Native import/render/material/collision/contact test',
            'Source terrain-query role audit and any essential behavior preservation','Original terrain projection/visual equivalence unresolved'],
       'prior_3570_footprint_clearance':'Not inherited: native finite3584extent requires separate source-wide role/clearance evaluation'}
    return files,m,after


def build(output=OUT):
    output=Path(output)
    if output.exists():raise ValueError('Fresh ignored output directory required')
    files,m,registry=artifacts()
    output.mkdir(parents=True)
    for member,payload in files.items():
        p=output/'resources'/member;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(payload)
    (output/'manifest.json').write_bytes(json_bytes(m))
    (output/'registry.json').write_bytes(json_bytes(registry))
    (output/'geometry_equivalence.json').write_bytes(json_bytes({s:x['verification'] for s,x in m['stages'].items()}))
    (output/'proposed_scene.json').write_bytes(json_bytes(m['scenes']))
    return m


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=OUT)
    args=parser.parse_args();result=build(args.output)
    print(json.dumps({'output':str(args.output),'stages':list(result['stages']),'generated_files':len(result['files']),'native_ready':False}))
