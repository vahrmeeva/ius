import os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
os.makedirs(os.path.join(HERE,'_build'),exist_ok=True)
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as CL
from params import P
from calc import PHASES

FONT='Arial'
BLUE=Font(name=FONT,size=10,color='0000FF'); BLK=Font(name=FONT,size=10); GRN=Font(name=FONT,size=10,color='008000')
BOLD=Font(name=FONT,size=10,bold=True); H1=Font(name=FONT,size=14,bold=True); HDR=Font(name=FONT,size=10,bold=True,color='FFFFFF')
YEL=PatternFill('solid',fgColor='FFFF00'); HFILL=PatternFill('solid',fgColor='1F3A4D'); GREY=PatternFill('solid',fgColor='E8ECEA'); LB=PatternFill('solid',fgColor='DCE9F7')
MONEY='#,##0;(#,##0);-'; MLN='#,##0.0;(#,##0.0);-'; PCT='0.0%'; HRS='#,##0;(#,##0);-'; WK='0.0'; X2='0.00'
thin=Side(style='thin',color='C5CDC9'); BOX=Border(top=thin,bottom=thin,left=thin,right=thin)
SC=['pess','base','opt']; SCN={'pess':'Пессимистичный','base':'Базовый','opt':'Оптимистичный'}; SCS={'pess':'П','base':'Б','opt':'О'}
PCOL={'pess':'E','base':'F','opt':'G'}
KEY={'real','real_ai','disc','k_gen','k_ver','k_spec','k_rework','maint_ai','contingency','price_in','price_out','local_model','price_mult','cand_run','ai_extra_h'}
GROUPS=[('Финансы и график',['disc','usd_rub','ramp1','ramp2','ramp3']),
 ('Ставки, ₽/ч',[n for n in P if n.startswith('r_')]),
 ('Структура работ и накладные',['mix_dev','mix_devops','mix_qa','oh_analysis','oh_test','oh_docs','oh_pm','contingency','z']),
 ('AI-native разработка (SDD + кодовые агенты)',['k_gen','k_ver','k_spec','k_rework','maint_ai','ai_extra_h','ai_extra_ml','ai_extra_dev','ai_extra_sec']),
 ('Внедрение',['train_people','train_hours','trainer_h','migr_h','hyper_fte','hyper_h']),
 ('CAPEX',[n for n in P if n.startswith('cx_')]+['tsd_n','tsd_price']),
 ('OPEX базового контура',['support_share','sre_fte','fte_hours','opex_host','opex_subs','refresh_tsd','refresh_srv','ops_day']),
 ('Контур ИИ: стоимость',['local_model','gpu_opex','gpu_ml_fte','runs_day','cand_run','tok_fixed','tok_in_c','tok_out_c','cache_share','cache_factor','price_in','price_out','price_mult','q_prop','human_sec','audit_share','audit_min','harness_opex','sec_review','redteam','ml_fte','label_h','migr_models','migr_model_h','n_uc','naive_fixed','naive_step','cells_total','chunk']),
 ('Эффекты при 100% целевых KPI',['real','real_ai','n_pick','g_pick','n_drv','g_drv','n_clerk','g_clerk','turnover','wo_base','wo_red','trucks_day','late_base','late_goal','late_cost','rep_fte','rep_red','lines_day','k5_mm','k5_ai','k5_min','k5_overlap','docs_day','cert_manual','cert_ai']),
 ('Вероятности сценариев',['p_pess','p_base','p_opt'])]
used=[n for _,l in GROUPS for n in l]; missing=[n for n in P if n not in used]; assert not missing,missing

wb=Workbook()
def setw(ws,widths):
    for i,w in enumerate(widths,1): ws.column_dimensions[CL(i)].width=w
def hdr(ws,row,vals,col=1):
    for i,v in enumerate(vals):
        c=ws.cell(row=row,column=col+i,value=v); c.font=HDR; c.fill=HFILL; c.alignment=Alignment(wrap_text=True,vertical='center',horizontal='center'); c.border=BOX
def put(ws,ref,val,fmt=None,font=None,fill=None,bold=False):
    c=ws[ref]; c.value=val
    if font is None:
        font = BLK if (isinstance(val,str) and val.startswith('=') and '!' not in val) else (GRN if (isinstance(val,str) and val.startswith('=') and '!' in val) else BLUE if not isinstance(val,str) else BLK)
    c.font=Font(name=FONT,size=10,bold=bold,color=font.color) if bold else font
    if fmt: c.number_format=fmt
    if fill: c.fill=fill
    c.border=BOX
    return c

# ---------------- Описание ----------------
ws=wb.active; ws.title='Описание'; setw(ws,[3,120])
lines=[('ТЭО проекта ИУС складского комплекса (WMS-RC). Этап 3. Финансовая модель.',H1),
('Назначение: рассчитать TCO, эффект, NPV, срок окупаемости и сроки проекта для четырёх вариантов реализации в трёх сценариях.',BLK),
('',BLK),('Варианты (две независимые оси):',BOLD),
('  S1 «Классика» — разработка вручную по спецификации, ИИ в контуре эксплуатации нет (детерминированный min/max, ручная привязка сертификатов).',BLK),
('  A1B0 — разработка с ИИ (SDD + кодовые агенты), ИИ в контуре эксплуатации нет: выделяет эффект подхода к разработке.',BLK),
('  A0B1 — классическая разработка + ИИ в контуре (агент пополнения, привязка сертификатов): выделяет эффект ИИ-компонентов.',BLK),
('  S2 «AI-native» — разработка с ИИ + ИИ в контуре эксплуатации.',BLK),
('',BLK),('Как пользоваться:',BOLD),
('  1. Все допущения — на листе «Параметры». Синий шрифт = вводимое значение, чёрный = формула, зелёный = ссылка на другой лист, жёлтая заливка = ключевое допущение.',BLK),
('  2. Три столбца сценариев (пессимист / база / оптимист). Для параметров без разброса меняйте только столбец «База», остальные берутся из него формулой.',BLK),
('  3. Листы «Расчёт_П», «Расчёт_Б», «Расчёт_О» считают денежные потоки на 8 лет (год 0 — проект, годы 1–7 — эксплуатация); «Итоги» сводит результаты.',BLK),
('  4. Переключатель «Модель размещена локально» (лист «Параметры», local_model) и множитель цен токенов (price_mult) пересчитывают контур ИИ.',BLK),
('',BLK),('Важные оговорки:',BOLD),
('  • Базовой линии KPI нет (кейс её не даёт). Все эффекты — функция допущений; результат нужно читать вместе с точкой безубыточности (лист «Итоги») и пересчитать после замера базовой линии.',BLK),
('  • Цены в реальных ценах без инфляции; налог на прибыль и НДС не моделируются; терминальная стоимость равна нулю (консервативно).',BLK),
('  • Эффекты не суммируются автоматически с пересечениями: для K5 введена поправка на двойной счёт (k5_overlap).',BLK),
('  • Тарифы моделей ИИ — ориентир по прайс-листу Anthropic от 27.05.2026 (класс Sonnet: 3 / 15 $ за миллион токенов); у других источников вводные цены 2 / 10 $. Уточнить на дату закупки.',BLK)]
for i,(t,f) in enumerate(lines,2):
    c=ws.cell(row=i,column=2,value=t); c.font=f; c.alignment=Alignment(wrap_text=True)

# ---------------- Параметры ----------------
wp=wb.create_sheet('Параметры'); setw(wp,[5,16,52,11,15,15,15,60])
wp['A1']='Параметры модели (₽, реальные цены)'; wp['A1'].font=H1
wp['A2']='Синий = ввод; жёлтая заливка = ключевое допущение. Столбцы E–G: сценарии. Для «одинаковых» параметров E и G берутся из F формулой.'; wp['A2'].font=BLK
hdr(wp,4,['№','Код','Параметр','Ед.','Пессимист','База','Оптимист','Источник / обоснование'])
pr={}; row=5; n=0
for gname,names in GROUPS:
    c=wp.cell(row=row,column=2,value=gname); c.font=BOLD; 
    for col in range(1,9): wp.cell(row=row,column=col).fill=GREY
    row+=1
    for name in names:
        n+=1; pe,pb,po,unit,desc,src=P[name]; pr[name]=row
        wp.cell(row=row,column=1,value=n).font=BLK
        wp.cell(row=row,column=2,value=name).font=BLK
        wp.cell(row=row,column=3,value=desc).font=BLK; wp.cell(row=row,column=4,value=unit).font=BLK
        fmt = PCT if unit in ('доля','доля/год') else ('#,##0.00' if isinstance(pb,float) and abs(pb)<100 else '#,##0')
        if unit=='доля' and name in('wo_base','k5_mm','k5_ai'): fmt='0.00%'
        vary = not (pe==pb==po)
        for col,v in (('E',pe),('F',pb),('G',po)):
            if not vary and col!='F': put(wp,f'{col}{row}',f'=F{row}',fmt,BLK)
            else: put(wp,f'{col}{row}',v,fmt,BLUE, YEL if name in KEY else None)
        wp.cell(row=row,column=8,value=src).font=BLK
        for col in (1,2,3,4,8): wp.cell(row=row,column=col).border=BOX
        row+=1
wp.freeze_panes='E5'
def PRF(name,sc): return f"'Параметры'!${PCOL[sc]}${pr[name]}"

# ---------------- WBS ----------------
wbs=wb.create_sheet('WBS'); setw(wbs,[7,44,9,8,8,8,10,10,12,12,9,12,8])
wbs['A1']='Оценка трудозатрат по перечню задач этапа 1 (specs/001-warehouse-automation/tasks.md, 127 задач), метод PERT'; wbs['A1'].font=H1
wbs['A2']='Ч/задачу: O — оптимистично, M — наиболее вероятно, P — пессимистично. E=(O+4M+P)/6; σ=(P−O)/6. Значения O/M/P — допущения автора.'; wbs['A2'].font=BLK
hdr(wbs,4,['Фаза','Название','Задач','O, ч','M, ч','P, ч','E, ч/задачу','σ, ч/задачу','E фазы, ч','Дисперсия','ИИ-задач','из них ИИ, ч','Поток'])
for i,(pid,name,nt,o,m,p,nai,stream) in enumerate(PHASES):
    r=5+i
    wbs.cell(row=r,column=1,value=pid).font=BLK; wbs.cell(row=r,column=2,value=name).font=BLK
    for col,v in ((3,nt),(4,o),(5,m),(6,p),(11,nai)):
        c=wbs.cell(row=r,column=col,value=v); c.font=BLUE; c.border=BOX
    put(wbs,f'G{r}',f'=(D{r}+4*E{r}+F{r})/6',X2,BLK); put(wbs,f'H{r}',f'=(F{r}-D{r})/6',X2,BLK)
    put(wbs,f'I{r}',f'=C{r}*G{r}',HRS,BLK); put(wbs,f'J{r}',f'=C{r}*H{r}^2',X2,BLK); put(wbs,f'L{r}',f'=K{r}*G{r}',HRS,BLK)
    wbs.cell(row=r,column=13,value=stream).font=BLUE
WL=5+len(PHASES)-1
wbs.cell(row=WL+1,column=2,value='Итого').font=BOLD
put(wbs,f'C{WL+1}',f'=SUM(C5:C{WL})','#,##0',BLK,bold=True); put(wbs,f'I{WL+1}',f'=SUM(I5:I{WL})',HRS,BLK,bold=True)
put(wbs,f'J{WL+1}',f'=SUM(J5:J{WL})',X2,BLK,bold=True); put(wbs,f'K{WL+1}',f'=SUM(K5:K{WL})','#,##0',BLK,bold=True); put(wbs,f'L{WL+1}',f'=SUM(L5:L{WL})',HRS,BLK,bold=True)
RT=WL+1
wbs.cell(row=RT+1,column=2,value='σ всего, ч (корень из суммы дисперсий)').font=BLK; put(wbs,f'I{RT+1}',f'=SQRT(J{RT})',HRS,BLK)
wbs.cell(row=RT+3,column=2,value='Трудозатраты задач по сценариям').font=BOLD
hdr(wbs,RT+4,['','Показатель','Пессим.','База','Оптим.'],col=1)
wbs.cell(row=RT+5,column=2,value='Квантиль z (σ)').font=BLK
wbs.cell(row=RT+6,column=2,value='Трудозатраты всех задач Hz, ч').font=BLK
wbs.cell(row=RT+7,column=2,value='в т.ч. задачи ИИ (AIz), ч').font=BLK
WCOL={'pess':'C','base':'D','opt':'E'}
for sc in SC:
    c=WCOL[sc]
    put(wbs,f'{c}{RT+5}',f'={PRF("z",sc)}',X2,GRN)
    put(wbs,f'{c}{RT+6}',f'=$I${RT}+{c}{RT+5}*$I${RT+1}',HRS,BLK)
    put(wbs,f'{c}{RT+7}',f'=$L${RT}*{c}{RT+6}/$I${RT}',HRS,BLK)
def WHz(sc): return f"'WBS'!${WCOL[sc]}${RT+6}"
def WAI(sc): return f"'WBS'!${WCOL[sc]}${RT+7}"
WIE=f"'WBS'!$I${RT}"

# ---------------- Расчётные листы ----------------
COMBOS=[('S1','S1 Классика: разработка без ИИ, ИИ в контуре нет',0,0),('A1B0','A1B0: разработка с ИИ (SDD + агенты), ИИ в контуре нет',1,0),
        ('A0B1','A0B1: классическая разработка, ИИ в контуре есть',0,1),('S2','S2 AI-native: разработка с ИИ и ИИ в контуре',1,1)]
YC=['D','E','F','G','H','I','J','K']  # годы 0..7
ADDR={}  # (sc,combo,name)->'Лист'!$C$n
def build_calc(sc):
    name=f'Расчёт_{SCS[sc]}'; ws=wb.create_sheet(name); setw(ws,[3,58,16]+[14]*8)
    ws['B1']=f'Расчёт: сценарий «{SCN[sc]}»'; ws['B1'].font=H1
    ws['B2']='Деньги в ₽. Год 0 — разработка, внедрение, CAPEX; годы 1–7 — эксплуатация.'; ws['B2'].font=BLK
    q=lambda n: PRF(n,sc)
    cm={}  # common cells
    r=4
    def common(key,label,formula,fmt=MONEY):
        nonlocal r
        ws.cell(row=r,column=2,value=label).font=BLK
        put(ws,f'C{r}',formula,fmt); cm[key]=f'$C${r}'; r+=1
    ws.cell(row=r,column=2,value='Общие величины сценария').font=BOLD; r+=1
    common('Hz','Трудозатраты всех задач Hz, ч','='+WHz(sc),HRS)
    common('AIz','в т.ч. задачи ИИ, ч','='+WAI(sc),HRS)
    common('cont','Резерв на риски',f'={q("contingency")}',PCT)
    common('blend','Средняя ставка кодовых работ, ₽/ч',f'={q("mix_dev")}*{q("r_dev")}+{q("mix_devops")}*{q("r_devops")}+{q("mix_qa")}*{q("r_qa")}')
    common('ohc','Накладные работы, ₽ на час задач',f'={q("oh_analysis")}*{q("r_analyst")}+{q("oh_test")}*{q("r_qa")}+{q("oh_docs")}*{q("r_analyst")}+{q("oh_pm")}*{q("r_pm")}')
    common('ohs','Накладные работы, доля',f'={q("oh_analysis")}+{q("oh_test")}+{q("oh_docs")}+{q("oh_pm")}',PCT)
    common('kai','Фактор трудозатрат при разработке с ИИ (k)',f'={q("k_gen")}+{q("k_ver")}+{q("k_spec")}+{q("k_rework")}',X2)
    common('xrate','Ставка доп. работ ИИ, ₽/ч',f'={q("ai_extra_ml")}*{q("r_ml")}+{q("ai_extra_dev")}*{q("r_dev")}+{q("ai_extra_sec")}*{q("r_sec")}')
    common('impl','Внедрение: обучение, миграция, пилот, ₽',f'={q("train_people")}*{q("train_hours")}*{q("r_worker")}+{q("trainer_h")}*{q("r_trainer")}+{q("migr_h")}*{q("r_analyst")}+{q("hyper_fte")}*{q("hyper_h")}*{q("r_dev")}')
    common('hwc','CAPEX ядро (серверы, сеть, печать, ПО), ₽','='+'+'.join(q(n) for n in ['cx_app','cx_db','cx_store','cx_mon','cx_net','cx_prn','cx_scan','cx_lic']))
    common('tsd','CAPEX ТСД, ₽',f'={q("tsd_n")}*{q("tsd_price")}')
    common('sre','SRE/DevOps, ₽/год',f'={q("sre_fte")}*{q("fte_hours")}*{q("r_devops")}')
    common('bh','Опорная база сопровождения, ч',f'=({cm["Hz"]}-{cm["AIz"]})*(1+{cm["ohs"]})*(1+{cm["cont"]})',HRS)
    common('effin','Эффективная доля цены входных токенов',f'=(1-{q("cache_share")})+{q("cache_share")}*{q("cache_factor")}',X2)
    common('tin','Входных токенов на запуск',f'={q("tok_fixed")}+{q("cand_run")}*{q("tok_in_c")}',HRS)
    common('tout','Выходных токенов на запуск',f'={q("cand_run")}*{q("tok_out_c")}',HRS)
    common('tokrub','Вызовы модели, ₽/год (по API)',f'={q("runs_day")}*365*({cm["tin"]}*{cm["effin"]}*{q("price_in")}+{cm["tout"]}*{q("price_out")})/1000000*{q("price_mult")}*{q("usd_rub")}')
    common('props','Предложений в сутки',f'={q("runs_day")}*{q("cand_run")}*{q("q_prop")}',HRS)
    common('human','Человеческая валидация, ₽/год',f'={cm["props"]}*365*({q("human_sec")}/3600*{q("r_slotter")}+{q("audit_share")}*{q("audit_min")}/60*{q("r_senior")})')
    common('retr','Переобучение и мониторинг, ₽/год',f'={q("ml_fte")}*{q("fte_hours")}*{q("r_ml")}+{q("label_h")}*{q("r_qa")}+{q("migr_models")}*{q("migr_model_h")}*{q("r_ml")}')
    common('hcore','Harness, ИБ-ревью, red-team, ₽/год',f'={q("harness_opex")}+{q("sec_review")}+{q("redteam")}')
    common('hloc','Локальная модель: GPU и MLOps, ₽/год',f'={q("gpu_opex")}+{q("gpu_ml_fte")}*{q("fte_hours")}*{q("r_ml")}')
    fr=lambda n,g_: f'{q(n)}*{q("fte_hours")}*({q(g_)}/(1+{q(g_)}))*{q("r_worker")}'
    common('b_pick','Эффект K9: наборщики, ₽/год (при 100%)','='+f'{q("n_pick")}*{q("fte_hours")}*({q("g_pick")}/(1+{q("g_pick")}))*{q("r_worker")}')
    common('b_drv','Эффект K4/K5: водители, ₽/год','='+f'{q("n_drv")}*{q("fte_hours")}*({q("g_drv")}/(1+{q("g_drv")}))*{q("r_worker")}')
    common('b_clerk','Эффект K1/K8: приёмка и контроль, ₽/год','='+f'{q("n_clerk")}*{q("fte_hours")}*({q("g_clerk")}/(1+{q("g_clerk")}))*{q("r_worker")}')
    common('b_wo','Эффект K12/K13: списания, ₽/год',f'={q("turnover")}*{q("wo_base")}*{q("wo_red")}')
    common('b_late','Эффект K10: срыв окон отгрузки, ₽/год',f'={q("trucks_day")}*365*({q("late_base")}-{q("late_goal")})*{q("late_cost")}')
    common('b_rep','Эффект FR-30: отчётность, ₽/год',f'={q("rep_fte")}*{q("fte_hours")}*{q("rep_red")}*{q("r_slotter")}')
    common('B1','Эффект базового контура всего (100%), ₽/год','='+'+'.join(cm[k] for k in ['b_pick','b_drv','b_clerk','b_wo','b_late','b_rep']))
    common('bk5','Эффект ИИ: K5 (агент против min/max), ₽/год',f'={q("lines_day")}*365*({q("k5_mm")}-{q("k5_ai")})*{q("k5_min")}/60*{q("r_worker")}*{q("k5_overlap")}')
    common('bcert','Эффект ИИ: привязка сертификатов, ₽/год',f'={q("docs_day")}*365*({q("cert_manual")}-{q("cert_ai")})/60*{q("r_operator")}')
    common('BA','Эффект контура ИИ всего (100%), ₽/год',f'={cm["bk5"]}+{cm["bcert"]}')
    r+=1
    blocks={}
    for key,title,dflag,rflag in COMBOS:
        b={}
        def item(k,label,formula,fmt=MONEY):
            nonlocal r
            ws.cell(row=r,column=2,value=label).font=BLK
            put(ws,f'C{r}',formula,fmt); b[k]=f'$C${r}'; r+=1
        ws.cell(row=r,column=2,value=title).font=Font(name=FONT,size=11,bold=True,color='FFFFFF')
        for col in range(2,12): ws.cell(row=r,column=col).fill=HFILL
        r+=1
        item('d','Разработка с ИИ (0/1)',dflag,'0'); item('r','ИИ в контуре эксплуатации (0/1)',rflag,'0')
        item('H','Трудозатраты задач, ч',f'={cm["Hz"]}-(1-{b["r"]})*{cm["AIz"]}',HRS)
        item('k','Фактор k',f'=IF({b["d"]}=1,{cm["kai"]},1)',X2)
        item('code','Кодовые трудозатраты с учётом резерва, ч',f'={b["H"]}*{b["k"]}*(1+{cm["cont"]})',HRS)
        item('xh','Доп. работы ИИ с учётом резерва, ч',f'={b["r"]}*{q("ai_extra_h")}*(1+{cm["cont"]})',HRS)
        item('dev','Разработка, ₽',f'=({b["H"]}*{b["k"]}*{cm["blend"]}+{b["H"]}*{cm["ohc"]}+{b["r"]}*{q("ai_extra_h")}*{cm["xrate"]})*(1+{cm["cont"]})')
        item('capex','CAPEX, ₽',f'={cm["hwc"]}+{cm["tsd"]}+{b["r"]}*({q("cx_ai_node")}+{q("cx_harness")}+{q("local_model")}*{q("cx_gpu")})')
        item('y0','Затраты года 0, ₽',f'={b["dev"]}+{cm["impl"]}+{b["capex"]}')
        item('sup','Сопровождение, ₽/год',f'={q("support_share")}*{cm["bh"]}*{cm["blend"]}*IF({b["d"]}=1,{q("maint_ai")},1)')
        item('infra','Инфраструктура и резерв замены, ₽/год',f'={q("opex_host")}+{q("opex_subs")}+{q("refresh_tsd")}*{cm["tsd"]}+{q("refresh_srv")}*({q("cx_app")}+{q("cx_db")}+{q("cx_store")}+{q("cx_mon")}+{b["r"]}*({q("cx_ai_node")}+{q("cx_harness")}))')
        item('opb','OPEX базовый, ₽/год',f'={b["sup"]}+{cm["sre"]}+{b["infra"]}')
        item('tok','ИИ: вызовы модели, ₽/год',f'={b["r"]}*(1-{q("local_model")})*{cm["tokrub"]}')
        item('har','ИИ: harness, ИБ, red-team, локальная модель, ₽/год',f'={b["r"]}*({cm["hcore"]}+{q("local_model")}*{cm["hloc"]})')
        item('hum','ИИ: человеческая валидация, ₽/год',f'={b["r"]}*{cm["human"]}')
        item('ret','ИИ: переобучение и мониторинг, ₽/год',f'={b["r"]}*{cm["retr"]}')
        item('aio','ИИ: OPEX всего, ₽/год',f'={b["tok"]}+{b["har"]}+{b["hum"]}+{b["ret"]}')
        item('opx','OPEX всего, ₽/год',f'={b["opb"]}+{b["aio"]}')
        item('BAr','Эффект ИИ (100%), ₽/год',f'={b["r"]}*{cm["BA"]}')
        # годовая таблица
        hr=r; ws.cell(row=hr,column=2,value='Год').font=BOLD
        for t,c in enumerate(YC): 
            cc=ws[f'{c}{hr}']; cc.value=t; cc.font=HDR; cc.fill=HFILL; cc.alignment=Alignment(horizontal='center')
        r+=1
        def yrow(k,label,fn,fmt=MONEY):
            nonlocal r
            ws.cell(row=r,column=2,value=label).font=BLK
            for t,c in enumerate(YC): put(ws,f'{c}{r}',fn(t,c),fmt)
            b[k]=r; r+=1
        yrow('ramp','Доля эффекта (освоение)',lambda t,c: 0 if t==0 else f'={q("ramp1")}' if t==1 else f'={q("ramp2")}' if t==2 else f'={q("ramp3")}',PCT)
        yrow('df','Коэффициент дисконтирования',lambda t,c: f'=1/(1+{q("disc")})^{c}${hr}','0.000')
        yrow('cost','Затраты, ₽',lambda t,c: f'={b["y0"]}' if t==0 else f'={b["opx"]}')
        yrow('tokr','в т.ч. вызовы модели, ₽',lambda t,c: 0 if t==0 else f'={b["tok"]}')
        yrow('bf','Эффект базового контура при 100%, ₽',lambda t,c: f'={c}{b["ramp"]}*{cm["B1"]}')
        yrow('baf','Эффект ИИ при 100%, ₽',lambda t,c: f'={c}{b["ramp"]}*{b["BAr"]}')
        yrow('ben','Эффект с учётом реализации, ₽',lambda t,c: f'={c}{b["bf"]}*{q("real")}+{c}{b["baf"]}*{q("real_ai")}')
        yrow('cf','Чистый денежный поток, ₽',lambda t,c: f'={c}{b["ben"]}-{c}{b["cost"]}')
        yrow('pv','Дисконтированный поток, ₽',lambda t,c: f'={c}{b["cf"]}*{c}{b["df"]}')
        yrow('cpv','Накопленный дисконтированный поток, ₽',lambda t,c: f'={c}{b["pv"]}' if t==0 else f'={YC[t-1]}{r}+{c}{b["pv"]}')
        yrow('ccf','Накопленный поток без дисконтирования, ₽',lambda t,c: f'={c}{b["cf"]}' if t==0 else f'={YC[t-1]}{r}+{c}{b["cf"]}')
        yrow('fd','Флаг: дисконтированная окупаемость',lambda t,c: 0 if t==0 else f'=IF({c}{b["cpv"]}>=0,1,0)','0')
        yrow('fp','Флаг: простая окупаемость',lambda t,c: 0 if t==0 else f'=IF({c}{b["ccf"]}>=0,1,0)','0')
        rg=lambda k,a,z: f'${a}${b[k]}:${z}${b[k]}'
        def met(k,label,formula,fmt=MONEY):
            nonlocal r
            ws.cell(row=r,column=2,value=label).font=BOLD
            put(ws,f'C{r}',formula,fmt,BLK,LB,bold=True); b[k]=f'$C${r}'; r+=1
        met('npv5','NPV за 5 лет, ₽',f'=SUM({rg("pv","D","I")})')
        met('npv7','NPV за 7 лет, ₽',f'=SUM({rg("pv","D","K")})')
        met('tco5','TCO за 5 лет (годы 0–5), ₽',f'=SUM({rg("cost","D","I")})')
        met('tco7','TCO за 7 лет, ₽',f'=SUM({rg("cost","D","K")})')
        met('pvc5','PV затрат (5 лет), ₽',f'=SUMPRODUCT({rg("cost","D","I")},{rg("df","D","I")})')
        met('pvc7','PV затрат (7 лет), ₽',f'=SUMPRODUCT({rg("cost","D","K")},{rg("df","D","K")})')
        met('pvb5','PV эффекта базового контура при 100% (5 лет), ₽',f'=SUMPRODUCT({rg("bf","D","I")},{rg("df","D","I")})')
        met('pvb7','PV эффекта базового контура при 100% (7 лет), ₽',f'=SUMPRODUCT({rg("bf","D","K")},{rg("df","D","K")})')
        met('pva5','PV эффекта ИИ при 100% (5 лет), ₽',f'=SUMPRODUCT({rg("baf","D","I")},{rg("df","D","I")})')
        met('pva7','PV эффекта ИИ при 100% (7 лет), ₽',f'=SUMPRODUCT({rg("baf","D","K")},{rg("df","D","K")})')
        met('pvt5','PV вызовов модели (5 лет), ₽',f'=SUMPRODUCT({rg("tokr","D","I")},{rg("df","D","I")})')
        met('ben5','Эффект за 5 лет, ₽',f'=SUM({rg("ben","D","I")})')
        met('roi5','ROI за 5 лет',f'=({b["ben5"]}-{b["tco5"]})/{b["tco5"]}',PCT)
        met('irr7','IRR за 7 лет',f'=IFERROR(IRR({rg("cf","D","K")}),"нет")',PCT)
        met('dppi','индекс дисконтированной окупаемости',f'=IFERROR(MATCH(1,{rg("fd","D","K")},0),0)','0')
        met('dpp','Срок дисконтированной окупаемости, лет',f'=IF({b["dppi"]}=0,"нет",({b["dppi"]}-2)+(-INDEX({rg("cpv","D","K")},{b["dppi"]}-1))/INDEX({rg("pv","D","K")},{b["dppi"]}))',X2)
        met('ppi','индекс простой окупаемости',f'=IFERROR(MATCH(1,{rg("fp","D","K")},0),0)','0')
        met('pp','Срок простой окупаемости, лет',f'=IF({b["ppi"]}=0,"нет",({b["ppi"]}-2)+(-INDEX({rg("ccf","D","K")},{b["ppi"]}-1))/INDEX({rg("cf","D","K")},{b["ppi"]}))',X2)
        blocks[key]=b; r+=1
        for k,v in b.items():
            ADDR[(sc,key,k)]=(name, v if isinstance(v,str) else v)
    for k,v in cm.items(): ADDR[(sc,'common',k)]=(name,v)
    ws.freeze_panes='C4'
    return ws,blocks
CALC={}
for sc in SC: CALC[sc]=build_calc(sc)
def A(sc,combo,k):
    name,v=ADDR[(sc,combo,k)]
    return f"'{name}'!{v}"
def AY(sc,combo,k,col):  # ячейка годовой строки
    name,v=ADDR[(sc,combo,k)]
    return f"'{name}'!{col}{v}"
import pickle
pickle.dump({'pr':pr,'ADDR':ADDR,'RT':RT},open(os.path.join(HERE,'_build','addr.pkl'),'wb'))
exec(open(os.path.join(HERE,'build_xlsx_part2.py'),encoding='utf-8').read())
