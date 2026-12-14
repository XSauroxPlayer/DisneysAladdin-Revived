# Disney's Aladdin Revived

*[Read in English](README.md)*

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/xsauroxplayer)

![Agrabah Market, scalatura nitida](docs/screenshot.png)

**Disney's Aladdin** (Virgin Interactive, 1994), la versione DOS del platform Virgin, pronta da giocare su Windows 10
e 11. È un gioco DOS a 16 bit: gira in un DOSBox Staging portatile incluso, configurato per lui e avviato da un piccolo
launcher. La protezione anticopia con la parola del manuale è stata tolta: il gioco parte subito.

![La schermata d'aiuto in italiano](docs/screenshot-it.png)

## Giocare

1. Scarica `DisneysAladdin-Revived.zip` dalla pagina [Releases](../../releases) ed estrailo.
2. Avvia `Aladdin\Aladdin.exe` e scegli English o Italiano (spunta "Non chiedere più" per non vedere più la domanda).

Non serve installare nulla. Il gioco va a schermo intero alla grandezza del monitor, con le proporzioni 4:3 originali
e i pixel nitidi, alla sua velocità originale. Non scrive nulla fuori dalla cartella del gioco e nulla nel registro.
`Manual.pdf` è il manuale del gioco (in inglese).

Tasti del gioco (si cambiano in `aladdin.ini`): frecce per correre, guardare in alto e abbassarsi, Ctrl spada, Alt
lancia mele, Spazio salto, P pausa, Esc esci. Un gamepad funziona come joystick: scegli Opzioni > Comandi > Joystick
nel gioco (Options > Controls in inglese).

Tasti di DOSBox: Alt+Invio passa da finestra a schermo intero, Ctrl+F5 salva uno screenshot in `screenshots\`,
Ctrl+F9 esce subito.

Il gioco è uscito solo in inglese: questo port aggiunge la traduzione italiana di tutto il gioco. La lingua si
sceglie all'avvio, oppure in `aladdin.ini` (`[game] language`, con `[launcher] ask = 0`).

## Cosa corregge

- **Niente manuale.** Il gioco si apriva con una domanda su una parola del manuale stampato. L'eseguibile di GOG
  accettava già qualsiasi parola ma la chiedeva comunque; una patch di 3 byte (`tools/patch_exe.py`) salta la domanda.
- **Gira da una cartella.** DOSBox Staging è portatile (il suo `dosbox-staging.conf` sta accanto a `dosbox.exe`) e il
  launcher lo avvia senza finestra della console.
- **Schermo.** Schermo intero alla risoluzione del monitor, 4:3, scalatura nitida (o uno shader CRT).
- **Audio.** Sound Blaster 16 con la musica "enhanced", configurata senza il vecchio programma di setup DOS.
- **Traduzione italiana.** Scene della storia, menu, nomi dei livelli, pausa, impostazione dei tasti, titoli di coda
  e le immagini con scritte (schermata d'aiuto, "Livello Bonus", "Continua", "Fine"...), con le lettere accentate
  aggiunte al carattere della storia.
- **Controlli.** I tasti si impostano in un file ini (il gioco dimentica i tasti ridefiniti quando esci). Il joystick
  viene letto in un modo che non dipende dalla velocità della CPU emulata.

## Impostazioni

`aladdin.ini`, accanto ad `Aladdin.exe`:

| Sezione | Chiave | Valori (predefinito per primo) | Effetto |
| --- | --- | --- | --- |
| `[display]` | `fullscreen` | `on`, `off` | schermo intero o finestra |
| `[display]` | `shader` | `sharp`, `crt`, `smooth`, qualsiasi shader di DOSBox Staging | scalatura: pixel nitidi, monitor CRT, bilineare |
| `[display]` | `aspect` | `on`, `off` | 4:3 come i monitor originali, o pixel quadrati |
| `[sound]` | `sound` | `on`, `off` | Sound Blaster 16, o nessuna scheda audio |
| `[controls]` | `left`, `right`, `look_up`, `crouch`, `slash`, `throw`, `jump` | `left`, `right`, `up`, `down`, `ctrl`, `alt`, `space`; anche lettere, cifre, `enter`, `shift`, `tab`... | tasti del gioco |
| `[game]` | `language` | `auto`, `en`, `it` | inglese o italiano (`auto`: italiano se Windows è in italiano); il launcher ci salva l'ultima scelta |
| `[game]` | `cycles` | `max`, un numero | velocità della CPU emulata (il gioco mantiene la sua velocità) |
| `[launcher]` | `ask` | `1`, `0` | chiedere la lingua a ogni avvio, o usare `[game] language` |

`Aladdin.exe [--log <file>] [opzioni di DOSBox...]`: `--log` salva il log di DOSBox, gli altri argomenti vanno a
DOSBox (per esempio `--set fullscreen=off`).

## Compilare

Servono Python 3, 7-Zip, Visual Studio 2022 con C++ e l'installer GOG `setup_disneys_aladdin_*.exe` (o il `.rar` che
lo contiene) nella cartella del progetto o in `gog\`. L'installer viene estratto con innoextract, mai eseguito. Il
gioco non è in questo repository.

```
powershell -ExecutionPolicy Bypass -File tools/make_dist.ps1 [-Installer percorso\setup_disneys_aladdin_2.0.0.4.exe]
```

Esegue `tools\get_deps.py` (scarica DOSBox Staging 0.83.1 e innoextract 1.9 in `deps\`, verificati con SHA-256),
`tools\build.py` (la cartella del gioco: file del gioco, `ALADDIN.EXE` corretto, DOSBox, manuale, impostazioni) e
`build.bat` (il launcher), poi scrive `dist\Aladdin\` e `dist\DisneysAladdin-Revived.zip`.

| Percorso | Contenuto |
| --- | --- |
| `launcher\` | `Aladdin.exe` (C): impostazioni da `aladdin.ini`, poi DOSBox |
| `src\` | `dosbox-staging.conf` (impostazioni base di DOSBox), `aladdin.ini` (impostazioni predefinite) |
| `tools\` | `build.py`, `make_dist.ps1`, `get_deps.py`, `patch_exe.py` (salta la protezione), `run_test.ps1` (test automatici), `ghidra\ExportDecomp.java` |
| `NOTES.md` | come funzionano il gioco, i suoi file e le correzioni (in inglese) |

## Test

`tools\run_test.ps1` avvia il gioco in una finestra fuori dallo schermo che non prende mai il focus, le invia tasti ai
secondi indicati, fa screenshot e poi la chiude. Non tocca tastiera e mouse reali, quindi può girare mentre usi il PC:

```
powershell -File tools/run_test.ps1 -Launcher -Seconds 40 -Shots "17 32" -Actions "18:key Enter;24:key Enter;30:key Enter;34:hold Right 2000"
```

`-Set "impostazione=valore;..."` passa impostazioni a DOSBox, `-Command SETSND` avvia un altro programma DOS,
`key ctrl+F6` registra l'audio in `screenshots\`.

## Licenza

Il codice di questo repository è sotto [licenza MIT](LICENSE). Disney's Aladdin e i suoi dati appartengono ai
rispettivi titolari dei diritti. DOSBox Staging (GPL-2.0-or-later) e innoextract hanno le loro licenze.

## Supporto

Questo progetto è gratuito. Se ti è utile, puoi [offrirmi un caffè su Ko-fi](https://ko-fi.com/xsauroxplayer).
