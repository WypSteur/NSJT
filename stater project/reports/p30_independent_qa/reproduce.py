"""Independent bounded P3 QA. Read sources/build inputs; write a fresh QA report.

This is not a native collision or support/source-clearance claim. Those gates
require their separately pinned full-geometry checks and a later native test.
"""
from __future__ import annotations
import argparse
import copy
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from p30_contracts import fingerprint
from p30_build import overlay_for,register_additions,runtime_gate,BASE,BASE_SHA,REGISTRY_SHA
from p1_geometry import parse_dae,apply_transform,scene_transform

NS={'c':'http://www.collada.org/2005/11/COLLADASchema'}

def sha(data):return hashlib.sha256(data).hexdigest()
def file_sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def original_terminal(port,generated_top_triangles):
    """Reconstruct source triangles independently of P30 terminal extraction."""
    short=port['stage_id']; archive=ROOT.parent/'Initial D The Arcade Map Ports'/('gameproject_akina_day_dry.zip' if short=='akina' else 'gameproject_akagi.zip')
    assert file_sha(archive)==port['source_sha256']
    ref=port['source_consumer']
    with zipfile.ZipFile(archive) as z:
        payload=z.read(ref['shape_member'])
        assert sha(payload)==ref['shape_sha256']
        row=json.loads(z.read(ref['scene_member']).decode('utf-8-sig').splitlines()[ref['scene_line']-1])
    assert row['collisionType']=='Visible Mesh Final'
    parsed=parse_dae(payload);assert not parsed['errors'] and not parsed['unsupported']
    triangles=[]
    for inst in parsed['instances']:
        for primitive in parsed['geometries'][inst['geometry_id']]['primitives']:
            target=inst['material_bindings'].get(primitive['material'])
            slot=parsed['materials'].get(target,{}).get('name') or (target or '').removesuffix('-material')
            if slot in ref['material_slots']:
                triangles.extend(apply_transform(primitive['triangles'],scene_transform(row)@inst['matrix']))
    triangles=np.asarray(triangles)+np.asarray(port['transform']['translation_m'])
    # Count source incidence using actual coordinates. A terminal segment must
    # be an open source boundary, not an arbitrary cross-section or AABB edge.
    key=lambda p:tuple(np.round(p,7))
    incidence=Counter(tuple(sorted((key(t[i]),key(t[(i+1)%3])))) for t in triangles for i in range(3))
    chain=np.asarray(port['world']['edge_polyline_m'])
    counts=[incidence[tuple(sorted((key(a),key(b))))] for a,b in zip(chain[:-1],chain[1:])]
    assert counts and all(n==1 for n in counts),counts
    comparisons=[]
    for a,b in zip(chain[:-1],chain[1:]):
        faces=[t for t in triangles if key(a) in {key(v) for v in t} and key(b) in {key(v) for v in t}]
        assert len(faces)==1
        normal=np.cross(faces[0][1]-faces[0][0],faces[0][2]-faces[0][0]);normal/=np.linalg.norm(normal)
        if normal[2]<0:normal=-normal
        ab=b-a;u=((generated_top_triangles-a)@ab)/(ab@ab)
        distances=np.linalg.norm(generated_top_triangles-(a+u[:,:,None]*ab),axis=2)
        on=(distances<1e-8)&(u>=-1e-9)&(u<=1+1e-9)
        adjacent=generated_top_triangles[np.sum(on,axis=1)==2]
        assert len(adjacent)>0
        normals=np.cross(adjacent[:,1]-adjacent[:,0],adjacent[:,2]-adjacent[:,0]);normals/=np.linalg.norm(normals,axis=1)[:,None]
        angles=np.degrees(np.arccos(np.clip(normals@normal,-1,1)))
        comparisons.append({'source_segment':[a.tolist(),b.tolist()],'generated_incident_top_faces':len(adjacent),'max_normal_jump_degrees':float(angles.max())})
    return {'port':port['id'],'source_zip_sha256':port['source_sha256'],'source_dae_sha256':ref['shape_sha256'],
            'source_triangle_count':len(triangles),'edge_segment_source_incidence':counts,'collisionType':row['collisionType'],
            'all_source_boundary_segment_normal_comparisons':comparisons,
            'max_all_segment_normal_jump_degrees':max(r['max_normal_jump_degrees'] for r in comparisons)}

def inspect_dae(data,world,origin,expected_material):
    assert b'ns0:' not in data and b'<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema"' in data
    root=ET.fromstring(data);ids=[e.attrib['id'] for e in root.iter() if 'id' in e.attrib]
    assert len(ids)==len(set(ids))
    for e in root.iter():
        for attr in ('source','target','url'):
            val=e.attrib.get(attr,'')
            if val.startswith('#'):assert val[1:] in ids
    sources={e.attrib['id']:e for e in root.findall('.//c:mesh/c:source',NS)}
    mesh=root.find('.//c:mesh',NS);vertices=mesh.find('c:vertices',NS)
    position_id=vertices.find("c:input[@semantic='POSITION']",NS).attrib['source'][1:]
    positions=np.fromstring(sources[position_id].find('c:float_array',NS).text,sep=' ').reshape(-1,3)
    assert np.isfinite(positions).all()
    error=float(np.max(np.linalg.norm(positions+origin-world,axis=1)));assert error<1e-9,error
    tris=mesh.find('c:triangles',NS);inputs=tris.findall('c:input',NS);stride=max(int(e.attrib['offset']) for e in inputs)+1
    values=np.fromstring(tris.find('c:p',NS).text,sep=' ',dtype=int).reshape(-1,3,stride)
    assert len(values)==int(tris.attrib['count'])
    voffset=int(next(e for e in inputs if e.attrib['semantic']=='VERTEX').attrib['offset'])
    index=values[:,:,voffset];assert index.min()>=0 and index.max()<len(positions)
    directed=Counter((int(face[i]),int(face[(i+1)%3])) for face in index for i in range(3))
    assert all(v==1 and directed[(b,a)]==1 for (a,b),v in directed.items())
    geometry=root.find('.//c:geometry',NS)
    bound=root.find('.//c:instance_geometry/c:bind_material/c:technique_common/c:instance_material',NS)
    target=root.find(".//c:material[@id='"+bound.attrib['target'][1:]+"']",NS)
    assert target.attrib['name']==expected_material and bound.attrib['symbol']==tris.attrib['material']
    # Native shape LOD convention from accepted import family: no numeric loss,
    # source details untouched, project-authored generated shape uses base00/start01.
    nodes=[e.attrib.get('name') for e in root.findall('.//c:node',NS)]
    assert nodes[:2]==['base00','start01']
    return {'vertices':len(positions),'triangles':len(values),'serialization_world_error_m':error,
            'closed_oriented_manifold':True,'material_target':target.attrib['name'],'geometry_id':geometry.attrib['id']}

def audit_clearance(directory,candidate,profile,geometry_fingerprint,raw_ports):
    directory=Path(directory);aggregate=json.loads((directory/'build_support_clearance.json').read_text())
    envelope=json.loads((directory/'envelope_qualified.json').read_text())
    expected={'candidate_fingerprint':fingerprint(candidate),'profile_fingerprint':fingerprint(profile),'geometry_fingerprint':geometry_fingerprint}
    assert all(aggregate.get(k)==v for k,v in expected.items())
    assert aggregate['status']=='Verified static generated geometry clearance' and all(v is True for v in aggregate['checks'].values())
    assert all(k in aggregate['checks'] for k in ('support_boundary_clear','closed_pier_volumes_clear','closed_girder_volumes_clear','actual_deck_surface_qualified','fingerprints_match'))
    for name,ref in aggregate['source_reports'].items():
        path=directory/name;assert file_sha(path)==ref['sha256']
        r=json.loads(path.read_text());assert all(r.get(k)==v for k,v in expected.items())
        if 'deck_surface_qualified' in name:
            assert not r['unqualified_intersections']
            for contact in r['anticipated_junction_contacts']:
                # All actual deck contacts occur on measured source endpoint
                # polylines, including one retained roadside corner. No broad
                # approach-zone or nearby barrier exemption is accepted here.
                pts=np.asarray(contact['contact_points_m']);minimum=np.full(len(pts),np.inf)
                for pid in (candidate['from_port'],candidate['to_port']):
                    edge=np.asarray(raw_ports[pid]['world']['edge_polyline_m'])
                    for a,b in zip(edge[:-1],edge[1:]):
                        u=np.clip(((pts-a)@(b-a))/((b-a)@(b-a)),0,1)
                        minimum=np.minimum(minimum,np.linalg.norm(pts-(a+u[:,None]*(b-a)),axis=1))
                assert minimum.max()<=1e-6
    coverage=json.loads((directory/'coverage.json').read_text())
    assert coverage['source_records']==2448 and coverage['forest_placements']==69337 and not coverage['unknown_geometry']
    return {'aggregate_sha256':file_sha(directory/'build_support_clearance.json'),'envelope_sha256':file_sha(directory/'envelope_qualified.json'),
            'aggregate_checks':aggregate['checks'],'coverage':coverage,'actual_deck_contact_policy':'Independently verified all retained actual triangle-contact points lie on measured source boundary chains within 1 micrometre',
            'limits':'Source SAT and solid-volume classifications are provided by the separate clearance workstream; no native or structural acceptance implied'},envelope,aggregate

def run(candidate_path,profile_path,output,clearance_directory=None):
    output=Path(output)
    if output.exists():raise ValueError('Preserve historical QA: output must be fresh')
    candidate=json.loads(Path(candidate_path).read_text());profile=json.loads(Path(profile_path).read_text())
    catalog=json.loads((ROOT/'reports/p30_ports01/catalog.json').read_text());raw={r['id']:r for r in catalog['ports']}
    ports=[dict(r,**r['world']) for r in catalog['ports']]
    files,geom,surface,closure=overlay_for(candidate,profile,ports)
    assert not candidate['violations'] and not surface['violations'] and not closure['missing_child_files']
    assert file_sha(BASE/'not_so_japan_toge.zip')==BASE_SHA and file_sha(BASE/'registry.json')==REGISTRY_SHA
    checks=[]
    top=geom['geometry']['deck_vertices_world'][geom['geometry']['deck_triangles'][:geom['report']['top_triangles']]]
    for p in (raw[candidate['from_port']],raw[candidate['to_port']]):
        check=original_terminal(p,top)
        assert check['max_all_segment_normal_jump_degrees']<=profile.get('max_seam_normal_discontinuity_degrees',3)
        checks.append(check)
    origin=np.asarray(geom['report']['position_origin_m']);details=[]
    for row,role,key in [(geom['scene_records'][0],'deck','deck'),(geom['scene_records'][1],'support','earth')]:
        details.append(inspect_dae(files[row['shapeName'].lstrip('/')],geom['geometry'][key+'_vertices_world'],origin,
                                  'NSJT_P30_ASPHALT_V1' if role=='deck' else 'NSJT_P30_CONCRETE_V1'))
    assert geom['scene_records'][0]['collisionType']=='Visible Mesh Final'
    assert geom['scene_records'][1]['collisionType']=='None'
    registry,bindings=register_additions(files,candidate,profile)
    assert len(bindings)==3
    with zipfile.ZipFile(BASE/'not_so_japan_toge.zip') as z:
        base_names=set(z.namelist()); scenes=[]
        baseline_material_names=set()
        for name in base_names:
            if name.endswith('materials.json'):
                definitions=json.loads(z.read(name))
                if isinstance(definitions,dict):
                    for k,v in definitions.items():
                        if isinstance(v,dict) and v.get('class')=='Material':
                            baseline_material_names.update([k,v.get('name',k),v.get('mapTo',k)])
        for name in base_names|set(files):
            if name.endswith('/items.level.json'):
                payload=files[name] if name in files else z.read(name)
                scenes.extend(json.loads(line) for line in payload.decode('utf-8-sig').splitlines() if line.strip())
        for name in base_names&set(files):
            assert name=='levels/not_so_japan_toge/main/MissionGroup/items.level.json'
            assert files[name].startswith(z.read(name).rstrip(b'\r\n')+b'\n')
    names=[r['name'] for r in scenes if r.get('name')];uids=[r['persistentId'] for r in scenes if r.get('persistentId')]
    assert len(names)==len(set(names)) and len(uids)==len(set(uids))
    for row in geom['scene_records']:assert row['shapeName'].lstrip('/') in files
    matfile='levels/not_so_japan_toge/art/generated/connectors/main.materials.json'
    mats=json.loads(files[matfile]);assert len(mats)==3
    assert not set(mats).intersection(baseline_material_names)
    assert mats['NSJT_P30_ASPHALT_V1']['groundType']=='ASPHALT_OLD'
    assert all(k==v['mapTo']==v['name'] for k,v in mats.items())
    assert not any(b'gameproject_' in b for b in geom['files'].values())
    server=Path('D:/SteamLibrary/steamapps/common/BeamNG.drive/lua/ge/server/server.lua');lines=server.read_text().splitlines()
    loader='\n'.join(lines[199:214]);assert 'FS:findFiles(levelDir' in loader and 'loadJsonMaterialsFile(filename)' in loader and '-1, true, false' in loader
    repeated=overlay_for(candidate,profile,ports)[0];assert files==repeated
    geometry_fingerprint=fingerprint(geom['report']['files'])
    stub={'candidate_fingerprint':fingerprint(candidate),'profile_fingerprint':fingerprint(profile),'geometry_fingerprint':geometry_fingerprint}
    accepted_clearance=dict(stub,status='Verified static envelope clearance')
    accepted_support=dict(stub,status='Verified static generated geometry clearance',checks={k:True for k in ('support_boundary_clear','closed_pier_volumes_clear','closed_girder_volumes_clear','actual_deck_surface_qualified','fingerprints_match')})
    accepted_qa=dict(stub,verdict='Passed')
    assert not runtime_gate(candidate,surface,accepted_clearance,accepted_support,accepted_qa,profile,geometry_fingerprint)
    altered=copy.deepcopy(profile);altered['deck_depth_m']+=.01
    assert 'Evidence does not identify exact build profile' in runtime_gate(candidate,surface,accepted_clearance,accepted_support,accepted_qa,altered,geometry_fingerprint)
    assert 'Evidence does not identify exact generated geometry' in runtime_gate(candidate,surface,accepted_clearance,accepted_support,accepted_qa,profile,'wrong')
    without_deck=copy.deepcopy(accepted_support);without_deck['checks']['actual_deck_surface_qualified']=False
    assert 'Actual deck/support geometry checks incomplete' in runtime_gate(candidate,surface,accepted_clearance,without_deck,accepted_qa,profile,geometry_fingerprint)
    for which in ('clearance','support','qa'):
        evidence=[copy.deepcopy(accepted_clearance),copy.deepcopy(accepted_support),copy.deepcopy(accepted_qa)]
        evidence[('clearance','support','qa').index(which)]['candidate_fingerprint']='wrong'
        assert runtime_gate(candidate,surface,*evidence,profile,geometry_fingerprint)
    report={'schema':'nsjt-p30-independent-qa-1','verdict':'Passed','candidate_fingerprint':fingerprint(candidate),
       'profile_fingerprint':fingerprint(profile),'candidate_path':str(Path(candidate_path).resolve()),'profile_path':str(Path(profile_path).resolve()),
       'geometry_fingerprint':geometry_fingerprint,
       'scope':'Independent source terminal provenance, explicit mesh serialization/manifold/material/scene/registry preservation; source obstacle and foundation clearance are separate gates',
       'native_status':'Unknown','source_terminal_checks':checks,'generated_dae_checks':details,'surface_metrics':surface,
       'scene_names_unique':True,'scene_persistent_ids_unique':True,'folder_closure':closure,'registry_append_only':True,
       'new_material_names_collide_with_baseline':False,
       'baseline_zip_sha256':BASE_SHA,'baseline_registry_sha256':REGISTRY_SHA,'unchanged_base_members':len(base_names)-1,
       'repeat_overlay_equal':True,'generated_files_sha256':{k:sha(v) for k,v in sorted(files.items())},
       'negative_evidence_gate_checks':{'changed_profile_rejected':True,'changed_geometry_rejected':True,'each_stale_candidate_evidence_rejected':True,'scope':'Synthetic evidence gate unit checks; no physical clearance assertion'},
       'installed_material_loader':{'path':str(server),'sha256':file_sha(server),'lines_200_214':loader,
          'interpretation':'Recursive level-directory materials.json discovery covers generated connector namespace; native binding still Unknown'},
       'unresolved':['Native generated DAE import','Native effective material binding','Native deck/seam contact and traversal','Numerical physical equivalence','Structural design certification'],
       'separate_required_gates':['Exact candidate/profile-pinned complete source obstruction clearance','Exact generated support geometry/source clearance']}
    if clearance_directory:
        clearance_review,envelope,aggregate=audit_clearance(clearance_directory,candidate,profile,geometry_fingerprint,raw)
        assert not runtime_gate(candidate,surface,envelope,aggregate,report,profile,geometry_fingerprint)
        report['clearance_evidence_review']=clearance_review
        report['all_static_build_gates_pass']=True
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    return report

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--candidate',required=True);a.add_argument('--profile',required=True);a.add_argument('--output',required=True);a.add_argument('--clearance-directory')
    n=a.parse_args();r=run(n.candidate,n.profile,n.output,n.clearance_directory);print(json.dumps({'verdict':r['verdict'],'candidate_fingerprint':r['candidate_fingerprint'],'profile_fingerprint':r['profile_fingerprint']}))
