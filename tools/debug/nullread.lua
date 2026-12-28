-- ARM9 reads and writes through a null pointer (addresses 0 to 0x00ffffff): no memory lies there, so a console stops with a
-- data abort, while DeSmuME reads on (issue #1). Needs --debugger; tools/tour.py and tools/menutour.py load it and fail on
-- a hit. By hand: `emu.py ROM --debugger --script tools/debug/nullread.lua --out DIR ...`
-- NULLREAD|NULLWRITE <frame> <address> pc=<instruction> lr=<lr>, each instruction and lr once.
-- The ARM7 has its BIOS there and fires the same hook: a hit counts only when the instruction the ARM9 is at loads or
-- stores through a register that holds about this address, and never at 0x18-0x37, where the ARM7's interrupt code lies.
local seen = {}
local function reg(n) return memory.getregister("arm9.r" .. n) end
local function bits(word, low, count) return math.floor(word / 2 ^ low) % 2 ^ count end

local function through(at, addr)
  if at < 0x02000000 or at >= 0x02400000 then return false end
  local word = memory.readdword(at)
  local class = bits(word, 25, 3)
  -- 2, 3: ldr/str; 4: ldm/stm; 0 with bits 7 and 4 set: ldrh, ldrsb, ldrsh, ldrd and their stores
  if not (class == 2 or class == 3 or class == 4
          or class == 0 and bits(word, 7, 1) == 1 and bits(word, 4, 1) == 1 and bits(word, 5, 2) > 0) then return false end
  local base = bits(word, 16, 4)
  return base < 15 and math.abs(reg(base) - addr) <= 0x1000
end

local function hit(kind)
  return function(addr)
    addr = addr or 0
    if addr >= 0x18 and addr < 0x38 then return end
    local pc, lr = memory.getregister("arm9.r15"), memory.getregister("arm9.r14")
    for back = 4, 12, 4 do     -- how far r15 is ahead depends on when the hook fires
      if through(pc - back, addr) then
        local key = kind .. pc .. ":" .. lr
        if not seen[key] then
          seen[key] = true
          L.log(string.format("%s %d %08x pc=%08x lr=%08x", kind, L.frame, addr, pc - back, lr))
        end
        return
      end
    end
  end
end
L.on_read(0x00000000, 0x00ffffff, hit("NULLREAD"))
L.on_write(0x00000000, 0x00ffffff, hit("NULLWRITE"))
