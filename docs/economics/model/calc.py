import math
from params import P
SC = {'pess': 0, 'base': 1, 'opt': 2}
PHASES = [  # id, название, число задач, O, M, P (ч/задачу), AI-задач, поток
 ('Ph1','Setup: инфраструктура проекта',8,6,12,24,0,'0'),
 ('Ph2','Foundational: Ledger, IAM, offline-очередь',16,16,32,64,0,'1'),
 ('Ph3','US1: приёмка и оприходование',15,12,24,48,0,'A'),
 ('Ph4','US2: размещение, пополнение, перемещение',15,16,32,64,0,'A'),
 ('Ph5','US3: отбор, контроль, отгрузка',14,12,24,48,0,'A'),
 ('Ph6','US4: ночное планирование, сертификация',21,16,32,64,6,'B'),
 ('Ph7','US5: брак, инвентаризация, отчётность',17,10,20,40,0,'B'),
 ('Ph8','ERP/1С: REST-контракт, интеграция',4,24,48,96,0,'B'),
 ('Ph9','Данные ИИ, метрики, резерв',4,24,40,80,4,'B'),
 ('Ph10','Polish и сквозные требования',13,10,20,40,0,'C'),
]
def pert(o,m,p): return (o+4*m+p)/6
def sd(o,p): return (p-o)/6
def g(n,s): return P[n][SC[s]]

def wbs(s):
    tot=var=ai=0.0; rows=[]
    for pid,name,n,o,m,p,nai,stream in PHASES:
        e=pert(o,m,p); v=sd(o,p)**2
        rows.append((pid,name,n,e*n,nai*e,stream))
        tot+=e*n; var+=n*v; ai+=nai*e
    sdv=math.sqrt(var)
    return dict(rows=rows,E=tot,SD=sdv,AI=ai,Hz=tot+g('z',s)*sdv,AIz=ai*(tot+g('z',s)*sdv)/tot)

def blended_code(s): return g('mix_dev',s)*g('r_dev',s)+g('mix_devops',s)*g('r_devops',s)+g('mix_qa',s)*g('r_qa',s)
def oh_cost(s): return g('oh_analysis',s)*g('r_analyst',s)+g('oh_test',s)*g('r_qa',s)+g('oh_docs',s)*g('r_analyst',s)+g('oh_pm',s)*g('r_pm',s)
def oh_share(s): return g('oh_analysis',s)+g('oh_test',s)+g('oh_docs',s)+g('oh_pm',s)
def k_ai(s): return g('k_gen',s)+g('k_ver',s)+g('k_spec',s)+g('k_rework',s)

def model(s, dev_ai, rt_ai):
    w=wbs(s); cont=1+g('contingency',s)
    H=w['Hz'] if rt_ai else w['Hz']-w['AIz']       # задачи ИИ входят только при runtime-ИИ
    k=k_ai(s) if dev_ai else 1.0
    code_h=H*k
    labor_code=code_h*blended_code(s)
    labor_oh=H*oh_cost(s)                           # накладные считаются от объёма задач без фактора k
    extra_h=g('ai_extra_h',s) if rt_ai else 0
    extra_rate=g('ai_extra_ml',s)*g('r_ml',s)+g('ai_extra_dev',s)*g('r_dev',s)+g('ai_extra_sec',s)*g('r_sec',s)
    labor_extra=extra_h*extra_rate
    dev_cost=(labor_code+labor_oh+labor_extra)*cont
    dev_hours=(code_h+H*oh_share(s)+extra_h)*cont
    impl=(g('train_people',s)*g('train_hours',s)*g('r_worker',s)+g('trainer_h',s)*g('r_trainer',s)
          +g('migr_h',s)*g('r_analyst',s)+g('hyper_fte',s)*g('hyper_h',s)*g('r_dev',s))
    hw_core=sum(g(n,s) for n in ['cx_app','cx_db','cx_store','cx_mon','cx_net','cx_prn','cx_scan','cx_lic'])
    tsd=g('tsd_n',s)*g('tsd_price',s)
    hw_ai=(g('cx_ai_node',s)+g('cx_harness',s)+(g('cx_gpu',s) if g('local_model',s) else 0)) if rt_ai else 0
    capex=hw_core+tsd+hw_ai
    # OPEX
    base_dev_hours_classic=(w['Hz']-w['AIz'])*(1+oh_share(s))*cont  # опорная база сопровождения: классический объём без ИИ
    sup=g('support_share',s)*base_dev_hours_classic*blended_code(s)*(g('maint_ai',s) if dev_ai else 1.0)
    sre=g('sre_fte',s)*g('fte_hours',s)*g('r_devops',s)
    infra=g('opex_host',s)+g('opex_subs',s)+g('refresh_tsd',s)*tsd+g('refresh_srv',s)*(g('cx_app',s)+g('cx_db',s)+g('cx_store',s)+g('cx_mon',s)
           +((g('cx_ai_node',s)+g('cx_harness',s)) if rt_ai else 0))
    opex_base=sup+sre+infra
    # ИИ-opex
    runs_y=g('runs_day',s)*365
    tin=g('tok_fixed',s)+g('cand_run',s)*g('tok_in_c',s); tout=g('cand_run',s)*g('tok_out_c',s)
    eff_in=(1-g('cache_share',s))+g('cache_share',s)*g('cache_factor',s)
    tok_usd=runs_y*(tin*eff_in*g('price_in',s)+tout*g('price_out',s))/1e6*g('price_mult',s)
    tokens=0 if g('local_model',s) else tok_usd*g('usd_rub',s)
    harness=g('harness_opex',s)+g('sec_review',s)+g('redteam',s)+(g('gpu_opex',s)+g('gpu_ml_fte',s)*g('fte_hours',s)*g('r_ml',s) if g('local_model',s) else 0)
    props_day=g('runs_day',s)*g('cand_run',s)*g('q_prop',s)
    human=props_day*365*(g('human_sec',s)/3600*g('r_slotter',s)+g('audit_share',s)*g('audit_min',s)/60*g('r_senior',s))
    retrain=g('ml_fte',s)*g('fte_hours',s)*g('r_ml',s)+g('label_h',s)*g('r_qa',s)+g('migr_models',s)*g('migr_model_h',s)*g('r_ml',s)
    ai_opex=(tokens,harness,human,retrain) if rt_ai else (0,0,0,0)
    # эффекты (при 100% цели)
    def freed(n,gn): return n*g('fte_hours',s)*(gn/(1+gn))*g('r_worker',s)
    b_pick=freed(g('n_pick',s),g('g_pick',s)); b_drv=freed(g('n_drv',s),g('g_drv',s)); b_clerk=freed(g('n_clerk',s),g('g_clerk',s))
    b_wo=g('turnover',s)*g('wo_base',s)*g('wo_red',s)
    b_late=g('trucks_day',s)*365*(g('late_base',s)-g('late_goal',s))*g('late_cost',s)
    b_rep=g('rep_fte',s)*g('fte_hours',s)*g('rep_red',s)*g('r_slotter',s)
    B1=b_pick+b_drv+b_clerk+b_wo+b_late+b_rep
    bk5=g('lines_day',s)*365*(g('k5_mm',s)-g('k5_ai',s))*g('k5_min',s)/60*g('r_worker',s)*g('k5_overlap',s)
    bcert=g('docs_day',s)*365*(g('cert_manual',s)-g('cert_ai',s))/60*g('r_operator',s)
    BA=(bk5+bcert) if rt_ai else 0
    T=8
    ramp=[0,g('ramp1',s),g('ramp2',s)]+[g('ramp3',s)]*(T-3)
    r=g('disc',s)
    cost=[0]*T; ben=[0]*T
    cost[0]=dev_cost+impl+capex
    for t in range(1,T):
        cost[t]=opex_base+sum(ai_opex)
        ben[t]=ramp[t]*(B1*g('real',s)+BA*g('real_ai',s))
    cf=[ben[t]-cost[t] for t in range(T)]
    df=[1/(1+r)**t for t in range(T)]
    npv=sum(cf[t]*df[t] for t in range(6)); npv7=sum(cf[t]*df[t] for t in range(T))
    pvB1=sum(ramp[t]*B1*df[t] for t in range(6)); pvBA=sum(ramp[t]*BA*df[t] for t in range(6))
    pvC=sum(cost[t]*df[t] for t in range(6))
    pvB1_7=sum(ramp[t]*B1*df[t] for t in range(T)); pvBA_7=sum(ramp[t]*BA*df[t] for t in range(T)); pvC7=sum(cost[t]*df[t] for t in range(T))
    cum=0;cumd=0;dpp=None;pp=None
    for t in range(T):
        prev=cumd; cumd+=cf[t]*df[t]
        if dpp is None and cumd>=0 and t>0: dpp=t-1+(-prev)/(cf[t]*df[t])
    cum=0
    for t in range(T):
        prev=cum; cum+=cf[t]
        if pp is None and cum>=0 and t>0: pp=t-1+(-prev)/cf[t]
    irr=None
    lo,hi=-0.9,5.0
    f=lambda x: sum(cf[t]/(1+x)**t for t in range(T))
    if f(lo)*f(hi)<0:
        for _ in range(200):
            mid=(lo+hi)/2
            if f(lo)*f(mid)<=0: hi=mid
            else: lo=mid
        irr=(lo+hi)/2
    return dict(s=s,dev_ai=dev_ai,rt_ai=rt_ai,dev_cost=dev_cost,dev_hours=dev_hours,impl=impl,capex=capex,hw_core=hw_core,tsd=tsd,hw_ai=hw_ai,
        opex_base=opex_base,sup=sup,sre=sre,infra=infra,ai_opex=ai_opex,tok_usd=tok_usd,B1=B1,BA=BA,b=dict(pick=b_pick,drv=b_drv,clerk=b_clerk,wo=b_wo,late=b_late,rep=b_rep,k5=bk5,cert=bcert),
        cost=cost,ben=ben,cf=cf,df=df,npv=npv,npv7=npv7,pvB1=pvB1,pvBA=pvBA,pvC=pvC,pvB1_7=pvB1_7,pvBA_7=pvBA_7,pvC7=pvC7,irr7=irr,tco5=sum(cost[:6]),tco7=sum(cost),ramp=ramp,dpp=dpp,pp=pp,
        tin=tin,tout=tout,props_day=props_day,
        roi=(sum(ben[:6])-sum(cost[:6]))/sum(cost[:6]),roi7=(sum(ben)-sum(cost))/sum(cost))

def naive_tokens(c_cells, chunk, s='base'):
    """Токены на запуск при наивном цикле по ячейкам (формула этапа 2, 08): 3 вызова на ячейку, контекст растёт."""
    calls=3*chunk+1; per_chunk=calls*2000+500*calls*(calls+1)/2
    return math.ceil(c_cells/chunk)*per_chunk


# ---------------- график работ ----------------
FTE_PH = 32.0  # продуктивных часов в неделю на 1 FTE (80% от 40)
STREAM_FTE = {'Ph1':3,'Ph2':4,'A':3,'B':3,'Ph10':4,'UAT':3,'AIX':2}
FIXED_W = {'pilot':4,'rollout':6,'hyper':8,'baseline':4}

def schedule(s, dev_ai, rt_ai):
    w=wbs(s); cont=1+g('contingency',s); k=k_ai(s) if dev_ai else 1.0
    zf=w['Hz']/w['E']
    ph={r[0]:r for r in w['rows']}
    def hrs(pid):
        e=ph[pid][3]*zf
        if not rt_ai: e-=ph[pid][4]*zf
        return e*k*cont
    A=sum(hrs(p) for p in ('Ph3','Ph4','Ph5')); B=sum(hrs(p) for p in ('Ph6','Ph7','Ph8','Ph9'))
    H=w['Hz']-(0 if rt_ai else w['AIz'])
    uat=H*g('oh_test',s)*cont
    aix=(g('ai_extra_h',s)*cont) if rt_ai else 0
    d={'Ph1':hrs('Ph1')/(STREAM_FTE['Ph1']*FTE_PH),'Ph2':hrs('Ph2')/(STREAM_FTE['Ph2']*FTE_PH),
       'A':A/(STREAM_FTE['A']*FTE_PH),'B':B/(STREAM_FTE['B']*FTE_PH),'AIX':aix/(STREAM_FTE['AIX']*FTE_PH) if aix else 0,
       'Ph10':hrs('Ph10')/(STREAM_FTE['Ph10']*FTE_PH),'UAT':uat/(STREAM_FTE['UAT']*FTE_PH)}
    rev_cap=2*FTE_PH  # два ревьюера
    rev_h=(g('k_ver',s)*H*cont) if dev_ai else 0
    d['review_min_weeks']=rev_h/rev_cap
    mid=max(d['A'],d['B'],d['AIX'],d['review_min_weeks'] if dev_ai else 0)
    total_dev=d['Ph1']+d['Ph2']+mid+d['Ph10']+d['UAT']
    golive=total_dev+FIXED_W['pilot']+FIXED_W['rollout']
    return dict(d=d,mid=mid,dev_weeks=total_dev,golive_weeks=golive,months=golive/4.345,rev_h=rev_h,
                critical='B' if d['B']>=d['A'] else 'A', stream=(d['A'],d['B'],d['AIX']))

# ---------------- ресурсы по ролям (ч) ----------------
def roles_hours(s, dev_ai, rt_ai):
    w=wbs(s); cont=1+g('contingency',s); k=k_ai(s) if dev_ai else 1.0
    H=w['Hz']-(0 if rt_ai else w['AIz'])
    code=H*k*cont
    out={'Разработчик':code*g('mix_dev',s),'DevOps/SRE':code*g('mix_devops',s),'QA':code*g('mix_qa',s)+H*g('oh_test',s)*cont,
         'Аналитик/архитектор':H*(g('oh_analysis',s)+g('oh_docs',s))*cont,'Руководитель проекта':H*g('oh_pm',s)*cont}
    if rt_ai:
        e=g('ai_extra_h',s)*cont
        out['ML/AI-инженер']=e*g('ai_extra_ml',s); out['Разработчик']+=e*g('ai_extra_dev',s); out['Специалист по ИБ']=e*g('ai_extra_sec',s)
    out['Внедрение: аналитик, тренеры, команда пилота']=g('migr_h',s)+g('trainer_h',s)+g('hyper_fte',s)*g('hyper_h',s)
    return out

# ---------------- чувствительность ----------------
def override(over, fn):
    saved={k:P[k] for k in over}
    try:
        for k,v in over.items():
            t=P[k]; P[k]=(v,v,v,*t[3:]) if not isinstance(v,tuple) else (*v,*t[3:])
        return fn()
    finally:
        for k,v in saved.items(): P[k]=v

def tornado(metric, s='base'):
    """metric(model_fn)->float. Возвращает [(название, значение_при_низком, при_высоком)] отсортировано по размаху."""
    base=metric()
    tests=[('Реализация целевого эффекта (0,45 / 0,85)',{'real':0.45},{'real':0.85}),
           ('Ставка дисконтирования (20% / 12%)',{'disc':0.20},{'disc':0.12}),
           ('Ставки труда ИТ (+20% / −20%)',{k:P[k][1]*1.2 for k in ['r_dev','r_qa','r_devops','r_analyst','r_pm']},{k:P[k][1]*0.8 for k in ['r_dev','r_qa','r_devops','r_analyst','r_pm']}),
           ('Цена ТСД (+30% / −30%)',{'tsd_price':P['tsd_price'][1]*1.3},{'tsd_price':P['tsd_price'][1]*0.7}),
           ('Ставка склада ₽/ч (−20% / +20%)',{'r_worker':P['r_worker'][1]*0.8},{'r_worker':P['r_worker'][1]*1.2}),
           ('Стоимость сорванной машины (3 000 / 9 000 ₽)',{'late_cost':3000},{'late_cost':9000}),
           ('Доля сопровождения (30% / 12%)',{'support_share':0.30},{'support_share':0.12}),
           ('Оценка трудозатрат (P90 / P10)',{'z':1.28},{'z':-1.28}),
           ('Базовая линия: потери от списаний (0,10% / 0,20%)',{'wo_base':0.0010},{'wo_base':0.0020}),
           ('Выручка-оборот склада (8 / 16 млрд ₽)',{'turnover':8e9},{'turnover':16e9})]
    rows=[]
    for name,lo,hi in tests:
        a=override(lo,metric); b=override(hi,metric); rows.append((name,a,b))
    rows.sort(key=lambda r:-abs(r[2]-r[1]))
    return base,rows

def token_designs(s='base'):
    """Годовая стоимость вызовов модели для трёх вариантов проектирования агента, ₽."""
    runs=g('runs_day',s)*365; eff_in=(1-g('cache_share',s))+g('cache_share',s)*g('cache_factor',s)
    pin,pout=g('price_in',s),g('price_out',s); fx=g('usd_rub',s)
    # D1: наивный цикл по всем 3000 местам отбора, пакетами по 20, без кэша
    d1_in=naive_tokens(3000,20); d1=runs*(d1_in*pin+ (3000*g('tok_out_c',s))*pout)/1e6*fx
    # D2: наивный цикл только по кандидатам (40 ячеек), без кэша
    d2_in=naive_tokens(g('cand_run',s),g('cand_run',s)); d2=runs*(d2_in*pin+g('cand_run',s)*g('tok_out_c',s)*pout)/1e6*fx
    # D3: проектный: один запуск — один контекст, предрасчёт на детерминированной стороне, кэш префикса
    m=model(s,0,1); d3=m['ai_opex'][0]
    return dict(D1=d1,D2=d2,D3=d3,d1_in=d1_in,d2_in=d2_in,d3_in=m['tin'],d3_out=m['tout'])
