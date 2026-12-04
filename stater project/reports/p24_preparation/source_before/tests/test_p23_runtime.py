"""Guard semantics only: no game launch, staging, or asserted physical acceptance."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import p23_runtime as runtime


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding='utf-8')


class CanonicalRoadRuntimeGuards(unittest.TestCase):
    def plan(self, directory, root):
        return dict(schema='p23-native-1', profile=str(root), effective_userpath=str(root / 'current'),
            version=runtime.VERSION, executable_sha256=runtime.EXE_SHA256,
            executable=str(runtime.EXECUTABLE), cwd=str(runtime.EXECUTABLE.parent), build=str(runtime.BUILD),
            argv=['-userpath', str(root), '-nosteam', '-notelemetry', '-nosubmitcrashreport', '-nocmdlistener'],
            sessions={s: str(directory / ('session_' + s.lower() + '01')) for s in runtime.PHASES},
            authorization={s: False for s in runtime.PHASES}, launch_budget={s: 1 for s in runtime.PHASES},
            packages={'Control': {}, 'Pair': {}}, source_packages={}, original_source_zip_runtime_dependencies=0)

    def test_only_exact_fresh_three_phase_context_and_strict_approval_types(self):
        with tempfile.TemporaryDirectory() as name:
            d=Path(name); root=d/'fresh'
            with patch.object(runtime,'target_profile',return_value=root),patch.object(runtime,'EVIDENCE',d):
                p=self.plan(d,root)
                runtime.validate_shape(p,d/'plan.local.json','Bootstrap')
                for key,value in [('profile','completed-profile'),('argv',p['argv']+['-gfx']),
                                  ('authorization',dict(Bootstrap=1,Control=False,Pair=False)),
                                  ('launch_budget',dict(Bootstrap=True,Control=1,Pair=1)),
                                  ('source_packages',{'akina':'source.zip'}),('packages',{'Pair':{}})]:
                    bad=copy.deepcopy(p);bad[key]=value
                    with self.assertRaises(ValueError):runtime.validate_shape(bad,d/'plan.local.json','Bootstrap')
                with self.assertRaises(ValueError):runtime.validate_shape(p,d/'plan.local.json','Binding')
                root.mkdir()
                with self.assertRaisesRegex(ValueError,'Fresh profile'):runtime.validate_shape(p,d/'plan.local.json','Bootstrap')
                Path(p['sessions']['Pair']).mkdir()
                with self.assertRaisesRegex(ValueError,'no retry'):runtime.validate_shape(p,d/'plan.local.json','Pair')

    def test_actual_bounded_packages_match_fixed_pins_and_generated_trees(self):
        for phase in ('Control','Pair'):
            package=runtime.BUILD/phase.lower()/'japan_p23_roads.zip'
            if not package.exists():self.skipTest('Private generated road candidate absent')
            with zipfile.ZipFile(package) as z:
                entries={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
            record=dict(variant=phase.lower(),path=str(package),sha256=runtime.PINS[phase],entries=entries)
            runtime.validate_package(record,phase=phase)
            bad=copy.deepcopy(record);bad['entries']={}
            with self.assertRaisesRegex(ValueError,'differs'):runtime.validate_package(bad,phase=phase)
            bad=copy.deepcopy(record);bad['sha256']='0'*64
            with self.assertRaisesRegex(ValueError,'Pinned'):runtime.validate_package(bad,phase=phase)

    def control_plan(self,d):
        p=self.plan(d,d/'fresh');session=Path(p['sessions']['Control']);current=Path(p['effective_userpath'])
        config='vehicles/vivace/ardente_S_410Q_DCT.pc'
        log=('Virtual Filesystem: user path: '+str(current)+'\\ (Command line\n'
            'build 302427\nd3d12 render initialized\nSteam not in use\n'
            'SaveData cloud sync status: inactive\nCommand listener disabled\n'
            'Level loaded: /levels/japan_p23_roads/main.level.json\n'+config)
        for target in (session/'runtime/beamng.log',current/'beamng.log'):
            target.parent.mkdir(parents=True,exist_ok=True);target.write_text(log)
        protected={'files':[],'registry_userpath_override':None}
        write(session/'protected_before.local.json',protected);write(session/'protected_after.local.json',protected)
        write(session/'closure.local.json',dict(ExitCode=0,Failure=None,CollectionErrors=[]))
        write(session/'integrity_closure.local.json',dict(errors=[]))
        p.update(stock_vehicle=dict(model='vivace',configuration=config),allowed_identical_byte_ini='allowed.ini')
        p['reviews']={'Control':dict(verified=True,log_sha256=runtime.sha(session/'runtime/beamng.log'),
            protected_snapshot=str(session/'protected_after.local.json'),
            human_acceptance=dict(support=True,rolling=True,steering=True,braking=True),
            vehicle_evidence=dict(model='vivace',configuration=config,source='installed-stock',
                evidence_path=str(session/'runtime/beamng.log'),evidence_sha256=runtime.sha(session/'runtime/beamng.log')))}
        return p

    def test_pair_gate_requires_actual_clean_reviewed_control_and_human_contact(self):
        with tempfile.TemporaryDirectory() as name:
            p=self.control_plan(Path(name));runtime.prior_control(p)
            for key,value in [('verified',False),('human_acceptance',dict(support=True,rolling=True,steering=True,braking=False)),
                              ('vehicle_evidence',{}),('protected_snapshot','outside.json')]:
                bad=copy.deepcopy(p);bad['reviews']['Control'][key]=value
                with self.assertRaises(ValueError):runtime.prior_control(bad)
            session=Path(p['sessions']['Control'])
            write(session/'closure.local.json',dict(ExitCode=0,Failure=None,CollectionErrors=['collection failed']))
            with self.assertRaisesRegex(ValueError,'close cleanly'):runtime.prior_control(p)

    def test_control_log_and_vehicle_evidence_changes_reject_pair(self):
        with tempfile.TemporaryDirectory() as name:
            p=self.control_plan(Path(name));current=Path(p['effective_userpath'])
            (current/'beamng.log').write_text('different session')
            with self.assertRaisesRegex(ValueError,'log changed'):runtime.prior_control(p)
            source=Path(p['sessions']['Control'])/'runtime/beamng.log'
            (current/'beamng.log').write_bytes(source.read_bytes())
            p['reviews']['Control']['vehicle_evidence']['evidence_sha256']='0'*64
            with self.assertRaisesRegex(ValueError,'vehicle evidence'):runtime.prior_control(p)

    def test_single_active_variant_and_no_loose_override(self):
        with tempfile.TemporaryDirectory() as name:
            p=self.plan(Path(name),Path(name)/'fresh');mods=Path(p['effective_userpath'])/'mods'
            write(mods/'db.json',{'mods':{}})
            runtime.assert_mods(p,'Bootstrap')
            (mods/'japan_p23_roads.zip').write_bytes(b'control')
            pin=runtime.sha(mods/'japan_p23_roads.zip')
            write(mods/'db.json',{'mods':{runtime.LEVEL:{'active':True}}})
            with patch.dict(runtime.PINS,{'Control':pin}):
                runtime.assert_mods(p,'Control')
                with self.assertRaisesRegex(ValueError,'hash differs'):runtime.assert_mods(p,'Pair')
                (mods/'original.zip').write_bytes(b'forbidden')
                with self.assertRaisesRegex(ValueError,'Unexpected active'):runtime.assert_mods(p,'Control')
                (mods/'original.zip').unlink()
                (Path(p['effective_userpath'])/'levels').mkdir()
                with self.assertRaisesRegex(ValueError,'loose level'):runtime.assert_mods(p,'Control')

    def test_pair_swap_requires_control_and_fresh_archive_destination(self):
        with tempfile.TemporaryDirectory() as name:
            p=self.plan(Path(name),Path(name)/'fresh');mods=Path(p['effective_userpath'])/'mods'
            write(mods/'db.json',{'mods':{runtime.LEVEL:{'active':True}}})
            package=mods/'japan_p23_roads.zip';package.write_bytes(b'control')
            with patch.dict(runtime.PINS,{'Control':runtime.sha(package)}):
                runtime.assert_pair_swap_ready(p)
                runtime.archived_control(p).parent.mkdir(parents=True)
                with self.assertRaisesRegex(ValueError,'archive destination exists'):runtime.assert_pair_swap_ready(p)
                self.assertEqual(package.read_bytes(),b'control')

    def test_bootstrap_gate_requires_integrity_and_protected_review(self):
        with tempfile.TemporaryDirectory() as name:
            d=Path(name);p=self.plan(d,d/'fresh');session=Path(p['sessions']['Bootstrap']);current=Path(p['effective_userpath'])
            log=('Virtual Filesystem: user path: '+str(current)+'\\ (Command line\n'
                'build 302427\nd3d12 render initialized\nSteam not in use\n'
                'SaveData cloud sync status: inactive\nCommand listener disabled\n')
            for f in (session/'runtime/beamng.log',current/'beamng.log'):
                f.parent.mkdir(parents=True,exist_ok=True);f.write_text(log)
            write(session/'closure.local.json',dict(ExitCode=0,Failure=None,CollectionErrors=[]))
            protected={'files':[],'registry_userpath_override':None}
            for f in ('protected_before.local.json','protected_after.local.json'):write(session/f,protected)
            write(session/'integrity_closure.local.json',dict(errors=[]))
            p.update(allowed_identical_byte_ini='allowed.ini',reviews={'Bootstrap':dict(verified=True,
                log_sha256=runtime.sha(session/'runtime/beamng.log'),protected_snapshot=str(session/'protected_after.local.json'))})
            runtime.prior_bootstrap(p)
            write(session/'integrity_closure.local.json',dict(errors=['source mismatch']))
            with self.assertRaisesRegex(ValueError,'integrity collection failed'):runtime.prior_bootstrap(p)
            write(session/'integrity_closure.local.json',dict(errors=[]))
            p['reviews']['Bootstrap']['protected_snapshot']='outside.json'
            with self.assertRaisesRegex(ValueError,'snapshot outside'):runtime.prior_bootstrap(p)

    def test_capture_delta_does_not_misattribute_control_screenshots_to_pair(self):
        with tempfile.TemporaryDirectory() as name:
            d=Path(name);p=self.plan(d,d/'fresh');p.update(source_archives=[],retention=[],engine_code=[],toolchain=[])
            session=Path(p['sessions']['Pair']);session.mkdir()
            screenshots=Path(p['effective_userpath'])/'screenshots';screenshots.mkdir(parents=True)
            (screenshots/'control.png').write_bytes(b'old control screenshot')
            plan=d/'plan.local.json';write(plan,p)
            runtime.capture_baseline(plan,'Pair')
            with self.assertRaisesRegex(ValueError,'no overwrite'):runtime.capture_baseline(plan,'Pair')
            (screenshots/'pair.png').write_bytes(b'new pair screenshot')
            archive=runtime.archived_control(p);archive.parent.mkdir();archive.write_bytes(b'controlzip')
            with patch.object(runtime,'source_check',return_value=13),patch.object(runtime,'check_history_engine',return_value=None),\
                 patch.object(runtime,'check_toolchain',return_value=None),patch.object(runtime,'assert_mods',return_value={}),\
                 patch.dict(runtime.PINS,{'Control':runtime.sha(archive)}):
                result=runtime.collect(plan,'Pair')
                self.assertEqual(result['errors'],[])
                rows=runtime.load(session/'screenshots.local.json')
                self.assertEqual([Path(r['source']).name for r in rows],['pair.png'])
                archive.write_bytes(b'bad')
                self.assertTrue(any('archive missing or changed' in e for e in runtime.collect(plan,'Pair')['errors']))

    def test_missing_capture_baseline_fails_without_copying_old_screenshots(self):
        with tempfile.TemporaryDirectory() as name:
            d=Path(name);p=self.plan(d,d/'fresh');p.update(source_archives=[],retention=[],engine_code=[],toolchain=[])
            session=Path(p['sessions']['Pair']);session.mkdir();plan=d/'plan.local.json';write(plan,p)
            with patch.object(runtime,'source_check',return_value=13),patch.object(runtime,'check_history_engine',return_value=None),\
                 patch.object(runtime,'check_toolchain',return_value=None),patch.object(runtime,'assert_mods',return_value={}):
                result=runtime.collect(plan,'Pair')
                self.assertTrue(any('screenshot_baseline' in e for e in result['errors']))
                self.assertEqual(runtime.load(session/'screenshots.local.json'),[])

    def test_frozen_provenance_rows_cannot_be_truncated_or_edited(self):
        retention=[{'path':'a','sha256':'a'},{'path':'b','sha256':'b'}]
        engine=[{'archive':'engine.zip','member':'m','sha256':'x'}]
        with tempfile.TemporaryDirectory() as name:
            prep=Path(name);write(prep/'retention_before.local.json',retention);write(prep/'engine_before.local.json',engine)
            with patch.object(runtime,'PREPARATION',prep),patch.object(runtime,'check_retention'),patch.object(runtime,'check_engine_records'):
                runtime.check_history_engine(retention[::-1],engine)
                for rows in (retention[:1],retention+[retention[0]],[dict(retention[0],sha256='edited'),retention[1]]):
                    with self.assertRaises(ValueError):runtime.check_history_engine(rows,engine)

    def test_stock_vehicle_config_must_be_the_accepted_baseline(self):
        with self.assertRaisesRegex(ValueError,'Exact installed'):runtime.validate_stock_vehicle({})
        record=dict(model='pickup',configuration='other.pc',archive='a',member='m',sha256='x',archive_sha256='x')
        with self.assertRaisesRegex(ValueError,'stock Vivace'):runtime.validate_stock_vehicle(record)


if __name__=='__main__':unittest.main()

