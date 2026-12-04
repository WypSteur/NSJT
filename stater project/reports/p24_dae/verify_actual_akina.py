"""Reproduce P2.4 DAE byte checks against existing P2.2 member metadata."""
from pathlib import Path
import hashlib
import json
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import p24_dae as dae


def main():
    cached = json.loads((ROOT / 'build/p22/preparation02/control/manifests/akina_dependencies.json').read_text(encoding='utf-8'))
    source_archive = ROOT.parent / 'Initial D The Arcade Map Ports/gameproject_akina_day_dry.zip'
    rows = []
    with zipfile.ZipFile(source_archive) as archive:
        for previous in cached['dae']:
            member = previous['member']
            source = archive.read(member)
            row = dict(member=member, source_bytes=len(source), source_sha256=hashlib.sha256(source).hexdigest())
            try:
                slots = sorted(m['name'] for m in previous['material_definitions'])
                generated, report = dae.convert_dae(source, {slot: 'p24_batch_' + str(i) for i, slot in enumerate(slots)})
                row.update(status='Verified by test', generated_sha256=report['generated_sha256'],
                           slot_count=len(slots), primitive_counts=report['primitive_counts'],
                           authorized_attribute_value_span_count=len(report['attribute_value_spans']),
                           protected_numeric_payload_sha256=report['protected_numeric_payload_sha256'],
                           external_dae_dependencies=report['external_dae_dependencies'])
            except ValueError as exc:
                row.update(status='Blocked', error=str(exc))
            rows.append(row)
            if len(rows) % 150 == 0:
                print('Verified existing manifest DAE members:', len(rows), flush=True)
    report = dict(status='Verified by test' if all(r['status'] == 'Verified by test' for r in rows) else 'Blocked',
                  converter_version=dae.VERSION, source_archive=str(source_archive),
                  source_archive_sha256_from_existing_p22_metadata=cached['archive_sha256'],
                  reused_metadata='build/p22/preparation02/control/manifests/akina_dependencies.json',
                  expected_existing_p22_dae_count=len(cached['dae']), verified_member_count=len(rows),
                  max_source_bytes=max(r['source_bytes'] for r in rows), configured_maximum_bytes=dae.MAX_BYTES,
                  native_compatibility='Unknown',
                  byte_preservation='All bytes outside typed identity attribute-value spans identical; no primitive/numeric/UV/normal/transform/LOD rewrites',
                  packaging_dependency_closure='Unknown; image URIs reported explicitly and must be dispositioned by resource builder',
                  members=rows)
    (Path(__file__).parent / 'actual_akina_verification.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(report['status'], len(rows))
    return 0 if report['status'] == 'Verified by test' else 1


if __name__ == '__main__':
    raise SystemExit(main())
