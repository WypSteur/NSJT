"""Read-only failed-session evidence checks; passing checks do not pass the game."""
from pathlib import Path
import json
import sys

OUT=Path(__file__).resolve().parent
REPO=OUT.parents[1]
sys.path.insert(0,str(REPO/'tools'))
from p21_runtime import load,sha,check_retention,archive_check,read_runtime_log
from p21_0405_runtime import check_engine_records
from p21c_runtime import assert_protected,validate_package


def main():
    p=load(REPO/'reports/p21c_runtime01/plan.local.json');s=Path(p['sessions']['Skin']);current=Path(p['effective_userpath'])
    check_retention(p['retention']);check_retention(p['toolchain']);check_engine_records(p['engine_code']);validate_package(p['package'],p['build'])
    assert archive_check(p)==13
    assert_protected(load(s/'protected_before.local.json'),load(s/'protected_after.local.json'),p['allowed_identical_byte_ini'])
    assert_protected(load(s/'protected_after.local.json'),load(OUT/'protected_current.local.json'),p['allowed_identical_byte_ini'])
    text=read_runtime_log(s/'runtime/beamng.log');r=load(OUT/'verification.local.json')
    assert load(s/'closure.local.json')['ExitCode']==load(s/'exit.local.json')['ExitCode']==1
    assert not load(s/'closure.local.json')['CollectionErrors']
    assert 'A crash has happened in C++ code' in text and "method C function 'renderWorld'" in text
    assert '[NO-MATERIAL] Unable to find material mapping to: MI_Comn_car_A_00' in text
    assert sha(s/'runtime/beamng.log')==sha(current/'beamng.log')==r['log_sha256']
    rows=load(OUT/'runtime_probe.local.json')
    assert len([x for x in rows if x['tag']=='GELua.P21B_PROP'])==8
    assert len([x for x in rows if x['tag']=='GELua.P21B_DEFINITION'])==6
    for row in r['screenshots']:
        assert sha(row['source'])==sha(row['copy'])==row['sha256']
    for row in load(OUT/'additional_evidence_manifest.local.json'):
        assert sha(row['source'])==sha(row['copy'])==row['sha256']
    assert not any(p['authorization'].values()) and not any(p['launch_budget'].values())
    print(json.dumps({'evidence_integrity':'Verified','runtime_attempt':'Failed, exit1','effective_isolation':'Unknown','candidate_accepted':False,'no_new_launch_or_staging':True},indent=2))


if __name__=='__main__':main()
