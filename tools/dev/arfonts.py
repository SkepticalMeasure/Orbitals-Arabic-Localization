import glob,os,json
from fontTools.ttLib import TTFont,TTCollection
U=os.path.expanduser('~');D=[r'C:\Windows\Fonts',U+r'\AppData\Local\Microsoft\Windows\Fonts',r'G:\AI\projects\CrimsonAR\work\fonts',r'G:\AI\projects\AlanWake2Arabic\aw2-ar\fonts']
need={ord(c) for c in 'حاولتبكلجهديأنمميزفقطسين'};out=[];seen=set()
for d in D:
    for f in glob.glob(d+'/**/*.*',recursive=True):
        if not f.lower().endswith(('.ttf','.otf')):continue
        try:
            t=TTFont(f,lazy=True)
            if not need<=set(t.getBestCmap()):continue
            n=t['name'].getDebugName(4) or os.path.basename(f)
            if n in seen:continue
            seen.add(n);out.append((n,f,(t['name'].getDebugName(13) or t['name'].getDebugName(0) or '')[:90]))
        except Exception:pass
json.dump(out,open('arfonts.json','w',encoding='utf-8'),ensure_ascii=False)
for x in sorted(out):print(x[0],'|',x[1].replace(U,'~'),'|',x[2])
