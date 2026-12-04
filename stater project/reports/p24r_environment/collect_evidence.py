"""Targeted, read-only P2.4R source/environment evidence; no engine execution."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[2]
INSTALL = Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive')
SOURCE = ROOT.parent / 'Initial D The Arcade Map Ports/gameproject_akina_day_dry.zip'
OUT = Path(__file__).parent / 'evidence.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    result = {'scope': 'Targeted static environment contracts only', 'runtime_executed': False,
              'source_records': [], 'source_lua_mentions': {}, 'installed_api_evidence': [],
              'installed_lua_identifier_matches': {}, 'retained_original_log_matches': []}
    result['source_zip_sha256'] = sha(SOURCE.read_bytes())
    with zipfile.ZipFile(SOURCE) as arc:
        for name in sorted(arc.namelist()):
            if not name.endswith('items.level.json'):
                continue
            payload = arc.read(name)
            for line, text in enumerate(payload.decode('utf-8-sig').splitlines(), 1):
                row = json.loads(text)
                if row.get('class') == 'CloudLayer' or any(q in text for q in ('Airplanes', 'satview')):
                    result['source_records'].append({'member': name, 'line': line,
                        'member_sha256': sha(payload), 'record': row})
        member = 'levels/gameproject_akina_day_dry/mainlevel.lua'
        payload = arc.read(member)
        text = payload.decode('utf-8-sig').replace('\r\r\n', '\n').replace('\r\n', '\n')
        result['source_controller'] = {'member': member, 'sha256': sha(payload)}
        for token in ('cubemap0', 'cubemap_ckmorning', 'cloneOrigin', 'Airplanes', 'bigmap', 'satview'):
            result['source_lua_mentions'][token] = [{'line': i, 'text': s} for i, s in enumerate(text.splitlines(), 1) if token in s]
        for member in ['levels/gameproject_akina_day_dry/art/satview/main.materials.json',
                       'levels/gameproject_akina_day_dry/art/satview/satview.dae']:
            payload = arc.read(member)
            rows = [{'line': i, 'text': s} for i, s in enumerate(payload.decode('utf-8-sig').splitlines(), 1)
                    if any(q in s for q in ('init_from', 'rastMat', 'akina_sat'))]
            result.setdefault('satellite_evidence', []).append({'member': member, 'sha256': sha(payload), 'lines': rows})
    selected = {
        'lua/ge/extensions/editor/audioEventsList.lua': [(78, 105)],
        'lua/ge/extensions/editor/api/object.lua': [(338, 350), (400, 411)],
        'lua/ge/extensions/editor/materialEditor.lua': [(225, 237)],
        'lua/ge/extensions/core/audio.lua': [(98, 105), (123, 145)],
    }
    for name, spans in selected.items():
        payload = (INSTALL / name).read_bytes()
        lines = payload.decode('utf-8-sig').splitlines()
        result['installed_api_evidence'].append({'file': str(INSTALL / name), 'sha256': sha(payload),
            'spans': [{'start': a, 'end': b, 'lines': lines[a-1:b]} for a, b in spans]})
    for token in ('cloneOrigin', 'cubemap_ckmorning', 'cubemap0', 'event:>Ambient>3D Shared>Airplanes'):
        found = []
        for file in sorted((INSTALL / 'lua').rglob('*.lua')):
            payload = file.read_bytes()
            if token.encode() in payload:
                found.append({'file': str(file), 'sha256': sha(payload)})
        result['installed_lua_identifier_matches'][token] = found
    log = ROOT / 'reports/p2/akina/session01/runtime/beamng.log'
    data = log.read_bytes()
    result['retained_original_log'] = {'path': str(log), 'sha256': sha(data), 'version_scope': 'original accepted0.40.4 session; not current0.40.5 native proof'}
    for i, line in enumerate(data.decode('utf-8-sig').splitlines(), 1):
        if any(q in line for q in ('TerrainMaterial::onAdd', 'Environment::CloudLayer', 'satview.dae', "Opened project 'ambient_maps'")):
            result['retained_original_log_matches'].append({'line': i, 'text': line})
    # One installed source example; metadata convention evidence, not C++ semantics.
    arcpath = INSTALL / 'content/levels/autotest.zip'
    member = 'levels/autotest/main/MissionGroup/Level_objects/items.level.json'
    with zipfile.ZipFile(arcpath) as arc:
        payload = arc.read(member)
        result['stock_clone_provenance_example'] = {'archive': str(arcpath), 'member': member,
            'member_sha256': sha(payload), 'records': [json.loads(s) for s in payload.decode('utf-8-sig').splitlines()
                                                     if 'cloneOrigin' in s and 'CloudLayer' in s]}
    OUT.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'output': str(OUT), 'source_records': len(result['source_records']),
                      'source_sha256': result['source_zip_sha256'], 'runtime_executed': False}))


if __name__ == '__main__':
    main()
