# Windows Local App Data Constraint Challenge R2

## Pass 1 evidence

- Evidence packet: `docs/windows-local-appdata-evidence-r2.md`
- Decision record: `docs/windows-local-appdata-decisions.json`
- Challenger context: fresh and read-only; proposal withheld
- Verdict: `NARROW`

## Minimum design

1. Rename the shared project support files from `geeboon_*` to `tc22_*`, rename the editor HTML, and rename the internal Windows bootstrap to `start-editor.cmd`. Update macOS, Linux, Windows, tests, current documentation, and packaging together. Add no compatibility shims because there is no published release.
2. Keep each existing state owner responsible for its path:
   - WinForms configures WebView2 under `%LOCALAPPDATA%\TC22 Firmware Tool\WebView2`.
   - `start-editor.cmd` creates the Python environment under `%LOCALAPPDATA%\TC22 Firmware Tool\Python`.
   - Python writes preview cache under `%LOCALAPPDATA%\TC22 Firmware Tool\Cache`.
3. Prevent Python bytecode from creating `Support\__pycache__`.
4. Preserve the command bootstrap, raw-device elevation, portable ZIP, and factual vendor identifiers.
5. Add no migration, installer, MSIX, auto-update, bundled Python, signing, shared configuration service, lock, or profile cleanup.

## Highest-leverage assumptions

1. The official WebView2 custom user-data-folder API can initialize successfully on this host despite earlier stalled exploratory attempts.
2. The unpublished repository has no supported external importers that require the old Python module names.
3. The normal editor and its elevated raw-writer child inherit the intended per-user environment without writing generated files into `Support`.

## Reverse-trace gaps

- A fresh-extraction before/after inventory must prove that no writer beyond WebView2, Python environment setup, cache, or bytecode dirties the release.
- The elevated writer must be observed or traced to confirm it does not create support-folder artifacts.
- Current docs and launchers across all three operating systems must be searched for old module names.

## Gate

The exact next action is a time-limited diagnostic probe using the official WebView2 custom user-data-folder API. It passes only if the editor loads, `%LOCALAPPDATA%\TC22 Firmware Tool\WebView2` is used, and no `<exe>.WebView2` folder appears beside the executable.

If that probe stalls or fails, storage implementation stops and the work order returns to design. The neutral rename remains independently permitted.

## Security and authority

No untrusted actor or new privilege is introduced. Local App Data is per-user storage already controlled by the user. The existing elevated raw-device writer remains the only privilege boundary. No external policy is evidenced.

## Pass 2 proposal challenge

- Proposal: `docs/windows-local-appdata-design.md`
- Verdict before correction: `NARROW`
- Design-review gate before correction: closed

The challenger required five corrections:

1. Name one WebView2 probe mechanism, a fresh extraction, and a fixed timeout.
2. Resolve the bytecode contradiction and cover the elevated Python writer
   without relying on environment inheritance.
3. Limit the clean-release invariant to application-generated files, save test
   output outside the release, and include the updater writer.
4. Test the C# path builder through an injected base folder rather than adding
   a configurable runtime root or assuming `%LOCALAPPDATA%` redirects the
   known-folder API.
5. Gate only WebView2 storage; admit the independently authorized rename,
   Python environment, cache, and bytecode changes.

The work order now specifies only
`CoreWebView2CreationProperties.UserDataFolder`, a fresh extraction, and a
60-second readiness timeout. Every Python invocation, including the elevated
writer target, must use `-B`. The inventory covers editor, external save
target, updater preparation, and shutdown. Owner-specific path checks replace
the overbroad runtime fixture. Only WebView2 storage returns to design if the
probe fails.

Focused reconciliation is still required before normal design review. No full
re-challenge is required unless an actor, operation, or privilege changes.

## Focused reconciliation

Verdict: `CONTINUE`

The six material corrections passed reconciliation. Two final wording fixes
were applied:

- Bytecode is prohibited in the release tree, not in the Local App Data Python
  environment where package installation may legitimately compile `.pyc`
  files.
- A failed WebView2 probe blocks only WebView2 storage; the rename, Python
  environment, cache, and release-tree bytecode work remain admitted.

The normal design-review gate is open. No actor, operation, privilege, or
external policy changed. Deliberate owner grants remain allowed, and the
existing raw-device elevation boundary remains the only retained security
control.

## Dual design review round 1

Both reviewer families completed the static design review and applied the
architecture/scope lens.

- One shared material finding: the release inventory named a no-hardware
  updater fixture that does not exist and cannot drive the packaged process.
- One bounded probe finding: a cold Python dependency install could consume
  the 60-second WebView2 timeout and be misclassified as a WebView2 failure.
- One failure-contract finding: preview caching is intentionally best-effort,
  so the work order must not promise a startup error for an unwritable Cache
  directory.

The work order now:

- pre-provisions the Local App Data Python environment before timing the exact
  fresh-extraction WebView2 probe;
- exercises the packaged `/prepare` no-station path, pairs it with the existing
  successful staging unit test, and statically covers normal and elevated
  Python invocations;
- preserves best-effort caching while proving the Cache path and prohibiting a
  release-tree fallback.

Round 2 is limited to these finding resolutions and their directly affected
contracts.

## Dual design review round 2

Both reviewer families completed fix verification. They confirmed the probe
timing correction and agreed on two remaining contract defects:

1. The no-station **Open transfer folders** action is unreachable because the
   packaged UI disables the action without a connected station.
2. The hard failure invariant still included Cache even though cache writes are
   intentionally best-effort.

The work order now uses the exact release for startup, repeated packaged
discovery polls, preview, external save, and shutdown inventory. Existing
successful and no-station updater tests cover staging behavior, while the
static invocation check covers normal and elevated Python writers. The hard
failure invariant now applies only to startup-critical WebView2 and Python
locations; Cache degrades without caching and may not fall back to the release
tree.

Round 3 is resolution-only for these two findings.

## Dual design review round 3

Both reviewer families completed the resolution-only review and cleared the
unreachable UI action and Cache invariant findings. One reviewer identified a
final reference error: the existing no-station test covers discovery, not
`prepare_transfer` itself. The acceptance text now accurately pairs:

- the successful `prepare_transfer` test for staging;
- the no-station discovery test for the failure that precedes staging;
- the static `-B` check for normal and elevated Python writers.

This correction changes no actor, operation, privilege, component, or
acceptance property. The dual design-review gate is passed with no remaining
material finding.

## WebView2 host probe

Verdict: `PASS`

The exact executable from a fresh release ZIP extraction reached editor
readiness within the 60-second bound. WebView2's running command line contained:

```text
--user-data-dir="C:\Users\dfrysinger\AppData\Local\TC22 Firmware Tool\WebView2\EBWebView"
```

No adjacent `.WebView2` directory or other generated item appeared in the
extracted release tree. The reframe gate is `CLEAR`.
