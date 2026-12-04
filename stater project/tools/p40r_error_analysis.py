"""Actual triangle versus intended-field residuals with spatial witnesses."""
from pathlib import Path
import argparse,json
import numpy as np
from p40_context import load,save,sha
from p40r_visibility import reconstructed_field

def analyze(terrain,context_path,output):
    terrain=Path(terrain);output=Path(output)
    if output.exists():raise ValueError('Fresh residual analysis output required')
    m=load(terrain/'manifest.json');context=load(context_path);frames=load(context['candidate_path'])['frames'];a=np.load(terrain/'regional_geometry.npz');q=a['vertices'][a['triangles']]
    expected,dem,receipt=reconstructed_field(context,frames,terrain)
    try:
        xy=np.concatenate([q[:,:2,:2].mean(1),q[:,1:,:2].mean(1),q[:,[2,0],:2].mean(1),q[:,:,:2].mean(1)])
        linear=np.concatenate([q[:,:2,2].mean(1),q[:,1:,2].mean(1),q[:,[2,0],2].mean(1),q[:,:,2].mean(1)])
        values=expected(xy)
        if isinstance(values,dict):values=values['z']
        error=abs(values-linear)
        # The exact geometric constraint distances are independent of sampling.
        from p40r_terrain import SegmentConstraints
        c=np.load(terrain/'active_constraints.npz');ds,_,_=SegmentConstraints(c['segments'],upper_exterior_ownership=True).nearest(xy);dr,_,_=SegmentConstraints(c['road_edges']).nearest(xy)
        cfg=m['config'];tol=np.where(dr<cfg['near_band_m'],cfg['near_error_m'],np.where(dr<cfg['middle_band_m'],cfg['middle_error_m'],cfg['far_error_m']));tol[ds<20]=np.minimum(tol[ds<20],cfg['near_error_m'])
        bands={}
        for label,mask in [('source_lt1m',ds<1),('source_1to20m',(ds>=1)&(ds<20)),('source_ge20m',ds>=20),('road_lt1m',dr<1),('road_1to80m',(dr>=1)&(dr<80)),('road_ge80m',dr>=80)]:
            bands[label]={'samples':int(mask.sum()),'over_tolerance':int(((error>tol)&mask).sum()),'max_m':float(error[mask].max(initial=0))}
        output.mkdir(parents=True);np.savez_compressed(output/'residuals.npz',world_xy=xy,intended_z=values,triangle_z=linear,error=error,tolerance=tol,distance_to_source=ds,distance_to_road=dr)
        report={'schema':'nsjt-p40r-residual-attribution/1','terrain_sha256':sha(terrain/'regional_geometry.npz'),'field':receipt,'samples':len(xy),'over_tolerance':int((error>tol).sum()),'bands':bands,'native_acceptance':'Unknown'}
        save(output/'result.json',report);return report
    finally:dem.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--terrain',type=Path,required=True);p.add_argument('--context',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(analyze(a.terrain,a.context,a.output)))
