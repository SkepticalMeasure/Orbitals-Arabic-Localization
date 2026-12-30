# stop.sh: close the current test game and its helper process
taskkill //PID $(cat "$(cat /g/AI/projects/OrbitalsArabic/testrun/current.txt)/pid.txt") //T //F
