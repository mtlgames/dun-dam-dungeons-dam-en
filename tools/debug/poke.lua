-- Changes a halfword in RAM once: POKE = { address, bits, set } - sets the bits, or with `set` the whole halfword to them.
-- For states a route cannot reach with keys:
-- - the error screens of the save memory: bits 2-5 of 0x020ae4ec hold the error (1 read, 2 write, 3 damaged) and the main
--   loop opens the screen (0x02032658);
-- - missions locked at the story point: a squad's record is 0x020ad888 + 16 * squad, its mission in the bytes +0xd kind
--   (0 rest, 1 defend, 2 repair, 3 invade, 4 explore), +0xe which one, +0xf dungeon or building.
local address, bits, set, done = POKE[1], POKE[2], POKE[3], false
L.on_frame(function()
  if done then return end
  done = true
  local old = memory.readword(address)
  memory.writeword(address, set and bits or bit.bor(old, bits))
  L.log(string.format("POKE %08x %04x -> %04x", address, old, memory.readword(address)))
end)
