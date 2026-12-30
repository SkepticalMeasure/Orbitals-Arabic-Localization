"""Separate fonts: subtitles keep the fansub face, menus get their own. -> build/split_ar
python build_split.py [Changa|Cairo|...] [alef height .75] [width 1.0]  (defaults = chosen look)
How: each game font asset has a Korean sub-face (its own .ufont file). Here its ranges become the Arabic blocks:
  Roboto_Dialogue (subtitles only) -> NotoSansKR-SemiBold.ufont = fansub face
  Orbitals-Regular_Font (headings, buttons) -> NotoSansKR-Black.ufont = menu font, heavy
  Orbitals-Light_Font (body text) -> NotoSansKR-Bold.ufont = menu font, medium
  anything else -> DroidSansFallback = menu font, medium"""
import sys,os,struct,io,shutil
A=sys.argv[1:];sys.argv=sys.argv[:1]
import build_style as ST,build_font as BF,fansub_font as FF,menu_fonts as M
from orbpak import *
from pakls import Pak
from fontTools.ttLib import TTFont
name=A[0] if A else 'Changa';H=float(A[1]) if len(A)>1 else .75;W=float(A[2]) if len(A)>2 else 1.0
_,f,w1,w2=next(c for c in M.C if c[0]==name)
def face(w):
    p=f'../work/_{name}{w}.ttf';open(p,'wb').write(M.static(M.FD+f,w));s=H/FF.alef(TTFont(p));b=FF.make(p,W,s);os.remove(p);return b
heavy,body=face(w1),face(w2);assert len(body)<BF.cap
AR=[0x600,0x6ff,0x750,0x77f,0x8a0,0x8ff,0xfb50,0xfdff,0x20,0x20]  # last pair: the space too, else word gaps come from the game's wide Latin font
def patch(n):
    R=AR if n!='Roboto_Dialogue' else AR[:8]+[0xfe70,0xfefe]   # subtitles keep the approved spacing
    i,d=ST.asset(n);at=d.find(bytes.fromhex('0005000501')+struct.pack('<I',0x1100));assert at>0 and d.count(d[at:at+16])==1
    b=bytearray(d);old=[]
    for k in range(5):
        for j in range(2):
            o=at+16*k+(5 if j==0 else 12);assert b[at+16*k:at+16*k+5]==bytes.fromhex('0005000501') and b[at+16*k+9:at+16*k+12]==bytes.fromhex('000501')
            old.append(struct.unpack_from('<I',b,o)[0]);struct.pack_into('<I',b,o,R[2*k+j])
    o=at+80;assert b[o:o+4]==b'\0'*4                          # empty culture
    sc=b.find(bytes.fromhex('f9ffffff00000000'),o)+8;assert o<sc<o+60;v,=struct.unpack_from('<f',b,sc);assert .9<v<1.3,v
    struct.pack_into('<f',b,sc,1.0);print(n,[hex(x) for x in old],'scale',round(v,2),'-> 1.0');assert len(b)==len(d);return ST.io.ids[i],bytes(b)
rd,rh,rl=patch('Roboto_Dialogue'),patch('Orbitals-Regular_Font'),patch('Orbitals-Light_Font')
droid=BF.d[:BF.at]+body+b'\0'*(BF.cap-len(body))+BF.d[BF.at+BF.cap:];assert len(droid)==len(BF.d)
T=BF.T;o=T.B+'/split_ar/Orbitals/Content/Paks';os.makedirs(o,exist_ok=True)
src=Pak(T.B+'/final_ar/Orbitals/Content/Paks/Orbitals-Switch2_P.pak');U='Orbitals/Content/Orbitals/UI/Fonts/Fonts_kr/NotoSansKR-'
files={n:read(src,n) for n in src.files};files[U+'SemiBold.ufont']=ST.face;files[U+'Black.ufont']=heavy;files[U+'Bold.ufont']=body
files.update({n:struct.pack('<i',len(d))+d for n,d in files.items() if n.endswith('.ufont')})   # cooked .ufont = int32 length + font
game=Pak(PAK);assert all(n in game.files for n in files),[n for n in files if n not in game.files]
write(o+'/Orbitals-Switch2_P.pak',files);q=Pak(o+'/Orbitals-Switch2_P.pak');assert all(read(q,n)==d for n,d in files.items()) and check_hash(q)==(len(files),)*2
CH=[(BF.io.ids[BF.i],droid),(ST.io.ids[ST.i1],ST.b),(ST.io.ids[ST.i2],ST.u),rd,rh,rl];BF.container(o+'/Orbitals-Switch2_P',CH)
print('split_ar',name,'heavy',len(heavy),'body',len(body),{x:os.path.getsize(o+'/'+x) for x in os.listdir(o)})
