"""Read-only IoStore (.utoc/.ucas) reader for unencrypted containers."""
import struct
from orbpak import oodle
from paths import IO_BASE as BASE
from pakls import fstr
class Io:
    def __init__(s,base=BASE):
        b=open(base+'.utoc','rb').read();hs,n,cb,_,mc,ml,s.bs,ds=struct.unpack_from('<8I',b,20);assert not b[80]&2
        ph,=struct.unpack_from('<I',b,84);nh,=struct.unpack_from('<I',b,96);o=hs
        s.ids=[b[o+12*i:o+12*i+12] for i in range(n)];o+=12*n
        s.ol=[(int.from_bytes(b[o+10*i:o+10*i+5],'big'),int.from_bytes(b[o+10*i+5:o+10*i+10],'big')) for i in range(n)];o+=10*n
        o+=4*ph+4*nh;s.cb=[b[o+12*i:o+12*i+12] for i in range(cb)];o+=12*cb
        s.meth=['']+[b[o+ml*i:o+ml*i+ml].rstrip(b'\0').decode() for i in range(mc)];o+=ml*mc
        d=b[o:o+ds];mount,q=fstr(d,0);k,=struct.unpack_from('<I',d,q);q+=4
        D=[struct.unpack_from('<4I',d,q+16*i) for i in range(k)];q+=16*k;k,=struct.unpack_from('<I',d,q);q+=4
        F=[struct.unpack_from('<3I',d,q+12*i) for i in range(k)];q+=12*k;k,=struct.unpack_from('<I',d,q);q+=4;ST=[]
        for _ in range(k): t,q=fstr(d,q);ST.append(t)
        s.files={};N=0xffffffff;st=[(0,mount)]
        while st:
            i,path=st.pop();_,c,_,f=D[i]
            while f!=N: nm,f2,u=F[f];s.files[path+ST[nm]]=u;f=f2
            while c!=N: st.append((c,path+ST[D[c][0]]+'/'));c=D[c][2]
        s.f=open(base+'.ucas','rb')
    def read(s,i,limit=None):
        off,ln=s.ol[i];ln=min(ln,limit) if limit else ln;a=off//s.bs;z=(off+ln-1)//s.bs;out=b''
        for k in range(a,z+1):
            c=s.cb[k];o=int.from_bytes(c[:5],'little');cs=int.from_bytes(c[5:8],'little');us=int.from_bytes(c[8:11],'little')
            s.f.seek(o);r=s.f.read(cs);out+=oodle(r,us) if c[11] else r[:us]
        return out[off%s.bs:off%s.bs+ln]
