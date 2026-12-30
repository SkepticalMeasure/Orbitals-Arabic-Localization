# Orbitals Arabic Installer (Liftoff / SteelTemple ORBIT / loose RomFS).
# Liftoff & loose RomFS: adds 3 _P patch files under Orbitals\Content\Paks (never edits original files).
# SteelTemple ORBIT: appends the 3 _P patch files to romfs_packed\romfs.bin and relinks orbitals.exe locally.
param([ValidateSet('install','uninstall')][string]$Mode='install',[string]$Game='',[switch]$Quiet)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$Here=Split-Path -Parent $MyInvocation.MyCommand.Path
$Rel='Orbitals\Content\Paks'
$Names='Orbitals-Switch2_P.pak','Orbitals-Switch2_P.ucas','Orbitals-Switch2_P.utoc'
$info=Get-Content (Join-Path $Here 'manifest.json') -Raw -Encoding UTF8|ConvertFrom-Json
function Hash($p){$s=[Security.Cryptography.SHA256]::Create();$f=[IO.File]::OpenRead($p);try{(($s.ComputeHash($f)|ForEach-Object{$_.ToString('x2')}) -join '')}finally{$f.Dispose();$s.Dispose()}}
function Stop-With($ar,$en,$code){Write-Host '';Write-Host $ar -ForegroundColor Red;Write-Host $en -ForegroundColor DarkGray;exit $code}
function Test-Liftoff($d){$d -and (Test-Path -LiteralPath (Join-Path $d "Orbitals_data\romfs\$Rel\Orbitals-Switch2.utoc"))}
function Test-Orbit($d){
    if(-not $d){return $false}
    $packed=Join-Path $d 'romfs_packed'
    $hasPacked=(Test-Path -LiteralPath (Join-Path $packed 'romfs.bin')) -and (Test-Path -LiteralPath (Join-Path $packed 'index.json'))
    $hasApp=(Test-Path -LiteralPath (Join-Path $d 'orbitals.exe')) -or (Test-Path -LiteralPath (Join-Path $d 'bin\st-recomp.exe')) -or (Test-Path -LiteralPath (Join-Path $d 'tools\build_game.py'))
    return ($hasPacked -and $hasApp)
}
function Test-Loose($d){$d -and (Test-Path -LiteralPath (Join-Path $d "$Rel\Orbitals-Switch2.utoc"))}
function Resolve-Target($d){
    if(-not $d){return $null}
    $cands=@($d,(Join-Path $d 'games\Orbitals'),(Split-Path -Parent $d))
    foreach($c in $cands){
        if(-not $c){continue}
        if(Test-Liftoff $c){return @{Port='liftoff';Root=(Resolve-Path -LiteralPath $c).ProviderPath}}
        if(Test-Orbit $c){return @{Port='orbit';Root=(Resolve-Path -LiteralPath $c).ProviderPath}}
    }
    foreach($c in $cands){
        if(-not $c){continue}
        if(Test-Loose $c){return @{Port='loose';Root=(Resolve-Path -LiteralPath $c).ProviderPath}}
    }
    return $null
}
function Find-OrbitPython($root){
    foreach($cand in (Join-Path $root 'python\python.exe'),(Join-Path $root 'setup\python\python.exe'),(Join-Path $root '.venv\Scripts\python.exe')){
        if(Test-Path -LiteralPath $cand){return $cand}
    }
    $cmd=Get-Command python -ErrorAction SilentlyContinue
    if($cmd){return $cmd.Source}
    return $null
}
function Test-GameRunning($gameDir){
    $norm=$gameDir.TrimEnd('\')
    foreach($p in Get-Process -Name 'Orbitals' -ErrorAction SilentlyContinue){
        $pp=$null;try{$pp=$p.Path}catch{}
        if(-not $pp){continue}
        if($pp.StartsWith($norm+'\',[StringComparison]::OrdinalIgnoreCase)){return $true}
        $marker=Join-Path (Split-Path -Parent $pp) '.orbitals-installation'
        if(Test-Path -LiteralPath $marker){
            try{
                $origin=(Get-Content -LiteralPath $marker -TotalCount 1 -Encoding UTF8).Trim().TrimEnd('\')
                if($origin -ieq $norm){return $true}
            }catch{}
        }
    }
    return $false
}

$t=Resolve-Target $Game
if($Game -and -not $t){Stop-With 'لم أجد اللعبة في هذا المجلد.' "Game not found in: $Game" 2}
if(-not $t){$t=Resolve-Target $Here}
if(-not $t){$t=Resolve-Target (Split-Path -Parent $Here)}
if(-not $t -and -not $Quiet){
    Add-Type -AssemblyName System.Windows.Forms
    $b=New-Object Windows.Forms.FolderBrowserDialog;$b.Description='اختر مجلد اللعبة (Liftoff أو ORBIT أو romfs) - Choose the game folder'
    if($b.ShowDialog() -eq 'OK'){$t=Resolve-Target $b.SelectedPath}}
if(-not $t){Stop-With 'لم أجد مجلد اللعبة.' 'Game folder not found. Choose the Liftoff, ORBIT, or romfs folder.' 2}

$g=$t.Root
$port=$t.Port
Write-Host "اللعبة ($port): $g"
if(Test-GameRunning $g){Stop-With 'اللعبة مفتوحة. أغلقها ثم أعد المحاولة.' 'The game is running. Close it and try again.' 3}

if($port -eq 'orbit'){
    $patcher=Join-Path $Here 'orbit_patch.py'
    if(-not (Test-Path -LiteralPath $patcher)){Stop-With 'ملف orbit_patch.py مفقود.' 'Missing orbit_patch.py in installer folder.' 5}
    $py=Find-OrbitPython $g
    if(-not $py){Stop-With 'لم أجد Python داخل مجلد ORBIT أو النظام.' 'Python not found inside ORBIT folder or PATH.' 9}
    & $py -B -X utf8 $patcher $Mode --root $g --mod-dir $Here
    exit $LASTEXITCODE
}

$data=if($port -eq 'liftoff'){Join-Path $g 'Orbitals_data'}else{$g}
$dst=if($port -eq 'liftoff'){Join-Path $data "romfs\$Rel"}else{Join-Path $g $Rel}
$legacy=Join-Path $data "romfs_overlay\$Rel"
$rec=Join-Path $data 'arabic_mod.json'
$old=$null;if(Test-Path -LiteralPath $rec){$old=Get-Content -LiteralPath $rec -Raw -Encoding UTF8|ConvertFrom-Json}
function Test-OursAt($dir,$n){$p=Join-Path $dir $n;(Test-Path -LiteralPath $p) -and $old -and ($old.files.$n -eq (Hash $p))}
function Remove-LegacyDirs($dirs){
    foreach($m in @($dirs)|Sort-Object Length -Descending){
        if(-not $m -or -not ($m -eq 'romfs_overlay' -or $m.StartsWith('romfs_overlay\',[StringComparison]::OrdinalIgnoreCase))){continue}
        $p=Join-Path $data $m
        if((Test-Path -LiteralPath $p) -and -not (Get-ChildItem -LiteralPath $p -Force)){Remove-Item -LiteralPath $p -Force}
    }
}
if($Mode -eq 'install'){
    if((Hash (Join-Path $dst 'Orbitals-Switch2.utoc')) -ne $info.game_utoc){Stop-With 'نسخة اللعبة مختلفة عن النسخة التي صُنع لها التعريب (1.0.5). لم يتغيّر شيء.' 'This game version is not the one the mod was made for (1.0.5). Nothing was changed.' 4}
    foreach($n in $Names){if((Hash (Join-Path $Here "files\$n")) -ne $info.files.$n){Stop-With 'ملفات التعريب ناقصة أو تالفة. أعد تنزيلها.' "Damaged mod file: $n" 5}}
    foreach($n in $Names){$p=Join-Path $dst $n
        if((Test-Path -LiteralPath $p) -and -not (Test-OursAt $dst $n) -and ((Hash $p) -ne $info.files.$n)){Stop-With 'هناك تعديل آخر يستخدم أسماء الملفات نفسها. أزله أولًا. لم يتغيّر شيء.' "Another mod already uses $p. Remove it first. Nothing was changed." 6}}
    New-Item -ItemType Directory -Force -Path $dst|Out-Null
    $files=@{};foreach($n in $Names){$files[$n]=$info.files.$n}
    foreach($n in $Names){$t2=Join-Path $dst "$n.tmp";Copy-Item -LiteralPath (Join-Path $Here "files\$n") -Destination $t2 -Force;if((Hash $t2) -ne $info.files.$n){Remove-Item -LiteralPath $t2 -Force;Stop-With 'فشل النسخ. تأكد من وجود مساحة كافية.' "Copy failed: $n" 7}}
    foreach($n in $Names){Move-Item -LiteralPath (Join-Path $dst "$n.tmp") -Destination (Join-Path $dst $n) -Force}
    if($port -eq 'liftoff' -and $old){
        foreach($n in $Names){if(Test-OursAt $legacy $n){Remove-Item -LiteralPath (Join-Path $legacy $n) -Force}}
        Remove-LegacyDirs $old.made
    }
    [IO.File]::WriteAllText($rec,(@{port=$port;version=$info.version;files=$files;made=@()}|ConvertTo-Json),(New-Object Text.UTF8Encoding($false)))
    Write-Host '';Write-Host "اكتمل تثبيت التعريب $($info.version)." -ForegroundColor Green
    Write-Host 'داخل اللعبة: Settings ثم Language ثم Text ثم اختر «العربية».'
    Write-Host "Installed. In game: Settings > Language > Text > العربية" -ForegroundColor DarkGray
}else{
    if(-not $old){Stop-With 'التعريب غير مثبّت هنا.' 'The Arabic mod is not installed here.' 8}
    $left=@()
    foreach($n in $Names){
        $p=Join-Path $dst $n
        if(Test-Path -LiteralPath $p){if(Test-OursAt $dst $n){Remove-Item -LiteralPath $p -Force}else{$left+=$n}}
        if($port -eq 'liftoff'){
            $lp=Join-Path $legacy $n
            if(Test-Path -LiteralPath $lp){if(Test-OursAt $legacy $n){Remove-Item -LiteralPath $lp -Force}else{$left+="romfs_overlay\$n"}}
        }
    }
    if($port -eq 'liftoff'){Remove-LegacyDirs $old.made}
    Remove-Item -LiteralPath $rec -Force
    Write-Host '';Write-Host 'أُزيل التعريب، وعادت اللعبة كما كانت.' -ForegroundColor Green
    Write-Host 'Removed. The game is back to its original state.' -ForegroundColor DarkGray
    if($left){Write-Host "ملفات غيّرها برنامج آخر فتركتها: $($left -join ', ')" -ForegroundColor Yellow}
}
exit 0
