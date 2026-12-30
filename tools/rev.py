"""rev.py NN [from] [to]: compact side-by-side for review"""
import sys,tr,re
b=sys.argv[1];d,_=tr.load(b);t=open(tr.WORK_DIR/'tr_in'/f'{b}.txt',encoding='utf-8').read().split('\n')
a,z=(int(x) for x in (sys.argv[2:4] or (0,99999)));k=0
for l in t:
    if l.startswith('##'):
        if a<=k<z:print('#',l[3:][:60])
    elif re.match(r'\d+ \|',l):
        k+=1
        if a<=k<z:
            n,s,e=l.split(' | ')[:3];print(n,s[:3] if b<'09' else s[-22:],e,'=>',d.get(int(n),'??'))
    elif l.startswith('DONE') and a<=k<z:p=l.split(' | ');print('--',p[1][:3],p[2],'=>',p[-1][3:])
