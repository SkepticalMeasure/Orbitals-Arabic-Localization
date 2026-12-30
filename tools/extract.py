import csv,os,re,collections
from orbpak import *;import locres
from paths import WORK_DIR
W=str(WORK_DIR);p=Pak(PAK);print('path hashes',check_hash(p))
pre='Orbitals/Content/Localization/Game/'
os.makedirs(W+'/orig',exist_ok=True);T={}
for n in p.files:
    if n.startswith(pre) and n.endswith('.locres'):
        c=n[len(pre):].split('/')[0];b=read(p,n);open(f'{W}/orig/{c}.locres','wb').write(b)
        r=locres.parse(b);assert locres.build(r)==b,c
        T[c]={(ns[0],k[0]):r['strs'][i][0][0] for _,ns,ks in r['ns'] for _,k,_,i in ks}
        print(c,'v',r['ver'],'entries',len(T[c]),'round trip exact')
en=T['en-US']
with open(W+'/strings.tsv','w',encoding='utf-8',newline='') as f:
    w=csv.writer(f,delimiter='\t');w.writerow(['id','source','target','fr','ja'])
    e=lambda s:s.replace('\\','\\\\').replace('\r','\\r').replace('\n','\\n').replace('\t','\\t')
    for (a,k),s in en.items(): w.writerow([a+'::'+k,e(s),'',e(T['fr-FR'].get((a,k),'')),e(T['ja-JP'].get((a,k),''))])
print('unique',len(set(en.values())),'words',sum(len(s.split()) for s in set(en.values())))
print('namespaces',collections.Counter(a for a,_ in en).most_common(25))
print('tokens',collections.Counter(t for s in en.values() for t in re.findall(r'\{[^}]*\}|<[^>]*>',s)).most_common(25))
for (a,k),s in en.items():
    if re.search(r'^(play|start|new game|settings|options|continue|press .*|quit|credits|.*subtitle.*language.*)$',s,re.I):print(repr(a),k,repr(s[:90]))
