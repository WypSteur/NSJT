"""Reproducible offline alignment search and diagnostic plots.

Geometry qualification is only a first filter. Source clearance and independent
review remain separate hard gates before p30_build can produce a runtime ZIP.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from p30_contracts import fingerprint
from p30_planner import alternatives
from p30_verification import surface_gate
from p30_backend import json_bytes

ROOT=Path(__file__).resolve().parents[1]

def stage_definitions(catalog):
    result=[]
    for stage in catalog['stages']:
        short=stage['id']
        result.append({'schema':'nsjt-stage-definition-1','stage_id':short,
            'source_identity':{'source_stage_id':stage['source_stage_id'],'sha256':stage['source_sha256']},
            'coordinate_frame':{'axis':'Source meters Z-up, full COLLADA and scene transforms retained','scale':1},
            'world_transform':stage['world_transform'],
            'protected_geometry':{'catalog':'reports/p1/pilot_geometry_catalog.json','stage':stage['source_stage_id'],
                'collision_and_scenery_policy':'All original active geometry and forests; only approved eight distant shells excluded'},
            'road_graph':{'surface_catalog':'reports/p1/pilot_geometry_catalog.json','navigation_support':'AI nodes are supporting evidence only'},
            'ports':[p['id'] for p in catalog['ports'] if p['stage_id']==short],
            'spawn_route_metadata':{'scene_manifest':'build/p25r_background/release01/manifest.json','source_qualified':True},
            'native_source_stage_acceptance':'Accepted bounded P2.4R/P2.5; connector junction native acceptance Unknown'})
    return result

def preview(path,candidates,ports):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(13,9),layout='constrained')
    for c in candidates[:7]:
        xyz=np.array([f['position'] for f in c['frames']]);s=np.array([f['distance_m'] for f in c['frames']])
        label=c['label']+' t='+str(c['tension'])
        axes[0,0].plot(xyz[:,0],xyz[:,1],label=label,alpha=.75)
        axes[0,1].plot(s/1000,xyz[:,2],alpha=.75)
    for p in ports:
        xyz=p['position_m'];axes[0,0].scatter(*xyz[:2],s=35)
        axes[0,0].annotate(p['stage_id']+' '+p['terminal_zone'],xyz[:2],fontsize=8)
    c=candidates[0];v=np.array([f['position'] for f in c['frames']]);s=np.array([f['distance_m'] for f in c['frames']])
    grade=np.diff(v[:,2])/np.linalg.norm(np.diff(v[:,:2],axis=0),axis=1)
    tangent=np.unwrap(np.arctan2(np.diff(v[:,1]),np.diff(v[:,0])))
    curvature=np.diff(tangent)/np.maximum(np.linalg.norm(np.diff(v[:,:2],axis=0),axis=1)[:-1],1e-9)
    axes[1,0].plot(s[:-1]/1000,grade*100);axes[1,0].set(ylabel='Centerline grade (%)',xlabel='Station (km)')
    axes[1,1].plot(s[1:-1]/1000,curvature);axes[1,1].set(ylabel='Signed horizontal curvature (1/m)',xlabel='Station (km)')
    axes[0,0].set(xlabel='World X (m)',ylabel='World Y (m)',aspect='equal');axes[0,0].legend(fontsize=7)
    axes[0,1].set(xlabel='Station (km)',ylabel='Generated design elevation (m)')
    for a in axes.flat:a.grid(alpha=.25)
    fig.suptitle('P3.0 route search — static geometry only; obstacle clearance / native contact separate')
    fig.savefig(path,dpi=135);plt.close(fig)

def run(output):
    output=Path(output).resolve()
    if output.exists() or output.parent!=ROOT/'reports':raise ValueError('Fresh reports directory required')
    catalog=json.loads((ROOT/'reports/p30_ports01/catalog.json').read_text())
    ports=[dict(p,**p['world']) for p in catalog['ports']]
    a=next(p for p in ports if p['id']=='nsjt.port.akina.end.v1');b=next(p for p in ports if p['id']=='nsjt.port.akagi.start.v1')
    profile=json.loads((ROOT/'configs/p30_technical_profile.json').read_text())
    candidates=alternatives(a,b,profile);summaries=[]
    for c in candidates:
        surface,_=surface_gate(c['frames'],a,b,profile)
        c['surface_verification']=surface
        if surface['violations']:c['violations']+=surface['violations'];c['feasibility']='Rejected'
        m=c['metrics'];w=profile['weights']
        # Declared technical ranking, never shortest-path acceptance. Hard
        # obstacle/seam/geometry violations reject regardless of this score.
        score=m['length_m']*(w['length']+w['grade_squared']*m['dense_max_abs_grade']**2+
            w['curvature_squared']*m['dense_max_horizontal_curvature_per_m']**2)
        c['technical_ranking_cost']=score
        summaries.append({k:v for k,v in c.items() if k!='frames'})
    output.mkdir()
    (output/'alternatives.json').write_bytes(json_bytes({'schema':'nsjt-route-search-1','profile':profile,
        'selection':'No route accepted until all static gates pass; no artistic layout selected',
        'port_pair_rationale':'Measured lower Akina and upper Akagi terminals; matching native source chains and limited elevation difference',
        'candidates':summaries}))
    for c in candidates:
        if c['label'] in ('direct','detour_500_1','detour_500_-1') and c['tension']==.4:
            (output/(c['id']+'.json')).write_bytes(json_bytes(c))
    (output/'stage_definitions.json').write_bytes(json_bytes(stage_definitions(catalog)))
    (output/'input_fingerprints.json').write_bytes(json_bytes({'ports':fingerprint(catalog),'profile':fingerprint(profile),
        'source_archives':{s['id']:s['source_sha256'] for s in catalog['stages']}}))
    preview(output/'route_diagnostics.png',candidates,ports)
    return {'output':str(output),'alternatives':len(candidates),'alignment_qualified':sum(not c['violations'] for c in candidates),'native_acceptance':'Unknown'}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);a=ap.parse_args();print(json.dumps(run(a.output)))
