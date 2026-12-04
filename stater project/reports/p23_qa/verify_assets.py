"""Independent P2.3 read-only asset preflight; writes only this QA directory."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'reports/p22s_qa'))
from verify_candidates import roads

def sha(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()

def main():
    expected = {
        'control': '6e90b4d5e17022ae3f1e68bf792369bccc3de6e426259bd56c7ffcafba2bb980',
        'pair': '0072f835053fdb9c92b3eeaf57750b140c352ca81c56e6c5f227b72f735ba12a',
    }
    first = ROOT / 'build/p23_roads/release01'
    second = ROOT / 'build/p23_roads/release02'
    result = roads(first)
    for variant, pin in expected.items():
        assert result[variant]['package_sha256'] == pin
    files = {}
    for root in (first, second):
        files[root.name] = {
            p.relative_to(root).as_posix(): sha(p)
            for p in sorted(root.rglob('*')) if p.is_file()
        }
    assert files['release01'] == files['release02']
    exe = Path('D:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe')
    exe_hash = sha(exe)
    assert exe_hash == '43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea'
    stock = json.loads((ROOT / 'reports/p23_preparation/stock_vehicle.local.json').read_text())
    assert stock['model'] == 'vivace'
    assert stock['configuration'] == stock['member'] == 'vehicles/vivace/ardente_S_410Q_DCT.pc'
    assert Path(stock['archive']) == exe.parent.parent / 'content/vehicles/vivace.zip'
    assert sha(Path(stock['archive'])) == stock['archive_sha256']
    with zipfile.ZipFile(stock['archive']) as archive:
        assert hashlib.sha256(archive.read(stock['member'])).hexdigest() == stock['sha256']
    output = {
        'scope': 'Independent static revalidation; no game start or runtime staging',
        'road_candidates': result,
        'release01_release02_identical_files': len(files['release01']),
        'installed_executable': {'path': str(exe), 'sha256': exe_hash,
                                 'size_bytes': exe.stat().st_size},
        'installed_stock_vehicle_pin': stock,
        'runtime_import_material_contact_ground_acceptance': 'Unknown',
    }
    destination = Path(__file__).with_name('assets_verification.json')
    destination.write_text(json.dumps(output, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'Passed static revalidation only',
                      'release_files': len(files['release01']), 'packages': expected,
                      'installed_executable_sha256': exe_hash}, indent=2))

if __name__ == '__main__':
    main()
