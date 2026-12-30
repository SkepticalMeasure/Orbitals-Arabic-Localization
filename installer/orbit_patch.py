"""Install or uninstall Orbitals Arabic mod inside an STS78721/ORBIT folder.

Appends the three _P patch files (16-byte aligned) to romfs_packed/romfs.bin,
updates romfs_packed/index.json, invokes ORBIT's local tools/build_game.py to
relink orbitals.exe and regenerate romfs-index.bin, and updates
.orbitals_runtime_stamp so OrbitalsLauncher accepts the rebuilt binary.

Uninstall truncates romfs.bin back to its exact original byte length and restores
index.json, romfs-index.bin, and orbitals.exe from arabic_mod_backup/.

Standard library only.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ALIGN = 16
CHUNK = 8 << 20
PAK_PREFIX = 'Orbitals/Content/Paks/'
BASE_UTOC = PAK_PREFIX + 'Orbitals-Switch2.utoc'
MOD_NAMES = (
    'Orbitals-Switch2_P.pak',
    'Orbitals-Switch2_P.ucas',
    'Orbitals-Switch2_P.utoc',
)
BACKUP_DIR_NAME = 'arabic_mod_backup'
RECORD_NAME = 'arabic_mod.json'


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while chunk := f.read(CHUNK):
            h.update(chunk)
    return h.hexdigest()


def sha256_slice(path, offset, size):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        f.seek(offset)
        rem = size
        while rem > 0:
            chunk = f.read(min(CHUNK, rem))
            if not chunk:
                raise IOError(f'Unexpected EOF in {path} at offset {offset}')
            h.update(chunk)
            rem -= len(chunk)
    return h.hexdigest()


def _read_modules_c_path(root, var_name):
    mods_c = root / 'work' / 'build' / 'orbitals105' / 'modules.c'
    if not mods_c.is_file():
        return None
    txt = mods_c.read_text(encoding='utf-8', errors='ignore')
    m = re.search(rf'{var_name}\[\]\s*=\s*"([^"]+)"', txt)
    if not m:
        return None
    return Path(m.group(1).replace('\\\\', '\\'))


def resolve_orbit_paths(root):
    root = Path(root).resolve()
    packed = root / 'romfs_packed'
    if not ((packed / 'romfs.bin').is_file() and (packed / 'index.json').is_file()):
        cand = _read_modules_c_path(root, 'rt_default_romfs')
        if cand and (cand / 'romfs.bin').is_file() and (cand / 'index.json').is_file():
            packed = cand

    exefs = root / 'exefs'
    if not (exefs / 'main').is_file():
        cand = _read_modules_c_path(root, 'rt_default_exefs')
        if cand and (cand / 'main').is_file():
            exefs = cand
        else:
            ini = root / 'orbitals.ini'
            if ini.is_file():
                for line in ini.read_text(encoding='utf-8', errors='ignore').splitlines():
                    m = re.match(r'\s*exefs\s*=\s*(.+?)\s*$', line)
                    if m:
                        c = (root / m.group(1)).resolve()
                        if (c / 'main').is_file():
                            exefs = c
                            break

    return {
        'root': root,
        'packed': packed,
        'romfs_bin': packed / 'romfs.bin',
        'index_json': packed / 'index.json',
        'exefs': exefs,
        'profile': root / 'profile',
        'gen_dir': root / 'work' / 'generated' / 'orbitals105',
        'build_out': root / 'work' / 'build' / 'orbitals105',
        'backup': root / BACKUP_DIR_NAME,
        'record': root / RECORD_NAME,
    }


def _find_entry(index_data, rel_path):
    for e in index_data.get('files', []):
        if e.get('path') == rel_path:
            return e
    return None


def _update_runtime_stamp(build_out, exe_size):
    sp = build_out / '.orbitals_runtime_stamp'
    if not sp.is_file():
        return
    raw = sp.read_text(encoding='utf-8', errors='ignore').strip()
    if not raw:
        return
    raw = re.sub(r'\|exe:\d+$', '', raw)
    sp.write_text(f'{raw}|exe:{exe_size}\n', encoding='utf-8')


def _build_game_cmd(paths):
    root = paths['root']
    sr = root / 'bin' / 'st-recomp.exe'
    if sr.is_file():
        cmd = [
            str(sr), 'build',
            '--gen-dir', str(paths['gen_dir']),
            '--out', str(paths['build_out']),
            '--exefs', str(paths['exefs']),
            '--romfs', str(paths['packed']),
            '--profile', str(paths['profile']),
            '--expected', str(root / 'tools' / 'data' / 'expected-orbitals105.json'),
            '--runtime', str(root / 'runtime'),
            '--runtime-lib', str(root / 'runtime' / 'liborbitalsrt.a'),
            '--toolchain', str(root / 'llvm'),
            '--deps', str(root / 'runtime' / 'deps'),
            '--bin', str(root / 'bin'),
            '--ninja', str(root / 'bin' / 'ninja.exe'),
        ]
        return cmd

    cmd = [
        sys.executable,
        str(root / 'tools' / 'build_game.py'),
        '--version', 'orbitals105',
        '--gen', str(paths['gen_dir']),
        '--out', str(paths['build_out']),
        '--exefs', str(paths['exefs']),
        '--romfs', str(paths['packed']),
        '--profile', str(paths['profile']),
    ]
    expected = root / 'tools' / 'data' / 'expected-orbitals105.json'
    if expected.is_file():
        cmd += ['--expected', str(expected)]
    rt_lib = root / 'runtime' / 'liborbitalsrt.a'
    if rt_lib.is_file():
        cmd += ['--runtime', str(root / 'runtime'), '--runtime-lib', str(rt_lib)]
    llvm_dir = root / 'llvm'
    if llvm_dir.is_dir():
        cmd += ['--toolchain', str(llvm_dir), '--deps', str(root / 'runtime' / 'deps')]
    ninja_bin = root / 'bin' / 'ninja.exe'
    if ninja_bin.is_file():
        cmd += ['--ninja', str(ninja_bin)]
    return cmd


def _clean_tool_env(root):
    env = dict(os.environ)
    llvm_bin = root / 'llvm' / 'bin'
    bin_dir = root / 'bin'
    extra = [str(p) for p in (llvm_bin, bin_dir) if p.is_dir()]
    if extra:
        env['PATH'] = ';'.join(extra) + ';' + env.get('PATH', '')
    return env


def _fail(ar, en, code):
    print(f'\n{ar}\n{en}', flush=True)
    return code


def cmd_inspect(paths, manifest):
    out = {'state': 'ready', 'installed_version': '', 'detail_ar': '', 'detail_en': ''}
    if not paths['romfs_bin'].is_file() or not paths['index_json'].is_file():
        out.update(state='not_found', detail_ar='لم يُعثر على romfs_packed.', detail_en='romfs_packed not found.')
        print(json.dumps(out, ensure_ascii=False))
        return 2
    idx = json.loads(paths['index_json'].read_text(encoding='utf-8'))
    base_e = _find_entry(idx, BASE_UTOC)
    if not base_e or sha256_slice(paths['romfs_bin'], base_e['offset'], base_e['size']) != manifest['game_utoc']:
        out.update(state='wrong_version', detail_ar='إصدار اللعبة غير مدعوم (1.0.5 فقط).', detail_en='Game version mismatch (1.0.5 only).')
        print(json.dumps(out, ensure_ascii=False))
        return 4
    old = json.loads(paths['record'].read_text(encoding='utf-8')) if paths['record'].is_file() else None
    all_same = True
    for name in MOD_NAMES:
        e = _find_entry(idx, PAK_PREFIX + name)
        if e:
            h = sha256_slice(paths['romfs_bin'], e['offset'], e['size'])
            is_pkg = h == manifest['files'][name]
            is_old = old and old.get('files', {}).get(name) == h
            if not is_pkg and not is_old:
                out.update(state='conflict', detail_ar=f'تعديل آخر يستخدم الملف ({name}).', detail_en=f'Another mod uses ({name}).')
                print(json.dumps(out, ensure_ascii=False))
                return 6
            if not is_pkg:
                all_same = False
        else:
            all_same = False
    if old and all_same:
        out.update(state='installed', installed_version=str(old.get('version', '')), detail_ar='التعريب مثبّت ومطابق.', detail_en='Mod is installed and up to date.')
    elif old:
        out.update(state='upgrade', installed_version=str(old.get('version', '')), detail_ar='تم رصد نسخة سابقة. جاهز للتحديث.', detail_en='Older build detected. Ready to update.')
    print(json.dumps(out, ensure_ascii=False))
    return 0


def cmd_install(paths, mod_dir, manifest):
    root = paths['root']
    if not paths['romfs_bin'].is_file() or not paths['index_json'].is_file():
        return _fail('لم أجد مجلد romfs_packed.', 'romfs_packed (romfs.bin + index.json) not found.', 2)

    idx = json.loads(paths['index_json'].read_text(encoding='utf-8'))
    base_e = _find_entry(idx, BASE_UTOC)
    if not base_e or sha256_slice(paths['romfs_bin'], base_e['offset'], base_e['size']) != manifest['game_utoc']:
        return _fail(
            'نسخة اللعبة مختلفة عن النسخة التي صُنع لها التعريب (1.0.5). لم يتغيّر شيء.',
            'This game version is not the one the mod was made for (1.0.5). Nothing was changed.',
            4,
        )

    for name in MOD_NAMES:
        mf = mod_dir / 'files' / name
        if not mf.is_file() or sha256_file(mf) != manifest['files'][name]:
            return _fail('ملفات التعريب ناقصة أو تالفة. أعد تنزيلها.', f'Damaged mod file: {name}', 5)

    old = None
    if paths['record'].is_file():
        old = json.loads(paths['record'].read_text(encoding='utf-8'))
        if old.get('port') != 'orbit':
            old = None

    for name in MOD_NAMES:
        e = _find_entry(idx, PAK_PREFIX + name)
        if e:
            h = sha256_slice(paths['romfs_bin'], e['offset'], e['size'])
            is_pkg = h == manifest['files'][name]
            is_old = old and old.get('files', {}).get(name) == h
            if not is_pkg and not is_old:
                return _fail(
                    'هناك تعديل آخر يستخدم أسماء الملفات نفسها. أزله أولًا. لم يتغيّر شيء.',
                    f'Another mod already uses {PAK_PREFIX + name}. Remove it first. Nothing was changed.',
                    6,
                )

    has_builder = (root / 'bin' / 'st-recomp.exe').is_file() or (root / 'tools' / 'build_game.py').is_file()
    layout_json = paths['gen_dir'] / 'layout.json'
    has_rt = (root / 'runtime' / 'liborbitalsrt.a').is_file() or (root / 'runtime' / 'romfs.c').is_file()
    if not (has_builder and layout_json.is_file() and has_rt):
        return _fail(
            'أدوات البناء في مجلد ORBIT غير مكتملة. افتح OrbitalsLauncher وأكمل الإعداد أولًا.',
            'ORBIT build tools are incomplete (bin/st-recomp.exe or tools/build_game.py or work/generated/orbitals105 missing). Run OrbitalsLauncher setup first.',
            9,
        )

    backup = paths['backup']
    if old is None:
        backup.mkdir(parents=True, exist_ok=True)
        shutil.copy2(paths['index_json'], backup / 'index.json')
        for fn in ('romfs-index.bin', 'orbitals.exe'):
            src = root / fn
            if src.is_file():
                shutil.copy2(src, backup / fn)
        orig_idx = idx
        orig_size = int(orig_idx['romfs_size'])
        orig_sha = str(orig_idx['romfs_sha256'])
    else:
        orig_idx = json.loads((backup / 'index.json').read_text(encoding='utf-8')) if (backup / 'index.json').is_file() else idx
        orig_size = int(old['orig_romfs_size'])
        orig_sha = str(old['orig_romfs_sha256'])

    # Remove any prior _P entries from the base file list before appending.
    mod_rel_set = {PAK_PREFIX + n for n in MOD_NAMES}
    base_files = [e for e in orig_idx['files'] if e['path'] not in mod_rel_set]

    print('جارٍ دمج ملفات التعريب داخل romfs.bin…', flush=True)
    appended = []
    try:
        with open(paths['romfs_bin'], 'r+b') as dst:
            dst.truncate(orig_size)
            dst.seek(orig_size)
            off = orig_size
            for name in MOD_NAMES:
                pad = (-off) % ALIGN
                if pad:
                    dst.write(b'\0' * pad)
                    off += pad
                src_p = mod_dir / 'files' / name
                size = 0
                with open(src_p, 'rb') as src:
                    while chunk := src.read(CHUNK):
                        dst.write(chunk)
                        size += len(chunk)
                appended.append({'path': PAK_PREFIX + name, 'offset': off, 'size': size})
                off += size
            dst.flush()
            os.fsync(dst.fileno())

        new_size = off
        new_sha = sha256_file(paths['romfs_bin'])
        new_files = sorted(base_files + appended, key=lambda e: e['path'].encode('utf-8'))
        new_idx = dict(orig_idx)
        new_idx['romfs_size'] = new_size
        new_idx['romfs_sha256'] = new_sha
        new_idx['files'] = new_files
        paths['index_json'].write_text(json.dumps(new_idx, indent=2) + '\n', encoding='utf-8')

        print('جارٍ إعادة ربط orbitals.exe (10–20 ثانية)…', flush=True)
        (paths['build_out'] / 'orbitals.exe').unlink(missing_ok=True)
        paths['build_out'].mkdir(parents=True, exist_ok=True)
        cmd = _build_game_cmd(paths)
        proc = subprocess.run(cmd, cwd=str(root), env=_clean_tool_env(root), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        if proc.returncode != 0:
            tail = '\n'.join((proc.stdout or '').strip().splitlines()[-12:])
            raise RuntimeError(f'build_game.py failed (exit {proc.returncode}):\n{tail}')

        built_exe = paths['build_out'] / 'orbitals.exe'
        built_idx = paths['build_out'] / 'romfs-index.bin'
        if not built_exe.is_file() or not built_idx.is_file():
            raise RuntimeError('build_game.py did not produce orbitals.exe and romfs-index.bin')

        for fn, src in (('orbitals.exe', built_exe), ('romfs-index.bin', built_idx)):
            tmp = root / f'{fn}.arabic-tmp'
            shutil.copy2(src, tmp)
            os.replace(tmp, root / fn)

        final_exe = root / 'orbitals.exe'
        _update_runtime_stamp(paths['build_out'], final_exe.stat().st_size)
        (root / '.romfs-verified-v1').unlink(missing_ok=True)

        rec = {
            'port': 'orbit',
            'version': manifest['version'],
            'files': {n: manifest['files'][n] for n in MOD_NAMES},
            'orig_romfs_size': orig_size,
            'orig_romfs_sha256': orig_sha,
            'built_exe_sha256': sha256_file(final_exe),
            'entries': appended,
        }
        paths['record'].write_text(json.dumps(rec, indent=2) + '\n', encoding='utf-8')
    except Exception as exc:
        print(f'فشل التثبيت — جارٍ التراجع واستعادة الملفات الأصلية…\n{exc}', flush=True)
        try:
            with open(paths['romfs_bin'], 'r+b') as dst:
                dst.truncate(orig_size)
        except Exception:
            pass
        if (backup / 'index.json').is_file():
            shutil.copy2(backup / 'index.json', paths['index_json'])
        for fn in ('romfs-index.bin', 'orbitals.exe'):
            if (backup / fn).is_file():
                shutil.copy2(backup / fn, root / fn)
        if old is None:
            shutil.rmtree(backup, ignore_errors=True)
        return 7

    print(f"\nاكتمل تثبيت التعريب {manifest['version']} لنسخة ORBIT.")
    print('داخل اللعبة: Settings ثم Language ثم Text ثم اختر «العربية».')
    print('Installed for ORBIT. In game: Settings > Language > Text > العربية')
    return 0


def cmd_uninstall(paths):
    root = paths['root']
    if not paths['record'].is_file():
        return _fail('التعريب غير مثبّت هنا.', 'The Arabic mod is not installed here.', 8)
    rec = json.loads(paths['record'].read_text(encoding='utf-8'))
    if rec.get('port') != 'orbit':
        return _fail('سجل التثبيت غير متوافق مع ORBIT.', 'Install record is not for ORBIT.', 8)

    # Verify our appended slices before truncating.
    for e in rec.get('entries', []):
        name = Path(e['path']).name
        if sha256_slice(paths['romfs_bin'], e['offset'], e['size']) != rec['files'][name]:
            return _fail(
                'تم تعديل ملف romfs.bin خارج المثبّت. لم أحذف شيئًا.',
                f'romfs.bin slice for {name} was modified externally. Nothing was removed.',
                6,
            )

    orig_size = int(rec['orig_romfs_size'])
    backup = paths['backup']
    with open(paths['romfs_bin'], 'r+b') as dst:
        dst.truncate(orig_size)
        dst.flush()
        os.fsync(dst.fileno())

    if (backup / 'index.json').is_file():
        shutil.copy2(backup / 'index.json', paths['index_json'])

    cur_exe = root / 'orbitals.exe'
    cur_same = cur_exe.is_file() and sha256_file(cur_exe) == rec.get('built_exe_sha256')
    if cur_same and (backup / 'orbitals.exe').is_file() and (backup / 'romfs-index.bin').is_file():
        shutil.copy2(backup / 'orbitals.exe', root / 'orbitals.exe')
        shutil.copy2(backup / 'romfs-index.bin', root / 'romfs-index.bin')
        _update_runtime_stamp(paths['build_out'], (root / 'orbitals.exe').stat().st_size)
    else:
        print('جارٍ إعادة ربط orbitals.exe بعد الإزالة…', flush=True)
        (paths['build_out'] / 'orbitals.exe').unlink(missing_ok=True)
        proc = subprocess.run(_build_game_cmd(paths), cwd=str(root), env=_clean_tool_env(root), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        if proc.returncode != 0:
            tail = '\n'.join((proc.stdout or '').strip().splitlines()[-12:])
            return _fail('فشل إعادة ربط orbitals.exe بعد الإزالة.', f'Relink failed (exit {proc.returncode}):\n{tail}', 7)
        for fn in ('orbitals.exe', 'romfs-index.bin'):
            tmp = root / f'{fn}.arabic-tmp'
            shutil.copy2(paths['build_out'] / fn, tmp)
            os.replace(tmp, root / fn)
        _update_runtime_stamp(paths['build_out'], (root / 'orbitals.exe').stat().st_size)

    shutil.rmtree(backup, ignore_errors=True)
    paths['record'].unlink(missing_ok=True)
    (root / '.romfs-verified-v1').unlink(missing_ok=True)
    print('\nأُزيل التعريب، وعادت اللعبة كما كانت.')
    print('Removed. The game is back to its original state.')
    return 0


def main():
    ap = argparse.ArgumentParser(description='Orbitals Arabic patcher for STS78721/ORBIT.')
    ap.add_argument('action', choices=('inspect', 'install', 'uninstall'))
    ap.add_argument('--root', required=True, help='ORBIT install root directory')
    ap.add_argument('--mod-dir', required=True, help='Orbitals Arabic installer folder')
    args = ap.parse_args()

    mod_dir = Path(args.mod_dir).resolve()
    manifest = json.loads((mod_dir / 'manifest.json').read_text(encoding='utf-8'))
    paths = resolve_orbit_paths(args.root)

    if args.action == 'inspect':
        sys.exit(cmd_inspect(paths, manifest))
    if args.action == 'install':
        sys.exit(cmd_install(paths, mod_dir, manifest))
    sys.exit(cmd_uninstall(paths))


if __name__ == '__main__':
    main()
