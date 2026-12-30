"""Build the single-file Orbitals-Arabic-1.0-Setup.exe wrapper using .NET csc.exe.

Generates installer/assets/orbitals_arabic.ico if missing, then compiles
tools/sfx_stub.cs with release/Orbitals-Arabic-1.0.zip embedded as a managed resource.
"""
import hashlib
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ICO_PATH = ROOT / 'installer' / 'assets' / 'orbitals_arabic.ico'
STUB_CS = ROOT / 'tools' / 'sfx_stub.cs'
ZIP_PATH = ROOT / 'release' / 'Orbitals-Arabic-1.0.zip'
OUT_EXE = ROOT / 'release' / 'Orbitals-Arabic-1.0-Setup.exe'
CSC = Path(r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe')


def build_icon(path):
    """Draw a crisp Orbitals 4-point star icon on deep navy background."""
    size = 512
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)

    # Rounded navy badge
    margin = 20
    draw.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=108,
        fill=(9, 20, 42, 255),
        outline=(134, 198, 248, 210),
        width=12,
    )

    # Subtle crimson radial halo
    cx = cy = size / 2
    glow = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for r in range(190, 20, -10):
        alpha = int(40 * (1 - r / 190.0) ** 1.8)
        gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(230, 57, 70, alpha))
    im = Image.alpha_composite(im, glow)
    draw = ImageDraw.Draw(im)

    def star_pts(outer, inner):
        return [
            (cx, cy - outer),
            (cx + inner, cy - inner),
            (cx + outer, cy),
            (cx + inner, cy + inner),
            (cx, cy + outer),
            (cx - inner, cy + inner),
            (cx - outer, cy),
            (cx - inner, cy - inner),
        ]

    draw.polygon(star_pts(198, 28), fill=(230, 57, 70, 255))
    draw.polygon(star_pts(118, 20), fill=(242, 236, 228, 255))

    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(
        path,
        format='ICO',
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print(f'icon: {path} ({path.stat().st_size} B)')


def main():
    if not CSC.is_file():
        sys.exit(f'csc.exe not found at {CSC}')
    if not ZIP_PATH.is_file():
        sys.exit(f'ZIP not found at {ZIP_PATH}')
    build_icon(ICO_PATH)

    cmd = [
        str(CSC),
        '/nologo',
        '/target:winexe',
        '/optimize+',
        f'/win32icon:{ICO_PATH}',
        '/r:System.IO.Compression.FileSystem.dll',
        '/r:System.Windows.Forms.dll',
        f'/resource:{ZIP_PATH},Orbitals-Arabic.zip',
        f'/out:{OUT_EXE}',
        str(STUB_CS),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f'csc.exe failed:\n{res.stdout}\n{res.stderr}')

    sha = hashlib.sha256(OUT_EXE.read_bytes()).hexdigest()
    print(f'EXE_SIZE={OUT_EXE.stat().st_size}')
    print(f'EXE_SHA256={sha}')
    print(f'built: {OUT_EXE}')


if __name__ == '__main__':
    main()
