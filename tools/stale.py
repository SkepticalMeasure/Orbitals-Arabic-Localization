"""Find strings whose source text in the game's assets no longer matches the source hash in the language files (Unreal then shows the English source). -> work/stale.tsv"""
import struct,re,sys,collections
from pakls import Pak;from orbpak import *;import locres
from iostore import Io
from lochash import crc
from paths import WORK_DIR
def strs(d):
    """every length-prefixed string in the data, by end offset"""
    out={};n=len(d)
    for o in range(0,n-5):
        l=struct.unpack_from('<i',d,o)[0]
        if 1<l<4000 and o+4+l<=n and d[o+3+l]==0 and 0 not in d[o+4:o+3+l]:
            try:out[o]=(d[o+4:o+3+l].decode('ascii'),o+4+l)
            except UnicodeDecodeError:pass
        elif -4000<l<-1 and o+4-2*l<=n and d[o+2-2*l:o+4-2*l]==b'\0\0':
            try:
                s=d[o+4:o+2-2*l].decode('utf-16le')
                if '\0' not in s:out[o]=(s,o+4-2*l)
            except UnicodeDecodeError:pass
    return out
g=Pak(PAK);r=locres.parse(read(g,'Orbitals/Content/Localization/Game/en-US/Game.locres'));want=collections.defaultdict(list)
for h,ns,ks in r['ns']:
    for kh,k,sh,i in ks:want[k[0]].append((ns[0],sh,r['strs'][i][0][0]))
if __name__=='__main__':
    test=[(k,v) for k,v in want.items()][:2000];print('hash formula agrees with the English text:',sum(crc(t)==h for k,v in test for _,h,t in v),'of',sum(len(v) for _,v in test))
    io=Io();seen=set();bad=[]
    for f,i in io.files.items():
        if not f.endswith(('.uasset','.umap')):continue
        try:d=io.read(i)
        except Exception as e:continue
        b=f.rsplit('/',1)[1].split('.')[0]
        if not(b.startswith(('ST_','DA_')) or b in {v[0] for v in ()}):continue
        S=strs(d)
        for o,(s,e) in S.items():
            if s in want and e in S:
                src=S[e][0]
                for ns,h,t in want[s]:
                    if ns not in(b,'') and b.startswith('ST_'):continue
                    seen.add((ns,s))
                    if crc(src)!=h:bad.append((f.rsplit('/',1)[1],ns,s,repr(src),repr(t)))
    al={(ns,k) for k,v in want.items() for ns,_,_ in v};print('checked',len(seen),'of',len(al),'stale',len(bad))
    print(collections.Counter(ns.split('_')[0]+'_'+(ns.split('_')+[''])[1] for ns,k in al-seen).most_common(12))
    open(WORK_DIR/'stale.tsv','w',encoding='utf-8').write('\n'.join('\t'.join(x) for x in bad))
    for x in bad[:60]:print(*x,sep=' | ')
