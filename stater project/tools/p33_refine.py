"""Incremental source-lattice repair: retain XY/Z search; emit new roads only."""
from pathlib import Path
import argparse,copy,json
import numpy as np
from p33_pipeline import ROOT,load,sha,preview
from p33_geometry import source_lattice,verify_surface,deck_files
from p33_verify import topology,float32_stress
from p30_backend import json_bytes

SELECTED=['haruna_akagi_1_5000_3301','haruna_akagi_2_5000_3301','haruna_akagi_3_7500_3301']


def run(parent,output):
    parent=Path(parent);output=Path(output);config=ROOT/'configs/p33_rural.json';cfg=load(config)
    if output.exists():raise ValueError('Fresh version required')
    original=load(parent/'manifest.json');summaries=[];output.mkdir(parents=True)
    inputs={**original['inputs'],str(parent/'manifest.json'):sha(parent/'manifest.json')}
    for name in SELECTED:
        source=parent/name/'candidate.json';inputs[str(source)]=sha(source);c=load(source)
        c['frames']=source_lattice(c['frames'])
        c['incremental_derivation']={'parent':str(source),'sha256':sha(source),
            'change':'Resample generated cross sections onto exact source-only fraction union; no optimizer rerun',
            'source_vertices_removed':0,'XY_or_Z_alignment_changed':False}
        c['surface'],_=verify_surface(c['frames'],c['source_ports']['start'],c['source_ports']['end'],cfg['profile'],c['vertical'])
        c['planning_geometry_passed']=bool(c['xy']['passed'] and c['vertical']['passed'] and c['surface']['passed'])
        files,v,t,scene,top=deck_files(c['frames'],name,cfg['profile'])
        mesh=topology(v,t);stress=float32_stress(v,t,c['frames'][0]['position'])
        if not stress['passed']:raise ValueError('Generated lattice still collapses under float32 stress')
        folder=output/name;folder.mkdir()
        (folder/'candidate.json').write_bytes(json_bytes(c));(folder/'placements.json').write_bytes(json_bytes(c['placements']))
        (folder/'scene_patch.json').write_bytes(json_bytes(scene))
        for member,b in files.items():(folder/Path(member).name).write_bytes(b)
        with (folder/'geometry.npz').open('xb') as f:np.savez_compressed(f,vertices=v,triangles=t)
        (folder/'conditioning.json').write_bytes(json_bytes({'topology':mesh,'stress':stress,'native_collision':'Unknown'}))
        row={'id':name,'route':c['reference_route'],'target_length_m':c['target_length_m'],'actual_length_m':c['xy']['length_m'],
             'xy_passed':c['xy']['passed'],'vertical_passed':c['vertical']['passed'],'surface_passed':c['surface']['passed'],
             'planning_geometry_passed':c['planning_geometry_passed'],'surface_violations':c['surface']['violations'],
             'minimum_inner_radius_m':c['xy']['curvature']['minimum_inner_edge_radius_m'],
             'max_strip_grade':c['surface']['max_all_strip_abs_grade'],'generated_triangles':len(t),
             'geometry_materialized':True,'geometry_sha256':sha(folder/'geometry.npz'),'dae_sha256':sha(folder/'road.dae'),
             'native_status':'Unknown','runtime_ready':False}
        summaries.append(row)
    m={'schema':'nsjt-p33-build-1','inputs':inputs,'candidates':summaries,'runtime_ready':False,
       'final_artistic_layout_selected':False,'mandatory_gate':'Source clearance, generated terrain, native yaw/default contracts remain separate',
       'parent_search_preserved':str(parent),'search_candidates_recomputed':0}
    (output/'manifest.json').write_bytes(json_bytes(m));preview(output,summaries)
    return m


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--parent',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.parent,a.output)['candidates']))
