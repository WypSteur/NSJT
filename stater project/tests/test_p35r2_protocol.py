"""Independent successor: actual frozen evidence plus labelled synthetic logs."""
import copy,hashlib,json,math,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import p35r2_contract as contract
import p35r2_collect as collector

def fixture(c):
    """Full synthetic protocol; not native resource/contact acceptance."""
    rows=[];screens=[]
    def obs(r):rows.append(('P35R2_OBSERVATION',r))
    obs({'kind':'context','id':'world','mission':c['mission'],'forest_managers':1,'terrain_blocks':0,
         'ground_planes':0,'native_forest_placement_count':69337})
    for r in c['objects']:
        a={'kind':'object','id':r['id'],'found':True,'class':r['class'],'transform':{}}
        for key in ('position','scale'):
            if key in r:a['transform'][key]=copy.deepcopy(r[key])
        if 'rotationMatrix' in r:a['transform']['columns']=copy.deepcopy(r['expected_columns'])
        for key in ('shapeName','collisionType'):
            if key in r:a[key]=r[key]
        obs(a)
    for r in c['materials']:obs(dict(r,kind='material',found=True))
    for r in c['forest_types']:obs(dict(r,kind='forest_type',found=True))
    for r in c['forest_witnesses']:
        obs({'kind':'forest_witness','id':r['id'],'found':True,'matches':1,'canonical_type':r['canonical_type'],
             'shapeFile':r['shapeFile'],'position_m':r['position_m'],'scale':r['scale'],'columns':r['expected_columns']})
    # Replay actual frozen ray readbacks, changing provenance to this explicit
    # synthetic fixture and adding the exact independently stated API arguments.
    native=contract.parse_frozen((contract.NATIVE/'runtime/beamng.log').read_text(errors='replace'))
    indexed={(r['id'],r['method']):r for m,r in native if m=='P35RR_OBSERVATION' and r.get('kind')=='ray'}
    physics={r['id']:r for r in c['physics_expectations']}
    for q in c['ray_queries']:
        for method in c['ray_methods']:
            r=copy.deepcopy(indexed[(q['id'],method)])
            r['arguments']=({'api':'castRayStatic','direction':[0,0,1 if q['end_m'][2]>q['start_m'][2] else -1],'max_distance_m':10}
              if method=='physics' else {'api':'castRay','includeTerrain':False,'renderGeometry':method=='game_render'})
            if method=='physics':r.update(expected_classification=physics[q['id']]['classification'],classification=physics[q['id']]['classification'],matched=True)
            obs(r)
    for group in c['precheck_groups']:obs({'kind':'precheck','id':group,'status':'Passed','passed':True})
    vehicle={'id':101,'jbeam':c['vehicle_model'],'partConfig':c['vehicle_configuration'],
             'position':copy.deepcopy(c['checkpoints'][0]['position_m'])}
    obs({'kind':'vehicle','id':'initial','vehicle':copy.deepcopy(vehicle),'elapsed_s':0})
    rows.append(('P35R2_START_PASSED',{'registration_only':True}))
    # Explicit synthetic motion along checkpoint chords, at <=30 m/s. This is
    # collector coverage only, not proof these chords follow native roads.
    elapsed=0
    for p in c['checkpoints']:
        start=vehicle['position'];steps=max(1,math.ceil(math.dist(start,p['position_m'])/30))
        for step in range(1,steps+1):
            elapsed+=1
            vehicle['position']=[a+(b-a)*step/steps for a,b in zip(start,p['position_m'])]
            obs({'kind':'vehicle','id':'sample','vehicle':copy.deepcopy(vehicle),'elapsed_s':elapsed})
        obs({'kind':'checkpoint','id':p['id'],'position_m':copy.deepcopy(vehicle['position']),'vehicle_id':101,'elapsed_s':elapsed})
    for i,v in enumerate(c['views']):
        fov=(v['min_fov_deg']+v['max_fov_deg'])/2
        camera={'kind':'camera','id':v['id'],'position_m':v['position_m'],'forward':v['forward'],
          'quaternion':[-math.sqrt(.5),0,0,math.sqrt(.5)],'fov_deg':fov,'applied_frame':100+i*10,'readback_frame':106+i*10,
          'stable_frames':3,'source':'core_camera.finalCameraData'}
        obs(camera);rows.append(('P35R2_VIEW_READY',{'id':v['id']}))
        payload=('SYNTHETIC_IMAGE_NOT_NATIVE_'+v['id']).encode();path='screenshots/'+v['id']+'.png'
        image={'kind':'camera_image','id':v['id'],'path':path,'job_id':i+1,'run_id':'synthetic'+str(i),'phase':'done','result':0,
          'source':'screenshot.getScreenshotJobsSnapshotJson/onScreenshotAllDone','ready_frame':106+i*10,'saved_frame':108+i*10,
          'camera':{'position_m':v['position_m'],'forward':v['forward'],'fov_deg':fov},'bytes':len(payload)}
        obs(image);rows.append(('P35R2_IMAGE_RECORDED',{'id':v['id'],'path':path}))
        screens.append({'virtual_path':path,'path':v['id']+'.png','sha256':hashlib.sha256(payload).hexdigest(),'bytes':len(payload),'payload':payload})
    obs({'kind':'camera_return','id':'vehicle','action':'Camera only; no vehicle placement'})
    obs({'kind':'vehicle','id':'final','vehicle':copy.deepcopy(vehicle),'elapsed_s':elapsed+1})
    obs({'kind':'traversal','id':'final','mission_changes':0,'vehicle_changes':0,'vehicle_resets':0,
         'large_position_jumps':0,'elapsed_s':elapsed+1,'checkpoints':len(c['checkpoints'])})
    rows.append(('P35R2_CAPTURE_COMPLETE',{}));return rows,screens

def text(rows):return '\n'.join(f'{i}.000|I|{collector.PRODUCER}| {m}|'+json.dumps(r) for i,(m,r) in enumerate(rows,1))

class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config=contract.load(contract.OUT/'contract.json');cls.receipt=contract.load_verified_receipt()
        cls.base_rows,cls.screens=fixture(cls.config)
    def evaluate(self,rows=None,config=None,exit_code=0,screens=None):
        return collector.evaluate(text(rows if rows is not None else self.base_rows),config or self.config,exit_code,self.screens if screens is None else screens)
    def mutated(self,kind,field,value,identity=None):
        rows=copy.deepcopy(self.base_rows)
        next(r for _,r in rows if r.get('kind')==kind and (identity is None or r.get('id')==identity))[field]=value
        return rows
    def test_raw_evidence_exact_pattern_and_no_retroactive_driving(self):
        self.assertEqual(len(self.receipt['finite_expectations']),20);self.assertEqual(self.receipt['native_ray_records'],60)
        self.assertEqual(set(self.receipt['observed_z0_query_ids']),contract.Z0_IDS)
        self.assertTrue(self.receipt['historical_integrated_STOP_retained']);self.assertEqual(self.receipt['historical_driving_acceptance'],'Not tested')
        classes=[e['classification'] for e in self.receipt['physics_expectations']]
        self.assertEqual(classes.count('observed_z0_query_behavior'),4);self.assertEqual(classes.count('ordinary_finite_match'),16)
    def test_complete_full_synthetic_success_retains_unknown_physics_and_visuals(self):
        result=self.evaluate();self.assertEqual(result['diagnostic_verdict'],'PassedAutomatedEvidence',result['failures'])
        self.assertEqual(result['full_acceptance'],'UnknownPendingHumanReview');self.assertEqual(result['planar_wheel_contact'],'Not tested')
        self.assertEqual(result['exact_physical_equivalence'],'Unknown');self.assertEqual(len(result['image_associations']),4)
    def test_source_world_and_forest_and_plane_mismatch_refuse(self):
        for kind,field,value,identity in [('object','found',False,'p35_akina_terrain_planar_v1'),
          ('forest_witness','columns',[[1,0,0],[0,1,0],[0,0,1]],None),('forest_witness','scale',float('nan'),None),
          ('context','ground_planes',1,None),('context','native_forest_placement_count',18,None)]:
            with self.subTest(kind=kind,field=field):self.assertEqual(self.evaluate(self.mutated(kind,field,value,identity))['diagnostic_verdict'],'Failed')
        rows=copy.deepcopy(self.base_rows);obj=next(r for _,r in rows if r.get('kind')=='object' and 'columns' in r['transform'])
        obj['transform']['columns']=[[1,0,0],[0,1,0],[0,0,1]]
        self.assertEqual(self.evaluate(rows)['diagnostic_verdict'],'Failed')
    def test_forged_contract_cannot_redefine_source_or_finite_or_physics(self):
        for section in ('objects','forest_witnesses','finite_expectations','physics_expectations'):
            c=copy.deepcopy(self.config)
            if section=='objects':c[section][0]['position']=[0,0,0]
            elif section=='forest_witnesses':c[section][0]['expected_columns']=[[1,0,0],[0,1,0],[0,0,1]]
            else:c[section][0]['hit']=not c[section][0]['hit']
            with self.subTest(section=section),self.assertRaises(ValueError):self.evaluate(config=c)
    def test_finite_point_normal_flags_and_miss_regressions_refuse(self):
        for field,value in [('point_m',[0,0,0]),('normal',[0,0,-1]),('normal',[0,float('nan'),1]),('arguments',{'api':'castRay','includeTerrain':True,'renderGeometry':False}),('hit',False)]:
            rows=copy.deepcopy(self.base_rows);ray=next(r for _,r in rows if r.get('kind')=='ray' and r['method']=='game_collision' and r['hit'])
            ray[field]=value
            self.assertEqual(self.evaluate(rows)['diagnostic_verdict'],'Failed')
    def test_unrecognized_physics_hit_missing_z0_and_direction_changes_refuse(self):
        for identity,field,value in [('zero_far_a','hit',False),('zero_above_only','hit',True),('zero_far_b','distance_m',4),('zero_far_a_reverse','distance_m',5)]:
            rows=copy.deepcopy(self.base_rows);ray=next(r for _,r in rows if r.get('kind')=='ray' and r['method']=='physics' and r['id']==identity);ray[field]=value
            self.assertEqual(self.evaluate(rows)['diagnostic_verdict'],'Failed')
        rows=copy.deepcopy(self.base_rows);ray=next(r for _,r in rows if r.get('kind')=='ray');ray['arguments']['direction']=[0,0,1]
        self.assertEqual(self.evaluate(rows)['diagnostic_verdict'],'Failed')
    def test_missing_controls_failed_precheck_STOP_and_incomplete_exit_refuse(self):
        for rows in ([p for p in self.base_rows if not(p[1].get('kind')=='ray' and p[1].get('id')=='zero_far_b')],
                     self.mutated('precheck','status','Failed','physics_pattern'),self.base_rows[:-1],self.base_rows+[('P35R2_STOP',{})]):
            self.assertEqual(self.evaluate(rows)['diagnostic_verdict'],'Failed')
        self.assertEqual(self.evaluate(exit_code=1)['diagnostic_verdict'],'Failed')
    def test_receipt_hash_pins_substitution_and_staleness_refuse(self):
        forged=copy.deepcopy(self.receipt);forged['physics_expectations'][0]['distance_m']=4
        with patch.object(contract,'load',return_value=forged):
            with self.assertRaises(ValueError):contract.load_verified_receipt()
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Exact versioned'):contract.load_verified_receipt(Path(d)/'receipt.json')
        with patch.object(contract,'ANCHORS',{Path(__file__):'0'*64}):
            with self.assertRaisesRegex(ValueError,'Stale/substituted evidence anchor'):contract.make_receipt()
    def test_screenshot_association_missing_wrong_file_pose_or_job_refuse(self):
        for field,value in [('path','screenshots/unrelated.png'),('bytes',1),('job_id',2),('saved_frame',0),('camera',{'position_m':[0,0,0],'forward':[0,0,-1],'fov_deg':65})]:
            self.assertEqual(self.evaluate(self.mutated('camera_image',field,value))['diagnostic_verdict'],'Failed')
        self.assertEqual(self.evaluate(screens=[])['diagnostic_verdict'],'Failed')
    def test_changed_disposition_labels_and_image_saved_marker_refuse(self):
        for field,value in [('classification','ordinary_finite_match'),('expected_classification','ordinary_finite_match'),('matched',False)]:
            rows=copy.deepcopy(self.base_rows);next(r for _,r in rows if r.get('kind')=='ray' and r['method']=='physics' and r['id']=='zero_far_a')[field]=value
            self.assertEqual(self.evaluate(rows)['diagnostic_verdict'],'Failed')
        self.assertEqual(self.evaluate([p for p in self.base_rows if p[0]!='P35R2_IMAGE_RECORDED'])['diagnostic_verdict'],'Failed')
        rows=copy.deepcopy(self.base_rows);marker=next(p for p in rows if p[0]=='P35R2_IMAGE_RECORDED');rows.remove(marker);rows.append(marker)
        self.assertEqual(self.evaluate(rows)['diagnostic_verdict'],'Failed')
    def test_motion_samples_position_time_identity_and_checkpoint_ties_refuse(self):
        cases=[]
        cases.append([p for p in self.base_rows if not(p[1].get('kind')=='vehicle' and p[1].get('id')=='sample')])
        for field,value in [('position',[float('nan'),0,0]),('position',[0,0,0]),('id',202),('partConfig','other.pc')]:
            rows=copy.deepcopy(self.base_rows)
            next(r for _,r in rows if r.get('kind')=='vehicle' and r.get('id')=='sample')['vehicle'][field]=value
            cases.append(rows)
        rows=copy.deepcopy(self.base_rows)
        next(r for _,r in rows if r.get('kind')=='vehicle' and r.get('id')=='sample')['elapsed_s']=0
        cases.append(rows)
        cases.append(self.mutated('checkpoint','elapsed_s',.5))
        rows=copy.deepcopy(self.base_rows)
        next(r for _,r in rows if r.get('kind')=='checkpoint')['position_m'][0]+=1
        cases.append(rows)
        rows=copy.deepcopy(self.base_rows)
        next(r for _,r in rows if r.get('kind')=='vehicle' and r.get('id')=='final')['vehicle']['position']=[0,0,0]
        cases.append(rows)
        for i,rows in enumerate(cases):
            with self.subTest(case=i):self.assertEqual(self.evaluate(rows)['diagnostic_verdict'],'Failed')
    def test_source_ray_groups_before_start_and_views_after_arrival_required(self):
        for kind in ('context','object','material','forest_type','forest_witness','ray','precheck'):
            rows=copy.deepcopy(self.base_rows)
            item=next(p for p in rows if p[1].get('kind')==kind);rows.remove(item)
            rows.insert(next(i for i,p in enumerate(rows) if p[0]=='P35R2_START_PASSED')+1,item)
            with self.subTest(kind=kind):self.assertEqual(self.evaluate(rows)['diagnostic_verdict'],'Failed')
        rows=copy.deepcopy(self.base_rows)
        camera=next(p for p in rows if p[1].get('kind')=='camera');rows.remove(camera)
        rows.insert(next(i for i,p in enumerate(rows) if p[1].get('kind')=='checkpoint'),camera)
        self.assertEqual(self.evaluate(rows)['diagnostic_verdict'],'Failed')
    def test_no_old_execution_imports_and_frozen_integrated_stays_STOP(self):
        for path in ('p35r2_contract.py','p35r2_collect.py'):
            code=(ROOT/'tools'/path).read_text()
            self.assertNotIn('import p35ri',code);self.assertNotIn('import p35rr',code)
        result=collector.evaluate(contract.STOP_LOG.read_text(errors='replace'),self.config,0,[])
        self.assertEqual(result['diagnostic_verdict'],'Failed');self.assertNotEqual(result['full_acceptance'],'Passed')
    def test_actual_collector_CLI_success_failure_and_error_keep_exit_separate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);images=root/'screenshots';images.mkdir();manifest=[]
            for r in self.screens:
                path=images/Path(r['path']).name;path.write_bytes(r['payload']);manifest.append({k:v for k,v in dict(r,path=str(path)).items() if k!='payload'})
            m=root/'images.json';m.write_text(json.dumps(manifest));exit_file=root/'exit.json';exit_file.write_text('{"ExitCode":0}')
            missing_motion=[p for p in self.base_rows if not(p[1].get('kind')=='vehicle' and p[1].get('id')=='sample')]
            for label,raw,expected in [('good',text(self.base_rows),0),('failed','',1),('missing_motion',text(missing_motion),1)]:
                log=root/(label+'.log');log.write_text(raw);out=root/label
                p=subprocess.run([sys.executable,'-B',str(ROOT/'tools/p35r2_collect.py'),'collect','--log',str(log),'--exit',str(exit_file),
                  '--contract',str(contract.OUT/'contract.json'),'--evidence-receipt',str(contract.OUT/'evidence_receipt.json'),
                  '--screenshot-root',str(images),'--screenshot-manifest',str(m),'--output',str(out)],capture_output=True,text=True)
                self.assertEqual(p.returncode,expected,p.stderr)
                result=contract.load(out/'result.json');self.assertEqual(result['native_exit'],0)
            manifest[0]['sha256']='0'*64;m.write_text(json.dumps(manifest))
            error=collector.collect(root/'good.log',exit_file,contract.OUT/'contract.json',images,root/'error',contract.OUT/'evidence_receipt.json',m)
            self.assertEqual(error['collection_status'],'Error');self.assertEqual(error['diagnostic_verdict'],'Unknown')

if __name__=='__main__':unittest.main()
