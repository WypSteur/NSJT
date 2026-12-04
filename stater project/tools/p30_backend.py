"""Project-authored connector geometry. No source mutation, staging or game calls.

Explicit triangle strips are the accepted static candidate backend: unlike
MeshRoad's native Catmull-Rom tessellation, every supplied seam vertex survives.
Native import, collision/contact and visual acceptance remain unverified.
"""
from __future__ import annotations
import hashlib
import json
import math
import re
import uuid
import xml.etree.ElementTree as ET
import numpy as np

VERSION = 'nsjt-connector-backend-1'
BASE = 'levels/not_so_japan_toge/art/generated/connectors/'
NS = 'http://www.collada.org/2005/11/COLLADASchema'
ET.register_namespace('', NS)


def unit(v):
    v = np.asarray(v, dtype=float)
    if v.shape != (3,) or not np.isfinite(v).all() or np.linalg.norm(v) < 1e-10:
        raise ValueError('Invalid finite nonzero 3-vector')
    return v / np.linalg.norm(v)


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()


def object_record(name, cls, **fields):
    return dict(name=name, **{'class':cls}, persistentId=str(uuid.uuid5(
        uuid.NAMESPACE_URL, 'nsjt/p30/'+name)), __parent='MissionGroup', **fields)


def prepare_sections(frames):
    """Retain every cross-section breakpoint, including crowned source seams.

    Input cross-sections are ordered left-to-right looking along travel. Every
    supplied breakpoint enters the common cumulative-width parameterization;
    resampling is piecewise linear, never smoothing or flattening a source seam.
    """
    if len(frames) < 2:
        raise ValueError('At least two frames required')
    points, normals, sections, params, tangents = [], [], [], [], []
    for f in frames:
        p = np.asarray(f['position'], dtype=float)
        if p.shape != (3,) or not np.isfinite(p).all():
            raise ValueError('Invalid position')
        t, n = unit(f['tangent']), unit(f['normal'])
        if n[2] <= 0 or abs(float(np.dot(t,n))) > 0.02:
            raise ValueError('Road frame normal must be upward and perpendicular to tangent')
        right = unit(np.cross(t,n))
        width = float(f['width'])
        if not math.isfinite(width) or width <= 0:
            raise ValueError('Nonpositive width')
        sec = np.asarray(f.get('cross_section', [p-right*width/2,p+right*width/2]),dtype=float)
        if sec.ndim != 2 or sec.shape[1] != 3 or len(sec)<2 or not np.isfinite(sec).all():
            raise ValueError('Invalid cross-section')
        d = np.linalg.norm(np.diff(sec,axis=0),axis=1)
        if min(d)<1e-8 or np.dot(sec[-1]-sec[0],right)<=0:
            raise ValueError('Cross-section duplicate or reversed left/right order')
        lateral = (sec-sec[0]) @ right
        if np.min(np.diff(lateral)) <= 1e-8:
            raise ValueError('Cross-section folds back laterally')
        u = np.asarray(f.get('cross_section_fractions',np.concatenate(([0.],np.cumsum(d)))/sum(d)),dtype=float)
        if len(u)!=len(sec) or not np.isfinite(u).all() or u[0]!=0 or u[-1]!=1 or np.min(np.diff(u))<=0:
            raise ValueError('Cross-section fractions must strictly increase from 0 to 1')
        sections.append(sec);params.append(u);points.append(p);normals.append(n);tangents.append(t)
    points, normals = np.array(points), np.array(normals)
    lengths=np.linalg.norm(np.diff(points,axis=0),axis=1)
    if min(lengths)<1e-5:
        raise ValueError('Duplicate consecutive frames')
    if np.min(np.sum(normals[:-1]*normals[1:],axis=1))<=0:
        raise ValueError('Abrupt normal reversal')
    # Exact union; no rounding removes a source breakpoint.
    common=np.unique(np.concatenate(params))
    if len(common)>1024:
        raise ValueError('Too many incompatible lateral breakpoints; resampling contract required')
    sampled=np.array([np.array([np.interp(common,u,s[:,axis]) for axis in range(3)]).T
                      for s,u in zip(sections,params)])
    return sampled, points, normals, np.array(tangents), common


def strip_triangles(rows, columns, offset=0, reverse=False):
    out=[]
    for i in range(rows-1):
        for j in range(columns-1):
            a=offset+i*columns+j;b=a+1;c=a+columns;d=c+1
            ts=[(a,b,c),(b,d,c)]
            out.extend(tuple(reversed(t)) if reverse else t for t in ts)
    return out


def make_deck(sections, normals, depth):
    rows,cols,_=sections.shape
    top=sections.reshape(-1,3)
    bottom=(sections-depth*normals[:,None,:]).reshape(-1,3)
    vertices=np.concatenate((top,bottom))
    triangles=strip_triangles(rows,cols)
    top_count=len(triangles)
    triangles+=strip_triangles(rows,cols,len(top),True)
    # Winding of top rows is fixed by the declared travel-oriented left/right.
    for i in range(rows-1):
        for j,rev in ((0,True),(cols-1,False)):
            a=i*cols+j;b=(i+1)*cols+j;c=a+len(top);d=b+len(top)
            ts=[(a,c,b),(b,c,d)]
            triangles.extend(tuple(reversed(t)) if rev else t for t in ts)
    for i,rev in ((0,True),(rows-1,False)):
        for j in range(cols-1):
            a=i*cols+j;b=a+1;c=a+len(top);d=b+len(top)
            ts=[(a,b,c),(b,d,c)]
            triangles.extend(tuple(reversed(t)) if rev else t for t in ts)
    triangles=np.array(triangles,dtype=int)
    face=np.cross(vertices[triangles[:,1]]-vertices[triangles[:,0]],
                  vertices[triangles[:,2]]-vertices[triangles[:,0]])
    if np.any(np.linalg.norm(face,axis=1)<1e-10):
        raise ValueError('Degenerate generated deck triangle')
    if np.any(face[:top_count,2]<=0):
        raise ValueError('Folded/reversed road top triangle')
    return vertices,triangles,top_count


def make_corridor(sections, points, normals, tangents, profile):
    """Visible generated shoulder/embankment only, with no substitute collision.

    Toe height is explicit generated design data. No source terrain is sampled
    or modified, and this mesh is not evidence of ground/structural feasibility.
    """
    shoulder=float(profile.get('shoulder_width_m',2.0))
    slope=float(profile.get('embankment_slope_hv',2.0))
    datum=float(profile.get('corridor_base_z_m',0.0))
    if not all(map(math.isfinite,(shoulder,slope,datum))) or shoulder<=0 or slope<=0:
        raise ValueError('Invalid embankment design profile')
    vertices=[];triangles=[]
    for side,index in ((-1,0),(1,-1)):
        rows=[]
        for sec,p,n,t in zip(sections,points,normals,tangents):
            right=unit(np.cross(t,n)); edge=sec[index]
            shoulder_pt=edge+side*right*shoulder
            shoulder_pt[2]-=0.10
            drop=shoulder_pt[2]-datum
            if drop<=0:
                raise ValueError('Embankment toe must be below shoulder')
            # Landform reaches one explicit generated design datum. Its extent
            # grows with height; the caller must check this entire footprint.
            horizontal_right=unit([right[0],right[1],0])
            toe=shoulder_pt+side*horizontal_right*drop*slope
            toe[2]=datum
            rows.append([edge-[0,0,.02],shoulder_pt,toe])
        rows=np.asarray(rows)
        offset=len(vertices)
        vertices.extend(rows.reshape(-1,3))
        triangles.extend(strip_triangles(len(rows),3,offset,side<0))
    return np.asarray(vertices),np.asarray(triangles,dtype=int)


def make_viaduct(sections, points, normals, tangents, profile):
    """Visible prototype girders and vertical piers; no structural certification.

    Support solids are separate collision-None resources. End setbacks allow
    approach spans to reach source roads without putting columns at seams.
    Every support triangle is returned for source and clearance verification.
    """
    datum=float(profile.get('corridor_base_z_m',0.0))
    interval=float(profile.get('pier_spacing_m',60.0))
    setback=float(profile.get('support_end_setback_m',10.0))
    pier_width=float(profile.get('pier_width_m',4.0))
    girder_depth=float(profile.get('girder_depth_m',1.25))
    girder_width=float(profile.get('girder_width_m',.5))
    depth=float(profile.get('deck_depth_m',.35))
    if not all(map(math.isfinite,(datum,interval,setback,pier_width,girder_depth,girder_width))) or min(interval,pier_width,girder_depth,girder_width)<=0 or setback<0:
        raise ValueError('Invalid viaduct design parameters')
    station=np.concatenate(([0.],np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))))
    keep=np.where((station>=setback)&(station<=station[-1]-setback))[0]
    if len(keep)<2:raise ValueError('Viaduct too short for declared approach support setbacks')
    vertices=[];triangles=[];piers=[]
    foundations=profile.get('pier_foundations',[])
    if not isinstance(foundations,list):raise ValueError('Pier foundations must be a list')
    used_foundations=set()
    def add(v,t):
        offset=len(vertices);vertices.extend(v);triangles.extend(t+offset)
    for side in (-1,1):
        rows=[]
        for i in keep:
            right=unit(np.cross(tangents[i],normals[i]))
            width=np.linalg.norm(sections[i,-1]-sections[i,0])
            center=points[i]+side*right*width*.30-(depth+.02)*normals[i]
            rows.append([center-right*girder_width/2,center+right*girder_width/2])
        v,t,_=make_deck(np.asarray(rows),normals[keep],girder_depth);add(v,t)
    next_station=setback
    for i in keep:
        if station[i]<next_station:continue
        t=unit([tangents[i,0],tangents[i,1],0]);right=unit(np.cross(t,[0,0,1]))
        p=points[i].copy();p[2]-=depth+girder_depth+.02
        matches=[(k,r) for k,r in enumerate(foundations) if
                 ('frame_index' in r and r['frame_index']==int(i)) or
                 ('station_m' in r and abs(float(r['station_m'])-float(station[i]))<=1e-7)]
        if len(matches)>1:raise ValueError('Ambiguous pier foundation override')
        foundation=datum;provenance={'status':'Generated design datum; not measured source ground'}
        if matches:
            key,row=matches[0]
            if key in used_foundations:raise ValueError('Pier foundation matched twice')
            used_foundations.add(key);foundation=float(row['base_z_m'])
            if not math.isfinite(foundation) or not row.get('provenance'):raise ValueError('Finite foundation with provenance required')
            provenance=row['provenance']
        height=p[2]-foundation
        if height<=0:raise ValueError('Viaduct pier datum must be below girder')
        # Wide crosshead meets both girders. The whole vertical solid remains
        # an intentionally crude support, with no mechanical design claim.
        transverse=max(pier_width,np.linalg.norm(sections[i,-1]-sections[i,0])*.7)
        rows=[]
        for shift in (-pier_width/2,pier_width/2):
            center=p+t*shift
            rows.append([center-right*transverse/2,center+right*transverse/2])
        v,tri,_=make_deck(np.asarray(rows),np.array([[0,0,1],[0,0,1]]),height);add(v,tri)
        piers.append({'station_m':float(station[i]),'frame_index':int(i),'center_m':p.tolist(),
                      'design_height_m':float(height),'base_z_m':foundation,'base_provenance':provenance})
        next_station=station[i]+interval
    if len(used_foundations)!=len(foundations):raise ValueError('Unused pier foundation override')
    return np.asarray(vertices),np.asarray(triangles,dtype=int),piers


def dae_mesh(vertices, triangles, material, name):
    """New project geometry only; source-span converter is never reserialized."""
    vertices=np.asarray(vertices,dtype=float);triangles=np.asarray(triangles,dtype=int)
    normals=np.cross(vertices[triangles[:,1]]-vertices[triangles[:,0]],
                     vertices[triangles[:,2]]-vertices[triangles[:,0]])
    lens=np.linalg.norm(normals,axis=1)
    if np.any(lens<1e-10):raise ValueError('Degenerate output mesh')
    normals/=lens[:,None]
    def elem(parent,tag,text=None,**attrs):
        e=ET.SubElement(parent,'{'+NS+'}'+tag,{k:str(v) for k,v in attrs.items()})
        if text is not None:e.text=text
        return e
    def floats(values):return ' '.join(format(float(x),'.17g') for x in np.asarray(values).flat)
    root=ET.Element('{'+NS+'}COLLADA',version='1.4.1')
    a=elem(root,'asset');elem(a,'created','2026-11-18T00:00:00Z');elem(a,'modified','2026-11-18T00:00:00Z')
    elem(a,'unit',name='meter',meter='1');elem(a,'up_axis','Z_UP')
    effect=elem(elem(root,'library_effects'),'effect',id=material+'-effect')
    lam=elem(elem(elem(effect,'profile_COMMON'),'technique',sid='common'),'lambert')
    elem(elem(lam,'diffuse'),'color','0.25 0.25 0.25 1')
    mat=elem(elem(root,'library_materials'),'material',id=material+'-material',name=material)
    elem(mat,'instance_effect',url='#'+material+'-effect')
    mesh=elem(elem(elem(root,'library_geometries'),'geometry',id=name+'-mesh',name=name),'mesh')
    def source(sid,data,fields):
        src=elem(mesh,'source',id=sid);elem(src,'float_array',floats(data),id=sid+'-array',count=np.asarray(data).size)
        acc=elem(elem(src,'technique_common'),'accessor',source='#'+sid+'-array',count=len(data),stride=len(fields))
        for field in fields:elem(acc,'param',name=field,type='float')
    source(name+'-positions',vertices,('X','Y','Z'));source(name+'-normals',normals,('X','Y','Z'))
    # UVs are deterministic planar coordinates; solid prototype materials need no external textures.
    source(name+'-uv',vertices[:,:2]/8.0,('S','T'))
    vert=elem(mesh,'vertices',id=name+'-vertices');elem(vert,'input',semantic='POSITION',source='#'+name+'-positions')
    tri=elem(mesh,'triangles',material=material+'-material',count=len(triangles))
    elem(tri,'input',semantic='VERTEX',source='#'+name+'-vertices',offset=0)
    elem(tri,'input',semantic='NORMAL',source='#'+name+'-normals',offset=1)
    elem(tri,'input',semantic='TEXCOORD',source='#'+name+'-uv',offset=2,set=0)
    indices=[]
    for i,face in enumerate(triangles):
        for v in face:indices.extend((int(v),i,int(v)))
    elem(tri,'p',' '.join(map(str,indices)))
    vs=elem(elem(root,'library_visual_scenes'),'visual_scene',id='Scene',name='Scene')
    base=elem(vs,'node',id='base00',name='base00',type='NODE')
    # Native SceneStaticManager rejects the former sole zero-sized detail.
    # This affects project-authored shapes only; accepted source LODs are immutable.
    node=elem(elem(base,'node',id='start01',name='start01',type='NODE'),'node',id=name+'_a300',name=name+'_a300',type='NODE')
    geo=elem(node,'instance_geometry',url='#'+name+'-mesh')
    bind=elem(elem(elem(geo,'bind_material'),'technique_common'),'instance_material',symbol=material+'-material',target='#'+material+'-material')
    elem(bind,'bind_vertex_input',semantic='UVMap',input_semantic='TEXCOORD',input_set=0)
    elem(elem(root,'scene'),'instance_visual_scene',url='#Scene')
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)


def material_definitions():
    mats={}
    for role,color,ground in [('asphalt',[.18,.18,.18,1],'ASPHALT_OLD'),('earth',[.27,.20,.12,1],'DIRT'),('concrete',[.45,.45,.42,1],'CONCRETE')]:
        name='NSJT_P30_'+role.upper()+'_V1'
        mats[name]={'name':name,'class':'Material','mapTo':name,'version':1.5,
                    'Stages':[{'baseColorFactor':color,'roughnessFactor':0.95,'metallicFactor':0}],
                    'groundType':ground,'persistentId':str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p30/material/'+name))}
    return mats


def meshroad_alternative(frames, connection_id, depth=.35):
    nodes=[]
    for f in frames:
        nodes.append(list(map(float,f['position']))+[float(f['width']),float(depth)]+unit(f['normal']).tolist())
    return object_record('p30_'+connection_id+'_meshroad_evaluation','MeshRoad',
        topMaterial='NSJT_P30_ASPHALT_V1',bottomMaterial='NSJT_P30_ASPHALT_V1',
        sideMaterial='NSJT_P30_ASPHALT_V1',textureLength=8,breakAngle=1,
        widthSubdivisions=2,nodes=nodes)


def generate_connection(frames, profile, connection_id):
    """Return files, active scene records and explicit static/native limitations.

    Caller owns collision/protected-source avoidance of the FULL generated
    triangles, package registration, global scene assembly and runtime gating.
    This function does not classify route feasibility from a centerline.
    """
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,63}',connection_id):raise ValueError('Invalid connection identifier')
    sections,points,normals,tangents,lateral=prepare_sections(frames)
    depth=float(profile.get('deck_depth_m',.35))
    if not math.isfinite(depth) or depth<=0:raise ValueError('Invalid deck depth')
    verts,tris,top_count=make_deck(sections,normals,depth)
    mode=profile.get('support_mode','generated_landform')
    if mode=='generated_landform':
        earth_v,earth_t=make_corridor(sections,points,normals,tangents,profile)
        support_role,support_material,piers='earthworks','NSJT_P30_EARTH_V1',[]
    elif mode=='technical_viaduct':
        earth_v,earth_t,piers=make_viaduct(sections,points,normals,tangents,profile)
        support_role,support_material='viaduct_support','NSJT_P30_CONCRETE_V1'
    else:raise ValueError('Unsupported support_mode')
    files={};records=[]
    origin=points[0].copy()
    for role,v,t,material,collision in [('deck',verts,tris,'NSJT_P30_ASPHALT_V1','Visible Mesh Final'),
                                      (support_role,earth_v,earth_t,support_material,'None')]:
        name='p30_'+connection_id+'_'+role
        member=BASE+connection_id+'/'+role+'.dae'
        files[member]=dae_mesh(v-origin,t,material,name)
        records.append(object_record(name,'TSStatic',shapeName='/'+member,position=origin.tolist(),
                       scale=[1,1,1],collisionType=collision,decalType='None',isRenderEnabled=True,
                       canSave=True,useInstanceRenderData=True))
    # One world-owned definition file for every connector, so adding an edge
    # never registers a second copy of the same three material identities.
    files[BASE+'main.materials.json']=json_bytes(material_definitions())
    report={'schema':VERSION,'backend':'explicit-static-triangle-deck','native_status':'Unknown',
        'source_asset_edits':False,'position_origin_m':origin.tolist(),
        'deck_vertices':len(verts),'deck_triangles':len(tris),'top_triangles':top_count,
        'earthwork_vertices':len(earth_v),'earthwork_triangles':len(earth_t),
        'deck_thickness_m':depth,'lateral_breakpoints':lateral.tolist(),
        'first_cross_section_world':sections[0].tolist(),'last_cross_section_world':sections[-1].tolist(),
        'bounds_world':{'min':np.minimum(verts.min(axis=0),earth_v.min(axis=0)).tolist(),
                        'max':np.maximum(verts.max(axis=0),earth_v.max(axis=0)).tolist()},
        'support_mode':mode,
        'support_policy':('Continuous visible design-landform slopes to an explicit design datum' if mode=='generated_landform'
                          else 'Intentional elevated technical deck with visible twin girders and sparse design-datum piers; approach spans leave declared end setbacks without columns')+'; support collision None. Deck is sole generated tire-support surface.',
        'piers':piers,'structural_engineering':'Unknown; support dimensions are prototype design data, not structural certification',
        'corridor_design_base_z_m':float(profile.get('corridor_base_z_m',0.0)),
        'embankment_slope_hv':float(profile.get('embankment_slope_hv',2.0)),
        'elevations':'Generated design data; no claim of measured natural ground or structural engineering',
        'native_unknowns':['DAE native import','material binding','native collision','seam wheel contact','friction equivalence'],
        'meshroad_disposition':'Evaluated, not active: Catmull-Rom and transverse straight slices do not preserve arbitrary crowned seam vertices',
        'files':{p:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)} for p,b in sorted(files.items())}}
    return {'files':files,'scene_records':records,'report':report,
            'meshroad_alternative':meshroad_alternative(frames,connection_id,depth),
            'geometry':{'deck_vertices_world':verts,'deck_triangles':tris,
                        'earth_vertices_world':earth_v,'earth_triangles':earth_t}}
