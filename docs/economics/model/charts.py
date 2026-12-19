import json, os, matplotlib
HERE=os.path.dirname(os.path.abspath(__file__))
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#13222b','axes.labelcolor':'#13222b','xtick.color':'#13222b','ytick.color':'#13222b'})
R=json.load(open(os.path.join(HERE,'results.json'))); M=R['m']; OUT=os.path.join(HERE,'..','charts')+os.sep
INK='#13222b'; BL='#1f5fbf'; GR='#1b7f4b'; RD='#b3261e'; AM='#9a6a10'; PU='#6b4fa0'; MU='#8a9a92'
def save(fig,name): fig.tight_layout(); fig.savefig(OUT+name,dpi=150); plt.close(fig)

# 1. накопленный дисконтированный поток
fig,ax=plt.subplots(figsize=(8,4.4))
for k,lab,c,ls in [('S1','S1 Классика',INK,'-'),('A0B1','A0B1 Классика + ИИ в контуре',AM,'--'),('S2','S2 AI-native',RD,'-')]:
    m=M[f'base_{k}']; cum=0; ys=[]
    for t in range(8): cum+=m['cf'][t]*m['df'][t]; ys.append(cum)
    ax.plot(range(8),ys,ls,color=c,lw=2,marker='o',ms=4,label=lab)
ax.axhline(0,color=MU,lw=1); ax.set_xlabel('Год (0 — разработка и внедрение)'); ax.set_ylabel('Накопленный дисконтированный поток, млн ₽')
ax.set_title('Окупаемость: базовый сценарий, ставка 16%',loc='left',fontweight='bold'); ax.legend(frameon=False,loc='lower right'); ax.grid(axis='y',color='#e4e8e6')
save(fig,'01-cumulative-npv.png')

# 2. структура TCO за 5 лет
fig,ax=plt.subplots(figsize=(8.6,3.8))
def parts(k):
    m=M[f'base_{k}']; ai=m['aiopex']
    return [('Разработка',m['dev'],INK),('Внедрение',m['impl'],MU),('CAPEX (оборудование)',m['capex'],BL),('OPEX базовый (5 лет)',m['opex']*5,'#6f8fb8'),
            ('ИИ: вызовы моделей',ai[0]*5,PU),('ИИ: harness, ИБ, red-team',ai[1]*5,RD),('ИИ: человеческая валидация',ai[2]*5,AM),('ИИ: переобучение и мониторинг',ai[3]*5,GR)]
labels=['S1 Классика','S2 AI-native']
done=set()
for i,k in enumerate(['S1','S2']):
    left=0
    for name,v,c in parts(k):
        ax.barh(i,v,left=left,color=c,label=name if name not in done else None,height=0.55); done.add(name)
        if v>3: ax.text(left+v/2,i,f'{v:.1f}',ha='center',va='center',color='white',fontsize=9)
        left+=v
    ax.text(left+1,i,f'{left:.1f}',va='center',fontweight='bold')
ax.set_yticks([0,1]); ax.set_yticklabels(labels); ax.invert_yaxis(); ax.set_xlabel('млн ₽ (годы 0–5, без дисконтирования)')
ax.set_title('TCO за 5 лет: что добавляет контур ИИ',loc='left',fontweight='bold'); ax.legend(frameon=False,fontsize=8,ncol=2,loc='upper center',bbox_to_anchor=(0.5,-0.22))
ax.set_xlim(0,150); save(fig,'02-tco-structure.png')

# 3. торнадо
fig,axs=plt.subplots(1,2,figsize=(14,4.8))
for ax,key,title in [(axs[0],'tor_core','Базовый контур S1: NPV 5 лет, млн ₽'),(axs[1],'tor_ai','Вклад ИИ (A0B1 − S1), млн ₽')]:
    d=R[key]; base=d['base']; rows=list(reversed(d['rows'][:8]))
    for i,(n,lo,hi) in enumerate(rows):
        for v,c in ((lo,RD),(hi,GR)):
            ax.barh(i,v-base,left=base,color=c,height=0.6)
    ax.axvline(base,color=INK,lw=1); ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows],fontsize=8.5)
    ax.set_title(title,loc='left',fontweight='bold',fontsize=10); ax.set_xlabel('красное — неблагоприятное, зелёное — благоприятное значение',fontsize=8.5)
save(fig,'03-tornado.png')

# 4. диаграмма Ганта (база)
fig,ax=plt.subplots(figsize=(11,5))
def gantt(k,y0):
    s=R['sched'][f'base_{k}']['d']; mid=R['sched'][f'base_{k}']['mid']
    t=0; items=[]
    items.append(('Setup',t,s['Ph1'],INK)); t+=s['Ph1']
    items.append(('Foundational',t,s['Ph2'],INK)); t+=s['Ph2']
    items.append(('Поток A (US1–US3)',t,s['A'],BL)); items.append(('Поток B (US4, US5, ERP)',t,s['B'],BL))
    if s['AIX']>0: items.append(('Доп. работы ИИ (harness, MCP)',t,s['AIX'],PU))
    t+=mid
    items.append(('Polish',t,s['Ph10'],INK)); t+=s['Ph10']
    items.append(('Тестирование и UAT',t,s['UAT'],AM)); t+=s['UAT']
    items.append(('Пилот',t,4,GR)); t+=4
    items.append(('Раскатка (3 смены)',t,6,GR)); golive=t+6
    items.append(('Сопровождение запуска',golive,8,MU))
    return items,golive
y=0; ticks=[]
for k,lab in [('S1','S1 Классика'),('S2','S2 AI-native')]:
    items,gl=gantt(k,y)
    for name,st,du,c in items:
        ax.barh(y,du,left=st,color=c,height=0.6)
        ax.text(st+du+0.3,y,f'{name} ({du:.0f} нед.)',va='center',fontsize=7.8)
        ticks.append((y,'')); y+=1
    ax.axvline(gl,color=RD,ls='--',lw=1); ax.text(gl,y-0.3,f'go-live: {gl:.0f} нед.',color=RD,fontsize=8,ha='right')
    y+=1.2
ax.invert_yaxis(); ax.set_yticks([]); ax.set_xlabel('Недели от старта'); ax.set_xlim(0,70)
ax.set_title('График работ: базовый сценарий (верх — S1 Классика, низ — S2 AI-native)',loc='left',fontweight='bold')
ax.grid(axis='x',color='#e4e8e6'); save(fig,'04-gantt.png')

# 5. токены
fig,ax=plt.subplots(figsize=(7.5,4)); td=R['tokens']
vals=[td['D1'],td['D2'],td['D3']]; names=['D1: цикл по всем\nячейкам, без кэша','D2: цикл по\nкандидатам','D3: проектный\n(предрасчёт + кэш)']
b=ax.bar(names,[v/1e6 for v in vals],color=[RD,AM,GR]); ax.set_yscale('log'); ax.set_ylabel('млн ₽ в год (логарифмическая шкала)')
for rect,v in zip(b,vals): ax.text(rect.get_x()+rect.get_width()/2,v/1e6*1.15,f'{v/1e6:,.2f}'.replace(',',' '),ha='center',fontweight='bold')
ax.set_title('Вызовы модели: способ проектирования важнее цены токена',loc='left',fontweight='bold',fontsize=10); ax.set_ylim(0.03,600); ax.grid(axis='y',color='#e4e8e6',which='major')
save(fig,'05-token-designs.png')

# 6. NPV по сценариям
fig,ax=plt.subplots(figsize=(9,4.4)); import numpy as np
keys=['S1','A1B0','A0B1','S2']; cols=[INK,'#6f8fb8',AM,RD]; w=0.2
for i,k in enumerate(keys):
    ys=[M[f'{sc}_{k}']['npv5'] for sc in ['pess','base','opt']]
    bars=ax.bar(np.arange(3)+(i-1.5)*w,ys,w,color=cols[i],label={'S1':'S1 Классика','A1B0':'A1B0 Разработка с ИИ','A0B1':'A0B1 ИИ в контуре','S2':'S2 AI-native'}[k])
ax.axhline(0,color=INK,lw=1); ax.set_xticks(range(3)); ax.set_xticklabels(['Пессимистичный','Базовый','Оптимистичный']); ax.set_ylabel('NPV 5 лет, млн ₽')
ax.set_title('NPV по сценариям и вариантам реализации',loc='left',fontweight='bold'); ax.legend(frameon=False,fontsize=8,ncol=2); ax.grid(axis='y',color='#e4e8e6')
save(fig,'06-npv-scenarios.png')

# 7. безубыточность
fig,axs=plt.subplots(1,2,figsize=(11,4))
m=M['base_S1']; xs=[i/20 for i in range(4,21)]
axs[0].plot(xs,[x*m['pvB1']-m['pvC'] for x in xs],color=INK,lw=2); axs[0].axhline(0,color=MU)
be=R['be']['base']['real5']; axs[0].plot([be],[0],'o',color=RD); axs[0].annotate(f'порог {be:.0%}',(be,0),xytext=(be-0.2,12),color=RD,arrowprops=dict(arrowstyle='->',color=RD))
axs[0].axvline(0.65,color=GR,ls='--'); axs[0].text(0.66,-24,'база 65%',color=GR,fontsize=8)
axs[0].set_xlabel('Доля реализации целевых KPI этапа 1'); axs[0].set_ylabel('NPV 5 лет S1, млн ₽'); axs[0].set_title('Базовый контур: порог окупаемости',loc='left',fontweight='bold',fontsize=10)
m4=M['base_A0B1']; dc=m4['pvC']-m['pvC']; xs=[i/20 for i in range(2,34)]
axs[1].plot(xs,[x*m4['pvBA']-dc for x in xs],color=AM,lw=2); axs[1].axhline(0,color=MU)
be2=R['be']['base']['ai5']; axs[1].plot([be2],[0],'o',color=RD); axs[1].annotate(f'порог {be2:.0%}',(be2,0),xytext=(be2-0.55,8),color=RD,arrowprops=dict(arrowstyle='->',color=RD))
axs[1].axvline(0.5,color=GR,ls='--'); axs[1].text(0.51,-15,'база 50%',color=GR,fontsize=8)
axs[1].set_xlabel('Доля реализации эффекта ИИ'); axs[1].set_ylabel('Приращение NPV от ИИ, млн ₽'); axs[1].set_title('Контур ИИ: порог окупаемости',loc='left',fontweight='bold',fontsize=10)
for a in axs: a.grid(axis='y',color='#e4e8e6')
save(fig,'07-breakeven.png')
print('charts ok')
