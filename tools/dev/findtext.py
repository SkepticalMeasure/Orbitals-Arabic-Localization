import sys
from iostore import Io
io=Io();W=[w for w in sys.argv[1:]]
for f,i in io.files.items():
    try:d=io.read(i)
    except Exception:continue
    for w in W:
        for e in('ascii','utf-16le'):
            b=w.encode(e);n=d.lower().count(b.lower())
            if n:
                p=d.lower().find(b.lower());print(f.split('Content/',1)[-1],w,n,d[max(0,p-90):p+len(b)+12])
