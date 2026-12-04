"""Offline coupled rural candidate builder. Never stages/launches BeamNG."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
from scipy.ndimage import gaussian_filter1d
from p32_placement import from_v1,point,direction,validate
from p33_alignment import optimize
from p33_vertical import fit
from p33_geometry import world_port,frames,verify_surface,deck_files
from p30_backend import json_bytes

ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def coupled(route,matching,ports,config,length,seed):
    a,b=ports
    ap=from_v1(matching[a['stage_id']],0);bp=from_v1(matching[b['stage_id']],0)
    start=world_port(a,ap)
    headings=[direction(a['local']['outward_tangent_unit'],ap)[:2],[-x for x in direction(b['local']['outward_tangent_unit'],bp)[:2]]]
    # Maximum source seam width plus design lateral clearance enters inner-radius screen.
    half=max(config['profile']['width_m'],a['local']['width_m'],b['local']['width_m'])/2+.5
    xy=optimize(route,start['position_m'][:2],headings,length,seed,minimum_radius=80.,envelope_half_width=half)
    actual=xy['chainage'][-1];ground=np.asarray(route['sample_ground_elevation_m'])
    vc=float(np.clip(np.argmin(gaussian_filter1d(ground,20))/max(1,len(ground)-1),.25,.55))
    ga=a['local']['outward_grade_percent']/100;gb=-b['local']['outward_grade_percent']/100
    contexts=load(ROOT/config['contexts_from'])['contexts'];options=[];chosen=None
    for drop in config['valley_drop_choices_m']:
        for rise in config['destination_climb_choices_m']:
            curve_z,report=fit(actual,start['position_m'][2],drop,rise,vc,ga,gb,contexts)
            options.append(dict(report,drop_design_m=drop,rise_design_m=rise))
            score=(not report['passed'],drop+rise,report['max_abs_grade'])
            if chosen is None or score<chosen[0]:chosen=(score,curve_z,report,drop,rise)
    _,curve_z,vertical,drop,rise=chosen
    dz=float(curve_z(actual)-b['local']['position_m'][2]);bp=from_v1(matching[b['stage_id']],dz)
    predicted=np.asarray(point(b['local']['position_m'],bp));destination=xy['xy'][-1]
    bp['translation_xyz_m'][:2]=(np.asarray(bp['translation_xyz_m'][:2])+destination-predicted[:2]).tolist();validate(bp)
    end=world_port(b,bp)
    road_frames=frames(xy['curve'],xy['t'],xy['chainage'],curve_z,start,end,config['profile'])
    surface,sections=verify_surface(road_frames,start,end,config['profile'],vertical)
    a_ref=a['source_consumer'];b_ref=b['source_consumer']
    junctions=[{'obstacle_id':a['stage_id']+':'+a_ref['scene_member']+':'+str(a_ref['scene_line']),'end':'start'},
               {'obstacle_id':b['stage_id']+':'+b_ref['scene_member']+':'+str(b_ref['scene_line']),'end':'end'}]
    positions=np.array([f['position'] for f in road_frames]);dist=np.array([f['distance_m'] for f in road_frames]);reference=np.interp(dist/actual,np.linspace(0,1,len(ground)),ground)
    return {'schema':'nsjt-p33-coupled-candidate-1','id':route['id']+'_'+str(int(length))+'_'+str(seed),
        'reference_route':route['id'],'target_length_m':length,'xy':xy['report'],'vertical':vertical,
        'vertical_alternatives':options,'chosen_design_relief_m':{'drop':drop,'rise':rise},
        'placements':{a['stage_id']:ap,b['stage_id']:bp},'geographic_yaw_deviation_degrees':0,
        'source_yaw_evidence':'Best-fit proposals only; RMS28.29/31.28m, zero independently named landmarks; not final geographic truth',
        'frames':road_frames,'surface':surface,'junctions':junctions,
        'source_ports':{'start':start,'end':end},'protected_clearance':'Pending actual source verification',
        'planning_geometry_passed':bool(xy['report']['passed'] and vertical['passed'] and surface['passed']),
        'terrain_plan':{'source_DEM_unchanged':True,'generated_design_Z_minus_reference_DEM_m':{'min':float((positions[:,2]-reference).min()),'max':float((positions[:,2]-reference).max())},
                        'reference_curve_positions':'Same normalized itinerary order; generated XY differs; not an earthwork volume survey',
                        'reference_bridge_ways':route['bridge_way_ids'],'reference_tunnel_ways':route['tunnel_way_ids'],
                        'watercourse_clearance':'Unknown: bridge tags are not a complete channel footprint',
                        'actual_terrain_generation':'Gated by full source envelope clearance, not emitted as a hidden support floor'},
        'performance':'Not measured; no native run','runtime_ready':False,'accepted_world_modified':False}


def run(config_path,output,limit=None):
    c=load(config_path)
    if c['schema']!='nsjt-p33-rural-search-1' or c['level']!='not_so_japan_toge' or c['geographic_yaw_deviation_degrees']!=0:raise ValueError('Declared single-world geographic yaw policy required')
    output=Path(output)
    if output.exists():raise ValueError('Fresh P33 output directory required')
    routes=load(ROOT/c['reference_routes'])['routes'];matching={s['stage_id']:s['placement_proposal'] for s in load(ROOT/c['placement_hypotheses'])['stages']}
    port_catalog=load(ROOT/c['source_ports']);by_id={p['id']:p for p in port_catalog['ports']};ports=[by_id[c['source_port']],by_id[c['destination_port']]]
    output.mkdir(parents=True);summaries=[]
    for route in routes:
        for length in c['target_length_bands_m']:
            for seed in c['seeds']:
                if limit is not None and len(summaries)>=limit:break
                record=coupled(route,matching,ports,c,length,seed);folder=output/record['id'];folder.mkdir()
                (folder/'candidate.json').write_bytes(json_bytes(record));(folder/'placements.json').write_bytes(json_bytes(record['placements']))
                materialized=length==min(c['target_length_bands_m']) and seed==c['seeds'][0]
                if materialized:
                    files,v,t,scene,top=deck_files(record['frames'],record['id'],c['profile'])
                    for member,b in files.items():
                        target=folder/Path(member).name;target.write_bytes(b)
                    (folder/'scene_patch.json').write_bytes(json_bytes(scene))
                    # Only new geometry arrays; never copy the accepted canonical library.
                    with (folder/'geometry.npz').open('xb') as f:np.savez_compressed(f,vertices=v,triangles=t)
                summary={'id':record['id'],'route':route['id'],'target_length_m':length,'actual_length_m':record['xy']['length_m'],
                    'xy_passed':record['xy']['passed'],'vertical_passed':record['vertical']['passed'],'surface_passed':record['surface']['passed'],
                    'planning_geometry_passed':record['planning_geometry_passed'],'surface_violations':record['surface']['violations'],
                    'minimum_inner_radius_m':record['xy']['curvature']['minimum_inner_edge_radius_m'],
                    'max_strip_grade':record['surface']['max_all_strip_abs_grade'],'generated_triangles':len(t) if materialized else None,
                    'geometry_sha256':sha(folder/'geometry.npz') if materialized else None,'dae_sha256':sha(folder/'road.dae') if materialized else None,
                    'geometry_materialized':materialized,
                    'native_status':'Unknown','runtime_ready':False}
                summaries.append(summary);print(json.dumps(summary),flush=True)
            if limit is not None and len(summaries)>=limit:break
        if limit is not None and len(summaries)>=limit:break
    manifest={'schema':'nsjt-p33-build-1','inputs':{str(p):sha(p) for p in [config_path,ROOT/c['reference_routes'],ROOT/c['placement_hypotheses'],ROOT/c['source_ports'],ROOT/c['contexts_from']]},
              'candidates':summaries,'runtime_ready':False,'final_artistic_layout_selected':False,
              'mandatory_gate':'Native TerrainBlock yaw/defaults plus complete protected clearance and terrain ownership'}
    (output/'manifest.json').write_bytes(json_bytes(manifest));preview(output,summaries)
    return manifest


def preview(output,summaries):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(14,6))
    for row in summaries:
        if not row['id'].endswith('3301'):continue
        c=load(output/row['id']/'candidate.json');p=np.array([f['position'] for f in c['frames']]);s=np.array([f['distance_m'] for f in c['frames']])
        label=c['reference_route']+' '+str(c['target_length_m']/1000)+'km'
        axes[0].plot(p[:,0],p[:,1],label=label);axes[1].plot(s/1000,p[:,2],label=label)
    axes[0].set_aspect('equal');axes[0].set(xlabel='World east-at-origin X (m)',ylabel='World north-at-origin Y (m)')
    axes[1].set(xlabel='Actual generated chainage (km)',ylabel='Generated gameplay elevation (m)')
    for ax in axes:ax.grid(alpha=.25);ax.legend(fontsize=6)
    fig.suptitle('P3.3 optimized generated roads — source clearance/native gates separate; no final layout')
    fig.tight_layout();fig.savefig(output/'candidate_comparison.png',dpi=145);plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,default=ROOT/'configs/p33_rural.json');p.add_argument('--output',type=Path,required=True);p.add_argument('--limit',type=int)
    a=p.parse_args();r=run(a.config,a.output,a.limit);print(json.dumps({'candidates':len(r['candidates']),'output':str(a.output),'runtime_ready':False}))
