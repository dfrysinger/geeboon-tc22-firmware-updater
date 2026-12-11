"""Find the tested Geeboon TC22 on Windows, send to it, or prepare a manual File Explorer transfer."""

import base64
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys

from geeboon_replay_image import IMAGE_SIZE, SECTOR

USB_INSTANCE = r"USB\VID_0484&PID_5722\GEEBOON"
TIMEOUT = 20
STAGED_NAME = "GEEBOON.GBN"
PARTIAL_NAME = ".GEEBOON.GBN.partial"
STAGING_PREFIX = "geeboon-transfer-"
UPDATE_SUFFIXES = {".bin", ".gbn"}


class NoStation(ValueError):
    """No Geeboon update device is attached."""


@dataclass(frozen=True)
class Station:
    usb_instance: str
    disk_pnp_id: str
    disk_number: int
    drive_letter: str
    volume_path: str


POWERSHELL_COMMON = r"""
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

function Require-Geeboon([bool]$condition, [string]$message) {
    if (-not $condition) { throw $message }
}

function Get-GeeboonDiscovery {
    $usbId = 'USB\VID_0484&PID_5722\GEEBOON'
    $usbDevices = @(Get-PnpDevice -PresentOnly -InstanceId $usbId -ErrorAction SilentlyContinue)
    if ($usbDevices.Count -eq 0) {
        return [pscustomobject]@{ usb = @(); disks = @() }
    }

    $usbRecords = @()
    $relations = @()
    foreach ($device in $usbDevices) {
        $deviceRelations = @(
            (Get-PnpDeviceProperty -InstanceId $device.InstanceId `
                -KeyName 'DEVPKEY_Device_BusRelations' -ErrorAction Stop).Data
        )
        $relations += $deviceRelations
        $usbRecords += [pscustomobject]@{
            instanceId = [string]$device.InstanceId
            status = [string]$device.Status
            relations = @($deviceRelations)
        }
    }

    $diskRecords = @()
    foreach ($relation in @($relations | Select-Object -Unique)) {
        $drives = @(
            Get-CimInstance Win32_DiskDrive -ErrorAction Stop |
                Where-Object { $_.PNPDeviceID -ieq $relation }
        )
        foreach ($drive in $drives) {
            $disk = Get-Disk -Number ([int]$drive.Index) -ErrorAction Stop
            $partitions = @(Get-Partition -DiskNumber $disk.Number -ErrorAction Stop)
            $partitionRecords = @()
            $volumeRecords = @()
            foreach ($partition in $partitions) {
                $partitionRecords += [pscustomobject]@{
                    diskNumber = [int]$partition.DiskNumber
                    isBoot = [bool]$partition.IsBoot
                    isSystem = [bool]$partition.IsSystem
                    driveLetter = if ($null -eq $partition.DriveLetter) {
                        $null
                    } else {
                        [string]$partition.DriveLetter
                    }
                }
                if ($null -ne $partition.DriveLetter) {
                    $volume = Get-Volume -DriveLetter $partition.DriveLetter -ErrorAction Stop
                    $volumeRecords += [pscustomobject]@{
                        driveLetter = [string]$volume.DriveLetter
                        path = [string]$volume.Path
                        fileSystem = [string]$volume.FileSystem
                        fileSystemLabel = [string]$volume.FileSystemLabel
                        driveType = [string]$volume.DriveType
                    }
                }
            }
            $diskRecords += [pscustomobject]@{
                pnpDeviceId = [string]$drive.PNPDeviceID
                serialNumber = [string]$drive.SerialNumber
                interfaceType = [string]$drive.InterfaceType
                index = [int]$drive.Index
                size = [long]$drive.Size
                bytesPerSector = [int]$drive.BytesPerSector
                disk = [pscustomobject]@{
                    number = [int]$disk.Number
                    busType = [string]$disk.BusType
                    operationalStatus = @(
                        $disk.OperationalStatus | ForEach-Object { [string]$_ }
                    )
                    healthStatus = [string]$disk.HealthStatus
                    size = [long]$disk.Size
                    logicalSectorSize = [int]$disk.LogicalSectorSize
                    physicalSectorSize = [int]$disk.PhysicalSectorSize
                    isBoot = [bool]$disk.IsBoot
                    isSystem = [bool]$disk.IsSystem
                    isReadOnly = [bool]$disk.IsReadOnly
                    isOffline = [bool]$disk.IsOffline
                }
                partitions = @($partitionRecords)
                volumes = @($volumeRecords)
            }
        }
    }
    return [pscustomobject]@{ usb = @($usbRecords); disks = @($diskRecords) }
}

function Assert-GeeboonStation($data) {
    $usb = @($data.usb)
    Require-Geeboon ($usb.Count -eq 1) "expected exactly one Geeboon USB device; found $($usb.Count)"
    $device = $usb[0]
    Require-Geeboon ($device.instanceId -ieq 'USB\VID_0484&PID_5722\GEEBOON') 'Geeboon USB identity check failed'
    Require-Geeboon ($device.status -eq 'OK') 'Geeboon USB status check failed'
    $relations = @($device.relations)
    Require-Geeboon ($relations.Count -gt 0) 'Geeboon USB storage relation check failed'

    $related = @($data.disks | Where-Object {
        $id = [string]$_.pnpDeviceId
        @($relations | Where-Object { $_ -ieq $id }).Count -gt 0
    })
    Require-Geeboon ($related.Count -eq 1) "expected exactly one Geeboon physical disk; found $($related.Count)"
    $drive = $related[0]
    Require-Geeboon ([string]$drive.pnpDeviceId -like 'USBSTOR\*') 'Geeboon storage identity check failed'
    Require-Geeboon ([string]$drive.serialNumber.Trim() -eq 'GEEBOON') 'Geeboon disk serial check failed'
    Require-Geeboon ($drive.interfaceType -eq 'USB') 'Geeboon disk interface check failed'
    Require-Geeboon ([long]$drive.size -eq 524288) 'Geeboon physical disk size check failed'
    Require-Geeboon ([int]$drive.bytesPerSector -eq 2048) 'Geeboon physical sector check failed'

    $disk = $drive.disk
    Require-Geeboon ($null -ne $disk) 'Windows station check returned invalid disk data'
    Require-Geeboon ([int]$disk.number -eq [int]$drive.index) 'Geeboon disk number check failed'
    Require-Geeboon ($disk.busType -eq 'USB') 'Geeboon disk bus check failed'
    Require-Geeboon (@($disk.operationalStatus) -contains 'Online') 'Geeboon disk is not online'
    Require-Geeboon ($disk.healthStatus -eq 'Healthy') 'Geeboon disk health check failed'
    Require-Geeboon ([long]$disk.size -eq 524288) 'Geeboon disk size check failed'
    Require-Geeboon ([int]$disk.logicalSectorSize -eq 2048) 'Geeboon logical sector check failed'
    Require-Geeboon ([int]$disk.physicalSectorSize -eq 2048) 'Geeboon physical sector check failed'
    Require-Geeboon (-not [bool]$disk.isBoot) 'Geeboon disk is a boot disk'
    Require-Geeboon (-not [bool]$disk.isSystem) 'Geeboon disk is a system disk'
    Require-Geeboon (-not [bool]$disk.isReadOnly) 'Geeboon disk is read-only'
    Require-Geeboon (-not [bool]$disk.isOffline) 'Geeboon disk is offline'

    $partitions = @($drive.partitions)
    Require-Geeboon ($partitions.Count -eq 1) "expected exactly one Geeboon partition; found $($partitions.Count)"
    $partition = $partitions[0]
    Require-Geeboon ([int]$partition.diskNumber -eq [int]$disk.number) 'Geeboon partition disk check failed'
    Require-Geeboon (-not [bool]$partition.isBoot) 'Geeboon partition is bootable'
    Require-Geeboon (-not [bool]$partition.isSystem) 'Geeboon partition is a system partition'
    Require-Geeboon ([string]$partition.driveLetter -match '^[A-Z]$') 'Geeboon partition has no valid drive letter'

    $volumes = @($drive.volumes)
    Require-Geeboon ($volumes.Count -eq 1) "expected exactly one Geeboon volume; found $($volumes.Count)"
    $volume = $volumes[0]
    Require-Geeboon ($volume.driveLetter -eq $partition.driveLetter) 'Geeboon volume mount check failed'
    Require-Geeboon ($volume.fileSystem -eq 'FAT') 'Geeboon volume filesystem check failed'
    Require-Geeboon ($volume.fileSystemLabel -eq 'GEEBOON-MSD') 'Geeboon volume label check failed'
    Require-Geeboon ($volume.driveType -eq 'Removable') 'Geeboon volume type check failed'
    Require-Geeboon ([string]$volume.path -match '^\\\\\?\\Volume\{[0-9A-Fa-f-]{36}\}\\$') 'Geeboon volume GUID path check failed'

    return [pscustomobject]@{
        driveLetter = [string]$partition.driveLetter
        volumePath = [string]$volume.path
        diskNumber = [int]$disk.number
        diskPnpId = [string]$drive.pnpDeviceId
    }
}
"""

POWERSHELL_SCRIPT = POWERSHELL_COMMON + r"""
$data = Get-GeeboonDiscovery
$data | ConvertTo-Json -Compress -Depth 8
"""


def _records(data, name):
    records = data.get(name) if isinstance(data, dict) else None
    if not isinstance(records, list):
        raise ValueError(f"Windows station check returned invalid {name} data")
    return records


def _one(records, description):
    if len(records) != 1:
        raise ValueError(f"expected exactly one {description}; found {len(records)}")
    record = records[0]
    if not isinstance(record, dict):
        raise ValueError(f"Windows station check returned invalid {description} data")
    return record


def _same(left, right):
    return isinstance(left, str) and isinstance(right, str) and left.casefold() == right.casefold()


def _require(record, field, value, description):
    if record.get(field) != value:
        raise ValueError(f"Geeboon {description} check failed: {field}")


def parse_discovery(data):
    """Validate PowerShell's USB-to-disk-to-volume association."""
    usb_records = _records(data, "usb")
    if not usb_records:
        raise NoStation("expected exactly one Geeboon USB device; found 0")
    usb = _one(usb_records, "Geeboon USB device")
    if not _same(usb.get("instanceId"), USB_INSTANCE):
        raise ValueError("Geeboon USB identity check failed")
    if usb.get("status") != "OK":
        raise ValueError("Geeboon USB status check failed")
    relations = usb.get("relations")
    if not isinstance(relations, list) or not all(isinstance(item, str) for item in relations):
        raise ValueError("Geeboon USB storage relation check failed")

    related = [
        disk for disk in _records(data, "disks")
        if isinstance(disk, dict)
        and any(_same(disk.get("pnpDeviceId"), relation) for relation in relations)
    ]
    drive = _one(related, "Geeboon physical disk")
    pnp_id = drive.get("pnpDeviceId")
    if not isinstance(pnp_id, str) or not pnp_id.upper().startswith("USBSTOR\\"):
        raise ValueError("Geeboon storage identity check failed")
    if str(drive.get("serialNumber", "")).strip() != "GEEBOON":
        raise ValueError("Geeboon disk serial check failed")
    if drive.get("interfaceType") != "USB":
        raise ValueError("Geeboon disk interface check failed")
    _require(drive, "size", IMAGE_SIZE, "physical disk")
    _require(drive, "bytesPerSector", SECTOR, "physical disk")

    disk = drive.get("disk")
    if not isinstance(disk, dict):
        raise ValueError("Windows station check returned invalid disk data")
    _require(disk, "number", drive.get("index"), "disk number")
    _require(disk, "busType", "USB", "disk bus")
    status = disk.get("operationalStatus")
    if not isinstance(status, list) or "Online" not in status:
        raise ValueError("Geeboon disk is not online")
    _require(disk, "healthStatus", "Healthy", "disk health")
    _require(disk, "size", IMAGE_SIZE, "disk size")
    _require(disk, "logicalSectorSize", SECTOR, "logical sector")
    _require(disk, "physicalSectorSize", SECTOR, "physical sector")
    for field in ("isBoot", "isSystem", "isReadOnly", "isOffline"):
        _require(disk, field, False, "disk safety")

    partition = _one(
        drive.get("partitions") if isinstance(drive.get("partitions"), list) else [],
        "Geeboon partition",
    )
    _require(partition, "diskNumber", disk["number"], "partition disk")
    _require(partition, "isBoot", False, "partition safety")
    _require(partition, "isSystem", False, "partition safety")
    letter = partition.get("driveLetter")
    if not isinstance(letter, str) or len(letter) != 1 or not letter.isascii() or not letter.isupper():
        raise ValueError("Geeboon partition has no valid drive letter")

    volume = _one(
        drive.get("volumes") if isinstance(drive.get("volumes"), list) else [],
        "Geeboon volume",
    )
    _require(volume, "driveLetter", letter, "volume mount")
    _require(volume, "fileSystem", "FAT", "volume filesystem")
    _require(volume, "fileSystemLabel", "GEEBOON-MSD", "volume label")
    _require(volume, "driveType", "Removable", "volume type")
    volume_path = volume.get("path")
    if (
        not isinstance(volume_path, str)
        or not volume_path.startswith("\\\\?\\Volume{")
        or not volume_path.endswith("}\\")
    ):
        raise ValueError("Geeboon volume GUID path check failed")

    return Station(usb["instanceId"], pnp_id, disk["number"], letter, volume_path)


def _encoded(script):
    return base64.b64encode(script.encode("utf-16le")).decode("ascii")


def _system_powershell():
    if sys.platform != "win32":
        return Path("powershell.exe")

    import ctypes
    from ctypes import wintypes

    get_system_directory = ctypes.WinDLL(
        "kernel32", use_last_error=True
    ).GetSystemDirectoryW
    get_system_directory.argtypes = (wintypes.LPWSTR, wintypes.UINT)
    get_system_directory.restype = wintypes.UINT
    buffer = ctypes.create_unicode_buffer(32768)
    length = get_system_directory(buffer, len(buffer))
    if not length or length >= len(buffer):
        raise ctypes.WinError(ctypes.get_last_error())
    return Path(buffer.value) / "WindowsPowerShell" / "v1.0" / "powershell.exe"


def _system_explorer():
    if sys.platform != "win32":
        return Path("explorer.exe")

    import ctypes
    from ctypes import wintypes

    get_windows_directory = ctypes.WinDLL(
        "kernel32", use_last_error=True
    ).GetWindowsDirectoryW
    get_windows_directory.argtypes = (wintypes.LPWSTR, wintypes.UINT)
    get_windows_directory.restype = wintypes.UINT
    buffer = ctypes.create_unicode_buffer(32768)
    length = get_windows_directory(buffer, len(buffer))
    if not length or length >= len(buffer):
        raise ctypes.WinError(ctypes.get_last_error())
    return Path(buffer.value) / "explorer.exe"


def _system_temp_directory():
    if sys.platform != "win32":
        return Path.cwd()

    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    get_temp_path = getattr(kernel32, "GetTempPath2W", kernel32.GetTempPathW)
    get_temp_path.argtypes = (wintypes.DWORD, wintypes.LPWSTR)
    get_temp_path.restype = wintypes.DWORD
    buffer = ctypes.create_unicode_buffer(32768)
    length = get_temp_path(len(buffer), buffer)
    if not length or length >= len(buffer):
        raise ctypes.WinError(ctypes.get_last_error())
    return Path(buffer.value)


def new_staging_path():
    """Reserve a unique local staging pathname without creating anything."""
    return _system_temp_directory() / (
        f"{STAGING_PREFIX}{os.getpid()}-{secrets.token_hex(8)}"
    )


def cleanup_staging_directory(directory):
    """Remove only the uniquely named staging directory owned by this server."""
    path = Path(directory)
    if not path.name.startswith(STAGING_PREFIX):
        raise ValueError(f"refusing to remove unexpected staging directory {path}")
    if path.exists():
        shutil.rmtree(path)


def _run(script, *, timeout):
    return subprocess.run(
        [
            str(_system_powershell()), "-NoLogo", "-NoProfile", "-NonInteractive",
            "-ExecutionPolicy", "Bypass", "-EncodedCommand", _encoded(script),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout,
    )


def _json_output(result, description):
    try:
        return json.loads(result.stdout.lstrip("\ufeff").strip())
    except json.JSONDecodeError as error:
        raise ValueError(f"{description} returned invalid JSON") from error


def discover():
    """Return the one fully validated mounted TC22, without writing to it."""
    result = _run(POWERSHELL_SCRIPT, timeout=TIMEOUT)
    if result.returncode:
        raise ValueError(result.stderr.strip() or "Windows station check failed")
    return parse_discovery(_json_output(result, "Windows station check"))


def staged_path(directory):
    return Path(directory) / STAGED_NAME


def clear_staged_package(directory):
    """Remove only this server's earlier final or partial package."""
    final = staged_path(directory)
    for path in (final, Path(directory) / PARTIAL_NAME):
        try:
            path.unlink(missing_ok=True)
        except OSError as error:
            raise ValueError(
                f"The old staged package {path} is still in use and is stale. "
                "Do not drag it. Close any application using it, then try again."
            ) from error
    return final


def _station_root(station):
    # A plain string: Path() drops the trailing backslash, and without it the
    # volume GUID path names the volume device rather than its root folder.
    return station.volume_path


def _station_update_files(root):
    with os.scandir(root) as entries:
        return [
            entry.name for entry in entries
            if entry.is_file(follow_symlinks=False)
            and Path(entry.name).suffix.casefold() in UPDATE_SUFFIXES
        ]


def _ensure_staging_directory(directory, station):
    path = Path(directory).resolve(strict=False)
    if sys.platform == "win32" and not re.fullmatch(r"[A-Za-z]:", path.drive):
        raise ValueError("The Windows staging folder is not on a local drive.")
    if path.drive.casefold() == f"{station.drive_letter}:".casefold():
        raise ValueError(
            "The Windows temporary folder points at the station. "
            "Change TEMP/TMP to a local drive and restart the editor."
        )
    path.mkdir(parents=True, exist_ok=True)
    return path


def _write_partial_package(path, package):
    partial = path.with_name(PARTIAL_NAME)
    try:
        with open(partial, "xb", buffering=0) as output:
            written = output.write(package)
            if written != len(package):
                raise OSError(f"short local package write {written} of {len(package)} bytes")
            output.flush()
            os.fsync(output.fileno())
    except Exception as error:
        try:
            partial.unlink(missing_ok=True)
            path.unlink(missing_ok=True)
        except OSError as cleanup_error:
            raise ValueError(
                f"Could not stage the current package, and the partial file {partial} "
                "is stale. Do not drag it. Close any application using it, then try again."
            ) from cleanup_error
        raise ValueError(f"Could not stage the current package: {error}") from error
    return partial


def _publish_staged_package(partial, path):
    try:
        os.replace(partial, path)
    except OSError as error:
        try:
            partial.unlink(missing_ok=True)
            path.unlink(missing_ok=True)
        except OSError as cleanup_error:
            raise ValueError(
                f"Could not publish the current package, and {partial} is stale. "
                "Do not drag it. Close any application using it, then try again."
            ) from cleanup_error
        raise ValueError(f"Could not publish the current package: {error}") from error


def _open_volume(root):
    if sys.platform != "win32":
        subprocess.Popen([str(_system_explorer()), str(root)], shell=False)
        return

    import ctypes
    from ctypes import wintypes

    shell_execute = ctypes.WinDLL("shell32", use_last_error=True).ShellExecuteW
    shell_execute.argtypes = (
        wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR,
        wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_int,
    )
    shell_execute.restype = ctypes.c_ssize_t
    result = shell_execute(None, "open", str(root), None, None, 1)
    if result <= 32:
        raise OSError(f"Windows could not open the validated volume (ShellExecute {result})")


def _open_explorer(source, root):
    explorer = str(_system_explorer())
    try:
        _open_volume(root)
    except OSError as error:
        raise ValueError(f"Could not open the station folder in File Explorer: {error}") from error
    try:
        subprocess.Popen([explorer, f"/select,{source}"], shell=False)
    except OSError as error:
        raise ValueError(
            f"The station folder opened, but the staged package could not be selected: {error}"
        ) from error


def prepare_transfer(package, directory):
    """Stage one package locally and open the two user-controlled Explorer views."""
    if not isinstance(package, bytes) or not package:
        raise ValueError("theme package is empty or invalid")
    station = discover()
    root = _station_root(station)
    updates = _station_update_files(root)
    if updates:
        raise ValueError(
            "The station already contains a .bin or .gbn update. "
            "Reconnect it for a clean update session before trying again."
        )
    directory = _ensure_staging_directory(directory, station)
    source = staged_path(directory)
    if source.exists():
        raise ValueError(
            f"The old staged package {source} is stale. Do not drag it. Try again."
        )
    partial = _write_partial_package(source, package)
    try:
        current = discover()
        if current != station:
            raise ValueError("The station identity changed while preparing the transfer.")
        root = _station_root(current)
        updates = _station_update_files(root)
        if updates:
            raise ValueError(
                "The station changed while preparing the transfer and now contains "
                "a .bin or .gbn update. Reconnect it before trying again."
            )
        _publish_staged_package(partial, source)
        _open_explorer(source, root)
    except Exception:
        try:
            partial.unlink(missing_ok=True)
            source.unlink(missing_ok=True)
        except OSError as cleanup_error:
            raise ValueError(
                f"The staged package {source} is stale. Do not drag it. "
                "Close any application using it, then try again."
            ) from cleanup_error
        raise
    return source, root


# ---- Raw transfer ----
# macOS and Linux replay the sector writes File Explorer made in a captured,
# hardware-accepted transfer. Windows can replay them too: once the GEEBOON-MSD
# volume is locked and dismounted, an administrator may write the physical disk
# directly, so each write reaches the station as exactly the sectors and order
# planned. Writing a file instead lets Windows choose the order, and the
# station stalled partway (see docs/windows-support-evidence.md).

ERROR_CANCELLED = 1223
LOCK_ATTEMPTS = 20


class Win32Disk:
    """The few Win32 volume and disk calls the raw transfer needs."""

    GENERIC_READ_WRITE = 0x80000000 | 0x40000000
    SHARE_READ_WRITE = 0x1 | 0x2
    OPEN_EXISTING = 3
    NO_BUFFERING_WRITE_THROUGH = 0x20000000 | 0x80000000
    FSCTL_LOCK_VOLUME = 0x90018
    FSCTL_UNLOCK_VOLUME = 0x9001C
    FSCTL_DISMOUNT_VOLUME = 0x90020
    IOCTL_STORAGE_GET_DEVICE_NUMBER = 0x2D1080
    IOCTL_DISK_GET_LENGTH_INFO = 0x7405C

    def __init__(self):
        import ctypes
        from ctypes import wintypes

        self.ctypes, self.wintypes = ctypes, wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateFileW.argtypes = (
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
            wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
        )
        kernel.CreateFileW.restype = wintypes.HANDLE
        kernel.DeviceIoControl.argtypes = (
            wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
            ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p,
        )
        kernel.DeviceIoControl.restype = wintypes.BOOL
        for name in ("ReadFile", "WriteFile"):
            function = getattr(kernel, name)
            function.argtypes = (
                wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
                ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p,
            )
            function.restype = wintypes.BOOL
        kernel.SetFilePointerEx.argtypes = (
            wintypes.HANDLE, ctypes.c_longlong, ctypes.c_void_p, wintypes.DWORD,
        )
        kernel.SetFilePointerEx.restype = wintypes.BOOL
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel.CloseHandle.restype = wintypes.BOOL
        self.kernel = kernel

    def _error(self, what):
        return OSError(f"{what}: {self.ctypes.WinError(self.ctypes.get_last_error()).strerror}")

    def _open(self, path, flags=0):
        handle = self.kernel.CreateFileW(
            path, self.GENERIC_READ_WRITE, self.SHARE_READ_WRITE, None,
            self.OPEN_EXISTING, flags, None,
        )
        if handle is None or handle == self.ctypes.c_void_p(-1).value:
            raise self._error(f"could not open {path}")
        return handle

    def open_volume(self, volume_path):
        # Without the trailing backslash the GUID path names the volume device.
        return self._open(volume_path.rstrip("\\"))

    def open_disk(self, number):
        return self._open(rf"\\.\PhysicalDrive{int(number)}", self.NO_BUFFERING_WRITE_THROUGH)

    def _control(self, handle, code, out=None):
        returned = self.wintypes.DWORD()
        return bool(self.kernel.DeviceIoControl(
            handle, code, None, 0,
            None if out is None else self.ctypes.byref(out),
            0 if out is None else self.ctypes.sizeof(out),
            self.ctypes.byref(returned), None,
        ))

    def device_number(self, handle):
        class Number(self.ctypes.Structure):
            _fields_ = [("type", self.wintypes.DWORD), ("number", self.wintypes.DWORD),
                        ("partition", self.wintypes.DWORD)]

        out = Number()
        if not self._control(handle, self.IOCTL_STORAGE_GET_DEVICE_NUMBER, out):
            raise self._error("could not read the disk number")
        return out.number

    def disk_length(self, handle):
        out = self.ctypes.c_longlong()
        if not self._control(handle, self.IOCTL_DISK_GET_LENGTH_INFO, out):
            raise self._error("could not read the disk size")
        return out.value

    def lock(self, handle):
        return self._control(handle, self.FSCTL_LOCK_VOLUME)

    def unlock(self, handle):
        self._control(handle, self.FSCTL_UNLOCK_VOLUME)

    def dismount(self, handle):
        if not self._control(handle, self.FSCTL_DISMOUNT_VOLUME):
            raise self._error("could not dismount GEEBOON-MSD")

    def _transfer(self, function, handle, offset, buffer, size, what):
        """One ReadFile or WriteFile at offset, through a page-aligned buffer as unbuffered I/O requires."""
        if not self.kernel.SetFilePointerEx(handle, offset, None, 0):
            raise self._error(what)
        raw = (self.ctypes.c_char * size).from_buffer(buffer)
        done = self.wintypes.DWORD()
        try:
            ok = function(handle, raw, size, self.ctypes.byref(done), None)
            error = None if ok else self._error(what)
        finally:
            del raw  # release the buffer so it can be closed
        if error:
            raise error
        if done.value != size:
            raise ValueError(f"{what}: {done.value} of {size} bytes")

    def read(self, handle, size):
        import mmap

        buffer = mmap.mmap(-1, size)
        try:
            self._transfer(self.kernel.ReadFile, handle, 0, buffer, size, "could not read the station")
            return bytes(buffer)
        finally:
            buffer.close()

    def write_at(self, handle, offset, data):
        import mmap

        buffer = mmap.mmap(-1, len(data))
        try:
            buffer[:] = data
            self._transfer(self.kernel.WriteFile, handle, offset, buffer, len(data), "write failed")
        finally:
            buffer.close()

    def close(self, handle):
        self.kernel.CloseHandle(handle)


def _lock(api, volume, sleep):
    for _ in range(LOCK_ATTEMPTS):
        if api.lock(volume):
            return True
        sleep(0.1)
    return False


def raw_flash(station, build_plan, write, api=None, sleep=None):
    """Lock and dismount the station's volume, take the baseline, plan, and (if write) send.

    Needs administrator rights. The volume stays locked until every write has
    returned, so neither File Explorer nor antivirus can touch the drive meanwhile.
    """
    import time

    api = api or Win32Disk()
    sleep = sleep or time.sleep
    volume = api.open_volume(station.volume_path)
    try:
        if api.device_number(volume) != station.disk_number:
            raise ValueError("the GEEBOON-MSD volume is not on the validated disk")
        print("Unmounting GEEBOON-MSD", flush=True)
        if not _lock(api, volume, sleep):
            # Something still has the drive open, such as a File Explorer window.
            # Dismounting first closes those handles; then the lock can succeed.
            api.dismount(volume)
            if not _lock(api, volume, sleep):
                raise ValueError("Windows would not release the station's drive. Close any File "
                                 "Explorer windows showing GEEBOON-MSD and send again.")
        api.dismount(volume)
        disk = api.open_disk(station.disk_number)
        try:
            if api.device_number(disk) != station.disk_number or api.disk_length(disk) != IMAGE_SIZE:
                raise ValueError("Geeboon disk identity changed before opening")
            plan = build_plan(api.read(disk, IMAGE_SIZE))
            if not write:
                return
            for index, (lba, data) in enumerate(plan, 1):
                print(f"Write {index}/{len(plan)}: sector {lba}, {len(data)} bytes", flush=True)
                try:
                    api.write_at(disk, lba * SECTOR, data)
                except (OSError, ValueError) as error:
                    raise ValueError(f"write {index} failed: {error}; check the station display") from error
        finally:
            api.close(disk)
    finally:
        api.unlock(volume)
        api.close(volume)
    print("All writes returned successfully. Check the station for UPDATA SUCCESS!")


def is_admin():
    import ctypes

    return bool(ctypes.WinDLL("shell32").IsUserAnAdmin())


def _relay(output, pending):
    """Print each complete line read from output; return the unfinished rest."""
    *lines, pending = (pending + output.read()).split("\n")
    for line in lines:
        print(line.rstrip("\r"), flush=True)
    return pending


def run_elevated(script, arguments, poll=0.1):
    """Run script with arguments as administrator, through the Windows permission prompt.

    The elevated copy can't share this process's pipes, so it writes its output
    to a log file (--log) that this process follows and prints. Returns its exit code.
    """
    import ctypes
    import tempfile
    from ctypes import wintypes

    class Info(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD), ("fMask", wintypes.ULONG), ("hwnd", wintypes.HWND),
            ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR),
            ("lpParameters", wintypes.LPCWSTR), ("lpDirectory", wintypes.LPCWSTR),
            ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE), ("lpIDList", ctypes.c_void_p),
            ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY), ("dwHotKey", wintypes.DWORD),
            ("hIconOrMonitor", wintypes.HANDLE), ("hProcess", wintypes.HANDLE),
        ]

    shell = ctypes.WinDLL("shell32", use_last_error=True)
    shell.ShellExecuteExW.argtypes = (ctypes.POINTER(Info),)
    shell.ShellExecuteExW.restype = wintypes.BOOL
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    kernel.GetExitCodeProcess.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)

    with tempfile.TemporaryDirectory(prefix="geeboon-elevated-") as directory:
        log = Path(directory) / "flash.log"
        log.touch()
        info = Info(
            cbSize=ctypes.sizeof(Info),
            fMask=0x40 | 0x100,  # SEE_MASK_NOCLOSEPROCESS | SEE_MASK_NOASYNC
            lpVerb="runas", lpFile=sys.executable, nShow=0,  # SW_HIDE: no console window
            lpParameters=subprocess.list2cmdline(["-B", str(script), *arguments, "--log", str(log)]),
        )
        print("Waiting for authorization (Windows permission prompt)", flush=True)
        if not shell.ShellExecuteExW(ctypes.byref(info)):
            error = ctypes.get_last_error()
            if error == ERROR_CANCELLED:
                raise ValueError("authorization was cancelled")
            raise ctypes.WinError(error)
        try:
            with open(log, encoding="utf-8", errors="replace", newline="") as output:
                pending = ""
                while kernel.WaitForSingleObject(info.hProcess, int(poll * 1000)) != 0:
                    pending = _relay(output, pending)
                pending = _relay(output, pending)
                if pending.strip():
                    print(pending.rstrip("\r\n"), flush=True)
            code = wintypes.DWORD()
            if not kernel.GetExitCodeProcess(info.hProcess, ctypes.byref(code)):
                raise ctypes.WinError(ctypes.get_last_error())
            return code.value
        finally:
            kernel.CloseHandle(info.hProcess)
