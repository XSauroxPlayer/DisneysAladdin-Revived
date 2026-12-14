# Disney's Aladdin Revived

*[Leggi in italiano](README.it.md)*

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/xsauroxplayer)

![Agrabah Market, sharp scaling](docs/screenshot.png)

**Disney's Aladdin** (Virgin Interactive, 1994), the DOS version of the Virgin platformer, ready to play on
Windows 10 and 11. It is a 16-bit DOS game: it runs in a bundled, portable DOSBox Staging, set up for it and started
by a small launcher. The manual-word copy protection is gone, so the game starts straight away. It plays in English
or in Italian: this port adds an Italian translation of the whole game.

![The help screen in Italian](docs/screenshot-it.png)

## Play

1. Download `DisneysAladdin-Revived.zip` from the [Releases](../../releases) page and unzip it.
2. Run `Aladdin\Aladdin.exe` and pick English or Italiano (tick "Don't ask again" to skip the question next time).

You don't need to install anything. The game runs in full screen at the size of your monitor, with its original 4:3
shape and sharp pixels, at its original speed. Nothing is written outside the game folder and nothing goes to the
registry. `Manual.pdf` is the game manual.

Game keys (change them in `aladdin.ini`): arrows to run, look up and crouch, Ctrl slash, Alt throw apples, Space jump,
P pause, Esc leave. A gamepad works as a joystick: choose Options > Controls > Joystick in the game.

DOSBox keys: Alt+Enter switches between window and full screen, Ctrl+F5 saves a screenshot in `screenshots\`,
Ctrl+F9 quits at once.

## What it fixes

- **No manual needed.** The game opened with a question about a word in the printed manual. GOG's executable
  already accepted any word but still asked; a 3-byte patch (`tools/patch_exe.py`) skips the question.
- **Running from a folder.** DOSBox Staging is portable (its `dosbox-staging.conf` sits next to `dosbox.exe`) and
  the launcher starts it without a console window.
- **Display.** Full screen at the monitor's resolution, 4:3, sharp scaling (or a CRT shader).
- **Sound.** Sound Blaster 16 with the enhanced music, set up without the old DOS setup program.
- **Italian translation.** Story scenes, menus, level names, pause, key setup, end credits and the pictures with
  words (help screen, "Livello Bonus", "Continua", "Fine"...), with accented letters added to the story font.
  The launcher asks the language at start (or takes it from `aladdin.ini`).
- **Controls.** The keys are set in one ini file (the game forgets redefined keys when you quit). The joystick is
  read in a way that does not depend on the emulated CPU speed.

## Settings

`aladdin.ini`, next to `Aladdin.exe`:

| Section | Key | Values (default first) | Effect |
| --- | --- | --- | --- |
| `[display]` | `fullscreen` | `on`, `off` | full screen or a window |
| `[display]` | `shader` | `sharp`, `crt`, `smooth`, any DOSBox Staging shader | scaling: crisp pixels, CRT monitor emulation, bilinear |
| `[display]` | `aspect` | `on`, `off` | 4:3 like the original monitors, or square pixels |
| `[sound]` | `sound` | `on`, `off` | Sound Blaster 16, or no sound card |
| `[controls]` | `left`, `right`, `look_up`, `crouch`, `slash`, `throw`, `jump` | `left`, `right`, `up`, `down`, `ctrl`, `alt`, `space`; also letters, digits, `enter`, `shift`, `tab`... | game keys |
| `[game]` | `language` | `auto`, `en`, `it` | English or Italian (`auto`: Italian on an Italian Windows); the launcher saves the last choice here |
| `[game]` | `cycles` | `max`, a number | emulated CPU speed (the game keeps its own speed) |
| `[launcher]` | `ask` | `1`, `0` | ask the language at every start, or use `[game] language` |

`Aladdin.exe [--lang en|it] [--ask] [--log <file>] [DOSBox options...]`: `--lang` skips the question, `--ask` shows
it even with `ask = 0`, `--log` saves DOSBox's log, other arguments go to DOSBox
(for example `--set fullscreen=off`).

## Building

Needs Python 3, 7-Zip, Visual Studio 2022 with C++ and the GOG installer `setup_disneys_aladdin_*.exe` (or the `.rar` that holds it) in the
project folder or in `gog\`. The installer is unpacked with innoextract, never run. The game is not in this repository.

```
powershell -ExecutionPolicy Bypass -File tools/make_dist.ps1 [-Installer path\to\setup_disneys_aladdin_2.0.0.4.exe]
```

It runs `tools\get_deps.py` (downloads DOSBox Staging 0.83.1 and innoextract 1.9 into `deps\`, checked by SHA-256),
`tools\build.py` (the game folder: game files, patched `ALADDIN.EXE`, DOSBox, manual, settings) and `build.bat` (the
launcher), then writes `dist\Aladdin\` and `dist\DisneysAladdin-Revived.zip`.

| Path | Contents |
| --- | --- |
| `launcher\` | `Aladdin.exe` (C): settings from `aladdin.ini`, then DOSBox |
| `src\` | `dosbox-staging.conf` (base DOSBox settings), `aladdin.ini` (default settings) |
| `tools\` | `build.py`, `make_dist.ps1`, `get_deps.py`, `patch_exe.py` (the copy protection skip), `run_test.ps1` (automated test runs), `ghidra\ExportDecomp.java` |
| `NOTES.md` | how the game, its files and the fixes work |

## Testing

`tools\run_test.ps1` starts the game in a window placed off-screen that never takes the focus, posts keys to it at
given seconds, takes screenshots, then closes it. It does not touch the real keyboard and mouse, so it can run while
you use the PC:

```
powershell -File tools/run_test.ps1 -Launcher -Seconds 40 -Shots "17 32" -Actions "18:key Enter;24:key Enter;30:key Enter;34:hold Right 2000"
```

`-Set "setting=value;..."` passes DOSBox settings, `-Command SETSND` runs another DOS program, `key ctrl+F6` records
the sound to `screenshots\`.

## License

The code in this repository is under the [MIT License](LICENSE). Disney's Aladdin and its data belong to their rights
holders. DOSBox Staging (GPL-2.0-or-later) and innoextract keep their own licenses.

## Support

This project is free. If it is useful to you, you can [buy me a coffee on Ko-fi](https://ko-fi.com/xsauroxplayer).
