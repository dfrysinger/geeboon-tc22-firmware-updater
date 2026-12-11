# Windows guided transfer design review

Design: `windows-guided-transfer-design-r1`
Evidence: `windows-guided-transfer-evidence-r1`
Constraint challenge: `windows-guided-transfer-constraint-challenge-r1`
Result: `PASS`

## Constraint challenge

A fresh challenger first read only the sealed evidence packet and derived the
minimum design: stage the existing package locally, open it in File Explorer,
open one verified TC22 volume, require a manual drag, and treat the station
display as the installation authority.

Pass 2 narrowed the proposal to:

- no direct or indirect automatic Windows copy;
- a fixed server-owned `.gbn` name;
- exactly the existing fixed read-only discovery PowerShell child plus two
  Explorer views;
- no stored comparison with an earlier station;
- no mandatory repeat USB capture.

Focused reconciliations cleared the read-only discovery child, direct
station-mutation checks, and honest handling when Windows refuses to delete an
old or partial local staged package. Final decision: `CONTINUE`.

## Dual review

Independent reviewers:

- Claude Opus 5.5;
- GPT 6.1 Terra.

Both applied the critical-design architecture and scope lens.

Round 1 found:

1. The original two-process rule contradicted the existing discovery
   PowerShell child.
2. Early failures could leave an older staged package selected.
3. The process-list test did not directly prove that in-process code avoided
   station-root mutation.

The design was revised to:

- allow only the fixed read-only, no-request discovery child followed by two
  fixed no-shell Explorer views;
- remove the previous staged package before parsing, building, discovery, or
  station-root checks;
- behaviorally deny station-root create, write, delete, rename, and copy
  targets on every preparation path;
- normalize the Explorer destination to the validated `<letter>:\`;
- block and clearly label an undeletable old or partial local package as stale
  and unsafe to drag, without claiming it became unavailable.

Round 2 cleared the process and station-mutation findings. Terra retained the
undeletable-stale-file contract because the design still claimed more than the
tool could guarantee. The contract was narrowed to “never silently reuses an
older or partial package.”

Round 3 resolution-only checks from both reviewers returned no findings.

## Gate

- Constraint challenge: `CONTINUE`
- Claude Opus: complete, no remaining findings
- GPT Terra: complete, no remaining findings
- Material findings: `0`
- Reframe status: `CLEAR`

Implementation is cleared for the exact reviewed work order.
