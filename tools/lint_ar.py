"""Editorial lint: python lint_ar.py > work/lint.txt  (scripts only flag; a person decides)"""
import csv,re,collections
from paths import TR_DIR,WORK_DIR
S={};order=[]
for r in csv.reader(open(WORK_DIR/'strings.tsv',encoding='utf-8'),delimiter='\t',quoting=csv.QUOTE_NONE):
    if r[0]!='id':S[r[0]]=r;order.append(r[0])
A=dict(l.rstrip('\n').split('\t') for l in open(TR_DIR/'ar_all.tsv',encoding='utf-8'))
G=[l.rstrip('\n').split('\t') for l in open(TR_DIR/'GLOSSARY.tsv',encoding='utf-8')][1:]
H=re.compile('[\u064b-\u0652]');clean=lambda t:re.sub(r'<[^>]*>|\{[^}]*\}','',t)
F=collections.defaultdict(list);add=lambda k,i,n='':F[k].append((i,n))
norm=lambda t:re.sub(r'[^a-z0-9 ]','',t.lower()).strip()
same=collections.defaultdict(lambda:collections.defaultdict(list))
for i in order:
    if i not in A:continue
    en=S[i][1];a=A[i];t=clean(a);e=clean(en);p=H.sub('',t);dlg='Dialogue' in i or 'Subtitle' in i
    if len(p)>95 and dlg:add('long>95',i,str(len(p)))
    if dlg and len(p)>1.35*len(e) and len(p)>45:add('much longer than English',i,f'{len(p)}/{len(e)}')
    if re.search(r'\s[،؛؟!.:…](?!\S*\d)',t):add('space before punctuation',i)
    if re.search(r'[،؛؟!](?=[\u0621-\u064a])',t):add('no space after punctuation',i)
    if re.search(r'[?,;]',t):add('latin punctuation',i)
    if '  ' in t.replace('\\r\\n','') or t!=t.strip():add('double/edge space',i)
    if 'ـ' in t:add('tatweel',i)
    if '?' in e and '؟' not in t:add('question lost',i)
    if '?' not in e and '؟' in t:add('question added',i)
    if t.count('«')!=t.count('»'):add('quotes unbalanced',i)
    if re.search(r'\b(تم|يتم|سيتم|تمت)\b|قام ب|قم ب|بشكل |عن طريق|سوف |يا رجل|بحق الجحيم|تبًا|تباً|من قبل |حيث أن|كما لو أن',p):add('MT flavour',i)
    if re.search(r'اً',a):add('tanwin after alif',i)
    if re.search(r'\b(\w{2,}) \1\b',p) and not re.search(r'\b(\w{2,})[,.!? ]+\1\b',e,re.I):add('repeated word',i)
    if re.search(r'\b(انت|انا|الى|ان|اذا|او|اي|لان|اين|هذة|شئ|انه|انها|الان|اكثر|اخر|اول)\b',p):add('hamza',i)
    if re.search(r'(.)\1{2,}',p.replace('.','').replace('-','')):add('stretched letters',i)
    for g in G:
        if re.search(r'\b'+re.escape(g[0])+r'\b',e) and not re.search(re.sub(r'\[ّ\]\??','',g[2]),p):add('glossary',i,g[0])
    if dlg and re.search(r'[.!?…]["”»]?$',e.strip()) and not re.search(r'[.!؟…–»]$',t.strip()):add('end punctuation lost',i)
    if norm(e):same[norm(e)][re.sub(r'[.!؟…]','',H.sub('',t)).strip()].append(i)
    if '_Omura_' in i and re.search(r'\b(أنتَ|يا ماكي)\b',a) and re.search(r'أنتَ',a):add('Omura->masc?',i)
    if '_Maki_' in i and re.search(r'أنتِ|كِ\b',a) and 'Kina' not in e:add('Maki->fem?',i)
if __name__=='__main__':
    for k in F:
        print(f'\n## {k} ({len(F[k])})')
        for i,n in F[k]:print(order.index(i)+1,n,'|',S[i][1][:130],'|',A[i][:130])
    print('\n## same English, different Arabic')
    for e,d in same.items():
        if len(d)>1 and len(e)>3:print(e[:80],'=>',' // '.join(f"{t[:60]} [{','.join(str(order.index(i)+1) for i in v[:4])}]" for t,v in d.items()))
