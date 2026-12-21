"""Layout policy and read-only migration planning; no filesystem mutations."""
from __future__ import annotations
from pathlib import Path
import hashlib
import json
import os
import re
from urllib.parse import unquote, urlsplit

KEYS = ('project','capabilities','epics','prototypes')
LEGACY = dict(zip(KEYS, ('00-project','capabilities','epics','prototypes')))
NUMBERED = dict(zip(KEYS, ('00-project','01-capabilities','02-epics','06-prototypes')))


def artifact_paths(ws, error=ValueError):
    layout = ws.get('layout', 'legacy')
    if layout not in ('legacy','numbered'):
        raise error('Unknown layout; expected legacy or numbered')
    result = dict(LEGACY if layout == 'legacy' else NUMBERED)
    if layout == 'numbered' and ws.get('layout_version', 2) < 3:
        result['prototypes'] = '09-prototypes'
    overrides = ws.get('artifact_paths', {})
    if isinstance(overrides, dict) and 'reviews' in overrides:
        raise error('Reviews category is retired; remove artifact_paths.reviews from config. Existing review files are not deleted.')
    if not isinstance(overrides, dict) or set(overrides) - set(KEYS):
        raise error('artifact_paths must map known artifact categories to relative directories')
    if not ws.get('prototype_gate') and 'prototypes' not in overrides:
        result.pop('prototypes')
    result.update(overrides)
    paths = []
    for raw in result.values():
        if not isinstance(raw, str) or not raw or raw == '.' or '\\' in raw or ':' in raw:
            raise error('Invalid artifact directory')
        p = Path(raw)
        if p.is_absolute() or '..' in p.parts:
            raise error('Artifact directory must stay within spec_root')
        if any(p == old or p.is_relative_to(old) or old.is_relative_to(p) for old in paths):
            raise error('Artifact category directories overlap')
        paths.append(p)
    return result


def resolved_layout_paths(repo: Path, ws: dict, error=ValueError) -> dict:
    """Resolve all workstream category prefixes dynamically from config & layout policy (zero hardcoded folder paths)."""
    spec_rel = Path(ws['spec_root']).as_posix().strip('/')
    spec_prefix = (spec_rel + '/') if spec_rel else ''
    dirs = artifact_paths(ws, error)
    proj_dir = dirs['project'].strip('/')
    cap_dir = dirs['capabilities'].strip('/')
    epic_dir = dirs['epics'].strip('/')

    proto_candidates = {'prototypes', '06-prototypes', '09-prototypes'}
    if 'prototypes' in dirs:
        proto_candidates.add(dirs['prototypes'].strip('/'))

    cap_prefixes = tuple(dict.fromkeys([
        f"{spec_prefix}{cap_dir}/",
        f"{spec_prefix}01-capabilities/",
        f"{spec_prefix}capabilities/",
    ]))
    epic_prefixes = tuple(dict.fromkeys([
        f"{spec_prefix}{epic_dir}/",
        f"{spec_prefix}02-epics/",
        f"{spec_prefix}epics/",
    ]))
    proto_prefixes = tuple(f"{spec_prefix}{p}/" for p in sorted(proto_candidates))

    domain_prefix = f"{spec_prefix}{proj_dir}/01-domain/"
    return {
        'spec_root_rel': spec_rel,
        'spec_prefix': spec_prefix,
        'project_prefix': f"{spec_prefix}{proj_dir}/",
        'domain_prefix': domain_prefix,
        'shared_domain_prefix': f"{domain_prefix}00-shared/",
        'decisions_prefix': f"{spec_prefix}{proj_dir}/02-decisions/",
        'assumptions_prefix': f"{spec_prefix}{proj_dir}/03-assumptions/",
        'constraints_prefix': f"{spec_prefix}{proj_dir}/04-constraints/",
        'capabilities_dir': cap_dir,
        'epics_dir': epic_dir,
        'capabilities_prefixes': cap_prefixes,
        'epics_prefixes': epic_prefixes,
        'prototypes_prefixes': proto_prefixes,
    }


def is_domain_rel(rel_path: str, layout_paths: dict) -> bool:
    norm = rel_path.strip('/') + '/'
    return norm.startswith(layout_paths['domain_prefix'])


def is_prototype_rel(rel_path: str, layout_paths: dict) -> bool:
    norm = rel_path.strip('/') + '/'
    return any(norm.startswith(pref) for pref in layout_paths['prototypes_prefixes'])


def is_epic_rel(rel_path: str, meta: dict | None, layout_paths: dict) -> bool:
    if isinstance(meta, dict) and meta.get('kind'):
        return meta.get('kind') == 'Epic'
    norm = rel_path.strip('/') + '/'
    return any(norm.startswith(pref) for pref in layout_paths['epics_prefixes'])


def is_capability_rel(rel_path: str, meta: dict | None, layout_paths: dict) -> bool:
    if isinstance(meta, dict) and meta.get('kind'):
        return meta.get('kind') == 'Capability'
    norm = rel_path.strip('/') + '/'
    return any(norm.startswith(pref) for pref in layout_paths['capabilities_prefixes'])


def plan(api, args):
    repo = args.repo.resolve()
    cfg = api['load_config'](repo, args.config)
    ws = api['select_stream'](cfg, args.workstream)
    root = api['relative'](repo, ws['spec_root'])
    old = artifact_paths(ws, api['KitError'])
    # An explicit migration to a preset removes custom overrides in the candidate only.
    candidate = dict(ws, layout=args.to, layout_version=3)
    candidate.pop('artifact_paths', None)
    new = artifact_paths(candidate, api['KitError'])
    moves, mapping, blockers, historical = [], {}, [], []
    retired = []
    retired_files = set()
    for name in ('06-baselines','07-reports','08-pilot','baselines','reports','pilot'):
        directory = root/name
        if directory.is_symlink():
            blockers.append('Retired category is a symlink: '+directory.relative_to(repo).as_posix())
        elif directory.is_dir():
            files = [p for p in sorted(directory.rglob('*')) if p.is_file() and not p.is_symlink()]
            retired_files.update(files)
            retired.append(dict(path=directory.relative_to(repo).as_posix(), files=[p.relative_to(repo).as_posix() for p in files], action='review-current-content-and-consumers-before-explicit-removal'))
    retirement_consumers = []
    for key in KEYS:
        if key not in old:
            continue
        src, dst = root / old[key], root / new.get(key, old[key])
        if src == dst:
            continue
        src_rel, dst_rel = src.relative_to(repo).as_posix(), dst.relative_to(repo).as_posix()
        if dst.exists() or dst.is_symlink():
            blockers.append('Destination already exists: ' + dst_rel)
        if not src.exists():
            moves.append({'category':key,'from':src_rel,'to':dst_rel,'action':'create-empty-category'})
            continue
        if src.is_symlink() or not src.is_dir():
            blockers.append('Source is not a regular directory: ' + src_rel)
            continue
        moves.append({'category':key,'from':src_rel,'to':dst_rel,'action':'move-directory'})
        for p in sorted(src.rglob('*')):
            if p.is_symlink():
                blockers.append('Symlink requires manual inspection: ' + p.relative_to(repo).as_posix())
            elif p.is_file():
                mapping[p] = dst / p.relative_to(src)
    rewrites, pins, hashes = [], [], {}
    moved_hashes = {p:api['digest'](p) for p in mapping}
    hashes.update({p.relative_to(repo).as_posix():sha for p,sha in moved_hashes.items()})
    # Inspect inbound references as well as the moved files, excluding managed tool packages.
    for directory, dirs, names in os.walk(repo, followlinks=False):
        parent = Path(directory)
        dirs[:] = [d for d in dirs if d not in {'.git','__pycache__','node_modules','.venv'}
                   and not (parent/d).is_symlink()
                   and not ((parent/d).relative_to(repo).parts[0] in {'.agents','.claude','.codex'} and d == 'skills')]
        for name in sorted(names):
            p = parent/name
            if p.is_symlink() or p.suffix not in {'.md','.json'}:
                continue
            try:
                text = p.read_text(encoding='utf-8')
            except (UnicodeError, OSError):
                continue
            rel = p.relative_to(repo).as_posix()
            hashes[rel] = api['digest'](p)
            meta = None
            if p.suffix == '.md':
                try:
                    meta = api['metadata'](text)
                except api['KitError']:
                    pass
            if meta and meta.get('kind') in {'Baseline','Review','Pilot','Report'}:
                historical.append(rel)
            # JSON and inline canonical locators can pin a path or digest without a Markdown link.
            mentioned = [str(src.relative_to(repo).as_posix()) for src in mapping
                         if src.relative_to(repo).as_posix() in text or moved_hashes[src] in text]
            if mentioned:
                pins.append({'path':rel,'references_to_moved_files':mentioned,'action':'inspect-locators-and-revision-pins'})
            links = re.findall(r'\[[^\]\n]+\]\(([^)\s]+)\)',text) if p.suffix == '.md' else []
            # Include structured reference path strings; unrelated strings are ignored by target resolution.
            links += re.findall(r'"(?:path|references)"\s*:\s*"([^"\n]+)"',text)
            if meta and isinstance(meta.get('references'),list):
                links += [v for v in meta['references'] if isinstance(v,str)]
            for href in sorted(set(links)):
                url = urlsplit(href)
                if url.scheme or url.netloc or Path(url.path).is_absolute():
                    continue
                target = (p.parent/unquote(url.path)).resolve() if url.path else p
                if target in retired_files:
                    retirement_consumers.append(dict(path=rel, reference=href, target=target.relative_to(repo).as_posix()))
                if target not in mapping and p not in mapping:
                    continue
                new_source, new_target = mapping.get(p,p), mapping.get(target,target)
                rewritten = Path(os.path.relpath(new_target,new_source.parent)).as_posix()
                rewritten += ('#'+url.fragment) if url.fragment else ''
                if rewritten != href:
                    rewrites.append({'path':rel,'new_path':new_source.relative_to(repo).as_posix(),
                                     'old_link':href,'suggested_link':rewritten})
    candidate_cfg = json.loads(json.dumps(cfg))
    index = next(i for i,w in enumerate(cfg['workstreams']) if w['id'] == ws['id'])
    candidate_cfg['workstreams'][index] = candidate
    material = {'config':cfg,'hashes':hashes,'moves':moves,'rewrites':rewrites}
    return {'mode':'dry-run','workstream':ws['id'],'from_layout':ws.get('layout','legacy'),'to_layout':args.to,
            'retired_categories':retired,'retired_category_consumers':retirement_consumers,
            'moves':moves,'link_rewrites':rewrites,'locator_or_hash_impacts':pins,
            'evidence_to_recheck':sorted(historical),'blockers':blockers,
            'candidate_config':candidate_cfg,'snapshot_sha256':hashlib.sha256(json.dumps(material,sort_keys=True).encode()).hexdigest(),
            'automatic_apply_supported':False,
            'note':'Plan only; no files/config/receipts changed. Link suggestions are not a complete parser for prose or embedded scripts. Keep files unchanged during planning; apply migration only after reference/evidence review. History belongs in Git, not new archives. A separately authorized migration must reconcile every inbound reference, re-review changed revisions and rerun doctor/lint. No apply flag is provided.'}
