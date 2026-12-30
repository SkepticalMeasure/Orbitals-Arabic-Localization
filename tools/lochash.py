"""Key hash of .locres version 3 (CityHash64 over UTF-16, folded to 32 bits)."""
import struct
M=2**64-1;k0=0xc3a5c85c97cb3127;k1=0xb492b66fbe98f273;k2=0x9ae16a3b2f90404f
F=lambda s,o:struct.unpack_from('<Q',s,o)[0]
F4=lambda s,o:struct.unpack_from('<I',s,o)[0]
R=lambda v,n:v if n==0 else (v>>n|v<<(64-n))&M
S=lambda v:v^v>>47
B=lambda v:int.from_bytes(v.to_bytes(8,'little'),'big')
def h16(u,v,m=0x9ddfea08eb382d69):
    a=S((u^v)*m&M)&M;a^=0;b=(v^a)*m&M;b=S(b);return b*m&M
def l16(s):
    n=len(s)
    if n>=8:
        m=(k2+n*2)&M;a=(F(s,0)+k2)&M;b=F(s,n-8);c=(R(b,37)*m+a)&M;d=(R(a,25)+b)*m&M;return h16(c,d,m)
    if n>=4:m=(k2+n*2)&M;return h16((n+(F4(s,0)<<3))&M,F4(s,n-4),m)
    if n>0:y=s[0]+(s[n>>1]<<8);z=n+(s[n-1]<<2);return S(y*k2&M^z*k0&M)*k2&M
    return k2
def l32(s):
    n=len(s);m=(k2+n*2)&M;a=F(s,0)*k1&M;b=F(s,8);c=F(s,n-8)*m&M;d=F(s,n-16)*k2&M
    return h16((R((a+b)&M,43)+R(c,30)+d)&M,(a+R((b+k2)&M,18)+c)&M,m)
def l64(s):
    n=len(s);m=(k2+n*2)&M;a=F(s,0)*k2&M;b=F(s,8);c=F(s,n-24);d=F(s,n-32);e=F(s,16)*k2&M;f=F(s,24)*9&M;g=F(s,n-8);h=F(s,n-16)*m&M
    u=(R((a+g)&M,43)+(R(b,30)+c)*9)&M;v=(((a+g)&M^d)+f+1)&M;w=(B((u+v)*m&M)+h)&M;x=(R((e+f)&M,42)+c)&M;y=((B((v+w)*m&M)+g)*m)&M;z=(e+f+c)&M
    a=(B(((x+z)*m+y)&M)+b)&M;b=S(((z+a)*m+d+h)&M)*m&M;return (b+x)&M
def w32(w,x,y,z,a,b):
    a=(a+w)&M;b=R((b+a+z)&M,21);c=a;a=(a+x+y)&M;b=(b+R(a,44))&M;return (a+z)&M,(b+c)&M
W=lambda s,o,a,b:w32(F(s,o),F(s,o+8),F(s,o+16),F(s,o+24),a&M,b&M)
def city(s):
    n=len(s)
    if n<=16:return l16(s)
    if n<=32:return l32(s)
    if n<=64:return l64(s)
    x=F(s,n-40);y=(F(s,n-16)+F(s,n-56))&M;z=h16((F(s,n-48)+n)&M,F(s,n-24));v=W(s,n-64,n,z);w=W(s,n-32,y+k1,x);x=(x*k1+F(s,0))&M;o=0;n=(n-1)&~63
    while n:
        x=R((x+y+v[0]+F(s,o+8))&M,37)*k1&M;y=R((y+v[1]+F(s,o+48))&M,42)*k1&M;x^=w[1];y=(y+v[0]+F(s,o+40))&M;z=R((z+w[0])&M,33)*k1&M
        v=W(s,o,v[1]*k1,x+w[0]);w=W(s,o+32,z+w[1],y+F(s,o+16));z,x=x,z;o+=64;n-=64
    return h16((h16(v[0],w[0])+S(y)*k1+z)&M,(h16(v[1],w[1])+x)&M)
def key(s):
    h=city(s.encode('utf-16le'));return ((h&0xffffffff)+(h>>32)*23)&0xffffffff
_CRC_T=[0]*256
for _i in range(256):
    _c=_i
    for _ in range(8):_c=_c>>1^(0xEDB88320 if _c&1 else 0)
    _CRC_T[_i]=_c
def crc(s):
    """FCrc::StrCrc32: every UTF-16 code unit hashed as 4 little-endian bytes."""
    raw=s.encode('utf-16le')
    vals=struct.unpack('<%dH'%(len(raw)//2),raw) if raw else ()
    c=0xffffffff
    for ch in vals:
        for k in range(4):c=c>>8^_CRC_T[(c^(ch>>8*k&255))&255]
    return c^0xffffffff
if __name__=='__main__':
    from pakls import Pak;from orbpak import PAK,read;import locres
    r=locres.parse(read(Pak(PAK),'Orbitals/Content/Localization/Game/en-US/Game.locres'));A=[(n[0],h) for h,n,_ in r['ns']]+[(k[0],h) for _,_,ks in r['ns'] for h,k,_,_ in ks]
    bad=[(s,h) for s,h in A if key(s)!=h];print('keys',len(A),'wrong',len(bad),sorted({len(s)*2 for s,_ in bad})[:20],bad[:3])
