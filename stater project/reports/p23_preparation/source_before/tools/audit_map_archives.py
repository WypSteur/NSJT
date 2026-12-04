#!/usr/bin/env python3
"""Non-destructive inventory of BeamNG map ZIPs using ZIP metadata only.

No asset bytes are extracted or copied. A possible path conflict is a lead,
not proof of collision when loaded by BeamNG.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path, PurePosixPath
import zipfile

SUFFIX_GROUPS = {
    "geometry": {".dae", ".obj", ".fbx", ".glb", ".gltf"},
    "texture": {".dds", ".png", ".jpg", ".jpeg", ".tga", ".ktx2", ".bmp"},
    "terrain": {".ter", ".terrain.json", ".heightmap"},
    "forest": {".forest4", ".forestbrushes4.json"},
    "lua": {".lua"},
    "scene": {".mis", ".level.json", ".items.level.json", ".prefab"},
    "materials": {".materials.json", ".materials.cs", ".cs"},
}

def classify(path: str) -> str:
    lower = path.lower()
    for group, suffixes in SUFFIX_GROUPS.items():
        if any(lower.endswith(s) for s in suffixes):
            return group
    return "other"

def suspicious_zip_path(path: str) -> bool:
    fixed = path.replace('\\', '/')
    return (fixed.startswith('/') or ':' in fixed.split('/')[0] or
            any(part == '..' for part in PurePosixPath(fixed).parts))

def inventory_one(path: Path) -> dict:
    result = {
        "archive": path.name,
        "archive_size_bytes": path.stat().st_size,
        "total_entries": 0,
        "total_uncompressed_bytes": 0,
        "by_kind": {},
        "paths": [],
        "duplicate_paths_inside_archive": [],
        "suspicious_paths": [],
        "error": None,
    }
    counts = Counter()
    seen = Counter()
    try:
        with zipfile.ZipFile(path, 'r') as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                normalized = info.filename.replace('\\', '/').lstrip('/').lower()
                seen[normalized] += 1
                if suspicious_zip_path(info.filename):
                    result["suspicious_paths"].append(info.filename)
                kind = classify(info.filename)
                counts[kind] += 1
                result["total_entries"] += 1
                result["total_uncompressed_bytes"] += info.file_size
                result["paths"].append({
                    "path": info.filename,
                    "kind": kind,
                    "size_bytes": info.file_size,
                    "zip_crc32": f"{info.CRC:08x}",
                })
        result["by_kind"] = dict(sorted(counts.items()))
        result["duplicate_paths_inside_archive"] = sorted(p for p, n in seen.items() if n > 1)
    except (zipfile.BadZipFile, OSError, RuntimeError, ValueError) as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result

def inventory_directory(directory: Path) -> dict:
    archives = sorted(p for p in directory.glob('*.zip') if p.is_file())
    parsed = [inventory_one(path) for path in archives]
    by_path = defaultdict(list)
    for archive in parsed:
        if archive["error"]:
            continue
        for entry in archive["paths"]:
            normalized = entry["path"].replace('\\', '/').lstrip('/').lower()
            by_path[normalized].append({
                "archive": archive["archive"], "zip_crc32": entry["zip_crc32"],
                "size_bytes": entry["size_bytes"],
            })
    conflicts = []
    for name, occ in sorted(by_path.items()):
        distinct_archives = {o['archive'] for o in occ}
        if len(distinct_archives) > 1:
            signatures = {(o['zip_crc32'], o['size_bytes']) for o in occ}
            conflicts.append({
                "virtual_path": name,
                "entries": occ,
                "differing_crc_or_size": len(signatures) > 1,
            })
    return {
        "format_version": 1,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "input_directory": str(directory),
        "read_only": True,
        "archive_count": len(parsed),
        "archives": parsed,
        "possible_cross_archive_path_conflicts": conflicts,
        "limitations": [
            "ZIP metadata only; cannot validate actual BeamNG loads, roads or collisions.",
            "CRC32 comparison is only a heuristic, not cryptographic identity.",
            "Cross-archive duplicate paths are potential conflicts, not proof of one.",
        ],
    }

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path, help='Directory containing local *.zip map archives')
    p.add_argument('--output', type=Path, default=Path('reports/map_inventory.json'))
    args = p.parse_args()
    if not args.directory.is_dir():
        p.error(f"not a directory: {args.directory}")
    report = inventory_directory(args.directory)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f"Inventory: {report['archive_count']} ZIP(s); report at {args.output}")
    print(f"Possible shared paths: {len(report['possible_cross_archive_path_conflicts'])}")
    errors = [x for x in report['archives'] if x['error']]
    if errors:
        for x in errors:
            print(f"ERROR {x['archive']}: {x['error']}")
        return 1
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
