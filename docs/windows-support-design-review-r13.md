# Windows handle-relative writer design review

Work order: `windows-support-design-r13`
Lane: `CRITICAL`
Constraint challenge: `windows-support-challenge-r2`
Reviewers: `claude-opus-5.5`, `gpt-6.1-terra`
Result: `PASS FOR BOUNDED CANDIDATE AND LIVE FIXTURE`

Public Windows send remains `BLOCKED PENDING LIVE PROOF`.

## Constraint challenge

Pass 1 returned `UNKNOWN`: the evidence permitted only a bounded candidate to
resolve real-name, full-package, and completion behavior.

Pass 2 returned `NARROW`. It retained:

- one independently validating system PowerShell child;
- one verified root handle;
- `NtCreateFile(FILE_CREATE)` relative child creation;
- one sequential write, flush, and close;
- conservative delivery semantics;
- manual File Explorer fallback;
- the full station-side live fixture as the public-support gate.

It removed exact write-chunk size as architecture, narrowed exact phase names
to diagnostic implementation detail, and separated candidate clearance from
public-support clearance.

## Dual-review findings and resolution

Round 1 found:

1. A drive-letter replacement could be combined with the earlier TC22 disk
   record. The design now maps the opened root's handle-derived volume to its
   current partition and disk, rechecks exact storage PnP identity and exact USB
   bus-relation membership, and repeats disk safety and geometry checks.
2. Pre-write failures after child creation could leave an undisclosed empty
   file. Every such exit now handle-deletes only the request-created empty
   child or reports that it may remain.
3. The general station guide could tell a user to reconnect and retry after an
   uncertain result. Uncertain and unknown states now hide or replace that
   guidance.
4. Synthetic result tests did not prove real writer write, flush, and close
   failures. The check contract now injects each failure at the writer boundary
   and proves no retry or reopen.
5. The candidate did not explain the earlier first-write disappearance. The
   live fixture now requires USBPcap evidence and comparison with the accepted
   File Explorer trace, recording either the first divergence or explicit
   no-divergence through the comparable trace.
6. Public-support blocking was not an enforceable delivery gate. The candidate
   remains local and unpushed until live proof passes.

Round 2 found that Windows may reuse a freed disk number. The design now treats
disk number as diagnostic only and binds the opened volume to the current
storage PnP identity and exact USB bus relation. It also reconciled cleanup
authority, trace no-divergence, and local validation requirements.

Round 3 found one stale hard invariant that still named disk number as
authority. The invariant was corrected. Both reviewer families completed a
finding-scoped closure check and reported:

- finding resolved;
- no material regression introduced;
- no remaining must-fix finding.

## Clearance

The work order is cleared to:

1. implement the reviewed local candidate;
2. run focused local tests;
3. freeze the exact candidate and package;
4. capture the authorized live Windows attempt;
5. compare its trace with the accepted File Explorer transfer.

It is not cleared to push, merge, release, or claim public Windows automatic
send support until the complete live fixture passes.
