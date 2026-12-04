"""Independent read-only P2.4R review; writes only this QA directory."""
import hashlib
import json
import pathlib
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from p24r_contracts import interpret_terrain, readiness, SOURCE_MISSION, SOURCE_TERRAIN

checks = []
def check(name, condition, detail=None):
    checks.append({'name':name, 'passed':bool(condition), 'detail':detail})
    if not condition:
        raise AssertionError(name)
def load(path):
    return json.loads(pathlib.Path(path).read_text(encoding='utf-8-sig'))
def sha(path):
    return hashlib.file_digest(pathlib.Path(path).open('rb'), 'sha256').hexdigest()

terrain = load(ROOT / 'reports/p24r_terrain/terrain_evidence.json')
environment = load(ROOT / 'reports/p24r_environment/evidence.json')
source = pathlib.Path(terrain['source']['path'])
check('original Akina SHA matches accepted pin', sha(source) == terrain['source']['sha256'])
with zipfile.ZipFile(source) as z:
    defs = terrain['terrain_definitions']
    check('terrain definitions exact source bytes', hashlib.sha256(z.read(defs['member'])).hexdigest() == defs['sha256'])
    original = json.loads(z.read(defs['member']))
    check('both distinct diffuse paths share original identity', len(original)==2 and len({x['diffuseMap'] for x in original.values()})==2 and len({x['internalName'] for x in original.values()})==1 and len({x['persistentId'] for x in original.values()})==1)
    check('terrain payload remains original hash', hashlib.sha256(z.read(terrain['terrain_binary']['member'])).hexdigest()==terrain['terrain_binary']['sha256'])
    check('source terrain single ASPHALT lookup', terrain['terrain_binary']['material_names']==['ASPHALT'] and terrain['terrain_binary']['layer_histogram']=={'0':65536})

installed = terrain['installed_readonly_evidence']
check('terrain API evidence current installed hashes', all(sha(r['path'])==r['sha256'] for r in installed), len(installed))
check('environment API evidence current installed hashes', all(sha(r['file'])==r['sha256'] for r in environment['installed_api_evidence']), len(environment['installed_api_evidence']))
historic = terrain['historical_runtime']
check('historical source runtime log preserved', sha(historic['path'])==historic['sha256'])
check('historic collision documented without inferred winner', 'Internal name collision' in str(historic) and '0.40.4' in historic['version_scope'])
lua = (ROOT / 'tools/nsjtP24rTerrainReference.lua').read_text()
wrapper = (ROOT / 'tools/p24r_native_reference.ps1').read_text()
runtime = (ROOT / 'tools/p24r_reference_runtime.py').read_text()
check('logger direct selected TerrainBlock object not global inference', 'terrain:getMaterial(i)' in lua and 'selectedMaterials' in lua and 'getDiffuseMap' in lua)
check('logger supported mission and resource guards', SOURCE_MISSION in lua and SOURCE_TERRAIN in lua and '#ids ~= 1' in lua)
check('logger manual single capture only', 'if captured then' in lua and 'captured = true' in lua and 'M.capture = capture' in lua and 'onUpdate' not in lua and 'onClientStartMission' not in lua)
forbidden = ('findOrCreate(', 'getOrCreatePersistentID(', ':setField(', ':setDiffuseMap(', 'editor.initialize(', 'editor.loadLevel(', 'saveLevel(')
check('logger no identified mutation/editor API', not any(x in lua for x in forbidden))
check('reference consumes budget before staging or game start', wrapper.index('$plan.launch_budget.$Phase=0') < wrapper.index('[IO.File]::Copy($plan.source.path') < wrapper.index('Start-Process -FilePath'))
check('wrapper ValidateOnly exits before profile mutation', wrapper.index('if ($ValidateOnly)') < wrapper.index('New-Item -ItemType Directory -Path $session'))
check('reference preflight requires reviewed actual bootstrap', 'prior_bootstrap(p)' in runtime and 'Bootstrap coordinator evidence review required' in (ROOT/'tools/p21b_runtime.py').read_text())
check('no full-stage or canonical package in original reference', "'canonical_package':None" in runtime and "'production_candidate':False" in runtime)
check('protected snapshot prior to staging', wrapper.index("'protected_before.local.json'" ) < wrapper.index('[IO.File]::Copy($plan.source.path'))

def obs(diffuse):
    return {'mission':SOURCE_MISSION,'terrain':{'terrainFile':SOURCE_TERRAIN,'materialCount':1},'selectedMaterials':[{'nativeZeroBasedIndex':0,'material':{'className':'TerrainMaterial','internalName':'ASPHALT','groundmodelName':'ASPHALT','diffuseMap':diffuse}}]}
check('global registry alone cannot pass terrain interpretation', interpret_terrain({'registeredDefinitions':list(original.values())})['status']=='Unknown')
for path in [x['diffuseMap'] for x in original.values()]:
    result = interpret_terrain(obs(path))
    check('direct source variant differentiated: '+path, result['status']=='Observed direct TerrainBlock material fields' and result['dry_freeroam_ready'] is False and result['native_contact_verified'] is False)
check('unknown normalized/fallback material stays Unknown', interpret_terrain(obs('/unknown/fallback.dds'))['status']=='Unknown')
check('readiness cannot release canonical package or native acceptance', readiness()['canonical_package_released'] is False and readiness()['dry_freeroam_technical_candidate']['status'].startswith('Blocked'))

seed = load(ROOT/'build/p23_roads/release01/pair/registry.json')
current = load(ROOT/'build/p24_akina/release02/registry.json')
resources = {r['canonical_id']:r for r in current['resources']}
without_aliases=lambda r:{k:v for k,v in r.items() if k!='source_aliases'}
check('accepted P23 canonical resource identities unchanged in P24', all(without_aliases(resources.get(v['canonical_id'],{}))==without_aliases(v) and set(v['source_aliases']).issubset(resources[v['canonical_id']]['source_aliases']) for v in seed['resources']), len(seed['resources']))
sources={r['source_id']:r for r in current['sources']}
check('accepted P23 source-to-canonical identities unchanged in P24', all(sources.get(v['source_id'],{}).get('canonical_id')==v['canonical_id'] for v in seed['sources']), len(seed['sources']))
check('complete-stage package remains blocked, no ZIP released', (ROOT/'build/p24_akina/release02/NOT_RUNTIME_READY.txt').exists() and not list((ROOT/'build/p24_akina/release02').glob('*.zip')))
plan = load(ROOT/'reports/p24r_runtime01/plan.local.json')
check('frozen plan has no approvals or remaining launch budgets', not any(plan['authorization'].values()) and not any(plan['launch_budget'].values()) and plan['approval_record'] is None)
check('fresh isolated target absent after validation only', not pathlib.Path(plan['profile']).exists())
check('frozen logger SHA matches reviewed file', sha(ROOT/'tools/nsjtP24rTerrainReference.lua')==plan['logger']['sha256']=='dc3b55e424d9abb01b4428e93469a7f3e3e75c29ab0e862c9efbcc38b8391192')
check('read-only wrapper validation output confirms no stage or start', 'Read-only validation only; no profile/session/staging/game start.' in (pathlib.Path(__file__).parent/'validate_only.txt').read_text(encoding='utf-8-sig'))

report = {'schema':'p24r-independent-qa-1','date':'2026-11-13','checks':checks,'passed':sum(x['passed'] for x in checks),'total':len(checks),'runtime_launched':False,'runtime_staged':False,'native_Lua_execution':'Unknown / not executed','effective_ASPHALT_selection':'Unknown / native reference required','full_stage_readiness':'Blocked'}
(pathlib.Path(__file__).parent/'static_review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='checks'},indent=2))
