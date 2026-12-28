-- Draw-list use per frame (docs/re/font.md): logs each new peak of the bytes written to the frame's packet buffer.
--   emu.py ISO --out DIR --state-in work/states/backlog.p2s --script tools/debug/packets.lua --frames 60
-- PACK gp-0x7800 = write pointer; gp-0x7828 / gp-0x7824 = the two buffers, used in turn. The sample is taken where
-- 00109a60, 00109d18 and 00109de8 (or their replacements) draw a glyph, so only text is counted up to.
local GP = 0x2560f0
local function rd(a) return pcsx2.read32(GP + a) & 0x1fffffff end
local peak, shown = 0, false
for _, glyph in ipairs({ 0x1057e8, 0x107cd0 }) do
  L.on_exec(glyph, function()
    local a, b, p = rd(-0x7828), rd(-0x7824), rd(-0x7800)
    if not shown then
      shown = true
      L.log(string.format("BUFFERS %x %x size %d", a, b, b - a))
    end
    local used = p - (p >= b and b or a)
    if used > peak then peak = used end
  end)
end
local last = 0
L.on_frame(function(n)
  if peak > last then
    last = peak
    L.log(string.format("PEAK frame %d %d bytes", n, peak))
  end
end)
