"""Print a cooked widget's tree. wtree.py NAME [depth]"""
import sys,struct
from iostore import Io
from zenpkg import *
SLOT={0xde67c823:'HB',0x72983d24:'OV',0x3c488039:'VB',0xe2182c0f:'SZ',0x172ecf55:'SC',0x9e710a92:'CV',0x8de93174:'SW'}
io=Io()
def load(w):
    k=[x for x in io.files if x.endswith('/'+w+'.uasset')];assert len(k)==1,(w,k)
    d=io.read(io.files[k[0]]);return k[0],io.files[k[0]],d,Pkg(d)
def body(d,p,i):e=p.exp[i];return d[p.hs+e['off']:p.hs+e['off']+e['size']]
def tree(w,depth=9):
    k,_,d,p=load(w);n=len(p.exp);kids={};has=set()
    for i,e in enumerate(p.exp):
        if 'Slot' in e['name'] and e['size']>=12:
            b=body(d,p,i);a,c,z=struct.unpack('<iii',b[-12:])
            if z==0 and 0<a<=n and 0<c<=n:kids.setdefault(a-1,[]).append((i,c-1));has.add(c-1)
    r=next(i for i,e in enumerate(p.exp) if e['name']=='WidgetTree');rb=body(d,p,r);print('\n==',w,'exports',n,'tree',rb.hex())
    def show(i,l,s=None):
        b=body(d,p,i);print('  '*l+f"{i} {p.exp[i]['name']} cls {p.exp[i]['cls']&0xffffffff:x} {b[:40].hex()}"+(f"   slot {body(d,p,s)[:-12].hex()}" if s is not None else ''))
        if l<depth:
            o=[x for x in kids.get(i,[])]
            for s,c in o:show(c,l+1,s)
    root,=struct.unpack_from('<i',rb,2);
    if root<=0 or root>n:root=struct.unpack_from('<i',rb,len(rb)-8)[0]
    show(root-1,0)
if __name__=='__main__':
    for w in sys.argv[1:]:
        w,_,q=w.partition(':');tree(w,int(q or 9))
