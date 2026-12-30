"""Read-only UE pak v11 reader: list entries with compression info."""
import struct,sys
def fstr(b,o):
    n,=struct.unpack_from('<i',b,o);o+=4
    if n<0: return b[o:o-2*n].decode('utf-16le').rstrip('\0'),o-2*n
    return b[o:o+n].decode('latin1').rstrip('\0'),o+n
class Pak:
    def __init__(s,p):
        s.f=open(p,'rb');s.f.seek(0,2);size=s.f.tell();s.f.seek(size-221);t=s.f.read()
        assert t[17:21]==bytes.fromhex('e1126f5a'),'footer'
        s.ver,s.ioff,s.isz=struct.unpack_from('<IQQ',t,21)
        s.methods=[t[61+32*i:93+32*i].rstrip(b'\0').decode() for i in range(5)]
        s.f.seek(s.ioff);b=s.f.read(s.isz)
        s.mount,o=fstr(b,0);s.count,s.seed=struct.unpack_from('<IQ',b,o);o+=12
        h,=struct.unpack_from('<I',b,o);o+=4
        if h:o+=36
        h,=struct.unpack_from('<I',b,o);o+=4
        do,ds=struct.unpack_from('<QQ',b,o);o+=36
        n,=struct.unpack_from('<I',b,o);o+=4
        enc=b[o:o+n];s.f.seek(do);d=s.f.read(ds);o=0;s.files={}
        nd,=struct.unpack_from('<I',d,o);o+=4
        for _ in range(nd):
            dn,o=fstr(d,o);nf,=struct.unpack_from('<I',d,o);o+=4
            for _ in range(nf):
                fn,o=fstr(d,o);e,=struct.unpack_from('<i',d,o);o+=4
                if e>=0:s.files[(dn+fn).lstrip('/')]=s.dec(enc,e)
    def dec(s,b,o):
        fl,=struct.unpack_from('<I',b,o);o+=4
        bs=fl&0x3f
        if bs==0x3f: bs,=struct.unpack_from('<I',b,o);o+=4
        else: bs<<=11
        def rd(bit):
            nonlocal o
            if fl>>bit&1: v,=struct.unpack_from('<I',b,o);o+=4
            else: v,=struct.unpack_from('<Q',b,o);o+=8
            return v
        off=rd(31);un=rd(30);m=fl>>23&0x3f;sz=rd(29) if m else un
        return dict(off=off,un=un,size=sz,method=s.methods[m-1] if m else '',enc=fl>>22&1,blocks=fl>>6&0xffff,bs=bs)
if __name__=='__main__':
    p=Pak(sys.argv[1]);print('ver',p.ver,'mount',p.mount,'n',p.count,'methods',p.methods)
    for k,v in p.files.items():
        if len(sys.argv)<3 or sys.argv[2].lower() in k.lower():print(k,v)
