# Windows support constraint challenge

Evidence packet: `windows-support-evidence-r1`
Decision record: `windows-support-decisions-r1`
Challenge cycle: `windows-support-challenge-r1`

## Pass 1 minimum design

Decision: `CONTINUE`, strictly bounded.

The minimum supported Windows path has three parts:

1. Identify exactly one mounted TC22 update device with built-in Windows USB
   and storage information.
2. Revalidate it when the user sends, refuse an existing `.bin` or `.gbn`,
   create one new `.gbn` without overwrite, write the current request's bytes,
   flush and close the file, and report delivery rather than installation.
3. Add a double-click launcher that creates the same private Python environment
   the macOS launcher uses.

The challenge removed a Windows raw-disk writer, administrator access, custom
USB or SCSI code, a driver, a helper service, persistent monitoring, a general
removable-device framework, Linux transfer, installer packaging, and a macOS
refactor. The evidence supports none of those additions.

## Retained boundaries

- Cross-check USB, physical disk, partition, and mounted volume identity.
- Never identify a device by volume label alone.
- Reject zero or multiple candidates.
- Reject boot, system, offline, read-only, unhealthy, non-USB, wrong-size, or
  wrong-sector media.
- Re-run discovery when sending so a stale drive letter is not trusted.
- Refuse any existing `.bin` or `.gbn`; do not delete, repair, or overwrite it.
- Send the `.gbn` produced by the current request.
- A completed host write means delivered. The station display remains the
  installation authority.
- Leave the macOS raw path and Linux support unchanged.

## Highest-leverage assumptions

1. Built-in Windows PowerShell and storage commands can return all required
   identity layers as strict JSON.
2. A normal mounted-volume copy is the complete Windows transport, as the
   captured successful File Explorer transfers show.
3. The repository's existing Python 3.9-or-newer requirement is the Windows
   launcher baseline. This change does not bundle Python.

## Resolved reverse-trace gaps

- The implementation supports the measured TC22 identity only. It does not
  claim compatibility with other Geeboon models or alternate bootloaders.
- The launcher uses the repository's existing Python requirement and reports a
  direct setup error if neither `py -3` nor `python` is available.
- The send path uses file flush, `os.fsync`, and successful close as the host
  delivery boundary. The authorized live hardware test decides whether this
  bounded non-admin path is sufficient.

## Authority and policy

The user deliberately authorized the ordinary mounted-volume write and one
live corrected-black-theme transfer. No supplied external policy requires
administrator access, code signing, a denied capability, or a more restrictive
permission path. The retained checks govern the owner-approved operation; they
do not create a service or grant for an untrusted actor.

There is one writer: the current editor request. No coordination or locking
system is justified.

## Pass 2

Decision on `windows-support-design-r1`: `NARROW`.

The first proposal made captured descriptive values into compatibility
requirements without showing what unsafe candidate each value excluded. It
also upgraded dependencies on every setup path and treated USB-to-volume
association as already proved.

Revision `windows-support-design-r2` narrowed the checks to stable identity,
association, geometry, and write-safety properties. The captured Windows PnP
record provides the missing association evidence:

- `USB\VID_0484&PID_5722\GEEBOON`
- `DEVPKEY_Device_BusRelations` and `DEVPKEY_Device_Children` both name the
  associated `USBSTOR\Disk&Ven_GEEBOON&Prod_Upgrade_Tool...` instance.
- `Win32_DiskDrive.PNPDeviceID` names that same storage instance.
- `Win32_DiskDrive.Index` maps to `Get-Disk.Number`, whose partition maps to
  the mounted volume.

The design no longer requires exact model text, a fixed USBSTOR suffix,
allocated size, partition offset, exact FAT subtype text, or duplicate
descriptive status values. The launcher installs missing dependencies but does
not upgrade present ones.

Dual-review round 1 found that revision r2 still allowed filesystem operations
through a reassigned drive letter and described some post-write failures as
**Not sent** even though bytes might already be on the station. Revision
`windows-support-design-r3` requires the stable Windows volume GUID path for
root enumeration and exclusive creation, treats the send-time identity as
authoritative, and reports post-write errors as **Delivery unconfirmed**.

Current decision: `CONTINUE`. The r3 design still matches the pass-1 minimum;
the corrections tighten the existing wrong-device and truthful-result
boundaries without adding a component or privilege.

Dual-review round 2 found one remaining truthful-result gap: the browser could
lose the response after the server started writing and still display **Not
sent**. It also found that the newly proposed two- and five-second timing gates
had no measured product requirement.

Revision `windows-support-design-r4` reports an indeterminate browser response
as **Delivery status unknown** and removes the unsupported timing gates. It
keeps only the structural no-station fast path and the existing bounded command
and polling behavior.

Current decision: `CONTINUE`. The r4 change tightens an existing acceptance
boundary and removes unsupported scope.

Dual-review completed with no material findings. One non-blocking ambiguity was
corrected after the final round: Windows discovery explicitly reuses the
existing 20-second status-command timeout from `geeboon_flash.command()` and
does not use the editor's 600-second administrator-send timeout.

## Reframe cycle: Windows Information Protection

The real r4 button path proved that Windows Information Protection blocks
`CreateFileW` on `\\?\Volume{GUID}\GEEBOON.GBN` with WinError 356. No file or
firmware byte was written.

The focused challenge decision was `NARROW`. Revision
`windows-support-design-r5`:

- creates through the freshly rediscovered drive letter because that is the
  Windows-policy-supported path;
- resolves the letter to the expected GUID immediately before creation;
- creates exclusively;
- derives the already-open handle's volume GUID before the first package byte;
- deletes only its own still-empty file through the same handle on mismatch;
- reports cleanup failure explicitly;
- adds no raw access, elevation, service, helper, driver, or filesystem-volume
  serial identity.

Focused review found two gaps in r5: the clean-session scan still used the
drive letter, and handle-query errors lacked the same cleanup required for a
returned mismatch.

Revision `windows-support-design-r6` scans the read-capable volume-GUID root,
treats every handle-query failure as unverified, and records the direct
same-process Win32 probe proving drive-letter creation, handle-derived GUID
identity, and handle-bound deletion.

Current decision: `CONTINUE`, pending focused fix verification of revision r6.
The replacement preserves the wrong-device and clean-session boundaries with
the smallest supported Win32 mechanism.

Focused fix verification passed. Revision `windows-support-design-r7` also
clarifies that handle-bound cleanup is allowed when identity mismatches or
cannot be verified.

Current decision: `CONTINUE`. Reframe status is `CLEAR`, and implementation may
resume for this exact mechanism.

## Reframe cycle: actual GBN creation

The reviewed r7 mechanism failed on the real destination. WIP allowed the
same-process `.TMP` probe but blocked `CreateFileW` for `E:\GEEBOON.GBN` with
WinError 356. No file or firmware byte was written, and the station remained
clean.

Current decision: `OPEN`. The next candidate is a one-shot, built-in
Microsoft-signed Windows copy process over a private local package file, with
station revalidation and no-overwrite behavior owned inside that process.
Raw access, elevation, a persistent helper, service, driver, or WIP bypass
remain excluded.

The focused challenge returned `NARROW`. Revision
`windows-support-design-r9` gives one non-elevated system PowerShell process
sole ownership of independent station discovery, GUID-root scanning,
`CreateNew`, open-handle GUID validation, one write, `Flush(true)`, close, and
phase-aware JSON. Python owns only the current package's private local file and
child lifecycle. PowerShell signature and encoded command text are not treated
as policy authority.

Current decision: `CONTINUE`, pending focused review of revision r9. If WIP
also blocks this exact process, automated send stops at the documented Save
file/manual Explorer fallback; no broader mechanism is admitted.

Focused review found four blocking contract gaps in r9: source hash and stream
used different handles, destination cleanup lacked DELETE access, success did
not require the close phase, and executable selection trusted `%SystemRoot%`.
It also required the writer's own validator—not only Python polling
validation—to receive the per-field and count test matrix.

Revision `windows-support-design-r10`:

- verifies and streams through one source handle that denies write/delete;
- opens destination with `GENERIC_WRITE | DELETE`;
- accepts delivery only for `success/close/exit 0`;
- resolves the system directory through `GetSystemDirectoryW`;
- shares PowerShell discovery/validation functions between polling and send;
- adds validation-only fixture tests with no mutation path;
- tests WIP denial and missing-PowerShell fallback guidance.

Current decision: `CONTINUE`, pending focused fix verification of revision r10.

Focused fix verification passed with no material findings. Revision
`windows-support-design-r11` only clarifies that the generic PowerShell failure
row applies to polling discovery; the send child follows the explicit
status/phase/exit matrix.

Current decision: `CONTINUE`. Reframe status is `CLEAR`, and implementation may
resume for this exact one-shot child-process writer.
