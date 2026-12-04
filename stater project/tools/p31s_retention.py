"""Read-only exact retention resolution after a separately verified cleanup.

This module grants neither restoration nor runtime authorization. Historical
manifests are inputs, never rewritten. A new runtime plan must pin the descriptor
returned by inspect_resolution and recheck it on every gate.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import stat

EVIDENCE = ('plan.local.json', 'execution.local.json', 'qa/independent_qa.local.json',
            'post_verification.local.json', 'prune_staged_duplicates.ps1', 'prepare_cleanup.py')


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _digest(value):
    _require(isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value), 'Invalid SHA-256')
    return value


def _path(value):
    _require(isinstance(value, (str, os.PathLike)), 'Invalid path')
    raw = os.fspath(value)
    p = Path(raw)
    _require(p.is_absolute() and '..' not in p.parts and str(p) == raw, 'Noncanonical/relative path: ' + raw)
    # lstat sees dangling links too; test each existing ancestor, including leaf.
    for q in (p, *p.parents):
        try:
            s = q.lstat()
        except FileNotFoundError:
            continue
        _require(not stat.S_ISLNK(s.st_mode) and not (getattr(s, 'st_file_attributes', 0) & 0x400),
                 'Path alias/reparse: ' + str(q))
        if q == p and stat.S_ISREG(s.st_mode):
            _require(s.st_nlink == 1, 'Hardlink alias: ' + str(q))
    _require(os.path.normcase(str(p.resolve(strict=False))) == os.path.normcase(str(p)),
             'Resolved path alias: ' + str(p))
    return p


def sha256(path):
    p = _path(path)
    _require(p.is_file(), 'Missing retained file: ' + str(p))
    h = hashlib.sha256()
    before = p.stat()
    with p.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    after = p.stat()
    _require((before.st_size, before.st_mtime_ns, before.st_ino) ==
             (after.st_size, after.st_mtime_ns, after.st_ino), 'File changed during verification: ' + str(p))
    _path(p)
    return h.hexdigest()


def _json(path):
    def pairs(items):
        result = {}
        for k, v in items:
            _require(k not in result, 'Duplicate JSON field: ' + k)
            result[k] = v
        return result
    return json.loads(_path(path).read_text(encoding='utf-8-sig'), object_pairs_hook=pairs)


def _unique(rows, key):
    out = {}
    for row in rows:
        p = _path(row[key])
        k = os.path.normcase(str(p))
        _require(k not in out, 'Duplicate original mapping/row: ' + str(p))
        out[k] = row
    return out


def _load_resolution(resolution_path, expected_sha=None, evidence_pins=None):
    path = _path(resolution_path)
    _require(path.name == 'retention_resolution.local.json', 'Unexpected resolution filename')
    resolution_sha = sha256(path)
    if expected_sha is not None:
        _require(resolution_sha == _digest(expected_sha), 'Resolution hash mismatch')
    root = path.parent
    pins = {n: sha256(root / n) for n in EVIDENCE}
    if evidence_pins is not None:
        _require(set(evidence_pins) == set(EVIDENCE), 'Incomplete evidence pins')
        _require(all(pins[n] == _digest(evidence_pins[n]) for n in EVIDENCE), 'Cleanup evidence hash mismatch')
    r, plan, execution, qa, post = (_json(q) for q in
        (path, root/EVIDENCE[0], root/EVIDENCE[1], root/EVIDENCE[2], root/EVIDENCE[3]))
    _require(r['schema'] == 'nsjt-explicit-dematerialization-1' and r['historical_manifests_edited'] is False,
             'Invalid resolution contract')
    _require(plan['schema'] == 'nsjt-staged-zip-cleanup-2' and plan['historical_manifests_edited'] is False,
             'Invalid cleanup plan')
    _require(str(_path(plan['archive_root'])) == str(root), 'Archive root mismatch')
    _require(execution['Schema'] == 'nsjt-staged-zip-cleanup-execution-2' and execution['Failure'] is None
             and execution.get('FinishedUtc'), 'Cleanup did not complete')
    _require(execution['PlanSHA256'] == pins[EVIDENCE[0]] and execution['QASHA256'] == pins[EVIDENCE[2]],
             'Execution evidence mismatch')
    _require(qa['verdict'] == 'Passed' and qa['plan_sha256'] == pins[EVIDENCE[0]]
             and qa['pruner_sha256'] == pins[EVIDENCE[4]] and qa['preparer_sha256'] == pins[EVIDENCE[5]]
             and qa['checks'] and all(v is True for v in qa['checks'].values()), 'Independent cleanup QA failed')
    _require(post['verdict'] == 'Passed' and post['supplemental_sets_unchanged'] is True
             and post['all_remaining_old_profile_files_accounted'] is True
             and post['archive_and_keeper_reverified'] is True and post['frozen_history_edited'] is False,
             'Cleanup post-verification failed')
    mappings = _unique(r['mappings'], 'original_path')
    planned = _unique(plan['files'], 'path')
    removed = _unique(execution['Removed'], 'Path')
    _require(set(mappings) == set(planned) == set(removed), 'Incomplete cleanup mapping coverage')
    total = sum(m['bytes'] for m in mappings.values())
    _require(total == plan['reclaim_bytes'] == post['removed_bytes'] == qa['reclaim_bytes']
             and len(mappings) == post['removed_files'] == qa['target_files'], 'Cleanup counts/bytes mismatch')
    roots = [_path(x) for x in plan['allowed_profile_roots']]
    excluded = _path(plan['excluded_profile'])
    workspace = _path(plan['workspace'])
    keeper_roots = (workspace/'build', workspace.parent/'Initial D The Arcade Map Ports')
    for k, m in mappings.items():
        original, archive, keeper = (_path(m[x]) for x in ('original_path', 'archived_path', 'retained_equivalent'))
        _digest(m['sha256'])
        _require(type(m['bytes']) is int and m['bytes'] > 0, 'Invalid retained size')
        _require(original.suffix.lower() == '.zip' and original.parent.name == 'mods'
                 and original.parent.parent.name == 'current'
                 and any(original.is_relative_to(x) for x in roots)
                 and not original.is_relative_to(excluded), 'Invalid original cleanup scope')
        _require(archive == root/'zip_sha256'/(m['sha256']+'.zip'), 'Non-content-addressed archive')
        _require(any(keeper.is_relative_to(x) for x in keeper_roots), 'Invalid keeper scope')
        p, e = planned[k], removed[k]
        _require((m['original_path'], m['bytes'], m['sha256'], m['archived_path'], m['retained_equivalent'], m['restore_to']) ==
                 (p['path'], p['bytes'], p['sha256'], p['archive'], p['keeper'], p['restore_to']) ==
                 (e['Path'], e['Bytes'], e['SHA256'], e['Archive'], e['Keeper'], e['RestoreTo']),
                 'Unauthorized cleanup mapping')
        _require(m['restore_to'] == m['original_path'] and p['source_keeper_byte_equal'] is True
                 and p['source_archive_byte_equal'] is True and p['archive_is_runtime_staging'] is False,
                 'Missing exact-byte dematerialization proof')
    return mappings, {'path': str(path), 'sha256': resolution_sha, 'evidence_pins': pins}


def inspect_resolution(resolution_path):
    """Validate cleanup evidence and return pins to persist in a new reviewed plan.

    Does not authorize arbitrary evidence at runtime: callers must persist this
    descriptor and supply its exact pins to verify_retention on later gates.
    """
    return _load_resolution(resolution_path)[1]


def verify_retention(rows, resolution_path, expected_resolution_sha256, *, evidence_pins):
    """Verify retained files, resolving only authorized *absent* original ZIPs.

    Existing originals must match even when an archive is available. Inputs may
    contain a bytes field; historical path/SHA-only rows are also accepted.
    Returns a bounded summary, never restores, stages, deletes or mutates files.
    """
    _require(evidence_pins is not None, 'Pinned cleanup evidence required')
    mappings, descriptor = _load_resolution(resolution_path, expected_resolution_sha256, evidence_pins)
    unique = _unique(rows, 'path')
    checked, archived, resolved = 0, 0, []
    verified_payloads = set()
    for k, row in unique.items():
        original = _path(row['path'])
        expected = _digest(row['sha256'])
        if original.exists():
            _require(original.is_file() and sha256(original) == expected, 'Changed original retained file: ' + str(original))
            if 'bytes' in row:
                _require(original.stat().st_size == row['bytes'], 'Original size mismatch')
        else:
            _require(k in mappings, 'Unmapped missing retained file: ' + str(original))
            m = mappings[k]
            _require(m['original_path'] == str(original) and m['sha256'] == expected
                     and ('bytes' not in row or row['bytes'] == m['bytes']), 'Retention mapping identity mismatch')
            for target in (m['archived_path'], m['retained_equivalent']):
                if target not in verified_payloads:
                    p = _path(target)
                    _require(p.is_file() and p.stat().st_size == m['bytes'] and sha256(p) == expected,
                             'Archived/keeper retention mismatch: ' + target)
                    verified_payloads.add(target)
            archived += 1
            resolved.append({'original_path': str(original), 'archived_path': m['archived_path'], 'sha256': expected})
        checked += 1
    return {'checked': checked, 'original_files': checked-archived, 'archived_files': archived,
            'resolution_sha256': descriptor['sha256'], 'resolved': resolved}
