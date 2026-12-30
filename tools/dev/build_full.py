"""Full translation: work/ar_all.tsv (id<TAB>arabic, escaped like strings.tsv) -> build/final_ar text pak"""
import build_test as T
from orbpak import *
import locres
T.META=read(Pak(PAK),T.LM)
def un(s):
    o='';i=0
    while i<len(s):
        if s[i]=='\\' and i+1<len(s):o+={'n':'\n','r':'\r','t':'\t','\\':'\\'}[s[i+1]];i+=2
        else:o+=s[i];i+=1
    return o
O={k:un(v) for k,v in (l.rstrip('\n').split('\t') for l in open(r'G:\AI\projects\OrbitalsArabic\work\ar_all.tsv',encoding='utf-8'))}
SEEN=set()
def ar(ns,k,s):
    i=ns+'::'+k
    if i in O:SEEN.add(i);return O[i]
T.make('final_ar',ar);assert SEEN==set(O),list(set(O)-SEEN)[:5]
r=locres.parse(read(Pak(f'{T.B}/final_ar/Orbitals/Content/Paks/Orbitals-Switch2_P.pak'),T.N));g={ns[0]+'::'+k[0]:r['strs'][i][0][0] for _,ns,ks in r['ns'] for _,k,_,i in ks}
assert all(g[i]==t for i,t in O.items());print('text pak ok:',len(O),'Arabic lines of',len(g))
