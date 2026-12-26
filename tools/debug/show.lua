-- Shows strings no walk reaches in a box that does show their kind: where the screen draws a text at x = SHOW.x and y from
-- SHOW.y1 to SHOW.y2, the next string of SHOW.file (hex, one a line) is drawn instead. The screen's own code picks the
-- font, colour, spacing and clipping; a position worked out from the old text's width (centred text) does not follow.
-- Load it before drawlog.lua, which then logs the new text. tools/menutour.py writes the file (helper "show:...").
local SHOW = SHOW
local DRAW = 0x0206fe0c          -- arm9: r2 = text item: string +4, kind (bits 1-2) +0xc, x +0x14, y +0x16, typing at +0x18
local DRAWN = 0x0206e3a0         -- where its one call returns
local restore
local SPACE, SLOT, SLOTS = 0x023fa000, 0x200, 32       -- free RAM (zero on every screen)
local QUIET = 10                 -- frames without a draw after which a text gets a new string
local ROW = 14                   -- px a line of text covers, with its shadow
local lines, next_line, slot, given = {}, 1, 0, {}
for line in io.lines(SHOW.file) do lines[#lines + 1] = line end

-- The game draws a row again over itself without a wipe, as its text stays the same; a new string needs the row empty.
-- 4-bit tiles, line by line; from the tile of x on, or the whole row for centred text.
local function wipe(canvas, x, y)
  local base, w, h = memory.readdword(canvas), memory.readdword(canvas + 4), memory.readdword(canvas + 8)
  for line = math.max(y, 0), math.min(y + ROW, h * 8) - 1 do
    local at = base + (math.floor(line / 8) * w * 8 + line % 8) * 4
    for tile = math.floor(x / 8), w - 1 do memory.writedword(at + tile * 32, 0) end
  end
end

L.on_exec(DRAW, function()
  local item = memory.getregister("arm9.r2")
  local kind = math.floor(memory.readword(item + 0xc) / 2) % 4
  local x, y = memory.readword(item + 0x14), memory.readword(item + 0x16)
  if kind == 2 or x ~= SHOW.x or y < SHOW.y1 or y > SHOW.y2 then return end
  if SHOW.step and (y - SHOW.y1) % SHOW.step ~= 0 then return end      -- one string per line, lines so many px apart
  -- layer +0x18: text canvas, its first word the character canvas {base, width, height in tiles}
  local canvas = memory.readdword(memory.getregister("arm9.r1") + 0x18)
  if SHOW.h and memory.readdword(canvas + 8) * 8 ~= SHOW.h then return end
  if SHOW.w and memory.readdword(canvas + 4) * 8 ~= SHOW.w then return end
  local str = memory.readdword(item + 4)
  if str < 0x02000000 or str >= SPACE or memory.readbyte(str) == 0 then return end
  local g = given[y]
  if not g or L.frame - g.frame > QUIET then
    local at, hex = SPACE + SLOT * slot, lines[next_line]
    slot, next_line = (slot + 1) % SLOTS, next_line % #lines + 1
    for i = 1, #hex, 2 do memory.writebyte(at + (i - 1) / 2, tonumber(hex:sub(i, i + 1), 16)) end
    memory.writebyte(at + #hex / 2, 0)
    g = { at = at }
    given[y] = g
    wipe(canvas, math.floor(memory.readword(item + 0x12) / 16) % 2 == 1 and 0 or x, y)      -- flag 0x10: x is the middle
  end
  g.frame = L.frame
  if memory.readdword(item + 0x18) == str then memory.writedword(item + 0x18, g.at) end
  memory.writedword(item + 4, g.at)
  restore = { item + 4, str }
end)

L.on_exec(DRAWN, function()      -- the game frees the item's own string later
  if restore then memory.writedword(restore[1], restore[2]) end
  restore = nil
end)
