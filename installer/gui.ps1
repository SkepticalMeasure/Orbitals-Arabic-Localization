# Orbitals Arabic GUI Installer (WPF, zero external dependencies)
# Styled to match Orbitals' in-game menus: Changa font, crimson slanted panel,
# glowing ice-blue selected buttons, and starry start-screen nebula background.
param(
    [string]$Game = '',
    [string]$PreviewOut = '',
    [string]$Lang = 'ar',
    [switch]$DotSourceOnly
)
$ErrorActionPreference = 'Stop'

$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$AssetsDir = Join-Path $Here 'assets'
$Rel = 'Orbitals\Content\Paks'
$ModNames = @('Orbitals-Switch2_P.pak', 'Orbitals-Switch2_P.ucas', 'Orbitals-Switch2_P.utoc')
$CoreScript = Join-Path $Here 'core.ps1'
$ManifestPath = Join-Path $Here 'manifest.json'
$Manifest = $null
if (Test-Path -LiteralPath $ManifestPath) {
    $Manifest = Get-Content -LiteralPath $ManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
}
$ModVersion = if ($Manifest -and $Manifest.version) { [string]$Manifest.version } else { '1.0' }
$TargetGame = if ($Manifest -and $Manifest.game) { [string]$Manifest.game } else { '1.0.5' }

function Get-FileSha256([string]$Path) {
    $sha = [Security.Cryptography.SHA256]::Create()
    $fs = [IO.File]::OpenRead($Path)
    try {
        return (($sha.ComputeHash($fs) | ForEach-Object { $_.ToString('x2') }) -join '')
    } finally {
        $fs.Dispose()
        $sha.Dispose()
    }
}

function Get-SliceSha256([string]$Path, [long]$Offset, [long]$Size) {
    $sha = [Security.Cryptography.SHA256]::Create()
    $fs = [IO.File]::OpenRead($Path)
    try {
        $fs.Seek($Offset, [IO.SeekOrigin]::Begin) | Out-Null
        $buf = New-Object byte[] (4 * 1024 * 1024)
        $rem = $Size
        while ($rem -gt 0) {
            $want = [int][Math]::Min($buf.Length, $rem)
            $got = $fs.Read($buf, 0, $want)
            if ($got -le 0) { throw "Unexpected EOF reading $Path" }
            $sha.TransformBlock($buf, 0, $got, $buf, 0) | Out-Null
            $rem -= $got
        }
        $sha.TransformFinalBlock($buf, 0, 0) | Out-Null
        return (($sha.Hash | ForEach-Object { $_.ToString('x2') }) -join '')
    } finally {
        $fs.Dispose()
        $sha.Dispose()
    }
}

function Test-LiftoffDir([string]$Dir) {
    if ([string]::IsNullOrWhiteSpace($Dir)) { return $false }
    try {
        return (Test-Path -LiteralPath (Join-Path $Dir "Orbitals_data\romfs\$Rel\Orbitals-Switch2.utoc"))
    } catch { return $false }
}

function Test-OrbitDir([string]$Dir) {
    if ([string]::IsNullOrWhiteSpace($Dir)) { return $false }
    try {
        $packed = Join-Path $Dir 'romfs_packed'
        $hasPacked = (Test-Path -LiteralPath (Join-Path $packed 'romfs.bin')) -and (Test-Path -LiteralPath (Join-Path $packed 'index.json'))
        $hasApp = (Test-Path -LiteralPath (Join-Path $Dir 'orbitals.exe')) -or (Test-Path -LiteralPath (Join-Path $Dir 'bin\st-recomp.exe')) -or (Test-Path -LiteralPath (Join-Path $Dir 'tools\build_game.py'))
        return ($hasPacked -and $hasApp)
    } catch { return $false }
}

function Test-LooseDir([string]$Dir) {
    if ([string]::IsNullOrWhiteSpace($Dir)) { return $false }
    try {
        return (Test-Path -LiteralPath (Join-Path $Dir "$Rel\Orbitals-Switch2.utoc"))
    } catch { return $false }
}

function Resolve-TargetInfo([string]$Dir) {
    if ([string]::IsNullOrWhiteSpace($Dir)) { return $null }
    $clean = $Dir.Trim().Trim('"')
    if (-not $clean) { return $null }
    $candidates = @($clean, (Join-Path $clean 'games\Orbitals'))
    $parent = Split-Path -Parent $clean
    if ($parent) { $candidates += $parent }
    foreach ($c in $candidates) {
        if (Test-LiftoffDir $c) { return @{ Port = 'liftoff'; Root = (Resolve-Path -LiteralPath $c).ProviderPath } }
        if (Test-OrbitDir $c) { return @{ Port = 'orbit'; Root = (Resolve-Path -LiteralPath $c).ProviderPath } }
    }
    foreach ($c in $candidates) {
        if (Test-LooseDir $c) { return @{ Port = 'loose'; Root = (Resolve-Path -LiteralPath $c).ProviderPath } }
    }
    return $null
}

function Resolve-GameDir([string]$Dir) {
    $t = Resolve-TargetInfo $Dir
    if ($t) { return $t.Root }
    return $null
}

function Find-InitialGameDir([string]$ArgGame) {
    if ($ArgGame) {
        $r = Resolve-GameDir $ArgGame
        if ($r) { return $r }
        return $ArgGame.Trim().Trim('"')
    }
    foreach ($probe in @($Here, (Split-Path -Parent $Here))) {
        $r = Resolve-GameDir $probe
        if ($r) { return $r }
    }
    foreach ($drive in @('C', 'D', 'E', 'F', 'G')) {
        foreach ($baseName in @('Games\Orbitals', 'Games\SteelTemple Orbitals', 'Games\ORBIT')) {
            $root = "${drive}:\$baseName"
            if (-not (Test-Path -LiteralPath $root)) { continue }
            $r = Resolve-GameDir $root
            if ($r) { return $r }
            foreach ($sub in (Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue)) {
                $r = Resolve-GameDir $sub.FullName
                if ($r) { return $r }
            }
        }
    }
    foreach ($la in @($env:LOCALAPPDATA)) {
        if (-not $la) { continue }
        foreach ($sub in (Get-ChildItem -LiteralPath $la -Directory -Filter 'SteelTemple*' -ErrorAction SilentlyContinue)) {
            $r = Resolve-GameDir $sub.FullName
            if ($r) { return $r }
        }
    }
    return ''
}

function Test-GameRunning([string]$GameDir) {
    $norm = $GameDir.TrimEnd('\')
    foreach ($p in (Get-Process -Name 'Orbitals' -ErrorAction SilentlyContinue)) {
        $pp = $null
        try { $pp = $p.Path } catch {}
        if (-not $pp) { continue }
        if ($pp.StartsWith($norm + '\', [StringComparison]::OrdinalIgnoreCase)) { return $true }
        $marker = Join-Path (Split-Path -Parent $pp) '.orbitals-installation'
        if (Test-Path -LiteralPath $marker) {
            try {
                $origin = (Get-Content -LiteralPath $marker -TotalCount 1 -Encoding UTF8).Trim().TrimEnd('\')
                if ($origin -ieq $norm) { return $true }
            } catch {}
        }
    }
    return $false
}

function Inspect-GameFolder([string]$InputDir, [switch]$SkipModHash) {
    $res = @{
        State = 'none'
        GameDir = ''
        InstalledVersion = ''
        DetailAr = ''
        DetailEn = ''
        HasRecord = $false
        CanInstall = $false
        CanUninstall = $false
    }

    if (-not $SkipModHash) {
        if (-not $Manifest -or -not (Test-Path -LiteralPath $CoreScript)) {
            $res.State = 'damaged'
            $res.DetailAr = 'ملفات المثبت ناقصة (manifest.json أو core.ps1).'
            $res.DetailEn = 'Installer files missing (manifest.json or core.ps1).'
            return $res
        }
        foreach ($n in $ModNames) {
            $mf = Join-Path $Here "files\$n"
            if (-not (Test-Path -LiteralPath $mf) -or ((Get-FileSha256 $mf) -ne $Manifest.files.$n)) {
                $res.State = 'damaged'
                $res.DetailAr = "ملفات التعريب ناقصة أو تالفة ($n). أعد تنزيل الحزمة."
                $res.DetailEn = "Mod file missing or damaged ($n). Please re-download."
                return $res
            }
        }
    }

    if ([string]::IsNullOrWhiteSpace($InputDir)) {
        $res.State = 'none'
        $res.DetailAr = 'اختر مجلد اللعبة (الذي يحتوي على Orbitals.exe) أو أسقطه داخل النافذة.'
        $res.DetailEn = 'Select the folder holding Orbitals.exe, or drag and drop it onto this window.'
        return $res
    }

    $tInfo = Resolve-TargetInfo $InputDir
    if (-not $tInfo) {
        $res.State = 'not_found'
        $res.DetailAr = 'لم يُعثر على مجلد Liftoff أو ORBIT أو romfs في هذا المسار.'
        $res.DetailEn = 'No Liftoff, ORBIT, or loose romfs folder was found at this path.'
        return $res
    }
    $g = $tInfo.Root
    $port = $tInfo.Port
    $portLabel = switch ($port) { 'liftoff' { 'Liftoff' } 'orbit' { 'SteelTemple ORBIT' } default { 'RomFS' } }
    $res.GameDir = $g
    $res.Port = $port

    if ($port -eq 'orbit') {
        $rec = Join-Path $g 'arabic_mod.json'
        $old = $null
        if (Test-Path -LiteralPath $rec) {
            try {
                $old = Get-Content -LiteralPath $rec -Raw -Encoding UTF8 | ConvertFrom-Json
                $res.HasRecord = $true
                $res.InstalledVersion = [string]$old.version
                $res.CanUninstall = $true
            } catch { $old = $null }
        }
        if (Test-GameRunning $g) {
            $res.State = 'running'
            $res.DetailAr = 'اللعبة مفتوحة حاليًا. أغلقها ثم اضغط «تحديث».'
            $res.DetailEn = 'Orbitals is currently running. Close it and click Refresh.'
            $res.CanUninstall = $false
            return $res
        }
        $romfsBin = Join-Path $g 'romfs_packed\romfs.bin'
        $idxJson = Get-Content -LiteralPath (Join-Path $g 'romfs_packed\index.json') -Raw -Encoding UTF8 | ConvertFrom-Json
        $byPath = @{}
        foreach ($e in $idxJson.files) { $byPath[$e.path] = $e }
        $baseKey = 'Orbitals/Content/Paks/Orbitals-Switch2.utoc'
        if ($Manifest -and ((-not $byPath.ContainsKey($baseKey)) -or ((Get-SliceSha256 $romfsBin ([long]$byPath[$baseKey].offset) ([long]$byPath[$baseKey].size)) -ne $Manifest.game_utoc))) {
            $res.State = 'wrong_version'
            $res.DetailAr = "إصدار اللعبة ($portLabel) لا يطابق الإصدار المدعوم ($TargetGame). لم يتغير شيء."
            $res.DetailEn = "Game version ($portLabel) does not match supported $TargetGame. Nothing will be changed."
            return $res
        }
        $allSamePackage = $true
        $conflictFile = $null
        foreach ($n in $ModNames) {
            $k = "Orbitals/Content/Paks/$n"
            if ($byPath.ContainsKey($k)) {
                $h = Get-SliceSha256 $romfsBin ([long]$byPath[$k].offset) ([long]$byPath[$k].size)
                $isPackage = $Manifest -and ($h -eq $Manifest.files.$n)
                $isOldOurs = $old -and ($old.files.$n -eq $h)
                if (-not $isPackage -and -not $isOldOurs) { $conflictFile = $n; break }
                if (-not $isPackage) { $allSamePackage = $false }
            } else {
                $allSamePackage = $false
            }
        }
        if ($conflictFile) {
            $res.State = 'conflict'
            $res.DetailAr = "يوجد تعديل آخر يستخدم الملف ($conflictFile). أزله أولًا."
            $res.DetailEn = "Another mod already uses ($conflictFile). Remove it first."
            return $res
        }
        $res.CanInstall = $true
        if ($res.HasRecord -and $allSamePackage) {
            $res.State = 'installed'
            $res.DetailAr = "التعريب مثبت ($portLabel — الإصدار $($res.InstalledVersion)) ومطابق لهذه الحزمة."
            $res.DetailEn = "Arabic mod is installed ($portLabel — v$($res.InstalledVersion)) and up to date."
        } elseif ($res.HasRecord) {
            $res.State = 'upgrade'
            $res.DetailAr = "تم رصد نسخة سابقة ($portLabel — $($res.InstalledVersion)). اضغط للتحديث."
            $res.DetailEn = "An earlier build ($portLabel — v$($res.InstalledVersion)) is installed. Ready to update."
        } else {
            $res.State = 'ready'
            $res.DetailAr = "تم اكتشاف $portLabel ($TargetGame). جاهز للدمج وإعادة ربط orbitals.exe (~15 ثانية)."
            $res.DetailEn = "Detected $portLabel ($TargetGame). Ready to append mod and relink orbitals.exe (~15s)."
        }
        return $res
    }

    $data = if ($port -eq 'liftoff') { Join-Path $g 'Orbitals_data' } else { $g }
    $dst = if ($port -eq 'liftoff') { Join-Path $data "romfs\$Rel" } else { Join-Path $g $Rel }
    $rec = Join-Path $data 'arabic_mod.json'
    $old = $null
    if (Test-Path -LiteralPath $rec) {
        try {
            $old = Get-Content -LiteralPath $rec -Raw -Encoding UTF8 | ConvertFrom-Json
            $res.HasRecord = $true
            $res.InstalledVersion = [string]$old.version
            $res.CanUninstall = $true
        } catch {
            $old = $null
        }
    }

    if (Test-GameRunning $g) {
        $res.State = 'running'
        $res.DetailAr = 'اللعبة مفتوحة حاليًا. أغلقها ثم اضغط «تحديث».'
        $res.DetailEn = 'Orbitals is currently running. Close it and click Refresh.'
        $res.CanUninstall = $false
        return $res
    }

    if ($Manifest) {
        $utocPath = Join-Path $dst 'Orbitals-Switch2.utoc'
        if ((Get-FileSha256 $utocPath) -ne $Manifest.game_utoc) {
            $res.State = 'wrong_version'
            $res.DetailAr = "إصدار اللعبة ($portLabel) لا يطابق الإصدار المدعوم ($TargetGame). لم يتغير شيء."
            $res.DetailEn = "Game version ($portLabel) does not match supported $TargetGame. Nothing will be changed."
            return $res
        }
    }

    $allSamePackage = $true
    $conflictFile = $null
    foreach ($n in $ModNames) {
        $p = Join-Path $dst $n
        if (Test-Path -LiteralPath $p) {
            $h = Get-FileSha256 $p
            $isPackage = $Manifest -and ($h -eq $Manifest.files.$n)
            $isOldOurs = $old -and ($old.files.$n -eq $h)
            if (-not $isPackage -and -not $isOldOurs) {
                $conflictFile = $n
                break
            }
            if (-not $isPackage) { $allSamePackage = $false }
        } else {
            $allSamePackage = $false
        }
    }

    if ($conflictFile) {
        $res.State = 'conflict'
        $res.DetailAr = "يوجد تعديل آخر يستخدم الملف ($conflictFile). أزله أولًا."
        $res.DetailEn = "Another mod already uses ($conflictFile). Remove it first."
        return $res
    }

    $res.CanInstall = $true
    if ($res.HasRecord -and $allSamePackage) {
        $res.State = 'installed'
        $res.DetailAr = "التعريب مثبت ($portLabel — الإصدار $($res.InstalledVersion)) ومطابق لهذه الحزمة."
        $res.DetailEn = "Arabic mod is installed ($portLabel — v$($res.InstalledVersion)) and matches this package."
    } elseif ($res.HasRecord) {
        $res.State = 'upgrade'
        $res.DetailAr = "تم رصد نسخة سابقة مثبتة ($portLabel — $($res.InstalledVersion)). اضغط للتحديث."
        $res.DetailEn = "An earlier build ($portLabel — v$($res.InstalledVersion)) is installed. Ready to update."
    } else {
        $res.State = 'ready'
        $res.DetailAr = "تم اكتشاف $portLabel ($TargetGame). جاهز للتثبيت."
        $res.DetailEn = "Detected $portLabel ($TargetGame). Ready to install."
    }
    return $res
}

if ($DotSourceOnly) { return }

Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Windows.Forms

# Load bundled Changa font (matches in-game menus, zero system install needed)
$ChangaFont = New-Object System.Windows.Media.FontFamily('Segoe UI, Tahoma, Arial')
if (Test-Path -LiteralPath (Join-Path $AssetsDir 'Changa-SemiBold.ttf')) {
    $fontUri = New-Object Uri(($AssetsDir.TrimEnd('\') + '\'), [UriKind]::Absolute)
    $ChangaFont = New-Object System.Windows.Media.FontFamily($fontUri, './#Changa')
}

$BgBrush = $null
$BgPath = Join-Path $AssetsDir 'bg_starfield.jpg'
if (Test-Path -LiteralPath $BgPath) {
    $bmp = New-Object System.Windows.Media.Imaging.BitmapImage
    $bmp.BeginInit()
    $bmp.CacheOption = [System.Windows.Media.Imaging.BitmapCacheOption]::OnLoad
    $bmp.UriSource = New-Object Uri($BgPath, [UriKind]::Absolute)
    $bmp.EndInit()
    $bmp.Freeze()
    $BgBrush = New-Object System.Windows.Media.ImageBrush($bmp)
    $BgBrush.Stretch = [System.Windows.Media.Stretch]::UniformToFill
}

$Strings = @{
    ar = @{
        WindowTitle = 'مثبت تعريب Orbitals — مدارات'
        Title = 'تعريب Orbitals — مدارات'
        Subtitle = "الإصدار $ModVersion  •  Orbitals $TargetGame"
        LangBtn = 'EN'
        FontBadge = 'Changa  •  Scheherazade New (SIL OFL 1.1)'
        FolderLabel = 'مجلد اللعبة (الذي يحتوي على Orbitals.exe)'
        Browse = 'استعراض…'
        Refresh = 'تحديث'
        DropHint = 'يمكنك سحب مجلد اللعبة وإفلاته مباشرة داخل هذه النافذة'
        InstallBtn = 'تثبيت التعريب'
        ReinstallBtn = 'إعادة التثبيت'
        UpdateBtn = 'تحديث التعريب'
        UninstallBtn = 'إزالة التعريب'
        LicensesBtn = 'التراخيص'
        OpenFolderBtn = 'فتح مجلد اللعبة'
        InfoTitle = 'ماذا يضيف المثبت؟'
        InfoLine1 = '• يدعم Liftoff (إضافة 3 ملفات _P) و SteelTemple ORBIT (دمج في romfs.bin + إعادة ربط تلقائية).'
        InfoLine2 = '• يضيف «العربية» كلغة مستقلة مع واجهة RTL وشعار مدارات، وتبقى الإنجليزية كما هي.'
        InfoLine3 = '• اللغة الكورية غير متاحة ما دام التعريب مثبتًا.'
        WorkingInstall = 'جارٍ تثبيت التعريب والتحقق من البصمات…'
        WorkingUninstall = 'جارٍ إزالة ملفات التعريب…'
        SuccessInstallTitle = 'اكتمل تثبيت التعريب بنجاح!'
        SuccessInstallBody = 'شغل اللعبة، ثم فعل العربية من المسار التالي:'
        SuccessInstallPath = 'Settings  >  Language  >  Text  >  العربية'
        SuccessUninstallTitle = 'أزيل التعريب بنجاح'
        SuccessUninstallBody = 'عادت ملفات اللعبة كما كانت، ولم يمس الحفظ ولا الملفات الأصلية.'
        ErrorTitle = 'تعذر إتمام العملية'
        Badge = @{
            none = 'اختر المجلد'
            not_found = 'غير موجود'
            running = 'اللعبة مفتوحة'
            wrong_version = 'إصدار غير مدعوم'
            damaged = 'حزمة تالفة'
            conflict = 'تعارض مع مود'
            ready = 'جاهز للتثبيت'
            installed = 'مثبت'
            upgrade = 'تحديث متاح'
            busy = 'جارٍ التنفيذ'
            success = 'تم بنجاح'
            error = 'خطأ'
        }
    }
    en = @{
        WindowTitle = 'Orbitals Arabic Installer — Madarat'
        Title = 'Orbitals Arabic — Madarat'
        Subtitle = "Version $ModVersion  •  Orbitals $TargetGame"
        LangBtn = 'العربية'
        FontBadge = 'Changa  •  Scheherazade New (SIL OFL 1.1)'
        FolderLabel = 'Game folder (containing Orbitals.exe)'
        Browse = 'Browse…'
        Refresh = 'Refresh'
        DropHint = 'You can drag and drop the game folder anywhere onto this window'
        InstallBtn = 'Install Arabic Mod'
        ReinstallBtn = 'Reinstall'
        UpdateBtn = 'Update Mod'
        UninstallBtn = 'Uninstall'
        LicensesBtn = 'Licenses'
        OpenFolderBtn = 'Open Game Folder'
        InfoTitle = 'What does this installer do?'
        InfoLine1 = '• Supports Liftoff (3 _P files in romfs) & SteelTemple ORBIT (append to romfs.bin + auto-relink).'
        InfoLine2 = '• Adds العربية as a separate language with RTL menus and the Madarat title logo.'
        InfoLine3 = '• Korean is unavailable while the mod is installed.'
        WorkingInstall = 'Installing Arabic mod and verifying SHA-256 hashes…'
        WorkingUninstall = 'Removing Arabic mod files…'
        SuccessInstallTitle = 'Arabic mod installed successfully!'
        SuccessInstallBody = 'Launch the game and enable Arabic here:'
        SuccessInstallPath = 'Settings  >  Language  >  Text  >  العربية'
        SuccessUninstallTitle = 'Arabic mod removed'
        SuccessUninstallBody = 'Only mod files were deleted. Your game files and saves were untouched.'
        ErrorTitle = 'Operation failed'
        Badge = @{
            none = 'Select folder'
            not_found = 'Not found'
            running = 'Game running'
            wrong_version = 'Wrong version'
            damaged = 'Damaged files'
            conflict = 'Mod conflict'
            ready = 'Ready'
            installed = 'Installed'
            upgrade = 'Update ready'
            busy = 'Working…'
            success = 'Success'
            error = 'Error'
        }
    }
}

$BadgePalette = @{
    none = @('#CBD6EC', '#660A182D', '#4D86C6F8')
    not_found = @('#FFE4E8', '#99B22F35', '#FF8E95')
    running = @('#FEF3C7', '#9992400E', '#FCD34D')
    wrong_version = @('#FFE4E8', '#99B22F35', '#FF8E95')
    damaged = @('#FFE4E8', '#99B22F35', '#FF8E95')
    conflict = @('#FFE4E8', '#99B22F35', '#FF8E95')
    ready = @('#DCFCE7', '#8810543E', '#4ADE80')
    installed = @('#DCFCE7', '#8810543E', '#4ADE80')
    upgrade = @('#E0F2FE', '#88144E78', '#86C6F8')
    busy = @('#E0F2FE', '#88144E78', '#86C6F8')
    success = @('#DCFCE7', '#8810543E', '#4ADE80')
    error = @('#FFE4E8', '#99B22F35', '#FF8E95')
}

$BrushConv = New-Object System.Windows.Media.BrushConverter
function New-Brush([string]$Hex) { return $BrushConv.ConvertFromString($Hex) }

$Xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="Orbitals Arabic Installer"
        Width="708" Height="642"
        ResizeMode="CanMinimize"
        WindowStartupLocation="CenterScreen"
        Background="#060D1A"
        AllowDrop="True"
        UseLayoutRounding="True"
        SnapsToDevicePixels="True">
    <Window.Resources>
        <!-- Orbitals in-game glowing ice-blue selected button -->
        <Style x:Key="PrimaryBtn" TargetType="Button">
            <Setter Property="Foreground" Value="#FFFFFF"/>
            <Setter Property="FontSize" Value="15"/>
            <Setter Property="FontWeight" Value="ExtraBold"/>
            <Setter Property="Padding" Value="28,9"/>
            <Setter Property="Cursor" Value="Hand"/>
            <Setter Property="BorderThickness" Value="0"/>
            <Setter Property="Template">
                <Setter.Value>
                    <ControlTemplate TargetType="Button">
                        <Border x:Name="Bd" CornerRadius="10" Padding="{TemplateBinding Padding}" BorderThickness="1.5" BorderBrush="#E1F2FF">
                            <Border.Background>
                                <LinearGradientBrush StartPoint="0,0" EndPoint="0,1">
                                    <GradientStop Color="#9ECEFC" Offset="0.0"/>
                                    <GradientStop Color="#77BAF8" Offset="0.5"/>
                                    <GradientStop Color="#5FA0EE" Offset="1.0"/>
                                </LinearGradientBrush>
                            </Border.Background>
                            <Border.Effect>
                                <DropShadowEffect x:Name="Glow" Color="#66B8FF" BlurRadius="18" ShadowDepth="0" Opacity="0.82"/>
                            </Border.Effect>
                            <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center">
                                <ContentPresenter.Effect>
                                    <DropShadowEffect Color="#14325C" BlurRadius="4" ShadowDepth="1" Opacity="0.7"/>
                                </ContentPresenter.Effect>
                            </ContentPresenter>
                        </Border>
                        <ControlTemplate.Triggers>
                            <Trigger Property="IsMouseOver" Value="True">
                                <Setter TargetName="Bd" Property="BorderBrush" Value="#FFFFFF"/>
                                <Setter TargetName="Bd" Property="Background">
                                    <Setter.Value>
                                        <LinearGradientBrush StartPoint="0,0" EndPoint="0,1">
                                            <GradientStop Color="#B8DCFF" Offset="0.0"/>
                                            <GradientStop Color="#89C6FB" Offset="0.5"/>
                                            <GradientStop Color="#6FAFF4" Offset="1.0"/>
                                        </LinearGradientBrush>
                                    </Setter.Value>
                                </Setter>
                            </Trigger>
                            <Trigger Property="IsPressed" Value="True">
                                <Setter TargetName="Bd" Property="Background">
                                    <Setter.Value>
                                        <LinearGradientBrush StartPoint="0,0" EndPoint="0,1">
                                            <GradientStop Color="#68AAF0" Offset="0.0"/>
                                            <GradientStop Color="#5291DB" Offset="1.0"/>
                                        </LinearGradientBrush>
                                    </Setter.Value>
                                </Setter>
                            </Trigger>
                            <Trigger Property="IsEnabled" Value="False">
                                <Setter TargetName="Bd" Property="Background" Value="#5512203A"/>
                                <Setter TargetName="Bd" Property="BorderBrush" Value="#33FFFFFF"/>
                                <Setter TargetName="Bd" Property="Effect" Value="{x:Null}"/>
                                <Setter Property="Foreground" Value="#7B8DAD"/>
                            </Trigger>
                        </ControlTemplate.Triggers>
                    </ControlTemplate>
                </Setter.Value>
            </Setter>
        </Style>

        <!-- Orbitals in-game unselected translucent menu pill -->
        <Style x:Key="SecondaryBtn" TargetType="Button">
            <Setter Property="Background" Value="#8A081224"/>
            <Setter Property="Foreground" Value="#F2ECE4"/>
            <Setter Property="FontSize" Value="13.5"/>
            <Setter Property="FontWeight" Value="SemiBold"/>
            <Setter Property="Padding" Value="16,8"/>
            <Setter Property="Cursor" Value="Hand"/>
            <Setter Property="BorderBrush" Value="#55FFFFFF"/>
            <Setter Property="BorderThickness" Value="1"/>
            <Setter Property="Template">
                <Setter.Value>
                    <ControlTemplate TargetType="Button">
                        <Border x:Name="Bd" Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}" BorderThickness="{TemplateBinding BorderThickness}" CornerRadius="8" Padding="{TemplateBinding Padding}">
                            <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
                        </Border>
                        <ControlTemplate.Triggers>
                            <Trigger Property="IsMouseOver" Value="True">
                                <Setter TargetName="Bd" Property="Background" Value="#7086C6F8"/>
                                <Setter TargetName="Bd" Property="BorderBrush" Value="#D8EEFF"/>
                            </Trigger>
                            <Trigger Property="IsPressed" Value="True">
                                <Setter TargetName="Bd" Property="Background" Value="#995EA0E8"/>
                            </Trigger>
                            <Trigger Property="IsEnabled" Value="False">
                                <Setter TargetName="Bd" Property="Background" Value="#440B1426"/>
                                <Setter TargetName="Bd" Property="BorderBrush" Value="#25FFFFFF"/>
                                <Setter Property="Foreground" Value="#6E7F9E"/>
                            </Trigger>
                        </ControlTemplate.Triggers>
                    </ControlTemplate>
                </Setter.Value>
            </Setter>
        </Style>

        <!-- Header language toggle pill -->
        <Style x:Key="HeaderBtn" TargetType="Button">
            <Setter Property="Background" Value="#550A0E1B"/>
            <Setter Property="Foreground" Value="#F2ECE4"/>
            <Setter Property="FontSize" Value="12.5"/>
            <Setter Property="FontWeight" Value="SemiBold"/>
            <Setter Property="Padding" Value="14,5"/>
            <Setter Property="Cursor" Value="Hand"/>
            <Setter Property="BorderBrush" Value="#66F2ECE4"/>
            <Setter Property="BorderThickness" Value="1"/>
            <Setter Property="Template">
                <Setter.Value>
                    <ControlTemplate TargetType="Button">
                        <Border x:Name="Bd" Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}" BorderThickness="{TemplateBinding BorderThickness}" CornerRadius="8" Padding="{TemplateBinding Padding}">
                            <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
                        </Border>
                        <ControlTemplate.Triggers>
                            <Trigger Property="IsMouseOver" Value="True">
                                <Setter TargetName="Bd" Property="Background" Value="#6686C6F8"/>
                                <Setter TargetName="Bd" Property="BorderBrush" Value="#E1F2FF"/>
                            </Trigger>
                        </ControlTemplate.Triggers>
                    </ControlTemplate>
                </Setter.Value>
            </Setter>
        </Style>
    </Window.Resources>

    <Grid x:Name="RootGrid" Background="#060D1A" FlowDirection="RightToLeft">
        <Grid.RowDefinitions>
            <RowDefinition Height="148"/>
            <RowDefinition Height="*"/>
            <RowDefinition Height="80"/>
        </Grid.RowDefinitions>

        <!-- Slanted Orbitals Crimson #B22F35 Hero Header over starfield -->
        <Grid Grid.Row="0" Margin="0,0,0,6">
            <Polygon Points="0,0 708,0 708,118 0,140" Stretch="Fill">
                <Polygon.Fill>
                    <LinearGradientBrush StartPoint="0,0" EndPoint="1,1">
                        <GradientStop Color="#C4363C" Offset="0.0"/>
                        <GradientStop Color="#B22F35" Offset="0.55"/>
                        <GradientStop Color="#8E2228" Offset="1.0"/>
                    </LinearGradientBrush>
                </Polygon.Fill>
                <Polygon.Effect>
                    <DropShadowEffect Color="#000000" BlurRadius="22" ShadowDepth="6" Direction="270" Opacity="0.55"/>
                </Polygon.Effect>
            </Polygon>
            <!-- Subtle warm cream accent line hugging the exact diagonal cut -->
            <Polyline Points="0,22 708,0" Height="22" Stroke="#75F2ECE4" StrokeThickness="1.5" Stretch="Fill" VerticalAlignment="Bottom" Margin="0,0,0,2"/>

            <Grid Margin="26,12,26,22">
                <Grid.ColumnDefinitions>
                    <ColumnDefinition Width="Auto"/>
                    <ColumnDefinition Width="*"/>
                    <ColumnDefinition Width="Auto"/>
                </Grid.ColumnDefinitions>

                <!-- Orbitals 4-point star emblem -->
                <Border Grid.Column="0" Width="62" Height="62" CornerRadius="14" Background="#80210A10" BorderBrush="#66F2ECE4" BorderThickness="1.2" VerticalAlignment="Center">
                    <Viewbox Width="46" Height="46" Margin="4">
                        <Canvas Width="100" Height="100">
                            <Path Data="M50,2 L57,43 L98,50 L57,57 L50,98 L43,57 L2,50 L43,43 Z" Fill="#E63946"/>
                            <Path Data="M50,20 L54,46 L80,50 L54,54 L50,80 L46,54 L20,50 L46,46 Z" Fill="#F2ECE4"/>
                        </Canvas>
                    </Viewbox>
                </Border>

                <!-- Title & Subtitle -->
                <StackPanel Grid.Column="1" VerticalAlignment="Center" Margin="18,0,18,0">
                    <TextBlock x:Name="TitleText" Text="تعريب Orbitals — مدارات" FontSize="24" FontWeight="ExtraBold" Foreground="#F2ECE4">
                        <TextBlock.Effect>
                            <DropShadowEffect Color="#4A0F13" BlurRadius="6" ShadowDepth="2" Opacity="0.65"/>
                        </TextBlock.Effect>
                    </TextBlock>
                    <TextBlock x:Name="SubtitleText" Text="" FontSize="13" FontWeight="SemiBold" Foreground="#F9E5E6" Margin="0,1,0,0"/>
                    <Border x:Name="VariantBadge" CornerRadius="7" BorderThickness="1" Padding="10,3" Margin="0,6,0,0" HorizontalAlignment="Left" Background="#5A0B182E" BorderBrush="#77C9E6FF">
                        <TextBlock x:Name="VariantText" Text="" FontSize="11.5" FontWeight="SemiBold" Foreground="#E4F3FF"/>
                    </Border>
                </StackPanel>

                <!-- Language Toggle -->
                <Button x:Name="LangBtn" Grid.Column="2" Style="{StaticResource HeaderBtn}" Content="EN" MinWidth="74" VerticalAlignment="Top" Margin="0,2,0,0"/>
            </Grid>
        </Grid>

        <!-- Main Body: Frosted space-glass cards letting the starfield shine through -->
        <StackPanel Grid.Row="1" Margin="26,12,26,12">
            <!-- Card 1: Game Folder & Preflight Status -->
            <Border Background="#BD071224" BorderBrush="#4D86C6F8" BorderThickness="1.2" CornerRadius="12" Padding="20,16">
                <Border.Effect>
                    <DropShadowEffect Color="#000000" BlurRadius="16" ShadowDepth="4" Direction="270" Opacity="0.45"/>
                </Border.Effect>
                <StackPanel>
                    <Grid>
                        <Grid.ColumnDefinitions>
                            <ColumnDefinition Width="*"/>
                            <ColumnDefinition Width="Auto"/>
                        </Grid.ColumnDefinitions>
                        <TextBlock x:Name="FolderLabel" Grid.Column="0" Text="" FontSize="14.5" FontWeight="ExtraBold" Foreground="#F2ECE4" VerticalAlignment="Center"/>
                        <Border x:Name="StatusBadge" Grid.Column="1" CornerRadius="10" BorderThickness="1.2" Padding="13,3" Background="#660A182D" BorderBrush="#4D86C6F8">
                            <TextBlock x:Name="StatusBadgeText" Text="" FontSize="12" FontWeight="SemiBold" Foreground="#CBD6EC"/>
                        </Border>
                    </Grid>

                    <Grid Margin="0,12,0,0">
                        <Grid.ColumnDefinitions>
                            <ColumnDefinition Width="*"/>
                            <ColumnDefinition Width="Auto"/>
                            <ColumnDefinition Width="Auto"/>
                        </Grid.ColumnDefinitions>
                        <Border Grid.Column="0" Background="#B0040A16" BorderBrush="#5586C6F8" BorderThickness="1" CornerRadius="8">
                            <TextBox x:Name="PathBox" FlowDirection="LeftToRight" Background="Transparent" Foreground="#F2ECE4" CaretBrush="#86C6F8" BorderThickness="0" Padding="11,9" FontSize="11.5" FontFamily="Consolas, Segoe UI" VerticalContentAlignment="Center"/>
                        </Border>
                        <Button x:Name="BrowseBtn" Grid.Column="1" Style="{StaticResource SecondaryBtn}" Content="استعراض…" Margin="8,0,0,0" MinWidth="96"/>
                        <Button x:Name="RefreshBtn" Grid.Column="2" Style="{StaticResource SecondaryBtn}" Content="تحديث" Margin="8,0,0,0" MinWidth="82"/>
                    </Grid>

                    <TextBlock x:Name="StatusDetail" Text="" FontSize="13" FontWeight="SemiBold" Foreground="#E2EAF8" Margin="0,11,0,0" TextWrapping="Wrap"/>
                    <TextBlock x:Name="DropHint" Text="" FontSize="11.5" Foreground="#9DB2D6" Margin="0,5,0,0" TextWrapping="Wrap"/>
                </StackPanel>
            </Border>

            <!-- Card 2: Info / Progress / Result -->
            <Border x:Name="ResultCard" Background="#BD071224" BorderBrush="#4D86C6F8" BorderThickness="1.2" CornerRadius="12" Padding="20,16" Margin="0,14,0,0" MinHeight="148">
                <Border.Effect>
                    <DropShadowEffect Color="#000000" BlurRadius="16" ShadowDepth="4" Direction="270" Opacity="0.45"/>
                </Border.Effect>
                <Grid>
                    <StackPanel x:Name="InfoPanel" Visibility="Visible" VerticalAlignment="Center">
                        <TextBlock x:Name="InfoTitle" Text="" FontSize="14.5" FontWeight="ExtraBold" Foreground="#F2ECE4" Margin="0,0,0,8"/>
                        <TextBlock x:Name="InfoLine1" Text="" FontSize="12.5" FontWeight="SemiBold" Foreground="#D4E0F4" TextWrapping="Wrap" Margin="0,0,0,4"/>
                        <TextBlock x:Name="InfoLine2" Text="" FontSize="12.5" FontWeight="SemiBold" Foreground="#D4E0F4" TextWrapping="Wrap" Margin="0,0,0,4"/>
                        <TextBlock x:Name="InfoLine3" Text="" FontSize="12.5" Foreground="#AEBEDB" TextWrapping="Wrap"/>
                    </StackPanel>

                    <StackPanel x:Name="BusyPanel" Visibility="Collapsed" VerticalAlignment="Center">
                        <TextBlock x:Name="BusyText" Text="" FontSize="14" FontWeight="ExtraBold" Foreground="#9ECEFC" Margin="0,0,0,12"/>
                        <ProgressBar x:Name="WorkBar" IsIndeterminate="True" Height="9" Background="#66040A16" Foreground="#86C6F8" BorderThickness="1" BorderBrush="#5586C6F8"/>
                    </StackPanel>

                    <StackPanel x:Name="OutcomePanel" Visibility="Collapsed" VerticalAlignment="Center">
                        <TextBlock x:Name="OutcomeTitle" Text="" FontSize="16" FontWeight="ExtraBold" Foreground="#4ADE80" Margin="0,0,0,5"/>
                        <TextBlock x:Name="OutcomeBody" Text="" FontSize="13" FontWeight="SemiBold" Foreground="#F2ECE4" TextWrapping="Wrap"/>
                        <WrapPanel Margin="0,12,0,0" VerticalAlignment="Center">
                            <Border x:Name="PathHintChip" FlowDirection="LeftToRight" Background="#8809231B" BorderBrush="#4ADE80" BorderThickness="1.2" CornerRadius="8" Padding="13,6" Margin="0,0,10,0" VerticalAlignment="Center" Visibility="Collapsed">
                                <TextBlock x:Name="PathHintText" Text="" FontSize="12.5" FontWeight="ExtraBold" Foreground="#DCFCE7"/>
                            </Border>
                            <Button x:Name="OpenFolderBtn" Style="{StaticResource SecondaryBtn}" Content="" VerticalAlignment="Center" Visibility="Collapsed"/>
                        </WrapPanel>
                    </StackPanel>
                </Grid>
            </Border>
        </StackPanel>

        <!-- Footer Action Bar: floating over starry space -->
        <Border Grid.Row="2" Background="#A8060E1E" BorderBrush="#3386C6F8" BorderThickness="0,1,0,0" Padding="26,14">
            <Grid>
                <Grid.ColumnDefinitions>
                    <ColumnDefinition Width="Auto"/>
                    <ColumnDefinition Width="*"/>
                    <ColumnDefinition Width="Auto"/>
                    <ColumnDefinition Width="Auto"/>
                </Grid.ColumnDefinitions>
                <Button x:Name="LicensesBtn" Grid.Column="0" Style="{StaticResource SecondaryBtn}" Content="" MinWidth="96"/>
                <Button x:Name="UninstallBtn" Grid.Column="2" Style="{StaticResource SecondaryBtn}" Content="" Margin="0,0,12,0" MinWidth="118"/>
                <Button x:Name="InstallBtn" Grid.Column="3" Style="{StaticResource PrimaryBtn}" Content="" MinWidth="156"/>
            </Grid>
        </Border>
    </Grid>
</Window>
'@

$reader = New-Object System.Xml.XmlNodeReader ([xml]$Xaml)
$Window = [Windows.Markup.XamlReader]::Load($reader)
$Window.FontFamily = $ChangaFont

$ctrl = @{}
foreach ($name in @(
    'RootGrid', 'TitleText', 'SubtitleText', 'VariantBadge', 'VariantText', 'LangBtn',
    'FolderLabel', 'StatusBadge', 'StatusBadgeText', 'PathBox', 'BrowseBtn', 'RefreshBtn',
    'StatusDetail', 'DropHint', 'ResultCard', 'InfoPanel', 'InfoTitle', 'InfoLine1', 'InfoLine2', 'InfoLine3',
    'BusyPanel', 'BusyText', 'WorkBar', 'OutcomePanel', 'OutcomeTitle', 'OutcomeBody', 'PathHintChip', 'PathHintText', 'OpenFolderBtn',
    'LicensesBtn', 'UninstallBtn', 'InstallBtn'
)) {
    $ctrl[$name] = $Window.FindName($name)
}

$ctrl.RootGrid.SetValue([System.Windows.Documents.TextElement]::FontFamilyProperty, $ChangaFont)
if ($BgBrush) {
    $ctrl.RootGrid.Background = $BgBrush
}

$script:CurLang = if ($Lang -eq 'en') { 'en' } else { 'ar' }
$script:CurStatus = $null
$script:IsBusy = $false
$script:OutcomeKind = ''
$script:OutcomeError = ''
$script:ActiveProc = $null
$script:ActiveMode = ''
$script:ActiveGameDir = ''

function Set-Badge([string]$Key) {
    $t = $Strings[$script:CurLang]
    $pal = $BadgePalette[$Key]
    $ctrl.StatusBadge.Background = New-Brush $pal[1]
    $ctrl.StatusBadge.BorderBrush = New-Brush $pal[2]
    $ctrl.StatusBadgeText.Foreground = New-Brush $pal[0]
    $ctrl.StatusBadgeText.Text = $t.Badge[$Key]
}

function Update-UI {
    $t = $Strings[$script:CurLang]
    $Window.Title = $t.WindowTitle
    $ctrl.RootGrid.FlowDirection = if ($script:CurLang -eq 'ar') { 'RightToLeft' } else { 'LeftToRight' }
    $ctrl.TitleText.Text = $t.Title
    $ctrl.SubtitleText.Text = $t.Subtitle
    $ctrl.LangBtn.Content = $t.LangBtn

    $ctrl.VariantText.Text = $t.FontBadge
    $ctrl.VariantText.Foreground = New-Brush '#E4F3FF'
    $ctrl.VariantBadge.Background = New-Brush '#660A182E'
    $ctrl.VariantBadge.BorderBrush = New-Brush '#889ECEFC'

    $ctrl.FolderLabel.Text = $t.FolderLabel
    $ctrl.BrowseBtn.Content = $t.Browse
    $ctrl.RefreshBtn.Content = $t.Refresh
    $ctrl.DropHint.Text = $t.DropHint
    $ctrl.InfoTitle.Text = $t.InfoTitle
    $ctrl.InfoLine1.Text = $t.InfoLine1
    $ctrl.InfoLine2.Text = $t.InfoLine2
    $ctrl.InfoLine3.Text = $t.InfoLine3
    $ctrl.LicensesBtn.Content = $t.LicensesBtn
    $ctrl.UninstallBtn.Content = $t.UninstallBtn
    $ctrl.OpenFolderBtn.Content = $t.OpenFolderBtn

    $st = $script:CurStatus
    if ($script:IsBusy) {
        Set-Badge 'busy'
        $ctrl.InfoPanel.Visibility = 'Collapsed'
        $ctrl.OutcomePanel.Visibility = 'Collapsed'
        $ctrl.BusyPanel.Visibility = 'Visible'
        $ctrl.ResultCard.Background = New-Brush '#BD0A1A36'
        $ctrl.ResultCard.BorderBrush = New-Brush '#8886C6F8'
        $ctrl.BusyText.Text = if ($script:ActiveMode -eq 'install') { $t.WorkingInstall } else { $t.WorkingUninstall }
        $ctrl.InstallBtn.IsEnabled = $false
        $ctrl.UninstallBtn.IsEnabled = $false
        $ctrl.BrowseBtn.IsEnabled = $false
        $ctrl.RefreshBtn.IsEnabled = $false
        $ctrl.PathBox.IsEnabled = $false
        return
    }

    $ctrl.BusyPanel.Visibility = 'Collapsed'
    $ctrl.BrowseBtn.IsEnabled = $true
    $ctrl.RefreshBtn.IsEnabled = $true
    $ctrl.PathBox.IsEnabled = $true

    if ($st) {
        $detail = if ($script:CurLang -eq 'ar') { $st.DetailAr } else { $st.DetailEn }
        $ctrl.StatusDetail.Text = $detail
        Set-Badge $st.State
        $ctrl.InstallBtn.IsEnabled = [bool]$st.CanInstall
        $ctrl.UninstallBtn.IsEnabled = [bool]$st.CanUninstall
        $ctrl.InstallBtn.Content = switch ($st.State) {
            'installed' { $t.ReinstallBtn }
            'upgrade'   { $t.UpdateBtn }
            default     { $t.InstallBtn }
        }
    }

    switch ($script:OutcomeKind) {
        'install_ok' {
            $ctrl.InfoPanel.Visibility = 'Collapsed'
            $ctrl.OutcomePanel.Visibility = 'Visible'
            $ctrl.ResultCard.Background = New-Brush '#C40A241E'
            $ctrl.ResultCard.BorderBrush = New-Brush '#774ADE80'
            $ctrl.OutcomeTitle.Foreground = New-Brush '#4ADE80'
            $ctrl.OutcomeTitle.Text = $t.SuccessInstallTitle
            $ctrl.OutcomeBody.Text = $t.SuccessInstallBody
            $ctrl.PathHintChip.Visibility = 'Visible'
            $ctrl.PathHintText.Text = $t.SuccessInstallPath
            $ctrl.OpenFolderBtn.Visibility = 'Visible'
            Set-Badge 'success'
        }
        'uninstall_ok' {
            $ctrl.InfoPanel.Visibility = 'Collapsed'
            $ctrl.OutcomePanel.Visibility = 'Visible'
            $ctrl.ResultCard.Background = New-Brush '#C40A241E'
            $ctrl.ResultCard.BorderBrush = New-Brush '#774ADE80'
            $ctrl.OutcomeTitle.Foreground = New-Brush '#4ADE80'
            $ctrl.OutcomeTitle.Text = $t.SuccessUninstallTitle
            $ctrl.OutcomeBody.Text = $t.SuccessUninstallBody
            $ctrl.PathHintChip.Visibility = 'Collapsed'
            $ctrl.OpenFolderBtn.Visibility = 'Collapsed'
            Set-Badge 'success'
        }
        'error' {
            $ctrl.InfoPanel.Visibility = 'Collapsed'
            $ctrl.OutcomePanel.Visibility = 'Visible'
            $ctrl.ResultCard.Background = New-Brush '#C42D0F16'
            $ctrl.ResultCard.BorderBrush = New-Brush '#99FF7A85'
            $ctrl.OutcomeTitle.Foreground = New-Brush '#FF8E95'
            $ctrl.OutcomeTitle.Text = $t.ErrorTitle
            $ctrl.OutcomeBody.Text = $script:OutcomeError
            $ctrl.PathHintChip.Visibility = 'Collapsed'
            $ctrl.OpenFolderBtn.Visibility = 'Collapsed'
            Set-Badge 'error'
        }
        default {
            $ctrl.OutcomePanel.Visibility = 'Collapsed'
            $ctrl.InfoPanel.Visibility = 'Visible'
            $ctrl.ResultCard.Background = New-Brush '#BD071224'
            $ctrl.ResultCard.BorderBrush = New-Brush '#4D86C6F8'
        }
    }
    $ctrl.RootGrid.InvalidateMeasure()
    $ctrl.VariantBadge.InvalidateMeasure()
    $ctrl.StatusBadge.InvalidateMeasure()
    $ctrl.LangBtn.InvalidateMeasure()
}

function Refresh-Status([switch]$KeepOutcome) {
    if (-not $KeepOutcome) {
        $script:OutcomeKind = ''
        $script:OutcomeError = ''
    }
    $script:CurStatus = Inspect-GameFolder $ctrl.PathBox.Text
    Update-UI
}

function Save-ElementPng($Element, [string]$OutPath, [double]$Width = 692, [double]$Height = 593, [double]$Dpi = 144) {
    $scale = $Dpi / 96.0
    $size = New-Object System.Windows.Size($Width, $Height)
    $Element.InvalidateMeasure()
    $Element.Measure($size)
    $Element.Arrange((New-Object System.Windows.Rect(0, 0, $Width, $Height)))
    $Element.UpdateLayout()
    $Element.Measure($size)
    $Element.Arrange((New-Object System.Windows.Rect(0, 0, $Width, $Height)))
    $Element.UpdateLayout()
    $rtb = New-Object System.Windows.Media.Imaging.RenderTargetBitmap(
        [int][Math]::Round($Width * $scale),
        [int][Math]::Round($Height * $scale),
        $Dpi, $Dpi,
        [System.Windows.Media.PixelFormats]::Pbgra32
    )
    $rtb.Render($Element)
    $enc = New-Object System.Windows.Media.Imaging.PngBitmapEncoder
    $enc.Frames.Add([System.Windows.Media.Imaging.BitmapFrame]::Create($rtb))
    $fs = [IO.File]::Create($OutPath)
    try { $enc.Save($fs) } finally { $fs.Dispose() }
}

if ($PreviewOut) {
    New-Item -ItemType Directory -Force -Path $PreviewOut | Out-Null
    $fakePath = 'G:\Games\Orbitals\OrbitalsPCRecomp-0.2.1\games\Orbitals'
    $samples = @(
        @{ File = 'ar_ready.png'; Lang = 'ar'; State = 'ready'; Outcome = ''; DetailAr = "تم التحقق من إصدار اللعبة ($TargetGame). جاهز للتثبيت داخل romfs_overlay."; DetailEn = ''; CanInstall = $true; CanUninstall = $false },
        @{ File = 'en_installed.png'; Lang = 'en'; State = 'installed'; Outcome = ''; DetailAr = ''; DetailEn = "Arabic mod is installed (v$ModVersion) and matches this package."; CanInstall = $true; CanUninstall = $true },
        @{ File = 'ar_success.png'; Lang = 'ar'; State = 'installed'; Outcome = 'install_ok'; DetailAr = "التعريب مثبت بالفعل (الإصدار $ModVersion) ومطابق لهذه الحزمة."; DetailEn = ''; CanInstall = $true; CanUninstall = $true },
        @{ File = 'ar_error.png'; Lang = 'ar'; State = 'wrong_version'; Outcome = 'error'; Err = "إصدار اللعبة لا يطابق الإصدار المدعوم ($TargetGame). لم يتغير شيء. (رمز الخروج: 4)"; DetailAr = "إصدار اللعبة لا يطابق الإصدار المدعوم ($TargetGame). لم يتغير شيء."; DetailEn = ''; CanInstall = $false; CanUninstall = $false }
    )
    foreach ($s in $samples) {
        $script:CurLang = $s.Lang
        $ctrl.PathBox.Text = $fakePath
        $script:CurStatus = @{
            State = $s.State
            GameDir = $fakePath
            InstalledVersion = $ModVersion
            DetailAr = $s.DetailAr
            DetailEn = $s.DetailEn
            HasRecord = ($s.State -eq 'installed')
            CanInstall = $s.CanInstall
            CanUninstall = $s.CanUninstall
        }
        $script:OutcomeKind = $s.Outcome
        $script:OutcomeError = if ($s.Err) { $s.Err } else { '' }
        Update-UI
        Save-ElementPng $ctrl.RootGrid (Join-Path $PreviewOut $s.File) 692 603 144
    }
    Write-Output "Saved preview PNGs to $PreviewOut"
    exit 0
}

$Timer = New-Object System.Windows.Threading.DispatcherTimer
$Timer.Interval = [TimeSpan]::FromMilliseconds(120)
$Timer.Add_Tick({
    if (-not $script:ActiveProc) { $Timer.Stop(); return }
    if (-not $script:ActiveProc.HasExited) { return }
    $Timer.Stop()
    $code = $script:ActiveProc.ExitCode
    $stdout = $script:ActiveProc.StandardOutput.ReadToEnd()
    $stderr = $script:ActiveProc.StandardError.ReadToEnd()
    $script:ActiveProc.Dispose()
    $script:ActiveProc = $null
    $script:IsBusy = $false

    if ($code -eq 0) {
        $script:OutcomeKind = if ($script:ActiveMode -eq 'install') { 'install_ok' } else { 'uninstall_ok' }
        $script:OutcomeError = ''
    } else {
        $script:OutcomeKind = 'error'
        $raw = (($stdout + "`n" + $stderr).Trim() -split "`r?`n" | Where-Object { $_.Trim() } | Select-Object -Last 3) -join "`n"
        if (-not $raw) { $raw = "Exit code: $code" }
        $script:OutcomeError = "$raw ($code)"
    }
    Refresh-Status -KeepOutcome
})

function Start-CoreAction([string]$Mode) {
    if ($script:IsBusy) { return }
    Refresh-Status
    if ($Mode -eq 'install' -and -not $script:CurStatus.CanInstall) { return }
    if ($Mode -eq 'uninstall' -and -not $script:CurStatus.CanUninstall) { return }

    $target = $script:CurStatus.GameDir
    $script:ActiveMode = $Mode
    $script:ActiveGameDir = $target
    $script:IsBusy = $true
    $script:OutcomeKind = ''
    Update-UI

    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = 'powershell.exe'
    $psi.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$CoreScript`" -Mode $Mode -Game `"$target`" -Quiet"
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = [Text.Encoding]::UTF8
    $psi.StandardErrorEncoding = [Text.Encoding]::UTF8
    $psi.WorkingDirectory = $Here

    $script:ActiveProc = [System.Diagnostics.Process]::Start($psi)
    $Timer.Start()
}

$ctrl.LangBtn.Add_Click({
    $script:CurLang = if ($script:CurLang -eq 'ar') { 'en' } else { 'ar' }
    Update-UI
})

$ctrl.BrowseBtn.Add_Click({
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = if ($script:CurLang -eq 'ar') {
        'اختر مجلد اللعبة (الذي يحتوي على Orbitals.exe)'
    } else {
        'Choose the folder that holds Orbitals.exe'
    }
    if ($ctrl.PathBox.Text -and (Test-Path -LiteralPath $ctrl.PathBox.Text)) {
        $dlg.SelectedPath = $ctrl.PathBox.Text
    }
    if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
        $ctrl.PathBox.Text = $dlg.SelectedPath
        Refresh-Status
    }
})

$ctrl.RefreshBtn.Add_Click({ Refresh-Status })
$ctrl.PathBox.Add_KeyDown({
    if ($_.Key -eq 'Enter') { Refresh-Status }
})
$ctrl.PathBox.Add_LostFocus({
    if (-not $script:IsBusy) { Refresh-Status }
})

$ctrl.InstallBtn.Add_Click({ Start-CoreAction 'install' })
$ctrl.UninstallBtn.Add_Click({ Start-CoreAction 'uninstall' })

$ctrl.OpenFolderBtn.Add_Click({
    if ($script:CurStatus -and $script:CurStatus.GameDir -and (Test-Path -LiteralPath $script:CurStatus.GameDir)) {
        Start-Process explorer.exe -ArgumentList "`"$($script:CurStatus.GameDir)`""
    }
})

$ctrl.LicensesBtn.Add_Click({
    if (Test-Path -LiteralPath $LicDir) {
        Start-Process explorer.exe -ArgumentList "`"$LicDir`""
    }
})

$Window.Add_PreviewDragOver({
    if ($_.Data.GetDataPresent([Windows.DataFormats]::FileDrop)) {
        $_.Effects = [Windows.DragDropEffects]::Copy
        $_.Handled = $true
    }
})

$Window.Add_Drop({
    if ($_.Data.GetDataPresent([Windows.DataFormats]::FileDrop)) {
        $items = $_.Data.GetData([Windows.DataFormats]::FileDrop)
        if ($items -and $items.Length -gt 0) {
            $ctrl.PathBox.Text = [string]$items[0]
            Refresh-Status
        }
    }
})

$ctrl.PathBox.Text = Find-InitialGameDir $Game
Refresh-Status
[void]$Window.ShowDialog()
