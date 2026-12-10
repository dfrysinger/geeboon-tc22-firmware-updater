#!/usr/bin/env python3
"""Replay the known TC22 Windows write sequence into a disposable image."""

import argparse
import hashlib
import os
import stat
import struct
import tempfile
from pathlib import Path

SECTOR = 2048
IMAGE_SIZE = 512 * 1024
FIRMWARE_SIZE = 411392
DATA_LBA = 52
FIRST_DATA_LBA = 36
CLUSTER_SECTORS = 4
FIRST_CLUSTER = 6
CHUNK_SIZE = 65536
CLUSTER_SIZE = CLUSTER_SECTORS * SECTOR
CLUSTER_LIMIT = 2 + (IMAGE_SIZE // SECTOR - FIRST_DATA_LBA) // CLUSTER_SECTORS
SHORT_NAME = b"HC24_T~1BIN"
THEME_NAME = b"THEME   GBN"
REFERENCE_SHA256 = "e60e63c8ac591063883c2eb3dd6ec8de7eee5936072f7dcebc7914a31b1bf18f"
SEQUENCE = (
    (28, 4096), (28, 4096), (2, 2048), (15, 2048),
    (52, 65536), (84, 65536), (116, 65536), (148, 65536),
    (180, 65536), (212, 65536), (244, 18432),
    (28, 4096), (28, 4096),
)


def read_regular(path):
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError(f"expected a regular file: {path}")
    return path.read_bytes()


def delete_entry(data, offset):
    data[offset] = 0xE5
    offset -= 32
    while offset >= 0 and data[offset + 11] == 0x0F:
        data[offset] = 0xE5
        offset -= 32


def resize_directory(data, new_size, first_cluster, theme, keep_system_entry):
    updated = bytearray(data)
    offset = next(
        index for index in range(0, len(data), 32)
        if data[index:index + 11] == SHORT_NAME
    )
    if not keep_system_entry:
        system = next(
            index for index in range(0, len(data), 32)
            if data[index:index + 11] == b"SYSTEM~1   "
        )
        delete_entry(updated, system)
    if theme:
        delete_entry(updated, offset)
        updated[offset:offset + 11] = THEME_NAME
    old_size, = struct.unpack_from("<I", data, offset + 28)
    if old_size not in (0, FIRMWARE_SIZE):
        raise ValueError("unexpected captured directory entry size")
    if old_size:  # Preserve Windows' first, empty directory entry.
        struct.pack_into("<HI", updated, offset + 26, first_cluster, new_size)
    return updated


def set_fat12_entry(fat, cluster, value):
    offset = cluster * 3 // 2
    shift = 4 if cluster % 2 else 0
    pair, = struct.unpack_from("<H", fat, offset)
    pair = (pair & ~(0xFFF << shift)) | (value << shift)
    struct.pack_into("<H", fat, offset, pair)


def fat12_entry(fat, cluster):
    offset = cluster * 3 // 2
    pair, = struct.unpack_from("<H", fat, offset)
    return (pair >> (4 if cluster % 2 else 0)) & 0xFFF


def allocate(fat, count, prefer_windows):
    candidates = range(2, CLUSTER_LIMIT)
    if prefer_windows:
        candidates = (FIRST_CLUSTER, *candidates)
    for first in candidates:
        end = first + count
        if end <= CLUSTER_LIMIT and all(
            fat12_entry(fat, cluster) == 0 for cluster in range(first, end)
        ):
            return first
    raise ValueError("package does not fit a contiguous free run in the station image")


def resize_fat(data, first, count, captured_template):
    updated = bytearray(data)
    if captured_template:
        for cluster in range(FIRST_CLUSTER, CLUSTER_LIMIT):
            set_fat12_entry(updated, cluster, 0)
    last = first + count - 1
    for cluster in range(first, last + 1):
        set_fat12_entry(updated, cluster, 0xFFF if cluster == last else cluster + 1)
    return updated


def plan_from_metadata(boot, metadata, image, replacement, *, theme=False, prefer_windows=True):
    if not replacement:
        raise ValueError("replacement is empty")
    if len(image) != IMAGE_SIZE or image[:SECTOR] != boot:
        raise ValueError("use the 512 KiB station readback image")
    fat = image[2 * SECTOR:3 * SECTOR]
    mirror = image[15 * SECTOR:16 * SECTOR]
    # The station's clean readback exposes an all-zero mirror sector.
    if any(mirror) and mirror != fat:
        raise ValueError("base image FAT copies disagree")
    root = image[28 * SECTOR:36 * SECTOR]
    if (root[:11], root[32:43], root[64]) != (b"READY   TXT", b"GEEBOON-MSD", 0):
        raise ValueError("expected the station's clean READY.TXT directory")
    for lba, observed in metadata:
        if lba == 28 and (observed[:12], observed[26:44], observed[58:64]) != (
            root[:12], root[26:44], root[58:64]
        ):
            raise ValueError("base directory metadata differs from the Windows capture")
    count = (len(replacement) + CLUSTER_SIZE - 1) // CLUSTER_SIZE
    first = allocate(fat, count, prefer_windows)
    keep_system = first == FIRST_CLUSTER and all(
        fat12_entry(fat, cluster) == 0 for cluster in range(3, CLUSTER_LIMIT)
    )
    if keep_system and any(
        fat12_entry(fat, cluster) != fat12_entry(observed, cluster)
        for _, observed in metadata[2:4]
        for cluster in range(3)
    ):
        raise ValueError("base FAT metadata differs from the Windows capture")
    data_lba = FIRST_DATA_LBA + (first - 2) * CLUSTER_SECTORS

    for lba, observed in metadata[:4]:
        if lba == 28:
            updated = resize_directory(observed, len(replacement), first, theme, keep_system)
        else:
            updated = resize_fat(observed if keep_system else fat, first, count, keep_system)
        yield lba, updated

    padded_size = (len(replacement) + SECTOR - 1) // SECTOR * SECTOR
    padded = replacement.ljust(padded_size, b"\0")
    for offset in range(0, padded_size, CHUNK_SIZE):
        yield data_lba + offset // SECTOR, padded[offset:offset + CHUNK_SIZE]

    for lba, observed in metadata[-2:]:
        yield lba, resize_directory(observed, len(replacement), first, theme, keep_system)


def write_image(path, image, writes):
    with tempfile.TemporaryDirectory(dir=path.parent, prefix=".geeboon-") as directory:
        temporary = Path(directory) / "replay.img"
        with temporary.open("xb", buffering=0) as output:
            if output.write(image) != len(image):
                raise OSError("short base image write")
            for index, (lba, data) in enumerate(writes, 1):
                output.seek(lba * SECTOR)
                if output.write(data) != len(data):
                    raise OSError(f"short image write at LBA {lba}")
                print(f"{index:2}: LBA {lba:3}, {len(data):5} bytes")
            os.fsync(output.fileno())
        os.link(temporary, path)


def main():
    from geeboon_layout import BOOT, BIN_METADATA, clean_image

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path, help="stock .bin or custom .gbn")
    parser.add_argument("output_image", type=Path)
    parser.add_argument("--base-image", type=Path, help="clean readback; defaults to a synthetic image")
    parser.add_argument(
        "--installed-version",
        metavar="APPVER",
        help="station's About → AppVER; required for a .gbn theme",
    )
    args = parser.parse_args()
    try:
        suffix = args.package.suffix.lower()
        if suffix not in (".bin", ".gbn"):
            raise ValueError("replacement must be a .bin or .gbn file")
        package = read_regular(args.package)
        if suffix == ".gbn":
            from geeboon_theme import parse_base

            if args.installed_version is None:
                raise ValueError("for a .gbn theme, supply the station's AppVER with --installed-version")
            _, base_version = parse_base(package, suffix)
            if base_version != args.installed_version:
                raise ValueError(
                    f"theme embeds firmware {base_version}, but station reports "
                    f"{args.installed_version}; rebuild the theme for that version"
                )
        image = read_regular(args.base_image) if args.base_image else clean_image()
        writes = list(plan_from_metadata(
            BOOT, BIN_METADATA, image, package, theme=suffix == ".gbn",
        ))
        if args.output_image.suffix != ".img":
            raise ValueError("output must be a new .img file")
        write_image(args.output_image, image, writes)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
