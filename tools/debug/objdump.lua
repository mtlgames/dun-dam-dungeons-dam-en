-- Dumps sprite memory for tools/objfind.py at frame OBJDUMP.frame: OBJDUMP.file gets DISPCNT of both screens (8 bytes), OAM
-- (2 KB: main, sub), then the sprite tiles of the main screen (256 KB from 0x06400000) and of the sub screen (128 KB from
-- 0x06600000).
local at, file = OBJDUMP.frame, OBJDUMP.file
L.on_frame(function()
  if L.frame ~= at then return end
  local out = io.open(file, "wb")
  local function copy(from, bytes)
    for a = from, from + bytes - 256, 256 do
      local b = memory.readbyterange(a, 256)
      out:write(string.char(unpack(b)))
    end
  end
  for _, a in ipairs({ 0x04000000, 0x04001000 }) do
    for i = 0, 3 do out:write(string.char(memory.readbyte(a + i))) end
  end
  copy(0x07000000, 0x800)
  copy(0x06400000, 0x40000)
  copy(0x06600000, 0x20000)
  out:close()
  L.log("OBJDUMP " .. at)
end)
