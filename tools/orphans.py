"""Text the developers left inside levels/widgets/scripts, with a key that no language file has: it shows in English in every language. -> work/orphans.tsv"""
import re,struct
from stale import want
from iostore import Io
io=Io();out=[]
S=rb'(?:\x1f([^\0]{1,600})\0|\x34((?:[^\0][\0-\xff]|\0[^\0]){1,600}?)\0\0)'
A=re.compile(rb'\x29\x01'+S+rb'\x1f([^\0]{1,80})\0(?:\x1f([^\0]{0,80})\0)?',re.S);L=re.compile(rb'\x29\x03'+S,re.S)
G=re.compile(rb'\x21\0\0\0([0-9A-F]{32})\0(....)',re.S)
dec=lambda a,b:a.decode('latin1') if a else b.decode('utf-16le','replace')
for f,i in io.files.items():
    getattr(io,'cache',{}).clear()
    if not f.endswith(('.uasset','.umap')):continue
    try:d=io.read(i)
    except Exception:continue
    n=f.split('Content/',1)[-1]
    for m in A.finditer(d):out.append((n,'script',m[3].decode('latin1'),(m[4] or b'').decode('latin1'),dec(m[1],m[2])))
    for m in L.finditer(d):out.append((n,'literal','','',dec(m[1],m[2])))
    for m in G.finditer(d):
        l=struct.unpack('<i',m[2])[0];o=m.end()
        if 1<l<3000:s=d[o:o+l-1].decode('latin1')
        elif -3000<l<-1:s=d[o:o-2*l-2].decode('utf-16le','replace')
        else:continue
        p=d[max(0,m.start()-40):m.start()];out.append((n,'property',m[1].decode(),repr(p[-14:]),s))
o=[x for x in out if x[2] not in want];print(len(out),'texts,',len(o),'without a translation key in the language files')
from paths import WORK_DIR
open(WORK_DIR/'orphans.tsv','w',encoding='utf-8').write('\n'.join('\t'.join(y.replace('\t',' ').replace('\n','\\n').replace('\r','\\r') for y in x) for x in o))
