# Windows Local App Data Evidence Packet R2

## User outcome

The extracted Windows release must remain visually clean after first launch. The only user-facing entry point is `TC22 Firmware Tool.exe`; generated browser, Python, and cache data must not appear beside it.

## Exact user decisions

- `windows-local-appdata-000`: "great lets do that"
- `windows-local-appdata-001`: "no migratoin code"
- `windows-local-appdata-002`: "yes and lets rename all those support files, I dont want to use that brands name, we are not an official installer"
- `windows-local-appdata-003`: "yes and what is the cmd file? how is it different than the exe?"
- `windows-local-appdata-004`: "yes"

The complete questions, recommendations, context, and authority classifications are in `docs/windows-local-appdata-decisions.json`.

## Current behavior

- The Windows release ZIP extracts `TC22 Firmware Tool.exe` and `Support`.
- WebView2 is initialized without an explicit user-data folder, so .NET WinForms creates `TC22 Firmware Tool.exe.WebView2` beside the executable.
- `Support\Geeboon Theme Editor.cmd` creates `Support\.venv` and starts `geeboon_editor.py`.
- `geeboon_editor.py` already stores its Windows preview cache under `%LOCALAPPDATA%\tc22-firmware-tool`.
- The executable invokes the command script with `--no-browser`; the script also opens the browser editor when run without that argument.
- The release has not been published. Existing folders are test artifacts only.
- The `geeboon_*.py` modules are shared by the Windows release, macOS app and launcher, Linux launcher, command-line examples, and tests. Neutral module renames therefore require a repository-wide update rather than a Windows-only copy change.
- Earlier exploratory attempts to pass a custom Local App Data WebView2 folder through both `CoreWebView2Environment.CreateAsync` and `CreationProperties.UserDataFolder` stalled initialization on this Windows machine and were removed. The official custom-UDF mechanism remains the required platform path, but it is not yet proven in this host.

## Platform evidence

Microsoft documents that unpackaged .NET WinForms WebView2 apps default to `<exe>.WebView2` beside the executable and says that, in most cases, the host should specify a custom writable user-data folder. Microsoft also says the custom folder should be the same location used for the app's other data.

Source: <https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/user-data-folder>

## Existing capabilities

- `MainForm` owns WebView2 initialization.
- `EditorServer` owns the hidden command-script process and readiness token.
- `ProjectLocator` resolves the adjacent `Support` directory.
- The command script owns Python discovery, virtual-environment creation, dependency installation, and Python server startup.
- Python owns preview-cache placement through `cache_dir()`.
- Wrapper tests cover project discovery, command construction, readiness identity, startup failure, and process-tree cleanup.

## Boundaries

- Preserve the portable ZIP and the self-contained Windows executable.
- Preserve the Python bootstrap and updater behavior.
- Preserve the raw-device elevation boundary.
- Preserve hardware/vendor identifiers, firmware parsing, links, and UI content where the vendor name is factual.
- Rename only the project's support-file and Python-module names that imply an official vendor installer.
- Do not add migration, an installer, MSIX, auto-update, bundled Python, or code signing.
- Do not delete old test profiles or virtual environments automatically.

## Failure evidence

- First launch creates `TC22 Firmware Tool.exe.WebView2` in the extracted folder.
- The old support command name looks like a second user-facing application.
- A custom WebView2 folder must be configured before WebView2 initializes. A late move cannot preserve an active profile safely.
- If the official custom-UDF initialization still stalls, implementation must stop and return to the storage design rather than silently using the default folder.
- A missing or unwritable Local App Data path must produce a visible startup failure rather than falling back to the release directory.

## Required observable results

- First launch creates `%LOCALAPPDATA%\TC22 Firmware Tool\WebView2`.
- Windows Python launch creates `%LOCALAPPDATA%\TC22 Firmware Tool\Python`, not `Support\.venv`.
- Windows preview caching uses `%LOCALAPPDATA%\TC22 Firmware Tool\Cache`.
- The extracted release folder gains no `.WebView2`, `.venv`, cache, or other generated runtime directory after launch.
- The release contains `Support\start-editor.cmd` and neutral `tc22_*` support names.
- `TC22 Firmware Tool.exe` remains the only user-facing launch instruction.
- macOS, Linux, Windows, tests, and documented command-line entry points all use the neutral module names without retaining branded compatibility shims.
