"""Independent direct XML/source-scene review of bounded circle hypotheses."""
from pathlib import Path
import hashlib
import json
import math
import xml.etree.ElementTree as ET
import zipfile
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
NS={'c':'http://www.collada.org/2005/11/COLLADASchema'}

def run():
    evidence=json.loads((ROOT/'reports/p25r_circles/final01/evidence.local.json').read_text())
    checks={};stats=[]
    def check(k,v):checks[k]=bool(v)
    for stage,key in [('akina','gameproject_akina_day_dry'),('akagi','gameproject_akagi')]:
        with zipfile.ZipFile(ROOT.parent/'Initial D The Arcade Map Ports'/(key+'.zip')) as z:
            members={n.lower():n for n in z.namelist()}
            records={}
            for member in z.namelist():
                if member.endswith('items.level.json'):
                    for n,line in enumerate(z.read(member).decode('utf-8-sig').splitlines(),1):
                        if line.strip():records[member+':'+str(n)]=json.loads(line)
            selected={k:v for k,v in records.items() if v['class']=='TSStatic' and 'distantview' in v.get('shapeName','').lower()}
            given=[r for r in evidence['candidates'] if r['stage']==stage and r['family']=='distant_view']
            check(stage+'_four_source_instances_not_invented_three',len(selected)==len(given)==4 and set(selected)=={r['source_reference'] for r in given})
            check(stage+'_distant_scene_flags_and_source_names_exact',all(selected[r['source_reference']]['shapeName']==r['source_shape'] and all(selected[r['source_reference']].get(f)==r.get(f) for f in ['isRenderEnabled','hidden','collisionType','scale','rotationMatrix']) for r in given))
            contract=evidence['stages'][stage]['source_bigmap_controller_contract']
            payload=z.read(members[contract['member'].lower()]); lines=payload.decode('utf-8-sig').splitlines()
            check(stage+'_source_controller_map_swap_exact_quoted_lines',hashlib.sha256(payload).hexdigest()==contract['sha256'] and all(lines[r['line']-1]==r['text'] for r in contract['lines']))
            for mesh in [r for r in evidence['meshes'] if r['stage']==stage and 'distantview' in r['source_member']]:
                payload=z.read(members[mesh['source_member'].lower()]);doc=ET.fromstring(payload)
                unit=doc.find('c:asset/c:unit',NS);up=doc.find('c:asset/c:up_axis',NS)
                check(mesh['source_member']+'_source_Z_up_metre',unit.attrib.get('meter')=='1' and up.text=='Z_UP')
                radii=[]
                for geometry in doc.findall('.//c:geometry',NS):
                    g=geometry.find('c:mesh',NS)
                    for v in g.findall('c:vertices/c:input',NS):
                        if v.attrib['semantic']!='POSITION':continue
                        src=next(s for s in g.findall('c:source',NS) if '#'+s.attrib['id']==v.attrib['source'])
                        accessor=src.find('c:technique_common/c:accessor',NS)
                        array=next(a for a in src.findall('c:float_array',NS) if '#'+a.attrib['id']==accessor.attrib['source'])
                        values=[float(x) for x in array.text.split()];stride=int(accessor.attrib['stride']);offset=int(accessor.attrib.get('offset','0'))
                        for i in range(int(accessor.attrib['count'])):
                            x,y,z0=values[offset+i*stride:offset+i*stride+3];radii.append(math.hypot(x,y))
                check(mesh['source_member']+'_authored_positions_cylindrical_shell',bool(radii) and 3997<min(radii)<max(radii)<3998)
                stats.append({'source':mesh['source_member'],'source_position_count':len(radii),'source_min_radius':min(radii),'source_max_radius':max(radii)})
    check('report_causation_remains_Unknown','Unknown' in evidence['status'] and all('Unknown' in v['source_circle_causation'] for v in evidence['stages'].values()))
    result={'status':'Independent static candidate review; actual six rendered circles still unidentified','checks':checks,'passed':sum(checks.values()),'total':len(checks),'failures':[k for k,v in checks.items() if not v],'source_radial_positions':stats,'limits':['Raw original POSITION accessors independently establish cylindrical geometry candidates; they do not establish native rendering visibility.','Four source distant-view instances per stage do not prove three rendered circles.','Source map-view controller swap exists behind conditions; its execution in original sessions is unverified.','No source/controller/scene or runtime changes performed.']}
    out=HERE/'circle_review.local.json'
    if out.exists():raise RuntimeError('Preserve earlier review')
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,indent=2))
    if result['failures']:raise SystemExit(1)

if __name__=='__main__':run()
