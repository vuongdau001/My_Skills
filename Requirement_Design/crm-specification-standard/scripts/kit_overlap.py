"""Read-only candidate search. A match never constitutes a finding or approval."""
from collections import defaultdict
from itertools import combinations
import hashlib
import re
import unicodedata

GUIDE = 'references/content-ownership.md'
IDS = re.compile(r'\b(?:[A-Z]+-CRM-\d+|CTL\d+|ACC\d+|[BCOE]\d{2}|STP\d+|OUT\d+|FLOW\d+|DT\d+|[A-Z0-9]+-Q\d+)\b')
PAIRS = {'C01':'C05','C02':'C07','C05':'E04 E05 E06 E07','C06':'E01',
         'C07':'E14','C08':'E16','E03':'E04 E05 E06 E07 E10 E14','E05':'E06 E14',
         'E09':'E10 E14','E10':'E14'}
SECTION = re.compile(r'^##\s+\**([CE]\d\d)\b')


def parents(meta):
    return {x['id'] for x in (meta.get('trace_links') or [])
            if isinstance(x, dict) and x.get('relation') == 'parent' and isinstance(x.get('id'), str)}


def scope(docs, target, include_epics=False):
    by_id = defaultdict(list)
    for path,(meta,_) in docs.items():
        if meta.get('kind') in ('Capability','Epic') and isinstance(meta.get('artifact_id'),str):
            by_id[meta['artifact_id']].append(path)
    selected = {target}
    gaps = []
    if len(by_id[target]) == 1:
        meta = docs[by_id[target][0]][0]
        caps = {target} if meta['kind']=='Capability' else parents(meta)
        if not caps:
            gaps.append(dict(id=target, problem='missing parent'))
        if target in caps and meta['kind']=='Epic':
            gaps.append(dict(id=target, problem='self parent'))
        selected.update(caps)
        if include_epics:
            selected.update(m['artifact_id'] for m,_ in docs.values()
                            if m.get('kind')=='Epic' and isinstance(m.get('artifact_id'),str)
                            and caps & parents(m))
    else:
        caps = set()
    rows = []
    for key in sorted(selected, key=lambda i:(i not in caps,i)):
        paths = by_id[key]
        if len(paths)!=1:
            gaps.append(dict(id=key, problem='ambiguous' if paths else 'missing', paths=paths))
            continue
        path = paths[0]
        m,body = docs[path]
        if key in caps and m['kind']!='Capability':
            gaps.append(dict(id=key, problem='invalid parent kind'))
            continue
        if not m.get('revision'):
            gaps.append(dict(id=key, problem='missing revision'))
        sections = {s.group(1):n for n,line in visible(body) if (s:=SECTION.match(line))}
        rows.append(dict(id=key,path=path,revision=m.get('revision'),sections=sections))
    return dict(documents=rows,gaps=gaps,guide=GUIDE,compare=PAIRS)


def visible(body):
    fence = None
    for n,line in enumerate(body.splitlines(),1):
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})',line)
        if fence:
            if marker and marker[1].startswith(fence) and not line[marker.end():].strip():
                fence = None
        elif marker:
            fence = marker[1]
        else:
            yield n,line


def blocks(doc, body):
    section = heading = ''
    table = False
    for n,line in visible(body):
        in_table = line.strip().startswith('|')
        header = in_table and not table
        table = in_table
        if header:
            continue
        if line.startswith('## '):
            match = SECTION.match(line)
            section = match[1] if match else ''
        if line.startswith('#'):
            heading = line.lstrip('# *').rstrip('*')
            continue
        if not section or not line.strip():
            continue
        raw = unicodedata.normalize('NFC',re.sub(r'\[([^]]*)\]\([^)]*\)',r'\1',line))
        clean = IDS.sub(' ',raw)
        words = re.findall(r'\w+',clean.casefold())
        if len(words)<3 or line.strip().startswith('<!--'):
            continue
        keys = set()
        if len(words)>=10:
            keys.add(('same-text',' '.join(words)))
        # Retain operators, negation and numbers. Avoid treating Markdown bullets as multiplication.
        expression = clean.strip().lstrip('-* ').replace('`','')
        for formula in re.findall(r'\b\w+\s*=\s*[^|,;。]{1,90}',expression):
            if re.search(r'[+*/×÷-]',formula):
                keys.add(('formula',re.sub(r'\s+','',formula.casefold().rstrip('.'))))
        # Only single-token identifier lists. Skip source rows, role rosters and prose fragments.
        for group in re.findall(r'(?:\b[\w`-]+\s*[,;]\s*){2,}[\w`-]+',clean):
            fields = sorted(set(re.findall(r'\w+',group)))
            roles = {'ba','business','fc','bul','gl','am','lead','qa','dev','tl','ams','pmo','ops','po','pm'}
            if (len(fields)>=3 and not all(f.casefold() in roles for f in fields) and all(f.isascii() and not f.isdigit() for f in fields)
                    and any(not f.isupper() and (f[0].isupper() or '_' in f or f in raw.split('`')[1::2]) for f in fields)):
                keys.add(('field-list',', '.join(sorted(f.casefold() for f in fields))))
        yield dict(id=doc['id'],path=doc['path'],line=n,section=section,
                   heading=heading,excerpt=raw[:210]),keys,set(words)


def compare(docs, rows):
    groups = defaultdict(list)
    topics = defaultdict(list)
    for doc in rows:
        for loc,keys,words in blocks(doc,docs[doc['path']][1]):
            for key in keys:
                groups[key].append(loc)
            if len(words)>=10:
                for ref in sorted(set(re.findall(r'\b(?:BR-CRM-\d+|CTL\d+|DT\d+|[A-Z0-9]+-Q\d+)\b',loc['excerpt']))):
                    topics[ref].append((loc,words))
    results = []
    def add(kind,signal,places):
        if len({(p['path'],p['line']) for p in places})<2:
            return
        results.append(dict(reason=kind,signal=signal[:160],locations=places,
                            review='Identify the governing clause. Keep distinct actions, evidence and tests.'))
    for (kind,signal),places in sorted(groups.items()):
        add(kind,signal,places)
    seen = set()
    for ref,items in sorted(topics.items()):
        for (a,x),(b,y) in combinations(items,2):
            pair = (a['path'],a['line'],b['path'],b['line'])
            if pair in seen or x==y or len(x & y)/len(x | y)<0.65:
                continue
            seen.add(pair)
            add('similar-control',ref,[a,b])
    return results


def inventory(api, path, target):
    body = path.read_text(encoding='utf-8')
    meta = api['metadata'](body)
    if not meta or meta.get('artifact_id') != target or meta.get('kind') not in ('Capability','Epic'):
        raise api['KitError']('Baseline and target must describe the same artifact')
    text = '\n'.join(line for _,line in visible(body))
    return dict(revision=meta.get('revision'),sha256=hashlib.sha256(body.encode()).hexdigest(),
                kind=meta['kind'],defined_ids=set(meta.get('defined_ids',[])),
                locators=set(IDS.findall(text)),headings=set(IDS.findall('\n'.join(
                    line for line in text.splitlines() if line.startswith('#')))),
                links=set(re.findall(r'\]\(([^)]+)\)',text)),
                trace_links={(l.get('relation','')+' '+l['id']) for l in meta.get('trace_links',[])
                             if isinstance(l,dict) and 'id' in l})


def delta(api, repo, ws, data, args):
    path = api['relative'](repo,args.before)
    if path.is_relative_to(api['relative'](repo,ws['spec_root'])) or path.suffix.lower()!='.md' or not path.is_file():
        raise api['KitError']('Use an existing Markdown baseline outside spec_root and inside the repository')
    current = next(d for d in data['documents'] if d['id']==args.target)
    old = inventory(api,path,args.target)
    new = inventory(api,repo/current['path'],args.target)
    if old['kind']!=new['kind']:
        raise api['KitError']('Baseline kind mismatch')
    return dict(before=old['revision'],after=new['revision'],before_sha256=old['sha256'],
                after_sha256=new['sha256'],changes={k:dict(removed=sorted(old[k]-new[k]),
                added=sorted(new[k]-old[k])) for k in old if isinstance(old[k],set)})


def run(api,args):
    repo = args.repo.resolve()
    ws = api['select_stream'](api['load_config'](repo,args.config),args.workstream)
    if not api['relative'](repo,ws['spec_root']).is_dir():
        raise api['KitError']('Missing spec_root')
    data = api['support']('context').navigation(api,repo,ws,args.target,'review',None,'focused',
                                                overlap_scan=args.include_epics)
    if getattr(args,'before',None) and any(d['id']==args.target for d in data['documents']):
        data['preservation'] = delta(api, repo, ws, data, args)
    data.update(workstream=ws['id'],target=args.target,semantic_approval=False,
                valid=not data['gaps'] and not data['issues'],
                note='Review candidates only. Absence of matches does not establish coverage. Use metadata parent links to verify scope.')
    return data
