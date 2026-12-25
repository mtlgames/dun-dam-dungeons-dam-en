-- Plays scripts from their first command to their last, one shot per message page (tools/tour.py runs it).
--   JOBS = file with one script per line: name, pack (event | chara | shop), number, count of LINE and CHOICE commands
--   STATE = state saved just before the first event loads: each script starts from it, one after the other
-- Only the message commands run. Jumps, calls, scenery and sound are skipped, so a script goes straight down through
-- both sides of every branch and never waits for an actor that is not there.
-- Log, per script: SCRIPT <name>, LOADED, ROW <LINE|NAME|CHOICE> <string number>, PAGE <shot> <string numbers>,
-- DONE or STUCK. Shots: OUT/<name>_p0001.png on.
-- RE notes: docs/re/flow.md, Scripts.

local LOAD_PACK = 0x0205e5d8        -- arm9: r0 = pack name, r1 = script number, r2 = heap
local PACK_NAMES = { event = 0x0209b2e0, chara = 0x0209b27c, shop = 0x020ee62c }
local RUN_COMMAND = 0x0203dec8      -- arm9: blx r1 (handler); r5 = script state {code, .., pc u16 at +6, table at +0x28}
local EVENT_COMMANDS = 0x020f0848   -- ov6: the handler table events, characters and shops share
local SKIP = 0x0204fbd0             -- arm9: a handler that only reads its argument and goes on
local LINE, NAME, CHOICE, CHOOSE, WAIT, END = 19, 21, 60, 61, 91, 6
local RUNS = { [LINE] = "LINE", [NAME] = "NAME", [CHOICE] = "CHOICE", [CHOOSE] = "CHOOSE", [WAIT] = "WAIT" }
local WAIT_KEY = 0x020c6954         -- ov6: the handler of WAIT
local ENDS_BRANCH = { [3] = true, [5] = true, [END] = true, [92] = true }   -- jump, return, end, wait N frames
for op = 15, 22 do RUNS[op] = RUNS[op] or "WINDOW" end

local AGAIN, HOLD = 12, 4               -- frames: from one A to the next while text is typed, a press
local CHOICE_OPEN = 50                  -- frames until a choice window is open
local NO_MARKER = 400                   -- frames without the "A" marker: shoot the page as it is and log NOMARK
local NO_KEY = 1500                     -- the same for a page left to type itself out (7 frames a letter)
local DRAWN = 5                       -- frames drawn before a shot; the others are skipped (three times faster)
local QUIET, GIVE_UP = 45, 360          -- frames without a command: press A again; stop

local function r(n) return memory.getregister("arm9.r" .. n) end
local function set(n, v) memory.setregister("arm9.r" .. n, v) end

local jobs, at_job = {}, 0
for line in io.lines(JOBS) do
  local name, pack, number, count = line:match("^(%S+) (%S+) (%d+) (%d+)$")
  jobs[#jobs + 1] = { name = name, pack = assert(PACK_NAMES[pack]), number = tonumber(number), count = tonumber(count) }
end

local job                               -- the script being played
local loaded, lit                       -- its pack entry was asked for; the screen is on
local rows, shown, pages                -- string numbers of the page being built, messages seen, shots taken
local phase, since, quiet               -- run | typing | shoot | typed; frames in it; frames without a command
local choosing                          -- the page is a choice window
local early, tries = false, 0           -- a page was closed before its shot: play the script again; how often so far
local own = {}                          -- pages that close by themselves: {page: {at = frames until then}}
local fresh = true                      -- the last page's "A" marker is gone, so the next one is this page's
local over                              -- frames since the script was done

local function start()
  if early and tries < 6 then
    tries = tries + 1
    L.log("EARLY " .. job.name .. " try " .. tries)
  else
    at_job, tries, own = at_job + 1, 0, {}
  end
  early, fresh = false, true
  job = jobs[at_job]
  if not job then return L.stop() end
  loaded, lit, rows, shown, pages, phase, since, quiet, choosing, over = false, false, {}, 0, 0, "run", 0, 0, false, nil
  L.log("SCRIPT " .. job.name)
  L.load_state(STATE)
end

L.on_exec(LOAD_PACK, function()
  if not job or loaded then return end
  loaded = true
  set(0, job.pack)
  set(1, job.number)
  L.log("LOADED " .. job.name .. " frame " .. L.frame)
end)

-- The screen is dark until a script fades it in, and character scripts leave that to the scene that calls them: before
-- the first command, run the fade-in (one frame long) and come back to the same place.
local FADE_IN = 0x020c7b34          -- ov6: command 82 {frames, 0}
local COMMAND_DONE = 0x0203decc     -- arm9: r0 = what the handler returned; 2 = run the command at pc
local SCRATCH = 0x020ae734          -- arm9: the buffer strings are expanded in, free until the first message
L.on_exec(COMMAND_DONE, function()
  if lit == "now" then lit = true; set(0, 2) end
end)

local function page_ends(is_choice)
  phase, since, choosing = "typing", 0, is_choice
end

-- The script went on before the page was shot. Either an A went out just as the page was finished (phase shoot, typed):
-- the next run presses at other times. Or the page closes by itself once it is typed: the next run leaves it alone and
-- sees when that is, the one after shoots just before.
local function closed()
  if phase == "typing" then
    pages = pages + 1
    local plan = own[pages]
    if not plan then
      own[pages], early = {}, true
    elseif not plan.at then
      plan.at, early = since, true
    end
    L.log("CLOSED page " .. pages .. " after " .. since .. " strings " .. table.concat(rows, ","))
    rows, fresh = {}, false
  elseif phase == "shoot" or since < 2 then
    early = true
  end
  phase, since = "run", 0
end

L.on_exec(RUN_COMMAND, function()
  local state = r(5)
  if not loaded or memory.readdword(state + 0x28) ~= EVENT_COMMANDS then return end
  if not lit then
    lit = "now"
    memory.writedword(SCRATCH, 0x00010001); memory.writedword(SCRATCH + 4, 0x00000001)
    memory.writedword(r(4) + 4, SCRATCH)   -- r4 = {state, arguments} for the handler; set again for every command
    -- the entry point may lie behind the subroutines (event 210): start at the first command, whose place is at +4
    memory.writeword(state + 6, memory.readword(memory.readdword(state) + 4))
    set(1, FADE_IN)
    return
  end
  local at = memory.readdword(state) + memory.readword(state + 6)
  local op = memory.readword(at)
  if phase ~= "run" and not over then closed() end
  local name = RUNS[op]
  if ENDS_BRANCH[op] and #rows > 0 and phase == "run" then
    -- lines whose wait command lies behind the jump: wait for the key here, or the next branch's lines land on them
    quiet = 0
    page_ends(false)
    return set(1, WAIT_KEY)
  end
  if op == END and shown >= job.count then return end
  if not name then return set(1, SKIP) end
  if op ~= CHOOSE then quiet = 0 end   -- a choice runs its command again on every frame
  if (op == WAIT or op == CHOOSE) and #rows > 0 and phase == "run" then page_ends(op == CHOOSE) end
  if op == LINE or op == NAME or op == CHOICE then
    local number = memory.readword(at + 6)   -- u16 command, u16 count, then the first argument: u16 kind, u16 value
    L.log("ROW " .. name .. " " .. number)
    if op ~= NAME then
      shown = shown + 1
      rows[#rows + 1] = number
    end
  end
end)

-- The "A" sprite at 232,176 on the upper screen (further left in a shout box): the game shows it once the whole page
-- is typed.
local function marker()
  for i = 0x07000000, 0x070003f8, 8 do
    local a0, a1 = memory.readword(i), memory.readword(i + 2)
    local x = a1 % 512
    if a0 % 256 == 176 and x >= 222 and x <= 234 and math.floor(a0 / 256) % 4 ~= 2 then return true end   -- 2: hidden
  end
  return false
end

local function press()
  L.press("a", HOLD); L.press("-", 2)
end

L.on_frame(function()
  if not job and at_job == 0 then return start() end
  if not job or not loaded then return end
  if over then
    over = over + 1
    if over > 2 * HOLD then start() end   -- the last press is over
    return
  end
  if phase == "run" and shown >= job.count and #rows == 0 then
    L.log((early and "CUT frame " or "DONE frame ") .. L.frame)
    over = 0
    return
  end
  since, quiet = since + 1, quiet + 1
  L.skip_render(phase ~= "shoot")
  local marked = marker()
  if not marked then fresh = true end
  if phase == "typing" then
    local ready, plan = false, own[pages + 1]
    if choosing then
      ready = since >= CHOICE_OPEN
    elseif plan then
      ready = plan.at and since == plan.at - DRAWN - 1   -- a blank page is closed before that: no shot
    else
      ready = fresh and marked
    end
    if not ready and since >= (plan and NO_KEY or NO_MARKER) then
      L.log("NOMARK " .. job.name .. " page " .. pages + 1)
      ready = true
      own[pages + 1] = nil   -- a narration box: it has no marker, but waits for the key all the same
    end
    if ready then
      phase, since = "shoot", 0
      L.skip_render(false)
    elseif not choosing and not plan and since % (AGAIN + tries) == 0 then  -- a choice types nothing: A would answer it
      press()
    end
  elseif phase == "shoot" and since == DRAWN then
    pages = pages + 1
    local shot = string.format("%s_p%04d.png", job.name, pages)
    L.shot(shot)
    L.log("PAGE " .. shot .. " " .. table.concat(rows, ","))
    rows, phase, since, fresh = {}, own[pages] and "run" or "typed", 0, false
  elseif phase == "typed" and since == 2 then
    press()
    phase = "run"
  elseif phase == "run" and quiet > 0 and quiet % QUIET == 0 then
    press()
    if quiet >= GIVE_UP then
      L.log("STUCK frame " .. L.frame .. " after " .. shown .. " of " .. job.count)
      over = 0
    end
  end
end)
