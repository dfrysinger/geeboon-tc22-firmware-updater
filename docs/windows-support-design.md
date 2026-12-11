# Windows station detection and send work order

Status: `REFRAME OPEN`
Revision: `windows-support-design-r13`
Lane: `CRITICAL`
Decision record: `windows-support-decisions-r2`
Evidence packet: `windows-support-design-evidence-r2`
Constraint challenge: `windows-support-challenge-r2`
Reframe status: `OPEN AFTER LIVE FIXTURE FAILURE`
Candidate implementation: `BLOCKED`
Public Windows send: `BLOCKED AFTER LIVE FIXTURE FAILURE`

## Objective

Add a tested Windows path that starts the existing browser editor, identifies
exactly one TC22 update device, and sends the current generated `.gbn` through
the mounted Windows filesystem without administrator access.

## Non-goals

- Do not port the macOS raw-sector writer to Windows.
- Do not add a driver, direct SCSI or USB protocol, administrator helper,
  service, daemon, or general removable-device framework.
- Do not change the working macOS discovery or raw-write behavior.
- Do not add Linux live transfer.
- Do not bundle Python, build an installer, add offline dependency packages, or
  add an auto-updater.
- Do not send stock `.bin` files from the browser editor. The existing editor
  send action continues to build and send a customized `.gbn`.
- Do not infer installation success from host copy completion or USB
  disconnection.
- Do not delete, repair, rename, or overwrite any pre-existing file. Cleanup
  may delete only the still-empty destination exclusively created by the
  current request before any package byte is written.
- Do not claim support for Geeboon models or bootloader identities that were
  not measured on the tested TC22.

## Why this is critical

The send action installs firmware. Selecting the wrong disk or reporting a
partial copy as successful can corrupt a device or mislead the user about its
state. The design therefore keeps device selection and mutation fail-closed.

The protected assets are the user's other disks and the TC22's accepted update
session. The operation is an owner-approved copy from the local editor. There
is no untrusted actor receiving extra authority. The controls prevent product
mistakes: wrong-device selection, stale-drive use, overwrite of unknown update
content, and false success reporting.

### Rollback

If Windows live proof fails or a later regression reaches the send boundary,
restore the prior Windows behavior: `/station` reports Windows send as
unsupported and `/send` refuses it. The macOS path remains available and does
not depend on the Windows module.

### Fail-closed evidence

Tests must show that every missing, malformed, ambiguous, or mismatched
identity field leaves the send button disabled and prevents destination file
creation. Tests must also show that an existing update file, a changed
send-time identity, or a write/flush failure returns an error and does not
report delivery.

## Constraint provenance

| Constraint | Provenance and evidence | Protected outcome | Revisit condition |
|---|---|---|---|
| Use the mounted Windows filesystem | User approved it; successful File Explorer `.bin` and `.gbn` captures used the ordinary mass-storage stack | Avoid unnecessary raw access and administrator authority while using the proved transport | A live editor-button transfer fails although the same package still succeeds through File Explorer |
| Match VID:PID `0484:5722` and serial `GEEBOON` | Measured USB enumeration and Windows PnP output | Do not trust a volume label as device identity | A supported TC22 presents a different measured bootloader identity |
| Match disk name and serial | Measured `Get-Disk` and `Win32_DiskDrive` output | Cross-check the USB device against its storage device | A second supported TC22 unit proves one of these fields is unit-specific or unstable |
| Require physical size `524288` and sector size `2048` | SCSI `READ CAPACITY(10)`, `Get-Disk`, and `Win32_DiskDrive` agree | Do not use the deliberately false FAT volume size or select different media | A supported hardware revision reports different physical geometry |
| Require label `GEEBOON-MSD`, FAT, removable, one drive letter | Measured mounted update volume | Send only to the mounted update session | A supported Windows version exposes the same verified device through a different stable mount representation |
| Refuse existing `.bin` or `.gbn` | Exact user decision | Do not overwrite unknown or partly written update content | Hardware evidence shows the station intentionally retains a safe reusable package |
| Open the discovered drive root once, verify that root handle against the expected volume GUID, then create `GEEBOON.GBN` relative to that handle with `NtCreateFile(FILE_CREATE)` | A 2026-12-10 live probe created, flushed, and handle-deleted a 34-byte `.TMP` relative to the verified TC22 root. Public Windows guidance identifies drive letters as mutable mount points, and the public-tool decision forbids package-byte writes to another removable drive | Bind child creation to the already-validated volume and refuse an existing destination without a second drive-letter lookup | WIP blocks the real `.GBN`, the full package does not install, root-relative creation behaves differently on another supported Windows version, or a supported public Win32 API provides the same binding with less risk |
| Map the opened root's handle-derived volume GUID back to the current disk and exact validated storage PnP identity before child creation | Discovery samples the partition drive letter and volume separately. The station can disconnect and another volume can receive both the letter and the freed disk number between those queries | Prevent a replacement volume from supplying both the expected GUID and later verified root while earlier USB and disk records still describe the TC22 | Windows cannot map the handle-derived volume to one current partition, disk, and storage PnP identity without adding a broader or privileged component |
| Report delivery, not installation | Exact user decision; station display is the accepted authority | Do not turn copy completion or disconnect into a false firmware-success claim | The device gains a separate authenticated installation-status channel |
| Python 3.9 or newer remains required | Existing repository requirement and launch model | Keep this change bounded to a launcher, not a runtime distribution system | The supported caller must run on Windows without Python |
| Linux remains save-only | Existing product boundary and no live Linux evidence | Avoid unsupported transfer claims | A separate Linux transport is measured and requested |

The numeric disk and sector limits come from the captured device and Windows
storage APIs, not from an inherited configuration value.

## Reframe gate

Implementation stops and returns to this work order if:

- the real `GEEBOON.GBN` name is blocked through the handle-relative path;
- the complete package write fails or the station does not show
  `UPDATA SUCCESS!` while a manual File Explorer copy of the same frozen
  package still succeeds;
- strict discovery cannot tie the measured USB device to one physical disk and
  mounted volume with built-in Windows data;
- the launcher outcome requires bundling Python or adding an installer;
- supporting the measured TC22 identity requires a general device framework;
- another fix would move the same failure from create to write to flush or
  close without new evidence about the first divergence.

Current status is `OPEN` after the exact bounded candidate failed its live
fixture.

1. **Blocked outcome:** the real Windows button did not deliver a package that
   the station accepted.
2. **Triggering evidence:** the USB capture shows the custom writer reordered
   FAT/root metadata relative to the accepted File Explorer transfer. The
   station stopped responding at the `WRITE(10)` for LBA `0x94`.
3. **Invariant at risk:** another custom writer or transfer-tuning attempt can
   repeat partial writes without reproducing the accepted filesystem order.
4. **Simplest design without the failed mechanism:** keep exact station
   detection, the launcher, Save file, and a user-assisted File Explorer
   transfer. File Explorer is the only measured Windows writer that both
   completes the file lifecycle and triggers installation.
5. **Smaller trusted surface:** the user-assisted path removes the custom
   mutation code instead of adding another copy engine, buffer strategy,
   service, helper, raw writer, or retry path.

Implementation remains stopped. A revised work order and review are required
before any further automatic transfer mechanism or full-package attempt.

## Reuse contract

The browser editor remains the owner of the current firmware bytes and creates
the `.gbn` once with `make_gbn(payload)`. **Save file** returns those bytes and
**Send to station** passes those bytes directly to the platform send function.

The existing macOS path remains in `geeboon_flash.py`. It already owns macOS
USB identity, synthetic FAT validation, unmounting, and ordered raw writes.

A small Windows-specific module is required because Windows device discovery
and mounted-volume copying share none of the macOS raw-device operations. The
module is specific to the measured TC22. It is not a generic removable-drive
library.

For send, Python owns only the current package and local child-process
lifecycle. One PowerShell process owns every station identity and mutation
decision. Python discovery from browser polling does not authorize that child
to write.

The existing `/station` polling endpoint and `/send` endpoint remain the
browser connection points. The existing response pattern—connected, problem,
unsupported, success, cancelled, or error—remains intact.

## Components and data flow

### 1. Windows station discovery

The implementation may use a small `geeboon_windows.py` module. This is a
local organization choice, not a compatibility requirement. It invokes one
bounded, non-interactive PowerShell script with a timeout. The script emits
compressed JSON only.

The script gathers:

- the present USB PnP instance and its `DEVPKEY_Device_BusRelations`;
- the `Win32_DiskDrive` whose PnP identity is one of those USB child
  relations;
- `Get-Disk` data for that physical disk number;
- the disk's single partition;
- the mounted volume for that partition.

Python parses and validates the JSON. It requires exactly one complete record
and checks:

- USB instance ID `USB\VID_0484&PID_5722\GEEBOON`, present with no device
  problem;
- exactly one USB child relation that resolves to one present physical disk;
- the storage PnP identity returned by that relation equals
  `Win32_DiskDrive.PNPDeviceID`;
- that physical disk has serial `GEEBOON`, USB interface/bus, is online,
  writable, non-boot, and non-system;
- disk size `524288` and logical and physical sector sizes `2048`;
- one associated partition on that disk, not boot or system, with one drive
  letter;
- the associated volume has label `GEEBOON-MSD`, FAT filesystem, removable
  drive type, and a root path matching that drive letter.

Captured descriptive fields such as exact model text, allocated size, the
storage-instance suffix, partition offset, and exact FAT subtype may be
included in diagnostics. They do not disable send because no evidence shows
that they are stable product identifiers or exclude an unsafe candidate beyond
the retained association and safety checks.

The helper returns an immutable station identity containing the USB instance,
disk number and PnP identity, drive letter, and the volume GUID path such as
`\\?\Volume{GUID}\`. The GUID is the comparison identity; Windows Information
Protection on the tested machine requires file creation through the ordinary
drive-letter path. The helper returns a specific error for zero, multiple,
malformed, or mismatched records.

`geeboon_editor.station_status()` uses this helper on Windows. Zero matches is
the normal disconnected state. Ambiguity and mismatches are visible problems.
Other non-macOS platforms remain unsupported.

The PowerShell script checks the exact USB PnP instance first and returns the
disconnected result without running disk, partition, volume, or CIM queries
when it is absent. It reuses the 20-second status-command timeout already used
by `geeboon_flash.command()` as an implementation default; it does not use the
editor's 600-second administrator-send timeout. The existing browser polling
interval does not change.
If live proof shows that Windows discovery makes ordinary preview or editing
requests unusable, that observed failure returns to the reframe gate before
adding background services or broader concurrency.

### 2. Windows send

`send_to_station()` continues to receive the already generated package bytes.
On Windows the helper performs these steps:

1. Create a private random local temporary directory and exclusively create
   `theme.gbn` inside it.
2. Write exactly the current request's package bytes, flush, `os.fsync`, and
   close. The selected implementation records length and SHA-256. Never reuse
   this path for another request. The required property is that the later
   writer consumes the exact current package and that it cannot be replaced
   between validation and streaming; the hash and temporary-file topology are
   implementation choices that provide that property.
3. Use `GetSystemDirectoryW` from Python to resolve the actual Windows system
   directory, then append
   `WindowsPowerShell\v1.0\powershell.exe`. Ignore `%SystemRoot%` for executable
   selection. Run it non-elevated with `-NoProfile` and `-NonInteractive`. The
fixed script is written beside the local package in the same private
temporary directory and launched with `-File`; this avoids Windows'
command-line length limit. Script-file transport is not an authority
boundary.
4. The selected implementation passes the private source path, expected length,
   and expected SHA-256 through child environment variables. The child opens
   that source once with
   `FileShare.Read`, which denies other writers and deletion. It computes
   length and SHA-256 from that open `FileStream`, resets that same handle to
   position zero, and keeps it open through destination copy. It never verifies
   one path or handle and streams from another.
5. Inside that one process, independently perform the full USB → disk →
   partition → volume discovery and every existing identity, geometry, health,
   boot/system, write-protection, and count check. Python-provided station
   identity never authorizes writing.
   The discovery and validation are PowerShell functions shared by status and
   send scripts. A validation-only test mode accepts fixture JSON and can only
   return a validation result; it has no destination-creation path. Product
   launch removes the test-mode environment variables.
6. Enumerate the discovered GUID root. Refuse any case-insensitive `.bin` or
   `.gbn`.
7. Open the independently discovered drive root once with directory access and
   read/write/delete sharing. Call
   `GetFinalPathNameByHandleW(..., VOLUME_NAME_GUID)` on that root handle. It
   must resolve to the independently discovered volume GUID before any child
   file is created. Use that handle-derived volume GUID, not the drive letter,
   to query its current volume and partition association. Require exactly one
   partition. Re-read the current physical disk for that partition and the
   current exact USB instance's bus relations. Require the current disk's
   `PNPDeviceID` to equal the independently validated TC22 storage PnP identity,
   require that PnP identity to remain a current bus relation of
   `USB\VID_0484&PID_5722\GEEBOON`, and repeat the serial, USB bus/interface,
   size, sector, online, writable, non-boot, and non-system checks. Disk number
   equality is diagnostic only and cannot authorize creation because Windows
   may reuse a freed number. If any identity or association differs or cannot
   be queried, close the root and fail with no destination file.
8. With that verified root handle as `OBJECT_ATTRIBUTES.RootDirectory`, call
   `NtCreateFile` for the relative leaf name `GEEBOON.GBN`. Use `FILE_CREATE`
   for atomic fail-if-present behavior, request write, delete, and synchronize
   access, and create a non-directory synchronous file. Do not resolve the
   drive letter or volume path again for destination creation.
9. Before the first package byte, query the child handle's final volume-GUID
   path. It must match both the verified root handle and the independently
   discovered volume GUID. Every failure after child creation and before the
   first package-byte attempt, including child identity lookup, stream
   construction, or source positioning, must mark only that request-created
   still-empty child for `FileDispositionInfo` deletion before close. If
   cleanup fails, report that the empty `GEEBOON.GBN` may remain. Never delete
   a pre-existing file.
10. Keep the verified root handle, the same child destination handle, and the
    same verified source handle open while writing once. Write sequentially,
    detect a short write, and never retry or reopen a station path. Buffer size
    is an implementation detail; no exact application write size is required
    to match a SCSI command. Call `Flush(true)` and close the destination, then
    close the root and source.
11. Emit one machine-readable result with a status, diagnostic phase, and
    human-readable message. JSON and the existing phase names are the selected
    implementation contract, not product architecture.
12. Map every result to exactly one semantic boundary:
    - the child proves no package-byte attempt began → not sent;
    - a package-byte attempt began but successful flush and close are unproved
      → delivery unconfirmed;
    - every package byte, flush, and close completed → delivered.

    Timeout, process loss, missing output, malformed output, or contradictory
    status is delivery unconfirmed unless the parent has positive evidence that
    the child stopped before the first package-byte attempt.
13. Python deletes only its private local temporary directory after the child
    exits. Local cleanup failure is reported separately and never changes the
    recorded station result.

The child uses the existing 600-second send timeout. The fixed script is an
in-repository constant; tests read the actual private script passed to `-File`
and compare it with that constant so a different script cannot silently become
the writer.

If the system PowerShell executable is unavailable, WIP denies its destination
creation, or pre-write validation fails, automated send stops and tells the
user to use **Save file** plus manual File Explorer copy. An exception after
writing starts is **delivery unconfirmed** because the station may already be
processing partial or complete content. The UI tells the user to check the
station display and not reconnect or retry until its state is known.

### 3. Browser wording

The browser does not ask Windows users for a password. Before a Windows send,
it says the editor will copy the firmware to the verified station. After host
completion, it says **Delivered** and directs the user to the station display.
The existing station guide remains visible.

For an error after writing starts, the browser says **Delivery unconfirmed**
instead of **Not sent**, directs the user to the station display, and does not
recommend an immediate retry.

If the browser cannot determine the server result because the request,
response, or JSON handling fails, it also says **Delivery status unknown** and
directs the user to the station display. The browser cannot safely infer that
nothing was sent after it issued the request.

In **Delivery unconfirmed** and **Delivery status unknown** states, the page
must hide or replace any general station guide that says the file was rejected
or tells the user to unplug, reconnect, or send again. It instead says to leave
the station connected, inspect its display, and avoid retrying until the device
state is known.

macOS keeps its administrator-password wording and raw-write behavior.

### 4. Windows launcher

Add `Geeboon Theme Editor.cmd`.

The launcher:

1. changes to its own directory;
2. uses `py -3` when available and otherwise `python`;
3. requires Python 3.9 or newer;
4. creates `.venv` if needed;
5. installs the existing `unicorn` and `Pillow` dependencies when they are
   missing;
6. starts `.venv\Scripts\python.exe -B geeboon_editor.py`;
7. leaves a readable error and waits for a key when setup fails.

It does not request administrator access or install system-wide packages.

## End-to-end journey

A Windows user double-clicks `Geeboon Theme Editor.cmd`. On first use, the
launcher creates `.venv`, installs Unicorn and Pillow, and opens the existing
browser editor.

The user loads firmware and customizes a theme. Every two seconds, the editor
asks the server for station status. The server runs bounded Windows discovery.
When one measured TC22 appears as the mounted `GEEBOON-MSD` volume and every
identity and geometry check passes, the send button becomes available.

The user clicks **Send to station**. The server generates the `.gbn` bytes from
the current settings once and flushes them to a private local file. It starts
one system PowerShell process. That process independently discovers the
station, checks its clean GUID root, opens and verifies the root once, creates
`GEEBOON.GBN` relative to that root without overwrite, verifies the child
handle, and streams, flushes, and closes the package.

The editor then says the package was delivered and tells the user to watch the
station. The user does not treat this message or a USB disconnect as proof.
The station must show `UPDATA SUCCESS!`; after reboot, the user checks the
theme and firmware version.

If another station appears, an old update file exists, or discovery fails, the
editor says **Not sent** with the specific reason. If a write, flush, or close
fails after bytes may have reached the device, it says **Delivery unconfirmed**
and directs the user to the station display. It does not choose another drive,
overwrite the file, retry, or claim installation.

## Failure model

| Failure | Required behavior |
|---|---|
| Polling discovery PowerShell is unavailable, times out, exits nonzero, or emits invalid JSON | Disable send and show a station-check error |
| No matching USB device | Show disconnected without an alarming error |
| More than one USB, disk, partition, or volume candidate | Disable send and require only one station |
| A label-matching unrelated drive is present | Ignore it; label alone never creates a candidate |
| Any identity, geometry, health, mount, boot/system, or write-protection field differs | Disable send and name the failed check |
| Drive letter or device changes between polling and send | Send-time discovery returns the one current valid identity or fails; the poll identity is never used for writing |
| Python polling discovery is stale or forged | Child PowerShell independently discovers every identity layer |
| Station disconnects after disk/partition discovery and another volume takes its drive letter before the volume query | The opened root's handle-derived volume maps to a different disk number; create no child and report not sent |
| Drive letter changes before the root is opened | The root handle resolves to a different GUID or disk association; close it, create no file, and report not sent |
| Drive letter changes after the root is verified | Relative child creation stays bound to the open root; it cannot follow the reassigned letter |
| Root-handle GUID lookup fails or returns an invalid path | Treat the root as unverified, create no child, and report not sent |
| Child-handle GUID lookup fails or differs | Never write; mark only the empty request-created child for handle-bound deletion |
| Child mismatch cleanup fails | Report not sent and that an empty file may remain on the verified root; never write package bytes |
| Any other operation fails after child creation but before the first package-byte attempt | Mark only the request-created empty child for deletion; if cleanup fails, report that it may remain |
| Root contains `.bin` or `.gbn` | Refuse and tell the user to reconnect |
| Destination appears after the root scan | Exclusive create fails; never overwrite |
| Local package bytes, length, or SHA-256 differ in the child | Refuse before discovery or destination creation |
| PowerShell is unavailable or WIP blocks creation | Return not sent with Save file/manual Explorer guidance |
| Child output is missing, malformed, contradictory, or times out | Return delivery unconfirmed because Python cannot prove the write phase |
| Write, `Flush(true)`, or close fails after writing starts | Return delivery unconfirmed; do not retry, delete, or claim delivery |
| Device disconnects after successful close | Continue to report delivery only; station display decides installation |
| Device disconnects before successful close after writing may have begun | Return delivery unconfirmed |
| Browser loses or cannot parse the send response | Report delivery status unknown and direct the user to the station display; do not say not sent or recommend retry |
| Dependency setup fails | Launcher keeps the error visible and exits without starting the editor |

## Hard invariants

1. The one child writer independently validates USB, disk, partition, and
   volume identity; browser-poll or Python-provided station state cannot
   authorize its write.
2. Windows send writes package bytes only through a child handle created
   relative to one open root handle after both handles resolve to the child
   process's independently discovered station volume GUID and that opened
   volume maps to exactly one partition on a current disk whose `PNPDeviceID`
   equals the validated TC22 storage identity, remains a current bus relation
   of the exact USB instance, and passes the repeated disk safety and geometry
   checks. Disk number is diagnostic only.
3. Windows send never overwrites or deletes a pre-existing file. It may delete
   only its own still-empty exclusive-create destination after any failure
   before the first package-byte attempt.
4. The child streams the exact package produced for the current editor request
   through one source handle that prevents replacement between validation and
   streaming. Length and SHA-256 are the selected correspondence checks, not
   independently required protocol fields.
5. Missing or ambiguous identity data cannot enable send.
6. A write, flush, or close failure cannot produce a success response, and an
   error after writing starts cannot be described as not sent.
7. Success requires `status=success`, `phase=close`, and exit code `0`; no
   other combination can produce delivery.
8. Host success is described as delivery, never installation.
9. macOS raw sending and Linux save-only behavior do not change.

## Acceptance criteria

1. On Windows with no station, the UI leaves **Send to station** disabled and
   shows normal connection guidance.
2. On Windows with one measured valid station, the UI enables send.
3. Every wrong or missing stable identity, association, geometry, write-safety,
   partition, or volume field keeps send disabled and shows the reason.
4. Multiple matching stations keep send disabled and ask the user to connect
   only one.
5. Child-process discovery runs even when a prior status poll succeeded; only
   the child result authorizes its write.
6. An existing `.bin` or `.gbn` prevents destination creation.
7. A successful send opens and verifies one station root, creates one
   `GEEBOON.GBN` relative to that root with fail-if-present behavior, proves
   both handles belong to the child-discovered volume GUID before writing,
   writes the exact generated package, and completes `Flush(true)` and close
   before returning delivery.
8. Destination collision or a pre-write error returns not sent. A short write,
   write error, flush error, or close error after writing starts returns
   delivery unconfirmed. Neither path retries.
9. Windows copy completion uses delivery wording and points to
   `UPDATA SUCCESS!`; it does not claim installation.
10. A browser-side failure after issuing `/send` reports delivery status
    unknown, never not sent, and no visible guide directs an immediate
    reconnect or retry.
11. macOS continues to request administrator authorization and call the
    existing raw flasher.
12. Linux remains unsupported for live send.
13. On a clean Windows machine with supported Python installed, double-clicking
    the launcher creates a private environment as needed and starts the editor.
14. On the tested Windows machine, the real editor detects the connected TC22,
    sends the authorized corrected black theme, and the station shows
    `UPDATA SUCCESS!`; after reboot, the expected theme is visible.

## Check contract

| Check | Setup and input | Pass signal | Failure proves |
|---|---|---|---|
| Shared child-validator tests | Run the validation-only child function with representative JSON plus one mutation for every identity, association, geometry, health, boot/system, write-protection, and mount property | Only the full safe association validates; destination APIs are unavailable in this mode | The actual writer can skip a safety check |
| Child count tests | Validation-only mode receives zero, one, and two USB/disk/partition/volume records | Zero is disconnected, one is valid, every ambiguity is rejected | The actual writer's count checks are not fail-closed |
| Python parser correspondence tests | Feed representative fixtures to polling parser and child validator | Polling enables only safe-looking records; the child independently rejects every unsafe mutation even if polling differs | UI can enable an impossible candidate or child safety can depend on polling implementation identity |
| Editor status tests | Mock Windows discovery outcomes | `/station` shape enables only one valid station | UI wiring can enable send incorrectly |
| Child independence test | Python poll reports a valid or fake station; child discovery returns none or mismatch | No destination open occurs | Stale Python state can authorize the writer |
| Clean-session scan binding test | Child discovers GUID root A containing an existing differently named `.gbn` | Child refuses before destination creation | The existing-package rule can be bypassed |
| Discovery reassignment test | The TC22 disk and partition are sampled, then a different FAT volume takes both the same freed disk number and drive letter before volume lookup and root open | The handle-derived volume maps to a current storage PnP identity that is not the validated TC22 bus relation, and no child is created | Discovery can treat reusable disk number and drive letter values as device identity |
| Root binding test | Discovery returns GUID A, the drive letter opens root B, and child creation is instrumented | Child creation is never called and no file exists | A stale or reassigned drive letter can authorize destination creation |
| Relative-create test | Open root A, reassign or substitute the drive-letter pathname before child creation, then create the leaf relative to the held root | The child remains on root A or the original device fails; it never appears on the substituted path | Destination creation can perform a second mutable-path lookup |
| Real relative-create and delete test | On a temporary Windows directory, call the actual root-open, `NtCreateFile(FILE_CREATE)`, child-query, and cleanup functions | The child resolves under the root, a second create fails, and handle-bound deletion removes it after close | Mocked native wiring can hide wrong flags, overwrite behavior, or missing DELETE access |
| Child-query failure test | Relative create succeeds, then child GUID lookup fails or is malformed | Writer is never called; the empty request-created file is marked for handle-bound deletion | An unverified child handle can write or leave an undisclosed file |
| Cleanup failure test | Child handle identity differs or cannot be queried, then `FileDispositionInfo` fails | No writer call; error says the empty file may remain | Cleanup failure after an unverified child can be hidden or package writing can continue |
| Complete pre-write cleanup test | After relative create, inject each failure before the first destination write, including stream construction and source repositioning | The request-created empty child is deleted; if deletion is injected to fail, the result discloses that it may remain | A not-sent result can silently leave `GEEBOON.GBN` and invalidate fallback guidance |
| Existing-package tests | Case variants of `.bin` and `.gbn` in a temporary station root | Send refuses before destination creation | The clean-session boundary can be overwritten |
| Exclusive-create test | `GEEBOON.GBN` appears before open | Send fails without changing it | A race can overwrite content |
| Local handoff test | Two distinguishable packages are sent in sequence; attempt to open the child source for write/delete while its verification/copy handle is held | Each child receives a new private path; competing write/delete is denied; destination bytes match that request | A stale, replaced, or post-hash package can be sent |
| Script correspondence test | Inspect the actual private `-File` script and change inherited `%SystemRoot%` | Script bytes equal the reviewed writer constant; executable still comes from `GetSystemDirectoryW` | A different child script or environment-substituted executable can become the writer |
| Exact-byte and flush test | Child discovery and root/child handle checks pass for known package bytes spanning multiple writes, including a forced short-write path | Destination bytes match, short writes fail, and success follows sequential completion, `Flush(true)`, and close | Delivery can be reported for different, incomplete, reordered, or unflushed bytes |
| Actual writer failure tests | Inject write, `Flush(true)`, and close failures into the real writer boundary and count destination opens and attempts | Every case after writing may have begun is delivery unconfirmed; no case retries or reopens the destination | The writer can swallow a real completion failure or retry despite a correct synthetic result mapper |
| Current-request routing test | Send two distinguishable editor requests and capture the Windows writer argument | The second call receives only the second request's generated `.gbn` | A stale export or prior request can be sent |
| Result-boundary matrix tests | Exercise proven pre-write stop, writing begun without confirmed close, complete write/flush/close, timeout, malformed output, missing output, and contradictory result | Only complete write/flush/close is delivered; only positive proof of no package-byte attempt is not sent; every indeterminate or post-write outcome is unconfirmed | Partial delivery or a contradictory child result can be reported as success or safe retry |
| WIP fallback tests | Child returns pre-create WinError 356; system PowerShell launch fails | Both are not sent with Save file/manual Explorer guidance and no retry | The fixed stopping point can be misclassified or hidden |
| Platform routing tests | Mock `sys.platform` for Darwin, Windows, and Linux | Existing Mac path, new Windows path, and unsupported Linux path are selected | One platform can silently take another platform's authority |
| Browser copy test | Inspect success, known post-write failure, and lost/malformed-response paths used by the page, including the complete visible station guide | Windows has no password prompt; success says delivered; uncertain paths say delivery unconfirmed or unknown and contain no reconnect/retry instruction | UI can make a false authorization, delivery, installation, or retry claim |
| Launcher smoke test | Run the launcher setup/start path locally on the frozen Windows candidate with existing Python and mocked/no-browser startup where practical | Private environment command reaches editor startup without elevation | Double-click support is only documented, not executable |
| Existing offline suite | Run the full repository unit suite locally on the frozen candidate, including mocked Darwin, Windows, and Linux routing | Current theme, preview, replay, and platform-routing tests pass | Windows support regressed existing behavior before remote CI is available |
| Live hardware proof and first-divergence record | Freeze and fingerprint the exact candidate and corrected-black-theme package. Start USBPcap before the button action and retain the child result and timestamps through terminal station state. Compare the candidate trace with the accepted File Explorer transfer. Record either the first different comparable SCSI or USB operation, or that no divergence exists through the comparable completed trace, including trace boundaries and truncation. Inspect the station and rebooted display | Detection enables send; the evidence identifies create/write/flush/close behavior and either the first divergence or explicit no-divergence result; station shows `UPDATA SUCCESS!`; expected theme appears after reboot | The mounted copy or editor integration fails on real hardware without evidence to locate or rule out a first divergence |

No separate architecture guard is required. The exact platform routing,
identity validation, no-overwrite behavior, and result semantics are clearer as
behavioral tests.

## Migration and compatibility

There is no stored-data migration. Existing saved themes and browser state do
not change. The Windows path is additive behind `sys.platform == "win32"`.
macOS uses its existing path, and Linux continues to return unsupported.

The first release claims only the measured TC22 Windows identity and the
repository's existing Python 3.9-or-newer requirement.

The bounded candidate must remain local and unpushed while
`Public Windows send` is `BLOCKED PENDING LIVE PROOF`. Local full-suite,
platform-routing, launcher, and hardware checks run against that frozen
candidate. Remote CI, public feature-branch push, merge, and release occur only
after the full live fixture passes. Passing that fixture is required before
this field can become `CLEAR`.

## Definition of Done: Windows station send

- The design challenge and design review permit this exact bounded candidate
  and live fixture.
- Windows discovery, send, UI wording, and launcher checks pass.
- The existing cross-platform test suite passes.
- The real Windows editor detects exactly one connected tested TC22.
- The authorized corrected black theme is sent through the real button.
- The candidate USB trace and accepted File Explorer trace are compared through
  their first divergence, or explicitly recorded as having no divergence
  through the comparable completed trace, with trace boundaries and any
  truncation retained whether the attempt passes or fails.
- The station displays `UPDATA SUCCESS!` and the user confirms the expected
  theme after reboot.
- Windows automatic send is not documented as publicly supported until that
  live fixture passes on the exact candidate.
- No candidate with Windows send enabled is pushed to a public remote, merged,
  or released while `Public Windows send` remains blocked.
- The README accurately describes tested Windows and macOS behavior and keeps
  Linux transfer unsupported.
- No Windows raw writer, administrator helper, service, installer, or unrelated
  macOS refactor is included.
