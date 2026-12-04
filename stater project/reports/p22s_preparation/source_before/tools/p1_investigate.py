"""Reproducible local pilot geometry investigation, never a level builder.

All DAE members are parsed in memory. Only derived metadata and restricted
local diagnostic plots are written. Original geometry, archives and game data
are never modified. Requires the already installed numpy/matplotlib packages.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import re
from pathlib import Path
import zipfile
import numpy as np

from p1_geometry import parse_dae, apply_transform, scene_transform, load_scene_records
from p1_endpoints import measure_candidate, validate_candidate, vertical_hits
from p1_context import summarize_forests, inspect_terrain

PILOTS=('gameproject_akina_day_dry','gameproject_akagi')


def bounds(points):
    points=np.asarray(points,float).reshape(-1,3)
    if not len(points):return None
    return {'min_xyz':points.min(axis=0).tolist(),'max_xyz':points.max(axis=0).tolist()}


def union_bounds(records):
    records=[b for b in records if b is not None]
    return bounds([v for b in records for v in (b['min_xyz'],b['max_xyz'])])


def deduplicate_surface(triangles, origins):
    """Weld only for analysis, never change source geometry or its instances."""
    if not triangles:return np.empty((0,3,3)),[],0
    tri=np.asarray(triangles,float)
    rounded=np.round(tri,5)
    # Sort triangle vertices to find identical triangles regardless of winding.
    keys=np.array([sorted(map(tuple,t)) for t in rounded]).reshape(-1,9)
    _,first=np.unique(keys,axis=0,return_index=True)
    first=np.sort(first)
    return tri[first],[origins[i] for i in first],len(tri)-len(first)


def ref(record):
    return {'member':record['_member'],'line':record['_line'],'name':record.get('name'),
            'persistentId':record.get('persistentId')}


def analyze_stage(directory,stage,output,previews=True):
    archive=directory/(stage+'.zip')
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    with zipfile.ZipFile(archive,'r') as z:
        names={n.lower():n for n in z.namelist() if not n.endswith('/')}
        records=load_scene_records(z)
        statics=[r for r in records if r.get('class')=='TSStatic']
        by_shape=defaultdict(list)
        unresolved=[]
        for r in statics:
            key=r.get('shapeName','').replace('\\','/').lstrip('/').lower()
            if key in names:by_shape[names[key]].append(r)
            else:unresolved.append({'scene':ref(r),'shapeName':r.get('shapeName')})
        material_definitions={}
        for n in z.namelist():
            if n.endswith('.materials.json'):
                for key,value in json.loads(z.read(n)).items():
                    if isinstance(value,dict) and str(value.get('class','')).lower()=='material':
                        material_definitions.setdefault(value.get('mapTo',key),[]).append((n,value))
        mesh_records=[]; problems=[]
        road_tri=[]; road_origins=[]; all_collisions=[]; collision_origins=[]
        semantic_extra_tri=[]; semantic_extra_origins=[]
        static_bounds=[]; core_bounds=[]; context_bounds=[]
        exact_triangles=0;line_segments=0;untriangulated_polygons=0
        road_family_bounds=[]; road_family_triangles=0; headers=Counter(); primitive_kinds=Counter()
        for i,member in enumerate(sorted(n for n in names.values() if n.endswith('.dae'))):
            parsed=parse_dae(z.read(member))
            headers[(parsed['unit_meter'],parsed['up_axis'])]+=1
            if parsed['errors'] or parsed['unsupported']:
                problems.append({'member':member,'errors':parsed['errors'],'unsupported':parsed['unsupported']})
            mesh={'asset_id':digest+':'+member,'member':member,'unit_meter':parsed['unit_meter'],'up_axis':parsed['up_axis'],
                  'geometry_count':len(parsed['geometries']),'node_count':len(parsed['nodes']),
                  'instance_geometry_count':len(parsed['instances']),'primitives':[],
                  'nonidentity_node_matrices':[{'path':n['path'],'matrix':n['matrix'].tolist()} for n in parsed['nodes'] if not np.allclose(n['matrix'],np.eye(4))],
                  'local_instantiated_bounds':None,'scene_instances':[]}
            local_bounds=[]
            for di in parsed['instances']:
                geom=parsed['geometries'].get(di['geometry_id'])
                if geom is None:continue
                for pi,primitive in enumerate(geom['primitives']):
                    primitive_kinds[primitive['kind']]+=1
                    tri=primitive['triangles']
                    exact_triangles+=len(tri)
                    line_segments+=len(primitive['lines'])
                    untriangulated_polygons+=len(primitive['untriangulated_polygons'])
                    points=primitive['referenced_positions']
                    if not points.size:continue
                    local_points=apply_transform(points,di['matrix'])
                    local=apply_transform(tri,di['matrix'])
                    local_bounds.append(bounds(local_points))
                    target=di['material_bindings'].get(primitive['material'])
                    material=parsed['materials'].get(target,{})
                    slot=material.get('name') or (target or primitive['material'] or '').removesuffix('-material')
                    material_refs=material_definitions.get(slot,[])
                    groundtypes=sorted(set(str(v.get('groundType')) for _,v in material_refs if v.get('groundType')))
                    primary=bool(re.match(r'^mi_(akina|akagi)_dry_road_\d+$',slot,re.I))
                    asphalt=any('asphalt' in g.lower() for g in groundtypes)
                    dedicated=any('colmesh' in n.lower() for n in di['node_path'])
                    mesh['primitives'].append({'geometry_id':di['geometry_id'],'node_path':di['node_path'],
                        'primitive_index':pi,'kind':primitive['kind'],'triangle_count':len(tri),
                        'line_count':len(primitive['lines']),'untriangulated_polygon_count':len(primitive['untriangulated_polygons']),
                        'referenced_vertex_count':len(points),'material_symbol':primitive['material'],
                        'material_target_id':target,'material_slot':slot,'groundType':groundtypes,
                        'primary_road_material':primary,'colmesh_node':dedicated,
                        'bounds_after_dae_node_transform':bounds(local_points)})
                    for sr in by_shape.get(member,[]):
                        matrix=scene_transform(sr)
                        world=apply_transform(local,matrix)
                        b=bounds(apply_transform(local_points,matrix));static_bounds.append(b)
                        if '/art/gameproject/' in member:core_bounds.append(b)
                        if '/art/gameproject/' in member and not any(t in member.lower() for t in ('skybox','distantview')):
                            context_bounds.append(b)
                        sr_ref=ref(sr)
                        origin={'asset_member':member,'scene':sr_ref,'node_path':di['node_path'],
                                'geometry_id':di['geometry_id'],'primitive_index':pi,
                                'material_slot':slot,'collisionType':sr.get('collisionType','<omitted>'),
                                'isRenderEnabled':sr.get('isRenderEnabled','<omitted>')}
                        mesh['scene_instances'].append({'scene':sr_ref,'transform':matrix.tolist(),
                            'raw_position':sr.get('position'),'raw_rotationMatrix':sr.get('rotationMatrix'),
                            'raw_scale':sr.get('scale'),'collisionType':sr.get('collisionType','<omitted>'),
                            'isRenderEnabled':sr.get('isRenderEnabled','<omitted>'),'world_bounds':b,
                            'geometry_id':di['geometry_id'],'node_path':di['node_path'],'primitive_index':pi})
                        if '_road_' in member and len(tri):
                            road_family_bounds.append(b);road_family_triangles+=len(tri)
                        if not len(tri):continue
                        if dedicated:
                            all_collisions.extend(world)
                            collision_origins.extend([dict(origin,triangle_index=j) for j in range(len(tri))])
                        if primary or asphalt:
                            # Only nonvertical semantic road/asphalt faces support a surface sample.
                            normals=np.cross(world[:,1]-world[:,0],world[:,2]-world[:,0])
                            lengths=np.linalg.norm(normals,axis=1)
                            mask=np.divide(np.abs(normals[:,2]),lengths,out=np.zeros_like(lengths),where=lengths>1e-12)>.3
                            for j in np.flatnonzero(mask):
                                o=dict(origin,triangle_index=int(j))
                                if primary:road_tri.append(world[j]);road_origins.append(o)
                                else:semantic_extra_tri.append(world[j]);semantic_extra_origins.append(o)
            mesh['local_instantiated_bounds']=union_bounds(local_bounds)
            mesh_records.append(mesh)
            if (i+1)%100==0:print(stage,'parsed',i+1,'DAE',flush=True)
        roads,origins,duplicates=deduplicate_surface(road_tri,road_origins)
        extra,extra_origins,extra_duplicates=deduplicate_surface(semantic_extra_tri,semantic_extra_origins)
        collision=np.asarray(all_collisions,float).reshape(-1,3,3)
        ai_roads=[r for r in records if r.get('class')=='DecalRoad' and '/airoads/' in r['_member'].lower()]
        candidates=[]
        for ai in ai_roads:
            for end in ('start','end'):
                c=measure_candidate(roads,ai.get('nodes',[]),end)
                c.update(endpoint_id=stage+':ai-'+end,frame_id=stage+':source-scene-metres-zup',ai_scene=ref(ai))
                c['validation']['static_candidate_checks_passed']=validate_candidate(c,roads)
                if c.get('position_m') is not None:
                    c['support_origin']=origins[c['support_triangle_index']]
                    c['cross_section_origins']=[origins[j] for j in c['cross_section_triangle_indices']]
                    hits=vertical_hits(collision,np.asarray(c['position_m'])[:2])
                    c['dedicated_collision_hits']=[{'height_m':float(h['point'][2]),
                        'vertical_delta_m':float(h['point'][2]-c['position_m'][2]),
                        'origin':collision_origins[h['triangle_index']]} for h in hits]
                    extra_hits=vertical_hits(extra,np.asarray(c['position_m'])[:2])
                    c['additional_asphalt_material_hit_count']=len(extra_hits)
                candidates.append(c)
        transforms=[]
        for r in statics:
            m=scene_transform(r);rmat=np.asarray(r.get('rotationMatrix',np.eye(3).ravel())).reshape(3,3)
            transforms.append({'scene':ref(r),'matrix':m.tolist(),'raw_position':r.get('position'),
                'raw_rotationMatrix':r.get('rotationMatrix'),'raw_scale':r.get('scale'),
                'rotation_determinant':float(np.linalg.det(rmat)),
                'rotation_orthogonality_error':float(np.max(np.abs(rmat.T@rmat-np.eye(3))))})
        forest_summary=summarize_forests(z,mesh_records)
        terrain_summary=inspect_terrain(z,records)
        stage_record={'stage_id':stage,'status':'Observed','source_archive':archive.name,'source_sha256':digest,
            'rights':{'intended_use':'private local technical experimentation','permissions':'Unknown','handling':'restricted-local-only'},
            'coordinate_frame':{'frame_id':stage+':source-scene-metres-zup','unit':'metre','up_axis':'+Z',
                'handedness':'right-handed analysis convention per COLLADA; installed import unverified',
                'north_reference':None,'forward_axis':'route varies; no single global road heading',
                'composition':'p_scene = T_scene @ R_scene @ S_scene @ M_DAE_parent @ M_DAE_local @ p_mesh; column vectors; matrices serialized row by row',
                'scene_parent_policy':'SimGroup organizational; no recursive parent transforms applied; no pilot SimGroup has transform fields',
                'omitted_transform_fields':'analysis assumes position=0, rotation=I, scale=1; road/collision geometry overlap and primary BeamNG docs support convention; installed default behavior unverified',
                'dae_unit_axis_counts':[{'unit_meter':k[0],'up_axis':k[1],'count':v} for k,v in sorted(headers.items())],
                'engine_verified':False},
            'coverage':{'dae_members_parsed':len(mesh_records),'scene_records':len(records),'tsstatic_records':len(statics),
                'resolved_tsstatic_shape_members':len(by_shape),'unresolved_tsstatic_shapes':unresolved,
                'parse_or_unsupported_problems':problems,'primitive_kind_counts':dict(primitive_kinds),
                'exact_instantiated_dae_triangle_count_before_scene_repetition':exact_triangles,
                'line_segments_before_scene_repetition':line_segments,
                'untriangulated_polygons_before_scene_repetition':untriangulated_polygons,
                'scope':'Full arrays/indexes/nodes of all DAE members and TSStatic transforms; separate conservative forest bounds and documented terrain-array summary; no installed engine verification'},
            'bounds':{'all_instantiated_static_geometry_including_effects':union_bounds(static_bounds),
                'core_gameproject_static_geometry':union_bounds(core_bounds),
                'gameproject_statics_excluding_skybox_and_distantview':union_bounds(context_bounds),
                'nominal_road_filename_family':union_bounds(road_family_bounds),
                'primary_semantic_road_surface':bounds(roads),'dedicated_colmesh':bounds(collision),
                'extra_asphalt_semantic_surface':bounds(extra)},
            'road_surface_analysis':{'selection':'instantiated Material slots ^MI_(akina|akagi)_dry_road_[0-9]+$, nonvertical faces abs(normal.z)/norm > .3; no physics assertion',
                'triangle_count_after_analysis_deduplication':len(roads),'analysis_duplicate_triangles':duplicates,
                'nominal_road_filename_family_triangle_count':road_family_triangles,
                'extra_asphalt_triangles':len(extra),'extra_analysis_duplicate_triangles':extra_duplicates,
                'dedicated_colmesh_triangles':len(collision),
                'ai_roads':[{'scene':ref(r),'node_count':len(r.get('nodes',[])),
                    'first_node':r['nodes'][0],'last_node':r['nodes'][-1],
                    'route_polyline_length_m':float(np.linalg.norm(np.diff(np.asarray(r['nodes'])[:,:3],axis=0),axis=1).sum())} for r in ai_roads],
                'collision_relationship':'Primary road instances explicitly Visible Mesh Final; separate colmesh instances omit collisionType. Unequal bounds show separate mesh is not a complete road duplicate; runtime coverage unknown.'},
            'endpoints':candidates,'assets':mesh_records,'scene_transforms':transforms,
            'forest_transform_assessment':forest_summary,'terrain_array_assessment':terrain_summary,
            'rigid_placement_assessment':{'status':'Proposed','scale':1,'allowed_candidate_motion':'translation plus yaw about +Z; pitch/roll would change road grade/banking relative to gravity',
                'must_transform_together':['all road/collision/static/forest instances','AI node world positions','spawns/checkpoints/triggers','terrain/effects where intended'],
                'unknowns':['Runtime cross-level asset loading','Material and object namespace isolation','Render-disabled fields','Terrain/background/controller placement behavior']} }
        if previews:plot_stage(stage_record,roads,collision,ai_roads,output)
        print(stage,'complete:',len(mesh_records),'DAE,',len(roads),'selected road triangles, candidates',len(candidates),flush=True)
        return stage_record


def plot_stage(stage,roads,collision,ai_roads,output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    target=output/'previews';target.mkdir(parents=True,exist_ok=True)
    fig,axes=plt.subplots(1,2,figsize=(14,7),layout='constrained')
    ax=axes[0]
    ax.add_collection(PolyCollection(roads[:,:,:2],facecolors='#576a73',edgecolors='none',alpha=.8))
    if len(collision):
        # Outline only a deterministic stride for visual legibility; geometry measurements use all faces.
        ax.add_collection(PolyCollection(collision[::max(1,len(collision)//2000),:,:2],facecolors='none',edgecolors='#b38a4c',linewidths=.1,alpha=.4))
    for r in ai_roads:
        nodes=np.asarray(r['nodes']);ax.plot(nodes[:,0],nodes[:,1],color='#2baaa1',lw=.8,label='AI support polyline')
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(nodes[:,:3],axis=0),axis=1))]
        axes[1].plot(s,nodes[:,2],color='#2baaa1',label='AI elevation (support only)')
    for c in stage['endpoints']:
        if c.get('position_m') is None:continue
        p=np.asarray(c['position_m']);t=np.asarray(c['outward_tangent_unit'])
        ax.scatter(*p[:2],s=28,color='#dc573d',zorder=5)
        ax.annotate(c['candidate_zone'],p[:2],xytext=(6,6),textcoords='offset points',fontsize=9)
        ax.arrow(*p[:2],*(t[:2]*100),width=4,head_width=25,color='#dc573d',length_includes_head=True)
    b=stage['bounds']['primary_semantic_road_surface']
    ax.set_xlim(b['min_xyz'][0]-100,b['max_xyz'][0]+100);ax.set_ylim(b['min_xyz'][1]-100,b['max_xyz'][1]+100)
    ax.set_aspect('equal');ax.set(xlabel='Source scene X (m)',ylabel='Source scene Y (m)',title='Road surface / sparse collision outline / candidates')
    axes[1].set(xlabel='AI polyline distance (m)',ylabel='AI source Z (m)',title='Support route elevation — not measured road profile')
    for a in axes:a.grid(alpha=.15)
    fig.suptitle(stage['stage_id']+' — STATIC INSPECTION; no game verification',fontsize=12)
    fig.savefig(target/(stage['stage_id']+'.png'),dpi=160);plt.close(fig)
    fig,axs=plt.subplots(1,max(1,len(stage['endpoints'])),figsize=(12,5),squeeze=False,layout='constrained')
    for ax,c in zip(axs[0],stage['endpoints']):
        if c.get('position_m') is None:continue
        p=np.asarray(c['position_m']);near=np.linalg.norm(roads.mean(axis=1)[:,:2]-p[:2],axis=1)<55
        ax.add_collection(PolyCollection(roads[near,:,:2],facecolors='#647a84',edgecolors='#34434a',linewidths=.2))
        l,r=np.asarray(c['left_edge_m']),np.asarray(c['right_edge_m'])
        ax.plot([l[0],r[0]],[l[1],r[1]],color='#f2b94c',lw=2,label='Measured mesh span')
        t=np.asarray(c['outward_tangent_unit']);ax.arrow(*p[:2],*(t[:2]*15),width=.25,head_width=2,color='#dc573d')
        ax.scatter(*p[:2],color='#dc573d',s=20)
        ax.set(xlim=(p[0]-30,p[0]+30),ylim=(p[1]-30,p[1]+30),xlabel='Source X (m)',ylabel='Source Y (m)',title=c['candidate_zone']+' terminal zone; clearance unknown')
        ax.set_aspect('equal');ax.grid(alpha=.15)
    fig.suptitle('Geometry-supported samples; not approved external boundaries')
    fig.savefig(target/(stage['stage_id']+'_endpoints.png'),dpi=160);plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path)
    p.add_argument('--output',type=Path,default=Path('reports/p1'));p.add_argument('--no-previews',action='store_true')
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    report={'schema_version':'p1-pilot-1','status':'Observed','in_game_verified':False,
            'analysis_settings':{'surface_normal_z_min':.3,'surface_dedup_decimals':5,
                'boundary_weld_decimals':4,'cross_section_merge_m':.03,'cross_section_height_merge_m':.05,
                'geometry_tangent_radius_m':30,'ai_seed_height_search_limit_m':20,
                'note':'Numerical/search settings, not calibrated survey errors or physics tolerances'},
            'stages':[analyze_stage(args.directory,s,args.output,not args.no_previews) for s in PILOTS]}
    (args.output/'pilot_geometry_catalog.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    endpoint_report={'schema_version':'p1-endpoints-1','status':'Observed','in_game_verified':False,
        'stages':[{'stage_id':s['stage_id'],'source_sha256':s['source_sha256'],
            'coordinate_frame':s['coordinate_frame'],'endpoints':s['endpoints']} for s in report['stages']]}
    (args.output/'endpoint_candidates.json').write_text(json.dumps(endpoint_report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    summary={**report,'stages':[{k:v for k,v in s.items() if k not in ('assets','scene_transforms')} for s in report['stages']]}
    (args.output/'pilot_stage_summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    # A known warped satview polygon has exact source bounds but unknown engine
    # tessellation. This is a recorded limitation, not a road parser failure.
    critical=[]
    for stage in report['stages']:
        for problem in stage['coverage']['parse_or_unsupported_problems']:
            if problem['errors'] or any(u['kind']!='ambiguous polygon tessellation' for u in problem['unsupported']):
                critical.append(problem)
        critical.extend(stage['coverage']['unresolved_tsstatic_shapes'])
        critical.extend(stage['forest_transform_assessment']['problems'])
    return 1 if critical else 0


if __name__=='__main__':raise SystemExit(main())
