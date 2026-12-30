import sys;sys.argv=sys.argv[:1]
import build_rtl as R,locres,os,shutil
from orbpak import *
def mark(d,w):
    r=locres.parse(d);n=0
    for i,((s,a),*rest) in enumerate(r['strs']):
        if s=='ابدأ':r['strs'][i]=((w,a),*rest);n+=1
    assert n,n;return locres.build(r)
f=dict(R.files);e=R.en
f[e]=mark(f[e],'EN');f[e.replace('en-US','ar')]=mark(f[e.replace('en-US','ar')],'AR');f[e.replace('en-US','ar-DZ')]=mark(f[e.replace('en-US','ar-DZ')],'DZ')
n='Orbitals/Config/DefaultEngine.ini';f[n]=f[n].replace(b'Slate.EnableLayoutLocalization=1',b'Slate.EnableFontAntiAliasing=0\r\nSlate.EnableLayoutLocalization=1')
o=R.B+'/rtl_diag/Orbitals/Content/Paks';os.makedirs(o,exist_ok=True);write(o+'/Orbitals-Switch2_P.pak',f)
for x in('utoc','ucas'):shutil.copy2(f'{R.B}/split_ar{R.P_}.{x}',o)
print('diag ok',f[n].count(b'Slate.'))
