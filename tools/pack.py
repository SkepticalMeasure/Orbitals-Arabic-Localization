"""Assemble a release folder (installer + files + manifest + licenses).

Usage:
  python -B -X utf8 tools/pack.py <build tag> <out folder> <version>
"""
import hashlib
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from orbpak import read
from pakls import Pak
from paths import BACKUP_DIR, BUILD_DIR, INSTALLER_DIR, IO_BASE, RELEASE_DIR, WORK_DIR


def sha256_file(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def main():
    tag, out_name, ver = sys.argv[1:4]
    src = BUILD_DIR / tag / 'Orbitals' / 'Content' / 'Paks'
    out = RELEASE_DIR / out_name

    # Validate subtitle face BEFORE creating any output directory.
    pak = Pak(str(src / 'Orbitals-Switch2_P.pak'))
    sub = read(pak, 'Orbitals/Content/Orbitals/UI/Fonts/Fonts_kr/NotoSansKR-SemiBold.ufont')[4:]
    sub_font_path = WORK_DIR / 'sub_font.ttf'
    if sub_font_path.is_file():
        assert sub == sub_font_path.read_bytes(), 'subtitle face mismatch'
    else:
        assert sub[:4] == b'\x00\x01\x00\x00', 'invalid subtitle TTF'

    files_out = out / 'files'
    files_out.mkdir(parents=True, exist_ok=True)
    names = ['Orbitals-Switch2_P.' + ext for ext in ('pak', 'ucas', 'utoc')]
    for name in names:
        shutil.copy2(src / name, files_out / name)

    for name in ('core.ps1', 'gui.ps1', 'orbit_patch.py', 'Orbitals-Arabic-Installer.bat', 'Install-Arabic.bat', 'Uninstall-Arabic.bat', 'README_AR.txt', 'README_EN.txt'):
        shutil.copy2(INSTALLER_DIR / name, out / name)

    assets_src = INSTALLER_DIR / 'assets'
    if assets_src.is_dir():
        assets_out = out / 'assets'
        if assets_out.exists():
            shutil.rmtree(assets_out)
        shutil.copytree(assets_src, assets_out)

    lic_out = out / 'licenses'
    if lic_out.exists():
        shutil.rmtree(lic_out)
    lic_out.mkdir(parents=True, exist_ok=True)
    lic_files = ('Changa-OFL.txt', 'ScheherazadeNew-OFL.txt')
    for name in lic_files:
        shutil.copy2(INSTALLER_DIR / 'licenses' / name, lic_out / name)

    manifest_backup = BACKUP_DIR / 'paks_manifest.json'
    if manifest_backup.is_file():
        utoc_hash = json.loads(manifest_backup.read_text(encoding='utf-8'))['files']['Orbitals-Switch2.utoc']['sha256']
    else:
        utoc_hash = sha256_file(IO_BASE + '.utoc')

    manifest = {
        'name': 'Orbitals Arabic',
        'version': ver,
        'game': '1.0.5',
        'game_utoc': utoc_hash,
        'files': {name: sha256_file(files_out / name) for name in names},
    }
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')

    notes = (
        ('README_AR.txt', '\n- الترجمة: Scheherazade New (رخصة SIL OFL 1.1).'),
        ('README_EN.txt', '\n- Subtitles: Scheherazade New (SIL OFL 1.1).'),
    )
    for doc, line in notes:
        txt = (out / doc).read_text(encoding='utf-8-sig')
        (out / doc).write_text(txt.rstrip() + line + '\n', encoding='utf-8-sig', newline='\r\n')

    print(str(out), {name: manifest['files'][name][:16] for name in names})


if __name__ == '__main__':
    main()
