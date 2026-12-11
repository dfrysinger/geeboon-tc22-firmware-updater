# Windows guided transfer — constraint challenge, pass 1

Revision: `windows-guided-transfer-constraint-challenge-r1`
Input: `windows-guided-transfer-evidence-r1` (sealed packet only; the proposed
design and implementation were not read)
Pass-1 decision: **CONTINUE** (for the minimum design below, not for anything added to it)
Pass-2 decision: **NARROW**, then **CONTINUE** at closure. The reconciliations after dual review and after the denied-invalidation narrowing are also **CONTINUE**; see the last final gate.

## User job, caller, observable result

- **Job:** install a firmware package customized in the browser editor onto a
  TC22 from Windows by the shortest reliable route.
- **Supported caller:** a public Windows user, possibly non-technical, who opened
  the editor with the no-terminal launcher. The TC22 is in USB update mode.
- **Observable result:** the user sees the staged package and the station volume
  together, drags the package onto the station, and the **station display**
  reports installation. The tool never claims success.
- **Authority:** `windows-support-decisions-r3`. The user said they want "a public
  open source tool for anyone to use", asked to "make it as easy as possible,
  like could the button open both containing folders so its easy to drag", and
  approved honest wording ("yes") and the guided flow ("ok lets try it!"). These
  rules also still apply: no overwrite, the display is the authority, macOS stays
  unchanged, and Linux stays save-only.

## Minimum justified design

All of it uses capabilities the packet says already exist.

1. **Stage the package.** The Windows action writes the same `.gbn` bytes the
   editor already builds for **Save file** to a local staging location that the
   tool owns. It may replace its own earlier staged file. There is one writer.
2. **Open two Explorer windows.** Open Explorer at the staged file, ideally with
   the file selected. If existing discovery resolves exactly one TC22 mounted
   volume, also open Explorer at that volume's root. If it finds none or more
   than one, open only the local window and tell the user to connect or
   disconnect devices. Do not guess which drive is the station.
3. **Use honest wording.** Tell the user to drag the file to the station window
   and watch the station display. Do not say "sent", "installed", or "done"
   because of the window opening, a host copy, or the USB disappearing.
4. **Leave the station to the user.** The tool performs no write, delete, or
   overwrite on the station volume. The user's Explorer copy is the only writer
   there. This is the path that installed both stock firmware and a corrected
   custom theme.

Nothing else is required: no driver, service, administrator helper, raw or
identity-bound writer, installer, post-copy monitor, or locking.

## High-leverage assumptions and reverse-trace gaps (≤3)

1. **Indirect automatic write (the boundary most at risk).** Calling the shell
   copy engine from the tool would be another form of the denied capability.
   That includes `IFileOperation`, `SHFileOperation`, `Copy-Item`, `robocopy`,
   and scripted drag/drop. Doing it "through Explorer" does not change the fact
   that the tool chose the write timing and order. The measured failure came
   from the tool's own write order, at LBA `0x74`→`0x94`. **Keep denied.** Only
   the user's own gesture may copy. An "open folders" action that also copies is
   out of scope.
2. **Staged filename and extension correspondence.** The packet proves an
   Explorer copy installs firmware. It does not record which filename or
   extension the station accepted for the custom theme. The staged file must use
   the same name convention as the bytes and file in the accepted Explorer trace
   (`docs/windows-support-evidence.md`). This is a fact lookup, not new
   mechanism. If the name does not match, the station may ignore the file even
   though the user saw "success" on the host.
3. **No-overwrite rule under a user-driven copy.** The earlier refusal governed
   **tool** writes. With no tool writes, the tool already satisfies it by
   design. Explorer's own replace prompt covers the user's copy. The measured
   healthy volume holds only `READY.TXT` and `System Volume Information`.
   Optional cheap step: before opening the station window, list the volume
   read-only. If a `.bin` or `.gbn` is already present, show guidance. This is
   allowed but not mandatory. No authority requires the tool to police the
   user's gesture.

## Keep / remove / unresolved

- **Keep:**
  - **Staging the exact bytes locally.** Without it, the user has no file to
    drag from a known folder.
  - **Opening the station window only when exactly one station is identified.**
    This prevents the user from dragging to the wrong drive.
  - **Honest wording, with the display as the authority.** The user decided
    this, and it prevents false success claims.
  - **The ban on automatic tool writes, including indirect shell copies.** This
    rests on a user product decision plus measured hang evidence. It prevents a
    station hang at `100/180`.
- **Remove or do not add:**
  - Any automatic or indirect Windows write path.
  - Identity-bound raw writers.
  - Locking or atomic-rename machinery: there is 1 writer for the staged file
    and 1 user writer on the station, with no conflicting writers evidenced.
  - Post-copy verification that claims installation.
  - Drivers, services, administrator helpers, or installers.
  - Changes to the macOS or Linux paths.
- **Unresolved (not blocking):** the staged filename convention (gap 2). The
  deciding fact is the name used in the accepted Explorer install trace.

## Owner grants, policy, control classification

- **Deliberate owner grants are allowed.** They are: create or replace the tool's
  own staged package, and open Explorer at local and station locations. The
  owner also grants the Windows user the final copy gesture.
- **External policy:** none is evidenced. `GBN_MAKER.exe` behavior is a reference
  point, not policy.
- **The write denial is a direct product requirement, not a defense against an
  untrusted actor.** It protects the user's TC22 from a hang or unrecoverable
  state and protects public users who cannot judge the risk. It limits
  owner-approved tool behavior in favor of the proven human path. No model or
  attacker actor is involved. Reopen this decision only with fresh live
  evidence that a tool-driven write order is safe.

## Smallest next step

Look up the filename convention for the accepted Explorer install in the
evidence doc. Then implement steps 1–4 exactly. Prove it with one live run: a
staged custom `.gbn`, both windows opening, the user dragging the file, and the
station display showing installation.

---

## Pass 2 — review of `windows-guided-transfer-design-r1`

Inputs:

- the proposal `docs/windows-guided-transfer-design.md` (`windows-guided-transfer-design-r1`);
- the pass-1 minimum above;
- the sealed packet;
- the filename resolution, which comes from `WINDOWS-THEME-HANDOFF.md` lines
  16-18 and 27-34. The custom-theme File Explorer install that succeeded used
  `black-theme-1.31.gbn`, a long filename with an ordinary `.gbn` extension. The
  stock install used its ordinary `.bin` name.

**Decision: NARROW.** The proposal's core matches the pass-1 minimum:

- stage the same bytes `make_gbn` returns;
- run read-only discovery that requires exactly one TC22;
- open two Explorer windows;
- the user makes the drag;
- the station display is the authority;
- no `Delivered` wording;
- the automatic writer is removed, not left unused;
- macOS and Linux are unchanged.

Four items go beyond the minimum or leave a gap. All of them are edits to the
document, not a change of approach.

### Pass-1 gaps, now closed

- **Filename (gap 2).** This is resolved. The station accepts an ordinary `.gbn`
  name, and no fixed basename is required. `GEEBOON.GBN` is therefore a choice,
  not a station requirement. It is still worth keeping as a **server constant**,
  because then no browser-supplied filename can reach the file system or
  Explorer's arguments. The one live run will prove the 8.3 uppercase form.
- **Station-root `.bin`/`.gbn` refusal (gap 3).** Keep it, made mandatory
  instead of optional. The authority is the user's no-overwrite rule applied to
  the guided flow, plus a risk that can actually occur. If a station still holds
  a partial or old package and the user drags in a new one under a different
  name, two packages end up on the station, and that state is untested. The
  check only reads the root directory and adds no mechanism. The recovery step
  ("reconnect") is backed by the measured clean-volume reconnect. In data flow
  step 6, this check stops preparation before the station window opens.
- **Indirect automatic write (gap 1).** This is only partly closed. See edit 1.

### Material findings and required edits

1. **Security boundary: what Explorer is launched with (reverse-trace gap).**
   `explorer.exe <path>` *opens or runs* a file through its default handler,
   and Explorer's argument parsing treats commas as separators. The proposal
   says browser input must not turn preparation into a write. It does not say
   where the launch arguments come from. In addition, the source-level ratchet
   only searches for writer symbols and PowerShell send scripts. It would not
   catch an indirect copy through a launched `robocopy` or `Copy-Item` or a shell
   copy call, which is exactly the boundary pass 1 identified.

   **Edit:**
   - Add a hard invariant: Windows preparation starts exactly two processes,
     `explorer.exe /select,<server-owned staged path>` and
     `explorer.exe <discovery-validated drive root>\`. Pass them as an argument
     list with no shell. No part of any argument may come from the request.
   - Change the "One clean measured TC22 opens both locations" check so it
     asserts that the **complete** captured list of launched processes equals
     those two exact argument lists.
   - Either drop the symbol-grep ratchet or keep it only as a secondary check.
     It must not be the stated proof that the tool performs no indirect writes.

2. **Staging failure semantics (reverse-trace gap; pass-1 conclusion reopened).**
   The proposal says "preserve the previous staged package if one exists" when
   staging fails. However, an Explorer window from an earlier preparation stays
   open with `GEEBOON.GBN` selected. That gives two actors on the staged file:
   the tool, which rewrites it, and the user, who can drag it from the old
   window. Keeping the previous file means a failed re-preparation leaves an
   **outdated** package selected and ready to drag, and the page reports only an
   error. Pass 1 said no atomic machinery was needed because there was one
   writer. The second actor reopens that conclusion, but the fix still needs no
   locking or rename.

   **Edit:** replace the bullet with: "Local staging fails: delete the
   server-owned staged file, so no partial or outdated package remains to drag.
   Open nothing and report the error." Hard invariant 5 stays as written.

3. **Remove the "changed station" comparison.** Data flow step 5 ("otherwise
   mismatched"), the failure bullet "Station changes before the click", and the
   check "Missing or changed stations fail" all imply comparing click-time
   identity against the earlier `/station` result. That comparison needs stored
   state. Only one caller is evidenced, and the stored state protects nothing:
   swapping one valid TC22 for another valid TC22 is harmless. Click-time
   discovery alone is the authority.

   **Edit:**
   - Keep the second discovery. Require exactly one healthy, mounted, writable
     TC22 *at click time*, and use the drive letter from that call.
   - Delete "changed" and "mismatched" as a comparison with earlier state.
   - Rename the check to "Missing or ambiguous station at click time opens
     nothing."

4. **Remove mandatory USB capture from live acceptance.** The tool writes
   nothing, and Explorer's write order is the path already accepted twice in
   captures. A new USB trace would prove only Explorer's behavior. It protects
   no property this change owns, and it adds setup and ownership to a proof
   campaign. The property to keep is that the staged package, dragged by the
   user, installs.

   **Edit:** in the live row, drop "captures USB traffic". Keep these steps:
   - a known package;
   - click **Open transfer folders**;
   - visually confirm the selected `GEEBOON.GBN` and the station root;
   - the user drags once;
   - `UPDATA SUCCESS!` appears, the station reboots, and the expected theme is
     shown.

   A USB capture stays allowed as an optional diagnostic if the run fails.

### Keep (with authority and the failure each prevents)

- **Exact `make_gbn` bytes staged locally.** Authority: the user's guided-flow
  decision. Prevents having nothing to drag, or dragging different bytes from
  Save file.
- **Click-time discovery that requires exactly one TC22.** Authority: the
  existing measured discovery and the guided-flow decision. Prevents opening an
  unrelated removable drive as the destination.
- **Read-only root `.bin`/`.gbn` refusal.** Authority: the user's no-overwrite
  rule. Prevents mixing packages in a state that has not been tested.
- **Ban on automatic writes, removal of the writer, and the two-launch boundary
  (edit 1).** Authority: the public-safety decision plus the measured hang at
  LBA `0x94`. Prevents the tool from writing again, directly or indirectly.
- **Honest wording and no `Delivered`.** Authority: the user's decision.
  Prevents false claims of success.
- **Rollback to Save file only.** Authority: existing behavior. Prevents the
  user from being stranded if Explorer launch is unreliable.

### Remove

- The "changed" or "mismatched" comparison with earlier station state (edit 3).
- Keeping an outdated staged file after staging fails (edit 2).
- Mandatory USB capture (edit 4).
- The symbol-grep ratchet as the main proof of no writes (edit 1).

### Unresolved

None that blocks this gate.

### Classification

- **Deliberate owner grants are allowed:** local staging that replaces or
  deletes only the tool's own file, two Explorer launches, and the user's final
  drag. **External policy:** none is evidenced.
- **The write ban is a direct product requirement** that limits owner-approved
  tool behavior. Its authority is the public-safety decision plus the measured
  hang.
- **The launch-argument invariant (edit 1) is the only control aimed at an actor
  outside the owner's control:** request content that reaches the local server.
  It must not choose which process runs or what Explorer opens.
- **Coordination:** none is retained. For the staged file, the only conflict is
  between one tool writer and one user reader. Edit 2 handles it without
  locking.
- **Indirect paths to the denied capability:** these are shell copy calls and
  launched copy tools. Edit 1 closes them by limiting the launched processes to
  the two listed. No separate service or sandbox can produce a station write.

## Final gate

**NARROW, then CLEAR on reconciliation.** The proposal may proceed to design
review and implementation once edits 1–4 are applied to
`windows-guided-transfer-design.md`. After that, one focused check against the
edited text is enough. It needs to confirm:

- the two-launch invariant and its complete-launch-list test;
- staged-file deletion when staging fails;
- discovery at click time only;
- the live row without mandatory USB capture.

No other part of the proposal needs to change.

### Pass-2 closure check — edited `windows-guided-transfer-design.md` (2026-12-10)

I checked only edits 1–4 against the edited text. Each one is applied.

1. **The two-launch boundary is in place.**
   - Data flow step 8 starts exactly two processes, with no shell:
     `explorer.exe /select,<server-owned staged path>` and
     `explorer.exe <discovery-validated drive root>\`. It launches no file,
     command interpreter, copy tool, or path from the request.
   - Step 7 sets the fixed name `GEEBOON.GBN`, and no filename comes from the
     request.
   - Hard invariant 9 states the same boundary, and a reframe-gate bullet covers
     it.
   - The acceptance check asserts that the **complete** list of launched
     processes equals those two.
   - The no-writer check is now secondary to the behavioral tests.
2. **Staging failure is fixed.**
   - Step 7 removes only the tool's own earlier staged file before staging. If
     the write fails, it removes the staged file and opens nothing.
   - The failure model matches.
   - A new check covers it: create an earlier staged file, inject a write
     failure, and assert the file is gone and no Explorer process starts.
3. **Only click-time discovery is used.**
   - Step 5 and the failure model require exactly one healthy, writable,
     mounted TC22 at the click.
   - A search for `changed` and `mismatch` finds them only in wording that says
     macOS stays unchanged.
4. **USB capture is no longer required.** The live row asks for one manual drag,
   then `UPDATA SUCCESS!`, the reboot, and the expected theme. A search for "USB
   traffic" finds nothing.

Nothing new was added, and no other part of the proposal changed. The pass-2
keep, remove, and classification conclusions still hold.

Two small inconsistencies remain. Neither blocks the gate:

- Hard invariant 3 leaves out "writable", while step 5 includes it.
- In the reframe-gate list, the bullet before the new last bullet ends with a
  period, while the others end with semicolons.

## Final gate (closure)

**CONTINUE, with no blockers.** The edited work order matches the pass-1 minimum
plus the pass-2 keeps. This challenge is cleared. The work order's
`Reframe status` still waits on the separate design review; this challenge does
not set it to `CLEAR`.

Reopen this challenge if a revision does any of the following:

- adds a launched process or shell;
- lets a request supply a path or name;
- adds a write to the station;
- adds stored station state;
- makes the change's acceptance depend on host-side signals instead of the
  station display.

### Reconciliation after dual review — revised `windows-guided-transfer-design.md` (2026-12-10)

I checked only the three changes listed below. All other scope is unchanged and
was not reopened.

1. **The fixed read-only discovery PowerShell child is now allowed alongside the
   two Explorer views.** This corrects my pass-2 condition, not the design.
   - "Exactly two processes" overlooked a child that already exists. The design
     already depended on `geeboon_windows.discover()` running again at the
     click. That child is how discovery works, so it is the same actor doing the
     same read-only operation. It grants no new capability, and the trust
     boundary is unchanged.
   - The design now bounds it. Step 6, hard invariant 9, and the reframe gate
     require that it:
     - is the existing fixed script;
     - takes no request input;
     - has no create, write, delete, rename, or copy operation on the station;
     - exits before the Explorer launches start.
   - The new static check on the discovery script is justified. The in-process
     filesystem wrappers cannot see inside a child process. Checking that a
     fixed, reviewed script contains no mutation commands is therefore the
     smallest direct evidence that this child stays read-only.
   - The complete-child-list test still rejects any other process, including
     copy tools or a second interpreter.
2. **The earlier staged file is removed before parsing, building, discovery, and
   root checks.** This completes pass-2 edit 2 rather than adding scope.
   - The same failure exists on every failed re-preparation, not only on a
     staging failure. An old Explorer window still shows the old
     `GEEBOON.GBN`, and the page reports an error.
   - Removing the file at the start covers construction, discovery, dirty-root,
     and staging failures with one step and no locking.
   - The tool's own staged file has one writer (the tool) and one reader (the
     user's Explorer), so there is still no coordination machinery.
   - Stopping with a "close the old source folder" instruction when removal
     fails is the correct fail-closed outcome.
3. **A behavioral check that preparation never changes the station root is
   added.** This is an existing obligation made concrete, not a new proof
   campaign.
   - "Never opens a station file for writing" was already fail-closed evidence.
     Wrapping the in-process mutation entry points over the finite list of
     success and failure paths is the direct check for the core retained
     property, hard invariants 1 and 10.

### Non-blocking wording notes

- **Step 9 phrasing.** It says preparation "launches no … command interpreter",
  which reads oddly next to the allowed PowerShell discovery child.
  Invariant 9 resolves the meaning. Optional fix: "launches no other file,
  command interpreter, copy tool, or request-provided path."
- **Scope of hard invariant 10.** Its protected property is "never the station
  root". Optional fix: scope it to "During Windows preparation, …" so it does
  not appear to restrict unrelated server file I/O.
- **Drive root in the Explorer argument.** It should be the normalized
  `<letter>:\` from validated discovery output, not raw child stdout. The
  phrase "discovery-validated drive root" already implies this.

### Classification (unchanged)

- **Owner grants:**
  - local staging that creates, replaces, or deletes only the tool's own file;
  - the existing read-only discovery child;
  - two Explorer views;
  - the user's drag.
- **External policy:** none is evidenced.
- **The ban on station writes** is a direct product requirement that governs
  owner-approved tool behavior.
- **The rule that request content cannot steer discovery input, Explorer
  arguments, or filenames** is the only control aimed at an actor outside the
  owner's control.
- **Denied capability:** no allowed child or API can produce a station write.

## Final gate (after dual-review revision)

**CONTINUE, with no blockers.** The revision stays within the pass-1 minimum plus
the pass-2 keeps. It corrects an overly strict process count of mine and closes
the stale-package gap on every failure path. This challenge does not set the
work order's `Reframe status` to `CLEAR`; the design review owns that change.

Reopen this challenge if a later revision does any of the following:

- changes the discovery script's inputs or operations;
- adds a child process;
- adds a write to the station;
- adds stored station state;
- relies on host-side success signals.

### Final reconciliation — when removing the old staged file is denied (2026-12-10)

I checked only data flow step 4, the failure-model bullet "Earlier staged
package cannot be removed", and the acceptance row "never silently reuses an
older package".

- **The design narrowed instead of adding machinery.** Terra's case can really
  happen: another application holds the tool's own `GEEBOON.GBN`, so it cannot
  be deleted. Adding native file-handle handling to force the deletion would add
  local coordination machinery and keep it owned for good. Nothing requires
  that. The tool cannot remove a file the user's other application holds, and
  the user can release it.
- **The property is still covered.** The user must never be led to drag an
  outdated package without being told. When deletion fails:
  - nothing opens;
  - the page explicitly calls the remaining file stale, says not to drag it, and
    says to close the application holding it;
  - the page does not claim the old file became unavailable.

  This uses the same honest-wording decision ("yes") as the rest of the flow,
  and the station display is still the authority for installation.
- **It stays within the pass-1 minimum.** It adds no new process, no station
  operation, no stored state, and no locking. There is one tool writer of its
  own file and one outside holder, and an honest message is enough between them.
  The tests cover both successful deletion and denied deletion; that is the
  smallest direct evidence.
- **Unchanged:** discovery, the two Explorer launches, the dirty-root refusal,
  no station writes, and the live test. Nothing else was reopened.

**Non-blocking consistency note.** Step 8 handles a staging write failure by
removing the partially written file. If that removal is also denied, a partial
**current** `GEEBOON.GBN` can remain in the folder an old Explorer window still
shows. The error is reported, so the reuse is not silent. Optional fix: reuse
the same "remains stale/incomplete — do not drag" wording for that case.

## Final gate (final reconciliation)

**CONTINUE, with no blockers.** The denied-deletion narrowing stays within the
pass-1 minimum and replaces the need for new local machinery. This challenge
does not set the work order's `Reframe status` to `CLEAR`; the design review
owns that change.

Reopen this challenge only if a revision adds file-handle or locking machinery,
a new child process, a write to the station, or stored station state.
