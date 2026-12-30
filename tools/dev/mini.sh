# mini.sh <checkpoint> <out.png> [walk "lx ly" seconds]: go to an arcade machine, both players press X, shots of lobby, start, play, later
cd /g/AI/projects/OrbitalsArabic/tools; PAD=1 bash go.sh "$1"; w=${3:-0 90}; python stick.py "$w" "$w" ${4:-0.8}; sleep 1
bash shots.sh $2 "0:4/150" "" 3 "0:4/150" "0:4/150" 6 "0:1" "0:1" 9 "--" "" 12 "--" "" 20 "--" "" 25
kill -0 $(cat "$(cat ../testrun/current.txt)/pid.txt") 2>/dev/null; taskkill //PID $(cat "$(cat ../testrun/current.txt)/pid.txt") //T //F
