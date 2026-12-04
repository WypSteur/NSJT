"""Read-only capacity gate for a successor native scope, never a game launcher.

These are declared engineering reserves, not official BeamNG requirements or
proof against disk exhaustion. Consumed native wrappers remain unchanged.
"""
import argparse
import json
from pathlib import Path
import shutil

GIB=1024**3
POLICY={'system_reserve_bytes':2*GIB,'cache_budget_bytes':GIB,
        'evidence_budget_bytes':256*1024**2}


def check_capacity(free_bytes, profile_drive, package_bytes, staged=False):
    if profile_drive not in free_bytes or 'C:' not in free_bytes:
        raise ValueError('System and profile drive capacities required')
    if type(package_bytes) is not int or package_bytes<0 or any(type(v) is not int or v<0 for v in free_bytes.values()):
        raise ValueError('Nonnegative integer byte observations required')
    required={'C:':POLICY['system_reserve_bytes']}
    required[profile_drive]=required.get(profile_drive,0)+POLICY['cache_budget_bytes']+POLICY['evidence_budget_bytes']+(0 if staged else package_bytes)
    deficits={drive:count-free_bytes[drive] for drive,count in required.items() if free_bytes[drive]<count}
    return {'passed':not deficits,'observed_free_bytes':free_bytes,'required_free_bytes':required,
            'deficits_bytes':deficits,'package_already_staged':staged,
            'policy':POLICY,'policy_status':'Declared engineering headroom, not measured official minimum',
            'staged_or_launched':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile',required=True);parser.add_argument('--package',required=True)
    parser.add_argument('--staged',action='store_true');args=parser.parse_args()
    drive=Path(args.profile).drive.upper()
    if len(drive)!=2 or drive[1]!=':':raise ValueError('Reviewed local Windows drive required')
    free={d:shutil.disk_usage(d+'\\').free for d in {'C:',drive}}
    result=check_capacity(free,drive,Path(args.package).stat().st_size,args.staged)
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['passed'] else 2)
