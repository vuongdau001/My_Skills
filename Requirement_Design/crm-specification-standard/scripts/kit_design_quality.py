"""Deterministic counterexamples for typed design samples. Never execute supplied code."""
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN, localcontext
from itertools import combinations, product
from math import prod, isfinite
import re


def need(ok, message):
    if not ok:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def number(value):
    need(type(value) in (str, int) and re.fullmatch(r'-?[0-9]{1,18}(?:\.[0-9]{1,12})?', str(value)),
         'Use integer or plain decimal text')
    return Decimal(str(value))


def mutations(spec):
    need(isinstance(spec,dict), 'Missing designedSamples object')
    family, rows = spec.get('family'), spec.get('rows')
    need(isinstance(rows,list) and 0 < len(rows) <= 10000 and all(isinstance(r,dict) for r in rows),
         'Expected 1..10000 sample rows')
    tested, witnesses = set(), {}

    def compare(index, expected, actual, variants):
        need(type(expected) is type(actual) and expected == actual, f'Row {index}: incorrect sample expectation')
        for name, value in variants.items():
            tested.add(name)
            if value != actual:
                witnesses.setdefault(name,index)

    with localcontext() as ctx:
        ctx.prec = 80
        if family == 'string_match':
            needle = spec.get('needle')
            need(nonempty(needle), 'Missing needle')
            key = needle.casefold()
            for i,row in enumerate(rows,1):
                value = row.get('value')
                need(isinstance(value,str), 'Invalid value')
                text = value.casefold()
                compare(i,row.get('expected'),key in text,
                        dict(equals=key==text,startsWith=text.startswith(key),endsWith=text.endswith(key),
                             caseSensitive=needle in value,returnAll=True))
        elif family == 'filter_boolean':
            op = spec.get('operator')
            need(op in ('AND','OR'), 'Unknown operator')
            fn, other = (all,any) if op=='AND' else (any,all)
            width = None
            for i,row in enumerate(rows,1):
                bits = row.get('values')
                need(isinstance(bits,list) and 2<=len(bits)<=32 and all(type(b) is bool for b in bits)
                     and width in (None,len(bits)), 'Expected equal width boolean lists')
                width = len(bits)
                variants = {f'ignoreInput{j+1}':fn(bits[:j]+bits[j+1:]) for j in range(width)}
                compare(i,row.get('expected'),fn(bits),dict(variants,swapOperator=other(bits)))
        elif family == 'page_aggregation':
            # All rows of a given identity represent the same business record.
            seen, included = {}, []
            for row in rows:
                key,page,flag = row.get('id'),row.get('page'),row.get('include')
                amount = number(row.get('amount'))
                need(nonempty(key) and type(page) is int and page>0 and type(flag) is bool, 'Invalid record')
                need(key not in seen or seen[key]==(amount,flag), 'Conflicting duplicate')
                seen[key]=(amount,flag)
                if flag:
                    included.append((key,page,amount))

            def total(pairs):
                values=list(pairs)
                return len(values),sum(values,Decimal(0))

            def unique(page=None):
                return total({k:a for k,p,a in included if page is None or p==page}.values())

            want=spec.get('expected')
            need(isinstance(want,dict) and type(want.get('count')) is int,'Expected count and total')
            pages=[r['page'] for r in rows]
            compare(1,(want['count'],number(want.get('total'))),unique(),
                    dict(firstPage=unique(min(pages)),lastPage=unique(max(pages)),
                         countDuplicates=total(a for _,_,a in included),
                         ignoreFilter=total(a for a,_ in seen.values())))
        elif family == 'rounding_order':
            order,scale=spec.get('order'),spec.get('scale')
            need(order in ('product','rate') and type(scale) is int and 0<=scale<=12,'Invalid order or scale')
            unit=Decimal(1).scaleb(-scale)

            def calculate(q,r,when,mode):
                if when=='rate':
                    r=r.quantize(unit,rounding=mode)
                return (q*r).quantize(unit,rounding=mode)

            for i,row in enumerate(rows,1):
                q,r=number(row.get('quantity')),number(row.get('rate'))
                other='rate' if order=='product' else 'product'
                compare(i,number(row.get('expected')),calculate(q,r,order,ROUND_HALF_UP),
                        dict(swapOrder=calculate(q,r,other,ROUND_HALF_UP),truncate=calculate(q,r,order,ROUND_DOWN)))
        else:
            raise ValueError('Unknown sample family')
    return dict(family=family,killed=len(witnesses),total=len(tested),survived=sorted(tested-witnesses.keys()),
                witnesses=witnesses,score=round(100*len(witnesses)/len(tested),2))


def coverage(spec):
    need(isinstance(spec,dict),'Invalid techniqueCoverage')
    kind,samples=spec.get('kind'),spec.get('samples')
    need(isinstance(samples,list) and len(samples)<=10000,'Invalid samples')

    def labels(values):
        need(isinstance(values,list) and values and all(map(nonempty,values)) and
             len(set(values))==len(values),'Expected distinct labels')
        return values

    def table(rows,width):
        need(isinstance(rows,list) and all(isinstance(r,list) and len(r)==width and
             all(map(nonempty,r)) for r in rows),'Invalid table row')
        return set(map(tuple,rows))

    if kind=='boundary':
        bounds=spec.get('bounds')
        need(isinstance(bounds,list) and 0<len(bounds)<=1000,'Missing boundaries')
        step=number(spec.get('step'))
        need(step>0,'Step must be positive')
        with localcontext() as ctx:
            ctx.prec=80
            required={number(b)+offset*step for b in bounds for offset in (-1,0,1)}
        seen=set(map(number,samples))
    elif kind=='partition':
        required=set(labels(spec.get('required')))
        need(all(map(nonempty,samples)), 'Expected labels')
        seen=set(samples)
        need(seen<=required,'Unknown partition')
    elif kind=='transition':
        required=table(spec.get('required'),3)
        seen=table(samples,3)
        need(seen<=required and all(t[2] in ('allow','deny') for t in required)
             and len({t[:2] for t in required})==len(required),'Invalid or contradictory transition')
    elif kind in ('decision_table','pairwise'):
        factors=spec.get('dimensions')
        need(isinstance(factors,list) and 2<=len(factors)<=12 and
             prod(len(labels(f)) for f in factors)<=4096,'Invalid or oversized matrix')
        universe=set(product(*factors))
        excluded=spec.get('exclude',[])
        need(isinstance(excluded,list) and all(isinstance(e,dict) and nonempty(e.get('reason'))
             for e in excluded),'Each exclusion needs a reason')
        omit=table([e.get('row') for e in excluded],len(factors))
        need(omit<=universe,'Exclusion outside domain')
        required=universe-omit
        seen=table(samples,len(factors))
        need(seen<=required,'Impossible sample')
        if kind=='pairwise':
            def pairs(rows):
                return {(i,r[i],j,r[j]) for r in rows for i,j in combinations(range(len(factors)),2)}
            required,seen=pairs(required),pairs(seen)
    else:
        raise ValueError('Unknown coverage technique')
    need(required,'Empty domain')
    def display(x):
        if isinstance(x,Decimal):
            return format(x,'f')
        return list(x) if isinstance(x,tuple) else x
    return dict(kind=kind,required=len(required),covered=len(required & seen),
                missing=[display(x) for x in sorted(required-seen)])


def evaluate(rule):
    result={}
    if 'designedSamples' in rule:
        result['mutation']=mutations(rule['designedSamples'])
    if 'techniqueCoverage' in rule:
        result['coverage']=coverage(rule['techniqueCoverage'])
    if result:
        result['provisional']=rule.get('domainStatus') in ('open','unknown')
    return result


PROBE_KINDS = {'exact_set', 'content', 'readback', 'side_effect', 'boundary', 'identity'}


def probe_errors(probes, expected):
    """A proposed fault must change a typed observation scored by this check."""
    if not isinstance(probes, list) or not probes:
        yield 'INVALID_PROBE', 'Cần ít nhất một phản ví dụ.'
        return
    for item in probes:
        if (not isinstance(item, dict) or set(item) != {'kind', 'field', 'wrong'}
                or not isinstance(item['kind'], str) or item['kind'] not in PROBE_KINDS
                or not isinstance(item['field'], str) or not item['field'].strip()
                or type(item['wrong']) not in (bool, str, int, float)
                or (type(item['wrong']) is float and not isfinite(item['wrong']))):
            yield 'INVALID_PROBE', 'Phản ví dụ cần loại, trường đo và giá trị sai cụ thể.'
            continue
        key, bad = item['field'], item['wrong']
        if key not in expected:
            yield 'UNTESTED_OBSERVATION', f'{key} chưa có trong proof.expected.'
        elif type(bad) is not type(expected[key]):
            yield 'INVALID_PROBE', f'{key} phải cùng kiểu với giá trị đúng.'
        elif expected[key] == bad:
            yield 'INDISTINGUISHABLE_FAULT', f'{key} không phân biệt được mẫu đúng và sai.'
