# Windows guided File Explorer transfer work order

Status: `REVIEWED`
Revision: `windows-guided-transfer-design-r1`
Lane: `CRITICAL`
Decision record: `windows-support-decisions-r3`
Evidence packet: `windows-guided-transfer-evidence-r1`
Reframe status: `CLEAR`

## Objective

Replace the failed Windows automatic writer with a one-click preparation action
that verifies the TC22 and opens the generated package and station volume in
File Explorer for the user to complete the proven drag-and-drop transfer.

## Non-goals

- Do not automatically copy, move, rename, delete, or create a file on the
  Windows station.
- Do not reproduce File Explorer's filesystem write order in application code.
- Do not add a driver, service, privileged helper, raw disk writer, shell
  extension, installer, or general removable-drive framework.
- Do not change the working macOS automatic writer.
- Do not add Linux live transfer.
- Do not claim delivery or installation from folder opening, USB
  disconnection, or host-side observation.
- Do not support unmeasured Geeboon models or bootloader identities.

## Why this is critical

The package installs firmware. The previous Windows writer partially wrote the
station before the device stopped responding. The replacement must make it
impossible for the application to repeat that write while still giving the
user a short route through the one Windows writer that succeeded in live
captures: File Explorer.

The trusted application may build a package, read station identity, stage a
local file, and open folders. Only the user may authorize the final transfer by
dragging the file in File Explorer. Browser input or application code must not
turn the preparation action into a station write.

### Rollback

If staging, discovery, Explorer launch, or the user-facing state is unreliable,
Windows returns to **Save file** only. The `/station` endpoint may continue
read-only detection. macOS remains unchanged.

### Fail-closed evidence

Tests must prove that the Windows button path never calls the removed automatic
writer and never opens a station file for writing. Missing, ambiguous, dirty,
or unhealthy click-time station state must prevent folder opening and return a
clear preparation error. No Windows preparation result may use `Delivered`.
The preparation test boundary must reject create, write, delete, rename, and
copy operations whose target is the station root.

## Constraint provenance

| Constraint | Provenance | Protected outcome | Revisit condition |
|---|---|---|---|
| No automatic Windows station write | Failed live fixture and public-tool safety decision | Prevent another partial firmware write through unproved filesystem ordering | A documented Windows API is live-proved to preserve both exact volume identity and the station's accepted write lifecycle |
| File Explorer owns the final copy | Successful stock and corrected-theme captures; user approved a guided drag | Use the only Windows transfer path proved on this hardware | A different bounded path completes repeated live fixtures with equivalent trace and installation evidence |
| Verify one exact TC22 before opening folders | Existing measured discovery contract | Do not guide the user toward an unrelated removable drive | Additional supported hardware is measured and added explicitly |
| Refuse a station root containing `.bin` or `.gbn` | Existing user safety decision | Avoid mixing a new package with unknown or partial update content | Hardware evidence establishes a safe retained-package workflow |
| Installation authority remains the station display | Existing acceptance decision | Avoid false success from host behavior | The device gains a separate reliable installation-status channel |
| Local staging may replace only the tool's own file | User approved automatic preparation, not arbitrary local overwrite | Preserve unrelated local files | The product adopts a user-selected staging location with explicit overwrite handling |
| Platform wording differs | User approved **Open transfer folders** on Windows | State the action the platform actually performs | Windows gains a proved automatic writer |

## Reframe gate

Implementation stops and returns here if:

- opening Explorer requires writing any station file;
- a reliable clean-root check cannot be performed without mutation;
- the staged package cannot remain available long enough for the user to drag
  it;
- Windows cannot open both locations with built-in, non-privileged behavior;
- the proposed flow implies delivery or installation before the user acts;
- another mechanism is added mainly to imitate or automate the final drag;
- preparation would launch any child other than the existing fixed read-only
  discovery PowerShell child and the two fixed Explorer views;
- the discovery child accepts request data or gains any station mutation
  operation.

Current status is `CLEAR`. The two-pass independent constraint challenge ended
`CONTINUE`, and Claude Opus plus GPT Terra completed the bounded design review
with no remaining material findings.

1. **Previously blocked outcome:** Windows users need a short, reliable path from the
   editor to the station.
2. **Triggering constraint:** application-owned Windows writes did not preserve
   the filesystem order accepted by the station.
3. **Invariant at risk:** the application must not partially write firmware or
   write package bytes to a replacement removable drive.
4. **Simplest design without automatic writing:** prepare the package locally,
   open both locations, and let the user drag it with File Explorer.
5. **Smaller trusted surface:** this removes the native writer and its
   PowerShell/C# mutation code; it adds only local staging and Explorer launch.

Implementation may proceed only for this reviewed revision.

## Reuse contract

The browser remains the owner of the current theme settings. The existing
`apply_edits` and `make_gbn` path builds one package. **Save file**, macOS
**Send to station**, and Windows preparation use those same bytes.

`geeboon_windows.discover()` remains the read-only owner of Windows USB,
storage, disk, partition, and volume identity. It returns the current drive
letter only after exact measured validation.

The existing local HTTP server remains the connection between the page and the
platform action. The existing `/station` response gains an action value so the
page can show **Send to station** on macOS, **Open transfer folders** on
Windows, and save-only guidance elsewhere.

The failed automatic Windows writer and its native mutation bindings are
removed rather than left dormant.

## Data flow

1. The user connects one TC22 and waits for `USB ON`.
2. `/station` uses `geeboon_windows.discover()` and reports that the Windows
   preparation action is ready.
3. The page labels the primary button **Open transfer folders**.
4. The user clicks it. Before parsing the new settings or building a package,
   the server removes only its own earlier staged `GEEBOON.GBN`. If removal
   fails, preparation stops, opens nothing, and explicitly says the old staged
   package remains stale and must not be dragged. It tells the user to close
   any application using that file before trying again.
5. The server builds `GEEBOON.GBN` from the current editor state. If package
   construction fails, no staged package exists and no folder opens.
6. Windows discovery runs again through the existing fixed read-only
   PowerShell script. The script accepts no browser/request input and contains
   no station create, write, delete, rename, or copy operation. Preparation
   fails unless exactly one
   measured TC22 is healthy, writable, and mounted.
7. The server reads the current station root through the discovery-returned
   volume GUID. It fails if any `.bin` or `.gbn` entry exists. It does not
   create, change, or delete a station entry.
8. The server writes and flushes a non-transfer partial name in a server-owned
   temporary directory. It repeats strict discovery, requires the complete
   USB/disk/volume identity to match, and checks the volume-GUID root again.
   Only then does it atomically publish the fixed name `GEEBOON.GBN`. No
   filename comes from the browser request. If the write or cleanup fails, the
   result explicitly says any remaining file is stale and must not be dragged.
   The directory lives until the server exits.
9. After final validation, the server opens exactly two Explorer views. Windows
   ShellExecute opens the destination by validated volume GUID; direct system
   `explorer.exe /select,<server-owned staged path>` opens the source. It
   launches no file, command interpreter, copy tool, or request-provided path.
   Windows may present the two Explorer views as windows or tabs.
10. The page says: “Drag the selected `GEEBOON.GBN` into the `GEEBOON-MSD`
   window, then watch the station display.”
11. The user performs the drag. File Explorer owns the station write.
12. The page explains that only `UPDATA SUCCESS!` followed by the expected
    rebooted theme proves installation.

## Failure model

- **No or ambiguous station:** do not stage or open folders; keep the button
  disabled or report the exact discovery problem. The earlier staged package
  was already removed at the start of this attempt.
- **Package construction fails:** no staged package exists and no folder opens.
- **Station state at the click:** repeat discovery and stop unless exactly one
  healthy, writable, mounted TC22 is present. The earlier staged package was
  already removed.
- **Existing update package:** open nothing and tell the user to reconnect for
  a clean update session. The earlier staged package was already removed.
- **Earlier staged package cannot be removed:** open nothing and tell the user
  that the old staged package remains stale and must not be dragged. Tell them
  to close any application using it before trying again. Do not claim that the
  old file became unavailable.
- **Local staging fails:** remove the tool's own staged file, open nothing, and
  report the error so an older selected package cannot be mistaken for the
  current one. If cleanup is blocked, explicitly identify the remaining partial
  file as stale and say not to drag it.
- **One Explorer launch fails:** report which location could not be opened and
  keep **Save file** available. Never call this delivery.
- **Station disconnects after folders open:** the user sees the destination
  disappear or fail. The application does not retry or redirect the copy.
- **User drags to another location:** this is a visible user File Explorer
  action, not an application-authorized station write.
- **Copy or installation fails:** the station display remains the authority;
  the page provides recovery guidance without claiming success.

## Hard invariants

1. Windows application code never opens a station file for writing.
2. Windows preparation uses the exact package bytes returned by `make_gbn`.
3. Only one exact, healthy, writable, mounted TC22 can enable preparation.
4. A station root containing `.bin` or `.gbn` blocks preparation.
5. Local staging changes only the server-owned temporary package.
6. Windows UI never uses `Delivered` for preparation.
7. macOS transfer behavior and wording remain unchanged.
8. The rebased Linux automatic-transfer behavior remains unchanged.
9. Windows preparation may start only the existing fixed read-only discovery
   PowerShell child followed by the two fixed Explorer views. Discovery accepts
   no request input. The destination uses Windows ShellExecute only with the
   validated volume GUID; the source uses fixed system Explorer with no shell
   or request-provided path.
10. During Windows preparation, create, write, delete, rename, and copy
    operations may target only the server-owned staging directory, never the
    station root.

## Acceptance criteria and check contract

| Acceptance criterion | Deterministic check |
|---|---|
| Windows shows **Open transfer folders** and macOS shows **Send to station** | Browser test supplies each `/station.action` value and asserts the exact label and guidance |
| The exact current package is staged locally | Unit test calls preparation with known bytes and compares the staged file byte for byte |
| One clean measured TC22 opens both locations | Windows-focused tests assert two identical strict discoveries, one destination ShellExecute of the validated volume GUID, and one source `explorer.exe /select,<staged path>` launch. A separate discovery-script assertion rejects request inputs and station mutation commands |
| Dirty station roots are refused | Unit test creates `.bin` and `.gbn` fixtures and asserts no Explorer process starts |
| Missing or unhealthy stations fail before folder opening | Unit tests make click-time discovery fail and assert no Explorer launch |
| A failed re-preparation never silently reuses an older or partial package | Unit tests start with an earlier staged file, then independently fail package construction, discovery, the dirty-root check, and staging. When cleanup succeeds, every case asserts the stale or partial file is absent and no Explorer process starts. When invalidation or partial-file cleanup fails, the file may remain, but the result must explicitly name it as stale, say not to drag it, and start no new Explorer process |
| Windows code cannot automatically write the station | Behavioral tests wrap filesystem mutation entry points and fail any create, write, delete, rename, or copy target under the station root across success and every preparation failure path. The process test separately limits children to fixed discovery plus the two Explorer views. Remove the automatic writer and retain a source-level no-writer assertion as a secondary ratchet |
| Preparation is never reported as delivery | Browser test asserts the prepared message and rejects `Delivered` in the Windows branch |
| macOS remains unchanged | Existing macOS routing and result tests continue to pass |
| The real Windows flow is usable | Live test loads a known package, clicks **Open transfer folders**, visually confirms the selected package and `GEEBOON-MSD` locations, manually drags once, and requires `UPDATA SUCCESS!`, the reboot, and the expected theme |

The source-level assertion is a narrow removal ratchet. Behavioral tests remain
the primary proof.

## Migration

Remove the unproved automatic Windows writer, its result matrix, its native
write bindings, and tests that authorize station mutation. Keep the discovery
types, read-only PowerShell discovery, and measured identity tests.

Update the Windows UI and README from automatic send language to guided File
Explorer language. Preserve the failed writer design and evidence as historical
records.

## Definition of Done — Windows guided File Explorer transfer

- The reviewed work order has `Reframe status: CLEAR`.
- Windows application code contains no automatic station writer.
- One clean TC22 enables **Open transfer folders**.
- One click stages the exact package and opens both Explorer locations.
- The page clearly requires a manual drag and never claims delivery.
- Dirty, missing, ambiguous, or unhealthy station state opens no transfer
  folders.
- Targeted and full existing tests pass.
- A live Windows run proves the folders, manual Explorer copy, station success
  display, reboot, and expected theme.
- Documentation describes Windows as guided manual transfer, macOS as
  automatic transfer, and Linux as save-only.
