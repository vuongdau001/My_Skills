"""Optional, read-only test design and evidence review. No CRM access."""
from __future__ import annotations
from datetime import datetime
from itertools import combinations, product
from pathlib import Path
import copy
import hashlib
import json
import math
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
    planned = [c['id'] for c in design['cases'] if 'testSurface' in c]
    if planned or 'objectiveCases' in local:
        require(sorted(planned)==sorted(local.get('objectiveCases',[])) and book.get('capturePolicy')
                and 'lineReview' in local, 'Objective inventory or capture policy missing')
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
    if 'pilotCases' in local:
        pilot=local['pilotCases']
        require(isinstance(pilot,list) and pilot and sorted(pilot)==sorted(planned),'Invalid pilot selection')
        meta['pilotCases']=pilot
    states = {}
    for oid,(qid,_,pending) in local['obligations'].items():
        states[oid] = meta['shared'].get(qid,{}).get('state','open' if pending else 'specified')
    if 'capturePolicy' in book:
        from kit_capture import check_policy
        meta['capturePolicy'] = check_policy(book['capturePolicy'])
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
        if any(k in c for k in ('testSurface','objective','riskDetected','migration','boundary')) or any(
                'minEvidence' in x for x in checks.values()):
            validate_objective(c, obs)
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
    for mid, m in models.items():
        if 'presentation' in m:
            validate_model_presentation(m, m['cases'])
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
OPEN_STAGES = {'TT', 'KT3', 'KT2', 'KT1', 'Contract', 'Pending'}
CLOSED_STAGES = {'Cancel', 'Completed'}
ALLOWED_RULE_KINDS = {'design_only', 'required_matrix', 'combinatorial', 'formula_oracle', 'set_relation'}
ROLE_HINTS = (
    'Marketing', 'BOD', 'AMS', 'AML', 'BUL', 'FC',
    'AM Host', 'AM_Host', 'AM Involved', 'AM_Involved', 'AM_Other',
    'PMO', 'Non_PMO', 'Sale Support', 'Sale_Support',
    'Sales Advisor', 'Sales_Advisor', 'TeamL', 'GL', 'Admin',
)
STANDARD_MODEL_CATEGORIES = {
    'Business Rules', 'Access Control', 'State Transition',
    'Data & Calculation', 'Concurrency & Timing', 'Data Relationship',
    'User Scenario', 'Performance', 'Review Checklist',
}
STANDARD_MODEL_KINDS = {
    'Decision Table', 'Permission Matrix', 'Data Scope Matrix',
    'State Machine', 'Boundary Analysis', 'Set Reconciliation',
    'Calculation Oracle', 'Event Timeline', 'Entity Graph',
    'Data Mapping', 'Use Case Scenario', 'Workload Matrix', 'Checklist',
}
VAR_TOKEN_RE = re.compile(r'<([A-Z][A-Za-z0-9_]*)>')
QUESTION_META_RE = re.compile(
    r'^\s*[-*]\s*\*\*(?:Người chốt|Phạm vi bị chặn|Mức ưu tiên|Trạng thái chốt|Hạn chốt)\s*:\*\*'
)


def pairwise_coverage(seq, n_dims):
    """Compute exact 2-way (pairwise) coverage on binary strings of length n_dims."""
    for r in seq:
        require(isinstance(r, str) and len(r) == n_dims and set(r) <= {'0', '1'},
                f'Invalid binary tuple {r!r} for {n_dims} dims')
    all_pairs, covered_pairs = set(), set()
    for i, j in combinations(range(n_dims), 2):
        for a, b in product('01', repeat=2):
            all_pairs.add((i, j, a, b))
        for r in seq:
            covered_pairs.add((i, j, r[i], r[j]))
    missing_pairs = sorted(all_pairs - covered_pairs)
    all_tuples = {''.join(bits) for bits in product('01', repeat=n_dims)}
    missing_tuples = sorted(all_tuples - set(seq))
    return dict(
        coveredPairs=len(covered_pairs), totalPairs=len(all_pairs),
        missingPairs=[f'd{i}={a},d{j}={b}' for i, j, a, b in missing_pairs],
        coveredTuples=len(set(seq)), totalTuples=len(all_tuples), missingTuples=missing_tuples,
    )


def evaluate_combinatorial_rule(rule, record_patterns, active_sets):
    """Evaluate record-match pairs and active-filter sets independently."""
    rec_cov = pairwise_coverage(record_patterns, len(rule['recordPairs']['dimensions']))
    n_act = len(rule['activeFilterSets']['dimensions'])
    act_cov = pairwise_coverage(active_sets, n_act)
    excluded = set(rule['activeFilterSets'].get('exclude', []))
    universe_active = {''.join(bits) for bits in product('01', repeat=n_act)} - excluded
    covered_active = set(active_sets) & universe_active
    domain_status = rule.get('domainStatus', 'approved')
    return dict(
        domainStatus=domain_status,
        recordPairs=dict(covered=rec_cov['coveredPairs'], total=rec_cov['totalPairs'],
                         missingPairs=rec_cov['missingPairs'], missingTuples=rec_cov['missingTuples']),
        activeFilterSets=dict(
            pairwiseCovered=act_cov['coveredPairs'], pairwiseTotal=act_cov['totalPairs'],
            nonEmptyCovered=len(covered_active),
            nonEmptyTotal=len(universe_active) if domain_status == 'approved' else None,
            denominatorState='approved' if domain_status == 'approved' else 'unknown',
            missingActiveSets=sorted(universe_active - covered_active),
        ),
    )


def compute_independent_open_totals(records, open_stages=None, closed_stages=None):
    """Compute open Amount and Expected Value independently with ID deduplication."""
    open_set = set(open_stages) if open_stages is not None else set(OPEN_STAGES)
    closed_set = set(closed_stages) if closed_stages is not None else set(CLOSED_STAGES)
    require(open_set and closed_set and open_set.isdisjoint(closed_set),
            'openStates and closedStates must be non-empty and disjoint')
    all_stages = open_set | closed_set
    require(isinstance(records, list) and len(records) > 0, 'records must be a non-empty list')
    by_id = {}
    for rec in records:
        pid = rec.get('id')
        require(isinstance(pid, str) and pid.strip(), 'record missing id')
        stage = rec.get('stage')
        require(stage in all_stages, f'unknown stage {stage!r} on {pid}')
        if pid in by_id:
            prev = by_id[pid]
            require(
                prev['stage'] == stage
                and math.isclose(prev['amount'], float(rec['amount']), abs_tol=1e-6)
                and math.isclose(prev['winRate'], float(rec['winRate']), abs_tol=1e-6)
                and prev['currency'] == rec['currency'],
                f'conflicting duplicate record values for {pid}',
            )
            continue
        by_id[pid] = dict(id=pid, stage=stage, amount=float(rec['amount']),
                          winRate=float(rec['winRate']), currency=rec['currency'],
                          teams=rec.get('teams', []))
    open_recs = [r for r in by_id.values() if r['stage'] in open_set]
    currencies = {r['currency'] for r in open_recs}
    require(len(currencies) <= 1, f'mixed currencies cannot be summed directly: {sorted(currencies)}')
    return dict(
        uniqueOpenIds=sorted(r['id'] for r in open_recs),
        excludedClosedIds=sorted(r['id'] for r in by_id.values() if r['stage'] in closed_set),
        openAmount=round(sum(r['amount'] for r in open_recs), 6),
        openEV=round(sum(r['amount'] * r['winRate'] for r in open_recs), 6),
        currency=next(iter(currencies), None),
        byId=by_id,
    )


def validate_proof_rule_schema(rule, label):
    require(isinstance(rule, dict), label + ': proof.rule must be an object')
    kind = rule.get('kind')
    require(kind in ALLOWED_RULE_KINDS, f'{label}: unsupported proof.rule.kind={kind!r}')
    if kind == 'design_only':
        require('designedSamples' in rule or 'techniqueCoverage' in rule, label+': missing design data')
    if 'designedSamples' in rule or 'techniqueCoverage' in rule:
        from kit_design_quality import evaluate
        try:
            evaluate(rule)
        except ValueError as error:
            raise ValueError(label+': '+str(error)) from error
    if kind == 'required_matrix':
        dims = rule.get('dimensions')
        require(isinstance(dims, dict) and dims, label + ': required_matrix needs non-empty dimensions')
        for k, vals in dims.items():
            require(isinstance(k, str) and k.strip() and isinstance(vals, list) and vals,
                    f'{label}: invalid matrix dimension {k!r}')
        if 'groupBasis' in rule:
            gb = rule['groupBasis']
            require(isinstance(gb, dict) and gb.get('sources') and gb.get('reason'),
                    label + ': groupBasis requires sources and reason')
    elif kind == 'combinatorial':
        require('recordPairs' in rule and 'activeFilterSets' in rule,
                label + ': combinatorial needs recordPairs and activeFilterSets')
    elif kind == 'formula_oracle':
        require(rule.get('mode') in ('absolute', 'delta_plus_absolute'),
                label + ': invalid formula_oracle mode')
        for key in ('openStates', 'closedStates'):
            if key in rule:
                vals = rule[key]
                require(isinstance(vals, list) and vals and all(isinstance(v, str) and v.strip() for v in vals),
                        f'{label}: {key} must be a non-empty list of non-empty strings')
        eff_open = set(rule['openStates']) if 'openStates' in rule else set(OPEN_STAGES)
        eff_closed = set(rule['closedStates']) if 'closedStates' in rule else set(CLOSED_STAGES)
        require(eff_open.isdisjoint(eff_closed),
                label + ': openStates and closedStates must be disjoint')
    elif kind == 'set_relation':
        require(rule.get('mode') in ('stale_response_guard', 'confirmed_empty'),
                label + ': invalid set_relation mode')


def enforce_check_rule(subcheck, need, obligation, cid):
    """Enforce optional proof.rule on PASS while keeping drafts and non-PASS open."""
    rule = (need.get('proof') or {}).get('rule')
    if not rule:
        return None
    label = f"{cid}/{subcheck['id']}"
    verdict = subcheck['verdict']
    if verdict != 'PASS':
        return dict(ruleKind=rule['kind'], enforced=False, reason=f'non-PASS ({verdict}) allowed')
    if rule.get('domainStatus') in ('open', 'unknown'):
        raise ValueError(
            f"{label}: cannot PASS while domainStatus={rule['domainStatus']!r} "
            f"(question={rule.get('questionRef', 'unresolved')})"
        )
    actual = subcheck.get('actual') or {}
    kind = rule['kind']
    if kind == 'design_only':
        require(need['proof'].get('expected'),label+': missing independent runtime expectation')
        return dict(ruleKind=kind,enforced=False,reason='Static samples only')
    if kind == 'required_matrix':
        dims = rule['dimensions']
        keys = list(dims.keys())
        excluded = {tuple(ex[k] for k in keys) for ex in rule.get('exclude', [])}
        required = {t for t in product(*(dims[k] for k in keys)) if t not in excluded}
        obs_rows = actual.get('matrix')
        require(isinstance(obs_rows, list) and obs_rows,
                f'{label}: PASS blocked — missing actual.matrix covering {keys}')
        seen = set()
        for row in obs_rows:
            require(isinstance(row, dict), f'{label}: matrix row must be object')
            if all(k in row for k in keys):
                require(row.get('observed') is not None and str(row.get('observed')).strip(),
                        f'{label}: matrix row {row} missing observed outcome')
                seen.add(tuple(row[k] for k in keys))
        missing = sorted(required - seen)
        require(not missing, f'{label}: PASS blocked — missing required matrix parameter tuple(s) for {keys}: {missing}')
        return dict(ruleKind=kind, enforced=True, coveredTuples=len(required))
    if kind == 'combinatorial':
        rec_pats, act_sets = actual.get('recordPatterns'), actual.get('activeSets')
        require(isinstance(rec_pats, list) and isinstance(act_sets, list),
                f'{label}: PASS blocked — missing actual.recordPatterns or actual.activeSets')
        ev = evaluate_combinatorial_rule(rule, rec_pats, act_sets)
        require(not ev['recordPairs']['missingPairs'],
                f"{label}: PASS blocked — recordPairs incomplete: missing {ev['recordPairs']['missingPairs']}")
        require(not ev['activeFilterSets']['missingActiveSets'],
                f"{label}: PASS blocked — activeFilterSets incomplete: missing {ev['activeFilterSets']['missingActiveSets']}")
        return dict(ruleKind=kind, enforced=True, evaluation=ev)
    if kind == 'formula_oracle':
        req_role = rule.get('requiredActorRole')
        if req_role:
            got_role = (actual.get('inputs') or {}).get('actorRole')
            require(got_role == req_role,
                    f'{label}: PASS blocked — actorRole={got_role!r} does not match required {req_role!r}')
        mode = rule['mode']
        open_states = rule.get('openStates')
        closed_states = rule.get('closedStates')
        if mode == 'absolute':
            calc = compute_independent_open_totals(actual.get('records'), open_states, closed_states)
            outputs = actual.get('outputs') or {}
            require('openAmount' in outputs and 'openEV' in outputs,
                    f'{label}: PASS blocked — missing outputs.openAmount or outputs.openEV')
            obs_amt, obs_ev = float(outputs['openAmount']), float(outputs['openEV'])
            require(math.isclose(obs_amt, calc['openAmount'], abs_tol=1e-6),
                    f"{label}: PASS blocked — openAmount mismatch: observed={obs_amt}, independent={calc['openAmount']}")
            require(math.isclose(obs_ev, calc['openEV'], abs_tol=1e-6),
                    f"{label}: PASS blocked — openEV mismatch: observed={obs_ev}, independent={calc['openEV']}")
            if rule.get('requireClosedExcluded'):
                require(len(calc['excludedClosedIds']) >= 1,
                        f'{label}: PASS blocked — must include at least 1 closed state record (closedStates / Cancel/Completed) to verify exclusion')
            return dict(ruleKind=kind, enforced=True, independent=calc)
        if mode == 'delta_plus_absolute':
            before, after = actual.get('before') or {}, actual.get('after') or {}
            require(isinstance(before, dict) and isinstance(after, dict),
                    f'{label}: PASS blocked — delta_plus_absolute requires actual.before and actual.after')
            calc_b = compute_independent_open_totals(before.get('records'), open_states, closed_states)
            calc_a = compute_independent_open_totals(after.get('records'), open_states, closed_states)
            inputs = actual.get('inputs') or {}
            cid_chg = inputs.get(rule.get('changedRecordField', 'changedId'))
            cid_fix = inputs.get(rule.get('fixedRecordField', 'fixedId'))
            require(cid_chg in calc_b['byId'] and cid_chg in calc_a['byId'],
                    f'{label}: PASS blocked — changed record {cid_chg!r} missing from before/after records')
            require(cid_fix in calc_b['byId'] and cid_fix in calc_a['byId'],
                    f'{label}: PASS blocked — fixed record {cid_fix!r} missing from before/after records')
            fix_b, fix_a = calc_b['byId'][cid_fix], calc_a['byId'][cid_fix]
            require(len(fix_b.get('teams', [])) >= 2,
                    f'{label}: PASS blocked — fixed record {cid_fix} must span >=2 teams')
            require(math.isclose(fix_b['amount'], fix_a['amount'], abs_tol=1e-6)
                    and math.isclose(fix_b['winRate'], fix_a['winRate'], abs_tol=1e-6),
                    f'{label}: PASS blocked — fixed record {cid_fix} mutated unexpectedly')
            chg_b, chg_a = calc_b['byId'][cid_chg], calc_a['byId'][cid_chg]
            expected_delta_ev = round(chg_a['amount'] * chg_a['winRate'] - chg_b['amount'] * chg_b['winRate'], 6)
            require(not math.isclose(expected_delta_ev, 0.0, abs_tol=1e-6),
                    f'{label}: PASS blocked — changed record {cid_chg} has zero EV delta')
            obs_b_ev, obs_a_ev = float(before['observedOpenEV']), float(after['observedOpenEV'])
            obs_delta_ev = round(obs_a_ev - obs_b_ev, 6)
            require(math.isclose(obs_delta_ev, expected_delta_ev, abs_tol=1e-6),
                    f'{label}: PASS blocked — metamorphic EV delta mismatch: observed={obs_delta_ev}, expected={expected_delta_ev}')
            require(math.isclose(obs_b_ev, calc_b['openEV'], abs_tol=1e-6),
                    f"{label}: PASS blocked — additive/constant offset detected in BEFORE snapshot: observed={obs_b_ev}, independent={calc_b['openEV']} (offset={round(obs_b_ev - calc_b['openEV'], 6)})")
            require(math.isclose(obs_a_ev, calc_a['openEV'], abs_tol=1e-6),
                    f"{label}: PASS blocked — additive/constant offset detected in AFTER snapshot: observed={obs_a_ev}, independent={calc_a['openEV']} (offset={round(obs_a_ev - calc_a['openEV'], 6)})")
            return dict(ruleKind=kind, enforced=True, deltaEV=obs_delta_ev,
                        beforeIndependentEV=calc_b['openEV'], afterIndependentEV=calc_a['openEV'])
    if kind == 'set_relation':
        mode = rule['mode']
        inputs, outputs = actual.get('inputs') or {}, actual.get('outputs') or {}
        if mode == 'stale_response_guard':
            f1, f2 = inputs.get('f1Ids'), inputs.get('f2Ids')
            require(isinstance(f1, list) and len(f1) >= 1 and isinstance(f2, list) and len(f2) >= 1,
                    f'{label}: PASS blocked — missing non-empty inputs.f1Ids and inputs.f2Ids')
            require(set(f1) != set(f2) and len(set(f1)) != len(set(f2)),
                    f'{label}: PASS blocked — f1Ids and f2Ids must differ in both ID set and cardinality')
            rendered, summary_cnt = outputs.get('renderedIds'), outputs.get('summaryCount')
            require(isinstance(rendered, list), f'{label}: PASS blocked — missing outputs.renderedIds')
            require(isinstance(summary_cnt, int) and not isinstance(summary_cnt, bool),
                    f'{label}: PASS blocked — missing integer outputs.summaryCount')
            require(outputs.get('newRenderedBeforeRelease') is True and outputs.get('staleOverwroteNew') is False,
                    f'{label}: PASS blocked — race sequence flags not satisfied')
            require(set(rendered) == set(f2) and len(rendered) == len(set(f2)),
                    f'{label}: PASS blocked — renderedIds {rendered} != expected f2Ids {f2}')
            require(summary_cnt == len(set(f2)),
                    f'{label}: PASS blocked — summaryCount={summary_cnt} != len(f2Ids)={len(set(f2))}')
            return dict(ruleKind=kind, enforced=True, f1Count=len(set(f1)), f2Count=len(set(f2)))
        if mode == 'confirmed_empty':
            kw = inputs.get('keyword')
            require(outputs.get('apiMatchedIds') == [], f"{label}: PASS blocked — expected confirmed empty apiMatchedIds=[]")
            require(outputs.get('renderedIds') == [], f"{label}: PASS blocked — expected empty renderedIds=[]")
            require(outputs.get('emptyStateShown') is True, f'{label}: PASS blocked — emptyStateShown must be True')
            require(outputs.get('summaryCount') == 0, f'{label}: PASS blocked — expected summaryCount==0 on confirmed empty set')
            require(outputs.get('preservedQuery') == kw and isinstance(kw, str) and kw.strip(),
                    f'{label}: PASS blocked — preservedQuery does not match keyword')
            return dict(ruleKind=kind, enforced=True, confirmedEmpty=True)
    raise ValueError(f'{label}: unhandled rule kind {kind!r}')


def validate_model_presentation(m, case_ids):
    """Validate model presentation metadata early without mutating the model."""
    mid = m.get('id', '?')
    kind = m.get('kind', '')
    name = kind.casefold()
    family = next((v for keys, v in [
        (('trạng thái', 'state', 'state machine'), 'state_flow'),
        (('thời gian', 'timeline', 'event timeline'), 'timeline'),
        (('quan hệ', 'liên kết', 'entity', 'data mapping'), 'entity_tree'),
        (('biên', 'boundary'), 'boundary_set'),
        (('quyền', 'matrix', 'ma trận'), 'matrix_2d'),
        (('checklist', 'kịch bản', 'scenario', 'set reconciliation', 'calculation oracle'), 'set_cards')]
        if any(k in name for k in keys)), 'decision_table')
    style = m.get('presentation', {})
    require(isinstance(style, dict), f'Invalid presentation for {mid}: presentation must be an object')
    shape = style.get('type', family)

    def _strings(values):
        return isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values)

    category = m.get('category', kind)
    technique = m.get('technique', kind)
    subtitle = style.get('subtitle', kind)
    require(_strings([category, technique, subtitle]),
            f'Invalid presentation for {mid}: category, technique, and subtitle must be non-empty strings')
    cols = style.get('columns', ['Nhánh', 'Điều kiện', 'Kỳ vọng'])
    require(_strings(cols) and len(cols) >= 2,
            f'Invalid presentation for {mid}: columns must contain at least 2 non-empty strings')
    if shape in ('timeline', 'state_flow', 'entity_tree'):
        require(len(cols) >= 3,
                f'Invalid presentation for {mid}: shape {shape!r} requires at least 3 columns')
    require(shape in ('decision_table', 'matrix_2d', 'timeline', 'state_flow', 'entity_tree', 'boundary_set', 'set_cards'),
            f'Invalid presentation for {mid}: unsupported presentation type {shape!r}')
    records = style.get('rows')
    if records is None:
        return
    require(isinstance(records, list) and (records or not m.get('branches')),
            f'Invalid presentation for {mid}: rows must be a non-empty list when branches exist')
    model_case_set = set(case_ids)
    actual = set()
    for idx, r in enumerate(records, 1):
        require(isinstance(r, dict), f'Invalid presentation for {mid}: row {idx} must be an object')
        cells = r.get('cells')
        require(_strings(cells), f'Invalid presentation for {mid}: row {idx} cells must be non-empty strings')
        require(len(cells) == len(cols),
                f'Invalid presentation for {mid}: row {idx} has {len(cells)} cells, expected {len(cols)} matching columns')
        row_cases = r.get('cases')
        require(_strings(row_cases),
                f'Invalid presentation for {mid}: row {idx} cases must be a list of case ID strings')
        unknown = sorted(set(row_cases) - model_case_set)
        require(not unknown,
                f'Invalid presentation for {mid}: row {idx} references unknown case(s) {unknown}')
        if shape == 'matrix_2d' and 'tones' in r:
            tones = r['tones']
            require(_strings(tones) and len(tones) == len(cells) - 1 and set(tones) <= {'ok', 'err', 'warn', 'neutral'},
                    f'Invalid presentation for {mid}: row {idx} tones must have {len(cells) - 1} values in ok/err/warn/neutral')
        actual.update(row_cases)
    missing = sorted(model_case_set - actual)
    require(not missing,
            f'Invalid presentation for {mid}: rows miss model cases {missing}')


REPORT_KINDS = {'DB', 'CONFIG', 'PERFORMANCE'}


def valid_reports(check):
    reports = check.get('supportingReports', [])
    return (isinstance(reports, list) and all(isinstance(r, str) and r in REPORT_KINDS for r in reports)
            and len(set(reports)) == len(reports)
            and (not reports or 'AUDIT' in check.get('proof', {}).get('layers', [])))


def design_constraints(check, obligation, questions):
    """Per-check declarations only. A case's other open questions do not propagate."""
    proof = check.get('proof', {})
    if 'decisionRef' in check:
        ref = check['decisionRef']
        if not (isinstance(ref, str) and ref in questions and obligation.get('question') == ref
                and obligation.get('pending') is True):
            yield 'DECISION_SCOPE_MISMATCH', 'Tách phần chờ quyết định và liên kết đúng nghĩa vụ đang mở.'
    declared = proof.get('rule') or {}
    samples = declared.get('designedSamples') or {}
    if declared.get('kind') == 'formula_oracle' and samples.get('family') == 'rounding_order':
        yield 'ORACLE_DOMAIN_MISMATCH', 'Không dùng tổng danh mục để kiểm thứ tự làm tròn từng giao dịch.'
    if 'probes' in check:
        from kit_design_quality import probe_errors
        yield from probe_errors(check['probes'], proof.get('expected', {}))
    if not valid_reports(check):
        yield 'EVIDENCE_LAYER_MISMATCH', 'Báo cáo phải thuộc DB, CONFIG, PERFORMANCE, không lặp và có tầng AUDIT.'
    else:
        claims = check.get('claimLayers', [])
        available = set(proof.get('layers', [])) | set(check.get('supportingReports', []))
        if (not isinstance(claims, list) or ('claimLayers' in check and not claims)
                or any(not isinstance(k, str) or k not in available for k in claims)):
            yield 'CLAIM_EXCEEDS_EVIDENCE', 'Tầng kết luận chưa có bằng chứng tương ứng trong phép kiểm.'
    if 'comparison' in check:
        comp = check['comparison']
        def named(obj, key):
            return isinstance(obj.get(key), str) and bool(obj[key].strip())
        if (not isinstance(comp, dict) or set(comp) not in
                ({'beforeInput','afterOutput'}, {'fixtureRef','afterOutput'})
                or not named(comp,'afterOutput') or comp['afterOutput'] not in proof.get('expected', {})
                or not (named(comp,'fixtureRef') or
                        (named(comp,'beforeInput') and comp['beforeInput'] in proof.get('inputs', {})))):
            yield 'MISSING_PRE_STATE', 'Đối chiếu cần một đầu vào trước thao tác hoặc mã mẫu cố định và một đầu ra đo được.'
    rule = proof.get('rule') or {}
    ref = rule.get('questionRef')
    qid = obligation.get('question')
    if (('questionRef' in rule and (not isinstance(ref,str) or not ref.strip()))
            or (ref and (ref not in questions or (qid and qid != ref)))
            or (qid and (qid not in questions or obligation.get('pending') is False))
            or ((qid or ref) and rule.get('domainStatus') == 'approved')):
        yield 'UNRESOLVED_DECISION_ASSUMED', 'Đối chiếu câu hỏi của nghĩa vụ với trạng thái quy tắc và mã quyết định.'


def check_migration(case, prior):
    """Check one explicit predecessor. Historical views are never modified."""
    cid = case['id']
    original = {x['id']: x for x in prior['checks']}
    migration = case['migration']
    mapping = migration['fromChecks']
    kind = migration.get('kind', 'E')
    require(kind in ('W','E','S'), cid+' invalid migration')
    require(set(mapping) == {x['id'] for x in case['checks']} and
            all(isinstance(ids,list) and ids and len(ids)==len(set(ids)) for ids in mapping.values())
            and set(original) == {v for ids in mapping.values() for v in ids},cid+' incomplete mapping')
    if kind == 'W':
        require(all(mapping.get(k)==[k] for k in original) and set(mapping)==set(original),
                cid+' changed check mapping')
        for k in ('testSurface','execProfile'):
            require(case.get(k)==prior.get(k),cid+' changed '+k)
    for check in case['checks']:
        for previous in mapping[check['id']]:
            src = original[previous]
            require(src['obligationId']==check['obligationId'],cid+' changed obligation')
            before, after = src.get('proof',{}), check.get('proof',{})
            layers = set(before.get('layers',[]))
            current = set(after.get('layers',[]))
            required = (layers & REPORT_KINDS) | set(src.get('supportingReports',[]))
            require(valid_reports(check) and layers-current <= REPORT_KINDS,cid+' lost proof layer')
            require(required <= set(check.get('supportingReports',[])) | (current & REPORT_KINDS),
                    cid+' missing required report')
            if kind == 'W':
                for key in ('proof','expected','supportingReports','comparison','claimLayers','minEvidence','probes','decisionRef'):
                    require(canonical(check.get(key))==canonical(src.get(key)),cid+' changed '+key)
            if kind != 'S':
                for key in before.keys()-{'layers','rule'}:
                    if key == 'expected' and isinstance(after.get(key),dict):
                        require(all(k in after[key] and canonical(after[key][k])==canonical(v)
                                    for k,v in before[key].items()),cid+' changed proof expected')
                    else:
                        require(key in after and canonical(after[key])==canonical(before[key]),cid+' changed proof '+key)
                if 'rule' in before:
                    old, new = before['rule'], after.get('rule')
                    # New static evidence may extend, never replace, an existing rule.
                    if isinstance(new,dict):
                        new={k:v for k,v in new.items() if k in old or k not in ('designedSamples','techniqueCoverage')}
                    reopened = (isinstance(new,dict) and new.get('domainStatus')=='open'
                                and new.get('questionRef') and old.get('questionRef',new['questionRef'])==new['questionRef']
                                and {k:v for k,v in new.items() if k not in ('domainStatus','questionRef')}
                                == {k:v for k,v in old.items() if k not in ('domainStatus','questionRef')})
                    require(new==old or reopened,cid+' changed proof rule')

    if kind == 'W':
        for key in ('setup','action'):
            require(case.get(key)==prior.get(key),cid+' review wording change in '+key)


def audit_migration(case, prior):
    try:
        check_migration(case, prior)
    except (ValueError, KeyError, TypeError) as exc:
        return [dict(caseId=case['id'],checkId=None,code='INVALID_RESULT_REUSE',
                     severity='suggestion' if 'review wording' in str(exc) else 'warning',
                     message=str(exc))]
    return []


def missing_api_step(case, check, inherited):
    """Flag explicit API assertions without a visible test step. Never score a run."""
    if 'API' not in (check.get('proof') or {}).get('layers', []):
        return False
    action = case.get('action') or ''
    if not action or re.search(r'\b(api|http[s]?|request|response|network|endpoint|fetch|xhr|curl|postman|get|post|patch|put|delete)\b|gọi dịch vụ|gửi (lệnh|yêu cầu)|đọc lại|phản hồi|lưu lượng|tab mạng', action, re.I):
        return False
    text = str(check.get('target',''))+' '+str(check.get('expected', inherited))
    # Question identifiers may contain status codes unrelated to the active assertion.
    text = re.sub(r'\[[^\]]*#[^\]]+\]', '', text)
    return bool(re.search(r'từ chối|khóa (sửa|edit|chuyển|cancel|hủy|%)|đọc lại.{0,30}api|\b(403|forbidden|denied)\b', text, re.I))


def audit_design_checks(design, source=None, analyses=None):
    """Read-only design audit flagging grounding issues without blocking drafts."""
    findings = []
    if not isinstance(design, dict):
        return findings
    if isinstance(source, str):
        source = inventory(source)
    if isinstance(source, dict):
        for ob in design.get('obligations', []):
            oid = ob.get('id', '?')
            for ref in ob.get('sources', []):
                line = source.get(ref)
                text = (line.get('text') if isinstance(line, dict) else str(line)) if line is not None else ''
                if QUESTION_META_RE.match(text):
                    findings.append(dict(
                        severity='error_block_pass', caseId=None, checkId=None, obligationId=oid,
                        code='QUESTION_META_IN_OBLIGATION',
                        message=f"{oid}: dòng metadata câu hỏi ({ref}) không nên gắn vào obligations[].sources; chuyển sang questions[].sources hoặc lineReview state='decision'.",
                    ))
    models = design.get('models', [])
    obligations = {o['id']:o for o in design.get('obligations',[]) if isinstance(o,dict) and 'id' in o}
    questions = {q['id'] for q in design.get('questions',[]) if isinstance(q,dict) and 'id' in q}
    defaults = {o.get('id'):o.get('expected','') for o in design.get('obligations',[]) if isinstance(o,dict)}
    by_model = {m.get('id'): m for m in models if isinstance(m, dict) and m.get('id')}
    branch_to_model = {
        b.get('id'): m.get('id')
        for m in models if isinstance(m, dict)
        for b in (m.get('branches') or []) if isinstance(b, dict) and b.get('id')
    }
    if design.get('schema') == 'review-2':
        for m in models:
            if not isinstance(m, dict) or 'category' not in m:
                continue
            mid = m.get('id', '?')
            cat, kind = m.get('category'), m.get('kind')
            if cat not in STANDARD_MODEL_CATEGORIES or kind not in STANDARD_MODEL_KINDS:
                findings.append(dict(
                    severity='warning', caseId=None, checkId=None, modelId=mid,
                    code='NON_STANDARD_MODEL_TAXONOMY',
                    message=f"{mid}: category={cat!r} hoặc kind={kind!r} nằm ngoài tập nhãn ISTQB chuẩn 4.8.",
                ))
    for case in design.get('cases', []):
        cid = case.get('id', '?')
        ep = case.get('execProfile') or {}
        setup = case.get('setup', '')
        declared_vars = set(VAR_TOKEN_RE.findall(setup))
        if ep.get('account') == 'any_reader':
            mentioned = [r for r in ROLE_HINTS if f'<User_{r}>' in setup]
            if mentioned:
                findings.append(dict(
                    severity='error_block_pass', caseId=cid, checkId=None,
                    code='ACCOUNT_PROFILE_MISMATCH',
                    message=f"{cid}: setup yêu cầu vai trò cụ thể {mentioned} nhưng execProfile.account='any_reader'.",
                ))
        if (re.search(r'\b(?:DB|SQL)\b', case.get('action',''), re.I)
                and not any('DB' in (x.get('supportingReports') or []) or 'DB' in x.get('proof',{}).get('layers',[])
                            for x in case.get('checks',[]))):
            findings.append(dict(severity='info',caseId=cid,checkId=None,code='REVIEW_STORAGE_STEP',
                                 message=cid+' · Có nhắc DB/SQL trong thao tác. Xác định đây là bước chuẩn bị, phép đo hay kết luận cần đối soát.'))
        used_case_vars = set()
        for fld in ('action', 'mustNot', 'expected'):
            val = case.get(fld)
            if isinstance(val, str):
                used_case_vars |= set(VAR_TOKEN_RE.findall(val))
        missing_case_vars = sorted(used_case_vars - declared_vars)
        if missing_case_vars:
            findings.append(dict(
                severity='error_block_pass', caseId=cid, checkId=None,
                code='UNDECLARED_CASE_VARIABLE',
                message=f"{cid}: biến {missing_case_vars} được dùng trong action/mustNot/expected nhưng chưa khai báo trong setup.",
            ))
        model = by_model.get(branch_to_model.get(case.get('branch')))
        for chk in case.get('checks', []):
            sid = chk.get('id', '?')
            proof = chk.get('proof') or {}
            rule = proof.get('rule')
            if rule and ('designedSamples' in rule or 'techniqueCoverage' in rule):
                from kit_design_quality import evaluate
                result=evaluate(rule)
                if analyses is not None:
                    analyses.setdefault(cid,{})[sid]=result
                for code,missing in [
                    ('NON_DISCRIMINATING_TEST_DATA',result.get('mutation',{}).get('survived')),
                    ('TECHNIQUE_COVERAGE_GAP',result.get('coverage',{}).get('missing'))]:
                    if missing:
                        findings.append(dict(severity='suggestion' if result['provisional'] else 'warning',
                                             caseId=cid,checkId=sid,code=code,
                                             message=f'{cid}/{sid} · {code} · {missing[:10]}'))
            target_text = chk.get('target', '')
            for code, message in design_constraints(chk, obligations.get(chk.get('obligationId'),{}), questions):
                findings.append(dict(severity='error_block_pass',caseId=cid,checkId=sid,
                                     code=code,message=f'{cid}/{sid} '+message))
            if missing_api_step(case, chk, defaults.get(chk.get('obligationId'), '')):
                findings.append(dict(severity='warning', caseId=cid, checkId=sid,
                    code='LAYER_ACTION_MISMATCH',
                    message=f'{cid} / {sid}: {target_text}. Chưa rõ bước thu bằng chứng API. Kiểm tra cách gửi yêu cầu, quan sát phản hồi hoặc đọc lại cùng khóa.'))
            used_chk_vars = set(VAR_TOKEN_RE.findall(target_text))
            if isinstance(chk.get('expected'), str):
                used_chk_vars |= set(VAR_TOKEN_RE.findall(chk['expected']))
            missing_chk_vars = sorted(used_chk_vars - declared_vars)
            if missing_chk_vars:
                findings.append(dict(
                    severity='error_block_pass', caseId=cid, checkId=sid,
                    code='UNDECLARED_CASE_VARIABLE',
                    message=f"{cid}/{sid}: biến {missing_chk_vars} trong target/expected chưa khai báo trong setup.",
                ))
            if model and model.get('kind') == 'Checklist' and 'PERFORMANCE' in (proof.get('layers') or []):
                findings.append(dict(
                    severity='warning', caseId=cid, checkId=sid, modelId=model.get('id'),
                    code='MIXED_CHECKLIST_MODEL',
                    message=f"{cid}/{sid}: phép kiểm tầng PERFORMANCE không nên gộp trong model Checklist ({model.get('id')}); tách sang Workload Matrix riêng.",
                ))
            if ep.get('data') == 'live_query' and not (rule and rule.get('kind') in ('formula_oracle', 'set_relation')):
                if re.search(r'(?:Amount\s+mở\s+\d+|EV\s+mở\s+\d+|\d+\s*\+\s*\d+\s*=\s*\d+)', target_text):
                    findings.append(dict(
                        severity='error_block_pass', caseId=cid, checkId=sid,
                        code='UNGROUNDED_HARDCODED_TOTAL',
                        message=f"{cid}/{sid}: ghi số tổng cứng ('{target_text}') trên ca live_query chưa có fixture khóa hoặc formula_oracle.",
                    ))
            if rule and rule.get('domainStatus') in ('open', 'unknown'):
                findings.append(dict(
                    severity='info_open_scope', caseId=cid, checkId=sid,
                    code='OPEN_DOMAIN_DENOMINATOR_UNKNOWN',
                    message=f"{cid}/{sid}: miền giá trị/luật còn mở ({rule.get('questionRef', 'open')}); không tính % phủ giả và chặn PASS.",
                ))
            if rule and rule.get('kind') == 'combinatorial' and 'designedRecordPatterns' in rule:
                ev = evaluate_combinatorial_rule(rule, rule['designedRecordPatterns'], rule.get('designedActiveSets', []))
                if ev['recordPairs']['missingPairs']:
                    findings.append(dict(
                        severity='warning', caseId=cid, checkId=sid, code='COMBINATORIAL_RECORD_PAIR_GAP',
                        message=f"{cid}/{sid}: recordPairs phủ {ev['recordPairs']['covered']}/{ev['recordPairs']['total']} (thiếu {ev['recordPairs']['missingPairs']}).",
                    ))
                if ev['activeFilterSets']['missingActiveSets']:
                    findings.append(dict(
                        severity='warning', caseId=cid, checkId=sid, code='COMBINATORIAL_ACTIVE_SET_GAP',
                        message=f"{cid}/{sid}: activeFilterSets phủ {ev['activeFilterSets']['nonEmptyCovered']}/{ev['activeFilterSets']['nonEmptyTotal'] or 'unknown'} (thiếu {ev['activeFilterSets']['missingActiveSets']}).",
                    ))
    return findings


def validate_objective(c, obs):
    cid = c['id']
    scopes = {'FE_BLACKBOX':{'UI','FILE'}, 'API_BLACKBOX':{'API'},
              'INTEGRATION_BLACKBOX':{'INTEGRATION','API','FILE','AUDIT','UI'}}
    scope = field(c,'testSurface')
    require(scope in scopes, cid+' invalid surface')
    boundary = c.get('boundary')
    require(isinstance(boundary,dict),cid+' missing boundary')
    texts = [field(c,'objective'),field(c,'riskDetected'),field(boundary,'entry'),field(boundary,'exit')]
    for key in ('inScope','open'):
        values = boundary.get(key,[])
        require(isinstance(values,list) and (key=='open' or values) and
                all(isinstance(x,str) and x.strip() for x in values),cid+' invalid '+key)
        texts.extend(values)
    require(isinstance(boundary.get('outOfScope'),list),cid+' missing exclusions')
    for item in boundary['outOfScope']:
        require(isinstance(item,dict) and field(item,'owner')!=cid,cid+' invalid owner')
        texts.append(field(item,'behavior'))
    if 'migration' in c:
        m=c['migration']
        require(isinstance(m,dict) and field(m,'kind') in ('W','E','S') and field(m,'reason'),cid+' migration')
        links=m.get('fromChecks')
        require(isinstance(links,dict) and set(links)=={x['id'] for x in c['checks']} and
                all(isinstance(v,list) and v and all(isinstance(t,str) and t.strip() for t in v)
                    for v in links.values()),cid+' check mapping')
    inherited=set()
    for x in c['checks']:
        oid=x['obligationId']
        if 'expected' not in x:
            require(oid not in inherited,cid+' shared inherited expectation '+oid)
            inherited.add(oid)
        texts.append(field(x if 'expected' in x else obs[oid],'expected'))
        ev=x.get('minEvidence')
        layers=x.get('proof',{}).get('layers',[])
        require(isinstance(ev,dict) and layers and ev.get('where')==layers
                and set(layers)<=scopes[scope],cid+' invalid evidence scope '+x['id'])
        texts.extend([field(ev,'observe'),field(ev,'sufficientWhen')])
        if 'ifUnavailable' in ev:
            field(ev,'ifUnavailable')
    setup=c['setup']
    missing=set(VAR_TOKEN_RE.findall(' '.join(texts)))-set(VAR_TOKEN_RE.findall(setup))
    require(not missing,cid+' UNDECLARED_CASE_VARIABLE '+str(sorted(missing)))
    if c.get('execProfile',{}).get('account')=='any_reader':
        require(not re.search(r'<User_(?!(?:Reader|Viewer)>)[A-Za-z0-9_]+>',setup),cid+' ACCOUNT_PROFILE_MISMATCH')


def execution_map(design):
    """Pin evidence requirements separately from actual observations."""
    return {c['id']: {x['id']: dict(x['proof'], **{k:x[k] for k in ('probes','decisionRef') if k in x})
                      for x in c['checks'] if 'proof' in x}
            for c in design['cases']}


def check_proof_schema(proof, label):
    require(isinstance(proof, dict) and set(proof) <= {'layers','inputs','expected','screen','splitFrom','locator','rule','rawScope'},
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
    if 'rawScope' in proof:
        scope = proof['rawScope']
        require(isinstance(scope, dict) and set(scope) == {'source', 'inputs', 'outputs'},
                label + ': rawScope needs source, inputs and outputs')
        require(isinstance(scope['source'], str) and scope['source'].strip(), label + ': missing raw source')
        for group, required in (('inputs', 'inputs'), ('outputs', 'expected')):
            names = scope[group]
            require(isinstance(names, list) and names and all(isinstance(k, str) and k.strip() for k in names)
                    and len(set(names)) == len(names) and set(names) == set(proof.get(required, {})),
                    label + ': rawScope must bind all ' + required)
    if 'rule' in proof:
        validate_proof_rule_schema(proof['rule'], label)
        if proof['rule']['kind']=='design_only':
            require(proof.get('expected'),label+': design samples cannot replace runtime expected')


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



def check_observation(s, need, obligation, cid, shots, resolve, historical=False, modern=False, require_pass_image=False):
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
        has_rule = bool(proof.get('rule'))
        for group in ('inputs','outputs'):
            facts = actual.get(group,{})
            require(isinstance(facts,dict) and all(
                key.strip() and (
                    (type(value) in (int,float,str,bool) and str(value).strip())
                    or (has_rule and isinstance(value, (list, dict)))
                )
                for key,value in facts.items()),label+': invalid '+group)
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
    if not historical and modern and proof.get('rule'):
        enforce_check_rule(s, need, obligation, cid)
    if modern and not historical and verdict in ('PASS', 'FAIL') and 'DB' in proof.get('layers', []):
        db_obs = (actual.get('byLayer') or {}).get('DB', '') if len(proof.get('layers', [])) > 1 else actual.get('observed', '')
        if (isinstance(db_obs, str)
                and re.search(r'\b(?:GET|POST|PUT|PATCH|DELETE)\s+/api/|\bHTTP\s+[245]\d{2}\b', db_obs, re.I)
                and not re.search(r'\bSELECT\s+[^;]+?\s+FROM\s+[^\s;]+', db_obs, re.I)
                and not proof.get('rawScope')):
            notices.append('Quan sát tầng DB chỉ dẫn chứng HTTP/REST API mà chưa có bằng chứng truy vấn hoặc đối soát dữ liệu lưu độc lập.')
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
    elif verdict == 'PASS' and 'UI' in layers:
        shot = s.get('image')
        if not shot:
            if require_pass_image:
                notices.append('Thiếu ảnh bằng chứng có khoanh chú thích tại màn hình PASS.')
        else:
            require(isinstance(shot,dict) and field(shot,'name') in shots,label+': unlinked image')
            require(resolve is not None, label+': image resolver required')
            path = resolve(field(shot,'file'))
            require(path.name==shot['name'] and path.is_file() and path.stat().st_size>0 and
                    hashlib.sha256(path.read_bytes()).hexdigest()==field(shot,'sha256'),label+': missing or altered image')
            if shot.get('screen')!=actual['screen'] or shot.get('annotated') is not True:
                notices.append('Kiểm tra đúng màn hình, vùng khoanh và chú thích ảnh bằng chứng PASS.')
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
                if source.get('rawHash'):
                    require(source['rawHash'] == s.get('rawHash'), label+'/'+sid+': raw capture changed')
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


def verify_raw_scope(s, need, cid, run, resolve, cache):
    """Compare observations with a separate, design-bound capture, before aggregation."""
    proof = need.get('proof', {})
    scope = proof.get('rawScope')
    if not scope or s['verdict'] not in ('PASS', 'FAIL') or run['kind'] == 'SIMULATION':
        return
    label = cid + '/' + s['id']
    require(resolve is not None, label + ': missing capture resolver')
    capture = resolve(scope['source'])
    require(capture.is_file() and capture.suffix.lower() == '.json'
            and not capture.samefile(resolve(field(s, 'evidence'))), label + ': independent capture required')
    key = ('capture', capture)
    if key not in cache:
        data = capture.read_bytes()
        cache[key] = (hashlib.sha256(data).hexdigest(), json.loads(data, object_pairs_hook=unique_fields))
    digest_value, raw = cache[key]
    require(digest_value == field(s, 'rawHash'), label + ': changed raw capture')
    audit = run['kind'] == 'EVIDENCE_REAUDIT'
    sid = s.get('fromCheck', s['id']) if audit else s['id']
    expected_run = run['baseRun'] if audit else run['id']
    require(isinstance(raw, dict) and raw.get('runId') == expected_run
            and raw.get('environment') == run['environment'] and raw.get('target') == run['target'],
            label + ': wrong capture identity')
    observed = raw.get('checks', {}).get(cid, {}).get(sid)
    require(isinstance(observed, dict), label + ': missing raw check')
    for group in ('inputs', 'outputs'):
        values = observed.get(group)
        actual = s['actual'].get(group, {})
        require(isinstance(values, dict) and set(scope[group]) <= actual.keys()
                and all(k in values and canonical(v) == canonical(values[k]) for k, v in actual.items()),
                label + ': raw mismatch ' + group)
    if 'DB' in proof['layers']:
        db = observed.get('db')
        require(isinstance(db, dict) and db.get('method') in ('SQL', 'STORAGE_RECONCILIATION')
                and all(isinstance(db.get(k), str) and db[k].strip() for k in ('queryId', 'recordKey'))
                and type(db.get('rowCount')) is int and db['rowCount'] >= 0,
                label + ': missing independent storage record')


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
        policy = report.get('audit', {}).get('capturePolicy')
        if policy is not None:
            import kit_capture
            kit_capture.check_policy(policy)
            pinned = policy.get('legacy', {}).get(rid)
            if pinned is not None:
                require(pinned == run_digest, 'Historical run changed: ' + rid)
            elif kind != 'SIMULATION':
                require(modern, 'capture-1 requires run-3')
            if pinned is not None or kind == 'SIMULATION':
                policy = None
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
                if original is report and s['verdict'] in ('PASS','FAIL'):
                    if need[sid].get('supportingReports') or need[sid].get('comparison'):
                        require(modern and policy is not None and
                                (run.get('baseRun') or rid) not in policy.get('legacy',{}),
                                f'{cid}/{sid}: independent capture required')
                    for code, reason in design_constraints(need[sid], obligation, original.get('questions', {})):
                        raise ValueError(f'{cid}/{sid} {code}: {reason}')
                for notice in check_observation(s, need[sid], obligation, cid, shots, resolve, historical=not strict, modern=modern, require_pass_image=(policy is not None)):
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
                        if policy is not None:
                            live_case_hash = live_design['cases'][cid]['caseHash']
                            kit_capture.verify(policy, run, case_hash, cid, need[sid], s, resolve, ev_cache, live_case_hash, result.get('bugRef'))
                        else:
                            verify_raw_scope(s, need[sid], cid, run, resolve, ev_cache)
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
    if original:
        analyses = {}
        data['audit']['checkFindings'] = audit_design_checks(original, data['source'], analyses)
        if analyses:
            data['audit']['sampleAnalysis']=analyses
    migration_base = getattr(args,'test_migration_base',None)
    if migration_base:
        require(migration_base in args.test_baseline,'Migration base must be a --test-baseline path')
    if original and (migration_base or len(baselines)==1):
        prior = baselines[read(migration_base,draft=True)['designHash']] if migration_base else next(iter(baselines.values()))
        for cid, case in data['cases'].items():
            if case.get('migration') and cid in prior['cases'] and case['caseHash'] != prior['cases'][cid]['caseHash']:
                data['audit']['checkFindings'].extend(audit_migration(case,prior['cases'][cid]))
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

