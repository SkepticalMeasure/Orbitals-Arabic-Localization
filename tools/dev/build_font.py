"""Small _P container set: Arabic font in the DroidSansFallback package + text pak (digits 99 to tell it apart)."""
import build_test as T,os,struct,shutil,locres,arabic_text as A
from orbpak import *
from iostore import Io,BASE
from build_all import static,FD,files,p
g=open(os.path.dirname(BASE)+r'\global.utoc','rb').read();print('global hdr',g[:144].hex())
def container(out,chunks):
    bs=65536;ids=ol=cb=met=b'';u=b'';pos=0
    for cid,d in chunks:
        ids+=cid;ol+=pos.to_bytes(5,'big')+len(d).to_bytes(5,'big')
        for i in range(0,len(d),bs):
            c=d[i:i+bs];cb+=len(u).to_bytes(5,'little')+len(c).to_bytes(3,'little')+len(c).to_bytes(3,'little')+b'\0';u+=c+b'\0'*(-len(c)%16)
        pos+=-(-len(d)//bs)*bs;met+=hashlib.sha1(d).digest()+b'\0'*4
    h=bytearray(g[:144]);n=len(chunks)
    struct.pack_into('<8I',h,20,144,n,len(cb)//12,12,0,32,bs,0);struct.pack_into('<I',h,52,1)
    h[56:64]=b'\xff'*8;h[64:80]=b'\0'*16;h[80]=0;struct.pack_into('<IQI',h,84,0,2**64-1,0);h[100:144]=b'\0'*44
    open(out+'.utoc','wb').write(bytes(h)+ids+ol+cb+met);open(out+'.ucas','wb').write(u)
io=Io();k=next(x for x in io.files if x.endswith('EngineFonts/Faces/DroidSansFallback.uasset'));i=io.files[k];d=io.read(i)
droid=read(p,'Engine/Content/Slate/Fonts/DroidSansFallback.ttf');at=d.find(droid[:64]);cap=struct.unpack_from('<i',d,at-4)[0]
print('font at',at,'size field',cap,'len',len(d));assert cap==len(droid) and d[at:at+cap]==droid
f=static(FD+r'\cairo\Cairo-VF.ttf',700);assert len(f)<cap
new=d[:at]+f+b'\0'*(cap-len(f))+d[at+cap:];assert len(new)==len(d)
o=T.B+'/combo/Orbitals/Content/Paks';os.makedirs(o,exist_ok=True)
container(o+'/Orbitals-Switch2_P',[(io.ids[i],new)])
j=Io.__new__(Io)
T.L=T.L.replace('12','99');T.V=T.V.replace('12','99');T.make('ptext',T.ar)
shutil.copy2(T.B+'/ptext/Orbitals/Content/Paks/Orbitals-Switch2_P.pak',o);shutil.copy2(T.B+'/full/Orbitals/Content/Paks/Orbitals-Switch2.pak',o)
print({x:os.path.getsize(o+'/'+x) for x in os.listdir(o)})
