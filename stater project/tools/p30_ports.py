"""P3 source-qualified geometric road ports; source archives are read-only.

AI-derived P1 zones only nominate a search neighborhood. Terminal cross-sections
are recovered from transverse edges of actual collision-bearing source triangles.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import zipfile
import numpy as np
from p1_geometry import parse_dae, apply_transform, scene_transform, load_scene_records
from p1_endpoints import boundary_edges, unit, vertical_hits, cross_section

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'nsjt-road-ports/1'
TRANSFORMS = {'gameproject_akina_day_dry': [0.,0.,0.], 'gameproject_akagi': [4760.9279,0.,0.]}


def rigid_points(points, translation, yaw_degrees=0):
    a=math.radians(yaw_degrees); c,s=math.cos(a),math.sin(a)
    return np.asarray(points) @ np.array([[c,-s,0],[s,c,0],[0,0,1.]]).T + np.asarray(translation)


def geometry_triangles(parsed, record, material_slots=None):
    """All exact instantiated triangles, preserving source object transform."""
    out=[]; refs=[]
    if parsed['errors'] or parsed['unsupported']:
        raise ValueError('unsupported source geometry: '+str(parsed['errors']+parsed['unsupported']))
    for inst in parsed['instances']:
        for pi,p in enumerate(parsed['geometries'][inst['geometry_id']]['primitives']):
            target=inst['material_bindings'].get(p['material'])
            slot=parsed['materials'].get(target,{}).get('name') or (target or '').removesuffix('-material')
            if material_slots is not None and slot not in material_slots: continue
            tri=apply_transform(p['triangles'],scene_transform(record) @ inst['matrix'])
            for ti,t in enumerate(tri):
                out.append(t);refs.append({'geometry_id':inst['geometry_id'],'node_path':inst['node_path'],'primitive_index':pi,'triangle_index':ti,'material_slot':slot})
    return np.asarray(out,float).reshape(-1,3,3),refs


def terminal_chain(triangles, seed, outward_hint, probe):
    """Connected transverse boundary chain; reject branching/closed/ambiguous chains."""
    edges=boundary_edges(triangles)
    hint=unit(np.r_[np.asarray(outward_hint)[:2],0])
    delta=edges[:,1]-edges[:,0]; lengths=np.linalg.norm(delta[:,:2],axis=1)
    transverse=(np.abs(delta[:,:2]@hint[:2])/np.maximum(lengths,1e-12)<.25)
    near=np.linalg.norm(edges.mean(axis=1)-probe,axis=1)<30
    available=edges[transverse & near]
    if not len(available): raise ValueError('no transverse terminal boundary')
    def point_segment_distance(e):
        d=e[1]-e[0];f=np.clip((probe-e[0])@d/(d@d),0,1);return np.linalg.norm(probe-(e[0]+f*d))
    chosen=min(range(len(available)),key=lambda i:point_segment_distance(available[i]))
    if point_segment_distance(available[chosen])>.02: raise ValueError('seed probe does not touch boundary')
    key=lambda p:tuple(np.round(p,4))
    vertices={};adj={}
    for i,e in enumerate(available):
        a,b=map(key,e);vertices.setdefault(a,e[0]);vertices.setdefault(b,e[1]);adj.setdefault(a,[]).append((b,i));adj.setdefault(b,[]).append((a,i))
    connected={key(available[chosen,0])};todo=list(connected)
    while todo:
        v=todo.pop()
        for w,i in adj[v]:
            if w not in connected: connected.add(w);todo.append(w)
    if any(len(adj[k])>2 for k in connected):raise ValueError('ambiguous branched boundary')
    ends=[k for k in connected if len(adj[k])==1]
    if len(ends)!=2:raise ValueError('terminal is not an open chain')
    lateral=np.array([-hint[1],hint[0],0]);start=min(ends,key=lambda k:vertices[k]@lateral)
    chain=[vertices[start]];prev=None;cur=start
    while True:
        nxt=[w for w,i in adj[cur] if w!=prev]
        if not nxt:break
        prev,cur=cur,nxt[0];chain.append(vertices[cur])
    chain=np.array(chain);right,left=chain[0],chain[-1];center=(right+left)/2
    # Surface normal from the actual adjacent triangle faces, not authored normals.
    keys=set(connected);attached=[]
    for i,t in enumerate(triangles):
        if sum(key(p) in keys for p in t)>=2:attached.append(i)
    normals=np.cross(triangles[attached,1]-triangles[attached,0],triangles[attached,2]-triangles[attached,0])
    normals[normals[:,2]<0]*=-1
    normal=unit(normals.sum(axis=0));across=unit(left-right);tangent=unit(np.cross(across,normal))
    if tangent@hint<0:tangent=-tangent
    # Reorthogonalize to cross section to ensure the endpoint road frame is coherent.
    normal=unit(np.cross(tangent,across))
    if normal[2]<0:normal=-normal
    residual=np.abs((chain-center)@normal).max()
    incoming=[]
    for distance in (0.05,1.,5.,10.):
        p=center-distance*tangent;hits=vertical_hits(triangles,p[:2])
        h=min(hits,key=lambda h:abs(h['point'][2]-p[2])) if hits else None
        sec=cross_section(triangles,h['point'],tangent) if h else None
        incoming.append({'distance_inside_m':distance,'supported':bool(h is not None and abs(h['point'][2]-p[2])<.2),'position_m':h['point'].tolist() if h else None,'width_m':sec['horizontal_width_m'] if sec else None})
    fractions=((chain-right)@(left-right))/np.sum((left-right)**2)
    # Exact source support at each boundary breakpoint and 1m into the road.
    # A slightly changed width/heading may put an edge probe outside; retain
    # Unknown rather than snapping it to invented geometry.
    profiles=[]
    for distance in (0.,1.,5.,10.):
        points=[];point_normals=[]
        for vertex in chain:
            expected=vertex-distance*tangent
            hits=vertical_hits(triangles,expected[:2])
            h=min(hits,key=lambda h:abs(h['point'][2]-expected[2])) if hits else None
            points.append(h['point'].tolist() if h and abs(h['point'][2]-expected[2])<.2 else None)
            point_normals.append(h['normal'].tolist() if h and abs(h['point'][2]-expected[2])<.2 else None)
        profiles.append({'distance_inside_m':distance,'same_lateral_breakpoint_positions_m':points,'surface_normals_unit':point_normals,'unknown_means':'Direct inward XY probe falls outside selected source surface; no extrapolation performed'})
    return {'position_m':center.tolist(),'right_edge_m':right.tolist(),'left_edge_m':left.tolist(),'edge_polyline_m':chain.tolist(),'edge_lateral_fractions':fractions.tolist(),'outward_tangent_unit':tangent.tolist(),'surface_normal_unit':normal.tolist(),'width_m':float(np.linalg.norm(left-right)),'horizontal_width_m':float(np.linalg.norm((left-right)[:2])),'bank_degrees':math.degrees(math.atan2(left[2]-right[2],np.linalg.norm((left-right)[:2]))),'outward_grade_percent':float(100*tangent[2]/np.linalg.norm(tangent[:2])),'boundary_plane_residual_m':float(residual),'boundary_triangle_indices':attached,'incoming_surface_samples':incoming,'incoming_cross_sections':profiles}


def triangle_aabb_intersects(triangle, lo, hi):
    """Separating-axis triangle/AABB overlap, including edge cross axes."""
    c=(np.asarray(lo)+hi)/2;half=(np.asarray(hi)-lo)/2;t=np.asarray(triangle)-c
    edges=np.roll(t,-1,axis=0)-t
    axes=list(np.eye(3))+[np.cross(edges[0],edges[1])]+[np.cross(e,a) for e in edges for a in np.eye(3)]
    for axis in axes:
        if np.linalg.norm(axis)<1e-12:continue
        proj=t@axis;r=half@np.abs(axis)
        if proj.min()>r+1e-8 or proj.max()<-r-1e-8:return False
    return True


def obstacle_check(archive, assets, records, port, road_member, cache):
    center=np.array(port['position_m']);t=unit(port['outward_tangent_unit']);n=unit(port['surface_normal_unit']);l=unit(np.cross(n,t));basis=np.array([t,l,n]).T
    # A conservative volume for extending the FULL road deck plus 0.5m each side.
    lo=np.array([.05,-port['width_m']/2-.5,.15]);hi=np.array([30.,port['width_m']/2+.5,3.])
    corners=np.array([[x,y,z] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])])@basis.T+center
    worldlo=corners.min(axis=0);worldhi=corners.max(axis=0)
    recmap={(r['_member'],r['_line']):r for r in records};tested=set();collisions=[];unknown=[]
    for asset in assets:
        for inst in asset['scene_instances']:
            key=(inst['scene']['member'],inst['scene']['line']);record=recmap[key]
            if record.get('collisionType')=='None' or key in tested:continue
            b=inst['world_bounds']
            if b is None or np.any(np.array(b['max_xyz'])<worldlo) or np.any(np.array(b['min_xyz'])>worldhi):continue
            tested.add(key);member=asset['member']
            try:
                parsed=cache.setdefault(member,parse_dae(archive.read(member)))
                triangles,refs=geometry_triangles(parsed,record)
            except ValueError as e:
                unknown.append({'source_member':member,'source_scene':list(key),'reason':str(e)});continue
            local=(triangles-center)@basis
            broad=np.all(local.max(axis=1)>=lo,axis=1)&np.all(local.min(axis=1)<=hi,axis=1)
            hits=[int(i) for i in np.flatnonzero(broad) if triangle_aabb_intersects(local[i],lo,hi)]
            if hits:
                collisions.append({'source_member':member,'source_scene':list(key),'collisionType':record.get('collisionType','<omitted>'),'intersecting_triangle_count':len(hits),'triangle_references':[refs[i] for i in hits[:12]],'bounds_in_approach_frame':{'min':local[hits].min(axis=(0,1)).tolist(),'max':local[hits].max(axis=(0,1)).tolist()}})
    return {'status':'Blocked by source collision candidate' if collisions else ('Unknown' if unknown else 'No TSStatic triangles found in tested corridor'),'corridor_frame':'outward/left/up relative to source surface','corridor_bounds_m':{'min':lo.tolist(),'max':hi.tolist()},'tsstatic_instances_tested':len(tested),'intersections':collisions,'unsupported':unknown,'limitations':['Forest instances and terrain not included in this bounded terminal triangle check','Native collision LOD selection and tire contact remain unverified','No-hit is bounded to 30m outward and does not certify complete route clearance']}


def build_catalog(root=ROOT):
    seeds=json.loads((root/'reports/p1/endpoint_candidates.json').read_text())
    retained=json.loads((root/'reports/p1/pilot_geometry_catalog.json').read_text())
    catalog={'schema_version':VERSION,'method':'Actual source triangle transverse boundary chain; P1 AI-associated seed is search hint only','ports':[],'stages':[],'native_verified':False}
    for stage in seeds['stages']:
        sid=stage['stage_id'];short='akina' if 'akina' in sid else 'akagi';translation=TRANSFORMS[sid]
        meta=next(s for s in retained['stages'] if s['stage_id']==sid)
        archive_path=root.parent/'Initial D The Arcade Map Ports'/meta['source_archive']
        digest=hashlib.sha256(archive_path.read_bytes()).hexdigest()
        if digest!=meta['source_sha256']:raise ValueError('source hash mismatch')
        scene_path=root/('build/p24r_akina/release03/manifests/scene.json' if short=='akina' else 'build/p25_combined/release03/manifests/akagi_scene.json')
        scene=json.loads(scene_path.read_text());mapping={(o['source_member'],o['source_line']):o for o in scene['objects']}
        for entry in mapping.values():
            if 'generated' not in entry and not entry.get('omitted'):
                lines=(root/'build/p25_combined/release03/engineering_tree'/entry['output_file']).read_text().splitlines()
                entry['generated']=json.loads(lines[entry['output_line']-1])
        with zipfile.ZipFile(archive_path) as archive:
            records=load_scene_records(archive);recmap={(r['_member'],r['_line']):r for r in records};cache={}
            for endpoint in stage['endpoints']:
                origin=endpoint['support_origin'];key=(origin['scene']['member'],origin['scene']['line']);record=recmap[key];member=origin['asset_member']
                parsed=cache.setdefault(member,parse_dae(archive.read(member)))
                slots=sorted({p['material_slot'] for a in meta['assets'] if a['member']==member for p in a['primitives'] if p['primary_road_material']})
                triangles,refs=geometry_triangles(parsed,record,set(slots))
                port=terminal_chain(triangles,np.array(endpoint['position_m']),endpoint['outward_tangent_unit'],np.array(endpoint['geometric_boundary_probe']['position_m']))
                obstacle=obstacle_check(archive,meta['assets'],records,port,member,cache)
                local=dict(port);world=dict(port)
                for k in ('position_m','right_edge_m','left_edge_m','edge_polyline_m'):
                    world[k]=rigid_points(port[k],translation).tolist()
                world.pop('incoming_surface_samples');local_observations=local['incoming_surface_samples']
                world['incoming_cross_sections']=json.loads(json.dumps(local['incoming_cross_sections']))
                for section in world['incoming_cross_sections']:
                    section['same_lateral_breakpoint_positions_m']=[rigid_points(v,translation).tolist() if v else None for v in section['same_lateral_breakpoint_positions_m']]
                item={'id':f'nsjt.port.{short}.{endpoint["candidate_zone"]}.v1','stage_id':short,'source_stage_id':sid,'terminal_zone':endpoint['candidate_zone'],'source_sha256':digest,'source_consumer':{'scene_member':key[0],'scene_line':key[1],'shape_member':member,'shape_sha256':hashlib.sha256(archive.read(member)).hexdigest(),'collisionType':record.get('collisionType','<omitted>'),'canonical_name':mapping[key]['generated_name'],'canonical_shape':mapping[key]['generated']['shapeName'],'material_slots':slots},'local':local,'world':world,'transform':{'translation_m':translation,'yaw_degrees':0,'scale':1},'obstacle_evidence':obstacle,'qualification':{'geometry':'Verified by actual source triangles','static_attachable':bool(port['boundary_plane_residual_m']<.001 and all(x['supported'] for x in local_observations) and not obstacle['intersections'] and not obstacle['unsupported']),'external_clearance':'Unknown pending forest/terrain and complete route checks','native_contact':'Unknown','source_intervention_authorized':False},'boundary_triangle_evidence':[refs[i] for i in port['boundary_triangle_indices']]}
                center_hits=vertical_hits(triangles,np.asarray(port['position_m'])[:2])
                center_hit=min(center_hits,key=lambda h:abs(h['point'][2]-port['position_m'][2])) if center_hits else None
                item['local']['surface_center_m']=center_hit['point'].tolist() if center_hit else None
                item['world']['surface_center_m']=rigid_points(center_hit['point'],translation).tolist() if center_hit else None
                item['position_definition']='Midpoint of the two outer boundary vertices; crowned surface at the same XY is separately surface_center_m'
                catalog['ports'].append(item)
                item['qualification']['static_attachable']=bool(all(x['supported'] for x in local_observations) and not obstacle['intersections'] and not obstacle['unsupported'])
                item['qualification']['single_planar_cross_section_within_1mm']=bool(port['boundary_plane_residual_m']<.001)
                item['qualification']['required_backend']='Exact source-edge polyline transition mesh; MeshRoad alone fails 1mm plane fit' if port['boundary_plane_residual_m']>=.001 else 'Source-edge matching transition; native backend/contact not yet verified'
                print(item['id'],item['world']['position_m'],item['world']['width_m'],obstacle['status'],flush=True)
        if hashlib.sha256(archive_path.read_bytes()).hexdigest()!=digest:raise ValueError('source hash changed')
        catalog['stages'].append({'id':short,'source_stage_id':sid,'source_sha256':digest,'world_transform':{'translation_m':translation,'yaw_degrees':0,'scale':1},'source_hash_after':digest})
    return catalog


def save_catalog(path,result):
    path=Path(path)
    if path.exists():
        if json.loads(path.read_text())!=result:raise ValueError('Preserve differing port evidence; choose a fresh output')
        return  # Exact semantic repeat retains the existing bytes/timestamp.
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=ROOT/'reports/p30_ports01/catalog.json');args=ap.parse_args()
    result=build_catalog();save_catalog(args.output,result)
if __name__=='__main__':main()
