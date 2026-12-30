"""Isolated test run: python run_test.py <tag> <presents> <shot_every> "<P1 script>"  (own save copy, own pipeline cache, muted, windowed)"""
import os,sys,shutil,subprocess,time,re
from pathlib import Path
tag,N,every,script=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
KIT=Path(r'G:\Games\Orbitals\OrbitalsPCRecomp-0.2.1');G=KIT/'games/Orbitals';P=Path(r'G:\AI\projects\OrbitalsArabic')
ID='d6efcc0a51c1c792e1a83d986077ce9700000000000000000000000000000000';C=KIT/'portable-data/shader-cache'/ID
run=P/'testrun'/f"{tag}-{time.strftime('%H%M%S')}";D=run/'Orbitals_data';D.mkdir(parents=True)
for f in G.iterdir():
    if f.suffix.lower() in('.exe','.dll'): os.link(f,run/f.name)
def j(t,s): subprocess.run(['cmd','/c','mklink','/J',str(t),str(s)],check=True,stdout=subprocess.DEVNULL)
j(D/'exefs',G/'Orbitals_data/exefs');j(D/'romfs',G/'Orbitals_data/romfs');j(run/'nxshader',KIT/'tools/nxshader')
if (G/'Orbitals_data/fonts').is_dir(): j(D/'fonts',G/'Orbitals_data/fonts')
if os.environ.get('SAVE','1')=='1': shutil.copytree(P/'backup/saves',D/'save')
elif os.environ['SAVE']=='new':
    shutil.copytree(P/'backup/saves',D/'save');os.remove(D/'save/user/AutoSave')
else: (D/'save').mkdir()
if os.environ.get('CULT'):                               # test copy only: saved text language (same length)
    f=D/'save/user/ProfileSave';b=f.read_bytes();a=b'\x06\0\0\0en-US\0';assert b.count(a)==1 and len(os.environ['CULT'])==5;f.write_bytes(b.replace(a,b'\x06\0\0\0'+os.environ['CULT'].encode()+b'\0'))
if os.environ.get('CKPT'):                               # test copy only: "LastCheckpoint|LastMainCheckpoint"
    import struct
    f=D/'save/user/AutoSave';b=f.read_bytes()
    for prop,val in zip((b'LastCheckpointName',b'LastMainCheckpointName'),os.environ['CKPT'].split('|')):
        if not val:continue
        a=b.index(prop+b'\0')+len(prop)+1;a=b.index(b'NameProperty\0',a)+13+4;sz,=struct.unpack_from('<i',b,a);v=a+5;assert struct.unpack_from('<i',b,v)[0]==sz-4,(prop,sz)
        n=val.encode()+b'\0';b=b[:a]+struct.pack('<i',len(n)+4)+b[a+4:v]+struct.pack('<i',len(n))+n+b[v+sz:]
    f.write_bytes(b)
if tag!='none': shutil.copytree(P/'build'/tag,D/'romfs_overlay')
shutil.copy2(G/'Orbitals.hints',run/'Orbitals.hints')
src=next((KIT/'portable-data/profiles').glob('*/runs/*/Orbitals.ini')).read_text(encoding='utf-8')
src=re.sub(r'(?m)^display_resolution=.*\n','',src)
for k,v in dict(docked=1,fullscreen=0,language=int(os.environ.get('GLANG','1'))).items(): src=re.sub(rf'(?m)^{k}=.*$',f'{k}={v}',src)
(run/'Orbitals.ini').write_text(src,encoding='utf-8')
vk=P/'testrun/vkcache'
if not vk.exists():
    vk.mkdir()
    for f in (C/'vk').iterdir():
        if f.is_file(): shutil.copy2(f,vk/f.name)
e={k:v for k,v in os.environ.items() if not k.startswith(('SWR_','NXRT_'))}
tc=KIT/'games/toolchain'
if os.environ.get('PAD'):                                # test copy only: pads from pad.txt (see stick.py)
    os.remove(run/'SDL3.dll')                            # it is a hard link to the real file: unlink it, never write through it
    shutil.copy2(P/'tools/dev/fakepad/fakesdl3.dll',run/'SDL3.dll');(run/'pad.txt').write_text('0 0 0 0 0 0 0 0 0 0')
e.update(SWR_GPU='nvn',NXRT_GFX='vulkan',SWR_WINDOW_SIZE='1280x720',NXRT_VK_PRESENT='immediate',SWR_AUDIO_MUTE='1',NXRT_VK_FLIGHT='0',NXRT_VK_WB_GPU='1',
 NXRT_SHADER_CACHE=str(C/'cache'),NXRT_VK_CACHE_DIR=str(vk),SWR_PYTHON=str(KIT/'python/python.exe'),DOTNET_ROOT=str(tc/'dotnet10'),NXSHADER_TOOLS=str(tc/'vulkan-bin'),
 NXRT_EXIT_AT_PRESENT=N,NXRT_VK_SHOT_EVERY=every,NXRT_VK_SHOT_DIR=str(run/'shots'),PATH=f"{tc/'dotnet10'};{tc/'vulkan-bin'};{os.environ['PATH']}")
if os.environ.get('LIVE'):
    e.pop('NXRT_EXIT_AT_PRESENT');e.pop('NXRT_VK_SHOT_EVERY');e['NXRT_VK_SHOT_FILE']=str(run/'shot.req');(run/'shots').mkdir()
seed=KIT/'tools/nxshader/pipeline_seeds'/(ID[:32]+'.tsv')
if seed.is_file(): e['NXRT_VK_PIPELINE_SEED']=str(seed)
(run/'input.txt').write_text(f'1\n{script}\n\n')
t=time.time();print(run,flush=True)
(P/'testrun/current.txt').write_text(str(run))
p=subprocess.Popen([str(run/'Orbitals.exe'),'--renderer=vulkan','--docked=1','--fullscreen=0','--keyboard_player=1',f"--script_file={run/'input.txt'}"],cwd=run,env=e,stdout=open(run/'console.log','wb'),stderr=subprocess.STDOUT)
(run/'pid.txt').write_text(str(p.pid))
import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_uint32),('load',ctypes.c_uint32)]+[(x,ctypes.c_uint64) for x in('tp','ap','tc','ac','tv','av','ae')]
low=0;minfree=99;rc=None
while rc is None:
    try: rc=p.wait(1)
    except subprocess.TimeoutExpired: pass
    m=M();m.l=ctypes.sizeof(M);ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    fr=m.ap/2**30;minfree=min(minfree,fr);low=low+1 if fr<0.4 or m.ac/2**30<3 else 0
    if rc is None and (low>=5 or time.time()-t>int(os.environ.get('T','150'))): subprocess.run(['taskkill','/PID',str(p.pid),'/T','/F'],capture_output=True);p.wait();rc='low memory' if low>=5 else 'timeout'
print('min free RAM GB',round(minfree,2))
print('exit',rc,round(time.time()-t),'s','shots',len(list((run/'shots').glob('*.png'))) if (run/'shots').exists() else 0)
