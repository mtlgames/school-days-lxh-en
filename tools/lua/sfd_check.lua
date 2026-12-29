-- CRI Sofdec runtime error monitor for School Days LxH (PS2).
-- Logs "SFD_ERROR ..." if criErr_Call (0x172b48) is invoked or MWSFD_STAT_ERROR (4) is set.
local GP = 0x2560f0
local function rd(a) return pcsx2.read32(GP + a) & 0xffffffff end
local function cstr(a)
  a = a & 0xffffffff
  if a < 0x100000 or a >= 0x2000000 then return string.format("0x%x", a) end
  local out = {}
  for i = 0, 160 do
    local b = pcsx2.read8(a + i)
    if b == 0 then break end
    out[#out + 1] = string.char(b)
  end
  return table.concat(out)
end

local err_seen = false
L.on_exec(0x172b48, function()
  local msg = cstr(pcsx2.get_reg("a0"))
  -- Ignore non-fatal warnings and idle-handle polls from the game's own movie wrapper
  if msg:sub(1, 1) == "W" or msg:find("handle is invalid", 1, true) then return end
  err_seen = true
  L.log(string.format("SFD_ERROR f=%d ra=%x msg=%q", L.frame, pcsx2.get_reg("ra") & 0xffffffff, msg))
end)

L.on_frame(function(n)
  if n >= 300 and n % 30 == 0 then
    local s0, s1 = rd(-0x76f8), rd(-0x76f4)
    if (s0 == 4 or s1 == 4) and not err_seen then
      err_seen = true
      L.log(string.format("SFD_ERROR f=%d stat s0=%d s1=%d", n, s0, s1))
    end
  end
end)
