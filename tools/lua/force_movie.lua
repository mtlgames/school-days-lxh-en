-- Override the next op 79 (play movie) argument in memory to FORCE_MOVIE (e.g. 836 for staffroll_01).
local GP = 0x2560f0
local STEP = 0x14c158
local done = false
L.on_exec(STEP, function()
  if done or not FORCE_MOVIE then return end
  local pc = pcsx2.read32(GP - 0x73b4) & 0xffffffff
  if pc < 0x100000 or pc >= 0x2000000 then return end
  local op = pcsx2.read8(pc) & 0x7f
  if op == 0x79 then
    local idx = tonumber(FORCE_MOVIE)
    pcsx2.write8(pc + 1, idx & 0xff)
    pcsx2.write8(pc + 2, (idx >> 8) & 0xff)
    done = true
    L.log(string.format("FORCE_MOVIE patched op 79 at %x -> %d", pc, idx))
  end
end)
