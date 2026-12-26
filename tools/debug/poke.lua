-- Sets bits in RAM once: POKE = { address, bits } (a halfword). For states a route cannot reach with keys, such as the
-- error screens of the save memory: bits 2-5 of 0x020ae4ec hold the error (1 read, 2 write, 3 damaged) and the main loop
-- opens the screen (0x02032658).
local address, bits, done = POKE[1], POKE[2], false
L.on_frame(function()
  if done then return end
  done = true
  memory.writeword(address, bit.bor(memory.readword(address), bits))
  L.log(string.format("POKE %08x %04x", address, bits))
end)
