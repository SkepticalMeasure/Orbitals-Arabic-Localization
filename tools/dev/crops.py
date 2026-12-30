import sys,glob,os
from PIL import Image
R=open('../testrun/current.txt').read().strip();fs=sorted(glob.glob(R+'/full/*.jpg'));print(len(fs),Image.open(fs[0]).size)
# compare same scenes with old run
im=Image.new('RGB',(1300,170*len(sys.argv[1:])))
for k,t in enumerate(sys.argv[1:]):
    f=min(fs,key=lambda f:abs(float(os.path.basename(f)[:7])-float(t)));i=Image.open(f);W,H=i.size;s=W/1920
    im.paste(i.crop((int(310*s),int(880*s),int(1610*s),int(1050*s))).resize((1300,170)),(0,170*k))
im.save('../work/s.png')
