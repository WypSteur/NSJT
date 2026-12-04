"""Self-contained terrain/default diagnostic; no staging or game execution."""
from pathlib import Path
import argparse,copy,hashlib,io,json,uuid,zipfile
import numpy as np
from PIL import Image,ImageDraw
from p22_registry import CanonicalRegistry
from p24_forest_terrain import parse_terrain
from p21b_material import environment
from p30_backend import json_bytes
from p33_pipeline import ROOT,load,sha
from p33_clearance import rigid_matrix

BASE='levels/not_so_japan_toge/'
ACCEPTED=ROOT/'build/p31_lod_fix/release01'
PLACEMENTS=Path(r'D:\NotSoJapanToge_Geodata\p33\engineering03\haruna_akagi_3_7500_3301\placements.json')
TEMPLATE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\content\levels\template.zip')
SOURCES=Path(r'D:\Initial D The Arcade Map Ports')


def obj(name,cls,**fields):
    return {'name':name,'class':cls,'persistentId':str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p34/'+name)),**fields}


def strings(value):
    if isinstance(value,str):yield value
    elif isinstance(value,dict):
        for v in value.values():yield from strings(v)
    elif isinstance(value,list):
        for v in value:yield from strings(v)


def package(files):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,b in sorted(files.items()):
            info=zipfile.ZipInfo(n,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o600<<16;z.writestr(info,b)
    return stream.getvalue()


def probes(position,rotation,source_rotation):
    """Bottom/left witnesses avoid native255-versus256 outer-grid ambiguity."""
    p=np.asarray(position);r=np.asarray(rotation).reshape(3,3);source_rotation=np.asarray(source_rotation).reshape(3,3)
    # For negative yaw use bottom interior points near far X, and left
    # unrotated-only points near far Y. Exact inverse tests verify both.
    inverse=np.linalg.inv(r);d=np.linalg.norm(r[:2,0]);angle=np.arctan2(r[1,0],r[0,0])
    edge=3200.;band=abs(np.sin(angle))*edge/2
    points=[('interior',p+r@np.array([1500.,1500.,0.])),
            ('rotated_only',p+r@np.array([edge,band,0.])),
            ('unrotated_only',p+source_rotation@np.array([band,edge,0.])),
            ('outside_both',p+np.array([-100.,-100.,0.]))]
    out=[]
    for label,q in points:
        local=inverse@(q-p)
        # Candidate yaw is small negative; diagonal must use original source
        # near-identity factors, not yawed matrix diagonal as an alternative.
        out.append({'label':label,'world_xyz_m':q.tolist(),'expected_plane_z_m':float(p[2]),
                    'local_rotated_xy_m':local[:2].tolist(),'ray_start_m':(q+[0,0,50]).tolist(),
                    'ray_direction_unit':[0,0,-1],'ray_length_m':100.,'expected_hit_distance_m':50.})
    return out


def build(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh diagnostic build directory required')
    sourcezip=ACCEPTED/'not_so_japan_toge.zip'
    if sha(sourcezip)!='77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3':raise ValueError('Accepted crossing package changed')
    registry=CanonicalRegistry.load(ACCEPTED/'registry.json');poses=load(PLACEMENTS)
    files={};origins=[];records=[];terrain_cases=[];witnesses=[]
    with zipfile.ZipFile(sourcezip) as z:
        names=set(z.namelist());source_records=[]
        for n in names:
            if n.endswith('items.level.json'):
                source_records.extend(json.loads(line) for line in z.read(n).decode('utf-8-sig').splitlines() if line.strip())
        def add_member(member):
            member=member.lstrip('/')
            if member not in names:
                cooked=str(Path(member).with_suffix('.dds')).replace('\\','/')
                if cooked not in names:raise ValueError('Unresolved accepted resource: '+member)
                member=cooked
            if member in files:return
            files[member]=z.read(member);origins.append({'member':member,'sha256':hashlib.sha256(files[member]).hexdigest(),'source':'accepted P31S package'})
            if member.endswith('.json'):
                for ref in strings(json.loads(files[member])):
                    if ref.startswith('/'+BASE):add_member(ref)
        def add_id(identity):
            row=registry.resources[identity];add_member(BASE+row['output_path'])
            for dep in row['dependencies'].values():add_id(dep)
        for stage in ['akina','akagi']:
            terrain=next(r for r in source_records if r.get('class')=='TerrainBlock' and (('p24_' if stage=='akina' else 'p25_') in r['name']))
            file=terrain['terrainFile'].lstrip('/');add_member(file)
            decoded=parse_terrain(files[file])
            material_name=decoded['material_names'][0]
            matches=[]
            for n in names:
                if n.endswith('.materials.json') and '/art/terrain/' in n:
                    defs=json.loads(z.read(n))
                    if any(d.get('internalName')==material_name for d in defs.values()):matches.append(n)
            if len(matches)!=1:raise ValueError('Ambiguous terrain material '+material_name)
            add_member(matches[0])
            # Accepted Akagi placement included +4760.9279 X; reconstruct source
            # placement from original source record instead of subtracting a guess.
            archive=SOURCES/('gameproject_akina_day_dry.zip' if stage=='akina' else 'gameproject_akagi.zip')
            from p1_geometry import load_scene_records
            with zipfile.ZipFile(archive) as original:source=next(r for r in load_scene_records(original) if r['class']=='TerrainBlock')
            for kind,yaw,offset in [('reference',0.,np.array([0.,12000.,0.])),('yaw',poses[stage]['yaw_degrees'],np.zeros(3))]:
                placement=dict(poses[stage],yaw_degrees=yaw);matrix=rigid_matrix(placement)
                p=matrix[:3,:3]@source['position']+matrix[:3,3]+offset
                r=matrix[:3,:3]@np.asarray(source['rotationMatrix']).reshape(3,3)
                name='p34_'+stage+'_'+kind
                record={k:copy.deepcopy(v) for k,v in terrain.items() if k not in ('name','persistentId','__parent','position','rotationMatrix')}
                record.update(obj(name,'TerrainBlock',__parent='MissionGroup',position=p.tolist(),rotationMatrix=r.ravel().tolist()))
                records.append(record)
                case={'name':name,'stage':stage,'kind':kind,'position_m':p.tolist(),'rotation_matrix':r.tolist(),
                      'terrainFile':terrain['terrainFile'],'terrain_payload_sha256':decoded['sha256'],'grid_samples':decoded['size'],
                      'squareSize_m':terrain['squareSize'],'material_internal_name':material_name,'lab_offset_m':offset.tolist(),
                      'source_record':{k:v for k,v in source.items() if not k.startswith('_')},'stage_transform':placement}
                # Common physical probes use exact selected yaw; for controls use
                # yawed hypothetical footprint at the same translated reference.
                yawmat=rigid_matrix(poses[stage])[:3,:3]@np.asarray(source['rotationMatrix']).reshape(3,3)
                case['probes']=probes(p,yawmat,source['rotationMatrix'])
                for q in case['probes']:
                    xy=np.asarray(q['world_xyz_m'])-p
                    local_y=np.linalg.solve(yawmat,xy)[:2];local_u=np.linalg.solve(np.asarray(source['rotationMatrix']).reshape(3,3),xy)[:2]
                    q['inside_yaw_255_and_256']=bool(np.all((local_y>0)&(local_y<255*14)))
                    q['inside_reference_255_and_256']=bool(np.all((local_u>0)&(local_u<255*14)))
                    q['expected_hit']=q['inside_yaw_255_and_256'] if kind=='yaw' else q['inside_reference_255_and_256']
                if not case['probes'][1]['inside_yaw_255_and_256'] or case['probes'][1]['inside_reference_255_and_256']:raise ValueError('Rotated-only witness not discriminating')
                if not case['probes'][2]['inside_reference_255_and_256'] or case['probes'][2]['inside_yaw_255_and_256']:raise ValueError('Unrotated-only witness not discriminating')
                terrain_cases.append(case)
            with zipfile.ZipFile(archive) as original:
                source_rows=load_scene_records(original)
            target_line=672 if stage=='akina' else 1080
            witness=next(r for r in source_rows if '/exported/' in r['_member'] and r['_line']==target_line)
            if any(k in witness for k in ('position','rotationMatrix')) or witness.get('collisionType')!='None':raise ValueError('Expected omitted source witness changed')
            source_name=witness['shapeName'].lstrip('/').lower()
            ids={s['canonical_id'] for s in registry.sources.values() if s['virtual_path'].lower()==source_name and s['resource_type']=='mesh'}
            if len(ids)!=1:raise ValueError('Source witness canonical mapping ambiguous')
            rid=ids.pop();add_id(rid)
            w={k:copy.deepcopy(v) for k,v in witness.items() if not k.startswith('_') and k not in ('name','persistentId','__parent','shapeName')}
            name='p34_'+stage+'_TSStatic_omitted';w.update(obj(name,'TSStatic',__parent='MissionGroup',shapeName='/'+BASE+registry.resources[rid]['output_path']))
            records.append(w);witnesses.append({'name':name,'class':'TSStatic','omitted':['position','rotationMatrix'],'source_member':witness['_member'],'source_line':target_line,'source_stage':stage})
            audio=next(r for r in source_rows if r['class']=='SFXEmitter' and r.get('name')=='thndr_rain')
            name='p34_'+stage+'_SFXEmitter_omitted';a={k:copy.deepcopy(v) for k,v in audio.items() if not k.startswith('_') and k not in ('name','persistentId','__parent','fileName','filename','soundAmbience','track')}
            a.update(obj(name,'SFXEmitter',__parent='MissionGroup',playOnAdd=False,volume=0))
            records.append(a);witnesses.append({'name':name,'class':'SFXEmitter','omitted':[k for k in ('position','rotationMatrix') if k not in audio],
                'source_member':audio['_member'],'source_line':audio['_line'],'audio_suppression':'Test-only: no file/track/ambience; playOnAddfalse/volume0; no behavior equivalence claim'})
            if stage=='akagi':
                space=next(r for r in source_rows if r['class']=='SFXSpace' and 'rotationMatrix' not in r)
                name='p34_akagi_SFXSpace_omitted';a={k:copy.deepcopy(v) for k,v in space.items() if not k.startswith('_') and k not in ('name','persistentId','__parent','soundAmbience')}
                a.update(obj(name,'SFXSpace',__parent='MissionGroup'));records.append(a)
                witnesses.append({'name':name,'class':'SFXSpace','omitted':['rotationMatrix'],'source_member':space['_member'],'source_line':space['_line'],'audio_suppression':'Test-only: source ambience removed'})
    env=environment(TEMPLATE)
    for e in env:
        e.update(obj('theLevelInfo' if e['class']=='LevelInfo' else 'p34_sky',e['class'],__parent='MissionGroup'))
        if e['class']=='LevelInfo':e.update(fogDensity=0,visibleDistance=30000)
    records+=env+[obj('PlayerDropPoints','SimGroup',__parent='MissionGroup')]
    # Keep the player well away from the interior downward-ray column even if
    # an engine implementation were to include dynamic vehicles in that query.
    terrain0=terrain_cases[1];spawn=np.asarray(terrain0['position_m'])+np.asarray(terrain0['rotation_matrix'])@np.array([1500.,1600.,0.])+[0,0,1]
    sp=obj('p34_spawn','SpawnSphere',__parent='PlayerDropPoints',position=spawn.tolist(),radius=5,dataBlock='SpawnSphereMarker')
    def lines(rows):return b''.join(json_bytes(r).replace(b'\n',b'')+b'\n' for r in rows)
    files[BASE+'main/items.level.json']=lines([obj('MissionGroup','SimGroup')])
    files[BASE+'main/MissionGroup/items.level.json']=lines(records)
    files[BASE+'main/MissionGroup/PlayerDropPoints/items.level.json']=lines([sp])
    files[BASE+'mainLevel.lua']=b'local M = {}\nreturn M\n'
    files[BASE+'info.json']=json_bytes({'title':'P3.4 Terrain + defaults diagnostic','description':'Isolated technical fixture, no roads or world acceptance.',
        'authors':'Not so Japan Toge technical project','previews':['_preview.png'],'defaultSpawnPointName':'p34_spawn',
        'spawnPoints':[{'objectname':'p34_spawn','name':'Terrain inspection only','preview':'_preview.png'}]})
    im=Image.new('RGB',(640,360),'#172733');d=ImageDraw.Draw(im);d.text((35,100),'P3.4 TERRAIN / DEFAULTS DIAGNOSTIC',fill='white');d.text((35,150),'TECHNICAL TEST ONLY - NO DRIVING ACCEPTANCE',fill='#a8d6ef');b=io.BytesIO();im.save(b,format='PNG');files[BASE+'_preview.png']=b.getvalue()
    contract={'schema':'nsjt-p34-terrain-contract/1','level':'not_so_japan_toge','terrains':terrain_cases,'witnesses':witnesses,
        'expectations':'Mathematical predictions only, not native results','native_material_layer_orientation':'Unknown: flat uniform source data cannot discriminate orientation',
        'no_original_zip_dependency':True,'no_source_controllers':True,'support_floor':False}
    files[BASE+'p34_contract.json']=json_bytes(contract)
    raw=package(files)
    if raw!=package(files):raise ValueError('Nondeterministic diagnostic package')
    output.mkdir(parents=True);(output/'nsjt_p34_terrain.zip').write_bytes(raw);(output/'contract.json').write_bytes(json_bytes(contract))
    manifest={'schema':'nsjt-p34-fixture/1','package_sha256':hashlib.sha256(raw).hexdigest(),'package_bytes':len(raw),
        'inputs':{str(p):sha(p) for p in [sourcezip,ACCEPTED/'registry.json',PLACEMENTS,TEMPLATE,
            SOURCES/'gameproject_akina_day_dry.zip',SOURCES/'gameproject_akagi.zip']},
        'files':{n:hashlib.sha256(b).hexdigest() for n,b in files.items()},'source_payloads':origins,
        'runtime_ready':False,'classification':'Prepared diagnostic only; native results Unknown; renewed exact authorization required'}
    (output/'manifest.json').write_bytes(json_bytes(manifest));return manifest


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(build(a.output)))
