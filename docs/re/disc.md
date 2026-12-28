# Disc layout and containers

First look, taken during setup; phase 1 still has to do the full recon.

## Two volumes (verified: both directories listed)
The image has 3,347,344 sectors. Layer 0's ISO9660 volume is 1,444,832 sectors. A second ISO9660 volume starts at
sector **1,444,816** (its descriptor `CD001` is at 1,444,832); every LBA in its directory is relative to that base.
`iso9660.py list` shows layer 0 only.

| Layer 0 (LBA, bytes) | Layer 1 (LBA from its base, bytes) | Content |
|---|---|---|
| `SN.AFS` 5641, 2,027,520 | `SN2.AFS` 3565, 1,982,464 | scripts (`N_ANN.zpk`) |
| `SYS.AFS` 2349, 6,682,624 | `SYS2.AFS` 273, 6,682,624 | system graphics (`logo.spc`, `title.spc`, `cl.spc`...) |
| `BG.AFS` 166574, 429,012,992 | `BG2.AFS` 164476, 371,605,504 | pictures (`.spc`, TIM2 inside) |
| `MV.AFS` 829791, 1,238,611,968 | `MV2.AFS` 903106, 2,025,822,208 | movies (guess: from the name) |
| `VO.AFS` 376053, 929,255,424 | `VO2.AFS` 345924, 1,141,108,736 | voice (`.adx`) |
| `SE.AFS` 6631, 327,563,264 | `SE2.AFS` 4533, 327,563,264 | sound effects (`.adx`) |
| `BGM.AFS` 5612, 59,392 | `BGM2.AFS` 3536, 59,392 | music (`.adx`) |

Layer 0 also has `SLPM_670.15` (ELF, LBA 307), `GAKU_M.FNT` (LBA 1772, 1,179,648 bytes: the font, guess),
`SV.BIN` (LBA 1690, compressed, holds a TIM2: save icon, guess), `FLIST.DIR` (AFS file names) and `MODULES/`.
Open: are the `SN2`/`SYS2` entries copies of layer 0's, or the other half of the story? An edit must reach both.

## AFS (verified on all seven layer 0 archives)
`AFS\0`, u32 count, count × (u32 offset, u32 size), then the (offset, size) of the name table: 48 bytes per entry,
the name in the first 32.

## Compression: `.zpk`, `.spc` (verified for `SN.AFS`: all 912 entries unpack to their stated size and use up their bytes)
u32 unpacked size, then classic LZSS: 4096-byte ring starting at 0xFEE and filled with 0, flag bytes read from the
low bit, 1 = literal, 0 = pair (`a`, `b`): position `a | (b & 0xF0) << 4`, length `(b & 0x0F) + 3`.
`.spc` has the same header shape; not decoded yet.

## Script text (seen in entry 2, `1_A00.zpk`)
Shift-JIS, NUL-terminated strings between binary commands. Lines are subtitles timed to the voice: `00:36:06`,
`00:39:10` (start, end), speaker name (empty for narration), text. A text often appears twice in a row, once cut at
the pause and once whole. Command format: not worked out.
