import sys,glob
from PIL import Image,ImageDraw
fs=sorted(glob.glob(sys.argv[1]+'/shots/*.png'));print(len(fs),Image.open(fs[0]).size)
W,H,c=480,270,4;im=Image.new('RGB',(W*c,H*((len(fs)+c-1)//c)))
for i,f in enumerate(fs):
    t=Image.open(f).convert('RGB').resize((W,H));ImageDraw.Draw(t).text((4,4),f[-10:-4],fill='red');im.paste(t,(i%c*W,i//c*H))
im.save(sys.argv[2])
