"""Freeze final offline evidence and recheck retained source/P4.0 inputs."""
from pathlib import Path
import argparse,json
from p40_context import ROOT,DATA,BASE,BASE_SHA,load,save,sha

def freeze(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh final receipt directory required')
    checks=[]
    def require(label,path,pin):
        value=sha(path);checks.append({'check':label,'path':str(path),'expected_sha256':pin,'sha256':value,'passed':value==pin})
        if value!=pin:raise ValueError(label)
    require('Functional world unchanged',BASE,BASE_SHA)
    for r in load(ROOT/'reports/p33_verification03/baseline_integrity.local.json')['checks']:require('Original/accepted retained hash',r['path'],r['expected_sha256'])
    for name,pin in load(DATA/'p40/verification02/code_hashes.json').items():require('P4.0 code/test/config preserved',ROOT/name,pin)
    for name,pin in load(DATA/'p40r/inputs01/contract.json')['reports'].items():require('P4.0 report preserved',ROOT/name,pin)
    dependencies=[DATA/'p40r/canonical_overlay_qualified06/manifest.json',DATA/'p40r/terrain_seed05/manifest.json',DATA/'p40r/terrain_seed05/regional_geometry.npz',DATA/'p40r/environment_qualified06/manifest.json',DATA/'p40r/visibility_successor05/report.json',DATA/'p40r/independent_overlay_qualified06_01/review.json',DATA/'p40r/independent_repeat_review02/review.json',DATA/'p40r/independent_environment_qualified06_01/review.json',DATA/'p40r/independent_road_collars09_01/review.json',DATA/'p40r/tests_final_20261202.txt']
    files=[*ROOT.glob('P4_0R_*.md'),*ROOT.glob('tools/p40r_*.py'),*ROOT.glob('tests/test_p40r_*.py'),*ROOT.glob('configs/p40r_*.json'),*dependencies]
    receipt={'schema':'nsjt-p40r-final-offline-receipt/1','date_local':'2026-12-02','source_preservation_checks':checks,'files':{str(p):sha(p)for p in sorted(files)},'engineering_overlay':'canonical_overlay_qualified06','complete_integrated_zip_created':False,'runtime_readiness':'Blocked','staging_authorized':False,'launch_authorized':False,'normal_profile_integrity_claim':'No new native/profile integrity acceptance; no profile/install writes performed','source_architecture':'One self-contained authored BeamNG level; no original ZIP runtime dependency','mandatory_limits':['3D collar/regional endcap integration and crossing02','Actual source branch/seam residuals','Bounded interpolation failures and tiny XY welding slivers','Attributed source scenery/Forest terrain intersections','Nine visible expected-land gaps and additional Unknown coverage','Remaining generated card/terrain suitability']}
    output.mkdir(parents=True);save(output/'receipt.json',receipt);return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=freeze(a.output);print(json.dumps({'retained_checks':len(r['source_preservation_checks']),'snapshot_files':len(r['files']),'runtime_readiness':r['runtime_readiness']}))
