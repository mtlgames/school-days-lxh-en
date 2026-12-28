# Disc layout and containers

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
## AFS (verified on all seven layer 0 archives)
`AFS\0`, u32 count, count × (u32 offset, u32 size), then the (offset, size) of the name table: 48 bytes per entry:
name (32), six u16 of date and time, then a u32 that is **not** the entry's size: the i-th name holds the i-th u32 of
the header from the count on (a packer quirk; `disc.pack_afs` reproduces it). Header, entries and name table are each
zero-padded to 2048. Entry names repeat in `MV.AFS`: address entries by index.

## Directories, for moving a file (verified by the identity build)
Each volume has an ISO9660 directory record and a UDF file entry per file (one extent, CRC-16/XMODEM in the tag), both
rewritten by `disc.set_extent`. The files lie back to back, so a grown one moves to its volume's zeroed tail
(`build.py`, `plan`): 20 MB per volume, enough for `SN`/`SYS`, not for `BG` (429 MB), which has to keep its size.
Verified in the emulator: an image with every entry of `SN`, `SN2`, `SYS`, `SYS2` 2 KB longer, all four in the tails,
reaches 10 of 10 scenes (menus, save list, choice, both layers' chapters, a movie, an ending).

## Compression: `.zpk`, `.spc` (verified for `SN.AFS`: all 912 entries unpack to their stated size and use up their bytes)
u32 unpacked size, then classic LZSS: 4096-byte ring starting at 0xFEE and filled with 0, flag bytes read from the
low bit, 1 = literal, 0 = pair (`a`, `b`): position `a | (b & 0xF0) << 4`, length `(b & 0x0F) + 3`.
`.spc` is the same format. The packer is Okumura's `lzss.c` with a zero-filled ring: `tools/lzss.py` gives the
original bytes back.

## Script text
See `script.md`. `SN2`/`BG2`/`MV2`/`VO2` hold the later chapters' files (different names from layer 0's);
`SYS2` is byte-identical to `SYS`. Tools: `tools/disc.py` (both volumes, AFS, LZSS), `tools/build.py`.
