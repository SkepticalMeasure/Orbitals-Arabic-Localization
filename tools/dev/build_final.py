import os,shutil
import build_test as T
from orbpak import *
T.META=read(Pak(PAK),T.LM)   # original locmeta is fine
M={'warning':'تحذير','start':'ابدأ','play local':'لعب محلي','gameshare':'مشاركة اللعبة','play online':'لعب عبر الإنترنت','settings':'الإعدادات','credits':'فريق العمل','quit':'خروج','select':'اختيار','back':'رجوع'}
W=[('A small number','قد يتعرض عدد قليل من الأشخاص لنوبات صرع أو فقدان للوعي عند مشاهدة أضواء وامضة أو أنماط بصرية في ألعاب الفيديو، حتى دون تاريخ سابق مع الصرع.'),
('Stop playing','توقف عن اللعب فورًا واستشر طبيبًا إذا شعرت بدوار أو اضطراب في الرؤية أو ارتعاش أو تشوش أو أي أعراض غير معتادة.'),
('Parents should','على الوالدين مراقبة أطفالهم.'),('Play in a well','العب في غرفة جيدة الإضاءة، وخذ فترات راحة منتظمة، وتجنب اللعب عند الشعور بالتعب.')]
O=dict(l.rstrip('\n').split('\t') for l in open(r'G:\AI\projects\OrbitalsArabic\work\ar_opening.tsv',encoding='utf-8'))
SEEN=set()
def ar(ns,k,s):
    if k in O and ns.startswith(('DA_Dialogue_028','DA_Dialogue_029','ST_UI_CharacterNames','ST_OBJ_Intro','ST_UI_GameSelect')): SEEN.add(k);return O[k]
    if not ns.startswith('ST_UI_'):return None
    if s.lower() in M:return M[s.lower()]
    return next((a for e,a in W if s.startswith(e)),None)
for t,fn in(('final_en',lambda *a:None),('final_ar',ar)):
    T.make(t,fn)
    for x in('utoc','ucas'): shutil.copy2(f'{T.B}/combo/Orbitals/Content/Paks/Orbitals-Switch2_P.{x}',f'{T.B}/{t}/Orbitals/Content/Paks/')

assert SEEN==set(O),set(O)-SEEN
print('opening lines used',len(SEEN))
