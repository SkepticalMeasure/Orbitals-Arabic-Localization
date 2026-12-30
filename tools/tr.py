"""tr.py split | check <batch|all> | merge | final      translation batches: work/tr_in/NN.txt -> translations/batches/NN.tsv (num<TAB>arabic)"""
import csv,re,sys,os,glob
from paths import ROOT,TR_DIR,WORK_DIR
P=str(ROOT);R=list(csv.reader(open(WORK_DIR/'strings.tsv',encoding='utf-8',newline=''),delimiter='\t'))[1:]
KEEPNS=('ST_UI_EULA','ST_UI_OunceTerms')
def keep(i,s):
    k=i.split('::')[1]
    return i.startswith(KEEPNS) or k.endswith('_JP') or i.startswith('ST_UI_AreaArrivalTitle') or k.startswith(('SettingItemOption_Language_','Company_','NameIndex_','Arcade_Player','SettingItemOption_PlatformIcons_P','SettingItemOption_PlatformIcons_X','SettingItemOption_PlatformIcons_S')) or s in('{0}','')
OLD=dict(l.rstrip('\n').split('\t') for l in open(TR_DIR/'ar_opening.tsv',encoding='utf-8'))
def old(i):
    ns,k=i.split('::');return OLD.get(k) if ns.startswith(('DA_Dialogue_028','DA_Dialogue_029','ST_UI_CharacterNames','ST_OBJ_Intro','ST_UI_GameSelect')) else None
TOK=re.compile(r'<(?!/?StyleSDH)[^>]*>|<StyleSDH>|</>|\{[^}]*\}')
G=list(csv.reader(open(TR_DIR/'GLOSSARY.tsv',encoding='utf-8'),delimiter='\t'))[1:]
def spk(i):
    m=re.match(r'\d+_([A-Za-z]+)',i.split('::')[1]);return m[1] if m and i.startswith('DA_') else ''
def split():
    D=sorted((n for n,x in enumerate(R) if x[0].startswith('DA_')),key=lambda n:R[n][0]);U=[n for n,x in enumerate(R) if not x[0].startswith('DA_') and not keep(x[0],x[1]) and old(x[0]) is None]
    U.sort(key=lambda n:R[n][0]);scenes=[]
    for n in D:
        s=R[n][0].split('::')[0]
        if not scenes or scenes[-1][0]!=s:scenes.append((s,[]))
        scenes[-1][1].append(n)
    B=[[]];lim=len(D)/8
    for s,ns in scenes:
        if sum(len(x[1]) for x in B[-1])>=lim and len(B)<8:B.append([])
        B[-1].append((s,ns))
    h=len(U)//2
    while R[U[h]][0].split('::')[0]==R[U[h-1]][0].split('::')[0]:h+=1
    for part in(U[:h],U[h:]):
        g={}
        for n in part:g.setdefault(R[n][0].split('::')[0],[]).append(n)
        B.append(list(g.items()))
    for b,sc in enumerate(B,1):
        o=[]
        for s,ns in sc:
            o.append('\n## '+s.replace('DA_Dialogue_',''))
            for n in ns:
                x=R[n];d=old(x[0]);o.append(f"{n if d is None else 'DONE'} | {spk(x[0]) or x[0].split('::')[1]} | {x[1]} | JA {x[4]} | FR {x[3]}"+(f' | AR {d}' if d else ''))
        os.makedirs(WORK_DIR/'tr_in',exist_ok=True)
        open(WORK_DIR/'tr_in'/f'{b:02}.txt','w',encoding='utf-8').write('\n'.join(o));print(b,'scenes',len(sc),'lines',sum(1 for s,ns in sc for n in ns if old(R[n][0]) is None))
def need(b):return [int(m) for m in re.findall(r'^(\d+) \|',open(WORK_DIR/'tr_in'/f'{b}.txt',encoding='utf-8').read(),re.M)]
def load(b):
    d={};bad=[]
    for k,l in enumerate(open(TR_DIR/'batches'/f'{b}.tsv',encoding='utf-8-sig'),1):
        l=l.rstrip('\r\n')
        if not l.strip():continue
        n,_,t=l.partition('\t')
        if not n.strip().isdigit() or not t.strip():bad.append(f'line {k}: not "number<TAB>arabic": {l[:60]}');continue
        if int(n) in d:bad.append(f'{n}: duplicate')
        d[int(n)]=t.strip()
    return d,bad
LAT=('OMM','89P2','Orbitals','GameChat','P3','IM','Nintendo','eShop','Switch','Joy','Con','A','B','X','Y','L','R','CRU','x2','OK','Wi','Fi','EULA','P1','P2','O','AB')
def issues(n,t):
    i,s=R[n][:2];e=[];w=[]
    if sorted(TOK.findall(s))!=sorted(TOK.findall(t)):e.append('tokens differ')
    v=TOK.sub(' ',t).replace('\\r\\n',' ').replace('\\n',' ')
    x=[a for a in re.findall(r'[A-Za-z][A-Za-z0-9]*',v) if a not in LAT]
    if x:e.append(f'Latin {x}')
    if not i.startswith('DA_') and s.count('\\n')!=t.count('\\n'):e.append('line breaks differ')
    if re.search(r'[,;?]',v):e.append('use ، ؛ ؟')
    if re.search(r' [،؛؟!.…]',v):e.append('space before punctuation')
    if re.search(r'[\ufb50-\ufdff\ufe70-\ufeff\u200e\u200f\u202a-\u202e٠-٩]',t):e.append('forbidden characters')
    if re.search('اً',t):w.append('write ًا not اً')
    if re.search(r'[\u4e00-\u9fff\u3040-\u30ff]',t):e.append('Japanese left')
    if i.startswith('DA_') and len(v)>105:w.append(f'long {len(v)}')
    if not i.startswith('DA_') and len(s)<30 and len(t)>max(14,len(s)*1.5):w.append('long for its box')
    d=lambda z:sorted(re.findall(r'\d+',TOK.sub('',z)))
    if d(s)!=d(t) and 'CH1B1' not in s:w.append('digits differ')
    if re.search(r'قام(ت|وا)? ب|يقوم ب|تم (ال|إ|ت)|بشكل |سوف لن|بحق الجحيم|والله|إن شاء الله|يا رجل',t):w.append('machine-Arabic phrase')
    rest=s
    for en,ar,rx,_ in G:
        if re.search(r'\b'+re.escape(en)+(r'(?![a-z])' if en in('Omu','Imo','Maki','Reactor','Spirit','Pilot') else ''),rest,re.I if en.isupper() else 0):
            rest=rest.replace(en,'')
            if not re.search(rx,t):w.append(f'glossary {en}={ar}')
    if spk(i)=='Omura' and re.search(r'(?<!\S)(أنتَ|انظرْ)(?!\S)',t):w.append('Omura to Maki must be feminine?')
    return e,w
def check(b,show=60):
    d,bad=load(b);nd=set(need(b));m=nd-set(d);x=set(d)-nd;E=len(bad)+bool(m)+bool(x);print(f'== {b}: {len(d)}/{len(nd)} lines');[print('  ERROR',z) for z in bad]
    if m:print('  ERROR missing',sorted(m)[:40])
    if x:print('  ERROR unknown',sorted(x)[:40])
    W=0
    for n in sorted(d):
        if n not in nd:continue
        e,w=issues(n,d[n]);E+=len(e);W+=len(w)
        if e or w:
            if show>0:print('  ',n,'ERROR' if e else 'warn','; '.join(e+w),'|',R[n][1][:70],'|',d[n][:80]);show-=1
    print('  errors',E,'warnings',W);return E
if __name__=='__main__':
    c=sys.argv[1]
    if c=='split':split()
    elif c=='check':
        bs=[sys.argv[2]] if sys.argv[2]!='all' else [os.path.basename(f)[:2] for f in sorted(glob.glob(str(WORK_DIR/'tr_in/*.txt')))];sys.exit(bool(sum(check(b) for b in bs)))
    elif c=='merge':
        A={}
        for f in sorted(glob.glob(str(TR_DIR/'batches/*.tsv'))):A.update(load(os.path.basename(f)[:2])[0])
        fx=TR_DIR/'fixes.tsv'
        if fx.exists():
            for l in open(fx,encoding='utf-8'):
                n,_,t=l.rstrip('\n').partition('\t')
                if n.isdigit():A[int(n)]=t
        done=0
        with open(TR_DIR/'ar_all.tsv','w',encoding='utf-8',newline='\n') as f:
            for n,x in enumerate(R):
                t=A.get(n) or old(x[0])
                if t:
                    t=re.sub(r'\.{3}','…',t).replace('جدًّا','جدًا').replace('حقًّا','حقًا');t=re.sub(r'(?<![\u0621-\u0652])إذًا(?![\u0621-\u0652])','إذن',t);e=x[1];t=e[:len(e)-len(e.lstrip(' '))]+t+e[len(e.rstrip(' ')):]   # keep the source's outer spaces
                    f.write(x[0]+'\t'+t+'\n');done+=1
        print('merged',done,'kept as is',sum(keep(x[0],x[1]) for x in R),'total',len(R),'missing',[R[n][0] for n in range(len(R)) if not A.get(n) and old(R[n][0]) is None and not keep(R[n][0],R[n][1])][:10])
    if c=='final' or c=='merge':
        M=dict(l.rstrip('\n').split('\t') for l in open(TR_DIR/'ar_all.tsv',encoding='utf-8'));E=W=0;same={}
        for n,x in enumerate(R):
            t=M.get(x[0])
            if not t:continue
            e,w=issues(n,t.strip());E+=len(e);W+=len(w)
            if e or any('long' in z and 'box' not in z or 'fem' in z or 'mach' in z or 'digits' in z for z in w):print(n,e,w,x[1][:60],'|',t[:110])
            if not x[0].startswith('DA_'):same.setdefault(x[1].strip().lower(),set()).add(t.strip())
        print('merged table: errors',E,'warnings',W);print('same English, different Arabic:',{k:v for k,v in same.items() if len(v)>1})
