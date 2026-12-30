# go.sh "<checkpoint>": start the test copy there and leave it running
cd /g/AI/projects/OrbitalsArabic/tools/dev
(CKPT="$1|" CULT=${CULT:-ar-DZ} LIVE=1 SAVE=1 GLANG=1 T=${T:-1500} python -B run_test.py ${BUILD:-arabic} 0 0 "0:0" > ../../testrun/last.log 2>&1 &)
sleep 46;P(){ python -B live.py press "$1" "$2"; sleep $3; }
P "0:1" "" 16; P "0:1" "" 6; P "0:1" "300:1" 3; P "0:1" "" 4; P "0:1" "300:1" 4; P "0:1000/150,1300:1" "0:4000/150,1500:1" ${W:-26}
