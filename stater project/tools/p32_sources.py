"""Explicit, hash-verified source relocation. Never edit historical manifests."""
from pathlib import Path
import hashlib
import json
import stat

VERSION='nsjt-source-relocation-1'


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def plain(path):
    p=Path(path).absolute()
    for part in (p,*p.parents):
        try:s=part.lstat()
        except FileNotFoundError:continue
        if stat.S_ISLNK(s.st_mode) or getattr(s,'st_file_attributes',0)&0x400:
            raise ValueError('Source alias/reparse prohibited: '+str(part))
    return p


def verify_relocation(source_root, baseline, historical_root):
    root=plain(source_root);old=Path(historical_root).absolute()
    if not root.is_dir():raise ValueError('Source directory missing')
    rows=[];seen=set()
    for item in baseline:
        name=item['archive']
        if Path(name).name!=name or name.lower() in seen:raise ValueError('Ambiguous source filename')
        seen.add(name.lower());p=plain(root/name)
        if not p.is_file():raise ValueError('Missing original source: '+str(p))
        if p.stat().st_size!=item['size_bytes'] or sha(p)!=item['sha256']:
            raise ValueError('Original archive identity mismatch: '+str(p))
        rows.append({'archive':name,'sha256':item['sha256'],'bytes':item['size_bytes'],
                     'historical_path':str(old/name),'current_path':str(p),
                     'identity_changed':False,'stage_source':name.startswith('gameproject_')})
    return {'schema':VERSION,'status':'Verified by hash and size','reason':'User explicitly supplied relocated originals directory',
            'original_archives':rows,'historical_manifests_modified':False,'sources_written':False}


def resolve_archive(relocation, archive_name, expected_sha256):
    matches=[r for r in relocation['original_archives'] if r['archive']==archive_name and r['sha256']==expected_sha256]
    if len(matches)!=1:raise ValueError('Unresolved exact source identity')
    p=plain(matches[0]['current_path'])
    if not p.is_file() or p.stat().st_size!=matches[0]['bytes'] or sha(p)!=expected_sha256:
        raise ValueError('Relocated source changed')
    return p
