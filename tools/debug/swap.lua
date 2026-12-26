-- Shows strings no walk reaches: the game's own code draws them, only the table, row or layout number is changed.
-- SWAP picks which: quote45, quote47 (character lines), skill28, building2, loot31, levelup25 (tools/menutour.py).
local function set(r, v) memory.setregister("arm9." .. r, v) end
local function quote(tab, row)
  L.on_exec(0x0203f7f4, function() set("r1", tab); set("r2", row) end)
end
local swaps = {
  quote45 = function() quote(45, 13) end,
  quote47 = function() quote(47, 14) end,
  skill28 = function() L.on_exec(0x0203f854, function() set("r0", 28) end) end,
  building2 = function()
    L.on_exec(0x020553a4, function() memory.writedword(memory.getregister("arm9.r0") + 0x1a8, 2) end)
  end,
  loot31 = function()   -- the loot list's layout 030 -> 031: r2 = its offset in the archive at r3
    L.on_exec(0x020af9e0, function()
      if memory.readdword(0x020af9e0) == 0xe3a01000 then
        set("r2", memory.readdword(memory.getregister("arm9.r3") + 0x108))
      end
    end)
  end,
  hurt = function()   -- the report's member page: one byte per member at r0 (missing 1, hurt 8, critical 0x10, tired 0x20,
    -- weak 0x40, upset 0x80), so the first members show every badge
    local done = false
    L.on_exec(0x020bc258, function()   -- counts the page's rows
      if done or memory.readdword(0x020bc258) ~= 0xe92d4070 then return end
      done = true
      for i, v in ipairs({ 0x08, 0x20, 0x10, 0x40, 0x80, 0x01, 0xa8 }) do
        memory.writebyte(memory.getregister("arm9.r0") + i - 1, v)
      end
      L.log("HURT filled " .. L.frame)
    end)
  end,
  plates = function()   -- the town's name plates, a set nothing was seen to load: number 43 of TownObject.fbe instead of
    -- the object asked for (r4 at 0x02045520), each new sprite with the next name
    L.on_exec(0x02045520, function()
      L.log("TOWNOBJECT " .. memory.getregister("arm9.r4") .. " frame " .. L.frame)
      set("r4", 43)
    end)
    local name = -1
    L.on_exec(0x020209d4, function()       -- r0 = the set's animations (their number first), r1 = which
      if memory.readword(memory.getregister("arm9.r0")) == 19 then
        name = (name + 1) % 19
        set("r1", name)
        L.log("PLATE " .. name .. " frame " .. L.frame)
      end
    end)
  end,
  levelup25 = function()   -- the level-up list's layout 033 -> 025
    L.on_exec(0x020b2018, function()
      if memory.readdword(0x020b2014) % 0x1000 ~= 0x118 then return end
      local base = memory.getregister("arm9.r3")
      for _, r in ipairs({ "r0", "r1", "r2", "r3" }) do
        if memory.getregister("arm9." .. r) == memory.readdword(base + 0x118) then
          set(r, memory.readdword(base + 0xd8))
        end
      end
    end)
  end,
}
-- sweep:TABLE:FROM-TO hands the screen the table's next rows at every redraw: each row it asks for becomes the next one
-- not shown yet, the same one until the screen has been quiet for 10 frames. The getters take the row in r0
-- (docs/re/flow.md, Tables).
local GETTER = { ["013"] = 0x0203ee18, ["032"] = 0x0203ee30, ["029"] = 0x0203ee64, ["011"] = 0x0203ee7c,
                 ["003"] = 0x0203ee94, ["010"] = 0x0203eeac, ["000"] = 0x0203eec4, ["015"] = 0x0203f3d0,
                 ["028"] = 0x0203f230, ["012"] = 0x0203eedc, ["044"] = 0x0203f7c8, ["045"] = 0x0203f800, ["046"] = 0x0203f7e4,
                 ["047"] = 0x0203f81c, attack = 0x0203f838, attack_help = 0x0203f854,
                 -- ExplanationData by file: name the item table beside it and both get the same row
                 expl0 = 0x0203fa64, expl1 = 0x0203fa78, expl2 = 0x0203fa8c, expl3 = 0x0203faa0, expl4 = 0x0203fab4,
                 expl5 = 0x0203fac8, expl8 = 0x0203fadc, expl9 = 0x0203fb18 }
-- sweep:TABLE:FROM-TO@FRAME starts at that frame: a book tab picks its rows by kind when it opens and needs the real ones.
local function sweep(tables, from, to, start)
  local rows, next_row, last = {}, from, -100
  local function give()
    if L.frame < start then return end
    if L.frame - last > 10 then rows = {} end
    last = L.frame
    local row = memory.getregister("arm9.r0")
    if not rows[row] then
      rows[row] = next_row
      next_row = next_row < to and next_row + 1 or from
    end
    set("r0", rows[row])
  end
  for name in tables:gmatch("[^,]+") do L.on_exec(assert(GETTER[name], "swap.lua: no table " .. name), give) end
end

-- cells:COUNT:FROM-TO gives the sprites of the set with COUNT sequences the next sequence (a redrawn label, gfx/texts.tsv)
-- each time the game sets one. 0x02074d08 (arm9): r0 = animation (bank at +0x68, its first halfword counts the sequences),
-- r1 = sequence. Every COUNT and sequence seen goes to the log once; COUNT 0 changes nothing.
local function cells(count, from, to)
  local next_cell, logged = from, {}
  L.on_exec(0x02074d08, function()
    local a = memory.getregister("arm9.r0")
    if memory.readdword(a + 0x58) ~= 0x4d414352 then return end
    local n, r1 = memory.readword(memory.readdword(a + 0x68)), memory.getregister("arm9.r1")
    if not logged[n .. " " .. r1] then
      logged[n .. " " .. r1] = true
      L.log(string.format("CELL %d of %d frame %d", r1, n, L.frame))
    end
    if n == count then
      set("r1", next_cell)
      next_cell = next_cell < to and next_cell + 1 or from
    end
  end)
end

-- shopmenu:N makes the menu of any facility that of facility N (4 tavern, 5 smithy, 6 lab, 7 clinic, 8 depot; r1 of the
-- builder in overlay 6).
local shop = SWAP:match("^shopmenu:(%d)$")
local tables, from, to, start = SWAP:match("^sweep:([%w_,]+):(%d+)%-(%d+)@?(%d*)$")
local count, first, last = SWAP:match("^cells:(%d+):(%d+)%-(%d+)$")
if count then
  cells(tonumber(count), tonumber(first), tonumber(last))
elseif shop then
  L.on_exec(0x020e5464, function()
    if memory.readdword(0x020e5464) == 0xe92d4ff8 then set("r1", tonumber(shop)) end
  end)
elseif tables then
  sweep(tables, tonumber(from), tonumber(to), tonumber(start) or 0)
else
  assert(swaps[SWAP], "swap.lua: no swap " .. tostring(SWAP))()
end
