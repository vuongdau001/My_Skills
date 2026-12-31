"""capture-1. Runtime observations, independent matching and run-3 assembly.

The caller supplies measured facts, never verdicts. No network or CRM dependencies.
"""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import math
import uuid
from pathlib import Path
import re

SCHEMA = 'capture-1'
INSUFFICIENT = 'INSUFFICIENT_EVIDENCE'
DECIDED = {'PASS', 'FAIL'}
OPTIONAL = {'executionId','sequence','observedAt','startedAt','db', 'screen', 'byLayer', 'image', 'bugRef', 'matrix', 'records', 'before', 'after'}
IDENTITY = {'actorRole', 'fixtureId'}
REQUIRED = IDENTITY | {'caseHash', 'layers', 'inputs', 'outputs', 'steps', 'observed',
                       'setupVerified', 'setup', 'source'}
FORBIDDEN = re.compile(r'password|passwd|cookie|bearer\s|authorization|secret|token|privatekey|dsn$|api[_-]?key', re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    value = dict(pairs)
    require(len(pairs) == len(value), 'Duplicate capture property')
    return value


def text(value):
    return isinstance(value, str) and bool(value.strip()) and value.strip().lower() not in ('?', '-', 'tbd', 'unknown', 'n/a')


def safe_data(obj):
    if isinstance(obj, dict):
        for key, value in obj.items():
            require(isinstance(key, str) and not FORBIDDEN.search(key), 'Sensitive or invalid capture field')
            safe_data(value)
    elif isinstance(obj, list):
        for value in obj:
            safe_data(value)
    elif isinstance(obj, str):
        require(not re.search(r'(?i)bearer\s+\S+|(?:password|cookie|token|secret)\s*[:=]|://[^/\s]+:[^/\s]+@', obj),
                'Sensitive value in capture')
    else:
        require(obj is None or type(obj) in (int, bool) or type(obj) is float and math.isfinite(obj),
                'Invalid capture scalar')


def safe_id(value):
    require(text(value) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,95}', value), 'Invalid run ID')
    return value


def check_policy(policy):
    require(isinstance(policy, dict) and policy.get('schema') == SCHEMA, 'Unknown capture policy')
    folder = policy.get('directory')
    require(text(folder) and not Path(folder).is_absolute() and '..' not in Path(folder).parts,
            'Invalid capture directory')
    pins = policy.get('legacy', {})
    require(isinstance(pins, dict) and all(re.fullmatch(r'[0-9a-f]{64}', v) for v in pins.values()),
            'Invalid historical run pins')
    return policy


def _valid_image(row):
    image = row.get('image')
    if not isinstance(image, dict):
        return False
    if not all(text(image.get(k)) for k in ('name', 'file', 'sha256')):
        return False
    if image.get('screen') != row.get('screen'):
        return False
    return image.get('annotated') is True


def verify_unique_case_images(doc):
    """Subchecks within one case may share an annotated proof image; distinct cases may not."""
    names = {}
    hashes = {}
    for cid, checks in (doc.get('checks') or {}).items():
        if not isinstance(checks, dict):
            continue
        for row in checks.values():
            if not isinstance(row, dict):
                continue
            image = row.get('image')
            if not isinstance(image, dict):
                continue
            name = image.get('name')
            digest = image.get('sha256')
            if text(name):
                owner = names.get(name)
                require(owner in (None, cid), f'{cid}: reused screenshot from {owner} ({name})')
                names[name] = cid
            if text(digest):
                owner = hashes.get(digest)
                require(owner in (None, cid), f'{cid}: reused screenshot digest from {owner} ({name})')
                hashes[digest] = cid


def assess(row, proof, case_hash):
    """Return a reason for each non-decisive outcome. Bad setup never proves a defect."""
    require(isinstance(row, dict) and REQUIRED <= row.keys() <= REQUIRED | OPTIONAL, 'Invalid capture fields')
    safe_data(row)
    require(row['caseHash'] == case_hash, 'Wrong caseHash in capture')
    require(all(text(row[k]) for k in ('actorRole','fixtureId','steps','observed','source')), 'Missing observation identity')
    require(type(row['setupVerified']) is bool, 'Invalid setupVerified')
    inputs, outputs = row['inputs'], row['outputs']
    require(isinstance(inputs, dict) and isinstance(outputs, dict) and inputs.keys().isdisjoint(outputs),
            'Invalid input and output facts')
    require(isinstance(row['layers'],list) and row['layers'] and all(text(v) for v in row['layers']), 'Missing layer')
    setup = row['setup']
    require(isinstance(setup,dict) and set(setup)=={'required','observed'} and
            all(isinstance(x,dict) for x in setup.values()), 'Missing setup comparison')
    wanted, got = setup['required'], setup['observed']
    if not row['setupVerified'] or not IDENTITY <= wanted.keys() or canonical(wanted)!=canonical(got):
        return INSUFFICIENT, 'Thiếu đối chứng hoặc điều kiện thực tế khác điều kiện đã lập trước khi chạy.'
    if any(row[k] != got[k] for k in IDENTITY) or any(canonical(inputs[k])!=canonical(got[k]) for k in got.keys() & inputs.keys()):
        return INSUFFICIENT, 'Vai trò hoặc dữ liệu thực tế không khớp đầu vào.'
    if not inputs or not outputs or set(proof['layers']) != set(row['layers']):
        return INSUFFICIENT, 'Thiếu đầu vào, kết quả hoặc bằng chứng đúng tầng.'
    if any(k not in inputs or canonical(inputs[k]) != canonical(v) for k,v in proof.get('inputs',{}).items()):
        return INSUFFICIENT, 'Đầu vào khác thiết kế.'
    if 'UI' in proof['layers'] and (not text(row.get('screen')) or row['screen'] != proof.get('screen',row['screen'])):
        return INSUFFICIENT, 'Thiếu đúng màn hình theo thiết kế.'
    if len(proof['layers']) > 1:
        facts = row.get('byLayer',{})
        if not all(text(facts.get(k)) for k in proof['layers']) or len(set(facts.values())) != len(proof['layers']):
            return INSUFFICIENT, 'Cần quan sát riêng từng tầng.'
    if 'DB' in proof['layers']:
        db = row.get('db',{})
        if not (db.get('method') in ('SQL','STORAGE_RECONCILIATION') and text(db.get('queryId'))
                and text(db.get('recordKey')) and type(db.get('rowCount')) is int and db['rowCount'] >= 0):
            return INSUFFICIENT, 'Thiếu bằng chứng truy vấn hoặc đối soát dữ liệu lưu độc lập.'
    expected = proof.get('expected')
    if not expected or not expected.keys() <= outputs.keys():
        return INSUFFICIENT, 'Thiếu kỳ vọng có kiểu hoặc thiếu giá trị đo để đối chiếu.'
    if all(canonical(outputs[k]) == canonical(v) for k,v in expected.items()):
        if 'UI' in proof['layers'] and not _valid_image(row):
            return INSUFFICIENT, 'Có kết quả PASS UI nhưng thiếu ảnh bằng chứng có khoanh chú thích tại đúng màn hình.'
        return 'PASS', 'Đầu vào và các giá trị đo khớp thiết kế.'
    if not text(row.get('bugRef')):
        return INSUFFICIENT, 'Có sai lệch cần xác nhận, chưa có mã lỗi.'
    if 'UI' in proof['layers']:
        if not _valid_image(row):
            return INSUFFICIENT, 'Có sai lệch UI nhưng thiếu ảnh chú thích tại màn hình lỗi.'
    return 'FAIL', 'Điều kiện kiểm tra đúng, có giá trị đo khác kỳ vọng.'


def verify_supporting(check, row):
    """Require independently recorded facts, never infer storage from a response."""
    from kit_test_review import valid_reports
    if 'proof' in check:
        require(valid_reports(check),check['id']+' invalid supportingReports')
    for kind in check.get('supportingReports', []):
        out = row.get('outputs', {})
        if kind == 'DB':
            db = row.get('db') or {}
            valid = (isinstance(db,dict) and db.get('method') in ('SQL','STORAGE_RECONCILIATION')
                     and text(db.get('queryId')) and text(db.get('recordKey'))
                     and type(db.get('rowCount')) is int and db['rowCount'] >= 0)
        elif kind == 'CONFIG':
            valid = all(text(out.get(k)) for k in ('configurationId','environment','effectiveAt'))
        elif kind == 'PERFORMANCE':
            valid = (all(text(out.get(k)) for k in ('reportId','metric','window','loadProfile'))
                     and type(out.get('sampleCount')) is int and out['sampleCount'] > 0)
        else:
            valid = False
        require(valid, check['id']+' missing supporting report '+kind)


def assess_check(row, check, case_hash):
    outcome = assess(row,check['proof'],case_hash)
    if outcome[0] in DECIDED:
        try:
            verify_supporting(check, row)
        except ValueError as exc:
            return INSUFFICIENT, str(exc)
        comp = check.get('comparison',{})
        if 'fixtureRef' in comp and row['fixtureId'] != comp['fixtureRef']:
            return INSUFFICIENT, 'Sai mã mẫu đối chứng.'
    return outcome


def begin_execution():
    return dict(executionId=uuid.uuid4().hex, startedAt=datetime.now().astimezone().isoformat())


def stamp(execution, sequence):
    return dict(execution, sequence=sequence, observedAt=datetime.now().astimezone().isoformat())


def instant(value):
    require(text(value),'Missing execution timestamp')
    parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
    require(parsed.tzinfo is not None,'Execution needs timezone')
    return parsed


def verify_execution(doc,cid):
    rows=list(doc['checks'][cid].values())
    require(rows and all(type(r.get('sequence')) is int and r['sequence']>0 for r in rows),
            cid+' missing execution sequence')
    rows.sort(key=lambda r:r['sequence'])
    first=rows[0]
    eid=safe_id(first.get('executionId'))
    require(all(not any(r.get('executionId')==eid for r in others.values())
                for other,others in doc['checks'].items() if other!=cid),cid+' reused executionId')
    last=instant(first.get('startedAt'))
    end=instant(doc['at'])
    for n,row in enumerate(rows,1):
        require(row.get('executionId')==eid and row['sequence']==n and row.get('startedAt')==first['startedAt']
                and all(row.get(k)==first.get(k) for k in ('actorRole','fixtureId'))
                and canonical(row.get('setup'))==canonical(first.get('setup')),cid+' mixed execution')
        t=instant(row.get('observedAt'))
        require(last<=t<=end,cid+' execution order')
        last=t


def capture_record(case, setup, observation):
    """Called at the runner boundary. Copy so later modifications cannot change earlier observations."""
    data = dict(observation)
    require(not {'caseHash','setup','setupVerified','verdict','expected'} & data.keys(), 'Reserved observation field')
    actual = data.pop('observedSetup')
    data.update(caseHash=case['caseHash'],setup={'required':setup,'observed':actual},
                setupVerified=bool(setup) and canonical(setup)==canonical(actual))
    return json.loads(canonical(data))


def verify(policy, run, case_hash, cid, check, sub, resolve, cache, base_case_hash=None, bug_ref=None):
    """Require the same binding in JSON view, HTML export and the project gate."""
    audited = run['kind']=='EVIDENCE_REAUDIT'
    rid = safe_id(run['baseRun'] if audited else run['id'])
    sid = sub.get('fromCheck',sub['id']) if audited else sub['id']
    label = cid+'/'+sid
    file = resolve(policy['directory']+'/'+rid+'.capture.json')
    require(file.is_file() and not file.samefile(resolve(sub['evidence'])), label+': independent capture required')
    key = ('capture-1',file)
    if key not in cache:
        content = file.read_bytes()
        cache[key] = (sha(content), json.loads(content, object_pairs_hook=unique))
    digest, doc = cache[key]
    require(digest == sub.get('rawHash'), label+': changed raw capture')
    require(doc.get('schema')==SCHEMA and doc.get('runId')==rid and doc.get('target')==run['target']
            and doc.get('designHash')==(run['baseDesignHash'] if audited else run['designHash'])
            and doc.get('environment')==run['environment'],label+': wrong capture identity')
    if not audited:
        require(doc.get('at') == run['at'], label+': altered measurement time')
    if check.get('minEvidence'):
        verify_execution(doc,cid)
    verify_unique_case_images(doc)
    raw = doc['checks'].get(cid,{}).get(sid)
    require(raw is not None, label+': missing raw check')
    if check.get('minEvidence'):
        require(raw['executionId']==sub.get('executionId'),label+' changed executionId')
    verdict, why = assess_check(raw,check,base_case_hash or case_hash)
    for k in ('inputs','outputs','layers','screen','byLayer','matrix','records','before','after','steps'):
        require(canonical(raw.get(k))==canonical(sub['actual'].get(k)),label+': raw mismatch '+k)
    require(raw['fixtureId']==sub['actual']['data'],label+': wrong fixture')
    if not audited or sub['verdict'] in DECIDED:
        require(raw['observed']==sub['actual']['observed'] and raw.get('image')==sub.get('image'),
                label+': altered observation')
    if sub['verdict']=='FAIL':
        require(raw.get('bugRef')==bug_ref, label+': altered bug reference')
    if sub['verdict'] in DECIDED:
        require(verdict==sub['verdict'],label+': '+why)


def new_capture(view, run_id, environment, at):
    safe_id(run_id)
    require(text(environment) and datetime.fromisoformat(at.replace('Z','+00:00')).tzinfo is not None,
            'Environment and zoned timestamp required')
    return dict(schema=SCHEMA,runId=run_id,target=view['target'],environment=environment,
                designHash=view['designHash'],at=at,checks={})


def record(doc, view, cid, sid, setup, observation):
    require(doc['designHash']==view['designHash'] and doc['target']==view['target'],'Capture design changed')
    case = view['cases'][cid]
    check = next((x for x in case['checks'] if x['id']==sid),None)
    require(check is not None and sid not in doc['checks'].get(cid,{}),cid+'/'+sid+': unknown or duplicate check')
    row = capture_record(case, setup, observation)
    assess_check(row,check,case['caseHash'])
    if case.get('testSurface'):
        pending=dict(doc['checks'].get(cid,{}), **{sid:row})
        verify_execution(dict(doc,checks=dict(doc['checks'],**{cid:pending})),cid)
    doc['checks'].setdefault(cid,{})[sid]=row


def encode(data):
    return (json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def write_new(path, data):
    with path.open('xb') as stream:
        stream.write(data)


def save_capture(path, doc):
    require(doc['checks'] and path.name==safe_id(doc['runId'])+'.capture.json','Empty or misnamed capture')
    safe_data(doc)
    verify_unique_case_images(doc)
    payload = encode(doc)
    write_new(path,payload)
    return sha(payload)


def assemble(view, raw_path, raw_hash, evidence_name, rules):
    """Only uses saved, hashed observations. No observations means no new result for the case."""
    payload=raw_path.read_bytes()
    require(sha(payload)==raw_hash,'Changed capture before grading')
    doc=json.loads(payload,object_pairs_hook=unique)
    rid=safe_id(doc['runId'])
    require(raw_path.name==rid+'.capture.json' and doc['schema']==SCHEMA and doc['checks']
            and doc['target']==view['target'] and doc['designHash']==view['designHash'],'Capture identity mismatch')
    verify_unique_case_images(doc)
    evidence=dict(runId=rid,environment=doc['environment'],checks={})
    run=dict(schema='run-3',kind='LIVE_RUN',id=rid,at=doc['at'],environment=doc['environment'],
             designHash=view['designHash'],target=view['target'],results=[])
    for cid, observations in doc['checks'].items():
        case = view['cases'][cid]
        require(observations and observations.keys()<={c['id'] for c in case['checks']},'Unknown check')
        if case.get('testSurface'):
            verify_execution(doc,cid)
        result=dict(id=cid,caseHash=case['caseHash'],subChecks=[],screenshots=[])
        run['results'].append(result)
        for check in case['checks']:
            sid=check['id']
            ob=view['obligations'][check['obligationId']]
            sub={k:check[k] for k in ('id','target','obligationId')}
            result['subChecks'].append(sub)
            row=observations.get(sid)
            if ob.get('pending') or not row:
                decisions=[ob['question']] if ob.get('pending') else case.get('decisionIds',[])
                why='Chờ quyết định '+', '.join(decisions) if decisions else 'Chưa có quan sát cho phép kiểm.'
                sub.update(verdict='PENDING' if decisions else 'NOT_RUN',reason=why,note=why,
                           nextStep='Xác nhận kỳ vọng và thu bằng chứng cho '+check['target'])
                continue
            verdict,why=assess_check(row,check,case['caseHash'])
            if verdict in DECIDED:
                for code, reason in rules.design_constraints(check,ob,view.get('questions',{})):
                    verdict,why=INSUFFICIENT,code+' '+reason
                    break
            actual={k:row[k] for k in ('inputs','outputs','layers','screen','byLayer','matrix','records','before','after','steps','observed') if k in row}
            actual['data']=row['fixtureId']
            sub.update(verdict=verdict,actual=actual)
            if case.get('testSurface'):
                sub['executionId']=row['executionId']
            if verdict=='PASS' and check['proof'].get('rule'):
                try:
                    rules.enforce_check_rule(sub,check,ob,cid)
                except ValueError as error:
                    verdict,why=INSUFFICIENT,str(error)
            if verdict=='FAIL':
                require(result.get('bugRef',row['bugRef'])==row['bugRef'], cid+': conflicting bug references')
                result['bugRef']=row['bugRef']
            if row.get('image'):
                sub['image']=row['image']
                if row['image']['name'] not in result['screenshots']:
                    result['screenshots'].append(row['image']['name'])
            evidence['checks'].setdefault(cid,{})[sid]=dict(row['inputs'],**row['outputs'])
            note=('[Màn hình] '+row.get('screen','/'.join(row['layers']))+' | [Các bước] '+row['steps']
                  +' | [Thực tế] '+row['observed']+' | [Căn cứ Spec] '+view['target']+' '+', '.join(ob['sources']))
            sub.update(verdict=verdict,basis=ob['sources'],rawHash=raw_hash,reason=why,note=note,
                       nextStep={'PASS':'Giữ bằng chứng.','FAIL':'Kiểm tra sai lệch theo mã lỗi.'}.get(verdict,'Bổ sung bằng chứng và kiểm lại.'),
                       locator='checks.'+cid+'.'+sid,evidence=evidence_name)
    data=encode(evidence)
    for result in run['results']:
        for sub in result['subChecks']:
            if sub.get('evidence'):
                sub['evidenceHash']=sha(data)
    return run,data
