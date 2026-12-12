# Windows Local App Data and Neutral Support Names

Status: Reviewed
Lane: Systemic
Decision record: `docs/windows-local-appdata-decisions.json`
Evidence packet: `docs/windows-local-appdata-evidence-r2.md`
Constraint challenge: `docs/windows-local-appdata-constraint-r2.md`

## Objective

Keep the extracted Windows release clean after every launch by placing all generated runtime data under `%LOCALAPPDATA%\TC22 Firmware Tool`, while replacing support-file names that imply an official vendor installer with neutral TC22 names.

## Non-goals

- Do not add migration or delete old `.WebView2`, `.venv`, or cache folders.
- Do not add an installer, MSIX, auto-update, bundled Python, or code signing.
- Do not move Python bootstrap logic into C#.
- Do not change firmware parsing, device identity, raw-device elevation, update behavior, vendor links, or factual vendor names in the UI and protocol.
- Do not add compatibility shims for old Python module names; there is no published release.
- Do not add a configurable data root, shared path service, lock, single-instance mechanism, or runtime stall watchdog.

## Lane

This is systemic because it changes persistent state locations and renames shared modules used by Windows, macOS, Linux, tests, and documented command-line entry points. It is not critical: authority, elevation, authentication, and device-write policy remain unchanged.

## Constraint provenance

| Constraint | Provenance | Protects | Revisit when |
|---|---|---|---|
| The portable ZIP remains supported. | User approved the ZIP-first recommendation; no installer was requested. | Current download-and-extract journey. | The user chooses an installer or Store release. |
| Generated Windows data uses `%LOCALAPPDATA%\TC22 Firmware Tool`. | User decision `windows-local-appdata-000`; Microsoft WebView2 guidance. | A clean release folder and writable per-user state. | Platform proof shows the path cannot initialize reliably. |
| No migration is implemented. | Exact user answer: `"no migratoin code"`; no public release exists. | Bounded implementation and no profile-lock/move failure path. | A released version creates supported state that must be preserved. |
| The command bootstrap remains internal. | User decision `windows-local-appdata-004`. | Proven Python setup and error-reporting boundary. | The bootstrap itself becomes a user-visible reliability problem. |
| Shared support modules use neutral `tc22_` names. | User decisions `windows-local-appdata-002` and `003`. | Avoids implying an official vendor installer. | The project receives official vendor ownership or naming direction. |
| Factual vendor identifiers remain. | Existing firmware/device contracts and the user's scope was support-file naming. | Hardware recognition, recovery links, and protocol correctness. | Vendor identifiers or supported hardware change. |
| Raw-device elevation is unchanged. | Existing reviewed Windows support design and proven updater path. | Least-privilege device writing. | Storage work reaches the elevated operation or its authority. |
| Custom WebView2 initialization is probe-gated. | Earlier custom-folder experiments stalled; Microsoft documents custom UDF as the correct mechanism. | Avoids shipping a clean-folder fix that prevents app startup. | The bounded probe passes or fails on the exact candidate. |

## Reframe gate

Status: `CLEAR`

The WebView2 storage action is limited to one diagnostic probe using only
`CoreWebView2CreationProperties.UserDataFolder`; the probe must not also create
or pass a `CoreWebView2Environment`. It runs from a fresh extraction after the
Python storage check has pre-provisioned the environment under the intended
Local App Data root, so dependency download time is outside the probe. The
exact extracted executable then has a 60-second editor-readiness timeout. A
successful probe changes this status to `CLEAR`. A stall, startup failure,
wrong profile location, or adjacent `<exe>.WebView2` folder changes it to
`OPEN` and stops WebView2 storage implementation.

The exact fresh-extraction candidate passed: editor readiness completed within
60 seconds, the WebView2 child process used
`%LOCALAPPDATA%\TC22 Firmware Tool\WebView2\EBWebView`, and the extracted
release tree remained unchanged.

The neutral rename, Python environment, cache, and bytecode changes do not
depend on the probe and remain admitted. If the gate opens, only WebView2
storage returns to design.

If the gate opens:

1. Blocked outcome: the release folder cannot stay clean without breaking startup.
2. Blocking constraint: unpackaged WebView2 requires a writable user-data folder, while the tested custom path does not initialize.
3. Invariant at risk: the desktop app must start and load its own editor.
4. Simplest design without the constraint: keep the default WebView2 folder and hide or document it, or move to an installed/package model.
5. Fewer trusted components: keeping the default folder has fewer components; an installer is a larger product decision.

## Reuse contract

- `MainForm` remains the owner of WebView2 creation and sets only
  `CoreWebView2CreationProperties.UserDataFolder` before initialization.
- `EditorServer` remains the owner of the hidden bootstrap process and launch-token readiness check.
- `start-editor.cmd` remains the owner of Python discovery, virtual-environment creation, dependency installation, and server startup.
- Python `cache_dir()` remains the owner of preview-cache placement.
- `ProjectLocator` continues to find the adjacent `Support` directory, using `start-editor.cmd` and `tc22_editor.py` as its release markers.
- Existing native startup-error handling reports missing or unwritable Local App Data paths. No fallback writes beside the executable.

No new runtime service or shared configuration layer is required. Each language derives the same fixed per-user root from its platform API or `%LOCALAPPDATA%`.

## Data flow

1. A user extracts the release and opens `Unofficial TC22 Firmware Tool.exe`.
2. `MainForm` resolves `%LOCALAPPDATA%\TC22 Firmware Tool\WebView2`, assigns it
   to `CoreWebView2CreationProperties.UserDataFolder`, and initializes the
   control normally. It does not also create or pass a
   `CoreWebView2Environment`.
3. `EditorServer` locates `Support\start-editor.cmd` and starts it hidden with `--no-browser`, the fixed loopback port, and the per-launch token.
4. `start-editor.cmd` resolves `%LOCALAPPDATA%\TC22 Firmware Tool\Python`,
   creates the virtual environment there when missing, installs Pillow and
   Unicorn there, and launches `tc22_editor.py` with `-B`.
5. `tc22_editor.py` and its modules use `%LOCALAPPDATA%\TC22 Firmware Tool\Cache` for preview cache.
6. Every Python subprocess target, including the elevated raw-device writer,
   is invoked with `-B`, so imports never create bytecode in `Support`.
7. The existing launch-token response proves that the embedded editor belongs to this process. The user sees the unchanged editor and updater.
8. Closing the window kills the existing owned process tree. Local App Data persists for the next launch.

## Neutral rename map

| Current | New |
|---|---|
| `Geeboon Theme Editor.cmd` | `start-editor.cmd` |
| `Geeboon Theme Editor.command` | `TC22 Theme Editor.command` |
| `geeboon_editor.py` | `tc22_editor.py` |
| `geeboon_editor.html` | `tc22_editor.html` |
| `geeboon_flash.py` | `tc22_flash.py` |
| `geeboon_layout.py` | `tc22_layout.py` |
| `geeboon_preview.py` | `tc22_preview.py` |
| `geeboon_replay_image.py` | `tc22_replay_image.py` |
| `geeboon_theme.py` | `tc22_theme.py` |
| `geeboon_windows.py` | `tc22_windows.py` |

All imports, subprocess targets, macOS/Linux launchers, app builders, tests, current README examples, package lists, and project markers move in the same change.

## Failure model

- Missing Local App Data: startup fails visibly; no release-directory fallback.
- Unwritable WebView2 folder: WebView2 initialization error appears on the native error surface.
- Unwritable Python folder: the bootstrap exits non-zero and existing
  captured-output handling reports the cause.
- Unwritable cache folder: preview generation continues without caching, and
  no fallback write occurs in the release tree.
- WebView2 custom path stalls: the probe times out, opens the reframe gate,
  and blocks WebView2 storage implementation; rename, Python environment,
  cache, and bytecode work continue.
- Incomplete rename: imports, launchers, or packaging fail deterministically; repository search and platform tests catch remaining old names.
- Python bytecode writes beside support files: fresh-extraction inventory fails.
- Concurrent WebView2 use: WebView2 owns its profile lock behavior; no new lock is added.

## Migration and rollback

There is no migration. Existing test folders remain untouched and may be deleted manually while the app is closed.

Rollback reverts the source commit. The old release again uses adjacent `.WebView2` and `.venv` folders. New Local App Data folders can remain safely because the old version does not depend on them. No firmware or station state is stored there.

## Hard invariants

1. A fresh extracted release contains only `Unofficial TC22 Firmware Tool.exe` and
   `Support` at its visible root, and the application adds no generated item to
   the release tree.
2. Generated WebView2, Python environment, and preview-cache data are under
   `%LOCALAPPDATA%\TC22 Firmware Tool`; Python writes no bytecode in the
   release tree.
3. `Unofficial TC22 Firmware Tool.exe` is the only user-facing Windows launch instruction.
4. No shipped support filename or Python module filename uses the `geeboon_` prefix or the branded Windows command name.
5. Factual device, firmware, drive, website, and protocol identifiers remain unchanged.
6. The main process remains unelevated; only the existing raw-device writer elevation path may request administrator permission.
7. An unwritable startup-critical WebView2 or Python location fails visibly
   and never falls back to the release directory. An unwritable Cache location
   degrades to no caching and never writes to the release tree.

## Acceptance criteria and check contract

| Acceptance criterion | Check | Expected failure signal | Why it proves the contract |
|---|---|---|---|
| Custom WebView2 data works on this host. | After the Python storage check pre-provisions its Local App Data environment, launch the exact executable from a fresh extraction, set only `CoreWebView2CreationProperties.UserDataFolder`, and require editor readiness within 60 seconds. | Timeout, native startup error, wrong `Environment.UserDataFolder`, or adjacent `.WebView2`. | Exercises the single mechanism that will ship without misclassifying first-run dependency installation as a WebView2 stall. |
| Release tree stays clean. | Record a recursive inventory before first launch, after editor readiness and repeated packaged `/station` discovery polls, after loading and saving a theme to a temporary directory outside the release, and after normal close. Pair that exact-release inventory with the existing successful `prepare_transfer` test, the existing no-station discovery test, and the static `-B` check for every normal and elevated Python invocation. | Any application-generated item appears in the release tree, packaged discovery fails, updater staging tests fail, or an invocation lacks `-B`. | The exact release exercises startup, discovery, preview, save, and shutdown; the successful updater test covers staging, the no-station test covers the discovery failure that precedes staging, and the invocation check covers the elevated Python writer without requiring hardware or an unreachable UI action. |
| WebView2 uses Local App Data. | Query `CoreWebView2.Environment.UserDataFolder` in a wrapper test or proof-only runtime observation. | Path differs from `%LOCALAPPDATA%\TC22 Firmware Tool\WebView2`. | Checks the actual loaded environment, not only configured text. |
| Python environment uses Local App Data. | Launch with a temporary `LOCALAPPDATA`; assert the created interpreter path and absence of `Support\.venv`. | Wrong path, missing environment, or adjacent `.venv`. | Exercises the bootstrap owner. |
| Cache uses Local App Data. | Python tests with a patched Windows environment call `cache_dir()` and exercise an unwritable Cache directory. | Returned path is not `<root>\Cache`, preview generation fails solely because caching is unavailable, or a fallback write appears in the release tree. | Directly checks the Python state owner and preserves the existing best-effort cache behavior without permitting an adjacent fallback. |
| No bytecode dirties Support. | Verify every Python invocation, including the elevated writer target, uses `-B`; then run/import all reachable modules and inventory Support. | An invocation lacks `-B`, or `__pycache__`/`.pyc` exists under Support. | Covers both normal and elevated Python processes without relying on environment inheritance. |
| Neutral names are complete. | Search tracked runtime files, imports, launchers, tests, and current docs for old module and launcher names. | Old executable support name or `geeboon_` module reference remains. | Protects the naming decision across all callers. |
| Cross-platform entry points remain valid. | Existing Python suite, existing launcher checks, repository search, and Windows wrapper tests. | Import, path, or command construction failure. | Covers the shared-module rename blast radius without adding a new checking framework. |
| Startup failures remain visible. | Unit-test the C# path builder with an injected base folder; run the script with missing or unwritable `LOCALAPPDATA` fixtures; test Python's path result separately. | The path builder returns the wrong location, the bootstrap hangs or succeeds incorrectly, Python resolves a fallback location, or anything writes beside the executable. | Proves owner-specific path behavior and no fallback without treating optional cache writes as startup-critical or adding a configurable runtime data root. |
| Updater authority is unchanged. | Existing Windows transfer tests and process/elevation trace. | Main wrapper elevated or raw writer bypassed. | Protects the existing least-privilege boundary. |

No guard must precede the WebView2 probe. Tests and rename checks are added with implementation.

## Definition of Done: Windows Local App Data Cutover

- The single-mechanism custom-WebView2 probe passes and the reframe status is
  `CLEAR`.
- All neutral renames are complete across Windows, macOS, Linux, tests, packaging, and current documentation.
- The exact release ZIP passes a fresh first-run inventory with no generated root or Support artifacts.
- WebView2, Python, and cache locations are observed under
  `%LOCALAPPDATA%\TC22 Firmware Tool`, and no Python bytecode is written in the
  release tree.
- Existing editor, save, updater, startup-error, and process-cleanup behavior remains proven.
- The complete implementation passes dual review with no material findings.
- The reviewed commit is pushed to `main`.
