"""Widget fixes for RTL. Nodes listed here keep left-to-right (EFlowDirectionPreference::LeftToRight=2, UWidget property 9 -> index 10 after UPanelWidget.Slots)."""
import struct
from wtree import load,body
# Default for the whole game stays LTR (Slate.ShouldFollowCultureByDefault=0): crosshairs, meters, button sequences, in-world screens and minigames are untouched.
# Only these follow the language (EFlowDirectionPreference: 0 inherit, 1 culture, 2 LTR, 3 RTL). None = the widget's root node.
CULTURE=[(w,None) for w in '''WBP_FrontEnd_UserEngagement WBP_FrontEnd_Lobby WBP_FrontEnd_GameSelect WBP_FrontEnd_AwaitGame WBP_FrontEnd_GameShare WBP_FrontEnd_SessionCreation
 WBP_FrontEnd_SessionWidget WBP_FrontEnd_InGamePopUp WBP_FrontEnd_EpilepsyWarning WBP_FrontEnd_FTUE WBP_FTUE_Deluxe WBP_FrontEnd_GalleryScreen WBP_FrontEnd_SessionJoinScreen WBP_FrontEnd_LoadingScreen
 WBP_SettingsScreen WBP_InGameMenu WBP_InGameMenu_Remote WBP_GenericModelPrompt WBP_MiniGame_Leaderboard WBP_CRU_MenuScreen
 WBP_InputPrompt WBP_OrbActionPromptHorizontal WBP_OrbActionPrompt_Horizontal WBP_OrbInputMashActionPrompt WBP_SyncedSkipActionPrompt WBP_ComboActionPrompt
 WBP_Boddy_Retire WBP_Boddy_Shield WBP_Boddy_Move WBP_Boddy_Spawn WBP_SpiritJugCancelWidget WBP_MinigameWaves'''.split()]+[
 ('WBP_Dialogue','DialoguesVBox'),('WBP_MainObjective',None),('WBP_EngineRoomConsoleDisplay','PuzzleTitleContainer')]
LTR=[(f'WBP_ControllerScheme_{x}',None) for x in ('Generic','SwitchJoyCons','Xbox','PlayStation5','SwitchPro')]+[ # drawings of real controllers
 ('WBP_GameSettingEntry_Scalar','Value'),('WBP_FTUE_GameSettingEntry_Scalar','Panel_Value'),('WBP_GameSettingEntry_Discrete','Value'),('WBP_GameSettingRotator_Boolean','ToggleOverlay'), # - / + , arrows, toggles follow the stick
 ('WBP_ScreenOwner','PlayerIndicator')]   # player 1 stays on the left, as in split screen
# Not mirrored on purpose: main menu, character select, WBP_MinigameLobby. Their panel sits in the empty side of the picture; mirrored, it covers the characters.
BASE={0x31bb3dd:1,0xc529b0a1:1,0xe1093ce2:1,0x79198ff9:17,0xfb3b247b:5,0x29fbde93:5}   # own properties before UWidget; the last of them is Slots
def splice(d,p,i,new):
    """replace export i's bytes, fix its size and the offsets of later exports"""
    d=bytearray(d);e=p.exp[i];a=p.hs+e['off'];dl=len(new)-e['size'];d[a:a+e['size']]=new
    for x in p.exp:
        off,sz=struct.unpack_from('<QQ',d,x['o'])
        if x is e:struct.pack_into('<Q',d,x['o']+8,len(new))
        elif off>struct.unpack_from('<Q',d,e['o'])[0]:struct.pack_into('<Q',d,x['o'],off+dl)
    return bytes(d)
def frags(b):
    o=0;l=[];i=0
    while 1:
        v,=struct.unpack_from('<H',b,o);o+=2;i+=v&127;l.append((i,v>>9,v>>7&1));i+=v>>9
        if v>>8&1:return l,o
def enc(l):
    out=b'';i=0
    for k,(s,n) in enumerate(l):out+=struct.pack('<H',(s-i)|n<<9|(k==len(l)-1)<<8);i=s+n
    return out
def flow(b,v,base=1,ctx=False):
    f,o=frags(b);want=base+9;assert not any(s<=want<s+n for s,n,_ in f) and not any(z for s,_,z in f if s<want),f
    n=sum(n for _,n,z in f if z);ml=0 if not n else 1 if n<=8 else 2 if n<=16 else (n+31)//32*4   # zero mask sits between header and values
    h=o;o+=ml;ids=[i for s,n,_ in f for i in range(s,s+n)]
    for i in ids:
        if i>want:break
        r=i-base
        if ctx and i==1:o+=4+8*struct.unpack_from('<i',b,o)[0]   # MoreporkContextOverlay: list of names
        elif r==-1:o+=4+4*struct.unpack_from('<i',b,o)[0]     # Slots
        elif base==17 and i<16:o+=4 if i<8 else 1            # SizeBox floats, bools
        elif r==0:o+=4                                       # Slot
        elif r==7:                                           # RenderTransform: translation, scale, shear, angle
            tf,tl=frags(b[o:]);assert not any(z for _,_,z in tf);o+=tl+sum((16,16,16,4)[k] for s,n,_ in tf for k in range(s,s+n))
        elif r==8:o+=16                                      # pivot
        else:raise AssertionError((base,i))
    g=sorted(f+[(want,1,0)]);out=b'';i=0
    for k,(s,n,z) in enumerate(g):out+=struct.pack('<H',(s-i)|z<<7|(k==len(g)-1)<<8|n<<9);i=s+n
    new=out+b[h:o]+bytes([v])+b[o:]
    f2,h2=frags(new);assert new[h2:h2+o-h]==b[h:o] and new[h2+o-h]==v and new[h2+o-h+1:]==b[o:] and len(new)-h2==len(b)-h+1 and h==frags(b)[1],'values must be unchanged apart from the inserted byte'
    ids2=[i for s,n,_ in f2 for i in range(s,s+n)];assert sorted(ids+[want])==ids2
    return new
def ltr(w,node,v=2,src=None):
    k,ix,d,p=src or load(w)
    if node is None:
        t=body(d,p,next(i for i,e in enumerate(p.exp) if e['name']=='WidgetTree'));i=struct.unpack_from('<i',t,2)[0]-1
    else:
        c=[i for i,e in enumerate(p.exp) if e['name']==node];assert len(c)==1,(w,node,c);i=c[0]
    cl=p.exp[i]['cls']&0xffffffff;assert cl in BASE,(w,node,hex(cl))
    return k,ix,splice(d,p,i,flow(body(d,p,i),v,BASE[cl],cl==0x29fbde93))
def edit(w,*subs):
    """(export name, old hex, new hex): exactly one hit per name+old; sizes may change"""
    from zenpkg import Pkg
    k,ix,d,p=load(w)
    for n,x,y in subs:
        x,y=bytes.fromhex(x),bytes.fromhex(y);c=[i for i,e in enumerate(p.exp) if e['name']==n and body(d,p,i).count(x)==1];assert len(c)==1,(w,n,c)
        d=splice(d,p,c[0],body(d,p,c[0]).replace(x,y));p=Pkg(d)
    return k,ix,d
F=lambda *v:struct.pack('<%df'%len(v),*v).hex();D=lambda v:struct.pack('<d',v).hex()
# Under RTL the engine mirrors render-transform offsets but not these paddings. So: change offset t and paddings so LTR stays put (left+t, right-t) and RTL moves by -2t.
def panel():      # description column: t 70->10, padding 0/73 -> 60/40 (text 27 px narrower)
    return edit('WBP_GameSettingPanel',('DetailsWidthLimit',D(70.),D(10.)),('SizeBoxSlot_0','0203'+F(73),'00020103'+F(60,40)))
def diagram():    # Switch Pro drawing: t 20->-25, left padding (centred, counts half) 130->220
    return edit('WBP_ControllerSettings',('ControllerScheme_SwitchPro',D(20.),D(-25.)),('WidgetSwitcherSlot_2','0103'+F(130),'0103'+F(220)))
def lobby():      # minigame lobby: the description hangs 40 px over the right edge; give the title the same, so both start on one line in Arabic and the title clears the old man's face (English is left-aligned, unchanged)
    return edit('WBP_MinigameLobby',('Kinakoko',D(-260.),D(-290.)),('VerticalBoxSlot_6','030703540100002b01000000000000','01020107'+'0203'+F(-40)+'03'+'540100002b01000000000000'))
def labels(w):    # "Tool: x" lines follow the language direction (Culture=1); ": " -> " : " so the gap is right both ways
    from zenpkg import Pkg
    k,ix,d,p=load(w)
    for n in ('Line1','Line2','Line3'):
        i=next(i for i,e in enumerate(p.exp) if e['name']==n);d=splice(d,p,i,flow(body(d,p,i),1));p=Pkg(d)
    for n in ('Comma1','Comma2','Comma3'):
        i=next(i for i,e in enumerate(p.exp) if e['name']==n);b=body(d,p,i);x=b'\3\0\0\0: \0';assert b.count(x)==1,(w,n)
        d=splice(d,p,i,b.replace(x,b'\4\0\0\0 : \0'));p=Pkg(d)
    return k,ix,d
def halign(b,cl,h):
    """slot bytes with HorizontalAlignment set (re-encoded without zero mask, other values untouched)"""
    from hboxscan import ORDER
    order=ORDER[cl];n=len(order);f,o=frags(b);zn=sum(k for _,k,z in f if z);ml=0 if not zn else 1 if zn<=8 else 2;mask=int.from_bytes(b[o:o+ml],'little');o+=ml;zi=0;raw={}
    for s,k,z in f:
        for i in range(s,s+k):
            zero=mask>>zi&1 if z else 0;zi+=bool(z);t=order[i] if i<n else 'O';a=o
            if zero:assert t in'HV';raw[i]=b'\0';continue
            if t in'HV':o+=1
            elif t=='O':o+=4
            else:
                g,l=frags(b[o:]);assert not any(z2 for _,_,z2 in g);o+=l+sum(1 if t=='S' and j==1 else 4 for s2,k2,_ in g for j in range(s2,s2+k2))
            raw[i]=b[a:o]
    assert b[o:]==b'\0'*4,b.hex();raw[order.index('H')]=bytes([h]);g=[]
    for i in sorted(raw):
        if g and g[-1][0]+g[-1][1]==i:g[-1][1]+=1
        else:g.append([i,1])
    return enc(g)+b''.join(raw[i] for i in sorted(raw))+b[o:]
def objective(t):
    """Main objective title sits in a SizeBox, which ignores flow direction when aligning. Let the counter after the text take the spare width (Size Fill, HAlign Left): same place in LTR, flush right in RTL."""
    from zenpkg import Pkg
    k,ix,d=t;p=Pkg(d);old=bytes.fromhex('010b0103000080bf0202');c=[i for i,e in enumerate(p.exp) if e['name'].startswith('HorizontalBoxSlot') and body(d,p,i).startswith(old)];assert len(c)==1,c
    b=body(d,p,c[0]);return k,ix,splice(d,p,c[0],bytes.fromhex('000d0103010103000080bf0102')+b[len(old):])
def packed(done):
    """Mirrored HorizontalBoxes with only auto-sized children, stretched by their slot: Unreal leaves the spare width on the right in RTL. HAlign Fill -> Left (mirrors to right; LTR looks the same)."""
    from zenpkg import Pkg
    from hboxscan import scan
    skip={}
    for w,n in LTR:skip.setdefault(w,set()).add(n)
    for w,n in CULTURE:
        for x in scan(w,n,skip.get(w,())):
            if x[3]=='0xe2182c0f':continue           # SizeBox alignment does not flip: handled in objective()
            k,ix,d=done[w];p=Pkg(d);i=next(i for i,e in enumerate(p.exp) if e['name']==x[2] and body(d,p,i).hex()==x[6]);done[w]=(k,ix,splice(d,p,i,halign(body(d,p,i),p.exp[i]['cls']&0xffffffff,1)))
def redpanel(t):
    """Settings: the red side panel hangs off a canvas anchor, which never mirrors. Overlay + HAlign Right + padding right -3840 gives the same place in LTR and mirrors in RTL."""
    from zenpkg import Pkg
    k,ix,d=t;d=bytearray(d);p=Pkg(bytes(d));E={e['name']:e for e in p.exp};c,s=E['CanvasPanel_84'],E['CanvasPanelSlot_0'];o=E['Overlay_126'];os_=next(e for e in p.exp if e['cls']&0xffffffff==0x72983d24)
    for x,y in ((c,o),(s,os_)):struct.pack_into('<Q',d,x['o']+32,y['cls']);struct.pack_into('<Q',d,x['o']+48,y['tpl'])
    d=bytes(d);p=Pkg(d);i=next(i for i,e in enumerate(p.exp) if e['name']=='CanvasPanelSlot_0');b=body(d,p,i)
    return k,ix,splice(d,p,i,bytes.fromhex('000b0203')+struct.pack('<f',-3840)+b'\3\2'+b[-12:])
def all_():
    from zenpkg import Pkg
    done={}
    for l,v in ((CULTURE,1),(LTR,2)):
        for w,n in l:done[w]=ltr(w,n,v,(*done[w],Pkg(done[w][2])) if w in done else None)
    done['WBP_MainObjective']=objective(done['WBP_MainObjective']);packed(done);done['WBP_SettingsScreen']=redpanel(done['WBP_SettingsScreen'])
    out=list(done.values())+[panel(),diagram(),lobby(),labels('WBP_ControllerSettings_InputLeft'),labels('WBP_ControllerSettings_InputRight')];assert len({x[1] for x in out})==len(out)
    for k,ix,d in out:                               # re-read: exports still contiguous
        p=Pkg(d);e=sorted((x['off'],x['size']) for x in p.exp);assert all(a+b==c for (a,b),(c,_) in zip(e,e[1:])),k
    return out
if __name__=='__main__':
    for k,i,d in all_():print(k.split('/')[-1],i,len(d))
