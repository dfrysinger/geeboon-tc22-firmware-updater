#!/usr/bin/env python3
"""Probe or update the attached Geeboon TC22 from macOS."""

import argparse
import hashlib
import os
import plistlib
import re
import stat
import subprocess
from pathlib import Path

from geeboon_layout import BOOT, BIN_METADATA, CLEAN_FAT, GBN_METADATA
from geeboon_replay_image import (
    FIRMWARE_SIZE, IMAGE_SIZE, REFERENCE_SHA256, SECTOR, SEQUENCE,
    plan_from_metadata, read_regular,
)
from geeboon_theme import HEADER_SIZE, parse_base

STOCK_128_SHA256 = "d32587afc1933f8d40611ce8b76ea0dbeda20cd246104a4bfae17553427e6b15"
DISKUTIL = "/usr/sbin/diskutil"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def command(*args):
    result = subprocess.run(args, capture_output=True, timeout=20)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip() or f"{args[0]} failed")
    return result.stdout


def plist(*args):
    return plistlib.loads(command(*args))


def media_entries(node, station=False):
    if node.get("IOObjectClass") == "IOUSBHostDevice":
        station = (
            node.get("idVendor"), node.get("idProduct"), node.get("USB Serial Number")
        ) == (0x0484, 0x5722, "GEEBOON")
    if station and node.get("IOObjectClass") == "IOMedia" and node.get("BSD Name"):
        yield node["BSD Name"], node.get("IORegistryEntryID")
    for child in node.get("IORegistryEntryChildren", []):
        yield from media_entries(child, station)


def identify():
    roots = plist("/usr/sbin/ioreg", "-a", "-p", "IOService", "-r", "-c", "IOUSBHostDevice", "-l")
    matches = [entry for root in roots for entry in media_entries(root)]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one Geeboon USB disk; found {len(matches)}")
    disk, registry_id = matches[0]
    if not registry_id or not re.fullmatch(r"disk[0-9]+", disk):
        raise ValueError("could not identify the Geeboon whole-disk media instance")
    info = plist(DISKUTIL, "info", "-plist", disk)
    expected = {
        "DeviceIdentifier": disk, "BusProtocol": "USB", "MediaName": "Upgrade Tool",
        "Size": IMAGE_SIZE, "DeviceBlockSize": SECTOR, "OSInternalMedia": False,
        "WholeDisk": True, "RemovableMedia": True, "WritableMedia": True,
        "VirtualOrPhysical": "Physical",
    }
    for field, value in expected.items():
        if info.get(field) != value:
            raise ValueError(f"Geeboon disk check failed: {field}")
    return (disk, registry_id), info


def check_mounted(info):
    if (info.get("VolumeName"), info.get("MountPoint")) != (
        "GEEBOON-MSD", "/Volumes/GEEBOON-MSD"
    ):
        raise ValueError("expected the mounted GEEBOON-MSD volume")


def open_media(disk, flags):
    path = f"/dev/r{disk}"
    fd = os.open(path, flags | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if not stat.S_ISCHR(info.st_mode) or info.st_rdev != os.stat(path).st_rdev:
            raise ValueError("raw device identity changed")
    except BaseException:
        os.close(fd)
        raise
    return fd


def snapshot(fd):
    data = os.pread(fd, IMAGE_SIZE, 0)
    if len(data) != IMAGE_SIZE:
        raise ValueError("short read from Geeboon USB media")
    return data


def theme_plan(package):
    if len(package) != FIRMWARE_SIZE + HEADER_SIZE:
        raise ValueError("theme size differs from the verified 1.31 package size")
    data_writes = SEQUENCE[4:10] + ((244, 20480),)
    padded = package.ljust(sum(length for _, length in data_writes), b"\0")
    data = [
        (lba, padded[(lba - 52) * SECTOR:(lba - 52) * SECTOR + length])
        for lba, length in data_writes
    ]
    return GBN_METADATA[:4] + data + GBN_METADATA[-2:]


def prepare(image, package=None, theme=False, *, alternate_layout=False):
    if image[2 * SECTOR:3 * SECTOR] != CLEAN_FAT:
        raise ValueError("live Geeboon FAT is not a supported clean snapshot")
    firmware = bytes(FIRMWARE_SIZE) if theme or package is None else package
    plan = list(plan_from_metadata(
        BOOT, BIN_METADATA, image, firmware, prefer_windows=not alternate_layout
    ))
    expected_start = 40 if alternate_layout else SEQUENCE[4][0]
    if plan[4][0] != expected_start:
        raise ValueError(f"live media does not support the requested sector-{expected_start} allocation")
    if theme:
        plan = theme_plan(package)
    for lba, data in plan:
        if not data or len(data) % SECTOR or lba * SECTOR + len(data) > IMAGE_SIZE:
            raise ValueError("unaligned or out-of-range write")
    return plan


def flash(identity, baseline, plan):
    disk, _ = identity
    command(DISKUTIL, "unmount", disk)
    current, info = identify()
    if current != identity or info.get("MountPoint"):
        raise ValueError("Geeboon identity or mount state changed before opening")
    fd = open_media(disk, os.O_RDWR | os.O_EXCL)
    try:
        if snapshot(fd) != baseline:
            raise ValueError("Geeboon disk contents changed after unmount; nothing written")
        current, info = identify()
        if current != identity or info.get("MountPoint"):
            raise ValueError("Geeboon identity or mount state changed before writing")
        for index, (lba, data) in enumerate(plan, 1):
            print(f"Write {index}/{len(plan)}: sector {lba}, {len(data)} bytes", flush=True)
            try:
                written = os.pwrite(fd, data, lba * SECTOR)
            except OSError as error:
                raise ValueError(f"write {index} failed: {error}; check the station display") from error
            if written != len(data):
                raise ValueError(f"short write {index}; check the station display")
    finally:
        os.close(fd)
    print("All writes returned successfully. Check the station for UPDATA SUCCESS!")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--read-media", action="store_true", help="read and validate disk without writing")
    parser.add_argument("--write", action="store_true", help="send the validated package to the station")
    parser.add_argument("--installed-version", help="station's About → AppVER; required when selecting a package")
    parser.add_argument("--allow-downgrade", action="store_true", help="allow verified stock 1.28 from AppVER 1.31")
    parser.add_argument("package", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        if args.write and args.package is None:
            raise ValueError("--write requires a package")
        package = None
        theme = False
        alternate_layout = False
        if args.package is not None:
            if args.installed_version not in ("1.28", "1.31"):
                raise ValueError("supply the station's AppVER (1.28 or 1.31) with --installed-version")
            package = read_regular(args.package)
            suffix = args.package.suffix.lower()
            theme = suffix == ".gbn"
            if theme:
                _, version = parse_base(package, suffix)
                if version != "1.31" or args.installed_version != version:
                    raise ValueError("live themes require a validated 1.31 GBN and --installed-version 1.31")
            elif suffix != ".bin":
                raise ValueError("package must be a verified .bin or .gbn")
            elif digest(package) == STOCK_128_SHA256:
                if not args.allow_downgrade or args.installed_version != "1.31":
                    raise ValueError("stock 1.28 requires --allow-downgrade --installed-version 1.31")
            elif digest(package) != REFERENCE_SHA256:
                raise ValueError("live firmware accepts only verified stock 1.31 and 1.28 BINs")
            else:
                alternate_layout = args.installed_version == "1.28"
        identity, info = identify()
        check_mounted(info)
        print(f"Verified GEEBOON-MSD on /dev/{identity[0]} (USB 0484:5722, 512 KiB)", flush=True)
        if not (args.read_media or args.write):
            return
        fd = open_media(identity[0], os.O_RDONLY)
        try:
            baseline = snapshot(fd)
        finally:
            os.close(fd)
        plan = prepare(
            baseline, package, theme, alternate_layout=alternate_layout
        )
        print(f"Validated {len(plan)} ordered writes against the live media snapshot", flush=True)
        if args.write:
            print(f"Package SHA-256: {digest(package)}", flush=True)
            flash(identity, baseline, plan)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
