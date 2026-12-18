"""One-way Markdown references. Derive usage on demand, never persist a reverse index."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import re


def scan(api, repo, root, dirs, docs, target=None, focus=None, depth='minimal', issue=None):
    base = root / dirs['project'] / '01-domain'
    prefix = base.relative_to(repo).as_posix() + '/'
    paths = sorted(n for n in docs if n.startswith(prefix))
    if not paths:
        return {}
    validator = api['load_validator']()
    anchors, refs, consumers = {}, {}, {}
    index = prefix + 'README.md'
    incoming = {name: set() for name in paths}
    def report(code, path, detail, level='ERROR'):
        if issue is not None:
            issue(level, code, path, detail)

    for name in paths:
        text = docs[name][1]
        visible = validator.unfenced(text)
        explicit = validator.anchors(text)[1]
        if issue is not None and re.search(
                r'<(?:Tên|Mã|Thuật ngữ|Nghĩa|Đơn vị|Phạm vi|Bên|Ví dụ|Mô tả|Mục đích)\b[^<>\n]*>'
                r'|\{\{[^{}\n]+\}\}|\[(?:TODO|TBD|PLACEHOLDER)\]', visible):
            report('domain-placeholder', name, 'Review unfilled template text', 'WARN')
        anchors[name] = set(explicit)
        for value in explicit:
            if not re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*', value) or explicit.count(value) > 1:
                report('domain-anchor', name, value)
        if re.search(r'\b(?:CAP|EPIC)-CRM-\d+\b', visible):
            report('domain-backlink', name, 'Keep CAP/Epic references on the consumer side', 'WARN')

    for name, (meta, text) in docs.items():
        if name not in anchors and meta.get('kind') not in ('Capability', 'Epic'):
            continue
        if issue is None and name != target and not focus:
            continue
        for href in re.findall(r'\[[^\]\n]*\]\(([^)\n]+)\)', validator.unfenced(text)):
            url = urlsplit(href.strip('<>'))
            if url.scheme or url.netloc:
                continue
            path = repo / name
            dest = (path.parent / unquote(url.path)).resolve() if url.path else path
            if not dest.is_relative_to(repo):
                continue
            key = dest.relative_to(repo).as_posix()
            if name in anchors and (any(dest.is_relative_to(root / dirs[k]) for k in ('capabilities','epics'))
                                   or docs.get(key, ({},))[0].get('kind') in ('Capability','Epic')):
                report('domain-backlink', name, href, 'WARN')
            if key not in anchors:
                continue
            if name in anchors and name != key:
                incoming[key].add(name)
            anchor = unquote(url.fragment)
            if anchor and anchor not in anchors[key]:
                report('domain-unstable-anchor', name, href)
            if name == target:
                refs.setdefault(key, set()).add(anchor)
            if focus and focus in (Path(key).stem, key, key[len(prefix):]) and key != name:
                consumers.setdefault(key, set()).add(name)

    if issue is not None:
        for name, sources in incoming.items():
            if name == index or Path(name).name in {'AGENTS.md', 'CLAUDE.md', 'AGENTS.override.md'}:
                continue
            if index not in sources:
                report('domain-index', name, 'Missing direct link from Domain README.md', 'WARN')
            if not sources:
                report('domain-orphan', name, 'No incoming link from another Domain document', 'WARN')

    data = {'root':prefix.rstrip('/'), 'references':[]}
    if target is None:
        data['inventory'] = paths
    if focus:
        data['used_by'] = {key:sorted(users) for key, users in sorted(consumers.items())}
    for key, fragments in sorted(refs.items()):
        entry = dict(path=key, anchors=sorted(fragments - {''}), sha256=api['digest'](repo / key))
        if depth == 'full':
            entry['content'] = docs[key][1]
        data['references'].append(entry)
    return data
