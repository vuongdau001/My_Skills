"""Structural checks for the Epic–Use Case policy."""
import re

POLICY = 'use-case-v1'
LEGACY = 'legacy'
ANCHOR = re.compile(r'#[^\s#]+')


COVERS_E03 = re.compile(r'<!--\s*crm:covers\s+([CE0-9,\s]+?)\s*-->', re.I)


def _find_e03_span(raw_visible):
    lines = raw_visible.splitlines()
    for i, line in enumerate(lines):
        if not line.startswith('## '):
            continue
        has_e03 = bool(re.match(r'^##\s+\**E03\b', line))
        if not has_e03:
            for j in range(i + 1, min(len(lines), i + 5)):
                s = lines[j].strip()
                if not s or s.startswith('<a '):
                    continue
                cm = COVERS_E03.search(s)
                if cm and 'E03' in re.findall(r'\b[CE]\d\d\b', cm.group(1).upper()):
                    has_e03 = True
                    break
                if not cm:
                    break
        if has_e03:
            end = next((k for k in range(i + 1, len(lines)) if lines[k].startswith('## ')), len(lines))
            return i, end
    return None, None


def case_anchors(api, source):
    validator = api['load_validator']()
    raw_visible = validator.unfenced(source)
    start, end = _find_e03_span(raw_visible)
    if start is None:
        return set()
    visible = re.sub(r'<!--.*?-->', lambda m: '\n' * m[0].count('\n'), raw_visible, flags=re.S)
    lines = visible.splitlines()
    e03_body = '\n'.join(lines[start + 1:end])
    _, all_explicit = validator.anchors(visible)
    _, local_explicit = validator.anchors(e03_body)
    result = {'#' + validator.normalize_fragment(name) for name in local_explicit
              if all_explicit.count(name) == 1}
    # Compute slugs once over the whole document, so repeated headings outside
    # E03 cannot make a local slug accidentally bind to a different section.
    result.update('#' + slug for slug, _, line in validator.heading_anchors(source)
                  if start <= line < end)
    return result


def legacy_case_id(meta):
    binding = meta.get('use_case')
    if meta.get('kind') == 'Epic' and isinstance(binding, dict):
        value = binding.get('id')
        if isinstance(value, str) and re.fullmatch(r'MOD-CRM-\d{3,}', value):
            return value
    return None


def audit(api, repo, cfg, ws, all_docs, metas, definitions, scope, issue, gate, selected):
    legacy_claims = {}
    for stream in cfg['workstreams']:
        root = api['relative'](repo, stream['spec_root'])
        epic_dirs = (root / api['artifact_paths'](stream)['epics'], root / 'epics', root / '02-epics')
        for path, source in all_docs.items():
            if not path.is_relative_to(root):
                continue
            name = path.relative_to(repo).as_posix()
            meta = metas.get(path, {})
            epic = meta.get('kind') == 'Epic' or (
                not meta and (any(path.is_relative_to(d) for d in epic_dirs)
                              or re.match(r'^# EPIC-CRM-\d{3,}\b', source)))
            if not epic:
                if stream == ws and ('epic_policy' in meta or 'use_case' in meta):
                    issue('ERROR', 'epic-policy', name, 'Only an Epic can declare a Use Case binding')
                continue
            binding = meta.get('use_case')
            legacy_id = legacy_case_id(meta)
            if legacy_id:
                legacy_claims.setdefault(legacy_id, []).append(name)
            if selected:
                owned = api['legacy_definitions'](source) if not meta else {
                    i for i in scope if name in definitions.get(i, ())
                }
                applies = bool(scope & owned) or legacy_id in scope
            else:
                applies = stream == ws and (gate == 'draft' or meta.get('work_status') != 'cancel')
            if not applies:
                continue
            if 'epic_policy' not in meta and 'use_case' not in meta:
                issue('WARN' if gate == 'draft' else 'ERROR', 'epic-legacy', name,
                      'Legacy Epic; migrate the delivery scope to use-case-v1 before a delivery gate')
                continue
            if meta.get('epic_policy') != POLICY:
                issue('ERROR', 'epic-policy', name, 'Epic binding requires epic_policy=use-case-v1')
                continue
            if not isinstance(binding, dict) or binding.get('level') != 'user-goal':
                issue('ERROR', 'epic-use-case', name, 'Expected one use_case object with level=user-goal and an E03 locator')
                continue
            identity, revision = meta.get('artifact_id'), meta.get('revision')
            if not (isinstance(identity, str) and re.fullmatch(r'EPIC-CRM-\d{3,}', identity)
                    and isinstance(revision, str) and revision.strip()):
                issue('ERROR', 'epic-use-case', name, 'Use Case owner requires an Epic ID and nonempty revision')
            if 'id' in binding:
                declared = meta.get('defined_ids')
                if not legacy_id or not isinstance(declared, list) or declared.count(legacy_id) != 1:
                    issue('ERROR', 'epic-use-case-owner', name, 'Legacy Use Case ID must be a MOD ID defined once by the Epic')
                else:
                    issue('WARN', 'epic-use-case-legacy-id', name,
                          'Use Epic ID, revision and an E03 locator for new Use Case references')
            locator = binding.get('locator')
            if not (isinstance(locator, str) and ANCHOR.fullmatch(locator)
                    and '#' + api['load_validator']().normalize_fragment(locator[1:]) in case_anchors(api, source)):
                issue('ERROR', 'epic-use-case-locator', name, 'Use Case locator must resolve to an E03 heading or a unique legacy explicit anchor')

    for identity, paths in legacy_claims.items():
        if len(paths) > 1:
            issue('ERROR', 'duplicate-use-case', ', '.join(sorted(paths)), identity)
