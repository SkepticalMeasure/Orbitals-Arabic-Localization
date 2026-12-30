# tour.sh "<checkpoint>" ... : at each checkpoint both players walk, jump, look and press X; one contact sheet per checkpoint in work/tour/
cd /g/AI/projects/OrbitalsArabic/tools; mkdir -p ../work/tour; : > ../work/tour/log.txt
for c in "$@"; do n=$(echo "$c"|tr ' /' '__'); PAD=1 T=600 bash go.sh "$c"
 S(){ python stick.py "$1" "$1" $2; }
 bash shots.sh ../work/tour/t1.png "--" "" 1 "--" "" 5; S "0 90" 2.5
 bash shots.sh ../work/tour/t2.png "0:4/150" "0:4/150" 2 "0:400/120" "" 2 "0:2/120" "" 2; S "50 90" 2.5; python live.py press "0:2/150" "0:2/150"; S "0 90" 2
 bash shots.sh ../work/tour/t3.png "0:4/150" "0:4/150" 2; S "-60 90 -40 0" 3
 bash shots.sh ../work/tour/t4.png "0:4/150" "0:4/150" 2 "--" "" 4
 R=$(cat ../testrun/current.txt); kill=$(tasklist //FI "PID eq $(cat "$R/pid.txt")" | grep -c Orbitals); echo "$c alive=$kill break=$(grep -aciE 'svcBreak|fatal error' "$R/console.log")" >> ../work/tour/log.txt
 python - "$n" <<'P'
import sys
from PIL import Image
l=[]
for i in(1,2,3,4):
    m=Image.open(f'../work/tour/t{i}.png');l+=[m.crop((x*960,y*540,x*960+960,y*540+540)) for y in range(m.height//540) for x in(0,1)]
l=[m for m in l if max(b for a,b in m.getextrema())>12][:8]
s=Image.new('RGB',(1920,540*((len(l)+1)//2)))
for i,m in enumerate(l):s.paste(m,(i%2*960,i//2*540))
s.save(f'../work/tour/{sys.argv[1]}.png')
P
 taskkill //PID $(cat "$R/pid.txt") //T //F >/dev/null; sleep 3
done; echo finished >> ../work/tour/log.txt
