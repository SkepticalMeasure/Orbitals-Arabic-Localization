"""Property order of native UE classes, read from the engine's reflection tables (needed for unversioned assets)."""
import sys,struct,json
from nsoref import S
m1,ro=S[1];m2,da=S[2];Q=lambda a:struct.unpack_from('<Q',da,a-m2)[0] if m2<=a<=m2+len(da)-8 else 0
def cs(a):
    if not m1<=a<m1+len(ro):return None
    s=ro[a-m1:a-m1+90].split(b'\0')[0]
    return s.decode() if s and s.replace(b'_',b'a').isalnum() and s.isascii() else None
def ptrs(v):
    p=struct.pack('<Q',v);i=-1;o=[]
    while (i:=da.find(p,i+1))>=0:
        if i%8==0:o.append(m2+i)
    return o
def props(name):
    '''all property arrays that contain a property called name'''
    out=[];i=-1;b=name.encode()+b'\0'
    while (i:=ro.find(b,i+1))>=0:
        for pp in ptrs(m1+i):                      # param struct (name pointer first)
            for ar in ptrs(pp):
                a=ar
                while cs(Q(Q(a-8))):a-=8
                l=[]
                while (n:=cs(Q(Q(a)))):l.append((n,Q(a)));a+=8
                if len(l)>1:out.append(l)
    return out
if __name__=='__main__':
    for n in sys.argv[1:]:
        for l in props(n):print(n,len(l),[x for x,_ in l])
