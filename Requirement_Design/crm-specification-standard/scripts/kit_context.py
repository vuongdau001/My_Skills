"""Read-only, reproducible project navigation. No inference of business authority."""
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import unquote, urlsplit
import re

PURPOSES = {
    'discover': 'crm-setup-project', 'author': 'crm-specify-epic',
    'refine': 'crm-specify-epic', 'review': 'crm-review-specification',
    'implement': 'crm-design-solution', 'test': 'crm-review-specification',
    'impact': 'crm-assess-change',
}
SECTIONS = {
    'backend': '03 04 05 06 07 09 10 11 12 13 14 16',
    'frontend': '03 05 06 07 08 10 14 16',
    'test': '03 04 05 06 07 08 09 10 11 12 14 16',
    'implement': '03 04 05 06 07 08 09 10 13 14 16',
    'review': '01 03 05 07 14 16', 'impact': '03 05 09 14 16',
}
HEAD = re.compile(r'^(#{2,6})[ \t]+(.+)$')
ID = re.compile(r'\b[A-Z]+-CRM-\d{3,}\b')


def traverse(edges, start):
    seen = {start}
    queue = deque([start])
    while queue:
        source = queue.popleft()
        for target in sorted(edges.get(source, ())):
            if target not in seen:
                seen.add(target)
                queue.append(target)
                yield target, source


def navigation(api, repo, ws, target, purpose, focus, depth, overlap_scan=None):
    records = api['support']('records')
    root = api['relative'](repo, ws['spec_root'])
    owners, forward, reverse = (defaultdict(set) for _ in range(3))
    docs, issues = {}, []
    reasons = defaultdict(list)
    for path in sorted(root.rglob('*.md')):
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
            continue
        name = path.relative_to(repo).as_posix()
        try:
            body = path.read_text(encoding='utf-8')
            meta = api['metadata'](body) or {}
        except (api['KitError'], UnicodeError, OSError) as exc:
            issues.append(dict(path=name, problem=str(exc)))
            continue
        docs[name] = meta, body
        rows = list(records.entries(meta))
        keys = meta.get('defined_ids', [])
        for key in keys if isinstance(keys, list) else []:
            if isinstance(key, str):
                owners[key].add(name)
        for row in [meta, *rows]:
            source = row.get('artifact_id' if row is meta else 'id')
            if not isinstance(source, str):
                continue
            owners[source].add(name)
            links = row.get('trace_links', [])
            for link in links if isinstance(links, list) else []:
                if not isinstance(link, dict) or not isinstance(link.get('id'), str):
                    continue
                edge = records.dependency(source, link['id'], link.get('relation'))
                if edge:
                    a, b = edge
                    forward[a].add(b)
                    reverse[b].add(a)
                    reasons[a,b].append(dict(relation=link.get('relation'), declared_by=source,
                                             ref=link.get('path')))

    if overlap_scan is not None:
        tool = api['support']('overlap')
        own_mod = api['support']('ownership')
        layout_mod = api['support']('layout')
        lpaths = layout_mod.resolved_layout_paths(repo, ws, api['KitError'])
        dyn_roles = set()
        for d_rel, (_, d_body) in docs.items():
            if layout_mod.is_domain_rel(d_rel, lpaths):
                dyn_roles.update(own_mod._extract_roles_from_domain_tables(d_body.splitlines()))
        plan = tool.scope(docs, target, overlap_scan)
        return dict(**plan, issues=issues, candidates=tool.compare(docs, plan['documents'], dynamic_roles=dyn_roles))

    def locate(key):
        paths = sorted(owners.get(key, ()))
        if len(paths) != 1:
            return dict(id=key, status='ambiguous' if paths else 'missing', paths=paths)
        name = paths[0]
        meta = docs[name][0]
        row = next((r for r in records.entries(meta) if r.get('id') == key), {})
        return dict(id=key, path=name, kind=row.get('kind', meta.get('kind')),
                    revision=row.get('revision', meta.get('revision')),
                    sha256=api['digest'](repo/name), status='located')

    result = dict(issues=issues, dependencies=[], consumers=[], candidates=[], sections=[],
                  evidence_paths=[], decision_headings=[], verification_refs=[])
    domain = api['support']('domain').scan(
        api, repo, root, api['artifact_paths'](ws), docs,
        locate(target).get('path') if target else None, focus if purpose == 'impact' else None, depth)
    if domain:
        result['domain'] = domain
    if not target:
        result['inventory'] = [dict(id=m['artifact_id'], path=n, revision=m.get('revision'))
                               for n,(m,_) in docs.items() if m.get('kind') in ('Capability','Epic')
                               and m.get('artifact_id')]
        return result
    info = result['target'] = locate(target)
    if info['status'] != 'located':
        return result
    name = info['path']
    meta, body = docs[name]
    if (meta.get('artifact_id') == target and meta.get('kind') in ('Epic','Capability')
            and depth != 'minimal' and purpose in ('review','refine','author','impact')):
        result['overlap_review'] = api['support']('overlap').scope(docs,target,purpose in ('review','impact'))
    if meta.get('kind') == 'Capability' and purpose in ('author', 'refine', 'review'):
        result['reading_order'] = ['sources', 'C01–C04', 'C05', 'C06', 'C07–C08', 'consumers']
    elif meta.get('kind') == 'Epic' and purpose in ('author', 'refine', 'review'):
        result['reading_order'] = ['capability_scope', 'E01–E04', 'E05–E13', 'E14–E16']
        result['capability_scope'] = []
        links = meta.get('trace_links', [])
        if not isinstance(links, list):
            links = []
        for parent in dict.fromkeys(link.get('id') for link in links
                                    if isinstance(link, dict) and link.get('relation') == 'parent'
                                    and isinstance(link.get('id'), str)):
            entry = locate(parent)
            if entry.get('kind') == 'Capability':
                source = docs[entry['path']][1]
                entry['sections'] = []
                fence = ''
                for i, line in enumerate(source.splitlines(), 1):
                    if line.startswith(('~~~', '```')):
                        fence = '' if fence == line[:3] else fence or line[:3]
                    elif not fence and re.match(r'^## C0[1-8]\b', line):
                        entry['sections'].append(dict(line=i, title=line[3:]))
            result['capability_scope'].append(entry)
    for field, graph in [('dependencies', forward), ('consumers', reverse)]:
        for key, via in traverse(graph, target):
            if depth == 'minimal' and via != target:
                continue
            if field == 'consumers' and via != target and purpose != 'impact' and depth != 'full':
                continue
            if via != target and depth != 'full' and field == 'dependencies':
                result.setdefault('indirect_ids', []).append(key)
                continue
            edge = (via,key) if field == 'dependencies' else (key,via)
            result[field].append(dict(locate(key), via=via, links=reasons[edge]))
    if depth == 'minimal':
        return result
    # Candidates remain distinct from declared links. Never open arbitrary Markdown destinations.
    related = {d['id'] for d in result['dependencies'] + result['consumers']}
    visible = api['without_fences'](body)
    for key in sorted(set(ID.findall(visible)) - related - {target}):
        if key in owners and name not in owners[key]:
            result['candidates'].append(dict(locate(key), reason='mentioned in target'))
    if purpose == 'impact' or depth == 'full':
        for other, (_, text) in docs.items():
            if other != name and (target in ID.findall(api['without_fences'](text)) or
                                  (repo/name).name in text):
                result['candidates'].append(dict(path=other, reason='mentions target'))
    if purpose == 'impact' and focus and focus not in ('backend','frontend','test'):
        for other, (_, text) in docs.items():
            if other != name and focus.casefold() in api['without_fences'](text).casefold():
                result['candidates'].append(dict(path=other, reason='focus term'))
    evidence = meta.get('evidence', [])
    for ref in evidence if isinstance(evidence, list) else []:
        if isinstance(ref, dict) and isinstance(ref.get('path'), str):
            url = urlsplit(ref['path'])
            if url.scheme or url.netloc or Path(unquote(url.path)).is_absolute():
                issues.append(dict(path=name, problem='external or absolute evidence not checked'))
                continue
            path = (repo/name).parent.joinpath(unquote(url.path)).resolve() if url.path else repo/name
            if path.is_relative_to(repo) and path.is_file():
                result['evidence_paths'].append(dict(path=path.relative_to(repo).as_posix(),
                    pin_matches=api['digest'](path)==ref['sha256'] if ref.get('sha256') else None))
            else:
                issues.append(dict(path=name, problem='missing or external evidence'))
    selected = SECTIONS.get(focus, SECTIONS.get(purpose, '')).split()
    query = focus.casefold() if focus and focus not in ('backend','frontend','test') else None
    current, heading, fence, start = '', '', '', 0
    snippets, review_lines = [], []
    lines = body.splitlines()
    for number, line in enumerate(lines, 1):
        if line.startswith(('~~~','```')):
            fence = '' if fence == line[:3] else fence or line[:3]
            continue
        if fence:
            continue
        match = HEAD.match(line)
        if match:
            heading = match[2]
            start = number
            if len(match[1]) == 2:
                current = heading[:3]
                if depth == 'full' or not selected or not current.startswith('E') or current[1:] in selected:
                    result['sections'].append(dict(line=number, title=heading))
            elif current in ('E16','C08') and ('?' in heading or re.search(r'\bQ-CAP\d+-\d+\b|\bQ\d+|[-_]Q\d+', heading)):
                result['decision_headings'].append(dict(line=number, title=heading))
        if current in ('E16','C08') and line.startswith('|') and re.search(r'(?i)chưa|chờ|cần chốt|gap|BL-\d+',line):
            review_lines.append(number)
        if query and query in line.casefold():
            snippets.append(dict(line=number, heading=heading, text=line[:320]))
        if purpose in ('test','implement','review') and current == 'E14' and line.strip():
            ids = re.findall(r'\b(?:AC-CRM-\d+|BR-CRM-\d+|OUT\d+|B\d{2,}|STP\d+|[A-Z0-9]+-Q\d+)\b', line)
            if ids:
                result['verification_refs'].append(dict(line=number, section_line=start, ids=list(dict.fromkeys(ids))))
    if purpose in ('test','implement','review') and meta.get('kind') == 'Epic':
        refs = {key for row in result['verification_refs'] for key in row['ids']}
        defined = set(re.findall(r'\b(?:BR-CRM-\d+|OUT\d+|B\d{2,}|STP\d+)\b', visible))
        result['check_for_missing_e14_refs'] = sorted(defined - refs)
    if review_lines:
        result['decision_review_lines'] = review_lines
    if query:
        result.update(matches=snippets[:15], matches_total=len(snippets))
    if depth == 'full':
        result['target_text'] = body
    return result
