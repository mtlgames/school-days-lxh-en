-- Logs the script position each time the game fills a save slot from it, which it also does right after loading one
-- (tools/debug/save_cross.py). Offsets are of the file in memory, so of this build's script.
local function rd(a) return pcsx2.read32(0x2560f0 + a) & 0xffffffff end
L.on_exec(0x14b850, function()
  L.log(string.format("SLOT script %d at %x", rd(-0x7584), rd(-0x73b4) - rd(-0x74b4)))
end)
