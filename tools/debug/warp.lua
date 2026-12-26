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
  press(8, "a", tonumber(TOWN_PRESSES or 24))  -- English takes longer to type out: regen.py passes its own count
  L.press("-", 60)
end

-- set by the hook that proves the game loaded what was asked for; no SCENE (save boot checks) has nothing to load
local reached = (SCENE or "") == ""
local skip = false               -- replace the prologue and the night tutorial with an empty event
local event, shop, tutorial, facility, phase_swap
local number_at                  -- where the event number lies, seen by the load hook

local kind, num = (SCENE or ""):match("^(%a+)_(%d+)$")
local name = (SCENE or ""):match("^%a+_(%a+)$")
kind = kind or (SCENE or ""):match("^(%a+)_") or SCENE
num = tonumber(num)
local mode                       -- facility_N_M: facility N opened in its mode M (docs/re/flow.md, Facilities)
if kind == "facility" and not num then
  num, mode = SCENE:match("^facility_(%d+)_(%d+)$")
  num, mode = tonumber(num), tonumber(mode)
end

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
    number_at = r(10) + 0x3c
    memory.writedword(number_at, event)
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

-- --var RICH=1: money, five of every usable item, material and gem, and a full monster record, so that no list is empty
local PLAYER = 0x020acb78         -- arm9: player data (docs/re/flow.md, Player data)
local function rich()
  memory.writedword(PLAYER + 0x1938, 5000000)
  for i = 0, 60 do memory.writeword(PLAYER + 0xe7c + 2 * i, 5) end
  for i = 0, 8, 4 do memory.writedword(PLAYER + 0xe70 + i, 0xffffffff) end
  for i = 0x185a, 0x18c4 do memory.writebyte(PLAYER + i, 0xff) end   -- encyclopedia: two "seen" bits per item
  for i = 0x18c5, 0x18ed do memory.writebyte(PLAYER + i, 100) end    -- bestiary: percent known per monster
  local progress = memory.readdword(PLAYER + 0x1920)                 -- bits 13-16: dungeons reached (10 = all)
  memory.writedword(PLAYER + 0x1920, progress + (10 - math.floor(progress / 0x2000) % 16) * 0x2000)
end

-- --var STRESS=1 (with RICH): the widest of everything. All 6 x 100 gear slots of the depot full, the items with the
-- longest names first, the widest prefixes, +9, some worn; every member named with eight wide letters; the most money.
-- STRESS=5: the same with +5 to +1, the levels the lists of worn gear write behind the name (0x0205091c).
-- Gear: 4 bytes {kind + 16 * N of "+N", row, prefix, quality}, an array of 100 for each kind (docs/re/flow.md).
local GEAR = { { 3, 0xefa, 178, { 145, 22, 56, 147 } }, { 4, 0x108a, 32, { 29, 26, 13, 14 } },
               { 5, 0x121a, 64, { 60, 63, 59, 41 } }, { 6, 0x13aa, 64, { 60, 63, 59 } },
               { 7, 0x153a, 64, { 60, 63, 41, 59 } }, { 8, 0x16ca, 27, { 23, 24, 14, 15 } } }
local PREFIXES = { 48, 37, 30, 64, 55 }
local MEMBERS, MEMBER, NAME_BYTES = 0x10, 0x34, 16      -- ten records that start with the name; the hero's name is at 0
local stress_done = false
local function stress()
  memory.writedword(PLAYER + 0x1938, 9999999)
  if stress_done then return end
  stress_done = true
  for _, g in ipairs(GEAR) do
    local kind, at, rows, widest = g[1], g[2], g[3], g[4]
    for i = 0, 99 do
      local row = widest[i + 1] or math.floor(i * rows / 100) + 1
      local a = PLAYER + at + 4 * i
      memory.writebyte(a, kind + 16 * (STRESS == 1 and 9 or STRESS - i % STRESS))
      memory.writebyte(a + 1, row)
      memory.writebyte(a + 2, PREFIXES[i % #PREFIXES + 1])
      memory.writebyte(a + 3, i % 3 == 0 and 35 or 100)
    end
  end
  local function rename(a)
    if memory.readbyte(a) == 0 then return false end
    for i = 0, NAME_BYTES - 1 do memory.writebyte(a + i, i < 8 and (i % 2 == 0 and 0x4d or 0x57) or 0) end
    return true
  end
  rename(PLAYER)
  -- level 28 and every job known: Change Jobs lists members of level 20-39 (0x020c3db8, 0x020371ac)
  for m = 0, 9 do
    if rename(PLAYER + MEMBERS + MEMBER * m) then memory.writebyte(PLAYER + MEMBERS + MEMBER * m + 0x2b, 28) end
  end
  memory.writedword(PLAYER + 0x1900, bit.bor(memory.readdword(PLAYER + 0x1900), 0x01ffffff))
end

-- The daily report (ov5) shows its pages from story steps 2 (level up, town funds), 4, 8 (items to take home) and 18 on.
local STORY_STEP = 0x020ae9a8

-- --var PROGRESS=1: the end of the story. No ruined building, two damaged ones, every exploration mission, a known
-- dungeon with every room seen, a late story step (docs/re/flow.md, Progress)
local BUILDINGS, MISSIONS, DUNGEON = 0x020ad948, 0x020ae48c, 0x020ae498
local progress_done = false
local function progress()
  memory.writeword(STORY_STEP, 200)
  if progress_done then return end
  progress_done = true
  for b = 0, 9 do
    local a = BUILDINGS + 16 * b
    local flags = memory.readbyte(a + 12)
    memory.writebyte(a + 12, flags - flags % 2)
    memory.writeword(a + 8, (b == 2 or b == 8) and 40 or 100)
  end
  for m = 1, 10 do memory.writebyte(MISSIONS + m, 1) end
  local d = memory.readdword(DUNGEON)
  if math.floor(d / 0x400) % 2 == 1 then memory.writedword(DUNGEON, d - 0x400) end
  memory.writedword(DUNGEON + 4, 0xffffffff)
  memory.writedword(DUNGEON + 8, 0xffffffff)
end

-- The bestiary and the encyclopedia are one screen with a mode word (0, 1); facility 9 of the scene list is mode 1.
local BESTIARY, ENCYCLOPEDIA = 8, 9
-- The other facilities have one too (docs/re/flow.md, Facilities). Opener (ov6) = offset of the mode in the struct at r1.
local OPEN = { [0x020bb788] = 4, [0x020bb00c] = 4, [0x020bb9ec] = 4, [0x020bb368] = 4, [0x020b7eac] = 0,
               [0x020b9c4c] = 0 }
if facility == ENCYCLOPEDIA then mode = 1 end
if mode then
  for open, at in pairs(OPEN) do
    L.on_exec(open, function()
      L.log(string.format("FACILITY %08x mode %d", open, memory.readdword(r(1) + at)))
      memory.writedword(r(1) + at, mode)
    end)
  end
end

local swapped = false
L.on_exec(CHANGE_PHASE, function()
  local p = r(0)
  if RICH and p ~= PHASE.title then rich() end
  if STRESS and (p == PHASE.town or p == PHASE.organize or p == PHASE.night) then stress() end
  if PROGRESS and (p == PHASE.town or p == PHASE.organize or p == PHASE.night) then
    progress()
    if kind == "menu" then reached = true end   -- no tutorial at the late step, so its hook does not run
  end
  if RICH and phase_swap == PHASE.result then memory.writeword(STORY_STEP, 20) end
  if facility and p == PHASE.organize and not swapped then
    swapped = true
    memory.writedword(PARAM, facility == ENCYCLOPEDIA and BESTIARY or facility)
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

if DRAWLOG then dofile(ROOT .. "tools/debug/drawlog.lua") end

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

-- The event number lies in the heap, which moves with the size of the English text: 0x021cbbdc in scenes.tsv is its
-- address in the original ROM, number_at the one the load hook saw.
local EVENT_NUMBER = 0x021cbbdc
local function heap(address) return address == EVENT_NUMBER and number_at or address end

local last
L.on_frame(function(n)
  if n % 100 == 0 then  -- for picking a new scene's flag in scenes.tsv
    L.log(string.format("STATE frame %d phase=%x param=%x event=%x", n, memory.readbyte(0x020ae4f0),
                        memory.readbyte(PARAM), memory.readbyte(heap(EVENT_NUMBER))))
  end
  if not SCENE_FLAG then return end
  local ok = reached and memory.readbyte(heap(SCENE_FLAG)) == SCENE_VAL
  if ok ~= last then
    L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
    last = ok
  end
end)
