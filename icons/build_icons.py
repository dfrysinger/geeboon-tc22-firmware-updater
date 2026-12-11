"""Rebuild the app icons from the three SVG designs in this folder.

The icon has three hand-tuned designs, because one drawing can't stay crisp at
every size:

  tc22-firmware-tool.svg     48 px and up: full detail (aluminum grain, knob chamfer, clay arrow)
  tc22-firmware-tool-32.svg  24-32 px: simplified and snapped to the pixel grid
  tc22-firmware-tool-16.svg  16 px: simplest, knob as a dot

This writes, next to itself:

  png/<size>.png             16-512 px, for the Linux applications menu
  tc22-firmware-tool.ico     Windows shortcut and browser tab icon
  tc22-firmware-tool.icns    Mac app (only when run on a Mac)

Only needed after changing a design; the outputs are checked in. Needs Google
Chrome or Chromium (to draw the SVGs exactly as a browser does) and Pillow:

  .venv/bin/python icons/build_icons.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
NAME = "tc22-firmware-tool"


def design(size):
    if size <= 16:
        return f"{NAME}-16.svg"
    if size <= 32:
        return f"{NAME}-32.svg"
    return f"{NAME}.svg"


# (size, mac): mac icons sit inside Apple's 824/1024 grid, leaving room around
# the tile the way other Mac apps do; 64 px and below fill the square so the
# hand-tuned small designs keep their pixel alignment.
LINUX_SIZES = [16, 24, 32, 48, 64, 128, 256, 512]
ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]
ICNS = {  # iconset file -> (pixels, padded)
    "icon_16x16.png": (16, False),
    "icon_16x16@2x.png": (32, False),
    "icon_32x32.png": (32, False),
    "icon_32x32@2x.png": (64, False),
    "icon_128x128.png": (128, True),
    "icon_128x128@2x.png": (256, True),
    "icon_256x256.png": (256, True),
    "icon_256x256@2x.png": (512, True),
    "icon_512x512.png": (512, True),
    "icon_512x512@2x.png": (1024, True),
}


def find_chrome():
    candidates = [
        os.environ.get("CHROME"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
    ]
    for path in candidates:
        if path and Path(path).exists():
            return path
    sys.exit("Chrome or Chromium is needed; set CHROME to its path.")


def render(jobs, workdir):
    """Draw every (size, padded) job on one transparent page and cut them out."""
    x, cells, items = 0, {}, []
    for size, padded in jobs:
        inner = round(size * 824 / 1024) if padded else size
        offset = (size - inner) // 2
        svg = (HERE / design(inner)).read_text()
        # Mac icons carry the soft shadow under the tile that Apple's template uses.
        shadow = (f"filter:drop-shadow(0 {size * 0.012:.2f}px {size * 0.012:.2f}px rgba(0,0,0,.3));"
                  if padded else "")
        items.append(
            f'<div style="position:absolute;left:{x}px;top:0;width:{size}px;height:{size}px">'
            f'<img src="data:image/svg+xml;base64,{_b64(svg)}" width="{inner}" height="{inner}" '
            f'style="position:absolute;left:{offset}px;top:{offset}px;{shadow}"></div>'
        )
        cells[(size, padded)] = x
        x += size + 8
    page = workdir / "icons.html"
    page.write_text(
        '<!doctype html><html><body style="margin:0;background:transparent">'
        + "".join(items) + "</body></html>"
    )
    shot = workdir / "icons.png"
    height = max(size for size, _ in jobs)
    subprocess.run(
        [find_chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
         "--force-device-scale-factor=1", "--default-background-color=00000000",
         f"--window-size={x},{height}", f"--screenshot={shot}", page.as_uri()],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    sheet = Image.open(shot).convert("RGBA")
    return {job: sheet.crop((left, 0, left + job[0], job[0])) for job, left in cells.items()}


def _b64(text):
    import base64

    return base64.b64encode(text.encode()).decode()


def main():
    jobs = sorted({(s, False) for s in LINUX_SIZES + ICO_SIZES} | set(ICNS.values()))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        images = render(jobs, tmp)

        png_dir = HERE / "png"
        png_dir.mkdir(exist_ok=True)
        for size in LINUX_SIZES:
            images[(size, False)].save(png_dir / f"{size}.png", optimize=True)

        ico = [images[(size, False)] for size in ICO_SIZES]
        ico[-1].save(HERE / f"{NAME}.ico", sizes=[(s, s) for s in ICO_SIZES],
                     append_images=ico[:-1])

        if shutil.which("iconutil"):
            iconset = tmp / f"{NAME}.iconset"
            iconset.mkdir()
            for filename, job in ICNS.items():
                images[job].save(iconset / filename)
            subprocess.run(["iconutil", "-c", "icns", "-o", str(HERE / f"{NAME}.icns"),
                            str(iconset)], check=True)
        else:
            print("iconutil not found (not a Mac): left the .icns as it was.")
    print("Icons written to", HERE)


if __name__ == "__main__":
    main()
