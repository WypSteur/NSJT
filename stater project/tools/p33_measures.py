"""Sampled driving-geometry diagnostics; no forecast speed or scenic score."""
from pathlib import Path
import argparse,json
import numpy as np
from p33_pipeline import load,sha
from p30_backend import json_bytes


def measure(candidate):
    f=candidate['frames'];p=np.asarray([x['position'] for x in f]);s=np.array([x['distance_m'] for x in f])
    d=np.diff(p,axis=0);ds=np.linalg.norm(d[:,:2],axis=1);grade=d[:,2]/ds
    heading=np.unwrap(np.arctan2(d[:,1],d[:,0]));curvature=np.diff(heading)/((ds[:-1]+ds[1:])/2)
    finite_r=1/abs(curvature[abs(curvature)>1e-10]);contexts={}
    for name,context in candidate['vertical']['contexts'].items():
        lo,hi=context['interval_m'];mask=((s[:-1]+s[1:])/2>=lo)&((s[:-1]+s[1:])/2<=hi)
        contexts[name]={'declared_chainage_interval_m':[lo,hi],'sampled_horizontal_length_m':float(ds[mask].sum()),
                        'sampled_3D_length_m':float(np.linalg.norm(d[mask],axis=1).sum()),
                        'centerline_abs_grade_percentiles_50_90_100':(100*np.percentile(abs(grade[mask]),[50,90,100])).tolist(),
                        'travel_time':'Unknown; no speed model or human timing',
                        'scenic_quality':'Unknown; no native observation or artistic acceptance'}
    bank=np.array([x['bank_radians'] for x in f]);normals=np.asarray([x['normal'] for x in f])
    return {'schema':'nsjt-p33-sampled-driving-measures/1','candidate':candidate['id'],
            'horizontal_chainage_m':float(s[-1]),'sampled_3D_deck_centerline_length_m':float(np.linalg.norm(d,axis=1).sum()),
            'sampled_ascent_m':float(np.maximum(d[:,2],0).sum()),'sampled_descent_m':float(np.maximum(-d[:,2],0).sum()),
            'sampled_finite_center_radius_percentiles_0_10_50_90_m':np.percentile(finite_r,[0,10,50,90]).tolist(),
            'curvature_policy':'Discrete frame heading changes; continuous-piece hard extrema are recorded separately in candidate.xy',
            'total_absolute_heading_change_degrees':float(np.degrees(abs(np.diff(heading)).sum())),
            'net_heading_change_degrees':float(np.degrees(heading[-1]-heading[0])),
            'sampled_max_bank_rate_radians_per_m':float(np.max(abs(np.diff(bank)/np.diff(s)))),
            'max_adjacent_frame_normal_angle_degrees':float(np.degrees(np.arccos(np.clip(np.sum(normals[:-1]*normals[1:],axis=1),-1,1))).max()),
            'contexts':contexts,'native_handling_and_numerical_physics':'Unknown'}


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--directory',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args()
    if a.output.exists():raise ValueError('Fresh diagnostic output required')
    rows=[]
    for row in load(a.directory/'manifest.json')['candidates']:
        path=a.directory/row['id']/'candidate.json';rows.append({'source':str(path),'sha256':sha(path),'measures':measure(load(path))})
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(json_bytes({'candidates':rows,'native_run':False}))
    print(json.dumps({'candidates':len(rows),'output':str(a.output)}))
