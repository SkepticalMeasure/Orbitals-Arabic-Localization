import sys
from iostore import Io
from zenpkg import *
io=Io()
for w in sys.argv[2:]:
    ks=[x for x in io.files if x.endswith('/'+w+'.uasset')];print(ks);d=io.read(io.files[ks[0]]);open('../work/sub/'+w,'wb').write(d)
    p=Pkg(d);print('\n==',w,len(d),'hs',p.hs,'flags',hex(p.flags),p.off);print(p.nm)
    a=p.off[6];print('pkgs',names(d,a)[0])
    for i,e in enumerate(p.exp):print(i,e['name'],e['off'],e['size'],'cls %x'%e['cls']);print('   ',d[p.hs+e['off']:p.hs+e['off']+min(e['size'],int(sys.argv[1]))].hex())
