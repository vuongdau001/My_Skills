"""Neutral, paired designs. No project paths, product IDs or external data."""
from copy import deepcopy


def samples(entity='Order'):
    base = dict(id='C1', setup='Use record A', action='Read record A', testSurface='INTEGRATION_BLACKBOX',
                checks=[dict(id='X1', obligationId='O1', target='Read '+entity,
                             proof=dict(layers=['API'], expected={'visible':True}))])
    def row(group, index, name, patch=None, case=None, obligation=None, previous=None):
        c = deepcopy(base)
        c.update(case or {})
        c['checks'][0].update(patch or {})
        design = dict(cases=[c], obligations=[dict({'id':'O1','expected':'Record A'}, **(obligation or {}))],
                      questions=[dict(id='Q1', options=[dict(changes=[dict(id='C1')])])])
        label = 'BAD' if index < 5 else 'GOOD' if index < 9 else 'EDGE'
        return group, label, name, design, previous

    for i,(name,reports,layers) in enumerate([
        ('missing audit',['DB'],['API']), ('unknown report',['CSV'],['AUDIT']),
        ('duplicate report',['CONFIG','CONFIG'],['AUDIT']), ('not a list','DB',['AUDIT']),
        ('performance without audit',['PERFORMANCE'],['UI']),
        ('db',['DB'],['AUDIT']), ('config',['CONFIG'],['AUDIT']),
        ('timing',['PERFORMANCE'],['API','AUDIT']), ('multiple',['DB','CONFIG'],['AUDIT']),
        ('empty',[],['UI']), ('no reports',[],['API']), ('file audit',['DB'],['FILE','AUDIT'])]):
        yield row('EVIDENCE_LAYER_MISMATCH',i,name,dict(supportingReports=reports,proof=dict(layers=layers)))
    for i,(name,claims,layers,reports) in enumerate([
        ('storage from screen',['DB'],['UI'],[]), ('response from screen',['API'],['UI'],[]),
        ('rendering from log',['UI'],['AUDIT'],[]), ('unrelated report',['DB'],['AUDIT'],['CONFIG']),
        ('scope not excused by note',['FILE'],['API'],[]),
        ('visible',['UI'],['UI'],[]), ('service',['API'],['API'],[]),
        ('audited storage',['DB'],['AUDIT'],['DB']), ('mixed',['UI','API'],['UI','API'],[]),
        ('open unrelated',['API'],['API'],[]), ('file only',['FILE'],['FILE','UI'],[]),
        ('timing report',['PERFORMANCE'],['AUDIT'],['PERFORMANCE'])]):
        yield row('CLAIM_EXCEEDS_EVIDENCE',i,name,dict(claimLayers=claims,proof=dict(layers=layers),
                  supportingReports=reports),case=dict(boundary={'open':['Separate review']}))
    for i,(name,ob,ref,status) in enumerate([
        ('open formula',{'question':'Q1'},None,'approved'),
        ('contradictory pending',{'question':'Q1','pending':False},None,None),
        ('unlinked approval',{},'Q1','approved'), ('wrong question',{'question':'Q1'},'Q2','open'),
        ('dangling link',{},'Q3','open'), ('open',{'question':'Q1'},'Q1','open'),
        ('independent',{},None,'approved'), ('no decision',{},None,None),
        ('unknown',{'question':'Q1'},'Q1','unknown'), ('pending without rule',{'question':'Q1'},None,None),
        ('not pending',{'pending':False},None,'approved'), ('inherited open',{'question':'Q1'},None,'open')]):
        rule = dict(kind='formula_oracle',mode='absolute')
        if status: rule['domainStatus']=status
        if ref: rule['questionRef']=ref
        yield row('UNRESOLVED_DECISION_ASSUMED',i,name,dict(proof=dict(layers=['API'],rule=rule if status else {})),obligation=ob)
    for i,(name,before,fixture,after) in enumerate([
        ('no reference',None,None,'value'), ('unknown input','bad',None,'value'),
        ('no measured output','initial',None,None), ('unknown output','initial',None,'other'),
        ('ambiguous reference','initial','seed','value'), ('zero','initial',None,'value'),
        ('fixture',None,'seed','value'), ('false','flag',None,'changed'),
        ('quantity','initial',None,'changed'), ('no comparison',None,None,None),
        ('fixed baseline',None,'frozen-A','changed'), ('boolean','flag',None,'value')]):
        patch=dict(proof=dict(layers=['API'],inputs={'initial':0,'flag':False},expected={'value':0,'changed':False}))
        if i!=9:
            patch['comparison']={k:v for k,v in [('beforeInput',before),('fixtureRef',fixture),('afterOutput',after)] if v}
        yield row('MISSING_PRE_STATE',i,name,patch)
    for i,name in enumerate(['lost report','changed expected','new report','changed setup','lost layer',
                             'stable','evidence tightened','words only','extra layer','split','behavior change','reopened']):
        old=deepcopy(base)
        old['checks'][0].update(supportingReports=['DB'])
        old['checks'][0]['proof']['layers'].append('AUDIT')
        new=deepcopy(old)
        x=new['checks'][0]
        migration=dict(kind='W',fromChecks={'X1':['X1']})
        if i==0: x['supportingReports']=[]; migration['kind']='E'
        if i==1: x['proof']['expected']['visible']=False
        if i in (2,6): x['supportingReports'].append('CONFIG')
        if i==3: new['setup']='Record B and C'
        if i==4: x['proof']['layers'].remove('API')
        if i==7: new['title']='Read a record'
        if i==8: x['proof']['layers'].append('UI')
        if i==9:
            new['checks'].append(dict(deepcopy(x),id='X2'))
            migration['fromChecks']['X2']=['X1']
        if i==10: x['proof']['expected']['visible']=False
        if i==11:
            old['checks'][0]['proof']['rule']=dict(kind='formula_oracle',domainStatus='approved')
            x['proof']['rule']=dict(kind='formula_oracle',domainStatus='open',questionRef='Q1')
        if i in (6,8,9,11): migration['kind']='E'
        if i==10: migration['kind']='S'
        new['migration']=migration
        yield row('INVALID_RESULT_REUSE',i,name,case=new,previous=old)
