# Disney's Aladdin (DOS, 1994): port notes

Goal: the original DOS game runs on Windows 10/11 from a folder, at the monitor's resolution, with nothing installed
and nothing written to Windows (no registry, no AppData). Route: a bundled, portable DOSBox Staging started by a small
launcher (as in the Betrayal at Krondor port), plus one patch to `ALADDIN.EXE`.

## Sources (local, not in git)

| Path | Contents |
| --- | --- |
| `disney_aladdin_game-2018-Aug-01-2326.rar` | as received: GOG installer `setup_disneys_aladdin_2.0.0.4.exe` (Inno Setup 5.5, unpacked with innoextract 1.9, never run) |
| `aladdin.exe` | as received: an unrelated Inno Setup 5.1 package (a console emulator and a cartridge dump). Not used. |
| `scratch/gog_extract/app/` | the GOG installer unpacked by `tools/build.py` |
| `decomp/ALADDIN.EXE`, `decomp/aladdin/` | the GOG exe and its Ghidra export (`all.c`, `functions.tsv`, `strings.tsv`) |
| `ghidra_project/` | Ghidra project `Aladdin` |

Ghidra (headless, JAVA_HOME = a JDK 21): `analyzeHeadless.bat ghidra_project Aladdin -import decomp\ALADDIN.EXE
-scriptPath tools\ghidra -postScript ExportDecomp.java decomp\aladdin`. The game code is hand-written assembly in one
big segment (1318h) that Ghidra decompiles poorly; Capstone (16-bit mode) on the file bytes was more useful.

## The GOG release

English only (no other language exists for the DOS version: the Italian one is our translation, see below; GOG's `Manual.pdf` is the English part of the
Amiga manual: controls and stages apply). GOG ran the game in DOSBox 0.74 (`dosbox_aladdin.conf`: svga_s3, 16 MB,
`cycles=max`, sb16 220/7/1/5, joystick `2axis` with `timed=false`, EMS/XMS on).

Game folder: 300 loose files (level maps `L?_*.PAC/FLR/OBT/SPE`, blocks `M?_BLK.PAC`, parallax `P?_PAR.PAC`,
sprites `*.XIS/*.XUN`, effects `*.RAW`, music `LEVEL.AMF`/`WNW.AMF` (DSMI modules), pictures `*.JAM`, palettes
`*.RGB`, `*.DAT`) plus `ALADDIN.EXE`, `SETSND.EXE` and `SOUND.CFG`. The game writes no files.

## ALADDIN.EXE

- 156024 bytes, MD5 `25b3f939803d8195874c61a486aadf68`. 16-bit real-mode MZ (header 800h bytes, 394 relocations),
  386 instructions, needs 570 KB conventional memory, 1 MB EMS and 1 MB XMS. Game code: segment 1318h (file offset
  `800h + 3180h`). Sound: Otto Chrons' DSMI (AMP 1.70 module player, MCP 2.6 mixer, SDI drivers for SB, SB Pro,
  SB16, PAS, Aria, WSS, DAC) in segments 2B8Dh..316Dh.
- Copy protection: after start the game asks for page / paragraph / word number of the manual and the word
  (1318:19FC, called from 1318:13E8; error 3 = "Copy protection failed"). GOG's exe already accepts any word
  (1318:1B57 `jmp` instead of `je`, 1318:1B6B `jmp` to the success path 1318:1B94), but still shows the question and
  waits for a key and Enter. **Our patch** (`tools/patch_exe.py`): 1318:1A46 `call 1BEE` (draw the question) becomes
  `jmp 1B94` (success: clear the screen, "loading", AX = 0) after the font and buffers are set up. The game goes
  straight from start to the Disney logo.
- Timing: the game reprograms PIT channel 0 to 60 Hz (1318:EC01, restored at exit by 1318:EC53; divisor `1234DCh / [1318:0F5A]`, `[0F5A]` = 60) and
  paces itself on its own INT 8 handler (1318:EC7D, chains the BIOS tick, calls the DSMI mixer through INT 88h every
  4th tick). The retrace waits read port 3DAh. The speed does not depend on DOSBox's cycles: `max` is
  fine (about one CPU core busy).
- Keyboard: own INT 9 handler, PC scan codes. Default keys at file offset 4AC6h (1318:1146): `4B 4D 48 50 1D 38 39` =
  left, right, look up (Up), crouch (Down), slash (Ctrl), throw (Alt), jump (Space), the order of Options > Redefine
  Keys. P pauses, Esc leaves the level. Redefined keys and options are not saved. The launcher writes the 7 bytes
  from `[controls]`.
- Joystick: port 201h. 1318:ED20 counts reads until both axis bits drop and gives up after 30000 turns (then the
  stick is "absent"); the centre measured at start (1318:ED70) gives the thresholds (half and 1.5 times the centre).
  Buttons 1 and 2 (bits 10h, 20h). DOSBox's timed axis makes the count grow with the emulated CPU speed; with
  `timed = off` (as GOG had) a read counts down a fixed range (about 64 at the centre), whatever the CPU speed.
  Not verified with a real stick yet.

## Italian translation (tools/italian.py, tools/italian_pics.py)

The build writes `lang/en` and `lang/it` (ALADDIN.EXE, CSET.XUN and the six pictures with words); Aladdin.exe copies
the chosen set into `aladdin\` (only the files that differ, ignoring the key table) before patching the keys. The
language is asked in a window (English / Italiano, "don't ask again" = `[launcher] ask = 0`, as in the other
ports), or given with `--lang`; the choice is saved in `[game] language`. Data segment 226Eh starts at file offset 12EE0h; the code loads it as `mov ax,126Eh`.

- **Story scenes** (226E:58EA..655C, file 187CA..1943C): one stream per scene, referenced once each by a scene
  script command `06 00 <offset>`. Bytes below 80h are text for the 8x8 font CSET.XUN (`!`..`]`, upper case);
  `80 nn` moves the cursor by nn (signed) characters, `81 nn` moves it by nn lines, `87 nn` waits nn frames, `00`
  ends. Lines are padded with spaces to the box width (17, 19, 21, 30 or 34), and the cursor carries over from one
  stream to the next. The translation keeps every line grid: same lines, same widths, so the bytes do not move.
- **Accents**: CSET.XUN (XUN: u16 header size, u16 count, u16 22, then w/h/size per image, then one RLE stream for
  all images: c >= 80h copies (c&7Fh)+1 bytes, else c+1 copies of the next byte; 4 bpp) gets Ù È À Ì Ò É drawn over
  `[ \ ] < > =`, glyphs the game never prints (5-row letter, accent on top).
- **Big font** (ALPHA.XUN, 16x16 letters, 10 px spaces): glyph = (c & 0Fh) below `A`, so `.` `,` `'` `!` are
  written `;` `<` `=` `>`; no accents (apostrophe instead, "DIFFICOLTA'"). Each letter on screen is a sprite and
  the game hangs past about 63: the Italian options screen (first try: 64 letters) froze; every screen now stays at
  the English counts (options 59 of 60, credits window 43 of 43), the level title screen was tested with 17 letters.
- **Menus** (226E:655D): items `<80h+column> <y> text$`, x = column*8-7, lists drawn by count (main 3 at 655D, options
  6, pointer `mov ax,6583h` at file 703Dh). Values are fixed-size records: difficulty 8 bytes from 65C0h, controls
  12 bytes from 65D7h, music/sfx 8 bytes from 6607h and 6614h (pointer at file 7393h). Level names: pointer table
  at file 106F0h (14 words), '$'-terminated, centred by the code. End credits at 226E:50AA (`$` = new line, `82h` =
  64 px gap, `00` = end; second start pointer at file 6EBBh). PAUSED/ABORT GAME? at 226E:6810 (x at file 6830h and
  4F4Eh), the Redefine Keys title at 6827h. Y/N answers: `cmp al,'Y'` at 4F79h and 724Bh, now 'S'.
- **Small texts in segment 1318h**: key prompts at 1318:178E (`<80h+column> <y> text$`, lower case), key names at
  1318:1202.. (space at 1230h now, `mov bx` at file 72BEh), "Wait a mo...", "loading / please wait".
- **Pictures** (JAM, "XCOM": u16 size, w, h, flags (bit0: column-major), 8, palette size, 6-bit palette, then RLE:
  0 ends, bit7 = (c&7Fh)+1 literal bytes, bit6 = 14-bit run, else c+1 copies): BONLEV, COMPLETE, CONTINUE,
  NICETRY, THE_END get words rebuilt from letters cut out of the originals ("a" = o + dotless i, "F" = the T of
  "The End" with a drawn bar). STALL (help screen): labels removed, the background rebuilt by copying nearby pixels
  at even offsets (keeps the dithering), Italian labels drawn with letters cut from the same picture.
- Checked in the game: menus, options, key setup, help screen, level title, intro, accents (test text), the five
  pictures (shown in place of the Disney logo). Not reached in tests: the other story scenes and the end credits.

## SOUND.CFG (written by SETSND.EXE; Aladdin.exe writes it from aladdin.ini)

55 bytes. Sound Blaster 16 as GOG ships it: `01 00 01 "Sound Blaster 16"` (zero padded to 23h), then
`20 02` port 220h, `07` IRQ, `01` DMA, `A0 0F`, `44 AC` (44100 Hz), `00 01 01`, zeros, last byte `FF` = "Play
enhanced music: yes" (`00` = no). No sound: first byte `FF`, `42` at 23h, `44 AC` at 29h, `01` at 2Dh.
SETSND offers No Sound, SB & AWE32, SB Pro, PAS, PAS+, PAS16, WSS; on SB16 it picks DMA 5 (the output is the same,
mono, in DOSBox). Enhanced music off mixes the modules with a constant whine near 10.5 kHz (spectrum of a
recording), so the launcher always writes it on.

## The port

- DOSBox Staging 0.83.1 x64, portable (`dosbox-staging.conf` next to `dosbox.exe`; nothing in
  `%LOCALAPPDATA%\DOSBox`, checked after the test runs). Base settings `src/dosbox-staging.conf`: svga_s3, 16 MB,
  EMS/XMS/UMB, `cpu_cycles = max`, sb16 220/7/1/5, no MIDI, no mouse (`mouse_capture = nomouse`), joystick auto with
  `timed = off`, screenshots in `..\screenshots`. Autoexec mounts `..\aladdin` as C: and runs `ALADDIN.EXE`; "Exit to
  DOS" closes DOSBox.
- `Aladdin.exe` (launcher, `launcher/launcher.c`): writes `aladdin\SOUND.CFG`, the key table in
  `aladdin\ALADDIN.EXE` (only when it changes) and `dosbox\aladdin-run.conf` (fullscreen, shader, aspect, cycles,
  sbtype), then starts `dosbox.exe` without a console. `--log <file>` keeps DOSBox's log; other arguments go to
  DOSBox.

## Testing notes

- `tools/run_test.ps1` runs DOSBox in a window placed off-screen (`window_position=-3000,40`), shown without
  activation (`SDL_WINDOW_NO_ACTIVATION_WHEN_SHOWN=1`), and posts WM_KEYDOWN/WM_KEYUP with scan codes to it: SDL2 takes
  them as key presses, so tests run while the PC is in use without touching the real keyboard. PrintWindow
  captures the window; Ctrl+F5 / Ctrl+F6 (posted) save DOSBox screenshots and WAV recordings in `screenshots\`.
- Title screen after about 15 s (Disney and Virgin logos). Menu: Start Game, Options, Exit to DOS (Down, Enter).
  Start: Enter at 18 s (help screen), 24 s (stage title), 30 s (Agrabah Market).
- Checked: start without the manual question; play (move, jump, slash, throw) for 2 minutes; remapped jump key;
  sound off; Exit to DOS; sound recordings (enhanced and basic music).

## Open points

- A real gamepad (Options > Controls > Joystick) and the full-screen picture need a check by eye.
