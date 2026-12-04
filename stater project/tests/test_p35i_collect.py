"""Integrated collector actual CLI and retained-evidence regression; never game starts."""
import copy,hashlib,json,math,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p35i_collect as c
import p35i_contract as contract
import p35i_clearance as clearance
import p35i_build as build

RELEASE=build.DATA/'release01'


def fixture(config):
    """Synthetic native records, explicitly not actual game observations."""
    rows=[('P35I_OBSERVATION',{'kind':'context','id':'world','mission':c.MISSION,'forest_managers':1,'terrain_blocks':0})]
    for r in config['objects']:
        a={'kind':'object','id':r['id'],'found':True,'class':r['class'],'transform':{}}
        for k in ('position','scale'):
            if k in r:a['transform'][k]=r[k]
        if 'rotationMatrix' in r:a['transform']['columns']=r['expected_columns']
        for k in ('shapeName','collisionType'):
            if k in r:a[k]=r[k]
        rows.append(('P35I_OBSERVATION',a))
    for r in config['materials']:rows.append(('P35I_OBSERVATION',dict(r,kind='material',found=True)))
    for r in config['forest_types']:rows.append(('P35I_OBSERVATION',dict(r,kind='forest_type',found=True)))
    for r in config['probes']:
        rows.append(('P35I_OBSERVATION',{'kind':'probe','id':r['id'],'start_m':r['start_m'],'length_m':r['length_m'],
            'distance_m':r['start_m'][2]-r['height_m'] if r['expected_hit'] else r['length_m']}))
    for r in config['views']:
        rows.append(('P35I_OBSERVATION',{'kind':'camera','id':r['id'],'position_m':r['position_m'],'forward':[0,0,-1],
            'quaternion':[-math.sqrt(.5),0,0,math.sqrt(.5)],'fov_deg':65,'applied_frame':10,'readback_frame':16,
            'stable_frames':3,'source':'core_camera.finalCameraData'}))
    vehicle={'id':101,'jbeam':config['vehicle_model'],'partConfig':config['vehicle_configuration']}
    rows.append(('P35I_OBSERVATION',{'kind':'vehicle','id':'initial','vehicle':vehicle}))
    rows.append(('P35I_START_PASSED',{}))
    for i,r in enumerate(config['checkpoints'],1):
        rows.append(('P35I_OBSERVATION',{'kind':'checkpoint','id':r['id'],'position_m':r['position_m'],'elapsed_s':float(i),'vehicle_id':101}))
    rows.append(('P35I_OBSERVATION',{'kind':'vehicle','id':'final','vehicle':vehicle}))
    rows.append(('P35I_OBSERVATION',{'kind':'traversal','id':'final','mission_changes':0,'vehicle_changes':0,'large_position_jumps':0}))
    rows.append(('P35I_CAPTURE_COMPLETE',{}))
    return rows


def text(rows):return '\n'.join(f'{i}.000|I|{c.PRODUCER}| {kind}|'+json.dumps(value) for i,(kind,value) in enumerate(rows,1))


class IntegratedEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.contract=c.load(RELEASE/'runtime_contract.json');cls.rows=fixture(cls.contract)

    def result(self,rows=None,exit_code=0,images=4):
        return c.evaluate(text(rows if rows is not None else self.rows),self.contract,exit_code,[{'sha256':'synthetic'}]*images)

    def test_actual_final_package_contract_covers_exact_objects_and_diagnostic_controls(self):
        regenerated=contract.make(build.OVERLAY,package=RELEASE/'not_so_japan_toge.zip')
        self.assertEqual(regenerated,self.contract)
        self.assertEqual(len(self.contract['objects']),2410)
        self.assertEqual(len(self.contract['probes']),12)
        self.assertEqual(len(self.contract['forest_types']),35)
        self.assertEqual(sum(o.get('class')=='SpawnSphere' for o in self.contract['objects']),4)
        self.assertEqual(sum(o['id'].startswith('p35i_') for o in self.contract['objects']),9)
        self.assertFalse(any(o['id'].startswith('p30_') for o in self.contract['objects']))

    def test_synthetic_complete_readonly_evidence_does_not_accept_full_physics(self):
        r=self.result()
        self.assertEqual(r['diagnostic_verdict'],'PassedWithinReadOnlyScope');self.assertEqual(r['full_acceptance'],'UnknownPendingHumanReview')
        self.assertTrue(any('Distance-only' in x for x in r['unknowns']))
        self.assertTrue(any('Wheel support' in x for x in r['unknowns']))
        self.assertEqual(self.result(images=0)['diagnostic_verdict'],'Failed')

    def test_actual_native_logger_spacing_and_console_echo_rejection(self):
        path=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\session_diagnostic01\runtime\beamng.log')
        native=next(line for line in path.read_text(encoding='utf-8-sig',errors='replace').splitlines() if '| P34_OBSERVATION|' in line and 'GELua.nsjtP34Terrain.P34' in line)
        prefix=native.split('P34_OBSERVATION|',1)[0].replace('GELua.nsjtP34Terrain.P34',c.PRODUCER)
        self.assertEqual(c.parse(prefix+'P35I_START_PASSED|{}'),[('P35I_START_PASSED',{})])
        self.assertEqual(c.parse('Console command: '+prefix+'P35I_START_PASSED|{}'),[])
        self.assertEqual(c.parse((prefix+'P35I_START_PASSED|{}').replace(c.PRODUCER,'GELua.other.P35I')),[])

    def test_wrong_basis_scale_marker_and_positive_negative_control_fail(self):
        obj=next(o for o in self.contract['objects'] if 'rotationMatrix' in o and o['expected_columns']!=[o['rotationMatrix'][i:i+3] for i in (0,3,6)])
        cases=[]
        rows=copy.deepcopy(self.rows)
        next(r for k,r in rows if r.get('kind')=='object' and r['id']==obj['id'])['transform']['columns']=[obj['rotationMatrix'][i:i+3] for i in (0,3,6)];cases.append(rows)
        for probe,change in [('independent_negative_control',0),('independent_positive_control',10),('akina_inside',None)]:
            rows=copy.deepcopy(self.rows);next(r for k,r in rows if r.get('kind')=='probe' and r['id']==probe)['distance_m']=change;cases.append(rows)
        rows=copy.deepcopy(self.rows);rows.append(rows[-1]);cases.append(rows)
        rows=copy.deepcopy(self.rows);a=next(r for k,r in rows if r.get('kind')=='object' and 'scale' in r.get('transform',{}));a['transform']['scale']=[2,2,2];cases.append(rows)
        for rows in cases:
            with self.subTest(case=cases.index(rows)):self.assertEqual(self.result(rows)['diagnostic_verdict'],'Failed')

    def test_camera_delayed_pose_fov_quaternion_and_stability_failures(self):
        for patch in ({'fov_deg':30},{'stable_frames':1},{'readback_frame':10},{'quaternion':[0,0,0,1]},{'forward':[0,1,0]},{'source':'requested arguments'}):
            rows=copy.deepcopy(self.rows);next(r for k,r in rows if r.get('kind')=='camera').update(patch)
            with self.subTest(patch=patch):self.assertEqual(self.result(rows)['diagnostic_verdict'],'Failed')

    def test_traversal_identity_mission_jump_config_and_missing_checkpoints_fail(self):
        for field,value in [('mission_changes',1),('vehicle_changes',1),('large_position_jumps',1)]:
            rows=copy.deepcopy(self.rows);next(r for k,r in rows if r.get('kind')=='traversal')[field]=value
            self.assertEqual(self.result(rows)['diagnostic_verdict'],'Failed')
        rows=copy.deepcopy(self.rows);next(r for k,r in rows if r.get('kind')=='vehicle' and r['id']=='final')['vehicle']['id']=202
        self.assertEqual(self.result(rows)['diagnostic_verdict'],'Failed')
        rows=[(k,r) for k,r in self.rows if r.get('id')!='akagi_himeyuri_parking'];self.assertEqual(self.result(rows)['diagnostic_verdict'],'Failed')
        self.assertEqual(self.result(exit_code=1)['diagnostic_verdict'],'Failed')

    def test_actual_CLI_success_failure_and_retained_P34_branch_separate_exit(self):
        retained=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\session_diagnostic01\runtime\beamng.log')
        before=c.sha(retained)
        with tempfile.TemporaryDirectory(prefix='nsjt_p35i_test_') as d:
            d=Path(d);images=d/'images';images.mkdir()
            for i in range(4):(images/(str(i)+'.png')).write_bytes(b'SYNTHETIC_IMAGE_NOT_NATIVE')
            config=d/'contract.json';config.write_text(json.dumps(self.contract));exit_path=d/'exit.json';exit_path.write_text('{"ExitCode":0}')
            for label,log,code in [('complete',text(self.rows),0),('failed','',1),('historical',retained.read_text(encoding='utf-8-sig',errors='replace'),1)]:
                path=d/(label+'.log');path.write_text(log,encoding='utf-8');out=d/label
                p=subprocess.run([sys.executable,'-B',str(build.ROOT/'tools/p35i_collect.py'),'collect','--log',str(path),'--exit',str(exit_path),
                    '--contract',str(config),'--screenshot-root',str(images),'--output',str(out)],capture_output=True,text=True)
                self.assertEqual(p.returncode,code,p.stderr);result=c.load(out/'result.json')
                self.assertEqual(result['collection_status'],'Complete');self.assertEqual(result['native_exit'],0)
            self.assertEqual(c.sha(retained),before)
            self.assertEqual(c.load(exit_path),{'ExitCode':0})

    def test_actual_short_ray_clearance_and_intentionally_conflicting_negative_control(self):
        report=clearance.check(self.contract)
        self.assertEqual(len(report['probes']),12)
        bad=copy.deepcopy(self.contract);negative=next(p for p in bad['probes'] if p['kind']=='negative_control')
        negative['start_m']=[10000,-10000,105]
        with self.assertRaisesRegex(ValueError,'ambiguous'):clearance.check(bad)


if __name__=='__main__':unittest.main()
