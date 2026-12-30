"""List HorizontalBoxes that will mirror but whose slot stretches them (HAlign Fill) with only auto-sized children: Unreal leaves the spare width on the right in RTL."""
import struct
from wtree import load,body
import rtl_widgets as r
HB=0x31bb3dd
ORDER={0xde67c823:('S','P','H','V'),0x3c488039:('S','P','H','V'),0x72983d24:('P','H','V'),0xe2182c0f:('P','H','V'),0x172ecf55:('P','H','V'),0x8de93174:('P','H','V')}
DEF={0xde67c823:0,0x3c488039:0,0x72983d24:1,0xe2182c0f:0,0x172ecf55:2,0x8de93174:0}   # engine default HAlign (0 fill 1 left 2 centre 3 right)
def slotvals(b,cl):
    order=ORDER[cl];f,o=r.frags(b);zn=sum(n for _,n,z in f if z);ml=0 if not zn else 1 if zn<=8 else 2 if zn<=16 else (zn+31)//32*4
    mask=int.from_bytes(b[o:o+ml],'little');o+=ml;zi=0;v={}
    for s,n,z in f:
        for i in range(s,s+n):
            zero=0
            if z:zero=mask>>zi&1;zi+=1
            if i>=len(order):return v
            t=order[i]
            if zero:v[t]=0;continue
            if t in'HV':v[t]=b[o];o+=1
            elif t in'PS':
                g,l=r.frags(b[o:]);gz=sum(n for _,n,z in g if z);m2=0 if not gz else 1;mk=b[o+l] if m2 else 0;o+=l+m2;q=0;vals={}
                for s2,n2,z2 in g:
                    for k in range(s2,s2+n2):
                        zz=0
                        if z2:zz=mk>>q&1;q+=1
                        if zz:vals[k]=0
                        elif t=='S' and k==1:vals[k]=b[o];o+=1
                        else:vals[k]=struct.unpack_from('<f',b,o)[0];o+=4
                v[t]=vals
    return v
def scan(w,node,skip=()):
    k,_,d,p=load(w);n=len(p.exp);par={};kids={}
    for i,e in enumerate(p.exp):
        cl=e['cls']&0xffffffff
        if 'Slot' in e['name'] and e['size']>=12:
            a,c,z=struct.unpack('<iii',body(d,p,i)[-12:])
            if z==0 and 0<a<=n and 0<c<=n:par[c-1]=(a-1,i);kids.setdefault(a-1,[]).append((c-1,i))
    if node is None:
        t=body(d,p,next(i for i,e in enumerate(p.exp) if e['name']=='WidgetTree'));root=struct.unpack_from('<i',t,2)[0]-1
    else:root=[i for i,e in enumerate(p.exp) if e['name']==node][0]
    out=[]
    def go(i):
        if p.exp[i]['name'] in skip:return
        if p.exp[i]['cls']&0xffffffff==HB and i in par and i in kids:
            s=par[i][1];sc=p.exp[s]['cls']&0xffffffff
            if sc not in ORDER:out.append((w,p.exp[i]['name'],'slot?',hex(sc)))
            else:
                v=slotvals(body(d,p,s),sc);h=v.get('H',DEF[sc]);sz=v.get('S',{})
                fill=[p.exp[c]['name'] for c,cs in kids[i] if slotvals(body(d,p,cs),0xde67c823).get('S',{}).get(1,0)==1]
                if h==0 and not fill:out.append((w,p.exp[i]['name'],p.exp[s]['name'],hex(sc),v,len(kids[i]),body(d,p,s).hex()))
        for c,_ in kids.get(i,[]):go(c)
    go(root);return out
if __name__=='__main__':
    skip={}
    for w,n in r.LTR:skip.setdefault(w,set()).add(n)
    for w,n in r.CULTURE:
        for x in scan(w,n,skip.get(w,())):print(*x)
