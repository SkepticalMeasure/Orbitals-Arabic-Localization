import subprocess,sys,os,pathlib
e=next(x for x in(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',r'C:\Program Files\Google\Chrome\Application\chrome.exe') if os.path.exists(x))
w,h,o=sys.argv[1:4];subprocess.run([e,'--headless=new','--disable-gpu','--user-data-dir='+os.path.abspath('../work/edgeprof'+w),f'--window-size={w},{h}','--virtual-time-budget=5000','--hide-scrollbars','--screenshot='+os.path.abspath(o),pathlib.Path('../docs/font_style_variants.html').resolve().as_uri()],timeout=60,capture_output=True)
