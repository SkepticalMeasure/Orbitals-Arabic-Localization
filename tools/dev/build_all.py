import build_test as T,os
from orbpak import *
import locres
p=Pak(PAK);files={T.LM:read(p,T.LM)}   # original locmeta
orig=T.orig
for n in p.files:
    if n.startswith('Orbitals/Content/Localization/Game/') and n.endswith('.locres'):
        r=locres.parse(read(p,n));R=r['strs']
        for h,ns,ks in r['ns']:
            for j,(kh,k,sh,i) in enumerate(ks):
                t=T.ar(ns[0],k[0],R[i][0][0])
                if t: R.append(((t,True),1));ks[j]=(kh,k,sh,len(R)-1)
        files[n]=locres.build(r)
out=T.B+'/allar/Orbitals/Content/Paks';os.makedirs(out,exist_ok=True);write(out+'/Orbitals-Switch2_P.pak',files);print(len(files))

q=Pak(out+'/Orbitals-Switch2_P.pak');assert all(read(q,n)==d for n,d in files.items())
o2=T.B+'/full/Orbitals/Content/Paks';os.makedirs(o2,exist_ok=True);rebuild(PAK,o2+'/Orbitals-Switch2.pak',files)
q=Pak(o2+'/Orbitals-Switch2.pak');assert all(read(q,n)==d for n,d in files.items()) and check_hash(q)==(4651,4651) and q.count==4651;print('full ok')
import io,glob
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont as inst
FD=r'G:\AI\projects\CrimsonAR\work\fonts\candidates'
def static(f,w):
    t=TTFont(f);ax={a.axisTag:a.defaultValue for a in t['fvar'].axes};ax['wght']=w;t=inst(t,ax);b=io.BytesIO();t.save(b);return b.getvalue()
fx=dict(files);E='Engine/Content/Slate/Fonts/';U='Orbitals/Content/Orbitals/UI/Fonts/'
fx[E+'DroidSansFallback.ttf']=read(p,E+'NotoNaskhArabicUI-Regular.ttf')   # thin naskh = engine fallback slot
heavy=static(FD+r'\cairo\Cairo-VF.ttf',900)
for n in p.files:
    if n.startswith(U+'Fonts_symbols/'): fx[n]=heavy                      # heavy Cairo = game symbol slot
o3=T.B+'/fonts/Orbitals/Content/Paks';os.makedirs(o3,exist_ok=True);rebuild(PAK,o3+'/Orbitals-Switch2.pak',fx)
q=Pak(o3+'/Orbitals-Switch2.pak');assert all(read(q,n)==d for n,d in fx.items());print('fonts ok')
