-- Debug warp: from a cold boot, reach one scene by name. RE notes: docs/re/flow.md. Needs --debugger (exec hooks).
--   python -X utf8 tools/debug/warp.py SCENE                  one scene, with a proof shot
--   scenes: event_N (0-290), shop_N (0-78), facility_N, tutorial_N (town tutorial N), menu_NAME, screen_NAME
--   --var STRINGS=<file> with SCENE='view': the string viewer (tools/debug/view.py writes the file)
-- Addresses are for the dump in rom.sha1.

local CHANGE_PHASE = 0x020327f8   -- arm9: r0 = phase number
local LOAD_EVENT = 0x020ca6c4     -- ov6: bl load EventScriptPack[1][r0]; r10 = script object
local EVENT_LOADED = 0x020ca6c8   -- ov6: r0 = the loaded FBE (AI33 script + YMDH strings)
local LOAD_SHOP = 0x020af630      -- ov6: bl load ShopScriptPack[1][r1]
local TOWN_TUTORIAL = 0x020b4dc4  -- ov6: reads the town's tutorial number
local TOWN_DATA = 0x020f1c6c      -- ov6: [[TOWN_DATA] + 0x14] + 0x1c = tutorial number
local PARAM = 0x020ae504          -- arm9: parameter block of the next phase

local PHASE = { title = 1, night = 2, town = 3, organize = 4, result = 5, event = 6, name = 7, ending = 8,
                wireless = 9 }
local PROLOGUE, TUTORIAL_EVENT, EMPTY_EVENT = 2, 216, 217
local VIEW_HOST = 150             -- an event with an ordinary dialogue box and speaker plate
local TOWN_MENU = 7               -- town tutorial 7 ends on the temple menu
local CREDITS_EVENT = 210
local STAFF_ROLL = 0x020ea118     -- ov6: the staff roll (event script command 127)

local function r(n) return memory.getregister("arm9.r" .. n) end
local function press(n, spec, times)
  for _ = 1, times or 1 do L.press(spec, n); L.press("-", n) end
end
-- cold boot -> logos, movie, title, "new game": ends with the first event script loading (frame ~950)
local function boot() L.load_route(ROOT .. "tools/routes/boot.txt") end
local function to_town_menu()
  press(8, "a", 24)
  L.press("-", 60)
end

-- set by the hook that proves the game loaded what was asked for; no SCENE (save boot checks) has nothing to load
local reached = (SCENE or "") == ""
local skip = false               -- replace the prologue and the night tutorial with an empty event
local event, shop, tutorial, facility, phase_swap

local kind, num = (SCENE or ""):match("^(%a+)_(%d+)$")
local name = (SCENE or ""):match("^%a+_(%a+)$")
kind = kind or (SCENE or ""):match("^(%a+)_") or SCENE
num = tonumber(num)

if kind == "event" then
  event = num
  boot()
elseif SCENE == "view" then
  event = VIEW_HOST
  boot()
  press(8, "a", tonumber(PAGES or 0))
elseif kind == "shop" then
  skip, tutorial, shop = true, TOWN_MENU, num
  boot()
  L.press("-", 60)
elseif kind == "tutorial" then
  skip, tutorial = true, num
  boot()
  press(8, "a", 6)
elseif kind == "facility" then
  skip, tutorial, facility = true, TOWN_MENU, num
  boot()
  to_town_menu()
  press(30, "a")
  L.press("-", 240)
elseif kind == "menu" then
  skip, tutorial = true, TOWN_MENU
  local steps = {
    town = {}, organize = { "a" }, record = { "down", "a" }, help = { "down", "down", "a" },
    daisuke = { "down", "down", "down", "a" }, battle = { "down", "down", "down", "down", "a" }, system = { "x" },
    settings = { "x", "a" }, members = { "x", "down", "a" },
  }
  boot()
  to_town_menu()
  -- short holds: a held d-pad repeats and overshoots
  for _, key in ipairs(assert(steps[name], "warp.lua: no menu " .. tostring(name))) do press(8, key); L.press("-", 30) end
  L.press("-", 120)
elseif kind == "screen" then
  local swaps = { night = PHASE.night, result = PHASE.result, ending = PHASE.ending, wireless = PHASE.wireless }
  if name == "title" or name == "options" then
    reached = true
    -- the boot route up to the title menu, without choosing a new game
    L.press("-", 300); press(6, "start"); L.press("-", 300); press(6, "start"); L.press("-", 120)
    if name == "options" then
      press(8, "down"); L.press("-", 20); press(8, "a"); L.press("-", 120)
    end
  elseif name == "nameentry" then
    skip = true
    boot()
  elseif name == "credits" then
    -- the last event's script starts the staff roll: read through it
    event = CREDITS_EVENT
    boot()
    press(8, "a", 420)
    L.on_exec(STAFF_ROLL, function() reached = true; L.log("STAFFROLL frame " .. L.frame) end)
  else
    phase_swap = assert(swaps[name], "warp.lua: no screen " .. tostring(name))
    boot()
  end
elseif SCENE and SCENE ~= "" then
  error("warp.lua: no scene " .. SCENE)
end

local first_event = true
L.on_exec(LOAD_EVENT, function()
  local n = r(0)
  if event and first_event then
    first_event = false
    memory.setregister("arm9.r0", event)
    memory.writedword(r(10) + 0x3c, event)
    reached = true
    L.log("EVENT " .. event .. " frame " .. L.frame)
  elseif skip and (n == PROLOGUE or n == TUTORIAL_EVENT) then
    memory.setregister("arm9.r0", EMPTY_EVENT)
  end
end)

L.on_exec(TOWN_TUTORIAL, function()
  if tutorial then
    local data = memory.readdword(memory.readdword(TOWN_DATA) + 0x14)
    memory.writedword(data + 0x1c, tutorial)
    if kind == "tutorial" then reached = true end
    if kind == "menu" then reached = true end
  end
end)

local shop_done = false
L.on_exec(LOAD_SHOP, function()
  if shop and not shop_done then
    shop_done, reached = true, true
    memory.setregister("arm9.r1", shop)
    L.log("SHOP " .. shop .. " frame " .. L.frame)
  end
end)

local swapped = false
L.on_exec(CHANGE_PHASE, function()
  local p = r(0)
  if facility and p == PHASE.organize and not swapped then
    swapped = true
    memory.writedword(PARAM, facility)
    reached = true
  elseif phase_swap and p ~= PHASE.title and not swapped then
    swapped = true
    memory.setregister("arm9.r0", phase_swap)
    if PPARAM then memory.writedword(PARAM, PPARAM) end
    reached = true
  elseif kind == "screen" and name == "nameentry" and p == PHASE.name then
    reached = true
  end
  L.log("PHASE " .. r(0) .. " frame " .. L.frame)
end)

-- String viewer: every slot of the host event's string table points at the requested strings, in turn.
if SCENE == "view" then
  local lines = {}
  for line in io.lines(STRINGS) do
    lines[#lines + 1] = (line:gsub("%x%x", function(h) return string.char(tonumber(h, 16)) end))
  end
  local done = false
  L.on_exec(EVENT_LOADED, function()
    if done then return end
    done = true
    local fbe = r(0)
    local ymdh = fbe + memory.readdword(fbe + 24)  -- entry 1 of the archive
    assert(memory.readdword(ymdh) == 0x48444d59, "warp.lua: no YMDH in the host event")
    local count = memory.readdword(ymdh + 4)
    local table_at = ymdh + memory.readdword(ymdh + 8)
    local size = memory.readdword(fbe + 28)
    local at = table_at + 4 * count
    local offsets = {}
    for i, text in ipairs(lines) do
      offsets[i] = at - ymdh
      assert(at + #text + 1 <= ymdh + size, "warp.lua: the strings do not fit the host's table, view fewer")
      for j = 1, #text do memory.writebyte(at + j - 1, text:byte(j)) end
      memory.writebyte(at + #text, 0)
      at = at + #text + 1
    end
    for k = 0, count - 1 do memory.writedword(table_at + 4 * k, offsets[k % #offsets + 1]) end
    L.log("VIEW " .. #lines .. " strings frame " .. L.frame)
  end)
end

local last
L.on_frame(function(n)
  if n % 100 == 0 then  -- for picking a new scene's flag in scenes.tsv
    L.log(string.format("STATE frame %d phase=%x param=%x event=%x", n, memory.readbyte(0x020ae4f0),
                        memory.readbyte(PARAM), memory.readbyte(0x021cbbdc)))
  end
  if not SCENE_FLAG then return end
  local ok = reached and memory.readbyte(SCENE_FLAG) == SCENE_VAL
  if ok ~= last then
    L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
    last = ok
  end
end)
