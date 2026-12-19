# ---------- График ----------
wg=wb.create_sheet('График'); setw(wg,[4,56]+[14]*6+[3,40])
wg['B1']='Календарный план: недели, S1 «Классика» и S2 «AI-native»'; wg['B1'].font=H1
wg['B2']='Длительность = трудозатраты потока / (FTE × продуктивные часы в неделю). Потоки A и B идут параллельно после фазы Foundational.'; wg['B2'].font=BLK
gp={}
for i,(k,label,v,fmt) in enumerate([('f1','FTE: Setup',3,'0'),('f2','FTE: Foundational',4,'0'),('fA','FTE: поток A (US1–US3)',3,'0'),('fB','FTE: поток B (US4, US5, ERP, данные ИИ)',3,'0'),
        ('f10','FTE: Polish',4,'0'),('fU','FTE: системное тестирование и UAT',3,'0'),('fX','FTE: поток доп. работ ИИ (harness, MCP, оценки)',2,'0'),
        ('ph','Продуктивных часов в неделю на 1 FTE',32,'0'),('pil','Пилот, недель',4,'0'),('rol','Раскатка по трём сменам, недель',6,'0'),
        ('hyp','Сопровождение запуска (после go-live), недель',8,'0'),('rev','Ревьюеров ИИ-кода (human-gate), чел.',2,'0'),('wpm','Недель в месяце',4.345,'0.000')]):
    r=4+i; wg.cell(row=r,column=2,value=label).font=BLK; put(wg,f'C{r}',v,fmt,BLUE); gp[k]=f'$C${r}'
base0=4+13+1
hdr(wg,base0,['','Показатель']+[f'{SCN[sc]}\n{c}' for sc in SC for c in ('S1','S2')],col=1)
wg.row_dimensions[base0].height=32
GC=[('pess','S1'),('pess','S2'),('base','S1'),('base','S2'),('opt','S1'),('opt','S2')]
rows=['zf','k','cont','h1','h2','hA','hB','h10','hU','hX','w1','w2','wA','wB','wX','wR','mid','w10','wU','dev','gl','mo']
labels={'zf':'Коэффициент оценки Hz/E','k':'Фактор k','cont':'Множитель резерва (1 + резерв)','h1':'Часы Setup','h2':'Часы Foundational','hA':'Часы потока A','hB':'Часы потока B','h10':'Часы Polish','hU':'Часы тестирования и UAT','hX':'Часы доп. работ ИИ',
        'w1':'Недель: Setup','w2':'Недель: Foundational','wA':'Недель: поток A','wB':'Недель: поток B','wX':'Недель: доп. работы ИИ','wR':'Недель: ограничение по ревью','mid':'Критический параллельный участок, недель','w10':'Недель: Polish','wU':'Недель: тестирование и UAT',
        'dev':'Разработка до пилота, недель','gl':'До go-live (с пилотом и раскаткой), недель','mo':'До go-live, месяцев'}
G={}
for i,rk in enumerate(rows): 
    G[rk]=base0+1+i; wg.cell(row=G[rk],column=2,value=labels[rk]).font=BLK
phE=lambda pid,col: f"'WBS'!${col}${5+[p[0] for p in PHASES].index(pid)}"
for j,(sc,cmb) in enumerate(GC):
    c=CL(3+j)
    def ph(pid): return f"({phE(pid,'I')}-(1-{A(sc,cmb,'r')})*{phE(pid,'L')})*{c}{G['zf']}*{c}{G['k']}*{c}{G['cont']}"
    put(wg,f'{c}{G["zf"]}',f"={WHz(sc)}/{WIE}",'0.000'); put(wg,f'{c}{G["k"]}',f"={A(sc,cmb,'k')}",X2); put(wg,f'{c}{G["cont"]}',f"=1+{A(sc,'common','cont')}",'0.00')
    put(wg,f'{c}{G["h1"]}','='+ph('Ph1'),HRS); put(wg,f'{c}{G["h2"]}','='+ph('Ph2'),HRS)
    put(wg,f'{c}{G["hA"]}','='+'+'.join(ph(p) for p in ('Ph3','Ph4','Ph5')),HRS)
    put(wg,f'{c}{G["hB"]}','='+'+'.join(ph(p) for p in ('Ph6','Ph7','Ph8','Ph9')),HRS)
    put(wg,f'{c}{G["h10"]}','='+ph('Ph10'),HRS)
    put(wg,f'{c}{G["hU"]}',f"={A(sc,cmb,'H')}*{PRF('oh_test',sc)}*{c}{G['cont']}",HRS)
    put(wg,f'{c}{G["hX"]}',f"={A(sc,cmb,'xh')}",HRS)
    put(wg,f'{c}{G["w1"]}',f"={c}{G['h1']}/({gp['f1']}*{gp['ph']})",WK); put(wg,f'{c}{G["w2"]}',f"={c}{G['h2']}/({gp['f2']}*{gp['ph']})",WK)
    put(wg,f'{c}{G["wA"]}',f"={c}{G['hA']}/({gp['fA']}*{gp['ph']})",WK); put(wg,f'{c}{G["wB"]}',f"={c}{G['hB']}/({gp['fB']}*{gp['ph']})",WK)
    put(wg,f'{c}{G["wX"]}',f"={c}{G['hX']}/({gp['fX']}*{gp['ph']})",WK)
    put(wg,f'{c}{G["wR"]}',f"={A(sc,cmb,'d')}*{PRF('k_ver',sc)}*{A(sc,cmb,'H')}*{c}{G['cont']}/({gp['rev']}*{gp['ph']})",WK)
    put(wg,f'{c}{G["mid"]}',f"=MAX({c}{G['wA']},{c}{G['wB']},{c}{G['wX']},{c}{G['wR']})",WK)
    put(wg,f'{c}{G["w10"]}',f"={c}{G['h10']}/({gp['f10']}*{gp['ph']})",WK); put(wg,f'{c}{G["wU"]}',f"={c}{G['hU']}/({gp['fU']}*{gp['ph']})",WK)
    put(wg,f'{c}{G["dev"]}',f"={c}{G['w1']}+{c}{G['w2']}+{c}{G['mid']}+{c}{G['w10']}+{c}{G['wU']}",WK)
    put(wg,f'{c}{G["gl"]}',f"={c}{G['dev']}+{gp['pil']}+{gp['rol']}",WK); put(wg,f'{c}{G["mo"]}',f"={c}{G['gl']}/{gp['wpm']}",WK)
for rk in ('mid','dev','gl','mo'):
    for j in range(6): wg[f'{CL(3+j)}{G[rk]}'].fill=LB
wg.freeze_panes=f'C{base0+1}'

# ---------- Ресурсы ----------
wr=wb.create_sheet('Ресурсы'); setw(wr,[4,50]+[13]*6)
wr['B1']='Трудозатраты по ролям, часы (S1 «Классика» и S2 «AI-native»)'; wr['B1'].font=H1
hdr(wr,3,['','Роль']+[f'{SCN[sc]}\n{c}' for c in ('S1','S2') for sc in SC],col=1); wr.row_dimensions[3].height=32
RC=[(sc,'S1') for sc in SC]+[(sc,'S2') for sc in SC]
roles=['Разработчик','DevOps/SRE','QA','Аналитик/архитектор','Руководитель проекта','ML/AI-инженер','Специалист по ИБ','Внедрение: аналитик, тренеры, команда пилота']
RR={}
for i,rn in enumerate(roles): RR[rn]=4+i; wr.cell(row=4+i,column=2,value=rn).font=BLK
for j,(sc,cmb) in enumerate(RC):
    c=CL(3+j); q=lambda n: PRF(n,sc)
    cont='(1+'+A(sc,'common','cont')+')'; H=A(sc,cmb,'H'); code=A(sc,cmb,'code'); xh=A(sc,cmb,'xh')
    f={'Разработчик':f"={code}*{q('mix_dev')}+{xh}*{q('ai_extra_dev')}",'DevOps/SRE':f"={code}*{q('mix_devops')}",
       'QA':f"={code}*{q('mix_qa')}+{H}*{q('oh_test')}*{cont}",'Аналитик/архитектор':f"={H}*({q('oh_analysis')}+{q('oh_docs')})*{cont}",
       'Руководитель проекта':f"={H}*{q('oh_pm')}*{cont}",'ML/AI-инженер':f"={xh}*{q('ai_extra_ml')}",'Специалист по ИБ':f"={xh}*{q('ai_extra_sec')}",
       'Внедрение: аналитик, тренеры, команда пилота':f"={q('migr_h')}+{q('trainer_h')}+{q('hyper_fte')}*{q('hyper_h')}"}
    for rn in roles: put(wr,f'{c}{RR[rn]}',f[rn],HRS)
    put(wr,f'{c}{4+len(roles)}',f'=SUM({c}4:{c}{3+len(roles)})',HRS,BLK,bold=True)
    put(wr,f'{c}{5+len(roles)}',f"={c}{4+len(roles)}/{PRF('fte_hours',sc)}",X2)
wr.cell(row=4+len(roles),column=2,value='Итого, чел.-часов').font=BOLD; wr.cell(row=5+len(roles),column=2,value='Итого, чел.-лет (FTE-лет)').font=BOLD
RTOT=4+len(roles)

# ---------- ИИ-токены ----------
wt=wb.create_sheet('ИИ-токены'); setw(wt,[4,64,18,18,18])
wt['B1']='Стоимость вызовов модели: три способа спроектировать агента (базовый сценарий)'; wt['B1'].font=H1
wt['B2']='Формула наивного цикла — из этапа 2 (08, раздел 8.4.1): на каждый вызов контекст растёт, модель получает его целиком.'; wt['B2'].font=BLK
q=lambda n: PRF(n,'base')
hdr(wt,4,['','Показатель','D1: цикл по всем ячейкам','D2: цикл по кандидатам','D3: проектный (предрасчёт, кэш)'],col=1)
tr=lambda r_: r_
labs=['Ячеек в обработке за запуск','Пакетов','Вызовов в пакете','Входных токенов на пакет','Входных токенов на запуск','Выходных токенов на запуск','Стоимость, ₽/год']
for i,l in enumerate(labs): wt.cell(row=5+i,column=2,value=l).font=BLK
put(wt,'C5',f"={q('cells_total')}",HRS); put(wt,'D5',f"={q('cand_run')}",HRS); put(wt,'E5',f"={q('cand_run')}",HRS)
put(wt,'C6',f"=ROUNDUP(C5/{q('chunk')},0)",HRS); put(wt,'D6',1,HRS); put(wt,'E6',1,HRS)
put(wt,'C7',f"=3*{q('chunk')}+1",HRS); put(wt,'D7',f"=3*D5+1",HRS); put(wt,'E7',1,HRS)
put(wt,'C8',f"=C7*{q('naive_fixed')}+{q('naive_step')}*C7*(C7+1)/2",HRS); put(wt,'D8',f"=D7*{q('naive_fixed')}+{q('naive_step')}*D7*(D7+1)/2",HRS)
put(wt,'E8',f"={A('base','common','tin')}",HRS)
put(wt,'C9','=C6*C8',HRS); put(wt,'D9','=D6*D8',HRS); put(wt,'E9','=E6*E8',HRS)
put(wt,'C10',f"=C5*{q('tok_out_c')}",HRS); put(wt,'D10',f"=D5*{q('tok_out_c')}",HRS); put(wt,'E10',f"={A('base','common','tout')}",HRS)
put(wt,'C11',f"={q('runs_day')}*365*(C9*{q('price_in')}+C10*{q('price_out')})/1000000*{q('usd_rub')}",MONEY,BLK,LB)
put(wt,'D11',f"={q('runs_day')}*365*(D9*{q('price_in')}+D10*{q('price_out')})/1000000*{q('usd_rub')}",MONEY,BLK,LB)
put(wt,'E11',f"={A('base','common','tokrub')}",MONEY,GRN,LB)
wt['B13']='Вывод: способ проектирования агента меняет стоимость вызовов модели на два–три порядка; цена токена — второстепенный фактор.'; wt['B13'].font=BLK

# ---------- Эксплуатация ----------
we=wb.create_sheet('Эксплуатация'); setw(we,[4,66,18,18])
we['B1']='Стоимость операции и стоимость решения ИИ (базовый сценарий, установившийся режим)'; we['B1'].font=H1
hdr(we,3,['','Показатель','S1 «Классика»','S2 «AI-native»'],col=1)
q=lambda n: PRF(n,'base')
er=[('Учётных операций в год',f"={q('ops_day')}*365",f"={q('ops_day')}*365",HRS),
    ('OPEX в год, ₽',f"={A('base','S1','opx')}",f"={A('base','S2','opx')}",MONEY),
    ('Стоимость одной учётной операции, ₽',"=C5/C4","=D5/D4",'0.000'),
    ('Предложений ИИ в год','=0',f"={A('base','common','props')}*365",HRS),
    ('OPEX контура ИИ в год, ₽','=0',f"={A('base','S2','aio')}",MONEY),
    ('Стоимость одного предложения ИИ (всё: токены, harness, люди, мониторинг), ₽','=0',"=IF(D7=0,0,D8/D7)",MONEY),
    ('  из них вызовы модели, ₽ на предложение','=0',f"=IF(D7=0,0,{A('base','S2','tok')}/D7)",'0.00'),
    ('  из них человеческая валидация, ₽ на предложение','=0',f"=IF(D7=0,0,{A('base','S2','hum')}/D7)",'0.00'),
    ('Эффект контура ИИ в год при реализации, ₽','=0',f"={A('base','S2','BAr')}*{q('real_ai')}",MONEY),
    ('Эффект на одно предложение, ₽','=0',"=IF(D7=0,0,D12/D7)",MONEY),
    ('Чистый эффект контура ИИ в год, ₽','=0',"=D12-D8",MONEY)]
for i,(l,f1,f2,fmt) in enumerate(er):
    r=4+i; we.cell(row=r,column=2,value=l).font=BLK; put(we,f'C{r}',f1,fmt); put(we,f'D{r}',f2,fmt)

# ---------- Итоги ----------
wi=wb.create_sheet('Итоги'); setw(wi,[4,74,16,14,14,14,14,14,14])
wi['B1']='Итоги ТЭО: показатели эффективности по сценариям (млн ₽, если не указано иное)'; wi['B1'].font=H1
hdr(wi,3,['','Сценарий / вариант','NPV 5 лет','NPV 7 лет','Окупаемость дисконтир., лет','Окупаемость простая, лет','IRR 7 лет','TCO 5 лет','ROI 5 лет'],col=1); wi.row_dimensions[3].height=44
IR={}
r=4
for sc in SC:
    wi.cell(row=r,column=2,value=f'Сценарий: {SCN[sc]}').font=BOLD
    for cc in range(1,10): wi.cell(row=r,column=cc).fill=GREY
    r+=1
    for key,title,_,_ in COMBOS:
        IR[(sc,key)]=r; wi.cell(row=r,column=2,value=title.split(':')[0]+' — '+title.split(':')[1].strip() if ':' in title else title).font=BLK
        put(wi,f'C{r}',f"={A(sc,key,'npv5')}/1000000",MLN,GRN); put(wi,f'D{r}',f"={A(sc,key,'npv7')}/1000000",MLN,GRN)
        put(wi,f'E{r}',f"={A(sc,key,'dpp')}",X2,GRN); put(wi,f'F{r}',f"={A(sc,key,'pp')}",X2,GRN); put(wi,f'G{r}',f"={A(sc,key,'irr7')}",PCT,GRN)
        put(wi,f'H{r}',f"={A(sc,key,'tco5')}/1000000",MLN,GRN); put(wi,f'I{r}',f"={A(sc,key,'roi5')}",PCT,GRN)
        r+=1
r+=1
wi.cell(row=r,column=2,value='Ожидаемое значение NPV по вероятностям сценариев, млн ₽').font=BOLD
for _c,_t in (('C','NPV 5 лет'),('D','NPV 7 лет')):
    wi[f'{_c}{r}']=_t; wi[f'{_c}{r}'].font=HDR; wi[f'{_c}{r}'].fill=HFILL; wi[f'{_c}{r}'].alignment=Alignment(horizontal='center')
r+=1
pp={'pess':PRF('p_pess','base'),'base':PRF('p_base','base'),'opt':PRF('p_opt','base')}
ER={}
for key,title,_,_ in COMBOS:
    ER[key]=r; wi.cell(row=r,column=2,value=key).font=BLK
    put(wi,f'C{r}','='+'+'.join(f'{pp[sc]}*C{IR[(sc,key)]}' for sc in SC),MLN); put(wi,f'D{r}','='+'+'.join(f'{pp[sc]}*D{IR[(sc,key)]}' for sc in SC),MLN); r+=1
wi.cell(row=r,column=2,value='S3 = S1 + ИИ как опция: добавляем ИИ только если его приращение NPV положительно').font=BLK
ER['S3']=r
put(wi,f'C{r}','='+'+'.join(f'{pp[sc]}*(C{IR[(sc,"S1")]}+MAX(0,C{IR[(sc,"A0B1")]}-C{IR[(sc,"S1")]}))' for sc in SC),MLN,BLK,LB)
put(wi,f'D{r}','='+'+'.join(f'{pp[sc]}*(D{IR[(sc,"S1")]}+MAX(0,D{IR[(sc,"A0B1")]}-D{IR[(sc,"S1")]}))' for sc in SC),MLN,BLK,LB); r+=2
wi.cell(row=r,column=2,value='Вклад факторов (NPV 5 лет, база), млн ₽').font=BOLD; r+=1
CR={}
for lab,f in [('Подход к разработке с ИИ (A1B0 − S1)',f'=C{IR[("base","A1B0")]}-C{IR[("base","S1")]}'),('ИИ в контуре эксплуатации (A0B1 − S1)',f'=C{IR[("base","A0B1")]}-C{IR[("base","S1")]}'),('Совместно (S2 − S1)',f'=C{IR[("base","S2")]}-C{IR[("base","S1")]}')]:
    CR[lab]=r; wi.cell(row=r,column=2,value=lab).font=BLK; put(wi,f'C{r}',f,MLN); r+=1
r+=1
wi.cell(row=r,column=2,value='Точки безубыточности (NPV = 0)').font=BOLD; r+=1
hdr(wi,r,['','Показатель','Пессим.','База','Оптим.'],col=1); r+=1
BE={}
def berow(key,label,fn,fmt):
    global r
    BE[key]=r; wi.cell(row=r,column=2,value=label).font=BLK
    for j,sc in enumerate(SC): put(wi,f'{CL(3+j)}{r}',fn(sc),fmt)
    r+=1
berow('real5','Доля целевого эффекта, при которой NPV 5 лет базового контура = 0',lambda sc: f"={A(sc,'S1','pvc5')}/{A(sc,'S1','pvb5')}",PCT)
berow('real7','то же для 7 лет',lambda sc: f"={A(sc,'S1','pvc7')}/{A(sc,'S1','pvb7')}",PCT)
berow('ai5','Доля целевого эффекта контура ИИ, при которой его приращение NPV 5 лет = 0',lambda sc: f"=({A(sc,'A0B1','pvc5')}-{A(sc,'S1','pvc5')})/{A(sc,'A0B1','pva5')}",PCT)
berow('ai7','то же для 7 лет',lambda sc: f"=({A(sc,'A0B1','pvc7')}-{A(sc,'S1','pvc7')})/{A(sc,'A0B1','pva7')}",PCT)
r+=1
wi.cell(row=r,column=2,value='Платформа ИИ: сколько сценариев ИИ должно делить постоянные расходы (база)').font=BOLD; r+=1
q=lambda n: PRF(n,'base')
PL={}
for key,lab,f,fmt in [('F','Постоянные расходы платформы ИИ в год, ₽',f"={q('harness_opex')}+{q('sec_review')}+{q('redteam')}+{q('ml_fte')}*{q('fte_hours')}*{q('r_ml')}+{q('migr_models')}*{q('migr_model_h')}*{q('r_ml')}",MONEY),
    ('v','Переменные расходы на один сценарий ИИ в год, ₽',f"=({A('base','A0B1','tok')}+{A('base','A0B1','hum')}+{q('label_h')}*{q('r_qa')})/{q('n_uc')}",MONEY),
    ('b','Эффект одного сценария ИИ в год при реализации, ₽',f"={A('base','A0B1','BAr')}*{q('real_ai')}/{q('n_uc')}",MONEY)]:
    PL[key]=r; wi.cell(row=r,column=2,value=lab).font=BLK; put(wi,f'C{r}',f,fmt); r+=1
PL['N']=r; wi.cell(row=r,column=2,value='Число сценариев ИИ для безубыточной эксплуатации').font=BOLD
put(wi,f'C{r}',f'=IF(C{PL["b"]}>C{PL["v"]},C{PL["F"]}/(C{PL["b"]}-C{PL["v"]}),"нет")','0.0',BLK,LB,bold=True)
wi.freeze_panes='C4'

# ---------- Чувствительность ----------
wsn=wb.create_sheet('Чувствительность'); setw(wsn,[4,50,15,15,15,15,15,15,15])
wsn['B1']='Чувствительность (база), млн ₽'; wsn['B1'].font=H1
wsn['B3']='NPV 5 лет при разных ставках дисконтирования'; wsn['B3'].font=BOLD
hdr(wsn,4,['','Ставка']+['S1','S2'],col=1)
rates=[0.10,0.12,0.14,0.16,0.18,0.20,0.24]
for i,rt_ in enumerate(rates):
    r_=5+i; put(wsn,f'B{r_}',rt_,PCT,BLUE)
    for j,cmb in enumerate(('S1','S2')):
        put(wsn,f'{CL(3+j)}{r_}',f"=({AY('base',cmb,'cf','D')}+NPV($B{r_},{AY('base',cmb,'cf','E')}:{AY('base',cmb,'cf','I').split('!')[1]}))/1000000",MLN)
r0=5+len(rates)+1
wsn[f'B{r0}']='NPV 5 лет базового контура (S1) при разной доле реализации целевых KPI'; wsn[f'B{r0}'].font=BOLD
hdr(wsn,r0+1,['','Доля реализации','NPV S1'],col=1)
reals=[0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]
for i,v in enumerate(reals):
    r_=r0+2+i; put(wsn,f'B{r_}',v,PCT,BLUE); put(wsn,f'C{r_}',f"=($B{r_}*{A('base','S1','pvb5')}-{A('base','S1','pvc5')})/1000000",MLN)
r1=r0+2+len(reals)+1
wsn[f'B{r1}']='Приращение NPV 5 лет от контура ИИ (A0B1 − S1) при разной доле реализации эффекта ИИ'; wsn[f'B{r1}'].font=BOLD
hdr(wsn,r1+1,['','Доля реализации ИИ','Приращение NPV'],col=1)
for i,v in enumerate([0.25,0.5,0.75,1.0,1.25,1.5]):
    r_=r1+2+i; put(wsn,f'B{r_}',v,PCT,BLUE); put(wsn,f'C{r_}',f"=($B{r_}*{A('base','A0B1','pva5')}-({A('base','A0B1','pvc5')}-{A('base','S1','pvc5')}))/1000000",MLN)
r2=r1+2+6+1
wsn[f'B{r2}']='NPV 5 лет S2 при разном множителе цен токенов (1 = прайс-лист)'; wsn[f'B{r2}'].font=BOLD
hdr(wsn,r2+1,['','Множитель цен','NPV S2'],col=1)
for i,v in enumerate([0.33,1,3,10,30,100]):
    r_=r2+2+i; put(wsn,f'B{r_}',v,'0.00',BLUE); put(wsn,f'C{r_}',f"=({A('base','S2','npv5')}-($B{r_}/{PRF('price_mult','base')}-1)*{A('base','S2','pvt5')})/1000000",MLN)
wb.move_sheet('Итоги',offset=-(wb.sheetnames.index('Итоги')-1))
wb.save(os.path.join(HERE,'_build','teo-model.xlsx'))
pickle.dump({'IR':IR,'ER':ER,'CR':CR,'BE':BE,'PL':PL,'G':G,'RR':RR,'RTOT':RTOT},open(os.path.join(HERE,'_build','addr2.pkl'),'wb'))
print('saved', wb.sheetnames)
