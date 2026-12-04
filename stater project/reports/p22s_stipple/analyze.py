"""Read completed source/build/cache evidence; write only this ignored report dir."""
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from p22s_observe import lua_fragment

BUILD=ROOT/'build/p22r/release01'
INSTALL=Path('D:/SteamLibrary/steamapps/common/BeamNG.drive')
PROFILE=Path('C:/Users/WypSteur/BeamNG_P22R/carg01/current')
OUT=Path(__file__).parent
NS={'c':'http://www.collada.org/2005/11/COLLADASchema'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def file_record(p):
    data=p.read_bytes()
    return {'path':str(p),'bytes':len(data),'sha256':sha(data)}

meta=json.loads((BUILD/'manifest.json').read_text())
result={'schema':'nsjt-p22s-stipple-source-1','runtime_launched':False,
    'status':'Observed static/source/cache evidence; active native detail and cause Unknown',
    'accepted_package':file_record(BUILD/'japan_p22_canonical.zip'),'pilots':[],
    'installed_API_evidence':[],'engine_created_cache':[]}
for pilot,c in meta['source_consumers'].items():
    row=next(x for x in meta['mesh_comparisons'] if x['pilot']==pilot)
    with zipfile.ZipFile(c['archive']) as z:data=z.read(c['shape_member'])
    derived=(BUILD/row['output']).read_bytes()
    root=ET.fromstring(data)
    nodes=[{'name':n.get('name'),'id':n.get('id'),
        'child_node_count':len(n.findall('c:node',NS)),
        'geometry_instances':[g.attrib for g in n.findall('c:instance_geometry',NS)],
        'matrix_text':[m.text for m in n.findall('c:matrix',NS)]}
        for n in root.findall('.//c:visual_scene//c:node',NS)]
    material=next(x for x in meta['derivative_materials'] if x['pilot']==pilot)
    instances=[x['generated'] for x in meta['derivative_instances'] if x['pilot']==pilot]
    result['pilots'].append({'pilot':pilot,'source_archive':c['archive'],
        'source_member':c['shape_member'],'source_DAE_sha256':sha(data),
        'derivative_DAE_sha256':sha(derived),'source_detail_nodes':nodes,
        'original_material':material['source'],'generated_material':material['generated'],
        'generated_instances':instances,'native_detail_threshold_units':'Unknown from static suffixes alone'})

for name,ranges in [
    ('lua/ge/extensions/mcp/tools/camera.lua',[[46,56]]),
    ('lua/ge/extensions/core/camera.lua',[[1811,1817],[1846,1848],[1871,1877],[2139,2150]]),
    ('lua/ge/extensions/editor/objectScreenSizeViz.lua',[[40,46],[83,86],[109,122]]),
    ('lua/ge/extensions/editor/shapeEditor.lua',[[477,499]]),
    ('lua/ge/extensions/editor/materialEditor.lua',[[1419,1424],[2518,2525]])]:
    p=INSTALL/name; lines=p.read_text().splitlines();rec=file_record(p)
    rec['excerpts']=[{'first_line':a,'last_line':b,'text':'\n'.join(lines[a-1:b])} for a,b in ranges]
    result['installed_API_evidence'].append(rec)

result['DDS_payloads']=[]
for p in sorted((BUILD/'levels/japan_p22_canonical/art/canonical/texture').glob('*.dds')):
    rec=file_record(p)
    with Image.open(p) as image:
        rec.update(size=image.size,mode=image.mode,rgba_extrema=image.convert('RGBA').getextrema())
    result['DDS_payloads'].append(rec)
temp=PROFILE/'temp/levels/japan_p22_canonical/art'
for p in sorted(temp.rglob('*')):
    if p.is_file() and (p.suffix=='.cdae' or '.imposter' in p.name):
        rec=file_record(p)
        if p.suffix=='.dds':
            with Image.open(p) as image:
                rec.update(size=image.size,mode=image.mode,rgba_extrema=image.convert('RGBA').getextrema())
        result['engine_created_cache'].append(rec)
(OUT/'source_native_evidence.local.json').write_text(json.dumps(result,indent=2)+'\n')
names=[x['generated']['name'] for x in meta['derivative_instances']+meta['source_control']['instances']]
(OUT/'observation_fragment.lua').write_text(lua_fragment(names))
print(json.dumps({'pilot_count':len(result['pilots']),'cache_files':len(result['engine_created_cache']),
    'DDS_payloads':[(x['path'].split('/')[-1],x['rgba_extrema']) for x in result['DDS_payloads']],
    'cache':[(Path(x['path']).name,x.get('size'),x.get('rgba_extrema')) for x in result['engine_created_cache']],
    'output':str(OUT/'source_native_evidence.local.json')},indent=2))
