# Orbitals Arabic: progress and technical findings (2026-12-30)
Target: Orbitals 1.0.5 (UE ProjectVersion 1.1.2.0, Switch 2, UE5) running in Liftoff (OrbitalsPCRecomp) or SteelTemple ORBIT.

## Proven in the game
- Text: `Orbitals/Content/Localization/Game/ar-DZ/Game.locres` (2,873 entries + 36 injected orphan entries, v3).
- Patch = 3 files in `Orbitals_data/romfs/Orbitals/Content/Paks/` (Liftoff) or appended to `romfs_packed/romfs.bin` + local relink (SteelTemple ORBIT): `Orbitals-Switch2_P.pak` (text & fonts), `.utoc` + `.ucas` (IoStore overrides).
  A `_P.pak` WITHOUT its `.utoc/.ucas` is opened but ignored by the game.
- Font: every main UI font falls back to `/Engine/EngineFonts/Faces/DroidSansFallback` (inline TTF, max 3,939,852 bytes,
  same-size replacement, zero padded).
- Unreal shapes and orders Arabic itself: ship LOGICAL Arabic. Pre-shaped/reversed text comes out wrong.
- Side effect: DroidSansFallback glyphs (rare CJK) are gone while the mod is installed.

## 2026-12-29: full translation (2,736 lines Arabic + 137 kept as is = 2,873)
- Source of truth: `translations/batches/NN.tsv` (line number<TAB>Arabic, 10 batches) + `translations/fixes.tsv` (review corrections, win over batches) + `translations/ar_opening.tsv`.
- `tools/tr.py merge` -> `translations/ar_all.tsv` and a final check; `tools/build.py` -> `build/arabic`. To change a line: add `number<TAB>new text` to `translations/fixes.tsv`, then run both.
- `tools/rev.py NN` shows a batch side by side with the English. Style: `translations/STYLE.md`. Terms: `translations/GLOSSARY.tsv`.
- Every line was read against the English in review. CHIBI is feminine (EN and FR say "she").
- Kept: EULA, studio and product names, language names, Japanese title art, scoreboard initials.
- Seen in the game: main menu, lobby, character select, game select, episode titles, pause, settings, split-screen dialogue with names and objectives.

## Subtitle style & separate fonts (works in the game)
- All subtitle style lives in `DA_SubtitleDisplayOptions` (outline int, letter spacing int, 10 font sizes, colours, box opacities), used by WBP_DialogueText. `DT_RichTextStyles` holds a second copy of the outline.
  Stock: outline 3, spacing 150, sizes 20 20 24 27 27 22 22 26 29 29. Final build: outline 3, spacing 0, scale `1.00×` (stock size). Same-size byte patch, no material or extra draw.
- `Roboto_Dialogue` = subtitles only (**Scheherazade New Bold**, SIL OFL 1.1). `Orbitals-Regular_Font` = headings and buttons (**Changa 800**, SIL OFL 1.1). `Orbitals-Light_Font` = small text (**Changa 600**, SIL OFL 1.1). Each has a Korean sub-face with its own `.ufont` file in the pak.
- The Korean ranges in each font asset become the Arabic blocks, and the matching NotoSansKR `.ufont` is replaced. Cost: no Korean text while the mod is installed.
- A cooked `.ufont` = int32 length + font file. The builder writes it; seen in the game.
- Menu assets also map the space to the Arabic font; subtitles keep their original spacing.

## Right-to-left game & title logo (works in the game). Current build: `build/arabic` (`tools/build.py`)
- Arabic is its own language `ar-DZ` (0-9 digits): `Game.locmeta`, `ar-DZ/Game.locres`, `DefaultGame.ini`, and `Slate.EnableLayoutLocalization=1` in `DefaultEngine.ini`. English is the game's original text again. The player picks «العربية» in Settings > Language > Text.
- RTL is OPT-IN: `Slate.ShouldFollowCultureByDefault=0`, and only the widgets in `CULTURE` (`tools/rtl_widgets.py`) get FlowDirectionPreference=Culture. So crosshairs, emote wheel, meters, button sequences, maps, in-world monitors and minigames keep the original order. `LTR` = nodes inside mirrored widgets that must not flip (sliders, toggles, controller drawings, player 1/2 order).
- Unreal quirks found: (1) a mirrored HorizontalBox with only auto-size children, stretched by its slot, leaves the spare width on the RIGHT: slot HAlign must be Left (`hboxscan.py` finds them, `packed()` fixes them); (2) SizeBox alignment does not flip (`objective()`); (3) canvas anchors never mirror (`redpanel()` turns the settings side panel into an overlay); (4) render-transform X does mirror.
- Bug fixed: the widget patcher corrupted nodes with a render transform (froze the game when a level loaded). `flow()` now asserts that all other bytes are unchanged.
- Test any checkpoint: `CKPT="<checkpoint>|" CULT=ar-DZ LIVE=1 ... run_test.py` (edits the test copy's save only).
- `tools/lint_ar.py` = editorial lint. NOTE: it numbers lines from 1; `translations/fixes.tsv` numbers from 0.
- Title logo **«مدارات»** patched across all 5 UE5 logo textures (`T_UI_OrbitalsLogo`, `T_UI_Logo_Outline`, `T_UI_Logo_Outline_star`, `T_UI_Logo_Stroke`, `T_UI_Logo_Flat`) via `tools/texpatch.py`.
- Release: `tools/pack.py arabic Orbitals-Arabic-1.0 1.0`; `tools/test_installer.sh Orbitals-Arabic-1.0` = 17 installer tests on fake game folders.

## 2026-12-30: polish pass, version 1.0
- Minigame lobby is no longer mirrored (the panel covered the characters); title aligned with its description.
- 36 texts that every official language shows in English are translated through `translations/extra.tsv` (namespace "", key hash in `tools/lochash.py`).
- Menu text: no shadda + vowel pairs (Changa spreads them). Dialogue font has the ligatures, so dialogue keeps them.
- Package: `release/Orbitals-Arabic-1.0.zip`. Test results: `docs/TEST_REPORT.md`.
