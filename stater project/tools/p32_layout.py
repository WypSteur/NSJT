"""Unapplied XY/yaw-only stage proposals for retained compression failures."""
from pathlib import Path
import argparse,json,math
import numpy as np
from p32_stage import point,validate_placement
from p32_routes import write_json


def layout_proposals(matching,compression):
    stages={s['stage_id']:s for s in matching['stages']}
    # Source-qualified measured terminals; no AABB terminal guessing.
    ports={p['port_id']:p for s in stages.values() for p in s['ports']}
    a=ports['nsjt.port.akina.end.v1'];b=ports['nsjt.port.akagi.end.v1']
    ap=stages['akina']['placement_proposal'];bp=stages['akagi']['placement_proposal']
    anchor=np.asarray(point(a['source_position_m'],ap),float)
    layouts=[]
    for c in compression['candidates']:
        q=np.asarray(c['generated_xyz_m'],float)
        delta=anchor[:2]-q[0,:2]
        destination=q[-1,:2]+delta
        yaw=math.radians(bp['yaw_degrees']);cs,sn=math.cos(yaw),math.sin(yaw)
        local=np.asarray(b['source_position_m'][:2])-bp['source_anchor_xy_m']
        rotated=np.array([[cs,-sn],[sn,cs]])@local
        proposal=dict(bp,translation_xy_m=(destination-rotated).tolist())
        validate_placement(proposal)
        predicted=point(b['source_position_m'],proposal)
        if predicted[2]!=b['source_position_m'][2]:raise ValueError('Forbidden stage altitude change')
        layouts.append({'route_id':c['route_id'],'target_length_m':c['target_length_m'],
                        'stage_placements':{'akina':ap,'akagi':proposal},
                        'generated_centerline_xy_translation_m':delta.tolist(),
                        'original_port_Z_m':[a['source_position_m'][2],b['source_position_m'][2]],
                        'destination_planar_residual_m':float(np.linalg.norm(np.asarray(predicted[:2])-destination)),
                        'source_scale':1,'source_pitch_roll_Z_translation':False,
                        'geographic_stage_orientation_retained':True,
                        'landscape_sequence':'Original route sample order retained; compressed distances and design elevations differ',
                        'screening':c['feasibility'],'violations':c['violations'],
                        'applied':False,'runtime_ready':False,
                        'unknown':['Source seam frames/banking/width transition','All-source collision/terrain clearance','TerrainBlock yaw semantics']})
    return {'schema':'nsjt-p32-layout-proposals-1','accepted_world_modified':False,'layouts':layouts,
            'interpretation':'Unapplied technical proposals only. XY anchoring does not repair rejected grade/radius or establish a source seam.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--matching',type=Path,required=True);p.add_argument('--compression',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
    r=layout_proposals(load(a.matching),load(a.compression));write_json(a.output,r)
    print(json.dumps({'output':str(a.output),'layouts':len(r['layouts']),'runtime_ready':False}))


if __name__=='__main__':main()
