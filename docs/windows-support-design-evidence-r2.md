# Windows handle-relative writer evidence packet

Revision: `windows-support-design-evidence-r2`
Proposal status: sealed architecture-neutral evidence for constraint challenge

## End-user job

A public Windows user edits a Geeboon TC22 theme and clicks **Send to
station**. The editor sends the current generated `.gbn` to the one connected
tested TC22 through its mounted update volume. It must not write package bytes
to another removable drive if the station disconnects or Windows changes a
drive letter.

## Observable success

- With no station or an invalid or ambiguous station, send stays disabled or
  refuses before destination creation.
- With one valid clean station, the generated package reaches that station.
- Host completion is reported as delivery, not installation.
- The station displays `UPDATA SUCCESS!`, reboots, and shows the expected
  theme.
- No pre-existing `.bin` or `.gbn` is overwritten or deleted.
- macOS behavior remains unchanged and Linux remains save-only.

## Exact user decisions

The durable decision record is
`docs/windows-support-decisions.json`, revision
`windows-support-decisions-r2`.

- Top-level product direction:
  `"i dont understand the risk and I want this to be a public open source tool for anyone to use"`
- Mounted Windows filesystem:
  `"yes"`
- Windows launcher:
  `"yes"`
- Existing-package refusal:
  `"yes, and that sounds like a cross platform feature maybe?"`
- Station display as installation authority:
  `"yes"`
- Live corrected-black-theme proof:
  `"yes"`
- Harmless identity-bound probe:
  `"2"`
- Revise and review the design after the probe:
  `"proceed with that then"`

## Existing capabilities

- The editor already generates the current `.gbn` bytes once and routes them
  to a platform sender.
- macOS has a working raw-device sender and is outside this change.
- Windows discovery follows the exact USB PnP instance through its storage
  child, physical disk, partition, and mounted FAT volume.
- The Windows launcher, browser status, conservative result wording, private
  local package handoff, child-process validation, and result classification
  already exist locally.
- The Windows child can independently repeat discovery and refuse an existing
  `.bin` or `.gbn`.
- Manual File Explorer copy is the safe Windows fallback.

## Measured hardware and platform facts

- USB instance:
  `USB\VID_0484&PID_5722\GEEBOON`
- Storage instance:
  `USBSTOR\DISK&VEN_GEEBOON&PROD_UPGRADE_TOOL&REV_1.0\GEEBOON&0`
- Label: `GEEBOON-MSD`
- Physical capacity: `524288` bytes
- Logical and physical sector size: `2048` bytes
- Filesystem: FAT
- The FAT boot sector advertises a larger logical span than the physical
  device. Volume size is not a physical identity check.
- Successful File Explorer transfers use ordinary USB mass-storage writes.
- A successful installation requires the station's `UPDATA SUCCESS!` display
  and expected behavior after reboot.

## Observed failures

1. Python creation of `GEEBOON.GBN` through both a volume-GUID path and a drive
   letter failed before writing with WinError 356, Windows Information
   Protection.
2. A Microsoft-signed PowerShell child could create and validate
   `GEEBOON.GBN`, but its custom `FileStream.CopyTo` failed when the station
   disappeared. No installation began and reconnect showed a clean root.
3. A path-based copy that validates `E:` and later reopens `E:\GEEBOON.GBN`
   has a reachable drive-letter reassignment window. A public tool cannot
   accept package-byte writes to another removable drive.
4. Public Microsoft documentation does not establish that `IFileOperation`
   pins a physical volume, inherits File Explorer's policy identity, or has a
   strict fail-if-present result.

## Successful bounded probe

On 2026-12-10:

1. Strict discovery found the tested TC22 at disk `1`, drive `E:`, volume
   `\\?\Volume{b11a3962-df7b-11f1-a3da-f42679811671}\`.
2. The root contained only `READY.TXT` and `System Volume Information`.
3. A PowerShell child opened the root once and verified the root handle's
   volume GUID.
4. `NtCreateFile` created `COPILOT-BOUND-PROBE.TMP` relative to that open root
   handle with create-only behavior.
5. The child handle resolved to the same expected volume GUID.
6. The child wrote and flushed 34 harmless bytes.
7. Handle-bound deletion succeeded.
8. The root was clean after close.

This proves only that the tested endpoint permits a small handle-relative
PowerShell write, flush, and deletion. It does not prove that the real
`GEEBOON.GBN` name is permitted, that a complete package can be written, or
that the station installs it.

## Binding boundaries

- The protected assets are unrelated removable drives and the TC22's clean
  update session.
- The operation is deterministic owner-approved product behavior. There is no
  untrusted model or input receiving new authority.
- No external policy was found that mandates a particular copy API or forbids
  a deliberate owner-approved helper.
- One browser request invokes one writer. No second conflicting writer or
  caller is evidenced. Coordination or locking machinery is unsupported.
- Raw disk access, volume locking, elevation, a service, a driver, an
  installer, and a general removable-device framework are outside the current
  need.

## Open facts the design must not assume

- Whether WIP permits `GEEBOON.GBN` through handle-relative creation.
- Whether a full package written through one bound handle triggers the same
  device behavior as File Explorer.
- Which write size or sequence, if any, the station requires beyond the
  ordinary file-copy behavior already captured.
- Whether close can fail after the station has already accepted the package.

## Required fallback and rollback

- Until full live proof passes, Windows users must retain **Save file** plus
  manual File Explorer copy.
- Any pre-write policy or validation failure is **Not sent**.
- Any failure after package writing begins is **Delivery unconfirmed** and
  must not be retried until the station state is inspected.
- If live proof fails, Windows automatic send returns to unsupported/manual
  transfer. macOS remains unchanged.
