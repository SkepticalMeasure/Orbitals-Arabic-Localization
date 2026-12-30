# Test report: build 1.0, 2026-12-30

pak / ucas / utoc (sha256, first 16):
- `Orbitals-Switch2_P.pak`: `3294186ffdb7c2e4`
- `Orbitals-Switch2_P.ucas`: `608a10f27d5ca09b`
- `Orbitals-Switch2_P.utoc`: `7bec9331a488283b`

Note: Rebuilt with self-contained `tools/build.py` on 2026-12-30:
- `.pak` includes the 12 shipped non-Korean `.locres` files (~5.07–5.44 MB uncompressed) so `SettingItemOption_Language_Portuguese` displays `العربية` regardless of the starting game language.
- Subtitle font is **Scheherazade New Bold** (SIL OFL 1.1) at stock **`1.00×` scale** (`--size-scale 1.0`, `--outline 3`), verified visually in-game during split-screen boss combat (`Checkpoint_CargoShip_Obstacle`, single-line and longer dialogue lines). Menu fonts (**Changa** 800/600) remain untouched.
- Title logo replaced with **«مدارات»** across all **5** textures (`T_UI_OrbitalsLogo`, `T_UI_Logo_Outline`, `T_UI_Logo_Outline_star`, `T_UI_Logo_Stroke`, `T_UI_Logo_Flat` — **61** IoStore chunks). Fixed swapped bits 5/6 in `gob_offset()` so edges are razor-sharp vector-clean in-game, kept `RGB=(255,255,255)` on both outline textures, and patched the previously missed `T_UI_Logo_Outline_star` so the red-flash transition frame is completely clean with zero English `ORBITALS` shadow.

Environment: Orbitals 1.1.2 on OrbitalsPCRecomp 0.2.1, Windows 11, 1280x720 window, own copy of the save, two simulated pads (tools/fakepad). The owner's install was never used.
Screens were checked on builds of the same day; the last two rebuilds changed text only (36 added texts, one label).

## Seen in game
| Area | Result |
|---|---|
| Title, main menu, lobby, game/episode/character select | pass |
| Pause, settings (audio, language, gameplay, controls, accessibility), Switch Pro and Xbox pad | pass |
| Credits | pass (names stay as they are) |
| Space Battle and Drone Defence: sign, lobby, a round, leaderboard | pass |
| 13 later checkpoints with walking, jumping, pausing | no freeze or crash |
| Boss names, HUD prompts, objectives with counters, signs in the ship | pass |
| English layout after the widget changes: pause, settings, objective, minigame lobby, leaderboard | same as the original |
| Subtitles with Scheherazade New Bold (`1.00×` scale) | pass |

## Other checks
- Frame rate, same scene, two runs each: unmodded 53.8 / 53.1, Arabic 52.7 / 52.1 fps.
- Every source text hash in the 2873 entries matches the game; key hash code checked on 3608 known keys.
- Installer: **30/30** (`tools/test_installer.sh Orbitals-Arabic-1.0`: 17 Liftoff + 5 loose `romfs/` + 8 synthetic `STS78721/ORBIT`). `Orbitals-Arabic-1.0-Setup.exe --extract-only` verified 17/17 files byte-identical. Original game paks and saves: hashes unchanged.
- Live `STS78721/ORBIT 0.3.0` test (`G:\Games\Orbitals\ORBIT-0.3.0`): `bin/st-recomp.exe build` relink & install succeeded in **29.2s** (57 files mounted, SHA-256 ok), uninstall restored vanilla in **2.3s**. Both modded and vanilla hit upstream `st-recomp` crash `FATAL: rt_dispatch: no function at guest pc 0x700473b080` at frame 600.
- GUI installer (`installer/gui.ps1` + `Orbitals-Arabic-Installer.bat`): restyled to match in-game menus (bundled **Changa** 600/800, slanted `#B22F35` crimson header, glowing ice-blue `#86C6F8` selected buttons, frosted cards over procedural starry nebula background); preflight states verified automatically (`ready`, `installed`, `ready` after uninstall, `conflict`, `wrong_version` → `PREFLIGHT_ALL_PASS`); rendered WPF screenshots visually inspected at 144 DPI in Arabic RTL, English LTR, success, and error states.

## Not tested
- A full playthrough from start to end; most dialogue lines were read in the table, not on screen.
- Other minigames, engine-room and Boddy puzzle consoles, laser-tag timer texts, Secret Gardens map, gallery (locked), first-launch screens with a new save.
- JoyCon and PlayStation controller drawings, online play, GameShare, the port's own launcher.
- A real Switch 2.

## Known limits
- 3D painted signs (OUT OF ORDER, SHIPPING AREA, arcade cabinets such as JOYSTICKS) stay English: the engine's 3D text cannot join Arabic letters. No official language translates them.
- Japanese art stays Japanese, as in every language.
