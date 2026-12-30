import json,subprocess,pathlib,os
fs=[f for f in json.load(open('arfonts.json',encoding='utf-8')) if not any(w in f[0] for w in('Outline','Shaded','Diwani','Thuluth','Segoe','Calibri','Courier','Stars','Mirror','Broken','Dusky','Baloon','Striped','Pat','Light','Led','Uighur','Swashes','Extensions','Variants'))]
T='حاولت بكل جهدي أن أكون مميز ولكن فتيات ”سينو” كانوا مهتمين بك فقط'
css='';b=''
for i,(n,p,_) in enumerate(fs):
    css+=f"@font-face{{font-family:f{i};src:url('{pathlib.Path(p).as_uri()}');font-weight:100 900}}"
    b+=f'<div class=r><small>{n}</small><p style="font-family:f{i}">{T}</p></div>'
h=f'''<meta charset=utf-8><style>{css}body{{margin:0;background:#222;color:#fff;width:1500px}}.r{{height:74px;border-bottom:1px solid #555;position:relative;overflow:hidden}}
small{{position:absolute;left:2px;top:0;font:12px Arial;color:#fd0;z-index:2}}p{{margin:0;white-space:nowrap;direction:rtl;position:absolute;right:6px;top:8px;font-size:40px;line-height:58px}}img{{width:900px;margin-left:594px;display:block}}</style><img src=fansub_ref.png>{b}
<script>document.fonts.ready.then(()=>document.querySelectorAll('p').forEach(p=>{{p.style.fontSize=40*900/p.getBoundingClientRect().width+'px'}}))</script>'''
open('match.html','w',encoding='utf-8').write(h)
e=next(x for x in(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',r'C:\Program Files\Google\Chrome\Application\chrome.exe') if os.path.exists(x))
H=80+75*len(fs)
subprocess.run([e,'--headless=new','--disable-gpu','--allow-file-access-from-files','--user-data-dir='+os.path.abspath('edgeprof'),f'--window-size=1500,{H}','--virtual-time-budget=6000','--hide-scrollbars','--screenshot='+os.path.abspath('match.png'),pathlib.Path('match.html').resolve().as_uri()],timeout=60,capture_output=True)
from PIL import Image
im=Image.open('match.png').crop((400,0,1500,H));r=im.crop((0,0,1100,78));half=78+75*((len(fs)+1)//2)
o=Image.new('RGB',(2200,half));o.paste(im.crop((0,0,1100,half)),(0,0));o.paste(r,(1100,0));o.paste(im.crop((0,half,1100,H)),(1100,78));o.save('match2.png');print(len(fs),im.size)
for i,f in enumerate(fs):print(i,f[0],end='; ')
