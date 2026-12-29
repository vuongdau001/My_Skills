"""Optional, read-only test design and evidence review. No CRM access."""
from __future__ import annotations
from datetime import datetime
from pathlib import Path
import copy
import hashlib
import json
import re


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def field(row, key):
    value = row.get(key)
    require(isinstance(value, str) and value.strip(), f"{row.get('id', '?')}: missing {key}")
    return value


def rows(items, label, keys=()):
    require(isinstance(items, list), f'{label}: expected list')
    out = {}
    for item in items:
        require(isinstance(item, dict), f'{label}: expected object')
        key = field(item, 'id')
        require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:#-]*', key)
                and key not in ('constructor', 'prototype', 'toString', 'valueOf')
                and key not in out, f'{label}: invalid/duplicate ID {key}')
        for name in keys:
            field(item, name)
        out[key] = item
    return out


def refs(item, key, inventory, optional=False):
    values = item.get(key, [] if optional else None)
    require(isinstance(values, list) and (optional or values)
            and all(isinstance(v, str) and v in inventory for v in values)
            and len(set(values)) == len(values), f"{item['id']}: invalid {key} {values}")
    return values


def inventory(text):
    section = 'Intro'
    source = {}
    lines = text.splitlines()
    fence = None
    body_started = False
    for n, line in enumerate(lines, 1):
        t = line.strip()
        if not t:
            continue
        next_line = lines[n].strip() if n < len(lines) else ''
        if fence:
            kind = 'diagram' if fence[1] else 'editorial'
            if re.fullmatch(re.escape(fence[0][0]) + '{' + str(len(fence[0])) + ',}', t):
                fence, kind = None, 'editorial'
        elif (start := re.match(r'^(`{3,}|~{3,})(.*)', t)):
            fence = (start[1], start[2].strip().lower() == 'mermaid')
            kind = 'editorial'
        elif re.match(r'^#{1,6} ',t):
            section = t.lstrip('# ').strip()
            if t.startswith('## '):
                body_started = True
            kind = 'editorial'
        elif (t.startswith(('> Tài liệu','*Căn cứ* —','*Truy vết* —','*Truy vết:', '*Nguồn:', '**Nguồn:', '<details','</details','<summary','---'))
              or re.fullmatch(r'\|?[\s|:-]*---[\s|:-]*',t)
              or (t.startswith('|') and (not body_started or re.match(r'^\|\s*:?-{3}',next_line)))):
            kind = 'editorial'
        else:
            kind = 'normative'
        ident = 'L' + str(n)
        source[ident] = dict(id=ident, section=section, text=line, hash=digest(line),
                             obligations=[], context=[], reason='', kind=kind)
    return source


def canonical(value):
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False))


def trace(design):
    """Compare declared coverage with an independently maintained inventory."""
    cases = {c['id']: sorted(x['obligationId'] for x in c['checks']) for c in design['cases']}
    decisions = {}
    for q in design['questions']:
        decisions[q['id']] = {
            op['id']: {x['id']: x.get('mode', 'check') for x in op.get('changes', [])}
            for op in q['options']}
    obligations = {o['id']: [o.get('question', ''), sorted(o['sources']), o.get('pending', False)]
                   for o in design['obligations']}
    return dict(cases=cases, obligations=obligations, decisions=decisions)


def decision_text(design):
    return {q['id']: canonical([q['title'], q.get('prompt'), q.get('sources'), q['options']])
            for q in design['questions']}


def compare_trace(expected, design):
    actual = trace(design)
    if 'execution' in expected:
        require(canonical(expected['execution'])==canonical(execution_map(design)),'EXECUTION_DRIFT: proof scope changed')
        require(all(len(expected['execution'][c['id']])==len(c['checks']) for c in design['cases']),
                'Missing check proof')
    for name in ('decisions', 'obligations', 'cases'):
        wanted = expected.get(name)
        require(isinstance(wanted, dict), 'Missing inventory '+name)
        for key in sorted(set(wanted) | set(actual[name])):
            require(key in wanted and key in actual[name] and wanted[key] == actual[name][key],
                    f'COVERAGE_DRIFT {name} {key}: reconcile with the requirement inventory')
    for qid, signature in decision_text(design).items():
        require(expected.get('decisionText',{}).get(qid)==signature, 'DECISION_DRIFT '+qid)
    linked = {oid for ids in actual['cases'].values() for oid in ids}
    require(linked == set(actual['obligations']), 'Uncovered obligations '+str(sorted(set(actual['obligations'])-linked)))
    for oid, (qid, _, pending) in actual['obligations'].items():
        require(bool(qid) == pending, 'Decision state mismatch '+oid)
        if qid:
            for case, ids in actual['cases'].items():
                if oid in ids:
                    require(qid in actual['decisions'] and all(case in impact for impact in actual['decisions'][qid].values()),
                            'Missing decision impact '+qid+' '+case)
    for q in design['questions']:
        changes = list(actual['decisions'][q['id']].values())
        require(changes and all(set(x)==set(changes[0]) for x in changes),
                'Incomplete option matrix '+q['id'])
        require(changes[0] or any(o.get('gap') for o in q['options']), 'Missing impact or gap '+q['id'])
        for option in q['options']:
            for x in option.get('changes', []):
                require(x.get('mode','check') in ('check','skip','add','replace'), 'Invalid impact '+q['id'])


def basis(book, target):
    """Material used to bind the design to reviewed inputs, not local file locations."""
    local = book['targets'][target]
    shared = {}
    for rule, entry in book.get('shared',{}).items():
        if target in entry['members']:
            shared[entry['members'][target]] = dict(id=rule, members=entry['members'],
                reason=field(entry,'reason'),state=entry['state'],sources=entry['sources'])
    return dict(dependencies=book['sources'],shared=shared,incompatible=local.get('incompatible',[]),
                inventoryHash=canonical(local),gaps=sorted(q for q,ops in local['decisions'].items() if not any(ops.values())))


def validate_contract(design, book, resolve, read, choices=None):
    """Resolve only repo-relative dependencies. Selection is a preview, never approval."""
    target = design['target']
    require(book.get('schema') == 'review-contract-1' and target in book.get('targets',{}), 'Missing review contract '+target)
    local = book['targets'][target]
    if 'lineReview' in local:
        require('execution' in local,'Missing execution inventory')
    compare_trace(local, design)
    pins = book.get('sources', {})
    require(pins, 'Missing dependency pins')
    for name, sha in pins.items():
        path = resolve(name)
        require(path.is_file() and path.suffix.lower() in ('.md','.txt','.csv') and
                digest(path.read_text(encoding='utf-8')) == sha, 'STALE_DEPENDENCY '+name)
    peers = {target: design}
    for rule, entry in book.get('shared', {}).items():
        members = entry['members']
        require(len(members) >= 2 and len(entry['options']) >= 2, 'Incomplete shared decision '+rule)
        labels = entry['options']
        for member, qid in members.items():
            require(member in book['targets'], 'Unknown peer '+member)
            if member not in peers:
                peer = read(book['targets'][member]['file'])
                require(peer['target']==member and peer.get('schema')=='review-2' and
                        peer.get('contract')==design['contract'], 'Wrong peer '+member)
                compare_trace(book['targets'][member], peer)
                require(peer.get('basisHash')==canonical(basis(book,member)), 'STALE_BASIS '+member)
                peers[member] = peer
            q = next((q for q in peers[member]['questions'] if q['id']==qid), None)
            require(q and {op['id']:op['label'] for op in q['options']}==labels,
                    'SHARED_DRIFT '+rule+' '+member)
            require(all(op.get('changes') for op in q['options']), 'Missing shared cases '+qid)
        require(entry['state'] in ('conflict','open','proposed') and entry['sources'] and
                all(ref in pins for ref in entry['sources']), 'Missing shared basis '+rule)
    choices = choices if choices is not None else {}
    require(isinstance(choices,dict),'Expected a question-to-option object')
    selection = dict(choices)
    for rule, entry in book.get('shared',{}).items():
        ids = entry['members'].values()
        picked = {field(choices,q) for q in ids if q in choices}
        require(len(picked)<=1,'CONFLICTING_CHOICES '+rule)
        if picked:
            selection.update(dict.fromkeys(ids,next(iter(picked))))
    questions = {q['id']:q for q in design['questions']}
    for qid in selection:
        require(qid in questions or any(qid in x['members'].values() for x in book['shared'].values()),
                'Unknown choice '+qid)
    impact = {}
    for member, peer in peers.items():
        for q in peer['questions']:
            if q['id'] not in selection:
                continue
            op = next((x for x in q['options'] if x['id']==selection[q['id']]),None)
            require(op is not None,'Unknown option '+q['id'])
            for change in op.get('changes', []):
                impact.setdefault(member,{}).setdefault(change['id'],[]).append(
                    dict(question=q['id'],mode=change.get('mode','check'),expected=change['expected']))
    for changes in impact.values():
        for cid, group in changes.items():
            require(len({x['mode'] for x in group} & {'skip','add','replace'})<=1,'Conflicting applicability '+cid)
            if any(x['mode']=='skip' for x in group):
                changes[cid] = [x for x in group if x['mode']=='skip']
    warnings = []
    for rule in local.get('incompatible',[]):
        for qid, option in rule['when'].items():
            require(qid in questions and option in local['decisions'][qid], 'Invalid combination '+qid)
        if all(selection.get(k)==v for k,v in rule['when'].items()):
            warnings.append(field(rule,'message'))
    meta = basis(book,target)
    require(design.get('basisHash')==canonical(meta),'STALE_BASIS '+target)
    states = {}
    for oid,(qid,_,pending) in local['obligations'].items():
        states[oid] = meta['shared'].get(qid,{}).get('state','open' if pending else 'specified')
    return dict(**meta, runSchema='run-3' if 'lineReview' in local else 'run-2' if 'execution' in local else 'run-1', obligationStates=states, inventory='matched', preview=impact, warnings=warnings)



def prepare(target, text, design):
    source = inventory(text)
    sha = digest(text)
    blank = dict(schema='review-1', target=target, sourceHash=sha, obligations=[],
                 models=[], cases=[], questions=[], context=[], exclusions=[])
    if design is None:
        design = blank
    require(isinstance(design, dict) and design.get('schema') in ('review-1','review-2')
            and design.get('target') == target, 'Wrong design schema or target')
    require(design.get('sourceHash') == sha, 'STALE_SPEC: review the changed source before reusing this design')
    strict = design['schema']=='review-2'
    if strict:
        blank.update(schema='review-2',contract=field(design,'contract'),basisHash=field(design,'basisHash'))
    require(not set(design) - set(blank), 'Unexpected design field')
    design = copy.deepcopy(design)
    obs = rows(design.get('obligations'), 'obligations', ['title', 'expected', 'fault'])
    models = rows(design.get('models'), 'models', ['title', 'kind', 'why'])
    cases = rows(design.get('cases'), 'cases', ['title', 'setup', 'action'])
    questions = rows(design.get('questions'), 'questions', ['title', 'owner'])
    for oid, o in obs.items():
        require(isinstance(o.get('pending', False), bool), 'Invalid pending flag '+oid)
        for ref in refs(o, 'sources', source):
            source[ref]['obligations'].append(oid)
        o['cases'] = []
    for ref, ex in rows(design.get('exclusions', []), 'exclusions', ['reason']).items():
        require(ref in source and not source[ref]['obligations'], 'Invalid exclusion '+ref)
        source[ref]['reason'] = ex['reason']
    for line, ctx in rows(design.get('context', []), 'context').items():
        require(line in source, 'Unknown context '+line)
        source[line]['context'] = refs(ctx, 'cases', cases)
    branches = {}
    for mid, m in models.items():
        m['cases'] = []
        for bid, b in rows(m.get('branches'), mid, ['condition']).items():
            require(bid not in branches, 'Duplicate branch '+bid)
            branches[bid] = mid, b
            b['cases'] = []
    pinned_paths = set()
    for cid, c in cases.items():
        profile = c.get('execProfile', {})
        allowed = dict(mode=('read_ui_api','cdp_fault','mutate_or_2sess','backend_or_gov'),
                       account=('any_reader','scoped_pair','specific_role'),data=('live_query','seeded_fixture'))
        require(isinstance(profile,dict) and all(k in allowed and (v=='unknown' or v in allowed[k])
                for k,v in profile.items()), 'Invalid execProfile '+cid)
        bid = field(c, 'branch')
        require(bid in branches, 'Unknown branch '+bid)
        mid, b = branches[bid]
        models[mid]['cases'].append(cid)
        b['cases'].append(cid)
        c['model'] = mid
        checks = rows(c.get('checks'), cid, ['obligationId', 'target'])
        require(checks, 'Empty checks '+cid)
        for chk in checks.values():
            if 'proof' in chk:
                check_proof_schema(chk['proof'],cid+'/'+chk['id'])
                if 'locator' in chk['proof']:
                    path = chk['proof']['locator']
                    require(path not in pinned_paths,cid+'/'+chk['id']+': duplicate custom locator')
                    pinned_paths.add(path)
            oid = chk['obligationId']
            require(oid in obs, f'{cid}: unknown obligation {oid}')
            if cid not in obs[oid]['cases']:
                obs[oid]['cases'].append(cid)
        c['sources'] = sorted({s for x in checks.values() for s in obs[x['obligationId']]['sources']},
                              key=lambda ref: int(ref[1:]))
        c['history'] = []
    for q in questions.values():
        options = rows(q.get('options'), q['id'], ['label'])
        require(len(options) >= 2, 'Need alternatives for '+q['id'])
        refs(q, 'sources', source, True)
        for op in options.values():
            for key in ('gap', 'effect'):
                if key in op:
                    field(op, key)
            for cid, change in rows(op.get('changes', []), op['id'], ['expected']).items():
                require(cid in cases, 'Unknown affected case '+cid)
    fingerprint = digest(json.dumps(design, ensure_ascii=False, sort_keys=True))
    for oid, o in obs.items():
        if o.get('question'):
            require(o['question'] in questions, 'Unknown question for '+oid)
    for cid, c in cases.items():
        branch = branches[c['branch']][1]
        contract = [target, {k:v for k,v in c.items() if k != 'sources'}, {k:v for k,v in branch.items() if k != 'cases'},
                    models[c['model']].get('assumptions','')]
        for check in c['checks']:
            o = obs[check['obligationId']]
            contract.append({k:v for k,v in o.items() if k not in ('cases','sources')})
            contract.append([source[line]['hash'] for line in o['sources']])
        linked_questions = []
        for q in questions.values():
            changes = [(op['id'], x['expected']) for op in q['options']
                       for x in op.get('changes',[]) if x['id']==cid]
            if changes or any(obs[x['obligationId']].get('question') == q['id'] for x in c['checks']):
                linked_questions.append(q['id'])
                contract.append([q['id'],q['title'],changes,[op['label'] for op in q['options']]])
        if strict:
            # Contract-wide pins are checked separately by validate_contract.
            for qid in linked_questions:
                q = questions[qid]
                contract.append([q.get('prompt'), q.get('owner'), [source[r]['hash'] for r in q.get('sources',[])],
                                 [(op['id'],x.get('mode','check')) for op in q['options']
                                  for x in op.get('changes',[]) if x['id']==cid]])
        c['caseHash'] = digest(json.dumps(contract, ensure_ascii=False, sort_keys=True))
        # Derive once for both the run validator and the UI, after hashing the original contract.
        c['decisionIds'] = linked_questions
        c['pending'] = bool(linked_questions) or any(
            obs[x['obligationId']].get('pending') for x in c['checks'])
    return dict(target=target, sourceHash=sha, designHash=fingerprint, template=blank,
                source=source, markdown=text, obligations=obs, models=models,
                cases=cases, questions=questions, runs=[])


LAYERS = {'UI', 'API', 'DB', 'INTEGRATION', 'AUDIT', 'FILE', 'PERFORMANCE', 'CONFIG'}


def execution_map(design):
    """Pin evidence requirements separately from actual observations."""
    return {c['id']: {x['id']: x['proof'] for x in c['checks'] if 'proof' in x}
            for c in design['cases']}


def check_proof_schema(proof, label):
    require(isinstance(proof, dict) and set(proof) <= {'layers','inputs','expected','screen','splitFrom','locator'},
            'Invalid proof '+label)
    layers = proof.get('layers')
    require(isinstance(layers,list) and layers and all(isinstance(v,str) and v in LAYERS for v in layers)
            and len(layers)==len(set(layers)), 'Invalid proof layers '+label)
    if 'locator' in proof:
        parts = field(proof,'locator').split('.')
        require(all(parts) and parts[0]!='checks',label+': invalid custom locator')
    if 'splitFrom' in proof:
        field(proof,'splitFrom')
    if 'screen' in proof:
        field(proof,'screen')
        require('UI' in layers, 'Screen without UI '+label)
    for k in ('inputs','expected'):
        f = proof.get(k,{})
        require(isinstance(f,dict) and all(key.strip() and type(v) in (int,float,str,bool)
                and str(v).strip() for key,v in f.items()), 'Invalid proof facts '+label)
    require(proof.get('inputs',{}).keys().isdisjoint(proof.get('expected',{})),
            label+': overlapping proof inputs and expected')


INSUFFICIENT = 'INSUFFICIENT_EVIDENCE'


def aggregate(verdicts, pending=False):
    """Inconclusive child states alone never imply partial execution."""
    if 'FAIL' in verdicts:
        return 'FAIL'
    if verdicts == {'PASS'}:
        return 'PENDING' if pending else 'PASS'
    if 'PASS' in verdicts:
        return 'PARTIAL'
    for v in (INSUFFICIENT, 'PENDING', 'BLOCKED', 'NOT_RUN'):
        if v in verdicts:
            return v
    raise ValueError('Empty verdicts')


PLACEHOLDER_TOKENS = {'?', '??', '???', '-', '--', '—', '...', '…',
                      'tbd', 'todo', 'n/a', 'na', 'none', 'null', 'xxx', 'placeholder'}


def substantive(value, label, min_alnum=2):
    require(isinstance(value, str) and value.strip(), f'{label}: missing text')
    s = value.strip()
    alnum = re.findall(r'[0-9A-Za-zÀ-ỹ]', s)
    require(s.casefold() not in PLACEHOLDER_TOKENS and len(alnum) >= min_alnum,
            f'{label}: placeholder or non-substantive text')
    return s


def validate_explanation(s, need, cid):
    v = s['verdict']
    label = cid+'/'+s['id']
    substantive(s.get('reason'), label+': reason', 2)
    substantive(s.get('nextStep'), label+': nextStep', 2)
    require(v!='DRIFT',label+': drift is a flag')
    if v=='BLOCKED':
        substantive(s.get('blocker'), label+': blocker', 2)
    if 'drift' in s:
        flag = s['drift']
        require(isinstance(flag,dict) and v in ('PASS','FAIL',INSUFFICIENT)
                and field(flag,'expected').strip()!=field(flag,'observed').strip()
                and flag['observed']==s.get('actual',{}).get('observed'),
                label+': unsubstantiated drift')
    if v in ('PASS','FAIL'):
        layers = need['proof']['layers']
        if len(layers)>1:
            facts = s['actual'].get('byLayer')
            require(isinstance(facts,dict), label+': missing byLayer')
            for x in layers:
                require(x in facts, f'{label}: missing byLayer.{x}')
                substantive(facts[x], f'{label}: byLayer.{x}', 2)
            require(len({facts[x].strip() for x in layers})==len(layers),
                    label+': distinct observations required per layer')


def check_inventory(report, local):
    remaining = {k:v for k,v in report['source'].items() if v['kind']=='normative'
                 and not v['obligations'] and not v.get('reason')}
    ledger = local.get('lineReview',{})
    require(isinstance(ledger,dict) and ledger.keys()==remaining.keys(),'UNCLASSIFIED_SOURCE')
    for key, item in ledger.items():
        require(isinstance(item,dict) and item.get('hash')==remaining[key]['hash']
                and item.get('state') in ('open','context','duplicate','decision')
                and field(item,'reason'), 'Invalid source review '+key)
        if item['state']=='duplicate':
            refs(dict(item,id=key),'links',report['obligations'])
        if item['state']=='decision':
            refs(dict(item,id=key),'links',report['questions'])
    return ledger



def check_observation(s, need, obligation, cid, shots, resolve, historical=False, modern=False):
    label = cid+'/'+s['id']
    verdict = s['verdict']
    if verdict not in ('PASS','FAIL','DRIFT',INSUFFICIENT):
        return []
    notices = []
    if not all(re.search(re.escape(tag)+r'\s*[^\s|\[]',s['note']) for tag in
               ('[Màn hình]', '[Các bước]', '[Thực tế]', '[Căn cứ Spec]')):
        notices.append('Thiếu nhãn màn hình, bước, thực tế hoặc căn cứ.')
    if modern:
        for tag, body in re.findall(r'\[(Màn hình|Các bước|Thực tế|Căn cứ Spec)\]\s*([^|\[\n]*)', s['note']):
            substantive(body, f'{label}: note[{tag}]', 2)
    if historical:
        if verdict in ('FAIL','DRIFT'):
            notices.append('Hồ sơ cũ · kiểm tra ảnh, màn hình và căn cứ trước khi xác nhận.')
        return notices
    proof = need.get('proof',{})
    actual = s.get('actual')
    require(isinstance(actual,dict), label+': missing observation')
    if modern:
        for group in ('inputs','outputs'):
            facts = actual.get(group,{})
            require(isinstance(facts,dict) and all(key.strip() and type(value) in (int,float,str,bool)
                    and str(value).strip() for key,value in facts.items()),label+': invalid '+group)
        require(actual.get('inputs',{}).keys().isdisjoint(actual.get('outputs',{})),
                label+': overlapping inputs and outputs')
    layers = actual.get('layers')
    require(isinstance(layers,list) and layers and all(isinstance(v,str) and v in LAYERS for v in layers),
            label+': invalid observed layers')
    if modern:
        substantive(actual.get('data'), label+': actual.data', 1)
        substantive(actual.get('steps'), label+': actual.steps', 2)
        substantive(actual.get('observed'), label+': actual.observed', 2)
    else:
        field(actual,'data')
        field(actual,'steps')
        field(actual,'observed')
    refs(s, 'basis', obligation['sources'])
    if 'UI' in layers:
        if modern:
            substantive(actual.get('screen'), label+': actual.screen', 1)
        else:
            field(actual,'screen')
    if verdict in ('PASS','FAIL'):
        require(not obligation.get('pending'),label+': unresolved expectation')
        require(set(proof.get('layers',[]))<=set(layers),label+': missing required layer')
        if 'screen' in proof:
            require(proof['screen']==actual.get('screen'),label+': wrong screen')
        for group in ('inputs','expected'):
            facts = actual.get('inputs' if group=='inputs' else 'outputs',{})
            required = proof.get(group,{})
            require(isinstance(facts,dict) and required.keys()<=facts.keys(),label+': missing '+group)
            equal = all(canonical(facts[k])==canonical(value) for k,value in required.items())
            if group=='inputs':
                require(equal,label+': wrong inputs')
            elif required:
                require(equal==(verdict=='PASS'),label+': outcome contradicts observed values')
        require(proof.get('layers'), label+': missing proof scope')
    if (verdict in ('FAIL','DRIFT') or 'drift' in s) and 'UI' in layers:
        shot = s.get('image')
        if not shot:
            notices.append('Thiếu ảnh trực tiếp tại màn hình lỗi.')
        else:
            require(isinstance(shot,dict) and field(shot,'name') in shots,label+': unlinked image')
            require(resolve is not None, label+': image resolver required')
            path = resolve(field(shot,'file'))
            require(path.name==shot['name'] and path.is_file() and path.stat().st_size>0 and
                    hashlib.sha256(path.read_bytes()).hexdigest()==field(shot,'sha256'),label+': missing or altered image')
            if shot.get('screen')!=actual['screen'] or not shot.get('annotated') is True:
                notices.append('Kiểm tra đúng màn hình, vùng khoanh đỏ và chú thích ảnh.')
    return notices


def verify_reaudit(run, base, given, label, need):
    require(base and base['run']==run.get('baseRun') and base['environment']==run['environment']
            and base['at']!=run['at'], 'Missing latest live run for '+label)
    require(base['designHash']==run.get('baseDesignHash') and base['runDigest']==run.get('baseDigest'),
            'Changed live record '+label)
    for sid, s in given.items():
        source = base['checks'].get(s.get('fromCheck',sid))
        if s['verdict'] in ('PASS','FAIL','DRIFT',INSUFFICIENT):
            split = need[sid].get('proof',{}).get('splitFrom')
            if s.get('fromCheck',sid)!=sid:
                require(split and split==s['fromCheck'],label+'/'+sid+': unapproved remap')
            require(source and source['verdict'] not in ('NOT_RUN','PENDING'),label+'/'+sid+': no live observation')
            require(field(s,'excerpt') in source['note'],label+'/'+sid+': unverified excerpt')
            field(s,'reviewReason')
            if run.get('schema')=='run-3':
                require(source['verdict'] in ('PASS','FAIL','DRIFT',INSUFFICIENT),
                        label+'/'+sid+': missing live observation')
                if source.get('evidence'):
                    require((source['evidence'],source['evidenceHash'])==(s['evidence'],s['evidenceHash']),
                            label+'/'+sid+': evidence changed')
                if source.get('actual') and s['verdict'] in ('PASS','FAIL'):
                    require(canonical(source['actual'])==canonical(s['actual']),label+'/'+sid+': edited observation')
            if s['verdict'] in ('PASS','FAIL'):
                require(source['verdict']==s['verdict'] or s.get('fromCheck') and
                        source['verdict']=='FAIL' and s['verdict']=='PASS' and sid!=s['fromCheck'],
                        label+'/'+sid+': unsupported promotion')
                require(s['evidenceHash']==source.get('evidenceHash') and s['evidence']==source.get('evidence'),
                        label+'/'+sid+': changed evidence')



def check_evidence_design(file, rid, cid, design, baselines, strict):
    """Compare explicit Markdown metadata with the original live design."""
    if file.suffix.lower() != '.md':
        return []
    hashes = set(re.findall(r'\bdesignHash\s*[:=]\s*[`"]?([a-fA-F0-9]{64})\b',
                            file.read_text(encoding='utf-8')))
    if not hashes or hashes == {rid}:
        return []
    message = cid + ' · Mốc thiết kế trong bằng chứng khác lượt chạy.'
    if not strict:
        return [message]
    require(len(hashes)==1, message)
    prior = (baselines or {}).get(next(iter(hashes)))
    require(prior and design and prior['target']==design['target'] and
            prior['sourceHash']==design['sourceHash'] and cid in prior['cases'], message)
    before, after = prior['cases'][cid], design['cases'][cid]
    if before['caseHash']==after['caseHash']:
        return []
    # A documented rewrite of steps still needs human attention.
    require(prior['obligations']==design['obligations'] and prior['questions']==design['questions']
            and prior['models']==design['models'] and prior['template']==design['template'], message)
    changed = {k for k in set(before)|set(after) if before.get(k)!=after.get(k)}
    require(changed <= {'caseHash','history','setup','scenario','action'}, message)
    return [message+' Đối chiếu lại điều kiện và thao tác với bản ghi gốc.']


def unique_fields(pairs):
    value = dict(pairs)
    require(len(value) == len(pairs), 'Duplicate JSON property')
    return value


def evidence_record(doc, loc, cid, sid, proof, label):
    """Resolve the design's check, never a sibling suggested by the run."""
    if 'checks' in doc:
        require(loc == f'checks.{cid}.{sid}', label+': locator must identify its own check')
        checks = doc['checks']
        require(isinstance(checks, dict) and isinstance(checks.get(cid), dict)
                and sid in checks[cid], label+': locator not found')
        # IDs can themselves contain dots. Use exact dictionary keys.
        return checks[cid][sid]
    require(loc == proof.get('locator'), label+': nonstandard locator not pinned in design')
    cur = doc
    for part in loc.split('.'):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdecimal() and int(part)<len(cur):
            cur = cur[int(part)]
        else:
            raise ValueError(f'{label}: locator {loc} not found')
    return cur


def verify_structured_evidence(s, need, cid, run, file, strict_current, cache):
    label = f"{cid}/{s['id']}"
    actual = s['actual']
    proof = need['proof']
    if 'locator' in s and 'locator' in actual:
        require(s['locator']==actual['locator'], label+': conflicting locators')
    loc = s.get('locator',actual.get('locator'))
    pinned = bool(proof.get('expected'))
    if run['kind']=='SIMULATION':
        return dict(locator=loc or '', structuredMatched=False, pinnedExpected=pinned,
                    needsHumanReview=True, mode='simulation'), []
    audit = run['kind']=='EVIDENCE_REAUDIT'
    live_id = run.get('baseRun') if audit else run['id']
    sid = s.get('fromCheck',s['id']) if audit else s['id']
    if not audit:
        require(sid == s.get('fromCheck',sid), label+': invalid live check reference')
    structured_matched = False
    identity = False
    is_json = file.suffix.lower()=='.json'
    if file not in cache:
        text = file.read_text(encoding='utf-8')
        cache[file] = json.loads(text,object_pairs_hook=unique_fields) if is_json else text
    doc = cache[file]
    if is_json and isinstance(doc,dict):
        for name, expected in (('runId',live_id),('environment',run['environment'])):
            if name in doc:
                require(doc[name]==expected,label+': evidence mismatch for '+name)
        identity = 'runId' in doc and 'environment' in doc
    if not loc and not strict_current:
        return (dict(locator='', structuredMatched=False, pinnedExpected=pinned,
                     needsHumanReview=True, mode='historical_unlocated'),
                [f"{s['id']} · Chưa khai báo locator trong tệp bằng chứng · cần người đọc xác minh độc lập."])
    loc = substantive(loc, label + ': locator', 2)
    if is_json:
        require(isinstance(doc,dict),label+': expected JSON evidence object')
        require(identity,label+': JSON evidence requires runId and environment')
        cur = evidence_record(doc,loc,cid,sid,proof,label)
        require(isinstance(cur,dict) and cur,label+': expected a nonempty evidence record')
        outputs = actual.get('outputs',{})
        if s['verdict'] in ('PASS','FAIL'):
            require(outputs,label+': structured actual.outputs required for JSON evidence')
        for group in ('inputs','outputs'):
            for key,value in actual.get(group,{}).items():
                require(key in cur and canonical(cur[key])==canonical(value),
                        f'{label}: evidence mismatch for {key} at {loc}')
        structured_matched = bool(outputs)
    else:
        # A text locator belongs to one explicitly identified evidence section.
        if strict_current or any(line.startswith('@evidence ') for line in doc.splitlines()):
            markers = list(re.finditer(r'^@evidence (.+)$', doc, re.M))
            sections = []
            for index, marker in enumerate(markers):
                meta = json.loads(marker[1], object_pairs_hook=unique_fields)
                require(isinstance(meta,dict),label+': invalid evidence marker')
                if (meta.get('runId'),meta.get('environment'),meta.get('caseId'),meta.get('checkId')) == (
                        live_id,run['environment'],cid,sid):
                    end = markers[index+1].start() if index+1<len(markers) else len(doc)
                    sections.append(doc[marker.end():end])
            require(len(sections)==1, label+': expected one matching @evidence section')
            doc = sections[0]
        require(loc in doc, f'{label}: locator {loc} not found in {file.name}')
    needs_human = ('UI' in actual['layers'] or bool(s.get('image')) or not identity
                   or not pinned or not structured_matched or s['verdict']==INSUFFICIENT)
    return dict(locator=loc, structuredMatched=structured_matched, pinnedExpected=pinned,
                needsHumanReview=needs_human, mode='human_required' if needs_human else 'structured_pinned'), []


def attach_runs(report, runs, resolve=None, baselines=None):
    cases = report['cases']
    states = {'PASS', 'FAIL', 'BLOCKED', 'DRIFT', 'PENDING', 'NOT_RUN'}
    ev_cache = {}
    indexed = rows(runs, 'runs', ['kind', 'at', 'environment'])
    def timestamp(r):
        raw = r['at']
        at = datetime.fromisoformat(raw[:-1] + '+00:00' if raw.endswith('Z') else raw)
        require(at.tzinfo is not None, 'Timezone required')
        return at
    for run in sorted(indexed.values(), key=timestamp):
        rid = run['id']
        original = report if run.get('designHash') == report['designHash'] else (baselines or {}).get(run.get('designHash'))
        modern = run.get('schema')=='run-3'
        strict = modern or run.get('schema')=='run-2'
        if original is report and report.get('audit',{}).get('runSchema')=='run-3':
            require(modern,'Current design requires run-3')
        if original and (original.get('audit',{}).get('runSchema')=='run-2' or
                         any('proof' in x for c in original['cases'].values() for x in c['checks'])):
            require(strict, 'Current design requires run-2')
        require(run.get('schema') in ('run-1','run-2','run-3') and run.get('target') == report['target']
                and original and original['target'] == report['target'], 'STALE_RUN or wrong target: '+rid)
        kind = run['kind']
        require(kind in ('LIVE_RUN', 'EVIDENCE_REAUDIT', 'SIMULATION'), 'Unknown run kind')
        results = rows(run.get('results'), rid)
        require(results, 'Empty run '+rid)
        run_digest = canonical(run)
        for cid, result in results.items():
            require(cid in cases, 'Unknown case '+cid)
            case = cases[cid]
            require(cid in original['cases'], 'Unknown baseline case '+cid)
            spec = original['cases'][cid]
            case_hash = spec['caseHash']
            require(result.get('caseHash', case_hash) == case_hash, 'Wrong caseHash '+cid)
            shots = result.get('screenshots', [])
            require(isinstance(shots,list) and all(isinstance(x,str) and re.fullmatch(
                r'[A-Za-z0-9_-][A-Za-z0-9._-]*\.(?:png|jpg|jpeg|webp)',x,re.I) for x in shots),
                'Invalid screenshot filename '+cid)
            require(isinstance(result.get('bugRef',''),str), 'Invalid bugRef '+cid)
            need = rows(spec['checks'], cid)
            given = rows(result.get('subChecks'), cid, ['target', 'obligationId', 'note', 'verdict'])
            require(given.keys() == need.keys(), cid+': required check IDs mismatch')
            warnings = []
            for sid, s in given.items():
                require(all(s[k] == need[sid][k] for k in ('target', 'obligationId')),
                        f'{cid}/{sid}: wrong target or obligation')
                require((s['verdict'] in states or modern and s['verdict']==INSUFFICIENT) and len(s['note'].strip()) >= 3, 'Invalid check '+sid)
                obligation = original['obligations'][s['obligationId']]
                for notice in check_observation(s, need[sid], obligation, cid, shots, resolve, historical=not strict, modern=modern):
                    warnings.append(sid+' · '+notice)
                if modern:
                    validate_explanation(s,need[sid],cid)
                    if s['verdict']=='PENDING':
                        require(obligation.get('pending') or spec['decisionIds'],cid+': no pending decision')
                    if s['verdict'] in ('PASS','FAIL',INSUFFICIENT):
                        require(bool(need[sid].get('proof')),cid+': missing proof')
                        if s['verdict'] in ('PASS','FAIL'):
                            required = need[sid]['proof'].get('expected',{})
                            measured = s['actual'].get('outputs',{})
                            if required:
                                s = dict(s, comparison=[dict(key=k,expected=v,observed=measured[k],
                                    matches=canonical(v)==canonical(measured[k])) for k,v in required.items()])
                                given[sid] = s
                    if 'drift' in s:
                        require(s['drift']['expected']==need[sid].get('expected',obligation['expected']),
                                'Wrong drift expectation '+sid)
                if strict and s['verdict']=='FAIL':
                    field(result,'bugRef')
                if s['verdict'] in ('PASS', 'FAIL') or strict and s['verdict'] in ('DRIFT',INSUFFICIENT):
                    evidence = field(s, 'evidence')
                    file = None
                    if kind != 'SIMULATION':
                        require(resolve is not None, 'Evidence resolver required')
                        file = resolve(evidence)
                        require(file.is_file() and file.stat().st_size > 0 and
                                hashlib.sha256(file.read_bytes()).hexdigest() == field(s, 'evidenceHash'),
                                f'{cid}/{sid}: missing or changed evidence')
                        live_hash = run.get('baseDesignHash') if kind=='EVIDENCE_REAUDIT' else run['designHash']
                        live_design = report if live_hash==report['designHash'] else (baselines or {}).get(live_hash)
                        for warning in check_evidence_design(file,live_hash,cid,live_design,baselines,strict):
                            if warning not in warnings:
                                warnings.append(warning)
                    if modern:
                        ver, ver_warns = verify_structured_evidence(
                            s, need[sid], cid, run, file, original is report, ev_cache)
                        s = dict(s, verification=ver)
                        given[sid] = s
                        warnings.extend(ver_warns)
                    if s['verdict'] == 'PASS':
                        require(not original['obligations'][s['obligationId']].get('pending'),
                                f'{cid}/{sid}: pending obligation')
            verdicts = {s['verdict'] for s in given.values()}
            verdict = ('FAIL' if 'FAIL' in verdicts else
                       next(iter(verdicts)) if len(verdicts) == 1 else 'PARTIAL')
            if modern:
                verdict = aggregate(verdicts,spec['pending'])
            # Passing independent checks does not settle a question that changes the case.
            if verdict == 'PASS' and spec['pending']:
                verdict = 'PENDING'
            require(result.get('verdict', verdict) == verdict, 'Inconsistent verdict '+cid)
            if kind == 'EVIDENCE_REAUDIT':
                base = next((h for h in reversed(case['history']) if h['kind']=='LIVE_RUN'), None)
                if strict:
                    verify_reaudit(run, base, given, cid, need)
                    require(timestamp(indexed[base['run']]) < timestamp(run), 'Audit must follow live run')
                else:
                    require(base and base['caseHash']==case_hash and base['run'] == run.get('baseRun') and
                            base['environment'] == run['environment'], 'Missing latest live run for '+cid)
            if case_hash!=case['caseHash']:
                warnings.append('Thiết kế ca đã đổi. Đối chiếu thao tác, nghĩa vụ và tầng bằng chứng trước khi dùng lại.')
            case['history'].append(dict(run=rid, kind=kind, at=run['at'], baseRun=run.get('baseRun'),
                                        runDigest=run_digest, warnings=warnings, schema=run['schema'],
                                        actualData=list(dict.fromkeys(s['actual']['data'] for s in given.values()
                                            if strict and s['verdict'] in ('PASS','FAIL','DRIFT',INSUFFICIENT))),
                                        sourceHash=original['sourceHash'],
                                        originalScenario=spec.get('scenario',spec['title']),
                                        originalChecks=[dict(id=x['id'],expected=x.get('expected',original['obligations'][x['obligationId']]['expected']),
                                            lines={line:original['source'][line]['text'] for line in original['obligations'][x['obligationId']]['sources']})
                                            for x in spec['checks']],
                                        caseHash=case_hash, stale=case_hash!=case['caseHash'],
                                        designHash=original['designHash'], setup=spec['setup'],
                                        bugRef=result.get('bugRef',''), screenshots=shots,
                                        environment=run['environment'], verdict=verdict, checks=given))
        report['runs'].append(dict(id=rid, kind=kind, at=run['at']))


def run(api, args, repo, path, ws=None):
    def read(name, draft=False):
        path = Path(name) if draft and Path(name).is_absolute() else api['relative'](repo,name)
        require(path.is_file(), 'Expected a JSON file')
        return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_fields)
    require(path.resolve().is_relative_to(repo) and re.fullmatch(r'(?:CAP|EPIC)-[A-Z0-9-]+', args.target),
            'Expected CAP or EPIC target within repo')
    hub = api['support']('review_hub')
    restyle=getattr(args,'test_restyle',False)
    require(not restyle or getattr(args,'test_hub',None),'--test-restyle requires --test-hub')
    selections = getattr(args,'test_choices',None)
    require(not selections or (args.test_design and args.format=='json'), '--test-choices requires design and JSON output')
    if getattr(args,'test_hub',None):
        require(not (args.test_run or args.test_design or args.test_notes or args.test_baseline), 'Snapshots are read-only')
        return hub.snapshot(args.test_hub, path.read_text(encoding='utf-8'),args.target,args.format,restyle)
    original = read(args.test_design, draft=True) if args.test_design else None
    data = prepare(args.target, path.read_text(encoding='utf-8'), original)
    if original and original['schema']=='review-2':
        data['audit'] = validate_contract(original, read(original['contract']),
            lambda x: api['relative'](repo,x), read, read(selections, draft=True) if selections else None)
    else:
        require(not selections, 'Choices require review-2')
        data['audit'] = dict(inventory='unverified')
    baselines = {}
    for name in getattr(args, 'test_baseline', []):
        previous = read(name, draft=True)
        old = prepare(args.target,field(previous,'markdown'),previous.get('inputDesign'))
        require(previous.get('designHash')==old['designHash'], 'Invalid baseline. Export a test view JSON first.')
        baselines[old['designHash']] = old
    data['inputDesign'] = original or data['template']
    if ws:
        view = api['support']('views').render_decision_view(api, repo, ws, path, fmt='json')
        known = {k.split('#')[0] for k in data['questions']}
        data['sourceDecisions'] = [q for q in view.get('open_decisions',[]) if q['id'] not in known]
    if data['audit']['inventory']=='matched':
        data['audit']['untraced'] = [line for line,x in data['source'].items()
            if x['kind']=='normative' and not x['obligations'] and not x.get('reason')]
    if data['audit'].get('runSchema')=='run-3':
        data['audit']['lineReview']=check_inventory(data,read(original['contract'])['targets'][args.target])
    if data.get('sourceDecisions') and data['audit']['inventory']=='matched':
        raise ValueError('Missing source decisions '+str([q['id'] for q in data['sourceDecisions']]))
    data['openNotes'] = getattr(args,'test_notes',False)
    attach_runs(data, [read(x) for x in args.test_run], lambda x: api['relative'](repo, x), baselines)
    if args.format == 'json':
        return data
    if args.format == 'html':
        return hub.render(data)
    return '\n'.join([f"# {args.target} · Review", f"Nguồn `{data['sourceHash']}`",
                      f"Thiết kế `{data['designHash']}`",
                      f"{len(data['models'])} model · {len(data['obligations'])} nghĩa vụ · "
                      f"{len(data['cases'])} ca · {len(data['runs'])} đợt",
                      *[f"- {o['id']} · {o['title']} → {', '.join(o['cases']) or 'Thiếu ca'}"
                        for o in data['obligations'].values()], ''])

