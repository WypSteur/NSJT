"""Read-only P2.4 native preflight. No staging or launching is implemented.

The current complete-stage release is blocked. Do not turn a human approval
flag into a waiver of unresolved source contracts. A reviewed, newly pinned
package and updated one-start evidence wrapper are required at that later gate.
"""
import argparse
import json
from pathlib import Path
from p24_build import DEFAULT_BUILD, release_gate, verify_tree
from p21_0405_runtime import EXE_SHA256, VERSION
from p21_runtime import assert_plain
from p21_probe import sha

EXE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe')
PROFILE=Path.home()/'BeamNG_P24'/'akina01'


def preflight(build=DEFAULT_BUILD):
    """Refuse incomplete artifacts before any user-data filesystem operation."""
    build=Path(build)
    manifest=json.loads((build/'manifest.json').read_text(encoding='utf-8'))
    release_gate(manifest)
    verify_tree(build)
    for path in (build,PROFILE,EXE):assert_plain(path)
    if PROFILE.exists():raise ValueError('Fresh profile already exists; no completed-profile reuse')
    if sha(EXE)!=EXE_SHA256:raise ValueError('Installed executable differs from reviewed version pin')
    # A future complete-stage gate must provide exact packaging, evidence and
    # authorization code. This static phase deliberately has no launch bypass.
    raise ValueError('Native one-start wrapper/package pin not released; renewed explicit approval required')


def proposed_context():
    return {'status':'Proposed, blocked; no authorization','executable':str(EXE),'version':VERSION,
        'executable_sha256':EXE_SHA256,'cwd':str(EXE.parent),'profile':str(PROFILE),
        'expected_userpath':str(PROFILE/'current'),
        'argv':['-userpath',str(PROFILE),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
        'renderer':'default D3D12; no override','package':None,'authorization':False,'launch_budget':0,
        'source_zip_runtime_dependencies':[],'normal_profile_modified':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['preflight','context'])
    parser.add_argument('--build',type=Path,default=DEFAULT_BUILD)
    args=parser.parse_args()
    if args.command=='preflight':preflight(args.build)
    else:print(json.dumps(proposed_context(),sort_keys=True,indent=2))
