"""Zen (IoStore) package header reader, UE5.x"""
import struct
def names(d,o):
    n,=struct.unpack_from('<I',d,o)
    if not n:return [],o+4
    nb,_=struct.unpack_from('<IQ',d,o+4);p=o+16+8*n;h=p;p+=2*n;out=[]
    for i in range(n):
        a,b=d[h+2*i],d[h+2*i+1];w=a&128;l=((a&127)<<8)|b
        if w:
            p+=p&1;out.append(d[p:p+2*l].decode('utf-16le'));p+=2*l
        else:out.append(d[p:p+l].decode('latin1'));p+=l
    return out,p
class Pkg:
    def __init__(s,d):
        s.d=d;s.hv,s.hs=struct.unpack_from('<II',d,0);s.name=struct.unpack_from('<II',d,8);s.flags,s.chs=struct.unpack_from('<II',d,16)
        s.off=struct.unpack_from('<7i',d,24)
        # find name map start: after optional versioning
        for o in (60,52,48,44):
            try:
                n,e=names(d,o)
                if n and all(x.isprintable() for x in n):s.nm,s.nmo,s.nme=n,o,e;break
            except Exception:pass
        s.off=struct.unpack_from('<%di'%((s.nmo-24)//4),d,24)
        ih,im,ex,eb=s.off[:4];s.imp=[struct.unpack_from('<Q',d,im+8*i)[0] for i in range((ex-im)//8)]
        s.exp=[]
        for i in range((eb-ex)//72):
            o=ex+72*i;a,b=struct.unpack_from('<QQ',d,o);nmi,nn=struct.unpack_from('<II',d,o+16);outer,cls,sup,tpl=struct.unpack_from('<4Q',d,o+24);s.exp.append(dict(o=o,off=a,size=b,name=s.nm[nmi]+('_%d'%(nn-1) if nn else ''),outer=outer,cls=cls,sup=sup,tpl=tpl))
