"""stick.py "<lx ly rx ry buttons>" "<P2 same>" <seconds>: hold, then release (needs PAD=1)"""
import sys,time
R=open(r'G:\AI\projects\OrbitalsArabic\testrun\current.txt').read().strip()+'/pad.txt'
z='0 0 0 0 0';f=lambda s:(s+' 0 0 0 0 0').split()[:5]
open(R,'w').write(' '.join(f(sys.argv[1])+f(sys.argv[2])));time.sleep(float(sys.argv[3]));open(R,'w').write(z+' '+z)
