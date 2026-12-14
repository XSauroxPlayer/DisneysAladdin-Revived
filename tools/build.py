"""Builds the portable Disney's Aladdin folder.

    python tools/build.py [--out game] [--installer setup_disneys_aladdin_*.exe | the .rar that holds it]

The GOG installer (Inno Setup) is unpacked with innoextract, never run; a .rar holding it is opened with 7-Zip.
Without --installer the project folder and gog/ are searched. DOSBox Staging and innoextract come from deps/
(tools/get_deps.py downloads them; build.py runs it when needed).

Layout of the result:
    Aladdin.exe            launcher (built by build.bat, copied if present)
    aladdin.ini            settings read by the launcher
    Manual.pdf             game manual (from the GOG installer; it is the Amiga manual, controls apply)
    README-Revived.txt
    dosbox/                DOSBox Staging, portable (dosbox-staging.conf next to dosbox.exe)
    aladdin/               drive C: the game, ALADDIN.EXE patched (tools/patch_exe.py)
    lang/en, lang/it       the files that change with the language (English original, Italian translation by
                           tools/italian.py and tools/italian_pics.py); Aladdin.exe copies one set into aladdin/
    screenshots/           DOSBox screenshots and recordings (created by DOSBox)

Nothing is installed and nothing is written outside the output folder.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import get_deps  # noqa: E402
import italian  # noqa: E402
import italian_pics  # noqa: E402
import patch_exe  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRATCH = os.path.join(ROOT, "scratch")
DEPS = get_deps.DEPS
INNOEXTRACT = os.path.join(DEPS, "innoextract", "innoextract.exe")
DOSBOX = os.path.join(DEPS, f"dosbox-staging-{get_deps.DOSBOX_VERSION}")
SEVEN_ZIP = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "7-Zip", "7z.exe")

# Files of the GOG installer's app\ folder that are not the game: GOG's DOSBox 0.74 and its settings, the GOG
# Galaxy files, and the sound setup (Aladdin.exe writes SOUND.CFG itself).
NOT_GAME = {"dosbox_aladdin.conf", "dosbox_aladdin_settings.conf", "dosbox_aladdin_single.conf", "mapper-0.74.map",
            "gameuxinstallhelper.dll", "manual.pdf", "readme", "setsnd.exe", "sound.cfg"}
GAME_FILE_COUNT = 300  # level data, sprites (XIS/XUN), sounds (RAW), music (AMF), pictures (JAM), ALADDIN.EXE


def find_installer():
    for pattern in ("setup_disneys_aladdin_*.exe", "gog/setup_disneys_aladdin_*.exe", "*aladdin*.rar", "gog/*aladdin*.rar"):
        found = sorted(glob.glob(os.path.join(ROOT, pattern)))
        if found:
            return found[0]
    sys.exit("GOG installer not found: pass --installer setup_disneys_aladdin_*.exe (or the .rar holding it)")


def extract_installer(installer):
    """Unpacks the GOG installer's app\\ folder into scratch/gog_extract (once)."""
    dest = os.path.join(SCRATCH, "gog_extract")
    app = os.path.join(dest, "app")
    if os.path.exists(os.path.join(app, "ALADDIN.EXE")) and os.path.exists(os.path.join(app, "WNW.AMF")):
        return app
    if installer.lower().endswith(".rar"):
        if not os.path.exists(SEVEN_ZIP):
            sys.exit(f"7-Zip not found: {SEVEN_ZIP}")
        rar_out = os.path.join(SCRATCH, "gog_installer")
        subprocess.run([SEVEN_ZIP, "e", "-y", f"-o{rar_out}", installer, "setup_disneys_aladdin_*.exe"], check=True,
                       stdout=subprocess.DEVNULL)
        found = glob.glob(os.path.join(rar_out, "setup_disneys_aladdin_*.exe"))
        if not found:
            sys.exit(f"{installer}: no setup_disneys_aladdin_*.exe inside")
        installer = found[0]
    subprocess.run([INNOEXTRACT, "-s", "-d", dest, "-I", "app", installer], check=True)
    return app


def copy_tree(src, dst, skip=()):
    for dirpath, _, files in os.walk(src):
        rel = os.path.relpath(dirpath, src)
        for name in files:
            if name in skip:
                continue
            os.makedirs(os.path.join(dst, rel), exist_ok=True)
            shutil.copy2(os.path.join(dirpath, name), os.path.join(dst, rel, name))


def write_languages(app, game, lang):
    """lang/en and lang/it: ALADDIN.EXE, the story font and the pictures with words, in each language."""
    with open(os.path.join(game, "ALADDIN.EXE"), "rb") as f:
        exe = f.read()
    with open(os.path.join(app, "CSET.XUN"), "rb") as f:
        cset = f.read()
    italian_files = {"ALADDIN.EXE": italian.translate_exe(exe), "CSET.XUN": italian.translate_cset(cset),
                     **italian_pics.translate_pictures(app)}
    english_files = {}
    for name in italian_files:
        with open(os.path.join(game, name), "rb") as f:
            english_files[name] = f.read()
    for code, files in (("en", english_files), ("it", italian_files)):
        os.makedirs(os.path.join(lang, code), exist_ok=True)
        for name, data in files.items():
            with open(os.path.join(lang, code, name), "wb") as f:
                f.write(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "game"))
    ap.add_argument("--installer", default=None)
    args = ap.parse_args()

    if not all(os.path.exists(p) for p in (INNOEXTRACT, os.path.join(DOSBOX, "dosbox.exe"))):
        get_deps.main()
    app = extract_installer(os.path.abspath(args.installer) if args.installer else find_installer())
    out = os.path.abspath(args.out)

    # aladdin/ (C:): every loose file of the game, ALADDIN.EXE patched.
    game = os.path.join(out, "aladdin")
    os.makedirs(game, exist_ok=True)
    names = [n for n in sorted(os.listdir(app))
             if os.path.isfile(os.path.join(app, n)) and n.lower() not in NOT_GAME and not n.lower().startswith("goggame-")]
    if len(names) != GAME_FILE_COUNT or "ALADDIN.EXE" not in names:
        sys.exit(f"{app}: expected {GAME_FILE_COUNT} game files, found {len(names)}")
    for name in names:
        if name != "ALADDIN.EXE":
            shutil.copy2(os.path.join(app, name), os.path.join(game, name))
    patch_exe.patch_file(os.path.join(app, "ALADDIN.EXE"), os.path.join(game, "ALADDIN.EXE"))
    write_languages(app, game, os.path.join(out, "lang"))
    # Aladdin.exe rewrites it from aladdin.ini at every start; this one (GOG's: Sound Blaster 16, enhanced music)
    # lets dosbox.exe run the game directly.
    shutil.copy2(os.path.join(app, "SOUND.CFG"), os.path.join(game, "SOUND.CFG"))

    # dosbox/ (portable: the primary config sits next to dosbox.exe).
    dosbox_out = os.path.join(out, "dosbox")
    copy_tree(DOSBOX, dosbox_out, skip=("dosbox_with_debugger.exe",))
    shutil.copy2(os.path.join(ROOT, "src", "dosbox-staging.conf"), os.path.join(dosbox_out, "dosbox-staging.conf"))

    # Top level.
    shutil.copy2(os.path.join(app, "Manual.pdf"), os.path.join(out, "Manual.pdf"))
    ini = os.path.join(out, "aladdin.ini")
    if not os.path.exists(ini):
        shutil.copy2(os.path.join(ROOT, "src", "aladdin.ini"), ini)
    for src, name in ((os.path.join(ROOT, "docs", "README-Revived.txt"), "README-Revived.txt"),
                      (os.path.join(ROOT, "launcher", "build", "Release", "Aladdin.exe"), "Aladdin.exe")):
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(out, name))
    print(out)


if __name__ == "__main__":
    main()
