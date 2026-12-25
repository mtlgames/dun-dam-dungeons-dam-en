# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| containers.md | FBE archives, compression, leaf types, free space | verified; free space for code strings is a guess |
| text.md | encoding, control codes, string storage and pointers, text ranges, fixed widths, font | verified by `tests/test_extract.py`; control-code meanings to confirm on screen (phase 5) |
| flow.md | game phases, script loading, warp hooks, save format | verified by the debug tool's scene list |
| graphics.md | drawn Japanese: what to redraw and where | static sweep; readings to confirm on screen |
