-- Fills the daily report's record of the night (ov5 object + 0x1c0; docs/re/flow.md, Daily report): one party with loot
-- and three hurt members; every building counts as invested in. For states of the result screen (tools/menutour.py).
local FILL, FILL_WORD = 0x020aeedc, 0xe92d40f0       -- ov5: r1 = the report object; the word tells ov5 is loaded
local INVESTED, INVESTED_WORD = 0x020b5910, 0xe3500000   -- ov5: cmp r0, #0: was this building invested in?
local done = false
L.on_exec(FILL, function()
  if done or memory.readdword(FILL) ~= FILL_WORD then return end
  done = true
  local rec = memory.getregister("arm9.r1") + 0x1c0
  if memory.readword(rec + 0x6fc) == 0 then memory.writeword(rec + 0x6fc, 1) end
  for i = 0, 7 do memory.writeword(rec + 0x10 + 4 * i, 0x10 * (i + 1) + 1 + i) end
  for i = 0, 2 do
    memory.writeword(rec + 4 * i, 0x10 * i + (i == 0 and 0x400 or 0))
    memory.writebyte(rec + 4 * i + 2, i == 1 and 1 or 0)
    memory.writebyte(rec + 4 * i + 3, i == 2 and 1 or 0)
  end
  memory.writebyte(rec + 0x91, 3)
  L.log("RECORD filled " .. L.frame)
end)
L.on_exec(INVESTED, function()
  if memory.readdword(INVESTED) == INVESTED_WORD then memory.setregister("arm9.r0", 1) end
end)
