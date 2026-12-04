"""Attribute bounded P3.5R2 screenshot defects without inventing camera poses."""
from pathlib import Path
import argparse,json,re,math
import numpy as np
from p40_context import DATA,BASE,CANDIDATE,load,save,sha

SESSION=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35r2_runtime01\session_integrated01')

def build(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh audit output required')
    output.mkdir(parents=True)
    text=(SESSION/'runtime/beamng.log').read_text(encoding='utf-8-sig',errors='replace')
    samples=[];saved={}
    for line in text.splitlines():
        time=re.match(r'^\s*([\d.]+)\|',line)
        if not time:continue
        t=float(time[1])
        if 'P35R2_OBSERVATION|' in line:
            row=json.loads(line.split('P35R2_OBSERVATION|',1)[1])
            if row.get('kind')=='vehicle':samples.append((t,row))
        match=re.search(r"Saved screenshot '([^']+)'",line)
        if match:saved[match[1]]=t
    images=load(SESSION/'screenshots.local.json');defects=[]
    for i,image in enumerate(images):
        key=image['virtual_path'].lstrip('/');time=saved.get(key)
        if time is None:raise ValueError('Actual screenshot save time absent')
        t,row=min(samples,key=lambda p:abs(p[0]-time));pos=row['vehicle']['position']
        common={'screenshot':image['path'],'screenshot_sha256':image['sha256'],'log_save_s':time,
            'nearest_vehicle_sample_log_s':t,'sample_delta_s':abs(t-time),'vehicle_position_m':pos,
            'camera_pose_status':'Unknown: ordinary driving screenshot has no actual camera pose readback',
            'source_attribution_status':'Candidate bounds may be indexed; no exact image-to-consumer attribution without effective camera data'}
        if i<8:
            issues=[('material_appearance','Grey connector and plain brown corridor','Observed in retained pixels; frozen generated mesh/material identities establish technical resource ownership'),
                ('generated_terrain_coverage','Exposed corridor edge / surrounding sky or void','Observed visual discontinuity; exact source boundary beyond it Unknown'),
                ('source_boundary_integration','Distant source surfaces appear finite/suspended from new route viewpoints','Observed appearance; not proof wrong rigid placement or identity of a background shell')]
        else:issues=[('vegetation_environment','Destination road and original vegetation visible locally','Positive bounded observation, not exhaustive placement or physical verification')]
        for kind,description,basis in issues:
            defects.append(dict(common,id=f'p40_defect_{i:02}_{kind}',category=kind,description=description,evidence=basis,
                status='Observed appearance',source_geometry_modification_authorized=False))
    result={'schema':'nsjt-p40-landscape-defect-catalog/1','baseline_package':str(BASE),'baseline_sha256':sha(BASE),
        'native_log_sha256':sha(SESSION/'runtime/beamng.log'),'screenshot_count':len(images),'defects':defects,
        'excluded_inferences':['Exact unknown camera pose','All floating-looking surfaces are shells','Wrong source transforms','Native culling cause established'],
        'next_spatial_evidence':'Actual protected source triangles/boundaries in context01; approximate driver previews are separately labelled generated camera assumptions'}
    save(output/'defects.json',result)
    return {'images':len(images),'records':len(defects),'actual_camera_poses_recovered':0,'vehicle_positions_recovered':len(images)}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=DATA/'p40/audit01');a=p.parse_args();print(json.dumps(build(a.output)))
