# shots.sh <out> then pairs: "<P1>" "<P2>" <wait>  -> 2-col sheet, one frame after each step
cd /g/AI/projects/OrbitalsArabic/tools/dev; o=$1; shift; i=0; l=""
while [ $# -gt 0 ]; do [ "$1$2" = "--" ] || python -B live.py press "$1" "$2"; sleep $3; python -B live.py cap 1 1 ../../work/_$i.png 1 >/dev/null; l="$l ../../work/_$i.png"; i=$((i+1)); shift 3; done
python - $o $l <<'P'
import sys
from PIL import Image
o,*l=sys.argv[1:];n=len(l);s=Image.new('RGB',(1920,540*((n+1)//2)))
for i,f in enumerate(l):s.paste(Image.open(f).convert('RGB').resize((960,540)),(i%2*960,i//2*540))
s.save(o)
P
