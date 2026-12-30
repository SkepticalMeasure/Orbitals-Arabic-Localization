"""Find code references to addresses in the NSO (ADRP pairs). Read-only analysis."""
import struct,os,array
import sys,numpy as np
b=open(r'G:\Games\Orbitals\OrbitalsPCRecomp-0.2.1\games\Orbitals\Orbitals_data\exefs\main','rb').read()
fl,=struct.unpack_from('<I',b,0xc);S=[]
def seg(k):
    from nsostr import lz4
    fo,mo,ds=struct.unpack_from('<III',b,0x10+16*k);cs,=struct.unpack_from('<I',b,0x60+4*k);P=f'../work/nso{k}.bin'
    if not os.path.exists(P):
        s=b[fo:fo+cs];d=lz4(s,ds) if fl>>k&1 else s;assert len(d)==ds;open(P,'wb').write(d)
    return mo,open(P,'rb').read()
if __name__=='__main__' and sys.argv[1:2]==['seg']:seg(int(sys.argv[2]));raise SystemExit
S=[seg(k) for k in range(3)]
bss,=struct.unpack_from('<I',b,0x3c)
T0,T=S[0];W=np.frombuffer(T[:len(T)//4*4],'<u4')
_i=np.nonzero((W&0x9f000000)==0x90000000)[0];_w=W[_i].astype(np.int64)
_imm=((_w>>5&0x7ffff)<<2)|(_w>>29&3);_imm=np.where(_imm&0x100000,_imm-0x200000,_imm);_pg=((T0+_i*4)&~0xfff)+(_imm<<12);_rd=_w&31
def refs(addr,span=8):
    '''(pc, kind) of ADRP+ADD / ADRP+LDR/STR that form addr'''
    out=[]
    for i,r in zip(_i[_pg==(addr&~0xfff)],_rd[_pg==(addr&~0xfff)]):
        for j in range(i+1,min(i+1+span,len(W))):
            w=int(W[j])
            if (w>>5&31)!=r:continue
            lo=addr&0xfff
            if (w&0xffc00000)==0x91000000 and (w>>10&0xfff)==lo:out.append((T0+int(i)*4,T0+j*4,'ADD x%d'%(w&31)));break
            if (w&0x3b000000)==0x39000000:
                sz=w>>30
                if (w>>10&0xfff)<<sz==lo:out.append((T0+int(i)*4,T0+j*4,('LDR' if w>>22&3 else 'STR')+str(8<<sz)+' r%d'%(w&31)));break
    return out
def straddr(t,enc='utf-16le'):
    m,d=S[1];i=d.find(t.encode(enc)+b'\0\0');return m+i
if __name__=='__main__':
    print([(hex(m),len(d)) for m,d in S],'bss',bss)

    for n in sys.argv[1:]:
        a=straddr(n);print(n,hex(a),[(hex(p),hex(q),k) for p,q,k in refs(a)])
