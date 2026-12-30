# launch the isolated game with build $1 and record the opening cinematic at full size
cd /g/AI/projects/OrbitalsArabic/tools/dev
LIVE=1 SAVE=new GLANG=1 T=1200 python -B run_test.py $1 0 0 "0:0" > ../../testrun/last.log 2>&1 &
sleep 44
python -B live.py press "0:1,21000:1,25500:1,31500:1,37500:8000/150,38100:8000/150,39000:1,42500:1,48000:1000/150,49300:1" "27000:1,48000:4000/150,50300:1"
sleep 51
FULL=1 python -B live.py cap ${2:-215} 1.3 ../../work/cine_all.png 8 > ../../work/cine.log 2>&1
wait
