"""UE pak v11: read entries (Oodle via the recomp's own ooz decoder), write small uncompressed patch paks."""
import ctypes,hashlib,struct,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from pakls import Pak,fstr
from paths import GAME as _GAME, PAK, DLL
GAME=str(_GAME)
_d=None
def oodle(src,n):
    global _d
    if _d is None:
        _d=ctypes.CDLL(DLL).OodleLZ_Decompress;_d.restype=ctypes.c_ssize_t
        P,S,I=ctypes.c_void_p,ctypes.c_ssize_t,ctypes.c_int
        _d.argtypes=[P,S,P,S,I,I,I,P,S,P,P,P,S,I]
    out=ctypes.create_string_buffer(n+64)
    r=_d(src,len(src),out,n,1,0,0,None,0,None,None,None,0,3)
    if r!=n: raise ValueError(f'oodle {r}!={n}')
    return out.raw[:n]
def read(pak,name):
    e=pak.files[name];f=pak.f;f.seek(e['off'])
    _,sz,un,m=struct.unpack('<QQQI',f.read(28));sha=f.read(20);bl=[]
    assert (sz,un)==(e['size'],e['un']),'record mismatch'
    if m: n,=struct.unpack('<I',f.read(4));bl=[struct.unpack('<QQ',f.read(16)) for _ in range(n)]
    f.read(1);bs,=struct.unpack('<I',f.read(4))
    if not m: raw=f.read(sz);assert hashlib.sha1(raw).digest()==sha,'sha1';return raw
    out=b'';h=hashlib.sha1()
    for a,b in bl:
        f.seek(e['off']+a);c=f.read(b-a);h.update(c);n=min(bs,un-len(out))
        out+=c if len(c)==n else oodle(c,n)
    if h.digest()!=sha: print('note: sha1 over blocks differs for',name)
    return out
def pathhash(p,seed):
    h=(0xcbf29ce484222325+seed)&(2**64-1)
    for c in p.lower().encode('utf-16le'): h=((h^c)*0x100000001b3)&(2**64-1)
    return h
def S(s): b=s.encode('ascii')+b'\0';return struct.pack('<i',len(b))+b
def write(path,files,seed=0x4F524241):
    body=b'';enc=b'';eo={}
    for n,d in sorted(files.items()):
        off=len(body);sha=hashlib.sha1(d).digest()
        body+=struct.pack('<QQQI',0,len(d),len(d),0)+sha+b'\0'+struct.pack('<I',0)+d
        eo[n]=len(enc);enc+=struct.pack('<III',0xE0000000,off,len(d))
    phi=struct.pack('<I',len(files))+b''.join(struct.pack('<Qi',pathhash(n,seed),eo[n]) for n in eo)
    dirs={'/':{}}
    for n in eo:
        parts=n.split('/')
        for i in range(1,len(parts)): dirs.setdefault('/'.join(parts[:i])+'/',{})
        dirs['/'.join(parts[:-1])+'/'][parts[-1]]=eo[n]
    fdi=struct.pack('<I',len(dirs))
    for d,fs in sorted(dirs.items()):
        fdi+=S(d)+struct.pack('<I',len(fs))+b''.join(S(f)+struct.pack('<i',o) for f,o in fs.items())
    phi+=fdi   # filled pruned directory index, like the original
    def prim(po,fo):
        return (S('../../../')+struct.pack('<IQ',len(files),seed)+struct.pack('<IQQ',1,po,len(phi))+hashlib.sha1(phi).digest()
          +struct.pack('<IQQ',1,fo,len(fdi))+hashlib.sha1(fdi).digest()+struct.pack('<I',len(enc))+enc+struct.pack('<I',0))
    L=len(prim(0,0));io=len(body);idx=prim(io+L,io+L+len(phi))
    foot=b'\0'*17+struct.pack('<IIQQ',0x5A6F12E1,11,io,L)+hashlib.sha1(idx).digest()+b'\0'*160
    open(path,'wb').write(body+idx+phi+fdi+foot)
def check_hash(pak):
    """our path hash must reproduce the original pak's own path hash index"""
    pak.f.seek(pak.ioff);b=pak.f.read(pak.isz);_,o=fstr(b,0);o+=12
    has,po,ps=struct.unpack_from('<IQQ',b,o);assert has
    pak.f.seek(po);h=pak.f.read(ps);n,=struct.unpack_from('<I',h,0)
    want={struct.unpack_from('<Q',h,4+12*i)[0] for i in range(n)}
    got={pathhash(k,pak.seed) for k in pak.files}
    return len(want),len(want&got)
def rebuild(src,dst,files):
    """copy of the original pak with some entries' data replaced (new data appended, index re-pointed)"""
    import shutil
    p=Pak(src);f=p.f;f.seek(p.ioff);b=f.read(p.isz);_,o=fstr(b,0);o0=o+12
    _,po,ps=struct.unpack_from('<IQQ',b,o0);_,fo,fs=struct.unpack_from('<IQQ',b,o0+40);en,=struct.unpack_from('<I',b,o0+80)
    enc=bytearray(b[o0+84:o0+84+en]);f.seek(po);phi=bytearray(f.read(ps));f.seek(fo);fdi=bytearray(f.read(fs))
    f.seek(0);data=bytearray(f.read(p.ioff));new={}
    for n,d in files.items():
        while len(data)%16:data+=b'\0'
        off=len(data);data+=struct.pack('<QQQI',0,len(d),len(d),0)+hashlib.sha1(d).digest()+b'\0'+struct.pack('<I',0)+d
        new[n]=len(enc);enc+=struct.pack('<III',0xE0000000,off,len(d))
    n,=struct.unpack_from('<I',phi);hs={pathhash(k,p.seed):v for k,v in new.items()};hit=0
    for i in range(n):
        h,=struct.unpack_from('<Q',phi,4+12*i)
        if h in hs: struct.pack_into('<i',phi,12+12*i,hs[h]);hit+=1
    assert hit==len(files)
    def fix(t,o):
        c=0;nd,=struct.unpack_from('<I',t,o);o+=4
        for _ in range(nd):
            dn,o=fstr(t,o);nf,=struct.unpack_from('<I',t,o);o+=4
            for _ in range(nf):
                fn,o=fstr(t,o);k=(dn+fn).lstrip('/')
                if k in new: struct.pack_into('<i',t,o,new[k]);c+=1
                o+=4
        return c
    assert fix(fdi,0)==len(files);print('pruned hits',fix(phi,4+12*n))
    def prim(a,c): return (b[:o0]+struct.pack('<IQQ',1,a,len(phi))+hashlib.sha1(phi).digest()+struct.pack('<IQQ',1,c,len(fdi))+hashlib.sha1(fdi).digest()+struct.pack('<I',len(enc))+bytes(enc)+b[o0+84+en:])
    L=len(prim(0,0));io=len(data);idx=prim(io+L,io+L+len(phi));f.seek(-160,2);meth=f.read(160)
    with open(dst,'wb') as g: g.write(data);g.write(idx);g.write(phi);g.write(fdi);g.write(b'\0'*17+struct.pack('<IIQQ',0x5A6F12E1,11,io,L)+hashlib.sha1(idx).digest()+meth)
