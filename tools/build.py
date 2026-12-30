"""Self-contained Orbitals Arabic mod builder (text, fonts, subtitle style, RTL widgets).

Usage:
  python -B -X utf8 tools/build.py

Environment:
  ORBITALS_GAME_DIR   Path to OrbitalsPCRecomp root (default in tools/paths.py).
"""
import argparse
import hashlib
import io
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fontTools.ttLib import TTFont

import fansub_font as FF
import locres
import lochash
import rtl_widgets
import texpatch
import wtree
from orbpak import PAK, S, check_hash, read, write
from pakls import Pak
from paths import BUILD_DIR, FONTS_DIR, GLOBAL_UTOC, TR_DIR, WORK_DIR

CULTURE = 'ar-DZ'  # Arabic with Western digits (0-9)
LANG_KEY = 'SettingItemOption_Language_Portuguese'  # unused language slot repurposed for العربية
LOC_PREFIX = 'Orbitals/Content/Localization/Game/'
EN_LOCRES = LOC_PREFIX + 'en-US/Game.locres'
LOCMETA = LOC_PREFIX + 'Game.locmeta'
UFONT_PREFIX = 'Orbitals/Content/Orbitals/UI/Fonts/Fonts_kr/NotoSansKR-'


def unescape(s):
    out = []
    i = 0
    while i < len(s):
        if s[i] == '\\' and i + 1 < len(s):
            out.append({'n': '\n', 'r': '\r', 't': '\t', '\\': '\\'}[s[i + 1]])
            i += 2
        else:
            out.append(s[i])
            i += 1
    return ''.join(out)


def load_translations():
    table = {}
    with open(TR_DIR / 'ar_all.tsv', encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            if not line:
                continue
            key, val = line.split('\t', 1)
            table[key] = unescape(val)
    return table


def set_key(data, key, val):
    r = locres.parse(data)
    hits = 0
    for _, _, ks in r['ns']:
        for j, (kh, k, sh, idx) in enumerate(ks):
            if k[0] == key:
                r['strs'].append(((val, True), 1))
                ks[j] = (kh, k, sh, len(r['strs']) - 1)
                hits += 1
    assert hits == 1, f'Expected 1 hit for {key}, got {hits}'
    return locres.build(r)


def build_arabic_locres(en_data, translations):
    r = locres.parse(en_data)
    strs = r['strs']
    seen = set()
    for _, ns, ks in r['ns']:
        for j, (kh, k, sh, idx) in enumerate(ks):
            full_id = ns[0] + '::' + k[0]
            if full_id in translations:
                seen.add(full_id)
                strs.append(((translations[full_id], True), 1))
                ks[j] = (kh, k, sh, len(strs) - 1)
    assert seen == set(translations), f'Unmatched translation keys: {list(set(translations) - seen)[:5]}'

    # Set language label in ar-DZ
    hits = 0
    for _, _, ks in r['ns']:
        for j, (kh, k, sh, idx) in enumerate(ks):
            if k[0] == LANG_KEY:
                strs.append((('العربية', True), 1))
                ks[j] = (kh, k, sh, len(strs) - 1)
                hits += 1
    assert hits == 1, f'Expected 1 hit for {LANG_KEY}, got {hits}'

    # Append strings omitted by developers from all official locres files (empty namespace)
    rows = [l.rstrip('\n').split('\t') for l in open(TR_DIR / 'extra.tsv', encoding='utf-8') if l.strip()]
    have = {k[0] for _, _, ks in r['ns'] for _, k, _, _ in ks}
    extra_ks = []
    for k, _, src, ar in rows:
        assert k not in have and len(k) == 32, f'Invalid/duplicate extra key: {k}'
        have.add(k)
        strs.append(((ar, True), 1))
        extra_ks.append((lochash.key(k), (k, False), lochash.crc(src), len(strs) - 1))
    r['ns'].append((lochash.key(''), ('', False), extra_ks))
    r['n'] += len(extra_ks)
    built = locres.build(r)
    assert locres.build(locres.parse(built)) == built
    return built, len(seen), len(extra_ks)


def patch_ini(game, name, subs):
    b = read(game, name)
    for old, new in subs:
        ob = old.encode()
        assert b.count(ob) == 1, (name, old, b.count(ob))
        b = b.replace(ob, new.encode())
    return b


def make_container(out_base, chunks, global_hdr):
    bs = 65536
    ids = ol = cb = met = b''
    u = b''
    pos = 0
    for cid, d in chunks:
        ids += cid
        ol += pos.to_bytes(5, 'big') + len(d).to_bytes(5, 'big')
        for i in range(0, len(d), bs):
            c = d[i:i + bs]
            cb += (
                len(u).to_bytes(5, 'little')
                + len(c).to_bytes(3, 'little')
                + len(c).to_bytes(3, 'little')
                + b'\0'
            )
            u += c + b'\0' * (-len(c) % 16)
        pos += -(-len(d) // bs) * bs
        met += hashlib.sha1(d).digest() + b'\0' * 4
    h = bytearray(global_hdr[:144])
    struct.pack_into('<8I', h, 20, 144, len(chunks), len(cb) // 12, 12, 0, 32, bs, 0)
    struct.pack_into('<I', h, 52, 1)
    h[56:64] = b'\xff' * 8
    h[64:80] = b'\0' * 16
    h[80] = 0
    struct.pack_into('<IQI', h, 84, 0, 2**64 - 1, 0)
    h[100:144] = b'\0' * 44
    with open(out_base + '.utoc', 'wb') as f:
        f.write(bytes(h) + ids + ol + cb + met)
    with open(out_base + '.ucas', 'wb') as f:
        f.write(u)


def io_asset(io_store, name):
    k = next(x for x in io_store.files if x.endswith('/' + name + '.uasset'))
    idx = io_store.files[k]
    return idx, io_store.read(idx)


def patch_font_ranges(io_store, name):
    ar_ranges = [0x600, 0x6FF, 0x750, 0x77F, 0x8A0, 0x8FF, 0xFB50, 0xFDFF, 0x20, 0x20]
    ranges = ar_ranges if name != 'Roboto_Dialogue' else ar_ranges[:8] + [0xFE70, 0xFEFE]
    idx, d = io_asset(io_store, name)
    at = d.find(bytes.fromhex('0005000501') + struct.pack('<I', 0x1100))
    assert at > 0 and d.count(d[at:at + 16]) == 1, name
    b = bytearray(d)
    for k in range(5):
        for j in range(2):
            off = at + 16 * k + (5 if j == 0 else 12)
            assert b[at + 16 * k:at + 16 * k + 5] == bytes.fromhex('0005000501')
            assert b[at + 16 * k + 9:at + 16 * k + 12] == bytes.fromhex('000501')
            struct.pack_into('<I', b, off, ranges[2 * k + j])
    end_o = at + 80
    assert b[end_o:end_o + 4] == b'\0' * 4
    sc = b.find(bytes.fromhex('f9ffffff00000000'), end_o) + 8
    assert end_o < sc < end_o + 60
    v, = struct.unpack_from('<f', b, sc)
    assert 0.9 < v < 1.3, (name, v)
    struct.pack_into('<f', b, sc, 1.0)
    assert len(b) == len(d)
    return io_store.ids[idx], bytes(b)


def build_menu_font(vf_path, weight, alef_height, width):
    raw = FF.static(vf_path, weight)
    scale = alef_height / FF.alef(TTFont(io.BytesIO(raw)))
    return FF.make(io.BytesIO(raw), width, scale)


def build_subtitle_font():
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    src = FONTS_DIR / 'ScheherazadeNew-Bold.ttf'
    scale = 0.707 / FF.alef(TTFont(src))
    face = FF.make(src, 1.0, scale, 0, 1)
    (WORK_DIR / 'sub_font.ttf').write_bytes(face)
    return face


def main():
    ap = argparse.ArgumentParser(description='Build Orbitals Arabic mod package files.')
    ap.add_argument('--out-tag', default='arabic', help='Subfolder inside build/ (default: arabic)')
    ap.add_argument('--outline', type=int, default=3)
    ap.add_argument('--size-scale', type=float, default=1.0)
    ap.add_argument('--letter-spacing', type=int, default=0)
    ap.add_argument('--alef-height', type=float, default=0.75)
    ap.add_argument('--menu-width', type=float, default=1.0)
    ap.add_argument('--no-logo', action='store_true', help='Skip Arabic title logo texture patching')
    args = ap.parse_args()

    out_tag = args.out_tag
    game = Pak(PAK)
    io_store = wtree.io
    translations = load_translations()

    files = {}
    en_data = read(game, EN_LOCRES)
    ar_data, n_ar, n_extra = build_arabic_locres(en_data, translations)
    files[LOC_PREFIX + CULTURE + '/Game.locres'] = ar_data

    # Patch the repurposed language label across every remaining shipped language (except ko-KR, which is replaced)
    patched_langs = []
    for n in sorted(game.files):
        if n.startswith(LOC_PREFIX) and n.endswith('/Game.locres'):
            lang = n.split('/')[-2]
            if lang == 'ko-KR':
                continue
            files[n] = set_key(read(game, n), LANG_KEY, 'العربية')
            patched_langs.append(lang)

    # Patch Game.locmeta: add ar-DZ, remove ko-KR
    meta = read(game, LOCMETA)
    anchor = struct.pack('<i', 13) + S('de-DE')
    ko = S('ko-KR')
    assert meta.count(anchor) == 1 and meta.count(ko) == 1
    files[LOCMETA] = meta.replace(anchor, struct.pack('<i', 13) + S(CULTURE) + S('de-DE')).replace(ko, b'')

    # Patch INIs for ar-DZ registration and opt-in RTL layout
    files['Orbitals/Config/DefaultGame.ini'] = patch_ini(game, 'Orbitals/Config/DefaultGame.ini', [
        ('CultureNameToStringTableKeyMap=((', f'CultureNameToStringTableKeyMap=(("{CULTURE}", "{LANG_KEY}"),('),
        ('+CultureOrder=ja-JP\r\n', f'+CultureOrder={CULTURE}\r\n+CultureOrder=ja-JP\r\n'),
        ('+CultureOrder=ko-KR\r\n', ''),
        ('("ko-KR", "SettingItemOption_Language_Korean"),', ''),
        ('("ko", "ko-KR"),', ''),
        ('LanguageTagToCultureNameMap=((', f'LanguageTagToCultureNameMap=(("ar", "{CULTURE}"),('),
        ('+CulturesToStage=fr-FR\r\n', f'+CulturesToStage=fr-FR\r\n+CulturesToStage={CULTURE}\r\n'),
    ])
    files['Orbitals/Config/DefaultEngine.ini'] = patch_ini(game, 'Orbitals/Config/DefaultEngine.ini', [
        ('[ConsoleVariables]\r\n', '[ConsoleVariables]\r\nSlate.EnableLayoutLocalization=1\r\nSlate.ShouldFollowCultureByDefault=0\r\n'),
    ])

    # Build menu and subtitle fonts from bundled OFL fonts
    changa_vf = FONTS_DIR / 'Changa-VF.ttf'
    heavy = build_menu_font(changa_vf, 800, args.alef_height, args.menu_width)
    body = build_menu_font(changa_vf, 600, args.alef_height, args.menu_width)
    sub = build_subtitle_font()

    for suffix, data in (('SemiBold', sub), ('Black', heavy), ('Bold', body)):
        name = UFONT_PREFIX + suffix + '.ufont'
        assert name in game.files, name
        files[name] = struct.pack('<i', len(data)) + data

    # Write & verify _P.pak
    out_dir = BUILD_DIR / out_tag / 'Orbitals' / 'Content' / 'Paks'
    out_dir.mkdir(parents=True, exist_ok=True)
    pak_path = out_dir / 'Orbitals-Switch2_P.pak'
    write(str(pak_path), files)
    chk = Pak(str(pak_path))
    assert all(read(chk, n) == d for n, d in files.items())
    assert check_hash(chk) == (len(files), len(files))

    # Build IoStore chunks: DroidSansFallback, subtitle styles, font ranges, RTL widgets
    droid_i, droid_d = io_asset(io_store, 'DroidSansFallback')
    stock_droid = read(game, 'Engine/Content/Slate/Fonts/DroidSansFallback.ttf')
    at = droid_d.find(stock_droid[:64])
    cap = struct.unpack_from('<i', droid_d, at - 4)[0]
    assert cap == len(stock_droid) and droid_d[at:at + cap] == stock_droid
    assert len(body) < cap and len(sub) < cap
    droid_new = droid_d[:at] + body + b'\0' * (cap - len(body)) + droid_d[at + cap:]
    assert len(droid_new) == len(droid_d)

    i_sub, d_sub = io_asset(io_store, 'DA_SubtitleDisplayOptions')
    sizes = (20, 20, 24, 27, 27, 22, 22, 26, 29, 29)
    old_sub = b'\x00\x03' + struct.pack('<i', 3) + b'\0' * 8 + struct.pack('<11i', 150, *sizes)
    assert d_sub.count(old_sub) == 1
    new_sub = d_sub.replace(
        old_sub,
        b'\x00\x03' + struct.pack('<i', args.outline) + b'\0' * 8
        + struct.pack('<11i', args.letter_spacing, *[round(x * args.size_scale) for x in sizes]),
    )
    assert len(new_sub) == len(d_sub)

    i_rt, d_rt = io_asset(io_store, 'DT_RichTextStyles')
    old_rt = bytes.fromhex('800f3e03000000')
    assert d_rt.count(old_rt) == 2
    new_rt = d_rt.replace(old_rt, b'\x80\x0f\x3e' + struct.pack('<i', args.outline))
    assert len(new_rt) == len(d_rt)

    chunks = [
        (io_store.ids[droid_i], droid_new),
        (io_store.ids[i_sub], new_sub),
        (io_store.ids[i_rt], new_rt),
        patch_font_ranges(io_store, 'Roboto_Dialogue'),
        patch_font_ranges(io_store, 'Orbitals-Regular_Font'),
        patch_font_ranges(io_store, 'Orbitals-Light_Font'),
    ]
    chunks += [(io_store.ids[i], d) for _, i, d in rtl_widgets.all_()]
    if not args.no_logo:
        chunks += texpatch.patch_logo_assets(io_store)
    assert len({c for c, _ in chunks}) == len(chunks), 'Duplicate chunk IDs'

    global_hdr = open(GLOBAL_UTOC, 'rb').read()
    make_container(str(out_dir / 'Orbitals-Switch2_P'), chunks, global_hdr)

    print(
        f'Built {out_tag}: '
        f'{n_ar} ar + {n_extra} extra, '
        f'{len(patched_langs)} lang labels patched, '
        f'{len(files)} pak files, {len(chunks)} iostore chunks, '
        f'fonts heavy={len(heavy)} body={len(body)} sub={len(sub)}'
    )


if __name__ == '__main__':
    main()
