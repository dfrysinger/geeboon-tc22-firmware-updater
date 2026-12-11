# Windows guided transfer evidence packet

Revision: `windows-guided-transfer-evidence-r1`
Status: `SEALED FOR CONSTRAINT CHALLENGE`

This packet records product decisions and measured behavior. It does not choose
an implementation.

## User outcome

The public editor must make a Windows firmware transfer easy without silently
writing package bytes through an unproved path.

The supported user has a TC22 in USB update mode, has already customized a
firmware package in the browser editor, and wants the shortest reliable route
to install it.

## Exact user decisions

From `windows-support-decisions-r3`:

- Public audience and safety boundary:
  > i dont understand the risk and I want this to be a public open source tool
  > for anyone to use
- Replace automatic Windows writing with the easiest safe File Explorer flow:
  > yes lets just make it as easy as possible, like could the button open both
  > containing folders so its easy to drag or soemthing like that?
- Use honest Windows wording instead of implying an automatic send:
  > yes
- Proceed with the guided flow:
  > ok lets try it!

Earlier accepted decisions remain in force:

- refuse to overwrite an existing `.bin` or `.gbn`;
- treat the station display as the authority for installation;
- keep the working macOS transfer path;
- keep Linux save-only until it has separate live evidence.

## Existing capabilities

- The browser editor already builds the exact `.gbn` bytes used by **Save
  file** and the platform transfer action.
- Windows discovery identifies one measured TC22 from USB through storage,
  disk, partition, and mounted volume.
- The Windows launcher starts the editor without a terminal.
- The editor already displays station state and installation guidance.
- File Explorer can display both a local package and the mounted station
  volume.

## Measured Windows behavior

- The station is USB mass storage with a 524288-byte physical disk and
  2048-byte sectors.
- A normal File Explorer copy completed and installed both stock firmware and a
  corrected custom theme.
- The accepted File Explorer trace wrote initial FAT/root metadata before the
  firmware data sequence.
- The reviewed identity-bound custom writer changed that order. It wrote data
  through LBA `0x74`, then the station stopped responding at LBA `0x94`.
- The station display remained `USB ON` with progress stuck near `100/180`.
- One cable reconnect restored a healthy clean volume containing only
  `READY.TXT` and `System Volume Information`; the station booted normally.
- The official `GBN_MAKER.exe` does not detect or write to the station. It uses
  a standard Save File dialog, creates a `.gbn`, and reports that saving
  finished.

## Boundaries

- The tool must not automatically write package bytes to the Windows station.
- The tool must not claim that opening folders, a completed host copy, or USB
  disappearance proves installation.
- The tool must not delete or overwrite files on the station.
- The Windows user may perform the final File Explorer copy gesture.
- The tool may create and replace its own local staged package.
- The tool may open Windows Explorer at local and station locations.
- No driver, service, administrator helper, raw disk writer, or new installer
  is required.

## Failure evidence

The complete evidence, hashes, screenshots, and SCSI comparison are in
`docs/windows-support-evidence.md` and
`files/live-proof-windows-send.json`.
