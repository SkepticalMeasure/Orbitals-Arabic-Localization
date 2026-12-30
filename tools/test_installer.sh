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
echo "passed $ok failed $bad"
exit "$bad"
