#!/usr/bin/env bash
# test_installer.sh <release folder> [upgrade folder]: runs installer/uninstaller on fake game folders
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
GAME_DIR="${ORBITALS_GAME_DIR:-/g/Games/Orbitals/OrbitalsPCRecomp-0.2.1}"
if command -v cygpath >/dev/null 2>&1; then
  GAME_DIR="$(cygpath -u "$GAME_DIR")"
fi
cd "$ROOT/release" || exit 1
export NOPAUSE=1
REL="$(cygpath -w "$PWD/$1")"
T="$PWD/_test"
trap 'rm -rf "$T"' EXIT
rm -rf "$T"; mkdir -p "$T"
ok=0; bad=0
G="$GAME_DIR/games/Orbitals/Orbitals_data/romfs/Orbitals/Content/Paks/Orbitals-Switch2.utoc"
mk(){ d="$T/$1"; mkdir -p "$d/Orbitals_data/romfs/Orbitals/Content/Paks" "$d/Orbitals_data/save"; cp "$G" "$d/Orbitals_data/romfs/Orbitals/Content/Paks/"; echo save > "$d/Orbitals_data/save/x"; }
snap(){ (cd "$1" && find . | sort && find . -type f -exec sha256sum {} + | sort); }
run(){ cmd //c "$REL\\$1-Arabic.bat" "$(cygpath -w "$2")" > "$T/out.txt" 2>&1 < /dev/null; echo $?; }
t(){ if [ "$2" = "$3" ]; then ok=$((ok+1)); echo "PASS $1"; else bad=$((bad+1)); echo "FAIL $1 (got $2, want $3)"; tail -n 5 "$T/out.txt"; fi; }
O=Orbitals_data/romfs/Orbitals/Content/Paks
D="$T/لعبة my game (1) & co"; mk "لعبة my game (1) & co"; a=$(snap "$D")
t "install in a path with Arabic, spaces, & and brackets" $(run Install "$D") 0
t "three files, same hashes" "$(cd "$D/$O" && sha256sum Orbitals-Switch2_P.* | sort)" "$(cd "$1/files" && sha256sum * | sort)"
t "reinstall over itself" $(run Install "$D") 0
t "uninstall" $(run Uninstall "$D") 0
t "folder identical to before" "$(snap "$D")" "$a"
t "uninstall when not installed" $(run Uninstall "$D") 8
mk wrong; printf x >> "$T/wrong/Orbitals_data/romfs/Orbitals/Content/Paks/Orbitals-Switch2.utoc"; b=$(snap "$T/wrong")
t "wrong game version refused" $(run Install "$T/wrong") 4; t "wrong version: nothing changed" "$(snap "$T/wrong")" "$b"
mk other; mkdir -p "$T/other/$O"; echo mod > "$T/other/$O/Orbitals-Switch2_P.pak"; b=$(snap "$T/other")
t "other mod refused" $(run Install "$T/other") 6; t "other mod untouched" "$(snap "$T/other")" "$b"
mk keep; mkdir -p "$T/keep/$O"; echo mine > "$T/keep/$O/Other_P.pak"; b=$(snap "$T/keep")
t "install next to another mod" $(run Install "$T/keep") 0; t "uninstall" $(run Uninstall "$T/keep") 0; t "other mod's files kept" "$(snap "$T/keep")" "$b"
mk upd; run Install "$T/upd" >/dev/null; echo changed >> "$T/upd/$O/Orbitals-Switch2_P.pak"
t "uninstall leaves a file changed by someone else" "$(run Uninstall "$T/upd") $(cd "$T/upd/$O" && ls Orbitals-Switch2_P.*)" "0 Orbitals-Switch2_P.pak"
if [ -n "${2:-}" ]; then
  mk up; e=$(snap "$T/up"); run Install "$T/up" >/dev/null; R1=$REL; REL=$(cygpath -w "$PWD/$2")
  t "upgrade to another version" $(run Install "$T/up") 0
  t "upgrade: new files in place" "$(cd "$T/up/$O" && sha256sum Orbitals-Switch2_P.* | sort)" "$(cd "$2/files" && sha256sum * | sort)"
  t "uninstall after upgrade" $(run Uninstall "$T/up") 0
  t "clean after upgrade" "$(snap "$T/up")" "$e"
  REL=$R1
fi
t "missing folder" $(run Install "$T/nothing") 2
cp -r "$1" "$T/broken"; printf x >> "$T/broken/files/Orbitals-Switch2_P.ucas"; R0=$REL; REL=$(cygpath -w "$T/broken"); mk dmg; b=$(snap "$T/dmg")
t "damaged download refused" $(run Install "$T/dmg") 5; t "damaged: nothing changed" "$(snap "$T/dmg")" "$b"; REL=$R0

# ---- Loose RomFS tests (pre-pack ORBIT folder)
mkloose(){ d="$T/$1"; mkdir -p "$d/Orbitals/Content/Paks"; cp "$G" "$d/Orbitals/Content/Paks/"; }
mkloose loose_ok; a=$(snap "$T/loose_ok")
t "loose: install" $(run Install "$T/loose_ok") 0
t "loose: three files, same hashes" "$(cd "$T/loose_ok/Orbitals/Content/Paks" && sha256sum Orbitals-Switch2_P.* | sort)" "$(cd "$1/files" && sha256sum * | sort)"
t "loose: uninstall" $(run Uninstall "$T/loose_ok") 0
t "loose: folder identical to before" "$(snap "$T/loose_ok")" "$a"
mkloose loose_bad; printf x >> "$T/loose_bad/Orbitals/Content/Paks/Orbitals-Switch2.utoc"
t "loose: wrong game version refused" $(run Install "$T/loose_bad") 4

# ---- Synthetic STS78721/ORBIT tests
mkorbit(){
  local d="$T/$1"
  mkdir -p "$d/romfs_packed" "$d/tools" "$d/work/generated/orbitals105" "$d/work/build/orbitals105" "$d/runtime" "$d/profile"
  python -B -X utf8 - "$G" "$d" <<'PY'
import hashlib, json, sys
from pathlib import Path
g, d = Path(sys.argv[1]), Path(sys.argv[2])
raw = g.read_bytes()
(d / 'romfs_packed/romfs.bin').write_bytes(raw)
idx = {
    'status': 'pass',
    'romfs_size': len(raw),
    'romfs_sha256': hashlib.sha256(raw).hexdigest(),
    'files': [{'path': 'Orbitals/Content/Paks/Orbitals-Switch2.utoc', 'offset': 0, 'size': len(raw)}],
}
(d / 'romfs_packed/index.json').write_text(json.dumps(idx, indent=2) + '\n', encoding='utf-8')
(d / 'orbitals.exe').write_bytes(b'ORIG_EXE')
(d / 'romfs-index.bin').write_bytes(b'ORIG_IDX')
(d / 'runtime/liborbitalsrt.a').write_bytes(b'STUB_RT')
(d / 'work/generated/orbitals105/layout.json').write_text('{}', encoding='utf-8')
(d / 'work/build/orbitals105/.orbitals_runtime_stamp').write_text('stamp1|exe:8\n', encoding='utf-8')
(d / 'tools/build_game.py').write_text(
    "import argparse, pathlib\n"
    "ap=argparse.ArgumentParser()\n"
    "ap.add_argument('--out', required=True)\n"
    "a,_=ap.parse_known_args()\n"
    "o=pathlib.Path(a.out); o.mkdir(parents=True, exist_ok=True)\n"
    "(o/'orbitals.exe').write_bytes(b'REBUILT_EXE_DATA')\n"
    "(o/'romfs-index.bin').write_bytes(b'REBUILT_IDX')\n",
    encoding='utf-8',
)
PY
}
mkorbit orbit_ok; ob_sz=$(stat -c%s "$T/orbit_ok/romfs_packed/romfs.bin"); ob_snap=$(snap "$T/orbit_ok")
t "orbit: install + relink" $(run Install "$T/orbit_ok") 0
t "orbit: slices match + stamp updated" "$(python -B -X utf8 - "$T/orbit_ok" "$1" <<'PY'
import hashlib, json, sys
from pathlib import Path
d, r = Path(sys.argv[1]), Path(sys.argv[2])
idx = json.loads((d / 'romfs_packed/index.json').read_text(encoding='utf-8'))
man = json.loads((r / 'manifest.json').read_text(encoding='utf-8'))
rb = (d / 'romfs_packed/romfs.bin').read_bytes()
ok = True
for n, want in man['files'].items():
    e = next(x for x in idx['files'] if x['path'] == 'Orbitals/Content/Paks/' + n)
    got = hashlib.sha256(rb[e['offset']:e['offset']+e['size']]).hexdigest()
    ok = ok and (got == want)
stamp = (d / 'work/build/orbitals105/.orbitals_runtime_stamp').read_text(encoding='utf-8').strip()
exe_sz = (d / 'orbitals.exe').stat().st_size
print('OK' if (ok and stamp == f'stamp1|exe:{exe_sz}') else f'BAD ok={ok} stamp={stamp} exe={exe_sz}')
PY
)" "OK"
sz1=$(stat -c%s "$T/orbit_ok/romfs_packed/romfs.bin")
t "orbit: reinstall does not bloat romfs.bin" "$(run Install "$T/orbit_ok") $(stat -c%s "$T/orbit_ok/romfs_packed/romfs.bin")" "0 $sz1"
t "orbit: uninstall" $(run Uninstall "$T/orbit_ok") 0
t "orbit: romfs.bin + exe + index restored" "$(stat -c%s "$T/orbit_ok/romfs_packed/romfs.bin") $(cat "$T/orbit_ok/orbitals.exe") $(cat "$T/orbit_ok/romfs-index.bin")" "$ob_sz ORIG_EXE ORIG_IDX"
mkorbit orbit_bad
python -B -X utf8 -c "p=r'$(cygpath -w "$T/orbit_bad/romfs_packed/romfs.bin")'; f=open(p,'r+b'); b=f.read(1); f.seek(0); f.write(bytes([b[0]^0xff])); f.close()"
t "orbit: wrong game version refused" $(run Install "$T/orbit_bad") 4
mkorbit orbit_conf
python -B -X utf8 - "$T/orbit_conf" <<'PY'
import hashlib, json, sys
from pathlib import Path
d = Path(sys.argv[1])
p = d / 'romfs_packed/romfs.bin'
b = p.read_bytes() + b'OTHERMOD'
p.write_bytes(b)
idx = json.loads((d / 'romfs_packed/index.json').read_text(encoding='utf-8'))
idx['romfs_size'] = len(b)
idx['files'].append({'path': 'Orbitals/Content/Paks/Orbitals-Switch2_P.pak', 'offset': len(b)-8, 'size': 8})
(d / 'romfs_packed/index.json').write_text(json.dumps(idx, indent=2) + '\n', encoding='utf-8')
PY
t "orbit: conflict refused" $(run Install "$T/orbit_conf") 6
mkorbit orbit_notool; rm -f "$T/orbit_notool/tools/build_game.py"
t "orbit: missing toolchain refused" $(run Install "$T/orbit_notool") 9

echo "passed $ok failed $bad"
exit "$bad"
