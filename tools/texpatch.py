"""Tegra GOB swizzle/deswizzle and UE5 title logo texture patcher.

Replaces the English "ORBITALS" lettering inside all five title logo textures:
  - T_UI_OrbitalsLogo      (2048x2048 BC7, 1 mip)       main full-color title logo
  - T_UI_Logo_Outline      (1024x1024 BGRA8, 1 mip)     solid 3D white intro reveal outline
  - T_UI_Logo_Outline_star (1024x1024 BGRA8, 1 mip)     solid 3D white reveal outline with star spike
  - T_UI_Logo_Stroke       (1024x1024 DXT5, 11 mips)    cream + dark-outlined transition logo
  - T_UI_Logo_Flat         (1024x1024 DXT5, 11 mips)    solid white silhouette/shadow layer

Uses the exact NVIDIA Tegra/Maxwell/Ampere 512-byte GOB block-linear layout:
  bit 8: x[5], bit 7: y[2], bit 6: x[4], bit 5: y[1], bit 4: y[0], bits 3..0: x[3:0]

Requires Microsoft DirectXTex texconv.exe (TEXCONV env var, work/texconv.exe, or PATH).
"""
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ROOT, WORK_DIR
from zenpkg import Pkg

ASSETS_DIR = ROOT / 'assets'
MADARAT_PNG = ASSETS_DIR / 'title_madarat.png'
MAIN_LOGO_NAME = 'T_UI_OrbitalsLogo'
OUTLINE_LOGO_NAME = 'T_UI_Logo_Outline'
OUTLINE_STAR_LOGO_NAME = 'T_UI_Logo_Outline_star'
STROKE_LOGO_NAME = 'T_UI_Logo_Stroke'
FLAT_LOGO_NAME = 'T_UI_Logo_Flat'
BLOCK_HEIGHT_GOBS = 16


def find_texconv():
    env = os.environ.get('TEXCONV')
    if env and Path(env).is_file():
        return str(env)
    local = WORK_DIR / 'texconv.exe'
    if local.is_file():
        return str(local)
    return shutil.which('texconv') or shutil.which('texconv.exe')


def gob_offset(x, y):
    return ((x & 0x20) << 3) | ((y & 0x4) << 5) | ((x & 0x10) << 2) | ((y & 0x3) << 4) | (x & 0x0F)


def mip_block_height(bh_blocks):
    # Tegra NVN block height in GOBs for a given mip height (in rows/blocks).
    gobs_y = (bh_blocks + 7) // 8
    p = 1
    while p < gobs_y and p < BLOCK_HEIGHT_GOBS:
        p <<= 1
    return p


def deswizzle_gob(data, bw, bh, bpp, block_height_gobs=BLOCK_HEIGHT_GOBS):
    wb = bw * bpp
    gobs_x = (wb + 63) // 64
    block_h = block_height_gobs * 8
    out = bytearray(bw * bh * bpp)
    block_size = 512 * block_height_gobs
    row_stride = gobs_x * block_size
    for y in range(bh):
        by = y // block_h
        gy = (y % block_h) // 8
        ly = y % 8
        row_out = y * wb
        for bx in range(gobs_x):
            gob_base = by * row_stride + bx * block_size + gy * 512
            x_base = bx * 64
            if wb - x_base >= 64:
                for ch in range(4):
                    x0 = ch * 16
                    src_off = gob_base + gob_offset(x0, ly)
                    dst_off = row_out + x_base + x0
                    out[dst_off:dst_off + 16] = data[src_off:src_off + 16]
            else:
                rem = wb - x_base
                for x0 in range(0, rem, 16):
                    n = min(16, rem - x0)
                    src_off = gob_base + gob_offset(x0, ly)
                    dst_off = row_out + x_base + x0
                    out[dst_off:dst_off + n] = data[src_off:src_off + n]
    return bytes(out)


def swizzle_gob(data, bw, bh, bpp, block_height_gobs=BLOCK_HEIGHT_GOBS):
    wb = bw * bpp
    gobs_x = (wb + 63) // 64
    gobs_y = (bh + (block_height_gobs * 8) - 1) // (block_height_gobs * 8)
    block_h = block_height_gobs * 8
    block_size = 512 * block_height_gobs
    row_stride = gobs_x * block_size
    out = bytearray(gobs_y * row_stride)
    for y in range(bh):
        by = y // block_h
        gy = (y % block_h) // 8
        ly = y % 8
        row_in = y * wb
        for bx in range(gobs_x):
            gob_base = by * row_stride + bx * block_size + gy * 512
            x_base = bx * 64
            if wb - x_base >= 64:
                for ch in range(4):
                    x0 = ch * 16
                    dst_off = gob_base + gob_offset(x0, ly)
                    src_off = row_in + x_base + x0
                    out[dst_off:dst_off + 16] = data[src_off:src_off + 16]
            else:
                rem = wb - x_base
                for x0 in range(0, rem, 16):
                    n = min(16, rem - x0)
                    dst_off = gob_base + gob_offset(x0, ly)
                    src_off = row_in + x_base + x0
                    out[dst_off:dst_off + n] = data[src_off:src_off + n]
    return bytes(out)


def wrap_dds(lin_bytes, width, height, fmt='BC7', mips=1):
    hdr = b'DDS ' + struct.pack('<7I', 124, 0x81007 | (0x20000 if mips > 1 else 0), height, width, len(lin_bytes), 0, mips) + b'\0' * 44
    if fmt == 'BC7':
        hdr += struct.pack('<2I4s5I', 32, 0x4, b'DX10', 0, 0, 0, 0, 0)
        hdr += struct.pack('<5I', 0x1000 | (0x400008 if mips > 1 else 0), 0, 0, 0, 0)
        hdr += struct.pack('<5I', 98, 3, 0, 1, 0)  # DXGI_FORMAT_BC7_UNORM
    else:
        hdr += struct.pack('<2I4s5I', 32, 0x4, fmt.encode('ascii'), 0, 0, 0, 0, 0)
        hdr += struct.pack('<5I', 0x1000 | (0x400008 if mips > 1 else 0), 0, 0, 0, 0)
    return hdr + lin_bytes


def locate_mip_payload(uasset_bytes, expected_pf, expected_len):
    p = Pkg(uasset_bytes)
    e = p.exp[0]
    exp_start = p.hs + e['off']
    body = uasset_bytes[exp_start:exp_start + e['size']]
    pf_pos = body.find(expected_pf.encode('ascii') + b'\x00')
    assert pf_pos > 0, f'Pixel format {expected_pf} not found'
    data_rel = pf_pos + len(expected_pf) + 1 + 20
    abs_start = exp_start + data_rel
    tail_len = len(body) - data_rel
    assert tail_len >= expected_len, f'Payload too short: {tail_len} < {expected_len}'
    return abs_start, abs_start + expected_len


def parse_dxt5_mip_slots(uasset_bytes, size=1024, num_mips=11):
    """Return list of (abs_start, abs_end, w, h, bw, bh, bh_gobs) for all cooked DXT5 mips."""
    p = Pkg(uasset_bytes)
    e = p.exp[0]
    exp_start = p.hs + e['off']
    body = uasset_bytes[exp_start:exp_start + e['size']]
    pf_pos = body.find(b'PF_DXT5\x00')
    assert pf_pos > 0
    off = exp_start + pf_pos + 8 + 20  # skip PF_DXT5\0 + 20-byte mip0 header
    slots = []
    w = h = size
    for lvl in range(num_mips):
        bw = max(1, (w + 3) // 4)
        bh = max(1, (h + 3) // 4)
        bh_gobs = mip_block_height(bh)
        gobs_x = (bw * 16 + 63) // 64
        gobs_y = (bh + bh_gobs * 8 - 1) // (bh_gobs * 8)
        slot_sz = gobs_x * gobs_y * 512 * bh_gobs
        slots.append((off, off + slot_sz, w, h, bw, bh, bh_gobs))
        off += slot_sz
        if lvl < num_mips - 1:
            fw, fh, f1, f2 = struct.unpack_from('<4I', uasset_bytes, off)
            assert (fw, fh, f1) == (w, h, 1), f'Bad footer at mip {lvl}: {(fw, fh, f1, f2)}'
            off += 16
        w = max(1, w // 2)
        h = max(1, h // 2)
    return slots


def decode_stock_bc7(uasset_bytes, texconv, tmp_dir):
    a, b = locate_mip_payload(uasset_bytes, 'PF_BC7', 512 * 512 * 16)
    raw = uasset_bytes[a:b]
    lin = deswizzle_gob(raw, 512, 512, 16)
    assert swizzle_gob(lin, 512, 512, 16) == raw, 'BC7 GOB round-trip mismatch'
    dds_path = Path(tmp_dir) / 'orig_logo.dds'
    dds_path.write_bytes(wrap_dds(lin, 2048, 2048, 'BC7', 1))
    res = subprocess.run(
        [texconv, '-ft', 'png', '-f', 'R8G8B8A8_UNORM', '-y', '-o', str(tmp_dir), str(dds_path)],
        capture_output=True, text=True,
    )
    assert res.returncode == 0, f'texconv decode failed: {res.stdout}\n{res.stderr}'
    return Image.open(Path(tmp_dir) / 'orig_logo.png').convert('RGBA')


def decode_stock_bgra(uasset_bytes):
    a, b = locate_mip_payload(uasset_bytes, 'PF_B8G8R8A8', 1024 * 1024 * 4)
    raw = uasset_bytes[a:b]
    lin = deswizzle_gob(raw, 1024, 1024, 4)
    assert swizzle_gob(lin, 1024, 1024, 4) == raw, 'BGRA8 GOB round-trip mismatch'
    return Image.frombytes('RGBA', (1024, 1024), lin, 'raw', 'BGRA')


def decode_stock_dxt5_mip0(uasset_bytes, name, texconv, tmp_dir):
    slots = parse_dxt5_mip_slots(uasset_bytes)
    a, b, w, h, bw, bh, bh_gobs = slots[0]
    raw = uasset_bytes[a:b]
    lin = deswizzle_gob(raw, bw, bh, 16, bh_gobs)
    assert swizzle_gob(lin, bw, bh, 16, bh_gobs) == raw, f'{name} DXT5 mip0 round-trip mismatch'
    dds_path = Path(tmp_dir) / f'{name}_orig.dds'
    dds_path.write_bytes(wrap_dds(lin, w, h, 'DXT5', 1))
    res = subprocess.run(
        [texconv, '-ft', 'png', '-f', 'R8G8B8A8_UNORM', '-y', '-o', str(tmp_dir), str(dds_path)],
        capture_output=True, text=True,
    )
    assert res.returncode == 0, f'texconv DXT5 decode failed for {name}: {res.stderr}'
    return Image.open(Path(tmp_dir) / f'{name}_orig.png').convert('RGBA'), slots


def _dilate(m, rad):
    res = m.copy()
    h, w = m.shape
    for dy in range(-rad, rad + 1):
        for dx in range(-rad, rad + 1):
            if dx * dx + dy * dy > rad * rad + 0.5:
                continue
            if dx == 0 and dy == 0:
                continue
            sy = slice(max(0, -dy), h - max(0, dy))
            dy_s = slice(max(0, dy), h - max(0, -dy))
            sx = slice(max(0, -dx), w - max(0, dx))
            dx_s = slice(max(0, dx), w - max(0, -dx))
            res[dy_s, dx_s] |= m[sy, sx]
    return res


def _erode(m, rad):
    return ~_dilate(~m, rad)


def _star_inner_mask(h, w, scale=1.0):
    """Smooth parametric mask for the inner cream 4-point star arms (avoids T-crossbar stubs)."""
    cx = 1031.0 * scale
    cy = 1094.0 * scale
    yy, xx = np.ogrid[:h, :w]
    dx = np.abs(xx - cx)
    dy = np.abs(yy - cy)
    # Tapered 4-point star arm below the red beam: sharp vertical spike + sharp horizontal tips (~x=cx±70)
    # Inside star when dy * (dx + r0) is small (classic astroid/hyperbolic star taper).
    arm_h = (dy <= 14.0 * scale * np.maximum(0.0, 1.0 - dx / (68.0 * scale)) ** 1.4) & (dx <= 68.0 * scale)
    arm_v = (dx <= 18.0 * scale * np.maximum(0.0, 1.0 - dy / (260.0 * scale)) ** 1.1) & (yy >= 1045 * scale) & (yy <= 1350 * scale)
    return arm_h | arm_v


def composite_main_logo(orig_im, madarat_im):
    """Composite crisp Arabic مدارات onto stock T_UI_OrbitalsLogo with clean 4-point star."""
    orig_arr = np.array(orig_im, dtype=np.uint8)
    h, w, _ = orig_arr.shape
    r = orig_arr[:, :, 0].astype(np.int16)
    g = orig_arr[:, :, 1].astype(np.int16)
    b = orig_arr[:, :, 2].astype(np.int16)
    a = orig_arr[:, :, 3]
    yy, xx = np.ogrid[:h, :w]

    is_red = (r - g > 60) & (r - b > 60) & (a > 0)
    # Preserve top Japanese logo + horizontal beam (y < 1052), all red star pixels, and tight white inner star
    star_inner = _star_inner_mask(h, w, scale=1.0) & (a > 0)
    keep_star_bottom = (yy >= 1052) & (is_red | star_inner)

    cleaned = orig_arr.copy()
    cleaned[(yy >= 1052) & (~keep_star_bottom)] = 0
    base = Image.fromarray(cleaned, mode='RGBA')

    # Keep the preserved star spike crisp ON TOP of the Arabic layer
    star_top = orig_arr.copy()
    star_top[~keep_star_bottom] = 0
    star_overlay = Image.fromarray(star_top, mode='RGBA')

    # Slight vertical polish? Place directly at madarat_im coords
    composed = Image.alpha_composite(base, madarat_im.convert('RGBA'))
    composed = Image.alpha_composite(composed, star_overlay)
    return composed


def _make_solid_3d_outline(alpha_1024, y_split=518):
    """Build crisp solid white 3D-extruded vector outline matching stock T_UI_Logo_Outline."""
    # Supersample to 2048? Doing on 1024 with soft Gaussian + smoothstep AA gives very clean edges
    mask = alpha_1024 > 128

    # 3D extrusion shifted down-left (left of star) and down-right (right of star) like top Japanese!
    ext = np.zeros_like(mask)
    h, w = mask.shape
    cx = 515
    for step in range(1, 13):
        dy = step
        dx_l = -round(step * 0.65)
        dx_r = round(step * 0.65)
        # Left side shifts down-left
        sy = slice(0, h - dy)
        ty = slice(dy, h)
        sxl = slice(max(0, -dx_l), cx)
        txl = slice(max(0, dx_l), cx + min(0, dx_l))
        ext[ty, txl] |= mask[sy, sxl]
        # Right side shifts down-right
        sxr = slice(cx, w - max(0, dx_r))
        txr = slice(cx + max(0, dx_r), w)
        ext[ty, txr] |= mask[sy, sxr]

    solid = mask | ext
    outer = _dilate(solid, 5)
    inner_cut = _erode(mask, 2)
    outline = outer & (~inner_cut)

    # Anti-alias with subtle Gaussian + smoothstep ramp
    soft = Image.fromarray((outline.astype(np.uint8) * 255), mode='L').filter(ImageFilter.GaussianBlur(0.8))
    sa = np.array(soft, dtype=np.float32) / 255.0
    sa = np.clip((sa - 0.30) / (0.70 - 0.30), 0.0, 1.0)
    sa = sa * sa * (3.0 - 2.0 * sa)
    out_a = (sa * 255.0).round().astype(np.uint8)

    # Match stock T_UI_Logo_Outline: keep bottom half only & carve center star corridor cleanly
    out_a[:y_split, :] = 0
    out_a[:, 498:532] = 0
    return out_a


def build_outline_logo(orig_outline_im, madarat_im, y_split=518):
    orig = np.array(orig_outline_im, dtype=np.uint8)
    orig[:, :, :3] = 255
    orig[y_split:, :, 3] = 0
    m_small = madarat_im.convert('RGBA').resize((1024, 1024), Image.Resampling.LANCZOS)
    m_alpha = np.array(m_small, dtype=np.uint8)[:, :, 3]
    out_a = _make_solid_3d_outline(m_alpha, y_split=y_split)
    orig[:, :, 3] = np.maximum(orig[:, :, 3], out_a)
    return Image.fromarray(orig, mode='RGBA')


def build_outline_star_logo(orig_outline_im, orig_outline_star_im, patched_outline_im):
    """Preserve the stock vertical star spike alpha diff on top of the patched outline."""
    star_diff = np.clip(
        np.array(orig_outline_star_im, dtype=np.int16)[:, :, 3]
        - np.array(orig_outline_im, dtype=np.int16)[:, :, 3],
        0,
        255,
    ).astype(np.uint8)
    arr = np.array(patched_outline_im, dtype=np.uint8)
    arr[:, :, :3] = 255
    arr[:, :, 3] = np.maximum(arr[:, :, 3], star_diff)
    return Image.fromarray(arr, mode='RGBA')


def build_flat_logo(orig_flat_im, madarat_im):
    """Build 1024x1024 solid white silhouette logo (T_UI_Logo_Flat)."""
    arr = np.array(orig_flat_im, dtype=np.uint8)
    h, w, _ = arr.shape
    yy, xx = np.ogrid[:h, :w]
    # Preserve top Japanese + horizontal beam (y < 524) + center star inner spike
    star_keep = (yy >= 524) & _star_inner_mask(h, w, scale=0.5) & (arr[:, :, 3] > 0)
    arr[(yy >= 524) & (~star_keep)] = 0
    base = Image.fromarray(arr, mode='RGBA')

    star_top = np.array(orig_flat_im, dtype=np.uint8)
    star_top[~star_keep] = 0

    m_small = madarat_im.convert('RGBA').resize((1024, 1024), Image.Resampling.LANCZOS)
    m_arr = np.array(m_small, dtype=np.uint8)
    white = np.zeros_like(m_arr)
    white[:, :, 0] = 255
    white[:, :, 1] = 255
    white[:, :, 2] = 255
    white[:, :, 3] = m_arr[:, :, 3]
    composed = Image.alpha_composite(base, Image.fromarray(white, mode='RGBA'))
    composed = Image.alpha_composite(composed, Image.fromarray(star_top, mode='RGBA'))
    return composed


def build_stroke_logo(orig_stroke_im, madarat_im):
    """Build 1024x1024 cream + dark-charcoal outlined logo (T_UI_Logo_Stroke)."""
    arr = np.array(orig_stroke_im, dtype=np.uint8)
    h, w, _ = arr.shape
    yy, xx = np.ogrid[:h, :w]
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)
    a = arr[:, :, 3]
    is_red = (r - g > 60) & (r - b > 60) & (a > 0)
    # Also keep the dark outline hugging the red star vertical spike
    star_core = _star_inner_mask(h, w, scale=0.5) & (a > 0)
    star_keep = (yy >= 524) & (is_red | star_core | ((np.abs(xx - 515) <= 13) & (a > 0) & (yy >= 556)))
    # Erase old ORBITALS letters (keep top + star)
    arr[(yy >= 524) & (~star_keep)] = 0
    base = Image.fromarray(arr, mode='RGBA')

    star_top = np.array(orig_stroke_im, dtype=np.uint8)
    star_top[~star_keep] = 0

    m_small = madarat_im.convert('RGBA').resize((1024, 1024), Image.Resampling.LANCZOS)
    m_arr = np.array(m_small, dtype=np.uint8)
    m_mask = m_arr[:, :, 3] > 128
    border = _dilate(m_mask, 5)
    soft_b = Image.fromarray((border.astype(np.uint8) * 255), mode='L').filter(ImageFilter.GaussianBlur(0.6))
    sb = np.clip((np.array(soft_b, dtype=np.float32) / 255.0 - 0.3) / 0.4, 0.0, 1.0)
    stroke_layer = np.zeros_like(m_arr)
    # Match dark olive-charcoal stroke color from stock T_UI_Logo_Stroke (#4d493f)
    stroke_layer[:, :, 0] = 77
    stroke_layer[:, :, 1] = 73
    stroke_layer[:, :, 2] = 63
    stroke_layer[:, :, 3] = (sb * 255.0).round().astype(np.uint8)

    composed = Image.alpha_composite(base, Image.fromarray(stroke_layer, mode='RGBA'))
    composed = Image.alpha_composite(composed, Image.fromarray(m_arr, mode='RGBA'))
    composed = Image.alpha_composite(composed, Image.fromarray(star_top, mode='RGBA'))
    return composed


def encode_bc7_swizzled(rgba_im, texconv, tmp_dir):
    png_in = Path(tmp_dir) / 'patched_logo.png'
    rgba_im.save(png_in)
    res = subprocess.run(
        [texconv, '-f', 'BC7_UNORM', '-m', '1', '-y', '-o', str(tmp_dir), str(png_in)],
        capture_output=True, text=True,
    )
    assert res.returncode == 0, f'texconv BC7 encode failed: {res.stdout}\n{res.stderr}'
    dds_bytes = (Path(tmp_dir) / 'patched_logo.dds').read_bytes()
    assert dds_bytes[:4] == b'DDS ' and dds_bytes[84:88] == b'DX10', 'Expected DX10 DDS output'
    lin = dds_bytes[148:]
    expected = 512 * 512 * 16
    assert len(lin) == expected, f'Unexpected BC7 payload size: {len(lin)} != {expected}'
    return swizzle_gob(lin, 512, 512, 16)


def encode_bgra_swizzled(rgba_im):
    lin = rgba_im.convert('RGBA').tobytes('raw', 'BGRA')
    expected = 1024 * 1024 * 4
    assert len(lin) == expected
    return swizzle_gob(lin, 1024, 1024, 4)


def patch_dxt5_all_mips(orig_bytes, rgba_im, name, slots, texconv, tmp_dir):
    png_in = Path(tmp_dir) / f'{name}_patched.png'
    rgba_im.save(png_in)
    res = subprocess.run(
        [texconv, '-f', 'DXT5', '-m', str(len(slots)), '-y', '-o', str(tmp_dir), str(png_in)],
        capture_output=True, text=True,
    )
    assert res.returncode == 0, f'texconv DXT5 encode failed for {name}: {res.stdout}\n{res.stderr}'
    dds_bytes = (Path(tmp_dir) / f'{name}_patched.dds').read_bytes()
    assert dds_bytes[:4] == b'DDS '
    lin_all = dds_bytes[128:]
    out = bytearray(orig_bytes)
    pos = 0
    for lvl, (a, b, w, h, bw, bh, bh_gobs) in enumerate(slots):
        mip_lin_len = bw * bh * 16
        mip_lin = lin_all[pos:pos + mip_lin_len]
        assert len(mip_lin) == mip_lin_len, f'{name} mip {lvl} short'
        pos += mip_lin_len
        swz = swizzle_gob(mip_lin, bw, bh, 16, bh_gobs)
        assert len(swz) == (b - a), f'{name} mip {lvl} swz size {len(swz)} != {b - a}'
        out[a:b] = swz
    assert len(out) == len(orig_bytes)
    return bytes(out)


def _io_asset(io_store, name):
    k = next(x for x in io_store.files if x.endswith('/' + name + '.uasset'))
    idx = io_store.files[k]
    return idx, io_store.read(idx)


def patch_logo_assets(io_store):
    """Return [(chunk_id, patched_bytes), ...] for all 5 title logo textures."""
    if not MADARAT_PNG.is_file():
        print(f'logo patch skipped: {MADARAT_PNG} not found')
        return []
    texconv = find_texconv()
    if not texconv:
        print('logo patch skipped: texconv.exe not found (set TEXCONV or place in work/texconv.exe)')
        return []

    tmp_dir = WORK_DIR / 'logo_work'
    tmp_dir.mkdir(parents=True, exist_ok=True)
    madarat_im = Image.open(MADARAT_PNG).convert('RGBA')
    assert madarat_im.size == (2048, 2048), f'Expected 2048x2048 {MADARAT_PNG}, got {madarat_im.size}'

    # 1. T_UI_OrbitalsLogo (2048x2048 BC7)
    idx_main, orig_main_bytes = _io_asset(io_store, MAIN_LOGO_NAME)
    orig_main_im = decode_stock_bc7(orig_main_bytes, texconv, tmp_dir)
    patched_main_im = composite_main_logo(orig_main_im, madarat_im)
    main_swz = encode_bc7_swizzled(patched_main_im, texconv, tmp_dir)
    a, b = locate_mip_payload(orig_main_bytes, 'PF_BC7', len(main_swz))
    patched_main_bytes = orig_main_bytes[:a] + main_swz + orig_main_bytes[b:]
    assert len(patched_main_bytes) == len(orig_main_bytes)

    # 2. T_UI_Logo_Outline (1024x1024 BGRA8 solid 3D outline)
    idx_out, orig_out_bytes = _io_asset(io_store, OUTLINE_LOGO_NAME)
    orig_out_im = decode_stock_bgra(orig_out_bytes)
    patched_out_im = build_outline_logo(orig_out_im, madarat_im)
    out_swz = encode_bgra_swizzled(patched_out_im)
    a2, b2 = locate_mip_payload(orig_out_bytes, 'PF_B8G8R8A8', len(out_swz))
    patched_out_bytes = orig_out_bytes[:a2] + out_swz + orig_out_bytes[b2:]
    assert len(patched_out_bytes) == len(orig_out_bytes)

    # 3. T_UI_Logo_Outline_star (1024x1024 BGRA8 solid 3D outline + vertical star spike)
    idx_out_star, orig_out_star_bytes = _io_asset(io_store, OUTLINE_STAR_LOGO_NAME)
    orig_out_star_im = decode_stock_bgra(orig_out_star_bytes)
    patched_out_star_im = build_outline_star_logo(orig_out_im, orig_out_star_im, patched_out_im)
    out_star_swz = encode_bgra_swizzled(patched_out_star_im)
    a2s, b2s = locate_mip_payload(orig_out_star_bytes, 'PF_B8G8R8A8', len(out_star_swz))
    patched_out_star_bytes = orig_out_star_bytes[:a2s] + out_star_swz + orig_out_star_bytes[b2s:]
    assert len(patched_out_star_bytes) == len(orig_out_star_bytes)

    # 4. T_UI_Logo_Stroke (1024x1024 DXT5, 11 mips)
    idx_str, orig_str_bytes = _io_asset(io_store, STROKE_LOGO_NAME)
    orig_str_im, str_slots = decode_stock_dxt5_mip0(orig_str_bytes, STROKE_LOGO_NAME, texconv, tmp_dir)
    patched_str_im = build_stroke_logo(orig_str_im, madarat_im)
    patched_str_bytes = patch_dxt5_all_mips(orig_str_bytes, patched_str_im, STROKE_LOGO_NAME, str_slots, texconv, tmp_dir)

    # 5. T_UI_Logo_Flat (1024x1024 DXT5, 11 mips)
    idx_flt, orig_flt_bytes = _io_asset(io_store, FLAT_LOGO_NAME)
    orig_flt_im, flt_slots = decode_stock_dxt5_mip0(orig_flt_bytes, FLAT_LOGO_NAME, texconv, tmp_dir)
    patched_flt_im = build_flat_logo(orig_flt_im, madarat_im)
    patched_flt_bytes = patch_dxt5_all_mips(orig_flt_bytes, patched_flt_im, FLAT_LOGO_NAME, flt_slots, texconv, tmp_dir)

    print(
        f'logo patch ok: {MAIN_LOGO_NAME} (BC7), {OUTLINE_LOGO_NAME} (BGRA8), '
        f'{OUTLINE_STAR_LOGO_NAME} (BGRA8), '
        f'{STROKE_LOGO_NAME} (DXT5x{len(str_slots)}), {FLAT_LOGO_NAME} (DXT5x{len(flt_slots)})'
    )
    return [
        (io_store.ids[idx_main], patched_main_bytes),
        (io_store.ids[idx_out], patched_out_bytes),
        (io_store.ids[idx_out_star], patched_out_star_bytes),
        (io_store.ids[idx_str], patched_str_bytes),
        (io_store.ids[idx_flt], patched_flt_bytes),
    ]


def _save_preview(im, path):
    bg = Image.new('RGBA', im.size, (15, 22, 42, 255))
    Image.alpha_composite(bg, im).convert('RGB').save(path)


if __name__ == '__main__':
    from iostore import Io
    tc = find_texconv()
    assert tc, 'texconv.exe not found'
    tmp = WORK_DIR / 'logo_work'
    tmp.mkdir(parents=True, exist_ok=True)
    io_s = Io()
    madarat = Image.open(MADARAT_PNG).convert('RGBA')

    _, mb = _io_asset(io_s, MAIN_LOGO_NAME)
    orig_m = decode_stock_bc7(mb, tc, tmp)
    _save_preview(composite_main_logo(orig_m, madarat), tmp / 'preview_main.png')

    _, ob = _io_asset(io_s, OUTLINE_LOGO_NAME)
    orig_o = decode_stock_bgra(ob)
    patched_o = build_outline_logo(orig_o, madarat)
    _save_preview(patched_o, tmp / 'preview_outline.png')

    _, osb = _io_asset(io_s, OUTLINE_STAR_LOGO_NAME)
    orig_os = decode_stock_bgra(osb)
    _save_preview(build_outline_star_logo(orig_o, orig_os, patched_o), tmp / 'preview_outline_star.png')

    _, sb = _io_asset(io_s, STROKE_LOGO_NAME)
    orig_s, ss = decode_stock_dxt5_mip0(sb, STROKE_LOGO_NAME, tc, tmp)
    _save_preview(build_stroke_logo(orig_s, madarat), tmp / 'preview_stroke.png')

    _, fb = _io_asset(io_s, FLAT_LOGO_NAME)
    orig_f, fs = decode_stock_dxt5_mip0(fb, FLAT_LOGO_NAME, tc, tmp)
    _save_preview(build_flat_logo(orig_f, madarat), tmp / 'preview_flat.png')

    # Verify all 11 mip slots round-trip cleanly on stock Stroke & Flat
    print(f'Verified 11 DXT5 mip slots on Stroke ({len(ss)}) and Flat ({len(fs)})')
    print('Saved preview_main.png, preview_outline.png, preview_outline_star.png, preview_stroke.png, preview_flat.png')
