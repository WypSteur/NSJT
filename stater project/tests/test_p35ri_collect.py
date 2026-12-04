"""New protocol regressions. Synthetic log records are never native acceptance."""
import copy,json,math,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p35ri_collect as c

ROOT=Path(__file__).resolve().parents[1]
DATA=Path(r'D:\NotSoJapanToge_Geodata')

def expected(source,yaw):
    # Test-side explicit mathematical multiplication, not collector helper.
    angle=math.radians(yaw);co,si=math.cos(angle),math.sin(angle)
    R=[[co,-si,0],[si,co,0],[0,0,1]]
    return [[sum(R[i][k]*source[j*3+k] for k in range(3)) for i in range(3)] for j in range(3)]

def config():
    source=[.2,.8,-.4,-.7,.3,.6,.6,.1,.7];yaw=-32.
    basis=expected(source,yaw)
    return {'schema':c.SCHEMA,'mission':c.MISSION,'static_forest_placements':69337,
      'vehicle_model':'vivace','vehicle_configuration':'vehicles/vivace/vivace_s410q_dct.pc',
      'objects':[{'id':'source_object','class':'TSStatic','position':[1,2,3],'scale':[2,.5,3],
         'rotationMatrix':[v for column in basis for v in column],'expected_columns':basis,
         'basis_reference':{'kind':'source_scene','source_rotationMatrix':source,'stage_yaw_degrees':yaw,'source_ref':'akina:sourceScene:1'},
         'shapeName':'/levels/not_so_japan_toge/canonical/original.dae','collisionType':'Visible Mesh Final'}],
      'materials':[{'id':'material','mapTo':'canonical_slot','groundType':'ASPHALT_OLD'}],
      'forest_types':[{'id':'forest_'+str(i),'shapeFile':'/levels/not_so_japan_toge/forest'+str(i)+'.dae'} for i in range(35)],
      'forest_witnesses':[{'id':'witness'+str(i),'canonical_type':'forest_'+str(i),'position_m':[100+i,200,300],
          'scale':1+i*.1,'shapeFile':'/levels/not_so_japan_toge/forest'+str(i)+'.dae','source_rotationMatrix':source,
          'stage_yaw_degrees':yaw,'source_ref':'originalForest:'+str(i),'expected_columns':basis} for i in range(6)],
      'views':[{'id':stage+'_'+str(i),'stage':stage,'position_m':[i,2,100],'forward':[0,0,-1],
                'min_fov_deg':50,'max_fov_deg':80,'stable_readback_frames':3} for stage in ('akina','akagi') for i in (0,1)],
      'probes':[{'id':'probe'+str(i),'start_m':[i,0,105],'length_m':10,'expected_hit':i%2==0,'height_m':100} for i in range(12)],
      'checkpoints':[{'id':'point'+str(i),'position_m':[i*100,0,0],'radius_m':20} for i in range(3)]}

def fixture(contract):
    rows=[('P35RI_OBSERVATION',{'kind':'context','id':'world','mission':c.MISSION,'forest_managers':1,
                             'terrain_blocks':0,'native_forest_placement_count':69337})]
    def obs(row):rows.append(('P35RI_OBSERVATION',row))
    for r in contract['objects']:
        row=dict(kind='object',id=r['id'],found=True,**{'class':r['class']},transform={})
        for field in ('shapeName','collisionType'):
            if field in r:row[field]=r[field]
        for field in ('position','scale'):
            if field in r:row['transform'][field]=r[field]
        if 'expected_columns' in r:row['transform']['columns']=r['expected_columns']
        obs(row)
    for r in contract['materials']:obs(dict(r,kind='material',found=True))
    for r in contract['forest_types']:obs(dict(r,kind='forest_type',found=True))
    for r in contract['forest_witnesses']:
        obs({'kind':'forest_witness','id':r['id'],'found':True,'matches':1,'canonical_type':r['canonical_type'],
             'position_m':r['position_m'],'scale':r['scale'],'shapeFile':r['shapeFile'],'columns':r['expected_columns']})
    for r in contract['probes']:
        obs({'kind':'probe','id':r['id'],'start_m':r['start_m'],'length_m':r['length_m'],'distance_m':5 if r['expected_hit'] else 10})
    vehicle={'id':101,'jbeam':contract['vehicle_model'],'partConfig':contract['vehicle_configuration']}
    obs({'kind':'vehicle','id':'initial','vehicle':vehicle,'elapsed_s':0})
    rows.append(('P35RI_START_PASSED',{}))
    for i,r in enumerate(contract['checkpoints'],1):
        obs({'kind':'checkpoint','id':r['id'],'position_m':r['position_m'],'elapsed_s':i,'vehicle_id':101})
    for r in contract['views']:
        obs({'kind':'camera','id':r['id'],'position_m':r['position_m'],'forward':r['forward'],
             'quaternion':[-math.sqrt(.5),0,0,math.sqrt(.5)],'fov_deg':65,'applied_frame':10,'readback_frame':16,
             'stable_frames':3,'source':'core_camera.finalCameraData'})
    obs({'kind':'camera_return','id':'vehicle','action':'Camera only; no vehicle placement'})
    obs({'kind':'vehicle','id':'final','vehicle':vehicle,'elapsed_s':20})
    obs({'kind':'traversal','id':'final','mission_changes':0,'vehicle_changes':0,'large_position_jumps':0,
         'checkpoints':len(contract['checkpoints']),'elapsed_s':20})
    rows.append(('P35RI_CAPTURE_COMPLETE',{}));return rows

def text(rows):return '\n'.join(f'{i}.000|I|{c.PRODUCER}| {marker}|'+json.dumps(r) for i,(marker,r) in enumerate(rows,1))

class IntegratedRecoveryProtocol(unittest.TestCase):
    def setUp(self):self.contract=config();self.rows=fixture(self.contract)
    def result(self,rows=None,contract=None,exit_code=0,images=4):
        return c.evaluate(text(self.rows if rows is None else rows),self.contract if contract is None else contract,exit_code,[{'path':'synthetic'}]*images)
    def test_correct_synthetic_protocol_has_bounded_acceptance_only(self):
        r=self.result();self.assertEqual(r['diagnostic_verdict'],'PassedWithinReadOnlyScope')
        self.assertEqual(r['full_acceptance'],'UnknownPendingHumanReview')
        self.assertIn('serialized_chunks',r['orientation_conventions'].values())
        self.assertTrue(any('six Forest bases' in s for s in r['unknowns']))
    def test_source_proof_rejects_old_transpose_wrong_order_and_double_yaw(self):
        for mutation in ('transpose','old_left_multiply','wrong_yaw','double_yaw','missing_source'):
            cfg=copy.deepcopy(self.contract);o=cfg['objects'][0]
            if mutation=='transpose':o['rotationMatrix']=[o['rotationMatrix'][j*3+i] for i in range(3) for j in range(3)]
            elif mutation=='old_left_multiply':
                p=o['basis_reference'];source=p['source_rotationMatrix'];a=math.radians(p['stage_yaw_degrees']);co,si=math.cos(a),math.sin(a)
                R=[[co,-si,0],[si,co,0],[0,0,1]]
                o['rotationMatrix']=[sum(R[i][k]*source[k*3+j] for k in range(3)) for i in range(3) for j in range(3)]
            elif mutation=='wrong_yaw':o['basis_reference']['stage_yaw_degrees']*=-1
            elif mutation=='double_yaw':o['basis_reference']['source_rotationMatrix']=o['rotationMatrix'][:]
            else:o.pop('basis_reference')
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):c.validate_contract(cfg)
    def test_changing_both_emitted_and_expected_basis_does_not_hide_source_mismatch(self):
        cfg=copy.deepcopy(self.contract);o=cfg['objects'][0];o['expected_columns']=[[1,0,0],[0,1,0],[0,0,1]];o['rotationMatrix']=[1,0,0,0,1,0,0,0,1]
        with self.assertRaisesRegex(ValueError,'source columns'):c.validate_contract(cfg)
    def test_actual_frozen_P35I_capture_is_rejected_without_writes(self):
        retained=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35i_runtime01\session_integrated01\runtime\beamng.log')
        before=c.sha(retained);raw=retained.read_text(encoding='utf-8-sig',errors='replace')
        self.assertEqual(c.parse(raw),[])
        self.assertEqual(c.evaluate(raw,self.contract,0,[])['diagnostic_verdict'],'Failed');self.assertEqual(c.sha(retained),before)
    def test_actual_original_scene_and_old_release_matrix_are_discriminated(self):
        scene=DATA/'p35r/scene02';ledger=c.load(scene/'transformation_ledger.json');manifest=c.load(scene/'manifest.json')
        row=next(r for r in ledger if r['class']=='TSStatic' and 'rotationMatrix' in r['original_serialized_transform']
                 and abs(r['original_serialized_transform']['rotationMatrix'][1]-r['original_serialized_transform']['rotationMatrix'][3])>.1)
        archive=Path(r'D:\Initial D The Arcade Map Ports')/('gameproject_akina_day_dry.zip' if row['stage']=='akina' else 'gameproject_akagi.zip')
        member,line=row['source'].rsplit(':',1)
        with zipfile.ZipFile(archive) as original:source=json.loads(original.read(member).decode('utf-8-sig').splitlines()[int(line)-1])
        self.assertEqual(source['rotationMatrix'],row['original_serialized_transform']['rotationMatrix'])
        cfg=copy.deepcopy(self.contract);o=cfg['objects'][0];yaw=manifest['stage_placements'][row['stage']]['yaw_degrees']
        o['basis_reference']={'kind':'source_scene','source_rotationMatrix':source['rotationMatrix'],'stage_yaw_degrees':yaw,'source_ref':row['source']}
        o['expected_columns']=expected(source['rotationMatrix'],yaw);o['rotationMatrix']=row['corrected_transform']['rotationMatrix']
        c.validate_contract(cfg)
        o['rotationMatrix']=row['failed_transform']['rotationMatrix']
        with self.assertRaisesRegex(ValueError,'Emitted matrix violates'):c.validate_contract(cfg)
    def test_native_spacing_and_foreign_console_echoes(self):
        line='1.234|I|'+c.PRODUCER+'| P35RI_START_PASSED|{}'
        self.assertEqual(c.parse(line),[('P35RI_START_PASSED',{})]);self.assertEqual(c.parse('Console: '+line),[])
        self.assertEqual(c.parse(line.replace(c.PRODUCER,'GELua.other.P35RI')),[])
    def test_native_wrong_scene_basis_scale_and_source_bounds_are_rejected(self):
        for patch in ({'columns':[[1,0,0],[0,1,0],[0,0,1]]},{'scale':[1,1,1]},{'position':[0,0,0]}):
            rows=copy.deepcopy(self.rows);next(r for _,r in rows if r.get('kind')=='object')['transform'].update(patch)
            self.assertEqual(self.result(rows)['diagnostic_verdict'],'Failed')
    def test_forest_native_count_orientation_identity_scale_and_missing_reject(self):
        for field,value in [('columns',[[1,0,0],[0,1,0],[0,0,1]]),('scale',float('nan')),('matches',2),('shapeFile','other'),('position_m',[0,0,0])]:
            rows=copy.deepcopy(self.rows);next(r for _,r in rows if r.get('kind')=='forest_witness')[field]=value
            self.assertEqual(self.result(rows)['diagnostic_verdict'],'Failed')
        rows=copy.deepcopy(self.rows);rows[0][1]['native_forest_placement_count']=18
        self.assertEqual(self.result(rows)['diagnostic_verdict'],'Failed')
        self.assertEqual(self.result([p for p in self.rows if p[1].get('id')!='witness0'])['diagnostic_verdict'],'Failed')
    def test_incomplete_STOP_duplicate_protocol_and_early_checkpoint_reject(self):
        cases=[self.rows[:-1],self.rows+[('P35RI_STOP',{'reason':'test'})],self.rows+[self.rows[-1]]]
        early=copy.deepcopy(self.rows);checkpoint=next(r for r in early if r[1].get('kind')=='checkpoint');early.remove(checkpoint);early.insert(0,checkpoint);cases.append(early)
        for rows in cases:self.assertEqual(self.result(rows)['diagnostic_verdict'],'Failed')
    def test_probe_camera_vehicle_checkpoint_and_exit_failures(self):
        cases=[]
        for kind,field,value in [('probe','distance_m',10),('camera','readback_frame',10),('camera','fov_deg',30),('camera','stable_frames',1),('traversal','large_position_jumps',1),('traversal','checkpoints',0)]:
            rows=copy.deepcopy(self.rows);next(r for _,r in rows if r.get('kind')==kind)[field]=value;cases.append(rows)
        rows=copy.deepcopy(self.rows);next(r for _,r in rows if r.get('kind')=='vehicle' and r['id']=='final')['vehicle']['id']=202;cases.append(rows)
        for rows in cases:self.assertEqual(self.result(rows)['diagnostic_verdict'],'Failed')
        self.assertEqual(self.result(images=0)['diagnostic_verdict'],'Failed');self.assertEqual(self.result(exit_code=1)['diagnostic_verdict'],'Failed')
    def test_nonfinite_native_basis_and_missing_early_duplicate_camera_return_reject(self):
        rows=copy.deepcopy(self.rows);next(r for _,r in rows if r.get('kind')=='object')['transform']['columns'][0][0]=float('nan')
        self.assertEqual(self.result(rows)['diagnostic_verdict'],'Failed')
        missing=[row for row in self.rows if row[1].get('kind')!='camera_return']
        self.assertEqual(self.result(missing)['diagnostic_verdict'],'Failed')
        rows=copy.deepcopy(self.rows);entry=next(row for row in rows if row[1].get('kind')=='camera_return');rows.remove(entry);rows.insert(0,entry)
        self.assertEqual(self.result(rows)['diagnostic_verdict'],'Failed')
        rows=copy.deepcopy(self.rows);entry=next(row for row in rows if row[1].get('kind')=='camera_return');rows.insert(-1,copy.deepcopy(entry))
        self.assertEqual(self.result(rows)['diagnostic_verdict'],'Failed')
        # Structural guard only: this does not claim Lua engine execution.
        helper=(ROOT/'tools/nsjtP35RIntegrated.lua').read_text()
        self.assertIn('not finite(a[i]) or not finite(b[i])',helper)
        self.assertIn("value==value and math.abs(value)~=math.huge",helper)
        self.assertIn('if not cameraReturned then return stop',helper)
    def test_actual_integrated_contract_and_full_forest_witness_uniqueness(self):
        release=DATA/'p35r/integrated01';cfg=c.load(release/'diagnostic_contract.json');c.validate_contract(cfg)
        self.assertEqual(len(cfg['objects']),2410);self.assertEqual(len(cfg['materials']),134)
        self.assertEqual(len(cfg['forest_types']),35);self.assertEqual(len(cfg['forest_witnesses']),6)
        result=c.evaluate(text(fixture(cfg)),cfg,0,[{'path':'SYNTHETIC_NOT_NATIVE'}]*4)
        self.assertEqual(result['diagnostic_verdict'],'PassedWithinReadOnlyScope',result['failures'])
        with zipfile.ZipFile(release/'not_so_japan_toge.zip') as z:
            all_items=[json.loads(line) for n in z.namelist() if n.endswith('.forest4.json') for line in z.read(n).splitlines() if line.strip()]
            self.assertEqual(len(all_items),69337)
            definitions=json.loads(z.read('levels/not_so_japan_toge/art/forest/managedItemData.json'))
            for w in cfg['forest_witnesses']:
                matches=[r for r in all_items if r['type']==w['canonical_type'] and math.dist(r['pos'],w['position_m'])<.02]
                self.assertEqual(len(matches),1,w['id']);self.assertEqual(matches[0]['scale'],w['scale'])
                self.assertEqual(definitions[w['canonical_type']]['shapeFile'],w['shapeFile'])
                for native,expected_col in zip([matches[0]['rotationMatrix'][i:i+3] for i in (0,3,6)],w['expected_columns']):
                    self.assertTrue(c.close(native,expected_col,1e-12))
    def test_actual_CLI_synthetic_success_and_failure_preserve_exit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);images=root/'screens';images.mkdir()
            for i in range(4):(images/(str(i)+'.png')).write_bytes(b'SYNTHETIC_NOT_GAME_SCREENSHOT')
            contract=root/'contract.json';contract.write_text(json.dumps(self.contract));exit_file=root/'exit.json';exit_file.write_text('{"ExitCode":0}')
            for label,raw,code in [('good',text(self.rows),0),('bad','',1)]:
                log=root/(label+'.log');log.write_text(raw)
                p=subprocess.run([sys.executable,'-B',str(ROOT/'tools/p35ri_collect.py'),'collect','--log',str(log),'--exit',str(exit_file),'--contract',str(contract),'--screenshot-root',str(images),'--output',str(root/label)],capture_output=True,text=True)
                self.assertEqual(p.returncode,code,p.stderr);self.assertEqual(c.load(root/label/'result.json')['native_exit'],0)

if __name__=='__main__':unittest.main()
