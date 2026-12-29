-- Runtime text coverage + leftover-Japanese monitor for School Days LxH (English build).
-- Logs "TEXT <hex>" whenever DrawLine or DrawLog draws a mapped ELF string, chapter title, or speaker name.
-- Also logs "JP_DRAWN" if any 2-byte Shift-JIS character is ever passed to DrawLine/DrawLog on the English build.
-- Requires ELF_MAP='<abs path to elf_map.lua>' (from tools/strings_export.py).

local map = ELF_MAP and dofile(ELF_MAP) or { addrs = {}, titles = {}, names = {} }
local seen = {}
local jp_seen = {}

local function emit(id)
  if not seen[id] then
    seen[id] = true
    L.log(string.format("TEXT %x", id))
  end
end

local function read_cstr(a)
  local bytes = {}
  for i = 0, 255 do
    local b = pcsx2.read8(a + i)
    if b == 0 then break end
    bytes[#bytes + 1] = b
  end
  return bytes
end

local function check_drawn(a)
  a = a & 0xffffffff
  if a < 0x100000 or a >= 0x2000000 then return end
  -- 1. Direct ELF string address match
  local eid = map.addrs[a]
  if eid then emit(eid) end
  local bytes = read_cstr(a)
  if #bytes == 0 then return end
  -- 2. Check for 2-byte Shift-JIS characters (lead byte 0x81..0x9f or 0xe0..0xfc)
  local i = 1
  while i <= #bytes do
    local b = bytes[i]
    if (b >= 0x81 and b <= 0x9f) or (b >= 0xe0 and b <= 0xfc) then
      local key = string.format("%x:%02x%02x", a, b, bytes[i + 1] or 0)
      if not jp_seen[key] then
        jp_seen[key] = true
        L.log("JP_DRAWN " .. key)
      end
      i = i + 2
    else
      i = i + 1
    end
  end
  -- 3. String-based matches for formatted/copied buffers (titles, speaker names, percent, unknown '?')
  local chars = {}
  for j = 1, #bytes do chars[j] = string.char(bytes[j]) end
  local s = table.concat(chars)
  local tids = map.titles[s]
  if tids then
    for _, id in ipairs(tids) do emit(id) end
  end
  local nids = map.names[s]
  if nids then
    for _, id in ipairs(nids) do emit(id) end
  end
  local eids = map.endings and map.endings[s]
  if eids then
    for _, id in ipairs(eids) do emit(id) end
  end
  -- Backlog draws speaker with brackets "[Name]" or as separate "[","Name","]"
  local inner = s:match("^%[(.-)%]$")
  if inner then
    emit(0x24e528)
    emit(0x24e530)
    local inids = map.names[inner]
    if inids then
      for _, id in ipairs(inids) do emit(id) end
    end
  end
  if s:match("^Endings unlocked:") then emit(0x23f918) end
  if s:match("^%?+$") then emit(0x24e6d0) end
end

local hooked = false
L.on_frame(function(n)
  if hooked then return end
  -- Wait until ELF is loaded (0x109a60 has j DrawLine = 0x08xxxxxx)
  local insn = pcsx2.read32(0x109a60) & 0xffffffff
  if (insn >> 26) == 2 then
    hooked = true
    local draw_line = (insn & 0x03ffffff) << 2
    local log_insn = pcsx2.read32(0x109de8) & 0xffffffff
    local draw_log = (log_insn & 0x03ffffff) << 2
    L.on_exec(draw_line, function() check_drawn(pcsx2.get_reg("a0")) end)
    L.on_exec(draw_log, function() check_drawn(pcsx2.get_reg("a0")) end)
    L.log(string.format("TEXTCOV hooked DrawLine=%x DrawLog=%x", draw_line, draw_log))
  end
end)
