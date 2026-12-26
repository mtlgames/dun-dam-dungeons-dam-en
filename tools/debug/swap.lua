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

-- shopmenu:N makes the menu of any facility that of facility N (4 tavern, 5 smithy, 6 lab, 7 clinic, 8 depot; r1 of the
-- builder in overlay 6).
local shop = SWAP:match("^shopmenu:(%d)$")
local tables, from, to, start = SWAP:match("^sweep:([%w_,]+):(%d+)%-(%d+)@?(%d*)$")
if shop then
  L.on_exec(0x020e5464, function()
    if memory.readdword(0x020e5464) == 0xe92d4ff8 then set("r1", tonumber(shop)) end
  end)
elseif tables then
  sweep(tables, tonumber(from), tonumber(to), tonumber(start) or 0)
else
  assert(swaps[SWAP], "swap.lua: no swap " .. tostring(SWAP))()
end
