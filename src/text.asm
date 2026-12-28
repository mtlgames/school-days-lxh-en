; Proportional text for SLPM_670.15 (docs/re/font.md, docs/re/debug.md "Text drawing").
; Assembled by tools/engine.py, which names the files: INPUT and OUTPUT (the ELF), WIDTHFILE (from tools/font.py).
; One entry of Widths per first byte: bits 0-6 pixels at scale 1, bit 7 = the character has a second byte.

.ps2
.open INPUT, OUTPUT, 0xFF000

Glyph       equ 0x001057E8  ; f12 f13 scale, a0 text, a1 float x y, a2 colours, a3 layer: one outlined character
GlyphLog    equ 0x00107CD0  ; the same for the backlog, a1 = short x y
WritePtr    equ -0x7800     ; gp: next byte of the frame's draw list
ListIndex   equ -0x780C     ; gp: which of the two lists is in use
Lists       equ -0x7828     ; gp: their addresses
ScriptBase  equ -0x74B4     ; gp: the script in memory
ScriptPC    equ -0x73B4     ; gp: its next byte
SavePoint   equ -0x73E8     ; gp: the place a save goes back to
SaveSlot    equ 0x0014B850  ; fills a save slot at a0
LIST_LIMIT  equ 0xD4000     ; of 0xEAA50 bytes; a character takes 0x490
LOG_WIDTH   equ 576         ; pixels of a backlog line: the 24 characters the game had
LOG_BYTES   equ 253         ; of a 256-byte backlog slot, after its two flag bytes, without the NUL
NEWLINE     equ 0x0A

; ---------------------------------------------------------------------------------------------------------------------
; 0014EE78 opened sndmenu.spc for another game: no caller, no pointer (docs/re/debug.md, "Leftovers")
.org 0x0014EE78
.area 0xD78, 0
Widths:
  .incbin WIDTHFILE

; v0 = pixels at scale 1 of the line at a0, up to its NUL or newline; v1 = address of that byte
TextWidth:
  lui     t2, hi(Widths)
  addiu   t2, t2, lo(Widths)
  move    v0, zero
@@next:
  lbu     t0, 0(a0)
  beqz    t0, @@end
  xori    t1, t0, NEWLINE
  beqz    t1, @@end
  addu    t1, t2, t0
  lbu     t1, 0(t1)
  andi    t3, t1, 0x7F
  srl     t1, t1, 7
  addu    v0, v0, t3
  addu    a0, a0, t1
  b       @@next
  addiu   a0, a0, 1
@@end:
  jr      ra
  move    v1, a0

; v0 = 1 if the frame's draw list has room for another character
ListRoom:
  lw      t0, ListIndex(gp)
  lw      t1, WritePtr(gp)
  sll     t0, t0, 2
  addu    t0, t0, gp
  lw      t0, Lists(t0)
  subu    t1, t1, t0
  lui     t0, hi(LIST_LIMIT)
  addiu   t0, t0, lo(LIST_LIMIT)
  jr      ra
  sltu    v0, t1, t0

; f12 f13 scale, a0 text, a1 short x y, a2 colours, a3 layer: one line, up to its NUL or newline
DrawLine:
  addiu   sp, sp, -0x50
  sd      s0, 0x10(sp)
  sd      s1, 0x18(sp)
  sd      s2, 0x20(sp)
  sd      ra, 0x28(sp)
  sd      s3, 0x30(sp)
  swc1    f20, 0x38(sp)
  swc1    f21, 0x40(sp)
  move    s0, a0
  move    s1, a3
  move    s2, a2
  mov.s   f20, f12
  mov.s   f21, f13
  lh      t0, 0(a1)
  lh      t1, 2(a1)
  mtc1    t0, f0
  mtc1    t1, f1
  cvt.s.w f0, f0
  cvt.s.w f1, f1
  swc1    f0, 0(sp)
  swc1    f1, 4(sp)
@@next:
  lbu     s3, 0(s0)
  beqz    s3, @@end
  xori    t0, s3, NEWLINE
  beqz    t0, @@end
  xori    t0, s3, 0x20
  beqz    t0, @@advance
  nop
  jal     ListRoom
  nop
  beqz    v0, @@advance
  move    a0, s0
  move    a1, sp
  move    a2, s2
  move    a3, s1
  mov.s   f12, f20
  jal     Glyph
  mov.s   f13, f21
@@advance:
  lui     t2, hi(Widths)
  addu    t2, t2, s3
  lbu     t1, lo(Widths)(t2)
  andi    t0, t1, 0x7F
  srl     t1, t1, 7
  mtc1    t0, f0
  addu    s0, s0, t1
  cvt.s.w f0, f0
  mul.s   f0, f0, f20
  lwc1    f1, 0(sp)
  add.s   f1, f1, f0
  addiu   s0, s0, 1
  b       @@next
  swc1    f1, 0(sp)
@@end:
  ld      s0, 0x10(sp)
  ld      s1, 0x18(sp)
  ld      s2, 0x20(sp)
  ld      ra, 0x28(sp)
  ld      s3, 0x30(sp)
  lwc1    f20, 0x38(sp)
  lwc1    f21, 0x40(sp)
  jr      ra
  addiu   sp, sp, 0x50

; As DrawLine, but x is the middle of the line. Of several lines (split by a newline) the last one stands at y and the
; others above it.
DrawCentred:
  addiu   sp, sp, -0x60
  sd      s0, 0x08(sp)
  sd      s1, 0x10(sp)
  sd      s2, 0x18(sp)
  sd      s3, 0x20(sp)
  sd      s4, 0x28(sp)
  sd      s5, 0x30(sp)
  sd      ra, 0x38(sp)
  swc1    f20, 0x40(sp)
  swc1    f21, 0x48(sp)
  move    s0, a0
  move    s1, a3
  move    s2, a2
  mov.s   f20, f12
  mov.s   f21, f13
  lh      s3, 0(a1)
  lh      s4, 2(a1)
  lui     t0, 0x41C0          ; 24.0
  mtc1    t0, f0
  mul.s   f0, f0, f13
  cvt.w.s f0, f0
  mfc1    s5, f0
@@count:                      ; one step up for each newline
  lbu     t0, 0(a0)
  beqz    t0, @@line
  xori    t1, t0, NEWLINE
  bnez    t1, @@count
  addiu   a0, a0, 1
  b       @@count
  subu    s4, s4, s5
@@line:
  jal     TextWidth
  move    a0, s0
  mtc1    v0, f0
  cvt.s.w f0, f0
  mul.s   f0, f0, f20
  cvt.w.s f0, f0
  mfc1    t0, f0
  sra     t0, t0, 1
  subu    t0, s3, t0
  sh      t0, 0(sp)
  sh      s4, 2(sp)
  move    a0, s0
  move    s0, v1
  move    a1, sp
  move    a2, s2
  move    a3, s1
  mov.s   f12, f20
  jal     DrawLine
  mov.s   f13, f21
  lbu     t0, 0(s0)
  addiu   s0, s0, 1
  bnez    t0, @@line
  addu    s4, s4, s5
  ld      s0, 0x08(sp)
  ld      s1, 0x10(sp)
  ld      s2, 0x18(sp)
  ld      s3, 0x20(sp)
  ld      s4, 0x28(sp)
  ld      s5, 0x30(sp)
  ld      ra, 0x38(sp)
  lwc1    f20, 0x40(sp)
  lwc1    f21, 0x48(sp)
  jr      ra
  addiu   sp, sp, 0x60

; Stands in for strlen where the game centres a line: x stays the middle, DrawCentred does the rest
NoLength:
  jr      ra
  move    v0, zero

; The backlog line that starts at a0: v0 = its end, v1 = start of the next one. Breaks at the last space that fits, or
; before the character that doesn't when there is none.
WrapLine:
  lui     t2, hi(Widths)
  addiu   t2, t2, lo(Widths)
  move    t4, zero            ; pixels so far
  move    t5, zero            ; last space
@@next:
  lbu     t0, 0(a0)
  beqz    t0, @@whole
  xori    t1, t0, 0x20
  bnez    t1, @@letter
  addu    t1, t2, t0
  b       @@fits
  move    t5, a0
@@letter:
  lbu     t3, 0(t1)
  andi    t3, t3, 0x7F
  addu    t3, t3, t4
  slti    t3, t3, LOG_WIDTH + 1
  beqz    t3, @@break
  nop
@@fits:
  lbu     t3, 0(t1)
  andi    t6, t3, 0x7F
  srl     t3, t3, 7
  addu    t4, t4, t6
  addu    a0, a0, t3
  b       @@next
  addiu   a0, a0, 1
@@break:
  beqz    t5, @@whole
  nop
  move    v0, t5
  jr      ra
  addiu   v1, t5, 1
@@whole:
  move    v0, a0
  jr      ra
  move    v1, a0

; v0 = lines the backlog text at a0 takes
WrapCount:
  addiu   sp, sp, -0x10
  sd      ra, 0(sp)
  move    t7, zero
@@next:
  jal     WrapLine
  addiu   t7, t7, 1
  lbu     t0, 0(v1)
  bnez    t0, @@next
  move    a0, v1
  ld      ra, 0(sp)
  move    v0, t7
  jr      ra
  addiu   sp, sp, 0x10

; strcpy(a0, a1) into a backlog slot
CopyLog:
  li      t1, LOG_BYTES
@@next:
  lbu     t0, 0(a1)
  addiu   a1, a1, 1
  sb      t0, 0(a0)
  beqz    t0, @@end
  addiu   t1, t1, -1
  bnez    t1, @@next
  addiu   a0, a0, 1
  sb      zero, 0(a0)
@@end:
  jr      ra
  nop

; The backlog's text box: as 00109DE8, with WrapLine's lines
DrawLog:
  addiu   sp, sp, -0x60
  sd      s0, 0x00(sp)
  sd      s1, 0x08(sp)
  sd      s2, 0x10(sp)
  sd      s3, 0x18(sp)
  sd      s4, 0x20(sp)
  sd      s5, 0x28(sp)
  sd      s6, 0x30(sp)
  sd      s7, 0x38(sp)
  sd      ra, 0x40(sp)
  swc1    f20, 0x48(sp)
  swc1    f21, 0x50(sp)
  move    s0, a0
  move    s1, a1
  move    s2, a2
  move    s3, a3
  lh      s4, 0(a1)
  mov.s   f20, f12
  mov.s   f21, f13
@@line:
  lbu     t0, 0(s0)
  beqz    t0, @@end
  nop
  jal     WrapLine
  move    a0, s0
  move    s5, v0
  move    s6, v1
@@next:
  beq     s0, s5, @@newline
  lbu     s7, 0(s0)
  xori    t0, s7, 0x20
  beqz    t0, @@advance
  nop
  jal     ListRoom
  nop
  beqz    v0, @@advance
  move    a0, s0
  move    a1, s1
  move    a2, s2
  move    a3, s3
  mov.s   f12, f20
  jal     GlyphLog
  mov.s   f13, f21
@@advance:
  lui     t2, hi(Widths)
  addu    t2, t2, s7
  lbu     t1, lo(Widths)(t2)
  lhu     t3, 0(s1)
  andi    t0, t1, 0x7F
  srl     t1, t1, 7
  addu    t3, t3, t0          ; the backlog draws at scale 1
  sh      t3, 0(s1)
  addu    s0, s0, t1
  b       @@next
  addiu   s0, s0, 1
@@newline:
  move    s0, s6
  lhu     t0, 2(s1)
  sh      s4, 0(s1)
  addiu   t0, t0, 0x19
  b       @@line
  sh      t0, 2(s1)
@@end:
  ld      s0, 0x00(sp)
  ld      s1, 0x08(sp)
  ld      s2, 0x10(sp)
  ld      s3, 0x18(sp)
  ld      s4, 0x20(sp)
  ld      s5, 0x28(sp)
  ld      s6, 0x30(sp)
  ld      s7, 0x38(sp)
  ld      ra, 0x40(sp)
  lwc1    f20, 0x48(sp)
  lwc1    f21, 0x50(sp)
  jr      ra
  addiu   sp, sp, 0x60

; Save files hold a script position. They keep the original script's, so saves go on working when the text gets longer
; or shorter; tools/scn.py with_savemap puts the table before the script's first instruction.
; v1 = script position (address), t9 = 0: build -> original, 2: original -> build. Returns v1 in the other system,
; still as an address. Changes t0-t8 only.
MapPosition:
  lw      t0, ScriptBase(gp)
  lw      t1, 0(t0)           ; first instruction = end of the table
  addu    t1, t1, t0
  andi    t2, t1, 3
  bnez    t2, @@end
  nop
  lw      t2, -4(t1)
  srl     t3, t2, 16
  xori    t3, t3, 0x5AFE
  bnez    t3, @@end
  andi    t2, t2, 0xFFFF      ; entries
  sll     t3, t2, 2
  addiu   t1, t1, -4
  subu    t1, t1, t3
  subu    t4, v1, t0
  addiu   t4, t4, 1           ; right after loading, the game notes the byte before its place
  move    t5, zero
@@next:
  beqz    t2, @@done
  addiu   t2, t2, -1
  lhu     t6, 0(t1)           ; original
  lhu     t7, 2(t1)           ; build
  subu    t8, t6, t7
  beqz    t9, @@known
  nop
  subu    t8, t7, t6
  move    t7, t6
@@known:
  slt     t6, t4, t7
  bnez    t6, @@done
  addiu   t1, t1, 4
  b       @@next
  move    t5, t8
@@done:
  addu    v1, v1, t5
@@end:
  jr      ra
  nop

; End of 0014C1B0 and 0014C278: the script a save names is in memory, its position still the original one
AfterLoad:
  addiu   sp, sp, -0x10
  sd      ra, 0(sp)
  lw      v1, ScriptPC(gp)
  jal     MapPosition
  li      t9, 2
  sw      v1, ScriptPC(gp)
  addiu   v1, v1, -1
  sw      v1, SavePoint(gp)
  ld      ra, 0(sp)
  j       SaveSlot
  addiu   sp, sp, 0x10

; Start of 0014B850 and 0014BBB8, which fill a save slot at a0: the same work up to the position
SaveSlot1:
  addiu   sp, sp, -0x10
  sd      ra, 0(sp)
  lw      v1, SavePoint(gp)
  jal     MapPosition
  move    t9, zero
  ld      ra, 0(sp)
  addiu   sp, sp, 0x10
  lui     t0, 0x64
  addiu   t0, t0, -0x2380
  subu    v1, v1, t0
  move    a3, a0
  li      v0, 1
  sw      v0, 0(a3)
  lui     a2, 0x1D0
  addiu   a2, a2, 0x6C20
  move    a1, zero
  addiu   t0, a3, 4
  addiu   a0, a3, 0x14
  j       0x0014B884
  sw      v1, 0xC(a3)

SaveSlot2:
  addiu   sp, sp, -0x10
  sd      ra, 0(sp)
  lw      v1, SavePoint(gp)
  jal     MapPosition
  move    t9, zero
  ld      ra, 0(sp)
  addiu   sp, sp, 0x10
  move    a3, a0
  sw      a1, 0(a3)
  lui     a0, 0x64
  addiu   a0, a0, -0x2380
  subu    v1, v1, a0
  addiu   t1, a3, 0xC
  lui     t2, 0x1D0
  addiu   t2, t2, 0x6C20
  move    a2, zero
  move    t0, t1
  j       0x0014BBE8
  sw      v1, 4(a3)
.endarea

.org 0x0014C26C
  j       AfterLoad
.org 0x0014C324
  j       AfterLoad
.org 0x0014B850
  j       SaveSlot1
  nop
.org 0x0014BBB8
  j       SaveSlot2
  nop

; ---------------------------------------------------------------------------------------------------------------------
; The game's own line drawers, for the callers that place a line by its left end (save list)
.org 0x00109A60
  j       DrawLine
  nop
.org 0x00109D18
  j       DrawLine
  nop
.org 0x00109DE8
  j       DrawLog
  nop

; Centred lines: 6 or 10 pixels a byte off the middle in the game
.macro centred, length, draw
.org length
  jal     NoLength
.org draw
  jal     DrawCentred
.endmacro

  centred 0x00142704, 0x0014275C  ; subtitle, first line
  centred 0x00142770, 0x001427A4  ; subtitle, second line
  centred 0x00146210, 0x0014624C  ; choice, waiting
  centred 0x00146448, 0x001464FC  ; choice, moving away
  centred 0x001469C4, 0x001469FC  ; choice, appearing
  centred 0x0012A40C, 0x0012A450  ; dialog box, lines 1 to 3
  centred 0x0012A470, 0x0012A4B4
  centred 0x0012A4D4, 0x0012A518
  centred 0x0012A808, 0x0012A84C  ; dialog box with five lines
  centred 0x0012A86C, 0x0012A8B0
  centred 0x0012A8D0, 0x0012A914
  centred 0x0012A934, 0x0012A978
  centred 0x0012A998, 0x0012A9DC
  centred 0x0015C0D8, 0x0015C114  ; ending list
  centred 0x0015C1D8, 0x0015C210  ; ending percentage
  centred 0x00161AFC, 0x00161B3C  ; song playing
  centred 0x00161B88, 0x00161BD4  ; its clock
  centred 0x00161CDC, 0x00161D28  ; song list

; "Yes / No" under a dialog: three strings by their left ends, set for the Japanese widths. YES_X.. put the middle of the
; English ones on the box's. Twice in each of the two dialog drawers (cursor on yes, cursor on no)
YES_X       equ 0xDE
SLASH_X     equ 0x100
NO_X        equ 0x10E
.org 0x0012A544
  addiu   v1, v1, YES_X
.org 0x0012A590
  addiu   v1, v1, SLASH_X
.org 0x0012A5D8
  addiu   t0, t0, NO_X
.org 0x0012A640
  addiu   t0, t0, YES_X
.org 0x0012A68C
  addiu   v1, v1, SLASH_X
.org 0x0012A6D4
  addiu   v1, v1, NO_X
.org 0x0012AA10
  addiu   v1, v1, YES_X
.org 0x0012AA5C
  addiu   v1, v1, SLASH_X
.org 0x0012AAA4
  addiu   t0, t0, NO_X
.org 0x0012AB14
  addiu   t0, t0, YES_X
.org 0x0012AB60
  addiu   v1, v1, SLASH_X
.org 0x0012ABA8
  addiu   v1, v1, NO_X

; Backlog: copy and count lines (00136AC0)
.org 0x00136B7C
  jal     CopyLog
.org 0x00136B9C
  jal     WrapCount
.org 0x00136BA4
  addiu   v1, zero, 1             ; was: lines = (bytes + 47) / 48
.org 0x00136BA8
  nop

.close
