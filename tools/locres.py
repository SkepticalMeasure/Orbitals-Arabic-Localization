"""Byte-exact .locres (v1-3) parse/build."""
import struct
from pakls import fstr
MAGIC=bytes.fromhex('0e147475674a03fc4a15909dc3377f1b')
def rs(b,o):
    n,=struct.unpack_from('<i',b,o)
    s,o2=fstr(b,o);return (s,n<0),o2
def ws(s):
    s,wide=s
    if not s and not wide:return struct.pack('<i',0)
    if wide or not s.isascii(): d=(s+'\0').encode('utf-16le');return struct.pack('<i',-(len(d)//2))+d
    d=s.encode('latin1')+b'\0';return struct.pack('<i',len(d))+d
def parse(b):
    assert b[:16]==MAGIC;v=b[16];so,=struct.unpack_from('<q',b,17);o=25
    r=dict(ver=v,ns=[],strs=[])
    if v>=2:r['n'],=struct.unpack_from('<I',b,o);o+=4
    c,=struct.unpack_from('<I',b,o);o+=4
    for _ in range(c):
        h=None
        if v>=2:h,=struct.unpack_from('<I',b,o);o+=4
        name,o=rs(b,o);k,=struct.unpack_from('<I',b,o);o+=4;ks=[]
        for _ in range(k):
            kh=None
            if v>=2:kh,=struct.unpack_from('<I',b,o);o+=4
            kn,o=rs(b,o);sh,i=struct.unpack_from('<Ii',b,o);o+=8;ks.append((kh,kn,sh,i))
        r['ns'].append((h,name,ks))
    assert o==so;c,=struct.unpack_from('<I',b,o);o+=4
    for _ in range(c):
        s,o=rs(b,o);ref=None
        if v>=2:ref,=struct.unpack_from('<i',b,o);o+=4
        r['strs'].append((s,ref))
    assert o==len(b);return r
def build(r):
    v=r['ver'];q=b''
    if v>=2:q+=struct.pack('<I',r['n'])
    q+=struct.pack('<I',len(r['ns']))
    for h,n,ks in r['ns']:
        if v>=2:q+=struct.pack('<I',h)
        q+=ws(n)+struct.pack('<I',len(ks))
        for kh,kn,sh,i in ks:
            if v>=2:q+=struct.pack('<I',kh)
            q+=ws(kn)+struct.pack('<Ii',sh,i)
    t=struct.pack('<I',len(r['strs']))
    for s,ref in r['strs']:
        t+=ws(s)+(struct.pack('<i',ref) if v>=2 else b'')
    return MAGIC+bytes([v])+struct.pack('<q',25+len(q))+q+t
