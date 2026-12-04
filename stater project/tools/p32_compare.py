"""Read-only route comparison, explicit design proxies and resampling loss.

This never promotes a rejected centerline into an engineered/driveable road.
"""
from pathlib import Path
import argparse, hashlib, json
import numpy as np
from shapely.geometry import LineString
from p32_routes import write_json


def entropy(values):
    p=np.asarray(values,float);p=p[p>0]
    return 0. if len(p)<2 else float(-(p*np.log(p)).sum()/np.log(len(p)))


def compare(bundle):
    result=[]
    for r in bundle['routes']:
        raw=LineString(r['local_xy_m']);sampled=LineString(r['sample_local_xy_m'])
        k=np.asarray(r['sample_curvature_per_m'],float)
        # Deliberate preference proxies, not comfort, safety, scenery surveys or
        # actual vehicle enjoyment measurements. Hard status always wins.
        counts=np.histogram(k,bins=[0,1/500,1/150,1/45,float('inf')])[0]
        fractions=counts/max(1,counts.sum())
        curved=k>=1/500
        changes=int(np.count_nonzero(curved[1:]!=curved[:-1]))
        props=r['landuse_proportions'];m=r['metrics']
        proxies={'curve_variety':entropy(fractions),
                 'straight_curve_rhythm':min(1.,changes/max(1.,raw.length/1000*4)),
                 'landuse_variety':entropy(list(props.values())),
                 'rural_context':r['rural_zoning_fraction'],
                 'non_built_up_context':1-props.get('built_up',0),
                 'relief_variety':min(1.,(m['max_elevation_m']-m['min_elevation_m'])/800)}
        weights={'curve_variety':.15,'straight_curve_rhythm':.1,'landuse_variety':.1,
                 'rural_context':.3,'non_built_up_context':.25,'relief_variety':.1}
        rejected=r['full_route_rural_profile_screen']['status'].startswith('Rejected')
        result.append({'route_id':r['id'],'soft_preference_score':100*sum(proxies[k]*weights[k] for k in weights),
                       'soft_components':proxies,'weights':weights,'engineered_route_selectable':not rejected,
                       'hard_status':r['full_route_rural_profile_screen']['status'],
                       'original_projected_polyline_length_m':raw.length,
                       'resampled_chord_length_m':sampled.length,
                       'resampling_chord_loss_m':raw.length-sampled.length,
                       'resampling_hausdorff_m':raw.hausdorff_distance(sampled),
                       'resampling_error_gate':'Measured diagnostic only; no surveyed width or exact seam tolerance acceptance',
                       'water_crossings':'Unknown: no complete water centerline overlay acquired',
                       'readability_and_driving_flow':'Unknown until engineered geometry/native observation'})
    ordered=sorted(result,key=lambda x:(-x['soft_preference_score'],x['route_id']))
    return {'schema':'nsjt-p32-route-comparison-1','routes':result,
            'design_preference_only':True,'ranked_context_candidates':[r['route_id'] for r in ordered],
            'selected_engineered_full_route':next((r['route_id'] for r in ordered if r['engineered_route_selectable']),None),
            'interpretation':'Soft proxies guide future corridor investigation only. Hard constraints override every score. No road safety or enjoyment claim.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--routes',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();b=a.routes.read_bytes();report=compare(json.loads(b.decode('utf-8-sig')))
    report['input_sha256']=hashlib.sha256(b).hexdigest();write_json(a.output,report)
    print(json.dumps({'output':str(a.output),'ranked_context_candidates':report['ranked_context_candidates'],'selected_engineered_full_route':report['selected_engineered_full_route']}))


if __name__=='__main__':main()
