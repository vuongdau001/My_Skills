"""Safe 3-mode Metadata synchronization for CRM Spec Kit (`--init`, `--check`, `--update`).

Fixes P0-02:
  - `--init`: Initialize Metadata block ONLY for a brand-new artifact without Metadata.
  - `--check`: Read-only drift report comparing Markdown body against existing Metadata (0 writes).
  - `--update`: Non-destructive additive sync on existing artifacts:
      * Preserves `revision`, `review_verdict`, `work_status`, `prototype`, `epic_policy`,
        existing `use_case.locator` (whenever still valid), unknown/custom keys, and key order.
      * Preserves every existing `trace_links` entry verbatim (`relation`, `binding`, `revision`,
        `sha256`, and `path` including `#anchor` fragments).
      * Preserves every existing `evidence` entry verbatim (`path`, `revision`, `sha256`, notes) —
        NEVER silently refreshes changed `sha256` pins; reports `stale_evidence_pins` instead.
      * Byte-idempotent: writes 0 bytes when no additive metadata changes are needed.
"""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

META_DETAILS_RE = re.compile(
    r'\n*<details>\s*\n<summary>Metadata</summary>\s*\n+```crm-spec-kit\s*\n(.*?)\n```\s*\n+</details>\s*$',
    re.S,
)
RAW_FENCE_RE = re.compile(r'\n*```crm-spec-kit\s*\n(.*?)\n```\s*$', re.S)
LINK_RE = re.compile(r'\[[^\]\n]+\]\(([^)\n]+)\)')
ART_FILE_ID_RE = re.compile(r'^((?:CAP|EPIC|DEC|ASM|CST|REQ|MOD)-CRM-\d{3,})\b')
DEF_ID_RE = re.compile(
    r'^(?:#{2,6}\s+\**|[-*+]\s+\**|\d+\.\s+\**|\|[ \t]*`?\**)(((?:BR|AC|REQ|MOD)-CRM-\d{3,}))\b',
    re.M,
)


def split_body_meta(raw: str) -> tuple[str, str | None, str | None]:
    m = META_DETAILS_RE.search(raw)
    if m:
        return raw[:m.start()].rstrip(), m.group(1).strip(), 'details'
    m2 = RAW_FENCE_RE.search(raw)
    if m2:
        return raw[:m2.start()].rstrip(), m2.group(1).strip(), 'fence'
    return raw.rstrip(), None, None


def render_meta_block(meta_obj: dict, style: str = 'details') -> str:
    payload = json.dumps(meta_obj, ensure_ascii=False, indent=2)
    if style == 'fence':
        return f"```crm-spec-kit\n{payload}\n```\n"
    return f"<details>\n<summary>Metadata</summary>\n\n```crm-spec-kit\n{payload}\n```\n\n</details>\n"


def _norm_rel_path(base_dir: Path, repo: Path, raw_href: str) -> str | None:
    parsed = urlsplit(raw_href.strip())
    if parsed.scheme in {'http', 'https', 'mailto'} or not parsed.path:
        return None
    target = (base_dir / unquote(parsed.path)).resolve()
    if not target.is_relative_to(repo):
        return None
    return target.relative_to(repo).as_posix()


def discover_from_body(api, repo: Path, ws: dict, doc_path: Path, body: str, artifact_id: str, parent_cap: str | None = None) -> dict:
    validator = api['load_validator']()
    epics_mod = api['support']('epics')
    raw_visible = validator.unfenced(body)
    start, _ = epics_mod._find_e03_span(raw_visible)
    e03_slug = 'e03-use-case'
    if start is not None:
        for slug, level, ln_zero in validator.heading_anchors(body):
            if ln_zero == start and level == 2:
                e03_slug = slug
                break

    defined_ids: list[str] = []
    clean_vis = re.sub(r'<!--.*?-->', '', raw_visible, flags=re.S)
    for m in DEF_ID_RE.finditer(clean_vis):
        rid = m.group(1)
        if rid not in defined_ids:
            defined_ids.append(rid)

    references: list[str] = []
    trace_links: list[dict] = []
    evidence: list[dict] = []

    layout_mod = api['support']('layout')
    layout_paths = layout_mod.resolved_layout_paths(repo, ws, api['KitError'])
    spec_root = api['relative'](repo, ws['spec_root'])
    cap_dirs = [repo / p.rstrip('/') for p in layout_paths['capabilities_prefixes']]
    if parent_cap:
        for cdir in cap_dirs:
            if cdir.is_dir():
                cands = sorted(cdir.glob(f"{parent_cap}*.md"))
                if cands:
                    rel_cap = (
                        (Path('..') / cdir.name / cands[0].name).as_posix()
                        if doc_path.parent.parent == spec_root
                        else os_relpath(cands[0], doc_path.parent)
                    )
                    references.append(rel_cap)
                    trace_links.append({
                        'id': parent_cap,
                        'path': rel_cap,
                        'relation': 'parent',
                        'binding': 'live',
                    })
                    break

    seen_trace = {(t['relation'], t['id']) for t in trace_links}
    seen_ev_repo_rel: set[str] = set()
    source_paths = {
        api['relative'](repo, s['path']).resolve()
        for s in ws.get('sources', [])
        if api['relative'](repo, s['path']).exists()
    }

    for m in LINK_RE.finditer(clean_vis):
        href = m.group(1).strip()
        parsed = urlsplit(href)
        if parsed.scheme in {'http', 'https', 'mailto'} or not parsed.path:
            continue
        target = (doc_path.parent / unquote(parsed.path)).resolve()
        if not target.is_file() or not target.is_relative_to(repo):
            continue
        path_only = parsed.path
        repo_rel = target.relative_to(repo).as_posix()
        # Domain Knowledge files are linked directly in Markdown and indexed by kit_domain, not stored in Metadata.references
        if layout_mod.is_domain_rel(repo_rel, layout_paths):
            continue
        if path_only not in references and href not in references:
            references.append(path_only)
        am = ART_FILE_ID_RE.match(target.name)
        if am:
            aid = am.group(1)
            rel_type = 'parent' if (parent_cap and aid == parent_cap) else 'depends-on'
            if aid != artifact_id and (rel_type, aid) not in seen_trace:
                trace_links.append({
                    'id': aid,
                    'path': href,
                    'relation': rel_type,
                    'binding': 'live',
                })
                seen_trace.add((rel_type, aid))
        elif '/sources/' in target.as_posix() or target in source_paths:
            if repo_rel not in seen_ev_repo_rel:
                evidence.append({
                    'path': path_only,
                    'revision': 'current',
                    'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
                })
                seen_ev_repo_rel.add(repo_rel)

    return {
        'e03_locator': '#' + e03_slug,
        'defined_ids': defined_ids,
        'references': references,
        'trace_links': trace_links,
        'evidence': evidence,
    }


def os_relpath(target: Path, start: Path) -> str:
    import os
    return Path(os.path.relpath(target, start)).as_posix()


def audit_drift(api, repo: Path, ws: dict, doc_path: Path, raw_text: str, body: str, existing: dict) -> dict:
    art_id = existing.get('artifact_id') or ''
    parent_ids = [
        t['id'] for t in (existing.get('trace_links') or [])
        if isinstance(t, dict) and t.get('relation') == 'parent' and isinstance(t.get('id'), str)
    ]
    disc = discover_from_body(api, repo, ws, doc_path, body, art_id, parent_ids[0] if parent_ids else None)

    existing_defs = list(existing.get('defined_ids') or [])
    missing_defs = [d for d in disc['defined_ids'] if d not in existing_defs]
    orphan_defs = [d for d in existing_defs if d not in disc['defined_ids'] and not d.startswith('MOD-CRM-')]

    existing_refs = list(existing.get('references') or [])
    existing_ref_targets = {
        _norm_rel_path(doc_path.parent, repo, r)
        for r in existing_refs
        if isinstance(r, str)
    }
    missing_refs = [
        r for r in disc['references']
        if _norm_rel_path(doc_path.parent, repo, r) not in existing_ref_targets
    ]

    existing_trace = list(existing.get('trace_links') or [])
    existing_trace_ids = {t.get('id') for t in existing_trace if isinstance(t, dict) and t.get('id')}
    # Do NOT promote links that the author already curated in existing.references without adding to trace_links!
    missing_trace = [
        t for t in disc['trace_links']
        if t['id'] not in existing_trace_ids
        and _norm_rel_path(doc_path.parent, repo, t['path']) not in existing_ref_targets
    ]

    # Check pinned evidence & pinned trace_links WITHOUT mutating them
    stale_evidence_pins = []
    existing_ev_targets = set()
    for ev in (existing.get('evidence') or []):
        if not isinstance(ev, dict) or not isinstance(ev.get('path'), str):
            continue
        norm_p = _norm_rel_path(doc_path.parent, repo, ev['path'])
        if norm_p:
            existing_ev_targets.add(norm_p)
        target = (doc_path.parent / unquote(urlsplit(ev['path']).path)).resolve()
        if not target.is_file() or not target.is_relative_to(repo):
            stale_evidence_pins.append({'path': ev['path'], 'reason': 'missing_file', 'pinned_sha256': ev.get('sha256')})
        elif ev.get('sha256'):
            actual_sha = hashlib.sha256(target.read_bytes()).hexdigest()
            if actual_sha != ev['sha256']:
                stale_evidence_pins.append({
                    'path': ev['path'],
                    'reason': 'sha256_mismatch',
                    'pinned_sha256': ev['sha256'],
                    'actual_sha256': actual_sha,
                })

    missing_evidence = [
        ev for ev in disc['evidence']
        if _norm_rel_path(doc_path.parent, repo, ev['path']) not in existing_ev_targets
    ]

    stale_trace_pins = []
    for tl in existing_trace:
        if not isinstance(tl, dict) or not isinstance(tl.get('path'), str) or not tl.get('sha256'):
            continue
        target = (doc_path.parent / unquote(urlsplit(tl['path']).path)).resolve()
        if not target.is_file() or not target.is_relative_to(repo):
            stale_trace_pins.append({'id': tl.get('id'), 'path': tl['path'], 'reason': 'missing_file'})
        else:
            actual_sha = hashlib.sha256(target.read_bytes()).hexdigest()
            if actual_sha != tl['sha256']:
                stale_trace_pins.append({
                    'id': tl.get('id'),
                    'path': tl['path'],
                    'reason': 'sha256_mismatch',
                    'pinned_sha256': tl['sha256'],
                    'actual_sha256': actual_sha,
                })

    # Verify E03 locator validity if Epic with use-case-v1
    e03_locator_valid = True
    current_locator = None
    if existing.get('kind') == 'Epic' and isinstance(existing.get('use_case'), dict):
        current_locator = existing['use_case'].get('locator')
        if isinstance(current_locator, str) and current_locator.startswith('#'):
            valid_anchors = api['support']('epics').case_anchors(api, raw_text)
            norm_loc = '#' + api['load_validator']().normalize_fragment(current_locator[1:])
            e03_locator_valid = norm_loc in valid_anchors
        else:
            e03_locator_valid = False

    in_sync = (
        not missing_defs
        and not missing_refs
        and not missing_trace
        and not stale_evidence_pins
        and not stale_trace_pins
        and e03_locator_valid
    )
    return {
        'in_sync': in_sync,
        'discovered_e03_locator': disc['e03_locator'],
        'current_e03_locator': current_locator,
        'e03_locator_valid': e03_locator_valid,
        'missing_defined_ids': missing_defs,
        'orphan_defined_ids': orphan_defs,
        'missing_references': missing_refs,
        'missing_trace_links': missing_trace,
        'missing_evidence': missing_evidence,
        'stale_evidence_pins': stale_evidence_pins,
        'stale_trace_pins': stale_trace_pins,
    }


def run(api, args) -> dict:
    repo = args.repo.resolve()
    cfg = api['load_config'](repo, args.config)
    ws = api['select_stream'](cfg, args.workstream)
    doc_path = api['relative'](repo, args.file)
    if not doc_path.is_file():
        raise api['KitError']('Target Markdown file does not exist: ' + args.file)
    raw = doc_path.read_text(encoding='utf-8')
    body, raw_meta, style = split_body_meta(raw)
    existing = json.loads(raw_meta) if raw_meta else None
    rel_file = doc_path.relative_to(repo).as_posix()

    mode = 'init' if getattr(args, 'init', False) else ('update' if getattr(args, 'update', False) else 'check')

    if mode == 'init':
        if existing is not None:
            raise api['KitError']('File already has Metadata; use --check or --update instead of --init')
        art_id = getattr(args, 'artifact_id', None)
        if not art_id:
            m = ART_FILE_ID_RE.match(doc_path.name)
            if m:
                art_id = m.group(1)
        if not art_id:
            raise api['KitError']('--init requires --artifact-id (or EPIC-CRM-xxx filename)')
        kind = getattr(args, 'kind', None) or 'Epic'
        disc = discover_from_body(api, repo, ws, doc_path, body, art_id, getattr(args, 'parent', None))
        meta_obj = {
            'schema_version': 1,
            'artifact_id': art_id,
            'kind': kind,
            'revision': getattr(args, 'revision', None) or 'v0.1.0',
            'defined_ids': disc['defined_ids'],
            'review_verdict': 'Chưa kiểm',
        }
        if kind == 'Epic':
            meta_obj['epic_policy'] = 'use-case-v1'
            meta_obj['use_case'] = {
                'level': 'user-goal',
                'locator': disc['e03_locator'],
            }
        meta_obj['references'] = disc['references']
        meta_obj['trace_links'] = disc['trace_links']
        meta_obj['evidence'] = disc['evidence']
        rendered = body + '\n\n' + render_meta_block(meta_obj, 'details')
        if getattr(args, 'apply', False):
            doc_path.write_bytes(rendered.encode('utf-8'))
        return {
            'mode': 'init',
            'applied': bool(getattr(args, 'apply', False)),
            'file': rel_file,
            'artifact_id': art_id,
            'defined_ids': disc['defined_ids'],
            'trace_links_count': len(disc['trace_links']),
            'evidence_count': len(disc['evidence']),
        }

    if existing is None:
        raise api['KitError']('File has no Metadata block; use --init to create one')

    drift = audit_drift(api, repo, ws, doc_path, raw, body, existing)
    if mode == 'check':
        return {
            'mode': 'check',
            'applied': False,
            'file': rel_file,
            'artifact_id': existing.get('artifact_id'),
            'revision': existing.get('revision'),
            **drift,
        }

    # mode == 'update': strictly non-destructive additive merge!
    merged = copy.deepcopy(existing)
    added_summary = {
        'defined_ids': [],
        'references': [],
        'trace_links': [],
        'evidence': [],
        'repaired_e03_locator': None,
    }
    if drift['missing_defined_ids']:
        merged.setdefault('defined_ids', [])
        for d in drift['missing_defined_ids']:
            merged['defined_ids'].append(d)
            added_summary['defined_ids'].append(d)
    if drift['missing_references']:
        merged.setdefault('references', [])
        for r in drift['missing_references']:
            merged['references'].append(r)
            added_summary['references'].append(r)
    if drift['missing_trace_links']:
        merged.setdefault('trace_links', [])
        for tl in drift['missing_trace_links']:
            merged['trace_links'].append(tl)
            added_summary['trace_links'].append(tl['id'])
    if drift['missing_evidence']:
        merged.setdefault('evidence', [])
        for ev in drift['missing_evidence']:
            merged['evidence'].append(ev)
            added_summary['evidence'].append(ev['path'])
    if not drift['e03_locator_valid'] and merged.get('kind') == 'Epic' and isinstance(merged.get('use_case'), dict):
        merged['use_case']['locator'] = drift['discovered_e03_locator']
        added_summary['repaired_e03_locator'] = drift['discovered_e03_locator']

    changed = (merged != existing)
    applied = False
    if changed and getattr(args, 'apply', False):
        rendered = body + '\n\n' + render_meta_block(merged, style or 'details')
        doc_path.write_bytes(rendered.encode('utf-8'))
        applied = True

    return {
        'mode': 'update',
        'changed': changed,
        'applied': applied,
        'file': rel_file,
        'artifact_id': merged.get('artifact_id'),
        'preserved_revision': merged.get('revision'),
        'preserved_review_verdict': merged.get('review_verdict'),
        'added': added_summary,
        'warnings': {
            'orphan_defined_ids_preserved': drift['orphan_defined_ids'],
            'stale_evidence_pins_preserved_not_overwritten': drift['stale_evidence_pins'],
            'stale_trace_pins_preserved_not_overwritten': drift['stale_trace_pins'],
        },
    }
