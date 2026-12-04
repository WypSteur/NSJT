"""Versioned, conservative source-to-canonical resource registry.

This module writes JSON metadata only. It neither extracts assets nor launches
BeamNG. Equivalence is a caller-supported static claim, never a runtime verdict.
Canonical paths are relative to a generated level root. Unknown equivalence is
represented by ``equivalence='unique'``, not by a filename heuristic.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from typing import Any

SCHEMA_VERSION = 1
POLICY_VERSION = 'nsjt-canonical-v1'
_SHA = re.compile(r'^[0-9a-f]{64}$')
_TYPE = re.compile(r'^[a-z][a-z0-9_]*$')


def canonical_bytes(value: Any) -> bytes:
    """Stable JSON; reject non-finite numbers and non-JSON metadata."""
    def check(item):
        if isinstance(item, dict):
            if not all(isinstance(k, str) for k in item):
                raise ValueError('Metadata keys must be strings')
            for child in item.values():
                check(child)
        elif isinstance(item, list):
            for child in item:
                check(child)
        elif item is not None and type(item) not in (str, int, float, bool):
            raise ValueError('Metadata must consist of JSON values')
    check(value)
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode('utf-8')


def fingerprint(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _sha(value: str) -> str:
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError('Expected lowercase SHA-256')
    return value


def _path(value: str) -> str:
    if not isinstance(value, str) or not value or '\\' in value or ':' in value:
        raise ValueError('Expected a relative POSIX archive path')
    path = PurePosixPath(value)
    if path.is_absolute() or any(p in ('', '.', '..') for p in value.split('/')):
        raise ValueError('Unsafe or non-normalized archive path')
    return value  # Exact archive spelling is part of source identity.


def source_id(archive_sha256: str, virtual_path: str, original_name: str = '',
              resource_type: str = '') -> str:
    if not isinstance(original_name, str):
        raise ValueError('Subresource name must be a string')
    return 'src_' + fingerprint(dict(archive_sha256=_sha(archive_sha256),
                                    virtual_path=_path(virtual_path),
                                    original_name=original_name,
                                    resource_type=resource_type))


def material_semantics(definition: dict) -> dict:
    """Retain every material property and complete stage structure.

    Only top-level runtime identities ``name`` and ``mapTo`` are removed.
    Callers must rewrite texture references to canonical identities before
    comparison. Missing properties remain missing; null/false/0 stay distinct.
    No defaults, stage trimming, numeric rounding or inferred equivalence.
    """
    if not isinstance(definition, dict):
        raise ValueError('Material definition must be an object')
    result = {k: copy.deepcopy(v) for k, v in definition.items()
              if k not in ('name', 'mapTo')}
    canonical_bytes(result)
    return result


class CanonicalRegistry:
    """Persistent deterministic registry with explicit equivalence policies.

    ``exact`` requires matching source payload, semantics and dependencies.
    Texture registrations additionally require an interpretation/context dict.
    ``semantic`` is currently limited to complete parsed material definitions,
    with evidence ``{'complete_semantics': True}``; payload bytes may differ.
    ``unique`` preserves uncertain resources separately by source identity.

    Dependencies are a mapping of typed reference locations/roles to existing
    canonical resource IDs, e.g. ``{'Stages[0].baseColorMap': texture_id}``.
    A future split requires a schema/policy migration, explicit alias reassignment
    and dependent rebuild. ``split_history`` reserves that audit trail; no
    automatic split or silent reassignment is implemented in this prototype.
    """

    def __init__(self):
        self.resources: dict[str, dict] = {}
        self.sources: dict[str, dict] = {}
        self.split_history: list = []

    def register(self, *, resource_type: str, archive_sha256: str,
                 virtual_path: str, content_sha256: str, semantics: Any,
                 original_name: str = '', dependencies: dict | None = None,
                 equivalence: str = 'exact', context: dict | None = None,
                 extension: str = '', runtime_role: str = '',
                 provenance: dict | None = None, evidence: dict | None = None,
                 transformation_history: list | None = None) -> dict:
        if not isinstance(resource_type, str) or not _TYPE.fullmatch(resource_type):
            raise ValueError('Invalid resource type')
        _sha(content_sha256)
        if not re.fullmatch(r'(?:\.[a-z0-9_]+)*', extension):
            raise ValueError('Unsafe canonical extension')
        if equivalence not in ('exact', 'semantic', 'unique'):
            raise ValueError('Unknown equivalence policy')
        deps = copy.deepcopy(dependencies or {})
        if not isinstance(deps, dict) or any(
                not isinstance(k, str) or not isinstance(v, str) or v not in self.resources
                for k, v in deps.items()):
            raise ValueError('Dependencies must resolve to registered canonical IDs')
        ctx = copy.deepcopy(context or {})
        if not isinstance(ctx, dict) or (resource_type == 'texture' and not ctx):
            raise ValueError('Texture equivalence requires explicit interpretation context')
        proof = copy.deepcopy(evidence or {})
        if equivalence == 'semantic' and (resource_type != 'material' or
                                          proof.get('complete_semantics') is not True):
            raise ValueError('Semantic sharing requires a complete material parse assertion')
        sid = source_id(archive_sha256, virtual_path, original_name, resource_type)
        semantic = dict(value=copy.deepcopy(semantics), dependencies=deps,
                        context=ctx, runtime_role=runtime_role)
        semantic_hash = fingerprint(semantic)
        identity = dict(policy=POLICY_VERSION, resource_type=resource_type,
                        semantic_fingerprint=semantic_hash, extension=extension,
                        equivalence=equivalence)
        if equivalence == 'exact':
            identity['content_sha256'] = content_sha256
        elif equivalence == 'unique':
            identity['source_id'] = sid
            identity['content_sha256'] = content_sha256
        rid = 'res_' + fingerprint(identity)
        source = dict(source_id=sid, archive_sha256=archive_sha256,
                      virtual_path=virtual_path, original_name=original_name,
                      resource_type=resource_type, content_sha256=content_sha256,
                      canonical_id=rid, semantic_fingerprint=semantic_hash,
                      equivalence_policy=equivalence, evidence=proof,
                      provenance=copy.deepcopy(provenance or {}),
                      transformation_history=copy.deepcopy(transformation_history or []),
                      verification_state='Verified by static test',
                      verification_scope='Registry identity and dependency validation only; source parsing is caller evidence',
                      runtime_verification='Unknown')
        canonical_bytes(source)
        if sid in self.sources and self.sources[sid] != source:
            raise ValueError('Existing source mapping changed; explicit migration required')
        record = dict(canonical_id=rid, resource_type=resource_type,
                      canonical_runtime_name='NSJT_' + resource_type.upper() + '_' + rid[4:],
                      canonical_output_path='art/canonical/' + resource_type + '/' + rid[4:] + extension,
                      semantic_fingerprint=semantic_hash, semantics=semantic,
                      dependencies=deps, equivalence_policy=equivalence,
                      identity=identity)
        # Short aliases for build callers; validation requires identical values.
        record['runtime_name'] = record['canonical_runtime_name']
        record['output_path'] = record['canonical_output_path']
        if rid in self.resources and self.resources[rid] != record:
            raise ValueError('Canonical identity collision')
        self.resources[rid] = record
        self.sources[sid] = source
        return copy.deepcopy(record)

    def to_dict(self) -> dict:
        aliases: dict[str, list[str]] = {rid: [] for rid in self.resources}
        for sid, source in sorted(self.sources.items()):
            aliases[source['canonical_id']].append(sid)
        resources = [dict(copy.deepcopy(r), source_aliases=aliases[rid])
                     for rid, r in sorted(self.resources.items())]
        sources = []
        for sid, record in sorted(self.sources.items()):
            entry = copy.deepcopy(record)
            entry['decision'] = ('preserved_uncertain_variant' if entry['equivalence_policy'] == 'unique'
                                 else 'proven_equivalent_shared' if len(aliases[entry['canonical_id']]) > 1
                                 else 'independent_canonical_resource')
            sources.append(entry)
        return dict(schema_version=SCHEMA_VERSION, policy_version=POLICY_VERSION,
                    resources=resources, sources=sources,
                    split_history=copy.deepcopy(self.split_history))

    def validate(self) -> None:
        paths, names = set(), set()
        for rid, record in self.resources.items():
            if rid != 'res_' + fingerprint(record['identity']):
                raise ValueError('Canonical identity was modified')
            if record['semantic_fingerprint'] != fingerprint(record['semantics']):
                raise ValueError('Canonical semantic fingerprint mismatch')
            if record['identity']['semantic_fingerprint'] != record['semantic_fingerprint']:
                raise ValueError('Identity semantics mismatch')
            if record['dependencies'] != record['semantics']['dependencies']:
                raise ValueError('Dependency semantics mismatch')
            if any(dep not in self.resources for dep in record['dependencies'].values()):
                raise ValueError('Unresolved canonical dependency')
            path = _path(record['canonical_output_path'])
            name = record['canonical_runtime_name']
            expected_name = 'NSJT_' + record['resource_type'].upper() + '_' + rid[4:]
            expected_path = ('art/canonical/' + record['resource_type'] + '/' + rid[4:]
                             + record['identity']['extension'])
            if name != expected_name or path != expected_path:
                raise ValueError('Canonical naming policy mismatch')
            if record['runtime_name'] != name or record['output_path'] != path:
                raise ValueError('Canonical output aliases disagree')
            if path.casefold() in paths or name.casefold() in names:
                raise ValueError('Duplicate output path or runtime name')
            paths.add(path.casefold()); names.add(name.casefold())
        for sid, source in self.sources.items():
            if sid != source_id(source['archive_sha256'], source['virtual_path'],
                                source['original_name'], source['resource_type']):
                raise ValueError('Source identity was modified')
            if source['canonical_id'] not in self.resources:
                raise ValueError('Unresolved source mapping')
            resource = self.resources[source['canonical_id']]
            if (source['semantic_fingerprint'] != resource['semantic_fingerprint'] or
                    source['resource_type'] != resource['resource_type'] or
                    source['resource_type'] != resource['identity']['resource_type'] or
                    source['equivalence_policy'] != resource['equivalence_policy'] or
                    source['equivalence_policy'] != resource['identity']['equivalence']):
                raise ValueError('Source semantics differ from mapped resource')
            _sha(source['content_sha256'])
            policy = source['equivalence_policy']
            if policy in ('exact', 'unique') and source['content_sha256'] != resource['identity']['content_sha256']:
                raise ValueError('Source payload differs from canonical payload identity')
            if policy == 'unique' and sid != resource['identity']['source_id']:
                raise ValueError('Uncertain source cannot share a canonical identity')
            if policy == 'semantic' and (source['resource_type'] != 'material' or
                                         source['evidence'].get('complete_semantics') is not True):
                raise ValueError('Incomplete semantic equivalence evidence')

    def save(self, path: str | Path) -> None:
        self.validate()
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(canonical_bytes(self.to_dict()) + b'\n')

    @classmethod
    def load(cls, path: str | Path) -> 'CanonicalRegistry':
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        if data.get('schema_version') != SCHEMA_VERSION or data.get('policy_version') != POLICY_VERSION:
            raise ValueError('Unsupported registry schema or policy version')
        if data.get('split_history'):
            raise ValueError('Split migrations are not implemented by this schema')
        registry = cls()
        for record in data['resources']:
            resource = copy.deepcopy(record)
            resource.pop('source_aliases', None)
            rid = resource['canonical_id']
            if rid in registry.resources:
                raise ValueError('Duplicate canonical record')
            registry.resources[rid] = resource
        for record in data['sources']:
            source = copy.deepcopy(record)
            source.pop('decision', None)
            sid = source['source_id']
            if sid in registry.sources:
                raise ValueError('Duplicate source record')
            registry.sources[sid] = source
        registry.validate()
        if registry.to_dict() != data:
            raise ValueError('Registry aliases, decisions or schema are inconsistent')
        return registry
