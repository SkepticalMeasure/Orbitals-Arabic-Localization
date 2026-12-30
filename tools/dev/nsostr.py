"""Search strings in the NSO rodata (read-only, in memory). nsostr.py word..."""
import struct,sys,os
def lz4(s,n):
    try:
        import lz4.block;return lz4.block.decompress(s,uncompressed_size=n)
    except ImportError:pass
    o=bytearray();i=0;L=len(s)
    while i<L:
        t=s[i];i+=1;l=t>>4
        if l==15:
            while True:
                c=s[i];i+=1;l+=c
                if c!=255:break
        o+=s[i:i+l];i+=l
        if i>=L:break
        d=s[i]|s[i+1]<<8;i+=2;l=t&15
        if l==15:
            while True:
                c=s[i];i+=1;l+=c
                if c!=255:break
        l+=4;a=len(o)-d
        if d>=l:o+=o[a:a+l]
        else:
            p=o[a:];o+=(p*(l//d+1))[:l]
    return bytes(o)
if __name__=='__main__':
    P='../work/rodata.bin'
    if not os.path.exists(P):
        b=open(r'G:\Games\Orbitals\OrbitalsPCRecomp-0.2.1\games\Orbitals\Orbitals_data\exefs\main','rb').read();assert b[:4]==b'NSO0'
        fo,mo,ds=struct.unpack_from('<III',b,0x20);cs,=struct.unpack_from('<I',b,0x64);fl,=struct.unpack_from('<I',b,0xc);s=b[fo:fo+cs]
        open(P,'wb').write(lz4(s,ds) if fl&2 else s)
    d=open(P,'rb').read();print(len(d))
    for w in sys.argv[1:]:
        n=0
        for e in('utf-16le','ascii'):
            i=-1
            while n<6 and (i:=d.find(w.encode(e),i+1))>=0:
                k=2 if e!='ascii' else 1;a=i
                while a>k and d[a-k:a]!=b'\0'*k and i-a<300:a-=k
                z=i
                while d[z:z+k]!=b'\0'*k and z-i<400:z+=k
                print(w,'|',e,hex(a),d[a:z].decode(e,'replace')[:260]);n+=1
        if not n:print(w,'NOT FOUND')
