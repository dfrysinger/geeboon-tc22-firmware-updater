# Geeboon TC22 Firmware Updater and Theme Customizer

Build custom Geeboon `.gbn` themes and update a TC22 directly from macOS. Themes can change the 320 × 240 background and the work, sleep, shutdown, information, and warning text colors.

| Tool | macOS | Windows | Linux |
| --- | --- | --- | --- |
| `geeboon_theme.py`: build and inspect themes | Tested | Portable Python; not validated here | Portable Python; not validated here |
| `geeboon_flash.py`: live firmware and theme transfer | Tested on a TC22 | macOS-specific; use File Explorer instead | macOS-specific; no tested live transfer |
| `geeboon_replay_image.py`: offline capture replay | Tested | Portable Python; not validated here | Portable Python; not validated here |

The Windows File Explorer transfer was also verified on the same station, using a stock `.bin` and a custom `.gbn`. The TC22/HC24 firmware family is recognized by the theme tool, but hardware testing was on a **TC22 only**.

## Requirements

- Python 3.10 or newer. Pillow is needed only when replacing or extracting a background image.
- For direct macOS updates: administrator authorization and a data-capable USB cable. A **USB-A–to–USB-C** cable worked on our station when USB-C–to–USB-C cables did not.
- Stock firmware from the [Geeboon TC22 download page](https://geeboon.com/en/sys-pd/63.html). Extract the `.bin` from its archive. The verified 1.28 and 1.31 files are also listed in the [community firmware archive](https://github.com/pwunkz14/Geeboon-HC24-TC22-TA305-HA310-firmware).

The repository does not include vendor firmware, generated firmware packages, or USB captures. The live updater has the small filesystem metadata template it needs built in.

Download the repository ZIP from GitHub or clone it:

```sh
git clone https://github.com/dfrysinger/geeboon-tc22-firmware-updater.git
cd geeboon-tc22-firmware-updater
```

| Verified firmware | Bytes | SHA-256 of extracted `.bin` |
| --- | ---: | --- |
| TC22/HC24 1.31 | 411,392 | `e60e63c8ac591063883c2eb3dd6ec8de7eee5936072f7dcebc7914a31b1bf18f` |
| TC22/HC24 1.28 | 369,152 | `d32587afc1933f8d40611ce8b76ea0dbeda20cd246104a4bfae17553427e6b15` |

Check the download contents rather than relying on the page label: the Geeboon link labeled 1.32 served a 1.31 archive when tested. A TA305/HA310 image is for a different model.

## Build a theme

Run these commands from the repository directory. For an image replacement on macOS or Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install Pillow
.venv/bin/python geeboon_theme.py build \
  HC24_TC22_1.31RELEASE_MAINLANG.bin my-theme.gbn \
  --image background.png --work 00FFFF --sleep 80FF00 \
  --shutdown 00FF80 --info C8A2C8 --warning FF8000
.venv/bin/python geeboon_theme.py inspect my-theme.gbn --extract preview.png
```

On Windows, create the environment with `py -3 -m venv .venv` and use `.\.venv\Scripts\python.exe` in place of `.venv/bin/python`. The image must already be 320 × 240. Color options accept six-digit RGB hex; the station displays the closest RGB565 values. Omitted options preserve the source values. Colors-only editing and inspection without `--extract` can run without Pillow. An existing recognized `.gbn` can also be used as a theme base.

**A `.gbn` contains the entire base firmware.** Use a theme built from the station's installed AppVER. The macOS live theme path verifies an embedded **1.31** base and requires you to supply the observed AppVER. The tool cannot read AppVER from USB.

## Flash from macOS

1. Check your model and current **About → AppVER**. Connect the front USB-C port to the Mac, and wait for `USB ON` on the station and `GEEBOON-MSD` on the Mac. Only connect one Geeboon update device.
2. Run the non-writing probe. The second command additionally reads the disk and checks its clean layout; it does not unmount or write.

   ```sh
   python3 geeboon_flash.py
   sudo python3 geeboon_flash.py --read-media
   ```

3. Use **one** of the following commands. If Python is not on `sudo`'s path, replace `python3` with the absolute path printed by `command -v python3`.

   ```sh
   # Upgrade from 1.28 to verified stock 1.31
   sudo python3 geeboon_flash.py --write --installed-version 1.28 \
     HC24_TC22_1.31RELEASE_MAINLANG.bin

   # Reinstall verified stock 1.31 when already running 1.31
   sudo python3 geeboon_flash.py --write --installed-version 1.31 \
     HC24_TC22_1.31RELEASE_MAINLANG.bin

   # Apply a 1.31-based theme when the station reports AppVER 1.31
   sudo python3 geeboon_flash.py --write --installed-version 1.31 my-theme.gbn

   # Explicitly downgrade from 1.31 to the verified stock 1.28 file
   sudo python3 geeboon_flash.py --write --allow-downgrade \
     --installed-version 1.31 "TC24_TC22_1.28 20260509.bin"
   ```

4. Wait for the station itself to display **`UPDATA SUCCESS!`** and ask you to unplug USB. After reboot, check **About → AppVER**. For a theme, also check the background and at least one changed color. A successful Mac return code or a USB detach alone does not verify that the station installed the package.

For the tested 1.28-to-1.31 upgrade, the updater automatically starts data at sector 40. The other tested paths start at sector 52.

## Transfer from Windows

Connect the station and wait for `GEEBOON-MSD` in File Explorer. Copy the extracted verified `.bin` **or** the matching `.gbn` to its root, one package at a time. Follow the same station-display and post-reboot checks above. The Mac live script is not required on Windows. Linux Live USB transfer is unverified; creating and inspecting packages is independent of the transfer method.

## Troubleshooting and limits

- **No `USB ON` or disk:** Try the station's front port and a known data-capable USB-A–to–USB-C cable. If update mode doesn't start, try with the station's mains switch off.
- **The Mac identifies the disk but refuses to write:** Read the error. The tool rejects unexpected devices, media geometry, dirty filesystem metadata, and unknown firmware hashes. Reconnect into a clean update session before a new attempt. Don't format the drive.
- **A write fails or stops partway:** Check the station display. Leave it connected if it is showing progress. There is no automatic retry. If normal boot and USB update mode are available, the known Windows stock transfer is an alternative. There is no tested recovery procedure here for a damaged bootloader.
- **An ordinary Mac copy finishes but nothing happens:** This occurred in testing. The raw updater sends metadata and data in the order observed in successful Windows transfers. Do not copy or raw-write an `.img` to the station.

The USB media reports **256 × 2,048-byte sectors = 512 KiB** on both Windows and macOS, despite a boot sector declaring a 4 MiB FAT span. The sector-52 layout leaves **417,792 bytes** for a contiguous package; the sector-40 layout leaves **442,368 bytes**. The latter limit was verified on a disposable image, while the largest stock file tested on hardware was **411,392 bytes**. The live writer has a firmware allowlist; fitting the media does not establish hardware compatibility.

## Offline replay (development)

`geeboon_replay_image.py` is a separate tool for inspecting transfer layouts on disposable images. It starts from a synthetic clean 512 KiB image unless you supply a local readback with `--base-image`. It writes a new local `.img` and never opens a raw device. Its generated theme layout is an offline experiment; the live updater uses metadata from a successful Windows GBN transfer.

```sh
python3 geeboon_replay_image.py HC24_TC22_1.31RELEASE_MAINLANG.bin stock-replay.img
python3 geeboon_replay_image.py my-theme.gbn theme-replay.img --installed-version 1.31
```

Run `python3 -m unittest -v` for the offline tests. They require no firmware downloads, connected station, Pillow, or administrator authorization.
