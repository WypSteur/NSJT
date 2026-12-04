"""Generated-only, noncolliding asphalt and paint overlay for the frozen P33 deck.

No original mesh/material is edited. Texture payloads are referenced in the
existing self-contained library; no asset is copied to this layer. Native
appearance, z-fighting at distance and material binding remain runtime gates.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import uuid
import xml.etree.ElementTree as ET
import zipfile
import numpy as np
from p30_backend import dae_mesh, json_bytes, NS, prepare_sections

BASELINE = Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated01\not_so_japan_toge.zip')
BASELINE_SHA = '73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d'
CANDIDATE = Path(r'D:\NotSoJapanToge_Geodata\p33\engineering03\haruna_akagi_3_7500_3301\candidate.json')
OUT = Path(r'D:\NotSoJapanToge_Geodata\p40\road_visual01')
PREFIX = 'levels/not_so_japan_toge/art/generated/p40/road_visual/'
ASPHALT = 'NSJT_P40_ROAD_VISUAL_ASPHALT_V1'
PAINT = 'NSJT_P40_ROAD_VISUAL_WHITE_V1'
TEXTURE_ROOT = '/levels/not_so_japan_toge/art/canonical/texture/'
TEXTURES = {
    'baseColorMap': TEXTURE_ROOT+'c8ba239e70ecd0a1e4c94a76208da9c6fbe10b811b58555b59aeec3824299fb1.color.png',
    'normalMap': TEXTURE_ROOT+'7fdb2f490f4d190e524aa3cfe43bd3a19deb731f4fdbc66f7295df5248d2a9b8.normal.png',
    'roughnessMap': TEXTURE_ROOT+'c6e103300548706e3f8424c43831861902b2ea55dd8b8eedb631cbeb5b9f8ddf.data.png',
}
SOURCE_MATERIAL = 'levels/not_so_japan_toge/art/canonical/material/35a630c1b4abdf733ced4d6e24baa58b5b342e4df6834a1a55302bc6e954a8e8.materials.json'
SOURCE_ROAD = 'levels/not_so_japan_toge/art/canonical/generated_rural_mesh/05c1892004c7e96e4a827d93dbcca2e53aca29b7755779ef85086d5b92945c71.dae'
PHYSICAL_MATERIAL = 'levels/not_so_japan_toge/art/canonical/material/c74da8affec444ff457bcc392a07ece15ec993691bb15a454322097971912100.materials.json'
CONFIG = {
    'schema':'nsjt-p40-road-visual-config/1', 'seed':4000,
    'asphalt_offset_m':0.006, 'paint_offset_m':0.010,
    'asphalt_tile_m':[4.0,4.0], 'chunk_length_m':250.0,
    'source_junction_setback_m':5.0, 'paint_setback_m':10.0,
    'white_line_width_m':0.15, 'edge_inset_m':0.20,
    'center_dash_length_m':5.0, 'center_dash_gap_m':5.0,
    'center_context_fraction':[0.30,0.65],
}
MARKING_REFERENCES = [
    'https://www.mlit.go.jp/road/sign/kijyun/pdf/19741226kukakusenn.pdf',
    'https://www.ktr.mlit.go.jp/ktr_content/content/000890699.pdf',
    'https://www.maff.go.jp/j/nousin/attach/pdf/noudou-52.pdf',
]


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def textured_dae(vertices, triangles, uv, material, name):
    """New mesh only: replace generated backend's planar UV array, not source XML."""
    vertices=np.asarray(vertices,float);uv=np.asarray(uv,float)
    if uv.shape!=(len(vertices),2) or not np.isfinite(uv).all():
        raise ValueError('One finite explicit UV pair per generated vertex required')
    root=ET.fromstring(dae_mesh(vertices,triangles,material,name))
    node=root.find(".//{%s}float_array[@id='%s-uv-array']"%(NS,name))
    if node is None:raise ValueError('Generated UV source missing')
    node.text=' '.join(format(float(x),'.17g') for x in uv.flat)
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)


def check_config(config):
    c=dict(CONFIG,**config)
    for k in ('asphalt_offset_m','paint_offset_m','chunk_length_m','source_junction_setback_m',
              'paint_setback_m','white_line_width_m','edge_inset_m','center_dash_length_m','center_dash_gap_m'):
        if not np.isfinite(c[k]) or c[k]<=0:raise ValueError('Positive finite '+k+' required')
    if not (0<c['asphalt_offset_m']<c['paint_offset_m']<=0.015):raise ValueError('Visual offsets exceed declared envelope')
    if c['paint_setback_m']<c['source_junction_setback_m']:raise ValueError('Paint invades junction exclusion')
    tile=np.asarray(c['asphalt_tile_m'],float)
    if tile.shape!=(2,) or not np.isfinite(tile).all() or np.any(tile<=0):raise ValueError('Invalid metric UV tiles')
    lo,hi=c['center_context_fraction']
    if not 0<=lo<hi<=1:raise ValueError('Invalid provisional valley marking context')
    return c


def ribbon(sections,normals,station,fractions,lateral_a,lateral_b,offset):
    """Interpolate lateral fractions on the SAME piecewise-linear frozen sections."""
    rows=[];uv=[]
    for sec,n,s,a,b in zip(sections,normals,station,lateral_a,lateral_b):
        pair=np.column_stack([np.interp([a,b],fractions,sec[:,k]) for k in range(3)])
        rows.extend(pair+n*offset);uv.extend([[0,s/4],[1,s/4]])
    tri=[]
    for i in range(len(station)-1):
        # Frame sections run left-to-right and travel forward; upward winding.
        a=i*2;tri.extend([(a,a+1,a+2),(a+1,a+3,a+2)])
    return np.asarray(rows),np.asarray(tri,int),np.asarray(uv)


def visual_geometry(frames,config=None):
    c=check_config(config or {})
    sections,points,normals,tangents,u=prepare_sections(frames)
    station=np.asarray([f['distance_m'] for f in frames],float)
    if np.any(np.diff(station)<=0):raise ValueError('Strictly ordered source chainage required')
    width=np.linalg.norm(sections[:,-1]-sections[:,0],axis=1)
    if np.min(width)<=2*c['edge_inset_m']+c['white_line_width_m']:raise ValueError('Insufficient road width')
    lo=c['source_junction_setback_m'];hi=station[-1]-lo
    keep=np.where((station>=lo)&(station<=hi))[0]
    if len(keep)<2:raise ValueError('Road too short after protected junction exclusions')
    meshes=[]
    # Reuse every frozen top-surface lateral breakpoint; no crown approximation.
    for chunk in np.unique(np.floor((station[keep]-lo)/c['chunk_length_m']).astype(int)):
        indices=keep[np.floor((station[keep]-lo)/c['chunk_length_m']).astype(int)==chunk]
        # Include the next shared row. Adjacent chunks have byte-identical boundaries.
        if indices[-1]<keep[-1]:indices=np.r_[indices,indices[-1]+1]
        if len(indices)<2:continue
        s=sections[indices];n=normals[indices]
        v=(s+n[:,None,:]*c['asphalt_offset_m']).reshape(-1,3)
        uv=np.array([[np.linalg.norm(pt-row[0])/c['asphalt_tile_m'][0],station[i]/c['asphalt_tile_m'][1]]
                     for i,row in zip(indices,s) for pt in row])
        tri=[];cols=len(u)
        for r in range(len(indices)-1):
            for j in range(cols-1):
                a=r*cols+j;tri.extend([(a,a+1,a+cols),(a+1,a+cols+1,a+cols)])
        meshes.append({'role':'asphalt','id':'asphalt_%03d'%chunk,'vertices':v,'triangles':np.asarray(tri,int),
                       'uv':uv,'material':ASPHALT,'station_range_m':[float(station[indices[0]]),float(station[indices[-1]])]})
    paint=np.where((station>=c['paint_setback_m'])&(station<=station[-1]-c['paint_setback_m']))[0]
    # Physical lane edges remain unchanged; these narrow ribbons are visual paint.
    for side in ('left','right'):
        for k in range(0,len(paint)-1,125):
            ix=paint[k:min(k+126,len(paint))];inset=c['edge_inset_m']/width[ix];half=c['white_line_width_m']/(2*width[ix])
            center=inset if side=='left' else 1-inset
            v,t,uv=ribbon(sections[ix],normals[ix],station[ix],u,center-half,center+half,c['paint_offset_m'])
            meshes.append({'role':'edge_paint','id':'edge_'+side+'_%03d'%k,'vertices':v,'triangles':t,'uv':uv,'material':PAINT,
                           'station_range_m':[float(station[ix[0]]),float(station[ix[-1]])]})
    # Provisional 5 m / 5 m white dashed centre marking in the open-valley context.
    # Mountain approaches are intentionally not assigned a guessed passing policy.
    s0,s1=np.asarray(c['center_context_fraction'])*station[-1];dash=c['center_dash_length_m'];period=dash+c['center_dash_gap_m']
    for number,start in enumerate(np.arange(np.ceil(s0/period)*period,s1-dash,period)):
        query=np.unique(np.r_[start,station[(station>start)&(station<start+dash)],start+dash])
        ss=np.stack([np.column_stack([np.interp(query,station,sections[:,j,k]) for k in range(3)]) for j in range(len(u))],axis=1)
        nn=np.column_stack([np.interp(query,station,normals[:,k]) for k in range(3)]);nn/=np.linalg.norm(nn,axis=1)[:,None]
        ww=np.interp(query,station,width);half=c['white_line_width_m']/(2*ww)
        v,t,uv=ribbon(ss,nn,query,u,.5-half,.5+half,c['paint_offset_m'])
        meshes.append({'role':'center_paint','id':'center_%04d'%number,'vertices':v,'triangles':t,'uv':uv,'material':PAINT,
                       'station_range_m':[float(query[0]),float(query[-1])]})
    return meshes,c


def build(output=OUT,baseline=BASELINE,candidate=CANDIDATE,config=None):
    output,baseline,candidate=Path(output),Path(baseline),Path(candidate)
    if output.exists():raise ValueError('Fresh road-visual output required')
    if sha(baseline)!=BASELINE_SHA:raise ValueError('Frozen functional baseline changed')
    frames=json.loads(candidate.read_text())['frames'];meshes,c=visual_geometry(frames,config)
    # Coalesce disconnected dash polygons within bounded 250 m chunks, avoiding
    # a separate scene object/draw resource for each 5 m stripe.
    centers=[m for m in meshes if m['role']=='center_paint'];meshes=[m for m in meshes if m['role']!='center_paint']
    for group in sorted({int(m['station_range_m'][0]//c['chunk_length_m']) for m in centers}):
        rows=[m for m in centers if int(m['station_range_m'][0]//c['chunk_length_m'])==group]
        v=[];t=[];uv=[];offset=0
        for m in rows:
            v.extend(m['vertices']);t.extend(m['triangles']+offset);uv.extend(m['uv']);offset+=len(m['vertices'])
        meshes.append({'id':'center_chunk_%03d'%group,'role':'center_paint','vertices':np.asarray(v),
                       'triangles':np.asarray(t),'uv':np.asarray(uv),'material':PAINT,
                       'station_range_m':[rows[0]['station_range_m'][0],rows[-1]['station_range_m'][1]]})
    with zipfile.ZipFile(baseline) as z:
        # Accepted frame geometry is not trusted merely because its path is old:
        # compare every actual surface vertex against the frozen physical DAE.
        root=ET.fromstring(z.read(SOURCE_ROAD));positions=root.find('.//{%s}source/{%s}float_array'%(NS,NS))
        actual=np.fromstring(positions.text,sep=' ').reshape(-1,3)
        sections,points,*_=prepare_sections(frames);top=sections.reshape(-1,3)
        difference=float(np.max(np.abs(actual[:len(top)]+points[0]-top)))
        if len(actual)!=2*len(top) or difference>1e-9:raise ValueError('Frozen physical deck does not match visual source cross sections')
        source=json.loads(z.read(SOURCE_MATERIAL));stage=next(iter(source.values()))['Stages'][0]
        if any(stage.get(k)!=v for k,v in TEXTURES.items()):raise ValueError('Texture provenance mismatch')
        refs=[]
        for field,path in TEXTURES.items():
            cooked=path.lstrip('/').rsplit('.',1)[0]+'.dds'
            refs.append({'field':field,'virtual_path':path,'resolved_member':cooked,
                         'sha256':hashlib.sha256(z.read(cooked)).hexdigest(),'bytes':len(z.read(cooked))})
        protected={member:hashlib.sha256(z.read(member)).hexdigest() for member in (SOURCE_ROAD,PHYSICAL_MATERIAL,SOURCE_MATERIAL)}
    mats={ASPHALT:{'class':'Material','name':ASPHALT,'mapTo':ASPHALT,'version':1.5,
                  'Stages':[dict(TEXTURES,baseColorFactor=[0.86,0.86,0.86,1],normalMapStrength=1,metallicFactor=0)]},
          PAINT:{'class':'Material','name':PAINT,'mapTo':PAINT,'version':1.5,
                 'Stages':[{'baseColorFactor':[0.82,0.82,0.78,1],'roughnessFactor':0.85,'metallicFactor':0}]}}
    for name,d in mats.items():d['persistentId']=str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p40/material/'+name))
    files={PREFIX+'main.materials.json':json_bytes(mats)};scenes=[];summary=[]
    for m in meshes:
        name='p40_road_visual_'+m['id'];origin=m['vertices'][0];member=PREFIX+m['id']+'.dae'
        files[member]=textured_dae(m['vertices']-origin,m['triangles'],m['uv'],m['material'],name)
        scenes.append({'class':'TSStatic','name':name,'persistentId':str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p40/'+name)),
                       '__parent':'P40RoadVisuals','position':origin.tolist(),'scale':[1,1,1],
                       'shapeName':'/'+member,'isRenderEnabled':True,'collisionType':'None','decalType':'None'})
        summary.append({'id':m['id'],'role':m['role'],'member':member,'material':m['material'],
                        'vertices':len(m['vertices']),'triangles':len(m['triangles']),'station_range_m':m['station_range_m'],
                        'bounds_world':{'min':m['vertices'].min(axis=0).tolist(),'max':m['vertices'].max(axis=0).tolist()}})
    files['scene_patch.json']=json_bytes(scenes)
    files['registry_overlay.json']=json_bytes({'schema':'nsjt-p40-generated-resource-overlay/1','accepted_ids_modified':False,
        'materials':[{'id':name,'role':'generated_render_only','dependencies':refs if name==ASPHALT else []} for name in mats],
        'shapes':[{'id':x['id'],'path':x['member'],'material':x['material'],'content_sha256':hashlib.sha256(files[x['member']]).hexdigest()} for x in summary]})
    report={'schema':'nsjt-p40-road-visual-layer/1','config':c,'baseline_zip':str(baseline),'baseline_sha256':BASELINE_SHA,
        'candidate':str(candidate),'candidate_sha256':sha(candidate),'protected_baseline_members':protected,
        'files':{p:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)} for p,b in sorted(files.items())},
        'resources':summary,'texture_dependencies':refs,'new_texture_payload_bytes':0,'new_materials':2,
        'vertices':sum(m['vertices'] for m in summary),'triangles':sum(m['triangles'] for m in summary),'static_objects':len(scenes),
        'collision_triangles_added':0,'physical_road_changed':False,'groundmodel_changed':False,
        'surface_vertices_compared_to_frozen_DAE':len(top),'maximum_surface_coordinate_difference_m':difference,
        'junctions':'No overlay within first/last 5 m; source and physical seam untouched. Texture transition remains provisional.',
        'marking_reference_urls':MARKING_REFERENCES,'marking_status':'Proposed engineering visual: white edges; white 5/5 m dashed centre only central 30–65% valley. Not a legal designation or final artistic acceptance.',
        'uv_policy':'Metric road-relative UVs, 4 m across/along per texture tile; no world-planar stretch through turns.',
        'native_status':'Unknown: import, rendered texture scale, draw binding, depth fighting and shadows require new native acceptance.',
        'render_policy':'Opaque visual-only overlays 6 mm above original generated deck; paint 10 mm. No support collision; possible distance depth conflict remains Unknown.',
        'original_zip_runtime_dependencies':[],'source_assets_copied':0}
    output.mkdir(parents=True)
    for member,payload in files.items():
        p=output/member;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(payload)
    (output/'manifest.json').write_bytes(json_bytes(report))
    return report


def verify(output):
    output=Path(output);m=json.loads((output/'manifest.json').read_text())
    if sha(m['baseline_zip'])!=m['baseline_sha256'] or sha(m['candidate'])!=m['candidate_sha256']:raise ValueError('Input regression')
    for p,row in m['files'].items():
        if sha(output/p)!=row['sha256'] or (output/p).stat().st_size!=row['bytes']:raise ValueError('Road visual payload changed')
    scenes=json.loads((output/'scene_patch.json').read_text())
    if len(scenes)!=len(m['resources']) or len(scenes)!=m['static_objects']:raise ValueError('Visual resource accounting mismatch')
    if len({s['name'] for s in scenes})!=len(scenes) or len({s['persistentId'] for s in scenes})!=len(scenes):raise ValueError('Duplicate visual scene identity')
    if any(s['collisionType']!='None' or s['scale']!=[1,1,1] for s in scenes):raise ValueError('Visual layer cannot carry collision or stage scale')
    materials=json.loads((output/(PREFIX+'main.materials.json')).read_text())
    if set(materials)!={ASPHALT,PAINT} or any(d.get('mapTo')!=name or 'groundType' in d for name,d in materials.items()):
        raise ValueError('Visual-only material identities or physical omission changed')
    with zipfile.ZipFile(m['baseline_zip']) as z:
        for p,digest in m['protected_baseline_members'].items():
            if hashlib.sha256(z.read(p)).hexdigest()!=digest:raise ValueError('Physical/source material regression')
        for r in m['texture_dependencies']:
            if hashlib.sha256(z.read(r['resolved_member'])).hexdigest()!=r['sha256']:raise ValueError('Texture payload changed')
    for row,s in zip(m['resources'],scenes):
        if s['shapeName']!='/'+row['member'] or row['material'] not in materials:raise ValueError('Visual typed scene dependency mismatch')
        root=ET.fromstring((output/row['member']).read_bytes());ns={'c':NS}
        slots=root.findall('.//c:instance_material',ns)
        if len(slots)!=1 or slots[0].get('target')!='#'+row['material']+'-material':raise ValueError('Visual material binding mismatch')
        arrays=root.findall('.//c:float_array',ns)
        if any(not np.isfinite(np.fromstring(a.text,sep=' ')).all() for a in arrays):raise ValueError('Nonfinite serialized visual geometry')
    return {'schema':'nsjt-p40-road-visual-verification/1','passed':True,'static_objects':len(scenes),
            'collision_triangles_added':0,'source_and_physical_baseline_preserved':True,'native_appearance':'Unknown'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['build','verify']);p.add_argument('--output',type=Path,default=OUT)
    a=p.parse_args();print(json.dumps(build(a.output) if a.command=='build' else verify(a.output),sort_keys=True))
