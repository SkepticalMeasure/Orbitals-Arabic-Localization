"""live.py press "<P1>" "<P2>" | cap <seconds> <interval> <sheet.png> [cols]"""
import sys,time,os,glob
from PIL import Image,ImageDraw
R=open(r'G:\AI\projects\OrbitalsArabic\testrun\current.txt').read().strip()
def press(a,b):
    f=R+'/input.txt';n=int(time.time());open(f+'.t','w',newline='\n').write(f'{n}\n{a or "0:0"}\n{b or "0:0"}\n');os.replace(f+'.t',f)
def cap(sec,iv,out,cols=3):
    t0=time.time();fs=[]
    while time.time()-t0<sec:
        t=time.time();n=f'{R}/shots/{t-t0:07.2f}_{int(t)}.png';q=R+'/shot.req'
        open(q+'.t','w').write(n);os.replace(q+'.t',q)
        while os.path.exists(q) and time.time()-t<5: time.sleep(.02)
        time.sleep(max(.12,iv-(time.time()-t)));fs.append(n)
    ims=[]
    for f in fs:
        try:
            i=Image.open(f).convert('RGB')
            if os.environ.get('FULL'): os.makedirs(R+'/full',exist_ok=True);i.save(R+'/full/'+os.path.basename(f)[:-4]+'.jpg',quality=93)
            i=i.resize((960,540));i.save(f[:-4]+'.jpg',quality=88);os.remove(f);ims.append((f,i))
        except Exception as e: print('skip',e)
    W,H=(960,540) if len(ims)==1 else (640,360);c=min(cols,len(ims));s=Image.new('RGB',(W*c,H*((len(ims)+c-1)//c)))
    for k,(f,i) in enumerate(ims):
        i=i.resize((W,H));ImageDraw.Draw(i).text((4,4),os.path.basename(f)[:7],fill='red');s.paste(i,(k%c*W,k//c*H))
    s.save(out);print(len(ims),'shots')
if __name__=='__main__':
    if sys.argv[1]=='press': press(sys.argv[2],sys.argv[3] if len(sys.argv)>3 else '')
    else: cap(float(sys.argv[2]),float(sys.argv[3]),sys.argv[4],int(sys.argv[5]) if len(sys.argv)>5 else 3)
