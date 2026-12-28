-- Debug warp (PS2): cold boot, skip the logos, land on a menu or in any script. Notes: docs/re/debug.md.
--   emu.py ISO --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='s1_1'" --frames 1500 --shot-every 100
-- SCENE: a name in SCENES, or a raw form (file-safe, scenes.tsv uses them as they are):
--   mode_<N>                main mode: 1 title, 5 ending list, 6 episode menu, 7 options, 8 music, 9 game
--   s<L>_<NUM>              script NUM of layer L (1 = SN.AFS, 2 = SN2.AFS); numbers: tools/debug/scripts.py find NAME
--   s<L>_<NUM>_<HEX>        the same, from the instruction at that file offset (tools/scn.py dump)
--   r2_<NUM>                the same, as the ending list replays it (no saving; the end goes back to the list)
--   view                    string viewer:--var "VIEW='<abs path>.lua'", written by tools/debug/viewer.py
-- --var "AFTER='300 circle down*3/60'": presses once the scene is up. A number waits, a button is pressed,
--   button*N/GAP is pressed N times. --var "POKE={{<frame after the scene is up>,<address>,<word>},..}" writes memory;
--   a negative address is relative to gp.
-- Every ending (and with them ENDLIST and MUSIC) is unlocked unless --var LOCKED=1.
-- SCENE_FLAG/SCENE_VAL (scene_states.py): logs SCENE_OK/SCENE_FAIL; OK also needs the warp to have happened and
--   AFTER to be played out.

local MODE, STATE, PREV = -0x77b4, -0x7798, -0x77ac       -- gp-relative words: main mode, its state, previous mode
local PC, BASE, NUM, SUB = -0x73b4, -0x74b4, -0x7584, -0x7424 -- script VM: next byte, file in memory, number, game sub-state
local LAYER, CLOCK, BLOCK = -0x728c, -0x7464, -0x73c4     -- ending replay (runs layer 2), timeline frame, subtitle block
local GP = 0x2560f0                                      -- constant; checked against the register below
local STEP = 0x14c158                                     -- VM loop: about to fetch the opcode at PC
local SCRATCH = 0x23c9d0                                  -- name-entry kanji table, left over from another game
local LOGO = 0x15                                         -- boot state once the memory card check is over

local SCENES = {
  title = { "mode_1" },
  title_menu = { "mode_1", "150 start 100" },
  new_game = { "mode_1", "150 start 100 circle 100" },
  load_empty = { "mode_1", "150 start 100 down circle 200" },
  replay_empty = { "mode_1", "150 start 100 down*2/30 circle 200" },
  endlist = { "mode_5" },
  endlist_end = { "mode_5", "200 down*30/15" },
  endlist_play = { "mode_5", "200 circle 100" },
  music = { "mode_8" },
  music_end = { "mode_8", "200 down*30/15" },
  music_play = { "mode_8", "200 circle 200" },
  pause = { "s1_1", "900 square 60" },
  pause_load = { "s1_1", "900 square 60 right circle 200" },
  pause_title = { "s1_1", "900 square 60 right*2/30 circle 100" },
  save_format = { "s1_1", "900 square 60 circle 150" },
  save_quit = { "s1_1", "900 square 60 circle 150 circle 200" },
  save_list = { "s1_1", "900 square 60 circle 150 left circle 330" }, -- formats the card first
  save_used = { "s1_1", "900 square 60 circle 150 left circle 300 circle 500 circle 400" }, -- saves, then opens the list again
  backlog = { "s2_1", "900 triangle 100" },
  choice = { "s1_5_361", "130" },
  choice_cursor = { "s1_5_361", "130 right 60" },
  save_prompt = { "s1_904", "400 circle 300" },
  replay_save = { "s2_386_a66", "200" },
}

local function rd(a) return pcsx2.read32(GP + a) & 0xffffffff end
local function wr(a, v) pcsx2.write32(GP + a, v) end

local function seq(s)
  for w in s:gmatch("%S+") do
    local b, n, gap = w:match("^(%a+)%*(%d+)/(%d+)$")
    if tonumber(w) then L.press("-", tonumber(w))
    else
      for _ = 1, tonumber(n or 1) do L.press(b or w, 6); L.press("-", tonumber(gap or 40)) end
    end
  end
end

local spec, after = tostring(SCENE or ""), AFTER
if SCENES[spec] then spec, after = SCENES[spec][1], SCENES[spec][2] or AFTER end
local mode = tonumber(spec:match("^mode_(%d+)$"))
local form, layer, num, off = spec:match("^([sr])([12])_(%d+)_?(%x*)$")
local view = spec == "view" and dofile(VIEW) or nil
if spec ~= "" and not (mode or layer or view) then error("warp.lua: no scene " .. spec) end
if layer then mode = 9 end
if view then mode, layer = 9, view.layer end

local w16 = function(v) return string.char(v & 0xff, v >> 8 & 0xff) end
local function jump(n) -- op 10 sets a variable, op 02 loads a script; the two variables are what chap*.zpk set
  return "\x10\x94\x80\x04\x00\x10\x95\x80\x04\x00\x02" .. w16(n) .. w16(0)
end
local function run(bytes)
  pcsx2.write_bytes(SCRATCH, bytes)
  wr(PC, SCRATCH)
end

local booted, warped, upAt = spec == "", spec == "", nil
local function up()
  warped, upAt = true, L.frame
  L.log("WARP " .. (SCENE or "-") .. " frame " .. L.frame)
  if after then seq(after) end
end

-- string viewer. VIEW returns { layer = "1", {num = script, {id = text id, off = offset, at = clock, kind = kind}, ..}, .. }:
--   "sub"     subtitle entry: the block pointer is put on it and the clock held at its start
--   "log"     entry that only goes to the backlog: read it in, then open the backlog
--   "choice"  timed choice: run its op
--   "msg"     dialog lines {id, id, id} (ELF addresses; lines = where they are now), swapped into the "back to the title?" dialog
local vi, ei, held = 0, 0, 0
local HOLDCODE = "\x7b00:00:00\0\x7c99:00:00\0" -- 7b also clears the subtitles on screen
local SHOWN, DIALOG = 0x1d06aa0, 0x12a378       -- 4 subtitles on screen, 0x18 bytes each; message box, lines in a3 t0 t1
local lines
local function next_script()
  vi, ei = vi + 1, 0
  local s = view[vi]
  if s then run(jump(s.num) .. "\x5f") else L.stop() end
end

-- Offsets are the original script's. A build moves them; its scripts carry the table (tools/scn.py with_savemap)
local function here(base, at)
  local first = pcsx2.read32(base)
  local last = first % 4 == 0 and first >= 8 and pcsx2.read32(base + first - 4) or 0
  if last >> 16 & 0xffff ~= 0x5afe then return at end
  local n, new = last & 0xffff, at
  for i = 0, n - 1 do
    local p = base + first - 4 - 4 * (n - i)
    if pcsx2.read16(p) <= at then new = at + pcsx2.read16(p + 2) - pcsx2.read16(p) end
  end
  return new
end

local switched, injected =form == "r" or layer ~= "2", false
L.on_exec(STEP, function()
  if pcsx2.get_reg("gp") & 0xffffffff ~= GP then error(string.format("gp is %x", pcsx2.get_reg("gp"))) end
  if not booted or warped and not view then return end
  if not (layer or view) then return end
  if not switched then -- op 76: open layer 2's archives and start its script 0, as chapter 4 does
    switched = true
    return run("\x76")
  elseif not injected then
    injected = true
    if view then next_script() else run(jump(tonumber(num))) end
    return
  end
  local want = view and view[vi] and view[vi].num or tonumber(num)
  if rd(NUM) ~= want then return end
  local base, pc = rd(BASE), rd(PC)
  if pc ~= base + pcsx2.read32(base) then return end
  if not view then
    if off ~= "" then wr(PC, base + here(base, tonumber(off, 16))) end
    up()
  elseif ei == 0 then
    if not warped then up() end
    ei = 1
    wr(BLOCK, 0)
    run(HOLDCODE)
  end
end)

local function view_frame()
  local s = view[vi]
  if not s or ei == 0 or L.frame - upAt < 80 then return end -- 80: the game fades in from black first
  local e = s[ei]
  if not e then return next_script() end
  held = held + 1
  local shot = 4
  if e.kind == "choice" then
    shot = 45
    if held == 1 then wr(PC, rd(BASE) + e.off) end
  elseif e.kind == "msg" then
    if held == 1 then lines = e.lines; wr(-0x7498, 0); wr(SUB, 0x96) end
  else
    if held == 1 then
      for i = 0, 3 do pcsx2.write32(SHOWN + 0x18 * i, 0) end
      wr(BLOCK, rd(BASE) + e.off)
    end
    if held < shot or e.kind == "sub" then wr(CLOCK, e.at) end
    if e.kind == "log" then
      shot = 44
      if held == 4 then wr(BLOCK, 0); L.press("triangle", 6) end
    end
  end
  if held == shot then
    for _, id in ipairs(type(e.id) == "table" and e.id or { e.id }) do L.log(string.format("TEXT %x", id)) end
    if not NOSHOT then L.shot(string.format("t%07x.png", type(e.id) == "table" and e.id[1] or e.id)) end
    if e.kind == "sub" then held, ei = 0, ei + 1 end
    if e.kind == "log" then L.press("cross", 6) end
    if e.kind == "choice" or e.kind == "msg" then wr(SUB, 0); run(HOLDCODE) end
  elseif held == shot + 30 or held > shot and e.kind == "msg" then
    held, ei, lines = 0, ei + 1, nil
  end
end
if view then
  L.on_exec(DIALOG, function()
    if not lines then return end
    for i, reg in ipairs({ "a3", "t0", "t1" }) do pcsx2.set_reg(reg, lines[i] or 0) end
  end)
end

local last
L.on_frame(function(n)
  if not booted and rd(MODE) == 0 and rd(STATE) >= LOGO and rd(STATE) < 0x32 then
    booted = true
    wr(LAYER, (form == "r" or mode == 5) and 1 or 0) -- 1 = replaying from the ending list
    wr(PREV, 0)
    wr(STATE, 0)
    wr(MODE, mode)
    if mode ~= 9 then up() end
  end
  if booted and spec ~= "" and not LOCKED then
    wr(-0x7470, 0x07ffffff) -- endings seen
  end
  if view and warped then view_frame() end
  for _, p in ipairs(POKE or {}) do
    if upAt and p[1] == n - upAt then pcsx2.write32(p[2] < 0 and GP + p[2] or p[2], p[3]) end
  end
  if SCENE_FLAG then
    local ok = warped and L.route_done() and pcsx2.read8(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
  if n % 100 == 0 then
    L.log(string.format("frame %d mode %d.%d sub %x script %d pc %x clock %d", n, rd(MODE), rd(STATE), rd(SUB),
      rd(NUM), rd(PC) - rd(BASE), rd(CLOCK)))
  end
end)
