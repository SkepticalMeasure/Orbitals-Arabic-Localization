import os,sys
from orbpak import *;import locres
sys.path.insert(0,r'C:\Users\Origin Systems\.claude\skills\arabic-game-localization\scripts')
import arabic_text as A
B=r'G:\AI\projects\OrbitalsArabic\build';N='Orbitals/Content/Localization/Game/en-US/Game.locres'
orig=open(r'G:\AI\projects\OrbitalsArabic\work\orig\en-US.locres','rb').read()
LM='Orbitals/Content/Localization/Game/Game.locmeta'
_p=Pak(PAK);META=read(_p,LM)
OLD=S('en-US')+S('en-US/Game.locres');assert META.count(OLD)==1
# en-US is flagged native -> Unreal never applies its locres; flag ja-JP instead so en-US is loaded as a translation
META=META.replace(OLD,S('ja-JP')+S('ja-JP/Game.locres'))
def make(tag,fn):
    r=locres.parse(orig);R=r['strs'];used=set();new=[]
    for h,ns,ks in r['ns']:
        for j,(kh,k,sh,i) in enumerate(ks):
            t=fn(ns[0],k[0],R[i][0][0])
            if t is not None:
                R.append(((t,True),1));ks[j]=(kh,k,sh,len(R)-1);new.append((ns[0],k[0],t))
    d=locres.build(r) ;assert locres.build(locres.parse(d))==d
    out=f'{B}/{tag}/Orbitals/Content/Paks';os.makedirs(out,exist_ok=True)
    f=out+'/Orbitals-Switch2_P.pak';write(f,{N:d,LM:META});q=Pak(f)
    assert read(q,N)==d and check_hash(q)==(2,2) and read(q,LM)==META;print(tag,len(new),'changed',os.path.getsize(f));return d
assert make('english',lambda *a:None)==orig
make('marker',lambda ns,k,s:'[MOD] '+s if ns.startswith('ST_UI_') and '<' not in s else None)
L='ابدأ اللعبة 12';V=A.layout(L);V=V if isinstance(V,str) else V[0];print(ascii(V))
def ar(ns,k,s):
    if not ns.startswith('ST_UI_') or '<' in s or '{' in s:return None
    return 'A '+L+' | B '+V if len(s)>25 else L
make('arabic',ar)
