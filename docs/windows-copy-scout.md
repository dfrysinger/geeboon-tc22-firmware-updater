# Windows firmware delivery scout

Date: 2026-10-25

Repository: `dfrysinger/geeboon-tc22-firmware-updater`
Visibility: public, confirmed from GitHub repository metadata

## Result

The current automatic Windows transfer must not ship as the public default.
The remaining risk is small but real: the program validates a station at a
drive letter, then opens the destination through that letter. If the station
disconnects and Windows assigns the letter to another drive at exactly that
time, the operation can touch the wrong drive.

The research did not find a Windows Shell API that is documented to provide all
of these properties together:

1. Copy behavior compatible with File Explorer and enterprise data policy.
2. Creation bound to the exact volume that was already validated.
3. Atomic refusal when `GEEBOON.GBN` already exists.
4. A synchronous, machine-readable result.

`IFileOperation` is the supported Shell copy API, but Microsoft does not state
that it pins a removable volume, inherits File Explorer's policy identity, or
offers a strict fail-if-present mode. It is not enough evidence for the public
tool.

## User outcome and boundary

The user wants a public, cross-platform editor whose **Send to station** button
works for ordinary users. On Windows, it must use the mounted firmware volume
without raw-disk access or administrator rights.

For a public tool, firmware bytes must not be sent to a different removable
drive because of a drive-letter change. This protects the user's unrelated
storage. The program, not an untrusted subsystem, performs the copy, so this is
a product safety requirement on owner-approved behavior rather than a
privilege boundary. No external policy was found that mandates a particular
copy API.

## What already exists

The local Windows work already provides the parts that are independent of the
final copy mechanism:

- It follows the USB station through the Windows storage stack to one mounted
  FAT volume.
- It rejects missing, ambiguous, unsafe, or dirty candidates.
- A child process independently repeats the validation.
- It refuses an existing `.bin` or `.gbn`.
- It distinguishes **Not sent**, **Delivery unconfirmed**, **Delivery status
  unknown**, and **Delivered**.
- It treats the station's `UPDATA SUCCESS!` display and later behavior as the
  authority for installation.
- It has a working Windows launcher and a manual File Explorer fallback.

The live custom `FileStream.CopyTo` attempt failed when the station disappeared.
The station did not install the package, and reconnecting showed a clean root.

## Options

| Option | What it provides | Main limit |
|---|---|---|
| `IFileOperation` with Shell items | Explorer-style progress and Shell callbacks | No documented physical-volume binding or strict fail-if-present contract; no proof that it inherits Explorer's WIP/Purview treatment |
| `CopyFileExW` or `CopyFile2` to a volume GUID path | Avoids normal drive-letter reassignment and supports fail-if-present | Still opens a path; does not write through an already-approved destination handle; may reproduce the device-disconnect failure |
| Handle-relative `NtCreateFile` and direct writes | Strongest identity binding; the child name is resolved from an already-open directory handle; `FILE_CREATE` refuses an existing file | Lower-level Windows API; no Explorer policy identity; the existing managed endpoint has already blocked direct application writes |
| Small native or .NET helper using handle-relative creation | Can isolate and test exact binding and result reporting | Adds a Windows binary, release build, signing/reputation, and another application identity for enterprise policy |
| User-assisted File Explorer copy | The actual copy is performed by File Explorer, which is the only observed successful path on this machine | Not a one-click automatic send and cannot provide an immediate programmatic delivery receipt |

Volume locking and raw-disk writing were also checked. They can provide stronger
exclusive control, but they discard the required normal mounted-volume
experience and add privilege and recovery risks. They are not justified.

## Prior art

Public firmware projects such as
[Microsoft UF2](https://microsoft.github.io/uf2/),
[Adafruit TinyUF2](https://github.com/adafruit/tinyuf2),
[Arm DAPLink](https://github.com/ARMmbed/DAPLink), CircuitPython, and Raspberry
Pi Pico use the familiar mounted-drive copy experience. Their host tools
typically keep a drive letter or ask the user to copy with a file manager. They
do not document a solution to the Windows drive-letter reassignment race.

[Rufus](https://github.com/pbatard/rufus) distinguishes disks, partitions,
volume GUIDs, and drive letters, but it performs disk-management work rather
than a normal firmware file copy.

The closest public implementation evidence for exact Windows binding is
[Nix's handle-relative Windows filesystem code](https://github.com/NixOS/nix/blob/master/src/libutil/windows/file-system-at.cc).
It uses a directory handle and `NtCreateFile` so a relative child name cannot
be redirected by a mount-point or drive-letter change. This proves the binding
pattern, not compatibility with File Explorer or enterprise policy.

## Constraint challenge

**Decision: NARROW.**

Keep:

- Windows USB detection, the launcher, clean-volume validation, conservative
  result wording, and the manual File Explorer path.
- The rule that an automated public transfer must bind destination creation to
  the validated volume. Without it, a reachable disconnect and reassignment can
  touch another user's drive.
- Atomic refusal when the destination name already exists. Without it, a new
  update can overwrite an earlier package or an unrelated file.

Remove from the immediate release:

- The assumption that a Shell API is safe merely because File Explorer works.
- Further tuning of `FileStream.CopyTo`, `CopyFileExW`, or `CopyFile2` through
  a drive letter.
- Volume locking, raw access, administrator elevation, or a new packaged
  Windows application.

Unresolved:

- Whether WIP permits the real `GEEBOON.GBN` name and package bytes through the
  handle-relative PowerShell writer. A 2026-12-10 probe proved that the child
  can create, write, flush, and handle-delete a 34-byte `.TMP` relative to the
  validated station root without leaving a file behind.
- Whether a volume-GUID `CopyFile2` transfer behaves differently from the
  failed stream copy on the station. This can improve drive-letter safety, but
  it does not prove full open-object binding.

There is one writer and one caller in the supported flow. No coordination,
locking, or multi-writer system is justified.

Deliberate owner grants are allowed. No external policy was found that forbids
the owner from running a helper or direct writer. The retained controls govern
the approved program's own effects; they do not prevent an untrusted actor from
expanding its authority.

## Recommended next step

Keep the public Windows release safe by retaining detection and the launcher,
but make the transfer user-assisted through File Explorer until automation is
proved.

The small disposable-file experiment against the actual station completed
successfully:

1. Open and validate the station root once.
2. Create a temporary file relative to that open directory handle with
   `NtCreateFile`.
3. Write a few harmless bytes, flush, and delete it through the same handle.
4. Do not send firmware and do not treat this as installation proof.

Policy permitted that exact bound `.TMP` operation. The next design step can
therefore specify the same handle-relative creation for `GEEBOON.GBN`, followed
by the existing uncertainty rules and a separately authorized live firmware
proof. The public Windows product must keep File Explorer as the supported
sender until that real package path succeeds.

## Sources

- [Microsoft: Naming a Volume](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-volume)
- [Microsoft: `IFileOperation`](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nn-shobjidl_core-ifileoperation)
- [Microsoft: `CopyFile2`](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-copyfile2)
- [Microsoft: `CopyFileExW`](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-copyfileexw)
- [Microsoft: `NtCreateFile`](https://learn.microsoft.com/en-us/windows/win32/api/winternl/nf-winternl-ntcreatefile)
- [Microsoft: `FILE_RENAME_INFO`](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_rename_info)
- [Microsoft: WIP testing guidance](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/information-protection/windows-information-protection/testing-scenarios-for-wip)
- [Microsoft: Purview endpoint settings](https://learn.microsoft.com/en-us/purview/dlp-configure-endpoint-settings)
- [Nix: Windows handle-relative filesystem implementation](https://github.com/NixOS/nix/blob/master/src/libutil/windows/file-system-at.cc)
