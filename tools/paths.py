"""Centralized repository and local game path configuration."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAME = Path(os.environ.get('ORBITALS_GAME_DIR', r'G:\Games\Orbitals\OrbitalsPCRecomp-0.2.1'))
PAKS_DIR = GAME / 'games' / 'Orbitals' / 'Orbitals_data' / 'romfs' / 'Orbitals' / 'Content' / 'Paks'
PAK = str(PAKS_DIR / 'Orbitals-Switch2.pak')
IO_BASE = str(PAKS_DIR / 'Orbitals-Switch2')
GLOBAL_UTOC = str(PAKS_DIR / 'global.utoc')
DLL = str(GAME / 'portable-data' / 'tools' / 'kraken' / 'ooz_kraken.dll')

TR_DIR = ROOT / 'translations'
FONTS_DIR = ROOT / 'fonts'
INSTALLER_DIR = ROOT / 'installer'
BUILD_DIR = ROOT / 'build'
WORK_DIR = ROOT / 'work'
RELEASE_DIR = ROOT / 'release'
BACKUP_DIR = ROOT / 'backup'
