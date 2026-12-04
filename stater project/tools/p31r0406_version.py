"""Explicit 0.40.6 pin amendment; never modify installation or old references."""
import copy
from pathlib import Path
from p21_probe import sha
from p21_runtime import load, read_runtime_log
from p21_0405_runtime import check_engine_records

VERSION='0.40.6.0.312033'
EXE_SHA256='e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a'
OLD_SHA256='43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea'
EXE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe')


def validate_discovery(discovery):
    if discovery['running_beamng_processes']:
        raise ValueError('BeamNG is running; leave it alone')
    matches=[i for i in discovery['installs'] if i['file_version']==VERSION]
    if len(matches)!=1 or matches[0]['executable_sha256']!=EXE_SHA256:
        raise ValueError('Expected exact reviewed 0.40.6 build/hash')
    return matches[0]


def migrate_engine_scope(records):
    updated=copy.deepcopy(records);changed=[]
    for row in updated:
        if row.get('path')==str(EXE):
            if row['sha256']!=OLD_SHA256 or sha(EXE)!=EXE_SHA256:
                raise ValueError('Unexpected executable pin migration')
            changed.append({'path':str(EXE),'old_sha256':row['sha256'],'new_sha256':EXE_SHA256,
                            'old_bytes':row.get('bytes'),'new_bytes':EXE.stat().st_size})
            row['sha256']=EXE_SHA256
            row['bytes']=EXE.stat().st_size
    if len(changed)!=1:raise ValueError('Exactly one explicit executable migration required')
    check_engine_records(updated)
    return updated,{'old_version':'0.40.5.0.302427','new_version':VERSION,'changes':changed,
                   'other_engine_records_identical':len(updated)-1,
                   'historical_reference_modified':False}


def prior_bootstrap(plan):
    gate=plan['reviews']['Bootstrap']
    if not gate.get('verified') or not gate.get('log_sha256'):
        raise ValueError('Bootstrap coordinator evidence review required')
    session=Path(plan['sessions']['Bootstrap']);closure=load(session/'closure.local.json')
    if closure['ExitCode']!=0 or closure['Failure'] or closure['CollectionErrors'] or closure.get('TestFailures'):
        raise ValueError('Bootstrap did not close cleanly')
    current=Path(plan['effective_userpath'])
    if sha(session/'runtime/beamng.log')!=gate['log_sha256'] or sha(current/'beamng.log')!=gate['log_sha256']:
        raise ValueError('Reviewed bootstrap log changed')
    text=read_runtime_log(session/'runtime/beamng.log')
    expected='Virtual Filesystem: user path: '+str(current)+'\\ (Command line'
    if expected not in text or 'build 312033' not in text or 'd3d12 render initialized' not in text:
        raise ValueError('Bootstrap isolation/version/renderer not established')
    if 'Level loaded:' in text or 'Level loading:' in text:raise ValueError('Bootstrap unexpectedly loaded a level')
    if not all(v in text for v in ('Steam not in use','SaveData cloud sync status: inactive','Command listener disabled')):
        raise ValueError('Bootstrap suppression context not established')
    return gate
