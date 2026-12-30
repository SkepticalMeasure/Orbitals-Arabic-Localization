import re,os
from iostore import Io
io=Io();os.makedirs('../work/fontassets',exist_ok=True);print(len(io.files))
for k,u in sorted(io.files.items()):
    if '/UI/Fonts/' in k or k.endswith('_Font.uasset') or 'EngineFonts' in k:
        d=io.read(u);open('../work/fontassets/'+k.split('/')[-1],'wb').write(d)
        s=[x.decode() for x in re.findall(rb'[\x20-\x7e]{4,}',d[:20000])]
        print(k.replace('../../../',''),len(d),'|',[x[:300] for x in s if re.search('Font|Noto|Roboto|Dela|Arab',x)][:8])
