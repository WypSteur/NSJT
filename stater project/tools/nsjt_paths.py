"""Relocatable offline project inputs; historical records are never rewritten.

Runtime profiles and installation paths deliberately have no relocation rule.
Resolving an input path does not qualify its content; callers retain hash gates.
"""
from pathlib import Path
import hashlib
import os

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = PROJECT_ROOT.parent


def data_root():
    configured = os.environ.get('NSJT_DATA_ROOT')
    if configured:
        return Path(configured).expanduser().resolve()
    transferred = REPOSITORY_ROOT / 'NotSoJapanToge_Geodata'
    return transferred if transferred.is_dir() else Path(r'D:\NotSoJapanToge_Geodata')


def retained_path(value, expected_sha256=None):
    """Resolve transferred data/project references, optionally verify exact bytes."""
    path = Path(value)
    text = str(value).replace('\\', '/').rstrip('/')
    prefixes = {
        'D:/NotSoJapanToge_Geodata': data_root(),
        'C:/Users/WypSteur/Desktop/Not so Japan Toge/beamng-japan-codex-starter': PROJECT_ROOT,
    }
    for old, new in prefixes.items():
        if text.casefold() == old.casefold() or text.casefold().startswith(old.casefold() + '/'):
            path = new / text[len(old):].lstrip('/')
            break
    if expected_sha256 is not None:
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(block)
        if digest.hexdigest() != expected_sha256:
            raise ValueError('Transferred retained input hash mismatch: ' + str(path))
    return path
