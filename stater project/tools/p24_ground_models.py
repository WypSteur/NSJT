"""Trace declared physical associations without claiming native tire contact."""
import hashlib
import json
from pathlib import Path
import zipfile
from p1_dependencies import strip_json_comments
from p24_forest_terrain import SOURCE

ENGINE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\gameengine.zip')


def inspect():
    with zipfile.ZipFile(ENGINE) as archive:
        payload=archive.read('art/groundmodels.json')
    models=json.loads(strip_json_comments(payload.decode('utf-8-sig')))
    names={}
    for key,definition in models.items():
        for name in [key]+definition.get('aliases',[]):
            names.setdefault(name.casefold(),set()).add(key)
    rows=[]
    with zipfile.ZipFile(SOURCE) as source:
        for member in source.namelist():
            if not member.endswith('.materials.json'):continue
            for name,definition in json.loads(source.read(member)).items():
                field='groundmodelName' if definition['class']=='TerrainMaterial' else 'groundType'
                value=definition.get(field)
                rows.append({'source_member':member,'source_name':name,'class':definition['class'],
                    'field':field,'present':field in definition,'source_value':value,
                    'installed_casefold_name_or_alias_candidates':sorted(names.get(value.casefold(),())) if value else [],
                    'native_contact_equivalence':'Unknown'})
    return {'schema':'nsjt-p24-physical-associations-1','status':'Observed source fields and installed declarations',
        'evidence':{'archive':str(ENGINE),'member':'art/groundmodels.json','member_sha256':hashlib.sha256(payload).hexdigest()},
        'rows':rows,'omissions_preserved':True,'coefficients_measured':False,'native_contact_verified':False}


if __name__=='__main__':
    output=Path(__file__).resolve().parents[1]/'reports/p24_preparation/ground_models.local.json'
    result=inspect();output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'definitions':len(result['rows']),'explicit_associations':sum(r['present'] for r in result['rows']),
        'unmatched_explicit':[r['source_value'] for r in result['rows'] if r['source_value'] and not r['installed_casefold_name_or_alias_candidates']]}))
