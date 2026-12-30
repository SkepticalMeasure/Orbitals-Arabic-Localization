import re,struct,sys
from iostore import Io
from zenpkg import Pkg
W='''WBP_TagTimer WBP_PunchBagCountdown WBP_TargetReticle WBP_DodgeButtonIndicator WBP_ThunderMissileButtonIndicator WBP_ShipAbilities WBP_FrontEnd_SessionWidget WBP_FrontEndNetwork WBP_UI_AreaArrivalTitle WBP_ControllerSettings_InputLeft WBP_ControllerSettings_InputRight OrbitalsPlayerController WBP_ShipSkinDisplay WBP_ResourceTooltip WBP_Boddy_Spawn WBP_ObjectiveMarker WBP_OxygenMeter
BP_SettlementButton BP_MoleEnabledInteractButton BP_ArcadeRadio BP_FlashingMonitor BP_FlashingMonitor_DeathCounter BP_PlayerShipCore BP_ShipDoor_Inside BP_ShipDoor_Outside BP_PilotButton BP_CoPilotButton BP_RhythmGameManager BP_ArcadeGameManager BP_Boddy_Console BP_IM EModules BP_DroneWall DA_Ship_SkinCollection
LV_ShipInterior_Module_BedroomMaki LV_ShipInterior_Module_BedroomOmura LV_ShipInterior_Module_RhythmGame LV_ShipInterior_Module_PushCannon LV_ShipInterior_Module_EMP LV_ShipInterior_Module_WhackAMole LV_ShipInterior_Module_Dodge LV_ShipInterior_ENV LV_ShipInterior_Module_CosmeticsRoom LV_ShipInterior_Module_ButtonGame LV_ShipInterior_Module_Heater LV_ShipInterior_Module_LaserTag LV_ShipInterior_Module_LightCannon LV_ShipInterior_Critters LV_ShipInterior_Module_CappyCatch LV_ShipInterior_Module_LaserJump LV_ShipInterior_Module_SpaceBattle LV_Factory_Hulk_Trench_RobotPuzzle_ENV LV_Factory_Hulk_Trench_PreReactorRoom_LD LV_Factory_Hulk_Trench_IntroDoorPuzzle_ENV LV_ShipGraveyard_Factory_LD_Lilja LV_DMC_HulkGravity_Tunnel01_LD LV_AsteroidFields_PushCannonHulk_Drone_LD LV_Factory_Hulk_Trench_ElevatorRoom_LD LV_AsteroidFields_DeepMatterCaves_LD LV_DMC_Hulk_Colour_MineCart_ENV'''.split()
from stale import want
from paths import WORK_DIR
io=Io();G=re.compile(rb'\x21\0\0\0([0-9A-F]{32})\0(....)',re.S);A=re.compile(rb'\x29\x01\x1f([^\0]{1,600})\0\x1f([^\0]{1,80})\0(.[^\0]{0,60})',re.S)
o=open(WORK_DIR/'orphan_ctx.tsv','w',encoding='utf-8')
for f,i in io.files.items():
    b=f.rsplit('/',1)[1].split('.')[0]
    if b not in W:continue
    d=io.read(i);p=Pkg(d)
    ex=lambda q:next(((e['name'],hex(e['cls']&0xffffffff)) for e in p.exp if p.hs+e['off']<=q<p.hs+e['off']+e['size']),('?','?'))
    for m in A.finditer(d):
        if m[2].decode('latin1') not in want:print(b,'script',*ex(m.start()),m[2].decode('latin1'),repr(m[3][:20]),m[1].decode('latin1').replace('\r\n','\\r\\n').replace('\n','\\n'),sep='\t',file=o)
    for m in G.finditer(d):
        l=struct.unpack('<i',m[2])[0];q=m.end()
        if 1<l<3000:s=d[q:q+l-1].decode('latin1')
        elif -3000<l<-1:s=d[q:q-2*l-2].decode('utf-16le','replace')
        else:continue
        if m[1].decode() not in want:print(b,'prop',*ex(m.start()),m[1].decode(),d[m.start()-9:m.start()].hex(),s.replace('\r\n','\\r\\n').replace('\n','\\n'),sep='\t',file=o)
