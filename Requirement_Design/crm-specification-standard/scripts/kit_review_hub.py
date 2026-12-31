"""Bind validated test contracts to the project-independent AGY v8 presentation."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re


def snapshot(path, source, target, fmt, restyle=False):
    """Only allow the user-supplied immutable v8 snapshot, never untrusted HTML."""
    raw = path.read_bytes()
    record = json.loads(Path(__file__).with_name('review_snapshots.json').read_text())['sha256']
    if record.get(hashlib.sha256(raw).hexdigest()) != hashlib.sha256(source.encode()).hexdigest():
        raise ValueError('Unregistered or stale review snapshot')
    html = raw.decode('utf-8')
    payload = json.JSONDecoder().raw_decode(html.split('const DATA = ', 1)[1])[0]
    if payload['epicId'] != target:
        raise ValueError('Snapshot target mismatch')
    if restyle:
        if fmt != 'html':
            raise ValueError('--test-restyle requires HTML')
        config = json.loads(Path(__file__).with_name('review_snapshots.json').read_text(encoding='utf-8'))['display'][hashlib.sha256(raw).hexdigest()]
        payload.update(rawSource=source,sourceHash=hashlib.sha256(source.encode()).hexdigest(),
                       designHash=hashlib.sha256(raw).hexdigest(),openNotes=False)
        for key,m in payload['models'].items():
            m['category'],m['kind'],m['technique']=config['labels'][key]
            m['checklist']=m['kind'].startswith('Checklist')
            m['examples']=config['examples'].get(key,[])
        for cid,tid in config['context']:
            c=payload['clauses'][cid]
            tc=payload['tcs'][tid]
            c['directTcs'].remove(tid)
            c['contextTcs']=sorted(set(c['contextTcs']+[tid]))
            tc['directClauses'].remove(cid)
            tc['contextClauses']=sorted(set(tc['contextClauses']+[cid]))
            for edge in payload['clauseEdges']:
                if edge['clauseId']==cid and edge['tcId']==tid:
                    edge['rel']='context'
            sid=c['section']
            if not any(payload['clauses'][k]['section']==sid for k in tc['directClauses']):
                sec=payload['sections'][sid]
                for obj,direct,context,key in [(sec,'directTcs','contextTcs',tid),(tc,'directSections','contextSections',sid)]:
                    obj[direct]=[x for x in obj[direct] if x!=key]
                    obj[context]=sorted(set(obj[context]+[key]))
                for mapping in sec['modelMappings']:
                    for item in mapping['tcs']:
                        if item['id']==tid:
                            item['rel']='context'
        return render_payload(payload)
    if fmt == 'json':
        return payload
    if fmt == 'html':
        return html
    return f"# {target} · Review Hub v8\n{len(payload['tcs'])} TC · {len(payload['runCatalog'])} đợt\n"


def history(data, report):
    catalog, snapshots, info = [], {}, {}
    names = dict(DRIFT='SPEC_OR_UI_DRIFT', PENDING='PENDING_E16', NOT_RUN='NOT_RUN')
    for r in report['runs']:
        snapshots[r['id']] = dict(runSourceKind=r['kind'], results={})
    for cid, case in report['cases'].items():
        hist, live = [], []
        for h in case['history']:
            kind = h['kind']
            prev = (live if kind == 'LIVE_RUN' else hist)
            old = prev[-1]['verdict'] if prev else None
            verdict = names.get(h['verdict'], h['verdict'])
            change = old is not None and old != verdict
            changed_design = bool(prev and prev[-1]['caseSpecSha256'] != h['caseHash'])
            trans = (kind if kind != 'LIVE_RUN' else 'INITIAL' if not live else
                     'LIVE_DESIGN_CHANGE' if changed_design else 'LIVE_EXEC_DELTA' if change else 'LIVE_NO_CHANGE')
            subs = [dict(x, verdict=names.get(x['verdict'], x['verdict'])) for x in h['checks'].values()]
            rec = dict(runId=h['run'], originalScenario=h['originalScenario'], sourceHash=h['sourceHash'],designHash=h['designHash'],originalChecks=h['originalChecks'], executedAt=h['at'], attemptNo=len(hist)+1,
                       runSourceKind=kind, envLabel=h['environment'], runnerName=kind,
                       runnerType=kind, runnerMode=kind, caseRevision=report['template']['schema'],
                       caseSpecSha256=h['caseHash'], stale=h['stale'], evidenceLevel='obligation_level',
                       requiredSubCheckCount=len(subs), providedSubCheckCount=len(subs),
                       warnings=h.get('warnings',[]), baseRun=h.get('baseRun'), plannedData=h['setup'],
                       selectedData=' · '.join(h.get('actualData',[])), observed=' · '.join(x['note'] for x in subs),
                       verdict=verdict, previousVerdict=old, transitionType=trans, designChanged=changed_design,
                       verdictChanged=change, bugRef=h['bugRef'], screenshots=h['screenshots'], subChecks=subs,
                       evidenceRef=' · '.join(x.get('evidence','') for x in subs))
            hist.append(rec)
            if kind == 'LIVE_RUN':
                live.append(rec)
            snapshots[h['run']]['results'][cid] = rec
        if not hist:
            continue
        audits = sum(x['runSourceKind']=='EVIDENCE_REAUDIT' for x in hist)
        actual = [h for h in hist if h['runSourceKind']!='SIMULATION']
        latest = actual[-1] if actual and not actual[-1]['stale'] else None
        info[cid] = dict(runCount=len(hist), liveRunCount=len(live), reauditCount=audits,
                         latest=latest, latestLiveOnly=live[-1] if live else None, requiresRetest=bool(actual and not latest and case.get('migration',{}).get('kind','S')=='S'),
                         previousRuns=[h for h in reversed(hist) if h is not latest], previousLiveRuns=list(reversed(live[:-1])),
                         transitionType=latest['transitionType'] if latest else 'INITIAL',
                         liveTransitionType=live[-1]['transitionType'] if live else 'INITIAL',
                         hasLatestLiveExecDelta=bool(latest) and latest['transitionType']=='LIVE_EXEC_DELTA',
                         hasAnyLiveExecDelta=any(x['transitionType']=='LIVE_EXEC_DELTA' for x in live),
                         hasAnyDesignChange=any(h['stale'] or h['designChanged'] for h in hist), hasEvidenceReaudit=bool(audits))
    for r in reversed(report['runs']):
        snap = snapshots[r['id']]
        records = snap['results']
        counts = Counter(x['verdict'] for x in records.values())
        snap.update(counts=counts, tcCount=len(records))
        catalog.append(dict(runId=r['id'], executedAt=r['at'], runSourceKind=r['kind'],
                            runner=dict(name=r['kind'], notes=''), recordCount=len(records),
                            warningCount=sum(bool(x['warnings']) for x in records.values()),
                            executedCount=sum(any(s['verdict'] in ('PASS','FAIL','SPEC_OR_UI_DRIFT','INSUFFICIENT_EVIDENCE') for s in x['subChecks'])
                                              for x in records.values()) if r['kind']=='LIVE_RUN' else 0,
                            counts=counts, file='', evidenceLevelCounts=dict(obligation_level=len(records))))
    data.update(tcRuns=info, runCatalog=catalog, snapshotsByRun=snapshots)


def bind(report):
    sections, clauses, models, cases, obs = {}, {}, {}, {}, {}
    questions = []
    edges = []
    target = report['target']
    title = report['markdown'].split('\n')[0].lstrip('# ').replace(target,'').strip(' –—')
    data = dict(epicId=target, epicTitle=title, revision='Review Hub v8 · '+report['sourceHash'][:10],
                designHash=report['designHash'], sourceHash=report['sourceHash'], sections=sections,
                clauses=clauses, models=models, tcs=cases, obligations=obs, openQuestions=questions,
                clauseEdges=edges, driftGroups=[])
    data['openNotes'] = report.get('openNotes', False)
    data['rawSource'] = report['markdown']
    sid = 'Intro'
    for line, s in report['source'].items():
        text = s['text']
        if re.match('^## ', text):
            sid = text.split()[1] if re.match(r'^## [EC]\d+\b', text) else 'SEC-'+line
            if sid in sections:
                sid = 'SEC-'+line
        section = sections.setdefault(sid,dict(id=sid, heading=s['section'], short=re.sub(r'^[EC]\d+\s+','',s['section']),
                                               blocks=[], clauseIds=[], sub='', pending=False))
        direct = sorted({cid for oid in s['obligations'] for cid in report['obligations'][oid]['cases']})
        context = sorted(set(s['context'])-set(direct))
        kind = 'normative' if s['obligations'] else 'editorial' if s['reason'] else s['kind']
        clauses[line] = dict(id=line, section=sid, text=text, lineRef=line, contentSha256=s['hash'],
                             kind=kind, directTcs=direct, contextTcs=context, obligationIds=s['obligations'])
        for rel, items in [('direct',direct),('context',context)]:
            edges.extend(dict(clauseId=line,tcId=c,rel=rel) for c in items)
        section['clauseIds'].append(line)
        section['blocks'].append(dict(type='p',clauseId=line,text=text))
    for i, entry in enumerate(report.get('sourceDecisions', [])):
        label = entry['id']
        key = label if re.fullmatch(r'[A-Z0-9_-]+', label) else 'SOURCE-'+str(i)
        if key in report['questions'] or any(q['id']==key for q in questions):
            continue
        raw = entry.get('raw_text') or entry.get('context') or entry['title']
        authority = entry.get('authority') or ''
        options = entry.get('options') or []
        status = ('Cần xác minh căn cứ' if authority and not options else
                  'Câu hỏi mở' if options or 'câu hỏi mở' in raw.lower() else 'Cần phân loại')
        refs = [k for k,c in clauses.items() if raw[:45] in c['text'] or entry['title'][:60] in c['text']]
        if not refs:
            refs = [k for k,c in clauses.items() if label in c['text'] and c['kind']=='normative']
        questions.append(dict(id=key, parentQ=('Tham chiếu E16 · chưa lập model' if report['models'] else status),title=entry['title'],owner=entry.get('owner','BA'),
            specAsks=raw,devObserved=authority or 'Cần BA xác nhận', sources=refs[:4],
            options=[dict(id='O'+str(j+1),label=o,expectedChanges=[]) for j,o in enumerate(options) if isinstance(o,str)],
            affected=[],retestTcs=[],referenceTcs=[]))
    data['audit'] = report.get('audit', {})
    data['sourceDigest']=report['sourceHash']
    for q in report['questions'].values():
        opts, affected = [], set()
        for op in q['options']:
            changes = [dict(tcId=x['id'],mode=x.get('mode','check'),lockedExpected=
                            {'skip':'Không áp dụng · ','add':'Bổ sung · ','replace':'Đổi kịch bản · '}.get(x.get('mode'),'')+x['expected']) for x in op.get('changes',[])]
            affected.update(x['tcId'] for x in changes)
            opts.append(dict(id=op['id'],label=op['label'],expectedChanges=changes,
                             newTcGap=op.get('gap'),devObserved=False))
        shared = set.intersection(*[{x['tcId'] for x in op['expectedChanges']} for op in opts])
        questions.append(dict(id=q['id'],parentQ=q['id'].split('#')[0],title=q['title'],owner=q['owner'],
                              sources=q.get('sources',[]),specAsks=q.get('prompt',q['title']),devObserved='Chưa xác nhận',
                              options=opts,retestTcs=sorted(shared),referenceTcs=[],affected=sorted(affected)))
    for oid, o in report['obligations'].items():
        links = []
        for cid in o['cases']:
            checks = [x for x in report['cases'][cid]['checks'] if x['obligationId']==oid]
            links.append(dict(tcId=cid, subCheckIds=[x['id'] for x in checks],
                              expectedBinding=' · '.join(x.get('expected',o['expected']) for x in checks)))
        obs[oid] = dict(id=oid,title=o['title'],expected=o['expected'],faultToCatch=o['fault'],
                        condition=o.get('condition',''),pending=o.get('pending',False),question=o.get('question',''),
                        clauseIds=o['sources'],tcLinks=links,
                        branch=', '.join(sorted({report['cases'][t]['branch'] for t in o['cases']})) or 'Chưa có ca')
    for mid, m in report['models'].items():
        derived = []
        for b in m['branches']:
            for cid in b['cases']:
                c = report['cases'][cid]
                ctx = [e['clauseId'] for e in edges if e['tcId']==cid and e['rel']=='context']
                ds = sorted({clauses[x]['section'] for x in c['sources']})
                cs = sorted({clauses[x]['section'] for x in ctx}-set(ds))
                qids = c['decisionIds']
                qs = [q for q in questions if q['id'] in qids]
                oids = sorted({x['obligationId'] for x in c['checks']})
                pending = c['pending']
                expected = [x.get('expected',obs[x['obligationId']]['expected']) for x in c['checks']]
                cases[cid] = dict(id=cid, name=c['title'], model=mid, branch=b['id'],
                    branchName=b['condition'], intent=c['title'], setupShort=c['setup'],
                    scenario=c.get('scenario',c['title']), actionShort=c['action'].splitlines(),
                    mustNot=c.get('mustNot',''), pending=pending, expectedPoints=expected,
                    questions=qids, openDecision=' · '.join(q['title'] for q in qs),
                    validBranches=[dict(id=op['id'],label=op['label'],questionId=q['id'],
                        devObserved=op.get('devObserved',False),newTcGap=op.get('newTcGap'),
                        lockedExpected=next((x['lockedExpected'] for x in op['expectedChanges']
                                             if x['tcId']==cid), '')) for q in qs for op in q['options']],
                    execProfile={k:c.get('execProfile',{}).get(k,'unknown') for k in ('mode','account','data')},
                    sections=ds+cs,directSections=ds,contextSections=cs,directClauses=c['sources'],
                    contextClauses=ctx,obligationIds=oids,requiredSubChecks=c['checks'],
                    caseRevision=report['template']['schema'],caseSpecSha256=c['caseHash'],lineage='')
                analysis=report.get('audit',{}).get('sampleAnalysis',{}).get(cid)
                if analysis:
                    cases[cid]['sampleAnalysis']=analysis
                if c.get('testSurface'):
                    cases[cid].update({k:c[k] for k in ('testSurface','objective','riskDetected','boundary','migration') if k in c})
                derived.append(dict(id=cid,name=c['title'],intent=c.get('scenario',c['title']),fromLogic=b['condition'],
                                    pending=pending,q=', '.join(qids)))
        models[mid] = dict(id=mid,title=m['title'],why=m['why'],kind=m['kind'],cluster='general',
                           var=m.get('variables',''),surfaceMapping=m.get('assumptions','Chưa xác nhận'),
                           sections=sorted({s for i in m['cases'] for s in cases[i]['sections']}),
                           tcs=m['cases'],derivedTcs=derived,branches=[b['id'] for b in m['branches']],
                           pending=any(cases[i]['pending'] for i in m['cases']),
                           **presentation(m,cases))
    for k, s in sections.items():
        ds = [i for i,c in cases.items() if k in c['directSections']]
        cs = [i for i,c in cases.items() if k in c['contextSections']]
        count = sum(clauses[i]['kind']=='normative' and not clauses[i]['obligationIds'] for i in s['clauseIds'])
        s.update(directTcs=ds,contextTcs=cs,tcs=ds+cs,models=sorted({cases[i]['model'] for i in ds+cs}),
                 unlinkedClauseCount=count,nonNormativeUnlinkedCount=0)
    data.update(sectionsOrder=list(sections),modelsOrder=list(models))
    for q in questions:
        for line in q.get('sources',[]):
            clauses[line].setdefault('questionIds',[]).append(q['id'])
    history(data, report)
    return data


def presentation(m, cases):
    """Use the same semantic visual primitives for every review-1 design."""
    kind = m['kind']
    name = kind.casefold()
    family = next((v for keys,v in [
        (('trạng thái','state','state machine'),'state_flow'),
        (('thời gian','timeline','event timeline'),'timeline'),
        (('quan hệ','liên kết','entity','data mapping'),'entity_tree'),
        (('biên','boundary'),'boundary_set'),
        (('quyền','matrix','ma trận'),'matrix_2d'),
        (('checklist','kịch bản','scenario','set reconciliation','calculation oracle'),'set_cards')]
        if any(k in name for k in keys)), 'decision_table')
    style = m.get('presentation', {})
    if not isinstance(style,dict):
        raise ValueError(f"Invalid presentation for {m['id']}: presentation must be an object")
    shape = style.get('type',family)
    def require(ok, detail='invalid configuration'):
        if not ok:
            raise ValueError(f"Invalid presentation for {m['id']}: {detail}")
    def strings(values):
        return isinstance(values,list) and all(isinstance(v,str) and v.strip() for v in values)
    category = m.get('category',kind)
    technique = m.get('technique',kind)
    require(strings([category,technique,style.get('subtitle',kind)]), 'category, technique, and subtitle must be non-empty strings')
    def links(ids):
        return [dict(id=t,label=t,mode='primary') for t in ids]
    cols=style.get('columns',['Nhánh','Điều kiện','Kỳ vọng'])
    require(strings(cols) and len(cols)>=2, 'columns must contain at least 2 non-empty strings')
    records=style.get('rows')
    if records is None:
        cols=['Nhánh','Điều kiện','Kỳ vọng']
        records=[dict(cells=[b['id'],b['condition'],' · '.join(dict.fromkeys(
            e for t in b['cases'] for e in cases[t]['expectedPoints'])) or 'Chưa có ca'],cases=b['cases']) for b in m['branches']]
    require(isinstance(records,list) and (records or not m['branches']), 'rows must be a non-empty list when branches exist')
    actual=set()
    for idx, r in enumerate(records, 1):
        require(isinstance(r,dict), f'row {idx} must be an object')
        cells = r.get('cells')
        require(strings(cells), f'row {idx} cells must be non-empty strings')
        require(len(cells)==len(cols), f'row {idx} has {len(cells)} cells, expected {len(cols)} matching columns')
        row_cases = r.get('cases')
        require(strings(row_cases), f'row {idx} cases must be a list of case ID strings')
        unknown = sorted(set(row_cases) - set(m['cases']))
        require(not unknown, f'row {idx} references unknown case(s) {unknown}')
        actual.update(row_cases)
    missing = sorted(set(m['cases']) - actual)
    require(not missing, f'rows miss model cases {missing}')
    rows=[(r['cells'], links(r['cases'])) for r in records]
    v=dict(type=shape,subtitle=style.get('subtitle',kind))
    if shape=='decision_table':
        v.update(columns=cols+['Test Case'],rows=[dict(cells=c,tcs=t) for c,t in rows])
    elif shape=='matrix_2d':
        v.update(rowHeader=cols[0],colHeaders=cols[1:],rows=[])
        for idx, (r,(c,t)) in enumerate(zip(records,rows), 1):
            tones=r.get('tones',['neutral']*(len(c)-1))
            require(strings(tones) and len(tones)==len(c)-1 and set(tones)<={'ok','err','warn','neutral'},
                    f'row {idx} tones must have {len(c)-1} values in ok/err/warn/neutral')
            v['rows'].append(dict(label=c[0],cells=[dict(badge=val,tone=tone,tcs=t if val!='—' else [])
                                                  for val,tone in zip(c[1:],tones)]))
    elif shape in ('timeline','state_flow','entity_tree'):
        require(len(cols)>=3, f'shape {shape!r} requires at least 3 columns')
        if shape=='timeline':
            v['lanes']=[dict(t1=c[0],t2=c[1],t3=' · '.join(c[2:]),tcs=t) for c,t in rows]
        if shape=='state_flow':
            v['transitions']=[{'from':c[0],'event':c[1],'to':' · '.join(c[2:]),'tcs':t} for c,t in rows]
        if shape=='entity_tree':
            v['nodes']=[dict(title=c[0],branch=' → '.join(c[1:-1]),note=c[-1],tcs=t) for c,t in rows]
    elif shape=='boundary_set':
        v.update(rulerTitle=cols[0],invariant=m['why'],pages=[dict(label=' · '.join(c),pins=[
            dict(n=c[0],tc=x['id']) for x in t]) for c,t in rows])
    elif shape=='set_cards':
        v['cards']=[dict(title=c[0],rule=' · '.join(c[1:]),tcs=t,status='warn' if not t else 'ok') for c,t in rows]
    else:
        require(False, f'unsupported presentation type {shape!r}')
    return dict(category=category,technique=technique,checklist=name.startswith('checklist'),visual=v)


def render_payload(payload):
    data = json.dumps(payload,ensure_ascii=False,allow_nan=False).replace('<',r'\u003c')
    return Path(__file__).with_name('review_hub_v8.html').read_text(encoding='utf-8').replace('/*V8_DATA*/', data)


def render(report):
    return render_payload(bind(report))

