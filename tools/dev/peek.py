"""peek.py <from s> <to s> <out>: crops of the subtitle band of the latest recording, skipping repeats"""
import sys,glob,os
from PIL import Image,ImageChops,ImageDraw,ImageStat
R=open(r'G:\AI\projects\OrbitalsArabic\testrun\current.txt').read().strip();a,b=map(float,sys.argv[1:3])
fs=[f for f in glob.glob(R+'/shots/*.*') if os.path.getmtime(f)>os.path.getmtime(R+'/input.txt') and a<=float(os.path.basename(f)[:7])<b]
o=[];last=None
for f in sorted(fs):
    try:i=Image.open(f).convert('RGB').resize((960,540))
    except Exception:continue
    c=i.crop((130,400,830,540))
    # yellow subtitle pixels only
    m=c.convert('HSV');h,s,v=m.split();y=ImageChops.multiply(ImageChops.multiply(h.point(lambda p:255 if 28<=p<=46 else 0),s.point(lambda p:255 if p>90 else 0)),v.point(lambda p:255 if p>150 else 0))
    if last is not None and ImageStat.Stat(ImageChops.difference(y,last)).mean[0]<0.25: continue
    last=y;ImageDraw.Draw(c).text((3,3),os.path.basename(f)[:7],fill='red');o.append(c)
s=Image.new('RGB',(1400,140*((len(o)+1)//2)))
for k,c in enumerate(o): s.paste(c,(k%2*700,k//2*140))
s.save(sys.argv[3]);print(len(fs),'frames',len(o),'shown')
