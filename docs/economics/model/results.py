import os, sys, json
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from calc import *
R={}
combos={'S1':(0,0),'A1B0':(1,0),'A0B1':(0,1),'S2':(1,1)}
R['m']={}
for sc in ['pess','base','opt']:
    for k,(d,r) in combos.items():
        m=model(sc,d,r); R['m'][f'{sc}_{k}']=dict(npv5=m['npv']/1e6,npv7=m['npv7']/1e6,dpp=m['dpp'],pp=m['pp'],irr7=m['irr7'],tco5=m['tco5']/1e6,tco7=m['tco7']/1e6,roi5=m['roi'],
            dev=m['dev_cost']/1e6,impl=m['impl']/1e6,capex=m['capex']/1e6,opex=m['opex_base']/1e6,aiopex=[x/1e6 for x in m['ai_opex']],B1=m['B1']/1e6,BA=m['BA']/1e6,
            sup=m['sup']/1e6,sre=m['sre']/1e6,infra=m['infra']/1e6,dev_hours=m['dev_hours'],cf=[x/1e6 for x in m['cf']],cost=[x/1e6 for x in m['cost']],ben=[x/1e6 for x in m['ben']],df=m['df'],
            pvC=m['pvC']/1e6,pvB1=m['pvB1']/1e6,pvBA=m['pvBA']/1e6,tok_usd=m['tok_usd'],props=m['props_day'],hw_core=m['hw_core']/1e6,tsd=m['tsd']/1e6,hw_ai=m['hw_ai']/1e6,b={k:v/1e6 for k,v in m['b'].items()})
R['sched']={}
for sc in ['pess','base','opt']:
    for k,(d,r) in combos.items():
        s=schedule(sc,d,r); R['sched'][f'{sc}_{k}']=dict(dev=s['dev_weeks'],gl=s['golive_weeks'],mo=s['months'],d=s['d'],mid=s['mid'],rev_h=s['rev_h'])
R['roles']={f'{sc}_{k}':roles_hours(sc,d,r) for sc in ['pess','base','opt'] for k,(d,r) in combos.items()}
R['wbs']={sc:{k:v for k,v in wbs(sc).items() if k!='rows'} for sc in ['pess','base','opt']}
R['wbs_rows']=[(r[0],r[1],r[2],r[3],r[4],r[5]) for r in wbs('base')['rows']]
b,rows=tornado(lambda: model('base',0,0)['npv']/1e6); R['tor_core']=dict(base=b,rows=rows)
def tor_ai():
    base=(model('base',0,1)['npv']-model('base',0,0)['npv'])/1e6
    sec=P['sec_review'][1]; red=P['redteam'][1]; hs=P['harness_opex'][1]
    tests=[('Реализация эффекта ИИ (0,25 / 0,85)',{'real_ai':0.25},{'real_ai':0.85}),
           ('Сертификатов в сутки (200 / 800)',{'docs_day':200},{'docs_day':800}),
           ('Доля ML-инженера (0,5 / 0,15 FTE)',{'ml_fte':0.5},{'ml_fte':0.15}),
           ('Время решения по предложению (90 / 20 с)',{'human_sec':90},{'human_sec':20}),
           ('ИБ-ревью и red-team (×1,5 / ×0,5)',{'sec_review':sec*1.5,'redteam':red*1.5},{'sec_review':sec*0.5,'redteam':red*0.5}),
           ('Строк отбора в сутки (30 тыс. / 120 тыс.)',{'lines_day':30000},{'lines_day':120000}),
           ('Доп. работы ИИ (1 500 / 600 ч)',{'ai_extra_h':1500},{'ai_extra_h':600}),
           ('Цены токенов (×3 / ×0,33)',{'price_mult':3},{'price_mult':0.33})]
    out=[]
    for n,lo,hi in tests:
        f=lambda: (model('base',0,1)['npv']-model('base',0,0)['npv'])/1e6
        out.append((n,override(lo,f),override(hi,f)))
    out.sort(key=lambda r:-abs(r[2]-r[1])); return base,out
b,rows=tor_ai(); R['tor_ai']=dict(base=b,rows=rows)
R['tokens']=token_designs('base')
loc=override({'local_model':1},lambda: model('base',0,1)); R['local']=dict(npv5=loc['npv']/1e6,capex=loc['capex']/1e6,aiopex=[x/1e6 for x in loc['ai_opex']])
loc2=override({'local_model':1},lambda: model('base',1,1)); R['local_S2']=loc2['npv']/1e6
# платформа и опция
pr=dict(pess=.25,base=.5,opt=.25)
R['E']={k:sum(pr[s]*R['m'][f'{s}_{k}']['npv5'] for s in pr) for k in combos}
R['E']['S3']=sum(pr[s]*(R['m'][f'{s}_S1']['npv5']+max(0,R['m'][f'{s}_A0B1']['npv5']-R['m'][f'{s}_S1']['npv5'])) for s in pr)
R['E7']={k:sum(pr[s]*R['m'][f'{s}_{k}']['npv7'] for s in pr) for k in combos}
R['be']={sc:dict(real5=R['m'][f'{sc}_S1']['pvC']/R['m'][f'{sc}_S1']['pvB1'],ai5=(R['m'][f'{sc}_A0B1']['pvC']-R['m'][f'{sc}_S1']['pvC'])/R['m'][f'{sc}_A0B1']['pvBA']) for sc in ['pess','base','opt']}
m1=model('base',0,0); m4=model('base',0,1); R['be']['base']['real7']=m1['pvC7']/m1['pvB1_7']; R['be']['base']['ai7']=(m4['pvC7']-m1['pvC7'])/m4['pvBA_7']
F=P['harness_opex'][1]+P['sec_review'][1]+P['redteam'][1]+P['ml_fte'][1]*1920*3200+P['migr_models'][1]*P['migr_model_h'][1]*3200
v=(m4['ai_opex'][0]+m4['ai_opex'][2]+P['label_h'][1]*1700)/2; bb=m4['BA']*P['real_ai'][1]/2
R['plat']=dict(F=F/1e6,v=v/1e6,b=bb/1e6,N=F/(bb-v))
# курс-чувствительность: ставка дисконтирования
R['disc']={d:(override({'disc':d},lambda: model('base',0,0)['npv']/1e6),override({'disc':d},lambda: model('base',1,1)['npv']/1e6)) for d in [0.10,0.12,0.14,0.16,0.18,0.20,0.24]}
json.dump(R,open(os.path.join(HERE,'results.json'),'w'),ensure_ascii=False,indent=1,default=float)
print('ok'); b=R['m']
for k in ['base_S1','base_S2']: print(k,{x:(round(y,2) if isinstance(y,float) else y) for x,y in b[k].items() if x in('npv5','npv7','dpp','pp','irr7','tco5','dev','impl','capex','opex','B1','BA')})
print(R['E'],R['plat'],R['be']['base'])
