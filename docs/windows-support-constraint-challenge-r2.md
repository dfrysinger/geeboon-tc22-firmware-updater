# Windows handle-relative writer constraint challenge

Revision: `windows-support-challenge-r2`
Evidence packet: `windows-support-design-evidence-r2`
Work order reviewed: `windows-support-design-r13-draft`

## Pass 1: minimum design before proposal

Decision: `UNKNOWN`

The minimum design is:

1. Discover exactly one valid tested TC22 at send time.
2. Acquire and verify one identity-bound reference to its mounted root.
3. Create `GEEBOON.GBN` relative to that bound endpoint with fail-if-present
   behavior.
4. Write the current generated package once.
5. Report **Not sent** only when no package-byte attempt began,
   **Delivery unconfirmed** after an uncertain attempt, and **Delivered** only
   after host completion.
6. Require `UPDATA SUCCESS!`, reboot, and the expected corrected theme before
   public Windows automatic-send support.
7. Retain manual File Explorer copy until that proof passes.

The mechanism was unresolved. PowerShell, `NtCreateFile`, a service, raw disk,
elevation, and any exact copy API were candidates rather than requirements.

The three highest-leverage assumptions were:

- one verified endpoint remains bound through destination creation and write;
- ordinary complete writing through that endpoint is equivalent to the
  successful File Explorer transfer from the station's perspective;
- write, flush, and close outcomes can support truthful delivery wording.

The supported flow has one browser caller, one writer, and no conflicting
writer. Coordination or locking machinery is not justified.

## Pass 2: proposed r13 architecture

Decision: `NARROW`

The challenger accepted the core bounded candidate:

- reuse the existing non-elevated system PowerShell child;
- independently rediscover the USB, disk, partition, and volume;
- open the drive root once and verify the resulting handle against the
  discovered volume GUID;
- create `GEEBOON.GBN` relative to that root with
  `NtCreateFile(FILE_CREATE)`;
- verify the child handle before writing;
- keep the root, child, and source handles open through one sequential write,
  flush, and close;
- refuse existing update content and never retry after writing begins;
- retain manual File Explorer fallback and block public support until the live
  fixture passes.

The following narrowing edits were required and applied:

1. Removed 65,536 bytes as an architecture or acceptance requirement. Buffer
   size remains an implementation detail.
2. Corrected disconnect after writing may have begun to **Delivery
   unconfirmed**.
3. Reduced result requirements to the three semantic boundaries. Exact phase
   names remain diagnostic implementation detail.
4. Described SHA-256, environment variables, and private script-file handoff as
   selected source-correspondence mechanisms rather than universal policy.
5. Removed the no-station query fast path from critical acceptance.
6. Merged duplicate cleanup-failure checks.
7. Separated clearance to implement and run the bounded candidate from
   clearance to claim public Windows automatic-send support.

## Final gate

Decision: `NARROW`, satisfied by
`windows-support-design-r13-draft` after the edits above.

The work order may proceed to dual design review for the bounded candidate and
live fixture. Public Windows automatic-send support remains blocked until the
exact candidate proves:

- real create-only `GEEBOON.GBN` creation through the verified root;
- complete package delivery;
- `UPDATA SUCCESS!`;
- successful reboot;
- the expected corrected theme.

A failure at the real filename, full write, display, reboot, or theme check
reopens the design before any replacement mechanism, transfer tuning, helper,
service, elevation, or raw path is added.

Deliberate owner grants are allowed. No external policy ceiling is evidenced.
The identity, create-only, no-retry, and truthful-result controls govern the
approved product operation; they are not model privilege-escalation controls.
