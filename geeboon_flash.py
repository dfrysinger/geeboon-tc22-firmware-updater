#!/usr/bin/env python3
"""Probe or update the attached Geeboon TC22 from macOS, Linux, or Windows."""

import argparse
import hashlib
import os
import plistlib
import re
import stat
import struct
import subprocess
import sys
from pathlib import Path

from geeboon_layout import BOOT, BIN_METADATA, CLEAN_FAT, GBN_METADATA
from geeboon_replay_image import (
    CHUNK_SIZE, FIRMWARE_SIZE, IMAGE_SIZE, REFERENCE_SHA256, SECTOR, SEQUENCE,
    plan_from_metadata, read_regular, set_fat12_entry,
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


# ---- Linux ----
# The station is found by its USB identity in sysfs and written through the
# block device with O_DIRECT, so each write reaches the station as exactly the
# sectors and order planned (the page cache would merge, split and reorder them).

SYSFS = Path("/sys")
DEV = Path("/dev")


def read_attribute(path):
    return path.read_text().strip()


def linux_candidates(sys_root=SYSFS):
    block = sys_root / "block"
    for entry in sorted(block.iterdir()) if block.is_dir() else ():
        try:
            device = (entry / "device").resolve(strict=True)
        except OSError:
            continue
        usb = next((p for p in (device, *device.parents) if (p / "idVendor").is_file()), None)
        if usb is None:
            continue
        serial = read_attribute(usb / "serial") if (usb / "serial").is_file() else None
        if (read_attribute(usb / "idVendor"), read_attribute(usb / "idProduct"), serial) == ("0484", "5722", "GEEBOON"):
            yield entry, usb


def linux_identify(sys_root=SYSFS, dev_root=DEV, stat_device=os.stat):
    matches = list(linux_candidates(sys_root))
    if len(matches) != 1:
        raise ValueError(f"expected exactly one Geeboon USB disk; found {len(matches)}")
    entry, usb = matches[0]
    name = entry.name
    if not re.fullmatch(r"sd[a-z]+", name):
        raise ValueError("could not identify the Geeboon whole-disk device")
    expected = {
        "size": str(IMAGE_SIZE // 512), "queue/logical_block_size": str(SECTOR),
        "removable": "1", "ro": "0",
    }
    for field, value in expected.items():
        if read_attribute(entry / field) != value:
            raise ValueError(f"Geeboon disk check failed: {field}")
    if any((child / "partition").is_file() for child in entry.iterdir()):
        raise ValueError("Geeboon disk check failed: partitions")
    major, minor = (int(part) for part in read_attribute(entry / "dev").split(":"))
    path = dev_root / name
    info = stat_device(path)
    if not stat.S_ISBLK(info.st_mode) or info.st_rdev != os.makedev(major, minor):
        raise ValueError("Geeboon disk check failed: device node")
    identity = (name, str(usb), info.st_rdev, read_attribute(usb / "busnum"), read_attribute(usb / "devnum"))
    return identity, {"device": str(path)}


def linux_mounts(rdev, mountinfo=Path("/proc/self/mountinfo")):
    """Mount points of the block device rdev, read from mountinfo."""
    found = []
    for line in mountinfo.read_text().splitlines():
        fields = line.split()
        if f"{os.major(rdev)}:{os.minor(rdev)}" == fields[2]:
            found.append(re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), fields[4]))
    return found


def linux_open(identity, flags):
    name, _, rdev, _, _ = identity
    fd = os.open(DEV / name, flags | os.O_DIRECT | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        if not stat.S_ISBLK(info.st_mode) or info.st_rdev != rdev:
            raise ValueError("block device identity changed")
    except BaseException:
        os.close(fd)
        raise
    return fd


def direct_read(fd):
    import mmap

    buffer = mmap.mmap(-1, IMAGE_SIZE)  # page-aligned, as O_DIRECT requires
    try:
        if os.preadv(fd, [buffer], 0) != IMAGE_SIZE:
            raise ValueError("short read from Geeboon USB media")
        return bytes(buffer)
    finally:
        buffer.close()


def linux_unmount(identity):
    for point in linux_mounts(identity[2]):
        print(f"Unmounting {point}", flush=True)
        command("umount", point)
    current, _ = linux_identify()
    if current != identity or linux_mounts(identity[2]):
        raise ValueError("Geeboon identity or mount state changed while unmounting")


def linux_flash(identity, build_plan, write):
    """Unmount, take the baseline, plan, and (if write) send the plan.

    Linux marks a mounted FAT volume dirty in its boot sector, so the baseline
    is read only after unmounting. O_EXCL keeps it from being mounted again
    while the device is open.
    """
    import mmap

    linux_unmount(identity)
    fd = linux_open(identity, (os.O_RDWR | os.O_EXCL | os.O_DSYNC) if write else os.O_RDONLY)
    try:
        plan = build_plan(direct_read(fd))
        if not write:
            return
        current, _ = linux_identify()
        if current != identity:
            raise ValueError("Geeboon identity changed before writing")
        buffer = mmap.mmap(-1, max(len(data) for _, data in plan))
        try:
            for index, (lba, data) in enumerate(plan, 1):
                print(f"Write {index}/{len(plan)}: sector {lba}, {len(data)} bytes", flush=True)
                buffer[:len(data)] = data
                try:
                    written = os.pwrite(fd, memoryview(buffer)[:len(data)], lba * SECTOR)
                except OSError as error:
                    raise ValueError(f"write {index} failed: {error}; check the station display") from error
                if written != len(data):
                    raise ValueError(f"short write {index}; check the station display")
            os.fsync(fd)
        finally:
            buffer.close()
    finally:
        os.close(fd)
    print("All writes returned successfully. Check the station for UPDATA SUCCESS!")


# ---- Windows ----
# Geeboon's own procedure on Windows is a plain copy onto the GEEBOON-MSD drive,
# and the macOS/Linux write order is a replay of exactly that transfer. So on
# Windows the package is copied with CopyFileW, as File Explorer does.

def windows_drive():
    import ctypes

    kernel32 = ctypes.windll.kernel32
    kernel32.SetErrorMode(1)  # SEM_FAILCRITICALERRORS: no dialogs for empty card readers
    mask = kernel32.GetLogicalDrives()
    found = []
    for index in range(26):
        if not mask >> index & 1:
            continue
        root = f"{chr(65 + index)}:\\"
        if kernel32.GetDriveTypeW(root) != 2:  # DRIVE_REMOVABLE
            continue
        label = ctypes.create_unicode_buffer(261)
        filesystem = ctypes.create_unicode_buffer(261)
        if not kernel32.GetVolumeInformationW(root, label, 261, None, None, None, filesystem, 261):
            continue
        if label.value.upper() != "GEEBOON-MSD":
            continue
        total = ctypes.c_ulonglong()
        if not kernel32.GetDiskFreeSpaceExW(root, None, ctypes.byref(total), None):
            continue
        found.append((root, filesystem.value, total.value))
    if len(found) != 1:
        raise ValueError(f"expected exactly one Geeboon USB disk; found {len(found)}")
    root, filesystem, total = found[0]
    if not filesystem.upper().startswith("FAT") or not 0 < total <= IMAGE_SIZE:
        raise ValueError("Geeboon disk check failed: filesystem or size")
    return root


def windows_check_clean(root):
    names = {name.upper() for name in os.listdir(root)} - {"SYSTEM VOLUME INFORMATION"}
    if names != {"READY.TXT"}:
        raise ValueError("the station's drive is not in a fresh update session; "
                         "unplug it, reconnect, wait for USB ON, and try again")


def windows_copy(root, source):
    import ctypes

    windows_check_clean(root)
    target = os.path.join(root, source.name)
    print(f"Copying {source.name} to {root}", flush=True)
    if not ctypes.windll.kernel32.CopyFileW(str(source), target, True):
        raise ValueError(f"copy failed: {ctypes.WinError()}; check the station display")
    print("Copy finished. Check the station for UPDATA SUCCESS!")


def station_check():
    """Raise ValueError unless exactly one station in update mode is attached. Never writes."""
    if sys.platform == "win32":
        windows_check_clean(windows_drive())
    elif sys.platform.startswith("linux"):
        linux_identify()
    else:
        _, info = identify()
        check_mounted(info)


THEME_ENTRY = b"BLACK-~1GBN"  # directory entry name in the captured Windows theme transfer
THEME_LBA = 52
THEME_CLUSTER = 6
THEME_CLUSTER_LIMIT = 57  # first cluster past the end of the 512 KiB media


def theme_plan(package):
    """The captured, hardware-tested Windows theme transfer, sized for this package.

    Only the directory entry's file size and the end of the FAT chain depend on
    the package size; every other metadata byte is replayed as captured. For a
    1.31-sized theme this reproduces the capture byte for byte.
    """
    clusters = -(-len(package) // (4 * SECTOR))
    if not package or THEME_CLUSTER + clusters > THEME_CLUSTER_LIMIT:
        raise ValueError(f"theme is {len(package):,} bytes; the station accepts at most "
                         f"{(THEME_CLUSTER_LIMIT - THEME_CLUSTER) * 4 * SECTOR:,}")
    last = THEME_CLUSTER + clusters - 1

    def sized(lba, data):
        data = bytearray(data)
        if lba == 28:
            offset = next(i for i in range(0, len(data), 32) if data[i:i + 11] == THEME_ENTRY)
            if struct.unpack_from("<I", data, offset + 28)[0]:  # Windows' first write leaves size 0
                struct.pack_into("<I", data, offset + 28, len(package))
        else:
            for cluster in range(THEME_CLUSTER, THEME_CLUSTER_LIMIT):
                value = 0 if cluster > last else 0xFFF if cluster == last else cluster + 1
                set_fat12_entry(data, cluster, value)
        return lba, bytes(data)

    padded = package.ljust(-(-len(package) // SECTOR) * SECTOR, b"\0")
    data = [(THEME_LBA + offset // SECTOR, padded[offset:offset + CHUNK_SIZE])
            for offset in range(0, len(padded), CHUNK_SIZE)]
    return ([sized(lba, d) for lba, d in GBN_METADATA[:4]] + data
            + [sized(lba, d) for lba, d in GBN_METADATA[-2:]])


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


def write_plan(fd, plan):
    for index, (lba, data) in enumerate(plan, 1):
        print(f"Write {index}/{len(plan)}: sector {lba}, {len(data)} bytes", flush=True)
        try:
            written = os.pwrite(fd, data, lba * SECTOR)
        except OSError as error:
            raise ValueError(f"write {index} failed: {error}; check the station display") from error
        if written != len(data):
            raise ValueError(f"short write {index}; check the station display")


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
        write_plan(fd, plan)
    finally:
        os.close(fd)
    print("All writes returned successfully. Check the station for UPDATA SUCCESS!")


# ---- macOS without root: authopen ----
# A process started as root through the password dialog is launched afresh, so
# macOS privacy protection judges it on its own (a bare Python binary) and refuses
# the removable disk even though the app that started it has Full Disk Access.
# authopen, Apple's setuid helper, instead opens the disk after its own password
# dialog and hands the descriptor back. This process stays unprivileged and stays
# attributed to the app it runs in, so that app's Full Disk Access applies.

AUTHOPEN = "/usr/libexec/authopen"


def authopen(path, flags):
    import socket

    ours, theirs = socket.socketpair()
    try:
        process = subprocess.Popen([AUTHOPEN, "-stdoutpipe", "-o", str(flags), path],
                                   stdout=theirs, stderr=subprocess.PIPE)
        theirs.close()
        _, fds, _, _ = socket.recv_fds(ours, 64, 1)
        _, error = process.communicate(timeout=600)
    finally:
        ours.close()
    if process.returncode or not fds:
        for fd in fds:
            os.close(fd)
        reason = error.decode(errors="replace").strip()
        if not reason or "-60006" in reason or "cancel" in reason.lower():
            raise ValueError("authorization was cancelled; nothing written")
        raise ValueError(f"could not open {path}: {reason}")
    fd = fds[0]
    try:
        info = os.fstat(fd)
        if not stat.S_ISCHR(info.st_mode) or info.st_rdev != os.stat(path).st_rdev:
            raise ValueError("raw device identity changed")
    except BaseException:
        os.close(fd)
        raise
    return fd


def authopen_flash(identity, build_plan, write):
    """Unmount, open through authopen, take the baseline, plan, and (if write) send."""
    disk, _ = identity
    if write:
        command(DISKUTIL, "unmount", disk)
        current, info = identify()
        if current != identity or info.get("MountPoint"):
            raise ValueError("Geeboon identity or mount state changed before opening")
    started = False
    try:
        print("Waiting for authorization (password dialog)", flush=True)
        fd = authopen(f"/dev/r{disk}", (os.O_RDWR | os.O_EXCL) if write else os.O_RDONLY)
        try:
            plan = build_plan(snapshot(fd))
            if write:
                current, info = identify()
                if current != identity or info.get("MountPoint"):
                    raise ValueError("Geeboon identity or mount state changed before writing")
                started = True
                write_plan(fd, plan)
        finally:
            os.close(fd)
    except BaseException:
        if write and not started:
            subprocess.run([DISKUTIL, "mount", disk], capture_output=True, timeout=20)  # leave it as found
        raise
    if write:
        print("All writes returned successfully. Check the station for UPDATA SUCCESS!")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--read-media", action="store_true", help="read and validate disk without writing")
    parser.add_argument("--write", action="store_true", help="send the validated package to the station")
    parser.add_argument("--installed-version", help="station's About → AppVER; required for a stock .bin")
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
            package = read_regular(args.package)
            suffix = args.package.suffix.lower()
            theme = suffix == ".gbn"
            if theme:
                # A theme package carries a whole firmware image, which the station's
                # updater installs whatever it ran before; only the model matters.
                base, version = parse_base(package, suffix, require_known=False)
                if version is None:
                    try:
                        from geeboon_preview import verify_layout
                    except ImportError as error:
                        raise ValueError("unlisted firmware needs the preview dependencies to verify") from error
                    verify_layout(base)  # proves it is TC22/HC24 firmware; raises otherwise
                    version = "unlisted build, verified"
                print(f"Theme package embeds TC22/HC24 firmware {version}", flush=True)
            elif args.installed_version not in ("1.28", "1.31"):
                raise ValueError("supply the station's AppVER (1.28 or 1.31) with --installed-version")
            elif suffix != ".bin":
                raise ValueError("package must be a verified .bin or .gbn")
            elif digest(package) == STOCK_128_SHA256:
                if not args.allow_downgrade or args.installed_version != "1.31":
                    raise ValueError("stock 1.28 requires --allow-downgrade --installed-version 1.31")
            elif digest(package) != REFERENCE_SHA256:
                raise ValueError("live firmware accepts only verified stock 1.31 and 1.28 BINs")
            else:
                alternate_layout = args.installed_version == "1.28"
        if sys.platform == "win32":
            root = windows_drive()
            windows_check_clean(root)
            print(f"Verified GEEBOON-MSD at {root} (fresh update session)", flush=True)
            if args.write:
                print(f"Package SHA-256: {digest(package)}", flush=True)
                windows_copy(root, args.package)
            return
        if sys.platform.startswith("linux"):
            identity, _ = linux_identify()
            print(f"Verified GEEBOON-MSD on /dev/{identity[0]} (USB 0484:5722, 512 KiB)", flush=True)
            if not (args.read_media or args.write):
                return

            def build_plan(baseline):
                plan = prepare(baseline, package, theme, alternate_layout=alternate_layout)
                print(f"Validated {len(plan)} ordered writes against the live media snapshot", flush=True)
                if args.write:
                    print(f"Package SHA-256: {digest(package)}", flush=True)
                return plan

            linux_flash(identity, build_plan, args.write)
            return
        identity, info = identify()
        check_mounted(info)
        print(f"Verified GEEBOON-MSD on /dev/{identity[0]} (USB 0484:5722, 512 KiB)", flush=True)
        if not (args.read_media or args.write):
            return
        if os.geteuid() != 0:
            def build_plan(baseline):
                plan = prepare(baseline, package, theme, alternate_layout=alternate_layout)
                print(f"Validated {len(plan)} ordered writes against the live media snapshot", flush=True)
                if args.write:
                    print(f"Package SHA-256: {digest(package)}", flush=True)
                return plan

            authopen_flash(identity, build_plan, args.write)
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
