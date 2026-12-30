# Arabic mod for Orbitals (OrbitalsPCRecomp). Adds files to Orbitals_data\romfs_overlay only; never edits the game's own files.
param([ValidateSet('install','uninstall')][string]$Mode='install',[string]$Game='',[switch]$Quiet)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$Here=Split-Path -Parent $MyInvocation.MyCommand.Path
$Rel='Orbitals\Content\Paks'
$Names='Orbitals-Switch2_P.pak','Orbitals-Switch2_P.ucas','Orbitals-Switch2_P.utoc'
$info=Get-Content (Join-Path $Here 'manifest.json') -Raw -Encoding UTF8|ConvertFrom-Json
function Hash($p){$s=[Security.Cryptography.SHA256]::Create();$f=[IO.File]::OpenRead($p);try{(($s.ComputeHash($f)|ForEach-Object{$_.ToString('x2')}) -join '')}finally{$f.Dispose();$s.Dispose()}}
function Stop-With($ar,$en,$code){Write-Host '';Write-Host $ar -ForegroundColor Red;Write-Host $en -ForegroundColor DarkGray;exit $code}
function Test-Game($d){$d -and (Test-Path -LiteralPath (Join-Path $d "Orbitals_data\romfs\$Rel\Orbitals-Switch2.utoc"))}
function Find-Game($d){
    if(-not $d){return $null}
    foreach($c in $d,(Join-Path $d 'games\Orbitals'),(Split-Path -Parent $d)){if(Test-Game $c){return (Resolve-Path -LiteralPath $c).ProviderPath}}
    return $null}
$g=Find-Game $Game
if($Game -and -not $g){Stop-With 'لم أجد اللعبة في هذا المجلد.' "Game not found in: $Game" 2}
if(-not $g){$g=Find-Game $Here}
if(-not $g){$g=Find-Game (Split-Path -Parent $Here)}
if(-not $g -and -not $Quiet){
    Add-Type -AssemblyName System.Windows.Forms
    $b=New-Object Windows.Forms.FolderBrowserDialog;$b.Description='اختر مجلد اللعبة (الذي فيه Orbitals.exe) - Choose the folder that holds Orbitals.exe'
    if($b.ShowDialog() -eq 'OK'){$g=Find-Game $b.SelectedPath}}
if(-not $g){Stop-With 'لم أجد مجلد اللعبة.' 'Game folder not found. Choose the folder that holds Orbitals.exe.' 2}
Write-Host "اللعبة: $g"
foreach($p in Get-Process -Name 'Orbitals' -ErrorAction SilentlyContinue){$pp=$null;try{$pp=$p.Path}catch{};if($pp -and $pp.StartsWith($g+'\',[StringComparison]::OrdinalIgnoreCase)){Stop-With 'اللعبة مفتوحة. أغلقها ثم أعد المحاولة.' 'The game is running. Close it and try again.' 3}}
$data=Join-Path $g 'Orbitals_data';$over=Join-Path $data 'romfs_overlay';$dst=Join-Path $over $Rel;$rec=Join-Path $data 'arabic_mod.json'
$old=$null;if(Test-Path -LiteralPath $rec){$old=Get-Content -LiteralPath $rec -Raw -Encoding UTF8|ConvertFrom-Json}
function Test-Ours($n){$p=Join-Path $dst $n;(Test-Path -LiteralPath $p) -and $old -and ($old.files.$n -eq (Hash $p))}
if($Mode -eq 'install'){
    if((Hash (Join-Path $data "romfs\$Rel\Orbitals-Switch2.utoc")) -ne $info.game_utoc){Stop-With 'نسخة اللعبة مختلفة عن النسخة التي صُنع لها التعريب (1.1.2). لم يتغيّر شيء.' 'This game version is not the one the mod was made for (1.1.2). Nothing was changed.' 4}
    foreach($n in $Names){if((Hash (Join-Path $Here "files\$n")) -ne $info.files.$n){Stop-With 'ملفات التعريب ناقصة أو تالفة. أعد تنزيلها.' "Damaged mod file: $n" 5}}
    foreach($n in $Names){$p=Join-Path $dst $n
        if((Test-Path -LiteralPath $p) -and -not (Test-Ours $n) -and ((Hash $p) -ne $info.files.$n)){Stop-With 'هناك تعديل آخر يستخدم أسماء الملفات نفسها. أزله أولًا. لم يتغيّر شيء.' "Another mod already uses $p. Remove it first. Nothing was changed." 6}}
    # remember which folders are new, so uninstall can take back exactly those
    $made=@();if($old){$made=@($old.made)}else{$c=$dst;while($c.Length -gt $data.Length){if(-not (Test-Path -LiteralPath $c)){$made+=$c.Substring($data.Length+1)};$c=Split-Path -Parent $c}}
    New-Item -ItemType Directory -Force -Path $dst|Out-Null
    $files=@{};foreach($n in $Names){$files[$n]=$info.files.$n}
    foreach($n in $Names){$t=Join-Path $dst "$n.tmp";Copy-Item -LiteralPath (Join-Path $Here "files\$n") -Destination $t -Force;if((Hash $t) -ne $info.files.$n){Remove-Item -LiteralPath $t -Force;Stop-With 'فشل النسخ. تأكد من وجود مساحة كافية.' "Copy failed: $n" 7}}
    [IO.File]::WriteAllText($rec,(@{version=$info.version;files=$files;made=$made}|ConvertTo-Json),(New-Object Text.UTF8Encoding($false)))
    foreach($n in $Names){Move-Item -LiteralPath (Join-Path $dst "$n.tmp") -Destination (Join-Path $dst $n) -Force}
    Write-Host '';Write-Host "اكتمل تثبيت التعريب $($info.version)." -ForegroundColor Green
    Write-Host 'داخل اللعبة: Settings ثم Language ثم Text ثم اختر «العربية».'
    Write-Host "Installed. In game: Settings > Language > Text > العربية" -ForegroundColor DarkGray
}else{
    if(-not $old){Stop-With 'التعريب غير مثبّت هنا.' 'The Arabic mod is not installed here.' 8}
    $left=@();foreach($n in $Names){$p=Join-Path $dst $n;if(Test-Path -LiteralPath $p){if(Test-Ours $n){Remove-Item -LiteralPath $p -Force}else{$left+=$n}}}
    foreach($m in @($old.made)|Sort-Object Length -Descending){$p=Join-Path $data $m;if($m -and (Test-Path -LiteralPath $p) -and -not (Get-ChildItem -LiteralPath $p -Force)){Remove-Item -LiteralPath $p -Force}}
    Remove-Item -LiteralPath $rec -Force
    Write-Host '';Write-Host 'أُزيل التعريب، وعادت اللعبة كما كانت.' -ForegroundColor Green
    Write-Host 'Removed. The game is back to its original state.' -ForegroundColor DarkGray
    if($left){Write-Host "ملفات غيّرها برنامج آخر فتركتها: $($left -join ', ')" -ForegroundColor Yellow}
}
exit 0
