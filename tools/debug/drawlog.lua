-- Log every string the game's text layer draws: where, and the size of the canvas that clips it (docs/re/text.md, Font).
--   loaded by warp.lua with --var DRAWLOG=1; tools/debug/measure.py reads the lines:
--   DRAW <frame> <canvas> <width px> <height px> <x> <y> <flags> <char spacing> <line spacing> <string in hex>
local DRAW = 0x0206fe0c      -- arm9: r1 = text layer, r2 = text item (string +4, flags +0x12, x +0x14, y +0x16)
local CLEAR_RECT = 0x0206f778   -- arm9: r0 = text layer, r1 = x, r2 = y, r3 = width, [sp] = height
local LOAD_TABLE = 0x020496c0  -- arm9: r0 = archive name, r1 = file number; logged as TABLE <name> <number>
local AGAIN = 10             -- frames after which the same text at the same place counts as drawn anew
local seen = {}

L.on_exec(LOAD_TABLE, function()
  local name, at = "", memory.getregister("arm9.r0")
  for i = 0, 31 do
    local b = memory.readbyte(at + i)
    if b == 0 then break end
    name = name .. string.char(b)
  end
  local key = "TABLE " .. name .. " " .. memory.getregister("arm9.r1")
  if not seen[key] then
    seen[key] = true
    L.log(key)
  end
end)

local function signed(v) return v >= 0x8000 and v - 0x10000 or v end

-- CLEAR <frame> <canvas> <x> <y> <w> <h>: a rectangle wiped before a redraw (tools/cut_labels.py)
L.on_exec(CLEAR_RECT, function()
  local rect = string.format("%08x %d %d %d %d", memory.getregister("arm9.r0"), signed(memory.getregister("arm9.r1") % 0x10000),
                             signed(memory.getregister("arm9.r2") % 0x10000), memory.getregister("arm9.r3") % 0x10000,
                             memory.readdword(memory.getregister("arm9.r13")) % 0x10000)
  local last = seen[rect]
  seen[rect] = L.frame
  if not last or L.frame - last >= AGAIN then L.log("CLEAR " .. L.frame .. " " .. rect) end
end)

L.on_exec(DRAW, function()
  local layer, item = memory.getregister("arm9.r1"), memory.getregister("arm9.r2")
  local str = memory.readdword(item + 4)
  if str < 0x02000000 or str >= 0x02400000 then return end
  local bytes = {}
  for i = 0, 255 do
    local b = memory.readbyte(str + i)
    if b == 0 then break end
    bytes[#bytes + 1] = string.format("%02x", b)
  end
  if #bytes == 0 then return end
  local text = table.concat(bytes)
  local x, y = signed(memory.readword(item + 0x14)), signed(memory.readword(item + 0x16))
  local key = layer .. ":" .. x .. ":" .. y .. ":" .. text
  local last = seen[key]
  seen[key] = L.frame
  if last and L.frame - last < AGAIN then return end   -- a screen that redraws all the time is logged once
  -- layer +0x18: NNS text canvas {char canvas, font, char space, line space}; char canvas {base, width, height in tiles}
  local canvas = memory.readdword(layer + 0x18)
  local w, h = memory.readdword(canvas + 4) * 8, memory.readdword(canvas + 8) * 8
  L.log(string.format("DRAW %d %08x %d %d %d %d %x %d %d %s", L.frame, layer, w, h, x, y, memory.readword(item + 0x12),
                      signed(memory.readword(layer + 0x20)), signed(memory.readword(layer + 0x24)), text))
end)
