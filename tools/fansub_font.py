"""Font instancing and metric scaling helpers for Orbitals Arabic."""
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables.ttProgram import Program
import io,sys
def static(src,weight):
    from fontTools.varLib.instancer import instantiateVariableFont as inst
    t=TTFont(src)
    ax={a.axisTag:a.defaultValue for a in t['fvar'].axes}
    lim=next(a for a in t['fvar'].axes if a.axisTag=='wght')
    ax['wght']=min(weight,lim.maxValue)
    t=inst(t,ax)
    b=io.BytesIO();t.save(b);return b.getvalue()
def alef(f):
    p=BoundsPen(f.getGlyphSet());f.getGlyphSet()[f.getBestCmap()[0x627]].draw(p);return p.bounds[3]/f['head'].unitsPerEm
def walk(o,fn,seen):
    if id(o) in seen:return
    seen.add(id(o))
    if isinstance(o,(list,tuple)):
        for x in o:walk(x,fn,seen)
    elif isinstance(o,dict):
        for x in o.values():walk(x,fn,seen)
    elif hasattr(o,'__dict__'):
        if hasattr(o,'ensureDecompiled'):o.ensureDecompiled()
        fn(o)
        for x in list(o.__dict__.values()):walk(x,fn,seen)
def bolden(q,d):
    import math
    from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
    c=list(q.coordinates);out=[];a=0
    for e in q.endPtsOfContours:
        P=c[a:e+1];n=len(P);a=e+1
        for i in range(n):
            u=next((P[i-k] for k in range(1,n) if P[i-k]!=P[i]),None);v=next((P[(i+k)%n] for k in range(1,n) if P[(i+k)%n]!=P[i]),None)
            if u is None or v is None:out.append(P[i]);continue
            x,y=P[i];l1=math.hypot(x-u[0],y-u[1]);l2=math.hypot(v[0]-x,v[1]-y)
            n1=(-(y-u[1])/l1,(x-u[0])/l1);n2=(-(v[1]-y)/l2,(v[0]-x)/l2)   # left of travel = outside for TrueType winding
            m=max(.5,1+n1[0]*n2[0]+n1[1]*n2[1]);out.append((round(x+d*(n1[0]+n2[0])/m),round(y+d*(n1[1]+n2[1])/m)))
    q.coordinates=GlyphCoordinates(out)
def make(src,sx,s,bold=0,space=1):
    f=TTFont(src);upm=f['head'].unitsPerEm;X=sx*s;g=f['glyf']
    for n in g.keys():
        q=g[n]
        if q.isComposite():
            for c in q.components:c.x=round(c.x*X);c.y=round(c.y*s)
        elif q.numberOfContours>0:
            q.coordinates.scale((X,s));q.coordinates.toInt()
            if bold:bolden(q,bold)
        if hasattr(q,'program'):
            q.program=Program();q.program.fromBytecode(b'')
    for n in g.keys():g[n].recalcBounds(g)
    h=f['hmtx'].metrics
    for n,(a,l) in h.items():h[n]=(round(a*X),round(l*X))
    for u in(0x20,0xa0):
        n=f.getBestCmap().get(u)
        if n:h[n]=(round(h[n][0]*space),h[n][1])
    def fx(o):
        for k,v in list(o.__dict__.items()):
            if isinstance(v,int):
                if k in('XPlacement','XAdvance','XCoordinate'):setattr(o,k,round(v*X))
                elif k in('YPlacement','YAdvance','YCoordinate'):setattr(o,k,round(v*s))
    if 'GPOS' in f:walk(f['GPOS'].table,fx,set())
    for t in('fpgm','prep','cvt ','hdmx','VDMX','LTSH','DSIG','kern','gasp'):
        if t in f:del f[t]
    for t,ks in(('hhea',('ascent','descent','lineGap')),('OS/2',('sTypoAscender','sTypoDescender','sTypoLineGap','usWinAscent','usWinDescent'))):
        for k in ks:setattr(f[t],k,round(getattr(f[t],k)*s))
    x=io.BytesIO();f.save(x);return x.getvalue()
