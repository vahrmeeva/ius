import os,sys,pickle
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from openpyxl import load_workbook
from calc import *
PKL=os.path.join(HERE,'_build','addr2.pkl')
if not os.path.exists(PKL):
    import subprocess; subprocess.check_call([sys.executable,os.path.join(HERE,'build_xlsx.py')],stdout=subprocess.DEVNULL)
a=pickle.load(open(PKL,'rb')); IR=a['IR']; ER=a['ER']; BE=a['BE']; PL=a['PL']; G=a['G']
wb=load_workbook(sys.argv[1] if len(sys.argv)>1 else os.path.join(HERE,'..','teo-model.xlsx'),data_only=True)
wi=wb['Итоги']; bad=0; n=0
def chk(label,x,y,tol=1e-6):
    global bad,n; n+=1
    if x is None or y is None:
        ok=(x in (None,'нет'))==(y in (None,'нет')) 
    else: ok=abs(float(x)-float(y))<=tol*max(1,abs(float(y)))
    if not ok: bad+=1; print('MISMATCH',label,'xlsx=',x,'py=',y)
combos={'S1':(0,0),'A1B0':(1,0),'A0B1':(0,1),'S2':(1,1)}
for sc in ['pess','base','opt']:
    for k,(d,r) in combos.items():
        m=model(sc,d,r); row=IR[(sc,k)]
        chk(f'{sc}{k} npv5',wi[f'C{row}'].value,m['npv']/1e6); chk(f'{sc}{k} npv7',wi[f'D{row}'].value,m['npv7']/1e6)
        chk(f'{sc}{k} dpp',wi[f'E{row}'].value,m['dpp']); chk(f'{sc}{k} pp',wi[f'F{row}'].value,m['pp'])
        irr=wi[f'G{row}'].value; chk(f'{sc}{k} irr',None if irr=='нет' else irr,m['irr7'],1e-4)
        chk(f'{sc}{k} tco5',wi[f'H{row}'].value,m['tco5']/1e6); chk(f'{sc}{k} roi5',wi[f'I{row}'].value,m['roi'])
# график
wg=wb['График']
for j,(sc,(d,r)) in enumerate([('pess',(0,0)),('pess',(1,1)),('base',(0,0)),('base',(1,1)),('opt',(0,0)),('opt',(1,1))]):
    c=chr(ord('C')+j); s=schedule(sc,d,r)
    chk(f'sched {sc}{d}{r} dev',wg[f'{c}{G["dev"]}'].value,s['dev_weeks']); chk(f'sched {sc}{d}{r} gl',wg[f'{c}{G["gl"]}'].value,s['golive_weeks'])
    chk(f'sched {sc}{d}{r} mid',wg[f'{c}{G["mid"]}'].value,s['mid'])
# ресурсы
wr=wb['Ресурсы']; RR=a['RR']
for j,(sc,(d,r)) in enumerate([('pess',(0,0)),('base',(0,0)),('opt',(0,0)),('pess',(1,1)),('base',(1,1)),('opt',(1,1))]):
    c=chr(ord('C')+j); rh=roles_hours(sc,d,r)
    for role,row in RR.items(): chk(f'role {sc}{d}{r} {role}',wr[f'{c}{row}'].value or 0,rh.get(role,0))
# токены
wt=wb['ИИ-токены']; td=token_designs('base')
chk('D1',wt['C11'].value,td['D1']); chk('D2',wt['D11'].value,td['D2']); chk('D3',wt['E11'].value,td['D3'])
# break-even
for j,sc in enumerate(['pess','base','opt']):
    c=chr(ord('C')+j); m1=model(sc,0,0); m4=model(sc,0,1)
    chk('real5 '+sc,wi[f'{c}{BE["real5"]}'].value,m1['pvC']/m1['pvB1']); chk('real7 '+sc,wi[f'{c}{BE["real7"]}'].value,m1['pvC7']/m1['pvB1_7'])
    chk('ai5 '+sc,wi[f'{c}{BE["ai5"]}'].value,(m4['pvC']-m1['pvC'])/m4['pvBA']); chk('ai7 '+sc,wi[f'{c}{BE["ai7"]}'].value,(m4['pvC7']-m1['pvC7'])/m4['pvBA_7'])
# S3 / платформа
pr=dict(pess=.25,base=.5,opt=.25); e3=0
for s in pr:
    n0=model(s,0,0)['npv']; n1=model(s,0,1)['npv']; e3+=pr[s]*(n0+max(0,n1-n0))
chk('E[S3]',wi[f'C{ER["S3"]}'].value,e3/1e6)
chk('E[S1]',wi[f'C{ER["S1"]}'].value,sum(pr[s]*model(s,0,0)['npv'] for s in pr)/1e6)
chk('N*',wi[f'C{PL["N"]}'].value,4.5,0.05)
print('checks',n,'mismatches',bad)
